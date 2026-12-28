'use strict';
// Postavy: zbraně, rytíř s inverzní kinematikou, ruce hráče a pózy šermu.
// Prostor póz: počátek na hrudi, x vpravo, y nahoru, -z dopředu. Zbraň míří čepelí do +Y, ostřím do +X.

const DS = { side: T3.DoubleSide };
const MAT = {
  steel: worn(std('#8d8f91', 1, .36, DS), { rust: .34, mud: .5, dent: .0011 }), steelD: worn(std('#66676a', 1, .46, DS), { rust: .42, mud: .45, dent: .001 }), black: worn(std('#26272a', 1, .42, DS), { rust: .24, mud: .5, dent: .0011 }),
  blade: worn(std('#c3c6c8', 1, .3, { flatShading: true }), { rust: .1, mud: 0, dent: .0002 }), brass: worn(std('#8a6d3a', 1, .42), { rust: .25, mud: 0 }),
  leather: worn(std('#3d2617', 0, .72, DS), { mud: .55, dent: .0014, grime: .8 }), leatherD: worn(std('#1f150e', 0, .78, DS), { mud: .4, grime: .7 }), wood: worn(std('#5a4129', 0, .72), { mud: 0, grime: .7 }),
  mail: worn(std('#8b8d90', .9, .5, { map: TEX.mail, bumpMap: TEX.mail, bumpScale: 5, side: T3.DoubleSide }), { rust: .36, mud: .5, dent: .0008 }), hole: std('#020202', 0, 1, { envMapIntensity: 0 })
};
const matCache = {}; // stejná látka = jeden materiál
const fabric = (c, o = {}) => matCache[c + JSON.stringify(o)] ||= worn(std(c, 0, .97, { bumpMap: TEX.weave, bumpScale: 1.2, side: T3.DoubleSide }), { mud: .72, grime: .85, dent: .0016, ...o });
const muted = (c, s = .55, l = .62) => { const k = new T3.Color(c), h = {}; k.getHSL(h); return '#' + k.setHSL(h.h, h.s * s, clamp(h.l * l, .04, .5)).getHexString(); };
const gambeson = c => fabric(muted(c, .7, .66));
const mesh = (g, m, x = 0, y = 0, z = 0, p) => { const o = new T3.Mesh(g, m); o.position.set(x, y, z); o.castShadow = true; o.receiveShadow = true; p && p.add(o); return o; };
const lathe = (pts, n = 20, a = 0, l = 6.2832) => new T3.LatheGeometry(pts.map(p => new T3.Vector2(p[0], p[1])), n, a, l);
const cyl = (a, b, h, n = 12) => new T3.CylinderGeometry(a, b, h, n);
const sph = (r, a = 16, b = 12) => new T3.SphereGeometry(r, a, b);

function buildWeapon(kind) {
  const g = new T3.Group(), u = g.userData;
  const blade = (len, w, y) => { mesh(cyl(w * .62, w, len, 4).scale(1, 1, .24), MAT.blade, 0, y + len / 2, 0, g); mesh(new T3.ConeGeometry(w * .62, w * 4, 4).scale(1, 1, .24), MAT.blade, 0, y + len + w * 2, 0, g); mesh(new T3.BoxGeometry(w * .3, len * .62, w * .3), MAT.steelD, 0, y + len * .33, 0, g); };
  if (kind === 'dlouhy') {
    blade(.92, .034, .07); mesh(cyl(.013, .013, .25, 8).rotateZ(Math.PI / 2), MAT.brass, 0, .062, 0, g); for (const s of [-1, 1]) mesh(sph(.021, 10, 8), MAT.brass, s * .13, .062, 0, g);
    mesh(cyl(.016, .019, .27), MAT.leather, 0, -.08, 0, g); mesh(cyl(.034, .034, .028, 14).rotateX(Math.PI / 2), MAT.brass, 0, -.24, 0, g); Object.assign(u, { off: -.145, tip: 1.06, base: .15 });
  } else if (kind === 'mec') {
    blade(.76, .037, .07); mesh(cyl(.013, .015, .2, 8).rotateZ(Math.PI / 2), MAT.steelD, 0, .062, 0, g); mesh(cyl(.016, .018, .13), MAT.leather, 0, -.01, 0, g); mesh(cyl(.034, .034, .026, 14).rotateX(Math.PI / 2), MAT.steelD, 0, -.1, 0, g); Object.assign(u, { tip: .9, base: .15 });
  } else if (kind === 'palcat') {
    mesh(cyl(.015, .015, .66), MAT.steelD, 0, .22, 0, g); mesh(cyl(.019, .02, .2), MAT.leather, 0, -.01, 0, g); mesh(sph(.028, 12, 8), MAT.brass, 0, -.12, 0, g); mesh(sph(.024, 12, 8), MAT.brass, 0, .12, 0, g);
    const s = new T3.Shape(); s.moveTo(0, -.085); s.lineTo(.045, -.06); s.lineTo(.082, 0); s.lineTo(.045, .06); s.lineTo(0, .085); const f = new T3.ExtrudeGeometry(s, { depth: .009, bevelEnabled: false }).translate(0, 0, -.0045);
    for (let i = 0; i < 7; i++) mesh(f, MAT.steel, 0, .55, 0, g).rotation.y = i / 7 * 6.2832; mesh(cyl(.028, .028, .17), MAT.steelD, 0, .55, 0, g); mesh(new T3.ConeGeometry(.018, .07, 8), MAT.steel, 0, .67, 0, g); Object.assign(u, { tip: .7, base: .35 });
  } else {
    mesh(cyl(.0165, .0185, 2, 10), MAT.wood, 0, .22, 0, g);
    const s = new T3.Shape(); s.moveTo(.01, -.1); s.lineTo(.07, -.05); s.quadraticCurveTo(.16, -.12, .2, -.16); s.quadraticCurveTo(.265, .02, .2, .2); s.quadraticCurveTo(.13, .1, .07, .09); s.lineTo(.01, .13);
    mesh(new T3.ExtrudeGeometry(s, { depth: .008, bevelEnabled: true, bevelThickness: .005, bevelSize: .006, bevelSegments: 1 }).translate(0, 0, -.004), MAT.steel, 0, 1.08, 0, g);
    mesh(new T3.ConeGeometry(.03, .17, 4).scale(1, 1, .4).rotateZ(Math.PI / 2), MAT.steel, -.1, 1.1, 0, g); mesh(cyl(.027, .025, .28), MAT.steelD, 0, 1.1, 0, g); mesh(new T3.ConeGeometry(.026, .4, 4), MAT.blade, 0, 1.42, 0, g); Object.assign(u, { off: -.46, tip: 1.6, base: .95 });
  }
  return g;
}
function buildShield(A) {
  const g = new T3.Group(), f = mesh(shieldGeo(.56, .74), worn(std('#c4beb4', .05, .62, { map: armsTex(A), side: T3.DoubleSide }), { mud: .5, grime: .8, dent: .0012 }), 0, 0, 0, g);
  const b = mesh(shieldGeo(.55, .73), std('#8f8577', 0, .9, { map: TEX.wood, side: T3.DoubleSide }), 0, 0, .012, g); b.castShadow = false;
  mesh(new T3.BoxGeometry(.3, .035, .012), MAT.leather, 0, .06, .04, g); mesh(new T3.BoxGeometry(.3, .035, .012), MAT.leather, 0, -.1, .04, g);
  mesh(sph(.045, 18, 10).scale(1, 1, .55), MAT.steelD, 0, .02, -.065, g); for (let i = 0; i < 9; i++) { const v = i / 8, y = .74 * (.43 - v * .55); for (const q of [-1, 1]) mesh(sph(.006, 6, 5), MAT.steelD, q * .265 * (v < .6 ? 1 : 1 - (v - .6) * .55), y, -.06 + (.265 ** 2) * .9 - .004, g); } return g;
}

// ---- pózy ----
const Q = T3.Quaternion;
function pose(p, d, e) {
  const Y = new V3(...d).normalize(), E = new V3(...e), X = E.addScaledVector(Y, -E.dot(Y)).normalize(), Z = new V3().crossVectors(X, Y);
  return { p: new V3(...p), q: new Q().setFromRotationMatrix(new T3.Matrix4().makeBasis(X, Y, Z)) };
}
const flip = a => [-a[0], a[1], a[2]];
const RAW = {
  guard: { U: [[.17, -.02, -.3], [.2, .92, .22], [0, .2, -1]], R: [[.28, -.2, -.36], [.36, .9, -.22], [-.3, 0, -1]], L: [[-.16, -.2, -.38], [-.42, .88, -.22], [.3, 0, -1]], D: [[.2, -.3, -.28], [-.14, .32, -.94], [0, -1, -.2]] },
  wind: { U: [[.12, .34, -.08], [.12, .55, .8], [0, .8, -.5]], R: [[.4, .06, -.06], [.82, .5, .3], [.3, 0, -.9]], L: [[-.26, .08, -.12], [-.84, .5, .25], [-.3, 0, -.9]], D: [[.26, -.28, .1], [-.1, .14, -1], [0, -1, -.1]] },
  hit: { U: [[.02, -.06, -.62], [-.02, .22, -1], [0, -1, -.2]], R: [[.08, -.08, -.62], [.06, .08, -1], [-1, 0, 0]], L: [[-.02, -.08, -.62], [-.06, .08, -1], [1, 0, 0]], D: [[.03, -.08, -.78], [-.02, .1, -1], [0, -1, -.1]] },
  end: { U: [[-.06, -.46, -.5], [-.18, -.55, -.82], [0, -.8, .5]], R: [[-.34, -.28, -.36], [-.93, -.18, -.32], [-.3, 0, 1]], L: [[.32, -.28, -.36], [.93, -.18, -.32], [.3, 0, 1]], D: [[.05, -.12, -.66], [-.02, .08, -1], [0, -1, -.1]] },
  block: { U: [[.27, .2, -.42], [-.95, .2, -.22], [0, .9, -.4]], R: [[.26, -.24, -.46], [.12, .97, -.2], [1, 0, -.2]], L: [[-.2, -.24, -.46], [-.12, .97, -.2], [-1, 0, -.2]], D: [[.2, .02, -.46], [-.42, -.8, -.42], [-1, .3, -.2]] },
  stun: { U: [[.3, -.46, -.26], [.5, -.72, -.5], [0, -.7, -1]] }, hurt: { U: [[.24, -.22, -.24], [.6, .6, -.4], [0, .3, -1]] }, dead: { U: [[.5, -.28, -.1], [.75, -.1, -.65], [0, 1, 0]] }, kick: { U: [[.26, -.1, -.24], [.5, .85, .1], [0, 0, -1]] }, rest: { U: [[.2, -.36, -.3], [-.12, .97, -.1], [0, 0, -1]] }
};
const POSES = {}; for (const cls of ['two', 'one', 'pole']) { POSES[cls] = {}; for (const k in RAW) { POSES[cls][k] = {}; for (const z of 'URLD') { let [p, d, e] = RAW[k][z] || RAW[k].U; p = [...p]; d = [...d];
  if (cls === 'one') { p[0] += k === 'guard' || k === 'block' ? .1 : .05; if (k === 'block') { p = [.32, -.2, -.3]; d = [.35, .92, -.1]; e = [0, 0, -1]; } }
  if (cls === 'pole') { p[2] += k === 'hit' ? .14 : .02; if (k === 'guard' && z !== 'D') { d = [d[0] * .7, .72, -.62]; } if (k === 'guard') p[1] -= .04; if (k === 'wind' && z === 'U') p[1] -= .06; }
  POSES[cls][k][z] = pose(p, d, e); } } }
// první osoba: nápřahy dál od očí a zásahy níž, aby ruce nezakryly soupeře
const FP_WIND = { U: [.2, .12, -.46], R: [.4, -.06, -.36], L: [-.3, -.04, -.4], D: [.27, -.27, -.1] };
for (const cls of ['two', 'one', 'pole']) { const S = POSES[cls], F = POSES['fp' + cls] = {}; for (const k in S) { F[k] = {}; for (const z in S[k]) { const s = S[k][z], p = s.p.clone(); if (k === 'wind') p.set(...FP_WIND[z]); if (k === 'hit') p.add(new V3(.05, -.13, .02)); if (k === 'end') p.y -= .05; F[k][z] = { p, q: s.q }; } } }
const SH = { idle: pose([-.3, -.16, -.34], [.05, 1, .1], [1, 0, -.35]), atk: pose([-.34, -.2, -.22], [.1, 1, .12], [1, 0, -.7]), U: pose([-.06, .2, -.42], [0, 1, .5], [1, 0, 0]), L: pose([-.24, .02, -.44], [0, 1, .1], [1, 0, -.4]), R: pose([.06, .02, -.46], [0, 1, .1], [1, 0, .3]), D: pose([-.06, -.12, -.46], [0, 1, -.1], [1, 0, 0]), dead: pose([-.55, -.3, -.05], [.1, 1, 0], [1, 0, 0]) };
const TWIST = { U: [0, -.02], R: [-.55, 0], L: [.5, 0], D: [-.35, 0] };

// ---- končetiny ----
const _d = new V3(), _n = new V3(), _e = new V3(), _b = new V3(), DOWN = new V3(0, -1, 0);
function ik2(A, B, s, h, pole, la, lb) {
  _d.subVectors(h, s); const len = _d.length() || .001, k = Math.max(1, len / (la + lb) * 1.002); la *= k; lb *= k; _d.divideScalar(len);
  const c = clamp((la * la + len * len - lb * lb) / (2 * la * len), -1, 1), sn = Math.sqrt(1 - c * c); _n.copy(pole).addScaledVector(_d, -pole.dot(_d)).normalize();
  _e.copy(s).addScaledVector(_d, la * c).addScaledVector(_n, la * sn);
  A.position.copy(s); A.quaternion.setFromUnitVectors(DOWN, _b.subVectors(_e, s).normalize()); A.scale.y = k; B.position.copy(_e); B.quaternion.setFromUnitVectors(DOWN, _b.subVectors(h, _e).normalize()); B.scale.y = k;
}
const PLATE = { roll: .0035, seg: 32 };
function armPair(tier, S, cloth) {
  const A = new T3.Group(), B = new T3.Group(), quilt = { seg: 30, f: (a, v) => 1 + Math.abs(Math.sin(a * 6)) * .05 + Math.sin(v * 34) * .012 }, wrink = { seg: 24, f: (a, v) => 1 + Math.sin(v * 26 + Math.sin(a) * 2) * .025 + Math.sin(a * 5 + v * 9) * .02 }, sl = tier ? MAT.mail : cloth, o = tier ? wrink : quilt;
  mesh(loft([[.03, .06, .062], [-.06, .066, .068], [-.16, .058, .062], [-.26, .049, .053], [-.31, .05, .052]], o), sl, 0, 0, 0, A); mesh(loft([[.03, .05, .053], [-.05, .056, .058], [-.13, .05, .049], [-.22, .037, .036], [-.27, .035, .034]], o), sl, 0, 0, 0, B);
  if (tier === 2) {
    mesh(loft([[-.07, .068, .072], [-.15, .066, .071], [-.235, .056, .062]], PLATE), S, 0, 0, 0, A); mesh(loft([[-.05, .058, .062], [-.11, .06, .059], [-.19, .047, .046], [-.245, .041, .041]], { ...PLATE, ridge: .004 }), S, 0, 0, 0, B);
    mesh(loft([[.062, .054, .056], [.03, .064, .07], [0, .067, .077], [-.03, .063, .068], [-.055, .055, .058]], { ...PLATE, ridge: .008 }), S, 0, 0, 0, B); mesh(sph(.05, 18, 10).scale(1, 1, .2), S, .062, 0, .012, B).rotation.y = 1.5;
    for (const y of [-.09, -.215]) mesh(loft([[y, .0625 - (y < -.1 ? .015 : 0), .0635 - (y < -.1 ? .016 : 0)], [y - .013, .0622 - (y < -.1 ? .015 : 0), .0632 - (y < -.1 ? .016 : 0)]], { seg: 20, sub: 1 }), MAT.leatherD, 0, 0, 0, B);
  }
  if (tier === 1) { mesh(loft([[-.06, .061, .063], [-.13, .055, .055], [-.215, .043, .043]], { seg: 22, roll: .002 }), MAT.leather, 0, 0, 0, B); for (let i = 0; i < 5; i++) mesh(new T3.BoxGeometry(.012, .14, .004), S, Math.sin(i * .75 - 1.5) * .054, -.138, -Math.cos(i * .75 - 1.5) * .054, B).rotation.set(-.125, -(i * .75 - 1.5), 0, 'YXZ'); }
  mesh(sph(.033, 14, 10), MAT.leather, 0, -.272, 0, B); if (tier) mesh(loft([[-.272, .034, .034], [-.25, .037, .037], [-.17, .057, .056]], { seg: 24, roll: .0026 }), S, 0, 0, 0, B); else mesh(loft([[-.275, .034, .034], [-.24, .04, .04], [-.17, .05, .05]], { seg: 20, roll: .0022 }), MAT.leather, 0, 0, 0, B);
  return { A, B };
}
function fist(tier, S) { // prsty obemykají jílec kolem osy Y, předloktí přichází od +z
  const g = new T3.Group(), pl = tier > 1, m = tier ? S : MAT.leather, cap = (r, l) => new T3.CapsuleGeometry(r, l, 3, 8);
  mesh(new T3.BoxGeometry(.05, .082, .06, 3, 3, 3), MAT.leather, .022, 0, .022, g).rotation.y = .5;
  for (let i = 0; i < 4; i++) { const y = .033 - i * .0215, R = .031 - (i === 3 ? .003 : 0); [[.35, .022], [-.62, .02], [-1.62, .017]].forEach(([t, l], k) => { const a = t, x = Math.cos(a) * R, z = Math.sin(a) * R, f = mesh(cap(.0102 - k * .0008, l), k < 2 ? m : MAT.leather, x, y, z, g); f.rotation.set(Math.PI / 2, 0, 0); f.rotation.order = 'YXZ'; f.rotation.y = -a; }); if (pl) mesh(sph(.0088, 8, 6), S, Math.cos(-.1) * .044, y, Math.sin(-.1) * .044, g); }
  const th = mesh(cap(.0115, .03), m, -.018, .03, .024, g); th.rotation.set(.5, 0, -1.1);
  if (tier) { mesh(loft([[0, .05, .036, .03], [.05, .046, .036, .03], [.075, .034, .034]], { seg: 18, arc: [-1.7, 1.7], roll: .002 }).rotateX(Math.PI / 2).rotateZ(-Math.PI / 2), S, .018, 0, -.004, g); }
  return g;
}
const headGeo = (() => { // hlava: koule přetvarovaná do lebky, nosu, očnic, úst a brady + barvy pokožky, vousu a obočí
  const g = new T3.SphereGeometry(1, 72, 64), P = g.attributes.position, c = new Float32Array(P.count * 3), G = (x, y, a, b, r, s) => Math.exp(-((x - a) ** 2) / r ** 2 - ((y - b) ** 2) / s ** 2), v = new V3();
  for (let i = 0; i < P.count; i++) { v.fromBufferAttribute(P, i); const f = Math.max(0, -v.z), X = v.x, Y = v.y, ax = Math.abs(X); let x = X * .079, y = Y * .118, z = v.z * (v.z > 0 ? .1 : .098);
    x *= 1 - Math.max(0, -Y) ** 2 * .34; if (v.z < 0) { let d = 0; d += .021 * G(X, Y, 0, -.05, .13, .17) + .012 * G(X, Y, 0, .12, .1, .2) + .009 * G(X, Y, 0, -.13, .2, .07); d -= .0135 * G(ax, Y, .37, .16, .2, .13); d += .0085 * G(ax, Y, .32, .36, .3, .09); d += .008 * G(ax, Y, .52, -.1, .2, .17); d += .0055 * G(X, Y, 0, -.355, .24, .035) + .006 * G(X, Y, 0, -.45, .22, .035); d -= .003 * G(X, Y, 0, -.405, .28, .018); d += .013 * G(X, Y, 0, -.72, .3, .17); d -= .006 * G(ax, Y, .55, -.42, .15, .2); z -= d * Math.min(1, f * 1.8); }
    P.setXYZ(i, x, y, z); const n = Math.sin(X * 91 + Y * 57) * Math.sin(Y * 83 - X * 31) * .5 + .5; let k = new T3.Color('#a87358').multiplyScalar(.82 + n * .14); k.lerp(new T3.Color('#8d4a3c'), .45 * (G(X, Y, 0, -.08, .2, .12) + G(ax, Y, .5, -.12, .2, .14)) * f); k.lerp(new T3.Color('#3b2620'), .6 * G(ax, Y, .37, .14, .2, .07) * f);
    const beard = clamp((-.24 - Y - (ax < .3 ? .06 : 0) + ax * .3) * 6, 0, 1) * (1 - G(X, Y, 0, -.4, .26, .055)), st = G(X, Y, 0, -.285, .3, .035); k.lerp(new T3.Color('#1d130d'), clamp(Math.max(beard, st) * (.7 + n * .35) * f * 1.5, 0, .93)); k.lerp(new T3.Color('#1d130d'), clamp(G(ax, Y, .36, .33, .22, .04) * 1.25 * f, 0, .95)); k.lerp(new T3.Color('#6a3029'), .7 * G(X, Y, 0, -.4, .22, .05) * f); c.set([k.r, k.g, k.b], i * 3); }
  g.setAttribute('color', new T3.BufferAttribute(c, 3)); g.computeVertexNormals(); return g;
})();
const LID = worn(std('#8a5c48', 0, .6), { mud: 0, grime: .3 });
const SKIN = worn(std('#ffffff', 0, .62, { vertexColors: true }), { mud: 0, grime: .42, dent: .0005 }), EYE = std('#b9b0a4', 0, .18);
const wreath = A => { const g = new T3.TorusGeometry(.128, .017, 10, 64), P = g.attributes.position, c = new Float32Array(P.count * 3), a = new T3.Color(muted(A.a, .7, .8)), b = new T3.Color(muted(A.b, .7, .7)); for (let i = 0; i < P.count; i++) { const t = Math.atan2(P.getY(i), P.getX(i)), r = Math.hypot(P.getX(i), P.getY(i)) - .128, w = Math.sin(t * 9 + Math.atan2(P.getZ(i), r)); const k = w > 0 ? a : b, q = 1 + Math.abs(w) * .16; P.setXYZ(i, Math.cos(t) * (.128 + r * q), Math.sin(t) * (.128 + r * q), P.getZ(i) * q); c.set([k.r, k.g, k.b], i * 3); } g.setAttribute('color', new T3.BufferAttribute(c, 3)); g.computeVertexNormals(); return mesh(g.rotateX(Math.PI / 2), worn(std('#fff', 0, .97, { vertexColors: true, bumpMap: TEX.weave }), { mud: 0, grime: .7 })); };
function buildHelm(kind, S, A, tier) {
  const h = new T3.Group(), riv = (n, r, y, a0, a1, zk = 1, z0 = 0) => { for (let i = 0; i < n; i++) { const a = lerp(a0, a1, n > 1 ? i / (n - 1) : 0); mesh(sph(.0048, 7, 5), S, Math.sin(a) * r, y, -Math.cos(a) * r * zk + z0, h); } };
  if (kind === 'kettle') {
    mesh(headGeo, SKIN, 0, .012, 0, h); for (const s of [-1, 1]) { mesh(sph(.0112, 16, 12), EYE, s * .0288, .0295, -.0718, h); mesh(sph(.0056, 12, 8).scale(1, 1, .5), std('#2b2118', 0, .1), s * .0284, .0292, -.0816, h); for (const [y, r, q] of [[.0318, .62, 1], [.0268, -.5, .7]]) mesh(new T3.SphereGeometry(.0128, 16, 8, 0, 6.3, 0, 1.25).scale(1, q, 1), LID, s * .0288, y - .0012, -.0716, h).rotation.x = y > .03 ? -.5 : -2.35; }
    mesh(loft([[-.02, .1, -.0, .1, .02], [.03, .106, 0, .108, .02], [.1, .1, .02, .105, .012], [.16, .06, .05, .07]], { seg: 40, arc: [.95, 5.33] }), tier ? MAT.mail : MAT.leather, 0, 0, 0, h);
    mesh(loft([[-.2, .19, .135, .15], [-.15, .15, .115, .125], [-.105, .104, .092, .1], [-.075, .094, .072, .098], [-.05, .094, .02, .1, .01]], { seg: 32, f: (a, v) => 1 + Math.sin(a * 7) * .025 * (1 - v) }), tier ? MAT.mail : gambeson('#6b5a45'), 0, 0, .006, h);
    mesh(loft([[.064, .182, .19], [.082, .15, .16], [.099, .121, .135], [.13, .117, .13], [.175, .1, .112], [.215, .062, .07], [.235, .012, .014]], { seg: 44, ridge: .006, roll: .003 }), S, 0, 0, 0, h); riv(14, .1225, .112, 0, 5.83, 1.11);
    for (const s of [-1, 1]) mesh(new T3.BoxGeometry(.012, .16, .003), MAT.leatherD, s * .076, -.02, -.035, h).rotation.set(.12, s * .9, s * .2);
  } else if (kind === 'great') {
    mesh(loft([[-.165, .13, .165, .13], [-.08, .134, .162, .138], [.04, .136, .157, .142]], { seg: 44, ridge: .014, e: 2.2, roll: .003 }), S, 0, 0, 0, h); mesh(loft([[.052, .139, .162, .146], [.12, .132, .15, .138], [.172, .105, .116, .11], [.2, .05, .055, .05], [.205, .004, .004]], { seg: 44, e: 2.2, roll: .003 }), S, 0, 0, 0, h);
    for (const s of [-1, 1]) { mesh(new T3.BoxGeometry(.092, .0105, .03), MAT.hole, s * .06, .045, -.137, h).rotation.y = -s * .42; mesh(new T3.BoxGeometry(.1, .006, .012), S, s * .061, .036, -.146, h).rotation.y = -s * .42; for (let i = 0; i < 12; i++) mesh(cyl(.0042, .0042, .02, 6).rotateX(Math.PI / 2), MAT.hole, s * (.032 + (i % 3) * .021), -.03 - (i / 3 | 0) * .026, -.148 + (i % 3) * .0135, h); }
    mesh(new T3.BoxGeometry(.018, .3, .006), S, 0, -.01, -.1745, h); riv(20, .1385, .068, 0, 5.97, 1.12, -.004); riv(20, .137, -.145, 0, 5.97, 1.2, -.004);
  } else {
    mesh(loft([[-.1, .116, .06, .128, .01], [-.03, .124, .09, .136, .01], [.05, .123, .115, .138, .008], [.12, .104, .112, .124, .012], [.185, .064, .07, .086, .026], [.235, .024, .026, .036, .036], [.25, .002, .002, .002, .04]], { seg: 44, ridge: .008, roll: .003 }), S, 0, 0, 0, h);
    const v = new T3.Group(); h.add(v); mesh(loft([[-.196, .002, .002, .002, .012], [-.188, .01, .01, .01, .012], [-.155, .031, .031, .03, .008], [-.115, .062, .058, .056, .002], [-.06, .101, .085, .08], [-.01, .121, .098, .089], [.03, .125, .1, .09]], { seg: 44, e: 1.85 }).rotateX(Math.PI / 2).rotateY(0), S, 0, -.008, -.02, v); v.rotation.x = -.05;
    for (const s of [-1, 1]) { mesh(new T3.BoxGeometry(.066, .0085, .03), MAT.hole, s * .046, .06, -.094, h).rotation.set(.62, -s * .52, 0); for (const y of [-.0095, .0095]) mesh(new T3.CapsuleGeometry(.0032, .066, 3, 6).rotateZ(Math.PI / 2), S, s * .0475, .0615 + y, -.106 + y * .45, h).rotation.set(0, -s * .52, 0); mesh(cyl(.017, .017, .014, 14).rotateZ(1.57), S, s * .128, .035, 0, h); for (let i = 0; i < (s > 0 ? 14 : 5); i++) { const r = i / 13; mesh(sph(.0036, 6, 5), MAT.hole, s * (.04 + (i % 4) * .0115), -.02 - (i / 4 | 0) * .0125, -.153 + (i % 4) * .02 + (i / 4 | 0) * .004, h); } }
    riv(18, .1255, -.082, .5, 5.78, 1.06, .012); if (kind === 'horned') { const c = mesh(loft([[0, .127, .121, .141], [.03, .125, .12, .14]], { seg: 60, sub: 2, roll: .002 }), MAT.brass, 0, .062, .009, h); for (let i = 0; i < 8; i++) { const a = i / 8 * 6.283; const p = mesh(new T3.ConeGeometry(.012, .042, 4), MAT.brass, Math.sin(a) * .125, .112, -Math.cos(a) * .13 + .018, h); p.rotation.y = -a; } } else { const w = wreath(A); w.position.set(0, .1, .014); w.scale.set(.9, 1, .97); h.add(w); }
  }
  if (kind !== 'kettle') mesh(loft([[-.235, .215, .15, .17], [-.18, .185, .138, .15], [-.12, .137, .118, .132], [-.06, .124, .1, .13], [-.03, .12, .085, .128]], { seg: 40, f: (a, v) => 1 + Math.sin(a * 8 + 1) * .022 * (1 - v) }), MAT.mail, 0, 0, .008, h);
  return h;
}

class Knight {
  constructor(spec) {
    const { arms: A, armor: tier, helm, weapon } = spec, S = spec.dark ? MAT.black : MAT.steel; this.tier = tier;
    const R = this.root = new T3.Group(), cloth = gambeson(A.a), T = this.torso = new T3.Group(); R.add(T); // T má počátek v pase
    const coat = A.coat ||= worn(std('#c9c2b6', 0, .97, { map: armsTex(A), bumpMap: TEX.weave, side: T3.DoubleSide }), { mud: .8, grime: .8, dent: .0016 });
    const BODY = k => [[-.03, .148 * k, .112 * k, .102 * k], [.05, .143 * k, .114 * k, .102 * k], [.15, .165 * k, .136 * k, .114 * k], [.26, .186 * k, .146 * k, .128 * k], [.36, .186 * k, .13 * k, .128 * k], [.43, .15 * k, .1 * k, .112 * k], [.475, .095, .08, .088], [.52, .075, .068, .074]];
    if (tier === 2) {
      mesh(loft([[.0, .146, .125, .108], [.05, .147, .132, .108], [.14, .172, .166, .12], [.23, .19, .18, .132], [.32, .189, .16, .134], [.4, .166, .122, .125], [.445, .135, .095, .11]], { seg: 52, ridge: .013, roll: .004, e: 2.25 }), S, 0, 0, 0, T);
      mesh(loft([[-.005, .152, .134, .112], [.06, .153, .141, .112], [.13, .17, .166, .118], [.165, .174, .176, .1]], { seg: 46, ridge: .013, roll: .003, e: 2.25, arc: [-1.25, 1.25] }), S, 0, 0, 0, T);
      mesh(loft([[.41, .13, .098, .11], [.45, .098, .085, .095], [.52, .09, .092, .092], [.545, .093, .096, .095]], { seg: 36, ridge: .008, roll: .003 }), S, 0, 0, 0, T);
      for (let i = 0; i < 5; i++) mesh(loft([[.012 - i * .043, .153 + i * .011, .131 + i * .01, .114 + i * .012], [-.045 - i * .043, .167 + i * .0115, .143 + i * .0105, .127 + i * .0125]], { seg: 44, sub: 2, roll: .0026, ridge: .01, e: 2.2 }), S, 0, 0, 0, T);
      for (const s of [-1, 1]) { const t = mesh(loft([[0, .078, .075], [-.08, .083, .082], [-.15, .06, .062], [-.175, .02, .05]], { seg: 22, arc: [-1.15, 1.15], ridge: .008, roll: .0026 }), S, s * .098, -.225, -.082, T); t.rotation.set(-.1, -s * .3, 0); }
    } else if (tier === 1) mesh(loft(BODY(1.02), { seg: 72, f: (a, v) => 1 + (Math.sin(a * 9 + v * 3) * .016 + Math.sin(a * 5 + 2) * .014) * (1.15 - v) }), coat, 0, 0, 0, T);
    else { mesh(loft(BODY(1), { seg: 96, sub: 5, f: (a, v) => 1 + Math.abs(Math.sin(a * 13)) * .035 }), cloth, 0, 0, 0, T); for (let i = 0; i < 9; i++) mesh(sph(.0085, 9, 7), MAT.leatherD, 0, .02 + i * .047, -.119 - Math.sin(i / 8 * 2.7) * .036, T); mesh(loft([[.44, .11, .098, .1], [.5, .088, .082, .088], [.545, .09, .086, .09]], { seg: 40, f: a => 1 + Math.abs(Math.sin(a * 9)) * .04 }), cloth, 0, 0, 0, T); }
    // suknice se záhyby
    const sk = this.skirt = new T3.Group(); R.add(sk); const folds = (n, k) => ({ seg: 110, sub: 5, f: (a, v) => 1 + v * v * (Math.sin(a * n) * k + Math.sin(a * (n + 4) + 2) * k * .6) });
    if (tier === 1) { mesh(loft([[.0, .148, .114, .106], [-.14, .182, .148, .148], [-.3, .212, .178, .186], [-.47, .235, .2, .212]], folds(9, .055)), coat, 0, 0, 0, sk); mesh(loft([[-.1, .17, .14, .14], [-.3, .2, .168, .176], [-.52, .222, .19, .2]], folds(7, .03)), MAT.mail, 0, 0, 0, sk); }
    else if (tier === 0) mesh(loft([[0, .147, .113, .104], [-.12, .18, .146, .146], [-.27, .208, .172, .182], [-.36, .22, .184, .196]], { seg: 110, sub: 4, f: (a, v) => (1 + Math.abs(Math.sin(a * 13)) * .035) * (1 + v * Math.sin(a * 5 + 1) * .035) }), cloth, 0, 0, 0, sk);
    else mesh(loft([[-.1, .165, .135, .13], [-.28, .195, .162, .168], [-.42, .214, .178, .192]], folds(8, .04)), MAT.mail, 0, 0, 0, sk);
    if (tier < 2) { mesh(loft([[.02, .158, .124, .115], [-.022, .16, .126, .118]], { seg: 36, sub: 1, roll: .002 }), MAT.leatherD, 0, 0, 0, sk); const bk = mesh(new T3.TorusGeometry(.021, .0036, 6, 4).rotateZ(.785), MAT.brass, .01, 0, -.129, sk); bk.rotation.y = .05; mesh(new T3.BoxGeometry(.03, .17, .004), MAT.leatherD, .035, -.09, -.138, sk).rotation.set(.18, 0, .06); }
    else mesh(loft([[-.165, .205, .172, .172], [-.195, .208, .175, .175]], { seg: 36, sub: 1, roll: .002 }), MAT.leatherD, 0, 0, 0, sk);
    mesh(loft([[0, .034, .022], [-.05, .042, .03], [-.095, .036, .026], [-.105, .01, .01]], { seg: 16, sub: 3 }), MAT.leather, .15, tier === 2 ? -.17 : -.02, -.09, sk).rotation.y = -.9; { const d = new T3.Group(); mesh(cyl(.011, .006, .2, 8), MAT.leatherD, 0, -.1, 0, d); mesh(cyl(.0085, .0085, .09, 8), MAT.wood, 0, .05, 0, d); mesh(cyl(.021, .021, .006, 12), S, 0, .005, 0, d); mesh(cyl(.021, .021, .006, 12), S, 0, .095, 0, d); d.position.set(.175, tier === 2 ? -.16 : -.01, .02); d.rotation.set(.25, 0, .18); sk.add(d); }
    this.head = new T3.Group(); this.head.position.set(0, .635, -.01); const hm = buildHelm(helm, S, A, tier); this.head.add(hm); T.add(this.head);
    if (spec.dark) { const cl = this.cloak = mesh(loft([[0, .2, .1, .13], [-.25, .23, .1, .17], [-.6, .27, .1, .22], [-1.05, .33, .1, .27]], { seg: 90, sub: 5, arc: [1.75, 4.53], f: (a, v) => 1 + v * Math.sin(a * 13) * .06 }), fabric('#15100f', { mud: 1 }), 0, .43, .01, T); }
    this.sho = [new V3(.205, .39, 0), new V3(-.205, .39, 0)]; this.pads = [];
    for (const s of [1, -1]) { const p = new T3.Group(); p.position.set(s * .2, .4, 0); p.rotation.z = s * .42; T.add(p); if (tier === 2) { mesh(loft([[.062, .012, .014], [.055, .052, .058], [.03, .082, .09], [-.01, .097, .106], [-.045, .096, .106]], { seg: 36, roll: .003, ridge: .005 }), S, 0, 0, 0, p); for (let i = 0; i < 3; i++) mesh(loft([[-.03 - i * .032, .094 - i * .006, .103 - i * .006], [-.07 - i * .032, .092 - i * .007, .1 - i * .007]], { seg: 32, sub: 1, roll: .0025 }), S, 0, 0, 0, p); mesh(sph(.047, 18, 10).scale(1, 1, .22), S, -s * .035, -.055, -.112, p); } else mesh(loft([[.055, .01, .012], [.045, .05, .058], [.01, .076, .083], [-.05, .074, .08], [-.09, .066, .07]], { seg: 28, f: tier ? null : a => 1 + Math.abs(Math.sin(a * 7)) * .04 }), tier ? MAT.mail : cloth, 0, 0, 0, p); }
    this.arm = [armPair(tier, S, cloth), armPair(tier, S, cloth)]; this.arm[1].A.scale.x = this.arm[1].B.scale.x = 1; this.arm.forEach(a => R.add(a.A, a.B));
    this.leg = [0, 1].map(k => { const a = new T3.Group(), b = new T3.Group(), f = new T3.Group(), hose = tier ? MAT.mail : fabric(muted(A.b, .5, .2)), w = { seg: 26, f: (q, v) => 1 + Math.sin(v * 24 + q * 2) * .014 + Math.sin(q * 4 + v * 7) * .018 };
      mesh(loft([[.05, .086, .09], [-.06, .09, .096], [-.2, .079, .085], [-.34, .062, .068], [-.45, .056, .06]], w), hose, 0, 0, 0, a); mesh(loft([[.02, .056, .06], [-.06, .052, .054, .06], [-.15, .056, .05, .076], [-.27, .045, .042, .054], [-.4, .035, .036, .04]], w), hose, 0, 0, 0, b);
      if (tier === 2) { mesh(loft([[-.07, .097, .103, .095], [-.2, .09, .096, .088], [-.33, .073, .078, .072], [-.385, .069, .075, .068]], { ...PLATE, ridge: .009 }), S, 0, 0, 0, a); mesh(loft([[-.055, .061, .063, .069], [-.14, .064, .061, .083], [-.26, .053, .053, .062], [-.38, .043, .046, .049]], { ...PLATE, ridge: .01 }), S, 0, 0, 0, b); }
      if (tier) { mesh(loft([[.075, .062, .068], [.035, .07, .083], [0, .072, .092], [-.035, .068, .08], [-.075, .06, .064]], { ...PLATE, ridge: .012, ...(tier === 1 ? { arc: [-1.7, 1.7] } : {}) }), S, 0, 0, 0, b); mesh(sph(.046, 16, 10).scale(.2, 1, 1.1), S, k ? -.073 : .073, 0, .008, b); }
      else { mesh(loft([[-.1, .062, .058, .08], [-.17, .061, .055, .078], [-.28, .05, .048, .058], [-.4, .046, .048, .05]], { seg: 24, roll: .004, f: (q, v) => 1 + Math.sin(v * 22 + q) * .02 }), MAT.leather, 0, 0, 0, b); mesh(loft([[-.095, .066, .061, .084], [-.13, .066, .061, .084]], { seg: 22, sub: 2 }), MAT.leatherD, 0, 0, 0, b); }
      const fm = tier === 2 ? S : MAT.leather, sb = loft([[.06, .036, .036], [.02, .041, .045, .04], [-.02, .044, .045, .04, -.005], [-.07, .046, .038, .04, -.018], [-.12, .042, .024, .04, -.03], [-.175, .025, .012, .036, -.036], [-.2, .004, .003, .02, -.04]].map(q => [q[0], q[1], q[2], q[3], q[4]]), { seg: 20, sub: 3, f: tier === 2 ? (q, v) => 1 + (v * 9 % 1) * .035 : null }); // podél chodidla
      sb.rotateX(Math.PI / 2); { const P = sb.attributes.position; for (let i = 0; i < P.count; i++) P.setY(i, Math.max(P.getY(i) * 1 - .035, -.083)); sb.computeVertexNormals(); } mesh(sb, fm, 0, 0, 0, f); mesh(loft([[.045, .043, .046], [-.03, .047, .05], [-.082, .044, .05]], { seg: 18, sub: 2 }), fm, 0, 0, 0, f); R.add(a, b, f); return { a, b, f, foot: new V3() }; });
    this.weapon = buildWeapon(weapon); R.add(this.weapon); const f1 = fist(tier, S); this.weapon.add(f1);
    this.W = WEAPONS[weapon]; if (this.weapon.userData.off) { const f2 = fist(tier, S); f2.position.y = this.weapon.userData.off; this.weapon.add(f2); }
    if (this.W.type === 'one') { this.shield = buildShield(A); R.add(this.shield); }
    this.arm.forEach(a => { bake(a.A); bake(a.B); }); this.leg.forEach(l => { bake(l.a); bake(l.b); bake(l.f); }); bake(this.weapon); this.shield && bake(this.shield); bake(this.head); bake(sk); bake(T, [this.head, this.cloak]);
    this.CH = new V3(0, 1.38, 0); this.phase = 0; this.tw = this.ln = this.drop = 0; this.im = [0, 0, 0]; this.iv = [0, 0, 0]; this.hd = [0, 0]; this.lunge = 0;
  }
  shove(x, z, y, k) { this.iv[0] += z * k; this.iv[1] += y * k; this.iv[2] -= x * k; } // náraz do těla: lokální směr a síla
  // p: poloha a natočení zbraně, sh: štít, m: {vx, vz (lokální rychlost), twist, lean, crouch, kick, dead}
  set(P, sh, m, dt) {
    const k = 1 - Math.exp(-14 * dt), R = this.root; this.tw += (m.twist - this.tw) * k; this.ln += (m.lean - this.ln) * k; this.drop += (m.crouch - this.drop) * k;
    for (let i = 0; i < 3; i++) { this.iv[i] += (-this.im[i] * 130 - this.iv[i] * 13) * dt; this.im[i] += this.iv[i] * dt; } this.lunge += ((m.step || 0) - this.lunge) * (1 - Math.exp(-13 * dt));
    const T0 = uTime.value + this.root.id, sx = Math.sin(T0 * .75) * .016, tired = m.tired || 0;
    const sp = Math.hypot(m.vx, m.vz), dead = m.dead || 0; this.phase += sp * dt * 3.4; const w = Math.min(1, sp / 1.2);
    const hip = .93 - .05 - this.drop - Math.abs(Math.sin(this.phase)) * .02 * w - (dead ? Math.min(.36, dead * 1.1) : 0), br = Math.sin(T0 * (1.7 + tired * 2.2)) * (.007 + tired * .022), roll = Math.sin(this.phase) * .035 * w;
    const T = this.torso; T.position.set(sx + Math.sin(this.phase) * .018 * w, hip + .06 + br * .3, -this.lunge * .1); T.rotation.set(this.ln + br + this.im[0], this.tw + this.im[1], this.im[2] - sx * .8 + roll, 'YXZ'); this.skirt.position.set(T.position.x, hip + .065, T.position.z); this.skirt.rotation.set(this.ln * .3 + m.vz * .035 + Math.sin(this.phase * 2) * .02 * w, this.tw * .45, -m.vx * .04 + roll * -.6, 'YXZ'); this.hd[0] += (this.im[0] - this.hd[0]) * (1 - Math.exp(-7 * dt)); this.hd[1] += (this.tw + this.im[1] - this.hd[1]) * (1 - Math.exp(-9 * dt)); this.head.rotation.set(-this.ln * .8 - br * .7 - this.hd[0] * 1.5, -this.hd[1] * .85, -this.im[2] * 1.3 - roll, 'YXZ'); if (this.cloak) { this.cloak.rotation.x = -this.ln * .8 - clamp(m.vz, -2, 0) * .12 + Math.sin(T0 * 1.3) * .02; }
    const low = hip - .88; // hrudník klesá s pokrčením
    this.weapon.position.copy(P.p).add(this.CH); this.weapon.position.y += low; this.weapon.position.z += this.ln * .5 - this.lunge * .1; this.weapon.position.x += T.position.x + this.im[2] * -.3; this.weapon.position.y += br * .35; this.weapon.quaternion.copy(P.q); T.updateMatrix(); this.weapon.updateMatrix();
    if (this.shield) { this.shield.position.copy(sh.p).add(this.CH); this.shield.position.y += low; this.shield.position.z += this.ln * .5 - this.lunge * .1; this.shield.position.x += T.position.x; this.shield.quaternion.copy(sh.q); this.shield.updateMatrix(); }
    const s = _v1, h = _v2, pole = _v3;
    for (let i = 0; i < 2; i++) { s.copy(this.sho[i]).applyMatrix4(T.matrix); if (i === 0) h.set(0, 0, .06).applyMatrix4(this.weapon.matrix); else if (this.shield) h.set(.03, -.02, .06).applyMatrix4(this.shield.matrix); else h.set(0, this.weapon.userData.off || -.12, .06).applyMatrix4(this.weapon.matrix); pole.set(i ? -.65 : .65, -1, .35); ik2(this.arm[i].A, this.arm[i].B, s, h, pole, .3, .28); }
    const dx = sp > .05 ? m.vx / sp : 0, dz = sp > .05 ? m.vz / sp : 0;
    this.leg.forEach((L, i) => { const sd = i ? -1 : 1, ph = this.phase + i * Math.PI, sw = Math.sin(ph) * .23 * w, lift = Math.max(0, Math.cos(ph)) * .11 * w; const f = L.foot; f.set(sd * .15 + dx * sw, .085 + lift, (i ? -.17 : .19) * (1 - w * .5) + dz * sw - (i === 0 ? 0 : this.lunge * .42)); if (i === 1) f.y += Math.sin(Math.min(1, this.lunge) * 3.14) * .05;
      if (i === 0 && m.kick) { f.x = lerp(f.x, .04, m.kick); f.y = lerp(f.y, .78, m.kick); f.z = lerp(f.z, -.8, m.kick); }
      s.set(sd * .095 + T.position.x, hip, T.position.z); h.copy(f); pole.set(sd * .22, .1, -1); ik2(L.a, L.b, s, h, pole, .445, .43); L.f.position.copy(f); L.f.rotation.set(lift * 2.4 + (i === 0 && m.kick ? m.kick * 1.3 : 0), -sd * .28 - (i ? 0 : .25), 0, 'YXZ'); });
    if (dead) { const t = clamp((dead - .34) / .72, 0, 1), bn = clamp((dead - 1.06) / .3, 0, 1), e = t * t * (1 - .035 * Math.sin(bn * 3.14)); R.rotation.z = e * .16 * (m.back ? 1 : -1); R.rotation.x = e * 1.5 * (m.back ? 1 : -1); R.position.y = e * .13 + (t >= 1 ? 0 : Math.sin(t * 3.14) * .03); }
  }
}
const _v1 = new V3(), _v2 = new V3(), _v3 = new V3();

class FPRig { // ruce a zbraň v pohledu první osoby
  constructor(spec) {
    const R = this.root = new T3.Group(), S = MAT.steel, tier = spec.armor, cloth = gambeson(spec.arms.a); this.arm = [armPair(tier, S, cloth), armPair(tier, S, cloth)]; this.arm.forEach(a => { a.A.visible = false; R.add(a.A, a.B); a.B.children.forEach(m => m.scale.set(m.scale.x * .8, m.scale.y, m.scale.z * .8)); });
    this.weapon = buildWeapon(spec.weapon); this.weapon.add(fist(tier, S)); const o = this.weapon.userData.off; if (o) { const f = fist(tier, S); f.position.y = o; this.weapon.add(f); } R.add(this.weapon);
    if (WEAPONS[spec.weapon].type === 'one') { this.shield = buildShield(spec.arms); this.shield.scale.setScalar(.66); R.add(this.shield); }
    const b = this.boot = new T3.Group(); mesh(cyl(.07, .055, .5).rotateX(1.35), tier ? MAT.mail : MAT.leather, 0, -.06, .26, b); mesh(sph(.065, 14, 10).scale(.85, 1.9, .75), tier === 2 ? S : MAT.leather, 0, .05, 0, b); R.add(b);
    this.arm.forEach(a => bake(a.B)); bake(this.weapon); bake(b); this.shield && bake(this.shield);
    R.traverse(m => { m.castShadow = false; m.frustumCulled = false; }); this.off = new V3(-.04, -.06, -.17); this.sho = [new V3(.3, -.42, .1), new V3(-.3, -.42, .1)];
  }
  set(P, sh, m) {
    const w = this.weapon, s = this.shield; w.position.copy(P.p); if (m.br) w.position.y += m.br; w.quaternion.copy(P.q); w.updateMatrix(); if (s) { s.position.copy(sh.p).multiplyScalar(1); s.position.x = s.position.x * .8 - .13; s.position.y = s.position.y * .7 - .13; s.position.z -= .08; s.quaternion.copy(sh.q); s.updateMatrix(); }
    for (let i = 0; i < 2; i++) { if (i === 0) _v2.set(0, 0, .06).applyMatrix4(w.matrix); else if (s) _v2.set(.03, -.02, .08).applyMatrix4(s.matrix); else _v2.set(0, w.userData.off || -.12, .06).applyMatrix4(w.matrix); _v3.set(i ? -.6 : .6, -1, .1); ik2(this.arm[i].A, this.arm[i].B, this.sho[i], _v2, _v3, .3, .28); }
    this.boot.visible = m.kick > .02; this.boot.position.set(.06, lerp(-1.1, -.32, m.kick), lerp(-.3, -1.05, m.kick));
  }
}

class Trail { // stopa čepele
  constructor(scene, color = '#ffffff') { this.n = 12; const g = this.g = new T3.BufferGeometry(), n = this.n; this.p = new Float32Array(n * 6); this.a = new Float32Array(n * 2); const ix = []; for (let i = 0; i < n - 1; i++) { const a = i * 2; ix.push(a, a + 1, a + 2, a + 2, a + 1, a + 3); } g.setIndex(ix); g.setAttribute('position', new T3.BufferAttribute(this.p, 3)); g.setAttribute('al', new T3.BufferAttribute(this.a, 1)); this.on = 0;
    this.m = new T3.Mesh(g, new T3.ShaderMaterial({ transparent: true, depthWrite: false, side: T3.DoubleSide, uniforms: { c: { value: new T3.Color(color) } }, vertexShader: 'attribute float al;varying float a;void main(){a=al;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'varying float a;uniform vec3 c;void main(){gl_FragColor=vec4(c,a);}' })); this.m.frustumCulled = false; scene.add(this.m); }
  update(w, active, dt) {
    this.on += ((active ? 1 : 0) - this.on) * Math.min(1, dt * 22); const { p, a, n } = this; p.copyWithin(6, 0, (n - 1) * 6); a.copyWithin(2, 0, (n - 1) * 2); _v1.set(0, w.userData.base, 0).applyMatrix4(w.matrixWorld).toArray(p, 0); _v1.set(0, w.userData.tip, 0).applyMatrix4(w.matrixWorld).toArray(p, 3);
    a[0] = .02 * this.on; a[1] = .42 * this.on; for (let i = 2; i < n * 2; i++) a[i] *= .8; this.g.attributes.position.needsUpdate = this.g.attributes.al.needsUpdate = true;
  }
}
