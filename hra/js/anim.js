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
class Feet { // chodidlo stojí na místě, dokud se tělo nevzdálí, pak udělá krok
  constructor() { this.f = [0, 1].map(() => ({ x: 0, z: 0, yaw: 0, t: 1, dur: .3, fx: 0, fz: 0, fy: 0, lift: .06, l: new THREE.Vector3(), pitch: 0, ly: 0 })); this.init = false; this.lx = this.lz = 0; this.vx = this.vz = 0; this.land = 0; this.fid = 0; }
  // R: kořen postavy, lead: 1 = levá noha vpředu, -1 = pravá, wide/long = postoj, rush = rychlý krok do útoku
  update(R, lead, wide, long, lunge, rush, dt, limp = 0) {
    const x = R.position.x, z = R.position.z, yaw = R.rotation.y, s = Math.sin(yaw), c = Math.cos(yaw), F = this.f; this.land = 0;
    if (dt > .003) { const k = 1 - Math.exp(-18 * dt); this.vx += ((x - this.lx) / dt - this.vx) * k; this.vz += ((z - this.lz) / dt - this.vz) * k; } const far = Math.hypot(x - this.lx, z - this.lz) > .6; this.lx = x; this.lz = z; if (far) this.vx = this.vz = 0;
    const sp = Math.min(6, Math.hypot(this.vx, this.vz)), want = (i, ahead) => { const sd = i ? -1 : 1, front = (i ? 1 : -1) * lead > 0, ox = sd * wide, oz = front ? -long - lunge : long; return [x + ox * c + oz * s + this.vx * ahead, z - ox * s + oz * c + this.vz * ahead, yaw - sd * (front ? .12 : .62)]; };
    if (!this.init || far) { this.init = true; F.forEach((f, i) => { [f.x, f.z, f.yaw] = want(i, 0); f.t = 1; }); }
    const err = F.map((f, i) => { if (f.t < 1) return 0; const w = want(i, .06), a = Math.abs(Math.atan2(Math.sin(w[2] - f.yaw), Math.cos(w[2] - f.yaw))); return Math.hypot(w[0] - f.x, w[1] - f.z) + Math.max(0, a - .35) * .3; });
    const go = err[0] > err[1] ? 0 : 1, o = F[1 - go], lim = rush ? .1 : sp > .25 ? .15 : .12; if (err[go] > lim && (o.t >= 1 || (o.t > .55 && (sp > 2.4 || err[go] > .5)))) { const f = F[go]; f.t = 0; f.fx = f.x; f.fz = f.z; f.fy = f.yaw; f.dur = rush ? .19 : clamp(.36 - sp * .055, .18, .34); f.lift = clamp(.045 + sp * .02 + err[go] * .05, .05, .13); if (limp) { f.dur *= go ? 1 - .25 * limp : 1 + .3 * limp; f.lift *= go ? 1 : 1 - .7 * limp; } }
    F.forEach((f, i) => { let y = 0; f.pitch = 0; if (f.t < 1) { f.t = Math.min(1, f.t + dt / f.dur); const w = want(i, (1 - f.t) * f.dur + .09), k = sm(0, 1, f.t), da = Math.atan2(Math.sin(w[2] - f.fy), Math.cos(w[2] - f.fy)); f.x = lerp(f.fx, w[0], k); f.z = lerp(f.fz, w[1], k); f.yaw = f.fy + da * k; y = Math.sin(Math.PI * f.t ** .85) * f.lift; f.pitch = f.t < .5 ? -.55 * Math.sin(f.t * 2 * Math.PI) : .3 * Math.sin((f.t - .5) * 2 * Math.PI); if (f.t >= 1) this.land = Math.max(this.land, .3 + sp * .25); }
      const dx = f.x - x, dz = f.z - z; f.l.set(dx * c - dz * s, ANKLE + y, dx * s + dz * c); f.ly = f.yaw - yaw; });
  }
}
