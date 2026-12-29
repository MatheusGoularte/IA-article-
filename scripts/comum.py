from pathlib import Path
import re
import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
ORIG = RAIZ / "dados" / "originais"
TRAT = RAIZ / "dados" / "tratados"
RES = RAIZ / "resultados"
ATRIBUTOS = ["C", "H", "N", "O", "M", "VM", "Ash", "FC", "T", "RT", "HR", "PS", "GFR", "mass_g"]
PRODUTOS = ["char", "oil"]


def doi(texto):
    achado = re.findall(r"10\.\d{4,}/\S+", str(texto).lower())
    return achado[0] if achado else None


def base_termica(T):
    z = (np.asarray(T, float) - 500.0) / 100.0
    return np.column_stack([z, z ** 2, np.clip(z, 0, None) ** 2])


def ajustar_regra(T, y, campanha):
    g = pd.Series(np.asarray(campanha))
    H = pd.DataFrame(base_termica(T))
    v = pd.Series(np.asarray(y, float))
    H = H - H.groupby(g.values).transform("mean")
    v = v - v.groupby(g.values).transform("mean")
    return np.linalg.lstsq(H.values, v.values, rcond=None)[0]


def nivel_medio(T, y, campanha, coef):
    r = pd.Series(np.asarray(y, float) - base_termica(T) @ coef)
    return r.groupby(np.asarray(campanha)).mean().mean()


def equacao_neves(T):
    return 10.6 + 243.0 * np.exp(-0.0066 * np.asarray(T, float))


def ic_por_grupo(valores, grupos, n=4000, semente=1):
    rng = np.random.default_rng(semente)
    s = pd.Series(np.asarray(valores, float))
    partes = [v.values for _, v in s.groupby(np.asarray(grupos))]
    m = [np.concatenate([partes[i] for i in rng.integers(0, len(partes), len(partes))]).mean() for _ in range(n)]
    return np.percentile(m, [2.5, 97.5])
