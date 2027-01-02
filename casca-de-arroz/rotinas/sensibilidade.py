import json
import numpy as np, pandas as pd
import biorrefinaria as B
ALVOS = [('queima', 'silica'), ('cascata', 'silica'), ('cascata', 'polpa'), ('cascata', 'lignina'), ('pirolise_alcali', 'silica'), ('pirolise_alcali', 'carvao')]
ENTRADAS = dict(C='Cellulose in husk', H='Hemicellulose in husk', L='Lignin in husk', A='Ash in husk', fC='Cellulose loss', fH='Hemicellulose removal', fL='Lignin removal', fA='Ash dissolved', x='SiO2 in ash', rl='Silica recovery, liquor', rc='Silica recovery, ash', rk='Silica recovery, char', Y='Biochar yield')

def influencia(S, R):
    L = []
    for r, p in ALVOS:
        y = R[r][p]
        for e in ENTRADAS:
            q = S[e].rank(method='first', pct=True)
            lo, hi = (y[q <= 0.1].median(), y[q > 0.9].median())
            if abs(hi - lo) > 2 or abs(y.corr(S[e], method='spearman')) > 0.1:
                L.append(dict(rota=r, produto=p, entrada=e, baixo=lo, alto=hi, mediana=y.median(), rho=y.corr(S[e], method='spearman')))
    return pd.DataFrame(L)

def sem_uma_fonte():
    base = {a: v[a[1]].median() for a, v in ((a, B.simular()[1][a[0]]) for a in ALVOS)}
    L = []
    K, b = B.fontes()
    G = {'composicao': list(K.index), 'remocoes': list(B.POLPA), 'cinza dissolvida': list(B.CINZA_DISS), 'SiO2 na cinza': list(B.SIO2_CINZA), 'silica do licor': list(B.CASCA), 'silica da cinza': list(B.CINZA), 'silica do biocarvao': list(B.CARVAO), 'biocarvao': list(b.index)}
    for g, ids in G.items():
        for i in ids:
            _, R = B.simular(fora={i})
            L.append(dict(grupo=g, fonte=i, **{f'{r}_{p}': R[r][p].median() - base[r, p] for r, p in ALVOS}))
    return (base, pd.DataFrame(L))

def convergencia(ns=(100, 300, 1000, 3000, 10000, 20000), reps=30):
    L = []
    for n in ns:
        for k in range(reps):
            _, R = B.simular(n=n, semente=1000 + k)
            for r, p in ALVOS:
                L.append(dict(n=n, rep=k, rota=r, produto=p, p50=R[r][p].median(), p10=R[r][p].quantile(0.1), p90=R[r][p].quantile(0.9)))
    return pd.DataFrame(L)

def caso_representativo(S, R):
    X = pd.concat([S[list('CHLAO')], *[R[r].add_prefix(r + '_') for r in ('queima', 'pirolise', 'pirolise_alcali', 'cascata')]], axis=1)
    X = X.loc[:, X.std() > 1]
    d = (((X - X.median()) / X.std()) ** 2).sum(axis=1)
    return int(d.idxmin())
