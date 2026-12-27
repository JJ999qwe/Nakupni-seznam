// Doplňky samostatné aplikace: práce bez internetu a rodinné sdílení
{
  const get=k=>{try{return localStorage.getItem(k)}catch{return null}};
  const okCode=c=>/^[a-z0-9]{24}$/.test(c||"");
  const code=okCode(get("rodina"))?get("rodina"):null, on=!!self.FIREBASE?.projectId;
  if(code&&on)window.claude={use:async n=>n==="db"?(await import("./fb.js")).open(code):null};
  if("serviceWorker" in navigator)navigator.serviceWorker.register("./sw.js");
  navigator.storage?.persist?.().catch(()=>{});

  addEventListener("DOMContentLoaded",()=>{
    const $=i=>document.getElementById(i);
    document.querySelector(".awn").insertAdjacentHTML("afterend",'<p id="net" role="status" hidden></p>');
    const net=()=>{$("net").hidden=navigator.onLine||!code;$("net").textContent="Bez internetu. Změny se uloží v telefonu a rodině se odešlou později."};
    addEventListener("online",net);addEventListener("offline",net);net();
    addEventListener("sync-error",()=>{$("net").hidden=false;$("net").textContent="Rodinný seznam se nepodařilo uložit. Zkus aplikaci zavřít a znovu otevřít."});

    $("tools").insertAdjacentHTML("beforeend",'<button id="ftog" aria-expanded="false" aria-controls="fam">Rodina</button>');
    $("sets").insertAdjacentHTML("beforebegin",'<div id="fam" hidden></div>');
    const link=code&&location.href.split("#")[0]+"#rodina-"+code;
    const say=t=>{$("fmsg").textContent=t;$("fmsg").hidden=!t};
    const home=()=>{
      $("fam").innerHTML="<h3>Rodinný seznam</h3>"+(!on?"<p>Sdílení se ještě nastavuje. Seznam zatím zůstává jen v tomto telefonu.</p>"
      :code?'<p>Tento seznam vidí a může měnit každý, kdo má odkaz. Posílej ho jen rodině.</p><button id="fshare" class="act">Poslat odkaz rodině</button><input id="flink" readonly aria-label="Odkaz na rodinný seznam"><button id="fleave" class="fq">Odpojit tento telefon</button>'
      :'<p>Všichni uvidí stejný seznam a změny ostatních hned, jak budou mít internet.</p><button id="fnew" class="act">Založit rodinný seznam</button><form id="fjoin"><label for="fcode">Nebo vlož odkaz, který ti někdo poslal</label><input id="fcode" autocomplete="off"><button>Připojit</button></form>')
      +'<p id="fmsg" role="status" hidden></p>';
      if(code&&on)$("flink").value=link;
    };
    home();
    const toggle=o=>{$("fam").hidden=!o;$("ftog").setAttribute("aria-expanded",o)};
    $("ftog").onclick=()=>toggle($("fam").hidden);
    const ask=(text,yes,go)=>{$("fam").innerHTML='<h3>Rodinný seznam</h3><p id="fask"></p><button id="fyes" class="act"></button><button id="fno" class="fq">Zrušit</button><p id="fmsg" role="status" hidden></p>';
      $("fask").textContent=text;$("fyes").textContent=yes;$("fyes").onclick=go;$("fno").onclick=()=>{history.replaceState(null,"",location.pathname);home()};toggle(true)};
    const enter=c=>{localStorage.setItem("rodina",c);history.replaceState(null,"",location.pathname);location.reload()};
    async function join(c){
      if(c===code)return history.replaceState(null,"",location.pathname);
      $("tlist").click();
      ask("Připojit tento telefon k rodinnému seznamu? "+(code?"Nahradí rodinu, ve které jsi teď.":"Tvůj dosavadní seznam zůstane schovaný v telefonu a po odpojení se vrátí."),"Připojit",async()=>{
        $("fyes").disabled=true;say("Připojuji…");
        try{await(await import("./fb.js")).check(c);enter(c)}catch{$("fyes").disabled=false;say("Nepodařilo se připojit. Zkontroluj internet a zkus to znovu.")}
      });
    }
    const fromLink=t=>{const m=/(?:rodina-|^)([a-z0-9]{24})\s*$/.exec(t.trim());return m?.[1]};
    $("fam").addEventListener("submit",e=>{e.preventDefault();const c=fromLink($("fcode").value);if(c)join(c);else say("Tohle není odkaz na rodinný seznam. Zkopíruj ho celý.")});
    $("fam").addEventListener("click",async e=>{
      const id=e.target.id;
      if(id==="fnew"){
        e.target.disabled=true;say("Zakládám…");
        const c=[...crypto.getRandomValues(new Uint8Array(24))].map(b=>"abcdefghijkmnpqrstuvwxyz23456789"[b%32]).join("");
        const read=k=>{try{return JSON.parse(get(k)||"[]")}catch{return[]}};
        try{await(await import("./fb.js")).create(c,{items:read("nakup"),sets:read("nakupy")});sessionStorage.setItem("rodinaNova","1");enter(c)}
        catch{e.target.disabled=false;say("Nepodařilo se založit. Zkontroluj internet a zkus to znovu.")}
      }
      if(id==="fshare"){
        try{if(navigator.share)return await navigator.share({title:"Nákupní seznam",text:"Náš společný nákupní seznam",url:link});await navigator.clipboard.writeText(link);say("Odkaz je zkopírovaný.")}
        catch(x){if(x.name!=="AbortError"){$("flink").select();say("Zkopíruj odkaz z políčka a pošli ho.")}}
      }
      if(id==="fleave")ask("Odpojit tento telefon? Ostatním seznam zůstane. Vrátit se můžeš stejným odkazem, tak si ho předem ulož.","Odpojit",()=>{localStorage.removeItem("rodina");location.reload()});
    });
    const hash=()=>{const c=/^#rodina-/.test(location.hash)&&fromLink(location.hash);if(c&&on)join(c)};
    addEventListener("hashchange",hash);hash();
    try{if(sessionStorage.getItem("rodinaNova")){sessionStorage.removeItem("rodinaNova");$("tlist").click();toggle(true);say("Hotovo. Teď pošli odkaz rodině.")}}catch{}
  });
}
