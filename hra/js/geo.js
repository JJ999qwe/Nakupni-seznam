'use strict';
// Tvary: tažení průřezů podél osy Y. Průřez = [y, půlšířka, hloubka vpředu (-z), hloubka vzadu, posun z].
// o: seg, sub (zjemnění), e (2 = elipsa, víc = hranatější), arc [od, do], ridge (hřbet vpředu), roll (zahnutý okraj), f(úhel, v) -> násobek poloměru
function loft(S, o = {}) {
  const seg = o.seg || 28, sub = o.sub ?? 4, e = 2 / (o.e || 2), [a0, a1] = o.arc || [-Math.PI, Math.PI]; let R = [];
  const cr = (a, b, c, d, t) => .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t * t * t);
  S = S.map(s => [s[0], s[1], s[2], s[3] ?? s[2], s[4] || 0]);
  for (let i = 0; i < S.length - 1; i++) { const A = S[Math.max(0, i - 1)], B = S[i], C = S[i + 1], D = S[Math.min(S.length - 1, i + 2)]; for (let k = 0; k < sub; k++) R.push(B.map((_, q) => cr(A[q], B[q], C[q], D[q], k / sub))); } R.push(S[S.length - 1]);
  const n0 = R.length; if (o.roll) { const t = o.roll, dy = Math.sign(S[1][0] - S[0][0]) || 1, g = (r, y, d) => [r[0] + y, r[1] + d, r[2] + d, r[3] + d, r[4]]; const a = R[0], b = R[n0 - 1]; R = [g(a, t * 1.2 * dy, -t), g(a, -t * .4 * dy, -t * .3), g(a, -t * .3 * dy, t), g(a, t * .8 * dy, t * 1.1), g(a, t * 2 * dy, 0), ...R.slice(1, -1), g(b, -t * 2 * dy, 0), g(b, -t * .8 * dy, t * 1.1), g(b, t * .3 * dy, t), g(b, t * .4 * dy, -t * .3), g(b, -t * 1.2 * dy, -t)]; }
  const p = [], u = [], ix = [], y0 = S[0][0], y1 = S[S.length - 1][0], flip = y1 < y0;
  for (const r of R) { const v = clamp((r[0] - y0) / (y1 - y0), 0, 1); for (let j = 0; j <= seg; j++) { const a = lerp(a0, a1, j / seg), s = Math.sin(a), c = Math.cos(a), k = o.f ? o.f(a, v) : 1; let x = Math.sign(s) * Math.pow(Math.abs(s), e) * r[1] * k, z = -Math.sign(c) * Math.pow(Math.abs(c), e) * (c > 0 ? r[2] : r[3]) * k; if (o.ridge) z -= o.ridge * Math.exp(-(a * a) / .02) * Math.sin(Math.min(1, v * 1.2) * 3.14); p.push(x, r[0], z + r[4]); u.push(.5 - a / Math.PI, flip ? 1 - v : v); } }
  for (let i = 0; i < R.length - 1; i++) for (let j = 0; j < seg; j++) { const a = i * (seg + 1) + j, b = a + seg + 1; flip ? ix.push(a, a + 1, b, b, a + 1, b + 1) : ix.push(a, b, a + 1, b, b + 1, a + 1); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(u, 2)); g.setIndex(ix); g.computeVertexNormals();
  g.userData.size = [Math.PI * S.reduce((a, r) => a + r[1] + (r[2] + r[3]) / 2, 0) / S.length, Math.abs(y1 - y0)]; // přibližný obvod a výška v metrech
  if (!o.arc) { const N = g.attributes.normal; for (let i = 0; i < R.length; i++) { const a = i * (seg + 1), b = a + seg, v = new THREE.Vector3(N.getX(a) + N.getX(b), N.getY(a) + N.getY(b), N.getZ(a) + N.getZ(b)).normalize(); N.setXYZ(a, v.x, v.y, v.z); N.setXYZ(b, v.x, v.y, v.z); } }
  return g;
}
function merge(list) { // spojí geometrie do jedné kvůli počtu vykreslení
  list = list.map(g => g.index ? g.toNonIndexed() : g); const g = new THREE.BufferGeometry(), keys = ['position', 'normal', 'uv']; if (list.every(x => x.attributes.color)) keys.push('color');
  for (const k of keys) { const n = list[0].attributes[k].itemSize, a = new Float32Array(list.reduce((s, x) => s + x.attributes[k].count * n, 0)); let o = 0; for (const x of list) { a.set(x.attributes[k].array, o); o += x.attributes[k].array.length; } g.setAttribute(k, new THREE.BufferAttribute(a, n)); } return g;
}
function bodyH(g, h) { const p = g.attributes.position, a = new Float32Array(p.count); for (let i = 0; i < p.count; i++) a[i] = 10 + h + p.getY(i); g.setAttribute('bh', new THREE.BufferAttribute(a, 1)); } // výška na stojícím těle
function bake(root, keep = [], h) { // sloučí všechny díly skupiny se stejným materiálem; skupiny v keep zůstanou pohyblivé
  root.updateMatrixWorld(true); const inv = root.matrixWorld.clone().invert(), by = new Map(), del = [], walk = o => { for (const c of o.children) { if (keep.includes(c)) continue; if (c.isMesh) { const k = c.material.uuid; by.has(k) || by.set(k, { m: c.material, l: [] }); by.get(k).l.push(c.geometry.clone().applyMatrix4(inv.clone().multiply(c.matrixWorld))); } walk(c); } };
  walk(root); for (const c of [...root.children]) if (!keep.includes(c)) root.remove(c); for (const { m, l } of by.values()) { const o = new THREE.Mesh(merge(l), m); if (h !== undefined) bodyH(o.geometry, h); o.castShadow = o.receiveShadow = true; root.add(o); } return root;
}
