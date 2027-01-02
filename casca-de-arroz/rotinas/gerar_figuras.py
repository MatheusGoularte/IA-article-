import json, sys
import numpy as np, pandas as pd
import matplotlib
matplotlib.use('Agg')
import modelo_rotas as M, ciclo as Y, biorrefinaria as B, sensibilidade as Z
import figuras as F, figuras_ciclo as C, fluxograma as G

def validacao(S, R):
    s, r = B.simular(comp=[35.6, 13.6, 23.4, 15.7], fora=B.DANKOOK)
    L = []
    for nome, x, medido, un, proprio, c in (('Solids after alkali', r['cascata']['polpa'], 355, 'kg/t', False, 0), ('Silica recovered', r['cascata']['silica'], 143, 'kg/t', False, 0), ('Bleached pulp (predicted),\nnanofibrils (measured)', r['cascata_branq']['polpa'], 273, 'kg/t', False, 0), ('Pulping yield', R['cascata']['polpa'] / 10, 59.4, '%', True, 1), ('Lignin removal', S['fL'] * 100, 63.6, '%', True, 1), ('Ash removal', S['fA'] * 100, 90.8, '%', True, 1)):
        a, m, b = np.percentile(x, [10, 50, 90])
        L.append(dict(nome=nome, medido=medido, proprio=proprio, p10=a, p50=m, p90=b, txt=f'{medido:.{c}f}; {m:.{c}f} ({a:.{c}f} to {b:.{c}f}) {un}'))
    return L

def main(pasta='.'):
    A, E = M.carregar()
    R = M.rota(E)
    D = Y.rotas_dos_artigos()
    K = pd.read_excel(M.ARQ, sheet_name='Composições')
    K = K[(K['casca bruta'] == 'sim') & K['situação'].isin(['casca bruta conferida, medida no artigo', 'conferida artigo a artigo'])]
    L = pd.read_csv('postos_cruzada.csv')
    V = pd.read_csv('varredura_rotas.csv')
    V['produtos'] = V['produtos'].fillna('')
    N = json.load(open('rotas_futuras.json'))
    S, Q = B.simular()
    F.PARTE.update({k: 100 * np.mean([s in r for r in D['rota']]) for k, s in (('banho ácido', 'acid'), ('banho alcalino', 'alkali'), ('queima', 'burning'))})
    n = dict(registros=25272, texto=7264, lidos=1526, artigos=len(A), etapas=9635, acerto=94, f1=90, seq=len(D), distintas=D['rota'].nunique(), recentes=int((D['ano'] > 2023).sum()), varridas=len(V), testadas=int((V['artigos'] > 0).sum()), desfechos=V.loc[V['produtos'] != '', 'produtos'].nunique(), futuras=N['ia'][199], surgiram=N['surgiram'], sorteios=B.N)
    f = lambda i: f'{pasta}/figure_{i}.png'
    C.figura_ciclo(f(1), n)
    F.figura_ia(R, f(2))
    F.figura_casca(R, K, f(3))
    F.figura_rotas(A, D, f(4))
    C.figura_ranking(f(5), L, N, V)
    G.main(f(6))
    C.figura_sensibilidade(f(7), Z.influencia(S, Q), None, validacao(S, Q))
    C.figura_mapa(f(8), V)
if __name__ == '__main__':
    main(*sys.argv[1:])
