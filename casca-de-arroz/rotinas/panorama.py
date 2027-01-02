import filtro as f, json, collections, pandas as pd
T = f.textos()
L = f.carregar()
C = pd.read_csv('catalogo.csv', sep=';', dtype=str).fillna('').set_index('id')
F = {i: f.filtrar(x, T[i]) for i, x in L.items()}
import re
U = {i: d for i, d in F.items() if d['elegivel'] and (not d['revisao']) and d['etapas']}
DUP = {}
_t = C.titulo.str.lower().str.replace('\\W+', ' ', regex=True).str.strip()
_g = collections.defaultdict(list)
for i in U:
    _g[_t[i]].append(i)
for t, v in _g.items():
    if len(v) > 1 and len(t) > 25:
        v.sort(key=lambda i: (C.doi[i] != '', C.tipo[i].lower() != 'preprint', len(U[i]['etapas'])), reverse=True)
        for i in v[1:]:
            DUP[i] = v[0]
U = {i: d for i, d in U.items() if i not in DUP}
_p = lambda s: re.sub('[\\W_]+', '', s or '').lower()
_TP = {i: _p(T[i]) for i in U}

def _acha(q, i):
    q = _p(q)
    n = len(q)
    if n < 15:
        return bool(q) and q in _TP[i]
    jan = [q[k:k + 30] for k in range(0, max(1, n - 29), 15)]
    return sum((j in _TP[i] for j in jan)) / len(jan) >= 0.5
for i, d in U.items():
    for e in d['etapas'] + d['composicoes']:
        e['trecho_ok'] = e['trecho_ok'] or _acha(e.get('quote_condicao') or e.get('quote'), i)
