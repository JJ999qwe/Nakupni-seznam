# Ověří přímo ve hře volbu směru útoku: šikmý tah má jít rovnou do protilehlého směru (zdola nahoru, zprava doleva i zpátky).
import traceback
r, jm = [], "vpravo vlevo nahoru bodnutí".split()
await call_tool("EditorToolset.EditorAppToolset.StartPIE")
try:
    h = None
    for i in range(60):
        await asyncio.sleep(0.25)
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        h = unreal.GameplayStatics.get_player_pawn(w, 0) if w else None
        if h:
            break
    for od, x, y, ceka in ((3, .6, .6, 2), (3, -.6, .6, 2), (2, .6, -.6, 3), (2, -.6, -.6, 3), (0, -.6, .6, 1), (1, .6, -.6, 0), (3, 1, 0, 0), (3, -1, 0, 1), (0, 0, 1, 2), (1, 0, -1, 3)):
        h.set_editor_property("Smer", od)
        v = h.call_method("VolbaSmeru", (x, y))
        r.append(f"{'ok' if v == ceka else '!! čekám ' + jm[ceka]}: {jm[od]}, tah {x:+} {y:+} -> {jm[v] if isinstance(v, int) else v}")
except Exception:
    r.append(traceback.format_exc()[-900:])
finally:
    await call_tool("EditorToolset.EditorAppToolset.StopPIE")
"\n".join(r)
