{
  const $ = (i) => document.getElementById(i), esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const COR = ["#c2571a", "#1f6fb5", "#b3261e", "#4a4a4a", "#14806a", "#a06a00", "#6a51a3", "#a8457d", "#5f6b1d"];
  const CS = { silica: ["sílica", "#1f6fb5"], polpa: ["polpa", "#5d8a2b"], carvao: ["biocarvão", "#4a4a4a"], cinza: ["cinza", "#8a7f70"], lignina: ["lignina no licor", "#8a4b12"], licor: ["outros no licor", "#a8741a"], gas: ["gases e voláteis", "#7d8fa3"], residuo: ["resíduo", "#9c8f86"] };
  const rota = (r) => `<span class="rota">${[...r].map((c) => `<span style="background:${COR[+c]}">${ETAPA[+c]}</span>`).join("<i>→</i>")}</span>`;
  const resumo = (b) => (b ? ["silica", "polpa", "carvao", "cinza"].map((k) => [k, b[SAIDA.indexOf(k)][1]]).filter((x) => x[1] >= 1).map(([k, v]) => `${num(v)} kg de ${CS[k][0]}`).join(" + ") || "só purifica, sem separar produto" : "massa não calculada");
  const barra = (g, tot, d) => `<div class="barra">${Object.keys(CS).map((k) => [k, g[SAIDA.indexOf(k)][1]]).filter((x) => x[1] / tot > 0.004).map(([k, v]) => `<s style="width:${(v / tot) * 100}%;background:${CS[k][1]}" title="${CS[k][0]}: ${num(v, d)}">${v / tot > 0.09 ? num(v, d) : ""}</s>`).join("")}</div>`;
  const linhas = (i, max, un, d) => `<div class="linhas">${i.map(([n, v, lo, hi, c]) => `<div><span>${esc(n)}</span><u><s style="width:${Math.max(1, (v / max) * 48)}%;background:${c}"></s><b>${num(v, d)} ${un}</b>${lo == null ? "" : `<small>${num(lo, d)} a ${num(hi, d)}</small>`}</u></div>`).join("")}</div>`;
  const faixa = (c, un, d) => (c ? `${num(c[1], d)} ${un} <small>(${num(c[0], d)} a ${num(c[2], d)})</small>` : "");
  const art = (a) => `<li>${a[2] ? `<a href="https://doi.org/${esc(encodeURI(a[2]))}" target="_blank" rel="noopener">${esc(a[0])}</a>` : esc(a[0])} <small>${a[1] || ""}${a[5] ? ". " + nome(a[5]) : ""}</small></li>`;
  const guard = [];
  const DES = {
    p: (b) => `<p>${esc(b.s)}</p>`,
    sug: (b) => `<div class="sug">${b.i.map((s) => `<button type="button" data-q="${esc(s)}">${esc(s)}</button>`).join("")}</div>`,
    rotas: (b) => `<ol class="rotas">${b.i.map((x) => `<li><button type="button" data-q="Quanto rende ${nome(x.r)}?">${rota(x.r)}${x.p == null ? "" : `<em title="Probabilidade dada pelo modelo">${num(x.p * 100, x.p < 0.01 ? 2 : 1)}%</em>`}<small>${x.n ? `${x.n} artigo${x.n > 1 ? "s" : ""}${x.nf ? `, ${x.nf} para este produto` : ""}` : "nenhum artigo no banco"}. ${resumo(x.b)}</small></button></li>`).join("")}</ol>${b.i[0].p == null ? "" : `<p><small style="color:var(--mut)">A porcentagem é a chance que o modelo dá a cada rota, e a massa é por tonelada de casca seca.</small></p>`}`,
    passos: (b) => `<ul class="passos">${b.i.map(({ op, c }) => `<li>${rota("" + op)} ${c ? [reag(c[1]), c[4] && op !== 2 && op !== 3 ? num(c[4][1], 1) + "%" : "", c[5] ? num(c[5][1]) + " °C" : "", c[6] ? num(c[6][1], 1) + " h" : ""].filter(Boolean).map(esc).join(", ") + ` <small style="color:var(--mut)">condição mais comum, ${c[3]} artigos</small>` : ""}</li>`).join("")}</ul>`,
    bal: (b) => `<figure>${rota(b.r)}<div style="height:10px"></div>${barra(b.g, b.total, b.d)}<div style="height:12px"></div>${linhas(Object.keys(CS).map((k) => [CS[k][0], ...[1, 0, 2].map((j) => b.g[SAIDA.indexOf(k)][j]), CS[k][1]]).filter((x) => x[1] / b.total > 0.0005), b.total, b.un, b.d)}<figcaption>Para onde vai a casca: valor central e faixa de 80% das simulações.</figcaption></figure>`,
    comp: (b) => b.i.map((x) => `<figure>${rota(x.r)}<div style="height:8px"></div>${barra(x.b, b.kg, b.d)}<figcaption>${Object.keys(CS).map((k) => [k, x.b[SAIDA.indexOf(k)]]).filter((y) => y[1][1] / b.kg > 0.004).map(([k, v]) => `${CS[k][0]} ${num(v[1], b.d)} ${b.un}`).join(", ")}. ${x.n} artigo${x.n === 1 ? "" : "s"}.</figcaption></figure>`).join(""),
    cond: (b) => `<ul class="arts">${b.l.map((c) => `<li><b>${esc(reag(c[1]) || ETAPA[b.op])}</b> <small>${c[3]} artigos</small><br>${[b.op === 2 || b.op === 3 ? "" : faixa(c[4], "%", 1), faixa(c[5], "°C", 0), faixa(c[6], "h", 1)].filter(Boolean).join(" · ")}</li>`).join("")}</ul>`,
    compos: (b) => linhas(Object.entries(b.c).map(([k, v], i) => [k.replace(" (%)", ""), v[1], v[0], v[2], ["#5d8a2b", "#a8741a", "#8a4b12", "#1f6fb5", "#7d8fa3"][i]]), 45, "%", 1),
    prox: (b) => linhas(b.i.map(([c, p]) => [c === 9 ? "parar aqui" : ETAPA[c], p * 100, null, null, c === 9 ? "#9c8f86" : COR[c]]), 100, "%", 0),
    usos: (b) => linhas(b.i.map(([n, v]) => [n, v, null, null, "#a8741a"]), b.i[0][1], "", 0),
    arts: (b) => { if (!b.total) return ""; guard.push(b); return `<div><ul class="arts">${b.l.map(art).join("")}</ul>${b.total > b.l.length ? `<button type="button" class="mais" data-g="${guard.length - 1}" data-n="${b.l.length}">Ver mais (${num(b.total - b.l.length)})</button>` : ""}</div>`; },
  };
  let motor = null, hist = [];
  const salva = () => { try { localStorage.setItem("casca-hist", JSON.stringify(hist.slice(-30))); } catch {} };
  const por = (classe, html) => { const d = document.createElement("div"); d.className = classe; d.innerHTML = html; $("lista").append(d); return d; };
  function perguntar(q, calado) {
    q = q.trim(); if (!q || !motor) return;
    document.body.classList.add("conversa"); $("inicio").hidden = true; $("inicio").style.display = "none";
    const e = por("eu", esc(q)); let r; try { r = motor.responder(q); } catch (x) { console.error(x); r = [{ t: "p", s: "Deu um erro ao responder essa pergunta. Tente escrever de outro jeito." }]; }
    por("ia", r.map((b) => DES[b.t](b)).join("")); hist.push(q); if (!calado) { salva(); e.scrollIntoView({ block: "start", behavior: matchMedia("(prefers-reduced-motion:reduce)").matches ? "auto" : "smooth" }); }
  }
  const inicio = () => { $("inicio").style.display = ""; $("inicio").innerHTML = DES.p({ s: "Comece por uma destas ou escreva a sua:" }) + DES.sug({ i: ["Como faço sílica da casca?", "Queimar ou extrair direto com álcali?", "Como faço nanocelulose sem branqueamento?", "Quais rotas quase ninguém estudou?", "Qual concentração de NaOH usar?", "Quanto rende pirólise → álcali?"] }); };
  $("f").addEventListener("submit", (e) => { e.preventDefault(); perguntar($("q").value); $("q").value = ""; });
  $("lista").addEventListener("click", (e) => {
    const b = e.target.closest("button"); if (!b) return; if (b.dataset.q) return perguntar(b.dataset.q);
    if (b.dataset.g) { const g = guard[+b.dataset.g], n = +b.dataset.n; b.previousElementSibling.insertAdjacentHTML("beforeend", g.todos.slice(n, n + 20).map(art).join("")); b.dataset.n = n + 20; if (n + 20 >= g.total) b.remove(); else b.textContent = `Ver mais (${num(g.total - n - 20)})`; }
  });
  $("nova").addEventListener("click", () => { if (!motor) return; motor.limpar(); hist = []; salva(); guard.length = 0; [...$("lista").children].forEach((c) => c.id !== "inicio" && c.remove()); document.body.classList.remove("conversa"); inicio(); $("rolo").scrollTop = 0; $("q").focus(); });
  const grao = (x, y, a, s, c) => `<g transform="translate(${x} ${y}) rotate(${a}) scale(${s})"><path d="M0-74C26-46 30 22 4 74C-26 38-28-36 0-74Z" fill="${c[0]}"/><path d="M0-74C26-46 30 22 4 74C12 20 10-34 0-74Z" fill="${c[1]}"/><path d="M-3-62C-16-20-14 24 0 62M2-66C8-20 10 20 4 66" fill="none" stroke="${c[2]}" stroke-width="2.4"/><path d="M0-74q-2-14 5-24" fill="none" stroke="${c[2]}" stroke-width="3" stroke-linecap="round"/></g>`;
  const t1 = ["#d99a1e", "#b97a10", "#7d4f08"], t2 = ["#e8b23a", "#c98d1c", "#8a5a0c"], t3 = ["#fbe08a", "#e6b93f", "#9a6a12"];
  $("graos").innerHTML = [[70, 250, 70, 1, t1], [170, 262, 100, 1.1, t1], [290, 250, 60, 1.1, t1], [120, 200, 30, 1.05, t2], [230, 190, -40, 1.2, t2], [335, 160, 15, 1.15, t2], [180, 120, 62, 1, t3], [285, 95, -25, 1.2, t3]].map((g) => grao(...g)).join("");
  Promise.all(["modelo", "sorteios", "artigos"].map((f) => fetch(f + ".json").then((r) => { if (!r.ok) throw new Error(f + " " + r.status); return r.json(); }))).then(([modelo, sorteios, artigos]) => {
    motor = criarMotor({ modelo, sorteios, artigos }); $("ir").disabled = false; inicio();
    let g = []; try { g = JSON.parse(localStorage.getItem("casca-hist")) || []; } catch {} if (Array.isArray(g) && g.length) { g.filter((x) => typeof x === "string").forEach((x) => perguntar(x, true)); $("rolo").scrollTop = $("rolo").scrollHeight; }
  }).catch((e) => { console.error(e); $("estado").textContent = "Não consegui carregar o modelo. Recarregue a página."; });
}
