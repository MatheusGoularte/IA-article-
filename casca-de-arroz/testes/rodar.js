const fs=require("fs"),mp=process.env.MOTOR||"../app/motor.js",{criarMotor}=require(mp),{rng,gera}=require("./gerar.js"),conf=require("./conferir.js");
const N=+process.argv[2],seed=+process.argv[3],d=f=>JSON.parse(fs.readFileSync("../app/"+f));
const so=d("sorteios.json");if(process.argv[4]!=="cheio")for(const k in so)so[k]=so[k].slice(0,300);
const M=criarMotor({modelo:d("modelo.json"),sorteios:so,artigos:d("artigos.json")}),R=rng(seed),T={},X={};let n=0;
for(let i=0;i<N;i++){const e=gera(R);if(R()<.5)M.limpar();let er;try{er=conf(e,M.responder(e.q),M)}catch(x){er=["ERRO "+x.message]}
 const k=e.fam+(e.typo?"*":"");T[k]=T[k]||[0,0];T[k][0]++;n++;if(er.length){T[k][1]++;const c=k+" | "+er[0];(X[c]=X[c]||{n:0,ex:[]}).n++;if(X[c].ex.length<400)X[c].ex.push(e.q)}}
fs.writeFileSync(`res_${seed}.json`,JSON.stringify({n,T,X}));
