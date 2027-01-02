import itertools, json
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score
import modelo_rotas as M
import rotas_revisadas as RR
import biorrefinaria as B
ETAPAS = ['acid', 'alkali', 'burning', 'pyrolysis', 'hydrothermal', 'bleaching', 'solvent', 'enzymatic', 'activation']
CALCULAVEIS = ['acid', 'alkali', 'bleaching', 'burning', 'pyrolysis']
LMAX = 5
CORTE = 0.0002

def rotas_dos_artigos():
    A, _ = M.carregar()
    E = pd.read_excel(M.ARQ, sheet_name='Etapas')
    N = RR.rotas(E[E['id'].isin(A['id'])])
    N = N[N.map(len).between(1, LMAX)]
    A = A.set_index('id')
    return pd.DataFrame(dict(rota=N, familia=A['familia'].reindex(N.index), ano=pd.to_numeric(A['ano'], errors='coerce').reindex(N.index)))
COLS = ['familia', 's1', 's2', 's3', 'pos', *['ja_' + e for e in CALCULAVEIS]]
GRUPOS = dict(produto=['familia'], ultima_etapa=['s1'], etapas_anteriores=['s2', 's3'], posicao=['pos'], ja_feito=COLS[5:])

def atributos(f, r):
    p = r[::-1]
    return [f, *(p[k] if len(p) > k else 'inicio' for k in range(3)), len(r), *[int(e in r) for e in CALCULAVEIS]]

class Floresta:

    def __init__(s, sem=(), arvores=400):
        s.cols = [c for c in COLS if c not in sem]
        s.arvores = arvores

    def mat(s, L):
        D = pd.DataFrame(L, columns=COLS)[s.cols]
        c = [x for x in COLS[:4] if x in s.cols]
        return pd.get_dummies(D, columns=c).astype(float) if c else D.astype(float)

    def treinar(s, D):
        L, y, w = ([], [], [])
        for r, f in zip(D['rota'], D['familia']):
            for k in range(len(r) + 1):
                L.append(atributos(f, r[:k]))
                y.append(r[k] if k < len(r) else 'end')
                w.append(1 / (len(r) + 1))
        X = s.mat(L)
        s.x = X.columns
        s.m = RandomForestClassifier(s.arvores, min_samples_leaf=3, max_features='sqrt', n_jobs=-1, random_state=0).fit(X, y, sample_weight=w)
        s.classes = list(s.m.classes_)
        return s

    def prob(s, f, P):
        return s.m.predict_proba(s.mat([atributos(f, r) for r in P]).reindex(columns=s.x, fill_value=0.0))

class NGrama:

    def __init__(s, n, a=2.0):
        s.n, s.a = (n, a)

    def treinar(s, D):
        s.classes = ETAPAS + ['end']
        s.ix = {c: i for i, c in enumerate(s.classes)}
        s.c = {}
        for r, f in zip(D['rota'], D['familia']):
            for k in range(len(r) + 1):
                y = s.ix[r[k] if k < len(r) else 'end']
                for n in range(s.n + 1):
                    h = (('inicio',) * 3 + r[:k])[-n:] if n else ()
                    for g in (None, f):
                        s.c.setdefault((g, n, h), np.zeros(len(s.classes)))[y] += 1 / (len(r) + 1)
        return s

    def prob(s, f, P):
        S = []
        for r in P:
            p = np.full(len(s.classes), 1 / len(s.classes))
            for n in range(s.n + 1):
                h = (('inicio',) * 3 + tuple(r))[-n:] if n else ()
                for g in (None, f):
                    c = s.c.get((g, n, h))
                    if c is not None:
                        p = (c + s.a * p) / (c.sum() + s.a)
            S.append(p)
        return np.array(S)

def propor(m, f, corte=CORTE):
    frente, prontas = ([((), 1.0)], {})
    while frente:
        P = m.prob(f, [r for r, _ in frente])
        nova = []
        for (r, p), q in zip(frente, P):
            for c, v in zip(m.classes, q):
                if c == 'end':
                    if r:
                        prontas[r] = p * v
                elif p * v > corte and len(r) < LMAX and (not r or r[-1] != c):
                    nova.append((r + (c,), p * v))
        frente = nova
    return sorted(prontas.items(), key=lambda t: -t[1])

def frequencia(D, f):
    l = list(D[D['familia'] == f]['rota'].value_counts().index)
    g = D['rota'].value_counts().index
    v = set(l)
    return l + [r for r in g if r not in v]
MODELOS = dict(ia=lambda: Floresta(), markov=lambda: NGrama(1), bigrama=lambda: NGrama(2), trigrama=lambda: NGrama(3))

def postos(tr, te, modelos=None, corte=CORTE):
    ms = {n: f().treinar(tr) for n, f in (modelos or MODELOS).items()}
    L = []
    for f, g in te.groupby('familia'):
        P = {n: {x[0]: i for i, x in enumerate(propor(m, f, corte))} for n, m in ms.items()}
        P['frequencia'] = {x: i for i, x in enumerate(frequencia(tr, f))}
        v = set(tr[tr['familia'] == f]['rota'])
        vg = set(tr['rota'])
        for i, x in zip(g.index, g['rota']):
            L.append(dict(id=i, familia=f, rota=x, passos=len(x), nova=x not in v, inedita=x not in vg, **{n: p.get(x, 10 ** 6) for n, p in P.items()}))
    return pd.DataFrame(L)

def dobras(D, k=10):
    return np.random.default_rng(0).permutation(np.arange(len(D)) % k)

def cruzada(D, modelos=None, corte=CORTE, k=10):
    f = dobras(D, k)
    return pd.concat([postos(D[f != j], D[f == j], modelos, corte) for j in range(k)], ignore_index=True)

def acerto(L, n, k):
    a = (L[n] < k).astype(float).values
    return [a.mean() * 100, *M.ic(a, L['id'].values) * 100]

def ganho(L, a, b, k):
    d = (L[a] < k).astype(float).values - (L[b] < k).astype(float).values
    return [d.mean() * 100, *M.ic(d, L['id'].values) * 100]

def universo(etapas, maximo=4):
    return [r for n in range(1, maximo + 1) for r in itertools.product(etapas, repeat=n) if all((a != b for a, b in zip(r, r[1:])))]

def chance_universo(m, familias, U):
    S = set(U)
    pref = sorted({r[:k] for r in U for k in range(len(r) + 1)}, key=len)
    o = np.zeros(len(U))
    for f in familias:
        P = m.prob(f, pref)
        ix = {c: i for i, c in enumerate(m.classes)}
        q = {(): 1.0}
        for r, p in zip(pref, P):
            for c, v in zip(m.classes, p):
                q[r + (c,)] = q.get(r, 0) * v
        o = np.maximum(o, [q[r + ('end',)] for r in U])
    return o

def varredura(D, maximo=4):
    S = B.entradas()
    cont = D['rota'].value_counts()
    m = Floresta().treinar(D)
    U = universo(CALCULAVEIS, maximo)
    fam = ['silica', 'celulose', 'carvao']
    ch = {f: chance_universo(m, [f], U) for f in fam}
    L = []
    for i, r in enumerate(U):
        q = B.calcular(r, S)
        q['solidos'] = q[B.PRODUTOS].sum(axis=1)
        med = q.median()
        L.append(dict(rota=' > '.join(r), passos=len(r), artigos=int(cont.get(r, 0)), **{'chance_' + f: ch[f][i] for f in fam}, produtos='+'.join((c for c in (*B.PRODUTOS, 'lignina') if med[c] > 1)), **{f'{c}_{t}': x for c, v in q.items() for t, x in zip(('p10', 'p50', 'p90'), np.percentile(v, [10, 50, 90]))}))
    return pd.DataFrame(L)
