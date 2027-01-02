import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import to_rgb
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch
from matplotlib.ticker import AutoMinorLocator
from matplotlib.transforms import offset_copy
COR_PRODUTO = {'char': '#3B3B3B', 'oil': '#B5651D'}
NOME_PRODUTO = {'char': 'Biochar', 'oil': 'Bio-oil'}
COR_REGRA = '#C00000'
COR_ENSAIO = '#E69F00'
COR_SETA = '#3B3B3B'
COR_GAS = '#6FA8DC'
FUNDO = {'azul': '#E6EEF7', 'laranja': '#FBEDE0', 'verde': '#E9F2E3', 'roxo': '#F1EAF6', 'rosa': '#F9E9E9', 'cinza': '#F0F0F0', 'amarelo': '#FFF6D6'}
METODOS = {'Media propria': ('In-house mean', '#D55E00', '--'), 'Equacao de Neves': ('Neves equation', '#CC79A7', '-.'), 'Regra termica': ('Thermal rule', '#009E73', '-'), 'CatBoost': ('CatBoost', '#56B4E9', '-'), 'CatBoost de efeitos mistos': ('Mixed-effects CatBoost', '#0072B2', ':'), 'HTS': ('HTS', '#8C6D1F', '--'), 'HTS + CatBoost': ('HTS + CatBoost', '#303030', '-')}

def aplicar_estilo():
    plt.rcParams.update({'font.family': ['Times New Roman', 'Liberation Serif'], 'font.weight': 'bold', 'font.size': 15, 'axes.labelweight': 'bold', 'axes.titleweight': 'bold', 'axes.labelsize': 16, 'axes.titlesize': 16, 'legend.fontsize': 15, 'xtick.labelsize': 14, 'ytick.labelsize': 14, 'xtick.direction': 'in', 'ytick.direction': 'in', 'xtick.top': True, 'ytick.right': True, 'xtick.major.size': 7, 'ytick.major.size': 7, 'xtick.minor.size': 4, 'ytick.minor.size': 4, 'xtick.major.width': 1.4, 'ytick.major.width': 1.4, 'axes.linewidth': 1.6, 'axes.grid': True, 'axes.axisbelow': True, 'grid.color': '#C8C8C8', 'grid.linewidth': 0.8, 'legend.frameon': False, 'savefig.dpi': 300, 'savefig.bbox': 'tight', 'savefig.pad_inches': 0.06})

def esferas(ax, x, y, cor, tamanho=130, camadas=7, ordem=5):
    base = np.array(to_rgb(cor))
    ax.scatter(x, y, s=tamanho, color=base * 0.55, zorder=ordem, lw=0)
    for i in range(1, camadas + 1):
        fracao = i / (camadas + 1)
        desvio = 0.072 * i / camadas * np.sqrt(tamanho)
        posicao = offset_copy(ax.transData, fig=ax.figure, x=-desvio, y=desvio, units='points')
        ax.scatter(x, y, s=tamanho * (1 - fracao) ** 2 * 0.92, color=base + (1 - base) * fracao ** 2, zorder=ordem + i * 0.01, lw=0, transform=posicao)

def letra_painel(ax, letra, recuo=(-6, 8)):
    ax.annotate(letra, (0, 1), xycoords='axes fraction', xytext=recuo, textcoords='offset points', ha='right', va='bottom', fontsize=19)

def divisoes_menores(ax, eixos='y'):
    for eixo in eixos:
        getattr(ax, f'{eixo}axis').set_minor_locator(AutoMinorLocator(2))

def eixo_esquema(fig, posicao, largura, altura):
    ax = fig.add_subplot(posicao)
    ax.set(xlim=(0, largura), ylim=(0, altura), aspect='equal')
    ax.axis('off')
    return ax

def quadro(ax, x, y, largura, altura, cor):
    ax.add_patch(FancyBboxPatch((x, y), largura, altura, boxstyle='round,pad=0,rounding_size=0.15', fc=FUNDO[cor], ec='black', lw=1.6, zorder=1))

def seta(ax, inicio, fim, cor=COR_SETA, espessura=4, ponta=28, ordem=8):
    ax.add_patch(FancyArrowPatch(inicio, fim, arrowstyle='-|>', mutation_scale=ponta, lw=espessura, color=cor, shrinkA=0, shrinkB=0, zorder=ordem))

def bolha(ax, x, y, raio, cor, borda, ordem=5):
    ax.add_patch(Circle((x, y), raio, fc=cor, ec=borda, lw=1, zorder=ordem))
