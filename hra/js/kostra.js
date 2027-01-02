'use strict';
// Tělo s kostrou: jedna síť zbroje ohýbaná kostmi. Kosti nejsou do sebe zanořené, každá má polohu a natočení přímo v prostoru postavy
// (klid = nulové natočení), takže je počítá inverzní kinematika nebo fyzika pádu bez převodů.
const Telo = (() => {
  const T = THREE, RI = 'RL', V = (x = 0, y = 0, z = 0) => new T.Vector3(x, y, z), K = {}, KI = {}; // K = klidové polohy kloubů, KI = pořadí kostí
  RYTIRI.kosti.forEach((n, i) => { K[n] = V(...RYTIRI.klid[n]); KI[n] = i; });
  const twin = RYTIRI.kosti.map(n => n.startsWith('suk') ? KI['suk' + (12 - n.slice(3)) % 12] : /[RL]$/.test(n) ? KI[n.slice(0, -1) + (n.endsWith('R') ? 'L' : 'R')] : KI[n]);
  const _a = V(), _b = V(), _c = V(), _d = V(), _x = V(), _y = V(), _z = V(), _m = new T.Matrix4(), _q = new T.Quaternion(), _q2 = new T.Quaternion(), _u = V(), _e = new T.Euler();
  const frame = (q, y, x) => { _y.copy(y).normalize(); _x.copy(x).addScaledVector(_y, -x.dot(_y)); if (_x.lengthSq() < 1e-8) _x.set(_y.y, -_y.x, .001); _x.normalize(); _z.crossVectors(_x, _y); return q.setFromRotationMatrix(_m.makeBasis(_x, _y, _z)); }; // osa Y přesně, X co nejblíž
  const rest = (y, x) => frame(new T.Quaternion(), y, x).clone().invert(), sub = (a, b) => K[a].clone().sub(K[b]);

  // ---- klidové míry končetin ----
  const limb = (a, b, c, n) => ({ u: sub(b, a), l: sub(c, b), la: sub(b, a).length(), lb: sub(c, b).length(), n });
  const ARMS = [...RI].map(s => { const n = K['loket' + s].clone().sub(K['paze' + s].clone().add(K['ruka' + s]).multiplyScalar(.5)), o = limb('paze' + s, 'loket' + s, 'ruka' + s, n), J = RYTIRI.jilec[s], g = V(...J.g), ax = V(...J.osa).normalize(), w = K['ruka' + s].clone().sub(g), rl = w.dot(ax), wp = w.clone().addScaledVector(ax, -rl);
    return Object.assign(o, { s, a: 'paze' + s, b: 'loket' + s, c: 'ruka' + s, fu: rest(o.u, n), fl: rest(o.l, n), tw: o.l.clone().normalize(), g, ax, rl, rw: wp.length(), fh: rest(ax, wp), grip: g.clone().sub(K['ruka' + s]), h1: 'ram' + s, h2: 'ohb' + s }); });
  const LEGS = [...RI].map((s, i) => { const n = V(i ? -.1 : .1, 0, -1), o = limb('steh' + s, 'lyt' + s, 'noha' + s, n); return Object.assign(o, { s, a: 'steh' + s, b: 'lyt' + s, c: 'noha' + s, fu: rest(o.u, n), fl: rest(o.l, n), h1: 'kyc' + s, h2: 'kol' + s, ball: sub('spic' + s, 'noha' + s) }); });
  const HIP = V(0, K.stehR.y, K.stehR.z), SUK = [...Array(12)].map((_, i) => { const a = i / 6 * Math.PI; return { k: 'suk' + i, n: V(Math.sin(a), 0, -Math.cos(a)), ax: V(Math.cos(a), 0, Math.sin(a)) }; }); // n = směr ven, ax = osa vychýlení ven
  const EYES = V(...RYTIRI.oci), HEAD = V(0, EYES.y - .0174, EYES.z + .072 + .012);

  // ---- síť ----
  let bytes = null; const geoC = [];
  const geo = t => geoC[t] ||= (() => {
    bytes ||= (() => { const s = atob(RYTIRI.b), b = new Uint8Array(s.length); for (let i = 0; i < b.length; i++) b[i] = s.charCodeAt(i); RYTIRI.b = ''; return b; })();
    let o = 0; const size = z => z.v * 25 + z.t * 6; for (let i = 0; i < t; i++) o += size(RYTIRI.z[i]); const Z = RYTIRI.z[t], cut = n => { const a = bytes.slice(o, o + n).buffer; o += n; return a; };
    const P = new Int16Array(cut(Z.v * 6)), U = new Uint16Array(cut(Z.v * 4)), U1 = new Int16Array(cut(Z.v * 4)), I = new Uint16Array(cut(Z.t * 6)), N = new Int8Array(cut(Z.v * 3)), BI = new Uint8Array(cut(Z.v * 4)), BW = new Uint8Array(cut(Z.v * 4));
    let nv = 0, nt = 0; for (const [, , z, v, f] of Z.d) { nv += v * (1 + z); nt += f * (1 + z); }
    const p = new Float32Array(nv * 3), n = new Float32Array(nv * 3), u = new Float32Array(nv * 2), u1 = new Float32Array(nv * 2), bi = new Uint8Array(nv * 4), bw = new Uint8Array(nv * 4), ix = new (nv > 65535 ? Uint32Array : Uint16Array)(nt * 3), groups = [];
    let a = 0, b = 0, vo = 0, io = 0; // a, b = kde čteme, vo, io = kam píšeme
    for (const [, mat, zr, v, f] of Z.d) { const g = groups.length && groups[groups.length - 1].mat === mat ? groups[groups.length - 1] : (groups.push({ mat, start: io, count: 0 }), groups[groups.length - 1]);
      for (let m = 0; m <= zr; m++) { const s = m ? -1 : 1;
        for (let i = 0; i < v; i++) { const r = a + i, w = vo + i; for (let k = 0; k < 3; k++) { p[w * 3 + k] = P[r * 3 + k] / RYTIRI.q * (k ? 1 : s); n[w * 3 + k] = N[r * 3 + k] / 127 * (k ? 1 : s); } if (mat === 'kabat' && p[w * 3 + 1] < .85) { const h = Math.min(1, (.85 - p[w * 3 + 1]) * 6) * .007; p[w * 3] += n[w * 3] * h; p[w * 3 + 2] += n[w * 3 + 2] * h; } /* varkoč kousek nad kroužky */ u[w * 2] = U[r * 2] / 65535; u[w * 2 + 1] = U[r * 2 + 1] / 65535; u1[w * 2] = U1[r * 2] / 2048; u1[w * 2 + 1] = U1[r * 2 + 1] / 2048; for (let k = 0; k < 4; k++) { const q = BI[r * 4 + k]; bi[w * 4 + k] = m ? twin[q] : q; bw[w * 4 + k] = BW[r * 4 + k]; } }
        for (let i = 0; i < f; i++) for (let k = 0; k < 3; k++) ix[io++] = vo + I[b + i * 3 + (m && k ? 3 - k : k)]; vo += v; g.count += f * 3; }
      a += v; b += f * 3; }
    const g = new T.BufferGeometry(), A = (k, a, s, nm) => g.setAttribute(k, new T.BufferAttribute(a, s, nm)); A('position', p, 3); A('normal', n, 3); A('uv', u, 2); A('uv1', u1, 2); A('skinIndex', bi, 4); A('skinWeight', bw, 4, true); g.setIndex(new T.BufferAttribute(ix, 1));
    g.userData = { shared: true, mats: groups.map(q => q.mat) }; groups.forEach((q, i) => g.addGroup(q.start, q.count, i)); return g;
  })();
  const partC = {}, part = (t, names) => partC[t + names] ||= (() => { // jen kus těla (ruce hráče, noha při kopu): trojúhelníky, které z větší části drží vybrané kosti
    const G = geo(t), ok = names.map(n => KI[n]), W = G.attributes.skinWeight.array, B = G.attributes.skinIndex.array, X = G.index.array, keep = i => { let s = 0; for (let k = 0; k < 4; k++) if (ok.includes(B[i * 4 + k])) s += W[i * 4 + k]; return s > 150; }, L = [], g = new T.BufferGeometry(), mats = [];
    for (const q of G.groups) { const a = L.length; for (let i = q.start; i < q.start + q.count; i += 3) if (keep(X[i]) && keep(X[i + 1]) && keep(X[i + 2])) L.push(X[i], X[i + 1], X[i + 2]); if (L.length > a) { g.addGroup(a, L.length - a, mats.length); mats.push(G.userData.mats[q.materialIndex]); } }
    for (const k in G.attributes) g.setAttribute(k, G.attributes[k]); g.setIndex(L); g.userData = { shared: true, mats }; return g;
  })();

  // ---- materiály ----
  const cache = {}, ch1 = new Map(), uv1 = t => { if (!t) return t; ch1.has(t) || ch1.set(t, Object.assign(t.clone(), { channel: 1 })); return ch1.get(t); };
  const mat = (t, k, key, f) => { const id = t + k + key; if (!cache[id]) { const m = cache[id] = f(); m.userData.rt = t; } return cache[id]; };
  const mats = (t, A, dark) => ({
    ocel: () => mat(t, 'ocel', dark ? 1 : 0, () => worn(std(dark ? '#26272a' : '#93959a', 1, dark ? .42 : .34, DS), { rust: dark ? .24 : .3, mud: .5, dent: .0009, s: 'ocel', bk: 1 })),
    krouzky: () => mat(t, 'krouzky', '', () => worn(std('#8b8d90', .9, .5, { map: uv1(TEX.mail), bumpMap: Scan.on ? null : uv1(TEX.mail), bumpScale: 5, side: T.DoubleSide }), { rust: .36, mud: .5, dent: .0008, s: 'krouzky', bk: 1 })),
    kabat: () => A.kabat ||= Object.assign(worn(std('#c9c2b6', 0, .97, { map: Object.assign(uv1(armsTex(A)), { wrapS: T.ClampToEdgeWrapping, wrapT: T.ClampToEdgeWrapping }), side: T.DoubleSide }), { mud: .8, grime: .8, dent: .0016, s: 'latka', bk: 1 }), { userData: { rt: t } }),
    latka: () => cloth(t, muted(A.a, .7, .66)), platno: () => cloth(t, dark ? '#231d1b' : muted(A.b, .35, .5)), nohavice: () => cloth(t, muted(A.b, .5, .2)),
    kuze: () => mat(t, 'kuze', '', () => worn(std('#4a2f1c', 0, .72, DS), { mud: .55, dent: .0014, grime: .8, s: 'kuze', bk: 1 })), kuzeT: () => mat(t, 'kuzeT', '', () => worn(std('#241810', 0, .76, DS), { mud: .4, grime: .7, s: 'kuze', bk: 1 })),
    mosaz: () => mat(t, 'mosaz', '', () => worn(std('#8a6d3a', 1, .42, DS), { rust: .25, mud: 0, s: 'ocel', bk: 1 }))
  });
  const cloth = (t, c) => mat(t, 'latka', c, () => worn(std(c, 0, .97, DS), { mud: .72, grime: .85, dent: .0016, s: 'latka', bk: 1 }));

  class Kostra {
    constructor(t, A, dark, names) {
      const g = names ? part(t, names) : geo(t), M = mats(t, A, dark), root = this.root = new T.Group(), B = this.b = {}, bones = RYTIRI.kosti.map(n => { const b = B[n] = new T.Bone(); b.position.copy(K[n]); root.add(b); return b; });
      const m = this.mesh = new T.SkinnedMesh(g, g.userData.mats.map(k => M[k]())); root.add(m); root.updateMatrixWorld(true); m.bind(new T.Skeleton(bones, RYTIRI.kosti.map(n => new T.Matrix4().makeTranslation(-K[n].x, -K[n].y, -K[n].z))), new T.Matrix4());
      m.castShadow = m.receiveShadow = true; m.boundingSphere = new T.Sphere(V(0, .9, 0), 1.9); this.el = [V(), V()]; this.wr = [V(), V()]; this.M = [V(1, 0, 0), V(-1, 0, 0)]; this.Mp = [null, null]; this.jd = {}; this.dt = 9; this.suk = SUK.map(() => ({ x: 0, v: 0 })); this.tas = [{ x: 0, v: 0 }, { x: 0, v: 0 }]; this.open = [0, 0];
    }
    joint(n, parent, from) { return this.b[n].position.copy(K[n]).sub(K[from || parent]).applyQuaternion(this.b[parent].quaternion).add(this.b[from || parent].position); }
    mix(n, a, b, k = .5) { this.b[n].quaternion.copy(this.b[a].quaternion).slerp(this.b[b].quaternion, k); }

    // pánev v bodě hp (mezi kyčlemi), qp = pánev, qc = hrudník, qh = hlava
    trunk(hp, qp, qc, qh) {
      const B = this.b; B.panev.quaternion.copy(qp); B.panev.position.copy(K.panev).sub(HIP).applyQuaternion(qp).add(hp); B.bricho.quaternion.copy(qp).slerp(qc, .5); this.joint('bricho', 'panev'); B.hrud.quaternion.copy(qc); this.joint('hrud', 'bricho'); B.hlava.quaternion.copy(qh); this.mix('krk', 'hrud', 'hlava', .45); this.joint('krk', 'hrud'); this.joint('hlava', 'krk');
      for (const s of RI) { this.joint('steh' + s, 'panev'); this.b['kyc' + s].position.copy(this.b['steh' + s].position); this.joint('tas' + s, 'panev'); } for (const q of SUK) this.joint(q.k, 'panev');
    }
    headAt(o) { o.position.copy(HEAD).sub(K.hlava).applyQuaternion(this.b.hlava.quaternion).add(this.b.hlava.position); o.quaternion.copy(this.b.hlava.quaternion); }
    // klíční kost se zvedá a vysouvá za rukou: up, fw v radiánech
    clav(i, up, fw) { const s = RI[i], B = this.b, k = i ? -1 : 1; B['klic' + s].quaternion.copy(B.hrud.quaternion).multiply(_q.setFromEuler(_e.set(0, fw * k, up * k, 'YXZ'))); this.joint('klic' + s, 'hrud'); return this.joint('paze' + s, 'klic' + s); }
    // dvoukloubová končetina: S kořen (už nastavený), W konec, pole = kam míří loket nebo koleno
    ik(L, W, pole) {
      const B = this.b, S = B[L.a].position, { la, lb } = L; _d.subVectors(W, S); const D = _d.length() || .001, r = D / (la + lb), k = r > .93 ? r / (.93 + .05 * (1 - Math.exp((.93 - r) / .05))) : 1, /* skoro propnutá končetina se o chlup natáhne, jinak by kloub přeskakoval */ A = la * k, C = lb * k; _d.divideScalar(D);
      const c = clamp((A * A + D * D - C * C) / (2 * A * D), -1, 1), sn = Math.sqrt(1 - c * c); _u.copy(pole).addScaledVector(_d, -pole.dot(_d)); if (_u.lengthSq() < 1e-6) _u.set(0, 0, -1).addScaledVector(_d, _d.z); _u.normalize();
      const pr = this.jd[L.b]; if (pr && this.dt < .1) { _b.copy(pr).addScaledVector(_d, -pr.dot(_d)); if (_b.lengthSq() > .02) { _b.normalize(); const an = Math.atan2(_c.crossVectors(_b, _u).dot(_d), _b.dot(_u)), mx = 13 * this.dt; _u.copy(_b).applyAxisAngle(_d, clamp(an * (1 - Math.exp(-24 * this.dt)), -mx, mx)); } } (this.jd[L.b] ||= V()).copy(_u); // loket a koleno se stáčejí plynule
      const E = B[L.b].position.copy(S).addScaledVector(_d, A * c).addScaledVector(_u, A * sn); this.bones(L, W, _u); return E;
    }
    bones(L, W, n) { // natočení obou kostí podle poloh kloubů; n = směr ohybu
      const B = this.b, S = B[L.a].position, E = B[L.b].position; _c.copy(n); frame(B[L.a].quaternion, _a.subVectors(E, S), _c).multiply(L.fu); frame(B[L.b].quaternion, _a.subVectors(W, E), _c).multiply(L.fl); B[L.c].position.copy(W); B[L.h2].position.copy(E); this.mix(L.h2, L.a, L.b);
    }
    // ruka svírá jílec: G = střed sevření, Y = osa zbraně k čepeli, X = směr ostří; vrátí polohu zápěstí. Dlaň se natočí tam, odkud jde předloktí
    wrist(i, G, Y, X, pole, out) {
      const L = ARMS[i], S = this.b[L.a].position, M = this.M[i], E = this.el[i]; for (let n = 0; n < 2; n++) {
        if (!n) E.copy(S).addScaledVector(_a.subVectors(G, S), .45).addScaledVector(pole, .13); else { _a.subVectors(out, S); const D = _a.length() || .001, c = clamp((L.la * L.la + D * D - L.lb * L.lb) / (2 * L.la * D), -1, 1); _a.divideScalar(D); _b.copy(pole).addScaledVector(_a, -pole.dot(_a)).normalize(); E.copy(S).addScaledVector(_a, L.la * c).addScaledVector(_b, L.la * Math.sqrt(1 - c * c)); }
        _a.subVectors(E, G).normalize(); _a.addScaledVector(Y, -_a.dot(Y)).addScaledVector(X, -.3); _a.addScaledVector(Y, -_a.dot(Y)); const sure = _a.length(); M.copy(_a.normalize());
        const m = this.Mp[i]; if (m && this.dt < .1) { _b.copy(m).addScaledVector(Y, -m.dot(Y)); if (_b.lengthSq() > .01) { _b.normalize(); const an = Math.atan2(_d.crossVectors(_b, M).dot(Y), _b.dot(M)), mx = (4 + 22 * clamp(sure, 0, 1)) * this.dt; M.copy(_b).applyAxisAngle(Y, clamp(an * (1 - Math.exp(-26 * this.dt)), -mx, mx)); } } // dlaň se kolem jílce přetáčí plynule, i když čepel míří podél předloktí
        out.copy(G).addScaledVector(M, L.rw).addScaledVector(Y, L.rl); }
      return out;
    }
    // paže k zápěstí W; Y = osa zbraně nebo null (volná ruka), lo = jak moc ruka visí
    arm(i, W, Y, pole, lo = 0, open = 0) {
      const L = ARMS[i], s = L.s, B = this.b, H = B[L.c], F = B[L.b], S = B[L.a].position, d = W.distanceTo(S), m = (L.la + L.lb) * 1.02; if (d > m) W.sub(S).multiplyScalar(m / d).add(S); this.ik(L, W, pole); B[L.h1].position.copy(B[L.a].position); this.mix(L.h1, 'klic' + s, L.a, .55);
      if (Y) { frame(H.quaternion, Y, this.M[i]).multiply(L.fh); (this.Mp[i] ||= V()).copy(this.M[i]); } else this.Mp[i] = null; if (!Y || lo) { _q.copy(F.quaternion).multiply(_q2.setFromAxisAngle(L.ax, (i ? -1 : 1) * .25)); Y ? H.quaternion.slerp(_q, lo) : H.quaternion.copy(_q); } this.hand(i, open);
    }
    hand(i, open) { // kroucení předloktí a prsty
      const L = ARMS[i], s = L.s, B = this.b, H = B[L.c], F = B[L.b], Z = B['zap' + s]; _q.copy(F.quaternion).invert().multiply(H.quaternion); const t = _q.x * L.tw.x + _q.y * L.tw.y + _q.z * L.tw.z, a = 2 * Math.atan2(t, _q.w), an = Math.atan2(Math.sin(a), Math.cos(a)); Z.quaternion.copy(F.quaternion).multiply(_q2.setFromAxisAngle(L.tw, an * .62)); this.joint('zap' + s, L.b);
      this.open[i] += (open - this.open[i]) * .16; const o = this.open[i] * (i ? 1 : -1), ax = L.ax; B['prst' + s].quaternion.copy(H.quaternion).multiply(_q2.setFromAxisAngle(ax, o * .55)); this.joint('prst' + s, L.c); B['clan' + s].quaternion.copy(H.quaternion).multiply(_q2.setFromAxisAngle(ax, o * 1.6)); this.joint('clan' + s, 'prst' + s); B['palec' + s].quaternion.copy(H.quaternion).multiply(_q2.setFromAxisAngle(ax, -o * .3)); this.joint('palec' + s, L.c);
    }
    // noha: f = kde stojí kotník při plném došlapu, yaw a pt = natočení chodidla (pt < 0 zvednutá pata), flat = prsty drží na zemi
    leg(i, f, yaw, pt, pole, flat = 1) {
      const L = LEGS[i], s = L.s, B = this.b, q = B[L.c].quaternion.setFromEuler(_e.set(pt, yaw, 0, 'YXZ')), W = this.wr[i].copy(f); // převalí se přes bříško nebo patu
      if (flat) { _a.copy(pt < 0 ? L.ball : _b.set(0, -K.nohaR.y, .055)); _b.copy(_a).applyQuaternion(_q.setFromAxisAngle(_c.set(0, 1, 0), yaw)); W.addScaledVector(_b.sub(_a.applyQuaternion(q)), flat); }
      const S = B[L.a].position, d = W.distanceTo(S), m = (L.la + L.lb) * 1.02; if (d > m) W.sub(S).multiplyScalar(m / d).add(S); this.ik(L, W, pole); this.mix(L.h1, 'panev', L.a); B['spic' + s].quaternion.copy(q).multiply(_q.setFromAxisAngle(_a.set(1, 0, 0), pt < 0 ? -pt * .92 * flat : 0)); this.joint('spic' + s, L.c);
    }
    // suknice a cípy: visí svisle, stehna je tlačí před sebou, pohyb je rozhoupe; ax, az = zrychlení v prostoru postavy
    cloth(dt, ax = 0, az = 0, gx = 0, gy = -1, gz = 0) {
      const B = this.b, qi = _q2.copy(B.panev.quaternion).invert(), dn = _z.set(gx, gy, gz).applyQuaternion(qi), D = LEGS.map((L, i) => { const d = [_a, _b][i].subVectors(B[L.b].position, B[L.a].position).applyQuaternion(qi).normalize(), y = Math.max(.12, -d.y); return [d.x / y - L.u.x / -L.u.y, d.z / y - L.u.z / -L.u.y, d.z, d.y]; }), hang = -dn.y > .25, lie = clamp(1.3 + dn.y * 2, 0, 1); // lie = tělo leží, látka splaskne na nohy a na zem
      _x.set(ax, 0, az).applyQuaternion(qi); SUK.forEach((q, i) => { const o = this.suk[i], w = clamp(.5 + q.n.x * 1.1, 0, 1), dg = dn.x * q.n.x + dn.z * q.n.z; let p = -.13 + lie * .08 - lie * (dg < 0 ? -1.3 * dg : .34 * dg); for (const [d, k] of [[D[0], w], [D[1], 1 - w]]) p = Math.max(p, k > .02 ? Math.atan((d[0] * q.n.x + d[1] * q.n.z) * Math.min(1, k * 1.25)) * .97 - .035 * (1 - lie) - lie * .2 : -2);
        p += .07 * sm(.15, .45, p) * (1 - lie); if (p > .62) p = .62 + (p - .62) * .85; if (p > .1) p = lerp(p, .1 + (p - .1) * .55, lie); const g = hang ? Math.atan2(dn.x * q.n.x + dn.z * q.n.z, -dn.y) * .85 * (1 - lie) - .09 * (1 - lie) : -lie * (dg < 0 ? -1.3 * dg : .34 * dg), to = Math.max(p, g) - (_x.x * q.n.x + _x.z * q.n.z) * .014; Spr.num(o, clamp(to, -.35 - lie, 1.5), 13, .42, dt); if (o.x < p) { o.x = p; if (o.v < 0) o.v = 0; }
        B[q.k].quaternion.copy(B.panev.quaternion).multiply(_q.setFromAxisAngle(q.ax, o.x)); });
      [0, 1].forEach(i => { const o = this.tas[i], k = i ? 11 : 1, X = q => this.suk[q].x, ang = Math.max(X(k) + .02, X(i ? 10 : 2) * .92, X(0) * .85); Spr.num(o, ang, 22, .7, dt); if (o.x < ang) o.x = ang; const T = B['tas' + RI[i]], S = B['suk' + k]; T.quaternion.copy(B.panev.quaternion).multiply(_q.setFromAxisAngle(SUK[k].ax, o.x)); T.position.copy(K['tas' + RI[i]]).sub(K['suk' + k]).applyQuaternion(T.quaternion).add(S.position); }); // stehenní plát leží pevně na suknici
    }
    skinned(out) { // polohy vrcholů ve světě (kvůli krvi a promáčklinám)
      const g = this.mesh.geometry.attributes, P = g.position.array, W = g.skinWeight.array, I = g.skinIndex.array, n = P.length / 3, S = this.mesh.skeleton; S.update(); const M = S.boneMatrices; out = out || new Float32Array(n * 3);
      for (let i = 0; i < n; i++) { const x = P[i * 3], y = P[i * 3 + 1], z = P[i * 3 + 2]; let a = 0, b = 0, c = 0; for (let k = 0; k < 4; k++) { const w = W[i * 4 + k] / 255; if (!w) continue; const m = I[i * 4 + k] * 16; a += w * (M[m] * x + M[m + 4] * y + M[m + 8] * z + M[m + 12]); b += w * (M[m + 1] * x + M[m + 5] * y + M[m + 9] * z + M[m + 13]); c += w * (M[m + 2] * x + M[m + 6] * y + M[m + 10] * z + M[m + 14]); } out[i * 3] = a; out[i * 3 + 1] = b; out[i * 3 + 2] = c; } return out;
    }
  }
  return { K, ARMS, LEGS, HIP, HEAD, Kostra, frame, rest };
})();

// ---- pád: tělo jako body spojené tyčkami, na zem dopadne pokaždé jinak ----
const Fall = (() => {
  const T = THREE, { K, LEGS, HEAD, frame, rest } = Telo, N = ['head', 'krk', 'pazeR', 'pazeL', 'bricho', 'stehR', 'stehL', 'loketR', 'loketL', 'rukaR', 'rukaL', 'lytR', 'lytL', 'nohaR', 'nohaL', 'toeR', 'toeL'];
  const R = [.125, .125, .13, .13, .145, .13, .13, .06, .06, .05, .05, .075, .075, .055, .055, .035, .035], W = [.7, .35, .4, .4, .3, .3, .3, 1, 1, 1.4, 1.4, .7, .7, 1, 1, 1.6, 1.6], TOE = new T.Vector3(0, -.005, -.075); // poloměry a převrácené hmotnosti
  const at = n => n === 'head' ? HEAD : n.startsWith('toe') ? K['spic' + n[3]].clone().add(TOE) : K[n], P0 = N.map(at), L = (a, b) => P0[a].distanceTo(P0[b]), C = []; // vazby: [a, b, nejmíň, nejvíc, tuhost]
  const eq = (a, b, k = 1) => C.push([a, b, L(a, b), L(a, b), k]), lim = (a, b, lo, hi, k = 1) => C.push([a, b, lo, hi, k]);
  eq(1, 2); eq(1, 3); eq(2, 3, .8); eq(1, 4); eq(4, 2, .5); eq(4, 3, .5); eq(4, 5); eq(4, 6); eq(5, 6); eq(0, 1); eq(2, 7); eq(3, 8); eq(7, 9); eq(8, 10); eq(5, 11); eq(6, 12); eq(11, 13); eq(12, 14); eq(13, 15); eq(14, 16);
  for (const [a, b] of [[2, 5], [3, 6], [2, 6], [3, 5]]) lim(a, b, L(a, b) * .86, L(a, b) * 1.07, .5);
  for (const i of [2, 3]) lim(0, i, L(0, i) * .9, 9); lim(0, 4, L(0, 4) * .93, 9); for (const i of [0, 1]) { lim(2 + i, 9 + i, .22, 9); lim(5 + i, 13 + i, .4, 9); C[C.length - 1].push(L(5 + i, 13 + i) * .93, i); lim(4, 11 + i, .36, 9); C[C.length - 1].push(L(4, 11 + i) * .95, i, 1.5); lim(1, 13 + i, .5, 9); C[C.length - 1].push(L(1, 13 + i) * .97, i); lim(1, 11 + i, .5, 9); C[C.length - 1].push(L(1, 11 + i) * .98, i, 1.55); lim(4, 9 + i, .24, 9); lim(4, 7 + i, .23, 9); lim(11 + i, 15 + i, L(11 + i, 15 + i) * .99, L(11 + i, 15 + i) * 1.1); } lim(11, 12, .17, .62); lim(13, 14, .15, 9); lim(7, 8, .34, 9); lim(9, 10, .14, 9);
  const _x = new T.Vector3(), _y = new T.Vector3(), _z = new T.Vector3(), _m = new T.Matrix4(), _i = new T.Matrix4(), q0 = new T.Quaternion(), qp = new T.Quaternion(), qc = new T.Quaternion(), qh = new T.Quaternion(), hp = new T.Vector3(), l = N.map(() => new T.Vector3()), RT = new T.Vector3(1, 0, 0);
  const fp = rest(K.bricho.clone().sub(Telo.HIP), RT), fc = rest(K.krk.clone().sub(K.bricho), RT), fh = rest(HEAD.clone().sub(K.krk), RT), ft = LEGS.map((_, i) => rest(P0[15 + i].clone().sub(P0[13 + i]), RT));
  const reach = (w, s, L) => { const d = w.distanceTo(s), m = (L.la + L.lb) * .998; w.y = Math.max(w.y, .04); return d > m ? w.sub(s).multiplyScalar(m / d).add(s) : w; }; // končetina se nenatáhne
  return class {
    static read(kn, out) { // kde klouby právě jsou (svět)
      const b = kn.body.b, M = kn.root.matrixWorld; N.forEach((n, i) => { const o = out[i]; if (n === 'head') o.copy(kn.head.position); else if (n.startsWith('toe')) { const s = b['spic' + n[3]]; o.copy(TOE).applyQuaternion(s.quaternion).add(s.position); } else o.copy(b[n].position); o.applyMatrix4(M); }); return out;
    }
    constructor(kn, last, dt, back) {
      this.k = kn; this.p = N.map(() => new T.Vector3()); Fall.read(kn, this.p); this.o = this.p.map(v => v.clone()); this.t = 0; this.acc = 0; this.turn = rand(-.7, .7); this.yaw = kn.root.rotation.y; this.rp = kn.root.position.clone();
      const s = Math.sin(this.yaw), c = Math.cos(this.yaw), f = back ? 1 : -1, side = rand(-.9, .9), k = rand(.7, 1.15), tw = rand(-.9, .9); this.h = 1 / 120; this.back = back; this.slip = Math.random() < .5 ? [1.5, .7] : [.7, 1.5]; /* při pádu na záda nohy podklouznou dopředu */ this.relax = [rand(.8, 1), rand(.8, 1)]; if (Math.random() < .5) this.relax[Math.random() < .5 ? 0 : 1] = rand(.66, .8);
      this.p.forEach((v, i) => { _y.set(0, 0, 0); if (last && dt > .001) { _y.subVectors(v, last[i]).divideScalar(dt); if (_y.length() > 2.6) _y.setLength(2.6); } const up = clamp((v.y - .35) / 1.1, 0, 1.2); // vrch těla se převáží dopředu nebo dozadu
        const lx = side * up, lz = f * k * up - (back && i > 10 ? this.slip[i % 2] * clamp(1 - v.y * 1.4, 0, 1) : 0), rx = v.x - kn.root.position.x, rz = v.z - kn.root.position.z; _y.x += lx * c + lz * s + rz * tw; _y.z += -lx * s + lz * c - rx * tw; this.o[i].copy(v).addScaledVector(_y, -this.h); });
    }
    solve(h) {
      const { p, o } = this, damp = this.t < .9 ? .998 : .975, ease = clamp((this.t - .15) / .6, 0, 1); for (let i = 0; i < p.length; i++) { const a = p[i], b = o[i]; let vx = (a.x - b.x) * damp, vy = Math.min((a.y - b.y) * damp, .35 * h), vz = (a.z - b.z) * damp; const v = Math.hypot(vx, vz), m = 3.2 * h; if (v > m) { vx *= m / v; vz *= m / v; } b.copy(a); a.x += vx; a.y += vy - 9.8 * h * h; a.z += vz; }
      for (let n = 0; n < 9; n++) {
        for (const [a, b, l_, hi, k0, end, side, fw] of C) { const l0 = fw && !this.back ? l_ * lerp(1, fw, clamp(this.t * 5, 0, 1)) : l_; let lo = l0, k = k0; /* dopředu padá z kolen jako prkno, nezlomí se v pase */ if (end) { lo = Math.max(l0, end * this.relax[side]) * ease + l0 * (1 - ease); k = p[b].distanceToSquared(p[a]) < l0 * l0 ? k0 : .09; } /* po dopadu se nohy natáhnou */ _x.subVectors(p[b], p[a]); const d = _x.length() || 1e-4, to = d < lo ? lo : d > hi ? hi : 0; if (!to) continue; const w = W[a] + W[b], q = (d - to) / d * k / w; p[a].addScaledVector(_x, q * W[a]); p[b].addScaledVector(_x, -q * W[b]); if (lo !== hi) { o[a].addScaledVector(_x, q * W[a] * .8); o[b].addScaledVector(_x, -q * W[b] * .8); } }
        _x.subVectors(p[5], p[6]); _y.addVectors(p[5], p[6]).multiplyScalar(-.5).add(p[4]); _z.crossVectors(_y, _x).normalize(); // dopředu od pánve: koleno se ohýbá jen tam, loket dozadu
        for (let i = 0; i < 2; i++) { const S = p[5 + i], E = p[11 + i], F = p[13 + i], t = (E.x - (S.x + F.x) / 2) * _z.x + (E.y - (S.y + F.y) / 2) * _z.y + (E.z - (S.z + F.z) / 2) * _z.z; if (t < .03) { const q = Math.min(.004, (.03 - t) * .35); for (const [j, w] of [[11 + i, 1], [5 + i, -.3], [13 + i, -.6]]) { p[j].addScaledVector(_z, q * w); o[j].addScaledVector(_z, q * w); } } }
        for (let i = 0; i < p.length; i++) if (p[i].y < R[i]) { p[i].y = R[i]; const f = i < 7 ? .16 : .1; o[i].x += (p[i].x - o[i].x) * f; o[i].z += (p[i].z - o[i].z) * f; o[i].y = Math.max(o[i].y, p[i].y - .0008); }
      }
    }
    step(dt) {
      const Q = this.k.root, dy = Q.rotation.y - this.yaw, dx = Q.position.x - this.rp.x, dz = Q.position.z - this.rp.z, C0 = this.p[4]; if (dy || dx || dz) { const s = Math.sin(dy), c = Math.cos(dy), x0 = C0.x, z0 = C0.z; for (const A of [this.p, this.o]) for (const v of A) { const x = v.x - x0, z = v.z - z0; v.x = x0 + x * c + z * s + dx; v.z = z0 - x * s + z * c + dz; } this.yaw = Q.rotation.y; this.rp.copy(Q.position); }
      this.t += dt; if (this.t < 3.2) { this.acc = Math.min(this.acc + dt, .06); while (this.acc >= this.h) { this.acc -= this.h; this.solve(this.h); } if (this.p[1].y < .3) this.down = true; /* hrudník dopadl */ } this.pose(dt);
    }
    pose(dt) {
      const B = this.k.body; Q0.copy(this.k.root.position); _m.compose(Q0, q0.setFromEuler(this.k.root.rotation), ONE); _i.copy(_m).invert(); this.p.forEach((v, i) => l[i].copy(v).applyMatrix4(_i));
      hp.addVectors(l[5], l[6]).multiplyScalar(.5); _x.subVectors(l[5], l[6]); _y.subVectors(l[4], hp).normalize(); _z.addVectors(l[11], l[12]).multiplyScalar(-.5).add(hp).normalize(); frame(qp, _y.addScaledVector(_z, .55 * clamp(1 - _y.dot(_z), 0, 1)), _x).multiply(fp); /* pánev se rovná podle břicha i stehen */ _x.subVectors(l[2], l[3]); frame(qc, _y.subVectors(l[1], l[4]), _x).multiply(fc); frame(qh, _y.subVectors(l[0], l[1]), _x).multiply(q0.setFromAxisAngle(_z.set(0, 1, 0), this.turn * clamp(this.t * 1.4, 0, 1))).multiply(fh); B.trunk(hp, qp, qc, qh);
      for (let i = 0; i < 2; i++) { const S = B.clav(i, .05, .05), Lg = LEGS[i]; _x.addVectors(l[2 + i], l[9 + i]).multiplyScalar(-.5).add(l[7 + i]); _z.set(0, 0, 1).applyQuaternion(qc).multiplyScalar(.04); B.arm(i, reach(l[9 + i].sub(l[2 + i]).add(S), S, Telo.ARMS[i]), null, _x.add(_z), 1, .75);
        _x.addVectors(l[5 + i], l[13 + i]).multiplyScalar(-.5).add(l[11 + i]); _z.set(0, 0, -1).applyQuaternion(qp).multiplyScalar(.04); B.ik(Lg, reach(l[13 + i], B.b[Lg.a].position, Lg), _x.add(_z)); B.mix(Lg.h1, 'panev', Lg.a); _z.set(1, 0, 0).applyQuaternion(B.b[Lg.b].quaternion); frame(B.b[Lg.c].quaternion, _y.subVectors(l[15 + i], l[13 + i]), _z).multiply(ft[i]); B.b['spic' + Lg.s].quaternion.copy(B.b[Lg.c].quaternion); B.joint('spic' + Lg.s, Lg.c); }
      B.cloth(dt);
    }
  };
})();
const Q0 = new THREE.Vector3(), ONE = new THREE.Vector3(1, 1, 1);
