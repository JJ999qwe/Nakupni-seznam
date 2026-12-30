'use strict';
// Diváci: devět postav z lide.js ve dvou úrovních podrobnosti. Každý člověk je řádek v datové textuře (místo, barvy, postoj, jásot)
// a pohyb kloubů se počítá na grafické kartě. Kreslí se jen ti, kdo jsou v záběru.
const Crowd = (() => {
  const T = THREE, NT = 14, FAR = 8.5;
  const CLOTH = ['#7d2b2a', '#93603a', '#4d6b3c', '#34557a', '#a5803a', '#6b5a45', '#8a7a5e', '#5c4038', '#54707a', '#57504a', '#b5a684', '#465036', '#9a4a2c'], CAPS = ['#6e2a28', '#3b4a62', '#54623e', '#4a3a2e', '#8c7a55', '#2f2b2a', '#7d5a2c'], HOSE = ['#4d4a3c', '#3a3630', '#5e4a38', '#6b6352', '#6a2f2a', '#38475a'], HAIR = ['#2a1b12', '#4a2f1c', '#6e4a2a', '#8f6a3c', '#1c1511', '#7a3f20'], GREY = ['#8d877c', '#77716a', '#a39c90'];
  const KINDS = { sedlak: .17, tovarys: .13, mestan: .08, nadenik: .15, starec: .09, mladik: .1, selka: .13, divka: .09, babka: .06 }, NAMES = Object.keys(KINDS), OLD = ['starec', 'babka'];
  const col = (c, k = .82) => { const q = new T.Color(c), h = {}; q.getHSL(h, T.SRGBColorSpace); return q.setHSL(h.h + rand(-.012, .012), clamp(h.s * .8 + rand(-.05, .04), 0, 1), h.l * k + rand(-.03, .025), T.SRGBColorSpace); };
  // úhly [předpažení, upažení, loket, stočení předloktí dovnitř] proti postavě s pažemi šikmo dolů; upažení null = ruka volně podél těla
  const HANG = [.03, null, .08, .1], IDLE = [
    { n: .3, l: HANG, r: HANG }, { n: .26, l: [.1, -.5, .72, .95], r: [.14, -.5, .8, .9] }, { n: .14, l: [.3, -.46, 1.12, 1.15], r: [.24, -.46, 1.26, 1.12] }, { n: .12, l: HANG, r: [-.38, .06, 1.15, 1.2] }, { n: .04, l: [-.38, .06, 1.15, 1.2], r: [-.38, .06, 1.15, 1.2] }, { n: .08, l: [.12, -.48, .95, 1.1], r: [.62, -.48, 1.85, .55] }, { n: .06, l: HANG, r: [1.32, -.3, .1, 0] }];
  // o = kmitání stejných úhlů při jásotu, f = rychlost
  const CHEER = [
    { n: .34, l: [.66, -.4, 1.2, .62], r: [.66, -.4, 1.2, .62], ol: [.03, 0, .05, .2], or: [.03, 0, .05, .2], f: 11 }, { n: .24, l: [2.45, .1, .4, 0], r: [2.55, .1, .35, 0], ol: [.14, .05, .25, 0], or: [.14, .05, .25, 0], f: 7 }, { n: .2, l: null, r: [2.15, .1, 1.0, 0], ol: null, or: [.25, 0, .55, 0], f: 8 }, { n: .12, l: null, r: [2.6, .1, .3, 0], ol: null, or: [.05, .32, .12, 0], f: 9 }, { n: .1, l: [1.05, -.2, 1.85, .62], r: [1.05, -.2, 1.85, .62], ol: [.02, 0, .03, 0], or: [.02, 0, .03, 0], f: 5 }];
  const roll = L => { let q = Math.random() * L.reduce((s, x) => s + x.n, 0); for (const x of L) if ((q -= x.n) < 0) return x; return L[0]; };
  const uF = { value: new T.Vector2() }, sets = []; let geo, tex;

  function decode() { // síť je v base64: polohy, normály, textura, barevná zóna a váhy kloubů
    const s = atob(LIDE.b), b = new Uint8Array(s.length); for (let i = 0; i < b.length; i++) b[i] = s.charCodeAt(i); LIDE.b = ''; geo = {}; let o = 0;
    const read = ([v, t]) => { const g = new T.BufferGeometry(), at = (A, n, l, norm) => { const a = new A(b.buffer.slice(o, o + v * n * A.BYTES_PER_ELEMENT)); o += v * n * A.BYTES_PER_ELEMENT; return new T.BufferAttribute(a, l, norm); };
      g.setAttribute('position', new T.BufferAttribute(Float32Array.from(at(Int16Array, 3, 3).array, x => x / LIDE.q), 3)); g.setAttribute('uv', at(Uint16Array, 2, 2, true)); { const n = new T.InterleavedBuffer(at(Int8Array, 4, 4).array, 4); g.setAttribute('normal', new T.InterleavedBufferAttribute(n, 3, 0, true)); g.setAttribute('zn', new T.InterleavedBufferAttribute(n, 1, 3, true)); } g.setAttribute('sk', at(Int8Array, 4, 4, true)); g.setIndex(new T.BufferAttribute(new Uint16Array(b.buffer.slice(o, o + t * 6)), 1)); o += t * 6; return g; };
    for (const k of LIDE.kinds) geo[k.n] = { near: read(k.b), far: read(k.d), k };
  }
  const image = (u, c) => new Promise(ok => { // když prohlížeč obrázek odmítne, stačí jednobarevná náhrada a hra běží dál
     const i = new Image(); i.onload = () => { const t = new T.Texture(i); t.anisotropy = 8; t.needsUpdate = true; ok(t); }; i.onerror = () => { const t = new T.DataTexture(new Uint8Array([...c, 255]), 1, 1); t.needsUpdate = true; ok(t); }; i.src = u; });
  function material(k, data) {
    const m = new T.MeshStandardMaterial({ map: tex[0], normalMap: tex[1], roughness: .95, side: T.DoubleSide, envMapIntensity: .85 }), v = a => `vec3(${a.map(x => x.toFixed(4)).join()})`;
    m.onBeforeCompile = s => { Object.assign(s.uniforms, { uT: uTime, uC: uCheer, uF, uD: { value: data } });
      s.vertexShader = `uniform float uT,uC;uniform vec2 uF;uniform highp sampler2D uD;attribute float who,zn;attribute vec4 sk;varying vec3 cA,cB,cL,vq;varying float vZ;
mat3 rx(float a){float c=cos(a),s=sin(a);return mat3(1.,0.,0.,0.,c,s,0.,-s,c);}mat3 ry(float a){float c=cos(a),s=sin(a);return mat3(c,0.,-s,0.,1.,0.,s,0.,c);}mat3 rz(float a){float c=cos(a),s=sin(a);return mat3(c,s,0.,-s,c,0.,0.,0.,1.);}
#define D(i) texelFetch(uD,ivec2(i,int(who)),0)
void turn(inout vec3 p,inout vec3 n,vec3 c,mat3 m){p=c+m*(p-c);n=m*n;}
` + s.vertexShader.replace('#include <beginnormal_vertex>', `vec3 P=position,N=normal;float Z=floor(zn*127.+.5);vec4 d0=D(0),d1=D(1),d2=D(2),d3=D(3),d13=D(13);float ph=d1.z,q1=sin(uT*.31+ph*17.),q2=sin(uT*.17+ph*29.);
float e=smoothstep(d13.x,d13.x+.45,uC),aw=abs(sk.y);
if(sk.w>0.)turn(P,N,${v(k.cel)},rx(-sk.w*(e*.34*(.55+.45*sin(uT*(5.+ph)+ph*40.))+.12*max(0.,q1*q2)*(.5+.5*sin(uT*9.+ph*7.)))));
if(sk.x>0.){vec2 f=uF-d0.xz;float yw=atan(-f.x,-f.y)-d0.w;yw=atan(sin(yw),cos(yw));float ls=smoothstep(.72,.9,q2);yw=clamp(mix(yw+q1*.12,sign(ph-1.)*.75,ls),-.8,.8);turn(P,N,${v(k.krk)}+vec3(0.,.03,.01),ry(yw*sk.x)*rx(sk.x*(-.05+.05*q1+e*(.1+.05*sin(uT*7.+ph*9.)))));}
if(aw>0.){float s=sign(sk.y);vec4 a=s<0.?D(6):D(7),b=s<0.?D(8):D(9),o=s<0.?D(10):D(11);float fr=D(5).w;vec4 g=mix(a+vec4(.03,.015,.05,.03)*sin(uT*(.5+ph*.2)+ph*vec4(9.,14.,21.,5.)),b+o*sin(uT*fr+ph*12.+vec4(0.,.7,.5,0.)),e);
vec3 S=${v(k.ram)}*vec3(s,1.,1.),E=${v(k.lok)}*vec3(s,1.,1.);turn(P,N,E,ry(s*g.w*sk.z)*rx(g.z*sk.z));turn(P,N,S,rz(s*g.y*aw)*rx(g.x*aw));P.y+=.035*aw*smoothstep(1.2,2.4,g.x);}
float h=P.y/${k.h.toFixed(3)};mat3 tw=ry((d1.w+q1*.08)*smoothstep(.5,.78,h));P=tw*P;N=tw*N;
P.x+=d2.w*(smoothstep(0.,.55,h)-.75*smoothstep(.55,.95,h))+(sin(uT*(.6+ph*.2)+ph*20.)*.018+sin(uT*4.+ph*8.)*.02*e)*smoothstep(0.,1.,h);
P.z+=(d13.z+cos(uT*.55+ph*13.)*.012-e*.04)*smoothstep(.1,1.,h);float jm=abs(sin(uT*(4.6+ph)+ph*9.))*e*d13.y;P.y+=jm;
P*=d1.x*vec3(d1.y,1.,d1.y);mat3 rt=ry(d0.w);vec3 objectNormal=rt*N;P=rt*P+d0.xyz;
vZ=Z;vq=position*3.+ph*31.;cB=d3.rgb;cL=vec3(.62,.57,.46)*(.8+.3*fract(ph*5.3));cA=Z<.5?d2.rgb:Z<1.5?d3.rgb:Z<2.5?cL:Z<3.5?vec3(.075,.042,.024)*(.7+fract(ph*3.1)):Z<4.5?vec3(.9,.86,.84)*d3.w:Z<5.5?D(5).rgb:Z<6.5?D(4).rgb:vec3(.9)*(.7+.4*fract(ph*7.7));`)
        .replace('#include <begin_vertex>', 'vec3 transformed=P;');
      s.fragmentShader = 'varying vec3 cA,cB,cL,vq;varying float vZ;' + NOISE + s.fragmentShader.replace('#include <map_fragment>', `vec3 tc=texture2D(map,vMapUv).rgb;float ao=texture2D(normalMap,vNormalMapUv).b;bool tr=(vZ>3.5&&vZ<4.5)||vZ>6.5;
if(tr)diffuseColor.rgb=${tex[0].isDataTexture ? 'vec3(.62,.38,.28)' : 'pow(tc,vec3(2.2))'}*cA;else if(vZ>4.5&&vZ<5.5)diffuseColor.rgb=cA*tc.r*tc.r*1.35;else diffuseColor.rgb=(vZ<.5?mix(mix(cA,cB,smoothstep(.35,.65,tc.g)),cL,smoothstep(.35,.65,tc.b)):cA)*tc.r*(.8+.4*n3(vq*2.7));
diffuseColor.rgb*=mix(tr?.62:.42,1.,ao);`).replace('#include <normal_fragment_maps>', 'vec3 mN=vec3(texture2D(normalMap,vNormalMapUv).rg*2.-1.,0.);mN.z=sqrt(max(.05,1.-dot(mN.xy,mN.xy)));normal=normalize(tbn*mN);')
        .replace('#include <roughnessmap_fragment>', 'float roughnessFactor=vZ>3.5&&vZ<4.5?.58:vZ>4.5&&vZ<5.5?.6:vZ>2.5&&vZ<3.5?.62:.95;'); };
    m.customProgramCacheKey = () => 'dav' + k.n; return m;
  }

  return {
    sets,
    async load() { tex = await Promise.all([image(LIDE.c, [205, 88, 88]), image(LIDE.r, [128, 128, 255])]); decode(); },
    build(S, low, vip, seats) { // vip: [x, y, z, natočení, měřítko, postava, barva, barva pokrývky, postoj, jásot]; seats: vlastní místa [x, y, z, natočení], jinak tribuny kolem louky
      const pts = [...vip], last = []; const kind = () => { for (let i = 0; ; i++) { let q = Math.random(), n = NAMES[0]; for (const k of NAMES) if ((q -= KINDS[k]) < 0) { n = k; break; } if (i > 3 || !last.includes(n)) { last.push(n); last.length > 2 && last.shift(); return n; } } };
      const size = n => rand(.95, 1.055) * (OLD.includes(n) ? .98 : 1);
      if (seats) for (const s of seats) { const n = kind(); pts.push([...s, size(n), n]); } else for (let t = 0; t < 4; t++) { const r = 12.75 + t * 1.15, n = Math.floor(6.2832 * r / (low ? .98 : .66)); for (let i = 0; i < n; i++) { const a = (i + rand(-.28, .28)) / n * 6.2832, d = r + rand(-.14, .14); if (Math.abs(Math.sin(a / 2)) < .13 || (t > 0 && Math.abs(Math.sin((a - Math.PI) / 2)) < .13) || Math.random() < .1) continue; const k = kind(); pts.push([Math.sin(a) * d, 1 + t * .62, Math.cos(a) * d, a + rand(-.3, .3), size(k), k]); } }
      const D = new Float32Array(NT * 4 * pts.length), P = pts.map(([x, y, z, ry, sc, n, ca, cb, po, jo], i) => { const vipQ = i < vip.length, il = IDLE[po] || roll(IDLE), ch = CHEER[jo] || roll(CHEER), old = OLD.includes(n), c3 = c => [c.r, c.g, c.b], z4 = [0, 0, 0, 0], A = ca ? new T.Color(ca) : col(pick(CLOTH)); let B = cb ? new T.Color(cb) : col(pick(n === 'tovarys' ? CLOTH : CAPS)); const jit = a => a.map(v => (v ?? geo[n].k.vis) + rand(-.05, .05) * (v === null ? .4 : 1)), l = jit(il.l), r = jit(il.r), sk = rand(.82, 1.08);
        D.set([x, y, z, ry, sc, rand(.95, 1.07), Math.random() * 2, rand(-.16, .16), ...c3(A), rand(-.035, .035), ...c3(B), sk, ...c3(col(pick(HOSE))), 0, ...c3(col(n === 'babka' || n === 'starec' ? pick(GREY) : pick(HAIR), 1)), ch.f * rand(.85, 1.15), ...l, ...r, ...(ch.l ? jit(ch.l) : l), ...jit(ch.r), ...(ch.ol || z4), ...ch.or, ...z4, rand(.08, .45), old || vipQ ? 0 : rand(-.06, .11) < 0 ? 0 : rand(.03, .1), rand(-.05, .02), 0], i * NT * 4); return { x, y: y + .95, z, n, near: false }; });
      const dt = new T.DataTexture(D, NT, pts.length, T.RGBAFormat, T.FloatType); dt.needsUpdate = true; const G = new T.Group(), L = [];
      for (const n of NAMES) { const ids = P.map((p, i) => p.n === n ? i : -1).filter(i => i >= 0); if (!ids.length) continue; const m = material(geo[n].k, dt); for (const lod of ['near', 'far']) { const g = new T.InstancedBufferGeometry(), w = new T.InstancedBufferAttribute(new Float32Array(ids.length), 1); w.setUsage(T.DynamicDrawUsage); g.index = geo[n][lod].index; for (const a in geo[n][lod].attributes) g.setAttribute(a, geo[n][lod].attributes[a]); g.setAttribute('who', w); g.instanceCount = 0; const o = new T.Mesh(g, m); o.receiveShadow = true; o.frustumCulled = false; G.add(o); L.push({ ids, g, w, near: lod === 'near' }); } }
      S.add(G); const set = { P, L, S, low }; sets.push(set); this.sort(set); return G;
    },
    sort(s, cam) { // rozdělí diváky na blízké a vzdálené a vynechá ty mimo záběr; bez kamery kreslí všechny zjednodušeně
      let F, c, z = 1; if (cam) { cam.updateMatrixWorld(); c = cam.position; z = Math.tan(cam.fov * .00873) / .62; F = (this.fr ||= new T.Frustum()).setFromProjectionMatrix((this.pm ||= new T.Matrix4()).multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse)); } const B = this.sp ||= new T.Sphere(new T.Vector3(), 1.25), lim = s.low ? 4 : FAR;
      for (const p of s.P) { B.center.set(p.x, p.y, p.z); p.on = !F || F.intersectsSphere(B); p.near = !!F && Math.hypot(p.x - c.x, p.y - c.y, p.z - c.z) * z < (p.near ? lim + .8 : lim); }
      for (const l of s.L) { let n = 0; for (const i of l.ids) { const p = s.P[i]; if (p.on && p.near === l.near) l.w.array[n++] = i; } l.g.instanceCount = n; l.w.needsUpdate = true; }
    },
    tick(cam, x, z) { uF.value.lerp(this.v2 ||= new T.Vector2(), 0); this.v2.set(x, z); uF.value.lerp(this.v2, .08); for (const s of sets) { let o = s.S, on = true; while (o) { on = on && o.visible; o = o.parent; } if (on) this.sort(s, cam); } },
    all() { for (const s of sets) this.sort(s); }
  };
})();
