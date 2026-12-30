'use strict';
// Ovladač Xbox (a každý se stejným rozložením): souboj, nabídky a vibrace. Čte se jednou za snímek z Game.loop.
const Pad = {
  on: false, // naposledy se hrálo na ovladači, ne na klávesnici, myši nebo dotykem
  blocked: false, // prohlížeč ovladače na téhle stránce zakázal
  gp: null, id: -1, was: [], last: 0, mx: 0, my: 0, run: false, stick: '', guard: false, cur: null, scr: null, t0: 0, dir: '', rep: 0, goal: null,

  // čísla tlačítek ve standardním rozložení
  A: 0, B: 1, X: 2, Y: 3, LB: 4, RB: 5, LT: 6, RT: 7, VIEW: 8, MENU: 9, L3: 10, R3: 11, UP: 12, DOWN: 13, LEFT: 14, RIGHT: 15,

  init() {
    addEventListener('gamepaddisconnected', e => { if (e.gamepad.index === this.id) this.lost(); });
    const other = () => { this.set(false); if (Snd.ctx?.state === 'suspended') Snd.ctx.resume(); }; addEventListener('keydown', e => e.isTrusted && other(), true); addEventListener('pointerdown', e => e.isTrusted && other(), true);
    addEventListener('mousemove', e => { if (this.on && Math.hypot(e.movementX, e.movementY) > 5 && performance.now() - this.last > 600) other(); }, true);
    const s = (k, t) => `<kbd class="gb ${k}">${t || k}</kbd>`;
    const row = (L, c = '') => L.map(([a, b]) => `<div class="${c}"><dt>${a}</dt><dd>${b}</dd></div>`).join('');
    $('padMap').innerHTML = this.map(); // na úzké obrazovce schéma nahradí seznam
    $('keysPad').innerHTML = row([['Pohyb', `${s('st', 'L')} levá páčka`], ['Běh', `${s('st', 'L')} stisknout`], ['Směr útoku', `${s('st', 'R')} pravá páčka`], ['Navázat soupeře', `${s('st', 'R')} stisknout`], ['Útok', s('RT')], ['Kryt', s('LT')], ['Odpoutat se', s('RB')], ['Úskok', s('B')], ['Kop', s('X')], ['Pauza', 'tlačítko Menu ☰']], 'low') + row([['Silný útok', `${s('RT')} podržet`], ['Bod', `${s('st', 'R')} dolů a ${s('RT')}`], ['Klam', `${s('LT')} během nápřahu`], ['Úskok do strany', `${s('st', 'L')} a ${s('B')}`], ['Další soupeř', `${s('st', 'R')} stisknout znovu`], ['Volný pohled', `${s('RB')}, pak pravá páčka`]]);
    $('padbar').innerHTML = `<span>${s('A')} Vybrat</span><span class="b">${s('B')} Zpět</span><em>Zvuk zapnete kliknutím myši nebo klávesou</em>`;
    for (const [id, k, d] of [['look', 'look', .5], ['dzL', 'dzL', .2], ['dzR', 'dzR', .2]]) { const e = $(id), t = $(id + 'V'), f = () => { t.textContent = e.value + ' %'; }; save[k] ??= d; e.value = Math.round(save[k] * 100); f(); e.oninput = () => { save[k] = e.value / 100; f(); persist(); }; }
    $('inv').checked = !!save.inv; $('inv').onchange = e => { save.inv = e.target.checked; persist(); };
    $('vib').checked = save.vib !== false; $('vib').onchange = e => { save.vib = e.target.checked; persist(); this.rumble(.6, .6, 180); };
    this.state();
  },
  map() { // schéma ovladače s popisky, rozložení jako v Kingdom Come: Deliverance II
    const b = (x, y, t, c = '', w = 26) => `<g class="b ${c}"><rect x="${x - w / 2}" y="${y - 13}" width="${w}" height="26" rx="${w > 26 ? 5 : 13}"/><text x="${x}" y="${y + 5}" text-anchor="middle">${t}</text></g>`, l = d => `<path class="l" d="${d}"/>`, t = (x, y, s, a = 'start', c = '') => `<text class="${c}" x="${x}" y="${y}" text-anchor="${a}">${s}</text>`, o = (x, y, r, c = '') => `<circle class="${c}" cx="${x}" cy="${y}" r="${r}"/>`;
    const press = (x, y, s) => b(x, y, s, 'st') + `<path class="p" d="M${x} ${y - 25}v7m-3.5-3.5 3.5 3.5 3.5-3.5"/>`; // šipka dolů = stisk páčky
    return `<svg viewBox="0 0 548 372" role="img" aria-label="Schéma ovladače: LT kryt, RT útok, RB odpoutat se, B úskok, X kop, levá páčka pohyb a stiskem běh, pravá páčka směr útoku a stiskem navázat soupeře, Menu pauza">
      ${l('M134 42 196 88')}${l('M414 42 352 88')}${l('M414 92 370 104')}${l('M296 44V146')}${l('M112 160H172')}${l('M112 212 180 172')}${l('M414 160H377')}${l('M414 212 340 166')}${l('M313 224 330 300')}${l('M313 224 226 300')}
      <path class="k" d="M186 100q2-22 22-20l12 8M362 100q-2-22-22-20l-12 8"/><path class="k" d="M178 108q16-14 46-13h100q30-1 46 13 14 10 24 62 12 62-6 84-18 12-36-14l-16-20H212l-16 20q-18 26-36 14-18-22-6-84 10-52 24-62Z"/>
      ${o(200, 150, 24)}${o(200, 150, 15)}${o(313, 200, 24)}${o(313, 200, 15)}<path class="d" d="M230 182h12v12h12v12h-12v12h-12v-12h-12v-12h12Z"/>${o(253, 146, 6, 'd')}${o(296, 146, 7)}<path class="p" d="M293 143.500h6m-6 2.500h6m-6 2.500h6"/>
      <g class="f">${o(350, 128, 10, 'd')}${o(330, 148, 10, 'X')}${o(370, 148, 10, 'B')}${o(350, 168, 10, 'd')}<text class="n" x="330" y="152.500">X</text><text class="n" x="370" y="152.500">B</text><text class="m" x="350" y="132.500">Y</text><text class="m" x="350" y="172.500">A</text></g>
      ${b(117, 34, 'LT', '', 34)}${t(92, 39, 'Kryt', 'end')}${b(431, 34, 'RT', '', 34)}${t(456, 39, 'Útok')}${b(431, 88, 'RB', '', 34)}${t(456, 93, 'Odpoutat se')}${t(296, 32, 'Pauza', 'middle')}
      ${b(99, 160, 'L', 'st')}${t(78, 165, 'Pohyb', 'end')}${press(99, 214, 'L')}${t(78, 219, 'Běh', 'end')}${b(427, 160, 'B', 'B')}${t(448, 165, 'Úskok')}${b(427, 212, 'X', 'X')}${t(448, 217, 'Kop')}
      ${press(222, 320, 'R')}${t(204, 317, 'Navázat', 'end')}${t(204, 336, 'soupeře', 'end')}${b(334, 314, 'R', 'st')}${t(355, 312, 'Směr útoku')}${t(355, 331, 'nebo pohled', 'start', 's')}</svg>`;
  },
  state() { const e = $('padState'); if (!e) return; const t = this.blocked ? 'Tahle stránka ovladače nepovoluje. Zkuste hru otevřít v Chromu nebo Edgi.' : this.gp ? 'Ovladač je připojený.' : 'Připojte ovladač k počítači, klikněte jednou do hry a stiskněte na ovladači A.'; if (e.textContent !== t) e.textContent = t; },

  set(v) { // přepnutí nápovědy a zvýraznění podle toho, na čem se právě hraje
    if (v === this.on) return; this.on = v; document.body.classList.toggle('xbox', v); this.mx = this.my = 0; this.run = false;
    if (v) this.scr = null; else { Game.setLoose(false); this.mark(null); if (this.guard) { this.guard = false; Game.act.block(false); } }
    if (Game.mode === 'cvik' && Game.me && STEPS[Game.step]) UI.tipText(STEPS[Game.step], Game.step, Math.max(0, Game.stepN));
  },
  lost() {
    const w = this.on; this.gp = null; this.id = -1; this.was = []; this.set(false); this.state();
    if (w && (Game.phase === 'fight' || Game.phase === 'intro')) { Game.pause(true); $('pNote').hidden = false; }
  },

  pick() { // ovladač, na kterém se naposledy něco stisklo
    let L; try { L = navigator.getGamepads ? navigator.getGamepads() : []; } catch { if (!this.blocked) { this.blocked = true; this.state(); } return null; }
    let g = null; for (const p of L) { if (!p || !p.connected || p.buttons.length < 10 || p.axes.length < 4) continue; if (p.index === this.id) g ||= p; else if (this.active(p)) g = p; }
    return g;
  },
  active(p) { return p.buttons.some(b => b.pressed || b.value > .5) || p.axes.slice(0, 4).some(a => Math.abs(a) > .6); },
  axis(i) { const x = this.gp.axes[i], y = this.gp.axes[i + 1], l = Math.hypot(x, y), d = clamp((i ? save.dzR : save.dzL) ?? .2, .05, .6); if (l < d) return [0, 0, 0]; const k = Math.min(1, (l - d) / (.95 - d)); return [x / l * k, y / l * k, k]; },

  poll(dt) {
    const g = this.pick(); if (!g) { if (this.gp) this.lost(); return; } const fresh = this.gp === null; this.gp = g; if (g.index !== this.id) { this.id = g.index; this.was = []; } if (fresh) this.state();
    const was = this.was, now = this.was = g.buttons.map((b, i) => i === this.LT || i === this.RT ? b.value > (was[i] ? .2 : .4) || (b.pressed && !b.value) : b.pressed), down = i => now[i] && !was[i], up = i => !now[i] && was[i];
    let woke = false; if (this.active(g)) { this.last = performance.now(); if (!this.on) { this.set(true); woke = true; } } if (!this.on) return;
    const G = Game; document.body.classList.toggle('mute', !!Snd.ctx && Snd.ctx.state === 'suspended');
    if (!$('hud').hidden && G.phase !== 'menu' && G.phase !== 'pause') { this.scr = null; this.fight(dt, now, down, up); }
    else this.menu(dt, now, woke ? () => false : down);
  },

  // ---- souboj ----
  fight(dt, now, down, up) {
    const G = Game, a = G.act; if (Final.on) { if (G.phase !== 'over' && [this.A, this.B, this.X, this.VIEW, this.MENU].some(down)) Final.skip(); this.guard = false; return; }
    if (down(this.MENU)) { G.pause(true); return; } if (G.phase !== 'fight') { this.guard = false; this.mx = this.my = 0; return; }
    const [x, y, l] = this.axis(0); this.mx = x; this.my = y; if (down(this.L3)) this.run = !this.run; if (l < .3) this.run = false;
    const [rx, ry, r] = this.axis(2); if (down(this.RB) && !G.loose) G.setLoose(true); if (down(this.R3)) G.loose ? G.setLoose(false) : G.foes.length > 1 && G.swap();
    if (G.loose) { this.stick = ''; const k = lerp(1.2, 5.2, save.look ?? .5) * dt; G.me.yaw -= rx * r * k; G.camPitch = clamp(G.camPitch - ry * r * k * .6 * (save.inv ? -1 : 1), -.75, .6); }
    else if (r > .42) { const s = this.stick, h = 'LR'.includes(s) && s ? 1.3 : 1, v = 'UD'.includes(s) && s ? 1.3 : 1, z = Math.abs(rx) * h > Math.abs(ry) * v ? rx > 0 ? 'R' : 'L' : ry > 0 ? 'D' : 'U'; if (z !== s) { this.stick = z; a.zone(z); } } else if (r < .25) this.stick = '';
    if (!G.loose) G.lookX = clamp(G.lookX - rx * dt * .25, -.14, .14), G.lookY = clamp(G.lookY - ry * dt * .18, -.1, .1);
    const b = now[this.LT]; if (b !== this.guard) { this.guard = b; a.block(b); }
    if (down(this.RT)) a.atk(G.zone); if (up(this.RT)) a.rel();
    if (down(this.B)) { G.readMove(); a.dodge(); } if (down(this.X)) a.kick();
  },

  // ---- nabídky ----
  items() { return [...this.scr.querySelectorAll('button:not(:disabled),input')].filter(e => e.offsetParent); },
  mark(e) { this.goal = null; this.cur?.classList.remove('pf'); this.cur = e; if (e) { e.classList.add('pf'); e.focus({ preventScroll: true }); e.scrollIntoView({ block: 'nearest', behavior: REDUCED ? 'auto' : 'smooth' }); this.box = this.mid(e); this.go = e.dataset.go; } },
  mid(e) { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2 + this.scr.scrollTop]; },
  first() { const s = this.scr; return s.id === 'help' || s.id === 'armory' ? s.querySelector('header button') : s.querySelector('button.main,#foelist .cur:not(:disabled)') || this.items().find(e => !e.closest('header')) || this.items()[0]; },
  again() { // po koupi nebo změně se seznam překreslí: najde stejné tlačítko, jinak nejbližší
    if (this.cur?.isConnected && !this.cur.disabled && this.scr.contains(this.cur)) return; const L = this.items(), c = this.box, d = e => { const m = this.mid(e); return Math.hypot(m[0] - c[0], m[1] - c[1]); };
    this.mark(this.go && L.find(e => e.dataset.go === this.go) || (c && L.sort((a, b) => d(a) - d(b))[0]) || this.first());
  },
  move(d) {
    const c = this.cur, r = c.getBoundingClientRect(), h = d === 'L' || d === 'R', s = d === 'R' || d === 'D' ? 1 : -1; if (h && c.type === 'range') { c.value = +c.value + s * 5; c.dispatchEvent(new Event('input')); return; }
    let best = null, bd = 1e9; for (const e of this.items()) { if (e === c) continue; const q = e.getBoundingClientRect(), a = h ? s > 0 ? q.left - r.right : r.left - q.right : s > 0 ? q.top - r.bottom : r.top - q.bottom; if (a < -6) continue;
      const o = h ? Math.max(0, q.top - r.bottom, r.top - q.bottom) : Math.max(0, q.left - r.right, r.left - q.right), m = h ? Math.abs(q.top - r.top) : Math.abs(q.left - r.left); if (h && o > 0) continue; const k = a + o * 2.5 + m * .05; if (k < bd) { bd = k; best = e; } }
    const q = best?.getBoundingClientRect(), far = q && !h && bd > 260 && (s > 0 ? q.top > innerHeight - 30 : q.bottom < 30); // mezi tlačítky je dlouhý text: nejdřív se posouvá, až pak skočí dál
    if (best && !far) this.mark(best); else if (!h) this.goal = clamp((this.goal ?? this.scr.scrollTop) + s * 200, 0, this.scr.scrollHeight - this.scr.clientHeight);
  },
  menu(dt, now, down) {
    const s = document.querySelector('.screen:not([hidden])'), T = performance.now(); if (!s) return;
    if (s !== this.scr) { this.scr = s; this.goal = null; this.t0 = T; this.go = null; this.box = null; this.dir = '?'; this.mark(s.id === 'menu' && this.items().find(e => e.dataset.go === this.home) || this.first()); $('padbar').querySelector('.b').hidden = s.id === 'menu' || s.id === 'result'; } this.again(); if (!this.cur) return;
    const [x, y, l] = this.axis(0), v = l > .5 ? Math.abs(x) > Math.abs(y) ? x > 0 ? 'R' : 'L' : y > 0 ? 'D' : 'U' : '', d = now[this.UP] ? 'U' : now[this.DOWN] ? 'D' : now[this.LEFT] ? 'L' : now[this.RIGHT] ? 'R' : v;
    if (this.dir === '?') { if (!d) this.dir = ''; } else if (d !== this.dir) { this.dir = d; if (d) { this.move(d); this.rep = T + 380; } } else if (d && T > this.rep) { this.move(d); this.rep = T + 120; }
    const ry = this.axis(2)[1]; if (Math.abs(ry) > .15) { this.goal = null; s.scrollTop += ry * dt * 1300; } else if (this.goal !== null) { const g = this.goal - s.scrollTop; if (Math.abs(g) < 2 || REDUCED) { s.scrollTop = this.goal; this.goal = null; } else s.scrollTop += Math.sign(g) * Math.max(1, Math.abs(g) * (1 - Math.exp(-dt * 14))); }
    if (T - this.t0 < 350) return; // aby stisk z konce souboje hned nepotvrdil tlačítko
    if (down(this.A)) { if (s.id === 'menu') this.home = this.go; this.cur.click(); if (!s.hidden) this.again(); return; }
    if (Game.phase === 'pause' ? down(this.B) || down(this.MENU) : down(this.B)) { if (Game.phase === 'pause') Game.pause(false); else s.querySelector('header [data-go]')?.click(); }
  },

  // ---- vibrace ----
  rumble(strong, weak, ms) { if (save.vib === false) return; try { this.gp?.vibrationActuator?.playEffect?.('dual-rumble', { startDelay: 0, duration: ms, strongMagnitude: strong, weakMagnitude: weak })?.catch?.(() => { }); } catch { } },
  final(...q) { if (this.on) this.rumble(...q); },
  feel(e, a, b, x) { // stejné události, ze kterých hra dělá zvuky a jiskry
    if (!this.on) return; const me = a.isPlayer, r = (...q) => this.rumble(...q);
    if (e === 'hit') b.isPlayer ? r(1, .6, 130 + Math.min(170, x.dmg * 7)) : x.heavy || x.master ? r(.7, .6, 150) : r(.3, .5, 90);
    else if (e === 'blocked') me ? r(.5, .7, 110) : r(.2, .45, 80); else if (e === 'perfect') me ? r(.15, 1, 130) : r(.4, .7, 120); else if (e === 'break') r(me ? 1 : .5, .9, me ? 280 : 150);
    else if (e === 'master') r(.8, 1, 220); else if (e === 'kick') b.isPlayer ? r(.9, .3, 170) : r(.4, .2, 90); else if (e === 'tired') me && r(0, .3, 220); else if (e === 'death') r(1, .8, me ? 600 : 350);
  }
};
