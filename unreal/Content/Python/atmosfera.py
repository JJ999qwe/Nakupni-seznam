"""Krok 1: světlé mlhavé ráno v aréně. Založí mapu /Game/Klani/Arena se světlem, mlhou a barvami.

Spuštění v editoru: Tools > Execute Python Script. Když mapa už existuje, skript jen znovu nastaví
světlo, mlhu a obraz podle hodnot níže. Postavené a posunuté věci nechá být.
"""
import unreal

MAPA = "/Game/Klani/Arena"

SKLON_SLUNCE = (-34, 38, 0)                       # pitch, yaw, roll; blíž k nule = nižší slunce a delší stíny
SLUNCE = dict(intensity=12.0, use_temperature=False,   # barvu světla dává atmosféra
              light_source_angle=2.0,             # výchozí 0.54; větší = měkčí okraj stínu
              volumetric_scattering_intensity=1.2, atmosphere_sun_light=True)
OBLOHA = dict(real_time_capture=True, intensity=1.3, volumetric_scattering_intensity=1.0)
ATMOSFERA = dict(mie_scattering_scale=0.006)      # vyšší = víc oparu, ale tmavší a hnědší světlo
MLHA = dict(fog_density=0.012, fog_height_falloff=0.3, start_distance=300.0,
            # bez vlastní barvy je vzdálená mlha černá a zatmí celou oblohu
            fog_inscattering_luminance=unreal.LinearColor(0.30, 0.36, 0.44, 1.0),
            enable_volumetric_fog=True, volumetric_fog_scattering_distribution=0.5,
            volumetric_fog_extinction_scale=1.0, volumetric_fog_distance=7000.0)
OBRAZ = dict(
    auto_exposure_min_brightness=0.0, auto_exposure_max_brightness=5.0,   # EV100
    auto_exposure_bias=0.4, auto_exposure_speed_up=1.5, auto_exposure_speed_down=0.8,
    white_temp=6100.0,                                                    # trochu chladnější
    color_saturation=unreal.Vector4(1, 1, 1, 0.9), color_contrast=unreal.Vector4(1, 1, 1, 1.0),
    bloom_intensity=0.35, vignette_intensity=0.2, film_grain_intensity=0.05,
    motion_blur_amount=0.3, lumen_final_gather_quality=1.5, lumen_reflection_quality=1.5)

levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def nastav(obj, hodnoty):
    for jmeno, hodnota in hodnoty.items():
        try:
            obj.set_editor_property(jmeno, hodnota)
        except Exception as e:  # jiná verze enginu: ohlas a pokračuj
            unreal.log_warning(f"Nenastaveno {jmeno}: {e}")


def pridej(trida, nazev, pozice=(0, 0, 0), rotace=(0, 0, 0)):
    """rotace = (pitch, yaw, roll)"""
    a = actors.spawn_actor_from_class(trida, unreal.Vector(*pozice),
                                      unreal.Rotator(pitch=rotace[0], yaw=rotace[1], roll=rotace[2]))
    a.set_actor_label(nazev)
    return a


def zajisti(trida, nazev, pozice=(0, 0, 0), rotace=(0, 0, 0)):
    """najde věc podle názvu, jinak ji založí"""
    for a in actors.get_all_level_actors():
        if isinstance(a, trida) and a.get_actor_label() == nazev:
            return a
    return pridej(trida, nazev, pozice, rotace)


def teleso(tvar, nazev, pozice, meritko, yaw=0.0):
    mesh = unreal.EditorAssetLibrary.load_asset(f"/Engine/BasicShapes/{tvar}")
    a = actors.spawn_actor_from_object(mesh, unreal.Vector(*pozice), unreal.Rotator(pitch=0, yaw=yaw, roll=0))
    a.set_actor_label(nazev)
    a.set_actor_scale3d(unreal.Vector(*meritko))
    return a


def otevri_mapu():
    """vrátí True, když je mapa nová a je potřeba postavit arénu"""
    if not unreal.EditorAssetLibrary.does_asset_exist(MAPA):
        if not levels.new_level(MAPA):
            raise RuntimeError("Mapu se nepodařilo založit.")
        return True
    svet = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if not svet or svet.get_path_name().split(".")[0] != MAPA:
        if not levels.load_level(MAPA):
            raise RuntimeError("Mapu se nepodařilo otevřít.")
    return False


def nastav_svetlo():
    slunce = zajisti(unreal.DirectionalLight, "Slunce", (0, 0, 1000), SKLON_SLUNCE)
    slunce.set_actor_rotation(unreal.Rotator(pitch=SKLON_SLUNCE[0], yaw=SKLON_SLUNCE[1], roll=SKLON_SLUNCE[2]), False)
    s = slunce.get_component_by_class(unreal.DirectionalLightComponent)
    s.set_mobility(unreal.ComponentMobility.MOVABLE)
    nastav(s, SLUNCE)

    o = zajisti(unreal.SkyLight, "Obloha").get_component_by_class(unreal.SkyLightComponent)
    o.set_mobility(unreal.ComponentMobility.MOVABLE)
    nastav(o, OBLOHA)

    nastav(zajisti(unreal.SkyAtmosphere, "Atmosfera").get_component_by_class(unreal.SkyAtmosphereComponent), ATMOSFERA)
    zajisti(unreal.VolumetricCloud, "Mraky")
    nastav(zajisti(unreal.ExponentialHeightFog, "Mlha").get_component_by_class(unreal.ExponentialHeightFogComponent), MLHA)

    pp = zajisti(unreal.PostProcessVolume, "Obraz")
    pp.set_editor_property("unbound", True)
    settings = pp.get_editor_property("settings")
    for jmeno, hodnota in OBRAZ.items():
        nastav(settings, {f"override_{jmeno}": True, jmeno: hodnota})
    pp.set_editor_property("settings", settings)


def postav_arenu():
    # hrubá aréna ve skutečném měřítku (cm), později ji nahradí Megascans
    teleso("Plane", "Zem", (0, 0, 0), (120, 120, 1))
    for i in range(48):
        if i in (0, 47):
            continue  # brána
        uhel = i * 7.5
        smer = unreal.Rotator(pitch=0, yaw=uhel, roll=0).get_forward_vector()
        teleso("Cube", f"Palisada_{i:02d}", (smer.x * 1090, smer.y * 1090, 75), (0.2, 1.4, 1.5), uhel)
    # 180cm postavy kvůli měřítku a zkoušce materiálu zbroje
    for i, y in enumerate((-110, 110)):
        teleso("Cylinder", f"Mereni_{i}", (0, y, 90), (0.45, 0.45, 1.8))
        teleso("Sphere", f"Zkouska_{i}", (0, y, 215), (0.6, 0.6, 0.6))
    pridej(unreal.PlayerStart, "Start", (-500, 0, 100))


def main():
    nova = otevri_mapu()
    nastav_svetlo()
    if nova:
        postav_arenu()
    levels.save_current_level()
    unreal.log("Aréna a světlo jsou hotové. Teď spusťte materialy.py.")


main()
