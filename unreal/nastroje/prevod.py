"""Převede nahrané pohyby webové hry (zaznam.json) na kostru rytíře Knight 2 a uloží je do pohyby.json pro Unreal."""
import base64, csv, json, os, sys
import numpy as np
D = os.path.dirname(os.path.abspath(__file__)); Z = json.load(open(D + '/zaznam.json')); CIL = sys.argv[1] if len(sys.argv) > 1 else D + '/pohyby.json'
M = np.array([[-1., 0, 0], [0, 0, -1], [0, 1, 0]])                      # web (x vpravo, y nahoru, -z vpřed) -> Unreal (+y vpřed, z nahoru)
KOSTI, RODIC, P0, Q0 = [], {}, {}, {}
for r in csv.reader(open(D + '/klid.csv')):
    KOSTI.append(r[0]); RODIC[r[0]] = r[1]; P0[r[0]] = np.array(list(map(float, r[2:5]))); q = np.array(list(map(float, r[5:9]))); Q0[r[0]] = q / np.linalg.norm(q)
nrm = lambda v: v / max(1e-9, np.linalg.norm(v))
def mat(q): x, y, z, w = q; return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
def quat(m):
    t = np.trace(m)
    if t > 0: s = np.sqrt(t + 1) * 2; q = [(m[2,1]-m[1,2])/s, (m[0,2]-m[2,0])/s, (m[1,0]-m[0,1])/s, s/4]
    else:
        i = int(np.argmax(np.diag(m))); j, k = (i+1) % 3, (i+2) % 3; s = np.sqrt(max(1e-12, 1 + m[i,i] - m[j,j] - m[k,k])) * 2; q = [0, 0, 0, (m[k,j]-m[j,k])/s]; q[i] = s/4; q[j] = (m[j,i]+m[i,j])/s; q[k] = (m[k,i]+m[i,k])/s
    return nrm(np.array(q))
def osa(a, u): a = nrm(a); s, c = np.sin(u), np.cos(u); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); return np.eye(3) + s * K + (1 - c) * K @ K
def ram(y, x): y = nrm(y); x = nrm(x - y * (x @ y)); return np.stack([x, y, np.cross(x, y)], 1)          # osa y přesně, x co nejblíž
def slerpm(A, B, k):
    R = A.T @ B; u = np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1)); v = np.array([R[2,1]-R[1,2], R[0,2]-R[2,0], R[1,0]-R[0,1]]); return A if u < 1e-6 or np.linalg.norm(v) < 1e-9 else A @ osa(v, u * k)
M0 = {b: mat(Q0[b]) for b in KOSTI}; T0 = {b: M0[RODIC[b]].T @ (P0[b] - P0[RODIC[b]]) for b in KOSTI if b != 'root'}
W0 = {k: M @ np.array(v) * 100 for k, v in Z['klid'].items()}; IW = {k: i for i, k in enumerate(Z['kosti'])}
KR = 1.10                                                             # paže rytíře jsou o desetinu delší
SEV = float(os.environ.get('SEV', 2.9)); VP = float(os.environ.get('VP', -1.4))
RUKA = {}
for s, w in (('r', 'R'), ('l', 'L')):
    u = nrm(P0['index_01_' + s] - P0['pinky_01_' + s]); v = nrm(P0['middle_01_' + s] - P0['hand_' + s]); kr = P0['middle_02_' + s] - P0['middle_01_' + s]; dl = nrm(kr - v * (kr @ v) - u * (kr @ u))
    g = (P0['middle_01_' + s] + P0['ring_01_' + s]) / 2 + dl * SEV + v * VP; h = P0['hand_' + s] - g; J = Z['jilec'][w]; ax = nrm(M @ np.array(J['osa'])); gw = M @ np.array(J['g']) * 100; wp = W0['ruka' + w] - gw; wp = wp - ax * (wp @ ax)
    RUKA[s] = dict(w=w, u=u, v=v, dl=dl, g=g, F0=ram(u, h), gw=gw, ax=ax, wp=wp, stah=np.sign(np.cross(u, v) @ dl))
# prsty kolem jílce: najde ohyb každého článku tak, aby ležel na povrchu rukojeti (poloměr 1,5 cm + půl tloušťky prstu)
def sevri(s):
    H = RUKA[s]; g, u, st = H['g'], H['u'], H['stah']; od = lambda x: np.linalg.norm((x - g) - u * ((x - g) @ u)); ven = {}; nah = np.random.default_rng(3)
    for f in ('index', 'middle', 'ring', 'pinky', 'thumb'):
        A = [P0[f'{f}_0{k}_{s}'] for k in (1, 2, 3)]; A.append(A[2] + (A[2] - A[1]) * (.95 if f != 'thumb' else 1.1)); palec = f == 'thumb'
        def poloz(x):
            if palec: r1 = osa(x[:3], np.linalg.norm(x[:3])) if np.linalg.norm(x[:3]) > 1e-6 else np.eye(3); fl = nrm(np.cross(A[2] - A[1], A[1] - A[0]) + u * .001); Rk = [r1, r1 @ osa(fl, x[3]), r1 @ osa(fl, x[3] + x[4])]
            else: Rk = [osa(u, st * x[0]), osa(u, st * (x[0] + x[1])), osa(u, st * (x[0] + x[1] + x[2]))]
            B = [A[0]]; [B.append(B[k] + Rk[k] @ (A[k+1] - A[k])) for k in range(3)]; return Rk, B
        def cena(x):
            _, B = poloz(x); c = sum((w * max(0, abs(od(q) - R_) - .15)) ** 2 for q, R_, w in zip(B[1:], (2.75, 2.5, 2.4), (1, 1.3, 1.3)))
            if palec: c += sum(1.5 * max(0, 2.3 - od(B[k] + (B[k+1] - B[k]) * .5)) ** 2 for k in (1, 2)) + .12 * ((B[3] - g) @ u - 4.2) ** 2 + .5 * float(np.sum(np.square(x)))
            else: c += .06 * (x[1] - x[0]) ** 2 + .05 * (x[2] - .55) ** 2
            return c
        n = 5 if palec else 3; lo, hi = (-np.ones(5) * 1.0, np.ones(5) * 1.0) if palec else (np.zeros(3), np.array([1.35, 1.75, 1.2])); x = np.array([0.] * 5 if palec else [.8, 1., .6]); c = cena(x); k = .5
        for i in range(4000):
            y = np.clip(x + nah.normal(size=n) * k, lo, hi); d = cena(y)
            if d < c: x, c = y, d
            if i % 400 == 399: k *= .6
        ven[f] = (poloz(x)[0], x, c, [round(float(od(q)), 1) for q in poloz(x)[1]])
    return ven
for s in 'rl': RUKA[s]['prsty'] = sevri(s)
KRUT = {}                                                             # předloktí se kroutí plynule i přes půl otáčky, jinak by se zápěstí v jednom snímku přetočilo
def snimek(r):
    r = np.array(r); B = r[3:].reshape(-1, 7); pw = {k: M @ B[i, :3] * 100 for k, i in IW.items()}; dw = {k: M @ mat(nrm(B[i, 3:])) @ M.T for k, i in IW.items()}
    R, P = {'root': np.eye(3)}, {'root': np.zeros(3)}
    def dej(b, rot): R[b] = rot; P[b] = P[RODIC[b]] + R[RODIC[b]] @ T0[b]
    R['pelvis'] = dw['panev'] @ M0['pelvis']; P['pelvis'] = P0['pelvis'] + (pw['panev'] - W0['panev']) * .987
    dej('spine_01', slerpm(dw['panev'], dw['bricho'], .6) @ M0['spine_01']); dej('spine_02', slerpm(dw['bricho'], dw['hrud'], .5) @ M0['spine_02']); dej('spine_03', dw['hrud'] @ M0['spine_03']); dej('neck_01', dw['krk'] @ M0['neck_01']); dej('head', dw['hlava'] @ M0['head'])
    for s, w in (('r', 'R'), ('l', 'L')): dej('clavicle_' + s, dw['klic' + w] @ M0['clavicle_' + s]); P['upperarm_' + s] = P['clavicle_' + s] + R['clavicle_' + s] @ T0['upperarm_' + s]
    Sw = (pw['pazeR'] + pw['pazeL']) / 2; Su = (P['upperarm_r'] + P['upperarm_l']) / 2; G = {}; Y = {}
    for s in 'rl': H = RUKA[s]; w = H['w']; G[s] = pw['ruka' + w] + dw['ruka' + w] @ (H['gw'] - W0['ruka' + w]); Y[s] = dw['ruka' + w] @ H['ax']
    obe = np.linalg.norm(np.cross(G['l'] - G['r'], Y['r'])) < 3 and abs((G['l'] - G['r']) @ Y['r']) < 30 and Y['l'] @ Y['r'] > .85
    cep = Y['l'] @ Y['r'] < -.9 and np.linalg.norm(np.cross(G['l'] - G['r'], Y['r'])) < 5            # levá drží čepel (odstrčení mečem)
    for s in 'rl':
        H = RUKA[s]; w = H['w']; cil = Su + (G[s] - Sw) * KR
        if s == 'l' and cep: cil = mecG + mecY * ((G['l'] - G['r']) @ Y['r']) * KR; Y['l'] = -mecY
        if s == 'l' and obe: cil = mecG + mecY * ((G['l'] - G['r']) @ Y['r']) * 1.12; Y['l'] = mecY
        rh = ram(Y[s], dw['ruka' + w] @ H['wp']) @ H['F0'].T; W = cil + rh @ (P0['hand_' + s] - H['g']); S = P['upperarm_' + s]
        W, E = ik(S, W, pw['loket' + w] - (pw['paze' + w] + pw['ruka' + w]) / 2, P0['upperarm_' + s], P0['lowerarm_' + s], P0['hand_' + s]); n0 = P0['lowerarm_' + s] - (P0['upperarm_' + s] + P0['hand_' + s]) / 2; n = E - (S + W) / 2
        dej('upperarm_' + s, ram(E - S, n) @ ram(P0['lowerarm_' + s] - P0['upperarm_' + s], n0).T @ M0['upperarm_' + s]); dej('lowerarm_' + s, ram(W - E, n) @ ram(P0['hand_' + s] - P0['lowerarm_' + s], n0).T @ M0['lowerarm_' + s]); dej('hand_' + s, rh @ M0['hand_' + s])
        o = nrm(W - E); dp = R['lowerarm_' + s] @ M0['lowerarm_' + s].T; X = rh @ dp.T; q = quat(X); tw = 2 * np.arctan2(q[:3] @ o, q[3]); tw = np.arctan2(np.sin(tw), np.cos(tw)); tw += 2 * np.pi * np.round((KRUT.get(s, 0) - tw) / (2 * np.pi)); KRUT[s] = tw; dej('lowerarm_twist_01_' + s, osa(o, tw * .55) @ dp @ M0['lowerarm_twist_01_' + s])
        if s == 'r': mecG = P['hand_r'] + rh @ (H['g'] - P0['hand_r']); mecY = Y['r']
        volna = s == 'l' and not obe and not cep
        for f in ('index', 'middle', 'ring', 'pinky', 'thumb'):
            for k in (1, 2, 3): b = f'{f}_0{k}_{s}'; dej(b, rh @ (osa(H['u'], H['stah'] * .12 * k) if volna and f != 'thumb' else np.eye(3) if volna else H['prsty'][f][0][k-1]) @ M0[b])
    for s, w in (('r', 'R'), ('l', 'L')):
        S = P['thigh_' + s] = P['pelvis'] + R['pelvis'] @ T0['thigh_' + s]; an = pw['noha' + w] - W0['noha' + w]; W = np.array([pw['noha' + w][0], pw['noha' + w][1], P0['foot_' + s][2] + an[2]]); W, E = ik(S, W, pw['lyt' + w] - (pw['steh' + w] + pw['noha' + w]) / 2, P0['thigh_' + s], P0['calf_' + s], P0['foot_' + s])
        n0 = np.array([0, 1., 0]); n = E - (S + W) / 2; n = n if np.linalg.norm(n) > .6 else R['pelvis'] @ M0['pelvis'].T @ n0
        dej('thigh_' + s, ram(E - S, n) @ ram(P0['calf_' + s] - P0['thigh_' + s], n0).T @ M0['thigh_' + s]); dej('calf_' + s, ram(W - E, n) @ ram(P0['foot_' + s] - P0['calf_' + s], n0).T @ M0['calf_' + s]); dej('foot_' + s, dw['noha' + w] @ M0['foot_' + s]); dej('ball_' + s, dw['spic' + w] @ M0['ball_' + s])
    return R, P, np.array([-r[0] * 100, -r[1] * 100, r[2] * 100]), (mecG, mecY), obe, G, 1 if obe else 2 if cep else 0
def ik(S, W, pole, a, b, c):
    la, lb = np.linalg.norm(b - a), np.linalg.norm(c - b); d = W - S; D = np.linalg.norm(d); mx = (la + lb) * .996
    if D > mx: W = S + d / D * mx; D = mx
    d = nrm(W - S); x = np.clip((la*la + D*D - lb*lb) / (2*la*D), -1, 1); n = nrm(pole - d * (pole @ d)); return W, S + d * la * x + n * la * np.sqrt(1 - x*x)
STOPA = [b for b in KOSTI if b not in ('root',)]
def uhlad(L, presne):
    """Webová hra občas kost otočí skokem (chodidlo při odlepení o 26 stupňů za snímek, hlava na konci omráčení). Chodidla se vyhladí celá, ostatní kosti jen kolem skoku.
    presne = pohyb, kde se při dopadu potkávají čepele: trupu a paží se nedotkne."""
    S = np.array(L, float); n = len(S); B = S[:, 3:].reshape(n, -1, 7); q = B[:, :, 3:]; q /= np.linalg.norm(q, axis=-1, keepdims=True)
    for i in range(1, n): q[i] *= np.where((q[i] * q[i-1]).sum(-1, keepdims=True) < 0, -1, 1)
    def hl(x, r): h = np.hanning(2 * r + 3)[1:-1]; h /= h.sum(); y = np.pad(x, ((r, r), (0, 0)), 'edge'); return sum(w * y[k:k+n] for k, w in enumerate(h))
    for k in ('loketR', 'loketL'): B[:, IW[k], :3] = hl(B[:, IW[k], :3], 4)                                  # loket jen ukazuje, kam se paže ohne; ruce a meč zůstanou přesně
    for k, j in IW.items():
        noha = k.startswith(('noha', 'spic'))
        if noha: q[:, j] = hl(q[:, j], 5)
        elif not (presne and not k.startswith(('krk', 'hlava'))):
            w = np.degrees(4 * np.arcsin(np.clip(np.linalg.norm(q[1:, j] - q[:-1, j], axis=1) / 2, 0, 1))) * 60; zr = np.abs(np.diff(w)); sk = [i + 1 for i in range(2, n - 2) if zr[i] > 450]
            if sk: v = np.array([max(1 - max(0, abs(i - s) - 3) / 6 for s in sk) for i in range(n)]).clip(0, 1)[:, None]; v = v * v * (3 - 2 * v); q[:, j] = q[:, j] * (1 - v) + hl(q[:, j], 5) * v; B[:, j, :3] = B[:, j, :3] * (1 - v) + hl(B[:, j, :3], 5) * v
        q[:, j] /= np.linalg.norm(q[:, j], axis=-1, keepdims=True)
    return S.tolist()
def pohyb(jm, L, fps, smycka):
    KRUT.clear(); F, KR_ = [], []
    for r in uhlad(L, jm.startswith(('sek', 'silny', 'nav', 'zm', 'parada', 'vykryt', 'zaver'))): F.append(snimek(r)); KR_.append(dict(KRUT))
    n = len(F); loc = np.zeros((n, len(STOPA), 4)); pel = np.zeros((n, 3)); kor = np.array([f[2] for f in F]) - F[0][2]
    for s in 'rl': # kruh mečem nad hlavou protočí předloktí o celou otáčku; rozmotá se pomalu během pohybu, ať konec sedí na střeh
        k = np.round((KR_[-1][s] - np.arctan2(np.sin(KR_[-1][s]), np.cos(KR_[-1][s]))) / (2 * np.pi))
        if k:
            for i, f in enumerate(F): q = np.clip((i - 3) / 38, 0, 1); b = 'lowerarm_twist_01_' + s; f[0][b] = osa(f[1]['hand_' + s] - f[1]['lowerarm_' + s], -2 * np.pi * k * .55 * q * q * (3 - 2 * q)) @ f[0][b]
    for i, (R, P, *_ ) in enumerate(F):
        pel[i] = P['pelvis']
        for j, b in enumerate(STOPA):
            q = quat(R[RODIC[b]].T @ R[b]); loc[i, j] = q if i == 0 or q @ loc[i-1, j] >= 0 else -q
    if jm.startswith(('odstrc', 'zaver')): # levá ruka přehmatává: skok na přechodu mezi úchopy se rozloží do několika snímků
        d = [f[6] for f in F]; zm = [i for i in range(1, n) if d[i] != d[i-1]]; ruka = [j for j, b in enumerate(STOPA) if b.endswith('_l') and not b.startswith(('thigh', 'calf', 'foot', 'ball'))]
        v = np.array([max([0.] + [1 - max(0, abs(i - z + .5) - 4) / 5 for z in zm]) for i in range(n)]).clip(0, 1); x = loc[:, ruka]; sou = np.pad(x, ((5, 5), (0, 0), (0, 0)), 'edge'); hl = sum(w * sou[5+k:5+k+n] for k, w in zip(range(-5, 6), np.hanning(13)[1:-1])); hl /= np.linalg.norm(hl, axis=-1, keepdims=True)
        x = x * (1 - v[:, None, None]) + hl * v[:, None, None]; loc[:, ruka] = x / np.linalg.norm(x, axis=-1, keepdims=True)
    return dict(F=F, loc=loc, pel=pel, kor=kor)
def smyc(x, a, T, prol): # úsek [a, a+T] s prolnutím konce do snímků před začátkem
    y = x[a:a+T+1].copy(); V = np.eye(x.shape[-1])[0] * 0
    for i in range(prol + 1):
        k = i / prol; k = k * k * (3 - 2 * k); j = T - prol + i; z = x[a - prol + i]; 
        if x.ndim == 3: s = np.sign((y[j] * z).sum(-1, keepdims=True)); y[j] = y[j] * (1 - k) + z * s * k; y[j] /= np.linalg.norm(y[j], axis=-1, keepdims=True)
        else: y[j] = y[j] * (1 - k) + z * k
    return y
def vzorky(x, t):  # hodnoty v necelých snímcích t
    i = np.clip(np.floor(t).astype(int), 0, len(x) - 2); k = (t - i).reshape((-1,) + (1,) * (x.ndim - 1)); a, b = x[i], x[i + 1]
    if x.ndim == 3: b = b * np.where((a * b).sum(-1, keepdims=True) < 0, -1, 1)
    y = a * (1 - k) + b * k; return y / np.linalg.norm(y, axis=-1, keepdims=True) if x.ndim == 3 else y
b64 = lambda a: base64.b64encode(np.round(a).astype('<i2').tobytes()).decode()
if __name__ == '__main__':
    OUT = dict(kosti=STOPA, mista={b: [round(float(x), 4) for x in T0[b]] for b in STOPA}, pohyby={}); JEN = tuple(sys.argv[2].split(',')) if len(sys.argv) > 2 else ''
    if JEN: OUT['pohyby'] = json.load(open(CIL))['pohyby']                   # python3 prevod.py cesta/pohyby.json sek,parada: přepočte jen vyjmenované
    for jm, v in Z['zaznam'].items():
        if not jm.startswith(JEN) or jm.startswith('chuze') or jm in ('kryt_R', 'kryt_L', 'kryt_U'): continue   # chůzi počítá chuze.py
        o = pohyb(jm, v['snimky'], 60, 0); loc, pel, kor = o['loc'], o['pel'], o['kor']
        mec = np.array([f[3][0] for f in o['F']]); lruka = np.array([np.linalg.norm(np.cross(f[1]['hand_l'] + (f[0]['hand_l'] @ M0['hand_l'].T) @ (RUKA['l']['g'] - P0['hand_l']) - f[3][0], f[3][1])) if f[4] else 0 for f in o['F']]); noha = min(min(f[1]['ball_r'][2], f[1]['ball_l'][2]) for f in o['F']); obe = np.mean([f[4] for f in o['F']]); info = ''
        if jm == 'klid' or jm.startswith('streh'): loc, pel = smyc(loc, 45, 240, 40), smyc(pel, 45, 240, 40); kor = np.zeros((241, 3))
        elif jm.startswith('kryt'): loc, pel = smyc(loc, 48, 30, 12), smyc(pel, 48, 30, 12); kor = np.zeros((31, 3))
        natoc = None
        if jm.startswith(('odstrcen', 'sek', 'silny', 'nav')) or jm.endswith('_vitez'): kor = np.zeros_like(kor)                     # posun dělá hra
        if 'yaw' in v: # otočení poraženého kolem svislé osy, přepočtené do os Unrealu
            c = np.cos(v['yaw']); s = np.sin(v['yaw']); natoc = np.unwrap([(lambda R: np.arctan2(R[1, 0], R[0, 0]))(M @ np.array([[a, 0, b], [0, 1, 0], [-b, 0, a]]) @ M.T) for a, b in zip(c, s)])[:, None]
        fps = 30 # Unreal převádí vše na 30 snímků za vteřinu a na necelém snímku spadne
        if jm.startswith(('klid', 'streh', 'kryt', 'pad')): # pomalé smyčky stačí po dvou; ostatní pohyby mají všech 60 snímků a hra je pouští dvojnásobnou rychlostí (souboj_logika.HUST), jinak by čepel mezi snímky řezala oblouk
            n = max(1, round((len(loc) - 1) / 2)); t = np.arange(n + 1) * 2.; t = t[t <= len(loc) - 1]; loc, pel, kor = vzorky(loc, t), vzorky(pel, t), vzorky(kor, t); natoc = None if natoc is None else vzorky(natoc, t)
        pohybl = [j for j in range(len(STOPA)) if np.abs(loc[:, j] - loc[0, j]).max() > 2e-4]
        OUT['pohyby'][jm] = dict(fps=fps, n=len(loc), hybe=pohybl, stoji={j: [round(float(q), 5) for q in loc[0, j]] for j in range(len(STOPA)) if j not in pohybl}, q=b64(loc[:, pohybl] * 32767), panev=b64(pel * 100), koren=b64(kor * 100), **({'natoc': [round(float(np.degrees(a)), 2) for a in natoc[:, 0]]} if natoc is not None else {}), **({'udalosti': v['udalosti']} if 'udalosti' in v else {}))
        print(f'{jm:13} {len(loc):4} snímků, levá od jílce max {lruka.max():5.2f} cm, obě ruce {obe:.2f}, špička nejníž {noha:5.2f}, meč z {mec[:,2].min():.0f}-{mec[:,2].max():.0f} {info}')
    json.dump(OUT, open(CIL, 'w'), separators=(',', ':')); print(os.path.getsize(CIL) // 1024, 'kB')
