'use strict';
// Aréna, nebe, dav, praporce a částice.
const T3 = THREE, V3 = T3.Vector3;
const uTime = { value: 0 }, uCheer = { value: .15 };
const ARENA_R = 9.7;

function canvasTex(w, h, draw, rep, srgb = true) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
  const t = new T3.CanvasTexture(c); if (srgb) t.colorSpace = T3.SRGBColorSpace; t.anisotropy = 4;
  if (rep) { t.wrapS = t.wrapT = T3.RepeatWrapping; t.repeat.set(rep[0], rep[1]); } return t;
}
const TEX = {
  ground: canvasTex(1024, 1024, (g, w) => {
    g.fillStyle = '#a5825a'; g.fillRect(0, 0, w, w);
    const wrap = (x, y, r, f) => { for (const a of [-w, 0, w]) for (const b of [-w, 0, w]) if (x + a > -r && x + a < w + r && y + b > -r && y + b < w + r) f(x + a, y + b); };
    for (let i = 0; i < 340; i++) { const r = rand(20, 120), c = pick(['120,88,56', '190,155,112', '96,70,46', '176,140,98']); wrap(rand(0, w), rand(0, w), r, (x, y) => { const q = g.createRadialGradient(x, y, 0, x, y, r); q.addColorStop(0, `rgba(${c},.2)`); q.addColorStop(1, `rgba(${c},0)`); g.fillStyle = q; g.fillRect(x - r, y - r, 2 * r, 2 * r); }); }
    for (let i = 0; i < 16000; i++) { g.fillStyle = pick(['rgba(70,48,28,.3)', 'rgba(225,196,150,.3)', 'rgba(50,36,24,.22)']); g.fillRect(rand(0, w), rand(0, w), rand(1, 3), rand(1, 3)); }
    for (let i = 0; i < 420; i++) { g.strokeStyle = pick(['rgba(232,200,120,.5)', 'rgba(190,150,80,.5)']); g.lineWidth = 1.4; const x = rand(0, w), y = rand(0, w), a = rand(0, 7), l = rand(8, 26); g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * l, y + Math.sin(a) * l); g.stroke(); }
    for (let i = 0; i < 60; i++) { const x = rand(20, w - 20), y = rand(20, w - 20); g.save(); g.translate(x, y); g.rotate(rand(0, 7)); g.fillStyle = 'rgba(60,40,24,.28)'; g.beginPath(); g.ellipse(0, 0, 7, 15, 0, 0, 7); g.fill(); g.restore(); }
  }, [5, 5]),
  wood: canvasTex(256, 256, (g, w) => {
    for (let i = 0; i < 4; i++) {
      g.fillStyle = pick(['#7d5a38', '#6f4e30', '#8a6540', '#75553a']); g.fillRect(i * 64, 0, 64, w);
      for (let j = 0; j < 26; j++) { g.strokeStyle = `rgba(40,24,12,${rand(.08, .3)})`; g.beginPath(); const x = i * 64 + rand(2, 62); g.moveTo(x, 0); g.bezierCurveTo(x + rand(-4, 4), 80, x + rand(-4, 4), 170, x, w); g.stroke(); }
      g.fillStyle = 'rgba(20,12,6,.75)'; g.fillRect(i * 64, 0, 2.5, w);
    }
  }, [1, 1]),
  mail: canvasTex(128, 128, (g, w) => {
    g.fillStyle = '#3a3d42'; g.fillRect(0, 0, w, w); g.lineWidth = 2.6;
    for (let y = -1; y < 9; y++) for (let x = -1; x < 9; x++) { const X = x * 16 + (y % 2 ? 8 : 0), Y = y * 16; g.strokeStyle = '#c3c8cf'; g.beginPath(); g.arc(X + 8, Y + 8, 7, 0, 7); g.stroke(); g.strokeStyle = 'rgba(20,20,24,.6)'; g.beginPath(); g.arc(X + 8, Y + 9.5, 7, .3, 2.8); g.stroke(); }
  }, [7, 5]),
  quilt: canvasTex(128, 128, (g, w) => {
    const q = g.createLinearGradient(0, 0, 32, 0); q.addColorStop(0, '#777'); q.addColorStop(.5, '#fff'); q.addColorStop(1, '#777');
    for (let i = 0; i < 4; i++) { g.save(); g.translate(i * 32, 0); g.fillStyle = q; g.fillRect(0, 0, 32, w); g.restore(); }
    g.fillStyle = 'rgba(0,0,0,.35)'; for (let i = 0; i < 4; i++) for (let j = 0; j < 16; j++) g.fillRect(i * 32, j * 8, 1.5, 5);
  }, [4, 1]),
  stone: canvasTex(256, 256, (g, w) => {
    g.fillStyle = '#8d857a'; g.fillRect(0, 0, w, w);
    for (let y = 0; y < 8; y++) for (let x = -1; x < 5; x++) { g.fillStyle = pick(['#b3a998', '#a79d8d', '#bdb4a4', '#9f9587']); g.fillRect(x * 64 + (y % 2) * 32 + 1.5, y * 32 + 1.5, 61, 29); }
  }, [3, 3])
};

// ---- erby ----
function drawArms(g, w, h, A) {
  g.fillStyle = A.a; g.fillRect(0, 0, w, h); g.fillStyle = A.b;
  if (A.div === 'pale') g.fillRect(w / 2, 0, w / 2, h);
  if (A.div === 'fess') g.fillRect(0, h * .36, w, h * .28);
  if (A.div === 'quarter') { g.fillRect(w / 2, 0, w / 2, h / 2); g.fillRect(0, h / 2, w / 2, h / 2); }
  if (A.div === 'bend') { g.beginPath(); g.moveTo(0, 0); g.lineTo(w * .3, 0); g.lineTo(w, h * .72); g.lineTo(w, h); g.lineTo(w * .7, h); g.lineTo(0, h * .28); g.fill(); }
  if (A.div === 'chevron') { g.beginPath(); g.moveTo(w / 2, h * .26); g.lineTo(w, h * .66); g.lineTo(w, h * .9); g.lineTo(w / 2, h * .5); g.lineTo(0, h * .9); g.lineTo(0, h * .66); g.fill(); }
  const s = Math.min(w, h) * .3; g.save(); g.translate(w / 2, h * .48); g.fillStyle = g.strokeStyle = A.c; g.beginPath();
  const poly = p => { g.beginPath(); p.forEach(([x, y], i) => g[i ? 'lineTo' : 'moveTo'](x * s, y * s)); g.closePath(); g.fill(); };
  switch (A.charge) {
    case 'cross': g.fillRect(-s * .2, -s, s * .4, s * 2); g.fillRect(-s * .8, -s * .35, s * 1.6, s * .4); break;
    case 'star': poly([...Array(12)].map((_, i) => { const r = i % 2 ? .42 : 1, a = i * Math.PI / 6; return [Math.sin(a) * r, -Math.cos(a) * r]; })); break;
    case 'tower': poly([[-.6, 1], [-.6, -.5], [-.8, -.5], [-.8, -1], [-.45, -1], [-.45, -.75], [-.18, -.75], [-.18, -1], [.18, -1], [.18, -.75], [.45, -.75], [.45, -1], [.8, -1], [.8, -.5], [.6, -.5], [.6, 1], [.22, 1], [.22, .4], [-.22, .4], [-.22, 1]]); break;
    case 'moon': g.arc(0, 0, s, .75, 5.53); g.bezierCurveTo(-s * .35, -s * .75, -s * .35, s * .75, s * .73, s * .68); g.fill(); break;
    case 'rose': for (let i = 0; i < 5; i++) { const a = i * 1.2566 - 1.57; g.beginPath(); g.arc(Math.cos(a) * s * .55, Math.sin(a) * s * .55, s * .45, 0, 7); g.fill(); } g.fillStyle = '#e2b021'; g.beginPath(); g.arc(0, 0, s * .3, 0, 7); g.fill(); break;
    case 'crown': poly([[-.95, .6], [-1, -.5], [-.5, .05], [0, -.85], [.5, .05], [1, -.5], [.95, .6]]); break;
    case 'rake': g.lineWidth = s * .18; g.beginPath(); g.moveTo(0, s); g.lineTo(0, -s * .5); g.moveTo(-s * .8, -s * .5); g.lineTo(s * .8, -s * .5); for (const x of [-.7, -.35, 0, .35, .7]) { g.moveTo(x * s, -s * .5); g.lineTo(x * s, -s); } g.stroke(); break;
    case 'lionish': // orlice
      poly([[0, -1], [.18, -.8], [.14, -.5], [.4, -.6], [1, -.95], [.9, -.4], [1, 0], [.75, .1], [.72, .4], [.45, .3], [.25, .4], [.5, 1], [.15, .8], [0, 1.1], [-.15, .8], [-.5, 1], [-.25, .4], [-.45, .3], [-.72, .4], [-.75, .1], [-1, 0], [-.9, -.4], [-1, -.95], [-.4, -.6], [-.14, -.5], [-.3, -.72]]);
  }
  g.restore();
}
const armsTex = A => A.tex || (A.tex = canvasTex(256, 320, (g, w, h) => {
  drawArms(g, w, h, A); g.fillStyle = 'rgba(0,0,0,.05)'; for (let i = 0; i < 1500; i++) g.fillRect(rand(0, w), rand(0, h), 1, rand(2, 12));
}));

// ---- nebe ----
const SKIES = {
  day: { top: '#3f7fc4', hor: '#d9e3e0', sun: '#fff0d0', dir: [.6, .6, .72], int: 3.9, amb: 1.2, cloud: .5, fog: '#c7d3d2' },
  grey: { top: '#6d7f90', hor: '#cfd0c8', sun: '#ffeedd', dir: [-.5, .7, .55], int: 2.7, amb: 1.6, cloud: .95, fog: '#bfc2bd' },
  dusk: { top: '#2c3a66', hor: '#f2bd8e', sun: '#ffd2a6', dir: [.72, .36, .6], int: 3.6, amb: 1, cloud: .6, fog: '#c98d68' }
};
const skyMat = new T3.ShaderMaterial({
  side: T3.BackSide, depthWrite: false, fog: false,
  uniforms: { top: { value: new T3.Color() }, hor: { value: new T3.Color() }, sun: { value: new T3.Color() }, dir: { value: new V3() }, cl: { value: .5 }, t: uTime },
  vertexShader: 'varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
  fragmentShader: `varying vec3 d;uniform vec3 top,hor,sun,dir;uniform float cl,t;
float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
float f(vec2 p){float a=.5,s=0.;for(int i=0;i<5;i++){s+=a*n(p);p=p*2.03+7.;a*=.5;}return s;}
void main(){vec3 v=normalize(d);float y=max(v.y,0.);vec3 c=mix(hor,top,pow(y,.55));float s=max(dot(v,normalize(dir)),0.);
c+=sun*(pow(s,8.)*.18+pow(s,90.)*.5+smoothstep(.9993,.9997,s)*6.);
vec2 q=v.xz/(y+.12)*.9+t*.006;float k=smoothstep(1.-cl*.72,1.08-cl*.3,f(q)+.18);float lit=f(q+dir.xz*.18);
c=mix(c,mix(sun*1.05,mix(top,hor,.6)*.75,smoothstep(.25,.75,lit)),k*smoothstep(.02,.22,y)*.85);
gl_FragColor=vec4(c,1.);
#include <tonemapping_fragment>
#include <colorspace_fragment>
}`
});

function waveMat(m, amp = .12) { // vlající látka: ohyb roste od žerdi
  m.onBeforeCompile = s => { s.uniforms.uT = uTime; s.vertexShader = 'uniform float uT;\n' + s.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
  #ifdef USE_MAP
  float wv=uv.x*uv.x; float wx=modelMatrix[3].x*3.+modelMatrix[3].z;
  transformed.z+=sin(uT*4.+position.x*5.+wx)*${amp.toFixed(3)}*uv.x; transformed.y+=sin(uT*3.+position.x*4.+wx)*${(amp * .4).toFixed(3)}*uv.x-wv*.06;
  #endif`); }; return m;
}

const World = {
  init(low) {
    const scene = this.scene = new T3.Scene(); this.low = low;
    scene.fog = new T3.Fog('#c7d3d2', 30, 260);
    const sky = this.sky = new T3.Mesh(new T3.SphereGeometry(500, 32, 20), skyMat); sky.frustumCulled = false; scene.add(sky);
    this.sun = new T3.DirectionalLight('#fff', 3); const sh = this.sun.shadow; this.sun.castShadow = true; sh.mapSize.set(low ? 1024 : 2048, low ? 1024 : 2048);
    Object.assign(sh.camera, { left: -13, right: 13, top: 13, bottom: -13, near: 1, far: 70 }); sh.bias = -.0006; sh.normalBias = .025;
    this.hemi = new T3.HemisphereLight('#bcd', '#8a6a48', 1); scene.add(this.sun, this.sun.target, this.hemi);
    this.envScene = new T3.Scene(); this.envScene.add(new T3.Mesh(new T3.SphereGeometry(500, 32, 20), skyMat));
    const eg = new T3.Mesh(new T3.CircleGeometry(400, 24), new T3.MeshBasicMaterial({ color: '#5d4630' })); eg.rotation.x = -Math.PI / 2; eg.position.y = -2; this.envScene.add(eg);
    for (let i = 0; i < 14; i++) { const a = i / 14 * 6.283, b = new T3.Mesh(new T3.BoxGeometry(5, 5, 1), new T3.MeshBasicMaterial({ color: i % 2 ? '#3a2a1c' : '#57412c' })); b.position.set(Math.sin(a) * 13, 0, Math.cos(a) * 13); b.lookAt(0, 0, 0); this.envScene.add(b); }
    this.build(); this.fx();
  },
  setSky(k, renderer) {
    if (this.cur === k) return; this.cur = k; const s = SKIES[k], u = skyMat.uniforms;
    u.top.value.set(s.top); u.hor.value.set(s.hor); u.sun.value.set(s.sun); u.dir.value.set(...s.dir).normalize(); u.cl.value = s.cloud;
    this.sun.color.set(s.sun); this.sun.intensity = s.int; this.sun.position.copy(u.dir.value).multiplyScalar(34);
    this.hemi.intensity = s.amb; this.hemi.color.set(s.top).lerp(new T3.Color(s.hor), .6); this.scene.fog.color.set(s.fog);
    const pm = new T3.PMREMGenerator(renderer), old = this.env; this.env = pm.fromScene(this.envScene, .02, .1, 1000); this.scene.environment = this.env.texture; old && old.dispose(); pm.dispose();
  },
  build() {
    const S = this.scene, wood = new T3.MeshStandardMaterial({ map: TEX.wood, roughness: .9, envMapIntensity: .5 }), dark = new T3.MeshStandardMaterial({ map: TEX.wood, color: '#9b8570', roughness: .95, envMapIntensity: .4 });
    const O = new T3.Object3D(), inst = (g, m, n, f, cast = true) => { const i = new T3.InstancedMesh(g, m, n); let k = 0; for (let j = 0; j < n; j++) { O.position.set(0, 0, 0); O.rotation.set(0, 0, 0); O.scale.set(1, 1, 1); if (f(O, j, i) === false) continue; O.updateMatrix(); i.setMatrixAt(k++, O.matrix); } i.count = k; i.castShadow = cast; i.receiveShadow = true; S.add(i); return i; };
    const gr = new T3.Mesh(new T3.CircleGeometry(13, 64), new T3.MeshStandardMaterial({ map: TEX.ground, bumpMap: TEX.ground, bumpScale: 1.5, roughness: 1, envMapIntensity: .35 })); gr.rotation.x = -Math.PI / 2; gr.receiveShadow = true; S.add(gr);
    const grass = new T3.Mesh(new T3.RingGeometry(12.5, 420, 64, 1), new T3.MeshStandardMaterial({ color: '#6c8042', roughness: 1, envMapIntensity: .3 })); grass.rotation.x = -Math.PI / 2; grass.position.y = -.02; S.add(grass);
    // palisáda
    const N = 150, gate = a => Math.abs(Math.atan2(Math.sin(a), Math.cos(a))) < .16;
    const post = new T3.CylinderGeometry(.17, .2, 1.45, 7); inst(post, wood, N, (o, i) => { const a = i / N * 6.2832; if (gate(a)) return false; o.position.set(Math.sin(a) * 10.9, .62 + rand(-.05, .08), Math.cos(a) * 10.9); o.rotation.set(rand(-.03, .03), rand(0, 6), rand(-.03, .03)); });
    inst(new T3.ConeGeometry(.17, .28, 7), wood, N, (o, i) => { const a = i / N * 6.2832; if (gate(a)) return false; o.position.set(Math.sin(a) * 10.9, 1.44, Math.cos(a) * 10.9); });
    const rail = new T3.Mesh(new T3.TorusGeometry(10.72, .06, 6, 90, 6.2832 - .34), dark); rail.rotation.set(Math.PI / 2, 0, Math.PI / 2 + .17); rail.position.y = 1.02; rail.castShadow = true; S.add(rail);
    // tribuny
    const M = 44, wS = r => 2 * Math.PI * r / M * 1.02;
    for (let t = 0; t < 4; t++) { const r = 12.7 + t * 1.15, h = 1 + t * .62; inst(new T3.BoxGeometry(wS(r), h, 1.15), t % 2 ? dark : wood, M, (o, i) => { const a = (i + .5) / M * 6.2832; if (gate(a) || Math.abs(Math.sin(a / 2)) < .1) return false; o.position.set(Math.sin(a) * r, h / 2, Math.cos(a) * r); o.rotation.y = a; }, false); }
    // dav
    const cols = ['#8c2f2b', '#2f5587', '#b98a2f', '#56703a', '#7a5a44', '#c8b48a', '#5a3b5e', '#9a5a2a', '#d8cdb4', '#3f4a52'], skin = ['#e0b08c', '#cf9a76', '#eec3a2'];
    const pts = []; for (let t = 0; t < 4; t++) { const r = 12.75 + t * 1.15, n = Math.floor(6.2832 * r / (this.low ? .95 : .66)); for (let i = 0; i < n; i++) { const a = (i + rand(-.25, .25)) / n * 6.2832; if (Math.abs(Math.sin(a / 2)) < .13 || (t > 0 && Math.abs(Math.sin((a - Math.PI) / 2)) < .13) || Math.random() < .1) continue; pts.push([Math.sin(a) * r, 1 + t * .62, Math.cos(a) * r, a, rand(.88, 1.08)]); } }
    const crowdMat = c => { const m = new T3.MeshStandardMaterial({ color: c, roughness: 1, envMapIntensity: .5 }); m.onBeforeCompile = s => { s.uniforms.uT = uTime; s.uniforms.uC = uCheer; s.vertexShader = 'uniform float uT,uC;attribute float ph;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\ntransformed.y+=abs(sin(uT*(5.+ph)+ph*9.))*uC*.42;transformed.x+=sin(uT*1.3+ph*20.)*.04;'); }; return m; };
    const ph = new Float32Array(pts.length).map(() => Math.random() * 2), add = (g, arr) => { g.setAttribute('ph', new T3.InstancedBufferAttribute(ph, 1)); const m = inst(g, crowdMat('#fff'), pts.length, (o, i) => { const p = pts[i]; o.position.set(p[0], p[1], p[2]); o.rotation.y = p[3] + Math.PI; o.scale.setScalar(p[4]); }, false); pts.forEach((_, i) => m.setColorAt(i, new T3.Color(pick(arr)))); m.receiveShadow = false; return m; };
    const prof = [[.24, 0], [.25, .4], [.21, .7], [.25, 1.0], [.17, 1.12], [.07, 1.17]].map(p => new T3.Vector2(...p));
    add(new T3.LatheGeometry(prof, 8).scale(1, 1, .7), cols); add(new T3.SphereGeometry(.125, 8, 7).translate(0, 1.28, 0), skin);
    add(new T3.SphereGeometry(.145, 8, 5, 0, 6.3, 0, 1.6).translate(0, 1.3, -.01), ['#4a3222', '#2c211a', '#8b6a3c', '#a8433a', '#ddd0b4', '#3f5a3a', '#6a6a6a']);
    // panská lóže naproti bráně
    const box = new T3.Group(); box.position.set(0, 0, -15.6); S.add(box);
    const B = (w, h, d, x, y, z, m) => { const b = new T3.Mesh(new T3.BoxGeometry(w, h, d), m); b.position.set(x, y, z); b.castShadow = b.receiveShadow = true; box.add(b); return b; };
    const red = new T3.MeshStandardMaterial({ color: '#8f1626', roughness: .85, side: T3.DoubleSide }), stripe = new T3.MeshStandardMaterial({ roughness: .9, side: T3.DoubleSide, map: canvasTex(256, 32, (g, w, h) => { for (let i = 0; i < 8; i++) { g.fillStyle = i % 2 ? '#efe6d2' : '#9d1b2c'; g.fillRect(i * 32, 0, 32, h); } }) });
    B(6, 2.1, 4, 0, 1.05, 0, dark); for (const x of [-2.8, 2.8]) for (const z of [-1.8, 1.8]) B(.16, 3.2, .16, x, 3.6, z, wood); B(6, .9, .1, 0, 2.5, 1.95, red);
    const roof = new T3.Mesh(new T3.CylinderGeometry(.01, 1, 1, 4, 1, true).rotateY(Math.PI / 4), stripe); roof.scale.set(4.7, 1.5, 3.4); roof.position.set(0, 5.9, 0); roof.castShadow = true; box.add(roof);
    B(6.7, .45, .05, 0, 5.05, 2.4, stripe); for (const x of [-1.2, 0, 1.2]) { B(.8, 1.7, .3, x, 2.95, .4, red); const p = new T3.Mesh(new T3.LatheGeometry(prof, 12).scale(1, 1, .8), new T3.MeshStandardMaterial({ color: x ? '#2f5587' : '#d9a62a', roughness: .8 })); p.position.set(x, 2.1, .8); const h = new T3.Mesh(new T3.SphereGeometry(.13, 12, 10), new T3.MeshStandardMaterial({ color: '#e0b08c' })); h.position.set(x, 3.4, .8); box.add(p, h); if (!x) { const c = new T3.Mesh(new T3.CylinderGeometry(.13, .11, .1, 8, 1, true), new T3.MeshStandardMaterial({ color: '#f0c040', metalness: 1, roughness: .3, side: T3.DoubleSide })); c.position.set(0, 3.51, .8); box.add(c); } }
    // praporce
    const pole = new T3.CylinderGeometry(.045, .06, 6.4, 7), NF = 14; inst(pole, dark, NF, (o, i) => { const a = (i + .5) / NF * 6.2832; o.position.set(Math.sin(a) * 11.7, 3.2, Math.cos(a) * 11.7); });
    const fg = new T3.PlaneGeometry(1.7, 1.15, 14, 4).translate(.85, 0, 0); for (let i = 0; i < NF; i++) { const a = (i + .5) / NF * 6.2832, m = new T3.Mesh(fg, waveMat(new T3.MeshStandardMaterial({ map: armsTex((i % 2 ? HERO_ARMS : FOES[i / 2 % FOES.length]?.arms) || HERO_ARMS), side: T3.DoubleSide, roughness: .9, envMapIntensity: .6 }), .16)); m.position.set(Math.sin(a) * 11.7, 5.75, Math.cos(a) * 11.7); m.rotation.y = -.35; m.castShadow = true; S.add(m); }
    // erby na palisádě
    const sh = shieldGeo(.62, .78); for (let i = 0; i < 16; i++) { const a = (i + .5) / 16 * 6.2832, m = new T3.Mesh(sh, new T3.MeshStandardMaterial({ map: armsTex(pick(FOES).arms), roughness: .6, side: T3.DoubleSide })); m.position.set(Math.sin(a) * 10.62, .85, Math.cos(a) * 10.62); m.rotation.y = a; m.castShadow = true; S.add(m); }
    // stany
    for (const [x, z, c, s] of [[-24, -14, '#c9b48a', 1.2], [-29, -4, '#9d1b2c', 1.5], [25, -11, '#2f5587', 1.4], [30, 2, '#d8cdb4', 1.2], [-26, 10, '#56703a', 1.1], [22, 16, '#b98a2f', 1.2]]) { const m = new T3.MeshStandardMaterial({ color: c, roughness: .9, side: T3.DoubleSide }), t = new T3.Mesh(new T3.LatheGeometry([[2.6, 0], [2.3, 2.6], [2.55, 2.55], [1, 4], [.05, 5.4]].map(p => new T3.Vector2(...p)), 14), m); t.scale.setScalar(s * 1.25); t.position.set(x, 0, z); S.add(t); }
    // hrad
    const st = new T3.MeshStandardMaterial({ map: TEX.stone, color: '#e8dfcf', roughness: 1, envMapIntensity: .4 }), rf = new T3.MeshStandardMaterial({ color: '#8c3b2a', roughness: 1 }), C = new T3.Group(); C.position.set(26, 7, -118); C.rotation.y = -.2; S.add(C);
    const tw = (x, z, r, h, cone) => { const a = new T3.Mesh(new T3.CylinderGeometry(r, r * 1.08, h, 14), st); a.position.set(x, h / 2, z); C.add(a); const b = new T3.Mesh(new T3.CylinderGeometry(r * 1.18, r * 1.1, 2.4, 14), st); b.position.set(x, h, z); C.add(b); if (cone) { const c = new T3.Mesh(new T3.ConeGeometry(r * 1.35, r * 2.4, 14), rf); c.position.set(x, h + 1.2 + r * 1.2, z); C.add(c); } };
    const wl = (x, z, w, h, d) => { const a = new T3.Mesh(new T3.BoxGeometry(w, h, d), st); a.position.set(x, h / 2, z); C.add(a); for (let i = 0; i < w / 2.4; i++) { const m = new T3.Mesh(new T3.BoxGeometry(1.3, 1.3, d), st); m.position.set(x - w / 2 + 1 + i * 2.4, h + .6, z); C.add(m); } };
    wl(-14, 4, 26, 11, 3); wl(13, 4, 26, 11, 3); wl(0, -10, 24, 19, 14); tw(-27, 4, 4.4, 18, 1); tw(26, 4, 4.4, 17, 1); tw(-4, 5, 3.4, 16, 1); tw(5, 5, 3.4, 16, 1); tw(10, -12, 5.4, 34, 1); tw(-12, -12, 3.8, 26, 1);
    const hr = new T3.Mesh(new T3.ConeGeometry(9.5, 9, 4).rotateY(.785), rf); hr.scale.set(1.8, 1, 1); hr.position.set(0, 23.5, -10); C.add(hr);
    // kopce a les
    const hill = (x, z, r, h, c) => { const m = new T3.Mesh(new T3.SphereGeometry(1, 28, 12, 0, 6.3, 0, 1.6), new T3.MeshStandardMaterial({ color: c, roughness: 1, envMapIntensity: .3 })); m.scale.set(r, h, r * .7); m.position.set(x, -1, z); S.add(m); };
    hill(26, -118, 72, 9, '#63783f'); hill(-90, -150, 100, 30, '#5a7044'); hill(130, -170, 110, 38, '#526a47'); hill(-160, 20, 90, 28, '#5f7446'); hill(150, 40, 90, 26, '#5f7446'); hill(0, 190, 130, 26, '#5a7044'); hill(-20, -260, 200, 46, '#4b6350');
    const tr = []; for (let i = 0; i < (this.low ? 170 : 380); i++) { const a = rand(0, 6.283), r = rand(40, 105); if (Math.abs(Math.atan2(Math.sin(a - 2.93), Math.cos(a - 2.93))) < .42 && r > 48) continue; tr.push([Math.sin(a) * r, Math.cos(a) * r, rand(.8, 1.6)]); }
    inst(new T3.ConeGeometry(1.7, 5.4, 7).translate(0, 3.4, 0), new T3.MeshStandardMaterial({ color: '#3d5a34', roughness: 1, flatShading: true, envMapIntensity: .3 }), tr.length, (o, i) => { o.position.set(tr[i][0], 0, tr[i][1]); o.scale.setScalar(tr[i][2]); o.rotation.y = i; }, false);
    // stojany se zbraněmi, sudy a sláma u palisády
    const hay = new T3.MeshStandardMaterial({ color: '#c9a24a', roughness: 1 }); inst(new T3.BoxGeometry(1, .55, .6), hay, 9, (o, i) => { const a = 1.1 + (i / 3 | 0) * 1.6; const r = 10.1; o.position.set(Math.sin(a) * r + (i % 3 === 2 ? 0 : (i % 3 - .5) * 1.05 * Math.cos(a)), i % 3 === 2 ? .83 : .28, Math.cos(a) * r - (i % 3 === 2 ? 0 : (i % 3 - .5) * 1.05 * Math.sin(a))); o.rotation.y = a + rand(-.08, .08); });
    const br = new T3.CylinderGeometry(.3, .3, .85, 14); inst(br, dark, 6, (o, i) => { const a = 2 + i * .9; o.position.set(Math.sin(a) * 10.2, .42, Math.cos(a) * 10.2); });
  },
  // ---- částice ----
  fx() {
    const n = this.pn = 420, g = new T3.BufferGeometry(); this.pp = new Float32Array(n * 3); this.pc = new Float32Array(n * 4); this.ps = new Float32Array(n); this.pv = new Float32Array(n * 3); this.pl = new Float32Array(n * 3); this.pi = 0;
    g.setAttribute('position', new T3.BufferAttribute(this.pp, 3)); g.setAttribute('col', new T3.BufferAttribute(this.pc, 4)); g.setAttribute('sz', new T3.BufferAttribute(this.ps, 1));
    this.pts = new T3.Points(g, new T3.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { h: { value: 800 } },
      vertexShader: 'attribute vec4 col;attribute float sz;uniform float h;varying vec4 c;void main(){c=col;vec4 p=modelViewMatrix*vec4(position,1.);gl_Position=projectionMatrix*p;gl_PointSize=min(sz*h/max(-p.z,.2),h*.25);}',
      fragmentShader: 'varying vec4 c;void main(){float r=length(gl_PointCoord-.5)*2.;if(r>1.||c.a<.01)discard;gl_FragColor=vec4(c.rgb,c.a*smoothstep(1.,.45,r));\n#include <colorspace_fragment>\n}' })); this.pts.frustumCulled = false; this.scene.add(this.pts);
  },
  emit(p, dir, n, kind) {
    const K = { spark: [2.6, 9, .012, .5, [3, 2.2, .9], 7], green: [2.6, 8, .013, .6, [.9, 3, 1.2], 6], blood: [1, 3, .026, .7, [.32, .012, .015], 9], dust: [.2, .8, .5, 1.1, [.52, .4, .27], -.15] }[kind];
    for (let i = 0; i < n; i++) {
      const j = this.pi = (this.pi + 1) % this.pn, s = rand(K[0], K[1]) * .5; this.pp.set([p.x + rand(-.03, .03), p.y + rand(-.03, .03), p.z + rand(-.03, .03)], j * 3);
      this.pv.set([dir.x * s + rand(-1, 1) * s * .7, dir.y * s + rand(-.3, 1) * s * .8, dir.z * s + rand(-1, 1) * s * .7], j * 3); this.pl.set([K[3] * rand(.5, 1), K[3], K[5]], j * 3); this.ps[j] = K[2] * rand(.6, 1.5); this.pc.set([...K[4], kind === 'dust' ? .2 : 1], j * 4);
    }
  },
  update(dt) {
    uTime.value += dt; uCheer.value += (.12 - uCheer.value) * Math.min(1, dt * .8);
    for (let i = 0; i < this.pn; i++) { const l = this.pl[i * 3]; if (l <= 0) continue; const a = this.pl[i * 3] = l - dt, g = this.pl[i * 3 + 2]; this.pv[i * 3 + 1] -= g * dt; for (let k = 0; k < 3; k++) this.pp[i * 3 + k] += this.pv[i * 3 + k] * dt; if (this.pp[i * 3 + 1] < .01) { this.pp[i * 3 + 1] = .01; this.pv[i * 3] *= .5; this.pv[i * 3 + 2] *= .5; this.pv[i * 3 + 1] *= -.3; } this.pc[i * 4 + 3] = Math.max(0, a / this.pl[i * 3 + 1]) * (g < 0 ? .3 : 1); }
    const A = this.pts.geometry.attributes; A.position.needsUpdate = A.col.needsUpdate = A.sz.needsUpdate = true;
  }
};

function shieldGeo(w, h) { // prohnutý gotický štít, líc míří do -Z
  const R = 14, C = 10, p = [], u = [], ix = []; for (let r = 0; r <= R; r++) { const v = r / R, hw = w / 2 * (v < .38 ? 1 : Math.sqrt(Math.max(0, 1 - Math.pow((v - .38) / .62, 1.9)))); for (let c = 0; c <= C; c++) { const s = c / C * 2 - 1, x = s * hw; p.push(x, h * (.45 - v), x * x * .9 - .06); u.push(.5 - x / w, 1 - v); } }
  for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) { const a = r * (C + 1) + c, b = a + C + 1; ix.push(a, a + 1, b, b, a + 1, b + 1); }
  const g = new T3.BufferGeometry(); g.setAttribute('position', new T3.Float32BufferAttribute(p, 3)); g.setAttribute('uv', new T3.Float32BufferAttribute(u, 2)); g.setIndex(ix); g.computeVertexNormals(); return g;
}
