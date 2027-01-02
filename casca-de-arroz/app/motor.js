// Motor de respostas: entende a pergunta, consulta o modelo treinado e calcula o balanço de massa.
const ETAPA = ["ácido", "álcali", "combustão", "pirólise", "hidrotérmico", "branqueamento", "solvente", "enzimático", "ativação"];
const SAIDA = ["silica", "polpa", "carvao", "cinza", "lignina", "licor", "gas", "residuo", "solidos"];
const PRODUTO = {
  silica: "sílica", adsorvente: "adsorventes", acucar_biocomb: "açúcares e biocombustíveis", carvao: "biocarvão e carvões", catalisador: "catalisadores",
  composito: "compósitos", celulose: "celulose", zeolita: "zeólitas", nanocelulose: "nanocelulose", construcao_ceramica: "cimento e cerâmica", bateria: "baterias e silício", lignina: "lignina",
  solo_fertilizante: "solo e fertilizante", combustivel_solido: "combustível sólido", outro: "outros usos",
};
const RE_PRODUTO = [
  ["nanocelulose", /nano ?celul|nano ?fibr|nano ?crist|microfibril|celulose micro|\bmfc\b|\bcnf\b|\bcnc\b/], ["zeolita", /zeolit/], ["silica", /silicas?\b|de[s]{1,2}ilic|sio2|(dioxido|oxido) de silicio/], ["bateria", /bateria|\banodo|eletrodo|supercapac|silicio/],
  ["adsorvente", /adsor|(remover|retirar) (\w+ )?(metal|metais|corante)|trat\w* (de |a )?agua|corante|metileno|(remo|retir|limp|trat|filtr)\w* .*(chumbo|cromo|arsenio|cadmio|poluente|contaminante|efluente)|descontamin/], ["carvao", /biocarv|carvao|carvoes|\bcarbono|biochar/], ["catalisador", /catalis/],
  ["solo_fertilizante", /fertiliz|\badub|\bsolos?\b/], ["combustivel_solido", /pellet|peletes?|briquet|combustivel solido|combustiveis solidos/],
  ["acucar_biocomb", /acucar|etanol\b|biogas|furfural|biocombust|glicose|xilose/], ["lignina", /lignina|lignific/],
  ["celulose", /\bcelulos|polpa|\bpapel(?! d[oa]s? (?!casca))|\bpapeis/], ["construcao_ceramica", /\bciment|concret|ceramic|tijol|argamassa/], ["composito", /composito|\breforco|paine(l|is)|borracha|plastico/],
];
const RE_ETAPA = [
  [8, /\bativacao|\bativar\b/g], [3, /piroli[sz]\w*|carboniz\w*/g], [2, /queim\w*|combust(?!iv)\w*|calcin\w*|incinera\w*/g], [4, /hidroterm\w*|autoclav\w*|explosao a vapor/g],
  [5, /branque\w*|peroxido\w*|agua oxigenada|h2o2|clorito|hipoclorito/g], [6, /solvente\w*|organossolv\w*|organosolv\w*/g], [7, /enzim\w*|celulase\w*/g],
  [1, /alcal\w*|\bnaoh\b|\bkoh\b|\bsoda\b|hidroxido|lixivia\w* basic\w*|\bbase forte\b|\bextra\w+ direto\b/g], [0, /\bacid\w*|\bhcl\b|h2so4|hno3|sulfuric\w*|cloridric\w*|citric\w*|nitric\w*|vinagre/g],
];
const RE_REAGENTE = [["NaOH", /naoh|\bsoda\b|hidroxido de sodio/], ["KOH", /\bkoh\b|hidroxido de potassio/], ["NH4OH", /nh4oh|\bamonia\b|hidroxido de amoni/], ["Na2CO3", /na2co3|carbonato de sodio/], ["HCl", /\bhcl\b|cloridric/],
  ["H2SO4", /h2so4|sulfuric/], ["HNO3", /hno3|nitric/], ["citrico", /citric/], ["acetico", /acetic|vinagre/], ["oxalico", /oxalic/], ["H3PO4", /h3po4|fosforic/], ["H2O2", /h2o2|peroxido|agua oxigenada/]];
const NOME_REAG = { NH4OH: "NH₄OH", Na2CO3: "Na₂CO₃", H2SO4: "H₂SO₄", HNO3: "HNO₃", H3PO4: "H₃PO₄", H2O2: "H₂O₂", citrico: "ácido cítrico", acetico: "ácido acético", oxalico: "ácido oxálico", etanol: "etanol", enzima: "enzima", agua: "água", queima: "", nenhum: "", outro: "outros", NaClO2: "NaClO₂", liquido_ionico: "líquido iônico", DES: "solvente eutético" };
const reag = (r) => NOME_REAG[r] ?? r;
const norm = (s) => s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/₂/g, "2").replace(/₃/g, "3").replace(/₄/g, "4");
const nome = (r) => [...r].map((c) => ETAPA[+c]).join(" → ");
const num = (x, d = 0) => x.toLocaleString("pt-BR", { minimumFractionDigits: d, maximumFractionDigits: d });
const CALCULA = new Set(["0", "1", "2", "3", "5"]);

// O que é cada coisa, em uma ou duas frases.
const DEFINE = {
  0: "O tratamento ácido lava a casca com HCl, H₂SO₄ ou ácido cítrico. Ele tira metais como potássio e ferro, e por isso a sílica sai mais pura depois.",
  1: "O tratamento com álcali cozinha a casca com NaOH ou KOH. Ele dissolve a sílica e a lignina e deixa a celulose como polpa.",
  2: "A combustão queima a parte orgânica da casca. Sobra a cinza, que é quase toda sílica.",
  3: "A pirólise aquece a casca sem oxigênio. A parte orgânica vira biocarvão, líquido e gás, e a sílica fica presa no carvão.",
  4: "O tratamento hidrotérmico usa água quente sob pressão. Ele quebra principalmente a hemicelulose, ou forma um carvão úmido chamado hidrocarvão.",
  5: "O branqueamento usa peróxido ou compostos de cloro para tirar a lignina que sobrou na polpa e deixar a celulose mais branca.",
  6: "O processo com solvente usa etanol ou outro solvente orgânico para dissolver a lignina e separá-la da celulose.",
  7: "O tratamento enzimático usa enzimas para quebrar a celulose e a hemicelulose em açúcares.",
  8: "A ativação abre poros no carvão, com KOH, ácido fosfórico, vapor ou CO₂, e aumenta a área que retém poluentes.",
  silica: "Sílica é o SiO₂. Na casca de arroz ela é amorfa e forma quase toda a cinza. Serve para borracha, cimento, adsorventes e cerâmica, entre outros usos.",
  carvao: "Biocarvão é o sólido rico em carbono que sobra da pirólise. Serve para solo e para reter poluentes, e vira carvão ativado depois da ativação.",
  celulose: "Celulose é a fibra da parede da planta, cerca de um terço da casca. Serve para papel, embalagens e nanocelulose.",
  nanocelulose: "Nanocelulose é a celulose reduzida a fibras ou cristais com largura na escala de nanômetros. Serve de reforço em filmes, tintas e papel.",
  zeolita: "Zeólita é um aluminossilicato cheio de poros. A casca entra como fonte de sílica, e o material serve para adsorção, troca iônica e catálise.",
  adsorvente: "Adsorvente é um sólido que prende poluentes na superfície, como metais e corantes da água.",
  lignina: "Lignina é o polímero que cola as fibras da planta, perto de um quinto da casca. Pode virar resina, adesivo ou combustível.",
  catalisador: "Catalisador acelera uma reação sem ser consumido. Da casca, a sílica ou o carvão costumam servir de suporte.",
};
// Corretor de digitação: aproxima palavras desconhecidas do vocabulário do assunto.
const VOCAB = ("silica silicas silicio amorfa nanossilica biocarvao biochar carvao carvoes vegetal ativado celulose celulosica celulase hemicelulose nanocelulose nanofibras nanocristais microfibrilada zeolita zeolitas adsorvente adsorventes metais pesados bateria baterias anodo supercapacitor catalisador catalisadores etanol bioetanol biogas acucar acucares furfural xilose glicose lignina cimento concreto ceramica tijolo compositos composito painel fertilizante adubo condicionador pellet pellets briquete combustivel solido polpa papel dioxido " +
  "acido acida lavagem sulfurico cloridrico citrico nitrico acetico fosforico tratamento lixiviacao extracao alcali alcalino alcalina caustica hidroxido sodio potassio combustao queima queimar queimando calcinacao calcinar pirolise pirolisar carbonizacao carbonizar branqueamento branquear peroxido hidrogenio oxigenada hidrotermico enzimatico enzima solvente ativacao " +
  "quanto quantos quanta rende rendimento balanco massa compare comparar diferenca melhor concentracao temperatura graus tempo horas condicoes artigos artigo estudos estudou estudar papers referencia referencias literatura fontes composicao quimica teor porcentagem casca cascas cinza cinzas arroz rotas rota ninguem inedito lacuna lacunas pouco estudadas oportunidades pesquisa inovadora ideia testar falta aproveita aproveitar maximo residuo perda produto produtos maior menos " +
  "serve usos aplicacoes produzir produzo fazer processo obter extrair quilos quilo gramas grama tonelada toneladas energia impacto ambiental viavel pureza preco custa confiar funciona precisao acerta informacao chatgpt depois proximo proxima passo etapa etapas simula calcula evitando evitar precisar preciso precisa usando sem palha bagaco madeira eucalipto sabugo milho amendoim bambu capim").split(" ");
const REAIS = new Set(("quero queria saber posso podem podemos pode preciso precisa precisamos muito muita muitos coisa coisas pessoa pessoas metanol butanol bacteria bacterias falha falhas solda ferro cobre porque quando quais quase sobre entre ainda agora antes dessa desse disso nessa nesse nisso outra outro outros outras todos todas todo toda tenho temos fosse fossem forma formas grande pequeno parte partes lugar valor valores conta contas minha nossa nosso gosto ajuda ajudar mostra mostrar manda mandar explica explicar poema receita capital presidente brasil semana mundo cidade futebol jogo bolo chocolate forno plantar planta plantas cozinhar cozinha comida comer pedra preta pretas branco branca azul verde linha linhas folha folhas vidro cerveja salada sapato carro casa casas filme filmes musica escola aluno texto livro corpo campo tempos passar passa passado presente massas pasta festa resto gente agente cliente quente lento vento santo canto banco barco marco pouca pouco poucos moda roda vida saida saidas entrada calor color sabor celula celulas solucao solucoes solido solidos liquido liquidos gasoso consumo resumo mesmo mesma menor menores melhores maiores lavar lavado molhar tirar virar girar gerar geral feito feita feitos fiz fazendo faria faco facam usado usada usados usadas uso usar posto possivel provavel comum linguagem cientifico pratica pratico produzido produzida processos producao polimero polimeros agua aguas vapor gases cinco quatro oitava metade dobro triplo segundo minutos minuto hora dias ideias ideal ideais valeu obrigado obrigada favor teste testes testando algum alguma alguns algumas recente recentes novos novas nova quantas quantia qualidade quantidade " +
  "materia material materiais moagem moer moida secar secagem filtrar peneira solda gelo gelatina farinha racao animal animais vaca galinha cachorro tcc historia tese doutorado mestrado professor amigo amigos noite tarde manha domingo indica indicar envia enviar bom boa bons sexta pizza cafezinho politica eleicao").split(" "));
// Termos que no título dos artigos aparecem em inglês.
const TRAD = { vidro: "glass", tinta: "paint|pigment|ink", gaseificacao: "gasif|syngas", singas: "syngas", torrefacao: "torref", pirolenhoso: "pyroligneous|wood vinegar|vinegar", biooleo: "bio oil|pyrolysis oil|tar ", hidrolise: "hydroly", silicato: "silicate", bioplastico: "bioplastic|plastic", aviario: "poultry", pneu: "tire|tyre|rubber", borracha: "rubber", hidrogenio: "hydrogen", sabao: "soap", racao: "feed", ultrassom: "ultraso", micro: "microwave", microondas: "microwave", litio: "lithium|li ion", corante: "dye|methylene", cromo: "chrom", chumbo: "lead", arsenio: "arsenic", cadmio: "cadmium", fenol: "phenol", membrana: "membrane", sensor: "sensor", aerogel: "aerogel", filme: "film", filmes: "film", embalagem: "packag", isolante: "insulat", grafeno: "graphene", espuma: "foam", geopolimero: "geopolymer", asfalto: "asphalt", petroleo: "oil|petroleum", agua: "water", esgoto: "wastewater", remedio: "drug|pharma", cosmetico: "cosmetic", solar: "solar", plastico: "plastic", oleo: "oil", biodiesel: "biodiesel", metano: "methane", resina: "resin", adesivo: "adhesive", cola: "adhesive|glue", antibacteriano: "antibacterial", planta: "plant|growth", magnesio: "magnesium", aluminio: "alumin", aco: "steel", cobre: "copper|cu ii" };
// Palavras reais do português parecidas com as do vocabulário, que não devem ser "corrigidas".
"aberta absorvente absorventes aceda aceita acerca acertam acertar acertas acerte acerto acidos acima acuda acusar acusares acustica adido afazer agido agucar alerta alucinacao ambientais ambientar ambientes amendoins amido amora analisador anoto antigo antigos aperta aplicados aplicamos aplicares apreco aproveitado aproveitador aproveitam aproveitara aproveitaram aproveitarem aproveitares aproveitaria aproveitas aproveitava aproveite aproveitei aproveitem aproveites aproveito aproveitou aproxima aproximam aproximar aproximas aproximo aproximou aquilo artico atendimento atestar atirado ativada ativando atroz autoclave avida avido bacteria bacterias balanca balance balancos balancou bamba batera baterista bateristas bioplastico botas branqueador cacas cadeira caida caido calca calcanhar calcas calcinhas calculada calculado calculam calcular calculas calculava calcule calculo calha calor canalizador canalizadores carbonizado carrao cartao cartoes casaca casacas casas casco cascos caspa casta castas cativado celulares celulas certa cesta cetico choras cinta cintas ciumento ciumentos combustiveis comento comestivel compadre compadres compara comparada comparado comparam compararam comparares comparas comparava compareca comparei comparem compares comparo comparsas competicao compleicao comportar composicoes compositor compositora compositores compostas composto compostos comprar compraram comprarei comprarem comprares compre concentrada concentradas concentrado concentrando concentraram concentrava concerto concertos concreta concretas concretos condicionada condicionado condicionados condicionar condimento confia confiam confiara confiaram confiarao confiarei confiarem confiares confiaria confias confinar confira confirmar confiscar congelada congeladas contes conviccoes costa cotas criquete culta curta curto cuspa custam custar custas custe custo decomposicao deferencia deformacao depos deslignificacao dessilicacao diferencas diferencia diferencial diferenciar diferente drama dramas dureza editar eletrolise encima energias energica enigmatico enzimas escudos estados estar estimadas estuda estudada estudam estudamos estudaram estudarem estudares estudas estudavam estudavas estudes estudios estudioso estudo estupidas estupidos evita evitado evitam evitara evitas explicacoes extradicao extrai extrairam extrairem extraiu falha falsa faltam faltar faltas falte falto farta fascinacao fazei fazem fazes fermentacao fertilizantes ferve fiavel filho fizer flanquear fonte foras fortes fostes frotas funcionado funcionais funcional funcionam funcionar funcionara funcionava funcione funcionem funciono funcionou fundicoes gaseificacao glucose gotas graca gracas gramam gramar gramo grana graos grata gratas grava gravas graxa grous gruas harmonizar herda hidrolisar hidrolise honras hordas ideias impacte impactos implicacoes imposicao indiferenca inedita inflamacao informada informadas informado informando informara informaram informava inovador inovadoras inovadores interdito isoladora jazer justa ladeira lasca lascas lavarem lazer letais levitar louco madeiras madeixa major malha malta maneira manos manterias massas materia materiais materias maxima maximos medos meios melhora melhore melhoro menor mentais menus merda meros metanol metas metias metileno milha milhao missa moinho molho montes moras mossa motas motivacao nasca nitrogenio notas obtem obtera odeia oportunidade originada oxigenacao oxigenado palhas palma papal papeis paralisar pareco passa passe passos passou pasto pecados pedra pende perca percentagem perco perdao perdas perde perdi perdia perdoa perna persa perua pesadas pesadelos pesado pesqueira pesquisado pesquisar pesquisas pesquisava pesquise pesquisei pesquises pesquisou pilha pimento pirolenhoso podio polca polia polido pompa pontes poras porco posso pouca poucos poupa poupo pouso prece preciosas precipitacao precipitar precisa precisado precisais precisam precisamos precisando precisara precisaram precisarao precisaras precisarei precisarem precisares precisaria precisas precisava preciso precos preferencia preferencial preferencias prego prende preso prestados preto previsao preza prezo processa processado processam processar processe processei processem processos processou procissao producoes produtivo produtivos produtor produtora produtoras produtores produz produza produzi produzia produziam produzida produzido produzira produziram produzirem produziria produziu professor progresso proximal proximas proximos pulha quando quantas quantia quanticos quarta quarto quartos quebrando queimado queimador queimados queimam queimara queimaram queimarao queimarei queimarem queimares queimaria queimas queime queimo queira queixa queixar quimicas quimico quinta quinto quintos ralha rasca rascas ratas referenciado regimento renda rendem render rendeu rendimentos rendo rente reproduzir residuos restar reverencia revisando rodas rolas rosas roxas salta sedimento sentimento serie serva servem serves servi servo simulam simular socio soldo solida solidao solidos solventes suando sulfureto talha tampo tapas tasca temperaturas templo tempos tende tentar testa testam testamento testas tijolos toleradas torrefacao tostar trama tramas tratamentos ultrassom usado vacinacao valha vencimento vende".split(" ").forEach((w) => REAIS.add(w));
const DICA = new Map(VOCAB.map((w) => [w, 1]));
function distancia(a, b, max) {
  if (Math.abs(a.length - b.length) > max) return 9;
  let p2 = [], p = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i++) {
    const l = [i]; let m = i;
    for (let j = 1; j <= b.length; j++) { let v = Math.min(p[j] + 1, l[j - 1] + 1, p[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1)); if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) v = Math.min(v, p2[j - 2] + 1); l[j] = v; if (v < m) m = v; }
    if (m > max) return 9; p2 = p; p = l;
  }
  return p[b.length];
}
const conhecida = (w) => DICA.has(w) || REAIS.has(w) || RE_PRODUTO.some(([, x]) => x.test(w)) || RE_ETAPA.some(([, x]) => w.search(x) >= 0) || (w.endsWith("s") && (DICA.has(w.slice(0, -1)) || REAIS.has(w.slice(0, -1))));
const memo = new Map();
function corrige(w) {
  if (w.length < 5 || /\d/.test(w)) return w; if (memo.has(w)) return memo.get(w);
  let r = w; if (!conhecida(w)) { const max = w.length >= 9 ? 2 : 1; let melhor = max + 1; for (const v of VOCAB) { if (v.length < 5) continue; const d = distancia(w, v, max); if (d < melhor) { melhor = d; r = v; } } }
  if (memo.size > 5000) memo.clear(); memo.set(w, r); return r;
}
const NUMERO = { um: 1, uma: 1, dois: 2, duas: 2, tres: 3, quatro: 4, cinco: 5, seis: 6, sete: 7, oito: 8, nove: 9, dez: 10, vinte: 20, trinta: 30, cinquenta: 50, cem: 100, duzentos: 200, trezentos: 300, quinhentos: 500, mil: 1000, meia: 0.5, meio: 0.5 };
const UNIDADE = "kg|kgs|quilos?|quilogramas?|kilos?|g|gr|gramas?|t|ton|toneladas?";
function prepara(s) {
  let q = norm(s).replace(/[“”"'`´*_]/g, "").replace(/-+>|=+>|➡️?|⟶/g, " → ").replace(/\s+/g, " ").trim();
  q = q.replace(/\boq\b/g, "o que").replace(/\bq\b/g, "que").replace(/\bqto\b/g, "quanto").replace(/\bqtos\b/g, "quantos").replace(/\bqta\b/g, "quanta").replace(/\b(vc|ce|tu)\b/g, "voce").replace(/\bvcs\b/g, "voces").replace(/\bpra\b/g, "para").replace(/\bpro\b/g, "para o").replace(/\bpq\b/g, "por que").replace(/\bc\/ ?/g, "com ").replace(/\bs\/ ?/g, "sem ").replace(/\btemp\b/g, "temperatura").replace(/\bn\b(?= (?:quero|posso|tenho|vou))/g, "nao");
  q = q.replace(/\bbio[- ]?oleo\b/g, "biooleo").replace(/\bgas de sintese\b/g, "singas").replace(/\bmicro[- ]?ondas\b/g, "microondas");
  q = q.replace(/\bqu[a-z]{2,5} saber\b/, "queria saber").replace(/[a-z]{5,}/g, corrige).replace(/(\d)\.(?=\d{3}(?!\d))/g, "$1").replace(/(\d),(\d)/g, "$1.$2");
  q = q.replace(/(\d+(?:\.\d+)?) mil\b/g, (_, a) => +a * 1000).replace(new RegExp(`\\b(${Object.keys(NUMERO).join("|")})(?: mil)? (?=(?:${UNIDADE})\\b)`, "g"), (t, a) => (/ mil /.test(t) ? NUMERO[a] * 1000 : NUMERO[a]) + " ");
  q = q.replace(/\b(\d{1,3})e(\d)\b/g, (_, a, b) => +a * 10 ** +b).replace(new RegExp(`(\\d+(?:\\.\\d+)?) ?(${UNIDADE}) e mei[oa]\\b`, "g"), (_, a, u) => `${+a + 0.5} ${u}`).replace(new RegExp(`(\\d+) e mei[oa] (?=(?:${UNIDADE})\\b)`, "g"), (_, a) => `${+a + 0.5} `);
  q = q.replace(new RegExp(`(\\d+) ((?:sac[oa]s?|bags?|big bags?|fardos?|caixas?|lotes?)\\b(?: de casca(?: de arroz)?)?,?) (?:de|com) (\\d+(?:\\.\\d+)?) ?(${UNIDADE})\\b`, "g"), (_, a, b, c, u) => `${a * c} ${u}`);
  const ini = /^(?:oi+e?|ola|opa|e ai|eai|fala ai|fala|buenas|bom dia|boa tarde|boa noite|tudo bem|tudo bom|beleza|blz|dale|dalhe|cara|tche|mano|bah|viu|entao|por favor|me (?:diz|fala) uma coisa|uma duvida|(?:eu )?(?:queria|gostaria de|quero) saber|me (?:diz|fala|explica)(?= (?:como|quanto|qual|o que))|ei|hey|hello|ia)\b[\s,.:;!?]*/;
  let c = false; while (ini.test(q)) { if (/^(oi|ola|opa|e ai|eai|fala|buenas|bom|boa|tudo|beleza|blz|dal|ei|hey|hello)/.test(q)) c = true; q = q.replace(ini, ""); }
  return { q: q.replace(/^o (?=quant|qual|como|me )/, ""), cumprimento: c };
}
const LIGA = /→|->|\+|,|>|segui|depois|\bmais\b|\bapos\b|\/|\be (?:ai|entao)\b/, SEPARA = /\b(ou|que|vs|versus|contra|x)\b/;
function achaEtapas(q) {
  const a = [];
  for (const [e, re] of RE_ETAPA) for (const m of q.matchAll(re)) if (!a.some((x) => m.index < x.fim && m.index + m[0].length > x.i)) a.push({ e, i: m.index, fim: m.index + m[0].length });
  return a.sort((x, y) => x.i - y.i);
}
const junta = (a) => a.map((x) => x.e).filter((e, k, l) => e !== l[k - 1]).join("");
function etapasEm(q) {
  const a = achaEtapas(q);
  for (let k = 1; k < a.length; k++) {
    const meio = q.slice(a[k - 1].fim, a[k].i);
    if (/^ ?(\w+ )?(depois d[aeo]s?|apos)\b/.test(meio) && !/[,+→]/.test(meio)) { const t = a[k - 1]; a[k - 1] = a[k]; a[k] = t; }
  }
  if (a.length > 1 && /\bantes d\w+ (\w+ )?$/.test(q.slice(0, a[0].i)) && !/\bantes d/.test(q.slice(a[0].fim, a[1].i))) { const t = a[0]; a[0] = a[1]; a[1] = t; }
  return junta(a);
}
function rotasComparadas(q) {
  const a = achaEtapas(q), g = []; let at = [];
  a.forEach((x, k) => { if (k) { const meio = q.slice(a[k - 1].fim, x.i); if (SEPARA.test(meio) || (!LIGA.test(meio) && /\b(e|com)\b/.test(meio) && !/\be em\b/.test(meio))) { g.push(junta(at)); at = []; } } at.push(x); });
  if (at.length) g.push(junta(at));
  return g;
}
function separaNegadas(q) {
  const fora = new Set();
  const limpo = q.replace(/\b(?:sem|evit\w*|nao (?:quero|posso|pode|vou|tenho|uso|usar|ter|precis\w*|da para|gosto de)|nem)\s+((?:(?!sem |nao |nem )\S+\s*){1,6})/g, (t, alvo) => {
    const m = alvo.match(/^(.*?)((?:[,;]|\b(?:mas|quero|para|com|usando|so|somente|e depois|quanto|como|qual|tem como|da)\b).*)?$/s), e = etapasEm(m[1]); if (!e) return t; [...e].forEach((c) => fora.add(c)); return " " + (m[2] || "") + " ";
  });
  return { limpo: limpo.replace(/\s+/g, " ").trim(), fora };
}

function criarMotor({ modelo, sorteios, artigos }) {
  const { ia, bal, cond, comp } = modelo;
  const conta = {}, contaF = {};
  for (const a of artigos) if (a[5]) { conta[a[5]] = (conta[a[5]] || 0) + 1; const k = a[3] + "|" + a[5]; contaF[k] = (contaF[k] || 0) + 1; }
  const chance = (f, r) => { let p = 1; for (let k = 0; k <= r.length; k++) { const v = ia[f]?.[r.slice(0, k)]; if (!v) return 0; p *= k < r.length ? v[+r[k]] : v[9]; } return p; };

  function propor(f, { fora = new Set(), max = 5, comeca = "", inclui = "" } = {}) {
    const t = [];
    const anda = (r, p) => { const v = ia[f][r]; if (!v) return; if (r && r.length >= comeca.length) t.push([r, p * v[9]]); if (r.length >= max) return;
      for (let c = 0; c < 9; c++) { const s = r + c; if (fora.has("" + c) || r.endsWith("" + c) || p * v[c] < 2e-4 || (s.length <= comeca.length && !comeca.startsWith(s))) continue; anda(s, p * v[c]); } };
    anda("", 1);
    return t.filter(([r]) => r !== comeca || !comeca).filter(([r]) => [...inclui].every((c) => r.includes(c))).sort((a, b) => b[1] - a[1]);
  }

  function calcular(rota, fixo) {
    const S = sorteios, N = S.C.length, out = SAIDA.map(() => []), livres = ["C", "H", "L", "A", "O"].filter((k) => fixo[k] == null), soma = Object.values(fixo).reduce((a, b) => a + b, 0) * 10;
    for (let i = 0; i < N; i++) {
      const v = {}; for (const k in S) v[k] = S[k][i];
      let t = 0; for (const k of livres) t += v[k];
      for (const k of livres) v[k] = t > 0 ? (v[k] * (1000 - soma)) / t : (1000 - soma) / livres.length;
      for (const k in fixo) v[k] = fixo[k] * 10;
      if (v.Y * 1000 <= v.A) v.Y = (v.A + 1) / 1000;
      const P = { silica: 0, polpa: 0, carvao: 0, cinza: 0, lignina: 0, licor: 0, gas: 0, residuo: 0 };
      let est = "casca", org = v.C + v.H + v.L + v.O, min = v.A, prec = false;
      for (const s of rota) {
        if (s === "0" && est === "polpa") prec = true;
        if (s === "2" && est === "polpa" && prec) continue;
        if (s === "1") {
          if (est === "casca") { const g = v.A * v.x * Math.min(v.rl, v.fA); P.silica += g; P.lignina += v.L * v.fL; P.licor += v.C * v.fC + v.H * v.fH + v.O * v.fO + v.A * v.fA - g; org = v.C * (1 - v.fC) + v.H * (1 - v.fH) + v.L * (1 - v.fL) + v.O * (1 - v.fO); min = v.A * (1 - v.fA); est = "polpa"; }
          else if (est === "cinza" || (est === "carvao" && !P.silica)) { const c = est === "cinza", g = min * v.x * (c ? v.rc : v.rk), d = min * v.x * (c ? v.dc : v.dk); P.silica += g; P.licor += d - g; min -= d; est = c ? "residuo" : "carvao"; }
        } else if (s === "2") { if (est !== "residuo" && est !== "cinza") { P.gas += org; org = 0; est = est !== "polpa" && !P.silica ? "cinza" : "residuo"; } }
        else if (s === "3") { if (est === "casca" || est === "polpa") { const f = (v.Y * 1000 - v.A) / (1000 - v.A); P.gas += org * (1 - f); org *= f; est = "carvao"; } }
        else if (s === "5" && est === "polpa") { P.licor += (org + min) * (1 - v.b); org *= v.b; min *= v.b; }
      }
      P[est === "casca" ? "residuo" : est] += org + min;
      P.solidos = P.silica + P.polpa + P.carvao + P.cinza;
      SAIDA.forEach((k, j) => out[j].push(P[k]));
    }
    const p = (a, f) => a[Math.min(a.length - 1, Math.floor(f * a.length))];
    return out.map((a) => { a.sort((x, y) => x - y); return [p(a, 0.1), p(a, 0.5), p(a, 0.9)]; });
  }
  const calculavel = (r) => r.length > 0 && r.length <= 4 && [...r].every((c) => CALCULA.has(c));
  const balanco = (r, fixo) => (!calculavel(r) ? null : fixo && Object.keys(fixo).length ? calcular(r, fixo) : bal[r] || null);
  const condicoes = (op, rg, f) => cond.filter((c) => c[0] === op && (!rg || c[1] === rg) && c[2] === (f || "")).sort((a, b) => b[3] - a[3]);
  function principal(op, f) { const c = (f && condicoes(op, null, f)[0]) || condicoes(op).filter((x) => !["nenhum", "outro", "agua"].includes(x[1]) || op === 4)[0] || condicoes(op)[0]; return c || null; }

  function buscar({ f, r, rg, termos = [] }) {
    return artigos.filter((a) => (!f || a[3] === f) && (!r || a[5] === r) && (!rg || a[6].split(", ").includes(rg)) && termos.every((t) => { const x = " " + norm(a[0] + " " + a[4]).replace(/[^a-z0-9]+/g, " "); return x.includes(" " + t) || (TRAD[t] && TRAD[t].split("|").some((y) => x.includes(" " + y))); })).sort((a, b) => /husk|hull|casca|cascar|sekam|balle/.test(norm(b[0])) - /husk|hull|casca|cascar|sekam|balle/.test(norm(a[0])) || b[1] - a[1]);
  }

  const ctx = { f: null, r: null, modo: null, fixo: {}, kg: 1000 };
  const T = (s) => ({ t: "p", s: s[0].toUpperCase() + s.slice(1) }), sug = (...i) => ({ t: "sug", i });
  const artigosBloco = (l, n = 4) => ({ t: "arts", total: l.length, l: l.slice(0, n), todos: l });

  function rotas(f, o) {
    const l = propor(f, o).slice(o.pula || 0), top = l.slice(0, 5); ctx.lista = top.map((x) => x[0]); ctx.f = f; ctx.modo = "rotas"; ctx.o = o; ctx.r = top[0]?.[0] || null;
    const filtro = [o.fora.size ? "sem " + [...o.fora].map((c) => ETAPA[+c]).join(", ").replace(/, ([^,]*)$/, " nem $1") : "", o.max < 5 ? `com até ${o.max} etapa${o.max > 1 ? "s" : ""}` : "", o.comeca ? `começando por ${nome(o.comeca)}` : "", o.inclui ? `usando ${[...o.inclui].map((c) => ETAPA[+c]).join(" e ")}` : ""].filter(Boolean).join(", ");
    if (!top.length) return [T(`Não encontrei rota para ${PRODUTO[f]} ${filtro}. A literatura que eu li quase não faz isso.`), sug(`Rotas para ${PRODUTO[f]}`)];
    const r = top[0][0];
    return [T(o.pula ? `As cinco rotas seguintes para ${PRODUTO[f]}${filtro ? ", " + filtro : ""} começam por ${nome(r)}:` : `Para ${PRODUTO[f]}${filtro ? ", " + filtro : ""}, a rota que eu sugiro primeiro é ${nome(r)}. ${top.length > 1 ? "Estas são as mais prováveis:" : "Foi a única que achei:"}`),
      { t: "rotas", i: top.map(([r, p]) => ({ r, p, n: conta[r] || 0, nf: contaF[f + "|" + r] || 0, b: balanco(r) })) },
      { t: "passos", r, i: [...r].map((c) => ({ op: +c, c: principal(+c, f) })) },
      artigosBloco(buscar(o.rg ? { f, rg: o.rg } : { f, r }), 3),
      sug(calculavel(r) ? `Quanto rende ${nome(r)}?` : `Artigos sobre ${PRODUTO[f]}`, o.fora.has("2") ? `Rotas pouco estudadas para ${PRODUTO[f]}` : "E sem queimar?", "Outras rotas", o.max > 2 ? "E com até 2 etapas?" : `Rotas para ${PRODUTO[f]}`)];
  }
  function balancoResposta(r, kg, fixo) {
    ctx.r = r; ctx.modo = "bal"; ctx.kg = kg; ctx.fixo = fixo; const b = balanco(r, fixo), n = conta[r] || 0, k = kg / 1000;
    if (!b) return [T(`A rota ${nome(r)} eu conheço da literatura, mas não consigo calcular a massa. O balanço só cobre até quatro etapas de ácido, álcali, combustão, pirólise e branqueamento.`), ...(n ? [artigosBloco(buscar({ r }))] : []), sug("Quanto rende álcali → ácido?")];
    const g = b.map((x) => x.map((y) => y * k)), un = kg < 1 ? "g" : "kg", m = kg < 1 ? 1000 : 1, d = kg * m < 10 ? 2 : kg * m < 100 ? 1 : 0;
    const prod = [["silica", "sílica"], ["polpa", "polpa celulósica"], ["carvao", /3.*1/.test(r) ? "biocarvão sem sílica" : "biocarvão"], ["cinza", "cinza rica em sílica"]].filter(([c]) => b[SAIDA.indexOf(c)][1] >= 1).map(([c, t]) => { const v = g[SAIDA.indexOf(c)]; return `${num(v[1] * m, d)} ${un} de ${t}`; });
    const cf = Object.keys(fixo).length ? ` e a composição que você deu` : "";
    return [T(prod.length ? `Com ${num(kg * m)} ${un} de casca seca${cf}, ${nome(r)} dá cerca de ${prod.join(" e ")}.` : `Com ${num(kg * m)} ${un} de casca seca${cf}, ${nome(r)} só purifica a casca e não separa produto.`),
      { t: "bal", r, g: g.map((x) => x.map((y) => y * m)), un, total: kg * m, d },
      T(n ? `${n} artigo${n > 1 ? "s" : ""} do banco us${n > 1 ? "am" : "a"} exatamente essa sequência.` : "Nenhum artigo do banco usa exatamente essa sequência, então é uma hipótese a testar."), ...(n ? [artigosBloco(buscar({ r }), 3)] : []),
      sug("E se a casca tiver 20% de cinza?", r === "21" ? "Compare combustão → álcali com álcali → ácido" : `Compare ${nome(r)} com combustão → álcali`, "E com 500 kg?")];
  }
  function comparar(l, kg, fixo, alvo, k) {
    const i = l.map((r) => ({ r, n: conta[r] || 0, b: balanco(r, fixo)?.map((x) => x.map((y) => (y * kg) / 1000)) }));
    if (i.some((x) => !x.b)) return [T("Para comparar eu preciso de rotas que eu consiga calcular: até quatro etapas entre ácido, álcali, combustão, pirólise e branqueamento."), sug("Queimar ou extrair direto com álcali?")];
    ctx.modo = "comp"; ctx.l = l;
    const u = kg < 1 ? { un: "g", m: 1000 } : { un: "kg", m: 1 }; u.d = kg * u.m < 10 ? 2 : kg * u.m < 100 ? 1 : 0; const s = i.map((x) => x.b[0][1] + x.b[3][1]), t = i.map((x) => x.b[8][1]), a = s.indexOf(Math.max(...s)), b = t.indexOf(Math.max(...t));
    const inter = i.slice(1).every((x) => x.b[0][0] < i[0].b[0][2] && i[0].b[0][0] < x.b[0][2]) && i.every((x) => x.b[0][1] >= 1);
    const cf = Object.keys(fixo).length ? "Com a composição que você deu, " : "", c = alvo ? i.map((x) => x.b[k][1]) : null, w = alvo ? c.indexOf(Math.max(...c)) : 0;
    if (alvo) return [T(`A rota que mais dá ${alvo === "carvao" ? "biocarvão" : alvo === "lignina" ? "lignina (dissolvida no licor)" : k === 1 ? "polpa celulósica" : PRODUTO[alvo]} entre as mais prováveis é ${nome(l[w])}, com ${num(c[w] * u.m, u.d)} ${u.un} para ${num(kg * u.m)} ${u.un} de casca.`), { t: "comp", i: i.map((x) => ({ ...x, b: x.b.map((y) => y.map((z) => z * u.m)) })), un: u.un, d: u.d, kg: kg * u.m }, sug(`Quanto rende ${nome(l[w])}?`, `Como faço ${PRODUTO[alvo]}?`)];
    return [T(`${cf}${nome(l[b])} aproveita mais massa, com ${num(t[b] * u.m, u.d)} ${u.un} de sólidos${a === b ? " e também mais sílica" : `, e ${nome(l[a])} dá mais sílica${i[a].b[3][1] >= 1 ? " (ainda dentro da cinza)" : ""}, com ${num(s[a] * u.m, u.d)} ${u.un}`}.`), { t: "comp", i: i.map((x) => ({ ...x, b: x.b.map((y) => y.map((z) => z * u.m)) })), un: u.un, d: u.d, kg: kg * u.m },
      ...(inter ? [T("As faixas de sílica das rotas se sobrepõem bastante, então essa diferença pode mudar de uma casca para outra.")] : []), sug(...l.slice(0, 2).map((r) => `Quanto rende ${nome(r)}?`), "Qual rota aproveita mais a casca?")];
  }

  function responder(pergunta) {
    const { q: q0 } = prepara(String(pergunta).slice(0, 600)), { limpo: q, fora } = separaNegadas(q0);
    const f = RE_PRODUTO.find(([, re]) => re.test(q))?.[0] || null, r0 = etapasEm(q), origem = /\bcinzas?\b/.test(q) && !/%|teor|composic|quant\w* (de )?cinza|sem cinza|tiver|casca (com|tem)|sobra|vira|gera|\d/.test(q) ? "2" : /\b(do|no|ao|o) (bio)?carvao\b/.test(q) && /extra|trat|tirar|silica/.test(q) ? "3" : "", rg = RE_REAGENTE.find(([, re]) => re.test(q))?.[0] || null, tem = (re) => re.test(q), r = origem && /^[01]/.test(r0) && !r0.includes(origem) && !/\bou\b/.test(q) ? origem + r0 : r0, IDX = { silica: 0, celulose: 1, nanocelulose: 1, carvao: 2, lignina: 4 };
    const mm = q.match(new RegExp(`(-?\\d+(?:\\.\\d+)?)\\s*(${UNIDADE})\\b(?!\\s*(?:\\/|por litro|por l\\b))`)), kg = mm ? (/^(kg|q|kilo)/.test(mm[2]) ? +mm[1] : mm[2][0] === "g" ? mm[1] / 1000 : mm[1] * 1000) : tem(/\btonelada/) ? 1000 : null;
    const fixo = {}; for (const [k, re] of [["C", "celulose"], ["H", "hemicelulose"], ["L", "lignina"], ["A", "(?:cinzas?|silica)"]]) { const m = q.match(new RegExp(`(-?\\d+(?:\\.\\d+)?)\\s*(?:%|por cento)\\s*(?:de|d[ao]s?)?\\s*\\b${re}\\b`)) || q.match(new RegExp(`\\b${re}\\b\\s*(?:de|em|=|:|com|for|forem?|e)*\\s*(-?\\d+(?:\\.\\d+)?)\\s*(?:%|por cento)`)); if (m) fixo[k] = +m[1]; }
    const temFixo = Object.keys(fixo).length > 0, mx = q.match(/(\d+|uma|um|duas|dois|tres|quatro)\s+(?:so )?(?:etapas?|passos?)/), max = mx ? Math.max(1, Math.min(5, NUMERO[mx[1]] || +mx[1])) : tem(/rota|caminho|jeito|processo/) && tem(/mais (curt|simples|rapid|facil)/) ? 2 : 5;
    const quant = tem(/quant[oa]|rende|rendimento|\bkg\b|massa|balanc|o que (sai|gera|da|acontece)|calcula|simula/), artBusca = tem(/\bartigos?\b|referenc|\bpapers?\b|\bdoi\b|literatura|bibliograf|\bfontes? (sobre|de)|estudos?\b.*(sobre|de|com)|publicac|pesquisas? sobre|quem ja (public|estud|pesquis)/) && !(tem(/temperatura|concentrac|\btempo\b/) && tem(/faixa|^qual|^quant/));
    if (tem(/\bso (com |de )?agua\b|sem (usar )?(nenhum )?(reagente|quimic|produto quimico)/)) [0, 1, 5, 6].forEach((c) => fora.add("" + c));
    if (!q0) return [T("Oi! Eu respondo sobre o que dá para fazer com casca de arroz. Me diga o produto que você quer, ou a rota que quer calcular."), sug("Como faço sílica da casca?", "Queimar ou extrair direto com álcali?", "Quais rotas quase ninguém estudou?")];
    if (/^(muito )?(obrigad|valeu|show|top|legal|massa$|massa demais|perfeito|otimo|boa$)/.test(q0) && q0.length < 30 && !f && !r) return [T("Por nada! Se quiser, pergunte outra."), sug("Quais rotas quase ninguém estudou?")];
    if (kg !== null && !(kg >= 0.001 && kg <= 1e7)) return [T("Use uma massa entre 1 g e 10 mil toneladas.")];
    if (temFixo && (Object.values(fixo).reduce((a, b) => a + b, 0) >= 95 || Object.values(fixo).some((x) => x <= 0) || fixo.A > 35)) return [T("Essa composição não fecha. A soma do que você informar precisa ficar abaixo de 95%, e a cinza abaixo de 35%.")];

    if (tem(/quem (te|fez|criou)|quem (e|sao) (voce|o autor|os autores)|voce e (o|a|um|uma)\b|como (voce|isso) (funciona|foi|sabe)|o que (voce|isso) (faz|sabe|e\b|consegue|pode)|o que eu posso (te )?perguntar|chatgpt|gemini|de onde (vem|veio|sai|voce|voces|tir)|confia|voce acerta|sua precisao|voce erra|seus dados/) && !r && !f) return [T("Eu sou um modelo treinado só com casca de arroz. Li 1.347 artigos abertos, aprendi a ordem das etapas em 1.289 deles e calculo a massa com rendimentos medidos em laboratório."),
      T("Nos testes, a leitura acertou 94% dos valores conferidos. Com vinte propostas, encontro a rota real de um artigo que nunca vi em 68% dos casos. Não sou um ChatGPT: entendo perguntas sobre produto, rota, condição, composição, massa e artigos, e aviso quando não sei."), sug("Como faço sílica da casca?", "O que você não sabe?")];
    if (tem(/o que voce nao|limitac/)) return [T("Não sei custo, energia, água, impacto ambiental, segurança nem qualidade do produto. Só conheço artigos abertos, então uma rota rara aqui pode ser mais comum no mundo. As massas são estimativas e precisam de ensaio."), sug("Como você funciona?")];
    if (tem(/perigo|\bsegur(o|a|anca)\b|\bepis?\b|cuidados?\b|\briscos?\b|explod|toxic|venen/)) return [T("Segurança eu não sei avaliar. NaOH, KOH e ácidos concentrados queimam a pele e os olhos, e pó de sílica e fumaça de queima fazem mal ao pulmão. Siga a ficha de segurança de cada reagente e trabalhe com quem responde pelo laboratório."), ...(f ? [sug(`Como faço ${PRODUTO[f]}?`)] : [])];
    if (tem(/\bpalha|bagaco|madeira|eucalipto|\bpinus\b|\bsoja\b|\bmilho\b|sabugo|\btrigo\b|\bcoco\b|\bcafe\b|amendoim|bambu|capim|\bnoz(es)?\b|algodao|serragem|\bcana\b|\baveia\b|cevada|sisal|\bcascas? de (?!arroz|\d|carvao)[a-z]{4,}/)) return [T("Por enquanto eu só conheço casca de arroz. Não vou chutar para outro material, porque a composição e a sílica mudam tudo."), sug("Qual a composição da casca?")];
    if (!artBusca && !(f === "silica" && tem(/pureza|\bpura\b/) && tem(/como|quero|fazer|faz\b|faco|rota|melhor|obter/)) && tem(/\bcust[ao]|\bpreco|quanto vale\b|\bvale o quilo|\blucr|dinheiro|viabil|\bviave|energia|\blimpa|ecologic|\bverde|\bco2\b|credito de carbono|pegada|ambient|sustentav|agua gasta|consumo de|\bpureza|\bpuro\b|area superficial|compensa|\bcor\b|\bbranc[ao]s?\b|\btamanho|particula|resistencia|dureza|\bbarat|\bcar[oa]s?\b(?!,)|mercado|^(?!.*(como|caminho|rota|quero)).*vender/)) return [T("Isso eu ainda não sei responder. Meu cálculo é de massa: quanto da casca vira cada produto. Custo, energia, impacto e qualidade não entraram no modelo."), ...(f ? [artigosBloco(buscar({ f }))] : []), sug(f ? `Como faço ${PRODUTO[f]}?` : "Qual rota aproveita mais a casca?")];

    const curta = q.length < 45, graus = q.match(/(\d{2,4})\s*(?:°|º|graus|celsius|c\b)/) || (r && q.match(/\ba (\d{3,4})\b(?!\s*(?:kg|g|t|quil))/)), nota = (a) => (graus || tem(/\d+(\.\d+)?\s*(%|m\b|h\b|horas?|min|minutos)/)) && !temFixo ? [a[0], T("Esse número não muda com a temperatura, o tempo nem a concentração: uso os rendimentos típicos da literatura."), ...a.slice(1)] : a;
    if (f === "carvao" && tem(/(bio)?carvao d[ae] (polpa|celulose)/)) return rotas("carvao", { fora, max, comeca: "1", inclui: "3" });
    const sp = q.match(/\bsem (?:a )?(silica|lignina)\b/);
    if (sp && f && !artBusca && !r) { const g = RE_PRODUTO.find(([k, x]) => k !== sp[1] && x.test(q.replace(sp[0], "")))?.[0]; if (g) { const a = rotas(g, { fora, max, comeca: "", inclui: sp[1] === "lignina" && g !== "carvao" ? "5" : "1" }); return [T(sp[1] === "silica" ? "Quem tira a sílica é o álcali, então procurei rotas com essa etapa." : "Quem tira o resto da lignina é o branqueamento, então procurei rotas com essa etapa."), ...a]; } }
    const todosP = origem || sp ? [] : ["silica", "celulose", "carvao", "lignina"].filter((k) => RE_PRODUTO.find((x) => x[0] === k)[1].test(q) && (f !== "nanocelulose" || k !== "celulose"));
    if (!artBusca && !f && tem(/margem de erro|incerteza|por que .*(faixa|varia)|\bfaixa\b|percentil/) && !tem(/temperatura|concentrac|tempo/)) return [T("A faixa vai do percentil 10 ao 90 de 4.000 simulações. Em cada uma eu sorteio a composição da casca e os rendimentos dentro do que os artigos mediram. Ela é larga porque as cascas e as condições de laboratório variam muito."), sug("O que você não sabe?")];
    if (!artBusca && !f && !r && tem(/\bchance|probabilidade|(significa|o que (e|sao)).*(%|porcentagem)/)) return [T("A porcentagem ao lado da rota é a chance que o modelo dá de um artigo sobre aquele produto usar exatamente aquela sequência. Não é chance de dar certo no laboratório nem nota de qualidade."), sug("Como você funciona?")];
    if (tem(/o que (e|significa) (um |o )?balanco de massa/)) return [T("É a conta de para onde vai cada quilo da casca: sílica, polpa, carvão, cinza, licor, gás e resíduo. A soma sempre dá o que entrou."), sug("Quanto rende álcali → ácido?")];
    if (!artBusca && !f && tem(/\bpdf\b|baixar|planilha|download/)) return [T("Por aqui não dá para baixar o banco nem os PDFs. Cada artigo tem o link do DOI, que abre na página da revista."), sug("Artigos sobre sílica")];
    if (tem(/diferenca|o que muda/) && tem(/casca/) && tem(/cinza/) && !r && !f) return [T("A casca é o resíduo cru, com celulose, hemicelulose, lignina e cerca de 16% de cinza. A cinza é o que sobra depois de queimar a casca, e é quase toda sílica."), sug("Qual a composição da casca?", "Como extrair sílica da cinza?")];
    { const g = rotasComparadas(q), d = [...new Set(r0)];
      if (d.length === 2 && tem(/antes ou depois|vem primeiro|qual primeiro|primeiro .*\bou\b/)) return comparar([d.join(""), d[1] + d[0]], kg || 1000, {});
      const pula = q.match(/\b(?:pular|tirar|dispensar|preciso mesmo|preciso|precisa)\b (?:a |o |d[oa] |mesmo )*(?:etapa |tratamento |passo )?(?:d[eoa] )?(.*)$/);
      if (pula && !kg && !tem(/quant/)) { const i = pula[1].search(/\b(na|da) rota\b/), x = etapasEm(i >= 0 ? pula[1].slice(0, i) : pula[1]), R = i >= 0 ? etapasEm(pula[1].slice(i)) : ctx.r; if (x.length === 1 && R?.includes(x) && R.length > 1) { const m = junta([...R].filter((c) => c !== x).map((e) => ({ e }))); if (m && balanco(R) && balanco(m)) return [T(`Com e sem a etapa de ${ETAPA[+x]}, a massa fica assim. A etapa também pode mudar a pureza, que eu não calculo.`), ...comparar([R, m], 1000, {}).slice(1)]; } } }
    if (r.length === 1 && !f && tem(/vale a pena|compensa/) && !tem(/\bou\b|\bque\b/)) return [T(DEFINE[r]), T("Se vale a pena depende de custo e de qualidade, que eu não calculo."), sug(`O que vem depois de ${nome(r)}?`, `Artigos com ${nome(r)}`)];
    if (!f && !r && !rg && curta) {
      if (/^(sim|nao|ok|okay|hm+|certo|entendi|ta|ta bom|beleza|ah|uhum|isso)\W*$/.test(q0)) return [T("Certo. Se quiser, pergunte por um produto, uma rota ou uma condição."), sug("Como faço sílica da casca?", "Quais rotas quase ninguém estudou?")];
      if (tem(/\bburr[oa]|merda|\blixo\b|idiota|pessim|nao presta|inutil|vai te|horrivel/)) return [T("Desculpa, não te ajudei nessa. Me diga o produto ou a etapa que você quer e eu tento de novo."), sug("Como faço sílica da casca?", "O que você sabe fazer?")];
      const so = q.match(/^\D{0,18}(\d+(?:\.\d+)?) ?(%|por cento)?\W*$/); if (so && !kg && !mx && !tem(/pouc|artig/)) { const k = Object.keys(ctx.fixo); if (k.length === 1 && +so[1] > 0 && +so[1] <= (k[0] === "A" ? 35 : 90) && ctx.r) return balancoResposta(ctx.r, ctx.kg || 1000, { [k[0]]: +so[1] }); if (so[2] || tem(/tiver|for/)) return [T(`${so[1].replace(".", ",")}% de quê? Posso recalcular com outro teor de cinza, celulose, hemicelulose ou lignina.`), sug(`E se a casca tiver ${Math.min(35, Math.max(5, Math.round(+so[1])))}% de cinza?`)]; }
      if (tem(/^(mais|outr|tem (mais|outr)|quais outr|e (outr|mais)|me (da|mostra) (mais|outr)|proximas?$)/) && !tem(/artigo|massa|produto/) && ctx.modo === "rotas") return rotas(ctx.f, { ...ctx.o, pula: (ctx.o.pula || 0) + 5 });
      const pos = q.match(/\b(primeir|segund|terceir|quart|quint)[ao]\b/); if (pos && ctx.lista) { const x = ctx.lista[["primeir", "segund", "terceir", "quart", "quint"].indexOf(pos[1])]; if (x) return balancoResposta(x, 1000, {}); }
      if (tem(/recomenda|melhor de todas|qual .*escolh/) && ctx.lista) return [T("Pelo que os artigos mais fazem, eu começaria pela primeira da lista. Mas custo, pureza e o que você tem no laboratório não entram nessa escolha."), ...balancoResposta(ctx.lista[0], 1000, {})];
      if (tem(/recomenda|melhor de todas/)) return [T("Depende do que você quer. Me diga o produto, ou peça a rota que aproveita mais massa."), sug("Como faço sílica da casca?", "Qual rota aproveita mais a casca?")];
      if (tem(/compar/) && ctx.lista) { const l = ctx.lista.filter((x) => balanco(x)).slice(0, 3); if (l.length > 1) return comparar(l, 1000, {}); }
      if (ctx.r && quant && !kg && !temFixo && !fora.size && !/^por que/.test(q) && tem(/rende|rendimento|quanto (sai|da\b|produz)|massa|balanc/) && !tem(/casca|maior|melhor|mais/)) return balancoResposta(ctx.r, ctx.kg || 1000, {});
      if (tem(/explica|nao entendi|detalh|como assim|passo a passo|como funciona/) && ctx.r) return [T(`A rota ${nome(ctx.r)}, etapa por etapa:`), ...[...new Set(ctx.r)].map((c) => T(DEFINE[c])), sug(`Quanto rende ${nome(ctx.r)}?`)];
      if (tem(/explica|nao entendi|como assim|\bajuda\b|nao sei o que/)) return [T("Sem problema. Me diga o que você quer fazer com a casca (sílica, biocarvão, celulose...) e eu mostro a rota, as condições e quanto sai."), sug("O que dá para fazer com casca de arroz?", "Como faço sílica da casca?")];
      if (tem(/(ta|esta|e) (certo|verdade|errado|correto)|tem certeza|serio/)) return [T("São números da literatura, não de ensaio. Nos testes, a leitura dos artigos acertou 94% dos valores conferidos, e as massas têm uma faixa larga porque cada casca é diferente. Abra os artigos citados para conferir."), ...(ctx.r ? [artigosBloco(buscar({ r: ctx.r }))] : []), sug("Como você funciona?", "O que você não sabe?")];
      if (tem(/invert|ao contrario|ordem inversa/) && ctx.r?.length > 1) return balancoResposta([...ctx.r].reverse().join(""), 1000, {});
      if (tem(/^(e )?(depois|ai)\b|proxim\w* (etapa|passo)/) && ctx.r) return responder("o que vem depois de " + nome(ctx.r));
      if (fora.size && ctx.modo === "bal") { const x = junta([...ctx.r].filter((c) => !fora.has(c)).map((e) => ({ e }))); if (x && x !== ctx.r) return balancoResposta(x, ctx.kg, ctx.fixo); }
    }
    if (graus && !quant && (r || tem(/forno|mufla|aquec|estufa/))) {
      const op = r ? +r[0] : 2, c = (rg && condicoes(op, rg)[0]?.[5] && condicoes(op, rg)[0]) || principal(op, f); ctx.r = r || "2";
      if (c?.[5]) { const g = +graus[1], [a, m, z] = c[5]; return [T(`${num(g)} °C fica ${g < a ? "abaixo" : g > z ? "acima" : "dentro"} da faixa mais usada na etapa de ${ETAPA[op]}, que vai de ${num(a)} a ${num(z)} °C, com ${num(m)} °C no meio.${op === 2 && g > 700 ? " Na queima, acima de uns 700 °C a sílica amorfa costuma começar a cristalizar." : ""}`), { t: "cond", op, l: [c] }, sug(`Quanto rende ${ETAPA[op]}?`)]; }
    }
    if (tem(/cristaliz|cristobalita|\bamorf\w* ou/) ) return [T("A sílica da casca é amorfa. Queimando acima de uns 700 °C por muito tempo ela costuma começar a virar cristalina, e o potássio da casca acelera isso. Lavar com ácido antes e queimar perto de 600 °C ajuda a manter amorfa."), { t: "cond", op: 2, l: condicoes(2).slice(0, 1) }, sug("Quanto rende ácido → combustão?", "Artigos sobre sílica")];
    if (!artBusca && !r && !rg && tem(/\b(lavar|moer|moagem|moida|triturar|peneir|secar|secagem|umidade|granulometr|agitacao|rotacao|ph)\b/)) return [T("O preparo da casca (lavar, secar, moer, peneirar), o pH e a agitação não entraram no meu modelo. Nos artigos eles costumam estar na metodologia, então vale abrir alguns do produto que você quer."), ...(f || ctx.f ? [artigosBloco(buscar({ f: f || ctx.f }))] : [sug("Artigos sobre sílica", "Artigos sobre celulose")])];
    if (tem(/\b(pais|paises|brasil|brasileir\w*|china|india|autor|autores|universidade|revista|impacto|citad\w*|quem mais|quem publica|quem estuda)\b/) && !r && !tem(/president|capital|futebol|jogo/)) return [T("Eu não guardo autor, país nem revista dos artigos, só título, ano, DOI, produto e rota. O DOI de cada um leva à página com esses dados."), ...(f ? [artigosBloco(buscar({ f }))] : []), sug(f ? `Artigos sobre ${PRODUTO[f]}` : "Artigos sobre sílica")];
    if (!f && !rg && !r && !temFixo && !artBusca && tem(/potassio|calcio|\bferro|metal|metais|minera|nitrogenio|carbono|poder calorifico|densidade/)) return [T("Desse eu não tenho o teor. Da casca eu só guardo celulose, hemicelulose, lignina, cinza e extrativos."), { t: "compos", c: comp }, sug("Qual a composição da casca?")];
    if (tem(/diferenca|o que muda/) && !r && (todosP.length > 1 || (f === "carvao" && tem(/ativad/)))) return [...(f === "carvao" && todosP.length < 2 ? [T(DEFINE.carvao), T(DEFINE[8])] : todosP.map((k) => T(DEFINE[k]))), sug(...(todosP.length > 1 ? todosP : ["carvao"]).slice(0, 3).map((k) => `Como faço ${PRODUTO[k]}?`))];
    if (kg && f in IDX && tem(/quant\w* (?:(?:kg|quilos?|toneladas?|gramas?) )?(?:de )?casca|casca .*(preciso|precisa|necessari)|preciso de quant/) && tem(/precis|necessari|para (fazer|obter|ter|produzir|tirar|\d)|fazer/)) {
      const k = IDX[f], x = (r && calculavel(r) ? [r] : Object.keys(bal).filter((y) => (conta[y] || 0) >= 5)).sort((a, b) => bal[b]?.[k][1] - bal[a]?.[k][1] || a.length - b.length)[0], b = balanco(x)?.[k];
      if (b && b[0] > 0) { const un = kg < 1 ? "g" : "kg", m = kg < 1 ? 1000 : 1, c = (y) => num((kg * 1000 * m) / y, (kg * 1000 * m) / b[1] < 20 ? 1 : 0); ctx.r = x; ctx.modo = "bal"; return [T(`Para ${num(kg * m, Number.isInteger(kg * m) ? 0 : 1)} ${un} de ${k === 1 ? "polpa celulósica" : f === "carvao" ? "biocarvão" : PRODUTO[f]}, você precisa de cerca de ${c(b[1])} ${un} de casca seca por ${nome(x)}. Dependendo da casca, pode ir de ${c(b[2])} a ${c(b[0])} ${un}.`), artigosBloco(buscar({ r: x }), 3), sug(`Quanto rende ${nome(x)}?`, `Como faço ${PRODUTO[f]}?`)]; }
    }
    if (f === "silica" && tem(/pureza|\bpura\b/) && !artBusca && tem(/como|quero|fazer|faz\b|faco|rota|melhor|obter/) && !fora.has("0")) { const a = rotas(f, { fora, max, comeca: "", inclui: "0" }); return [T("Pureza eu não calculo, mas a lavagem ácida é a etapa que tira os metais, então procurei rotas com ela."), ...a]; }
    if (todosP.length > 1 && !r && !artBusca && !kg && !temFixo && !tem(/quant|teor|composic|porcentagem/)) {
      const ks = todosP.map((k) => IDX[k]), l = Object.keys(bal).filter((x) => ks.every((k) => bal[x][k][1] >= 1) && ![...x].some((c) => fora.has(c)) && x.length <= max).map((x) => ({ r: x, n: conta[x] || 0, b: bal[x] })).sort((a, b) => (b.n >= 5) - (a.n >= 5) || b.n - a.n).slice(0, 5), ns = todosP.map((k) => PRODUTO[k] === "biocarvão e carvões" ? "biocarvão" : PRODUTO[k]), txt = ns.slice(0, -1).join(", ") + " e " + ns[ns.length - 1];
      if (!l.length) return [T(`Não achei uma rota que eu saiba calcular e que separe ${txt} da mesma casca.`), sug(...todosP.slice(0, 2).map((k) => `Como faço ${PRODUTO[k]}?`))]; ctx.r = l[0].r; ctx.modo = "massa";
      return [T(`Para tirar ${txt} da mesma casca, comece por ${nome(l[0].r)}${todosP.includes("lignina") ? ". A lignina sai dissolvida no licor e ainda precisa ser precipitada" : ""}:`), { t: "rotas", i: l }, sug(...l.slice(0, 2).map((x) => `Quanto rende ${nome(x.r)}?`))];
    }

    const alvoDef = f || (r.length === 1 ? r : null);
    if (alvoDef && DEFINE[alvoDef] && !quant && !temFixo && tem(/^(o que|oque) (e|sao|significa)\b(?! (melhor|mais|pior))|para que serve|definicao|defina|significado/)) { if (f) ctx.f = f; else ctx.r = r; return [T(DEFINE[alvoDef]), sug(f ? `Como faço ${PRODUTO[f]}?` : `Quanto rende ${nome(r)}?`, f ? `Artigos sobre ${PRODUTO[f]}` : `O que vem depois de ${nome(r)}?`)]; }
    if (/^(por que|porque|porq|quem(?! mais| publica| estuda)|quando|onde|em que ano)\b/.test(q) && !artBusca) { const l = f || r || rg ? buscar({ f, rg }).filter((a) => !r || a[5].includes(r)) : []; return [T(l.length ? "Não entendi a ponto de explicar isso com segurança, porque eu só sei rotas, condições e massas. Estes artigos tratam do assunto:" : "Essa eu não entendi. Eu respondo sobre produtos, rotas, condições, massas e artigos de casca de arroz."), ...(l.length ? [artigosBloco(l)] : []), sug("Como faço sílica da casca?", "O que você sabe fazer?")]; }

    if (r && tem(/alguem ja|ja (fizeram|fez|foi feit|foi testad|testaram|testou|estudaram|existe)|\be (inedit|nov[oa]\b)|existe (algum|estudo|quem)|ninguem fez/)) {
      const n = conta[r] || 0; ctx.r = r; ctx.modo = "bal";
      return [T(n ? `Já. ${n} artigo${n > 1 ? "s" : ""} do banco us${n > 1 ? "am" : "a"} exatamente ${nome(r)}${n <= 5 ? ", então ainda é pouco estudada" : ""}.` : `No banco não achei nenhum artigo com exatamente ${nome(r)}. Isso não prova que seja inédita, vale buscar nas bases fechadas.`), ...(n ? [artigosBloco(buscar({ r }))] : []), sug(calculavel(r) ? `Quanto rende ${nome(r)}?` : "Quais rotas quase ninguém estudou?")];
    }
    if (tem(/mais (estudad|comu[mn]|usad|frequente|popular|conhecid)/) && tem(/rota|caminho|processo/) && !r) {
      const o = (x) => (f ? contaF[f + "|" + x] || 0 : conta[x]), l = Object.keys(conta).filter((x) => o(x)).sort((a, b) => o(b) - o(a)).slice(0, 5); ctx.r = l[0]; ctx.lista = l; ctx.modo = "massa"; if (f) ctx.f = f;
      return [T(`A rota com mais artigos${f ? " para " + PRODUTO[f] : ""} é ${nome(l[0])}, com ${o(l[0])}. As mais usadas são:`), { t: "rotas", i: l.map((x) => ({ r: x, n: conta[x], nf: f ? o(x) : 0, b: balanco(x) })) }, sug(calculavel(l[0]) ? `Quanto rende ${nome(l[0])}?` : "Como faço sílica da casca?")];
    }
    if (tem(/(qual|que|quais) (\w+ )?(acidos?|alcalis?|bases?|reagentes?)\b/) && tem(/usad|usar|uso|usam|comum|melhor|indicad/) && !rg && !tem(/\bou\b|(melhor|pior|mais|menos)( \w+)? que\b/)) {
      const ops = tem(/acido/) ? [0] : tem(/alcali|\bbase/) ? [1] : [1, 0], l = ops.flatMap((o) => condicoes(o, null, f).length ? condicoes(o, null, f) : condicoes(o)).filter((c) => !["nenhum", "outro", "agua"].includes(c[1])).sort((a, b) => b[3] - a[3]).slice(0, 5); ctx.modo = "cond"; ctx.op = l[0][0]; ctx.rg = l[0][1];
      return [T(`O mais usado${f ? " para " + PRODUTO[f] : ""} é ${reag(l[0][1])}, em ${l[0][3]} artigos. Os principais, com as condições típicas:`), { t: "cond", op: l[0][0], l }, sug(`Artigos com ${reag(l[0][1])}`)];
    }
    if (tem(/pouco estudad|quase ninguem|\bninguem|inedit|lacuna|oportunidad|\bnunca\b|novidade|promissor|inovad|rotas? nov|nov[oa]s? rota|falta estudar|^ideias?\b|ideias? (de|para) (artigo|pesquisa|projeto|tema|rota|tcc|tese)|(me da|tem) (uma|alguma) ideia/)) {
      const fs = f ? [f] : ["silica", "celulose", "carvao"], l = Object.keys(bal).filter((x) => (conta[x] || 0) <= 5 && bal[x][8][1] >= 1 && ![...x].some((c) => fora.has(c))).map((x) => ({ r: x, p: Math.max(...fs.map((y) => chance(y, x))), n: conta[x] || 0, b: bal[x] })).filter((x) => x.p > 0).sort((a, b) => b.p - a.p).slice(0, 5);
      if (!l.length) return [T("Com essas restrições não sobrou nenhuma rota pouco estudada que eu saiba calcular."), sug("Quais rotas quase ninguém estudou?")]; ctx.modo = "op"; ctx.r = l[0].r;
      return [T(`Estas rotas têm no máximo cinco artigos no banco, mas combinam etapas que fazem sentido${f ? " para " + PRODUTO[f] : ""}. A primeira é ${nome(l[0].r)}.`), { t: "rotas", i: l }, T("Pouco estudada aqui quer dizer rara nos artigos abertos que eu li. Vale uma busca nas bases fechadas antes de chamar de inédita."), sug(...l.slice(0, 2).map((x) => `Quanto rende ${nome(x.r)}?`))];
    }
    if (artBusca) {
      const ano = q.match(/\b(19[5-9]\d|20[0-3]\d)\b/)?.[1], desde = tem(/desde|a partir|depois de \d/), termos = q.replace(/[^a-z0-9 ]/g, " ").split(" ").filter((w) => TRAD[w] || (w.length > 4 && !/^\d+$/.test(w) && !DICA.has(w) && !REAIS.has(w) && !RE_PRODUTO.some(([, x]) => x.test(w)) && !etapasEm(w) && !/[aei]ndo$|artig|public|estud|pesquis|bibliog|existe|sobre/.test(w))).slice(0, 3), rr = r.length > 1 ? r : null;
      const ent = q.match(/\b((?:19|20)\d\d) (?:e|a|ate) ((?:19|20)\d\d)\b/), antigo = tem(/antig/);
      const ps = ["silica", "celulose", "carvao", "lignina"].filter((k) => RE_PRODUTO.find((x) => x[0] === k)[1].test(q)); if (tem(/quantos/) && ps.length > 1 && !r) return [T(`São ${ps.map((k) => `${buscar({ f: k }).length} de ${PRODUTO[k]}`).join(" e ")}, pelo uso principal de cada artigo.`), sug(...ps.slice(0, 2).map((k) => `Artigos sobre ${PRODUTO[k]}`))];
      const busca = (ts) => buscar({ f, r: rr, rg, termos: ts }).filter((a) => (rr || !r || rg || a[5].includes(r)) && (!ano || (ent ? a[1] >= +ent[1] && a[1] <= +ent[2] : desde ? a[1] >= +ano : a[1] === +ano))).sort((x, y) => (antigo ? x[1] - y[1] : 0)); ctx.modo = "arts"; if (f) ctx.f = f;
      if (!f && !r && !rg && !termos.length && !ano && antigo) return [T("Os artigos mais antigos do banco:"), artigosBloco(buscar({}).filter((a) => a[1]).sort((x, y) => x[1] - y[1]), 6)];
      if (!f && !r && !rg && !termos.length && !ano && tem(/\bnov[oa]s?\b|recent|ultim/)) return [T("Os artigos mais novos do banco:"), artigosBloco(buscar({}), 6), sug("Artigos sobre zeólitas")];
      if (!f && !r && !rg && !termos.length && !ano && !tem(/quantos|\btodos|banco/) && (ctx.r || ctx.f)) { const x = ctx.modo === "rotas" ? { f: ctx.f, r: ctx.r } : ctx.r ? { r: ctx.r } : { f: ctx.f }, l = buscar(x); if (l.length) return [T(`Achei ${num(l.length)} artigo${l.length > 1 ? "s" : ""} com ${x.r ? nome(x.r) : PRODUTO[x.f]}${x.r && x.f ? " para " + PRODUTO[x.f] : ""}:`), artigosBloco(l, 6)]; }
      if (!f && !r && !rg && !termos.length && !ano) return [T(`O banco tem ${num(artigos.length)} artigos. Sobre qual assunto? Posso buscar por produto, etapa, reagente, ano ou palavra do título.`), sug("Artigos sobre zeólitas", "Artigos sobre pirólise → álcali")];
      let l = busca(termos), aviso = ""; if (!l.length && termos.length && (f || r || rg || ano)) { l = busca([]); aviso = ` (nenhum com "${termos.join(" ")}" no título)`; if (!termos.some((t) => TRAD[t])) aviso = ""; else aviso = ` (nenhum com "${termos.filter((t) => TRAD[t]).join(" ").replace("microondas", "micro-ondas")}" no título)`; }
      return l.length ? [T(`Achei ${num(l.length)} artigo${l.length > 1 ? "s" : ""}${f ? " de " + PRODUTO[f] : ""}${aviso}${l.length > 6 ? (antigo ? ", do mais antigo para o mais novo" : ", do mais novo para o mais antigo") : ""}:`), artigosBloco(l, 6), sug(f ? `Como faço ${PRODUTO[f]}?` : "Como faço sílica da casca?")] : [T("Não achei nenhum artigo com isso no banco."), sug("Artigos sobre zeólitas")];
    }
    if (!temFixo && !r && tem(/(silica|composic\w*|teor|o que tem) .*\bcinza|cinza .*\b(tem|silica|composic)/) && tem(/quant|composic|teor|porcentagem|o que tem|%/) && !kg && !tem(/casca/)) { const x = [...sorteios.x].sort((a, b) => a - b), p = (y) => num(100 * x[Math.floor(y * (x.length - 1))]); return [T(`A cinza da casca tem cerca de ${p(0.5)}% de sílica, com faixa de ${p(0.1)} a ${p(0.9)}%. O resto são óxidos de potássio, cálcio e outros metais, que eu não separo, e um pouco de carbono quando a queima é incompleta.`), sug("Quanto rende combustão → álcali?", "Como extrair sílica da cinza?")]; }
    if (!temFixo && tem(/teor|porcentagem|quant/) && tem(/carbono|enxofre|oxigenio|nitrogenio/)) return [T("Desse eu não tenho o teor. Eu guardo a composição da casca (celulose, hemicelulose, lignina, cinza e extrativos) e as massas de cada rota."), ...(f ? [artigosBloco(buscar({ f }))] : []), sug("Qual a composição da casca?")];
    if (tem(/licor/) && !r && !kg && !tem(/quant/)) return [T("No licor da extração com álcali ficam a lignina e parte da hemicelulose e da sílica. O caminho mais comum é baixar o pH com ácido: primeiro precipita a sílica, e com mais ácido, a lignina."), { t: "bal", r: "1", g: bal["1"], un: "kg", total: 1000, d: 0 }, sug("Como faço lignina?", "Quanto rende álcali → ácido?")];
    if (tem(/\bph\b/) && !artBusca) return [T("O pH não entrou no meu modelo. Nos artigos ele costuma estar na metodologia:"), artigosBloco(buscar(f ? { f, rg } : rg ? { rg } : r ? { r } : { f: ctx.f || "silica" }))];
    if (!temFixo && !tem(/etapa|passos?\b|\brota/) && (tem(/composicao|constituic|do que (e|eh) feit|o que (tem|ha|existe) (na|dentro d)|(teor|porcentagem|percentual)/) || (tem(/celulose|lignina|cinzas?|silica|hemicelulose/) && tem(/quant\w* (de )?\w+ (tem|possui|existe|ha)\b|\bcasca( de arroz)? (tem|possui|contem)|quant\w* .*\b(na|da) casca/) && !tem(/\bsai|rende|tiro|extra|obt|fazer|produz/))) && !r) return [T(`A casca seca tem, na mediana, ${num(comp["celulose (%)"][1], 1)}% de celulose, ${num(comp["lignina (%)"][1], 1)}% de lignina, ${num(comp["hemicelulose (%)"][1], 1)}% de hemicelulose e ${num(comp["cinza (%)"][1], 1)}% de cinza, que é quase toda sílica.`), { t: "compos", c: comp }, sug("E se a casca tiver 20% de cinza?", "Qual rota aproveita mais a casca?")];

    if (f && !r && tem(/compar/) && tem(/rotas|melhores|caminhos/)) { const l = propor(f, { fora, max }).map((x) => x[0]).filter((x) => balanco(x)).slice(0, 3); ctx.f = f; if (l.length > 1) return comparar(l, kg || 1000, {}); }
    if (r.includes("8") && tem(/\bou\b|compar|diferenca|melhor/)) { const l = condicoes(8).filter((c) => c[1] !== "nenhum").slice(0, 5); if (l.length) return [T("Ativação eu não consigo comparar em massa. O que eu tenho são as condições que os artigos usam:"), { t: "cond", op: 8, l }, sug("Como faço carvão ativado?")]; }
    if (r === "3" && tem(/rapida|lenta/) && !kg && !tem(/rende/)) return [T("Eu não separo pirólise rápida de lenta. Em geral, a lenta dá mais biocarvão e a rápida dá mais bio-óleo. As condições dos artigos do banco:"), { t: "cond", op: 3, l: condicoes(3).slice(0, 1) }, sug("Quanto rende pirólise?")];
    const rgs = RE_REAGENTE.filter(([, x]) => x.test(q)).map((x) => x[0]), OPR = (x) => (["NaOH", "KOH", "NH4OH", "Na2CO3"].includes(x) ? 1 : x === "H2O2" ? 5 : 0);
    if (rgs.length > 1 && !kg && rgs.every((x) => OPR(x) === OPR(rgs[0])) && new Set(rotasComparadas(q)).size === 1 && r.length === 1 && tem(/\bou\b|melhor|compar|diferenca|\bvs\b|versus/)) { const l = rgs.map((x) => condicoes(OPR(x), x)[0]).filter(Boolean).sort((a, b) => b[3] - a[3]); if (l.length > 1) { ctx.modo = "cond"; ctx.op = OPR(rgs[0]); ctx.rg = l[0][1]; return [T(`Para mim ${rgs.map(reag).join(" e ")} contam como a mesma etapa (${ETAPA[OPR(rgs[0])]}), então a massa calculada é igual. O mais usado é ${reag(l[0][1])}, em ${l[0][3]} artigos. As condições típicas de cada um:`), { t: "cond", op: OPR(rgs[0]), l }, sug(`Artigos com ${reag(l[0][1])}`, `Artigos com ${reag(l[1][1])}`)]; } }
    const ehComp = tem(/compar|versus|\bvs\b|\bcontra\b|diferenca|\bou\b|melhor .*\bque\b|mais .*\bque\b|\bentre .+ e /);
    if (ehComp) { let l = [...new Set(rotasComparadas(q).filter(Boolean))]; if (l.length === 1 && tem(/compar|versus|\bvs\b|\bcontra\b|diferenca|\bou\b/) && ctx.r && ctx.r !== l[0]) l.unshift(ctx.r); if (l.length >= 2) return comparar(l.slice(0, 4), kg || 1000, fixo); }
    if (rg && kg && tem(/gast|consum|preciso|quant\w* (de|d[oa]) (?!casca|silica|polpa)|\buso\b|\busar\b/) && !tem(/rende|\bsai|produto|quant\w* (de )?(silica|polpa|carvao|biocarvao|casca)/)) { const l = condicoes(OPR(rg), rg).slice(0, 1); return [T(`Consumo de ${reag(rg)} eu não calculo, porque depende de quanto líquido você usa por quilo de casca. O que eu sei é a concentração que os artigos usam:`), { t: "cond", op: OPR(rg), l }, sug(`Quanto rende ${nome(r)}?`)]; }
    const pedeCond = (rg && !r.slice(1) && tem(/posso usar|no lugar d|substitu/)) || tem(/concentrac|temperatura|(quant\w*|que|em) graus?\b|quanto tempo|quantas horas|condic|\bmolar|\bdos(e|agem)\b/) || (tem(/\btempo\b/) && (r || rg || f || (ctx.modo === "cond" && q.length < 25 && !tem(/hoje|amanha|chuva/)))) || (rg && tem(/quant[a-z]* (de|por cento)\b|quant[a-z]* ?%|porcentagem/) && !tem(/rende|\bsai|produto|\bkg\b/));
    if (pedeCond && !kg) {
      const op = rg ? (["HCl", "H2SO4", "HNO3", "citrico", "acetico", "oxalico", "H3PO4"].includes(rg) ? 0 : rg === "H2O2" ? 5 : 1) : r ? +r[0] : ctx.modo === "cond" && !f ? ctx.op : null, g = rg || (op === ctx.op && !r ? ctx.rg : null);
      if (op === null && f) return rotas(f, { fora, max, comeca: "" });
      if (op === null) return [T("De qual etapa ou reagente? Por exemplo, NaOH, ácido clorídrico ou combustão."), sug("Qual concentração de NaOH usar?", "Que temperatura usar na combustão?")];
      let l = f ? condicoes(op, g, f) : [], geral = !l.length; if (geral) l = condicoes(op, g); l = l.filter((c) => c[4] || c[5] || c[6]).filter((c) => !["nenhum", "outro", "agua"].includes(c[1]) || op === 2 || op === 3 || op === 4).slice(0, 5); ctx.modo = "cond"; ctx.op = op; ctx.rg = g;
      if (!l.length) return [T(`Não tenho dados suficientes de ${g ? reag(g) : ETAPA[op]}.`), sug("Qual concentração de NaOH usar?")];
      const c = l[0], p = []; if (c[4] && op !== 2 && op !== 3) p.push(`${num(c[4][1], 1)}% em massa`); if (c[5]) p.push(`${num(c[5][1])} °C`); if (c[6]) p.push(`${num(c[6][1], 1)} h`);
      return [T(`${f && geral ? `Não tenho casos suficientes só para ${PRODUTO[f]}, então uso todos os artigos. ` : ""}${op === 2 || op === 3 ? "O mais comum na " + ETAPA[op] : "Com " + reag(c[1]) + ", o mais comum"}${f && !geral ? " para " + PRODUTO[f] : ""} é ${p.join(", ")}.`), { t: "cond", op, l },
        T("A faixa vai do percentil 10 ao 90, ou seja, cobre 8 em cada 10 artigos. É o que a literatura usa, não necessariamente o ótimo."), sug(f ? `Como faço ${PRODUTO[f]}?` : "Como faço sílica da casca?", "Artigos com " + (reag(c[1]) || ETAPA[op]))];
    }
    if (r && !quant && tem(/o que (vem|faco|se faz|fazer)|proxim\w* (etapa|passo)|\be agora\b|depois d.* (faco|fazer|vem)|e depois\?*$/)) {
      const ff = f || (ctx.modo === "rotas" && ctx.f) || "silica", v = ia[ff][r]; ctx.r = r; ctx.modo = "prox"; if (!v) return [T(`Ninguém no banco seguiu muito além de ${nome(r)} para ${PRODUTO[ff]}.`), sug(`Como faço ${PRODUTO[ff]}?`)];
      const i = v.map((p, c) => [c, p]).sort((a, b) => b[1] - a[1]).slice(0, 5).filter((x) => x[1] > 0.005); return [T(`Depois de ${nome(r)}, pensando em ${PRODUTO[ff]}, o mais provável é ${i[0][0] === 9 ? "parar por aí" : "fazer " + ETAPA[i[0][0]]}.`), { t: "prox", i }, sug(...i.filter((x) => x[0] !== 9 && calculavel(r + x[0])).slice(0, 2).map((x) => `Quanto rende ${nome(r + x[0])}?`), ...(f ? [] : ["Como faço biocarvão?"]))];
    }
    if (todosP.length > 1 && !r && quant && !temFixo) { const ks = todosP.map((k) => IDX[k]), x = Object.keys(bal).filter((y) => conta[y] >= 5 && ks.every((k) => bal[y][k][1] >= 1)).sort((a, b) => conta[b] - conta[a])[0]; if (x) { if (f) ctx.f = f; return balancoResposta(x, kg || 1000, {}); } }
    const mais = tem(/aproveit|maxim|\bmaior (massa|rendimento|quantidade)|melhor rendimento|\bmais (massa|produto|solido|silica|polpa|celulose|carvao|biocarvao|lignina)|rende mais|\b(da|tira|gera|dao) mais|menos residuo|menos perda|menor perda/);
    if (mais && !r && (!f || f in IDX) && !(f && !tem(/maxim|maior|rendimento|\bmais (silica|polpa|celulose|carvao|biocarvao|lignina)|rende mais|\bda mais|tirar mais/))) {
      const k = f ? IDX[f] : 8, v = (x) => bal[x][k][1] + (f === "silica" ? 0 : 0), l = Object.keys(bal).filter((x) => (conta[x] || 0) >= 5 && x.length <= max && ![...x].some((c) => fora.has(c)) && v(x) >= 1).map((x) => ({ r: x, n: conta[x], b: bal[x] })).sort((a, b) => v(b.r) - v(a.r) || a.r.length - b.r.length), u = new Set(), t = l.filter((x) => { const c = x.b.slice(0, 5).map((y) => Math.round(y[1] / 25)).join(); return !u.has(c) && u.add(c); }).slice(0, 5);
      if (!t.length) return [T("Com essas restrições não sobrou nenhuma rota que eu saiba calcular."), sug("Qual rota aproveita mais a casca?")]; ctx.r = t[0].r; ctx.modo = "massa"; if (f) ctx.f = f;
      return [T(`Em massa de ${f ? PRODUTO[f] + (k === 4 ? " dissolvida" : k === 1 ? " (polpa)" : "") : "sólidos"}, ganha ${nome(t[0].r)}, com ${num(v(t[0].r))} kg por tonelada de casca. Comparei só rotas com cinco artigos ou mais:`), { t: "rotas", i: t }, T("Mais massa não quer dizer mais valor: custo e qualidade não entram nessa conta."), sug(`Quanto rende ${nome(t[0].r)}?`, f ? `Como faço ${PRODUTO[f]}?` : "Queimar ou extrair direto com álcali?")];
    }

    if (f === "silica" && origem === "2" && /\bou\b/.test(q) && !r) return comparar(["1", "21"], kg || 1000, fixo);
    if (f === "silica" && origem && !r && (quant || kg)) return balancoResposta(origem + "1", kg || 1000, fixo);
    if (f === "carvao" && origem === "3" && r) return nota(balancoResposta(r, kg || 1000, fixo));
    if (f && origem && !r && !quant) return rotas(f, { fora, max, comeca: origem });
    if (r && !(f && !quant && !kg && !temFixo)) { const a = balancoResposta(r, kg || 1000, fixo), b = a.find((x) => x.t === "bal"); if (b && tem(/\bgas(es)?\b|biooleo|volatil|pirolenhoso|perde|perda|residuo|licor|sobra/)) { const v = (i) => num(b.g[i][1], b.d), p = [b.g[6][1] > 0.004 * b.total && `${v(6)} ${b.un} viram gás${r.includes("3") ? " e líquido condensável (bio-óleo), que eu calculo juntos" : ""}`, b.g[4][1] + b.g[5][1] > 0.004 * b.total && `${num(b.g[4][1] + b.g[5][1], b.d)} ${b.un} ficam no licor`, b.g[7][1] > 0.004 * b.total && `${v(7)} ${b.un} são resíduo sólido`].filter(Boolean); if (p.length) a.splice(1, 0, T("Fora os produtos, " + p.join(", ") + ".")); } return nota(a); }
    if ((temFixo || kg) && !f && ctx.modo === "comp") return comparar(ctx.l, kg || 1000, temFixo ? fixo : {});
    if (temFixo || (kg && !f)) return balancoResposta(ctx.r && calculavel(ctx.r) ? ctx.r : "10", kg || ctx.kg || 1000, temFixo ? fixo : ctx.fixo);
    if (f && quant && f in IDX && !tem(/etapas?\b|passos?\b/)) { const l = propor(f, { fora, max }).filter(([x]) => calculavel(x) && balanco(x)?.[IDX[f]][1] >= 1).slice(0, 3).map((x) => x[0]); if (l.length > 1) { ctx.f = f; ctx.lista = l; return [...(f === "nanocelulose" ? [T("Nanocelulose eu não calculo. O que eu sei é quanto sai da polpa que vem antes dela:")] : []), ...comparar(l, kg || 1000, {}, f, IDX[f])]; } }
    if (f && quant && !(f in IDX) && !tem(/etapas?\b|passos?\b/)) return [T(`Quanto sai de ${PRODUTO[f]} eu não calculo, porque leva outros materiais ou passos fora do balanço. As rotas eu sei:`), ...rotas(f, { fora, max, comeca: "" })];
    if (f) { const inc = new Set(r); if (f === "carvao" && tem(/ativad/) && !fora.has("8")) inc.add(8); return tem(/comec|partindo|inici/) && r && propor(f, { fora, max, comeca: r }).length ? rotas(f, { fora, max, comeca: r }) : rotas(f, { fora, max, comeca: "", inclui: [...inc].join(""), rg }); }
    if ((fora.size || max < 5) && (ctx.f || ctx.modo)) return rotas(ctx.f || "silica", { fora: new Set([...(ctx.modo === "rotas" ? ctx.o.fora : []), ...fora]), max: max < 5 ? max : ctx.modo === "rotas" ? ctx.o.max : 5, comeca: "" });
    if (fora.size || max < 5) return [T("Para qual produto?"), sug("Como faço sílica sem queimar?", "Como faço nanocelulose?")];
    if (/^(a )?(casca( de arroz)?|arroz)$/.test(q) || tem(/para que serve|\busos?\b|utiliz|aplicac|faz\w* com|faco com|o que (da|posso|podemos|se pode|eu posso) (para )?(fazer|produzir|obter|tirar)|(quais|que) produtos|vira o que|produtos? .*casca/) && !tem(/receita|cozinh|plant/)) return [T("Dá para fazer bastante coisa. Estes são os produtos mais estudados no banco, com o número de artigos:"), { t: "usos", i: Object.entries(artigos.reduce((o, a) => ((o[a[3]] = (o[a[3]] || 0) + 1), o), {})).filter((x) => x[0] !== "outro").sort((a, b) => b[1] - a[1]).slice(0, 10).map(([k, n]) => [PRODUTO[k], n]) }, sug("Como faço sílica da casca?", "Como faço adsorventes?", "Como faço zeólitas?")];
    if (tem(/melhor rota|qual rota|que rota|rotas?\b|o que e melhor|melhor opcao/)) return [T("Depende do que você quer. Me diga o produto, ou peça a rota que aproveita mais massa."), sug("Como faço sílica da casca?", "Como faço nanocelulose?", "Qual rota aproveita mais a casca?")];
    const termos = q.replace(/[^a-z0-9 ]/g, " ").split(" ").filter((w) => TRAD[w] || (w.length > 4 && !DICA.has(w) && !REAIS.has(w))), l = termos.length && termos.length <= 3 ? buscar({ termos }) : [];
    if (l.length) return [T(`Para isso eu não tenho rota pronta, mas achei ${l.length} artigo${l.length > 1 ? "s" : ""} sobre "${termos.join(" ").replace("microondas", "micro-ondas")}" no título:`), artigosBloco(l, 5), sug("O que você sabe fazer?")];
    return [T("Essa eu não entendi. Tente citar um produto, uma etapa ou um reagente, como nos exemplos:"), sug("Como faço sílica sem queimar?", "Quanto rende pirólise → álcali?", "Qual concentração de NaOH usar?", "Artigos sobre zeólitas")];
  }
  return { responder, balanco, propor, calcular, chance, conta, limpar() { Object.assign(ctx, { f: null, r: null, modo: null, fixo: {}, kg: 1000, l: null, o: null, lista: null, op: null, rg: null }); } };
}
if (typeof module !== "undefined") module.exports = { criarMotor, prepara, corrige, ETAPA, SAIDA, PRODUTO, nome, num, reag, norm, etapasEm };
