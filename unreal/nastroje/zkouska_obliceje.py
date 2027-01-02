"""Vyzkouší oblicej.py bez Unrealu na volné hlavě z webové hry (MakeHuman, CC0): čtení FBX, značky na tváři, vousy, kapuci i vrstvu na kůži.

py zkouska_obliceje.py SLOZKA   zapíše tam hlava.fbx a nahled.json (síť, vousy a vrstva v zápisu GLSL pro vykreslení v three.js)
KDO=matous vybere jinou z hlav webové hry.
"""
import base64, json, math, os, re, struct, sys, time
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D + "/../Content/Python")
import oblicej as O

HRA = D + "/../../hra/"
t = open(HRA + "js/hlavy.js").read(); H = json.loads(re.search(r"const HLAVY = (\{.*?\});", t).group(1)); b = base64.b64decode(re.search(r"HLAVY\.b = '([^']+)'", t).group(1))
N, T, Q = H["v"], H["t"], H["q"]
ix = struct.unpack(f"<{T * 3}H", b[:T * 6]); uv = struct.unpack(f"<{N * 2}H", b[T * 6:T * 6 + N * 4]); o = T * 6 + N * 4
def sada(i): x = struct.unpack(f"<{N * 3}h", b[o + i * N * 6:o + (i + 1) * N * 6]); return [(x[k] / Q, x[k + 1] / Q, x[k + 2] / Q) for k in range(0, N * 3, 3)]
kdo = os.environ.get("KDO", "hrac"); tvar = sada(H["faces"].index(kdo)); mrk, usta, mrac = (sada(len(H["faces"]) + i) for i in range(3)); ex, ey, ez, er = H["eye"][kdo]; my, ny, cy = H["lm"][kdo]
# do os Unrealu: hlava větší o 4 %, oči ve výšce 177 cm; kulaté oči a řada zubů se dodělají
S, Z0, Y0 = 104, 177.0, 10.5
cm = lambda p: (p[0] * S, -(p[2] - ez) * S + Y0, (p[1] - ey) * S + Z0)
v = [cm(p) for p in tvar]; vnitrek = {i for i in range(N) if uv[i * 2] < 655}
plochy = [[ix[k], ix[k + 1], ix[k + 2]] for k in range(0, T * 3, 3)]; mat = [2 if not set(p) & vnitrek else 0 for p in plochy]
def pridej(body, m):
    i = len(v); v.extend(body); plochy.extend([i + k, i + k + 1, i + k + 2] for k in range(0, len(body) - 2, 3)); mat.extend([m] * (len(body) // 3))
for s in (-1, 1):
    for a in range(16):
        for c in range(8):
            q = lambda i, j: (s * ex * S + er * S * math.sin(math.pi * j / 8) * math.cos(math.pi * i / 8), Y0 + er * S * math.sin(math.pi * j / 8) * math.sin(math.pi * i / 8), Z0 + er * S * math.cos(math.pi * j / 8)); pridej([q(a, c), q(a + 1, c), q(a, c + 1)], 1)
u = cm((0, my, -.082)); pridej([(x, u[1], u[2] + z) for x in (-.8, 0, .8) for z in (-.8, 0, .8)], 0)
# falešný textový FBX, ať se zkouší i čtení
def fbx(cesta, v, plochy, mat, materialy, tvary={}):
    a = lambda x: ",".join(f"{y:.6g}" if isinstance(y, float) else str(y) for y in x)
    with open(cesta, "w") as f:
        g = "Objects:  {\n" + f'\tGeometry: 11, "Geometry::X", "Mesh" {{\n\t\tVertices: *{len(v) * 3} {{\n\t\t\ta: {a([c * e for p in v for c, e in zip(p, (1.0, -1.0, 1.0))])}\n\t\t}} \n'
        g += f'\t\tPolygonVertexIndex: *{len(plochy) * 3} {{\n\t\t\ta: {a([y for p in plochy for y in (p[2], p[1], -p[0] - 1)])}\n\t\t}} \n\t\tLayerElementMaterial: 0 {{\n\t\t\tMaterials: *{len(mat)} {{\n\t\t\t\ta: {a(mat)}\n\t\t\t}} \n\t\t}}\n\t}}\n'
        for i, (jm, d) in enumerate(tvary.items()): z = {k: x for k, x in enumerate(d) if any(abs(c) > 1e-6 for c in x)}; g += f'\tGeometry: {20 + i}, "Geometry::{jm}", "Shape" {{\n\t\tVersion: 100\n\t\tIndexes: *{len(z)} {{\n\t\t\ta: {a(z)}\n\t\t}} \n\t\tVertices: *{len(z) * 3} {{\n\t\t\ta: {a([c * S * e for x in z.values() for c, e in zip((x[0], -x[2], x[1]), (1, -1, 1))])}\n\t\t}} \n\t}}\n'
        for i, m in enumerate(materialy): g += f'\tMaterial: {90 + i}, "Material::{m}", "" {{\n\t}}\n'
        f.write(g + "}\n")
ven = sys.argv[1]; fbx(ven + "/hlava.fbx", v, plochy, mat, ["MI_Knight2_jaw", "MI_Knight2_eyes", "MI_Knight2_face"], {"jawOpen": usta, "eyeBlinkLeft": mrk})
sit = O.nacti_fbx(ven + "/hlava.fbx"); assert max(math.dist(a, c) for a, c in zip(sit["v"], v)) < .001 and sorted(sit["tvary"]) == ["eyeBlinkLeft", "jawOpen"] and len(sit["plochy"]) == len(plochy)
zn = O.znacky(sit); w = O.vysky(zn); print("značky:", {k: tuple(round(c, 2) for c in x) if isinstance(x, tuple) else round(x, 3) for k, x in zn.items()}); print(f"ústa {w[0]:.4f} (má být {my:.4f}), nos {w[1]:.4f} ({ny:.4f}), brada {w[2]:.4f} ({cy:.4f})")
assert abs(w[0] - my) < .004 and abs(w[2] - cy) < .006
# kapuce: válec kolem hlavy s otvorem na obličej
kap = {"v": [], "plochy": []}
for i in range(40):
    for j in range(14):
        f = lambda i, j: (9.6 * math.cos(2 * math.pi * i / 40), 2 + 11.5 * math.sin(2 * math.pi * i / 40), Z0 - 20 + 2.2 * j); q = [f(i, j), f(i + 1, j), f(i + 1, j + 1), f(i, j + 1)]
        if q[0][1] > 7 and q[0][2] > Z0 - 10.5: continue
        k = len(kap["v"]); kap["v"] += q; kap["plochy"].append([k, k + 1, k + 2, k + 3])
t0 = time.time(); zn, vse = O.postav(sit); t1 = time.time(); _, pod = O.postav(sit, kap); print(f"vousy {len(vse) // 3} chloupků za {t1 - t0:.1f} s, s kapucí {len(pod) // 3} za {time.time() - t1:.1f} s"); assert len(vse) // 3 > 8000 and 1500 < len(pod) // 3 < len(vse) // 3
# zpět z os kosti do os postavy: vousy musí sedět na tváři a mířit dopředu
(tx, ty, tz), (qx, qy, qz, qw) = O.KOST
def zpet(p, sm=False): a = O._x((qx, qy, qz), p); c = O._x((qx, qy, qz), [a[k] + qw * p[k] for k in range(3)]); return tuple(p[k] + 2 * c[k] + (0 if sm else (tx, ty, tz)[k]) for k in range(3))
B = [zpet(p) for t in vse for p in t[0]]; print("vousy leží", *(f"{min(p[i] for p in B):.1f} až {max(p[i] for p in B):.1f}" for i in range(3))); assert min(p[1] for p in B) > -3 and zn["brada"] - 6 < min(p[2] for p in B) and max(p[2] for p in B) < Z0 + 4, "vousy nejsou na tváři"
w = [t[2] % 1 for t in vse]; assert .045 < min(w) and max(w) < .96 and max(w) > .8 and zn["celist"] == zn["celist"]
C = zpet(zn["celist"], True); print("brada při otevřených ústech jede o", tuple(round(c, 2) for c in C), "cm"); assert C[2] < -1
barva = O.glsl(); assert "float3" not in barva and "lerp" not in barva
k = .01 / zn["m"]; kus = lambda s: dict(p=[round(c, 5) for t in s for p in t[0] for c in O.do_tvare(zn, zpet(p))], n=[round(c, 3) for t in s for n in t[1] for c in (lambda q: (q[0], q[2], -q[1]))(zpet(n, True))], u=[c for t in s for y in t[3] for c in (round(t[2], 3), y)], c=[round(c * k, 5) for c in (C[0], C[2], -C[1])])
k = .01 / zn["m"]; F = [O.do_tvare(zn, p) for p in v[:N]]; posun = lambda m: [round(c * S * k, 6) for x in m for c in x]
json.dump(dict(p=[round(c, 6) for q in F for c in q], i=list(ix), uv=[x / 65535 for x in uv], m=[posun(mrk), posun(usta), posun(mrac)], vousy=kus(vse), pod=kus(pod), oko=[zn["oci"][0] * k, *O.OCI, zn["r"] * k], V=w, glsl=barva, barvy=O.BARVY, tex=f"tvar_{kdo}"), open(ven + "/nahled.json", "w")); print("v pořádku")
