"""Převede milánskou zbroj vymodelovanou nad webovou hrou na kostru rytíře Knight 2 a uloží ji jako FBX pro Unreal.

python3 zbroj_milan.py milan.json ../zbroj     vyrobí SK_Milan_telo.fbx, SK_Milan_prilba.fbx a textury
NAHLED=slozka                                  navíc vykreslí zkušební obrázky (klid a pár snímků z pohyby.json)
milan.json vyveze zbroj_navrhy.js (Studio.make('milan')). Míry rytíře jsou v MIRY, pocházejí z rozmery.py.
"""
import base64, csv, json, os, sys
import numpy as np

D = os.path.dirname(os.path.abspath(__file__))
# sirka/hloubka = zvětšení trupu kolem osy, koncetiny = tloušťka paží a nohou, prilba = zvětšení, hlava = kam v hlavě Unrealu patří střed očí
MIRY = dict(sirka=1.08, hloubka=1.08, koncetiny=1.06, prilba=1.06, oci=(0., 9.5, 180.5), osa_y=-.5)
if os.path.exists(D + "/zbroj_miry.json"):
    MIRY.update(json.load(open(D + "/zbroj_miry.json")))
M = np.array([[-1., 0, 0], [0, 0, -1], [0, 1, 0]])                       # web (x vpravo, y nahoru, -z vpřed) -> Unreal (+y vpřed, z nahoru)
nrm = lambda v: v / np.maximum(1e-9, np.linalg.norm(v, axis=-1, keepdims=True))


def mat(q):
    x, y, z, w = nrm(np.asarray(q, float))
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])


KOSTI, RODIC, P0, M0 = [], {}, {}, {}
for r in csv.reader(open(D + "/klid.csv")):
    KOSTI.append(r[0]); RODIC[r[0]] = r[1]; P0[r[0]] = np.array(list(map(float, r[2:5]))); M0[r[0]] = mat(list(map(float, r[5:9])))


def ram(y, x):
    y = nrm(y); x = nrm(x - y * (x @ y)); return np.stack([x, y, np.cross(x, y)], 1)


def zobrazeni(klid):
    """pro každou kost webové postavy afinní zobrazení (A, b): bod v klidu webu (cm, osy Unrealu) -> bod v klidu rytíře"""
    W = {k: M @ np.array(v) * 100 for k, v in klid.items()}
    Z = {}
    # trup: svisle po úsecích mezi klouby, do stran kolem osy páteře
    vy = sorted([(W["spicR"][2], P0["ball_r"][2]), (W["stehR"][2], P0["thigh_r"][2]), (W["pazeR"][2], P0["upperarm_r"][2]), (W["krk"][2] + 4, P0["neck_01"][2] + 4)])
    s, h, osa = MIRY["sirka"], MIRY["hloubka"], W["panev"][1]

    def trup(p):
        q = p.copy(); q[:, 0] *= s; q[:, 1] = (p[:, 1] - osa) * h + P0["pelvis"][1] * .35 + MIRY["osa_y"]
        a, b = zip(*vy); q[:, 2] = np.interp(p[:, 2], a, b) + np.minimum(0, p[:, 2] - a[0]) + np.maximum(0, p[:, 2] - a[-1]); return q
    for k in klid:
        if k in ("panev", "bricho", "hrud", "krk") or k.startswith(("suk", "tas", "klic")):
            Z[k] = trup
    kk = MIRY["koncetiny"]

    def usek(w0, w1, u0, u1, wn, un, tl):
        R0, R1 = ram(w1 - w0, wn), ram(u1 - u0, un); dl = np.linalg.norm(u1 - u0) / np.linalg.norm(w1 - w0); A = R1 @ np.diag([tl, dl, tl]) @ R0.T
        return lambda p: (p - w0) @ A.T + u0
    vp = np.array([0, 1., 0])
    for S, u in (("R", "_r"), ("L", "_l")):
        a, b, c = (P0[x + u] for x in ("upperarm", "lowerarm", "hand")); wa, wb, wc = (W[x + S] for x in ("paze", "loket", "ruka")); wn, un = wb - (wa + wc) / 2, b - (a + c) / 2
        Z["paze" + S] = usek(wa, wb, a, b, wn, un, kk); Z["loket" + S] = Z["zap" + S] = usek(wb, wc, b, c, wn, un, kk)
        for n, x, y in (("ram", "klic", "paze"), ("ohb", "paze", "loket"), ("kyc", "panev", "steh"), ("kol", "steh", "lyt")):
            Z[n + S] = (lambda i, j: lambda p: (Z[i](p) + Z[j](p)) / 2)(x if x == "panev" else x + S, y + S)
        # ruka: osa k prostředníku, hřbet podle směru palce
        wr, ur = W["prst" + S] - wc, (P0["middle_01" + u] + P0["ring_01" + u]) / 2 - c; wt, ut = W["palec" + S] - W["prst" + S], P0["thumb_02" + u] - (P0["middle_01" + u] + P0["ring_01" + u]) / 2
        f = usek(wc, W["prst" + S], c, (P0["middle_01" + u] + P0["ring_01" + u]) / 2, wt, ut, kk); Z["ruka" + S] = Z["prst" + S] = Z["clan" + S] = Z["palec" + S] = f
        a, b, c = (P0[x + u] for x in ("thigh", "calf", "foot")); wa, wb, wc = (W[x + S] for x in ("steh", "lyt", "noha"))
        Z["steh" + S] = usek(wa, wb, a, b, vp, vp, kk); Z["lyt" + S] = usek(wb, wc, b, c, vp, vp, kk)
        Z["noha" + S] = Z["spic" + S] = usek(wc, W["spic" + S], c, P0["ball" + u], np.array([0, 0, 1.]), np.array([0, 0, 1.]), kk)
    oko = M @ np.array([0, 1.6874, -.1327]) * 100; cil = np.array(MIRY["oci"]); Z["hlava"] = lambda p: (p - oko) * MIRY["prilba"] + cil
    return Z


def vahy_ue(k, p):
    """váhy webové kosti rozdělené na kosti rytíře: [(kost, váha pro každý bod)]"""
    j = np.ones(len(p)); S = k[-1]; u = {"R": "_r", "L": "_l"}.get(S); n = k[:-1]
    if k == "panev": return [("pelvis", j)]
    if k == "bricho": return [("spine_01", j * .5), ("spine_02", j * .5)]
    if k == "hrud": return [("spine_03", j)]
    if k == "krk": return [("neck_01", j)]
    if k == "hlava": return [("head", j)]
    if k.startswith("suk") or n == "tas":                                     # suknice: dole ji nesou stehna, nahoře pánev
        t = np.clip((97 - p[:, 2]) / 32, 0, 1) * .62; pr = np.clip(.5 - p[:, 0] / 14, 0, 1); return [("pelvis", 1 - t), ("thigh_r", t * pr), ("thigh_l", t * (1 - pr))]
    T = {"klic": ["clavicle"], "paze": ["upperarm"], "loket": ["lowerarm"], "zap": ["lowerarm_twist_01"], "ruka": ["hand"], "ram": ["clavicle", "upperarm"], "ohb": ["upperarm", "lowerarm"], "kyc": ["pelvis", "thigh"],
         "steh": ["thigh"], "lyt": ["calf"], "kol": ["thigh", "calf"], "noha": ["foot"], "spic": ["ball"]}
    if n == "ram": return [("clavicle" + u, j * .85), ("upperarm" + u, j * .15)]     # ramenní plát se při zvednuté ruce nesmí sklopit do přilby
    if n in T: return [(x if x == "pelvis" else x + u, j / len(T[n])) for x in T[n]]
    # prsty: nejbližší prst a článek podle polohy
    if n == "palec": kd = [f"thumb_0{i}{u}" for i in (1, 2, 3)]
    else: kd = [f"{f}_0{i}{u}" for f in ("index", "middle", "ring", "pinky") for i in ((1,) if n == "prst" else (2, 3))]
    def stred(b):
        d = b[:-3] + str(int(b[-3]) + 1) + b[-2:] if b[-3] != "3" else None
        return (P0[b] + P0[d]) / 2 if d else P0[b] + (P0[b] - P0[RODIC[b]]) * .4
    i = np.argmin(np.stack([np.linalg.norm(p - stred(b), axis=1) for b in kd]), 0); return [(b, (i == a) * 1.) for a, b in enumerate(kd)]


SLOT = {("lesk", True): "Milan_Platy", ("lesk", False): "Milan_Platy_hladke", ("mosaz", False): "Milan_Mosaz", ("krouzky", True): "Milan_Krouzky", ("krouzky", False): "Milan_Krouzky", ("kuze", True): "Milan_Kuze", ("kuzeT", True): "Milan_Popruhy"}


def sestav(d):
    Z = zobrazeni(d["klid"]); ven = {"telo": [], "prilba": []}; ix = {k: i for i, k in enumerate(KOSTI)}
    for o in d["out"]:
        p = np.array(o["P"], float).reshape(-1, 3); n = np.array(o["N"], float).reshape(-1, 3); S = np.array(o["S"]).reshape(-1, 4); W = np.array(o["W"], float).reshape(-1, 4); W /= np.maximum(1e-9, W.sum(1, keepdims=True)); I = np.array(o["I"]).reshape(-1, 3)
        if o["mat"] == "krouzky" and o["bk"]:                                     # košile pod pláty se stáhne k tělu, aby jimi neprolézala
            h = ((p[:, 1] > 1.02) & (p[:, 1] < 1.5) & (np.abs(p[:, 0]) < .24))[:, None]; p = p - n * .012 * h
        pw = p @ M.T * 100; q, qa, qb, qc = np.zeros_like(pw), *(np.zeros_like(pw) for _ in range(3)); E = np.zeros((len(p), len(KOSTI))); nu = n @ M.T
        x = nrm(np.cross(nu, np.where(np.abs(nu[:, 2:]) < .8, [[0, 0, 1.]], [[1., 0, 0]]))); y = np.cross(nu, x)     # normála se přenese přes dvě tečny
        for k in np.unique(S[W > 0]):
            w = (W * (S == k)).sum(1); u = w > 0; f = Z[d["kosti"][k]]; c = pw[u]; fc = f(c); a = w[u, None]; q[u] += a * fc; qa[u] += a * (f(c + x[u] * .05) - fc); qb[u] += a * (f(c + y[u] * .05) - fc)
            for b, v in vahy_ue(d["kosti"][k], fc): E[u, ix[b]] += w[u] * v
        nn = nrm(np.cross(qa, qb)); nn *= np.sign((nn * nu).sum(1, keepdims=True)) + 1e-9; nn = nrm(nn)
        # nejvýš 4 kosti na bod
        t = np.sort(E, 1)[:, -4][:, None]; E = np.where((E >= t) & (E > .01), E, 0); E /= E.sum(1, keepdims=True)
        fn = np.cross(q[I[:, 1]] - q[I[:, 0]], q[I[:, 2]] - q[I[:, 0]]); ok = np.linalg.norm(fn, axis=1) > 1e-7; I, fn = I[ok], fn[ok]
        if not o["bk"]:                                                       # plechy počítané mřížkou mohou být naruby
            # drobné díly (nýty, lemy) mají normály správně, velké pláty se srovnají podle středu dílu
            st = (q.min(0) + q.max(0)) / 2
            if len(q) > 1500 and o["mat"] == "lesk" and ((q - st) * nn).sum() < 0: nn = -nn
        zp = (fn * nn[I].sum(1)).sum(1) < 0; I[zp] = I[zp][:, ::-1]
        uv = np.array(o["U1"] if o["mat"] == "krouzky" and o["U1"] else o["U"], float).reshape(-1, 2)
        ven[o["cast"]].append(dict(slot=SLOT[o["mat"], o["bk"]], p=q, n=nn, uv=uv, I=I, E=E))
    for x in ven["prilba"][:1]: p = x["p"]; c = np.array([0, MIRY["oci"][1] - 11.]); k = 1 + .09 * np.clip((174 - p[:, 2]) / 7, 0, 1); p[:, :2] = c + (p[:, :2] - c) * k[:, None]     # závěs nad lem přilby
    ven["telo"] = dolad(ven["telo"], d); return ven


def plat(slot, G, vaha, stred, zav=True):
    """mřížka bodů G[i, j] jako plech: normály ven od středů řad, váhy vaha = [(kost, váha řady i)]"""
    nu, nv = G.shape[:2]; du = np.gradient(G, axis=0); dv = np.roll(G, -1, 1) - np.roll(G, 1, 1) if zav else np.gradient(G, axis=1); n = nrm(np.cross(du, dv)); n *= np.sign(((G - stred[:, None]) * n).sum(-1).sum()) or 1
    if zav: G, n = np.concatenate([G, G[:, :1]], 1), np.concatenate([n, n[:, :1]], 1); nv += 1
    k = np.arange(nu * nv).reshape(nu, nv); a, b, c, d = k[:-1, :-1].ravel(), k[1:, :-1].ravel(), k[1:, 1:].ravel(), k[:-1, 1:].ravel(); I = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)]); q, m = G.reshape(-1, 3), n.reshape(-1, 3)
    fn = np.cross(q[I[:, 1]] - q[I[:, 0]], q[I[:, 2]] - q[I[:, 0]]); z = (fn * m[I].sum(1)).sum(1) < 0; I[z] = I[z][:, ::-1]; I = I[np.linalg.norm(fn, axis=1) > 1e-7]
    E = np.zeros((nu * nv, len(KOSTI)))
    for kost, w in vaha: E[:, KOSTI.index(kost)] += np.repeat(np.broadcast_to(w, nu), nv)
    uv = np.stack([np.tile(np.linspace(0, 1, nv), nu), np.repeat(np.linspace(0, 1, nu), nv)], 1); return dict(slot=slot, p=q, n=m, uv=uv, I=I, E=E / E.sum(1, keepdims=True))


def rukavice(u):
    """plechová prstová rukavice postavená rovnou na kostech ruky; každý plech drží jediná kost, proto se při pohybu netrhá"""
    ven = []; b = lambda k: P0[k + u]; L0, H = b("lowerarm"), b("hand"); e = nrm(H - L0); cl = [b(f + "_01") for f in ("index", "middle", "ring", "pinky")]; stred = sum(cl) / 4; f = nrm(stred - H); s = nrm(cl[0] - cl[3]); hr = nrm(np.cross(f, s)); hr *= np.sign(hr[0] * H[0]); s = nrm(np.cross(hr, f)) * np.sign(np.cross(hr, f) @ s)
    def prstenec(c, osa, up, a, h, uhly):                                     # elipsa kolmo k ose: a do strany, h ke hřbetu
        up = nrm(up - osa * (up @ osa)); st = np.cross(osa, up); return c + np.outer(np.sin(uhly), st) * a + np.outer(np.cos(uhly), up) * h
    KR = np.linspace(0, 2 * np.pi, 20, endpoint=False); ss = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
    def dlan(t):                                                              # střed, poloviční šířka a tloušťka ruky: 0 zápěstí, 1 klouby prstů
        return H + (stred - H) * t - hr * .15 * t, np.interp(t, [0, .35, .8, 1, 1.12], [2.9, 3.7, 4.5, 4.5, 4.1]), np.interp(t, [0, .35, .8, 1, 1.12], [2.3, 2.2, 1.9, 1.6, 1.1])
    # kožená dlaň s rukávem, který vede až pod předloketní plát a vyplní manžetu
    G, C, wl, wt, wh = [], [], [], [], []
    for d in (-13., -11, -9, -7, -5, -3.5, -2): G.append(prstenec(H + e * d, e, hr, 3.2, 3.0, KR) if d < -3 else prstenec(H + e * d, nrm(e + f * .4), hr, 3.0, 2.6, KR)); C.append(H + e * d); k = ss((d + 5) / 8); wt.append(1 - k); wh.append(k)
    for t in np.linspace(.03, 1.12, 11): c, a, h = dlan(t); G.append(prstenec(c, f, hr, a, h, KR)); C.append(c); k = ss((t * 11 + 5) / 8); wt.append(1 - k); wh.append(k)
    G.append(np.repeat(C[-1][None], 20, 0)); C.append(C[-1]); wt.append(0); wh.append(1); ven.append(plat("Milan_Kuze", np.array(G), [("lowerarm_twist_01" + u, np.array(wt)), ("hand" + u, np.array(wh))], np.array(C)))
    # prsty: kožená trubka a přes hřbet překryté lamely
    for j, r in (("index", 1.0), ("middle", 1.05), ("ring", 1.0), ("pinky", .88), ("thumb", 1.15)):
        K = [j + f"_0{i}" + u for i in (1, 2, 3)]; B = [P0[k] for k in K]; B.append(B[2] + nrm(B[2] - B[1]) * (2.6 if j != "thumb" else 2.9)); palec = j == "thumb"
        zac = B[0] - nrm(B[1] - B[0]) * (1.2 if not palec else .8); cesta = [zac] + B; dl = np.concatenate([[0], np.cumsum([np.linalg.norm(cesta[i + 1] - cesta[i]) for i in range(4)])]); bod = lambda x: np.array([np.interp(x, dl, [q[i] for q in cesta]) for i in range(3)])
        osa = lambda x: nrm(bod(min(x + .6, dl[-1])) - bod(max(x - .6, 0))); up0 = hr if not palec else nrm(np.cross(nrm(B[2] - B[0]), nrm(stred - B[0]))) * 1.
        if palec: up0 = nrm(nrm(B[1] - stred) + hr * .5)                       # hřbet palce míří od prstů
        X = np.concatenate([np.linspace(0, dl[-1] - .6, 16), dl[-1] - .6 + np.array([.3, .5, .6])]); R = np.concatenate([np.full(16, r) * np.linspace(1, .84, 16), r * np.array([.68, .42, .02])])
        w2, w3 = ss((X - dl[2]) / 1.6 + .5), ss((X - dl[3]) / 1.6 + .5); w0 = (1 - ss(X / dl[1])) * (0 if palec else 1)
        ven.append(plat("Milan_Kuze", np.array([prstenec(bod(x), osa(x), up0, q, q, KR[::2]) for x, q in zip(X, R)]), [("hand" + u, w0), (K[0], (1 - w0) * (1 - w2)), (K[1], w2 * (1 - w3)), (K[2], w3)], np.array([bod(x) for x in X])))
        A = np.linspace(-1.75, 1.75, 11)
        for i, (k, n) in enumerate(zip(K, (3, 2, 2))):
            x0, x1 = dl[i + 1] - (.5 if i else .2), dl[i + 2] - (.0 if i < 2 else .15)
            for m in range(n):
                a, c = x0 + (x1 - x0) * m / n, x0 + (x1 - x0) * (m + 1) / n + .35; c = min(c, x1 + .25); mr = nrm(B[i + 1] - B[i]); q = r * (1 - .05 * i) * 1.0 + .2; kon = i == 2 and m == n - 1
                Y = np.linspace(a, c, 4); rr = q + np.array([.14, .16, .12, .02]) if not kon else q + np.array([.14, .08, -.12, -.6]); c0 = B[i] - mr * (dl[i + 1]); ven.append(plat("Milan_Platy_hladke", np.array([prstenec(c0 + mr * y, mr, up0, z, z, A) for y, z in zip(Y, rr)]), [(k, 1.)], np.array([c0 + mr * y for y in Y]), False))
    # hřbet ruky: tři lamely a hřeben přes klouby
    A = np.linspace(-1.5, 1.5, 21)
    for m, (a, c) in enumerate(((-.12, .42), (.34, .74), (.66, 1.06))):
        T = np.linspace(a, c, 7); G, C = [], []
        for i, t in enumerate(T):
            q, w, h = dlan(max(t, 0)); q = H + (stred - H) * t if t < 0 else q; zv = .38 + .1 * (2 - m) - .12 * (i == 6); g = prstenec(q, f, hr, w + zv, h + zv, A)
            if m == 2: g += hr * (.45 * np.exp(-((t - .97) / .07) ** 2) * (.55 + .45 * np.cos(A * 7.3)) * (np.abs(A) < 1.25))[:, None]      # vystouplé klouby
            G.append(g); C.append(q)
        ven.append(plat("Milan_Platy_hladke", np.array(G), [("hand" + u, 1.)], np.array(C), False))
    # manžeta: zvon přes předloktí, uvnitř uzavřený koženou podšívkou
    D = np.array([1.2, .2, -1.5, -4, -7, -10, -12.5, -12.7, -12.5]); RR = np.array([3.75, 3.9, 4.4, 4.75, 5.15, 5.65, 6.15, 6.25, 6.1]); zap = [("lowerarm_twist_01" + u, 1.)]
    ven.append(plat("Milan_Platy_hladke", np.array([prstenec(H + e * d, e, hr, q, q * .94, np.linspace(0, 2 * np.pi, 36, endpoint=False)) for d, q in zip(D, RR)]), zap, np.array([H + e * d for d in D])))
    t = np.linspace(0, 2 * np.pi, 8, endpoint=False); ven.append(plat("Milan_Mosaz", np.array([prstenec(H + e * (-12.6 + .2 * np.cos(v)), e, hr, 6.2 + .2 * np.sin(v), (6.2 + .2 * np.sin(v)) * .94, np.linspace(0, 2 * np.pi, 36, endpoint=False)) for v in np.append(t, t[0])]), zap, np.repeat((H + e * -12.6)[None], 9, 0)))
    D, RR = np.array([-11.6, -11.3, -10.6]), np.array([5.85, 4.6, 2.6]); ven.append(plat("Milan_Kuze", np.array([prstenec(H + e * d, e, hr, q, q * .94, KR) for d, q in zip(D, RR)]), zap, np.repeat((H + e * -4)[None], 3, 0)))
    return ven


def vyhlad(x, kde, kol):
    """váhy kostí zprůměrované se sousedy, aby se síť v podpaží netrhala"""
    _, u = np.unique(np.round(x["p"], 2), axis=0, return_inverse=True); u = u.ravel(); n = u.max() + 1; E = np.zeros((n, len(KOSTI))); E[u] = x["E"]; K = np.zeros(n); K[u] = kde; h = np.unique(np.sort(np.concatenate([u[x["I"][:, a]] for a in ([0, 1], [1, 2], [2, 0])]), 1), axis=0); h = h[h[:, 0] != h[:, 1]]; st = np.bincount(h.ravel(), minlength=n)
    for _ in range(kol):
        S = np.zeros_like(E); np.add.at(S, h[:, 0], E[h[:, 1]]); np.add.at(S, h[:, 1], E[h[:, 0]]); E += (S / np.maximum(1, st)[:, None] - E) * (K * .6 * (st > 0))[:, None]
    E = E[u]; t = np.sort(E, 1)[:, -4][:, None]; E = np.where((E >= t) & (E > .01), E, 0); x["E"] = E / E.sum(1, keepdims=True)


# krk hlavy Head_2 podle rozmery.py: výška, poloviční šířka, vzadu, vpředu
KRK = np.array([[157, 11.5, -11.5, 6.5], [160, 11.2, -11.5, 5.1], [162.5, 10.5, -10.9, 3.2], [165, 10.2, -8.6, 4.3], [167.5, 7.4, -7.5, 6.5], [170, 5.5, -6, 8]])


def naplech(q, plech):
    """každý bod popruhu odsune od osy trupu těsně nad nejvzdálenější plech ve stejném směru"""
    c = np.array([0, 4.]); u, v = q[:, :2] - c, plech[:, :2] - c; fu, fv = np.arctan2(u[:, 1], u[:, 0]), np.arctan2(v[:, 1], v[:, 0]); ru, rv = np.hypot(*u.T), np.hypot(*v.T); out = q.copy()
    povrch = lambda f, z: rv[np.argsort(((fv - f + np.pi) % (2 * np.pi) - np.pi) ** 2 * 400 + (plech[:, 2] - z) ** 2 + (np.hypot(*v.T) > 30) * 1e6)[:6]].max()
    R = np.array([povrch(f, z) for f, z in zip(fu, q[:, 2])]); vne = np.clip((ru - np.array([ru[np.abs(fu - f) < .06].min() for f in fu])) / .5, 0, 1); n = R + .1 + .45 * vne; out[:, :2] = c + u / ru[:, None] * n[:, None]; return out


def dolad(L, d):
    """úpravy podle prvních snímků z Unrealu"""
    out = []; kosti = np.array(d["kosti"])
    for o, x in zip([o for o in d["out"] if o["cast"] == "telo"], L):
        S = np.array(o["S"]).reshape(-1, 4); W = np.array(o["W"], float).reshape(-1, 4); p = x["p"]
        if x["slot"] in ("Milan_Platy", "Milan_Kuze", "Milan_Popruhy"):       # původní rukavice pryč, manžetu kreslí rukavice()
            w = (W * np.isin(S, [i for i, k in enumerate(kosti) if k[:-1] in ("ruka", "prst", "clan", "palec")])).sum(1) > .02; x["I"] = x["I"][~w[x["I"]].any(1)]
            if x["slot"] == "Milan_Popruhy":
                b = (p[:, 2] > 112) & (p[:, 2] < 140) & (np.abs(p[:, 0]) < 27)
                for s in (-1, 1):                                             # popruh na boku se celý vysune před plech, jinak vypadá jako díra
                    i = b & (np.sign(p[:, 0]) == s)
                    if i.any(): p = p.copy(); p[i] = naplech(p[i], L[3]["p"])
                x["p"] = p
        if x["slot"] == "Milan_Krouzky" and p[:, 2].min() > 130:              # límec: obejme krk hlavy s rezervou
            z = p[:, 2]; a, y0, y1 = (np.interp(z, KRK[:, 0], KRK[:, i]) for i in (1, 2, 3)); c = (y0 + y1) / 2; h = (y1 - y0) / 2; q = np.stack([p[:, 0], p[:, 1] - c], 1); r = np.hypot(q[:, 0] / (a + 1.5), q[:, 1] / (h + 1.5)); t = np.clip((z - 155) / 3, 0, 1) * (z < 172); k = np.where(r < 1, 1 / np.maximum(r, .2), 1)
            p = p.copy(); p[:, 0] += q[:, 0] * (k - 1) * t; p[:, 1] += q[:, 1] * (k - 1) * t; x["p"] = p; vyhlad(x, np.ones(len(p)), 4)
        elif x["slot"] == "Milan_Krouzky": vyhlad(x, ((p[:, 2] > 128) & (np.abs(p[:, 0]) > 7)) * 1., 14)
        if x["slot"] in ("Milan_Platy_hladke", "Milan_Mosaz") and np.abs(p[:, 0]).min() > 14 and p[:, 2].min() > 148:      # ramenní pláty dál od přilby
            s = np.sign(p[0, 0]); p = p.copy(); i = np.abs(p[:, 0]); p[:, 0] = s * (34 - (34 - i) * RAMENO[0] + .6); p[:, 2] = np.where(p[:, 2] > 158, 158 + (p[:, 2] - 158) * RAMENO[1], p[:, 2]); x["p"] = p
        out.append(x)
    return out + rukavice("_r") + rukavice("_l")


RAMENO = (.86, .8)


def textury(kam, tex):
    from PIL import Image
    def n_orm(a, jm, mail):
        xy = a[..., :2] * 2 - 1; z = np.sqrt(np.clip(1 - (xy ** 2).sum(-1), .05, 1)); N = np.dstack([a[..., 0], 1 - a[..., 1], z * .5 + .5]); Image.fromarray((N * 255).round().astype("u1")).save(f"{kam}/T_Milan_{jm}_N.png")     # Unreal má zelený kanál obráceně
        b = a[..., 2]; ss = lambda l, h: (lambda t: t * t * (3 - 2 * t))(np.clip((b - l) / (h - l), 0, 1)); O = np.dstack([b, np.clip(1.6 - .6 * ss(.02, .3), 0, 1), ss(.02, .22)]) if mail else np.dstack([b, np.ones_like(b), np.ones_like(b)])
        Image.fromarray((O * 255).round().astype("u1")).save(f"{kam}/T_Milan_{jm}_ORM.png")
        if mail: Image.fromarray((np.clip(np.dstack([b * b * 1.25] * 3), 0, 1) ** (1 / 2.2) * 255).round().astype("u1")).save(f"{kam}/T_Milan_{jm}_B.png")
    n_orm(np.asarray(Image.open(f"{tex}/rytir2_n.jpg").convert("RGB"), float) / 255, "Platy", 0); n_orm(np.asarray(Image.open(f"{tex}/krouzky_n.jpg").convert("RGB"), float) / 255, "Krouzky", 1)


F = np.diag([1., -1, 1])                                                       # Unreal při vkládání FBX obrací osu y


def blender(casti, kam):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.unit_settings.system = "METRIC"; sc.unit_settings.scale_length = .01
    from mathutils import Matrix
    for jm, L in casti.items():
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
        ar = bpy.data.armatures.new("Armature"); ao = bpy.data.objects.new("Armature", ar); sc.collection.objects.link(ao); bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode="EDIT")
        for k in KOSTI:
            b = ar.edit_bones.new(k); b.head, b.tail = (0, 0, 0), (0, 3, 0); X = np.eye(4); X[:3, :3] = F @ M0[k] @ F; X[:3, 3] = F @ P0[k]; b.matrix = Matrix(X.tolist())
            if RODIC[k] in ar.edit_bones: b.parent = ar.edit_bones[RODIC[k]]
        bpy.ops.object.mode_set(mode="OBJECT"); P = np.concatenate([x["p"] for x in L]) @ F; N = np.concatenate([x["n"] for x in L]) @ F; U = np.concatenate([x["uv"] for x in L]); E = np.concatenate([x["E"] for x in L]); I, s, v0 = [], [], 0; sl = sorted({x["slot"] for x in L})
        for x in L: I.append(x["I"][:, ::-1] + v0); s += [sl.index(x["slot"])] * len(x["I"]); v0 += len(x["p"])
        I = np.concatenate(I); me = bpy.data.meshes.new("SK_Milan_" + jm); me.from_pydata(P.tolist(), [], I.tolist())
        for q in sl: me.materials.append(bpy.data.materials.get(q) or bpy.data.materials.new(q))
        me.polygons.foreach_set("material_index", s); me.polygons.foreach_set("use_smooth", [True] * len(I)); me.uv_layers.new(name="uv").data.foreach_set("uv", U[I.ravel()].ravel()); me.normals_split_custom_set_from_vertices(N.tolist()); mo = bpy.data.objects.new("SK_Milan_" + jm, me); sc.collection.objects.link(mo); mo.parent = ao
        for i, k in enumerate(KOSTI):
            g = mo.vertex_groups.new(name=k)
            for j in np.nonzero(E[:, i])[0]: g.add([int(j)], float(E[j, i]), "REPLACE")
        mo.modifiers.new("a", "ARMATURE").object = ao
        bpy.ops.export_scene.fbx(filepath=f"{kam}/SK_Milan_{jm}.fbx", object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, bake_anim=False, mesh_smooth_type="FACE", use_tspace=False, primary_bone_axis="Y", secondary_bone_axis="X", use_armature_deform_only=False, path_mode="STRIP")
        print(jm, len(P), "bodů", len(I), "trojúhelníků, z", P[:, 2].min().round(1), "až", P[:, 2].max().round(1), "materiály", sl)


def poza(pohyby, jm, i):
    """kosti v jednom snímku pohybu: {kost: (otočení, poloha)} v osách Unrealu"""
    A = pohyby["pohyby"][jm]; K = pohyby["kosti"]; cti = lambda s: np.frombuffer(base64.b64decode(s), "<i2").astype(float); q = cti(A["q"]).reshape(A["n"], len(A["hybe"]), 4)[i] / 32767; pel = cti(A["panev"]).reshape(-1, 3)[i] / 100; R, P = {"root": np.eye(3)}, {"root": np.zeros(3)}
    for j, k in enumerate(K):
        l = mat(q[A["hybe"].index(j)] if j in A["hybe"] else A["stoji"][str(j)]); r = RODIC[k]; R[k] = R[r] @ l; P[k] = pel if k == "pelvis" else P[r] + R[r] @ np.array(pohyby["mista"][k])
    return R, P


def nahled(casti, kam):
    import bpy
    from mathutils import Vector
    pohyby = json.load(open(D + "/../Content/Python/pohyby.json")); sn = [("klid0", None, 0), ("klid", "klid", 0)] + [(a, a, int(b * (pohyby["pohyby"][a]["n"] - 1))) for a, b in (("sek_U", .45), ("beh", .25), ("streh_R", 0), ("streh_L", 0), ("streh_U", 0)) if a in pohyby["pohyby"]]
    BAR = dict(Milan_Platy=(.55, .56, .58, 1, .25), Milan_Platy_hladke=(.55, .56, .58, 1, .25), Milan_Mosaz=(.5, .3, .09, 1, .35), Milan_Krouzky=(.18, .18, .19, 1, .5), Milan_Kuze=(.07, .03, .015, 0, .6), Milan_Popruhy=(.02, .012, .008, 0, .6))
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = 12; sc.cycles.use_denoising = False; sc.render.resolution_x, sc.render.resolution_y = 420, 640; sc.world = bpy.data.worlds.new("w"); sc.world.use_nodes = True; sc.world.node_tree.nodes["Background"].inputs[0].default_value = (.45, .5, .55, 1); sc.view_settings.view_transform = "Standard"
    l = bpy.data.lights.new("s", "SUN"); l.energy = 3; lo = bpy.data.objects.new("s", l); lo.rotation_euler = (.9, .2, 2.6); sc.collection.objects.link(lo); c = bpy.data.cameras.new("c"); c.lens = 60; co = bpy.data.objects.new("c", c); sc.collection.objects.link(co); sc.camera = co
    for b, v in BAR.items():
        m = bpy.data.materials.new(b); m.use_nodes = True; z = m.node_tree.nodes["Principled BSDF"]; z.inputs["Base Color"].default_value = (*v[:3], 1); z.inputs["Metallic"].default_value = v[3]; z.inputs["Roughness"].default_value = v[4]
    for jm, pohyb, i in sn:
        R, P = poza(pohyby, pohyb, i) if pohyb else (M0, P0); T = {k: (R[k] @ M0[k].T, P[k]) for k in KOSTI}; ob = []
        for L in casti.values():
            for x in L:
                p = sum(x["E"][:, a:a+1] * ((x["p"] - P0[k]) @ T[k][0].T + T[k][1]) for a, k in enumerate(KOSTI) if x["E"][:, a].any()); me = bpy.data.meshes.new("m"); me.from_pydata((p @ F / 100).tolist(), [], x["I"][:, ::-1].tolist()); me.materials.append(bpy.data.materials[x["slot"]]); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); o = bpy.data.objects.new("m", me); sc.collection.objects.link(o); ob.append(o)
        for sm, mi in (("a", (1.5, -4.4, 1.5)), ("b", (-3.2, 3.2, 1.6))):
            s = Vector((P["pelvis"][0] / 100, -P["pelvis"][1] / 100, .98)); co.location = s + Vector(mi) - Vector((0, 0, .98)) * .9; co.rotation_euler = (s - co.location).to_track_quat("-Z", "Y").to_euler(); sc.render.filepath = f"{kam}/n_{jm}_{sm}.png"; bpy.ops.render.render(write_still=True)
        for o in ob: bpy.data.objects.remove(o)


if __name__ == "__main__":
    casti = sestav(json.load(open(sys.argv[1]))); kam = sys.argv[2]
    if os.environ.get("NAHLED"): nahled(casti, os.environ["NAHLED"])
    else: textury(kam, os.environ.get("TEX", D + "/../../hra/tex")); blender(casti, kam)
