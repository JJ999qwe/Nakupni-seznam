"""Herní logika souboje ve zkráceném zápisu (viz souboj_zapis.py). Pravidla odpovídají webové hře (hra/js/combat.js).

Směry: 0 zprava, 1 zleva, 2 shora, 3 bod. Stavy: 0 střeh, 1 nápřah, 2 rána, 3 dotažení, 4 návrat, 5 odraz, 6 zásah,
7 omráčení, 8 úskok, 9 kop nebo odstrčení (Uder: 0 kop, 1 rukou, 2 mečem), 10 smrt, 11 výhra.
"""

TYPY = {"<F>": '"Float (double-precision)"', "<I>": '"Integer"', "<B>": '"Boolean"', "<S>": '"String"', "<N>": '"Name"',
        "<BOJ>": '"/Game/Klani/Souboj/BP_Bojovnik Object Reference"', "<ANI>": '"AnimSequenceBase Object Reference"',
        "<ZV>": '"Array of SoundBase Object Reference"'}

BOJOVNIK_PROMENNE = """
Zivot F 100 | ZivotMax F 100 | Vydrz F 100 | Krvaceni F 0 | Stav I 0 | Cas F 0 | Smer I 0 | UtokSmer I 0
Naprah F 0.6 | Rana F 0.13 | Silny B 0 | Drzi B 0 | Nabiji B 0 | Riposta B 0 | RipostaDo F -9 | Mistr B 0 | OdrazDlouhy B 0
Kryje B 0 | ChceKryt B 0 | KrytOd F -9 | OkDokonaly B 1 | Okno F 0.11 | PosledniSila F -9 | Kombo S  | KomboCas F -9
Bafr I -1 | BafrCas F -9 | JeHrac B 0 | Dosah F 235 | SilaRany F 1 | ZbrojSek F 0.38 | ZbrojBod F 0.2 | ZbrojTup F 0.16
Vpred F 0 | Vpravo F 0 | Beh B 0 | Volne B 0 | KopHotov B 0 | KrokDraha F 0 | PadVpred B 0 | Jmeno S  | Titul S  | Tempo F 0
Uder I 0 | Vravora F 0.4 | StrcV F 0 | StrcSmer VEK
Cil BOJ | Montaz MON | Zprava S  | ZpravaCas F -9 | ZpravaBarva I 0
ZvSvih ZV | ZvTezky ZV | ZvCink ZV | ZvDokonaly ZV | ZvZbroj ZV | ZvTelo ZV | ZvHlas ZV | ZvKrok ZV | ZvCinkani ZV | ZvPad ZV | ZvKop ZV | ZvDech ZV | ZvJasot ZV
"""

BOJOVNIK_FUNKCE = "Oblec Castice Sila Prejdi Zahraj Klid Hraj Udalost Strc Zbyva ZkusMistra Utok Kryt Uskok Kop Zranen Vykryl Hrozba Zemri Vyhodnot VyhodnotKop Odstrcen Odstrc VyhodnotStrk Ozij Pohyb Natoc Krok".split()

BOJOVNIK = r"""
(fn UserConstructionScript
  (SceneComponent.K2_AttachToComponent $Mec :Parent $Mesh :SocketName "hand_r" :LocationRule "KeepRelative" :RotationRule "KeepRelative" :ScaleRule "KeepRelative" :bWeldSimulatedBodies false)
  (SceneComponent.K2_SetRelativeLocationAndRotation $Mec :NewLocation (-12.079 1.565 -2.388) :NewRotation (struct :Pitch -7.39 :Yaw -175.126 :Roll -5.008)))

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

; vlastní tlumené barvy zbroje místo původních z balíku
(fn Oblec
  (for _i (range (PrimitiveComponent.GetNumMaterials $Mesh))
    (bind _jm (KismetSystemLibrary.GetObjectName (PrimitiveComponent.GetMaterial $Mesh _i)))
    (if (== _jm "MI_Knight2_things_top") (PrimitiveComponent.SetMaterial $Mesh :ElementIndex _i :Material "/Game/Klani/Rytir/MI_Rytir_things_top.MI_Rytir_things_top")
     (elif (== _jm "MI_Knight2_thihgs_down_shield") (PrimitiveComponent.SetMaterial $Mesh :ElementIndex _i :Material "/Game/Klani/Rytir/MI_Rytir_thihgs_down_shield.MI_Rytir_thihgs_down_shield")))))

(event self.ReceiveTick (params (DeltaSeconds))
  (!Krok DeltaSeconds))

(fn Sila (params (Kolik :type <F>))
  (= Vydrz (K.FMax 0.0 (- $Vydrz Kolik)))
  (= PosledniSila NOW))

(fn Prejdi (params (Novy :type <I>))
  (= Stav Novy)
  (= Cas 0.0))

(fn Zahraj (params (Klip :type <ANI>) (Rychlost :type <F>) (Od :type <F>) (Nabeh :type <F>) (Kam :type <N>))
  (bind _m (AnimInstance.PlaySlotAnimationAsDynamicMontage ANIM :Asset Klip :SlotNodeName Kam :BlendInTime Nabeh :BlendOutTime 0.25 :InPlayRate Rychlost :LoopCount 1 :BlendOutTriggerTime -1.0 :InTimeToStartMontageAt Od))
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
      (= UtokSmer S) (= Smer S) (= Naprah 0.13) (= Rana 0.11)
      (!Sila 8.4)
      (!Prejdi 1)
      (!Zahraj (klip sek S) 1.3 0.34 0.07 "DefaultSlot")
      (!Udalost "mistr")))
  (return %Ano))

(fn Utok (params (S :type <I>) (Tezky :type <B>) (NaprahS :type <F>) (Drz :type <B>)) (locals (Hotovo :type <B> :default false) (Od :type <F>) (Svizne :type <F>))
  (% Hotovo (>= $Stav 10))
  (if (not %Hotovo) (= Smer S))
  (if (and $JeHrac (not %Hotovo)) (bind _vyslo (!ZkusMistra S)) (if _vyslo (% Hotovo true)))
  (if (and (not %Hotovo) (not VOLNY)) (= Bafr S) (= BafrCas NOW) (% Hotovo true))
  (if (and (not %Hotovo) (< $Vydrz 6.0)) (!Udalost "dech") (% Hotovo true))
  (if (not %Hotovo)
    (= Kryje false) (= Mistr false) (= Nabiji false) (= Drzi Drz) (= Silny Tezky) (= UtokSmer S)
    (= Riposta (< NOW $RipostaDo)) (= RipostaDo -9.0)
    (% Svizne (? (< $Vydrz 25.0) 0.82 1.0))
    (= Naprah (/ (* NaprahS (? (and Tezky (not $JeHrac)) 1.35 1.0) (? $Riposta 0.7 1.0)) %Svizne))
    (= Rana (/ 0.13 %Svizne))
    (!Sila (? Tezky 18.0 12.0))
    (!Prejdi 1)
    ; rychlost pohybu se dopočítá, aby čepel vyrazila přesně na konci nápřahu
    (if Tezky (!Zahraj (klip silny S) (/ 0.98 $Naprah) 0.0 0.16 "DefaultSlot")
     (else (% Od (? $JeHrac 0.1 0.0)) (!Zahraj (klip sek S) (/ (- 0.52 %Od) $Naprah) %Od (? $JeHrac 0.09 0.16) "DefaultSlot")))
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
    (!Zahraj "/Game/Klani/Pohyby/A_omracen.A_omracen" 1.0 0.0 0.1 "DefaultSlot")
   (else
    (!Prejdi 6)
    (!Zahraj (klip zasah S) (? $JeHrac 1.5 1.15) 0.0 0.05 "DefaultSlot"))))

; pro soupeře: ránu vykryl / někdo na něj útočí (hráč nic nedělá)
(fn Vykryl _)
(fn Hrozba (params (Kdo :type <BOJ>)) _)

(fn Zemri
  (= Zivot 0.0) (= Kryje false) (= ChceKryt false) (= Nabiji false)
  (= PadVpred (K.RandomBoolWithWeight 0.35))
  (!Prejdi 10)
  (AnimInstance.Montage_Stop ANIM :InBlendOutTime 0.12)
  (CharacterMovementComponent.DisableMovement $CharacterMovement)
  (PrimitiveComponent.SetCollisionEnabled $CapsuleComponent :NewType "NoCollision")
  (!Udalost "smrt"))

; dopad rány: minutí, dokonalý kryt, kryt, nebo zásah
(fn Vyhodnot (locals (Hotovo :type <B> :default false) (Sek :type <F>) (Bod :type <F>) (Tup :type <F>) (Nas :type <F>) (Rada :type <S>) (KomboNas :type <F>) (Vykryto :type <B>) (Skoda :type <F>) (Uhel :type <F>))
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
    (if (> (- NOW $KomboCas) 2.4) (= Kombo ""))
    (% Rada (KismetStringLibrary.Right (KismetStringLibrary.Concat_StrStr $Kombo (select int $UtokSmer :0 "R" :1 "L" :2 "U" :3 "D" :!type "String")) 3))
    (% KomboNas (? $Mistr 1.0 (? (== %Rada "LRU") 1.9 (? (== %Rada "RLD") 1.5 1.0))))
    (% Vykryto (and $Cil>Kryje (== $Cil>Stav 0) (not $Mistr) (< (K.Abs (.yaw (K.NormalizedDeltaRotator (K.FindLookAtRotation (Actor.K2_GetActorLocation $Cil) KDE) (Actor.K2_GetActorRotation $Cil)))) 77.0)))
    (if (and %Vykryto $Cil>OkDokonaly (<= (- NOW $Cil>KrytOd) (+ $Cil>Okno 0.02)))
      (% Hotovo true) (= Kombo "") (= OdrazDlouhy false)
      (!Prejdi 5)
      (!Zahraj "/Game/Klani/Pohyby/A_odraz.A_odraz" 1.3 0.0 0.06 "DefaultSlot")
      (!Strc $Cil 260.0)
      (=> $Cil RipostaDo (+ NOW 0.95))
      (=> $Cil Vydrz (K.FMin 100.0 (+ $Cil>Vydrz 6.0)))
      (!> $Cil Zahraj "/Game/Klani/Pohyby/A_naraz.A_naraz" 1.2 0.0 0.04 "Horni")
      (!> $Cil Castice self false 0.0)
      (!> $Cil Udalost "dokonaly")))
  (if (not %Hotovo)
    (= KomboCas NOW)
    (if (> %KomboNas 1.0) (= Kombo "") (% Nas (* %Nas %KomboNas)) (!Udalost (select bool (== %Rada "LRU") :true "hneviva" :false "zradny" :!type "String"))
     (else (= Kombo %Rada)))
    (% Skoda (* 0.84 %Nas (? (== $UtokSmer 2) 1.08 1.0) (+ (* %Sek (- 1.0 $Cil>ZbrojSek)) (* %Bod (- 1.0 $Cil>ZbrojBod)) (* %Tup (- 1.0 $Cil>ZbrojTup)))))
    (if (and %Vykryto (<= %KomboNas 1.0))
      ; obyčejný kryt: čepel se odrazí a obránce stojí výdrž
      (AnimInstance.Montage_SetPlayRate ANIM :Montage $Montaz :NewPlayRate -0.55)
      (!> $Cil Sila (* (+ %Sek %Bod %Tup) %Nas (? $Silny 1.25 0.95) (? $Cil>JeHrac 1.0 0.58)))
      (=> $Cil Zivot (- $Cil>Zivot (* %Skoda 0.07)))
      (!> $Cil Strc self (? $Silny 420.0 220.0))
      (if (<= $Cil>Zivot 0.0) (!> $Cil Zemri)
       (elif (<= $Cil>Vydrz 0.0) (!> $Cil Zranen $UtokSmer true) (!> $Cil Udalost "prolomeno"))
       (else (!> $Cil Zahraj "/Game/Klani/Pohyby/A_naraz.A_naraz" 1.1 0.0 0.04 "Horni") (!> $Cil Castice self false 0.0) (!> $Cil Udalost "kryt") (!> $Cil Vykryl)))
     (else
      (=> $Cil Zivot (- $Cil>Zivot (* %Skoda (? (== $Cil>Stav 7) 1.25 1.0))))
      (=> $Cil Krvaceni (+ $Cil>Krvaceni (? (== $UtokSmer 3) (? (> %KomboNas 1.0) 6.5 1.5) 0.0)))
      (!> $Cil Sila 6.0)
      (!> $Cil Strc self (? (or $Silny $Mistr) 480.0 260.0))
      (!> $Cil Udalost "zasah")
      (!> $Cil Castice self true (? (== $UtokSmer 2) 58.0 (? (== $UtokSmer 3) 20.0 36.0)))
      (!Udalost "trefa")
      (if (<= $Cil>Zivot 0.0) (!> $Cil Zemri) (!Udalost "vitezstvi")
       (else (!> $Cil Zranen $UtokSmer $Mistr)))))))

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
  (= Zivot $ZivotMax) (= Vydrz 100.0) (= Krvaceni 0.0) (= StrcV 0.0) (= ChceKryt false) (= Kryje false) (= Kombo "") (= Bafr -1)
  (CharacterMovementComponent.SetMovementMode $CharacterMovement :NewMovementMode "MOVE_Walking")
  (PrimitiveComponent.SetCollisionEnabled $CapsuleComponent :NewType "QueryAndPhysics")
  (!Klid 0.1))

(fn Pohyb (params (Dt :type <F>)) (locals (Mezera :type <F>))
  (switch int $Stav
    (:0 (= Tempo (? $Kryje 135.0 (? (and $Beh (> $Vpred 0.2)) 370.0 210.0))))
    (:1 (= Tempo 120.0))
    (:2 (= Tempo 60.0))
    (:3 (= Tempo 50.0))
    (:4 (= Tempo 140.0))
    (:Default (= Tempo 0.0)))
  (if (> $Tempo 0.0)
    (set `CharacterMovementComponent.MaxWalkSpeed` $CharacterMovement $Tempo)
    (self.AddMovementInput :WorldDirection (self.GetActorForwardVector) :ScaleValue $Vpred)
    (self.AddMovementInput :WorldDirection (self.GetActorRightVector) :ScaleValue $Vpravo))
  ; výpad: v nápřahu a při ráně dokročí k soupeři na dosah
  (if (and (ok $Cil) (or (== $Stav 1) (== $Stav 2)))
    (% Mezera (- (self.GetHorizontalDistanceTo $Cil) (* $Dosah 0.74)))
    (if (and (> %Mezera 0.0) (< %Mezera 200.0) (< $Cil>Stav 10))
      (self.K2_AddActorWorldOffset :DeltaLocation (* (self.GetActorForwardVector) (* Dt (K.FMin 170.0 (* 3.0 %Mezera)))) :bSweep true)))
  ; k odstrčení přikročí tělo na tělo
  (if (and (ok $Cil) (== $Stav 9) (> $Uder 0) (not $KopHotov))
    (% Mezera (- (self.GetHorizontalDistanceTo $Cil) 100.0))
    (if (> %Mezera 0.0) (self.K2_AddActorWorldOffset :DeltaLocation (* (self.GetActorForwardVector) (* Dt (K.FMin 260.0 (* 12.0 %Mezera)))) :bSweep true)))
  ; odstrčený couvá, tlak rychle doznívá
  (if (> $StrcV 8.0)
    (self.K2_AddActorWorldOffset :DeltaLocation (* $StrcSmer (* Dt $StrcV)) :bSweep true)
    (= StrcV (* $StrcV (K.FMax 0.0 (- 1.0 (* 7.0 Dt))))))
  (= KrokDraha (+ $KrokDraha (* Dt (K.VSize (self.GetVelocity)))))
  (if (and (> $KrokDraha 82.0) (< $Stav 10)) (= KrokDraha 0.0) (!Udalost "krok")))

; čelem k soupeři; při ráně už směr neopravuje, aby se dalo uhnout
(fn Natoc (params (Dt :type <F>))
  (if (and (ok $Cil) (not $Volne) (< $Stav 10) (!= $Stav 2) (!= $Stav 3))
    (self.K2_SetActorRotation :NewRotation (K.RInterpTo (self.K2_GetActorRotation) (K.MakeRotator 0.0 0.0 (.yaw (K.FindLookAtRotation KDE (Actor.K2_GetActorLocation $Cil)))) Dt (? (== $Stav 0) 9.0 5.0)))))

(fn Krok (params (Dt :type <F>)) (locals (B :type <I>))
  (= Cas (+ $Cas Dt))
  (if (< $Stav 10)
    (if (> (- NOW $PosledniSila) 0.7) (= Vydrz (+ $Vydrz (* Dt (? $Kryje 6.0 19.0)))))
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
        (if (and $Nabiji (>= $Cas $Naprah)) (AnimInstance.Montage_SetPlayRate ANIM :Montage $Montaz :NewPlayRate 0.05))
        (if (>= $Cas (+ $Naprah (? $Nabiji 0.3 0.0)))
          (if $Nabiji (= Nabiji false) (= Silny true) (!Sila 6.0))
          (!Prejdi 2)
          (AnimInstance.Montage_SetPlayRate ANIM :Montage $Montaz :NewPlayRate (/ 0.13 $Rana))
          (!Udalost "svih")))
      (:2 (if (>= $Cas $Rana) (!Prejdi 3) (!Vyhodnot)))
      (:3 (if (>= $Cas 0.18) (!Prejdi 4) (= Mistr false)))
      (:4 (if (>= $Cas (? $JeHrac 0.28 0.36)) (!Klid 0.3)))
      (:5 (if (>= $Cas (? $OdrazDlouhy 0.75 0.6)) (!Klid 0.25)))
      (:6 (if (>= $Cas $Vravora) (!Klid 0.25)))
      (:7 (if (>= $Cas 1.15) (!Klid 0.3)))
      (:8 (if (>= $Cas 0.42) (!Klid 0.25)))
      (:9
        (if (and (not $KopHotov) (>= $Cas (? (== $Uder 2) 0.26 (? (== $Uder 1) 0.17 0.2)))) (= KopHotov true) (if (== $Uder 0) (!VyhodnotKop) (else (!VyhodnotStrk))))
        (if (and (== $Stav 9) (>= $Cas (? (== $Uder 2) 0.7 (? (== $Uder 1) 0.46 0.5)))) (!Klid 0.25)))
      (:Default _))
    (if (and (>= $Bafr 0) VOLNY)
      (% B $Bafr)
      (= Bafr -1)
      (if (< (- NOW $BafrCas) 0.4) (!Utok %B false 0.3 $Drzi)))
    (if (and $ChceKryt VOLNY (not $Kryje)) (!Kryt true))
    (!Natoc Dt)
    (!Pohyb Dt)))
"""

# ---------------------------------------------------------------- soupeř
SOUPER_PROMENNE = """
Cd F 1.5 | Strana F 1 | StranaCas F 1 | Odstup F 60 | Odpoved I 0 | OdpovedOd F 0 | DrziKryt F 0 | Retez I 0 | Klame B 0 | Dalsi I -1 | DalsiCas F 0
Tlak F 0 | NaprahAI F 0.7 | SancKryt F 0.36 | SancDokonaly F 0.08 | SancMistr F 0 | SancUhyb F 0.1 | SancKlam F 0.08 | SancSilny F 0.15 | SancKop F 0.1
RetezMax I 2 | CdMin F 0.7 | CdMax F 1.5 | Krouzeni F 0.5 | Tesno F 0.6
"""
SOUPER_FUNKCE = ["Mysli", "Udel"]
SOUPER_PREPSANE = ["Hrozba", "Vykryl", "Zranen", "Odstrcen"]
SOUPER = r"""
(event self.ReceiveTick (params (DeltaSeconds))
  (!Mysli DeltaSeconds)
  (parent.ReceiveTick DeltaSeconds))

(fn Udel (params (S :type <I>)) (locals (Kam :type <I>) (Tezce :type <B>))
  (% Kam S)
  (if (< S 0) (% Kam (K.RandomIntegerInRange 0 3)))
  (= Klame (K.RandomBoolWithWeight $SancKlam))
  (% Tezce (and (not $Klame) (K.RandomBoolWithWeight $SancSilny)))
  (!Utok %Kam %Tezce (* $NaprahAI (K.RandomFloatInRange 0.94 1.1)) false)
  (if (== $Stav 1)
    (= Retez (- $Retez 1))
    (= Cd (? (> $Retez 0) 0.08 (K.RandomFloatInRange $CdMin $CdMax)))))

; hráč napřahuje: rozhodne se, jestli kryje, uhne nebo odpoví mistrovským úderem
(fn Hrozba (params (Kdo :type <BOJ>)) (locals (Sance :type <F>) (Hod :type <F>))
  (if (and VOLNY (< (self.GetHorizontalDistanceTo Kdo) (* #Kdo.Dosah 1.35)))
    (% Sance (K.FMin 0.78 (+ $SancKryt (* $Tlak 0.13) (? (== $Smer (select int #Kdo.UtokSmer :0 1 :1 0 :2 2 :3 3)) 0.22 -0.08))))
    (if (K.RandomBoolWithWeight $SancUhyb) (= Odpoved 3)
     (elif (K.RandomBoolWithWeight %Sance)
      (% Hod (K.RandomFloat))
      (= Odpoved (select bool (< %Hod $SancMistr) :true 4 :false (select bool (< %Hod (+ $SancMistr $SancDokonaly)) :true 2 :false 1)))))
    (= OdpovedOd (+ NOW (K.RandomFloatInRange 0.1 0.22)))))

(fn Vykryl
  (if (and (> $Vydrz 26.0) (K.RandomBoolWithWeight 0.55)) (= Cd (K.FMin $Cd (K.RandomFloatInRange 0.02 0.16)))))

(fn Zranen (params (S :type <I>) (Omracen :type <B>))
  (parent.Zranen S Omracen)
  (= Tlak (+ $Tlak 1.0)) (= Odpoved 0) (= Dalsi -1) (= DrziKryt 0.0)
  (= Cd (K.FMax $Cd 0.25)))

(fn Odstrcen (params (Od :type <BOJ>) (Mecem :type <B>))
  (parent.Odstrcen Od Mecem)
  (= Odpoved 0) (= Dalsi -1) (= Klame false) (= DrziKryt 0.0) (= ChceKryt false)
  (= Cd (K.FMax $Cd 0.25)))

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
        (if (and (!= $Cil>Stav 1) (!= $Cil>Stav 2)) (= Odpoved 0) (!Kryt false)
         (else
          (switch int $Odpoved
            (:1 (if (and (>= NOW $OdpovedOd) (not $Kryje)) (!Kryt true)))
            (:2 (if (and (< %Za 0.1) (not $Kryje)) (!Kryt true)))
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
        (= Odstup (? (K.RandomBoolWithWeight 0.16) -80.0 (K.RandomFloatInRange 10.0 75.0)))
        (= Smer (K.RandomIntegerInRange 0 2)))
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
      ; útok
      (if (and (== $Stav 0) (== $Odpoved 0) (<= $DrziKryt 0.0))
        (= Cd (- $Cd (* Dt (? (< NOW $RipostaDo) 4.0 1.0))))
        (if (>= $Dalsi 0)
          (if (>= NOW $DalsiCas) (% Za (K.Conv_IntToDouble $Dalsi)) (= Dalsi -1) (if (< %Dal (* $Dosah 1.18)) (!Udel (K.FTrunc %Za))))
         (elif (and (<= $Cd 0.0) (not %Unaven))
          (= Vpred 1.0)
          (if (< %Dal (* $Dosah 1.15))
            (!Kryt false)
            (if (and (< %Dal 180.0) (K.RandomBoolWithWeight (* $SancKop (? $Cil>Kryje 2.2 0.5)))) (!Kop) (= Cd 0.35)
             (else (if (<= $Retez 0) (= Retez (K.RandomIntegerInRange 1 $RetezMax))) (!Udel -1)))))))
      ; klam: ránu stáhne a vzápětí udeří odjinud
      (if (and (== $Stav 1) $Klame (> $Cas (* $Naprah 0.62)))
        (= Klame false) (!Kryt true) (!Kryt false)
        (= Dalsi (K.RandomIntegerInRange 0 3)) (= DalsiCas (+ NOW 0.06)))))))
"""

# ---------------------------------------------------------------- hráč
HRAC_PROMENNE = """
MysX F 0 | MysY F 0 | PohledX F 0 | PohledY F 0 | Otres F 0 | StojDo F -9 | ZOci B 0 | Ovladac B 0 | Zkouska B 0 | Konec B 0 | KonecCas F 0 | OciPosun VEK
"""
HRAC_FUNKCE = ["Ovladani", "Kamerovani", "Zastav", "Ohlas", "PrepniOci"]
HRAC_PREPSANE = ["Udalost"]
PC = "(GameplayStatics.GetPlayerController 0)"
HRAC = r"""
(fn Ohlas (params (Text :type <S>) (Barva :type <I>)) (= Zprava Text) (= ZpravaCas NOW) (= ZpravaBarva Barva))

; krátké zastavení času při dopadu dodá ráně váhu
(fn Zastav (params (Sekund :type <F>) (Sila :type <F>))
  (= Otres (K.FMax $Otres Sila))
  (= StojDo (+ (GameplayStatics.GetRealTimeSeconds) Sekund))
  (GameplayStatics.SetGlobalTimeDilation :TimeDilation 0.06))

(fn Udalost (params (Co :type <S>))
  (parent.Udalost Co)
  (switch string Co
    (:kryt (!Zastav 0.03 0.6))
    (:dokonaly (!Zastav 0.07 0.7) (!Ohlas "Dokonalý kryt" 1))
    (:mistr (!Zastav 0.08 0.8) (!Ohlas "Mistrovský úder" 1))
    (:prolomeno (!Zastav 0.06 1.4) (!Ohlas "Došla vám výdrž" 2))
    (:zasah (!Zastav 0.06 1.6))
    (:trefa (!Zastav 0.06 0.7))
    (:kop (!Zastav 0.04 1.2))
    (:strkruka (!Zastav 0.04 1.1))
    (:strkmec (!Zastav 0.06 1.5))
    (:tlak (!Zastav 0.04 0.7))
    (:hneviva (!Ohlas "Hněvivá rána" 1))
    (:zradny (!Ohlas "Zrádný bod" 1))
    (:dech (!Ohlas "Nemáte dech" 2))
    (:smrt (= Konec true) (= KonecCas NOW))
    (:vitezstvi (= Konec true) (= KonecCas NOW))
    (:Default _)))

(event self.ReceiveTick (params (DeltaSeconds))
  (if (and (> $StojDo 0.0) (> (GameplayStatics.GetRealTimeSeconds) $StojDo)) (= StojDo -9.0) (GameplayStatics.SetGlobalTimeDilation :TimeDilation 1.0))
  (if (not $Zkouska) (!Ovladani DeltaSeconds))
  (parent.ReceiveTick DeltaSeconds)
  (!Kamerovani DeltaSeconds))

(fn Ovladani (params (Dt :type <F>)) (locals (X :type <F>) (Y :type <F>) (RX :type <F>) (RY :type <F>))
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
    (= MysX (+ (* $MysX 0.86) _mx))
    (= MysY (+ (* $MysY 0.86) _my))
    (= PohledX (K.FClamp (+ $PohledX (* _mx 0.35)) -7.0 7.0))
    (= PohledY (K.FClamp (+ $PohledY (* _my 0.3)) -5.0 5.0))
    (if (> (+ (K.Abs $MysX) (K.Abs $MysY)) 1.3)
      (if (> (K.Abs $MysX) (K.Abs $MysY)) (= Smer (select bool (> $MysX 0.0) :true 0 :false 1))
       (else (= Smer (select bool (> $MysY 0.0) :true 2 :false 3))))
      (= MysX 0.0) (= MysY 0.0))
    (if (> (+ (K.Abs %RX) (K.Abs %RY)) 0.55)
      (= Ovladac true)
      (if (> (K.Abs %RX) (K.Abs %RY)) (= Smer (select bool (> %RX 0.0) :true 0 :false 1))
       (else (= Smer (select bool (> %RY 0.0) :true 2 :false 3))))))))

(fn PrepniOci
  (= ZOci (not $ZOci))
  (if $ZOci
    (SkinnedMeshComponent.HideBoneByName $Mesh :BoneName "head" :PhysBodyOption "PBO_None")
    (set `SpringArmComponent.TargetArmLength` $Rameno 0.0)
    (set `SpringArmComponent.SocketOffset` $Rameno (-4.0 0.0 13.0))
    (set `SpringArmComponent.bEnableCameraLag` $Rameno false)
    (= OciPosun (- (SceneComponent.GetSocketLocation $Mesh "head") (SceneComponent.K2_GetComponentLocation $Rameno)))
    (CameraComponent.SetFieldOfView $Kamera 94.0)
   (else
    (SkinnedMeshComponent.UnHideBoneByName $Mesh :BoneName "head")
    (set `SpringArmComponent.TargetArmLength` $Rameno 255.0)
    (set `SpringArmComponent.SocketOffset` $Rameno (0.0 72.0 16.0))
    (set `SpringArmComponent.TargetOffset` $Rameno (0.0 0.0 0.0))
    (set `SpringArmComponent.bEnableCameraLag` $Rameno true)
    (CameraComponent.SetFieldOfView $Kamera 76.0))))

(fn Kamerovani (params (Dt :type <F>))
  (= Otres (K.FInterpTo $Otres 0.0 Dt 7.0))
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
  (SceneComponent.K2_SetRelativeRotation $Kamera :NewRotation (K.MakeRotator (* $Otres (K.RandomFloatInRange -1.2 1.2)) (* $Otres (K.RandomFloatInRange -0.8 0.8)) (* $Otres (K.RandomFloatInRange -0.8 0.8)))))

(event `Key|LeftMouseButton` (:Pressed (= Ovladac false) (!Utok $Smer false 0.3 true)) (:Released (= Drzi false)))
(event `Key|RightMouseButton` (:Pressed (= Ovladac false) (!Kryt true)) (:Released (!Kryt false)))
(event `Key|Q` (:Pressed (!Kryt true)) (:Released (!Kryt false)))
(event `Key|E` (:Pressed (!Kop)))
(event `Key|SpaceBar` (:Pressed (!Uskok $Vpravo $Vpred)))
; F odstrčí rukou (v krytu mečem), G mečem
(event `Key|F` (:Pressed (= Ovladac false) (!Odstrc $ChceKryt)))
(event `Key|G` (:Pressed (= Ovladac false) (!Odstrc true)))
(event `Key|V` (:Pressed (!PrepniOci)))
(event `Key|Right` (:Pressed (!Utok 0 false 0.3 true)) (:Released (= Drzi false)))
(event `Key|Left` (:Pressed (!Utok 1 false 0.3 true)) (:Released (= Drzi false)))
(event `Key|Up` (:Pressed (!Utok 2 false 0.3 true)) (:Released (= Drzi false)))
(event `Key|Down` (:Pressed (!Utok 3 false 0.3 true)) (:Released (= Drzi false)))
; ovladač Xbox jako v KCD2: RT útok, LT kryt, B úskok, X kop, Y odstrčit (s LT mečem), L3 běh, R3 navázat soupeře, RB odpoutat se, křížek dolů pohled z očí
(event `Key|Gamepad_RightTrigger` (:Pressed (= Ovladac true) (!Utok $Smer false 0.3 true)) (:Released (= Drzi false)))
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
(event `Key|Gamepad_FaceButton_Bottom` (:Pressed (if (and $Konec (> (- NOW $KonecCas) 1.5)) (`/Game/Klani/Souboj/BP_Rezim.DalsiKolo` (cast `/Game/Klani/Souboj/BP_Rezim` (GameplayStatics.GetGameMode) :!pure true)))))
""".replace("@PC@", PC)

# ---------------------------------------------------------------- pravidla kola
REZIM_PROMENNE = "Kolo I 0 | Vyher I 0 | Hrac BOJ | Souper BOJ"
REZIM_FUNKCE = ["DalsiKolo", "Postav"]
# jméno, titul, výstroj 1-3, život, nápřah, prodlevy, kryt, dokonalý, mistr, úhyb, klam, silný, kop, série, zbroj proti seku/bodu/tupému
SOUPERI = [
    ("Vávra z Podlesí", "Zbrojnoš", 1, 70, .82, 1.0, 1.9, .22, .02, 0, .04, 0, .1, .05, 1, .1, .06, .22),
    ("Jindra Sokol", "Zeman", 2, 90, .68, .7, 1.5, .36, .08, 0, .2, .08, .1, .08, 2, .38, .2, .16),
    ("Bořek z Havraní", "Rytíř", 3, 115, .6, .45, 1.1, .42, .15, .04, .12, .28, .18, .18, 3, .45, .3, .17),
]
_POLE = "Jmeno Titul _ ZivotMax NaprahAI CdMin CdMax SancKryt SancDokonaly SancMistr SancUhyb SancKlam SancSilny SancKop RetezMax ZbrojSek ZbrojBod ZbrojTup".split()


def _nastav_soupere():
    radky = []
    for i, s in enumerate(SOUPERI):
        n = []
        for pole, h in zip(_POLE, s):
            if pole == "_":
                n.append(f'(SkeletalMeshComponent.SetSkeletalMeshAsset (`/Game/Klani/Souboj/BP_Bojovnik.Mesh` _s) "/Game/Knight2/Mesh/Full/SK_Knight2_skin_{h}.SK_Knight2_skin_{h}")')
                continue
            trida = "BP_Bojovnik" if pole in ("Jmeno", "Titul", "ZivotMax") or pole.startswith("Zbroj") else "BP_Souper"
            hod = f'"{h}"' if isinstance(h, str) else str(h) if pole == "RetezMax" else str(float(h))
            n.append(f"(set `/Game/Klani/Souboj/{trida}.{pole}` _s {hod})")
        radky.append(f"(:{i} " + " ".join(n) + ")")
    return "\n".join(radky)


REZIM = r"""
(event self.ReceiveBeginPlay
  (bind _ukazky (GameplayStatics.GetAllActorsWithTag :Tag "Ukazka"))
  (for _u _ukazky (Actor.K2_DestroyActor _u))
  (GameplayStatics.PlaySound2D :Sound "/Game/Klani/Zvuky/S_dav_1.S_dav_1" :VolumeMultiplier 0.35)
  (GameplayStatics.PlaySound2D :Sound "/Game/Klani/Zvuky/S_vitr_1.S_vitr_1" :VolumeMultiplier 0.3)
  (GameplayStatics.PlaySound2D :Sound "/Game/Klani/Zvuky/S_roh_1.S_roh_1" :VolumeMultiplier 0.5)
  (!Postav))

; postaví hráče na jeho konec arény a proti němu dalšího soupeře
(fn Postav
  (bind _h (cast `/Game/Klani/Souboj/BP_Bojovnik` (GameplayStatics.GetPlayerPawn 0)))
  (= Hrac _h)
  (bind _s (|SpawnActorFromClass :Class "/Game/Klani/Souboj/BP_Souper.BP_Souper_C" :SpawnTransform (K.MakeTransform (330.0 0.0 95.0) (struct :Yaw 180.0) (1 1 1)) :CollisionHandlingOverride "AlwaysSpawn"))
  (= Souper _s)
  (switch int (mod $Kolo 3) @SOUPERI@ (:Default _))
  ; každé další kolečko turnaje je o něco tužší
  (=> _s ZivotMax (* #_s.ZivotMax (+ 1.0 (* 0.2 (K.Conv_IntToDouble (/ $Kolo 3))))))
  (=> _s Zivot #_s.ZivotMax)
  (=> _s Cil _h)
  (=> _h Cil _s)
  (`/Game/Klani/Souboj/BP_Bojovnik.Oblec` _s))

; po výhře další soupeř, po prohře stejný znovu; aréna se nenačítá znovu, takže zůstane i zvolený pohled
(fn DalsiKolo
  (if (ok $Hrac)
    (if (< $Hrac>Stav 10) (= Kolo (+ $Kolo 1)) (= Vyher (+ $Vyher 1)))
    (if (ok $Souper) (Actor.K2_DestroyActor $Souper))
    (set `/Game/Klani/Souboj/BP_Hrac.Konec` (cast `/Game/Klani/Souboj/BP_Hrac` $Hrac :!pure true) false)
    (Actor.K2_SetActorLocationAndRotation $Hrac :NewLocation (-330.0 0.0 95.0) :NewRotation (struct :Yaw 0.0) :bTeleport true)
    (!> $Hrac Ozij)
    (!Postav)))
"""

# ---------------------------------------------------------------- obrazovka
OBRAZ_PROMENNE = "Ja HRA | On BOJ | M F 1 | UkazVydrz F 100 | UkazZivot F 100 | UkazOn F 100 | RuzeX F 960 | RuzeY F 540"
OBRAZ_FUNKCE = ["Pruh", "Napis", "Klin"]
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

(event self.ReceiveDrawHUD (params (SizeX) (SizeY))
  (bind _hrac (cast `/Game/Klani/Souboj/BP_Hrac` (HUD.GetOwningPawn)))
  (= Ja _hrac)
  (= On #_hrac.Cil)
  (= M (/ (K.Conv_IntToDouble SizeY) 1080.0))
  (bind _sx (K.Conv_IntToDouble SizeX))
  (bind _sy (K.Conv_IntToDouble SizeY))
  (= UkazZivot (K.FInterpTo $UkazZivot $Ja>Zivot (GameplayStatics.GetWorldDeltaSeconds) 2.5))
  ; vy: vlevo dole
  (!Pruh (* 60.0 $M) (- _sy (* 82.0 $M)) (* 340.0 $M) (* 11.0 $M) (/ $Ja>Zivot $Ja>ZivotMax) (/ $UkazZivot $Ja>ZivotMax) (struct :R 0.46 :G 0.035 :B 0.025 :A 1.0))
  (!Pruh (* 60.0 $M) (- _sy (* 60.0 $M)) (* 340.0 $M) (* 6.0 $M) (/ $Ja>Vydrz 100.0) (/ $Ja>Vydrz 100.0) (struct :R 0.72 :G 0.5 :B 0.14 :A 1.0))
  (if (ok $On)
    (= UkazOn (K.FInterpTo $UkazOn $On>Zivot (GameplayStatics.GetWorldDeltaSeconds) 2.5))
    (!Napis (KismetStringLibrary.Concat_StrStr (KismetStringLibrary.Concat_StrStr $On>Titul " ") $On>Jmeno) (/ _sx 2.0) (* 28.0 $M) 0.4 (struct :R 0.82 :G 0.74 :B 0.58 :A 1.0) false)
    (!Pruh (- (/ _sx 2.0) (* 230.0 $M)) (* 74.0 $M) (* 460.0 $M) (* 9.0 $M) (/ $On>Zivot $On>ZivotMax) (/ $UkazOn $On>ZivotMax) (struct :R 0.46 :G 0.035 :B 0.025 :A 1.0))
    (!Pruh (- (/ _sx 2.0) (* 230.0 $M)) (* 91.0 $M) (* 460.0 $M) (* 4.0 $M) (/ $On>Vydrz 100.0) (/ $On>Vydrz 100.0) (struct :R 0.72 :G 0.5 :B 0.14 :A 1.0))
    ; směrová růžice na soupeřově hrudi
    (if (and (< $Ja>Stav 10) (< $On>Stav 10) (not $Ja>Volne))
      (bind _zb (!> $On Zbyva))
      (bind _leti (select bool (< _zb 5.0) :true (select int $On>UtokSmer :0 1 :1 0 :2 2 :3 3) :false -1))
      (bind _ted (<= _zb (+ $Ja>Okno 0.02)))
      (bind _stred (self.Project (+ (Actor.K2_GetActorLocation $On) (0 0 30)) true))
      (= RuzeX (K.FInterpTo $RuzeX (.x _stred) (GameplayStatics.GetWorldDeltaSeconds) 14.0))
      (= RuzeY (K.FInterpTo $RuzeY (.y _stred) (GameplayStatics.GetWorldDeltaSeconds) 14.0))
      (!Klin 0 (+ $RuzeX (* 48.0 $M)) $RuzeY -13.0 -15.0 -13.0 15.0 _leti _ted)
      (!Klin 1 (- $RuzeX (* 48.0 $M)) $RuzeY 13.0 -15.0 13.0 15.0 _leti _ted)
      (!Klin 2 $RuzeX (- $RuzeY (* 48.0 $M)) -15.0 13.0 15.0 13.0 _leti _ted)
      (!Klin 3 $RuzeX (+ $RuzeY (* 48.0 $M)) -15.0 -13.0 15.0 -13.0 _leti _ted)))
  ; nápověda, když jsou bojovníci u sebe
  (if (and (ok $On) (not $Ja>Volne) (< $Ja>Stav 10))
    (if (and (< $On>Stav 10) (< (Actor.GetHorizontalDistanceTo _hrac $On) 155.0))
      (!Napis (select bool (`/Game/Klani/Souboj/BP_Hrac.Ovladac` _hrac) :true "Y odstrčit rukou     LT + Y mečem" :false "F odstrčit rukou     G mečem" :!type "String") (/ _sx 2.0) (* _sy 0.86) 0.34 (struct :R 0.82 :G 0.74 :B 0.58 :A 0.9) false)))
  (if (< (- NOW $Ja>ZpravaCas) 1.3)
    (!Napis $Ja>Zprava (/ _sx 2.0) (* _sy 0.2) 0.5 (K.SelectColor (struct :R 0.95 :G 0.62 :B 0.2 :A 1.0) (struct :R 0.8 :G 0.12 :B 0.07 :A 1.0) (== $Ja>ZpravaBarva 1)) true))
  (if (`/Game/Klani/Souboj/BP_Hrac.Konec` _hrac)
    (!Napis (select bool (>= $Ja>Stav 10) :true "Padli jste" :false "Vítězství" :!type "String") (/ _sx 2.0) (* _sy 0.3) 1.15 (struct :R 0.92 :G 0.74 :B 0.42 :A 1.0) true)
    (!Napis (select bool (>= $Ja>Stav 10) :true "R nebo A: znovu" :false "R nebo A: další soupeř" :!type "String") (/ _sx 2.0) (* _sy 0.44) 0.42 (struct :R 0.82 :G 0.74 :B 0.58 :A 1.0) false)))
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

# ---------------------------------------------------------------- pohyb postavy
ANIMACE_PROMENNE = "Chuze F 0 | Stranou F 0 | Vzad F 0 | DoPrava F 0 | Takt F 1 | KrytVaha F 0 | KrytSmer I 0 | Mrtvy B 0 | PadVpred B 0 | RychX F 0 | RychY F 0"
ANIMACE = r"""
(event self.BlueprintUpdateAnimation (params (DeltaTimeX))
  (bind _b (cast `/Game/Klani/Souboj/BP_Bojovnik` (AnimInstance.TryGetPawnOwner)))
  (bind _v (K.LessLess_VectorRotator (Actor.GetVelocity _b) (Actor.K2_GetActorRotation _b)))
  (= RychX (K.FInterpTo $RychX (.x _v) DeltaTimeX 9.0))
  (= RychY (K.FInterpTo $RychY (.y _v) DeltaTimeX 9.0))
  (= Chuze (K.FClamp (/ (+ (K.Abs $RychX) (K.Abs $RychY)) 110.0) 0.0 1.0))
  (= Stranou (/ (K.Abs $RychY) (K.FMax 1.0 (+ (K.Abs $RychX) (K.Abs $RychY)))))
  (= Vzad (K.FInterpTo $Vzad (? (< $RychX 0.0) 1.0 0.0) DeltaTimeX 10.0))
  (= DoPrava (K.FInterpTo $DoPrava (? (> $RychY 0.0) 1.0 0.0) DeltaTimeX 10.0))
  (= Takt (K.FClamp (/ (K.Sqrt (+ (* $RychX $RychX) (* $RychY $RychY))) 160.0) 0.6 2.0))
  (= KrytVaha (K.FInterpTo $KrytVaha (? (and #_b.Kryje (== #_b.Stav 0)) 1.0 0.0) DeltaTimeX 16.0))
  (= Mrtvy (== #_b.Stav 10))
  (= PadVpred #_b.PadVpred)
  ; kryt míří tam, odkud letí rána; jinak podle střehu
  (= KrytSmer (select int #_b.Smer :0 0 :1 1 :2 2 :3 0))
  (if (ok #_b.Cil)
    (bind _c #_b.Cil)
    (if (or (== #_c.Stav 1) (== #_c.Stav 2)) (= KrytSmer (select int #_c.UtokSmer :0 1 :1 0 :2 2 :3 0)))))
"""


def _seq(jm, klip, dalsi=""):
    return f'(bind {jm} (`SequencePlayer` :`Sequence` "/Game/Klani/Pohyby/A_{klip}.A_{klip}" {dalsi}))'


_CHUZE = ':`bLoopAnimation` true :`GroupName` "Chuze" :`Method` SyncGroup :`PlayRate` (`self.Takt`)'
ANIMACE_GRAF = "(animgraph `AnimGraph`\n" + "\n".join([
    _seq("Klid", "klid", ":`bLoopAnimation` true"),
    _seq("Vpred", "chuze_vpred", _CHUZE), _seq("Dozadu", "chuze_vzad", _CHUZE), _seq("Vlevo", "chuze_vlevo", _CHUZE), _seq("Vpravo", "chuze_vpravo", _CHUZE),
    "(bind Rovne (`TwoWayBlend` :`A` Vpred :`B` Dozadu :`Alpha` (`self.Vzad`) :`bAlwaysUpdateChildren` true))",
    "(bind Boky (`TwoWayBlend` :`A` Vlevo :`B` Vpravo :`Alpha` (`self.DoPrava`) :`bAlwaysUpdateChildren` true))",
    "(bind Kroky (`TwoWayBlend` :`A` Rovne :`B` Boky :`Alpha` (`self.Stranou`) :`bAlwaysUpdateChildren` true))",
    "(bind Nohy (`TwoWayBlend` :`A` Klid :`B` Kroky :`Alpha` (`self.Chuze`) :`bAlwaysUpdateChildren` true))",
    _seq("KrytR", "kryt_R", ":`bLoopAnimation` true"), _seq("KrytL", "kryt_L", ":`bLoopAnimation` true"), _seq("KrytU", "kryt_U", ":`bLoopAnimation` true"),
    "(bind Kryty (`BlendListByInt` :`BlendPose_0` KrytR :`BlendPose_1` KrytL :`BlendPose_2` KrytU :`ActiveChildIndex` (`self.KrytSmer`) :`BlendTime` [0.1 0.1 0.1]))",
    "(bind Uloz (`SaveCachedPose` :`Pose` Nohy :`CacheName` \"Nohy\"))",
    "(bind Nohy1 (`UseCachedPose` :`Cache` \"Nohy\"))", "(bind Nohy2 (`UseCachedPose` :`Cache` \"Nohy\"))",
    "(bind Zvedni (`TwoWayBlend` :`A` Nohy1 :`B` Kryty :`Alpha` (`self.KrytVaha`)))",
    "(bind Horni (`Slot` :`Source` Zvedni :`SlotName` \"Horni\"))",
    "(bind Telo (`LayeredBoneBlend` :`BasePose` Nohy2 :`BlendPoses_0` Horni :`LayerSetup` [(struct :`BranchFilters` [(struct :`BoneName` \"spine_01\" :`BlendDepth` 2)])] :`BlendWeights` [1.0] :`bMeshSpaceRotationBlend` true))",
    "(bind Cele (`Slot` :`Source` Telo :`SlotName` \"DefaultSlot\"))",
    _seq("PadZ", "pad_vzad", ":`bLoopAnimation` false"), _seq("PadP", "pad_vpred", ":`bLoopAnimation` false"),
    "(bind Pady (`BlendListByBool` :`BlendPose_0` PadP :`BlendPose_1` PadZ :`bActiveValue` (`self.PadVpred`) :`BlendTime` [0.0 0.0]))",
    "(bind Vse (`BlendListByBool` :`BlendPose_0` Pady :`BlendPose_1` Cele :`bActiveValue` (`self.Mrtvy`) :`BlendTime` [0.12 0.2] :`ChildUpateMode` ResetChildOnActivate))",
    "(bind Vystup (`Root` :`Result` Vse))"]) + ")"


def hotovo(text):
    for a, b in TYPY.items():
        text = text.replace(a, b)
    return text.replace("@SOUPERI@", _nastav_soupere())
