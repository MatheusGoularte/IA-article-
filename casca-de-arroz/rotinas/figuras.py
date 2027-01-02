import json, sys
import numpy as np, pandas as pd
from estilo import *
import modelo_rotas as M
from matplotlib.path import Path
from matplotlib.patches import PathPatch, Rectangle, Ellipse
from matplotlib.lines import Line2D
import matplotlib as mpl
ETAPA = {'banho alcalino': ('Alkaline bath', '#0072B2'), 'banho ácido': ('Acid bath', '#D55E00'), 'queima': ('Combustion', '#C00000'), 'lavagem': ('Washing', '#56B4E9'), 'hidrotérmico': ('Hydrothermal', '#009E73'), 'branqueamento': ('Bleaching', '#E69F00'), 'enzimático': ('Enzymatic', '#CC79A7'), 'pirólise': ('Pyrolysis', '#3B3B3B'), 'moagem': ('Milling', '#8C6D1F'), 'solvente': ('Solvent', '#7B5EA7'), 'ativação': ('Activation', '#5A5A2E'), 'outras': ('Other steps', '#A0A0A0')}
PRODUTO = {'silica': 'Silica', 'adsorvente': 'Adsorbents', 'acucar_biocomb': 'Sugars and biofuels', 'carvao': 'Carbons', 'catalisador': 'Catalysts', 'composito': 'Composites', 'celulose': 'Cellulose', 'zeolita': 'Zeolites', 'nanocelulose': 'Nanocellulose', 'construcao_ceramica': 'Cement and ceramics', 'bateria': 'Batteries', 'lignina': 'Lignin', 'outro': 'Other uses'}

def prod(f):
    return PRODUTO.get(f, 'Other uses')

def etp(o):
    return o if o in ETAPA else 'outras'

def encaixa(fig, ax, x0, x1, base, folga, escala=None):
    w, h = fig.get_size_inches()
    velho = ax.get_position(original=False)
    fig.canvas.draw()
    velho = ax.get_window_extent().width
    a = (ax.get_ylim()[1] - ax.get_ylim()[0]) / (ax.get_xlim()[1] - ax.get_xlim()[0])
    alt = (x1 - x0) * w * a / h
    ax.set_position([x0, base.get_position().y1 + folga, x1 - x0, alt])
    fig.canvas.draw()
    f = escala or ax.get_window_extent().width / velho
    for t in ax.texts:
        if t.get_text() not in 'abcde':
            t.set_fontsize(t.get_fontsize() * f)
    for q in ax.patches:
        if isinstance(q, FancyArrowPatch):
            q.set_mutation_scale(q.get_mutation_scale() * f)
            q.set_linewidth(q.get_linewidth() * f)
PARTE = {'banho ácido': 0, 'banho alcalino': 0, 'queima': 0}

def figura_casca(R, K, arq):
    fig = plt.figure(figsize=(12, 15.2))
    g = fig.add_gridspec(3, 1, height_ratios=[1.02, 0.8, 1], hspace=0.27)
    ax = eixo_esquema(fig, g[0], 16, 7.1)
    n = {o: R[R.op == o].id.nunique() for o in ('banho alcalino', 'banho ácido', 'queima')}
    tot = R.id.nunique()
    q = lambda o, r, c: R[(R.op == o) & (R.rg == r)][c].median()
    cartas = [('Raw husk', 'cinza', None, ['Silica shell over', 'cellulose, lignin', 'and hemicellulose']), ('Acid bath', 'laranja', 'banho ácido', ['Removes metals, part', 'of the hemicellulose;', 'silica stays']), ('Alkaline bath', 'azul', 'banho alcalino', ['Dissolves silica, part of', 'lignin, hemicellulose;', 'cellulose-rich solid']), ('Combustion', 'rosa', 'queima', ['Oxidizes the', 'organic matter;', 'silica-rich ash stays'])]
    for k, (t, cor, o, tx) in enumerate(cartas):
        x = 0.1 + k * 4
        quadro(ax, x, 0.1, 3.8, 6.8, cor)
        c = x + 1.9
        ax.text(c, 6.45, t, ha='center', va='center', fontsize=17)
        y0 = 3.55
        casca_ok = o != 'banho alcalino'
        org = o != 'queima'
        if org:
            ax.add_patch(Rectangle((x + 0.5, y0), 2.8, 1.45, fc='#D9B77E' if o != 'banho alcalino' else '#F7EFD9', ec='black', lw=1.2, zorder=3))
            if o != 'banho alcalino':
                r = np.random.default_rng(3)
                for _ in range(26):
                    ax.add_patch(Circle((x + 0.62 + 2.56 * r.random(), y0 + 0.1 + 1.25 * r.random()), 0.06, fc='#7A4A1E', ec='none', zorder=4))
            for yy in np.linspace(y0 + 0.2, y0 + 1.25, 5):
                xx = np.linspace(x + 0.55, x + 3.25, 60)
                ax.plot(xx, yy + 0.05 * np.sin(6 * (xx - x)), color='#3F8F4F', lw=3.2, zorder=5)
        else:
            r = np.random.default_rng(5)
            for _ in range(38):
                ax.add_patch(Circle((x + 0.6 + 2.6 * r.random(), y0 + 0.1 + 0.75 * r.random()), 0.11, fc='#9CC3E6', ec='#2F5E8C', lw=0.8, zorder=4))
        if casca_ok and org:
            for j in range(7):
                ax.add_patch(Ellipse((x + 0.7 + j * 0.4, y0 + 1.5), 0.42, 0.36, fc='#9CC3E6', ec='#2F5E8C', lw=1, zorder=6))
        sobe = {'banho ácido': [('#8E44AD', 0.75), ('#8E44AD', 1.9), ('#B8860B', 3.05)], 'banho alcalino': [('#2F5E8C', 0.75), ('#7A4A1E', 1.9), ('#B8860B', 3.05)], 'queima': [('#8A8A8A', 0.75), ('#8A8A8A', 1.9), ('#8A8A8A', 3.05)]}.get(o, [])
        for cc, dx in sobe:
            seta(ax, (x + dx, y0 + (1.15 if not org else 1.75)), (x + dx, y0 + 2.45), cc, 2.6, 17, 9)
        for j, l in enumerate(tx):
            ax.text(c, 3.0 - j * 0.47, l, ha='center', va='center', fontsize=13.5)
        if o:
            rg = {'banho ácido': 'HCl', 'banho alcalino': 'NaOH', 'queima': 'queima'}[o]
            T, t, cn = (q(o, rg, z) for z in ('T', 't', 'conc'))
            l1 = f'{rg} {cn:.1f}%, {T:.0f} °C, {t / 60:g} h' if rg != 'queima' else f'{T:.0f} °C, {t / 60:g} h'
            ax.text(c, 1.2, l1, ha='center', va='center', fontsize=12.5, color='#C00000')
            ax.text(c, 0.65, f'{PARTE[o]:.0f}% of the articles', ha='center', va='center', fontsize=13.5)
        else:
            ax.add_patch(Ellipse((x + 0.45, 1.5), 0.3, 0.26, fc='#9CC3E6', ec='#2F5E8C'))
            ax.text(x + 0.72, 1.5, 'Silica', va='center', fontsize=12.5)
            ax.plot([x + 1.95, x + 2.25], [1.5, 1.5], color='#3F8F4F', lw=3.5)
            ax.text(x + 2.35, 1.5, 'Cellulose', va='center', fontsize=12.5)
            ax.add_patch(Circle((x + 0.45, 0.8), 0.09, fc='#7A4A1E'))
            ax.text(x + 0.72, 0.8, 'Lignin', va='center', fontsize=12.5)
            ax.add_patch(Rectangle((x + 1.95, 0.68), 0.3, 0.24, fc='#D9B77E', ec='black'))
            ax.text(x + 2.35, 0.8, 'Hemicell.', va='center', fontsize=12.5)
    letra_painel(ax, 'a', (4, 0))
    esq = ax
    ax = fig.add_subplot(g[1])
    base = ax
    L = [('celulose (%)', 'Cellulose', '#3F8F4F'), ('lignina (%)', 'Lignin', '#7A4A1E'), ('hemicelulose (%)', 'Hemicellulose', '#C9963F'), ('cinza (%)', 'Ash', '#4F81B0'), ('extrativos (%)', 'Extractives', '#8A8A8A')]
    r = np.random.default_rng(0)
    nomes = []
    for k, (c, nm, cor) in enumerate(L):
        v = K.groupby('id')[c].median().dropna().values
        q1, m, q3 = np.percentile(v, [25, 50, 75])
        ax.add_patch(Rectangle((k - 0.36, q1), 0.34, q3 - q1, fc=cor, alpha=0.35, ec='black', lw=1.4, zorder=3))
        ax.plot([k - 0.36, k - 0.02], [m, m], color='black', lw=3, zorder=4)
        ax.text(k - 0.19, q3 + 1, f'{m:.1f}', ha='center', va='bottom', fontsize=15, zorder=9)
        esferas(ax, k + 0.22 + 0.24 * (r.random(len(v)) - 0.5), v, cor, 62)
        nomes.append(f'{nm}\n(n = {len(v)})')
    ax.set(xlim=(-0.55, 4.55), ylim=(-2.5, 62), ylabel='Content in raw husk (wt%)')
    ax.set_xticks(range(5), nomes, fontsize=15)
    ax.tick_params(axis='x', length=0)
    ax.xaxis.grid(False)
    divisoes_menores(ax)
    letra_painel(ax, 'b')
    gg = g[2].subgridspec(1, 3, wspace=0.09)
    ordem = [('banho alcalino', 'NaOH', 'NaOH'), ('banho alcalino', 'KOH', 'KOH'), ('banho alcalino', 'NH4OH', 'NH$_4$OH'), ('banho ácido', 'HCl', 'HCl'), ('banho ácido', 'H2SO4', 'H$_2$SO$_4$'), ('banho ácido', 'HNO3', 'HNO$_3$'), ('banho ácido', 'acetico', 'Acetic acid'), ('branqueamento', 'H2O2', 'H$_2$O$_2$'), ('queima', 'queima', 'Combustion'), ('pirólise', 'queima', 'Pyrolysis')]
    for j, (c, xl, log) in enumerate([('T', 'Temperature (°C)', 0), ('t', 'Time (h)', 1), ('conc', 'Concentration (wt%)', 1)]):
        ax = fig.add_subplot(gg[j])
        for k, (o, rg, nm) in enumerate(ordem):
            v = R[(R.op == o) & (R.rg == rg)][c].dropna().values / (60 if c == 't' else 1)
            if c == 'conc' and rg == 'queima' or len(v) < 8:
                ax.text(0.5, len(ordem) - 1 - k, 'not used' if rg == 'queima' else 'few data', transform=ax.get_yaxis_transform(), ha='center', va='center', fontsize=12, color='#777777')
                continue
            a, q1, m, q3, b = np.percentile(v, [10, 25, 50, 75, 90])
            y = len(ordem) - 1 - k
            cor = ETAPA[o][1]
            ax.plot([a, b], [y, y], color=cor, lw=2.4, zorder=3)
            ax.plot([q1, q3], [y, y], color=cor, lw=9, alpha=0.45, solid_capstyle='butt', zorder=3)
            esferas(ax, [m], [y], cor, 150)
        ax.set(xlabel=xl, ylim=(-0.6, len(ordem) - 0.4))
        ax.set_yticks(range(len(ordem)), [z[2] for z in ordem][::-1] if j == 0 else [])
        ax.tick_params(axis='y', length=0)
        if log:
            ax.set_xscale('log')
            tk = [0.5, 1, 2, 5, 10, 24] if c == 't' else [1, 2, 5, 10, 25, 50]
            ax.set_xticks(tk, [f'{z:g}' for z in tk])
            ax.xaxis.set_minor_locator(mpl.ticker.NullLocator())
            ax.set_xlim(*((0.3, 60) if c == 't' else (0.45, 90)))
        else:
            ax.set_xlim(0, 900)
            ax.set_xticks([0, 200, 400, 600, 800])
        letra_painel(ax, 'cde'[j], (-4, 6))
    encaixa(fig, esq, 0.065, 0.9, base, 0.03)
    fig.savefig(arq)
    plt.close(fig)

def fita(ax, x0, x1, a0, a1, b0, b1, cor):
    m = (x0 + x1) / 2
    v = [(x0, a1), (m, a1), (m, b1), (x1, b1), (x1, b0), (m, b0), (m, a0), (x0, a0), (x0, a1)]
    c = [1, 4, 4, 4, 2, 4, 4, 4, 79]
    ax.add_patch(PathPatch(Path(v, c), fc=cor, ec='none', alpha=0.42, zorder=2))
PT = dict(acid='banho ácido', alkali='banho alcalino', burning='queima', pyrolysis='pirólise', hydrothermal='hidrotérmico', bleaching='branqueamento', solvent='solvente', enzymatic='enzimático', activation='ativação')

def figura_rotas(A, D, arq):
    S = pd.DataFrame(dict(p=D['rota'].map(lambda r: PT[r[0]]), u=D['rota'].map(lambda r: PT[r[-1]]), f=D['familia'].map(prod)))
    N = len(S)
    fig = plt.figure(figsize=(12, 15.4))
    g = fig.add_gridspec(2, 2, height_ratios=[1.45, 1], width_ratios=[1.25, 1], hspace=0.13, wspace=0.2)
    ax = fig.add_subplot(g[0, :])
    ax.axis('off')
    ax.set(xlim=(-0.02, 3.02), ylim=(-0.02, 1.07))
    gap = 0.012
    larg = 0.07
    xs = [0.52, 1.5, 2.36]

    def colu(s, o):
        t = s.value_counts()
        o = [z for z in o if z in t.index]
        h = 1 - gap * (len(o) - 1)
        y = 1
        d = {}
        for z in o:
            a = t[z] / N * h
            d[z] = [y - a, y, h]
            y -= a + gap
        return d
    op = [z for z in S.p.value_counts().index if z != 'outras'] + ['outras']
    ou = [z for z in S.u.value_counts().index if z != 'outras'] + ['outras']
    of = [z for z in S.f.value_counts().index if z != 'Other uses'] + ['Other uses']
    D = [colu(S.p, op), colu(S.u, ou), colu(S.f, of)]
    for x, lado in ((0, 1), (1, 2)):
        c0, c1 = [('p', 'u'), ('u', 'f')][x]
        topo0 = {k: v[1] for k, v in D[x].items()}
        topo1 = {k: v[1] for k, v in D[x + 1].items()}
        ct = S.groupby([c0, c1]).size()
        for z0 in D[x]:
            for z1 in D[x + 1]:
                n = ct.get((z0, z1), 0)
                if n:
                    a = n / N * D[x][z0][2]
                    b = n / N * D[x + 1][z1][2]
                    fita(ax, xs[x] + larg, xs[x + 1], topo0[z0] - a, topo0[z0], topo1[z1] - b, topo1[z1], ETAPA[z0][1])
                    topo0[z0] -= a
                    topo1[z1] -= b

    def espalha(d, minimo=0.029):
        k = list(d)
        c = [(d[z][0] + d[z][1]) / 2 for z in k]
        for _ in range(400):
            for i in range(len(c) - 1):
                f = minimo - (c[i] - c[i + 1])
                if f > 1e-06:
                    c[i] += f / 2
                    c[i + 1] -= f / 2
        return dict(zip(k, c))
    for j, d in enumerate(D):
        col = ['p', 'u', 'f'][j]
        yc = espalha(d)
        for z, (a, b, _) in d.items():
            n = (S[col] == z).sum()
            ax.add_patch(Rectangle((xs[j], a), larg, b - a, fc=ETAPA[z][1] if j < 2 else '#5A6B5D', ec='black', lw=1, zorder=4))
            nm = ETAPA[z][0] if j < 2 else z
            if j < 2:
                ax.text(xs[j] - 0.02 if j == 0 else xs[j] - 0.015, yc[z], f'{nm} ({n})', ha='right', va='center', fontsize=14 if j == 0 else 13, zorder=7, bbox=None if j == 0 else dict(fc='white', ec='none', alpha=0.72, pad=1))
            else:
                ax.text(xs[j] + larg + 0.02, yc[z], f'{nm} ({n})', ha='left', va='center', fontsize=14)
        ax.text(xs[j] + larg / 2, 1.04, ['First chemical step', 'Last chemical step', 'Product'][j], ha='center', va='center', fontsize=17)
    ax.text(3.0, -0.012, f'n = {N:,} articles', ha='right', va='center', fontsize=15)
    letra_painel(ax, 'a', (14, -14))
    q = ax.get_position()
    ax.set_position([-0.03, q.y0, q.x1 + 0.03, q.height])
    ax = fig.add_subplot(g[1, 0])
    B = A.assign(f=A.familia.map(prod))
    ct = pd.crosstab(B.f, B['commodity ou aplicação'])
    ct['s'] = ct[['aplicação', 'commodity']].sum(axis=1)
    o = [z for z in ct.sort_values('s').index if z != 'Other uses']
    o = ['Other uses'] + o
    y = np.arange(len(o))
    ap, cm = (ct.loc[o, 'aplicação'].values, ct.loc[o, 'commodity'].values)
    ax.barh(y, ap, 0.72, color='#4F81B0', ec='black', lw=1, label='Application', zorder=3)
    ax.barh(y, cm, 0.72, left=ap, color='#E69F00', ec='black', lw=1, label='Commodity', zorder=3)
    for i in y:
        ax.text(ap[i] + cm[i] + 6, i, f'{cm[i] / (ap[i] + cm[i]) * 100:.0f}%', va='center', fontsize=13)
    ax.set_yticks(y, o)
    ax.tick_params(axis='y', length=0)
    ax.yaxis.grid(False)
    ax.set(xlabel='Number of articles', xlim=(0, 1.16 * max(ap + cm)), ylim=(-0.6, len(o) - 0.4))
    ax.legend(loc='lower right')
    ax.text(0.97, 0.2, '% = commodity share', transform=ax.transAxes, ha='right', fontsize=13)
    letra_painel(ax, 'b')
    ax = fig.add_subplot(g[1, 1])
    an = A.ano.astype(int)
    yr = np.arange(2005, 2027)
    v = [(an == z).sum() for z in yr]
    ax.bar(yr, v, 0.8, color='#8DB08A', ec='black', lw=1, zorder=3)
    ax.set(xlabel='Publication year', ylabel='Number of articles', xlim=(2004, 2027))
    ax.set_xticks([2005, 2010, 2015, 2020, 2025])
    divisoes_menores(ax)
    ax.xaxis.grid(False)
    letra_painel(ax, 'c')
    fig.savefig(arq)
    plt.close(fig)
    return S

def figura_ia(R, arq):
    O = json.load(open('resultado_ia.json'))
    P = pd.read_excel(M.ARQ, sheet_name='Prova')
    fig = plt.figure(figsize=(12, 13.6))
    g = fig.add_gridspec(3, 2, height_ratios=[0.78, 1, 1], hspace=0.3, wspace=0.27)
    ax = eixo_esquema(fig, g[0, :], 16, 5.1)
    cor = {'ac': '#D55E00', 'al': '#0072B2', 'qu': '#C00000'}
    quadro(ax, 0.1, 0.1, 3.7, 4.8, 'cinza')
    ax.text(1.95, 4.5, 'Articles', ha='center', va='center', fontsize=16)
    for i in range(5):
        for j in range(4):
            e = (i, j) in [(1, 2), (3, 1)]
            ax.add_patch(Rectangle((0.5 + j * 0.75, 1.05 + i * 0.58), 0.55, 0.45, fc='white' if not e else '#F4C7C3', ec='black' if not e else '#C00000', lw=1.2 if not e else 2.4, zorder=4))
    ax.text(1.95, 0.55, '1 in 10 held out', ha='center', va='center', fontsize=14, color='#C00000')
    seta(ax, (3.9, 2.5), (4.5, 2.5))
    quadro(ax, 4.6, 0.1, 3.7, 4.8, 'azul')
    ax.text(6.45, 4.5, 'Held-out route', ha='center', va='center', fontsize=16)
    for j, (t, c) in enumerate([('Acid bath', '#D55E00'), ('Combustion', '#C00000'), ('?', '#777777')]):
        y = 3.3 - j * 1.1
        ax.add_patch(FancyBboxPatch((5.15, y), 2.6, 0.68, boxstyle='round,pad=0,rounding_size=.12', fc='white', ec=c, lw=2.4, ls='-' if t != '?' else '--', zorder=4))
        ax.text(6.45, y + 0.34, t, ha='center', va='center', fontsize=14, color=c, zorder=5)
        if j < 2:
            seta(ax, (6.45, y - 0.03), (6.45, y - 0.4), '#3B3B3B', 2, 13)
    ax.text(6.45, 0.55, 'What comes next?', ha='center', va='center', fontsize=13)
    for k, (t, c, l, yy) in enumerate([('AI model', 'verde', ['uses product, steps', 'and reagents'], 2.6), ('Simple rule', 'amarelo', ['most common choice', 'after the same step'], 0.1)]):
        seta(ax, (8.4, 2.5), (9.0, yy + 1.15))
        quadro(ax, 9.1, yy, 3.4, 2.3, c)
        ax.text(10.8, yy + 1.8, t, ha='center', va='center', fontsize=16)
        [ax.text(10.8, yy + 1.1 - 0.48 * i, z, ha='center', va='center', fontsize=12.5) for i, z in enumerate(l)]
        seta(ax, (12.6, yy + 1.15), (13.1, 2.5))
    quadro(ax, 13.2, 0.1, 2.7, 4.8, 'roxo')
    ax.text(14.55, 4.5, 'Score', ha='center', va='center', fontsize=16)
    [ax.text(14.55, 3.2 - 0.55 * i, z, ha='center', va='center', fontsize=13) for i, z in enumerate(['compared', 'with the real', 'route'])]
    letra_painel(ax, 'a', (4, 0))
    esq = ax
    ax = fig.add_subplot(g[1, 0])
    base = ax
    d = [('reagente', 'Reagent'), ('concentração', 'Conc.'), ('temperatura', 'Temp.'), ('tempo', 'Time')]
    for k, (c, nm) in enumerate(d):
        z = P[P['dado'] == c]
        a = z['resultado'] == 'certo'
        m = a.mean() * 100
        lo, hi = wilson(a.sum(), len(a))
        ax.bar(k, m, 0.62, color='#4F81B0', ec='black', lw=1.2, zorder=3)
        ax.errorbar(k, m, [[m - lo], [hi - m]], color='black', capsize=6, lw=2, zorder=5)
        ax.text(k, 6, f'{m:.0f}%\n(n = {len(a)})', ha='center', color='white', fontsize=14, zorder=6)
    ax.set_xticks(range(4), [z[1] for z in d])
    ax.tick_params(axis='x', length=0)
    ax.xaxis.grid(False)
    ax.set(ylim=(0, 105), ylabel='Values read correctly (%)')
    divisoes_menores(ax)
    letra_painel(ax, 'b')

    def pares(ax, itens, yl, ltr):
        for k, (c, nm) in enumerate(itens):
            for dx, q, cr, lb in ((-0.2, 'ia', '#009E73', 'AI model'), (0.2, 'regra', '#E69F00', 'Simple rule')):
                m, lo, hi = O[c][q]
                ax.bar(k + dx, m, 0.38, color=cr, ec='black', lw=1.2, zorder=3, label=lb if k == 0 else None)
                ax.errorbar(k + dx, m, [[m - lo], [hi - m]], color='black', capsize=5, lw=1.8, zorder=5)
                ax.text(k + dx, hi + 1.5, f'{m:.0f}', ha='center', va='bottom', fontsize=14)
        ax.set_xticks(range(len(itens)), [z[1] for z in itens])
        ax.tick_params(axis='x', length=0)
        ax.xaxis.grid(False)
        ax.set(ylim=(0, 119), ylabel=yl, yticks=range(0, 101, 20))
        ax.legend(loc='upper left', ncol=2, columnspacing=1.2)
        divisoes_menores(ax)
        letra_painel(ax, ltr)
    ax = fig.add_subplot(g[1, 1])
    Z = json.load(open('prova_rotas.json'))
    for k, (c, nm) in enumerate([('P', 'Steps\nprecision'), ('R', 'Steps\nrecall'), ('F1', 'Steps\nF1'), ('ordem', 'Order of\nthe steps'), ('exata', 'Whole\nroute'), ('classe', 'Product\nclass')]):
        m, lo, hi = Z[c]
        ax.bar(k, m, 0.74, color='#8C7BB5', ec='black', lw=1.2, zorder=3)
        ax.errorbar(k, m, [[m - lo], [hi - m]], color='black', capsize=6, lw=2, zorder=5)
        ax.text(k, 6, f'{m:.0f}%', ha='center', color='white', fontsize=13.5, zorder=6)
    ax.set_xticks(range(6), ['Steps\nprecision', 'Steps\nrecall', 'Steps\nF1', 'Order of\nthe steps', 'Whole\nroute', 'Product\nclass'], fontsize=11.5)
    ax.tick_params(axis='x', length=0)
    ax.xaxis.grid(False)
    ax.set(ylim=(0, 105), ylabel='Routes rebuilt correctly (%)')
    divisoes_menores(ax)
    letra_painel(ax, 'c')
    pares(fig.add_subplot(g[2, 0]), [('etapa_1', 'Next step\n(1 pred.)'), ('etapa_3', 'Next step\n(3 pred.)'), ('reagente_1', 'Reagent\n(1 pred.)'), ('reagente_3', 'Reagent\n(3 pred.)')], 'Held-out steps matched (%)', 'd')
    pares(fig.add_subplot(g[2, 1]), [('T', 'Temperature\n(±20 °C)'), ('t', 'Time\n(within 2×)'), ('conc', 'Concentration\n(within 2×)')], 'Held-out values within range (%)', 'e')
    encaixa(fig, esq, 0.06, 0.9, base, 0.045)
    fig.savefig(arq)
    plt.close(fig)

def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / 2 / n) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / d
    return ((c - h) * 100, (c + h) * 100)

def faixas(R):
    J = {}
    for c, log in (('T', 0), ('t', 1), ('conc', 1)):
        D = R[~R.rg.isin(['agua', 'nenhum', 'queima'])] if c == 'conc' else R
        D = D[D[c].notna()].reset_index(drop=True)
        ok = np.zeros(len(D))
        for tr, te in M.dobras(D):
            T = D.iloc[tr]
            a, b = ({k: v[c].values for k, v in T.groupby(['op', 'rg'])}, {k: v[c].values for k, v in T.groupby('op')})
            for i in te:
                v = a.get((D.op[i], D.rg[i]), [])
                v = v if len(v) >= 10 else b.get(D.op[i], T[c].values)
                lo, hi = np.percentile(v, [10, 90])
                ok[i] = lo <= D[c][i] <= hi
        J[c] = dict(dentro=[ok.mean() * 100, *M.ic(ok, D.id.values) * 100], n=len(D), artigos=int(D.id.nunique()))
    json.dump(J, open('faixas.json', 'w'))
    return J
