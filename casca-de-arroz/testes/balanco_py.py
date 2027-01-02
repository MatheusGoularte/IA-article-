# Confere o balanço do navegador contra o programa original, sorteio a sorteio, com composição livre e fixa.
import sys,json,subprocess,random; sys.path.insert(0,'../rotinas')
import importlib.util,re,numpy as np,pandas as pd
src=open('../rotinas/biorrefinaria.py').read(); i=src.index('def calcular(rota, S)'); j=src.index('PRODUTOS = [',i)
ns={'pd':pd,'np':np,'SAIDAS':["silica","polpa","carvao","cinza","lignina","licor","gas","residuo"]}; exec(src[i:j],ns)
d=json.load(open('../app/sorteios.json')); S0=pd.DataFrame(d); cod=["acid","alkali","burning","pyrolysis",None,"bleaching"]
random.seed(5); casos=[]
for _ in range(400):
    r='';n=random.randint(1,4)
    while len(r)<n:
        c=random.choice('01235')
        if not r.endswith(c): r+=c
    fx={k:round(random.uniform(*v),1) for k,v in dict(C=(25,45),H=(12,28),L=(14,30),A=(8,28)).items() if random.random()<.35}
    casos.append([r,fx])
js=subprocess.run(['node','-e','''const m=require("../app/motor.js"),r=f=>JSON.parse(require("fs").readFileSync("../app/"+f));const M=m.criarMotor({modelo:r("modelo.json"),sorteios:r("sorteios.json"),artigos:[]});console.log(JSON.stringify(JSON.parse(process.argv[1]).map(([a,f])=>M.calcular(a,f))))''',json.dumps(casos)],capture_output=True,text=True); J=json.loads(js.stdout)
mx=0;pior=None
for (r,fx),o in zip(casos,J):
    S=S0.copy(); fix=sum(fx.values())*10; liv=[k for k in 'CHLAO' if k not in fx]; t=S[liv].sum(axis=1)
    for k in liv: S[k]=np.where(t>0,S[k]*(1000-fix)/t.where(t>0,1),(1000-fix)/len(liv))
    for k in fx: S[k]=fx[k]*10
    b=S.Y*1000<=S.A; S.loc[b,'Y']=(S.A[b]+1)/1000
    P=ns['calcular']([cod[int(c)] for c in r],S); er=abs(P.sum(axis=1)-1000).max()
    if er>1e-6: print("soma",r,fx,er)
    for k,v in enumerate(ns['SAIDAS']):
        x=np.sort(P[v].values); e=max(abs(x[int(q*len(x))]-o[k][a]) for a,q in enumerate((.1,.5,.9)))
        if e>mx: mx=e;pior=(r,fx,v)
print(len(casos),'casos, maior diferença JS x Python:',round(mx,6),'kg por tonelada',pior)
