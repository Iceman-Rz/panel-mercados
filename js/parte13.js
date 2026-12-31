
(()=>{
const q=id=>document.getElementById(id), h=s=>String(s).replace(/[&<>"]/g,c=>"&#"+c.charCodeAt(0)+";");
const get=u=>fetch(u).then(r=>r.json());
// Vista móvil / escritorio
const meta=document.querySelector('meta[name=viewport]'), orig=meta.content, tel=screen.width<800, b=q("btnVista");
let alt=localStorage.getItem("vistaAlt")==="1";
function vista(){const movil=tel?!alt:alt; meta.content=tel&&alt?"width=1200":orig; document.body.classList.toggle("vmovil",!tel&&alt); b.textContent=movil?"🖥️ Ver escritorio":"📱 Ver móvil";}
b.onclick=()=>{alt=!alt; localStorage.setItem("vistaAlt",alt?"1":"0"); vista(); dispatchEvent(new Event("resize"));}; vista();
// Combinar estrategias + backtest
const EST=[["ema_adx","EMA 20/50+ADX"],["rsi_div","RSI divergencia"],["macd","MACD"],["bb_sq","Bollinger"],["ruptura","Ruptura + volumen"],["ichimoku","Ichimoku"],["vwap","VWAP"],["smc","SMC"],["supertrend","Supertrend"],["reversion","Reversión Z"],["estoc","Estocástico"],["c50200","EMA 50/200"]];
const lab=document.createElement("div"); lab.className="caja lab";
lab.innerHTML='<h2>🧪 Combinar y probar estrategias</h2><div>'+EST.map(e=>`<label><input type="checkbox" value="${e[0]}"> ${e[1]}</label>`).join("")+'</div><div class="mapasel"><select id="lbTf">'+["M5","M15","H1","H4","D1","S1"].map(t=>`<option ${t==="D1"?"selected":""}>${t}</option>`).join("")+'</select><select id="lbModo"><option value="todas">Deben coincidir todas</option><option value="mayoria">Basta la mayoría</option></select></div><button class="mini" id="lbGo">Calcular y hacer backtest</button><div id="lbOut" class="suave"></div>';
q("cajaTerm").after(lab);
q("lbGo").onclick=async()=>{const ids=[...lab.querySelectorAll("input:checked")].map(i=>i.value), o=q("lbOut"); if(!ids.length){o.textContent="Marca al menos una.";return}
 o.textContent="Calculando, puede tardar un poco…";
 try{const d=await get(`/api/combinar?simbolo=${encodeURIComponent(simbolo)}&tf=${q("lbTf").value}&modo=${q("lbModo").value}&ids=${ids}`); if(d.error){o.textContent=d.error;return}
  const x=d.bt, v=n=>n==null?"—":n;
  o.innerHTML=`<p><b>${h(simbolo)}: ${d.temp}/100 ${d.semaforo.emoji} ${d.semaforo.nombre}</b><br>${d.compra} de ${d.n} a favor de compra · ${d.venta} de venta</p>`+(x.error?h(x.error):`<p><b>Backtest (${x.velas} velas)</b><br>Operaciones: ${x.operaciones} · Acierto: ${v(x.acierto)}%<br>Resultado: ${x.retorno}% · Peor caída: ${x.caida_max}%<br>Factor de ganancia: ${v(x.factor)}</p>`+(x.operaciones<30?"<p>⚠️ Menos de 30 operaciones: muy pocas para confiar.</p>":""));
  const t=q("lbTf").value; if(x.marcas&&x.marcas.length){const m=document.createElement("button"); m.className="mini"; m.textContent="Ver entradas en el gráfico"; m.onclick=()=>{if(tf!==t){alert("Pon el gráfico en "+t+" y vuelve a tocar.");return} serie.setMarkers(x.marcas); q("cajaTerm").scrollIntoView({behavior:"smooth"})}; o.append(m)}
 }catch(e){o.textContent="El servidor no respondió. Intenta otra vez."}};
// Pulso tocable
const P=q("hPulso"), det=document.createElement("div");
if(P){const U=[["sp500","S&P 500"],["ndx100","Nasdaq 100"],["dow30","Dow Jones"],["r2000","Russell 2000"],["mundo","Mundo"],["etfs","ETFs"],["cripto","Cripto"],["futuros","Futuros"]];
 det.style.display="none"; det.innerHTML='<div class="mapasel"><select id="pdU">'+U.map(u=>`<option value="${u[0]}">${u[1]}</option>`).join("")+'</select><select id="pdS"></select></div><div id="pdR"></div><div id="pdL" class="suave"></div>'; P.append(det);
 P.querySelector("h2").append(" · toca para ver ▾");
 let datos=[];
 const pinta=()=>{const sec=q("pdS").value, base=datos.filter(d=>d.cambio!=null&&(!sec||d.sector===sec)), l=[...base].sort((x,y)=>y.cambio-x.cambio);
  const up=base.filter(d=>d.cambio>0).length, pc=base.length?Math.round(up/base.length*100):0, tit=pc>=60?"🟢 Predominan las subidas":pc<=40?"🔴 Predominan las bajadas":"🟡 Mercado dividido";
  const col=c=>c>0?"#10b981":c<0?"#f43f5e":"inherit", sg=c=>(c>0?"+":"")+(+c).toFixed(2)+"%";
  const f=d=>`<div style="display:flex;justify-content:space-between;gap:8px;padding:4px 0;border-bottom:1px solid #8883"><span><b>${h(d.nombre&&d.nombre!==d.t?d.nombre:d.etq||d.t)}</b> <small>${h(d.etq||d.t)}</small><br><small><i>${h(d.sector||"")}</i></small></span><b style="color:${col(d.cambio)}">(${sg(d.cambio)})</b></div>`;
  q("pdR").innerHTML=base.length?`<b>${sec?"Pulso del sector "+h(sec):"Pulso del universo"}: ${tit}</b><div class="hb"><i style="width:${pc}%"></i></div><small>${up} suben y ${base.length-up} bajan o siguen igual, de ${base.length}</small>`:"";
  q("pdL").innerHTML=l.length?`<p><b>▲ Subiendo</b></p>${l.filter(d=>d.cambio>0).slice(0,10).map(f).join("")||"—"}<p><b>▼ Bajando</b></p>${l.filter(d=>d.cambio<0).slice(-10).reverse().map(f).join("")||"—"}`:"Sin datos todavía.";};
 const carga=async()=>{q("pdL").textContent="Cargando…"; try{datos=(await get(`/api/mapa?tipo=${q("pdU").value}&periodo=1d`)).datos; q("pdS").innerHTML='<option value="">Todos los sectores</option>'+[...new Set(datos.map(d=>d.sector).filter(Boolean))].sort().map(s=>`<option>${h(s)}</option>`).join(""); pinta()}catch(e){q("pdL").textContent="No pude cargar. Toca de nuevo."}};
 setInterval(()=>{if(!det.style.display&&!document.hidden)carga()},60000);
 q("pdU").onchange=carga; q("pdS").onchange=pinta;
 P.onclick=e=>{if(det.contains(e.target))return; det.style.display=det.style.display?"":"none"; if(!det.style.display)carga()};
}
// Filtro de sector en mayores subidas/bajadas
if(q("mvVista")&&typeof renderMovers==="function"){
 const ms=document.createElement("select"); ms.id="mvSec"; ms.innerHTML='<option value="">Todos los sectores</option>'; q("mvVista").after(ms);
 const orig=renderMovers; let conocidos="";
 window.renderMovers=function(){const full=mvDatos, sec=ms.value;
  const lista=[...new Set(full.map(d=>d.sector).filter(Boolean))].sort(); const k=lista.join("|");
  if(k!==conocidos){conocidos=k; ms.innerHTML='<option value="">Todos los sectores</option>'+lista.map(x=>`<option ${x===sec?"selected":""}>${h(x)}</option>`).join("")}
  mvDatos=sec?full.filter(d=>d.sector===sec):full; try{orig()}finally{mvDatos=full}};
 ms.onchange=()=>renderMovers();
}
// Más mercados en "Para revisar hoy"
get("/api/mercados").then(m=>{const s=q("hrM"); if(!s)return; const v=s.value;
 s.innerHTML='<optgroup label="Escanear un grupo">'+Object.keys(m).map(x=>`<option value="${h(x)}">${h(x)}</option>`).join("")+'</optgroup>'+Object.entries(m).map(([g,l])=>`<optgroup label="${h(g)}: ver un activo">`+l.map(a=>`<option value="s:${h(a.simbolo)}">${h(a.nombre)} (${h(a.simbolo)})</option>`).join("")+'</optgroup>').join("");
 if(m[v])s.value=v; let ult=s.value; const escanear=s.onchange;
 s.onchange=()=>{if(s.value.startsWith("s:")){const a=s.value.slice(2); s.value=ult; ir("grafico",a)}else{ult=s.value; escanear()}};}).catch(()=>{});
// Noticias del activo que se ve en el gráfico
const caj=document.createElement("div"); caj.className="caja"; q("cajaTerm").before(caj); let visto="";
async function noticiasActivo(){ if(simbolo===visto)return; const s=visto=simbolo; caj.innerHTML=`<h2>📰 Noticias de ${h(s)}</h2><div class="suave">Cargando…</div>`;
 try{const d=await get("/api/noticias_activo?simbolo="+encodeURIComponent(s)); if(s!==visto)return; const m=d.mov;
  caj.innerHTML=`<h2>📰 Noticias de ${h(s)}</h2>`+(m?`<p><b>${m.grande?"⚠️ Movimiento grande":"Movimiento normal"}: ${m.cambio>0?"+":""}${m.cambio.toFixed(2)}%</b> en la última vela diaria</p>`:"")+(d.noticias.map(n=>`<p><a href="${h(n.url)}" target="_blank" rel="noopener">${h(n.titulo)}</a><br><small>${new Date(n.t*1000).toLocaleString("es-CO")}</small></p>`).join("")||'<p class="suave">No encontré noticias ahora.</p>')+'<p class="suave">Que una noticia coincida con un movimiento no prueba que lo haya causado.</p>';
 }catch(e){visto=""; caj.querySelector("div")&&(caj.querySelector("div").textContent="No pude cargar las noticias.")}}
setInterval(noticiasActivo,2000);
})();
