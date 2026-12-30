"""Krok 3: buky kolem arény a rytíři na ukázku. Potřebuje mapu /Game/Klani/Arena a balíčky European Beech a Knight 2.

Spuštění v editoru: Tools > Execute Python Script. Dá se spustit znovu, předtím uklidí jen to, co sám postavil
(věci s názvem Buk_* a Rytir_*).
"""
import math
import random

import unreal

MAPA = "/Game/Klani/Arena"
BUKY = "/Game/EuropeanBeech/Geometry/SimpleWind/SM_EuropeanBeech_"
RYTIR = "/Game/Knight2/Mesh/Full/SK_Knight2_skin_"
KLID = "/Game/Knight2/Animations/Demo/ThirdPersonIdle"
MATERIALY = "/Game/Klani/Rytir"
BARVY = {"MI_Knight2_things_top": {"Desaturation": 0.45, "Base_color_multiply": 0.55},            # tunika, kroužky, ramena
         "MI_Knight2_thihgs_down_shield": {"Desaturation": 0.55, "Base_color_multiply": 0.5}}     # kalhoty, holeně, helma
SLUNCE_OD = 218.0         # odkud svítí slunce (stupně); tam smí jen nízké stromy, aby aréna zůstala světlá

EAL = unreal.EditorAssetLibrary
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
chyby = []


def otevri():
    svet = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if not svet or svet.get_path_name().split(".")[0] != MAPA:
        if not levels.load_level(MAPA):
            raise RuntimeError("Nejdřív spusťte vse.py, chybí mapa Arena.")


def uklid():
    for a in actors.get_all_level_actors():
        if a.get_actor_label().startswith(("Buk_", "Rytir_")):
            actors.destroy_actor(a)


def poloz(cesta, nazev, x, y, yaw, meritko, slozka):
    mesh = EAL.load_asset(cesta)
    if not mesh:
        chyby.append(cesta)
        return None
    a = actors.spawn_actor_from_object(mesh, unreal.Vector(x, y, 0), unreal.Rotator(pitch=0, yaw=yaw, roll=0))
    a.set_actor_label(nazev)
    a.set_actor_scale3d(unreal.Vector(meritko, meritko, meritko))
    a.set_folder_path(slozka)
    return a


def odlehci(a, r):
    """vítr v listí jen zblízka, stíny stromů se nepřepočítávají každý snímek"""
    c = a.get_component_by_class(unreal.StaticMeshComponent)
    for jmeno, hodnota in (("world_position_offset_disable_distance", 2200),
                           ("shadow_cache_invalidation_behavior", unreal.ShadowCacheInvalidationBehavior.STATIC),
                           ("visible_in_ray_tracing", False),
                           ("affect_dynamic_indirect_lighting", r < 2200),
                           ("cast_contact_shadow", False)):
        try:
            c.set_editor_property(jmeno, hodnota)
        except Exception as e:
            unreal.log_warning(f"Nenastaveno {jmeno}: {e}")


def od_slunce(uhel):
    return abs((uhel - SLUNCE_OD + 180) % 360 - 180)


def zasad():
    nahoda = random.Random(7)
    pocet, mista = 0, []
    # (počet, nejblíž, nejdál, druhy, rozestup)
    rady = ((16, 1750, 2700, ("Forest_04", "Forest_05", "Forest_06", "Forest_07"), 520),
            (26, 2700, 5300, ("Forest_02", "Forest_03", "Forest_04"), 760),
            (26, 1450, 3600, ("Forest_08", "Sapling_01", "Sapling_02", "Sapling_03", "Sapling_04"), 260))
    for kolik, blizko, daleko, druhy, rozestup in rady:
        zbyva, pokusy = kolik, 0
        while zbyva and pokusy < 900:
            pokusy += 1
            uhel, r = nahoda.uniform(0, 360), nahoda.uniform(blizko, daleko)
            druh = nahoda.choice(druhy)
            if od_slunce(uhel) < 48 and druh[:9] in ("Forest_02", "Forest_03", "Forest_04", "Forest_05"):
                continue
            if od_slunce(uhel) < 48 and druh in ("Forest_06", "Forest_07") and r < 2600:
                continue
            if min(uhel, 360 - uhel) < 7 and r < 2600:
                continue                               # průhled branou
            x, y = r * math.cos(math.radians(uhel)), r * math.sin(math.radians(uhel))
            if any(math.hypot(x - a, y - b) < rozestup for a, b in mista):
                continue
            strom = poloz(f"{BUKY}{druh}", f"Buk_{pocet:02d}", x, y, nahoda.uniform(0, 360), nahoda.uniform(0.85, 1.12), "Buky")
            if strom:
                odlehci(strom, r)
                mista.append((x, y))
                pocet += 1
            zbyva -= 1
    return pocet


def ztlum_barvy():
    """vlastní verze materiálů rytíře; stažený balíček zůstává, jak přišel"""
    nastroje = unreal.AssetToolsHelpers.get_asset_tools()
    hotove = {}
    for puvodni, hodnoty in BARVY.items():
        jmeno = puvodni.replace("MI_Knight2_", "MI_Rytir_")
        cesta = f"{MATERIALY}/{jmeno}"
        mi = EAL.load_asset(cesta) if EAL.does_asset_exist(cesta) else nastroje.create_asset(
            jmeno, MATERIALY, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        predek = EAL.load_asset(f"/Game/Knight2/Materials/{puvodni}")
        if not mi or not predek:
            chyby.append(puvodni)
            continue
        unreal.MaterialEditingLibrary.set_material_instance_parent(mi, predek)
        for h, v in hodnoty.items():
            unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi, h, v)
        unreal.MaterialEditingLibrary.update_material_instance(mi)
        EAL.save_loaded_asset(mi)
        hotove[puvodni] = mi
    return hotove


def postav_rytire():
    barvy = ztlum_barvy()
    anim = EAL.load_asset(KLID)
    for i, y in enumerate((-150, 0, 150), 1):
        a = poloz(f"{RYTIR}{i}", f"Rytir_{i}", -120, y, 90, 1.0, "Rytiri")
        if not a:
            continue
        c = a.get_component_by_class(unreal.SkeletalMeshComponent)
        c.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
        c.set_editor_property("animation_data", unreal.SingleAnimationPlayData(anim_to_play=anim, saved_looping=True, saved_playing=True))
        c.set_update_animation_in_editor(True)
        for slot in range(c.get_num_materials()):
            m = c.get_material(slot)
            if m and m.get_name() in barvy:
                c.set_material(slot, barvy[m.get_name()])
    # zkušební válce a koule dozadu, ať nepřekážejí
    for a in actors.get_all_level_actors():
        n = a.get_actor_label()
        if n.startswith(("Mereni_", "Zkouska_")):
            p = a.get_actor_location()
            a.set_actor_location(unreal.Vector(650, -480 if n.endswith("0") else 480, p.z), False, False)


otevri()
uklid()
stromu = zasad()
postav_rytire()
unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).set_level_viewport_camera_info(
    unreal.Vector(-560, 0, 165), unreal.Rotator(pitch=2, yaw=0, roll=0))
levels.save_current_level()
if chyby:
    unreal.log_error("Chybí: " + ", ".join(sorted(set(chyby))))
unreal.log(f"Hotovo: {stromu} buků a rytíři stojí v aréně.")
