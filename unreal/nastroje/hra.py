# Zkušební souboj v editoru: podle hra.json provádí povely, zapisuje stav a fotí (snímky hra_N.png).
# Povel [čas, kdo, co, [hodnoty]]: kdo = h hráč, s soupeř, g pravidla hry; co = funkce Blueprintu, "=Promenna" nebo "!metoda" z Unrealu; seznam tří čísel je vektor.
# Povel [čas, "k", "h"|"s"|"oba", [úhel, vzdálenost, výška, zorné pole]] = kamera ze strany, která sleduje bojovníky (před ním musí být ["g", "Portret", [0, 0.0]]).
import json, os, glob, traceback
Z = json.load(open("C:/Klani/Saved/Claude/hra.json", encoding="utf-8"))
SN = "C:/Klani/Saved/Screenshots/WindowsEditor/"
for f in glob.glob("C:/Klani/Saved/Claude/hra_*.png") + glob.glob(SN + "ScreenShot*.png"):
    os.remove(f)
SL = unreal.SystemLibrary
r = []
await call_tool("EditorToolset.EditorAppToolset.StartPIE")
try:
    w = None
    for i in range(60):
        await asyncio.sleep(0.25)
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w and unreal.GameplayStatics.get_player_pawn(w, 0):
            break
    await asyncio.sleep(Z.get("cekej", 4))
    h = unreal.GameplayStatics.get_player_pawn(w, 0)
    g = lambda o, k: o.get_editor_property(k)
    rez = unreal.GameplayStatics.get_game_mode(w)                              # zkouška nesmí přepsat uložený postup hráče a začíná vždy na stejné úrovni
    h.set_editor_property("Zkouska", True)
    rez.set_editor_property("Kolo", Z.get("kolo", 0))
    rez.set_editor_property("Obtiznost", Z.get("obtiznost", 0))
    rez.call_method("Znovu", ())
    s = g(h, "Cil")
    if Z.get("nastav"):
        for kdo, k, v in Z["nastav"]:
            (h if kdo == "h" else s).set_editor_property(k, v)
    if Z.get("ulozeni"):                                                      # uložení postupu: jen když ještě žádné není, cizí postup se nepřepisuje
        GS = unreal.GameplayStatics
        if GS.does_save_game_exist("Klani", 0):
            r.append("uložený postup už existuje, zkouška ho nemění")
        else:
            rez.set_editor_property("Kolo", 0)                                # jinak by hra začala na úrovni ze zkoušky
            h.set_editor_property("Zkouska", False)
            rez.set_editor_property("Obtiznost", 1)
            rez.call_method("Uloz", ())
            h.set_editor_property("Zkouska", True)
            for k in ("Kolo", "Obtiznost"):
                rez.set_editor_property(k, 0)
            rez.call_method("Nacti", ())
            rez.set_editor_property("Kolo", int(Z.get("kolo", 0)))             # zkouška dál běží na své úrovni
            r.append(f"uložení: soubor {GS.does_save_game_exist('Klani', 0)}, načtená obtížnost {g(rez, 'Obtiznost')} (má být 1)")
    t0 = unreal.GameplayStatics.get_time_seconds(w)
    povely = sorted(Z.get("povely", []), key=lambda x: x[0])
    foto = list(Z.get("foto", []))
    n = 0
    posl = -1
    kam = None
    dt = []
    cep = []

    def cepele():
        """nejmenší vzdálenost obou čepelí (7 až 101 cm od středu rukojeti) v tomhle snímku"""
        u = []
        for o in (h, s):
            c = [x for x in o.get_components_by_class(unreal.StaticMeshComponent) if x.get_name() == "Mec"][0]
            a, n = c.get_world_location(), c.get_up_vector()
            u.append((a + n * 7.0, a + n * 101.0))
        v = [[b[0] + (b[1] - b[0]) * (i / 24.0) for i in range(25)] for b in u]
        return min((x - y).length() for x in v[0] for y in v[1])
    while True:
        t = unreal.GameplayStatics.get_time_seconds(w) - t0
        if t > Z.get("delka", 6):
            break
        while povely and povely[0][0] <= t:
            _, kdo, fce, arg = povely.pop(0)
            if kdo == "k":
                kam = (fce, *arg)
                continue
            s = g(h, "Cil") or s
            o = h if kdo == "h" else unreal.GameplayStatics.get_game_mode(w) if kdo == "g" else s
            arg = [unreal.Vector(*a) if isinstance(a, list) else h if a == "@h" else s if a == "@s" else a for a in arg]
            if fce.startswith("="):
                o.set_editor_property(fce[1:], arg[0])
            elif fce.startswith("!"):
                getattr(o, fce[1:])(*arg)
            else:
                o.call_method(fce, tuple(arg))
        if kam:
            a, b = h.get_actor_location(), s.get_actor_location()
            stred = a if kam[0] == "h" else b if kam[0] == "s" else (a + b) * 0.5
            smer = unreal.MathLibrary.rotate_angle_axis(unreal.MathLibrary.normal((b - a) * unreal.Vector(1, 1, 0)), kam[1], unreal.Vector(0, 0, 1))
            z = unreal.GameplayStatics.get_player_controller(w, 0).get_view_target()
            kde, cil = stred + smer * kam[2] + unreal.Vector(0, 0, kam[3] - 95), stred + unreal.Vector(0, 0, 8)
            z.set_actor_location_and_rotation(kde, unreal.MathLibrary.find_look_at_rotation(kde, cil), False, True)
            z.get_component_by_class(unreal.CameraComponent).set_field_of_view(kam[4])
        dt.append(unreal.GameplayStatics.get_world_delta_seconds(w) / max(0.001, unreal.GameplayStatics.get_global_time_dilation(w)))
        if foto and foto[0] <= t:
            foto.pop(0)
            zpomal = unreal.GameplayStatics.get_global_time_dilation(w)       # ukládání fotky trvá skoro půl vteřiny, hra mezitím skoro stojí, aby neutekla chvíle dopadu
            unreal.GameplayStatics.set_global_time_dilation(w, 0.01)
            SL.execute_console_command(w, "Shot", unreal.GameplayStatics.get_player_controller(w, 0))
            await asyncio.sleep(0.45)
            for _ in range(6):                                                # snímek po dlouhé pauze by se hře započítal celý
                await asyncio.sleep(0)
            unreal.GameplayStatics.set_global_time_dilation(w, zpomal)
            r.append(f"  foto {n} v {t:.2f}")
            n += 1
        if Z.get("cepele") and g(s, "Stav") in (2, 3):
            cep.append((round(t, 3), g(s, "Stav"), round(g(s, "Cas"), 3), cepele(), g(h, "Kryje"), g(h, "ParadaS")))
        if t - posl > Z.get("krok", 0.2):
            posl = t
            s = g(h, "Cil") or s
            p = lambda o: f"stav {g(o,'Stav')} cas {g(o,'Cas'):.2f} hp {g(o,'Zivot'):.0f} v {g(o,'Vydrz'):.0f} smer {g(o,'UtokSmer')} kryt {int(g(o,'Kryje'))}"
            d = h.get_horizontal_distance_to(s)
            r.append(f"{t:5.2f} H {p(h)} | S {p(s)} | d {d:.0f}")
        await asyncio.sleep(0)
    rany = []
    for x in cep:                                                             # po ranách: vzdálenost čepelí těsně před dopadem, při něm a nejmenší za celou ránu
        if not rany or x[0] - rany[-1][-1][0] > 0.4:
            rany.append([])
        rany[-1].append(x)
    for x in rany:
        i = next((i for i, y in enumerate(x) if y[1] == 3), len(x) - 1)
        r.append(f"  rána v {x[0][0]:.2f}: kryje {x[max(0, i - 1)][4]}, směr parady {x[max(0, i - 1)][5]}, čepele před dopadem " + " ".join(f"{y[3]:.0f}" for y in x[max(0, i - 5):i]) + " | po dopadu " + " ".join(f"{y[3]:.0f}" for y in x[i:i + 6]) + f" | nejblíž {min(y[3] for y in x):.1f} cm")
    dt = sorted(x * 1000 for x in dt[30:] if x > 0)
    if dt:
        r.append(f"snímky: {len(dt)}, prostřední {dt[len(dt) // 2]:.2f} ms, 1 % nejdelších od {dt[int(len(dt) * .99)]:.2f} ms, nejkratší desetina do {dt[len(dt) // 10]:.2f} ms")
    r.append(f"H {h.get_actor_location()} rot {h.get_actor_rotation().yaw:.0f}; S {s.get_name()} {s.get_actor_location()} rot {s.get_actor_rotation().yaw:.0f}")
    await asyncio.sleep(0.5)
except Exception as e:
    r.append(traceback.format_exc()[-1500:])
finally:
    await call_tool("EditorToolset.EditorAppToolset.StopPIE")
for i, f in enumerate(sorted(glob.glob(SN + "ScreenShot*.png"))):
    os.replace(f, f"C:/Klani/Saved/Claude/hra_{i}.png")
"\n".join(r)
