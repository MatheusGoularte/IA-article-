import json, re
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.model_selection import GroupKFold
ARQ = 'Banco_Casca_de_Arroz.xlsx'
REV = json.load(open('revisao_3.json'))
REPETIDOS = set(REV['rep']) | {'W2510465162', 'DOAJ568693499bfa44efb18fdc8a791e53c4'}
MASSA = dict(NaOH=40.0, HCl=36.46, H2SO4=98.08, KOH=56.11, HNO3=63.01, acetico=60.05, H2O2=34.01, H3PO4=98.0, NH4OH=35.05, NaClO=74.44, Na2CO3=105.99, NaClO2=90.44, citrico=192.12, oxalico=90.03, etanol=46.07)
EQ = dict(H2SO4=2, H3PO4=3, citrico=3, oxalico=2, Na2CO3=2)
FAMILIAS = [('zeolita', 'ze[oó]l|zsm|analcim'), ('bateria', 'sil[ií]cio (met|nano|mesop|poro)|nanocristais de sil[ií]cio'), ('catalisador', '[ck]atal'), ('carvao', '[ck]arv|[ck]arb[oãô]|biochar|hidroch|hydroch|pyroch|bio-?[oó](il|l)|pir[oó]l|grafen|nanoporous carb|karbon|biocarb'), ('nanocelulose', 'nano ?-?cel|nanocrista|nanofib|microfib|cnc|cnf|microcryst|microcelul'), ('adsorvente', 'adsor|[bs]orb|remo[çc]|biossor|bleaching earth'), ('bateria', '[aâ]nodo|supercap|eletrod|bateria|sil[ií]cio (met|nano)'), ('silica', 's[ií]l[ií]c|silik|sba|mcm|msu|kcc|sio2|aerogel|xerogel|white carbon|mesoporos'), ('acucar_biocomb', 'etanol|a[çcz][uú]car|xil|l[aá]ctic|biog|fur[fan]|levul|ferment|glicose|hidrog|succ|itac|lip[ií]d|enzim|metan|but[ií]r|graxos|hidrolisad|biocomb|biodies|oxal|qu[ií]micos|levogluc'), ('celulose', 'celul|cellul|polpa|papel|kertas|cmc|pulp|biopl|filme'), ('lignina', 'lignin|fen[oó]l'), ('construcao_ceramica', 'cinza|ciment|concret|geopol|tijol|ceram|vidro|cordier'), ('composito', 'comp[oó]sit|refor|painel|borracha|fibra|adesiv|revest|pr[oó]tese|isolamento'), ('solo_fertilizante', 'fertil|solo|substrat'), ('combustivel_solido', 'briq|pellet|combust')]
GRUPO = {'alkaline': 'banho alcalino', 'silica dissolution': 'banho alcalino', 'acid': 'banho ácido', 'acid hydrolysis (nanocellulose)': 'banho ácido', 'silica precipitation': 'precipitação', 'calcination': 'queima', 'pyrolysis': 'pirólise', 'washing': 'lavagem', 'milling': 'moagem', 'mechanical': 'moagem', 'hydrothermal': 'hidrotérmico', 'steam explosion': 'hidrotérmico', 'microwave': 'micro-ondas', 'enzymatic': 'enzimático', 'organosolv': 'solvente', 'ionic liquid': 'solvente', 'DES': 'solvente', 'bleaching': 'branqueamento'}

def grupo(r):
    g = GRUPO.get(r['operação'], 'outra')
    if g == 'banho alcalino' and pd.notna(r['temperatura (°C)']) and (pd.to_numeric(r['temperatura (°C)'], errors='coerce') >= 300):
        return 'ativação'
    if g in ('banho alcalino', 'banho ácido'):
        if r['rg'] in ('NaOH', 'KOH', 'NH4OH', 'Na2CO3'):
            return 'banho alcalino'
        if r['rg'] in ('HCl', 'H2SO4', 'HNO3', 'H3PO4', 'acetico', 'citrico', 'oxalico'):
            return 'banho ácido'
        if r['rg'] in ('H2O2', 'NaClO', 'NaClO2'):
            return 'branqueamento'
    return g

def familia(s):
    s = str(s).lower()
    return next((k for k, p in FAMILIAS if re.search(p, s)), 'outro')

def reagente(r):
    c, t = (r['classe do reagente'], str(r['reagente']).lower())
    if isinstance(c, str):
        return c
    for k, p in [('agua', 'h2o|water|agua|água|aquades'), ('enzima', 'cellul|celul|xylan|enzy|enzi|tec|novoz|reesei|celluc|pectin|cerevis|trichod|asperg'), ('acetico', 'ch3cooh|acetic'), ('etanol', 'etoh|ethanol'), ('citrico', 'c6h8o7'), ('liquido_ionico', 'mim\\]')]:
        if re.search(p, t):
            return k
    return 'nenhum' if t in ('nan', '', 'none') else 'outro'

def conc_pct(r):
    v, u, c = (r['concentração'], str(r['unidade']).lower().replace(' ', ''), r['rg'])
    if not np.isfinite(v) or v <= 0:
        return np.nan
    if re.fullmatch('(m|mol/l|moll-1|moll−1|mol\\.l-1|moldm-3|mol/dm3)', u):
        return v * MASSA[c] / 10 if c in MASSA else np.nan
    if u in ('n', 'eq/l'):
        return v * MASSA[c] / EQ.get(c, 1) / 10 if c in MASSA else np.nan
    if u == 'mm':
        return v * MASSA[c] / 10000.0 if c in MASSA else np.nan
    if u in ('g/l', 'gl-1'):
        return v / 10
    if re.fullmatch('(wt\\.?%?|%?wt\\.?|%)?%?(\\(?[vw]/[vw]\\)?)?', u) and '%' in u:
        return v
    return np.nan

def carregar():
    A, E = (pd.read_excel(ARQ, sheet_name=n) for n in ('Artigos', 'Etapas'))
    A = A[~A['id'].isin(REPETIDOS)].copy()
    A['familia'] = A['uso principal'].map(familia)
    E = E[E['id'].isin(A['id']) & (E['pronto para o modelo'] == 'sim')].copy()
    E = E.merge(A[['id', 'familia', 'ano']], on='id')
    E['rg'] = E.apply(reagente, axis=1)
    E['op'] = E.apply(grupo, axis=1)
    E['conc'] = E.apply(conc_pct, axis=1).where(lambda s: s <= 100)
    E['T'] = pd.to_numeric(E['temperatura (°C)'], errors='coerce').where(lambda s: s.between(-10, 2200))
    E['t'] = pd.to_numeric(E['tempo (min)'], errors='coerce').where(lambda s: s.between(0.05, 60 * 24 * 60))
    return (A, E)

def rota(E):
    E = E.sort_values(['id', 'ordem'])
    g = E.groupby(['id', 'op', 'rg'], sort=False).agg(ordem=('ordem', 'min'), familia=('familia', 'first'), conc=('conc', 'median'), T=('T', 'median'), t=('t', 'median'), n=('op', 'size')).reset_index().sort_values(['id', 'ordem'])
    p = g.groupby('id')
    g['pos'] = p.cumcount()
    for k in (1, 2):
        g[f'op{k}'] = p['op'].shift(k).fillna('inicio')
        g[f'rg{k}'] = p['rg'].shift(k).fillna('inicio')
    g['T1'] = p['T'].shift(1)
    return g

def dummies(D, cats, nums=()):
    return pd.concat([pd.get_dummies(D[cats].astype(str)).astype(float)] + ([D[list(nums)].fillna(-1)] if nums else []), axis=1)

def dobras(D, k=10, semente=0):
    ids = D['id'].unique()
    r = np.random.default_rng(semente)
    m = dict(zip(r.permutation(ids), np.arange(len(ids)) % k))
    f = D['id'].map(m).values
    return [(np.where(f != j)[0], np.where(f == j)[0]) for j in range(k)]

def topk(P, cl, y, k):
    return np.array([y[i] in cl[np.argsort(-P[i])[:k]] for i in range(len(y))])

def classif(D, alvo, cats, nums, base):
    X = dummies(D, cats, nums)
    y = D[alvo].values
    h = {k: np.zeros(len(D), bool) for k in ('ia1', 'ia3', 'b1', 'b3')}
    for tr, te in dobras(D):
        w = 1 / D.iloc[tr].groupby('id')['id'].transform('size').values
        m = RandomForestClassifier(400, min_samples_leaf=3, max_features='sqrt', n_jobs=-1, random_state=0).fit(X.iloc[tr], y[tr], sample_weight=w)
        P = m.predict_proba(X.iloc[te])
        h['ia1'][te] = topk(P, m.classes_, y[te], 1)
        h['ia3'][te] = topk(P, m.classes_, y[te], 3)
        T = D.iloc[tr]
        geral = T[alvo].value_counts().index.tolist()
        tab = T.groupby(base)[alvo].apply(lambda s: s.value_counts().index.tolist()).to_dict()
        for i in te:
            l = list(dict.fromkeys(tab.get(D[base].iloc[i], []) + geral))
            h['b1'][i] = y[i] == l[0]
            h['b3'][i] = y[i] in l[:3]
    return h

def regres(D, alvo, cats, nums, log):
    D = D[D[alvo].notna()].reset_index(drop=True)
    X = dummies(D, cats, nums)
    z = np.log10(D[alvo]) if log else D[alvo]
    z = z.values
    p, b = (np.zeros(len(D)), np.zeros(len(D)))
    lo, hi = (np.zeros(len(D)), np.zeros(len(D)))
    for tr, te in dobras(D):
        m = RandomForestRegressor(500, min_samples_leaf=3, max_features=0.4, n_jobs=-1, random_state=0).fit(X.iloc[tr], z[tr])
        p[te] = np.median([a.predict(X.iloc[te].values) for a in m.estimators_], axis=0)
        T = D.iloc[tr].assign(z=z[tr])
        t2 = T.groupby(['op', 'rg'])['z'].agg(['median', 'size'])
        t1 = T.groupby('op')['z'].median()
        g = T['z'].median()
        for i in te:
            k = (D['op'].iloc[i], D['rg'].iloc[i])
            b[i] = t2.loc[k, 'median'] if k in t2.index and t2.loc[k, 'size'] >= 3 else t1.get(D['op'].iloc[i], g)
    return (D, z, p, b)

def ic(d, ids, n=2000):
    r = np.random.default_rng(1)
    s = pd.DataFrame(dict(i=ids, d=d)).groupby('i')['d'].agg(['sum', 'size']).values
    j = r.integers(0, len(s), (n, len(s)))
    v = s[j, 0].sum(1) / s[j, 1].sum(1)
    return np.percentile(v, [2.5, 97.5])
