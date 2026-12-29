#!/usr/bin/env python3
"""Sestaví textury hry (hra/tex) ze skenů CC0 a zapíše jejich přehled do hra/js/povrchy.js.

Použití: python3 -I povrchy.py SLOZKA_SE_ZDROJI
Složka obsahuje rozbalené balíčky npm: com.mavrodiev.asset-library, aframe-enviropacks (oba nesou původní
skeny z ambientCG a Poly Haven) a obrázky vytažené z fitout-assets (složka fit). Zdroje jednotlivých textur: hra/tex/LICENCE.txt.

Barva (_c) je obyčejný obrázek. Reliéf (_n): R, G = sklon povrchu (OpenGL), B = jas nebo výška se středem 0,5.
"""
import glob, json, os, sys
import numpy as np
from PIL import Image

SRC = sys.argv[1]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tex')
CG = 'com.mavrodiev.asset-library/package/Textures/ambientCG/'
PH = 'com.mavrodiev.asset-library/package/Textures/PolyHaven/'
AF = 'aframe-enviropacks/package/asset/'
os.makedirs(OUT, exist_ok=True)
INFO = {}


def img(p, s, mode='RGB', ch=None):
    im = Image.open(glob.glob(os.path.join(SRC, p))[0])
    im = im.getchannel(ch) if ch else im.convert(mode)
    return np.asarray(im.resize((s, s), Image.LANCZOS)).astype(np.float32) / 255


def lum(a):
    return a @ np.array([.21, .72, .07], np.float32)


def blur(a, r):  # rozmazání přes okraj, aby textura zůstala bezešvá
    k = np.fft.fftfreq(a.shape[0])[:, None] ** 2 + np.fft.rfftfreq(a.shape[1])[None] ** 2
    return np.fft.irfft2(np.fft.rfft2(a) * np.exp(-2 * (np.pi * r) ** 2 * k), a.shape).astype(np.float32)


def norm(a, std=.17, hp=0):  # střed 0,5 a daný rozptyl; hp odečte velké skvrny
    if hp:
        a = a - blur(a, hp)
    return np.clip((a - a.mean()) / (a.std() + 1e-6) * std + .5, 0, 1)


def save(name, a, kind, q):
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))
    f = f'{name}_{kind}.' + ('webp' if kind == 'c' else 'jpg')
    p = os.path.join(OUT, f)
    im.save(p, quality=q, method=6) if kind == 'c' else im.save(p, quality=q, subsampling=0, optimize=True)
    d = INFO.setdefault(name, {})
    d[kind] = 1
    if kind == 'c':  # průměrná barva v lineárním prostoru, shader podle ní barvu dorovná
        d['m'] = [round(float(x), 4) for x in (a.reshape(-1, 3) ** 2.2).mean(0)]
    print(f'{f:16s} {os.path.getsize(p) // 1024} kB')


def relief(name, nor, third, q=84, k=1.):
    n = nor[..., :2] - nor[..., :2].reshape(-1, 2).mean(0)
    save(name, np.dstack([n * k + .5, third]), 'n', q)


def krouzky(s=1024, cols=8, rows=14):
    """Kroužkové pletivo 4 v 1: kroužky z drátu v řadách střídavě nakloněných, výška spočítaná přímo z tvaru."""
    H = np.full((s, s), -1., np.float32)
    px, py, R, r = s / cols, s / rows, s / cols * .565, s / cols * .098
    rr = int(np.ceil(r))
    yy, xx = np.mgrid[-rr:rr + 1, -rr:rr + 1]
    for j in range(rows):
        t = np.radians(27) * (1 if j % 2 else -1)
        for i in range(cols):
            cx, cy = (i + .5 * (j % 2)) * px, j * py
            for a in np.linspace(0, 2 * np.pi, 420, endpoint=False):
                x, y, z = cx + R * np.cos(a), cy + R * np.sin(a) * np.cos(t) * .92, R * np.sin(a) * np.sin(t)
                X, Y = xx + int(np.floor(x)), yy + int(np.floor(y))
                d = r * r - (X - x) ** 2 - (Y - y) ** 2
                m = d > 0
                h = (z + np.sqrt(np.maximum(d, 0))) / px
                np.maximum.at(H, (Y[m] % s, X[m] % s), h[m])
    hole = H < -.9
    Z = np.where(hole, -.42, H)
    gx = (np.roll(Z, -1, 1) - np.roll(Z, 1, 1)) / 2 * px
    gy = (np.roll(Z, -1, 0) - np.roll(Z, 1, 0)) / 2 * px
    gx[hole] = gy[hole] = 0
    n = np.dstack([-gx, gy, np.ones_like(gx)])  # řádky obrázku jdou dolů, osa y nahoru
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6)
    occ = np.clip(1 - np.maximum(blur(Z, s / cols * .16) - Z, 0) * 2.6, .12, 1)
    occ[hole] *= .3
    f = lambda a: np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).resize((512, 512), Image.BOX)).astype(np.float32) / 255
    save('krouzky', np.dstack([f(n[..., 0] * .5 + .5), f(n[..., 1] * .5 + .5), f(occ)]), 'n', 90)


def main():
    # prostředí
    c = img(AF + 'forrest_ground_03*/*diff*', 1024); save('hlina', c, 'c', 80); relief('hlina', img(AF + 'forrest_ground_03*/*nor*', 1024), norm(lum(c), hp=60), 80)
    c = img(PH + 'rocky_trail/*diff*.jpg', 1024); save('sterk', c, 'c', 80); relief('sterk', img(PH + 'rocky_trail/*nor_gl*.jpg', 1024), norm(img(PH + 'rocky_trail/*mask*.png', 1024, ch='B'), .2), 80)
    c = img(PH + 'leafy_grass/*diff*.jpg', 1024); save('trava', c, 'c', 74)
    c = img(AF + 'sandstone_cracks*/*diff*', 1024); relief('kamen', img(AF + 'sandstone_cracks*/*nor*', 1024), norm(lum(c)), 80)
    c = img(AF + 'rock_05*/*diff*', 1024); save('skala', c, 'c', 76); relief('skala', img(AF + 'rock_05*/*nor*', 1024), norm(lum(c)), 78)
    c = img(PH + 'plaster_grey_04/*diff*.jpg', 1024); relief('omitka', img(PH + 'plaster_grey_04/*nor_gl*.jpg', 1024), norm(lum(c)), 78)
    rot = lambda a: np.rot90(a).copy()  # léta dřeva svisle
    c = rot(img(CG + 'PaintedWood009C/*Color.jpg', 1024)); c = np.clip((c - c.mean((0, 1))) * 1.35 + c.mean((0, 1)), 0, 1) * np.array([.62, .57, .52], np.float32); save('drevo', c, 'c', 82)  # tmavší, zvětralé
    n = rot(img(CG + 'PaintedWood009C/*NormalGL.jpg', 1024)); n = np.dstack([1 - n[..., 1], n[..., 0]]); relief('drevo', n, norm(lum(c), hp=80), 80)
    # výstroj
    save('ocel', np.dstack([norm(img(CG + 'Metal009/*MetallicSmoothness.png', 1024, ch='A'), .19, 90), norm(img(CG + 'Metal041A/*MetallicSmoothness.png', 1024, ch='A'), .2), norm(lum(img(AF + 'rock_05*/*diff*', 1024)), .2, 120)]), 'n', 80)
    relief('latka', img('fit/fabric.linen_normal.webp', 512), norm(img('fit/fabric.linen_arm.webp', 512)[..., 0] + lum(img('fit/fabric.linen_color.webp', 512)) * 2, .19), 84, 2.4)
    relief('kuze', img('fit/fabric.leather_normal.webp', 512), norm(img('fit/fabric.leather_arm.webp', 512)[..., 0] + lum(img('fit/fabric.leather_color.webp', 512)) * 2, .19), 86, 1.6)
    c = rot(img(CG + 'Wood048/*Color.jpg', 512)); n = rot(img(CG + 'Wood048/*NormalGL.jpg', 512)); relief('nasada', np.dstack([1 - n[..., 1], n[..., 0]]), norm(lum(c)), 84)
    krouzky()
    with open(os.path.join(OUT, '..', 'js', 'povrchy.js'), 'w', encoding='utf-8') as f:
        f.write("'use strict';\n// Vytvořil nastroje/povrchy.py: textury v tex/ (c = barva, n = reliéf, m = průměrná barva).\nconst POVRCHY = " + json.dumps(INFO, separators=(',', ':')) + ';\n')


main()
