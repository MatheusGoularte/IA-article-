import sys
import numpy as np, pandas as pd, matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.patches import FancyBboxPatch, Polygon, Circle, Rectangle, Ellipse, PathPatch
from matplotlib.path import Path
import biorrefinaria as B
from estilo import aplicar_estilo
TAM, T = (18, '#222222')
AREA = dict(prep=('#F3EEE2', '#7A5A1E'), polpa=('#E3F0DC', '#3E7A2C'), silica=('#DCEBF7', '#1F5F99'), lignina=('#F6E7D8', '#8A4B12'), pirolise=('#ECE4F4', '#5B3A8C'), queima=('#FFF3CC', '#8F6400'))
CANO = dict(solido='#9A6B1F', licor='#4A2511', gas='#7C8FA3', reag='#1E8F86')
METAL = LinearSegmentedColormap.from_list('metal', ['#8E98A3', '#DDE3E9', '#FFFFFF', '#D3DAE1', '#87919C'])

def texto(ax, x, y, s, c=T, t=TAM, **k):
    return ax.text(x, y, s, color=c, fontsize=t, ha=k.pop('ha', 'center'), va=k.pop('va', 'center'), zorder=12, linespacing=1.05, **k)

def area(ax, x0, y0, x1, y1, nome, chave, futuro=False):
    f, c = AREA[chave]
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc='white' if futuro else f, ec=c, lw=2.6 if futuro else 1.8, ls=(0, (5, 3)) if futuro else '-', zorder=0))
    ax.add_patch(Rectangle((x0, y1 - 6), x1 - x0, 6, fc=c, ec=c, lw=1.8, zorder=1))
    texto(ax, x0 + 2, y1 - 3.15, nome, 'white', 22, ha='left')

def pilula(ax, x, y, l, h, s, cor=None, borda=None):
    ax.add_patch(FancyBboxPatch((x - l / 2, y - h / 2), l, h, boxstyle=f'round,pad=0,rounding_size={min(h / 2, 2.6)}', fc=cor or 'white', ec=cor or borda or T, lw=1.6, zorder=10))
    texto(ax, x, y - 0.1, s, 'white' if cor else T)

def cano(ax, tipo, *p, seta=True):
    c = CANO[tipo]
    p = np.array(p, float)
    d = p[-1] - p[-2]
    d /= np.hypot(*d)
    n = np.array([-d[1], d[0]])
    q = p.copy()
    if seta:
        q[-1] = p[-1] - 1.6 * d
    ax.plot(q[:, 0], q[:, 1], color=c, lw=4.2, zorder=3, solid_capstyle='butt', solid_joinstyle='round')
    if seta:
        ax.add_patch(Polygon([p[-1], p[-1] - 2.6 * d + 1.35 * n, p[-1] - 2.6 * d - 1.35 * n], fc=c, ec=c, lw=0, zorder=8))

def metal(ax, forma, cx, cy, l, h, vert=True, z=5):
    forma.set(fc='none', ec=T, lw=2, zorder=z + 0.5)
    ax.add_patch(forma)
    g = np.linspace(0, 1, 120)
    im = ax.imshow(g[None] if vert else g[:, None], extent=(cx - l / 2, cx + l / 2, cy - h / 2, cy + h / 2), cmap=METAL, aspect='auto', zorder=z, origin='lower')
    im.set_clip_path(forma)

def caixa(x, y, l, h, r):
    return FancyBboxPatch((x - l / 2, y - h / 2), l, h, boxstyle=f'round,pad=0,rounding_size={r}')

def tanque(ax, x, y, cor, l=10, h=14):
    for d in (-3, 3):
        ax.add_patch(Rectangle((x + d - 0.5, y - h / 2 - 1.5), 1, 2.5, fc='#6B747E', ec=T, lw=1.2, zorder=4))
    metal(ax, caixa(x, y, l, h, 3.2), x, y, l, h)
    ax.add_patch(Rectangle((x - 1.6, y + h / 2), 3.2, 2.2, fc='#4F6F94', ec=T, lw=1.6, zorder=6))
    ax.add_patch(caixa(x, y - 0.9, l - 3, h - 5, 2))
    v = ax.patches[-1]
    v.set(fc='white', ec=T, lw=1.4, zorder=6)
    ax.add_patch(caixa(x, y - 2, l - 3.4, h - 7.6, 1.8))
    ax.patches[-1].set(fc=cor, ec='none', zorder=6.2, alpha=0.85)
    ax.plot([x, x], [y + h / 2, y - 3.1], color=T, lw=2.2, zorder=7)
    for d in (-1.35, 1.35):
        ax.add_patch(Ellipse((x + d, y - 3.1), 2.7, 1.1, fc='#E4E8EC', ec=T, lw=1.2, zorder=7))

def tambor(ax, x, y, cor):
    ax.add_patch(Polygon([(x - 6, y - 0.5), (x + 6, y - 0.5), (x + 4.4, y - 5.6), (x - 4.4, y - 5.6)], fc=cor, ec=T, lw=2, zorder=5, alpha=0.95))
    c = Circle((x, y + 0.6), 4.7)
    metal(ax, c, x, y + 0.6, 9.4, 9.4, z=6)
    for a in np.arange(0, 2 * np.pi, np.pi / 4):
        ax.plot([x + 1.1 * np.cos(a), x + 4.6 * np.cos(a)], [y + 0.6 + 1.1 * np.sin(a), y + 0.6 + 4.6 * np.sin(a)], color='#5D6771', lw=1.3, zorder=7)
    ax.add_patch(Circle((x, y + 0.6), 1.1, fc='#4F6F94', ec=T, lw=1.4, zorder=7.5))

def secador(ax, x, y, cor):
    metal(ax, caixa(x, y, 12, 7, 1.4), x, y, 12, 7, vert=False)
    for d in (-4, 4):
        ax.add_patch(Rectangle((x + d - 0.6, y - 4.1), 1.2, 8.2, fc='#6B747E', ec=T, lw=1.2, zorder=6))
        ax.add_patch(Circle((x + d, y - 4.9), 0.95, fc='#4F6F94', ec=T, lw=1.2, zorder=6))
    for d in (-1.7, 0, 1.7):
        ax.plot(x + d + 0.45 * np.sin(np.linspace(0, 3 * np.pi, 40)), np.linspace(y - 2, y + 2, 40), color='#D9541E', lw=2.2, zorder=7)

def chamas(ax, x, y, n, e=1.0):
    for d in (np.arange(n) - (n - 1) / 2) * 2.3 * e:
        for s, c in ((1, '#E2571B'), (0.58, '#FFC53A')):
            a = 1.25 * e * s
            h = 4.4 * e * s
            v = [(x + d, y), (x + d - 1.6 * a, y + 0.1 * h), (x + d - 0.9 * a, y + 0.55 * h), (x + d, y + h), (x + d + 0.9 * a, y + 0.55 * h), (x + d + 1.6 * a, y + 0.1 * h), (x + d, y)]
            ax.add_patch(PathPatch(Path(v, [1, 4, 4, 4, 4, 4, 4]), fc=c, ec='#A63A0C' if s == 1 else 'none', lw=1, zorder=8))

def fornalha(ax, x, y):
    ax.add_patch(Rectangle((x - 5.2, y + 5), 3.2, 5.8, fc='#A65B42', ec=T, lw=1.8, zorder=4))
    ax.add_patch(Rectangle((x - 5.8, y + 10.3), 4.4, 1.3, fc='#7B3F2D', ec=T, lw=1.5, zorder=5))
    ax.add_patch(Rectangle((x - 6.5, y - 6.5), 13, 12.5, fc='#B96A4E', ec=T, lw=2, zorder=5))
    for i, yy in enumerate(np.arange(y - 6.5, y + 6, 2.08)):
        ax.plot([x - 6.5, x + 6.5], [yy] * 2, color='#8C4A35', lw=1, zorder=5.2)
        for xx in np.arange(x - 6.5 + (1.6 if i % 2 else 3.2), x + 6.4, 3.2):
            ax.plot([xx, xx], [yy, min(yy + 2.08, y + 6)], color='#8C4A35', lw=1, zorder=5.2)
    ax.add_patch(caixa(x, y - 1.6, 9, 7.4, 2))
    ax.patches[-1].set(fc='#33201A', ec=T, lw=1.8, zorder=6)
    chamas(ax, x, y - 4.8, 3)

def pirolisador(ax, x, y):
    chamas(ax, x, y - 7.6, 4, 0.9)
    metal(ax, caixa(x, y + 0.8, 15, 7.6, 2.2), x, y + 0.8, 15, 7.6, vert=False, z=8.5)
    for d in (-4.8, 4.8):
        ax.add_patch(Rectangle((x + d - 0.8, y - 3.9), 1.6, 9.4, fc='#5B3A8C', ec=T, lw=1.4, zorder=9.2))
    ax.add_patch(caixa(x, y + 0.8, 6, 3.8, 1))
    ax.patches[-1].set(fc='#2B2B2B', ec=T, lw=1.4, zorder=9.3)
    texto(ax, x, y + 0.75, 'No O$_2$', 'white', 15)

def condensador(ax, x, y):
    c = Circle((x, y), 4.1)
    metal(ax, c, x, y, 8.2, 8.2)
    ax.plot([x - 4.1, x - 2, x - 0.7, x + 0.7, x + 2, x + 4.1], [y, y, y + 2.2, y - 2.2, y, y], color='#1E78B4', lw=2.8, zorder=7)

def silo(ax, x, y):
    for d in (-3.4, 3.4):
        ax.plot([x + d, x + d], [y - 7, y - 1], color=T, lw=2.4, zorder=4)
    p = Polygon([(x - 4.4, y + 5.4), (x, y + 8), (x + 4.4, y + 5.4), (x + 4.4, y - 2), (x + 1.1, y - 5.8), (x - 1.1, y - 5.8), (x - 4.4, y - 2)], joinstyle='round')
    metal(ax, p, x, y + 1, 8.8, 14)
    for yy in (y - 2, y + 0.5, y + 3, y + 5.4):
        ax.plot([x - 4.4, x + 4.4], [yy, yy], color='#5D6771', lw=1.2, zorder=6)

def graos(ax, x, y, l, h, cor, n=90, g=(1.5, 0.62), semente=3):
    r = np.random.default_rng(semente)
    base = np.array(to_rgb(cor))
    for _ in range(n):
        u = r.uniform(-1, 1)
        alt = h * (1 - abs(u) ** 1.6)
        yy = y + r.uniform(0, 1) * alt
        k = r.uniform(0.72, 1.25)
        ax.add_patch(Ellipse((x + u * l / 2, yy), g[0], g[1], angle=r.uniform(0, 180), fc=np.clip(base * k, 0, 1), ec=base * 0.5, lw=0.6, zorder=7 - yy / 1000))

def peneira(ax, x, y):
    for d in (-4.6, 4.6):
        ax.plot([x + d, x + d], [y - 7, y - 1 - 0.32 * d], color=T, lw=2.4, zorder=4)
    p = Polygon([(x - 6.5, y + 4.6), (x + 6.5, y + 0.4), (x + 6.5, y - 2.8), (x - 6.5, y + 1.4)], joinstyle='round')
    metal(ax, p, x, y + 1, 13, 8, vert=False)
    ax.plot([x - 6.2, x + 6.2], [y + 3, y - 1.2], color=T, lw=3, ls=(0, (1.2, 0.9)), zorder=7)
    for i, u in enumerate((-0.8, -0.45, -0.1, 0.25, 0.6)):
        ax.add_patch(Ellipse((x + 6.5 * u, y + 5.3 - 2.1 * (u + 1) + 0.2 * (i % 2)), 1.7, 0.7, angle=-18 + 30 * (i % 2), fc='#C99A3C', ec='#6B4A12', lw=0.8, zorder=7))

def folhas(ax, x, y):
    for i in range(4):
        ax.add_patch(Polygon([(x - 6 + 0.25 * i, y + 1.05 * i), (x + 3.4 + 0.25 * i, y + 1.05 * i), (x + 6 + 0.25 * i, y + 2.6 + 1.05 * i), (x - 3.4 + 0.25 * i, y + 2.6 + 1.05 * i)], fc=('#EFE3C4', '#F7EED6')[i % 2], ec='#8B7A4B', lw=1.3, zorder=6 + 0.1 * i))

def fluxo(ax, m):
    kg = lambda c: f'{m[c]:.0f} kg'
    ax.set(xlim=(0, 160), ylim=(0, 160))
    ax.set_aspect('equal')
    ax.axis('off')
    for a in ((1, 129, 159, 159, 'HUSK PREPARATION', 'prep'), (1, 87, 91, 127, 'ALKALINE PULPING', 'polpa'), (1, 45, 91, 85, 'SILICA RECOVERY', 'silica'), (1, 3, 91, 43, 'LIGNIN (POTENTIAL STEP)', 'lignina', True), (96, 66, 159, 127, 'PYROLYSIS', 'pirolise'), (96, 3, 159, 64, 'COMBUSTION', 'queima')):
        area(ax, *a)
    y = 142
    graos(ax, 14, 142.4, 19, 7.5, '#C99A3C', 120, (2.3, 0.8))
    pilula(ax, 14, 136.3, 23, 7.4, 'Rice husk\n1000 kg', AREA['prep'][1])
    cano(ax, 'solido', (24.5, 144), (35.6, 144))
    silo(ax, 40, 142.5)
    cano(ax, 'solido', (44.4, 142), (55.5, 142))
    peneira(ax, 62, 142)
    texto(ax, 40, 132.4, 'Silo')
    texto(ax, 62, 132.4, 'Screen')
    cano(ax, 'solido', (68.5, 142), (93.5, 142), (93.5, 109), (85, 109))
    cano(ax, 'solido', (93.5, 109), (100.5, 109))
    cano(ax, 'solido', (93.5, 109), (93.5, 46), (101.5, 46))
    ax.add_patch(Circle((93.5, 109), 1.1, fc=CANO['solido'], ec=T, lw=1, zorder=9))
    texto(ax, 127.5, 149.8, '1000 kg of dry husk (mean values)', AREA['prep'][1])
    K = [('Cellulose', 'C', 'polpa'), ('Lignin', 'L', 'lignina'), ('Hemicellulose', 'H', None), ('Ash', 'A', 'silica'), ('Other', 'O', None)]
    x = 98.5
    esc = 58 / sum((m[k] for _, k, _ in K))
    for i, (n, k, a) in enumerate(K):
        l = m[k] * esc
        ax.add_patch(Rectangle((x, 139.8), l, 6.6, fc=AREA[a][1] if a else '#B58A2A' if k == 'H' else '#8B8B8B', ec='white', lw=1.5, zorder=6))
        texto(ax, x + l / 2, 143, f'{m[k]:.0f}', 'white', 17)
        yy = 137 if i % 2 == 0 else 133.2
        ax.plot([x + l / 2] * 2, [139.6, yy + 1.5], color=T, lw=1.1, zorder=5)
        texto(ax, x + l / 2, yy, n, t=16)
        x += l
    pv, sv, lv, pi, qu = (AREA[k][1] for k in ('polpa', 'silica', 'lignina', 'pirolise', 'queima'))
    y = 107
    cano(ax, 'reag', (66.5, 117.3), (78.4, 117.3))
    tanque(ax, 80, y, '#B7793A')
    pilula(ax, 55, 117.3, 23, 4.8, 'NaOH, steam', borda=CANO['reag'])
    texto(ax, 80, 95.6, 'Digester')
    cano(ax, 'solido', (75, 105.5), (62.2, 105.5))
    tambor(ax, 56, 105, '#6B3A1B')
    cano(ax, 'solido', (51.3, 105.5), (43, 105.5))
    secador(ax, 36.5, 105.5, pv)
    cano(ax, 'solido', (30.5, 105.5), (24.6, 105.5))
    folhas(ax, 13, 110.4)
    pilula(ax, 13, 105, 22, 7.6, f"Cellulose pulp\n{kg('R4_polpa')}", pv)
    texto(ax, 49.5, 95.6, 'Filter')
    texto(ax, 36.5, 95.6, 'Dryer')
    texto(ax, 13, 98.6, f"{kg('celulose_polpa')} cellulose", pv, 16)
    for y, nome, cor, lic, kk in ((63, 'Silica', sv, '#9CC3E3', 'R4_silica'), (21, 'Dissolved lignin', lv, '#C98A4B', 'R4_lignina_dissolvida')):
        cano(ax, 'licor', (56, y + 36.4), (56, y + 13.1), (80, y + 13.1), (80, y + 9.4))
        tanque(ax, 80, y, lic)
        pilula(ax, 65.2, y + 6.4, 9, 4.4, 'Acid', borda=CANO['reag'])
        cano(ax, 'reag', (69.7, y + 5), (75, y + 5))
        texto(ax, 80, y - 11.4, 'Precipitation')
        cano(ax, 'solido', (75, y - 1.5), (62.2, y - 1.5))
        tambor(ax, 56, y - 2, lic)
        cano(ax, 'solido', (51.3, y - 1.5), (43, y - 1.5))
        secador(ax, 36.5, y - 1.5, cor)
        cano(ax, 'solido', (30.5, y - 1.5), (24.6, y - 1.5))
        texto(ax, 36.5, y - 11.4 if y > 40 else y - 9.3, 'Dryer')
        texto(ax, 49.5 if y > 40 else 64.5, y - 11.4 if y > 40 else y - 9.3, 'Filter')
        graos(ax, 13, y + 3, 18, 6.5, '#DCE6EE' if y > 40 else '#8A4B12', 130, (1.1, 0.9), 5)
        pilula(ax, 13, y - 2, 22, 7.6, f'{nome}\n{kg(kk)}', cor if y > 40 else None, cor)
    texto(ax, 54.2, 75.2, 'Black liquor', CANO['licor'], ha='right')
    texto(ax, 54.2, 33.2, 'Desilicated liquor', CANO['licor'], ha='right')
    cano(ax, 'licor', (56, 13.4), (56, 7), (49.2, 7))
    pilula(ax, 26, 7, 46, 5, f"Other dissolved matter, {kg('R4_sobra')}", borda=CANO['licor'])
    y = 109
    pirolisador(ax, 108, y)
    texto(ax, 108, 117.6, 'Pyrolyzer')
    cano(ax, 'gas', (115.5, y + 1), (126, y + 1))
    condensador(ax, 130.2, y + 1)
    texto(ax, 130.2, 117.6, 'Condenser')
    cano(ax, 'gas', (134.3, y + 1), (141.3, y + 1))
    pilula(ax, 149.8, y + 1, 16.8, 7.4, f"Oil + gas\n{kg('gas_pir')}", borda=CANO['gas'])
    cano(ax, 'solido', (102, 107), (102, 76.5), (110.9, 76.5))
    cano(ax, 'solido', (102, 93.5), (110, 93.5))
    pilula(ax, 120.5, 93.5, 20.5, 7.6, f"Biochar\n{kg('R2_biochar')}", pi)
    graos(ax, 141, 90.5, 17, 6.5, '#3A3A3A', 110, (1.9, 1.1), 8)
    texto(ax, 99.4, 85, 'or')
    y = 46
    fornalha(ax, 108, y)
    texto(ax, 122.5, 41.8, 'Furnace')
    cano(ax, 'gas', (114.5, y + 1.5), (126, y + 1.5))
    condensador(ax, 130.2, y + 1.5)
    texto(ax, 130.2, 55.2, 'Heat exchanger')
    cano(ax, 'gas', (134.3, y + 1.5), (141.3, y + 1.5))
    pilula(ax, 149.8, y + 1.5, 16.8, 7.4, f"Burned off\n{kg('gas_que')}", borda=CANO['gas'])
    cano(ax, 'solido', (102, 39.5), (102, 15.5), (110.9, 15.5))
    texto(ax, 104, 33.5, f"Ash, {kg('A')}", qu, ha='left')
    graos(ax, 125.5, 31, 13, 4.8, '#B9B9B4', 90, (1.1, 0.8), 4)
    for y, k2, cor in ((78, f"Desil. char\n{kg('R3_carbono')}", pi), (17, f"Residue\n{kg('residuo')}", None)):
        tanque(ax, 116, y, '#9CC3E3', 10, 13)
        cano(ax, 'solido', (121, y - 1.5), (126.4, y - 1.5))
        tambor(ax, 131.8, y - 2, '#9CC3E3')
        texto(ax, 123, y - 10.3, f"NaOH leaching (loss {kg('R3_perda')})" if y > 40 else 'NaOH leaching')
        cano(ax, 'solido', (137, y - 1.5), (139, y - 1.5), (139, y + 3.2), (142.3, y + 3.2))
        cano(ax, 'solido', (139, y - 1.5), (139, y - 6), (142.3, y - 6))
        pilula(ax, 150, y + 3.2, 15.6, 7.4, f"Silica\n{kg('R3_silica' if y > 40 else 'R1_silica')}", sv)
        pilula(ax, 150, y - 6, 15.6, 7.4, k2, cor)

def legenda(ax):
    ax.set(xlim=(0, 160), ylim=(0, 5))
    ax.axis('off')
    for x, t, n in ((3, 'solido', 'Solids'), (31, 'licor', 'Liquor'), (59, 'gas', 'Gas or vapor'), (96, 'reag', 'Reagents')):
        cano(ax, t, (x, 2.5), (x + 9, 2.5))
        texto(ax, x + 11, 2.5, n, ha='left')
    texto(ax, 158, 2.5, 'Each route closes at 1000 kg', ha='right')

def barras(ax, F):
    L = [('Combustion', 'Silica', 'R1_silica', 'silica'), ('Pyrolysis', 'Biochar', 'R2_biochar', 'pirolise'), ('Pyrolysis + leaching', 'Silica', 'R3_silica', 'silica'), ('Pyrolysis + leaching', 'Desilicated biochar', 'R3_carbono', 'pirolise'), ('Alkaline cascade', 'Cellulose pulp', 'R4_polpa', 'polpa'), ('Alkaline cascade', 'Silica', 'R4_silica', 'silica'), ('Alkaline cascade', 'Lignin (dissolved)', 'R4_lignina_dissolvida', 'lignina')]
    y, ys, ant, gr = (0, [], None, {})
    for r, *_ in L:
        y += 1.0 if r == ant else 1.45
        ys.append(y)
        gr.setdefault(r, []).append(y)
        ant = r
    for (r, n, k, c), yy in zip(L, ys):
        a, q, b = F.loc[k]
        ax.barh(yy, q, 0.74, color=AREA[c][1], ec=T, lw=1.4, zorder=3, hatch='//' if k == 'R4_lignina_dissolvida' else None, alpha=0.92)
        ax.errorbar(q, yy, xerr=[[q - a], [b - q]], fmt='none', ecolor=T, capsize=7, lw=2.2, capthick=2.2, zorder=4)
        ax.text(b + 10, yy, f'{q:.0f}', va='center', fontsize=TAM)
    ax.set_yticks(ys, [l[1] for l in L])
    ax.invert_yaxis()
    ax.set_ylim(max(ys) + 0.7, min(ys) - 0.7)
    ax.set_xlim(0, 700)
    ax.set_xlabel('Product (kg per 1000 kg of dry husk)', fontsize=19)
    ax.grid(axis='y', visible=False)
    ax.tick_params(axis='y', length=0)
    ax.minorticks_off()
    ax.tick_params(labelsize=TAM)
    v = list(gr.values())
    for r, w in gr.items():
        ax.text(690, np.mean(w), r, ha='right', va='center', fontsize=19, color='#4D4D4D', zorder=6, bbox=dict(fc='white', ec='none', pad=1.5))
    for p, q in zip(v, v[1:]):
        ax.axhline((p[-1] + q[0]) / 2, color='#8A8A8A', lw=1)

def inteiros(d, chaves, total=1000):
    v = np.array([d[k] for k in chaves])
    b = np.floor(v)
    o = np.argsort(b - v)
    b[o[:int(round(total - b.sum()))]] += 1
    d.update(zip(chaves, b))

def dados():
    S, R = B.simular()
    D = pd.DataFrame(dict(C=S['C'], H=S['H'], L=S['L'], A=S['A'], O=S['O'], R1_silica=R['queima']['silica'], gas_que=R['queima']['gas'], residuo=R['queima']['residuo'] + R['queima']['licor'], R2_biochar=R['pirolise']['carvao'], gas_pir=R['pirolise']['gas'], R3_silica=R['pirolise_alcali']['silica'], R3_carbono=R['pirolise_alcali']['carvao'], R3_perda=R['pirolise_alcali']['licor'], R4_polpa=R['cascata']['polpa'], R4_silica=R['cascata']['silica'], R4_lignina_dissolvida=R['cascata']['lignina'], R4_sobra=R['cascata']['licor'], celulose_polpa=S['C'] * (1 - S['fC'])))
    m = D.mean().to_dict()
    for k in (list('CHLAO'), ['R1_silica', 'gas_que', 'residuo'], ['R2_biochar', 'gas_pir'], ['R4_polpa', 'R4_silica', 'R4_lignina_dissolvida', 'R4_sobra']):
        inteiros(m, k)
    inteiros(m, ['R3_silica', 'R3_carbono', 'R3_perda'], m['R2_biochar'])
    return (B.faixa(D), m)

def main(saida):
    aplicar_estilo()
    F, medias = dados()
    fig = plt.figure(figsize=(16, 21))
    w = 0.97
    ax = fig.add_axes([0.025, 0.262, w, w * 16 / 21])
    ax.set_facecolor('none')
    fluxo(ax, medias)
    al = fig.add_axes([0.025, 0.244, w, w * 16 / 21 / 32])
    legenda(al)
    ax2 = fig.add_axes([0.185, 0.032, 0.795, 0.19])
    barras(ax2, F)
    fig.text(0.004, 0.982, 'a', fontsize=26)
    fig.text(0.004, 0.218, 'b', fontsize=26)
    fig.savefig(saida)
    return fig
