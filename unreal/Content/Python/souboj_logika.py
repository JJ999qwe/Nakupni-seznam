"""Herní logika souboje ve zkráceném zápisu (viz souboj_zapis.py). Pravidla odpovídají webové hře (hra/js/combat.js).

Směry: 0 zprava, 1 zleva, 2 shora, 3 bod. Stavy: 0 střeh, 1 nápřah, 2 rána, 3 dotažení, 4 návrat, 5 odraz, 6 zásah,
7 omráčení, 8 úskok, 9 kop nebo odstrčení (Uder: 0 kop, 1 rukou, 2 mečem), 10 smrt, 11 výhra.
"""
import re

import oblicej

TEMPO = 0.86                                                                     # rychlost obou bojovníků (1 = původní); celé tempo souboje se ladí jen tady
HUST = 2.0                                                                       # pohyby mají 60 snímků za vteřinu uložených jako 30, proto se pouštějí dvojnásobně rychle
# časy v nahraných pohybech (vteřiny): kdy z nápřahu vyrazí čepel, za jak dlouho dopadne, a kdy se v krytu čepele potkají
CISLA = {"@TEMPO@": TEMPO, "@HUST@": HUST, "@SEK@": 0.56, "@SILNY@": 1.095, "@DOPAD@": 0.19, "@STYK@": 0.3}

TYPY = {"<F>": '"Float (double-precision)"', "<I>": '"Integer"', "<B>": '"Boolean"', "<S>": '"String"', "<N>": '"Name"',
        "<BOJ>": '"/Game/Klani/Souboj/BP_Bojovnik Object Reference"', "<ANI>": '"AnimSequenceBase Object Reference"',
        "<ZV>": '"Array of SoundBase Object Reference"', "<SKM>": '"SkeletalMeshComponent Object Reference"'}

# díly zbroje z balíku Knight 2 (/Game/Knight2/Mesh/Parts/SK_*); kalhoty nese hlavní Mesh, ostatní díly se pohybují s ním
DILY = "Head Head_2 helmet hood mask Hend Hend_short gloves cloak hauberk hauberk_short boots shield_down shield_top strap_1 strap_2 belt_1 belt_2 belt_3 bag Milan_telo Milan_prilba".split()          # Milan_* = vlastní zbroj ze zbroj.py, nahrazuje celé tělo kromě hlavy
DILY_HLAVY = DILY[:5] + ["Milan_prilba"]                                                            # v pohledu z očí je hráč nevidí, stín ale vrhají
HRAC_TVAR = dict(Vousy=True, Strniste=.8, Jizva=1, Spina=.5, Vlasy=.85, PletJas=.86, PletSyt=.22)       # ostřílený chlap: krátké tmavé vousy a jizva přes obočí
HRAC_PUVODNI = " Head_2 helmet hood gloves hauberk_short cloak boots shield_down shield_top strap_1 strap_2 belt_1 belt_2 belt_3 bag "     # vzhled 3 z balíku bez masky, ať je vidět obličej
HRAC_VYSTROJ = " Head_2 Milan_telo Milan_prilba "                                  # milánská zbroj; HRAC_PUVODNI vrátí předchozí
HRAC_ZBROJ = dict(zip(("ZbrojSek", "ZbrojBod", "ZbrojTup", "Oddech"), (.47, .33, .18, .85)))     # pláty: víc chrání, ale výdrž se vrací o 15 % pomaleji

# Výrazy obličeje: tvar hlavy z balíku -> jak moc (0 až 1); * = levá i pravá strana. Jména odpovídají obvyklé sadě 52 tvarů (ARKit),
# souboj.py si je před zápisem srovná se skutečnými jmény v modelu a co chybí, vynechá.
TVARE = {
    "eyeBlink*": "$TvMrk", "eyeSquint*": "(+ (* 0.35 $TvMrac) (* 0.5 $TvBol))", "browDown*": "$TvMrac", "browInnerUp": "(* 0.8 $TvBol)",
    "noseSneer*": "(+ (* 0.55 $TvZuby) (* 0.35 $TvBol))", "cheekSquint*": "(* 0.4 (+ $TvZuby $TvBol))", "jawOpen": "$TvCelist", "mouthStretch*": "(* 0.5 (+ $TvZuby $TvBol))",
    "mouthUpperUp*": "(+ (* 0.5 $TvZuby) (* 0.25 $TvBol))", "mouthLowerDown*": "(+ (* 0.7 $TvZuby) (* 0.3 $TvBol))", "mouthFrown*": "(+ (* 0.25 $TvMrac) (* 0.5 $TvBol))",
    "eyeLookOutLeft": "(K.FMax 0.0 $PohX)", "eyeLookInRight": "(K.FMax 0.0 $PohX)", "eyeLookInLeft": "(K.FMax 0.0 (* -1.0 $PohX))", "eyeLookOutRight": "(K.FMax 0.0 (* -1.0 $PohX))",
    "eyeLookUp*": "(K.FMax 0.0 $PohY)", "eyeLookDown*": "(K.FMax 0.0 (* -1.0 $PohY))",
}
TVARE_JMENA = None                                                                # {jméno podle ARKit: jméno v modelu}, None = zkouška bez editoru


def tvary():
    return {j: v for k, v in TVARE.items() for j in ([k[:-1] + "Left", k[:-1] + "Right"] if k.endswith("*") else [k])}


def srovnej_tvary(jmena):
    """Najde k tvarům z TVARE skutečná jména v modelu: snese jinou velikost písmen, předponu i zkratky _L a _R."""
    klic = lambda s: re.sub(r"[^a-z]", "", re.sub(r"[_. ]l$", "left", re.sub(r"[_. ]r$", "right", s.lower())))
    mam = {klic(j): j for j in jmena}
    return {t: next((mam[k] for k in sorted(mam, key=len) if k.endswith(klic(t))), None) for t in tvary()}


BOJOVNIK_PROMENNE = """
Zivot F 100 | ZivotMax F 100 | Vydrz F 100 | Krvaceni F 0 | Stav I 0 | Cas F 0 | Smer I 0 | UtokSmer I 0
Naprah F 0.6 | Rana F 0.17 | Silny B 0 | Drzi B 0 | Nabiji B 0 | Riposta B 0 | RipostaDo F -9 | Mistr B 0 | OdrazDlouhy B 0
Kryje B 0 | ChceKryt B 0 | KrytOd F -9 | OkDokonaly B 1 | Okno F 0.2 | PosledniSila F -9 | Kombo S  | KomboCas F -9
Bafr I -1 | BafrCas F -9 | JeHrac B 0 | Dosah F 235 | SilaRany F 1 | ZbrojSek F 0.38 | ZbrojBod F 0.2 | ZbrojTup F 0.16
Vpred F 0 | Vpravo F 0 | Beh B 0 | Volne B 0 | KopHotov B 0 | KrokDraha F 0 | PadVpred B 0 | Jmeno S  | Titul S  | Tempo F 0
ParadaS I -1 | ParadaDo F -9 | BrzdaDo F -9 | Vykrok F 0
KrytCena F 1 | Oddech F 1
PoRane F -9 | PoRaneS I 0 | StrehS I 0 | StrehOd F -9 | RychV F 0 | RychS F 0 | NaklonV F 0 | NaklonS F 0 | Uder I 0 | Vravora F 0.4 | StrcV F 0 | StrcSmer VEK
Zuri B 0 | Pohyblivost F 1 | Tip S  | KoloOd F -99 | VZaveru B 0 | ZaverSmer I 0 | PustZa F 0.35 | MecPusten B 0 | MecCas F 0 | MecOd VEK | MecRot ROT
Vystroj S  | LatkaOdstin F 0 | LatkaSyt F 0.45 | LatkaJas F 0.55 | KovJas F 0.55 | SpodJas F 0.5 | MatLatka MID | MatVrch MID | MatSpod MID
Vousy B 0 | VousyBarva I 0 | Strniste F 0.5 | Jizva I 0 | Spina F 0.35 | Vlasy F 0.8 | PletJas F 0.88 | PletSyt F 0.22 | MatPlet MID | MatTelo MID | MatTvar MID | MatVousy MID
TvMrk F 0 | TvMrac F 0 | TvZuby F 0 | TvBol F 0 | TvCelist F 0 | TvKrev F 0 | TvPot F 0 | MrkZa F 2 | PohZa F 1 | PohX F 0 | PohY F 0 | CilX F 0 | CilY F 0
Cil BOJ | Montaz MON | Zprava S  | ZpravaCas F -9 | ZpravaBarva I 0
ZvSvih ZV | ZvTezky ZV | ZvCink ZV | ZvDokonaly ZV | ZvZbroj ZV | ZvTelo ZV | ZvHlas ZV | ZvKrok ZV | ZvCinkani ZV | ZvPad ZV | ZvKop ZV | ZvDech ZV | ZvJasot ZV
"""

BOJOVNIK_FUNKCE = "ZmenStreh Nakloneni Oblec Barvi Dil Tvar Krvavy Tvare Vyraz SkryjHlavu Castice Sila Prejdi Zahraj Klid Hraj Udalost Strc Zbyva ZkusMistra Utok Kryt Uskok Kop Zranen Parada Narazil Brzdi Vykryl Hrozba Zemri Vyhodnot VyhodnotKop Odstrcen Odstrc VyhodnotStrk Ozij Dokonci Znehybni Zmraz PadMece Pohyb Natoc Krok".split()

# meč do pravé ruky
MEC = """(SceneComponent.K2_AttachToComponent $Mec :Parent $Mesh :SocketName "hand_r" :LocationRule "KeepRelative" :RotationRule "KeepRelative" :ScaleRule "KeepRelative" :bWeldSimulatedBodies false)
  (SceneComponent.K2_SetRelativeLocationAndRotation $Mec :NewLocation (-12.079 1.565 -2.388) :NewRotation (struct :Pitch -7.39 :Yaw -175.126 :Roll -5.008))"""

BOJOVNIK = r"""
(fn UserConstructionScript
@MEC@)

(event self.ReceiveBeginPlay
  (= Zivot $ZivotMax)
  (= Vydrz 100.0)
  (!Oblec))

; jiskry (Krev = false) na čepeli obránce, nebo krev v místě zásahu
(fn Castice (params (Od :type <BOJ>) (Krev :type <B>) (Vyska :type <F>))
  (bind _smer (Actor.GetActorForwardVector Od))
  (bind _misto (K.SelectVector (+ KDE (* _smer -16.0) (K.MakeVector 0.0 0.0 Vyska)) (K.TransformLocation (SceneComponent.K2_GetComponentToWorld $Mec) (0.0 0.0 42.0)) Krev))
  (bind _cst (|SpawnActorFromClass :Class "/Game/Klani/Souboj/BP_Castice.BP_Castice_C" :SpawnTransform (K.MakeTransform _misto (struct :Yaw 0.0) (1 1 1)) :CollisionHandlingOverride "AlwaysSpawn"))
  (`/Game/Klani/Souboj/BP_Castice.Vystrel` _cst _smer Krev)
  (if Krev (GameplayStatics.SpawnDecalAtLocation :DecalMaterial "/Game/Klani/Souboj/M_KrevStopa.M_KrevStopa"
    :DecalSize (K.MakeVector 40.0 (K.RandomFloatInRange 12.0 30.0) (K.RandomFloatInRange 12.0 30.0))
    :Location (+ (* KDE (1 1 0)) (* _smer (K.RandomFloatInRange 10.0 60.0)))
    :Rotation (K.MakeRotator (K.RandomFloatInRange 0.0 360.0) -90.0 0.0) :LifeSpan 90.0)))

; výstroj poskládaná z dílů; barvy jsou vlastní tlumené, látku tuniky si každý bojovník barví po svém
(fn Oblec
  (if (not (ok $MatLatka))
    (= MatLatka (KismetMaterialLibrary.CreateDynamicMaterialInstance :Parent "/Game/Klani/Rytir/MI_Rytir_things_top.MI_Rytir_things_top"))
    (= MatVrch (KismetMaterialLibrary.CreateDynamicMaterialInstance :Parent "/Game/Klani/Rytir/MI_Rytir_things_top.MI_Rytir_things_top"))
    (= MatSpod (KismetMaterialLibrary.CreateDynamicMaterialInstance :Parent "/Game/Klani/Rytir/MI_Rytir_thihgs_down_shield.MI_Rytir_thihgs_down_shield")))
  (MaterialInstanceDynamic.SetScalarParameterValue $MatLatka :ParameterName "Hue Shift" :Value $LatkaOdstin)
  (MaterialInstanceDynamic.SetScalarParameterValue $MatLatka :ParameterName "Desaturation" :Value $LatkaSyt)
  (MaterialInstanceDynamic.SetScalarParameterValue $MatLatka :ParameterName "Base_color_multiply" :Value $LatkaJas)
  (MaterialInstanceDynamic.SetScalarParameterValue $MatVrch :ParameterName "Base_color_multiply" :Value $KovJas)
  (MaterialInstanceDynamic.SetScalarParameterValue $MatSpod :ParameterName "Base_color_multiply" :Value $SpodJas)
  (!Barvi $Mesh false)
  (!Tvar)
@DILY@
  (SceneComponent.SetVisibility $Mesh :bNewVisibility (not (KismetStringLibrary.Contains $Vystroj " Milan_telo " true false)) :bPropagateToChildren false))   ; pod celou zbrojí kalhoty nejsou, kosti se hýbou dál

; pleť bez oranžové, vrstva se strništěm, jizvou, špínou a krví (oblicej.py) a vousy zavěšené na kosti hlavy
(fn Tvar (locals (Druha :type <B>) (Kapuce :type <B>) (Vlas :type "LinearColor Structure"))
  (% Druha (KismetStringLibrary.Contains $Vystroj " Head_2 " true false))
  (% Kapuce (KismetStringLibrary.Contains $Vystroj " hood " true false))
  (% Vlas (select int $VousyBarva @BARVY@ :!type "LinearColor Structure"))
  (if (not (ok $MatPlet))
    (= MatPlet (KismetMaterialLibrary.CreateDynamicMaterialInstance :Parent "/Game/Knight2/Materials/MI_Knight2_face.MI_Knight2_face"))
    (= MatTelo (KismetMaterialLibrary.CreateDynamicMaterialInstance :Parent "/Game/Knight2/Materials/MI_Knight2_body.MI_Knight2_body"))
    (= MatVousy (KismetMaterialLibrary.CreateDynamicMaterialInstance :Parent (select bool %Druha :true "/Game/Klani/Rytir/MI_Vousy_Head_2.MI_Vousy_Head_2" :false "/Game/Klani/Rytir/MI_Vousy_Head.MI_Vousy_Head" :!type "MaterialInterface Object Reference")))
    (= MatTvar (KismetMaterialLibrary.CreateDynamicMaterialInstance :Parent (select bool %Druha :true "/Game/Klani/Rytir/MI_Tvar_Head_2.MI_Tvar_Head_2" :false "/Game/Klani/Rytir/MI_Tvar_Head.MI_Tvar_Head" :!type "MaterialInterface Object Reference"))))
  (MaterialInstanceDynamic.SetScalarParameterValue $MatPlet :ParameterName "Desaturation" :Value $PletSyt)
  (MaterialInstanceDynamic.SetScalarParameterValue $MatPlet :ParameterName "Base_color_multiply" :Value $PletJas)
  (MaterialInstanceDynamic.SetScalarParameterValue $MatTelo :ParameterName "Desaturation" :Value $PletSyt)
  (MaterialInstanceDynamic.SetScalarParameterValue $MatTelo :ParameterName "Base_color_multiply" :Value $PletJas)
  (MaterialInstanceDynamic.SetVectorParameterValue $MatTvar :ParameterName "Vlas" :Value %Vlas)
  (MaterialInstanceDynamic.SetVectorParameterValue $MatVousy :ParameterName "Vlas" :Value %Vlas)
  (= TvKrev -1.0)
  (!Krvavy 0.0 0.0)
  (MeshComponent.SetOverlayMaterial $D_Head :NewOverlayMaterial $MatTvar)
  (MeshComponent.SetOverlayMaterial $D_Head_2 :NewOverlayMaterial $MatTvar)
  (StaticMeshComponent.SetStaticMesh $PlnyVous :NewMesh (select bool %Druha
    :true (select bool %Kapuce :true "/Game/Klani/Rytir/SM_Vousy_Head_2_kapuce.SM_Vousy_Head_2_kapuce" :false "/Game/Klani/Rytir/SM_Vousy_Head_2.SM_Vousy_Head_2" :!type "StaticMesh Object Reference")
    :false (select bool %Kapuce :true "/Game/Klani/Rytir/SM_Vousy_Head_kapuce.SM_Vousy_Head_kapuce" :false "/Game/Klani/Rytir/SM_Vousy_Head.SM_Vousy_Head" :!type "StaticMesh Object Reference") :!type "StaticMesh Object Reference"))
  (PrimitiveComponent.SetMaterial $PlnyVous :ElementIndex 0 :Material $MatVousy)
  (SceneComponent.K2_AttachToComponent $PlnyVous :Parent $Mesh :SocketName "head" :LocationRule "SnapToTarget" :RotationRule "SnapToTarget" :ScaleRule "KeepRelative" :bWeldSimulatedBodies false)
  (SceneComponent.SetVisibility $PlnyVous :bNewVisibility (and $Vousy (not (or (KismetStringLibrary.Contains $Vystroj " mask " true false) (KismetStringLibrary.Contains $Vystroj " Milan_prilba " true false)))) :bPropagateToChildren false))

; krev přibývá se ztraceným životem, pot s únavou; do materiálu se zapíše jen viditelná změna
(fn Krvavy (params (Kr :type <F>) (Po :type <F>))
  (if (or (> (K.Abs (- Kr $TvKrev)) 0.02) (> (K.Abs (- Po $TvPot)) 0.05))
    (= TvKrev Kr) (= TvPot Po)
    (MaterialInstanceDynamic.SetVectorParameterValue $MatTvar :ParameterName "Miry" :Value (K.MakeColor $Strniste $Spina Kr $Vlasy))
    (MaterialInstanceDynamic.SetVectorParameterValue $MatTvar :ParameterName "Miry2" :Value (K.MakeColor (K.Conv_IntToDouble $Jizva) Po 0.0 0.0))))

; tvary obličeje na hlavě, kterou má bojovník na sobě
(fn Tvare (params (D :type <SKM>))
@TVARE@)

; výraz podle toho, co se děje: soustředění, zaťaté zuby při ráně, bolest, únava, mrkání a oči na soupeřově meči
(fn Vyraz (params (Dt :type <F>)) (locals (Mrac :type <F>) (Zuby :type <F>) (Bol :type <F>) (Celist :type <F>) (Vicka :type <F>) (V :type <F>))
  (% Mrac 0.35) (% Zuby 0.0) (% Bol 0.0) (% Celist 0.02) (% Vicka 0.0) (% V 9.0)
  (switch int $Stav
    (:1 (% Mrac 0.75) (% Zuby (? $Silny 0.6 0.3)))
    (:2 (% Mrac 1.0) (% Zuby (? $Silny 1.0 0.75)) (% Celist (? $Silny 0.3 0.12)) (% V 22.0))
    (:3 (% Mrac 0.9) (% Zuby 0.5))
    (:4 _)
    (:5 (% Bol 0.5) (% Zuby 0.5) (% V 20.0))
    (:6 (% Bol 1.0) (% Celist (? (< $Cas 0.35) 0.4 0.15)) (% Vicka (? (< $Cas 0.2) 0.8 0.15)) (% V 26.0))
    (:7 (% Bol 0.8) (% Celist 0.3) (% Vicka 0.45) (% V 14.0))
    (:8 _)
    (:9 (% Mrac 0.9) (% Zuby 0.7) (% V 18.0))
    (:10 (% Mrac 0.0) (% Bol 0.15) (% Celist 0.32) (% Vicka 0.6) (% V 3.0))
    (:11 (% Mrac 0.6) (% Zuby 0.4) (% Celist 0.45) (% V 6.0))
    (:Default (if $Kryje (% Mrac 0.85) (% Zuby 0.35) (% V 16.0))))
  (if (< $Stav 10)
    (if (< $Vydrz 35.0) (% Celist (K.FMax %Celist (+ 0.14 (* 0.08 (K.Sin (* 5.5 NOW)))))) (% Bol (K.FMax %Bol 0.25)))
    (if (< $Zivot (* 0.3 $ZivotMax)) (% Bol (K.FMax %Bol 0.35)))
    (if $Zuri (% Mrac 1.0) (% Zuby (K.FMax %Zuby 0.7)))
    ; mrknutí za 2 až 5 vteřin
    (= MrkZa (- $MrkZa Dt))
    (if (< $MrkZa 0.0) (% Vicka (K.FMax %Vicka (K.Sin (* 3.1416 (K.FMin 1.0 (/ $MrkZa -0.15)))))))
    (if (< $MrkZa -0.15) (= MrkZa (K.RandomFloatInRange 1.8 5.0)))
    ; oči těkají po soupeři a při nápřahu jdou za jeho mečem
    (= PohZa (- $PohZa Dt))
    (if (< $PohZa 0.0) (= PohZa (K.RandomFloatInRange 0.4 1.6)) (= CilX (K.RandomFloatInRange -0.12 0.12)) (= CilY (K.RandomFloatInRange -0.1 0.08)))
    (if (ok $Cil)
      (if (and (== $Cil>Stav 1) (> $Cil>Cas 0.12))
        (= PohZa 0.3)
        (= CilX (select int $Cil>UtokSmer :0 0.32 :1 -0.32 :2 0.0 :3 0.0))
        (= CilY (select int $Cil>UtokSmer :0 0.05 :1 0.05 :2 0.38 :3 -0.25)))))
  (= PohX (K.FInterpTo $PohX $CilX Dt 24.0)) (= PohY (K.FInterpTo $PohY $CilY Dt 24.0))
  (= TvMrac (K.FInterpTo $TvMrac %Mrac Dt %V)) (= TvZuby (K.FInterpTo $TvZuby %Zuby Dt %V)) (= TvBol (K.FInterpTo $TvBol %Bol Dt %V))
  (= TvCelist (K.FInterpTo $TvCelist %Celist Dt %V)) (= TvMrk (K.FInterpTo $TvMrk %Vicka Dt 40.0))
  (!Krvavy (K.FClamp (- (* 1.15 (- 1.0 (/ (K.FMax 0.0 $Zivot) $ZivotMax))) 0.12) 0.0 1.0) (K.FClamp (- 1.0 (/ $Vydrz 85.0)) 0.0 1.0))
  (if $Vousy (MaterialInstanceDynamic.SetScalarParameterValue $MatVousy :ParameterName "Celist" :Value $TvCelist))
  (if (KismetStringLibrary.Contains $Vystroj " Head_2 " true false) (!Tvare $D_Head_2) (else (!Tvare $D_Head))))

(fn Barvi (params (D :type <SKM>) (Latka :type <B>))
  (for _i (range (PrimitiveComponent.GetNumMaterials D))
    (bind _jm (KismetSystemLibrary.GetObjectName (PrimitiveComponent.GetMaterial D _i)))
    (if (== _jm "MI_Knight2_face") (PrimitiveComponent.SetMaterial D :ElementIndex _i :Material $MatPlet))
    (if (== _jm "MI_Knight2_body") (PrimitiveComponent.SetMaterial D :ElementIndex _i :Material $MatTelo))
    (if (== _jm "MI_Knight2_things_top")
      (if Latka (PrimitiveComponent.SetMaterial D :ElementIndex _i :Material $MatLatka) (else (PrimitiveComponent.SetMaterial D :ElementIndex _i :Material $MatVrch)))
     (elif (== _jm "MI_Knight2_thihgs_down_shield") (PrimitiveComponent.SetMaterial D :ElementIndex _i :Material $MatSpod)))))

(fn Dil (params (D :type <SKM>) (Jm :type <S>))
  (bind _ma (KismetStringLibrary.Contains $Vystroj Jm true false))
  (SceneComponent.SetVisibility D :bNewVisibility _ma :bPropagateToChildren false)
  (if _ma
    (SkinnedMeshComponent.SetLeaderPoseComponent D :NewLeaderBoneComponent $Mesh :bForceUpdate true :bInFollowerShouldTickPose false)
    (!Barvi D (== Jm " cloak "))))

(fn SkryjHlavu (params (Ano :type <B>))
@HLAVA@)

(event self.ReceiveTick (params (DeltaSeconds))
  (!Krok DeltaSeconds)
  (!Vyraz DeltaSeconds))

(fn Sila (params (Kolik :type <F>))
  (= Vydrz (K.FMax 0.0 (- $Vydrz Kolik)))
  (= PosledniSila NOW))

(fn Prejdi (params (Novy :type <I>))
  (= Stav Novy)
  (= Cas 0.0))

(fn Zahraj (params (Klip :type <ANI>) (Rychlost :type <F>) (Od :type <F>) (Nabeh :type <F>) (Kam :type <N>))
  (bind _m (AnimInstance.PlaySlotAnimationAsDynamicMontage ANIM :Asset Klip :SlotNodeName Kam :BlendInTime Nabeh :BlendOutTime (? (== Kam "Horni") 0.15 0.3) :InPlayRate (* Rychlost @HUST@) :LoopCount 1 :BlendOutTriggerTime -1.0 :InTimeToStartMontageAt (* Od @HUST@)))
  (= Montaz _m))

; zpět do střehu, doznívající pohyb se plynule prolne
(fn Klid (params (Prolnuti :type <F>))
  (!Prejdi 0)
  (= Mistr false)
  (AnimInstance.Montage_Stop ANIM :InBlendOutTime Prolnuti :Montage $Montaz))

(fn Hraj (params (Sada :type <ZV>) (Hlas :type <F>) (Vyska :type <F>))
  (if (> (KismetArrayLibrary.Array_Length Sada) 0)
    (bind (_zv _zi) (KismetArrayLibrary.Array_Random Sada :!pure false))
    (GameplayStatics.PlaySoundAtLocation :Sound _zv :Location KDE :VolumeMultiplier Hlas :PitchMultiplier (* Vyska (K.RandomFloatInRange 0.94 1.06)) :AttenuationSettings "/Game/Klani/Zvuky/SA_Arena.SA_Arena")))

; zvuky všeho, co se v souboji stane; hráč k tomu přidává otřes, zastavení času a nápisy
(fn Udalost (params (Co :type <S>))
  (switch string Co
    (:utok (!Hraj $ZvCinkani 0.35 1.0))
    (:svih (if (or $Silny $Mistr) (!Hraj $ZvTezky 0.8 1.0) (else (!Hraj $ZvSvih 0.6 1.0))))
    (:kryt (!Hraj $ZvCink 0.9 1.0))
    (:dokonaly (!Hraj $ZvDokonaly 1.0 1.0))
    (:mistr (!Hraj $ZvDokonaly 1.0 1.12))
    (:prolomeno (!Hraj $ZvCink 1.0 0.8) (!Hraj $ZvDech 0.8 1.0))
    (:zasah (!Hraj $ZvZbroj 1.0 1.0) (!Hraj $ZvTelo 0.8 1.0) (!Hraj $ZvHlas 0.7 1.0))
    (:kop (!Hraj $ZvKop 1.0 1.0))
    (:strkruka (!Hraj $ZvKop 0.7 1.15) (!Hraj $ZvZbroj 0.6 1.0))
    (:strkmec (!Hraj $ZvZbroj 1.0 0.9) (!Hraj $ZvCink 0.5 0.75) (!Hraj $ZvHlas 0.5 1.0))
    (:krok (!Hraj $ZvKrok 0.45 1.0) (!Hraj $ZvCinkani 0.12 1.1))
    (:uskok (!Hraj $ZvKrok 0.8 1.0) (!Hraj $ZvCinkani 0.35 1.0))
    (:dech (!Hraj $ZvDech 0.7 1.0))
    (:zuri (!Hraj $ZvHlas 1.0 0.8) (!Hraj $ZvJasot 0.5 1.0))
    (:smrt (!Hraj $ZvHlas 0.9 0.85) (!Hraj $ZvPad 1.0 1.0) (!Hraj $ZvJasot 0.9 1.0))
    (:Default _)))

; odstrčení dozadu ve směru od útočníka
(fn Strc (params (Od :type <BOJ>) (Rychlost :type <F>))
  (CharacterMovementComponent.AddImpulse $CharacterMovement :Impulse (* (Actor.GetActorForwardVector Od) Rychlost) :bVelocityChange true))

; za jak dlouho rána dopadne
(fn Zbyva (returns (Za :type <F>)) (locals (V :type <F> :default 9.0))
  (% V 9.0)
  (if (== $Stav 1) (% V (+ $Rana (K.FMax 0.0 (- (+ $Naprah (? $Nabiji 0.3 0.0)) $Cas))))
   (elif (== $Stav 2) (% V (- $Rana $Cas))))
  (return %V))

; mistrovský úder: útok stejným směrem těsně před dopadem soupeřovy rány
(fn ZkusMistra (params (S :type <I>)) (returns (Vyslo :type <B>)) (locals (Ano :type <B> :default false))
  (% Ano false)
  (if (ok $Cil)
    (bind _z (!> $Cil Zbyva))
    (if (and (<= _z (+ $Okno 0.03)) (not $Cil>Mistr) (== S $Cil>UtokSmer) (> $Vydrz 8.0) (or VOLNY (and (== $Stav 1) (< $Cas 0.12))) (< (self.GetHorizontalDistanceTo $Cil) (* $Cil>Dosah 1.25)))
      (% Ano true)
      (=> $Cil OdrazDlouhy true)
      (!> $Cil Prejdi 5)
      (!> $Cil Zahraj "/Game/Klani/Pohyby/A_odraz.A_odraz" 1.2 0.0 0.08 "DefaultSlot")
      (= Kryje false) (= Mistr true) (= Silny false) (= Nabiji false) (= Riposta false)
      (= UtokSmer S) (= Smer S) (= Naprah 0.15) (= Rana 0.14) (= Vykrok 0.0) (= ParadaS -1)
      (!Sila 8.4)
      (!Prejdi 1)
      (!Zahraj (klip sek S) 1.3 0.365 0.09 "DefaultSlot")
      (!Udalost "mistr")))
  (return %Ano))

(fn Utok (params (S :type <I>) (Tezky :type <B>) (NaprahS :type <F>) (Drz :type <B>)) (locals (Hotovo :type <B> :default false) (Od :type <F>) (Svizne :type <F>))
  (% Hotovo (>= $Stav 10))
  (if (not %Hotovo) (= Smer S))
  (if (and $JeHrac (not %Hotovo)) (bind _vyslo (!ZkusMistra S)) (if _vyslo (% Hotovo true)))
  (if (and (not %Hotovo) (not VOLNY)) (= Bafr S) (= BafrCas NOW) (% Hotovo true))
  (if (and (not %Hotovo) (< $Vydrz 6.0)) (!Udalost "dech") (% Hotovo true))
  (if (not %Hotovo)
    (= Kryje false) (= Mistr false) (= Nabiji false) (= Drzi Drz) (= Silny Tezky) (= UtokSmer S) (= Vykrok 0.0) (= ParadaS -1)
    (= Riposta (< NOW $RipostaDo)) (= RipostaDo -9.0)
    (% Svizne (? (< $Vydrz 25.0) 0.82 1.0))
    (= Naprah (/ (* NaprahS (? (and Tezky (not $JeHrac)) 1.35 1.0) (? $Riposta 0.7 1.0)) %Svizne))
    (= Rana (/ 0.17 %Svizne))
    (!Sila (? Tezky 18.0 12.0))
    (!Prejdi 1)
    ; rychlost pohybu se dopočítá, aby čepel vyrazila přesně na konci nápřahu
    (if Tezky (!Zahraj (klip silny S) (/ @SILNY@ $Naprah) 0.0 0.2 "DefaultSlot")
     ; konec minulé rány je začátek další: meč se nevrací do střehu, jde obloukem nebo kruhem rovnou do nápřahu (Meyer)
     (elif (< (- NOW $PoRane) 0.85) (% Od 0.05) (switch int $PoRaneS (:0 (!Zahraj (klip nav_R S) (/ (- @SEK@ %Od) $Naprah) %Od 0.12 "DefaultSlot")) (:1 (!Zahraj (klip nav_L S) (/ (- @SEK@ %Od) $Naprah) %Od 0.12 "DefaultSlot")) (:2 (!Zahraj (klip nav_U S) (/ (- @SEK@ %Od) $Naprah) %Od 0.12 "DefaultSlot")) (:3 (!Zahraj (klip nav_D S) (/ (- @SEK@ %Od) $Naprah) %Od 0.12 "DefaultSlot"))))
     (else (% Od (? $JeHrac 0.1 0.0)) (!Zahraj (klip sek S) (/ (- @SEK@ %Od) $Naprah) %Od (? $JeHrac 0.13 0.2) "DefaultSlot")))
    (= PoRane -9.0)
    (!Udalost "utok")
    (if (ok $Cil) (!> $Cil Hrozba self))))

(fn Kryt (params (Zapni :type <B>))
  (= ChceKryt Zapni)
  (if (not Zapni) (= Kryje false)
   (else
    ; kryt během nápřahu je klam: rána se stáhne zpátky
    (if (and (== $Stav 1) (not $Mistr)) (!Sila 4.0) (!Klid 0.18))
    (if (and VOLNY (not $Kryje))
      (if (!= $Stav 0) (!Klid 0.15))
      (= OkDokonaly (> (- NOW $KrytOd) 0.38))
      (= Kryje true)
      (= KrytOd NOW)))))

(fn Uskok (params (X :type <F>) (Y :type <F>))
  (if (and VOLNY (>= $Vydrz 8.0))
    (= Kryje false)
    (!Sila 13.0)
    (!Prejdi 8)
    (if (> (K.Abs X) 0.35)
      (if (> X 0.0) (!Zahraj "/Game/Klani/Pohyby/A_uskok_vpravo.A_uskok_vpravo" 1.1 0.0 0.07 "DefaultSlot")
       (else (!Zahraj "/Game/Klani/Pohyby/A_uskok_vlevo.A_uskok_vlevo" 1.1 0.0 0.07 "DefaultSlot")))
     (else (!Zahraj "/Game/Klani/Pohyby/A_uskok_vzad.A_uskok_vzad" 1.1 0.0 0.07 "DefaultSlot")))
    (!Udalost "uskok")))

(fn Kop
  (if (and VOLNY (>= $Vydrz 8.0))
    (= Kryje false) (= KopHotov false) (= Uder 0)
    (!Sila 10.0)
    (!Prejdi 9)
    (!Zahraj "/Game/Klani/Pohyby/A_kop.A_kop" 1.0 0.0 0.08 "DefaultSlot")))

(fn Zranen (params (S :type <I>) (Omracen :type <B>))
  (= Kryje false) (= Nabiji false) (= Mistr false)
  (= Vravora (? $JeHrac 0.26 0.4))
  (if Omracen
    (= ChceKryt false)
    (!Prejdi 7)
    (!Zahraj "/Game/Klani/Pohyby/A_omracen.A_omracen" 1.0 0.0 0.14 "DefaultSlot")
   (else
    (!Prejdi 6)
    (!Zahraj (klip zasah S) (? $JeHrac 1.4 1.1) 0.0 0.08 "DefaultSlot"))))

; kryt jde do soupeřovy rány: meč vyrazí tak, aby se čepele potkaly přesně při dopadu
(fn Parada (params (Dt :type <F>)) (locals (Za :type <F>))
  (if (and (>= $ParadaS 0) (> NOW $ParadaDo))
    (= ParadaS -1)
    (if (== $Stav 0) (AnimInstance.Montage_Stop ANIM :InBlendOutTime 0.4 :Montage $Montaz)))
  (if (and (ok $Cil) (== $Stav 0))
    (% Za 9.0)
    (if (and $Kryje (not $Cil>Mistr) (< (self.GetHorizontalDistanceTo $Cil) (* $Cil>Dosah 1.3))) (bind _zp (!> $Cil Zbyva)) (% Za _zp))
    (if (and (< $ParadaS 0) (<= %Za @STYK@))
      (= ParadaS $Cil>UtokSmer)
      (= ParadaDo (+ NOW 0.75))
      (!Zahraj (klip parada $ParadaS) 1.0 (- @STYK@ %Za) (K.FClamp (* 0.6 %Za) 0.05 0.12) "DefaultSlot")
     ; ránu stáhl, nebo kryt povolil dřív, než dopadla: meč se vrátí
     (elif (and (>= $ParadaS 0) (< $ParadaS 4) (or (not $Kryje) (> %Za 8.0)) (!= $Cil>Stav 3))
      (= ParadaS -1)
      (AnimInstance.Montage_Stop ANIM :InBlendOutTime 0.3 :Montage $Montaz)))))

; čepele se potkaly: obyčejný kryt ránu utlumí tělem, dokonalý ji odrazí stranou
(fn Narazil (params (Kam :type <I>) (Dokonale :type <B>))
  (= ParadaS 4) (= ParadaDo (+ NOW 0.45))
  (if Dokonale (!Zahraj (klip vykryt Kam) 1.0 @STYK@ 0.05 "DefaultSlot")
   (else (!Zahraj (klip parada Kam) 1.0 @STYK@ 0.05 "DefaultSlot"))))

; náraz: zpomalí se jen ti dva, svět i kamera běží dál, takže obraz necukne
(fn Brzdi (params (Sekund :type <F>)) (= BrzdaDo (+ NOW Sekund)))

; pro soupeře: ránu vykryl / někdo na něj útočí (hráč nic nedělá)
(fn Vykryl _)
(fn Hrozba (params (Kdo :type <BOJ>)) _)

(fn Zemri
  (= Zivot 0.0) (= Kryje false) (= ChceKryt false) (= Nabiji false)
  (= PadVpred (K.RandomBoolWithWeight 0.35)) (= PustZa 0.35) (= MecPusten false)
  (!Prejdi 10)
  (AnimInstance.Montage_Stop ANIM :InBlendOutTime 0.12)
  (!Znehybni)
  (!Udalost "smrt")
  (if (ok $Cil) (!> $Cil Udalost "vitezstvi")))

; dopad rány: minutí, dokonalý kryt, kryt, nebo zásah
(fn Vyhodnot (locals (Hotovo :type <B> :default false) (Sek :type <F>) (Bod :type <F>) (Tup :type <F>) (Nas :type <F>) (Rada :type <S>) (KomboNas :type <F>) (Vykryto :type <B>) (Skoda :type <F>) (Uhel :type <F>) (Vydrzel :type <B> :default false))
  (% Hotovo (or (not (ok $Cil)) (!= $Stav 3)))
  (if (not %Hotovo)
    (% Uhel (K.Abs (.yaw (K.NormalizedDeltaRotator (K.FindLookAtRotation KDE (Actor.K2_GetActorLocation $Cil)) (self.K2_GetActorRotation)))))
    (if (or (> (self.GetHorizontalDistanceTo $Cil) $Dosah) (> %Uhel (? (>= $UtokSmer 2) 21.0 36.0)) (>= $Cil>Stav 10) (and (== $Cil>Stav 8) (< $Cil>Cas 0.3)))
      (% Hotovo true) (= Kombo "") (!Udalost "mimo")))
  (if (not %Hotovo)
    ; bod bodá, ostatní seky sekají a trochu drtí
    (if (== $UtokSmer 3) (% Sek 0.0) (% Bod 23.0) (% Tup 0.0) (else (% Sek 25.0) (% Bod 0.0) (% Tup 5.0)))
    (% Nas (* $SilaRany (? $Silny 1.65 1.0) (? $Riposta 1.2 1.0) (? $Mistr 1.7 1.0) (+ 0.7 (* 0.003 $Vydrz)) (K.RandomFloatInRange 0.93 1.07)))
    ; sledy ran: Hněvivá rána (zleva, zprava, shora) a Zrádný bod (zprava, zleva, bod)
    (if (> (- NOW $KomboCas) 2.9) (= Kombo ""))
    (% Rada (KismetStringLibrary.Right (KismetStringLibrary.Concat_StrStr $Kombo (select int $UtokSmer :0 "R" :1 "L" :2 "U" :3 "D" :!type "String")) 3))
    (% KomboNas (? $Mistr 1.0 (? (== %Rada "LRU") 1.9 (? (== %Rada "RLD") 1.5 1.0))))
    (% Vykryto (and $Cil>Kryje (== $Cil>Stav 0) (not $Mistr) (< (K.Abs (.yaw (K.NormalizedDeltaRotator (K.FindLookAtRotation (Actor.K2_GetActorLocation $Cil) KDE) (Actor.K2_GetActorRotation $Cil)))) 77.0)))
    (if (and %Vykryto $Cil>OkDokonaly (<= (- NOW $Cil>KrytOd) (+ $Cil>Okno 0.02)))
      (% Hotovo true) (= Kombo "") (= OdrazDlouhy false)
      (!Prejdi 5)
      (!Zahraj "/Game/Klani/Pohyby/A_odraz.A_odraz" 1.3 0.0 0.06 "DefaultSlot")
      (!Strc $Cil 260.0)
      (=> $Cil RipostaDo (+ NOW 1.15))
      (=> $Cil Vydrz (K.FMin 100.0 (+ $Cil>Vydrz 6.0)))
      (!> $Cil Narazil $UtokSmer true)
      (!> $Cil Castice self false 0.0)
      (!> $Cil Udalost "dokonaly")))
  (if (not %Hotovo)
    (= KomboCas NOW)
    (if (> %KomboNas 1.0) (= Kombo "") (% Nas (* %Nas %KomboNas)) (!Udalost (select bool (== %Rada "LRU") :true "hneviva" :false "zradny" :!type "String"))
     (else (= Kombo %Rada)))
    (% Skoda (* 0.84 %Nas (? (== $UtokSmer 2) 1.08 1.0) (+ (* %Sek (- 1.0 $Cil>ZbrojSek)) (* %Bod (- 1.0 $Cil>ZbrojBod)) (* %Tup (- 1.0 $Cil>ZbrojTup)))))
    (if (and %Vykryto (<= %KomboNas 1.0))
      ; obyčejný kryt: čepel se odrazí a obránce stojí výdrž
      (AnimInstance.Montage_SetPlayRate ANIM :Montage $Montaz :NewPlayRate -1.2)
      (!> $Cil Sila (* (+ %Sek %Bod %Tup) %Nas (? $Silny 1.25 0.95) $Cil>KrytCena (? $Cil>JeHrac 1.0 0.58)))
      (=> $Cil Zivot (- $Cil>Zivot (* %Skoda 0.07)))
      (!> $Cil Strc self (? $Silny 420.0 220.0))
      (if (<= $Cil>Zivot 0.0) (!> $Cil Zemri)
       (elif (<= $Cil>Vydrz 0.0) (!> $Cil Zranen $UtokSmer true) (!> $Cil Udalost "prolomeno"))
       (else (!> $Cil Narazil $UtokSmer false) (!> $Cil Castice self false 0.0) (!> $Cil Udalost "kryt") (!> $Cil Vykryl)))
     (else
      (=> $Cil Zivot (- $Cil>Zivot (* %Skoda (? (== $Cil>Stav 7) 1.25 1.0))))
      (=> $Cil Krvaceni (+ $Cil>Krvaceni (? (== $UtokSmer 3) (? (> %KomboNas 1.0) 6.5 1.5) 0.0)))
      (% Vydrzel (and $Cil>Zuri (== $Cil>Stav 1) (not $Silny) (not $Mistr) (<= %KomboNas 1.0)))
      (!> $Cil Sila (? %Vydrzel 0.0 6.0))
      (!> $Cil Strc self (? %Vydrzel 100.0 (? (or $Silny $Mistr) 480.0 260.0)))
      (!> $Cil Udalost "zasah")
      (!> $Cil Castice self true (? (== $UtokSmer 2) 58.0 (? (== $UtokSmer 3) 20.0 36.0)))
      (!Udalost "trefa")
      (if (<= $Cil>Zivot 0.0) (!Dokonci)
       (elif (not %Vydrzel) (!> $Cil Zranen $UtokSmer $Mistr)))))))

; poslední rána: oba se předají scéně zakončení (BP_Zaver, spouští ji BP_Rezim)
(fn Dokonci
  (= VZaveru true) (=> $Cil VZaveru true)
  (= ZaverSmer $UtokSmer) (= Kombo "") (= ChceKryt false) (= Nabiji false) (= Drzi false) (= Bafr -1)
  (!Prejdi 11)
  (=> $Cil Zivot 0.0) (=> $Cil Kryje false) (=> $Cil ChceKryt false) (=> $Cil Nabiji false) (=> $Cil StrcV 0.0) (=> $Cil PustZa 99.0) (=> $Cil MecPusten false)
  (!> $Cil Prejdi 10)
  (!> $Cil Zahraj "/Game/Klani/Pohyby/A_omracen.A_omracen" 1.0 0.0 0.08 "DefaultSlot"))

(fn Znehybni
  (CharacterMovementComponent.DisableMovement $CharacterMovement)
  (PrimitiveComponent.SetCollisionEnabled $CapsuleComponent :NewType "NoCollision"))

; ležící zůstane ležet, jinak by se po dohrání pohybu zvedl do střehu
(fn Zmraz (AnimInstance.Montage_SetPlayRate ANIM :Montage $Montaz :NewPlayRate 0.0))

; mrtvému vypadne meč z ruky a dopadne naplocho na zem
(fn PadMece (params (Dt :type <F>)) (locals (Q :type <F>))
  (if (and (not $MecPusten) (>= $Cas $PustZa))
    (= MecPusten true) (= MecCas 0.0)
    (= MecOd (SceneComponent.K2_GetComponentLocation $Mec)) (= MecRot (SceneComponent.K2_GetComponentRotation $Mec))
    (SceneComponent.K2_DetachFromComponent $Mec :LocationRule "KeepWorld" :RotationRule "KeepWorld" :ScaleRule "KeepWorld" :bCallModify true))
  (if (and $MecPusten (< $MecCas 0.45))
    (= MecCas (K.FMin 0.45 (+ $MecCas Dt)))
    (% Q (/ $MecCas 0.45))
    (SceneComponent.K2_SetWorldLocationAndRotation $Mec
      :NewLocation (K.MakeVector (.x $MecOd) (.y $MecOd) (K.Lerp (.z $MecOd) 3.0 (* %Q %Q)))
      :NewRotation (K.RLerp $MecRot (K.MakeRotator 90.0 0.0 (.yaw $MecRot)) %Q true) :bSweep false :bTeleport true)))

(fn VyhodnotKop
  (if (and (ok $Cil) (< (self.GetHorizontalDistanceTo $Cil) 185.0) (< $Cil>Stav 10) (not (and (== $Cil>Stav 8) (< $Cil>Cas 0.3))))
    (!> $Cil Strc self 620.0)
    (!> $Cil Sila (? $Cil>Kryje 24.0 12.0))
    (=> $Cil Zivot (- $Cil>Zivot 2.0))
    (!> $Cil Udalost "kop")
    (if (<= $Cil>Zivot 0.0) (!> $Cil Zemri) (else (!> $Cil Zranen 3 $Cil>Kryje)))
   (else (!Udalost "mimo"))))

; těsný boj: kdo je odstrčen, ztratí nápřah a zavrávorá. Ruku kryt ustojí, meč napříč rozhodí i kryt
(fn Odstrcen (params (Od :type <BOJ>) (Mecem :type <B>)) (locals (Ustoji :type <B> :default false))
  (% Ustoji (and $Kryje (not Mecem) (> $Vydrz 10.0)))
  (= StrcSmer (K.Normal (* (- KDE (Actor.K2_GetActorLocation Od)) (1 1 0))))
  (= StrcV (? %Ustoji 320.0 (? Mecem 780.0 560.0)))
  (!Sila (? Mecem 14.0 8.0))
  (!Udalost (select bool Mecem :true "strkmec" :false "strkruka" :!type "String"))
  (if %Ustoji (!Zahraj "/Game/Klani/Pohyby/A_naraz.A_naraz" 1.0 0.0 0.05 "Horni")
   (elif (!= $Stav 7)
    (= Kryje false) (= Nabiji false) (= Mistr false) (= KrytOd NOW)
    (= Vravora (* (? Mecem 0.6 0.42) (? $JeHrac 0.8 1.0)))
    (!Prejdi 6)
    (!Zahraj "/Game/Klani/Pohyby/A_odstrcen.A_odstrcen" (? Mecem 1.0 1.25) 0.0 0.05 "DefaultSlot"))))

; odstrčit se jde jen zblízka: rukou rychle, mečem napříč pomaleji, zato silněji
(fn Odstrc (params (Mecem :type <B>))
  (if (and VOLNY (ok $Cil) (>= $Vydrz (? Mecem 10.0 6.0)))
    (if (and (< $Cil>Stav 10) (< (self.GetHorizontalDistanceTo $Cil) 155.0))
      (= Kryje false) (= KopHotov false)
      (= Uder (select bool Mecem :true 2 :false 1))
      (!Sila (? Mecem 14.0 8.0))
      (!Prejdi 9)
      (if Mecem (!Zahraj "/Game/Klani/Pohyby/A_odstrc_mec.A_odstrc_mec" 1.12 0.0 0.07 "DefaultSlot")
       (else (!Zahraj "/Game/Klani/Pohyby/A_odstrc_ruka.A_odstrc_ruka" 1.12 0.0 0.06 "DefaultSlot")))
      (!Udalost "utok"))))

(fn VyhodnotStrk
  (if (and (ok $Cil) (< (self.GetHorizontalDistanceTo $Cil) 150.0) (< $Cil>Stav 10) (not (and (== $Cil>Stav 8) (< $Cil>Cas 0.3))))
    (!> $Cil Odstrcen self (== $Uder 2))
    (!Udalost "tlak")
   (else (!Udalost "mimo"))))

; do dalšího kola: plné síly, i po prohře
(fn Ozij
  (= Zivot $ZivotMax) (= Vydrz 100.0) (= Krvaceni 0.0) (= StrcV 0.0) (= ChceKryt false) (= Kryje false) (= Kombo "") (= Bafr -1) (= VZaveru false) (= Zuri false) (= MecPusten false) (= ParadaS -1) (= BrzdaDo -9.0)
  @MEC@
  (CharacterMovementComponent.SetMovementMode $CharacterMovement :NewMovementMode "MOVE_Walking")
  (PrimitiveComponent.SetCollisionEnabled $CapsuleComponent :NewType "QueryAndPhysics")
  (!Klid 0.1))

; rychlost podle směru: dopředu nejrychleji, stranou a dozadu pomaleji; při ráně a v paradě stojí nohama na zemi
(fn Pohyb (params (Dt :type <F>)) (locals (Mezera :type <F>) (Bokem :type <F>) (Q :type <F>) (Chci :type <F>))
  (% Bokem (/ (K.Abs $Vpravo) (K.FMax 0.01 (+ (K.Abs $Vpred) (K.Abs $Vpravo)))))
  (% Chci 0.0)
  (if (== $Stav 0)
    (% Chci (K.Lerp (? (< $Vpred 0.0) 130.0 (? (and $Beh (> $Vpred 0.2)) 330.0 175.0)) 115.0 %Bokem))
    (if $Kryje (% Chci (* %Chci 0.62)))
    (if (>= $ParadaS 0) (% Chci 25.0))
   (elif (== $Stav 4) (% Chci 45.0)))
  ; rychlost se mění plynule, váha těla se nerozjede ani nezastaví naráz
  (if (> %Chci 0.0) (= Tempo (K.FInterpTo $Tempo (* %Chci $Pohyblivost) Dt 6.0)) (else (= Tempo 0.0)))
  (if (> $Tempo 0.0)
    (set `CharacterMovementComponent.MaxWalkSpeed` $CharacterMovement $Tempo)
    (self.AddMovementInput :WorldDirection (self.GetActorForwardVector) :ScaleValue $Vpred)
    (self.AddMovementInput :WorldDirection (self.GetActorRightVector) :ScaleValue $Vpravo))
  ; výkrok do rány podle HEMA: nejdřív vyrazí ruce s čepelí, tělo jde za nimi a chodidlo dopadne zároveň s ranou (stejná křivka je v nahraj.js, jinak by nohy klouzaly)
  (if (and (ok $Cil) (or (== $Stav 1) (== $Stav 2)))
    (% Q (K.FClamp (/ (- (/ (+ $Cas (? (== $Stav 2) $Naprah 0.0)) (+ $Naprah $Rana)) 0.3) 0.66) 0.0 1.0))
    (% Q (* %Q %Q (- 3.0 (* 2.0 %Q))))
    (% Mezera (K.FClamp (- (self.GetHorizontalDistanceTo $Cil) 165.0) 0.0 (- 112.0 (* 112.0 $Vykrok))))
    (if (and (> %Mezera 0.0) (> %Q $Vykrok) (< $Cil>Stav 10))
      (self.K2_AddActorWorldOffset :DeltaLocation (* (self.GetActorForwardVector) (K.FMin (* 420.0 Dt) (* %Mezera (/ (- %Q $Vykrok) (- 1.001 $Vykrok))))) :bSweep true))
    (= Vykrok (K.FMax $Vykrok %Q)))
  ; k odstrčení přikročí tělo na tělo
  (if (and (ok $Cil) (== $Stav 9) (> $Uder 0) (not $KopHotov))
    (% Mezera (- (self.GetHorizontalDistanceTo $Cil) 100.0))
    (if (> %Mezera 0.0) (self.K2_AddActorWorldOffset :DeltaLocation (* (self.GetActorForwardVector) (* Dt (K.FMin 260.0 (* 12.0 %Mezera)))) :bSweep true)))
  ; odstrčený couvá, tlak rychle doznívá
  (if (> $StrcV 8.0)
    (self.K2_AddActorWorldOffset :DeltaLocation (* $StrcSmer (* Dt $StrcV)) :bSweep true)
    (= StrcV (* $StrcV (K.FMax 0.0 (- 1.0 (* 7.0 Dt))))))
  ; zvuk kroku podle délky kroku vpřed a stranou
  (= KrokDraha (+ $KrokDraha (* Dt (+ (/ (K.Abs (K.Dot_VectorVector (self.GetVelocity) (self.GetActorForwardVector))) (? $Beh 100.0 62.0)) (/ (K.Abs (K.Dot_VectorVector (self.GetVelocity) (self.GetActorRightVector))) 32.0)))))
  (if (and (> $KrokDraha 1.0) (< $Stav 10)) (= KrokDraha 0.0) (!Udalost "krok")))

; čelem k soupeři; při ráně už směr neopravuje, aby se dalo uhnout
(fn Natoc (params (Dt :type <F>))
  (if (and (ok $Cil) (not $Volne) (< $Stav 10) (!= $Stav 2) (!= $Stav 3))
    (self.K2_SetActorRotation :NewRotation (K.RInterpTo (self.K2_GetActorRotation) (K.MakeRotator 0.0 0.0 (.yaw (K.FindLookAtRotation KDE (Actor.K2_GetActorLocation $Cil)))) Dt (? (== $Stav 0) 9.0 5.0)))))

; změna střehu ve stoji a v chůzi: krátký pohyb přes skutečnou cestu meče, obě ruce drží jílec. Jindy se střeh prolne v grafu animace
(fn ZmenStreh (locals (S :type <I>))
  (if (!= $StrehS $Smer)
    (% S $Smer)
    (if (and (== $Stav 0) (not $Kryje) (< $ParadaS 0) (> (- NOW $StrehOd) 0.12) (> (- NOW $PoRane) 0.9) (not $VZaveru))
      (switch int $StrehS (:0 (!Zahraj (klip zm_R %S) 1.0 0.02 0.05 "Horni")) (:1 (!Zahraj (klip zm_L %S) 1.0 0.02 0.05 "Horni")) (:2 (!Zahraj (klip zm_U %S) 1.0 0.02 0.05 "Horni")) (:3 (!Zahraj (klip zm_D %S) 1.0 0.02 0.05 "Horni"))))
    (= StrehS %S) (= StrehOd NOW)
   ; kryt má přednost: rozběhnutá změna střehu hned uvolní ruce
   (elif (and $Kryje (< $ParadaS 0) (< (- NOW $StrehOd) 0.5)) (= StrehOd -9.0) (AnimInstance.Montage_Stop ANIM :InBlendOutTime 0.08 :Montage $Montaz))))

; váha těla: do rozjezdu se předkloní, při zastavení zakloní a do strany přenese váhu (jen pár stupňů kolem chodidel)
(fn Nakloneni (params (Dt :type <F>)) (locals (V :type <F>) (S :type <F>) (A :type <F>) (B :type <F>))
  (% V (K.Dot_VectorVector (self.GetVelocity) (self.GetActorForwardVector)))
  (% S (K.Dot_VectorVector (self.GetVelocity) (self.GetActorRightVector)))
  (if (and (< $Stav 9) (> Dt 0.0001))
    (% A (K.FClamp (/ (- %V $RychV) (* Dt 160.0)) -3.5 3.5))
    (% B (K.FClamp (/ (- %S $RychS) (* Dt 160.0)) -2.5 2.5))
   (else (% A 0.0) (% B 0.0)))
  (= RychV %V) (= RychS %S)
  (= NaklonV (K.FInterpTo $NaklonV %A Dt 4.5))
  (= NaklonS (K.FInterpTo $NaklonS %B Dt 4.5))
  (SceneComponent.K2_SetRelativeRotation $Mesh :NewRotation (K.ComposeRotators (K.MakeRotator 0.0 0.0 -90.0) (K.MakeRotator $NaklonS (* -1.0 $NaklonV) 0.0))))

(fn Krok (params (Dt :type <F>)) (locals (B :type <I>))
  ; tempo souboje a krátké přibrzdění při nárazu, které se samo plynule rozběhne; scéna zakončení má vlastní čas
  (set `Actor.CustomTimeDilation` self (? $VZaveru 1.0 (* @TEMPO@ (- 1.0 (* 0.8 (K.FClamp (* 14.0 (- $BrzdaDo NOW)) 0.0 1.0))))))
  (= Cas (+ $Cas Dt))
  (!Nakloneni Dt)
  (if (== $Stav 10) (!PadMece Dt))
  (if (< $Stav 10)
    (if (> (- NOW $PosledniSila) 0.7) (= Vydrz (+ $Vydrz (* Dt $Oddech (? $Kryje 6.0 19.0)))))
    (= Vydrz (K.FMin $Vydrz (+ 45.0 (* 55.0 (/ (K.FMax $Zivot 0.0) $ZivotMax)))))
    (if (> $Krvaceni 0.0)
      (= Zivot (- $Zivot (* Dt (K.FMin $Krvaceni 2.2))))
      (= Krvaceni (- $Krvaceni (* Dt 0.8)))
      (if (<= $Zivot 0.0) (!Zemri)))
    (switch int $Stav
      (:1
        ; podržené tlačítko: v nápřahu čeká a z rány je silná
        (if (and $JeHrac $Drzi (not $Silny) (not $Mistr) (not $Riposta)) (= Nabiji true))
        (if (and $Nabiji (not $Drzi)) (= Nabiji false) (if (> $Cas (+ $Naprah 0.26)) (= Silny true)))
        (if (and $Nabiji (>= $Cas $Naprah)) (AnimInstance.Montage_SetPlayRate ANIM :Montage $Montaz :NewPlayRate 0.1))
        (if (>= $Cas (+ $Naprah (? $Nabiji 0.3 0.0)))
          (if $Nabiji (= Nabiji false) (= Silny true) (!Sila 6.0))
          (!Prejdi 2)
          (AnimInstance.Montage_SetPlayRate ANIM :Montage $Montaz :NewPlayRate (/ (* @DOPAD@ @HUST@) $Rana))
          (!Udalost "svih")))
      (:2 (if (>= $Cas $Rana) (!Prejdi 3) (!Vyhodnot)))
      (:3 (if (>= $Cas 0.22) (!Prejdi 4) (= Mistr false) (= PoRane NOW) (= PoRaneS $UtokSmer)))
      (:4 (if (>= $Cas (? $JeHrac 0.32 0.4)) (!Klid 0.4)))
      (:5 (if (>= $Cas (? $OdrazDlouhy 0.75 0.6)) (!Klid 0.35)))
      (:6 (if (>= $Cas $Vravora) (!Klid 0.35)))
      (:7 (if (>= $Cas 1.15) (!Klid 0.3)))
      (:8 (if (>= $Cas 0.42) (!Klid 0.35)))
      (:9
        (if (and (not $KopHotov) (>= $Cas (? (== $Uder 2) 0.26 (? (== $Uder 1) 0.17 0.2)))) (= KopHotov true) (if (== $Uder 0) (!VyhodnotKop) (else (!VyhodnotStrk))))
        (if (and (== $Stav 9) (>= $Cas (? (== $Uder 2) 0.7 (? (== $Uder 1) 0.46 0.5)))) (!Klid 0.35)))
      (:Default _))
    (if (and (>= $Bafr 0) VOLNY)
      (% B $Bafr)
      (= Bafr -1)
      (if (< (- NOW $BafrCas) 0.5) (!Utok %B false 0.36 $Drzi)))
    (if (and $ChceKryt VOLNY (not $Kryje)) (!Kryt true))
    (!Parada Dt)
    (!ZmenStreh)
    (!Natoc Dt)
    (!Pohyb Dt)))
"""

# ---------------------------------------------------------------- soupeř
SOUPER_PROMENNE = """
Cd F 1.5 | Strana F 1 | StranaCas F 1 | Odstup F 60 | Odpoved I 0 | OdpovedOd F 0 | DrziKryt F 0 | Retez I 0 | Klame B 0 | Dalsi I -1 | DalsiCas F 0
Tlak F 0 | NaprahAI F 0.7 | SancKryt F 0.36 | SancDokonaly F 0.08 | SancMistr F 0 | SancUhyb F 0.1 | SancKlam F 0.08 | SancSilny F 0.15 | SancKop F 0.1
RetezMax I 2 | CdMin F 0.7 | CdMax F 1.5 | Krouzeni F 0.5 | Tesno F 0.6
Smery S RLUD | OdstupMin F 10 | OdstupMax F 70 | SancTela F 0.12 | Tlaci B 0 | Odskok F 0 | Zurivost F 0 | DrziOdstup B 0 | Zed B 0 | Tresta F 0 | Uci B 0 | Couva B 0 | StrehCas F 1 | StrehMin F 1.2 | StrehMax F 2.8
Pravda F 1 | Otuzily F 0 | ReakceOd F 0.1 | ReakceDo F 0.22 | Ustup F 0 | Rychle F 1 | UzTrestal B 0 | Nalakan F -9 | Videl S  | MinulyStav I 0 | PosledniSmer I 0
"""
SOUPER_FUNKCE = ["Ztizit", "VyberSmer", "Mysli", "Udel", "Zvyky"]
SOUPER_PREPSANE = ["Hrozba", "Vykryl", "Zranen", "Odstrcen"]
SOUPER = r"""
(event self.ReceiveTick (params (DeltaSeconds))
  (!Mysli DeltaSeconds)
  (parent.ReceiveTick DeltaSeconds))

; o kolik je soupeř těžší než v tabulce SOUPERI: 0 = přesně podle ní, 1 = Legenda na první úrovni
(fn Ztizit (params (Tv :type <F>))
  (= ZivotMax (* $ZivotMax (+ 1.0 (* 0.25 Tv))))
  (= SilaRany (* $SilaRany (+ 1.0 (* 0.45 Tv))))
  ; kryje úsporněji a z rány se dřív vzpamatuje, takže ho nejde utlouct sérií
  (= KrytCena (K.FMax 0.4 (- 1.0 (* 0.5 Tv)))) (= Otuzily (K.FMin 1.0 (* 0.8 Tv)))
  (= NaprahAI (K.FMax 0.42 (* $NaprahAI (- 1.0 (* 0.2 Tv)))))
  (= CdMin (* $CdMin (K.FMax 0.35 (- 1.0 (* 0.5 Tv))))) (= CdMax (* $CdMax (K.FMax 0.35 (- 1.0 (* 0.5 Tv)))))
  (= SancKryt (K.FMax $SancKryt (K.FMin 0.72 (+ $SancKryt (* 0.26 Tv)))))
  (= SancDokonaly (K.FMin 0.5 (+ $SancDokonaly (* 0.16 Tv))))
  (= SancMistr (K.FMin 0.26 (+ $SancMistr (* 0.08 Tv))))
  (= SancKlam (K.FMax $SancKlam (K.FMin 0.42 (+ $SancKlam (* 0.2 Tv)))))
  (= RetezMax (+ $RetezMax (K.FTrunc (+ 0.3 (* 1.6 Tv)))))
  (= Tresta (K.FMax $Tresta (K.FMin 1.0 (* 0.7 Tv))))
  (if (> Tv 0.6) (= Uci true))
  (= Pravda (K.FMax 0.25 (- 1.0 (* 0.7 Tv))))
  (= ReakceOd (K.FMax 0.04 (- 0.1 (* 0.05 Tv)))) (= ReakceDo (K.FMax 0.1 (- 0.22 (* 0.1 Tv)))))

; směr podle toho, co má rád (Smery: písmena, víckrát = častěji)
(fn VyberSmer (returns (Kam :type <I>))
  (return (KismetStringLibrary.FindSubstring "RLUD" (KismetStringLibrary.GetSubstring $Smery (K.RandomIntegerInRange 0 (- (KismetStringLibrary.Len $Smery) 1)) 1) true false 0)))

; útok: slabší soupeři udeří ze střehu, ve kterém je vidíte stát, zkušenější střehem klamou (Pravda)
(fn Udel (params (S :type <I>)) (locals (Kam :type <I>) (Tezce :type <B>))
  (% Kam S)
  (if (< S 0) (% Kam $Smer) (if (not (K.RandomBoolWithWeight $Pravda)) (bind _vs (!VyberSmer)) (% Kam _vs)))
  (= PosledniSmer %Kam)
  (= Klame (and (not $Zuri) (K.RandomBoolWithWeight $SancKlam)))
  (% Tezce (and (not $Klame) (K.RandomBoolWithWeight (+ $SancSilny (? $Zuri 0.12 0.0)))))
  (!Utok %Kam %Tezce (* $NaprahAI $Rychle (? $Zuri 0.92 1.0) (K.RandomFloatInRange 0.94 1.1)) false)
  (if (== $Stav 1)
    (= Rychle 1.0)
    (= Retez (- $Retez 1)) (= StrehCas -1.0)
    (= Cd (? (> $Retez 0) 0.08 (K.RandomFloatInRange $CdMin $CdMax)))))

; hráč napřahuje: rozhodne se, jestli kryje, uhne nebo odpoví mistrovským úderem. Kdo se učí, pozná opakovaný směr
(fn Hrozba (params (Kdo :type <BOJ>)) (locals (Sance :type <F>) (Hod :type <F>) (Pis :type <S>) (Zna :type <F>) (Mist :type <F>))
  (if (< (self.GetHorizontalDistanceTo Kdo) (* #Kdo.Dosah 1.35))
    (% Pis (select int #Kdo.UtokSmer :0 "R" :1 "L" :2 "U" :3 "D" :!type "String"))
    (= Videl (KismetStringLibrary.Right (KismetStringLibrary.Concat_StrStr $Videl %Pis) 4))
    (% Zna (? $Uci (K.FMax 0.0 (K.Conv_IntToDouble (- (- (KismetStringLibrary.Len $Videl) (KismetStringLibrary.Len (KismetStringLibrary.Replace $Videl %Pis "" "IgnoreCase"))) 2))) 0.0))
    (if (and VOLNY (> $SancKryt 0.0))
      (% Sance (+ $SancKryt (* $Tlak 0.13) (* %Zna 0.17) (? $Zuri -0.25 0.0) (? (< NOW $Nalakan) -0.55 0.0) (? #Kdo.Riposta -0.5 0.0) (? (< $Vydrz 20.0) -0.25 0.0)
        (? (== $Smer (select int #Kdo.UtokSmer :0 1 :1 0 :2 2 :3 3)) 0.22 -0.08)))
      (% Sance (K.FClamp %Sance 0.0 (? (> %Zna 0.0) 0.9 0.78)))
      (% Mist (* $SancMistr (+ 1.0 (* 1.6 %Zna))))
      (if (K.RandomBoolWithWeight $SancUhyb) (= Odpoved 3)
       (elif (K.RandomBoolWithWeight %Sance)
        (% Hod (K.RandomFloat))
        (= Odpoved (select bool (< %Hod %Mist) :true 4 :false (select bool (< %Hod (+ %Mist $SancDokonaly)) :true 2 :false 1)))))
      (= OdpovedOd (+ NOW (K.RandomFloatInRange $ReakceOd $ReakceDo))))))

(fn Vykryl
  (if (and (> $Vydrz 26.0) (K.RandomBoolWithWeight 0.55)) (= Rychle 0.8) (= Cd (K.FMin $Cd (K.RandomFloatInRange 0.02 0.16)))))

(fn Zranen (params (S :type <I>) (Omracen :type <B>))
  (parent.Zranen S Omracen)
  (= Tlak (+ $Tlak 1.0)) (= Odpoved 0) (= Dalsi -1) (= DrziKryt 0.0)
  (= Cd (K.FMax $Cd (? $Couva 0.8 0.25)))
  (if $Couva (= Ustup 0.7))
  ; otužilý soupeř po zásahu hned odpoví, nebo se schová do krytu
  (if (and (not Omracen) (K.RandomBoolWithWeight (* 0.75 $Otuzily)))
    (= Vravora (- 0.4 (* 0.16 $Otuzily))) (= Ustup 0.0)
    (if (K.RandomBool) (= Cd 0.0) (= Rychle 0.85) (else (= DrziKryt 0.6) (= ChceKryt true)))))

(fn Odstrcen (params (Od :type <BOJ>) (Mecem :type <B>))
  (parent.Odstrcen Od Mecem)
  (= Odpoved 0) (= Dalsi -1) (= Klame false) (= DrziKryt 0.0) (= ChceKryt false)
  (= Cd (K.FMax $Cd 0.25)))

; vlastní styl: zuřivost, trestání chyb, postup v krytu, odskoky a odstup
(fn Zvyky (params (Dt :type <F>) (Dal :type <F>)) (locals (Otevren :type <B>))
  (if (and (> $Zurivost 0.0) (not $Zuri) (< $Zivot (* $ZivotMax $Zurivost)))
    (= Zuri true) (= Vydrz 100.0) (= Cd 0.35) (!Udalost "zuri") (!> $Cil Udalost "zuri"))
  ; minul nebo se ještě nestihl vrátit do střehu: hned po něm
  (% Otevren (or (== $Cil>Stav 3) (== $Cil>Stav 4) (== $Cil>Stav 5) (and (== $Cil>Stav 8) (> $Cil>Cas 0.28))))
  (if (not %Otevren) (= UzTrestal false)
   (elif (and (not $UzTrestal) (> $Tresta 0.0) (== $Stav 0) (== $Odpoved 0) (< Dal (* $Dosah 1.1)))
    (= UzTrestal true)
    (if (K.RandomBoolWithWeight (* $Tresta 0.8)) (= Cd 0.0) (= Rychle 0.82))))
  ; zeď: blíží se schovaný v krytu
  (if (and $Zed (== $Stav 0) (== $Odpoved 0) (> $Cd 0.3) (<= $DrziKryt 0.0) (> $Vydrz 45.0) (> NOW $Nalakan) (< Dal 400.0) (> Dal (* $Dosah 0.95))) (!Kryt true) (= DrziKryt 0.35))
  ; po útoku odskočí
  (if (and (> $Odskok 0.0) (== $MinulyStav 4) (== $Stav 0) (<= $Retez 0) (> $Vydrz 20.0) (< Dal 280.0))
    (if (K.RandomBoolWithWeight $Odskok) (!Uskok 0.0 -1.0) (= Ustup 0.45) (= Cd (K.FMax $Cd 0.5))))
  (= MinulyStav $Stav)
  ; zblízka si dělá místo
  (if (and $DrziOdstup (== $Stav 0) (< Dal (* $Dosah 0.7)))
    (= Vpred -1.0)
    (if (and (< Dal 170.0) (< $Cd 0.5) (> $Vydrz 26.0) (K.RandomBoolWithWeight (* Dt 2.2)))
      (if (and (< Dal 150.0) (K.RandomBool)) (!Odstrc (K.RandomBoolWithWeight 0.4)) (else (!Uskok 0.0 -1.0) (= Ustup 0.45)))))
  (if (> $Ustup 0.0) (= Ustup (- $Ustup Dt)) (if (> $Vydrz 24.0) (= Vpred -1.0) (= Vpravo (* $Strana 0.4)))))

(fn Mysli (params (Dt :type <F>)) (locals (Dal :type <F>) (Rozdil :type <F>) (Unaven :type <B>) (Za :type <F>))
  (= Vpred 0.0) (= Vpravo 0.0)
  (if (and (ok $Cil) (< $Stav 10))
    (if (>= $Cil>Stav 10) (!Kryt false)
     (else
      (% Dal (self.GetHorizontalDistanceTo $Cil))
      (% Unaven (< $Vydrz 24.0))
      (= Tlak (K.FMax 0.0 (- $Tlak (* Dt 0.5))))
      ; obrana podle toho, jak se rozhodl
      (if (> $Odpoved 0)
        (bind _za (!> $Cil Zbyva))
        (% Za _za)
        (if (and (!= $Cil>Stav 1) (!= $Cil>Stav 2))
          (= Odpoved 0)
          (if (and $Kryje (== $Cil>Stav 0)) (= Nalakan (+ NOW 0.65)))
          (!Kryt false)
         (else
          (switch int $Odpoved
            (:1 (if (and (>= NOW $OdpovedOd) (not $Kryje)) (!Kryt true)))
            (:2 (if (and (< %Za 0.17) (not $Kryje)) (!Kryt true)))
            (:3 (if (< %Za 0.17) (= Odpoved 0) (!Uskok (? (K.RandomBool) 1.0 -1.0) 0.0)))
            (:4 (if (and (< %Za 0.08) VOLNY) (= Odpoved 0) (bind _mu (!ZkusMistra $Cil>UtokSmer))))
            (:Default _))))
       (elif (and $Kryje (<= $DrziKryt 0.0)) (!Kryt false)))
      (if (> $DrziKryt 0.0) (= DrziKryt (- $DrziKryt Dt)) (if (and (<= $DrziKryt 0.0) (== $Odpoved 0)) (!Kryt false)))
      ; pohyb: krouží kolem hráče těsně za dosahem
      (= StranaCas (- $StranaCas Dt))
      (if (< $StranaCas 0.0)
        (= StranaCas (K.RandomFloatInRange 0.9 2.8))
        (= Strana (K.Conv_IntToDouble (K.RandomIntegerInRange -1 1)))
        ; občas se natlačí až na tělo
        (= Odstup (? (K.RandomBoolWithWeight $SancTela) -80.0 (? $Zuri 0.0 (K.RandomFloatInRange $OdstupMin $OdstupMax)))))
      (= StrehCas (- $StrehCas Dt))
      ; po ráně stojí v jiném střehu než před ní
      (if (and (< $StrehCas 0.0) (== $Stav 0))
        (= StrehCas (K.RandomFloatInRange $StrehMin $StrehMax))
        (bind _vs (!VyberSmer)) (= Smer _vs))
      (% Rozdil (/ (- %Dal (+ (* $Dosah 0.8) (? %Unaven 110.0 $Odstup))) 100.0))
      (= Vpred (K.FClamp (* %Rozdil 1.6) -0.7 1.0))
      (= Vpravo (* $Strana $Krouzeni (? (< (K.Abs %Rozdil) 1.2) 0.8 0.25)))
      (if (and %Unaven (== $Stav 0) (== $Odpoved 0) (< %Dal 260.0) (<= $DrziKryt 0.0)) (!Kryt true) (= DrziKryt 0.7))
      ; těsný boj: chvíli se přetlačuje a pak hráče odstrčí, krytého spíš mečem
      (if (< %Dal 140.0)
        (= Tesno (- $Tesno Dt))
        (if (and (<= $Tesno 0.0) (== $Stav 0) (== $Odpoved 0))
          (= Tesno (K.RandomFloatInRange 0.9 2.0))
          (= Cd (K.FMin $Cd 0.35))
          (!Odstrc (K.RandomBoolWithWeight (? $Cil>Kryje 0.75 0.35))))
       (elif (> %Dal 170.0) (= Tesno (* $NaprahAI (K.RandomFloatInRange 0.6 1.4)))))
      (!Zvyky Dt %Dal)
      ; útok
      (if (and (== $Stav 0) (== $Odpoved 0) (or (<= $DrziKryt 0.0) (and $Zed (not %Unaven))))
        (= Cd (- $Cd (* Dt (? (< NOW $RipostaDo) 4.0 (? (and $Tlaci $Cil>Kryje) 1.4 1.0)) (? $Zuri 1.7 1.0))))
        (if (>= $Dalsi 0)
          (if (>= NOW $DalsiCas) (% Za (K.Conv_IntToDouble $Dalsi)) (= Dalsi -1) (if (< %Dal (* $Dosah 1.18)) (!Udel (K.FTrunc %Za))))
         (elif (and (<= $Cd 0.0) (not %Unaven))
          (= Vpred 1.0)
          (if (< %Dal (* $Dosah 1.15))
            (= DrziKryt 0.0)
            (!Kryt false)
            (if (and (< %Dal 180.0) (K.RandomBoolWithWeight (* $SancKop (? $Cil>Kryje 2.2 0.5)))) (!Kop) (= Cd 0.35)
             (else (if (<= $Retez 0) (= Retez (K.RandomIntegerInRange 1 (+ $RetezMax (select bool $Zuri :true 1 :false 0))))) (!Udel -1)))))))
      ; klam: ránu stáhne a vzápětí udeří odjinud
      (if (and (== $Stav 1) $Klame (> $Cas (* $Naprah 0.62)))
        (= Klame false) (!Kryt true) (!Kryt false)
        (= Dalsi (mod (+ $PosledniSmer (K.RandomIntegerInRange 1 3)) 4)) (= DalsiCas (+ NOW 0.06)))))))
"""

# ---------------------------------------------------------------- hráč
HRAC_PROMENNE = """
MysX F 0 | MysY F 0 | PohledX F 0 | PohledY F 0 | Otres F 0 | ZOci B 0 | Ovladac B 0 | Zkouska B 0 | Konec B 0 | KonecCas F 0 | OciPosun VEK | Preskoc B 0 | Kandidat I -1 | KandidatOd F 0
"""
HRAC_FUNKCE = ["Ovladani", "Kamerovani", "Zastav", "Ohlas", "PrepniOci", "VolbaSmeru", "SmerPacky", "PotvrdSmer"]
HRAC_PREPSANE = ["Udalost", "Ozij"]
PC = "(GameplayStatics.GetPlayerController 0)"
HRAC = r"""
(fn Ohlas (params (Text :type <S>) (Barva :type <I>)) (= Zprava Text) (= ZpravaCas NOW) (= ZpravaBarva Barva))

; váha nárazu: oba bojovníci se na okamžik přibrzdí a kamera se pohne; svět se nezastavuje
(fn Zastav (params (Sekund :type <F>) (Sila :type <F>))
  (= Otres (K.FMax $Otres Sila))
  (!Brzdi Sekund)
  (if (ok $Cil) (!> $Cil Brzdi Sekund)))

(fn Ozij
  (parent.Ozij)
  (= Preskoc false) (= Konec false)
  (!SkryjHlavu $ZOci))

(fn Udalost (params (Co :type <S>))
  (parent.Udalost Co)
  (switch string Co
    (:kryt (!Zastav 0.07 0.6))
    (:dokonaly (!Zastav 0.12 0.7) (!Ohlas "Dokonalý kryt" 1))
    (:mistr (!Zastav 0.1 0.8) (!Ohlas "Mistrovský úder" 1))
    (:prolomeno (!Zastav 0.1 1.4) (!Ohlas "Došla vám výdrž" 2))
    (:zasah (!Zastav 0.1 1.6))
    (:trefa (!Zastav 0.1 0.7))
    (:kop (!Zastav 0.07 1.2))
    (:strkruka (!Zastav 0.06 1.1))
    (:strkmec (!Zastav 0.08 1.5))
    (:tlak (!Zastav 0.06 0.7))
    (:hneviva (!Ohlas "Hněvivá rána" 1))
    (:zradny (!Ohlas "Zrádný bod" 1))
    (:dech (!Ohlas "Nemáte dech" 2))
    (:zuri (!Ohlas "Soupeř zuří" 2))
    (:smrt (= Konec true) (= KonecCas NOW))
    (:vitezstvi (= Konec true) (= KonecCas NOW))
    (:Default _)))

(event self.ReceiveTick (params (DeltaSeconds))
  (if (not $Zkouska) (!Ovladani (GameplayStatics.GetWorldDeltaSeconds)))
  (parent.ReceiveTick DeltaSeconds)
  (!Kamerovani (GameplayStatics.GetWorldDeltaSeconds)))

(fn Ovladani (params (Dt :type <F>)) (locals (Utlum :type <F>) (X :type <F>) (Y :type <F>) (RX :type <F>) (RY :type <F>))
  (% X (- (? (PlayerController.IsInputKeyDown @PC@ "D") 1.0 0.0) (? (PlayerController.IsInputKeyDown @PC@ "A") 1.0 0.0)))
  (% Y (- (? (PlayerController.IsInputKeyDown @PC@ "W") 1.0 0.0) (? (PlayerController.IsInputKeyDown @PC@ "S") 1.0 0.0)))
  (= Beh (or (PlayerController.IsInputKeyDown @PC@ "LeftShift") (and $Beh $Ovladac)))
  (bind _lx (PlayerController.GetInputAnalogKeyState @PC@ "Gamepad_LeftX")) (bind _ly (PlayerController.GetInputAnalogKeyState @PC@ "Gamepad_LeftY"))
  (bind _rx (PlayerController.GetInputAnalogKeyState @PC@ "Gamepad_RightX")) (bind _ry (PlayerController.GetInputAnalogKeyState @PC@ "Gamepad_RightY"))
  (if (> (+ (K.Abs _lx) (K.Abs _ly)) 0.25) (% X _lx) (% Y _ly) (= Ovladac true))
  (if (and $Ovladac (< (K.Abs %Y) 0.3)) (= Beh false))
  (= Vpravo %X)
  (= Vpred %Y)
  ; směr útoku: tah myší nebo pravá páčka; při volném pohledu se rozhlíží
  (bind (_mx _my) (PlayerController.GetInputMouseDelta @PC@))
  (% RX (? (> (K.Abs _rx) 0.2) _rx 0.0))
  (% RY (? (> (K.Abs _ry) 0.2) _ry 0.0))
  (if (or $Volne (not (ok $Cil)))
    (self.AddControllerYawInput (+ _mx (* %RX Dt 60.0)))
    (self.AddControllerPitchInput (* -1.0 (+ _my (* %RY Dt 40.0))))
   (else
    (% Utlum (K.Exp (* -9.0 Dt)))
    (= MysX (+ (* $MysX %Utlum) _mx))
    (= MysY (+ (* $MysY %Utlum) _my))
    (= PohledX (K.FClamp (+ $PohledX (* _mx 0.35)) -7.0 7.0))
    (= PohledY (K.FClamp (+ $PohledY (* _my 0.3)) -5.0 5.0))
    (if (> (+ (K.Abs $MysX) (K.Abs $MysY)) 2.2)
      (bind _novy (!VolbaSmeru $MysX $MysY))
      (= Smer _novy) (= Kandidat -1)
      (= MysX 0.0) (= MysY 0.0))
    ; páčka cestou zdola nahoru mine strany: nahoru a dolů platí hned, strana až po chvilce nebo se stiskem útoku
    (if (> (+ (* %RX %RX) (* %RY %RY)) 0.3)
      (= Ovladac true)
      (bind _kam (!SmerPacky %RX %RY))
      (if (== _kam $Smer) (= Kandidat -1)
       (elif (or (>= _kam 2) (== _kam (select int $Smer :0 1 :1 0 :2 3 :3 2))) (= Smer _kam) (= Kandidat -1))
       (elif (!= _kam $Kandidat) (= Kandidat _kam) (= KandidatOd (GameplayStatics.GetRealTimeSeconds)))
       (elif (> (- (GameplayStatics.GetRealTimeSeconds) $KandidatOd) 0.08) (!PotvrdSmer)))
     (else (!PotvrdSmer))))))

; ze dvou os vybere směr; protilehlý k současnému má přednost, aby šlo rovnou zdola nahoru nebo zprava doleva i mírně křivým tahem
(fn VolbaSmeru (params (X :type <F>) (Y :type <F>)) (returns (Kam :type <I>)) (locals (Sv :type <F>) (Vo :type <F>))
  (% Vo (* (K.Abs X) (? (or (and (== $Smer 0) (< X 0.0)) (and (== $Smer 1) (> X 0.0))) 1.8 1.0)))
  (% Sv (* (K.Abs Y) (? (or (and (== $Smer 2) (< Y 0.0)) (and (== $Smer 3) (> Y 0.0))) 1.8 1.0)))
  (return (select bool (> %Vo %Sv) :true (select bool (> X 0.0) :true 0 :false 1) :false (select bool (> Y 0.0) :true 2 :false 3))))

; směr pravé páčky: palec ji při tahu nahoru a dolů vychyluje i do strany, proto mají svislé směry širší výseč (55 stupňů od osy).
; Zvolený směr se trochu drží, aby na rozhraní neblikal. Na předchozím směru jinak nezáleží, takže poloha páčky znamená vždy totéž.
(fn SmerPacky (params (X :type <F>) (Y :type <F>)) (returns (Kam :type <I>)) (locals (Mez :type <F>))
  (% Mez (? (>= $Smer 2) 0.62 0.78))
  (return (select bool (> (K.Abs Y) (* %Mez (K.Abs X))) :true (select bool (> Y 0.0) :true 2 :false 3) :false (select bool (> X 0.0) :true 0 :false 1))))

; vedlejší směr, na který páčka právě míří, začne platit
(fn PotvrdSmer
  (if (>= $Kandidat 0) (= Smer $Kandidat) (= Kandidat -1)))

(fn PrepniOci
  (= ZOci (not $ZOci))
  (!SkryjHlavu (and $ZOci (not $VZaveru)))
  (if $ZOci
    (set `SpringArmComponent.TargetArmLength` $Rameno 0.0)
    (set `SpringArmComponent.SocketOffset` $Rameno (-4.0 0.0 13.0))
    (set `SpringArmComponent.bEnableCameraLag` $Rameno false)
    (= OciPosun (- (SceneComponent.GetSocketLocation $Mesh "head") (SceneComponent.K2_GetComponentLocation $Rameno)))
    (CameraComponent.SetFieldOfView $Kamera 94.0)
   (else
    (set `SpringArmComponent.TargetArmLength` $Rameno 255.0)
    (set `SpringArmComponent.SocketOffset` $Rameno (0.0 72.0 16.0))
    (set `SpringArmComponent.TargetOffset` $Rameno (0.0 0.0 0.0))
    (set `SpringArmComponent.bEnableCameraLag` $Rameno true)
    (CameraComponent.SetFieldOfView $Kamera 76.0))))

(fn Kamerovani (params (Dt :type <F>))
  (= Otres (K.FInterpTo $Otres 0.0 Dt 6.0))
  (= PohledX (K.FInterpTo $PohledX 0.0 Dt 2.5))
  (= PohledY (K.FInterpTo $PohledY 0.0 Dt 2.5))
  ; pohled z očí jde s hlavou: při ráně se nakloní s tělem, takže výhled nezakryje vlastní rameno
  (if $ZOci
    (= OciPosun (K.VInterpTo $OciPosun (- (SceneComponent.GetSocketLocation $Mesh "head") (SceneComponent.K2_GetComponentLocation $Rameno)) Dt 18.0))
    (set `SpringArmComponent.TargetOffset` $Rameno $OciPosun))
  (if (and (ok $Cil) (not $Volne) (< $Stav 10))
    (Controller.SetControlRotation @PC@ (K.RInterpTo (Controller.GetControlRotation @PC@)
      (K.MakeRotator 0.0
        (+ $PohledY (K.FClamp (.pitch (K.FindLookAtRotation (PlayerCameraManager.GetCameraLocation (GameplayStatics.GetPlayerCameraManager 0)) (+ (Actor.K2_GetActorLocation $Cil) (0 0 18)))) -16.0 6.0))
        (+ $PohledX (.yaw (K.FindLookAtRotation (PlayerCameraManager.GetCameraLocation (GameplayStatics.GetPlayerCameraManager 0)) (Actor.K2_GetActorLocation $Cil))))) Dt 6.0))
   (elif (< $Stav 10)
    (self.K2_SetActorRotation :NewRotation (K.RInterpTo (self.K2_GetActorRotation) (K.MakeRotator 0.0 0.0 (.yaw (Controller.GetControlRotation @PC@))) Dt 8.0))))
  (SceneComponent.K2_SetRelativeRotation $Kamera :NewRotation (K.MakeRotator (* $Otres 0.9 (K.Sin (* 41.0 NOW))) (* $Otres 0.7 (K.Sin (+ 1.0 (* 47.0 NOW)))) (* $Otres 0.6 (K.Sin (* 34.0 NOW))))))

(event `Key|LeftMouseButton` (:Pressed (= Ovladac false) (!Utok $Smer false 0.36 true)) (:Released (= Drzi false)))
(event `Key|RightMouseButton` (:Pressed (= Ovladac false) (!Kryt true)) (:Released (!Kryt false)))
(event `Key|Q` (:Pressed (!Kryt true)) (:Released (!Kryt false)))
(event `Key|E` (:Pressed (!Kop)))
(event `Key|SpaceBar` (:Pressed (= Preskoc $VZaveru) (!Uskok $Vpravo $Vpred)))
; F odstrčí rukou (v krytu mečem), G mečem
(event `Key|F` (:Pressed (= Ovladac false) (!Odstrc $ChceKryt)))
(event `Key|G` (:Pressed (= Ovladac false) (!Odstrc true)))
(event `Key|V` (:Pressed (!PrepniOci)))
(event `Key|Right` (:Pressed (!Utok 0 false 0.36 true)) (:Released (= Drzi false)))
(event `Key|Left` (:Pressed (!Utok 1 false 0.36 true)) (:Released (= Drzi false)))
(event `Key|Up` (:Pressed (!Utok 2 false 0.36 true)) (:Released (= Drzi false)))
(event `Key|Down` (:Pressed (!Utok 3 false 0.36 true)) (:Released (= Drzi false)))
; ovladač Xbox jako v KCD2: RT útok, LT kryt, B úskok, X kop, Y odstrčit (s LT mečem), L3 běh, R3 navázat soupeře, RB odpoutat se, křížek dolů pohled z očí
(event `Key|Gamepad_RightTrigger` (:Pressed (= Ovladac true) (!PotvrdSmer) (!Utok $Smer false 0.36 true)) (:Released (= Drzi false)))
(event `Key|Gamepad_LeftTrigger` (:Pressed (= Ovladac true) (!Kryt true)) (:Released (!Kryt false)))
(event `Key|Gamepad_FaceButton_Right` (:Pressed (!Uskok $Vpravo $Vpred)))
(event `Key|Gamepad_FaceButton_Left` (:Pressed (!Kop)))
(event `Key|Gamepad_FaceButton_Top` (:Pressed (= Ovladac true) (!Odstrc $ChceKryt)))
(event `Key|Gamepad_DPad_Down` (:Pressed (!PrepniOci)))
(event `Key|Gamepad_LeftThumbstick` (:Pressed (= Ovladac true) (= Beh (not $Beh))))
(event `Key|Gamepad_RightThumbstick` (:Pressed (= Volne false)))
(event `Key|Gamepad_RightShoulder` (:Pressed (= Volne (not $Volne))))
(event `Key|Tab` (:Pressed (= Volne (not $Volne))))
(event `Key|R` (:Pressed (if (and $Konec (> (- NOW $KonecCas) 1.5)) (`/Game/Klani/Souboj/BP_Rezim.DalsiKolo` (cast `/Game/Klani/Souboj/BP_Rezim` (GameplayStatics.GetGameMode) :!pure true)))))
; úrovně a obtížnost: O nebo křížek nahoru, Page Up / Page Down nebo křížek do stran
(event `Key|O` (:Pressed (`/Game/Klani/Souboj/BP_Rezim.ZmenObtiznost` (cast `/Game/Klani/Souboj/BP_Rezim` (GameplayStatics.GetGameMode) :!pure true))))
(event `Key|Gamepad_DPad_Up` (:Pressed (`/Game/Klani/Souboj/BP_Rezim.ZmenObtiznost` (cast `/Game/Klani/Souboj/BP_Rezim` (GameplayStatics.GetGameMode) :!pure true))))
(event `Key|PageUp` (:Pressed (`/Game/Klani/Souboj/BP_Rezim.ZmenUroven` (cast `/Game/Klani/Souboj/BP_Rezim` (GameplayStatics.GetGameMode) :!pure true) 1)))
(event `Key|Gamepad_DPad_Right` (:Pressed (`/Game/Klani/Souboj/BP_Rezim.ZmenUroven` (cast `/Game/Klani/Souboj/BP_Rezim` (GameplayStatics.GetGameMode) :!pure true) 1)))
(event `Key|PageDown` (:Pressed (`/Game/Klani/Souboj/BP_Rezim.ZmenUroven` (cast `/Game/Klani/Souboj/BP_Rezim` (GameplayStatics.GetGameMode) :!pure true) -1)))
(event `Key|Gamepad_DPad_Left` (:Pressed (`/Game/Klani/Souboj/BP_Rezim.ZmenUroven` (cast `/Game/Klani/Souboj/BP_Rezim` (GameplayStatics.GetGameMode) :!pure true) -1)))
(event `Key|Gamepad_FaceButton_Bottom` (:Pressed (= Preskoc $VZaveru) (if (and $Konec (> (- NOW $KonecCas) 1.5)) (`/Game/Klani/Souboj/BP_Rezim.DalsiKolo` (cast `/Game/Klani/Souboj/BP_Rezim` (GameplayStatics.GetGameMode) :!pure true)))))
""".replace("@PC@", PC)

# ---------------------------------------------------------------- pravidla kola
# Kolo = úroveň od nuly (deset soupeřů, pak další okruh), Nejvys = nejvyšší odemčená, Obtiznost viz OBTIZNOSTI
REZIM_PROMENNE = "Kolo I 0 | Nejvys I 0 | Obtiznost I 1 | Vyher I 0 | Hrac BOJ | Souper BOJ | Zaver ZAV"
REZIM_FUNKCE = ["DalsiKolo", "Znovu", "Tvrdost", "SmiMenit", "Hlas", "ZmenObtiznost", "ZmenUroven", "Uloz", "Nacti", "Postav", "Portret"]
ULOZENI_PROMENNE = "Kolo I 0 | Nejvys I 0 | Obtiznost I 1"
OBTIZNOSTI = [("Panoš", 0.0), ("Rytíř", 0.35), ("Mistr", 0.7), ("Legenda", 1.05)]     # o kolik je každý soupeř těžší (viz Ztizit); od Mistra chybí zelená nápověda krytu, na Legendě i šipka rány
ZBROJE = {"latka": (.1, .06, .22), "krouzky": (.38, .2, .16), "platy": (.47, .33, .18)}     # ochrana proti seku, bodu a tupé ráně
# Hodnoty i styly odpovídají webové hře (hra/js/data.js); neuvedené zůstává podle SOUPER_PROMENNE.
# odstin = posun barvy látky (0 až 1), syt = kolik barvy ubrat, jas = světlost; dily viz DILY
SOUPERI = [
    dict(jmeno="Vávra z Podlesí", VousyBarva=2, Strniste=.12, Spina=.25, Vlasy=.9, PletJas=.95, titul="Zbrojnoš", tip="Po zásahu couvne, nenechte ho vydechnout.", zivot=70, zbroj="latka", dily="Head_2 Hend cloak boots belt_1 belt_3", odstin=0, syt=.45, jas=.55,
         NaprahAI=.82, Cd=(1., 1.9), Kryt=.22, Dokonaly=.02, Uhyb=.04, Klam=0., Silny=.1, Kop=.05, RetezMax=1, Smery="UUURL", Odstup=(30, 90), Krouzeni=.4, SancTela=.04, Couva=True),
    dict(jmeno="Ota Kovář", Vousy=True, VousyBarva=3, Strniste=.6, Spina=.6, Vlasy=.35, PletJas=.8, titul="Měšťan", tip="Tlačí se na tělo. Odstrčte ho, nebo ustupte stranou.", zivot=95, zbroj="latka", dily="Head Hend_short gloves cloak boots belt_2 bag", odstin=.55, syt=.7, jas=.3,
         NaprahAI=.8, Cd=(.8, 1.7), Kryt=.3, Dokonaly=.04, Uhyb=.02, Klam=0., Silny=.35, Kop=.15, RetezMax=2, Smery="UURL", Odstup=(0, 12), Krouzeni=.2, SancTela=.4, Tlaci=True, Meritko=1.03),
    dict(jmeno="Jindra Sokol", Strniste=.35, Spina=.25, titul="Zeman", tip="Bodne a odskočí. Zaútočte, když odskok skončí.", zivot=85, zbroj="krouzky", dily="Head_2 Hend helmet hauberk boots shield_down strap_2 belt_3",
         NaprahAI=.66, Cd=(.6, 1.4), Kryt=.36, Dokonaly=.08, Uhyb=.22, Klam=.08, Silny=.1, Kop=.05, RetezMax=2, Smery="DDLR", Odstup=(55, 100), Krouzeni=1., SancTela=.03, Odskok=.75, Pohyblivost=1.12, Meritko=.97),
    dict(jmeno="Matouš Drvoštěp", Vousy=True, VousyBarva=2, Strniste=.7, Jizva=2, Spina=.7, PletJas=.84, titul="Lesák", tip="Když krvácí, zuří a obyčejná rána ho nezastaví. Kryjte se.", zivot=110, zbroj="latka", dily="Head Hend hood cloak boots belt_2 belt_3", odstin=.86, syt=.5, jas=.42,
         NaprahAI=.72, Cd=(.5, 1.1), Kryt=.16, Dokonaly=.03, Uhyb=.03, Klam=0., Silny=.3, Kop=.15, RetezMax=2, Smery="UULR", Odstup=(0, 25), Krouzeni=.3, SancTela=.25, Tlaci=True, Zurivost=.42, Meritko=1.06),
    dict(jmeno="Hynek Věžník", VousyBarva=3, Strniste=.75, Spina=.35, titul="Purkrabí", tip="Drží si vás od těla. Projděte přes bodnutí k němu.", zivot=110, zbroj="krouzky", dily="Head Hend_short gloves helmet hood hauberk boots shield_down strap_2 belt_1 belt_2 belt_3", syt=.5, jas=.5,
         NaprahAI=.74, Cd=(.55, 1.3), Kryt=.4, Dokonaly=.1, Uhyb=.05, Klam=.1, Silny=.25, Kop=.3, RetezMax=2, Smery="DDDUR", Odstup=(35, 60), Krouzeni=.35, SancTela=0., DrziOdstup=True),
    dict(jmeno="Bořek z Havraní", Vousy=True, VousyBarva=1, Strniste=.85, Spina=.2, PletSyt=.3, titul="Rytíř", tip="Rád klame. Počkejte, jestli rána opravdu letí.", zivot=110, zbroj="krouzky", dily="Head_2 gloves hauberk_short helmet hood cloak boots shield_down strap_2 belt_1 belt_3", odstin=.5, syt=.25, jas=.3,
         NaprahAI=.6, Cd=(.4, 1.1), Kryt=.42, Dokonaly=.15, Mistr=.03, Uhyb=.12, Klam=.34, Silny=.12, Kop=.15, RetezMax=3, Smery="ULRD", Odstup=(10, 60), Krouzeni=.6, SancTela=.1, Streh=(.45, 1.08)),
    dict(jmeno="Mikeš Železný", Strniste=.7, Jizva=3, Spina=.6, PletJas=.8, titul="Kapitán žoldnéřů", tip="Jde na vás schovaný v krytu. Kopněte ho, nebo odstrčte mečem.", zivot=125, zbroj="platy", dily="Head gloves Hend_short helmet hood mask hauberk boots shield_down shield_top strap_1 strap_2 belt_1 belt_2 belt_3", kov=.75,
         NaprahAI=.64, Cd=(.4, 1.), Kryt=.36, Dokonaly=.12, Mistr=.04, Uhyb=.04, Klam=.14, Silny=.35, Kop=.3, RetezMax=3, Smery="UULR", Odstup=(0, 20), Krouzeni=.15, SancTela=.2, Zed=True, Meritko=1.04),
    dict(jmeno="Jošt z Kamene", Vousy=True, VousyBarva=3, Strniste=.7, Spina=.3, PletSyt=.32, titul="Johanita", tip="Neútočte naprázdno. Minutou ránu potrestá hned.", zivot=125, zbroj="platy", dily="Head_2 gloves hauberk_short helmet hood cloak boots shield_down shield_top strap_1 strap_2 belt_1 belt_3", syt=1., jas=.14, kov=.6,
         NaprahAI=.6, Cd=(.7, 1.4), Kryt=.4, Dokonaly=.2, Mistr=.06, Uhyb=.08, Klam=.12, Silny=.25, Kop=.15, RetezMax=2, Smery="ULRD", Odstup=(35, 60), Krouzeni=.55, SancTela=.05, Tresta=1.),
    dict(jmeno="Vilém z Růžového vrchu", VousyBarva=1, Strniste=.25, Spina=.08, Vlasy=.95, PletJas=.95, titul="Mistr šermu", tip="Pamatuje si, odkud útočíte. Střídejte směry.", zivot=120, zbroj="platy", dily="Head gloves hauberk_short cloak boots shield_down shield_top strap_1 strap_2 belt_1 belt_2 belt_3", syt=.9, jas=1.1, kov=.8,
         NaprahAI=.55, Cd=(.35, .95), Kryt=.48, Dokonaly=.24, Mistr=.1, Uhyb=.14, Klam=.26, Silny=.15, Kop=.12, RetezMax=3, Smery="ULRD", Odstup=(20, 60), Krouzeni=.5, SancTela=.08, Uci=True, Tresta=.45),
    dict(jmeno="Černý hrabě", Vousy=True, VousyBarva=1, Strniste=.8, Jizva=3, Spina=.1, PletJas=.8, PletSyt=.5, titul="Šampion arény", tip="Když krvácí, začne zabíjet. Šetřete si výdrž.", zivot=150, zbroj="platy", dily="Head gloves hauberk_short helmet hood mask cloak boots shield_down shield_top strap_1 strap_2 belt_1 belt_2 belt_3 bag", odstin=.5, syt=.55, jas=.1, kov=.16, spod=.14,
         NaprahAI=.5, Cd=(.3, .85), Kryt=.5, Dokonaly=.28, Mistr=.13, Uhyb=.12, Klam=.3, Silny=.25, Kop=.22, RetezMax=4, Smery="ULRD", Odstup=(20, 50), Krouzeni=.5, SancTela=.1, Uci=True, Tresta=.5, Zurivost=.35, Meritko=1.05),
]


def vlastnosti(p):
    """Vlastnosti jednoho soupeře jako proměnné Blueprintu; meritko zvlášť."""
    v = {"Jmeno": p["jmeno"], "Titul": p["titul"], "Tip": p["tip"], "ZivotMax": float(p["zivot"]), "Vystroj": f" {p['dily']} "}
    v.update(zip(("ZbrojSek", "ZbrojBod", "ZbrojTup"), ZBROJE[p["zbroj"]]))
    for k, jm in (("odstin", "LatkaOdstin"), ("syt", "LatkaSyt"), ("jas", "LatkaJas"), ("kov", "KovJas"), ("spod", "SpodJas")):
        if k in p:
            v[jm] = float(p[k])
    for k, h in p.items():
        if k[0].isupper() and k != "Meritko":
            if isinstance(h, tuple):
                v[k + "Min"], v[k + "Max"] = float(h[0]), float(h[1])
            else:
                v[("Sanc" + k) if k in ("Kryt", "Dokonaly", "Mistr", "Uhyb", "Klam", "Silny", "Kop") else k] = h
    return v


def _nastav_soupere():
    radky = []
    spolecne = {x.split()[0] for x in BOJOVNIK_PROMENNE.replace("\n", "|").split("|") if x.split()}
    for i, p in enumerate(SOUPERI):
        n = []
        for pole, h in vlastnosti(p).items():
            hod = f'"{h}"' if isinstance(h, str) else str(h).lower() if isinstance(h, bool) else str(h)
            n.append(f"(set `/Game/Klani/Souboj/{'BP_Bojovnik' if pole in spolecne else 'BP_Souper'}.{pole}` _s {hod})")
        if "Meritko" in p:
            n.append(f"(Actor.SetActorScale3D _s (K.MakeVector {p['Meritko']} {p['Meritko']} {p['Meritko']}))")
        radky.append(f"(:{i} " + " ".join(n) + ")")
    return "\n".join(radky)


REZIM = r"""
(event self.ReceiveBeginPlay
  ; monitor běží na 165 Hz: pevných 82,5 snímku znamená každý snímek přesně dvě obnovení, jinak by pohyb cukal i při 90 snímcích
  (if (== (KismetSystemLibrary.GetConsoleVariableIntValue "r.VSync") 0) (KismetSystemLibrary.ExecuteConsoleCommand :Command "t.MaxFPS 82.5"))
  (bind _ukazky (GameplayStatics.GetAllActorsWithTag :Tag "Ukazka"))
  (for _u _ukazky (Actor.K2_DestroyActor _u))
  (GameplayStatics.PlaySound2D :Sound "/Game/Klani/Zvuky/S_dav_1.S_dav_1" :VolumeMultiplier 0.35)
  (GameplayStatics.PlaySound2D :Sound "/Game/Klani/Zvuky/S_vitr_1.S_vitr_1" :VolumeMultiplier 0.3)
  (GameplayStatics.PlaySound2D :Sound "/Game/Klani/Zvuky/S_roh_1.S_roh_1" :VolumeMultiplier 0.5)
  (!Nacti)
  (!Postav))

; jak těžký je soupeř na téhle úrovni: základ podle obtížnosti, trochu přidá každá úroveň a hodně každý další okruh
(fn Tvrdost (returns (Tv :type <F>))
  (return (K.FMin 1.7 (+ (select int $Obtiznost @OBTIZNOSTI@ :!type "Float (double-precision)")
    (* 0.02 (K.Conv_IntToDouble (mod $Kolo @KOLIK@))) (* 0.3 (K.Conv_IntToDouble (/ $Kolo @KOLIK@)))))))

; postup se ukládá, zkušební souboje ze skriptů (Zkouska) ho nemění
(fn Uloz
  (if (and (ok $Hrac) (not (`/Game/Klani/Souboj/BP_Hrac.Zkouska` (cast `/Game/Klani/Souboj/BP_Hrac` $Hrac :!pure true))))
    (bind _u (cast `/Game/Klani/Souboj/BP_Ulozeni` (GameplayStatics.CreateSaveGameObject :SaveGameClass "/Game/Klani/Souboj/BP_Ulozeni.BP_Ulozeni_C")))
    (set `/Game/Klani/Souboj/BP_Ulozeni.Kolo` _u $Kolo)
    (set `/Game/Klani/Souboj/BP_Ulozeni.Nejvys` _u $Nejvys)
    (set `/Game/Klani/Souboj/BP_Ulozeni.Obtiznost` _u $Obtiznost)
    (GameplayStatics.SaveGameToSlot :SaveGameObject _u :SlotName "Klani" :UserIndex 0)))

(fn Nacti
  (if (GameplayStatics.DoesSaveGameExist :SlotName "Klani" :UserIndex 0)
    (bind _u (cast `/Game/Klani/Souboj/BP_Ulozeni` (GameplayStatics.LoadGameFromSlot :SlotName "Klani" :UserIndex 0)))
    (if (ok _u)
      (= Kolo (`/Game/Klani/Souboj/BP_Ulozeni.Kolo` _u))
      (= Nejvys (`/Game/Klani/Souboj/BP_Ulozeni.Nejvys` _u))
      (= Obtiznost (`/Game/Klani/Souboj/BP_Ulozeni.Obtiznost` _u)))))

; úroveň a obtížnost jde měnit, než se souboj rozjede (prvních 10 vteřin bez zranění), nebo až skončí
(fn SmiMenit (returns (Ano :type <B>)) (locals (Muze :type <B>))
  (% Muze false)
  (if (and (ok $Hrac) (ok $Souper))
    (% Muze (and (not $Hrac>VZaveru) (< $Hrac>Stav 10) (< $Souper>Stav 10) (< (- NOW $Souper>KoloOd) 10.0) (>= $Hrac>Zivot $Hrac>ZivotMax) (>= $Souper>Zivot $Souper>ZivotMax))))
  (return %Muze))

(fn Hlas (params (Text :type <S>) (Barva :type <I>))
  (if (ok $Hrac) (=> $Hrac Zprava Text) (=> $Hrac ZpravaCas NOW) (=> $Hrac ZpravaBarva Barva)))

(fn ZmenObtiznost
  (bind _smi (!SmiMenit))
  (if _smi
    (= Obtiznost (mod (+ $Obtiznost 1) @STUPNU@))
    (!Uloz) (!Znovu)
   (else (!Hlas "Obtížnost změníte na začátku souboje" 2))))

(fn ZmenUroven (params (O :type <I>)) (locals (Nova :type <I>))
  (bind _smi (!SmiMenit))
  (if _smi
    (% Nova (+ $Kolo O))
    (if (and (>= %Nova 0) (<= %Nova $Nejvys)) (= Kolo %Nova) (!Uloz) (!Znovu)
     (elif (> O 0) (!Hlas "Další úroveň odemknete výhrou" 2)))
   (else (!Hlas "Úroveň změníte na začátku souboje" 2))))

; postaví hráče na jeho konec arény a proti němu dalšího soupeře
(fn Postav
  (bind _h (cast `/Game/Klani/Souboj/BP_Bojovnik` (GameplayStatics.GetPlayerPawn 0)))
  (= Hrac _h)
  (bind _s (|SpawnActorFromClass :Class "/Game/Klani/Souboj/BP_Souper.BP_Souper_C" :SpawnTransform (K.MakeTransform (330.0 0.0 95.0) (struct :Yaw 180.0) (1 1 1)) :CollisionHandlingOverride "AlwaysSpawn"))
  (= Souper _s)
  (switch int (mod $Kolo @KOLIK@) @SOUPERI@ (:Default _))
  (bind _tv (!Tvrdost))
  (`/Game/Klani/Souboj/BP_Souper.Ztizit` _s _tv)
  ; kratší okno na dokonalý kryt a dražší obyčejný kryt: na vyšší obtížnosti nestačí kryt jen držet
  (=> _h Okno (- 0.34 (* 0.13 _tv)))
  (=> _h KrytCena (+ 1.0 (* 0.8 _tv)))
  ; každé další kolečko turnaje je o něco tužší
  (=> _s ZivotMax (* #_s.ZivotMax (+ 1.0 (* 0.2 (K.Conv_IntToDouble (/ $Kolo @KOLIK@))))))
  (=> _s Zivot #_s.ZivotMax)
  (=> _s KoloOd NOW)
  (=> _s Cil _h)
  (=> _h Cil _s)
  (`/Game/Klani/Souboj/BP_Bojovnik.Oblec` _s))

; poslední rána: scénu zakončení vede BP_Zaver
(event self.ReceiveTick (params (DeltaSeconds))
  (if (and (ok $Hrac) (ok $Souper))
    (if (and $Hrac>VZaveru (not (ok $Zaver)))
      (bind _z (|SpawnActorFromClass :Class "/Game/Klani/Souboj/BP_Zaver.BP_Zaver_C" :SpawnTransform (K.MakeTransform (0.0 0.0 150.0) (struct :Yaw 0.0) (1 1 1)) :CollisionHandlingOverride "AlwaysSpawn"))
      (= Zaver _z)
      (if (== $Hrac>Stav 10) (`/Game/Klani/Souboj/BP_Zaver.Zacni` _z $Souper $Hrac)
       (else (`/Game/Klani/Souboj/BP_Zaver.Zacni` _z $Hrac $Souper))))))

; pro fotky při ladění: kamera zblízka na obličej hráče (Koho 0) nebo soupeře (1), Uhel ve stupních od pohledu zepředu
(fn Portret (params (Koho :type <I>) (Uhel :type <F>)) (locals (Kdo :type <BOJ>) (Hlava :type "Vector Structure") (Odkud :type "Vector Structure"))
  (% Kdo (select int Koho :0 $Hrac :1 $Souper :!type "/Game/Klani/Souboj/BP_Bojovnik Object Reference"))
  (if (ok %Kdo)
    (% Hlava (+ (SceneComponent.GetSocketLocation (`/Game/Klani/Souboj/BP_Bojovnik.Mesh` %Kdo) "head") (K.MakeVector 0.0 0.0 4.0)))
    (% Odkud (+ %Hlava (K.RotateAngleAxis (* (Actor.GetActorForwardVector %Kdo) 80.0) Uhel (0.0 0.0 1.0))))
    (bind _p (|SpawnActorFromClass :Class "/Game/Klani/Souboj/BP_Zaver.BP_Zaver_C" :SpawnTransform (K.MakeTransform %Odkud (K.FindLookAtRotation %Odkud %Hlava) (1 1 1)) :CollisionHandlingOverride "AlwaysSpawn"))
    (CameraComponent.SetFieldOfView (`/Game/Klani/Souboj/BP_Zaver.Kamera` _p) 32.0)
    (PlayerController.SetViewTargetWithBlend (GameplayStatics.GetPlayerController 0) :NewViewTarget _p :BlendTime 0.0 :BlendFunc "VTBlend_Linear" :BlendExp 0.0 :bLockOutgoing false)))

; po výhře další úroveň, po prohře stejná znovu; aréna se nenačítá znovu, takže zůstane i zvolený pohled
(fn DalsiKolo
  (if (ok $Hrac)
    (if (!= $Hrac>Stav 10) (= Kolo (+ $Kolo 1)) (= Vyher (+ $Vyher 1)) (= Nejvys (K.Max $Nejvys $Kolo)) (!Uloz))
    (!Znovu)))

(fn Znovu
  (if (ok $Hrac)
    (if (ok $Zaver) (`/Game/Klani/Souboj/BP_Zaver.Uklid` $Zaver))
    (if (ok $Souper) (Actor.K2_DestroyActor $Souper))
    (Actor.K2_SetActorLocationAndRotation $Hrac :NewLocation (-330.0 0.0 95.0) :NewRotation (struct :Yaw 0.0) :bTeleport true)
    (!> $Hrac Ozij)
    (!Postav)))
"""

# ---------------------------------------------------------------- obrazovka
OBRAZ_PROMENNE = "Obtiznost I 1 | Uroven I 1 | Ja HRA | On BOJ | M F 1 | UkazVydrz F 100 | UkazZivot F 100 | UkazOn F 100 | RuzeX F 960 | RuzeY F 540 | ZpravaY F 0.2"
OBRAZ_FUNKCE = ["Pruh", "Napis", "Klin", "Ukazatele"]
OBRAZ = r"""
; ukazatel: tmavý podklad, doběh ztráty a vlastní hodnota
(fn Pruh (params (X :type <F>) (Y :type <F>) (W :type <F>) (V :type <F>) (Kolik :type <F>) (Dobeh :type <F>) (Barva :type "LinearColor Structure"))
  (self.DrawRect :RectColor (struct :R 0.01 :G 0.01 :B 0.01 :A 0.62) :ScreenX (- X (* 3.0 $M)) :ScreenY (- Y (* 3.0 $M)) :ScreenW (+ W (* 6.0 $M)) :ScreenH (+ V (* 6.0 $M)))
  (self.DrawRect :RectColor (struct :R 0.55 :G 0.42 :B 0.3 :A 0.75) :ScreenX X :ScreenY Y :ScreenW (* W (K.FClamp Dobeh 0.0 1.0)) :ScreenH V)
  (self.DrawRect :RectColor Barva :ScreenX X :ScreenY Y :ScreenW (* W (K.FClamp Kolik 0.0 1.0)) :ScreenH V))

(fn Napis (params (Text :type <S>) (X :type <F>) (Y :type <F>) (Velikost :type <F>) (Barva :type "LinearColor Structure") (Velke :type <B>))
  (bind _f (select bool Velke :true "/Game/Klani/Pisma/F_Nadpis.F_Nadpis" :false "/Game/Klani/Pisma/F_Text.F_Text" :!type "Font Object Reference"))
  (bind (_tw _th) (self.GetTextSize :Text Text :Font _f :Scale (* Velikost $M)))
  (self.DrawText :Text Text :TextColor (struct :R 0.0 :G 0.0 :B 0.0 :A 0.8) :ScreenX (+ (- X (/ _tw 2.0)) (* 2.0 $M)) :ScreenY (+ Y (* 2.0 $M)) :Font _f :Scale (* Velikost $M))
  (self.DrawText :Text Text :TextColor Barva :ScreenX (- X (/ _tw 2.0)) :ScreenY Y :Font _f :Scale (* Velikost $M)))

; jeden díl směrové růžice: zlatý = váš směr, červený = odkud letí rána, zelený = teď kryjte
(fn Klin (params (S :type <I>) (X :type <F>) (Y :type <F>) (AX :type <F>) (AY :type <F>) (BX :type <F>) (BY :type <F>) (Leti :type <I>) (Ted :type <B>)) (locals (Sila :type <F>))
  (% Sila (* $M (? (== S Leti) 6.0 (? (== S $Ja>Smer) 4.5 2.0))))
  (bind _barva (K.SelectColor (K.SelectColor (struct :R 0.06 :G 0.75 :B 0.14 :A 1.0) (struct :R 0.85 :G 0.03 :B 0.02 :A 1.0) Ted)
      (K.SelectColor (struct :R 0.95 :G 0.6 :B 0.16 :A 0.95) (struct :R 0.75 :G 0.72 :B 0.65 :A 0.3) (== S $Ja>Smer)) (== S Leti)))
  (self.DrawLine :StartScreenX (+ X (* AX $M)) :StartScreenY (+ Y (* AY $M)) :EndScreenX X :EndScreenY Y :LineColor (struct :R 0.0 :G 0.0 :B 0.0 :A 0.35) :LineThickness (+ %Sila (* 3.0 $M)))
  (self.DrawLine :StartScreenX (+ X (* BX $M)) :StartScreenY (+ Y (* BY $M)) :EndScreenX X :EndScreenY Y :LineColor (struct :R 0.0 :G 0.0 :B 0.0 :A 0.35) :LineThickness (+ %Sila (* 3.0 $M)))
  (self.DrawLine :StartScreenX (+ X (* AX $M)) :StartScreenY (+ Y (* AY $M)) :EndScreenX X :EndScreenY Y :LineColor _barva :LineThickness %Sila)
  (self.DrawLine :StartScreenX (+ X (* BX $M)) :StartScreenY (+ Y (* BY $M)) :EndScreenX X :EndScreenY Y :LineColor _barva :LineThickness %Sila))

; životy, výdrž, směrová růžice, představení soupeře a nápověda
(fn Ukazatele (params (Sx :type <F>) (Sy :type <F>))
  ; vy: vlevo dole
  (!Pruh (* 60.0 $M) (- Sy (* 82.0 $M)) (* 340.0 $M) (* 11.0 $M) (/ $Ja>Zivot $Ja>ZivotMax) (/ $UkazZivot $Ja>ZivotMax) (struct :R 0.46 :G 0.035 :B 0.025 :A 1.0))
  (!Pruh (* 60.0 $M) (- Sy (* 60.0 $M)) (* 340.0 $M) (* 6.0 $M) (/ $Ja>Vydrz 100.0) (/ $Ja>Vydrz 100.0) (struct :R 0.72 :G 0.5 :B 0.14 :A 1.0))
  (if (ok $On)
    (= UkazOn (K.FInterpTo $UkazOn $On>Zivot (GameplayStatics.GetWorldDeltaSeconds) 2.5))
    (!Napis (KismetStringLibrary.Concat_StrStr (KismetStringLibrary.Concat_StrStr $On>Titul " ") $On>Jmeno) (/ Sx 2.0) (* 28.0 $M) 0.4 (struct :R 0.82 :G 0.74 :B 0.58 :A 1.0) false)
    (!Pruh (- (/ Sx 2.0) (* 230.0 $M)) (* 74.0 $M) (* 460.0 $M) (* 9.0 $M) (/ $On>Zivot $On>ZivotMax) (/ $UkazOn $On>ZivotMax) (struct :R 0.46 :G 0.035 :B 0.025 :A 1.0))
    (!Pruh (- (/ Sx 2.0) (* 230.0 $M)) (* 91.0 $M) (* 460.0 $M) (* 4.0 $M) (/ $On>Vydrz 100.0) (/ $On>Vydrz 100.0) (struct :R 0.72 :G 0.5 :B 0.14 :A 1.0))
    ; směrová růžice na soupeřově hrudi
    (if (and (< $Ja>Stav 10) (< $On>Stav 10) (not $Ja>Volne))
      (bind _zb (!> $On Zbyva))
      (bind _leti (select bool (and (< _zb 5.0) (< $Obtiznost 3)) :true (select int $On>UtokSmer :0 1 :1 0 :2 2 :3 3) :false -1))
      (bind _ted (and (<= _zb (+ $Ja>Okno 0.02)) (< $Obtiznost 2)))
      (bind _stred (self.Project (+ (Actor.K2_GetActorLocation $On) (0 0 30)) true))
      (= RuzeX (K.FInterpTo $RuzeX (.x _stred) (GameplayStatics.GetWorldDeltaSeconds) 14.0))
      (= RuzeY (K.FInterpTo $RuzeY (.y _stred) (GameplayStatics.GetWorldDeltaSeconds) 14.0))
      (!Klin 0 (+ $RuzeX (* 48.0 $M)) $RuzeY -13.0 -15.0 -13.0 15.0 _leti _ted)
      (!Klin 1 (- $RuzeX (* 48.0 $M)) $RuzeY 13.0 -15.0 13.0 15.0 _leti _ted)
      (!Klin 2 $RuzeX (- $RuzeY (* 48.0 $M)) -15.0 13.0 15.0 13.0 _leti _ted)
      (!Klin 3 $RuzeX (+ $RuzeY (* 48.0 $M)) -15.0 -13.0 15.0 -13.0 _leti _ted)))
  ; nápověda, když jsou bojovníci u sebe
  (if (and (ok $On) (not $Ja>Volne) (< $Ja>Stav 10))
    (if (and (< $On>Stav 10) (< (Actor.GetHorizontalDistanceTo $Ja $On) 155.0))
      (!Napis (select bool (`/Game/Klani/Souboj/BP_Hrac.Ovladac` $Ja) :true "Y odstrčit rukou     LT + Y mečem" :false "F odstrčit rukou     G mečem" :!type "String") (/ Sx 2.0) (* Sy 0.86) 0.34 (struct :R 0.82 :G 0.74 :B 0.58 :A 0.9) false)))
  (= ZpravaY 0.2)
  (if (ok $On)
    (if (< (- NOW $On>KoloOd) 6.0)
      (= ZpravaY 0.48)
      (self.DrawRect :RectColor (struct :R 0.0 :G 0.0 :B 0.0 :A 0.45) :ScreenX (- (/ Sx 2.0) (* 330.0 $M)) :ScreenY (- (* Sy 0.42) (* 4.0 $M)) :ScreenW (* 660.0 $M) :ScreenH (* 40.0 $M))
      (!Napis (KismetStringLibrary.Concat_StrStr (KismetStringLibrary.Concat_StrStr "Úroveň " (KismetStringLibrary.Conv_IntToString $Uroven)) (select int $Obtiznost @STUPNE@ :!type "String")) (/ Sx 2.0) (* Sy 0.16) 0.44 (struct :R 0.82 :G 0.74 :B 0.58 :A 1.0) false)
      (!Napis (select bool (`/Game/Klani/Souboj/BP_Hrac.Ovladac` $Ja) :true "křížek nahoru obtížnost     křížek do stran úroveň" :false "O obtížnost     Page Up / Page Down úroveň" :!type "String") (/ Sx 2.0) (* Sy 0.42) 0.4 (struct :R 0.92 :G 0.86 :B 0.72 :A 1.0) false)
      (!Napis $On>Jmeno (/ Sx 2.0) (* Sy 0.2) 0.95 (struct :R 0.92 :G 0.74 :B 0.42 :A 1.0) true)
      (!Napis $On>Titul (/ Sx 2.0) (* Sy 0.31) 0.42 (struct :R 0.82 :G 0.74 :B 0.58 :A 1.0) false)
      (!Napis $On>Tip (/ Sx 2.0) (* Sy 0.36) 0.36 (struct :R 0.82 :G 0.79 :B 0.7 :A 1.0) false))))

(event self.ReceiveDrawHUD (params (SizeX) (SizeY))
  (bind _hrac (cast `/Game/Klani/Souboj/BP_Hrac` (HUD.GetOwningPawn)))
  (= Ja _hrac)
  (= On #_hrac.Cil)
  (bind _rez (cast `/Game/Klani/Souboj/BP_Rezim` (GameplayStatics.GetGameMode)))
  (= Obtiznost (`/Game/Klani/Souboj/BP_Rezim.Obtiznost` _rez))
  (= Uroven (+ 1 (`/Game/Klani/Souboj/BP_Rezim.Kolo` _rez)))
  (= M (/ (K.Conv_IntToDouble SizeY) 1080.0))
  (bind _sx (K.Conv_IntToDouble SizeX))
  (bind _sy (K.Conv_IntToDouble SizeY))
  (= UkazZivot (K.FInterpTo $UkazZivot $Ja>Zivot (GameplayStatics.GetWorldDeltaSeconds) 2.5))
  (if (not $Ja>VZaveru) (!Ukazatele _sx _sy))
  (if (< (- NOW $Ja>ZpravaCas) 1.3)
    (!Napis $Ja>Zprava (/ _sx 2.0) (* _sy $ZpravaY) 0.5 (K.SelectColor (struct :R 0.95 :G 0.62 :B 0.2 :A 1.0) (struct :R 0.8 :G 0.12 :B 0.07 :A 1.0) (== $Ja>ZpravaBarva 1)) true))
  (if (and $Ja>VZaveru (not (`/Game/Klani/Souboj/BP_Hrac.Konec` _hrac)) (not (`/Game/Klani/Souboj/BP_Hrac.Preskoc` _hrac)))
    (!Napis (select bool (`/Game/Klani/Souboj/BP_Hrac.Ovladac` _hrac) :true "A přeskočit" :false "Mezerník přeskočit" :!type "String") (/ _sx 2.0) (* _sy 0.93) 0.32 (struct :R 0.82 :G 0.74 :B 0.58 :A 0.7) false))
  (if (`/Game/Klani/Souboj/BP_Hrac.Konec` _hrac)
    (!Napis (select bool (== $Ja>Stav 10) :true "Padli jste" :false "Vítězství" :!type "String") (/ _sx 2.0) (* _sy 0.09) 1.15 (struct :R 0.92 :G 0.74 :B 0.42 :A 1.0) true)
    (!Napis (select bool (== $Ja>Stav 10) :true "R nebo A: znovu" :false (KismetStringLibrary.Concat_StrStr "R nebo A: úroveň " (KismetStringLibrary.Conv_IntToString (+ $Uroven 1))) :!type "String") (/ _sx 2.0) (* _sy 0.9) 0.42 (struct :R 0.82 :G 0.74 :B 0.58 :A 1.0) false)))
"""

# ---------------------------------------------------------------- jiskry a krev
CASTICE_PROMENNE = "Vek F 0 | Doba F 0.7 | Pocet I 0 | Krev B 0 | Semeno I 0 | Smer VEK"
CASTICE_FUNKCE = ["Vystrel", "Posun"]
CASTICE = r"""
(fn Vystrel (params (Kam :type "Vector Structure") (Krvava :type <B>))
  (= Smer (K.Normal (+ (* Kam (? Krvava 1.0 -0.6)) (K.MakeVector 0.0 0.0 (? Krvava 0.25 0.5)))))
  (= Krev Krvava)
  (= Semeno (K.RandomInteger 90000))
  (= Pocet (select bool Krvava :true 26 :false 20))
  (= Doba (? Krvava 0.9 0.5))
  (PrimitiveComponent.SetMaterial $Telo :ElementIndex 0 :Material (select bool Krvava :true "/Game/Klani/Souboj/M_Krev.M_Krev" :false "/Game/Klani/Souboj/M_Jiskra.M_Jiskra" :!type "MaterialInterface Object Reference"))
  (for _i (range $Pocet) (InstancedStaticMeshComponent.AddInstance $Telo :InstanceTransform (K.MakeTransform (0 0 0) (struct :Yaw 0.0) (0.001 0.001 0.001)))))

; dráha každé kapky se počítá přímo z času, takže není potřeba si nic pamatovat
(fn Posun (params (I :type <I>)) (locals (V :type "Vector Structure") (P :type "Vector Structure") (Tl :type <F>))
  (bind _proud (K.MakeRandomStream (+ $Semeno (* I 37))))
  (% V (* (K.RandomUnitVectorInConeInRadiansFromStream _proud $Smer (? $Krev 0.75 1.1)) (K.RandomFloatInRangeFromStream _proud (? $Krev 60.0 120.0) (? $Krev 330.0 620.0))))
  (% P (+ KDE (* %V $Vek) (K.MakeVector 0.0 0.0 (* -490.0 $Vek $Vek))))
  (% V (+ %V (K.MakeVector 0.0 0.0 (* -980.0 $Vek))))
  (% Tl (* (K.RandomFloatInRangeFromStream _proud 0.5 1.0) (- 1.0 (/ $Vek $Doba)) (? $Krev 0.022 0.006)))
  (InstancedStaticMeshComponent.UpdateInstanceTransform $Telo :InstanceIndex I
    :NewInstanceTransform (K.MakeTransform (K.MakeVector (.x %P) (.y %P) (K.FMax 0.6 (.z %P))) (K.MakeRotFromX %V) (K.MakeVector (* %Tl (? $Krev 1.8 13.0)) %Tl %Tl))
    :bWorldSpace true :bMarkRenderStateDirty (== I (- $Pocet 1)) :bTeleport true))

(event self.ReceiveTick (params (DeltaSeconds))
  (= Vek (+ $Vek DeltaSeconds))
  (if (>= $Vek $Doba) (self.K2_DestroyActor)
   (else (for _i (range $Pocet) (!Posun _i)))))
"""

# ---------------------------------------------------------------- zakončení souboje
# Poslední rána znovu a zblízka: oba hrají společně nahrané pohyby A_zaver_*, kamera je mimo hráče. Druh = směr rány (0 zprava, 1 zleva, 2 shora na klečícího, 3 bod a kopnutí).
ZAVER_PROMENNE = """
Vitez BOJ | Obet BOJ | Druh I 0 | Faze I 0 | T F 0 | Realne F 0 | Minule F 0 | DopadV F -1 | LeziV F -1 | Dopad F 0.7 | KopV F 99 | Lezi F 1.65 | Vzdal F 150
Kopnuto B 0 | Zmrazen B 0 | Jasal B 0 | A0 VEK | A1 VEK | U VEK | Bok F 1 | KU F 1.05 | KR F 310 | KH F 150 | KY F 120 | KP F 0.5 | KF F 61 | Otres F 0
"""
ZAVER_FUNKCE = ["Zacni", "Strih", "Prubeh", "Tempo", "Film", "Dojed", "Uklid"]
ZAVER_ZAKLAD = '(fn Zacni (params (Kdo :type <BOJ>) (Koho :type <BOJ>)) _)\n\n(fn Uklid _)'          # jen hlavičky, aby se na ně dalo odkázat dřív, než je hotový zbytek
_KLIP = lambda kdo: "(select int $Druh " + " ".join(f':{i} "/Game/Klani/Pohyby/A_zaver_{d}_{kdo}.A_zaver_{d}_{kdo}"' for i, d in enumerate(("sek_R", "sek_L", "shora", "bod"))) + ' :!type "AnimSequence Object Reference")'
ZAVER = r"""
(fn Zacni (params (Kdo :type <BOJ>) (Koho :type <BOJ>))
  (= Vitez Kdo) (= Obet Koho) (= Druh #Kdo.ZaverSmer)
  (= Minule (GameplayStatics.GetRealTimeSeconds))
  (GameplayStatics.SetGlobalTimeDilation :TimeDilation 0.25))

(event self.ReceiveTick (params (DeltaSeconds)) (!Prubeh DeltaSeconds))

; střih: oba se postaví proti sobě a začnou společné pohyby
(fn Strih
  (= Faze 1) (= T 0.0)
  (switch int $Druh
    (:1 (= Lezi 1.65))
    (:2 (= Dopad 0.98) (= Lezi 1.52) (= Vzdal 146.0))
    (:3 (= KopV 1.28) (= Lezi 1.92) (= Vzdal 172.0))
    (:Default (= Lezi 1.63)))
  (= U (K.Normal (* (- (Actor.K2_GetActorLocation $Obet) (Actor.K2_GetActorLocation $Vitez)) (1 1 0))))
  (= A0 (Actor.K2_GetActorLocation $Vitez))
  (= A1 (+ (* (Actor.K2_GetActorLocation $Obet) (1 1 0)) (* $U (* -1.0 $Vzdal)) (* $A0 (0 0 1))))
  ; kamera z té strany, kde je v aréně víc místa
  (= Bok (? (< (K.VSize (+ $A1 (K.MakeVector (* -280.0 (.y $U)) (* 280.0 (.x $U)) 0.0))) (K.VSize (+ $A1 (K.MakeVector (* 280.0 (.y $U)) (* -280.0 (.x $U)) 0.0)))) 1.0 -1.0))
  (!> $Obet Znehybni)
  (Actor.K2_SetActorRotation $Obet :NewRotation (K.MakeRotator 0.0 0.0 (.yaw (K.MakeRotFromX (* $U -1.0)))) :bTeleportPhysics true)
  (!> $Obet Prejdi 10)
  (=> $Obet PustZa (+ $Dopad 0.15))
  (!> $Vitez Zahraj @VITEZ@ 1.0 0.0 0.1 "DefaultSlot")
  (!> $Obet Zahraj @OBET@ 1.0 0.0 0.1 "DefaultSlot")
  (bind _h (cast `/Game/Klani/Souboj/BP_Bojovnik` (GameplayStatics.GetPlayerPawn 0)))
  (`/Game/Klani/Souboj/BP_Bojovnik.SkryjHlavu` _h false)
  (!Film 0.0)
  (PlayerController.SetViewTargetWithBlend (GameplayStatics.GetPlayerController 0) :NewViewTarget self :BlendTime 0.0 :BlendFunc "VTBlend_Linear" :BlendExp 0.0 :bLockOutgoing false))

(fn Prubeh (params (Dt :type <F>)) (locals (Re :type <F>) (G :type <F>))
  (% Re (K.FClamp (- (GameplayStatics.GetRealTimeSeconds) $Minule) 0.0 0.1))
  (= Minule (GameplayStatics.GetRealTimeSeconds))
  (= Realne (+ $Realne %Re))
  (if (and (ok $Vitez) (ok $Obet))
    (if (== $Faze 0) (if (>= $Realne 0.3) (!Strih))
     (else
      (= T (+ $T Dt))
      ; vítěz dojde během nápřahu na délku meče k oběti
      (if (< $DopadV 0.0)
        (% G (K.FClamp (/ $T (- $Dopad 0.15)) 0.0 1.0))
        (Actor.K2_SetActorLocationAndRotation $Vitez :NewLocation (K.VLerp $A0 $A1 (* %G %G (- 3.0 (* 2.0 %G)))) :NewRotation (K.MakeRotator 0.0 0.0 (.yaw (K.MakeRotFromX $U))) :bSweep false :bTeleport true)
        (if (>= $T $Dopad)
          (= DopadV $Realne) (= Otres 1.0)
          (!> $Obet Hraj $Obet>ZvTelo 1.0 0.95) (!> $Obet Hraj $Obet>ZvZbroj 1.0 0.9) (!> $Obet Hraj $Obet>ZvHlas 1.0 0.85) (!> $Vitez Hraj $Vitez>ZvTezky 0.7 1.0)
          (!> $Obet Castice $Vitez true (? (== $Druh 2) 10.0 (? (== $Druh 3) 35.0 58.0)))
          (!> $Obet Castice $Vitez true (? (== $Druh 2) 5.0 (? (== $Druh 3) 30.0 50.0)))))
      (if (and (not $Kopnuto) (>= $T $KopV))
        (= Kopnuto true) (= Otres 0.7)
        (!> $Obet Hraj $Obet>ZvKop 1.0 0.95) (!> $Obet Castice $Vitez true 25.0))
      (if (and (== $Faze 1) (>= $T $Lezi))
        (= Faze 2) (= LeziV $Realne) (= Otres 0.4)
        (!> $Obet Hraj $Obet>ZvPad 1.0 0.9) (!> $Obet Hraj $Obet>ZvJasot 1.0 1.0))
      (if (and (not $Zmrazen) (>= $T (+ $Lezi 0.22))) (= Zmrazen true) (!> $Obet Zmraz))
      ; vítěz zvedne meč a souboj končí
      (if (and (== $Faze 2) (not $Jasal) (> (- $Realne $LeziV) 0.45))
        (= Jasal true)
        (!> $Vitez Zahraj "/Game/Klani/Pohyby/A_vitez.A_vitez" 1.0 0.0 0.35 "DefaultSlot")
        (set `/Game/Klani/Souboj/BP_Hrac.KonecCas` (cast `/Game/Klani/Souboj/BP_Hrac` (GameplayStatics.GetPlayerPawn 0) :!pure true) NOW)
        (set `/Game/Klani/Souboj/BP_Hrac.Konec` (cast `/Game/Klani/Souboj/BP_Hrac` (GameplayStatics.GetPlayerPawn 0) :!pure true) true))
      (!Tempo)
      (!Film %Re)))))

; čas: před dopadem zpomalí, při dopadu se skoro zastaví a pak se plynule rozběhne; přeskočení ho naopak zrychlí
(fn Tempo (locals (Krat :type <F>) (Q :type <F>))
  (% Krat 1.0)
  (if (== $Faze 1)
    (if (and (`/Game/Klani/Souboj/BP_Hrac.Preskoc` (cast `/Game/Klani/Souboj/BP_Hrac` (GameplayStatics.GetPlayerPawn 0) :!pure true)) (> $Realne 0.7)) (% Krat 3.5)
     (elif (>= $DopadV 0.0)
      (% Q (- $Realne $DopadV))
      (% Krat (? (< %Q 0.09) 0.04 (? (< %Q 0.55) 0.22 (+ 0.22 (* 0.78 (K.FClamp (/ (- %Q 0.55) 0.7) 0.0 1.0))))))
      (if (== $Druh 3) (% Krat (K.FMin %Krat 0.8))))
     (elif (> $T (- $Dopad 0.23)) (% Krat 0.55))))
  (GameplayStatics.SetGlobalTimeDilation :TimeDilation %Krat))

; plynulý přejezd všech hodnot kamery: úhel, vzdálenost, výška, výška cíle, poměr mezi oběma, zorné pole
(fn Dojed (params (Re :type <F>) (V :type <F>) (Nu :type <F>) (Nr :type <F>) (Nh :type <F>) (Ny :type <F>) (Np :type <F>) (Nf :type <F>))
  (= KU (K.FInterpTo $KU Nu Re V)) (= KR (K.FInterpTo $KR Nr Re V)) (= KH (K.FInterpTo $KH Nh Re V))
  (= KY (K.FInterpTo $KY Ny Re V)) (= KP (K.FInterpTo $KP Np Re V)) (= KF (K.FInterpTo $KF Nf Re V)))

; kamera: nejdřív ze strany, po ráně zblízka, nakonec od země na vítěze
(fn Film (params (Re :type <F>)) (locals (Mezera :type <F>) (L :type "Vector Structure") (Z :type "Vector Structure") (C :type "Vector Structure") (S :type <F>))
  (% L (* (SceneComponent.GetSocketLocation $Obet>Mesh "pelvis") (1 1 0)))
  (% Mezera (K.VSize (- %L (* (Actor.K2_GetActorLocation $Vitez) (1 1 0)))))
  (if (== $Faze 2) (!Dojed Re 1.5 (+ 2.12 (* 0.05 (K.FMin 3.0 (- $Realne $LeziV)))) (K.FMax 320.0 (+ 170.0 (* 0.85 %Mezera))) 62.0 98.0 0.5 67.0)
   (elif (>= $DopadV 0.0) (!Dojed Re 2.1 (? (== $Druh 2) 1.7 1.52) (K.FMax 270.0 (+ 125.0 %Mezera)) 120.0 (? (or (== $Druh 2) (> $T (+ $Dopad 0.55))) 82.0 112.0) 0.54 60.0)
     )
   (else (!Dojed Re 2.1 1.3 295.0 142.0 (? (== $Druh 2) 102.0 120.0) 0.55 60.0)))
  (= Otres (K.FInterpTo $Otres 0.0 Re 5.0))
  (% Z (K.VLerp (* (Actor.K2_GetActorLocation $Vitez) (1 1 0)) %L $KP))
  (% S (* $Bok (K.Sin $KU)))
  (% C (+ %Z (* (- (* $U (* -1.0 (K.Cos $KU))) (K.MakeVector (* (.y $U) %S) (* -1.0 (.x $U) %S) 0.0)) $KR)))
  ; nesmí za plot
  (% C (* %C (K.FMin 1.0 (/ 1040.0 (K.FMax 1.0 (K.VSize %C))))))
  (% C (+ %C (K.MakeVector 0.0 0.0 $KH)))
  (% Z (+ %Z (K.MakeVector (* 1.2 (K.Sin (* 1.7 $Realne))) (* 1.2 (K.Sin (* 2.3 $Realne))) (+ $KY (* $Otres (K.RandomFloatInRange -3.0 3.0))))))
  (self.K2_SetActorLocationAndRotation :NewLocation %C :NewRotation (K.FindLookAtRotation %C %Z) :bSweep false :bTeleport true)
  (CameraComponent.SetFieldOfView $Kamera $KF))

(fn Uklid
  (GameplayStatics.SetGlobalTimeDilation :TimeDilation 1.0)
  (PlayerController.SetViewTargetWithBlend (GameplayStatics.GetPlayerController 0) :NewViewTarget (GameplayStatics.GetPlayerPawn 0) :BlendTime 0.0 :BlendFunc "VTBlend_Linear" :BlendExp 0.0 :bLockOutgoing false)
  (self.K2_DestroyActor))
""".replace("@VITEZ@", _KLIP("vitez")).replace("@OBET@", _KLIP("obet"))

# ---------------------------------------------------------------- pohyb postavy
ANIMACE_PROMENNE = "MinSmer F 0 | Otaceni F 0 | Bokem F 0 | Chuze F 0 | Stranou F 0 | Vzad F 0 | DoPrava F 0 | Takt F 1 | BehVaha F 0 | KrytVaha F 0 | Mrtvy B 0 | PadVpred B 0 | RychX F 0 | RychY F 0 | KrokX F 132 | Kmitu F 0 | ZeStrany B 1 | ZPrava B 1 | Shora B 0"
# Délky dvojkroků (cm) z nastroje/chuze.py: poměr rychlosti a délky kroku dává počet dvojkroků za vteřinu i míchání směrů, takže chodidla na zemi stojí
ANIMACE = r"""
(event self.BlueprintUpdateAnimation (params (DeltaTimeX))
  (bind _b (cast `/Game/Klani/Souboj/BP_Bojovnik` (AnimInstance.TryGetPawnOwner)))
  (bind _v (K.LessLess_VectorRotator (Actor.GetVelocity _b) (Actor.K2_GetActorRotation _b)))
  (= RychX (K.FInterpTo $RychX (.x _v) DeltaTimeX 14.0))
  (= RychY (K.FInterpTo $RychY (.y _v) DeltaTimeX 14.0))
  (= Vzad (K.FInterpTo $Vzad (? (< $RychX 0.0) 1.0 0.0) DeltaTimeX 9.0))
  ; otáčení na místě: nohy přešlapují za tělem, místo aby se chodidla smýkala po zemi
  (bind _smer (.yaw (Actor.K2_GetActorRotation _b)))
  (= Otaceni (K.FInterpTo $Otaceni (K.FClamp (/ (K.NormalizeAxis (- _smer $MinSmer)) (K.FMax 0.001 DeltaTimeX)) -140.0 140.0) DeltaTimeX 8.0))
  (= MinSmer _smer)
  (= Bokem (+ $RychY (* 0.4 (- $Otaceni (K.FClamp $Otaceni -14.0 14.0)))))
  (= DoPrava (K.FInterpTo $DoPrava (? (> $Bokem 0.0) 1.0 0.0) DeltaTimeX 9.0))
  (= BehVaha (K.FClamp (/ (- $RychX 185.0) 110.0) 0.0 1.0))
  (= KrokX (K.Lerp (K.Lerp 132.0 215.0 $BehVaha) 104.0 $Vzad))
  (= Kmitu (+ (/ (K.Abs $RychX) $KrokX) (/ (K.Abs $Bokem) 64.0)))
  (= Stranou (/ (/ (K.Abs $Bokem) 64.0) (K.FMax 0.02 $Kmitu)))
  (= Chuze (K.FClamp (/ $Kmitu 0.6) 0.0 1.0))
  (= Takt (* 2.0 (K.FClamp $Kmitu 0.6 2.4)))
  (= KrytVaha (K.FInterpTo $KrytVaha (? (and #_b.Kryje (== #_b.Stav 0)) 1.0 0.0) DeltaTimeX 11.0))
  ; čtyři střehy podle směru, kterým bojovník míří: boky (pravé a levé rameno), nebo osa (nad hlavou a pluh)
  (= ZeStrany (<= #_b.Smer 1)) (= ZPrava (== #_b.Smer 0)) (= Shora (== #_b.Smer 2))
  (= Mrtvy (and (== #_b.Stav 10) (not #_b.VZaveru)))
  (= PadVpred #_b.PadVpred))
"""


def _seq(jm, klip, dalsi=""):
    return f'(bind {jm} (`SequencePlayer` :`Sequence` "/Game/Klani/Pohyby/A_{klip}.A_{klip}" {dalsi}))'


_CHUZE = ':`bLoopAnimation` true :`GroupName` "Chuze" :`Method` SyncGroup :`PlayRate` (`self.Takt`)'
ANIMACE_GRAF = "(animgraph `AnimGraph`\n" + "\n".join([
    _seq("Klid", "klid", ":`bLoopAnimation` true"),
    _seq("Vpred", "chuze_vpred", _CHUZE), _seq("Beh", "beh", _CHUZE), _seq("Dozadu", "chuze_vzad", _CHUZE), _seq("Vlevo", "chuze_vlevo", _CHUZE), _seq("Vpravo", "chuze_vpravo", _CHUZE),
    "(bind Kupredu (`TwoWayBlend` :`A` Vpred :`B` Beh :`Alpha` (`self.BehVaha`) :`bAlwaysUpdateChildren` true))",
    "(bind Rovne (`TwoWayBlend` :`A` Kupredu :`B` Dozadu :`Alpha` (`self.Vzad`) :`bAlwaysUpdateChildren` true))",
    "(bind Boky (`TwoWayBlend` :`A` Vlevo :`B` Vpravo :`Alpha` (`self.DoPrava`) :`bAlwaysUpdateChildren` true))",
    "(bind Kroky (`TwoWayBlend` :`A` Rovne :`B` Boky :`Alpha` (`self.Stranou`) :`bAlwaysUpdateChildren` true))",
    "(bind Nohy (`TwoWayBlend` :`A` Klid :`B` Kroky :`Alpha` (`self.Chuze`) :`bAlwaysUpdateChildren` true))",
    # trup a ruce stojí ve střehu podle směru; v chůzi se meč nese s krokem (krok_*), v běhu se vrátí k běžnému pohybu
    *[_seq("Stoj" + z, "streh_" + z, ":`bLoopAnimation` true") for z in "RLUD"], *[_seq("Krok" + z, "krok_" + z, _CHUZE) for z in "RLUD"],
    *[f"(bind Streh{z} (`TwoWayBlend` :`A` Stoj{z} :`B` Krok{z} :`Alpha` (`self.Chuze`) :`bAlwaysUpdateChildren` true))" for z in "RLUD"],
    "(bind StrehB (`BlendListByBool` :`BlendPose_0` StrehR :`BlendPose_1` StrehL :`bActiveValue` (`self.ZPrava`) :`BlendTime` [0.34 0.34] :`BlendType` HermiteCubic))",
    "(bind StrehO (`BlendListByBool` :`BlendPose_0` StrehU :`BlendPose_1` StrehD :`bActiveValue` (`self.Shora`) :`BlendTime` [0.34 0.34] :`BlendType` HermiteCubic))",
    "(bind Strehy (`BlendListByBool` :`BlendPose_0` StrehB :`BlendPose_1` StrehO :`bActiveValue` (`self.ZeStrany`) :`BlendTime` [0.34 0.34] :`BlendType` HermiteCubic))",
    _seq("Kryty", "kryt_S", ":`bLoopAnimation` true"),                          # vyčkávací kryt; do rány jde meč pohybem parada_* (fn Parada)
    "(bind Uloz (`SaveCachedPose` :`Pose` Nohy :`CacheName` \"Nohy\"))",
    "(bind Nohy1 (`UseCachedPose` :`Cache` \"Nohy\"))", "(bind Nohy2 (`UseCachedPose` :`Cache` \"Nohy\"))",
    "(bind Nesen (`TwoWayBlend` :`A` Strehy :`B` Nohy1 :`Alpha` (`self.BehVaha`)))",
    "(bind Zvedni (`TwoWayBlend` :`A` Nesen :`B` Kryty :`Alpha` (`self.KrytVaha`)))",
    "(bind Horni (`Slot` :`Source` Zvedni :`SlotName` \"Horni\"))",
    "(bind Telo (`LayeredBoneBlend` :`BasePose` Nohy2 :`BlendPoses_0` Horni :`LayerSetup` [(struct :`BranchFilters` [(struct :`BoneName` \"spine_01\" :`BlendDepth` 2)])] :`BlendWeights` [1.0] :`bMeshSpaceRotationBlend` true))",
    "(bind Cele (`Slot` :`Source` Telo :`SlotName` \"DefaultSlot\"))",
    _seq("PadZ", "pad_vzad", ":`bLoopAnimation` false"), _seq("PadP", "pad_vpred", ":`bLoopAnimation` false"),
    "(bind Pady (`BlendListByBool` :`BlendPose_0` PadP :`BlendPose_1` PadZ :`bActiveValue` (`self.PadVpred`) :`BlendTime` [0.0 0.0]))",
    "(bind Vse (`BlendListByBool` :`BlendPose_0` Pady :`BlendPose_1` Cele :`bActiveValue` (`self.Mrtvy`) :`BlendTime` [0.12 0.2] :`ChildUpateMode` ResetChildOnActivate))",
    "(bind Vystup (`Root` :`Result` Vse))"]) + ")"


def hotovo(text):
    for a, b in list(TYPY.items()) + list(CISLA.items()):
        text = text.replace(a, str(b))
    text = text.replace("@MEC@", MEC).replace("@KOLIK@", str(len(SOUPERI))).replace("@SOUPERI@", _nastav_soupere())
    text = text.replace("@OBTIZNOSTI@", " ".join(f":{i} {t}" for i, (_, t) in enumerate(OBTIZNOSTI))).replace("@STUPNU@", str(len(OBTIZNOSTI))).replace("@STUPNE@", " ".join(f':{i} "   {j}"' for i, (j, _) in enumerate(OBTIZNOSTI)))
    text = text.replace("@DILY@", "\n".join(f'  (!Dil $D_{d} " {d} ")' for d in DILY))
    text = text.replace("@BARVY@", " ".join(f":{i} (K.MakeColor {r} {g} {b} 1.0)" for i, (r, g, b) in enumerate(oblicej.BARVY)))
    jmena = TVARE_JMENA or {t: t for t in tvary()}
    text = text.replace("@TVARE@", "\n".join(f'  (SkeletalMeshComponent.SetMorphTarget D :MorphTargetName "{jmena[t]}" :Value {v} :bRemoveZeroWeight true)' for t, v in tvary().items() if jmena.get(t)) or "  _")
    return text.replace("@HLAVA@", "\n".join(f"  (PrimitiveComponent.SetOwnerNoSee ${d} :bNewOwnerNoSee Ano)" for d in [f"D_{d}" for d in DILY_HLAVY] + ["PlnyVous"]))
