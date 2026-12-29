'use strict';
// Diváci: šest typů lidí po vrstvách (oděv, kůže, pokrývka hlavy, vlasy), každá vrstva je jedno hromadné vykreslení.
const Crowd = (() => {
  const T = THREE, HY = 1.5, PIV = 1.27; // výška středu hlavy a ramen
  const CLOTH = ['#7d2b2a', '#93603a', '#4d6b3c', '#34557a', '#a5803a', '#6b5a45', '#8a7a5e', '#5c4038', '#54707a', '#70405a', '#b5a684', '#465036', '#9a4a2c'], CAPS = ['#6e2a28', '#3b4a62', '#54623e', '#4a3a2e', '#8c7a55', '#2f2b2a'], LINEN = ['#a89c84', '#94876c', '#b0a68f', '#83765c'], STRAW = ['#96793f', '#836636', '#6b5232', '#473727'], HAIR = ['#2a1b12', '#4a2f1c', '#6e4a2a', '#8f6a3c', '#1c1511', '#7a3f20'], GREY = ['#7d786f', '#69645c', '#918b82'], SKIN = ['#c09078', '#b08068', '#c69a82', '#9c6e54', '#ae7c64'];
  const muted = c => { const k = new T.Color(c), h = {}; k.getHSL(h, T.SRGBColorSpace); return k.setHSL(h.h, h.s * .72, h.l * .8, T.SRGBColorSpace); };
  const base = { jaw: 1, nose: 1, noseW: 1, brow: 1, cheek: 1, lip: 1, age: 0, beard: 'none', seed: 1 };
  // man: shape, tvář: vous 0 nic, 1 strniště, 2 plný
  const KINDS = [
    { n: .27, w: 0, face: { ...base, jaw: 1.05 }, beard: 2, hat: 'coif', hatC: LINEN, hair: HAIR },
    { n: .2, w: 0, face: { ...base, nose: 1.12, noseW: 1.2 }, beard: 1, hat: 'brim', hatC: STRAW, hair: HAIR },
    { n: .2, w: 1, face: { ...base, jaw: .84, nose: .85, brow: .5, lip: 1.25 }, beard: 0, hat: 'veil', hatC: LINEN, hair: HAIR },
    { n: .15, w: 0, face: { ...base, jaw: .97 }, beard: 1, hat: 'hood', hatC: CLOTH, hair: null },
    { n: .1, w: 1, face: { ...base, jaw: .86, nose: .8, brow: .45, lip: 1.2 }, beard: 0, hat: 'braid', hatC: HAIR, hair: null },
    { n: .08, w: 0, face: { ...base, jaw: 1.06, nose: 1.2, noseW: 1.2, brow: 1.2, age: 1 }, beard: 2, hat: 'cap', hatC: CAPS, hair: GREY }
  ];
  const put = (g, col = '#fff', arm = 0) => { const n = g.attributes.position.count, c = new T.Color(col), a = new Float32Array(n * 3), b = new Float32Array(n).fill(arm); for (let i = 0; i < n; i++) a.set([c.r, c.g, c.b], i * 3); g.setAttribute('color', new T.BufferAttribute(a, 3)); g.setAttribute('arm', new T.BufferAttribute(b, 1)); return g; };
  const join = l => { l = l.map(g => g.index ? g.toNonIndexed() : g); const g = new T.BufferGeometry(); for (const [k, n] of [['position', 3], ['normal', 3], ['uv', 2], ['color', 3], ['arm', 1]]) { const a = new Float32Array(l.reduce((s, x) => s + x.attributes[k].array.length, 0)); let o = 0; for (const x of l) { a.set(x.attributes[k].array, o); o += x.attributes[k].array.length; } g.setAttribute(k, new T.BufferAttribute(a, n)); } return g; };
  const at = g => g.translate(0, HY, 0);

  function faceTex(k) { // tvář v odstínech, barvu pleti dodá každý divák zvlášť
    const W = 160, H = 236, v = document.createElement('canvas'); v.width = W; v.height = H; const g = v.getContext('2d'), X = x => (x / .17 + .5) * W, Y = y => (.5 - y / .25) * H, u = W / .17;
    const blob = (x, y, r, s, c) => { g.save(); g.translate(X(x), Y(y)); g.scale(r * u, s * u); const q = g.createRadialGradient(0, 0, 0, 0, 0, 1); q.addColorStop(0, c); q.addColorStop(1, c.replace(/[\d.]+\)$/, '0)')); g.fillStyle = q; g.fillRect(-1, -1, 2, 2); g.restore(); };
    g.fillStyle = '#fff'; g.fillRect(0, 0, W, H); const hair = k === 5 ? '150,144,135' : k % 2 ? '70,42,24' : '38,24,16', K = KINDS[k];
    blob(0, -.03, .02, .016, 'rgba(205,95,75,.4)'); for (const s of [-1, 1]) { blob(s * .046, -.024, .024, .02, `rgba(205,85,70,${K.w ? .42 : .3})`); blob(s * .031, .006, .026, .017, 'rgba(105,55,42,.6)'); blob(s * .031, -.011, .017, .006, 'rgba(110,60,50,.35)'); blob(s * .0075, -.0365, .0045, .003, 'rgba(70,28,20,.6)'); blob(s * .013, -.026, .005, .012, 'rgba(130,70,55,.25)'); }
    if (K.beard) { const a = K.beard === 2 ? .88 : .3; g.fillStyle = `rgba(${hair},${a})`; g.filter = 'blur(3px)'; g.beginPath(); g.moveTo(X(-.09), Y(.0)); g.lineTo(X(-.062), Y(-.02)); g.quadraticCurveTo(X(-.045), Y(-.052), X(-.03), Y(-.042)); g.lineTo(X(.03), Y(-.042)); g.quadraticCurveTo(X(.045), Y(-.052), X(.062), Y(-.02)); g.lineTo(X(.09), Y(0)); g.lineTo(X(.09), Y(-.112)); g.lineTo(X(-.09), Y(-.112)); g.fill(); g.filter = 'none'; }
    blob(0, -.0565, .024, .0095, K.w ? 'rgba(170,45,45,.95)' : 'rgba(150,62,52,.85)'); g.strokeStyle = 'rgba(50,14,10,.9)'; g.lineWidth = 1.8; g.beginPath(); g.moveTo(X(-.021), Y(-.0555)); g.quadraticCurveTo(X(0), Y(-.0575), X(.021), Y(-.0555)); g.stroke();
    for (const s of [-1, 1]) { g.fillStyle = '#e9ded2'; g.beginPath(); g.ellipse(X(s * .031), Y(.004), .0145 * u, .0062 * u, 0, 0, 7); g.fill(); g.fillStyle = ['#3a2a1c', '#4a5a5e', '#4b3a22', '#33424a', '#4d5c3c', '#566066'][k]; g.beginPath(); g.arc(X(s * .031), Y(.0045), .0062 * u, 0, 7); g.fill(); g.fillStyle = '#080505'; g.beginPath(); g.arc(X(s * .031), Y(.0045), .003 * u, 0, 7); g.fill(); g.strokeStyle = 'rgba(30,14,10,.95)'; g.lineWidth = K.w ? 2.6 : 2; g.beginPath(); g.ellipse(X(s * .031), Y(.0035), .0155 * u, .0078 * u, 0, Math.PI * 1.03, Math.PI * 1.97); g.stroke(); g.strokeStyle = `rgba(${hair},.9)`; g.lineWidth = K.w ? 2.6 : 4.6; g.lineCap = 'round'; g.beginPath(); g.moveTo(X(s * .013), Y(.023)); g.quadraticCurveTo(X(s * .03), Y(.032), X(s * .049), Y(.0225)); g.stroke(); }
    const t = new T.CanvasTexture(v); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 8; return t;
  }

  function arms(w, skin, low) { // rukáv nebo dlaň, paže visí a je mírně ohnutá v lokti
    const out = []; for (const s of [-1, 1]) { const x = s * (w ? .17 : .198), bend = (g, k) => { const p = g.attributes.position; for (let i = 0; i < p.count; i++) { const y = p.getY(i), d = Math.max(0, PIV - .27 - y); p.setZ(i, p.getZ(i) - d * .62); p.setX(i, p.getX(i) - s * d * .16 + x); } g.computeVertexNormals(); return put(g, k, s); };
      if (!skin) out.push(bend(loft([[1.335, .012, .012], [1.315, .04, .044], [1.26, .058, .062], [1.16, .058, .063], [1.02, .049, .055], [.86, w ? .058 : .046, w ? .06 : .048], [.79, w ? .066 : .038, w ? .07 : .038]], { seg: low ? 6 : 8, sub: 1 }), '#fff'));
      else { const h = new T.SphereGeometry(1, 7, 5).scale(.02, .052, .04).translate(0, .745, 0), t = new T.SphereGeometry(1, 5, 4).scale(.011, .03, .012).translate(-s * .012, .765, -.04); out.push(bend(h, '#fff'), bend(t, '#fff')); } } return out;
  }
  function garment(k, low) {
    const w = KINDS[k].w, seg = low ? 12 : 18, f = (a, v) => 1 + Math.sin(a * 6 + k) * .05 * (1 - v) ** 1.5 + Math.sin(a * 11 + v * 5) * .012, l = [];
    l.push(put(loft(w ? [[0, .3, .27], [.45, .23, .2], [.86, .15, .125], [.95, .148, .12], [1.1, .172, .158, .12], [1.24, .18, .125, .11], [1.33, .13, .085, .09], [1.37, .07, .06, .065]] : [[0, .24, .2], [.5, .205, .165], [.86, .172, .14, .13], [1.1, .205, .15, .13], [1.24, .215, .13, .12], [1.33, .15, .09, .1], [1.385, .075, .065, .075]], { seg, sub: 1, f })));
    l.push(put(loft([[.85, .182 - w * .018, .15 - w * .012, .14], [.89, .182 - w * .02, .15 - w * .014, .14]], { seg, sub: 1 }), '#2b1c12')); if (!w) l.push(put(new T.BoxGeometry(.05, .06, .012).translate(0, .87, -.155), '#8a6d3a'));
    if (k === 1 || k === 5) l.push(put(loft([[1.17, .25, .178, .165], [1.27, .222, .152, .145], [1.345, .15, .115, .12], [1.4, .092, .084, .094]], { seg, sub: 1, f: (a, v) => 1 + Math.sin(a * 9) * .04 * (1 - v) }), k === 5 ? '#5a4a3c' : '#a39a8c')); // plášť nebo kápě na ramenou
    if (w) l.push(put(loft([[1.255, .172, .138, .12], [1.31, .15, .112, .105], [1.352, .1, .085, .085]], { seg, sub: 1 }), '#c8bca4')); return join([...l, ...arms(w, false, low)]);
  }
  function hair(k, low) {
    const w = KINDS[k].w, seg = low ? 12 : 16, l = [], wav = (a, v) => 1 + Math.sin(a * 17) * .02; l.push(put(at(loft([[-.075, .076, .05, .085, .01], [-.02, .085, .05, .1, .012], [.05, .086, .06, .108, .01], [.1, .07, .07, .09, .01]], { seg, sub: 1, arc: [w ? .78 : 1.02, w ? 5.5 : 5.26], f: wav })), '#fff', 2));
    if (KINDS[k].beard === 2) l.push(put(at(loft([[-.052, .053, .083, .02, 0], [-.085, .05, .092, .02, 0], [-.125, .032, .086, 0, 0], [-.15, .008, .07, -.03, 0]], { seg: 14, sub: 1, arc: [-1.35, 1.35], f: (a, v) => 1 + Math.sin(a * 15) * .05 * v })), '#fff', 2)); return join(l);
  }
  function hat(kind, low) {
    const seg = low ? 12 : 16, L = (s, o) => at(loft(s, { seg, sub: 1, ...o })), P = (g, c) => put(g, c, 2), dome = (r, y, h) => L([[y, r, r * 1.12, r * 1.2, .008], [y + h * .45, r * .92, r * 1.02, r * 1.1, .01], [y + h * .75, r * .68, r * .74, r * .82, .011], [y + h * .93, r * .34, r * .38, r * .44, .012], [y + h, .004, .004, .004, .012]]);
    if (kind === 'coif') return join([P(L([[-.085, .073, .05, .085, .01], [0, .088, .05, .106, .012], [.055, .088, .085, .108, .01]], { arc: [.95, 5.33], sub: 1 })), P(dome(.088, .05, .078)), P(L([[-.112, .05, .078, .02], [-.1, .06, .085, .02]], { arc: [-1.5, 1.5], sub: 1 }), '#d8d0c0')]);
    if (kind === 'brim') return join([P(L([[.045, .175, .19], [.058, .13, .14], [.066, .094, .108]], { sub: 1, f: a => 1 + Math.sin(a * 2 + 1) * .06 })), P(dome(.095, .062, .1)), P(L([[.064, .0975, .11], [.082, .096, .108]], { sub: 1 }), '#4a3324')]);
    if (kind === 'veil') return join([P(L([[-.21, .15, .02, .16, .02], [-.12, .105, .045, .13, .015], [0, .093, .05, .112, .012], [.055, .09, .088, .11, .01]], { arc: [.86, 5.42], sub: 1, f: (a, v) => 1 + Math.sin(a * 10) * .04 * (1 - v) })), P(dome(.09, .05, .075)), P(L([[.045, .0925, .103, .113, .008], [.068, .0915, .101, .112, .009]], { sub: 1 }), '#b98a50'), P(L([[-.13, .062, .06, .06], [-.095, .066, .072, .06], [-.07, .074, .05, .05]], { arc: [-1.7, 1.7], sub: 1 }), '#fff')]);
    if (kind === 'hood') return join([P(L([[-.24, .2, .14, .14], [-.16, .13, .11, .12], [-.115, .088, .085, .1], [-.09, .085, .05, .1, .01]], { sub: 1, f: (a, v) => 1 + Math.sin(a * 7) * .05 * (1 - v) })), P(L([[-.1, .084, .05, .1, .01], [0, .096, .055, .118, .015], [.06, .096, .09, .12, .012]], { arc: [.8, 5.48], sub: 1 })), P(L([[.055, .096, .1, .12, .01], [.105, .08, .085, .12, .02], [.14, .035, .035, .1, .035], [.15, .004, .004, .06, .06]]))]);
    if (kind === 'braid') return join([P(L([[-.09, .078, .05, .09, .012], [0, .09, .05, .108, .012], [.06, .088, .08, .108, .01]], { arc: [.86, 5.42], sub: 1, f: a => 1 + Math.sin(a * 21) * .018 })), P(dome(.089, .052, .078)), P(L([[.062, .0935, .103, .112, .008], [.076, .092, .1, .11, .009]], { sub: 1 }), '#b9a24a'), ...[-1, 1].map(s => P(new T.CylinderGeometry(.02, .013, .3, 6, 5).translate(s * .082, HY - .21, -.045)))]);
    return join([P(L([[.055, .092, .102, .11, .008], [.07, .118, .125, .135, .012], [.1, .122, .12, .145, .02], [.125, .07, .075, .1, .03], [.13, .004, .004, .02, .04]]))]);
  }

  function material(map, cloth) { // pohyb: houpání, otáčení hlavy, tleskání, mávání a zvednuté ruce při jásotu
    const m = new T.MeshStandardMaterial({ map, vertexColors: true, roughness: cloth ? 1 : .75, side: cloth ? T.DoubleSide : T.FrontSide, envMapIntensity: .85 });
    m.onBeforeCompile = s => { s.uniforms.uT = uTime; s.uniforms.uC = uCheer;
      s.vertexShader = `uniform float uT,uC;attribute float ph,arm;varying vec3 vq,vo;varying float va;
mat3 rx(float a){float c=cos(a),s=sin(a);return mat3(1.,0.,0.,0.,c,s,0.,-s,c);}mat3 ry(float a){float c=cos(a),s=sin(a);return mat3(c,0.,-s,0.,1.,0.,s,0.,c);}mat3 rz(float a){float c=cos(a),s=sin(a);return mat3(c,s,0.,-s,c,0.,0.,0.,1.);}
` + s.vertexShader.replace('#include <beginnormal_vertex>', `#include <beginnormal_vertex>
mat3 M=mat3(1.);vec3 pv=vec3(0.);float R=fract(ph*7.31),Q=fract(ph*3.77),e=smoothstep(.08,.6,uC*(.75+R*.5));
if(abs(arm)>1.5){pv=vec3(0.,1.38,0.);M=ry(sin(uT*.45+ph*31.)*.32+sin(uT*.17+ph*11.)*.2)*rx(sin(uT*.6+ph*17.)*.07-e*.12);}
else if(abs(arm)>.5){float s=sign(arm);pv=vec3(s*.2,${PIV},0.);bool cl=R<.38;float w=smoothstep(.93,.99,sin(uT*.31+ph*43.+s));
float up=cl?1.15:((s>0.?Q>.25:Q<.7)?2.55+sin(uT*8.+ph*23.)*.28:.5);float th=mix(.12+Q*.35+sin(uT*.9+ph*9.+s)*.05,up,max(e,w*(cl?0.:1.)));
float zz=cl?e*(-.18+.2*abs(sin(uT*(9.+Q*4.)+ph*5.))):e*.18+w*.1;M=rz(s*zz)*rx(th);}
objectNormal=M*objectNormal;`).replace('#include <begin_vertex>', `#include <begin_vertex>
vq=position+ph*7.;vo=position;va=abs(arm);transformed=pv+M*(transformed-pv);float hp=smoothstep(0.,1.6,position.y);
transformed.x+=(sin(uT*(.7+Q*.4)+ph*20.)*.035+sin(uT*4.+ph*8.)*.03*e)*hp;transformed.z+=(cos(uT*.6+ph*13.)*.025-e*.06)*hp;transformed.y+=abs(sin(uT*(5.+Q*2.)+ph*9.))*e*.09*step(.45,Q);`);
      s.fragmentShader = 'varying vec3 vq,vo;varying float va;' + NOISE + s.fragmentShader.replace('#include <color_fragment>', '#include <color_fragment>\n' + (cloth ? 'float an=atan(vo.x,-vo.z),bd=1.-step(.5,va);float fo=.5+.5*sin(an*11.+sin(vo.y*5.+vq.x*.3)*1.4+n3(vq*vec3(5.,1.5,5.))*3.);diffuseColor.rgb*=(.45+.95*fb(vq*vec3(9.,3.,9.)))*mix(1.,mix(.52,1.12,fo),bd*(1.-smoothstep(.9,1.3,vo.y)*.55))*mix(1.,.55,bd*smoothstep(.13,.2,abs(vo.x))*smoothstep(1.27,1.1,vo.y)*smoothstep(.7,.9,vo.y));if(va>.5&&va<1.5)diffuseColor.rgb*=.74+.26*sin(vo.y*70.+n3(vq*9.)*5.)*smoothstep(1.12,1.,vo.y);' : 'diffuseColor.rgb*=.88+.24*n3(vq*14.);')); };
    m.customProgramCacheKey = () => 'crowd' + cloth + !!map; return m;
  }

  return { build(S, low, vip, seats) { // seats: vlastní místa [x, y, z, natočení], jinak tribuny kolem louky; pts: [x, y, z, natočení, měřítko, typ, barva]
    const pts = [...vip]; let last = -1; const kind = () => { let q = Math.random(), k = 0; while (q > KINDS[k].n && k < 5) q -= KINDS[k++].n; if (k === last && Math.random() < .5) k = (k + 1 + (Math.random() * 4 | 0)) % 6; return last = k; };
    if (seats) for (const s of seats) { const k = kind(); pts.push([...s, rand(.88, 1.03) * (KINDS[k].w ? .95 : 1), k]); } else for (let t = 0; t < 4; t++) { const r = 12.75 + t * 1.15, n = Math.floor(6.2832 * r / (low ? .98 : .66)); for (let i = 0; i < n; i++) { const a = (i + rand(-.28, .28)) / n * 6.2832; if (Math.abs(Math.sin(a / 2)) < .13 || (t > 0 && Math.abs(Math.sin((a - Math.PI) / 2)) < .13) || Math.random() < .1) continue; const k = kind(), kid = t === 0 && Math.random() < .07; pts.push([Math.sin(a) * r, 1 + t * .62, Math.cos(a) * r, a + rand(-.3, .3), kid ? rand(.74, .8) : rand(.88, 1.03) * (KINDS[k].w ? .95 : 1), k]); } }
    const O = new T.Object3D(), cM = material(null, true), jit = c => c.offsetHSL(rand(-.012, .012), rand(-.06, .03), rand(-.03, .02));
    KINDS.forEach((K, k) => { const P = pts.filter(p => p[5] === k); if (!P.length) return; const ph = new Float32Array(P.map(() => Math.random() * 2)), hairs = P.map(() => pick(K.hair || HAIR));
      const add = (g, m, col) => { g.setAttribute('ph', new T.InstancedBufferAttribute(ph, 1)); const I = new T.InstancedMesh(g, m, P.length); P.forEach((p, i) => { O.position.set(p[0], p[1], p[2]); O.rotation.y = p[3]; O.scale.set(p[4] * (1 + (ph[i] * 5 % 1 - .5) * .1), p[4], p[4]); O.updateMatrix(); I.setMatrixAt(i, O.matrix); I.setColorAt(i, col(p, i)); }); I.receiveShadow = true; I.frustumCulled = false; S.add(I); };
      const head = put(at(Face.simple(K.face, low ? 14 : 19, low ? 12 : 16)), '#fff', 2), hands = arms(K.w, true, low); for (const h of hands) h.attributes.uv.array.fill(.02);
      add(garment(k, low), cM, p => p[6] ? new T.Color(p[6]) : jit(new T.Color(muted(pick(CLOTH))))); add(join([head, ...hands]), material(faceTex(k), false), () => jit(new T.Color(pick(SKIN))));
      add(hat(K.hat, low), cM, p => p[7] ? new T.Color(p[7]) : jit(new T.Color(K.hatC === CLOTH || K.hatC === CAPS ? muted(pick(K.hatC)) : pick(K.hatC)))); if (K.hair) add(hair(k, low), cM, (p, i) => new T.Color(hairs[i])); });
  } };
})();
