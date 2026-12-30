'use strict';
// Zakončení souboje: poslední rána má vlastní pohyb a kamera ji ukáže zblízka, hráč je při tom vidět celý.
const _fl = new THREE.Vector3();
const Final = {
  on: null, wait: 0, body: null, warm: 0,

  // tělo hráče se postaví už na začátku souboje, aby střih na konci neškubl
  prepare(G) {
    const s = G.spec(), stub = { target: () => null, pan: () => 0, incoming: () => null, threat: () => null, diff: G.diff, step1: (...a) => G.step1(...a), on: (e, f) => { if (e === 'knees' || e === 'land') G.on(e, f); } };
    const B = this.body = new Fighter(s, stub, false); B.pos.copy(G.me.pos); B.pos.z += 1.6; B.update(.016); World.scene.add(B.view.root); B.view.root.updateMatrixWorld(true); this.cull(false); this.warm = 3;
  },
  cull(on) { this.body.view.root.traverse(m => { if (m.isMesh) m.frustumCulled = on; }); },
  tick() { if (this.warm && !--this.warm) { this.cull(true); this.body.view.root.visible = !!this.on; } },
  clear(G) { this.wait = 0; this.stop(G); const B = this.body; if (B) { World.scene.remove(B.view.root); free(B.view.root); this.body = null; } },

  // padla poslední rána: chvíli zůstane pohled z očí, pak přijde střih
  start(G, v, by) {
    if (!this.body || this.on || this.wait > 0 || G.phase !== 'fight' || G.mode === 'cvik' || (!v.isPlayer && G.foes.some(f => f !== v && !f.dead))) return false;
    const hit = by && by.atk; this.plan = { v, by, z: hit ? hit.z : pick(['L', 'R', 'U']) }; this.wait = REDUCED ? .1 : .26; G.phase = 'final'; G.holding = false; v.bleed = 0; v.buf = null; if (by) by.buf = null; v.blocking = v.wantBlock = false; v.atk = null; v.go('stun'); G.slow(.25, .3); return true;
  },
  cut(G) {
    const { v, by, z } = this.plan, me = G.me, lose = v === me, B = this.body, V = lose ? B : v, A = lose ? by || G.foes.find(f => !f.dead) : B;
    B.pos.copy(me.pos); B.yaw = me.yaw; B.push.set(0, 0, 0); B.vel.set(0, 0, 0); B.deadT = 0; B.hp = B.maxHp; B.st = lose ? 20 : 70; B.guard = z; B.go('idle'); B.cur.p.copy(B.P.guard[z].p); B.cur.q.copy(B.P.guard[z].q); B.cv.set(0, 0, 0); B.cw.set(0, 0, 0); B.view.root.visible = true; this.cull(true); this.warm = 0;
    if (lose) { me.go('dead'); me.view.onDrop = null; } me.view.root.visible = false; me.trail.m.visible = false; G.caster.visible = false; G.foes.forEach(f => f.trail.m.visible = false);
    const W = A.W, tip = A.view.weapon.userData.tip, bl = heavyW(A.spec.weapon), kind = !by ? 'sam' : z === 'U' || (z === 'D' && !W.stab) ? 'shora' : z === 'D' ? 'bod' : 'sek';
    const u = new V3(V.pos.x - A.pos.x, 0, V.pos.z - A.pos.z); if (u.lengthSq() < .01) u.set(-Math.sin(A.yaw), 0, -Math.cos(A.yaw)); u.normalize(); const d = kind === 'sam' ? Math.max(1.5, A.dist(V)) : kind === 'bod' ? .86 + tip : .72 + tip * (bl || ['sekera', 'halapartna'].includes(A.spec.weapon) ? .94 : .7);
    const F = this.on = { G, A, V, u, z: kind === 'shora' ? 'U' : z, kind, lose, s: 0, t: 0, at: kind === 'shora' ? .32 : .04, wind: .52, hold: kind === 'shora', spin: 0, a0: A.pos.clone(), v0: V.pos.clone(), a1: new V3(), v1: V.pos.clone() };
    F.a1.copy(V.pos).addScaledVector(u, -d); const r = F.a1.length(); if (r > ARENA_R - .3) { F.a1.multiplyScalar((ARENA_R - .3) / r); F.v1.copy(F.a1).addScaledVector(u, d); }
    V.hz = z; V.push.set(0, 0, 0); if (F.hold) { V.go('dead'); V.fallBack = false; } else V.go('stun'); V.open = true; V.view.onDrop = n => Snd.drop(n); A.atk = null; A.blocking = A.wantBlock = false; A.go('idle'); A.want.set(0, 0, 0); V.want.set(0, 0, 0); A.guard = F.z;
    if (kind === 'bod') { const lo = q => ({ p: q.p.clone().setY(q.p.y - .17), q: q.q }), P = A.P; A.P = { ...P, hit: { ...P.hit, D: lo(P.hit.D) }, end: { ...P.end, D: lo(P.end.D) } }; F.P = P; } // bod míří na hruď, ne na krk
    A.resolve = () => this.hit(); A.resolveKick = () => this.kicked();
    // kamera z té strany, kde je víc místa a kam svítí slunce
    const m = F.a1.clone().lerp(F.v1, .5), sun = World.sun.position, n = Math.hypot(sun.x, sun.z) || 1, side = s => { const x = -u.z * s, q = u.x * s; return Math.hypot(m.x + x * 2.8, m.z + q * 2.8) / ARENA_R - .4 * (x * sun.x + q * sun.z) / n; }; F.side = side(1) < side(-1) ? 1 : -1;
    F.cam = { a: 1.05, r: 3.1, h: 1.5, y: 1.2, f: .5, fov: 37 }; document.body.classList.add('film'); $('skip').textContent = Pad.on ? 'A přeskočí' : TOUCH ? 'Klepnutím přeskočíte' : 'Mezerník přeskočí'; if (!G.low) Post.u.dof.value = 1.7; this.camera(G, 0);
  },
  skip() { const F = this.on; if (F && F.s > .4) F.fast = true; },
  stop(G) {
    const F = this.on; if (!F) return; this.on = null; const me = G.me; document.body.classList.remove('film'); this.body.view.root.visible = false; delete F.A.resolve; delete F.A.resolveKick; if (F.P) F.A.P = F.P; if (!G.low) { Post.u.dof.value = .3; Post.u.foc.value.set(9, 34); }
    if (me) { if (!F.lose) { me.pos.copy(this.body.pos); me.yaw = this.body.yaw; me.atk = null; me.go('idle'); } me.view.root.visible = true; me.trail.m.visible = true; G.caster.visible = true; } G.cam.fov = G.fov; G.cam.updateProjectionMatrix();
  },

  // ---- průběh ----
  blood(k) { const { A, V, z, u } = this.on, bl = heavyW(A.spec.weapon), ar = V.spec.armor, h = V.state === 'dead' ? 1.12 : { U: 1.5, L: 1.28, R: 1.28, D: 1.16 }[z], p = V.pos.clone().addScaledVector(u, -.15).setY(h), d = u.clone().multiplyScalar(-1).setY(.35); World.emit(p, d, Math.round(26 * k), 'blood'); if (ar) World.emit(p, d, 16, 'spark'); World.splat(V.pos, 1.3 * k); if (!bl || !ar) A.view.bloody([.7, .5, .3][ar]); },
  hit() {
    const F = this.on, { G, A, V, z, u } = F, bl = heavyW(A.spec.weapon), ar = V.spec.armor; F.hitS = F.s; F.hitT = F.t; Pad.final(1, .8, 320); Snd.hit(ar, bl, true); Snd.ouch(F.lose ? 1 : V.voice ??= rand(.82, 1.08), .62); Snd.drum(.05); G.shake(.4); G.cheer(1); this.blood(1);
    V.view.wound(z, { r: .15, blood: (bl ? [.6, .35, .2] : [.8, .7, .5])[ar], dent: bl ? 1 : [0, .5, .8][ar] }); G.body(V, A, F.kind === 'shora' ? -2 : 5.5, { L: 1, R: -1, U: 0, D: 0 }[z] * .8);
    if (F.kind === 'sek') { V.go('dead'); V.fallBack = false; F.spin = z === 'L' ? 2.4 : -2.4; V.push.copy(u).multiplyScalar(1.5); }
    if (F.kind === 'shora') { F.hold = false; F.spin = pick([-1, 1]) * .95; V.push.copy(u).multiplyScalar(.6); }
    if (F.kind === 'bod') { F.stab = true; V.go('pierce'); }
  },
  kicked() { const F = this.on, { V, u, G } = F; Pad.final(.8, .3, 180); Snd.kick(); this.blood(.6); V.go('dead'); V.fallBack = true; V.push.copy(u).multiplyScalar(2.4); G.shake(.3); G.body(V, F.A, 5); },
  landed() {
    const F = this.on, G = F.G; F.landS = F.s; uCheer.value = 1; for (let i = 0; i < 3; i++) World.splat(F.V.pos, 1.5); G.ended(F.lose ? G.me : F.V);
  },
  frame(G, real) {
    const F = this.on, { A, V } = F; let k = 1; if (F.fast) k = 3.5; else if (!REDUCED) { if (F.hitS !== undefined) { const q = F.s - F.hitS; k = q < .09 ? .02 : q < .55 ? .22 : lerp(.22, 1, sm(.55, 1.25, q)); if (F.kind === 'bod' && V.state !== 'dead') k = Math.min(k, .8); } else if (A.state === 'strike' || (A.state === 'wind' && A.t > F.wind - .08)) k = .55; }
    const dt = Math.min(.05, real * k); F.s += real; F.t += dt; NOW += dt; World.update(dt || .0001);
    const g = sm(0, F.at + F.wind, F.t); if (F.hitS === undefined) { A.pos.lerpVectors(F.a0, F.a1, g); V.pos.lerpVectors(F.v0, F.v1, g); A.yaw = A.angTo(V); }
    if (!F.go && F.t >= F.at) { F.go = true; if (F.kind === 'sam') { F.hitS = F.s; F.hitT = F.t; V.go('dead'); V.fallBack = Math.random() < .5; G.cheer(1); Snd.drum(.05); } else { A.atk = { z: F.z, heavy: true, wind: F.wind, strike: .15, charging: false }; A.go('wind'); } }
    if (F.hitS === undefined && V.state === 'stun') V.t = Math.min(V.t, .9);
    if (F.stab) { if (F.t - F.hitT < .38) A.t = Math.min(A.t, .15); else { F.stab = false; A.atk = null; A.kicked = false; A.go('kick'); } }
    if (F.spin && V.state === 'dead') { const q = F.spin * (1 - Math.exp(-dt * 4.2)); V.yaw += q; F.spin -= q; }
    A.update(dt); if (V.state === 'dead' && F.hold) V.deadT = Math.min(V.deadT, .4 - dt); V.update(dt); for (const f of G.foes) if (f !== A && f !== V) { f.want.set(0, 0, 0); f.update(dt); }
    if (F.landS === undefined) { if (V.state === 'dead' && (V.landed || V.deadT > 1.6)) this.landed(); } else if (!F.cheer && F.s - F.landS > .45) { F.cheer = true; A.atk = null; A.go('win'); }
    if ((F.br = (F.br ?? 1.1) - dt) < 0) { F.br = 1.05; const d = new V3(-Math.sin(A.yaw), -.15, -Math.cos(A.yaw)); World.emit(new V3(A.pos.x, 1.56, A.pos.z).addScaledVector(d, .24), d, 5, 'breath'); }
    this.camera(G, real); World.scene.updateMatrixWorld();
  },
  camera(G, real) { // nejdřív zezadu ze strany, po ráně zblízka, nakonec od země na vítěze
    const F = this.on, c = G.cam, C = F.cam, { A, V, u } = F, st = F.landS !== undefined ? 2 : F.hitS !== undefined ? 1 : 0, w = { sek: 1.55, shora: 1.7, bod: 1.5, sam: 1.75 }[F.kind], fl = sm(V.fallBack ? .2 : .42, V.fallBack ? .85 : 1.02, V.deadT) * .8 * (V.fallBack ? 1 : -1), L = _fl.set(V.pos.x + Math.sin(V.yaw) * fl, 0, V.pos.z + Math.cos(V.yaw) * fl), gap = Math.hypot(L.x - A.pos.x, L.z - A.pos.z);
    const to = st === 2 ? { a: 2.12 + (REDUCED ? 0 : Math.min(3, F.s - F.landS) * .05), r: Math.max(3.2, 1.7 + gap * .85), h: .62, y: .98, f: .5, fov: 41 } : st ? { a: w, r: Math.max(2.7, 1.25 + gap), h: 1.2, y: F.kind === 'shora' || V.deadT > .3 ? .82 : 1.12, f: .54, fov: 36 } : { a: 1.3, r: 2.95, h: 1.42, y: F.hold ? 1.02 : 1.2, f: .55, fov: 36 };
    const q = 1 - Math.exp(-real * (st === 2 ? 1.5 : 2.1) * (F.fast ? 3 : 1)); if (REDUCED) { if (F.st !== st) Object.assign(C, to); } else for (const k in to) C[k] += (to[k] - C[k]) * q; F.st = st;
    const s = Math.sin(C.a) * F.side, o = -Math.cos(C.a), px = u.x * o - u.z * s, pz = u.z * o + u.x * s, T = new V3().lerpVectors(A.pos, L, C.f); this.trauma = 0; G.trauma = Math.max(0, G.trauma - real * 1.9); const n = G.trauma ** 2, t = F.s, hx = REDUCED ? 0 : Math.sin(t * 1.7) * .012 + Math.sin(t * 41) * n * .05, hy = REDUCED ? 0 : Math.sin(t * 2.3 + 1) * .01 + Math.sin(t * 53) * n * .05;
    c.position.set(T.x + px * C.r, C.h, T.z + pz * C.r); const r = Math.hypot(c.position.x, c.position.z), R = ARENA_R + .35; if (r > R) { c.position.x *= R / r; c.position.z *= R / r; } c.lookAt(T.x + hx, C.y + hy, T.z + hx); c.fov = C.fov * (G.portrait ? 1.5 : 1); c.updateProjectionMatrix(); if (!G.low) { const d = c.position.distanceTo(T); Post.u.foc.value.set(d + 1.2, d + 11); }
  }
};
