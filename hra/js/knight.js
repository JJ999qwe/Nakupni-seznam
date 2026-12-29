'use strict';
// Postavy: zbraně, rytíř s inverzní kinematikou, ruce hráče a pózy šermu.
// Prostor póz: počátek na hrudi, x vpravo, y nahoru, -z dopředu. Zbraň míří čepelí do +Y, ostřím do +X.

const DS = { side: T3.DoubleSide };
const MAT = {
  steel: worn(std('#8d8f91', 1, .36, DS), { rust: .34, mud: .5, dent: .0011, s: 'ocel' }), steelD: worn(std('#66676a', 1, .46, DS), { rust: .42, mud: .45, dent: .001, s: 'ocel' }), black: worn(std('#26272a', 1, .42, DS), { rust: .24, mud: .5, dent: .0011, s: 'ocel' }),
  blade: worn(std('#cdd0d2', 1, .22, { flatShading: true }), { rust: .06, mud: 0, dent: .0001, s: 'ocel', pol: 1 }), brass: worn(std('#8a6d3a', 1, .42), { rust: .25, mud: 0, s: 'ocel' }),
  leather: worn(std('#3d2617', 0, .72, DS), { mud: .55, dent: .0014, grime: .8, s: 'kuze' }), leatherD: worn(std('#1f150e', 0, .78, DS), { mud: .4, grime: .7, s: 'kuze' }), wood: worn(std('#5a4129', 0, .72), { mud: 0, grime: .7, s: 'nasada' }),
  mail: worn(std('#8b8d90', .9, .5, { map: TEX.mail, bumpMap: TEX.mail, bumpScale: 5, side: T3.DoubleSide }), { rust: .36, mud: .5, dent: .0008, s: 'krouzky' }), hole: std('#020202', 0, 1, { envMapIntensity: 0 })
};
const matCache = {}; // stejná látka = jeden materiál
const fabric = (c, o = {}) => matCache[c + JSON.stringify(o)] ||= worn(std(c, 0, .97, { bumpMap: TEX.weave, bumpScale: 1.2, side: T3.DoubleSide }), { mud: .72, grime: .85, dent: .0016, s: 'latka', ...o });
const muted = (c, s = .55, l = .62) => { const k = new T3.Color(c), h = {}; k.getHSL(h); return '#' + k.setHSL(h.h, h.s * s, clamp(h.l * l, .04, .5)).getHexString(); };
const gambeson = c => fabric(muted(c, .7, .66));
const RING = .088; // velikost výřezu kroužkového pletiva v metrech
const mesh = (g, m, x = 0, y = 0, z = 0, p) => { if (m === MAT.mail) loftUV(g, RING); const o = new T3.Mesh(g, m); o.position.set(x, y, z); o.castShadow = true; o.receiveShadow = true; p && p.add(o); return o; };
const lathe = (pts, n = 20, a = 0, l = 6.2832) => new T3.LatheGeometry(pts.map(p => new T3.Vector2(p[0], p[1])), n, a, l);
const cyl = (a, b, h, n = 12) => new T3.CylinderGeometry(a, b, h, n);
const sph = (r, a = 16, b = 12) => new T3.SphereGeometry(r, a, b);

// ---- poškození: krev, promáčkliny a bláto se zapisují do vrcholů kolem místa zásahu ----
const Dmg = (() => {
  const inv = new T3.Matrix4(), q = new V3(), near = new V3();
  const each = (root, skip, f) => { for (const c of root.children) { if (skip.includes(c)) continue; if (c.isMesh && c.geometry.attributes.position && c.material.customProgramCacheKey?.().startsWith?.('worn')) f(c); each(c, skip, f); } };
  const local = (m, p, r) => { const g = m.geometry; g.boundingSphere || g.computeBoundingSphere(); q.copy(p).applyMatrix4(inv.copy(m.matrixWorld).invert()); return q.distanceTo(g.boundingSphere.center) < g.boundingSphere.radius + r; };
  return {
    // p: místo ve světě, o: {r, blood, dent, mud}; snap = nejdřív najde nejbližší bod povrchu
    add(root, p, o, skip = [], snap = .16) {
      let best = snap * snap, hit = false; if (snap) { each(root, skip, m => { if (!local(m, p, snap)) return; const a = m.geometry.attributes.position.array; for (let i = 0; i < a.length; i += 9) { const d = (a[i] - q.x) ** 2 + (a[i + 1] - q.y) ** 2 + (a[i + 2] - q.z) ** 2; if (d < best) { best = d; hit = true; near.set(a[i], a[i + 1], a[i + 2]).applyMatrix4(m.matrixWorld); } } }); if (!hit) return; p = near.clone(); }
      const r = o.r, r2 = r * r; each(root, skip, m => {
        if (!local(m, p, r)) return; let g = m.geometry; const a = g.attributes.position.array, n = a.length / 3; let D = g.attributes.dmg;
        if (!D) { if (m.morphTargetInfluences) { const c = new T3.BufferGeometry(); for (const k in g.attributes) c.setAttribute(k, g.attributes[k]); c.index = g.index; c.morphAttributes = g.morphAttributes; c.morphTargetsRelative = g.morphTargetsRelative; c.boundingSphere = g.boundingSphere; g = m.geometry = c; } D = new T3.BufferAttribute(new Uint8Array(n * 3), 3, true); g.setAttribute('dmg', D); }
        const d = D.array, B = (o.blood || 0) * 255, N = (o.dent || 0) * 255, M = (o.mud || 0) * 255; let any = false;
        for (let i = 0; i < n; i++) { const j = i * 3, x = a[j] - q.x, y = a[j + 1] - q.y, z = a[j + 2] - q.z, s = x * x + z * z + (y > 0 ? y * y : y * y * (B ? .3 : 1)); if (s > r2) continue; const k = 1 - s / r2, w = k * k * (3 - 2 * k); any = true; if (B) d[j] = Math.max(d[j], Math.min(185, d[j] * .75 + B * w)); if (N && x * x + y * y + z * z < r2 * .3) d[j + 1] = Math.min(255, d[j + 1] + N * (1 - (x * x + y * y + z * z) / (r2 * .3))); if (M) d[j + 2] = Math.min(255, d[j + 2] + M * w); }
        if (any) D.needsUpdate = true;
      });
    }
  };
})();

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
  } else if (kind === 'kladivo') {
    mesh(cyl(.0155, .0175, 1.12, 10), MAT.wood, 0, .23, 0, g); mesh(cyl(.0195, .0195, .42), MAT.leather, 0, -.1, 0, g); mesh(cyl(.021, .023, .05, 10), MAT.steelD, 0, -.33, 0, g); for (const s of [-1, 1]) mesh(new T3.BoxGeometry(.012, .34, .007), MAT.steelD, 0, .6, s * .0165, g);
    mesh(new T3.BoxGeometry(.056, .066, .05), MAT.steelD, 0, .82, 0, g); const f = mesh(cyl(.021, .029, .075, 8).rotateZ(-Math.PI / 2), MAT.steel, .062, .82, 0, g); mesh(cyl(.031, .031, .016, 8).rotateZ(Math.PI / 2), MAT.steel, .103, .82, 0, g); for (const [y, z] of [[1, 1], [1, -1], [-1, 1], [-1, -1]]) mesh(new T3.ConeGeometry(.0105, .022, 4).rotateZ(-Math.PI / 2), MAT.steel, .12, .82 + y * .013, z * .013, g);
    const s = new T3.Shape(); s.moveTo(0, .03); s.quadraticCurveTo(-.1, .035, -.165, -.05); s.quadraticCurveTo(-.09, -.012, 0, -.028); mesh(new T3.ExtrudeGeometry(s, { depth: .014, bevelEnabled: true, bevelThickness: .004, bevelSize: .004, bevelSegments: 1 }).translate(-.022, .82, -.007), MAT.steel, 0, 0, 0, g); mesh(new T3.ConeGeometry(.0165, .17, 4), MAT.blade, 0, .935, 0, g); Object.assign(u, { off: -.25, tip: 1, base: .7 });
  } else if (kind === 'sekera') {
    mesh(cyl(.0155, .018, 1.42, 10), MAT.wood, 0, .28, 0, g); mesh(cyl(.02, .023, .04, 10), MAT.steelD, 0, -.43, 0, g);
    const s = new T3.Shape(); s.moveTo(-.022, -.045); s.lineTo(.03, -.036); s.quadraticCurveTo(.1, -.055, .165, -.19); s.quadraticCurveTo(.235, 0, .172, .165); s.quadraticCurveTo(.1, .05, .03, .042); s.lineTo(-.022, .045);
    mesh(new T3.ExtrudeGeometry(s, { depth: .007, bevelEnabled: true, bevelThickness: .005, bevelSize: .006, bevelSegments: 1 }).translate(0, .87, -.0035), MAT.steel, 0, 0, 0, g); mesh(cyl(.026, .026, .1, 10), MAT.steelD, 0, .87, 0, g); mesh(new T3.BoxGeometry(.03, .05, .03), MAT.steelD, -.03, .87, 0, g); mesh(cyl(.0185, .0185, .16), MAT.leather, 0, -.02, 0, g); mesh(cyl(.0195, .0195, .16), MAT.leather, 0, -.3, 0, g); Object.assign(u, { off: -.3, tip: 1.02, base: .7 });
  } else {
    mesh(cyl(.0165, .0185, 2, 10), MAT.wood, 0, .22, 0, g);
    const s = new T3.Shape(); s.moveTo(.01, -.1); s.lineTo(.07, -.05); s.quadraticCurveTo(.16, -.12, .2, -.16); s.quadraticCurveTo(.265, .02, .2, .2); s.quadraticCurveTo(.13, .1, .07, .09); s.lineTo(.01, .13);
    mesh(new T3.ExtrudeGeometry(s, { depth: .008, bevelEnabled: true, bevelThickness: .005, bevelSize: .006, bevelSegments: 1 }).translate(0, 0, -.004), MAT.steel, 0, 1.08, 0, g);
    mesh(new T3.ConeGeometry(.03, .17, 4).scale(1, 1, .4).rotateZ(Math.PI / 2), MAT.steel, -.1, 1.1, 0, g); mesh(cyl(.027, .025, .28), MAT.steelD, 0, 1.1, 0, g); mesh(new T3.ConeGeometry(.026, .4, 4), MAT.blade, 0, 1.42, 0, g); Object.assign(u, { off: -.46, tip: 1.6, base: .95 });
  }
  return g;
}
function buildShield(A) {
  const g = new T3.Group(), f = mesh(shieldGeo(.56, .74), worn(std('#c4beb4', .05, .62, { map: armsTex(A), side: T3.DoubleSide }), { mud: .5, grime: .8, dent: .0012, s: 'drevo', r: 1.6 }), 0, 0, 0, g);
  const b = mesh(shieldGeo(.55, .73), worn(std('#8f8577', 0, .9, { map: TEX.wood, side: T3.DoubleSide }), { mud: .3, grime: .6, s: 'drevo', uv: 1 }), 0, 0, .012, g); b.castShadow = false;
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
  stun: { U: [[.3, -.46, -.26], [.5, -.72, -.5], [0, -.7, -1]] }, hurt: { U: [[.24, -.22, -.24], [.6, .6, -.4], [0, .3, -1]] }, dead: { U: [[.5, -.28, -.1], [.75, -.1, -.65], [0, 1, 0]] }, kick: { U: [[.26, -.1, -.24], [.5, .85, .1], [0, 0, -1]] }, rest: { U: [[.2, -.36, -.3], [-.12, .97, -.1], [0, 0, -1]] }, win: { U: [[.34, .5, -.06], [.12, 1, -.1], [0, 0, -1]] }, low: { U: [[.27, -.42, -.22], [.3, -.72, -.62], [0, -.6, .8]] }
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
  mesh(loft([[-.046, .008, .01], [-.041, .018, .023], [-.02, .0235, .031], [.018, .0235, .031], [.039, .019, .025], [.045, .008, .01]], { seg: 20, sub: 3, e: 2.7 }), MAT.leather, .02, 0, .025, g).rotation.y = .5;
  for (let i = 0; i < 4; i++) { const y = .033 - i * .0215, R = .031 - (i === 3 ? .003 : 0); [[.35, .022], [-.62, .02], [-1.62, .017]].forEach(([t, l], k) => { const a = t, x = Math.cos(a) * R, z = Math.sin(a) * R, f = mesh(cap(.0102 - k * .0008, l), k < 2 ? m : MAT.leather, x, y, z, g); f.rotation.set(Math.PI / 2, 0, 0); f.rotation.order = 'YXZ'; f.rotation.y = -a; }); if (pl) mesh(sph(.0088, 8, 6), S, Math.cos(-.1) * .044, y, Math.sin(-.1) * .044, g); }
  const th = mesh(cap(.0115, .03), m, -.018, .03, .024, g); th.rotation.set(.5, 0, -1.1);
  if (tier) { mesh(loft([[0, .05, .036, .03], [.05, .046, .036, .03], [.075, .034, .034]], { seg: 18, arc: [-1.7, 1.7], roll: .002 }).rotateX(Math.PI / 2).rotateZ(-Math.PI / 2), S, .018, 0, -.004, g); }
  return g;
}
const wreath = A => { const g = new T3.TorusGeometry(.128, .017, 10, 64), P = g.attributes.position, c = new Float32Array(P.count * 3), a = new T3.Color(muted(A.a, .7, .8)), b = new T3.Color(muted(A.b, .7, .7)); for (let i = 0; i < P.count; i++) { const t = Math.atan2(P.getY(i), P.getX(i)), r = Math.hypot(P.getX(i), P.getY(i)) - .128, w = Math.sin(t * 9 + Math.atan2(P.getZ(i), r)); const k = w > 0 ? a : b, q = 1 + Math.abs(w) * .16; P.setXYZ(i, Math.cos(t) * (.128 + r * q), Math.sin(t) * (.128 + r * q), P.getZ(i) * q); c.set([k.r, k.g, k.b], i * 3); } g.setAttribute('color', new T3.BufferAttribute(c, 3)); g.computeVertexNormals(); return mesh(g.rotateX(Math.PI / 2), worn(std('#fff', 0, .97, { vertexColors: true, bumpMap: TEX.weave }), { mud: 0, grime: .7, s: 'latka' })); };
function buildHelm(kind, S, A, tier) {
  const h = new T3.Group(), riv = (n, r, y, a0, a1, zk = 1, z0 = 0) => { for (let i = 0; i < n; i++) { const a = lerp(a0, a1, n > 1 ? i / (n - 1) : 0); mesh(sph(.0048, 7, 5), S, Math.sin(a) * r, y, -Math.cos(a) * r * zk + z0, h); } };
  if (kind === 'kettle') {
    mesh(loft([[-.1, .076, .05, .088, .012], [-.05, .084, .05, .101, .012], [.02, .088, .05, .107, .012], [.09, .09, .06, .107, .01]], { seg: 40, roll: .002, arc: [.98, 5.3] }), tier ? MAT.mail : MAT.leather, 0, 0, 0, h);
    mesh(loft([[-.2, .19, .135, .15], [-.15, .15, .115, .125], [-.115, .102, .095, .102], [-.092, .084, .05, .092, .01]], { seg: 36, f: (a, v) => 1 + Math.sin(a * 7) * .025 * (1 - v) }), tier ? MAT.mail : gambeson('#6b5a45'), 0, 0, .006, h);
    mesh(loft([[.064, .182, .19], [.082, .15, .16], [.099, .121, .135], [.13, .117, .13], [.175, .1, .112], [.215, .062, .07], [.235, .012, .014]], { seg: 44, ridge: .006, roll: .003 }), S, 0, 0, 0, h); riv(14, .1225, .112, 0, 5.83, 1.11);
    for (const s of [-1, 1]) mesh(new T3.TubeGeometry(new T3.CatmullRomCurve3([[.098, .08, -.045], [.08, .02, -.047], [.073, -.035, -.045], [.052, -.082, -.046], [0, -.104, -.052]].map(q => new V3(q[0] * s, q[1], q[2]))), 20, .0034, 6), MAT.leatherD, 0, 0, 0, h);
  } else if (kind === 'coif') { // prošívaná čepice pod přilbu
    const q = { seg: 60, roll: .003, f: a => 1 + Math.abs(Math.sin(a * 11)) * .035 }, c = fabric('#8c7c60', { mud: 0 }); mesh(loft([[-.095, .072, .05, .085, .012], [-.05, .084, .05, .1, .012], [0, .089, .05, .108, .012], [.062, .088, .09, .108, .008]], { ...q, arc: [.92, 5.36] }), c, 0, 0, 0, h); mesh(loft([[.056, .0885, .101, .108, .006], [.095, .083, .095, .102, .01], [.128, .058, .066, .074, .013], [.143, .02, .023, .027, .014], [.145, .002, .002, .002, .014]], q), c, 0, 0, 0, h);
    mesh(loft([[-.2, .19, .135, .15], [-.15, .15, .115, .125], [-.11, .1, .09, .1], [-.085, .082, .05, .09, .01]], { seg: 32, f: (a, v) => 1 + Math.sin(a * 7) * .03 * (1 - v) }), fabric('#5b3a26'), 0, 0, .006, h);
  } else if (kind === 'great') {
    mesh(loft([[-.165, .13, .165, .13], [-.08, .134, .162, .138], [.04, .136, .157, .142]], { seg: 44, ridge: .014, e: 2.2, roll: .003 }), S, 0, 0, 0, h); mesh(loft([[.052, .139, .162, .146], [.12, .132, .15, .138], [.172, .105, .116, .11], [.2, .05, .055, .05], [.205, .004, .004]], { seg: 44, e: 2.2, roll: .003 }), S, 0, 0, 0, h);
    for (const s of [-1, 1]) { mesh(new T3.BoxGeometry(.092, .0105, .03), MAT.hole, s * .06, .045, -.137, h).rotation.y = -s * .42; mesh(new T3.BoxGeometry(.1, .006, .012), S, s * .061, .036, -.146, h).rotation.y = -s * .42; for (let i = 0; i < 12; i++) mesh(cyl(.0042, .0042, .02, 6).rotateX(Math.PI / 2), MAT.hole, s * (.032 + (i % 3) * .021), -.03 - (i / 3 | 0) * .026, -.148 + (i % 3) * .0135, h); }
    mesh(new T3.BoxGeometry(.018, .3, .006), S, 0, -.01, -.1745, h); riv(20, .1385, .068, 0, 5.97, 1.12, -.004); riv(20, .137, -.145, 0, 5.97, 1.2, -.004);
  } else {
    const op = kind === 'open'; if (op) mesh(loft([[-.1, .108, .06, .128, .01], [-.03, .116, .09, .136, .01], [.066, .121, .115, .137, .009]], { seg: 40, roll: .003, arc: [.86, 5.42] }), S, 0, 0, 0, h);
    mesh(loft([...(op ? [] : [[-.1, .116, .06, .128, .01], [-.03, .124, .09, .136, .01]]), [op ? .058 : .05, .123, .115, .138, .008], [.12, .104, .112, .124, .012], [.185, .064, .07, .086, .026], [.235, .024, .026, .036, .036], [.25, .002, .002, .002, .04]], { seg: 44, ridge: .008, roll: .003 }), S, 0, 0, 0, h);
    const v = new T3.Group(), vh = new T3.Group(); h.add(vh); vh.add(v); vh.position.y = v.position.y = 0; if (op) { vh.position.set(0, .035, 0); v.position.y = -.035; vh.rotation.x = 2; } mesh(loft([[-.212, .002, .002, .002, .016], [-.206, .008, .008, .008, .015], [-.17, .021, .024, .022, .012], [-.12, .045, .046, .044, .005], [-.065, .079, .07, .066, .001], [-.015, .112, .092, .084], [.03, .126, .1, .09]], { seg: 44, e: 1.85 }).rotateX(Math.PI / 2).rotateY(0), S, 0, -.008, -.02, v); v.rotation.x = -.05;
    for (const s of [-1, 1]) { if (!op) mesh(new T3.BoxGeometry(.066, .0085, .03), MAT.hole, s * .046, .06, -.094, h).rotation.set(.62, -s * .52, 0); if (!op) for (const y of [-.0095, .0095]) mesh(new T3.CapsuleGeometry(.0032, .066, 3, 6).rotateZ(Math.PI / 2), S, s * .0475, .0615 + y, -.106 + y * .45, h).rotation.set(0, -s * .52, 0); mesh(cyl(.017, .017, .014, 14).rotateZ(1.57), S, s * .128, .035, 0, h); for (let i = 0; i < (s > 0 ? 14 : 5); i++) { { const t = .3 + (i % 4) * .15, yy = -.004 - (i / 4 | 0) * .0155, R = lerp(.02, .112, t), H = lerp(.022, .088, t); mesh(sph(.0042, 6, 5), MAT.hole, s * R * Math.sqrt(Math.max(.1, 1 - ((yy + .004) / H) ** 2)) * 1.01, yy, -.19 + t * .158, v); } } }
    riv(18, op ? .1195 : .1255, -.082, op ? .95 : .5, op ? 5.33 : 5.78, 1.06, .012); if (kind === 'horned') { const c = mesh(loft([[0, .127, .121, .141], [.03, .125, .12, .14]], { seg: 60, sub: 2, roll: .002 }), MAT.brass, 0, .062, .009, h); for (let i = 0; i < 8; i++) { const a = i / 8 * 6.283; const p = mesh(new T3.ConeGeometry(.012, .042, 4), MAT.brass, Math.sin(a) * .125, .112, -Math.cos(a) * .13 + .018, h); p.rotation.y = -a; } } else if (!op) { const w = wreath(A); w.position.set(0, .1, .014); w.scale.set(.9, 1, .97); h.add(w); }
  }
  if (kind === 'open') { mesh(loft([[-.235, .215, .15, .17], [-.18, .185, .138, .15], [-.13, .137, .112, .132], [-.095, .114, .09, .125], [-.082, .108, .05, .12, .01]], { seg: 40, f: (a, v) => 1 + Math.sin(a * 8 + 1) * .022 * (1 - v) }), MAT.mail, 0, 0, .008, h); mesh(loft([[-.1, .1, .06, .11, .012], [0, .1, .06, .115, .012], [.07, .1, .1, .115, .01]], { seg: 34, arc: [.8, 5.48] }), MAT.leather, 0, 0, 0, h); }
  else if (kind !== 'kettle' && kind !== 'coif') mesh(loft([[-.235, .215, .15, .17], [-.18, .185, .138, .15], [-.12, .137, .118, .132], [-.06, .124, .1, .13], [-.03, .12, .085, .128]], { seg: 40, f: (a, v) => 1 + Math.sin(a * 8 + 1) * .022 * (1 - v) }), MAT.mail, 0, 0, .008, h);
  return h;
}

class Knight {
  constructor(spec) {
    const { arms: A, armor: tier, helm, weapon } = spec, S = spec.dark ? MAT.black : MAT.steel; this.tier = tier;
    const R = this.root = new T3.Group(), cloth = gambeson(A.a), T = this.torso = new T3.Group(); R.add(T); // T má počátek v pase
    const coat = A.coat ||= worn(std('#c9c2b6', 0, .97, { map: armsTex(A), bumpMap: TEX.weave, side: T3.DoubleSide }), { mud: .8, grime: .8, dent: .0016, s: 'latka' });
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
    this.head = new T3.Group(); this.head.position.set(0, .635, -.01); const hm = buildHelm(helm, S, A, tier); this.head.add(hm); T.add(this.head); if (['kettle', 'coif', 'open'].includes(helm)) { this.face = Face.make(spec.face || 'hrac', !World.low); this.face.position.set(0, .012, .002); this.head.add(this.face); }
    if (spec.dark) { const cl = this.cloak = mesh(loft([[0, .2, .1, .13], [-.25, .23, .1, .17], [-.6, .27, .1, .22], [-1.05, .33, .1, .27]], { seg: 90, sub: 5, arc: [1.75, 4.53], f: (a, v) => 1 + v * Math.sin(a * 13) * .06 }), fabric('#15100f', { mud: 1 }), 0, .43, .01, T); }
    this.sho = [new V3(.205, .39, 0), new V3(-.205, .39, 0)]; this.pads = [];
    for (const s of [1, -1]) { const p = new T3.Group(); p.position.set(s * .2, .4, 0); p.rotation.z = s * .42; p.userData.q = p.quaternion.clone(); T.add(p); this.pads.push(p); if (tier === 2) { mesh(loft([[.062, .012, .014], [.055, .052, .058], [.03, .082, .09], [-.01, .097, .106], [-.045, .096, .106]], { seg: 36, roll: .003, ridge: .005 }), S, 0, 0, 0, p); for (let i = 0; i < 3; i++) mesh(loft([[-.03 - i * .032, .094 - i * .006, .103 - i * .006], [-.07 - i * .032, .092 - i * .007, .1 - i * .007]], { seg: 32, sub: 1, roll: .0025 }), S, 0, 0, 0, p); mesh(sph(.047, 18, 10).scale(1, 1, .22), S, -s * .035, -.055, -.112, p); } else mesh(loft([[.056, .01, .012], [.05, .036, .042], [.028, .06, .066], [-.02, .07, .075], [-.07, .068, .072], [-.1, .064, .067]], { seg: 28, f: tier ? null : a => 1 + Math.abs(Math.sin(a * 7)) * .04 }), tier ? MAT.mail : cloth, 0, 0, 0, p); }
    this.arm = [armPair(tier, S, cloth), armPair(tier, S, cloth)]; this.arm[1].A.scale.x = this.arm[1].B.scale.x = 1; this.arm.forEach(a => R.add(a.A, a.B));
    this.leg = [0, 1].map(k => { const a = new T3.Group(), b = new T3.Group(), f = new T3.Group(), hose = tier ? MAT.mail : fabric(muted(A.b, .5, .2)), w = { seg: 26, f: (q, v) => 1 + Math.sin(v * 24 + q * 2) * .014 + Math.sin(q * 4 + v * 7) * .018 };
      mesh(loft([[.05, .086, .09], [-.06, .09, .096], [-.2, .079, .085], [-.34, .062, .068], [-.45, .056, .06]], w), hose, 0, 0, 0, a); mesh(loft([[.02, .056, .06], [-.06, .052, .054, .06], [-.15, .056, .05, .076], [-.27, .045, .042, .054], [-.4, .035, .036, .04]], w), hose, 0, 0, 0, b);
      if (tier === 2) { mesh(loft([[-.07, .097, .103, .095], [-.2, .09, .096, .088], [-.33, .073, .078, .072], [-.385, .069, .075, .068]], { ...PLATE, ridge: .009 }), S, 0, 0, 0, a); mesh(loft([[-.055, .061, .063, .069], [-.14, .064, .061, .083], [-.26, .053, .053, .062], [-.38, .043, .046, .049]], { ...PLATE, ridge: .01 }), S, 0, 0, 0, b); }
      if (tier) { mesh(loft([[.075, .062, .068], [.035, .07, .083], [0, .072, .092], [-.035, .068, .08], [-.075, .06, .064]], { ...PLATE, ridge: .012, ...(tier === 1 ? { arc: [-1.7, 1.7] } : {}) }), S, 0, 0, 0, b); mesh(sph(.046, 16, 10).scale(.2, 1, 1.1), S, k ? -.073 : .073, 0, .008, b); }
      else { mesh(loft([[-.1, .062, .058, .08], [-.17, .061, .055, .078], [-.28, .05, .048, .058], [-.4, .046, .048, .05]], { seg: 24, roll: .004, f: (q, v) => 1 + Math.sin(v * 22 + q) * .02 }), MAT.leather, 0, 0, 0, b); mesh(loft([[-.095, .066, .061, .084], [-.13, .066, .061, .084]], { seg: 22, sub: 2 }), MAT.leatherD, 0, 0, 0, b); }
      const fm = tier === 2 ? S : MAT.leather, sb = loft([[.06, .036, .036], [.02, .041, .045, .04], [-.02, .044, .045, .04, -.005], [-.07, .046, .038, .04, -.018], [-.12, .042, .024, .04, -.03], [-.175, .025, .012, .036, -.036], [-.2, .004, .003, .02, -.04]].map(q => [q[0], q[1], q[2], q[3], q[4]]), { seg: 20, sub: 3, f: tier === 2 ? (q, v) => 1 + (v * 9 % 1) * .035 : null }); // podél chodidla
      sb.rotateX(Math.PI / 2); { const P = sb.attributes.position; for (let i = 0; i < P.count; i++) P.setY(i, Math.max(P.getY(i) * 1 - .035, -.083)); sb.computeVertexNormals(); } mesh(sb, fm, 0, 0, 0, f); mesh(loft([[.045, .043, .046], [-.03, .047, .05], [-.082, .044, .05]], { seg: 18, sub: 2 }), fm, 0, 0, 0, f); R.add(a, b, f); return { a, b, f, foot: new V3() }; });
    this.weapon = buildWeapon(weapon); R.add(this.weapon); this.hands = [bake(fist(tier, S), [], 1)]; // dlaně jsou zvlášť, aby padlý mohl zbraň pustit
    this.W = WEAPONS[weapon]; if (this.weapon.userData.off) this.hands.push(bake(fist(tier, S), [], 1)); R.add(...this.hands);
    if (this.W.type === 'one') { this.shield = buildShield(A); R.add(this.shield); }
    this.arm.forEach(a => { bake(a.A, [], 1.33); bake(a.B, [], 1.03); }); this.leg.forEach(l => { bake(l.a, [], .88); bake(l.b, [], .45); bake(l.f, [], .09); }); bake(this.weapon); this.shield && bake(this.shield, [], 1.2); bake(this.head, [this.face], 1.57); bake(sk, [], .94); this.pads.forEach(p => bake(p, [], 1.34)); bake(T, [this.head, this.cloak, ...this.pads], .94); if (this.cloak) bodyH(this.cloak.geometry, 1.37);
    this.CH = new V3(0, 1.38, 0); this.im = [0, 0, 0]; this.iv = [0, 0, 0]; this.hd = [0, 0]; this.feet = new Feet(); this.lv = [0, 0]; this.ac = [0, 0]; this.dropP = null;
    const n = x => ({ x, v: 0 }); this.b = { hip: n(0), tw: n(0), ln: n(0), rl: n(0), cr: n(.03), sh: n(0), sx: n(0), y: n(.88), hx: n(0), kn: n(0) }; // pružiny těla
  }
  shove(x, z, y, k) { this.iv[0] += z * k; this.iv[1] += y * k; this.iv[2] -= x * k; } // náraz do těla: lokální směr a síla
  // P: poloha a natočení zbraně, sh: štít, m: {vx, vz (místní rychlost), hip, twist (boky a hrudník), lean, roll, crouch, shift (váha vpřed/vzad), lead, step, w (tuhost), kick, dead, back}
  set(P, sh, m, dt) {
    if (this.face) { const hurt = Math.abs(this.iv[0]) + Math.abs(this.iv[1]) + Math.abs(this.iv[2]); this.face.anim(dt, clamp(Math.max((m.step || 0) * .95, hurt * .5, (m.tired || 0) * .45 * (.6 + .4 * Math.sin(uTime.value * 4))), 0, 1), clamp(.35 + (m.step ? .65 : 0) + hurt * .3, 0, 1), m.dead || 0); }
    const R = this.root, T = this.torso, B = this.b, dead = m.dead || 0, fr = this.shield ? 0 : m.free || 0, tired = m.tired || 0, T0 = uTime.value + this.root.id, W = m.w || 10;
    for (let i = 0; i < 3; i++) { this.iv[i] += (-this.im[i] * 130 - this.iv[i] * 13) * dt; this.im[i] += this.iv[i] * dt; }
    if (dt > .003) { const k = 1 - Math.exp(-9 * dt); this.ac[0] += (clamp((m.vx - this.lv[0]) / dt, -14, 14) - this.ac[0]) * k; this.ac[1] += (clamp((m.vz - this.lv[1]) / dt, -14, 14) - this.ac[1]) * k; this.lv = [m.vx, m.vz]; }
    const kneel = sm(0, .44, dead), ft = clamp((dead - .42) / .6, 0, 1), fall = ft * ft, bk = m.back ? 1 : -1;
    // nohy stojí ve světě, tělo se nad nimi nese
    const sway = Math.sin(T0 * .75), wob = m.stun ? Math.sin(T0 * 5.2) : 0; if (!dead) this.feet.update(R, m.lead || 1, .145 + (m.crouch || 0) * .35, .185 + (m.crouch || 0) * .4 + Math.sin(T0 * .23) * .035, (m.step || 0) * .26, !!m.rush, dt, m.limp || 0); if (this.feet.land && !dead) B.cr.v += this.feet.land * .55;
    const F = this.feet.f, lone = F[0].t < 1 ? -1 : F[1].t < 1 ? 1 : 0; Spr.num(B.sx, lone * .035 + sway * .014, 9, .8, dt); Spr.num(B.sh, m.shift || 0, W * 1.1, .9, dt);
    Spr.num(B.hip, m.hip ?? m.twist * .5, W * 1.35, .85, dt); Spr.num(B.tw, m.twist, W, .72, dt); Spr.num(B.ln, m.lean + clamp(this.ac[1] * .016, -.16, .16), W * .9, .75, dt); Spr.num(B.rl, (m.roll || 0) - clamp(this.ac[0] * .013, -.17, .17) + wob * .07 - (m.limp || 0) * (F[1].t < 1 ? .11 : .02), W * .8, .7, dt); const lp = m.limp || 0, bad = F[1].t < 1; Spr.num(B.cr, m.crouch + lp * (bad ? .075 : .02), Math.max(11, W * .8), .62, dt);
    const br = Math.sin(T0 * (1.7 + tired * 2.2)) * (.007 + tired * .022) * (dead ? 0 : 1); let hip = .88 - B.cr.x + br * .25; const px = B.sx.x, pz = -B.sh.x;
    if (!dead) for (let i = 0; i < 2; i++) { const l = F[i].l, d = Math.hypot(l.x - (i ? -1 : 1) * .095 - px, l.z - pz); hip = Math.min(hip, l.y + Math.sqrt(Math.max(.2, .868 ** 2 - d * d))); } Spr.num(B.y, hip, 34, 1, dt); hip = dead ? lerp(lerp(B.y.x, .47, kneel), .84, fall) : Math.min(B.y.x, hip + .02);
    const hy = B.hip.x, tw = B.tw.x + this.im[1], ln = B.ln.x, rl = B.rl.x;
    T.position.set(px, hip + .06, pz); T.rotation.set(ln + br + this.im[0] - kneel * (1 - fall) * .3 * (m.back ? -.6 : 1), tw + kneel * .2, this.im[2] + rl - px * .7, 'YXZ');
    this.skirt.position.set(px, hip + .065, pz); this.skirt.rotation.set(ln * .3 + m.vz * .035 + (F[0].l.z + F[1].l.z) * -.06, hy, -m.vx * .035 - px * .5, 'YXZ');
    this.hd[0] += (this.im[0] - this.hd[0]) * (1 - Math.exp(-7 * dt)); this.hd[1] += (tw - this.hd[1]) * (1 - Math.exp(-13 * dt)); this.head.rotation.set(-ln * .8 - br * .7 - this.hd[0] * 1.5 + (m.stun ? -.25 : 0) - kneel * .35 * bk * -1, -this.hd[1] * .9 * (1 - fall) + fall * (m.back ? .5 : 1.15), -this.im[2] * 1.3 - rl * .8 + wob * .06, 'YXZ');
    if (this.cloak) { Spr.num(B.kn, clamp(-m.vz, 0, 3) * .13 - ln * .8 + hy * 0, 7, .5, dt); this.cloak.rotation.x = B.kn.x + Math.sin(T0 * 1.3) * .02; this.cloak.rotation.y = (hy - tw) * .5; }
    // zbraň se nese s tělem
    const low = hip - .88, wp = this.weapon, limp = dead ? sm(.2, .75, dead) : 0; if (!this.dropP) { wp.position.copy(P.p).add(this.CH); wp.position.y += low + br * .35; wp.position.z += ln * .5 + pz; wp.position.x += px + (rl + this.im[2]) * -.35; wp.quaternion.copy(P.q); wp.updateMatrix(); }
    T.updateMatrix(); if (this.shield) { const q = this.shield; q.position.copy(sh.p).add(this.CH); q.position.y += low; q.position.z += ln * .5 + pz; q.position.x += px + rl * -.35; q.quaternion.copy(sh.q); q.updateMatrix(); }
    const s = _v1, h = _v2, pole = _v3, H = this.hands, pole2 = this.W.type === 'pole'; let off = this.weapon.userData.off || -.12;
    if (!this.dropP) for (let n = 0; n < 4; n++) for (let i = 0; i < 2; i++) { if (i && fr > .3) continue; // paže mají pevnou délku: zbraň zůstane na dosah, po násadě ruka klouže
      if (i && this.shield) { s.copy(this.sho[1]).applyMatrix4(T.matrix); h.set(.03, -.02, .06).applyMatrix4(this.shield.matrix); const d = h.distanceTo(s); if (d > ARM) { this.shield.position.addScaledVector(_l.subVectors(s, h), 1 - ARM / d); this.shield.updateMatrix(); } continue; }
      s.copy(this.sho[i]).applyMatrix4(T.matrix); h.set(0, i ? off : 0, .06).applyMatrix4(wp.matrix); let d = h.distanceTo(s); if (d <= ARM) continue;
      if (i && pole2) { let bo = off, bd = d; for (let q = -.62; q <= -.16; q += .02) { const e = h.set(0, q, .06).applyMatrix4(wp.matrix).distanceTo(s) + Math.abs(q - off) * .15; if (e < bd) { bd = e; bo = q; } } off = bo; h.set(0, off, .06).applyMatrix4(wp.matrix); d = h.distanceTo(s); if (d <= ARM) continue; }
      wp.position.addScaledVector(_l.subVectors(s, h), 1 - ARM / d); wp.updateMatrix(); }
    this.offS = this.offS === undefined ? off : this.offS + (off - this.offS) * (1 - Math.exp(-22 * dt)); off = this.offS; if (dead > .3 && !this.dropP) this.release(m.back);
    for (let i = 0; i < 2; i++) { const o = i ? this.shield ? 0 : off : 0, hd = i && this.shield ? null : H[i]; s.copy(this.sho[i]).applyMatrix4(T.matrix);
      if (i && this.shield) h.set(.03, -.02, .06).applyMatrix4(this.shield.matrix); else { h.set(0, o, .06).applyMatrix4(this.dropP ? this.grip : wp.matrix); if (limp) { _l.set(i ? -.36 : .42, lerp(-.5, i ? .16 : -.24, fall), lerp(-.1, bk * .1, fall)).add(s); h.lerp(_l, limp); } else if (i && fr) { _l.set(-.13, -.52, -.05).add(s); h.lerp(_l, fr); } }
      s.addScaledVector(_l.subVectors(h, s).normalize(), .028); const up = clamp((h.y - s.y) * 2.6 + .3, 0, 1); pole.set((i ? -1 : 1) * lerp(.6, 1.1, up), lerp(-1, -.15, up), .35); ik2(this.arm[i].A, this.arm[i].B, s, h, pole, .3, .28); { const p = this.pads[i]; p.quaternion.copy(p.userData.q).slerp(_q.copy(T.quaternion).invert().multiply(this.arm[i].A.quaternion), .62); } // ramenní plát jde za paží
      if (hd) { hd.position.set(0, o, 0).applyMatrix4(this.dropP ? this.grip : wp.matrix); hd.quaternion.copy(this.dropP ? this.gripQ : wp.quaternion); const lo = limp || (i ? fr : 0); if (lo) { _q.copy(this.arm[i].B.quaternion).multiply(_qh); hd.quaternion.slerp(_q, lo); hd.position.lerp(h, lo); } } }
    if (this.dropP) this.fallWeapon(dt);
    this.leg.forEach((L, i) => { const sd = i ? -1 : 1, g = F[i], f = L.foot; f.copy(g.l); let pt = g.pitch, ry = g.ly; const back = Math.max(0, f.z - pz - .2); if (g.t >= 1 && back && !dead) { const q = Math.min(.55, back * 1.7); pt -= q; f.y += q * .1; }
      if (i === 0 && m.kick) { f.x = lerp(f.x, .04, m.kick); f.y = lerp(f.y, .8, m.kick); f.z = lerp(f.z, -.82, m.kick); pt += m.kick * 1.3; ry *= 1 - m.kick; }
      if (dead) { f.set(lerp(g.l.x, sd * .15, kneel), lerp(g.l.y, .1, kneel), lerp(g.l.z, .36, kneel)); f.z = lerp(f.z, i ? .02 : -.04, fall); f.x = lerp(f.x, sd * (i ? .24 : .14), fall); pt = lerp(0, -1.25, kneel) * (1 - fall) - fall * .6; ry = -sd * .5 * fall; }
      const cy = Math.cos(hy), sy = Math.sin(hy); s.set(px + sd * .095 * cy, hip, pz - sd * .095 * sy); h.copy(f); pole.set(sd * (.22 + .1 * Math.abs(ry)) + Math.sin(-ry) * .5, .1, -1); ik2(L.a, L.b, s, h, pole, .445, .43); L.f.position.copy(f); L.f.rotation.set(pt, ry, 0, 'YXZ'); });
    if (dead) { const bn = clamp((dead - 1.02) / .3, 0, 1), e = fall * (1 - .035 * Math.sin(bn * 3.14)); R.rotation.z = e * .2 * bk; R.rotation.x = e * 1.555 * bk; R.position.y = e * .13; }
  }
  // zásah: směr rány -> místo na těle
  wound(z, o) { const s = rand(-1, 1), p = _v1.set(...({ U: Math.random() < .5 ? [.075 * Math.sign(s), 1.66, -.1] : [.17 * Math.sign(s), 1.44, -.06], L: [.17, 1.2 + s * .13, -.09], R: [-.17, 1.2 + s * .13, -.09], D: [s * .07, 1.12 + s * .08, -.17] })[z]).applyMatrix4(this.root.matrixWorld); Dmg.add(this.root, p.clone(), o, [this.weapon, this.shield, ...this.hands]); }
  smear(y, r, mud, n = 1) { for (let i = 0; i < n; i++) Dmg.add(this.root, _v1.set(rand(-.2, .2), y + rand(-.12, .12), rand(-.22, .2)).applyMatrix4(this.root.matrixWorld).clone(), { r, mud }, [this.weapon, this.shield, ...this.hands], .25); }
  bloody(k) { Dmg.add(this.weapon, _v1.set(0, lerp(this.weapon.userData.base, this.weapon.userData.tip, rand(.55, .85)), 0).applyMatrix4(this.weapon.matrixWorld).clone(), { r: .2, blood: k }, [], 0); }
  scar(k) { if (this.shield) Dmg.add(this.shield, _v1.set(rand(-.18, .18), rand(-.16, .24), -.06).applyMatrix4(this.shield.matrixWorld).clone(), { r: .11, dent: k }, [], .2); }
  release(back) { // padlý pustí zbraň, ta dopadne sama
    const w = this.weapon, R = this.root; R.updateMatrixWorld(true); this.grip = w.matrix.clone(); this.gripQ = w.quaternion.clone(); const p = new V3(), q = new Q(); w.matrixWorld.decompose(p, q, new V3()); this.dropP = { p, q, v: new V3(rand(-.5, .5), .5, rand(-.5, .5)), w: new V3(rand(-2, 2), rand(-1, 1), rand(-2, 2)), n: 0 };
  }
  fallWeapon(dt) {
    const D = this.dropP, w = this.weapon, ax = _v1.set(0, 1, 0).applyQuaternion(D.q); if (D.n < 3) { D.v.y -= 9.8 * dt; D.p.addScaledVector(D.v, dt); _q.setFromEuler(new T3.Euler(D.w.x * dt, D.w.y * dt, D.w.z * dt)); D.q.premultiply(_q); }
    const lo = Math.min(0, ax.y * w.userData.tip, ax.y * (w.userData.off || -.15)); if (D.p.y + lo < .035) { D.p.y = .035 - lo; if (D.v.y < -.6 && D.n < 3) { D.n++; this.onDrop?.(D.n); D.v.y *= -.25; } else D.v.y = Math.max(0, D.v.y); D.v.x *= Math.exp(-7 * dt); D.v.z *= Math.exp(-7 * dt); D.w.multiplyScalar(Math.exp(-9 * dt)); _v2.set(ax.x, 0, ax.z).normalize(); _q.setFromUnitVectors(ax, _v2); _q2.identity().slerp(_q, 1 - Math.exp(-11 * dt)); D.q.premultiply(_q2).normalize(); }
    this.root.updateMatrixWorld(true); _m.compose(D.p, D.q, _one).premultiply(_m2.copy(this.root.matrixWorld).invert()); _m.decompose(w.position, w.quaternion, _v2); w.updateMatrix();
  }
}
const ARM = .6, _l = new V3(), _q = new Q(), _q2 = new Q(), _qh = new Q().setFromAxisAngle(new V3(1, 0, 0), -Math.PI / 2), _m = new T3.Matrix4(), _m2 = new T3.Matrix4(), _one = new V3(1, 1, 1);
const _v1 = new V3(), _v2 = new V3(), _v3 = new V3();

class FPRig { // ruce a zbraň v pohledu první osoby
  constructor(spec) {
    const R = this.root = new T3.Group(), S = MAT.steel, tier = spec.armor, cloth = gambeson(spec.arms.a); this.arm = [armPair(tier, S, cloth), armPair(tier, S, cloth)]; this.arm.forEach(a => { a.A.visible = false; R.add(a.A, a.B); a.B.children.forEach(m => m.scale.set(m.scale.x * .8, m.scale.y, m.scale.z * .8)); });
    this.weapon = buildWeapon(spec.weapon); if (spec.weapon === 'sekera' || spec.weapon === 'kladivo') { const w = this.weapon, d = .3; w.children.forEach(m => { m.position.y -= d; }); w.userData.tip -= d; w.userData.base -= d; } /* držení blíž k hlavě, aby byla vidět */ this.weapon.add(fist(tier, S)); const o = this.weapon.userData.off; if (o) { const f = fist(tier, S); f.position.y = o; this.weapon.add(f); } R.add(this.weapon);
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

Object.assign(FPRig.prototype, { bloody: Knight.prototype.bloody, scar: Knight.prototype.scar, smear() { }, wound(z, o) { const a = this.arm[z === 'L' ? 1 : z === 'R' ? 0 : Math.random() * 2 | 0].B; Dmg.add(this.root, _v1.set(0, rand(-.22, -.08), -.04).applyMatrix4(a.matrixWorld).clone(), { ...o, r: .13 }, [this.weapon, this.boot], .2); } });

class Trail { // stopa čepele
  constructor(scene, color = '#ffffff') { this.n = 12; const g = this.g = new T3.BufferGeometry(), n = this.n; this.p = new Float32Array(n * 6); this.a = new Float32Array(n * 2); const ix = []; for (let i = 0; i < n - 1; i++) { const a = i * 2; ix.push(a, a + 1, a + 2, a + 2, a + 1, a + 3); } g.setIndex(ix); g.setAttribute('position', new T3.BufferAttribute(this.p, 3)); g.setAttribute('al', new T3.BufferAttribute(this.a, 1)); this.on = 0;
    this.m = new T3.Mesh(g, new T3.ShaderMaterial({ transparent: true, depthWrite: false, side: T3.DoubleSide, uniforms: { c: { value: new T3.Color(color) } }, vertexShader: 'attribute float al;varying float a;void main(){a=al;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'varying float a;uniform vec3 c;void main(){gl_FragColor=vec4(c,a);}' })); this.m.frustumCulled = false; scene.add(this.m); }
  update(w, active, dt) {
    this.on += ((active ? 1 : 0) - this.on) * Math.min(1, dt * 22); const { p, a, n } = this; p.copyWithin(6, 0, (n - 1) * 6); a.copyWithin(2, 0, (n - 1) * 2); _v1.set(0, w.userData.base, 0).applyMatrix4(w.matrixWorld).toArray(p, 0); _v1.set(0, w.userData.tip, 0).applyMatrix4(w.matrixWorld).toArray(p, 3);
    a[0] = .02 * this.on; a[1] = .42 * this.on; for (let i = 2; i < n * 2; i++) a[i] *= .8; this.g.attributes.position.needsUpdate = this.g.attributes.al.needsUpdate = true;
  }
}
