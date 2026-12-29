import json
import re
import numpy as np
import pandas as pd
from comum import RES, TRAT, base_termica

N = []
APELIDO = {"Media propria": "media", "Equacao de Neves": "neves", "Regra termica": "regra", "CatBoost": "cat", "CatBoost de efeitos mistos": "misto",
           "HTS": "hts", "HTS + CatBoost": "comb", "Floresta aleatoria": "floresta"}


def num(v, casas=2, sinal=False):
    s = f"{v:+.{casas}f}" if sinal else f"{v:.{casas}f}"
    if float(s) == 0:
        s = s.replace("-", "").replace("+", "")
    return s.replace("-", "\u2212").replace(".", ",")


def milhar(v):
    return f"{int(v):,}".replace(",", ".")


def por(chave, texto, bruto, arquivo, filtro):
    N.append((chave, texto, bruto, arquivo, filtro))


f = pd.read_csv(RES / "fluxo_dados.csv")
for i, n in enumerate(("orig", "semrep", "trat")):
    for c in ("linhas", "biochar", "bio_oleo"):
        por(f"fluxo.{n}.{c}", milhar(f.loc[i, c]), f.loc[i, c], "fluxo_dados.csv", f"etapa = {f.etapa[i]}; coluna {c}")
d = pd.read_csv(TRAT / "base_tratada.csv")
for n, c in (("estudos", "study"), ("amostras", "sample"), ("campanhas", "campanha"), ("grupos", "group"), ("biomassas", "feedstock")):
    por(f"base.{n}", str(d[c].nunique()), d[c].nunique(), "base_tratada.csv", f"valores distintos de {c}")
por("base.mediana_campanha", num(d.groupby("campanha").size().median(), 0), d.groupby("campanha").size().median(), "base_tratada.csv", "mediana de linhas por campanha")
por("base.tmax", num(d["T"].max(), 0), d["T"].max(), "base_tratada.csv", "maximo de T")
g = pd.read_csv(RES / "registro_correcoes.csv")
for (r, c), n in g.fillna({"campo": ""}).groupby(["regra", "campo"]).size().items():
    por(f"cor.{r}.{c or 'linha'}", str(n), n, "registro_correcoes.csv", f"regra = {r}; campo = {c or 'linha'}")
n = g[(g.regra == "R9") & g.motivo.str.contains("sistematica")].shape[0]
por("cor.R9.sist", str(n), n, "registro_correcoes.csv", "regra = R9; motivo divergencia sistematica")
n = g[(g.regra == "R9") & g.motivo.str.contains("isolada")].shape[0]
por("cor.R9.isol", str(n), n, "registro_correcoes.csv", "regra = R9; motivo divergencia isolada")
u = pd.read_csv(RES / "concordancia_entre_extracoes.csv")
por("conc.n", str(len(u)), len(u), "concordancia_entre_extracoes.csv", "numero de linhas")
por("conc.estudos", str(u.doi.nunique()), u.doi.nunique(), "concordancia_entre_extracoes.csv", "doi distintos")
for a, c in (("char", "dif_char"), ("oil", "dif_oleo")):
    por(f"conc.{a}", num((u[c] <= 2).mean() * 100, 0), (u[c] <= 2).mean() * 100, "concordancia_entre_extracoes.csv", f"percentual com {c} <= 2")
m = pd.read_csv(RES / "mae_por_metodo.csv").set_index(["produto", "ensaios"])
for (p, k), l in m.iterrows():
    for c, a in APELIDO.items():
        if c in l and not np.isnan(l[c]):
            por(f"mae.{p}.{k}.{a}", num(l[c]), l[c], "mae_por_metodo.csv", f"produto = {p}; ensaios = {k}; coluna {c}")
    if k:
        v = (l["Media propria"] - l["Regra termica"]) / (l["Media propria"] - l["HTS + CatBoost"]) * 100
        por(f"ganho.{p}.{k}", num(v, 0), v, "mae_por_metodo.csv", f"produto = {p}; ensaios = {k}; (Media propria - Regra) / (Media propria - HTS + CatBoost)")
o = pd.read_csv(RES / "comparacoes_pareadas.csv")
for l in o.itertuples():
    b = f"{l.produto}.{l.ensaios}.{APELIDO[l.comparado_com]}"
    fl = f"produto = {l.produto}; ensaios = {l.ensaios}; comparado_com = {l.comparado_com}"
    por(f"dif.{b}", num(l.diferenca, 2, True), l.diferenca, "comparacoes_pareadas.csv", fl + "; diferenca")
    por(f"ic.{b}", f"{num(l.ic_inf)} a {num(l.ic_sup)}", f"{l.ic_inf};{l.ic_sup}", "comparacoes_pareadas.csv", fl + "; ic_inf e ic_sup")
q = pd.read_csv(RES / "quantis_erro_regra.csv").set_index(["produto", "ensaios"])
for (p, k), l in q.iterrows():
    for c in ("0.5", "0.8", "0.9"):
        por(f"q.{p}.{k}.{c[2:]}0", num(l[c], 1), l[c], "quantis_erro_regra.csv", f"produto = {p}; ensaios = {k}; coluna {c}")
r = pd.read_csv(RES / "regra_final.csv").set_index("produto")
for p in r.index:
    for c in ("b1", "b2", "b3"):
        por(f"reg.{p}.{c}", num(r.loc[p, c], 3), r.loc[p, c], "regra_final.csv", f"produto = {p}; coluna {c}")
    for T in (300, 400, 600, 700, 800):
        v = float(base_termica([T])[0] @ r.loc[p, ["b1", "b2", "b3"]].values.astype(float))
        por(f"curva.{p}.{T}", num(abs(v), 1), abs(v), "regra_final.csv", f"produto = {p}; modulo de f({T}) pela Equacao 1")
v = pd.read_csv(RES / "variancia.csv").set_index("produto")
for p, l in v.iterrows():
    for c in ("entre_campanhas", "temperatura", "residuo"):
        por(f"var.{p}.{c}", num(l[c] * 100, 0), l[c] * 100, "variancia.csv", f"produto = {p}; coluna {c}")
    x = l.temperatura / (l.temperatura + l.residuo) * 100
    por(f"var.{p}.dentro", num(x, 0), x, "variancia.csv", f"produto = {p}; temperatura / (temperatura + residuo)")
    por(f"var.{p}.dp", num(l.dp_residual, 1), l.dp_residual, "variancia.csv", f"produto = {p}; coluna dp_residual")
z = pd.read_csv(RES / "resumo_primeiro_ensaio.csv")
for l in z.itertuples():
    b = f"{l.analise.split()[0]}.{l.produto}.{l.nivel}"
    fl = f"produto = {l.produto}; analise = {l.analise}; nivel = {l.nivel}"
    por(b, num(l.valor, 2, l.analise == "menos sorteado"), l.valor, "resumo_primeiro_ensaio.csv", fl + "; valor")
    if not np.isnan(l.ic_inf):
        por(f"{b}.ic", f"{num(l.ic_inf)} a {num(l.ic_sup)}", f"{l.ic_inf};{l.ic_sup}", "resumo_primeiro_ensaio.csv", fl + "; ic_inf e ic_sup")
s = pd.read_csv(RES / "segunda_base_comparacoes.csv")
for l in s.itertuples():
    a = APELIDO[l.comparado_com]
    por(f"seg.{l.ensaios}.regra", num(l.mae_regra), l.mae_regra, "segunda_base_comparacoes.csv", f"ensaios = {l.ensaios}; mae_regra") if a == "media" else None
    por(f"seg.{l.ensaios}.{a}", num(l.mae_comparado), l.mae_comparado, "segunda_base_comparacoes.csv", f"ensaios = {l.ensaios}; comparado_com = {l.comparado_com}; mae_comparado")
    por(f"seg.{l.ensaios}.{a}.dif", num(l.diferenca, 2, True), l.diferenca, "segunda_base_comparacoes.csv", f"ensaios = {l.ensaios}; comparado_com = {l.comparado_com}; diferenca")
    por(f"seg.{l.ensaios}.{a}.ic", f"{num(l.ic_inf)} a {num(l.ic_sup)}", f"{l.ic_inf};{l.ic_sup}", "segunda_base_comparacoes.csv", f"ensaios = {l.ensaios}; comparado_com = {l.comparado_com}; ic_inf e ic_sup")
por("seg.campanhas", str(s.campanhas.iloc[0]), s.campanhas.iloc[0], "segunda_base_comparacoes.csv", "coluna campanhas")
w = pd.read_csv(TRAT / "fontes_segunda_base.csv")
e = w.drop_duplicates("estudo")
por("seg.estudos", str(len(e)), len(e), "fontes_segunda_base.csv", "estudos distintos")
por("seg.comuns", str(int(e.estudo_na_base_principal.sum())), int(e.estudo_na_base_principal.sum()), "fontes_segunda_base.csv", "estudo_na_base_principal = 1")
por("seg.externos", str(int((e.estudo_na_base_principal == 0).sum())), int((e.estudo_na_base_principal == 0).sum()), "fontes_segunda_base.csv", "estudo_na_base_principal = 0")
a = pd.read_csv(RES / "efeito_da_particao.csv", header=[0, 1], index_col=[0, 1])
for (p, t), l in a.iterrows():
    b = f"part.{p}.{'aleat' if t == 'aleatoria' else 'grupo'}"
    por(b + ".r2", num(l["R2", "mean"]), l["R2", "mean"], "efeito_da_particao.csv", f"produto = {p}; particao = {t}; R2 medio")
    por(b + ".mae", num(l["MAE", "mean"]), l["MAE", "mean"], "efeito_da_particao.csv", f"produto = {p}; particao = {t}; MAE medio")
x = pd.read_csv(RES / "mae_sem_correcao.csv").set_index(["produto", "ensaios"])
y = pd.read_csv(RES / "mae_por_semente.csv")
y = y[y.semente <= 3].groupby(["produto", "ensaios"])[list(x.columns)].mean()
for p in ("char", "oil"):
    for k in (1, 3):
        for c in ("Regra termica", "CatBoost", "HTS + CatBoost"):
            por(f"sem.{p}.{k}.{APELIDO[c]}", num(x.loc[(p, k), c]), x.loc[(p, k), c], "mae_sem_correcao.csv", f"produto = {p}; ensaios = {k}; coluna {c}")
            por(f"com.{p}.{k}.{APELIDO[c]}", num(y.loc[(p, k), c]), y.loc[(p, k), c], "mae_por_semente.csv", f"sementes 1 a 3; produto = {p}; ensaios = {k}; coluna {c}")
y.to_csv(RES / "mae_com_correcao_sementes_1_a_3.csv")
N = pd.DataFrame(N, columns=["chave", "texto", "valor", "arquivo", "filtro"])
assert N.chave.is_unique
N.to_csv(RES / "numeros_do_texto.csv", index=False)
(RES / "numeros_do_texto.json").write_text(json.dumps(dict(zip(N.chave, N.texto)), ensure_ascii=False, indent=0))
print(len(N))
