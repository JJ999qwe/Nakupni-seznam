"""Uhladí skoky v hotových pohybech v pohyby.json (pády, omráčení, zakončení), které se znovu nenahrávají, protože jsou s hrou vyladěné.

Kost, která se mezi dvěma snímky otočí trhnutím (chodidlo při kleknutí, hlava na konci omráčení), se vyhladí jen kolem toho místa. Úchop obou rukou na meči zůstává, prsty a paže se nemění.
Použití: python3 uhlad.py pad,omracen,zaver [cesta/pohyby.json]
"""
import base64, json, os, sys
import numpy as np
CIL = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(os.path.abspath(__file__)) + '/../Content/Python/pohyby.json'
d = json.load(open(CIL)); KOSTI = d['kosti']; JEN = ('foot', 'ball', 'calf', 'thigh', 'head', 'neck', 'spine', 'pelvis')

def vyhlad(x, r):
    h = np.hanning(2 * r + 3)[1:-1]; h /= h.sum(); y = np.pad(x, ((r, r), (0, 0)), 'edge'); return sum(w * y[k:k + len(x)] for k, w in enumerate(h))

for jm, p in d['pohyby'].items():
    if not jm.startswith(tuple(sys.argv[1].split(','))): continue
    n = p['n']; q = np.frombuffer(base64.b64decode(p['q']), '<i2').reshape(n, -1, 4) / 32767.; r = 3 if jm.startswith('pad') else 6; zprava = []      # pády mají 30 snímků za vteřinu, ostatní 60
    for k, j in enumerate(p['hybe']):
        if not KOSTI[j].startswith(JEN): continue
        x = q[:, k] / np.linalg.norm(q[:, k], axis=1, keepdims=True)
        for i in range(1, n): x[i] *= -1 if x[i] @ x[i - 1] < 0 else 1
        uh = np.degrees(4 * np.arcsin(np.clip(np.linalg.norm(x[1:] - x[:-1], axis=1) / 2, 0, 1))); z = np.abs(np.diff(uh)); mez = 14 if r == 3 else 5      # změna otočení mezi snímky ve stupních
        skoky = [i + 1 for i in range(2, n - 2) if z[i] > mez]
        if not skoky: continue
        v = np.array([max(1 - max(0, abs(i - s) - r * .6) / (r * 1.2) for s in skoky) for i in range(n)]).clip(0, 1)[:, None]; v = v * v * (3 - 2 * v); y = x * (1 - v) + vyhlad(x, r) * v; y /= np.linalg.norm(y, axis=1, keepdims=True)
        po = np.degrees(4 * np.arcsin(np.clip(np.linalg.norm(y[1:] - y[:-1], axis=1) / 2, 0, 1))); q[:, k] = y; zprava.append(f'{KOSTI[j]} {z.max():.0f}->{np.abs(np.diff(po)).max():.0f}')
    p['q'] = base64.b64encode(np.round(q * 32767).astype('<i2').tobytes()).decode(); print(jm, ', '.join(zprava) or 'bez skoků')
json.dump(d, open(CIL, 'w'), separators=(',', ':'))
