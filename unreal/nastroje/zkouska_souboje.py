"""Zkouška pravidel souboje bez Unrealu: vykoná zkrácený zápis ze souboj_logika.py nad zjednodušeným světem (dva kruhy na rovině).

Hlídá výjimky, neznámé funkce a čtení z neplatných objektů. Použití: python3 zkouska_souboje.py
"""
import json, base64, math, os, random, sys
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D + '/../Content/Python')
import numpy as np, souboj_logika as L, souboj_zapis as Z

POHYBY = json.load(open(D + '/../Content/Python/pohyby.json'))['pohyby']
KOREN = {k: np.frombuffer(base64.b64decode(p['koren']), '<i2').reshape(-1, 3) / 100 for k, p in POHYBY.items() if k.startswith('uskok')}
CAS = [0.0]
REAL, DIL = [0.0], [1.0]                                                     # skutečný čas a zpomalení (jen scéna zakončení)
SVET = {}
VSTUP = {}                                                                     # myš a páčky pro zkoušku volby směru
BEZ = set()                                                                    # funkce, které se zrovna přeskakují (výraz obličeje v zápasech, na souboj nemá vliv a brzdí)
VAROVANI = {}
def varuj(x): VAROVANI[x] = VAROVANI.get(x, 0) + 1
class Navrat(Exception): pass
V = lambda *a: np.array(a, float)
uhel = lambda a: (a + 180) % 360 - 180
class Rot:
    def __init__(s, pitch=0, yaw=0): s.pitch, s.yaw = float(pitch), float(yaw)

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
        if c: d[c[0]] = {'F': float, 'I': int, 'B': lambda x: x == '1', 'S': str}[c[1]](c[2]) if len(c) > 2 else '' if c[1] == 'S' else V(0, 0, 0) if c[1] == 'VEK' else Rot() if c[1] == 'ROT' else [1] if c[1] == 'ZV' else None
    return d
def prepinace(n):                                                               # Unreal čísluje případy přepínače po sobě, mezera je chyba
    if isinstance(n, list):
        if n[1:3] == ['switch', 'int']:
            c = [int(x[1][1:]) for x in n[4:] if x[1] != ':Default']; assert c == list(range(c[0], c[0] + len(c))) and c[0] in (0, 1), ('přepínač s mezerou', c)
        for x in n: prepinace(x)
for t_ in (L.BOJOVNIK, L.SOUPER, L.HRAC, L.REZIM, L.ZAVER, L.OBRAZ, L.CASTICE, L.ANIMACE):
    for n_ in Z.rozber(L.hotovo(t_)): prepinace(n_)
def jmena(texty, promenne):                                                     # Unreal nerozlišuje velikost písmen: místní jména se nesmí krýt s proměnnými třídy ani navzájem
    tr = {x.split()[0].lower() for q in promenne for x in q.replace('\n', '|').split('|') if x.split()}
    for n in Z.rozber(L.hotovo(texty)):
        if isinstance(n, list) and n[1] == 'fn':
            m = [x[1].lower() for h in n[3:] if isinstance(h, list) and h[1] in ('params', 'returns', 'locals') for x in h[2:]]
            assert len(m) == len(set(m)) and not set(m) & tr, ('jméno se kryje', n[2], [x for x in m if m.count(x) > 1 or x in tr])
for t_, q_ in ((L.BOJOVNIK, [L.BOJOVNIK_PROMENNE]), (L.SOUPER, [L.BOJOVNIK_PROMENNE, L.SOUPER_PROMENNE]), (L.HRAC, [L.BOJOVNIK_PROMENNE, L.HRAC_PROMENNE]), (L.REZIM, [L.REZIM_PROMENNE]), (L.ZAVER, [L.ZAVER_PROMENNE]), (L.OBRAZ, [L.OBRAZ_PROMENNE]), (L.CASTICE, [L.CASTICE_PROMENNE])):
    jmena(t_, q_)
BOJ, SOU, HRA, REZ, ZAV = nacti(L.BOJOVNIK), nacti(L.SOUPER), nacti(L.HRAC), nacti(L.REZIM), nacti(L.ZAVER)

class Objekt:
    def __init__(s, popis, trida): s.v = vychozi(popis); s.trida = [trida]; s.log = []; s.pos = V(0, 0, 0); s.yaw = 0.0; s.znicen = False; s.v['Kamera'] = 'kamera'
    def volej(s, jm, *a, od=None):
        if jm == 'Castice' or jm in BEZ: return
        i = next(i for i in range((len(s.trida) if od is None else od) - 1, -1, -1) if jm in s.trida[i]); pr, loc, telo = s.trida[i][jm]
        if len(a) != len(pr): raise TypeError(f'{jm}: {len(a)} vstupů místo {len(pr)}')
        if jm == 'Udalost' and od is None: s.log.append((round(CAS[0], 2), a[0]))
        r = Ram(s, dict(zip(pr, a)), dict(loc), i)
        try: r.telo(telo)
        except Navrat as n: return n.args[0]
class Boj(Objekt):
    def __init__(s, souper, x, yaw):
        s.znicen = False; s.v = vychozi(L.BOJOVNIK_PROMENNE); s.v.update(Mec='mec', Mesh='mesh', CapsuleComponent='kapsle', CharacterMovement=s, PlnyVous='PlnyVous', **{'D_' + d: d for d in L.DILY}); s.tv = {}; s.pos = V(x, 0, 95); s.vel = V(0, 0, 0); s.vstup = V(0, 0, 0); s.yaw = yaw; s.maxv = 210; s.dil = 1.0; s.mont = None; s.jm = 'soupeř' if souper else 'hráč'; s.log = []; s.svet = None
        s.v['JeHrac'] = not souper; s.trida = [BOJ]
        if souper: s.v.update(vychozi(L.SOUPER_PROMENNE)); s.trida.append(SOU)
        else: s.v.update(vychozi(L.HRAC_PROMENNE)); s.trida.append({'Udalost': HRA['Udalost'], 'Zastav': HRA['Zastav'], 'Ohlas': HRA['Ohlas'], 'Ozij': HRA['Ozij'], 'PrepniOci': HRA['PrepniOci'], 'Ovladani': HRA['Ovladani'], 'SmerPacky': HRA['SmerPacky'], 'VolbaSmeru': HRA['VolbaSmeru'], 'PotvrdSmer': HRA['PotvrdSmer']})
    vpred = lambda s: V(math.cos(math.radians(s.yaw)), math.sin(math.radians(s.yaw)), 0)
    vpravo = lambda s: V(-math.sin(math.radians(s.yaw)), math.cos(math.radians(s.yaw)), 0)
    def posun(s, d):
        s.pos = s.pos + d; o = s.v.get('Cil'); r = np.linalg.norm(s.pos[:2])
        if r > 1000: s.pos[:2] *= 1000 / r
        if o is not None and o.v['Stav'] < 10:
            m = s.pos - o.pos; m[2] = 0; n = np.linalg.norm(m)
            if n < 92: s.pos = s.pos + m / max(n, 1e-6) * (92 - n)
    def krok(s, dt):
        dt *= s.dil; s.vstup = V(0, 0, 0); s.volej('ReceiveTick', dt)
        if s.mont:
            k = s.mont; t0 = k['t']; k['t'] += dt * k['r']; K = KOREN.get(k['k'])
            if K is not None and k['kam'] == 'DefaultSlot':
                g = lambda t: K[min(len(K) - 1, max(0, int(t * 30)))]; d = g(k['t']) - g(t0); s.posun(s.vpred() * d[1] - s.vpravo() * d[0])
            if k['t'] > POHYBY[k['k']]['n'] / 30: s.mont = None
        c = s.vstup / max(1, np.linalg.norm(s.vstup)) * s.maxv; r = c - s.vel; m = (800 if np.any(c) else 650 + 6 * np.linalg.norm(s.vel)) * dt; n = np.linalg.norm(r); s.vel = c if n <= m else s.vel + r / n * m; s.posun(s.vel * dt)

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
    def cizi(s, h):                                                              # `/Game/Klani/Souboj/BP_Hrac.Konec` -> Konec
        return h.strip('`').split('.')[1] if h.startswith('`/Game/Klani/Souboj/') and '.' in h else None
    def e(s, n):
        if isinstance(n, str): return None if n == '_' else s.atom(n)
        t = n[1:]; h = t[0]; a = t[1:]; e = s.e
        if isinstance(h, list) or h[0] in '-0123456789' and len(t) == 3 and h != '-': return V(*[e(x) for x in t])
        if h == '=': assert a[0] in s.ja.v, a[0]; s.ja.v[a[0]] = e(a[1]); return
        if h == 'cast': return e(a[1])
        if h == 'for': return
        if s.cizi(h): o = e(a[0]); c = s.cizi(h); return 'mesh' if c == 'Mesh' else vyraz(o, c) if c in getattr(o, 'v', {}) else o.volej(c, *map(e, a[1:]))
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
        if h == 'ok': x = e(a[0]); return x is not None and not getattr(x, 'znicen', False)
        if h == 'and': return all([e(x) for x in a])
        if h == 'or': return any([e(x) for x in a])
        if h == 'not': return not e(a[0])
        if h == 'struct': return Rot(yaw=float(a[a.index(':Yaw') + 1]) if ':Yaw' in a else 0)
        if h == '|SpawnActorFromClass':
            t = a[a.index(':Class') + 1]
            if 'BP_Zaver' in t: s_ = Objekt(L.ZAVER_PROMENNE, ZAV); SVET['zaver'] = s_; return s_
            if 'BP_Souper' in t: return Boj(True, 330, 180)
            return None
        if h in '+-*/<><=>===!=mod' and h[0] in '+-*/<>=!m' and not h.startswith('!Z') and h in ('+', '-', '*', '/', '<', '>', '<=', '>=', '==', '!=', 'mod'):
            x = [e(q) for q in a]; r = x[0]
            for y in x[1:]:
                if h == '/' and isinstance(r, int) and isinstance(y, int): r = r // y
                else: r = {'+': lambda: r + y, '-': lambda: r - y, '*': lambda: r * y, '/': lambda: r / y if y else 0, '<': lambda: r < y, '>': lambda: r > y, '<=': lambda: r <= y, '>=': lambda: r >= y, '==': lambda: r == y, '!=': lambda: r != y, 'mod': lambda: r % y}[h]()
            return r
        if h == '.yaw': return e(a[0]).yaw
        if h in ('.x', '.y', '.z'): return float(e(a[0])['.x.y.z'.split('.').index(h[1:]) - 1])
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
                 'Conv_IntToDouble': float, 'Dot_VectorVector': lambda a, b: float(np.dot(a, b)), 'FTrunc': int, 'Max': max, 'Min': min, 'VSize': np.linalg.norm, 'Normal': lambda v: v / max(1e-6, np.linalg.norm(v)), 'MakeVector': V, 'MakeRotator': lambda r, pi, y: Rot(pi, y), 'FindLookAtRotation': lambda a, b: Rot(yaw=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))), 'NormalizedDeltaRotator': lambda a, b: Rot(yaw=uhel(a.yaw - b.yaw)),
                 'ComposeRotators': lambda a, b: Rot(a.pitch + b.pitch, a.yaw + b.yaw), 'FInterpTo': lambda c, t, dt, v: c + (t - c) * min(1, max(0, dt * v)), 'Lerp': lambda a, b, k: a + (b - a) * k, 'VLerp': lambda a, b, k: a + (b - a) * k, 'RLerp': lambda a, b, k, _: Rot(a.pitch + (b.pitch - a.pitch) * k, a.yaw + uhel(b.yaw - a.yaw) * k), 'MakeColor': lambda *a: a, 'Exp': math.exp, 'RotateAngleAxis': lambda v, u, osa: V(v[0] * math.cos(math.radians(u)) - v[1] * math.sin(math.radians(u)), v[0] * math.sin(math.radians(u)) + v[1] * math.cos(math.radians(u)), v[2]), 'MakeRotFromX': lambda v: Rot(yaw=math.degrees(math.atan2(v[1], v[0]))), 'Sin': math.sin, 'Cos': math.cos,
                 'RInterpTo': lambda a, b, dt, v: Rot(yaw=a.yaw + uhel(b.yaw - a.yaw) * min(1, dt * v))}
            return F[f](*p)
        if h == 'Actor.SetActorScale3D': return
        if h in ('Actor.K2_SetActorLocationAndRotation', 'self.K2_SetActorLocationAndRotation'): o = p[0] if p else J; o.pos = np.array(j['NewLocation'], float); o.yaw = j['NewRotation'].yaw; return
        if h == 'Actor.K2_SetActorRotation': p[0].yaw = j['NewRotation'].yaw; return
        if h in ('self.K2_DestroyActor', 'Actor.K2_DestroyActor'): (p[0] if p else J).znicen = True; return
        if h == 'GameplayStatics.GetWorldDeltaSeconds': return 1 / 60
        if h == 'GameplayStatics.GetPlayerPawn': return SVET['hrac']
        if h == 'GameplayStatics.GetPlayerController': return 'ovladani'
        if h == 'PlayerController.IsInputKeyDown': return False
        if h == 'PlayerController.GetInputAnalogKeyState': return VSTUP.get(p[1], 0.0)
        if h == 'PlayerController.GetInputMouseDelta': return VSTUP.get('mys', (0.0, 0.0))
        if h == 'PlayerController.SetViewTargetWithBlend': SVET['pohled'] = j['NewViewTarget']; return
        if h == 'SceneComponent.GetSocketLocation': x = SVET.get('zaver') and SVET['zaver'].v['Obet']; return x.pos.copy() if x else V(-330, 0, 165)
        if h == 'SceneComponent.K2_GetComponentLocation': return J.pos + V(0, 0, 30)
        if h == 'SceneComponent.K2_GetComponentRotation': return Rot(10, J.yaw)
        if h == 'SceneComponent.K2_SetWorldLocationAndRotation': J.mec = j['NewLocation']; return
        if h == 'SkeletalMeshComponent.SetMorphTarget': assert p[0] == ('D_Head_2'[2:] if ' Head_2 ' in J.v['Vystroj'] else 'Head') and -.001 <= j['Value'] <= 1.3, (p, j); J.tv[j['MorphTargetName']] = j['Value']; return
        if h == 'MaterialInstanceDynamic.SetVectorParameterValue': J.tv[j['ParameterName']] = j['Value']; return
        if h.startswith(('MeshComponent.', 'StaticMeshComponent.', 'SceneComponent.', 'SkinnedMeshComponent.', 'PrimitiveComponent.', 'MaterialInstanceDynamic.', 'CameraComponent.')): return
        if h == 'KismetMaterialLibrary.CreateDynamicMaterialInstance': return 'material'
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
        if h in ('CharacterMovementComponent.DisableMovement', 'CharacterMovementComponent.SetMovementMode', 'PrimitiveComponent.SetCollisionEnabled'): return
        if h == 'GameplayStatics.SetGlobalTimeDilation': DIL[0] = j['TimeDilation']; return
        if h in ('KismetSystemLibrary.GetConsoleVariableIntValue', 'KismetSystemLibrary.ExecuteConsoleCommand', 'GameplayStatics.GetAllActorsWithTag', 'GameplayStatics.PlaySound2D'): return 0
        if h == 'GameplayStatics.DoesSaveGameExist': return 'ulozeno' in SVET
        if h == 'GameplayStatics.LoadGameFromSlot': return SVET['ulozeno']
        if h == 'GameplayStatics.CreateSaveGameObject': return Objekt(L.ULOZENI_PROMENNE, {})
        if h == 'GameplayStatics.SaveGameToSlot': SVET['ulozeno'] = j['SaveGameObject']; return True
        if h == 'KismetStringLibrary.Len': return len(p[0])
        if h == 'KismetStringLibrary.GetSubstring': assert 0 <= p[1] < len(p[0]); return p[0][p[1]:p[1] + p[2]]
        if h == 'KismetStringLibrary.FindSubstring': return p[0].find(p[1])
        if h == 'KismetStringLibrary.Replace': return p[0].replace(p[1], p[2])
        if h == 'KismetStringLibrary.Contains': return p[1] in p[0]
        if h == 'GameplayStatics.GetRealTimeSeconds': return REAL[0]
        raise KeyError(h)
# (set `X` obj hodnota) se zápisem do součásti motoru
_e = Ram.e
def _set(s, n):
    if isinstance(n, list) and n[1] == 'set':
        c = s.cizi(n[2])
        if c: o = _e(s, n[3]); assert c in o.v, c; o.v[c] = _e(s, n[4]); return
        if 'CustomTimeDilation' in n[2]: s.ja.dil = _e(s, n[4]); assert 0 < s.ja.dil <= 1; return
        if 'MaxWalkSpeed' in n[2]: s.ja.maxv = _e(s, n[4])
        else: assert 'SpringArm' in n[2], n[2]
        return
    return _e(s, n)
Ram.e = _set

def zapas(i, hraj, cas=40, seed=1, x=165, tv=None):
    random.seed(seed); CAS[0] = 10.0; h, o = Boj(False, -x, 0), Boj(True, x, 180); h.v['Cil'], o.v['Cil'] = o, h
    for pole, v in L.vlastnosti(L.SOUPERI[i]).items():
        assert pole in o.v, pole; assert type(v) is type(o.v[pole]), (pole, v); o.v[pole] = v
    if tv is not None: o.volej('Ztizit', tv); h.v.update(Okno=.34 - .13 * tv, KrytCena=1 + .8 * tv)
    h.v['Vystroj'] = L.HRAC_VYSTROJ; h.v.update(L.HRAC_TVAR); h.volej('Oblec'); o.volej('Oblec'); SVET.clear(); SVET['hrac'] = h
    for b in (h, o): b.v['Zivot'] = b.v['ZivotMax']
    stav = {}; vz = []
    while CAS[0] < 10 + cas and h.v['Stav'] < 10 and o.v['Stav'] < 10:
        dt = 1 / 60; CAS[0] += dt; REAL[0] += dt; hraj(h, o, stav); h.krok(dt); o.krok(dt); vz.append((float(np.linalg.norm(h.pos - o.pos)), h.v['Stav'], o.v['Stav']))
    return h, o, vz

def bot(h, o, s):
    d = np.linalg.norm(h.pos - o.pos); v = h.v
    if CAS[0] > s.get('dal', 0):
        s['dal'] = CAS[0] + random.uniform(.25, .9); s['chce'] = random.choice(['blizko', 'dosah', 'dosah', 'dosah']); v['Smer'] = random.randint(0, 3)
        if d < 150 and random.random() < .5: h.volej('Odstrc', random.random() < .5)
        elif d < 240 and random.random() < .55: h.volej('Utok', random.randint(0, 3), False, .36, False)
    nebezpeci = o.v['Stav'] == 1 and o.v['Cas'] > o.v['Naprah'] - .25
    if nebezpeci != s.get('k') and (not nebezpeci or random.random() < .12): h.volej('Kryt', bool(nebezpeci)); s['k'] = nebezpeci
    v['Vpred'] = max(-1, min(1, (d - (100 if s['chce'] == 'blizko' else 185)) / 40))
def sermir(h, o, s):
    """hráč, který ví, co dělá: většinu ran kryje, někdy až na poslední chvíli, šetří výdrž a útočí po krytu nebo do otevřeného střehu"""
    d = np.linalg.norm(h.pos - o.pos); v = h.v; n = o.v['Stav'] in (1, 2)
    if n and not s.get('n'): s['plan'] = random.choices(['drz', 'presne', 'nic'], (.6, .17, .23))[0]; s['od'] = CAS[0] + random.uniform(.18, .32)
    if not n and s.get('n') is not False and v['ChceKryt']: h.volej('Kryt', False)
    s['n'] = n
    if n and not v['ChceKryt']:
        if s['plan'] == 'drz' and CAS[0] > s['od'] or s['plan'] == 'presne' and o.volej('Zbyva') < .2: h.volej('Kryt', True)
    if not n and v['Stav'] == 0 and CAS[0] > s.get('dal', 0) and d < 225 and v['Vydrz'] > 30:
        ot = {0: 1, 1: 0}.get(o.v['Smer'], -1); h.volej('Utok', random.choice([z for z in range(4) if z != ot]), random.random() < .2, .36, False); s['dal'] = CAS[0] + (random.uniform(.05, .5) if random.random() < .5 else random.uniform(.6, 1.5))
    v['Vpred'] = max(-1, min(1, (d - (260 if v['Vydrz'] < 25 else 185)) / 40))
def obtiznost(ob):
    """kolik zápasů (ZAPASU=12, KROK=3 jen každý třetí soupeř) vyhraje zkušený hráč proti každému soupeři na dané obtížnosti"""
    BEZ.update({'Vyraz'}); r = []; n = int(os.environ.get('ZAPASU', 4)); ud = {}
    for i in range(0, len(L.SOUPERI), int(os.environ.get('KROK', 1))):
        w = [0, 0]; t = 0
        for seed in range(n): h, o, vz = zapas(i, sermir, 120, 100 + seed, tv=L.OBTIZNOSTI[ob][1] + .02 * i); w[0] += o.v['Stav'] == 10; [ud.__setitem__((b.jm[0], e), ud.get((b.jm[0], e), 0) + 1) for b in (h, o) for _, e in b.log if e != 'krok']; w[1] += h.v['Stav'] == 10; t += len(vz) / 60
        r.append((w[0] / n, t / n))
    BEZ.clear(); print(f"{L.OBTIZNOSTI[ob][0]:8} výhry " + ' '.join(f'{a:4.0%}' for a, _ in r) + f' | průměr {np.mean([a for a, _ in r]):.0%}, délka ' + ' '.join(f'{b:.0f}' for _, b in r) + ' s', {a + ' ' + b: round(k / n / len(r), 1) for (a, b), k in sorted(ud.items(), key=lambda x: -x[1])[:22]} if 'KROK' in os.environ else '')
def turnaj(i):
    vys, ud, blizko, n, strk = [], {}, 0, 0, [0, 0]
    for seed in range(4):
        BEZ.update({'Vyraz'} if seed else ()) or (seed or BEZ.clear()); h, o, vz = zapas(i, bot, 60, seed); vys.append((h.v['Stav'] == 10, o.v['Stav'] == 10, len(vz) / 60)); blizko += sum(v[0] < 150 for v in vz); n += len(vz)
        for k, b in enumerate((o, h)): strk[k] += sum(e.startswith('strk') for _, e in b.log)
        for _, e in h.log + o.log: ud[e] = ud.get(e, 0) + 1
    return f"{L.SOUPERI[i]['jmeno']}: hráč vyhrál {sum(v[1] for v in vys)}, prohrál {sum(v[0] for v in vys)} z {len(vys)}, průměrně {np.mean([v[2] for v in vys]):.0f} s; na tělo {blizko/n:.0%} času; odstrčení hráčem {strk[0]}, soupeřem {strk[1]} " + str({k: v for k, v in sorted(ud.items(), key=lambda x: -x[1]) if k != 'krok'}), VAROVANI


def tlacenice():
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

def tvare():
    # 5) výraz obličeje: v klidu mrká, při ráně zatne zuby, po zásahu bolest, ke konci krev
    STAV = {}
    def vyrazy(h, o, s):
        o.trida = [BOJ]; t = CAS[0] - 10; h.v['Vpred'] = 1.0 if np.linalg.norm(h.pos - o.pos) > 190 else 0.0; s.setdefault('mrk', 0); s['mrk'] += h.tv.get('eyeBlinkLeft', 0) > .5 and s.get('drive', 0) <= .5; s['drive'] = h.tv.get('eyeBlinkLeft', 0)
        if t > 9 and not s.get('u'): s['u'] = 1; h.volej('Utok', 0, True, .36, False)
        if h.v['Stav'] in (2, 3): s['zuby'] = max(s.get('zuby', 0), h.tv['mouthLowerDownLeft'])
        if o.v['Stav'] == 6: s['bol'] = max(s.get('bol', 0), o.tv['browInnerUp']); s['celist'] = max(s.get('celist', 0), o.tv['jawOpen'])
        STAV.update(s)
    h, o, vz = zapas(1, vyrazy, 14); assert 1 <= STAV['mrk'] <= 7 and STAV['zuby'] > .3 and STAV['bol'] > .5 and STAV['celist'] > .2 and o.tv['Miry'][2] > .02 and h.tv['Miry'][2] == 0, (STAV, o.tv.get('Miry'))
    print(f"výraz: mrknutí za 14 s {STAV['mrk']}, zuby při ráně {STAV['zuby']:.2f}, bolest {STAV['bol']:.2f}, krev soupeře {o.tv['Miry'][2]:.2f}")
    jm = ['Head_EyeBlink_L', 'Head_EyeBlink_R', 'JawOpen', 'browInnerUp', 'browDownLeft']; sr = L.srovnej_tvary(jm); assert sr['eyeBlinkLeft'] == jm[0] and sr['eyeBlinkRight'] == jm[1] and sr['jawOpen'] == 'JawOpen' and sr['browDownRight'] is None, sr

def _kosti(jm, snimek):
    """polohy kostí a meč v daném snímku pohybu (osy postavy: x vlevo, y dopředu, z nahoru)"""
    import csv
    d = _kosti.data = getattr(_kosti, 'data', None) or json.load(open(D + '/../Content/Python/pohyby.json')); p = d['pohyby'][jm]; o = {r[0]: r[1] for r in csv.reader(open(D + '/klid.csv'))}; n = p['n']; i = min(n - 1, max(0, int(round(snimek))))
    q = np.frombuffer(base64.b64decode(p['q']), '<i2').reshape(n, -1, 4)[i] / 32767; Q = {int(j): v for j, v in p['stoji'].items()}; Q.update(zip(p['hybe'], q)); pan = np.frombuffer(base64.b64decode(p['panev']), '<i2').reshape(n, 3)[i] / 100; R, P = {'root': np.eye(3)}, {'root': np.zeros(3)}
    for j, b in enumerate(d['kosti']):
        x, y, z, w = np.array(Q[j]) / np.linalg.norm(Q[j]); m = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]]); a = o[b]; R[b] = R[a] @ m; P[b] = P[a] + R[a] @ (pan if b == 'pelvis' else np.array(d['mista'][b]))
    a, b_, c = np.radians([-7.39, -175.126, -5.008]); sp, cp, sy, cy, sr, cr = math.sin(a), math.cos(a), math.sin(b_), math.cos(b_), math.sin(c), math.cos(c)       # meč v ruce: viz L.MEC
    return P, P['hand_r'] + R['hand_r'] @ np.array([-12.079, 1.565, -2.388]), R['hand_r'] @ np.array([-(cr*sp*cy + sr*sy), cy*sr - cr*sp*sy, cr*cp])

def kryty():
    # 7) kryt jde do rány: při dopadu se čepele obou potkají, ať hráč kryje od začátku, nebo zmáčkne kryt na poslední chvíli
    ven = []
    for dokonale in (False, True):
        for vzdal in (165, 230):
            for smer in range(4):
                for tezky in (False, True):
                    z = {}
                    def h1(h, o, s):
                        o.trida = [BOJ]; h.v['Okno'] = .34                       # tolik má hráč ve hře (souboj.hodnoty)
                        if CAS[0] < 10.6 and not s.get('u'):
                            if not dokonale and not s.get('k'): s['k'] = 1; h.volej('Kryt', True)
                            if CAS[0] > 10.4: s['u'] = 1; o.volej('Utok', smer, tezky, .7, False)
                        if dokonale and s.get('u') and not s.get('k') and o.volej('Zbyva') < .22: s['k'] = 1; h.volej('Kryt', True)
                        if o.v['Stav'] == 2 and h.mont and o.mont: z.update(u=dict(o.mont), k=dict(h.mont))
                        if o.v['Stav'] in (3, 5) and 'd' not in z: z.update(d=float(np.linalg.norm(h.pos - o.pos)), po=h.mont and h.mont['k'], log=[e for _, e in h.log])
                    h, o, vz = zapas(0, h1, 2.6, 1, vzdal / 2); jm = 'RLUD'[smer]; assert z.get('po') == ('vykryt_' if dokonale else 'parada_') + jm and ('dokonaly' if dokonale else 'kryt') in z['log'], (smer, tezky, dokonale, z)
                    assert z['k']['k'] == 'parada_' + jm, z; kus = 30 / 60 * L.TEMPO; tu, tk = z['u']['t'] * 30 + kus * z['u']['r'], z['k']['t'] * 30 + kus * z['k']['r']; m = 99
                    for zpet in (0, .25, .5, .75, 1):                                  # čepele se mezi dvěma snímky hry minou nebo protnou, počítá se nejbližší chvíle
                        _, mo, ms = _kosti(z['u']['k'], tu - zpet * kus * z['u']['r']); _, ko, ks = _kosti(z['k']['k'], tk - zpet * kus * z['k']['r']); f = lambda v, d: np.array([-v[0], d - v[1], v[2]])
                        A = f(mo, z['d']) + np.linspace(7, 101, 95)[:, None] * f(ms, 0); B = ko + np.linspace(7, 101, 95)[:, None] * ks; m = min(m, np.linalg.norm(A[:, None] - B[None], axis=2).min())
                    ven.append(m); assert m < 10 and abs(tk - 18) < 3 and 150 < z['d'] < 185, (jm, tezky, dokonale, vzdal, m, tk, tu, z)
    print(f'kryt: {len(ven)} ran, čepele se při dopadu minou průměrně o {np.mean(ven):.1f} cm, nejvíc o {max(ven):.1f} cm')
    # navazující rána (nav_*) musí dopadnout stejně jako ta ze střehu, jinak by ji kryt minul
    odch = max(float(np.linalg.norm(a[1] + t * a[2] - b[1] - t * b[2])) for z in 'RLUD' for b in [_kosti('sek_' + z, 43)] for p in 'RLUD' for a in [_kosti(f'nav_{p}_{z}', 43)] for t in (20, 60, 100)); assert odch < 5, odch
    def h3(h, o, s):
        o.trida = [BOJ]; o.v['Zivot'] = 100.0
        for n, (kdy, sm) in enumerate(((10.2, 0), (11.0, 1), (11.95, 1))):
            if CAS[0] > kdy and s.get('n', 0) == n: s['n'] = n + 1; h.volej('Utok', sm, False, .36, False)
        if h.mont and h.v['Stav'] in (1, 2): s.setdefault('k', []).append(h.mont['k'])
        if CAS[0] > 14.2 and not s.get('konec'): s['konec'] = 1; assert list(dict.fromkeys(s['k'])) == ['sek_R', 'nav_R_L', 'nav_L_L'], list(dict.fromkeys(s['k'])); h.v['Smer'] = 2; h.v['PoRane'] = -9.0
        if s.get('konec') and h.mont and h.mont['k'] == 'zm_L_U': s['zm'] = 1
        if CAS[0] > 14.7: assert s.get('zm'), h.mont
    zapas(0, h3, 5, 1, 90); print(f'navazující rány: dopad se od rány ze střehu liší nejvýš o {odch:.1f} cm, změna střehu se přehraje')
    # soupeř ránu stáhne: meč se vrátí do vyčkávání
    def h2(h, o, s):
        o.trida = [BOJ]
        if CAS[0] > 10.2 and not s.get('u'): s['u'] = 1; h.volej('Kryt', True); o.volej('Utok', 0, False, .5, False)
        if o.v['Stav'] == 1 and o.volej('Zbyva') < .22: o.volej('Kryt', True); o.volej('Kryt', False); s['stazeno'] = 1; assert h.v['ParadaS'] >= 0
        if s.get('stazeno') and o.v['Stav'] == 0: s['po'] = s.get('po', 0) + 1; assert s['po'] < 3 or h.v['ParadaS'] == -1 and h.mont is None
    zapas(0, h2, 2, 1, 90); print('kryt: po klamu se meč vrátí')
    # chůze: chodidlo na zemi při přehrání podle rychlosti nesmí klouzat
    for jm, kx, ky in (('chuze_vpred', 0, 132), ('chuze_vzad', 0, -104), ('chuze_vlevo', 64, 0), ('chuze_vpravo', -64, 0), ('beh', 0, 215)):
        assert abs(POHYBY[jm]['krok'] - abs(kx + ky)) < .1 and str(abs(kx + ky)) in L.ANIMACE, jm; K = [_kosti(jm, i)[0] for i in range(0, 61, 2)]
        for s in 'lr':
            b = np.array([k['ball_' + s] for k in K]) + np.outer(np.arange(31) / 30, [kx, ky, 0]); d = np.linalg.norm(np.diff(b, axis=0)[:, :2], axis=1)[(b[1:, 2] < 2.6) & (b[:-1, 2] < 2.6)]; assert len(d) > 6 and d.max() < .5, (jm, s, d)
    print('chůze: chodidla na zemi stojí')

def smery():
    # 6) volba směru: rovnou zdola nahoru, i křivým tahem myší nebo palcem po straně páčky; strany musí jít zvolit pořád
    h = Boj(False, -165, 0); h.v['Cil'] = Boj(True, 165, 180); jm_ = 'RLUD'
    def tah(od, kroky, dt=1 / 60):
        h.v.update(Smer=jm_.index(od), Kandidat=-1, MysX=0.0, MysY=0.0); cesta = od
        for k in kroky:
            VSTUP.clear(); VSTUP.update(k); REAL[0] += dt; CAS[0] += dt; h.volej('Ovladani', dt); c = jm_[h.v['Smer']]; cesta += c if c != cesta[-1] else ''
        VSTUP.clear(); return cesta
    def mys(dx, dy, oblouk, n=10): return [dict(mys=(dx / n + oblouk * math.cos(math.pi * (i + .5) / n), dy / n + abs(oblouk) * 0)) for i in range(n)]
    def packa(a, b, strana, n=9): return [dict(Gamepad_RightX=strana * math.sin(math.pi * i / n), Gamepad_RightY=(a + (b - a) * i / n)) for i in range(n + 1)] + [dict(Gamepad_RightX=0.0, Gamepad_RightY=float(b))] * 8
    r = {}
    for ob in (-.8, -.5, 0, .5, .8): r[f'myš nahoru {ob}'] = tah('D', mys(0, 8, ob)); r[f'myš dolů {ob}'] = tah('U', mys(0, -8, ob))
    for st in (-.9, -.6, 0, .6, .9): r[f'páčka nahoru {st}'] = tah('D', packa(-1, 1, st)); r[f'páčka dolů {st}'] = tah('U', packa(1, -1, st))
    assert all(c == ('DU' if 'nahoru' in k else 'UD') for k, c in r.items()), r
    for od in 'RLUD':
        for i, (x, y) in enumerate(((1, 0), (-1, 0), (0, 1), (0, -1))):
            for n, kr in (('myš', mys(x * 7, y * 7, 0)), ('páčka', [dict(Gamepad_RightX=float(x), Gamepad_RightY=float(y))] * 8)): c = tah(od, kr); assert c[-1] == jm_[i] and len(c) <= 2, (n, od, jm_[i], c)
    # skutečný palec: pomalý i rychlý tah po obvodu, který nekončí přesně na ose (o = odchylka ve stupních), po něm puštění páčky
    def obvod(a, b, doba, dt):
        n = max(2, round(doba / dt)); r = [(math.radians(a + (b - a) * i / n), 1.0) for i in range(n + 1)] + [(math.radians(b), m) for m in [1.0] * round(.25 / dt) + [.6, .2, -.3, -.15, 0]]
        return [dict(Gamepad_RightX=m * math.cos(u), Gamepad_RightY=m * math.sin(u)) for u, m in r]
    chyby = []
    for dt in (1 / 30, 1 / 82, 1 / 165):
        for doba in (.05, .12, .25, .5, 1):
            for o in (-45, -25, 0, 25, 45):
                for strana in (1, -1):
                    for od, a, cil in (('D', -90, 'U'), ('U', 90, 'D')):
                        c = tah(od, obvod(a, a + strana * 180 + o, doba, dt), dt)
                        if c[-1] != cil: chyby.append((round(1 / dt), doba, o, strana, od, c))
    assert not chyby, (len(chyby), chyby[:8])
    print('směr: zdola nahoru i shora dolů rovnou, všechny ostatní přechody fungují'); BEZ.clear()

def zakonceni(*q):
    # 3) zakončení: poslední rána -> scéna -> vítězství -> další kolo; jednou vyhraje hráč, jednou soupeř, a každý druh rány
    def scena(smer, vyhra, preskoc=False):
        def bij(h, o, s):
            a, b = (h, o) if vyhra else (o, h); o.trida = [BOJ]; b.v['Zivot'] = 1.0
            a.v['Vpred'] = 1.0
            if a.v['Stav'] == 0 and np.linalg.norm(h.pos - o.pos) < 200: a.volej('Utok', smer, False, .36, False)
        h, o, vz = zapas(2, bij, 12, 3); a, b = (h, o) if vyhra else (o, h); assert a.v['VZaveru'] and b.v['VZaveru'] and a.v['Stav'] == 11 and b.v['Stav'] == 10, (a.v['Stav'], b.v['Stav'])
        rez = Objekt(L.REZIM_PROMENNE, REZ); rez.v.update(Hrac=h, Souper=o); real0, kam, t_konec, mala, dopad = REAL[0], [], None, 1, None
        for _ in range(1200):
            r = 1 / 60; REAL[0] += r; dt = r * DIL[0]; CAS[0] += dt; mala = min(mala, DIL[0]); rez.volej('ReceiveTick', dt); zv = SVET.get('zaver')
            for x in (h, o): x.volej('Krok', dt)
            if preskoc: h.v['Preskoc'] = True
            if zv:
                zv.volej('ReceiveTick', dt)
                if zv.v['Faze']: kam.append((zv.pos.copy(), zv.v['KF']))
                if dopad is None and zv.v['DopadV'] >= 0: dopad = float(np.linalg.norm((a.pos - b.pos)[:2]))
            if h.v['Konec'] and t_konec is None: t_konec = REAL[0] - real0
            if t_konec and REAL[0] - real0 > t_konec + 1: break
        assert t_konec and SVET['pohled'] is SVET['zaver'] and b.v['MecPusten'] and abs(b.mec[2] - 3) < .01, 'scéna nedoběhla'
        r_ = [float(np.hypot(*k[0][:2])) for k in kam]; z_ = [float(k[0][2]) for k in kam]; d_ = [float(np.linalg.norm((k[0] - b.pos)[:2])) for k in kam]
        assert max(r_) < 1045 and min(d_) > 90, 'kamera mimo arénu nebo v těle'
        zv, kolo = rez.v['Zaver'], rez.v['Kolo']; rez.volej('DalsiKolo'); assert rez.v['Kolo'] == kolo + vyhra and o.znicen and rez.v['Souper'] is h.v['Cil'] is not o and h.v['Zivot'] == h.v['ZivotMax']; assert h.v['Stav'] == 0 and not h.v['VZaveru'] and not h.v['Konec'] and DIL[0] == 1 and SVET['pohled'] is h and zv.znicen
        return f"{'RLUD'[smer]} {'vyhrál hráč' if vyhra else 'vyhrál soupeř'}{', přeskočeno' if preskoc else ''}: konec za {t_konec:.1f} s, při dopadu {dopad:.0f} cm od sebe, nejpomalejší čas {mala:.2f}, kamera výška {min(z_):.0f}-{max(z_):.0f}, od oběti {min(d_):.0f}-{max(d_):.0f} cm"
    print('zakončení', scena(*q))

def pravidla():
    # 4) celý turnaj skutečnými pravidly kola: každý soupeř dostane své vlastnosti a výstroj z existujících dílů, druhé kolečko je tužší
    h = Boj(False, -330, 0); h.v['Vystroj'] = L.HRAC_VYSTROJ; SVET.clear(); SVET['hrac'] = h; rez = Objekt(L.REZIM_PROMENNE, REZ); BEZ.add('Ztizit'); rez.volej('Postav'); jm = []
    for kolo in range(len(L.SOUPERI) + 1):
        o, p = rez.v['Souper'], L.SOUPERI[kolo % len(L.SOUPERI)]; v = L.vlastnosti(p); tuzsi = 1.2 if kolo >= len(L.SOUPERI) else 1
        assert rez.v['Kolo'] == kolo and o.v['Cil'] is h and h.v['Cil'] is o and abs(o.v['ZivotMax'] - v.pop('ZivotMax') * tuzsi) < .01 and o.v['Zivot'] == o.v['ZivotMax'], p['jmeno']
        for k, x in v.items(): assert o.v[k] == x and type(o.v[k]) is type(x), (p['jmeno'], k, o.v[k], x)
        assert set(v['Vystroj'].split()) <= set(L.DILY) and set(v['Smery']) <= set('ULRD') and ('Head ' in v['Vystroj']) != ('Head_2 ' in v['Vystroj']), v['Vystroj']
        SVET.pop('zaver', None); rez.volej('Portret', kolo % 2, 25.0); assert SVET['pohled'] is SVET['zaver']; jm.append(o.v['Jmeno']); rez.volej('DalsiKolo')
    print('turnaj:', ', '.join(jm)); BEZ.clear()
    # úrovně: obtížnost a každá další úroveň soupeře jen ztěžuje, postup se uloží a načte, za odemčené úrovně se nedá přeskočit, zkouška ho nepřepíše
    SVET.clear(); SVET['hrac'] = h; rez = Objekt(L.REZIM_PROMENNE, REZ); rez.volej('ReceiveBeginPlay'); tab = []; tv0 = -1
    for ob in range(len(L.OBTIZNOSTI)):
        for kolo in (0, 9, 10, 29):
            rez.v.update(Obtiznost=ob, Kolo=kolo); tv = rez.volej('Tvrdost'); assert tv > tv0 or kolo == 0; tv0 = tv; rez.volej('Znovu'); o = rez.v['Souper']; a = L.vlastnosti(L.SOUPERI[kolo % 10]); assert o.v['SancKryt'] >= a['SancKryt'] - 1e-9 and o.v['NaprahAI'] >= .4 and .1 <= h.v['Okno'] <= .34; tab.append(f"{L.OBTIZNOSTI[ob][0]} {kolo + 1}: {tv:.2f}, život {o.v['ZivotMax']:.0f}, nápřah {o.v['NaprahAI']:.2f}, okno {h.v['Okno']:.2f}")
    rez.v.update(Obtiznost=1, Kolo=0, Nejvys=0); rez.volej('Znovu'); rez.volej('ZmenUroven', 1); assert rez.v['Kolo'] == 0
    rez.volej('DalsiKolo'); assert rez.v['Kolo'] == rez.v['Nejvys'] == 1; rez.volej('ZmenObtiznost'); rez.volej('ZmenUroven', -1); assert rez.v['Kolo'] == 0 and rez.v['Obtiznost'] == 2; rez.volej('ZmenUroven', -1); assert rez.v['Kolo'] == 0
    r2 = Objekt(L.REZIM_PROMENNE, REZ); r2.volej('ReceiveBeginPlay'); assert (r2.v['Kolo'], r2.v['Nejvys'], r2.v['Obtiznost']) == (0, 1, 2); h.v['Zkouska'] = True; r2.volej('DalsiKolo'); assert SVET['ulozeno'].v['Nejvys'] == 1 and SVET['ulozeno'].v['Kolo'] == 0
    h.v['Zivot'] = 50.0; r2.volej('ZmenObtiznost'); assert r2.v['Obtiznost'] == 2; print('úrovně:', '; '.join(tab))

ULOHY = [(zakonceni, q) for q in ((0, True), (1, False), (2, True), (3, True), (3, False), (0, True, True))] + [(tlacenice, ()), (tvare, ()), (smery, ()), (kryty, ()), (pravidla, ())] + [(turnaj, (i,)) for i in range(len(L.SOUPERI))] + [(obtiznost, (i,)) for i in range(len(L.OBTIZNOSTI))]
if len(sys.argv) > 1: ULOHY = [u for u in ULOHY if u[0].__name__ in sys.argv[1:]]                 # python3 zkouska_souboje.py obtiznost pravidla = jen vybrané části
def uloha(n):
    """jedna nezávislá část zkoušky; vrací vypsaný text, varování a dobu"""
    import io, contextlib, time
    f, arg = ULOHY[n]; VAROVANI.clear(); BEZ.clear(); DIL[0] = 1.0; SVET.clear(); t = time.time(); ven = io.StringIO()
    with contextlib.redirect_stdout(ven):
        v = f(*arg)
        if v: print(v[0])
    return ven.getvalue(), dict(v[1] if v else VAROVANI), time.time() - t

if __name__ == '__main__':
    from multiprocessing import Pool
    celkem = dict(VAROVANI); casy = []
    with Pool(4) as p:                                                          # nejdelší části napřed, výpis zůstává v pevném pořadí
        beh = [p.apply_async(uloha, (n,)) for n in sorted(range(len(ULOHY)), key=lambda n: ULOHY[n][0] is not turnaj)]
        poradi = sorted(range(len(ULOHY)), key=lambda n: ULOHY[n][0] is not turnaj); hotove = dict(zip(poradi, (b.get(600) for b in beh)))
    for n in range(len(ULOHY)):
        text, var, cas = hotove[n]; print(text, end=''); casy.append((round(cas), ULOHY[n][0].__name__))
        for k, m in var.items(): celkem[k] = celkem.get(k, 0) + m
    print('nejdelší části:', sorted(casy, reverse=True)[:4]); print('varování:', celkem or 'žádná')
