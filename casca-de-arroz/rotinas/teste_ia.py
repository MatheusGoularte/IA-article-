import json, sys
import numpy as np, pandas as pd
import modelo_rotas as M

def resumo(ia, b, ids):
    ia, b = (ia.astype(float), b.astype(float))
    f = lambda x: [float(x.mean() * 100), *map(float, M.ic(x, ids) * 100)]
    return dict(ia=f(ia), regra=f(b), ganho=f(ia - b), n=len(ia), artigos=int(pd.Series(ids).nunique()))

def main():
    _, E = M.carregar()
    R = M.rota(E)
    S = {}
    for nome, alvo, cats, base in (('etapa', 'op', ['familia', 'op1', 'rg1', 'op2', 'rg2'], 'op1'), ('reagente', 'rg', ['familia', 'op', 'op1', 'rg1', 'op2', 'rg2'], 'op')):
        h = M.classif(R, alvo, cats, ['pos'], base)
        for k in ('1', '3'):
            S[f'{nome}_{k}'] = resumo(h['ia' + k], h['b' + k], R['id'].values)
    for alvo, log in (('T', False), ('t', True), ('conc', True)):
        D = R[~R['rg'].isin(['agua', 'nenhum', 'queima'])] if alvo == 'conc' else R
        D, z, p, b = M.regres(D, alvo, ['familia', 'op', 'rg', 'op1', 'rg1'], ['pos'], log)
        ea, eb = (abs(z - p), abs(z - b))
        lim = np.log10(2) if log else 20
        S[alvo] = resumo(ea <= lim, eb <= lim, D['id'].values)
        S[alvo]['erro'] = [float(ea.mean()), float(eb.mean())]
    json.dump(S, open('resultado_ia.json', 'w'))
    return S
if __name__ == '__main__':
    for k, v in main().items():
        print(k, {a: np.round(b, 1).tolist() for a, b in v.items()})
