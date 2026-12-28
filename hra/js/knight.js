'use strict';
// Postavy: zbraně, rytíř s inverzní kinematikou, ruce hráče a pózy šermu.
// Prostor póz: počátek na hrudi, x vpravo, y nahoru, -z dopředu. Zbraň míří čepelí do +Y, ostřím do +X.

const std = (color, metalness, roughness, o) => new T3.MeshStandardMaterial(Object.assign({ color, metalness, roughness }, o));
const MAT = {
  steel: std('#c9ced6', 1, .3), steelD: std('#8b9098', 1, .42), black: std('#3b3d44', 1, .34), blade: std('#e6eaf0', 1, .16, { flatShading: true }),
  brass: std('#d9a441', 1, .3), leather: std('#4a2d1a', 0, .75), leatherD: std('#2b1b12', 0, .8), wood: std('#7a5532', 0, .7),
  mail: std('#b4b9c1', .85, .5, { map: TEX.mail, bumpMap: TEX.mail, bumpScale: 2 }), skin: std('#d9a07a', 0, .7), hole: std('#050506', 0, 1, { envMapIntensity: 0 })
};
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
  const g = new T3.Group(), f = mesh(shieldGeo(.56, .74), std('#fff', .05, .5, { map: armsTex(A), side: T3.DoubleSide }), 0, 0, 0, g);
  const b = mesh(shieldGeo(.55, .73), std('#6b4a2c', 0, .85, { map: TEX.wood, side: T3.DoubleSide }), 0, 0, .012, g); b.castShadow = false;
  mesh(new T3.BoxGeometry(.3, .035, .012), MAT.leather, 0, .06, .04, g); mesh(new T3.BoxGeometry(.3, .035, .012), MAT.leather, 0, -.1, .04, g);
  mesh(sph(.05, 14, 8).scale(1, 1, .6), MAT.steelD, 0, .02, -.065, g); return g;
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
function gambeson(c) { return std(c, 0, .95, { map: TEX.quilt, bumpMap: TEX.quilt, bumpScale: 3 }); }
function armPair(tier, S, cloth) {
  const A = new T3.Group(), B = new T3.Group(), sl = tier ? MAT.mail : cloth;
  mesh(cyl(.062, .05, .3), sl, 0, -.14, 0, A); mesh(cyl(.05, .037, .27), sl, 0, -.13, 0, B); mesh(sph(.053), sl, 0, 0, 0, B);
  if (tier === 2) { mesh(lathe([[.052, -.27], [.066, -.2], [.066, -.1]], 16), S, 0, 0, 0, A); mesh(lathe([[.044, -.255], [.06, -.12], [.058, -.04]], 16), S, 0, 0, 0, B); mesh(sph(.066).scale(1, .85, 1.1), S, 0, 0, 0, B); mesh(new T3.TorusGeometry(.054, .006, 6, 18).rotateX(Math.PI / 2), MAT.brass, 0, -.235, 0, B); }
  if (tier === 1) mesh(cyl(.056, .045, .17), MAT.leather, 0, -.15, 0, B);
  return { A, B };
}
function fist(tier, S) {
  const g = new T3.Group(), m = tier ? S : MAT.leather; mesh(new T3.BoxGeometry(.072, .092, .085, 3, 3, 3), m, 0, 0, .008, g).scale.set(1, 1, 1);
  for (let i = 0; i < 4; i++) mesh(sph(.0165, 8, 6).scale(1, .75, 1.5), m, -.02, .034 - i * .0225, -.038, g); if (tier) mesh(cyl(.044, .058, .075, 14).rotateX(-Math.PI / 2), S, 0, 0, .075, g); return g;
}
function buildHelm(kind, S, A, tier) {
  const h = new T3.Group();
  if (kind === 'kettle') {
    mesh(sph(.103, 20, 16).scale(.92, 1.12, 1), MAT.skin, 0, .02, 0, h); mesh(new T3.ConeGeometry(.018, .045, 6).rotateX(-.4), MAT.skin, 0, .012, -.108, h);
    for (const s of [-1, 1]) { mesh(sph(.0135, 8, 8), std('#f4efe6', 0, .3), s * .036, .038, -.09, h); mesh(sph(.0075, 8, 8), MAT.hole, s * .036, .038, -.101, h); mesh(new T3.BoxGeometry(.034, .008, .012), std('#3a2415', 0, 1), s * .036, .06, -.096, h).rotation.z = s * .14; }
    mesh(sph(.074, 14, 10).scale(1, .8, .8), std('#4b2f1b', 0, 1), 0, -.055, -.045, h); mesh(new T3.BoxGeometry(.045, .008, .01), std('#8c4a3a', 0, 1), 0, -.03, -.1, h);
    mesh(sph(.122, 20, 14, 0, 6.3, 0, 2.2).scale(1, 1.05, 1), tier ? MAT.mail : MAT.leather, 0, .012, .026, h);
    mesh(lathe([[.2, .072], [.205, .08], [.128, .1], [.122, .14], [.095, .2], [.045, .235], [0, .245]], 28), S, 0, 0, 0, h); mesh(new T3.TorusGeometry(.126, .006, 6, 26).rotateX(Math.PI / 2), MAT.brass, 0, .108, 0, h);
  } else if (kind === 'great') {
    mesh(lathe([[.128, -.15], [.134, -.06], [.14, .05], [.128, .14], [.075, .19], [0, .205]], 28).scale(1, 1, 1.12), S, 0, 0, 0, h);
    for (const s of [-1, 1]) mesh(new T3.BoxGeometry(.088, .013, .03), MAT.hole, s * .056, .045, -.137, h).rotation.y = -s * .36;
    mesh(new T3.BoxGeometry(.024, .27, .014), MAT.brass, 0, .02, -.155, h); mesh(new T3.BoxGeometry(.2, .02, .012), MAT.brass, 0, .068, -.146, h).scale.x = .6;
    for (let i = 0; i < 9; i++) mesh(cyl(.0055, .0055, .02, 6).rotateX(Math.PI / 2), MAT.hole, .035 + (i % 3) * .021, -.035 - (i / 3 | 0) * .025, -.142 + (i % 3) * .011, h);
  } else { // hundsgugel
    mesh(lathe([[.13, -.09], [.136, 0], [.132, .08], [.105, .165], [.05, .235], [0, .262]], 28).scale(1, 1, 1.14), S, 0, 0, .012, h);
    const v = new T3.Group(); h.add(v); mesh(lathe([[.004, .2], [.03, .182], [.075, .1], [.118, .03], [.13, 0]], 24).rotateX(-Math.PI / 2).scale(.98, .95, .88), S, 0, -.012, -.075, v); v.rotation.x = -.06;
    for (const s of [-1, 1]) { mesh(new T3.BoxGeometry(.07, .011, .03), MAT.hole, s * .048, .052, -.143, h).rotation.set(.5, -s * .42, 0); for (let i = 0; i < 5; i++) mesh(sph(.0055, 6, 5), MAT.hole, s * (.034 + (i % 2) * .018), -.035 - (i % 3) * .014, -.2 + (i % 2) * .03 + (i / 2 | 0) * .012, h); mesh(cyl(.02, .02, .02, 12).rotateZ(1.57), MAT.brass, s * .137, .035, .005, h); }
    if (kind === 'horned') for (const s of [-1, 1]) { const c = new T3.CatmullRomCurve3([[.1, .13, 0], [.2, .17, 0], [.27, .28, -.02], [.25, .4, -.05]].map(p => new V3(p[0] * s, p[1], p[2]))); const t = new T3.TubeGeometry(c, 18, .03, 10); const P = t.attributes.position; for (let i = 0; i <= 18; i++) { const o = c.getPoint(i / 18), k = 1 - i / 18 * .93; for (let j = 0; j <= 10; j++) { const n = i * 11 + j; P.setXYZ(n, lerp(o.x, P.getX(n), k), lerp(o.y, P.getY(n), k), lerp(o.z, P.getZ(n), k)); } } t.computeVertexNormals(); mesh(t, std('#d9cdb2', 0, .45), 0, 0, 0, h); }
    else { const pm = std(A.c, 0, 1); for (let i = 0; i < 9; i++) mesh(sph(.036 - i * .0022, 8, 6).scale(.7, 1.25, 1.1), pm, 0, .275 + Math.sin(i / 8 * 2.4) * .075, .01 + i * .034, h).rotation.x = -i * .2; }
  }
  if (kind !== 'kettle') mesh(lathe([[.2, -.2], [.165, -.13], [.132, -.06], [.128, 0]], 22), MAT.mail, 0, 0, .012, h);
  else mesh(lathe([[.17, -.17], [.1, -.1], [.09, -.05]], 18), tier ? MAT.mail : gambeson(A.b), 0, 0, .01, h);
  return h;
}

class Knight {
  constructor(spec) {
    const { arms: A, armor: tier, helm, weapon } = spec, S = spec.dark ? MAT.black : MAT.steel; this.tier = tier;
    const R = this.root = new T3.Group(), cloth = gambeson(A.a), T = this.torso = new T3.Group(); R.add(T); // T má počátek v pase
    const front = armsTex(A), surf = std('#fff', 0, .9, { map: front, side: T3.DoubleSide });
    const body = [[.15, -.02], [.142, .04], [.168, .16], [.19, .28], [.186, .38], [.15, .46], [.08, .5]];
    const wrapUV = (g, reps) => { const u = g.attributes.uv; for (let i = 0; i < u.count; i++) u.setX(i, u.getX(i) * reps); return g; };
    if (tier === 2) {
      const bp = [[.152, 0], [.15, .05], [.185, .15], [.205, .27], [.192, .38], [.15, .455], [.09, .49]]; mesh(lathe(bp, 28).scale(1, 1, .82), S, 0, 0, 0, T);
      mesh(new T3.BoxGeometry(.012, .4, .02), S, 0, .22, -.158, T).rotation.x = -.08; for (let i = 0; i < 4; i++) mesh(lathe([[.158 + i * .017, 0], [.178 + i * .017, -.062]], 26).scale(1, 1, .84), S, 0, .015 - i * .048, 0, T);
      const sash = mesh(new T3.TorusGeometry(.182, .02, 6, 30).scale(1, 1.3, .84), std(A.a, 0, .9), 0, .23, 0, T); sash.rotation.set(0, 0, .75);
    } else {
      mesh(wrapUV(lathe(body, 26, 0).rotateY(Math.PI).scale(1, 1, .78), tier ? 2 : 1), tier ? surf : cloth, 0, 0, 0, T).rotation.y = tier ? Math.PI / 2 : 0;
      if (!tier) for (let i = 0; i < 6; i++) mesh(sph(.011, 8, 6), MAT.brass, 0, .05 + i * .066, -.118 - Math.sin(i / 5 * 2.6) * .032, T);
    }
    // suknice
    const sk = this.skirt = new T3.Group(); R.add(sk); mesh(wrapUV(lathe([[.152, 0], [.185, -.12], [.222, -.27], [.25, tier === 2 ? -.3 : -.42]], 26).rotateY(Math.PI / 2 * (tier ? 1 : 0)).scale(1, 1, .84), tier ? 2 : 1), tier === 0 ? cloth : tier === 1 ? surf : MAT.mail, 0, 0, 0, sk);
    if (tier) mesh(lathe([[.2, -.2], [.262, -.47]], 24).scale(1, 1, .84), MAT.mail, 0, 0, 0, sk).visible = tier === 1;
    mesh(cyl(.168, .17, .045, 26).scale(1, 1, .82), MAT.leatherD, 0, 0, 0, sk); mesh(new T3.BoxGeometry(.06, .05, .018), MAT.brass, 0, 0, -.142, sk);
    mesh(new T3.BoxGeometry(.07, .09, .05), MAT.leather, .15, -.07, -.06, sk);
    this.head = buildHelm(helm, S, A, tier); this.head.position.set(0, .635, -.01); T.add(this.head);
    this.sho = [new V3(.215, .4, 0), new V3(-.215, .4, 0)]; this.pads = [];
    for (const s of [1, -1]) { const p = new T3.Group(); p.position.set(s * .222, .412, 0); p.rotation.z = -s * .5; T.add(p); if (tier === 2) { mesh(sph(.103, 18, 10, 0, 6.3, 0, 1.75), S, 0, -.015, 0, p); mesh(lathe([[.1, 0], [.09, -.06]], 18), S, 0, -.03, 0, p); mesh(new T3.TorusGeometry(.1, .006, 6, 22).rotateX(1.57), MAT.brass, 0, -.03, 0, p); } else mesh(sph(.088, 14, 10), tier ? MAT.mail : cloth, 0, -.02, 0, p); }
    this.arm = [armPair(tier, S, cloth), armPair(tier, S, cloth)]; this.arm.forEach(a => R.add(a.A, a.B));
    this.leg = [0, 1].map(() => { const a = new T3.Group(), b = new T3.Group(), f = new T3.Group(), hose = tier ? MAT.mail : std(A.b, 0, .95);
      mesh(cyl(.088, .062, .46), hose, 0, -.22, 0, a); mesh(cyl(.06, .044, .44), hose, 0, -.21, 0, b); mesh(sph(.064), hose, 0, 0, 0, b);
      if (tier === 2) { mesh(lathe([[.068, -.42], [.086, -.25], [.094, -.08]], 18), S, 0, 0, 0, a); mesh(lathe([[.05, -.42], [.07, -.18], [.062, -.05]], 18), S, 0, 0, 0, b); }
      if (tier) mesh(sph(.074).scale(1, .9, 1.1), S, 0, 0, 0, b); else mesh(cyl(.066, .052, .24), MAT.leather, 0, -.3, 0, b);
      const fm = tier === 2 ? S : MAT.leather; mesh(sph(.06, 14, 10).scale(.85, .75, 2), fm, 0, -.045, -.062, f); mesh(sph(.054).scale(.95, 1.05, 1.05), fm, 0, -.018, .012, f); R.add(a, b, f); return { a, b, f, foot: new V3() }; });
    this.weapon = buildWeapon(weapon); R.add(this.weapon); const f1 = fist(tier, S); this.weapon.add(f1);
    this.W = WEAPONS[weapon]; if (this.weapon.userData.off) { const f2 = fist(tier, S); f2.position.y = this.weapon.userData.off; this.weapon.add(f2); }
    if (this.W.type === 'one') { this.shield = buildShield(A); R.add(this.shield); }
    this.CH = new V3(0, 1.38, 0); this.phase = 0; this.tw = this.ln = this.drop = 0; this.H = [new V3(), new V3()]; this.fall = 0;
  }
  // p: poloha a natočení zbraně, sh: štít, m: {vx, vz (lokální rychlost), twist, lean, crouch, kick, dead}
  set(P, sh, m, dt) {
    const k = 1 - Math.exp(-14 * dt), R = this.root; this.tw += (m.twist - this.tw) * k; this.ln += (m.lean - this.ln) * k; this.drop += (m.crouch - this.drop) * k;
    const sp = Math.hypot(m.vx, m.vz), dead = m.dead || 0; this.phase += sp * dt * 3.4; const w = Math.min(1, sp / 1.2);
    const hip = .93 - .05 - this.drop - Math.abs(Math.sin(this.phase)) * .02 * w - (dead ? Math.min(.36, dead * 1.1) : 0), br = Math.sin(uTime.value * 1.9 + this.root.id) * .004;
    const T = this.torso; T.position.set(0, hip + .06, 0); T.rotation.set(this.ln + br, this.tw, 0, 'YXZ'); this.skirt.position.set(0, hip + .065, 0); this.skirt.rotation.set(this.ln * .3, this.tw * .45, 0, 'YXZ'); this.head.rotation.set(-this.ln * .8, -this.tw * .85, 0, 'YXZ');
    const low = hip - .88; // hrudník klesá s pokrčením
    this.weapon.position.copy(P.p).add(this.CH); this.weapon.position.y += low; this.weapon.position.z += this.ln * .5; this.weapon.quaternion.copy(P.q); T.updateMatrix(); this.weapon.updateMatrix();
    if (this.shield) { this.shield.position.copy(sh.p).add(this.CH); this.shield.position.y += low; this.shield.position.z += this.ln * .5; this.shield.quaternion.copy(sh.q); this.shield.updateMatrix(); }
    const s = _v1, h = _v2, pole = _v3;
    for (let i = 0; i < 2; i++) { s.copy(this.sho[i]).applyMatrix4(T.matrix); if (i === 0) h.set(0, 0, .06).applyMatrix4(this.weapon.matrix); else if (this.shield) h.set(.03, -.02, .06).applyMatrix4(this.shield.matrix); else h.set(0, this.weapon.userData.off || -.12, .06).applyMatrix4(this.weapon.matrix); pole.set(i ? -.65 : .65, -1, .35); ik2(this.arm[i].A, this.arm[i].B, s, h, pole, .3, .28); }
    const dx = sp > .05 ? m.vx / sp : 0, dz = sp > .05 ? m.vz / sp : 0;
    this.leg.forEach((L, i) => { const sd = i ? -1 : 1, ph = this.phase + i * Math.PI, sw = Math.sin(ph) * .23 * w, lift = Math.max(0, Math.cos(ph)) * .11 * w; const f = L.foot; f.set(sd * .15 + dx * sw, .085 + lift, (i ? -.17 : .19) * (1 - w * .5) + dz * sw);
      if (i === 0 && m.kick) { f.x = lerp(f.x, .04, m.kick); f.y = lerp(f.y, .78, m.kick); f.z = lerp(f.z, -.8, m.kick); }
      s.set(sd * .095, hip, 0); h.copy(f); pole.set(sd * .22, .1, -1); ik2(L.a, L.b, s, h, pole, .445, .43); L.f.position.copy(f); L.f.rotation.set(lift * 2.4 + (i === 0 && m.kick ? m.kick * 1.3 : 0), -sd * .28 - (i ? 0 : .25), 0, 'YXZ'); });
    if (dead) { const t = clamp((dead - .28) / .62, 0, 1), e = t * t; R.rotation.x = e * 1.5 * (m.back ? 1 : -1); R.position.y = e * .13 + (t >= 1 ? 0 : Math.sin(t * 3.14) * .03); }
  }
}
const _v1 = new V3(), _v2 = new V3(), _v3 = new V3();

class FPRig { // ruce a zbraň v pohledu první osoby
  constructor(spec) {
    const R = this.root = new T3.Group(), S = MAT.steel, tier = spec.armor, cloth = gambeson(spec.arms.a); this.arm = [armPair(tier, S, cloth), armPair(tier, S, cloth)]; this.arm.forEach(a => { a.A.visible = false; R.add(a.A, a.B); a.B.children.forEach(m => m.scale.set(m.scale.x * .8, m.scale.y, m.scale.z * .8)); });
    this.weapon = buildWeapon(spec.weapon); this.weapon.add(fist(tier, S)); const o = this.weapon.userData.off; if (o) { const f = fist(tier, S); f.position.y = o; this.weapon.add(f); } R.add(this.weapon);
    if (WEAPONS[spec.weapon].type === 'one') { this.shield = buildShield(spec.arms); this.shield.scale.setScalar(.66); R.add(this.shield); }
    const b = this.boot = new T3.Group(); mesh(cyl(.07, .055, .5).rotateX(1.35), tier ? MAT.mail : MAT.leather, 0, -.06, .26, b); mesh(sph(.065, 14, 10).scale(.85, 1.9, .75), tier === 2 ? S : MAT.leather, 0, .05, 0, b); R.add(b);
    R.traverse(m => { m.castShadow = false; m.frustumCulled = false; }); this.off = new V3(-.04, -.06, -.17); this.sho = [new V3(.3, -.42, .1), new V3(-.3, -.42, .1)];
  }
  set(P, sh, m) {
    const w = this.weapon, s = this.shield; w.position.copy(P.p); w.quaternion.copy(P.q); w.updateMatrix(); if (s) { s.position.copy(sh.p).multiplyScalar(1); s.position.x = s.position.x * .8 - .13; s.position.y = s.position.y * .7 - .13; s.position.z -= .08; s.quaternion.copy(sh.q); s.updateMatrix(); }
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
