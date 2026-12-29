import hashlib
import json
import numpy as np
import pandas as pd
from comum import ORIG, RAIZ, RES, TRAT

NOME = {"char": "Biochar", "oil": "Bio-óleo"}
MET = {"Media propria": "Média própria", "Equacao de Neves": "Neves et al.", "Regra termica": "Regra térmica", "CatBoost": "CatBoost",
       "CatBoost de efeitos mistos": "CatBoost misto", "HTS": "HTS", "HTS + CatBoost": "HTS + CatBoost", "Floresta aleatoria": "Floresta aleatória"}
T = []


def n(v, c=2, sinal=False):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "–"
    s = f"{v:+.{c}f}" if sinal else f"{v:.{c}f}"
    if float(s) == 0:
        s = s.replace("-", "").replace("+", "")
    return s.replace("-", "−").replace(".", ",")


def valor(v):
    if isinstance(v, str):
        try:
            v = float(v)
        except ValueError:
            return v
    return "–" if v is None or np.isnan(v) else f"{round(v, 2):g}".replace(".", ",")


def mil(v):
    return f"{int(v):,}".replace(",", ".")


def tabela(titulo, colunas, linhas, larguras, nota="", paisagem=False):
    T.append({"titulo": titulo, "colunas": colunas, "linhas": [[str(c) for c in l] for l in linhas], "larguras": larguras, "nota": nota, "paisagem": paisagem})


f = pd.read_csv(RES / "fluxo_dados.csv")
tabela("Número de ensaios e de rendimentos em cada etapa da preparação da base.", ["Etapa", "Ensaios", "Biochar", "Bio-óleo"],
       [[a, mil(b), mil(c), mil(d)] for a, (b, c, d) in zip(("Arquivo original", "Após retirar repetições", "Base tratada"), f[["linhas", "biochar", "bio_oleo"]].values)], [3600, 1800, 1800, 1800])
g = pd.read_csv(RES / "registro_correcoes.csv")
REGRAS = {"R1": ("Número gravado como texto convertido em valor numérico", "células"), "R2": ("Repetição exata de linha removida", "linhas"),
          "R3": ("Temperatura gravada em kelvin convertida para °C", "linhas"), "R4": ("Código de estudo trocado corrigido", "linhas"),
          "R5": ("Linha com temperatura sem correspondência verificável na fonte removida", "linhas"), "R6": ("Linha com temperatura abaixo de 200 °C removida", "linhas"),
          "R7": ("Nome da biomassa corrigido conforme a fonte", "linhas"), "R8": ("Rendimento de biochar abaixo do mínimo informado pela fonte removido", "valores"),
          "R9": ("Rendimento de bio-óleo divergente da extração independente removido", "valores")}
tabela("Regras de correção da base e número de alterações.", ["Regra", "Descrição", "Alterações", "Unidade"],
       [[k, a, str((g.regra == k).sum()), u] for k, (a, u) in REGRAS.items()], [900, 5700, 1300, 1100],
       "A regra R9 retirou os valores de estudos com mediana da diferença acima de 2 pontos percentuais em ao menos três ensaios e os valores isolados com diferença acima de 2 pontos.")
u = pd.read_csv(RES / "concordancia_entre_extracoes.csv")
tabela("Concordância entre a base principal e a extração independente nos ensaios comuns, antes das correções.", ["Produto", "Ensaios comuns", "Até 1 ponto (%)", "Até 2 pontos (%)", "Até 5 pontos (%)"],
       [[a, str(u[c].notna().sum())] + [n((u[c].dropna() <= k).mean() * 100, 1) for k in (1, 2, 5)] for a, c in (("Biochar", "dif_char"), ("Bio-óleo", "dif_oleo"))], [1800, 1800, 1800, 1800, 1800])
m = pd.read_csv(RES / "mae_por_metodo.csv")
cols = list(MET)[:7]
s = pd.read_csv(RES / "soma_erros_por_campanha.csv").groupby(["produto", "ensaios"]).campanha.nunique()
tabela("Erro absoluto médio (pontos percentuais) por método e número de ensaios próprios.", ["Produto", "Ensaios", "Campanhas"] + [MET[c] for c in cols],
       [[NOME[l.produto], str(l.ensaios), str(s[l.produto, l.ensaios])] + [n(l[c]) for c in cols] for _, l in m.iterrows()], [1200, 1000, 1300] + [1500] * 7,
       "Média de cinco sorteios de partição e três sorteios de ensaios próprios. A equação de Neves et al. foi aplicada só ao biochar.", True)
o = pd.read_csv(RES / "comparacoes_pareadas.csv")
tabela("Diferença entre o erro da regra térmica e o de cada método, calculada por campanha.", ["Produto", "Ensaios", "Método", "Diferença", "IC 95%", "Regra melhor (%)", "Campanhas", "Grupos"],
       [[NOME[l.produto], l.ensaios, MET[l.comparado_com], n(l.diferenca, 2, True), f"{n(l.ic_inf)} a {n(l.ic_sup)}", n(l.fracao_regra_melhor * 100, 0), l.campanhas, l.grupos] for l in o.itertuples()],
       [1000, 850, 1700, 1050, 1550, 900, 1150, 870], "Valores negativos indicam menor erro da regra. IC é o intervalo de confiança por reamostragem dos grupos.")
q = pd.read_csv(RES / "quantis_erro_regra.csv")
tabela("Quantis do erro absoluto da regra térmica (pontos percentuais).", ["Produto", "Ensaios próprios", "50%", "80%", "90%"],
       [[NOME[l.produto], str(l.ensaios)] + [n(l[c], 1) for c in ("0.5", "0.8", "0.9")] for _, l in q.iterrows()], [1800] * 5)
r = pd.read_csv(RES / "regra_final.csv")
tabela("Coeficientes da regra térmica ajustados com toda a base tratada.", ["Produto", "Ensaios", "Coeficiente", "Valor", "IC 95%"],
       [[NOME[l["produto"]], mil(l["n"]), b, n(l[b], 3), f"{n(l[b + '_inf'], 3)} a {n(l[b + '_sup'], 3)}"] for _, l in r.iterrows() for b in ("b1", "b2", "b3")], [1600, 1400, 1600, 1700, 2700])
z = pd.read_csv(RES / "resumo_primeiro_ensaio.csv")
ROT = {"perto_500": "Mais próximo de 500 °C, menos sorteado", "maior_T": "Maior temperatura, menos sorteado", "menor_T": "Menor temperatura, menos sorteado"}
ordem = ["0", "1-50", "51-100", "101-200", "201-300", ">300"]
lin = []
for p in ("char", "oil"):
    a = z[(z.produto == p) & (z.analise == "distancia")].set_index("nivel").loc[ordem]
    lin += [[NOME[p], f"Distância de {k.replace('-', ' a ') if k != '>300' else 'mais de 300'} °C", n(l.valor), f"{n(l.ic_inf)} a {n(l.ic_sup)}", int(l.campanhas)] for k, l in a.iterrows()]
    a = z[(z.produto == p) & (z.analise == "menos sorteado")]
    lin += [[NOME[p], ROT[l.nivel], n(l.valor, 2, True), f"{n(l.ic_inf)} a {n(l.ic_sup)}", l.campanhas] for l in a.itertuples()]
tabela("Erro da regra térmica com um ensaio próprio, por distância de temperatura e por critério de escolha do ensaio (pontos percentuais).", ["Produto", "Condição", "Valor", "IC 95%", "Campanhas"], lin, [1200, 3900, 1100, 1700, 1100],
       "Nas três últimas linhas de cada produto, o valor é a diferença de erro em relação a um ensaio sorteado.")
s = pd.read_csv(RES / "segunda_base_comparacoes.csv")
tabela("Teste na base PYRIS (bio-óleo), com estudos ausentes da base principal.", ["Ensaios", "Método", "Erro da regra", "Erro do método", "Diferença", "IC 95%", "Campanhas"],
       [[l.ensaios, MET[l.comparado_com], n(l.mae_regra), n(l.mae_comparado), n(l.diferenca, 2, True), f"{n(l.ic_inf)} a {n(l.ic_sup)}", l.campanhas] for l in s.itertuples()], [900, 1900, 1200, 1300, 1150, 1500, 1120])
x = pd.read_csv(RES / "mae_sem_correcao.csv").set_index(["produto", "ensaios"])
y = pd.read_csv(RES / "mae_com_correcao_sementes_1_a_3.csv").set_index(["produto", "ensaios"])
ms = ["Media propria", "Regra termica", "CatBoost", "HTS + CatBoost"]
tabela("Erro absoluto médio com e sem as correções da base, nos sorteios 1 a 3 (pontos percentuais).", ["Produto", "Ensaios", "Base"] + [MET[c] for c in ms],
       [[NOME[p], str(k), b] + [n(t.loc[(p, k), c]) for c in ms] for p, k in x.index for b, t in (("Corrigida", y), ("Sem correção", x))], [1100, 900, 1470, 1400, 1400, 1300, 1500],
       "A base sem correção teve apenas a conversão de números gravados como texto e a retirada de repetições exatas.")
a = pd.read_csv(RES / "efeito_da_particao.csv", header=[0, 1], index_col=[0, 1])
tabela("Desempenho do CatBoost, sem ensaio próprio, conforme a forma de separar treino e teste.", ["Produto", "Separação", "R²", "MAE"],
       [[NOME[p], {"aleatoria": "Aleatória por ensaio"}.get(t, "Por estudo e amostra"), f"{n(l['R2', 'mean'])} ± {n(l['R2', 'std'])}", f"{n(l['MAE', 'mean'])} ± {n(l['MAE', 'std'])}"] for (p, t), l in a.iterrows()], [1800, 3200, 2000, 2000],
       "Média e desvio-padrão de cinco sorteios.")
h = g[~g.regra.isin(["R1", "R2"])]
MOT = {"T": "Temperatura (°C)", "study": "Código do estudo", "feedstock": "Biomassa", "char": "Biochar (%)", "oil": "Bio-óleo (%)"}
REM = {"R5": "linha removida", "R6": "linha removida", "R8": "valor removido", "R9": "valor removido"}
bruto = pd.read_csv(TRAT / "base_sem_correcao.csv").set_index("linha")
lin = []
for (rg, c, vo, vf), k in h.fillna({"valor_final": "", "campo": ""}).groupby(["regra", "campo", "valor_original", "valor_final"], sort=False):
    linhas = sorted(k.linha_original)
    lin.append([rg, MOT[c], valor(vo), REM.get(rg) or valor(vf), "; ".join(map(str, linhas))])
lin.sort(key=lambda l: l[0])
tabela("Registro das correções das regras R3 a R9, com a linha do arquivo original.", ["Regra", "Campo", "Valor original", "Valor final", "Linhas do arquivo original"], lin, [800, 1900, 1500, 1600, 3270],
       "O número da linha é o da planilha original, com o cabeçalho na linha 1. As conversões de texto (R1) e as repetições (R2) estão na planilha de rastreabilidade.")
d = pd.read_csv(TRAT / "base_tratada.csv")
ref = pd.read_excel(ORIG / "SI_Data_References.xlsx").set_index("#")
lin = []
for e, k in d.groupby("study"):
    lin.append([e, " ".join(str(ref.loc[e, "Title"]).split()), k.doi.iloc[0] if isinstance(k.doi.iloc[0], str) else str(ref.loc[e, "Web Page Link"]), len(k), k.char.notna().sum(), k.oil.notna().sum()])
tabela("Estudos da base tratada, com o número de ensaios de cada um.", ["Código", "Título", "DOI ou endereço", "Ensaios", "Biochar", "Bio-óleo"], lin, [900, 6300, 3700, 1000, 1000, 1050], "", True)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


tabela("Fontes de dados e código, com a versão usada.", ["Fonte", "Endereço", "Versão", "Arquivo", "SHA-256"],
       [["Base principal", "https://doi.org/10.5281/zenodo.13645157", "2", "SI_Data.xlsx", sha(ORIG / "SI_Data.xlsx")],
        ["Lista de fontes", "https://doi.org/10.5281/zenodo.13645157", "2", "SI_Data_References.xlsx", sha(ORIG / "SI_Data_References.xlsx")],
        ["Extração independente", "https://github.com/Endex-pyro/biomass-pyrolysis-yield-prediction", "1c74fcb", "planilha de 442 ensaios", sha(ORIG / "conferencia_442_ensaios.xlsx")],
        ["Base PYRIS", "https://github.com/priamus-lab/PYRIS", "dd48453", "Pyris-with-references.xlsx", sha(ORIG / "Pyris-with-references.xlsx")],
        ["Código HTS", "https://github.com/17609858895/pyrolysis-yield-anchor-calibration", "fd49c4d", "scripts/hts.py", sha(RAIZ / "externos" / "hts.py")]],
       [1900, 4200, 1100, 2500, 4250], "", True)
(RES / "tabelas_suplementares.json").write_text(json.dumps(T, ensure_ascii=False))
print([(i + 1, len(t["linhas"]), sum(t["larguras"])) for i, t in enumerate(T)])
