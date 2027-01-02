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
    if n == "ram": return [("clavicle" + u, j * .7), ("upperarm" + u, j * .3)]     # ramenní plát se při zvednuté ruce nesmí sklopit do přilby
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
    return ven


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
