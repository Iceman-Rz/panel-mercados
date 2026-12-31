(()=>{
const G=[["acciones","Acciones"],["cripto","Cripto"],["etf","ETF"],["forex","Forex"],["futuros","Futuros"],["bonos","Renta fija"],["indices","Índices"]];
const T=[["top","Top"],["mov","Tendencia"],["sube","Ganadoras"],["baja","Perdedoras"],["vol","Volumen"]];
const C={};
let sk=null,sd=-1,act=null,tf="D1",ch=null,m=0,g="acciones",t="top",p=0,q="",D=[],n=0,timer;
const css=`#xp{position:fixed;inset:0 0 62px;z-index:40;overflow:auto;background:#07051a;color:#ece9fb;padding:calc(12px + env(safe-area-inset-top)) 12px 24px;display:none}
#xp .w{max-width:1100px;margin:auto}#xp .r{display:flex;gap:6px;overflow-x:auto;margin:10px 0}
#xp button{background:#17123a;color:#cfc8f5;border:1px solid #2c2462;border-radius:20px;padding:7px 14px;white-space:nowrap}#xp button.on{background:#6d4fe0;color:#fff}
#xp input{width:100%;background:#120e2e;border:1px solid #2c2462;border-radius:10px;padding:10px;color:#fff}
#xp .c{display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:10px;margin:10px 0}
#xp .k{background:linear-gradient(150deg,#1b1444,#0d0a24 60%);border:1px solid #2a2259;border-radius:14px;padding:12px}
#xp .f{display:flex;gap:8px;align-items:center;justify-content:space-between;padding:6px 0;cursor:pointer}#xp .f b{flex:1;overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
#xp table{width:100%;border-collapse:collapse;white-space:nowrap}#xp td,#xp th{padding:9px;text-align:right;border-bottom:1px solid #1d1844}#xp td:first-child,#xp th:first-child{text-align:left}#xp tbody tr{cursor:pointer}
#xp .up{color:#3ee08f}#xp .dn{color:#ff5f73}#xp .bar{height:8px;border-radius:4px;background:#8a6cf5}`;
document.head.insertAdjacentHTML("beforeend",`<style>${css}</style>`);
const x=document.createElement("div");x.id="xp";document.body.appendChild(x);
x.innerHTML=`<div class="w"><h2>Explorar</h2><div class="r" id="xpanel"></div><div class="r" id="xg"></div><input id="xq" placeholder="Buscar activo" aria-label="Buscar activo"><div class="term"><div class="k" id="xl"></div><div class="k"><div id="xh"></div><div class="r" id="xtf"></div><div id="xch"></div></div></div><div id="xc"></div><div class="r" id="xt"></div><div class="k" style="overflow-x:auto" id="xb"></div><div class="r" id="xn"></div></div>`;
const $=i=>document.getElementById(i);
const esc=s=>String(s??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const pc=v=>v==null?"–":`<span class="${v<0?"dn":"up"}">${v>0?"+":""}${v.toFixed(2)}%</span>`;
const num=(v,d)=>v==null?"–":v.toLocaleString("es-CO",{maximumFractionDigits:d??(Math.abs(v)<10?4:2)});
const big=v=>v?Intl.NumberFormat("es-CO",{notation:"compact",maximumFractionDigits:1}).format(v):"–";
const spark=a=>{if(!a||a.length<2)return"–";const l=Math.min(...a),h=Math.max(...a);return`<svg width="80" height="24"><polyline fill="none" stroke="${a.at(-1)<a[0]?"#ff5f73":"#3ee08f"}" stroke-width="1.5" points="${a.map((v,i)=>i*80/(a.length-1)+","+(22-(v-l)/(h-l||1)*20)).join(" ")}"/></svg>`};
const orden={top:a=>a.cap||0,mov:a=>Math.abs(a.c1d||0),sube:a=>a.c1d??-1e9,baja:a=>-(a.c1d??1e9),vol:a=>a.vol||0};
const by=k=>[...D].sort((a,b)=>orden[k](b)-orden[k](a));
const fila=a=>`<div class="f" data-s="${esc(a.t)}"><b>${esc(a.nombre)}</b>${spark(a.spark)}<span>${num(a.precio)}</span>${pc(a.c1d)}</div>`;
function chips(el,l,sel,fn){el.innerHTML=l.map(([k,v])=>`<button data-k="${k}" class="${k===sel?"on":""}">${v}</button>`).join("");el.querySelectorAll("button").forEach(b=>b.onclick=()=>fn(b.dataset.k))}
function pintar(){
 chips($("xg"),G,g,k=>{g=k;p=0;D=[];act=null;D=C[g]||[];cargar()});chips($("xt"),T,t,k=>{t=k;p=0;pintar()});
 const con=D.filter(a=>a.c1d!=null),sec={};con.forEach(a=>(sec[a.sector||"Otros"]??=[]).push(a.c1d));
 const s=Object.entries(sec).map(([k,v])=>[k,v.reduce((i,j)=>i+j,0)/v.length]).sort((a,b)=>b[1]-a[1]).slice(0,10),m=Math.max(.01,...s.map(a=>Math.abs(a[1])));
 const up=con.filter(a=>a.c1d>0).length,pct=con.length?Math.round(up*100/con.length):0;
 $("xc").innerHTML=con.length?`<div class="c"><div class="k"><h3>Suben hoy</h3>${by("sube").slice(0,6).map(fila).join("")}</div><div class="k"><h3>Bajan hoy</h3>${by("baja").slice(0,6).map(fila).join("")}</div></div>
 <div class="c"><div class="k"><h3>Rendimiento por grupo</h3>${s.map(([k,v])=>`<div class="f"><b>${esc(k)}</b><div style="width:40%"><div class="bar" style="width:${Math.abs(v)/m*100}%;background:${v<0?"#ff5f73":"#8a6cf5"}"></div></div>${pc(v)}</div>`).join("")}</div>
 <div class="k" style="text-align:center"><h3>Amplitud</h3><div style="width:150px;height:150px;margin:14px auto;border-radius:50%;display:grid;place-items:center;background:radial-gradient(#120e2e 58%,transparent 60%),conic-gradient(#8a6cf5 ${pct}%,#2c2462 0)"><b>${pct}%</b></div>${up} de ${con.length} activos suben</div></div>`:"<p>Cargando datos…</p>";
 const l=by(t).filter(a=>(a.t+" "+a.nombre).toLowerCase().includes(q));
 if(sk)l.sort((a,b)=>{const u=a[sk],v=b[sk];if(u==null||v==null)return(u==null)-(v==null);return sd*(typeof u==="string"?u.localeCompare(v):u-v)});
 $("xl").innerHTML="<h3>Mercados</h3>"+l.slice(0,60).map(a=>`<div class="f" data-a="${esc(a.t)}"><b>${esc(a.nombre)}</b><span>${num(a.precio)}</span>${pc(a.c1d)}</div>`).join("");
 if(!act&&l[0])ver(l[0].t);else cab();
 const N=Math.max(1,Math.ceil(l.length/10));p=Math.min(p,N-1);
 const cap=g==="acciones"||g==="cripto",vol=g!=="forex"&&g!=="bonos";
 $("xb").innerHTML=`<table><thead><tr>${[["nombre","Activo"],["precio","Precio"],["c1d","1 día"],["c1w","1 sem."],["c1m","1 mes"],["cytd","Año"],cap&&["cap","Cap."],vol&&["vol","Volumen"],["tend","Tendencia"],[null,"Últimos 7 días"]].filter(Boolean).map(([k,v])=>`<th ${k?`data-k="${k}"`:""}>${v}${k&&k===sk?(sd<0?" ▼":" ▲"):""}</th>`).join("")}</tr></thead><tbody>${l.slice(p*10,p*10+10).map(a=>`<tr data-s="${esc(a.t)}" tabindex="0"><td><b>${esc(a.nombre)}</b> <small>${esc(a.t)}</small></td><td>${num(a.precio)}</td><td>${pc(a.c1d)}</td><td>${pc(a.c1w)}</td><td>${pc(a.c1m)}</td><td>${pc(a.cytd)}</td>${cap?`<td>${big(a.cap)}</td>`:""}${vol?`<td>${big(a.vol)}</td>`:""}<td>${a.tend||"–"}</td><td>${spark(a.spark)}</td></tr>`).join("")}</tbody></table>`;
 $("xb").querySelectorAll("th[data-k]").forEach(h=>h.onclick=()=>{sd=sk===h.dataset.k?-sd:-1;sk=h.dataset.k;p=0;pintar()});
 $("xn").innerHTML=`<button id="xa">Anterior</button><span style="align-self:center">${p+1} de ${N} (${l.length} activos)</span><button id="xs">Siguiente</button>`;
 $("xa").onclick=()=>{p=Math.max(0,p-1);pintar()};$("xs").onclick=()=>{p++;pintar()};
}
function cab(){const a=D.find(i=>i.t===act);$("xh").innerHTML=a?`<b>${esc(a.nombre)}</b> ${num(a.precio)} ${pc(a.c1d)} <small>Mín. 52 sem. ${num(a.l52)}, máx. ${num(a.h52)}</small> <button data-s="${esc(a.t)}">Análisis completo</button><p style="margin:8px 0 0;color:#909090">${esc(a.descripcion)}</p>`:""}
async function ver(sym){act=sym;cab();const id=++m;
 chips($("xtf"),[["M5","5m"],["M15","15m"],["H1","1h"],["D1","1D"]],tf,k=>{tf=k;ver(act)});
 const el=$("xch");if(ch){ch.remove();ch=null}el.textContent="Cargando gráfico…";
 try{const d=await(await fetch(`/api/analisis?simbolo=${encodeURIComponent(sym)}&tf=${tf}`)).json();if(id!==m)return;if(d.error)throw d.error;
  el.textContent="";ch=LightweightCharts.createChart(el,{autoSize:true,layout:{background:{color:"transparent"},textColor:"#9a9a9a"},grid:{vertLines:{color:"#1c1c1c"},horzLines:{color:"#1c1c1c"}},timeScale:{timeVisible:!!d.intradia}});
  ch.addCandlestickSeries({upColor:"#25a750",downColor:"#ca3f64",borderVisible:false,wickUpColor:"#25a750",wickDownColor:"#ca3f64",priceFormat:d.precio<10?{type:"price",precision:5,minMove:.00001}:{type:"price"}}).setData(d.velas);
  const vs=ch.addHistogramSeries({priceScaleId:"v",priceFormat:{type:"volume"}});ch.priceScale("v").applyOptions({scaleMargins:{top:.8,bottom:0}});
  vs.setData(d.velas.map(v=>({time:v.time,value:v.volume||0,color:v.close<v.open?"#ca3f6466":"#25a75066"})));ch.timeScale().fitContent();
 }catch(e){if(id===m)el.textContent="Sin velas para este activo en esta temporalidad."}
}
async function cargar(){
 const id=++n;clearTimeout(timer);pintar();
 try{const r=await(await fetch(`/api/visor?tipo=${g}&spark=1`)).json();if(id!==n)return;D=C[g]=r.datos;pintar();
  if(x.style.display==="block")timer=setTimeout(cargar,r.pendientes?4000:60000);
 }catch(e){if(id===n)$("xc").innerHTML="<p>No se pudieron cargar los datos. Toca el grupo para reintentar.</p>"}
}
$("xq").oninput=e=>{q=e.target.value.toLowerCase();p=0;pintar()};
const nav=document.querySelector("#nav div"),btn=document.createElement("button");
btn.innerHTML='<svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="M21 21l-5-5"/></svg>Explorar';nav.prepend(btn);
nav.addEventListener("click",e=>{const b=e.target.closest("button");if(!b)return;const on=b===btn;x.style.display=on?"block":"none";
 if(on){nav.querySelectorAll("button").forEach(o=>o.classList.toggle("on",o===btn));cargar()}else{clearTimeout(timer);b.classList.add("on");btn.classList.remove("on")}});
x.addEventListener("click",e=>{const r=e.target.closest("[data-a]");if(r){ver(r.dataset.a);return}const f=e.target.closest("[data-s]");if(!f)return;nav.querySelector('[data-v="grafico"]').click();abrir(f.dataset.s)});
x.addEventListener("keydown",e=>{if(e.key==="Enter"&&e.target.dataset.s)e.target.click()});
 chips($("xpanel"),[...nav.querySelectorAll("button[data-v]")].map(b=>[b.dataset.v,b.textContent.trim()]),"",k=>nav.querySelector(`[data-v="${k}"]`).click());
 document.head.insertAdjacentHTML("beforeend",`<style>:root{--fondo:#000;--panel:#0f0f0f;--panel2:#161616;--borde:#2a2a2a;--texto:#f2f2f2;--suave:#909090;--verde:#25a750;--rojo:#ca3f64}
.caja{border-radius:6px}th{cursor:pointer}
#xp{background:#000}#xp .w{max-width:1400px}#xp .k{background:#0f0f0f;border-color:#2a2a2a;border-radius:6px}
#xp button{background:#161616;border-color:#2a2a2a;color:#ddd;border-radius:6px}#xp button.on{background:#fff;color:#000}
#xp input{background:#161616;border-color:#2a2a2a}#xp td,#xp th{border-color:#222}
#xp .term{display:grid;grid-template-columns:320px minmax(0,1fr);gap:6px;margin:10px 0}#xl{height:500px;overflow:auto;font-size:13px}#xch{height:390px}
@media(max-width:800px){#xp .term{grid-template-columns:1fr}#xl{height:220px;order:2}}</style>`);
 document.addEventListener("click",e=>{const h=e.target.closest("th");if(!h||h.closest("#xp"))return;const tb=h.closest("table"),body=tb&&tb.tBodies[0];if(!body)return;
  const i=h.cellIndex,d=h.dataset.d==="1"?-1:1;h.dataset.d=d;
  const val=r=>(r.cells[i]?.textContent||"").trim(),n=v=>{const x=parseFloat(v.replace(/[^\d,.\-]/g,"").replace(/\.(?=\d{3}(\D|$))/g,"").replace(",","."));return x*(/B$/.test(v)?1e9:/M$/.test(v)?1e6:/K$/.test(v)?1e3:1)};
  [...body.rows].filter(r=>!r.querySelector("th")).sort((a,b)=>{const u=val(a),v=val(b),x=n(u),y=n(v);return d*(isNaN(x)||isNaN(y)?u.localeCompare(v):x-y)}).forEach(r=>body.appendChild(r))});

 /* pantalla de entrada */
 (async()=>{
  const o=document.createElement("div");o.id="intro";o.setAttribute("role","status");
  o.style.cssText="position:fixed;inset:0;z-index:9999;background:#000;color:#f2f2f2;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:14px;padding:24px;text-align:center";
  o.innerHTML=`<img src="/toro-arte.jpg" alt="Toro" style="width:min(70vw,320px);border-radius:12px"><h1 id="ip">0%</h1><div style="width:min(80vw,420px);height:8px;background:#222;border-radius:4px"><div id="ib" style="height:100%;width:0;background:#25a750;border-radius:4px"></div></div><div id="it">Preparando…</div><button id="is" style="background:none;border:0;color:#888;text-decoration:underline;padding:10px">Entrar sin esperar</button>`;
  document.body.appendChild(o);
  let salir=false,hecho=0,fallos=0;$("is").onclick=()=>{salir=true;o.remove()};
  const espera=ms=>new Promise(r=>setTimeout(r,ms));
  const pedir=async u=>{const c=new AbortController(),h=setTimeout(()=>c.abort(),55000);try{const r=await fetch(u,{signal:c.signal});if(!r.ok)throw 0;return await r.json()}finally{clearTimeout(h)}};
  const extra=[["Resumen","/api/resumen"],["Economía","/api/economia"],["Calendario","/api/calendario"],["Noticias","/api/noticias"]];
  const peso={acciones:607,cripto:24,etf:46,forex:28,futuros:34,bonos:4,indices:14},total=757+extra.length*10;
  const barra=(v,txt)=>{const q=Math.min(100,Math.floor(v*100/total));$("ip")&&($("ip").textContent=q+"%",$("ib").style.width=q+"%",$("it").textContent=txt)};
  for(const[k,nom]of G){
   let mejor=Infinity,quieto=0,r=null;
   while(!salir&&quieto<8){
    try{r=await pedir(`/api/visor?tipo=${k}&spark=1`);C[k]=r.datos;
     barra(hecho+peso[k]*(1-r.pendientes/(r.total||1)),`${nom}: ${r.total-r.pendientes} de ${r.total}`);
     if(!r.pendientes)break;
     if(r.pendientes<mejor){mejor=r.pendientes;quieto=0}else quieto++;
    }catch(e){quieto++}
    await espera(3000);
   }
   if(salir)return;
   fallos+=r?r.datos.filter(a=>a.precio==null).length:peso[k];hecho+=peso[k];
  }
  for(const[nom,u]of extra){if(salir)return;barra(hecho,nom);try{await pedir(u)}catch(e){}hecho+=10}
  barra(total,fallos?`Listo. ${fallos} activos no respondieron.`:"Todo listo");
  await espera(fallos?3000:500);o.remove();
 })();
})();
/* menú central y estética común */
(()=>{
const css=`#nav>div>button{display:none!important}#nav{z-index:9000!important}#nav>div{display:none!important}
#mbtn{display:block;margin:8px auto;padding:13px 52px;border:0;border-radius:8px;background:#fff;color:#000;font:600 16px system-ui;cursor:pointer}
#menu{position:fixed;inset:0 0 74px;z-index:8999;background:#000;overflow:auto;display:none;padding:calc(20px + env(safe-area-inset-top)) 14px}
#menu .w{max-width:900px;margin:auto}#menu h3{margin:18px 0 8px;color:#909090;font-size:14px}#menu .g{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px}
#menu .g button{text-align:left;background:#0f0f0f;border:1px solid #2a2a2a;border-radius:6px;color:#f2f2f2;padding:14px;cursor:pointer;font:600 16px system-ui}
#menu button small{display:block;color:#909090;font:13px system-ui;margin-top:4px}#menu button:hover,#menu button:focus-visible{border-color:#25a750}
#xpanel{display:none!important}body{background:#000;padding-bottom:84px}
.caja{background:#0f0f0f!important;border:1px solid #2a2a2a!important;border-radius:6px!important}.caja h2{color:#f2f2f2}
.chip{background:#161616!important;border:1px solid #2a2a2a!important;border-radius:6px!important;color:#ddd!important}.chip.on{background:#fff!important;color:#000!important}
input,select,textarea{background:#161616!important;border-color:#2a2a2a!important;border-radius:6px!important}
table{border-collapse:collapse}td,th{border-bottom:1px solid #222}.xt{background:#0f0f0f}`;
document.head.insertAdjacentHTML("beforeend",`<style>${css}</style>`);
const grupos=[["Mercados",[["explorar","Explorar","Los siete grupos de activos"],["inicio","Inicio","Tu resumen del día"],["mapa","Mapa","Mapa de calor del mercado"],["slides","Deslizar","Recorre los activos deslizando"],["visor","Visor","Lista y filtro de activos"]]],
["Análisis",[["grafico","Gráfico","Velas e indicadores"],["senales","Señales","Termómetro y radar"],["demo","Demo","Práctica sin dinero real"]]],
["Información y ajustes",[["eco","Economía","Datos y calendario"],["noticias","Noticias","Lo último del mercado"],["alertas","Más","Alertas y conexiones"]]]];
const nav=document.getElementById("nav"),m=document.createElement("div"),b=document.createElement("button");
m.id="menu";m.innerHTML='<div class="w"><h2>Menú</h2>'+grupos.map(([t,l])=>`<h3>${t}</h3><div class="g">${l.map(([k,n,d])=>`<button data-m="${k}">${n}<small>${d}</small></button>`).join("")}</div>`).join("")+'</div>';
document.body.appendChild(m);b.id="mbtn";b.textContent="Menú";b.setAttribute("aria-expanded","false");nav.appendChild(b);
const abrirMenu=v=>{m.style.display=v?"block":"none";b.setAttribute("aria-expanded",v)};
b.onclick=()=>abrirMenu(m.style.display!=="block");
document.addEventListener("keydown",e=>{if(e.key==="Escape")abrirMenu(false)});
m.onclick=e=>{const t=e.target.closest("[data-m]");if(!t)return;abrirMenu(false);
 const k=t.dataset.m,ir_=v=>[...nav.querySelectorAll("button")].find(o=>v==="explorar"?o.textContent.trim()==="Explorar":o.dataset.v===v)?.click();
 ir_(k)};
})();
/* tarjetas en Inicio, Gráfico y Señales */
document.head.insertAdjacentHTML("beforeend",`<style>@media(min-width:900px){
#v_inicio:not([style*="none"]),#v_grafico:not([style*="none"]),#v_senales [id^="sg_"]:not([style*="none"]){display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;align-items:start}
#v_inicio>*,#v_grafico>*,#v_senales [id^="sg_"]>*{grid-column:1/-1;min-width:0}
#v_inicio>.caja:not(#cajaFavs),#v_grafico>.caja,#v_senales [id^="sg_"]>.caja{grid-column:auto}
#v_grafico>*{order:0}#v_grafico>#cajaGrafico{grid-column:1/-1;order:1}#v_grafico>.caja:not(#cajaGrafico){order:2}}</style>`);
document.head.insertAdjacentHTML("beforeend",`<style>#nav #mbtn{display:block;font:600 16px system-ui;color:#000;background:#fff;border-radius:8px;padding:13px 52px}
#resumen>*{background:#0f0f0f!important;border:1px solid #2a2a2a!important;border-radius:6px!important}
#v_senales [id^="sg_"]>.caja:only-child{grid-column:1/-1}</style>`);

document.head.insertAdjacentHTML("beforeend",`<style>#sgTabs{position:sticky;top:0;z-index:5;background:#000;padding:8px 0;display:flex;gap:6px;overflow-x:auto}
.scf{background:transparent!important;border:0!important;border-bottom:1px solid #222!important;border-radius:0!important;padding:9px 2px!important;margin-top:0!important}.scf:hover{background:#161616!important}
@media(min-width:900px){#scRes{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;align-items:start}#scRes>.caja{margin-top:0}}</style>`);
