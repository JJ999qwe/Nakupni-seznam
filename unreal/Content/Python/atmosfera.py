"""Krok 1: mlhavé ráno v aréně. Založí mapu /Game/Klani/Arena se světlem, mlhou a barvami.

Spuštění v editoru: Tools > Execute Python Script. Existující mapu Arena skript nepřepíše.
Hodnoty nahoře jsou výchozí bod. Dolaďte je okem ve viewportu.
"""
import unreal

MAPA = "/Game/Klani/Arena"

SLUNCE = dict(intensity=12.0, use_temperature=True, temperature=5200.0,
              light_source_angle=2.5,             # výchozí 0.54; větší = měkčí okraj stínu
              volumetric_scattering_intensity=1.6, atmosphere_sun_light=True)
OBLOHA = dict(real_time_capture=True, intensity=1.0, volumetric_scattering_intensity=1.0)
ATMOSFERA = dict(mie_scattering_scale=0.02)       # více prachu a vlhka ve vzduchu
MLHA = dict(fog_density=0.03, fog_height_falloff=0.35, start_distance=300.0,
            enable_volumetric_fog=True, volumetric_fog_scattering_distribution=0.6,
            volumetric_fog_extinction_scale=1.4, volumetric_fog_distance=7000.0)
OBRAZ = dict(
    auto_exposure_min_brightness=0.0, auto_exposure_max_brightness=5.0,   # EV100
    auto_exposure_bias=-0.3, auto_exposure_speed_up=1.5, auto_exposure_speed_down=0.8,
    white_temp=6100.0,                                                    # trochu chladnější
    color_saturation=unreal.Vector4(1, 1, 1, 0.78), color_contrast=unreal.Vector4(1, 1, 1, 1.06),
    bloom_intensity=0.35, vignette_intensity=0.4, film_grain_intensity=0.12,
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


def teleso(tvar, nazev, pozice, meritko, yaw=0.0):
    mesh = unreal.EditorAssetLibrary.load_asset(f"/Engine/BasicShapes/{tvar}")
    a = actors.spawn_actor_from_object(mesh, unreal.Vector(*pozice), unreal.Rotator(pitch=0, yaw=yaw, roll=0))
    a.set_actor_label(nazev)
    a.set_actor_scale3d(unreal.Vector(*meritko))
    return a


def main():
    if unreal.EditorAssetLibrary.does_asset_exist(MAPA):
        unreal.log_warning(f"{MAPA} už existuje, nic neměním. Pro nový pokus ji přejmenujte.")
        return
    if not levels.new_level(MAPA):
        raise RuntimeError("Mapu se nepodařilo založit.")

    slunce = pridej(unreal.DirectionalLight, "Slunce", (0, 0, 1000), (-16, 38, 0))
    s = slunce.get_component_by_class(unreal.DirectionalLightComponent)
    s.set_mobility(unreal.ComponentMobility.MOVABLE)
    nastav(s, SLUNCE)

    o = pridej(unreal.SkyLight, "Obloha").get_component_by_class(unreal.SkyLightComponent)
    o.set_mobility(unreal.ComponentMobility.MOVABLE)
    nastav(o, OBLOHA)

    nastav(pridej(unreal.SkyAtmosphere, "Atmosfera").get_component_by_class(unreal.SkyAtmosphereComponent), ATMOSFERA)
    pridej(unreal.VolumetricCloud, "Mraky")
    nastav(pridej(unreal.ExponentialHeightFog, "Mlha").get_component_by_class(unreal.ExponentialHeightFogComponent), MLHA)

    pp = pridej(unreal.PostProcessVolume, "Obraz")
    pp.set_editor_property("unbound", True)
    settings = pp.get_editor_property("settings")
    for jmeno, hodnota in OBRAZ.items():
        nastav(settings, {f"override_{jmeno}": True, jmeno: hodnota})
    pp.set_editor_property("settings", settings)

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
    levels.save_current_level()
    unreal.log("Aréna je hotová. Teď spusťte materialy.py.")


main()
