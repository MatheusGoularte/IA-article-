import json, re, gzip, collections
import ler6
CIT = re.compile('\\[\\s*\\d+(\\s*[,–-]\\s*\\d+)*\\s*\\]|\\bet al\\b|\\((19|20)\\d\\d[a-z]?\\)|, (19|20)\\d\\d[a-z]?\\)', re.I)
COMP = re.compile('72\\s*%|72\\s*wt|klason|acid detergent|neutral detergent|gravimetric|determin\\w+ (of|the) (lignin|cellulose|holocell|hemicell|ash)|(lignin|cellulose|ash) (content )?was (determined|measured)', re.I)
CAMPOS = ('conc_valor', 'temp_C', 'tempo_min')
TUDO = ('operacao', 'reagente', *CAMPOS, 'conc_unidade', 'razao_liquido_solido', 'saida', 'rendimento_pct', 'remocao_lignina_pct', 'remocao_silica_pct', 'pureza_pct')

def numeros(s):
    return {float(n) for n in re.findall('\\d+(?:\\.\\d+)?', (s or '').replace(',', ', '))}

def formas(campo, v):
    return (v, v + 273, v + 273.15) if campo == 'temp_C' else (v, v / 60, v / 1440) if campo == 'tempo_min' else (v,)

def esta(campo, v, ns):
    return v is None or any((abs(x - n) < 0.011 for x in formas(campo, v) for n in ns))

def filtrar(x, texto):
    d = ler6.limpar(json.loads(json.dumps(x['dados']['bruto'])), texto)
    motivos = collections.Counter(analise=sum(('operacao' in f for f in d['descartados'])))
    quotes = {e.get('quote_condicao') or '' for e in d['etapas']}
    citados = sum((bool(CIT.search(q)) for q in quotes))
    d['citacao'] = round(citados / max(1, len(quotes)), 2)
    tit = (re.search('TITLE:\\s*(.{0,250})', texto, re.S) or [0, ''])[1]
    d['revisao'] = bool(re.search('review|progress (on|in)|recent (progress|advances)|kajian pustaka|state[- ]of[- ]the[- ]art|revis[aã]o|perspectives', tit, re.I) or re.search('\\b(this|present) (review|paper reviews)|review (article|paper)', texto[:3500], re.I)) or (len(quotes) >= 2 and d['citacao'] >= 0.9)
    d['conferir_origem'] = not d['revisao'] and len(quotes) >= 2 and (d['citacao'] >= 0.25)
    grupos = collections.defaultdict(list)
    for e in d['etapas']:
        grupos[e.get('quote_condicao') or ''].append(e)
    corrido = re.sub('\\s+', ' ', texto)
    boas, vistas = ([], set())
    for q, linhas in grupos.items():
        pos = corrido.find(re.sub('\\s+', ' ', q)[:60]) if q else -1
        perto = numeros(corrido[max(0, pos - 700):pos + len(q) + 700]) if pos >= 0 else numeros(q)
        variam = [c for c in CAMPOS if len({e.get(c) for e in linhas}) > 1]
        for e in linhas:
            if e.get('operacao') in ('calcination', 'pyrolysis') and (e.get('temp_C') or 999) <= 150:
                motivos['secagem'] += 1
                continue
            if COMP.search(q):
                motivos['analise'] += 1
                continue
            if len(linhas) > 8 and (not all((esta(c, e.get(c), perto) for c in variam))):
                motivos['serie_inventada'] += 1
                continue
            k = json.dumps([e.get(c) for c in TUDO])
            if k in vistas:
                motivos['repetida'] += 1
                continue
            vistas.add(k)
            e['par_incerto'] = len(variam) > 1 and len(linhas) > 3 and (not any((e.get(r) is not None for r in ('rendimento_pct', 'remocao_lignina_pct', 'remocao_silica_pct', 'pureza_pct'))))
            boas.append(e)
    d['etapas'] = boas
    d['motivos'] = dict(motivos)
    return d

def textos():
    T = {}
    for n in (1, 2):
        for l in gzip.open(f'trechos_{n}.jsonl.gz', 'rt'):
            x = json.loads(l)
            T[x['id']] = x['texto']
    return T

def carregar():
    import os
    L = {}
    for n in (1, 2):
        if os.path.exists(f'lido_{n}.jsonl'):
            for l in open(f'lido_{n}.jsonl'):
                x = json.loads(l)
                if 'dados' in x:
                    L[x['id']] = x
    return L
