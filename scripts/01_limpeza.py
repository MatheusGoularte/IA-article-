import numpy as np
import pandas as pd
from comum import ORIG, TRAT, RES, doi

NOMES = {"Feed Stock Type": "feedstock", "Carbon": "C", "Hydrogen": "H", "Nitrogen": "N", "Oxygen": "O",
         "Raw Material Supply (g)": "mass_g", "Temperature (C )": "T", "Residence Time (min)": "RT",
         "Gas Flow Rate (L/min)": "GFR", "Heating Rate (C/min)": "HR", "Moisture (%)": "M", "VM": "VM",
         "Ash": "Ash", "FC": "FC", "Particle Size (mm)": "PS", "Biochar Yield (%)": "char",
         "Bio Oil Yield (%)": "oil", "References 1": "ref1", "References 2": "ref2"}
NUMERICAS = ["C", "H", "N", "O", "mass_g", "T", "RT", "GFR", "HR", "M", "VM", "Ash", "FC", "PS", "char", "oil"]
AMOSTRA = ["feedstock", "C", "H", "N", "O", "M", "VM", "Ash", "FC"]
registro = []


def anotar(d, idx, regra, acao, motivo, campo="", antes=None, depois=None):
    for i in idx:
        registro.append({"linha_original": int(d.loc[i, "linha"]), "regra": regra, "acao": acao, "campo": campo,
                         "valor_original": d.loc[i, antes] if antes in d.columns else antes,
                         "valor_final": depois(i) if callable(depois) else depois, "motivo": motivo})


def numero(v):
    if not isinstance(v, str):
        return v
    s = "".join(v.split())
    while ".." in s:
        s = s.replace("..", ".")
    try:
        return float(s)
    except ValueError:
        return np.nan


def chave_amostra(d):
    return pd.factorize(d[AMOSTRA].map(str).agg("|".join, axis=1))[0]


def componentes(d):
    pai = {}

    def raiz(a):
        pai.setdefault(a, a)
        while pai[a] != a:
            a = pai[a]
        return a
    for s, k in zip(d.study, d["sample"]):
        a, b = raiz(("s", s)), raiz(("k", k))
        if a != b:
            pai[a] = b
    return pd.factorize(np.array([str(raiz(("s", s))) for s in d.study], dtype=object))[0]


bruto = pd.read_excel(ORIG / "SI_Data.xlsx")
d = bruto.rename(columns=lambda c: NOMES.get(c, NOMES.get(c.strip(), c))).copy()
d.insert(0, "linha", np.arange(2, len(d) + 2))
for c in NUMERICAS:
    original = d[c].copy()
    d[c] = pd.to_numeric(original.map(numero), errors="coerce")
    for i in original.index[original.map(lambda v: isinstance(v, str))]:
        registro.append({"linha_original": int(d.loc[i, "linha"]), "regra": "R1", "acao": "texto convertido em numero",
                         "campo": c, "valor_original": repr(original[i]), "valor_final": d.loc[i, c],
                         "motivo": "celula numerica gravada como texto"})
d["feedstock"] = d["feedstock"].str.strip().replace({"Switch Grass": "Switchgrass"})
rep = d.duplicated(subset=[c for c in d.columns if c != "linha"], keep="first")
anotar(d, d.index[rep], "R2", "linha removida", "repeticao exata de linha anterior")
d = d[~rep].reset_index(drop=True)
d["study"] = d["ref1"].fillna(d["ref2"]).astype(int)
d["estudo_original"] = d["study"]
bruta = d.copy()
bruta["sample"] = chave_amostra(bruta)
bruta["group"] = componentes(bruta)
bruta["campanha"] = bruta.study.astype(str) + "-" + bruta["sample"].astype(str)
bruta.to_csv(TRAT / "base_sem_correcao.csv", index=False)
apos_repeticao = (len(d), int(d.char.notna().sum()), int(d.oil.notna().sum()))
refs = pd.read_excel(ORIG / "SI_Data_References.xlsx")
mapa = dict(zip(refs["#"], refs["Web Page Link"].map(doi)))

i = d.index[(d.linha >= 54) & (d.linha <= 80)]
anotar(d, i, "R3", "temperatura convertida de K para C", "a fonte informa 950 a 1250 K (10.1016/j.jaap.2004.07.003)",
       "T", "T", lambda j: round(d.loc[j, "T"] - 273.15, 2))
anotar(d, i, "R4", "codigo do estudo corrigido", "linhas da serie de Demirbas (2004) gravadas com outro codigo", "study", "study", 128)
d.loc[i, "T"] -= 273.15
d.loc[i, "study"] = 128
i = d.index[(d.study == 128) & (d["T"] == 697)]
anotar(d, i, "R5", "linha removida", "temperatura sem correspondencia verificavel na fonte", "T", "T")
d = d.drop(i)
i = d.index[d["T"] < 200]
anotar(d, i, "R6", "linha removida", "temperatura abaixo de 200 C", "T", "T")
d = d.drop(i)
d["sample"] = chave_amostra(d)
for _, q in d.groupby("sample"):
    n = q.study.value_counts()
    for s, k in n.items():
        if s != n.index[0] and k <= 2 and abs(s - n.index[0]) <= 5:
            j = q.index[q.study == s]
            anotar(d, j, "R4", "codigo do estudo corrigido", "linhas contiguas da mesma amostra com o codigo do estudo vizinho", "study", "study", int(n.index[0]))
            d.loc[j, "study"] = n.index[0]
for s, a, b in ((20, "Rice Husk", "Rice Straw"), (20, "Corncob", "Corn Stover"), (25, "Rice Husk", "Rice Straw")):
    j = d.index[(d.study == s) & (d.feedstock == a)]
    anotar(d, j, "R7", "nome da biomassa corrigido", "a fonte estudou outro residuo da mesma cultura", "feedstock", "feedstock", b)
    d.loc[j, "feedstock"] = b
j = d.index[(d.study == 20) & (d.char < 30.51)]
anotar(d, j, "R8", "rendimento de biochar removido", "abaixo do minimo informado pela fonte (30,51%)", "char", "char")
d.loc[j, "char"] = np.nan

d["doi"] = d.study.map(mapa)
ext = pd.read_excel(ORIG / "conferencia_442_ensaios.xlsx")
ext["doi"] = ext.doi.map(doi)
cruz = []
for k, e in ext.iterrows():
    z = d[(d.doi == e.doi) & (d["T"] == e.temperature_c) & ((d.char - e.char_yield_wt_pct).abs() <= 0.5)]
    if len(z):
        z = z.loc[(z.oil - e.oil_yield_wt_pct).abs().fillna(99).sort_values(kind="stable").index[0]]
        cruz.append({"doi": e.doi, "linha_conferencia": k + 2, "linha_original": int(z.linha), "T": e.temperature_c,
                     "char_conferencia": e.char_yield_wt_pct, "char_base": z.char, "oleo_conferencia": e.oil_yield_wt_pct,
                     "oleo_base": z.oil, "diferenca_oleo": z.oil - e.oil_yield_wt_pct, "definicao_oleo": e.oil_definition_v3})
cruz = pd.DataFrame(cruz)
g = cruz.groupby("doi").diferenca_oleo.agg(["median", "size"])
sist = sorted(g.index[(g["median"].abs() > 2) & (g["size"] >= 3)])
for s in sist:
    j = d.index[(d.doi == s) & d.oil.notna()]
    anotar(d, j, "R9", "rendimento de bio-oleo removido", "divergencia sistematica com a extracao independente (liquido total e fase organica)", "oil", "oil")
    d.loc[j, "oil"] = np.nan
fora = set(cruz[(cruz.diferenca_oleo.abs() > 2) & ~cruz.doi.isin(sist)].linha_original) - set(cruz[cruz.diferenca_oleo.abs() <= 2].linha_original)
j = d.index[d.linha.isin(fora) & d.oil.notna()]
anotar(d, j, "R9", "rendimento de bio-oleo removido", "divergencia isolada acima de 2 pontos com a extracao independente", "oil", "oil")
d.loc[j, "oil"] = np.nan
d = d[d.char.notna() | d.oil.notna()].copy()
d["sample"] = chave_amostra(d)
d["group"] = componentes(d)
d["campanha"] = d.study.astype(str) + "-" + d["sample"].astype(str)
d.to_csv(TRAT / "base_tratada.csv", index=False)
pd.DataFrame(registro).to_csv(RES / "registro_correcoes.csv", index=False)
cruz.to_csv(RES / "conferencia_cruzada.csv", index=False)

tot = []
b = bruto.rename(columns=lambda c: NOMES.get(c, NOMES.get(c.strip(), c)))
b["char"], b["oil"] = b.char.map(numero), b.oil.map(numero)
b["doi"] = b.ref1.fillna(b.ref2).map(mapa)
for _, e in ext.iterrows():
    z = b[(b.doi == e.doi) & (b["T"] == e.temperature_c)]
    if len(z):
        tot.append({"doi": e.doi, "T": e.temperature_c, "dif_char": (z.char - e.char_yield_wt_pct).abs().min(),
                    "dif_oleo": (z.oil - e.oil_yield_wt_pct).abs().min()})
pd.DataFrame(tot).to_csv(RES / "concordancia_entre_extracoes.csv", index=False)
fluxo = pd.DataFrame([("Arquivo original", len(bruto), int(b.char.notna().sum()), int(b.oil.notna().sum())),
                      ("Apos retirar repeticoes",) + apos_repeticao,
                      ("Base tratada", len(d), int(d.char.notna().sum()), int(d.oil.notna().sum()))],
                     columns=["etapa", "linhas", "biochar", "bio_oleo"])
fluxo.to_csv(RES / "fluxo_dados.csv", index=False)
print(fluxo.to_string(index=False))
print("estudos", d.study.nunique(), "amostras", d["sample"].nunique(), "campanhas", d.campanha.nunique(), "grupos", d.group.nunique())
print("estudos com oleo removido", sist)
