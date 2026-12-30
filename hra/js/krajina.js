'use strict';
// Krajina kolem arény: kopce, les a hrad na skále. Stromy i hrad jsou obrazy z Blenderu (nastroje/les.py a hrad.py), nasvícené
// zvlášť ze šesti stran, takže na nich světlo sedí v kteroukoli denní dobu. Hráč je vždycky blízko středu, proto se obrazy
// natočí jednou ke středu arény a dál se nehýbou.
const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const Krajina = {
  on: false, t: {}, D: 118, A: .5, // vzdálenost hradu a jeho směr od severu doprava
  // výřez v obrazu (vypisuje ho les.py atlas; u, v, šířka, výška) a skutečná velikost v metrech
  S: { smrk: [0, 0, 400, 1024, 8.6, 22], smrk2: [400, 0, 358, 1024, 7, 20], borovice: [758, 0, 539, 1024, 10, 19], dub: [1297, 0, 1024, 1024, 17, 17], lipa: [2321, 0, 755, 1024, 14, 19], briza: [3076, 0, 512, 1024, 8.5, 17], hloh: [3588, 516, 508, 508, 3.4, 3.4], liska: [3588, 0, 508, 508, 3.8, 3.8] },
  OKNA: [[4.48,25.43,0.62,1.31],[9.3,25.21,0.61,1.3],[6.9,29.84,0.62,1.31],[4.48,34.87,0.89,1.78],[9.3,34.56,0.88,1.76],[4.48,39.5,0.89,1.78],[9.3,39.15,0.88,1.76],[3.68,48.55,0.62,1.05],[5.93,48.35,0.62,1.05],[8.16,48.15,0.62,1.04],[10.37,47.96,0.61,1.04],[1.56,50.99,0.33,0.95],[13.0,49.92,0.32,0.93],[-25.67,34.46,1.05,2.25],[-25.67,29.55,0.82,1.48],[-22.35,34.55,1.05,2.26],[-22.35,29.63,0.82,1.48],[-19.01,34.64,1.06,2.27],[-19.01,29.71,0.82,1.49],[-15.65,34.74,1.06,2.27],[-15.65,29.79,0.82,1.49],[-12.27,34.84,1.06,2.28],[-8.87,34.93,1.06,2.29],[-8.87,29.95,0.83,1.5],[-5.46,35.03,1.07,2.29],[-5.46,30.04,0.83,1.5],[-13.4,34.14,0.6,1.92],[-11.93,34.18,0.6,1.92],[-23.17,40.7,0.62,0.85],[-18.04,40.87,0.62,0.86],[-7.63,41.22,0.63,0.87],[17.22,29.9,1.07,4.29],[20.7,29.8,1.07,4.27],[24.14,29.7,1.06,4.25],[-34.47,25.8,0.4,1.28],[-31.74,30.4,0.4,1.29],[-33.31,34.95,0.4,1.29],[-30.94,38.37,0.4,1.29],[29.11,25.4,0.38,1.14],[30.79,30.14,0.38,1.14],[29.66,35.39,0.38,1.14],[-4.5,30.45,0.63,0.93],[-0.81,30.36,0.63,0.92],[12.09,30.12,0.64,0.94],[16.33,30.18,0.64,0.94],[-26.94,29.58,0.63,0.93],[-23.2,29.52,0.63,0.92],[28.37,29.16,0.63,0.92],[30.93,29.04,0.62,0.91],[10.3,22.69,2.97,4.46],[7.79,30.78,0.66,1.6],[13.19,30.74,0.66,1.6]],
  ZERDE: [[5.53,59.69],[-31.69,54.26],[29.27,48.06],[10.02,46.46]],

  load(low) {
    if (location.protocol === 'file:') return Promise.resolve();
    const one = async n => { const t = new T3.Texture(await Scan.pic(`tex/${n.replace('_', low ? '1_' : '_')}.webp`)); if (n.endsWith('c')) t.colorSpace = T3.SRGBColorSpace; t.anisotropy = 4; t.premultiplyAlpha = false; t.needsUpdate = true; this.t[n] = t; };
    return Promise.race([Promise.all(['les_c', 'les_a', 'les_b', 'hrad_c', 'hrad_a', 'hrad_b'].map(one)).then(() => { this.on = true; }), new Promise(ok => setTimeout(ok, 25000))]).catch(() => { this.on = false; });
  },

  // ---- terén ----
  KOPCE: [[-105, -165, 120, 38], [-190, -10, 125, 42], [-125, 150, 115, 34], [5, 225, 140, 40], [150, 130, 115, 36], [195, -15, 110, 40], [215, -190, 130, 46], [10, -320, 170, 50]],
  n(x, z) { const h = (i, j) => { const s = Math.sin(i * 127.1 + j * 311.7) * 43758.5453; return s - Math.floor(s); }, i = Math.floor(x), j = Math.floor(z), f = x - i, g = z - j, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g); return lerp(lerp(h(i, j), h(i + 1, j), u), lerp(h(i, j + 1), h(i + 1, j + 1), u), v); },
  f(x, z) { return this.n(x, z) * .55 + this.n(x * 2.1 + 5, z * 2.1) * .3 + this.n(x * 4.3, z * 4.3 + 9) * .15; },
  H(x, z) {
    const r = Math.hypot(x, z), w = smooth(44, 120, r); if (!w) return 0; let h = 0; for (const [a, b, R, k] of this.KOPCE) h += k * (1 - smooth(0, 1, Math.hypot(x - a, z - b) / R)); h += (this.f(x * .018, z * .018) - .4) * 14;
    const c = this.sector(x, z), q = smooth(.52, .3, Math.abs(c)); return Math.max(-1, lerp(h, smooth(60, 116, r) * 7, q)) * w; // k hradu vede mírná stráň
  },
  sector(x, z) { const a = Math.atan2(x, -z) - this.A; return Math.atan2(Math.sin(a), Math.cos(a)); },
  terrain(mat) {
    const R = [0, 8, 16, 26, 36, 44]; while (R[R.length - 1] < 420) R.push(R[R.length - 1] * 1.065 + 1); const M = 180, p = [0, 0, 0], ix = [];
    R.slice(1).forEach((r, k) => { for (let i = 0; i < M; i++) { const a = i / M * 6.28318, x = Math.sin(a) * r, z = Math.cos(a) * r; p.push(x, this.H(x, z), z); const j = (i + 1) % M, b = 1 + k * M; if (!k) ix.push(0, 1 + i, 1 + j); else ix.push(b - M + i, b + i, b + j, b - M + i, b + j, b - M + j); } });
    const g = new T3.BufferGeometry(); g.setAttribute('position', new T3.Float32BufferAttribute(p, 3)); g.setIndex(ix); g.computeVertexNormals(); const m = new T3.Mesh(g, mat); m.receiveShadow = true; return m;
  },

  // ---- obrazy se světlem ze šesti stran ----
  u: { sun: { value: new T3.Color() }, amb: { value: new T3.Color() }, dir: { value: new V3() } },
  mat(k, wind) {
    return new T3.ShaderMaterial({ side: T3.DoubleSide, alphaToCoverage: true, fog: true, defines: wind ? { VITR: 1 } : {},
      uniforms: { ...T3.UniformsUtils.clone(T3.UniformsLib.fog), c: { value: this.t[k + '_c'] }, a: { value: this.t[k + '_a'] }, b: { value: this.t[k + '_b'] }, px: { value: new T3.Vector2(this.t[k + '_c'].image.width, this.t[k + '_c'].image.height) }, sun: this.u.sun, amb: this.u.amb, dir: this.u.dir, uT: uTime },
      vertexShader: `attribute vec3 ip,is,it;attribute vec4 iu;uniform vec3 dir;uniform float uT;varying vec2 q;varying vec3 L,tn;varying vec4 rc;varying vec2 wn;
#include <fog_pars_vertex>
void main(){vec3 f=normalize(vec3(-ip.x,0.,-ip.z)),r=vec3(f.z,0.,-f.x);float fl=sign(is.x);
L=vec3(dot(dir,r)*fl,dir.y,dot(dir,f));tn=it;rc=iu;q=iu.xy+uv*iu.zw;
vec3 p=ip+r*(uv.x-.5)*is.x+vec3(0.,uv.y*is.y,0.);wn=vec2(uv.y,is.z);
#ifdef VITR
p+=r*uv.y*uv.y*is.y*.006*(sin(uT*.9+is.z)+.5*sin(uT*2.1+is.z*3.));
#endif
vec4 mvPosition=viewMatrix*vec4(p,1.);gl_Position=projectionMatrix*mvPosition;
#include <fog_vertex>
}`,
      fragmentShader: `uniform sampler2D c,a,b;uniform vec3 sun,amb;uniform vec2 px;uniform float uT;varying vec2 q;varying vec3 L,tn;varying vec4 rc;varying vec2 wn;
#include <fog_pars_fragment>
void main(){vec2 u=q;
#ifdef VITR
u+=vec2(sin(uT*2.3+q.y*95.+wn.y)+sin(uT*3.7+q.x*330.+wn.y*2.),sin(uT*2.9+q.x*260.+wn.y))*vec2(.00022,.0006)*smoothstep(.1,.5,wn.x);u=clamp(u,rc.xy+.0006,rc.xy+rc.zw-.0006);
#endif
vec4 t=texture2D(c,u);vec2 d=fwidth(q)*px;float al=t.a*(1.+max(0.,log2(max(max(d.x,d.y),1.)))*.22);al=clamp((al-.5)/max(fwidth(al),.0001)+.5,0.,1.);if(al<.06)discard;
vec3 A=texture2D(a,u).rgb,B=texture2D(b,u).rgb;A*=A*1.6;B*=B*1.6;
float s=(L.x>0.?A.r*L.x:-A.g*L.x)+A.b*max(L.y,0.)+(L.z>0.?B.r*L.z:-B.g*L.z);
gl_FragColor=vec4(t.rgb*tn*(sun*s+amb*B.b),al);
#include <tonemapping_fragment>
#include <colorspace_fragment>
#include <fog_fragment>
}` });
  },
  quads(L, m) { // L = [x, y, z, šířka (záporná = zrcadlově), výška, fáze, výřez, odstín]
    const g = new T3.InstancedBufferGeometry(); g.setAttribute('position', new T3.Float32BufferAttribute([0, 0, 0, 1, 0, 0, 1, 1, 0, 0, 1, 0], 3)); g.setAttribute('uv', new T3.Float32BufferAttribute([0, 0, 1, 0, 1, 1, 0, 1], 2)); g.setIndex([0, 1, 2, 0, 2, 3]); g.instanceCount = L.length;
    const at = (k, n, f) => g.setAttribute(k, new T3.InstancedBufferAttribute(new Float32Array(L.flatMap(f)), n)); at('ip', 3, o => [o[0], o[1], o[2]]); at('is', 3, o => [o[3], o[4], o[5]]); at('iu', 4, o => o[6]); at('it', 3, o => o[7]); const q = new T3.Mesh(g, m); q.frustumCulled = false; return q;
  },

  trees(low) {
    let s = 77123; const rnd = () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }, R = (a, b) => a + rnd() * (b - a), L = [], cell = new Map();
    const add = (k, x, z, sc, dist) => {
      const r = Math.hypot(x, z), c = Math.abs(this.sector(x, z)), key = (a, b) => (a / 6 | 0) + ',' + (b / 6 | 0); for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) for (const [a, b] of cell.get(key(x + i * 6, z + j * 6)) || []) if (Math.hypot(a - x, b - z) < dist) return false;
      const [u, v, w, h, W, Hm] = this.S[k], y = this.H(x, z) - .15; let q = Hm < 5 && r > 60 ? sc * 2.2 : sc; if (c < .5 && r < 130) { const top = 1.7 + r * (c > .43 ? lerp(.09, .3, (c - .43) / .07) : .09); q = Math.min(q, (top - y) / Hm); if (q < sc * .3 || q < .12) return false; } // výhled na hrad zůstane volný
      const g = R(.82, 1.16), y2 = R(-1, 1) ** 3; L.push([x, y, z, W * q * (rnd() < .5 ? -1 : 1), Hm * q * R(.92, 1.08), R(0, 6.28), [u / 4096, v / 1024, w / 4096, h / 1024], [g * (1 + .16 * Math.max(0, y2)), g * (1 + .03 * y2), g * (1 - .12 * y2)], r]); const K = key(x, z); cell.has(K) ? cell.get(K).push([x, z]) : cell.set(K, [[x, z]]); return true;
    };
    const kind = (x, z) => { const m = this.f(x * .021 + 40, z * .021), q = rnd(); return m < .42 ? q < .55 ? 'smrk' : q < .85 ? 'smrk2' : 'borovice' : m < .54 ? ['smrk', 'lipa', 'briza', 'borovice', 'dub', 'smrk2'][q * 6 | 0] : q < .4 ? 'lipa' : q < .75 ? 'dub' : q < .9 ? 'briza' : 'smrk'; }, pol = (a, r) => [Math.sin(a) * r, Math.cos(a) * r];
    const clear = (x, z) => Math.abs(x - this.road(z)) < 5 && z > 0; // cesta z brány
    for (let i = 0; i < 46; i++) { const [x, z] = pol(R(0, 6.283), R(36, 47)); if (clear(x, z)) continue; add(['lipa', 'dub', 'briza', 'smrk', 'lipa', 'borovice', 'dub'][rnd() * 7 | 0], x, z, R(.5, .78), 7); }
    for (let i = 0; i < (low ? 40 : 110); i++) { const [x, z] = pol(R(0, 6.283), R(27, 52)); if (!clear(x, z)) add(rnd() < .5 ? 'hloh' : 'liska', x, z, R(.7, 1.3), 2.5); }
    for (let i = 0; i < (low ? 360 : 1300); i++) { const [x, z] = pol(R(0, 6.283), 48 + rnd() ** .8 * 52); if (clear(x, z) || this.f(x * .03, z * .03 + 7) < .4) continue; add(kind(x, z), x, z, R(.7, 1.12), 3.4); }
    for (let i = 0; i < (low ? 1100 : 5200); i++) { const [x, z] = pol(R(0, 6.283), 100 + rnd() ** .75 * 250); if (this.f(x * .016 + 3, z * .016 + 7) < .37) continue; add(kind(x, z), x, z, R(.75, 1.2), 4); }
    for (let i = 0; i < (low ? 50 : 170); i++) { const a = this.A + R(-.5, .5), r = R(70, 114); add(['lipa', 'dub', 'liska', 'hloh', 'briza', 'liska', 'smrk'][rnd() * 7 | 0], Math.sin(a) * r, -Math.cos(a) * r, R(.4, .9), 3); }
    return L.sort((a, b) => a[8] - b[8]);
  },
  road: z => Math.sin(z * .045) * 7 * smooth(14, 70, z),

  build(S, low) {
    this.les = this.quads(this.trees(low), this.mat('les', true)); S.add(this.les); const C = new T3.Group(), D = this.D, a = this.A; C.position.set(Math.sin(a) * D, 0, -Math.cos(a) * D); C.rotation.y = -a; S.add(C);
    S.add(this.quads([[C.position.x, 5, C.position.z, 108, 58.05, 0, [0, 0, 1, 1], [1, 1, 1], D]], this.mat('hrad', false)));
    // okna, ve kterých se v noci svítí, a vlajky na věžích
    const w = this.OKNA.filter((o, i) => i * 7 % 5 < 3), O = new T3.Object3D(), I = this.win = new T3.InstancedMesh(new T3.PlaneGeometry(1, 1), new T3.MeshBasicMaterial(), w.length); w.forEach((o, i) => { O.position.set(o[0], o[1], .4); O.scale.set(o[2], o[3], 1); O.updateMatrix(); I.setMatrixAt(i, O.matrix); I.setColorAt(i, new T3.Color(1, .4 + i % 4 * .05, .1).multiplyScalar(.45 + i * 13 % 7 / 8)); }); I.frustumCulled = false; C.add(I);
    this.ZERDE.forEach(([x, y], i) => { const k = [1.25, 1.05, .8, .9][i], m = new T3.Mesh(new T3.PlaneGeometry(4.2, 2.6, 14, 4).translate(2.1, 0, 0), waveMat(new T3.MeshStandardMaterial({ map: flagTex([HERO_ARMS, { a: '#b3222c', b: '#ece2ca', div: 'pale', charge: 'none', c: '#fff' }][i % 2]), side: T3.DoubleSide, roughness: .9 }), .5)); m.position.set(x, y - .8 * k, .5); m.scale.setScalar(k); C.add(m); });
  },
  sky(s, sun, dir) { // stejné světlo jako zbytek arény
    if (!this.les) return; const top = new T3.Color(s.top), hor = new T3.Color(s.hor), e = top.clone().lerp(hor, .55), l = e.r * .21 + e.g * .72 + e.b * .07; this.u.dir.value.copy(dir); this.u.sun.value.copy(sun).multiplyScalar(s.int / 3.1416);
    this.u.amb.value.copy(e.lerp(new T3.Color(l, l, l), .5)).multiplyScalar(.85 + s.amb * .4); const g = s.glow || 0; this.win.visible = g > 0; this.win.material.color.setScalar(g * .3);
  }
};
