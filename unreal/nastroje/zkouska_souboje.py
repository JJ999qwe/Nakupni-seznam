"""Zkouška pravidel souboje bez Unrealu: vykoná zkrácený zápis ze souboj_logika.py nad zjednodušeným světem (dva kruhy na rovině).

Hlídá výjimky, neznámé funkce a čtení z neplatných objektů. Použití: python3 zkouska_souboje.py
"""
import json, base64, math, os, random, sys
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D + '/../Content/Python')
import numpy as np, souboj_logika as L, souboj_zapis as Z

POHYBY = json.load(open(D + '/../Content/Python/pohyby.json'))['pohyby']
KOREN = {k: np.frombuffer(base64.b64decode(p['koren']), '<i2').reshape(-1, 3) / 100 for k, p in POHYBY.items() if k.startswith(('sek', 'silny', 'uskok'))}
CAS = [0.0]
VAROVANI = {}
def varuj(x): VAROVANI[x] = VAROVANI.get(x, 0) + 1
class Navrat(Exception): pass
V = lambda *a: np.array(a, float)
uhel = lambda a: (a + 180) % 360 - 180
class Rot:
    def __init__(s, pitch=0, yaw=0): s.pitch, s.yaw = pitch, yaw

def nacti(text):
    f = {}
    bez = lambda n: [bez(x) if isinstance(x, list) else x for x in n if not (isinstance(x, str) and x[0] == ';')]
    for n in bez(Z.rozber(L.hotovo(text))):
        if isinstance(n, list) and n[1] in ('fn', 'event'):
            t = n[3:]; pr, ret, loc = [], [], {}
            while t and isinstance(t[0], list) and t[0][1] in ('params', 'returns', 'locals'):
                h = t.pop(0); j = [x[1] for x in h[2:]]
                if h[1] == 'params': pr = j
                elif h[1] == 'returns': ret = j
                else: loc = {x[1]: 0 for x in h[2:]}
            f[n[2].strip('`').replace('self.', '')] = (pr, loc, t)
    return f
def vychozi(popis):
    d = {}
    for p in popis.replace('\n', '|').split('|'):
        c = p.split()
        if c: d[c[0]] = {'F': float, 'I': int, 'B': lambda x: x == '1'}[c[1]](c[2]) if len(c) > 2 else '' if c[1] == 'S' else V(0, 0, 0) if c[1] == 'VEK' else [1] if c[1] == 'ZV' else None
    return d
BOJ, SOU, HRA = nacti(L.BOJOVNIK), nacti(L.SOUPER), nacti(L.HRAC)

class Boj:
    def __init__(s, souper, x, yaw):
        s.v = vychozi(L.BOJOVNIK_PROMENNE); s.v.update(Mec='mec', Mesh='mesh', CapsuleComponent='kapsle', CharacterMovement=s); s.pos = V(x, 0, 95); s.vel = V(0, 0, 0); s.vstup = V(0, 0, 0); s.yaw = yaw; s.maxv = 210; s.mont = None; s.jm = 'soupeř' if souper else 'hráč'; s.log = []; s.svet = None
        s.v['JeHrac'] = not souper; s.trida = [BOJ]
        if souper: s.v.update(vychozi(L.SOUPER_PROMENNE)); s.trida.append(SOU)
        else: s.v.update(vychozi(L.HRAC_PROMENNE)); s.trida.append({'Udalost': HRA['Udalost'], 'Zastav': HRA['Zastav'], 'Ohlas': HRA['Ohlas']})
    vpred = lambda s: V(math.cos(math.radians(s.yaw)), math.sin(math.radians(s.yaw)), 0)
    vpravo = lambda s: V(-math.sin(math.radians(s.yaw)), math.cos(math.radians(s.yaw)), 0)
    def posun(s, d):
        s.pos = s.pos + d; o = s.v.get('Cil'); r = np.linalg.norm(s.pos[:2])
        if r > 1000: s.pos[:2] *= 1000 / r
        if o is not None and o.v['Stav'] < 10:
            m = s.pos - o.pos; m[2] = 0; n = np.linalg.norm(m)
            if n < 92: s.pos = s.pos + m / max(n, 1e-6) * (92 - n)
    def volej(s, jm, *a, od=None):
        if jm == 'Castice': return
        i = next(i for i in range((len(s.trida) if od is None else od) - 1, -1, -1) if jm in s.trida[i]); pr, loc, telo = s.trida[i][jm]
        if len(a) != len(pr): raise TypeError(f'{jm}: {len(a)} vstupů místo {len(pr)}')
        if jm == 'Udalost' and od is None: s.log.append((round(CAS[0], 2), a[0]))
        r = Ram(s, dict(zip(pr, a)), dict(loc), i)
        try: r.telo(telo)
        except Navrat as n: return n.args[0]
    def krok(s, dt):
        s.vstup = V(0, 0, 0); s.volej('ReceiveTick', dt)
        if s.mont:
            k = s.mont; t0 = k['t']; k['t'] += dt * k['r']; K = KOREN.get(k['k'])
            if K is not None and k['kam'] == 'DefaultSlot':
                g = lambda t: K[min(len(K) - 1, max(0, int(t * 30)))]; d = g(k['t']) - g(t0); s.posun(s.vpred() * d[1] - s.vpravo() * d[0])
            if k['t'] > POHYBY[k['k']]['n'] / 30: s.mont = None
        c = s.vstup / max(1, np.linalg.norm(s.vstup)) * s.maxv; r = c - s.vel; m = (1100 if np.any(c) else 700 + 6 * np.linalg.norm(s.vel)) * dt; n = np.linalg.norm(r); s.vel = c if n <= m else s.vel + r / n * m; s.posun(s.vel * dt)

def vyraz(o, jm):
    if o is None: varuj('čtení z neplatného objektu: ' + jm); return 0
    if jm not in o.v: raise KeyError(jm)
    return o.v[jm]
class Ram:
    def __init__(s, ja, par, loc, uroven): s.ja, s.p, s.l, s.u = ja, par, loc, uroven
    def telo(s, t):
        for x in t: s.e(x)
    def atom(s, t):
        if t in Z.ZKRATKY: return {'NOW': lambda: CAS[0], 'VOLNY': lambda: s.ja.v['Stav'] == 0 or s.ja.v['Stav'] == 4 and s.ja.v['Cas'] > .06, 'ANIM': lambda: s.ja, 'KDE': lambda: s.ja.pos.copy()}[t]()
        if t[0] == '"': return t.strip('"')
        if t[0] == '%': return s.l[t[1:]]
        if t[0] == '$': a, _, b = t[1:].partition('>'); return vyraz(s.ja.v[a], b) if b else vyraz(s.ja, a)
        if t[0] == '#': a, _, b = t[1:].partition('.'); return vyraz(s.p[a], b)
        if t in ('true', 'false'): return t == 'true'
        if t == 'self': return s.ja
        if t in s.p: return s.p[t]
        try: return int(t)
        except ValueError: return float(t)
    def e(s, n):
        if isinstance(n, str): return None if n == '_' else s.atom(n)
        t = n[1:]; h = t[0]; a = t[1:]; e = s.e
        if isinstance(h, list) or h[0] in '-0123456789' and len(t) == 3 and h != '-': return V(*[e(x) for x in t])
        if h == '=': s.ja.v[a[0]] = e(a[1]); assert a[0] in s.ja.v; return
        if h == '=>': o = e(a[0]); assert a[1] in o.v, a[1]; o.v[a[1]] = e(a[2]); return
        if h == '%': assert a[0] in s.l, a[0]; s.l[a[0]] = e(a[1]); return
        if h == 'return': raise Navrat(e(a[0]))
        if h in ('if', 'elif'):
            v = e(a[0]); jinak = [x for x in a[1:] if isinstance(x, list) and x[1] in ('elif', 'else')]
            if v: s.telo([x for x in a[1:] if x not in jinak])
            elif jinak: j = jinak[0]; s.e(['('] + j[1:2] + j[2:] + jinak[1:]) if j[1] == 'elif' else s.telo(j[2:])
            return
        if h == 'switch':
            v = e(a[1]); vet = {x[1][1:]: x[2:] for x in a[2:]}; return s.telo(vet.get(str(v), vet.get('Default', [])))
        if h == 'select':
            v = e(a[1]); v = str(bool(v)).lower() if a[0] == 'bool' else str(int(v)); d = {a[i][1:]: a[i + 1] for i in range(2, len(a) - 1, 2)}; r = {k: e(x) for k, x in d.items() if k != '!type'}; return r.get(v, 0)
        if h == 'bind':
            v = e(a[1])
            if isinstance(a[0], list): s.p.update(zip(a[0][1:], v if v is not None else [0] * 9))
            else: s.p[a[0]] = v
            return v
        if h == 'klip': return f"/A_{a[0]}_{'RLUD'[int(e(a[1]))]}.x"
        if h == '?': k, x, y = map(e, a); return x if k else y
        if h == 'ok': return e(a[0]) is not None
        if h == 'and': return all([e(x) for x in a])
        if h == 'or': return any([e(x) for x in a])
        if h == 'not': return not e(a[0])
        if h == 'struct': return Rot(yaw=float(a[a.index(':Yaw') + 1]) if ':Yaw' in a else 0)
        if h in '+-*/<><=>===!=mod' and h[0] in '+-*/<>=!m' and not h.startswith('!Z') and h in ('+', '-', '*', '/', '<', '>', '<=', '>=', '==', '!=', 'mod'):
            x = [e(q) for q in a]; r = x[0]
            for y in x[1:]:
                if h == '/' and isinstance(r, int) and isinstance(y, int): r = r // y
                else: r = {'+': lambda: r + y, '-': lambda: r - y, '*': lambda: r * y, '/': lambda: r / y if y else 0, '<': lambda: r < y, '>': lambda: r > y, '<=': lambda: r <= y, '>=': lambda: r >= y, '==': lambda: r == y, '!=': lambda: r != y, 'mod': lambda: r % y}[h]()
            return r
        if h == '.yaw': return e(a[0]).yaw
        if h[0] == '!':
            if h == '!>': o = e(a[0]); return o.volej(a[1], *map(e, a[2:]))
            return s.ja.volej(h[1:], *map(e, a))
        if h.startswith('parent.'): return s.ja.volej(h[7:], *map(e, a), od=s.u)
        poz, jmen = [], {}; i = 0
        while i < len(a):
            if isinstance(a[i], str) and a[i][0] == ':': jmen[a[i][1:]] = e(a[i + 1]); i += 2
            else: poz.append(e(a[i])); i += 1
        return s.motor(h, poz, jmen)
    def motor(s, h, p, j):
        J = s.ja
        if h.startswith('K.'):
            f = h[2:]; F = {'FMax': max, 'FMin': min, 'Abs': abs, 'FClamp': lambda x, a, b: min(b, max(a, x)), 'RandomFloatInRange': random.uniform, 'RandomIntegerInRange': random.randint, 'RandomBoolWithWeight': lambda w: random.random() < w, 'RandomFloat': random.random, 'RandomBool': lambda: random.random() < .5,
                 'Conv_IntToDouble': float, 'FTrunc': int, 'VSize': np.linalg.norm, 'Normal': lambda v: v / max(1e-6, np.linalg.norm(v)), 'MakeVector': V, 'MakeRotator': lambda r, pi, y: Rot(pi, y), 'FindLookAtRotation': lambda a, b: Rot(yaw=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))), 'NormalizedDeltaRotator': lambda a, b: Rot(yaw=uhel(a.yaw - b.yaw)),
                 'RInterpTo': lambda a, b, dt, v: Rot(yaw=a.yaw + uhel(b.yaw - a.yaw) * min(1, dt * v))}
            return F[f](*p)
        if h == 'self.GetHorizontalDistanceTo': return float(np.linalg.norm((J.pos - p[0].pos)[:2]))
        if h == 'Actor.K2_GetActorLocation': return p[0].pos.copy()
        if h in ('Actor.K2_GetActorRotation', 'self.K2_GetActorRotation'): return Rot(yaw=(p[0] if p else J).yaw)
        if h in ('Actor.GetActorForwardVector', 'self.GetActorForwardVector'): return (p[0] if p else J).vpred()
        if h == 'self.GetActorRightVector': return J.vpravo()
        if h == 'self.GetVelocity': return J.vel.copy()
        if h == 'self.K2_SetActorRotation': J.yaw = j['NewRotation'].yaw; return
        if h == 'self.K2_AddActorWorldOffset': return J.posun(j['DeltaLocation'])
        if h == 'self.AddMovementInput': J.vstup = J.vstup + j['WorldDirection'] * j['ScaleValue']; return
        if h == 'CharacterMovementComponent.AddImpulse': p[0].vel = p[0].vel + j['Impulse']; return
        if h == '`CharacterMovementComponent.MaxWalkSpeed`' or h == 'set': return
        if h == 'AnimInstance.PlaySlotAnimationAsDynamicMontage':
            k = j['Asset'].split('/')[-1].split('.')[0][2:]; assert k in POHYBY, k; J.mont = dict(k=k, t=j['InTimeToStartMontageAt'], r=j['InPlayRate'], kam=j['SlotNodeName']); return J.mont
        if h == 'AnimInstance.Montage_SetPlayRate':
            if j['Montage']: j['Montage']['r'] = j['NewPlayRate']
            return
        if h == 'AnimInstance.Montage_Stop': J.mont = None; return
        if h == 'KismetStringLibrary.Right': return p[0][-p[1]:]
        if h == 'KismetStringLibrary.Concat_StrStr': return p[0] + p[1]
        if h == 'KismetArrayLibrary.Array_Length': return 0
        if h in ('CharacterMovementComponent.DisableMovement', 'CharacterMovementComponent.SetMovementMode', 'PrimitiveComponent.SetCollisionEnabled', 'GameplayStatics.SetGlobalTimeDilation'): return
        if h == 'GameplayStatics.GetRealTimeSeconds': return CAS[0]
        raise KeyError(h)
# (set `X` obj hodnota) se zápisem do součásti motoru
_e = Ram.e
def _set(s, n):
    if isinstance(n, list) and n[1] == 'set': assert 'MaxWalkSpeed' in n[2], n[2]; s.ja.maxv = _e(s, n[4]); return
    return _e(s, n)
Ram.e = _set

def zapas(i, hraj, cas=40, seed=1, x=165):
    random.seed(seed); CAS[0] = 10.0; h, o = Boj(False, -x, 0), Boj(True, x, 180); h.v['Cil'], o.v['Cil'] = o, h
    for pole, v in zip(L._POLE, L.SOUPERI[i]):
        if pole != '_': assert pole in o.v, pole; o.v[pole] = float(v) if isinstance(v, float) or pole not in ('Jmeno', 'Titul', 'RetezMax') else v
    for b in (h, o): b.v['Zivot'] = b.v['ZivotMax']
    stav = {}; vz = []
    while CAS[0] < 10 + cas and h.v['Stav'] < 10 and o.v['Stav'] < 10:
        dt = 1 / 60; CAS[0] += dt; hraj(h, o, stav); h.krok(dt); o.krok(dt); vz.append((float(np.linalg.norm(h.pos - o.pos)), h.v['Stav'], o.v['Stav']))
    return h, o, vz

def bot(h, o, s):
    d = np.linalg.norm(h.pos - o.pos); v = h.v
    if CAS[0] > s.get('dal', 0):
        s['dal'] = CAS[0] + random.uniform(.25, .9); s['chce'] = random.choice(['blizko', 'dosah', 'dosah', 'dosah']); v['Smer'] = random.randint(0, 3)
        if d < 150 and random.random() < .5: h.volej('Odstrc', random.random() < .5)
        elif d < 240 and random.random() < .55: h.volej('Utok', random.randint(0, 3), False, .3, False)
    nebezpeci = o.v['Stav'] == 1 and o.v['Cas'] > o.v['Naprah'] - .25
    if nebezpeci != s.get('k') and (not nebezpeci or random.random() < .12): h.volej('Kryt', bool(nebezpeci)); s['k'] = nebezpeci
    v['Vpred'] = max(-1, min(1, (d - (100 if s['chce'] == 'blizko' else 185)) / 40))
def turnaj(i):
    vys, ud, blizko, n, strk = [], {}, 0, 0, [0, 0]
    for seed in range(8):
        h, o, vz = zapas(i, bot, 60, seed); vys.append((h.v['Stav'] >= 10, o.v['Stav'] >= 10, len(vz) / 60)); blizko += sum(v[0] < 150 for v in vz); n += len(vz)
        for k, b in enumerate((o, h)): strk[k] += sum(e.startswith('strk') for _, e in b.log)
        for _, e in h.log + o.log: ud[e] = ud.get(e, 0) + 1
    assert min(strk) > 0 and ud['strkruka'] and ud['strkmec'], 'odstrčení se v zápase neobjevilo'
    return f"{L.SOUPERI[i][0]}: hráč vyhrál {sum(v[1] for v in vys)}, prohrál {sum(v[0] for v in vys)} z {len(vys)}, průměrně {np.mean([v[2] for v in vys]):.0f} s; na tělo {blizko/n:.0%} času; odstrčení hráčem {strk[0]}, soupeřem {strk[1]} " + str({k: v for k, v in sorted(ud.items(), key=lambda x: -x[1]) if k != 'krok'}), VAROVANI

if __name__ == '__main__':
    # 1) hráč přijde na tělo a odstrčí rukou / mečem; soupeř jen stojí, nebo drží kryt
    for mecem in (False, True):
        for kryje in (False, True):
            def klid(b): b.trida = [BOJ]
            def h1(h, o, s):
                klid(o); o.v['ChceKryt'] = kryje; h.v['Vpred'] = 1.0 if not s.get('t') and np.linalg.norm(h.pos - o.pos) > 130 else 0
                if np.linalg.norm(h.pos - o.pos) <= 130 and 't' not in s: h.volej('Odstrc', mecem); s['t'] = CAS[0]; assert h.v['Stav'] == 9
            h, o, vz = zapas(0, h1, 5); d = [v[0] for v in vz]; i = next(i for i, v in enumerate(vz) if v[1] == 9); print(f"{'mečem' if mecem else 'rukou'}{', soupeř kryje' if kryje else ''}: vzdálenost {d[i]:.0f} -> nejblíž {min(d):.0f} -> {d[i+60]:.0f} cm, zavrávorání {sum(v[2] == 6 for v in vz)/60:.2f} s, odstrčení {sum(v[1] == 9 for v in vz)/60:.2f} s, výdrž {h.v['Vydrz']:.0f}/{o.v['Vydrz']:.0f}", o.log[:3])
    # 2) z dálky se nic nestane
    def h2(h, o, s): o.trida = [BOJ]; h.volej('Odstrc', False); assert h.v['Stav'] == 0
    zapas(0, h2, 1); print('z dálky: nic')
    # 3) celé zápasy proti umělé inteligenci: hráč útočí, kryje, občas se natlačí
    from multiprocessing import Pool
    with Pool(3) as p:
        for text, var in p.map(turnaj, range(3)):
            print(text)
            for k, n in var.items(): VAROVANI[k] = VAROVANI.get(k, 0) + n
    print('varování:', VAROVANI or 'žádná')
