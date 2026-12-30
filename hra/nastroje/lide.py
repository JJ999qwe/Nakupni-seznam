#!/usr/bin/env python3
"""Postaví diváky: tělo z dat MakeHuman (CC0) jako podklad, na něm oděv ze skutečné simulace látky.

Příprava: python3 -m venv v && v/bin/pip install bpy scipy pillow   (Blender jako knihovna)
Použití:  v/bin/python lide.py SLOZKA/ara3d-data/package/assets PRACOVNI_SLOZKA KDO...   jedna postava, asi 2 minuty
          v/bin/python lide.py SLOZKA/ara3d-data/package/assets PRACOVNI_SLOZKA slozit   hra/js/lide.js
Tělo slouží jen jako tvar pod oblečením, do hry jde oděv, hlava a ruce.
Souřadnice hry: předek je -z, y nahoru, metry, země v nule.
"""
import os, sys
import numpy as np
SRC, OUT, KDO = sys.argv[1], sys.argv[2], sys.argv[3:]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hlavy as H
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ss, noise, target, slider = H.ss, H.noise, H.target, H.slider
J, BONES = H.META['joints'], {b['name']: b for b in H.META['bones']}
F0, U0 = H.B['faceVerts'].reshape(-1, 4).astype(int), H.B['faceUVs'].reshape(-1, 4).astype(int)
UV0 = H.B['uvs'].reshape(-1, 2)
NB = 13380  # dál jsou jen pomocné tvary

# g pohlaví, m (stáří, svaly, váha), h výška, lem = spodek oděvu nad zemí, sirka = rozšíření sukně, volno = kolik je látky navíc
LIDE = {
    'sedlak': dict(g='male', kuze='middleage_caucasian_male', m=(.25, .3, 0), h=1.73, lem=.44, sirka=.6, volno=.09, pas=1, cepec='coif', vous='short', vlas='#4a2f1c', vacek=-.85, limec='kape', zdob=['rozparek'], tone=(.88, .82, .77),
                   s={'nose/nose-scale-horiz': .5, 'chin/chin-width': .4, 'head/head-square': .4}, seed=1),
    'tovarys': dict(g='male', kuze='young_caucasian_male', m=(.05, .25, -.4), h=1.76, lem=.66, sirka=.5, volno=.08, pas=1, cepec='kukla', strih=1, vous='stubble', vlas='#6e4a2a', zdob=['pul'], limec='zadny', oko='green', tone=(.93, .89, .87),
                    s={'head/head-oval': .5, 'nose/nose-point': .3, '*cheek/cheek-volume': -.3}, seed=2),
    'mestan': dict(g='male', kuze='middleage_caucasian_male', m=(.45, .25, .6), h=1.74, lem=.06, sirka=.7, volno=.1, pas=1, cepec='turban', strih=1, vous='full', delka=.02, vlas='#3a2a20', zdob=['lem'], limec='platno', vacek=.8, vule=.026, rukav=-.02, oko='darkbrown', tone=(.9, .84, .8),
                   s={'head/head-fat': .5, 'nose/nose-volume': .4, 'chin/chin-width': .4}, seed=3),
    'nadenik': dict(g='male', kuze='young_caucasian_male2', m=(.2, .4, -.1), h=1.7, lem=.47, sirka=.55, volno=.09, pas=1, cepec='klobouk', mikado=1, vous='stubble', vlas='#8a6336', limec='platno', zdob=['rozparek', 'rukavy'], rukav=.32, oko='blue', tone=(.84, .75, .68),
                    s={'nose/nose-scale-horiz': .3, '*ears/ear-wing': .5}, seed=4),
    'starec': dict(g='male', kuze='old_caucasian_male', m=(.95, .1, -.3), h=1.67, lem=.1, sirka=.55, volno=.1, pas=1, cepec='cepice', mikado=1, vous='full', delka=.034, vlas='#a39c90', limec='kape', zdob=[], oko='grey', tone=(.92, .87, .84), ofina=.5, dolu=-.45,
                   s={'nose/nose-scale-depth': .4, 'nose/nose-hump': .5}, seed=5),
    'mladik': dict(g='male', kuze='young_caucasian_male', m=(0, .15, -.2), h=1.72, lem=.6, sirka=.65, volno=.08, pas=1, cepec='', mikado=1, vous='none', vlas='#5a3a22', limec='platno', zdob=['lem'], tone=(.95, .92, .9),
                   s={'head/head-oval': .3, 'nose/nose-hump': -.3, 'chin/chin-prominent': -.2}, seed=6),
    'selka': dict(g='female', kuze='middleage_caucasian_female', m=(.3, .45, .25), h=1.62, lem=.055, sirka=1., volno=.07, pas=.75, pas_y=.03, cepec='zavoj', strih=1.1, vous='none', vlas='#5a3a22', zdob=['zastera'], limec='platno', vule=.023, tone=(.94, .89, .86), od=.005,
                  s={'nose/nose-scale-horiz': .3, '*cheek/cheek-volume': .3}, seed=7),
    'divka': dict(g='female', kuze='young_caucasian_female', m=(0, .4, -.1), h=1.65, lem=.055, sirka=1.05, volno=.06, pas=.7, pas_y=.035, cepec='', cop=1, strih=.6, vous='none', vlas='#8a5c30', zdob=['rukavy'], limec='zadny', vystrih=-.02, vule=.022, oko='bluegreen', tone=(.97, .94, .92), od=.005,
                  s={'head/head-oval': .3}, seed=8),
    'babka': dict(g='female', kuze='old_caucasian_female', m=(.9, .3, .4), h=1.56, lem=.06, sirka=.9, volno=.09, pas=.8, cepec='rouska', vous='none', vlas='#a39c90', zdob=['zastera'], limec='zadny', vule=.022, oko='brown', tone=(.93, .88, .85),
                  s={'nose/nose-hump': .4, 'nose/nose-scale-depth': .3}, seed=9),
}


def rot(a, b):  # nejkratší otočení směru a do b
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    v, c = np.cross(a, b), a @ b
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / (1 + c)


def axis(k, t):
    k = k / np.linalg.norm(k)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K


def telo(f):
    age, mus, wei = f['m']
    P = H.BASE.copy()
    for a, k in (('young', 1 - age), ('old', age)):
        if k:
            P += target(f'macrodetails/caucasian-{f["g"]}-{a}', k)
            for m, km in (('averagemuscle', 1 - mus), ('maxmuscle', mus)):
                for w, kw in (('averageweight', 1 - abs(wei)), ('maxweight' if wei > 0 else 'minweight', abs(wei))):
                    if km * kw:
                        P += target(f'macrodetails/universal-{f["g"]}-{a}-{m}-{w}', k * km * kw)
    for k, v in {**f.get('s', {}), 'torso/torso-scale-horiz': -.35 if f['g'] == 'male' else -.1}.items():
        P = P + slider(k, v)
    P = P * [-1, 1, -1]
    y0 = P[:NB, 1].min()
    mer = f['h'] / (P[:NB, 1].max() - y0)  # metrů na jednotku MakeHuman
    P = (P - [0, y0, 0]) * mer
    j = {n: P[i].mean(0) for n, i in J.items()}
    hd = lambda b: j[BONES[b]['head']]
    R = {}
    for S, s in (('.L', -1), ('.R', 1)):
        sh, el, wr = hd('upperarm01' + S), hd('lowerarm01' + S), hd('wrist' + S)
        R['upperarm01' + S] = rot(el - sh, np.array([s * .62, -1, .05]))
        fw = rot(wr - el, np.array([s * .5, -1, -.34]))
        # dlaň: strana, na kterou se prsty samy ohýbají; u visící ruky míří k tělu
        b3 = hd('finger3-1' + S)
        pn = np.cross(hd('finger2-1' + S) - wr, hd('finger5-1' + S) - wr)
        pn /= np.linalg.norm(pn)
        if pn @ (j[BONES['finger3-3' + S]['tail']] - b3) < pn @ (b3 - wr) * np.linalg.norm(j[BONES['finger3-3' + S]['tail']] - b3) / np.linalg.norm(b3 - wr):
            pn = -pn
        d = fw @ (wr - el)
        d /= np.linalg.norm(d)
        flat = lambda x: (lambda y: y / np.linalg.norm(y))(x - d * (x @ d))
        a, b = flat(fw @ pn), flat(np.array([-s, 0, -.25]))
        R['lowerarm01' + S] = axis(d, np.arctan2(np.cross(a, b) @ d, a @ b)) @ fw
        hp, kn, an = hd('upperleg01' + S), hd('lowerleg01' + S), hd('foot' + S)
        R['upperleg01' + S], R['foot' + S] = rot(an - hp, (an - hp) * [f.get('nohy', .72), 1, 1]), np.eye(3)
        un = lambda x: x / np.linalg.norm(x)
        d3 = un(j[BONES['finger3-1' + S]['tail']] - b3)
        for q in range(1, 6):  # prsty u sebe a volně pokrčené
            for i, t in ((1, .34), (2, .62), (3, .42)):
                b = f'finger{q}-{i}{S}'
                d = un(j[BONES[b]['tail']] - hd(b))
                r = axis(np.cross(d, pn), t + (q - 2) * .07) if q > 1 else np.eye(3)
                if i == 1 and q != 3:
                    c = np.cross(d, d3)
                    r = r @ axis(c, np.arcsin(min(1, np.linalg.norm(c))) * (.75 if q > 1 else .5))
                R[b] = ('+', r)
    G = {}

    def glob(b):  # výsledné otočení a posun kosti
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

    def under(b, *roots):
        while b:
            if b in roots:
                return True
            b = BONES[b]['parent']
        return False
    grp = lambda *r: np.clip(np.bincount(vi, wv * np.array([under(b, *r) for b in names])[wb], n), 0, 1)
    W = {}
    for S, s in (('.L', 'l'), ('.R', 'r')):
        W['arm' + s], W['fore' + s], W['hand' + s] = grp('upperarm01' + S), grp('lowerarm01' + S), grp('wrist' + S)
    W['head'], W['jaw'], W['leg'], W['foot'] = grp('neck02'), grp('jaw'), grp('upperleg01.L', 'upperleg01.R'), grp('foot.L', 'foot.R')
    jj = {b: Rm[i] @ hd(b) + Tm[i] for i, b in enumerate(names)}
    T = dict(V=V[:NB], W={k: v[:NB] for k, v in W.items()}, j=jj, P=P, f=f, mer=mer)
    T['oci'] = (jj['eye.L'] + jj['eye.R']) / 2
    L = mistni(T, P)
    T['lm'] = H.MOUTH(L), H.NOSE(L), H.CHIN(L)
    return T


# ---------- pomůcky pro Blender ----------
def novy(n, V, F, W=None):
    me = bpy.data.meshes.new(n)
    me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(map(int, q)) for q in F])
    o = bpy.data.objects.new(n, me)
    bpy.context.collection.objects.link(o)
    for k, w in (W or {}).items():
        vaha(o, k, w)
    return o


def vaha(o, k, w):
    g = o.vertex_groups.get(k) or o.vertex_groups.new(name=k)
    for i in np.where(np.asarray(w) > 1e-4)[0]:
        g.add([int(i)], float(w[i]), 'REPLACE')


def body(o):
    a = np.empty(len(o.data.vertices) * 3, np.float32)
    o.data.vertices.foreach_get('co', a)
    return a.reshape(-1, 3).astype(float)


def nastav(o, V):
    o.data.vertices.foreach_set('co', np.asarray(V, np.float32).ravel())
    o.data.update()


def vahy(o, k):
    a = np.zeros(len(o.data.vertices))
    g = o.vertex_groups.get(k)
    if g:
        for v in o.data.vertices:
            for q in v.groups:
                if q.group == g.index:
                    a[v.index] = q.weight
    return a


def pouzij(o):  # použije modifikátory
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    o.modifiers.clear()
    o.data = me


def hrany(o):
    e = np.empty(len(o.data.edges) * 2, np.int32)
    o.data.edges.foreach_get('vertices', e)
    return e.reshape(-1, 2)


def okraj(o):  # vrcholy na okraji sítě
    c = {}
    for p in o.data.polygons:
        for e in p.edge_keys:
            c[e] = c.get(e, 0) + 1
    m = np.zeros(len(o.data.vertices), bool)
    for e, k in c.items():
        if k == 1:
            m[list(e)] = True
    return m


def uhlad(V, E, n, k=.5, drz=None):  # vyhlazení sítě, drz = nehybné vrcholy
    d = np.maximum(np.bincount(E.ravel(), minlength=len(V)), 1)[:, None]
    for _ in range(n):
        S = np.zeros_like(V)
        np.add.at(S, E[:, 0], V[E[:, 1]])
        np.add.at(S, E[:, 1], V[E[:, 0]])
        N = V + (S / d - V) * k
        V = N if drz is None else np.where(drz[:, None], V, N)
    return V


def normaly(o):
    a = np.empty(len(o.data.vertices) * 3, np.float32)
    o.data.vertices.foreach_get('normal', a)
    return a.reshape(-1, 3).astype(float)


def prekazka(o, t=.004, tr=12):
    o.modifiers.new('k', 'COLLISION')
    o.collision.thickness_outer, o.collision.thickness_inner = t, .05
    o.collision.cloth_friction = tr
    o.collision.use_culling = False


def latka(o, kroku=50, q=6, hmota=.25, ohyb=.6, tah=18, sevri=(0, 0), sebe=False, spend=None, tlum=1.5):
    m = o.modifiers.new('latka', 'CLOTH')
    s, c = m.settings, m.collision_settings
    s.quality, s.mass, s.air_damping = q, hmota, tlum
    s.tension_stiffness = s.compression_stiffness = tah
    s.shear_stiffness, s.bending_stiffness = 6, ohyb
    s.tension_damping = s.compression_damping = 8
    s.shrink_min, s.shrink_max = sevri
    if o.vertex_groups.get('pas'):
        s.vertex_group_shrink = 'pas'
    if spend:
        s.vertex_group_mass, s.pin_stiffness = spend, 2
    c.distance_min, c.collision_quality = .003, 3
    c.use_self_collision, c.self_distance_min = sebe, .004
    sc = bpy.context.scene
    m.point_cache.frame_start, m.point_cache.frame_end = 1, kroku
    sc.frame_start, sc.frame_end = 1, kroku
    for i in range(1, kroku + 1):
        sc.frame_set(i)
    pouzij(o)


def rez(bm, co, no, faces):  # odřízne část vybraných plošek před rovinou
    g = set(faces)
    for f in faces:
        g.update(f.edges)
        g.update(f.verts)
    bmesh.ops.bisect_plane(bm, geom=list(g), plane_co=Vector(co), plane_no=Vector(no), clear_outer=True, dist=1e-5)


# ---------- plochy v textuře: (x0, y0, x1, y1) v dílku postavy ----------
PLOCHY = dict(trup=(0, 0, .6, .6), rukavl=(.6, 0, .8, .42), rukavr=(.8, 0, 1, .42), rukal=(.6, .42, .8, .6), rukar=(.8, .42, 1, .6),
              hlava=(0, .6, .4, 1), cepice=(.4, .6, .8, 1), vousy=(.8, .6, 1, .74), doplnek=(.8, .74, 1, .84), nohy=(.8, .84, 1, 1))
OKR = .008  # mezera mezi plochami
USTA = (.807, .833)  # tmavý bod pro vnitřek úst
ZONY = ['latka', 'latka2', 'platno', 'kuze', 'plet', 'vlasy', 'nohavice', 'vlastni']


def uv_loops(o, sk, a, v, k=.45, d=.5, vr=None):
    """Souřadnice textury po rozích plošek. sk = plocha pro každou stěnu, a = úhel (0 vpředu), v = 0 až 1; stěna přes šev pokračuje za okraj."""
    me = o.data
    lay = me.uv_layers.get('uv') or me.uv_layers.new(name='uv')
    out = np.zeros((len(me.loops), 2), np.float32)
    lay.data.foreach_get('uv', out.ravel())
    g = lambda x: x + k * np.sin(x)
    for p in me.polygons:
        if sk[p.index] is None:
            continue
        x0, y0, x1, y1 = PLOCHY[sk[p.index]]
        ii = list(p.vertices)
        t = a[ii].copy()
        if t.max() - t.min() > np.pi:
            t[t < 0] += 2 * np.pi
        u = (g(t) + np.pi) / (2 * np.pi + d)
        for l, uu, w in zip(p.loop_indices, u, v[ii]):
            out[l] = (x0 + OKR + (x1 - x0 - 2 * OKR) * np.clip(uu, 0, 1), y0 + OKR + (y1 - y0 - 2 * OKR) * np.clip(w, 0, 1))
    lay.data.foreach_set('uv', out.ravel())
    svy(o, out)


def svy(o, uv):  # hrana, kde se textura láme, je šev a při zjednodušení zůstane
    me = o.data
    seen, seam = {}, set()
    for p in me.polygons:
        L = list(p.loop_indices)
        for i in range(len(L)):
            a, b = L[i], L[(i + 1) % len(L)]
            va, vb = me.loops[a].vertex_index, me.loops[b].vertex_index
            key, q = (min(va, vb), max(va, vb)), (uv[a], uv[b]) if va < vb else (uv[b], uv[a])
            if key in seen:
                if abs(seen[key][0] - q[0]).max() > 1e-4 or abs(seen[key][1] - q[1]).max() > 1e-4:
                    seam.add(key)
            else:
                seen[key] = q
    for e in me.edges:
        e.use_seam = tuple(sorted(e.vertices)) in seam


def barva(o, c):  # barva vrcholů podrobné sítě; u látek r = špína, g = podíl druhé látky, b = plátno
    a = o.data.color_attributes.get('barva') or o.data.color_attributes.new('barva', 'FLOAT_COLOR', 'POINT')
    a.data.foreach_set('color', np.column_stack([np.asarray(c, np.float32), np.ones(len(c), np.float32)]).ravel())


MAT = {}


def material(kind, img=None):  # svítící materiál, aby šla barva zapéct
    if (kind, img) in MAT:
        return MAT[kind, img]
    m = bpy.data.materials.new(kind)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    e, o = n.new('ShaderNodeEmission'), n.new('ShaderNodeOutputMaterial')
    l.new(e.outputs[0], o.inputs[0])
    if img:
        t = n.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(os.path.join(SRC, 'textures', img), check_existing=True)
        t.image.colorspace_settings.name = 'Non-Color'
        u = n.new('ShaderNodeUVMap')
        u.uv_map = 'mh'
        l.new(u.outputs[0], t.inputs[0])
        l.new(t.outputs[0], e.inputs[0])
    else:
        t = n.new('ShaderNodeVertexColor')
        t.layer_name = 'barva'
        l.new(t.outputs[0], e.inputs[0])
    MAT[kind, img] = m
    return m


# ---------- oděv ----------
def bvh(V, F):
    return BVHTree.FromPolygons([Vector(v) for v in V], [list(map(int, q)) for q in F])


def zven(b, c, d, far=.6):  # vzdálenost povrchu od středu c ve směru d, měřeno zvenku
    h = b.ray_cast(Vector(c + d * far), Vector(-d), far)
    return far - h[3] if h[0] is not None else 0.


def zastera(a, y, f, pas):  # plátěná zástěra vpředu
    return ss(1.02, .98, np.abs(a)) * ss(f['lem'] + .1, f['lem'] + .115, y) * ss(pas + .012, pas + .004, y)


def ozdob(T, f, B):  # druhá látka, lemy a zástěra přímo do textury: její osy jsou úhel a výška nenošeného oděvu
    lo, hi, cy, krk = T['klid']
    x0, y0, x1, y1 = [round(v * RES) for v in PLOCHY['trup']]
    c = B['barva'][y0:y1, x0:x1]
    n = y1 - y0
    t = np.linspace(-np.pi, np.pi + .6, 2000)
    u = ((np.arange(n) + .5) / n * .6 - OKR) / (.6 - 2 * OKR) * (2 * np.pi + .5) - np.pi
    a = np.interp(u, t + .45 * np.sin(t), t)[None]
    a = np.where(a > np.pi, a - 2 * np.pi, a)
    y = (lo + ((np.arange(n) + .5) / n * .6 - OKR) / (.6 - 2 * OKR) * (hi - lo))[:, None]
    c[..., 1:] = 0
    r = [B['barva'][round(PLOCHY[k][1] * RES):round(PLOCHY[k][3] * RES), round(PLOCHY[k][0] * RES):round(PLOCHY[k][2] * RES)] for k in ('rukavl', 'rukavr')]
    for q in r:
        q[..., 1:] = 0
    g = np.zeros(c.shape[:2])
    for q in f['zdob']:
        if q == 'zastera':
            c[..., 2] = zastera(a, y, f, T['pas'])
        elif q == 'pul':  # půlený oděv
            g = np.maximum(g, (a > 0) * 1.)
            r[1][..., 1] = 1
        elif q == 'lem':  # lem dole, u krku a na rukávech
            g = np.maximum(g, ss(lo + .072, lo + .066, y) + ss(krk - .034, krk - .028, y))
            for w in r:
                w[:round(.07 * len(w)), :, 1] = 1
        elif q == 'rukavy':
            for w in r:  # krátký rukáv svrchního oděvu, pod ním jiná látka; hranice s lemem
                v = (np.arange(len(w)) / len(w))[:, None]
                w[..., 1] = ss(.735, .729, v)
                w[..., 0] *= 1 - .5 * np.exp(-((v - .728) / .008) ** 2) - .22 * np.exp(-((v - .752) / .003) ** 2)
        elif q == 'rozparek':  # rozparek se šněrováním
            c[..., 0] *= 1 - .6 * np.exp(-(a / .035) ** 2) * (y > T['pas'] + .03)
    c[..., 1] = np.clip(g, 0, 1)


def odev(T, f):  # košile z povrchu těla, od pasu dolů přidaná sukně, pak spadne na tělo
    V, W, j = T['V'], T['W'], T['j']
    krk = j['neck01']
    pas = T['pas'] = j['spine04'][1] * .55 + j['spine03'][1] * .45 + f.get('pas_y', 0)
    hip = pas - f.get('od', .015)
    keep = (W['head'] < .7) & (W['handl'] < .9) & (W['handr'] < .9) & (V[:, 1] > hip - .06)
    sel = keep[F0].all(1)
    used = np.unique(F0[sel])
    mp = -np.ones(NB, int)
    mp[used] = np.arange(len(used))
    o = novy('odev', V[used], mp[F0[sel]], {k: W[k][used] for k in ('arml', 'armr', 'forel', 'forer')})
    bm = bmesh.new()
    bm.from_mesh(o.data)
    dl = bm.verts.layers.deform.verify()
    ga = [o.vertex_groups[k].index for k in ('arml', 'armr')]
    arm = lambda fc, g: np.mean([v[dl].get(g, 0) for v in fc.verts]) > .5
    for g, S in zip(ga, ('.L', '.R')):
        d = j['wrist' + S] - j['lowerarm01' + S]
        rez(bm, j['wrist' + S] - d * f.get('rukav', .02), d, [x for x in bm.faces if arm(x, g)])
    trup = lambda: [x for x in bm.faces if not arm(x, ga[0]) and not arm(x, ga[1])]
    rez(bm, krk + [0, f.get('vystrih', .012), 0], [0, 1, .32], trup())
    rez(bm, [0, hip, 0], [0, -1, 0], trup())
    # tělo má místy drobné husté plošky, látka by se na nich mačkala
    bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if v[dl].get(ga[0], 0) + v[dl].get(ga[1], 0) < .5 and not v.is_boundary], dist=.016)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True, smooth=.6)
    be = [e for e in bm.edges if e.is_boundary and max(v.co.y for v in e.verts) < hip + .004 and all(v[dl].get(ga[0], 0) + v[dl].get(ga[1], 0) < .5 for v in e.verts)]
    nx = {}
    for e in be:
        a, b = e.verts
        nx.setdefault(a, []).append(b)
        nx.setdefault(b, []).append(a)
    a0 = next(iter(nx))
    loop, cur, pr = [a0], nx[a0][0], a0  # okraj v pase jako uspořádaná smyčka
    while cur is not a0:
        loop.append(cur)
        cur, pr = next(v for v in nx[cur] if v is not pr), cur
    L = np.array([v.co[:] for v in loop])
    c = L.mean(0)
    out = (L - c) * [1, 0, 1]
    r0 = np.linalg.norm(out, axis=1)
    out /= r0[:, None]
    th = np.arctan2(out[:, 0], -out[:, 2])
    dolni = bvh(V, F0[((W['arml'] + W['armr']) < .05)[F0].all(1) & (F0 < NB).all(1)])
    rng = np.random.default_rng(f.get('seed', 1))
    n = max(4, round((hip - f['lem']) / .0135))
    ks = np.arange(4, 22)
    am, ph = rng.random(len(ks)) * np.exp(-((ks - 12) / 6.) ** 2), rng.random(len(ks)) * 6.28
    vln = (np.sin(th[:, None] * ks + ph) * am).sum(1)
    vln /= np.abs(vln).max()
    rows, mx = [loop], r0 + .02
    for i in range(1, n + 1):
        t = i / n
        y = hip + (f['lem'] - hip) * t
        rb = np.array([zven(dolni, np.array([c[0], y, c[2]]), d) for d in out])
        mx = np.maximum(mx, rb + .025)
        r = mx + f['sirka'] * .3 * t + vln * (.02 + .05 * f['sirka']) * ss(0, .35, t)
        q = c + out * r[:, None]
        q[:, 1] = y
        rows.append([bm.verts.new(Vector(x)) for x in q])
    m = len(loop)
    for i in range(n):
        for k in range(m):
            a, b = rows[i], rows[i + 1]
            bm.faces.new((a[k], a[(k + 1) % m], b[(k + 1) % m], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if sum(q.normal.x * (q.calc_center_median().x - c[0]) + q.normal.z * (q.calc_center_median().z - c[2]) for q in bm.faces if q.calc_center_median().y < hip - .05) < 0:  # líc musí být venku
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
    X, E, B = body(o), hrany(o), okraj(o)
    ar = vahy(o, 'arml') + vahy(o, 'armr')
    X = uhlad(X, E, 8, .5, B)
    X = uhlad(X, E, 34 if f['g'] == 'male' else 90, .5, B | (ar > .35) | (X[:, 1] < hip - .01))  # hrudník bez svalů, látka je překlene
    nastav(o, X)
    ease = f.get('vule', .02) * (1 - .55 * ar) * (1 - .75 * ss(krk[1] - .1, krk[1], X[:, 1]))
    X = X + normaly(o) * ease[:, None] * np.where((X[:, 1] < hip - .01) & (ar < .3), 0, 1)[:, None]
    b = bvh(T['kolize'], F0[(F0 < NB).all(1)])
    for i, v in enumerate(X):
        c, n, _, _ = b.find_nearest(Vector(v))
        if (Vector(v) - c).dot(n) < .009:
            X[i] = c + n * .009
    nastav(o, X)
    # textura: trup podle úhlu a výšky (ramena shora), rukávy podle úhlu kolem paže
    cy = krk[1] - .22
    d = X - [0, 0, krk[2] * .4 + c[2] * .6]
    a = np.arctan2(d[:, 0], -d[:, 2])
    rr = np.hypot(d[:, 0], d[:, 2])
    vv = np.where(X[:, 1] > cy, cy + np.arctan2(X[:, 1] - cy, rr) * .26, X[:, 1])
    lo, hi = f['lem'], cy + 1.25 * .26
    sk = np.array([None] * len(o.data.polygons), object)
    al, ar_ = vahy(o, 'arml'), vahy(o, 'armr')
    fa = np.array([[al[list(p.vertices)].mean(), ar_[list(p.vertices)].mean()] for p in o.data.polygons])
    sk[:] = 'trup'
    uv_loops(o, sk, a, (vv - lo) / (hi - lo))
    for q, S, s in ((0, '.L', 'l'), (1, '.R', 'r')):
        p0, p1, p2 = j['upperarm01' + S], j['lowerarm01' + S], j['wrist' + S]
        l1, l2 = np.linalg.norm(p1 - p0), np.linalg.norm(p2 - p1)
        d1, d2 = (p1 - p0) / l1, (p2 - p1) / l2
        t1, t2 = (X - p0) @ d1, (X - p1) @ d2
        w = ss(-.03, .03, t2)[:, None]
        cen = (p0 + d1 * t1[:, None]) * (1 - w) + (p1 + d2 * t2[:, None]) * w
        t = t1 * (1 - w[:, 0]) + (l1 + t2) * w[:, 0]
        e = X - cen
        sx = -1 if s == 'l' else 1
        sk2 = np.array([('rukav' + s) if x > .5 else None for x in fa[:, q]], object)
        uv_loops(o, sk2, np.arctan2(e[:, 0] * sx * .7 + 0 * t, -e[:, 2]) - 0, 1 - (t + .06) / (l1 + l2 + .06), .3)
    svy_z_uv(o)
    T['klid'] = lo, hi, cy, vv[B & (ar < .2) & (X[:, 1] > cy)].min()
    vaha(o, 'pas', np.exp(-((X[:, 1] - pas) / .014) ** 2) * (ar < .3) * f['pas'])
    vaha(o, 'drz', ((X[:, 1] > krk[1] - .012) & (ar < .2)).astype(float))
    r = np.ones((len(X), 3)) * [1, 0, 0]
    n1, n2 = noise(X, 9, 3), noise(X, 40, 5)
    r[:, 0] = 1 - .45 * ss(f['lem'] + .22, f['lem'], X[:, 1] + (n1 - .5) * .16) * (.5 + n2 * .6) * (ar < .3) - .12 * n1 * n2
    if 'zastera' in f['zdob']:
        r[:, 2] = zastera(a, X[:, 1], f, pas) * (ar < .5)
    barva(o, r)
    X = X + normaly(o) * (r[:, 2] * .005)[:, None]
    nastav(o, X)
    return o


def zahlad(T, o, E):  # nejhustší místa hrudníku se do látky otiskují, tam se vyhladí
    V, j = T['V'], T['j']
    d = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1)
    n = np.maximum(np.bincount(E.ravel(), minlength=NB), 1)
    d = np.bincount(E.ravel(), np.repeat(d, 2), NB) / n
    hr = (V[:, 1] > T['pas'] + .08) & (V[:, 1] < j['neck01'][1] - .07) & (V[:, 2] < j['spine03'][2] - .04) & (T['W']['arml'] + T['W']['armr'] < .2) & (n > 1)
    X = body(o)
    m = np.zeros(len(X), bool)
    for s in (-1, 1):
        i = np.where(hr & (V[:, 0] * s > .03))[0]
        c = V[i[np.argmin(d[i])]]
        m |= (np.hypot(X[:, 0] - c[0], X[:, 1] - c[1]) < .055) & (X[:, 2] < j['spine03'][2])
    nastav(o, uhlad(X, hrany(o), 120, .5, ~m))


def svy_z_uv(o):
    a = np.zeros(len(o.data.loops) * 2, np.float32)
    o.data.uv_layers['uv'].data.foreach_get('uv', a)
    svy(o, a.reshape(-1, 2))


# ---------- hlava, ruce, nohy ----------
def z_tela(T, n, sel, sl, img=None):  # část těla jako samostatná síť, případně s pletí z fotky
    F = F0[sel[F0].all(1)]
    U = U0[sel[F0].all(1)]
    used = np.unique(F)
    mp = -np.ones(NB, int)
    mp[used] = np.arange(len(used))
    o = novy(n, T['V'][used], mp[F], {k: T['W'][k][used] for k in ('arml', 'armr', 'forel', 'forer', 'head', 'jaw')})
    l = o.data.uv_layers.new(name='mh')
    l.data.foreach_set('uv', UV0[U].reshape(-1, 2).astype(np.float32).ravel())
    if img:
        o.data.materials.append(material('plet', img))
    return o, used


def odrizni(o, co, no):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    rez(bm, co, no, bm.faces[:])
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()


def cast(D, o, n, zona, sl, blizko, daleko, ao='trup'):  # zařadí díl do postavy
    D.append(dict(o=o, n=n, z=ZONY.index(zona), sl=sl, blizko=blizko, daleko=daleko, ao=ao))
    return o


def valec(o, sl, C, k=.45, R=.12, d=.5, y0=None, y1=None):  # textura dokola kolem svislé osy, nahoře přechází do koule
    X = body(o)
    q = X - C
    a = np.arctan2(q[:, 0], -q[:, 2])
    e = np.arctan2(q[:, 1], np.hypot(q[:, 0], q[:, 2]))
    v = np.where(q[:, 1] > 0, e, q[:, 1] / R)
    lo, hi = v.min() if y0 is None else y0, v.max() if y1 is None else y1
    uv_loops(o, np.array([sl] * len(o.data.polygons), object), a, (v - lo) / (hi - lo), k, d)


def hlava(T, f, D):
    V, W, j = T['V'], T['W'], T['j']
    ey = (j['eye.L'] + j['eye.R']) / 2
    T['oci'], T['C'] = ey, ey + [0, .018, .085]
    o, us = z_tela(T, 'hlava', (W['arml'] + W['armr'] < .05) & (V[:, 1] > j['neck01'][1] - .1), None, f'skin_{f["kuze"]}.jpg')
    odrizni(o, j['neck01'] + [0, -.055, 0], [0, -1, 0])
    X = body(o)
    r = np.hypot(X[:, 0], X[:, 2] - j['neck01'][2])
    t = ss(.0, -.03, X[:, 1] - j['neck01'][1]) * 1.
    X[:, [0, 2]] = np.array([0, j['neck01'][2]]) + (X[:, [0, 2]] - [0, j['neck01'][2]]) * (1 - t * np.clip(1 - .07 / np.maximum(r, .01), 0, 1))[:, None]
    nastav(o, X)
    m = np.empty(len(o.data.loops) * 2, np.float32)
    o.data.uv_layers['mh'].data.foreach_get('uv', m)
    m = m.reshape(-1, 2)
    st = np.array([m[list(p.loop_indices)].mean(0) for p in o.data.polygons])
    usta = st[:, 1] < .142  # dutina úst dostane jeden tmavý bod, oční důlky se vypustí
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.faces.ensure_lookup_table()
    for i in np.where(usta)[0]:
        bm.faces[i].material_index = 1
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.where(st[:, 0] < .2)[0]], context='FACES')
    bm.to_mesh(o.data)
    bm.free()
    o.data.materials.append(o.data.materials[0])
    valec(o, 'hlava', T['C'], .8)
    l = o.data.uv_layers['uv'].data
    for p in o.data.polygons:
        if p.material_index == 1:
            for i in p.loop_indices:
                l[i].uv = USTA
    svy_z_uv(o)
    cast(D, o, 'hlava', 'plet', 'hlava', 1500, 320)
    em, E = H.pack('proxies/eyes_low-poly.pack')
    P = T['P']
    S = np.array([abs(P[a][i] - P[b][i]) / d for i, (a, b, d) in enumerate(em['scale'])])
    X = (P[E['refs'].reshape(-1, 3)] * E['weights'].reshape(-1, 3)[..., None]).sum(1) + E['offsets'].reshape(-1, 3) * S * [-1, 1, -1]
    Fq = E['faceVerts'].reshape(-1, 4).astype(int)
    U = E['uvs'].reshape(-1, 2)[E['faceUVs'].reshape(-1, 4).astype(int)]
    fr = X[Fq][:, :, 2].mean(1) < ey[2] - .003  # jen přední část oka
    e = novy('oci', X, Fq[fr], dict(head=np.ones(len(X))))
    e.data.uv_layers.new(name='mh').data.foreach_set('uv', U[fr].reshape(-1, 2).astype(np.float32).ravel())
    e.data.materials.append(material('plet', f'eyes_{f.get("oko", "brown")}.png'))
    # oči mají v textuře vlastní malé místo vedle doplňku
    l = e.data.uv_layers.new(name='uv')
    x0, y0, x1, y1 = PLOCHY['doplnek']
    out = np.zeros((len(e.data.loops), 2), np.float32)
    for p in e.data.polygons:
        s = 0 if X[p.vertices[0], 0] < 0 else 1
        for i, v in zip(p.loop_indices, p.vertices):
            c = X[X[:, 0] * (1 if s else -1) > 0]
            mid, r = (c.max(0) + c.min(0)) / 2, (c[:, 1].max() - c[:, 1].min()) / 2
            out[i] = (x0 + .15 * (x1 - x0) + (X[v, 0] - mid[0]) / r * .02 + s * .3 * (x1 - x0), y0 + .72 * (y1 - y0) + (X[v, 1] - mid[1]) / r * .02)
    l.data.foreach_set('uv', out.ravel())
    cast(D, e, 'oci', 'plet', 'doplnek', 0, 24)


def ruce(T, f, D):
    V, W, j = T['V'], T['W'], T['j']
    for S, s in (('.L', 'l'), ('.R', 'r')):
        wr, el = j['wrist' + S], j['lowerarm01' + S]
        d = (wr - el) / np.linalg.norm(wr - el)
        o, _ = z_tela(T, 'ruka' + s, W['fore' + s] > .5, None, f'skin_{f["kuze"]}.jpg')
        odrizni(o, wr - d * (.035 + f.get('rukav', .02) * .26), -d)
        X = body(o)
        t = (X - wr) @ d
        pn = np.cross(j['finger2-1' + S] - wr, j['finger5-1' + S] - wr)
        pn /= np.linalg.norm(pn)
        sd = np.cross(d, pn)
        # dlaň a hřbet vedle sebe
        me = o.data
        N = np.array([p.normal[:] for p in me.polygons]) @ pn > 0
        x0, y0, x1, y1 = PLOCHY['ruka' + s]
        q = (X - wr) @ sd
        l = me.uv_layers.new(name='uv')
        out = np.zeros((len(me.loops), 2), np.float32)
        un = lambda x, r: (x - r.min()) / (r.max() - r.min())
        for p in me.polygons:
            for i, v in zip(p.loop_indices, p.vertices):
                out[i] = (x0 + OKR + (x1 - x0) * (.46 * un(q, q)[v] + (.5 if N[p.index] else 0)), y0 + OKR + (y1 - y0 - 2 * OKR) * un(t, t)[v]) if 0 else (0, 0)
        uq, ut = un(q, q), un(t, t)
        for p in me.polygons:
            for i, v in zip(p.loop_indices, p.vertices):
                out[i] = (x0 + OKR + (x1 - x0) * (.44 * uq[v] + (.49 if N[p.index] else 0)), y0 + OKR + (y1 - y0 - 2 * OKR) * ut[v])
        l.data.foreach_set('uv', out.ravel())
        svy(o, out)
        cast(D, o, 'ruka' + s, 'plet', 'ruka' + s, 300, 64, ao='paze' + s)


def nohy(T, f, D):  # nohavice a boty; u dlouhých šatů jen boty
    V, W, j = T['V'], T['W'], T['j']
    for i, (S, sx) in enumerate((('.L', -1), ('.R', 1))):
        me = (W['leg'] > .5) & (V[:, 0] * sx > 0)
        an = j['foot' + S]
        x0, y0, x1, y1 = PLOCHY['nohy']
        if f['lem'] > .2:
            o, _ = z_tela(T, 'noha' + S, me & (V[:, 1] < f['lem'] + .2) & (W['foot'] < .9), None)
            X = body(o)
            X = uhlad(X, hrany(o), 4, .5, okraj(o))
            nastav(o, X)
            X = X + normaly(o) * (.005 + .006 * noise(X * [1, 2.6, 1], 26, 4) * ss(an[1] + .22, an[1], X[:, 1]))[:, None]
            nastav(o, X)
            barva(o, np.column_stack([1 - .4 * ss(an[1] + .2, an[1], X[:, 1]) * noise(X, 30, 2), X[:, 0] * 0, X[:, 0] * 0]))
            c = X.mean(0)
            PLOCHY['_n'] = (x0 + i * .5 * (x1 - x0), y0 + .4 * (y1 - y0), x0 + (i + 1) * .5 * (x1 - x0), y1)
            uv_loops(o, np.array(['_n'] * len(o.data.polygons), object), np.arctan2(X[:, 0] - c[0], -(X[:, 2] - c[2])), (X[:, 1] - X[:, 1].min()) / np.ptp(X[:, 1]), .3)
            cast(D, o, 'noha' + S, 'nohavice', 'nohy', 120, 40)
        b, _ = z_tela(T, 'bota' + S, me & (V[:, 1] < an[1] + .055), None)
        X = body(b)
        X = uhlad(X, hrany(b), 6)
        nastav(b, X)
        mala = f['lem'] < .2
        X = X + normaly(b) * (.005 if mala else .009)
        z = an[2] - X[:, 2]
        X[:, 2] -= ss(.08, .2, z) * (.0 if mala else .02)  # protažená špička
        X[:, 0] += (an[0] - .0 + sx * .012 - X[:, 0]) * ss(.1, .24, z) * .35
        X[:, 1] = np.maximum(X[:, 1], 0)
        nastav(b, X)
        bm = bmesh.new()
        bm.from_mesh(b.data)
        bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
        bmesh.ops.triangulate(bm, faces=[q for q in bm.faces if len(q.verts) > 4])
        bm.to_mesh(b.data)
        bm.free()
        r = b.modifiers.new('r', 'REMESH')
        r.mode, r.voxel_size = 'VOXEL', .007
        pouzij(b)
        X = uhlad(body(b), hrany(b), 8)
        nastav(b, X)
        barva(b, np.column_stack([.75 + .3 * noise(X, 40, 2) - .45 * ss(.03, .0, X[:, 1]), X[:, 0] * 0, X[:, 0] * 0]))
        c = np.array([an[0], 0, X[:, 2].mean()])
        PLOCHY['_n'] = (x0 + i * .5 * (x1 - x0), y0, x0 + (i + 1) * .5 * (x1 - x0), y0 + .4 * (y1 - y0))
        uv_loops(b, np.array(['_n'] * len(b.data.polygons), object), np.arctan2(X[:, 0] - c[0], -(X[:, 2] - c[2])), (X[:, 1] - np.hypot(X[:, 0] - c[0], (X[:, 2] - c[2]) * .4) * .8 + .1) / .28, 0)
        cast(D, b, 'bota' + S, 'kuze', 'nohy', 130, 36)


def pasek(T, f, D, o):  # opasek podle skutečného tvaru látky v pase, s volným koncem a váčkem
    X = body(o)
    y = T['pas']
    ar = vahy(o, 'arml') + vahy(o, 'armr')
    b = bvh(X, [list(p.vertices) for p in o.data.polygons if abs(p.center[1] - y) < .05 and ar[p.vertices[0]] < .3])
    m = 56
    a = np.linspace(-np.pi, np.pi, m, endpoint=False)
    C = np.array([0, y, X[(np.abs(X[:, 1] - y) < .02) & (ar < .3)][:, 2].mean()])
    d = np.stack([np.sin(a), a * 0, -np.cos(a)], 1)
    r = np.array([max(zven(b, C + [0, q, 0], e) for q in (-.012, 0, .012)) for e in d])
    for _ in range(4):
        r = np.maximum(r, (np.roll(r, 1) + np.roll(r, -1)) / 2)
    r += .003
    prof = [(-.015, -.004), (-.0165, .002), (.0165, .002), (.015, -.004)]
    P = np.concatenate([C + d * (r + q)[:, None] + [0, h, 0] for h, q in prof])
    F = [(i * m + k, i * m + (k + 1) % m, (i + 1) * m + (k + 1) % m, (i + 1) * m + k) for i in range(3) for k in range(m)]
    F = [q[::-1] for q in F]
    at = lambda t: C + np.array([np.sin(t), 0, -np.cos(t)]) * (np.interp(t, a, r) + .004)

    def kvadr(c, h, R=np.eye(3), bev=1.):  # hranol se zaobleným průřezem
        n0 = len(P_)
        for sy in (-1, 1):
            for k in range(8):
                t = k / 8 * 6.283
                q = np.array([np.sign(np.sin(t)) * abs(np.sin(t)) ** .5 * h[0], sy * h[1], np.sign(np.cos(t)) * abs(np.cos(t)) ** .5 * h[2]])
                P_.append(c + R @ q)
        for k in range(8):
            F_.append((n0 + k, n0 + (k + 1) % 8, n0 + 8 + (k + 1) % 8, n0 + 8 + k))
        F_.append(tuple(n0 + k for k in range(7, -1, -1)))
        F_.append(tuple(n0 + 8 + k for k in range(8)))
    P_, F_ = [*P], [*F]
    kvadr(at(.0) + [0, 0, -.002], (.022, .021, .005))
    kvadr(at(.16) + [0, -.075, -.004], (.013, .075, .0025), axis(np.array([0, 0, 1.]), .06))
    if f.get('vacek'):
        t = f['vacek']
        kvadr(at(t) + [0, -.075, 0] + np.array([np.sin(t), 0, -np.cos(t)]) * .012, (.055, .062, .02), axis(np.array([0, 1., 0]), -t))
        kvadr(at(t) + [0, -.045, 0] + np.array([np.sin(t), 0, -np.cos(t)]) * .017, (.058, .036, .02), axis(np.array([0, 1., 0]), -t))
    P_ = np.array(P_)
    b2 = novy('pasek', P_, F_)
    q = P_ - C
    n3 = noise(P_, 60, 1)
    barva(b2, np.column_stack([.7 + .4 * n3, n3 * 0, n3 * 0]))
    x0, y0, x1, y1 = PLOCHY['doplnek']
    PLOCHY['_p'] = (x0, y0, x1, y0 + .42 * (y1 - y0))
    uv_loops(b2, np.array(['_p'] * len(b2.data.polygons), object), np.arctan2(q[:, 0], -q[:, 2]), (q[:, 1] + .15) / .18, .2)
    cast(D, b2, 'pasek', 'kuze', 'doplnek', 0, 90)


# ---------- pokrývky hlavy a vlasy ----------
def obal(T):  # hladký obal hlavy bez nosu a uší, jako mapa vzdáleností podle směru
    V, W, C = T['V'], T['W'], T['C']
    F = F0[((W['head'] > .02) & (V[:, 1] > T['j']['neck01'][1] - .05))[F0].all(1)]
    b = bvh(V, F)
    A, E = np.linspace(-np.pi, np.pi, 96, endpoint=False), np.linspace(-1.35, np.pi / 2, 60)
    raw = np.array([[zven(b, C, np.array([np.sin(a) * np.cos(e), np.sin(e), -np.cos(a) * np.cos(e)]), .4) for a in A] for e in E])
    from scipy.ndimage import gaussian_filter
    R = raw.copy()
    for _ in range(14):
        R = np.maximum(raw, gaussian_filter(R, (1.6, 2.4), mode=('nearest', 'wrap')) * .9995)
    T['raw'], T['obal'] = (A, E, raw), (A, E, gaussian_filter(R, (1, 1.5), mode=('nearest', 'wrap')))


def cti(M, a, e):  # hodnota z mapy
    from scipy.ndimage import map_coordinates
    A, E, R = M
    return map_coordinates(R, [(np.clip(e, E[0], E[-1]) - E[0]) / (E[1] - E[0]), (a + np.pi) / (2 * np.pi) * len(A)], order=1, mode='grid-wrap')


def smer(a, e):
    return np.stack([np.sin(a) * np.cos(e), np.sin(e), -np.cos(a) * np.cos(e)], -1)


def mriz(P, dokola=True, otoc=False):  # P[řady][sloupce]
    n, m = P.shape[:2]
    F = [(i * m + k, i * m + (k + 1) % m, (i + 1) * m + (k + 1) % m, (i + 1) * m + k) for i in range(n - 1) for k in range(m if dokola else m - 1)]
    return [q[::-1] for q in F] if otoc else F


def spoj(o, d=1e-4):  # sloučí vrcholy na stejném místě
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=d)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()


def cepice(T, n, dole, tl, rad=26, m=96, zahni=True):  # skořápka na hlavě: dole(a) = kam sahá, tl(a, e) = odstup od hlavy
    a = np.linspace(-np.pi, np.pi, m, endpoint=False)
    d = dole(a)
    t = np.linspace(0, 1, rad)[:, None]
    e = d + (np.pi / 2 - d) * t
    A = np.broadcast_to(a, e.shape)
    P = T['C'] + smer(A, e) * (cti(T['obal'], A.ravel(), e.ravel()).reshape(e.shape) + tl(A, e))[..., None]
    if zahni:  # spodní okraj se stáčí k hlavě
        q = T['C'] + smer(A[0], e[0]) * (cti(T['obal'], a, e[0]) - .002)[:, None]
        P = np.concatenate([q[None], (q * .4 + P[0] * .6 + [0, -.003, 0])[None], P])
    o = novy(n, P.reshape(-1, 3), mriz(P))
    spoj(o)
    vaha(o, 'head', np.ones(len(o.data.vertices)))
    return o


def plna(o, r=1., g=0., b=0.):
    X = body(o)
    n = noise(X, 45, 6) * .5 + noise(X, 150, 7) * .5
    barva(o, np.column_stack([r * (.82 + .3 * n), n * 0 + g, n * 0 + b]))


def kukla(T, f, n, otvor, spod, delka, sklon, drz, kroku=45, m=120, odstup=.012, rozsir=.25, tl=0., ohyb=.4, **kw):
    """Látka přes hlavu na ramena: otvor(e) = kde začíná vedle tváře, od úhlu spod dolů pokračuje volně do stran."""
    es = np.concatenate([np.linspace(np.pi / 2, spod, 46)])
    s = np.linspace(0, 1, m)
    rows, rada = [], []
    for e in es:
        o0 = otvor(e)
        a = o0 + (2 * np.pi - 2 * o0) * s
        aa = (a + np.pi) % (2 * np.pi) - np.pi
        R = cti(T['obal'], aa, np.full(m, e)) + odstup + tl * ss(.4, 1.2, e)
        rows.append(T['C'] + smer(aa, np.full(m, e)) * R[:, None])
        rada.append(a)
    P0, a = rows[-1], rada[-1]
    dd = np.stack([np.sin(a), a * 0, -np.cos(a)], 1)
    rng = np.random.default_rng(f.get('seed', 1) + 7)
    vl = sum(np.sin(a * k + rng.random() * 6) * rng.random() for k in range(5, 13)) / 3
    for i in range(1, round(delka / .014) + 1):
        L = i * .014
        rows.append(P0 + dd * (L * np.cos(sklon) * (1 + rozsir * vl * ss(0, .2, L)))[:, None] + [0, -L * np.sin(sklon), 0])
        rada.append(a)
    P, A = np.stack(rows), np.stack(rada)
    N, M = P.shape[:2]
    o = novy(n, P.reshape(-1, 3), mriz(P, False, True))
    # textura přímo z mřížky: dokola a po délce látky
    ln = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))])
    al = (A.ravel() + np.pi) % (2 * np.pi) - np.pi
    x0, y0, x1, y1 = PLOCHY['cepice']
    lay = o.data.uv_layers.new(name='uv')
    g = lambda x: x - .5 * np.sin(2 * np.pi * x) / (2 * np.pi) * -1  # boky a předek dostanou víc místa než týl
    uu = g(np.tile(s, N))
    vv = np.repeat(1 - ln / ln[-1], M)
    vi = np.empty(len(o.data.loops), np.int32)
    o.data.loops.foreach_get('vertex_index', vi)
    lay.data.foreach_set('uv', np.column_stack([x0 + OKR + (x1 - x0 - 2 * OKR) * uu[vi], y0 + OKR + (y1 - y0 - 2 * OKR) * vv[vi]]).astype(np.float32).ravel())
    e = np.repeat(np.concatenate([es, np.full(N - len(es), -9.)]), M)
    vaha(o, 'drz', drz(np.minimum(A.ravel(), 2 * np.pi - A.ravel()), e, np.tile(np.minimum(s, 1 - s), N)))
    vaha(o, 'head', ss(T['j']['neck01'][1] - .02, T['j']['neck01'][1] + .07, P.reshape(-1, 3)[:, 1]))
    spoj(o, 2e-4)
    svy_z_uv(o)
    latka(o, kroku, sevri=(-.03, -.03), spend='drz', ohyb=ohyb, hmota=.2, **kw)
    return o


def zjemni(o, n=1):
    s = o.modifiers.new('s', 'SUBSURF')
    s.levels = s.render_levels = n
    pouzij(o)


def tloustka(o, t=.004):  # okraj látky dostane tloušťku
    s = o.modifiers.new('t', 'SOLIDIFY')
    s.thickness, s.offset, s.use_rim_only = t, -1, True
    pouzij(o)


def vlasy(T, f, D, kind):  # sestříhané na mikádo nebo spletené kolem hlavy; prameny jsou v reliéfu
    rng = np.random.default_rng(f.get('seed', 1) + 3)
    vln = lambda a, e, k: noise(np.stack([a * 1., e * .09, a * 0 + 2], -1), k, 4)
    if kind == 'mikado':
        cel, dol = f.get('ofina', .34), f.get('dolu', -.62)
        dole = lambda a: cel + (dol - cel) * ss(.72, 1.12, np.abs(a)) + .05 * np.sin(a * 9) * ss(1, 1.4, np.abs(a))
        o = cepice(T, 'vlasy', dole, lambda a, e: .011 + .012 * ss(.5, -.4, e) + .007 * (vln(a, e, 9) - .5) + .004 * (vln(a, e, 34) - .5), 44, 220)
    else:
        dole = lambda a: .45 + .03 * np.cos(a * 6) * (np.abs(a) < .52) - .8 * ss(.4, 1.6, np.abs(a)) - .22 * ss(1.7, 2.6, np.abs(a))
        o = cepice(T, 'vlasy', dole, lambda a, e: .006 + .004 * (vln(a + e * .7, e, 22) - .5) - .005 * np.exp(-(np.sin(a) * np.cos(e) / .035) ** 2) * (np.cos(a) > 0), 44, 220)
    X = body(o)
    q = X - T['C']
    a, e = np.arctan2(q[:, 0], -q[:, 2]), np.arctan2(q[:, 1], np.hypot(q[:, 0], q[:, 2]))
    s = .55 * vln(a, e, 40) + .45 * vln(a, e, 95)
    barva(o, np.repeat((.45 + .9 * s)[:, None], 3, 1))
    if kind == 'cop':  # spletený cop kolem hlavy jako tři prameny
        t = np.linspace(0, 2 * np.pi, 260, endpoint=False)
        P, F, n0 = [X], [tuple(p.vertices) for p in o.data.polygons], len(X)
        for k in range(3):
            ph = t * 17 + k * 2.094
            el = .56 + .3 * np.cos(t)
            r = cti(T['obal'], (t + np.pi) % (2 * np.pi) - np.pi, el) + .009 + .008 * np.sin(2 * ph)
            c = T['C'] + smer(t, el + .085 * np.sin(ph)) * r[:, None]
            tg = np.roll(c, -1, 0) - np.roll(c, 1, 0)
            tg /= np.linalg.norm(tg, axis=1, keepdims=True)
            u = smer(t, el)
            w = np.cross(tg, u)
            for z in range(8):
                g = z / 8 * 6.283
                P.append(c + u * np.cos(g) * .0095 + w * np.sin(g) * .012)
            for i in range(260):
                for z in range(8):
                    z2, i2 = (z + 1) % 8, (i + 1) % 260
                    F.append((n0 + z * 260 + i, n0 + z2 * 260 + i, n0 + z2 * 260 + i2, n0 + z * 260 + i2))
            n0 += 8 * 260
        bpy.data.objects.remove(o)
        P = np.concatenate(P)
        o = novy('vlasy', P, F, dict(head=np.ones(len(P))))
        b = np.full(len(P), .8)
        b[:len(s)] = .45 + .9 * s
        q = P[len(s):]
        b[len(s):] = .5 + .7 * noise(q, 260, 3)
        barva(o, np.repeat(b[:, None], 3, 1))
    valec(o, 'cepice', T['C'], .45, .12)
    cast(D, o, 'vlasy', 'vlasy', 'cepice', 620, 170)


def vousy(T, f, D):  # plnovous: povrch tváře vytažený dolů a dopředu, s prameny
    o, us = z_tela(T, 'vousy', T['W']['head'] > .3, None)
    zjemni(o)
    X = body(o)
    L = mistni(T, X)
    mo, no, ch = T['lm']
    d = H.BEARD(np.abs(L[:, 0]), L[:, 1], L[:, 2], 'full', mo, no, ch)
    fd = np.array([d[list(p.vertices)].min() for p in o.data.polygons])
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.where(fd < .08)[0]], context='FACES')
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
    zjemni(o)
    X = body(o)
    L = mistni(T, X)
    d = H.BEARD(np.abs(L[:, 0]), L[:, 1], L[:, 2], 'full', mo, no, ch)
    hl = f.get('delka', .02)
    st = noise(np.stack([L[:, 0] * 1.6, L[:, 1] * .16, L[:, 2] * .8], -1), 420, 5)
    q = ss(mo + .004, ch - .005, L[:, 1])
    dr = normaly(o) * .8 + np.array([0, -.75, -.25]) * q[:, None]
    X = X + dr * (hl * (.3 + .7 * q) * ss(.05, .75, d) * (.72 + .5 * st))[:, None]
    nastav(o, X)
    barva(o, np.repeat((.42 + .9 * st)[:, None], 3, 1))
    x0, y0, x1, y1 = PLOCHY['vousy']
    u, v = np.arctan2(L[:, 0], -L[:, 2] - .01) / 3.4 + .5, (L[:, 1] - L[:, 1].min()) / np.ptp(L[:, 1])
    vi = np.empty(len(o.data.loops), np.int32)
    o.data.loops.foreach_get('vertex_index', vi)
    o.data.uv_layers.new(name='uv').data.foreach_set('uv', np.column_stack([x0 + OKR + (x1 - x0 - 2 * OKR) * np.clip(u, 0, 1)[vi], y0 + OKR + (y1 - y0 - 2 * OKR) * v[vi]]).astype(np.float32).ravel())
    svy_z_uv(o)
    cast(D, o, 'vousy', 'vlasy', 'vousy', 260, 70)


def pokryvka(T, f, D, kol):
    c = f['cepec']
    if c == 'coif':  # plátěný čepec zavázaný pod bradou
        dole = lambda a: .6 - 1.3 * ss(.55, 1.5, np.abs(a)) - .05 * ss(1.6, 2.8, np.abs(a))
        o = cepice(T, 'cepec', dole, lambda a, e: .0035 + .003 * noise(np.stack([a, e, a * 0], -1), 7, 2) + .0035 * np.exp(-((e - .62 + .1 * np.cos(a)) / .025) ** 2), 40, 140)
        b = bvh(T['V'], F0[((T['W']['head'] > .3))[F0].all(1)])
        a = np.linspace(-1.18, 1.18, 40)  # pásek pod bradou
        rows = []
        for w in (-.007, 0, .007):
            e = -.38 - .92 * np.cos(a / 1.18 * np.pi / 2) ** .7
            dd = smer(a * .94, e)
            r = np.array([zven(b, T['C'], q, .4) for q in dd]) + .003 - abs(w) * .25
            rows.append(T['C'] + dd * r[:, None] + [0, 0, w])
        P = np.stack(rows)
        q = novy('pas_c', np.concatenate([body(o), P.reshape(-1, 3)]), [tuple(x.vertices) for x in o.data.polygons] + [tuple(len(o.data.vertices) + v for v in x) for x in mriz(P, False)])
        bpy.data.objects.remove(o)
        o = q
        vaha(o, 'head', np.ones(len(o.data.vertices)))
        plna(o, 1.02)
        valec(o, 'cepice', T['C'])
        cast(D, o, 'cepec', 'platno', 'cepice', 380, 110)
    elif c in ('kukla', 'zavoj', 'rouska'):
        if c == 'kukla':  # kápě s límcem na ramena
            otv = lambda e: 1.0 * np.sqrt(max(0, 1 - ((e + .235) / .775) ** 2))
            o = kukla(T, f, 'kukla', otv, -1.2, .24, .08, lambda a, e, s: np.maximum((s < .012) * (np.abs(e + .235) < .755), e > 1.05) * 1., rozsir=.08, tl=.012)
        elif c == 'zavoj':  # závoj volně na ramena
            otv = lambda e: 1.12 * min(1, max(0, (.64 - e) / .4)) ** .5
            o = kukla(T, f, 'zavoj', otv, -.7, .34, .12, lambda a, e, s: np.maximum((s < .02) * (e > -.2), e > .95) * 1., rozsir=.1, ohyb=.1, m=100)
        else:  # rouška těsně kolem tváře a krku
            otv = lambda e: .93 * np.sqrt(max(0, 1 - ((e + .23) / .74) ** 2))
            o = kukla(T, f, 'rouska', otv, -1.2, .17, .1, lambda a, e, s: np.maximum((s < .012) * (np.abs(e + .23) < .72), e > 1.05) * 1., rozsir=.0, ohyb=.8)
        zjemni(o)
        plna(o, 1.0)
        cast(D, o, c, 'latka2' if c == 'kukla' else 'platno', 'cepice', 900, 230)
    elif c == 'klobouk':  # slaměný klobouk
        m, e0 = 96, .5
        a = np.linspace(-np.pi, np.pi, m, endpoint=False)
        top = [(e, .024 + .008 * ss(.9, 1.5, e)) for e in np.linspace(e0, np.pi / 2, 16)]
        cr = np.stack([T['C'] + smer(a, np.full(m, e)) * (cti(T['obal'], a, np.full(m, e)) + t)[:, None] + [0, .012 * ss(.5, 1, e), 0] for e, t in top])
        d = np.stack([np.sin(a), a * 0, -np.cos(a)], 1)
        br = []
        for i in range(13, 0, -1):
            L = i / 13 * f.get('krempa', .1)
            br.append(cr[0] + d * L * (1 + .06 * np.sin(a * 2 + 1))[:, None] + np.stack([a * 0, -L * (.16 + .1 * np.sin(a * 3 + 2)) - .0 * a + .01 * np.sin(a * 2) * i / 13, a * 0], 1))
        P = np.concatenate([np.stack(br), cr])
        o = novy('klobouk', P.reshape(-1, 3), mriz(P))
        spoj(o)
        vaha(o, 'head', np.ones(len(o.data.vertices)))
        tloustka(o, .005)
        zjemni(o)
        X = body(o)
        q = X - T['C']
        r = np.linalg.norm(q * [1, .6, 1], axis=1)
        a = np.arctan2(q[:, 0], -q[:, 2])
        s = .5 + .5 * np.sin(r * 900 + np.sin(a * 2) * 1.)
        w = noise(np.stack([a * 22, r * 160, a * 0], -1), 1., 3)
        X = X + normaly(o) * ((s - .5) * .0022)[:, None]
        nastav(o, X)
        l = (.68 + .14 * s) * (.72 + .45 * w)
        pas = np.exp(-((q[:, 1] - (cr[0][:, 1].mean() - T['C'][1]) - .014) / .009) ** 6)[:, None]
        barva(o, np.array([.78, .6, .33]) * l[:, None] * (1 - pas) + np.array([.16, .09, .05]) * pas)
        valec(o, 'cepice', T['C'] + [0, .02, 0], 0, .06)
        cast(D, o, 'klobouk', 'vlastni', 'cepice', 420, 120)
    elif c == 'cepice':  # plstěná čepice s ohrnutým okrajem
        nk = f.get('naklon', .1)
        dole = lambda a: .52 + nk * np.sin(a) - .3 * ss(1.2, 2.6, np.abs(a))
        o = cepice(T, 'cepice', dole, lambda a, e: .007 + .022 * ss(.7, 1.4, e) + .016 * np.exp(-((e - dole(a) - .13) / .13) ** 4) + .006 * (noise(np.stack([a, e, a * 0], -1), 3, 2) - .5), 40, 120)
        plna(o, 1.)
        valec(o, 'cepice', T['C'])
        cast(D, o, 'cepice', 'latka2', 'cepice', 420, 110)
    elif c == 'turban':  # stočený věnec s cípem přes rameno (chaperon)
        t = np.linspace(0, 2 * np.pi, 120, endpoint=False)
        P, F = [], []
        el = .56 - .12 * np.cos(t)
        r = cti(T['obal'], (t + np.pi) % (2 * np.pi) - np.pi, el) + .022
        c0 = T['C'] + smer(t, el) * r[:, None]
        u = smer(t, el)
        for i in range(120):
            up = np.array([0, 1., 0]) - u[i] * u[i][1]
            up /= np.linalg.norm(up)
            for z in range(14):
                g = z / 14 * 6.283
                R = .031 * (1 + .13 * np.sin(5 * g + t[i] * 11) + .1 * np.sin(3 * t[i]))
                P.append(c0[i] + u[i] * np.cos(g) * R + up * np.sin(g) * R * 1.05)
        F = [(i * 14 + z, i * 14 + (z + 1) % 14, ((i + 1) % 120) * 14 + (z + 1) % 14, ((i + 1) % 120) * 14 + z) for i in range(120) for z in range(14)]
        o = novy('turban', P, F)
        k = cepice(T, 'vrch', lambda a: .6 + 0 * a, lambda a, e: .02 + .018 * ss(.7, 1.3, e) + .02 * (noise(np.stack([a, e, a * 0], -1), 2.6, 5) - .4) * ss(.7, 1.1, e), 20, 80, False)
        n0 = len(P)
        # cíp přes rameno
        cp = []
        s0, s1 = c0[30] + [0, .01, .01], T['j']['upperarm01.R'] * [.66, 1, 1] + [0, .092, -.01]
        dr = [s0, s0 + [.02, -.055, .012], s0 * .45 + s1 * .55 + [.03, .0, .02], s1 + [0, .012, .01], s1 + [-.004, -.05, -.075], s1 + [-.008, -.17, -.092], s1 + [-.012, -.29, -.09]]
        dr = np.array(dr)
        ts = np.linspace(0, len(dr) - 1.001, 40)
        i0 = ts.astype(int)
        fr = (ts - i0)[:, None]
        pp = [dr[np.clip(i0 + q, 0, len(dr) - 1)] for q in (-1, 0, 1, 2)]
        cc = .5 * (2 * pp[1] + (pp[2] - pp[0]) * fr + (2 * pp[0] - 5 * pp[1] + 4 * pp[2] - pp[3]) * fr ** 2 + (3 * pp[1] - pp[0] - 3 * pp[2] + pp[3]) * fr ** 3)
        for i in range(40):
            tg = cc[min(i + 1, 39)] - cc[max(i - 1, 0)]
            tg /= np.linalg.norm(tg)
            sd = np.cross(tg, [0, .3, -1.])
            sd /= np.linalg.norm(sd)
            nn = np.cross(sd, tg)
            for z in range(8):
                g = z / 8 * 6.283
                cp.append(cc[i] + sd * np.cos(g) * .042 + nn * np.sin(g) * .009 + nn * np.cos(g * 2) * .006)
        Fc = [(i * 8 + z, i * 8 + (z + 1) % 8, (i + 1) * 8 + (z + 1) % 8, (i + 1) * 8 + z) for i in range(39) for z in range(8)]
        Xk = body(k)
        P = np.concatenate([np.array(P), Xk, np.array(cp)])
        F = F + [tuple(n0 + v for v in p.vertices) for p in k.data.polygons] + [tuple(n0 + len(Xk) + v for v in q) for q in Fc]
        for q in (o, k):
            bpy.data.objects.remove(q)
        w = np.ones(len(P))
        w[n0 + len(Xk):] = ss(T['j']['neck01'][1] + .0, T['j']['neck01'][1] + .16, np.array(cp)[:, 1])
        o = novy('turban', P, F, dict(head=w))
        spoj(o)
        zjemni(o)
        plna(o, 1.)
        valec(o, 'cepice', T['C'], .2)
        cast(D, o, 'turban', 'latka2', 'cepice', 700, 190)


def mistni(T, X):  # souřadnice tváře jako v hlavy.py: počátek mezi očima
    return (X - T['oci']) * (.985 * .1 / T['mer']) + [0, .005, -.0725]


def limec(T, f, D, kol):  # kápě shrnutá kolem krku, nebo plátěný límec košile
    j, kind = T['j'], f.get('limec', 'platno')
    if kind == 'zadny':
        return
    kr = j['neck01'] + [0, .012, .0]
    m = 72
    a = np.linspace(-np.pi, np.pi, m, endpoint=False)
    d = np.stack([np.sin(a), a * 0, -np.cos(a)], 1)
    b = bvh(T['V'], F0[((T['W']['head'] > .0) | (T['V'][:, 1] > kr[1] - .1))[F0].all(1) & (F0 < NB).all(1)])
    if kind == 'platno':
        rows = []
        for h, q in ((-.02, .004), (-.004, .006), (.014, .0055), (.0155, .003)):
            c = kr + [0, h, 0]
            y = -.32 * d[:, 2] * -.045
            r = np.array([zven(b, c + [0, y_, 0], e, .16) for y_, e in zip(y, d)])
            r = np.minimum(r, .074)
            rows.append(c + d * (r + q + .0015 * np.sin(a * 23))[:, None] + np.stack([a * 0, y, a * 0], 1))
        P = np.stack(rows)
        zona, col = 'platno', 1.
    else:  # shrnutá kápě: tři záhyby kolem krku
        rows = []
        for i, t in enumerate(np.linspace(0, 1, 26)):
            h = .04 - .105 * t
            r = .074 + .055 * t + .013 * np.sin(t * 15 + 1.2 * np.sin(a * 2 + 1)) + .008 * np.sin(a * 3 + t * 6)
            y = kr[1] + h + .02 * np.cos(a) * -1 - .012 * np.cos(a) - .01 * np.abs(np.sin(a)) * t
            rows.append(np.stack([np.sin(a) * r * 1.08, y, kr[2] - np.cos(a) * r - .004], 1))
        P = np.stack(rows)
        zona, col = 'latka2', 1.
    o = novy('limec', P.reshape(-1, 3), mriz(P))
    X = body(o)
    zjemni(o)
    plna(o, col)
    X = body(o)
    x0, y0, x1, y1 = PLOCHY['doplnek']
    PLOCHY['_l'] = (x0, y0 + .46 * (y1 - y0), x1, y1) if kind == 'platno' else (x0, y0 + .46 * (y1 - y0), x1, y1)
    PLOCHY['_l'] = (x0 + .62 * (x1 - x0), y0 + .46 * (y1 - y0), x1, y1)
    uv_loops(o, np.array(['_l'] * len(o.data.polygons), object), np.arctan2(X[:, 0], -(X[:, 2] - kr[2])), (X[:, 1] - X[:, 1].min()) / np.ptp(X[:, 1]), .2)
    vaha(o, 'head', .35 * ss(kr[1] - .03, kr[1] + .05, X[:, 1]))
    cast(D, o, 'limec', zona, 'doplnek', 130 if kind == 'platno' else 300, 50 if kind == 'platno' else 100)

# ---------- zjednodušení a zapečení ----------
def zjednodus(o, n):
    q = o.copy()
    q.data = o.data.copy()
    bpy.context.collection.objects.link(q)
    q.data.calc_loop_triangles()
    k = len(q.data.loop_triangles)
    if n and k > n:
        m = q.modifiers.new('d', 'DECIMATE')
        m.ratio = n / k
        m.use_collapse_triangulate = True
        pouzij(q)
    t = q.modifiers.new('t', 'TRIANGULATE')
    pouzij(q)
    q.data.shade_smooth()
    return q


RES = 640


def zapec(D):  # normály, zastínění, barva a poloha podrobné sítě do textury postavy
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.use_denoising = False
    sc.render.threads_mode, sc.render.threads = 'FIXED', 2
    if not sc.world:
        sc.world = bpy.data.worlds.new('w')
    sc.world.light_settings.distance = .16
    im = {n: bpy.data.images.new(n, RES, RES, float_buffer=True, is_data=True) for n in ('normal', 'ao', 'barva', 'poloha')}
    im['normal'].generated_color = (.5, .5, 1, 1)
    im['ao'].generated_color = (1, 1, 1, 1)
    mt = bpy.data.materials.new('cil')
    mt.use_nodes = True
    tn = mt.node_tree.nodes.new('ShaderNodeTexImage')
    mt.node_tree.nodes.active = tn
    for d in D:
        d['o'].data.shade_smooth()
        if not d['o'].data.materials:
            d['o'].data.materials.append(material('barva'))
        d['b'].data.materials.clear()
        d['b'].data.materials.append(mt)
        d['b'].data.uv_layers.active = d['b'].data.uv_layers['uv']
    ma = bpy.data.materials.new('ao')
    ma.use_nodes = True
    n, l = ma.node_tree.nodes, ma.node_tree.links
    n.clear()
    e, o, t = n.new('ShaderNodeEmission'), n.new('ShaderNodeOutputMaterial'), n.new('ShaderNodeVertexColor')
    t.layer_name = 'ao'
    l.new(t.outputs[0], e.inputs[0])
    l.new(e.outputs[0], o.inputs[0])

    def vyber(*q):
        bpy.ops.object.select_all(action='DESELECT')
        for x in q:
            x.select_set(True)
        bpy.context.view_layer.objects.active = q[-1]
    for d in D:
        d['b'].hide_render = d['d'].hide_render = True
    for d in D:  # zastínění nejdřív do vrcholů podrobné sítě, aby ho nerušila ta zjednodušená
        a = d['o'].data.color_attributes.new('ao', 'FLOAT_COLOR', 'POINT')
        a.data.foreach_set('color', np.ones(len(a.data) * 4, np.float32))
        if d['n'] == 'oci':
            continue
        for q in D:
            q['o'].hide_render = q['ao'] != d['ao'] or q['n'] == 'oci'
        d['o'].data.color_attributes.active_color = a
        vyber(d['o'])
        sc.cycles.samples = 48
        bpy.ops.object.bake(type='AO', target='VERTEX_COLORS', use_selected_to_active=False)
    for d in D:
        for q in D:
            q['o'].hide_render = q['b'].hide_render = q is not d
        vyber(d['o'], d['b'])
        sc.cycles.samples = 1
        for n, t in (('normal', 'NORMAL'), ('barva', 'EMIT'), ('poloha', 'POSITION'), ('ao', 'EMIT')):
            if n == 'ao':
                for k in range(len(d['o'].data.materials)):
                    d['o'].data.materials[k] = ma
            tn.image = im[n]
            bpy.ops.object.bake(type=t, use_selected_to_active=True, cage_extrusion=.022, max_ray_distance=.06, normal_space='TANGENT', use_clear=False, margin=0 if n == 'poloha' else 5, margin_type='EXTEND')
    out = {}
    for n, q in im.items():
        a = np.empty(RES * RES * 4, np.float32)
        q.pixels.foreach_get(a)
        out[n] = a.reshape(RES, RES, 4)[:, :, :3].astype(float)  # řádek 0 je dole
    return out


rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255


def maluj(T, f, B):  # tón pleti, obočí, vousy a líce do textury hlavy
    x0, y0, x1, y1 = [round(v * RES) for v in PLOCHY['hlava']]
    c, W3 = B['barva'][y0:y1, x0:x1], B['poloha'][y0:y1, x0:x1]
    je = np.abs(W3).sum(-1) > 1e-4
    L = mistni(T, W3.reshape(-1, 3)).reshape(W3.shape)
    x, y, z = np.abs(L[..., 0]), L[..., 1], L[..., 2]
    mo, no, ch = T['lm']
    lin = np.clip(c, 0, 1) ** 2.2 * np.array(f['tone'])
    n1, n2, n3 = noise(L, 60, 3), noise(L, 240, 5), noise(L, 700, 7)
    lin *= (.9 + .12 * n1 + .1 * n2)[..., None]
    zena = f['g'] == 'female'
    vp = z < -.03
    red = np.exp(-(x / .02) ** 2 - ((y - no - .012) / .014) ** 2) * .5 + np.exp(-((x - .045) / .02) ** 2 - ((y - no - .008) / .018) ** 2) * (.75 if zena else .55)
    lin *= 1 + (np.array([1.12, .8, .76]) - 1) * (red * vp)[..., None]
    rty = np.exp(-(x / .021) ** 4 - ((y - mo) / .0085) ** 2) * vp
    lin *= 1 + (np.array([1.02, .68, .66]) - 1) * (rty * (.8 if zena else .45))[..., None]
    vl = rgb(f['vlas']) ** 2.2
    t = ss(.008, .05, x)
    w = (.0034 if zena else .0042) - .0014 * t
    b = ss(.006, .012, x) * ss(.053, .044, x) * np.exp(-((y - H.BROW - .0032 * np.sin(t * 2.5) + .002 * t) / w) ** 2) * vp * (.6 + .5 * n2)
    b = np.clip(b * .95, 0, .9)[..., None]
    lin = lin * (1 - b) + vl * .55 * b
    oc = np.exp(-((x - .031) / .017) ** 4 - ((y - .0125) / .0022) ** 2) * vp  # stín horních řas, aby oči držely i z dálky
    lin *= 1 - .5 * oc[..., None]
    if f.get('strih'):  # vlasy pod pokrývkou a měkký okraj vlasů
        q = W3 - T['C']
        a, e = np.abs(np.arctan2(q[..., 0], -q[..., 2])), np.arctan2(q[..., 1], np.hypot(q[..., 0], q[..., 2]))
        d = (.45 - .8 * ss(.4, 1.6, a) - .22 * ss(1.7, 2.6, a) if zena else .5 - .55 * ss(.62, .95, a) - .3 * ss(.95, 1.3, a) - .15 * ss(1.7, 2.4, a)) + .08 * (n2 - .5)
        a = (ss(-.05, .05, e - d) * np.clip(.62 + .5 * n2 + .4 * (n3 - .4), 0, .95) * f['strih'])[..., None]
        lin = lin * (1 - a) + vl * .7 * a
    k = {'full': .85, 'short': .8, 'stubble': .42, 'none': 0}[f['vous']]
    if k:
        d = H.BEARD(x, y, z, 'full' if f['vous'] != 'stubble' else 'stubble', mo, no, ch)
        a = np.clip(d * k * (.6 + .45 * n2 + .5 * (n3 - .3)), 0, .92)[..., None]
        lin = lin * (1 - a) + vl * .75 * a
    B['barva'][y0:y1, x0:x1] = np.where(je[..., None], np.clip(lin, 0, 1) ** (1 / 2.2), c)
    a, b = round(USTA[0] * RES), round(USTA[1] * RES)
    B['barva'][b - 3:b + 4, a - 3:a + 4] = .17, .06, .05
    for r in ('rukal', 'rukar'):
        x0, y0, x1, y1 = [round(v * RES) for v in PLOCHY[r]]
        q = B['barva'][y0:y1, x0:x1]
        B['barva'][y0:y1, x0:x1] = np.clip((np.clip(q, 0, 1) ** 2.2 * np.array(f['tone']) * .92) ** (1 / 2.2), 0, 1)


def vypis(D, k):  # vrcholy s texturou, barevnou zónou a vahami; stejné rohy se sloučí
    P, N, U, Z, W, I = [], [], [], [], [], []
    n0 = 0
    for d in D:
        o = d[k]
        me = o.data
        vi = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get('vertex_index', vi)
        uv = np.zeros(len(me.loops) * 2, np.float32)
        me.uv_layers['uv'].data.foreach_get('uv', uv)
        uv = np.round(uv.reshape(-1, 2) * 8192).astype(int)
        q, first, inv = np.unique(np.column_stack([vi, uv]), axis=0, return_index=True, return_inverse=True)
        X, Nn = body(o), normaly(o)
        ar = vahy(o, 'armr') - vahy(o, 'arml')
        w = np.stack([vahy(o, 'head'), ar, vahy(o, 'forel') + vahy(o, 'forer'), vahy(o, 'jaw')], 1)
        P.append(X[q[:, 0]])
        N.append(Nn[q[:, 0]])
        U.append(q[:, 1:] / 8192)
        Z.append(np.full(len(q), d['z']))
        W.append(w[q[:, 0]])
        I.append(inv.reshape(-1, 3) + n0)
        n0 += len(q)
    return dict(P=np.concatenate(P), N=np.concatenate(N), U=np.concatenate(U), Z=np.concatenate(Z), W=np.concatenate(W), I=np.concatenate(I))


def normaly_z(D):  # vzdálená podoba převezme normály bližší sítě, reliéf na ní pak sedí
    for d in D:
        a, b = d['b'].data, d['d'].data
        X, N = body(d['b']), normaly(d['b'])
        F = [list(p.vertices) for p in a.polygons]
        t = bvh(X, F)
        out = []
        for v in body(d['d']):
            c, _, i, _ = t.find_nearest(Vector(v))
            p, q, r = X[F[i]]
            m = np.linalg.lstsq(np.stack([p, q, r], 1), np.array(c), rcond=None)[0].clip(0, 1)
            n = (N[F[i]] * m[:, None]).sum(0)
            out.append(n / max(np.linalg.norm(n), 1e-6))
        d['nd'] = np.array(out)


BARVY = dict(latka='#7d2b2a', latka2='#34557a', platno='#cfc6b0', kuze='#4a3222', plet='#c09a80', vlasy='#5a3a22', nohavice='#4d4a3c', vlastni='#c9b27a')


def nahled(name, objs, cams=((0, 1.0, -3.4, 0, .9, 0), (2.4, 1.2, -2.4, 0, .9, 0)), res=(420, 760)):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples, sc.cycles.use_denoising = 24, False
    sc.render.resolution_x, sc.render.resolution_y = res
    if not sc.world:
        sc.world = bpy.data.worlds.new('w')
    sc.world.use_nodes = True
    sc.world.node_tree.nodes['Background'].inputs[0].default_value = (.5, .55, .65, 1)
    for q in bpy.data.objects:
        q.hide_render = q not in objs and q.type == 'MESH'
    m = bpy.data.materials.get('nahled')
    if not m:
        m = bpy.data.materials.new('nahled')
        m.use_nodes = True
        nt = m.node_tree
        b = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED')
        b.inputs['Roughness'].default_value = .9
        i = nt.nodes.new('ShaderNodeObjectInfo')
        nt.links.new(i.outputs['Color'], b.inputs['Base Color'])
    sc.view_layers[0].material_override = m
    sc.view_settings.view_transform = 'Standard'
    for ob in objs:
        ob.data.shade_smooth()
    if 'slunce' not in bpy.data.objects:
        l = bpy.data.objects.new('slunce', bpy.data.lights.new('slunce', 'SUN'))
        l.data.energy = 3
        l.rotation_mode = 'QUATERNION'
        l.rotation_quaternion = Vector((.5, -.7, .6)).to_track_quat('-Z', 'Y')
        bpy.context.collection.objects.link(l)
    cd = bpy.data.objects.get('kam') or bpy.data.objects.new('kam', bpy.data.cameras.new('kam'))
    if cd.name not in bpy.context.collection.objects:
        bpy.context.collection.objects.link(cd)
    cd.data.lens, cd.rotation_mode, sc.camera = 60, 'QUATERNION', cd
    for i, c in enumerate(cams):
        cd.location = c[:3]
        d = Vector(c[3:]) - Vector(c[:3])
        zz = -d.normalized()
        xx = Vector((0, 1, 0)).cross(zz).normalized()
        yy = zz.cross(xx)
        from mathutils import Matrix
        cd.rotation_quaternion = Matrix((xx, yy, zz)).transposed().to_quaternion()
        sc.render.filepath = os.path.join(OUT, f'{name}_{i}.png')
        bpy.ops.render.render(write_still=True)


def postava(k, nahl):
    import time
    t0 = time.time()
    rep = lambda x: print(x, round(time.time() - t0, 1), flush=True)
    f = LIDE[k]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.gravity = (0, -9.81, 0)
    bpy.context.scene.use_gravity = True
    T = telo(f)
    D = []
    F = F0[(F0 < NB).all(1)]
    ruc = T['W']['arml'] + T['W']['armr']
    E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]), 1), axis=0)
    T['kolize'] = uhlad(T['V'], E, 16 if f['g'] == 'male' else 70, .5, (ruc > .2) | (T['W']['head'] > .1) | (T['W']['leg'] > .6))  # bez svalů, ať se nerýsují
    tl = novy('telo', T['kolize'], F[~((T['W']['handl'] + T['W']['handr']) > .5)[F].any(1)])  # ruce by látku chytily, proto bez nich
    prekazka(tl)
    o = odev(T, f)
    latka(o, 45, sevri=(-f['volno'], .17), spend='drz')
    rep('oděv')
    zjemni(o)
    if f['g'] == 'female':
        zahlad(T, o, E)
    cast(D, o, 'odev', 'latka', 'trup', 2100, 470)
    prekazka(o, .004)
    pasek(T, f, D, o)
    hlava(T, f, D)
    ruce(T, f, D)
    nohy(T, f, D)
    obal(T)
    limec(T, f, D, tl)
    if f['vous'] == 'full':
        vousy(T, f, D)
    if f.get('mikado'):
        vlasy(T, f, D, 'mikado')
    if f.get('cop'):
        vlasy(T, f, D, 'cop')
    if f['cepec']:
        pokryvka(T, f, D, tl)
    tl.hide_render = True
    rep('díly')
    if nahl:
        for d in D:
            d['o'].color = (*(rgb(BARVY[ZONY[d['z']]]) ** 2.2), 1)
        h = T['oci'][1]
        nahled(k, [d['o'] for d in D], ((0, 1.0, -3.4, 0, .9, 0), (2.4, 1.2, -2.4, 0, .9, 0), (-.35, h + .05, -1.0, 0, h - .05, 0)))
        return rep('náhled')
    for d in D:
        d['b'] = zjednodus(d['o'], d['blizko'])
        d['d'] = zjednodus(d['b'], d['daleko'])
    B = zapec(D)
    rep('zapečeno')
    maluj(T, f, B)
    ozdob(T, f, B)
    normaly_z(D)
    a, b = vypis(D, 'b'), vypis(D, 'd')
    print({d['n']: (len(d['b'].data.polygons), len(d['d'].data.polygons)) for d in D}, len(a['P']), len(b['P']))
    nd = np.concatenate([d['nd'] for d in D])
    # normály vzdálené podoby podle polohy vrcholu
    pv = np.concatenate([body(d['d']) for d in D])
    ix = {tuple(np.round(p, 6)): n for p, n in zip(pv, nd)}
    b['N'] = np.array([ix[tuple(np.round(p, 6))] for p in b['P']])
    j = T['j']
    X, ar = body(D[0]['o']), vahy(D[0]['o'], 'arml') + vahy(D[0]['o'], 'armr')
    X = X[ar < .2]
    S, ru = j['upperarm01.R'], j['wrist.R'] + (j['wrist.R'] - j['lowerarm01.R']) * .3
    for t in np.arange(-.44, .01, .02):  # záporné = dolů k tělu
        q = S + axis(np.array([0, 0, 1.]), t) @ (ru - S)
        m = (np.abs(X[:, 1] - q[1]) < .06) & (np.abs(X[:, 2] - q[2]) < .09)
        if not m.any() or X[m][:, 0].max() < q[0] + .005:
            break
    print('ohbí a krk', j['neck01'][1], 'brada', T['oci'][1] + (T['lm'][2] - .005) * T['mer'] / .0985, 'spustit', round(float(t), 2))
    info = dict(vis=round(float(t), 3), ram=j['upperarm01.R'].tolist(), lok=j['lowerarm01.R'].tolist(), zap=j['wrist.R'].tolist(), krk=j['neck01'].tolist(), cel=((j['jaw'])).tolist(), vlas=f['vlas'], h=f['h'])
    np.savez(os.path.join(OUT, k + '.npz'), info=np.array(repr(info)), **{'b_' + q: v for q, v in a.items()}, **{'d_' + q: v for q, v in b.items()}, **{'t_' + q: v.astype(np.float32) for q, v in B.items()})
    rep('hotovo')


def slozit():  # všechny postavy do jednoho souboru: dvě textury a sítě
    import base64, io, json
    from PIL import Image
    K = list(LIDE)
    n = 3
    C, R = np.full((n * RES, n * RES, 3), .5), np.full((n * RES, n * RES, 3), (.5, .5, 1.))
    raw, info = [], []
    for i, k in enumerate(K):
        d = np.load(os.path.join(OUT, k + '.npz'), allow_pickle=False)
        x, y = i % n, i // n
        f = eval(str(d['info']), {'__builtins__': {}})
        nm = np.clip(d['t_normal'], 0, 1)
        nm[..., 2] = np.clip(d['t_ao'][..., 0], 0, 1)
        C[y * RES:(y + 1) * RES, x * RES:(x + 1) * RES] = np.clip(d['t_barva'], 0, 1)
        R[y * RES:(y + 1) * RES, x * RES:(x + 1) * RES] = nm
        e = dict(n=k, **{a: [round(v, 4) for v in b] if isinstance(b, list) else b for a, b in f.items() if a in ('ram', 'lok', 'krk', 'cel', 'h', 'vis')})
        for l in 'bd':
            g = lambda q: d[l + '_' + q]
            uv = (g('U') + [x, y]) / n
            nn = np.column_stack([np.round(g('N') * 127), g('Z')]).astype('i1')
            raw += [np.round(g('P') * Q).astype('<i2').tobytes(), np.round(uv * 65535).astype('<u2').tobytes(), nn.tobytes(), np.round(np.clip(g('W'), -1, 1) * 127).astype('i1').tobytes(), g('I').astype('<u2').tobytes()]
            e[l] = [len(g('P')), len(g('I'))]
        info.append(e)

    def webp(a, q):
        b = io.BytesIO()
        Image.fromarray((np.clip(a[::-1], 0, 1) * 255 + .5).astype(np.uint8)).save(b, 'WEBP', quality=q, method=6)
        print('textura', len(b.getvalue()) // 1024, 'kB')
        return 'data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode()
    p = os.path.join(H.HRA, 'js', 'lide.js')
    with open(p, 'w', encoding='utf-8') as f:
        f.write("'use strict';\n// Vytvořil nastroje/lide.py: diváci. Těla a tváře z dat MakeHuman (CC0), oděv ze simulace látky. c = barva, r = reliéf a zastínění, b = sítě.\n")
        f.write('const LIDE = ' + json.dumps(dict(q=Q, kinds=info), separators=(',', ':')) + ';\n')
        f.write("LIDE.c = '" + webp(C, 84) + "';\nLIDE.r = '" + webp(R, 86) + "';\nLIDE.b = '" + base64.b64encode(b''.join(raw)).decode() + "';\n")
    print('lide.js', os.path.getsize(p) // 1024, 'kB', {e['n']: (e['b'], e['d'], e['vis']) for e in info})


Q = 12000  # dílků na metr

if __name__ == '__main__':
    if KDO == ['slozit']:
        slozit()
    else:
        for k in KDO:
            postava(k.split(':')[0], ':' in k)
