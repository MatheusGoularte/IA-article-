import csv, re
from multiprocessing import Pool
from pathlib import Path
A = Path(__file__).resolve().parent
S = A / 'dados/trechos'
U = '(?:°\\s*C|ºC|◦C|\\bK\\b|\\bmin\\b|\\bminutes?\\b|\\bhours?\\b|\\bh\\b|%|\\bM\\b|\\bN\\b|mol/L|g/L|mL/g|m2/g|m² ?g)'
NUM = re.compile('\\d+(?:[.,]\\d+)?\\s*' + U)
QUIM = re.compile('NaOH|sodium hydroxide|KOH|HCl|H2SO4|HNO3|citric|acetic|oxalic|H2O2|hypochlorite|chlorite|acid leach|alkali|delignif|bleach|organosolv|steam expl|hydrotherm|eutectic|ionic liquid|autohydrol|pulping|calcin|pyroly|combust|homogeni|ultrason|enzym', re.I)
RES = re.compile('yield|purity|recover|remov|solubili|content of|composition|cellulose|lignin|hemicellulose|silica|SiO2|ash', re.I)
CASCA = re.compile('rice[- ]?(husk|hull)|\\bRHA?\\b', re.I)
REF = re.compile('\\n\\s*(references|bibliography|literature cited)\\s*\\n', re.I)
CAR = re.compile('\\b(FTIR|XRD|SEM|TEM|spectromet\\w*|diffractomet\\w*|microscop\\w*|scan(ning)? rate|cm[-−–]1|kV|2θ|isotherm|Langmuir|Freundlich|kinetic model)\\b', re.I)
USO = re.compile('\\b(tensile|flexural|compressive|strength|modulus|adsorption capacity|composite|film|aerogel|catalyst|epoxy|filler|nanocrystal|nanofib\\w*|crystallinity|surface area|BET|diameter|length|loading|wt%)\\b', re.I)

def blocos(x):
    x = re.sub('-\\n(?=[a-z])', '', x)
    out, tab, par = ([], [], [])

    def ftab():
        if tab:
            out.append(('T', '\n'.join(tab)))
            tab.clear()

    def fpar():
        p = re.sub('\\s+', ' ', ' '.join(par)).strip()
        par.clear()
        while len(p) > 1100:
            c = p.rfind('. ', 300, 1000)
            c = c + 1 if c > 0 else 1000
            out.append(('P', p[:c].strip()))
            p = p[c:].strip()
        if len(p) > 25:
            out.append(('P', p))
    for linha in x.split('\n'):
        s = linha.strip()
        dens = len(re.findall('\\d', s)) / max(len(s), 1)
        if '\t' in linha or (0 < len(s) < 160 and dens > 0.18) or (s and len(re.findall('\\s{3,}', s)) >= 2 and (dens > 0.05)):
            if par:
                fpar()
            tab.append(re.sub(' {2,}', '  ', s))
        elif not s:
            if par:
                fpar()
        else:
            ftab()
            par.append(s)
    fpar()
    ftab()
    return out

def corte(x, lim=30000, minimo=3, tmax=3500):
    m = [k.start() for k in REF.finditer(x)]
    if m and m[-1] > len(x) * 0.5:
        x = x[:m[-1]]
    b, nota = (blocos(x), [])
    for k, (tp, p) in enumerate(b):
        if tp == 'T':
            viz = ' '.join((b[j][1][-400:] if j < k else b[j][1][:300] for j in (k - 1, k + 1) if 0 <= j < len(b)))
            r = RES.search(p + viz) or QUIM.search(p + viz) or USO.search(p + viz)
            nota.append(7 if r and len(re.findall('\\d', p)) >= 6 else 0)
        else:
            q = bool(QUIM.search(p))
            n = min(len(NUM.findall(p)), 5) + 2 * q + 2 * bool(RES.search(p)) + bool(CASCA.search(p)) + bool(USO.search(p)) - (3 if CAR.search(p) and (not q) else 0)
            nota.append(n if re.search('\\d', p) and n >= minimo else 0)
    esc, tam = (set(range(min(2, len(b)))), 0)
    for k in sorted(range(len(b)), key=lambda k: -nota[k]):
        if not nota[k] or tam > lim:
            break
        esc.add(k)
        tam += min(len(b[k][1]), tmax)
    return '\n\n'.join((b[k][1][:tmax] for k in sorted(esc)))

def um(r):
    x = (A / 'dados/textos' / f"{r['id']}.txt").read_text(encoding='utf-8', errors='replace')
    t = corte(x)
    (S / f"{r['id']}.txt").write_text(f"ID: {r['id']}\nDOI: {r['doi']}\nTITLE: {r['titulo']}\n\n{t}", encoding='utf-8', errors='replace')
    return (len(x), len(t))
if __name__ == '__main__':
    S.mkdir(exist_ok=True)
    with open(A / 'ordem_de_leitura.csv', encoding='utf-8-sig') as f:
        R = [r for r in csv.DictReader(f, delimiter=';') if r['grupo'].startswith('cascata')]
    with Pool() as p:
        T = p.map(um, R, 8)
    print(len(T), 'artigos; texto', sum((a for a, _ in T)), '-> trechos', sum((b for _, b in T)))
