"""Vloží do Unrealu pohyby rytíře nahrané z webové hry (pohyby.json) jako animace /Game/Klani/Pohyby/A_*.

pohyby.json vzniká z nástrojů v unreal/nastroje: nahraj.js nahraje pohyby webové hry, prevod.py je převede na kostru Knight 2.
"""
import array
import base64
import json
import math
import os

import unreal

SLOZKA = "/Game/Klani/Pohyby"
KOSTRA = "/Game/Knight2/Mesh/Full/SKM_Knight2_skin_1_Skeleton"
EAL = unreal.EditorAssetLibrary


def cisla(text):
    a = array.array("h")
    a.frombytes(base64.b64decode(text))
    return a


def vloz(jmeno, d, kosti, mista, kostra):
    cesta = f"{SLOZKA}/A_{jmeno}"
    if EAL.does_asset_exist(cesta):
        seq = EAL.load_asset(cesta)
    else:
        f = unreal.AnimSequenceFactory()
        f.set_editor_property("target_skeleton", kostra)
        seq = unreal.AssetToolsHelpers.get_asset_tools().create_asset(f"A_{jmeno}", SLOZKA, unreal.AnimSequence, f)
    if d["fps"] != 30:                             # na jiném počtu spadne převod na cílových 30 snímků za vteřinu
        raise ValueError(f"{jmeno}: pohyby musí mít 30 snímků za vteřinu")
    n, c = d["n"], seq.controller
    ven = n + (90 if jmeno.startswith("zaver_") and jmeno.endswith("_obet") else 0)      # mrtvý zůstane na konci ležet; bez rezervy by ho dlouhý snímek vrátil do postoje
    q, panev, koren = cisla(d["q"]), cisla(d["panev"]), cisla(d["koren"])
    jedna = [unreal.Vector(1, 1, 1)] * ven
    c.open_bracket("pohyby", False)
    c.remove_all_bone_tracks(False)
    c.set_frame_rate(unreal.FrameRate(d["fps"], 1), False)
    c.set_number_of_frames(unreal.FrameNumber(ven - 1), False)

    def stopa(kost, mista_, natoceni):
        c.add_bone_curve(kost, False)
        c.set_bone_track_keys(kost, mista_ + [mista_[-1]] * (ven - n), natoceni + [natoceni[-1]] * (ven - n), jedna, False)

    uhly = [math.radians(u) / 2 for u in d.get("natoc", [0.0] * n)]         # otočení celé postavy (jen poražený v zakončení)
    stopa("root", [unreal.Vector(*(koren[i * 3 + k] / 100 for k in range(3))) for i in range(n)], [unreal.Quat(0, 0, math.sin(u), math.cos(u)) for u in uhly])
    sirka = len(d["hybe"])
    for poradi, j in enumerate(d["hybe"]):
        rot = []
        for i in range(n):
            o = (i * sirka + poradi) * 4
            r = unreal.Quat(q[o] / 32767, q[o + 1] / 32767, q[o + 2] / 32767, q[o + 3] / 32767)
            rot.append(r.normalized())
        if kosti[j] == "pelvis":
            m = [unreal.Vector(*(panev[i * 3 + k] / 100 for k in range(3))) for i in range(n)]
        else:
            m = [unreal.Vector(*mista[kosti[j]])] * n
        stopa(kosti[j], m, rot)
    for j, r in d["stoji"].items():
        j = int(j)
        m = [unreal.Vector(*(panev[i * 3 + k] / 100 for k in range(3))) for i in range(n)] if kosti[j] == "pelvis" else [unreal.Vector(*mista[kosti[j]])] * n
        stopa(kosti[j], m, [unreal.Quat(*r)] * n)
    c.close_bracket(False)
    seq.set_editor_property("enable_root_motion", jmeno.startswith(("sek", "silny", "uskok")))
    EAL.save_loaded_asset(seq)
    return seq


def main(jen=None):
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pohyby.json"), encoding="utf-8") as f:
        d = json.load(f)
    kostra = EAL.load_asset(KOSTRA)
    hotovo = []
    for jmeno, p in d["pohyby"].items():
        if jen and jmeno not in jen:
            continue
        s = vloz(jmeno, p, d["kosti"], d["mista"], kostra)
        hotovo.append(f"{jmeno} {s.get_play_length():.2f}s")
    return "Vloženo: " + ", ".join(hotovo)


if __name__ == "__main__":
    unreal.log(main())
