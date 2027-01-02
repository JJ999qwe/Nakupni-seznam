"""Vloží milánskou zbroj (unreal/zbroj/SK_Milan_*.fbx a textury) na kostru rytíře do /Game/Klani/Rytir/Zbroj a zkontroluje ji.

Zdroje hledá v C:/Klani/Zbroj (nebo ve složce z main(slozka)). Když kosti nesedí na rytíře, skončí chybou a nic hotového neprohlásí;
bez těchto modelů si hráč v souboj.py nechá původní výstroj. Model vyrábí nastroje/zbroj_milan.py.
"""
import os
import re

CIL = "/Game/Klani/Rytir/Zbroj"
VZOR = "/Game/Knight2/Mesh/Parts/SK_pants"
M_ZBROJ = "/Game/Klani/Materialy/M_Zbroj"
MODELY = ("SK_Milan_telo", "SK_Milan_prilba")
POMOCNE = re.compile(r"(ik_|c_|eyelid_)|(?!lowerarm).*_twist_\d+_[lr]$")               # tyhle kosti zbroj nepoužívá a mít je nemusí: vedoucí kostra se s dílem páruje podle jmen
PLECH = dict(Rez=0.04, Hustota_rzi=14.0, Drsnost_lesk=0.2, Drsnost_mat=0.36, Vyska_blata=14.0)
# slot v modelu: (čísla, barva, textury)
MATERIALY = {
    "Milan_Platy": (PLECH, (0.62, 0.63, 0.65), dict(T_Normaly="T_Milan_Platy_N", T_ORM="T_Milan_Platy_ORM")),
    "Milan_Platy_hladke": (PLECH, (0.62, 0.63, 0.65), {}),
    "Milan_Mosaz": (dict(PLECH, Drsnost_lesk=0.3, Drsnost_mat=0.45), (0.52, 0.33, 0.12), {}),
    "Milan_Krouzky": (dict(Rez=0.0, Drsnost_lesk=0.4, Drsnost_mat=0.6, Vyska_blata=14.0), (0.5, 0.5, 0.52), dict(T_Barva="T_Milan_Krouzky_B", T_Normaly="T_Milan_Krouzky_N", T_ORM="T_Milan_Krouzky_ORM")),
    "Milan_Kuze": (dict(Kovovost=0.0, Rez=0.0, Drsnost_lesk=0.5, Drsnost_mat=0.8), (0.085, 0.045, 0.025), {}),
    "Milan_Popruhy": (dict(Kovovost=0.0, Rez=0.0, Drsnost_lesk=0.5, Drsnost_mat=0.8), (0.03, 0.018, 0.011), {}),
}


def main(slozka=None):
    import unreal
    EAL, MEL, AT = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.AssetToolsHelpers.get_asset_tools()
    slozka = slozka or unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/") + "/Zbroj"
    vypis, chyby = [], []

    def vloz(soubor, jmeno, moznosti=None):
        cesta = f"{slozka}/{soubor}"
        if not os.path.exists(cesta):
            raise RuntimeError(f"chybí soubor {cesta}")
        u = unreal.AssetImportTask()
        for k, h in dict(filename=cesta, destination_path=CIL, destination_name=jmeno, automated=True, replace_existing=True, save=False).items():
            u.set_editor_property(k, h)
        if moznosti:
            u.set_editor_property("options", moznosti)
        AT.import_asset_tasks([u])
        a = EAL.load_asset(f"{CIL}/{jmeno}")
        if not a:
            raise RuntimeError(f"{soubor} se nevložil")
        return a

    K = unreal.TextureCompressionSettings
    for jm, komprese, srgb in (("Platy_N", K.TC_NORMALMAP, False), ("Platy_ORM", K.TC_MASKS, False), ("Krouzky_N", K.TC_NORMALMAP, False), ("Krouzky_ORM", K.TC_MASKS, False), ("Krouzky_B", K.TC_DEFAULT, True)):
        t = vloz(f"T_Milan_{jm}.png", f"T_Milan_{jm}")
        t.set_editor_property("compression_settings", komprese)
        t.set_editor_property("srgb", srgb)
        t.set_editor_property("flip_green_channel", False)                      # zelený kanál už je otočený pro Unreal
        EAL.save_loaded_asset(t, False)

    zaklad, mi = EAL.load_asset(M_ZBROJ), {}
    for jm, (cisla, rgb, textury) in MATERIALY.items():
        cesta = f"{CIL}/MI_{jm}"
        m = EAL.load_asset(cesta) if EAL.does_asset_exist(cesta) else AT.create_asset(f"MI_{jm}", CIL, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(m, zaklad)
        o = m.get_editor_property("base_property_overrides")
        o.set_editor_property("override_two_sided", True)                       # plechy jsou jednoduché plochy, zevnitř by nebyly vidět
        o.set_editor_property("two_sided", True)
        m.set_editor_property("base_property_overrides", o)
        for k, h in cisla.items():
            MEL.set_material_instance_scalar_parameter_value(m, k, h)
        MEL.set_material_instance_vector_parameter_value(m, "Odstin", unreal.LinearColor(*rgb, 1))
        for k, h in textury.items():
            MEL.set_material_instance_texture_parameter_value(m, k, EAL.load_asset(f"{CIL}/{h}"))
        MEL.update_material_instance(m)
        EAL.save_loaded_asset(m, False)
        mi[jm] = m

    vzor = EAL.load_asset(VZOR)
    kostra = vzor.get_editor_property("skeleton")

    def klid(mesh):
        """klidové polohy a natočení kostí v prostoru postavy"""
        mod = unreal.SkeletonModifier()
        mod.set_skeletal_mesh(mesh)
        return {str(b): mod.get_bone_transform(b, True) for b in mod.get_all_bone_names()}
    K0 = klid(vzor)
    for jm in MODELY:
        o = unreal.FbxImportUI()
        for k, h in dict(import_mesh=True, import_as_skeletal=True, mesh_type_to_import=unreal.FBXImportType.FBXIT_SKELETAL_MESH, skeleton=kostra, import_animations=False, import_materials=False, import_textures=False, create_physics_asset=False).items():
            o.set_editor_property(k, h)
        d = o.get_editor_property("skeletal_mesh_import_data")
        for k, h in dict(normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS, update_skeleton_reference_pose=False, use_t0_as_ref_pose=False, preserve_smoothing_groups=True).items():
            d.set_editor_property(k, h)
        mesh = vloz(jm + ".fbx", jm, o)
        sloty = list(mesh.get_editor_property("materials"))
        for s in sloty:
            n = str(s.get_editor_property("material_slot_name"))
            if n not in mi:
                chyby.append(f"{jm}: neznámý materiál {n}")
                continue
            s.set_editor_property("material_interface", mi[n])
        mesh.set_editor_property("materials", sloty)
        K1, posun, uhel, vynechane = klid(mesh), (0.0, ""), (0.0, ""), []
        for b, t in K0.items():
            if b not in K1:
                (vynechane if POMOCNE.match(b) else chyby).append(b if POMOCNE.match(b) else f"{jm}: chybí kost {b}")
                continue
            a, c = t.rotation, K1[b].rotation
            s = min(1.0, abs(a.x * c.x + a.y * c.y + a.z * c.z + a.w * c.w))
            posun = max(posun, ((t.translation - K1[b].translation).length(), b))
            uhel = max(uhel, (2 * unreal.MathLibrary.acos(s) * 57.2958, b))
        if posun[0] > 0.5 or uhel[0] > 1.5:
            chyby.append(f"{jm}: kosti nesedí na rytíře, posun {posun[0]:.2f} cm ({posun[1]}), natočení {uhel[0]:.1f}° ({uhel[1]})")
        m = mesh.get_bounds()
        vypis.append(f"{jm}: sloty {[str(s.get_editor_property('material_slot_name')) for s in sloty]}, střed {m.origin}, polovina rozměru {m.box_extent}, kosti do {posun[0]:.2f} cm a {uhel[0]:.1f}°, bez {len(vynechane)} pomocných kostí")
        if chyby:
            EAL.delete_asset(f"{CIL}/{jm}")                                     # vadný model ve hře nezůstane, souboj.py nechá původní výstroj
        else:
            EAL.save_loaded_asset(mesh, False)
    return "\n".join(vypis + ["!! " + c for c in chyby])
