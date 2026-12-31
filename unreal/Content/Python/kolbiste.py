"""Krok 4: kolbiště z modelů Medieval Village: plot, zem, domy, mlýn, vybavení, porost, hory a smrky v dálce.

Potřebuje mapu /Game/Klani/Arena, buky z okoli.py, modely překopírované z projektu vesnice a rozpis dílů domů
vesnice.json (vedle tohoto skriptu nebo v Saved/Claude; do repozitáře nepatří, je odvozený z placeného obsahu Fabu).
Dá se spustit znovu, předtím uklidí jen to, co sám postavil (složka Kolbiste ve výpisu mapy).
"""
import json
import math
import os
import random

try:
    import unreal
except ImportError:                       # výpočty jdou zkoušet i mimo Unreal
    unreal = None

R = 1090.0                                # poloměr plotu (cm), stejný jako původní ohrada
BRANA = 13.0                              # šířka brány ve stupních, střed na ose X
CIL = "/Game/Klani/Prostredi"
MG, ME = "/Game/Megascans/3D_Assets", "/Game/Meshes"

# dům: (zdroj v json, úhel, vzdálenost, kam v originálu kouká průčelí)
DOMY = [("chalupa", 27, 2650, 234), ("sindel", -34, 2750, 48), ("dum", 88, 2500, 187), ("chalupa", 152, 2900, 234),
        ("dum", -92, 2950, 187), ("mlyn", 9, 5200, None)]
POLOMER_DOMU = {"chalupa": 900, "sindel": 850, "dum": 900, "mlyn": 700}

# vybavení kolem plotu: (model, úhel, vzdálenost, natočení vůči středu, měřítko)
VYBAVENI = [
    ("LanternPost_L", -9.5, 1105, 0, 1), ("LanternPost_L", 9.5, 1105, 0, 1),
    ("SM_BarrelOnStand", 16, 1290, 10, 1), ("SM_WoodenBarrelB", 19, 1240, 0, 1), ("SM_WoodenBarrelC", 21.5, 1275, 40, 1),
    ("SM_OldWoodenBucketB", 23, 1215, 0, 1), ("SM_WoodenAmmoCrate", 36, 1255, 95, 1), ("SM_OldWoodenChest", 41, 1235, 80, 1),
    ("SM_OldWoodenBench", 52, 1230, 0, 1), ("SM_OldWoodenBench", 63, 1235, 4, 1), ("SM_OldWoodenBench", 74, 1230, -5, 1),
    ("SM_HorseHitchingPost", 104, 1330, 90, 1), ("SM_OldWoodenTrough", 116, 1330, 5, 1), ("SM_OldSaddle", 104, 1330, 0, 1),
    ("SM_WoodenWheelbarrow", 131, 1290, 60, 1), ("SM_OldShovel", 134, 1235, 70, 1),
    ("SM_OldWoodenBench", 160, 1230, 3, 1), ("SM_OldWoodenBench", 171, 1235, -4, 1), ("SM_OldWoodenBench", 182, 1230, 2, 1),
    ("SM_OldWoodenTable", 199, 1290, 90, 1), ("SM_WoodenBarrelA", 205, 1240, 0, 1), ("SM_WoodenBox", 208, 1290, 25, 1),
    ("SM_TreeLog", 232, 1650, 20, 1), ("SM_WoodStump", 246, 1300, 0, 1), ("SM_WoodenWheelB", 258, 1260, 0, 1),
    ("SM_OldWoodenBench", 281, 1230, 0, 1), ("SM_OldWoodenBench", 292, 1235, 5, 1), ("SM_OldWoodenBench", 303, 1230, -3, 1),
    ("SM_WoodenBarrelC", 322, 1250, 0, 1), ("SM_WoodenBarrelB", 325, 1300, 70, 1), ("SM_ArrowBundle", 328, 1240, 0, 1),
    ("SM_Townsign", -15, 1420, 0, 1), ("SM_MainWell", 55, 2050, 20, 1),
]
KDE = {"SM_BarrelOnStand": f"{MG}/BarrelOnStand", "SM_WoodenBarrelA": f"{MG}/WoodenBarrelA", "SM_WoodenBarrelB": f"{MG}/WoodenBarrelB",
       "SM_WoodenBarrelC": f"{MG}/WoodenBarrelC", "SM_OldWoodenBucketB": f"{MG}/OldWoodenBucketB", "SM_WoodenAmmoCrate": f"{MG}/WoodenAmmoCrate",
       "SM_OldWoodenChest": f"{MG}/OldWoodenChest", "SM_OldWoodenBench": f"{MG}/OldWoodenBench", "SM_HorseHitchingPost": f"{MG}/HorseHitchingPost",
       "SM_OldWoodenTrough": f"{MG}/OldWoodenTrough", "SM_OldSaddle": f"{MG}/OldSaddle", "SM_WoodenWheelbarrow": f"{MG}/WoodenWheelbarrow",
       "SM_OldShovel": f"{MG}/OldShovel", "SM_OldWoodenTable": f"{MG}/OldWoodenTable", "SM_WoodenBox": f"{MG}/WoodenBox", "SM_TreeLog": f"{MG}/TreeLog",
       "SM_WoodStump": f"{MG}/WoodStump", "SM_WoodenWheelB": f"{MG}/WoodenWheelB", "SM_ArrowBundle": f"{ME}/Blockout", "SM_Townsign": f"{ME}/Townsign",
       "SM_MainWell": f"{ME}/Well"}
PLOT = [f"{ME}/Fences/Fence01/SM_Fenc01_P1", f"{ME}/Fences/Fence01/SM_Fence02_P2"]

P3 = "/Game/Megascans/3D_Plants"
# porost: (modely, počet, nejblíž, nejdál, měřítko od-do, vítr do vzdálenosti)
POROST = [
    ([f"{P3}/GroundCoverA/SM_GroundCover_0{i}" for i in (2, 3, 4, 6, 8)], 5200, 1150, 4200, 0.9, 1.7, 0),
    ([f"{P3}/ThatchingGrass/SM_ThatchingGrass00_V{i}" for i in (2, 6, 10, 13)], 1500, 1170, 3800, 0.6, 1.1, 1800),
    ([f"{P3}/LeafyDandelions/SM_LeafyDandelions_0{i}" for i in (0, 2)], 420, 1140, 2600, 0.8, 1.3, 0),
    ([f"{P3}/FernB/SM_FernB_0{i}" for i in (0, 1, 2, 3)], 260, 1500, 4000, 0.6, 1.0, 1800),
    ([f"{MG}/MossyStonesPack/SM_MossyStonesPack_0{i}" for i in (0, 1, 2, 3)], 340, 1060, 3600, 0.6, 1.8, 0),
]
SMRKY = ("/Game/ThirdParty/PN_interactiveSpruceForest/Meshes/", ("full/high/spruce_full_01", "full/high/spruce_full_02", "half/low/spruce_half_01_low"), 260, 5600, 15000)
ZEM_BARVY = {"Odstin_hlina": (0.60, 0.56, 0.58), "Odstin_blato": (0.46, 0.42, 0.42), "Odstin_trava": (0.80, 0.86, 0.66), "Lesk": 0.14}
SMRK_BARVA = (0.22, 0.52, 0.85)           # stažené smrky jsou rezavé, tohle je vrátí do tmavě zelené


# ---------------------------------------------------------------- výpočty bez Unrealu
def polarne(uhel, r):
    return r * math.cos(math.radians(uhel)), r * math.sin(math.radians(uhel))


def rozdil(a, b):
    """nejmenší úhel mezi dvěma směry"""
    return abs((a - b + 180) % 360 - 180)


def pole_plotu(delka, r=R, brana=BRANA):
    """středy polí plotu po kružnici s mezerou pro bránu: [(úhel, měřítko délky)]"""
    oblouk = 360.0 - brana
    n = max(3, round(math.radians(oblouk) * r / delka))
    krok = oblouk / n
    tetiva = 2 * r * math.sin(math.radians(krok / 2))
    return [(brana / 2 + krok * (i + 0.5), tetiva / delka * 1.02) for i in range(n)]


def volno(x, y, zakazy, rezerva=0.0):
    return all(math.hypot(x - a, y - b) >= r + rezerva for a, b, r in zakazy)


def na_ceste(x, y, sirka=190.0):
    """udusaná cesta z brány do vsi (stejný tvar kreslí i materiál země)"""
    return x > 900 and abs(y - ohyb(x)) < sirka


def ohyb(x):
    return 90.0 * math.sin(max(0.0, x - 1000.0) / 900.0)


def rozsyp(nahoda, pocet, blizko, daleko, zakazy, shluky=0):
    """náhodná místa v mezikruží, mimo domy a cestu; hustší blíž ke kolbišti"""
    ven, pokusy = [], 0
    stredy = [polarne(nahoda.uniform(0, 360), nahoda.uniform(blizko, daleko)) for _ in range(shluky)]
    while len(ven) < pocet and pokusy < pocet * 12:
        pokusy += 1
        if stredy and nahoda.random() < 0.7:
            a, b = nahoda.choice(stredy)
            x, y = a + nahoda.gauss(0, 170), b + nahoda.gauss(0, 170)
        else:
            x, y = polarne(nahoda.uniform(0, 360), blizko + (daleko - blizko) * nahoda.random() ** 1.35)
        r = math.hypot(x, y)
        if r < blizko or r > daleko or na_ceste(x, y) or not volno(x, y, zakazy):
            continue
        ven.append((x, y))
    return ven


def domy_kde():
    """[(jméno, x, y, otočení)]; průčelí se dívá do kolbiště"""
    ven = []
    for jm, uhel, r, celo in DOMY:
        x, y = polarne(uhel, r)
        ven.append((jm, x, y, None if celo is None else uhel + 180.0 - celo))
    return ven


VAHY = """struct S { float h(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }
 float n(float2 p) { float2 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f); return lerp(lerp(h(i), h(i + float2(1, 0)), f.x), lerp(h(i + float2(0, 1)), h(i + 1), f.x), f.y); }
 float b(float2 p) { return n(p) * 0.5 + n(p * 2.07 + 3.1) * 0.25 + n(p * 4.3 + 7.7) * 0.15 + n(p * 8.9 + 1.3) * 0.1; } } s;
float2 p = P.xy; float r = length(p); float kraj = s.b(p / 190) * 2 - 1;
float kolo = 1 - smoothstep(1060, 1230, r + kraj * 170);
float osa = p.y - 90 * sin(max(0, p.x - 1000) / 900);
float cesta = p.x > 700 ? (1 - smoothstep(110, 230, abs(osa) + kraj * 90)) * (1 - smoothstep(9000, 14000, p.x)) : 0;
float bl = saturate(max(kolo, cesta));
float hola = 0.75 * smoothstep(0.52, 0.66, s.b(p / 360 + 40)) * (1 - smoothstep(5000, 9000, r));
float trava = (1 - bl) * (1 - hola);
float such = smoothstep(0.45, 0.60, s.b(p / 430 + 17));
float blato = bl * (1 - 0.8 * such);
float kaluz = smoothstep(0.60, 0.66, s.b(p / 250 + 71)) * blato;
return float4(blato, trava, kaluz, 0.78 + 0.44 * s.b(p / 1500 + 5));"""


# ---------------------------------------------------------------- stavba v editoru
class Stavba:
    def __init__(self):
        self.EAL = unreal.EditorAssetLibrary
        self.akteri = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        self.chyby, self.meze = [], {}
        self.nahoda = random.Random(11)

    def nacti(self, cesta):
        m = self.EAL.load_asset(cesta) if self.EAL.does_asset_exist(cesta) else None
        if not m:
            self.chyby.append(cesta)
        return m

    def rozmer(self, mesh):
        """(střed, polovina rozměru) v souřadnicích modelu"""
        k = mesh.get_path_name()
        if k not in self.meze:
            b = mesh.get_bounding_box() if isinstance(mesh, unreal.StaticMesh) else mesh.get_bounds().box_extent
            self.meze[k] = ((b.min + b.max) * 0.5, (b.max - b.min) * 0.5) if isinstance(mesh, unreal.StaticMesh) else (mesh.get_bounds().origin, b)
        return self.meze[k]

    def poloz(self, mesh, nazev, x, y, yaw=0.0, meritko=(1, 1, 1), slozka="Kolbiste", zapustit=0.0, stin=True):
        """postaví model středem na (x, y) a spodkem na zem"""
        c, e = self.rozmer(mesh)
        a = math.radians(yaw)
        cx, cy = c.x * meritko[0], c.y * meritko[1]
        poz = unreal.Vector(x - (cx * math.cos(a) - cy * math.sin(a)), y - (cx * math.sin(a) + cy * math.cos(a)), -(c.z - e.z) * meritko[2] - zapustit)
        akt = self.akteri.spawn_actor_from_object(mesh, poz, unreal.Rotator(pitch=0, yaw=yaw, roll=0))
        akt.set_actor_label(nazev)
        akt.set_actor_scale3d(unreal.Vector(*meritko))
        akt.set_folder_path(slozka)
        self.odlehci(akt.get_component_by_class(unreal.PrimitiveComponent), stin)
        return akt

    @staticmethod
    def odlehci(k, stin=True, vitr=1800, paprsky=True):
        k.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)     # bojovníky drží neviditelná ohrada, kamera smí projít
        for jmeno, hodnota in (("shadow_cache_invalidation_behavior", unreal.ShadowCacheInvalidationBehavior.STATIC),
                               ("world_position_offset_disable_distance", vitr), ("cast_shadow", stin), ("visible_in_ray_tracing", paprsky),
                               ("cast_contact_shadow", False), ("receives_decals", False)):
            try:
                k.set_editor_property(jmeno, hodnota)
            except Exception as e:
                unreal.log_warning(f"Nenastaveno {jmeno}: {e}")

    def uklid(self):
        for a in self.akteri.get_all_level_actors():
            if str(a.get_folder_path()).startswith("Kolbiste"):
                self.akteri.destroy_actor(a)

    # ------------------------------------------------ zem
    def zem(self):
        MEL, PR, T = unreal.MaterialEditingLibrary, unreal.MaterialProperty, unreal.MaterialSamplerType
        nastroje = unreal.AssetToolsHelpers.get_asset_tools()
        cesta = f"{CIL}/M_Zem"
        if self.EAL.does_asset_exist(cesta):
            m = self.EAL.load_asset(cesta)
            MEL.delete_all_material_expressions(m)
        else:
            m = nastroje.create_asset("M_Zem", CIL, unreal.Material, unreal.MaterialFactoryNew())
        pocet = [0]

        def uzel(trida, vstupy=None, **vl):
            pocet[0] += 1
            u = MEL.create_material_expression(m, trida, -2600 + (pocet[0] % 8) * 260, -900 + (pocet[0] // 8) * 280)
            for k, v in vl.items():
                u.set_editor_property(k, v)
            for pin, z in (vstupy or {}).items():
                z, vystup = z if isinstance(z, tuple) else (z, "")
                if not MEL.connect_material_expressions(z, vystup, u, pin):
                    self.chyby.append(f"M_Zem {trida.__name__}.{pin}")
            return u

        krat = lambda a, b: uzel(unreal.MaterialExpressionMultiply, {"A": a, "B": b})
        plus = lambda a, b: uzel(unreal.MaterialExpressionAdd, {"A": a, "B": b})
        mix = lambda a, b, t: uzel(unreal.MaterialExpressionLinearInterpolate, {"A": a, "B": b, "Alpha": t})
        slozka = lambda a, i: uzel(unreal.MaterialExpressionComponentMask, {"": a}, r=i == 0, g=i == 1, b=i == 2, a=i == 3)
        cislo = lambda n, h: uzel(unreal.MaterialExpressionScalarParameter, parameter_name=n, default_value=h, group="Zem")
        odstin = lambda n, *c: uzel(unreal.MaterialExpressionVectorParameter, parameter_name=n, default_value=unreal.LinearColor(*c, 1), group="Zem")

        def vzorek(cesta_t, uv):
            t = self.nacti(cesta_t)
            K = unreal.TextureCompressionSettings
            komp, srgb, vt = t.get_editor_property("compression_settings"), t.get_editor_property("srgb"), t.get_editor_property("virtual_texture_streaming")
            druh = {K.TC_NORMALMAP: "NORMAL", K.TC_MASKS: "MASKS", K.TC_ALPHA: "ALPHA", K.TC_GRAYSCALE: "GRAYSCALE" if srgb else "LINEAR_GRAYSCALE"}.get(komp, "COLOR" if srgb else "LINEAR_COLOR")
            u = uzel(unreal.MaterialExpressionTextureSample, {"UVs": uv}, texture=t, sampler_type=getattr(T, ("SAMPLERTYPE_VIRTUAL_" if vt else "SAMPLERTYPE_") + druh))
            if not vt:
                u.set_editor_property("sampler_source", unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
            return u

        svet = uzel(unreal.MaterialExpressionWorldPosition)
        vahy = uzel(unreal.MaterialExpressionCustom, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT4, code=VAHY)
        v = unreal.CustomInput()
        v.set_editor_property("input_name", "P")
        vahy.set_editor_property("inputs", [v])
        MEL.connect_material_expressions(svet, "", vahy, "P")
        blato, trava, kaluz, plocha = (slozka(vahy, i) for i in range(4))
        xy = uzel(unreal.MaterialExpressionComponentMask, {"": svet}, r=True, g=True, b=False, a=False)
        uv = lambda n, vel: uzel(unreal.MaterialExpressionDivide, {"A": xy, "B": cislo(n, vel)})
        L = "/Game/Materials/Landscape/Textures/"
        vrstvy = [("T_DrySoil", uv("Dlazdice_hlina", 340.0), odstin("Odstin_hlina", 1.0, 0.95, 0.88)),
                  ("T_TrampledMud", uv("Dlazdice_blato", 260.0), odstin("Odstin_blato", 1.0, 0.95, 0.9)),
                  ("T_GrassyLayer", uv("Dlazdice_trava", 300.0), odstin("Odstin_trava", 1.0, 1.05, 0.85))]
        A = [krat((vzorek(f"{L}{n[2:]}/{n}_A", u), "RGB"), o) for n, u, o in vrstvy]
        N = [(vzorek(f"{L}{n[2:]}/{n}_N", u), "RGB") for n, u, o in vrstvy]
        D = [(vzorek(f"{L}{n[2:]}/{n}_R", u), "R") for n, u, o in vrstvy]
        spoj = lambda s: mix(mix(s[0], s[1], blato), s[2], trava)
        k = krat(kaluz, cislo("Kaluze", 1.0))
        barva = krat(krat(spoj(A), plocha), cislo("Jas", 1.0))
        rovne = uzel(unreal.MaterialExpressionConstant3Vector, constant=unreal.LinearColor(0, 0, 1, 1))
        for zdroj, vlastnost in ((mix(barva, krat(barva, uzel(unreal.MaterialExpressionConstant, r=0.42)), k), PR.MP_BASE_COLOR),
                                 (mix(spoj(N), rovne, k), PR.MP_NORMAL),
                                 (mix(spoj(D), uzel(unreal.MaterialExpressionConstant, r=0.07), k), PR.MP_ROUGHNESS),
                                 (cislo("Lesk", 0.35), PR.MP_SPECULAR)):
            if not MEL.connect_material_property(zdroj, "", vlastnost):
                self.chyby.append(f"M_Zem {vlastnost}")
        MEL.recompile_material(m)
        self.EAL.save_loaded_asset(m)
        mi = self.EAL.load_asset(f"{CIL}/MI_Zem") if self.EAL.does_asset_exist(f"{CIL}/MI_Zem") else nastroje.create_asset(
            "MI_Zem", CIL, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi, m)
        self.EAL.save_loaded_asset(mi)
        for a in self.akteri.get_all_level_actors():
            if a.get_actor_label() == "Zem":
                a.modify()
                a.set_actor_scale3d(unreal.Vector(16000, 16000, 1))
                c = a.get_component_by_class(unreal.StaticMeshComponent)
                c.modify()
                c.set_material(0, mi)

    # ------------------------------------------------ plot a neviditelná ohrada
    def plot(self):
        for a in self.akteri.get_all_level_actors():
            if a.get_actor_label().startswith("Palisada_"):               # kostky už jen neviditelně drží bojovníky uvnitř
                c = a.get_component_by_class(unreal.StaticMeshComponent)
                c.modify()
                c.set_visibility(False)
                c.set_editor_property("cast_shadow", False)
                c.set_collision_response_to_channel(unreal.CollisionChannel.ECC_CAMERA, unreal.CollisionResponseType.ECR_IGNORE)
        kostka = self.EAL.load_asset("/Engine/BasicShapes/Cube")
        z = self.akteri.spawn_actor_from_object(kostka, unreal.Vector(R + 25, -70, 90), unreal.Rotator(pitch=0, yaw=0, roll=0))
        z.set_actor_label("Zavora_brany")
        z.set_folder_path("Kolbiste/Plot")
        z.set_actor_scale3d(unreal.Vector(0.3, 5.2, 1.8))
        c = z.get_component_by_class(unreal.StaticMeshComponent)
        c.set_visibility(False)
        c.set_editor_property("cast_shadow", False)
        c.set_collision_response_to_channel(unreal.CollisionChannel.ECC_CAMERA, unreal.CollisionResponseType.ECR_IGNORE)
        druhy = [m for m in map(self.nacti, PLOT) if m]
        if not druhy:
            return 0
        pole = pole_plotu(2 * self.rozmer(druhy[0])[1].x)
        for i, (uhel, s) in enumerate(pole):
            m = druhy[0 if i % 3 else -1]
            x, y = polarne(uhel, R)
            s *= self.rozmer(druhy[0])[1].x / self.rozmer(m)[1].x
            self.poloz(m, f"Plot_{i:02d}", x, y, uhel + 90 + (180 if self.nahoda.random() < 0.5 else 0), (s, 1, 1.0), "Kolbiste/Plot", 6)
        return len(pole)

    # ------------------------------------------------ domy
    def domy(self):
        tady = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else "C:/Klani/Content/Python"
        soubor = next((p for p in (os.path.join(tady, "vesnice.json"), "C:/Klani/Saved/Claude/vesnice.json") if os.path.exists(p)), None)
        if not soubor:
            self.chyby.append("vesnice.json")
            return []
        with open(soubor, encoding="utf-8") as f:
            data = json.load(f)
        zakazy, M = [], unreal.MathLibrary
        for n, (jm, x, y, yaw) in enumerate(domy_kde()):
            dily = data[jm]
            if yaw is None:                                               # mlýn: lopatky míří do kolbiště
                w = [d for d in dily if "WindmillWings" in d["m"]]
                smer = math.degrees(math.atan2(w[0]["p"][1], w[0]["p"][0])) if w else 0.0
                yaw = math.degrees(math.atan2(-y, -x)) - smer
            misto = unreal.Transform(unreal.Vector(x, y, 4), unreal.Rotator(pitch=0, yaw=yaw, roll=0), unreal.Vector(1, 1, 1))
            for i, d in enumerate(dily):
                mesh = self.nacti(d["m"])
                if not mesh:
                    continue
                t = unreal.Transform(unreal.Vector(*d["p"]), unreal.Quat(*d["q"]).rotator(), unreal.Vector(*d["s"]))
                t = M.compose_transforms(t, misto)
                a = self.akteri.spawn_actor_from_object(mesh, t.translation, t.rotation.rotator())
                a.set_actor_scale3d(t.scale3d)
                a.set_actor_label(f"{jm}_{n}_{i:03d}_{mesh.get_name()[3:]}")
                a.set_folder_path(f"Kolbiste/{jm}_{n}")
                k = a.get_component_by_class(unreal.StaticMeshComponent)
                self.odlehci(k)
                for s, mat in enumerate(d["mat"]):
                    if mat.startswith("/Game/") and self.nacti(mat):
                        k.set_material(s, self.EAL.load_asset(mat))
            zakazy.append((x, y, POLOMER_DOMU[jm]))
        return zakazy

    def vybaveni(self):
        for i, (m, uhel, r, natoc, s) in enumerate(VYBAVENI):
            cesta = f"{ME}/Houses/MODULAR_ASSETS/SM_LanternPost" if m == "LanternPost_L" else f"{KDE[m]}/{m}"
            mesh = self.nacti(cesta)
            if mesh:
                x, y = polarne(uhel, r)
                self.poloz(mesh, f"Vec_{i:02d}_{m[3:]}", x, y, uhel + natoc, (s, s, s), "Kolbiste/Vybaveni", 2)
        return [(*polarne(u, r), 90.0) for _, u, r, _, _ in VYBAVENI]

    # ------------------------------------------------ porost, smrky, hory
    def shluk(self, nazev, mesh, mista, od, do, vitr, stin, paprsky, slozka):
        """jeden aktér s mnoha kopiemi téhož modelu"""
        sds, F = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem), unreal.SubobjectDataBlueprintFunctionLibrary
        a = self.akteri.spawn_actor_from_class(unreal.Actor, unreal.Vector(0, 0, 0))
        a.set_actor_label(nazev)
        a.set_folder_path(slozka)
        h, chyba = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=sds.k2_gather_subobject_data_for_instance(a)[0], new_class=unreal.InstancedStaticMeshComponent))
        k = F.get_object(F.get_data(h))
        if not k:
            self.chyby.append(f"{nazev}: {chyba}")
            return
        k.modify()
        k.set_editor_property("static_mesh", mesh)
        self.odlehci(k, stin, vitr, paprsky)
        c, e = self.rozmer(mesh)
        t = []
        for x, y in mista:
            s = self.nahoda.uniform(od, do)
            t.append(unreal.Transform(unreal.Vector(x, y, -(c.z - e.z) * s - 3), unreal.Rotator(pitch=0, yaw=self.nahoda.uniform(0, 360), roll=0), unreal.Vector(s, s, s * self.nahoda.uniform(0.85, 1.1))))
        k.add_instances(t, False)

    def porost(self, zakazy):
        n = 0
        for modely, pocet, blizko, daleko, od, do, vitr in POROST:
            for cesta in modely:
                mesh = self.nacti(cesta)
                if not mesh:
                    continue
                mista = rozsyp(self.nahoda, pocet // len(modely), blizko, daleko, zakazy, shluky=14)
                self.shluk("Porost_" + mesh.get_name()[3:], mesh, mista, od, do, vitr, mesh.get_name().startswith(("SM_Thatch", "SM_Fern")), False, "Kolbiste/Porost")
                n += len(mista)
        return n

    def dalka(self, zakazy):
        koren, druhy, pocet, blizko, daleko = SMRKY
        for j in druhy:
            mesh = self.nacti(koren + j)
            if mesh:
                mista = rozsyp(self.nahoda, pocet // len(druhy), blizko, daleko, [(x, y, r + 500) for x, y, r in zakazy], shluky=9)
                self.shluk("Les_" + mesh.get_name(), mesh, mista, 0.9, 1.45, 1, True, False, "Kolbiste/Dalka")

    def hory(self):
        tady = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else "C:/Klani/Content/Python"
        soubor = next((p for p in (os.path.join(tady, "vesnice.json"), "C:/Klani/Saved/Claude/vesnice.json") if os.path.exists(p)), None)
        if not soubor:
            return 0
        with open(soubor, encoding="utf-8") as f:
            data = json.load(f)["hory"]
        for i, d in enumerate(data):
            mesh = self.nacti(d["m"])
            if not mesh:
                continue
            a = self.akteri.spawn_actor_from_object(mesh, unreal.Vector(d["p"][0], d["p"][1], d["p"][2] - 300), unreal.Quat(*d["q"]).rotator())
            a.set_actor_scale3d(unreal.Vector(*d["s"]))
            a.set_actor_label(f"Hora_{i:02d}")
            a.set_folder_path("Kolbiste/Dalka")
            k = a.get_component_by_class(unreal.StaticMeshComponent)
            self.odlehci(k, stin=False, paprsky=False)
            for s, mat in enumerate(d["mat"]):
                if mat.startswith("/Game/") and self.nacti(mat):
                    k.set_material(s, self.EAL.load_asset(mat))
        return len(data)

    # ------------------------------------------------ barvy
    def barvy(self):
        """sladí barvy arény: tmavší udusaná zem, zelené smrky a listí bez černých skvrn; jde spustit samostatně"""
        nastroje, MEL, MIC = unreal.AssetToolsHelpers.get_asset_tools(), unreal.MaterialEditingLibrary, unreal.MaterialInstanceConstant
        zem = self.EAL.load_asset(f"{CIL}/MI_Zem")
        for k, h in ZEM_BARVY.items():
            if isinstance(h, tuple):
                MEL.set_material_instance_vector_parameter_value(zem, k, unreal.LinearColor(*h, 1))
            else:
                MEL.set_material_instance_scalar_parameter_value(zem, k, h)
        MEL.update_material_instance(zem)
        self.EAL.save_loaded_asset(zem)
        hotove = {}
        for a in self.akteri.get_all_level_actors():
            jmeno = a.get_actor_label()
            if not jmeno.startswith(("Les_", "Porost_")):
                continue
            for k in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
                for i, m in enumerate(k.get_materials()):
                    if not isinstance(m, MIC) or m.get_path_name().startswith(CIL):
                        continue
                    klic = m.get_path_name()
                    if klic not in hotove:
                        barva = {"Leaf Tint", "Branch Tint", "Tint"} & {str(n) for n in MEL.get_vector_parameter_names(m)} if jmeno.startswith("Les_") else set()
                        rvt = "Enable RVT Blend" in [str(n) for n in MEL.get_static_switch_parameter_names(m)] and MEL.get_material_instance_static_switch_parameter_value(m, "Enable RVT Blend")
                        hotove[klic] = None
                        if barva or rvt:                     # vlastní odvozený materiál, stažený balíček zůstává beze změny
                            jm = "MI_K_" + m.get_name()
                            n = self.EAL.load_asset(f"{CIL}/{jm}") if self.EAL.does_asset_exist(f"{CIL}/{jm}") else nastroje.create_asset(jm, CIL, MIC, unreal.MaterialInstanceConstantFactoryNew())
                            MEL.set_material_instance_parent(n, m)
                            for b in barva:
                                MEL.set_material_instance_vector_parameter_value(n, b, unreal.LinearColor(*SMRK_BARVA, 1))
                            if rvt:                          # míchání se zemí potřebuje podklad z původní mapy, tady by listí zčernalo
                                MEL.set_material_instance_static_switch_parameter_value(n, "Enable RVT Blend", False)
                            MEL.update_material_instance(n)
                            self.EAL.save_loaded_asset(n)
                            hotove[klic] = n
                    if hotove[klic]:
                        k.modify()
                        k.set_material(i, hotove[klic])
        return len([m for m in hotove.values() if m])

    def odsun_buky(self, zakazy):
        """buky, které by rostly v domě nebo na cestě, posune dál od kolbiště"""
        n = 0
        for a in self.akteri.get_all_level_actors():
            if not a.get_actor_label().startswith("Buk_"):
                continue
            p = a.get_actor_location()
            uhel, r = math.degrees(math.atan2(p.y, p.x)), math.hypot(p.x, p.y)
            x, y, r0 = p.x, p.y, r
            while r < 9000 and (not volno(x, y, zakazy, 120) or na_ceste(x, y, 330)):
                r += 120
                x, y = polarne(uhel + (r - r0) * 0.004, r)
            if r != r0:
                a.set_actor_location(unreal.Vector(x, y, p.z), False, True)
                n += 1
        return n


def main(kroky="zem plot domy vybaveni porost dalka hory barvy"):
    s = Stavba()
    if kroky == "barvy":
        n = s.barvy()
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
        return f"přebarvených materiálů {n}; chyby: " + (", ".join(sorted(set(map(str, s.chyby)))) or "žádné")
    s.uklid()
    r, kroky = [], kroky.split()
    if "zem" in kroky:
        s.zem()
    if "plot" in kroky:
        r.append(f"polí plotu {s.plot()}")
    zakazy = s.domy() if "domy" in kroky else [(x, y, POLOMER_DOMU[j]) for j, x, y, _ in domy_kde()]
    r.append(f"domů {len(zakazy)}, odsunutých buků {s.odsun_buky(zakazy)}")
    veci = s.vybaveni() if "vybaveni" in kroky else []
    if "porost" in kroky:
        r.append(f"rostlin a kamenů {s.porost(zakazy + veci)}")
    if "dalka" in kroky:
        s.dalka(zakazy)
    if "hory" in kroky:
        r.append(f"hor {s.hory()}")
    if "barvy" in kroky:
        r.append(f"přebarvených materiálů {s.barvy()}")
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    r.append("chyby: " + (", ".join(sorted(set(map(str, s.chyby)))[:20]) or "žádné"))
    return "; ".join(r)
