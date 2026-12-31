# Změří, co ve hře stojí čas grafiky: postupně schovává části kolbiště a ubírá nastavení, pokaždé jen jedno. Nic neukládá, vše vrací zpět.
import json, statistics, traceback
SL, r = unreal.SystemLibrary, []
await call_tool("EditorToolset.EditorAppToolset.StartPIE")
le = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
try:
    le.editor_set_viewport_realtime(False)                        # okno editoru pod hrou by se jinak kreslilo podruhé
    w = None
    for i in range(60):
        await asyncio.sleep(0.25)
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w and unreal.GameplayStatics.get_player_pawn(w, 0):
            break
    unreal.GameplayStatics.get_player_pawn(w, 0).get_editor_property("Cil").set_actor_tick_enabled(False)
    await asyncio.sleep(5)

    async def mer(n=14):
        await asyncio.sleep(0.9)
        v = []
        for _ in range(n):
            v.append(await call_tool("PerfToolset.StatsToolset.GetFrameTimings"))
            await asyncio.sleep(0.03)
        return [statistics.median(float(x[k]) for x in v) for k in ("gpuMs", "renderThreadMs", "gameThreadMs", "frameMs")]
    cti = SL.get_console_variable_float_value
    r.append("nastavení: " + ", ".join(f"{k} {cti(k):g}" for k in ("r.Substrate", "r.ScreenPercentage", "r.SecondaryScreenPercentage.GameViewport", "sg.ShadowQuality", "sg.GlobalIlluminationQuality", "sg.ReflectionQuality",
             "sg.EffectsQuality", "sg.FoliageQuality", "sg.PostProcessQuality", "r.Lumen.HardwareRayTracing", "r.Nanite", "r.VSync", "t.MaxFPS", "r.Streaming.PoolSize", "r.DBuffer")))
    z = await mer(25)
    r.append("teď: grafika %.1f, vykreslování %.1f, hra %.1f, snímek %.1f ms" % tuple(z))
    hrana = await call_tool("PerfToolset.GpuProfilerToolset.TriggerGPUProfile", minInclusiveMs=0.5)

    def strom(uzly, h=0):
        for u in uzly:
            if h > 1:
                r.append("  " * (h - 2) + f"{u['Name'][:70]}: {u['InclusiveMs']:.2f}")
            if h < 7:
                strom(u.get("Children", []), h + 1)
    strom(hrana)
    akteri = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor)
    for nazev, zac in (("porost", ("Porost_",)), ("smrky", ("Les_",)), ("hory", ("Hora_",)), ("buky", ("Buk_",)), ("domy", ("chalupa_", "sindel_", "dum_", "mlyn_")), ("plot a vybavení", ("Plot_", "Vec_"))):
        s = [a for a in akteri if a.get_actor_label().startswith(zac)]
        for a in s:
            a.set_actor_hidden_in_game(True)
        v = await mer()
        for a in s:
            a.set_actor_hidden_in_game(False)
        r.append(f"bez: {nazev} ({len(s)}): grafika {v[0]:.1f} ({v[0] - z[0]:+.1f}), vykreslování {v[1]:.1f} ({v[1] - z[1]:+.1f})")
    for nazev, zmeny in (("rozlišení 67 %", {"r.ScreenPercentage": 67}), ("rozlišení 50 %", {"r.ScreenPercentage": 50}), ("stíny 2", {"sg.ShadowQuality": 2}), ("osvětlení 2", {"sg.GlobalIlluminationQuality": 2, "sg.ReflectionQuality": 2}),
                         ("Lumen bez RT", {"r.Lumen.HardwareRayTracing": 0}), ("Nanite 2 px", {"r.Nanite.MaxPixelsPerEdge": 2}), ("bez mraků", {"r.VolumetricCloud": 0}), ("bez mlhy v objemu", {"r.VolumetricFog": 0})):
        puvodni = {k: cti(k) for k in zmeny}
        for k, h in zmeny.items():
            SL.execute_console_command(w, f"{k} {h}")
        v = await mer()
        for k, h in puvodni.items():
            SL.execute_console_command(w, f"{k} {h:g}")
        r.append(f"{nazev}: grafika {v[0]:.1f} ({v[0] - z[0]:+.1f}), vykreslování {v[1]:.1f} ({v[1] - z[1]:+.1f})")
    v = await mer()
    r.append("kontrola na konci: grafika %.1f, vykreslování %.1f, hra %.1f, snímek %.1f ms" % tuple(v))
except Exception as e:
    r.append(traceback.format_exc()[-1500:])
finally:
    await call_tool("EditorToolset.EditorAppToolset.StopPIE")
    le.editor_set_viewport_realtime(True)
"\n".join(r)
