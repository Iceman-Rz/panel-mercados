
(()=>{
const ini=$("v_inicio"), caja=id=>{let e=$(id); while(e&&e.parentElement!==ini)e=e.parentElement; return e};
const nueva=(id,html)=>{const d=document.createElement("div"); d.className="caja"; d.id=id; d.innerHTML=html; return d};
const mapa=caja("mapa"), movs=caja("mvCont"), fz=caja("fgCont"), favs=caja("favs");
const pulso=nueva("hPulso",'<h2>💓 Pulso del mercado</h2><div id="hpT" class="suave">Tomando el pulso…</div>');
const radar=nueva("hRadar",'<h2>🎯 Para revisar hoy</h2><div class="mapasel"><select id="hrM"><option>Acciones</option><option>Cripto</option></select></div><div id="hrT"></div><p class="suave">Para analizar, no son órdenes de compra o venta.</p>');
const news=nueva("hNews",'<h2>⚠️ Ojo con esto</h2><div id="hnT" class="suave">Buscando noticias…</div>');
[pulso,favs,radar,movs,news,fz].forEach(c=>{if(c)ini.append(c)});
/* temporalidad de subidas y bajadas (antes solo estaba en el mapa) */
const per=$("mapaPeriodo").cloneNode(true); per.id="mvPer"; per.style.width="100%"; per.innerHTML=PERIODOS.map(p=>`<option value="${p[0]}">${p[1]}</option>`).join(""); per.value=mapaPeriodo; $("mvEstado").before(per);
per.onchange=()=>{$("mapaPeriodo").value=per.value; $("mapaPeriodo").dispatchEvent(new Event("change"))};
const j=async u=>(await fetch(u)).json();
async function hPulso(n=0){
  try{const r=await j("/api/mapa?tipo=sp500&periodo=1d"), c=r.datos.filter(d=>d.cambio!=null); if(!c.length)throw 0;
    const up=c.filter(d=>d.cambio>0).length, pc=Math.round(up/c.length*100);
    $("hpT").className=""; $("hpT").innerHTML=`<b class="g">${pc>=60?"🟢 Predominan las subidas":pc<=40?"🔴 Predominan las bajadas":"🟡 Mercado dividido"}</b><div class="hb"><i style="width:${pc}%"></i></div><div class="suave">${up} suben y ${c.length-up} bajan o siguen igual, de ${c.length} acciones del S&P 500 con datos · último día</div>`;
    if(r.pendientes&&n<20)setTimeout(()=>hPulso(n+1),4000);
  }catch(e){if(n<5)setTimeout(()=>hPulso(n+1),5000); else $("hpT").textContent="No pude tomar el pulso ahora."}
}
let turno=0;
async function hRadar(n=0,yo=++turno){
  const m=$("hrM").value; if(!n)$("hrT").innerHTML='<div class="suave">Escaneando…</div>';
  try{const d=await j(`/api/scanner?mercado=${m}&tf=D1`); if(yo!==turno)return; if(d.error)throw 0;
    const l=[...d.listo,...d.radar].slice(0,3);
    $("hrT").innerHTML=l.map(f=>`<button class="hf" data-s="${limpio(f.simbolo)}"><span class="hn"><b>${limpio(f.nombre)}</b><b>${f.cumplimiento}%</b></span><span class="suave">${f.lado==="compra"?"▲":"▼"} ${limpio(f.lado)} · ${limpio(f.estrategia)} · ver gráfico</span></button>`).join("")||`<div class="suave">${d.parcial?"Todavía calculando…":"Nada destacado ahora. Esperar también es una decisión."}</div>`;
    if(d.parcial&&n<4)setTimeout(()=>{if(yo===turno)hRadar(n+1,yo)},2500);
  }catch(e){if(yo===turno)$("hrT").innerHTML='<div class="suave">El radar no respondió. Cambia el mercado para reintentar.</div>'}
}
$("hrM").onchange=()=>hRadar();
$("hrT").onclick=e=>{const b=e.target.closest(".hf"); if(b)ir("grafico",b.dataset.s)};
async function hNews(){
  try{const d=await j("/api/noticias"), l=[...d.noticias].sort((a,b)=>(b.t||0)-(a.t||0)).slice(0,4);
    $("hnT").className=""; $("hnT").innerHTML=l.map(x=>`<a class="hf" target="_blank" rel="noopener" href="${/^https?:/.test(x.url)?limpio(x.url):"#"}"><b>${limpio(x.titulo)}</b><br><span class="suave">${limpio(x.fuente)}</span></a>`).join("")||'<div class="suave">Sin noticias por ahora.</div>';
  }catch(e){$("hnT").textContent="No pude cargar las noticias."}
}
let ultimo=0; const cargar=()=>{if(Date.now()-ultimo<3e5)return; ultimo=Date.now(); hPulso(); hRadar(); hNews()};
const base=ir;
ir=function(v,s){base(v,s); mapa.style.display=v==="mapa"?"":"none"; if(v==="mapa")dibujarMapa(); if(v==="inicio")cargar();};
mapa.style.display="none"; cargar();
})();
