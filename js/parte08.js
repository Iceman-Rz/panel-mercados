
(()=>{
const aviso=[...document.querySelectorAll("p.suave")].find(p=>p.textContent.startsWith("Las señales son")); if(aviso)aviso.before($("v_slides"));
const ORD=[["sube","Mayor % primero"],["baja","Menor % primero"],["caro","Mayor precio"],["barato","Menor precio"],["nombre","Nombre"]];
const F={sube:(a,b)=>(b.cambio??-1e9)-(a.cambio??-1e9),baja:(a,b)=>(a.cambio??1e9)-(b.cambio??1e9),caro:(a,b)=>(b.precio||0)-(a.precio||0),barato:(a,b)=>(a.precio??1e12)-(b.precio??1e12),nombre:(a,b)=>a.nombre.localeCompare(b.nombre)};
const opts=(l,v)=>l.map(([k,t])=>`<option value="${k}" ${k===v?"selected":""}>${t}</option>`).join("");
const pers=PERIODOS.filter(p=>p[0]!=="post");
async function traer(seg,per,vigente,pintar){
  let r; try{r=await(await fetch(`/api/mapa?tipo=${seg}&periodo=${encodeURIComponent(per)}`)).json();}catch(e){r=null;}
  if(!vigente())return; pintar(r);
  if(r&&r.pendientes>0)setTimeout(()=>{if(vigente())traer(seg,per,vigente,pintar)},3000);
}
function resumen(l){
  const c=l.filter(d=>d.cambio!=null); if(!c.length)return "Sin datos todavía.";
  const s=[...c].sort(F.sube), prom=c.reduce((a,d)=>a+d.cambio,0)/c.length;
  return `${l.length} activos · ${c.filter(d=>d.cambio>0).length} suben, ${c.filter(d=>d.cambio<0).length} bajan · promedio ${pct(prom)}<br>Mejor: <b>${esc(s[0].nombre)}</b> ${pct(s[0].cambio)} · Peor: <b>${esc(s.at(-1).nombre)}</b> ${pct(s.at(-1).cambio)}`;
}
/* ventana de información: lista completa o un grupo */
let turno=0;
function explorar(titulo,seg,per,grupo){
  const x=$("xp"); let datos=[],ord="sube",q="",pend=0,error=false; x.style.display="block";
  x.innerHTML=`<button class="chip" id="xX">✕ Cerrar</button><h2>${esc(titulo)}</h2><div class="mapasel"><select id="xP">${opts(pers,per)}</select><select id="xO">${opts(ORD,ord)}</select></div><input id="xQ" placeholder="Buscar empresa" style="width:100%"><p class="suave" id="xI"></p><div id="xL"></div>`;
  const pintar=()=>{
    const l=datos.filter(d=>(d.nombre+d.t).toLowerCase().includes(q)).sort(F[ord]);
    $("xI").innerHTML=error?"No se pudo cargar.":resumen(l)+(pend?` · faltan ${pend}`:"");
    $("xL").innerHTML=l.map(d=>`<div class="xr" data-t="${esc(d.t)}"><span><b>${esc(d.nombre)}</b><br><small class="suave">${esc(d.t)} · ${esc(d.industria||d.sector||"")}</small></span><span style="text-align:right">${fmt(d.precio)}<br><span class="${cls(d.cambio||0)}">${pct(d.cambio)}</span></span></div>`).join("");
  };
  const cargar=()=>{const yo=++turno; datos=[]; $("xI").textContent="Cargando…"; $("xL").innerHTML="";
    traer(seg,per,()=>yo===turno,r=>{error=!r; if(r){datos=r.datos.filter(d=>!grupo||d.grupo===grupo||d.sector===grupo); pend=r.pendientes;} pintar();});};
  $("xX").onclick=()=>{turno++;x.style.display="none"};
  $("xP").onchange=e=>{per=e.target.value;cargar()}; $("xO").onchange=e=>{ord=e.target.value;pintar()}; $("xQ").oninput=e=>{q=e.target.value.toLowerCase();pintar()};
  $("xL").onclick=e=>{const f=e.target.closest(".xr"); if(f){$("xX").onclick();ir("grafico",f.dataset.t)}};
  cargar();
}
/* botones de grupos sobre el mapa */
const chips=document.createElement("div"); chips.className="xc"; $("mapa").before(chips);
const dib=dibujarMapa;
dibujarMapa=function(){ dib(); const g=mapaTipo.startsWith("g_")?[]:[...new Set(datosMapa.map(d=>d.grupo))];
  chips.innerHTML=g.map(n=>`<button class="chip" data-g="${esc(n)}">${esc(n)}</button>`).join(""); };
chips.onclick=e=>{const g=e.target.dataset.g; if(g)explorar(g,mapaTipo,mapaPeriodo,g)};
const todo=document.createElement("button"); todo.className="chip"; todo.textContent="Ver listado completo y ordenar"; $("mvEstado").before(todo);
todo.onclick=()=>explorar("Subidas y bajadas · "+$("mvSeg").selectedOptions[0].text,mvSeg,mapaPeriodo);
/* sectores de Finviz -> empresas del S&P 500 */
const SEC={"Basic Materials":"Materiales","Communication Services":"Comunicación","Consumer Cyclical":"Consumo cíclico","Consumer Defensive":"Consumo básico","Energy":"Energía","Financial":"Finanzas","Healthcare":"Salud","Industrials":"Industriales","Real Estate":"Inmobiliario","Technology":"Tecnología","Utilities":"Servicios públicos"};
$("fgCont").onclick=e=>{const n=e.target.closest(".fgf")?.firstElementChild.textContent.trim(); if(SEC[n])explorar(SEC[n]+" · S&P 500","sp500","1d",SEC[n])};
/* pestaña Deslizables */
let sd=[],st=0;
$("slSeg").innerHTML=opts(SEGMENTOS,"sp500"); $("slPer").innerHTML=opts(pers,"1d"); $("slOrd").innerHTML=opts(ORD,"sube");
function pintarSl(){
  const g={}; [...sd].sort(F[$("slOrd").value]).forEach(d=>(g[d.grupo]=g[d.grupo]||[]).push(d));
  $("slCont").innerHTML=Object.entries(g).map(([n,l])=>`<h2 style="margin:14px 0 0">${esc(n)} <small class="suave">${l.length}</small></h2><div class="xc">${l.map(d=>`<div class="xt" data-t="${esc(d.t)}"><small>${esc(d.nombre)}</small><b>${fmt(d.precio)}</b><br><span class="${cls(d.cambio||0)}">${pct(d.cambio)}</span></div>`).join("")}</div>`).join("");
}
function cargarSl(){const yo=++st; sd=[]; $("slCont").innerHTML=""; $("slEst").textContent="Cargando…";
  traer($("slSeg").value,$("slPer").value,()=>yo===st,r=>{if(!r){$("slEst").textContent="No se pudo cargar.";return;} sd=r.datos; $("slEst").textContent=r.pendientes?`Faltan ${r.pendientes} de ${r.total}`:`${r.total} activos`; pintarSl();});}
$("slSeg").onchange=$("slPer").onchange=cargarSl; $("slOrd").onchange=pintarSl;
$("slCont").onclick=e=>{const c=e.target.closest(".xt"); if(c)ir("grafico",c.dataset.t)};
/* explicación del gráfico */
const caja=document.createElement("div"); caja.className="caja"; caja.innerHTML='<button class="chip">¿Qué estoy viendo?</button><div></div>'; $("v_grafico").append(caja);
caja.firstChild.onclick=async()=>{const out=caja.lastChild; out.textContent="Analizando…";
  try{const d=await(await fetch(`/api/analisis?simbolo=${encodeURIComponent(simbolo)}&tf=D1`)).json(); if(d.error)throw d.error;
    out.innerHTML=`<p><b>Las velas:</b> cada una es un periodo. Verde: cerró más arriba de donde abrió. Roja: cerró más abajo. Las líneas finas marcan el máximo y el mínimo.</p><p><b>Tendencia:</b> 5 min ${d.tendencias.M5}, 15 min ${d.tendencias.M15}, 1 hora ${d.tendencias.H1}.</p><p><b>Lectura en velas diarias:</b> ${esc(d.decision.motivo)}</p><p><b>Techo</b> ${fmt(d.decision.techo)} y <b>piso</b> ${fmt(d.decision.piso)}: los extremos de las 20 velas anteriores.</p><p class="suave">Es una explicación educativa, no una recomendación de inversión.</p>`;
  }catch(e){out.textContent="No hay suficientes datos para explicarlo ahora."}};
/* menú */
const nav=document.querySelector("#nav>div"), ref=nav.children[1];
[["mapa","▦","Mapa"],["slides","⇆","Deslizar"]].forEach(([v,i,t])=>{const b=document.createElement("button"); b.dataset.v=v; b.innerHTML=`<span style="font-size:18px">${i}</span>${t}`; b.onclick=()=>ir(v); nav.insertBefore(b,ref);});
const base=ir;
ir=function(v,s){ const propia=v==="mapa"||v==="slides"; turno++; $("xp").style.display="none"; $("v_slides").style.display="none";
  base(propia?"inicio":v,s);
  [...$("v_inicio").children].forEach(c=>{ if(c.id!=="cajaFavs") c.style.display = v!=="mapa"||c.contains($("mapa"))?"":"none"; });
  if(v==="mapa"){$("cajaFavs").style.display="none"; dibujarMapa();}
  if(v==="slides"){vista="slides"; $("v_inicio").style.display="none"; $("v_senales").style.display="none"; $("v_slides").style.display=""; if(!sd.length)cargarSl();}
  if(propia)document.querySelectorAll("#nav button").forEach(b=>b.classList.toggle("on",b.dataset.v===v));
};
})();
