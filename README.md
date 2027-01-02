# Rendimentos da pirólise de biomassa com ensaio próprio e regra térmica

Base de dados corrigida, rotinas, resultados e aplicativo para estimar o rendimento de biochar e de bio-óleo em outra temperatura a partir de um a cinco ensaios próprios.

> Versão preliminar, ainda sem revisão por pares.

> Este repositório também guarda a [IA da casca de arroz](casca-de-arroz/), que é outro trabalho.

## Aplicativo

Baixe o arquivo `index.html` e abra no navegador. Ele funciona sem internet e não envia dados.

Informe a temperatura e o rendimento dos seus ensaios e a temperatura de interesse. O aplicativo mostra o rendimento previsto, a faixa que conteve 80% dos erros na validação e a curva entre 300 e 800 °C. Serve para triagem e não substitui o ensaio na condição final.

## Regra térmica

```
Y(T) = a + f(T)
z    = (T - 500) / 100
f(T) = b1·z + b2·z² + b3·[max(z, 0)]²
a    = média de [Y - f(T)] nos ensaios próprios
```

| Produto | b1 | b2 | b3 | Erro médio com 1 ensaio | Erro médio com 3 ensaios |
|---|---|---|---|---|---|
| Biochar | −2,826 | 3,617 | −3,320 | 4,44 | 3,67 |
| Bio-óleo | 0,076 | −2,948 | 2,446 | 4,66 | 3,87 |

Erros em pontos percentuais, medidos em estudos e amostras ausentes do ajuste. Com um ensaio, a regra não mostrou diferença clara para os modelos de aprendizado de máquina avaliados. A partir de dois ensaios no biochar e de três no bio-óleo, o melhor modelo foi superior em 0,3 a 0,5 ponto. O teste em uma segunda base, com 13 campanhas de bio-óleo, foi inconclusivo.

## Conteúdo

| Pasta | O que contém |
|---|---|
| `dados/originais` | Base original de Abaei, sem alteração |
| `dados/tratados` | `base_tratada.csv` (1.635 ensaios, 118 estudos), base sem correção e correspondência com a segunda base |
| `resultados` | Registro de correções, previsões, erros, comparações e coeficientes |
| `scripts` | Rotinas na ordem de execução |
| `figuras` | Figuras geradas pelas rotinas |
| `planilha` | Rastreabilidade em Excel, com fórmulas que refazem a tabela de erros |

Em `base_tratada.csv`, `linha` é a linha da planilha original, `T` está em °C, `char` e `oil` são os rendimentos em % em massa e `campanha` reúne os ensaios de uma amostra em um estudo. Cada alteração está em `resultados/registro_correcoes.csv`.

## Como refazer os cálculos

Três arquivos não são distribuídos aqui e devem ser obtidos com seus autores.

| Gravar como | Origem | SHA-256 |
|---|---|---|
| `dados/originais/conferencia_442_ensaios.xlsx` | [Endex-pyro/biomass-pyrolysis-yield-prediction](https://github.com/Endex-pyro/biomass-pyrolysis-yield-prediction), versão `1c74fcb`, `data/model_ready_dataset.xlsx` | `8af984391cd34b0fda1a5c7c8a03ece0bf937922326de586f3dfa661517723ab` |
| `dados/originais/Pyris-with-references.xlsx` | [priamus-lab/PYRIS](https://github.com/priamus-lab/PYRIS), versão `dd48453`, pasta `Data` | `da3fba5756520169102369194b5805b12a2a43891f6c7d09c1f85d09b39d998d` |
| `externos/hts.py` | [17609858895/pyrolysis-yield-anchor-calibration](https://github.com/17609858895/pyrolysis-yield-anchor-calibration), versão `fd49c4d`, `scripts/hts.py` | `7fd35061b8db8708500c641d3f2fc3348bbeb49f3ffa45a649b844c154170937` |

```bash
pip install -r requirements.txt
cd scripts
python 01_limpeza.py
for s in 1 2 3 4 5; do python 02_validacao.py $s; done
for s in 1 2 3; do python 02_validacao.py $s sem_correcao; done
python 03_analises.py
python 04_figuras.py
python 05_numeros.py
python 06_tabelas_suplementares.py
```

`resultados/conferencia_cruzada.csv` traz aqui só as diferenças entre as duas extrações. A rotina 01 grava a versão com os valores.

## Fontes e licença

- Base original: Abaei S., Zenodo, versão 2, [10.5281/zenodo.13645157](https://doi.org/10.5281/zenodo.13645157), licença [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). A base tratada é uma versão modificada dela, com as alterações registradas neste repositório.
- Licença das rotinas e do aplicativo: a definir pelos autores. Até lá, todos os direitos reservados.
