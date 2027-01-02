'use strict';
// Hra: vstupy, kamera, režimy, rozhraní.
const $ = id => document.getElementById(id);
const TOUCH = matchMedia('(pointer: coarse)').matches;
const KEY = 'klani-v1';
const save = Object.assign({ gros: 0, wins: 0, weapons: ['dlouhy'], armors: [0], weapon: 'dlouhy', armor: 0, sharp: {}, diff: 'rytirska', vol: .8, best: 0, trained: false }, (() => { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch { return {}; } })());
if (!save.v) { save.wins += (save.wins > 3) + (save.wins > 6); save.v = 2; } // do turnaje přibyli Matouš a Jošt, postup zůstává
const persist = () => { try { localStorage.setItem(KEY, JSON.stringify(save)); } catch { } };

const STEPS = [
  { t: 'Sek a bod', d: TOUCH ? 'Přejeďte prstem po pravé půlce obrazovky. Směr tahu je směr útoku. Zasáhněte mistra ze tří různých stran.' : 'Pohybem myši zvolte směr a klikněte levým tlačítkem (nebo stiskněte šipku). Zasáhněte mistra ze tří různých stran.', p: 'Pravou páčkou zvolte směr a stiskněte RT. Dolů je bod. Zasáhněte mistra ze tří různých stran.', n: 3, on: (e, me, o, x, s) => e === 'hit' && me.isPlayer && !s.has(x.z) && s.add(x.z) },
  { t: 'Kryt', d: (TOUCH ? 'Držte tlačítko Kryt.' : 'Držte pravé tlačítko myši (nebo Q).') + ' Kryt ránu zastaví, ale stojí výdrž. Zadržte dva útoky.', p: 'Držte LT. Kryt ránu zastaví, ale stojí výdrž. Zadržte dva útoky.', n: 2, atk: 1, on: (e, me) => (e === 'blocked' || e === 'perfect') && me.isPlayer },
  { t: 'Dokonalý kryt', d: 'Nedržte kryt pořád. Stiskněte ho až ve chvíli, kdy se uprostřed rozsvítí zelený štít. Povede se to dvakrát?', p: 'Nedržte kryt pořád. Stiskněte LT až ve chvíli, kdy se uprostřed rozsvítí zelený štít. Povede se to dvakrát?', n: 2, atk: 1, on: (e, me) => e === 'perfect' && me.isPlayer },
  { t: 'Mistrovský úder', d: 'Červený směr ukazuje, odkud rána jde. Když svítí zelený štít, zaútočte z opačné strany: zleva proti pravé, bodem proti ráně shora.', p: 'Červený směr ukazuje, odkud rána jde. Pravou páčkou zvolte opačnou stranu (dole proti ráně shora) a s RT počkejte na zelený štít.', n: 2, atk: 1, on: (e, me) => e === 'master' && me.isPlayer },
  { t: 'Kombo', d: 'Každá zbraň má dvě komba. Vaše vidíte na kraji obrazovky. Zasáhněte všemi třemi směry rychle po sobě.', n: 1, on: (e, me) => e === 'combo' && me.isPlayer },
  { t: 'Klam', d: (TOUCH ? 'Zahajte útok a hned klepněte na Kryt.' : 'Zahajte útok a během nápřahu stiskněte kryt.') + ' Útok se zruší a soupeř se kryje proti ničemu.', p: 'Zahajte útok a během nápřahu stiskněte LT. Útok se zruší a soupeř se kryje proti ničemu.', n: 1, on: (e, me) => e === 'feint' && me.isPlayer },
  { t: 'Kop', d: 'Mistr se teď pořád kryje. Přistupte blízko a ' + (TOUCH ? 'klepněte na Kop.' : 'stiskněte E.') + ' Kop kryt prolomí.', p: 'Mistr se teď pořád kryje. Přistupte blízko a stiskněte X. Kop kryt prolomí.', n: 1, guard: 1, on: (e, me, o, x) => e === 'kick' && me.isPlayer && x }
];

const SCENES = [['louka', 'day'], ['hrad', 'grey'], ['louka', 'rain'], ['hrad', 'dusk'], ['louka', 'dusk'], ['hrad', 'night']]; // přežití střídá místa po dvou vlnách
const free = o => o.traverse(m => { const g = m.geometry; if (!g) return; if (m.isSkinnedMesh) m.skeleton.dispose(); if (g.userData.shared) { if (!g.userData.own) return; for (const k in g.attributes) if (k !== 'dmg') g.deleteAttribute(k); g.index = null; } g.dispose(); }); // uvolní geometrii z grafické paměti; společná síť zbroje zůstává
const Game = {
  phase: 'menu', diff: DIFFS.rytirska, foes: [], ais: [], me: null, zone: 'R', keys: {}, joy: null, ax: 0, ay: 0, trauma: 0, slowK: 1, slowT: 0, stop: 0, camYaw: 0, camPitch: 0, roll: 0, cv: [0, 0], ck: [0, 0], lag: [0, 0, 0], lookX: 0, lookY: 0, holding: false, sprint: false,

  init() {
    try { this.r = new T3.WebGLRenderer({ canvas: $('c'), antialias: innerWidth < 700 || TOUCH, powerPreference: 'high-performance' }); } catch { $('load').textContent = 'Hra potřebuje WebGL, a to tento prohlížeč nemá zapnuté.'; return; }
    const r = this.r; this.low = TOUCH || innerWidth < 700; r.shadowMap.enabled = true; r.shadowMap.type = T3.PCFSoftShadowMap; r.toneMapping = T3.ACESFilmicToneMapping; r.toneMappingExposure = this.low ? 1.5 : 1.05;
    if (!this.low) Post.init(r); World.init(this.low); this.cam = new T3.PerspectiveCamera(68, 1, .03, 700); this.cam.rotation.order = 'YXZ'; World.scene.add(this.cam); World.set('louka', 'dusk', r);
    const caster = this.caster = new T3.Mesh(new T3.CapsuleGeometry(.24, 1.2, 4, 10), new T3.MeshBasicMaterial({ colorWrite: false, depthWrite: false })); caster.castShadow = true; caster.visible = false; World.scene.add(caster);
    Vykon.init(this); this.resize(); addEventListener('resize', () => this.resize()); this.input(); UI.init(); Pad.init(); this.toMenu(); $('load').remove(); this.last = performance.now(); requestAnimationFrame(t => this.loop(t));
  },
  resize() { const w = innerWidth, h = innerHeight, a = w / h, pr = Vykon.ratio(); if (pr !== this.pr) this.r.setPixelRatio(this.pr = pr); this.r.setSize(w, h, false); this.cam.aspect = a; this.portrait = a < .8; this.fov = a > 1.2 ? 64 : lerp(82, 66, clamp((a - .45) / .75, 0, 1)); this.cam.fov = this.fov; this.cam.updateProjectionMatrix(); if (!this.low) Post.size(w, h, this.pr); },
  draw() { let x = 0, z = 0, n = 0; for (const f of [this.me, ...(this.foes || [])]) if (f && !f.dead) { x += f.pos.x; z += f.pos.z; n++; } Crowd.tick(this.cam, x / (n || 1), z / (n || 1)); this.low ? this.r.render(World.scene, this.cam) : Post.render(World.scene, this.cam); },

  // ---- režimy ----
  spec() { return { hp: 100, weapon: save.weapon, armor: save.armor, sharp: save.sharp[save.weapon] || 0, arms: HERO_ARMS, helm: ['kettle', 'bascinet', 'great'][save.armor] }; },
  clear() {
    Final.clear(this);
    const kill = f => { World.scene.remove(f.view.root); f.trail && World.scene.remove(f.trail.m); free(f.view.root); f.trail && f.trail.m.geometry.dispose(); };
    this.foes.forEach(kill); this.foes = []; this.ais = []; if (this.me) { kill(this.me); this.cam.remove(this.me.view.root); this.me = null; } if (this.hero) { World.scene.remove(this.hero.root); free(this.hero.root); this.hero = null; } this.caster.visible = false;
  },
  toMenu() { this.clear(); this.phase = 'menu'; World.set('louka', 'dusk', this.r); this.showHero(); document.exitPointerLock?.(); UI.show('menu'); },
  showHero(w, a) { // náhled vlastního rytíře v menu a zbrojnici
    if (this.hero) { World.scene.remove(this.hero.root); free(this.hero.root); } const s = this.spec(); if (w) s.weapon = w; if (a !== undefined) { s.armor = a; s.helm = ['kettle', 'bascinet', 'great'][a]; }
    const h = this.hero = new Knight(s); h.P = POSES[WEAPONS[s.weapon].type]; h.cur = { p: h.P.guard.U.p.clone(), q: h.P.guard.U.q.clone() }; h.s = { p: SH.idle.p.clone(), q: SH.idle.q.clone() }; h.z = 'R'; h.zt = 3; World.scene.add(h.root);
  },
  start(mode, i = 0) {
    this.clear(); this.mode = mode; this.level = i; this.diff = mode === 'cvik' ? { pw: .5, dmg: .3, wind: 1.1, smart: 1 } : DIFFS[save.diff]; this.stats = { perfect: 0, master: 0, hits: 0, t: 0 }; this.wave = 0; this.kills = 0;
    const s = this.spec(); if (mode === 'cvik') s.inf = true; const me = this.me = new Fighter(s, this, true); me.pos.set(0, 0, 3.4); me.trail = new Trail(World.scene); this.cam.add(me.view.root); this.caster.visible = true; this.camYaw = 0; this.camPitch = 0; this.zone = 'R'; if (mode !== 'cvik') Final.prepare(this);
    this.step = 0; this.stepN = 0; this.stepSet = new Set(); this.holding = false;
    if (mode === 'turnaj') { World.set(FOES[i].place, FOES[i].sky, this.r); this.spawn([FOES[i]]); } else if (mode === 'cvik') { World.set('louka', 'day', this.r); this.spawn([DUMMY]); this.setStep(0); } else this.nextWave();
    UI.show('hud'); UI.combos(); UI.tip(mode === 'cvik'); this.lock(); Snd.start(); this.intro();
  },
  nextWave() { Final.stop(this); const w = ++this.wave, m = Math.min(FOES.length, 1 + w), n = w >= 3 && w % 2 ? 2 : 1, L = []; for (let k = 0; k < n; k++) { let i = clamp(m - 1 - (Math.random() * 3 | 0) - (n > 1 ? 1 : 0), 0, FOES.length - 1); if (L.some(x => x.name === FOES[i].name)) i = (i + 1) % FOES.length; const F = FOES[i]; L.push({ ...F, hp: Math.round(F.hp * (n > 1 ? .6 : .85) * (1 + Math.max(0, w - 8) * .06)) }); } World.set(...SCENES[(w - 1) / 2 % SCENES.length | 0], this.r); this.spawn(L); },
  spawn(L) {
    this.foes.forEach(f => { World.scene.remove(f.view.root); World.scene.remove(f.trail.m); free(f.view.root); f.trail.m.geometry.dispose(); }); const me = this.me; const base = me.pos.length() < .5 ? 0 : Math.atan2(-me.pos.x, -me.pos.z);
    this.foes = L.map((s, i) => { const f = new Fighter(s, this, false), a = base + (L.length > 1 ? (i - .5) * .8 : 0); f.pos.set(Math.sin(a) * 3.4, 0, Math.cos(a) * 3.4); f.yaw = f.angTo(me); f.dmgK = this.diff.dmg * (1 + .047 * Math.max(0, FOES.findIndex(x => x.name === s.name))); f.trail = new Trail(World.scene, '#ffe9d8'); World.scene.add(f.view.root); return f; });
    this.ais = this.foes.map(f => new AI(f, this.diff)); this.lockOn = this.foes[0]; this.setLoose(false); this.tokI = 0; this.tokT = 3; UI.foes();
  },
  intro() { this.phase = 'intro'; this.introT = 1.9; const L = this.foes; UI.big(this.mode === 'preziti' ? `${this.wave}. vlna` : L[0].spec.name, this.mode === 'preziti' ? L.map(f => f.spec.name).join(' a ') : L[0].spec.title); Vykon.warm(() => { if (this.phase !== 'intro') return; Snd.horn(true); Snd.drum(.2); Snd.drum(1); Snd.drum(1.3); }); },
  setStep(i) { this.step = i; this.stepN = 0; this.stepSet.clear(); const s = STEPS[i], ai = this.ais[0]; if (!s) { UI.tip(false); this.finish(true); return; } ai.a = { ...DUMMY.ai, block: s.guard ? 1 : 0 }; ai.passive = !s.atk; UI.tipText(s, i, 0); },
  finish(win, wait) {
    if (this.phase === 'over') return; this.phase = 'over'; this.overWin = win; this.holding = false; let g = 0, first = false;
    if (this.mode === 'turnaj' && win) { first = this.level >= save.wins; g = Math.round(FOES[this.level].reward * (first ? 1 : .4)); if (first) save.wins = this.level + 1; }
    if (this.mode === 'preziti') { g = this.kills * 22; this.rec = this.wave - 1 > save.best; save.best = Math.max(save.best, this.wave - 1); }
    if (this.mode === 'cvik') { first = !save.trained; g = first ? 60 : 0; save.trained = true; }
    save.gros += g; persist(); if (win) { Snd.horn(true); Snd.cheer(1); uCheer.value = 1; } else Snd.lose(); const m = this.mode, run = this.me; setTimeout(() => { if (this.me !== run) return; document.exitPointerLock?.(); UI.result(m, win, g, first); }, wait ?? (win ? 2300 : 2600));
  },
  pause(on) { if (on && (this.phase === 'fight' || this.phase === 'intro')) { $('pNote').hidden = true; this.was = this.phase; this.phase = 'pause'; this.holding = false; this.keys = {}; this.joy = null; this.me.block(false); this.me.release(); UI.show('pause'); document.exitPointerLock?.(); } else if (!on && this.phase === 'pause') { this.phase = this.was; UI.show('hud'); this.lock(); } },
  lock() { if (!TOUCH && !Pad.on) try { const p = $('hud').requestPointerLock?.(); p?.catch?.(() => { }); } catch { } },

  // ---- dotazy z pravidel souboje ----
  target(f) { return f.isPlayer ? this.lockOn : this.me; },
  token(f) { return this.foes[this.tokI] === f; },
  threat(me) { let b = null; for (const f of this.foes) if (f.atk && !f.atk.master && f.dist(me) < f.W.reach * 1.25) { const t = f.ttc(); if (t < 3 && (!b || t < b.ttc)) b = { f, ttc: t }; } return b; },
  incoming(d) { if (d.isPlayer) { const t = this.threat(d); return t && t.f.atk.z; } const a = this.me.atk; return a && a.z; },

  pan(f) { if (f.isPlayer) return 0; const me = this.me, x = f.pos.x - me.pos.x, z = f.pos.z - me.pos.z; return (x * Math.cos(me.yaw) - z * Math.sin(me.yaw)) / (Math.hypot(x, z) || 1) * .6; }, // odkud zvuk jde
  step1(f, wx, wz) { // jeden krok: zvuk, bláto nebo voda, stříkance na nohách
    const wet = Weather.wet, st = World.stone, on = wet && Math.random() < .4 ? 'puddle' : st ? 'stone' : 'mud'; Snd.step(f.isPlayer ? .1 : .06, f.spec.armor, on, this.pan(f)); const p = new V3(f.pos.x, .03, f.pos.z), d = new V3(-wx * .2, .7, -wz * .2);
    if (wet) World.emit(p, d, 5, 'splash'); if (!st) { World.emit(p, d, 3, 'mud'); if (Math.random() < .35) f.view.smear(.22, .13, wet ? .3 : .16); }
  },

  // ---- události ----
  on(e, a, b, x) {
    Pad.feel(e, a, b, x);
    const mid = d => new V3(d.pos.x, 0, d.pos.z), away = (p, q) => new V3(q.pos.x - p.pos.x, .3, q.pos.z - p.pos.z).normalize();
    const between = (p, q, k = .5) => new V3().lerpVectors(p.pos, q.pos, k).setY(1.32);
    if (this.mode === 'cvik' && this.phase === 'fight') { const s = STEPS[this.step]; if (s && s.on(e, a, b, x, this.stepSet)) { this.stepN++; Snd.coin(); UI.tipText(s, this.step, this.stepN); if (this.stepN >= s.n) { const i = this.step + 1; this.stepN = -99; setTimeout(() => this.phase !== 'menu' && this.mode === 'cvik' && this.setStep(i), 900); } } }
    switch (e) {
      case 'attack': if (a.isPlayer) for (const i of this.ais) i.threat(a); break;
      case 'tired': if (a.isPlayer) { UI.flash('st'); UI.say('Došel vám dech', 'bad'); } break;
      case 'feint': if (a.isPlayer) UI.say('Klam'); break;
      case 'swing': if (a.isPlayer) { const k = a.atk.heavy ? 1.7 : 1; this.roll += { L: -.035, R: .035, U: 0, D: 0 }[a.atk.z] * k; this.punch({ U: -.5, D: -.25, L: -.12, R: -.12 }[a.atk.z] * k, { L: -.4, R: .4, U: 0, D: 0 }[a.atk.z] * k); } break;
      case 'perfect': Snd.perfect(); this.body(b, a, 3.4); World.emit(between(a, b), away(a, b), 34, a.isPlayer ? 'green' : 'spark'); a.view.scar(.3); this.stop = .07; this.shake(.25); if (a.isPlayer) { this.stats.perfect++; UI.say('Dokonalý kryt', 'good'); UI.pulse(); this.cheer(.4); } else UI.say('Soupeř vás vykryl', 'bad'); break;
      case 'blocked': if (a.view.shield) { Snd.wood(b.W.type === 'one' ? .9 : 1.1); a.view.scar(b.atk?.heavy ? .9 : .6); World.emit(between(a, b, .3), away(a, b), 9, 'chip'); World.emit(between(a, b, .3), away(a, b), 4, 'spark'); } else { Snd.clang(rand(.85, 1.1) * (b.W.speed < .95 ? .82 : 1), 1, this.pan(a.isPlayer ? b : a) * .5); World.emit(between(a, b), away(a, b), 15, 'spark'); } this.body(a, b, 2.2); this.body(b, a, -1.2); if (a.isPlayer) this.punch(.55, rand(-.5, .5)); else this.ais[this.foes.indexOf(a)]?.parried(); this.stop = .035; this.shake(a.isPlayer ? .3 : .14); break;
      case 'break': Snd.clang(.6, 1.2); Snd.kick(); this.shake(.5); UI.say(a.isPlayer ? 'Prolomený kryt!' : 'Kryt prolomen', a.isPlayer ? 'bad' : 'good'); this.cheer(.6); break;
      case 'master': Snd.perfect(); Snd.clang(1.8, .8); World.emit(between(a, b), away(a, b), 30, a.isPlayer ? 'green' : 'spark'); this.slow(.3, .5); UI.say(a.isPlayer ? 'Mistrovský úder!' : 'Soupeřův mistrovský úder', a.isPlayer ? 'good big' : 'bad'); if (a.isPlayer) { this.stats.master++; this.cheer(1); } break;
      case 'combo': if (a.isPlayer) { UI.say(x.n + '!', 'good big'); this.cheer(.9); this.slow(.4, .28); } break;
      case 'hit': {
        const big = x.heavy || x.master, bl = heavyW(a.spec.weapon), ar = b.spec.armor; Snd.hit(ar, bl, big); if (big || Math.random() < .6) Snd.ouch(b.isPlayer ? 1 : b.voice ??= rand(.82, 1.08), b.isPlayer ? .42 : .5);
        if (b.isPlayer) Final.body?.view.wound(x.z, { r: .12, blood: [.6, .45, .3][ar], dent: bl ? 1 : [0, .45, .7][ar] }); if (a.isPlayer && (!bl || !ar)) Final.body?.view.bloody([.6, .42, .24][ar]); b.view.wound(x.z, { r: (big ? .13 : .1) * (x.z === 'U' ? .75 : 1), blood: (bl ? [.5, .3, .15] : [.72, .6, .4])[ar] * (big ? 1.2 : 1), dent: bl ? 1 : [0, .45, .7][ar] }); if (!bl || !ar) a.view.bloody([.6, .42, .24][ar]); const h = { U: 1.58, L: 1.28, R: 1.28, D: 1.12 }[x.z], p = new V3().lerpVectors(b.pos, a.pos, .14).setY(h); this.stop = x.heavy || x.master ? .11 : .065; this.body(b, a, x.heavy || x.master ? 6.5 : 4.2, { L: -1, R: 1, U: 0, D: 0 }[x.z]); World.splat(b.pos, x.heavy ? 1.3 : .8);
        if (b.isPlayer) { this.shake(clamp(x.dmg / 24, .4, .9)); this.roll += { L: .11, R: -.11, U: .03, D: 0 }[x.z]; this.punch({ U: -1.5, D: .9, L: .3, R: .3 }[x.z], { L: 1.3, R: -1.3, U: 0, D: 0 }[x.z]); UI.hurt(clamp(x.dmg / 22, .35, 1)); this.cheer(.3); } else { World.emit(p, away(b, a), x.heavy || x.master ? 26 : 14, 'blood'); if (b.spec.armor) World.emit(p, away(b, a), 9, 'spark'); this.shake(x.heavy ? .35 : .18); this.stats.hits++; this.cheer(x.heavy ? .6 : .25); this.ais[this.foes.indexOf(b)]?.hurt(); }
        break;
      }
      case 'rage': UI.say(a.spec.name.split(' ')[0] + ' zuří!', 'bad big'); Snd.ouch(.72, .95); Snd.drum(.1); Snd.drum(.45); this.shake(.3); this.cheer(.7); break;
      case 'kick': Snd.kick(); b.view.smear(1.05, .13, World.stone && !Weather.wet ? .3 : .8); this.body(b, a, 6); World.emit(mid(b).setY(.15), new V3(0, .5, 0), 6, 'dust'); this.shake(b.isPlayer ? .6 : .25); if (x) UI.say(b.isPlayer ? 'Prolomený kryt!' : 'Kryt prolomen', b.isPlayer ? 'bad' : 'good'); else if (!b.isPlayer) this.ais[this.foes.indexOf(b)]?.hurt(); break;
      case 'knees': Snd.step(.22, a.spec.armor, World.stone ? 'stone' : 'mud'); World.emit(mid(a).setY(.05), new V3(0, .5, 0), 8, World.stone ? 'dust' : 'mud'); a.view.smear(.35, .17, World.stone ? .4 : .7, 2); break;
      case 'land': Snd.fall(a.spec.armor); this.shake(.3); World.emit(mid(a).setY(.08), new V3(0, .6, 0), 26, World.stone ? 'dust' : 'mud'); if (Weather.wet) World.emit(mid(a).setY(.08), new V3(0, .8, 0), 30, 'splash'); a.view.smear(.15, .24, World.stone ? .3 : .55, 3); break;
      case 'death': this.slow(.3, .8); this.cheer(1); uCheer.value = 1; if (!a.isPlayer) a.view.onDrop = n => Snd.drop(n); for (let i = 0; i < 3; i++) World.splat(a.pos, 1.5); Snd.drum(.05); this.ended(a);
    }
  },
  ended(a) { // někdo padl: další soupeř, další vlna, nebo konec
    const T = Final.on ? Final.on.fast ? 300 : 1900 : undefined; if (a.isPlayer) { UI.big('Padl jste', ''); this.finish(false, T); return; }
    this.kills++; const n = this.foes.find(f => !f.dead); if (n) { this.lockOn = n; this.setLoose(false); return; }
    if (this.mode === 'turnaj') { UI.big('Vítězství', ''); this.finish(true, T); return; }
    if (this.mode === 'preziti') { const me = this.me; UI.big('Vlna zdolána', 'Zdraví částečně obnoveno'); this.phase = 'between'; setTimeout(() => { if (this.me !== me || me.dead) return; me.hp = Math.min(me.maxHp, me.hp + 38); me.st = 100; me.bleed = 0; Vykon.open(() => { if (this.me !== me) return; this.nextWave(); this.intro(); }); }, 2600); }
  },
  cheer(k) { Snd.cheer(k); uCheer.value = Math.min(1, uCheer.value + k * .7); },
  punch(p, y) { if (!REDUCED) { this.cv[0] += p; this.cv[1] += y; } }, // trhnutí hlavy: svisle, do strany
  body(d, src, k, y = 0) { if (d.isPlayer) return; const wx = d.pos.x - src.pos.x, wz = d.pos.z - src.pos.z, l = Math.hypot(wx, wz) || 1, s = Math.sin(d.yaw), c = Math.cos(d.yaw); d.view.shove((wx * c - wz * s) / l, (wx * s + wz * c) / l, y, k); },
  shake(k) { if (!REDUCED) this.trauma = Math.min(1, this.trauma + k); },
  slow(k, t) { if (REDUCED) return; this.slowK = k; this.slowT = t; },

  // ---- vstupy ----
  input() {
    const z = d => { this.zone = d; if (this.me && !this.me.atk) this.me.guard = d; }, live = () => this.phase === 'fight' && this.me && !this.me.dead;
    const atk = d => { if (!live()) return; z(d); this.holding = true; this.me.attack(d, { held: true }); }, rel = () => { this.holding = false; this.me?.release(); };
    this.act = { zone: z, atk, rel, block: on => { if (!on) this.me?.block(false); else if (live()) this.me.block(true); }, kick: () => live() && this.me.kick(), dodge: () => { if (!live()) return; const w = this.me.want; Math.hypot(w.x, w.z) > .2 ? this.me.dodge(w.x, w.z) : this.me.dodge(0, 1); } };
    const A = { ArrowUp: 'U', ArrowLeft: 'L', ArrowRight: 'R', ArrowDown: 'D' };
    addEventListener('keydown', e => {
      if (Final.on && !e.repeat && ['Space', 'Enter', 'Escape'].includes(e.code) && this.phase !== 'over') { e.preventDefault(); Final.skip(); return; }
      if (this.phase === 'menu' || this.phase === 'over') return; if (e.code === 'Escape' || e.code === 'KeyP') { if (!e.repeat) this.pause(this.phase !== 'pause'); return; } if (this.phase === 'pause') return;
      if (A[e.code] || ['Space', 'Tab'].includes(e.code)) e.preventDefault(); if (e.repeat) return; this.keys[e.code] = 1;
      if (A[e.code]) atk(A[e.code]); if (e.code === 'KeyQ') this.act.block(true); if (e.code === 'KeyE' || e.code === 'KeyF') this.act.kick(); if (e.code === 'Space') { this.readMove(); this.act.dodge(); } if (e.code === 'Tab') this.swap();
    });
    addEventListener('keyup', e => { delete this.keys[e.code]; if (A[e.code]) rel(); if (e.code === 'KeyQ') this.act.block(false); });
    addEventListener('blur', () => this.pause(true)); document.addEventListener('visibilitychange', () => document.hidden && this.pause(true));
    document.addEventListener('pointerlockchange', () => { if (document.pointerLockElement) this.hadLock = true; else if (this.hadLock) { this.hadLock = false; this.pause(true); } });
    const st = $('hud');
    addEventListener('mousemove', e => { if (TOUCH || !this.me || this.phase === 'pause') return; this.ax = this.ax * .86 + e.movementX; this.ay = this.ay * .86 + e.movementY; this.lookX = clamp(this.lookX - e.movementX * .0007, -.14, .14); this.lookY = clamp(this.lookY - e.movementY * .0006, -.1, .1); if (Math.hypot(this.ax, this.ay) > 20) { z(Math.abs(this.ax) > Math.abs(this.ay) ? this.ax > 0 ? 'R' : 'L' : this.ay > 0 ? 'D' : 'U'); this.ax = this.ay = 0; } });
    st.addEventListener('contextmenu', e => e.preventDefault());
    st.addEventListener('pointerdown', e => {
      if (e.target.closest('button')) return; e.preventDefault(); if (Final.on) { if (e.pointerType !== 'mouse') Final.skip(); return; }
      if (e.pointerType === 'mouse') { if (this.phase === 'fight' && !document.pointerLockElement) this.lock(); if (e.button === 0) atk(this.zone); if (e.button === 2) this.act.block(true); return; }
      if (e.clientX < innerWidth * .42) { this.joy = { id: e.pointerId, x: e.clientX, y: e.clientY, dx: 0, dy: 0 }; UI.joy(this.joy); } else this.sw = { id: e.pointerId, x: e.clientX, y: e.clientY, done: false, t: performance.now() };
    });
    addEventListener('mouseup', e => { if (e.button === 0) rel(); if (e.button === 2) this.act.block(false); });
    addEventListener('pointermove', e => { const j = this.joy, s = this.sw; if (j && j.id === e.pointerId) { let x = e.clientX - j.x, y = e.clientY - j.y; const l = Math.hypot(x, y), m = 46; if (l > m) { x *= m / l; y *= m / l; } j.dx = x / m; j.dy = y / m; UI.joy(j); } if (s && s.id === e.pointerId && !s.done) { const x = e.clientX - s.x, y = e.clientY - s.y; if (Math.hypot(x, y) > 24) { s.done = true; atk(Math.abs(x) > Math.abs(y) ? x > 0 ? 'R' : 'L' : y > 0 ? 'D' : 'U'); } } });
    const up = e => { if (this.joy?.id === e.pointerId) { this.joy = null; UI.joy(null); } if (this.sw?.id === e.pointerId) { if (!this.sw.done && e.type === 'pointerup' && performance.now() - this.sw.t < 260) atk(this.zone); rel(); this.sw = null; } }; addEventListener('pointerup', up); addEventListener('pointercancel', up);
    const btn = (id, d, u) => { const b = $(id); b.addEventListener('pointerdown', e => { e.preventDefault(); b.classList.add('on'); d(); }); for (const k of ['pointerup', 'pointercancel', 'pointerleave']) b.addEventListener(k, () => { b.classList.remove('on'); u && u(); }); };
    btn('bBlock', () => this.act.block(true), () => this.act.block(false)); btn('bKick', this.act.kick); btn('bDodge', () => { this.readMove(); this.act.dodge(); }); $('bPause').onclick = () => this.pause(true); $('bSwap').onclick = () => this.swap();
  },
  setLoose(on) { this.loose = on; $('loose').hidden = !on; if (on) this.lookX = this.lookY = 0; }, // odpoutaný pohled: hráč se rozhlíží sám, zasáhne toho, na koho míří
  swap() { const L = this.foes.filter(f => !f.dead); if (L.length > 1) this.lockOn = L[(L.indexOf(this.lockOn) + 1) % L.length]; UI.foes(); },
  readMove() { const k = this.keys, w = this.me.want; w.set((k.KeyD ? 1 : 0) - (k.KeyA ? 1 : 0), 0, (k.KeyS ? 1 : 0) - (k.KeyW ? 1 : 0)); if (this.joy) w.set(this.joy.dx, 0, this.joy.dy); if (Pad.on && (Pad.mx || Pad.my)) w.set(Pad.mx, 0, Pad.my); const l = Math.hypot(w.x, w.z); if (l > 1) w.multiplyScalar(1 / l); this.sprint = !!(k.ShiftLeft || k.ShiftRight || (Pad.on && Pad.run)) || (this.joy && Math.hypot(this.joy.dx, this.joy.dy) > .98 && this.me.dist(this.lockOn) > 4); },

  // ---- smyčka ----
  loop(t) {
    requestAnimationFrame(q => this.loop(q)); const raw = Math.max(.001, (t - this.last) / 1000 || .016); this.last = t; if (Vykon.wait) return; Vykon.tick(raw); const real = Vykon.step(raw);
    Pad.poll(real); this.frame(real); Vykon.begin(); this.draw(); Vykon.end();
  },
  frame(real) {
    if (this.phase === 'menu') { World.update(real); this.menuCam(real); return; } if (this.phase === 'pause') return; Final.tick(); if (Final.on) { Final.frame(this, real); return; }
    let k = 1; if (this.slowT > 0) { this.slowT -= real; k = this.slowT > 0 ? this.slowK : 1; } if (this.stop > 0) { this.stop -= real; k = .04; } const dt = real * k; NOW += dt; World.update(dt || .0001);
    const me = this.me; if (this.phase === 'intro' && (this.introT -= dt) <= 0) { this.phase = 'fight'; UI.say('Do boje!', 'big'); Snd.cheer(.7); } if (this.phase === 'fight') this.stats.t += dt;
    if (!me.dead) this.readMove(); if (this.phase === 'intro') me.want.set(0, 0, 0);
    this.tokT -= dt; const h = this.foes[this.tokI]; if (!h || h.dead || (this.tokT < 0 && h.state === 'idle')) { this.tokT = rand(2.5, 4.5); const L = this.foes.map((f, i) => i).filter(i => !this.foes[i].dead && i !== this.tokI); if (L.length) this.tokI = pick(L); }
    this.ais.forEach(a => { if (a.passive) a.cd = 9; if (this.phase === 'intro') { a.cd = rand(.5, 1.4); a.f.want.set(0, 0, 0); a.f.yaw = a.f.angTo(me); } else { a.update(dt); if (this.mode === 'cvik' && STEPS[this.step]?.guard && a.f.state === 'idle') { a.f.block(true); a.hold = 1; } } });
    me.update(dt); this.foes.forEach(f => { f.update(dt); if (!f.dead && (f.bt = (f.bt ?? 1) - dt * (1.6 - f.st / 100)) < 0) { f.bt = 1.7; const d = new V3(-Math.sin(f.yaw), -.15, -Math.cos(f.yaw)); World.emit(new V3(f.pos.x, 1.56, f.pos.z).addScaledVector(d, .24), d, 5, 'breath'); } }); if (me.st < 30 && !me.dead && (this.brT = (this.brT || 0) - dt) < 0) { this.brT = 1.05; Snd.breath(); }
    const all = [me, ...this.foes].filter(f => !f.dead); for (let i = 0; i < all.length; i++) for (let j = i + 1; j < all.length; j++) { const a = all[i], b = all[j], dx = b.pos.x - a.pos.x, dz = b.pos.z - a.pos.z, d = Math.hypot(dx, dz) || .01, m = i ? 1.7 : 1.28; if (d < m) { const s = (m - d) / d / 2 * Math.min(1, dt * (i ? 4 : d < .9 ? 40 : 15)); /* těla se odtlačí plynule, ne skokem */ a.pos.x -= dx * s; a.pos.z -= dz * s; b.pos.x += dx * s; b.pos.z += dz * s; } }
    if (Final.wait > 0 && (Final.wait -= real) <= 0) { Final.wait = 0; Final.cut(this); World.scene.updateMatrixWorld(); return; }
    this.camera(real, dt); World.scene.updateMatrixWorld(); for (const f of [me, ...this.foes]) f.trail.update(f.view.weapon, f.state === 'strike' || (f.state === 'follow' && !f.bounce), real); UI.hud(this);
  },
  camera(real, dt) {
    const me = this.me, c = this.cam, f = this.lockOn; this.trauma = Math.max(0, this.trauma - real * 1.9); this.lookX *= Math.exp(-real * 3); this.lookY *= Math.exp(-real * 3); this.roll *= Math.exp(-real * 6);
    if (this.loose && !me.dead) { const L = this.foes.filter(q => !q.dead), w = q => me.angErr(q) + me.dist(q) * .08; if (L.length) this.lockOn = L.reduce((a, b) => w(b) < w(a) ? b : a); }
    else if (f && !me.dead) { const d = me.dist(f), e = me.angTo(f) - me.yaw; me.yaw += Math.atan2(Math.sin(e), Math.cos(e)) * (1 - Math.exp(-dt * 11)); const pt = Math.atan2((f.dead ? .55 : 1.36) - 1.66, Math.max(d, 1)); this.camPitch += (pt - this.camPitch) * (1 - Math.exp(-dt * 6)); }
    for (let i = 0; i < 2; i++) { this.cv[i] += (-this.ck[i] * 150 - this.cv[i] * 15) * real; this.ck[i] += this.cv[i] * real; } { const q = 1 - Math.exp(-real * 6), L = this.lag; L[0] += (me.vel.x - L[0]) * q; L[1] += (me.vel.z - L[1]) * q; L[2] += (this.lookX - L[2]) * q; }
    const s = this.trauma * this.trauma, T = performance.now() / 1000, n = k => Math.sin(T * 27 * k + k * 9) * Math.sin(T * 17 * k), sp = Math.hypot(me.vel.x, me.vel.z), stp = Math.sin(me.stepD / .8 * Math.PI), bob = REDUCED ? 0 : -(stp ** 2) * .034 * Math.min(1, sp / 1.8);
    this.bl = (this.bl || 0) + ((me.blocking ? .03 : 0) - (this.bl || 0)) * (1 - Math.exp(-real * 14)); let y = 1.66 + bob - this.bl, roll = this.roll + n(1.1) * s * .045 - this.lag[0] * .004; if (me.dead) { const q = clamp(me.deadT / 1, 0, 1), e = q * q; y = lerp(1.66, .3, e); roll = e * 1.15; this.camPitch += (.12 - this.camPitch) * real * 3; }
    c.position.set(me.pos.x, y, me.pos.z); c.rotation.set(this.camPitch + this.lookY + this.ck[0] * .35 + n(1.3) * s * .04, me.yaw + this.lookX + this.ck[1] * .35 + n(1.7) * s * .04, roll); const fv = this.fov - (this.slowT > 0 ? 5 : 0); if (Math.abs(c.fov - fv) > .05) { c.fov += (fv - c.fov) * Math.min(1, real * 9); c.updateProjectionMatrix(); }
    const R = me.view.root, sw = REDUCED ? 0 : stp ** 2 * .016 * Math.min(1, sp), L = this.lag; R.rotation.set(this.ck[0] * -.25, (this.lookX - L[2]) * -1.1, -L[0] * .018); R.position.set(me.view.off.x + this.lookX * .25 - L[0] * .011 - (this.portrait ? .06 : 0), me.view.off.y - sw - this.lookY * .2 - (me.dead ? me.deadT * .5 : 0), me.view.off.z - L[1] * .012 - (this.portrait ? .1 : 0)); this.caster.position.set(me.pos.x, .85, me.pos.z); this.caster.visible = !me.dead;
  },
  menuCam(dt) {
    const h = this.hero, c = this.cam; if ((h.zt -= dt) < 0) { h.zt = rand(2.6, 5); h.z = pick(['U', 'R', 'L', 'D']); } const g = h.P.guard[h.z], k = 1 - Math.exp(-dt * 3.4); h.cur.p.lerp(g.p, k); h.cur.q.slerp(g.q, k); h.set(h.cur, h.s, { vx: 0, vz: 0, twist: TWIST[h.z][0] * .25, lean: -.03, crouch: .02 }, dt);
    this.mt = (this.mt || 0) + dt * (REDUCED ? 0 : 1); const a = .35 + Math.sin(this.mt * .13) * .4, d = this.portrait ? 4.1 : 3.2; h.root.rotation.y = Math.PI; h.root.position.set(0, 0, -1);
    c.position.set(Math.sin(a) * d, 1.25, -1 + Math.cos(a) * d); c.fov = this.portrait ? 58 : 46; c.updateProjectionMatrix(); c.lookAt(0, 1.2, -1); if (this.portrait) c.rotation.x -= .24; else c.rotation.y += clamp((innerWidth / innerHeight - .9) * .3, 0, .27);
  }
};

const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const ARROW = { U: '↑', L: '←', R: '→', D: '↓' };
const crest = A => { if (!A.url) { const c = document.createElement('canvas'); c.width = 88; c.height = 106; const g = c.getContext('2d'); g.beginPath(); g.moveTo(3, 3); g.lineTo(85, 3); g.lineTo(85, 48); g.quadraticCurveTo(82, 84, 44, 103); g.quadraticCurveTo(6, 84, 3, 48); g.closePath(); g.save(); g.clip(); drawArms(g, 88, 106, A); g.restore(); g.lineWidth = 4; g.strokeStyle = 'rgba(12,10,9,.75)'; g.stroke(); A.url = c.toDataURL(); } return A.url; };
const UI = {
  init() {
    document.body.classList.toggle('touch', TOUCH);
    document.addEventListener('click', e => { const b = e.target.closest('[data-go]'); if (!b) return; Snd.start(); Snd.click(); const [k, v] = b.dataset.go.split(':'); ({ start: () => Vykon.open(() => Game.start(v)), foe: () => Vykon.open(() => Game.start('turnaj', +v)), show: () => { if (Game.phase !== 'menu') Game.toMenu(); this.show(v); }, menu: () => Game.toMenu(), resume: () => Game.pause(false), again: () => Vykon.open(() => Game.start(Game.mode, Game.level)), next: () => Vykon.open(() => Game.start('turnaj', Math.min(Game.level + 1, FOES.length - 1))), diff: () => { save.diff = v; persist(); this.menu(); }, weapon: () => this.buyW(v), armor: () => this.buyA(+v), sharp: () => this.sharpen(v) })[k](); });
    $('vol').value = save.vol * 100; $('vol').oninput = e => { save.vol = e.target.value / 100; Snd.setVol(save.vol); persist(); }; Snd.vol = save.vol;
    $('kH').textContent = TOUCH ? 'Dotyk' : 'Klávesnice a myš'; $('keys').innerHTML = (TOUCH ? [['Pohyb', 'táhněte v levé části'], ['Útok', 'švihněte v pravé části, směr tahu je směr útoku'], ['Silný útok', 'po švihu podržte prst'], ['Kryt', 'tlačítko Kryt, držet nebo načasovat'], ['Klam', 'během nápřahu klepněte na Kryt'], ['Kop a úskok', 'tlačítka vpravo']] : [['Pohyb', 'W A S D, Shift běh'], ['Směr útoku', 'pohyb myší'], ['Útok', 'levé tlačítko, nebo rovnou šipky'], ['Silný útok', 'útok podržet'], ['Kryt', 'pravé tlačítko nebo Q'], ['Klam', 'kryt během nápřahu'], ['Úskok', 'mezerník a směr'], ['Kop', 'E'], ['Změna soupeře', 'Tab'], ['Pauza', 'Esc nebo P']]).map(([a, b]) => `<div><dt>${a}</dt><dd>${b}</dd></div>`).join('');
  },
  show(id) { for (const s of document.querySelectorAll('.screen')) s.hidden = s.id !== id; $('hud').hidden = id !== 'hud' && id !== 'pause'; if (id === 'menu') this.menu(); if (id === 'ladder') this.ladder(); if (id === 'armory') this.armory(); if (id !== 'hud') { const s = $(id); s.scrollTop = 0; if (s.classList.contains('mid')) s.querySelector('button.main')?.focus({ preventScroll: true }); } },
  menu() { const n = FOES[Math.min(save.wins, FOES.length - 1)]; $('mNext').textContent = save.wins >= FOES.length ? 'Turnaj je váš' : 'Čeká ' + n.name; $('mBest').textContent = save.best ? `Nejvíc ${save.best} ${save.best === 1 ? 'vlna' : save.best < 5 ? 'vlny' : 'vln'}` : 'Vlna za vlnou'; $('mGros').textContent = save.gros + ' grošů'; $('mTrain').textContent = save.trained ? 'Zopakovat základy' : 'Začněte tady, 60 grošů'; $('diffs').innerHTML = Object.entries(DIFFS).map(([k, d]) => `<button data-go="diff:${k}" aria-pressed="${save.diff === k}">${d.name}</button>`).join(''); if (Game.phase === 'menu') Game.showHero(); },
  ladder() { $('foelist').innerHTML = FOES.map((f, i) => { const o = i <= save.wins, w = i < save.wins; return `<button ${o ? `data-go="foe:${i}"` : 'disabled'} class="${i === save.wins ? 'cur' : ''}"><img src="${crest(f.arms)}" alt=""><span><b>${esc(f.name)}</b><i>${f.title}, ${WEAPONS[f.weapon].name.toLowerCase()}, ${ARMORS[f.armor].name.toLowerCase()}</i><em>${o ? esc(f.bio) + `<small>${esc(f.tip)}</small>` : 'Nejdřív porazte předchozího soupeře.'}</em></span><u>${w ? 'Poražen' : o ? f.reward + ' gr.' : 'Zamčeno'}</u></button>`; }).join(''); },
  armory() {
    $('aGros').textContent = save.gros + ' grošů'; const bar = (n, v) => `<span class="bar"><i>${n}</i><b><s style="width:${Math.round(v * 100)}%"></s></b></span>`;
    $('wlist').innerHTML = Object.entries(WEAPONS).map(([k, w]) => { const own = save.weapons.includes(k), eq = save.weapon === k, s = save.sharp[k] || 0, nx = SHARP[s + 1]; return `<article class="${eq ? 'eq' : ''}"><h3>${w.name}${s ? ' +' + s : ''}</h3><p>${w.info}</p>${bar('Rána', Math.max(w.slash, w.stab, w.blunt) * (1 + .08 * s) / 38)}${bar('Rychlost', (w.speed - .6) / .6)}${bar('Dosah', (w.reach - 1.6) / 1.3)}<div class="cs">${w.combos.map(c => `<span>${c.n} <kbd>${[...c.s].map(z => ARROW[z]).join(' ')}</kbd></span>`).join('')}</div><div class="row"><button data-go="weapon:${k}" ${eq || (!own && save.gros < w.price) ? 'disabled' : ''}>${eq ? 'V ruce' : own ? 'Vzít' : 'Koupit za ' + w.price}</button>${own ? `<button data-go="sharp:${k}" ${!nx || save.gros < nx ? 'disabled' : ''}>${nx ? 'Vylepšit za ' + nx : 'Vylepšeno'}</button>` : ''}</div></article>`; }).join('');
    $('alist').innerHTML = ARMORS.map((a, i) => { const own = save.armors.includes(i), eq = save.armor === i; return `<article class="${eq ? 'eq' : ''}"><h3>${a.name}</h3><p>${a.info}</p>${bar('Sek', a.slash / .62)}${bar('Bod', a.stab / .62)}${bar('Úder', a.blunt / .62)}<div class="row"><button data-go="armor:${i}" ${eq || (!own && save.gros < a.price) ? 'disabled' : ''}>${eq ? 'Na sobě' : own ? 'Obléct' : 'Koupit za ' + a.price}</button></div></article>`; }).join('');
  },
  buyW(k) { if (!save.weapons.includes(k)) { if (save.gros < WEAPONS[k].price) return; save.gros -= WEAPONS[k].price; save.weapons.push(k); Snd.coin(); } save.weapon = k; persist(); Game.showHero(); this.armory(); },
  buyA(i) { if (!save.armors.includes(i)) { if (save.gros < ARMORS[i].price) return; save.gros -= ARMORS[i].price; save.armors.push(i); Snd.coin(); } save.armor = i; persist(); Game.showHero(); this.armory(); },
  sharpen(k) { const s = save.sharp[k] || 0, p = SHARP[s + 1]; if (!p || save.gros < p) return; save.gros -= p; save.sharp[k] = s + 1; Snd.coin(); Snd.clang(1.4, .5); persist(); this.armory(); },
  result(m, win, g, first) {
    const s = Game.stats, last = m === 'turnaj' && Game.level === FOES.length - 1; $('rT').textContent = m === 'cvik' ? 'Výcvik dokončen' : m === 'preziti' ? `Padl jste ve vlně ${Game.wave}` : win ? last ? 'Šampion arény' : 'Vítězství' : 'Porážka';
    $('rD').textContent = m === 'cvik' ? 'Mistr Bernard uznale kývl. V turnaji už vám nikdo nic neodpustí.' : m === 'preziti' ? Game.rec ? 'Nový osobní rekord.' : `Rekord: ${save.best}.` : win ? last && first ? 'Černý hrabě padl. Dav řve vaše jméno a aréna má nového pána.' : `${FOES[Game.level].name} leží ${World.stone ? 'na dlažbě' : 'v blátě'}.` : `${FOES[Game.level].name} vás poslal k zemi. ${FOES[Game.level].tip}`;
    $('rS').innerHTML = [[g, 'grošů'], [s.hits, 'zásahů'], [s.perfect, 'dokonalých krytů'], [s.master, 'mistrovských úderů']].map(([a, b]) => `<div><b>${a}</b><span>${b}</span></div>`).join('');
    $('rB').innerHTML = (m === 'turnaj' && win && !last ? '<button class="main" data-go="next">Další soupeř</button>' : m === 'cvik' ? '<button class="main" data-go="show:ladder">Do turnaje</button>' : '<button class="main" data-go="again">Bojovat znovu</button>') + '<button data-go="show:armory">Zbrojnice</button><button data-go="menu">Hlavní nabídka</button>'; this.show('result');
  },
  // ---- HUD ----
  foes() { $('foes').innerHTML = Game.foes.map(f => `<div class="foe"><img src="${crest(f.spec.arms)}" alt=""><div><b>${esc(f.spec.name)}</b><span class="hp"><s></s><i></i></span><span class="st"><i></i></span></div></div>`).join(''); this.fe = [...$('foes').children].map(e => ({ e, g: e.querySelector('.hp s'), h: e.querySelector('.hp i'), s: e.querySelector('.st i') })); $('bSwap').hidden = Game.foes.length < 2; },
  combos() { const w = WEAPONS[save.weapon]; $('combos').innerHTML = w.combos.map(c => `<div><span>${c.n}</span>${[...c.s].map(z => `<kbd>${ARROW[z]}</kbd>`).join('')}</div>`).join(''); this.ce = [...$('combos').children].map((e, i) => ({ s: w.combos[i].s, k: [...e.querySelectorAll('kbd')] })); this.cl = null; },
  hud(G) {
    const me = G.me, set = (e, v) => { e.style.transform = `scaleX(${clamp(v, 0, 1).toFixed(3)})`; }; set(this.h ||= $('hp').querySelector('i'), me.hp / me.maxHp); set(this.hg ||= $('hp').querySelector('s'), me.hp / me.maxHp); set(this.s ||= $('st').querySelector('i'), me.st / 100); set(this.sm ||= $('st').querySelector('s'), me.maxSt() / 100); $('hp').classList.toggle('bleed', me.bleed > .3);
    G.foes.forEach((f, i) => { const e = this.fe[i]; if (!e) return; set(e.h, f.hp / f.maxHp); set(e.g, f.hp / f.maxHp); set(e.s, f.st / 100); e.e.className = 'foe' + (f.dead ? ' dead' : '') + (f === G.lockOn && G.foes.length > 1 ? ' tgt' : ''); });
    if (this.cl !== me.combo) { this.cl = me.combo; for (const c of this.ce) { let n = 0; for (let k = Math.min(2, me.combo.length); k > 0; k--) if (c.s.startsWith(me.combo.slice(-k))) { n = k; break; } c.k.forEach((e, i) => e.classList.toggle('on', i < n)); } }
    const f = G.lockOn, star = $('star'), vis = G.phase === 'fight' && f && !f.dead && !G.loose; star.style.opacity = vis ? 1 : 0; if (!vis) return;
    _v1.set(f.pos.x, 1.22, f.pos.z).project(G.cam); const x = clamp((_v1.x + 1) / 2 * innerWidth, 90, innerWidth - 90), y = clamp((1 - _v1.y) / 2 * innerHeight, 120, innerHeight - 160); star.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px)`;
    const th = G.threat(me), inz = th ? mirror(th.f.atk.z) : '', ok = th && th.ttc <= me.window() + PERFECT_TAIL; for (const z of 'ULRD') { const c = (z === G.zone ? 'sel ' : '') + (z === inz ? 'in ' : ''), e = this['p' + z] ||= $('p' + z); if (e.c !== c) e.setAttribute('class', e.c = c); } const g = ok ? 'on' : ''; if (this.gc !== g) $('green').setAttribute('class', this.gc = g);
  },
  joy(j) { const e = $('joy'); e.hidden = !j; if (j) { e.style.left = j.x + 'px'; e.style.top = j.y + 'px'; e.firstElementChild.style.transform = `translate(${j.dx * 46}px,${j.dy * 46}px)`; } },
  say(t, c = '') { const e = $('say'); e.textContent = t; e.className = ''; void e.offsetWidth; e.className = 'go ' + c; },
  big(t, d) { const e = $('big'); e.innerHTML = `<b>${esc(t)}</b><span>${esc(d)}</span>`; e.className = ''; void e.offsetWidth; e.className = 'go'; },
  pulse() { const e = $('ring'); e.setAttribute('class', ''); void e.getBoundingClientRect(); e.setAttribute('class', 'go'); },
  flash(id) { const e = $(id); e.classList.remove('fl'); void e.offsetWidth; e.classList.add('fl'); },
  hurt(k) { const e = $('vig'); e.style.setProperty('--k', k); e.className = ''; void e.offsetWidth; e.className = 'go'; },
  tip(on) { $('tip').hidden = !on; $('combos').classList.toggle('tr', on); },
  tipText(s, i, n) { $('tip').innerHTML = `<b>${s.t}</b><p>${Pad.on && s.p || s.d}</p><span>${[...Array(s.n)].map((_, k) => `<i class="${k < n ? 'on' : ''}"></i>`).join('')}</span><small>Lekce ${i + 1} ze ${STEPS.length}</small>`; }
};
Promise.all([Crowd.load(), Krajina.load(TOUCH || innerWidth < 700), TOUCH || innerWidth < 700 ? 0 : Scan.load(k => { $('load').textContent = `Připravuji arénu… ${Math.round(k * 100)} %`; })]).then(() => { if (Scan.on) { TEX.mail.repeat.set(1, 1); TEX.wood = Scan.t.drevo_c; } Game.init(); });
