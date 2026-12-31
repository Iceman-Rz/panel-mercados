(()=>{
let saliendo=false; const caja=$("salir");
const armar=()=>{if(!saliendo && !(history.state&&history.state.g))history.pushState({g:1},"")};
armar(); addEventListener("pointerdown",armar,true);
addEventListener("popstate",()=>{ if(saliendo)return;
  const on=document.querySelector("#nav button.on");
  if(caja.style.display==="flex")caja.style.display="none";
  else if($("xp").style.display==="block")$("xX").click();
  else if($("mn").style.display==="block")$("mn").style.display="none";
  else if(!on||on.dataset.v!=="inicio")ir("inicio");
  else caja.style.display="flex";
  armar(); });
$("salirNo").onclick=()=>caja.style.display="none";
$("salirSi").onclick=()=>{saliendo=true; caja.style.display="none"; const t=$("toro"); $("toroT").textContent="¡Hasta pronto!"; t.classList.remove("fuera");
  setTimeout(()=>{history.go(-2); window.close();
    setTimeout(()=>{$("toroT").textContent="Ya puedes cerrar la app. Toca para volver."; t.onclick=()=>{t.classList.add("fuera"); saliendo=false; armar()};},900);},1200);};
})();