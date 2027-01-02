const m=require(process.env.MOTOR||'../app/motor.js'),fs=require('fs'),r=(f)=>JSON.parse(fs.readFileSync('../app/'+f));
const so=r('sorteios.json');const M=m.criarMotor({modelo:r('modelo.json'),sorteios:so,artigos:r('artigos.json')});
const b=(x)=>x.t==='rotas'?'['+x.i.slice(0,3).map(y=>m.nome(y.r)).join(' | ')+']':x.t==='arts'?'{'+x.total+': '+(x.l[0]?.[0]||'').slice(0,50)+'}':x.t==='comp'?'<'+x.i.map(y=>m.nome(y.r)).join(' x ')+'>':x.t==='cond'||x.t==='prox'||x.t==='usos'||x.t==='compos'?'('+x.t+')':'';
for(const q of fs.readFileSync(0,'utf8').trim().split('\n')){if(q==='---'){M.limpar();console.log('---');continue}const a=M.responder(q);console.log('• '+q+'\n    '+(a[0].s||'').slice(0,170)+' '+a.slice(1).map(b).join(''))}
