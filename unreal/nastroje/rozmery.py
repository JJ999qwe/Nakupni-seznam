"""Změří díly rytíře Knight 2 v klidové poloze, aby na něj šla napasovat nová zbroj. V projektu nic nemění.

Spouští se v editoru stejně jako info.py: spust(soubor("rozmery.py")). Modely vyveze do Saved/Claude a vypíše jen míry v cm
(x do strany, y dopředu, z nahoru): pro každých 5 cm výšky šířku a hloubku trupu a hlavy a oči, bradu a krk.
"""
import importlib
import sys

CESTA = "C:/Klani/Content/Python"
if CESTA not in sys.path:
    sys.path.insert(0, CESTA)
import oblicej

importlib.reload(oblicej)
CIL = "C:/Klani/Saved/Claude"
vypis = []
for dil in ("Head_2", "helmet", "hood", "hauberk_short", "pants", "boots", "gloves"):
    try:
        sit = oblicej.nacti_fbx(oblicej.vyvez(unreal, dil, CIL))
        v = sit["v"]
        vypis.append(f"## {dil}: {len(v)} bodů, " + ", ".join(f"{o} {min(p[i] for p in v):.1f} až {max(p[i] for p in v):.1f}" for i, o in enumerate("xyz")))
        if dil == "Head_2":
            vypis.append(f"značky {oblicej.znacky(sit)}")
        krok = 2.5 if dil in ("Head_2", "helmet") else 5
        rezy = {}
        for x, y, z in v:
            if dil in ("gloves", "boots") or abs(x) < 24:                       # paže do řezu trupem nepatří
                rezy.setdefault(round(z / krok), []).append((abs(x), y))
        for k in sorted(rezy):
            b = rezy[k]
            stred = [y for x, y in b if x < 4] or [0]
            vypis.append(f"z {k * krok:.1f}: šířka {max(x for x, _ in b):.1f}, y {min(y for _, y in b):.1f} až {max(y for _, y in b):.1f}, uprostřed {min(stred):.1f} až {max(stred):.1f}")
    except Exception as e:
        vypis.append(f"!! {dil}: {type(e).__name__} {e}")
"\n".join(vypis)
