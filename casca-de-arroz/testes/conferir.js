const {PRODUTO,nome,ETAPA}=require(process.env.MOTOR||"../app/motor.js");
const fam2=(f)=>f;
module.exports=function conferir(e,r,M,extra={}){const er=[];const t=r.filter(b=>b.t==="p").map(b=>b.s).join(" "),k=new Set(r.map(b=>b.t)),B=(x)=>r.find(b=>b.t===x);
 // regras que valem para qualquer resposta
 const js=JSON.stringify(r.map(b=>({...b,todos:0})));if(/undefined|NaN|\[object|Infinity/.test(t)||/"(undefined|NaN)"/.test(js))er.push("texto quebrado");
 if(!r.length||!t)er.push("resposta vazia");
 const b=B("bal");if(b){const s=b.g.slice(0,8).reduce((a,x)=>a+x[1],0);if(Math.abs(s/b.total-1)>.06)er.push("massa não fecha "+(s/b.total).toFixed(3));if(b.g.some(x=>!(x[0]<=x[1]&&x[1]<=x[2])||x[0]<-1e-6||x.some(v=>!Number.isFinite(v))))er.push("faixa inválida");for(const [i,rot] of [[0,"sílica"],[1,"polpa"]])if(t.includes(`de ${rot}`)&&b.g[i][1]<=0)er.push("texto não bate com a tabela")}
 if(B("comp")&&B("comp").i.some(x=>x.b.some(v=>v.some(w=>!Number.isFinite(w)))))er.push("comparação inválida");
 const rs=B("rotas");if(rs)for(const x of rs.i)if(x.p!=null&&!(x.p>0&&x.p<=1))er.push("probabilidade inválida");
 // intenção esperada
 const ok=(c,m)=>c||er.push(m);const f=e.fam;
 if(f==="rotas")ok(rs&&t.includes("ara "+PRODUTO[e.p]),"produto errado");
 if(f==="rotasSem"){ok(rs&&t.includes("ara "+PRODUTO[e.p])||/Não encontrei rota/.test(t),"produto errado");if(rs)ok(!rs.i.some(x=>x.r.includes(e.x)),"usou etapa proibida");if(rs)ok(t.includes("sem "+ETAPA[+e.x]),"ignorou o 'sem'")}
 if(f==="bal"||f==="balKg")ok(b&&b.r===e.r,"rota errada"+(b?" "+nome(b.r):""));
 if(f==="balKg"&&b)ok(Math.abs((b.un==="g"?b.total/1000:b.total)-e.k)<1e-9,"massa errada");
 if(f==="comp"){const c=B("comp");ok(c&&c.i.length===2&&c.i[0].r===e.r&&c.i[1].r===e.s,"comparação errada"+(c?" "+c.i.map(x=>x.r):""))}
 if(f==="cond")ok(B("cond")&&B("cond").l.every(c=>c[1]===e.g),"condição errada");
 if(f==="condOp")ok(B("cond")&&B("cond").op===+e.o,"condição errada");
 if(f==="arts")ok(B("arts")&&!rs&&B("arts").todos.every(a=>a[3]===e.p),"artigos errados");
 if(f==="compos")ok(B("compos"),"não mostrou composição");
 if(f==="op")ok(/no máximo cinco artigos/.test(t),"não achou lacunas");
 if(f==="massa")ok(/Em massa de sólidos/.test(t),"não achou aproveitamento");
 if(f==="usos")ok(B("usos"),"não mostrou usos");
 if(f==="naosei")ok(/ainda não sei/.test(t),"devia dizer que não sabe");
 if(f==="outro")ok(/só conheço casca/.test(t),"devia recusar o material");
 if(f==="fora")ok(/não entendi|Sem problema|sobre "/i.test(t)&&!rs&&!b,"respondeu o que não devia");
 if(f==="conf")ok(/modelo treinado/.test(t),"não explicou o que é");
 if(f==="oi")ok(/^Oi!/.test(t),"não cumprimentou");
 if(f==="prox")ok(B("prox"),"não deu a próxima etapa");
 if(f==="cinza")ok((b||B("comp"))&&/composição que você deu/.test(t),"ignorou a cinza");
ok;if(f==="inversa")ok(/você precisa de cerca de/.test(t),"não inverteu a conta");
 if(f==="dois"){const I={silica:0,celulose:1,carvao:2,lignina:4};ok(rs&&/da mesma casca/.test(t)&&rs.i.every(x=>e.d.every(k=>x.b[I[k]][1]>=1)),"não achou os dois produtos")}
 if(f==="cheia"){const ab=(e.q.match(/\d+(?=%)/g)||[]).reduce((a,x)=>a+ +x,0);ok(ab>=95?/não fecha/.test(t):b&&b.r===e.r&&/composição que você deu/.test(t),"composição completa errada")}
 if(f==="cinza"&&e.r&&b)ok(b.r===e.r,"rota errada");
 return er};
