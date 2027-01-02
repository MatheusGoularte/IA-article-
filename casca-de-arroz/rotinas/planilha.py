from panorama import *
import ler6, re
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter as col
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE as RUIM
G = json.load(open('gabarito.json'))
DB = json.load(open('leitura_inicial.json'))
V5 = {}
for n in ('v5_ajuste.jsonl', 'v5_prova.jsonl'):
    for l in open(n):
        x = json.loads(l)
        V5[x['id']] = x['dados']
porpmc = {p: i for i, p in C.pmcid.items() if p}
MAT = re.compile('^(nano|micro|bio)?\\s*-?\\s*(nanopart[ií]culas de |nanocristais de )?(s[ií]lica|celulose|lignina|a[çc][uú]car|xilose|glicose|cinza|nanocelulose|nanos[ií]lica|microcelulose|silicato)', re.I)
lim = lambda v: RUIM.sub(' ', v)[:32000] if isinstance(v, str) else v
TIPO = {'commodity': 'commodity', 'aplicacao': 'aplicação', 'nenhum': 'não definido', None: 'não definido'}
RV = json.load(open('revisao_2.json'))
NOME = {'silica_da_cinza': 'sílica, % da cinza ou da sílica disponível', 'silica_da_casca': 'sílica, % da casca', 'cinza': 'cinza, % da casca', 'carvao_solido': 'biochar ou hydrochar, % da casca', 'bio_oleo': 'bio-óleo, % da casca', 'carvao_ativado': 'carvão ativado', 'celulose_polpa': 'celulose ou polpa', 'nanocelulose': 'nanocelulose', 'lignina': 'lignina', 'acucar_ou_fermentado': 'açúcar ou fermentado', 'outro_produto': 'outro produto', 'nao_e_rendimento': 'não é rendimento do processo', 'indefinido': 'não definido'}
A, E, K, US, DESC, FORA = ([], [], [], [], [], [])

def artigo(i, cid, d, origem):
    c = C.loc[cid]
    doi = c.doi
    link = 'https://doi.org/' + doi if doi else 'https://pmc.ncbi.nlm.nih.gov/articles/' + c.pmcid if c.pmcid else 'https://openalex.org/' + cid if re.match('W\\d+$', cid) else ''
    A.append([i, c.titulo, int(c.ano) if str(c.ano).isdigit() else c.ano, c.revista, c.autores, doi, link, d.get('pais_da_casca'), d.get('uso_principal'), TIPO.get(d.get('tipo_uso'), 'não definido'), len(d['etapas']), len(d['composicoes']), len(d.get('usos') or []), origem, 'sim' if d.get('conferir_origem') else 'não', 'sim' if d.get('tipo_uso') == 'aplicacao' and MAT.match(d.get('uso_principal') or '') else 'não'])
    return doi
for i, d in U.items():
    doi = artigo(i, i, d, 'leitura automática')
    for n, e in enumerate(d['etapas'], 1):
        ok = e['trecho_ok'] and (not e['par_incerto']) and (not d['conferir_origem']) and (e.get('reagente') or e.get('temp_C') is not None)
        E.append([i, doi, n, e.get('rota'), e.get('operacao'), e.get('reagente'), ler6.classe(e), e.get('conc_valor'), e.get('conc_unidade'), e.get('temp_C'), e.get('tempo_min'), e.get('razao_liquido_solido'), e.get('saida'), e.get('rendimento_pct'), e.get('remocao_lignina_pct'), e.get('remocao_silica_pct'), e.get('pureza_pct'), 'sim' if ok else 'não', 'sim' if e['par_incerto'] else 'não', 'sim' if e['trecho_ok'] else 'não', e.get('quote_condicao'), e.get('quote_resultado'), 'leitura automática', NOME.get(RV['rend'].get(f'{i}|{n - 1}')), RV['pur'].get(f'{i}|{n - 1}')])
    for nc, c in enumerate(d['composicoes']):
        sit = RV['comp'].get(f'{i}|{nc}', 'não conferida')
        if sit.endswith('sem valor'):
            continue
        v = [c.get(k) for k in ('celulose', 'hemicelulose', 'lignina', 'cinza', 'silica', 'extrativos')]
        s = sum((x or 0 for x in (v[0], v[1], v[2], max(v[3] or 0, v[4] or 0), v[5])))
        K.append([i, doi, c.get('amostra'), 'sim' if c.get('casca_bruta') else 'não', *v, round(s, 1), 'conferir' if s > 105 or any(((x or 0) > 100 or (x or 0) < 0 for x in v)) else 'ok', 'sim' if c.get('medido_neste_artigo') else 'não', c.get('quote'), 'leitura automática', sit])
    for u in d['usos']:
        US.append([i, doi, u.get('produto'), u.get('aplicacao'), u.get('tratamento_casca'), u.get('teor_casca_pct'), u.get('propriedade'), u.get('valor'), u.get('unidade'), u.get('valor_controle'), u.get('quote'), 'leitura automática'])
    for x in d['descartados']:
        DESC.append([i, doi, 'etapa' if 'operacao' in x else 'composição', 'análise de laboratório' if 'operacao' in x else 'faixa geral, valor citado, outra biomassa ou pureza de produto', x.get('reagente') or x.get('amostra'), x.get('quote_condicao') or x.get('quote')])
    m = d['motivos']
    for k, t in (('repetida', 'linha repetida'), ('serie_inventada', 'série de valores que não está no texto'), ('secagem', 'secagem, não é processo')):
        if m.get(k):
            DESC.append([i, doi, 'etapa', t, f'{m[k]} linhas', ''])
for g, d in G.items():
    if not d['elegivel'] or not d['etapas']:
        continue
    cid = porpmc[g]
    v = V5.get(g, {})
    d = dict(d, usos=DB[g].get('usos') or [], uso_principal=v.get('uso_principal'), tipo_uso=v.get('tipo_uso'))
    o = 'conferido artigo a artigo'
    doi = artigo(g, cid, d, o)
    for n, e in enumerate(d['etapas'], 1):
        E.append([g, doi, n, e.get('rota'), e.get('operacao'), e.get('reagente'), ler6.classe(e), e.get('conc_valor'), e.get('conc_unidade'), e.get('temp_C'), e.get('tempo_min'), e.get('razao_liquido_solido'), e.get('saida'), e.get('rendimento_pct'), e.get('remocao_lignina_pct'), e.get('remocao_silica_pct'), e.get('pureza_pct'), 'sim', 'não', 'sim', e.get('quote_condicao'), e.get('quote_resultado'), o, 'não definido' if e.get('rendimento_pct') is not None else None, None])
    for c in d['composicoes']:
        v = [c.get('celulose'), c.get('hemicelulose'), c.get('lignina') if c.get('lignina') is not None else c.get('lignina_insoluvel'), c.get('cinza'), c.get('silica'), c.get('extrativos')]
        s = sum((x or 0 for x in (v[0], v[1], v[2], max(v[3] or 0, v[4] or 0), v[5])))
        K.append([g, doi, c.get('amostra'), 'sim' if c.get('bruta') else 'não', *v, round(s, 1), 'conferir' if s > 105 else 'ok', 'sim', c.get('quote'), o, 'conferida artigo a artigo'])
    for u in d['usos']:
        US.append([g, doi, u.get('produto'), u.get('aplicacao'), u.get('tratamento_casca'), u.get('teor_casca_pct'), u.get('propriedade'), u.get('valor'), u.get('unidade'), u.get('valor_controle'), u.get('quote'), o])
for i in T:
    if i in U:
        continue
    mot = 'leitura falhou' if i not in F else 'repetido de ' + DUP[i] if i in DUP else 'revisão' if F[i]['revisao'] else 'não processa a casca' if not F[i]['elegivel'] else 'sem etapa aproveitável'
    FORA.append([i, C.titulo[i], C.ano[i], C.doi[i], mot])
R3 = json.load(open('revisao_3.json'))
R4 = json.load(open('revisao_4.json'))
REP = dict(R3['rep'], **R4['rep'], W2510465162='W2462322771', DOAJ568693499bfa44efb18fdc8a791e53c4='W955241608')
TIT = {a[0]: a for a in A}
for i, j in REP.items():
    if i in TIT:
        a = TIT[i]
        FORA.append([i, a[1], a[2], a[5], 'repetido de ' + j])
A = [a for a in A if a[0] not in REP]
E = [a for a in E if a[0] not in REP]
K = [a for a in K if a[0] not in REP]
US = [a for a in US if a[0] not in REP]
DESC = [a for a in DESC if a[0] not in REP]
for a in A:
    if a[0] in R3['comm']:
        a[9] = R3['comm'][a[0]]
        a[15] = 'conferido'
CAB_E = ['id', 'DOI', 'ordem', 'rota', 'operação', 'reagente', 'classe do reagente', 'concentração', 'unidade', 'temperatura (°C)', 'tempo (min)', 'líquido:sólido', 'produto da etapa', 'rendimento (%)', 'remoção de lignina (%)', 'remoção de sílica (%)', 'pureza (%)', 'pronto para o modelo', 'combinação incerta', 'trecho achado no texto', 'trecho da condição', 'trecho do resultado', 'origem da leitura', 'rendimento de quê', 'pureza de sílica aceita']
POS = {(a[0], a[2]): a for a in E}
COR = []
for i, o, c, antes, depois, m in R4['etapas']:
    a = POS[i, o]
    k = CAB_E.index(c)
    assert a[k] == antes or (antes is not None and (not isinstance(antes, str)) and (abs(float(a[k]) - antes) < 1e-06)), (i, o, c, a[k], antes)
    a[k] = depois
    COR.append([i, a[1], o, c, antes, '(apagado)' if depois is None else depois, m])
P = []
for n in ('conferencia_cega2.json', 'conferencia_final.json'):
    for i, k, c, v, ok in json.load(open(n)):
        P.append([i, C.titulo.get(i, ''), k.replace('concentracao', 'concentração'), c, None if k == 'reagente' else v, 'certo' if ok else 'errado', {'conferencia_cega2.json': 'prova 1 (15 artigos)', 'conferencia_final.json': 'prova 2 (25 artigos)'}[n]])
AB = [('Artigos', ['id', 'título', 'ano', 'revista', 'autores', 'DOI', 'link', 'país da casca', 'uso principal', 'commodity ou aplicação', 'nº etapas', 'nº composições', 'nº usos', 'origem da leitura', 'conferir se o dado é do próprio artigo', 'commodity conferido'], A, [14, 60, 7, 28, 30, 26, 34, 14, 34, 16, 10, 12, 9, 22, 18, 14]), ('Etapas', ['id', 'DOI', 'ordem', 'rota', 'operação', 'reagente', 'classe do reagente', 'concentração', 'unidade', 'temperatura (°C)', 'tempo (min)', 'líquido:sólido', 'produto da etapa', 'rendimento (%)', 'remoção de lignina (%)', 'remoção de sílica (%)', 'pureza (%)', 'pronto para o modelo', 'combinação incerta', 'trecho achado no texto', 'trecho da condição', 'trecho do resultado', 'origem da leitura', 'rendimento de quê', 'pureza de sílica aceita'], E, [14, 24, 7, 18, 18, 22, 14, 12, 12, 12, 10, 10, 22, 12, 12, 12, 10, 12, 12, 12, 60, 50, 22, 34, 14]), ('Composições', ['id', 'DOI', 'amostra', 'casca bruta', 'celulose (%)', 'hemicelulose (%)', 'lignina (%)', 'cinza (%)', 'sílica (%)', 'extrativos (%)', 'soma (%)', 'conferência da soma', 'medido no artigo', 'trecho', 'origem da leitura', 'situação'], K, [14, 24, 30, 10, 11, 13, 11, 10, 10, 12, 10, 13, 12, 60, 22, 44]), ('Usos', ['id', 'DOI', 'produto', 'aplicação', 'tratamento da casca', 'teor de casca (%)', 'propriedade', 'valor', 'unidade', 'valor do controle', 'trecho', 'origem da leitura'], US, [14, 24, 30, 30, 26, 12, 28, 10, 14, 12, 60, 22]), ('Descartados', ['id', 'DOI', 'tipo', 'motivo', 'o que era', 'trecho'], DESC, [14, 24, 12, 42, 34, 70]), ('Artigos fora', ['id', 'título', 'ano', 'DOI', 'motivo'], FORA, [14, 80, 7, 28, 30]), ('Correções', ['id', 'DOI', 'ordem da etapa', 'coluna', 'valor antes', 'valor depois', 'motivo'], COR, [14, 26, 10, 24, 16, 20, 70]), ('Prova', ['id', 'título', 'dado', 'classe do reagente', 'valor (temperatura em °C, tempo em min)', 'resultado', 'amostra'], P, [14, 60, 14, 16, 20, 12, 22])]
wb = Workbook()
w0 = wb.active
w0.title = 'Leia-me'
for nome, cab, lin, larg in AB:
    w = wb.create_sheet(nome)
    w.append(cab)
    for r in lin:
        w.append([lim(x) for x in r])
    for r in w.iter_rows(min_row=2):
        for c in r:
            c.font = Font(name='Arial', size=9)
            if isinstance(c.value, str) and c.value.startswith('='):
                c.value = "'" + c.value
                c.data_type = 's'
    for k, c in enumerate(w[1]):
        c.font = Font(name='Arial', size=9, bold=True, color='FFFFFF')
        c.fill = PatternFill('solid', fgColor='1F4E3D')
        c.alignment = Alignment(wrap_text=True, vertical='center')
        w.column_dimensions[col(k + 1)].width = larg[k]
    w.row_dimensions[1].height = 42
    w.freeze_panes = 'C2'
    w.auto_filter.ref = f'A1:{col(len(cab))}{len(lin) + 1}'
L = [['Banco de dados da casca de arroz', None], ['Valorização em cascata: composição, condições de processo, produtos e usos extraídos da literatura', None], [None, None], ['Números do banco', None], ['Artigos no banco', '=COUNTA(Artigos!A:A)-1'], ['Etapas de processo', '=COUNTA(Etapas!A:A)-1'], ['Etapas prontas para o modelo', '=COUNTIF(Etapas!R:R,"sim")'], ['Composições', "=COUNTA('Composições'!A:A)-1"], ['Registros de uso', '=COUNTA(Usos!A:A)-1'], ['Artigos em que o produto é commodity', '=COUNTIF(Artigos!J:J,"commodity")'], ['Artigos com aplicação', '=COUNTIF(Artigos!J:J,"aplicação")'], ['Artigos lidos que ficaram fora', "=COUNTA('Artigos fora'!A:A)-1"], [None, None], ['Acerto medido nos valores de 40 artigos sorteados (aba Prova)', None]]
for k in ('reagente', 'concentração', 'temperatura', 'tempo'):
    L.append([k.capitalize(), f'=COUNTIFS(Prova!C:C,"{k}",Prova!F:F,"certo")/COUNTIF(Prova!C:C,"{k}")'])
L += [[None, None], ['Caminho dos dados', None]] + [[t, None] for t in ('1. Busca em bases abertas: 25.272 registros catalogados, 14.410 de acesso aberto, 7.264 com texto completo baixado.', '2. Seleção: 1.463 artigos com tratamento ou fracionamento da casca, mais 63 artigos lidos antes e conferidos um a um.', '3. Extração: modelo de linguagem aberto (Gemma 4, 26B), com regra fixa; cada valor traz o trecho do artigo de onde saiu.', '4. Filtros automáticos: análise de laboratório, secagem, linhas repetidas, séries que não estão no texto, revisões. Tudo o que saiu está em Descartados e Artigos fora.', '5. Prova: 40 artigos sorteados fora do grupo de ajuste, valores comparados com o texto do artigo.')]
L += [[None, None], ['Como usar', None]] + [[t, None] for t in ('Commodity: o artigo só extrai ou purifica o material. Aplicação: o material é usado em algo.', '"Combinação incerta" = sim: os níveis testados estão certos, mas a combinação entre eles pode não ter sido feita. Não usar no treino.', '"Commodity conferido": artigos em que o produto principal é o próprio material (sílica, celulose, lignina); a classificação foi revista pelo título e pelo uso registrado.', 'Composição da casca bruta: todas as linhas foram lidas uma a uma; usar as que têm situação "casca bruta conferida".', 'Rendimento: usar só com a coluna "rendimento de quê" preenchida com um produto. Numa amostra nova, 26 de 28 estavam certos.', 'Pureza: usar só com "pureza de sílica aceita" = sim. Numa amostra nova, 19 de 20 estavam certos.', 'Remoção de lignina e de sílica: as 166 linhas foram lidas uma a uma pelo trecho; o que estava errado foi corrigido ou apagado e está na aba Correções. Muitos valores comparam teores, sem descontar a perda de massa.', 'Usos ainda não foram conferidos.', 'A prova mede se o valor anotado está certo. Não mede o que deixou de ser anotado.')]
for r in L:
    w0.append(r)
w0.column_dimensions['A'].width = 110
w0.column_dimensions['B'].width = 14
TIT = {'Números do banco', 'Acerto medido nos valores de 40 artigos sorteados (aba Prova)', 'Caminho dos dados', 'Como usar'}
for r in w0.iter_rows():
    for c in r:
        c.font = Font(name='Arial', size=10, bold=c.value in TIT)
        c.alignment = Alignment(wrap_text=True, vertical='top')
    if isinstance(r[1].value, str):
        r[1].number_format = '0.0%' if 'Prova!' in r[1].value else '#,##0'
w0['A1'].font = Font(name='Arial', size=14, bold=True)
wb.save('Banco_Casca_de_Arroz.xlsx')
print({n: len(l) for n, _, l, _ in AB})
print(collections.Counter((x[11] for x in K)), collections.Counter((r[4].split(' de ')[0] for r in FORA)), collections.Counter((r[17] for r in E)), collections.Counter((r[9] for r in A)))
