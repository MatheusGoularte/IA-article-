import json, re, sys, threading, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from html import unescape
if sys.platform == 'win32':
    import ctypes
    ctypes.windll.kernel32.SetThreadExecutionState(2147483649)
import sqlite3
import banco_casca as b
import pymupdf
pymupdf.TOOLS.mupdf_display_errors(False)
HORAS = 11.5
FIM = time.time() + HORAS * 3600
if sys.platform == 'win32' and time.localtime().tm_hour != 9:
    t = time.localtime()
    FIM = time.mktime((t.tm_year, t.tm_mon, t.tm_mday + (t.tm_hour >= 9), 9, 0, 0, 0, 0, -1))
OUTROS = ['casca de arroz', 'cascas de arroz', 'cascarilla de arroz', 'cáscara de arroz', 'sekam padi', 'balle de riz', 'paddy husk', 'paddy husks', 'rice chaff']
CASCATA = 'cellulose OR lignin OR hemicellulose OR silica OR xylose OR nanocellulose OR delignification OR pretreatment OR pulping OR hydrolysis OR biorefinery OR lignocellulosic'
ALVO = re.compile('cellulos|celulos|lignin|silica|sílica|xylos|xilos|delignif|deslignif|pretreat|pulping|hydroly|hidr[oó]li|biorefin|nanocel|selulosa', re.I)
_simples = b.pegar

class Desvio(urllib.request.HTTPRedirectHandler):

    def redirect_request(self, req, fp, code, msg, headers, novo):
        host = urllib.parse.urlsplit(novo).hostname or ''
        if host in b._bloqueados:
            raise PermissionError(f'{host} recusou antes')
        if not b.permitido(novo):
            raise PermissionError(f'{host}: robots.txt nao permite')
        return super().redirect_request(req, fp, code, msg, headers, novo)
_abridor = urllib.request.build_opener(Desvio)

def espera_vez(host):
    if host in b._bloqueados:
        raise PermissionError(f'{host} recusou antes')
    with b._geral:
        trava = b._travas.setdefault(host, threading.Lock())
    with trava:
        falta = b.PAUSA - (time.time() - b._ultimo.get(host, 0))
        if falta > 0:
            time.sleep(falta)
        b._ultimo[host] = time.time()

def buscar(url):
    for tentativa in range(2):
        espera_vez(urllib.parse.urlsplit(url).hostname or '')
        try:
            r = urllib.request.Request(url, headers={'User-Agent': b.AGENTE})
            with _abridor.open(r, timeout=60) as resp:
                return (resp.read(60000000), resp.geturl())
        except urllib.error.HTTPError as e:
            if e.code in (502, 503, 504) and tentativa == 0:
                time.sleep(10)
                continue
            if e.code in (401, 403, 429):
                b._bloqueados.add(urllib.parse.urlsplit(e.geturl() or url).hostname or '')
            raise
        except (urllib.error.URLError, TimeoutError):
            if tentativa:
                raise
            time.sleep(5)

def pdf_da_pagina(html, base):
    for tag in re.findall('<meta\\b[^>]*>', html, re.I):
        if re.search('name\\s*=\\s*["\']citation_pdf_url["\']', tag, re.I):
            m = re.search('content\\s*=\\s*["\']([^"\']+)["\']', tag, re.I)
            if m:
                return urllib.parse.urljoin(base, unescape(m[1]).strip()).replace(' ', '%20')

def texto_html(html):
    x = re.sub('(?is)<(script|style|nav|header|footer|aside|noscript|svg)\\b.*?</\\1>', ' ', html)
    x = re.sub('(?i)</(p|div|h\\d|li|tr|section)>|<br\\s*/?>', '\n', x)
    x = unescape(re.sub('(?s)<[^>]+>', ' ', x))
    x = re.sub('[ \\t\\xa0]+', ' ', x)
    x = re.sub('\\n\\s*\\n+', '\n', x)
    ini = re.search('\\b(introduction|introdu[çc][ãa]o|introducci[óo]n|pendahuluan)\\b', x, re.I)
    fim = re.search('\\b(conclusions?|conclus[õo]es|conclus[ãa]o|conclusiones|kesimpulan|simpulan)\\b', x, re.I)
    return x if len(x) > 15000 and ini and fim else ''

def ler_pdf(ident, dados):
    arq = b.PDFS / f'{ident}.pdf'
    arq.write_bytes(dados)
    with b._pdf:
        return b.texto_pdf(arq)

def obter(ident, doi, pmc, links):
    texto, erros = ('', [])
    if pmc:
        try:
            texto = b.texto_xml(_simples(f'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pmc&retmode=xml&id={pmc[3:]}')[0])
        except Exception as e:
            erros.append(f'XML: {e}')
    fila = json.loads(links or '[]')[:5] + ([f'https://doi.org/{urllib.parse.quote(doi)}'] if doi else [])
    vistos = set()
    while fila and len(texto) <= 5000 and (len(vistos) < 9):
        url = fila.pop(0)
        if url in vistos:
            continue
        vistos.add(url)
        try:
            if not b.permitido(url):
                erros.append(f'{url}: robots.txt nao permite')
                continue
            dados, final = buscar(url)
            if dados[:1024].lstrip().startswith(b'%PDF'):
                texto = ler_pdf(ident, dados)
                if len(texto) <= 5000:
                    erros.append(f'{url}: PDF sem texto')
                continue
            html = dados[:5000000].decode('utf-8', 'replace')
            pdf = pdf_da_pagina(html, final)
            if pdf and pdf not in vistos:
                fila.insert(0, pdf)
            t = texto_html(html)
            if t and (not pdf):
                texto = t
            elif not pdf:
                erros.append(f'{url}: pagina sem texto completo')
        except Exception as e:
            erros.append(f'{url}: {e}')
    return (texto, erros)

def openalex(c, nome, filtro):
    c.execute('CREATE TABLE IF NOT EXISTS paginas2(faixa TEXT PRIMARY KEY, proxima INTEGER, fim INTEGER)')
    pag, fim = c.execute('SELECT proxima,fim FROM paginas2 WHERE faixa=?', (nome,)).fetchone() or (1, 0)
    while not fim:
        q = {'filter': filtro, 'per-page': 200, 'page': pag}
        d = json.loads(_simples('https://api.openalex.org/works?' + urllib.parse.urlencode(q))[0])
        for w in d['results']:
            b.gravar_openalex(c, w)
            i, doi = (w['id'].rsplit('/', 1)[-1], b.limpa_doi(w.get('doi')))
            r = c.execute('SELECT id,links FROM artigos WHERE id=? OR (doi IS NOT NULL AND doi=?)', (i, doi)).fetchone()
            pag_ab = [x['landing_page_url'] for x in w.get('locations') or [] if x.get('is_oa') and x.get('landing_page_url')]
            if r:
                c.execute('UPDATE artigos SET links=? WHERE id=?', (json.dumps(list(dict.fromkeys(json.loads(r[1] or '[]') + pag_ab))), r[0]))
        total = d['meta']['count']
        fim = int(pag * 200 >= total or not d['results'])
        pag += 1
        c.execute('INSERT OR REPLACE INTO paginas2 VALUES(?,?,?)', (nome, pag, fim))
        c.commit()
        b.diz(f'[2] OpenAlex {nome}: pagina {pag - 1}, {total} trabalhos')

def chave_titulo(t):
    return re.sub('\\W+', '', (t or '').lower())

def doaj(c):
    titulos = {chave_titulo(t) for t, in c.execute('SELECT titulo FROM artigos')}
    consultas = [f'bibjson.title:"{t}"' for t in OUTROS + ['rice hull', 'rice hulls', 'rice husks']] + [f'bibjson.title:"rice husk" AND bibjson.year:{a}' for a in range(2000, time.localtime().tm_year + 1)]
    novos = 0
    for q in consultas:
        pag = 1
        while True:
            d = json.loads(_simples('https://doaj.org/api/search/articles/' + urllib.parse.quote(q, safe='') + f'?pageSize=100&page={pag}')[0])
            for r in d['results']:
                x = r['bibjson']
                doi = next((b.limpa_doi(i.get('id')) for i in x.get('identifier', []) if (i.get('type') or '').lower() == 'doi'), None)
                if not doi and chave_titulo(x.get('title')) in titulos:
                    continue
                ano = str(x.get('year') or '')
                novos += b.gravar(c, dict(id='DOAJ' + r['id'], doi=doi or None, pmcid=None, titulo=x.get('title'), ano=int(ano) if ano.isdigit() else None, revista=(x.get('journal') or {}).get('title'), autores='; '.join((a.get('name') or '' for a in x.get('author', [])[:10])), paises='', tipo='article', aberto=1, links=[u['url'] for u in x.get('link', []) if u.get('url')], resumo=x.get('abstract'), fonte='DOAJ'))
            c.commit()
            if pag * 100 >= d['total'] or not d['results'] or pag >= 10:
                break
            pag += 1
    b.diz(f'[2] DOAJ: {novos} artigos novos')

def outro_rodando():
    linhas = [x for x in (b.DADOS / 'registro.txt').read_text(encoding='utf-8').splitlines() if '[2]' not in x]
    if not linhas or 'TERMINADO' in linhas[-1] or 'incompleto' in linhas[-1]:
        return False
    try:
        agora = time.localtime()
        t = time.strptime(f'{agora.tm_year} {linhas[-1][:14]}', '%Y %d/%m %H:%M:%S')
        idade = time.time() - time.mktime(t)
        return not 900 < idade < 30 * 86400
    except ValueError:
        return False

def baixar(c):
    novos = c.execute("SELECT id,doi,pmcid,titulo,links,resumo FROM artigos WHERE (aberto=1 OR pmcid IS NOT NULL)\n                         AND (situacao='catalogado' OR (situacao='sem texto' AND COALESCE(motivo,'') NOT LIKE 'v2 %'))").fetchall()
    novos.sort(key=lambda r: not ALVO.search(f'{r[3]} {r[5]}'))
    b.diz(f'[2] {len(novos)} artigos abertos na fila')
    ok = n = 0
    with ThreadPoolExecutor(12) as grupo:
        for k in range(0, len(novos), 120):
            if time.time() > FIM:
                b.diz('[2] Hora de parar')
                break
            fut = {grupo.submit(obter, r[0], r[1], r[2], r[4]): r for r in novos[k:k + 120]}
            for f in as_completed(fut):
                ident, doi, _, titulo, _, _ = fut[f]
                try:
                    texto, erros = f.result()
                except Exception as e:
                    texto, erros = ('', [str(e)])
                if len(texto) > 5000:
                    (b.TEXTOS / f'{ident}.txt').write_text(f'ID: {ident}\nDOI: {doi}\nTITLE: {titulo}\n\n{texto}', encoding='utf-8', errors='replace')
                    c.execute("UPDATE artigos SET situacao='texto', motivo=NULL WHERE id=?", (ident,))
                    ok += 1
                else:
                    c.execute("UPDATE artigos SET situacao='sem texto', motivo=? WHERE id=?", ('v2 ' + ('; '.join(erros)[:900] or 'sem link aberto'), ident))
                n += 1
                c.commit()
                if n % 10 == 0 or n == len(novos):
                    b.diz(f'[2] {n} de {len(novos)}: {ok} com texto')

def tentar(nome, f, *a):
    try:
        f(*a)
    except Exception as e:
        b.diz(f'[2] {nome} parou: {type(e).__name__}: {e}')

def main():
    b.banco().close()
    c = sqlite3.connect(b.DADOS / 'banco.db', timeout=120)
    b.diz('[2] Etapa 2 iniciada, vai ate ' + time.strftime('%d/%m %H:%M', time.localtime(FIM)))
    tentar('OpenAlex outros nomes', openalex, c, 'outros nomes', 'title.search:' + ' OR '.join((f'"{t}"' for t in OUTROS)))
    tentar('OpenAlex resumo', openalex, c, 'resumo', 'title_and_abstract.search:(' + ' OR '.join((f'"{t}"' for t in b.TERMOS)) + f') AND ({CASCATA}),is_oa:true')
    tentar('DOAJ', doaj, c)
    while outro_rodando():
        time.sleep(60)
    tentar('Recuperar', b.recuperar, c)
    b._bloqueados.clear()
    baixar(c)
    tentar('Exportar', b.exportar, c)
    b.situacao(c)
    b.diz('[2] ETAPA 2 TERMINADA')
if __name__ == '__main__':
    main()
