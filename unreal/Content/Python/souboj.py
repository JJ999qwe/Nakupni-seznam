"""Postaví hratelný souboj: bojovníka, hráče, soupeře, pravidla kola, obrazovku, animace a zvuky.

Spouští se v editoru přes propojení s Claude (potřebuje nástroj call_tool):
    import souboj; await souboj.main(call_tool)
Dá se pouštět opakovaně: co už existuje, jen přepíše podle souboj_logika.py.
"""
import importlib
import os

import unreal

import souboj_logika as L
import souboj_zapis as Z

S = "/Game/Klani/Souboj"
ZV = "/Game/Klani/Zvuky"
EAL = unreal.EditorAssetLibrary
BEL = unreal.BlueprintEditorLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
TYPY = {"F": "Float (double-precision)", "I": "Integer", "B": "Boolean", "S": "String", "BOJ": S + "/BP_Bojovnik Object Reference", "HRA": S + "/BP_Hrac Object Reference",
        "MON": "AnimMontage Object Reference", "ZV": "Array of SoundBase Object Reference", "MID": "MaterialInstanceDynamic Object Reference", "ZAV": S + "/BP_Zaver Object Reference", "ROT": "Rotator Structure", "VEK": "Vector Structure"}
SADY = {"ZvSvih": "svih", "ZvTezky": "svih_tezky", "ZvCink": "cink", "ZvDokonaly": "dokonaly", "ZvZbroj": "platy krouzky", "ZvTelo": "telo", "ZvHlas": "hlas", "ZvKrok": "krok",
        "ZvCinkani": "cinkani", "ZvPad": "pad", "ZvKop": "kop", "ZvDech": "dech", "ZvJasot": "jasot"}


def zvuky():
    slozka = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "zvuky")
    ulohy = []
    for f in sorted(os.listdir(slozka)):
        if f.endswith(".ogg") and not EAL.does_asset_exist(f"{ZV}/{f[:-4]}"):
            t = unreal.AssetImportTask()
            for k, v in dict(filename=os.path.join(slozka, f), destination_path=ZV, automated=True, save=True, replace_existing=True).items():
                t.set_editor_property(k, v)
            ulohy.append(t)
    if ulohy:
        AT.import_asset_tasks(ulohy)
    for n in ("S_dav_1", "S_vitr_1"):
        w = EAL.load_asset(f"{ZV}/{n}")
        w.set_editor_property("looping", True)
        EAL.save_loaded_asset(w)
    if not EAL.does_asset_exist(ZV + "/SA_Arena"):
        a = AT.create_asset("SA_Arena", ZV, unreal.SoundAttenuation, unreal.SoundAttenuationFactory())
        n = a.get_editor_property("attenuation")
        n.set_editor_property("falloff_distance", 3500.0)
        n.set_editor_property("attenuation_shape_extents", unreal.Vector(350, 0, 0))
        a.set_editor_property("attenuation", n)
        EAL.save_loaded_asset(a)
    return len(ulohy)


def materialy():
    """Jiskra (svítí), krev (lesklá, tmavá) a krvavá stopa na zemi."""
    MEL = unreal.MaterialEditingLibrary

    def novy(jmeno):
        if EAL.does_asset_exist(f"{S}/{jmeno}"):
            m = EAL.load_asset(f"{S}/{jmeno}")
            MEL.delete_all_material_expressions(m)
            return m
        return AT.create_asset(jmeno, S, unreal.Material, unreal.MaterialFactoryNew())

    def cislo(m, h, y=0):
        c = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -300, y)
        c.set_editor_property("r", h)
        return c

    def barva(m, *rgb):
        c = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -300, 0)
        c.set_editor_property("constant", unreal.LinearColor(*rgb, 1))
        return c
    P = unreal.MaterialProperty
    m = novy("M_Jiskra")
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("used_with_instanced_static_meshes", True)
    MEL.connect_material_property(barva(m, 60, 26, 7), "", P.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)
    m = novy("M_Krev")
    m.set_editor_property("used_with_instanced_static_meshes", True)
    MEL.connect_material_property(barva(m, .09, .003, .002), "", P.MP_BASE_COLOR)
    MEL.connect_material_property(cislo(m, .18, 120), "", P.MP_ROUGHNESS)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)
    m = novy("M_KrevStopa")
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    MEL.connect_material_property(barva(m, .032, .003, .0015), "", P.MP_BASE_COLOR)
    MEL.connect_material_property(cislo(m, .45, 120), "", P.MP_ROUGHNESS)
    tvar = MEL.create_material_expression(m, unreal.MaterialExpressionCustom, -400, 300)
    tvar.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    vstupy = []
    for n in ("UV", "W"):
        v = unreal.CustomInput()
        v.set_editor_property("input_name", n)
        vstupy.append(v)
    tvar.set_editor_property("inputs", vstupy)
    tvar.set_editor_property("code", """float2 p = UV - 0.5; float s = dot(floor(W.xy), float2(0.013, 0.027)); float a = atan2(p.y, p.x), r = length(p) * 2;
float okraj = 0.42 + 0.12 * sin(a * 3 + s * 7) + 0.09 * sin(a * 7 + s * 13) + 0.06 * sin(a * 13 + s * 29);
float v = smoothstep(okraj + 0.03, okraj - 0.03, r);
for (int i = 0; i < 9; i++) { float2 h = frac(sin(float2(i * 12.7 + s, i * 31.1 + s * 1.7)) * 4375.5) - 0.5; v = max(v, smoothstep(0.05, 0.03, length(p - h * 0.92) * (1 + i * 0.35))); }
return v * 0.88;""")
    uv = MEL.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, -700, 260)
    poloha = MEL.create_material_expression(m, unreal.MaterialExpressionObjectPositionWS, -700, 380)
    MEL.connect_material_expressions(uv, "", tvar, "UV")
    MEL.connect_material_expressions(poloha, "", tvar, "W")
    MEL.connect_material_property(tvar, "", P.MP_OPACITY)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)


def pisma():
    """Volná písma (OFL) s českou diakritikou: Cinzel na velké nápisy, Alegreya SC na jména a hlášky."""
    slozka = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "pisma")
    cil = "/Game/Klani/Pisma"
    for soubor, tvar, jmeno in (("Cinzel-Bold.ttf", "FF_Nadpis", "F_Nadpis"), ("AlegreyaSC-Medium.ttf", "FF_Text", "F_Text")):
        if EAL.does_asset_exist(f"{cil}/{jmeno}"):
            continue
        t = unreal.AssetImportTask()
        for k, v in dict(filename=os.path.join(slozka, soubor), destination_path=cil, destination_name=tvar, automated=True, save=True, replace_existing=True, factory=unreal.FontFileImportFactory()).items():
            t.set_editor_property(k, v)
        AT.import_asset_tasks([t])
        f = AT.create_asset(jmeno, cil, unreal.Font, unreal.FontFactory())
        f.set_editor_property("font_cache_type", unreal.FontCacheType.RUNTIME)
        f.set_editor_property("legacy_font_size", 64)
        c = f.get_editor_property("composite_font")
        c.import_text(f'(DefaultTypeface=(Fonts=((Name="Regular",Font=(FontFaceAsset="/Script/Engine.FontFace\'{cil}/{tvar}.{tvar}\'")))))')
        f.set_editor_property("composite_font", c)
        EAL.save_loaded_asset(f)


def blueprint(jmeno, rodic):
    cesta = f"{S}/{jmeno}"
    if EAL.does_asset_exist(cesta):
        return EAL.load_asset(cesta)
    f = unreal.BlueprintFactory()
    f.set_editor_property("parent_class", rodic)
    return AT.create_asset(jmeno, S, unreal.Blueprint, f)


def promenne(bp, popis):
    mam, vychozi = {str(x) for x in BEL.list_member_variable_names(bp)}, {}
    for polozka in popis.replace("\n", "|").split("|"):
        c = polozka.split()
        if not c:
            continue
        if c[0] not in mam:
            typ = BEL.pin_type_from_text(TYPY[c[1]])
            typ = typ[0] if isinstance(typ, tuple) else typ
            if not BEL.add_member_variable(bp, c[0], typ):
                raise RuntimeError(f"proměnná {c[0]} ({c[1]}) nejde přidat")
        BEL.set_blueprint_variable_instance_editable(bp, c[0], True)
        if len(c) > 2:
            vychozi[c[0]] = {"F": float, "I": int, "B": lambda x: x == "1", "S": str}[c[1]](c[2])
    return vychozi


def soucast(bp, jmeno, trida, rodic):
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    F = unreal.SubobjectDataBlueprintFunctionLibrary
    vse = {str(F.get_variable_name(F.get_data(h))): h for h in sds.k2_gather_subobject_data_for_blueprint(bp)}
    if jmeno not in vse:
        h, chyba = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=vse[rodic], new_class=trida, blueprint_context=bp))
        if str(chyba):
            raise RuntimeError(str(chyba))
        sds.rename_subobject(h, jmeno)
        vse[jmeno] = h
    return F.get_object(F.get_data(vse[jmeno]))


def nastav(bp, hodnoty):
    cdo = unreal.get_default_object(BEL.generated_class(bp))
    for k, v in hodnoty.items():
        cdo.set_editor_property(k, v)
    return cdo


def zaloz():
    """Prázdné Blueprinty se všemi proměnnými, funkcemi a součástmi; logika se zapíše až pak, protože se na sebe odkazují."""
    b = {"BP_Bojovnik": blueprint("BP_Bojovnik", unreal.Character)}
    BEL.compile_blueprint(b["BP_Bojovnik"])
    tb = BEL.generated_class(b["BP_Bojovnik"])
    b["BP_Souper"], b["BP_Hrac"] = blueprint("BP_Souper", tb), blueprint("BP_Hrac", tb)
    b["BP_Rezim"], b["BP_Obraz"], b["BP_Castice"] = blueprint("BP_Rezim", unreal.GameModeBase), blueprint("BP_Obraz", unreal.HUD), blueprint("BP_Castice", unreal.Actor)
    b["BP_Zaver"], b["BP_Ulozeni"] = blueprint("BP_Zaver", unreal.Actor), blueprint("BP_Ulozeni", unreal.SaveGame)
    vychozi = {}
    for jm, popis, funkce, prepsane in (("BP_Ulozeni", L.ULOZENI_PROMENNE, [], []), ("BP_Bojovnik", L.BOJOVNIK_PROMENNE, L.BOJOVNIK_FUNKCE, []), ("BP_Souper", L.SOUPER_PROMENNE, L.SOUPER_FUNKCE, L.SOUPER_PREPSANE), ("BP_Hrac", L.HRAC_PROMENNE, L.HRAC_FUNKCE, L.HRAC_PREPSANE),
                                        ("BP_Zaver", L.ZAVER_PROMENNE, L.ZAVER_FUNKCE, []), ("BP_Rezim", L.REZIM_PROMENNE, L.REZIM_FUNKCE, []), ("BP_Obraz", L.OBRAZ_PROMENNE, L.OBRAZ_FUNKCE, []), ("BP_Castice", L.CASTICE_PROMENNE, L.CASTICE_FUNKCE, [])):
        vychozi[jm] = promenne(b[jm], popis)
        grafy = {str(x) for x in BEL.list_graph_names(b[jm])}
        for f in funkce:
            if f not in grafy:
                BEL.add_function_graph(b[jm], f)
        b[jm + "_prepsane"] = [f for f in prepsane if f not in grafy]
        if jm == "BP_Bojovnik":
            m = soucast(b[jm], "Mec", unreal.StaticMeshComponent, _koren(b[jm]))
            m.set_editor_property("static_mesh", EAL.load_asset("/Game/Klani/Zbrane/SM_Mec"))
            m.set_editor_property("receives_decals", False)
            m.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
            m = soucast(b[jm], "PlnyVous", unreal.StaticMeshComponent, _koren(b[jm]))
            m.set_editor_property("receives_decals", False)
            m.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
            for d in L.DILY:                                                    # díly zbroje visí na těle a přebírají jeho pohyb (Oblec)
                m = soucast(b[jm], "D_" + d, unreal.SkeletalMeshComponent, _koren(b[jm], unreal.SkeletalMeshComponent))
                m.set_editor_property("skeletal_mesh_asset", EAL.load_asset(("/Game/Klani/Rytir/Zbroj/SK_" if d.startswith("Milan_") else "/Game/Knight2/Mesh/Parts/SK_") + d))
                m.set_editor_property("receives_decals", False)
                m.set_editor_property("cast_hidden_shadow", d in L.DILY_HLAVY)
                m.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        if jm == "BP_Zaver":
            soucast(b[jm], "Kamera", unreal.CameraComponent, "DefaultSceneRoot")
        if jm == "BP_Castice":
            t = soucast(b[jm], "Telo", unreal.InstancedStaticMeshComponent, "DefaultSceneRoot")
            t.set_editor_property("static_mesh", EAL.load_asset("/Engine/BasicShapes/Sphere"))
            t.set_editor_property("cast_shadow", False)
            t.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        if jm == "BP_Hrac":
            r = soucast(b[jm], "Rameno", unreal.SpringArmComponent, _koren(b[jm]))
            for k, v in dict(target_arm_length=255.0, socket_offset=unreal.Vector(0, 72, 16), relative_location=unreal.Vector(0, 0, 66), use_pawn_control_rotation=True, enable_camera_lag=True, camera_lag_speed=10.0, probe_size=10.0).items():
                r.set_editor_property(k, v)
            k = soucast(b[jm], "Kamera", unreal.CameraComponent, "Rameno")
            k.set_editor_property("field_of_view", 76.0)
        BEL.compile_blueprint(b[jm])
    return b, vychozi


def _koren(bp, trida=unreal.CapsuleComponent):
    """Jméno součásti zděděné z Character (kapsle, tělo), na kterou se věší další."""
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    F = unreal.SubobjectDataBlueprintFunctionLibrary
    for h in sds.k2_gather_subobject_data_for_blueprint(bp):
        d = F.get_data(h)
        if isinstance(F.get_object(d), trida) and not str(F.get_variable_name(d)).startswith("D_"):
            return str(F.get_variable_name(d))
    raise RuntimeError(f"{trida.__name__} nenalezena")


def hodnoty(b, vychozi):
    anim = EAL.load_asset(S + "/ABP_Rytir")
    for jm in ("BP_Bojovnik", "BP_Souper", "BP_Hrac", "BP_Rezim", "BP_Obraz", "BP_Castice", "BP_Zaver", "BP_Ulozeni"):
        cdo = nastav(b[jm], vychozi[jm])
        if jm in ("BP_Bojovnik", "BP_Souper", "BP_Hrac"):
            m = cdo.get_editor_property("mesh")
            m.set_editor_property("skeletal_mesh_asset", EAL.load_asset("/Game/Knight2/Mesh/Parts/SK_pants"))
            m.set_editor_property("relative_location", unreal.Vector(0, 0, -91))
            m.set_editor_property("relative_rotation", unreal.Rotator(roll=0, pitch=0, yaw=-90))
            m.set_editor_property("anim_class", BEL.generated_class(anim))
            m.set_editor_property("visibility_based_anim_tick_option", unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)   # ostatní díly potřebují kosti, i když kalhoty nejsou v obraze
            m.set_editor_property("receives_decals", False)                     # krev na zemi nesmí barvit boty
            c = cdo.get_editor_property("capsule_component")
            c.set_editor_property("capsule_half_height", 90.0)
            c.set_editor_property("capsule_radius", 46.0)
            p = cdo.get_editor_property("character_movement")
            for k, v in dict(max_acceleration=800.0, braking_deceleration_walking=650.0, ground_friction=6.0, max_walk_speed=175.0, use_controller_desired_rotation=False, orient_rotation_to_movement=False).items():
                p.set_editor_property(k, v)
            for k in ("use_controller_rotation_yaw", "use_controller_rotation_pitch", "use_controller_rotation_roll"):
                cdo.set_editor_property(k, False)
            for sada, jmena in SADY.items():
                cdo.set_editor_property(sada, [EAL.load_asset(f"{ZV}/{n}") for n in sorted(x.split("/")[-1].split(".")[0] for x in EAL.list_assets(ZV)) if n[2:].rsplit("_", 1)[0] in jmena.split()])
        if jm == "BP_Souper":
            cdo.set_editor_property("auto_possess_ai", unreal.AutoPossessAI.PLACED_IN_WORLD_OR_SPAWNED)
        if jm == "BP_Hrac":
            milan = all(EAL.does_asset_exist(f"/Game/Klani/Rytir/Zbroj/SK_{d}") for d in ("Milan_telo", "Milan_prilba"))
            vystroj = {"Vystroj": L.HRAC_VYSTROJ, **L.HRAC_ZBROJ} if milan else {"Vystroj": L.HRAC_PUVODNI}
            nastav(b[jm], {"JeHrac": True, "Okno": 0.34, "Jmeno": "Vy", **vystroj, **L.HRAC_TVAR})
        if jm == "BP_Rezim":
            nastav(b[jm], {"default_pawn_class": BEL.generated_class(b["BP_Hrac"]), "hud_class": BEL.generated_class(b["BP_Obraz"])})
        BEL.compile_blueprint(b[jm])                                            # bez překladu by se zděděné hodnoty do hry nepropsaly
        EAL.save_loaded_asset(b[jm])


async def zapis(call_tool, jmeno, text, nastroj="BlueprintToolsets.BlueprintDslToolset"):
    try:
        v = str(await call_tool(nastroj + ".Write", assetPath=f"{S}/{jmeno}", dsl=text))
    except Exception as e:                                                      # celý výpis chyb, ať je vidět, co opravit
        return f"!! {jmeno}: " + str(e)[:3500]
    return f"{jmeno}: zapsáno"


def casy_prolnuti(anim):
    """Zápis grafu nastaví jen pole BlendTime, za běhu ale platí vstupy BlendTime_N s výchozí 0,1 s; přepíše do nich časy z pole."""
    n = 0
    for uzel in unreal.BlueprintToolset.find_nodes(BEL.find_graph(anim, "AnimGraph"), ""):
        if uzel.get_name() in ("AnimGraphNode_StrehB", "AnimGraphNode_StrehO", "AnimGraphNode_Strehy", "AnimGraphNode_Pady", "AnimGraphNode_Vse"):
            casy = uzel.get_editor_property("node").get_editor_property("blend_time")
            for vstup in uzel.list_input_pins():
                jm = str(vstup.get_pin_name())
                if jm.startswith("BlendTime_"):
                    vstup.set_pin_value(f"{casy[int(jm[10:])]:.3f}")
                    n += abs(float(vstup.get_pin_value()) - casy[int(jm[10:])]) < 0.001
    return f"{'' if n == 10 else '!! '}časy prolnutí: {n} z 10"


def arena():
    """Nastaví arénu: pravidla kola, místo hráče a značku u rytířů na ukázku (při hře zmizí)."""
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level("/Game/Klani/Arena")
    akteri = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    svet = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    svet.get_world_settings().set_editor_property("default_game_mode", BEL.generated_class(EAL.load_asset(S + "/BP_Rezim")))
    start = [a for a in akteri.get_all_level_actors() if isinstance(a, unreal.PlayerStart)]
    s = start[0] if start else akteri.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(0, 0, 0))
    s.set_actor_location_and_rotation(unreal.Vector(-330, 0, 95), unreal.Rotator(roll=0, pitch=0, yaw=0), False, True)
    s.set_actor_label("Start_hrace")
    for a in akteri.get_all_level_actors():
        if a.get_actor_label().startswith("Rytir_"):
            a.set_editor_property("tags", ["Ukazka"])
        elif a.get_actor_label().startswith(("Mereni_", "Zkouska_")):           # sloupky se vzorky materiálů už nejsou potřeba
            akteri.destroy_actor(a)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    return f"start hráčů: {len(start)}"


async def main(call_tool, jen=None):
    importlib.reload(L)
    importlib.reload(Z)
    r = [f"zvuků vloženo: {zvuky()}"]
    if not all(EAL.does_asset_exist(f"/Game/Klani/Rytir/{n}") for h in L.oblicej.HLAVY for n in (f"MI_Tvar_{h}", f"MI_Vousy_{h}", f"SM_Vousy_{h}", f"SM_Vousy_{h}_kapuce")):
        r.append("obličej: " + L.oblicej.main())
    tvary = [str(x) for x in EAL.load_asset("/Game/Knight2/Mesh/Parts/SK_Head_2").get_all_morph_target_names()]
    L.TVARE_JMENA = L.srovnej_tvary(tvary)
    chybi = [t for t, j in L.TVARE_JMENA.items() if not j]
    r.append(f"výrazy obličeje: {len(L.TVARE_JMENA) - len(chybi)} z {len(L.TVARE_JMENA)}" + (f", chybí {chybi}, v modelu jsou {tvary}" if chybi else ""))
    pisma()
    materialy()
    b, vychozi = zaloz()
    for jm in ("BP_Bojovnik", "BP_Souper", "BP_Hrac"):
        for f in b[jm + "_prepsane"]:
            if not BEL.add_function_override(b[jm], f):
                r.append(f"!! {jm}.{f} nejde přepsat")
    if not jen or "BP_Zaver" in jen:
        r.append(await zapis(call_tool, "BP_Zaver", Z.preloz(L.hotovo(L.ZAVER_ZAKLAD))))
        BEL.compile_blueprint(b["BP_Zaver"])
    texty = {"BP_Castice": L.CASTICE, "BP_Bojovnik": L.BOJOVNIK, "BP_Souper": L.SOUPER, "BP_Rezim": L.REZIM, "BP_Hrac": L.HRAC, "BP_Obraz": L.OBRAZ, "BP_Zaver": L.ZAVER}
    for jm, t in texty.items():
        if jen and jm not in jen:
            continue
        r.append(await zapis(call_tool, jm, Z.preloz(L.hotovo(t))))
        if r[-1].startswith("!!"):
            return "\n".join(r)
        BEL.compile_blueprint(b[jm])
    anim = EAL.load_asset(S + "/ABP_Rytir")
    if not jen or "ABP_Rytir" in jen:
        nastav_a = promenne(anim, L.ANIMACE_PROMENNE)
        BEL.compile_blueprint(anim)
        r.append(await zapis(call_tool, "ABP_Rytir", Z.preloz(L.hotovo(L.ANIMACE))))
        r.append(await zapis(call_tool, "ABP_Rytir", L.ANIMACE_GRAF, "AnimBlueprintToolset.AnimBlueprintDslToolset"))
        r.append(casy_prolnuti(anim))
        BEL.compile_blueprint(anim)
        nastav(anim, nastav_a)
        EAL.save_loaded_asset(anim)
    hodnoty(b, vychozi)
    return "\n".join(r)
