"""Obličej rytířů: vousy vyrostlé z povrchu hlavy a průsvitná vrstva se strništěm, jizvou, špínou, potem a krví.

V editoru: import oblicej; oblicej.main(). Hlavu si vyveze z balíku Knight 2 do Saved/Claude (z projektu nic neodchází),
najde na ní oči, nos, ústa a bradu a podle nich vyrobí /Game/Klani/Rytir/SM_Vousy_* a MI_Tvar_*. Výrazy řídí souboj_logika.py.

Souřadnice tváře (tx, ty, tz) jsou v metrech: x do strany, y nahoru, předek je -z, oči leží v (±.03, .0054, -.0738).
Na skutečnou hlavu se přepočítají podle vzdálenosti očí od brady, takže tvary vousů i vrstvy sedí na každé hlavě.
"""
import math
import os
import random
import re

SLOZKA = "/Game/Klani/Rytir"
DILY = "/Game/Knight2/Mesh/Parts/SK_"
HLAVY = ("Head", "Head_2")
OCI = (.0054, -.0738)                                   # výška a hloubka středu očí v souřadnicích tváře
OCI_BRADA = .0989                                       # vzdálenost očí od nejpřednějšího místa brady tamtéž
KOST = ((0.0, .150, 173.645), (.00002, -.70711, .00002, .70711))     # kost head v klidové póze (poloha, kvaternion), viz nastroje/klid.csv
VOUSY = dict(pocet=9500, delka=.0085, sirka=.00036)      # krátké zastřižené vousy, metry


def ss(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- čtení hlavy z textového FBX
def nacti_fbx(cesta):
    """Síť a tvary obličeje z textového FBX; body převede zpět do os Unrealu (předek +y, nahoru +z, cm)."""
    with open(cesta, encoding="utf-8", errors="replace") as f:
        t = f.read()
    casti = [(m.start(), m.group(1), m.group(2)) for m in re.finditer(r'\n\tGeometry: \d+, "(?:Geometry::)?([^"]*)", "(Mesh|Shape)"', t)]
    pole = lambda usek, jm, typ: [typ(x) for x in re.search(r"\b" + jm + r": \*\d+ \{\s*a: ([^}]*)\}", usek).group(1).replace("\n", "").split(",") if x.strip()]
    sit = {"tvary": {}}
    for i, (od, jm, druh) in enumerate(casti):
        usek = t[od:casti[i + 1][0] if i + 1 < len(casti) else len(t)]
        v = pole(usek, "Vertices", float)
        v = [(v[k], -v[k + 1], v[k + 2]) for k in range(0, len(v), 3)]
        if druh == "Shape":
            sit["tvary"][jm] = dict(zip(pole(usek, "Indexes", int), v))
            continue
        plochy, p = [], []
        for x in pole(usek, "PolygonVertexIndex", int):
            p.append(x if x >= 0 else -x - 1)
            if x < 0:
                plochy.append(p[::-1])                                              # zrcadlení osy y obrací i pořadí bodů
                p = []
        m = re.search(r"\bMaterials: \*\d+", usek)
        mat = pole(usek, "Materials", int) if m else [0]
        sit.update(v=v, plochy=plochy, mat=mat * len(plochy) if len(mat) == 1 else mat)
    sit["materialy"] = re.findall(r'\n\tMaterial: \d+, "(?:Material::)?([^"]*)"', t)
    return sit


def cast(sit, slovo):
    """čísla ploch, jejichž materiál má v názvu dané slovo"""
    druhy = {i for i, m in enumerate(sit["materialy"]) if slovo in m.lower()}
    return [p for p, m in zip(sit["plochy"], sit["mat"]) if m in druhy]


def znacky(sit):
    """Oči, nos, ústa a brada: oči a zuby mají vlastní materiál, nos a brada se najdou na obrysu tváře z profilu."""
    v = sit["v"]
    oci = {i for p in cast(sit, "eyes") for i in p}
    leve, prave = [v[i] for i in oci if v[i][0] > 0], [v[i] for i in oci if v[i][0] < 0]
    stred = lambda b, o: (min(p[o] for p in b) + max(p[o] for p in b)) / 2
    ox, oy, oz = (stred(leve, 0) - stred(prave, 0)) / 2, (stred(leve, 1) + stred(prave, 1)) / 2, (stred(leve, 2) + stred(prave, 2)) / 2
    r = (max(p[2] for p in leve) - min(p[2] for p in leve)) / 2
    usta = [v[i] for i in {i for p in cast(sit, "jaw") for i in p}]
    kraj = max(p[1] for p in usta)
    zuby = sorted(p[2] for p in usta if p[1] > kraj - 1.0 and abs(p[0]) < 1.0)
    my = (zuby[0] + zuby[-1]) / 2
    tvar = [v[i] for i in {i for p in cast(sit, "face") for i in p}]
    # obrys: v každé výšce nejpřednější bod poblíž středu, po 2 mm
    obrys = {}
    for x, y, z in tvar:
        if abs(x) < .45 and y > oy:
            k = round(z / .2)
            obrys[k] = max(obrys.get(k, -99.0), y)
    f = lambda z: max([obrys.get(round(z / .2) + d, -99.0) for d in (-1, 0, 1)])
    vysky = lambda od, do: [od - .1 * i for i in range(int((od - do) / .1))]
    stredni = lambda vy: (lambda n: sum(n) / len(n))([z for z in vy if f(z) > max(map(f, vy)) - .03])   # prostředek nejpřednějšího místa
    nos = stredni(vysky(oz - 1.5, my + 1.5))                                          # špička nosu
    brada = stredni(vysky(my - 2.2, my - 5.5))
    zn = dict(oci=(ox, oy, oz), r=r, nos=nos, usta=my, brada=brada, m=(oz - brada) / 100 / OCI_BRADA)
    for co, h, a, b in (("oči od sebe", ox, 2.6, 3.7), ("oči k ústům", oz - my, 5.0, 9.0), ("oči k bradě", oz - brada, 8.0, 13.0), ("nos k ústům", nos - my, 1.8, 5.0)):
        if not a < h < b:
            raise RuntimeError(f"obličej nesedí: {co} {h:.2f} cm, značky {zn}")
    return zn


def do_tvare(zn, p):
    k = .01 / zn["m"]
    return p[0] * k, (p[2] - zn["oci"][2]) * k + OCI[0], -(p[1] - zn["oci"][1]) * k + OCI[1]


def z_tvare(zn, p):
    k = 100 * zn["m"]
    return p[0] * k, -(p[2] - OCI[1]) * k + zn["oci"][1], (p[1] - OCI[0]) * k + zn["oci"][2]


def vysky(zn):
    """výška úst, špičky nosu a brady v souřadnicích tváře"""
    return tuple(do_tvare(zn, (0, 0, zn[k]))[1] for k in ("usta", "nos", "brada"))


# ---------------------------------------------------------------- vousy
def hustota(a, y, z, my, ny, cy):
    """Kde vousy rostou (0 až 1): čelist a tváře, knír, koutky a bradka pod rtem. a = vzdálenost od středu tváře."""
    if z > .035:
        return 0.0
    h = my - cy
    kraj = my + .006 + .052 * ss(.03, .074, a)
    celist = ss(kraj + .004, kraj - .009, y) * (1 - ss(.028, .022, a) * ss(my - h * .42, my - h * .3, y)) * ss(cy - .040, cy - .018, y)
    knir = ss(ny - .0125, ny - .015, y) * ss(my + .0025, my + .005, y) * ss(.036, .028, a)
    koutky = ss(.021, .026, a) * ss(.04, .033, a) * ss(my + .012, my, y) * ss(my - h, my - h * .5, y)
    ret = ss(.008, .004, a) * ss(my - h * .33, my - h * .4, y) * ss(my - h * .8, my - h * .6, y)
    return max(celist, knir, koutky, ret)


def _x(a, b):
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


def _n(v):
    d = math.sqrt(sum(x * x for x in v)) or 1.0
    return tuple(x / d for x in v)


def vousy(body, troj, my, ny, cy, zakryt=None, pocet=9500, delka=.0085, sirka=.00036, seed=7, celist=None):
    """Chloupky jako zužující se pásky. Vrací [(tři body, tři normály, odstín chloupku, výšky 0 až 1)].

    Celá část odstínu je jeden z osmi tónů, zbytek říká, jak moc chloupek jede s čelistí (celist = 0 až 1 pro každý bod hlavy).
    body a troj jsou v souřadnicích tváře, zakryt = trojúhelníky kapuce; pod ní vousy nerostou, aby jí neprolézaly.
    """
    R = random.Random(seed)
    norm = [[0.0, 0.0, 0.0] for _ in body]
    for t in troj:
        a, b, c = (body[i] for i in t)
        n = _x([b[k] - a[k] for k in range(3)], [c[k] - a[k] for k in range(3)])
        for i in t:
            for k in range(3):
                norm[i][k] += n[k]
    norm = [_n(n) for n in norm]
    vyber, vahy, soucet = [], [], 0.0
    for t in troj:
        P = [body[i] for i in t]
        s = [sum(p[k] for p in P) / 3 for k in range(3)]
        h = max([hustota(abs(s[0]), s[1], s[2], my, ny, cy)] + [.9 * hustota(abs(p[0]), p[1], p[2], my, ny, cy) for p in P])
        if h < .02:
            continue
        n = _x([P[1][k] - P[0][k] for k in range(3)], [P[2][k] - P[0][k] for k in range(3)])
        soucet += math.sqrt(sum(x * x for x in n))
        vyber.append(t)
        vahy.append(soucet)
    kryt = _mrizka(zakryt) if zakryt else None
    ven, hotovo = [], 0
    for _ in range(pocet * 8):
        if hotovo >= pocet or not vyber:
            break
        w, lo, hi = R.random() * soucet, 0, len(vahy) - 1
        while lo < hi:
            m = (lo + hi) // 2
            if vahy[m] < w:
                lo = m + 1
            else:
                hi = m
        a, b = R.random(), R.random()
        if a + b > 1:
            a, b = 1 - a, 1 - b
        t, vahy_t = vyber[lo], (1 - a - b, a, b)
        P = [sum(body[i][k] * w for i, w in zip(t, vahy_t)) for k in range(3)]
        N = _n([sum(norm[i][k] * w for i, w in zip(t, vahy_t)) for k in range(3)])
        if R.random() > hustota(abs(P[0]), P[1], P[2], my, ny, cy):
            continue
        if P[2] < -.07 and abs(P[0]) < .02 and N[2] > .2:                          # vnitřek rtů
            continue
        hotovo += 1
        nahore = P[1] > my + .003 and abs(P[0]) < .036
        s = 1 if P[0] > 0 else -1
        d = [s * (.5 + abs(P[0]) * 22), -.75, -.1] if nahore else [-P[0] * 4, -1.0, .1 + (-.35 if P[2] > -.04 else 0)]
        d = _n(d)
        q = sum(d[k] * N[k] for k in range(3))
        d = _n([d[k] - N[k] * q * .82 + (R.random() - .5) * .42 for k in range(3)])
        L = delka * (.75 if nahore else .5 + .6 * ss(my, cy, P[1])) * R.uniform(.65, 1.35)
        S = _n(_x(d, N))
        ohyb, w = (R.random() - .5) * .35, sirka * R.uniform(.75, 1.25)
        bod = lambda t, e, k: tuple(P[i] - N[i] * .0006 + d[i] * L * t + N[i] * L * (.4 * t - .24 * t * t) + S[i] * (ohyb * L * t * t + w * e * k) for i in range(3))
        B = [bod(0, 1, 1), bod(0, -1, 1), bod(.5, 1, .8), bod(.5, -1, .8), bod(1, 0, 0)]
        if kryt and (kryt(P, N) or kryt(B[4], N)):
            continue
        M = [_n([N[k] + S[k] * .5 * e for k in range(3)]) for e in (1, -1, 1, -1, 0)]
        odstin = R.randrange(8) + .05 + .9 * (sum(celist[i] * w for i, w in zip(t, vahy_t)) if celist else 0.0)
        for d in ((0, 2, 1), (1, 2, 3), (2, 4, 3)):
            ven.append(([B[i] for i in d], [M[i] for i in d], odstin, [(0, 0, .5, .5, 1)[i] for i in d]))
    return ven


def _mrizka(troj, dosah=.07):
    """Vrátí funkci, která řekne, jestli paprsek z bodu ven narazí do látky (bod je pod ní), nebo je bod na 2 mm od ní."""
    data = [(a, [b[k] - a[k] for k in range(3)], [c[k] - a[k] for k in range(3)], [sum(p[k] for p in (a, b, c)) / 3 for k in range(3)]) for a, b, c in troj]
    data = [d + (max(math.dist(d[3], p) for p in (d[0], [d[0][k] + d[1][k] for k in range(3)], [d[0][k] + d[2][k] for k in range(3)])),) for d in data]

    def pod(p, n):
        for a, u, v, s, r in data:
            w = [s[k] - p[k] for k in range(3)]
            t = w[0] * n[0] + w[1] * n[1] + w[2] * n[2]
            if t < -r - .002 or t > dosah or w[0] * w[0] + w[1] * w[1] + w[2] * w[2] - t * t > (r + .002) ** 2:
                continue
            h = _x(n, v)
            d = u[0] * h[0] + u[1] * h[1] + u[2] * h[2]
            if abs(d) < 1e-14:
                continue
            q = [p[k] - a[k] for k in range(3)]
            i = (q[0] * h[0] + q[1] * h[1] + q[2] * h[2]) / d
            j = _x(q, u)
            k = (n[0] * j[0] + n[1] * j[1] + n[2] * j[2]) / d
            if i > -.05 and k > -.05 and i + k < 1.05 and -.002 < (v[0] * j[0] + v[1] * j[1] + v[2] * j[2]) / d < dosah:
                return True
        return False
    return pod


def ke_kosti(p, smer=False):
    """Bod nebo směr z os postavy do os kosti head, na které vousy visí."""
    (tx, ty, tz), (x, y, z, w) = KOST
    v = p if smer else (p[0] - tx, p[1] - ty, p[2] - tz)
    q = (-x, -y, -z)
    a = _x(q, v)
    b = _x(q, [a[k] + w * v[k] for k in range(3)])
    return tuple(v[k] + 2 * b[k] for k in range(3))


# ---------------------------------------------------------------- vrstva na kůži: zápis společný pro Unreal (HLSL) i zkoušku v prohlížeči (GLSL)
VRSTVA = """
float ss(float a, float b, float x) { float t = clamp((x - a) / (b - a), 0.0, 1.0); return t * t * (3.0 - 2.0 * t); }
float nah(float3 q) { q = frac(q * 0.3183099 + float3(0.71, 0.113, 0.419)); q = q * 17.0; return frac(q.x * q.y * q.z * (q.x + q.y + q.z)); }
float sum(float3 q) { float3 i = floor(q); float3 f = q - i; f = f * f * (3.0 - 2.0 * f);
  return lerp(lerp(lerp(nah(i), nah(i + float3(1.0, 0.0, 0.0)), f.x), lerp(nah(i + float3(0.0, 1.0, 0.0)), nah(i + float3(1.0, 1.0, 0.0)), f.x), f.y),
              lerp(lerp(nah(i + float3(0.0, 0.0, 1.0)), nah(i + float3(1.0, 0.0, 1.0)), f.x), lerp(nah(i + float3(0.0, 1.0, 1.0)), nah(i + float3(1.0, 1.0, 1.0)), f.x), f.y), f.z); }
float mrak(float3 q) { return sum(q) * 0.5 + sum(q * 2.03 + 7.1) * 0.27 + sum(q * 4.1 + 3.7) * 0.15 + sum(q * 8.3 + 1.3) * 0.08; }
float usek(float2 p, float2 a, float2 b) { float2 d = b - a; float t = clamp(dot(p - a, d) / dot(d, d), 0.0, 1.0); return length(p - a - d * t); }
float hust(float a, float y, float z, float3 V) { float my = V.x; float ny = V.y; float h = V.x - V.z; float kraj = my + 0.006 + 0.052 * ss(0.03, 0.074, a);
  float j = ss(kraj + 0.005, kraj - 0.010, y) * (1.0 - ss(0.028, 0.022, a) * ss(my - h * 0.42, my - h * 0.3, y)) * ss(V.z - 0.045, V.z - 0.012, y);
  float k = ss(ny - 0.0125, ny - 0.015, y) * ss(my + 0.0025, my + 0.005, y) * ss(0.036, 0.028, a);
  float o = ss(0.021, 0.026, a) * ss(0.04, 0.033, a) * ss(my + 0.012, my, y) * ss(my - h, my - h * 0.5, y);
  float r = ss(0.008, 0.004, a) * ss(my - h * 0.33, my - h * 0.4, y) * ss(my - h * 0.8, my - h * 0.6, y);
  return max(max(j, k), max(o, r)) * ss(0.04, 0.02, z); }
float4 pres(float4 dole, float3 barva, float kryti) { float a = kryti + dole.w * (1.0 - kryti); return float4(lerp(dole.xyz, barva, kryti / max(a, 0.0001)), a); }
float2 zdroj(float3 p, float3 V, float krev) {
  float3 q = float3(p.x, p.y, 0.0); float vl = sum(q * 170.0) - 0.5;
  float dl = 0.033 - 0.150 * ss(0.12, 0.95, krev);
  float cx = 0.035 + 0.0135 * ss(0.031, 0.010, p.y) - 0.008 * ss(-0.035, -0.075, p.y) + 0.0035 * vl;
  float s = ss(0.0030, 0.0012, abs(p.x - cx) - 0.0014 * sum(q * 260.0)) * ss(0.0345, 0.0315, p.y) * ss(dl - 0.002, dl + 0.003, p.y);
  float cx2 = 0.029 + 0.018 * ss(0.028, 0.012, p.y) + 0.004 * vl + 0.007 * ss(-0.01, -0.06, p.y);
  s = max(s, 0.85 * ss(0.0018, 0.0007, abs(p.x - cx2)) * ss(0.032, 0.029, p.y) * ss(dl + 0.028, dl + 0.034, p.y));
  s = max(s, ss(0.0075, 0.003, length((float2(p.x, p.y) - float2(0.0335, 0.0325)) * float2(0.7, 1.5)) + 0.003 * vl) * ss(0.1, 0.25, krev));
  float nl = V.y - 0.012 - (V.y - V.z - 0.012) * ss(0.4, 1.0, krev);
  float n = ss(0.0032, 0.0012, abs(p.x + 0.0075 + 0.0022 * vl) - 0.0011 * sum(q * 210.0)) * ss(V.y - 0.009, V.y - 0.012, p.y) * ss(nl - 0.002, nl + 0.003, p.y) * ss(0.38, 0.46, krev);
  float3 b = floor(float3(p.x, p.y, p.z) * 210.0); float h1 = nah(b + 0.5); float3 st = (b + 0.3 + 0.4 * float3(nah(b + 3.1), nah(b + 5.7), nah(b + 9.2))) / 210.0;
  float h2 = nah(b + 13.7); float bl = ss(0.075, 0.02, length(float3(p.x - 0.036, p.y - 0.012, p.z + 0.075)));
  float k = ss(0.0005, 0.0, length((p - st) * float3(1.0, 0.75 + 0.25 * h2, 1.0)) - 0.0002 - 0.0013 * h2 * h2 * h2) * step(1.0 - 0.22 * krev * bl, h1) * ss(0.15, 0.4, krev);
  return float2(max(s, max(n, k)) * ss(-0.02, -0.035, p.z), vl); }
float4 vrstva(float3 p, float3 V, float4 oko, float4 A, float3 B, float3 vlas, float co) {
  float a = abs(p.x); float3 pr = float3(p.x * 0.8 + p.y * 0.6, p.y * 0.8 - p.x * 0.6, p.z * 0.9 + p.x * 0.43); float jemne = 0.6 * sum(pr * 1500.0) + 0.4 * sum(pr * 2900.0 + 5.0); float hrube = mrak(p * 42.0 + 4.0); float zem = mrak(p * float3(30.0, 21.0, 30.0) + 11.0);
  float4 o = float4(0.0, 0.0, 0.0, 0.0); float dr = 0.62;
  float sp = A.y * clamp(ss(0.60 - 0.24 * A.y, 0.70, zem) * 0.80 + ss(0.50, 0.75, hrube) * 0.45 + 0.16, 0.0, 0.9);
  o = pres(o, lerp(float3(0.060, 0.043, 0.028), float3(0.135, 0.100, 0.066), sum(p * 90.0)), sp);
  dr = lerp(dr, 0.86, sp);
  float jz = 9.0; float vb = 0.0011 * (sum(float3(p.x, p.y, 0.0) * 230.0) - 0.5); float2 f = float2(p.x + vb, p.y);
  if (B.x > 0.5 && B.x < 1.5) jz = min(usek(f, float2(-0.0215, 0.0440), float2(-0.0300, 0.0135)), usek(f, float2(-0.0335, -0.0105), float2(-0.0390, -0.0300)));
  if (B.x > 1.5 && B.x < 2.5) jz = usek(f, float2(0.0270, -0.0220), float2(0.0560, -0.0500));
  if (B.x > 2.5) jz = min(usek(f, float2(-0.0150, -0.0080), float2(0.0170, -0.0170)), usek(f, float2(0.0170, -0.0170), float2(0.0330, -0.0230)));
  if (p.z > -0.03) jz = 9.0;
  o = pres(o, float3(0.130, 0.050, 0.038), 0.45 * ss(0.0034, 0.0010, jz)); o = pres(o, float3(0.300, 0.155, 0.120), (0.35 + 0.40 * sum(p * 260.0)) * ss(0.0013, 0.0002, jz));
  dr = lerp(dr, 0.42, ss(0.0014, 0.0005, jz));
  float st = hust(a, p.y, p.z, V) * A.x * (0.42 + 0.48 * ss(0.32, 0.68, jemne)) * (0.80 + 0.35 * hrube);
  float hl = ss(0.058 + 0.010 * ss(0.02, 0.05, a), 0.072 + 0.006 * sum(p * 60.0), p.y - 0.35 * max(0.0, p.z + 0.075) * 0.0);
  hl = max(hl, ss(-0.045, -0.026, p.z + 0.30 * min(0.0, p.y - 0.02)) * ss(-0.03, -0.012, p.y)); hl = max(hl, ss(0.012, 0.035, p.z) * ss(-0.075, -0.05, p.y));
  st = max(st, hl * A.w * (0.80 + 0.18 * ss(0.32, 0.68, jemne)));
  o = pres(o, vlas * (0.45 + 0.6 * jemne), clamp(st, 0.0, 0.96)); dr = lerp(dr, 0.72, st);
  float po = B.y * (0.35 + 0.65 * ss(0.35, 0.95, 0.5 * sum(pr * 700.0) + 0.5 * sum(pr * 1300.0))) * ss(0.35, 0.65, hrube) * (1.0 - st); o = pres(o, float3(0.300, 0.170, 0.120), 0.22 * po * (1.0 - o.w)); dr = lerp(dr, 0.26, po);
  float2 kr = zdroj(p, V, A.z); o = pres(o, lerp(float3(0.125, 0.007, 0.006), float3(0.050, 0.003, 0.003), clamp(0.5 + kr.y, 0.0, 1.0)), 0.93 * kr.x); dr = lerp(dr, 0.24, kr.x);
  float d1 = length(p - float3(oko.x, oko.y, oko.z)); float d2 = length(p - float3(-oko.x, oko.y, oko.z)); o.w *= ss(oko.w * 1.02, oko.w * 1.10, min(d1, d2));
  o.w *= 1.0 - ss(0.030, 0.026, a) * ss(0.018, 0.012, abs(p.y - V.x)) * ss(-0.088, -0.083, p.z);
  if (co > 0.5) return float4(dr, dr, dr, dr);
  return o; }
"""
VSTUPY = ("P", "V", "Oko", "A", "B", "Vlas")


def glsl():
    t = VRSTVA
    for a, b in (("float4", "vec4"), ("float3", "vec3"), ("float2", "vec2"), ("lerp", "mix"), ("frac", "fract")):
        t = re.sub(rf"\b{a}\b", b, t)
    return t


BARVY = ((.045, .026, .016), (.016, .013, .012), (.150, .058, .022), (.170, .155, .140))        # hnědá, černá, zrzavá, šedivá


# ---------------------------------------------------------------- Unreal
def _uklid_prvek(EAL, cesta):
    return EAL.load_asset(cesta) if EAL.does_asset_exist(cesta) else None


def vyvez(unreal, dil, cil):
    f = f"{cil}/hlava_{dil}.fbx"
    u, o = unreal.AssetExportTask(), unreal.FbxExportOption()
    for k, h in dict(ascii=True, collision=False, level_of_detail=False, vertex_color=False, export_morph_targets=True, force_front_x_axis=False).items():
        o.set_editor_property(k, h)
    for k, h in dict(object=unreal.EditorAssetLibrary.load_asset(DILY + dil), filename=f, exporter=unreal.SkeletalMeshExporterFBX(), automated=True, prompt=False, replace_identical=True, options=o).items():
        u.set_editor_property(k, h)
    if not unreal.Exporter.run_asset_export_task(u):
        raise RuntimeError(f"{dil} se nepodařilo vyvézt")
    return f


def materialy(unreal, druh="nasob"):
    """M_Tvar (vrstva na kůži) a M_Vousy; vrací [M_Tvar, M_Vousy]."""
    EAL, MEL, P = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.MaterialProperty
    AT = unreal.AssetToolsHelpers.get_asset_tools()

    def novy(jm):
        m = _uklid_prvek(EAL, f"{SLOZKA}/{jm}")
        if m:
            MEL.delete_all_material_expressions(m)
            return m
        return AT.create_asset(jm, SLOZKA, unreal.Material, unreal.MaterialFactoryNew())

    def uzel(m, trida, x, y, **k):
        u = MEL.create_material_expression(m, trida, x, y)
        for a, b in k.items():
            u.set_editor_property(a, b)
        return u
    E = unreal
    m = novy("M_Tvar")
    P = E.MaterialProperty
    for k, h in dict(material_domain=E.MaterialDomain.MD_DEFERRED_DECAL if druh == "obtisk" else E.MaterialDomain.MD_SURFACE, blend_mode=E.BlendMode.BLEND_MODULATE if druh == "nasob" else E.BlendMode.BLEND_TRANSLUCENT,
                     shading_model=E.MaterialShadingModel.MSM_UNLIT if druh == "nasob" else E.MaterialShadingModel.MSM_DEFAULT_LIT, translucency_pass=E.MaterialTranslucencyPass.MTP_BEFORE_DOF,
                     translucency_lighting_mode=E.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING, used_with_skeletal_mesh=True, used_with_morph_targets=True).items():
        m.set_editor_property(k, h)
    vektor = lambda jm, y, *h: uzel(m, E.MaterialExpressionVectorParameter, -900, y, parameter_name=jm, default_value=E.LinearColor(*h))
    misto = uzel(m, E.MaterialExpressionPreSkinnedPosition, -1500, 0)                   # klidová poloha bodu, vrstva se proto hýbe s kůží
    prenos = uzel(m, E.MaterialExpressionVertexInterpolator, -1300, 0)
    MEL.connect_material_expressions(misto, "", prenos, "VS")
    par = {"V": vektor("Vysky", 200, -.066, -.037, -.0935, 0), "Oko": vektor("Oko", 400, .03, .0054, -.0738, .0155), "A": vektor("Miry", 600, .5, .35, 0, .7),
           "B": vektor("Miry2", 800, 0, 0, 0, 0), "Vlas": vektor("Vlas", 1000, *BARVY[0], 1), "Stred": vektor("Stred", 1200, 0, 10, 180, .01)}

    def custom(y, typ, kod, vstupy):
        c = uzel(m, E.MaterialExpressionCustom, -400, y, output_type=typ)
        v = []
        for n in vstupy:
            i = E.CustomInput()
            i.set_editor_property("input_name", n)
            v.append(i)
        c.set_editor_property("inputs", v)
        c.set_editor_property("code", kod)
        return c
    T = E.CustomMaterialOutputType
    poloha = custom(0, T.CMOT_FLOAT3, f"return float3(X.x * S.w, (X.z - S.z) * S.w + {OCI[0]}, (S.y - X.y) * S.w + {OCI[1]});", ("X", "S"))
    MEL.connect_material_expressions(prenos, "PS", poloha, "X")
    MEL.connect_material_expressions(par["Stred"], "RGBA", poloha, "S")
    # "nasob": vrstva ztmaví a zabarví už osvětlenou pleť, takže na špínu, jizvu i krev platí stíny (musí se kreslit před rozostřením, jinak je tvář bílá);
    # "svetlo" ve stínu svítí a "obtisk" se bez r.DBuffer nevykreslí, zůstávají jen na zkoušku
    maska = lambda y, **k: uzel(m, E.MaterialExpressionComponentMask, -100, y, **dict(dict(r=False, g=False, b=False, a=False), **k))
    rgb = dict(r=True, g=True, b=True)
    for co, y, piny in ((2, 0, ((rgb, P.MP_EMISSIVE_COLOR),)),) if druh == "nasob" else ((0, 0, ((rgb, P.MP_BASE_COLOR), (dict(a=True), P.MP_OPACITY))), (1, 400, ((dict(r=True), P.MP_ROUGHNESS),))):
        c = custom(y + 200, T.CMOT_FLOAT4, "struct Tvar {" + VRSTVA + f"}}; Tvar t; return t.vrstva(P, V.xyz, Oko, A, B.xyz, Vlas.xyz, {co}.0);", VSTUPY)
        MEL.connect_material_expressions(poloha, "", c, "P")
        for n in VSTUPY[1:]:
            MEL.connect_material_expressions(par[n], "RGBA", c, n)
        for i, (k, pin) in enumerate(piny):
            q = maska(y + 100 * i, **k)
            MEL.connect_material_expressions(c, "", q, "")
            if not MEL.connect_material_property(q, "", pin):
                raise RuntimeError(f"M_Tvar: {pin} nejde připojit")
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)
    n = novy("M_Vousy")                                                                  # u = odstín chloupku a jeho podíl na pohybu čelisti, v = od kořínku ke špičce
    n.set_editor_property("two_sided", True)
    uv = uzel(n, E.MaterialExpressionTextureCoordinate, -900, 0)
    barva = uzel(n, E.MaterialExpressionVectorParameter, -900, 200, parameter_name="Vlas", default_value=E.LinearColor(*BARVY[0], 1))
    c = uzel(n, E.MaterialExpressionCustom, -500, 0, output_type=T.CMOT_FLOAT3, code="float t = (floor(UV.x) + 0.5) / 8; return Vlas.xyz * lerp(0.55, 1.75, t * t) * lerp(0.6, 1.35, UV.y);")
    v = []
    for jm in ("UV", "Vlas"):
        i = E.CustomInput()
        i.set_editor_property("input_name", jm)
        v.append(i)
    c.set_editor_property("inputs", v)
    MEL.connect_material_expressions(uv, "", c, "UV")
    MEL.connect_material_expressions(barva, "RGBA", c, "Vlas")
    MEL.connect_material_property(c, "", P.MP_BASE_COLOR)
    MEL.connect_material_property(uzel(n, E.MaterialExpressionConstant, -500, 300, r=.55), "", P.MP_ROUGHNESS)
    MEL.connect_material_property(uzel(n, E.MaterialExpressionConstant, -500, 400, r=.3), "", P.MP_SPECULAR)
    posun = uzel(n, E.MaterialExpressionVectorParameter, -900, 550, parameter_name="Posun", default_value=E.LinearColor(0, 0, 0, 0))      # kam jede brada při úplně otevřených ústech, v osách kosti
    mira = uzel(n, E.MaterialExpressionScalarParameter, -900, 750, parameter_name="Celist", default_value=0.0)
    w = uzel(n, E.MaterialExpressionCustom, -500, 550, output_type=T.CMOT_FLOAT3, code="return D.xyz * saturate((frac(UV.x) - 0.05) / 0.9) * C;")
    v = []
    for jm in ("UV", "D", "C"):
        i = E.CustomInput()
        i.set_editor_property("input_name", jm)
        v.append(i)
    w.set_editor_property("inputs", v)
    MEL.connect_material_expressions(uv, "", w, "UV")
    MEL.connect_material_expressions(posun, "", w, "D")
    MEL.connect_material_expressions(mira, "", w, "C")
    svet = uzel(n, E.MaterialExpressionTransform, -200, 550, transform_source_type=E.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL, transform_type=E.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    MEL.connect_material_expressions(w, "", svet, "")
    MEL.connect_material_property(svet, "", P.MP_WORLD_POSITION_OFFSET)
    MEL.recompile_material(n)
    EAL.save_loaded_asset(n)
    return m, n


def zapis_obj(soubor, troj, zrcadlit=False):
    """Trojúhelníky (body, normály, u, v) v osách kosti head."""
    y = -1 if zrcadlit else 1
    with open(soubor, "w", encoding="ascii") as f:
        f.write("o Vousy\nusemtl Vousy\n")
        for body, norm, odstin, vys in troj:
            for b, n, v in zip(body, norm, vys):
                f.write(f"v {b[0]:.4f} {b[1] * y:.4f} {b[2]:.4f}\nvt {odstin:.3f} {v:.2f}\nvn {n[0]:.3f} {n[1] * y:.3f} {n[2]:.3f}\n")
            f.write("f -3/-3/-3 -1/-1/-1 -2/-2/-2\n" if zrcadlit else "f -3/-3/-3 -2/-2/-2 -1/-1/-1\n")


def vloz(unreal, jm, troj, cil, mat):
    EAL = unreal.EditorAssetLibrary
    chci = min(b[1] for t in troj for b in t[0]), max(b[1] for t in troj for b in t[0])
    for zrcadlit in (False, True):                                                       # předek musí zůstat vpředu, ať vkládání OBJ osu y otočí, nebo ne
        f = f"{cil}/{jm}.obj"
        zapis_obj(f, troj, zrcadlit)
        u = unreal.AssetImportTask()
        for k, h in dict(filename=f, destination_path=SLOZKA, destination_name=jm, automated=True, replace_existing=True, save=True).items():
            u.set_editor_property(k, h)
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([u])
        s = next((EAL.load_asset(p) for p in u.get_editor_property("imported_object_paths") if isinstance(EAL.load_asset(p), unreal.StaticMesh)), None)
        if not s:
            raise RuntimeError(f"{jm} se nepodařilo vložit")
        b = s.get_bounding_box()
        if abs(b.min.y - chci[0]) < .3 and abs(b.max.y - chci[1]) < .3:
            break
    else:
        raise RuntimeError(f"{jm}: osy nesedí, chci y {chci}, mám {b.min.to_tuple()} {b.max.to_tuple()}")
    for i in range(len(s.static_materials)):
        s.set_material(i, mat)
    ns = s.get_editor_property("nanite_settings")
    ns.set_editor_property("enabled", False)
    s.set_editor_property("nanite_settings", ns)
    EAL.save_loaded_asset(s)
    return s


def postav(sit, kapuce=None, **k):
    """Vousy pro jednu hlavu v osách kosti head, v centimetrech; k tomu značky na tváři a posun brady při otevřených ústech."""
    zn = znacky(sit)
    body = [do_tvare(zn, p) for p in sit["v"]]
    troj = [(p[0], p[i], p[i + 1]) for p in cast(sit, "face") for i in range(1, len(p) - 1)]
    # strany trojúhelníků musí mířit ven, ať je síť uložená jakkoli
    a, b, c = zip(*[[body[i] for i in t] for t in troj]) if troj else ((), (), ())
    ven = sum(sum(x * (s - o) for x, s, o in zip(_x([q[k] - p[k] for k in range(3)], [r[k] - p[k] for k in range(3)]), p, (0, -.02, .01))) for p, q, r in zip(a, b, c))
    if ven < 0:
        troj = [(i, k, j) for i, j, k in troj]
    zakryt = [[do_tvare(zn, kapuce["v"][i]) for i in (p[0], p[j], p[j + 1])] for p in kapuce["plochy"] for j in range(1, len(p) - 1)] if kapuce else None
    usta = next((t for jm, t in sit["tvary"].items() if re.sub(r"[^a-z]", "", jm.lower()).endswith("jawopen")), {})
    delky = {i: math.sqrt(sum(x * x for x in d)) for i, d in usta.items()}
    nej = max(delky.values(), default=0.0) or 1.0
    brada = [usta[i] for i, d in delky.items() if d > .9 * nej]
    zn["celist"] = ke_kosti([sum(d[k] for d in brada) / max(1, len(brada)) for k in range(3)], True)
    v = vousy(body, troj, *vysky(zn), zakryt=zakryt, celist=[delky.get(i, 0.0) / nej for i in range(len(body))], **dict(VOUSY, **k))
    return zn, [([ke_kosti(z_tvare(zn, b)) for b in B], [ke_kosti((n[0], -n[2], n[1]), True) for n in N], u, w) for B, N, u, w in v]


def main():
    import unreal
    EAL, MEL = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
    AT = unreal.AssetToolsHelpers.get_asset_tools()
    cil = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/") + "/Saved/Claude"
    os.makedirs(cil, exist_ok=True)
    m_tvar, m_vousy = materialy(unreal)
    r, kapuce = [], None
    for hlava in HLAVY:
        mi = _uklid_prvek(EAL, f"{SLOZKA}/MI_Tvar_{hlava}") or AT.create_asset(f"MI_Tvar_{hlava}", SLOZKA, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi, m_tvar)
        mv = _uklid_prvek(EAL, f"{SLOZKA}/MI_Vousy_{hlava}") or AT.create_asset(f"MI_Vousy_{hlava}", SLOZKA, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mv, m_vousy)
        try:
            kapuce = kapuce or nacti_fbx(vyvez(unreal, "hood", cil))
            sit = nacti_fbx(vyvez(unreal, hlava, cil))
            zn, bez = postav(sit)
            _, pod = postav(sit, kapuce)
            x, y, z = zn["oci"]
            for jm, h in (("Stred", (0, y, z, .01 / zn["m"])), ("Vysky", vysky(zn) + (0,)), ("Oko", (x * .01 / zn["m"],) + OCI + (zn["r"] * .01 / zn["m"],))):
                MEL.set_material_instance_vector_parameter_value(mi, jm, unreal.LinearColor(*h))
            MEL.set_material_instance_vector_parameter_value(mv, "Posun", unreal.LinearColor(*zn["celist"], 0))
            r.append(f"{hlava}: oči {x:.2f} {y:.2f} {z:.2f} cm, nos {zn['nos']:.1f}, ústa {zn['usta']:.1f}, brada {zn['brada']:.1f}, měřítko {zn['m']:.3f}, vousy {len(bez) // 3}, s kapucí {len(pod) // 3}, tvary {sorted(sit['tvary'])}")
        except Exception as e:                                                           # souboj musí jít postavit i bez vousů
            r.append(f"!! {hlava}: {type(e).__name__} {e}")
            bez = pod = [([(0, 0, 0), (.01, 0, 0), (0, .01, 0)], [(0, 0, 1)] * 3, 0, [0, 0, 0])]
        for i in (mi, mv):
            MEL.update_material_instance(i)
            EAL.save_loaded_asset(i)
        for pripona, t in (("", bez), ("_kapuce", pod)):
            vloz(unreal, f"SM_Vousy_{hlava}{pripona}", t or bez, cil, mv)
    return "\n".join(r)
