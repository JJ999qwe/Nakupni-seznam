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
    // vítr v aréně
    const w = c.createBufferSource(), wf = c.createBiquadFilter(), wg = c.createGain(), lf = c.createOscillator(), lg = c.createGain(); w.buffer = b; w.loop = true; w.playbackRate.value = .6; wf.type = 'bandpass'; wf.frequency.value = 260; wf.Q.value = 1.4; wg.gain.value = .05; lf.frequency.value = .11; lg.gain.value = 110; lf.connect(lg); lg.connect(wf.frequency); w.connect(wf); wf.connect(wg); wg.connect(m); w.start(); lf.start();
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
  // úder kovu: ostrý náraz, zvonění ze sady nesouzvučných tónů, tupé tělo
  clang(p = 1, g = 1) {
    const b = rand(430, 620) * p, d = rand(.8, 1.15); this.nz(.018, 'highpass', 5200, 7800, .6, .5 * g); this.nz(.07, 'bandpass', 2600 * p, 1700, 1.2, .34 * g);
    [[1, .1, .5], [1.483, .055, .62], [2.09, .085, .42], [2.756, .07, .55], [3.61, .05, .34], [4.77, .045, .28], [5.404, .05, .36], [7.21, .03, .2], [8.93, .024, .15]].forEach(([m, a, t]) => { const f = b * m * rand(.985, 1.015); this.tone('sine', f, f * .997, t * d, a * g * .8); this.tone('sine', f * 1.006, f * 1.002, t * d * .8, a * g * .35); });
    this.tone('triangle', 165, 62, .11, .3 * g); if (g > .5) for (let k = 0; k < 3; k++) this.nz(.03, 'bandpass', rand(3200, 5600), 3000, 7, .07 * g, rand(.05, .22));
  },
  perfect() { this.clang(1.35, 1.15); this.nz(.3, 'bandpass', 5200, 2600, 5, .12, .03); this.tone('sine', 1870, 1862, 1.1, .035); },
  whoosh(h) { this.nz(h ? .34 : .22, 'bandpass', h ? 500 : 800, h ? 1700 : 2600, 1.4, h ? .3 : .2); },
  hit(armor, blunt) { // náraz + zbroj + tělo
    this.tone('sine', rand(120, 150), 38, .2, .7); this.nz(.1, 'lowpass', 1100, 160, .7, .6); this.nz(.05, 'bandpass', 480, 300, 1.5, .5, .012);
    if (armor === 2) { this.clang(.5, .6); this.rattle(6, .13); } else if (armor === 1) { this.nz(.14, 'bandpass', 5600, 3400, 1.6, .26); this.rattle(9, .11); } else this.nz(.13, 'bandpass', 900, 380, 1, .4);
    if (blunt) { this.tone('sine', 82, 30, .32, .75); this.nz(.09, 'lowpass', 420, 90, .8, .6); }
  },
  rattle(n, g) { for (let i = 0; i < n; i++) this.nz(rand(.012, .035), 'bandpass', rand(2600, 6400), rand(2400, 4200), rand(5, 11), g * rand(.4, 1), rand(0, .16)); }, // cinkání zbroje
  kick() { this.tone('sine', 115, 36, .22, .75); this.nz(.1, 'lowpass', 700, 150, .7, .45); this.rattle(4, .06); },
  step(g = .07, armor = 0) { this.tone('sine', rand(75, 95), 42, .08, g * 1.6); this.nz(.11, 'lowpass', 620, 130, .9, g * 1.5); this.nz(.09, 'bandpass', rand(900, 1500), 420, 3.5, g * .8, .035); if (armor) this.rattle(armor * 2 + 1, g * .28); },
  fall(armor) { this.tone('sine', 70, 26, .4, .8); this.nz(.22, 'lowpass', 520, 90, .7, .7); if (armor) { this.rattle(14, .15); this.clang(.42, .3); } },
  breath() { this.nz(.42, 'bandpass', 950, 620, 1.1, .055); this.nz(.36, 'bandpass', 560, 380, 1.2, .07, .5); },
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
