# Zjistí, co ve hře zabírá paměť grafiky, a postupně přidává úspory (každá další platí spolu s předchozími). Nakonec vše vrátí.
import os, re, statistics, subprocess, traceback
SL, r = unreal.SystemLibrary, []
LOG = "C:/Klani/Saved/Logs/Klani.log"
await call_tool("EditorToolset.EditorAppToolset.StartPIE")
le = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
puvodni = {}
try:
    le.editor_set_viewport_realtime(False)
    w = None
    for i in range(60):
        await asyncio.sleep(0.25)
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w and unreal.GameplayStatics.get_player_pawn(w, 0):
            break
    unreal.GameplayStatics.get_player_pawn(w, 0).get_editor_property("Cil").set_actor_tick_enabled(False)
    await asyncio.sleep(5)
    cti = SL.get_console_variable_float_value

    async def mer(jm, cekej=2.0):
        await asyncio.sleep(cekej)
        v = []
        for _ in range(16):
            v.append(await call_tool("PerfToolset.StatsToolset.GetFrameTimings"))
            await asyncio.sleep(0.03)
        g = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader"], capture_output=True, text=True, creationflags=0x08000000).stdout.strip()
        r.append(f"{jm}: grafika {statistics.median(float(x['gpuMs']) for x in v):.1f} ms, snímek {statistics.median(float(x['frameMs']) for x in v):.1f} ms, paměť {g}")
    await mer("teď")
    od = os.path.getsize(LOG)
    for p in ("rhi.DumpResourceMemory summary", "rhi.DumpResourceMemory 45"):
        SL.execute_console_command(w, p)
        await asyncio.sleep(1.0)
    for jm, zmeny in (("historie vyhlazování 100 %", {"r.TSR.History.ScreenPercentage": 100}), ("stíny polovina stránek", {"r.Shadow.Virtual.MaxPhysicalPages": 2048}), ("osvětlení 2", {"sg.GlobalIlluminationQuality": 2, "sg.ReflectionQuality": 2}),
                      ("bez RT", {"r.Lumen.HardwareRayTracing": 0, "r.RayTracing.Enable": 0}), ("textury 700 MB", {"r.Streaming.PoolSize": 700}), ("rozlišení 45 %", {"r.ScreenPercentage": 45})):
        for k, h in zmeny.items():
            puvodni.setdefault(k, cti(k))
            SL.execute_console_command(w, f"{k} {h}")
        await mer("+ " + jm, 2.5)
    await asyncio.sleep(0.5)
    with open(LOG, encoding="utf-8", errors="replace") as f:
        f.seek(od)
        r += [re.sub(r"^\[[^\]]*\]\[[^\]]*\]", "", x.rstrip())[:170] for x in f.read().splitlines() if "LogRHI" in x or "MB" in x][:130]
except Exception as e:
    r.append(traceback.format_exc()[-1500:])
finally:
    for k, h in puvodni.items():
        SL.execute_console_command(None, f"{k} {h:g}")
    await call_tool("EditorToolset.EditorAppToolset.StopPIE")
    le.editor_set_viewport_realtime(True)
"\n".join(r)
