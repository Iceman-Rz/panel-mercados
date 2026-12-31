(()=>{
const G=[["acciones","Acciones"],["cripto","Cripto"],["etf","ETF"],["forex","Forex"],["futuros","Futuros"],["bonos","Renta fija"],["indices","Índices"]];
const T=[["top","Top"],["mov","Tendencia"],["sube","Ganadoras"],["baja","Perdedoras"],["vol","Volumen"]];
let g="acciones",t="top",p=0,q="",D=[],n=0,timer;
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
x.innerHTML=`<div class="w"><h2>Explorar</h2><div class="r" id="xg"></div><input id="xq" placeholder="Buscar activo" aria-label="Buscar activo"><div id="xc"></div><div class="r" id="xt"></div><div class="k" style="overflow-x:auto" id="xb"></div><div class="r" id="xn"></div></div>`;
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
 chips($("xg"),G,g,k=>{g=k;p=0;D=[];cargar()});chips($("xt"),T,t,k=>{t=k;p=0;pintar()});
 const con=D.filter(a=>a.c1d!=null),sec={};con.forEach(a=>(sec[a.sector||"Otros"]??=[]).push(a.c1d));
 const s=Object.entries(sec).map(([k,v])=>[k,v.reduce((i,j)=>i+j,0)/v.length]).sort((a,b)=>b[1]-a[1]).slice(0,10),m=Math.max(.01,...s.map(a=>Math.abs(a[1])));
 const up=con.filter(a=>a.c1d>0).length,pct=con.length?Math.round(up*100/con.length):0;
 $("xc").innerHTML=con.length?`<div class="c"><div class="k"><h3>Suben hoy</h3>${by("sube").slice(0,6).map(fila).join("")}</div><div class="k"><h3>Bajan hoy</h3>${by("baja").slice(0,6).map(fila).join("")}</div></div>
 <div class="c"><div class="k"><h3>Rendimiento por grupo</h3>${s.map(([k,v])=>`<div class="f"><b>${esc(k)}</b><div style="width:40%"><div class="bar" style="width:${Math.abs(v)/m*100}%;background:${v<0?"#ff5f73":"#8a6cf5"}"></div></div>${pc(v)}</div>`).join("")}</div>
 <div class="k" style="text-align:center"><h3>Amplitud</h3><div style="width:150px;height:150px;margin:14px auto;border-radius:50%;display:grid;place-items:center;background:radial-gradient(#120e2e 58%,transparent 60%),conic-gradient(#8a6cf5 ${pct}%,#2c2462 0)"><b>${pct}%</b></div>${up} de ${con.length} activos suben</div></div>`:"<p>Cargando datos…</p>";
 const l=by(t).filter(a=>(a.t+" "+a.nombre).toLowerCase().includes(q)),N=Math.max(1,Math.ceil(l.length/10));p=Math.min(p,N-1);
 const cap=g==="acciones"||g==="cripto",vol=g!=="forex"&&g!=="bonos";
 $("xb").innerHTML=`<table><thead><tr><th>Activo</th><th>Precio</th><th>1 día</th><th>1 sem.</th><th>1 mes</th><th>Año</th>${cap?"<th>Cap.</th>":""}${vol?"<th>Volumen</th>":""}<th>Tendencia</th><th>Últimos 7 días</th></tr></thead><tbody>${l.slice(p*10,p*10+10).map(a=>`<tr data-s="${esc(a.t)}" tabindex="0"><td><b>${esc(a.nombre)}</b> <small>${esc(a.t)}</small></td><td>${num(a.precio)}</td><td>${pc(a.c1d)}</td><td>${pc(a.c1w)}</td><td>${pc(a.c1m)}</td><td>${pc(a.cytd)}</td>${cap?`<td>${big(a.cap)}</td>`:""}${vol?`<td>${big(a.vol)}</td>`:""}<td>${a.tend||"–"}</td><td>${spark(a.spark)}</td></tr>`).join("")}</tbody></table>`;
 $("xn").innerHTML=`<button id="xa">Anterior</button><span style="align-self:center">${p+1} de ${N} (${l.length} activos)</span><button id="xs">Siguiente</button>`;
 $("xa").onclick=()=>{p=Math.max(0,p-1);pintar()};$("xs").onclick=()=>{p++;pintar()};
}
async function cargar(){
 const id=++n;clearTimeout(timer);pintar();
 try{const r=await(await fetch(`/api/visor?tipo=${g}&spark=1`)).json();if(id!==n)return;D=r.datos;pintar();
  if(x.style.display==="block")timer=setTimeout(cargar,r.pendientes?4000:60000);
 }catch(e){if(id===n)$("xc").innerHTML="<p>No se pudieron cargar los datos. Toca el grupo para reintentar.</p>"}
}
$("xq").oninput=e=>{q=e.target.value.toLowerCase();p=0;pintar()};
const nav=document.querySelector("#nav div"),btn=document.createElement("button");
btn.innerHTML='<svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="M21 21l-5-5"/></svg>Explorar';nav.prepend(btn);
nav.addEventListener("click",e=>{const b=e.target.closest("button");if(!b)return;const on=b===btn;x.style.display=on?"block":"none";
 if(on){nav.querySelectorAll("button").forEach(o=>o.classList.toggle("on",o===btn));cargar()}else{clearTimeout(timer);b.classList.add("on");btn.classList.remove("on")}});
x.addEventListener("click",e=>{const f=e.target.closest("[data-s]");if(!f)return;nav.querySelector('[data-v="grafico"]').click();abrir(f.dataset.s)});
x.addEventListener("keydown",e=>{if(e.key==="Enter"&&e.target.dataset.s)e.target.click()});
})();
