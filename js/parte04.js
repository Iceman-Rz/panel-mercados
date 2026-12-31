
let SEC=null; const secListo=fetch("/api/sectores").then(r=>r.json()).then(d=>SEC=d).catch(()=>{});
const go=(t,n)=>`<span class="go" data-t="${t}">${n||t}</span>`;
/* explicaciones de Finviz */
const GLOS={"Precio objetivo":"Promedio del precio que esperan los analistas, normalmente a 12 meses. No es garantía.","Recomendación":"Opinión promedio de analistas: 1 es compra fuerte y 5 venta fuerte.","P/E":"Cuántas veces pagas la ganancia anual por acción. El futuro usa ganancias esperadas. Se compara dentro del mismo sector.","PEG":"PEG: P/E ajustado por crecimiento (cerca de 1 suele verse razonable). P/S: precio frente a ventas. P/B: precio frente a valor en libros.","ROE":"ROE: ganancia sobre el dinero de los accionistas. Margen neto: cuánto queda de cada 100 vendidos.","Deuda":"Deuda frente al capital propio. Más alto significa más endeudamiento y más riesgo.","Beta":"Beta: cuánto se mueve frente al mercado (mayor a 1, más brusco). ATR: movimiento promedio diario en precio.","RSI":"Fuerza reciente de 0 a 100. Sobre 70 suele llamarse sobrecompra; bajo 30, sobreventa.","vs SMA":"Distancia del precio a su promedio de 20, 50 y 200 días. Positivo: está por encima (tendencia favorable).","Posición corta":"Porcentaje de acciones apostadas a la baja. Alto indica pesimismo y posibles rebotes bruscos.","Insiders":"Porcentaje en manos de directivos y de grandes fondos.","Próximos resultados":"Fecha del siguiente informe de ganancias. Suele haber saltos fuertes."};
document.addEventListener("click",e=>{
  const g=e.target.closest(".go"); if(g){e.stopPropagation(); return ir("grafico",g.dataset.t);}
  const s=e.target.closest(".sc"); if(s){e.stopPropagation(); const d=s.parentElement.nextElementSibling; d.innerHTML=d.dataset.s===s.dataset.s&&d.innerHTML?"":empresasDe(s.dataset.s); d.dataset.s=s.dataset.s; return;}
  const k=e.target.closest("#fvCont .kpi,#fcFv .kpi"), x=$("expl");
  if(k){const n=k.querySelector("small").textContent, key=Object.keys(GLOS).find(q=>n.startsWith(q)); x.innerHTML=`<b>${n}: ${k.querySelector("b").textContent}</b><div>${GLOS[key]||"Cuánto ha subido o bajado el precio en ese periodo."}</div><small class="suave">Toca fuera para cerrar.</small>`; x.style.display="block";} else x.style.display="none";
},true);
/* sectores y empresas */
function empresasDe(n){
  if(!SEC) return "Cargando, toca de nuevo.";
  const fijos={"Oro":["GLD","GC=F"],"Dólar":["EURUSD=X","USDCOP=X"],"Bonos":["TLT","IEF","BND"],"Cripto":["BTC-USD","ETH-USD","COIN"],"Pequeñas":["IWM"]};
  const f=Object.keys(fijos).find(k=>n.includes(k)); if(f) return fijos[f].map(t=>go(t)).join("");
  const base=n.split(" (")[0].replace(" regionales","").replace("Tecnología de crecimiento","Tecnología").replace("Inmobiliario","Inmobiliario").replace("Software","Software de");
  const l=Object.entries(SEC.sectores).flatMap(([s,v])=>v.filter(x=>s===base||x.i.startsWith(base)));
  return l.slice(0,15).map(x=>go(x.t,x.n)).join("")||"Sin empresas clasificadas en este grupo.";
}
listaAn=(t,arr,col,tick)=>arr&&arr.length?`<div><small>${t} (toca para ver):</small><div style="color:${col}">${arr.map(x=>tick?go(x,(SEC&&Object.values(SEC.sectores).flat().find(y=>y.t===x)||{}).n):`<span class="sc" data-s="${x}">${x}</span>`).join("")}</div><div></div></div>`:"";
const MAS={"Caída de Wall":"Cuando suben las tasas, las ganancias que se esperan en el futuro valen menos hoy, por eso sufren más las empresas de crecimiento. Las dudas sobre la IA suman presión porque pocas empresas pesan mucho en los índices.","IPC":"El IPC mide cuánto suben los precios al consumidor. La cifra subyacente quita alimentos y energía y muestra la tendencia de fondo, que es la que más mira la Fed.","Decisión de tasas":"La tasa de la Fed marca el costo del crédito. Al subirla se enfrían el consumo y la inversión para frenar la inflación, y el dólar suele fortalecerse.","empleo":"El informe de empleo muestra la salud de la economía. Si cae, puede haber menos consumo; el problema es que con inflación alta la Fed tiene menos margen para ayudar.","Venta masiva":"Una venta masiva ocurre cuando muchos salen a la vez. Los sectores ligados a la misma historia caen juntos, aunque sus negocios sean distintos."};
const rec0=cargarRec; cargarRec=async function(){await secListo; await rec0(); $("ecoRec").querySelectorAll(".rec").forEach(r=>{const k=Object.keys(MAS).find(q=>r.querySelector("b").textContent.includes(q)); if(k) r.children[2].insertAdjacentHTML("afterend",`<div style="margin-top:4px"><b>Qué significa: </b>${MAS[k]}</div>`);});};
/* sucesos en el calendario */
const SUCESOS=[["14–15 dic","Cumbre del G20 en Miami","Puede traer anuncios de comercio. Vigila exportadoras y el dólar.",["Semiconductores","Fabricantes de autos"]],["15 dic","Precios al productor (EE.UU.)","Anticipa presiones de inflación.",["Tecnología","Bancos"]],["16 dic","Ventas minoristas (EE.UU.) e inflación del Reino Unido","Mide la fuerza del consumo.",["Consumo cíclico","Consumo básico"]],["17 dic","Banco de Inglaterra y Banco Central Europeo","El mercado espera alzas de 0,25 puntos. Una sorpresa movería euro y libra.",["Bancos","Inmobiliario"]],["18 dic","Banco de Japón y vencimiento trimestral de opciones y futuros","Se espera alza en Japón. El vencimiento puede subir volumen y volatilidad.",["Bancos","Semiconductores"]]];
const cal0=renderCal; renderCal=function(){cal0(); $("ecoCal").insertAdjacentHTML("afterbegin",`<div class="caja"><h2>Sucesos de impacto · semana del 14 al 18 de diciembre 2026</h2>${SUCESOS.map(s=>`<div style="padding:8px 0"><b>${s[0]} · ${s[1]}</b><div class="suave">${s[2]}</div>${listaAn("Sectores sensibles",s[3],"var(--texto)")}</div>`).join("")}</div>`);};
/* tiras de materias primas y sectores en Inicio */
let tirasHechas=false;
async function tiras(){
  await secListo; if(!SEC||tirasHechas) return; tirasHechas=true;
  const G={}; SEC.materias.forEach(m=>(G["Materias primas · "+m.g]=G["Materias primas · "+m.g]||[]).push(m));
  Object.entries(SEC.sectores).forEach(([s,v])=>G[s]=v.slice(0,12));
  const obs=new IntersectionObserver(es=>es.forEach(async en=>{ if(!en.isIntersecting) return; const el=en.target; obs.unobserve(el);
    const l=G[el.dataset.g]; let q={}; try{q=await(await fetch("/api/cotizaciones?simbolos="+encodeURIComponent(l.map(x=>x.t).join(",")))).json();}catch(e){}
    el.innerHTML=l.map(x=>{const c=q[x.t]||{};return `<div class="rs go" data-t="${x.t}"><small>${x.n}</small><b>${c.precio!=null?fmt(c.precio):"--"}</b><span class="${cls(c.cambio||0)}">${c.cambio!=null?pct(c.cambio):"--"}</span></div>`;}).join("");}));
  if(document.readyState==="loading") await new Promise(r=>addEventListener("DOMContentLoaded",r)); let p=document.createElement("h2"); p.textContent="Materias primas y líderes · hoy"; $("v_slides").append(p); Object.keys(G).forEach(n=>{const d=document.createElement("div"); d.innerHTML=`<h2 style="font-size:14px;margin-top:10px">${n}</h2><div class="tira" data-g="${n}"><span class="suave">Cargando…</span></div>`; p.after(d); p=d; obs.observe(d.lastChild);});
  document.head.insertAdjacentHTML("beforeend",`<style>.tira .rs.go{border:1px solid var(--borde);border-radius:12px;padding:8px 12px;margin:0;flex:0 0 auto}.tira .rs.go>*{display:block}</style>`);
}
tiras();
/* resultados por sesión de bolsa */
const resS={};
function pintaRes(l){
  if(!l.length) return "Sin datos por ahora.";
  const o=[...l].sort((a,b)=>Math.abs(b.cambio)-Math.abs(a.cambio));
  return `<div class="suave">Último dato: ${new Date(Math.max(...l.map(x=>x.fecha))*1000).toLocaleDateString("es-CO")}</div>`+o.map(x=>`<div>${go(x.t)} <span class="${cls(x.cambio)}">${pct(x.cambio)}</span>${x.volat>1.5?` ⚡ Volatilidad ${x.volat.toFixed(1)}x`:""}${x.vol>1.5?` 📊 Volumen ${x.vol.toFixed(1)}x`:""}</div>`).join("");
}
const ses0=renderSesiones; renderSesiones=function(){ses0(); $("ecoSes").querySelectorAll(".caja").forEach(c=>{const t=c.querySelector("h2"); if(!t||/Forex|Otros/.test(t.textContent)) return;
  c.querySelectorAll(".ses").forEach(r=>{const n=r.querySelector("b").textContent, d=document.createElement("div"); d.innerHTML=resS[n]||`<button class="mini">Ver resultados y alertas</button>`; r.after(d);
    d.onclick=async e=>{if(!e.target.closest("button"))return; d.textContent="Consultando…"; try{resS[n]=pintaRes(await(await fetch("/api/sesion?c="+encodeURIComponent(n))).json()); d.innerHTML=resS[n];}catch(x){d.innerHTML='<button class="mini">Reintentar</button>';}};});});};
/* más segmentos de noticias */
const KW={"Materias primas":/petróleo|crudo|oil|oro\b|gold|cobre|copper|café|coffee|gas natural|OPEP|OPEC/i,"Forex":/dólar|dollar|euro\b|yen|libra|divisa|currenc/i,"Renta fija":/bono|bond|treasur|rendimiento|yield/i,"Índices":/S&P|Nasdaq|Dow|Wall Street|Nikkei|DAX/i,"ETF":/\bETF/i,"Tecnología":/\b(IA|AI)\b|tecnolog|tech|chip|semicond|Nvidia|Apple|Microsoft/i,"Finanzas":/banco|bank|JPMorgan|Goldman/i,"Energía":/energ|petrol|oil|Exxon|Chevron/i,"Salud":/salud|health|pharma|farmac|drug/i};
Object.keys(KW).forEach(k=>$("nCat").add(new Option(k)));
$("nCat").insertAdjacentHTML("afterend",`<div class="tira" id="nChips">${[...$("nCat").options].map(o=>`<button class="chip" data-c="${o.value}">${o.text}</button>`).join("")}</div>`); $("nCat").style.display="none";
$("nChips").onclick=e=>{const b=e.target.closest(".chip"); if(!b)return; $("nCat").value=b.dataset.c; $("nChips").querySelectorAll(".chip").forEach(x=>x.classList.toggle("on",x===b)); pintarNoticias();};
const pn0=pintarNoticias; pintarNoticias=function(){const c=$("nCat").value; if(!nDatos||!KW[c]) return pn0(); const all=nDatos.noticias; nDatos.noticias=all.filter(n=>KW[c].test(n.titulo+" "+n.resumen)).map(n=>({...n,cat:c})); pn0(); nDatos.noticias=all;};
