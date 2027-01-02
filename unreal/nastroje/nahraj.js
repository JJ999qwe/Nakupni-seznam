// Nahraje pohyby rytíře s dlouhým mečem z webové hry: polohy a natočení kostí v prostoru postavy. POMOCNIK=cesta/t.js node nahraj.js [sek,silny,parada,odstrc,zaver] (t.js otevře webovou hru v prohlížeči bez okna)
const fs = require('fs');
(async () => {
  const { b, p } = await require(process.env.POMOCNIK || './t').open({ viewport: { width: 320, height: 240 } }), JEN = process.argv[2] || '', NAHLED = process.env.NAHLED; if (NAHLED) await p.setViewportSize({ width: 420, height: 520 });
  const out = await p.evaluate(([JEN, NAHLED]) => {
    const ma = k => !JEN || JEN.split(',').includes(k), kresli = Game.draw.bind(Game); Game.loop = () => {}; Game.draw = () => {}; let S = 12345; Math.random = () => (S = (S * 16807) % 2147483647) / 2147483647;
    const KO = ['panev', 'bricho', 'hrud', 'krk', 'hlava', 'klicR', 'pazeR', 'loketR', 'rukaR', 'klicL', 'pazeL', 'loketL', 'rukaL', 'stehR', 'lytR', 'nohaR', 'spicR', 'stehL', 'lytL', 'nohaL', 'spicL'];
    const R = { kosti: KO, klid: Object.fromEntries(KO.map(k => [k, RYTIRI.klid[k]])), jilec: RYTIRI.jilec, zaznam: {}, obr: [] };
    const zacni = (d = 2.15) => { save.weapon = 'dlouhy'; save.armor = 2; Game.start('turnaj', 8); for (let i = 0; i < 125; i++) Game.frame(1 / 60); Game.ais = []; const f = Game.foes[0], m = Game.me; f.spec.inf = m.spec.inf = 1; m.pos.set(0, 0, d / 2); f.pos.set(0, 0, -d / 2); m.yaw = 0; f.yaw = Math.PI; f.vel.set(0, 0, 0); f.want.set(0, 0, 0); f.guard = 'R'; for (let i = 0; i < 90; i++) krok(); return [f, m]; };
    const krok = each => { each && each(); Game.stop = 0; Game.slowT = 0; Game.frame(1 / 60); };
    const snimek = (f, o) => { const B = f.view.body.b, r = f.view.root, r4 = v => Math.round(v * 1e4) / 1e4, s = Math.sin(o.yaw), c = Math.cos(o.yaw), dx = f.pos.x - o.x, dz = f.pos.z - o.z; return [r4(dx * c - dz * s), r4(dx * s + dz * c), r4(r.position.y), ...KO.flatMap(k => { const a = B[k].position, q = B[k].quaternion; return [r4(a.x), r4(a.y), r4(a.z), r4(q.x), r4(q.y), r4(q.z), r4(q.w)]; })]; };
    const film = (jm, f, m, n, each, extra = {}) => { const o = { x: f.pos.x, z: f.pos.z, yaw: f.yaw }, L = [], st = []; for (let i = 0; i < n; i++) { L.push(snimek(f, o)); st.push(f.state); if (NAHLED && i % +NAHLED === 0 && i < 100) for (const u of [1.35, 2.75]) { const C = Game.cam; m.view.root.visible = Game.caster.visible = false; document.getElementById('hud').style.opacity = 0; C.position.set(f.pos.x - Math.sin(f.yaw + u) * 2.6, 1.35, f.pos.z - Math.cos(f.yaw + u) * 2.6); C.fov = 42; C.aspect = 420 / 520; C.updateProjectionMatrix(); C.lookAt(f.pos.x, 1.05, f.pos.z); C.updateMatrixWorld(); kresli(); R.obr.push([jm, i, u, Game.r.domElement.toDataURL('image/jpeg', .85)]); } krok(each); } const zm = []; st.forEach((s, i) => { if (!i || st[i - 1] !== s) zm.push([i, s]); }); R.zaznam[jm] = { fps: 60, stavy: zm, snimky: L, ...extra }; };
    let f, m; const drz = () => { m.pos.set(0, 0, 1.1); m.hp = m.maxHp; m.state = 'idle'; f.hp = f.maxHp; };
    if (!JEN) {
    [f, m] = zacni(3.2); film('klid', f, m, 330, () => { f.hp = f.maxHp; });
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
    const klice = (f, m, jm, n, K, kazdy, predem = 0, hl = false) => { const v = f.view, D = v.body, set = v.set, arm = D.arm; let i = -1, s = null; const T = K.map(k => k.t * 60);
      const S = () => { let j = 0; while (j < K.length - 2 && i > T[j + 1]) j++; const a = K[j], b = K[j + 1], q = Math.min(1, Math.max(0, (i - T[j]) / (T[j + 1] - T[j]))), e = b.ease === 'in' ? q * q * (3 - 2 * q) * .4 + q * q * .6 : b.ease === 'out' ? 1 - (1 - q) ** 2.4 : q * q * (3 - 2 * q); return [a, b, e]; }, li = (n, d = 0) => { const [a, b, e] = s; return (a[n] ?? d) + ((b[n] ?? d) - (a[n] ?? d)) * e; }, lv = n => { const [a, b, e] = s, A = a[n] || b[n], B = b[n] || a[n]; return V(...A).lerp(V(...B), e); };
      v.set = function (P, sh, M, dt) { if (i < 0) return set.call(this, P, sh, M, dt); s = S(); const [a, b, e] = s, g = a.z ? pz(...a.z) : P, h = b.z ? pz(...b.z) : P, c = { p: g.p.clone().lerp(h.p, e), q: g.q.clone().slerp(h.q, e) }; set.call(this, c, sh, { ...M, hip: li('hip'), twist: li('tw'), lean: li('ln'), roll: li('rl'), crouch: li('cr', .04), shift: li('sh'), step: li('st'), rush: li('st') > .3, w: 34, lead: b.lead || 1 }, dt); };
      D.arm = function (k, W, Y, pole, lo, open) { const u = i < 0 || k !== 1 || hl ? 0 : li('vol'); if (u > .001) { const cep = s[0].cepel || s[1].cepel, wm = v.weapon.matrix, wq = v.weapon.quaternion; let cil, Yc, Mc; if (cep) { Yc = V(0, -1, 0).applyQuaternion(wq); Mc = V(-.15, -.45, 1).addScaledVector(Yc, -Yc.dot(V(-.15, -.45, 1))).normalize(); cil = V(0, .56, 0).applyMatrix4(wm).addScaledVector(Mc, Telo.ARMS[1].rw).addScaledVector(Yc, Telo.ARMS[1].rl); } else { cil = lv('rz'); Yc = lv('ro').normalize(); Mc = lv('rh'); } W.lerp(cil, u); const Yn = Y ? Y.clone().lerp(Yc, u) : Yc; Yn.normalize(); this.M[1].lerp(Mc.normalize(), u).normalize(); pole.lerp(V(-1, -.55, .25), u); return arm.call(this, k, W, Yn, pole, 0, open); } return arm.call(this, k, W, Y, pole, lo, open); };
      if (hl) { // plynulý pohyb přes klíče bez zastavování: kubické křivky s monotónními tečnami, zvlášť pro polohu, čepel, ostří i tělo
        const krivka = vals => { const n = vals.length, h = [], dl = [], tg = []; for (let j = 0; j < n - 1; j++) { h.push(T[j + 1] - T[j]); dl.push((vals[j + 1] - vals[j]) / h[j]); } for (let j = 0; j < n; j++) tg.push(!j ? 0 : j === n - 1 ? 0 : dl[j - 1] * dl[j] <= 0 ? 0 : 3 * (h[j - 1] + h[j]) / ((2 * h[j] + h[j - 1]) / dl[j - 1] + (h[j] + 2 * h[j - 1]) / dl[j]));
          return t => { let j = 0; while (j < n - 2 && t > T[j + 1]) j++; const u = Math.min(1, Math.max(0, (t - T[j]) / h[j])), u2 = u * u, u3 = u2 * u; return (2 * u3 - 3 * u2 + 1) * vals[j] + (u3 - 2 * u2 + u) * h[j] * tg[j] + (3 * u2 - 2 * u3) * vals[j + 1] + (u3 - u2) * h[j] * tg[j + 1]; }; };
        // části těla nejdou naráz: boky vedou, předklon a kolena doznívají (o = posun ve snímcích)
        const C = {}, cis = (n, d = 0, o = 0) => (C[n] ||= krivka(K.map(k => k[n] ?? d)))(Math.max(0, i + o * (K.zpozd || 0))), vek = (a, n) => [0, 1, 2].map(x => (C[a + x] ||= krivka(K.map(k => n(k)[x])))(i)), jed = a => { const l = Math.hypot(...a); return a.map(x => x / l); };
        v.set = function (P, sh, M, dt) { if (i < 0) return set.call(this, P, sh, M, dt); let j = 0; while (j < K.length - 2 && i > T[j + 1]) j++; const b = K[j + 1];
          set.call(this, pz(vek('p', k => k.z[0]), vek('d', k => jed(k.z[1])), vek('e', k => jed(k.z[2]))), sh, { ...M, hip: cis('hip', 0, 1.5), twist: cis('tw', 0, -.5), lean: cis('ln', 0, -2), roll: cis('rl', 0, -2), crouch: cis('cr', .04, -2.5), shift: cis('sh'), step: cis('st'), rush: !!b.rush, w: 30, lead: b.lead || 1 }, dt); }; }
      if (predem) { i = 0; for (let j = 0; j < predem; j++) krok(() => { f.state = 'idle'; drz(); m.pos.z = 1.6; }); i = -1; }
      film(jm, f, m, n, () => { i++; kazdy && kazdy(i); f.state = 'idle'; drz(); m.pos.z = 1.6; }); v.set = set; D.arm = arm; };
    // poloha meče (levý/pravý, výš, dopředu), směr čepele, směr ostří; bp a bk = tělo při přípravě a při dotyku
    const PARADY = {
      R: { pred: [[.12, -.32, -.36], [.08, .97, -.2], [-.2, 0, -1]], styk: [[-.27, -.33, -.5], [-.24, .93, -.28], [-1, 0, -.45]], uhnul: [[-.2, -.24, -.36], [-.02, .98, -.16], [-1, 0, -.35]], odraz: [[-.36, -.2, -.56], [-.5, .8, -.36], [-1, -.3, -.3]], bp: { cr: .13, ln: -.03, tw: -.2, hip: -.12, sh: -.02 }, bk: { cr: .13, ln: -.15, tw: .34, hip: .16, sh: .05 }, lead: -1 },
      L: { pred: [[-.02, -.32, -.36], [-.16, .96, -.2], [.5, 0, -1]], styk: [[.3, -.32, -.5], [.22, .94, -.26], [1, 0, -.4]], uhnul: [[.25, -.24, -.36], [.04, .98, -.16], [1, 0, -.35]], odraz: [[.38, -.2, -.56], [.48, .82, -.34], [1, -.3, -.3]], bp: { cr: .13, ln: -.03, tw: .16, hip: .1, sh: -.02 }, bk: { cr: .13, ln: -.14, tw: -.34, hip: -.18, sh: .05 }, lead: 1 },
      U: { pred: [[.18, -.16, -.36], [-.6, .74, -.3], [.1, .5, -1]], styk: [[.35, .36, -.47], [-.95, .24, -.18], [0, .95, -.4]], uhnul: [[.27, .22, -.34], [-.95, .16, -.12], [0, .95, -.4]], odraz: [[.35, .34, -.54], [-.8, .42, -.46], [.2, .8, -.6]], bp: { cr: .2, ln: -.02, tw: -.08, hip: -.05, sh: -.02 }, bk: { cr: .04, ln: -.04, tw: -.1, hip: -.08, sh: .04 }, lead: 1 },
      D: { pred: [[.24, -.3, -.36], [.16, .95, -.26], [-.3, 0, -1]], styk: [[-.1, -.42, -.5], [-.24, .92, -.33], [-1, 0, -.3]], uhnul: [[-.18, -.4, -.42], [-.26, .94, -.24], [-1, 0, -.3]], odraz: [[-.32, -.36, -.5], [-.44, .84, -.36], [-1, -.2, -.2]], bp: { cr: .1, ln: -.04, tw: -.26, hip: -.16, sh: -.02 }, bk: { cr: .13, ln: -.12, tw: .3, hip: .14, sh: .02 }, lead: -1 } };
    const G0 = { cr: .04, ln: -.05, tw: -.19, hip: -.09 };
    if (ma('parada')) { // kryt: z vyčkávání (kryt_S) jde meč v čase KD do soupeřovy rány; parada = ránu utlumí, vykryt = odrazí ji stranou. Klíč = směr soupeřovy rány
      const S0 = { z: [[.1, -.3, -.4], [-.06, .95, -.3], [.35, 0, -1]], cr: .1, ln: -.06, tw: -.06, hip: -.05 }, KD = .3, PAR = PARADY;
      [f, m] = zacni(2.6); klice(f, m, 'kryt_S', 80, [{ t: 0, ...S0 }, { t: 5, ...S0 }], null, 50);
      for (const z of 'RLUD') { const q = PAR[z], mix = (a, b, k) => a.map((c, i) => c.map((x, j) => x + (b[i][j] - x) * k));
        const zac = [{ t: 0, ...S0 }, { t: .13, z: q.pred, ...q.bp }, { t: KD, ease: 'in', z: q.styk, ...q.bk, st: .8, lead: q.lead }];
        [f, m] = zacni(2.6); klice(f, m, 'parada_' + z, 76, [...zac, { t: KD + .1, ease: 'out', z: q.uhnul, ...q.bk, cr: q.bk.cr + .05, sh: -.05, ln: q.bk.ln + .07 }, { t: KD + .28, z: mix(q.uhnul, S0.z, .45), cr: .12, ln: -.04, tw: q.bk.tw * .4, hip: q.bk.hip * .4, sh: -.03 }, { t: KD + .6, ...S0 }, { t: 5, ...S0 }], null, 50);
        [f, m] = zacni(2.6); klice(f, m, 'vykryt_' + z, 76, [...zac, { t: KD + .14, ease: 'out', z: q.odraz, ...q.bk, tw: q.bk.tw * 1.5, hip: q.bk.hip * 1.3, cr: .08, ln: -.1, sh: .06 }, { t: KD + .3, z: mix(q.odraz, S0.z, .4), cr: .07, ln: -.08, tw: q.bk.tw * .5, hip: q.bk.hip * .5, sh: .02 }, { t: KD + .62, ...S0, ...G0 }, { t: 5, ...S0, ...G0 }], null, 50); }
    }
        // Střehy a seky podle německé školy dlouhého meče (Liechtenauer): R = vom Tag na pravém rameni, L = na levém, U = vom Tag nad hlavou, D = Pflug (pluh, hrot na soupeře).
    // Zásady: nejdřív jdou ruce a čepel, tělo a krok za nimi; noha na straně seku vykročí a dopadne zároveň s ranou; rána projde prodloužením (Langort) a dojede do protějšího střehu.
    const STREHY = {
      R: { z: [[.2, -.13, -.21], [.2, .95, .24], [-.15, .2, -1]], tw: -.42, hip: -.24, ln: -.02, cr: .085, sh: -.02 },
      L: { z: [[-.15, -.14, -.24], [-.24, .94, .2], [.25, .2, -1]], tw: .24, hip: .06, ln: -.02, cr: .085, sh: -.01 },
      U: { z: [[.06, .33, -.27], [.06, .74, .67], [0, .7, -.7]], tw: -.16, hip: -.1, ln: .01, cr: .07, sh: 0 },
      D: { z: [[.2, -.45, -.2], [-.13, .42, -.9], [0, -.9, -.42]], tw: -.44, hip: -.26, ln: -.05, cr: .115, sh: -.01 } };
    const SEKY = { // nápřah (hluboký pro silnou ránu), rozjezd čepele, prodloužení při dopadu, dojezd, návrat
      R: { nap: [[.29, -.02, -.1], [.42, .78, .5], [-.05, .5, -1]], hl: [[.36, .04, 0], [.62, .55, .68], [.1, .7, -.8]], roz: [[.22, .05, -.4], [.3, .82, -.38], [-.55, -.45, -.9]], styk: [[.13, -.07, -.62], [.13, .12, -1], [-.8, -.6, 0]], doj: [[-.16, -.36, -.47], [-.62, -.35, -.7], [-.7, -.5, .6]], kon: [[-.24, -.47, -.3], [-.55, -.5, -.66], [-.7, -.4, .8]], zpet: [[-.06, -.36, -.35], [-.2, .62, -.68], [.1, -.7, -.7]], tn: -.66, ts: .3, tk: .5, lead: -1 },
      L: { nap: [[-.22, -.05, -.16], [-.46, .78, .42], [.05, .5, -1]], hl: [[-.28, 0, -.1], [-.66, .55, .5], [-.1, .7, -.8]], roz: [[-.17, .04, -.42], [-.3, .84, -.36], [.55, -.45, -.9]], styk: [[-.09, -.07, -.62], [-.16, .12, -1], [.8, -.6, 0]], doj: [[.24, -.35, -.46], [.62, -.35, -.7], [.7, -.5, .6]], kon: [[.3, -.45, -.3], [.55, -.5, -.66], [.7, -.4, .8]], zpet: [[.16, -.36, -.35], [.18, .62, -.68], [0, -.7, -.7]], tn: .5, ts: -.3, tk: -.52, lead: 1 },
      U: { nap: [[.07, .39, -.2], [.07, .42, .9], [0, .9, -.4]], hl: [[.07, .41, -.17], [.07, .2, .98], [0, .98, -.2]], roz: [[.05, .3, -.42], [.03, .97, -.05], [0, .05, -1]], styk: [[.02, -.06, -.62], [-.02, .22, -1], [0, -1, -.2]], doj: [[0, -.38, -.5], [-.04, -.42, -.9], [0, -.9, .42]], kon: [[0, -.5, -.36], [-.05, -.55, -.83], [0, -.83, .55]], zpet: [[.08, -.4, -.32], [-.05, .5, -.86], [0, -.86, -.5]], tn: -.3, ts: .06, tk: .14, lead: -1 },
      D: { nap: [[.25, -.38, -.08], [-.13, .3, -.95], [0, -.95, -.3]], hl: [[.28, -.34, 0], [-.13, .24, -.96], [0, -.96, -.24]], roz: [[.16, -.26, -.42], [-.09, .2, -.98], [-.2, -.95, -.2]], styk: [[.08, -.08, -.78], [.01, .1, -1], [-.3, -1, -.1]], doj: [[.03, -.1, -.74], [-.02, .1, -1], [-.3, -1, -.1]], kon: [[.08, -.24, -.5], [-.06, .2, -.98], [-.1, -1, -.2]], zpet: [[.15, -.38, -.32], [-.1, .36, -.93], [0, -.93, -.36]], tn: -.62, ts: .2, tk: .24, lead: -1 } };
    // stání ve střehu žije: váha se přelévá z nohy na nohu, hrot opisuje malý oblouk a ruce se nadechují; každý střeh jinak, aby dva bojovníci nedýchali stejně
    const zivy = (g, z) => { const f = { R: 0, L: 1.7, U: 3.1, D: 4.4 }[z], L = [], T = 4 /* délka smyčky, viz prevod.py */, w = 2 * Math.PI / T, mi = z === 'D' ? 1.3 : 1; // jen celé násobky smyčky, konec pak navazuje
      for (let t = 0; t <= 5.6; t += .1) { const a = Math.sin(w * t + f), b = Math.sin(2 * w * t + f * 1.9 + .6), c = Math.sin(3 * w * t + f * 2.7), [p, d, e] = g.z;
        L.push({ t, z: [[p[0] + (.007 * a + .003 * c) * mi, p[1] + .006 * b + .002 * c, p[2] + .009 * a * mi + .003 * b], [d[0] + (.035 * a + .016 * c) * mi, d[1] + .012 * b, d[2] + (.03 * b + .014 * a) * mi], e], tw: g.tw + .035 * a + .01 * c, hip: g.hip + .045 * Math.sin(w * t + f + .5), ln: g.ln + .012 * b, rl: .016 * Math.sin(w * t + f + .3), cr: g.cr + .012 * b + .006 * a, sh: g.sh + .022 * Math.sin(w * t + f + .8), st: 0 }); } return L; };
    if (ma('streh')) for (const z of 'RLUD') { const g = STREHY[z]; [f, m] = zacni(2.6); klice(f, m, 'streh_' + z, 330, zivy(g, z), null, 50, true); }
    // Silné rány podle Joachima Meyera (1570): z boku ze střehu Zornhut (jílec u ramene, čepel visí za záda), bod z pravého Ochs (jílec u spánku, hrot na tvář soupeře)
    const SILNE = {
      R: { hl: [[.3, 0, -.05], [.42, -.2, .88], [.1, .97, .2]] }, L: { hl: [[-.25, -.01, -.1], [-.46, -.16, .87], [-.1, .97, .2]] }, U: {},
      D: { nap: [[.24, .08, -.1], [-.16, -.02, -.98], [1, .15, 0]], hl: [[.27, .1, 0], [-.17, -.06, -.98], [1, .15, 0]], roz: [[.17, .03, -.44], [-.1, -.02, -.99], [1, 0, 0]], styk: [[.08, -.08, -.78], [.01, .1, -1], [1, -.1, 0]], doj: [[.03, -.1, -.74], [-.02, .1, -1], [1, -.3, 0]], kon: [[.08, -.24, -.5], [-.06, .2, -.98], [.6, -.8, 0]] } };
    // Meyer: rána nekončí zastavením, její konec je začátek další. MEZI[odkud][kam] = poloha mezi dolním střehem (Wechsel), kde skončila minulá rána, a nápřahem příští:
    // na druhou stranu obloukem přes zem dozadu (Wechselhau), na stejnou stranu kruhem přes hlavu (Umbschlagen), shora přes visící hrot (Hangetort)
    const MEZI = {
      R: { R: [[-.02, .3, -.34], [-.75, -.25, .35]], L: [[-.25, -.27, -.28], [-.68, -.12, .42]], U: [[-.08, .12, -.38], [-.72, .05, .2]], D: [[-.02, -.42, -.3], [-.3, .15, -.93]] },
      L: { R: [[.29, -.27, -.25], [.68, -.12, .42]], L: [[.06, .3, -.34], [.75, -.25, .35]], U: [[.2, .12, -.38], [.72, .05, .2]], D: [[.28, -.38, -.22], [.2, .1, -.95]] },
      U: { R: [[.22, -.3, -.3], [.66, -.05, .1]], L: [[-.18, -.3, -.32], [-.66, -.05, .1]], U: [[.24, -.06, -.34], [.62, .35, .15]], D: [[.14, -.42, -.28], [0, .1, -.99]] },
      D: { R: [[.22, -.2, -.3], [.3, .88, -.2]], L: [[-.12, -.2, -.32], [-.34, .88, -.2]], U: [[.1, .1, -.4], [.05, .95, -.2]], D: [[.16, -.3, -.28], [-.05, .2, -.98]] } };
    const ostri = (a, b, d) => { const D1 = V(...d).normalize(), p = ([, d0, e0]) => { const d1 = V(...d0).normalize(), e1 = V(...e0); e1.addScaledVector(d1, -e1.dot(d1)).normalize(); return e1.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(d1, D1)); }, x = p(a), y = p(b), s = x.clone().add(y); return (s.length() > .35 ? s : y).normalize().toArray(); };  // natočení ostří mezi dvěma polohami nejkratší cestou
    // změna střehu: obě ruce zůstávají na jílci a meč jde obloukem před tělem (shora do pluhu přes prodloužení, Langort)
    const KUDY = { RL: [[.02, -.17, -.36], [0, .99, -.12]], RU: [[.14, .09, -.33], [.13, .96, .1]], LU: [[-.05, .09, -.33], [-.11, .96, .1]], RD: [[.24, -.3, -.3], [.08, .85, -.5]], LD: [[.05, -.32, -.34], [-.06, .85, -.5]], UD: [[.1, -.02, -.46], [0, .6, -.8]] };
    if (ma('zm')) for (const a of 'RLUD') for (const z of 'RLUD') if (a !== z) { const A = STREHY[a], B = STREHY[z], k = KUDY[a + z] || KUDY[z + a], pr = n => (A[n] + B[n]) / 2;
      const K = [{ t: 0, ...A }, { t: .2, z: [...k, ostri(A.z, B.z, k[1])], tw: pr('tw'), hip: pr('hip') + (B.hip - A.hip) * .25, ln: pr('ln') - .03, cr: pr('cr') + .03, sh: .02 }, { t: .44, ...B }, { t: 9, ...B }]; K.zpozd = 1; [f, m] = zacni(2.6); klice(f, m, `zm_${a}_${z}`, 44, K, null, 50, true); }
    const sek = (jm, z, tezky, po) => { const g = STREHY[z], q = { ...SEKY[z], ...(tezky ? SILNE[z] : {}) }, D = z === 'D', N = tezky ? 1.095 : .56, H = N + .19 /* dopad; čepel krytu potká o kousek dřív, než se úplně natáhne */, n0 = { ln: .03, cr: .12, sh: -.07, tw: q.tn * (tezky ? 1.15 : 1), hip: q.tn * (tezky ? .75 : .6) }; // N = vyrazí, H = dopad
      const o = po && SEKY[po], mz = po && MEZI[po][z];
      const K = [po ? { t: 0, z: o.kon, tw: o.tk, hip: o.tk * .6, ln: -.13, cr: .15, sh: .06 } : { t: 0, ...g }, ...(po ? [{ t: .24, z: [...mz, ostri(o.kon, q.nap, mz[1])], tw: o.tk * .3 + q.tn * .4, hip: q.tn * .4, ln: -.06, cr: .13, sh: .02 }, { t: N - .1, z: q.nap, ...n0 }] : tezky ? [{ t: .5, z: q.nap, ...n0, tw: q.tn }, { t: N - (z === 'U' ? .12 : .17), z: q.hl, ...n0 }] : [{ t: N - .14, z: q.nap, ...n0 }]),
        { t: N + .03, z: q.roz, tw: q.tn * .35, hip: q.ts * .3, ln: -.08, cr: .13, sh: .02, st: .5, lead: q.lead, rush: 1 }, { t: H + (D ? .03 : .022), z: q.styk, tw: q.ts, hip: q.ts * .9, ln: D ? -.2 : -.17, cr: .15, sh: .1, st: 1, lead: q.lead, rush: 1 },
        { t: H + .11, z: q.doj, tw: q.tk, hip: q.tk * .8, ln: D ? -.2 : -.19, cr: .16, sh: .1, st: 1, lead: q.lead, rush: 1 }, { t: H + .27, z: q.kon, tw: q.tk, hip: q.tk * .6, ln: -.13, cr: .15, sh: .06, st: .8, lead: q.lead }, { t: H + .62, z: q.zpet, tw: g.tw * .3, hip: g.hip * .3, ln: -.06, cr: .1, sh: .02, st: 0, lead: 1 }, { t: H + 1.0, ...g }, { t: 9, ...g }];
      K.zpozd = 1; [f, m] = zacni(3.1); const z0 = f.pos.z, od = .3 * H; klice(f, m, jm, tezky ? 156 : 124, K, i => { const u = Math.min(1, Math.max(0, (i / 60 - od) / (H - od))); f.pos.z = z0 + .5 * u * u * (3 - 2 * u); m.pos.z = 3; }, 50, true); };
    if (ma('sek')) for (const z of 'RLUD') sek('sek_' + z, z, false);
    if (ma('nav')) for (const a of 'RLUD') for (const z of 'RLUD') sek('nav_' + a + '_' + z, z, false, a);
    if (ma('silny')) for (const z of 'RLUD') sek('silny_' + z, z, true);
    if (ma('odstrc')) {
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
    if (ma('zaver')) { // zakončení souboje: vítěz a poražený současně. Vítěz stojí na místě (k oběti ho dovede hra), poražený má posun i otočení v kořeni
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
  if (JEN) { const st = JSON.parse(fs.readFileSync(__dirname + '/zaznam.json')); for (const k in out.zaznam) if (JEN.split(',').some(j => k.startsWith(j) || j === 'parada' && /^(vykryt|kryt_S)/.test(k))) st.zaznam[k] = out.zaznam[k]; out.zaznam = st.zaznam; }
  fs.writeFileSync(__dirname + '/zaznam.json', JSON.stringify(out)); console.log(fs.statSync(__dirname + '/zaznam.json').size, 'chyb', p.errs.length); await b.close();
})();
