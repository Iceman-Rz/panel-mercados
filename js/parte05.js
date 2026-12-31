
const limpio=s=>String(s??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
async function verPerfil(t){
  const p=$("perf"); p.style.display="block"; p.innerHTML="Consultando "+limpio(t)+"…";
  try{const d=await(await fetch("/api/perfil?simbolo="+encodeURIComponent(t))).json();
  p.innerHTML=`<button class="mini" id="pfX">Cerrar</button> <button class="mini" id="pfG">Ver gráfico</button><h2 style="margin-top:12px">${limpio(d.nombre)} (${limpio(t)})</h2><div class="suave">${[d.sector,d.industria,d.pais].filter(Boolean).map(limpio).join(" · ")}${d.empleados?" · "+d.empleados.toLocaleString("es-CO")+" empleados":""}</div><p style="margin:10px 0">${limpio(d.descripcion)||"No hay descripción disponible en este momento."}</p>${/^https?:/.test(d.web)?`<a href="${limpio(d.web)}" target="_blank" rel="noopener">Página de la empresa</a>`:""}<div class="caja" id="pfFv" hidden></div>`;
  }catch(e){p.innerHTML='<button class="mini" id="pfX">Cerrar</button> No se pudo consultar.';}
  $("pfX").onclick=()=>p.style.display="none";
  if($("pfG")) $("pfG").onclick=()=>{p.style.display="none"; ir("grafico",t);};
  if($("pfG")&&esAccionUS(t)){const f=await pedirFinviz(t), c=$("pfFv"); if(c&&!f.error){c.hidden=false; c.id="fcFv"; c.innerHTML=htmlFinviz(f);}}
}
/* explorador Russell, en Visor */
let ru={i:"r1000",s:"",q:"",p:0,n:0};
$("v_visor").insertAdjacentHTML("afterbegin",`<div class="caja"><h2>Russell completo</h2><div class="mapasel"><select id="ruI"><option value="r1000">Russell 1000</option><option value="r2000">Russell 2000</option></select><select id="ruS"></select></div><input id="ruQ" placeholder="Buscar nombre o código" style="width:100%;margin-top:6px"><button class="mini" id="ruVer">Ver lista</button><div id="ruL"></div></div>`);
async function ruCargar(){
  const L=$("ruL"), n=++ru.n; L.innerHTML='<div class="suave">Cargando…</div>';
  let d; try{d=await(await fetch("/api/russell?"+new URLSearchParams({i:ru.i,s:ru.s,q:ru.q,p:ru.p}))).json();}catch(e){L.innerHTML="No se pudo cargar. Intenta de nuevo."; return;}
  if(n!==ru.n) return;
  if(!d.sectores.length){L.innerHTML="Falta el archivo russell.csv en el repositorio."; return;}
  $("ruS").innerHTML='<option value="">Todos los sectores</option>'+d.sectores.map(s=>`<option ${s===ru.s?"selected":""}>${s}</option>`).join("");
  L.innerHTML=`<div class="suave">${d.total} empresas · página ${ru.p+1} de ${Math.max(1,Math.ceil(d.total/20))} · composición al 11 dic 2026</div>`+d.filas.map(x=>`<div class="ru" data-t="${x.t}"><span><b>${x.t}</b><small>${limpio(x.n)} · ${x.s}</small></span><span style="text-align:right">${x.precio!=null?fmt(x.precio):"--"}<small class="${cls(x.cambio||0)}">${x.cambio!=null?pct(x.cambio):""}</small></span></div>`).join("")+`<button class="mini" id="ruA" ${ru.p?"":"disabled"}>Anterior</button> <button class="mini" id="ruD" ${(ru.p+1)*20<d.total?"":"disabled"}>Siguiente</button>`;
  L.querySelectorAll(".ru").forEach(e=>e.onclick=()=>verPerfil(e.dataset.t));
  $("ruA").onclick=()=>{ru.p--;ruCargar();}; $("ruD").onclick=()=>{ru.p++;ruCargar();};
}
$("ruVer").onclick=ruCargar;
$("ruI").onchange=e=>{ru.i=e.target.value;ru.s="";ru.p=0;ruCargar();};
$("ruS").onchange=e=>{ru.s=e.target.value;ru.p=0;ruCargar();};
let ruT; $("ruQ").oninput=e=>{clearTimeout(ruT); ruT=setTimeout(()=>{ru.q=e.target.value.trim();ru.p=0;ruCargar();},500);};
/* sesiones: nombre de empresa y ficha */
pintaRes=function(l){
  if(!l.length) return "Sin datos por ahora.";
  return `<div class="suave">Último dato: ${new Date(Math.max(...l.map(x=>x.fecha))*1000).toLocaleDateString("es-CO")}</div>`+[...l].sort((a,b)=>Math.abs(b.cambio)-Math.abs(a.cambio)).map(x=>`<div class="ru pf" data-t="${x.t}"><span><b>${limpio(x.n)}</b><small>${x.t}${x.volat>1.5?` · ⚡ Volatilidad ${x.volat.toFixed(1)}x`:""}${x.vol>1.5?` · 📊 Volumen ${x.vol.toFixed(1)}x`:""}</small></span><span style="text-align:right">${fmt(x.precio)}<small class="${cls(x.cambio)}">${pct(x.cambio)}</small></span></div>`).join("");
};
document.addEventListener("click",e=>{const r=e.target.closest(".pf"); if(r){e.stopPropagation(); verPerfil(r.dataset.t);}},true);
