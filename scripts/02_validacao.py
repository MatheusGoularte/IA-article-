import sys
import warnings
import numpy as np
import pandas as pd
from catboost import CatBoostRegressor
from comum import RAIZ, TRAT, RES, ATRIBUTOS, PRODUTOS, base_termica, ajustar_regra, nivel_medio, equacao_neves

sys.path.insert(0, str(RAIZ / "externos"))
from hts import HTS

warnings.filterwarnings("ignore")
ENSAIOS = (1, 2, 3, 5)
REPETICOES = 3
semente = int(sys.argv[1])
sem_correcao = len(sys.argv) > 2 and sys.argv[2] == "sem_correcao"


def partes(grupos, k, rng):
    u, n = np.unique(grupos, return_counts=True)
    ordem = rng.permutation(len(u))
    ordem = ordem[np.argsort(-n[ordem], kind="stable")]
    carga, onde = np.zeros(k), {}
    for j in ordem:
        f = int(np.argmin(carga))
        onde[u[j]] = f
        carga[f] += n[j]
    return np.array([onde[g] for g in grupos])


def catboost(iteracoes=1000):
    return CatBoostRegressor(iterations=iteracoes, learning_rate=0.05, depth=6, l2_leaf_reg=3.0, random_seed=semente,
                             verbose=0, thread_count=2, allow_writing_files=False)


def fora_da_amostra(X, y, grupos, rng):
    f = partes(grupos, 4, rng)
    p = np.empty(len(y))
    for i in range(4):
        p[f == i] = catboost(500).fit(X[f != i], y[f != i]).predict(X[f == i])
    return p


def razao_variancias(r, c):
    s = pd.Series(r)
    g = s.groupby(c)
    n = g.size()
    dentro = ((s - g.transform("mean")) ** 2).sum() / max(len(s) - len(n), 1)
    n0 = (len(s) - (n ** 2).sum() / len(s)) / max(len(n) - 1, 1)
    entre = (n * (g.mean() - s.mean()) ** 2).sum() / max(len(n) - 1, 1)
    return dentro / max((entre - dentro) / n0, 1e-6)


def efeito(r, c, razao):
    g = pd.Series(r).groupby(c)
    n = g.transform("size")
    return (g.transform("mean") * n / (n + razao)).values


d = pd.read_csv(TRAT / ("base_sem_correcao.csv" if sem_correcao else "base_tratada.csv"))
X = d[ATRIBUTOS].values.astype(float)
Y = {t: d[t].values.astype(float) for t in PRODUTOS}
camp = d.campanha.values
grupo = d.group.values
rng = np.random.default_rng(semente)
dobra = partes(grupo, 5, rng)
saida, coefs = [], []
for f in range(5):
    tr, te = np.where(dobra != f)[0], np.where(dobra == f)[0]
    pred, razao = {}, {}
    for t in PRODUTOS:
        a = tr[~np.isnan(Y[t][tr])]
        w = ajustar_regra(d["T"].values[a], Y[t][a], camp[a])
        nivel = nivel_medio(d["T"].values[a], Y[t][a], camp[a], w)
        coefs.append((semente, f, t, len(a), nivel, *w))
        pred["Regra termica", t] = nivel + base_termica(d["T"].values) @ w
        pred["Media propria", t] = np.full(len(d), np.nanmean(Y[t][a]))
        pred["Equacao de Neves", t] = equacao_neves(d["T"].values) if t == "char" else np.full(len(d), np.nan)
        pred["CatBoost", t] = catboost().fit(X[a], Y[t][a]).predict(X)
        r = Y[t][a] - fora_da_amostra(X[a], Y[t][a], grupo[a], rng)
        razao[t] = razao_variancias(r, camp[a])
        b = efeito(r, camp[a], razao[t])
        r = Y[t][a] - fora_da_amostra(X[a], Y[t][a] - b, grupo[a], rng)
        b = efeito(r, camp[a], razao[t])
        pred["CatBoost de efeitos mistos", t] = catboost().fit(X[a], Y[t][a] - b).predict(X)
    rede = HTS(seed=semente, n_ens=5)
    rede.fit(X[tr], Y["char"][tr], Y["oil"][tr], camp[tr], ATRIBUTOS.index("T"),
             [ATRIBUTOS.index(c) for c in ("RT", "HR", "PS", "GFR", "mass_g")])
    for t in PRODUTOS:
        prob, anc, ap, ava, vp = [], [], [], [], []
        for c in np.unique(camp[te]):
            linhas = te[(camp[te] == c) & ~np.isnan(Y[t][te])]
            for rep in range(REPETICOES):
                o = rng.permutation(linhas)
                for k in (0,) + ENSAIOS:
                    if len(o) <= k:
                        continue
                    p = len(prob)
                    prob.append((c, rep, k))
                    anc += list(o[:k])
                    ap += [p] * k
                    ava += list(o[k:])
                    vp += [p] * (len(o) - k)
        anc, ap, ava, vp = (np.array(v, int) for v in (anc, ap, ava, vp))
        n_anc = np.bincount(ap, minlength=len(prob))
        q = pd.DataFrame([prob[i] for i in vp], columns=["campanha", "repeticao", "ensaios"])
        q.insert(0, "dobra", f)
        q.insert(0, "semente", semente)
        q["produto"], q["linha"], q["T"], q["observado"] = t, d.linha.values[ava], d["T"].values[ava], Y[t][ava]
        for (m, tt), v in pred.items():
            if tt != t:
                continue
            ajuste = np.bincount(ap, weights=np.nan_to_num(Y[t][anc] - v[anc]), minlength=len(prob))
            fator = n_anc + (razao[t] if m == "CatBoost de efeitos mistos" else 0)
            q[m] = v[ava] + np.where(n_anc > 0, ajuste / np.maximum(fator, 1e-9), 0)[vp]
        U = rede.calibrate_batch(X[anc], Y["char"][anc], Y["oil"][anc], ap, len(prob))
        q["HTS"] = rede.predict(X[ava], [u[vp] for u in U])[PRODUTOS.index(t)]
        q["HTS + CatBoost"] = (q["HTS"] + q["CatBoost de efeitos mistos"]) / 2
        q["ensaios_proprios"] = [";".join(str(d.linha.values[a]) for a in anc[ap == i]) for i in vp] if semente == 1 else ""
        saida.append(q)
pd.concat(saida).to_csv(RES / f"{'semcorrecao' if sem_correcao else 'predicoes'}_semente{semente}.csv.gz", index=False, float_format="%.4f")
if sem_correcao:
    sys.exit()
pd.DataFrame(coefs, columns=["semente", "dobra", "produto", "n_treino", "nivel", "b1", "b2", "b3"]).to_csv(RES / f"coeficientes_semente{semente}.csv", index=False)
pd.DataFrame({"semente": semente, "linha": d.linha, "campanha": camp, "grupo": grupo, "dobra": dobra}).to_csv(RES / f"particoes_semente{semente}.csv", index=False)
sorteio = np.random.default_rng(semente).permutation(len(d)) % 5
ctl = []
for nome, fd in (("aleatoria", sorteio), ("por estudo e amostra", dobra)):
    for t in PRODUTOS:
        v = np.full(len(d), np.nan)
        ok = ~np.isnan(Y[t])
        for f in range(5):
            v[fd == f] = catboost().fit(X[(fd != f) & ok], Y[t][(fd != f) & ok]).predict(X[fd == f])
        e = Y[t][ok] - v[ok]
        ctl.append((semente, nome, t, 1 - (e ** 2).sum() / ((Y[t][ok] - Y[t][ok].mean()) ** 2).sum(), np.abs(e).mean()))
pd.DataFrame(ctl, columns=["semente", "particao", "produto", "R2", "MAE"]).to_csv(RES / f"particao_semente{semente}.csv", index=False)
print("semente", semente, "concluida")
