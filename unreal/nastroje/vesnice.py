"""Překopíruje vybrané modely z projektu Medieval Village Megascans Sample do projektu Klani.

Spouští se v editoru s otevřeným projektem vesnice (mapa MedievalVillage_P_WP), Klani musí být zavřené. Udělá:
1. rozpis dílů vybraných domů, mlýna a hor (CIL/Content/Python/vesnice.json; je odvozený z obsahu Fabu, do repozitáře nepatří),
2. kopii modelů, materiálů a textur i se závislostmi do CIL/Content; co už tam je, nepřepisuje.
"""
import collections
import json
import os
import re

import unreal

CIL = "C:/Klani"
STAVBY = {"chalupa": (1891, 4353), "dum": (2087, 1353), "sindel": (2331, 2606), "mlyn": (-3341, 98)}      # středy střech
STRECHY = ("SM_House02_Roof", "SM_Roof_05", "SM_Roof06", "SM_House04")
# terén, porost a drobnosti, které na rovné zemi nedávají smysl
VEN = re.compile(r"IcelandicTerrain|VolcanoTerrain|^Cube|^Plane|Embankment|MossClusters|DeadHerb|RoadMesh|Road_Module|WoodBranch|FallenTree|FallenPine|FallenFir|"
                 r"TreeStump|^spruce|TextBox|SM_TreeLog|Cobblestone|ShrineStoneFloor|HovsBeach|RockWall|MossyRock|IcelandicMossy|Talisman|Poster|ViewBlocker")
# volně stojící věci: vesnice je ve svahu, každá se srovná podle terénu pod sebou
VOLNE = re.compile(r"Barrel|Bucket|Bench|Table|Wheel|Trough|Crate|Chest|Jug|Ladder|MetalPot|Carafe|Churn|WoodenBox|Container|HitchingPost|Shovel|Scythe|Anvil|StoneWall|HouseFence|Fence")
MODELY = """SM_Fenc01_P1 SM_Fence01_Dmg SM_Fence01_End SM_Fence02_P2 SM_Fence_H_Branch_01 SM_Fence SM_HouseFence_01 SM_HouseFence_02 SM_HouseFence_03 SM_HouseFence_Big
SM_MossyStoneWallB SM_MossyStoneWallC_00 SM_MossyStoneWallC_02 SM_MossyStoneWallC_03 SM_StoneWall SM_BarrelOnStand SM_HorseHitchingPost SM_Ladder SM_OldSaddle SM_OldScythe SM_OldShovel
SM_OldWoodenBench SM_OldWoodenBucketA SM_OldWoodenBucketB SM_OldWoodenChest SM_OldWoodenPole SM_OldWoodenTable SM_OldWoodenTrough SM_TreeLog SM_WoodStump SM_WoodenAmmoCrate SM_WoodenBarrelA SM_WoodenBarrelB
SM_WoodenBarrelC SM_WoodenBox SM_WoodenPost SM_WoodenWheelA SM_WoodenWheelB SM_WoodenWheelbarrow SM_LanternPost SM_ManMade_Lantern_01 SM_Townsign SM_MainWell SM_WellBase SM_ArrowBundle SM_JuteJug
SM_MossyRocksB SM_MossyStonesPack_00 SM_MossyStonesPack_01 SM_MossyStonesPack_02 SM_MossyStonesPack_03 SM_HovsBeachRock SM_GraniteRockAssembly SM_IcelandicBoulder
SM_GroundCover_02 SM_GroundCover_03 SM_GroundCover_04 SM_GroundCover_06 SM_GroundCover_08 SM_ThatchingGrass00_V2 SM_ThatchingGrass00_V6 SM_ThatchingGrass00_V10 SM_ThatchingGrass00_V13 SM_ThatchingGrass00_V18
SM_WheatGrass01_V1 SM_WheatGrass01_V5 SM_FernB_00 SM_FernB_01 SM_FernB_02 SM_FernB_03 SM_LeafyDandelions_00 SM_LeafyDandelions_02 SM_DryPlant00_V5 SM_DryPlant00_V6 SM_DryPlantSet_V9 SM_DeadBroomBush_V7 SM_DeadBroomBush_V8
SM_WindmillWings SM_IcelandicVolcanoTerrain spruce_full_01 spruce_full_02 spruce_half_01_low spruce_small_05 SM_PrintPath_PrintSpline02 SM_JapaneseShrineStoneFloorC_00 SKM_FlagA SKM_FlagB SKM_ClothStripA
MI_HighVelocityBloodSpatter MI_BloodStain MI_MuddyAsphaltPothole MI_LeakageA MI_Flag MI_Cloth
sfx_Ambience_Wind_Trees_Soft_l_01 sfx_Ambience_Wind_Trees_Soft_l_02 sfx_Ambience_Wind_Trees_Soft_l_03 sfx_Ambient_BannerLoop_01 sfx_Ambient_DistCrows sfx_Ambient_SeperateBirds sfx_ambient_ClothPole_lp_pgfx_01""".split()
TEXTURY = re.compile(r"^T_(TrampledMud|Mud|GrassyLayer|DrySoil|StoneyGround|ForestGround|HeavyMud)_(A|D|N|R|RF)$")

akteri = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
svet = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
rejstrik = unreal.AssetRegistryHelpers.get_asset_registry()


def teren(x, y):
    """výška krajiny pod místem"""
    for t in unreal.SystemLibrary.line_trace_multi_for_objects(svet, unreal.Vector(x, y, 6000), unreal.Vector(x, y, -6000), [unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY1],
                                                               False, [], unreal.DrawDebugTrace.NONE, True) or []:
        v = t.to_tuple()
        if any("Landscape" in str(o) for o in v if isinstance(o, unreal.Object)):
            return v[4].z
    return None


def zapis(m, k, t, o, z):
    q, p, s = t.rotation, t.translation, t.scale3d
    return dict(m=m.get_path_name().split(".")[0], mat=[x.get_path_name().split(".")[0] if x else "" for x in k.get_editor_property("override_materials")],
                p=[round(p.x - o[0], 2), round(p.y - o[1], 2), round(p.z - z, 2)], q=[round(v, 5) for v in (q.x, q.y, q.z, q.w)], s=[round(v, 4) for v in (s.x, s.y, s.z)])


def rozpis():
    dily, porost = [], []
    for a in akteri:
        trida = a.get_class().get_name()
        if trida == "InstancedFoliageActor":
            for k in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
                if k.static_mesh and re.match(r"SM_Thatch[DLS]_|SM_CardTest|SM_EnglishIvy|SM_CreeperIvy", k.static_mesh.get_name()):
                    porost += [(k.static_mesh, k, k.get_instance_transform(i, True)) for i in range(k.get_instance_count())]
            continue
        for k in a.get_components_by_class(unreal.StaticMeshComponent):
            if k.static_mesh and k.is_visible() and (isinstance(a, unreal.StaticMeshActor) or "Windmill" in trida + k.static_mesh.get_name()):
                dily.append((k.static_mesh, k, k.get_world_transform(), *a.get_actor_bounds(False)))
    ven = {"hory": [zapis(m, k, t, (0, 0), 0) for m, k, t, c, e in dily if "VolcanoTerrain" in m.get_name()]}
    for jm, o in STAVBY.items():
        u = lambda c, dx, dy: abs(c.x - o[0]) < dx and abs(c.y - o[1]) < dy
        st = max((x for x in dily if x[0].get_name() in STRECHY and u(x[3], 60, 60)), key=lambda x: x[4].x)
        vyber = [x for x in dily if max(x[4].x, x[4].y) < 900 and not VEN.search(x[0].get_name())
                 and (u(x[3], st[4].x + 170, st[4].y + 170) or (jm == "mlyn" and "Windmill" in x[0].get_name() and u(x[3], 1000, 1140)))]
        podlaha = min(x[3].z - x[4].z for x in vyber if re.search("ModularWall|ModularDoor|BoardWall|Skirt", x[0].get_name()))
        ven[jm] = []
        for m, k, t, c, e in vyber:
            z = podlaha
            if VOLNE.search(m.get_name()):
                zt = teren(c.x, c.y)
                z = zt if zt is not None and abs(c.z - e.z - zt) < 70 else z
            ven[jm].append(zapis(m, k, t, o, z))
        ven[jm] += [zapis(m, k, t, o, podlaha) for m, k, t in porost if u(t.translation, st[4].x + 80, st[4].y + 80)]
    with open(f"{CIL}/Content/Python/vesnice.json", "w", encoding="utf-8") as f:
        json.dump(ven, f)
    return ven


def kopie(ven):
    chci = {x["m"] for d in ven.values() for x in d} | {m for d in ven.values() for x in d for m in x["mat"]}
    nazvy = collections.defaultdict(list)
    for a in rejstrik.get_assets_by_path("/Game", recursive=True):
        if str(a.asset_class_path.asset_name) in ("StaticMesh", "SkeletalMesh", "MaterialInstanceConstant", "SoundWave", "Texture2D"):
            nazvy[str(a.asset_name)].append(str(a.package_name))
    for n in MODELY + [n for n in nazvy if TEXTURY.match(n)]:
        chci.update(nazvy.get(n, []))
    chci = sorted(c for c in chci if c.startswith("/Game/"))
    o = unreal.MigrationOptions()
    o.set_editor_property("prompt", False)
    o.set_editor_property("asset_conflict", unreal.AssetMigrationConflict.SKIP)
    unreal.AssetToolsHelpers.get_asset_tools().migrate_packages(chci, f"{CIL}/Content", o)
    return len(chci), [c for c in chci if not os.path.exists(f"{CIL}/Content{c[5:]}.uasset")]


if __name__ == "__main__":
    vysledek = kopie(rozpis())
    unreal.log(f"Zkopírováno {vysledek[0]} vybraných věcí i se závislostmi, chybí: {vysledek[1]}")
