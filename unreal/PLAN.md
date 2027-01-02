# Rytířské klání v Unreal Engine 5.9

Cíl: realistický středověk, tlumené barvy, opotřebovaný kov, bláto, mlha, těžký pohyb. PC s RTX 5060 Ti 8 GB, 32 GB RAM a 4K monitorem, 60 snímků/s (vnitřní rozlišení kolem 1440p, dopočet TSR). Vše zdarma.
Pravidla souboje se přebírají z webové verze: `../hra/js/combat.js` (stavy, časování, komba) a `../hra/js/data.js` (zbraně, soupeři).

## Spuštění
1. Epic Games Launcher > Unreal Engine > nainstalovat 5.9.
2. Otevřít `Klani.uproject`. První start dlouho kompiluje shadery.
3. Tools > Execute Python Script: `Content/Python/vse.py` (spustí `atmosfera.py` i `materialy.py`).
4. Po stažení European Beech a Knight 2 z Fabu spustit i `Content/Python/okoli.py` (buky kolem arény, tři rytíři, tlumené barvy).
5. Ve výpisu (Output Log) nesmí být „Nenastaveno“ ani „Nepropojené uzly“.

6. Dál v tomto pořadí: `textury.py` (textury rytířů ze 4K na 2K), `mec.py` (meč), `pohyby.py` (41 pohybů), `souboj.py` (souboj, viz níž).

Skripty jde spouštět opakovaně: znovu nastaví světlo, mlhu, obraz a materiály podle hodnot v souborech, postavené věci nechají být.

Stav: první verze proběhla v UE 5.9 na PC s RTX (30. 12. 2026). Založila arénu i materiály, ale scéna byla tmavá a obarvení se neuložilo do mapy. Oprava obojího je v editoru vyzkoušená: obloha je světlá a materiály drží. Rez a bláto se ale dělaly i na dřevě, hlíně a látce, protože uzel Noise přetéká přes 1. Oříznutí šumu to v editoru opravilo.

Výkon prázdné arény na RTX 5060 Ti 8 GB (okno editoru 2552 × 1222, hra spuštěná v editoru): 8,3 ms na snímek (strop 120 snímků/s), grafika 7,2 ms, obsazeno 4,5 z 8,2 GB paměti. Paměť je hlavní omezení, textury postav držet na 2K.

S 68 buky a třemi rytíři (okno 3828 × 1833, tedy 2,25krát víc bodů): nejdřív 39,6 ms, po odlehčení stromů 17,6 ms, bez stromů 13,6 ms. Pomohl vítr jen do 22 m, stíny stromů bez přepočítávání a stromy mimo ray tracing. Obsazeno 7,6 z 8,2 GB, další na řadě jsou textury rytíře ze 4K na 2K.
První načtení modelů z Fabu trvá i přes 10 minut, editor při něm nereaguje a stahování z Fabu stojí.

Ovládání editoru zvenku: Unreal 5.9 má zapnutý vlastní MCP server na 127.0.0.1:8000. Pomocník `Saved/Claude/ue.py` v projektu na PC mu předá skript (`py ue.py skript.py`) nebo seznam volání (`py ue.py volani.json`).
Hláška „Video memory has been exhausted“ se po prvním spuštění objevila a po restartu editoru zmizela.

Po zmenšení textur a se spuštěným soubojem (30. 12. 2026, 3828 × 1833): 16 ms na snímek, nejhorší naměřený 19,3 ms, grafika 14,3 ms. Měřeno v editoru, který vedle hry kreslí i vlastní okno.

## Souboj
Hotový a hratelný: otevřít mapu `Arena` a stisknout Play. Deset soupeřů po sobě od Vávry z Podlesí po Černého hraběte, po celém turnaji mají o 20 % víc životů. Po prohře se opakuje stejný soupeř.

| Akce | Klávesnice a myš | Xbox (jako v KCD2) |
|---|---|---|
| Pohyb, běh | WASD, Shift | levá páčka, její stisk |
| Směr rány | pohyb myší | pravá páčka |
| Útok, silný útok | levé tlačítko, podržet | RT, podržet |
| Kryt | pravé tlačítko nebo Q | LT |
| Klam | kryt během nápřahu | kryt během nápřahu |
| Úskok, kop | mezerník, E | B, X |
| Odstrčit rukou (jen zblízka) | F | Y |
| Odstrčit mečem (jen zblízka) | G, nebo F v krytu | LT + Y |
| Rána rovnou do směru | šipky | |
| Volný pohled | Tab | RB, zpět stisk pravé páčky |
| Pohled z očí | V | křížek dolů |
| Další soupeř | R | A |
| Obtížnost (jen na začátku souboje) | O | křížek nahoru |
| Jiná odemčená úroveň | Page Up / Page Down | křížek do stran |

Kryt těsně před dopadem je dokonalý a soupeře odhodí.

### Úrovně a obtížnost
Každý soupeř je jedna úroveň, po deseti začíná další okruh. Výhra odemkne další, prohra opakuje stejnou. Postup se ukládá (`BP_Ulozeni`, slot `Klani`) a zkoušky ze skriptů ho nemění.

Obtížnost: Panoš (hodnoty přímo z tabulky `SOUPERI`), Rytíř (výchozí), Mistr (bez zelené nápovědy krytu), Legenda (i bez červené šipky rány, soupeře je nutné číst podle střehu). `Tvrdost` z ní a z úrovně spočítá jedno číslo, `Ztizit` podle něj soupeři přidá sílu, kryty, klamy, série a odolnost; hráči se zkrátí okno na dokonalý kryt a zdraží obyčejný. Ladí se v `OBTIZNOSTI` a `Ztizit`.

`python3 nastroje/zkouska_souboje.py obtiznost` nechá na každé obtížnosti bojovat počítačového šermíře, který kryje asi tři čtvrtiny ran (`ZAPASU=10 KROK=3`): vyhrál 68 % zápasů za Panoše, 57 % za Rytíře, 35 % za Mistra a 15 % za Legendu (2. 1. 2027). Na Legendě bez šipek to má člověk ještě těžší.

### Pohyb podle HEMA
Předlohou je německá škola dlouhého meče (Liechtenauer, popis: hema101.com a wiktenauer.com). Bojovník stojí ve střehu podle směru, kterým míří: zprava a zleva vom Tag na rameni, shora vom Tag nad hlavou, bod Pflug (pluh). Totéž dělá soupeř, takže je vidět, odkud může přijít rána. Slabší udeří ze střehu, ve kterém stojí, zkušenější jím klamou (`Pravda`).

Seky (`STREHY` a `SEKY` v `nastroje/nahraj.js`): nejdřív vyrazí ruce a čepel, pak tělo a krok, chodidlo na straně seku dopadne zároveň s ranou, rána projde prodloužením a dojede do protějšího střehu. Posun těla počítá `Pohyb` stejnou křivkou jako nahrávka. `chuze.py` k tomu dělá `krok_*`, chůzi s mečem v každém střehu (hra z ní bere trup a ruce).

Podle Joachima Meyera (1570, hema101.com) rána nekončí zastavením: když další přijde do 0,85 s, hra pustí `nav_odkud_kam`, kde meč pokračuje z dolního střehu (Wechsel) obloukem na druhou stranu, nebo kruhem přes hlavu na stejnou (`MEZI` v `nahraj.js`). Silné rány z boku vycházejí ze Zornhutu (čepel visí za záda) a silný bod z Ochsu (jílec u spánku), viz `SILNE`. Změnu střehu přehrává `zm_odkud_kam` ve slotu `Horni` (`ZmenStreh`), obě ruce drží jílec; kryt ji hned přeruší. Z boloňské školy platí pro dlouhý meč stejná zásada, rána vede ze střehu do střehu.

Přirozenost: stání ve střehu se pomalu přelévá z nohy na nohu a hrot se hýbe (`zivy` v `nahraj.js`), v seku vedou boky a předklon s koleny doznívá (`zpozd`), chodidla se neotáčejí trhnutím (`uhlad` v `prevod.py`). Ve hře se tělo do rozjezdu předkloní a při zastavení zakloní (`Nakloneni`), při otáčení na místě nohy přešlapují (`Otaceni` v `ABP_Rytir`).

Jen některé pohyby: `node nahraj.js nav,zm` a `python3 prevod.py cesta/pohyby.json nav,zm`.

Pády, omráčení, zakončení, odstrčení a `vitez` jsou s hrou vyladěné z dřívějšího nahrání. Při novém `prevod_vse.sh` se přepíšou, proto je pak vraťte z gitu; skoky v nich hladí `uhlad.py pad,omracen,zaver`.

Páčka (`SmerPacky`): stejná poloha znamená vždy stejný směr. Palec ji při tahu nahoru a dolů vychyluje do strany, proto mají svislé směry širší výseč.

Nové nahrání: `npm pack three@0.160.0`, rozbalit, `THREE=cesta/three.min.js node nahraj.js` (celé), pak `prevod_vse.sh`. `NAHLED=8 KAM=slozka` uloží i obrázky.

Kryt jde do rány: dokud nikdo neútočí, drží se meč uprostřed (`A_kryt_S`). Ve chvíli, kdy rána letí, vyrazí pohyb `A_parada_R/L/U/D` tak, aby se čepele potkaly přesně při dopadu (`fn Parada`). Obyčejný kryt pak ránu utlumí tělem, dokonalý ji odrazí stranou (`A_vykryt_*`). Když soupeř ránu stáhne, meč se vrátí. Zkouška `kryty` v `nastroje/zkouska_souboje.py` měří, o kolik se čepele minou (průměr 3 cm, nejvíc 6,4 cm).

Tempo celého souboje určuje jediné číslo `TEMPO` na začátku `souboj_logika.py` (1 = původní rychlost, teď 0,86). Náraz přibrzdí jen oba bojovníky, svět i kamera běží dál.

Chůzi, úkroky a běh počítá `nastroje/chuze.py`. Rychlost přehrání se bere z délky kroku, takže chodidla po zemi nekloužou. Když se změní délka kroku tam, musí se změnit i v `ANIMACE`. Všechny pohyby najednou přepočítá `nastroje/prevod_vse.sh`.

Plynulost: monitor má 165 Hz, hra proto drží 82,5 snímku za vteřinu, tedy každý snímek přesně dvě obnovení. Rozmazání pohybem je vypnuté (`atmosfera.py`).

Odstrčení funguje do vzdálenosti 1,5 m a přeruší soupeřův nápřah. Rukou je rychlé (dopad za 0,17 s, odsune zhruba o 80 cm), ale kryt ho ustojí. Mečem drženým napříč je pomalejší (0,26 s, zhruba o 110 cm) a rozhodí i kryt. Soupeři se občas natlačí na tělo a odstrkují taky.

Kamera v pohledu z očí jde s hlavou postavy, takže se při ráně nakloní s tělem. Polohu očí určuje `SocketOffset` ve funkci `PrepniOci`.

Celá logika je v textu, Blueprinty se z něj staví:
- `souboj_logika.py`: pravidla, soupeři, ovládání, ukazatele, jiskry a krev. Tady se ladí hodnoty.
- `souboj_zapis.py`: překlad zkráceného zápisu do jazyka, kterým Unreal zapisuje Blueprinty.
- `souboj.py`: založí `/Game/Klani/Souboj` (`BP_Bojovnik`, `BP_Hrac`, `BP_Souper`, `BP_Rezim`, `BP_Obraz`, `BP_Castice`, `ABP_Rytir`), vloží zvuky a písma. Funkce `main` potřebuje `call_tool` z MCP serveru editoru, sama z nabídky Execute Python Script nepoběží. `arena()` nastaví mapu.

Úpravy udělané ručně v těchto Blueprintech další spuštění `souboj.py` přepíše.

Pohyby: `nastroje/nahraj.js` nahraje pohyby z webové hry, `nastroje/prevod.py` je převede na kostru rytíře a sevře prsty kolem jílce. `node nahraj.js odstrc` nahraje jen odstrčení, `NAHLED=9 KAM=slozka` k tomu uloží obrázky.

Pravidla se dají vyzkoušet i bez Unrealu: `python3 nastroje/zkouska_souboje.py` odehraje odstrčení, všechna zakončení a 40 zápasů proti všem soupeřům. Po každé změně v `souboj_logika.py` je dobré ji spustit.

`py nastroje/nasad.py` všechno připravené nasadí do otevřeného editoru, odehraje zkušební souboje, vyfotí je a změří výkon (výsledky v `Saved/Claude/nasad.log`).

Připravené, v Unrealu ještě nevyzkoušené (30. 12. 2026): odstrčení, nová kamera z očí, deset soupeřů, výstroj z dílů, obličeje, zakončení, `kolbiste.py` a nové limity v `textury.py`.

`kolbiste.py` postaví kolem arény plot, domy, porost a hory z balíku Medieval Village (`nastroje/vesnice.py` je z něj vybere).

Zbývá: hostina, diváci, nabídka.

### Soupeři
Tabulka `SOUPERI` v `souboj_logika.py`: hodnoty a styly z webové hry, výstroj z dílů a barva látky (`odstin`, `syt`, `jas`). Styly:

| Soupeř | Čím se liší |
|---|---|
| Vávra z Podlesí | po zásahu couvne |
| Ota Kovář | tlačí se na tělo |
| Jindra Sokol | bodá a odskakuje |
| Matouš Drvoštěp | pod 42 % života zuří, obyčejná rána ho v nápřahu nezastaví |
| Hynek Věžník | drží si odstup, zblízka odstrkuje |
| Bořek z Havraní | klame a často mění střeh |
| Mikeš Železný | blíží se schovaný v krytu |
| Jošt z Kamene | trestá minutou ránu |
| Vilém z Růžového vrchu | učí se opakovaný směr |
| Černý hrabě | učí se, trestá a pod 35 % života zuří |

Všichni zatím bojují dlouhým mečem, vlastní zbraně z webové hry čekají na pohyby.

### Výstroj
Bojovník je poskládaný z dílů `Knight2/Mesh/Parts` (seznam `DILY`), kalhoty nese hlavní Mesh a ostatní díly přebírají jeho pohyb. Tři hotové vzhledy z balíku jsou z těchto dílů (ověřeno počtem trojúhelníků a bodů):
- 1: Head_2, Hend, cloak, pants, boots, shield_down, strap_2, belt_1, belt_3
- 2: Head_2, Hend, hauberk, helmet, pants, boots, shield_down, strap_2, belt_3
- 3: Head_2, gloves, hauberk_short, cloak, helmet, hood, mask, pants, boots, shield_down, shield_top, strap_1, strap_2, belt_1 až belt_3, bag

Hráč má vzhled 3 bez masky (`HRAC_VYSTROJ`), aby byl vidět obličej.

### Obličej
Hráč je ostřílený chlap s krátkými tmavými vousy a jizvou přes obočí (`HRAC_TVAR`), tváře soupeřů jsou v tabulce `SOUPERI`.
- **Pleť:** barva z balíku je moc oranžová, `PletSyt` ji ubírá a `PletJas` ztmavuje. Platí i pro ruce.
- **Vrstva na kůži** (`oblicej.py`, materiál `M_Tvar`, Overlay Material na hlavě): strniště, krátké vlasy, jizva (1 obočí, 2 tvář, 3 nos), špína, pot podle únavy a krev podle ztraceného života.
- **Vousy** (`SM_Vousy_*`): 9 500 chloupků vyrostlých z povrchu hlavy. Druhá verze počítá s kapucí a nikde jí neprolézá. Hýbou se s kostí hlavy a s čelistí.
- **Výrazy** (`Vyraz`, `TVARE`): mrkání, pohled na soupeřův meč, soustředění, zaťaté zuby při ráně, bolest, únava. Používají 52 tvarů hlavy z balíku; jména se před zápisem srovnají se skutečnými.

Značky na tváři (oči, nos, ústa, brada) si `oblicej.py` najde sám z modelu vyvezeného do `Saved/Claude`. `nastroje/zkouska_obliceje.py` ho zkouší na volné hlavě z webové hry. Kdyby to nestačilo, další možnost je MetaHuman.

### Zakončení
Smrtící rána spustí scénu `BP_Zaver`: střih na kameru ze strany, společně nahrané pohyby obou (`A_zaver_*`), zpomalení při dopadu, pád, vítěz zvedne meč. Čtyři podoby podle směru rány: sek zprava a zleva, shora na klečícího, bod a odkopnutí. Mezerník nebo A ji přeskočí. Stejná scéna platí i pro prohru. Smrt vykrvácením nebo kopem scénu nemá.

## Kroky podle poměru efekt/práce

### 1. Světlo, mlha, barvy (hotový skript, minuty)
Hodnoty jsou nahoře v `atmosfera.py`. Ladit v pořadí: sklon slunce (-25 až -45°), Fog Density (0,008 až 0,02), barva mlhy, Exposure Bias, saturace (0,8 až 0,95). Obraz má zůstat světlý. Bez nastavené barvy mlhy vychází obzor černý.

### 2. Materiál zbroje (hotový skript, hodina ladění)
`M_Zbroj` a instance. Parametry: Rez 0 až 0,6; Drsnost_lesk/mat; Vyska_blata v cm od chodidel; Odstin.
Se skenovanou ORM texturou nastavte Drsnost_lesk i Drsnost_mat na 1, jinak bude kov moc lesklý. U postavy s počátkem u nohou dejte Stred_nad_zemi = 0.
Šum je počítaný. Až bude vzhled hotový, zapéct ho do textury a ušetřit výkon.

### 3. Zem a aréna z Megascans (odpoledne)
Fab > Quixel: bahnitá zem, prkna, kameny, sláma. Nanite zapnuto u všech pevných modelů. Zem: Landscape, dvě vrstvy (bláto, udusaná hlína), kaluže s Roughness 0,08. Decaly stop a kolejí.

### 4. Skutečný model rytíře (den)
Import FBX na kostru UE5 Manny, nebo IK Retargeter. Sloty materiálů: pláty, kroužky, látka, kůže. LOD: 100 / 50 / 20 %. Obličej pod otevřenou přilbou: MetaHuman.
Suknice a varkoč: Chaos Cloth, Max Distance 0 u pasu až 25 cm dole, Gravity Scale 1,3, Damping 0,1.

### 5. Animace s váhou (dny)
Pohyb: Max Walk Speed 170 (běh 330), Max Acceleration 500, Braking Deceleration 900, Rotation Rate 200°/s.
Útok jako Montage s root motion: nápřah 0,45 až 0,60 s, švih 0,12 s, dojezd 0,40 s; Blend In 0,12, Blend Out 0,25. Krok do dosahu řeší Motion Warping.
Zásah: Physical Animation na páteři a paži, impulz 8000 až 15000, útlum 0,25 s. Chodidla drží na zemi Foot Placement.

### 6. Efekty zásahu (den, Niagara)
Jiskry: 15 až 30 částic, život 0,2 až 0,5 s, gravitace -980, kolize s hloubkou scény. Bláto od nohou: 6 až 10 kusů. Dech: 1 oblak za 3 s.
Zastavení při zásahu: Global Time Dilation 0,05 na 0,05 s (silný zásah 0,09 s).

### 7. Kamera (půl dne)
První osoba v hlavě postavy, zorné pole 80°, výška 168 cm. Náklon do pohybu 1 až 1,5°, zpoždění za cílem Interp Speed 9.
Otřes (Perlin): 0,25 s, posun 1 až 2 cm, rotace 0,8 až 1,5°, frekvence 12 až 18. Hloubka ostrosti jen v nabídce a při smrti: f/2,8.

### 8. Zvuk (den)
MetaSounds, každý zásah ze tří vrstev: náraz, zvon kovu, hlína nebo látka. Výška ±8 %, hlasitost ±2 dB, 4 až 6 variant bez opakování.
Attenuation: vnitřní poloměr 150 cm, dosah 3000 cm. Dav jako smyčka se třemi úrovněmi nadšení. Vlastní dech a cinkání zbroje o 9 dB tišeji.

## Výkon (cíl 16,6 ms na 1440p)
**Změřeno 31. 12. s vesnickým kolbištěm:** hra v editoru ve 3828 × 1833 dřív 42 ms na snímek, teď 11 ms; samostatně přes `Hrat.bat` ve 2560 × 1440 běžně 8,8 ms, nejhorší 1 % snímků 10,3 ms, paměť grafiky 5,7 z 8,2 GB.
Sekání nedělaly modely (schování domů, buků, smrků, porostu ani hor nic nezrychlí), ale plná paměť grafiky a historie vyhlazování ve 200 %. Úspory jsou v `Config/DefaultScalability.ini`, zmenšení textur v `textury.py`.
Měří se `nasad.py vykon` (co kolik stojí), `nasad.py pamet` (paměť) a `samostatne.py` (hra bez editoru).

Orientační rozpočet: Lumen 4,5; stíny 2,5; mlha a mraky 1,5; Nanite a základ 3; obraz a TSR 2; postavy a látky 1,5 ms. Měřit `stat gpu`, `stat unit`, `ProfileGPU`.
Když nestíhá, v tomto pořadí: `r.ScreenPercentage 67`; `sg.ShadowQuality 2`; `sg.GlobalIlluminationQuality 2`; Volumetric Fog Distance 4000; diváky vzadu nahradit Instanced Static Mesh s animací ve vertexech.

## Assety a licence
Licenci vždy zkontrolovat na stránce konkrétního assetu, autoři ji můžou změnit. Vyhýbat se NC (nekomerční), ND a „Editorial“.

| Co | Zdroj | Licence |
|---|---|---|
| Prostředí, povrchy | Quixel Megascans na Fabu | zdarma od listopadu 2026, licence Fabu |
| Povrchy, HDRI | Poly Haven | CC0 |
| Buky kolem arény | Fab: European Beech | Fab Standard, zdarma |
| Jídlo a nádobí na hostinu | Fab: Medieval Banquet | Fab Standard, zdarma |
| Rytíř (kostra UE4, díly zbroje, palcát, štít; bez meče) | Fab: Knight 2, BLACK SKY | Fab Standard, zdarma |
| Domy, ploty, povrchy | Fab: Medieval Village Megascans Sample (samostatný projekt) | Fab Standard, zdarma |
| Rytíř s kostrou, náhradní | Sketchfab, Andy Woodhead: Medieval Knight - rigged for UE4/5 | CC BY, autora uvést v titulcích |
| Tváře | MetaHuman | součást licence Unrealu |
| Chůze, běh, kroky | Game Animation Sample (Epic, Fab) | zdarma, podmínky na Fabu |
| Souboj | Mixamo, balíčky s mečem | zdarma i komerčně, nešířit samotné soubory |
| Zvuky souboje (`zvuky/`) | nahrávky z webové hry, zdroje v `zvuky/LICENCE.txt` | CC0 |
| Písma (`pisma/`) | Cinzel, Alegreya SC | SIL OFL, licence přiložené |
| Zvuky | Sonniss GDC bundle | bez poplatků, nešířit samotné zvuky |
| Zvuky | Freesound, filtr CC0 | CC0 |

## Titulky
„Medieval Knight - rigged for UE4/5“, Andy Woodhead, CC BY (doplnit odkaz a verzi licence ze stránky modelu).
