# IA da casca de arroz

Banco de dados da literatura, modelo que propõe rotas de processo e biorrefinaria virtual da casca de arroz, com uma página de conversa que roda no navegador.

> Versão preliminar, ligada a um artigo ainda não publicado.

## Abrir a página

**https://matheusgoularte.github.io/IA-article-/casca-de-arroz/app/**

Para abrir no computador sem internet, entre na pasta `app`, rode `python -m http.server` e abra `http://localhost:8000`. A página não envia nem grava as perguntas fora do navegador de quem usa.

Exemplos: "como faço sílica sem queimar?", "quanto sai de 500 kg de casca?", "queimar ou extrair direto com álcali?", "quais rotas quase ninguém estudou?".

## O que ela sabe e o que não sabe

- Responde sobre produto, rota, condição, composição, massa e artigos, só de casca de arroz.
- As massas são estimativas feitas com rendimentos da literatura. Não substituem ensaio.
- Não sabe custo, energia, segurança nem qualidade do produto.

## Conteúdo

| Pasta | O que contém |
|---|---|
| `app` | Página: `index.html`, `app.js` (tela), `motor.js` (entende a pergunta e calcula), `modelo.json` (probabilidades do modelo treinado, condições e composição), `sorteios.json` (4.000 simulações), `artigos.json` (1.347 títulos com DOI e rota) |
| `banco` | Banco em Excel e em CSV: 1.347 artigos, 9.635 etapas, 1.757 composições e 5.911 registros de uso |
| `rotinas` | Rotinas em Python usadas no artigo: busca, leitura, filtros, modelo de rotas, balanço de massa e figuras |
| `testes` | Testes da página |

Os trechos copiados dos artigos foram retirados do banco. O DOI de cada linha leva ao texto original. As rotinas de leitura precisam dos textos dos artigos, que não são distribuídos aqui.

## Como mudar sem quebrar

Depois de qualquer alteração em `motor.js`, rode na pasta `testes`:

```bash
node rodar.js 20000 1 && node resumo.js   # perguntas geradas, com resposta conferida
node botoes.js 10000                      # botões de sugestão
python balanco_py.py                      # balanço da página contra o programa em Python
node ver.js < perguntas_1.txt             # perguntas escritas à mão, para ler a resposta
python pagina.py                          # página inteira no Chrome (precisa do playwright)
```

Cada pergunta que falhar com um usuário entra em `perguntas_*.txt` ou em `gerar.js`, para não falhar de novo.

Na prova de 2 de janeiro de 2027, com 1 milhão de perguntas geradas, não houve falha nas 804.248 escritas sem erro de digitação, e houve 1.147 falhas (0,59%) nas 195.752 com erro de digitação.

## Licença

A definir pelos autores. Até lá, todos os direitos reservados.
