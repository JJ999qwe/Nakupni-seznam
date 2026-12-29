"""Složí herní zvuky z nahrávek CC0 do jednoho souboru snd/zvuky.mp3 a zapíše js/zvuky.js s časy.

Zdroj: npm balík game-sound-effects (zvuky CC0 1.0: Kenney, OpenGameArt, Freesound).
Použití: python3 zvuky.py <složka public/sounds z balíku>
"""
import json, os, subprocess, sys
import numpy as np

SR, SRC = 44100, sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
DIRS = {'o': 'opengameart', 'f': 'freesound', 'r': 'rpg-audio', 'i': 'impact-sounds'}
cache = {}

def raw(name):
    if name not in cache:
        d, n = name.split(':')
        out = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{SRC}/{DIRS[d]}/{n}.mp3', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
        x = np.frombuffer(out, np.float32).astype(float)
        on = np.argmax(np.abs(x) > .02 * np.abs(x).max())
        x = x[max(0, on - 60):]
        cache[name] = x / np.abs(x).max()
    return cache[name]

def filt(x, hp=0, lp=0):
    """Plynulý filtr ve frekvenční oblasti."""
    if not (hp or lp): return x
    n = len(x) + 4096
    f, X = np.fft.rfftfreq(n, 1 / SR), np.fft.rfft(x, n)
    if hp: X *= 1 / np.sqrt(1 + (hp / np.maximum(f, 1)) ** 6)
    if lp: X *= 1 / np.sqrt(1 + (f / lp) ** 6)
    return np.fft.irfft(X, n)[:len(x)]

def lay(name, g=1, rate=1, at=0, hp=0, lp=0, cut=0, start=0, atk=0):
    x = raw(name)[int(start * SR):]
    x = np.interp(np.arange(0, len(x) - 1, rate), np.arange(len(x)), x)
    x = filt(x, hp, lp)
    if cut:
        n = int(cut * SR); x = x[:n].copy(); m = max(1, int(len(x) * .45)); x[-m:] *= np.linspace(1, 0, m) ** 1.6
    if atk:
        m = min(len(x), int(atk * SR)); x[:m] *= np.linspace(0, 1, m) ** 1.5
    x = x / (np.abs(x).max() + 1e-9) * g
    return np.concatenate([np.zeros(int(at * SR)), x])

def mix(*L, peak=.9, drive=0):
    y = np.zeros(max(map(len, L)))
    for x in L: y[:len(x)] += x
    y /= np.abs(y).max()
    if drive: y = np.tanh(y * drive) / np.tanh(drive)
    m = min(len(y), 500); y[-m:] *= np.linspace(1, 0, m)
    return y * peak

def loop(name, start, dur, **k):
    """Smyčka beze švu: konec se prolne do začátku a na obou stranách je přesah."""
    x = filt(raw(name), k.get('hp', 0), k.get('lp', 0)); a, n, f = int(start * SR), int(dur * SR), int(.8 * SR)
    y = x[a:a + n].copy(); w = np.sin(np.linspace(0, np.pi / 2, f)); y[:f] = y[:f] * w + x[a + n:a + n + f] * w[::-1]
    p = int(.1 * SR); y = np.concatenate([y[-p:], y, y[:p]]); return y / np.abs(y).max() * .8

G = {}
ham, light = ['o:hammer-3', 'o:hammer-5', 'o:clang-4', 'o:hammer-4'], [f'i:impactMetal_light_00{i}' for i in range(5)]
# čepel o čepel: náraz, zvonění oceli, sklouznutí ostří, tělo
G['clang'] = [mix(lay(ham[i % 4], 1, r), lay(ham[(i + 1) % 4], .5, r * .8, .004), lay(light[i % 5], .55, 1.1), lay('o:clang-2', .3, 2.2 + i * .13, .002, cut=.62), lay('r:drawKnife1', .16, 1.15, .03, hp=1500), lay('i:impactMetal_medium_003', .4, .9), drive=1.5) for i, r in enumerate([.92, 1, .86, 1.04, .8, .97])]
G['perfect'] = [mix(lay(ham[i], 1, 1.18), lay('o:clang-4', .7, 1.35, .003), lay('o:clang-2', .5, 3.1 + i * .3, cut=.6), lay('o:bell-5', .2, .8 + i * .07, .01), lay('r:knifeSlice', .3, 1.3, .03, hp=2000), lay('i:impactPlate_heavy_001', .35, 1.2), drive=1.5) for i in range(2)]
# rány podle zbroje
G['plate'] = [mix(lay(f'i:impactPlate_medium_00{i}', .9), lay(f'i:impactMetal_medium_00{(i * 2) % 5}', .85, .85), lay(['o:hammer-1', 'o:hammer-4', 'o:hammer-1', 'r:metalPot3'][i], .7, .8 + i * .05, cut=.4), lay('o:clang-3', .3, 1.5 + i * .2, cut=.4), lay(f'i:impactPunch_heavy_00{i}', .8), lay(f'o:chain-{[2, 4, 3, 2][i]}', .1, .8, .05), drive=1.7) for i in range(4)]
G['mail'] = [mix(lay(f'i:impactPunch_heavy_00{i + 1}', 1), lay(f'o:chain-{[3, 2, 4][i]}', .34, .72), lay(f'o:chain-{[4, 3, 2][i]}', .2, 1, .06), lay(light[i], .3, .8), lay('r:clothBelt2', .22, .8), drive=1.5) for i in range(3)]
G['cloth'] = [mix(lay(f'i:impactPunch_medium_00{i}', 1), lay(f'r:cloth{[4, 2, 1][i]}', .45, 1.1), lay(f'f:chop_food-{4 + i}', .35, .8), drive=1.4) for i in range(3)]
G['flesh'] = [mix(lay(f'o:squish-{3 + i}', .8, .8), lay(f'f:chop_food-{4 + i}', .6, .7, cut=.4), lay(f'i:impactSoft_medium_00{i}', .7)) for i in range(3)]
G['blunt'] = [mix(lay(f'o:ground_slam-{[1, 3, 4][i]}', 1, .85), lay(f'i:impactSoft_heavy_00{i}', .9), lay('o:hammer-2', .5, .8), drive=1.6) for i in range(3)]
G['wood'] = [mix(lay(f'i:impactWood_medium_00{i}', 1), lay(f'o:wood_chop-{[4, 2, 5, 4][i]}', .7, .8), lay(f'i:impactPlank_medium_00{i}', .7), lay(light[i], .22, .9), drive=1.6) for i in range(4)]
# švihy
G['whoosh'] = [mix(lay('r:knifeSlice', .8, .5 + i * .06, start=.075, hp=250, lp=2600, atk=.05), lay('o:whoosh-4', .5, 1.5 - i * .15, start=.03, lp=3000, atk=.07, cut=.4), lay('o:whoosh-5', .25, .7, .03)) for i in range(3)]
G['heavy'] = [mix(lay('r:knifeSlice2', .7, .36 + i * .05, start=.13, hp=120, lp=1700, atk=.08), lay('o:whoosh-4', .5, .95 - i * .1, start=.03, lp=2000, atk=.1, cut=.6), lay('o:whoosh-5', .6, .45, .03)) for i in range(2)]
G['draw'] = [mix(lay('r:drawKnife1', 1, .8), lay('r:drawKnife2', .6, .9, .05), lay('o:clang-2', .1, 3, .25, cut=.5))]
# kroky: bláto, kámen, mokro
G['mud'] = [mix(lay(f'i:footstep_snow_00{i % 5}', 1, .85 + .06 * (i % 3)), lay(f'r:footstep0{i}', .7, .8), lay(f'o:squish-{[3, 4, 5, 1, 4, 5][i]}', .24, .7 + .05 * i, .03)) for i in range(6)]
G['stone'] = [mix(lay(f'r:footstep0{i + 3}', 1, .9), lay(f'i:footstep_concrete_00{i % 5}', .8, .8), lay(light[i % 5], .05, 1.4), lay('o:dig-1', .1, 1.2 + i * .1, .02, cut=.12)) for i in range(6)]
G['puddle'] = [mix(lay(f'o:splash-{[5, 2, 5][i]}', .8, .8 + i * .15), lay(f'i:footstep_snow_00{i}', .6)) for i in range(3)]
# zbroj, pád, zbraň o zem, kopnutí
G['jingle'] = [mix(lay(f'o:chain-{[2, 4, 3, 2][i]}', .8, .7 + i * .06, cut=.35), lay(['r:metalClick', 'r:metalLatch', 'r:beltHandle1', 'r:beltHandle2'][i], .5, .8), lay('r:metalPot2', .2, 1.2 + i * .1, cut=.3)) for i in range(4)]
G['fall'] = [mix(lay('o:ground_slam-1', 1, .8), lay(f'i:impactPlate_heavy_00{i}', .9), lay('r:metalPot1', .45, .7 + i * .1, .04), lay('o:chain-3', .2, .7, .06), lay('i:footstep_snow_000', .5, .6, .02), drive=1.5) for i in range(2)]
G['drop'] = [mix(lay(ham[i], .8, .7), lay('r:metalPot3', .7, .9 + i * .15), lay('o:clang-3', .3, 1.9, cut=.5), lay('i:footstep_snow_001', .4)) for i in range(2)]
G['kick'] = [mix(lay(f'i:impactPunch_heavy_00{i + 2}', 1), lay('r:dropLeather', .8), lay('o:ground_slam-3', .5), lay('o:chain-2', .1, .8, .03), drive=1.5) for i in range(2)]
# hlas a dech
G['breath'] = [mix(lay('o:breath-1', .8, .82), peak=.6), mix(lay('o:breath-2', .8, .75), peak=.6)]
G['ouch'] = [mix(lay('f:gasp-1', 1, .72), peak=.7), mix(lay('f:gasp-2', 1, .62), peak=.7), mix(lay('f:gasp-1', 1, .82), peak=.7)]
# aréna
G['cheer'] = [mix(lay('o:applause-1', .55, 1, start=5, cut=4.4, atk=.35), lay('o:crowd-1', 1, 1.06, start=6.5, cut=4.2, atk=.25)), mix(lay('o:applause-1', .4, 1.05, start=9, cut=3, atk=.3), lay('o:crowd-1', 1, .95, start=1, cut=3, atk=.2))]
G['horn'] = [mix(lay('f:trumpet-1', 1), lay('f:trumpet-1', .5, .749, .02)), mix(lay('f:trumpet-3', 1), lay('f:trumpet-3', .5, .749, .02))]
G['fanfare'] = [mix(lay('f:trumpet-2', 1), lay('f:trumpet-2', .45, .749, .015))]
G['drum'] = [mix(lay('o:drum-4', 1), lay('i:impactSoft_heavy_001', .5), lay('o:drum-1', .3, .8)), mix(lay('o:drum-3', 1), lay('i:impactSoft_heavy_002', .5))]
G['thunder'] = [mix(lay('o:thunder-1', 1, .8), lay('o:thunder-1', .7, .55, .5)), mix(lay('o:thunder-1', 1, .6))]
G['crow'] = [mix(lay('o:crow-1', 1), lay('o:crow-1', .8, .95, .75), peak=.7)]
G['coin'] = [mix(lay('r:handleCoins2', 1), peak=.7)]
G['click'] = [mix(lay('r:metalLatch', 1, .9), peak=.6)]
G['buy'] = [mix(lay('r:handleCoins', 1), lay('r:dropLeather', .5, 1, .1), peak=.7)]
LOOPS = {'lcrowd': loop('o:crowd-1', .5, 9), 'lrain': loop('o:rain-2', .5, 6.5), 'lwind': loop('o:wind-4', 1, 9), 'lfire': loop('o:campfire-1', 3, 6, hp=120)}

if __name__ == '__main__':
    out, t, table = [], 0, {}
    def put(x):
        global t
        out.append(x); t += len(x)
    put(np.zeros(int(.25 * SR))); mark = t; put(np.r_[np.ones(40) * .9, -np.ones(40) * .9]); put(np.zeros(int(.25 * SR)))  # značka pro srovnání posunu dekodéru
    for k, L in G.items():
        for x in L: table.setdefault(k, []).append([round(t / SR, 4), round(len(x) / SR, 4)]); put(x); put(np.zeros(int(.06 * SR)))
    for k, x in LOOPS.items(): table[k] = [[round(t / SR, 4), round(len(x) / SR, 4)]]; put(x); put(np.zeros(int(.06 * SR)))
    pcm = np.concatenate(out).astype(np.float32).tobytes(); root = os.path.join(HERE, '..')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-b:a', '96k', os.path.join(root, 'snd', 'zvuky.mp3')], input=pcm, check=True)
    with open(os.path.join(root, 'js', 'zvuky.js'), 'w') as f:
        f.write("'use strict';\n// Vygenerováno skriptem nastroje/zvuky.py: [začátek, délka] v snd/zvuky.mp3, v sekundách.\nconst ZVUKY = { znacka: %s,\n%s\n};\n" % (round(mark / SR, 4), ',\n'.join('  %s: %s' % (k, json.dumps(v)) for k, v in table.items())))
    print(f'{t / SR:.1f} s, {sum(map(len, table.values()))} zvuků')
