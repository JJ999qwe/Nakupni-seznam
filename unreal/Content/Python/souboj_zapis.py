"""Zkrácený zápis herní logiky -> zápis, kterému rozumí Unreal (Graph DSL).

    $Zivot            proměnná tohoto Blueprintu         (= Zivot 5)         její nastavení
    $Cil>Zivot        proměnná jiného bojovníka          (=> $Cil Zivot 5)   její nastavení
    %D                místní proměnná funkce             (% D 5)             její nastavení
    (!Kop)            vlastní funkce                     (!> $Cil Kop)       funkce jiného bojovníka
    (? kdyz a b)      výběr čísla podle podmínky         (klip sek S)        pohyb A_sek_R/L/U/D podle směru
    (ok X)            platný objekt                      NOW, VOLNY, ANIM    časté výrazy
"""
import re

B = "/Game/Klani/Souboj/BP_Bojovnik"
POHYBY = "/Game/Klani/Pohyby/A_"
TOK = re.compile(r'\s+|;[^\n]*|"(?:[^"\\]|\\.)*"|:?`(?:[^`\\]|\\.)*`|[()\[\]]|[^\s()\[\]"`;]+')
ZKRATKY = {
    "NOW": "(KismetSystemLibrary.GetGameTimeInSeconds)",
    "VOLNY": "(or (== $Stav 0) (and (== $Stav 4) (> $Cas 0.06)))",
    "ANIM": "(SkeletalMeshComponent.GetAnimInstance $Mesh)",
    "KDE": "(self.K2_GetActorLocation)",
}


def rozber(text):
    koren, zasobnik = [], []
    kde = koren
    for t in TOK.findall(text):
        if t.isspace():
            continue
        if t in "([":
            n = [t]
            kde.append(n)
            zasobnik.append(kde)
            kde = n
        elif t in ")]":
            kde = zasobnik.pop()
        else:
            kde.append(t)
    if zasobnik:
        raise ValueError("neuzavřená závorka: " + str(koren[-1])[:200])
    return koren


def atom(t):
    if t in ZKRATKY:
        return pis(rozber(ZKRATKY[t])[0])
    if t[0] == "%" and len(t) > 1:
        return f"(`local.{t[1:]}`)"
    if t[0] == "$":
        a, _, b = t[1:].partition(">")
        return f"(`{B}.{b}` (`self.{a}`))" if b else f"(`self.{a}`)"
    if t[0] == "#":                                     # #_c.Zivot = proměnná místního objektu _c
        a, _, b = t[1:].partition(".")
        return f"(`{B}.{b}` {a})"
    if t in (":type", ":default"):                       # popis parametrů a místních proměnných
        return t
    if re.match(r":[A-Za-z0-9]", t):
        return f":`{t[1:]}`"
    return t


def hlava(t):
    if t.startswith("K."):
        t = "KismetMathLibrary." + t[2:]
    if t[0] == "!" and len(t) > 1 and t != "!=":
        t = "self." + t[1:]
    if t[0] not in "`:-0123456789" and ("." in t[1:] or t[0] == "|" or t.startswith("/Game")) and not t.startswith((".x", ".y", ".z", ".p", ".r")):
        return f"`{t}`"
    return atom(t)


def pis(n):
    if isinstance(n, str):
        return "\n" + n + "\n" if n[0] == ";" else atom(n)
    zav, telo = n[0], n[1:]
    if zav == "[":
        return "[" + " ".join(pis(x) for x in telo) + "]"
    if not telo:
        return "()"
    h = telo[0]
    if isinstance(h, str):
        a = telo[1:]
        if h == "=":
            return f"(set `self.{a[0]}` {pis(a[1])})"
        if h == "=>":
            return f"(set `{B}.{a[1]}` {pis(a[0])} {pis(a[2])})"
        if h == "%":
            return f"(set `local.{a[0]}` {pis(a[1])})"
        if h == "!>":
            return f"(`{B}.{a[1]}` {' '.join(pis(x) for x in [a[0]] + a[2:])})"
        if h == "?":
            return f"(`KismetMathLibrary.SelectFloat` {pis(a[1])} {pis(a[2])} {pis(a[0])})"
        if h == "ok":
            return f"(`KismetSystemLibrary.IsValid` {pis(a[0])})"
        if h == "klip":
            smery = "RLU" if a[0] == "kryt" else "RLUD"
            return "(select int " + pis(a[1]) + "".join(f' :`{i}` "{POHYBY}{a[0]}_{s}.A_{a[0]}_{s}"' for i, s in enumerate(smery)) + ' :!type "AnimSequence Object Reference")'
        if h == "event" or h == "fn":
            return "(" + h + " `" + a[0].strip("`") + "` " + "\n  ".join(pis(x) for x in a[1:]) + ")"
        if h in ("if", "elif"):                                                  # další větve patří dovnitř té předchozí
            i = next((i for i, x in enumerate(a) if isinstance(x, list) and x[1:2] == ["elif"]), None)
            if i is not None and a[i+1:]:
                a = a[:i] + [a[i] + a[i+1:]]
        v = [pis(x) for x in a]
        m = re.match(r"`?((?:/Game/)?\w[\w/]*)\.\w+`?$", h)                     # volání s pojmenovanými vstupy: i cíl se píše jménem
        if m and v and not v[0].startswith((":", "(:")) and any(x.startswith(":`") for x in v[1:]) and not m.group(1).startswith(("K", "GameplayStatics", "self", "parent", "local")):
            v.insert(0, ":`self`")
        return "(" + " ".join([hlava(h)] + v) + ")"
    return "(" + " ".join(pis(x) for x in telo) + ")"


def preloz(text):
    return "\n\n".join(pis(n) for n in rozber(text))
