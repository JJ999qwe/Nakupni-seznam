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
  const inv = new T3.Matrix4(), q = new V3(), near = new V3(), isW = m => m.customProgramCacheKey?.().startsWith?.('worn');
  const each = (root, skip, f) => { for (const c of root.children) { if (skip.includes(c)) continue; if (c.isMesh && c.geometry.attributes.position && (Array.isArray(c.material) ? isW(c.material[0]) : isW(c.material))) f(c); each(c, skip, f); } };
  const local = (m, p, r) => { if (m.isSkinnedMesh) return q.copy(p).distanceTo(_v4.set(0, .9, 0).applyMatrix4(m.matrixWorld)) < 2.4 + r; const g = m.geometry; g.boundingSphere || g.computeBoundingSphere(); q.copy(p).applyMatrix4(inv.copy(m.matrixWorld).invert()); return q.distanceTo(g.boundingSphere.center) < g.boundingSphere.radius + r; };
  return {
    // p: místo ve světě, o: {r, blood, dent, mud}; snap = nejdřív najde nejbližší bod povrchu
    add(root, p, o, skip = [], snap = .16) {
      const bent = new Map(), pts = m => { if (!m.isSkinnedMesh) return m.geometry.attributes.position.array; if (!bent.has(m)) bent.set(m, m.userData.kostra.skinned()); return bent.get(m); }; // ohnutá síť: polohy vrcholů rovnou ve světě
      let best = snap * snap, hit = false; if (snap) { each(root, skip, m => { if (!local(m, p, snap)) return; const a = pts(m), st = m.geometry.index ? 6 : 9; for (let i = 0; i < a.length; i += st) { const d = (a[i] - q.x) ** 2 + (a[i + 1] - q.y) ** 2 + (a[i + 2] - q.z) ** 2; if (d < best) { best = d; hit = true; near.set(a[i], a[i + 1], a[i + 2]); if (!m.isSkinnedMesh) near.applyMatrix4(m.matrixWorld); } } }); if (!hit) return; p = near.clone(); }
      const r = o.r, r2 = r * r; each(root, skip, m => {
        if (!local(m, p, r)) return; let g = m.geometry; const a = pts(m), n = a.length / 3; let D = g.attributes.dmg;
        if (!D) { if (m.morphTargetInfluences || g.userData.shared) { const c = new T3.BufferGeometry(); for (const k in g.attributes) c.setAttribute(k, g.attributes[k]); c.index = g.index; c.morphAttributes = g.morphAttributes; c.morphTargetsRelative = g.morphTargetsRelative; c.boundingSphere = g.boundingSphere; c.groups = g.groups; c.userData = { ...g.userData, own: !!g.userData.shared }; g = m.geometry = c; } D = new T3.BufferAttribute(new Uint8Array(n * 3), 3, true); g.setAttribute('dmg', D); }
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

const DOWN = new V3(0, -1, 0);
const wreath = A => { const g = new T3.TorusGeometry(.128, .017, 10, 64), P = g.attributes.position, c = new Float32Array(P.count * 3), a = new T3.Color(muted(A.a, .7, .8)), b = new T3.Color(muted(A.b, .7, .7)); for (let i = 0; i < P.count; i++) { const t = Math.atan2(P.getY(i), P.getX(i)), r = Math.hypot(P.getX(i), P.getY(i)) - .128, w = Math.sin(t * 9 + Math.atan2(P.getZ(i), r)); const k = w > 0 ? a : b, q = 1 + Math.abs(w) * .16; P.setXYZ(i, Math.cos(t) * (.128 + r * q), Math.sin(t) * (.128 + r * q), P.getZ(i) * q); c.set([k.r, k.g, k.b], i * 3); } g.setAttribute('color', new T3.BufferAttribute(c, 3)); g.computeVertexNormals(); return mesh(g.rotateX(Math.PI / 2), worn(std('#fff', 0, .97, { vertexColors: true, bumpMap: TEX.weave }), { mud: 0, grime: .7, s: 'latka' })); };
function buildHelm(kind, S, A, tier) {
  const h = new T3.Group(), ray = new T3.Raycaster(), riv = (n, r, y, a0, a1, zk = 1, z0 = 0) => { const on = [...h.children]; h.updateMatrixWorld(true); for (let i = 0; i < n; i++) { const a = lerp(a0, a1, n > 1 ? i / (n - 1) : 0), d = new V3(Math.sin(a), 0, -Math.cos(a)); ray.set(new V3(0, y, z0).addScaledVector(d, .4), d.clone().negate()); const c = ray.intersectObjects(on, false)[0], p = c && c.distance < .34 ? c.point : new V3(d.x * r, y, d.z * r * zk + z0); /* nýt sedí přesně na plechu */ mesh(sph(.0048, 7, 5), S, p.x, p.y, p.z, h); } };
  if (kind === 'kettle') {
    mesh(loft([[-.1, .076, .05, .088, .012], [-.05, .084, .05, .101, .012], [.02, .088, .05, .107, .012], [.09, .09, .06, .107, .01]], { seg: 40, roll: .002, arc: [.98, 5.3] }), tier ? MAT.mail : MAT.leather, 0, 0, 0, h);
    mesh(loft([[.064, .182, .19], [.082, .15, .16], [.099, .121, .135], [.13, .117, .13], [.175, .1, .112], [.215, .062, .07], [.235, .012, .014]], { seg: 44, ridge: .006, roll: .003 }), S, 0, 0, 0, h); riv(14, .1225, .112, 0, 5.83, 1.11);
    for (const s of [-1, 1]) mesh(new T3.TubeGeometry(new T3.CatmullRomCurve3([[.098, .08, -.045], [.08, .02, -.047], [.073, -.035, -.045], [.052, -.082, -.046], [0, -.104, -.052]].map(q => new V3(q[0] * s, q[1], q[2]))), 20, .0034, 6), MAT.leatherD, 0, 0, 0, h);
  } else if (kind === 'coif') { // prošívaná čepice pod přilbu
    const q = { seg: 60, roll: .003, f: a => 1 + Math.abs(Math.sin(a * 11)) * .035 }, c = fabric('#8c7c60', { mud: 0 }); mesh(loft([[-.095, .072, .05, .085, .012], [-.05, .084, .05, .1, .012], [0, .089, .05, .108, .012], [.062, .088, .09, .108, .008]], { ...q, arc: [.92, 5.36] }), c, 0, 0, 0, h); mesh(loft([[.056, .0885, .101, .108, .006], [.095, .083, .095, .102, .01], [.128, .058, .066, .074, .013], [.143, .02, .023, .027, .014], [.145, .002, .002, .002, .014]], q), c, 0, 0, 0, h);
  } else if (kind === 'great') {
    mesh(loft([[-.165, .13, .165, .13], [-.08, .134, .162, .138], [.04, .136, .157, .142]], { seg: 44, ridge: .014, e: 2.2, roll: .003 }), S, 0, 0, 0, h); mesh(loft([[.052, .139, .162, .146], [.12, .132, .15, .138], [.172, .105, .116, .11], [.2, .05, .055, .05], [.205, .004, .004]], { seg: 44, e: 2.2, roll: .003 }), S, 0, 0, 0, h);
    for (const s of [-1, 1]) { mesh(new T3.BoxGeometry(.092, .0105, .03), MAT.hole, s * .06, .045, -.137, h).rotation.y = -s * .42; mesh(new T3.BoxGeometry(.1, .006, .012), S, s * .061, .036, -.146, h).rotation.y = -s * .42; for (let i = 0; i < 12; i++) mesh(cyl(.0042, .0042, .02, 6).rotateX(Math.PI / 2), MAT.hole, s * (.032 + (i % 3) * .021), -.03 - (i / 3 | 0) * .026, -.148 + (i % 3) * .0135, h); }
    { const m = mesh(new T3.BoxGeometry(.018, .245, .006), S, 0, -.042, -.1665, h); m.rotation.x = .03; } riv(20, .1385, .068, 0, 5.97, 1.12, -.004); riv(20, .137, -.145, 0, 5.97, 1.2, -.004);
  } else {
    const op = kind === 'open'; if (op) mesh(loft([[-.1, .108, .06, .128, .01], [-.03, .116, .09, .136, .01], [.066, .121, .115, .137, .009]], { seg: 40, roll: .003, arc: [.86, 5.42] }), S, 0, 0, 0, h);
    mesh(loft([...(op ? [] : [[-.1, .116, .06, .128, .01], [-.03, .124, .09, .136, .01]]), [op ? .058 : .05, .123, .115, .138, .008], [.12, .104, .112, .124, .012], [.185, .064, .07, .086, .026], [.235, .024, .026, .036, .036], [.25, .002, .002, .002, .04]], { seg: 44, ridge: .008, roll: .003 }), S, 0, 0, 0, h);
    const v = new T3.Group(), vh = new T3.Group(); h.add(vh); vh.add(v); vh.position.y = v.position.y = 0; if (op) { vh.position.set(0, .035, 0); v.position.y = -.035; vh.rotation.x = 2; } mesh(loft([[-.212, .002, .002, .002, .016], [-.206, .008, .008, .008, .015], [-.17, .021, .024, .022, .012], [-.12, .045, .046, .044, .005], [-.065, .079, .07, .066, .001], [-.015, .112, .092, .084], [.03, .126, .1, .09]], { seg: 44, e: 1.85 }).rotateX(Math.PI / 2).rotateY(0), S, 0, -.008, -.02, v); v.rotation.x = -.05;
    for (const s of [-1, 1]) { if (!op) mesh(new T3.BoxGeometry(.066, .0085, .03), MAT.hole, s * .046, .06, -.094, h).rotation.set(.62, -s * .52, 0); if (!op) for (const y of [-.0095, .0095]) mesh(new T3.CapsuleGeometry(.0032, .066, 3, 6).rotateZ(Math.PI / 2), S, s * .0475, .0615 + y, -.106 + y * .45, h).rotation.set(0, -s * .52, 0); mesh(cyl(.017, .017, .014, 14).rotateZ(1.57), S, s * .128, .035, 0, h); for (let i = 0; i < (s > 0 ? 14 : 5); i++) { { const t = .3 + (i % 4) * .15, yy = -.004 - (i / 4 | 0) * .0155, R = lerp(.02, .112, t), H = lerp(.022, .088, t); mesh(sph(.0042, 6, 5), MAT.hole, s * R * Math.sqrt(Math.max(.1, 1 - ((yy + .004) / H) ** 2)) * 1.01, yy, -.19 + t * .158, v); } } }
    riv(18, op ? .1195 : .1255, -.082, op ? .95 : .5, op ? 5.33 : 5.78, 1.06, .012); if (kind === 'horned') { const c = mesh(loft([[0, .127, .121, .141], [.03, .125, .12, .14]], { seg: 60, sub: 2, roll: .002 }), MAT.brass, 0, .062, .009, h); for (let i = 0; i < 8; i++) { const a = i / 8 * 6.283; const p = mesh(new T3.ConeGeometry(.012, .042, 4), MAT.brass, Math.sin(a) * .125, .112, -Math.cos(a) * .13 + .018, h); p.rotation.y = -a; } } else if (!op) { const w = wreath(A); w.position.set(0, .1, .014); w.scale.set(.9, 1, .97); h.add(w); }
  }
  if (kind === 'open') mesh(loft([[-.1, .1, .06, .11, .012], [0, .1, .06, .115, .012], [.07, .1, .1, .115, .01]], { seg: 34, arc: [.8, 5.48] }), MAT.leather, 0, 0, 0, h);
  return h;
}

const STAND = .925, _qh2 = new Q(), _qp = new Q(), _qc = new Q(), _hp = new V3(), _S = new V3(), _G = new V3(), _W = [new V3(), new V3()], _Y = new V3(), _X = new V3(), _pole = [new V3(), new V3()], _v4 = new V3(), _l = new V3(), _q = new Q(), _q2 = new Q(), _m = new T3.Matrix4(), _m2 = new T3.Matrix4(), _one = new V3(1, 1, 1), _eul = new T3.Euler(0, 0, 0, 'YXZ');
const eq = (q, x, y, z) => q.setFromEuler(_eul.set(x, y, z, 'YXZ')), REACH = (Telo.ARMS[0].la + Telo.ARMS[0].lb) * .985;
class Knight {
  constructor(spec) {
    const { arms: A, armor: tier, helm, weapon } = spec, S = spec.dark ? MAT.black : MAT.steel; this.tier = tier;
    const R = this.root = new T3.Group(), B = this.body = new Telo.Kostra(tier, A, spec.dark); R.add(B.root); B.mesh.userData.kostra = B;
    this.head = new T3.Group(); this.head.add(buildHelm(helm, S, A, tier)); R.add(this.head); if (['kettle', 'coif', 'open'].includes(helm)) { this.face = Face.make(spec.face || 'hrac', !World.low); this.face.position.set(0, .012, .002); this.head.add(this.face); }
    this.chest = new T3.Group(); R.add(this.chest); if (spec.dark) { this.cloak = mesh(loft([[.02, .15, .1, .13], [-.06, .215, .1, .165], [-.25, .25, .1, .19], [-.6, .28, .1, .23], [-1.05, .34, .1, .28]], { seg: 90, sub: 5, arc: [1.75, 4.53], f: (a, v) => 1 + v * Math.sin(a * 13) * .06 }), fabric('#15100f', { mud: 1 }), 0, .2, .02, this.chest); bodyH(this.cloak.geometry, 1.4); }
    const gr = this.gear = new T3.Group(); R.add(gr); if (tier < 2) { mesh(loft([[0, .034, .022], [-.05, .042, .03], [-.095, .036, .026], [-.105, .01, .01]], { seg: 16, sub: 3 }), MAT.leather, .185, -.03, -.075, gr).rotation.y = -1; const d = new T3.Group(); mesh(cyl(.011, .006, .2, 8), MAT.leatherD, 0, -.1, 0, d); mesh(cyl(.0085, .0085, .09, 8), MAT.wood, 0, .05, 0, d); for (const y of [.005, .095]) mesh(cyl(.021, .021, .006, 12), S, 0, y, 0, d); d.position.set(.205, .03, .055); d.rotation.set(.3, 0, .2); gr.add(d); bake(gr, [], 1); }
    this.weapon = buildWeapon(weapon); R.add(this.weapon); this.W = WEAPONS[weapon]; if (this.W.type === 'one') { this.shield = buildShield(A); R.add(this.shield); }
    bake(this.weapon); this.shield && bake(this.shield, [], 1.2); bake(this.head, [this.face], 1.62);
    this.CH = new V3(0, 1.43, 0); this.im = [0, 0, 0]; this.iv = [0, 0, 0]; this.hd = [0, 0]; this.feet = new Feet(); this.lv = [0, 0]; this.ac = [0, 0]; this.W = [new V3(), new V3()]; this.dropP = null; this.fall = null; this.last = null;
    const n = x => ({ x, v: 0 }); this.b = { hip: n(0), tw: n(0), ln: n(0), rl: n(0), cr: n(.03), sh: n(0), sx: n(0), y: n(STAND), pr: n(0), kn: n(0), hx: n(0), hy: n(0) }; // pružiny těla
  }
  shove(x, z, y, k) { this.iv[0] += z * k; this.iv[1] += y * k; this.iv[2] -= x * k; if (this.fall) this.fall.kick?.(x, z, k); } // náraz do těla: lokální směr a síla
  // P: poloha a natočení zbraně, sh: štít, m: {vx, vz (místní rychlost), hip, twist (boky a hrudník), lean, roll, crouch, shift (váha vpřed/vzad), lead, step, w (tuhost), kick, dead, back}
  set(P, sh, m, dt) {
    if (this.face) { const hurt = Math.abs(this.iv[0]) + Math.abs(this.iv[1]) + Math.abs(this.iv[2]); this.face.anim(dt, clamp(Math.max((m.step || 0) * .95, hurt * .5, (m.tired || 0) * .45 * (.6 + .4 * Math.sin(uTime.value * 4))), 0, 1), clamp(.35 + (m.step ? .65 : 0) + hurt * .3, 0, 1), m.dead || 0); }
    const R = this.root, D = this.body, B = this.b, dead = m.dead || 0; D.dt = dt; const T0 = uTime.value + R.id, W = m.w || 10, wp = this.weapon;
    if (!dead && this.fall) { this.fall = null; this.last = null; this.dropP = null; }
    if (dead > (m.back ? .15 : .42) && !this.fall) { if (!this.dropP) this.release(); R.updateMatrixWorld(true); this.fall = new Fall(this, this.last, dt, m.back); }
    if (this.fall) { this.fall.step(dt); D.headAt(this.head); this.attach(0, dt); if (this.dropP) this.fallWeapon(dt); if (this.shield) this.holdShield(); return; }
    const fr = this.shield ? 0 : m.free || 0, tired = m.tired || 0;
    for (let i = 0; i < 3; i++) { this.iv[i] += (-this.im[i] * 130 - this.iv[i] * 13) * dt; this.im[i] += this.iv[i] * dt; }
    if (dt > .003) { const k = 1 - Math.exp(-9 * dt); this.ac[0] += (clamp((m.vx - this.lv[0]) / dt, -14, 14) - this.ac[0]) * k; this.ac[1] += (clamp((m.vz - this.lv[1]) / dt, -14, 14) - this.ac[1]) * k; this.lv = [m.vx, m.vz]; }
    const kneel = sm(0, .42, dead), bk = m.back ? 1 : -1;
    // nohy stojí ve světě, tělo se nad nimi nese
    const sway = Math.sin(T0 * .75), wob = m.stun ? Math.sin(T0 * 5.2) : 0; if (!dead) this.feet.update(R, m.lead || 1, .145 + (m.crouch || 0) * .35, .185 + (m.crouch || 0) * .4 + Math.sin(T0 * .23) * .035, (m.step || 0) * .26, !!m.rush, dt, m.limp || 0); if (this.feet.land && !dead) B.cr.v += this.feet.land * .35;
    const F = this.feet.f, lone = F[0].t < 1 ? -1 : F[1].t < 1 ? 1 : 0; Spr.num(B.sx, lone * .035 + sway * .014, 9, .8, dt); Spr.num(B.sh, m.shift || 0, W * 1.1, .9, dt); Spr.num(B.pr, lone * .055, 12, .7, dt); // bok nad zvednutou nohou klesne
    Spr.num(B.hip, m.hip ?? m.twist * .5, W * 1.35, .85, dt); Spr.num(B.tw, m.twist, W, .72, dt); Spr.num(B.ln, m.lean + clamp(this.ac[1] * .016, -.16, .16), W * .9, .75, dt); Spr.num(B.rl, (m.roll || 0) - clamp(this.ac[0] * .013, -.17, .17) + wob * .07 - (m.limp || 0) * (F[1].t < 1 ? .11 : .02), W * .8, .7, dt); const lp = m.limp || 0, bad = F[1].t < 1; Spr.num(B.cr, m.crouch + this.feet.go * .035 + lp * (bad ? .075 : .02), Math.max(11, W * .8), .62, dt);
    this.bp = (this.bp ?? R.id) + dt * (1.7 + tired * 2.2); /* fáze dechu se sčítá, aby při změně únavy neposkočila */ const br = Math.sin(this.bp) * (.007 + tired * .022) * (dead ? 0 : 1), ln = B.ln.x, rl = B.rl.x, tw = B.tw.x + this.im[1]; let hip = STAND - B.cr.x + br * .2; const px = B.sx.x, pz = -B.sh.x - ln * .09, LG = Telo.LEGS[0], reach = (LG.la + LG.lb) * .976;
    if (!dead) for (let i = 0; i < 2; i++) { const l = F[i].l, d = Math.hypot(l.x - (i ? -1 : 1) * .115 - px, l.z - pz); hip = Math.min(hip, l.y + .012 + Math.sqrt(Math.max(.2, reach ** 2 - d * d))); } Spr.num(B.y, hip, 20, 1, dt); hip = dead ? lerp(B.y.x, .5, kneel) : B.y.x;
    const st = clamp((F[1].l.z - F[0].l.z) * .3, -.22, .22) * (1 - kneel), hy = B.hip.x + st; // pánev jde s krokem, ramena proti ní
    _hp.set(px, hip, pz); eq(_qp, ln * .3 + this.im[0] * .25 + br * .3 - kneel * .06, hy, rl * .35 + B.pr.x + this.im[2] * .3 - px * .3); eq(_qc, ln * 1.05 + br + this.im[0] - kneel * (.32 * (m.back ? -.5 : 1)), tw - st * .25 + kneel * .2, this.im[2] + rl - B.pr.x * .5 - px * .5);
    this.hd[0] += (this.im[0] - this.hd[0]) * (1 - Math.exp(-7 * dt)); this.hd[1] += (tw - this.hd[1]) * (1 - Math.exp(-13 * dt)); eq(_qh2, ln * .22 + this.im[0] - this.hd[0] * 1.5 + br * .3 + (m.stun ? -.3 : 0) - tired * .05 - kneel * .55 * -bk * .9, tw - this.hd[1] * .92 + wob * .1, rl * .25 - this.im[2] * .4 + wob * .06 + kneel * .1);
    D.trunk(_hp, _qp, _qc, _qh2); D.headAt(this.head);
    // zbraň se nese s tělem
    const low = hip - STAND, limp = dead ? sm(.12, .42, dead) : 0; if (!this.dropP) { wp.position.copy(P.p).add(this.CH); wp.position.y += low + br * .35; wp.position.z += ln * .42 + pz; wp.position.x += px + (rl + this.im[2]) * -.35; wp.quaternion.copy(P.q); wp.updateMatrix(); }
    if (this.shield) { const q = this.shield; q.position.copy(sh.p).add(this.CH); q.position.y += low; q.position.z += ln * .42 + pz; q.position.x += px + rl * -.35; q.quaternion.copy(sh.q); q.updateMatrix(); }
    const pole2 = this.W.type === 'pole', OFF = wp.userData.off || -.12, qi = _q2.copy(_qc).invert(), sho = i => { // rameno se zvedá a vysouvá za rukou
      const k = i ? -1 : 1, s = i ? 'pazeL' : 'pazeR'; _l.copy(Telo.K[s]).sub(Telo.K.hrud).applyQuaternion(_qc).add(D.b.hrud.position); _l.subVectors(_G, _l).applyQuaternion(qi); const d = _l.length() || 1, e = _l.y / d; D.clav(i, clamp(.13 + e * .42, -.13, .52) * (1 - limp) - .08 * limp, clamp(-_l.z / d * .3 - _l.x * k / d * .28, -.3, .5) * (1 - limp)); const S = D.b[s].position, up = clamp((_G.y - S.y) * 2.6 + .3, 0, 1); _pole[i].set(k * lerp(.6, 1.1, up), lerp(-1, -.15, up), .35); return S; };
    let off = OFF; if (!this.dropP) for (let n = 0; n < 3; n++) for (let i = 0; i < 2; i++) { if (i && fr > .3) continue; // paže mají pevnou délku: zbraň zůstane na dosah, po násadě ruka klouže
      const w = i && this.shield ? this.shield : wp; this.grip(i, w, off); let S = sho(i);
      if (i && pole2 && _G.distanceTo(S) > .56) { let bo = off, bd = 9; for (let q = -.62; q <= -.16; q += .02) { const e = _l.set(0, q, 0).applyMatrix4(wp.matrix).distanceTo(S) + Math.abs(q - OFF) * .15; if (e < bd) { bd = e; bo = q; } } off = bo; this.grip(i, w, off); S = sho(i); }
      D.wrist(i, _G, _Y, _X, _pole[i], this.W[i]); const d = this.W[i].distanceTo(S); if (d <= REACH) continue; w.position.addScaledVector(_l.subVectors(S, this.W[i]), 1 - REACH / d); w.updateMatrix(); }
    this.offS = this.offS === undefined ? off : this.offS + (off - this.offS) * (1 - Math.exp(-22 * dt)); off = this.offS; if (dead > .3 && !this.dropP) this.release();
    for (let i = 0; i < 2; i++) { const own = i && this.shield, held = own || !this.dropP, lo = own ? limp * .5 : limp || (i ? fr : 0); if (held) { this.grip(i, own ? this.shield : wp, off); sho(i); D.wrist(i, _G, _Y, _X, _pole[i], this.W[i]); }
      if (lo || !held) { if (!held) { _G.copy(this.W[i]); sho(i); } const S = D.b[i ? 'pazeL' : 'pazeR'].position; _l.set((i ? -1 : 1) * .15, -.47, -.07 - kneel * .05).add(S); this.W[i].lerp(_l, held ? lo : 1 - Math.exp(-9 * dt)); }
      D.arm(i, this.W[i], held ? _Y : null, _pole[i], lo, held ? lo * .5 : .6); }
    if (this.dropP) this.fallWeapon(dt);
    for (let i = 0; i < 2; i++) { const sd = i ? -1 : 1, g = F[i], f = _v2.copy(g.l); let pt = g.pitch, ry = g.ly, flat = 1;
      if (i === 0 && m.kick) { f.x = lerp(f.x, .05, m.kick); f.y = lerp(f.y, .84, m.kick); f.z = lerp(f.z, -.86, m.kick); pt += m.kick * 1.35; ry *= 1 - m.kick; flat = 1 - m.kick; }
      if (dead && !m.back) { f.set(lerp(f.x, sd * .15, kneel), lerp(f.y, .1, kneel) + Math.sin(kneel * 3.14) * .03, lerp(f.z, pz + (i ? .4 : .37), kneel)); pt = lerp(pt, -1.2, kneel); ry *= 1 - kneel; flat = 1 - kneel; }
      _v3.set(-Math.sin(ry) + sd * (.16 + kneel * .1), .05, -Math.cos(ry)); D.leg(i, f, ry, pt, _v3, flat); }
    D.cloth(dt, this.ac[0] * .8 + this.im[2] * 20 + m.vx * 1.6, this.ac[1] * .8 + m.vz * 1.6); this.attach(ln, dt, m);
    if (dead) { R.updateMatrixWorld(true); this.last ||= [...Array(17)].map(() => new V3()); Fall.read(this, this.last); }
  }
  attach(ln, dt, m = { vz: 0 }) { // plášť a váček jdou s tělem
    const D = this.body, B = D.b; this.chest.position.copy(B.hrud.position); this.chest.quaternion.copy(B.hrud.quaternion); this.gear.position.copy(B.panev.position); this.gear.quaternion.copy(B.panev.quaternion);
    if (this.cloak) { const k = this.b.kn; Spr.num(k, this.fall ? 0 : clamp(-m.vz, 0, 3) * .13 - ln * .85, 7, .5, dt); this.cloak.rotation.x = k.x + (this.fall ? 0 : Math.sin(uTime.value * 1.3 + this.root.id) * .02); }
  }
  // _G = střed sevření, _Y = osa zbraně, _X = směr ostří
  grip(i, w, off) { const s = w === this.shield; _G.set(s ? .03 : 0, s ? -.02 : i ? off : 0, s ? .085 : 0).applyMatrix4(w.matrix); _Y.set(0, 1, 0).applyQuaternion(w.quaternion); _X.set(s ? 0 : 1, 0, s ? -1 : 0).applyQuaternion(w.quaternion); }
  holdShield() { // štít zůstává připnutý na předloktí
    if (!this.fall) return; const F = this.body.b.loketL, q = this.shield; if (!this.shq) this.shq = F.quaternion.clone().invert().multiply(q.quaternion), this.shp = q.position.clone().sub(F.position).applyQuaternion(_q.copy(F.quaternion).invert()); q.quaternion.copy(F.quaternion).multiply(this.shq); q.position.copy(this.shp).applyQuaternion(F.quaternion); const k = clamp((this.fall.t - .3) / .55, 0, 1) ** 2; if (k) { _l.set(0, 0, 1).applyQuaternion(q.quaternion); _q.setFromUnitVectors(_l, _v2.set(0, Math.sign(_l.y) || 1, 0)); _q2.identity().slerp(_q, k * .93); q.quaternion.premultiply(_q2); q.position.applyQuaternion(_q2); } /* převáží se na plocho */ q.position.add(F.position); const lo = q.position.y - .3 * Math.abs(_l.set(0, 1, 0).applyQuaternion(q.quaternion).y) - .25 * Math.abs(_l.set(1, 0, 0).applyQuaternion(q.quaternion).y); if (lo < .03) q.position.y += .03 - lo;
  }
  // zásah: směr rány -> místo na těle
  wound(z, o) { const s = rand(-1, 1), p = _v1.set(...({ U: Math.random() < .5 ? [.075 * Math.sign(s), 1.72, -.13] : [.17 * Math.sign(s), 1.5, -.06], L: [.17, 1.25 + s * .13, -.09], R: [-.17, 1.25 + s * .13, -.09], D: [s * .07, 1.17 + s * .08, -.17] })[z]).applyMatrix4(this.root.matrixWorld); Dmg.add(this.root, p.clone(), o, [this.weapon, this.shield], .3); }
  smear(y, r, mud, n = 1) { for (let i = 0; i < n; i++) { if (this.fall) { _v1.copy(pick(this.fall.p)); _v1.y = .05; } else _v1.set(rand(-.2, .2), y + rand(-.12, .12), rand(-.22, .2)).applyMatrix4(this.root.matrixWorld); Dmg.add(this.root, _v1.clone(), { r, mud }, [this.weapon, this.shield], .25); } }
  bloody(k) { Dmg.add(this.weapon, _v1.set(0, lerp(this.weapon.userData.base, this.weapon.userData.tip, rand(.55, .85)), 0).applyMatrix4(this.weapon.matrixWorld).clone(), { r: .2, blood: k }, [], 0); }
  scar(k) { if (this.shield) Dmg.add(this.shield, _v1.set(rand(-.18, .18), rand(-.16, .24), -.06).applyMatrix4(this.shield.matrixWorld).clone(), { r: .11, dent: k }, [], .2); }
  release() { // padlý pustí zbraň: dva konce spojené tyčí, dopadne a převrátí se sama
    const w = this.weapon, U = w.userData, p = new V3(), q = new Q(); this.root.updateMatrixWorld(true); w.matrixWorld.decompose(p, q, _v2); const Y = new V3(0, 1, 0).applyQuaternion(q), e = [U.off || -.15, U.tip], P = e.map(k => p.clone().addScaledVector(Y, k)), s = new V3(rand(-.5, .5), .4, rand(-.5, .5)), t = new V3(rand(-1, 1), 0, rand(-1, 1)).setLength(rand(.5, 1.1));
    this.dropP = { P, O: P.map((v, i) => v.clone().addScaledVector(s, -1 / 120).addScaledVector(t, i ? -1 / 120 : 1 / 240)), X: new V3(1, 0, 0).applyQuaternion(q), e, len: e[1] - e[0], n: 0, t: 0, acc: 0 };
  }
  fallWeapon(dt) {
    const D = this.dropP, w = this.weapon, h = 1 / 120, [A, B] = D.P; D.acc = D.t > 3 ? 0 : Math.min(D.acc + dt, .06); D.t += dt;
    while (D.acc >= h) { D.acc -= h; D.P.forEach((v, i) => { const o = D.O[i], vx = (v.x - o.x) * .999, vy = (v.y - o.y) * .999, vz = (v.z - o.z) * .999; o.copy(v); v.x += vx; v.y += vy - 9.8 * h * h; v.z += vz; });
      _v1.subVectors(B, A); const k = (_v1.length() - D.len) / D.len / 2 || 0; A.addScaledVector(_v1, k); B.addScaledVector(_v1, -k);
      D.P.forEach((v, i) => { if (v.y >= .035) return; const o = D.O[i], vy = (v.y - o.y) / h; v.y = .035; o.y = vy < -.7 ? .035 + vy * .22 * h : .035; o.x += (v.x - o.x) * .12; o.z += (v.z - o.z) * .12; if (vy < -.7 && D.n < 3) this.onDrop?.(++D.n); }); }
    _v1.subVectors(B, A).normalize(); const X = D.X.addScaledVector(_v1, -D.X.dot(_v1)); if (Math.abs(_v1.y) < .3 && D.n) { _v2.set(_v1.z, 0, -_v1.x).normalize(); if (_v2.dot(X) < 0) _v2.negate(); X.lerp(_v2, 1 - Math.exp(-9 * dt)); } X.normalize(); // naplocho
    _m.makeBasis(X, _v1, _v3.crossVectors(X, _v1)).setPosition(_v2.copy(A).addScaledVector(_v1, -D.e[0])); this.root.updateMatrixWorld(true); _m.premultiply(_m2.copy(this.root.matrixWorld).invert()); _m.decompose(w.position, w.quaternion, _v2); w.updateMatrix();
  }
}
const _v1 = new V3(), _v2 = new V3(), _v3 = new V3();

class FPRig { // ruce a zbraň v pohledu první osoby: stejný model jako u postav, jen předloktí a dlaně
  constructor(spec) {
    const R = this.root = new T3.Group(), tier = spec.armor, half = s => ['paze', 'ohb', 'loket', 'zap', 'ruka', 'prst', 'clan', 'palec'].map(n => n + s);
    const D = this.body = new Telo.Kostra(tier, spec.arms, false, [...half('R'), ...half('L')]); R.add(D.root); D.mesh.userData.kostra = D;
    this.weapon = buildWeapon(spec.weapon); if (spec.weapon === 'sekera' || spec.weapon === 'kladivo') { const w = this.weapon, d = .3; w.children.forEach(m => { m.position.y -= d; }); w.userData.tip -= d; w.userData.base -= d; } /* držení blíž k hlavě, aby byla vidět */ R.add(this.weapon);
    if (WEAPONS[spec.weapon].type === 'one') { this.shield = buildShield(spec.arms); this.shield.scale.setScalar(.66); R.add(this.shield); }
    const b = this.boot = new T3.Group(), L = this.shin = new Telo.Kostra(tier, spec.arms, false, ['lytR', 'nohaR', 'spicR', 'kolR']); b.add(L.root); { const { b: B } = L, K = Telo.K, q = B.nohaR.quaternion.setFromEuler(new T3.Euler(1.35, 0, 0)), d = K.nohaR.clone().sub(K.lytR); B.spicR.quaternion.copy(q); B.nohaR.position.set(0, 0, 0); L.joint('spicR', 'nohaR'); const f = Telo.frame(new Q(), new V3(-.05, .72, -1), new V3(1, 0, 0)).multiply(Telo.rest(d, new V3(1, 0, 0))); B.lytR.quaternion.copy(f); B.lytR.position.copy(d).applyQuaternion(f).negate(); for (const n in B) if (n !== 'nohaR' && n !== 'spicR' && n !== 'lytR') { B[n].quaternion.copy(f); B[n].position.copy(K[n]).sub(K.lytR).applyQuaternion(f).add(B.lytR.position); } } /* zbytek nohy drží u holeně, jinak se okraje natáhnou */ R.add(b);
    bake(this.weapon); this.shield && bake(this.shield);
    R.traverse(m => { m.castShadow = false; m.frustumCulled = false; }); this.off = new V3(-.04, -.06, -.17); this.sho = [new V3(.27, -.4, .06), new V3(-.27, -.4, .06)];
  }
  set(P, sh, m) {
    const w = this.weapon, s = this.shield, D = this.body; D.dt = m.dt ?? 9; w.position.copy(P.p); if (m.br) w.position.y += m.br; w.quaternion.copy(P.q); w.updateMatrix(); if (s) { s.position.copy(sh.p).multiplyScalar(1); s.position.x = s.position.x * .8 - .13; s.position.y = s.position.y * .7 - .13; s.position.z -= .08; s.quaternion.copy(sh.q); s.updateMatrix(); }
    for (let i = 0; i < 2; i++) { const own = i && s, q = own ? s : w; _G.set(own ? .03 : 0, own ? -.02 : i ? w.userData.off || -.12 : 0, own ? .11 : 0).applyMatrix4(q.matrix); _Y.set(0, 1, 0).applyQuaternion(q.quaternion); _X.set(own ? 0 : 1, 0, own ? -1 : 0).applyQuaternion(q.quaternion); const k = i ? -1 : 1, S = D.b[i ? 'pazeL' : 'pazeR'].position.copy(this.sho[i]); _pole[i].set(k * .6, -1, .1); D.wrist(i, _G, _Y, _X, _pole[i], _W[i]);
      const d = _W[i].distanceTo(S); if (d > REACH) S.addScaledVector(_l.subVectors(_W[i], S), 1 - REACH / d); D.arm(i, _W[i], _Y, _pole[i]); }
    this.boot.visible = m.kick > .02; this.boot.position.set(.06, lerp(-1.1, -.32, m.kick), lerp(-.3, -1.05, m.kick));
  }
}

Object.assign(FPRig.prototype, { bloody: Knight.prototype.bloody, scar: Knight.prototype.scar, smear() { }, wound(z, o) { const B = this.body, i = z === 'L' ? 1 : z === 'R' ? 0 : Math.random() * 2 | 0, a = B.b[i ? 'loketL' : 'loketR'].position, b = B.b[i ? 'rukaL' : 'rukaR'].position; Dmg.add(this.root, _v1.lerpVectors(a, b, rand(.35, .85)).add(_v2.set(0, .05, 0)).applyMatrix4(this.root.matrixWorld).clone(), { ...o, r: .13 }, [this.weapon, this.boot], .2); } });

class Trail { // stopa čepele
  constructor(scene, color = '#ffffff') { this.n = 12; const g = this.g = new T3.BufferGeometry(), n = this.n; this.p = new Float32Array(n * 6); this.a = new Float32Array(n * 2); const ix = []; for (let i = 0; i < n - 1; i++) { const a = i * 2; ix.push(a, a + 1, a + 2, a + 2, a + 1, a + 3); } g.setIndex(ix); g.setAttribute('position', new T3.BufferAttribute(this.p, 3)); g.setAttribute('al', new T3.BufferAttribute(this.a, 1)); this.on = 0;
    this.m = new T3.Mesh(g, new T3.ShaderMaterial({ transparent: true, depthWrite: false, side: T3.DoubleSide, uniforms: { c: { value: new T3.Color(color) } }, vertexShader: 'attribute float al;varying float a;void main(){a=al;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'varying float a;uniform vec3 c;void main(){gl_FragColor=vec4(c,a);}' })); this.m.frustumCulled = false; scene.add(this.m); }
  update(w, active, dt) {
    this.on += ((active ? 1 : 0) - this.on) * Math.min(1, dt * 22); const { p, a, n } = this; p.copyWithin(6, 0, (n - 1) * 6); a.copyWithin(2, 0, (n - 1) * 2); _v1.set(0, w.userData.base, 0).applyMatrix4(w.matrixWorld).toArray(p, 0); _v1.set(0, w.userData.tip, 0).applyMatrix4(w.matrixWorld).toArray(p, 3);
    a[0] = .02 * this.on; a[1] = .42 * this.on; for (let i = 2; i < n * 2; i++) a[i] *= .8; this.g.attributes.position.needsUpdate = this.g.attributes.al.needsUpdate = true;
  }
}
