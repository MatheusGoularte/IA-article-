import argparse, csv, json, os, re, sqlite3, sys, threading, time, urllib.error, urllib.parse, urllib.request
import urllib.robotparser
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
AQUI = Path(__file__).resolve().parent
DADOS = AQUI / 'dados'
TEXTOS = DADOS / 'textos'
PDFS = DADOS / 'pdfs'
EMAIL = os.environ.get('EMAIL_CONTATO', '')
AGENTE = f"BancoCascaArroz/1.0 (pesquisa academica; {EMAIL or 'sem e-mail'})"
TERMOS = ['rice husk', 'rice husks', 'rice hull', 'rice hulls']
PAUSA = 2.0
_ultimo, _robos, _bloqueados, _travas = ({}, {}, set(), {})
_geral, _pdf = (threading.Lock(), threading.Lock())

def diz(t):
    linha = time.strftime('%d/%m %H:%M:%S ') + str(t)
    print(linha, flush=True)
    with open(DADOS / 'registro.txt', 'a', encoding='utf-8') as f:
        f.write(linha + '\n')

def banco():
    for p in (DADOS, TEXTOS, PDFS):
        p.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DADOS / 'banco.db')
    c.execute("CREATE TABLE IF NOT EXISTS artigos(\n        id TEXT PRIMARY KEY, doi TEXT, pmcid TEXT, titulo TEXT, ano INTEGER, revista TEXT, autores TEXT,\n        paises TEXT, tipo TEXT, aberto INTEGER, links TEXT, resumo TEXT, fonte TEXT,\n        situacao TEXT DEFAULT 'catalogado', motivo TEXT, extracao TEXT, conferencia TEXT)")
    c.execute('CREATE UNIQUE INDEX IF NOT EXISTS ix_doi ON artigos(doi) WHERE doi IS NOT NULL')
    c.execute('CREATE TABLE IF NOT EXISTS lotes(id TEXT PRIMARY KEY, situacao TEXT)')
    return c

def pegar(url, limite=60000000):
    host = urllib.parse.urlsplit(url).hostname or ''
    if host in _bloqueados:
        raise PermissionError(f'{host} recusou antes')
    with _geral:
        trava = _travas.setdefault(host, threading.Lock())
    for tentativa in range(3):
        with trava:
            espera = PAUSA - (time.time() - _ultimo.get(host, 0))
            if espera > 0:
                time.sleep(espera)
            _ultimo[host] = time.time()
        try:
            r = urllib.request.Request(url, headers={'User-Agent': AGENTE})
            with urllib.request.urlopen(r, timeout=60) as resp:
                return (resp.read(limite), resp.headers.get('Content-Type', ''))
        except urllib.error.HTTPError as e:
            if e.code in (429, 502, 503, 504) and tentativa < 2:
                pausa = e.headers.get('Retry-After') or ''
                time.sleep(min(120, int(pausa)) if pausa.isdigit() else 10 * (tentativa + 1))
                continue
            if e.code in (401, 403, 429):
                _bloqueados.add(host)
            raise
        except (urllib.error.URLError, TimeoutError):
            if tentativa == 2:
                raise
            time.sleep(5)

def permitido(url):
    p = urllib.parse.urlsplit(url)
    base = f'{p.scheme}://{p.netloc}'
    if base not in _robos:
        rp = urllib.robotparser.RobotFileParser()
        try:
            rp.parse(pegar(base + '/robots.txt', 500000)[0].decode('utf-8', 'replace').splitlines())
        except urllib.error.HTTPError as e:
            rp.parse([] if e.code == 404 else ['User-agent: *', 'Disallow: /'])
        except Exception:
            rp.parse(['User-agent: *', 'Disallow: /'])
        _robos[base] = rp
    return _robos[base].can_fetch(AGENTE, url)

def limpa_doi(d):
    return re.sub('^https?://(dx\\.)?doi\\.org/', '', d.strip().lower()) if d else None

def gravar(c, a):
    velho = None
    if a['doi']:
        velho = c.execute('SELECT id,pmcid,links FROM artigos WHERE doi=?', (a['doi'],)).fetchone()
    velho = velho or c.execute('SELECT id,pmcid,links FROM artigos WHERE id=?', (a['id'],)).fetchone()
    if velho:
        links = list(dict.fromkeys(json.loads(velho[2] or '[]') + a['links']))
        c.execute("UPDATE artigos SET pmcid=COALESCE(pmcid,?), links=?, aberto=MAX(COALESCE(aberto,0),?),\n                     paises=COALESCE(NULLIF(paises,''),?), resumo=COALESCE(resumo,?) WHERE id=?", (a['pmcid'], json.dumps(links), a['aberto'], a['paises'], a['resumo'], velho[0]))
        return 0
    c.execute('INSERT INTO artigos(id,doi,pmcid,titulo,ano,revista,autores,paises,tipo,aberto,links,resumo,fonte)\n                 VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)', (a['id'], a['doi'], a['pmcid'], a['titulo'], a['ano'], a['revista'], a['autores'], a['paises'], a['tipo'], a['aberto'], json.dumps(a['links']), a['resumo'], a['fonte']))
    return 1
FAIXAS = ['<2006', '2006-2012', '2013-2016', '2017-2019', '2020-2021', '2022-2022', '2023-2023', '2024-2024', '2025-2025', '>2025']

def catalogar_openalex(c, maximo):
    chave = os.environ.get('OPENALEX_API_KEY')
    c.execute('CREATE TABLE IF NOT EXISTS paginas(faixa TEXT PRIMARY KEY, proxima INTEGER, fim INTEGER)')
    n = 0
    for faixa in FAIXAS:
        pagina, fim = c.execute('SELECT proxima,fim FROM paginas WHERE faixa=?', (faixa,)).fetchone() or (1, 0)
        while not fim and n < maximo:
            q = {'filter': 'title.search:' + ' OR '.join((f'"{t}"' for t in TERMOS)) + f',publication_year:{faixa}', 'per-page': 200, 'page': pagina}
            if chave:
                q['api_key'] = chave
            d = json.loads(pegar('https://api.openalex.org/works?' + urllib.parse.urlencode(q))[0])
            for w in d['results']:
                gravar_openalex(c, w)
                n += 1
            fim = int(pagina * 200 >= d['meta']['count'] or not d['results'])
            pagina += 1
            c.execute('INSERT OR REPLACE INTO paginas VALUES(?,?,?)', (faixa, pagina, fim))
            c.commit()
            diz(f"OpenAlex {faixa}: pagina {pagina - 1}, {d['meta']['count']} trabalhos na faixa")

def openalex_completo(c):
    try:
        return c.execute('SELECT COUNT(*) FROM paginas WHERE fim=1').fetchone()[0] == len(FAIXAS)
    except sqlite3.OperationalError:
        return False

def gravar_openalex(c, w):
    locais = [w.get('best_oa_location') or {}] + (w.get('locations') or [])
    links = [x['pdf_url'] for x in locais if x.get('is_oa') and x.get('pdf_url')]
    inv = w.get('abstract_inverted_index') or {}
    pos = sorted(((i, p) for p, ii in inv.items() for i in ii))
    pm = (w.get('ids') or {}).get('pmcid') or ''
    m = re.search('(\\d+)/?$', pm)
    fonte = ((w.get('primary_location') or {}).get('source') or {}).get('display_name')
    aut = w.get('authorships') or []
    gravar(c, dict(id=w['id'].rsplit('/', 1)[-1], doi=limpa_doi(w.get('doi')), pmcid='PMC' + m.group(1) if m else None, titulo=w.get('title'), ano=w.get('publication_year'), revista=fonte, autores='; '.join((x['author']['display_name'] or '' for x in aut[:10])), paises='; '.join(sorted({p for x in aut for p in x.get('countries', [])})), tipo=w.get('type'), aberto=int(bool((w.get('open_access') or {}).get('is_oa'))), links=list(dict.fromkeys(links)), resumo=' '.join((p for _, p in pos)) or None, fonte='OpenAlex'))

def catalogar_europepmc(c, maximo):
    termo = ' OR '.join((f'TITLE:"{t}"' for t in TERMOS))
    cursor, n = ('*', 0)
    while n < maximo:
        q = {'query': f'({termo})', 'format': 'json', 'resultType': 'core', 'pageSize': min(1000, maximo), 'cursorMark': cursor}
        d = json.loads(pegar('https://www.ebi.ac.uk/europepmc/webservices/rest/search?' + urllib.parse.urlencode(q))[0])
        achados = d['resultList']['result']
        for w in achados:
            links = [u['url'] for u in (w.get('fullTextUrlList') or {}).get('fullTextUrl', []) if u.get('documentStyle') == 'pdf' and u.get('availabilityCode') in ('OA', 'F')]
            gravar(c, dict(id=f"{w['source']}{w['id']}", doi=limpa_doi(w.get('doi')), pmcid=w.get('pmcid'), titulo=w.get('title'), ano=int(w['pubYear']) if w.get('pubYear') else None, revista=((w.get('journalInfo') or {}).get('journal') or {}).get('title'), autores=w.get('authorString'), paises='', tipo=(w.get('pubTypeList') or {}).get('pubType', [''])[0], aberto=int(w.get('isOpenAccess') == 'Y'), links=links, resumo=w.get('abstractText'), fonte='Europe PMC'))
            n += 1
        c.commit()
        diz(f"Europe PMC: {n} de {d['hitCount']}")
        novo = d.get('nextCursorMark')
        if not achados or not novo or novo == cursor:
            break
        cursor = novo

def texto_xml(dados):
    raiz = ET.fromstring(dados)
    partes, tabelas = ([], [])

    def junta(e):
        return re.sub('\\s+', ' ', ''.join(e.itertext())).strip()

    def tabela(t):
        for x in (t.find('label'), t.find('caption')):
            if x is not None:
                tabelas.append(junta(x))
        for tr in t.iter('tr'):
            tabelas.append('\t'.join((junta(x) for x in tr if x.tag in ('td', 'th'))))
        pe = t.find('table-wrap-foot')
        if pe is not None:
            tabelas.append(junta(pe))
        tabelas.append('')

    def anda(e):
        if e.tag == 'table-wrap':
            return tabela(e)
        if e.tag in ('title', 'p'):
            for t in e.iter('table-wrap'):
                tabela(t)
            partes.append(junta(e))
            return
        for f in e:
            anda(f)
    corpo = raiz.find('.//body')
    if corpo is None:
        return ''
    for ab in raiz.findall('.//front//abstract'):
        anda(ab)
    anda(corpo)
    for ap in raiz.findall('.//floats-group'):
        anda(ap)
    return '\n'.join(partes) + '\n\nTABLES\n' + '\n'.join(tabelas)

def texto_pdf(caminho):
    import pymupdf
    with pymupdf.open(caminho) as d:
        t = '\n'.join((p.get_text(sort=True) for p in d))
    m = [x.start() for x in re.finditer('\\n\\s*(References|REFERENCES|Referências|REFERÊNCIAS)\\s*\\n', t)]
    return t[:m[-1]] if m and m[-1] > len(t) / 2 else t

def obter(ident, pmc, links):
    texto, erros = ('', [])
    for url in [f'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pmc&retmode=xml&id={pmc[3:]}', f'https://www.ebi.ac.uk/europepmc/webservices/rest/{pmc}/fullTextXML'] if pmc else []:
        if len(texto) > 5000:
            break
        try:
            texto = texto_xml(pegar(url)[0])
        except Exception as e:
            erros.append(f'XML: {e}')
    for url in json.loads(links or '[]')[:5]:
        if len(texto) > 5000:
            break
        try:
            if not permitido(url):
                erros.append(f'{url}: robots.txt nao permite')
                continue
            dados, _ = pegar(url)
            if not dados[:1024].lstrip().startswith(b'%PDF'):
                erros.append(f'{url}: nao e PDF')
                continue
            arq = PDFS / f'{ident}.pdf'
            arq.write_bytes(dados)
            with _pdf:
                texto = texto_pdf(arq)
        except Exception as e:
            erros.append(f'{url}: {e}')
    return (texto, erros)

def baixar(c, maximo):
    fila = c.execute("SELECT id,doi,pmcid,titulo,links FROM artigos WHERE situacao='catalogado'\n                        AND (aberto=1 OR pmcid IS NOT NULL) ORDER BY pmcid IS NULL, aberto DESC, ano DESC LIMIT ?", (maximo,)).fetchall()
    ok = 0
    diz(f'{len(fila)} artigos abertos na fila')
    with ThreadPoolExecutor(8) as grupo:
        futuros = {grupo.submit(obter, ident, pmc, links): (ident, doi, titulo) for ident, doi, pmc, titulo, links in fila}
        for i, f in enumerate(as_completed(futuros), 1):
            ident, doi, titulo = futuros[f]
            try:
                texto, erros = f.result()
            except Exception as e:
                texto, erros = ('', [str(e)])
            if len(texto) > 5000:
                (TEXTOS / f'{ident}.txt').write_text(f'ID: {ident}\nDOI: {doi}\nTITLE: {titulo}\n\n{texto}', encoding='utf-8', errors='replace')
                c.execute("UPDATE artigos SET situacao='texto', motivo=NULL WHERE id=?", (ident,))
                ok += 1
            else:
                c.execute("UPDATE artigos SET situacao='sem texto', motivo=? WHERE id=?", ('; '.join(erros)[:900] or 'sem link aberto', ident))
            c.commit()
            if i % 10 == 0 or i == len(fila):
                diz(f'{i} de {len(fila)}: {ok} com texto')

def norma(s):
    s = re.sub('[−–—‐]', '-', s).replace('·', '.')
    return re.sub('\\s+', ' ', s).strip().lower()

def numeros(s):
    out = []
    for m in re.findall('\\d+(?:[.,]\\d+)*', norma(s).replace('_', '').replace('^', ' ')):
        for x in {m.replace(',', ''), m.replace(',', '.')}:
            try:
                out.append(float(x))
            except ValueError:
                pass
    return out
CAMPOS = {'composicoes': ['celulose', 'hemicelulose', 'holocelulose', 'lignina', 'lignina_insoluvel', 'lignina_soluvel', 'cinza', 'silica', 'extrativos', 'umidade'], 'etapas': ['conc_valor', 'tempo_min', 'temp_C', 'rendimento_pct', 'remocao_lignina_pct', 'remocao_hemicelulose_pct', 'remocao_silica_pct', 'recuperacao_celulose_pct', 'pureza_pct', 'outro_resultado_valor'], 'usos': ['valor', 'valor_controle', 'teor_casca_pct']}

def conferir(d, texto):
    t, todos, out = (norma(texto), numeros(texto), [])
    for bloco, campos in CAMPOS.items():
        for i, r in enumerate(d.get(bloco) or []):
            trechos = [q for q in (r.get('quote'), r.get('quote_condicao'), r.get('quote_resultado')) if q and norma(q) in t]
            nt = [n for q in trechos for n in numeros(q)]
            for campo in campos:
                v = r.get(campo)
                if v is None:
                    continue
                if isinstance(v, bool) or not isinstance(v, (int, float)):
                    out.append([bloco, i, campo, str(v), 'nao e numero'])
                    continue
                alvos = [abs(v)] + ([abs(v) / 60, abs(v) / 1440] if campo == 'tempo_min' else []) + ([v + 273.15, v + 273] if campo == 'temp_C' else [])

                def tem(ns):
                    return any((abs(a - n) <= max(1e-06, 0.0001 * abs(a)) for a in alvos for n in ns))
                out.append([bloco, i, campo, v, 'no trecho' if tem(nt) else 'no artigo' if tem(todos) else 'NAO ACHADO'])
    return out

def exportar(c):
    pasta = AQUI / 'saida'
    pasta.mkdir(exist_ok=True)

    def tabela(nome, cab, linhas):

        def seguro(v):
            v = json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v
            return "'" + v if isinstance(v, str) and v.startswith(('=', '+', '-', '@')) else v
        with open(pasta / nome, 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f, delimiter=';')
            w.writerow(cab)
            w.writerows([[seguro(v) for v in r] for r in linhas])
    cat = 'id doi pmcid titulo ano revista autores paises tipo aberto fonte situacao motivo'.split()
    tabela('catalogo.csv', cat, c.execute('SELECT ' + ','.join(cat) + ' FROM artigos ORDER BY ano DESC'))
    lidos = [(i, json.loads(e), json.loads(k)) for i, e, k in c.execute('SELECT id,extracao,conferencia FROM artigos WHERE extracao IS NOT NULL')]
    for bloco in CAMPOS:
        chaves = list(dict.fromkeys((k for _, e, _ in lidos for r in e.get(bloco) or [] for k in r)))
        ruins = {(i, x[1]) for i, _, k in lidos for x in k if x[0] == bloco and x[4] in ('NAO ACHADO', 'nao e numero')}
        tabela(bloco + '.csv', ['id', 'registro', 'conferir'] + chaves, [[i, n, 'sim' if (i, n) in ruins else ''] + [r.get(k) for k in chaves] for i, e, _ in lidos for n, r in enumerate(e.get(bloco) or [])])
    tabela('usos_por_artigo.csv', ['id', 'uso_principal', 'tipo_uso', 'pais_da_casca'], [[i, e.get('uso_principal'), e.get('tipo_uso'), (e.get('origem') or {}).get('pais')] for i, e, _ in lidos])
    print('Tabelas gravadas em', pasta)

def situacao(c):
    for s, n in c.execute('SELECT situacao,COUNT(*) FROM artigos GROUP BY 1 ORDER BY 2 DESC'):
        diz(f'{n:7d}  {s}')
    diz(f"{c.execute('SELECT COUNT(*) FROM artigos').fetchone()[0]:7d}  total")
if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('etapa', choices=['catalogar', 'baixar', 'exportar', 'situacao'])
    p.add_argument('--max', type=int, default=10 ** 9)
    p.add_argument('--fonte', choices=['todas', 'openalex', 'europepmc'], default='todas')
    a = p.parse_args()
    con = banco()
    if a.etapa == 'catalogar':
        for nome, f in (('openalex', catalogar_openalex), ('europepmc', catalogar_europepmc)):
            if a.fonte in ('todas', nome):
                try:
                    f(con, a.max)
                except Exception as e:
                    print(f'{nome} parou: {e}')
        situacao(con)
    elif a.etapa == 'baixar':
        baixar(con, a.max)
        situacao(con)
    elif a.etapa == 'exportar':
        exportar(con)
    else:
        situacao(con)
