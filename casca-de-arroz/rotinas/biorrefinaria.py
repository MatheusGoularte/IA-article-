import numpy as np, pandas as pd
ARQ = 'Banco_Casca_de_Arroz.xlsx'
N, COMP = (20000, ['celulose (%)', 'hemicelulose (%)', 'lignina (%)', 'cinza (%)'])
MESMO_LAB = {'W2940423329', 'W3126791072'}
DANKOOK = {'W3127010222', 'W3194357392', 'W2940423329', 'W3126791072'}
POLPA = {'W3127010222': dict(C=1 - 0.739 * 0.355 / 0.356, H=1 - 0.134 * 0.355 / 0.136, L=1 - 0.115 * 0.355 / 0.234), 'W4417423407': dict(C=1 - 0.5117 * 0.52 / 0.3874, H=1 - 0.1274 * 0.52 / 0.1958, L=1 - 0.0518 * 0.52 / 0.2049), 'W4391130369': dict(C=1 - 0.4945 * 0.61 / 0.352, H=1 - 0.2281 * 0.61 / 0.193, L=1 - 0.2197 * 0.61 / 0.223)}
CINZA_DISS = {'W7213577488': 0.93, 'W3127010222': 0.99, 'MED38233435': 0.8847, 'W4384557757': 0.89, 'W4391130369': 1 - 0.0285 * 0.61 / 0.157}
SIO2_CINZA = {'W2600899231': 0.9367, 'W2605530812': 0.923, 'MED39339391': 0.985, 'MED39683755': 0.9855, 'W1559615850': 0.896, 'W2488975126': 0.993, 'W4253844116': 0.9, 'W4413612660': 0.963, 'W2997936223': 0.8917, 'W4405982015': 0.7836, 'MED39319120': 0.895, 'W4405994413': 0.914, 'W3201118804': 0.9045, 'W4380536436': 0.928, 'MED36272000': 0.882, 'W4395089702': 0.947}
CASCA = {'W3127010222': (0.143 / 0.157, 'cinza'), 'W3177213324': (0.89, 'silica'), 'W4387047877': (0.86, 'silica'), 'W2943873044': (0.07206 / 0.157, 'cinza'), 'W7125186861': (0.1002 / 0.157, 'cinza')}
CINZA = {'MED27848236': (0.71, 'cinza'), 'W2044225487': (0.876, 'cinza'), 'W2733376282': (0.903, 'cinza'), 'W2941512573': (0.945, 'cinza'), 'W2985743437': (0.85, 'cinza'), 'W3009293734': (0.845, 'cinza'), 'W4323314436': (0.885, 'cinza'), 'W4397038789': (0.976, 'cinza'), 'W7204996237': (0.908, 'cinza'), 'W7215155886': (0.3071, 'cinza'), 'W4407277743': (0.5309, 'cinza'), 'W4395089702': (0.9, 'silica'), 'PPRPPR417727': (0.993, 'silica'), 'MED39852045': (0.944, 'dissolvida'), 'W2143927608': (0.92, 'dissolvida'), 'W2419373506': (0.86, 'dissolvida'), 'W7217236842': (0.981, 'dissolvida'), 'W7220841728': (0.8994, 'dissolvida'), 'MED31275692': (0.83, 'dissolvida')}
CARVAO = {'MED36272000': 0.733, 'Alvarez2014': 0.88}
PRECIPITA = (0.988, 0.9948)
BRANQ = (0.7, 0.784)

def composicoes():
    C = pd.read_excel(ARQ, sheet_name='Composições')
    C = C[C['situação'].isin(['casca bruta conferida, medida no artigo', 'conferida artigo a artigo']) & (C['casca bruta'] == 'sim')]
    C = C[C[COMP].notna().all(axis=1) & ~C['id'].isin(MESMO_LAB)].groupby('id')[COMP].median()
    s = C.sum(axis=1)
    return C.div(np.maximum(s / 100, 1), axis=0)

def biochar():
    E = pd.read_excel(ARQ, sheet_name='Etapas')
    T = pd.to_numeric(E['temperatura (°C)'], errors='coerce')
    E = E[(E['rendimento de quê'] == 'biochar ou hydrochar, % da casca') & E['operação'].isin(['pyrolysis', 'calcination']) & T.between(400, 600) & ~E['produto da etapa'].astype(str).str.contains('PT-Char')]
    return E.groupby('id')['rendimento (%)'].median() / 100
_K, _B = (None, None)

def fontes():
    global _K, _B
    if _K is None:
        _K, _B = (composicoes(), biochar())
    return (_K, _B)

def recupera(r, n, d, x, fora):
    v = [t for k, t in d.items() if k not in fora]
    i = r.integers(0, len(v), n)
    f = np.array([t[0] for t in v])[i]
    b = np.array([t[1] for t in v])[i]
    p = r.uniform(*PRECIPITA, n)
    s = np.where(b == 'cinza', np.minimum(f / x, 1), np.where(b == 'silica', f, f * p))
    return (s, np.where(b == 'dissolvida', f, np.minimum(s / p, 1)))

def entradas(comp=None, fora=(), n=N, semente=7, interpola=True):
    r = np.random.default_rng(semente)
    K, b = fontes()
    K = K[~K.index.isin(fora)]
    b = b[~b.index.isin(fora)].values
    c = K.values[r.integers(0, len(K), n)] * 10 if comp is None else np.tile(np.array(comp) * 10.0, (n, 1))
    S = pd.DataFrame(c, columns=list('CHLA'))
    S['O'] = np.maximum(1000 - c.sum(1), 0)
    P = np.array([[v[k] for k in 'CHL'] for i, v in POLPA.items() if i not in fora])
    i, j = (r.integers(0, len(P), n), r.integers(0, len(P), n))
    w = r.random((n, 1)) if interpola else np.ones((n, 1))
    S[['fC', 'fH', 'fL']] = w * P[i] + (1 - w) * P[j]
    va = [v for k, v in CINZA_DISS.items() if k not in fora]
    S['fA'] = r.uniform(min(va), max(va), n)
    S['fO'] = r.uniform(0.5, 1, n)
    S['x'] = r.choice([v for k, v in SIO2_CINZA.items() if k not in fora], n)
    S['rl'] = np.minimum(recupera(r, n, CASCA, S['x'].values, fora)[0], S['fA'].values)
    S['rc'], S['dc'] = recupera(r, n, CINZA, S['x'].values, fora)
    vc = [v for k, v in CARVAO.items() if k not in fora]
    S['rk'] = r.uniform(min(vc), max(vc), n)
    S['dk'] = np.minimum(S['rk'] / np.random.default_rng(semente + 1).uniform(*PRECIPITA, n), 1)
    S['b'] = r.uniform(*BRANQ, n)
    y = r.choice(b, n)
    ruim = y * 1000 < S['A'].values
    for _ in range(200):
        if not ruim.any():
            break
        y[ruim] = r.choice(b, ruim.sum())
        ruim = y * 1000 < S['A'].values
    S['Y'] = y
    return S
SAIDAS = ['silica', 'polpa', 'carvao', 'cinza', 'lignina', 'licor', 'gas', 'residuo']

def calcular(rota, S):
    z = pd.Series(0.0, S.index)
    P = {k: z.copy() for k in SAIDAS}
    est = 'casca'
    org = S[['C', 'H', 'L', 'O']].sum(axis=1)
    min_ = S['A'].copy()
    precip = False
    for s in rota:
        if s == 'acid' and est == 'polpa':
            precip = True
        if s == 'burning' and est == 'polpa' and precip:
            continue
        if s == 'alkali':
            if est == 'casca':
                P['silica'] += S['A'] * S['x'] * S['rl']
                P['lignina'] += S['L'] * S['fL']
                P['licor'] += S['C'] * S['fC'] + S['H'] * S['fH'] + S['O'] * S['fO'] + S['A'] * S['fA'] - S['A'] * S['x'] * S['rl']
                org = S['C'] * (1 - S['fC']) + S['H'] * (1 - S['fH']) + S['L'] * (1 - S['fL']) + S['O'] * (1 - S['fO'])
                min_ = S['A'] * (1 - S['fA'])
                est = 'polpa'
            elif est in ('cinza', 'carvao') and (not (est == 'carvao' and (P['silica'] > 0).any())):
                k = 'c' if est == 'cinza' else 'k'
                g, d = (min_ * S['x'] * S[c + k] for c in 'rd')
                P['silica'] += g
                P['licor'] += d - g
                min_ = min_ - d
                est = 'residuo' if est == 'cinza' else 'carvao'
        elif s == 'burning':
            if est not in ('residuo', 'cinza'):
                P['gas'] += org
                org = z.copy()
                est = 'cinza' if est != 'polpa' and (not (P['silica'] > 0).any()) else 'residuo'
        elif s == 'pyrolysis':
            if est in ('casca', 'polpa'):
                f = (S['Y'] * 1000 - S['A']) / (1000 - S['A'])
                P['gas'] += org * (1 - f)
                org = org * f
                est = 'carvao'
        elif s == 'bleaching':
            if est == 'polpa':
                P['licor'] += (org + min_) * (1 - S['b'])
                org = org * S['b']
                min_ = min_ * S['b']
    P[{'cinza': 'cinza', 'polpa': 'polpa', 'carvao': 'carvao', 'residuo': 'residuo', 'casca': 'residuo'}[est]] += org + min_
    return pd.DataFrame(P)
PRODUTOS = ['silica', 'polpa', 'carvao', 'cinza']
ROTAS = dict(queima=('burning', 'alkali'), pirolise=('pyrolysis',), pirolise_alcali=('pyrolysis', 'alkali'), cascata=('alkali',), cascata_pirolise=('alkali', 'pyrolysis'), cascata_branq=('alkali', 'bleaching'))

def simular(**k):
    S = entradas(**k)
    return (S, {n: calcular(r, S) for n, r in ROTAS.items()})

def faixa(D):
    return D.quantile([0.1, 0.5, 0.9]).T.set_axis(['P10', 'P50', 'P90'], axis=1)
