import json, re
import numpy as np, pandas as pd
import modelo_rotas as M
INERTE = re.compile('nitrogen|argon|inert|\\bN2\\b|\\bAr\\b|CO2|carbon dioxide|carboni[sz]|karboni|biochar|torref|oxygen-free|absence of (air|oxygen)|without air|pyroly|pir[oó]l', re.I)
AR = re.compile('\\bash(es|ed)?\\b|\\bRHA\\b|in air\\b|muffle|combust|burn|abu\\b|cinza', re.I)
BASE = re.compile('naoh|koh|hydroxide|hidr[oó]xido|k2co3|na2co3|carbonat|nh4oh|nh3|ammoni|ca\\(oh\\)2|\\bcao\\b|alkali|na2sio3|lioh', re.I)
ATIVA = re.compile('naoh|koh|hydroxide|k2co3|na2co3|zncl2|h3po4|phosphoric|zinc chlor', re.I)
SOLV = re.compile('polpa..o|etanol-?agua|ethanol-?water|organosolv', re.I)
SIG = {'banho ácido': 'acid', 'precipitação': 'acid', 'banho alcalino': 'alkali', 'queima': 'burning', 'pirólise': 'pyrolysis', 'hidrotérmico': 'hydrothermal', 'branqueamento': 'bleaching', 'solvente': 'solvent', 'enzimático': 'enzymatic', 'ativação': 'activation'}
_L = json.load(open('rotas_lidas.json'))
ORDEM_LIDA = {k: s.split() for g in _L.values() for k, s in g.items() if s} | {'W2193533348': ['acid', 'pyrolysis', 'alkali']}
FORA_PIROLISE = {'W7135112118'}

def etapa(r):
    g, rg, t = (r['op'], r['rg'], f"{r['trecho da condição']} {r['produto da etapa']}")
    re_ = str(r['reagente'])
    T = pd.to_numeric(r['temperatura (°C)'], errors='coerce')
    if g == 'pirólise' and r['id'] in FORA_PIROLISE:
        return 'solvent'
    if g in ('queima', 'pirólise') and ATIVA.search(re_) and (not (np.isfinite(T) and T < 300)):
        return 'activation'
    if g in ('queima', 'pirólise') and np.isfinite(T) and (T < 200):
        return None
    if g == 'queima' and INERTE.search(t) and (not AR.search(str(r['produto da etapa']))):
        return 'pyrolysis'
    if g == 'pirólise' and AR.search(t) and (not re.search('nitrogen|argon|inert|\\bN2\\b|biochar|char\\b|carbon', t, re.I)):
        return 'burning'
    if g == 'banho alcalino' and rg not in ('NaOH', 'KOH', 'NH4OH', 'Na2CO3') and (not BASE.search(re_)):
        return None if re_ not in ('nan', 'None', '') else 'alkali'
    if g == 'ativação':
        return 'activation' if ATIVA.search(re_) else None
    return SIG.get(g)

def preparar(E):
    E = E.copy()
    E['rg'] = E.apply(M.reagente, axis=1)
    E['op'] = E.apply(M.grupo, axis=1)
    E['s'] = E.apply(etapa, axis=1)
    return E[E['s'].notna()].sort_values(['id', 'ordem'])

def sequencia(g):
    vis, L = (set(), [])
    for s, rg in zip(g['s'], g['rg']):
        k = (s, rg if s in ('acid', 'alkali') else '', s == 'acid' and 'alkali' in L)
        if k not in vis:
            vis.add(k)
            L.append(s)
    return tuple((x for i, x in enumerate(L) if i == 0 or x != L[i - 1]))

def rotas(E):
    R = preparar(E).groupby('id').apply(sequencia, include_groups=False)
    for i, r in ORDEM_LIDA.items():
        if i in R.index:
            R[i] = tuple(r)
    return R
