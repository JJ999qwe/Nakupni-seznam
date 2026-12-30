'use strict';
// Pohyb: tlumené pružiny místo skoků mezi pózami, seky po oblouku kolem ramen a kroky s chodidly pevně na zemi.
const Spr = (() => {
  const e = new THREE.Quaternion(), v = new THREE.Vector3(), a = new THREE.Vector3();
  // implicitní pružina, stabilní při každé snímkové frekvenci: w = tuhost, z = tlumení (1 bez překmitu)
  const step = (x, vel, w, z, dt) => { const f = 1 + 2 * dt * z * w, h = dt * w * w, d = 1 / (f + dt * h); return [(f * x + dt * vel) * d, (vel - h * x) * d]; };
  return {
    num(o, to, w, z, dt) { const [x, vel] = step(o.x - to, o.v, w, z, dt); o.x = to + x; o.v = vel; return o.x; },
    vec(p, vel, to, w, z, dt) { for (const k of ['x', 'y', 'z']) { const [x, q] = step(p[k] - to[k], vel[k], w, z, dt); p[k] = to[k] + x; vel[k] = q; } },
    quat(q, vel, to, w, z, dt) { // odchylka od cíle jako osa × úhel
      e.copy(to).invert().premultiply(q); if (e.w < 0) e.set(-e.x, -e.y, -e.z, -e.w); const s = Math.hypot(e.x, e.y, e.z), an = 2 * Math.atan2(s, e.w), k = s > 1e-6 ? an / s : 2; v.set(e.x * k, e.y * k, e.z * k);
      for (const c of ['x', 'y', 'z']) { const [x, n] = step(v[c], vel[c], w, z, dt); v[c] = x; vel[c] = n; } const l = v.length(); a.copy(v).multiplyScalar(l > 1e-6 ? 1 / l : 0); q.setFromAxisAngle(a, l).multiply(to).normalize(); }
  };
})();
const PIVOT = new THREE.Vector3(0, .02, .08);
const arcPos = (() => { const a = new THREE.Vector3(), b = new THREE.Vector3(), q = new THREE.Quaternion(), i = new THREE.Quaternion();
  return (out, from, to, k, bulge = .05) => { a.subVectors(from, PIVOT); b.subVectors(to, PIVOT); const la = a.length() || .01, lb = b.length() || .01; q.setFromUnitVectors(a.divideScalar(la), b.divideScalar(lb)); i.identity().slerp(q, k); return out.copy(a).applyQuaternion(i).multiplyScalar(lerp(la, lb, k) + Math.sin(clamp(k, 0, 1) * Math.PI) * bulge).add(PIVOT); }; })();
const sm = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };

const ANKLE = Telo.K.nohaR.y;
const wrapA = a => Math.atan2(Math.sin(a), Math.cos(a));
class Feet { // chodidlo stojí pevně na zemi; při chůzi se nohy střídají v rytmu podle rychlosti, na místě jen dorovnají postoj
  constructor() {
    this.f = [0, 1].map(() => ({ x: 0, z: 0, yaw: 0, t: 1, dur: .3, fx: 0, fz: 0, fy: 0, tx: 0, tz: 0, lift: .06, l: new THREE.Vector3(), pitch: 0, ly: 0, p: { x: 0, v: 0 } }));
    this.init = false; this.lx = this.lz = 0; this.vx = this.vz = 0; this.land = 0; this.clock = 9; this.last = 0; this.go = 0; // clock = čas od posledního zvednutí nohy, go = 0 stojí, 1 jde
  }
  // R: kořen postavy, lead: 1 = levá noha vpředu, -1 = pravá, wide/long = postoj, rush = rychlý krok do útoku
  update(R, lead, wide, long, lunge, rush, dt, limp = 0) {
    const x = R.position.x, z = R.position.z, yaw = R.rotation.y, s = Math.sin(yaw), c = Math.cos(yaw), F = this.f; this.land = 0;
    if (dt > .0005) { const k = 1 - Math.exp(-13 * dt); this.vx += ((x - this.lx) / dt - this.vx) * k; this.vz += ((z - this.lz) / dt - this.vz) * k; } const far = Math.hypot(x - this.lx, z - this.lz) > .6; this.lx = x; this.lz = z; if (far) this.vx = this.vz = 0;
    const sp = Math.min(4.5, Math.hypot(this.vx, this.vz)), fw = -(this.vx * s + this.vz * c), sd_ = this.vx * c - this.vz * s, walk = sm(.25, 1, sp), run = sm(.5, 2, Math.abs(fw)); this.go += (walk - this.go) * (1 - Math.exp(-8 * dt));
    // rytmus: H = čas mezi zvednutím jedné a druhé nohy, S = jak dlouho je noha ve vzduchu; do strany kratší kroky, aby se nohy nekřížily
    const W = wide * (1 - .22 * run), L = long * (1 - .6 * run), H = rush ? .24 : Math.max(.26, Math.min(clamp(.56 - .11 * sp, .27, .5), (2 * W + .12) / Math.max(.05, Math.abs(sd_)))), S = rush ? .2 : lerp(.3, H * .8, walk), ahead = Math.min(.36, sp * (2 * H - S) / 2) / Math.max(sp, .01) * walk;
    const home = (i, a) => { const sd = i ? -1 : 1, front = (i ? 1 : -1) * lead > 0, ox = sd * W, oz = front ? -L - lunge : L; return [x + ox * c + oz * s + this.vx * a, z - ox * s + oz * c + this.vz * a, yaw - sd * (front ? .12 : lerp(.62, .2, run))]; };
    if (!this.init || far) { this.init = true; F.forEach((f, i) => { [f.x, f.z, f.yaw] = home(i, 0); f.t = 1; f.p.x = f.p.v = 0; }); }
    this.clock += dt; const err = F.map((f, i) => { if (f.t < 1) return 0; const w = home(i, S + ahead); return Math.hypot(w[0] - f.x, w[1] - f.z) + Math.max(0, Math.abs(wrapA(w[2] - f.yaw)) - .3) * .35; }), both = F[0].t >= 1 && F[1].t >= 1;
    const off = F.map((f, i) => { if (f.t < 1) return 0; const w = home(i, 0); return Math.hypot(w[0] - f.x, w[1] - f.z); }), far1 = off[0] > off[1] ? 0 : 1; // tělo odjelo daleko (úskok, strčení): krok hned, i když druhá noha ještě letí
    let n = -1; if (off[far1] > .42) n = far1; else if (rush) { const g = err[0] > err[1] ? 0 : 1, o = F[1 - g]; if (err[g] > .1 && (o.t >= 1 || o.t > .7)) n = g; }
    else if (sp > .22) { // chůze: střídat; rozejde se noha, která je blíž směru pohybu
      const g = this.clock > H * 1.35 ? (F[0].x - F[1].x) * this.vx + (F[0].z - F[1].z) * this.vz > 0 ? 0 : 1 : 1 - this.last, h = H * (limp && this.last === 0 ? 1 - .3 * limp : 1); if (both && this.clock >= h) n = err[g] > .09 ? g : err[1 - g] > .16 ? 1 - g : -1; }
    else if (both && this.clock > .42) { const g = err[0] > err[1] ? 0 : 1; if (err[g] > .13) n = g; }
    if (n >= 0) { const f = F[n], w = home(n, S + ahead); f.t = 0; f.fx = f.x; f.fz = f.z; f.fy = f.yaw; f.tx = w[0]; f.tz = w[1]; f.dur = off[n] > .42 ? .2 : S; f.lift = clamp(.035 + sp * .022 + err[n] * .05, .045, .12); if (limp && !n) { f.dur *= 1 + .25 * limp; f.lift *= 1 - .65 * limp; } this.clock = 0; this.last = n; }
    F.forEach((f, i) => { let y = 0, to = 0; if (f.t < 1) {
        f.t = Math.min(1, f.t + dt / f.dur); const t = f.t, w = home(i, (1 - t) * f.dur + ahead), k = sm(0, 1, t), q = 1 - Math.exp(-16 * dt), ex = (w[0] - f.tx) * q, ez = (w[1] - f.tz) * q, m = Math.min(1, 4.5 * dt / (Math.hypot(ex, ez) || 1)); f.tx += ex * m; f.tz += ez * m; f.x = lerp(f.fx, f.tx, k); f.z = lerp(f.fz, f.tz, k); f.yaw = f.fy + wrapA(w[2] - f.fy) * k; y = Math.sin(Math.PI * t ** .85) ** 1.5 * f.lift;
        to = t < .45 ? -.42 * clamp(.3 + sp * .5, 0, 1) : t > .62 ? clamp(fw * .2, -.3, .26) : 0; if (t >= 1) this.land = Math.max(this.land, .12 + sp * .12); }
      let dx = f.x - x, dz = f.z - z; const far2 = Math.hypot(dx, dz); if (far2 > .6) { const q = .6 / far2; dx *= q; dz *= q; f.x = x + dx; f.z = z + dz; } f.l.set(dx * c - dz * s, ANKLE + y, dx * s + dz * c); f.ly = wrapA(f.yaw - yaw); if (f.t >= 1) to = -clamp((f.l.z - .15) * 1.7, 0, .7); /* noha vzadu zvedá patu */ f.pitch = Spr.num(f.p, to, 27, 1, dt); });
  }
}
