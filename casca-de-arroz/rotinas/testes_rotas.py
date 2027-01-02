import json
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score
import ciclo as Y

def retirada(D):
    S, f = ({}, Y.dobras(D))
    for nome, sem in [('nenhum', ()), *Y.GRUPOS.items()]:
        h, w = ([], [])
        for j in range(10):
            m = Y.Floresta(sem).treinar(D[f != j])
            for fam, g in D[f == j].groupby('familia'):
                P = sorted({r[:k] for r in g['rota'] for k in range(len(r) + 1)})
                q = dict(zip(P, m.prob(fam, P).argmax(1)))
                for r in g['rota']:
                    for k in range(len(r) + 1):
                        h.append(m.classes[q[r[:k]]] == (r[k] if k < len(r) else 'end'))
        S[nome] = float(np.mean(h) * 100)
    return S

def cronologico(D, corte=2023):
    tr, te = (D[D['ano'] <= corte], D[D['ano'] > corte])
    ja, fam = (set(tr['rota']), sorted(tr['familia'].unique()))
    U = Y.universo(Y.ETAPAS, 4)
    N = [r for r in U if r not in ja]
    novas = set(te['rota'])
    y = np.array([r in novas for r in N])
    freq = pd.Series([e for r in tr['rota'] for e in r]).value_counts(normalize=True)
    S = dict(n=len(N), surgiram=int(y.sum()), treino=len(tr), teste=len(te), auc={})
    for nome, f in {**Y.MODELOS, 'popularidade': None}.items():
        s = np.array([np.prod([freq.get(e, 0) for e in r]) for r in N]) if f is None else np.array([v for v, r in zip(Y.chance_universo(f().treinar(tr), fam, U), U) if r not in ja])
        S[nome] = np.cumsum(y[np.argsort(-s)]).tolist()
        S['auc'][nome] = float(roc_auc_score(y, s))
    return (S, Y.postos(tr, te))

def limites(D):
    S = {}
    for c in (0.001, 0.0002, 5e-05):
        L = Y.cruzada(D, dict(ia=Y.MODELOS['ia']), c)
        S[str(c)] = [*[Y.acerto(L, 'ia', k)[0] for k in (5, 10, 20)], float((L['ia'] < 10 ** 6).mean() * 100)]
    return S

def main():
    D = Y.rotas_dos_artigos()
    L = Y.cruzada(D)
    F, C = cronologico(D)
    L.assign(rota=L['rota'].map(' > '.join)).to_csv('postos_cruzada.csv', index=False)
    C.assign(rota=C['rota'].map(' > '.join)).to_csv('postos_cronologico.csv', index=False)
    json.dump(F, open('rotas_futuras.json', 'w'))
    R = dict(retirada=retirada(D), limites=limites(D))
    json.dump(R, open('testes_rotas.json', 'w'))
    Y.varredura(D).to_csv('varredura_rotas.csv', index=False)
    return (D, L, F, C, R)
if __name__ == '__main__':
    D, L, F, C, R = main()
    for k in (5, 10, 20):
        print(k, {m: round(Y.acerto(L, m, k)[0], 1) for m in (*Y.MODELOS, 'frequencia')}, {m: round(Y.acerto(C, m, k)[0], 1) for m in (*Y.MODELOS, 'frequencia')})
    print(F['auc'], {m: (F[m][99], F[m][199]) for m in F['auc']}, R)
