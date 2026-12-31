
(()=>{
const V="#2ecc8f",R="#ef5b6b",N="#f5a524",A="#5b9dff",M="#b48cff",G="#8691a8";
const L=(color,nombre,que,uso,p)=>`<div class="ln"><i class="${p?"p":""}" style="border-color:${color}"></i><b>${nombre}</b><p><b>Qué es:</b> ${que}</p><p><b>Cómo usarla:</b> ${uso}</p></div>`;
const PRINCIPAL={
"":L(V,"Velas verdes",'en ese periodo el precio cerró más arriba de donde abrió.',"Varias seguidas muestran fuerza compradora.")+L(R,"Velas rojas","cerró más abajo de donde abrió.","Varias seguidas muestran presión vendedora.")
 +L(V,"Ruptura ↑ (techo)","el máximo de las velas anteriores.","Un cierre por encima sugiere impulso al alza. Espera el cierre, no solo que lo toque.",1)+L(R,"Ruptura ↓ (piso)","el mínimo de las velas anteriores.","Un cierre por debajo sugiere debilidad.",1)
 +L(G,"Máx. y Mín. reciente","los extremos recientes del precio.","Zonas donde el precio puede frenar.",1)+L(R,"Stop y "+'<span style="color:'+V+'">Objetivo</span>',"aparecen cuando hay señal: el stop (rojo) limita la pérdida y el objetivo (verde) marca la meta.","Decide ambos antes de entrar.",1)+L(A,"Objetivo analistas","precio que estiman los analistas, si hay dato.","Es una opinión, no una garantía.",1),
"EMA 20":L(N,"EMA 20 (naranja)","promedio de unas 20 velas que da más peso a las últimas.","Precio por encima y línea subiendo: tendencia corta al alza. Por debajo y bajando: a la baja."),
"SMA 50":L(M,"SMA 50 (morada)","promedio simple de 50 velas: la tendencia más lenta.","Si la EMA naranja está encima de la morada, favorece subidas; debajo, favorece bajadas."),
"Bollinger":L(A,"Bandas de Bollinger (azul)","línea media punteada y dos bandas que se abren cuando el precio se mueve mucho.","Bandas estrechas avisan calma, que puede preceder un movimiento. Tocar una banda no es señal por sí solo."),
"Ichimoku":L(V,"Conversión (verde)","punto medio de corto plazo.","Si cruza hacia arriba a la roja, mejora el impulso.")+L(R,"Base (roja)","punto medio de mediano plazo.","Sirve de apoyo o freno.")+L(V,"Líneas punteadas","la verde y la roja punteadas forman la nube.","Precio sobre la nube: sesgo alcista; bajo ella: bajista.",1),
"Volumen":L(G,"Volumen (barras abajo)","cuánto se negoció en cada vela.","Una ruptura con mucho volumen es más creíble.")};
const ult=a=>{for(let i=a.length-1;i>=0;i--)if(a[i]!=null)return a[i]};
const SUB={
rsi:["RSI",c=>{const v=ult(rsi(c));return `Ahora está en ${v.toFixed(0)}: ${v>70?"sobrecompra (subió muy rápido)":v<30?"sobreventa (bajó muy rápido)":"zona intermedia"}.`},L(M,"RSI (morada)","mide de 0 a 100 la fuerza de las subidas frente a las bajadas.","Sobre 70 ojo con perseguir el precio; bajo 30 puede haber rebote. En tendencias fuertes puede quedarse ahí.")+L(G,"Guías 70 y 30","los límites de zona alta y baja.","Mira cuando la línea sale de esas zonas.",1)],
macd:["MACD",c=>{const m=macd(c);return `Ahora la línea azul está ${ult(m.m)>ult(m.s)?"encima de la naranja: impulso al alza":"debajo de la naranja: impulso a la baja"}.`},L(A,"MACD (azul)","diferencia entre un promedio rápido y uno lento.","Cruzar la naranja hacia arriba es señal de mejora; hacia abajo, de deterioro.")+L(N,"Señal (naranja)","el promedio de la línea azul.","Es la referencia para los cruces.")+L(V,"Barras verdes y "+'<span style="color:'+R+'">rojas</span>',"la distancia entre ambas líneas.","Barras que se acortan indican que el impulso pierde fuerza.")],
est:["Estocástico",c=>{const v=ult(estocastico(velas).k);return `Ahora está en ${v.toFixed(0)}: ${v>80?"cerca de la parte alta":v<20?"cerca de la parte baja":"zona intermedia"} de su rango reciente.`},L(A,"%K (azul)","dónde está el precio dentro de su rango reciente.","Cruces con la naranja en zonas extremas llaman la atención.")+L(N,"%D (naranja)","promedio de la azul.","Confirma el giro.")+L(G,"Guías 80 y 20","zonas alta y baja.","No compres o vendas solo por tocarlas.",1)],
atr:["ATR",c=>`Ahora vale ${fmt(ult(atrS(velas)))}: es lo que suele moverse cada vela.`,L(N,"ATR (naranja)","tamaño promedio del movimiento. No dice la dirección.","Sirve para poner el stop, por ejemplo a 1,5 veces el ATR, y arriesgar menos cuando sube.")],
adx:["ADX",c=>{const x=adxS(velas),a=ult(x.A),p=ult(x.P),m=ult(x.M);return `Ahora: ${a>25?"hay tendencia con fuerza":"la tendencia es débil"} (ADX ${a.toFixed(0)}) y ${p>m?"mandan los compradores":"mandan los vendedores"}.`},L(N,"ADX (naranja)","la fuerza de la tendencia, suba o baje.","Sobre 25 hay tendencia; debajo, mercado sin rumbo claro.")+L(V,"+DI (verde)","empuje comprador.","Si está sobre la roja, predominan las subidas.")+L(R,"−DI (roja)","empuje vendedor.","Si está sobre la verde, predominan las bajadas.")+L(G,"Guía 25","el umbral de fuerza.","Compara la naranja con ella.",1)]};
function hoja(titulo,cuerpo){const x=$("xp"); x.innerHTML=`<button class="chip" id="xX">✕ Cerrar</button><h2>${titulo}</h2>${cuerpo}<p class="suave">Explicación educativa, no es recomendación de inversión. Confirma con más de un indicador.</p>`; x.style.display="block"; x.scrollTop=0; $("xX").onclick=()=>x.style.display="none";}
const boton=fn=>{const b=document.createElement("button");b.className="ay";b.textContent="ⓘ ¿Qué veo?";b.onclick=fn;return b};
$("grafWrap").before(boton(()=>{const on=[...$("chipInd").querySelectorAll(".on")].map(e=>e.textContent.trim());
  hoja("Gráfico de precio",PRINCIPAL[""]+on.map(n=>PRINCIPAL[n]||"").join(""));}));
Object.entries(SUB).forEach(([k,[nombre,ahora,lineas]])=>$("sub_"+k).querySelector(".tit").append(boton(()=>{let t="";try{t=`<div class="ln"><b>📍 ${ahora(velas.map(v=>v.close))}</b></div>`}catch(e){} hoja(nombre,t+lineas);})));
/* señales -> gráfico */
const ver=document.createElement("button"); ver.className="principal"; ver.style.cssText="width:100%;min-height:54px;margin:4px 0 10px";
$("sg_audit").append(ver);
const rotulo=()=>ver.textContent="📈 Ver gráfico de "+($("auSel").value||simbolo);
new MutationObserver(rotulo).observe($("auRes"),{childList:true});
ver.onclick=()=>ir("grafico",$("auSel").value||simbolo);
})();
