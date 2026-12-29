'use strict';
// Obličeje: hlava složená z hladce spojených tvarů (lebka, čelist, nos, rty, víčka), vousy z pramínků, mrkání a mimika.
const FACES = { // tvar: jaw, nose, noseW, brow, cheek, lip, age | barvy: skin, hair, eye | vous: full, short, stache, stubble, none
  hrac: { jaw: 1.05, nose: 1, noseW: 1, brow: 1.05, cheek: 1, lip: 1, age: .25, skin: '#b88a70', hair: '#4a3020', eye: '#5b6b4a', beard: 'short', seed: 3 },
  vavra: { jaw: .9, nose: .92, noseW: .95, brow: .75, cheek: .95, lip: 1.12, age: 0, skin: '#c49a80', hair: '#8f6638', eye: '#62727c', beard: 'stubble', freckles: 1, seed: 11 },
  ota: { jaw: 1.2, nose: 1.12, noseW: 1.4, brow: 1.3, cheek: 1.15, lip: .95, age: .5, skin: '#a97a60', hair: '#2b1d15', eye: '#4a3320', beard: 'full', soot: 1, seed: 23 },
  jindra: { jaw: .98, nose: 1.15, noseW: .88, brow: 1, cheek: 1.12, lip: .9, age: .3, skin: '#b88a70', hair: '#6b3a1e', eye: '#5c6f6c', beard: 'stache', scar: 1, seed: 31 },
  matous: { jaw: 1.24, nose: 1.05, noseW: 1.3, brow: 1.35, cheek: 1.05, lip: .9, age: .45, skin: '#b07f62', hair: '#7a3f1d', eye: '#5c7a5a', beard: 'full', scar: 1, seed: 61 },
  bernard: { jaw: 1.02, nose: 1.18, noseW: 1.15, brow: 1.2, cheek: 1.08, lip: .8, age: 1, skin: '#b18a74', hair: '#9d968c', eye: '#60747c', beard: 'full', seed: 47 }
};
const EYE_P = { x: .031, y: .005, z: -.0735, r: .0125 };
const Face = (() => {
  const T = THREE, { hypot, exp, abs, max, min, sin, cos, sqrt, PI } = Math, ss = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }, G = (x, y, a, b, r, s) => exp(-(((x - a) / r) ** 2) - ((y - b) / s) ** 2);
  const smin = (a, b, k) => { const h = max(k - abs(a - b), 0) / k; return min(a, b) - h * h * k * .25; }, smax = (a, b, k) => -smin(-a, -b, k);
  const ell = (x, y, z, a, b, c, r, s, t) => { x -= a; y -= b; z -= c; const k0 = hypot(x / r, y / s, z / t), k1 = hypot(x / (r * r), y / (s * s), z / (t * t)); return k1 < 1e-6 ? -min(r, s, t) : k0 * (k0 - 1) / k1; };
  const cap = (x, y, z, a, b, c, d, e, f, r, q) => { const u = d - a, v = e - b, w = f - c, h = clamp(((x - a) * u + (y - b) * v + (z - c) * w) / (u * u + v * v + w * w), 0, 1); return hypot(x - a - u * h, y - b - v * h, z - c - w * h) - lerp(r, q, h); };
  const hash = (x, y, z) => { const s = sin(x * 127.1 + y * 311.7 + z * 74.7) * 43758.5453; return s - Math.floor(s); };
  const noise = (x, y, z) => { const i = Math.floor(x), j = Math.floor(y), k = Math.floor(z), f = t => t * t * (3 - 2 * t), u = f(x - i), v = f(y - j), w = f(z - k), m = (a, b) => lerp(lerp(hash(i, a, b), hash(i + 1, a, b), u), 0, 0); return lerp(lerp(m(j, k), m(j + 1, k), v), lerp(m(j, k + 1), m(j + 1, k + 1), v), w); };
  // vzdálenost od povrchu hlavy; předek je -z, střed zhruba mezi ušima
  function sdf(o, X, y, z) {
    const x = abs(X), J = o.jaw, N = o.nose, W = o.noseW, B = o.brow, C = o.cheek;
    let d = ell(x, y, z, 0, .035, .012, .0765, .082, .096);
    d = smin(d, ell(x, y, z, 0, -.022, -.026, .061, .082, .061), .03);
    d = smin(d, ell(x, y, z, 0, -.064, -.024, .05 * J, .042, .057), .024); d = smin(d, ell(x, y, z, .044 * J, -.058, .002, .017, .026, .024), .03);
    d = smin(d, ell(x, y, z, 0, -.0955, -.0705, .0205 * J, .0135, .0145), .02); d = smin(d, cap(x, y, z, 0, -.09, .018, 0, -.22, .025, .05, .056), .028);
    d = smin(d, ell(x, y, z, .046, -.014, -.057, .0165 * C, .0115 * C, .0185 * C), .02);
    d = smax(d, -ell(x, y, z, .0305, .0045, -.1035, .0205, .0135, .0195), .014); // očnice
    d = smax(d, -ell(x, y, z, .051, -.046, -.0885, .013, .019, .011), .03); // propadlé tváře
    d = smin(d, cap(x, y, z, .007, .0215, -.0885, .0445, .0245, -.0705, .0062 * B, .0052 * B), .012);
    d = smin(d, ell(x, y, z, 0, -.0555, -.076, .029, .02, .0165), .016);
    d = smin(d, cap(x, y, z, 0, .017, -.0875, 0, -.024, -.1035 - (N - 1) * .02, .0052, .0068 * sqrt(W)), .011);
    d = smin(d, ell(x, y, z, 0, -.0275, -.1065 - (N - 1) * .026, .0088 * W, .0076, .0094), .007); d = smin(d, ell(x, y, z, .0112 * W, -.0308, -.0965 - (N - 1) * .015, .0062, .0056, .0088), .005);
    d = smax(d, -ell(x, y, z, .0062 * W, -.0372, -.105 - (N - 1) * .02, .0034, .0034, .005), .003);
    const L = o.lip; d = smin(d, cap(x, y, z, .003, -.0513, -.0925, .021, -.0562, -.0835, .0036 * L, .0018), .004); d = smin(d, cap(x, y, z, 0, -.0606, -.0912, .018, -.0573, -.0835, .0045 * L, .002), .004);
    d = smax(d, -cap(x, y, z, 0, -.0558, -.0985, .023, -.0566, -.088, .0011, .0008), .0022); d = smax(d, -cap(x, y, z, 0, -.041, -.0985, 0, -.0475, -.0985, .0022, .0026), .005); d = smax(d, -ell(x, y, z, 0, -.0715, -.0975, .016, .004, .0055), .009);
    d = smin(d, hypot(x - EYE_P.x, y - EYE_P.y, z - EYE_P.z) - EYE_P.r - .0013, .0045);
    if (o.age) { const f = ss(.034, .044, y) * ss(.085, .07, y) * ss(.06, .03, x) * (z < 0 ? 1 : 0); d += max(0, sin(y * 640 + sin(x * 60) * .9)) ** 5 * .0011 * o.age * f; d += .0016 * (.4 + o.age) * exp(-((cap(x, y, z, .0165, -.034, -.0935, .034, -.062, -.076, 0, 0) / .0032) ** 2)); d += .0009 * o.age * exp(-((cap(x, y, z, .019, -.0095, -.087, .041, -.0115, -.076, 0, 0) / .0025) ** 2)); d += .0012 * o.age * exp(-((cap(x, y, z, .0055, .024, -.1, .0065, .035, -.098, 0, 0) / .002) ** 2)); }
    return d;
  }
  const ray = (o, dx, dy, dz) => { let t = .19, i = 0; for (; i < 34; i++) { const d = sdf(o, dx * t, dy * t, dz * t); t -= d * .8; if (d < 9e-5) break; } return [dx * t, dy * t, dz * t]; };
  const front = (o, x, y) => { let z = -.14; for (let i = 0; i < 26; i++) { const d = sdf(o, x, y, z); z += d * .85; if (d < 6e-5 || z > 0) break; } return z; };
  const nrm = (o, x, y, z) => { const e = .0006, d = sdf(o, x, y, z), a = sdf(o, x + e, y, z) - d, b = sdf(o, x, y + e, z) - d, c = sdf(o, x, y, z + e) - d, l = hypot(a, b, c) || 1; return [a / l, b / l, c / l]; };
  const beardD = (o, x, y, z) => { // kde rostou vousy, 0 až 1
    if (z > .03 || o.beard === 'none') return 0; const a = abs(x), line = lerp(-.05, .0, ss(.028, .072, a)); let j = ss(line + .003, line - .009, y) * (1 - ss(.026, .021, a) * ss(-.0735, -.069, y)) * ss(-.135, -.115, y), m = ss(-.0405, -.0425, y) * ss(-.0515, -.0495, y) * ss(.034, .027, a);
    if (a < .034 && y > -.0665 && y < -.0495) j *= ss(.0215, .027, a); const soul = ss(.007, .004, a) * ss(-.066, -.068, y) * ss(-.082, -.076, y); return o.beard === 'stache' ? max(m, soul * .8, j * .16) : max(j, m, soul); };
  const browD = (x, y) => { const a = abs(x), c = .0265 + .0035 * sin(ss(.008, .05, a) * 2.6); return ss(.0075, .013, a) * ss(.05, .043, a) * exp(-(((y - c) / (.0034 - .0012 * ss(.02, .05, a))) ** 2)) * 1.05; };
  function color(o, x, y, z, S) {
    const a = abs(x), n = noise(x * 90 + o.seed, y * 90, z * 90), f = noise(x * 420, y * 420 + o.seed, z * 420), c = S.skin.clone().multiplyScalar(.86 + n * .2 + f * .08), k = (q, w) => c.lerp(q, clamp(w, 0, 1)), fr = ss(0, -.05, z);
    k(S.red, .42 * fr * (G(x, y, 0, -.028, .015, .012) + .75 * G(a, y, .044, -.022, .02, .016)) + .1); k(S.shade, fr * (.42 * G(a, y, .029, -.0075, .015, .005) + .4 * G(a, y, .0165, .006, .006, .01) + .3 * G(a, y, .03, .0165, .017, .005))); k(S.pale, .16 * fr * ss(.03, .06, y));
    k(S.shade, (.25 + .35 * o.age) * exp(-((cap(x, y, z, .0165, -.034, -.0935, .034, -.062, -.076, 0, 0) / .004) ** 2)));
    if (o.freckles) k(S.freck, .5 * ss(.62, .8, noise(x * 330, y * 330, z * 330 + 9)) * fr * G(a, y, .022, -.016, .035, .02));
    const lip = z < -.07 && a < .0235 ? ss(.0235, .018, a) * ss(-.0668, -.0645, y + a * .12) * ss(-.0485, -.0502, y + a * .2) : 0; k(S.lip, lip * .72); if (z < -.07) k(S.hole, .9 * G(a, y, .0066 * o.noseW, -.0362, .0032, .0022));
    const b = beardD(o, x, y, z), st = o.beard === 'stubble' ? .3 : o.beard === 'short' ? .7 : .82; k(S.hair, b * st * (.75 + f * .4)); k(S.hair, browD(x, y) * fr * .62);
    if (o.soot) k(S.soot, .55 * ss(.5, .8, noise(x * 34 + 4, y * 34, z * 34)) * (.4 + fr)); if (o.scar) k(S.pale, .8 * fr * exp(-((cap(x, y, z, .036, -.004, -.075, .05, -.042, -.06, 0, 0) / .0013) ** 2)) * (x > 0 ? 1 : 0)); return c;
  }
  const open = (x, y, z) => { // čelist dolů: otočení kolem kloubu u ucha
    const a = abs(x), w = lerp(ss(-.0553, -.0572, y), ss(-.015, -.08, y), ss(.015, .032, a)) * ss(-.16, -.112, y) * ss(.03, -.02, z), t = .2 * w, Y = y + .012, Z = z - .012; return [0, Y * cos(t) + Z * sin(t) - Y, -Y * sin(t) + Z * cos(t) - Z]; };
  const frown = (x, y, z) => { const a = abs(x), g = G(a, y, .014, .0255, .019, .011) * ss(-.03, -.06, z), u = G(a, y, .017, -.043, .014, .011) * ss(-.05, -.08, z); return [-Math.sign(x) * .0022 * g, -.0052 * g + .0024 * u, -.0012 * g]; };
  function build(o, Q) {
    const P = [], N = [], C = [], I = [], M = [[], [], []], S = {}, tone = (h, m) => new T.Color(h).multiply(new T.Color(m)); S.skin = new T.Color(o.skin); S.red = tone(o.skin, '#f2a293'); S.shade = tone(o.skin, '#b3908a'); S.pale = S.skin.clone().lerp(new T.Color('#e8c4a8'), .5); S.freck = tone(o.skin, '#a8683f'); S.lip = tone(o.skin, '#cf8a82'); S.hole = new T.Color('#120605'); S.hair = new T.Color(o.hair); S.soot = new T.Color('#1a130f');
    const add = (p, n, c, bl) => { P.push(...p); N.push(...n); C.push(c.r, c.g, c.b); M[0].push(...(bl || [0, 0, 0])); M[1].push(...open(...p)); M[2].push(...frown(...p)); return P.length / 3 - 1; };
    const nu = Q ? 156 : 92, nv = Q ? 132 : 78, R = [.0215, .0152], MR = [.0285, .0135], MY = -.0563;
    for (let j = 0; j <= nv; j++) { const s = (j / nv - .5) * PI, e = s + .3 * (sin(2 * (s + .32)) - sin(.64)) * -.62 * cos(s), ce = cos(clamp(e, -PI / 2, PI / 2)), se = sin(clamp(e, -PI / 2, PI / 2)); for (let i = 0; i <= nu; i++) { const t = (i / nu - .5) * 2 * PI, a = t - .6 * sin(t); const p = ray(o, sin(a) * ce, se, -cos(a) * ce), n = nrm(o, ...p), c = color(o, ...p, S); if (p[2] < -.05 && hypot((abs(p[0]) - EYE_P.x) / R[0], (p[1] - EYE_P.y) / R[1]) < .8) p[2] += .017; if (p[2] < -.05 && hypot(p[0] / MR[0], (p[1] - MY) / MR[1]) < .8) { p[2] += .015; c.copy(S.hole); } add(p, n, c); } }
    for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const a = j * (nu + 1) + i, b = a + nu + 1; I.push(a, b, a + 1, b, b + 1, a + 1); }
    // víčka: hustší síť kolem oka, okraj se při mrknutí zavře
    const nr = Q ? 9 : 6, ns = Q ? 40 : 26; for (const s of [-1, 1]) { const base = P.length / 3; for (let r = 0; r <= nr; r++) for (let q = 0; q <= ns; q++) { const f = q / ns * 2 * PI, cf = cos(f), sf = sin(f), v = max(0, r - 1) / (nr - 1), at = (hu, hl) => { const ix = cf * .0148, iy = (sf >= 0 ? hu : -hl) * abs(sf) ** .85 + cf * .0006, x = EYE_P.x + lerp(ix, cf * R[0], v), y = EYE_P.y + lerp(iy, sf * R[1], v); let z = front(o, x, y) - .00012; if (r === 0) z += .0021; return [x, y, z]; };
      const p = at(.0050 - .0009 * o.age, .0047), k = at(-.0038, .0044), n = nrm(o, ...p), c = color(o, ...p, S); if (r < 2) c.lerp(sf > -.1 ? S.hole : S.red, sf > -.1 ? .75 : .5); else c.lerp(S.shade, .3 * (1 - v)); p[0] *= s; n[0] *= s; add(p, n, c, [k[0] * s - p[0], k[1] - p[1], k[2] - p[2]]); }
      for (let r = 0; r < nr; r++) for (let q = 0; q < ns; q++) { const a = base + r * (ns + 1) + q, b = a + ns + 1; s > 0 ? I.push(a, a + 1, b, b, a + 1, b + 1) : I.push(a, b, a + 1, b, b + 1, a + 1); } }
    { const mr = Q ? 11 : 7, ms = Q ? 52 : 32, base = P.length / 3; for (let r = 0; r <= mr; r++) for (let q = 0; q <= ms; q++) { const f = (q + .5) / ms * 2 * PI, cf = cos(f), sf = sin(f), v = max(0, r - 1) / (mr - 1), x = lerp(cf * .0208, cf * MR[0], v), y = MY + lerp(-cf * cf * .0009 + Math.sign(sf) * .00012, sf * MR[1], v); let z = front(o, x, y) - .0001; if (r === 0) z += .009; else if (r === 1) z += .0009;
      const p = [x, y, z], n = nrm(o, ...p), c = color(o, ...p, S); if (r < 1) c.copy(S.hole); else if (r < 2) c.lerp(S.hole, .7); add(p, n, c); const w = sf < 0 ? (1 - cf * cf) ** .4 : ss(.0225, .0285, abs(x)) * .3, t = .2 * lerp(w, ss(-.0553, -.0572, y), v * v), Y = y + .012, Z = z - .012, m = M[1], L = m.length; m[L - 2] = Y * cos(t) + Z * sin(t) - Y; m[L - 1] = -Y * sin(t) + Z * cos(t) - Z; }
      for (let r = 0; r < mr; r++) for (let q = 0; q < ms; q++) { const a = base + r * (ms + 1) + q, b = a + ms + 1; I.push(a, a + 1, b, b, a + 1, b + 1); }
      const tb = P.length / 3, tc = new T.Color('#b5a68c').multiplyScalar(.75); for (let q = 0; q <= 24; q++) { const x = (q / 24 - .5) * .034, z = -.0815 + x * x * 26, k = q % 3 === 0 ? .55 : 1; for (const y of [-.05, -.0592]) { add([x, y, z], [x * 20, 0, -1], tc.clone().multiplyScalar(k)); M[1].splice(-3, 3, 0, 0, 0); } if (q < 24) { const a = tb + q * 2; I.push(a, a + 1, a + 2, a + 2, a + 1, a + 3, a, a + 2, a + 1, a + 2, a + 3, a + 1); } } }
    const geo = (p, n, c, ix, m) => { const g = new T.BufferGeometry(), F = a => new T.Float32BufferAttribute(a, 3); g.setAttribute('position', F(p)); g.setAttribute('normal', F(n)); g.setAttribute('color', F(c)); g.setAttribute('uv', new T.Float32BufferAttribute(new Float32Array(p.length / 3 * 2), 2)); ix && g.setIndex(ix); g.morphAttributes.position = m.map(F); g.morphTargetsRelative = true; return g; };
    // vousy a obočí: zužující se pramínky
    const hp = [], hn = [], hc = [], hm = [[], [], []], len = { full: .021, short: .0058, stache: .0115, stubble: .0022, none: 0 }[o.beard], want = o.beard === 'stubble' ? 420 : o.beard === 'short' ? 3400 : 2900, tot = Q ? want : want >> 1; let R1 = o.seed; const rnd = () => (R1 = (R1 * 16807) % 2147483647) / 2147483647; for (let i = 0; i < 9; i++) rnd();
    const strand = (p, n, d, l, w, col) => { const t = new T.Vector3(...d).cross(new T.Vector3(...n)).normalize().multiplyScalar(w), b = [], mid = [0, 1, 2].map(k => p[k] + d[k] * l * .5 + n[k] * l * .22), end = [0, 1, 2].map(k => p[k] + d[k] * l + n[k] * l * .1), sh = (q, s) => [q[0] + t.x * s, q[1] + t.y * s, q[2] + t.z * s]; const p0 = [p[0] - n[0] * .0008, p[1] - n[1] * .0008, p[2] - n[2] * .0008]; b.push(sh(p0, 1), sh(p0, -1), sh(mid, .9), sh(mid, .9), sh(p0, -1), sh(mid, -.9), sh(mid, .9), sh(mid, -.9), end); const mo = open(...p), mf = frown(...p); for (const q of b) { hp.push(...q); hn.push(...n); const k = q === end ? 1.25 : 1; hc.push(col.r * k, col.g * k, col.b * k); hm[0].push(0, 0, 0); hm[1].push(...mo); hm[2].push(...mf); } };
    const hcol = () => { const c = S.hair.clone().multiplyScalar(.65 + rnd() * .8); if (o.age > .7) c.lerp(new T.Color(rnd() > .5 ? '#d8d2c8' : '#57524b'), rnd() * .6); return c; };
    if (len) for (let i = 0, k = 0; i < tot && k < tot * 14; k++) { const a = (rnd() - .5) * 3.6, e = -.1 - rnd() * 1.1, p = ray(o, sin(a) * cos(e), sin(e), -cos(a) * cos(e)); if (rnd() > beardD(o, ...p)) continue; i++; const n = nrm(o, ...p), up = p[1] > -.052 && abs(p[0]) < .034, sd = Math.sign(p[0]) || 1, d = up ? [sd * .85, -.6, -.1] : [sd * .1 - p[0] * 3, -1, .12 - n[2] * -.15], q = d[0] * n[0] + d[1] * n[1] + d[2] * n[2]; for (let u = 0; u < 3; u++) d[u] = d[u] - n[u] * q * .85 + (rnd() - .5) * .3; const m = hypot(...d), l = len * (up ? .55 : lerp(.45, 1.25, ss(-.045, -.1, p[1]))) * (.7 + rnd() * .6); strand(p, n, d.map(v => v / m), l, o.beard === 'stubble' ? .0003 : o.beard === 'short' ? .0005 : .00075, hcol()); }
    for (let i = 0; i < (Q ? 420 : 200); i++) { const a = .009 + rnd() * .041, s = i % 2 ? 1 : -1, y = .0265 + .0035 * sin(ss(.008, .05, a) * 2.6) + (rnd() - .5) * .0055 * (1 - ss(.02, .055, a) * .6), z = front(o, a, y); if (z > -.02) continue; const p = [a * s, y, z], n = nrm(o, ...p), d = [s * .95, a < .017 ? .75 : a < .036 ? .2 : -.3, a * 9]; const m = hypot(...d); strand(p, n, d.map(v => v / m), .006 + rnd() * .003, .00042, hcol()); }
    return { skin: geo(P, N, C, I, M), hair: geo(hp, hn, hc, null, hm) };
  }
  const eyeMat = {}, eyeTex = c => eyeMat[c] ||= (() => { const v = document.createElement('canvas'); v.width = v.height = 128; const g = v.getContext('2d'), rg = (r0, r1, a) => { const q = g.createRadialGradient(64, 64, r0, 64, 64, r1); a.forEach(([t, k]) => q.addColorStop(t, k)); return q; }; g.fillStyle = rg(20, 64, [[0, '#cfc6ba'], [.6, '#b9a79a'], [1, '#8d6257']]); g.fillRect(0, 0, 128, 128); g.strokeStyle = 'rgba(150,50,40,.3)'; for (let i = 0; i < 16; i++) { const a = i * 2.4; g.beginPath(); g.moveTo(64 + cos(a) * 62, 64 + sin(a) * 62); g.lineTo(64 + cos(a + .2) * 40, 64 + sin(a + .15) * 40); g.stroke(); }
    g.beginPath(); g.arc(64, 64, 30, 0, 7); g.fillStyle = rg(10, 30, [[0, c], [.75, c], [1, '#15110e']]); g.fill(); g.lineWidth = 1.2; for (let i = 0; i < 46; i++) { const a = i / 46 * 6.283; g.strokeStyle = i % 2 ? 'rgba(255,240,210,.22)' : 'rgba(0,0,0,.25)'; g.beginPath(); g.moveTo(64 + cos(a) * 13, 64 + sin(a) * 13); g.lineTo(64 + cos(a) * 26, 64 + sin(a) * 26); g.stroke(); } g.beginPath(); g.arc(64, 64, 12, 0, 7); g.fillStyle = '#050404'; g.fill();
    const sh = g.createLinearGradient(0, 28, 0, 74); sh.addColorStop(0, 'rgba(20,10,8,.85)'); sh.addColorStop(1, 'rgba(20,10,8,0)'); g.fillStyle = sh; g.fillRect(0, 0, 128, 128); const t = new T.CanvasTexture(v); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 8; return new T.MeshStandardMaterial({ map: t, roughness: .12, envMapIntensity: .7 }); })();
  const eyeGeo = (() => { const g = new T.SphereGeometry(EYE_P.r, 24, 18), p = g.attributes.position, u = g.attributes.uv; for (let i = 0; i < p.count; i++) p.getZ(i) < 0 ? u.setXY(i, .5 - p.getX(i) / EYE_P.r * .5, .5 + p.getY(i) / EYE_P.r * .5) : u.setXY(i, 0, 0); return g; })();
  const cache = {}; let mSkin, mHair;
  return {
    sdf, ray, nrm,
    make(id, fine) { // skupina s obličejem; anim() řídí mrkání, pohled, ústa a obočí
      mSkin ||= worn(new T.MeshStandardMaterial({ vertexColors: true, roughness: .58, envMapIntensity: .75 }), { mud: 0, grime: .16, dent: .00022, scale: 2 }); mHair ||= new T.MeshStandardMaterial({ vertexColors: true, roughness: .72, side: T.DoubleSide, envMapIntensity: .6 });
      const o = FACES[id] || FACES.hrac, G = cache[id + fine] ||= build(o, fine), g = new T.Group(), a = new T.Mesh(G.skin, mSkin), b = new T.Mesh(G.hair, mHair), eyes = [-1, 1].map(s => { const e = new T.Mesh(eyeGeo, eyeTex(o.eye)); e.position.set(s * EYE_P.x, EYE_P.y, EYE_P.z); e.receiveShadow = true; g.add(e); return e; }); a.castShadow = a.receiveShadow = b.receiveShadow = true; g.add(a, b); g.scale.setScalar(.98);
      const st = { bl: 1 + Math.random() * 2, gz: 0, gx: 0, gy: 0, op: 0, fr: 0 };
      g.anim = (dt, mouth, fro, dead) => { st.bl -= dt; if (st.bl < -.16) st.bl = 1.4 + Math.random() * 3.6; const k = dead > .5 ? 1 : st.bl < 0 ? sin(clamp(-st.bl / .16, 0, 1) * PI) : 0; if ((st.gz -= dt) < 0) { st.gz = .5 + Math.random() * 1.6; st.gx = (Math.random() - .5) * .22; st.gy = (Math.random() - .5) * .1; } st.op += (mouth - st.op) * (1 - exp(-16 * dt)); st.fr += (fro - st.fr) * (1 - exp(-8 * dt)); for (const m of [a, b]) { const w = m.morphTargetInfluences; w[0] = k; w[1] = st.op; w[2] = st.fr; } for (const e of eyes) { e.rotation.y += (st.gx - e.rotation.y) * min(1, dt * 22); e.rotation.x += (st.gy - e.rotation.x) * min(1, dt * 22); } };
      return g;
    },
    simple(o, nu, nv) { // hrubá hlava pro diváky; obličej je nakreslený v textuře
      const p = [], n = [], u = [], ix = []; for (let j = 0; j <= nv; j++) { const e = (j / nv - .5) * PI; for (let i = 0; i <= nu; i++) { const t = (i / nu - .5) * 2 * PI, a = t - .5 * sin(t), q = ray(o, sin(a) * cos(e), sin(e), -cos(a) * cos(e)); q[1] = max(q[1], -.15); p.push(...q); n.push(...nrm(o, ...q)); const bk = ss(-.03, .01, q[2]); u.push(clamp(.5 - q[0] / .17 - (Math.sign(q[0]) || 1) * bk * .4, .01, .99), clamp(q[1] / .25 + .5, .01, .99)); } }
      for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const a = j * (nu + 1) + i, b = a + nu + 1; ix.push(a, b, a + 1, b, b + 1, a + 1); }
      const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(p, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(n, 3)); g.setAttribute('uv', new T.Float32BufferAttribute(u, 2)); g.setIndex(ix); return g;
    }
  };
})();
