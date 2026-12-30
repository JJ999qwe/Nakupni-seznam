'use strict';
// Pravidla souboje: jeden bojovník = jeden stavový automat. Hráč i soupeři používají stejná pravidla.
let NOW = 0; // herní čas (zpomaluje se spolu se hrou)
const ease = { out: t => 1 - (1 - t) * (1 - t), in: t => t * t * (1.2 - .2 * t), io: t => t * t * (3 - 2 * t) };
const PERFECT_TAIL = .02, _eu = new T3.Euler();

class Fighter {
  constructor(spec, game, isPlayer) {
    this.spec = spec; this.game = game; this.isPlayer = isPlayer; this.W = WEAPONS[spec.weapon]; this.A = ARMORS[spec.armor]; this.P = POSES[(isPlayer ? 'fp' : '') + this.W.type]; this.sharp = 1 + .08 * (spec.sharp || 0);
    this.hp = this.maxHp = spec.hp; this.st = 100; this.pos = new V3(); this.vel = new V3(); this.want = new V3(); this.yaw = 0; this.state = 'idle'; this.t = 0; this.guard = 'R'; this.blocking = false; this.blockAt = -9; this.relAt = -9; this.okPerfect = true; this.lastUse = -9; this.riposte = -9; this.bleed = 0; this.combo = ''; this.comboAt = -9; this.buf = null; this.push = new V3(); this.wind = 1; this.dmgK = 1;
    this.cur = { p: this.P.guard.R.p.clone(), q: this.P.guard.R.q.clone() }; this.from = { p: new V3(), q: new Q() }; this.scur = { p: SH.idle.p.clone(), q: SH.idle.q.clone() }; this.cv = new V3(); this.cw = new V3(); this.sv = new V3(); this.sw = new V3(); this.to = { p: new V3(), q: new Q() }; this.vary = new Q(); this.bounce = 0; this.lead = 1; this.hz = 'R'; this.kickK = 0; this.deadT = 0; this.stepD = 0; this.hitsTaken = 0;
    this.view = isPlayer ? new FPRig(spec) : new Knight(spec);
  }
  get dead() { return this.state === 'dead'; }
  maxSt() { return 45 + 55 * Math.max(0, this.hp) / this.maxHp; }
  use(n) { if (this.spec.inf) return; this.st = Math.max(0, this.st - n); this.lastUse = NOW; }
  go(s) { if (s === 'wind') { this.bounce = 0; this.vary.setFromEuler(new T3.Euler(rand(-.13, .13), rand(-.1, .1), rand(-.13, .13))); } this.state = s; this.t = 0; if (s !== 'dead') this.landed = false; this.from.p.copy(this.cur.p); this.from.q.copy(this.cur.q); }
  dist(o) { return Math.hypot(o.pos.x - this.pos.x, o.pos.z - this.pos.z); }
  angTo(o) { return Math.atan2(-(o.pos.x - this.pos.x), -(o.pos.z - this.pos.z)); }
  angErr(o) { const d = this.angTo(o) - this.yaw; return Math.abs(Math.atan2(Math.sin(d), Math.cos(d))); }
  free() { return this.state === 'idle' || (this.state === 'recover' && this.t > .06); }
  get limp() { return this.isPlayer ? 0 : clamp((.45 - this.hp / this.maxHp) / .3, 0, 1); } // zraněný soupeř kulhá
  ttc() { const a = this.atk; if (!a) return 9; if (this.state === 'wind') return Math.max(0, a.wind + (a.charging ? .3 : 0) - this.t) + a.strike; if (this.state === 'strike') return a.strike - this.t; return 9; }

  jolt(x, y, z, k = 1, a = 5) { this.cv.x += x * k; this.cv.y += y * k; this.cv.z += z * k; this.cw.x += z * a * k; this.cw.z -= x * a * k; this.sv.x += x * k * .8; this.sv.y += y * k * .8; this.sv.z += z * k; this.sw.x += z * 3 * k; } // náraz do zbraně

  // ---- povely ----
  attack(z, o = {}) {
    if (this.dead) return false; this.guard = z;
    if (this.isPlayer) { const th = this.game.threat(this); if (th && this.canMaster(th, z)) return this.master(th, z); }
    if (!this.free()) { if (['wind', 'strike', 'follow', 'recover', 'hurt', 'dodge', 'kick'].includes(this.state)) this.buf = { z, at: NOW }; return false; }
    const cost = this.W.stam * (o.heavy ? 1.5 : 1); if (this.st < 6) { this.game.on('tired', this); return false; }
    this.blocking = false; const rip = NOW < this.riposte, sp = this.W.speed * (this.st < 25 ? .82 : 1);
    this.atk = { z, heavy: !!o.heavy, rip, wind: (o.wind ?? (this.isPlayer ? .3 : .6)) * (o.heavy && !this.isPlayer ? 1.35 : 1) * (rip ? .7 : 1) / sp, strike: .13 / sp, charging: false, held: !!o.held };
    this.use(cost); this.riposte = -9; this.go('wind'); this.buf = null; this.game.on('attack', this); return true;
  }
  canMaster(th, z) { const f = th.f; return !f.atk.master && th.ttc <= this.window() + .03 && z === f.atk.z && this.st > 8 && (this.free() || (this.state === 'wind' && this.t < .12)) && !this.noMaster; }
  master(th, z) { const f = th.f; f.atk = null; f.go('recoil'); f.lock = 1; this.blocking = false; this.atk = { z, master: true, wind: .13, strike: .11 }; this.use(this.W.stam * .7); this.go('wind'); this.game.on('master', this, f); return true; }
  release() { if (this.atk) this.atk.held = false; }
  block(on) {
    if (this.dead) return; if (!on) { if (this.blocking) this.relAt = NOW; this.blocking = this.wantBlock = false; return; }
    this.wantBlock = true; if (this.state === 'wind' && !this.atk.master) { this.feint(); }
    if (!this.free() || this.blocking) return; if (this.state !== 'idle') this.go('idle');
    this.okPerfect = NOW - this.blockAt > .38; this.blocking = true; this.blockAt = NOW; this.game.on('blockstart', this);
  }
  feint() { this.atk = null; this.use(4); this.go('idle'); this.game.on('feint', this); }
  dodge(x, z) { if (!this.free() || this.st < 8) return false; this.blocking = false; const l = Math.hypot(x, z) || 1; this.dd = [x / l, z / l]; this.use(13); this.go('dodge'); this.game.on('dodge', this); return true; }
  kick() { if (!this.free() || this.st < 8) return false; this.blocking = false; this.kicked = false; this.use(10); this.go('kick'); this.game.on('kickstart', this); return true; }
  window() { return this.isPlayer ? this.game.diff.pw + this.W.pw : .11; } // soupeř má dokonalý kryt, jen když ho opravdu načasuje

  // ---- krok simulace ----
  update(dt) {
    this.t += dt; const a = this.atk;
    if (!this.dead) {
      if (NOW - this.lastUse > .7) this.st += dt * (this.blocking ? 6 : 19); this.st = Math.min(this.st, this.maxSt()); if (this.spec.inf) this.hp = this.maxHp;
      if (this.bleed > 0) { this.hp -= Math.min(this.bleed, 2.2) * dt; this.bleed -= dt * .8; if (this.hp <= 0) this.die(null); }
      if (this.combo && NOW - this.comboAt > 2.4) this.combo = '';
    } else this.deadT += dt;
    switch (this.state) {
      case 'wind': if (this.isPlayer && !a.heavy && !a.master && !a.rip && a.held) a.charging = true;
        if (a.charging && !a.held) { a.charging = false; if (this.t > a.wind + .26) a.heavy = true; }
        if (this.t >= a.wind + (a.charging ? .3 : 0)) { if (a.charging) { a.heavy = true; a.charging = false; this.use(this.W.stam * .5); } this.go('strike'); Snd.whoosh(a.heavy || a.master, this.W.type !== 'one' && this.W.speed < .95 ? 1 : 0, this.game.pan(this)); this.game.on('swing', this); } break;
      case 'strike': if (this.t >= a.strike) { this.go('follow'); this.resolve(a); } break;
      case 'follow': if (this.t >= .18) { this.go('recover'); this.atk = null; } break;
      case 'recover': if (this.t >= (this.isPlayer ? .28 : .36)) this.go('idle'); break;
      case 'recoil': if (this.t >= (this.lock ? .75 : .6)) { this.lock = 0; this.go('idle'); } break;
      case 'hurt': if (this.t >= (this.isPlayer ? .26 : .4)) this.go('idle'); break;
      case 'stun': if (this.t >= 1.15) this.go('idle'); break;
      case 'dodge': if (this.t >= .36) this.go('idle'); break;
      case 'kick': if (!this.kicked && this.t >= .2) { this.kicked = true; this.resolveKick(); } if (this.t >= .5) this.go('idle'); break;
    }
    if (this.buf && this.free()) { const b = this.buf; this.buf = null; if (NOW - b.at < .4) this.attack(b.z, { held: this.isPlayer && this.game.holding }); }
    if (this.wantBlock && this.free() && !this.blocking) this.block(true);
    this.move(dt); this.animate(dt);
  }
  move(dt) {
    let sp = { idle: this.blocking ? 1.35 : 2.2, wind: 1.2, strike: .6, follow: .5, recover: 1.4 }[this.state] || 0; if (this.isPlayer && this.game.sprint && this.state === 'idle' && !this.blocking) sp = 3.7; sp *= (1 - this.spec.armor * .04) * (this.spd || 1) * (1 - .2 * this.limp);
    const s = Math.sin(this.yaw), c = Math.cos(this.yaw); let x = this.want.x * sp * (this.isPlayer ? 1 : .68), z = this.want.z * sp; /* soupeř krouží rozvážněji */ if (this.state === 'dodge') { const k = 5.4 * (1 - this.t / .36 * .7); x = this.dd[0] * k; z = this.dd[1] * k; }
    const foe = this.game.target(this); if (this.state === 'dodge') { const q = this.back ? .8 : 1; x *= q; z *= q; } if ((this.state === 'wind' || this.state === 'strike') && foe && !foe.dead) { const d = this.dist(foe) - this.W.reach * .74; if (d > 0 && d < 2) z -= Math.min(d * 5, 3); }
    const k = 1 - Math.exp(-(this.state === 'dodge' ? 16 : 7.5) * dt); this.vel.x += (x - this.vel.x) * k; this.vel.z += (z - this.vel.z) * k; let wx = this.vel.x * c + this.vel.z * s, wz = -this.vel.x * s + this.vel.z * c;
    if (!this.dead) { this.pos.x += wx * dt; this.pos.z += wz * dt; } this.pos.addScaledVector(this.push, dt); this.push.multiplyScalar(Math.exp(-7 * dt)); const r = Math.hypot(this.pos.x, this.pos.z); if (r > ARENA_R) { this.pos.x *= ARENA_R / r; this.pos.z *= ARENA_R / r; }
    this.stepD += Math.hypot(this.vel.x, this.vel.z) * dt; if (this.stepD > .8 && !this.dead) { this.stepD = 0; this.game.step1(this, wx, wz); if (this.isPlayer) this.game.foot = 1; }
  }
  animate(dt) { // cíl pózy podle stavu, pružiny ho plynule dohánějí
    const P = this.P, a = this.atk, S = this.state, cur = this.cur, f = this.from, to = this.to; let g, k = 1, w = 13, z1 = .9, arc = .05, tw = 0, hip = null, ln = -.05, rl = 0, cr = .04, kick = 0, step = 0, shift = 0, rush = false, bw = 9, fr = 0, sh = SH.idle, vary = 0;
    if (this.blocking) this.seenB = (this.seenB || 0) + dt; else this.gone = (this.gone || 0) + dt; if (this.blocking ? this.isPlayer || this.seenB > .035 : this.isPlayer || this.gone > .11) { if (this.shown !== this.blocking) { this.shown = this.blocking; this.shownT = 0; } if (this.blocking) this.gone = 0; else this.seenB = 0; } this.shownT = (this.shownT || 0) + dt; // kryt soupeře je vidět, až když ho opravdu drží: jeden snímek sem a tam by cukl rukou
    const z = a ? a.z : this.guard, side = { L: -1, R: 1, U: .35, D: .5 }[z], TW = { U: -.22, R: -.62, L: .6, D: -.42 }[z]; if (S === 'idle' || S === 'recover' && this.t > .12) this.lead = this.guard === 'L' ? -1 : 1;
    if (S === 'wind') { // váha dozadu, boky vyrazí o chvilku dřív než paže
      g = P.wind[z]; const q = clamp(this.t / a.wind, 0, 1), left = a.wind + (a.charging ? .3 : 0) - this.t, pre = left < .07 && !a.charging; k = this.isPlayer ? ease.out(q) : ease.io(Math.min(1, q * 1.12)) * (1 + .05 * sm(.8, 1, q)); w = this.isPlayer ? 34 : 24; vary = k; tw = TW * (a.charging || a.heavy ? 1.35 : 1.1); hip = pre ? -TW * .5 : TW * .7; shift = pre ? .02 : -.07; ln = z === 'U' ? .13 : z === 'D' ? -.1 : .02; rl = -side * .05; cr = pre ? .1 : .07; bw = pre ? 20 : 10; sh = SH.atk; if (pre) { step = 1; rush = true; if (this.passing !== a) { this.passing = a; this.lead = z === 'L' ? 1 : -1; } } }
    else if (S === 'strike') { g = P.hit[z]; k = ease.in(clamp((this.t + .018) / a.strike, 0, 1)); w = 85; z1 = 1; arc = z === 'D' ? 0 : .07; tw = -TW * .8; hip = -TW * .75; shift = z === 'D' ? .17 : .1; ln = z === 'U' ? -.4 : z === 'D' ? -.24 : -.24; rl = side * .07; cr = .14; step = 1; rush = true; bw = 24; sh = SH.atk; vary = 1 - k; }
    else if (S === 'follow') { const q = clamp((this.t + .015) / .18, 0, 1); if (this.bounce) { g = P.wind[z]; k = .5 * ease.out(q); w = 26; z1 = .6; tw = TW * .2; hip = -TW * .2; shift = .02; ln = -.06; bw = 14; } else { g = P.end[z]; k = ease.out(q); w = 40; tw = -TW * 1.3; hip = -TW * .8; shift = z === 'D' ? .17 : .12; ln = z === 'U' ? -.42 : -.26; rl = side * .1; bw = 17; vary = k * .7; } cr = .14; step = 1; sh = SH.atk; }
    else if (S === 'recover') { g = P.guard[this.guard]; k = ease.io(clamp(this.t / .34, 0, 1)); w = 17; z1 = .8; arc = -.03; cr = .07; bw = 8; }
    else if (S === 'recoil') { g = P.wind[z]; w = 15; z1 = .55; tw = TW * .9; ln = .2; rl = -side * .09; shift = -.1; cr = .08; }
    else if (S === 'hurt') { g = P.hurt.U; w = 15; z1 = .65; const h = { L: 1, R: -1, U: .3, D: 0 }[this.hz]; tw = h * .42; rl = -h * .1; ln = this.hz === 'D' ? -.3 : this.hz === 'U' ? -.16 : .12; shift = -.09; cr = .12; bw = 13; }
    else if (S === 'stun') { g = P.stun.U; w = 8; z1 = .6; ln = -.32 + Math.sin(this.t * 6) * .07; tw = Math.sin(this.t * 4.1) * .18; cr = .15; bw = 7; sh = this.open ? SH.dead : SH.atk; }
    else if (S === 'pierce') { g = P.stun.U; w = 7; z1 = .6; ln = -.5; tw = .22; rl = .05; cr = .15; shift = -.05; bw = 18; sh = SH.dead; }
    else if (S === 'win') { const up = this.t < 2.1; fr = up ? sm(.05, .45, this.t) : sm(2.6, 2.1, this.t); g = up ? P.win.U : P.low.U; w = up ? 8 : 5; z1 = .8; ln = up ? .09 : -.05; cr = .02; bw = 6; vary = -1; _v2.set(0, Math.sin(this.t * 9) * (up ? .03 : 0), 0); }
    else if (S === 'dead') { g = P.dead.U; w = 7; sh = SH.dead; ln = 0; cr = .03; }
    else if (S === 'kick') { g = P.kick.U; const q = this.t; kick = q < .2 ? ease.in(q / .2) : Math.max(0, 1 - (q - .24) / .24); kick = sm(0, 1, kick); w = 15; ln = .24 * kick; hip = -.3 * kick; tw = .25 * kick; shift = .1 * kick; cr = .07; bw = 15; }
    else if (S === 'dodge') { g = P.guard[this.guard]; w = 16; cr = .17 * Math.sin(clamp(this.t / .36, 0, 1) * 3.14) + .04; rl = -this.dd[0] * .2; ln = this.dd[1] * .1 - .08; bw = 15; rush = true; }
    else if (this.shown) { const th = this.game.incoming(this), bz = th ? mirror(th) : this.guard; g = P.block[bz]; w = this.isPlayer ? 27 : lerp(9, 27, sm(0, .1, this.shownT)); z1 = .8; sh = SH[bz]; ln = th ? -.1 : -.04; cr = .1; shift = th ? .03 : -.03; tw = { L: .22, R: -.22, U: 0, D: 0 }[bz]; bw = 14; }
    else { g = P.guard[this.guard]; tw = TW * .3; const T = uTime.value + (this.isPlayer ? 0 : this.maxHp); ln += Math.sin(T * .9) * .012; vary = -1; ln -= this.limp * .1; _v2.set(Math.sin(T * 1.3) * .013, Math.sin(T * 1.9) * .008 - this.limp * .07, Math.sin(T * .8) * .01); }
    const moving = S === 'wind' || S === 'strike' || S === 'follow' || S === 'recover'; if (moving) { arcPos(to.p, f.p, g.p, k, arc); to.q.slerpQuaternions(f.q, g.q, clamp(k * (S === 'strike' && z !== 'D' ? .82 + .18 * k : 1), 0, 1.06)); } else { to.p.copy(g.p); to.q.copy(g.q); if (vary < 0) { to.p.add(_v2); _q.setFromEuler(_eu.set(_v2.z * 3, 0, _v2.x * 3)); to.q.premultiply(_q); } }
    if (vary > 0) { _q.identity().slerp(this.vary, vary); to.q.premultiply(_q); }
    Spr.vec(cur.p, this.cv, to.p, w, z1, dt); Spr.quat(cur.q, this.cw, to.q, w, z1, dt); const ws = S === 'dead' ? 7 : this.shown ? this.isPlayer ? 24 : lerp(9, 24, sm(0, .1, this.shownT)) : 11; Spr.vec(this.scur.p, this.sv, sh.p, ws, .75, dt); Spr.quat(this.scur.q, this.sw, sh.q, ws, .75, dt); this.kickK = kick;
    const v = this.view; if (this.isPlayer) v.set(cur, this.scur, { dt, kick, br: Math.sin(this.bp = (this.bp || 0) + dt * (1.7 + (1 - this.st / 100) * 2.4)) * (.002 + (1 - this.st / 100) * .007) }); else { v.root.position.set(this.pos.x, v.root.position.y, this.pos.z); v.root.rotation.y = this.yaw; v.root.rotation.order = 'YXZ'; v.set(cur, this.scur, { vx: this.vel.x, vz: this.vel.z, hip: hip ?? tw * .5, twist: tw, lean: ln, roll: rl, crouch: cr, shift, kick, step: step ? (z === 'D' ? 1.25 : 1) : 0, lead: this.lead, rush, w: bw, stun: S === 'stun', tired: 1 - this.st / 100, dead: this.deadT, back: this.fallBack, free: fr, limp: this.limp }, dt); }
    if (this.dead) { if (!this.fallBack && this.deadT >= .36 && this.deadT - dt < .36) this.game.on('knees', this); if (!this.landed && (v.fall ? v.fall.down || this.deadT > 1.4 : this.isPlayer && this.deadT >= 1.02)) { this.landed = true; this.game.on('land', this); } }
  }

  // ---- vyhodnocení zásahu ----
  resolve(a) {
    const G = this.game, d = G.target(this); if (!d || d.dead) return; const dist = this.dist(d), facing = this.angErr(d) < (a.z === 'U' || a.z === 'D' ? .36 : .62);
    if (dist > this.W.reach || !facing || (d.state === 'dodge' && d.t < .3)) { this.combo = ''; G.on('miss', this, d); return; }
    const W = this.W; let base = a.z === 'D' ? { stab: W.stab, slash: 0, blunt: W.stab ? 0 : W.blunt * .8 } : { slash: W.slash, stab: 0, blunt: W.blunt }; let mult = this.sharp * this.dmgK * (a.heavy ? 1.65 : 1) * (a.rip ? 1.2 : 1) * (a.master ? 1.7 : 1) * (.7 + .3 * this.st / 100) * rand(.93, 1.07);
    // komba
    let combo = null; if (NOW - this.comboAt > 2.4) this.combo = ''; const seq = (this.combo + a.z).slice(-3); if (!a.master) combo = W.combos.find(c => seq.endsWith(c.s)) || null;
    const front = d.angErr(this) < 1.35, can = d.blocking && d.state === 'idle' && front && !a.master, early = NOW - d.blockAt; const perfect = can && d.okPerfect && early <= d.window() + PERFECT_TAIL;
    if (perfect) { this.combo = ''; this.atk = null; this.go('recoil'); d.riposte = NOW + .95; d.st = Math.min(d.maxSt(), d.st + 6); this.push.set(Math.sin(this.yaw), 0, Math.cos(this.yaw)).multiplyScalar(1.6); this.jolt(a.z === 'R' ? 1.4 : -1.4, 1.2, 2.2, 1, 7); d.jolt(0, 0, -.8, 1, -3); G.on('perfect', d, this); return; }
    if (W.near && dist < W.near) mult *= .55; this.combo = combo ? '' : seq; this.comboAt = NOW; const A = d.A; if (combo) { mult *= combo.m; G.on('combo', this, d, combo); }
    const raw = (base.slash + base.stab + base.blunt) * mult; let dmg = (base.slash * (1 - A.slash) + base.stab * (1 - A.stab) + base.blunt * (1 - A.blunt)) * mult * .84 * (a.z === 'U' ? 1.08 : 1);
    const jx = { R: -1, L: 1, U: 0, D: 0 }[a.z], hv = a.heavy || a.master ? 1.6 : 1; if (can && !combo) { this.bounce = 1; this.jolt(-jx * .9, .5, 1.3, 1, 5); d.jolt(-jx * .7, a.z === 'U' ? -1.3 : .1, 1.5, hv, 3); const drain = raw * d.W.drain * (a.heavy ? 1.25 : .95) * (d.isPlayer ? 1 : .58); d.use(drain); d.hp -= dmg * .07; d.push.set(-Math.sin(this.yaw), 0, -Math.cos(this.yaw)).multiplyScalar(a.heavy ? 2.6 : 1.3); if (d.st <= 0) { d.blocking = d.wantBlock = false; d.go('stun'); G.on('break', d, this); } else G.on('blocked', d, this); if (d.hp <= 0) d.die(this); return; }
    if (d.state === 'stun') dmg *= 1.25; d.hp -= dmg; d.hitsTaken++; d.combo = ''; if (a.z === 'D' && W.stab) d.bleed += 1.5; if (combo?.bleed) d.bleed += combo.bleed; const poise = d.raging && d.state === 'wind' && !a.heavy && !a.master && !combo; /* rozzuřený soupeř se obyčejnou ranou zastavit nedá */ d.push.set(-Math.sin(this.yaw), 0, -Math.cos(this.yaw)).multiplyScalar(poise ? .6 : a.heavy || a.master ? 3 : 1.5); d.use(poise ? 0 : 6); if (!poise) d.atk = null; d.fallBack = Math.random() < .65;
    G.on('hit', this, d, { dmg, z: a.z, heavy: a.heavy, master: a.master, combo }); if (d.hp <= 0) { d.die(this); return; } d.hz = a.z; d.jolt(jx, a.z === 'U' ? -1.4 : -.3, .9, hv, 4); if (poise) return; d.blocking = false; d.go(combo?.stun || a.master ? 'stun' : 'hurt');
  }
  resolveKick() {
    const G = this.game, d = G.target(this); if (!d || d.dead || this.dist(d) > 1.85 || this.angErr(d) > .6 || (d.state === 'dodge' && d.t < .3)) { G.on('miss', this, d); return; }
    d.push.set(-Math.sin(this.yaw), 0, -Math.cos(this.yaw)).multiplyScalar(5); const b = d.blocking; d.use(b ? 24 : 12); d.hp -= 2; d.blocking = d.wantBlock = false; d.atk = null; d.hz = 'D'; d.jolt(0, .4, 1.6, 1, 3); d.go(b ? 'stun' : 'hurt'); G.on('kick', this, d, b); if (d.hp <= 0) d.die(this);
  }
  die(by) { this.hp = 0; this.atk = null; this.blocking = this.wantBlock = false; if (Final.start(this.game, this, by)) return; this.go('dead'); this.game.on('death', this, by); }
}

class AI { // společná pravidla + styl boje ze STYLES
  constructor(f, d) { this.f = f; this.a = f.spec.ai; this.d = d; this.S = STYLES[this.a.style] || { dist: [.1, .7], side: .45, zones: 'UULRLRD' }; f.spd = this.S.spd || 1; this.cd = rand(1, 2); this.side = pick([-1, 1]); this.sideT = 1; this.gT = 1; this.resp = null; this.fool = -9; this.chain = 0; this.press = 0; this.ring = .6; this.seen = ''; this.backT = 0; this.raging = false; }
  update(dt) {
    const f = this.f, G = f.game, p = G.target(f), a = this.a, S = this.S; f.want.set(0, 0, 0); if (f.dead || !p) return; const dist = f.dist(p);
    if (f.state !== 'strike' && f.state !== 'follow') { const o = f.ys ||= { x: 0, v: 0 }, d = f.yaw - f.angTo(p), e = Math.atan2(Math.sin(d), Math.cos(d)); o.x = e; Spr.num(o, 0, 15, 1, dt); o.v = clamp(o.v, -6, 6); f.yaw += clamp(o.x - e, -6 * dt, 6 * dt); } else if (f.ys) f.ys.v = 0; // otáčí se plynule, ne trhnutím
    if (p.dead || G.phase !== 'fight') { f.block(false); return; }
    if (S.rage && !this.raging && f.hp < f.maxHp * S.rage) { this.raging = f.raging = true; f.st = f.maxSt(); this.cd = .35; G.on('rage', f); }
    const R = this.raging; this.press = Math.max(0, this.press - dt * .5); if ((this.gT -= dt) < 0) { this.gT = S.shift ? rand(S.shift, S.shift * 2.4) : rand(1.2, 2.8); if (f.state === 'idle') f.guard = pick(['U', 'L', 'R', 'R', 'D']); }
    // obrana
    const r = this.resp; if (r) {
      const at = r.src, live = at.atk === r.atk && r.atk; if (!live) { this.resp = null; if (f.blocking) { this.fool = NOW + .65; } f.block(false); }
      else { const c = at.ttc(); if (r.kind === 'block' && NOW >= r.at) f.block(true); if (r.kind === 'perfect' && c < .1 && !f.blocking && f.free()) f.block(true); if (r.kind === 'dodge' && c < .17) { f.dodge(pick([-1, 1]), .3); this.resp = null; } if (r.kind === 'master' && c < .08 && f.free() && !r.atk.master) { this.resp = null; f.master({ f: at }, r.atk.z); } }
    } else if (f.blocking && !this.hold) f.block(false);
    if (this.hold && (this.hold -= dt) <= 0) { this.hold = 0; if (!this.resp) f.block(false); }
    // pohyb
    const tok = G.token(f), tired = f.st < 24, want = f.W.reach * .8 + (tired ? 1.1 : tok ? this.ring : 1.7); if ((this.sideT -= dt) < 0) { this.sideT = rand(.9, 2.8); this.side = pick([-1, 0, 1, 1, -1]); this.ring = rand(...(R ? [0, .15] : S.dist)); }
    const e = dist - want; f.want.z = clamp(-e * 1.6, -1, .8); f.want.x = this.side * S.side * (Math.abs(e) < 1.2 ? 1 : .3); if (tired && f.state === 'idle' && !this.resp && dist < 2.6 && !this.hold) { f.block(true); this.hold = .7; }
    if ((this.backT -= dt) > 0 && !tired) { f.want.z = 1; f.want.x = this.side * .4; }
    if (S.keep && tok && dist < f.W.reach * .7 && f.state === 'idle') { f.want.z = 1; if (dist < 1.7 && this.cd < .5 && f.st > 26 && Math.random() < dt * 2.2) { if (Math.random() < .55) f.kick(); else { this.hopBack(); } } } // zblízka si dělá místo
    // útok
    if (f.state === 'idle' && !this.resp && tok) {
      const open = p.state === 'recover' || (p.state === 'follow' && !p.bounce) || p.state === 'recoil' || (p.state === 'dodge' && p.t > .28); // hráč minul nebo se nestihl vrátit
      if (S.punish && open && !this.tried && dist < f.W.reach * 1.1) { this.tried = true; if (Math.random() < S.punish * .8 * this.d.smart) { this.cd = 0; this.quick = .82; } } if (!open) this.tried = false;
      if (S.wall && !tired && this.cd > .3 && dist < 4 && dist > f.W.reach * .95 && !this.hold && f.st > 45 && NOW > this.fool) { f.block(true); this.hold = .35; } // zeď se zavírá, jen když se blíží
    }
    if (f.state === 'idle' && !this.resp && tok && (!this.hold || (S.wall && !tired))) {
      this.cd -= dt * (NOW < f.riposte ? 4 : S.push && p.blocking ? 1.4 : 1) * (R ? 1.7 : 1); const near = dist < f.W.reach * 1.18;
      if (this.next && NOW >= this.next.at) { const n = this.next; this.next = null; if (near) this.strike(n.z); }
      else if (!this.next && this.cd <= 0 && !tired) { f.want.z = -1; if (near) { this.hold = 0; if (f.blocking) f.block(false); if (dist < 1.8 && Math.random() < a.kick * (p.blocking ? 2.2 : .5)) { f.kick(); this.cd = .35; } else { this.chain = 1 + (Math.random() * (a.chain + (R ? 1 : 0)) | 0); this.strike(); } } }
    }
    if (f.state === 'wind' && this.willFeint && f.t > f.atk.wind * .62) { this.willFeint = false; f.feint(); f.block(false); this.next = { z: pick(['U', 'L', 'R', 'D'].filter(z => z !== this.lastZ)), at: NOW + .06 }; }
    if (S.hop && this.was === 'recover' && f.state === 'idle' && this.chain <= 0 && f.st > 20 && dist < 2.8 && Math.random() < S.hop) this.hopBack(); this.was = f.state;
  }
  hopBack() { this.f.dodge(rand(-.6, .6), 1); this.f.back = true; this.backT = .45; this.cd = Math.max(this.cd, .5); }
  strike(z) {
    const f = this.f, a = this.a, R = this.raging; f.back = false; z = z || pick(this.S.zones); this.lastZ = z; this.willFeint = !R && Math.random() < a.feint; const heavy = !this.willFeint && Math.random() < a.heavy + (R ? .12 : 0);
    if (f.attack(z, { heavy, wind: a.wind * this.d.wind * (this.quick || 1) * (R ? .92 : 1) * rand(.94, 1.1) })) { this.quick = 0; this.chain--; this.cd = this.chain > 0 ? .08 : rand(...a.cd) / Math.sqrt(this.d.smart); }
  }
  threat(src) { // hráč napřahuje
    const f = this.f, a = this.a, s = this.d.smart, S = this.S; if (f.dead || f.dist(src) > src.W.reach * 1.35) return; const z = src.atk.z; this.seen = (this.seen + z).slice(-4); if (!f.free()) return; const cover = mirror(z) === f.guard;
    const know = S.learn ? Math.max(0, [...this.seen].filter(q => q === z).length - 2) : 0; // kolikrát se směr opakuje
    let p = a.block * s + (cover ? .22 : -.08) + this.press * .13 + know * .17 - (this.raging ? .25 : 0) - (NOW < this.fool ? .55 : 0) - (src.atk.rip ? .5 : 0) - (f.st < 20 ? .25 : 0); p = a.block ? Math.min(p, know ? .9 : .78) : 0; const r = Math.random(), k = Math.random(), m = a.master * (1 + know * 1.6); let kind = null;
    if (Math.random() < a.dodge * s) kind = 'dodge'; else if (r < p) kind = k < m * s ? 'master' : k < (m + a.perfect) * s ? 'perfect' : 'block'; if (kind) this.resp = { kind, src, atk: src.atk, at: NOW + rand(.1, .22) };
  }
  parried() { if (this.f.st > 26 && Math.random() < .3 + .3 * this.d.smart) { this.cd = Math.min(this.cd, rand(.02, .16)); this.quick = .8; } } // vykryl ránu a hned odpoví
  hurt() { if (this.f.state === 'wind' && this.f.raging) return; this.press += 1; this.resp = null; this.next = null; this.cd = Math.max(this.cd, .25); if (this.S.flinch) { this.backT = .7; this.cd = Math.max(this.cd, .8); } }
}
