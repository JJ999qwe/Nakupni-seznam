"""Chůze a běh rytíře v bojovém postoji, spočítané po kloubech na kostře Knight 2, a zápis do pohyby.json.

Krok je dvojkrok (levá i pravá) o délce 2 vteřiny; jak rychle se přehraje, počítá animace ve hře z délky kroku (`krok`), takže nohy po zemi nekloužou.
Osy: x vlevo, y dopředu, z nahoru. Použití: python3 chuze.py [cesta/pohyby.json]   (až po prevod.py)
"""
import json, os, sys
import numpy as np
CIL = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__)) + '/../Content/Python/pohyby.json'
sys.argv = sys.argv[:1]
import prevod as V
from prevod import osa, nrm, ram, ik, slerpm, quat, M0, T0, P0, RODIC, STOPA
X, Y, Z = np.eye(3); ot = lambda z=0., x=0., y=0.: osa(Z, np.radians(z)) @ osa(X, np.radians(x)) @ osa(Y, np.radians(y))      # stočení vpravo, záklon, úklon vlevo
sm = lambda a, b, t: (lambda q: q * q * (3 - 2 * q))(np.clip((t - a) / (b - a), 0, 1)); mj = lambda q: q ** 3 * (10 - 15 * q + 6 * q * q)
def postoj(jm):                                                       # střeh, ze kterého se vychází
    global ZR, ZP, ZM, D0
    ZR, ZP, _, ZM, *_ = V.snimek(V.Z['zaznam'][jm]['snimky'][60]); D0 = {b: ZR[b] @ M0[b].T for b in ZR if b != 'root'}
postoj('klid')
N, SPICKA = 60, {s: P0['ball_' + s] - P0['foot_' + s] for s in 'lr'}
PATA = {s: np.array([0, -5., -P0['foot_' + s][2] + .5]) for s in 'lr'}                                                            # pata od kotníku

# krok = o kolik se tělo posune za dvojkrok (cm), opora = jak dlouho je noha na zemi, sirka a predek = kde chodidla stojí, zdvih = výška špičky, posun = těžiště před chodidly, pata = zvednutí paty na konci opory,
# spicka = zvednutí špičky před dopadem, snizeni = pokrčení, houp / kyv = pohyb pánve nahoru a do stran, boky / ramena = stáčení, predklon ve stupních, mec = posun meče od střehu
DRUHY = {
    'chuze_vpred': dict(krok=132, smer=(0, 1), opora=.62, sirka=11, predek=3, posun=-1, zdvih=4.0, pata=52, spicka=12, snizeni=6, houp=1.7, kyv=2.6, boky=7, ramena=4.5, predklon=5, rovne=.65),
    'chuze_vzad': dict(krok=104, smer=(0, -1), opora=.64, sirka=13, predek=3, posun=0, zdvih=4.5, pata=20, spicka=6, snizeni=6.5, houp=1.3, kyv=2.8, boky=4, ramena=2.5, predklon=3, rovne=.35),
    'chuze_vlevo': dict(krok=64, smer=(1, 0), opora=.60, sirka=24, predek=14, posun=0, zdvih=4.5, pata=10, spicka=2, snizeni=7.5, houp=1.5, kyv=3.0, boky=2, ramena=1.5, predklon=4, rovne=0.),
    'chuze_vpravo': dict(krok=64, smer=(-1, 0), opora=.60, sirka=24, predek=14, posun=0, zdvih=4.5, pata=10, spicka=2, snizeni=7.5, houp=1.5, kyv=3.0, boky=2, ramena=1.5, predklon=4, rovne=0.),
    'beh': dict(krok=215, smer=(0, 1), opora=.37, sirka=8, predek=2, posun=-6, zdvih=9, pata=78, spicka=6, snizeni=8.5, houp=-3.4, kyv=1.6, boky=10, ramena=8, predklon=11, rovne=.8, mec=(4, -7, -3)),
}

# chůze s mečem v každém ze čtyř střehů: hra z ní bere jen trup a ruce (krok_*), nohy jdou podle směru pohybu
DRUHY.update({'krok_' + z: dict(DRUHY['chuze_vpred'], streh='streh_' + z, boky=5, ramena=3.5, predklon=4, rovne=.25) for z in 'RLUD'})

def noha(o, s, f):
    """kotník a sklon chodidla v části kroku f (0 = došlap); dozadu je to dopředný krok pozpátku"""
    vzad = o['smer'][1] < 0; p = (-f + o['opora'] if vzad else f) % 1; op, K = o['opora'], o['krok']; q = max(0, (p - op) / (1 - op))
    u = K * op / 2 - p * K + K * mj(q) + o['posun']                                                                                  # chodidlo vůči tělu ve směru chůze
    pata = o['pata'] * (sm(op - .3, op + .03, p) if p < op + .03 else 1 - sm(.05, .68, (p - op - .03) / (1 - op - .03)) )
    spi = o['spicka'] * (sm(.5, .92, q) if p > op else 1 - sm(0, .1, p)); zdv = o['zdvih'] * np.sin(np.pi * np.clip(q, 0, 1)) ** 1.4 * (1.15 - .3 * q)
    z = s == 'l'; bok = 1 if z else -1; stoc = (1 - o['rovne']) * (-7 if z else 35) * (.75 if o['smer'][0] else .9) + o['rovne'] * bok * -6      # chodidla ve střehu: levé dopředu, pravé ven
    F = ot(stoc) @ ot(x=spi - pata); sx, sy = o['smer']; misto = np.array([bok * o['sirka'], (1 if z else -1) * o['predek'] + 12., 0.]) + np.array([sx, sy, 0]) * (-u if vzad else u)
    if spi > pata: pivot = F @ PATA[s]; zem = ot(stoc) @ PATA[s]                                                                  # stojí na patě, jinak na špičce
    else: pivot = F @ SPICKA[s]; zem = ot(stoc) @ SPICKA[s]
    zakl = misto - ot(stoc) @ SPICKA[s] * [1, 1, 0]; kotnik = np.array([zakl[0], zakl[1], P0['foot_' + s][2]]) + zem - pivot; kotnik[2] += zdv
    prsty = ot(stoc) @ ot(x=(spi - pata) * (1 if spi > pata else 0 if p < op else sm(.0, .5, q) * .6))                                   # prsty zůstávají na zemi, když se pata zvedá
    return kotnik, F, prsty, p < op

def snimek(o, f):
    R, P = {'root': np.eye(3)}, {'root': np.zeros(3)}
    def dej(b, rot): R[b] = rot; P[b] = P[RODIC[b]] + R[RODIC[b]] @ T0[b]
    w = 2 * np.pi * f; sx, sy = o['smer']; zn = -1 if sy < 0 else 1; k = o['rovne']; stred = o['opora'] / 2                       # levá došlapuje v 0, pravá v 0.5
    houp = -o['houp'] * np.cos(2 * (w - 2 * np.pi * (.04 if o['houp'] > 0 else stred - .02))) ; kyv = o['kyv'] * np.cos(w - 2 * np.pi * stred)
    if sy < 0: kyv = -kyv * -1
    bo = -o['boky'] * np.cos(w) * zn * -1; ra = o['ramena'] * np.cos(w - .25) * zn * -1; zak = np.degrees(np.arctan2(D0['pelvis'][1, 0], D0['pelvis'][0, 0]))
    Dp = ot(zak * (1 - k * .75) + bo, -o['predklon'] * .5, -1.4 * o['kyv'] / 2.6 * np.cos(w - 2 * np.pi * stred)) @ ot(-zak) @ D0['pelvis']
    hr = np.degrees(np.arctan2(D0['spine_03'][1, 0], D0['spine_03'][0, 0]))
    Dh = ot(hr * (1 - k * .4) + ra, -o['predklon'] - .9 * np.sin(2 * w), .9 * np.cos(w - 2 * np.pi * stred)) @ ot(-hr) @ D0['spine_03']
    R['pelvis'] = Dp @ M0['pelvis']; P['pelvis'] = np.array([kyv + ZP['pelvis'][0] * (1 - k), ZP['pelvis'][1] + 1.2 * o['predklon'] / 5, P0['pelvis'][2] - o['snizeni'] + houp])
    dej('spine_01', slerpm(Dp, Dh, .33) @ M0['spine_01']); dej('spine_02', slerpm(Dp, Dh, .67) @ M0['spine_02']); dej('spine_03', Dh @ M0['spine_03'])
    hl = ot(0, -1.5 - .25 * o['predklon'] + .5 * np.sin(2 * w + .6), .5 * np.cos(w)) @ D0['head']; dej('neck_01', slerpm(Dh, hl, .6) @ M0['neck_01']); dej('head', hl @ M0['head'])
    # meč drží ruce napůl s hrudníkem a napůl na místě, proto v chůzi jen mírně pohupuje se zpožděním
    G = Dh @ D0['spine_03'].T; Gm = slerpm(np.eye(3), G, .55) @ ot(1.6 * np.cos(w - .9), 1.8 * np.cos(2 * w - 1.2), 1.3 * np.sin(w - .5)); mg, my = ZM; dm = np.array(o.get('mec', (0, 0, 0)), float)
    hrd = P['spine_03'] + G @ (mg - ZP['spine_03']); pevne = mg + (P['pelvis'] - ZP['pelvis']) * [.5, 1, 1] - [0, 0, houp * .55]; mg2 = hrd * .55 + pevne * .45 + dm + [0, 0, .5 * np.cos(2 * w - 1.6)]
    for s in 'rl':
        dej('clavicle_' + s, G @ D0['clavicle_' + s] @ M0['clavicle_' + s]); P['upperarm_' + s] = P['clavicle_' + s] + R['clavicle_' + s] @ T0['upperarm_' + s]
        rh = Gm @ ZR['hand_' + s] @ M0['hand_' + s].T; W = mg2 + Gm @ (ZP['hand_' + s] - mg); S = P['upperarm_' + s]; pol = G @ (ZP['lowerarm_' + s] - (ZP['upperarm_' + s] + ZP['hand_' + s]) / 2)
        W, E = ik(S, W, pol, P0['upperarm_' + s], P0['lowerarm_' + s], P0['hand_' + s]); n0 = P0['lowerarm_' + s] - (P0['upperarm_' + s] + P0['hand_' + s]) / 2; n = E - (S + W) / 2
        dej('upperarm_' + s, ram(E - S, n) @ ram(P0['lowerarm_' + s] - P0['upperarm_' + s], n0).T @ M0['upperarm_' + s]); dej('lowerarm_' + s, ram(W - E, n) @ ram(P0['hand_' + s] - P0['lowerarm_' + s], n0).T @ M0['lowerarm_' + s]); dej('hand_' + s, rh @ M0['hand_' + s])
        lo = nrm(W - E); dp = R['lowerarm_' + s] @ M0['lowerarm_' + s].T; q = quat(rh @ dp.T); tw = 2 * np.arctan2(q[:3] @ lo, q[3]); tw = np.arctan2(np.sin(tw), np.cos(tw)); dej('lowerarm_twist_01_' + s, osa(lo, tw * .55) @ dp @ M0['lowerarm_twist_01_' + s])
        for b in ZR:
            if b.endswith('_' + s) and b.split('_')[0] in ('index', 'middle', 'ring', 'pinky', 'thumb'): dej(b, Gm @ ZR[b])
    nat = 0
    for s in 'lr':
        W, F, prsty, opora = noha(o, s, (f + (0 if s == 'l' else .5)) % 1); S = P['thigh_' + s] = P['pelvis'] + R['pelvis'] @ T0['thigh_' + s]; nat = max(nat, np.linalg.norm(W - S) / 87.7)
        ven = 1 if s == 'l' else -1; smk = nrm(F @ Y * [1, 1, 0]); W, E = ik(S, W, smk + np.array([ven * .12, .35, 0]), P0['thigh_' + s], P0['calf_' + s], P0['foot_' + s]); n0 = Y; n = E - (S + W) / 2; n = n if np.linalg.norm(n) > .6 else smk
        dej('thigh_' + s, ram(E - S, n) @ ram(P0['calf_' + s] - P0['thigh_' + s], n0).T @ M0['thigh_' + s]); dej('calf_' + s, ram(W - E, n) @ ram(P0['foot_' + s] - P0['calf_' + s], n0).T @ M0['calf_' + s]); dej('foot_' + s, F @ M0['foot_' + s]); dej('ball_' + s, prsty @ M0['ball_' + s])
    return R, P, nat

def klip(jm):
    o = DRUHY[jm]; postoj(o.get('streh', 'klid')); S = [snimek(o, i / N % 1) for i in range(N + 1)]; loc = np.zeros((N + 1, len(STOPA), 4)); pel = np.array([P['pelvis'] for _, P, _ in S])
    for i, (R, P, _) in enumerate(S):
        for j, b in enumerate(STOPA): q = quat(R[RODIC[b]].T @ R[b]); loc[i, j] = q if i == 0 or q @ loc[i - 1, j] >= 0 else -q
    return loc, pel, max(n for *_, n in S), S

if __name__ == '__main__':
    d = json.load(open(CIL))
    for jm, o in DRUHY.items():
        loc, pel, nat, S = klip(jm); hyb = [j for j in range(len(STOPA)) if np.abs(loc[:, j] - loc[0, j]).max() > 2e-4]; sk = np.degrees(2 * np.arccos(np.clip(np.abs((loc[1:] * loc[:-1]).sum(-1)), 0, 1))).max(0); j = sk.argmax()
        d['pohyby'][jm] = dict(fps=30, n=N + 1, hybe=hyb, stoji={j: [round(float(q), 5) for q in loc[0, j]] for j in range(len(STOPA)) if j not in hyb}, q=V.b64(loc[:, hyb] * 32767), panev=V.b64(pel * 100), koren=V.b64(np.zeros((N + 1, 3))), krok=float(o['krok']))
        print(f"{jm:13} natažení nohy nejvíc {nat:.3f}, konec navazuje {np.abs(np.abs((loc[0] * loc[-1]).sum(-1)) - 1).max():.1e}, největší otočení kosti mezi snímky {sk.max():.1f}° ({STOPA[j]}), nejnižší špička {min(P['ball_' + s][2] for _, P, _ in S for s in 'lr'):.1f}")
    json.dump(d, open(CIL, 'w'), separators=(',', ':'))
