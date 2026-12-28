'use strict';
// Všechny zvuky se skládají za běhu, žádné soubory.
const Snd = {
  ctx: null, vol: .8,
  start() {
    if (this.ctx) { this.ctx.resume(); return; }
    const C = window.AudioContext || window.webkitAudioContext; if (!C) return;
    const c = this.ctx = new C(), m = this.out = c.createGain(), k = c.createDynamicsCompressor();
    m.gain.value = this.vol; m.connect(k); k.connect(c.destination);
    const b = this.noise = c.createBuffer(1, c.sampleRate * 2, c.sampleRate), d = b.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    // dozvuk arény
    const r = c.createBuffer(2, c.sampleRate * 1.3, c.sampleRate);
    for (let ch = 0; ch < 2; ch++) { const x = r.getChannelData(ch); for (let i = 0; i < x.length; i++) x[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / x.length, 3.2); }
    const v = this.rev = c.createConvolver(), vg = c.createGain(); v.buffer = r; vg.gain.value = .22; v.connect(vg); vg.connect(m);
    // šum davu
    const s = c.createBufferSource(), f = c.createBiquadFilter(), f2 = c.createBiquadFilter(), g = this.crowd = c.createGain();
    s.buffer = b; s.loop = true; f.type = 'bandpass'; f.frequency.value = 520; f.Q.value = .6; f2.type = 'lowpass'; f2.frequency.value = 1300;
    g.gain.value = .035; s.connect(f); f.connect(f2); f2.connect(g); g.connect(m); s.start();
  },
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
  clang(p = 1, g = 1) {
    const b = rand(560, 760) * p;
    [[1, .13, .55], [2.76, .1, .4], [5.4, .07, .24], [8.9, .045, .14], [1.51, .06, .5]].forEach(([m, a, d]) => this.tone('sine', b * m, b * m * .995, d, a * g));
    this.nz(.05, 'highpass', 3500, 6000, .5, .35 * g); this.tone('triangle', 180, 70, .1, .25 * g);
  },
  perfect() { this.clang(1.5, 1.1); this.tone('sine', 2100, 2090, .9, .06); },
  whoosh(h) { this.nz(h ? .34 : .22, 'bandpass', h ? 500 : 800, h ? 1700 : 2600, 1.4, h ? .3 : .2); },
  hit(armor, blunt) {
    this.tone('sine', 150, 45, .18, .6); this.nz(.12, 'lowpass', 1400, 200, .7, .5);
    if (armor === 2) this.clang(.62, .55); else if (armor === 1) this.nz(.16, 'bandpass', 5200, 3000, 2, .3);
    if (blunt) this.tone('sine', 90, 34, .28, .6);
  },
  kick() { this.tone('sine', 120, 40, .2, .7); this.nz(.1, 'lowpass', 700, 150, .7, .4); },
  step(g = .07) { this.nz(.09, 'lowpass', 700, 180, .8, g); this.nz(.05, 'bandpass', 4200, 3000, 3, g * .35, .02); },
  cheer(k = 1) {
    if (!this.ctx) return; const g = this.crowd.gain, t = this.ctx.currentTime;
    g.cancelScheduledValues(t); g.setValueAtTime(g.value, t); g.linearRampToValueAtTime(.035 + .15 * k, t + .18); g.exponentialRampToValueAtTime(.035, t + 1.2 + 2 * k);
    if (k > .7) for (let i = 0; i < 6; i++) { const f = rand(320, 620); this.tone('sawtooth', f, f * rand(1.05, 1.3), rand(.3, .7), .007, rand(0, .7), .1); }
  },
  horn(win) { (win ? [[294, 0, .3], [392, .3, .3], [440, .6, .3], [587, .9, 1.1]] : [[294, 0, .4], [440, .42, .9]]).forEach(([f, a, d]) => { this.tone('sawtooth', f, f, d, .055, a, .05); this.tone('sawtooth', f * 1.004, f * 1.002, d, .045, a, .06); this.tone('triangle', f / 2, f / 2, d, .1, a, .05); }); },
  drum(at = 0) { this.tone('sine', 110, 48, .35, .6, at); this.nz(.06, 'lowpass', 900, 200, .7, .25, at); },
  lose() { this.tone('sawtooth', 220, 110, 1.4, .08, 0, .1); this.tone('triangle', 110, 55, 1.8, .2, 0, .1); },
  click() { this.nz(.04, 'bandpass', 1800, 900, 2, .2); },
  coin() { this.tone('sine', 2400, 2380, .25, .08); this.tone('sine', 3200, 3180, .3, .07, .07); }
};
