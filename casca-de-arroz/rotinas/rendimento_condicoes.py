import itertools
import numpy as np, pandas as pd
from sklearn.ensemble import ExtraTreesRegressor, HistGradientBoostingRegressor
import modelo_rotas as M
import biorrefinaria as B
CASCA = {'W3177213324', 'W4387047877', 'W4384557757', 'W7213577488', 'W3127010222', 'W2992851562', 'W4406199252', 'W4362597806'}

def dados():
    E = pd.read_excel(B.ARQ, sheet_name='Etapas')
    n = lambda c: pd.to_numeric(E[c], errors='coerce')
    E['rg'] = E.apply(M.reagente, axis=1)
    E['conc'] = E.apply(M.conc_pct, axis=1).where(lambda s: s <= 60)
    E['T'] = n('temperatura (°C)')
    E['lt'] = np.log10(n('tempo (min)').clip(lower=1))
    E['lc'] = np.log10(E['conc'].clip(lower=0.1))
    y = E['rendimento (%)'].where(E['rendimento de quê'].eq('sílica, % da cinza ou da sílica disponível')).fillna(E['remoção de sílica (%)'])
    S = E[E['operação'].isin(['alkaline', 'silica dissolution']) & E['rg'].isin(['NaOH', 'KOH', 'Na2CO3']) & y.notna()].assign(y=y)
    S = S[S['T'].fillna(80) < 300]
    S['casca'] = S['id'].isin(CASCA).astype(int)
    S['koh'] = S['rg'].eq('KOH').astype(int)
    S['co3'] = S['rg'].eq('Na2CO3').astype(int)
    C = E[E['operação'].isin(['pyrolysis', 'calcination']) & E['rendimento de quê'].eq('biochar ou hydrochar, % da casca') & E['T'].notna()].assign(y=lambda d: d['rendimento (%)'], calc=lambda d: d['operação'].eq('calcination').astype(int))
    return dict(silica=(S, ['lc', 'T', 'lt', 'casca', 'koh', 'co3'], [1, 1, 1, 0, 0, 0]), biochar=(C, ['T', 'lt', 'calc'], [-1, -1, 0]))

def testar(D, f, mono):
    D = D.reset_index(drop=True)
    X = D[f]
    w = 1 / D.groupby('id')['id'].transform('size').values
    ids = D['id'].unique()
    P = {k: np.zeros(len(D)) for k in ('mediana', 'arvores', 'monotono')}
    for i in ids:
        te = (D['id'] == i).values
        tr = ~te
        m = X[tr].median()
        a, b = (X[tr].fillna(m), X[te].fillna(m))
        P['mediana'][te] = D[tr].groupby('id')['y'].median().median()
        P['arvores'][te] = ExtraTreesRegressor(400, min_samples_leaf=3, random_state=0, n_jobs=-1).fit(a, D['y'][tr], sample_weight=w[tr]).predict(b)
        P['monotono'][te] = HistGradientBoostingRegressor(max_iter=80, learning_rate=0.06, max_leaf_nodes=6, min_samples_leaf=6, l2_regularization=3, monotonic_cst=mono, random_state=0).fit(a, D['y'][tr], sample_weight=w[tr] * len(ids)).predict(b)
    return {k: float(pd.Series(abs(p - D['y'])).groupby(D['id']).mean().mean()) for k, p in P.items()} | dict(linhas=len(D), artigos=len(ids))
if __name__ == '__main__':
    for k, v in dados().items():
        print(k, {a: round(b, 1) for a, b in testar(*v).items()})
