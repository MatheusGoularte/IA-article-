# Página real no Chrome: perguntas, botões, histórico, texto malicioso e largura no celular.
import subprocess,time
from playwright.sync_api import sync_playwright
p=subprocess.Popen(['python3','-I','-m','http.server','8765','--bind','127.0.0.1'],cwd='../app',stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1); er=[]
with sync_playwright() as w:
    b=w.chromium.launch(executable_path='/usr/bin/google-chrome')
    for l,a in ((360,740),(1100,800)):
        c=b.new_context(viewport=dict(width=l,height=a)); g=c.new_page(); g.on('pageerror',lambda e:er.append(str(e))); g.on('dialog',lambda d:(er.append('dialog'),d.dismiss()))
        g.goto('http://127.0.0.1:8765/index.html'); g.wait_for_selector('.sug button'); n=0
        for f in ('perguntas_1','perguntas_2','perguntas_3','perguntas_4'):
            for q in open(f+'.txt'):
                q=q.strip()
                if not q or q=='---': continue
                g.fill('#q',q); g.click('#ir'); n+=1
                x=g.evaluate("(()=>{const r=document.querySelector('#rolo'),u=[...document.querySelectorAll('.ia')].pop();return [r.scrollWidth-r.clientWidth,u.innerText,u.querySelectorAll('script,img').length]})()")
                if x[0]>0: er.append(f'largura {l} {q}')
                if 'undefined' in x[1] or 'NaN' in x[1] or 'Deu um erro' in x[1] or x[2] or '&lt;' in x[1] or '<i>' in x[1]: er.append(f'texto {q}: {x[1][:80]}')
        for _ in range(60):
            bs=g.query_selector_all('.ia:last-child button'); 
            if not bs: break
            g.evaluate("()=>{const b=[...document.querySelectorAll('.ia:last-child button')];b[Math.floor(Math.random()*b.length)].click()}")
        g.reload(); g.wait_for_selector('.eu'); k=g.locator('.eu').count(); g.click('#nova'); print(l,n,'perguntas; histórico voltou com',k,'; depois de limpar',g.locator('.eu').count())
        g.fill('#q','quanta casca preciso para 100 kg de sílica?'); g.click('#ir'); g.fill('#q','qual a composição da cinza?'); g.click('#ir'); g.wait_for_timeout(700); g.screenshot(path=f'tela_{l}.png')
    b.close()
p.terminate(); print('erros:',len(er),er[:12])
