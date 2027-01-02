#!/usr/bin/env python3
"""Sestaví hlavy soupeřů z dat MakeHuman (CC0): tvar z posuvníků, pleť z fotek, vousy a jizvy domalované.

Použití: python3 -I hlavy.py SLOZKA/ara3d-data/package/assets
Výstup: hra/js/hlavy.js (síť hlavy, tvary, mrknutí, otevřená ústa, zamračení) a hra/tex/tvar_*.webp.
Bere se jen hlava s krkem. Souřadnice hry: předek je -z, y nahoru, metry, počátek mezi očima.
"""
import base64, gzip, json, os, struct, sys
import numpy as np
from PIL import Image, ImageFilter

SRC = sys.argv[1]
HRA = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
TYPES = {'Uint32Array': '<u4', 'Uint16Array': '<u2', 'Uint8Array': 'u1', 'Float32Array': '<f4', 'Int16Array': '<i2'}
RES = 1024
BROW = .0225  # výška obočí nad středem mezi očima
TH = np.radians(128)  # kolik hlavy textura pokrývá na každou stranu, zbytek je pod přilbou


def pack(f):
    b = gzip.decompress(open(os.path.join(SRC, f), 'rb').read())
    n = struct.unpack('<I', b[4:8])[0]
    h, d = json.loads(b[8:8 + n]), b[8 + n:]
    return h['meta'], {a['name']: np.frombuffer(d, TYPES[a['type']], a['length'], a['offset']) for a in h['arrays']}


META, B = pack('base.pack')
TM, T = pack('targets.pack')
BASE = B['positions'].reshape(-1, 3).astype(np.float64)


def target(n, k=1.):  # posun vrcholů; uložený jako rozdíly po sobě jdoucích hodnot
    s, c, q = TM['targets'][n]
    i = np.cumsum(T['idx'][s:s + c].astype(np.int64)) & 0xffff
    d = np.zeros_like(BASE)
    for a, x in enumerate('xyz'):
        v = np.cumsum((T[x + 'lo'][s:s + c].astype(np.uint16) | (T[x + 'hi'][s:s + c].astype(np.uint16) << 8)).astype(np.int16).astype(np.int64))
        d[i, a] = ((v + 32768) % 65536 - 32768) * q * k
    return d


def slider(n, v):  # n bez koncovky, v od -1 do 1; dvojice levá/pravá se řeší najednou
    pairs = [('decr', 'incr'), ('down', 'up'), ('in', 'out'), ('backward', 'forward'), ('concave', 'convex'), ('compress', 'uncompress')]
    out = np.zeros_like(BASE)
    for s in (['l-', 'r-'] if n.startswith('*') else ['']):
        g, r = n.replace('*', '').split('/')
        for a, b in pairs:
            t = f'{g}/{s}{r}-{b if v > 0 else a}'
            if t in TM['targets']:
                out += target(t, abs(v))
                break
        else:
            t = f'{g}/{s}{r}'
            assert t in TM['targets'], t
            out += target(t, v)
    return out


def macro(age, muscle, weight):  # age 0 mladý, 1 starý
    P = BASE.copy()
    for a, k in (('young', 1 - age), ('old', age)):
        if not k:
            continue
        P += target(f'macrodetails/caucasian-male-{a}', k)
        for m, km in (('averagemuscle', 1 - muscle), ('maxmuscle', muscle)):
            for w, kw in (('averageweight', 1 - abs(weight)), ('maxweight' if weight > 0 else 'minweight', abs(weight))):
                if km * kw:
                    P += target(f'macrodetails/universal-male-{a}-{m}-{w}', k * km * kw)
    return P


FACES = {
    'hrac': dict(skin='young_caucasian_male', mix='middleage_caucasian_male', m=(.12, .5, 0), tone=(.93, .9, .88), hair='#4a3020', beard='short', eye='#5b6b4a',
                 s={'head/head-rectangular': .35, 'chin/chin-prominent': .3, 'chin/chin-width': .25, '*cheek/cheek-bones': .4, 'nose/nose-hump': .3, 'forehead/forehead-temple': .2, 'head/head-fat': -.35, '*eyes/eye-height2': -.35}),
    'vavra': dict(skin='young_caucasian_male2', m=(0, .1, -.35), tone=(.98, .96, .95), hair='#8f6638', beard='stubble', eye='#62727c', freckles=1,
                  s={'head/head-oval': .5, 'chin/chin-width': -.35, 'nose/nose-point': .4, 'nose/nose-scale-vert': -.25, 'head/head-fat': -.3, '*ears/ear-wing': .7, 'mouth/mouth-lowerlip-volume': .3, '*cheek/cheek-volume': -.3}),
    'ota': dict(skin='middleage_caucasian_male', m=(.35, .9, .75), tone=(.86, .8, .76), hair='#2b1d15', beard='full', eye='#4a3320', soot=1,
                s={'head/head-square': .7, 'chin/chin-width': .8, 'nose/nose-scale-horiz': .9, 'nose/nose-volume': .6, 'nose/nose-nostrils-width': .5, 'forehead/forehead-nubian': -.4, 'neck/neck-scale-horiz': .5, '*eyes/eye-height2': -.6, 'head/head-fat': .3}),
    'jindra': dict(skin='middleage_caucasian_male', mix='young_caucasian_male', m=(.2, .3, -.45), tone=(.92, .88, .85), hair='#6b3a1e', beard='stache', eye='#5c6f6c', scar=1,
                   s={'head/head-rectangular': .5, 'nose/nose-scale-vert': .4, 'nose/nose-hump': .8, 'nose/nose-width2': -.4, 'nose/nose-point': -.3, '*cheek/cheek-bones': .8, '*cheek/cheek-volume': -.7, 'chin/chin-prominent': .5, 'chin/chin-width': -.1, 'head/head-fat': -.6, '*eyes/eye-height2': -.4}),
    'matous': dict(skin='middleage_caucasian_male', m=(.3, 1, .25), tone=(.9, .82, .77), hair='#7a3f1d', beard='full', eye='#5c7a5a', scar=1,
                   s={'head/head-square': .8, 'chin/chin-prominent': .7, 'chin/chin-width': .7, 'chin/chin-cleft': .5, 'nose/nose-hump': .5, 'nose/nose-scale-horiz': .5, 'nose/nose-compression-compress': .3, '*cheek/cheek-bones': .5, 'forehead/forehead-trans': .3, '*eyes/eye-height2': -.7, 'neck/neck-scale-horiz': .6}),
    'bernard': dict(skin='old_caucasian_male', mix='middleage_caucasian_male', mk=.3, m=(.62, .3, 0), tone=(.92, .88, .85), hair='#8d867c', beard='full', eye='#60747c',
                    s={'head/head-rectangular': .5, 'nose/nose-scale-vert': .5, 'nose/nose-scale-depth': .4, 'nose/nose-hump': .5, '*cheek/cheek-volume': -.4, '*eyes/eye-bag': .6, 'mouth/mouth-angles': -.5, '*eyes/eye-height2': -.4}),
}

ROT = np.array([[.8, .6, 0], [-.48, .64, .6], [.36, -.48, .8]])
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255


def noise(P, f, seed=0):  # hladký šum v prostoru
    p = P * f + seed * 13.7
    i = np.floor(p).astype(np.int64)
    t = p - i
    t = t * t * (3 - 2 * t)
    h = lambda a: (np.sin(a[..., 0] * 127.1 + a[..., 1] * 311.7 + a[..., 2] * 74.7) * 43758.5453) % 1
    r = 0
    for c in range(8):
        o = np.array([c & 1, c >> 1 & 1, c >> 2])
        r = r + h(i + o) * np.prod(np.where(o, t, 1 - t), axis=-1)
    return r


def main():
    R = B['regions']
    F, U, UV = B['faceVerts'].reshape(-1, 4).astype(int), B['faceUVs'].reshape(-1, 4).astype(int), B['uvs'].reshape(-1, 2)
    keep = np.isin(R[F], [0, 1]).all(1)
    F, U = F[keep], U[keep]
    # skupiny podle ostrovů v původní textuře: tvář, dutina úst, krk, oční důlky
    c = UV[U].mean(1)
    kind = np.where(c[:, 0] < .2, 3, np.where(c[:, 1] > .85, 2, np.where(c[:, 1] < .142, 1, 0)))
    # poloha: všechny hlavy mají oči na stejném místě
    eyes = lambda P: (P[META['joints']['eye.L____head']].mean(0) + P[META['joints']['eye.R____head']].mean(0)) / 2

    def game(P, O):
        q = (P - O) * .1 * .985
        return np.stack([-q[:, 0], q[:, 1] + .005, -q[:, 2] - .0725], 1)
    shapes, eye = {}, {}
    em, E = pack('proxies/eyes_high-poly.pack')
    for n, f in FACES.items():
        P = macro(*f['m'])
        for k, v in f['s'].items():
            P = P + slider(k, v)
        O = eyes(P)
        shapes[n] = game(P, O)
        S = np.array([abs(P[a][i] - P[b][i]) / d for i, (a, b, d) in enumerate(em['scale'])])
        V = game((P[E['refs'].reshape(-1, 3)] * E['weights'].reshape(-1, 3)[..., None]).sum(1) + E['offsets'].reshape(-1, 3) * S, O)
        V = V[V[:, 0] > 0]
        r = (V[:, 0].max() - V[:, 0].min()) / 2
        eye[n] = [round(float(x), 5) for x in (V[:, 0].mean(), (V[:, 1].max() + V[:, 1].min()) / 2, V[:, 2].min() + r, r)]
    N0 = shapes['hrac']
    X = lambda *a: sum(target('expression/units/caucasian/' + n, k) for n, k in a) * .1 * .985 * np.array([-1, 1, -1])
    morphs = [X(('eye-left-closure', 1), ('eye-right-closure', 1)), X(('mouth-open', 1), ('mouth-retraction', .25)),
              X(('eyebrows-left-down', 1), ('eyebrows-right-down', 1), ('nose-compression', .5), ('eye-left-slit', .35), ('eye-right-slit', .35))]
    # nové uv: úhel kolem hlavy a výška nad středem, vpředu hustší
    C = np.array([0, -.03, -.012])
    tt = np.linspace(-1, 1, 4001)
    warp = tt * .5 + tt ** 3 * .5

    def polar(P):
        d = P - C
        th = np.arctan2(d[:, 0], -d[:, 2])
        el = np.arctan2(d[:, 1], np.hypot(d[:, 0], d[:, 2]))
        return th, el
    th, el = polar(N0)
    u = np.interp(np.clip(th / TH, -1, 1), warp, tt) * .5 + .5
    v = np.clip(el / np.radians(158) + .5, 0, 1)
    global ALLK
    ALLK = kind
    keepf = (kind != 3) & ((np.abs(th[F]) < TH).all(1) | (kind == 1)) & (~((N0[F][:, :, 1].min(1) < -.17)))
    F, U, kind = F[keepf], U[keepf], kind[keepf]
    tris = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])
    tuv = np.concatenate([U[:, [0, 1, 2]], U[:, [0, 2, 3]]])
    tk = np.concatenate([kind, kind])
    allF = B['faceVerts'].reshape(-1, 4).astype(int)[keep]
    lids = np.intersect1d(np.unique(allF[ALLK == 3]), np.unique(F[kind == 0]))  # okraj víček
    used, inv = np.unique(np.stack([tris, np.repeat(tk[:, None] == 1, 3, 1)], -1).reshape(-1, 2), axis=0, return_inverse=True)
    inv = inv.reshape(-1, 3)
    ids, inner = used[:, 0], used[:, 1] == 1
    uv = np.stack([np.where(inner, .004, u[ids]), np.where(inner, .004, v[ids])], 1)
    print('vrcholů', len(ids), 'trojúhelníků', len(inv))
    # rasterizace: pro každý bod nové textury poloha na hlavě a místo v původní textuře
    S = RES
    src, idx = np.full((S, S, 2), -1., np.float32), np.full((S, S), -1, np.int32)
    bary = np.zeros((S, S, 3), np.float32)
    rad = np.linalg.norm(N0[tris] - C, axis=2).mean(1)
    for t in sorted(np.where(tk != 1)[0], key=lambda t: rad[t]):  # dál od středu hlavy přepisuje (nos před tváří)
        q = np.stack([u[tris[t]] * S, (1 - v[tris[t]]) * S], 1)
        x0, y0 = np.floor(q.min(0)).astype(int) - 1
        x1, y1 = np.ceil(q.max(0)).astype(int) + 1
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, S - 1), min(y1, S - 1)
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
        (ax, ay), (bx, by), (cx, cy) = q
        D = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(D) < 1e-9:
            continue
        a = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / D
        b = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / D
        w = np.stack([a, b, 1 - a - b], -1)
        m = (w > -.07).all(-1)
        yy, xx, wm = (gy[m] - .5).astype(int), (gx[m] - .5).astype(int), np.clip(w[m], 0, 1)
        wm = wm / wm.sum(-1, keepdims=True)
        idx[yy, xx] = t
        bary[yy, xx] = wm
        src[yy, xx] = (UV[tuv[t]][None] * wm[..., None]).sum(1)
    hole = idx < 0
    yy, xx = np.mgrid[0:S, 0:S]
    cache = {}

    def skin(n):
        if n not in cache:
            cache[n] = np.asarray(Image.open(os.path.join(SRC, 'textures', f'skin_{n}.jpg')).convert('RGB')).astype(np.float32) / 255
        im = cache[n]
        H, W = im.shape[:2]
        fx, fy = np.clip(src[..., 0] * W - .5, 0, W - 1.001), np.clip((1 - src[..., 1]) * H - .5, 0, H - 1.001)
        ix, iy = fx.astype(int), fy.astype(int)
        kx, ky = (fx - ix)[..., None], (fy - iy)[..., None]
        return (im[iy, ix] * (1 - kx) + im[iy, ix + 1] * kx) * (1 - ky) + (im[iy + 1, ix] * (1 - kx) + im[iy + 1, ix + 1] * kx) * ky

    LM = {}
    for n, f in FACES.items():
        P = shapes[n]
        W3 = (P[tris[np.maximum(idx, 0)]] * bary[..., None]).sum(2)
        c = skin(f['skin'])
        if 'mix' in f:
            c = c * (1 - f.get('mk', .4)) + skin(f['mix']) * f.get('mk', .4)
        lin = c ** 2.2 * np.array(f['tone'])
        # jemná struktura pleti z fotky o trochu výraznější
        L = lin.mean(-1)
        sm = np.asarray(Image.fromarray((np.clip(L, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5))).astype(np.float32) / 255
        lin *= (1 + np.clip((L - sm) / (sm + .02), -.5, .5) * .55)[..., None]
        x, y, z = np.abs(W3[..., 0]), W3[..., 1], W3[..., 2]
        mouth, nose, chin = MOUTH(P), NOSE(P), CHIN(P)
        LM[n] = [round(float(q), 5) for q in (mouth, nose, chin)]
        n1, n2, n3 = noise(W3, 60, 3), noise(W3, 240, 5), noise(W3, 900, 7)
        lin *= (.9 + .12 * n1 + .1 * n2)[..., None]
        red = np.exp(-(x / .02) ** 2 - ((y - nose - .012) / .014) ** 2) * .5 + np.exp(-((x - .045) / .02) ** 2 - ((y - nose - .008) / .018) ** 2) * .4
        lin *= 1 + (np.array([1.12, .84, .8]) - 1) * (red * (z < -.03))[..., None]
        d = BEARD(x, y, z, f['beard'], mouth, nose, chin)
        hair = rgb(f['hair']) ** 2.2
        t = ss(.008, .05, x)
        b = ss(.007, .012, x) * ss(.052, .044, x) * np.exp(-((y - BROW - .0032 * np.sin(t * 2.5) + .002 * t) / (.0036 - .0014 * t)) ** 2) * (z < -.03) * (.35 + .5 * n2 + .5 * (n3 - .3))
        b = np.clip(b * .75, 0, .85)[..., None]
        lin = lin * (1 - b) + hair * .7 * b
        k = {'full': .8, 'short': .72, 'stache': .75, 'stubble': .34}[f['beard']]
        a = np.clip(d * k * (.55 + .5 * n2 + .55 * (n3 - .3)), 0, .92)[..., None]
        lin = lin * (1 - a) + hair * .8 * a
        if f.get('freckles'):
            q = ss(.56, .7, noise(W3, 330, 9) * .6 + noise(W3 @ ROT, 560, 2) * .4) * np.exp(-((x - .022) / .034) ** 2 - ((y - nose - .012) / .02) ** 2) * (z < -.03)
            lin *= 1 + (np.array([.78, .6, .5]) - 1) * (q * .8)[..., None]
        if f.get('soot'):
            q = ss(.5, .82, noise(W3, 34, 4)) * .6
            lin = lin * (1 - q[..., None] * .8) + np.array([.02, .015, .012]) * q[..., None] * .8
        if f.get('scar'):
            t = np.clip((y + .044) / .04, 0, 1)
            q = np.exp(-(((W3[..., 0] - (.052 - .012 * t) - .0012 * np.sin(y * 420)) / .0011) ** 2)) * ss(-.046, -.042, y) * ss(-.004, -.008, y) * (z < -.03)
            e = np.exp(-(((W3[..., 0] - (.052 - .012 * t)) / .0034) ** 2)) * ss(-.048, -.042, y) * ss(-.002, -.008, y) * (z < -.03)
            lin = lin * (1 + (np.array([.92, .62, .58]) - 1) * (e * .6)[..., None])
            lin = lin * (1 - q[..., None] * .7) + np.array([.62, .42, .36]) * q[..., None] * .7
        out = np.clip(lin, 0, 1) ** (1 / 2.2)
        # díry vyplnit nejbližší barvou
        im = Image.fromarray((out * 255).astype(np.uint8))
        m = Image.fromarray(((~hole) * 255).astype(np.uint8))
        for _ in range(24):
            b2, m2 = im.filter(ImageFilter.BoxBlur(3)), m.filter(ImageFilter.BoxBlur(3))
            A, M, A2, M2 = np.asarray(im).astype(np.float32), np.asarray(m) > 0, np.asarray(b2).astype(np.float32), np.asarray(m2).astype(np.float32)
            Z = (~M) & (M2 > 3)
            # rozmazaný obraz počítá i s prázdnem (černá), proto vydělit pokrytím
            Bk = np.asarray(Image.fromarray(np.where(M[..., None], A, 0).astype(np.uint8)).filter(ImageFilter.BoxBlur(3))).astype(np.float32)
            A = A.copy()
            A[Z] = np.clip(Bk[Z] / (M2[Z][:, None] / 255), 0, 255)
            M = M | Z
            im, m = Image.fromarray(A.astype(np.uint8)), Image.fromarray((M * 255).astype(np.uint8))
        A = np.asarray(im).copy()
        A[-10:, :10] = (52, 14, 12)  # dutina úst
        p = os.path.join(HRA, 'tex', f'tvar_{n}.webp')
        Image.fromarray(A).save(p, quality=82, method=6)
        print(p[-18:], os.path.getsize(p) // 1024, 'kB', 'ústa/nos/brada', LM[n], 'oko', eye[n])
    lash = []  # okraj horního víčka jako seřazené body, z nich rostou řasy
    for sd in (-1, 1):
        e = [i for i in np.where(np.isin(ids, lids) & ~inner)[0] if N0[ids[i], 0] * sd > 0]
        ey = eye['hrac']
        up = [i for i in e if N0[ids[i], 1] > ey[1] - .001]
        lash.append([int(i) for i in sorted(up, key=lambda i: abs(N0[ids[i], 0]))])
    print('řasy', [len(l) for l in lash])
    q = 2e5
    data = [inv.astype('<u2').tobytes(), np.round(uv * 65535).astype('<u2').tobytes()]
    data += [np.round(shapes[n][ids] * q).clip(-32767, 32767).astype('<i2').tobytes() for n in FACES] + [np.round(m[ids] * q).astype('<i2').tobytes() for m in morphs]
    b = b''.join(data)
    info = dict(v=len(ids), t=len(inv), q=q, inner=int(inner.sum()), eye=eye, lm=LM, brow=BROW, lash=lash, faces=list(FACES))
    with open(os.path.join(HRA, 'js', 'hlavy.js'), 'w', encoding='utf-8') as f:
        f.write("'use strict';\n// Vytvořil nastroje/hlavy.py z dat MakeHuman (CC0): síť hlavy, tvary obličejů, mrknutí, ústa a zamračení.\nconst HLAVY = " + json.dumps(info, separators=(',', ':')) + ";\nHLAVY.b = '" + base64.b64encode(b).decode() + "';\n")
    print('hlavy.js', os.path.getsize(os.path.join(HRA, 'js', 'hlavy.js')) // 1024, 'kB')


def front(P, y0, y1, w=.004):  # obrys tváře uprostřed: výška a hloubka
    m = (np.abs(P[:, 0]) < w) & (P[:, 1] > y0) & (P[:, 1] < y1) & (P[:, 2] < -.05)
    return P[m]


def MOUTH(P):
    i = META['joints']['oris05____head']
    j = META['joints']['oris01____head']
    return (P[i, 1].mean() + P[j, 1].mean()) / 2


def NOSE(P):  # špička nosu
    q = front(P, -.06, .0)
    return q[q[:, 2].argmin(), 1]


def CHIN(P):
    q = front(P, -.15, MOUTH(P) - .022)
    return q[q[:, 2].argmin(), 1]


def BEARD(a, y, z, kind, mouth, nose, chin):  # hustota vousů 0 až 1
    if kind == 'none':
        return np.zeros_like(a)
    h = mouth - chin  # výška mezi ústy a bradou
    line = mouth + .006 + (.052) * ss(.03, .074, a)
    jaw = ss(line + .004, line - .009, y) * (1 - ss(.028, .022, a) * ss(mouth - h * .42, mouth - h * .3, y)) * ss(chin - .045, chin - .02, y)
    top = nose - .0125
    mus = ss(top, top - .0025, y) * ss(mouth + .0025, mouth + .005, y) * ss(.036, .028, a)
    side = ss(.021, .026, a) * ss(.04, .033, a) * ss(mouth + .012, mouth, y) * ss(mouth - h, mouth - h * .5, y)
    soul = ss(.008, .004, a) * ss(mouth - h * .33, mouth - h * .4, y) * ss(mouth - h * .8, mouth - h * .6, y)
    jaw = np.where(z < .035, jaw, 0) * ss(.04, .01, z)
    if kind == 'stache':
        return np.maximum(np.maximum(mus, soul * .8), np.maximum(jaw, side) * .22)
    return np.maximum(np.maximum(jaw, mus), np.maximum(soul, side))


if __name__ == '__main__':
    main()
