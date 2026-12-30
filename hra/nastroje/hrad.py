"""Hrad na skále za arénou: vymodeluje ho a nasvítí zvlášť ze šesti stran stejně jako stromy (les.py).

  python hrad.py kresli <složka> [vzorků] [měřítko]   # -> hrad.exr + hrad.json (okna a žerdě)
  python hrad.py uloz <složka> <hra/tex>              # -> hrad_c.webp, hrad_a.webp, hrad_b.webp
Místa oken a žerdí z hrad.json jsou opsaná v js/krajina.js (OKNA, ZERDE).
Obraz je kreslený ze středu arény, takže na svém místě sedí přesně do výhledu. x vpravo, y od diváka, z nahoru.
"""
import sys, math, os, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import les

D, EYE = 118, 1.7            # vzdálenost od středu arény, výška očí
W, HH, Z0 = 108, 58.05, 5.   # výřez v rovině hradu (metry)
PX, PY = 2048, 1100
B = 21.                      # výška nádvoří nad arénou


def arch(w, h, kind, n=7):
    """Obrys otvoru: 'o' obdélník, 'g' lomený oblouk, 'r' půlkruh."""
    a = w / 2
    if kind == 'o': return np.array([[-a, 0], [a, 0], [a, h], [-a, h]])
    if kind == 'r': t = np.linspace(0, math.pi, 2 * n); return np.r_[[[-a, 0], [a, 0]], np.c_[a * np.cos(t), h - a + a * np.sin(t)]]
    R = w * 1.05; k = math.acos((R - a) / R); t = np.linspace(0, k, n); s = h - R * math.sin(k); q = np.c_[-(R - a) + R * np.cos(t), s + R * np.sin(t)]; return np.r_[[[-a, 0], [a, 0]], q, (q * [-1, 1])[::-1][1:]]


class Kus:
    """Jedna budova: tvary podle materiálu, otvory a okna. Souřadnice místní, rot kolem svislé osy."""
    def __init__(s, x, y, z=B, rot=0): s.o = np.array([x, y, z]); s.c, s.s = math.cos(rot), math.sin(rot); s.g = {}; s.cut = []; s.win = []
    def T(s, V): V = np.asarray(V, float); return np.c_[V[:, 0] * s.c - V[:, 1] * s.s, V[:, 0] * s.s + V[:, 1] * s.c, V[:, 2]] + s.o
    def add(s, m, V, F): L = s.g.setdefault(m, [[], [], 0]); L[0].append(s.T(V)); L[1] += [[i + L[2] for i in f] for f in F]; L[2] += len(V); return s
    def box(s, m, x, y, z, w, d, h, r=0, tap=0):
        a, b = w / 2, d / 2; V = np.array([[-a, -b, 0], [a, -b, 0], [a, b, 0], [-a, b, 0], [-a + tap, -b + tap, h], [a - tap, -b + tap, h], [a - tap, b - tap, h], [-a + tap, b - tap, h]]); c, q = math.cos(r), math.sin(r); V = np.c_[V[:, 0] * c - V[:, 1] * q, V[:, 0] * q + V[:, 1] * c, V[:, 2]] + [x, y, z]
        return s.add(m, V, [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]])
    def valec(s, m, x, y, prof, n=40):
        t = np.arange(n) / n * 2 * math.pi; V = np.concatenate([np.c_[x + r * np.cos(t), y + r * np.sin(t), np.full(n, z)] for z, r in prof]); F = [[k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i] for k in range(len(prof) - 1) for i in range(n)]; F.append(list(range(n))[::-1]); F.append([(len(prof) - 1) * n + i for i in range(n)]); return s.add(m, V, F)
    def sedlo(s, m, x, y, z, w, d, h, over=.5, th=.3):  # sedlová střecha s hřebenem podél x
        a, b = w / 2 + over * .3, d / 2 + over; k = h / (d / 2); e = -over * k * .55
        for g in (-1, 1): V = np.array([[-a, g * b, e], [a, g * b, e], [a, 0, h], [-a, 0, h]]); n = np.array([0, g * h, d / 2]); n = n / np.linalg.norm(n) * th; s.add(m, np.r_[V, V + n] + [x, y, z], [[0, 1, 2, 3], [7, 6, 5, 4], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]])
        return s.box('drevo', x, y, z + h + th * .6, w + over * .6, .35, .3)
    def stan(s, m, x, y, z, w, d, h, over=.6, rid=0):  # stanová nebo valbová střecha, u okapu mírně ohnutá
        a, b = w / 2 + over, d / 2 + over; L = [(1, -over * .9), (.8, h * .13), (.4, h * .55), (0, h)]; V = []
        for k, q in L: V += [[-a * k - rid / 2 * (1 - k), -b * k, q], [a * k + rid / 2 * (1 - k), -b * k, q], [a * k + rid / 2 * (1 - k), b * k, q], [-a * k - rid / 2 * (1 - k), b * k, q]]
        F = [[i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j] for i in range(3) for j in range(4)] + [[3, 2, 1, 0]]; s.add(m, np.array(V) + [x, y, z], F); s.box('kov', x, y, z + h - .3, .16, .16, 1.5); return s
    def otvor(s, x, z, w, h, kind='g', face=(0, -1), off=0, deep=.7, ram=.2, sv=1):  # okno: výřez, tmavé sklo a kamenný rám; face = kam kouká, off = vzdálenost stěny od středu
        P = arch(w, h, kind); n = np.array(face, float); u = np.array([-n[1], n[0]]); f = lambda q, t: np.c_[np.outer(q[:, 0] + x, u) + n * (off + t), q[:, 1] + z]; k = len(P)
        A, C = s.T(f(P, .3)), s.T(f(P, -deep)); s.cut.append((np.r_[A, C], [[i, k + i, k + (i + 1) % k, (i + 1) % k] for i in range(k)] + [list(range(k))], [list(range(2 * k - 1, k - 1, -1))]))
        if ram: Q = (P - [0, h / 2]) * [(w + 2 * ram) / w, (h + 2 * ram) / h] + [0, h / 2]; V = np.r_[f(P, .07), f(Q, .07), f(P, -.2), f(Q, -.05)]; s.add('ram', V, [[i, k + i, k + (i + 1) % k, (i + 1) % k] for i in range(k)] + [[k + i, 3 * k + i, 3 * k + (i + 1) % k, k + (i + 1) % k] for i in range(k)] + [[i, (i + 1) % k, 2 * k + (i + 1) % k, 2 * k + i] for i in range(k)])
        if w > .95 and kind != 'r':  # prut a příčka v okně
            for q, r in ((np.array([[-.05, 0], [.05, 0], [.05, h * .97], [-.05, h * .97]]), 0), (np.array([[-w / 2, h * .58], [w / 2, h * .58], [w / 2, h * .58 + .1], [-w / 2, h * .58 + .1]]), 0)): s.add('ram', np.r_[f(q, -.18), f(q, -.3)], [[0, 1, 2, 3], [0, 4, 5, 1], [1, 5, 6, 2], [3, 2, 6, 7], [0, 3, 7, 4]])
        if sv and face[1] < -.3: s.win.append([*s.T(f(np.array([[0, h * .45]]), -deep * .5))[0], w * .8, h * .8])
        return s
    def zuby(s, m, pts, z, t=.8, h=1.35, w=1.15, gap=.95, closed=False):  # cimbuří podél lomené čáry
        P = [np.array(p, float) for p in pts] + ([np.array(pts[0], float)] if closed else [])
        for a, b in zip(P[:-1], P[1:]):
            L = np.linalg.norm(b - a); d = (b - a) / L; r = math.atan2(d[1], d[0]); n = max(1, round(L / (w + gap))); st = L / n; c = (a + b) / 2; s.box(m, *c, z - .1, L, t, .75, r)
            for i in range(n): q = a + d * st * (i + .5); s.box(m, *q, z + .6, st * .55, t, h, r); s.box('ram', *q, z + .6 + h, st * .55 + .14, t + .16, .14, r)
        return s
    def konzoly(s, m, pts, z, out=.55, step=.95, closed=True):
        P = [np.array(p, float) for p in pts] + ([np.array(pts[0], float)] if closed else [])
        for a, b in zip(P[:-1], P[1:]):
            L = np.linalg.norm(b - a); d = (b - a) / L; n = max(2, round(L / step)); r = math.atan2(d[1], d[0])
            for i in range(n + 1): q = a + d * L * i / n; s.box(m, *q, z - .55, .32, out * 2, .55, r); s.box(m, *q, z - 1., .32, out * 1.3, .45, r)
        return s


def ctverec(w, d): a, b = w / 2, d / 2; return [(-a, -b), (a, -b), (a, b), (-a, b)]
def kruh(r, n=16): return [(r * math.cos(i / n * 6.2832), r * math.sin(i / n * 6.2832)) for i in range(n)]


def hrad():
    K = []; Z = []; new = lambda *a, **k: K.append(Kus(*a, **k)) or K[-1]; F, L, R = (0, -1), (-1, 0), (1, 0)
    # velká věž: hranolová, omítnutá, s nárožními věžičkami
    k = new(6, 10, B, .22); w = 11.5; h = 27; k.box('omitka', 0, 0, -6, w + 1.2, w + 1.2, 8, 0, .6).box('omitka', 0, 0, 1.9, w, w, h - 1.9)
    for i, z in enumerate((4.5, 9.2, 14, 18.8)):
        for x in ((-2.6, 2.6) if i != 1 else (0,)): k.otvor(x, z, 1.15 if i > 1 else .8, 2.3 if i > 1 else 1.7, 'g', F, w / 2)
        k.otvor(-.8, z + .4, .95, 2., 'g', L, w / 2).otvor(1.6, z + .4, .95, 2., 'g', R, w / 2)
    k.konzoly('kamen', ctverec(w, w), h); k.box('kamen', 0, 0, h, w + 1.2, w + 1.2, .5); k.box('omitka', 0, 0, h + .5, w + .9, w + .9, 3)
    for x in (-3.6, -1.2, 1.2, 3.6): k.otvor(x, h + 1.3, .8, 1.35, 'o', F, w / 2 + .45, .5, .1); k.otvor(x, h + 1.3, .8, 1.35, 'o', L, w / 2 + .45, .5, .1, 0)
    k.stan('taska', 0, 0, h + 3.5, w + .9, w + .9, 12, .5, 1.5); Z.append(k.T([[0, 0, h + 16.6]])[0].tolist())
    for x in (-1, 1):
        for y in (-1, 1): q = w / 2 + .35; k.valec('omitka', x * q, y * q, [(h - 2.6, .25), (h - .6, 1.25), (h + 5.4, 1.25), (h + 5.4, 1.4), (h + 5.7, 1.4)], 20); k.valec('taska', x * q, y * q, [(h + 5.5, 1.75), (h + 6.6, 1.2), (h + 10, .06)], 20); k.box('kov', x * q, y * q, h + 9.9, .1, .1, 1)
        k.otvor(x * (w / 2 + .35), h + 3.2, .42, 1.2, 'o', F, w / 2 + 1.55, .5, 0)
    for z in (6.2, 12.8): k.box('drevo', 2.9, -w / 2 - .8, z + 9.9, 2.3, 1.5, .25) if z > 10 else None  # prevét
    k.box('drevo', 2.9, -w / 2 - .75, 23, 2.1, 1.4, 2.4); k.sedlo('sindel', 2.9, -w / 2 - .75, 25.4, 1.9, 1.6, .9, .25, .12)
    # palác s arkýřem a vikýři
    k = new(-15.5, 7, B + 5.5, -.1); w, d, h = 25, 10, 12.5; k.box('omitka2', 0, 0, -7, w, d, h + 7); k.box('kamen', 0, -.05, -7, w + .5, d + .6, 7.6)
    for x in np.arange(-10.5, 11, 3.5): k.otvor(x, 7.6, 1.35, 2.9, 'g', F, d / 2); k.otvor(x, 3., 1.05, 1.9, 'o', F, d / 2) if abs(x - 3.5) > .1 else None
    for x in (-8.7, -1.8, 5.2): k.box('kamen', x, -d / 2 - .55, -7, 1.1, 1.6, 13, 0, .16)
    k.box('omitka', 3.5, -d / 2 - .9, 4.6, 3, 2, 6.3); k.box('kamen', 3.5, -d / 2 - .7, 3.4, 2.2, 1.5, 1.2, 0, -.35); [k.otvor(3.5 + q, 6.6, .75, 2.4, 'g', F, d / 2 + 1.9, .6, .1) for q in (-.75, .75)]; k.stan('taska', 3.5, -d / 2 - .9, 10.9, 3, 2, 3.4, .25)
    k.sedlo('taska', 0, 0, h, w - 1.2, d, 9.6, .7)
    for g in (-1, 1):  # stupňovité štíty
        for i in range(7): q = d * (1 - i / 7) + .5; k.box('omitka2', g * (w / 2 - .35), 0, h + i * 1.55 - .1, .75, q, 1.65); k.box('ram', g * (w / 2 - .35), 0, h + i * 1.55 + 1.5, .95, q + .15, .14)
    for x in (-8, -2.6, 8.2): k.box('drevo', x, -3.1, h + 1.9, 1.7, 2.6, 2.1); k.otvor(x, h + 2.4, .8, 1.1, 'o', F, 4.4, .4, .08); k.sedlo('taska', x, -3., h + 3.9, 1.5, 2., 1.5, .3, .15)
    for x in (-5.3, 6.2): k.box('kamen', x, 1.4, h + 6, 1.2, 1., 5.6); k.box('ram', x, 1.4, h + 11.6, 1.5, 1.3, .3)
    # kaple
    k = new(20.5, 5, B + 4.5, .12); w, d, h = 12, 8, 9.5; k.box('omitka', 0, 0, -8, w, d, h + 8)
    for x in (-3.6, 0, 3.6): k.otvor(x, 2.2, 1.35, 5.4, 'g', F, d / 2)
    for x in (-5.6, -1.8, 1.8, 5.6): k.box('kamen', x, -d / 2 - .6, -8, .9, 1.5, 15, 0, .14); k.sedlo('ram', x, -d / 2 - .5, 6.9, .7, .8, .7, .1, .1)
    k.sedlo('bridlice', 0, 0, h, w - .5, d, 8, .5); [k.box('omitka', g * (w / 2 - .2), 0, h - .1, .5, d * (1 - i / 9), .95) and k.box('omitka', g * (w / 2 - .2), 0, h + i * .9, .5, d * (1 - i / 9) + .2, .95) for g in (-1, 1) for i in range(9)]
    k.box('drevo', -1, 0, h + 7, 1.7, 1.7, 2.6); k.stan('bridlice', -1, 0, h + 9.6, 1.7, 1.7, 6.5, .3)
    # okrouhlá věž s dřevěným podsebitím
    k = new(-32.5, 3, B, 0); r = 4.3; h = 20; k.valec('kamen', 0, 0, [(-12, r + 1), (-3, r + .55), (0, r + .15), (h, r)])
    for i, (a, z) in enumerate(((-.5, 4), (.25, 8.5), (-.15, 13), (.45, 16.5))): n = (math.sin(a), -math.cos(a)); k.otvor(0, z, .5, 1.6, 'o', n, r + .02, .9, .14)
    k.konzoly('drevo', kruh(r, 18), h, .9, 3); k.valec('drevo', 0, 0, [(h, r + 1.1), (h + 2.9, r + 1.1)], 28); [k.otvor(0, h + 1.2, .55, .75, 'o', (math.sin(a), -math.cos(a)), r + 1.08, .4, 0, 0) for a in np.arange(-1.3, 1.4, .43)]
    k.valec('sindel', 0, 0, [(h + 2.6, r + 1.9), (h + 4.2, r + .9), (h + 13.4, .08)]); k.box('kov', 0, 0, h + 13.2, .15, .15, 1.6); Z.append(k.T([[0, 0, h + 14.6]])[0].tolist())
    # štíhlá věž u kaple
    k = new(31.5, 9, B, 0); r = 3.1; h = 21; k.valec('omitka2', 0, 0, [(-12, r + .7), (0, r + .1), (h, r)]); k.konzoly('kamen', kruh(r, 14), h, .5, 3); k.valec('kamen', 0, 0, [(h, r + .55), (h + .6, r + .55)]); k.zuby('kamen', kruh(r + .3, 14), h + .5, .45, 1.1, .75, .6, True); k.valec('bridlice', 0, 0, [(h + 1.4, r - .3), (h + 2.4, r - .9), (h + 8.6, .06)]); [k.otvor(0, z, .5, 1.5, 'g', (math.sin(a), -math.cos(a)), r + .03, .7, .12) for a, z in ((-.3, 5), (.35, 10), (-.1, 15.5))]; k.box('kov', 0, 0, h + 8.5, .1, .1, 1.3); Z.append(k.T([[0, 0, h + 9.6]])[0].tolist())
    # domy na nádvoří: za hradbou jsou vidět střechy
    for x, y, w, d, h, m, r in ((-2.8, -3, 8, 6, 7, 'sindel', .1), (13.5, -4.5, 9, 6, 6.4, 'taska', -.06), (-24, -3.2, 8, 5.5, 6.2, 'sindel', .06), (28, -2.5, 6, 5, 6, 'taska', .2)):
        k = new(x, y, B + 2.6, r); k.box('hrazdeni', 0, 0, -5, w, d, 5.1); k.box('hrazdeni', 0, 0, 0, w, d, h); k.sedlo(m, 0, 0, h, w, d, 4.6, .6); k.otvor(-w * .22, h - 2.1, .75, 1.1, 'o', F, d / 2, .4, .08); k.otvor(w * .22, h - 2.1, .75, 1.1, 'o', F, d / 2, .4, .08); k.box('kamen', w * .3, .6, h + 2, .9, .8, 4)
    # hradba s baštami a branskou věží
    C = [(-41, -1.5, 17.5), (-31, -8, 18), (-19, -11.5, 18.4), (-7, -13.3, 18.6), (4, -13.6, 18.6), (13.6, -13, 18.2), (24, -10.5, 17.6), (34, -6, 17), (42, 2, 17)]
    for (x0, y0, z0), (x1, y1, z1) in zip(C[:-1], C[1:]):
        L_ = math.hypot(x1 - x0, y1 - y0); a = math.atan2(y1 - y0, x1 - x0); z = min(z0, z1); k = new((x0 + x1) / 2, (y0 + y1) / 2, z, a); hh = 7.6; k.box('kamen', 0, 0, -9, L_ + .4, 1.7, 9 + hh); k.box('kamen', 0, 0, -9, L_ + .4, 2.6, 8.4, 0, .3)
        for x in np.arange(-L_ / 2 + 2, L_ / 2 - 1, 3.1): k.otvor(x, 3.8, .22, 1.5, 'o', F, .85, .6, .13, 0)
        k.zuby('kamen', [(-L_ / 2, -.55), (L_ / 2, -.55)], hh, .55)
    for i, r, h, top in ((1, 3.1, 11.5, 'h'), (3, 2.7, 9.6, 'z'), (6, 3., 11, 'h'), (8, 3.3, 12.5, 'h'), (0, 2.9, 10.5, 'z')):
        x, y, z = C[i]; k = new(x, y - .4, z, 0); k.valec('kamen', 0, 0, [(-11, r + .9), (-1, r + .3), (0, r + .1), (h, r)]); [k.otvor(0, q, .24, 1.6, 'o', (math.sin(a), -math.cos(a)), r + .03, .6, .13, 0) for a, q in ((-.55, 3.2), (.5, 3.4), (0, 7), (-.8, 7.2), (.85, 6.8))]
        if top == 'z': k.konzoly('kamen', kruh(r, 14), h, .45, 3); k.valec('kamen', 0, 0, [(h, r + .5), (h + .5, r + .5)]); k.zuby('kamen', kruh(r + .25, 12), h + .4, .5, 1.2, .8, .7, True)
        else: k.valec('drevo', 0, 0, [(h, r + .7), (h + 2.1, r + .7)], 24); [k.otvor(0, h + .8, .5, .6, 'o', (math.sin(a), -math.cos(a)), r + .68, .3, 0, 0) for a in np.arange(-1.2, 1.3, .48)]; k.valec('sindel' if i != 6 else 'taska', 0, 0, [(h + 1.8, r + 1.4), (h + 3., r + .55), (h + 8.4, .06)], 28)
    k = new(8.8, -14.4, 17.6, .03); w = 8; h = 14; k.box('kamen', 0, 0, -8, w, 7.5, h + 8); k.otvor(0, 0, 3.2, 4.8, 'g', F, 3.75, 3.4, .4); k.add('drevo', np.array([[-1.7, -3.2, 0], [1.7, -3.2, 0], [1.7, -3.2, 5], [-1.7, -3.2, 5.]]), [[0, 1, 2, 3]])
    for x in (-2.3, 2.3): k.otvor(x, 8, .7, 1.7, 'g', F, 3.75, .6)
    k.box('erb', 0, -3.85, 6.6, 1.6, .2, 2); k.konzoly('kamen', ctverec(w, 7.5), h - .2, .5); k.box('kamen', 0, 0, h - .2, w + 1, 8.5, .6); k.zuby('kamen', ctverec(w + .5, 8), h + .4, .5, closed=True); k.stan('taska', 0, 0, h + 1.8, w - 1.3, 6.2, 6.4, .3, 1.6); Z.append(k.T([[0, 0, h + 9.4]])[0].tolist())
    for x in (-1.9, 1.9): k.valec('kamen', x * 2.05, -3.6, [(-9, 1.7), (0, 1.35), (h - 3, 1.3)], 20); k.valec('sindel', x * 2.05, -3.6, [(h - 3.1, 1.75), (h - .3, .06)], 20)
    # padací most
    k = new(8.8, -14.4, 17.6, .03); k.box('drevo', 0, -6.4, -.25, 3.4, 5.4, .25); [k.box('drevo', q, -6.4, .75, .14, 5.4, .14) for q in (-1.65, 1.65)]; [k.box('drevo', q, -4 - i * 2.4, -.2, .16, .16, 1.1) for i in range(3) for q in (-1.65, 1.65)]
    return K, Z


def sum2(x, y, sc, seed=0, okt=5):
    """Hladký šum v rovině."""
    rng = np.random.default_rng(seed); G = rng.uniform(-1, 1, (64, 64)); o = np.zeros_like(x); a = 1.; X, Y = x / sc, y / sc
    for _ in range(okt): i, j = np.floor(X).astype(int), np.floor(Y).astype(int); f, g = X - i, Y - j; f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g); q = lambda u, v: G[u % 64, v % 64]; o += a * ((q(i, j) * (1 - f) + q(i + 1, j) * f) * (1 - g) + (q(i, j + 1) * (1 - f) + q(i + 1, j + 1) * f) * g); a *= .5; X, Y = X * 2.03 + 7, Y * 2.03 + 3
    return o


def skala():
    x, y = np.meshgrid(np.linspace(-75, 75, 420), np.linspace(-62, 60, 360)); r = np.hypot(x / 45, np.where(y < 0, (y - 1) / 17.5, y / 34)); n = sum2(x, y, 14, 2); n2 = sum2(x, y, 4, 5); e = r + n * .05 + n2 * .02; t = np.clip((e - .93) / .32, 0, 1); z = (B - .6) * (1 - t * t * (3 - 2 * t)) + 3.5 * np.exp(-np.maximum(e - 1.1, 0) * 1.3) * t; st = (np.abs(np.modf(z / 3.1 + n * .8)[0]) - .5) * 1.5; z = z + st * np.sin(np.pi * np.clip(t, 0, 1)) + n2 * .45 * (t > .02) + n * .8 * t
    u = np.clip((-22.5 - y) / 34, 0, 1); cx = 8.9 + 10 * np.sin(u * 2.6) * u; zr = 17.35 - 13.5 * u; q = np.abs(x - cx); k = np.where(y < -22.5, np.clip((15 + n * 3.4 + n2 * 1.2 - q) / 11.5, 0, 1), 0); k = k * k * (3 - 2 * k); z = np.where((y < -22.5), np.maximum(z, z * (1 - k) + zr * k), z); z = np.where((np.abs(x - 8.8) < 3.4) & (y > -22.5) & (y < -17.6), np.minimum(z, 13.5), z); jit = np.sin(np.pi * np.clip(t, 0, 1)); y2 = y - sum2(x, z * 2, 5, 9) * 1.5 * jit; x2 = x + sum2(z * 2, y, 5, 11) * 1.1 * jit; V = np.c_[x2.ravel(), y2.ravel(), z.ravel()]; h, w = x.shape; i = np.arange(h * w).reshape(h, w); return V, np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4), z


# ---------- materiály ----------
def materialy(bpy):
    M = {}
    def zaklad(name):
        m = bpy.data.materials.new(name); m.use_nodes = True; T = m.node_tree; T.nodes.clear(); N = lambda t, **k: [(o := T.nodes.new('ShaderNode' + t)), [setattr(o, a, b) for a, b in k.items()]][0]; K = T.links.new
        def out(col, h=None, dist=.06, st=1.):
            d, o, v = N('BsdfDiffuse'), N('OutputMaterial'), N('OutputAOV'); v.aov_name = 'barva'; K(col, d.inputs[0]); K(col, v.inputs[0]); K(d.outputs[0], o.inputs[0])
            if h is not None: b = N('Bump'); b.inputs['Strength'].default_value = st; b.inputs['Distance'].default_value = dist; K(h, b.inputs['Height']); K(b.outputs[0], d.inputs['Normal'])
        M[name] = m; pos = N('NewGeometry').outputs['Position']
        def mapa(sx, sy, sz): q = N('Mapping'); q.inputs['Scale'].default_value = (sx, sy, sz); K(pos, q.inputs[0]); return q.outputs[0]
        def noise(v, s=1., det=5., r=.6): q = N('TexNoise'); q.inputs['Scale'].default_value = s; q.inputs['Detail'].default_value = det; q.inputs['Roughness'].default_value = r; K(v, q.inputs['Vector']); return q.outputs[0]
        def math_(op, a, b=0., c=0.):
            q = N('Math', operation=op)
            for i, x in enumerate((a, b, c)):
                if isinstance(x, (int, float)): q.inputs[i].default_value = x
                else: K(x, q.inputs[i])
            return q.outputs[0]
        def rampa(f, *st): q = N('ValToRGB'); e = q.color_ramp.elements; [e.new(.5) for _ in range(len(st) - 2)]; [(setattr(e[i], 'position', p), setattr(e[i], 'color', (*c, 1))) for i, (p, c) in enumerate(st)]; K(f, q.inputs[0]); return q.outputs[0]
        def mix(f, a, b, blend='MIX'):
            q = N('Mix', data_type='RGBA', blend_type=blend); I = [i for i in q.inputs if i.enabled]
            for s, x in zip(I, (f, a, b)):
                if isinstance(x, (int, float)): s.default_value = x
                elif isinstance(x, tuple): s.default_value = (*x, 1)
                else: K(x, s)
            return next(o for o in q.outputs if o.enabled)
        return N, K, out, pos, mapa, noise, math_, rampa, mix

    def zdivo(name, c1, c2, c3, malta, omit=None, patch=.5):
        N, K, out, pos, mapa, noise, mt, rampa, mix = zaklad(name); wob = N('VectorMath', operation='ADD'); nn = N('TexNoise'); nn.inputs['Scale'].default_value = 1.6; K(pos, nn.inputs['Vector']); sc = N('VectorMath', operation='SCALE'); K(nn.outputs[1], sc.inputs[0]); sc.inputs['Scale'].default_value = .22; K(pos, wob.inputs[0]); K(sc.outputs[0], wob.inputs[1]); mp = N('Mapping'); mp.inputs['Scale'].default_value = (1.7, 1.7, 3.1); K(wob.outputs[0], mp.inputs[0])
        v = N('TexVoronoi'); K(mp.outputs[0], v.inputs['Vector']); e = N('TexVoronoi', feature='DISTANCE_TO_EDGE'); K(mp.outputs[0], e.inputs['Vector']); sep = N('SeparateColor'); K(v.outputs['Color'], sep.inputs[0]); stone = rampa(sep.outputs[0], (0, c1), (.55, c2), (1, c3)); edge = rampa(e.outputs[0], (.0, (0, 0, 0)), (.09, (1, 1, 1))); fine = noise(pos, 7); col = mix(edge, malta, stone); col = mix(mt('MULTIPLY', fine, .55), col, (.03, .028, .024), 'MIX') if 0 else mix(.75, col, rampa(fine, (.25, (.55, .55, .55)), (.75, (1.35, 1.33, 1.3))), 'MULTIPLY'); hgt = mt('ADD', mt('MULTIPLY', edge, 1.), mt('MULTIPLY', fine, .8))
        big = noise(mapa(.16, .16, .16), 1.)
        if omit: q = noise(pos, .33, 8, .68); mask = rampa(q, (patch - .035, (0, 0, 0)), (patch + .02, (1, 1, 1))); pl = mix(.8, omit, rampa(noise(pos, 1.1, 8, .7), (.2, (.68, .67, .65)), (.8, (1.22, 1.21, 1.18))), 'MULTIPLY'); col = mix(mask, pl, col); hgt = mix(mask, mt('ADD', 1.5, mt('MULTIPLY', noise(pos, 5), .35)), hgt)
        streak = noise(mapa(1.5, 1.5, .1), 1., 4, .6); col = mix(.85, col, rampa(streak, (.3, (.5, .49, .47)), (.62, (1.12, 1.11, 1.09))), 'MULTIPLY'); col = mix(.8, col, rampa(big, (.3, (.76, .78, .74)), (.7, (1.18, 1.14, 1.06))), 'MULTIPLY')
        sz = N('SeparateXYZ'); K(pos, sz.inputs[0]); moss = mt('MULTIPLY', rampa(mt('ADD', mt('MULTIPLY', mt('SUBTRACT', 24., sz.outputs[2]), .1), mt('SUBTRACT', noise(pos, .8), .5)), (.35, (0, 0, 0)), (.8, (1, 1, 1))), .5); col = mix(moss, col, (.075, .085, .035)); out(col, hgt, .07)
    zdivo('kamen', (.3, .265, .205), (.44, .385, .295), (.55, .47, .345), (.46, .42, .34))
    zdivo('omitka', (.25, .21, .16), (.38, .33, .25), (.46, .39, .29), (.4, .37, .31), (.66, .57, .43), .56)
    zdivo('omitka2', (.25, .21, .16), (.38, .33, .25), (.46, .39, .29), (.4, .37, .31), (.62, .47, .31), .6)

    def krytina(name, cols, rh, cw, tma=.5):
        N, K, out, pos, mapa, noise, mt, rampa, mix = zaklad(name); s = N('SeparateXYZ'); K(pos, s.inputs[0]); r = mt('DIVIDE', mt('ADD', s.outputs[2], mt('MULTIPLY', noise(pos, .6, 2), .12)), rh); row = mt('FLOOR', r); fr = mt('FRACT', r); c = N('CombineXYZ'); K(mt('ADD', mt('DIVIDE', s.outputs[0], cw), mt('MULTIPLY', row, .5)), c.inputs[0]); K(mt('DIVIDE', s.outputs[1], cw), c.inputs[1]); K(mt('MULTIPLY', row, 1.7), c.inputs[2]); v = N('TexVoronoi'); v.inputs['Randomness'].default_value = .35; K(c.outputs[0], v.inputs['Vector']); sep = N('SeparateColor'); K(v.outputs['Color'], sep.inputs[0]); col = rampa(sep.outputs[0], *zip((0, .5, 1), cols)); col = mix(.8, col, rampa(fr, (0, (tma, tma, tma)), (.3, (1.05, 1.05, 1.05)), (1, (1.12, 1.12, 1.12))), 'MULTIPLY')
        col = mix(.8, col, rampa(noise(mapa(.9, .9, .25), .6, 6), (.3, (.62, .62, .6)), (.7, (1.2, 1.18, 1.14))), 'MULTIPLY'); col = mix(mt('MULTIPLY', rampa(noise(pos, .5, 7, .7), (.56, (0, 0, 0)), (.68, (1, 1, 1))), .55), col, (.1, .115, .05)); out(col, mt('ADD', mt('MULTIPLY', fr, -1.), mt('MULTIPLY', sep.outputs[1], .35)), .09)
    krytina('taska', ((.24, .075, .04), (.34, .115, .06), (.42, .17, .095)), .32, .24); krytina('sindel', ((.15, .12, .095), (.225, .19, .155), (.3, .265, .225)), .36, .18); krytina('bridlice', ((.09, .1, .115), (.13, .142, .16), (.18, .19, .205)), .28, .26)
    def prkna(name, a, b):
        N, K, out, pos, mapa, noise, mt, rampa, mix = zaklad(name); v = N('TexVoronoi', voronoi_dimensions='3D'); K(mapa(3.6, 3.6, .02), v.inputs['Vector']); sep = N('SeparateColor'); K(v.outputs['Color'], sep.inputs[0]); col = rampa(sep.outputs[0], (0, a), (1, b)); g = noise(mapa(9, 9, .7), 1., 4); col = mix(.8, col, rampa(g, (.25, (.6, .6, .6)), (.75, (1.25, 1.25, 1.25))), 'MULTIPLY'); out(col, mt('ADD', sep.outputs[1], g), .05)
    prkna('drevo', (.1, .07, .046), (.19, .145, .1))
    N, K, out, pos, mapa, noise, mt, rampa, mix = zaklad('hrazdeni'); s = N('SeparateXYZ'); K(pos, s.inputs[0]); b = mt('MAXIMUM', mt('LESS_THAN', mt('FRACT', mt('DIVIDE', s.outputs[0], 1.6)), .15), mt('LESS_THAN', mt('FRACT', mt('DIVIDE', s.outputs[2], 1.9)), .13)); out(mix(b, mix(.7, (.6, .52, .39), rampa(noise(pos, .9), (.3, (.7, .7, .7)), (.7, (1.2, 1.2, 1.2))), 'MULTIPLY'), (.1, .07, .045)), b, .08)
    for n, c in (('ram', (.55, .48, .36)), ('kov', (.05, .05, .05)), ('sklo', (.028, .03, .034))): N, K, out, pos, mapa, noise, mt, rampa, mix = zaklad(n); q = mix(.7, c, rampa(noise(pos, 2.5), (.3, (.72, .72, .72)), (.7, (1.2, 1.2, 1.2))), 'MULTIPLY'); out(q)
    N, K, out, pos, mapa, noise, mt, rampa, mix = zaklad('erb'); s = N('SeparateXYZ'); K(pos, s.inputs[0]); out(mix(mt('LESS_THAN', s.outputs[0], 8.8), (.75, .7, .58), (.5, .05, .05)))
    N, K, out, pos, mapa, noise, mt, rampa, mix = zaklad('skala'); s = N('SeparateXYZ'); K(N('NewGeometry').outputs['Normal'], s.inputs[0]); big = noise(pos, .35, 8, .65); v = N('TexVoronoi', feature='DISTANCE_TO_EDGE'); K(mapa(.55, .55, .9), v.inputs['Vector']); crack = rampa(v.outputs[0], (0, (.35, .35, .35)), (.12, (1, 1, 1))); rock = mix(.9, rampa(big, (.25, (.2, .175, .135)), (.5, (.36, .32, .245)), (.75, (.52, .46, .35))), crack, 'MULTIPLY'); fine = noise(pos, 3.5, 8, .7); rock = mix(.8, rock, rampa(fine, (.25, (.6, .6, .6)), (.75, (1.3, 1.3, 1.3))), 'MULTIPLY'); gr = mix(fine, (.07, .1, .025), (.2, .2, .065)); p = N('SeparateXYZ'); K(pos, p.inputs[0]); u = mt('MULTIPLY', mt('SUBTRACT', -22.5, p.outputs[1]), 1 / 34); u = mt('MINIMUM', mt('MAXIMUM', u, 0.), 1.); cx = mt('ADD', mt('MULTIPLY', mt('MULTIPLY', mt('SINE', mt('MULTIPLY', u, 2.6)), u), 10.), 8.9); q = mt('ADD', mt('ABSOLUTE', mt('SUBTRACT', p.outputs[0], cx)), mt('MULTIPLY', mt('SUBTRACT', big, .5), 2.4)); q = mt('ADD', q, mt('MULTIPLY', mt('GREATER_THAN', p.outputs[1], -20.), 50.)); gr = mix(rampa(mt('MULTIPLY', q, .25), (.36, (1, 1, 1)), (.5, (0, 0, 0))), gr, mix(fine, (.3, .23, .15), (.52, .43, .3))); f = rampa(mt('ADD', s.outputs[2], mt('MULTIPLY', mt('SUBTRACT', big, .5), .7)), (.52, (0, 0, 0)), (.7, (1, 1, 1))); out(mix(f, rock, gr), mt('ADD', mt('MULTIPLY', crack, .7), fine), .25)
    return M


def kresli(out, spp=48, k=1.):
    bpy, S = les.scena(W, HH, int(PX * k), int(PY * k), D, EYE, spp); from mathutils import Vector; S.camera.data.shift_y = (Z0 + HH / 2 - EYE) / W; M = materialy(bpy); K, Z = hrad(); okna = []
    def obj(name, V, F, mats, idx=None):
        me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], F); [me.materials.append(M[m]) for m in mats]
        if idx is not None: me.polygons.foreach_set('material_index', idx)
        me.update(); o = bpy.data.objects.new(name, me); S.collection.objects.link(o); return o
    for i, q in enumerate(K):
        okna += q.win
        for m, (V, F, _) in q.g.items():
            V = np.concatenate(V); o = obj(f'{i}{m}', V, F, [m, 'sklo'])
            if m in ('ram', 'kov', 'erb', 'taska', 'sindel', 'bridlice') or not q.cut: continue
            # otvory: výřez se zdí, dno je tmavé sklo
            VV, FF, I, n = [], [], [], 0
            for v, f, g in q.cut: VV.append(v); FF += [[a + n for a in p] for p in f + g]; I += [0] * len(f) + [1] * len(g); n += len(v)
            c = obj('c', np.concatenate(VV), FF, [m, 'sklo'], I); c.hide_render = True; b = o.modifiers.new('b', 'BOOLEAN'); b.object = c; b.operation = 'DIFFERENCE'; b.solver = 'EXACT'; b.use_self = True
    V, F, z = skala(); r = les.mesh(bpy, 'skala', V, F, M['skala'], smooth=False)
    # keře a stromy na skále
    rng = np.random.default_rng(8); base = {}
    for jm in ('hloh', 'liska', 'smrk', 'lipa', 'borovice', 'dub', 'briza', 'smrk2'):
        (v, f), (lv, lf) = les.tvar(jm); g, g2, bark = map(np.array, les.BARVY[jm]); n = len(lf); q = rng.beta(1.2, 3.2, n)[:, None]; col = (g * (1 - q) + g2 * q) * rng.uniform(.8, 1.2, (n, 1)); base[jm] = [les.mesh(bpy, jm + 'l', lv, lf, les.material(bpy, 'l', .35), np.repeat(col, 4, 0)), les.mesh(bpy, jm + 'v', v, f, les.material(bpy, 'v'), np.tile(bark, (len(v), 1)))]; [setattr(o, 'hide_render', True) for o in base[jm]]
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    def sad(jm, x, y, s):
        ok, loc, nrm, _ = r.ray_cast(Vector((x, y, 90)), Vector((0, 0, -1)))
        if not ok: return
        a = rng.uniform(0, 6.28)
        for o in base[jm]: c = bpy.data.objects.new(o.name, o.data); c.location = (loc.x, loc.y, loc.z - .15 * s); c.rotation_euler = (0, 0, a); c.scale = (s, s, s * rng.uniform(.85, 1.15)); S.collection.objects.link(c)
    for _ in range(260):
        a = rng.uniform(math.pi * 1.0, math.pi * 2.0); q = rng.uniform(.99, 1.5); x, y = 46 * q * math.cos(a), 1 + 19 * q * math.sin(a)
        if abs(x - 11) < 6: continue
        sad(rng.choice(['hloh', 'liska']), x, y, rng.uniform(.5, 1.25))
    for x, y, jm, s in ((-46, -9, 'smrk', .62), (-49, -4, 'smrk', .8), (-43.5, -14, 'lipa', .5), (47, -8, 'smrk', .7), (50, -3, 'smrk', .85), (44.5, -13, 'borovice', .6), (30, -18, 'borovice', .5), (-26, -20, 'smrk', .5), (-34, -18, 'borovice', .55), (38, -15, 'smrk', .55), (-3, -4.5, 'lipa', .62), (20, -5.5, 'lipa', .5), (24.5, 14, 'lipa', .9), (-23, 15, 'lipa', .9), (38, 12, 'lipa', .8), (-40, 10, 'lipa', .85), (-15, -22, 'hloh', 1.4), (-2, -24, 'lipa', .42), (21, -24, 'dub', .4), (-9, -25, 'smrk', .45), (-20, -23.5, 'briza', .5), (27, -22, 'briza', .45), (1, -27, 'hloh', 1.4), (17.5, -31, 'liska', 1.2), (5, -34, 'dub', .42), (24, -36, 'lipa', .5), (12, -47, 'hloh', 1.5), (27, -44, 'smrk', .6), (3, -44, 'lipa', .5), (20, -51, 'briza', .5), (32, -30, 'dub', .45), (9, -56, 'smrk2', .55), (-6, -36, 'smrk', .55), (30, -54, 'lipa', .6), (17, -57, 'dub', .5)): sad(jm, x, y, s)
    p = lambda x, y, z, *q: [round(float(x) * D / (D + y), 2), round(float(EYE + (z - EYE) * D / (D + y)), 2), *[round(float(a) * D / (D + y), 2) for a in q]]
    json.dump({'okna': [p(*o) for o in okna], 'zerde': [p(*a) for a in Z]}, open(os.path.join(out, 'hrad.json'), 'w')); les.uloz(S, os.path.join(out, 'hrad.exr'))


if __name__ == '__main__':
    if sys.argv[1] == 'kresli': kresli(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 48, float(sys.argv[4]) if len(sys.argv) > 4 else 1.)
    else: c, L, a = les.kanaly(os.path.join(sys.argv[2], 'hrad.exr')); a[:, [0, -1]] = 0; les.pis(os.path.join(sys.argv[3], 'hrad'), c, L, a, qc=86, ql=82); les.pis(os.path.join(sys.argv[3], 'hrad1'), c, L, a, .5, 78, 74)
