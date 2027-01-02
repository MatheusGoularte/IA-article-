import json, sys
import numpy as np, pandas as pd, matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch, Circle, Polygon, Arc
from matplotlib.lines import Line2D
import fluxograma as G
from fluxograma import texto, area, pilula, cano, graos, caixa, tanque, condensador, chamas, AREA, T
from estilo import aplicar_estilo
AREA.update(liter=('#EAF0F6', '#2F5D86'), banco=('#F3EEE2', '#7A5A1E'), ia=('#E5F3EC', '#1B7A55'), bio=('#ECE4F4', '#5B3A8C'), rank=('#FDEBDD', '#B5541A'))
COR = dict(silica='#1F5F99', polpa='#3E7A2C', carvao='#5B3A8C', lignina='#8A4B12')
ROTULO = {'alkali': 'Alkali', 'acid': 'Acid', 'burning': 'Combustion', 'pyrolysis': 'Pyrolysis', 'bleaching': 'Bleaching'}

def folha(ax, x, y, l=7, h=9, c='#2F5D86', z=5):
    ax.add_patch(Polygon([(x, y), (x + l, y), (x + l, y + h - 2), (x + l - 2, y + h), (x, y + h)], fc='white', ec=T, lw=1.6, zorder=z))
    ax.add_patch(Polygon([(x + l - 2, y + h), (x + l - 2, y + h - 2), (x + l, y + h - 2)], fc='#C9D6E2', ec=T, lw=1.2, zorder=z + 0.1))
    for i, k in enumerate((0.55, 0.8, 0.8, 0.6, 0.8)):
        ax.plot([x + 0.9, x + 0.9 + k * (l - 1.8)], [y + h - 2.6 - 1.25 * i] * 2, color=c if i == 0 else '#9AA7B3', lw=2.6 if i == 0 else 1.6, zorder=z + 0.2, solid_capstyle='butt')

def cilindro(ax, x, y, l=17, h=15):
    from matplotlib.patches import Ellipse
    for i in range(3):
        yy = y + i * h / 3
        ax.add_patch(Rectangle((x - l / 2, yy), l, h / 3, fc=('#C9A45A', '#D8B873', '#E6CC93')[i], ec='none', zorder=5))
        ax.add_patch(Ellipse((x, yy), l, 3.4, fc=('#C9A45A', '#C9A45A', '#D8B873')[i], ec=T, lw=1.5, zorder=5.1 + i * 0.1))
    ax.add_patch(Ellipse((x, y + h), l, 3.4, fc='#F3E2B8', ec=T, lw=1.8, zorder=6))
    for d in (-1, 1):
        ax.plot([x + d * l / 2] * 2, [y, y + h], color=T, lw=1.8, zorder=6)

def passo(ax, x, y, s, c, l=15):
    ax.add_patch(FancyBboxPatch((x - l / 2, y - 2.3), l, 4.6, boxstyle='round,pad=0,rounding_size=1.3', fc='white', ec=c, lw=2.6, zorder=6))
    texto(ax, x, y - 0.1, s, c)

def arvore(ax, x, y):
    N = {(0, 0): (x, y + 8), (1, 0): (x - 5, y + 4), (1, 1): (x + 5, y + 4), (2, 0): (x - 7.6, y), (2, 1): (x - 2.5, y), (2, 2): (x + 2.5, y), (2, 3): (x + 7.6, y)}
    for a, b in (((0, 0), (1, 0)), ((0, 0), (1, 1)), ((1, 0), (2, 0)), ((1, 0), (2, 1)), ((1, 1), (2, 2)), ((1, 1), (2, 3))):
        ax.plot(*zip(N[a], N[b]), color=T, lw=1.8, zorder=4)
    for k, p in N.items():
        ax.add_patch(Circle(p, 1.45, fc=('#1B7A55', '#57B08B', '#C6E6D6')[k[0]], ec=T, lw=1.4, zorder=5))

def figura_ciclo(saida, n):
    aplicar_estilo()
    fig = plt.figure(figsize=(16, 13.4))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set(xlim=(0, 160), ylim=(0, 134))
    ax.axis('off')
    ax.set_aspect('equal')
    area(ax, 2, 90, 76, 132, '1  OPEN LITERATURE', 'liter')
    area(ax, 84, 90, 158, 132, '2  DATABASE', 'banco')
    area(ax, 84, 46, 158, 84, '3  ROUTE GENERATOR (AI)', 'ia')
    area(ax, 2, 46, 76, 84, '4  VIRTUAL BIOREFINERY', 'bio')
    area(ax, 2, 2, 158, 40, '5  ROUTES RANKED BY CHANCE, MASS AND NUMBER OF ARTICLES', 'rank')
    for i, (x, y) in enumerate(((6, 106), (9, 104), (12, 102))):
        folha(ax, x, y, 11, 15, z=5 + i)
    for i, (v, s) in enumerate(((n['registros'], 'records found'), (n['texto'], 'full texts'), (n['lidos'], 'articles read'))):
        y = 119.5 - 7.2 * i
        l = 40 - 6 * i
        ax.add_patch(Rectangle((30, y - 2.7), l, 5.4, fc='#2F5D86', ec=T, lw=1.4, alpha=1 - 0.22 * i, zorder=5))
        texto(ax, 31.5, y, f'{v:,}', 'white', ha='left')
        texto(ax, 31.5 + 11, y, s, 'white' if i == 0 else T, 16, ha='left') if i == 0 else texto(ax, 30 + l + 1.2, y, s, T, 16, ha='left')
    texto(ax, 39, 94, 'Language model reads, every value keeps its sentence', AREA['liter'][1], 16.5)
    cilindro(ax, 99, 101)
    texto(ax, 121, 93.6, f"{n['acerto']}% of values and {n['f1']}% of steps read correctly", AREA['banco'][1], 17)
    for i, (a, b) in enumerate(((f"{n['artigos']:,}", 'articles'), (f"{n['etapas']:,}", 'process steps'), (f"{n['seq']:,}", 'articles with a route'), (f"{n['distintas']}", 'different routes'))):
        y = 120.5 - 6.3 * i
        texto(ax, 126, y, a, AREA['banco'][1], 22, ha='right')
        texto(ax, 127.5, y, b, ha='left')
    arvore(ax, 97, 59)
    texto(ax, 97, 54, 'Random forest', AREA['ia'][1])
    texto(ax, 97, 50.2, '400 trees', T, 16)
    c = AREA['ia'][1]
    pilula(ax, 133, 74, 32, 4.8, 'Target product', c)
    cano(ax, 'solido', (133, 71.5), (133, 68.6))
    passo(ax, 118, 65.5, 'Alkali', '#0072B2', 13)
    passo(ax, 133, 65.5, 'Acid', '#D55E00', 11)
    passo(ax, 149, 65.5, 'Combustion', '#C00000', 17)
    passo(ax, 118, 58.3, 'Acid', '#D55E00', 11)
    passo(ax, 133, 58.3, 'Alkali', '#0072B2', 13)
    passo(ax, 149, 58.3, 'Alkali', '#0072B2', 13)
    for x in (118, 133, 149):
        cano(ax, 'gas', (x, 63.2), (x, 60.7))
    texto(ax, 133, 51.2, f"tested on {n['recentes']} newer articles", T, 16.5)
    tanque(ax, 13, 64, '#9CC3E3', 10, 13)
    condensador(ax, 27, 64)
    texto(ax, 20, 52.4, 'Mass balance', AREA['bio'][1])
    cano(ax, 'solido', (18, 64), (22.9, 64))
    for i, (s, cc) in enumerate((('Silica', 'silica'), ('Cellulose pulp', 'polpa'), ('Biochar', 'carvao'), ('Dissolved lignin', 'lignina'))):
        pilula(ax, 54, 74.6 - 6 * i, 30, 4.8, s, COR[cc])
        cano(ax, 'solido', (34.5, 64), (34.5, 74.6 - 6 * i), (38.9, 74.6 - 6 * i))
    ax.plot([31.1, 34.5], [64, 64], color=G.CANO['solido'], lw=4.2, zorder=3)
    texto(ax, 54, 51.2, f"1000 kg of husk, {n['sorteios']:,} draws", T, 16.5)
    ax.add_patch(Circle((30, 20), 10.5, fc='white', ec=AREA['rank'][1], lw=3, zorder=5))
    texto(ax, 30, 22, f"{n['varridas']}", AREA['rank'][1], 32)
    texto(ax, 30, 16.5, 'possible routes', T, 15)
    for x, a, b in ((68, f"{n['testadas']}", 'recorded in\nthe database'), (100, f"{n['desfechos']}", 'different sets\nof products'), (132, f"{n['futuras']} of {n['surgiram']}", 'future routes among\nthe first 200 ranked')):
        ax.add_patch(FancyBboxPatch((x - 14, 9), 28, 21, boxstyle='round,pad=0,rounding_size=2', fc='white', ec=AREA['rank'][1], lw=2, zorder=5))
        texto(ax, x, 24, a, AREA['rank'][1], 30)
        texto(ax, x, 15, b, T, 17)
    cano(ax, 'gas', (40.5, 20), (53.5, 20))

    def seta(p, q):
        ax.annotate('', q, p, arrowprops=dict(arrowstyle='-|>', lw=7, color='#444444', mutation_scale=34, shrinkA=0, shrinkB=0), zorder=10)
    seta((76.4, 111), (84, 111))
    seta((121, 89.8), (121, 84.2))
    seta((83.8, 65), (76, 65))
    seta((39, 45.8), (39, 40.2))
    seta((141, 40.2), (141, 45.8))
    texto(ax, 126, 43, 'new target', '#444444', 16.5)
    fig.savefig(saida)
    return fig
COR['cinza'] = '#8F6400'
NOME = dict(silica='Silica', polpa='Cellulose pulp', carvao='Biochar (desilicated after alkali)', cinza='Ash', lignina='Lignin (dissolved)')

def figura_ranking(saida, L, F, V):
    import ciclo as Y
    aplicar_estilo()
    plt.rcParams['hatch.linewidth'] = 1
    fig = plt.figure(figsize=(16, 16))
    g = fig.add_gridspec(2, 2, height_ratios=[0.66, 1], hspace=0.27, wspace=0.2, left=0.07, right=0.985, top=0.965, bottom=0.055)
    ax = fig.add_subplot(g[0, 0])
    for i, q in enumerate((5, 10, 20)):
        for dx, m, cor, l, h in ((-0.27, 'ia', '#1B7A55', 'AI model', None), (0, 'bigrama', '#7FB8D8', 'Sequence model (2 steps)', '..'), (0.27, 'frequencia', '#E69F00', 'Most common routes', '//')):
            a, lo, hi = Y.acerto(L, m, q)
            ax.bar(i + dx, a, 0.25, color=cor, ec=T, lw=1.4, zorder=3, hatch=h, label=l if i == 0 else None)
            ax.errorbar(i + dx, a, [[a - lo], [hi - a]], color=T, capsize=5, lw=2, zorder=4)
            ax.text(i + dx, hi + 1.5, f'{a:.0f}', ha='center', va='bottom', fontsize=17)
    ax.set_xticks(range(3), ['5', '10', '20'])
    ax.set(xlabel='Routes proposed', ylabel='Real route found (%)', ylim=(0, 112))
    ax.set_yticks(range(0, 101, 20))
    ax.set_title(f'Held-out articles (n = {len(L):,})', fontsize=18)
    ax.xaxis.grid(False)
    ax.legend(loc='upper left', fontsize=15.5)
    bx = fig.add_subplot(g[0, 1])
    N, S = (F['n'], F['surgiram'])
    x = np.arange(0, 1001)
    for m, cor, l, e in (('ia', '#1B7A55', 'AI model', '-'), ('markov', '#7FB8D8', 'Sequence model (1 step)', '-.'), ('popularidade', '#E69F00', 'Frequency of the steps', '--')):
        bx.plot(x, np.r_[0, F[m]][:1001] / S * 100, color=cor, lw=3.6, ls=e, label=l, zorder=4)
    bx.plot(x, x / N * 100, color='#555555', lw=2.4, ls=':', label='Random order', zorder=3)
    bx.set(xlabel=f'Sequences examined, out of {N:,} not in the database', ylabel='Future routes found (%)', xlim=(0, 1000), ylim=(0, 105))
    bx.set_title(f'Routes first recorded in 2024 to 2026 (n = {S})', fontsize=18)
    bx.legend(loc='lower right', fontsize=15.5, bbox_to_anchor=(1, 0.2), frameon=True, facecolor='white', edgecolor='none', framealpha=1)
    for q, a in enumerate((ax, bx)):
        a.tick_params(labelsize=18)
        a.xaxis.label.set_size(19)
        a.yaxis.label.set_size(19)
        a.annotate('ab'[q], (0, 1), xycoords='axes fraction', xytext=(-52, 4), textcoords='offset points', fontsize=26)
    ax = fig.add_subplot(g[1, :])
    W = V[V['produtos'] != '']
    G_ = []
    for p, q in W.groupby('produtos'):
        r = q.sort_values('artigos', ascending=False).iloc[0]
        G_.append(dict(p=p, n=int(q['artigos'].sum()), poss=len(q), test=int((q['artigos'] > 0).sum()), r=r))
    G_ = sorted(G_, key=lambda d: -d['r']['solidos_p50'])
    for i, d in enumerate(G_):
        x = 0
        for c in ('silica', 'polpa', 'carvao', 'cinza', 'lignina'):
            v = d['r'][c + '_p50']
            if v < 1:
                continue
            ax.barh(i, v, 0.56, left=x, color=COR[c], ec=T, lw=1.4, zorder=3, hatch='//' if c == 'lignina' else None, alpha=0.55 if c == 'lignina' else 0.95)
            ax.text(x + v / 2, i, f'{v:.0f}', ha='center', va='center', color='white', fontsize=18, zorder=5, bbox=dict(fc=COR[c], ec='none', pad=1.2))
            x += v
        ax.text(3, i - 0.43, ' → '.join((ROTULO[s] for s in d['r']['rota'].split(' > '))), fontsize=17, va='center', color='#333333')
        ax.text(845, i, f"{d['n']}", ha='center', va='center', fontsize=23, color='#B5541A')
        ax.text(950, i, f"{d['test']} of {d['poss']}", ha='center', va='center', fontsize=18)
    ax.axvline(780, color='#8A8A8A', lw=1.2)
    ax.text(845, -0.78, 'Articles', ha='center', fontsize=18)
    ax.text(950, -0.78, 'Routes tested', ha='center', fontsize=18)
    ax.set(xlim=(0, 1020), ylim=(len(G_) - 0.45, -1.0), xlabel='Mass (kg per 1000 kg of dry husk)')
    ax.set_xticks(range(0, 701, 100))
    ax.xaxis.set_label_coords(0.38, -0.065)
    ax.set_yticks([])
    ax.minorticks_off()
    ax.tick_params(labelsize=18, top=False)
    ax.xaxis.label.set_size(19)
    ax.yaxis.grid(False)
    ax.legend([Rectangle((0, 0), 1, 1, fc=COR[c], ec=T, hatch='//' if c == 'lignina' else None, alpha=0.55 if c == 'lignina' else 0.95) for c in NOME], list(NOME.values()), loc='upper center', bbox_to_anchor=(0.48, 1.085), ncol=5, fontsize=15.5, columnspacing=1.1, handlelength=1.5)
    ax.annotate('c', (0, 1), xycoords='axes fraction', xytext=(-52, 4), textcoords='offset points', fontsize=26)
    fig.savefig(saida)
    return (fig, G_)
ENT = dict(A='Ash in husk', L='Lignin in husk', C='Cellulose in husk', H='Hemicellulose in husk', fC='Alkaline removals', x='SiO$_2$ in ash', rl='Silica recovery (liquor)', rc='Silica recovery (ash)', rk='Silica recovery (char)', Y='Biochar yield')

def figura_sensibilidade(saida, I, F, J):
    aplicar_estilo()
    fig = plt.figure(figsize=(16, 15.6))
    g = fig.add_gridspec(2, 1, height_ratios=[1, 0.95], hspace=0.24, left=0.15, right=0.985, top=0.965, bottom=0.06)
    gg = g[0].subgridspec(1, 3, wspace=0.68)
    for j, (r, p, t, c) in enumerate((('cascata', 'polpa', 'Cellulose pulp, cascade', 'polpa'), ('cascata', 'silica', 'Silica, cascade', 'silica'), ('pirolise_alcali', 'carvao', 'Desilicated biochar', 'carvao'))):
        ax = fig.add_subplot(gg[j])
        q = I[(I.rota == r) & (I.produto == p) & I.entrada.isin(ENT)].copy()
        q['d'] = (q.alto - q.baixo).abs()
        q = q.sort_values('d', ascending=False).head(5).iloc[::-1]
        for i, (_, e) in enumerate(q.iterrows()):
            ax.barh(i, e.alto - e.baixo, 0.62, left=e.baixo, color=COR[c], ec=T, lw=1.4, zorder=3)
            ax.plot([e.baixo] * 2, [i - 0.31, i + 0.31], color='#E69F00', lw=5, zorder=4)
        ax.axvline(q.mediana.iloc[0], color=T, lw=2.2, ls='--', zorder=5)
        ax.set_yticks(range(len(q)), [ENT[e].replace(' (', '\n(').replace(' in husk', '\nin husk').replace('Alkaline r', 'Alkaline\nr') for e in q.entrada], fontsize=16)
        ax.yaxis.grid(False)
        ax.tick_params(axis='y', length=0)
        ax.set_title(t, fontsize=18)
        ax.set_xlabel('Median output (kg)', fontsize=18)
        ax.minorticks_off()
        ax.tick_params(axis='x', labelsize=17)
        ax.set_ylim(-0.6, len(q) - 0.4)
        m = ax.get_xlim()
        ax.set_xlim(max(0, m[0] - 12), m[1] + 12)
        ax.xaxis.set_major_locator(plt.MaxNLocator(4))
        ax.annotate('abc'[j], (0, 1), xycoords='axes fraction', xytext=(-12, 6), textcoords='offset points', fontsize=26, ha='right')
    ax = fig.add_subplot(g[1])
    ax.set_position([0.27, 0.055, 0.7, 0.415])
    M_ = len(J)
    ax.axvspan(-25, 25, color='#E6EEF7', zorder=0)
    for i, e in enumerate(J[::-1]):
        md = e['p50']
        a, b = ((e['p10'] / md - 1) * 100, (e['p90'] / md - 1) * 100)
        v = (e['medido'] / md - 1) * 100
        ax.plot([a, b], [i, i], color='#8AA3B8', lw=15, solid_capstyle='butt', zorder=2)
        ax.plot([0, 0], [i - 0.2, i + 0.2], color=T, lw=3, zorder=4)
        G_esf(ax, v, i, '#C00000' if e['proprio'] else '#1F5F99')
        ax.text(66, i, e['txt'], va='center', ha='left', fontsize=16.5)
    ax.axvline(0, color=T, lw=1.6, zorder=1)
    ax.set_yticks(range(M_), [e['nome'] for e in J[::-1]], fontsize=17)
    ax.tick_params(axis='y', length=0)
    ax.yaxis.grid(False)
    ax.set(xlim=(-60, 135), ylim=(-0.6, M_ - 0.1), xlabel='Difference from the predicted median (%)')
    ax.set_xticks(range(-50, 51, 25))
    ax.minorticks_off()
    ax.tick_params(axis='x', labelsize=17)
    ax.xaxis.label.set_size(18)
    ax.xaxis.set_label_coords(0.31, -0.07)
    ax.text(66, M_ - 0.42, 'Measured; predicted (P10 to P90)', fontsize=16.5, va='center')
    ax.legend([Line2D([], [], marker='o', ls='', ms=13, color='#1F5F99'), Line2D([], [], marker='o', ls='', ms=13, color='#C00000'), Line2D([], [], color='#8AA3B8', lw=13)], ['Jung et al. (2021)', 'Own soda pulping', 'Predicted range'], loc='lower right', fontsize=16, ncol=3, bbox_to_anchor=(1.0, 1.0), columnspacing=1.2, handlelength=1.2)
    ax.annotate('d', (0, 1), xycoords='axes fraction', xytext=(-30, 8), textcoords='offset points', fontsize=26, ha='right')
    fig.savefig(saida)
    return fig

def G_esf(ax, x, y, c):
    from estilo import esferas
    esferas(ax, [x], [y], c, 330, ordem=6)

def figura_mapa(saida, V):
    aplicar_estilo()
    fig, ax = plt.subplots(figsize=(16, 11))
    q = V[V.solidos_p50 > 1].copy()
    q['ch'] = q[[c for c in q if c.startswith('chance_')]].max(axis=1)
    r = np.random.default_rng(4)
    area = lambda p: 34 + 5200 * np.sqrt(p) ** 1.6 * 0.55
    conj = {'silica+polpa+lignina': ('Silica, pulp and lignin', '#3E7A2C', 'o'), 'silica+carvao': ('Silica and desilicated biochar', '#5B3A8C', 'D'), 'carvao': ('Biochar', '#3B3B3B', 's'), 'silica+carvao+lignina': ('Silica, biochar and lignin', '#B07CC6', '^'), 'cinza': ('Ash', '#C99A3C', 'v'), 'silica': ('Silica', '#1F5F99', 'P'), 'silica+lignina': ('Silica and lignin', '#8A4B12', 'X')}
    q['x'] = np.where(q.artigos > 0, q.artigos, 0.42) * np.exp(np.where(q.artigos > 0, r.normal(0, 0.045, len(q)), r.uniform(-0.34, 0.34, len(q))))
    q['y'] = q.solidos_p50 + r.uniform(-7, 7, len(q))
    ax.axvspan(0.25, 0.7, color='#F0F0F0', zorder=0)
    ax.add_patch(FancyBboxPatch((0.72, 380), 5.0, 195, boxstyle='square,pad=0', fc='#FFF6D6', ec='#B5541A', lw=2.2, ls='--', zorder=0.5))
    ax.text(5.5, 590, 'Few articles, high recovery', fontsize=18, color='#B5541A', ha='right', va='bottom')
    for p, (n, c, mk) in conj.items():
        z = q[q.produtos == p]
        ax.scatter(z.x, z.y, s=area(z.ch), c=c, marker=mk, ec='black', lw=1, alpha=0.82, zorder=4, label=n)
    ax.set_xscale('log')
    ax.set(xlim=(0.25, 190), ylim=(60, 620), xlabel='Articles that used the route', ylabel='Solids recovered (kg per 1000 kg of dry husk)')
    ax.set_xticks([0.42, 1, 2, 5, 10, 20, 50, 100], ['none', '1', '2', '5', '10', '20', '50', '100'])
    ax.minorticks_off()
    ax.tick_params(labelsize=18)
    ax.xaxis.label.set_size(20)
    ax.yaxis.label.set_size(20)

    def rot(k, tx, xy, ha='left'):
        e = q[q.rota == k].iloc[0]
        ax.annotate(tx, (e.x, e.y), xytext=xy, textcoords='data', fontsize=16.5, ha=ha, va='center', arrowprops=dict(arrowstyle='-', lw=1.6, color='#333333', shrinkB=6), zorder=9, bbox=dict(fc='white', ec='none', alpha=0.9, pad=1.5))
    rot('pyrolysis > alkali', 'Pyrolysis → Alkali', (8.5, 345))
    rot('alkali > acid > bleaching', 'Alkali → Acid → Bleaching', (8.5, 480))
    rot('pyrolysis', 'Pyrolysis', (34, 385))
    rot('alkali', 'Alkali', (150, 505), 'center')
    rot('acid > burning', 'Acid → Combustion', (58, 200))
    rot('burning > alkali > acid', 'Combustion → Alkali → Acid', (26, 82))
    rot('alkali > pyrolysis', 'Alkali → Pyrolysis', (14.5, 228))
    e = ax.legend([Line2D([], [], marker='o', ls='', ms=area(p) ** 0.5, mfc='white', mec='black') for p in (0.001, 0.01, 0.05, 0.15)], ['0.1%', '1%', '5%', '15%'], title='Probability given by the AI model', title_fontsize=16, loc='center right', bbox_to_anchor=(0.995, 0.435), ncol=4, fontsize=16, columnspacing=1.3, handletextpad=0.5, borderpad=0.6, frameon=True, facecolor='white', edgecolor='#8A8A8A', framealpha=1)
    ax.add_artist(e)
    h = [Line2D([], [], marker=mk, ls='', ms=13, mfc=c, mec='black') for _, c, mk in conj.values()]
    ax.legend(h, [n for n, _, _ in conj.values()], loc='upper center', bbox_to_anchor=(0.5, 1.13), ncol=4, fontsize=16, columnspacing=1.2, handletextpad=0.3)
    fig.savefig(saida)
    return (fig, q)
