"""Krok 2: společný materiál pro kov, kůži i látku s opotřebením, rzí a blátem od nohou.

Založí /Game/Klani/Materialy/M_Zbroj a instance pro zbroj, látky a dočasný povrch arény. Textury (barva, normály, ORM) se vkládají do instancí.
ORM = R zastínění, G drsnost, B kovovost. Tak je balí i Megascans pro Unreal.
"""
import os

import unreal

SLOZKA = "/Game/Klani/Materialy"
MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary
P = unreal.MaterialProperty
chyby = []


def nahraj(soubor, nazev, komprese, srgb):
    """neutrální výchozí textura; komprese musí sedět s typem vzorkování v materiálu"""
    cesta = f"{SLOZKA}/{nazev}"
    if not EAL.does_asset_exist(cesta):
        t = unreal.AssetImportTask()
        for k, v in dict(filename=os.path.join(os.path.dirname(os.path.abspath(__file__)), soubor), destination_path=SLOZKA,
                         destination_name=nazev, automated=True, replace_existing=False, save=False).items():
            t.set_editor_property(k, v)
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
        tex = EAL.load_asset(cesta)
        tex.set_editor_property("compression_settings", komprese)
        tex.set_editor_property("srgb", srgb)
        EAL.save_loaded_asset(tex)
    return EAL.load_asset(cesta)


class Graf:
    def __init__(self, mat):
        self.mat, self.n = mat, 0

    def uzel(self, trida, vstupy=None, **vlastnosti):
        """vstupy: {pin: uzel nebo (uzel, výstup)}"""
        self.n += 1
        e = MEL.create_material_expression(self.mat, trida, -2400 + (self.n % 9) * 240, -900 + (self.n // 9) * 260)
        for k, v in vlastnosti.items():
            e.set_editor_property(k, v)
        for pin, zdroj in (vstupy or {}).items():
            z, vystup = zdroj if isinstance(zdroj, tuple) else (zdroj, "")
            if not MEL.connect_material_expressions(z, vystup, e, pin):
                chyby.append(f"{trida.__name__}.{pin}")
        return e

    def cislo(self, nazev, hodnota, skupina):
        return self.uzel(unreal.MaterialExpressionScalarParameter, parameter_name=nazev, default_value=hodnota, group=skupina)

    def barva(self, nazev, rgb, skupina):
        return self.uzel(unreal.MaterialExpressionVectorParameter, parameter_name=nazev, default_value=unreal.LinearColor(*rgb, 1), group=skupina)

    def krat(self, a, b): return self.uzel(unreal.MaterialExpressionMultiply, {"A": a, "B": b})
    def plus(self, a, b): return self.uzel(unreal.MaterialExpressionAdd, {"A": a, "B": b})
    def minus(self, a, b): return self.uzel(unreal.MaterialExpressionSubtract, {"A": a, "B": b})
    def deleno(self, a, b): return self.uzel(unreal.MaterialExpressionDivide, {"A": a, "B": b})
    def mix(self, a, b, t): return self.uzel(unreal.MaterialExpressionLinearInterpolate, {"A": a, "B": b, "Alpha": t})
    def orez(self, a): return self.uzel(unreal.MaterialExpressionSaturate, {"": a})
    def konst(self, v): return self.uzel(unreal.MaterialExpressionConstant, r=v)

    def sum(self, uv, hustota, urovne):
        """šum podle UV, takže na pohybující se postavě neplave"""
        poz = self.uzel(unreal.MaterialExpressionAppendVector, {"A": self.krat(uv, hustota), "B": self.konst(0.0)})
        # Noise přes output_max přetéká, bez oříznutí se rez a bláto dělají i tam, kde jsou vypnuté
        return self.orez(self.uzel(unreal.MaterialExpressionNoise, {"": poz}, scale=1.0, levels=urovne, output_min=0.0, output_max=1.0))

    def vyska(self, trida):
        return self.uzel(unreal.MaterialExpressionComponentMask, {"": self.uzel(trida)}, r=False, g=False, b=True, a=False)

    def textura(self, nazev, tex, druh):
        return self.uzel(unreal.MaterialExpressionTextureSampleParameter2D, parameter_name=nazev, group="Textury",
                         texture=tex, sampler_type=druh)


def zaloz_material():
    cesta = f"{SLOZKA}/M_Zbroj"
    if EAL.does_asset_exist(cesta):
        mat = EAL.load_asset(cesta)
        MEL.delete_all_material_expressions(mat)  # postaví se znovu, instance si hodnoty nechají
    else:
        mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_Zbroj", SLOZKA, unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property("used_with_skeletal_mesh", True)
    mat.set_editor_property("used_with_nanite", True)
    g = Graf(mat)
    S, K = unreal.MaterialSamplerType, unreal.TextureCompressionSettings

    tb = g.textura("T_Barva", nahraj("vychozi_bila.png", "T_Vychozi_Barva", K.TC_DEFAULT, True), S.SAMPLERTYPE_COLOR)
    tn = g.textura("T_Normaly", nahraj("vychozi_normala.png", "T_Vychozi_Normaly", K.TC_NORMALMAP, False), S.SAMPLERTYPE_NORMAL)
    # výchozí bílá = ORM nic nemění, dokud ho v instanci nenahradíte
    to = g.textura("T_ORM", nahraj("vychozi_bila.png", "T_Vychozi_ORM", K.TC_MASKS, False), S.SAMPLERTYPE_MASKS)
    uv = g.uzel(unreal.MaterialExpressionTextureCoordinate)

    barva = g.krat((tb, "RGB"), g.barva("Odstin", (0.56, 0.57, 0.58), "Povrch"))
    kov = g.krat((to, "B"), g.cislo("Kovovost", 1.0, "Povrch"))
    # lesk je nerovnoměrný: šmouhy a škrábance mění drsnost, ne barvu
    smouhy = g.sum(uv, g.cislo("Hustota_smouh", 9.0, "Opotrebeni"), 4)
    drsnost = g.mix(g.cislo("Drsnost_lesk", 0.28, "Povrch"), g.cislo("Drsnost_mat", 0.55, "Povrch"), smouhy)
    drsnost = g.krat((to, "G"), drsnost)

    # rez: skvrny, práh posouvá parametr Rez
    skvrny = g.sum(uv, g.cislo("Hustota_rzi", 5.0, "Opotrebeni"), 5)
    rez = g.orez(g.krat(g.minus(skvrny, g.minus(g.konst(1.0), g.cislo("Rez", 0.3, "Opotrebeni"))), g.konst(5.0)))
    barva = g.mix(barva, g.barva("Barva_rzi", (0.13, 0.055, 0.025), "Opotrebeni"), rez)

    # bláto: od chodidel nahoru, okraj rozbíjí šum
    od_stredu = g.minus(g.vyska(unreal.MaterialExpressionWorldPosition), g.vyska(unreal.MaterialExpressionActorPositionWS))
    od_nohou = g.plus(od_stredu, g.cislo("Stred_nad_zemi", 90.0, "Blato"))
    pod_hranou = g.deleno(g.minus(g.cislo("Vyska_blata", 45.0, "Blato"), od_nohou), g.cislo("Prechod_blata", 30.0, "Blato"))
    blato = g.orez(g.plus(pod_hranou, g.minus(skvrny, g.konst(0.5))))
    barva = g.mix(barva, g.barva("Barva_blata", (0.055, 0.038, 0.024), "Blato"), blato)

    kov = g.mix(g.mix(kov, g.konst(0.0), rez), g.konst(0.0), blato)
    drsnost = g.mix(g.mix(drsnost, g.konst(0.88), rez), g.cislo("Drsnost_blata", 0.5, "Blato"), blato)

    for uzel, vystup, vlastnost in ((barva, "", P.MP_BASE_COLOR), (kov, "", P.MP_METALLIC), (drsnost, "", P.MP_ROUGHNESS), (tn, "RGB", P.MP_NORMAL), (to, "R", P.MP_AMBIENT_OCCLUSION)):
        if not MEL.connect_material_property(uzel, vystup, vlastnost):
            chyby.append(str(vlastnost))
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat, False)
    return mat


# název: (čísla, barva povrchu, barva skvrn místo rzi)
INSTANCE = {
    "MI_Platy_osoupane": (dict(Rez=0.14, Hustota_rzi=14.0), (0.56, 0.57, 0.58), None),
    "MI_Platy_cerne": (dict(Rez=0.09, Hustota_rzi=14.0, Drsnost_lesk=0.35, Drsnost_mat=0.62), (0.05, 0.05, 0.055), None),
    "MI_Krouzky": (dict(Rez=0.2, Hustota_rzi=20.0, Drsnost_lesk=0.38, Drsnost_mat=0.65), (0.36, 0.36, 0.37), None),
    "MI_Kuze": (dict(Kovovost=0.0, Rez=0.0, Drsnost_lesk=0.5, Drsnost_mat=0.8), (0.085, 0.045, 0.025), None),
    "MI_Platno_cervene": (dict(Kovovost=0.0, Rez=0.0, Drsnost_lesk=0.85, Drsnost_mat=1.0, Vyska_blata=60.0), (0.13, 0.016, 0.016), None),
    # dočasný povrch arény, než ho nahradí Megascans; deska má 120 m, proto velké hustoty
    "MI_Hlina": (dict(Kovovost=0.0, Rez=0.6, Hustota_rzi=40.0, Hustota_smouh=300.0, Drsnost_lesk=0.6, Drsnost_mat=0.95, Vyska_blata=-200.0),
                 (0.17, 0.125, 0.08), (0.10, 0.072, 0.045)),
    "MI_Drevo": (dict(Kovovost=0.0, Rez=0.0, Drsnost_lesk=0.75, Drsnost_mat=0.95, Vyska_blata=25.0, Stred_nad_zemi=75.0), (0.20, 0.14, 0.09), None),
}


def zaloz_instance(mat):
    """založí chybějící instance; hodnoty z tabulky nastaví pokaždé znovu"""
    for nazev, (cisla, rgb, skvrny) in INSTANCE.items():
        if EAL.does_asset_exist(f"{SLOZKA}/{nazev}"):
            mi = EAL.load_asset(f"{SLOZKA}/{nazev}")
        else:
            mi = unreal.AssetToolsHelpers.get_asset_tools().create_asset(nazev, SLOZKA, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
            MEL.set_material_instance_parent(mi, mat)
        for k, v in cisla.items():
            MEL.set_material_instance_scalar_parameter_value(mi, k, v)
        MEL.set_material_instance_vector_parameter_value(mi, "Odstin", unreal.LinearColor(*rgb, 1))
        if skvrny:
            MEL.set_material_instance_vector_parameter_value(mi, "Barva_rzi", unreal.LinearColor(*skvrny, 1))
        MEL.update_material_instance(mi)
        EAL.save_loaded_asset(mi, False)


def oblec_zkousku():
    plan = {"Zkouska_0": "MI_Platy_osoupane", "Zkouska_1": "MI_Platy_cerne", "Mereni_0": "MI_Krouzky", "Mereni_1": "MI_Platno_cervene",
            "Zem": "MI_Hlina"}
    hotovo = 0
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        nazev = a.get_actor_label()
        mi = "MI_Drevo" if nazev.startswith("Palisada_") else plan.get(nazev)
        if not mi:
            continue
        c = a.get_component_by_class(unreal.StaticMeshComponent)
        c.modify()                                # bez toho by se obarvení neuložilo do mapy
        c.set_material(0, EAL.load_asset(f"{SLOZKA}/{mi}"))
        hotovo += 1
    if not hotovo:
        unreal.log_warning("V otevřené mapě není co obarvit. Otevřete /Game/Klani/Arena.")
        return
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    # kamera před zkušební koule
    unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).set_level_viewport_camera_info(
        unreal.Vector(-480, 0, 190), unreal.Rotator(pitch=-4, yaw=0, roll=0))


zaloz_instance(zaloz_material())
oblec_zkousku()
if chyby:
    unreal.log_error("Nepropojené uzly: " + ", ".join(chyby))
else:
    unreal.log("Materiály jsou hotové, bez chyb.")
