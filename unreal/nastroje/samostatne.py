"""Změří hru spuštěnou bez editoru: uloží rozdělané, zavře editor, spustí hru, po změření ji ukončí a editor zase otevře.

py samostatne.py EDITOR.exe [další přepínače hry]      výsledek píše do Saved/Claude/samostatne.log
Když v editoru někdo hraje nebo se editor nezavře, nic dalšího nedělá.
"""
import csv, ctypes, glob, os, re, statistics, subprocess, sys, time

import nasad

csv.field_size_limit(10 ** 8)                                      # poslední řádek záznamu nese popis všech sloupců

P, EXE = "C:/Klani", sys.argv[1]
ZAZNAMY = os.environ["LOCALAPPDATA"] + "/UnrealEngine/5.9/Saved/Profiling/CSV/*.csv"      # hra bez editoru si zapisuje sem, ne do projektu
nasad.LOG = nasad.C + "/samostatne.log"
pis = nasad.pis


def bezi():
    return "UnrealEditor.exe" in subprocess.run(["tasklist", "/FI", "IMAGENAME eq UnrealEditor.exe"], capture_output=True, text=True, errors="replace").stdout


def rozbor(soubor):
    with open(soubor, encoding="utf-8", errors="replace", newline="") as f:
        radky = list(csv.reader(f))
    hlava = next(r for r in radky if "FrameTime" in r)
    data = [r for r in radky if len(r) >= len(hlava) - 2 and r is not hlava and r != hlava]
    pis(os.path.basename(soubor), "snímků", len(data))
    for od, do, jm in ((0, 300, "začátek"), (len(data) - 1200, len(data) - 5, "ustáleno")):
        for sl in ("FrameTime", "GameThreadTime", "RenderThreadTime", "RHIThreadTime", "GPUTime"):
            if sl in hlava:
                i, h = hlava.index(sl), []
                for r in data[max(0, od):do]:
                    try:
                        h.append(float(r[i]))
                    except (ValueError, IndexError):
                        pass
                if h:
                    h.sort()
                    pis(f"  {jm} {sl}: běžně {statistics.median(h):.1f} ms, nejhorší 1 % {h[int(len(h) * .99) - 1]:.1f} ms, nad 33 ms {sum(x > 33 for x in h)}×, mezi 10. a 90. ze sta {h[len(h) // 10]:.2f}-{h[len(h) * 9 // 10]:.2f} ms")
    g = [(statistics.fmean(float(r[i]) for r in data[-1000:-5] if len(r) > i and r[i].replace(".", "").isdigit()), n) for i, n in enumerate(hlava) if n.startswith("GPU/") and any(len(r) > i and r[i] not in ("", "0", "0.0000") for r in data[-50:-5])]
    pis("  grafika:", ", ".join(f"{n[4:]} {x:.1f}" for x, n in sorted(g, reverse=True)[:14]))


def main():
    open(nasad.LOG, "w").close()
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
    if bezi():
        nasad.pripoj()
        if not nasad.pockej_na_hrace(3):
            return pis("někdo hraje, měření vynecháno")
        v = nasad.uloz()
        pis("uloženo:", v)
        if "zbývá 0" not in v:
            return pis("něco nejde uložit, editor nechávám otevřený")
        try:
            nasad.spust("unreal.SystemLibrary.quit_editor()", 1)
        except Exception:
            pass                                                     # spojení se zavřením editoru přeruší
        for _ in range(45):
            time.sleep(2)
            if not bezi():
                break
        else:
            return pis("editor se nezavřel, nic dalšího nedělám")
    stare = set(glob.glob(ZAZNAMY))
    t0 = time.time()
    with open(P + "/Hrat.bat", encoding="utf-8") as f:                # stejné přepínače, s jakými hru spouští hráč
        prepinace = re.search(r"(/Game/Klani/Arena .*)", f.read()).group(1).strip()
    hra = subprocess.Popen(" ".join([f'"{EXE}"', f'"{P}/Klani.uproject"', prepinace, "-csvCaptureFrames=2600", "-csvGpuStats", *sys.argv[2:]]))
    pis("přepínače:", prepinace)
    pamet, soubor, velikost = [], None, -1
    try:
        while time.time() - t0 < 130 and hra.poll() is None:
            time.sleep(1.5)
            pamet.append(int(subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout.strip() or 0))
            nove = [f for f in glob.glob(ZAZNAMY) if f not in stare]
            if nove:
                soubor = max(nove, key=os.path.getmtime)
                v, velikost = velikost, os.path.getsize(soubor)
                if v == velikost > 0:
                    break
    finally:
        if hra.poll() is None:
            hra.terminate()
    pis(f"hra běžela {time.time() - t0:.0f} s, paměť grafiky nejvýš {max(pamet, default=0)} MB")
    if soubor:
        rozbor(soubor)
    else:
        pis("měření se nezapsalo")
    pis("KONEC")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if EXE.endswith(".csv"):                                       # samostatne.py ZAZNAM.csv jen přečte hotové měření
        open(nasad.LOG, "w").close()
        rozbor(EXE)
        sys.exit()
    try:
        main()
    except BaseException as e:
        pis("PŘERUŠENO", type(e).__name__, e)
        raise
    finally:
        for _ in range(20):                                         # ukončená hra chvíli dobíhá
            if not bezi():
                break
            time.sleep(1)
        if not bezi():
            subprocess.Popen([EXE, P + "/Klani.uproject"])
