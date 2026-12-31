
const $ = id => document.getElementById(id);
const CLARO = document.documentElement.classList.contains("claro");
const C_SUBE = CLARO ? "#15803D" : "#2ecc8f", C_BAJA = CLARO ? "#DC2626" : "#ef5b6b", C_BORDE = CLARO ? "#D9DDE6" : "#222a3a";
$("btnTema").textContent = CLARO ? "🌙 Original" : "🚦 Semáforo";
$("btnTema").onclick = () => { try { localStorage.setItem("tema", CLARO ? "original" : "claro"); } catch(e){} location.reload(); };
const LS = (k,def) => { try { const v = JSON.parse(localStorage.getItem(k)); return v == null ? def : v; } catch(e){ return def; } };
const GS = (k,v) => localStorage.setItem(k, JSON.stringify(v));
const TFS = ["5s","10s","15s","30s","M1","M2","M5","M15","M30","H1","H4","D1","S1","MES"];
const TF_ETIQ = {S1:"1 sem", MES:"1 mes"};
const esSeg = t => /^\d+s$/.test(t);
const TIPOS = [["velas","Velas"],["ha","Heikin Ashi"],["linea","Línea"],["area","Área"]];
const INDS = [["ema","EMA 20"],["sma","SMA 50"],["bb","Bollinger"],["ichi","Ichimoku"],["vol","Volumen"],["rsi","RSI"],["macd","MACD"],["est","Estocástico"],["atr","ATR"],["adx","ADX"]];
const SUBS = ["rsi","macd","est","atr","adx"];

const TZ = -new Date().getTimezoneOffset()*60;
let mercados = {}, simbolo = "BTC-USD", vista = "inicio";
const prefs = LS("prefs", {});
let tf = TFS.includes(prefs.tf) ? prefs.tf : "M5";
let tipo = TIPOS.some(t => t[0] === prefs.tipo) ? prefs.tipo : "velas";
let ind = Object.assign({ema:true,sma:false,bb:false,ichi:false,vol:false,rsi:false,macd:false,est:false,atr:false,adx:false}, prefs.ind || {});
const guardarPrefs = () => GS("prefs", {tf, tipo, ind, mapaTipo, mapaPeriodo, mvSeg});

let chart, serie, sEma, sSma, sBbU, sBbM, sBbL, sVol, sIT, sIK, sIA, sIB;
let velas = [], mapaT = {}, analisis = null, ultimaClave = "";
let lineasNiv = [], lineasH = [], lineasT = [], subs = {}, bloqueo = false, herr = null, pendiente = null;
const fmt = n => n == null ? "--" : Math.abs(n) >= 100 ? n.toLocaleString("es-CO",{maximumFractionDigits:2}) : n.toLocaleString("es-CO",{maximumFractionDigits:5});
const usd = n => (n==null||isNaN(n)) ? "--" : n.toLocaleString("es-CO",{minimumFractionDigits:2,maximumFractionDigits:2});
const pct = n => n == null ? "--" : (n>=0?"+":"") + n.toFixed(2) + "%";
const compacto = n => n>=1e6 ? (n/1e6).toFixed(2)+"M" : n>=1e3 ? (n/1e3).toFixed(1)+"K" : String(Math.round(n));
const cls = n => n >= 0 ? "sube" : "baja";

let alertas = LS("alertas", []), favs = LS("fav", []), sim = LS("sim", {saldo:10000, abiertas:[], cerradas:[]});
let senales = LS("senales", []), tg = LS("tg", {token:"", chat:"", senales:false}), ultimosPx = {};

/* ---------- Telegram ---------- */
async function enviarTG(texto){
  if (!tg.token || !tg.chat) return false;
  try { const r = await fetch(`https://api.telegram.org/bot${tg.token}/sendMessage?chat_id=${encodeURIComponent(tg.chat)}&text=${encodeURIComponent(texto)}`);
    return (await r.json()).ok === true; } catch(e){ return false; }
}
function msgTG(t){ $("tgMsg").textContent = t; }
$("tgToken").value = tg.token; $("tgChat").value = tg.chat; $("tgSenales").checked = !!tg.senales;
$("tgGuardar").onclick = () => { tg = {token:$("tgToken").value.trim(), chat:$("tgChat").value.trim(), senales:$("tgSenales").checked}; GS("tg", tg); msgTG("Guardado."); };
$("tgProbar").onclick = async () => { $("tgGuardar").click(); msgTG("Enviando…"); msgTG(await enviarTG("✅ Prueba de tu Panel de Mercados") ? "Mensaje enviado. Revisa Telegram." : "No se pudo enviar. Revisa el token y el ID de chat."); };
$("tgDetectar").onclick = async () => {
  const t = $("tgToken").value.trim(); if (!t){ msgTG("Pega primero el token."); return; }
  try { const r = await (await fetch(`https://api.telegram.org/bot${t}/getUpdates`)).json();
    const u = (r.result||[]).reverse().find(x => x.message || x.channel_post); const ch = u && (u.message || u.channel_post).chat;
    if (ch){ $("tgChat").value = ch.id; msgTG("Chat detectado: " + (ch.first_name || ch.title || ch.id) + ". Toca Guardar."); }
    else msgTG("No hay mensajes todavía. Escríbele algo a tu bot en Telegram y toca de nuevo.");
  } catch(e){ msgTG("No pude conectar. Revisa el token."); }
};

/* ---------- noticias ---------- */
let nDatos = null;
const esc = s => String(s).replace(/[&<>"']/g, c => "&#" + c.charCodeAt(0) + ";");
async function cargarNoticias(){
  try { const r = await fetch("/api/noticias"); if (!r.ok) throw 0; nDatos = await r.json(); pintarNoticias(); }
  catch(e){ $("nEstado").textContent = "Sin conexión con las noticias. Se reintentará en un minuto."; }
}
function pintarNoticias(){
  if (!nDatos) return;
  const c = $("nCat").value;
  if (nDatos.pendientes && vista==="noticias") setTimeout(cargarNoticias, 4000);
  $("nEstado").textContent = (nDatos.pendientes ? "Traduciendo… " : "") + (nDatos.sin_traductor ? "Traductor no disponible, se muestra el original. " : "") + "Actualizado " + new Date(nDatos.actualizado*1000).toLocaleTimeString("es-CO") + (nDatos.fallidas.length ? ". Sin respuesta: " + nDatos.fallidas.join(", ") : "");
  $("nLista").innerHTML = nDatos.noticias.filter(n => !c || n.cat===c).map(n =>
    `<div style="padding:10px 0;border-bottom:1px solid var(--borde)"><div class="suave">${esc(n.fuente)}${n.pago ? " (de pago)" : ""}, ${n.t ? new Date(n.t*1000).toLocaleString("es-CO",{dateStyle:"short",timeStyle:"short"}) : "sin hora"}</div>
    <a href="${esc(n.url)}" target="_blank" rel="noopener" style="color:inherit;font-weight:600">${esc(n.titulo)}</a><div class="suave">${esc(n.resumen)}</div></div>`).join("") || '<div class="suave">No hay noticias en esta categoría.</div>';
}
$("nCat").onchange = () => pintarNoticias();
setInterval(() => { if (vista==="noticias") cargarNoticias(); }, 60000);

/* ---------- aviso de datos guardados ---------- */
const avisoHist = document.createElement("div");
avisoHist.style.cssText = "display:none;position:fixed;left:0;right:0;top:0;z-index:99;padding:6px;text-align:center;font-size:12px;background:#f5a524;color:#000";
document.body.appendChild(avisoHist);
setInterval(async () => {
  try { const e = await (await fetch("/api/estado")).json();
    avisoHist.style.display = e.respaldo ? "block" : "none";
    if (e.respaldo) avisoHist.textContent = `Sin datos en vivo en ${e.respaldo} activos: se usa histórico guardado (último dato más antiguo: ${new Date(e.hasta*1000).toLocaleDateString("es-CO")}).`;
  } catch(_){}
}, 15000);

/* ---------- navegación ---------- */
function ir(v, sym){
  vista = v;
  ["inicio","grafico","visor","demo","eco","noticias","alertas"].forEach(k => $("v_"+k).style.display = k===v ? "" : "none");
  document.querySelectorAll("#nav button").forEach(b => b.classList.toggle("on", b.dataset.v===v));
  window.scrollTo(0,0);
  if (v!=="grafico") detenerVivo();
  if (v==="inicio") cargarInicio();
  if (v==="grafico"){ asegurarGrafico(); if (sym) abrir(sym); else if (!$("activo").options.length) elegirMercado(Object.keys(mercados)[2] || Object.keys(mercados)[0]); else cargar(); }
  if (v==="visor") cargarVisor();
  if (v==="noticias") cargarNoticias();
  if (v==="demo") renderDemo();
  if (v==="eco"){ chipsEco(); mostrarEco(); }
  if (v==="alertas"){ listarAlertas(); listarImportados(); pintarBroker(); }
}
function abrir(sym){
  if (!$("activo").options.length){ const m = Object.keys(mercados)[0]; $("activo").innerHTML = mercados[m].map(a=>`<option value="${a.simbolo}">${a.nombre}</option>`).join(""); }
  if (![...$("activo").options].some(o => o.value===sym)){ const o = document.createElement("option"); o.value = sym; o.textContent = sym; $("activo").appendChild(o); }
  $("activo").value = sym; document.querySelectorAll(".pill").forEach(p => p.classList.remove("on")); cambiarActivo(sym);
}

/* ---------- favoritos ---------- */
function pintarEstrella(){ $("btnFav").textContent = favs.includes(simbolo) ? "★" : "☆"; }
$("btnFav").onclick = () => { favs = favs.includes(simbolo) ? favs.filter(f=>f!==simbolo) : [...favs, simbolo]; GS("fav", favs); pintarEstrella(); };
async function pintarFavs(){
  $("cajaFavs").style.display = favs.length ? "" : "none"; if (!favs.length) return;
  try { const q = await (await fetch("/api/cotizaciones?simbolos="+encodeURIComponent(favs.join(",")))).json();
    $("favs").innerHTML = favs.map(f=>`<div class="mv" data-t="${f}"><b>${f.replace("-USD","")}</b><span>${fmt(q[f]&&q[f].precio)} <span class="${cls(q[f]&&q[f].cambio||0)}">${pct(q[f]&&q[f].cambio)}</span></span></div>`).join("");
    $("favs").querySelectorAll(".mv").forEach(e => e.onclick = () => ir("grafico", e.dataset.t)); } catch(e){}
}

/* ---------- alertas ---------- */
function pitar(){ try{const c=new AudioContext(),o=c.createOscillator();o.connect(c.destination);o.frequency.value=880;o.start();setTimeout(()=>{o.stop();c.close()},600);}catch(e){} }
function dibujarAlertas(){
  $("alertas").innerHTML = alertas.filter(a=>a.simbolo===simbolo).map(a=>
    `<div class="alerta"><span>${fmt(a.precio)}</span><button onclick="quitarAlerta(${alertas.indexOf(a)})">Quitar</button></div>`).join("") || '<div class="suave">Sin alertas para este activo.</div>';
}
function listarAlertas(){
  $("listaAlertas").innerHTML = alertas.length ? alertas.map((a,i)=>`<div class="alerta"><span><b>${a.simbolo}</b> · ${fmt(a.precio)}</span><button onclick="quitarAlerta(${i})">Quitar</button></div>`).join("") : '<div class="suave">No tienes alertas todavía.</div>';
}
window.quitarAlerta = i => { alertas.splice(i,1); GS("alertas", alertas); dibujarAlertas(); listarAlertas(); };
$("aAgregar").onclick = () => {
  const p = parseFloat($("aPrecio").value); if (isNaN(p)) return;
  if (analisis) ultimosPx[simbolo] = analisis.precio;
  alertas.push({simbolo, precio:p}); GS("alertas", alertas); $("aPrecio").value = ""; dibujarAlertas();
};

/* ---------- simulador demo ---------- */
const precioDe = s => ultimosPx[s];
const pnlPos = (p, px) => px == null ? 0 : p.dir * p.monto * (px / p.entrada - 1);
function guardarSim(){ GS("sim", sim); }
function abrirPos(dir){
  const px = precioDe(simbolo), monto = parseFloat($("simMonto").value), stop = parseFloat($("simStop").value), obj = parseFloat($("simObj").value);
  const m = t => $("simMsg").textContent = t;
  if (px == null) return m("Espera a que cargue el precio.");
  if (!(monto > 0)) return m("Escribe un monto mayor a 0.");
  if (monto > sim.saldo) return m("No tienes saldo suficiente en la cuenta demo.");
  if (!isNaN(stop) && (dir>0 ? stop >= px : stop <= px)) return m("El stop debe quedar del lado de la pérdida.");
  if (!isNaN(obj) && (dir>0 ? obj <= px : obj >= px)) return m("El objetivo debe quedar del lado de la ganancia.");
  sim.saldo -= monto;
  sim.abiertas.push({id:Date.now(), simbolo, dir, monto, entrada:px, stop:isNaN(stop)?null:stop, objetivo:isNaN(obj)?null:obj, t:Date.now()});
  guardarSim(); m(`${dir>0?"Compra":"Venta"} demo abierta en ${fmt(px)}.`); pintarSaldoSim();
}
function cerrarPos(id, px, motivo){
  const i = sim.abiertas.findIndex(p=>p.id===id); if (i<0) return;
  const p = sim.abiertas.splice(i,1)[0]; if (px == null) px = precioDe(p.simbolo) ?? p.entrada;
  const pnl = pnlPos(p, px); sim.saldo += p.monto + pnl;
  sim.cerradas.unshift(Object.assign({}, p, {salida:px, pnl, motivo, tc:Date.now()})); sim.cerradas = sim.cerradas.slice(0,100);
  guardarSim();
  enviarTG(`${pnl>=0?"✅":"❌"} Demo cerrada (${motivo}): ${p.dir>0?"Compra":"Venta"} ${p.simbolo}\nEntrada ${fmt(p.entrada)} → Salida ${fmt(px)}\nResultado ${pnl>=0?"+":""}${usd(pnl)}`);
}
window.cerrarManual = id => { cerrarPos(id, null, "manual"); renderDemo(); };
function pintarSaldoSim(){ $("simSaldo").textContent = `Saldo libre: ${usd(sim.saldo)} · Posiciones abiertas: ${sim.abiertas.length}`; }
function renderDemo(){
  pintarSaldoSim();
  const flot = sim.abiertas.reduce((a,p)=>a+pnlPos(p,precioDe(p.simbolo)),0), enuso = sim.abiertas.reduce((a,p)=>a+p.monto,0);
  const cerr = sim.cerradas, tot = cerr.reduce((a,p)=>a+p.pnl,0), gan = cerr.filter(p=>p.pnl>0).length;
  $("simKpis").innerHTML = [["Saldo libre",usd(sim.saldo),""],["Valor total",usd(sim.saldo+enuso+flot),""],["Resultado abiertas",(flot>=0?"+":"")+usd(flot),cls(flot)],
    ["Resultado cerradas",(tot>=0?"+":"")+usd(tot),cls(tot)],["Operaciones",String(cerr.length),""],["Aciertos",cerr.length?Math.round(gan/cerr.length*100)+"%":"--",""]]
    .map(([a,b,c])=>`<div class="kpi"><small>${a}</small><b class="${c}">${b}</b></div>`).join("");
  $("simAbiertas").innerHTML = sim.abiertas.length ? sim.abiertas.map(p=>{ const px = precioDe(p.simbolo), pn = pnlPos(p,px);
    return `<div class="pos"><div class="l"><b>${p.dir>0?"▲ Compra":"▼ Venta"} ${p.simbolo.replace("-USD","")}</b><span class="${cls(pn)}">${pn>=0?"+":""}${usd(pn)}</span></div>
    <div class="suave">Monto ${usd(p.monto)} · Entrada ${fmt(p.entrada)} · Ahora ${fmt(px)}${p.stop?` · Stop ${fmt(p.stop)}`:""}${p.objetivo?` · Obj. ${fmt(p.objetivo)}`:""}</div>
    <div style="margin-top:6px"><button onclick="cerrarManual(${p.id})">Cerrar ahora</button></div></div>`; }).join("") : '<div class="suave">No tienes posiciones abiertas. Abre una desde la vista Gráfico.</div>';
  $("simCerradas").innerHTML = cerr.length ? cerr.slice(0,15).map(p=>`<div class="alerta"><span>${p.dir>0?"▲":"▼"} <b>${p.simbolo.replace("-USD","")}</b> <span class="suave">${fmt(p.entrada)} → ${fmt(p.salida)} · ${p.motivo}</span></span><b class="${cls(p.pnl)}">${p.pnl>=0?"+":""}${usd(p.pnl)}</b></div>`).join("") : '<div class="suave">Todavía no hay operaciones cerradas.</div>';
  renderSenales();
}
$("simBuy").onclick = () => abrirPos(1); $("simSell").onclick = () => abrirPos(-1);
$("simSug").onclick = () => { const s = analisis && analisis.decision; if (s && s.stop){ $("simStop").value = +s.stop.toPrecision(7); $("simObj").value = +s.objetivo.toPrecision(7); $("simMsg").textContent = "Stop y objetivo de la señal cargados."; } else $("simMsg").textContent = "Ahora no hay una señal con stop y objetivo."; };
$("simReset").onclick = () => { if (confirm("¿Reiniciar la cuenta demo a 10.000?")){ sim = {saldo:10000, abiertas:[], cerradas:[]}; guardarSim(); renderDemo(); } };

/* ---------- historial de señales ---------- */
function registrarSenal(d, tfApi){
  const s = d.decision; if (s.senal==="ESPERAR" || !s.stop) return;
  const ult = [...senales].reverse().find(x => x.simbolo===simbolo && x.tf===tfApi);
  if (ult && ult.senal===s.senal && (ult.estado==="abierta" || Date.now()-ult.t < 30*60*1000)) return;
  const n = {id:Date.now(), simbolo, tf:tfApi, senal:s.senal, precio:d.precio, stop:s.stop, objetivo:s.objetivo, t:Date.now(), estado:"abierta"};
  senales.push(n); senales = senales.slice(-300); GS("senales", senales);
  if (tg.senales) enviarTG(`📈 Señal ${s.senal} en ${simbolo} (${tfApi})\nPrecio ${fmt(d.precio)}\nStop ${fmt(s.stop)} · Objetivo ${fmt(s.objetivo)}`);
}
function renderSenales(){
  const ac = senales.filter(x=>x.estado==="acierto").length, fa = senales.filter(x=>x.estado==="fallo").length, ab = senales.filter(x=>x.estado==="abierta").length;
  $("sigKpis").innerHTML = [["Aciertos",String(ac),"sube"],["Fallos",String(fa),"baja"],["Abiertas",String(ab),""],["% de acierto",ac+fa?Math.round(ac/(ac+fa)*100)+"%":"--",""]]
    .map(([a,b,c])=>`<div class="kpi"><small>${a}</small><b class="${c}">${b}</b></div>`).join("");
  $("sigLista").innerHTML = senales.length ? [...senales].reverse().slice(0,20).map(x=>`<div class="alerta"><span><b class="${x.senal==="COMPRAR"?"sube":"baja"}">${x.senal}</b> ${x.simbolo.replace("-USD","")} <span class="suave">${x.tf} · ${fmt(x.precio)}</span></span><span class="${x.estado==="acierto"?"sube":x.estado==="fallo"?"baja":"suave"}">${x.estado}</span></div>`).join("") : '<div class="suave">Aún no hay señales registradas.</div>';
}
$("sigReset").onclick = () => { if (confirm("¿Borrar el historial de señales?")){ senales = []; GS("senales", senales); renderSenales(); } };

/* ---------- vigilancia de precios (alertas, demo, señales) ---------- */
async function vigilar(){
  const syms = new Set([...alertas.map(a=>a.simbolo), ...sim.abiertas.map(p=>p.simbolo), ...senales.filter(s=>s.estado==="abierta").map(s=>s.simbolo)]);
  if (!syms.size) return;
  let px; try { px = await (await fetch("/api/precios?simbolos="+encodeURIComponent([...syms].slice(0,20).join(",")))).json(); } catch(e){ return; }
  const antes = Object.assign({}, ultimosPx);
  Object.keys(px).forEach(k => { if (px[k]!=null && !(esSeg(tf) && k===simbolo && vista==="grafico")) ultimosPx[k] = px[k]; });
  alertas = alertas.filter(a => {
    const p = ultimosPx[a.simbolo], q = antes[a.simbolo]; if (p==null || q==null) return true;
    const cruzo = (q < a.precio && p >= a.precio) || (q > a.precio && p <= a.precio);
    if (cruzo){ pitar(); enviarTG(`🔔 ${a.simbolo} cruzó ${fmt(a.precio)} (precio ${fmt(p)})`); alert(`${a.simbolo} cruzó ${fmt(a.precio)}`); return false; }
    return true;
  });
  GS("alertas", alertas);
  [...sim.abiertas].forEach(p => { const x = ultimosPx[p.simbolo]; if (x==null) return;
    if (p.stop && (p.dir>0 ? x<=p.stop : x>=p.stop)) cerrarPos(p.id, x, "stop");
    else if (p.objetivo && (p.dir>0 ? x>=p.objetivo : x<=p.objetivo)) cerrarPos(p.id, x, "objetivo"); });
  senales.forEach(sg => { if (sg.estado!=="abierta") return; const x = ultimosPx[sg.simbolo]; if (x==null) return; const l = sg.senal==="COMPRAR";
    if (l ? x>=sg.objetivo : x<=sg.objetivo) sg.estado = "acierto";
    else if (l ? x<=sg.stop : x>=sg.stop) sg.estado = "fallo";
    else if (Date.now()-sg.t > 24*3600*1000) sg.estado = "vencida"; });
  GS("senales", senales);
  dibujarAlertas(); if (vista==="alertas") listarAlertas(); if (vista==="demo") renderDemo(); pintarSaldoSim();
}

/* ---------- indicadores ---------- */
function sma(c,n){ const r=Array(c.length).fill(null); let s=0; for (let i=0;i<c.length;i++){ s+=c[i]; if (i>=n) s-=c[i-n]; if (i>=n-1) r[i]=s/n; } return r; }
function emaFull(c,n){ const k=2/(n+1), r=[]; let p=null; for (const v of c){ p = p===null ? v : v*k+p*(1-k); r.push(p); } return r; }
function ema(c,n){ return emaFull(c,n).map((v,i)=>i>=n-1?v:null); }
function bollinger(c,n=20,m=2){ const mid=sma(c,n), up=[], lo=[];
  for (let i=0;i<c.length;i++){ if (mid[i]===null){ up.push(null); lo.push(null); continue; }
    let q=0; for (let j=i-n+1;j<=i;j++) q+=(c[j]-mid[i])**2; const d=Math.sqrt(q/n); up.push(mid[i]+m*d); lo.push(mid[i]-m*d); }
  return {mid,up,lo}; }
function rsi(c,n=14){ const r=Array(c.length).fill(null); if (c.length<=n) return r;
  let g=0,p=0; for (let i=1;i<=n;i++){ const d=c[i]-c[i-1]; if (d>=0) g+=d; else p-=d; } g/=n; p/=n; r[n]=p===0?100:100-100/(1+g/p);
  for (let i=n+1;i<c.length;i++){ const d=c[i]-c[i-1]; g=(g*(n-1)+Math.max(d,0))/n; p=(p*(n-1)+Math.max(-d,0))/n; r[i]=p===0?100:100-100/(1+g/p); }
  return r; }
function macd(c){ const e12=emaFull(c,12), e26=emaFull(c,26), m=e12.map((v,i)=>v-e26[i]), s=emaFull(m,9);
  return {m:m.map((v,i)=>i>=25?v:null), s:s.map((v,i)=>i>=33?v:null), h:m.map((v,i)=>i>=33?v-s[i]:null)}; }
function estocastico(v,n=14,d=3){ const k=v.map((x,i)=>{ if (i<n-1) return null; let hh=-Infinity,ll=Infinity;
    for (let j=i-n+1;j<=i;j++){ hh=Math.max(hh,v[j].high); ll=Math.min(ll,v[j].low); } return hh===ll?50:(x.close-ll)/(hh-ll)*100; });
  const dd=Array(v.length).fill(null); for (let i=0;i<v.length;i++){ if (i<n-1+d-1) continue; let s=0; for (let j=i-d+1;j<=i;j++) s+=k[j]; dd[i]=s/d; }
  return {k,d:dd}; }
function atrS(v,n=14){ const r=Array(v.length).fill(null); if (v.length<=n) return r;
  const tr=v.map((x,i)=>i===0?x.high-x.low:Math.max(x.high-x.low,Math.abs(x.high-v[i-1].close),Math.abs(x.low-v[i-1].close)));
  let a=tr.slice(1,n+1).reduce((s,x)=>s+x,0)/n; r[n]=a; for (let i=n+1;i<v.length;i++){ a=(a*(n-1)+tr[i])/n; r[i]=a; } return r; }
function adxS(v,n=14){ const L=v.length, P=Array(L).fill(null), M=Array(L).fill(null), A=Array(L).fill(null); if (L<2*n+1) return {A,P,M};
  const tr=[0], pd=[0], md=[0];
  for (let i=1;i<L;i++){ const up=v[i].high-v[i-1].high, dn=v[i-1].low-v[i].low; pd.push(up>dn&&up>0?up:0); md.push(dn>up&&dn>0?dn:0);
    tr.push(Math.max(v[i].high-v[i].low,Math.abs(v[i].high-v[i-1].close),Math.abs(v[i].low-v[i-1].close))); }
  let st=0, sp=0, sm=0; for (let i=1;i<=n;i++){ st+=tr[i]; sp+=pd[i]; sm+=md[i]; }
  const dx=Array(L).fill(null);
  const calc = i => { P[i]=st===0?0:100*sp/st; M[i]=st===0?0:100*sm/st; const t=P[i]+M[i]; dx[i]=t===0?0:100*Math.abs(P[i]-M[i])/t; };
  calc(n); for (let i=n+1;i<L;i++){ st=st-st/n+tr[i]; sp=sp-sp/n+pd[i]; sm=sm-sm/n+md[i]; calc(i); }
  let a=0; for (let i=n;i<2*n;i++) a+=dx[i]; a/=n; A[2*n-1]=a; for (let i=2*n;i<L;i++){ a=(a*(n-1)+dx[i])/n; A[i]=a; }
  return {A,P,M}; }
function ichimoku(v){ const n=v.length; const med=(i,p)=>{ if (i<p-1) return null; let hh=-Infinity,ll=Infinity; for (let j=i-p+1;j<=i;j++){ hh=Math.max(hh,v[j].high); ll=Math.min(ll,v[j].low); } return (hh+ll)/2; };
  const ten=[], kij=[], sa=[], sb=[];
  for (let i=0;i<n;i++){ ten.push(med(i,9)); kij.push(med(i,26)); sa.push(ten[i]!=null&&kij[i]!=null?(ten[i]+kij[i])/2:null); sb.push(med(i,52)); }
  return {ten,kij,sa,sb}; }
function heikin(v){ const r=[]; let po=null,pc=null;
  for (const x of v){ const c=(x.open+x.high+x.low+x.close)/4, o=po===null?(x.open+x.close)/2:(po+pc)/2;
    r.push({time:x.time,open:o,high:Math.max(x.high,o,c),low:Math.min(x.low,o,c),close:c}); po=o; pc=c; } return r; }
const lin = vals => velas.map((v,i)=>vals[i]==null?{time:v.time}:{time:v.time,value:vals[i]});
function linDesp(vals, k){ const n = velas.length; if (n<2) return []; const dt = velas[n-1].time - velas[n-2].time, out = [];
  vals.forEach((x,i) => { if (x==null) return; const j = i+k; out.push({time: j<n ? velas[j].time : velas[n-1].time + (j-n+1)*dt, value:x}); }); return out; }

/* ---------- gráfico principal ---------- */
function opciones(extra){ return Object.assign({
  layout:{background:{color:"transparent"},textColor:CLARO?"#475069":"#8691a8"},
  grid:{vertLines:{color:CLARO?"#E5E8EF":"#182030"},horzLines:{color:CLARO?"#E5E8EF":"#182030"}},
  timeScale:{timeVisible:true,borderColor:C_BORDE,rightOffset:4},
  rightPriceScale:{borderColor:C_BORDE,minimumWidth:70},
  crosshair:{mode:0}, autoSize:true }, extra||{}); }
function crearSerie(){
  lineasNiv = []; lineasH = [];
  if (serie) chart.removeSeries(serie);
  if (tipo==="linea") serie = chart.addLineSeries({color:"#5b9dff",lineWidth:2});
  else if (tipo==="area") serie = chart.addAreaSeries({lineColor:"#5b9dff",topColor:"rgba(91,157,255,.35)",bottomColor:"rgba(91,157,255,0)",lineWidth:2});
  else serie = chart.addCandlestickSeries({upColor:C_SUBE,downColor:C_BAJA,borderVisible:false,wickUpColor:C_SUBE,wickDownColor:C_BAJA});
}
function asegurarGrafico(){
  if (chart) return;
  chart = LightweightCharts.createChart($("grafico"), opciones());
  const o = c => ({color:c,lineWidth:1,priceLineVisible:false,lastValueVisible:false,crosshairMarkerVisible:false});
  sVol = chart.addHistogramSeries({priceFormat:{type:"volume"},priceScaleId:"vol",priceLineVisible:false,lastValueVisible:false});
  chart.priceScale("vol").applyOptions({scaleMargins:{top:0.82,bottom:0}});
  sEma = chart.addLineSeries(o("#f5a524")); sSma = chart.addLineSeries(o("#b48cff"));
  sBbU = chart.addLineSeries(o("#5b9dff")); sBbM = chart.addLineSeries(Object.assign(o("#5b9dff"),{lineStyle:2})); sBbL = chart.addLineSeries(o("#5b9dff"));
  sIT = chart.addLineSeries(o("#2ecc8f")); sIK = chart.addLineSeries(o("#ef5b6b")); sIA = chart.addLineSeries(Object.assign(o("#2ecc8f"),{lineStyle:2})); sIB = chart.addLineSeries(Object.assign(o("#ef5b6b"),{lineStyle:2}));
  crearSerie(); visibilidad();
  chart.timeScale().subscribeVisibleLogicalRangeChange(sincronizar(chart));
  chart.subscribeClick(clickGrafico);
  chart.subscribeCrosshairMove(p => leyenda(p.time ? mapaT[p.time] : velas[velas.length-1]));
  aplicarSubs();
}
function visibilidad(){ sEma.applyOptions({visible:ind.ema}); sSma.applyOptions({visible:ind.sma}); [sBbU,sBbM,sBbL].forEach(s=>s.applyOptions({visible:ind.bb})); [sIT,sIK,sIA,sIB].forEach(s=>s.applyOptions({visible:ind.ichi})); }
const datosSerie = () => (tipo==="linea"||tipo==="area") ? velas.map(v=>({time:v.time,value:v.close})) : tipo==="ha" ? heikin(velas) : velas;
function leyenda(v){
  if (!v){ $("leyenda").textContent = ""; return; }
  $("leyenda").innerHTML = `<span>Ap ${fmt(v.open)}</span><span>Máx ${fmt(v.high)}</span><span>Mín ${fmt(v.low)}</span><span class="${v.close>=v.open?"sube":"baja"}">Cie ${fmt(v.close)}</span>` + (v.volume ? `<span>Vol ${compacto(v.volume)}</span>` : "");
}
function formatoPrecio(){
  const p = Math.abs(velas[velas.length-1].close);
  const d = simbolo.endsWith("=X") ? (p>=20 ? 3 : 5) : p>=1 ? 2 : p>=0.01 ? 5 : 8;
  const o = {priceFormat:{type:"price",precision:d,minMove:Math.pow(10,-d)}};
  [serie,sEma,sSma,sBbU,sBbM,sBbL,sIT,sIK,sIA,sIB].forEach(s => s.applyOptions(o));
}
function barraCercana(t){
  const n = velas.length; if (!n || t < velas[0].time || t > velas[n-1].time) return null;
  let a = 0, b = n-1; while (a<b){ const m = (a+b)>>1; if (velas[m].time < t) a = m+1; else b = m; }
  return velas[a].time;
}
function pintar(){
  if (!velas.length) return;
  formatoPrecio();
  serie.setData(datosSerie());
  const c = velas.map(v=>v.close);
  sEma.setData(lin(ema(c,20))); sSma.setData(lin(sma(c,50)));
  const b = bollinger(c); sBbU.setData(lin(b.up)); sBbM.setData(lin(b.mid)); sBbL.setData(lin(b.lo));
  if (ind.ichi){ const I = ichimoku(velas); sIT.setData(lin(I.ten)); sIK.setData(lin(I.kij)); sIA.setData(linDesp(I.sa,26)); sIB.setData(linDesp(I.sb,26)); }
  else [sIT,sIK,sIA,sIB].forEach(s=>s.setData([]));
  const hayVol = velas.some(v=>v.volume>0);
  sVol.setData(ind.vol && hayVol ? velas.map(v=>({time:v.time,value:v.volume||0,color:v.close>=v.open?"#2ecc8f55":"#ef5b6b55"})) : []);
  actualizarSubs(c);
}
function nivel(precio,titulo,color){ lineasNiv.push(serie.createPriceLine({price:precio,color,lineWidth:1,lineStyle:2,axisLabelVisible:true,title:titulo})); }
function dibujarNiveles(){
  lineasNiv.forEach(l=>serie.removePriceLine(l)); lineasNiv = [];
  if (!analisis) return; const s = analisis.decision;
  nivel(s.techo,"Ruptura ↑","#2ecc8f"); nivel(s.piso,"Ruptura ↓","#ef5b6b");
  nivel(analisis.maximo,"Máx. reciente","#8691a8"); nivel(analisis.minimo,"Mín. reciente","#8691a8");
  if (s.stop){ nivel(s.stop,"Stop","#ef5b6b"); nivel(s.objetivo,"Objetivo","#2ecc8f"); }
  if (fvAct && fvAct.t === simbolo && fvAct.objetivo) nivel(fvAct.objetivo,"Objetivo analistas","#5b9dff");
}

/* ---------- paneles inferiores ---------- */
function sincronizar(origen){ return r => { if (bloqueo || !r) return; bloqueo = true;
  [chart, ...Object.values(subs).map(s=>s.chart)].forEach(c => { if (c!==origen) c.timeScale().setVisibleLogicalRange(r); }); bloqueo = false; }; }
function crearSub(k){
  const ch = LightweightCharts.createChart($("g_"+k), opciones({timeScale:{visible:false,rightOffset:4,borderColor:"#222a3a"}}));
  const L = (c,w) => ch.addLineSeries({color:c,lineWidth:w||2,priceLineVisible:false,lastValueVisible:true});
  const guia = (s,p) => s.createPriceLine({price:p,color:"#8691a8",lineStyle:2,lineWidth:1,axisLabelVisible:false});
  let s = {};
  if (k==="rsi"){ s.r = L("#b48cff"); guia(s.r,70); guia(s.r,30); }
  if (k==="macd"){ s.h = ch.addHistogramSeries({priceLineVisible:false,lastValueVisible:false}); s.m = L("#5b9dff",1); s.s = L("#f5a524",1); }
  if (k==="est"){ s.k = L("#5b9dff",1); s.d = L("#f5a524",1); guia(s.k,80); guia(s.k,20); }
  if (k==="atr"){ s.a = L("#f5a524"); }
  if (k==="adx"){ s.a = L("#f5a524"); s.p = L("#2ecc8f",1); s.m = L("#ef5b6b",1); guia(s.a,25); }
  ch.timeScale().subscribeVisibleLogicalRangeChange(sincronizar(ch));
  subs[k] = {chart:ch, s};
}
function actualizarSubs(c){
  c = c || velas.map(v=>v.close);
  if (subs.rsi) subs.rsi.s.r.setData(lin(rsi(c)));
  if (subs.macd){ const m = macd(c);
    subs.macd.s.h.setData(velas.map((v,i)=>m.h[i]==null?{time:v.time}:{time:v.time,value:m.h[i],color:m.h[i]>=0?"#2ecc8f88":"#ef5b6b88"}));
    subs.macd.s.m.setData(lin(m.m)); subs.macd.s.s.setData(lin(m.s)); }
  if (subs.est){ const e = estocastico(velas); subs.est.s.k.setData(lin(e.k)); subs.est.s.d.setData(lin(e.d)); }
  if (subs.atr) subs.atr.s.a.setData(lin(atrS(velas)));
  if (subs.adx){ const x = adxS(velas); subs.adx.s.a.setData(lin(x.A)); subs.adx.s.p.setData(lin(x.P)); subs.adx.s.m.setData(lin(x.M)); }
  const r = chart.timeScale().getVisibleLogicalRange();
  if (r) Object.values(subs).forEach(x => x.chart.timeScale().setVisibleLogicalRange(r));
}
function aplicarSubs(){
  SUBS.forEach(k => {
    $("sub_"+k).style.display = ind[k] ? "" : "none";
    if (ind[k] && !subs[k]) crearSub(k);
    if (!ind[k] && subs[k]){ subs[k].chart.remove(); delete subs[k]; }
  });
}

/* ---------- dibujo ---------- */
function getDib(){ const d = LS("dib:"+simbolo, {l:[]});
  if (!d.l){ d.l = [...(d.h||[]).map(p=>({k:"h",p})), ...(d.t||[]).map(t=>({k:"t",a:t.a,b:t.b}))]; delete d.h; delete d.t; } return d; }
const setDib = d => GS("dib:"+simbolo, d);
const FIB = [0,0.236,0.382,0.5,0.618,0.786,1];
function dibujarDib(){
  if (!serie) return;
  const tramo = (s,a,b,va,vb) => { const x = barraCercana(a), y = barraCercana(b); if (x!=null && y!=null && x<y) s.setData([{time:x,value:va},{time:y,value:vb}]); };
  lineasH.forEach(l=>serie.removePriceLine(l)); lineasH = [];
  lineasT.forEach(s=>chart.removeSeries(s)); lineasT = [];
  const marcas = [];
  getDib().l.forEach(x => {
    if (x.k==="h") lineasH.push(serie.createPriceLine({price:x.p,color:"#5b9dff",lineWidth:1,lineStyle:0,axisLabelVisible:true,title:"Mi línea"}));
    else if (x.k==="t"){ const s = chart.addLineSeries({color:"#5b9dff",lineWidth:2,priceLineVisible:false,lastValueVisible:false,crosshairMarkerVisible:false});
      tramo(s,x.a.time,x.b.time,x.a.precio,x.b.precio); lineasT.push(s); }
    else if (x.k==="f") FIB.forEach(L => lineasH.push(serie.createPriceLine({price:x.b-(x.b-x.a)*L,color:"#b48cff",lineWidth:1,lineStyle:2,axisLabelVisible:true,title:"Fib "+(L*100).toFixed(1).replace(".0","")+"%"})));
    else if (x.k==="z") [x.a.precio,x.b.precio].forEach(p => { const s = chart.addLineSeries({color:"#f5a524",lineWidth:2,priceLineVisible:false,lastValueVisible:false,crosshairMarkerVisible:false});
      tramo(s,x.a.time,x.b.time,p,p); lineasT.push(s); });
    else if (x.k==="x" && barraCercana(x.time)!=null) marcas.push({time:barraCercana(x.time),position:"aboveBar",color:"#f5a524",shape:"arrowDown",text:x.texto});
  });
  marcas.sort((a,b)=>a.time-b.time); try { serie.setMarkers(marcas); } catch(e){}
}
const AVISOS = {h:"Toca el gráfico donde quieres la línea horizontal.", t:"Toca el primer punto de la línea de tendencia.", f:"Toca el primer extremo (máximo o mínimo) para el Fibonacci.", z:"Toca una esquina de la zona.", x:"Toca la vela donde quieres la nota."};
function elegirHerr(h){ herr = herr===h ? null : h; pendiente = null; chipsDib(); $("aviso").textContent = herr ? AVISOS[herr] : ""; }
function clickGrafico(p){
  if (!herr || !p.point) return;
  const precio = serie.coordinateToPrice(p.point.y); if (precio==null) return;
  const time = p.time || chart.timeScale().coordinateToTime(p.point.x); const d = getDib();
  if (herr==="h") d.l.push({k:"h",p:precio});
  else if (herr==="x"){ if (!time) return; const texto = prompt("Texto de la nota:"); if (texto) d.l.push({k:"x",time,texto}); }
  else {
    if (!time) return;
    if (!pendiente){ pendiente = {time,precio}; $("aviso").textContent = herr==="f" ? "Ahora toca el otro extremo." : "Ahora toca el segundo punto."; return; }
    if (herr==="f") d.l.push({k:"f",a:pendiente.precio,b:precio});
    else { if (time===pendiente.time) return; let a = pendiente, b = {time,precio}; if (b.time < a.time) [a,b] = [b,a]; d.l.push({k:herr,a,b}); }
  }
  setDib(d); herr = null; pendiente = null; $("aviso").textContent = ""; chipsDib(); dibujarDib();
}
function chipsDib(){
  const full = $("cajaGrafico").classList.contains("full");
  const items = [["h","— Horizontal"],["t","↗ Tendencia"],["f","Fibonacci"],["z","▭ Zona"],["x","T Texto"],["deshacer","↶ Deshacer"],["borrar","🗑 Borrar todo"],["ahora","⇥ Precio actual"],["imp","⤒ Importar CSV"],["fuente", fuente==="imp" ? "Fuente: Importado" : "Fuente: Yahoo"],["full", full?"✕ Salir":"⛶ Pantalla completa"]];
  $("chipDib").innerHTML = items.map(([k,t])=>`<button class="chip ${herr===k?"on":""}" data-k="${k}">${t}</button>`).join("");
  $("chipDib").querySelectorAll(".chip").forEach(b => b.onclick = () => {
    const k = b.dataset.k;
    if (k==="borrar"){ if (confirm("¿Borrar todos tus dibujos de este activo?")){ setDib({l:[]}); dibujarDib(); } }
    else if (k==="deshacer"){ const d = getDib(); d.l.pop(); setDib(d); dibujarDib(); }
    else if (k==="ahora"){ if (chart) chart.timeScale().scrollToRealTime(); }
    else if (k==="imp"){ if (esSeg(tf)) alert("Para importar elige una temporalidad M1 o mayor."); else $("impArchivo").click(); }
    else if (k==="fuente"){ fuente = fuente==="imp" ? "yahoo" : "imp"; chipsDib(); cargar(); }
    else if (k==="full"){ $("cajaGrafico").classList.toggle("full"); document.body.style.overflow = $("cajaGrafico").classList.contains("full") ? "hidden" : ""; chipsDib(); }
    else elegirHerr(k);
  });
}

/* ---------- chips ---------- */
function chipsTf(){
  $("chipTf").innerHTML = TFS.map(t=>`<button class="chip tf ${t===tf?"on":""} ${esSeg(t)&&!binanceSym(simbolo)?"off":""}" data-v="${t}">${TF_ETIQ[t]||t}</button>`).join("");
  $("chipTf").querySelectorAll(".chip").forEach(b => b.onclick = () => { tf = b.dataset.v; guardarPrefs(); chipsTf(); if (!esSeg(tf)) detenerVivo(); cargar(); });
}
function chipsTipo(){
  $("chipTipo").innerHTML = TIPOS.map(([k,t])=>`<button class="chip ${k===tipo?"on":""}" data-v="${k}">${t}</button>`).join("");
  $("chipTipo").querySelectorAll(".chip").forEach(b => b.onclick = () => { tipo = b.dataset.v; guardarPrefs(); chipsTipo();
    if (!chart) return; const r = chart.timeScale().getVisibleLogicalRange(); crearSerie(); pintar(); dibujarNiveles(); dibujarDib(); if (r) chart.timeScale().setVisibleLogicalRange(r); });
}
function chipsInd(){
  $("chipInd").innerHTML = INDS.map(([k,t])=>`<button class="chip ${ind[k]?"on":""}" data-v="${k}">${t}</button>`).join("");
  $("chipInd").querySelectorAll(".chip").forEach(b => b.onclick = () => { const k = b.dataset.v; ind[k] = !ind[k]; guardarPrefs(); chipsInd();
    if (!chart) return; visibilidad(); aplicarSubs(); pintar(); });
}

/* ---------- modo segundos (solo cripto, datos reales de Binance) ---------- */
const CRIPTOS_BINANCE = ["BTC","ETH","XRP","BNB","SOL","DOGE","ADA","TRX","LINK","AVAX","DOT","LTC","BCH","SHIB","XLM","XMR","NEAR","AAVE","ETC","ATOM","FIL","ALGO","HBAR"];
const binanceSym = s => (s.endsWith("-USD") && CRIPTOS_BINANCE.includes(s.slice(0,-4))) ? s.slice(0,-4)+"USDT" : null;
const HOSTS = [{rest:"https://api.binance.com", ws:"wss://stream.binance.com:9443"}, {rest:"https://data-api.binance.vision", ws:"wss://data-stream.binance.vision"}];
let base = [], ws = null, vivoActivo = false, claveVivo = "", pendRender = null, ultNVivo = 0, hostBin = null;
function detenerVivo(){
  vivoActivo = false; claveVivo = "";
  if (pendRender){ clearTimeout(pendRender); pendRender = null; }
  if (ws){ ws.onclose = null; ws.close(); ws = null; }
}
function tick(p, sec, q){
  const u = base[base.length-1];
  if (!u || sec > u.time){ const o = u ? u.close : p; base.push({time:sec,open:o,high:Math.max(o,p),low:Math.min(o,p),close:p,volume:q||0}); if (base.length>8000) base.shift(); }
  else if (sec === u.time){ u.high = Math.max(u.high,p); u.low = Math.min(u.low,p); u.close = p; u.volume += q||0; }
  ultimosPx[simbolo] = p;
  if (!pendRender) pendRender = setTimeout(() => { pendRender = null; if (vivoActivo && esSeg(tf)) renderVivo(false); }, 400);
}
function abrirWS(b){
  try {
    ws = new WebSocket(`${hostBin.ws}/ws/${b.toLowerCase()}@trade`);
    ws.onmessage = ev => { const m = JSON.parse(ev.data); tick(+m.p, Math.floor(m.T/1000), +m.q); };
    ws.onclose = () => { if (vivoActivo) setTimeout(() => { if (vivoActivo) abrirWS(b); }, 2000); };
  } catch(e){}
}
async function prepararVivo(){
  detenerVivo(); base = []; const b = binanceSym(simbolo); if (!b) return false;
  vivoActivo = true; claveVivo = simbolo;
  for (const h of HOSTS){
    try { const r = await fetch(`${h.rest}/api/v3/klines?symbol=${b}&interval=1s&limit=1000`); if (!r.ok) continue;
      const k = await r.json();
      if (Array.isArray(k) && k.length){ base = k.map(x => ({time:Math.floor(x[0]/1000),open:+x[1],high:+x[2],low:+x[3],close:+x[4],volume:+x[5]})); hostBin = h; abrirWS(b); return true; }
    } catch(e){}
  }
  vivoActivo = false; claveVivo = ""; return false;
}
function renderVivo(primera){
  const n = parseInt(tf), agr = []; let cur = null;
  for (const x of base){ const bk = Math.floor(x.time/n)*n;
    if (!cur || cur.time !== bk+TZ){ cur = {time:bk+TZ,open:x.open,high:x.high,low:x.low,close:x.close,volume:x.volume||0}; agr.push(cur); }
    else { cur.high = Math.max(cur.high,x.high); cur.low = Math.min(cur.low,x.low); cur.close = x.close; cur.volume += x.volume||0; } }
  velas = agr.slice(-400); mapaT = {}; velas.forEach(v => mapaT[v.time] = v);
  if (!velas.length){ $("aviso").textContent = "Esperando datos en vivo…"; return; }
  if ($("aviso").textContent.startsWith("Esperando")) $("aviso").textContent = "";
  const m = velas.length, r = primera ? null : chart.timeScale().getVisibleLogicalRange();
  chart.applyOptions({timeScale:{timeVisible:true,secondsVisible:true}});
  pintar();
  let rango = {from:Math.max(0,m-90), to:m+4};
  if (r){ const d = m - ultNVivo; rango = (r.to >= ultNVivo - 1) ? {from:r.from+d, to:r.to+d} : r; }
  chart.timeScale().setVisibleLogicalRange(rango); ultNVivo = m;
  const u = velas[m-1]; $("precio").textContent = fmt(u.close); leyenda(u);
}
function degradar(msg){ tf = "M1"; chipsTf(); $("aviso").textContent = msg; }

/* ---------- gráfico: carga ---------- */
async function pedirAnalisis(tfApi){
  let d; const pedido = simbolo;
  try { d = await (await fetch(`/api/analisis?simbolo=${encodeURIComponent(simbolo)}&tf=${tfApi}`)).json(); }
  catch(e){ $("senal").textContent = "Sin conexión"; $("motivo").textContent = "No se pudo hablar con la app. Si estaba dormida, espera un minuto y recarga."; return null; }
  if (pedido !== simbolo) return null;
  if (d.error){ $("senal").className = "senal ESPERAR"; $("senal").textContent = "Sin datos"; $("motivo").textContent = d.error; return null; }
  analisis = d; ultimosPx[simbolo] = d.precio;
  $("precio").textContent = fmt(d.precio);
  const c = $("cambio"); if (d.cambio!=null){ c.textContent = (d.cambio>=0?"▲ ":"▼ ")+Math.abs(d.cambio).toFixed(2)+"% hoy"; c.className = cls(d.cambio); } else c.textContent = "";
  const s = d.decision;
  $("senal").textContent = s.senal; $("senal").className = "senal "+s.senal;
  $("motivo").textContent = s.motivo; $("fuerza").style.width = (s.puntos/4*100)+"%";
  $("niveles").innerHTML = s.stop ? `<div><span class="suave">Stop sugerido</span><b>${fmt(s.stop)}</b></div><div><span class="suave">Objetivo</span><b>${fmt(s.objetivo)}</b></div>` : "";
  $("tends").innerHTML = ["H1","M15","M5"].map(t=>`<div class="tend"><small>${t}</small><div class="${d.tendencias[t]}"><b>${d.tendencias[t]}</b></div></div>`).join("");
  registrarSenal(d, tfApi);
  return d;
}
let turno = 0;
let infoDe = "";
async function pintarInfo(){
  const s = simbolo; if (s === infoDe) return; infoDe = s; $("infoActivo").hidden = true;
  try {
    const i = await (await fetch("/api/info?simbolo="+encodeURIComponent(s))).json();
    if (s !== simbolo || !i.nombre) return;
    $("iaNombre").textContent = i.nombre; $("iaSector").textContent = i.sector; $("iaSector").hidden = !i.sector;
    $("iaDesc").textContent = i.descripcion; $("iaAmp").textContent = i.ampliacion;
    $("iaMas").open = false; $("iaMas").hidden = !i.ampliacion; $("infoActivo").hidden = false;
  } catch(e){ infoDe = ""; }
}
async function cargar(){
  const mio = ++turno;
  pintarInfo();
  if (esSeg(tf) && !binanceSym(simbolo)) degradar("Los segundos solo existen para criptomonedas: Yahoo no entrega datos por segundo de acciones, forex ni futuros. Muestro M1.");
  const seg = esSeg(tf);
  const d = await pedirAnalisis(seg ? "M1" : tf);
  if (mio !== turno) return;
  if (seg){
    ultimaClave = "";
    if (!vivoActivo || claveVivo !== simbolo){ if (!(await prepararVivo())) degradar("No pude conectar con Binance para los datos por segundo (puede estar bloqueado en tu red). Muestro M1."); }
    if (esSeg(tf)){ renderVivo(true); dibujarNiveles(); dibujarDib(); return; }
  }
  if (!d) return;
  detenerVivo();
  let ant = null; const clave = simbolo+"|"+tf+"|"+tipo+"|"+fuente;
  if (clave===ultimaClave) ant = chart.timeScale().getVisibleLogicalRange();
  const previas = velas;
  let fuenteV = d.velas, intr = d.intradia, info = `Yahoo: ${d.n_total} velas desde ${fechaCorta(d.desde)}`;
  if (fuente === "imp"){
    const im = await IDB.leer(simbolo+"|"+tf).catch(()=>null);
    if (im){ fuenteV = im.velas.slice(-6000); intr = !["D1","S1","MES"].includes(tf); info = `Importado: ${im.n} velas desde ${fechaCorta(im.desde)} hasta ${fechaCorta(im.hasta)}`; }
    else if (mio === turno) $("aviso").textContent = "No hay historial importado para este activo y temporalidad; muestro Yahoo.";
  }
  if (mio !== turno) return;
  $("histInfo").textContent = info;
  lineasT.forEach(s=>chart.removeSeries(s)); lineasT = [];
  try { serie.setMarkers([]); } catch(e){}
  let ult = -1; velas = fuenteV.filter(v => v.time > ult && (ult = v.time, true)).map(v => Object.assign({}, v, {time: v.time + (intr ? TZ : 0)}));
  mapaT = {}; velas.forEach(v => mapaT[v.time] = v);
  chart.applyOptions({timeScale:{timeVisible:intr,secondsVisible:false}});
  if (!ant) [chart, ...Object.values(subs).map(x=>x.chart)].forEach(c => c.priceScale("right").applyOptions({autoScale:true}));
  pintar(); dibujarNiveles(); dibujarDib();
  const n = velas.length;
  let rango = {from:Math.max(0,n-90), to:n+4};
  if (ant && previas.length){
    let salto = n - previas.length;  // al final: seguir el precio actual
    if (ant.to < previas.length - 1){  // mirando el pasado: quedarse en las mismas fechas
      const k = Math.min(previas.length-1, Math.max(0, Math.round(ant.from)));
      const j = velas.findIndex(v => v.time >= previas[k].time);
      if (j >= 0) salto = j - k;
    }
    rango = {from:ant.from+salto, to:ant.to+salto};
  }
  chart.timeScale().setVisibleLogicalRange(rango);
  ultimaClave = clave; leyenda(velas[n-1]);
}
function cambiarActivo(s){ simbolo = s; setTimeout(cargarFvGrafico, 300); chipsTf(); pintarBrkTag(); ultimaClave = ""; herr = null; pendiente = null; $("aviso").textContent = ""; detenerVivo(); pintarEstrella(); chipsDib(); dibujarAlertas(); cargar(); }
function elegirMercado(m){
  document.querySelectorAll(".pill").forEach(p=>p.classList.toggle("on",p.dataset.m===m));
  $("activo").innerHTML = mercados[m].map(a=>`<option value="${a.simbolo}">${a.nombre}</option>`).join("");
  cambiarActivo(mercados[m][0].simbolo);
}

/* ---------- economía ---------- */
/* ---------- inicio: resumen y mapa de calor ---------- */
const MAPAS = [["sp500","S&P 500 (principales)"],["ndx100","Nasdaq 100"],["dow30","Dow Jones 30"],["r1000","Russell 1000 (aprox.)"],["r2000","Russell 2000 (muestra)"],["todas","Todas las acciones"],["mcap","Capitalización de mercado"],["mundo","Mundo"],["etfs","ETFs"],["cripto","Cripto"],["futuros","Futuros"],["temas","Temas"]];
const GRUPOS = [["g_sectores","Sectores"],["g_industrias","Industrias"],["g_paises","Países"],["g_cap","Capitalización"]];
const PERIODOS = [["1m","1 minuto"],["2m","2 minutos"],["3m","3 minutos"],["5m","5 minutos"],["10m","10 minutos"],["15m","15 minutos"],["30m","30 minutos"],["1h","1 hora"],["2h","2 horas"],["4h","4 horas"],["6h","6 horas"],["8h","8 horas"],["12h","12 horas"],["post","Fuera de horario"],["1d","1 día"],["2d","2 días"],["3d","3 días"],["1w","1 semana"],["2w","2 semanas"],["1mes","1 mes"],["3mes","3 meses"],["6mes","6 meses"],["9mes","9 meses"],["ytd","En el año (YTD)"],["1y","1 año"],["2y","2 años"],["3y","3 años"],["5y","5 años"],["9y","9 años"]];
const ESCALA = {"1m":0.15,"2m":0.2,"3m":0.3,"5m":0.4,"10m":0.6,"15m":0.8,"30m":1.1,"1h":1.5,"2h":2,"4h":2.5,"6h":3,"8h":3.5,"12h":4,"post":2,"1d":3,"2d":4,"3d":5,"1w":6,"2w":8,"1mes":10,"3mes":18,"6mes":28,"9mes":35,"ytd":30,"1y":50,"2y":70,"3y":90,"5y":150,"9y":250};
function escalaDe(c){ if (ESCALA[c]) return ESCALA[c]; const m = c.match(/^c:(\d+):(\w)$/); if (!m) return 3; const n = +m[1], f = {m:0.05,h:0.5,d:2,w:4,M:9,a:45}[m[2]] || 3; return Math.max(0.1, Math.min(300, +(Math.sqrt(n)*f).toFixed(2))); }
function etiquetaPeriodo(c){ const p = PERIODOS.find(x=>x[0]===c); if (p) return p[1]; const m = (c||"").match(/^c:(\d+):(\w)$/); if (m) return m[1] + " " + ({m:"min",h:"h",d:"días",w:"sem",M:"meses",a:"años"}[m[2]]||""); return c; }
function periodoDeTexto(t){
  const m = t.toLowerCase().replace(",", ".").match(/(\d+(?:\.\d+)?)\s*(minutos?|min|m|horas?|h|d[ií]as?|d|semanas?|sem|s|meses|mes|a[ñn]os?|a)(?![a-zñ])/); if (!m) return null;
  const n = Math.max(1, Math.round(+m[1])), u = m[2]; let c;
  if (/^mes/.test(u)) c = "M"; else if (/^min$|^minutos?$|^m$/.test(u)) c = "m"; else if (/^h/.test(u)) c = "h"; else if (/^d/.test(u)) c = "d"; else if (/^s/.test(u)) c = "w"; else c = "a";
  return `c:${Math.min(n, c==="a"?9:100000)}:${c}`;
}
function pedirPeriodoPersonalizado(){ const t = prompt("Escribe el período (ejemplos: 45 minutos, 3 horas, 10 días, 2 semanas, 6 meses, 4 años):"); if (!t) return null; const c = periodoDeTexto(t); if (!c){ alert("No entendí ese período. Prueba con «3 horas» o «6 meses»."); return null; } return c; }
function llenarPeriodo(sel, lista, valor){ let h = lista.map(([k,t])=>`<option value="${k}">${t}</option>`).join(""); if (valor.startsWith("c:")) h += `<option value="${valor}">Personalizado: ${etiquetaPeriodo(valor)}</option>`; h += '<option value="custom">Personalizado…</option>'; sel.innerHTML = h; sel.value = valor; }
let mapaTipo = [...MAPAS,...GRUPOS].some(m=>m[0]===prefs.mapaTipo) ? prefs.mapaTipo : "sp500";
let mapaPeriodo = (PERIODOS.some(p=>p[0]===prefs.mapaPeriodo) || /^c:\d+:\w$/.test(prefs.mapaPeriodo||"")) ? prefs.mapaPeriodo : "1d";
let datosMapa = [], mapaPlano = false, mapaToken = 0;
const escalaMapa = () => escalaDe(mapaPeriodo);
function pintarResumen(r){
  $("resumen").innerHTML = r.map(x=>`<div class="rs" data-t="${x.t}"><small>${x.nombre}</small><b>${fmt(x.precio)}</b><span class="${cls(x.cambio||0)}">${pct(x.cambio)}</span></div>`).join("");
  $("resumen").querySelectorAll(".rs").forEach(e => e.onclick = () => ir("grafico", e.dataset.t));
}
function colorClaro(p){
  if (p==null) return ["#D9DDE6","#14213D"];
  const t = Math.abs(p)/escalaMapa();
  if (t < 0.17) return ["#FFD966","#14213D"];
  if (t < 0.55) return [p>0 ? "#A7DDB5" : "#F5B5B0", "#14213D"];
  return [p>0 ? "#166534" : "#9B1C1C", "#fff"];
}
function colorCambio(p){
  if (p==null) return "rgb(42,48,60)";
  const t = Math.min(Math.abs(p)/escalaMapa(),1), base = [42,48,60], tgt = p>=0 ? [31,157,85] : [205,52,52];
  return "rgb(" + base.map((b,i)=>Math.round(b+(tgt[i]-b)*t)).join(",") + ")";
}
function peor(fila,suma,lado){ const mx=Math.max(...fila.map(f=>f.a)), mn=Math.min(...fila.map(f=>f.a)), s2=suma*suma, l2=lado*lado; return Math.max(l2*mx/s2, s2/(l2*mn)); }
function treemap(items,x,y,w,h){
  const res = [], total = items.reduce((a,i)=>a+i.v,0); if (!total || w<=0 || h<=0) return res;
  const k = w*h/total; let arr = items.map(i=>({it:i,a:i.v*k})).sort((a,b)=>b.a-a.a), rx=x, ry=y, rw=w, rh=h;
  while (arr.length){
    const lado = Math.min(rw,rh); let fila = [arr[0]], suma = arr[0].a, i = 1;
    while (i<arr.length){ const nf=[...fila,arr[i]], ns=suma+arr[i].a; if (peor(nf,ns,lado) <= peor(fila,suma,lado)){ fila=nf; suma=ns; i++; } else break; }
    arr = arr.slice(fila.length);
    if (rw>=rh){ const cw=suma/rh; let cy=ry; fila.forEach(f=>{ const ch=f.a/cw; res.push({it:f.it,x:rx,y:cy,w:cw,h:ch}); cy+=ch; }); rx+=cw; rw-=cw; }
    else { const ch=suma/rw; let cx=rx; fila.forEach(f=>{ const cw2=f.a/ch; res.push({it:f.it,x:cx,y:ry,w:cw2,h:ch}); cx+=cw2; }); ry+=ch; rh-=ch; }
  }
  return res;
}
function dibujarMapa(){
  const cont = $("mapa"), W = cont.clientWidth; if (!W || !datosMapa.length) return;
  const H = Math.round(Math.min(Math.max(W*(datosMapa.length>120?1.9:1.3),380),760)); cont.style.height = H+"px"; cont.innerHTML = "";
  $("escMin").textContent = "−" + escalaMapa() + "%"; $("escMax").textContent = "+" + escalaMapa() + "%";
  const por = {}; datosMapa.forEach(d => { const g = mapaPlano ? "" : (d.grupo || ""); (por[g] = por[g] || []).push(d); });
  const sectores = Object.entries(por).map(([n,l])=>({n,l,v:l.reduce((a,d)=>a+Math.max(d.peso,0.0001),0)}));
  const frag = document.createDocumentFragment();
  treemap(sectores.map(s=>({v:s.v,s})),0,0,W,H).forEach(r => {
    const s = r.it.s, head = (s.n && r.h>46 && r.w>50) ? 16 : 0;
    if (head){ const e = document.createElement("div"); e.className = "sec"; e.style.cssText = `left:${r.x}px;top:${r.y}px;width:${r.w-1}px;height:${head}px`; e.textContent = s.n; frag.appendChild(e); }
    treemap(s.l.map(d=>({v:Math.max(d.peso,0.0001),d})), r.x, r.y+head, r.w, r.h-head).forEach(t => {
      const d = t.it.d, w = t.w-1, h = t.h-1, e = document.createElement("div"), et = d.etq || d.t;
      e.className = "t"; e.style.cssText = `left:${t.x}px;top:${t.y}px;width:${w}px;height:${h}px;background:${CLARO ? colorClaro(d.cambio)[0] : colorCambio(d.cambio)}`;
      if (CLARO) e.style.color = colorClaro(d.cambio)[1];
      const fs = Math.max(8, Math.min(26, Math.sqrt(w*h)/4, (w-6)/(et.length*0.62)));
      if (w>=30 && h>=18) e.innerHTML = `<b style="font-size:${fs}px">${et}</b>` + (w>=46 && h>=34 && d.cambio!=null ? `<span style="font-size:${Math.max(9,fs*.62)}px">${pct(d.cambio)}</span>` : "");
      if (!d.es_grupo) e.onclick = () => ir("grafico", d.t);
      frag.appendChild(e);
    });
  });
  cont.appendChild(frag);
}
async function cargarMapa(){
  const token = ++mapaToken;
  if (!datosMapa.length) $("mapaEstado").textContent = "Cargando mapa…";
  let r; try { r = await (await fetch(`/api/mapa?tipo=${mapaTipo}&periodo=${mapaPeriodo}`)).json(); }
  catch(e){ $("mapaEstado").textContent = "No se pudo cargar el mapa. Si la app estaba dormida, espera un minuto."; return; }
  if (token !== mapaToken) return;
  datosMapa = r.datos || []; mapaPlano = !!r.plano;
  const ok = datosMapa.filter(d=>d.cambio!=null).length;
  $("mapaEstado").textContent = r.pendientes > 0 ? `Cargando datos… ${r.total - r.pendientes} de ${r.total}`
    : ok ? (r.nota || `${$("mapaTipo").selectedOptions[0].text}: ${r.total} activos. Tamaño aproximado según valor de mercado.`) : ("Sin datos por ahora: Yahoo no respondió. " + (r.nota || "Reintenta en un minuto."));
  dibujarMapa();
  if (r.pendientes > 0) setTimeout(() => { if (token === mapaToken && vista==="inicio") cargarMapa(); }, 2500);
}
async function cargarInicio(){
  pintarFavs(); cargarMovers();
  fetch("/api/resumen").then(r => r.json()).then(pintarResumen).catch(() => {});
  cargarMapa(); cargarGrupos();
}

/* ---------- visor de activos ---------- */
const VTIPOS = [["todos","Todos"],["acciones","Acciones"],["etf","ETF"],["cripto","Cripto"],["forex","Forex"],["futuros","Futuros"],["indices","Índices"],["bonos","Renta fija"]];
const capF = (n, est) => n == null ? "--" : (est?"~":"") + (n>=1e12 ? (n/1e12).toFixed(2)+" B" : n>=1e9 ? (n/1e9).toFixed(1)+" mil M" : n>=1e6 ? (n/1e6).toFixed(0)+" M" : String(Math.round(n)));
const volF = n => n == null || !n ? "--" : compacto(n);
const pcc = n => n == null ? "--" : `<span class="${cls(n)}">${pct(n)}</span>`;
const num = (n,d=1) => n == null ? "--" : n.toFixed(d);
const VVISTAS = {
  resumen: ["Resumen", [["precio","Precio",r=>fmt(r.precio)],["c1d","Cambio %",r=>pcc(r.c1d)],["cap","Cap. mercado",r=>capF(r.cap,r.cap_estimada)],["vol","Volumen",r=>volF(r.vol)],["sector","Sector",r=>r.sector||"--"]]],
  rend: ["Rendimiento", [["c1d","1 día",r=>pcc(r.c1d)],["c1w","1 sem",r=>pcc(r.c1w)],["c1m","1 mes",r=>pcc(r.c1m)],["c3m","3 meses",r=>pcc(r.c3m)],["c6m","6 meses",r=>pcc(r.c6m)],["cytd","En el año",r=>pcc(r.cytd)],["c1y","1 año",r=>pcc(r.c1y)]]],
  tec: ["Técnico", [["rsi","RSI 14",r=>num(r.rsi)],["tend","Tendencia",r=>r.tend?`<span class="${r.tend==="Alcista"?"sube":r.tend==="Bajista"?"baja":"suave"}">${r.tend}</span>`:"--"],["h52","Máx 52 sem",r=>fmt(r.h52)],["l52","Mín 52 sem",r=>fmt(r.l52)],["dmax","vs máximo",r=>pcc(r.dmax)],["volat","Volatilidad",r=>r.volat==null?"--":num(r.volat)+"%"]]],
  fund: ["Fundamental", [["cap","Cap. mercado",r=>capF(r.cap,r.cap_estimada)],["pe","P/E",r=>num(r.pe)],["eps","EPS",r=>num(r.eps,2)],["dy","Dividendo",r=>r.dy==null?"--":num(r.dy,2)+"%"],["pais","País",r=>r.pais||"--"],["industria","Industria",r=>r.industria||"--"]]]
};
let vTipo = "todos", vVista = "resumen", visorDatos = [], vOrden = {k:"cap",dir:-1}, visorToken = 0, vPeriodo = "1d", vSoloBrk = false;
const periodosPara = tipo => PERIODOS.filter(p => p[0]!=="post" || ["todos","acciones","etf"].includes(tipo));
function chipsVisor(){
  $("vTipos").innerHTML = VTIPOS.map(([k,t])=>`<button class="chip ${k===vTipo?"on":""}" data-v="${k}">${t}</button>`).join("");
  $("vVistas").innerHTML = Object.entries(VVISTAS).map(([k,v])=>`<button class="chip ${k===vVista?"on":""}" data-v="${k}">${v[0]}</button>`).join("");
  $("vTipos").querySelectorAll(".chip").forEach(b => b.onclick = () => { vTipo = b.dataset.v; visorDatos = []; chipsVisor(); renderVisor(); cargarVisor(); });
  $("vVistas").querySelectorAll(".chip").forEach(b => b.onclick = () => { vVista = b.dataset.v; vOrden = {k:VVISTAS[vVista][1][0][0], dir:-1}; chipsVisor(); renderVisor(); });
  if (!periodosPara(vTipo).some(p=>p[0]===vPeriodo) && !vPeriodo.startsWith("c:")) vPeriodo = "1d";
  llenarPeriodo($("vPeriodo"), periodosPara(vTipo), vPeriodo);
}
function renderVisor(){
  const q = $("vBuscar").value.trim().toLowerCase();
  visorDatos.forEach(r => { r.brk = brokerDe(r.t) || null; r.brkv = r.brk ? 1 : 0; });
  const cols = [["cp","Cambio · "+etiquetaPeriodo(vPeriodo), r=>pcc(r.cp)], ...VVISTAS[vVista][1].filter(c => !(vVista==="resumen" && c[0]==="c1d")),
    ["brkv","Broker", r=>r.brk ? `<span class="sube">✔</span>${r.brk.lev?" ×"+r.brk.lev:""}${r.brk.otc?" OTC":""}` : "—"]];
  let f = visorDatos.filter(r => (!q || (r.t+" "+(r.nombre||"")+" "+(r.sector||"")).toLowerCase().includes(q)) && (!vSoloBrk || r.brk));
  const k = vOrden.k; f.sort((a,b) => { const x = a[k], y = b[k]; if (x==null && y==null) return 0; if (x==null) return 1; if (y==null) return -1;
    return typeof x === "string" ? x.localeCompare(y)*vOrden.dir : (x-y)*vOrden.dir; });
  const flecha = c => c===vOrden.k ? (vOrden.dir>0?" ▲":" ▼") : "";
  $("vTabla").innerHTML = `<table class="vt"><thead><tr><th class="fx" data-k="t">Activo</th>${cols.map(c=>`<th data-k="${c[0]}">${c[1]}${flecha(c[0])}</th>`).join("")}</tr></thead><tbody>` +
    f.slice(0,500).map(r=>`<tr data-t="${r.t}"><td class="fx" title="${(r.descripcion||"").replace(/"/g,"&quot;")}"><b>${r.t.replace("-USD","")}</b><small>${r.nombre||""}</small><span class="desc"><i>${r.sector||""}</i>${r.descripcion?". "+r.descripcion:""}</span></td>${cols.map(c=>`<td>${c[2](r)}</td>`).join("")}</tr>`).join("") + "</tbody></table>";
  $("vEstado").textContent = `${f.length} activos` + (visorDatos.length ? "" : " · cargando…");
}
async function cargarVisor(){
  const token = ++visorToken; let r;
  try { r = await (await fetch(`/api/visor?tipo=${vTipo}&periodo=${encodeURIComponent(vPeriodo)}`)).json(); } catch(e){ $("vEstado").textContent = "No se pudo cargar. Si la app estaba dormida, espera un minuto."; return; }
  if (token !== visorToken) return;
  visorDatos = r.datos || []; renderVisor();
  if (r.pendientes > 0){ $("vEstado").textContent += ` · cargando datos ${r.total - r.pendientes} de ${r.total}`; setTimeout(() => { if (token === visorToken && vista==="visor") cargarVisor(); }, 3000); }
}
$("vTabla").onclick = e => {
  const th = e.target.closest("th"); if (th){ const k = th.dataset.k; vOrden = {k, dir: vOrden.k===k ? -vOrden.dir : (k==="t"||k==="sector"||k==="pais"||k==="industria"||k==="tend" ? 1 : -1)}; renderVisor(); return; }
  const tr = e.target.closest("tr[data-t]"); if (tr) abrirFicha(tr.dataset.t);
};
$("vBuscar").oninput = renderVisor;
function spark(v, color){
  if (!v || v.length < 2) return ""; const mn = Math.min(...v), mx = Math.max(...v), W = 300, H = 70;
  const pts = v.map((x,i)=>`${(i/(v.length-1)*W).toFixed(1)},${(H-(x-mn)/((mx-mn)||1)*(H-6)-3).toFixed(1)}`).join(" ");
  return `<svg viewBox="0 0 ${W} ${H}" style="width:100%;height:70px"><polyline points="${pts}" fill="none" stroke="${color}" stroke-width="2" stroke-linejoin="round"/></svg>`;
}
async function abrirFicha(t){
  $("fichaMod").style.display = "block"; $("fichaCaja").innerHTML = '<div class="suave">Cargando ficha…</div>';
  let f; try { f = await (await fetch("/api/ficha?simbolo="+encodeURIComponent(t))).json(); } catch(e){ $("fichaCaja").innerHTML = '<div class="suave">No se pudo cargar.</div>'; return; }
  if (f.error){ $("fichaCaja").innerHTML = `<div class="suave">${f.error}</div><button class="mini" id="fcCerrar" style="margin-top:10px">Cerrar</button>`; $("fcCerrar").onclick = () => $("fichaMod").style.display = "none"; return; }
  const k = (a,b) => `<div class="kpi"><small>${a}</small><b style="font-size:15px">${b}</b></div>`;
  $("fichaCaja").innerHTML = `<div class="fila" style="justify-content:space-between;align-items:flex-start"><div><b style="font-size:18px">${f.t.replace("-USD","")}</b><div class="suave">${f.nombre||""}${f.bolsa?" · "+f.bolsa:""}</div>${f.descripcion?`<div class="suave" style="margin-top:4px;max-width:420px">${f.descripcion}${f.sector?` <i>(${f.sector})</i>`:""}</div>`:""}${f.ampliacion?`<div class="suave" style="margin-top:6px;max-width:420px">${f.ampliacion}</div>`:""}</div>
    <div style="text-align:right"><div class="precio" style="font-size:22px">${fmt(f.precio)}</div><div class="${cls(f.c1d||0)}">${pct(f.c1d)}</div></div></div>
    ${spark(f.spark, (f.c1y||0) >= 0 ? "#2ecc8f" : "#ef5b6b")}<div class="suave" style="text-align:center">Último año (cierres diarios)</div>
    <div class="kg">${k("Cap. de mercado",capF(f.cap,f.cap_estimada))}${k("P/E",num(f.pe))}${k("EPS",num(f.eps,2))}${k("Dividendo",f.dy==null?"--":num(f.dy,2)+"%")}
    ${k("Máx 52 sem",fmt(f.h52))}${k("Mín 52 sem",fmt(f.l52))}${k("vs máximo",pcc(f.dmax))}${k("RSI 14",num(f.rsi))}
    ${k("Tendencia",f.tend||"--")}${k("Volatilidad anual",f.volat==null?"--":num(f.volat)+"%")}${k("Volumen",volF(f.vol))}${k("Vol. promedio 3 m",volF(f.volprom))}
    ${k("1 semana",pcc(f.c1w))}${k("1 mes",pcc(f.c1m))}${k("3 meses",pcc(f.c3m))}${k("6 meses",pcc(f.c6m))}${k("En el año",pcc(f.cytd))}${k("1 año",pcc(f.c1y))}
    ${k("Sector",f.sector||"--")}${k("Industria",f.industria||"--")}${k("País",f.pais||"--")}${k("Moneda",f.moneda||"--")}</div>
    <div id="fcFv">${esAccionUS(f.t) ? '<div class="suave" style="margin-top:10px">Consultando Finviz…</div>' : ""}</div>
    ${brkInfo(f.t)}<div class="fila" style="margin-top:12px"><button class="principal" id="fcGraf" style="flex:1">Ver gráfico</button>${brk.url?`<button class="mini" id="fcBrk">${brk.nombre}</button>`:""}<button class="mini" id="fcFav">${favs.includes(f.t)?"★ Favorito":"☆ Favorito"}</button><button class="mini" id="fcCerrar">Cerrar</button></div>`;
  $("fcGraf").onclick = () => { $("fichaMod").style.display = "none"; ir("grafico", f.t); };
  $("fcFav").onclick = () => { favs = favs.includes(f.t) ? favs.filter(x=>x!==f.t) : [...favs, f.t]; GS("fav", favs); $("fcFav").textContent = favs.includes(f.t) ? "★ Favorito" : "☆ Favorito"; pintarEstrella(); };
  $("fcCerrar").onclick = () => $("fichaMod").style.display = "none";
  if ($("fcBrk")) $("fcBrk").onclick = () => window.open(brk.url, "_blank");
  if (esAccionUS(f.t)) pedirFinviz(f.t).then(r => { const el = $("fcFv"); if (el) el.innerHTML = r.error ? `<div class="suave" style="margin-top:10px">Finviz: ${r.error}</div>` : `<div style="margin-top:10px"><b>Finviz</b></div>` + htmlFinviz(r); });
}
$("fichaMod").onclick = e => { if (e.target.id === "fichaMod") $("fichaMod").style.display = "none"; };

/* ---------- mayores subidas y bajadas por segmento ---------- */
const SEGMENTOS = [["sp500","S&P 500"],["ndx100","Nasdaq 100"],["dow30","Dow Jones 30"],["r1000","Russell 1000"],["r2000","Russell 2000"],["todas","Todas las acciones"],["mundo","Mundo"],["etfs","ETFs"],["cripto","Cripto"],["futuros","Futuros"],["temas","Temas"]];
let mvSeg = SEGMENTOS.some(x=>x[0]===prefs.mvSeg) ? prefs.mvSeg : "sp500", mvVista = "top", mvDatos = [], mvToken = 0, mvN = 15, mvInfo = "";
async function cargarMovers(){
  const token = ++mvToken;
  if (!mvDatos.length) $("mvEstado").textContent = "Cargando…";
  let r; try { r = await (await fetch(`/api/mapa?tipo=${mvSeg}&periodo=${encodeURIComponent(mapaPeriodo)}`)).json(); } catch(e){ $("mvEstado").textContent = "No se pudo cargar."; return; }
  if (token !== mvToken) return;
  mvDatos = (r.datos || []).filter(d => !d.es_grupo); mvInfo = r.pendientes > 0 ? ` · cargando ${r.total - r.pendientes} de ${r.total}` : "";
  renderMovers();
  if (r.pendientes > 0) setTimeout(() => { if (token === mvToken && vista==="inicio") cargarMovers(); }, 2500);
}
function renderMovers(){
  const v = mvDatos.filter(d => d.cambio != null).sort((a,b) => b.cambio - a.cambio), seg = (SEGMENTOS.find(x=>x[0]===mvSeg)||[])[1];
  $("mvEstado").textContent = `${seg} · ${etiquetaPeriodo(mapaPeriodo)} · ${v.filter(d=>d.cambio>0).length} suben, ${v.filter(d=>d.cambio<0).length} bajan` + mvInfo;
  const fila = d => `<div class="mv" data-t="${d.t}"><span class="mvn"><b>${d.etq||d.t}</b> <small style="display:inline">${d.precio!=null?fmt(d.precio):""}</small><small>${d.nombre||""}</small><small><i>${d.sector||""}</i></small></span><span class="${cls(d.cambio)}">${pct(d.cambio)}</span></div>`;
  if (mvVista === "top"){
    $("mvCont").innerHTML = `<div class="movers"><div><h2>Mayores subidas</h2>${v.slice(0,mvN).map(fila).join("")}</div><div><h2>Mayores bajadas</h2>${v.slice(-mvN).reverse().map(fila).join("")}</div></div>
      <div style="margin-top:8px"><button class="mini" id="mvMas">${mvN<50?"Ver más":"Ver menos"}</button></div>`;
    $("mvMas").onclick = () => { mvN = mvN===15 ? 30 : mvN===30 ? 50 : 15; renderMovers(); };
  } else {
    const por = {}; v.forEach(d => (por[d.sector||"Otros"] = por[d.sector||"Otros"] || []).push(d));
    $("mvCont").innerHTML = Object.entries(por).map(([n,l]) => { const tot = l.reduce((a,d)=>a+d.peso,0) || 1, prom = l.reduce((a,d)=>a+d.cambio*d.peso,0)/tot;
      const mejores = l.slice(0,3).map(d=>`<span class="${cls(d.cambio)}">${d.etq||d.t} ${pct(d.cambio)}</span>`).join(" · "), peores = l.slice(-3).reverse().filter(d=>d.cambio<l[0].cambio).map(d=>`<span class="${cls(d.cambio)}">${d.etq||d.t} ${pct(d.cambio)}</span>`).join(" · ");
      return {n, prom, h:`<div class="mvs"><div class="fila" style="justify-content:space-between"><b>${n}</b><span class="${cls(prom)}">${pct(prom)}</span></div><div><small>Suben: </small>${mejores}</div><div><small>Bajan: </small>${peores||"—"}</div></div>`}; })
      .sort((a,b)=>b.prom-a.prom).map(x=>x.h).join("") || '<div class="suave">Sin datos todavía.</div>';
  }
  document.querySelectorAll("#mvCont .mv").forEach(e => e.onclick = () => ir("grafico", e.dataset.t));
}

/* ---------- calendario económico y sesiones de bolsa ---------- */
const ECO_TABS = [["rec","Recientes"],["cal","Calendario"],["ses","Sesiones de bolsa"],["ind","Indicadores"]];
let ecoTab = "rec", calDatos = null, calCarga = 0, calImp = "am", calPais = "todos", calRango = "todo";
const PAISES_CAL = {USD:["EE.UU.","🇺🇸"], EUR:["Eurozona","🇪🇺"], GBP:["Reino Unido","🇬🇧"], JPY:["Japón","🇯🇵"], CNY:["China","🇨🇳"], AUD:["Australia","🇦🇺"], CAD:["Canadá","🇨🇦"], CHF:["Suiza","🇨🇭"], NZD:["Nueva Zelanda","🇳🇿"]};
const COLOR_IMP = {alto:"#ef5b6b", medio:"#f5a524", bajo:"#8691a8", festivo:"#5b9dff"};
const TRAD = [[/Non-Farm Employment Change/i,"Empleos no agrícolas (NFP)"],[/Unemployment Rate/i,"Tasa de desempleo"],[/Unemployment Claims/i,"Solicitudes de subsidio de desempleo"],
  [/Core PCE Price Index/i,"PCE subyacente"],[/Core CPI/i,"IPC subyacente"],[/\bCPI\b/,"IPC (inflación)"],[/\bPPI\b/,"Precios al productor (IPP)"],
  [/FOMC Federal Funds Rate|Federal Funds Rate/i,"Decisión de tasas de la Fed (FOMC)"],[/FOMC Statement/i,"Comunicado de la Fed (FOMC)"],[/FOMC Press Conference/i,"Rueda de prensa de la Fed"],
  [/FOMC Economic Projections/i,"Proyecciones económicas de la Fed"],[/FOMC Meeting Minutes/i,"Actas de la Fed"],[/ECB Main Refinancing Rate/i,"Decisión de tasas del BCE"],
  [/ECB Press Conference/i,"Rueda de prensa del BCE"],[/Official Bank Rate/i,"Decisión de tasas del Banco de Inglaterra"],[/BOJ Policy Rate|Monetary Policy Statement/i,"Decisión de política monetaria"],
  [/ISM Manufacturing PMI/i,"PMI manufacturero ISM"],[/ISM Services PMI/i,"PMI de servicios ISM"],[/Manufacturing PMI/i,"PMI manufacturero"],[/Services PMI/i,"PMI de servicios"],
  [/Retail Sales/i,"Ventas minoristas"],[/\bGDP\b/,"PIB"],[/Consumer Confidence/i,"Confianza del consumidor"],[/Crude Oil Inventories/i,"Inventarios de petróleo crudo"],
  [/Trade Balance/i,"Balanza comercial"],[/Bank Holiday/i,"Feriado bancario"],[/ Speaks/i," habla"],[/\bm\/m\b/i,"mensual"],[/\by\/y\b/i,"anual"],[/\bq\/q\b/i,"trimestral"]];
const traducirEvento = t => TRAD.reduce((a,[r,x]) => a.replace(r, x), t);
const tzUsuario = () => Intl.DateTimeFormat().resolvedOptions().timeZone || "";
const hhmm = ms => new Date(ms).toLocaleTimeString("es-CO", {hour:"2-digit", minute:"2-digit", hour12:false});
const clave = ms => new Date(ms).toLocaleDateString("sv");
function enTexto(seg){ if (seg < 0) return ""; const m = Math.round(seg/60), h = Math.floor(m/60), d = Math.floor(h/24); return d >= 1 ? `${d} d ${h%24} h` : h >= 1 ? `${h} h ${m%60} min` : `${m} min`; }

function chipsEco(){
  $("ecoTabs").innerHTML = ECO_TABS.map(([k,t]) => `<button class="chip ${k===ecoTab?"on":""}" data-v="${k}">${t}</button>`).join("");
  $("ecoTabs").querySelectorAll(".chip").forEach(b => b.onclick = () => { ecoTab = b.dataset.v; chipsEco(); mostrarEco(); });
}
function mostrarEco(){
  $("ecoRec").style.display = ecoTab==="rec" ? "" : "none"; $("ecoCal").style.display = ecoTab==="cal" ? "" : "none"; $("ecoSes").style.display = ecoTab==="ses" ? "" : "none"; $("ecoCont").style.display = ecoTab==="ind" ? "" : "none";
  if (ecoTab==="rec") cargarRec(); else if (ecoTab==="cal") cargarCal(); else if (ecoTab==="ses") renderSesiones(); else cargarEco();
}
async function cargarCal(){
  if (!calDatos || Date.now() - calCarga > 600000){
    $("ecoCal").innerHTML = calDatos ? $("ecoCal").innerHTML : '<div class="caja suave">Cargando calendario…</div>';
    let r; try { r = await (await fetch("/api/calendario")).json(); } catch(e){ r = null; }
    if (!r || !Array.isArray(r.eventos)){ calDatos = null; $("ecoCal").innerHTML = '<div class="caja suave">No se pudo cargar el calendario. Si la app estaba dormida, espera un minuto.</div>'; return; }
    calDatos = r; calCarga = Date.now();
  }
  renderCal();
}
const enRango = (e, ini, ahora) => calRango === "prox" ? e.t*1000 >= ini.getTime() : calRango === "rec" ? (e.t*1000 < ahora && e.t*1000 >= ahora - 7*864e5) : e.t*1000 >= ahora - 7*864e5;
function renderCal(){
  const ahora = Date.now(), ini = new Date(); ini.setHours(0,0,0,0);
  const paises = [...new Set(calDatos.eventos.map(e => e.pais))].filter(Boolean);
  let ev = calDatos.eventos.filter(e => enRango(e, ini, ahora) && (calImp==="todos" || (calImp==="alto" ? e.impacto==="alto" : ["alto","medio"].includes(e.impacto))) && (calPais==="todos" || e.pais===calPais));
  const prox = calDatos.eventos.find(e => e.impacto==="alto" && e.t*1000 > ahora);
  let h = `<div class="caja"><div class="mapasel"><select id="calRng"><option value="todo">Últimos 7 días y próximos</option><option value="rec">Solo recientes (7 días)</option><option value="prox">Solo próximos</option></select></div><div class="mapasel"><select id="calImp"><option value="alto">Solo impacto alto</option><option value="am">Impacto alto y medio</option><option value="todos">Todos</option></select>
    <select id="calPais"><option value="todos">Todos los países</option>${paises.map(p => `<option value="${p}">${(PAISES_CAL[p]||[p])[0]}</option>`).join("")}</select></div>`;
  h += prox ? `<div style="margin-top:10px"><span class="suave">Próximo de impacto alto</span><div><b>${traducirEvento(prox.titulo)}</b> · ${(PAISES_CAL[prox.pais]||["",""])[1]} ${(PAISES_CAL[prox.pais]||[prox.pais])[0]}</div><div class="suave">${new Date(prox.t*1000).toLocaleString("es-CO",{weekday:"long",day:"numeric",month:"long",hour:"2-digit",minute:"2-digit",hour12:false})} · en ${enTexto(prox.t - ahora/1000)}</div></div>` : "";
  h += `<div class="suave" style="margin-top:8px">Horas en tu zona (${tzUsuario()}). Fuente: ${calDatos.fuente}.</div></div>`;
  let dia = ""; h += '<div class="caja">';
  if (!ev.length) h += '<div class="suave">No hay eventos con ese filtro.</div>';
  const hoy = clave(ahora), man = clave(ahora + 86400000);
  ev.forEach(e => {
    const ms = e.t*1000, k = clave(ms);
    if (k !== dia){ dia = k; h += `<div class="dia">${k===hoy ? "Hoy · " : k===man ? "Mañana · " : ""}${new Date(ms).toLocaleDateString("es-CO",{weekday:"long",day:"numeric",month:"long"})}</div>`; }
    const p = PAISES_CAL[e.pais] || [e.pais, ""], t = traducirEvento(e.titulo);
    h += `<div class="ev ${ms < ahora ? "pasado" : ""}" title="Toca para ver el impacto"><span class="hr">${e.impacto==="festivo" ? "Todo el día" : hhmm(ms)}</span><span><span class="punto" style="background:${COLOR_IMP[e.impacto]||"#8691a8"}"></span>${t}<small>${p[1]} ${p[0]}${t !== e.titulo ? " · " + e.titulo : ""}</small></span><span style="text-align:right">${e.pronostico ? `<small>Pronóstico</small>${e.pronostico}` : ""}${e.previo ? `<small>Anterior ${e.previo}</small>` : ""}</span></div><div class="an">${htmlAnalisis(calDatos.temas && calDatos.temas[e.tema])}</div>`;
  });
  h += '</div><div class="suave" style="margin:6px 2px"><span class="punto" style="background:#ef5b6b"></span>Alto <span class="punto" style="background:#f5a524;margin-left:8px"></span>Medio <span class="punto" style="background:#8691a8;margin-left:8px"></span>Bajo <span class="punto" style="background:#5b9dff;margin-left:8px"></span>Festivo. Toca un evento para ver su impacto por sectores y empresas. Los valores reales no vienen en el feed gratuito; los hechos más importantes están en «Recientes».</div>';
  $("ecoCal").innerHTML = h;
  $("calImp").value = calImp; $("calPais").value = calPais; $("calRng").value = calRango; $("calRng").onchange = () => { calRango = $("calRng").value; renderCal(); };
  $("ecoCal").querySelectorAll(".ev").forEach(x => x.onclick = () => { const n = x.nextElementSibling; if (n && n.classList.contains("an")) n.style.display = n.style.display === "block" ? "none" : "block"; });
  $("calImp").onchange = () => { calImp = $("calImp").value; renderCal(); }; $("calPais").onchange = () => { calPais = $("calPais").value; renderCal(); };
}

/* ---- sesiones de bolsa: horario de apertura en tu hora ---- */
const BOLSAS = [
  ["Asia y Pacífico", [["Tokio", "Bolsa de Tokio (JPX)", "Asia/Tokyo", [["09:00","11:30"],["12:30","15:30"]]], ["Shanghái", "Bolsa de Shanghái (SSE)", "Asia/Shanghai", [["09:30","11:30"],["13:00","15:00"]]],
    ["Hong Kong", "HKEX", "Asia/Hong_Kong", [["09:30","12:00"],["13:00","16:00"]]], ["Seúl", "Bolsa de Corea (KRX)", "Asia/Seoul", [["09:00","15:30"]]], ["Taipéi", "Bolsa de Taiwán", "Asia/Taipei", [["09:00","13:30"]]],
    ["Mumbai", "NSE India", "Asia/Kolkata", [["09:15","15:30"]]], ["Singapur", "SGX", "Asia/Singapore", [["09:00","17:00"]]], ["Sídney", "ASX Australia", "Australia/Sydney", [["10:00","16:00"]]]]],
  ["Europa", [["Londres", "Bolsa de Londres (LSE)", "Europe/London", [["08:00","16:30"]]], ["Fráncfurt", "Xetra (Alemania)", "Europe/Berlin", [["09:00","17:30"]]], ["París", "Euronext París", "Europe/Paris", [["09:00","17:30"]]],
    ["Madrid", "Bolsa de Madrid (BME)", "Europe/Madrid", [["09:00","17:30"]]], ["Zúrich", "SIX Suiza", "Europe/Zurich", [["09:00","17:30"]]]]],
  ["América", [["Nueva York", "NYSE y Nasdaq", "America/New_York", [["09:30","16:00"]], [["04:00","09:30","Premarket"],["16:00","20:00","Postmarket"]]], ["Toronto", "TSX Canadá", "America/Toronto", [["09:30","16:00"]]],
    ["Ciudad de México", "BMV México", "America/Mexico_City", [["08:30","15:00"]]], ["Bogotá", "BVC Colombia", "America/Bogota", [["09:30","16:00"]]], ["Santiago", "Bolsa de Santiago", "America/Santiago", [["09:30","16:00"]]],
    ["São Paulo", "B3 Brasil", "America/Sao_Paulo", [["10:00","17:00"]]]]],
  ["Forex (sesiones habituales)", [["Sídney", "Sesión de Sídney", "Australia/Sydney", [["07:00","16:00"]]], ["Tokio", "Sesión de Tokio", "Asia/Tokyo", [["09:00","18:00"]]], ["Londres", "Sesión de Londres", "Europe/London", [["08:00","17:00"]]], ["Nueva York", "Sesión de Nueva York", "America/New_York", [["08:00","17:00"]]]]]
];
function offsetMin(tz, utcMs){
  const p = Object.fromEntries(new Intl.DateTimeFormat("en-US", {timeZone:tz, hourCycle:"h23", year:"numeric", month:"2-digit", day:"2-digit", hour:"2-digit", minute:"2-digit", second:"2-digit"}).formatToParts(new Date(utcMs)).map(x => [x.type, x.value]));
  return (Date.UTC(+p.year, +p.month-1, +p.day, +p.hour, +p.minute, +p.second) - utcMs) / 60000;
}
function localAUtc(tz, y, mo, d, h, mi){
  const g = Date.UTC(y, mo-1, d, h, mi); const o1 = offsetMin(tz, g); let t = g - o1*60000; const o2 = offsetMin(tz, t); if (o2 !== o1) t = g - o2*60000; return t;
}
function fechaEn(tz, ms){ const p = Object.fromEntries(new Intl.DateTimeFormat("en-US", {timeZone:tz, year:"numeric", month:"2-digit", day:"2-digit"}).formatToParts(new Date(ms)).map(x => [x.type, x.value])); return [+p.year, +p.month, +p.day]; }
function tramos(tz, ahora, bloques){
  // devuelve los tramos [abre, cierra] (ms UTC) de hoy y de los próximos días hábiles en la bolsa
  const [y, m, d] = fechaEn(tz, ahora), out = [];
  for (let k = -1; k <= 8; k++){
    const f = new Date(Date.UTC(y, m-1, d + k)); if (f.getUTCDay() === 0 || f.getUTCDay() === 6) continue;
    bloques.forEach(([a, c]) => { const [ha, ma] = a.split(":").map(Number), [hc, mc] = c.split(":").map(Number);
      out.push([localAUtc(tz, f.getUTCFullYear(), f.getUTCMonth()+1, f.getUTCDate(), ha, ma), localAUtc(tz, f.getUTCFullYear(), f.getUTCMonth()+1, f.getUTCDate(), hc, mc), k]); });
  }
  return out.sort((x, y2) => x[0] - y2[0]);
}
function estadoBolsa(tz, bloques, ahora){
  const t = tramos(tz, ahora, bloques), abierto = t.find(x => ahora >= x[0] && ahora < x[1]);
  if (abierto) return {est:"ab", txt:"Abierta", detalle:`cierra en ${enTexto((abierto[1]-ahora)/1000)}`};
  const sig = t.find(x => x[0] > ahora), previo = [...t].reverse().find(x => x[1] <= ahora), mismoDia = previo && sig && fechaEn(tz, previo[1]).join() === fechaEn(tz, sig[0]).join();
  if (sig) return mismoDia ? {est:"de", txt:"Descanso", detalle:`reabre en ${enTexto((sig[0]-ahora)/1000)}`} : {est:"ce", txt:"Cerrada", detalle:`abre en ${enTexto((sig[0]-ahora)/1000)}`};
  return {est:"ce", txt:"Cerrada", detalle:""};
}
function renderSesiones(){
  const ahora = Date.now(), hoyU = clave(ahora), mañanaU = clave(ahora + 86400000), ayerU = clave(ahora - 86400000);
  const rel = ms => { const k = clave(ms); return k === hoyU ? "" : k === mañanaU ? " (mañana)" : k === ayerU ? " (ayer)" : ""; };
  let h = `<div class="caja"><div class="suave">Todas las horas están en tu zona (${tzUsuario()}). Hora actual: <b>${hhmm(ahora)}</b>. Los horarios cambian solos con el horario de verano de cada país. No incluyen feriados y pueden variar; confírmalos en la bolsa.</div></div>`;
  BOLSAS.forEach(([grupo, lista]) => {
    h += `<div class="caja"><h2>${grupo}</h2>`;
    lista.forEach(([ciudad, nombre, tz, bloques, extra]) => {
      const e = estadoBolsa(tz, bloques, ahora), t = tramos(tz, ahora, bloques), [y, m, d] = fechaEn(tz, ahora);
      const hoy = t.filter(x => x[2] === 0 || (x[0] <= ahora + 86400000 && x[1] >= ahora - 86400000)).filter(x => fechaEn(tz, x[0]).join() === [y,m,d].join());
      const base = hoy.length ? hoy : t.filter(x => x[0] > ahora).slice(0, bloques.length);
      const linea = base.map(x => `${hhmm(x[0])}${rel(x[0])} – ${hhmm(x[1])}${rel(x[1])}`).join(" · ");
      const ex = (extra || []).map(([a, c, n]) => { const x = tramos(tz, ahora, [[a, c]]).find(z => fechaEn(tz, z[0]).join() === [y,m,d].join()); return x ? `${n} ${hhmm(x[0])}–${hhmm(x[1])}` : ""; }).filter(Boolean).join(" · ");
      h += `<div class="ses"><div><b>${ciudad}</b> <span class="suave">${nombre}</span><small>${base.length ? (base.length>1 ? "Sesiones: " : "Horario: ") + linea : ""}${ex ? "<br>" + ex : ""}</small><small>Hora allí: ${new Date(ahora).toLocaleTimeString("es-CO",{timeZone:tz,hour:"2-digit",minute:"2-digit",hour12:false})}</small></div><div style="text-align:right"><span class="est ${e.est}">${e.txt}</span><small>${e.detalle}</small></div></div>`;
    });
    h += "</div>";
  });
  h += '<div class="caja"><h2>Otros mercados</h2><div class="ses"><div><b>Cripto</b><small>Opera las 24 horas, todos los días</small></div><span class="est ab">Abierto</span></div><div class="ses"><div><b>Forex</b><small>24 horas de lunes a viernes: abre con Sídney el domingo en la tarde (hora de Colombia) y cierra con Nueva York el viernes</small></div><span class="est ab">24/5</span></div></div>';
  $("ecoSes").innerHTML = h;
}


/* ---------- análisis de impacto, hechos recientes, Finviz y grupos ---------- */
let listaAn = (t, arr, col, tick) => arr && arr.length ? `<div><small>${t}:</small> <span style="color:${col}">${tick ? arr.map(x => `<span class="tk" data-t="${x}">${x}</span>`).join("") : arr.join(" · ")}</span></div>` : "";
function bloqueAn(tit, b){
  if (!b) return "";
  return `<div class="anb"><b>${tit}</b><div>${b.txt}</div>${listaAn("Sectores que ganan", b.gana, "var(--verde)")}${listaAn("Sectores que pierden", b.pierde, "var(--rojo)")}${listaAn("Empresas favorecidas", b.emp_gana, "var(--verde)", 1)}${listaAn("Empresas presionadas", b.emp_pierde, "var(--rojo)", 1)}</div>`;
}
function htmlAnalisis(a){
  if (!a) return '<div class="suave">Sin análisis para este evento.</div>';
  return `<div class="suave">${a.que}</div>${bloqueAn("Si sale MAYOR de lo esperado", a.si_mayor)}${bloqueAn("Si sale MENOR de lo esperado", a.si_menor)}<div class="suave" style="margin-top:6px">Lectura general de cómo suele reaccionar el mercado; no es una predicción ni una recomendación.</div>`;
}
document.addEventListener("click", e => { const t = e.target.closest(".tk"); if (t){ e.stopPropagation(); abrirFicha(t.dataset.t); } });
async function cargarRec(){
  if (!$("ecoRec").innerHTML) $("ecoRec").innerHTML = '<div class="caja suave">Cargando…</div>';
  let r; try { r = await (await fetch("/api/recientes")).json(); } catch(e){ $("ecoRec").innerHTML = '<div class="caja suave">No se pudo cargar. Si la app estaba dormida, espera un minuto.</div>'; return; }
  $("ecoRec").innerHTML = `<div class="caja"><h2>Lo que acaba de suceder</h2><div class="suave">Consultado el ${r.consultado} en: ${r.fuentes.join(", ")}. Toca un hecho para ver su impacto.</div>` +
    r.eventos.map(ev => `<div class="rec"><div class="fila" style="justify-content:space-between"><b>${ev.titulo}</b><small>${new Date(ev.fecha+"T12:00:00").toLocaleDateString("es-CO",{day:"numeric",month:"short"})}</small></div><div style="margin-top:4px">${ev.resultado}</div><div class="suave" style="margin-top:4px">${ev.contexto}</div>${bloqueAn("Impacto", ev.analisis)}</div>`).join("") + "</div>";
}
const kpiH = (a, b) => `<div class="kpi"><small>${a}</small><b style="font-size:15px">${b}</b></div>`;
const RECOM = r => r == null ? "--" : r <= 1.5 ? "Compra fuerte" : r <= 2.5 ? "Compra" : r <= 3.5 ? "Mantener" : r <= 4.5 ? "Venta" : "Venta fuerte";
const esAccionUS = t => /^[A-Z][A-Z0-9\-]*$/.test(t) && !/-USD$/.test(t);
const fvCache = {};
async function pedirFinviz(t){
  if (fvCache[t]) return fvCache[t];
  let r; try { r = await (await fetch("/api/finviz?simbolo=" + encodeURIComponent(t))).json(); } catch(e){ r = {error: "No se pudo consultar Finviz."}; }
  if (!r.error) fvCache[t] = r; return r;
}
function htmlFinviz(f){
  const dp = f.objetivo && f.precio ? (f.objetivo / f.precio - 1) * 100 : null, p = x => x == null ? "--" : pcc(x);
  return `<div class="kg">${kpiH("Precio objetivo analistas", f.objetivo == null ? "--" : fmt(f.objetivo) + (dp != null ? " (" + pct(dp) + ")" : ""))}${kpiH("Recomendación", RECOM(f.recom) + (f.recom ? " · " + f.recom : ""))}
  ${kpiH("P/E · P/E futuro", num(f.pe) + " · " + num(f.pe_fwd))}${kpiH("PEG · P/S · P/B", num(f.peg) + " · " + num(f.ps) + " · " + num(f.pb))}
  ${kpiH("ROE · Margen neto", (f.roe == null ? "--" : num(f.roe) + "%") + " · " + (f.margen == null ? "--" : num(f.margen) + "%"))}${kpiH("Deuda / Capital", num(f.deuda, 2))}
  ${kpiH("Beta · ATR", num(f.beta, 2) + " · " + num(f.atr, 2))}${kpiH("RSI 14 (Finviz)", num(f.rsi))}
  ${kpiH("vs SMA 20 / 50 / 200", p(f.sma20) + " / " + p(f.sma50) + " / " + p(f.sma200))}${kpiH("Posición corta (short float)", f.short == null ? "--" : num(f.short) + "%")}
  ${kpiH("Insiders · Instituciones", (f.insiders == null ? "--" : num(f.insiders) + "%") + " · " + (f.inst == null ? "--" : num(f.inst) + "%"))}${kpiH("Próximos resultados", f.resultados || "--")}
  ${Object.entries(f.rend || {}).map(([k, v]) => kpiH(k, p(v))).join("")}</div>
  ${f.perfil && f.perfil.length ? `<div class="suave" style="margin-top:8px">${f.perfil.join(" · ")}</div>` : ""}
  ${f.noticias && f.noticias.length ? `<div style="margin-top:8px"><b>Noticias (Finviz)</b>${f.noticias.slice(0, 6).map(n => `<div style="padding:5px 0;border-bottom:1px solid var(--borde);font-size:12.5px"><a href="${n.url}" target="_blank" rel="noopener" style="color:inherit">${n.titulo_es && n.titulo_es !== n.titulo ? n.titulo_es + `<br><small class="suave">${n.titulo}</small>` : n.titulo}</a> <small class="suave">${n.fuente}</small></div>`).join("")}</div>` : ""}
  <div class="suave" style="margin-top:6px">Fuente: <a href="${f.url}" target="_blank" rel="noopener" style="color:inherit">Finviz</a> (se actualiza cada hora).</div>`;
}
let fvAct = null;
async function cargarFvGrafico(){
  const t = simbolo; fvAct = null; try { dibujarNiveles(); } catch(e){}
  if (!esAccionUS(t)){ $("cajaFv").style.display = "none"; return; }
  $("cajaFv").style.display = ""; $("fvCont").innerHTML = '<div class="suave">Consultando Finviz…</div>';
  const r = await pedirFinviz(t); if (t !== simbolo) return;
  if (r.error){ $("fvCont").innerHTML = `<div class="suave">${r.error}</div>`; return; }
  fvAct = r; $("fvCont").innerHTML = htmlFinviz(r); try { dibujarNiveles(); } catch(e){}
}
let fgDatos = null;
async function cargarGrupos(){
  const g = $("fgTipo").value; $("fgEstado").textContent = "Consultando Finviz…"; $("fgCont").innerHTML = "";
  let r; try { r = await (await fetch("/api/finviz/grupos?g=" + g)).json(); } catch(e){ r = {error: "No se pudo consultar."}; }
  if (g !== $("fgTipo").value) return;
  if (r.error){ fgDatos = null; $("fgEstado").textContent = r.error; return; }
  fgDatos = r.grupos; pintarGrupos();
}
function pintarGrupos(){
  if (!fgDatos) return; const k = $("fgPer").value, v = fgDatos.filter(x => x[k] != null).sort((a, b) => b[k] - a[k]).slice(0, 40), mx = Math.max(...v.map(x => Math.abs(x[k])), 0.01);
  $("fgEstado").textContent = `${v.length} grupos · rendimiento ${$("fgPer").selectedOptions[0].text.toLowerCase()} (Finviz)`;
  $("fgCont").innerHTML = v.map(x => `<div class="fgf"><span>${x.nombre}</span><span><div class="fgb" style="width:${Math.max(2, Math.abs(x[k]) / mx * 100)}%;background:${x[k] >= 0 ? "#2ecc8f" : "#ef5b6b"}"></div></span><span style="text-align:right">${pcc(x[k])}</span></div>`).join("");
}
$("fgTipo").onchange = cargarGrupos; $("fgPer").onchange = pintarGrupos;

/* ---------- economía por sectores ---------- */
let ecoToken = 0;
const fmtMacroN = (n, u) => u.includes("%") ? n.toFixed(2)+"%" : (u==="miles" || Math.abs(n)>=1000) ? Math.round(n).toLocaleString("es-CO") : n.toFixed(2);
async function cargarEco(){
  const token = ++ecoToken; let r;
  if (!$("ecoCont").innerHTML) $("ecoCont").innerHTML = '<div class="caja suave">Cargando…</div>';
  try { r = await (await fetch("/api/economia")).json(); } catch(e){ $("ecoCont").innerHTML = '<div class="caja suave">No se pudo cargar. Si la app estaba dormida, espera un minuto.</div>'; return; }
  if (token !== ecoToken) return;
  let h = "";
  if (r.macro && r.macro.length){
    h += '<div class="sech">Datos de la economía de EE.UU.</div>';
    h += r.macro.map(sec => `<div class="caja"><h2>${sec.sector}</h2>${sec.filas.map(f=>`<div class="er2"><span>${f.nombre}<small>${f.fecha}</small></span><span><b>${fmtMacroN(f.valor,f.unidad)}</b></span><span class="suave">ant. ${fmtMacroN(f.previo,f.unidad)}</span></div>`).join("")}</div>`).join("");
    h += '<div class="suave" style="margin:6px 2px">Fuente: FRED (Reserva Federal de St. Louis). Cada dato se publica a su propio ritmo.</div>';
  } else h += '<div class="caja suave">Los datos de inflación, empleo y tasas no respondieron ahora (FRED). Los mercados por sector sí se muestran abajo.</div>';
  h += '<div class="sech">Mercados por sector</div>';
  h += r.mercados.map(sec => `<div class="caja"><h2>${sec.sector}</h2><div class="er h"><span>Activo</span><span>Precio</span><span>1 día</span><span>1 mes</span><span>Año</span></div>${sec.filas.map(f=>`<div class="er" data-t="${f.t}" style="cursor:pointer"><span>${f.nombre}</span><span>${f.precio==null?"--":fmt(f.precio)}</span><span>${pcc(f.c1d)}</span><span>${pcc(f.c1m)}</span><span>${pcc(f.cytd)}</span></div>`).join("")}</div>`).join("");
  if (r.pendientes > 0) h += `<div class="suave" style="margin:6px 2px">Cargando datos… faltan ${r.pendientes}</div>`;
  $("ecoCont").innerHTML = h;
  $("ecoCont").querySelectorAll(".er[data-t]").forEach(e => e.onclick = () => ir("grafico", e.dataset.t));
  if (r.pendientes > 0) setTimeout(() => { if (token === ecoToken && vista==="eco") cargarEco(); }, 3000);
}

/* ---------- broker ---------- */
let brk = LS("brk", {nombre:"IQ Option", url:"https://iqoption.com/pwa/traderoom", lista:"", mapa:{}}), catalogo = null;
brk.cats = brk.cats || null; brk.info = brk.info || null;
const norm = x => (x||"").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g,"").replace(/\botc\b/g,"").replace(/[^a-z0-9]/g,"");
const ALIAS = {gold:"GC=F", oro:"GC=F", silver:"SI=F", plata:"SI=F", crudeoil:"CL=F", petroleo:"CL=F", brent:"BZ=F", naturalgas:"NG=F", gasnatural:"NG=F", us30:"^DJI", dowjones:"^DJI", spx500:"^GSPC", us500:"^GSPC", sp500:"^GSPC", nasdaq:"^IXIC", us100:"^IXIC", nas100:"^IXIC", germany30:"^GDAXI", dax:"^GDAXI", uk100:"^FTSE", jp225:"^N225", copper:"HG=F", cobre:"HG=F", platinum:"PL=F", platino:"PL=F", dollarindex:"DX-Y.NYB"};
const brokerDe = t => brk.mapa[t];
const clavesActivo = a => [...new Set([norm(a.t.replace(/-USD$|=X$|=F$/,"").replace(/^\^/,"")), norm(a.nombre)])].filter(x => x.length >= 2);
async function asegurarCatalogo(){ if (!catalogo) catalogo = await (await fetch("/api/catalogo")).json(); return catalogo; }
const STOP = new Set(["otc","etf","etfs","usd","cfd","stock","stocks","index","margin","binary"]);
function candidatos(L){
  const c = [norm(L)];
  (L.match(/\b[A-Z][A-Z0-9.\-]{1,9}\b/g) || []).forEach(x => { const n = norm(x); if (n && !STOP.has(n)) c.push(n); });
  (L.match(/\b[A-Z]{3}\/[A-Z]{3}\b/g) || []).forEach(x => c.push(norm(x)));
  return [...new Set(c.filter(Boolean))];
}
async function sincronizarBroker(){
  const cat = await asegurarCatalogo(), lineas = brk.lista.split(/[\n,;\t]+/).map(x=>x.trim()).filter(Boolean), mapa = Object.assign({}, brk.mapa), sin = [], revisar = []; let nuevos = 0;
  for (const L of lineas){
    const otc = /otc/i.test(L), limpio = L.replace(/\s*otc\s*/ig," ").trim(); let hit = [];
    const cands = candidatos(L); let via = 0;
    for (const n of cands){
      hit = cat.filter(a => clavesActivo(a).includes(n)); if (hit.length) break;
      if (ALIAS[n]){ hit = cat.filter(a => a.t === ALIAS[n]); if (hit.length) break; }
      via++;
    }
    if (hit.length && via > 0) revisar.push(L.slice(0,38) + " → " + hit[0].t.replace(/-USD$|=X$|=F$/,""));
    const n0 = norm(L);
    if (!hit.length && n0.length >= 4) hit = cat.filter(a => { const nn = norm(a.nombre); return nn.length >= 4 && (nn.includes(n0) || n0.includes(nn)); }).slice(0,1);
    if (hit.length) hit.forEach(a => { if (!mapa[a.t]) nuevos++; mapa[a.t] = Object.assign({}, mapa[a.t] || {}, {n:limpio, otc:(mapa[a.t] && mapa[a.t].otc) || otc}); }); else sin.push(L);
  }
  brk.mapa = mapa; GS("brk", brk); return {total:lineas.length, ok:Object.keys(mapa).length, nuevos, sin, revisar};
}
function brkInfo(t){
  const b = brokerDe(t); if (!b) return ""; const k = brk.cats && brk.cats[b.cat];
  return `<div class="kpi" style="margin-top:10px"><small>${brk.nombre}</small><b style="font-size:14px">✔ «${b.n}»${b.cat?" · "+b.cat:""}${b.lev?" · ×"+b.lev:""}${b.otc?" · también OTC":""}</b>${k?`<small style="margin-top:4px">${[k.horario, k.spread && ("Spread: "+k.spread)].filter(Boolean).join(" · ")}</small>`:""}${b.fuente?`<small>Fuente: ${b.fuente}</small>`:""}</div>`;
}
function pintarBrkResumen(){
  const r = brk.info; if (!r){ $("brkResumen").innerHTML = ""; return; }
  $("brkResumen").innerHTML = `<div class="suave">Datos de las páginas públicas de ${brk.nombre} (consultadas el ${r.fecha}):</div>` +
    Object.entries(r.categorias).map(([k,v]) => `<div class="mvs"><b>${k}</b> · ${v.cantidad}<div class="suave">${[v.horario, v.lev && ("Apalancamiento: "+v.lev), v.spread && ("Spread: "+v.spread)].filter(Boolean).join(" · ")}</div></div>`).join("") +
    `<div class="suave" style="margin-top:6px">${r.general.map(x => "• "+x).join("<br>")}</div>` +
    `<div class="suave" style="margin-top:6px">La lista completa solo se ve dentro de la plataforma; aquí se cargan los activos que sí aparecen en sus páginas públicas.</div>` +
    `<div class="suave" style="margin-top:6px">Fuentes: ${r.fuentes.map(([t,u]) => `<a href="${u}" target="_blank" rel="noopener" style="color:var(--azul)">${t}</a>`).join(" · ")}</div>`;
}
$("brkCargar").onclick = async () => {
  $("brkMsg").textContent = "Cargando…";
  try {
    const r = await (await fetch("/api/broker/iq")).json();
    brk.nombre = r.nombre; brk.cats = r.categorias; brk.info = {fecha:r.fecha, categorias:r.categorias, general:r.general, fuentes:r.fuentes};
    Object.entries(r.activos).forEach(([t,v]) => { brk.mapa[t] = Object.assign({}, brk.mapa[t] || {}, v); });
    GS("brk", brk); pintarBroker(); pintarBrkTag(); if (vista==="visor") renderVisor();
    const c = {}; Object.values(r.activos).forEach(v => c[v.cat] = (c[v.cat]||0) + 1);
    $("brkMsg").textContent = `${Object.keys(r.activos).length} activos de ${r.nombre} enlazados con la app: ` + Object.entries(c).map(([k,n]) => `${k} ${n}`).join(", ") + ".";
    $("brkNo").textContent = "";
  } catch(e){ $("brkMsg").textContent = "No se pudo cargar. Intenta de nuevo."; }
};
function pintarBroker(){ $("brkNombre").value = brk.nombre; $("brkUrl").value = brk.url; $("brkLista").value = brk.lista; pintarBrkResumen(); }
function pintarBrkTag(){
  const b = brokerDe(simbolo);
  if (!b){ $("brkTag").textContent = Object.keys(brk.mapa).length ? `No aparece en tu lista de ${brk.nombre}` : ""; return; }
  const k = brk.cats && brk.cats[b.cat];
  $("brkTag").textContent = `✔ ${brk.nombre}: «${b.n}»${b.cat?" · "+b.cat:""}${b.lev?" · ×"+b.lev:""}${b.otc?" · también OTC":""}${k && k.horario ? " · "+k.horario : ""}`;
}
$("brkSync").onclick = async () => {
  brk.nombre = $("brkNombre").value.trim() || "Broker"; brk.url = $("brkUrl").value.trim(); brk.lista = $("brkLista").value; $("brkMsg").textContent = "Sincronizando…";
  try { const r = await sincronizarBroker(); $("brkMsg").textContent = `${r.nuevos} activos nuevos enlazados (${r.ok} en total; ${r.total} líneas leídas).`;
    $("brkNo").textContent = (r.sin.length ? `Sin coincidencia (${r.sin.length}): ` + r.sin.slice(0,40).join(", ") + (r.sin.length>40?"…":"") + ". " : "") + (r.revisar.length ? `Revisa estas coincidencias por ticker dentro de la línea (${r.revisar.length}): ` + r.revisar.slice(0,25).join(" · ") : ""); pintarBrkTag(); if (vista==="visor") renderVisor(); }
  catch(e){ $("brkMsg").textContent = "No se pudo sincronizar. Intenta de nuevo."; }
};
$("brkLimpiar").onclick = () => { if (confirm("¿Borrar todo lo del broker (lista y activos enlazados)?")){ brk.lista = ""; brk.mapa = {}; brk.info = null; brk.cats = null; GS("brk", brk); pintarBroker(); pintarBrkTag(); $("brkMsg").textContent = "Lista borrada."; $("brkNo").textContent = ""; } };
$("brkAbrir").onclick = () => { const u = $("brkUrl").value.trim() || brk.url; if (u) window.open(u, "_blank"); };

/* ---------- historial importado (MetaTrader 4 / 5) ---------- */
let fuente = "yahoo";
const fechaCorta = t => new Date(t*1000).toISOString().slice(0,10);
const IDB = {
  db: null,
  async abrir(){ if (this.db) return this.db; return this.db = await new Promise((res,rej) => { const r = indexedDB.open("mercados", 1); r.onupgradeneeded = () => r.result.createObjectStore("imp", {keyPath:"key"}); r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error); }); },
  async hacer(modo, fn){ const db = await this.abrir(); return new Promise((res,rej) => { const t = db.transaction("imp", modo), req = fn(t.objectStore("imp")); t.oncomplete = () => res(req && req.result); t.onerror = () => rej(t.error); }); },
  poner(v){ return this.hacer("readwrite", o => o.put(v)); }, leer(k){ return this.hacer("readonly", o => o.get(k)); },
  todos(){ return this.hacer("readonly", o => o.getAll()); }, borrar(k){ return this.hacer("readwrite", o => o.delete(k)); }
};
function parsearInvesting(texto){
  const lineas = texto.replace(/^\uFEFF/,"").trim().split(/\r?\n/);
  const es = /^"?fecha/i.test(lineas[0]);
  if (!es && !/^"?date"?,"?price/i.test(lineas[0])) return null;
  const num = x => { x = (x||"").trim(); const f = {K:1e3,M:1e6,B:1e9}[x.slice(-1).toUpperCase()] || 1;
    return parseFloat(es ? x.replace(/\./g,"").replace(",",".") : x.replace(/,/g,"")) * f; };
  const velas = [];
  for (const l of lineas.slice(1)){
    const c = (l.match(/"[^"]*"/g) || []).map(x => x.slice(1,-1)); if (c.length < 5) continue;
    const p = c[0].split(/[.\/-]/).map(Number);
    const time = Date.UTC(p[2], (es ? p[1] : p[0]) - 1, es ? p[0] : p[1]) / 1000;
    const [close,open,high,low] = c.slice(1,5).map(num);
    if ([time,open,high,low,close].every(Number.isFinite)) velas.push({time,open,high,low,close,volume:num(c[5])||0});
  }
  return velas.sort((a,b) => a.time - b.time);
}
function parsearMT(texto, offH){
  const lineas = texto.split(/\r?\n/).filter(l => l.trim()); if (!lineas.length) return [];
  const sep = lineas[0].includes("\t") ? "\t" : lineas[0].includes(";") ? ";" : ",", out = [];
  for (const l of lineas){
    const c = l.split(sep).map(x => x.trim().replace(/^"|"$/g,"")), m = (c[0]||"").match(/^(\d{4})[.\-\/](\d{2})[.\-\/](\d{2})(?:[ T](\d{1,2}):(\d{2})(?::(\d{2}))?)?/); if (!m) continue;
    let h = m[4], mi = m[5], se = m[6], idx = 1;
    if (h == null && c[1] && /^\d{1,2}:\d{2}/.test(c[1])){ const t = c[1].match(/^(\d{1,2}):(\d{2})(?::(\d{2}))?/); h = t[1]; mi = t[2]; se = t[3]; idx = 2; }
    const num = k => parseFloat((c[k]||"").replace(",",".")), o = num(idx), hi = num(idx+1), lo = num(idx+2), cl = num(idx+3), vol = num(idx+4);
    if ([o,hi,lo,cl].some(isNaN)) continue;
    out.push({time: Date.UTC(+m[1], +m[2]-1, +m[3], +(h||0), +(mi||0), +(se||0))/1000 - offH*3600, open:o, high:hi, low:lo, close:cl, volume:isNaN(vol)?0:vol});
  }
  out.sort((a,b) => a.time - b.time); const r = []; let u = -1; for (const x of out) if (x.time !== u){ r.push(x); u = x.time; } return r;
}
$("impArchivo").onchange = async e => {
  const f = e.target.files[0]; e.target.value = ""; if (!f) return;
  if (esSeg(tf)){ alert("Elige una temporalidad M1 o mayor para importar."); return; }
  if (f.size > 60e6){ alert("El archivo es muy grande para el celular (más de 60 MB). Exporta una temporalidad mayor (por ejemplo H1 o D1) o un rango más corto."); return; }
  const texto = await f.text(), inv = parsearInvesting(texto);
  if (inv && !["D1","S1","MES"].includes(tf)){ alert("Ese archivo de Investing es de precios por día, semana o mes. Elige D1, S1 o MES."); return; }
  const off = inv ? 0 : parseFloat((prompt("Diferencia horaria del servidor de tu broker respecto a UTC, en horas (por ejemplo 2 o 3). Si no sabes, deja 0.", "0") || "0").replace(",", ".")) || 0;
  $("aviso").textContent = "Leyendo archivo…"; const v = inv || parsearMT(texto, off);
  if (v.length < 10){ $("aviso").textContent = ""; alert("No pude leer velas en ese archivo. Debe ser un CSV exportado de MetaTrader (fecha, hora, apertura, máximo, mínimo, cierre, volumen)."); return; }
  try { await IDB.poner({key: simbolo+"|"+tf, simbolo, tf, velas: v, n: v.length, desde: v[0].time, hasta: v[v.length-1].time}); }
  catch(err){ $("aviso").textContent = ""; alert("No hubo espacio para guardar ese historial en el celular."); return; }
  $("aviso").textContent = `Importadas ${v.length} velas de ${simbolo} (${tf}).`; fuente = "imp"; chipsDib(); cargar();
};
async function listarImportados(){
  let l = []; try { l = await IDB.todos(); } catch(e){}
  $("impLista").innerHTML = l.length ? l.map(x => `<div class="alerta"><span><b>${x.simbolo.replace("-USD","")}</b> · ${x.tf} <span class="suave">${x.n.toLocaleString("es-CO")} velas · ${fechaCorta(x.desde)} a ${fechaCorta(x.hasta)}</span></span><button onclick="borrarImp('${x.key}')">Borrar</button></div>`).join("") : '<div class="suave">Todavía no has importado nada.</div>';
}
window.borrarImp = async k => { await IDB.borrar(k); listarImportados(); };

/* ---------- widget de Investing.com ---------- */
function verInvesting(){
  $("invBtn").style.display = "none";
  $("invCaja").innerHTML = `<iframe title="Calendario económico de Investing.com" loading="lazy" style="width:100%;height:480px;border:0;background:#fff;margin-top:8px" src="https://sslecal2.investing.com?columns=exc_flags,exc_currency,exc_importance,exc_actual,exc_forecast,exc_previous&importance=2,3&features=datepicker,timezone&countries=5,72&calType=week&lang=4"></iframe><div class="suave">Calendario proporcionado por <a href="https://es.investing.com/" target="_blank" rel="nofollow noopener" style="color:inherit">Investing.com</a></div>`;
}
$("invBtn").onclick = () => { localStorage.setItem("invOk","1"); verInvesting(); };
if (localStorage.getItem("invOk")) verInvesting();

/* ---------- instalación como app ---------- */
let evInst = null;
window.addEventListener("beforeinstallprompt", e => { e.preventDefault(); evInst = e; $("btnInstalar").style.display = ""; });
$("btnInstalar").onclick = async () => { if (!evInst) return; evInst.prompt(); await evInst.userChoice; evInst = null; $("btnInstalar").style.display = "none"; };
window.addEventListener("appinstalled", () => { $("btnInstalar").style.display = "none"; });
if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});

/* ---------- arranque ---------- */
(async()=>{
  mercados = await (await fetch("/api/mercados")).json();
  $("pills").innerHTML = Object.keys(mercados).map(m=>`<button class="pill" data-m="${m}">${m}</button>`).join("");
  document.querySelectorAll(".pill").forEach(p => p.onclick = () => elegirMercado(p.dataset.m));
  $("activo").onchange = e => cambiarActivo(e.target.value);
  document.querySelectorAll("#nav button[data-v]").forEach(b => b.onclick = () => ir(b.dataset.v));
  $("mapaTipo").innerHTML = `<optgroup label="Mapas">${MAPAS.map(([k,t])=>`<option value="${k}">${t}</option>`).join("")}</optgroup><optgroup label="Grupos">${GRUPOS.map(([k,t])=>`<option value="${k}">${t}</option>`).join("")}</optgroup>`;
  llenarPeriodo($("mapaPeriodo"), PERIODOS, mapaPeriodo); $("mapaTipo").value = mapaTipo;
  const segmentoDe = m => SEGMENTOS.some(x=>x[0]===m) ? m : "todas";  // la lista sigue al mapa
  mvSeg = segmentoDe(mapaTipo);
  const recargarMapa = () => { mvSeg = segmentoDe(mapaTipo); $("mvSeg").value = mvSeg; mvDatos = []; $("mvCont").innerHTML = ""; guardarPrefs(); datosMapa = []; $("mapa").innerHTML = ""; cargarMapa(); cargarMovers(); };
  $("mapaTipo").onchange = () => { mapaTipo = $("mapaTipo").value; recargarMapa(); };
  $("mapaPeriodo").onchange = () => { let v = $("mapaPeriodo").value; if (v==="custom"){ const c = pedirPeriodoPersonalizado(); if (!c){ llenarPeriodo($("mapaPeriodo"), PERIODOS, mapaPeriodo); return; } v = c; }
    mapaPeriodo = v; llenarPeriodo($("mapaPeriodo"), PERIODOS, mapaPeriodo); recargarMapa(); };
  $("mvSeg").innerHTML = SEGMENTOS.map(([k,t])=>`<option value="${k}">${t}</option>`).join(""); $("mvSeg").value = mvSeg;
  $("mvSeg").onchange = () => { mapaTipo = $("mvSeg").value; $("mapaTipo").value = mapaTipo; recargarMapa(); };
  $("mvVista").onchange = () => { mvVista = $("mvVista").value; renderMovers(); };
  $("vPeriodo").onchange = () => { let v = $("vPeriodo").value; if (v==="custom"){ const c = pedirPeriodoPersonalizado(); if (!c){ llenarPeriodo($("vPeriodo"), periodosPara(vTipo), vPeriodo); return; } v = c; }
    vPeriodo = v; llenarPeriodo($("vPeriodo"), periodosPara(vTipo), vPeriodo); visorDatos.forEach(r => r.cp = null); vOrden = {k:"cp", dir:-1}; renderVisor(); cargarVisor(); };
  $("vSoloBrk").onchange = () => { vSoloBrk = $("vSoloBrk").checked; renderVisor(); };
  window.addEventListener("resize", () => { if (vista==="inicio") dibujarMapa(); });
  chipsTf(); chipsTipo(); chipsInd(); chipsDib(); chipsVisor(); dibujarAlertas(); pintarSaldoSim(); pintarBroker();
  ir("inicio");
  setInterval(() => { vigilar();
    if (vista==="inicio") cargarInicio();
    else if (vista==="grafico" && chart){ if (esSeg(tf)) pedirAnalisis("M1"); else cargar(); }
    else if (vista==="eco") mostrarEco();
    else if (vista==="visor" && !visorDatos.length) cargarVisor(); }, 30000);
})();
