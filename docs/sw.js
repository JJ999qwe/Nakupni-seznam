// Uloží celou aplikaci do telefonu, aby se otevřela i bez internetu. Verzi doplňuje build.mjs.
const V="nakup-748d9cb589",FILES=["./","app.css","app.js","config.js","fb.js","fonts/b7.woff2","fonts/b7e.woff2","fonts/n5.woff2","fonts/n5e.woff2","fonts/n7.woff2","fonts/n7e.woff2","icon-192.png","icon-512.png","manifest.webmanifest"];
addEventListener("install",e=>e.waitUntil(caches.open(V).then(c=>c.addAll(FILES.map(f=>new Request(f,{cache:"reload"})))).then(()=>skipWaiting())));
addEventListener("activate",e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x.startsWith("nakup-")&&x!==V).map(x=>caches.delete(x)))).then(()=>clients.claim())));
addEventListener("fetch",e=>{
  const u=new URL(e.request.url);
  if(e.request.method!=="GET"||u.origin!==location.origin)return;
  e.respondWith(caches.open(V).then(async c=>(await c.match(e.request.mode==="navigate"?"./":e.request,{ignoreSearch:true}))||fetch(e.request)));
});
