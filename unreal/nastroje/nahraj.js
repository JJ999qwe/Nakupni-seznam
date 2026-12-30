// Nahraje pohyby rytíře s dlouhým mečem z webové hry: polohy a natočení kostí v prostoru postavy. POMOCNIK=cesta/t.js node nahraj.js (t.js otevře webovou hru v prohlížeči bez okna)
const fs = require('fs');
(async () => {
  const { b, p } = await require(process.env.POMOCNIK || './t').open({ viewport: { width: 320, height: 240 } }), JEN = process.argv[2] || '', NAHLED = process.env.NAHLED; if (NAHLED) await p.setViewportSize({ width: 420, height: 520 });
  const out = await p.evaluate(([JEN, NAHLED]) => {
    const kresli = Game.draw.bind(Game); Game.loop = () => {}; Game.draw = () => {}; let S = 12345; Math.random = () => (S = (S * 16807) % 2147483647) / 2147483647;
    const KO = ['panev', 'bricho', 'hrud', 'krk', 'hlava', 'klicR', 'pazeR', 'loketR', 'rukaR', 'klicL', 'pazeL', 'loketL', 'rukaL', 'stehR', 'lytR', 'nohaR', 'spicR', 'stehL', 'lytL', 'nohaL', 'spicL'];
    const R = { kosti: KO, klid: Object.fromEntries(KO.map(k => [k, RYTIRI.klid[k]])), jilec: RYTIRI.jilec, zaznam: {}, obr: [] };
    const zacni = (d = 2.15) => { save.weapon = 'dlouhy'; save.armor = 2; Game.start('turnaj', 8); for (let i = 0; i < 125; i++) Game.frame(1 / 60); Game.ais = []; const f = Game.foes[0], m = Game.me; f.spec.inf = m.spec.inf = 1; m.pos.set(0, 0, d / 2); f.pos.set(0, 0, -d / 2); m.yaw = 0; f.yaw = Math.PI; f.vel.set(0, 0, 0); f.want.set(0, 0, 0); f.guard = 'R'; for (let i = 0; i < 90; i++) krok(); return [f, m]; };
    const krok = each => { each && each(); Game.stop = 0; Game.slowT = 0; Game.frame(1 / 60); };
    const snimek = (f, o) => { const B = f.view.body.b, r = f.view.root, r4 = v => Math.round(v * 1e4) / 1e4, s = Math.sin(o.yaw), c = Math.cos(o.yaw), dx = f.pos.x - o.x, dz = f.pos.z - o.z; return [r4(dx * c - dz * s), r4(dx * s + dz * c), r4(r.position.y), ...KO.flatMap(k => { const a = B[k].position, q = B[k].quaternion; return [r4(a.x), r4(a.y), r4(a.z), r4(q.x), r4(q.y), r4(q.z), r4(q.w)]; })]; };
    const film = (jm, f, m, n, each, extra = {}) => { const o = { x: f.pos.x, z: f.pos.z, yaw: f.yaw }, L = [], st = []; for (let i = 0; i < n; i++) { L.push(snimek(f, o)); st.push(f.state); if (NAHLED && i % +NAHLED === 0 && i < 56) for (const u of [1.35, 2.75]) { const C = Game.cam; m.view.root.visible = Game.caster.visible = false; document.getElementById('hud').style.opacity = 0; C.position.set(f.pos.x - Math.sin(f.yaw + u) * 2.6, 1.35, f.pos.z - Math.cos(f.yaw + u) * 2.6); C.fov = 42; C.aspect = 420 / 520; C.updateProjectionMatrix(); C.lookAt(f.pos.x, 1.05, f.pos.z); C.updateMatrixWorld(); kresli(); R.obr.push([jm, i, u, Game.r.domElement.toDataURL('image/jpeg', .85)]); } krok(each); } const zm = []; st.forEach((s, i) => { if (!i || st[i - 1] !== s) zm.push([i, s]); }); R.zaznam[jm] = { fps: 60, stavy: zm, snimky: L, ...extra }; };
    let f, m; const drz = () => { m.pos.set(0, 0, 1.1); m.hp = m.maxHp; m.state = 'idle'; f.hp = f.maxHp; };
    if (!JEN) {
    [f, m] = zacni(3.2); film('klid', f, m, 330, () => { f.hp = f.maxHp; });
    for (const [jm, x, z] of [['vpred', 0, -1], ['vzad', 0, 1], ['vlevo', -1, 0], ['vpravo', 1, 0]]) { [f, m] = zacni(3); f.spd = x ? 1.15 : .8; const s = Math.sin(f.yaw), c = Math.cos(f.yaw); f.pos.set((x * c + z * s) * -3, 0, (-x * s + z * c) * -3); m.pos.set(20, 0, 20); const e = () => { f.want.set(x, 0, z); f.yaw = Math.PI; f.hp = f.maxHp; }; for (let i = 0; i < 90; i++) krok(e); film('chuze_' + jm, f, m, 150, e); }
    for (const z of 'RLUD') { [f, m] = zacni(2.2); f.attack(z, { wind: .5 }); film('sek_' + z, f, m, 112, drz); }
    for (const z of 'RLUD') { [f, m] = zacni(2.2); f.attack(z, { wind: .72, heavy: true }); film('silny_' + z, f, m, 142, drz); }
    for (const z of 'RLU') { [f, m] = zacni(2.6); f.guard = z; f.wantBlock = true; f.block(true); film('kryt_' + z, f, m, 80, drz); }
    { [f, m] = zacni(2.6); f.block(true); for (let i = 0; i < 40; i++) krok(drz); f.jolt(-.7, .1, 1.5, 1.2, 3); film('naraz', f, m, 45, drz); }
    for (const z of 'RLUD') { [f, m] = zacni(2.6); f.hz = z; const jx = { R: -1, L: 1, U: 0, D: 0 }[z]; f.jolt(jx, z === 'U' ? -1.4 : -.3, .9, 1, 4); f.go('hurt'); film('zasah_' + z, f, m, 66, drz); }
    { [f, m] = zacni(2.6); f.atk = null; f.go('recoil'); f.lock = 1; film('odraz', f, m, 84, drz); }
    { [f, m] = zacni(2.6); f.go('stun'); film('omracen', f, m, 110, drz); }
    { [f, m] = zacni(2.2); f.kick(); film('kop', f, m, 60, drz); }
    for (const [jm, x, z] of [['vlevo', -1, 0], ['vpravo', 1, 0], ['vzad', 0, 1]]) { [f, m] = zacni(2.8); f.dodge(x, z); film('uskok_' + jm, f, m, 54, drz); }
    for (const [jm, b] of [['vzad', true], ['vpred', false]]) { [f, m] = zacni(2.6); f.fallBack = b; f.hp = 0; f.go('dead'); film('pad_' + jm, f, m, 200, () => { m.hp = m.maxHp; }); }
    { [f, m] = zacni(3); f.go('win'); film('vitez', f, m, 220, () => { f.state = 'win'; }); }
    }
    // odstrčení v těsném boji: pózy po klíčových snímcích, nohy a doznívání těla počítá webová hra sama. rz/ro/rh = levá zápěstí, osa palce a směr od středu dlaně k zápěstí
    const V = (...a) => new THREE.Vector3(...a), pz = (p, d, e) => { const Y = V(...d).normalize(), E = V(...e), X = E.addScaledVector(Y, -E.dot(Y)).normalize(), Z = V().crossVectors(X, Y); return { p: V(...p), q: new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(X, Y, Z)) }; };
    const klice = (f, m, jm, n, K, kazdy) => { const v = f.view, D = v.body, set = v.set, arm = D.arm; let i = -1, s = null; const T = K.map(k => k.t * 60);
      const S = () => { let j = 0; while (j < K.length - 2 && i > T[j + 1]) j++; const a = K[j], b = K[j + 1], q = Math.min(1, Math.max(0, (i - T[j]) / (T[j + 1] - T[j]))), e = b.ease === 'in' ? q * q * (3 - 2 * q) * .4 + q * q * .6 : b.ease === 'out' ? 1 - (1 - q) ** 2.4 : q * q * (3 - 2 * q); return [a, b, e]; }, li = (n, d = 0) => { const [a, b, e] = s; return (a[n] ?? d) + ((b[n] ?? d) - (a[n] ?? d)) * e; }, lv = n => { const [a, b, e] = s, A = a[n] || b[n], B = b[n] || a[n]; return V(...A).lerp(V(...B), e); };
      v.set = function (P, sh, M, dt) { if (i < 0) return set.call(this, P, sh, M, dt); s = S(); const [a, b, e] = s, g = a.z ? pz(...a.z) : P, h = b.z ? pz(...b.z) : P, c = { p: g.p.clone().lerp(h.p, e), q: g.q.clone().slerp(h.q, e) }; set.call(this, c, sh, { ...M, hip: li('hip'), twist: li('tw'), lean: li('ln'), roll: li('rl'), crouch: li('cr', .04), shift: li('sh'), step: li('st'), rush: li('st') > .3, w: 34, lead: b.lead || 1 }, dt); };
      D.arm = function (k, W, Y, pole, lo, open) { const u = i < 0 || k !== 1 ? 0 : li('vol'); if (u > .001) { const cep = s[0].cepel || s[1].cepel, wm = v.weapon.matrix, wq = v.weapon.quaternion; let cil, Yc, Mc; if (cep) { Yc = V(0, -1, 0).applyQuaternion(wq); Mc = V(-.15, -.45, 1).addScaledVector(Yc, -Yc.dot(V(-.15, -.45, 1))).normalize(); cil = V(0, .56, 0).applyMatrix4(wm).addScaledVector(Mc, Telo.ARMS[1].rw).addScaledVector(Yc, Telo.ARMS[1].rl); } else { cil = lv('rz'); Yc = lv('ro').normalize(); Mc = lv('rh'); } W.lerp(cil, u); const Yn = Y ? Y.clone().lerp(Yc, u) : Yc; Yn.normalize(); this.M[1].lerp(Mc.normalize(), u).normalize(); pole.lerp(V(-1, -.55, .25), u); return arm.call(this, k, W, Yn, pole, 0, open); } return arm.call(this, k, W, Y, pole, lo, open); };
      film(jm, f, m, n, () => { i++; kazdy && kazdy(i); f.state = 'idle'; drz(); m.pos.z = 1.6; }); v.set = set; D.arm = arm; };
    const G0 = { cr: .04, ln: -.05, tw: -.19, hip: -.09 };
        if (!JEN || JEN === 'odstrc') {
    { [f, m] = zacni(2.6); // levá dlaň do prsou, meč drží pravá stažený u ramene
      const dl = { ro: [1, .3, .1], rh: [.22, -.93, .3] };
      klice(f, m, 'odstrc_ruka', 60, [{ t: 0, ...G0 }, { t: .1, z: [[.29, -.19, -.17], [.4, .9, .16], [-.2, 0, -1]], vol: .85, rz: [-.17, 1.24, -.3], ...dl, tw: .24, hip: .1, ln: .03, cr: .09, sh: -.04 },
        { t: .2, ease: 'in', z: [[.33, -.22, -.08], [.46, .86, .22], [-.2, 0, -1]], vol: 1, rz: [-.02, 1.36, -.74], ...dl, tw: -.62, hip: -.34, ln: -.24, cr: .15, sh: .15, st: 1, lead: 1 },
        { t: .34, ease: 'out', z: [[.34, -.22, -.07], [.46, .86, .22], [-.2, 0, -1]], vol: 1, rz: [0, 1.36, -.77], ...dl, tw: -.7, hip: -.38, ln: -.25, cr: .15, sh: .16, st: .6, lead: 1 },
        { t: .55, z: [[.27, -.2, -.24], [.38, .9, 0], [-.3, 0, -1]], vol: .5, rz: [-.12, 1.2, -.46], ...dl, tw: -.3, hip: -.15, ln: -.09, cr: .08, sh: .05 }, { t: .72, ...G0 }, { t: 1.2, ...G0 }]); }
    { [f, m] = zacni(2.6); // levá přehmátne na čepel a meč napříč odtlačí soupeře jako břevno
      klice(f, m, 'odstrc_mec', 72, [{ t: 0, ...G0 }, { t: .19, z: [[.27, -.12, -.27], [-.985, .16, -.08], [0, .45, -1]], vol: 1, cepel: 1, tw: .12, hip: .05, ln: .04, cr: .12, sh: -.05 },
        { t: .3, ease: 'in', z: [[.27, -.03, -.6], [-.985, .16, -.03], [0, .2, -1]], vol: 1, cepel: 1, tw: -.1, hip: -.12, ln: -.28, cr: .15, sh: .17, st: 1, lead: 1 },
        { t: .42, ease: 'out', z: [[.27, -.02, -.62], [-.985, .16, -.03], [0, .2, -1]], vol: 1, cepel: 1, tw: -.12, hip: -.14, ln: -.29, cr: .15, sh: .18, st: .5, lead: 1 },
        { t: .62, z: [[.3, -.16, -.36], [-.3, .95, -.1], [-.2, 0, -1]], vol: .3, cepel: 1, tw: -.14, hip: -.1, ln: -.1, cr: .09, sh: .05 }, { t: .85, ...G0 }, { t: 1.3, ...G0 }]); }
    { [f, m] = zacni(2.6); f.guard = 'R'; // odstrčený zavrávorá dozadu
      klice(f, m, 'odstrcen', 60, [{ t: 0, ...G0 }, { t: .1, ease: 'out', z: [[.34, -.04, -.26], [.62, .74, .1], [-.2, .2, -1]], tw: .14, hip: -.12, ln: .3, rl: .05, cr: .09, sh: -.1, st: 1, lead: -1 },
        { t: .26, z: [[.36, -.1, -.3], [.6, .78, -.15], [-.2, .2, -1]], tw: .2, hip: -.05, ln: .2, rl: .04, cr: .13, sh: -.09, st: 1, lead: 1 }, { t: .46, z: [[.3, -.2, -.33], [.45, .88, -.2], [-.3, 0, -1]], tw: 0, hip: 0, ln: -.12, cr: .13, sh: .02 }, { t: .75, ...G0 }, { t: 1.2, ...G0 }], i => { if (!i) f.push.set(-Math.sin(f.yaw), 0, -Math.cos(f.yaw)).multiplyScalar(-6); }); }
    }
    if (!JEN || JEN === 'zaver') { // zakončení souboje: vítěz a poražený současně. Vítěz stojí na místě (k oběti ho dovede hra), poražený má posun i otočení v kořeni
      const landed = Final.landed; for (const [jm, z] of [['sek_R', 'R'], ['sek_L', 'L'], ['shora', 'U'], ['bod', 'D']]) {
        [f, m] = zacni(1.75); f.hp = 1; let lezi = 0, kopnul = 0, dopad = 0, vzdal = 0; Game.phase = 'final'; Final.landed = () => { Final.on.landS = Final.on.s; lezi ||= n; }; Final.plan = { v: f, by: m, z }; Final.cut(Game); const F = Final.on, A = F.A, V = F.V, oV = { x: V.pos.x, z: V.pos.z, yaw: V.yaw }, LA = [], LV = [], yV = []; let n = 0; if (F.spin) F.spin = -1;
        const kicked = A.resolveKick; A.resolveKick = () => { kopnul = n; kicked(); };
        for (; n < 260 && !(lezi && n > lezi + 36); n++) {
          LA.push(snimek(A, { x: A.pos.x, z: A.pos.z, yaw: A.yaw })); LV.push(snimek(V, oV)); yV.push(V.yaw - oV.yaw);
          if (NAHLED && n % +NAHLED === 0) { const C = Game.cam, u = A.yaw; C.position.set((A.pos.x + V.pos.x) / 2 + Math.cos(u) * 3.4, 1.4, (A.pos.z + V.pos.z) / 2 - Math.sin(u) * 3.4); C.fov = 44; C.aspect = 420 / 520; C.updateProjectionMatrix(); C.lookAt((A.pos.x + V.pos.x) / 2, .95, (A.pos.z + V.pos.z) / 2); C.updateMatrixWorld(); document.getElementById('hud').style.opacity = 0; kresli(); R.obr.push(['zaver_' + jm, n, 0, Game.r.domElement.toDataURL('image/jpeg', .85)]); }
          F.fast = true; F.landS = undefined; NOW += 0; Final.frame(Game, 1 / 60 / 3.5); if (F.hitS !== undefined && !dopad) { dopad = n; vzdal = A.dist(V); } if (F.cheer) F.cheer = false; }
        const u = { dopad: dopad / 60, kop: kopnul / 60, lezi: lezi / 60, vzdal }; R.zaznam[`zaver_${jm}_vitez`] = { fps: 60, stavy: [[0, 'zaver']], snimky: LA, udalosti: u }; R.zaznam[`zaver_${jm}_obet`] = { fps: 60, stavy: [[0, 'zaver']], snimky: LV, yaw: yV, udalosti: u }; Final.stop(Game); }
      Final.landed = landed; }
    return R;
  }, [JEN, NAHLED]);
  for (const [jm, i, u, d] of out.obr) fs.writeFileSync(`${process.env.KAM || '.'}/n_${jm}_${u > 2 ? 'b' : 'a'}_${String(i).padStart(3, 0)}.jpg`, Buffer.from(d.split(',')[1], 'base64')); delete out.obr;
  for (const [k, v] of Object.entries(out.zaznam)) { const s = v.snimky, z = s[s.length - 1]; console.log(k.padEnd(20), v.udalosti ? JSON.stringify(v.udalosti) : '', s.length, 'posun', z[0], z[1], z[2], 'nan', s.some(r => r.some(x => x === null || Number.isNaN(x))), JSON.stringify(v.stavy)); }
  if (JEN) { const st = JSON.parse(fs.readFileSync(__dirname + '/zaznam.json')); for (const k in out.zaznam) if (k.startsWith(JEN)) st.zaznam[k] = out.zaznam[k]; out.zaznam = st.zaznam; }
  fs.writeFileSync(__dirname + '/zaznam.json', JSON.stringify(out)); console.log(fs.statSync(__dirname + '/zaznam.json').size, 'chyb', p.errs.length); await b.close();
})();
