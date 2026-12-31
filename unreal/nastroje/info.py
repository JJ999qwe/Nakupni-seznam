# Vypíše modely porostu a dálky: trojúhelníky, Nanite, materiály a jejich nastavitelné hodnoty. Nic nemění.
MEL, EAL = unreal.MaterialEditingLibrary, unreal.EditorAssetLibrary
P3, MG, SM = "/Game/Megascans/3D_Plants", "/Game/Megascans/3D_Assets", "/Game/ThirdParty/PN_interactiveSpruceForest/Meshes"
modely = [f"{SM}/full/high/spruce_full_01", f"{SM}/half/low/spruce_half_01_low", f"{P3}/GroundCoverA/SM_GroundCover_02", f"{P3}/GroundCoverA/SM_GroundCover_06", f"{P3}/ThatchingGrass/SM_ThatchingGrass00_V2",
          f"{P3}/LeafyDandelions/SM_LeafyDandelions_00", f"{P3}/FernB/SM_FernB_00", f"{MG}/MossyStonesPack/SM_MossyStonesPack_00"]
r, videno, akteri = [], set(), unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
for a in akteri:
    if a.get_actor_label().startswith(("Buk_", "Hora_")):
        for k in a.get_components_by_class(unreal.StaticMeshComponent):
            if k.static_mesh:
                modely.append(k.static_mesh.get_path_name().split(".")[0])
cislo = lambda h: f"{h:.3g}"
for c in dict.fromkeys(modely):
    m = EAL.load_asset(c)
    if not m:
        r.append(f"{c}: chybí")
        continue
    b = m.get_bounding_box()
    r.append(f"## {m.get_name()}: {m.get_num_triangles(0)} trojúhelníků, úrovní {m.get_num_lods()}, Nanite {m.get_editor_property('nanite_settings').get_editor_property('enabled')}, výška {b.max.z - b.min.z:.0f}")
    for s in m.static_materials:
        i = s.material_interface
        if not i or i.get_path_name() in videno:
            continue
        videno.add(i.get_path_name())
        z = i.get_base_material()
        r.append(f"  {i.get_path_name().split('.')[0]} < {z.get_name()} {str(z.get_editor_property('blend_mode')).split('.')[-1][:22]} {str(z.get_editor_property('shading_model')).split('.')[-1][:26]}")
        if isinstance(i, unreal.MaterialInstanceConstant):
            r.append("    čísla: " + ", ".join(f"{n}={cislo(MEL.get_material_instance_scalar_parameter_value(i, n))}" for n in MEL.get_scalar_parameter_names(i)))
            r.append("    barvy: " + ", ".join(f"{n}=" + "/".join(cislo(x) for x in MEL.get_material_instance_vector_parameter_value(i, n).to_tuple()[:3]) for n in MEL.get_vector_parameter_names(i)))
            r.append("    přepínače: " + ", ".join(f"{n}={int(MEL.get_material_instance_static_switch_parameter_value(i, n))}" for n in MEL.get_static_switch_parameter_names(i)))
"\n".join(r)
