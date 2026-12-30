// Nahraje pohyby rytíře s dlouhým mečem z webové hry: polohy a natočení kostí v prostoru postavy. POMOCNIK=cesta/t.js node nahraj.js (t.js otevře webovou hru v prohlížeči bez okna)
const fs = require('fs');
(async () => {
  const { b, p } = await require(process.env.POMOCNIK || './t').open({ viewport: { width: 320, height: 240 } });
  const out = await p.evaluate(() => {
    Game.loop = () => {}; Game.draw = () => {}; let S = 12345; Math.random = () => (S = (S * 16807) % 2147483647) / 2147483647;
    const KO = ['panev', 'bricho', 'hrud', 'krk', 'hlava', 'klicR', 'pazeR', 'loketR', 'rukaR', 'klicL', 'pazeL', 'loketL', 'rukaL', 'stehR', 'lytR', 'nohaR', 'spicR', 'stehL', 'lytL', 'nohaL', 'spicL'];
    const R = { kosti: KO, klid: Object.fromEntries(KO.map(k => [k, RYTIRI.klid[k]])), jilec: RYTIRI.jilec, zaznam: {} };
    const zacni = (d = 2.15) => { save.weapon = 'dlouhy'; save.armor = 2; Game.start('turnaj', 8); for (let i = 0; i < 125; i++) Game.frame(1 / 60); Game.ais = []; const f = Game.foes[0], m = Game.me; f.spec.inf = m.spec.inf = 1; m.pos.set(0, 0, d / 2); f.pos.set(0, 0, -d / 2); m.yaw = 0; f.yaw = Math.PI; f.vel.set(0, 0, 0); f.want.set(0, 0, 0); f.guard = 'R'; for (let i = 0; i < 90; i++) krok(); return [f, m]; };
    const krok = each => { each && each(); Game.stop = 0; Game.slowT = 0; Game.frame(1 / 60); };
    const snimek = (f, o) => { const B = f.view.body.b, r = f.view.root, r4 = v => Math.round(v * 1e4) / 1e4, s = Math.sin(o.yaw), c = Math.cos(o.yaw), dx = f.pos.x - o.x, dz = f.pos.z - o.z; return [r4(dx * c - dz * s), r4(dx * s + dz * c), r4(r.position.y), ...KO.flatMap(k => { const a = B[k].position, q = B[k].quaternion; return [r4(a.x), r4(a.y), r4(a.z), r4(q.x), r4(q.y), r4(q.z), r4(q.w)]; })]; };
    const film = (jm, f, m, n, each, extra = {}) => { const o = { x: f.pos.x, z: f.pos.z, yaw: f.yaw }, L = [], st = []; for (let i = 0; i < n; i++) { L.push(snimek(f, o)); st.push(f.state); krok(each); } const zm = []; st.forEach((s, i) => { if (!i || st[i - 1] !== s) zm.push([i, s]); }); R.zaznam[jm] = { fps: 60, stavy: zm, snimky: L, ...extra }; };
    let f, m; const drz = () => { m.pos.set(0, 0, 1.1); m.hp = m.maxHp; m.state = 'idle'; f.hp = f.maxHp; };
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
    return R;
  });
  for (const [k, v] of Object.entries(out.zaznam)) { const s = v.snimky, z = s[s.length - 1]; console.log(k.padEnd(14), s.length, 'posun', z[0], z[1], z[2], 'nan', s.some(r => r.some(x => x === null || Number.isNaN(x))), JSON.stringify(v.stavy)); }
  fs.writeFileSync(__dirname + '/zaznam.json', JSON.stringify(out)); console.log(fs.statSync(__dirname + '/zaznam.json').size, 'chyb', p.errs.length); await b.close();
})();
