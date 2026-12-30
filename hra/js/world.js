'use strict';
// Aréna, nebe, dav, praporce a částice.
const T3 = THREE, V3 = T3.Vector3;
const uCheer = { value: .15 };
const ARENA_R = 9.7;

function canvasTex(w, h, draw, rep, srgb = true) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
  const t = new T3.CanvasTexture(c); if (srgb) t.colorSpace = T3.SRGBColorSpace; t.anisotropy = 4;
  if (rep) { t.wrapS = t.wrapT = T3.RepeatWrapping; t.repeat.set(rep[0], rep[1]); } return t;
}
const TEX = {
  wood: canvasTex(512, 512, (g, w) => {
    for (let i = 0; i < 4; i++) {
      const k = rand(-10, 10); g.fillStyle = `rgb(${104 + k},${90 + k},${74 + k})`; g.fillRect(i * 128, 0, 128, w);
      for (let j = 0; j < 90; j++) { g.strokeStyle = pick(['rgba(30,22,15,', 'rgba(160,146,124,', 'rgba(50,40,30,']) + rand(.08, .34) + ')'; g.lineWidth = rand(.6, 2); g.beginPath(); const x = i * 128 + rand(3, 125); g.moveTo(x, 0); g.bezierCurveTo(x + rand(-7, 7), 160, x + rand(-7, 7), 340, x, w); g.stroke(); }
      for (let j = 0; j < 2; j++) { const x = i * 128 + rand(25, 100), y = rand(30, 480); for (let q = 0; q < 6; q++) { g.strokeStyle = `rgba(28,18,10,${.5 - q * .07})`; g.beginPath(); g.ellipse(x, y, 3 + q * 2.4, 6 + q * 4, 0, 0, 7); g.stroke(); } }
      g.fillStyle = 'rgba(8,6,4,.92)'; g.fillRect(i * 128, 0, 5, w);
    }
  }, [1, 1]),
  weave: canvasTex(128, 128, (g, w) => { for (let y = 0; y < 64; y++) for (let x = 0; x < 64; x++) { const v = ((x + y) % 2 ? 170 : 105) + rand(-28, 28) | 0; g.fillStyle = `rgb(${v},${v},${v})`; g.fillRect(x * 2, y * 2, 2, 2); } }, [14, 14], false),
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
  drawArms(g, w, h, A); g.globalCompositeOperation = 'saturation'; g.fillStyle = 'rgba(120,115,110,.38)'; g.fillRect(0, 0, w, h); g.globalCompositeOperation = 'multiply'; g.fillStyle = '#cfc6b6'; g.fillRect(0, 0, w, h); g.globalCompositeOperation = 'source-over';
  for (let i = 0; i < 2600; i++) { g.fillStyle = pick(['rgba(20,14,8,.09)', 'rgba(230,220,200,.07)']); g.fillRect(rand(0, w), rand(0, h), 1, rand(3, 22)); }
  for (let i = 0; i < 26; i++) { const x = rand(0, w), y = h - rand(0, 1) ** 2 * h, q = rand(8, 46), a = g.createRadialGradient(x, y, 0, x, y, q); a.addColorStop(0, 'rgba(50,36,22,.3)'); a.addColorStop(1, 'rgba(50,36,22,0)'); g.fillStyle = a; g.fillRect(x - q, y - q, q * 2, q * 2); }
}, [1, 1]));

const flagTex = A => canvasTex(256, 320, (g, w, h) => { // čistší barvy než na štítech, jen jemné stárnutí
  drawArms(g, w, h, A); for (let i = 0; i < 900; i++) { g.fillStyle = pick(['rgba(30,20,10,.05)', 'rgba(255,248,230,.06)']); g.fillRect(rand(0, w), rand(0, h), 1, rand(3, 22)); }
}, [1, 1]);
const FEST = ['#b3222c', '#e0ac2c', '#24589c', '#ece2ca', '#2f7a44']; // slavnostní barvy

// ---- nebe ----
const SKIES = { // fd = hustota mlhy, fh = jak rychle řídne s výškou
  day: { top: '#2f74bb', hor: '#a3c9e6', sun: '#ffeccb', dir: [.62, .55, .66], int: 3.6, amb: .75, cloud: .5, fog: '#c3d3dc', fd: .011, fh: .2, ex: 1.5, sat: 1.06, tint: [1.02, 1, .97] },
  grey: { top: '#6f9ac0', hor: '#c6d8e4', sun: '#fff4e2', dir: [-.45, .7, .55], int: 2.7, amb: .8, cloud: .8, fog: '#c5cfd4', fd: .018, fh: .16, ex: 1.55, sat: .98, tint: [1, 1, 1] },
  dusk: { top: '#4f82b8', hor: '#f2c88f', sun: '#ffd49c', dir: [.6, .36, .78], int: 4, amb: 1, cloud: .6, fog: '#d5c3ab', fd: .015, fh: .18, ex: 1.45, sat: 1.04, tint: [1.03, 1, .95] },
  rain: { top: '#5d7890', hor: '#aebcc6', sun: '#e8eef2', dir: [-.4, .8, .5], int: 1.5, amb: 1.05, cloud: 1, fog: '#a9b5bd', fd: .026, fh: .13, ex: 1.6, sat: .96, tint: [.99, 1, 1.02], wet: 1, glow: .8, fire: .4 },
  night: { top: '#0c1a36', hor: '#2b4468', sun: '#b4c9ee', dir: [-.5, .66, .58], int: 2.7, amb: 1.75, cloud: .35, fog: '#22334f', fd: .011, fh: .2, ex: 1.95, exl: 2.1, sat: 1.02, tint: [1.04, 1, .95], star: 1, glow: 3.2, fire: 1 }
};
const std = (color, metalness, roughness, o) => new T3.MeshStandardMaterial(Object.assign({ color, metalness, roughness }, o));
const skyMat = new T3.ShaderMaterial({
  side: T3.BackSide, depthWrite: false, fog: false,
  uniforms: { top: { value: new T3.Color() }, hor: { value: new T3.Color() }, sun: { value: new T3.Color() }, dir: { value: new V3() }, cl: { value: .5 }, t: uTime, st: { value: 0 } },
  vertexShader: 'varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
  fragmentShader: `varying vec3 d;uniform vec3 top,hor,sun,dir;uniform float cl,t,st;
float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
float f(vec2 p){float a=.5,s=0.;for(int i=0;i<5;i++){s+=a*n(p);p=p*2.03+7.;a*=.5;}return s;}
void main(){vec3 v=normalize(d);float y=max(v.y,0.);vec3 c=mix(hor,top,pow(y,.55));float s=max(dot(v,normalize(dir)),0.);
c+=sun*(pow(s,8.)*.18+pow(s,90.)*.5+smoothstep(.9993,.9997,s)*6.*(1.-st));
if(st>0.){vec3 g=v*170.,i=floor(g);vec3 e=fract(g)-.5;float k=h(i.xy+i.z*17.3);c+=vec3(.9,.95,1.1)*st*step(.985,k)*smoothstep(.32,.0,length(e))*(.35+.65*h(i.yz))*(.75+.25*sin(t*3.+k*900.))*smoothstep(.02,.25,y);
float mo=smoothstep(.99925,.99945,s);c=mix(c,vec3(1.5,1.55,1.6)*(.72+.4*n(v.xy*60.)),mo*st);}
vec2 q=v.xz/(y+.12)*.9+t*.006;float k=smoothstep(1.-cl*.72,1.08-cl*.3,f(q)+.18);float lit=f(q+dir.xz*.18);
c=mix(c,mix(vec3(1.)*.4+sun*.68,mix(top,hor,.8)*.92,smoothstep(.25,.75,lit)),k*smoothstep(.02,.22,y)*.85);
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
    if (low) scene.fog = Krajina.on ? new T3.Fog('#c7d3d2', 14, 380) : new T3.Fog('#c7d3d2', 8, 120);
    const sky = this.sky = new T3.Mesh(new T3.SphereGeometry(500, 32, 20), skyMat); sky.frustumCulled = false; scene.add(sky);
    this.sun = new T3.DirectionalLight('#fff', 3); const sh = this.sun.shadow; this.sun.castShadow = true; sh.mapSize.set(low ? 1024 : 4096, low ? 1024 : 4096);
    Object.assign(sh.camera, { left: -13, right: 13, top: 13, bottom: -13, near: 1, far: 70 }); sh.bias = -.0006; sh.normalBias = .03; sh.radius = 26;
    this.hemi = new T3.HemisphereLight('#bcd', '#8a6a48', 1); scene.add(this.sun, this.sun.target, this.hemi);
    this.envScene = new T3.Scene(); this.envScene.add(new T3.Mesh(new T3.SphereGeometry(500, 32, 20), skyMat));
    const eg = new T3.Mesh(new T3.CircleGeometry(400, 24), new T3.MeshBasicMaterial({ color: '#4d463d' })); eg.rotation.x = -Math.PI / 2; eg.position.y = -2; this.envScene.add(eg);
    for (let i = 0; i < 14; i++) { const a = i / 14 * 6.283, b = new T3.Mesh(new T3.BoxGeometry(5, 5, 1), new T3.MeshBasicMaterial({ color: i % 2 ? '#2e2822' : '#4a4239' })); b.position.set(Math.sin(a) * 13, 0, Math.cos(a) * 13); b.lookAt(0, 0, 0); this.envScene.add(b); }
    this.build(); this.fx(); Weather.init(this, low); this.setPlace('louka');
  },
  setPlace(p) { // louka za hradem, nebo hradní nádvoří (postaví se, až když je potřeba)
    if (this.where === p) return; this.where = p; this.stone = p === 'hrad'; if (this.stone && !this.yard) { this.yard = Yard.build(this); this.scene.add(this.yard); } this.field.visible = !this.stone; if (this.yard) this.yard.visible = this.stone; const c = this.sun.shadow.camera, e = this.stone ? 16.5 : 13; c.left = c.bottom = -e; c.right = c.top = e; c.updateProjectionMatrix(); this.cur = null;
  },
  set(place, sky, renderer) { this.setPlace(place || 'louka'); this.setSky(sky, renderer); },
  lit: 1, // částice bez vlastního světla v noci potemní
  setSky(k, renderer) {
    this.lit = { night: .36, rain: .8 }[k] || 1;
    if (this.cur === k) return; this.cur = k; const s = SKIES[k], u = skyMat.uniforms; Weather.set(s, this.stone); if (this.low) renderer.toneMappingExposure = s.exl || 1.5; u.st.value = s.star || 0;
    u.top.value.set(s.top); u.hor.value.set(s.hor); u.sun.value.set(s.sun); u.dir.value.set(s.dir[0], this.stone ? Math.max(.82, s.dir[1]) : s.dir[1], s.dir[2]).normalize(); u.cl.value = s.cloud;
    this.sun.color.set(s.sun); this.sun.intensity = s.int; this.sun.position.copy(u.dir.value).multiplyScalar(34);
    this.hemi.intensity = this.low ? s.amb + .5 : s.amb; if (!this.low) { const p = Post.u, c = new T3.Color(s.sun).multiplyScalar(s.int * .32); p.fc.value.set(s.fog); p.sc.value.copy(c); p.sd.value.copy(u.dir.value); p.fd.value = s.fd * (this.stone ? .42 : 1); p.fh.value = s.fh * (this.stone ? .5 : 1); p.ex.value = s.ex; p.sat.value = s.sat; p.tint.value.setRGB(...s.tint); } this.hemi.color.set(s.top).lerp(new T3.Color(s.hor), .6); this.scene.fog && this.scene.fog.color.set(s.fog);
    Krajina.sky(s, this.sun.color, u.dir.value);
    const pm = new T3.PMREMGenerator(renderer), old = this.env, dull = x => { const l = x.r * .21 + x.g * .72 + x.b * .07; x.lerp(new T3.Color(l, l, l), .62); }; // odrazy a stíny míň modré než obloha
    dull(u.top.value); dull(u.hor.value); dull(this.hemi.color); this.env = pm.fromScene(this.envScene, .02, .1, 1000); this.scene.environment = this.env.texture; if (Scan.on) this.mirror(renderer, pm); u.top.value.set(s.top); u.hor.value.set(s.hor); this.scene.environment = this.env.texture; old && old.dispose(); pm.dispose();
  },
  mirror(r, pm) { // kov odráží skutečné okolí: hradby, tribuny, dav i zem, vyfocené ze středu arény
    for (const m of METALS) m.envMap = this.env.texture; const rt = new T3.WebGLCubeRenderTarget(256, { type: T3.HalfFloatType }), c = new T3.CubeCamera(.3, 600, rt), hid = this.scene.children.filter(o => o.userData.live && o.visible); hid.forEach(o => { o.visible = false; });
    c.position.set(0, 1.25, 0); Crowd.all(); this.scene.updateMatrixWorld(true); c.update(r, this.scene); const old = this.envM;
    const cp = this.mirS ||= (() => { const S = new T3.Scene(); S.add(new T3.Mesh(new T3.SphereGeometry(10, 24, 16), new T3.ShaderMaterial({ side: T3.BackSide, uniforms: { e: { value: null } }, vertexShader: 'varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'uniform samplerCube e;varying vec3 d;void main(){vec3 c=textureCube(e,d).rgb;c=c.r>=0.&&c.g>=0.&&c.b>=0.&&c.r+c.g+c.b<900.?min(c,vec3(9.)):vec3(.3);c=mix(c,vec3(dot(c,vec3(.21,.72,.07))),.4);gl_FragColor=vec4(c,1.);}' }))); return S; })();
    cp.children[0].material.uniforms.e.value = rt.texture; this.envM = pm.fromScene(cp, 0, .1, 50); for (const m of METALS) m.envMap = this.envM.texture; hid.forEach(o => { o.visible = true; }); rt.dispose(); old && old.dispose();
  },
  ground(yard) { // udusané bláto s kalužemi, na nádvoří dlažba; výpočet ve světových souřadnicích
    const m = new T3.MeshStandardMaterial({ roughness: 1, envMapIntensity: .9 });
    m.onBeforeCompile = s => {
      s.uniforms.uWet = uWet; s.uniforms.uT = uTime;
      s.vertexShader = 'varying vec3 vWP;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvWP=(modelMatrix*vec4(transformed,1.)).xyz;');
      const sc = Scan.on; s.fragmentShader = 'uniform float uWet,uT;varying vec3 vWP;' + NOISE + BUMP + (sc ? Scan.bind(s, yard ? ['sterk_c', 'sterk_n', 'kamen_n'] : ['hlina_c', 'hlina_n', 'sterk_c', 'sterk_n', 'trava_c']) + TRI + SOIL : '') + `
        vec2 rip(vec2 p){vec2 s=vec2(0.);for(int k=0;k<2;k++){vec2 i=floor(p),e=fract(p)-.5;float a=h3(vec3(i,float(k)*3.+1.)),t=fract(uT*1.5+a);e+=(vec2(h3(vec3(i,floor(uT*1.5+a))),a)-.5)*.5;float r=length(e),x=r-t*.42;s+=e/max(r,.02)*cos(x*70.)*(1.-smoothstep(.0,.07,abs(x)))*(1.-t);p=p*1.31+4.7;}return s;} /* sklon kruhů od kapek */
        ${yard ? 'vec3 cob(vec2 p){vec2 i=floor(p),f=fract(p);float a=9.,b=9.,id=0.;for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++){vec2 g=vec2(x,y),c=i+g;vec2 o=vec2(h3(vec3(c,1.)),h3(vec3(c,2.)))*.62+.19;float d=length(g+o-f);if(d<a){b=a;a=d;id=h3(vec3(c,5.));}else b=min(b,d);}return vec3(b-a,id,a);}' : ''}
` + s.fragmentShader.replace('#include <metalnessmap_fragment>', `#include <metalnessmap_fragment>
        vec3 q=vec3(vWP.x,0.,vWP.z);float fw=max(length(dFdx(vWP)),length(dFdy(vWP)))*.7;vec4 gB=fbd(q*.42+3.,fw*.42),gM=fbd(q*2.3,fw*2.3),gF=fbd(q*11.,fw*11.);float big=gB.w,mid=gM.w,fin=gF.w,gr=${sc ? '.56' : 'mix(.5,n3(q*62.),bl(fw*62.))'},R=length(vWP.xz);
        vec4 gT=n3d(vec3(q.x*3.1+big*3.,1.,q.z*3.1));float trod=gT.w;float hgt=big*.55+mid*.32+fin*.13;vec3 dH=gB.xyz*.231+gM.xyz*.736+gF.xyz*1.43;dH.y=0.;float aw=min(.12,length(dH)*fw*.8); /* okraj kaluže nikdy ostřejší než bod obrazu */
        ${sc ? `Soil so=soil(${yard ? 't_sterk_c,t_sterk_n' : 't_hlina_c,t_hlina_n'},vWP.xz,${yard ? '.55' : '.62'},smoothstep(.36,.62,mid));so.c/=${yard ? mean('sterk') : mean('hlina')};
        ${yard ? '' : `Soil s2=soil(t_sterk_c,t_sterk_n,vWP.xz+3.7,.8,.0);s2.c/=${mean('sterk')};float gk=smoothstep(.47,.6,mid*.6+big*.5+(s2.h-.5)*.3);so.c=mix(so.c,s2.c,gk);so.g=mix(so.g,s2.g,gk);so.h=mix(so.h,s2.h,gk);`}
        so.c=mix(vec3(dot(so.c,vec3(.3,.6,.1))),so.c,.75);hgt+=(so.h-.5)*.045;fin=mix(fin,.5+(so.h-.5)*.5,.6);` : ''}
        float grass=${yard ? '0.' : 'smoothstep(10.6,13.,R+(mid-.5)*2.)*(1.-smoothstep(2.6,1.3,abs(vWP.x-sin(vWP.z*.045)*7.*smoothstep(14.,70.,vWP.z))+(mid-.5)*1.6)*step(8.,vWP.z))'};float wy=uWet*.045;
        float pud=smoothstep(.412+aw,.372-aw,hgt+(trod-.5)*.04-wy)*(1.-grass);float wetz=max(smoothstep(.52,.4,hgt),uWet*.8);
        vec3 dry=mix(vec3(.105,.08,.056),vec3(.185,.148,.106),fin*.7+mid*.45),wet=vec3(.052,.037,.025);
        vec3 col=mix(dry,wet,clamp(wetz*.95+(trod-.55)*.5,0.,1.))*(.72+.5*gr);${sc ? 'col*=so.c;' : ''}
        vec3 gc=mix(vec3(.06,.07,.03),vec3(.15,.145,.07),fin)*(.6+.8*gr);${sc && !yard ? `vec3 tg=texture2D(t_trava_c,vWP.xz*.42).rgb*.55+texture2D(t_trava_c,vWP.zx*.17+.4).rgb*.45;gc=mix(gc*tg/${mean('trava')},tg*vec3(.42,.5,.36),.5)*1.15;` : ''}float dal=smoothstep(38.,80.,R);gc=mix(gc,gc*mix(vec3(.62,.8,.42),vec3(.95,.86,.5),smoothstep(.4,.62,n3(vec3(q.x*.035,2.,q.z*.035)))),dal);col=mix(col,gc,grass);pud*=1.-dal;col=mix(col,vec3(.028,.021,.015),pud);
        float hc=0.;
        ${yard ? `vec3 cb=cob(vWP.xz*4.3+(vec2(mid,fin)-.5)*.5);float gap=smoothstep(max(0.,.05-fw*3.),.24+fw*3.,cb.x),dirt=smoothstep(.5,.72,big*.6+mid*.5+(trod-.5)*.15${sc ? '+(so.h-.5)*.12' : ''});${sc ? 'vec2 cu=vWP.xz*1.15;vec3 ck=textureGrad(t_kamen_n,cu+vec2(cb.y*7.3,fract(cb.y*13.)*5.),dFdx(cu),dFdy(cu)).rgb;fin=.5+(ck.b-.5)*.9;gr=.5;' : ''}
        vec3 sc=mix(vec3(.2,.185,.165),vec3(.36,.335,.3),cb.y)*(.62+.6*fin)*(.8+.4*gr);sc*=mix(vec3(1.05,1.,.92),vec3(.94,.99,1.04),fract(cb.y*7.));sc=mix(vec3(.07,.055,.04)*(.6+.8*gr)${sc ? '*so.c*1.3' : ''},sc,gap);sc*=1.-uWet*.4;
        hc=gap*(1.-cb.z*.55)*(1.-dirt);pud*=mix(1.-gap*.75,1.,dirt);col=mix(sc,col*1.25,dirt);col=mix(col,vec3(.03,.027,.024),pud);wetz=mix(uWet*.75+smoothstep(.5,.42,hgt)*.3,wetz,dirt);` : ''}
        diffuseColor.rgb=col;roughnessFactor=mix(mix(.97,.5,wetz*(1.-grass)),${yard ? 'mix(.42,.05,dirt)' : '.05'},pud);`)
        .replace('#include <lights_fragment_end>', yard ? '#include <lights_fragment_end>\nfloat occ=mix(.1+.9*gap*gap,1.,dirt);reflectedLight.directSpecular*=occ;reflectedLight.indirectSpecular*=occ;' : '#include <lights_fragment_end>') // do spár mezi kameny odlesk nedosáhne, jinak v pohybu jiskří
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
float k=(1.-pud)*(1.-pud);float fade=smoothstep(26.,5.,length(vViewPosition));${sc ? `{vec3 g=vec3(so.g.x,0.,so.g.y)*${yard ? '1.1' : 'mix(1.25,.5,grass)'};${yard ? 'g=mix(vec3(ck.x-.5,0.,ck.y-.5)*2.2,g,max(dirt,1.-gap));' : ''}normal=tilt(normal,(viewMatrix*vec4(g,0.)).xyz,k);}` : ''}{vec3 gh=(gM.xyz*.1725+gF.xyz*${sc ? '.15' : '.374'}*fade+vec3(gT.x*(3.1+gB.x*1.26),0.,gT.z*3.1+gT.x*gB.z*1.26)*.03)*k*${yard ? '.45' : '1.'}+dH*pud*(1.-pud)*.3;gh.y=0.;normal=slope(normal,(viewMatrix*vec4(gh,0.)).xyz);}
${yard ? 'normal=bumpN(normal,-vViewPosition,hc*.035*fade);' : ''}if(uWet>.01&&pud>.02){vec2 rp=rip(vWP.xz*4.)*.38*uWet*pud*bl(fw*55.);normal=slope(normal,(viewMatrix*vec4(rp.x,0.,rp.y,0.)).xyz);}`);
    }; m.customProgramCacheKey = () => 'ground' + !!yard + Scan.on; return m;
  },
  inst(S) { const O = new T3.Object3D(); return (g, m, n, f, cast = true) => { const i = new T3.InstancedMesh(g, m, n); let k = 0; for (let j = 0; j < n; j++) { O.position.set(0, 0, 0); O.rotation.set(0, 0, 0); O.scale.set(1, 1, 1); if (f(O, j, i) === false) continue; O.updateMatrix(); i.setMatrixAt(k++, O.matrix); } i.count = k; i.castShadow = cast; i.receiveShadow = true; i.frustumCulled = false; S.add(i); return i; }; },
  build() {
    const S = this.field = new T3.Group(), low = this.low; this.scene.add(S); const wood = worn(new T3.MeshStandardMaterial({ map: TEX.wood, bumpMap: TEX.wood, bumpScale: 6, roughness: .93 }), { mud: .55, dent: .001, grime: .7, s: 'drevo', uv: 1 }), dark = worn(new T3.MeshStandardMaterial({ map: TEX.wood, color: '#8f8579', roughness: .95 }), { mud: .4, grime: .8, s: 'drevo', uv: 1 }), iron = worn(std('#5c5a58', 1, .6), { rust: .5, mud: 0, s: 'ocel', r: 3 });
    const pw = m => { const q = m.clone(); return worn(q, { mud: .5, grime: .7, dent: .001, s: 'drevo', uv: 1, pl: 8 }); }, planks = Scan.on ? pw(wood) : wood, planksD = Scan.on ? pw(dark) : dark;
    const inst = this.inst(S);
    if (Krajina.on) S.add(Krajina.terrain(this.ground())); else { const gr = new T3.Mesh(new T3.CircleGeometry(420, 96), this.ground()); gr.rotation.x = -Math.PI / 2; gr.receiveShadow = true; S.add(gr); }
    // sláma, kamínky a hroudy
    const ring = r0 => { const a = rand(0, 6.283), r = Math.sqrt(Math.random()) * r0; return [Math.sin(a) * r, Math.cos(a) * r]; };
    inst(new T3.BoxGeometry(.2, .006, .008), worn(std('#8f7a4c', 0, .95), { mud: 0, grime: .8 }), low ? 300 : 1500, o => { const [x, z] = ring(11), c = Math.random() < .5; o.position.set(c ? x : x * .25 + pick([-7, 6, 3]), .008, c ? z : z * .25 + pick([-6, 5, -8])); if (Math.hypot(o.position.x, o.position.z) > 10.6) return false; o.rotation.set(0, rand(0, 6.3), rand(-.12, .12)); o.scale.x = rand(.4, 1.3); }, false);
    inst(new T3.DodecahedronGeometry(.045, 0), worn(std('#5d554b', 0, .95), { mud: .05 }), low ? 120 : 520, o => { const [x, z] = ring(12); o.position.set(x, .005, z); o.rotation.set(rand(0, 6), rand(0, 6), 0); const k = rand(.3, 1.5); o.scale.set(k, k * .6, k * rand(.7, 1.3)); });
    // palisáda z kůlů
    const N = 158, gate = a => Math.abs(Math.atan2(Math.sin(a), Math.cos(a))) < .16;
    const post = loftUV(loft([[0, .19, .19], [.7, .18, .18], [1.35, .17, .165], [1.52, .1, .1], [1.62, .012, .012]], { seg: 9, sub: 1, f: (a, v) => 1 + Math.sin(a * 3 + 1) * .05 + Math.sin(a * 5) * .03 }), 1.1);
    inst(post, wood, N, (o, i) => { const a = i / N * 6.2832; if (gate(a)) return false; const r = 10.9 + rand(-.05, .05); o.position.set(Math.sin(a) * r, -.08, Math.cos(a) * r); o.rotation.set(rand(-.045, .045), rand(0, 6), rand(-.045, .045)); o.scale.set(rand(.88, 1.1), rand(.86, 1.1), rand(.88, 1.1)); });
    for (const [y, t] of [[1.02, .055], [.42, .05]]) { const rail = new T3.Mesh(new T3.TorusGeometry(10.7, t, 6, 110, 6.2832 - .34), dark); rail.rotation.set(Math.PI / 2, 0, Math.PI / 2 + .17); rail.position.y = y; rail.castShadow = true; S.add(rail); }
    // tribuny
    const M = 44, wS = r => 2 * Math.PI * r / M * 1.02;
    for (let t = 0; t < 4; t++) { const r = 12.7 + t * 1.15, h = 1 + t * .62; inst(plankUV(new T3.BoxGeometry(wS(r), h, 1.15)), t % 2 ? planksD : planks, M, (o, i) => { const a = (i + .5) / M * 6.2832; if (gate(a) || Math.abs(Math.sin(a / 2)) < .1) return false; o.position.set(Math.sin(a) * r, h / 2, Math.cos(a) * r); o.rotation.y = a; }, false); }
    // diváci (crowd.js) a panstvo v lóži
    Crowd.build(S, low, [[-1.2, 2, -14.75, Math.PI + .12, 1, 'selka', '#2f4d7c', undefined, 1], [0, 2.06, -14.75, Math.PI, 1.04, 'mestan', '#8c1f26', '#9a7430', 3, 2], [1.2, 2, -14.75, Math.PI - .12, 1, 'divka', '#3f6b45', '#8a6a34', 1, 0], [-2.1, 2, -14.9, Math.PI + .2, 1, 'sedlak', '#6b5a45'], [2.1, 2, -14.9, Math.PI - .2, 1, 'tovarys', '#6d3a24', '#33302c']]);
    // panská lóže
    const box = new T3.Group(); box.position.set(0, 0, -15.6); S.add(box); const cloth = (c, o) => worn(new T3.MeshStandardMaterial({ color: c, roughness: .95, side: T3.DoubleSide, bumpMap: TEX.weave, bumpScale: .6 }), { mud: 0, grime: .75, s: 'latka', r: 1.6, ...o });
    const B = (w, h, d, x, y, z, m) => { const b = new T3.Mesh(plankUV(new T3.BoxGeometry(w, h, d)), m); b.position.set(x, y, z); b.castShadow = b.receiveShadow = true; box.add(b); return b; };
    const red = cloth('#7d161c', { grime: .4 }), stripe = worn(new T3.MeshStandardMaterial({ roughness: .95, side: T3.DoubleSide, map: canvasTex(256, 32, (g, w, h) => { for (let i = 0; i < 8; i++) { g.fillStyle = i % 2 ? '#e6dcc4' : '#a3262b'; g.fillRect(i * 32, 0, 32, h); } }) }), { mud: 0, grime: .4, s: 'latka', r: 1.6 });
    B(6, 2.1, 4, 0, 1.05, 0, planksD); for (const x of [-2.8, 2.8]) for (const z of [-1.8, 1.8]) B(.16, 3.2, .16, x, 3.6, z, wood); B(6, .9, .1, 0, 2.5, 1.95, wood); B(5.4, .75, .03, 0, 2.5, 2.02, red);
    const roof = new T3.Mesh(new T3.CylinderGeometry(.01, 1, 1, 4, 6, true).rotateY(Math.PI / 4), stripe); { const p = roof.geometry.attributes.position; for (let i = 0; i < p.count; i++) p.setY(i, p.getY(i) - Math.sin((p.getY(i) + .5) * 3.14) * .13); roof.geometry.computeVertexNormals(); } roof.scale.set(4.7, 1.5, 3.4); roof.position.set(0, 5.9, 0); roof.castShadow = true; box.add(roof);
    B(6.7, .4, .04, 0, 5.05, 2.4, stripe); for (const x of [-1.2, 0, 1.2]) { B(.8, 1.7, .3, x, 2.95, .4, dark); }
    // praporce
    const NF = 14; inst(new T3.CylinderGeometry(.035, .055, 6.4, 7), dark, NF, (o, i) => { const a = (i + .5) / NF * 6.2832; o.position.set(Math.sin(a) * 11.7, 3.2, Math.cos(a) * 11.7); o.rotation.set(rand(-.03, .03), 0, rand(-.03, .03)); });
    const FA = [...FOES.filter(f => !f.dark && f.arms.a !== '#17181c').map(f => f.arms), HERO_ARMS, { a: '#24589c', b: '#e0ac2c', div: 'pale', charge: 'none', c: '#fff' }, { a: '#ece2ca', b: '#b3222c', div: 'quarter', charge: 'none', c: '#fff' }], FT = FA.map(flagTex);
    const fg = new T3.PlaneGeometry(2.1, 1.4, 18, 6).translate(1.05, 0, 0), fm = FT.map(map => waveMat(new T3.MeshStandardMaterial({ map, side: T3.DoubleSide, roughness: .9 }), .2)); for (let i = 0; i < NF; i++) { const a = (i + .5) / NF * 6.2832, m = new T3.Mesh(fg, fm[i * 2 % fm.length]); m.position.set(Math.sin(a) * 11.7, 5.6, Math.cos(a) * 11.7); m.rotation.y = -.35; m.castShadow = true; S.add(m); }
    // šňůry s praporky mezi žerděmi
    const NP = 13, at = (t, o) => { const k = Math.floor(t), q = t - k, a0 = (k + .5) / NF * 6.2832, a1 = (k + 1.5) / NF * 6.2832; return o.set(lerp(Math.sin(a0), Math.sin(a1), q) * 11.7, 4.75 - Math.sin(q * 3.1416) * .5, lerp(Math.cos(a0), Math.cos(a1), q) * 11.7); }, tri = new T3.BufferGeometry(); tri.setAttribute('position', new T3.Float32BufferAttribute([-.13, 0, 0, 0, -.36, .03, .13, 0, 0], 3)); tri.setAttribute('uv', new T3.Float32BufferAttribute([0, 1, .5, 0, 1, 1], 2)); tri.computeVertexNormals();
    const pn = inst(tri, new T3.MeshStandardMaterial({ side: T3.DoubleSide, roughness: .9 }), NF * NP, (o, i) => { at((i + .5) / NP, o.position); o.rotation.set(rand(-.25, .25), Math.atan2(o.position.x, o.position.z), rand(-.08, .08)); }, false); for (let i = 0; i < NF * NP; i++) pn.setColorAt(i, new T3.Color(FEST[i % FEST.length]));
    const rope = []; for (let i = 0; i < NF * 8; i++) rope.push(at(i / 8, new V3())); S.add(new T3.Mesh(new T3.TubeGeometry(new T3.CatmullRomCurve3(rope, true), NF * 16, .009, 4, true), dark));
    // korouhve na palisádě
    const hg = new T3.PlaneGeometry(.78, 1.12, 10, 6); { const p = hg.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), v = .5 - y / 1.12; p.setZ(i, Math.sin(x * 13) * .025 * v); if (v > .99) p.setY(i, y + (1 - Math.abs(x) / .39) * .2); } hg.computeVertexNormals(); }
    for (let i = 1; i < 12; i++) { const a = i / 12 * 6.2832, m = new T3.Mesh(hg, worn(new T3.MeshStandardMaterial({ map: FT[(i * 3 + 1) % FT.length], side: T3.DoubleSide, roughness: .9 }), { mud: .3, grime: .3, s: 'latka', r: 2.4 })); m.position.set(Math.sin(a) * 10.55, .98, Math.cos(a) * 10.55); m.rotation.y = a + Math.PI; m.castShadow = true; S.add(m); }
    // štíty na palisádě
    const sh = shieldGeo(.56, .72); for (let i = 0; i < 12; i++) { const a = (i + .5) / 12 * 6.2832 + rand(-.05, .05), m = new T3.Mesh(sh, worn(new T3.MeshStandardMaterial({ map: armsTex(pick(FOES).arms), roughness: .75, side: T3.DoubleSide }), { mud: .5, grime: .8, s: 'drevo', r: 1.6 })); m.position.set(Math.sin(a) * 10.6, .88, Math.cos(a) * 10.6); m.rotation.set(0, a, rand(-.1, .1)); m.castShadow = true; S.add(m); }
    // stany
    for (const [x, z, c, s] of [[-24, -14, '#cfc3a8', 1.2], [-29, -4, '#97302e', 1.5], [25, -11, '#3f6590', 1.4], [30, 2, '#cbbf9f', 1.2], [-26, 10, '#56754a', 1.1], [22, 16, '#c29a45', 1.2]]) { const t = new T3.Mesh(loft([[0, 2.7, 2.7], [2.5, 2.3, 2.3], [2.6, 2.5, 2.5], [2.75, 2.35, 2.35], [4, 1.1, 1.1], [5.5, .05, .05]], { seg: 40, sub: 3, f: (a, v) => 1 + Math.sin(a * 12) * .025 }), cloth(c, { mud: 1.2 })); t.scale.setScalar(s * 1.2); t.position.set(x, 0, z); S.add(t); }
    if (Krajina.on) Krajina.build(S, low); else {
    // záloha bez obrázků (hra otevřená z disku): jednoduchý hrad a kužely stromů
    const st = new T3.MeshStandardMaterial({ map: TEX.stone, color: '#8f877b', roughness: 1 }), rf = new T3.MeshStandardMaterial({ color: '#4a342c', roughness: 1 }), C = new T3.Group(); C.position.set(26, 7, -118); C.rotation.y = -.2; S.add(C);
    const tw = (x, z, r, h, cone) => { const a = new T3.Mesh(new T3.CylinderGeometry(r, r * 1.08, h, 14), st); a.position.set(x, h / 2, z); C.add(a); const b = new T3.Mesh(new T3.CylinderGeometry(r * 1.18, r * 1.1, 2.4, 14), st); b.position.set(x, h, z); C.add(b); if (cone) { const c = new T3.Mesh(new T3.ConeGeometry(r * 1.35, r * 2.4, 14), rf); c.position.set(x, h + 1.2 + r * 1.2, z); C.add(c); } };
    const wl = (x, z, w, h, d) => { const a = new T3.Mesh(new T3.BoxGeometry(w, h, d), st); a.position.set(x, h / 2, z); C.add(a); for (let i = 0; i < w / 2.4; i++) { const m = new T3.Mesh(new T3.BoxGeometry(1.3, 1.3, d), st); m.position.set(x - w / 2 + 1 + i * 2.4, h + .6, z); C.add(m); } };
    wl(-14, 4, 26, 11, 3); wl(13, 4, 26, 11, 3); wl(0, -10, 24, 19, 14); tw(-27, 4, 4.4, 18, 0); tw(26, 4, 4.4, 17, 1); tw(-4, 5, 3.4, 16, 0); tw(5, 5, 3.4, 16, 0); tw(10, -12, 5.4, 34, 1); tw(-12, -12, 3.8, 26, 1);
    // kopce a les v mlze
    const hill = (x, z, r, h, c) => { const m = new T3.Mesh(new T3.SphereGeometry(1, 28, 12, 0, 6.3, 0, 1.6), new T3.MeshStandardMaterial({ color: c, roughness: 1 })); m.scale.set(r, h, r * .7); m.position.set(x, -1, z); S.add(m); };
    hill(26, -118, 72, 9, '#3f4530'); hill(-90, -150, 100, 30, '#3a4230'); hill(130, -170, 110, 38, '#374033'); hill(-160, 20, 90, 28, '#3d4531'); hill(150, 40, 90, 26, '#3d4531'); hill(0, 190, 130, 26, '#3a4230'); hill(-20, -260, 200, 46, '#36403a');
    const spr = merge([0, 1, 2, 3, 4, 5].map(i => loft([[1.1 + i * 1.05, 1.75 - i * .27, 1.75 - i * .27], [1.75 + i * 1.05, .85 - i * .12, .85 - i * .12], [2.6 + i * 1.05, .06, .06]], { seg: 13, sub: 1, f: (a, v) => 1 + (Math.sin(a * 6 + i * 2) * .22 + Math.sin(a * 11 + i) * .12) * (1 - v) }).rotateY(i)).concat(new T3.CylinderGeometry(.12, .2, 1.6, 6).translate(0, .8, 0)));
    const tr = []; for (let i = 0; i < (low ? 120 : 420); i++) { const a = rand(0, 6.283), r = 34 + Math.random() ** .8 * 70; if (Math.abs(Math.atan2(Math.sin(a - 2.93), Math.cos(a - 2.93))) < .4 && r > 44) continue; tr.push([Math.sin(a) * r, Math.cos(a) * r, rand(.9, 2)]); }
    inst(spr, new T3.MeshStandardMaterial({ color: '#28301f', roughness: 1, side: T3.DoubleSide }), tr.length, (o, i) => { o.position.set(tr[i][0], 0, tr[i][1]); o.scale.set(tr[i][2], tr[i][2] * rand(.9, 1.35), tr[i][2]); o.rotation.y = i; }, false); }
    // sudy a balíky slámy u palisády
    const hay = worn(new T3.MeshStandardMaterial({ map: canvasTex(256, 256, (g, w) => { g.fillStyle = '#7d6a3f'; g.fillRect(0, 0, w, w); for (let i = 0; i < 5200; i++) { g.strokeStyle = pick(['rgba(190,165,105,.5)', 'rgba(60,46,24,.5)', 'rgba(140,118,70,.6)']); const x = rand(0, w), y = rand(0, w), a = rand(-.5, .5); g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * 20, y + Math.sin(a) * 20); g.stroke(); } }), roughness: 1 }), { mud: .3, grime: .6, s: 'hlina', r: 1.4, k: 1.6 }); hay.bumpMap = hay.map; hay.bumpScale = 8;
    inst(new T3.BoxGeometry(1, .5, .56, 6, 4, 4), hay, 6, (o, i) => { const g = i / 3 | 0, k = i % 3, a = 1.3 + g * 3.1; o.position.set(Math.sin(a) * 10.05 + (k === 2 ? 0 : (k - .5) * 1.06 * Math.cos(a)), k === 2 ? .75 : .25, Math.cos(a) * 10.05 - (k === 2 ? 0 : (k - .5) * 1.06 * Math.sin(a))); o.rotation.y = a + rand(-.12, .12); });
    const brl = loftUV(loft([[0, .25, .25], [.22, .3, .3], [.44, .315, .315], [.66, .3, .3], [.88, .25, .25], [.87, .02, .02]], { seg: 18, sub: 2 }), 1.2), BP = [2, 2.07, 4.6, 5.3]; inst(brl, planks, BP.length, (o, i) => { const a = BP[i]; o.position.set(Math.sin(a) * 10.15, 0, Math.cos(a) * 10.15); o.rotation.y = i; }); for (const y of [.2, .68]) inst(new T3.TorusGeometry(.302, .013, 5, 24).rotateX(1.5708), iron, BP.length, (o, i) => { const a = BP[i]; o.position.set(Math.sin(a) * 10.15, y, Math.cos(a) * 10.15); });
  },
  // ---- částice: jiskry a krev jako čáry ve směru letu, prach a pára jako obláčky ----
  fx() {
    const n = this.pn = 700, g = new T3.InstancedBufferGeometry(); g.setAttribute('position', new T3.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.instanceCount = n;
    this.pp = new Float32Array(n * 3); this.pc = new Float32Array(n * 4); this.ps = new Float32Array(n * 2); this.pv = new Float32Array(n * 3); this.pl = new Float32Array(n * 4); this.pi = 0; const at = (k, a, s) => { const b = new T3.InstancedBufferAttribute(a, s); b.setUsage(T3.DynamicDrawUsage); g.setAttribute(k, b); }; at('ip', this.pp, 3); at('col', this.pc, 4); at('sz', this.ps, 2); at('vel', this.pv, 3);
    this.pts = new T3.Mesh(g, new T3.ShaderMaterial({ transparent: true, depthWrite: false, side: T3.DoubleSide,
      vertexShader: 'attribute vec3 ip,vel;attribute vec4 col;attribute vec2 sz;varying vec4 c;varying vec2 q;void main(){c=col;q=position.xy;vec4 p=viewMatrix*vec4(ip,1.);vec2 d=(viewMatrix*vec4(vel,0.)).xy;float l=length(d);vec2 a=l>.01?d/l:vec2(1.,0.),b=vec2(-a.y,a.x);p.xy+=a*position.x*(sz.x+l*sz.y)+b*position.y*sz.x;gl_Position=projectionMatrix*p;}',
      fragmentShader: 'varying vec4 c;varying vec2 q;void main(){float r=length(q);if(r>1.||c.a<.004)discard;gl_FragColor=vec4(c.rgb,c.a*smoothstep(1.,.2,r));\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}' })); this.pts.frustumCulled = false; this.scene.add(this.pts);
    // krvavé skvrny v blátě
    const dt = canvasTex(128, 128, (g, w) => { g.clearRect(0, 0, w, w); for (let i = 0; i < 70; i++) { const a = rand(0, 7), r = Math.random() ** 1.6 * 58, s = rand(1, 11) * (1 - r / 70); g.fillStyle = `rgba(255,255,255,${rand(.4, 1)})`; g.beginPath(); g.ellipse(64 + Math.cos(a) * r, 64 + Math.sin(a) * r, s * 1.6, s, a, 0, 7); g.fill(); } });
    this.dec = [...Array(26)].map(() => { const m = new T3.Mesh(new T3.PlaneGeometry(1, 1), new T3.MeshStandardMaterial({ color: '#1f0605', alphaMap: dt, transparent: true, depthWrite: false, roughness: .3, polygonOffset: true, polygonOffsetFactor: -2 })); m.material.alphaMap = dt; m.rotation.x = -Math.PI / 2; m.visible = false; m.receiveShadow = true; this.scene.add(m); return m; }); this.di = 0;
  },
  // první vykreslení všeho najednou: povrchy a tvary se nahrají do grafiky dřív, než se na ně hráč otočí
  warm(on) {
    if (on) { this.wl = []; const d = this.dec.find(m => !m.visible); if (d) { d.visible = true; this.wd = d; } this.scene.traverseVisible(o => { if (o.frustumCulled && (o.isMesh || o.isPoints || o.isLine)) { o.frustumCulled = false; this.wl.push(o); } }); }
    else { this.wl.forEach(o => { o.frustumCulled = true; }); this.wl = null; if (this.wd) this.wd.visible = false; this.wd = null; }
  },
  splat(p, k) { const m = this.dec[this.di = (this.di + 1) % this.dec.length]; m.visible = true; m.position.set(p.x + rand(-.35, .35), .006 + this.di * .0004, p.z + rand(-.35, .35)); m.rotation.z = rand(0, 6); m.scale.setScalar(rand(.25, .5) * k); },
  emit(p, dir, n, kind) { // [rychlost od, do, velikost, protažení, život, barva, tíha, krytí, růst]
    const K = { spark: [2, 8, .004, .011, .42, [9, 4.6, 1.5], 8, 1, 0], green: [2, 8.5, .0045, .018, .5, [7, 6.2, 3.6], 7, 1, 0], blood: [.8, 3.4, .009, .016, .7, [.13, .006, .006], 9.5, .95, 0], dust: [.15, .7, .22, 0, 1.5, [.3, .25, .19], -.1, .16, .35], mud: [1, 2.8, .014, .006, .7, [.05, .035, .022], 9.5, 1, 0], breath: [.25, .5, .05, 0, 1.3, [.75, .78, .8], -.12, .1, .3], ember: [.5, 1.3, .004, .012, 2.2, [9, 3.4, .8], -.5, 1, 0], splash: [.6, 2, .006, .012, .5, [.42, .48, .54], 9.5, .5, 0], chip: [.8, 3, .007, .004, .6, [.16, .1, .055], 9.5, 1, 0] }[kind];
    for (let i = 0; i < n; i++) { const j = this.pi = (this.pi + 1) % this.pn, s = rand(K[0], K[1]), w = kind === 'breath' ? .15 : .75; this.pp.set([p.x + rand(-.03, .03), p.y + rand(-.03, .03), p.z + rand(-.03, .03)], j * 3); this.pv.set([dir.x * s + rand(-1, 1) * s * w, dir.y * s + rand(-.3, 1) * s * w, dir.z * s + rand(-1, 1) * s * w], j * 3); this.pl.set([K[4] * rand(.45, 1), K[4], K[6], K[8]], j * 4); this.ps.set([K[2] * rand(.5, 1.5), K[3]], j * 2); this.pc.set([...K[5].map(c => K[5][0] < 1 ? c * this.lit : c), K[7]], j * 4); }
  },
  update(dt) {
    Weather.update(dt); uTime.value += dt; uCheer.value += (.05 - uCheer.value) * Math.min(1, dt * .8);
    for (let i = 0; i < this.pn; i++) { const l = this.pl[i * 4]; if (l <= 0) { this.pc[i * 4 + 3] = 0; continue; } const a = this.pl[i * 4] = l - dt, g = this.pl[i * 4 + 2], gr = this.pl[i * 4 + 3], dr = g < 1 ? Math.exp(-1.6 * dt) : Math.exp(-.7 * dt); this.pv[i * 3 + 1] -= g * dt; for (let k = 0; k < 3; k++) { this.pv[i * 3 + k] *= dr; this.pp[i * 3 + k] += this.pv[i * 3 + k] * dt; } this.ps[i * 2] += gr * dt; if (this.pp[i * 3 + 1] < .01) { this.pp[i * 3 + 1] = .01; this.pv[i * 3] *= .4; this.pv[i * 3 + 2] *= .4; this.pv[i * 3 + 1] *= -.25; } const q = Math.max(0, a / this.pl[i * 4 + 1]); this.pc[i * 4 + 3] = g < 1 ? q * .2 * Math.min(1, (1 - q) * 6 + .1) : Math.min(1, q * 3); }
    const A = this.pts.geometry.attributes; A.ip.needsUpdate = A.col.needsUpdate = A.sz.needsUpdate = A.vel.needsUpdate = true;
  }
};

function shieldGeo(w, h) { // prohnutý gotický štít, líc míří do -Z
  const R = 14, C = 10, p = [], u = [], ix = []; for (let r = 0; r <= R; r++) { const v = r / R, hw = w / 2 * (v < .38 ? 1 : Math.sqrt(Math.max(0, 1 - Math.pow((v - .38) / .62, 1.9)))); for (let c = 0; c <= C; c++) { const s = c / C * 2 - 1, x = s * hw; p.push(x, h * (.45 - v), x * x * .9 - .06); u.push(.5 - x / w, 1 - v); } }
  for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) { const a = r * (C + 1) + c, b = a + C + 1; ix.push(a, a + 1, b, b, a + 1, b + 1); }
  const g = new T3.BufferGeometry(); g.setAttribute('position', new T3.Float32BufferAttribute(p, 3)); g.setAttribute('uv', new T3.Float32BufferAttribute(u, 2)); g.setIndex(ix); g.computeVertexNormals(); return g;
}
