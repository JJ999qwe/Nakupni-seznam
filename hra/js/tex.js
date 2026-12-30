'use strict';
// Povrchy ze skenů skutečných materiálů. Načtou se před sestavením arény; když to nejde (hra otevřená z disku, slabé zařízení),
// zůstanou povrchy počítané v shaderu.
const Scan = {
  on: false, t: {}, done: 0, all: 1,
  load(say) {
    if (location.protocol === 'file:') return Promise.resolve();
    const L = Object.entries(POVRCHY).flatMap(([k, o]) => ['c', 'n'].filter(q => o[q]).map(q => [k + '_' + q, q])).concat([0, 1, 2].map(i => [`rytir${i}_n`, 'n']), HLAVY.faces.map(k => ['tvar_' + k, 'c'])); this.all = L.length;
    const img = u => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = u; }), file = (n, q) => `tex/${n}.${q === 'c' ? 'webp' : 'jpg'}`;
    // uzavřený rám může obrázky brát jako cizí a texturu z nich zakázat; pak se soubory stáhnou jako data
    const probe = img(file(...L[L.length - 1])).then(i => { const c = document.createElement('canvas').getContext('2d'); c.drawImage(i, 0, 0, 1, 1); try { c.getImageData(0, 0, 1, 1); return false; } catch { return true; } });
    const get = async (u, far) => { if (!far) return img(u); const r = await fetch(u); if (!r.ok) throw r.status; const b = URL.createObjectURL(await r.blob()), i = await img(b); URL.revokeObjectURL(b); return i; };
    const one = async ([n, q], far) => { const t = new THREE.Texture(await get(file(n, q), far)); if (q === 'c') t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; t.needsUpdate = true; this.t[n] = t; say(++this.done / this.all); };
    return Promise.race([probe.then(far => Promise.all(L.map(x => one(x, far)))).then(() => { this.on = true; }), new Promise(ok => setTimeout(ok, 25000))]).catch(() => { this.on = false; });
  },
  // uniformy pro shader: s = seznam názvů textur; vrací deklarace do GLSL
  bind(s, names) { return names.map(n => { s.uniforms['t_' + n] = { value: this.t[n] }; return `uniform sampler2D t_${n};`; }).join(''); }
};
// triplanární mapování: povrch se nanese ze tří stran, UV souřadnice nejsou potřeba. gN = sklon povrchu v prostoru P, gL = jas (střed 0,5)
const TRI = `
vec3 gN;float gL;
vec3 triW(vec3 n){vec3 w=pow(abs(n)+.001,vec3(5.));return w/(w.x+w.y+w.z);}
void tri(sampler2D t,vec3 p,vec3 w){vec3 a=texture2D(t,p.zy).rgb,b=texture2D(t,p.xz).rgb,c=texture2D(t,p.xy).rgb;
gL=a.b*w.x+b.b*w.y+c.b*w.z;gN=vec3(0.,a.y-.5,a.x-.5)*w.x+vec3(b.x-.5,0.,b.y-.5)*w.y+vec3(c.xy-.5,0.)*w.z;gN*=2.;}
vec3 triC(sampler2D t,vec3 p,vec3 w){return texture2D(t,p.zy).rgb*w.x+texture2D(t,p.xz).rgb*w.y+texture2D(t,p.xy).rgb*w.z;}
vec3 tilt(vec3 N,vec3 g,float k){vec3 r=N+(g-N*dot(g,N))*k;return dot(r,r)>1e-8?normalize(r):N;}
`;
// UV v metrech: dřevo má léta podél nejdelší strany dílu, tile = velikost textury
function plankUV(g, tile = 1.2) {
  if (!Scan.on) return g; const P = g.attributes.position, N = g.attributes.normal, U = g.attributes.uv; g.computeBoundingBox(); const b = g.boundingBox, d = [b.max.x - b.min.x, b.max.y - b.min.y, b.max.z - b.min.z], L = d.indexOf(Math.max(...d)), ox = Math.random() * 5, oy = Math.random() * 5;
  for (let i = 0; i < P.count; i++) { const p = [P.getX(i), P.getY(i), P.getZ(i)], n = [Math.abs(N.getX(i)), Math.abs(N.getY(i)), Math.abs(N.getZ(i))], a = n.indexOf(Math.max(...n)), v = a === L ? (L + 1) % 3 : L, u = 3 - a - v; U.setXY(i, p[u] / tile + ox + a * .37, p[v] / tile + oy); } return g;
}
function loftUV(g, tile) { // tažený tvar: celý počet opakování dokola, aby nebyl vidět šev
  if (!Scan.on || !g.userData.size) return g; const [c, h] = g.userData.size, U = g.attributes.uv, ku = Math.max(.5, Math.round(c / tile) / 2), kv = h / tile; for (let i = 0; i < U.count; i++) U.setXY(i, U.getX(i) * ku, U.getY(i) * kv); return g;
}
const mean = n => `vec3(${POVRCHY[n].m.map(x => x.toFixed(4)).join(',')})`; // průměrná barva textury pro GLSL
// zem: dvě natočené vrstvy téže textury, aby se neopakoval vzor; g = sklon v rovině xz, h = výška
const SOIL = `
struct Soil{vec3 c;vec2 g;float h;};
Soil soil(sampler2D tc,sampler2D tn,vec2 p,float r,float m){vec2 a=p*r,b=vec2(p.x*.7-p.y*.714,p.x*.714+p.y*.7)*r*.77+.31;vec3 n=texture2D(tn,a).rgb,o=texture2D(tn,b).rgb;vec2 q=o.xy-.5;
m=clamp(m+(o.b-n.b)*.8*step(.001,m),0.,1.);Soil s;s.c=mix(texture2D(tc,a).rgb,texture2D(tc,b).rgb,m);s.g=mix(n.xy-.5,vec2(q.x*.7+q.y*.714,-q.x*.714+q.y*.7),m)*2.;s.h=mix(n.b,o.b,m);return s;}
`;
