"""Nasadí připravené věci do otevřeného editoru Klani a rovnou je vyzkouší. Běží na PC s Unrealem, výsledky píše do Saved/Claude/nasad.log.

py nasad.py                     všechno po řadě
py nasad.py souboj zkouska      jen vybrané kroky: pohyby obraz oblicej (vrstva = jen materiály obličeje) mec souboj zkouska textury kolbiste foto mereni; na přání barvy smer uloz vrstva_zkus info vykon pamet
Po dobu běhu nenechá počítač usnout. Editor ovládá přes jeho vlastní MCP server (127.0.0.1:8000).
"""
import ctypes, glob, json, os, re, shutil, subprocess, sys, threading, time, urllib.request

P = "C:/Klani"
C = P + "/Saved/Claude"
LOG = C + "/nasad.log"
relace, cislo = None, 0


def pis(*a):
    t = time.strftime("%H:%M:%S ") + " ".join(map(str, a))
    print(t, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(t + "\n")


def posli(metoda, parametry=None, oznameni=False, limit=1500):
    global relace, cislo
    z = {"jsonrpc": "2.0", "method": metoda}
    if parametry is not None:
        z["params"] = parametry
    if not oznameni:
        cislo += 1
        z["id"] = cislo
    h = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    if relace:
        h["Mcp-Session-Id"] = relace
    otevri = urllib.request.build_opener(urllib.request.ProxyHandler({})).open
    with otevri(urllib.request.Request("http://127.0.0.1:8000/mcp", json.dumps(z).encode("utf-8"), h), timeout=limit) as r:
        relace = r.headers.get("Mcp-Session-Id") or relace
        if oznameni:
            return None
        if "event-stream" in (r.headers.get("Content-Type") or ""):
            for radek in r:
                radek = radek.decode("utf-8").strip()
                if radek.startswith("data:"):
                    d = json.loads(radek[5:])
                    if d.get("id") == cislo:
                        return d
            return None
        return json.loads(r.read().decode("utf-8"))


def pripoj():
    global relace
    relace = None
    posli("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "klani-nasad", "version": "1"}}, limit=60)
    posli("notifications/initialized", oznameni=True, limit=60)


def spust(kod, pokusu=20):
    """Vykoná Python v editoru; když editor zrovna něco dělá, počká a zkusí to znovu."""
    v = ""
    for _ in range(pokusu):
        d = posli("tools/call", {"name": "call_tool", "arguments": {"toolset_name": "editor_toolset.toolsets.python_scripting.PythonScriptingTools",
                  "tool_name": "execute_python", "arguments": {"script": {"language": "Python", "content": kod}}}}) or {}
        v = "\n".join(c.get("text", "") for c in d.get("result", {}).get("content", [])) or json.dumps(d.get("error", d), ensure_ascii=False)
        try:
            v = json.loads(v)["returnValue"]
        except (ValueError, KeyError, TypeError):
            pass
        if "Not run" not in str(v)[:300]:
            return str(v)
        time.sleep(15)
    return v


def soubor(jm):
    with open(f"{C}/{jm}", encoding="utf-8-sig") as f:
        return f.read()


def modul(jm, volani):
    return f'''import sys, importlib, traceback
if "{P}/Content/Python" not in sys.path:
    sys.path.insert(0, "{P}/Content/Python")
import {jm}
importlib.reload({jm})
try:
    v = {volani}
except Exception:
    v = traceback.format_exc()[-3000:]
v'''


def v_poradku(v):
    return "Traceback" not in v and "!!" not in v and "Error" not in v[:200] and not v.startswith("CHYBA")


def pohyby():
    return spust(modul("pohyby", "pohyby.main()"))


def obraz():
    """nastavení obrazu z atmosfera.py do otevřené arény, bez dotyku světel; jen změněné hodnoty"""
    return spust('''import re
svet = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
hodnota = float(re.search(r"motion_blur_amount=([0-9.]+)", open("C:/Klani/Content/Python/atmosfera.py", encoding="utf-8").read()).group(1))
r = [svet.get_path_name()]
for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    if isinstance(a, unreal.PostProcessVolume):
        n = a.get_editor_property("settings")
        r.append(f"{a.get_actor_label()}: rozmazání {n.get_editor_property('motion_blur_amount'):.2f} -> {hodnota}, hloubka ostrosti {n.get_editor_property('override_depth_of_field_focal_distance')}")
        n.set_editor_property("override_motion_blur_amount", True)
        n.set_editor_property("motion_blur_amount", hodnota)
        a.set_editor_property("settings", n)
if not svet.get_path_name().startswith("/Game/Klani/Arena"):
    r.append("!! otevřená je jiná mapa")
else:
    r.append(str(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
"\\n".join(r)''')


def oblicej():
    return spust(modul("oblicej", "oblicej.main()"))


def vrstva():
    return spust(modul("oblicej", "len(oblicej.materialy(__import__('unreal')))"))


def vrstva_zkus():
    """tři způsoby, jak dostat špínu a krev na pleť; po každém vyfotí hráče v klidu a po zranění, nakonec nechá první"""
    ven = []
    for druh in ("nasob", "svetlo", "obtisk"):
        ven.append(druh + ": " + spust(modul("oblicej", f"len(oblicej.materialy(__import__('unreal'), {druh!r}))")))
        with open(C + "/hra.json", "w", encoding="utf-8") as f:
            json.dump(dict(ZKOUSKY["tvar"], delka=5, foto=[1.6, 4.6]), f)
        v = spust(soubor("hra.py"))
        if "Traceback" in v:
            ven.append(v)
        for f in sorted(glob.glob(C + "/hra_*.png")):
            shutil.move(f, f.replace("hra_", f"zk_vrstva_{druh}_"))
    return "\n".join(ven)


def info():
    return spust(soubor("info.py"))


def barvy():
    return spust(modul("kolbiste", "kolbiste.main('barvy')"))


def smer():
    return spust(soubor("smer.py"))


def uloz():
    """uloží všechno rozdělané, aby se editor dal bez otázek zavřít"""
    return spust("str(unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)) + ' zbývá ' + str(len(unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()))")


def pamet():
    """paměť grafiky se čte tady, uvnitř editoru by čekání na nvidia-smi zastavilo hru"""
    cteni, bezi = {}, [True]

    def cti():
        while bezi:
            cteni[int(time.time())] = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader"], capture_output=True, text=True).stdout.strip()
            time.sleep(0.4)
    threading.Thread(target=cti, daemon=True).start()
    v = spust(soubor("pamet.py"))
    bezi.clear()
    return re.sub(r"v čase (\d+)", lambda m: "paměť " + next((cteni[int(m[1]) - d] for d in range(5) if int(m[1]) - d in cteni), "?"), v)


def vykon():
    g = subprocess.run(["nvidia-smi", "--query-gpu=memory.used,memory.total", "--format=csv,noheader"], capture_output=True, text=True).stdout.strip()
    return spust(soubor("vykon.py")) + "\nVRAM před hrou " + g


def mec():
    return spust(modul("mec", "mec.vysledek"))


def souboj():
    v = spust(modul("souboj", "await souboj.main(call_tool)"))
    s = spust('"\\n".join(f"{n}: {unreal.EditorAssetLibrary.load_asset(\'/Game/Klani/Souboj/\' + n).get_editor_property(\'status\')}" for n in ("BP_Bojovnik", "BP_Souper", "BP_Hrac", "BP_Rezim", "BP_Obraz", "BP_Castice", "BP_Zaver", "ABP_Rytir"))')
    return v + "\n" + s + ("" if s.count("BS_UP_TO_DATE") == 8 else "\n!! něco není přeložené")


KLID = [["h", "Zkouska", True], ["s", "SancKryt", 0.0], ["s", "SancUhyb", 0.0], ["s", "SancKop", 0.0], ["s", "Cd", 99.0], ["s", "Odstup", -80.0], ["s", "StranaCas", 99.0], ["s", "Strana", 0.0]]
K = [[0.0, "h", "=Vpred", [1.0]], [1.3, "h", "=Vpred", [0.0]]]
ZKOUSKY = {
    # kryt do rány ze strany: hráč drží kryt, soupeř seká zprava, zleva, shora a bodne; rána dopadne 1,13 s po povelu
    "kryt": dict(cekej=1, delka=9.4, krok=0.1, nastav=KLID + [["s", "Tesno", 99.0], ["s", "Odstup", 12.0], ["h", "ZivotMax", 9999.0], ["h", "Zivot", 9999.0]],
                 foto=[1.0 + 2 * i + d for i in range(4) for d in (0.95, 1.06, 1.13, 1.22, 1.4)],
                 povely=[[0.1, "h", "!set_actor_location", [[-100, 0, 95], False, True]], [0.1, "s", "!set_actor_location", [[100, 0, 95], False, True]], [0.4, "g", "Portret", [0, 0.0]], [0.5, "k", "oba", [80, 330, 150, 60]], [0.6, "h", "Kryt", [True]]]
                 + [[1.0 + 2 * i, "s", "Utok", [i, False, 0.8, False]] for i in range(4)]),
    # totéž z pohledu hráče, kryt zmáčknutý až těsně před dopadem (dokonalý)
    "krytd": dict(cekej=1, delka=9.4, krok=0.1, nastav=KLID + [["s", "Tesno", 99.0], ["s", "Odstup", 12.0], ["h", "ZivotMax", 9999.0], ["h", "Zivot", 9999.0]],
                  foto=[1.0 + 2 * i + d for i in range(4) for d in (0.95, 1.06, 1.13, 1.22, 1.4)],
                  povely=[[0.1, "h", "!set_actor_location", [[-100, 0, 95], False, True]], [0.1, "s", "!set_actor_location", [[100, 0, 95], False, True]]]
                  + [p for i in range(4) for p in ([1.0 + 2 * i, "s", "Utok", [i, False, 0.8, False]], [1.86 + 2 * i, "h", "Kryt", [True]], [2.6 + 2 * i, "h", "Kryt", [False]])]),
    # totéž bez focení, jen měření: jak blízko se čepele dostanou; kryt od začátku, na poslední chvíli, a druhý soupeř
    "cepele": dict(cekej=1, delka=17.5, krok=0.5, cepele=1, nastav=KLID + [["s", "Tesno", 99.0], ["s", "Odstup", 12.0], ["h", "ZivotMax", 9999.0], ["h", "Zivot", 9999.0]], foto=[],
                   povely=[[0.1, "h", "!set_actor_location", [[-100, 0, 95], False, True]], [0.1, "s", "!set_actor_location", [[100, 0, 95], False, True]], [0.6, "h", "Kryt", [True]], [8.6, "h", "Kryt", [False]]]
                   + [[1.0 + 2 * i, "h", "=Vydrz", [100.0]] for i in range(8)] + [[1.0 + 2 * i, "s", "Utok", [i % 4, False, 0.8, False]] for i in range(8)] + [p for i in range(4, 8) for p in ([1.86 + 2 * i, "h", "Kryt", [True]], [2.6 + 2 * i, "h", "Kryt", [False]])]),
    # chůze ze strany: vpřed, stranou, dozadu, běh
    "chuze": dict(cekej=1, delka=10.5, krok=0.25, nastav=KLID + [["s", "Tesno", 99.0]],
                  foto=[1.6 + .15 * i for i in range(6)] + [4.0 + .15 * i for i in range(6)] + [6.2 + .15 * i for i in range(4)] + [8.4 + .13 * i for i in range(6)],
                  povely=[[0.1, "h", "!set_actor_location", [[-700, 0, 95], False, True]], [0.1, "s", "!set_actor_location", [[600, 0, 95], False, True]], [0.1, "s", "!set_actor_tick_enabled", [False]], [0.4, "g", "Portret", [0, 0.0]], [0.5, "k", "h", [80, 430, 120, 50]],
                          [0.8, "h", "=Vpred", [1.0]], [2.8, "h", "=Vpred", [0.0]], [3.0, "k", "h", [10, 430, 120, 50]], [3.2, "h", "=Vpravo", [1.0]], [5.0, "h", "=Vpravo", [0.0]], [5.1, "k", "h", [80, 430, 120, 50]], [5.2, "h", "=Vpred", [-1.0]], [7.0, "h", "=Vpred", [0.0]],
                          [7.2, "h", "=Beh", [True]], [7.3, "h", "=Vpred", [1.0]]]),
    # čtyři střehy (foto 0-3 ze strany, 4-7 zepředu), pak sek z každého: nápřah, dopad, dojezd
    "strehy": dict(cekej=1, delka=20, krok=0.5, nastav=KLID + [["s", "Tesno", 99.0], ["s", "ZivotMax", 9999.0], ["s", "Zivot", 9999.0]],
                   foto=[1.7 + i for i in range(4)] + [5.9 + i for i in range(4)] + [10.0 + 2.2 * i + d for i in range(4) for d in (0.3, 0.6, 0.85)],
                   povely=[[0.1, "h", "!set_actor_location", [[-100, 0, 95], False, True]], [0.1, "s", "!set_actor_location", [[100, 0, 95], False, True]], [0.2, "s", "!set_actor_tick_enabled", [False]], [0.4, "g", "Portret", [0, 0.0]], [0.5, "k", "h", [80, 330, 130, 50]]]
                   + [[1.0 + i, "h", "=Smer", [i]] for i in range(4)] + [[5.0, "k", "h", [25, 330, 130, 50]]] + [[5.1 + i, "h", "=Smer", [i]] for i in range(4)] + [[9.4, "k", "h", [80, 330, 130, 50]]]
                   + [p for i in range(4) for p in ([9.5 + 2.2 * i, "h", "=Smer", [i]], [10.0 + 2.2 * i, "h", "Utok", [i, False, 0.36, False]])]),
    # zbroj hráče: zepředu, zezadu, meč nad hlavou (ruce nesmí projít přilbou) a z očí; pak přechody mezi střehy po desetině vteřiny, rozjezd, zastavení a otočení na místě
    "zbroj": dict(cekej=1, delka=15, krok=0.1, nastav=KLID + [["s", "Tesno", 99.0], ["s", "ZivotMax", 9999.0], ["s", "Zivot", 9999.0]], foto=[1.5, 2.5, 3.5, 4.5, 5.5] + [6.5 + d for d in (0.0, 0.12, 0.24, 0.36)] + [8.0 + d for d in (0.0, 0.12, 0.24, 0.36)] + [10.2, 10.5, 11.7, 12.0, 13.2, 13.5],
                  povely=[[0.1, "h", "!set_actor_location", [[-250, 0, 95], False, True]], [0.1, "s", "!set_actor_location", [[250, 0, 95], False, True]], [0.2, "s", "!set_actor_tick_enabled", [False]], [0.4, "g", "Portret", [0, 0.0]], [0.5, "h", "=Smer", [0]],
                          [0.5, "k", "h", [12, 300, 130, 50]], [1.8, "k", "h", [192, 300, 130, 50]], [2.8, "h", "=Smer", [2]], [2.9, "k", "h", [25, 330, 150, 40]], [3.8, "k", "h", [95, 330, 150, 40]], [4.8, "k", "h", [205, 330, 150, 40]], [5.8, "k", "h", [60, 330, 130, 50]],
                          [6.5, "h", "=Smer", [3]], [8.0, "h", "=Smer", [2]], [9.5, "k", "h", [90, 420, 110, 55]], [10.0, "h", "=Vpred", [1.0]], [11.5, "h", "=Vpred", [0.0]], [13.0, "h", "=Vpravo", [1.0]], [14.0, "h", "=Vpravo", [0.0]]]),
    # Meyer: navazující rány (každá další z místa, kde skončila minulá) a silné rány ze Zornhutu a Ochsu; foto co 0,12 s
    "meyer": dict(cekej=1, delka=25, krok=0.1, nastav=KLID + [["s", "Tesno", 99.0], ["s", "ZivotMax", 9999.0], ["s", "Zivot", 9999.0], ["h", "Vydrz", 100.0]], foto=[round(2.0 + 0.12 * i, 2) for i in range(22)] + [7.0 + 4.0 * i + d for i in range(4) for d in (0.35, 0.6, 0.85, 1.0, 1.15)],
                  povely=[[0.1, "h", "!set_actor_location", [[-120, 0, 95], False, True]], [0.1, "s", "!set_actor_location", [[120, 0, 95], False, True]], [0.2, "s", "!set_actor_tick_enabled", [False]], [0.4, "g", "Portret", [0, 0.0]], [0.5, "k", "h", [80, 330, 130, 50]]]
                  + [[2.0 + 0.95 * i, "h", "Utok", [z, False, 0.36, False]] for i, z in enumerate((0, 1, 0, 0))] + [[6.2, "h", "=Vydrz", [100.0]]] + [[7.0 + 4.0 * i, "h", "Utok", [i, True, 0.7, False]] for i in range(4)] + [[9.5 + 4.0 * i, "h", "=Vydrz", [100.0]] for i in range(4)]),
    "zbrojoci": dict(cekej=1, delka=5, krok=0.5, nastav=KLID + [["s", "Tesno", 99.0], ["s", "ZivotMax", 9999.0], ["s", "Zivot", 9999.0]], foto=[1.5, 2.5, 3.5, 4.3], povely=[[0.1, "h", "PrepniOci", []], [0.5, "h", "=Smer", [0]], [1.8, "h", "=Smer", [2]], [2.8, "h", "=Smer", [3]], [3.8, "h", "Utok", [2, False, 0.36, False]]]),
    # chůze ve střehu a obrazovka s úrovní; klávesy na obtížnost a úroveň
    "uroven": dict(cekej=1, delka=8, krok=0.5, ulozeni=1, kolo=3, obtiznost=1, nastav=[["h", "ZivotMax", 9999.0], ["h", "Zivot", 9999.0]], foto=[1.2, 2.4, 4.5, 6.0], povely=[[2.0, "g", "ZmenObtiznost", []], [3.0, "h", "=Vpred", [1.0]], [5.0, "h", "=Vpred", [0.0]], [5.1, "h", "=Zivot", [9000.0]], [5.3, "g", "ZmenObtiznost", []]]),
    "legenda": dict(cekej=1, delka=12, krok=0.5, kolo=9, obtiznost=3, nastav=[["h", "ZivotMax", 9999.0], ["h", "Zivot", 9999.0]], foto=[3.0, 6.0, 9.0], povely=K),
    "strk": dict(cekej=1, delka=9, krok=0.15, nastav=KLID + [["s", "Tesno", 99.0]], foto=[2.9, 3.18, 3.5, 5.7, 5.98, 6.3],
                 povely=K + [[3.0, "h", "Odstrc", [False]], [5.7, "h", "Odstrc", [True]]]),
    "oci": dict(cekej=1, delka=16, krok=0.5, nastav=KLID + [["s", "Tesno", 99.0], ["s", "ZivotMax", 900.0], ["s", "Zivot", 900.0]], foto=[0.8, 3.18, 5.98, 7.8, 7.95, 9.3, 9.45, 10.8, 10.95, 12.3, 12.45, 13.6],
                povely=K + [[0.0, "h", "PrepniOci", []], [3.0, "h", "Odstrc", [False]], [5.7, "h", "Odstrc", [True]], [7.5, "h", "Utok", [0, False, 0.36, False]], [9.0, "h", "Utok", [1, False, 0.36, False]],
                            [10.5, "h", "Utok", [2, False, 0.36, False]], [12.0, "h", "Utok", [3, False, 0.36, False]], [13.2, "h", "Kryt", [True]]]),
    "souper": dict(cekej=1, delka=8, krok=0.15, nastav=KLID + [["s", "Tesno", 0.5]], foto=[], povely=K),
    **{f"zaver{smer}": dict(cekej=1, delka=9, krok=0.4, nastav=KLID + [["s", "Tesno", 99.0], ["s", "Zivot", 1.0]], foto=[2.75, 3.3, 3.7, 4.3, 5.2, 7.5], povely=K + [[2.2, "h", "Utok", [smer, False, 0.36, False]]]) for smer in (0, 2, 3)},
    # všech deset soupeřů po sobě, každý se představí a přijde blíž
    "souperi": dict(cekej=1, delka=31, krok=1.0, nastav=[["h", "Zkouska", True], ["h", "ZivotMax", 9999.0], ["h", "Zivot", 9999.0]], foto=[2.6 + 3 * i for i in range(10)], povely=[[3.0 * i, "g", "DalsiKolo", []] for i in range(1, 10)]),
    # obličeje zblízka: hráč zepředu, z boku, při těžké ráně a po ztrátě krve (na místě soupeře, kde má slunce do tváře), pak všichni soupeři
    "tvar": dict(cekej=1, delka=26, krok=1.0, nastav=KLID + [["h", "ZivotMax", 9999.0], ["h", "Zivot", 9999.0]],
                 foto=[1.6, 2.6, 3.62, 4.6] + [7.35 + 1.9 * i for i in range(10)],
                 povely=[[0.1, "h", "!set_actor_location", [[330, 0, 95], False, True]], [0.1, "s", "!set_actor_location", [[-330, 0, 95], False, True]], [0.1, "s", "!set_actor_tick_enabled", [False]],
                         [1.0, "g", "Portret", [0, 12.0]], [2.0, "g", "Portret", [0, 45.0]], [3.0, "g", "Portret", [0, 12.0]], [3.2, "h", "Utok", [0, True, 0.36, False]], [4.0, "h", "=Zivot", [3500.0]], [4.3, "g", "Portret", [0, 12.0]]]
                 + [p for i in range(10) for p in ([6.0 + 1.9 * i, "g", "DalsiKolo", []], [6.35 + 1.9 * i, "s", "!set_actor_tick_enabled", [False]], [6.4 + 1.9 * i, "s", "=KoloOd", [-99.0]], [6.95 + 1.9 * i, "g", "Portret", [1, 15.0 - 30.0 * (i % 2)]])]),
    "prohra": dict(cekej=1, delka=9, krok=0.4, nastav=[["h", "Zkouska", True], ["h", "Zivot", 1.0], ["s", "Cd", 0.1]], foto=[4.5, 7.5], povely=K + [[6.0, "g", "DalsiKolo", []]]),
}


JEN = []                                                                       # zkouska=tvar,souperi vybere jen některé zkoušky


def pockej_na_hrace(minut=10):
    """když v editoru někdo zrovna hraje, počká, až hru zavře; nikdy ji nevypíná"""
    for i in range(minut * 6):
        v = spust("str(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor())")
        if "True" not in v:
            return True
        if not i:
            pis("někdo hraje, čekám, až hru zavře")
        time.sleep(10)
    return False


def zkouska():
    ven = []
    for jm, z in ZKOUSKY.items():
        if JEN and jm not in JEN:
            continue
        with open(C + "/hra.json", "w", encoding="utf-8") as f:
            json.dump(z, f)
        v = spust(soubor("hra.py"))
        for f in sorted(glob.glob(C + "/hra_*.png")):
            shutil.move(f, f.replace("hra_", f"zk_{jm}_"))
        ven.append(f"--- {jm}\n{v}")
        time.sleep(2)
    return "\n".join(ven)


def textury():
    v = ""
    for _ in range(40):
        v = spust(soubor("../../Content/Python/textury.py"))
        pis("  textury:", v[-300:])
        if not v_poradku(v) or re.search(r"zbýv\w* 0\b|\b0 zbýv|hotovo", v):
            break
    return v


def kolbiste():
    shutil.copy2(P + "/Content/Klani/Arena.umap", C + "/Arena_zaloha.umap")     # kdyby se něco nepovedlo
    return spust(modul("kolbiste", "kolbiste.main()"))


POHLEDY = {"cekej": 5, "pohledy": [{"z": [-1700, -900, 1100], "cil": [600, 200, 100]}, {"z": [-330, 0, 175], "cil": [1200, 0, 160]}, {"z": [330, 0, 175], "cil": [-1200, 300, 160]},
           {"z": [0, 0, 190], "cil": [900, 1500, 260]}, {"z": [0, 0, 190], "cil": [300, -1800, 260]}, {"z": [900, 200, 190], "cil": [3200, 0, 200]}, {"z": [0, 400, 230], "cil": [60, 0, 20]}, [0, 0, 9000, -89, 0]]}


def foto():
    with open(C + "/foto.json", "w", encoding="utf-8") as f:
        json.dump(POHLEDY, f)
    return spust(soubor("foto.py"))


def mereni():
    v = spust(soubor("mereni.py"))
    g = subprocess.run(["nvidia-smi", "--query-gpu=memory.used,memory.total", "--format=csv,noheader"], capture_output=True, text=True).stdout.strip()
    return v[:2500] + "\nVRAM " + g


KROKY = [pohyby, obraz, oblicej, vrstva, vrstva_zkus, mec, souboj, zkouska, textury, kolbiste, barvy, foto, mereni, info, vykon, pamet, smer, uloz]
JEN_NA_PRANI = (barvy, smer, uloz, vrstva, vrstva_zkus, info, vykon, pamet)


def main():
    JEN.extend(x for a in sys.argv[1:] if a.startswith("zkouska=") for x in a[8:].split(","))
    chci = [a.split("=")[0] for a in sys.argv[1:]] or [k.__name__ for k in KROKY if k not in JEN_NA_PRANI]
    open(LOG, "w").close()
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)      # počítač neusne, dokud skript běží
    pripoj()
    pis("editor:", spust(soubor("neulozene.py")))
    zle = set()
    for k in KROKY:
        if k.__name__ not in chci or k is zkouska and zle & {"souboj"}:
            continue
        try:
            if not pockej_na_hrace():
                zle.add(k.__name__)
                pis(f"=== {k.__name__} vynechán, hra pořád běží")
                continue
        except Exception as e:
            pis("editor neodpovídá:", e)
            break
        t = time.time()
        try:
            v = k()
        except Exception as e:
            v = f"CHYBA {type(e).__name__}: {e}"
        if not v_poradku(v):
            zle.add(k.__name__)
        pis(f"=== {k.__name__} {'CHYBA' if k.__name__ in zle else 'v pořádku'} za {time.time() - t:.0f} s\n{v}")
        try:
            pripoj()
        except Exception as e:
            pis("editor neodpovídá:", e)
            break
    pis("KONEC", "s chybami: " + ", ".join(sorted(zle)) if zle else "bez chyb")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        main()
    except BaseException as e:
        pis("PŘERUŠENO", type(e).__name__, e)
        raise
