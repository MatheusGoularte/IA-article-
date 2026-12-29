import re
import numpy as np
import pandas as pd
from catboost import CatBoostRegressor
from sklearn.ensemble import RandomForestRegressor
from comum import ORIG, TRAT, RES, PRODUTOS, base_termica, ajustar_regra, nivel_medio, ic_por_grupo

METODOS = ["Media propria", "Equacao de Neves", "Regra termica", "CatBoost", "CatBoost de efeitos mistos", "HTS", "HTS + CatBoost"]
d = pd.read_csv(TRAT / "base_tratada.csv")


def erros(prefixo):
    arquivos = sorted(RES.glob(f"{prefixo}_semente*.csv.gz"))
    p = pd.concat([pd.read_csv(a) for a in arquivos], ignore_index=True)
    for m in METODOS:
        p[m] = (p[m] - p.observado).abs()
    return p


p = erros("predicoes")
grupo = d.set_index("linha").group
p["grupo"] = p.linha.map(grupo)
s = p.groupby(["produto", "ensaios", "campanha", "grupo"])[METODOS].sum(min_count=1)
s.insert(0, "n", p.groupby(["produto", "ensaios", "campanha", "grupo"]).size())
s.reset_index().to_csv(RES / "soma_erros_por_campanha.csv", index=False)
tab = p.groupby(["produto", "ensaios"])[METODOS].mean()
tab.to_csv(RES / "mae_por_metodo.csv")
print(tab.round(2).T.to_string())
por_semente = p.groupby(["semente", "produto", "ensaios"])[METODOS].mean()
por_semente.to_csv(RES / "mae_por_semente.csv")
p.groupby(["produto", "ensaios"])["Regra termica"].quantile([0.5, 0.8, 0.9]).unstack().to_csv(RES / "quantis_erro_regra.csv")

c = s.reset_index()
for m in METODOS:
    c[m] = c[m] / c.n
o = []
for (t, k), g in c[c.ensaios > 0].groupby(["produto", "ensaios"]):
    for m in METODOS:
        q = g.dropna(subset=["Regra termica", m])
        if m == "Regra termica" or not len(q):
            continue
        dif = (q["Regra termica"] - q[m]).values
        a, b = ic_por_grupo(dif, q.grupo.values)
        o.append((t, k, m, q["Regra termica"].mean(), q[m].mean(), dif.mean(), a, b, (dif < 0).mean(), len(q), q.grupo.nunique()))
o = pd.DataFrame(o, columns=["produto", "ensaios", "comparado_com", "mae_regra", "mae_comparado", "diferenca", "ic_inf", "ic_sup", "fracao_regra_melhor", "campanhas", "grupos"])
o.to_csv(RES / "comparacoes_pareadas.csv", index=False)
print(o.round(2).to_string())

rng = np.random.default_rng(7)
grade = np.array([300, 400, 450, 600, 700, 800.0])
regra, var, primeiro, dist = [], [], [], []
for t in PRODUTOS:
    q = d[d[t].notna()].reset_index(drop=True)
    w = ajustar_regra(q["T"], q[t], q.campanha)
    ix = {g: q.index[q.group == g].values for g in q.group.unique()}
    b = []
    for _ in range(1000):
        i = np.concatenate([ix[g] for g in rng.choice(list(ix), len(ix))])
        b.append(ajustar_regra(q["T"].values[i], q[t].values[i], q.campanha.values[i]))
    b = np.array(b)
    regra.append(dict(produto=t, n=len(q), nivel=nivel_medio(q["T"], q[t], q.campanha, w), **{f"b{i+1}": w[i] for i in range(3)},
                      **{f"b{i+1}_inf": np.percentile(b[:, i], 2.5) for i in range(3)}, **{f"b{i+1}_sup": np.percentile(b[:, i], 97.5) for i in range(3)}))
    f = b @ base_termica(grade).T
    pd.DataFrame({"T": grade, "variacao": base_termica(grade) @ w, "ic_inf": np.percentile(f, 2.5, 0), "ic_sup": np.percentile(f, 97.5, 0)}).to_csv(RES / f"curva_regra_{t}.csv", index=False)
    y = q[t]
    m = y.groupby(q.campanha).transform("mean")
    r = y - pd.Series(base_termica(q["T"]) @ w)
    r = r - r.groupby(q.campanha).transform("mean")
    total = ((y - y.mean()) ** 2).sum()
    entre, resto = ((m - y.mean()) ** 2).sum() / total, (r ** 2).sum() / total
    var.append((t, len(q), q.campanha.nunique(), y.std(), entre, 1 - entre - resto, resto, np.sqrt((r ** 2).sum() / (len(q) - q.campanha.nunique() - 3))))
    for g in q.group.unique():
        tr, te = q[q.group != g], q[q.group == g]
        w = ajustar_regra(tr["T"], tr[t], tr.campanha)
        for camp, z in te.groupby("campanha"):
            if len(z) < 4 or z["T"].nunique() < 3:
                continue
            T = z["T"].values
            r = z[t].values - base_termica(T) @ w
            E = np.abs(r[:, None] - r[None, :])
            i, j = np.where(~np.eye(len(z), dtype=bool))
            u = pd.DataFrame({"Ta": T[i], "dT": np.abs(T[i] - T[j]), "e": E[i, j]})
            faixa = pd.cut(u.dT, [-1, 0, 50, 100, 200, 300, 1000], labels=["0", "1-50", "51-100", "101-200", "201-300", ">300"])
            for h, v in u.groupby(faixa, observed=True).e.mean().items():
                dist.append((t, g, camp, h, v))
            v = u.groupby("Ta").e.mean()
            x = v.index.values
            primeiro.append((t, g, camp, u.e.mean(), v[x[np.abs(x - 500).argmin()]], v[x.max()], v[x.min()]))
regra = pd.DataFrame(regra)
regra.to_csv(RES / "regra_final.csv", index=False)
print(regra.round(3).T.to_string())
var = pd.DataFrame(var, columns=["produto", "n", "campanhas", "dp_total", "entre_campanhas", "temperatura", "residuo", "dp_residual"])
var.to_csv(RES / "variancia.csv", index=False)
print(var.round(3).to_string())
dist = pd.DataFrame(dist, columns=["produto", "grupo", "campanha", "faixa_dT", "mae"])
dist.to_csv(RES / "erro_por_distancia.csv", index=False)
primeiro = pd.DataFrame(primeiro, columns=["produto", "grupo", "campanha", "sorteado", "perto_500", "maior_T", "menor_T"])
primeiro.to_csv(RES / "primeiro_ensaio.csv", index=False)
r = []
for t, z in dist.groupby("produto"):
    for h, u in z.groupby("faixa_dT"):
        r.append((t, "distancia", h, u.mae.mean(), *ic_por_grupo(u.mae, u.grupo), len(u)))
for t, z in primeiro.groupby("produto"):
    r.append((t, "media", "sorteado", z.sorteado.mean(), np.nan, np.nan, len(z)))
    for h in ("perto_500", "maior_T", "menor_T"):
        r.append((t, "media", h, z[h].mean(), np.nan, np.nan, len(z)))
        r.append((t, "menos sorteado", h, (z[h] - z.sorteado).mean(), *ic_por_grupo(z[h] - z.sorteado, z.grupo), len(z)))
r = pd.DataFrame(r, columns=["produto", "analise", "nivel", "valor", "ic_inf", "ic_sup", "campanhas"])
r.to_csv(RES / "resumo_primeiro_ensaio.csv", index=False)
print(r.round(2).to_string())

y = pd.read_excel(ORIG / "Pyris-with-references.xlsx")
y.columns = [v.strip() for v in y.columns]
y = y.merge(pd.read_csv(TRAT / "fontes_segunda_base.csv"), on="Ref.", how="inner")
y = y.rename(columns={"C(wt%)": "C", "H(wt%)": "H", "N(wt%)": "N", "O(wt%)": "O", "Volatiles(wt%)": "VM", "Ash(wt%)": "Ash", "FixedCarbon(wt%)": "FC",
                      "T(^C)": "T", "HeatingRate(^C/min)": "HR", "ParticleSize(mm)": "PS", "FlowRate-Nitrogen(ml/min)": "GFR", "yield(wt%)": "y"})
atr = ["C", "H", "N", "O", "VM", "Ash", "FC", "T", "HR", "PS", "GFR"]
y["GFR"] = y.GFR / 1000
total = y.estudo.nunique()
y = y[y.estudo_na_base_principal == 0].dropna(subset=["T", "y"]).drop_duplicates(["estudo", "biomass"] + atr + ["y"])
q = d[d.oil.notna()]
w = ajustar_regra(q["T"], q.oil, q.campanha)
y["Media propria"] = 0.0
y["Regra termica"] = base_termica(y["T"]) @ w
y["CatBoost"] = np.mean([CatBoostRegressor(iterations=1000, learning_rate=0.05, depth=6, l2_leaf_reg=3.0, random_seed=i, verbose=0, allow_writing_files=False).fit(q[atr], q.oil).predict(y[atr]) for i in range(3)], 0)
med = q[atr].median()
y["Floresta aleatoria"] = RandomForestRegressor(400, max_features=0.5, random_state=0, n_jobs=2).fit(q[atr].fillna(med), q.oil).predict(y[atr].fillna(med))
rng, x = np.random.default_rng(5), []
for (e, b), z in y.groupby(["estudo", "biomass"]):
    if len(z) < 6 or z["T"].nunique() < 3:
        continue
    for rep in range(100):
        o_ = rng.permutation(len(z))
        h = o_[:max(3, len(z) // 2)]
        pool = o_[len(h):]
        for k in (1, 2, 3):
            for m in ("Media propria", "Regra termica", "CatBoost", "Floresta aleatoria"):
                r_ = z.y.values - z[m].values
                x.append((e, b, len(z), k, m, np.abs(r_[h] - r_[pool[:k]].mean()).mean()))
x = pd.DataFrame(x, columns=["estudo", "biomassa", "linhas", "ensaios", "metodo", "mae"]).groupby(["estudo", "biomassa", "linhas", "ensaios", "metodo"]).mae.mean().unstack().reset_index()
x.to_csv(RES / "segunda_base_por_campanha.csv", index=False)
r = []
for k, z in x.groupby("ensaios"):
    for m in ("Media propria", "CatBoost", "Floresta aleatoria"):
        r.append((k, m, z["Regra termica"].mean(), z[m].mean(), (z["Regra termica"] - z[m]).mean(), *ic_por_grupo(z["Regra termica"] - z[m], z.estudo), len(z), z.estudo.nunique()))
r = pd.DataFrame(r, columns=["ensaios", "comparado_com", "mae_regra", "mae_comparado", "diferenca", "ic_inf", "ic_sup", "campanhas", "estudos"])
r.to_csv(RES / "segunda_base_comparacoes.csv", index=False)
print("segunda base: estudos", total, "sem repeticao", y.estudo.nunique(), "linhas", len(y))
print(r.round(2).to_string())
a = pd.concat([pd.read_csv(f) for f in sorted(RES.glob("particao_semente*.csv"))]).groupby(["produto", "particao"])[["R2", "MAE"]].agg(["mean", "std"])
a.to_csv(RES / "efeito_da_particao.csv")
print(a.round(3).to_string())
u = pd.read_csv(RES / "concordancia_entre_extracoes.csv")
print("concordancia", len(u), u.doi.nunique(), {v: (int((u[v] <= 2).sum()), round((u[v] <= 2).mean() * 100, 1)) for v in ("dif_char", "dif_oleo")})
if list(RES.glob("semcorrecao_semente*.csv.gz")):
    v = erros("semcorrecao").groupby(["produto", "ensaios"])[METODOS].mean()
    v.to_csv(RES / "mae_sem_correcao.csv")
    print(v.round(2).T.to_string())
