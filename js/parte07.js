
/* ===== Señales: Termómetro · Auditoría · Radar · Calculadora ===== */
const CAT = {
 ema_adx:{f:"EMA20 > EMA50 ∧ Precio > EMA200 ∧ ADX14 > 25 ∧ +DI > −DI ∧ pendiente EMA20 > 0 (espejo en venta).",g:"Líneas EMA 20 y SMA 50 + subpanel ADX.",l:"Tendencia limpia a favor: el cruce tiene fuerza real si el ADX supera 25.",i:"Se invalida con ADX < 20 (lateral) o cierre contra la EMA50.",ov:["ema","sma","adx"]},
 rsi_div:{f:"RSI14 ≤ 35 (o ≥ 65) ∧ divergencia precio/RSI en 2 tramos de 10 velas ∧ RSI girando a favor.",g:"Subpanel RSI; la divergencia se ve comparando extremos del precio y del RSI.",l:"Agotamiento contra-tendencia: busca giros, no continuaciones.",i:"Pierde validez en tendencias fuertes (ADX > 30): el RSI puede quedarse extremo.",ov:["rsi"]},
 macd:{f:"MACD > señal ∧ histograma creciente ∧ MACD > 0 ∧ ROC(10) > 0.",g:"Subpanel MACD (12,26,9).",l:"Confirma impulso. Útil para entrar con la tendencia ya en marcha.",i:"Cruces repetidos alrededor de 0 = rango; ignóralos.",ov:["macd"]},
 bb_sq:{f:"Ancho BB(20,2) en el 20% inferior (10 velas) ∧ cierre fuera de banda ∧ Volumen > 1.2× media.",g:"Bandas de Bollinger + volumen.",l:"Compresión que se resuelve con ruptura: el volumen confirma la dirección.",i:"Cierre de vuelta dentro de la banda = falsa ruptura.",ov:["bb","vol"]},
 ruptura:{f:"Cierre > máximo de 20 velas (o < mínimo) ∧ Volumen > 1.5× ∧ cierre en 30% extremo ∧ ADX > 20.",g:"Volumen; el nivel de 20 velas es el techo/piso previo del gráfico.",l:"Ruptura de soporte/resistencia con participación.",i:"Volumen bajo o mecha larga en contra = trampa.",ov:["vol"]},
 ichimoku:{f:"Precio fuera de la nube ∧ Tenkan > Kijun ∧ Chikou libre ∧ nube futura (SpanA vs SpanB) alcista.",g:"Capa Ichimoku completa.",l:"Las 4 condiciones alineadas = tendencia estructural.",i:"Precio dentro de la nube = sin señal. Poco fiable en M1–M15.",ov:["ichi"]},
 vwap:{f:"Precio > VWAP ∧ pendiente VWAP > 0 ∧ 0 ≤ (P−VWAP)/σ ≤ 2 ∧ volumen relativo ≥ 1.",g:"No hay línea VWAP en el gráfico actual; se muestra el volumen. (VWAP diario en intradía; móvil 20 en 1D+).",l:"Sesgo institucional del día: sobre VWAP, compradores dominan.",i:"Más de 2σ del VWAP = extendido, espera retroceso.",ov:["vol"]},
 smc:{f:"BOS: cierre rompe el último swing (fractal 3-3) ∧ retest de Order Block ∧ FVG vigente (10 velas).",g:"Sin dibujo automático aún: usa el gráfico para marcar la zona indicada en «Falta».",l:"Estructura de mercado: ruptura + retroceso a zona de oferta/demanda.",i:"Cierre más allá del OB invalida la zona.",ov:[]},
 supertrend:{f:"Supertrend(10,3) en dirección ∧ Precio vs EMA200 a favor ∧ ADX > 20.",g:"EMA y ATR como referencia del stop dinámico.",l:"Seguimiento de tendencia con stop dinámico por ATR.",i:"Giro del Supertrend o ADX < 20.",ov:["ema","atr"]},
 reversion:{f:"Z = (P − SMA20)/σ20 ≤ −2 (o ≥ +2) ∧ ADX < 20 ∧ cierre rebotando.",g:"Bandas de Bollinger + RSI.",l:"Vuelta a la media en mercado lateral.",i:"ADX > 25: la tendencia no revierte, aplasta.",ov:["bb","rsi"]}
};
const TF_G = {M1:0,M2:0,M5:0,M15:1,M30:1,H1:1,H4:2,D1:3,S1:4,MES:4}, TF_GN = ["1–5m","15m–1H","4H","1D","1S"];
const colT = t => t>=70?"#2ecc8f":t>=57?"#e6c84a":t>43?"#8691a8":t>30?"#f5a524":"#ef5b6b";
const post = (u,b) => fetch(u,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(b)}).then(r=>r.json());
let ultEv = null, termCache = {}, termTurno = 0;

function gaugeSVG(t){
  const cx=100, cy=100, R=80, pt=(v,r)=>{const a=Math.PI*(1-v/100);return [cx+r*Math.cos(a),cy-r*Math.sin(a)];};
  const B=[[0,30,"#ef5b6b"],[30,43,"#f5a524"],[43,57,"#8691a8"],[57,70,"#e6c84a"],[70,100,"#2ecc8f"]];
  const arco=([a,b,c])=>{const [x1,y1]=pt(a,R),[x2,y2]=pt(b,R);return `<path d="M${x1.toFixed(1)} ${y1.toFixed(1)} A${R} ${R} 0 0 1 ${x2.toFixed(1)} ${y2.toFixed(1)}" stroke="${c}" stroke-width="14" fill="none"/>`;};
  const [nx,ny]=pt(Math.max(0,Math.min(100,t)),64);
  return `<svg class="gaug" viewBox="0 0 200 112">${B.map(arco).join("")}<line x1="${cx}" y1="${cy}" x2="${nx.toFixed(1)}" y2="${ny.toFixed(1)}" stroke="var(--texto)" stroke-width="3.5" stroke-linecap="round"/><circle cx="${cx}" cy="${cy}" r="6" fill="var(--texto)"/><text x="8" y="111" font-size="9" fill="#8691a8">Venta</text><text x="192" y="111" font-size="9" text-anchor="end" fill="#8691a8">Compra</text></svg>`;
}
function htmlEstr(e, tfv, abierto){
  const g = TF_G[tfv] ?? 1, c = CAT[e.id] || {}, w = e.winrate;
  const filas = e.reglas.map(r=>`<tr><td>${r.ok?"✅":"⬜"}</td><td>${esc(r.texto)}${r.ok?"":`<span class="fal">⏳ ${esc(r.falta)}</span>`}<small class="suave" style="display:block">${esc(r.valor)}</small></td><td>${r.peso}%</td></tr>`).join("");
  const mat = `<table class="wrm"><tr>${TF_GN.map(x=>`<th>${x}</th>`).join("")}</tr><tr>${w.por_tf.map((x,i)=>`<td class="${i===g?"hoy":""}">${x}%</td>`).join("")}</tr></table>`;
  const cc = e.cumplimiento>=80?"#2ecc8f":e.cumplimiento>=55?"#f5a524":"#8691a8";
  return `<details class="est" ${abierto?"open":""}><summary><span>${e.semaforo.emoji}</span><b>${esc(e.nombre)}</b><span class="tt" style="color:${colT(e.temp)}">${e.temp.toFixed(0)}</span><span class="cu">${e.cumplimiento.toFixed(0)}%</span></summary>
  <div class="estb"><div class="suave">${e.semaforo.nombre} · lado evaluado: <span class="lado ${e.lado}">${e.lado==="compra"?"▲ compra":"▼ venta"}</span> · cumplimiento <b>${e.cumplimiento.toFixed(0)}%</b></div>
  <div class="pbar"><i style="width:${e.cumplimiento}%;background:${cc}"></i></div>
  <table class="rg">${filas}</table>
  <div class="nota"><b>Lógica:</b> ${esc(c.f||"")}</div><div class="nota"><b>Lectura:</b> ${esc(c.l||"")}</div><div class="nota"><b>Se invalida:</b> ${esc(c.i||"")}</div>
  <div class="nota"><b>Win rate estimado por temporalidad</b> (heurístico; régimen favorable: ${e.regimen}). Ahora, ajustado: <b>${w.actual}%</b></div>${mat}
  <div class="nota">${esc(w.porque)}</div>
  <button class="mini" style="margin-top:8px" onclick="verEnGrafico('${e.id}')">Ver indicadores en el gráfico</button></div></details>`;
}
function verEnGrafico(id){
  (CAT[id]?.ov||[]).forEach(k => ind[k] = true); guardarPrefs(); ir("grafico", simbolo); setTimeout(()=>{ chipsInd(); if (chart){ visibilidad(); aplicarSubs(); pintar(); } }, 400);
}
const selEst = {t:"global", a:null}, evCtx = {};
let termTfSel = null;
const ZONA = t => t>=70?"compra fuerte":t>=57?"compra moderada":t>43?"neutral (sin señal)":t>30?"venta débil":"venta fuerte";
function consenso(ev){
  const c = ev.estrategias.filter(x=>x.temp>=57).length, v = ev.estrategias.filter(x=>x.temp<=43).length;
  return {c, v, n: ev.estrategias.length - c - v};
}
function textoGuia(t, nombre){
  if (t>=70) return `Casi todas las reglas de <b>compra</b> de ${nombre} están alineadas. Es una señal de compra clara <i>para esta estrategia</i>.`;
  if (t>=57) return `${nombre} se inclina a <b>compra</b>, pero aún faltan confirmaciones (mira los ⏳ de abajo). Señal moderada: se espera a que complete reglas.`;
  if (t>43)  return `${nombre} está en <b>zona neutra</b>: no hay ventaja ni para comprar ni para vender. Lo prudente es <b>esperar</b>.`;
  if (t>30)  return `${nombre} se inclina a <b>venta</b>, pero sin convicción total. Señal débil: sirve para no comprar, o para vigilar una venta si otras estrategias coinciden.`;
  return `Casi todas las reglas de <b>venta</b> de ${nombre} están alineadas. Es una señal de venta clara <i>para esta estrategia</i>.`;
}
function explicacionEstr(e, ev, tfv){
  const c = CAT[e.id] || {}, k = consenso(ev), ok = e.reglas.filter(r=>r.ok).length, pend = e.reglas.filter(r=>!r.ok).slice(0,3);
  const fav = e.regimen==="ambos" || e.regimen===ev.regimen;
  const w = e.winrate.actual, rrMin = ((100-w)/w).toFixed(2);
  const sl = 1.5*ev.atr, lado = e.temp>=50 ? 1 : -1;
  return `<div class="expl"><h3>👁️ Qué estás viendo</h3><p>La aguja marca <b>${e.temp.toFixed(0)}/100</b> para «${esc(e.nombre)}» en ${tfv}. 50 es equilibrio; a la derecha (≥57) pesan las reglas de compra y a la izquierda (≤43) las de venta. Hoy se cumplen <b>${ok} de ${e.reglas.length}</b> reglas del lado <b>${e.lado}</b> (cumplimiento ${e.cumplimiento.toFixed(0)}%).</p></div>
  <div class="expl"><h3>🧭 Qué significa ahora: ${ZONA(e.temp)}</h3><p>${textoGuia(e.temp, esc(e.nombre))}</p></div>
  <div class="expl"><h3>✅ Cómo te ayuda a decidir si comprar o vender</h3><ul>
   <li><b>Régimen:</b> esta estrategia rinde mejor en mercado de <b>${e.regimen}</b>; hoy el mercado está en <b>${ev.regimen}</b> (ADX ${ev.adx}) → ${fav?"el contexto <b>le favorece</b>, su señal pesa más.":"el contexto <b>no le favorece</b>; trata su señal con más cautela."}</li>
   <li><b>Consenso:</b> de ${ev.estrategias.length} estrategias, ${k.c} apuntan a compra, ${k.v} a venta y ${k.n} están neutrales. Una sola estrategia no basta: opera cuando varias <i>familias distintas</i> coinciden (acuerdo actual ${ev.global.acuerdo}%).</li>
   ${pend.length?`<li><b>Qué falta para confirmar:</b> ${pend.map(r=>esc(r.falta||r.texto)).join(" · ")}.</li>`:`<li><b>Reglas completas:</b> no falta ninguna; ahora el foco es la gestión del riesgo.</li>`}
   <li><b>Dónde te equivocas:</b> ${esc(c.i||"")} Como referencia, un stop a 1.5×ATR queda en <b>${fmt(ev.precio - lado*sl)}</b> (precio ${fmt(ev.precio)}).</li>
   <li><b>Rentabilidad estimada:</b> win rate ajustado ≈ <b>${w}%</b> (heurístico, no backtest). Para no perder dinero necesitas un ratio beneficio/riesgo de al menos <b>1 : ${rrMin}</b>.</li></ul></div>
  <div class="expl"><h3>📐 Reglas, una por una</h3><table class="rg">${e.reglas.map(r=>`<tr><td>${r.ok?"✅":"⬜"}</td><td>${esc(r.texto)}${r.ok?"":`<span class="fal">⏳ ${esc(r.falta)}</span>`}<small class="suave" style="display:block">${esc(r.valor)}</small></td><td>${r.peso}%</td></tr>`).join("")}</table>
   <div class="nota"><b>Lógica:</b> ${esc(c.f||"")}</div><div class="nota"><b>Lectura:</b> ${esc(c.l||"")}</div><div class="nota"><b>En el gráfico:</b> ${esc(c.g||"")}</div>
   <button class="mini" style="margin-top:8px" onclick="verEnGrafico('${e.id}')">Ver indicadores en el gráfico</button></div>
  <div class="nota">Material educativo: no es asesoría financiera. Practica primero en demo.</div>`;
}
function explicacionGlobal(ev, tfv){
  const G = ev.global, k = consenso(ev), mg = ev.mtf_global;
  const mt = Object.entries(ev.mtf||{});
  const alin = mt.filter(([,x])=>x.temp>=57).length, baj = mt.filter(([,x])=>x.temp<=43).length;
  const sl = 1.5*ev.atr, lado = G.temp>=50 ? 1 : -1;
  return `<div class="expl"><h3>👁️ Qué estás viendo</h3><p>El termómetro global (<b>${G.temp.toFixed(0)}/100</b>, ${tfv}) mezcla las ${ev.estrategias.length} estrategias. Se promedian por <b>familias</b> (para no contar dos veces indicadores parecidos), se ponderan según el régimen (<b>${ev.regimen}</b>, ADX ${ev.adx}) y se acerca a 50 cuando las familias discrepan (acuerdo ${G.acuerdo}%).</p></div>
  <div class="expl"><h3>🧭 Qué significa ahora: ${ZONA(G.temp)}</h3><p>${textoGuia(G.temp, "el conjunto")} Hay ${k.c} estrategias con sesgo de compra, ${k.v} de venta y ${k.n} neutrales.</p></div>
  <div class="expl"><h3>✅ Cómo te ayuda a decidir</h3><ul>
   <li><b>Fuerza de la señal:</b> cuanto más lejos de 50 y mayor el acuerdo, más fiable. Con acuerdo bajo (${G.acuerdo}%), la lectura se contrae hacia neutral a propósito.</li>
   ${mg?`<li><b>Multi-temporalidad:</b> ponderada = <b>${mg.temp.toFixed(0)}</b> (${ZONA(mg.temp)}). ${alin} temporalidades en compra y ${baj} en venta. Lo ideal es operar a favor de la temporalidad mayor (H4/D1) y entrar en la menor.</li>`:""}
   <li><b>Regla práctica:</b> compra solo si global y multi-temporalidad están ≥57 y la mayoría de familias coincide; vende (o no compres) si están ≤43. En 44–56 la mejor decisión suele ser <b>esperar</b>.</li>
   <li><b>Riesgo:</b> un stop a 1.5×ATR queda en <b>${fmt(ev.precio - lado*sl)}</b> (precio ${fmt(ev.precio)}). Arriesga una fracción pequeña de la cuenta (0.5–2%).</li></ul></div>
  <div class="nota">Toca una estrategia arriba para ver su termómetro individual y su explicación.</div>`;
}
function htmlTermometro(ev, tfv, ctx){
  ctx = ctx || "t"; evCtx[ctx] = {ev, tfv};
  if (!selEst[ctx] || (selEst[ctx] !== "global" && !ev.estrategias.some(e=>e.id===selEst[ctx]))) selEst[ctx] = ctx==="a" ? [...ev.estrategias].sort((a,b)=>b.cumplimiento-a.cumplimiento)[0].id : "global";
  const sel = selEst[ctx], G = ev.global, mg = ev.mtf_global;
  const ORD=["M1","M5","M15","M30","H1","H4","D1","S1","MES"];
  const mtf = Object.entries(ev.mtf||{}).sort((a,b)=>ORD.indexOf(a[0])-ORD.indexOf(b[0])).map(([t,x])=>`<div class="${ctx==="t"?"clk":""} ${t===tfv?"on":""}" ${ctx==="t"?`onclick="verTermTf('${t}')"`:""}><small>${t}</small><b style="color:${colT(x.temp)}">${x.temp.toFixed(0)}</b>${x.semaforo.emoji}</div>`).join("");
  const chips = [`<button class="chip ${sel==="global"?"on":""}" onclick="selEstr('${ctx}','global')">🌡️ <b>Global</b> <b style="color:${colT(G.temp)}">${G.temp.toFixed(0)}</b></button>`]
    .concat(ev.estrategias.map(e=>`<button class="chip ${sel===e.id?"on":""}" onclick="selEstr('${ctx}','${e.id}')">${e.semaforo.emoji} ${esc(e.nombre.replace(/\s*[\(+].*$/,""))} <b style="color:${colT(e.temp)}">${e.temp.toFixed(0)}</b></button>`)).join("");
  const e = sel==="global" ? null : ev.estrategias.find(x=>x.id===sel);
  const T = e ? e.temp : G.temp, sem = e ? e.semaforo : G.semaforo;
  const fam = Object.entries(ev.familias).map(([f,x])=>`<div style="display:flex;justify-content:space-between;font-size:12px"><span>${f} <small class="suave">(peso ${x.peso}%)</small></span><b style="color:${colT(x.temp)}">${x.temp.toFixed(0)}</b></div>`).join("");
  return `<div class="mtf">${mtf}</div>${ctx==="t"&&termTfSel?`<div style="text-align:center"><button class="mini" onclick="verTermTf(null)">↩ Seguir la temporalidad del gráfico</button></div>`:""}
  <div class="suave" style="margin-top:6px">Elige un termómetro:</div><div class="selt">${chips}</div>
  ${gaugeSVG(T)}<div class="gnum" style="color:${colT(T)}">${T.toFixed(0)}</div><div class="glab">${sem.emoji} ${sem.nombre} <small class="suave">(${e?esc(e.nombre):"Global"} · ${tfv})</small></div>
  <div class="suave" style="text-align:center">Régimen: <b>${ev.regimen}</b> · ADX ${ev.adx} · Acuerdo entre familias ${G.acuerdo}%</div>
  ${!e&&mg?`<div class="suave" style="text-align:center;margin-top:4px">Multi-temporalidad ponderada: <b style="color:${colT(mg.temp)}">${mg.temp.toFixed(0)} ${mg.semaforo.emoji}</b></div>`:""}
  ${e ? explicacionEstr(e, ev, tfv) : explicacionGlobal(ev, tfv) + `<details class="est"><summary style="grid-template-columns:1fr"><b>Cómo se calcula (pesos por familia)</b></summary><div class="estb">${fam}<div class="nota">Cada familia promedia sus estrategias. Los pesos cambian con el régimen (ADX): en tendencia pesan más Tendencia/Ruptura; en rango, Reversión/VWAP. Semáforo: ≥70 🟢 · 57–69 🟡 · 44–56 ⚪ · 31–43 🟠 · ≤30 🔴.</div></div></details>`}`;
}
function selEstr(ctx, id){
  selEst[ctx] = id; const c = evCtx[ctx]; if (!c) return;
  const box = ctx==="t" ? $("termCont") : $("auRes"); if (box) box.innerHTML = htmlTermometro(c.ev, c.tfv, ctx);
}
function verTermTf(t){ termTfSel = t; $("termCont").innerHTML = '<span class="suave">Calculando…</span>'; pintarTermometro(); }
const termVuelo = {};
async function pedirTerm(sym, t){
  const k = sym+"|"+t, c = termCache[k]; if (c && Date.now()-c.t<60000){ ultEv = c.d; return c.d; }
  if (termVuelo[k]) return termVuelo[k];
  termVuelo[k] = fetch(`/api/termometro?simbolo=${encodeURIComponent(sym)}&tf=${t}`).then(r=>r.json()).then(d=>{ if (!d.error){ termCache[k] = {t:Date.now(), d}; ultEv = d; } return d; }).finally(()=>{ delete termVuelo[k]; });
  return termVuelo[k];
}
async function pintarTermometro(){
  const mio = ++termTurno, t = termTfSel || (esSeg(tf) ? "M1" : tf), box = $("termCont"); if (!box) return;
  const d = await pedirTerm(simbolo, t).catch(()=>({error:"Sin conexión con el servidor. Reintenta en unos segundos."})); if (mio !== termTurno) return;
  box.className = ""; box.innerHTML = d.error ? `<div class="suave">${esc(d.error)}</div>` : htmlTermometro(d, t, "t");
}

/* ---- pestañas ---- */
const SG_TABS = [["radar","🎯 Radar"],["audit","🔍 Auditoría"],["calc","🧮 Calculadora"],["seg","📋 Seguimiento"]];
let sgTab = "radar";
function pintarTabs(){
  $("sgTabs").innerHTML = SG_TABS.map(([k,t])=>`<button class="chip ${k===sgTab?"on":""}" data-k="${k}">${t}</button>`).join("");
  $("sgTabs").querySelectorAll(".chip").forEach(b => b.onclick = () => { sgTab = b.dataset.k; cargarSenales(); });
  SG_TABS.forEach(([k]) => $("sg_"+k).style.display = k===sgTab ? "" : "none");
}
function llenarSelectores(){
  if (!$("scMerc").options.length) $("scMerc").innerHTML = Object.keys(mercados).map(m=>`<option>${m}</option>`).join("");
  if (!$("auSel").options.length) $("auSel").innerHTML = Object.entries(mercados).map(([m,l])=>`<optgroup label="${m}">${l.map(a=>`<option value="${a.simbolo}">${esc(a.nombre)} (${a.simbolo})</option>`).join("")}</optgroup>`).join("");
}
function cargarSenales(){
  pintarTabs(); llenarSelectores();
  if (sgTab==="audit"){ if ([...$("auSel").options].some(o=>o.value===simbolo)) $("auSel").value = simbolo; auditar(); }
  if (sgTab==="calc") prepararCalc();
  if (sgTab==="seg") pintarSeg();
}

/* ---- radar ---- */
function filaScan(f){
  const c = f.cumplimiento>=80?"#2ecc8f":f.cumplimiento>=55?"#f5a524":"#8691a8";
  return `<div class="scf" data-s="${f.simbolo}"><div class="r1"><span><b>${f.simbolo.replace("-USD","")}</b> <small class="suave">${esc(f.nombre||"")}</small></span><span><span class="lado ${f.lado}">${f.lado==="compra"?"▲":"▼"} ${f.lado}</span> <b style="color:${c}">${f.cumplimiento.toFixed(0)}%</b></span></div>
  <div class="pbar"><i style="width:${f.cumplimiento}%;background:${c}"></i></div><small class="suave">${esc(f.estrategia)} · Termómetro ${f.temp.toFixed(0)}</small>
  ${(f.falta||[]).map(x=>`<span class="fal">⏳ ${esc(x)}</span>`).join("")}</div>`;
}
let scReint = 0;
async function escanear(auto){
  const m = $("scMerc").value, t = $("scTf").value; if (!auto) scReint = 0;
  $("scEstado").textContent = (auto ? "Completando " : "Escaneando ") + m + "… (la primera vez puede tardar)"; if (!auto) $("scRes").innerHTML = "";
  let d;
  try {
    const ctl = new AbortController(), to = setTimeout(()=>ctl.abort(), 60000);
    const r = await fetch(`/api/scanner?mercado=${encodeURIComponent(m)}&tf=${t}&limite=30`, {signal: ctl.signal}); clearTimeout(to);
    const txt = await r.text();
    try { d = JSON.parse(txt); } catch(_) { d = {error: `El servidor respondió ${r.status} y no devolvió datos (puede estar despertando o tardó demasiado). Pulsa «Escanear» otra vez; lo ya calculado queda guardado.`}; }
  } catch(e) {
    d = {error: e.name==="AbortError" ? "Tardó más de 60 s. Pulsa «Escanear» otra vez: lo ya calculado queda guardado y avanzará más." : "No se pudo contactar con el servidor (¿sin internet o app dormida?). Reintenta en un minuto."};
  }
  if (d.error){ $("scEstado").textContent = d.error; return; }
  $("scEstado").textContent = `${d.calculados} de ${d.total} activos con datos suficientes (${m}, ${t}).` + (d.parcial ? ` Faltan ${d.pendientes} por cargar…` : "");
  const sec = (tit,l)=>`<div class="caja"><h2>${tit} <small>(${l.length})</small></h2>${l.length?l.map(filaScan).join(""):'<div class="suave">Ninguno ahora.</div>'}</div>`;
  $("scRes").innerHTML = sec("🔥 Listos para operar (≥ 80%)", d.listo) + sec("⏳ En radar (55–79%)", d.radar) + sec("❄️ Alejados / descartados (&lt; 55%)", d.lejos.slice(0,15));
  $("scRes").querySelectorAll(".scf").forEach(e => e.onclick = () => { simbolo = e.dataset.s; sgTab = "audit"; llenarSelectores(); if (![...$("auSel").options].some(o=>o.value===simbolo)) $("auSel").insertAdjacentHTML("afterbegin",`<option value="${simbolo}">${simbolo}</option>`); $("auSel").value = simbolo; $("auTf").value = $("scTf").value; cargarSenales(); });
  if (d.parcial && scReint < 4){ scReint++; setTimeout(()=>escanear(true), 1200); }
}
$("scGo").onclick = () => escanear(false);

/* ---- auditoría ---- */
async function auditar(){
  const s = $("auSel").value || simbolo, t = $("auTf").value; $("auRes").innerHTML = '<div class="suave">Calculando…</div>';
  const d = await pedirTerm(s, t).catch(()=>({error:"Sin conexión con el servidor. Reintenta en unos segundos."}));
  if (d.error){ $("auRes").innerHTML = `<div class="suave">${esc(d.error)}</div>`; return; }
  selEst.a = null; $("auRes").innerHTML = htmlTermometro(d, t, "a");
}
$("auSel").onchange = auditar; $("auTf").onchange = auditar;

/* ---- calculadora ---- */
const CID = ["cCap","cMonto","cTipo","cLado","cEnt","cSL","cTP1","cTP2","cTP3","cP1","cP2","cP3","cApal","cPip","cSpr","cCom"];
let calcT = null;
function prepararCalc(){
  const g = LS("calc", null); if (g && !$("cEnt").dataset.ok){ CID.forEach(i => { if (g[i] != null) $(i).value = g[i]; }); }
  $("cEnt").dataset.ok = "1";
  $("sEst").innerHTML = (ultEv?ultEv.estrategias:[]).map(e=>`<option value="${e.winrate.actual}">${esc(e.nombre)} (${e.winrate.actual}%)</option>`).join("") + `<option value="">Manual</option>`;
  calcular();
}
async function calcular(){
  const v = i => parseFloat($(i).value), g = {}; CID.forEach(i => g[i] = $(i).value); GS("calc", g);
  const tps = [1,2,3].map(i => ({precio:v("cTP"+i), pct:v("cP"+i)||0})).filter(t => t.precio);
  if (!(v("cEnt")>0) || !(v("cSL")>0) || !tps.length){ $("cOut").innerHTML = '<div class="suave" style="margin-top:8px">Completa entrada, Stop Loss y al menos un Take Profit.</div>'; return; }
  const d = await post("/api/pnl", {capital:v("cCap"), monto:v("cMonto"), entrada:v("cEnt"), sl:v("cSL"), tps, lado:$("cLado").value, apal:v("cApal")||1, spread_pct:v("cSpr")||0, comision_pct:v("cCom")||0, pip_size:v("cPip")||0});
  if (d.error){ $("cOut").innerHTML = `<div class="msg" style="color:var(--rojo)">${esc(d.error)}</div>`; return; }
  const K = (t,val,sub,c) => `<div class="kpi"><small>${t}</small><b ${c?`class="${c}"`:""}>${val}</b>${sub?`<small>${sub}</small>`:""}</div>`;
  $("cOut").innerHTML = `<div class="kp3">${K("Ganancia neta proyectada","$"+usd(d.ganancia_neta),pct(d.ganancia_pct_cuenta)+" de la cuenta","sube")}${K("Pérdida máxima (SL)","−$"+usd(d.perdida_max),d.perdida_pct_cuenta.toFixed(2)+"% de la cuenta","baja")}${K("Ratio R:R","1 : "+d.rr,"neto de costes 1 : "+d.rr_neto)}${K("Win rate mínimo",d.winrate_min+"%","para no perder dinero (1/(1+R:R))")}${K("Exposición",`$${usd(d.nominal)}`,d.unidades+" unid.")}${K("Valor del pip/punto","$"+(d.valor_pip??"--"),d.sl_pips?`SL = ${d.sl_pips} pips`:"")}</div>
  ${d.alerta?`<div class="msg" style="color:var(--ambar)">⚠️ ${d.alerta}</div>`:""}${d.liquidacion_pct?`<div class="nota">Con ${$("cApal").value}× una variación de ~${d.liquidacion_pct}% en contra liquida la posición (aprox.; depende del bróker).</div>`:""}
  <table class="tb" style="margin-top:8px"><tr><th>TP</th><th>Precio</th><th>Parte</th><th>R:R</th><th>Ganancia</th></tr>${d.tps.map(t=>`<tr><td>TP${t.tp}</td><td>${fmt(t.precio)}</td><td>${t.parte}%</td><td>${t.rr}</td><td class="sube">$${usd(t.ganancia)}</td></tr>`).join("")}</table>
  <div class="nota">Costes estimados (spread + comisión de entrada y salida): $${usd(d.costes)}.</div>`;
  window._rr = d.rr_neto; window._rie = d.riesgo_cuenta_pct; $("sRie").value = Math.round(d.riesgo_cuenta_pct*100)/100;
}
CID.forEach(i => $(i).addEventListener("input", () => { clearTimeout(calcT); calcT = setTimeout(calcular, 250); }));
$("cTipo").onchange = () => { const o = $("cTipo").selectedOptions[0]; $("cPip").value = o.value; calcular(); };
$("cAuto").onclick = async () => {
  $("cMsg").textContent = "Leyendo señal de " + simbolo + "…"; const d = await pedirTerm(simbolo, esSeg(tf)?"M1":tf);
  if (d.error){ $("cMsg").textContent = d.error; return; }
  const p = d.precio, a = d.atr, s = d.global.temp >= 50 ? 1 : -1, dp = p>=100?2:p>=1?4:6, R = x => +(x).toFixed(dp);
  $("cLado").value = s>0 ? "compra" : "venta"; $("cEnt").value = R(p); $("cSL").value = R(p - s*1.5*a);
  $("cTP1").value = R(p + s*1.5*a); $("cTP2").value = R(p + s*3*a); $("cTP3").value = R(p + s*4.5*a);
  $("cMsg").textContent = `Niveles por ATR: SL 1.5×ATR, TP a 1R / 2R / 3R. Dirección según el termómetro (${d.global.temp.toFixed(0)}). Edítalos a tu criterio.`; calcular();
};
$("sEst").onchange = () => { if ($("sEst").value) $("sWR").value = $("sEst").value; };
function svgCurvas(d, cap){
  const W=320,H=170,P=26, n=d.p50.length-1, all=[...d.p10,...d.p90,cap], mn=Math.min(...all), mx=Math.max(...all);
  const X=i=>P+i*(W-P-6)/n, Y=v=>H-18-(v-mn)*(H-30)/((mx-mn)||1), L=(a,c)=>`<polyline fill="none" stroke="${c}" stroke-width="2" points="${a.map((v,i)=>X(i).toFixed(1)+","+Y(v).toFixed(1)).join(" ")}"/>`;
  return `<svg viewBox="0 0 ${W} ${H}" style="width:100%;margin-top:8px"><line x1="${P}" x2="${W-6}" y1="${Y(cap)}" y2="${Y(cap)}" stroke="#8691a8" stroke-dasharray="4 3"/>${L(d.p10,"#ef5b6b")}${L(d.p90,"#2ecc8f")}${L(d.p50,"#f5a524")}<text x="${P}" y="12" font-size="10" fill="#8691a8">$${usd(mx)}</text><text x="${P}" y="${H-4}" font-size="10" fill="#8691a8">$${usd(mn)} · 0 → ${n} operaciones</text></svg>`;
}
$("sGo").onclick = async () => {
  const cap = parseFloat($("cCap").value), rr = window._rr;
  if (!(rr>0)){ $("sOut").innerHTML = '<div class="msg">Primero completa la calculadora para obtener el R:R.</div>'; return; }
  const d = await post("/api/simular", {capital:cap, winrate:parseFloat($("sWR").value), rr, riesgo:parseFloat($("sRie").value), n:parseInt($("sN").value)});
  if (d.error){ $("sOut").innerHTML = `<div class="msg">${esc(d.error)}</div>`; return; }
  $("sOut").innerHTML = svgCurvas(d, cap) + `<div class="nota"><span style="color:#2ecc8f">▬ P90</span> · <span style="color:#f5a524">▬ mediana</span> · <span style="color:#ef5b6b">▬ P10</span></div><div class="kp3"><div class="kpi"><small>Esperanza matemática</small><b class="${cls(d.esperanza_R)}">${d.esperanza_R>=0?"+":""}${d.esperanza_R} R</b><small>≈ $${usd(d.esperanza_usd)} por operación</small></div><div class="kpi"><small>Probabilidad de terminar en pérdida</small><b>${d.prob_perdida}%</b></div><div class="kpi"><small>Drawdown máx. mediano</small><b>${d.dd_mediano}%</b></div><div class="kpi"><small>Drawdown máx. (peor 10%)</small><b>${d.dd_p90}%</b></div></div>`;
};

/* ---- seguimiento ---- */
async function pintarSeg(){
  const cer = sim.cerradas || [], ab = sim.abiertas || [];
  const m = await post("/api/metricas", {cerradas:cer}).catch(()=>({n:0}));
  const K = (t,v,c)=>`<div class="kpi"><small>${t}</small><b ${c?`class="${c}"`:""}>${v}</b></div>`;
  $("segOut").innerHTML = m.n ? `<div class="kp3">${K("Operaciones cerradas",m.n)}${K("Win rate",m.winrate+"%")}${K("Profit Factor",m.profit_factor??"∞")}${K("Expectancy / operación","$"+usd(m.expectancy),cls(m.expectancy))}${K("Resultado neto","$"+usd(m.neto),cls(m.neto))}${K("Drawdown máximo","−$"+usd(m.dd_max),"baja")}</div>` : '<div class="suave">Aún no hay operaciones cerradas en la cuenta demo.</div>';
  $("segOut").innerHTML += `<h2 style="margin:14px 0 6px">Abiertas (${ab.length})</h2>` + (ab.length ? ab.map(p=>`<div class="ru"><span><b>${esc(p.simbolo)}</b> ${p.dir==="buy"||p.dir==="compra"?"▲":"▼"}<small class="suave">entrada ${fmt(p.entrada)} · SL ${p.stop?fmt(p.stop):"—"} · TP ${p.objetivo?fmt(p.objetivo):"—"}</small></span><b>$${usd(p.monto)}</b></div>`).join("") : '<div class="suave">Ninguna.</div>')
   + `<h2 style="margin:14px 0 6px">Últimas cerradas</h2>` + (cer.slice(0,10).map(p=>`<div class="ru"><span><b>${esc(p.simbolo)}</b><small class="suave">${esc(p.motivo||"")}</small></span><b class="${cls(p.pnl)}">${p.pnl>=0?"+":"−"}$${usd(Math.abs(p.pnl))}</b></div>`).join("") || '<div class="suave">—</div>')
   + `<div style="margin-top:10px"><button class="mini" onclick="ir('demo')">Operar en demo →</button></div>`;
}

/* ---- enganches con la app existente ---- */
document.querySelector('#nav button[data-v="senales"]').onclick = () => ir("senales");
const _irOrig = ir;
ir = function(v, sym){ if (v !== "senales") $("v_senales").style.display = "none"; try { _irOrig(v, sym); } catch(e){ console.error(e); } if (v === "grafico") pintarTermometro(); if (v === "senales"){ vista = v; ["inicio","grafico","visor","demo","eco","noticias","alertas"].forEach(k=>$("v_"+k).style.display="none"); $("v_senales").style.display = ""; document.querySelectorAll("#nav button").forEach(b=>b.classList.toggle("on", b.dataset.v==="senales")); detenerVivo(); cargarSenales(); } };
const _cargarOrig = cargar;
cargar = async function(){ try { await _cargarOrig(); } finally { if (vista === "grafico") pintarTermometro(); } };
const _cambiarOrig = cambiarActivo;
cambiarActivo = function(s){ _cambiarOrig(s); termTurno++; termTfSel = null; if ($("termCont")) $("termCont").innerHTML = '<span class="suave">Calculando…</span>'; };
