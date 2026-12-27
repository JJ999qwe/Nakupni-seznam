// Uloží celou aplikaci do telefonu, aby se otevřela i bez internetu. Verzi doplňuje build.mjs.
const V="nakup-__VERSION__",FILES=__FILES__;
addEventListener("install",e=>e.waitUntil(caches.open(V).then(c=>c.addAll(FILES.map(f=>new Request(f,{cache:"reload"})))).then(()=>skipWaiting())));
addEventListener("activate",e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x.startsWith("nakup-")&&x!==V).map(x=>caches.delete(x)))).then(()=>clients.claim())));
addEventListener("fetch",e=>{
  const u=new URL(e.request.url);
  if(e.request.method!=="GET"||u.origin!==location.origin)return;
  e.respondWith(caches.open(V).then(async c=>(await c.match(e.request.mode==="navigate"?"./":e.request,{ignoreSearch:true}))||fetch(e.request)));
});
