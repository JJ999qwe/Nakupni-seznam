"""Stromy do pozadí arény: vymodeluje je, v Blenderu (Cycles) nasvítí zvlášť ze šesti stran a uloží.

  python les.py strom <jméno> <složka>   # jeden strom -> <složka>/<jméno>.exr
  python les.py atlas <složka> <hra/tex> # všechny stromy -> les_c.webp, les_a.webp, les_b.webp, na výšku 1024
Potřebuje: bpy, numpy, scipy, OpenEXR, pillow. Nic se nestahuje, tvary i barvy vznikají tady.
Kanály: c = barva a průhlednost, a = světlo zprava, zleva, shora, b = zepředu, zezadu, z oblohy (odmocnina).
"""
import sys, math, os
import numpy as np

H = 1024
# jméno: (výška m, šířka m, šířka v atlasu px, výška v atlasu px)
STROMY = {'smrk': (22, 8.6, 400, H), 'smrk2': (20, 7, 358, H), 'borovice': (19, 10, 539, H), 'dub': (17, 17, 1024, H),
          'lipa': (19, 14, 755, H), 'briza': (17, 8.5, 512, H), 'hloh': (3.4, 3.4, 508, 508), 'liska': (3.8, 3.8, 508, 508)}
MAXL = 1.6  # nejsilnější uložené světlo


# ---------- tvary ----------
def norm(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def kolonizace(rng, trunk, pts, step, di, dk, tropism=(0, 0, .12), limit=260):
    """Větve prorůstají korunou k volným místům (space colonization)."""
    from scipy.spatial import cKDTree
    P = [np.array(p, float) for p in trunk]; par = [-1] + list(range(len(trunk) - 1)); alive = np.ones(len(pts), bool); tr = np.array(tropism)
    for _ in range(limit):
        idx = np.nonzero(alive)[0]
        if not len(idx): break
        A = np.array(P); d, n = cKDTree(A).query(pts[idx]); ok = d < di
        if not ok.any(): break
        dirs = np.zeros_like(A); np.add.at(dirs, n[ok], norm(pts[idx][ok] - A[n[ok]])); grow = np.unique(n[ok]); new = 0
        for g in grow:
            v = dirs[g]; l = np.linalg.norm(v)
            if l < 1e-6: continue
            v = v / l + tr + rng.normal(0, .12, 3); v /= np.linalg.norm(v); P.append(A[g] + v * step); par.append(int(g)); new += 1
        if not new: break
        d, _n = cKDTree(np.array(P[len(A):])).query(pts[idx]); alive[idx[d < dk]] = False
    return np.array(P), np.array(par)


def tloustka(par, tip, e, r0=None):
    n = len(par); r = np.zeros(n); kids = np.bincount(par[1:], minlength=n)
    acc = np.where(kids == 0, tip ** e, 0.)
    for i in range(n - 1, 0, -1): acc[par[i]] += acc[i]
    r = acc ** (1 / e)
    r = r * (r0 / r[0]) ** np.clip(r / r[0], 0, 1) if r0 else r; r[:2] *= [1.35, 1.1]; return r


def trubky(P, par, r, k=6):
    """Kmen a větve: hladká trubka od rodiče k uzlu, pokračování větve navazuje bez mezery."""
    n = len(P); i = np.arange(1, n); a = par[i]; d = np.zeros_like(P); d[1:] = norm(P[i] - P[a]); d[0] = [0, 0, 1]
    w = np.zeros(n); main = np.zeros(n, int)
    for q in i:
        if r[q] > w[par[q]]: w[par[q]] = r[q]; main[par[q]] = q
    on = main[a] == i; av = d.copy(); m = np.nonzero(main)[0]; av[m] = norm(d[m] + d[main[m]])
    def ring(c, dr, rad):
        ref = np.where(np.abs(dr[:, 2:3]) > .6, [[1., 0, 0]], [[0, 0, 1.]]); u = norm(np.cross(dr, ref)); v = np.cross(dr, u); t = np.arange(k) / k * 2 * math.pi
        return c[:, None] + (u[:, None] * np.cos(t)[None, :, None] + v[:, None] * np.sin(t)[None, :, None]) * rad[:, None, None]
    A = ring(P[a], np.where(on[:, None], av[a], d[i]), np.where(on, r[a], np.minimum(r[a], r[i] * 1.35 + .004))); B = ring(P[i], av[i], r[i]); V = np.stack([A, B], 1)
    s0 = np.linalg.norm(V[:, 1] - V[:, 0], axis=2).sum(1); flip = np.linalg.norm(np.roll(V[:, 1], k // 2, 1) - V[:, 0], axis=2).sum(1) < s0; V[flip, 1] = np.roll(V[flip, 1], k // 2, 1)
    q = np.array([[j, (j + 1) % k, k + (j + 1) % k, k + j] for j in range(k)]); F = (q[None] + np.arange(len(i))[:, None, None] * 2 * k).reshape(-1, 4)
    return V.reshape(-1, 3), F


def listy(rng, C, D, size, asp=.62, fold=.35):
    """Lístky: kosočtverec přehnutý podle středu. C = místa, D = směr růstu."""
    n = len(C); D = norm(D); N = rng.normal(0, 1, (n, 3)); N[:, 2] = np.abs(N[:, 2]) + .7; N = norm(N - (N * D).sum(1, keepdims=True) * D); S = np.cross(D, N); s = size * rng.uniform(.7, 1.25, (n, 1))
    V = np.stack([C, C + D * s * .5 + S * s * asp * .5 + N * s * fold * .3, C + D * s, C + D * s * .5 - S * s * asp * .5 + N * s * fold * .3], 1).reshape(-1, 3)
    return V, np.arange(n * 4).reshape(n, 4)


def koule(rng, n, blobs):
    """Body uvnitř koruny složené z elipsoidů (x, y, z, rx, ry, rz); hustší u povrchu."""
    out = []; vol = np.array([b[3] * b[4] * b[5] for b in blobs]); vol = vol / vol.sum()
    for b, w in zip(blobs, vol):
        m = max(8, int(n * w)); v = norm(rng.normal(0, 1, (m, 3))) * rng.uniform(.25, 1, (m, 1)) ** .4; out.append(v * b[3:6] + b[:3])
    return np.concatenate(out)


def listnac(rng, h, crown, tip, leaf, per, step=.42, trunk_h=3, lean=.0, r0=.35, e=2.35, npts=2600, droop=0., spread=.46, start=.05):
    tz = np.arange(0, trunk_h + .01, step); wob = np.cumsum(rng.normal(0, .03, (len(tz), 2)), 0); trunk = np.c_[wob[:, 0] + lean * tz, wob[:, 1], tz]
    pts = koule(rng, npts, crown); P, par = kolonizace(rng, trunk, pts, step, 3.6, step * 1.5, (0, 0, .02 - droop)); r = tloustka(par, tip, e, r0)
    V, F = trubky(P, par, r); thin = np.nonzero((r < start) & (np.arange(len(P)) > len(trunk)))[0]
    i = np.repeat(thin, per); d = P[i] - P[par[i]]; t = rng.uniform(0, 1, (len(i), 1)); out = norm(P[i] - np.array([0, 0, h * .45])); C = P[par[i]] + d * t + norm(rng.normal(0, 1, (len(i), 3))) * rng.uniform(0, 1.9, (len(i), 1)) ** .8 * spread * [1, 1, .7]
    if droop: k = rng.uniform(0, 1, len(i)) ** 1.5; C[:, 2] -= k * droop * 5; C[:, :2] += out[:, :2] * .12
    C = C[C[:, 2] > .15]; D = rng.normal(0, .8, C.shape) + norm(C - np.array([0, 0, h * .4])) * .7; D[:, 2] -= .35 + droop * 2
    return (V, F), listy(rng, C, D, leaf)


def smrk(rng, h, w, dens=1., stary=0.):
    zs = np.arange(0, h, .5); wob = np.cumsum(rng.normal(0, .012, (len(zs), 2)), 0); P = [np.r_[wob[i], z] for i, z in enumerate(zs)]; par = [-1] + list(range(len(zs) - 1)); r = [max(.012, .27 * (1 - z / h) ** .9) for z in zs]
    C, D, G = [], [], []; z = h * (.05 + .1 * stary); prof = rng.uniform(.78, 1.12, 64)
    while z < h - .5:
        k = z / h; L0 = w / 2 * (1 - k) ** .86 * 1.08 * (.72 + .28 * min(1, k * 7)); n = 8 + int(rng.random() * 3); a0 = rng.uniform(0, 6.283)
        for j in range(n):
            a = a0 + j / n * 6.283 + rng.normal(0, .16); L = L0 * rng.uniform(.68, 1.1) * prof[int(a / 6.283 * 9 + z * 1.7) % 64]
            if rng.random() < .06 + stary * .16 and k < .75: L *= rng.uniform(.2, .55)
            if L < .12: continue
            ax = np.array([math.cos(a), math.sin(a), 0]); sx = np.array([-ax[1], ax[0], 0]); m = max(2, int(L / .3)); vel = .5 + .5 * min(1, L / 1.4); base = np.array([np.interp(z, zs, wob[:, 0]), np.interp(z, zs, wob[:, 1]), z]); dr = .62 * (1 - k) - .1; last = int(z / .5) if int(z / .5) < len(zs) else len(zs) - 1
            for q in range(1, m + 1):
                t = q / m; p = base + ax * L * t + np.array([0, 0, L * (.42 * k * t - dr * t * t * .8 + .38 * max(dr, .12) * t ** 4)]); P.append(p); par.append(last); last = len(P) - 1; r.append(.034 * (1 - t) * (L / 4 + .4) + .006)
                side = L * .34 * math.sin(min(1, t * 1.15 + .12) * 3.0) + .1 * (1 - k)
                cnt = 1 + int(min(3, L * 2.))
                for sgn in (-1, 1):
                    for _ in range(cnt):
                        l = side * rng.uniform(.5, 1.1); o = p + ax * rng.uniform(-.2, .2) * L / m * 1.6; dv = sx * sgn * .82 + ax * .55; m2 = max(1, int(l / .05)); hang = rng.uniform(.35, 1.05) * (1 - k * .75)
                        for y in range(m2):
                            u = (y + rng.random()) / m2; c = o + dv * l * u + np.array([0, 0, -hang * l * u * u]); C.append(c); D.append(dv + np.array([0, 0, -hang * 1.7 * u]) + rng.normal(0, .32, 3)); G.append(vel)
                for _ in range(2): C.append(p + rng.normal(0, .05, 3)); D.append(ax + rng.normal(0, .5, 3)); G.append(vel)
        z += h * .0215 * rng.uniform(.75, 1.3) * (1 - .5 * k)
    for _ in range(55): z = h - 1.7 * rng.random() ** .7; C.append(np.array([0, 0, z]) + np.r_[wob[-1], 0]); D.append(np.r_[rng.normal(0, .15 + .55 * (h - z), 2), 1.]); G.append(.6)
    C, D = np.array(C), np.array(D); V, F = trubky(np.array(P), np.array(par), np.array(r), 6); return (V, F), listy(rng, C, D, .19 * np.array(G)[:, None], .2, .1)


def borovice(rng, h, w):
    c = [(0, 0, h * .8, 2.4, 2.4, 1.5), (1.4, .4, h * .89, 1.9, 1.9, 1.2), (-1.7, -.5, h * .75, 2.1, 1.9, 1.), (2.5, -.8, h * .7, 1.7, 1.7, .8), (-2.6, .9, h * .63, 1.5, 1.4, .65), (.3, 0, h * .93, 1.5, 1.5, .9), (1.6, 1.5, h * .58, 1.2, 1.2, .5)]
    tz = np.arange(0, h * .82, .4); wob = np.cumsum(rng.normal(0, .02, (len(tz), 2)), 0); trunk = np.c_[wob, tz]; pts = koule(rng, 1500, c); P, par = kolonizace(rng, trunk, pts, .36, 3.4, .62, (0, 0, .06)); r = tloustka(par, .012, 2.3, .26)
    V, F = trubky(P, par, r); thin = np.nonzero((r < .03) & (np.arange(len(P)) > len(trunk)))[0]; i = np.repeat(thin, 130); d = norm(P[i] - P[par[i]]); C = P[i] + rng.normal(0, .15, (len(i), 3)); return (V, F), listy(rng, C, d * .7 + rng.normal(0, .8, C.shape) + [0, 0, .5], .2, .16, .1)


def tvar(jm):
    rng = np.random.default_rng(sum(map(ord, jm)) * 7 + 5); h, w = STROMY[jm][:2]; B = lambda n, c, rr, s, fl=.75: [(c[0] + math.cos(a) * rr * u, c[1] + math.sin(a) * rr * u, c[2] + z, s * q, s * q, s * q * fl) for a, u, z, q in zip(rng.uniform(0, 6.283, n), rng.uniform(.75, 1.1, n), rng.uniform(-1, 1, n) * c[3], rng.uniform(.75, 1.2, n))]
    if jm == 'smrk': g = smrk(rng, h - .3, w - .4)
    elif jm == 'smrk2': g = smrk(rng, h - .3, w - .3, 1., .7)
    elif jm == 'borovice': g = borovice(rng, h - .4, w)
    elif jm == 'dub': g = listnac(rng, h, [(0, 0, 9.2, 4.6, 4.6, 4.6)] + B(15, (0, 0, 7.4, 3.4), 5.6, 2.2) + B(6, (0, 0, 13.4, .9), 2.9, 2.), .011, .135, 150, .45, 2.4, .04, .52, 2.3, 7600, 0, .46)
    elif jm == 'lipa': g = listnac(rng, h, [(0, 0, 9.6, 3.9, 3.9, 6.6)] + B(14, (0, 0, 7.6, 4.6), 4.3, 2.0, .95) + B(5, (0, 0, 15.6, .9), 1.8, 1.7, 1.), .01, .13, 170, .45, 2, 0, .42, 2.35, 7600)
    elif jm == 'briza': g = listnac(rng, h, [(0, 0, 10, 1.7, 1.7, 5.6)] + B(11, (0, 0, 8.3, 3.6), 2.2, 1.25, 1.3) + B(3, (.2, 0, 14.4, .8), .8, 1.1, 1.2), .008, .1, 190, .4, 4, .015, .17, 2.3, 4200, .16, .4)
    elif jm == 'hloh': g = listnac(rng, h, [(0, 0, 1.8, 1.05, 1.05, 1.15)] + B(8, (0, 0, 1.4, .7), .85, .55, .9), .006, .065, 130, .16, .3, .02, .06, 2.4, 3400, 0, .13, .04)
    else: g = listnac(rng, h, [(0, 0, 1.6, 1.0, 1.0, 1.2)] + B(11, (0, 0, 1.5, 1.1), 1.0, .55, 1.4), .006, .085, 110, .17, .2, 0, .05, 2.4, 3400, 0, .14, .04)
    return g


BARVY = {'smrk': ((.05, .088, .036), (.08, .12, .042), (.11, .085, .066)), 'smrk2': ((.058, .09, .04), (.1, .118, .046), (.13, .1, .08)), 'borovice': ((.055, .092, .05), (.095, .118, .05), (.17, .105, .065)),
         'dub': ((.085, .125, .026), (.15, .15, .035), (.115, .095, .075)), 'lipa': ((.105, .16, .036), (.17, .185, .045), (.13, .11, .09)), 'briza': ((.155, .185, .046), (.3, .245, .05), (.52, .5, .46)),
         'hloh': ((.1, .14, .036), (.2, .15, .04), (.12, .1, .08)), 'liska': ((.13, .175, .045), (.23, .21, .055), (.14, .11, .08))}


# ---------- Blender ----------
SVETLA = {'r': (1, 0, 0), 'l': (-1, 0, 0), 't': (0, 0, 1), 'f': (0, -1, 0), 'b': (0, 1, 0)}  # odkud svítí; kamera je v -y


def scena(w, h, px, py, D, eye, spp):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'; S.cycles.samples = spp; S.cycles.use_denoising = False; S.cycles.use_adaptive_sampling = False
    S.cycles.max_bounces = 4; S.cycles.diffuse_bounces = 3; S.cycles.transmission_bounces = 3; S.render.film_transparent = True; S.render.resolution_x = px; S.render.resolution_y = py; S.view_settings.view_transform = 'Raw'; S.cycles.pixel_filter_type = 'BLACKMAN_HARRIS'
    L = S.view_layers[0]; W = bpy.data.worlds.new('w'); S.world = W; W.use_nodes = True; bg = W.node_tree.nodes.get('Background') or W.node_tree.nodes.new('ShaderNodeBackground'); bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = 1
    for n in [*SVETLA, 's']: L.lightgroups.add(name=n)
    W.lightgroup = 's'; a = L.aovs.add(); a.name = 'barva'; a.type = 'COLOR'
    from mathutils import Vector
    for n, d in SVETLA.items():
        l = bpy.data.lights.new(n, 'SUN'); l.energy = math.pi; l.angle = .2; o = bpy.data.objects.new(n, l); o.rotation_euler = Vector(d).to_track_quat('Z', 'Y').to_euler(); o.lightgroup = n; S.collection.objects.link(o)
    c = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', c); S.collection.objects.link(co); S.camera = co; co.location = (0, -D, eye); co.rotation_euler = (math.pi / 2, 0, 0); m = max(w, h); c.sensor_fit = 'HORIZONTAL' if w >= h else 'VERTICAL'; c.sensor_width = c.sensor_height = 36; c.lens = 36 * D / m; c.shift_y = (h / 2 - eye) / m; c.clip_end = 5000
    return bpy, S


def mesh(bpy, name, V, F, mat, col=None, smooth=False):
    m = bpy.data.meshes.new(name); m.vertices.add(len(V)); m.vertices.foreach_set('co', np.asarray(V, np.float32).ravel()); k = F.shape[1]; m.loops.add(F.size); m.loops.foreach_set('vertex_index', F.ravel().astype(np.int32)); m.polygons.add(len(F)); m.polygons.foreach_set('loop_start', np.arange(0, F.size, k, dtype=np.int32)); m.update(calc_edges=True)
    if smooth: m.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    if col is not None: a = m.color_attributes.new('col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[col, np.ones(len(col))].astype(np.float32).ravel())
    m.materials.append(mat); o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o); return o


def material(bpy, name, transl=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; N, K = t.nodes, t.links; N.clear(); a = N.new('ShaderNodeAttribute'); a.attribute_name = 'col'; o = N.new('ShaderNodeOutputMaterial'); d = N.new('ShaderNodeBsdfDiffuse'); K.new(a.outputs['Color'], d.inputs['Color']); s = d.outputs[0]
    if transl: q = N.new('ShaderNodeBsdfTranslucent'); K.new(a.outputs['Color'], q.inputs['Color']); x = N.new('ShaderNodeMixShader'); x.inputs[0].default_value = transl; K.new(d.outputs[0], x.inputs[1]); K.new(q.outputs[0], x.inputs[2]); s = x.outputs[0]
    K.new(s, o.inputs['Surface']); v = N.new('ShaderNodeOutputAOV'); v.aov_name = 'barva'; K.new(a.outputs['Color'], v.inputs['Color']); return m


def uloz(S, path):
    s = S.render.image_settings
    if hasattr(s, 'media_type'): s.media_type = 'MULTI_LAYER_IMAGE'
    s.file_format = 'OPEN_EXR_MULTILAYER'; s.color_depth = '16'; S.render.filepath = path; import bpy; bpy.ops.render.render(write_still=True)


def strom(jm, out, spp=48):
    h, w, px, py = STROMY[jm]; (V, F), (LV, LF) = tvar(jm); print(jm, 'větve', len(F), 'listy', len(LF), 'rozměr', V.min(0).round(1), LV.max(0).round(1), LV.min(0).round(1), flush=True)
    bpy, S = scena(w, h, px, py, 48 if h > 5 else 30, 1.7, spp); rng = np.random.default_rng(3); g, g2, bark = map(np.array, BARVY[jm]); n = len(LF); C = LV[::4]
    k = np.clip(rng.beta(1.2, 3.2, n) + .22 * np.sin(C[:, 0] * 1.1 + C[:, 2] * .8) + (.15 if jm == 'briza' else 0), 0, 1)[:, None]; col = (g * (1 - k) + g2 * k) * rng.uniform(.8, 1.2, (n, 1)); mesh(bpy, 'l', LV, LF, material(bpy, 'l', .22 if 'smrk' in jm or jm == 'borovice' else .42), np.repeat(col, 4, 0))
    nz = np.sin(V[:, 2] * 9 + V[:, 0] * 31) * .5 + .5; bc = bark * (.7 + .5 * nz[:, None])
    if jm == 'briza': bc = np.where((np.sin(V[:, 2] * 13 + 2 * np.sin(V[:, 2] * 3.7)) > .72)[:, None] | (np.hypot(V[:, 0], V[:, 1]) > .9)[:, None], bark * .16, bc)
    if jm == 'borovice': bc = np.where((V[:, 2] < h * .4)[:, None], np.array([.13, .1, .08]) * (.6 + .6 * nz[:, None]), bc)
    mesh(bpy, 'v', V, F, material(bpy, 'v'), bc); gm = mesh(bpy, 'zem', np.array([[-60, -60, 0], [60, -60, 0], [60, 60, 0], [-60, 60, 0.]]), np.array([[0, 1, 2, 3]]), material(bpy, 'z'), np.full((4, 3), .1)); gm.visible_camera = False
    uloz(S, os.path.join(out, jm + '.exr'))


# ---------- skládání ----------
def nacti(path):
    import OpenEXR
    f = OpenEXR.File(path, separate_channels=True); C = {k: v.pixels for q in f.parts for k, v in q.channels.items()}; pre = next(k for k in C if k.endswith('Combined.A'))[:-len('Combined.A')]; g = lambda n, cs='RGB': np.stack([C[f'{pre}{n}.{c}'] for c in cs], -1).astype(np.float32); return g, C[pre + 'Combined.A'].astype(np.float32)


def rozliti(c, a, n=24):
    """Barva se rozlije i pod průhledná místa, ať okraje nesvítí."""
    c = c.copy(); w = (a > .02).astype(np.float32)
    for _ in range(n):
        s = sum(np.roll(c * w[..., None], q, ax) for ax in (0, 1) for q in (-1, 1)); k = sum(np.roll(w, q, ax) for ax in (0, 1) for q in (-1, 1)); m = (w == 0) & (k > 0); c[m] = s[m] / k[m][:, None]; w[m] = 1
    if (w == 0).any() and (w > 0).any(): c[w == 0] = c[w > 0].mean(0)
    return c


def kanaly(path):
    g, a = nacti(path); lum = lambda x: x @ np.array([.21, .72, .07], np.float32); A = np.maximum(a, 1e-3)[..., None]; alb = g('barva') / A; la = np.maximum(lum(g('barva')), 1e-5); L = np.stack([lum(g('Combined_' + n)) / la for n in 'rltfbs'], -1); L[a < .02] = 0
    return rozliti(alb, a), rozliti(np.clip(L, 0, MAXL), a), a


srgb = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055)
b8 = lambda x: (np.clip(x, 0, 1) * 255 + .5).astype(np.uint8)


def pis(base, alb, L, a, scale=1., qc=82, ql=78):
    from PIL import Image
    ims = {'c': Image.fromarray(np.dstack([b8(srgb(alb)), b8(a)])), 'a': Image.fromarray(b8(np.sqrt(L[..., :3] / MAXL))), 'b': Image.fromarray(b8(np.sqrt(L[..., 3:] / MAXL)))}
    for k, im in ims.items():
        if scale != 1: im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
        im.save(f'{base}_{k}.webp', quality=qc if k == 'c' else ql, method=6, **({'exact': True, 'alpha_quality': 80} if k == 'c' else {})); print(os.path.getsize(f'{base}_{k}.webp') // 1024, 'kB', im.size, k)


def atlas(src, out):
    W = 4096; alb, L, a = np.zeros((H, W, 3), np.float32), np.zeros((H, W, 6), np.float32), np.zeros((H, W), np.float32); x = 0; R = {}
    for jm, (h, w, px, py) in STROMY.items():
        c, l, q = kanaly(os.path.join(src, jm + '.exr')); X, Y = (x - STROMY['hloh'][2], H - py) if jm == 'liska' else (x, 0 if py < H else 0); s = np.s_[Y:Y + py, X:X + px]; alb[s], L[s], a[s] = c, l, q; R[jm] = [X / W, 1 - (Y + py) / H, px / W, py / H, w, h]; x = max(x, X + px)
    a[:, 0] = a[:, -1] = 0; print(R); pis(os.path.join(out, 'les'), alb, L, a); pis(os.path.join(out, 'les1'), alb, L, a, .5, 74, 68)  # 1 = menší pro telefon


if __name__ == '__main__':
    if sys.argv[1] == 'strom': strom(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 48)
    elif sys.argv[1] == 'atlas': atlas(sys.argv[2], sys.argv[3])
