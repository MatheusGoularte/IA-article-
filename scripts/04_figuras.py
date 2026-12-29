import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch, Patch
from matplotlib.ticker import AutoMinorLocator
from comum import RAIZ, TRAT, RES, base_termica, ajustar_regra

FIG = RAIZ / "figuras"
FIG.mkdir(exist_ok=True)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.weight": "bold", "font.size": 15, "axes.labelweight": "bold", "axes.titleweight": "bold",
                     "axes.labelsize": 16, "axes.titlesize": 16, "legend.fontsize": 15, "xtick.labelsize": 14, "ytick.labelsize": 14,
                     "xtick.direction": "in", "ytick.direction": "in", "xtick.top": True, "ytick.right": True, "axes.linewidth": 1.6,
                     "xtick.major.size": 7, "ytick.major.size": 7, "ytick.minor.size": 4, "xtick.minor.size": 4, "xtick.major.width": 1.4, "ytick.major.width": 1.4,
                     "axes.grid": True, "grid.color": "#C8C8C8", "grid.linewidth": 0.8, "axes.axisbelow": True, "legend.frameon": False,
                     "savefig.dpi": 300, "savefig.bbox": "tight", "savefig.pad_inches": 0.06})
CINZA, MARROM, VERM = "#3B3B3B", "#B5651D", "#C00000"


def esfera(ax, X, Y, cor, s=130, z=5, n=7):
    c = np.array(to_rgb(cor))
    ax.scatter(X, Y, s=s, color=c * 0.55, zorder=z, lw=0)
    for i in range(1, n + 1):
        d = 0.072 * i / n * np.sqrt(s)
        tr = matplotlib.transforms.offset_copy(ax.transData, fig=ax.figure, x=-d, y=d, units="points")
        ax.scatter(X, Y, s=s * (1 - i / (n + 1)) ** 2 * 0.92, color=c + (1 - c) * (i / (n + 1)) ** 2, zorder=z + i * 0.01, lw=0, transform=tr)


def painel(ax, letra, menores_x=False):
    if menores_x:
        ax.xaxis.set_minor_locator(AutoMinorLocator(2))
    ax.yaxis.set_minor_locator(AutoMinorLocator(2))
    ax.annotate(letra, (0, 1), xycoords="axes fraction", xytext=(-6, 8), textcoords="offset points", ha="right", va="bottom", fontsize=19)


def figura1():
    f = pd.read_csv(RES / "fluxo_dados.csv")
    fig, ax = plt.subplots(figsize=(14, 6.4))
    ax.set(xlim=(0, 140), ylim=(0, 64))
    ax.axis("off")
    d = pd.read_csv(TRAT / "base_tratada.csv")
    caixas = [
        (1, 36, "1  Open dataset", [f"{f.linhas[0]:,} pyrolysis runs", "139 listed sources", "Feedstock, conditions,", "biochar and bio-oil yields"], "#DCE6F2"),
        (36, 36, "2  Data audit", ["Units, study codes and", "feedstock names", "Cross-check with an", "independent extraction"], "#F6E3D3"),
        (71, 36, "3  Treated dataset", [f"{f.linhas[2]:,} runs, {d.study.nunique()} studies", f"{d.campanha.nunique()} campaigns", f"{f.biochar[2]:,} biochar yields", f"{f.bio_oleo[2]:,} bio-oil yields"], "#DCE6F2"),
        (106, 36, "4  Grouped folds", ["Five folds, five draws", "No study or feedstock", "sample shared between", "training and test"], "#E4EFDC"),
        (106, 4, "5  Own runs", ["1, 2, 3 or 5 runs of the", "unseen campaign are", "revealed; the others", "are predicted"], "#E4EFDC"),
        (54, 4, "6  Competing predictions", ["Mean of own runs", "Neves equation (2011)", "Thermal rule (3 coefficients)", "CatBoost, mixed-effects CatBoost", "HTS, HTS + CatBoost"], "#F3DCDC"),
        (1, 4, "7  Outcomes", ["Mean absolute error and", "paired differences (95% CI)", "Which run to do first", "Test on a second dataset"], "#EDEDED")]
    larg = {0: 32, 1: 32, 2: 32, 3: 33, 4: 33, 5: 46, 6: 47}
    for i, (x, y, t, l, c) in enumerate(caixas):
        ax.add_patch(FancyBboxPatch((x, y), larg[i], 25, boxstyle="round,pad=0,rounding_size=1.6", fc=c, ec="black", lw=1.6))
        ax.text(x + 1.6, y + 22, t, fontsize=15.5, va="center")
        for j, s in enumerate(l):
            ax.text(x + 1.6, y + 17.6 - j * (4.5 if len(l) == 4 else 3.7), s, fontsize=13, va="center", fontweight="normal")
    seta = dict(arrowstyle="-|>", lw=2.4, color=CINZA, mutation_scale=22, shrinkA=0, shrinkB=0)
    for a, b in (((33, 48.5), (36, 48.5)), ((68, 48.5), (71, 48.5)), ((103, 48.5), (106, 48.5)), ((122.5, 36), (122.5, 29)), ((106, 16.5), (100, 16.5)), ((54, 16.5), (48, 16.5))):
        ax.annotate("", b, a, arrowprops=seta)
    return fig


def figura2():
    d = pd.read_csv(TRAT / "base_tratada.csv")
    r = pd.read_csv(RES / "regra_final.csv").set_index("produto")
    v = pd.read_csv(RES / "variancia.csv").set_index("produto")
    fig, ax = plt.subplots(1, 3, figsize=(15.5, 5.6), layout="constrained", gridspec_kw=dict(width_ratios=[1.25, 1.25, 0.8]))
    grade = np.linspace(200, 950, 200)
    rng = np.random.default_rng(3)
    for a, t, c, y, l in ((ax[0], "char", CINZA, "Biochar yield change vs. 500 °C (wt%)", "a"), (ax[1], "oil", MARROM, "Bio-oil yield change vs. 500 °C (wt%)", "b")):
        q = d[d[t].notna()].reset_index(drop=True)
        w = r.loc[t, ["b1", "b2", "b3"]].values.astype(float)
        nivel = pd.Series(q[t] - base_termica(q["T"]) @ w).groupby(q.campanha).transform("mean")
        a.scatter(q["T"], q[t] - nivel, s=16, color=c, alpha=0.25, lw=0, zorder=2)
        ix = {g: q.index[q.group == g].values for g in q.group.unique()}
        b = []
        for _ in range(1000):
            i = np.concatenate([ix[g] for g in rng.choice(list(ix), len(ix))])
            b.append(base_termica(grade) @ ajustar_regra(q["T"].values[i], q[t].values[i], q.campanha.values[i]))
        a.fill_between(grade, *np.percentile(b, [2.5, 97.5], axis=0), color=VERM, alpha=0.25, lw=0, zorder=3)
        a.plot(grade, base_termica(grade) @ w, color=VERM, lw=3, zorder=4)
        a.set(xlabel="Temperature (°C)", ylabel=y, xlim=(180, 1000))
        painel(a, l, True)
    ax[0].set_ylim(-28, 60)
    ax[1].set_ylim(-42, 34)
    ax[0].legend(handles=[Line2D([], [], marker="o", ls="", color=CINZA, alpha=0.6, label="Runs"), Line2D([], [], color=VERM, lw=3, label="Thermal rule (95% CI)")], loc="upper right")
    base = np.zeros(2)
    for col, n, c, ct in (("entre_campanhas", "Between campaigns", "#4C72B0", "white"), ("temperatura", "Temperature", VERM, "white"), ("residuo", "Residual", "#BDBDBD", "black")):
        h = v.loc[["char", "oil"], col].values * 100
        ax[2].bar([0, 1], h, bottom=base, color=c, width=0.58, edgecolor="black", lw=1.2, zorder=3)
        for i in range(2):
            if h[i] > 8:
                ax[2].text(i, base[i] + h[i] / 2, f"{h[i]:.0f}", ha="center", va="center", color=ct, zorder=5)
        base = base + h
    ax[2].set(xticks=[0, 1], xticklabels=["Biochar", "Bio-oil"], ylabel="Share of variance (%)", ylim=(0, 145), xlim=(-0.55, 1.55), yticks=range(0, 101, 20))
    painel(ax[2], "c")
    ax[2].legend(handles=[Patch(fc=c, ec="black", label=n) for n, c in (("Between campaigns", "#4C72B0"), ("Temperature", VERM), ("Residual", "#BDBDBD"))], loc="upper center", fontsize=13)
    return fig


MODELOS = [("Media propria", "Mean of own runs", "#D55E00", "--"), ("Equacao de Neves", "Neves equation", "#CC79A7", "-."), ("Regra termica", "Thermal rule", "#009E73", "-"),
           ("CatBoost de efeitos mistos", "Mixed-effects CatBoost", "#0072B2", ":"), ("HTS", "HTS", "#8C6D1F", "--"), ("HTS + CatBoost", "HTS + CatBoost", "#303030", "-")]


def figura3():
    e = pd.read_csv(RES / "mae_por_metodo.csv").set_index(["produto", "ensaios"])
    fig, ax = plt.subplots(1, 2, figsize=(13, 6.6), layout="constrained")
    for a, t, l, y in ((ax[0], "char", "a", "Biochar MAE (percentage points)"), (ax[1], "oil", "b", "Bio-oil MAE (percentage points)")):
        for m, n, c, ls in MODELOS:
            v = [e.loc[(t, k), m] for k in (1, 2, 3, 5)]
            if np.isnan(v).any():
                continue
            a.plot([1, 2, 3, 5], v, color=c, ls=ls, lw=2.4, zorder=3)
            esfera(a, [1, 2, 3, 5], v, c)
        a.set(xlabel="Own runs used for calibration", ylabel=y, xticks=range(1, 6), xlim=(0.6, 5.4), ylim=(2.5, 7.5))
        painel(a, l)
    fig.legend(handles=[Line2D([], [], color=c, ls=ls, marker="o", ms=10, lw=2.4, label=n) for _, n, c, ls in MODELOS], loc="outside lower center", ncols=3)
    return fig


def figura4():
    o = pd.read_csv(RES / "comparacoes_pareadas.csv")
    fig, ax = plt.subplots(1, 2, figsize=(13, 6.4), layout="constrained", sharey=True)
    m = [("CatBoost", "CatBoost", "#56B4E9")] + [(a, n, c) for a, n, c, _ in MODELOS[3:]]
    for a, t, l, n in ((ax[0], "char", "a", "Biochar"), (ax[1], "oil", "b", "Bio-oil")):
        a.axhline(0, color=VERM, lw=2, zorder=2)
        for j, (k, _, c) in enumerate(m):
            q = o[(o.produto == t) & (o.comparado_com == k)].sort_values("ensaios")
            x = np.arange(4) + (j - 1.5) * 0.18
            a.errorbar(x, q.diferenca, yerr=[q.diferenca - q.ic_inf, q.ic_sup - q.diferenca], fmt="none", ecolor=c, elinewidth=2.2, capsize=5, capthick=2, zorder=3)
            esfera(a, x, q.diferenca.values, c, s=110)
        a.set(title=n, xticks=range(4), xticklabels=["1", "2", "3", "5"], xlabel="Own runs used for calibration", ylim=(-1.05, 1.25), xlim=(-0.5, 3.5))
        painel(a, l)
    ax[0].set_ylabel("MAE of thermal rule minus MAE\nof model (percentage points)")
    ax[0].text(0.98, 0.97, "Model better", transform=ax[0].transAxes, ha="right", va="top", color="#5E5E5E", fontsize=14)
    ax[0].text(0.98, 0.03, "Thermal rule better", transform=ax[0].transAxes, ha="right", va="bottom", color="#5E5E5E", fontsize=14)
    fig.legend(handles=[Line2D([], [], color=c, marker="o", ms=10, lw=2.2, label=n) for _, n, c in m], loc="outside lower center", ncols=4)
    return fig


def figura5():
    r = pd.read_csv(RES / "resumo_primeiro_ensaio.csv")
    faixas = ["0", "1-50", "51-100", "101-200", "201-300", ">300"]
    fig, ax = plt.subplots(1, 2, figsize=(13.5, 6.2), layout="constrained", gridspec_kw=dict(width_ratios=[1.2, 1]))
    for t, c, s in (("char", CINZA, -0.12), ("oil", MARROM, 0.12)):
        q = r[(r.produto == t) & (r.analise == "distancia")].set_index("nivel").loc[faixas]
        x = np.arange(6) + s
        ax[0].errorbar(x, q.valor, yerr=[q.valor - q.ic_inf, q.ic_sup - q.valor], color=c, elinewidth=2, capsize=5, lw=2.2, zorder=3)
        esfera(ax[0], x, q.valor.values, c)
        q = r[(r.produto == t) & (r.analise == "menos sorteado")].set_index("nivel").loc[["perto_500", "maior_T", "menor_T"]]
        x = np.arange(3) + s
        ax[1].errorbar(x, q.valor, yerr=[q.valor - q.ic_inf, q.ic_sup - q.valor], fmt="none", ecolor=c, elinewidth=2.2, capsize=6, capthick=2, zorder=3)
        esfera(ax[1], x, q.valor.values, c)
    ax[1].axhline(0, color=VERM, lw=2, zorder=2)
    ax[0].set(xticks=range(6), xticklabels=[f.replace("-", "–") for f in faixas], xlabel="Distance between own run and target (°C)", ylabel="MAE (percentage points)", ylim=(0, 11), xlim=(-0.5, 5.5))
    ax[1].set(xticks=range(3), xticklabels=["Nearest\nto 500 °C", "Highest\ntemperature", "Lowest\ntemperature"], ylabel="Change in MAE vs. random\nown run (percentage points)", ylim=(-1.6, 4.6), xlim=(-0.5, 2.5))
    ax[0].legend(handles=[Line2D([], [], color=c, marker="o", ms=10, lw=2.2, label=n) for n, c in (("Biochar", CINZA), ("Bio-oil", MARROM))], loc="upper left")
    painel(ax[0], "a")
    painel(ax[1], "b")
    return fig


FIGURAS = {i + 1: f for i, f in enumerate((figura1, figura2, figura3, figura4, figura5))}
if __name__ == "__main__":
    for i, f in FIGURAS.items():
        g = f()
        g.savefig(FIG / f"figure{i}.png")
        plt.close(g)
