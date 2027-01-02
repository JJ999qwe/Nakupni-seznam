'use strict';
// Zvuky z nahrávek (snd/zvuky.mp3, časy v js/zvuky.js). Dokud se nenačtou, zastoupí je jednoduché zvuky počítané za běhu.
const Snd = {
  ctx: null, vol: .8, buf: null, off: 0, last: {}, loops: {}, amb: { crowd: .1, wind: .05, rain: 0, fire: 0 }, stone: false,
  bytes: typeof fetch === 'function' && location.protocol !== 'file:' ? fetch('snd/zvuky.mp3').then(r => r.ok ? r.arrayBuffer() : null).catch(() => null) : null,
  start() {
    if (this.ctx) { this.ctx.resume(); return; }
    const C = window.AudioContext || window.webkitAudioContext; if (!C) return;
    const c = this.ctx = new C(), m = this.out = c.createGain(), k = c.createDynamicsCompressor();
    m.gain.value = this.vol; m.connect(k); k.connect(c.destination);
    const b = this.noise = c.createBuffer(1, c.sampleRate * 2, c.sampleRate), d = b.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    // dozvuk: louka skoro žádný, nádvoří dlouhý s ozvěnou od zdí
    this.ir = [[1.1, 4, 0], [2.3, 3, .5]].map(([len, pw, echo]) => { const r = c.createBuffer(2, c.sampleRate * len, c.sampleRate); for (let ch = 0; ch < 2; ch++) { const x = r.getChannelData(ch); let lp = 0; for (let i = 0; i < x.length; i++) { lp += ((Math.random() * 2 - 1) - lp) * (echo ? .45 : .7); x[i] = lp * Math.pow(1 - i / x.length, pw); } if (echo) for (const [t, g] of [[.043, .9], [.061, .7], [.089, .6], [.121, .4]]) for (let i = 0; i < 90; i++) x[(t + ch * .006) * c.sampleRate + i | 0] += (Math.random() * 2 - 1) * g * echo * 2; } return r; });
    this.rev = c.createConvolver(); const vg = this.revG = c.createGain(); this.rev.connect(vg); vg.connect(m); this.place(this.stone);
    // než dorazí nahrávky: šum davu a vítr
    const s = c.createBufferSource(), f = c.createBiquadFilter(), g = this.hum = c.createGain(); s.buffer = b; s.loop = true; f.type = 'bandpass'; f.frequency.value = 520; f.Q.value = .6; g.gain.value = .03; s.connect(f); f.connect(g); g.connect(m); s.start();
    this.bytes?.then(d => d && c.decodeAudioData(d)).then(d => { if (!d) return; const x = d.getChannelData(0), n = d.sampleRate * .6; let i = 0; while (i < n && Math.abs(x[i]) < .4) i++; this.off = i < n ? i / d.sampleRate - ZVUKY.znacka : 0; this.buf = d; g.gain.setTargetAtTime(0, c.currentTime, .4); this.ambient(); }).catch(() => { });
  },
  // přehraje náhodnou variantu zvuku. o: g hlasitost, rate výška, at zpoždění, skip přeskočit začátek, pan strana, lp/hp filtr, rev dozvuk
  play(k, o = {}) {
    const c = this.ctx, L = ZVUKY[k]; if (!c || !this.buf || !L) return false; let i = Math.random() * L.length | 0; if (L.length > 1 && i === this.last[k]) i = (i + 1) % L.length; this.last[k] = i;
    const t = c.currentTime + (o.at || 0), s = c.createBufferSource(), a = c.createGain(), sk = (o.skip?.[i] ?? o.skip) || 0; let n = s; s.buffer = this.buf; s.playbackRate.value = (o.rate || 1) * rand(.96, 1.04); const vol = (o.g ?? 1) * rand(.88, 1.06); a.gain.value = vol; if (sk) { a.gain.setValueAtTime(0, t); a.gain.linearRampToValueAtTime(vol, t + .02); }
    for (const [q, type] of [[o.lp, 'lowpass'], [o.hp, 'highpass']]) if (q) { const f = c.createBiquadFilter(); f.type = type; f.frequency.value = q; n.connect(f); n = f; }
    n.connect(a); n = a; if (o.pan && c.createStereoPanner) { const p = c.createStereoPanner(); p.pan.value = clamp(o.pan, -1, 1); a.connect(p); n = p; } n.connect(this.out); if (o.rev !== 0) { const w = c.createGain(); w.gain.value = o.rev ?? 1; n.connect(w); w.connect(this.rev); }
    s.start(t, L[i][0] + this.off + sk, L[i][1] - sk); return true;
  },
  // prostředí: dav, vítr, déšť, oheň
  ambient(o) {
    Object.assign(this.amb, o); const c = this.ctx; if (!c || !this.buf) return;
    for (const k in this.amb) { let l = this.loops[k]; if (!l) { if (!this.amb[k]) continue; const [a, d] = ZVUKY['l' + k][0], s = c.createBufferSource(), g = c.createGain(); s.buffer = this.buf; s.loop = true; s.loopStart = a + this.off + .1; s.loopEnd = a + this.off + d - .1; g.gain.value = 0; s.connect(g); g.connect(this.out); s.start(0, s.loopStart); l = this.loops[k] = g.gain; } l.cancelScheduledValues(c.currentTime); l.setTargetAtTime(this.amb[k], c.currentTime, .7); }
  },
  place(stone) { this.stone = stone; if (this.rev) { this.rev.buffer = this.ir[stone ? 1 : 0]; this.revG.gain.value = stone ? .34 : .16; } },
  setVol(v) { this.vol = v; if (this.out) this.out.gain.value = v; },
  nz(dur, type, f0, f1, q, g, at = 0) {
    const c = this.ctx; if (!c) return; const t = c.currentTime + at, s = c.createBufferSource(), f = c.createBiquadFilter(), a = c.createGain();
    s.buffer = this.noise; f.type = type; f.Q.value = q; f.frequency.setValueAtTime(f0, t); f.frequency.exponentialRampToValueAtTime(f1, t + dur);
    a.gain.setValueAtTime(.0001, t); a.gain.linearRampToValueAtTime(g, t + Math.min(.03, dur * .3)); a.gain.exponentialRampToValueAtTime(.0001, t + dur);
    s.connect(f); f.connect(a); a.connect(this.out); a.connect(this.rev); s.start(t, Math.random()); s.stop(t + dur + .05);
  },
  tone(type, f0, f1, dur, g, at = 0, atk = .002) {
    const c = this.ctx; if (!c) return; const t = c.currentTime + at, o = c.createOscillator(), a = c.createGain();
    o.type = type; o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(f1, t + dur);
    a.gain.setValueAtTime(.0001, t); a.gain.linearRampToValueAtTime(g, t + atk); a.gain.exponentialRampToValueAtTime(.0001, t + dur);
    o.connect(a); a.connect(this.out); a.connect(this.rev); o.start(t); o.stop(t + dur + .05);
  },
  // úder kovu: ostrý náraz, zvonění ze sady nesouzvučných tónů, tupé tělo
  clang(p = 1, g = 1, pan = 0) {
    if (this.play('clang', { g: .8 * g, rate: clamp(p, .7, 1.4), pan })) return;
    const b = rand(430, 620) * p, d = rand(.8, 1.15); this.nz(.018, 'highpass', 5200, 7800, .6, .5 * g); this.nz(.07, 'bandpass', 2600 * p, 1700, 1.2, .34 * g);
    [[1, .1, .5], [1.483, .055, .62], [2.09, .085, .42], [2.756, .07, .55], [3.61, .05, .34], [4.77, .045, .28], [5.404, .05, .36], [7.21, .03, .2], [8.93, .024, .15]].forEach(([m, a, t]) => { const f = b * m * rand(.985, 1.015); this.tone('sine', f, f * .997, t * d, a * g * .8); this.tone('sine', f * 1.006, f * 1.002, t * d * .8, a * g * .35); });
    this.tone('triangle', 165, 62, .11, .3 * g); if (g > .5) for (let k = 0; k < 3; k++) this.nz(.03, 'bandpass', rand(3200, 5600), 3000, 7, .07 * g, rand(.05, .22));
  },
  perfect() { if (this.play('perfect', { g: .95, rev: 1.5 })) return; this.clang(1.35, 1.15); this.nz(.3, 'bandpass', 5200, 2600, 5, .12, .03); this.tone('sine', 1870, 1862, 1.1, .035); },
  whoosh(h, w = 0, pan = 0) { if (this.play(h || w ? 'heavy' : 'whoosh', { g: h ? .75 : w ? .6 : .5, rate: h && w ? .85 : 1, skip: h || w ? [0, .22] : .06, pan, rev: .4 })) return; this.nz(h ? .34 : .22, 'bandpass', h ? 500 : 800, h ? 1700 : 2600, 1.4, h ? .3 : .2); },
  hit(armor, blunt, heavy) { // náraz + zbroj + tělo
    if (this.play(['cloth', 'mail', 'plate'][armor], { g: (heavy ? .85 : .72) * (armor === 2 ? .85 : 1), rate: heavy ? .92 : 1 })) { if (blunt || heavy) this.play('blunt', { g: .8 }); if (!blunt) this.play('flesh', { g: [.55, .4, .16][armor], at: .012 }); if (armor) this.play('jingle', { g: .3, at: .09 }); return; }
    this.tone('sine', rand(120, 150), 38, .2, .7); this.nz(.1, 'lowpass', 1100, 160, .7, .6); this.nz(.05, 'bandpass', 480, 300, 1.5, .5, .012);
    if (armor === 2) { this.clang(.5, .6); this.rattle(6, .13); } else if (armor === 1) { this.nz(.14, 'bandpass', 5600, 3400, 1.6, .26); this.rattle(9, .11); } else this.nz(.13, 'bandpass', 900, 380, 1, .4);
    if (blunt) { this.tone('sine', 82, 30, .32, .75); this.nz(.09, 'lowpass', 420, 90, .8, .6); }
  },
  rattle(n, g) { for (let i = 0; i < n; i++) this.nz(rand(.012, .035), 'bandpass', rand(2600, 6400), rand(2400, 4200), rand(5, 11), g * rand(.4, 1), rand(0, .16)); }, // cinkání zbroje
  wood(g = 1) { return this.play('wood', { g: .9 * g }); },
  ouch(p = 1, g = .5) { this.play('ouch', { g, rate: p, at: .06, rev: .5 }); },
  drop(n = 1) { if (!this.play('drop', { g: .55 / n, rate: rand(.9, 1.1) })) this.clang(rand(.7, .9), .34 / n); },
  thunder(d = 0) { this.play('thunder', { g: .9, at: d, rate: rand(.8, 1.05) }) || this.nz(2.2, 'lowpass', 220, 50, .7, .8, d); },
  crow() { this.play('crow', { g: rand(.05, .12), pan: rand(-.9, .9), rate: rand(.85, 1.1) }); },
  kick() { if (this.play('kick', { g: .95 })) return; this.tone('sine', 115, 36, .22, .75); this.nz(.1, 'lowpass', 700, 150, .7, .45); this.rattle(4, .06); },
  step(g = .07, armor = 0, on = 'mud', pan = 0) { if (this.play(on, { g: g * (on === 'puddle' ? 4 : 5), pan, rev: .5 })) { if (armor) this.play('jingle', { g: g * armor * 1.1, at: .03, pan, rate: armor === 1 ? 1.15 : .95 }); return; } this.tone('sine', rand(75, 95), 42, .08, g * 1.6); this.nz(.11, 'lowpass', 620, 130, .9, g * 1.5); this.nz(.09, 'bandpass', rand(900, 1500), 420, 3.5, g * .8, .035); if (armor) this.rattle(armor * 2 + 1, g * .28); },
  fall(armor) { if (this.play('fall', { g: 1, rate: armor === 2 ? .9 : 1.05, lp: armor ? 0 : 900 })) { if (armor) this.play('jingle', { g: .5, at: .12 }); return; } this.tone('sine', 70, 26, .4, .8); this.nz(.22, 'lowpass', 520, 90, .7, .7); if (armor) { this.rattle(14, .15); this.clang(.42, .3); } },
  breath() { if (this.play('breath', { g: .4, rev: 0 })) return; this.nz(.42, 'bandpass', 950, 620, 1.1, .055); this.nz(.36, 'bandpass', 560, 380, 1.2, .07, .5); },
  cheer(k = 1) {
    const c = this.ctx; if (!c) return; const t = c.currentTime, l = this.loops.crowd, b = this.amb.crowd;
    if (l) { l.cancelScheduledValues(t); l.setTargetAtTime(b * (1 + 2.6 * k), t, .12); l.setTargetAtTime(b, t + .5 + 1.4 * k, .9); if (k > .5 && t - (this.cheerT || -9) > 1.2) { this.cheerT = t; this.play('cheer', { g: b * 4.2 * k, rev: .3 }); } return; }
    if (this.buf) return; const g = this.hum.gain; g.cancelScheduledValues(t); g.setValueAtTime(g.value, t); g.linearRampToValueAtTime(.03 + .15 * k, t + .18); g.exponentialRampToValueAtTime(.03, t + 1.2 + 2 * k);
  },
  horn(win) { if (this.play(win ? 'fanfare' : 'horn', { g: .42, rev: 1.6 })) return; (win ? [[294, 0, .3], [392, .3, .3], [440, .6, .3], [587, .9, 1.1]] : [[294, 0, .4], [440, .42, .9]]).forEach(([f, a, d]) => { this.tone('sawtooth', f, f, d, .055, a, .05); this.tone('sawtooth', f * 1.004, f * 1.002, d, .045, a, .06); this.tone('triangle', f / 2, f / 2, d, .1, a, .05); }); },
  drum(at = 0) { if (this.play('drum', { g: .8, at })) return; this.tone('sine', 110, 48, .35, .6, at); this.nz(.06, 'lowpass', 900, 200, .7, .25, at); },
  lose() { if (this.play('horn', { g: .34, rate: .67, rev: 1.6, lp: 1400 })) { this.drum(.1); this.drum(1); return; } this.tone('sawtooth', 220, 110, 1.4, .08, 0, .1); this.tone('triangle', 110, 55, 1.8, .2, 0, .1); },
  click() { if (this.play('click', { g: .3, rev: 0 })) return; this.nz(.04, 'bandpass', 1800, 900, 2, .2); },
  coin() { if (this.play('coin', { g: .5, rev: 0 })) return; this.tone('sine', 2400, 2380, .25, .08); this.tone('sine', 3200, 3180, .3, .07, .07); }
};
