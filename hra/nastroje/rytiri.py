#!/usr/bin/env python3
"""Postaví rytíře: tělo s kostrou z dat MakeHuman (CC0), oděv ze simulace látky a pláty odměřené z těla.

Příprava: python3 -m venv v && v/bin/pip install bpy scipy pillow   (Blender jako knihovna)
Použití:  v/bin/python rytiri.py SLOZKA/ara3d-data/package/assets PRACOVNI_SLOZKA 0|1|2   prošívanice, kroužky, pláty
          v/bin/python rytiri.py SLOZKA/ara3d-data/package/assets PRACOVNI_SLOZKA slozit  js/rytiri.js a tex/rytir_*.jpg
Klidový postoj: ruce šikmo od těla, pěsti sevřené kolem jílce, nohy od sebe. Předek je -z, x vpravo, y nahoru, metry.
Pláty, rukávy, rukavice a boty se staví jen pro pravou stranu, levá je zrcadlo se stejnou texturou.
"""
import os, sys
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lide as L
from lide import H, J, BONES, F0, NB, bpy, bmesh, Vector, ss, noise, novy, vaha, vahy, body, nastav, hrany, okraj, uhlad, normaly, pouzij, latka, prekazka, bvh, axis, rot
OUT, KDO = L.OUT, L.KDO
TELO = dict(m=(.3, .62, .08), h=1.745, s={'torso/torso-scale-horiz': .1})
un = lambda x: x / np.linalg.norm(x)
lerp = lambda a, b, t: a + (b - a) * t

# kosti ve hře a z čeho se skládají jejich váhy
KOSTI = ['panev', 'bricho', 'hrud', 'krk', 'hlava', 'klicR', 'klicL', 'pazeR', 'pazeL', 'loketR', 'loketL', 'zapR', 'zapL', 'rukaR', 'rukaL', 'prstR', 'prstL', 'clanR', 'clanL', 'palecR', 'palecL',
         'stehR', 'stehL', 'lytR', 'lytL', 'nohaR', 'nohaL', 'spicR', 'spicL', 'ramR', 'ramL', 'ohbR', 'ohbL', 'kycR', 'kycL', 'kolR', 'kolL', 'tasR', 'tasL'] + [f'suk{i}' for i in range(12)]
KI = {k: i for i, k in enumerate(KOSTI)}


def postav():
    P = H.BASE.copy()
    age, mus, wei = TELO['m']
    for a, k in (('young', 1 - age), ('old', age)):
        P += L.target(f'macrodetails/caucasian-male-{a}', k)
        for m, km in (('averagemuscle', 1 - mus), ('maxmuscle', mus)):
            for w, kw in (('averageweight', 1 - abs(wei)), ('maxweight' if wei > 0 else 'minweight', abs(wei))):
                P += L.target(f'macrodetails/universal-male-{a}-{m}-{w}', k * km * kw)
    for k, v in TELO['s'].items():
        P = P + L.slider(k, v)
    P = P * [-1, 1, -1]
    y0 = P[:NB, 1].min()
    P = (P - [0, y0, 0]) * TELO['h'] / (P[:NB, 1].max() - y0)
    j = {n: P[i].mean(0) for n, i in J.items()}
    hd = lambda b: j[BONES[b]['head']]
    tl = lambda b: j[BONES[b]['tail']]
    R = {}
    for S, s in (('.L', -1), ('.R', 1)):
        sh, el, wr = hd('upperarm01' + S), hd('lowerarm01' + S), hd('wrist' + S)
        R['upperarm01' + S] = rot(el - sh, np.array([s * .72, -.7, -.06]))
        fw = rot(wr - el, np.array([s * .62, -.72, -.31]))
        pn = np.cross(hd('finger2-1' + S) - wr, hd('finger5-1' + S) - wr)
        pn = un(pn)
        if (hd('finger3-3' + S) - hd('finger3-1' + S)) @ pn < 0:
            pn = -pn
        d = un(fw @ (wr - el))
        flat = lambda x: un(x - d * (x @ d))
        a, b = flat(fw @ pn), flat(np.array([-s, -.15, -.35]))  # dlaň míří k tělu a trochu dopředu
        R['lowerarm01' + S] = axis(d, np.arctan2(np.cross(a, b) @ d, a @ b)) @ fw
        hp, an = hd('upperleg01' + S), hd('foot' + S)
        R['upperleg01' + S], R['foot' + S] = rot(an - hp, (an - hp) * [1.55, 1, 1]), np.eye(3)
        d3 = un(tl('finger3-1' + S) - hd('finger3-1' + S))
        for q in range(2, 6):  # pěst kolem jílce
            for i, t in ((1, 1.12), (2, 1.5), (3, .92)):
                b = f'finger{q}-{i}{S}'
                d = un(tl(b) - hd(b))
                r = axis(np.cross(d, pn), t + (q - 3) * .03)
                if i == 1 and q != 3:
                    c = np.cross(d, d3)
                    r = r @ axis(c, np.arcsin(min(1, np.linalg.norm(c))) * .95)
                R[b] = ('+', r)
        ac = un(hd('finger5-1' + S) - hd('finger2-1' + S))  # palec napříč přes prsty
        for i, t, u in ((1, .5, .35), (2, .25, .5), (3, 0, .75)):
            b = f'finger1-{i}{S}'
            d = un(tl(b) - hd(b))
            R[b] = ('+', axis(np.cross(d, pn), t) @ axis(np.cross(d, ac), u))
    G = {}

    def glob(b):
        if b not in G:
            p = BONES[b]['parent']
            Rp, Tp = glob(p) if p else (np.eye(3), np.zeros(3))
            r = R.get(b)
            Rb = Rp if r is None else Rp @ r[1] if isinstance(r, tuple) else r
            h = hd(b)
            G[b] = (Rb, Rp @ h + Tp - Rb @ h)
        return G[b]
    n = len(P)
    wo, wb, wv = H.B['wOff'], H.B['wBone'], H.B['wVal']
    vi = np.repeat(np.arange(n), np.diff(wo))
    names = list(BONES)
    Rm, Tm = np.stack([glob(b)[0] for b in names]), np.stack([glob(b)[1] for b in names])
    q = (np.einsum('nij,nj->ni', Rm[wb], P[vi]) + Tm[wb]) * wv[:, None]
    V = np.stack([np.bincount(vi, q[:, i], n) for i in range(3)], 1) / np.maximum(np.bincount(vi, wv, n), 1e-6)[:, None]
    jj = {b: Rm[i] @ hd(b) + Tm[i] for i, b in enumerate(names)}
    je = {b: Rm[i] @ tl(b) + Tm[i] for i, b in enumerate(names)}
    y0 = V[:NB, 1].min()
    V[:, 1] -= y0
    for D in (jj, je):
        for k in D:
            D[k] = D[k] - [0, y0, 0]

    # váhy kostí hry
    def cil(b):  # kost MakeHuman -> kost hry
        S = b[-1] if b[-2:] in ('.L', '.R') else ''
        q = b.split('.')[0]
        while True:
            if q.startswith('finger') or q.startswith('metacarpal'):
                if q.startswith('finger1') or q == 'metacarpal1' and 0:
                    return 'palec' + S
                if q.startswith('finger'):
                    return ('prst' if q.endswith('-1') else 'clan') + S
                return 'ruka' + S
            for a, c in (('wrist', 'ruka'), ('lowerarm02', 'zap'), ('lowerarm01', 'loket'), ('upperarm', 'paze'), ('shoulder', 'klic'), ('clavicle', 'klic'), ('toe', 'spic'), ('foot', 'noha'), ('lowerleg', 'lyt'), ('upperleg', 'steh')):
                if q.startswith(a):
                    return c + S
            if q.startswith('neck'):
                return 'krk'
            if q in ('spine01', 'spine02') or q.startswith('breast'):
                return 'hrud'
            if q in ('spine03', 'spine04'):
                return 'bricho'
            if q in ('spine05', 'root') or q.startswith('pelvis'):
                return 'panev'
            return 'hlava'
    W = np.zeros((n, len(KOSTI)))
    np.add.at(W, (vi, np.array([KI[cil(b)] for b in names])[wb]), wv)
    W = W[:NB] / np.maximum(W[:NB].sum(1, keepdims=True), 1e-6)

    k = {'panev': [0, jj['upperleg01.R'][1] + .02, jj['upperleg01.R'][2]], 'bricho': jj['spine04'], 'hrud': jj['spine02'], 'krk': jj['neck01'], 'hlava': jj['head']}
    for S in 'RL':
        Q = '.' + S
        k.update({'klic' + S: jj['clavicle' + Q], 'paze' + S: jj['upperarm01' + Q], 'loket' + S: jj['lowerarm01' + Q], 'zap' + S: lerp(jj['lowerarm01' + Q], jj['wrist' + Q], .55), 'ruka' + S: jj['wrist' + Q],
                  'steh' + S: jj['upperleg01' + Q], 'lyt' + S: jj['lowerleg01' + Q], 'noha' + S: jj['foot' + Q], 'spic' + S: jj['toe3-1' + Q] * [1, 0, 1] + [0, .03, .012]})
        k['prst' + S] = np.mean([jj[f'finger{q}-1{Q}'] for q in range(2, 6)], 0)
        k['clan' + S] = np.mean([jj[f'finger{q}-2{Q}'] for q in range(2, 6)], 0)
        k['palec' + S] = jj['finger1-1' + Q]
        k['ram' + S], k['ohb' + S], k['kyc' + S], k['kol' + S] = k['paze' + S], k['loket' + S], k['steh' + S], k['lyt' + S]
    for S, q in (('R', 1), ('L', -1)):
        k['tas' + S] = np.array([q * .10, .90, k['panev'][2] - .14])
    for i in range(12):
        u = i / 12 * 2 * np.pi
        k[f'suk{i}'] = np.array([np.sin(u) * .14, k['panev'][1] + .01, k['panev'][2] - np.cos(u) * .105])
    oci = (jj['eye.L'] + jj['eye.R']) / 2
    # jílec v pěsti: střed, osa k palci, směr dlaně od zápěstí
    jil = {}
    for S in 'RL':
        Q = '.' + S
        c = {q: np.mean([jj[f'finger{q}-1{Q}'], jj[f'finger{q}-2{Q}'], jj[f'finger{q}-3{Q}'], je[f'finger{q}-3{Q}'], lerp(jj['wrist' + Q], jj[f'finger{q}-1{Q}'], .72)], 0) for q in range(2, 6)}
        g = np.mean(list(c.values()), 0)
        a = un(c[2] - c[5])
        m = g - jj['wrist' + Q]
        jil[S] = dict(g=g, osa=a, dlan=un(m - a * (m @ a)))
    return dict(V=V[:NB], W=W, j=jj, je=je, k={a: np.asarray(b, float) for a, b in k.items()}, oci=oci, jil=jil)


def maska(T, *kk):  # součet vah vyjmenovaných kostí
    return sum(T['W'][:, KI[k]] for k in kk)


def nahled(name, objs, cams, res=(560, 900), barvy={}):
    for o in objs:
        o.color = barvy.get(o.name.split('.')[0], (.55, .5, .45, 1))
    L.nahled(name, objs, cams, res)



# ---------- obal: vzdálenost povrchu těla od osy, změřená paprsky ----------
class Obal:
    """Osa = lomená čára z bodů, t = metry podél ní, a = úhel kolem ní (0 = směr F, +90° = směr pravé strany těla u svislé osy)."""
    def __init__(self, b, osa, F, far=.3, na=96, krok=.008, okoli=1, hladko=.02, konvex=False, S=None):
        Q = np.asarray(osa, float)
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
        self.L, self.zlom = d[-1], d
        n = max(8, int(self.L / krok))
        self.t = np.linspace(0, self.L, n)
        self.C = np.stack([gaussian_filter(np.interp(np.linspace(0, self.L, n), d, Q[:, i]), hladko / krok, mode='nearest') for i in range(3)], 1)
        self.C += np.outer(ss(.06, 0, self.t), Q[0] - self.C[0]) + np.outer(ss(self.L - .06, self.L, self.t), Q[-1] - self.C[-1])
        D = np.gradient(self.C, axis=0)
        self.D = D / np.linalg.norm(D, axis=1)[:, None]
        F = np.asarray(F, float)
        F = np.tile(F, (n, 1)) if F.ndim == 1 else np.stack([np.interp(self.t, d, F[:, i]) for i in range(3)], 1)
        self.F = F - self.D * (F * self.D).sum(1)[:, None]
        self.F /= np.linalg.norm(self.F, axis=1)[:, None]
        self.S = np.cross(self.D, self.F)
        if S is not None:
            self.S *= np.sign((self.S * np.asarray(S)).sum(1).mean())
        self.a = np.linspace(-np.pi, np.pi, na, endpoint=False)
        R = np.array([[L.zven(b, c, np.cos(a) * f + np.sin(a) * g, far) for a in self.a] for c, f, g in zip(self.C, self.F, self.S)])
        for i in range(n):  # díry po paprscích mimo tělo
            z = R[i] <= 0
            if z.any() and not z.all():
                R[i, z] = np.interp(self.a[z], self.a[~z], R[i, ~z], period=2 * np.pi)
        if konvex:
            from scipy.spatial import ConvexHull
            for i in range(n):
                p = np.stack([np.cos(self.a), np.sin(self.a)], 1) * R[i][:, None]
                h = p[ConvexHull(p).vertices]
                e = np.roll(h, -1, 0) - h
                nn = np.stack([e[:, 1], -e[:, 0]], 1)
                nn /= np.linalg.norm(nn, axis=1)[:, None]
                k = (nn * h).sum(1)
                q = np.stack([np.cos(self.a), np.sin(self.a)], 1) @ nn.T
                R[i] = np.where(q > 1e-6, k / np.maximum(q, 1e-6), 9).min(1)
        self.R = gaussian_filter(R, (okoli, okoli * 1.2), mode=('nearest', 'wrap'))

    def r(self, a, t):
        na = len(self.a)
        return map_coordinates(np.concatenate([self.R, self.R[:, :1]], 1), [np.clip(t / self.L, 0, 1) * (len(self.t) - 1), ((a + np.pi) / (2 * np.pi) * na) % na], order=1, mode='nearest')

    def bod(self, a, t, off=0.):
        if np.ndim(a) == 0 and np.ndim(t) == 0:
            return self.bod(np.array([a]), np.array([t]), off)[0]
        a, t = np.broadcast_arrays(np.asarray(a, float), np.asarray(t, float))
        g = lambda X: np.stack([np.interp(t, self.t, X[:, i]) for i in range(3)], -1)
        r = (self.r(a, t) + off)[..., None]
        ven = np.minimum(t, 0) + np.maximum(t - self.L, 0)  # přesah za konec osy rovně dál
        return g(self.C) + g(self.D) * ven[..., None] + (g(self.F) * np.cos(a)[..., None] + g(self.S) * np.sin(a)[..., None]) * r


# ---------- pláty ----------
D = []  # hotové díly: n, mat, hi, lo, W (váhy vrcholů lo), rozměr v textuře, zrc
Rng = np.random.default_rng(7)
bile = lambda n: np.ones((n, 3))


def vahy_k(n, **k):
    W = np.zeros((n, len(KOSTI)))
    for a, b in k.items():
        W[:, KI[a]] = b
    return W


def valecek(e, r):  # zahnutý okraj plechu
    return r * np.sqrt(np.clip(1 - ((e - r) / r) ** 2, 0, 1))


def mrizka(P, dokola, tl, otoc):
    """Síť z pole bodů P[řádky][sloupce] s okrajem zahnutým dovnitř. Vrací vrcholy, stěny a pro každý roh stěny (sloupec, řádek)."""
    m, n = P.shape[:2]
    c = n - 1 if dokola else n
    V = P[:, :c].reshape(-1, 3)
    id_ = np.arange(m * c).reshape(m, c)
    F, UV = [], []
    for i in range(m - 1):
        for k in range(n - 1):
            q = [(i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k)]
            if otoc:
                q = q[::-1]
            F.append([id_[a, b % c] for a, b in q])
            UV.append([(b, a) for a, b in q])
    if tl:
        du, dv = np.gradient(P, axis=1), np.gradient(P, axis=0)
        N = np.cross(du, dv)
        N /= np.maximum(np.linalg.norm(N, axis=2), 1e-9)[..., None]
        N = -N if otoc else N
        ok = [[(0, k) for k in range(n)], [(m - 1, k) for k in range(n)][::-1]] if dokola else [[(0, k) for k in range(n)] + [(i, n - 1) for i in range(1, m)] + [(m - 1, k) for k in range(n - 2, -1, -1)] + [(i, 0) for i in range(m - 2, -1, -1)]]
        W = [V]
        z = len(V)
        for w in ok:
            K = np.array([P[a, b] - N[a, b] * tl for a, b in w])
            W.append(K)
            for i in range(len(w) - 1):
                q = [(w[i], id_[w[i][0], w[i][1] % c]), (w[i + 1], id_[w[i + 1][0], w[i + 1][1] % c]), (w[i + 1], z + i + 1), (w[i], z + i)]
                q = q if otoc else q[::-1]
                F.append([x[1] for x in q])
                UV.append([(x[0][1], x[0][0]) for x in q])
            z += len(w)
        V = np.concatenate(W)
    return V, F, UV


def delky(P):  # vzdálenosti po povrchu od okrajů a od středu
    u = np.concatenate([np.zeros((P.shape[0], 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1)
    v = np.concatenate([np.zeros((1, P.shape[1])), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), 0)], 0)
    return u, v


def plat(n, fce, mat='ocel', w=None, nu=16, nv=8, relief=None, tl=.004, dokola=False, zrc=True, lem=.0022, krok=.0024, otoc=False, uv1=None, kov=True, ao='vse', mez=340):
    """fce(s, v) -> body; s od -1 do 1 napříč, v od 0 do 1 podél. relief(G) -> výška v metrech. w(v) nebo slovník = váhy kostí."""
    g = lambda a, b: np.meshgrid(np.linspace(-1, 1, a + 1), np.linspace(0, 1, b + 1))
    s, v = g(nu, nv)
    P = fce(s, v)
    u, q = delky(P)
    sir, vys = u[:, -1].mean(), q[-1].mean()
    V, F, UV = mrizka(P, dokola, tl, otoc)
    lo = novy(n, V, F)
    k = (nu if dokola else nu + 1) * (nv + 1)  # líc musí být na vypouklé straně
    X, N = body(lo)[:k], normaly(lo)[:k]
    kon = ((X - X.mean(0)) * N).sum() / k
    if kon < -.002 and n != 'cip_pasku':
        otoc = not otoc
        V, F, UV = mrizka(P, dokola, tl, otoc)
        bpy.data.objects.remove(lo)
        lo = novy(n, V, F)
    l = lo.data.uv_layers.new(name='uv')
    l.data.foreach_set('uv', np.array([[(a / nu, b / nv) for a, b in f] for f in UV], np.float32).ravel())
    if uv1:
        l = lo.data.uv_layers.new(name='uv1')
        l.data.foreach_set('uv', np.array([[uv1(-1 + 2 * a / nu, b / nv) for a, b in f] for f in UV], np.float32).ravel())
    mm, nn = min(mez, max(nu * 2, int(sir / krok))), min(mez, max(nv * 2, int(vys / krok)))
    s, v = g(mm, nn)
    P = fce(s, v)
    u, q = delky(P)
    G = dict(s=s, v=v, u=u - u[:, -1:] / 2, x=u, y=q, eu=np.minimum(u, u[:, -1:] - u) if not dokola else np.full_like(u, 9), ea=q, eb=q[-1:] - q, P=P)
    G['e'] = np.minimum(np.minimum(G['ea'], G['eb']), G['eu'])
    h = np.zeros_like(u)
    if lem:
        h += valecek(G['e'], lem) * (G['e'] < 2 * lem)
    if relief:
        h += relief(G)
    if mat == 'ocel':
        h += (noise(P.reshape(-1, 3), 60, 4) - .5).reshape(h.shape) * .0011 + (noise(P.reshape(-1, 3), 24, 9) - .5).reshape(h.shape) * .0016
    N = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))
    N /= np.maximum(np.linalg.norm(N, axis=2), 1e-9)[..., None]
    if dokola:
        N[:, 0] = N[:, -1] = (N[:, 0] + N[:, -1]) / 2
        h[:, 0] = h[:, -1] = (h[:, 0] + h[:, -1]) / 2
    P = P + N * h[..., None] * (-1 if otoc else 1)
    V, F, _ = mrizka(P, dokola, tl, otoc)
    hi = novy(n + '_hi', V, F)
    nl = len(lo.data.vertices)
    if w is None or isinstance(w, dict):
        W = vahy_k(nl, **(w or {}))
    else:
        W = w(body(lo))
    D.append(dict(n=n, mat=mat, hi=hi, lo=lo, W=W, roz=(sir, vys), zrc=zrc, ao=ao))
    return D[-1]


def nyty(G, body_, r=.0042, k=.75):  # body: (vzdálenost od středu napříč, vzdálenost od začátku)
    h = np.zeros_like(G['u'])
    for x, y in body_:
        d = np.hypot(G['u'] - x, G['y'] - y)
        h = np.maximum(h, r * k * np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1)))
    return h


zvon = lambda x, w: np.exp(-(np.asarray(x) / w) ** 2)

# ---------- váhy ----------
def pomoc(W):  # na přechodu dvou kostí přidá kost, která se točí napůl: ohyb se nezúží
    W = W.copy()
    for S in 'RL':
        for rod, dite, pul in ((('klic' + S, 'hrud'), 'paze' + S, 'ram' + S), (('paze' + S,), 'loket' + S, 'ohb' + S), (('panev', 'bricho'), 'steh' + S, 'kyc' + S), (('steh' + S,), 'lyt' + S, 'kol' + S)):
            a = W[:, [KI[r] for r in rod]].sum(1)
            c = W[:, KI[dite]].copy()
            q = a + c
            t = c / np.maximum(q, 1e-6)
            for r in rod:
                W[:, KI[r]] *= np.clip(1 - 2 * t, 0, 1) * q / np.maximum(a, 1e-6)
            W[:, KI[pul]] += q * (1 - np.abs(2 * t - 1))
            W[:, KI[dite]] = q * np.clip(2 * t - 1, 0, 1)
    return W


def vahy_z_tela(T, X, jen=None):  # váhy podle nejbližšího místa na těle
    F = F0[(F0 < NB).all(1)]
    if jen is not None:
        F = F[jen[F].all(1)]
    b = bvh(T['V'], F)
    W = np.zeros((len(X), len(KOSTI)))
    for i, x in enumerate(X):
        c, _, k, _ = b.find_nearest(Vector(x))
        q = F[k]
        w = 1 / np.maximum(np.linalg.norm(T['V'][q] - np.array(c), axis=1), 1e-5)
        W[i] = (T['W'][q] * w[:, None]).sum(0) / w.sum()
    return W


def sukne(T, X, W, od, kde):  # od boků dolů visí látka na dvanácti kostech dokola
    k = ss(od + .03, od - .07, X[:, 1]) * kde
    a = (np.arctan2(X[:, 0], -(X[:, 2] - T['k']['panev'][2])) / (2 * np.pi) * 12) % 12
    i = np.floor(a).astype(int) % 12
    f = a - np.floor(a)
    W = W * (1 - k)[:, None]
    n = np.arange(len(X))
    np.add.at(W, (n, np.array([KI[f'suk{q}'] for q in i])), k * (1 - f))
    np.add.at(W, (n, np.array([KI[f'suk{(q + 1) % 12}'] for q in i])), k * f)
    return W


# ---------- látka ----------
def zaklad():
    T = postav()
    j = T['j']
    m = lambda S: maska(T, *[k + S for k in ('paze', 'loket', 'zap', 'ruka', 'prst', 'clan', 'palec')])
    T['MW'] = {'arml': m('L'), 'armr': m('R'), 'forel': m('L') - maska(T, 'pazeL'), 'forer': m('R') - maska(T, 'pazeR'), 'head': maska(T, 'hlava', 'krk'), 'handl': maska(T, 'rukaL', 'prstL', 'clanL', 'palecL'), 'handr': maska(T, 'rukaR', 'prstR', 'clanR', 'palecR')}
    F = F0[(F0 < NB).all(1)]
    E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]), 1), axis=0)
    ruc = T['MW']['arml'] + T['MW']['armr']
    nohy = maska(T, 'stehR', 'stehL', 'lytR', 'lytL')
    T['F'] = F
    T['kolize'] = uhlad(T['V'], E, 24, .5, (ruc > .4) | (T['MW']['head'] > .1) | (nohy > .7))
    T['ruce'], T['nohy'] = ruc, nohy
    # obaly
    kraj = lambda k, p=.45: F[(sum(T['W'][:, KI[q]] for q in k) > p)[F].any(1)]
    P = T['k']
    FT = F[((ruc < .5) & (maska(T, 'hlava') < .3) & (maska(T, 'nohaR', 'nohaL', 'spicR', 'spicL') < .1))[F].all(1)]
    T['trup'] = Obal(bvh(T['kolize'], FT), [[0, .55, 0], [0, .95, .004], [0, 1.1, .012], [0, 1.3, .0], [0, 1.47, -.012]], [0, 0, -1], far=.45, konvex=True, S=[1, 0, 0], okoli=2)
    pr = ('pazeR', 'loketR', 'zapR', 'rukaR')
    K0 = np.array([.085, 1.405, -.02])
    RA = bvh(T['V'], F[(ruc > .1)[F].any(1) | ((T['V'][:, 1] > 1.3) & (T['V'][:, 0] > .02))[F].all(1)])
    osa = [K0, P['pazeR'], P['loketR'], P['rukaR'], P['rukaR'] + (P['rukaR'] - P['loketR']) * .1]
    T['paze'] = Obal(RA, osa, [.7, .72, 0], far=.13, S=[0, 0, -1], okoli=1.5)
    lok = un(P['loketR'] - (P['pazeR'] + P['rukaR']) / 2)
    T['predl'] = Obal(RA, osa, lok, far=.13, S=[0, 1, 0], okoli=1.5)
    T['tp'] = np.cumsum([0, np.linalg.norm(P['pazeR'] - K0), np.linalg.norm(P['loketR'] - P['pazeR']), np.linalg.norm(P['rukaR'] - P['loketR'])])  # začátek, rameno, loket, zápěstí
    RL = bvh(T['V'], kraj(('stehR', 'lytR', 'nohaR', 'spicR'), .3))
    T['noha'] = Obal(RL, [P['stehR'], P['lytR'], P['nohaR']], [0, 0, -1], far=.19, S=[1, 0, 0], okoli=1.5)
    T['tn'] = np.cumsum([0, np.linalg.norm(P['lytR'] - P['stehR']), np.linalg.norm(P['nohaR'] - P['lytR'])])
    a, b = P['lytR'], P['nohaR']
    RF = bvh(T['V'], kraj(('lytR', 'nohaR', 'spicR'), .3))
    sp = T['V'][maska(T, 'spicR') > .5]
    T['bota'] = Obal(RF, [lerp(a, b, .3), lerp(a, b, .8), b + [.002, .0, -.012], [P['spicR'][0] - .003, .046, -.085], [P['spicR'][0], .032, sp[:, 2].min() - .006]], [[0, 0, -1], [0, 0, -1], [0, .75, -.66], [0, 1, -.12], [0, 1, 0]], far=.12, S=[1, 0, 0], hladko=.034, okoli=3.2)
    return T


def satna(T, n, f, mat, cil, relief=None, rukavy=True, kroku=45, prek=(), tah=18, ohyb=.6, hmota=.25, uv1=None, skryj=None, sub=2, stehna=.008, boky=.01, dolad=None):
    """Oděv: střih z povrchu těla spadne na tělo, podrobná síť dostane prošití nebo okraje. relief(a, y, w, ar, t) -> výška."""
    TT = dict(V=T['V'], W=T['MW'], j=T['j'], kolize=T['kolize'])
    f = dict(dict(g='male', zdob=[], pas=1, seed=3), **f)
    kk = novy('kk', T['kolize'], T['F'])
    TK = T['kolize'] + normaly(kk) * (stehna * np.clip(T['nohy'], 0, 1) * ss(T['k']['panev'][1] + .02, T['k']['panev'][1] - .1, T['kolize'][:, 1]))[:, None]
    bpy.data.objects.remove(kk)
    tl = novy('telo_k', TK, T['F'][~((T['MW']['handl'] + T['MW']['handr']) > .5)[T['F']].any(1)])
    prekazka(tl)
    for q in prek:
        prekazka(q, .004)
    o = L.odev(TT, f)
    j, krk = T['j'], T['j']['neck01']
    if not rukavy:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        dl = bm.verts.layers.deform.verify()
        for S in 'RL':
            d = un(T['k']['loket' + S] - T['k']['paze' + S])
            g = o.vertex_groups['arm' + S.lower()].index
            L.rez(bm, T['k']['paze' + S] + d * f.get('prur', .0), d * [1, .12, 1], [q for q in bm.faces if np.mean([v[dl].get(g, 0) for v in q.verts]) > .02])
        bm.to_mesh(o.data)
        bm.free()
    X = body(o)
    al, ar = vahy(o, 'arml'), vahy(o, 'armr')
    # souřadnice střihu: trup podle úhlu a výšky, rukáv podle úhlu a délky
    cy = krk[1] - .22
    d = X - [0, 0, krk[2] * .5]
    a = np.arctan2(d[:, 0], -d[:, 2])
    vv = np.where(X[:, 1] > cy, cy + np.arctan2(X[:, 1] - cy, np.hypot(d[:, 0], d[:, 2])) * .26, X[:, 1])
    lo, hi = f['lem'], cy + 1.25 * .26
    ta, aa = np.zeros(len(X)), np.zeros(len(X))
    LL = {}
    for S, w in (('R', ar), ('L', al)):
        p0, p1, p2 = T['k']['paze' + S], T['k']['loket' + S], T['k']['ruka' + S]
        l1, l2 = np.linalg.norm(p1 - p0), np.linalg.norm(p2 - p1)
        d1, d2 = (p1 - p0) / l1, (p2 - p1) / l2
        t1, t2 = (X - p0) @ d1, (X - p1) @ d2
        q = ss(-.03, .03, t2)[:, None]
        cen = (p0 + d1 * t1[:, None]) * (1 - q) + (p1 + d2 * t2[:, None]) * q
        t = t1 * (1 - q[:, 0]) + (l1 + t2) * q[:, 0]
        nahoru = un(np.array([.7 * (1 if S == 'R' else -1), .72, 0]))
        e = X - cen
        LL[S] = (t, np.arctan2(e[:, 2], e @ nahoru), l1 + l2)
        ta, aa = np.where(w > .5, t, ta), np.where(w > .5, LL[S][1], aa)
    fa = np.array([[al[list(p.vertices)].mean(), ar[list(p.vertices)].mean()] for p in o.data.polygons])
    sk = np.array(['trup'] * len(fa), object)
    L.uv_loops(o, sk, a, (vv - lo) / (hi - lo), 0, .5)
    for q, S, r in ((0, 'L', 'rukavl'), (1, 'R', 'rukavr')):
        t, u, l12 = LL[S]
        L.uv_loops(o, np.array([r if x > .5 else None for x in fa[:, q]], object), u, 1 - (t + .06) / (l12 + .06), 0, .3)
    L.svy_z_uv(o)
    # veličiny, které se přenesou i na podrobnou síť
    arm = np.maximum(al, ar)
    for k, w in dict(ca=np.cos(a), sa=np.sin(a), vy=vv, ta=ta, cr=np.cos(aa), sr=np.sin(aa), arm=arm).items():
        o.data.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(w, np.float32))
    for k in ('head', 'forel', 'forer', 'arml', 'armr'):
        if o.vertex_groups.get(k):
            o.vertex_groups.remove(o.vertex_groups[k])
    W = vahy_z_tela(T, X)
    W = pomoc(W)
    E = hrany(o)
    dd = np.maximum(np.bincount(E.ravel(), minlength=len(X)), 1)[:, None]
    for _ in range(6):  # měkčí přechody mezi kostmi
        Q = np.zeros_like(W)
        np.add.at(Q, E[:, 0], W[E[:, 1]])
        np.add.at(Q, E[:, 1], W[E[:, 0]])
        W = W * .5 + Q / dd * .5
    W = sukne(T, X, W, T['k']['panev'][1] + boky, (arm < .3).astype(float))
    W[W < .01] = 0
    for i, k in enumerate(KOSTI):
        if W[:, i].any():
            vaha(o, 'b_' + k, W[:, i])
    latka(o, kroku, sevri=(-f['volno'], .17), spend='drz', ohyb=ohyb, tah=tah, hmota=hmota)
    bpy.data.objects.remove(tl)
    for q in prek:
        q.modifiers.clear()
    m = o.modifiers.new('s', 'SUBSURF')
    m.levels = m.render_levels = 1
    m.uv_smooth = 'NONE'
    pouzij(o)
    if dolad:  # úprava usazené látky, dokud z ní nevznikly sítě pro hru
        dolad(o)
    if skryj is not None:  # části schované pod jinými vrstvami
        g = lambda k: atr(o, k)
        z = skryj(body(o), g('arm') > .5, g('ta'))
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if z[v.index]], context='VERTS')
        bm.to_mesh(o.data)
        bm.free()
    if uv1:  # druhé souřadnice (kroužky nebo erb) z prvních
        me = o.data
        u = np.zeros(len(me.loops) * 2, np.float32)
        me.uv_layers['uv'].data.foreach_get('uv', u)
        u = u.reshape(-1, 2)
        tr = u[:, 0] < .6
        x0, y0, x1, y1 = np.where(tr[:, None], L.PLOCHY['trup'], np.where((u[:, 0] < .8)[:, None], L.PLOCHY['rukavl'], L.PLOCHY['rukavr'])).T
        p, q = (u[:, 0] - x0 - L.OKR) / (x1 - x0 - 2 * L.OKR), (u[:, 1] - y0 - L.OKR) / (y1 - y0 - 2 * L.OKR)
        uh = np.where(tr, p * (2 * np.pi + .5), p * (2 * np.pi + .3)) - np.pi
        vy = np.where(tr, lo + q * (hi - lo), (1 - q) * (LL['R'][2] + .06) - .06)
        l = me.uv_layers.new(name='uv1')
        l.data.foreach_set('uv', np.column_stack(uv1(uh, vy, tr)).astype(np.float32).ravel())
        me.uv_layers.active = me.uv_layers['uv']
    h = o.copy()
    h.data = o.data.copy()
    h.name = n + '_hi'
    bpy.context.collection.objects.link(h)
    if sub:
        m = h.modifiers.new('s', 'SUBSURF')
        m.levels = m.render_levels = sub
        pouzij(h)
    if relief:
        g = lambda k: atr(h, k)
        e = relief(np.arctan2(g('sa'), g('ca')), g('vy'), g('arm'), np.arctan2(g('sr'), g('cr')), g('ta'), body(h))
        nastav(h, body(h) + normaly(h) * e[:, None])
    q = L.zjednodus(o, cil)
    q.name = n
    D.append(dict(n=n, mat=mat, hi=h, lo=q, W=vahy_ze_skupin(q), zdroj=o, roz=(2.6, .8), zrc=False, ao='vse', plocha=(0, 0, 1, .6)))
    o.hide_render = True
    return o


def atr(o, k):
    a = np.zeros(len(o.data.vertices), np.float32)
    o.data.attributes[k].data.foreach_get('value', a)
    return a.astype(float)


def vahy_ze_skupin(o):
    W = np.zeros((len(o.data.vertices), len(KOSTI)))
    m = {g.index: KI[g.name[2:]] for g in o.vertex_groups if g.name.startswith('b_')}
    for v in o.data.vertices:
        for q in v.groups:
            if q.group in m:
                W[v.index, m[q.group]] = q.weight
    return W


def trubka(T, n, ob, t0, t1, off, mat, w, nu=16, nv=10, **kw):  # uzavřená trubka kolem osy obalu
    off_ = off if callable(off) else (lambda a, t: off)
    return plat(n, lambda s, v: ob.bod(s * np.pi, lerp(t0, t1, v), off_(s * np.pi, lerp(t0, t1, v))), mat, w, nu, nv, dokola=True, **kw)


def rukavice(T, mat='kuze', t=.0022):
    j, V = T['j'], T['V']
    w = maska(T, 'rukaR', 'prstR', 'clanR', 'palecR')
    sel = w > .35
    f = (F0 < NB).all(1) & sel[np.minimum(F0, NB - 1)].all(1)
    F, U = F0[f], L.U0[f]
    used = np.unique(F)
    mp = -np.ones(NB, int)
    mp[used] = np.arange(len(used))
    o = novy('ruka', V[used], mp[F])
    uv = L.UV0[U].reshape(-1, 2)
    a, b = uv.min(0), uv.max(0)
    l = o.data.uv_layers.new(name='uv')
    l.data.foreach_set('uv', ((uv - a) / (b - a)).astype(np.float32).ravel())
    L.svy_z_uv(o)
    X = uhlad(body(o), hrany(o), 2, .5, okraj(o))
    nastav(o, X)
    nastav(o, X + normaly(o) * t)
    W = T['W'][used]
    for i, k in enumerate(KOSTI):
        if W[:, i].any():
            vaha(o, 'b_' + k, W[:, i])
    h = o.copy()
    h.data = o.data.copy()
    h.name = 'ruka_hi'
    bpy.context.collection.objects.link(h)
    m = h.modifiers.new('s', 'SUBSURF')
    m.levels = m.render_levels = 2
    pouzij(h)
    X = body(h)
    nastav(h, X + normaly(h) * ((noise(X, 90, 3) - .5) * .0011 + (noise(X, 210, 8) - .5) * .0006)[:, None])
    q = L.zjednodus(o, 1000)
    q.name = 'ruka'
    D.append(dict(n='ruka', mat=mat, hi=h, lo=q, W=vahy_ze_skupin(q), roz=(.34, .34), zrc=True, ao='vse', plocha=(0, 0, 1, 1)))
    o.hide_render = True
    return o


def zaves(T, n, vrstvy, mat, r1, jem=.012, cil=None, rohy=0, relief=None, nu=44, nv=12, y0=1.545, r0=.082, uv1=None):
    """Kroužkový závěs nebo látkový límec: od přilby kolem krku a přes ramena. vrstvy = objekty, na kterých leží."""
    na, nr = 96, 40
    A = np.linspace(-np.pi, np.pi, na + 1)
    cz = -.018
    Bs = []
    for o in vrstvy:
        o.data.calc_loop_triangles()
        for zr in (1, -1):
            Bs.append(bvh(body(o) * [zr, 1, 1], [t.vertices[:] for t in o.data.loop_triangles]))
    ro = np.linspace(.07, .27, nr)
    Y = np.zeros((nr, na + 1))
    for i, r in enumerate(ro):
        for k, a in enumerate(A):
            p = Vector((np.sin(a) * r, 1.62, cz - np.cos(a) * r * .92))
            y = [q[0].y for q in (b.ray_cast(p, Vector((0, -1, 0)), .6) for b in Bs) if q[0] is not None]
            Y[i, k] = max(y) if y else 1.1
    Y[:, -1] = Y[:, 0]
    for i in range(1, nr):  # visí nejvýš se sklonem, který drží látka
        Y[i] = np.maximum(Y[i], Y[i - 1] - (ro[1] - ro[0]) * 2.6)
    G = gaussian_filter(Y[:, :-1], (1.6, 3.2), mode=('nearest', 'wrap'))
    for _ in range(12):
        G = gaussian_filter(np.maximum(G, Y[:, :-1] + .004), (.7, 1.1), mode=('nearest', 'wrap'))
    G = np.maximum(G, Y[:, :-1] + .002)
    G = np.concatenate([G, G[:, :1]], 1) + jem

    def fce(s, v):
        a = s * np.pi
        R = r1(a) if callable(r1) else r1
        yk = map_coordinates(G, [np.full(a.shape, (r0 + .012 - ro[0]) / (ro[1] - ro[0])), (a + np.pi) / (2 * np.pi) * na], order=1)
        k = .3  # část délky kolem krku
        t = np.clip((v - k) / (1 - k), 0, 1)
        n_ = 60  # délka po povrchu: vpředu a vzadu jde víc dolů než do stran
        rr_ = np.linspace(r0 + .012, .268, n_)
        ka = (a[0] + np.pi) / (2 * np.pi) * na
        yy_ = np.stack([map_coordinates(G, [np.full(len(ka), (q - ro[0]) / (ro[1] - ro[0])), ka], order=1, mode='nearest') for q in rr_])
        dl = np.concatenate([np.zeros((1, len(ka))), np.cumsum(np.hypot(np.diff(rr_)[:, None], np.diff(yy_, axis=0)), 0)])
        Re = R[0] if np.ndim(R) else np.full(len(ka), R)
        r = np.stack([np.interp(t[:, q] * min(Re[q], dl[-1, q]), dl[:, q], rr_) for q in range(len(ka))], 1)
        y = map_coordinates(G, [(r - ro[0]) / (ro[1] - ro[0]), (a + np.pi) / (2 * np.pi) * na], order=1, mode='nearest')
        t0 = np.clip(v / k, 0, 1)
        ob = ss(0, 1, t0)
        rr = np.where(v < k, lerp(r0, r0 + .012, ob ** 2), r)
        yy = np.where(v < k, lerp(y0, yk + .004, t0), y + .004 * (1 - t))
        return np.stack([np.sin(a) * rr, yy, cz - np.cos(a) * rr * .92], -1)

    # váhy podle vrstvy, na které závěs leží, aby ho zvednuté rameno neprorazilo
    Xv, Wv = [], []
    zr = [KI[k[:-1] + ('L' if k[-1] == 'R' else 'R')] if k[-1] in 'RL' else KI[k] for k in KOSTI]
    for d in D:
        if d['hi'] in vrstvy or d.get('zdroj') in vrstvy:
            Xv.append(body(d['lo']))
            Wv.append(d['W'])
            if d['zrc']:
                Xv.append(body(d['lo']) * [-1, 1, 1])
                Wv.append(d['W'][:, zr])
    Xv, Wv = np.concatenate(Xv), np.concatenate(Wv)
    nahore = Xv[:, 1] > 1.2
    Xv, Wv = Xv[nahore], Wv[nahore]
    from scipy.spatial import cKDTree
    kd = cKDTree(Xv)

    def w(X):
        r = np.hypot(X[:, 0], (X[:, 2] - cz) / .92)
        h = ss(1.49, 1.545, X[:, 1]) * ss(.12, .09, r)
        k = ss(.17, .1, r) * (1 - h)
        d, i = kd.query(X, 14)
        q = 1 / (d + .012) ** 2
        W = (Wv[i] * q[..., None]).sum(1) / q.sum(1)[:, None]
        W *= (1 - h - k * .7)[:, None]
        W[:, KI['hlava']] += h
        W[:, KI['krk']] += k * .7
        return W
    return plat(n, fce, mat, w, nu, nv, dokola=True, zrc=False, relief=relief, lem=.002, uv1=uv1, krok=.003, mez=300)

# ---------- plátová zbroj ----------
def platy_trup(T):
    ob = T['trup']
    y0 = .55  # t obalu začíná v této výšce
    pas = 1.075
    hrb = lambda a, y: (.030 * zvon(y - 1.225, .115) + .012 * zvon(y - 1.33, .07)) * np.clip(np.cos(a), 0, 1) ** .8 + .0075 * np.exp(-np.abs(a) / .06) * ss(1.44, 1.38, y) * ss(1.05, 1.12, y)

    def predni(s, v):
        am = np.interp(v, [0, .18, .42, .62, .8, 1], [1.5, 1.52, 1.36, 1.05, .86, .84])
        yt = 1.436 - .014 * (1 - s ** 2) + .006 * np.abs(s) ** 3
        y = lerp(1.09, yt, v)
        a = s * am
        return ob.bod(a, y - y0, .02 + hrb(a, y) + .012 * ss(.93, 1, v) * (1 - .4 * np.abs(s)))
    plat('predni', predni, w={'hrud': 1}, nu=26, nv=16, lem=.0036, relief=lambda G: -.0016 * zvon(G['eb'] - .022, .0022) - .0016 * zvon(G['eu'] - .02, .002) * (G['v'] > .3) + nyty(G, [(x * G['u'][-1].max(), G['y'][-1].max() - .034) for x in (-.8, .8)], .006), zrc=False)

    def zebro(s, v):  # spodní plát hrudi vybíhá uprostřed do špice
        yt = 1.165 + .085 * zvon(s, .2) + .022 * zvon(s, .5)
        y = lerp(1.05, yt, v)
        a = s * 1.6
        return ob.bod(a, y - y0, .0275 + .004 * ss(1.13, 1.05, y) + hrb(a, y))
    plat('zebro', zebro, w={'bricho': .35, 'hrud': .65}, nu=26, nv=8, lem=.0028, zrc=False, relief=lambda G: -.0013 * zvon(G['eb'] - .012, .0018) + nyty(G, [(0, G['y'][:, G['y'].shape[1] // 2].max() - .03)] + [(x * G['u'][0].max(), .02) for x in (-.8, .8)], .0052))

    def zada(s, v):
        am = np.interp(v, [0, .2, .45, .65, .82, 1], [1.8, 1.76, 1.44, 1.1, .95, .9])
        y = lerp(1.05, 1.447 - .008 * (1 - s ** 2), v)
        a = s * am + np.pi
        return ob.bod(a, y - y0, .016 + .010 * ss(1.14, 1.05, y) * ss(1, .84, np.abs(s)) + .012 * zvon(y - 1.33, .09) * np.abs(np.sin(s * 2.4)) - .004 * zvon(s, .09))  # dole se rozšiřuje přes první obruč, boky se schovají pod přední plát
    plat('zada', zada, w={'hrud': 1}, nu=22, nv=13, lem=.003, otoc=False, zrc=False, relief=lambda G: -.0014 * zvon(G['eb'] - .018, .002))
    # suknice z obručí
    for i in range(5):
        a0, a1 = pas - .006 - i * .036, pas - .058 - i * .036
        q = i / 4
        w = lambda X, q=q: sukne(T, X, vahy_k(len(X), bricho=(1 - q) * .8, panev=1 - (1 - q) * .8), T['k']['panev'][1] - .03, np.ones(len(X)))  # dole se vychyluje stejně jako suknice pod ní
        def obruc(s, v, i=i, a0=a0, a1=a1):
            a, y = s * np.pi, lerp(a1, a0, v)
            sp = .008 * zvon(np.sin(a / 2), .3) if i == 4 else 0
            return ob.bod(a, y - y0 - sp * (1 - v), .0095 + i * .0056 + .0125 * (1 - v) + .0045 * np.exp(-np.abs(a) / .07))  # horní okraj vždy hluboko pod předchozí obručí, aby se při otočení trupu neprotnuly
        plat(f'obruc{i}', obruc, w=w, nu=34, nv=3, dokola=True, lem=.0022, zrc=False, relief=lambda G: -.001 * zvon(G['ea'] - .009, .0014) + nyty(G, [(x * G['u'].max(), .017) for x in (-.77, -.5, -.23, .23, .5, .77)], .004))
    # stehenní cípy na řemíncích
    def cip(s, v):
        am = np.interp(v, [0, .15, .5, 1], [.17, .38, .47, .5])
        a = .62 + s * am
        y = lerp(.712 + .0 * s, .905, v) + .02 * np.abs(s) ** 2 * (1 - v)
        P, Q = ob.bod(a, y - y0, .070 - .014 * v + .010 * zvon(s, .55) + .005 * np.exp(-np.abs(s) / .09)), T['suknice'].bod(a, y - .68, .010 + .006 * zvon(s, .55) + .005 * np.exp(-np.abs(s) / .09))
        dal = lambda X: np.hypot(X[..., 0], X[..., 2])[..., None]
        return np.where(dal(Q) > dal(P), Q, P)  # leží na kroužkové suknici
    plat('cip', cip, w={'tasR': 1}, nu=12, nv=10, lem=.003, relief=lambda G: -.0014 * zvon(G['e'] - .014, .0018) + nyty(G, [(-.055, G['y'].max() - .012), (.055, G['y'].max() - .012)], .0055))
    # řemínky cípů, ramen a boků
    for k, x in enumerate((.38, .86)):
        plat(f'rem_c{k}', lambda s, v, x=x: ob.bod(x + s * .052, lerp(.88, .925, v) - y0, .0600 - .012 * v), 'kuzeT', {'panev': .5, 'tasR': .5}, 2, 3, lem=.0012, tl=.002, relief=lambda G: nyty(G, [(0, .012)], .004))
    plat('rem_bok', lambda s, v: ob.bod(np.pi / 2 + (v - .5) * .5, 1.115 + s * .014 - y0, .0325 - .006 * v), 'kuzeT', {'hrud': .85, 'bricho': .15}, 2, 6, lem=.0012, tl=.002, otoc=True)


def platy_ruka(T):
    A, B, (t0, tr, tl_, tz) = T['paze'], T['predl'], T['tp']
    # rameno: čepec a tři lamely
    def cepec(s, v):
        am = np.interp(v, [0, .3, 1], [1.05, 1.5, 1.72])
        t = lerp(.012, tr + .052, v) + .018 * s ** 2 * (1 - v)
        a = s * am
        return A.bod(a, t, .0195 + .012 * zvon(t - tr, .06) * np.cos(a / 1.9) + .005 * np.exp(-np.abs(a) / .09))
    plat('cepec', cepec, w={'ramR': .72, 'klicR': .28}, nu=20, nv=9, lem=.003, relief=lambda G: -.0014 * zvon(G['ea'] - .013, .002))
    for i in range(3):
        a0 = tr + .030 + i * .030
        k = (i + 1) / 3
        plat(f'lamela{i}', lambda s, v, a0=a0, i=i: A.bod(s * (1.7 - .06 * i), lerp(a0, a0 + .044, v), .0175 - .0035 * i + .004 * v + .004 * np.exp(-np.abs(s) / .06)), w={'ramR': 1 - k, 'pazeR': k}, nu=18, nv=2, lem=.002, relief=lambda G: nyty(G, [(x * G['u'].max(), .012) for x in (-.9, .9)], .004))
    trubka(T, 'nadlokti', A, tr + .105, tl_ - .055, lambda a, t: .0085 + .003 * np.exp(-np.abs(a) / .06), 'ocel', {'pazeR': 1}, 18, 6, lem=.0022, relief=lambda G: -.0012 * zvon(G['eb'] - .01, .0015) + .0012 * (np.abs(np.abs(G['s']) - .5) < .012))
    # loket s křídlem na vnitřní straně ohbí
    def loket(s, v):
        a = lerp(-1.55, 2.25, (s + 1) / 2)
        k = ss(1.25, 2.2, a)
        h = .040 + .034 * k
        t = tl_ + (v - .5) * 2 * h * np.sqrt(np.clip(1 - .8 * np.clip(s, 0, 1) ** 5 - .45 * np.clip(-s, 0, 1) ** 6, .05, 1))
        d = (t - tl_)
        return B.bod(a, t, .0125 + .019 * zvon(d, .035) * np.clip(np.cos(a / 1.25), 0, 1) + .016 * np.exp(-np.hypot(a / .3, d / .017)) + .032 * k ** 1.3 + .005 * k * np.exp(-np.abs(d) / .007))
    plat('loket', loket, w={'ohbR': 1}, nu=24, nv=10, lem=.0028, relief=lambda G: -.0013 * zvon(G['e'] - .011, .0016))
    for i, (x, y, k) in enumerate(((tl_ - .066, tl_ - .026, 'pazeR'), (tl_ + .028, tl_ + .068, 'loketR'))):
        plat(f'lok{i}', lambda s, v, x=x, y=y: B.bod(s * 1.75, lerp(x, y, v), .0105 + .003 * np.exp(-np.abs(s) / .06)), w={'ohbR': .5, k: .5}, nu=16, nv=2, lem=.002)
    trubka(T, 'predlokti', B, tl_ + .052, tz - .012, lambda a, t: .0085 + .0035 * np.exp(-np.abs(a) / .06) + .004 * ss(tz - .05, tz - .012, t) + .004 * ss(tl_ + .085, tl_ + .052, t), 'ocel', {'loketR': .6, 'zapR': .4}, 20, 9, lem=.0024,
           relief=lambda G: -.0012 * zvon(G['ea'] - .011, .0016) - .0014 * zvon(np.abs(G['s']) - .5, .006) + nyty(G, [(x * G['u'].max(), y) for x in (-.56, .56) for y in (.03, .15)], .004))
    for i, t in enumerate((tl_ + .10, tz - .065)):
        plat(f'rem_p{i}', lambda s, v, t=t: B.bod(s * 2.9, t + (v - .5) * .015, .0112), 'kuzeT', {'loketR': .6, 'zapR': .4}, 16, 1, lem=.0012, tl=.002)
    rukavice(T)
    zeleza(T)


def zeleza(T, plech=True):  # plechová rukavice: manžeta, hřbet, klouby a prsty
    P, j, J_ = T['k'], T['j'], T['jil']['R']
    B, tz = T['predl'], T['tp'][3]
    plat('manzeta', lambda s, v: B.bod(s * np.pi, lerp(tz + .012, tz - .088, v), lerp(.008, .034, v ** 1.25) + .004 * np.exp(-np.abs(s) / .03)), 'ocel', {'rukaR': .75, 'zapR': .25}, 20, 6, dokola=True, lem=.0028, otoc=True, relief=lambda G: -.0013 * zvon(G['eb'] - .012, .0018) + nyty(G, [(x * G['u'].max(), .1) for x in (-.6, -.2, .2, .6)], .004))
    wr, kn = P['rukaR'], P['prstR']
    ven = un((wr + kn) / 2 - J_['g'])
    ven = un(ven - un(kn - wr) * (ven @ un(kn - wr)))
    osa = J_['osa'] - un(kn - wr) * (J_['osa'] @ un(kn - wr))
    osa = un(osa - ven * (osa @ ven))

    def hrbet(s, v):  # klenutý plech přes hřbet ruky až na klouby
        c = lerp(wr, kn, lerp(-.06, 1.0, v)[..., None])
        si = np.interp(v, [0, .5, 1], [.033, .042, .046])
        x = s * 1.02
        zd = np.interp(v, [0, .55, .85, 1], [.026, .026, .026, .021])
        return c + osa * (np.sin(x * 1.35) * si)[..., None] + ven * (np.cos(x * 1.5) * zd - .004 + .003 * np.exp(-np.abs(s) / .1))[..., None]
    plat('hrbet', hrbet, w={'rukaR': 1}, nu=12, nv=7, lem=.0022, relief=lambda G: .0016 * np.abs(np.sin(G['s'] * np.pi * 2)) * G['v'] ** 2, otoc=True)
    # články prstů: všechny mají stejnou texturu
    je = T['je']
    for q in range(2, 6):
        R = [j[f'finger{q}-{i}.R'] for i in (1, 2, 3)] + [je[f'finger{q}-3.R']]
        o_ = J_['osa']
        for i in range(3):
            a, b = R[i], R[i + 1]
            d = un(b - a)
            v1 = (a + b) / 2 - J_['g']
            v1 = un(v1 - d * (v1 @ d))
            v2 = np.cross(d, v1)
            r = (.0128, .0118, .0108)[i] * (1 if q < 5 else .9)
            e = (-.12, .1) if i else (-.18, .12)
            def clanek(s, v, a=a, b=b, v1=v1, v2=v2, r=r, e=e):
                x = s * 1.35
                rr = r * (1 + .1 * v)
                return a + (b - a) * lerp(1 + e[1], e[0], v)[..., None] + v1 * (np.cos(x) * rr)[..., None] + v2 * (np.sin(x) * rr)[..., None]
            plat(f'prst{q}{i}', clanek, w={'prstR' if i == 0 else 'clanR': 1}, nu=4, nv=2, lem=.0011, tl=.0015, krok=.0011)
            if (q, i) != (2, 0):
                D[-1]['jako'] = 'prst20'
    a, b = j['finger1-2.R'], je['finger1-3.R']
    d = un(b - a)
    v1 = (a + b) / 2 - J_['g']
    v1 = un(v1 - d * (v1 @ d))
    v2 = np.cross(d, v1)
    plat('palec', lambda s, v: a + (b - a) * lerp(.95, -.25, v)[..., None] + v1 * (np.cos(s * 1.4) * .0145)[..., None] + v2 * (np.sin(s * 1.4) * .0145)[..., None], w={'palecR': 1}, nu=5, nv=3, lem=.0014, tl=.0015, krok=.0015)


def platy_noha(T):
    A, (t0, tk, ta) = T['noha'], T['tn']
    def stehno(s, v):
        a = lerp(-1.35, 1.95, (s + 1) / 2)
        th = .150 + .030 * ss(.2, -1.2, a) - .025 * ss(.4, 1.7, a)
        t = lerp(th, tk - .062, v)
        return A.bod(a, t, .0105 + .006 * np.exp(-np.abs(a) / .07) + .004 * ss(.2, 0, v) - .036 * ss(.255, .12, t))  # pod suknicí užší, aby ji neprorazil
    plat('stehno', stehno, w={'stehR': 1}, nu=22, nv=13, lem=.0032, relief=lambda G: -.0015 * zvon(G['ea'] - .016, .002) + .0032 * zvon(G['ea'] - .045 - .02 * G['s'] ** 2, .0032) * (np.abs(G['s']) < .82))
    for i, (x, y, k) in enumerate(((tk - .088, tk - .036, 'stehR'), (tk + .034, tk + .082, 'lytR'))):
        plat(f'kol{i}', lambda s, v, x=x, y=y: A.bod(s * 1.62, lerp(x, y, v), .0125 + .0045 * np.exp(-np.abs(s) / .05)), w={'kolR': .5, k: .5}, nu=18, nv=2, lem=.0022, relief=lambda G: nyty(G, [(x * G['u'].max(), G['y'].max() / 2) for x in (-.92, .92)], .004))

    def koleno(s, v):
        a = lerp(-1.5, 2.2, (s + 1) / 2)
        k = ss(1.15, 2.1, a)
        h = .050 + .026 * k
        t = tk + (v - .5) * 2 * h * np.sqrt(np.clip(1 - .8 * np.clip(s, 0, 1) ** 5 - .45 * np.clip(-s, 0, 1) ** 6, .05, 1))
        d = t - tk
        return A.bod(a, t, .014 + .017 * zvon(d, .045) * np.clip(np.cos(a / 1.2), 0, 1) + .012 * np.exp(-np.hypot(a / .16, d / .035)) + .034 * k ** 1.3 + .006 * k * np.exp(-np.abs(d) / .009))
    plat('koleno', koleno, w={'kolR': 1}, nu=24, nv=10, lem=.003, relief=lambda G: -.0014 * zvon(G['e'] - .012, .0018))
    trubka(T, 'holen', A, tk + .058, ta - .012, lambda a, t: .0085 + .0065 * np.exp(-np.abs(a) / .07) + .005 * ss(ta - .05, ta - .012, t), 'ocel', {'lytR': 1}, 22, 14, lem=.0026,
           relief=lambda G: -.0013 * zvon(G['ea'] - .012, .0018) - .0014 * zvon(np.abs(G['s']) - .5, .005) + nyty(G, [(x * G['u'].max(), y) for x in (-.55, .55) for y in (.06, .2, .32)], .0042))
    for n, t, w in (('rem_s0', tk - .20, 'stehR'), ('rem_s1', tk - .105, 'stehR')):
        plat(n, lambda s, v, t=t: A.bod(np.pi + .3 + s * 1.55, t + (v - .5) * .022, .0125), 'kuzeT', {w: 1}, 12, 1, lem=.0012, tl=.002)


def bota(T, mat, vys=None, k0=.0062, plech=False):  # bota podél osy lýtko–kotník–špička, podrážka zploštělá
    O = T['bota']
    Ltt = O.L
    t0 = 0 if vys is None else vys

    def tvar(a, t, off):
        k = np.sqrt(np.clip(1 - np.clip((t - (Ltt - .06)) / .062, 0, 1) ** 2., .0, 1))
        P = O.bod(a, t, 0)
        i = lambda X: np.stack([np.interp(t, O.t, X[:, q]) for q in range(3)], -1)
        C = i(O.C)
        R = P - C
        r = np.linalg.norm(R, axis=-1, keepdims=True)
        spi = ss(Ltt - .14, Ltt - .02, t)
        P = C + R / np.maximum(r, 1e-6) * (r * (1 - spi * (.2 * np.abs(np.sin(a)) + .26 * np.clip(np.cos(a), 0, 1)))[..., None] + np.asarray(off)[..., None]) * k[..., None]
        P[..., 1] = np.where(P[..., 1] < .012, .012 - (.012 - P[..., 1]) * .25, P[..., 1])
        P[..., 1] = np.maximum(P[..., 1], .001)
        return P
    zah = lambda G: (noise(G['P'].reshape(-1, 3) * [1, 1.9, 1], 30, 4).reshape(G['u'].shape) - .5) * .006 * ss(.055, .10, G['P'][..., 1]) * ss(.02, .06, G['eb'])
    def w(X):
        W = vahy_z_tela(T, X, maska(T, 'lytR', 'nohaR', 'spicR', 'stehR') > .5)
        return pomoc(W)
    # švy: podrážka, svršek
    plat('bota', lambda s, v: tvar(s * np.pi, lerp(t0, Ltt + .002, v), np.full(s.shape, k0) + (0 if plech else .004) * ss(.12, 0, v)), mat, w, 18, 22, dokola=True, lem=.0028, tl=.004,
         relief=lambda G: zah(G) - .0014 * zvon(G['P'][..., 1] - .0155, .0016) + .0012 * ss(.0145, .012, G['P'][..., 1]))
    return tvar


def strevice(T):  # plechová bota z lamel
    tvar = bota(T, 'kuzeT', .215, .003, True)
    Ltt = T['bota'].L
    d = T['bota'].zlom
    N = 7
    kr = np.linspace(d[2] - .035, Ltt - .012, N)
    for i in range(N - 1):
        k = i / (N - 2)
        w = {'nohaR': 1} if kr[i] < d[3] - .03 else {'spicR': 1}
        plat(f'strevic{i}', lambda s, v, i=i: tvar(s * lerp(1.95, 1.75, i / N), lerp(kr[i] - .010, kr[i + 1] + (.0125 if i == N - 2 else .006), v), .0105 - .0035 * v + .003 * np.exp(-np.abs(s) / .06)), w=w, nu=14, nv=3 if i < N - 2 else 4, lem=.0019, relief=lambda G: nyty(G, [(x * G['u'].max(), .012) for x in (-.88, .88)], .0036))


BAR = dict(ocel=(.55, .56, .58, 1), kuze=(.16, .09, .05, 1), kuzeT=(.06, .04, .03, 1), latka=(.35, .12, .05, 1), krouzky=(.3, .3, .32, 1), kabat=(.5, .4, .2, 1), nohavice=(.3, .27, .2, 1), mosaz=(.4, .28, .1, 1), platno=(.4, .3, .2, 1), nahled=(.5, .5, .5, 1))


def ukaz(n, cams, res=(560, 900)):  # náhled s levou stranou
    O = []
    for d in D:
        o = d['hi']
        o.color = BAR[d['mat']]
        O.append(o)
        if d['zrc']:
            q = o.copy()
            q.scale = (-1, 1, 1)
            bpy.context.collection.objects.link(q)
            O.append(q)
    L.nahled(n, O, cams, res)


BLIZ = lambda T: ((1.1, 1.35, -1.3, .3, 1.2, -.02), (T['k']['rukaR'][0] + .45, T['k']['rukaR'][1] + .15, -.6, T['k']['rukaR'][0], T['k']['rukaR'][1] - .03, T['k']['rukaR'][2]), (.75, .55, -1.35, .17, .42, -.02), (1.0, .35, -.75, .235, .07, -.08), (.9, 1.35, .75, .36, 1.2, -.02), (0, 1.3, -1.7, 0, 1.2, 0))
CELE = ((0, 1.1, -4.3, 0, .92, 0), (2.9, 1.3, -3.0, 0, .92, 0), (-1.2, 1.3, 4.1, 0, .92, 0))

# ---------- celé postavy ----------
KRO = .088  # velikost výřezu kroužkového pletiva
kr_uv = lambda n, m: (lambda a, y, tr: (np.where(tr, a / (2 * np.pi) * n, a / (2 * np.pi) * m), y / KRO))  # kroužky: celý počet opakování dokola
sum_ = lambda X, f, s: noise(X, f, s) - .5


def nohavice(T, mat, uv=False, konec=None, off=None, zv=1., lem=.27):
    A, (t0, tk, ta) = T['noha'], T['tn']
    OD = .05  # nahoře se nohavice zužují, aby při kroku neprorazily suknici
    def w(X):
        return pomoc(vahy_z_tela(T, X, maska(T, 'stehR', 'lytR', 'nohaR', 'panev', 'bricho') > .3))
    def re(G):
        X, t = G['P'].reshape(-1, 3), G['v'] * ((konec or ta + .02) - OD) + OD
        h = sum_(X * [1, 1.8, 1], 17, 5).reshape(t.shape) * .010 + sum_(X * [1, 2.6, 1], 38, 2).reshape(t.shape) * .005
        return h * zv * (.35 + zvon(t - tk, .09) + .9 * ss(ta - .16, ta - .02, t)) * (1.2 if mat == 'krouzky' else 1)
    trubka(T, 'nohavice', A, OD, konec or ta + .02, lambda a, t: (off or (.0065 if mat == 'krouzky' else .0045)) - .046 * ss(lem, lem - .17, t), mat, w, 18, 26, relief=re, lem=0, tl=0, krok=.004,
           uv1=(lambda s, v: (s * 2.5, v * (ta) / KRO)) if uv else None)


def pasek(T, o, y, sir=.017, spona=True, off=.004):  # opasek kolem hotového oděvu
    o.data.calc_loop_triangles()
    X = body(o)
    m = np.abs(X[:, 1] - y) < .06
    b = bvh(X, [t.vertices[:] for t in o.data.loop_triangles if m[t.vertices[0]] and abs(X[t.vertices[0], 0]) < .3])
    O = Obal(b, [[0, y - .045, .004], [0, y + .045, .004]], [0, 0, -1], far=.4, krok=.004, S=[1, 0, 0], konvex=True, okoli=1.5, hladko=.004)
    w = {'bricho': .75, 'panev': .25}
    trubka(T, 'opasek', O, .045 - sir, .045 + sir, off, 'kuzeT', w, 40, 2, lem=.0016, tl=.003, zrc=False, relief=lambda G: -.0008 * zvon(G['e'] - .005, .0009))
    if spona:
        P0 = O.bod(0., .045, off + .003)
        def prez(s, v):
            return O.bod(.06 + s * .13, .045 + (v - .5) * .046, off + .0035)
        plat('prezka', prez, 'mosaz', w, 4, 3, zrc=False, lem=0, tl=.003, krok=.0009, relief=lambda G: .003 * valecek(np.clip(G['e'], 0, .012), .0045) / .0045 + .0026 * zvon(G['v'] - .5, .05) * (G['s'] < .2))
        def konec(s, v):  # volný konec visí dolů
            q = O.bod(-.24, .045 - .012, off + .004)
            t = lerp(.21, 0, v)
            return np.stack([q[0] + s * .0145, q[1] - t, q[2] - .006 - .03 * np.sin(np.clip(t / .21, 0, 1) * 1.3) * .8], -1)
        plat('cip_pasku', konec, 'kuzeT', {'panev': .4, 'suk0': .6}, 2, 8, zrc=False, lem=.0014, tl=.0025, relief=lambda G: -.0008 * zvon(G['e'] - .005, .0009) + nyty(G, [(0, .02)], .004))
    return O


def manzeta(T, a=.10, r=.026):  # kožená manžeta rukavice
    B, tz = T['predl'], T['tp'][3]
    plat('manz_k', lambda s, v: B.bod(s * np.pi, lerp(tz + .016, tz - a, v), lerp(.0045, r, v ** 1.4)), 'kuze', {'rukaR': .6, 'zapR': .4}, 18, 5, dokola=True, lem=.0018, tl=.003, otoc=True,
         relief=lambda G: sum_(G['P'].reshape(-1, 3), 45, 3).reshape(G['u'].shape) * .004 - .0008 * zvon(G['eb'] - .008, .001) - .0008 * zvon(G['ea'] - .018, .0012))


def postava0(T):  # prošívanice, nohavice, vysoké boty
    def prosiv(a, y, w, ar, t, X):
        k = np.where(w > .5, np.abs(np.sin(ar * 5.5)), np.abs(np.sin(a * 15)))
        h = .0075 * (k ** .55 - .35)
        cy = T['j']['neck01'][1] - .22
        svm = -.004 * zvon(np.abs(a) * .17, .0035) * (w < .3) * (X[:, 2] < 0)  # rozparek na knoflíky
        return h * np.where(w > .5, ss(-.02, .03, t) * ss(.43, .36, t), (1 - .9 * zvon(y - T['pasY'] + .012, .022)) * ss(1.42, 1.36, X[:, 1])) + svm + sum_(X, 14, 6) * .006 - .003 * zvon(w - .5, .1)
    o = satna(T, 'kabatec', dict(lem=.62, sirka=.30, volno=.03, vule=.027, pas=.8, rukav=.02, vystrih=.0, seed=4), 'latka', 7000, prosiv, tah=45, ohyb=6, hmota=.35)
    O = pasek(T, o, T['pasY'] - .012, off=.006)
    b = bvh(body(o), [t.vertices[:] for t in o.data.loop_triangles])
    for i in range(8):  # knoflíky
        y = 1.40 - i * .043
        q = b.ray_cast(Vector((0, y, -.5)), Vector((0, 0, 1)), .6)[0]
        if q is None:
            continue
        z = q.z
        plat(f'knof{i}', lambda s, v, y=y, z=z: np.stack([np.sin(s * np.pi) * np.sin(v * 1.6) * .0095, y + np.cos(s * np.pi) * np.sin(v * 1.6) * .0095, z - .0065 - np.cos(v * 1.6) * .0075], -1), 'kuzeT', {'hrud': 1} if y > 1.22 else {'hrud': .5, 'bricho': .5}, 7, 2, dokola=True, zrc=False, lem=0, tl=0, krok=.001)
        if i:
            D[-1]['jako'] = 'knof0'
    nohavice(T, 'nohavice', konec=T['tn'][1] + .17, off=.0035, lem=.29)
    bota(T, 'kuze', 0)
    # ohrnutý okraj bot
    A, tk = T['noha'], T['tn'][1]
    trubka(T, 'ohrnuti', A, tk + .12, tk + .19, lambda a, t: .0125 + .004 * zvon(t - tk - .155, .02), 'kuzeT', {'lytR': 1}, 18, 3, lem=.0022, tl=.005, relief=lambda G: sum_(G['P'].reshape(-1, 3), 40, 3).reshape(G['u'].shape) * .004)
    rukavice(T)
    manzeta(T)
    zaves(T, 'kapuce', [o], 'platno', lambda a: .165 - .018 * np.cos(a * 2), jem=.017, relief=lambda G: (np.sin(G['s'] * np.pi * 7 + 1) * .5 + np.sin(G['s'] * np.pi * 11) * .4) * .006 * ss(.2, .6, G['v']) + (np.sin(G['v'] * 60 + np.sin(G['s'] * 9) * 2) * .0035) * ss(.55, .25, G['v']))
    return o


def postava1(T):  # kroužková košile, přes ni varkoč s erbem
    k = satna(T, 'kosile', dict(lem=.535, sirka=.34, volno=.05, vule=.017, pas=.9, rukav=.56, vystrih=.0, seed=5), 'krouzky', 5200, lambda a, y, w, ar, t, X: sum_(X * [1, 1.4, 1], 16, 3) * .007, ohyb=.25, hmota=.6, uv1=kr_uv(13, 5), sub=1)
    v = satna(T, 'varkoc', dict(lem=.585, sirka=.62, volno=.06, vule=.034, pas=1, rukav=.5, vystrih=-.03, seed=8, prur=.0), 'kabat', 6000, lambda a, y, w, ar, t, X: sum_(X * [1, 1.6, 1], 26, 3) * .0035, rukavy=False, prek=(k,), ohyb=.5, uv1=lambda a, y, tr: (.5 - a / np.pi * .92, (y - 1.2) / .9 + .5))
    pasek(T, v, T['pasY'])
    nohavice(T, 'krouzky', True, T['tn'][1] + .17, .005, lem=.33)
    bota(T, 'kuze', 0)
    A, tk = T['noha'], T['tn'][1]

    def koleno(s, v):  # kolenní miska na řemínku
        t = tk + (v - .5) * 2 * .062 * np.sqrt(np.clip(1 - .75 * s ** 6, .05, 1))
        a = s * 1.45
        return A.bod(a, t, .012 + .015 * zvon(t - tk, .045) * np.clip(np.cos(a), 0, 1) + .008 * np.exp(-np.hypot(a / .2, (t - tk) / .035)))
    plat('koleno', koleno, w={'kolR': 1}, nu=18, nv=9, lem=.0028, relief=lambda G: -.0014 * zvon(G['e'] - .012, .0018) + nyty(G, [(x * G['u'].max(), G['y'].max() / 2) for x in (-.88, .88)], .0045))
    plat('rem_k', lambda s, v: A.bod(np.pi + s * 1.9, tk + (v - .5) * .02, .0105), 'kuzeT', {'kolR': 1}, 14, 1, lem=.0012, tl=.002)
    B, tl_, tz = T['predl'], T['tp'][2], T['tp'][3]
    trubka(T, 'natepnik', B, tl_ + .085, tz - .02, .0065, 'kuze', {'loketR': .55, 'zapR': .45}, 18, 6, lem=.0022, tl=.003)
    for i in range(6):  # ocelové lišty na koženém nátepníku
        a0 = (i - 2.5) * .52
        plat(f'lista{i}', lambda s, v, a0=a0: B.bod(a0 + s * .19 * lerp(1, .82, v), lerp(tl_ + .10, tz - .030, v), .0105), 'ocel', {'loketR': .55, 'zapR': .45}, 2, 5, lem=.0014, tl=.0025, relief=lambda G: nyty(G, [(0, .012), (0, G['y'].max() - .012)], .004) + .0012 * zvon(G['s'], .3))
        if i:
            D[-1]['jako'] = 'lista0'
    rukavice(T)
    zeleza(T)
    zaves(T, 'zaves', [k, v], 'krouzky', lambda a: .185 - .015 * np.cos(a * 2), jem=.010, uv1=lambda s, v: (s * 5.5, v * 3.2), relief=lambda G: (np.sin(G['s'] * np.pi * 6 + 1) + np.sin(G['s'] * np.pi * 10)) * .0035 * ss(.45, 1, G['v']))
    return k


def postava2(T):  # plátová zbroj přes kroužkovou košili
    def skryj(X, ruk, t):  # pod pláty není nic vidět
        y = X[:, 1]
        a = np.arctan2(X[:, 0], -X[:, 2])
        tr = ~ruk & (y > .93) & (y < 1.40) & ((np.abs(a) < 1.0) | (np.abs(a) > 2.2))
        tr |= ~ruk & (y > .925) & (y < np.where((np.abs(a) > 1.2) & (np.abs(a) < 2.0), 1.10, 1.13))
        return tr | (ruk & (t > .10) & (t < .20)) | (ruk & (t > .335))
    def dolad(o):  # suknice se vychyluje přesně jako obruče nad ní a pod spodní obručí se stáhne k tělu, ať jí při zvednutém koleni neprolezou kroužky
        X = body(o)
        m = (np.abs(X[:, 0]) < .3) & (X[:, 1] < .95)
        V = {k: vahy(o, 'b_' + k) for k in KOSTI if o.vertex_groups.get('b_' + k)}
        N = sukne(T, X, vahy_k(len(X), panev=1.), T['k']['panev'][1] - .03, np.ones(len(X)))
        j = ss(.95, .93, X[:, 1]) * m
        for i, k in enumerate(KOSTI):
            if k in V:
                o.vertex_groups.remove(o.vertex_groups['b_' + k])
            vaha(o, 'b_' + k, V.get(k, 0) * (1 - j) + N[:, i] * j)
        d = X[:, [0, 2]] - [0, T['k']['panev'][2]]
        X[:, [0, 2]] -= d / np.maximum(np.linalg.norm(d, axis=1), 1e-6)[:, None] * (ss(.862, .888, X[:, 1]) * m * .012)[:, None]
        nastav(o, X)
    k = satna(T, 'kosile', dict(lem=.665, sirka=.26, volno=.03, vule=.010, pas=0, rukav=.40, vystrih=.0, seed=6), 'krouzky', 3600, lambda a, y, w, ar, t, X: sum_(X * [1, 1.4, 1], 16, 3) * .006, ohyb=.25, hmota=.6, uv1=kr_uv(13, 5), sub=1, skryj=skryj, stehna=.016, boky=-.03, dolad=dolad)
    k.data.calc_loop_triangles()
    X = body(k)
    T['suknice'] = Obal(bvh(X, [t.vertices[:] for t in k.data.loop_triangles if X[t.vertices[0], 1] < 1.0 and abs(X[t.vertices[0], 0]) < .3]), [[0, .68, .004], [0, .905, .004]], [0, 0, -1], far=.45, S=[1, 0, 0], konvex=True, okoli=2, hladko=.02)
    nohavice(T, 'krouzky', True, T['tn'][1] + .075, .0025, .3, lem=.26)
    platy_trup(T), platy_ruka(T), platy_noha(T), strevice(T)
    V = {d['n']: d['hi'] for d in D}
    zaves(T, 'zaves', [V['predni'], V['zada'], V['cepec'], k], 'krouzky', lambda a: .178 - .015 * np.cos(a * 2), jem=.009, uv1=lambda s, v: (s * 5.5, v * 3.2), relief=lambda G: (np.sin(G['s'] * np.pi * 6 + 1) + np.sin(G['s'] * np.pi * 10)) * .003 * ss(.45, 1, G['v']))
    return k

# ---------- zapečení a výpis ----------
RES, OKRAJ = 2048, 4
MER = 1.035  # hra: o kousek větší postava
HUST = dict(ruka=1.5, prst20=1.5, palec=1.4, hrbet=1.35, manzeta=1.15, nohavice=.6, knof0=1.4, prezka=1.8, zaves=.8, predni=1.1, kosile=.75)


def rozloz(R):  # umístění obdélníků do čtverce 1 × 1, vrací společné měřítko a polohy
    o = sorted(range(len(R)), key=lambda i: -max(R[i]))

    def zkus(k):
        volno, ven = [(0., 0., 1., 1.)], {}
        for i in o:
            w, h = R[i][0] * k + 2 * OKRAJ / RES, R[i][1] * k + 2 * OKRAJ / RES
            m = [(min(c - a - w, d - b - h), max(c - a - w, d - b - h), a, b) for a, b, c, d in volno if c - a >= w and d - b >= h]
            if not m:
                return None
            _, _, x, y = min(m)
            ven[i] = (x, y)
            n = []
            for a, b, c, d in volno:
                if x >= c or x + w <= a or y >= d or y + h <= b:
                    n.append((a, b, c, d))
                    continue
                n += [q for q in ((a, b, x, d), (x + w, b, c, d), (a, b, c, y), (a, y + h, c, d)) if q[2] - q[0] > .004 and q[3] - q[1] > .004]
            volno = [q for i_, q in enumerate(n) if not any(j_ != i_ and p[0] <= q[0] and p[1] <= q[1] and p[2] >= q[2] and p[3] >= q[3] and (p != q or j_ < i_) for j_, p in enumerate(n))]
        return ven
    a, b = .01, 3.
    for _ in range(22):
        m = (a + b) / 2
        a, b = (m, b) if zkus(m) else (a, m)
    return a, zkus(a)


def ao_vsech():  # zastínění všech podrobných sítí naráz, i s levou stranou
    sc = bpy.context.scene
    P, F, n0, ro = [], [], 0, []
    for zr in (0, 1):
        for d in D:
            if zr and not d['zrc']:
                continue
            X = body(d['hi']) * [-1 if zr else 1, 1, 1]
            me = d['hi'].data
            me.calc_loop_triangles()
            t = np.empty(len(me.loop_triangles) * 3, np.int32)
            me.loop_triangles.foreach_get('vertices', t)
            t = t.reshape(-1, 3)
            P.append(X)
            F.append((t[:, ::-1] if zr else t) + n0)
            if not zr:
                ro.append((n0, n0 + len(X)))
            n0 += len(X)
    P, F = np.concatenate(P), np.concatenate(F)
    me = bpy.data.meshes.new('ao')
    me.vertices.add(len(P))
    me.vertices.foreach_set('co', P.astype(np.float32).ravel())
    me.loops.add(F.size)
    me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set('loop_start', np.arange(0, F.size, 3, dtype=np.int32))
    me.update()
    me.validate()
    o = bpy.data.objects.new('ao', me)
    bpy.context.collection.objects.link(o)
    me.shade_smooth()
    for q in bpy.data.objects:
        q.hide_render = q is not o
    a = me.color_attributes.new('ao', 'FLOAT_COLOR', 'POINT')
    me.color_attributes.active_color = a
    m = bpy.data.materials.new('bily')
    me.materials.append(m)
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    sc.cycles.samples = 12
    bpy.ops.object.bake(type='AO', target='VERTEX_COLORS', use_selected_to_active=False)
    c = np.empty(len(P) * 4, np.float32)
    a.data.foreach_get('color', c)
    c = c.reshape(-1, 4)[:, 0]
    bpy.data.objects.remove(o)
    for d, (x, y) in zip(D, ro):
        k = d['hi'].data.color_attributes.new('ao', 'FLOAT_COLOR', 'POINT')
        v = np.clip(c[x:y], 0, 1)
        E = hrany(d['hi'])
        dd = np.maximum(np.bincount(E.ravel(), minlength=len(v)), 1)
        for _ in range(3):  # vyhladí šum
            v = v * .4 + (np.bincount(E[:, 0], v[E[:, 1]], len(v)) + np.bincount(E[:, 1], v[E[:, 0]], len(v))) / dd * .6
        v = v.astype(np.float32)
        k.data.foreach_set('color', np.column_stack([v, v, v, np.ones_like(v)]).ravel())
    return len(P)


def zapec(rep):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.use_denoising = False
    sc.render.threads_mode, sc.render.threads = 'FIXED', int(os.environ.get('VLAKEN', 2))
    if not sc.world:
        sc.world = bpy.data.worlds.new('w')
    sc.world.light_settings.distance = .2
    rep('zastínění', ao_vsech())
    B = [d for d in D if 'jako' not in d]
    k, xy = rozloz([(d['roz'][0] * HUST.get(d['n'], 1), d['roz'][1] * HUST.get(d['n'], 1)) for d in B])
    At = np.full((RES, RES, 3), (.5, .5, 1.))
    mt = bpy.data.materials.new('cil')
    mt.use_nodes = True
    tn = mt.node_tree.nodes.new('ShaderNodeTexImage')
    mt.node_tree.nodes.active = tn
    ma = bpy.data.materials.new('aom')
    ma.use_nodes = True
    n, l = ma.node_tree.nodes, ma.node_tree.links
    n.clear()
    e, o, t = n.new('ShaderNodeEmission'), n.new('ShaderNodeOutputMaterial'), n.new('ShaderNodeVertexColor')
    t.layer_name = 'ao'
    l.new(t.outputs[0], e.inputs[0])
    l.new(e.outputs[0], o.inputs[0])
    for i, d in enumerate(B):
        h = HUST.get(d['n'], 1) * k
        w_, h_ = max(8, int(d['roz'][0] * h * RES)), max(8, int(d['roz'][1] * h * RES))
        x, y = int(xy[i][0] * RES) + OKRAJ, int(xy[i][1] * RES) + OKRAJ
        d['kam'] = (x / RES, y / RES, w_ / RES, h_ / RES)
        lo, hi = d['lo'], d['hi']
        # místní souřadnice přes celý obrázek
        a, b, c, e_ = d.get('plocha', (0, 0, 1, 1))
        ul = lo.data.uv_layers['uv']
        u = np.zeros(len(lo.data.loops) * 2, np.float32)
        ul.data.foreach_get('uv', u)
        u = (u.reshape(-1, 2) - [a, b]) / [c - a, e_ - b]
        ul.data.foreach_set('uv', u.astype(np.float32).ravel())
        lo.data.uv_layers.active = ul
        for q in (lo, hi):
            q.data.materials.clear()
            q.data.shade_smooth()
        lo.data.materials.append(mt)
        hi.data.materials.append(ma)
        for q in bpy.data.objects:
            q.hide_render = q not in (lo, hi)
        bpy.ops.object.select_all(action='DESELECT')
        hi.select_set(True)
        lo.select_set(True)
        bpy.context.view_layer.objects.active = lo
        sc.cycles.samples = 1
        V = {}
        for n_, ty in (('n', 'NORMAL'), ('a', 'EMIT')):
            im = bpy.data.images.new('b', w_, h_, float_buffer=True, is_data=True)
            im.generated_color = (.5, .5, 1, 1)
            tn.image = im
            bpy.ops.object.bake(type=ty, use_selected_to_active=True, cage_extrusion=.012, max_ray_distance=.035, normal_space='TANGENT', use_clear=False, margin=6, margin_type='EXTEND')
            z = np.empty(w_ * h_ * 4, np.float32)
            im.pixels.foreach_get(z)
            V[n_] = z.reshape(h_, w_, 4)[:, :, :3].astype(float)
            bpy.data.images.remove(im)
        q = np.dstack([V['n'][..., :2], V['a'][..., 0]])
        q = np.pad(q, ((OKRAJ, OKRAJ), (OKRAJ, OKRAJ), (0, 0)), mode='edge')
        At[y - OKRAJ:y + h_ + OKRAJ, x - OKRAJ:x + w_ + OKRAJ] = q
    J_ = {d['n']: d for d in B}
    for d in D:
        if 'jako' in d:
            d['kam'] = J_[d['jako']]['kam']
    rep('zapečeno, bodů na metr', round(k * RES))
    return At


def vypis(At, T, cislo):
    P, N, U, U1, M, WI, WV, I, info = [], [], [], [], [], [], [], [], []
    MATY = ['ocel', 'krouzky', 'latka', 'platno', 'kabat', 'nohavice', 'kuze', 'kuzeT', 'mosaz']
    D.sort(key=lambda d: MATY.index(d['mat']))
    for d in D:
        me = d['lo'].data
        m = d['lo'].modifiers.new('t', 'TRIANGULATE')
        if any(len(p.vertices) > 3 for p in me.polygons):
            d['lo'].modifiers[-1].keep_custom_normals = False
            X0, N0 = body(d['lo']), normaly(d['lo'])
            pouzij(d['lo'])
            me = d['lo'].data
        else:
            d['lo'].modifiers.clear()
            X0, N0 = body(d['lo']), normaly(d['lo'])
        nl = len(me.loops)
        vi = np.empty(nl, np.int32)
        me.loops.foreach_get('vertex_index', vi)
        def uv(n):
            a = np.zeros(nl * 2, np.float32)
            if me.uv_layers.get(n):
                me.uv_layers[n].data.foreach_get('uv', a)
            return a.reshape(-1, 2).astype(float)
        a = uv('uv')
        x, y, w, h = d['kam']
        a = np.clip(a, 0, 1) * [w, h] + [x, y]
        q, first, inv = np.unique(np.column_stack([vi, np.round(a * 65535), np.round(uv('uv1') * 2048)]).astype(np.int64), axis=0, return_index=True, return_inverse=True)
        W = d['W'][q[:, 0]]
        o = np.argsort(-W, 1)[:, :4]
        v = np.take_along_axis(W, o, 1)
        v = v / np.maximum(v.sum(1, keepdims=True), 1e-6)
        z = np.round(v * 255).astype(int)
        z[:, 0] += 255 - z.sum(1)
        P.append(X0[q[:, 0]]), N.append(N0[q[:, 0]]), U.append(q[:, 1:3]), U1.append(q[:, 3:5]), WI.append(o), WV.append(z)
        t = inv.reshape(-1, 3)
        n = [np.cross(X0[vi[3 * i_ + 1]] - X0[vi[3 * i_]], X0[vi[3 * i_ + 2]] - X0[vi[3 * i_]]) @ N0[vi[3 * i_]] for i_ in range(0, len(t), 7)]
        if np.mean(np.array(n) > 0) < .5:
            print('POZOR obrácené', d['n'])
        I.append(t)
        info.append([d['n'], d['mat'], int(d['zrc']), len(q), len(t)])
    np.savez(os.path.join(OUT, f'r{cislo}.npz'), P=np.concatenate(P) * MER, N=np.concatenate(N), U=np.concatenate(U), U1=np.concatenate(U1), WI=np.concatenate(WI), WV=np.concatenate(WV), I=np.concatenate(I), At=At.astype(np.float32),
             info=repr(info), kosti=repr({a: [round(float(x) * MER, 4) for x in b] for a, b in T['k'].items()}), oci=T['oci'] * MER, jil=repr({S: {a: [round(float(x) * (MER if a == 'g' else 1), 4) for x in b] for a, b in g.items()} for S, g in T['jil'].items()}))
    print('vrcholů', sum(map(len, P)), 'trojúhelníků', sum(map(len, I)))


def slozit():
    import base64, json
    from PIL import Image
    raw, inf = [], []
    for c in range(3):
        d = np.load(os.path.join(OUT, f'r{c}.npz'), allow_pickle=False)
        i = eval(str(d['info']), {'__builtins__': {}})
        raw += [np.round(d['P'] * 12000).astype('<i2').tobytes(), d['U'].astype('<u2').tobytes(), d['U1'].astype('<i2').tobytes(), d['I'].astype('<u2').tobytes(), np.round(d['N'] * 127).astype('i1').tobytes(), d['WI'].astype('u1').tobytes(), d['WV'].astype('u1').tobytes()]
        inf.append(dict(v=len(d['P']), t=len(d['I']), d=i))
        a = np.clip(d['At'], 0, 1)[::-1]
        p = os.path.join(H.HRA, 'tex', f'rytir{c}_n.jpg')
        Image.fromarray((a * 255 + .5).astype(np.uint8)).save(p, quality=88, subsampling=0, optimize=True)
        print(p, os.path.getsize(p) // 1024, 'kB', inf[-1]['v'], inf[-1]['t'])
    ev = lambda k: eval(str(d[k]), {'__builtins__': {}})
    p = os.path.join(H.HRA, 'js', 'rytiri.js')
    with open(p, 'w', encoding='utf-8') as f:
        f.write("'use strict';\n// Vytvořil nastroje/rytiri.py: tělo a tři zbroje s kostrou. Tělo z dat MakeHuman (CC0). d = díly [název, materiál, zrcadlit doleva, vrcholů, trojúhelníků], b = sítě.\n")
        f.write('const RYTIRI = ' + json.dumps(dict(q=12000, kosti=KOSTI, klid=ev('kosti'), jilec=ev('jil'), oci=[round(float(x), 4) for x in d['oci']], z=inf), separators=(',', ':')) + ';\n')
        f.write("RYTIRI.b = '" + base64.b64encode(b''.join(raw)).decode() + "';\n")
    print('rytiri.js', os.path.getsize(p) // 1024, 'kB')
if __name__ == '__main__' and KDO == ['telo']:
    T = postav()
    o = novy('telo', T['V'], F0[(F0 < NB).all(1)])
    for k, v in T['k'].items():
        if k[-1] != 'L' and k[:3] not in ('suk', 'lam', 'tas'):
            print(k, np.round(v, 3))
    print('oci', T['oci'], T['jil']['R'])
    g = T['jil']['R']
    bpy.ops.mesh.primitive_cylinder_add(radius=.016, depth=.5, location=g['g'])
    c = bpy.context.object
    c.name = 'jilec'
    c.rotation_mode = 'QUATERNION'
    c.rotation_quaternion = Vector(g['osa']).to_track_quat('Z', 'Y')
    w = T['k']['rukaR']
    nahled('telo', [o, c], ((.0, 1.0, -4.2, 0, .88, 0), (w[0] + .5, w[1] + .1, -.55, w[0], w[1] - .04, w[2]), (w[0] - .5, w[1] + .15, -.4, w[0], w[1] - .04, w[2])))

if __name__ == '__main__' and KDO[0] == 'platy':
    import time
    t_ = time.time()
    T = zaklad()
    print('obaly', round(time.time() - t_, 1), T['tp'], T['tn'], T['bota'].zlom, flush=True)
    platy_trup(T), platy_ruka(T), platy_noha(T), strevice(T)
    print('platy', round(time.time() - t_, 1), sum(sum(len(p.vertices) - 2 for p in d['lo'].data.polygons) * (2 if d['zrc'] else 1) for d in D), 'trojúhelníků', len(D), 'dílů', flush=True)
    Q = T['k']
    ukaz('platy', [(CELE + BLIZ(T))[int(c)] for c in (KDO[1] if len(KDO) > 1 else '012345')], (560, 700))
    print('hotovo', round(time.time() - t_, 1))

if __name__ == '__main__' and KDO[0] in '012':
    import time
    t_ = time.time()
    rep = lambda *x: print(*x, round(time.time() - t_, 1), flush=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.gravity = (0, -9.81, 0)
    T = zaklad()
    T['pasY'] = T['j']['spine04'][1] * .55 + T['j']['spine03'][1] * .45
    print('pas', T['pasY'])
    (postava0, postava1, postava2)[int(KDO[0])](T)
    rep('modely', sum(sum(len(p.vertices) - 2 for p in d['lo'].data.polygons) * (2 if d['zrc'] else 1) for d in D), 'trojúhelníků', len(D), 'dílů')
    if len(KDO) > 1:
        ukaz('t' + KDO[0], [(CELE + BLIZ(T))[int(c)] for c in KDO[1]], (520, 760))
        rep('náhled')
    else:
        vypis(zapec(rep), T, int(KDO[0]))
        rep('hotovo')
if __name__ == '__main__' and KDO == ['slozit']:
    slozit()
