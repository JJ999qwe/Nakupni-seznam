'use strict';
// Plynulost: kvalita obrazu, rozlišení podle toho, co grafika zvládne, rovnoměrný čas a příprava shaderů před soubojem.
const Vykon = {
  Q: { // mp = nejvíc vykreslených bodů (miliony), sh = velikost mapy stínů, aa = vyhlazení hran
    vysoka: { name: 'Vysoká', mp: 4.2, sh: 4096, aa: 4 }, stredni: { name: 'Střední', mp: 2.1, sh: 3072, aa: 4 }, nizka: { name: 'Nízká', mp: 1.05, sh: 2048, aa: 2 }
  },
  L: [1, .9, .8, .7, .62, .54], // stupně rozlišení pro automatiku
  lv: 0, cap: 0, stuck: false, av: 0, pv: 0, l0: 0, low3: false, dl: [], iv: 1 / 60, er: 0, gpu: 0, calm: 0, bad: 0, good: 0, fN: 0, fT: 0, q: [], wait: false,

  init(G) {
    this.G = G; const r = G.r, gl = r.getContext(), d = gl.getExtension('WEBGL_debug_renderer_info'); this.card = (d && gl.getParameter(d.UNMASKED_RENDERER_WEBGL) || '') + ''; this.tq = G.low ? null : gl.getExtension('EXT_disjoint_timer_query_webgl2');
    if (!['auto', ...Object.keys(this.Q)].includes(save.q)) save.q = 'auto'; this.lv = save.q === 'auto' ? clamp(save.lv | 0, 0, this.L.length - 1) : 0; this.apply();
    if (G.low) { $('gfx').hidden = true; return; }
    const c = this.card, n = (/^ANGLE \(/.test(c) ? c.slice(7).split(', ')[1] || c : c).replace(/ANGLE Metal Renderer: |Vulkan [\d.]+ \(|OpenGL Engine| Direct3D.*| ?\(0x\w+\)?\)*|\/PCIe\/SSE2|\((TM|R)\)/g, '').replace(/\s+/g, ' ').trim(), slow = /swiftshader|basic render|llvmpipe|software/i.test(this.card), weak = /intel(?!.*\barc\b)|uhd|iris/i.test(this.card);
    $('gName').textContent = n ? 'Hru kreslí: ' + n : ''; $('gWarn').hidden = !(slow || weak); $('gWarn').textContent = slow ? 'Prohlížeč nepoužívá grafickou kartu. Zapněte v jeho nastavení hardwarovou akceleraci a restartujte ho.' : 'To je úsporná grafika v procesoru. Pokud má počítač i výkonnou kartu, nastavte ji pro prohlížeč: Windows, Nastavení, Systém, Obrazovka, Grafika.';
    const draw = () => { $('quals').innerHTML = [['auto', 'Automaticky'], ...Object.entries(this.Q).map(([k, q]) => [k, q.name])].map(([k, t]) => `<button data-q="${k}" aria-pressed="${save.q === k}">${t}</button>`).join(''); };
    draw(); $('quals').onclick = e => { const b = e.target.closest('[data-q]'); if (!b) return; save.q = b.dataset.q; save.lv = this.lv = 0; this.stuck = false; this.cap = this.gpu = this.pv = 0; persist(); draw(); $('quals').querySelector('[aria-pressed=true]').focus({ preventScroll: true }); this.apply(); this.G.resize(); };
    $('fps').checked = !!save.fps; $('fpsBox').hidden = !save.fps; $('fps').onchange = e => { save.fps = e.target.checked; $('fpsBox').hidden = !save.fps; persist(); };
  },
  cur() { return this.Q[save.q] || (this.low3 ? { ...this.Q.nizka, mp: 4.2 } : this.Q.vysoka); }, // automatika na slabé grafice ubere i stíny a vyhlazení
  // poměr bodů na velikost okna: nejvýš podle displeje, celkový počet bodů má strop
  ratio() { const w = innerWidth, h = innerHeight, q = this.cur(); return this.G.low ? Math.min(devicePixelRatio, 1.5) * this.L[this.lv] : Math.min(devicePixelRatio, 1.75, Math.sqrt(q.mp * 1e6 / (w * h))) * this.L[this.lv]; },
  apply() { // jen mimo boj, přestavba chvíli trvá
    const G = this.G; this.low3 = this.lv > 2; const q = this.cur(); if (G.low) return; const s = World.sun.shadow; if (s.mapSize.x !== q.sh) { s.mapSize.set(q.sh, q.sh); s.map?.dispose(); s.map = null; } if (Post.rt.samples !== q.aa) { Post.rt.samples = q.aa; Post.rt.dispose(); }
  },
  set(l) { l = clamp(l, 0, this.L.length - 1); if (l === this.lv) return; this.lv = l; if (save.q === 'auto') { save.lv = l; persist(); } this.bad = this.good = 0; this.calm = 0; this.gpu = 0; this.G.resize(); },

  // čas snímku: prohlížeč ho hlásí s drobným kolísáním, pohyb by se pak chvěl; zaokrouhlí se na celé obnovení displeje
  step(raw) {
    if (raw > .004 && raw < .05) { const D = this.dl; D.push(raw); if (D.length > 40) D.shift(); if (D.length > 15) { const s = [...D].sort((a, b) => a - b); const q = s.filter(x => x < s[s.length >> 2] * 1.3); this.iv = q[q.length >> 1]; } }
    const n = Math.round(raw / this.iv), near = n >= 1 && n <= 3 && Math.abs(raw - n * this.iv) < this.iv * .22; if (!near || raw > .05) { this.er = 0; return Math.min(.05, raw); }
    const dt = n * this.iv + clamp(this.er * .1, -.0005, .0005); this.er += raw - dt; if (Math.abs(this.er) > .02) this.er = 0; return dt;
  },
  // jednou za snímek: měří a po chvíli upraví rozlišení, nejraději když se zrovna nic neděje
  tick(raw) {
    if (raw > .25) return; this.fN++; this.fT += raw; if (raw > this.fM || !this.fM) this.fM = raw; if (this.fT > .5) { if (save.fps && !this.G.low) $('fpsBox').textContent = `${Math.round(this.fN / this.fT)} snímků/s · nejdelší ${Math.round(this.fM * 1000)} ms${this.gpu ? ` · grafika ${this.gpu.toFixed(1)} ms` : ''} · ${Math.round(innerWidth * this.G.pr)} × ${Math.round(innerHeight * this.G.pr)}`; this.fN = this.fT = this.fM = 0; }
    if (save.q !== 'auto' && !this.G.low) return; const me = this.G.me, fight = this.G.phase === 'fight'; this.calm = !fight || (me && me.state === 'idle' && !this.G.foes.some(f => f.atk)) ? this.calm + raw : 0;
    const want = clamp(this.iv, 1 / 100, 1 / 60), g = this.gpu / 1000, slow = g ? g > want * 1.05 || (g > want * .85 && raw > want * 1.2) : raw > Math.max(want * 1.2, 1 / 56); this.av += (raw - this.av) * .03;
    const up = this.lv && (this.L[this.lv - 1] / this.L[this.lv]) ** 2, fast = this.lv && (g ? g * up < want * .72 : raw < want * 1.15); if (this.stuck) return;
    this.bad = clamp(this.bad + (slow ? raw : -raw * .6), 0, 3); this.good = fast ? this.good + raw : Math.max(0, this.good - raw * 3);
    if (this.bad > 1.1 && (this.calm > .25 || this.bad > 2.4)) {
      if (this.lv > this.L.length - 2) { if (!g && this.pv && this.av > this.pv * .94) { this.stuck = true; this.set(this.l0); } this.bad = 0; return; } // ani nejmenší rozlišení nepomohlo, brzdí něco jiného
      if (!this.pv) { this.l0 = this.lv; this.pv = this.av; } if (!g) this.cap = this.lv + 1; /* bez měření grafiky se k pomalému rozlišení nevrací */ this.set(this.lv + (g > want * 1.6 || raw > .034 ? 2 : 1));
    } else if (this.good > (g ? 6 : 25) && this.calm > .6 && (g || this.lv > this.cap)) { this.pv = 0; this.set(this.lv - 1); }
  },
  // skutečná práce grafiky na jednom snímku, kde to prohlížeč umí změřit
  begin() { const t = this.tq; if (!t || this.on || this.q.length > 3) return; const gl = this.G.r.getContext(); this.on = gl.createQuery(); gl.beginQuery(t.TIME_ELAPSED_EXT, this.on); },
  end() {
    const t = this.tq; if (!t) return; const gl = this.G.r.getContext(); if (this.on) { gl.endQuery(t.TIME_ELAPSED_EXT); this.q.push(this.on); this.on = null; }
    while (this.q.length && gl.getQueryParameter(this.q[0], gl.QUERY_RESULT_AVAILABLE)) { const q = this.q.shift(), ms = gl.getQueryParameter(q, gl.QUERY_RESULT) / 1e6; gl.deleteQuery(q); if (!gl.getParameter(t.GPU_DISJOINT_EXT) && ms > .05 && ms < 400) this.gpu = this.gpu ? this.gpu + (ms - this.gpu) * .08 : ms; }
  },
  // stavba nového místa zdrží, proto se nejdřív zatáhne opona a pracuje se až za ní
  open(f) { if (this.wait) return; this.wait = true; $('veil').classList.add('on'); requestAnimationFrame(() => setTimeout(() => { this.wait = false; f(); if (!this.wait) $('veil').classList.remove('on'); }, 0)); },
  // shadery nového soupeře a místa se přeloží za zataženou oponou, ne při první ráně
  warm(then) {
    const G = this.G, r = G.r, S = World.scene; if ((this.lv > 2) !== this.low3) this.apply(); const was = r.getRenderTarget(); let done = false; const go = () => { if (done) return; done = true; World.warm(true); G.draw(); World.warm(false); this.wait = false; G.last = performance.now(); $('veil').classList.remove('on'); then(); if (document.hidden) G.pause(true); };
    this.wait = true; $('veil').classList.add('on'); if (!G.low) r.setRenderTarget(Post.rt); try { r.compileAsync(S, G.cam).then(go, go); } catch { go(); } r.setRenderTarget(was); setTimeout(go, 6000);
  }
};
