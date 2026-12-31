
(()=>{
const nav=document.querySelector("#nav>div"), mn=$("mn");
const fijos=["inicio","mapa","grafico","senales"];
const todos=[...nav.querySelectorAll("button")], otros=todos.filter(b=>!fijos.includes(b.dataset.v));
otros.forEach(b=>b.style.display="none");
const m=document.createElement("button"); m.innerHTML='<span style="font-size:18px">☰</span>Menú'; nav.append(m);
const COL=[["toro","Toro"],["","Clásico"],["noche","Noche azul"],["oro","Negro y oro"],["oceano","Océano"],["daltonico","Azul y naranja"]];
mn.innerHTML='<h2>Más secciones</h2><div class="g" id="mnS"></div><h2>Colores</h2><div class="g" id="mnC"></div>';
otros.forEach(o=>{const b=document.createElement("button"); b.textContent=o.dataset.v==="mas"?"Ajustes y más":o.dataset.v==="slides"?"Deslizar":o.textContent.trim();
  b.onclick=()=>{mn.style.display="none"; o.click()}; $("mnS").append(b);});
const leer=()=>{try{return localStorage.getItem("color")??"toro"}catch(e){return "toro"}};
document.documentElement.dataset.col=leer();
COL.forEach(([k,n])=>{const b=document.createElement("button"); b.textContent=n+(k===leer()?" ✓":"");
  b.onclick=()=>{try{localStorage.setItem("color",k); if(k)localStorage.setItem("tema","oscuro")}catch(e){} location.reload()}; $("mnC").append(b);});
m.onclick=()=>{mn.style.display=mn.style.display==="block"?"none":"block"};
todos.forEach(b=>b.addEventListener("click",()=>mn.style.display="none"));
})();
