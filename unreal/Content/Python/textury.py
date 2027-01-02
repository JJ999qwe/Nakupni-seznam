"""Omezí textury stažených balíčků, aby se hra vešla do 8 GB paměti grafiky. Původní soubory zůstávají v plné kvalitě,
stačí vrátit Maximum Texture Size na 0. Pracuje nejvýš minutu a půl najednou; když něco zbude, spusťte ho znovu.
"""
import time

import unreal

# platí nejdelší shodná složka; zem, střechy a plot jsou nejblíž u kamery
LIMITY = {"/Game/Knight2": 2048, "/Game/EuropeanBeech": 2048,
          "/Game/Megascans": 1024, "/Game/Megascans/Surfaces": 2048, "/Game/Materials": 2048,
          "/Game/Meshes": 1024, "/Game/Meshes/Houses/Roofs": 2048, "/Game/Meshes/Fences": 2048, "/Game/ThirdParty": 1024}
CAS = 90.0

ar = unreal.AssetRegistryHelpers.get_asset_registry()
zacatek, hotovo, zbyva = time.monotonic(), 0, []
for slozka, limit in LIMITY.items():
    for x in ar.get_assets_by_path(slozka, recursive=True):
        if str(x.asset_class_path.asset_name) != "Texture2D":
            continue
        if any(len(s) > len(slozka) and str(x.package_name).startswith(s + "/") for s in LIMITY):
            continue                                          # patří do podrobnější složky
        rozmer = str(x.get_tag_value("Dimensions") or "0x0").split("x")
        if max(int(r) for r in rozmer) <= limit:
            continue
        if time.monotonic() - zacatek > CAS:
            zbyva.append(str(x.asset_name))
            continue
        t = x.get_asset()
        if t.get_editor_property("max_texture_size") == limit:
            continue
        t.set_editor_property("max_texture_size", limit)
        unreal.EditorAssetLibrary.save_loaded_asset(t)
        hotovo += 1
vysledek = f"Zmenšeno {hotovo} textur, zbývá {len(zbyva)}."
unreal.log(vysledek)
vysledek
