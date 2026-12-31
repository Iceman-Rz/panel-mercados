
/* mapa arriba, deslizables abajo */
$("v_inicio").prepend($("mapa").closest(".caja"),$("cajaFavs"));
/* señal e interpretación Finviz */
function senal(f){
  const F=[], add=(p,t)=>F.push([p,t]);
  [["sma20","corto plazo (20 días)"],["sma50","mediano plazo (50 días)"],["sma200","largo plazo (200 días)"]].forEach(([k,n])=>{if(f[k]!=null) add(f[k]>0?1:-1,`Tendencia de ${n}: el precio está ${Math.abs(f[k]).toFixed(1)}% ${f[k]>0?"por encima":"por debajo"} de su promedio.`);});
  if(f.rsi!=null) add(f.rsi<30?1:f.rsi>70?-1:0, f.rsi<30?"RSI bajo: ha caído mucho y podría rebotar.":f.rsi>70?"RSI alto: ha subido mucho y podría corregir.":"RSI en zona normal.");
  if(f.recom!=null) add(f.recom<=2?1:f.recom>=3.5?-1:0, f.recom<=2?"Los analistas recomiendan comprar.":f.recom>=3.5?"Los analistas recomiendan vender.":"Los analistas sugieren mantener.");
  if(f.objetivo&&f.precio){const d=(f.objetivo/f.precio-1)*100; add(d>10?1:d<0?-1:0,`El precio objetivo está ${Math.abs(d).toFixed(0)}% ${d>=0?"arriba":"abajo"} del actual.`);}
  if(F.length<3) return "";
  const s=F.reduce((a,x)=>a+x[0],0), r=s/F.length, t=r>=.45?["Señal de compra","var(--verde)"]:r<=-.45?["Señal de venta","var(--rojo)"]:["Neutral: esperar","#f5a524"];
  return `<div style="margin-bottom:12px"><b style="font-size:19px;color:${t[1]}">${t[0]}</b><div class="gau"><b style="left:calc(${(r+1)*50}% - 2px)"></b></div><div class="suave" style="display:flex;justify-content:space-between"><span>Venta</span><span>Neutral</span><span>Compra</span></div>${F.map(x=>`<div style="padding:3px 0">${x[0]>0?"🟢":x[0]<0?"🔴":"⚪"} ${x[1]}</div>`).join("")}${f.rsi!=null?`<div style="margin-top:6px">RSI ${f.rsi.toFixed(0)} de 100<div class="bar"><i style="left:0;width:${f.rsi}%;background:var(--azul)"></i></div></div>`:""}<div class="suave" style="margin-top:6px">Resumen automático de reglas simples; puede fallar y no es una recomendación de inversión. Toca cada dato de abajo para entenderlo.</div></div>`;
}
const fv0=htmlFinviz; htmlFinviz=f=>senal(f)+fv0(f);
/* Russell: orden, tabla y gráficos */
$("ruS").insertAdjacentHTML("afterend",`<select id="ruO"><option value="cap">Mayor valor</option><option value="sube">Más suben</option><option value="baja">Más bajan</option><option value="precio">Precio más alto</option><option value="nombre">Nombre A-Z</option></select>`);
ru.o="cap";
ruCargar=async function(){
  const L=$("ruL"), n=++ru.n; L.innerHTML='<div class="suave">Cargando… puede tardar unos segundos.</div>';
  let d; try{d=await(await fetch("/api/russell?"+new URLSearchParams({i:ru.i,s:ru.s,q:ru.q,p:ru.p,o:ru.o}))).json();}catch(e){L.innerHTML="No se pudo cargar. Intenta de nuevo."; return;}
  if(n!==ru.n) return;
  $("ruS").innerHTML='<option value="">Todos los sectores</option>'+d.sectores.map(s=>`<option ${s===ru.s?"selected":""}>${s}</option>`).join("");
  const m=Math.max(.1,...d.porSector.map(x=>Math.abs(x[1])));
  const graf=d.con?`<div style="margin:8px 0"><b>${d.suben} suben · ${d.bajan} bajan</b><div class="bar"><i style="left:0;width:${d.suben/d.con*100}%;background:var(--verde)"></i><i style="right:0;width:${d.bajan/d.con*100}%;background:var(--rojo)"></i></div></div>${d.porSector.map(([s,v])=>`<div style="display:grid;grid-template-columns:105px 1fr 52px;gap:6px;align-items:center;font-size:12px"><span>${s}</span><div class="bar"><i style="width:${Math.abs(v)/m*50}%;${v>=0?"left":"right"}:50%;background:var(--${v>=0?"verde":"rojo"})"></i></div><span class="${cls(v)}">${pct(v)}</span></div>`).join("")}`:'<div class="suave">Yahoo no entregó las variaciones; el orden por subidas no está disponible ahora.</div>';
  L.innerHTML=graf+`<div class="suave" style="margin-top:8px">${d.total} empresas · página ${ru.p+1} · datos de ${d.con}</div><table class="tb"><tr><th>Empresa</th><th>Precio</th><th>Cambio</th><th>Valor</th></tr>${d.filas.map(x=>`<tr class="pf" data-t="${x.t}"><td><b>${x.t}</b><br><small>${limpio(x.n.slice(0,22))}</small></td><td>${x.precio!=null?fmt(x.precio):"--"}</td><td class="${cls(x.cambio||0)}">${x.cambio!=null?pct(x.cambio):"--"}</td><td>${x.cap?capF(x.cap):"--"}</td></tr>`).join("")}</table><button class="mini" id="ruA" ${ru.p?"":"disabled"}>Anterior</button> <button class="mini" id="ruD" ${(ru.p+1)*20<d.total?"":"disabled"}>Siguiente</button>`;
  $("ruA").onclick=()=>{ru.p--;ruCargar();}; $("ruD").onclick=()=>{ru.p++;ruCargar();};
};
$("ruVer").onclick=()=>ruCargar(); $("ruO").onchange=e=>{ru.o=e.target.value;ru.p=0;ruCargar();};
/* traducción desde el celular */
const EN=/\b(the|of|and|with|after|says|its|for|from)\b/i;
async function traducir(t){
  try{const c=localStorage.getItem("tr:"+t); if(c) return c;}catch(e){}
  let r="";
  try{const d=await(await fetch("https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=es&dt=t&q="+encodeURIComponent(t.slice(0,1500)))).json(); r=d[0].map(x=>x[0]).join("");}
  catch(e){try{const d=await(await fetch("https://api.mymemory.translated.net/get?langpair=en|es&q="+encodeURIComponent(t.slice(0,480)))).json(); if(d.responseStatus==200) r=d.responseData.translatedText;}catch(x){}}
  if(r) try{localStorage.setItem("tr:"+t,r);}catch(e){}
  return r||t;
}
const vis=new IntersectionObserver(es=>es.forEach(async en=>{if(!en.isIntersecting)return; const el=en.target; vis.unobserve(el); el.textContent=await traducir(el.textContent);}));
const marcar=(root,q)=>root.querySelectorAll(q).forEach(el=>{if(!el.dataset.tr&&EN.test(el.textContent)){el.dataset.tr=1; vis.observe(el);}});
["perf","fvCont","fichaCaja"].forEach(id=>$(id)&&new MutationObserver(()=>marcar($(id),"p, a")).observe($(id),{childList:true,subtree:true}));
/* interpretación de noticias */
const NR=[
[/\bFed\b|interest rate|tasas? de interés|rate (hike|cut)|alza de tasas|banco central|central bank|\bBCE\b|\bECB\b/i,"alto","Bonos, dólar y acciones","Tasas más altas encarecen el crédito: suelen apoyar al dólar y presionar a las tecnológicas.",["JPM","PGR"],["TSLA","PLD","TLT"]],
[/inflation|inflación|\bCPI\b|\bIPC\b|\bPPI\b/i,"alto","Bonos, dólar, oro y acciones","Inflación por encima de lo esperado acerca subidas de tasas; por debajo, alivia.",["XOM","GLD"],["TLT","PLD"]],
[/jobs report|payroll|unemployment|empleo|recession|recesión|\bGDP\b|\bPIB\b/i,"alto","Índices, dólar y bonos","Datos débiles favorecen a las empresas defensivas y castigan a las cíclicas.",["PG","JNJ"],["CAT","HD"]],
[/oil|crude|petróleo|OPEC|OPEP|Hormuz|Houthi|hutí/i,"alto","Petróleo, energía y aerolíneas","Si el crudo sube ganan las petroleras y sufren las aerolíneas; si baja, al revés.",["XOM","CVX","EC"],["DAL","UAL"]],
[/tariff|arancel|sanction|sancion|war\b|guerra/i,"alto","Índices, divisas y materias primas","Aranceles y conflictos generan incertidumbre y suelen mover dinero a refugios.",["GLD","LMT"],["AAPL","NKE"]],
[/\bAI\b|\bIA\b|chip|semiconduc|Nvidia|Oracle/i,"medio","Nasdaq y semiconductores","Noticias de inversión en IA mueven a chips y software; las dudas sobre su rentabilidad los presionan.",["NVDA","AVGO","MU"],[]],
[/bitcoin|crypto|cripto/i,"medio","Criptomonedas","Cripto reacciona con fuerza a regulación, tasas y apetito por riesgo.",["BTC-USD","COIN","MSTR"],[]],
[/earnings|resultados|guidance|ganancias trimestrales/i,"medio","La acción y su sector","Importa la comparación con lo esperado y lo que la empresa proyecta.",[],[]]];
const chips=l=>l.map(t=>go(t)).join("")||"Depende de la noticia";
function interpreta(txt){
  const r=NR.find(x=>x[0].test(txt)); if(!r) return "";
  const nombradas=SEC?Object.values(SEC.sectores).flat().filter(x=>x.n!==x.t&&txt.includes(x.n)).map(x=>x.t):[];
  return `<details style="margin-top:6px"><summary><span class="imp" style="background:${r[1]==="alto"?"#ef5b6b":"#f5a524"}">Impacto ${r[1]}</span> Ver interpretación</summary><div><b>Mercados:</b> ${r[2]}</div><div>${r[3]}</div>${nombradas.length?`<div><b>Mencionadas:</b> ${chips(nombradas)}</div>`:""}${r[4].length?`<div><b>Sensibles (grupo A):</b> ${chips(r[4])}</div>`:""}${r[5].length?`<div><b>Sensibles (grupo B, suele moverse al revés o presionarse):</b> ${chips(r[5])}</div>`:""}</details>`;
}
const pn1=pintarNoticias; pintarNoticias=function(){pn1(); [...$("nLista").children].forEach(d=>{if(d.querySelector("a")){d.insertAdjacentHTML("beforeend",interpreta(d.textContent)); marcar(d,"a, a + div");}});};
KW["Alto impacto"]=new RegExp(NR.filter(x=>x[1]==="alto").map(x=>x[0].source).join("|"),"i");
$("nCat").add(new Option("Alto impacto")); $("nChips").insertAdjacentHTML("afterbegin",'<button class="chip" data-c="Alto impacto">Alto impacto</button>');
const rec1=cargarRec; cargarRec=async function(){
  await rec1(); let d; try{d=await(await fetch("/api/noticias")).json();}catch(e){return;}
  const l=d.noticias.filter(n=>KW["Alto impacto"].test(n.titulo+" "+n.resumen)).slice(0,8);
  if(!l.length||$("recN")) return;
  $("ecoRec").insertAdjacentHTML("beforeend",`<div class="caja" id="recN"><h2>Noticias recientes de alto impacto</h2>${l.map(n=>`<div style="padding:8px 0;border-bottom:1px solid var(--borde)"><a href="${limpio(n.url)}" target="_blank" rel="noopener" style="color:inherit;font-weight:600">${limpio(n.titulo)}</a><div class="suave">${limpio(n.fuente)}</div>${interpreta(n.titulo+" "+n.resumen)}</div>`).join("")}</div>`);
  marcar($("recN"),"a");
};
