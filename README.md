# Nákupní seznam

Aplikace do mobilu: funguje bez internetu a umí společný rodinný seznam (Firebase Firestore).

- `src/` zdrojové soubory, `docs/` hotová aplikace pro GitHub Pages
- `src/config.js` údaje z Firebase; dokud jsou prázdné, sdílení je vypnuté
- `firestore.rules` pravidla, která se vkládají do Firebase (Firestore → Rules)
- Sestavení: `npm install && node build.mjs`

## Rytířské klání (`hra/`)

Samostatná 3D hra, se seznamem nesouvisí. Bez sestavení: stačí otevřít `hra/index.html` (three.js a písma se načítají z internetu).
Pravidla souboje jsou v `hra/js/combat.js`, zbraně, zbroje a soupeři v `hra/js/data.js`. Vzhled: `world.js` (aréna), `krajina.js` (les, kopce a hrad za arénou), `knight.js` (postavy, zbraně, přilby), `kostra.js` (kostra těla, suknice a fyzika pádu), `anim.js` (pohyb a kroky), `geo.js` (tvary), `face.js` (obličeje), `crowd.js` (diváci), `yard.js` (hradní nádvoří), `weather.js` (déšť, blesky, oheň), `post.js` (stíny, opotřebení, mlha, barvy), `tex.js` (povrchy z fotek), `final.js` (závěrečná scéna souboje), `vykon.js` (kvalita obrazu, rozlišení podle výkonu grafiky, rovnoměrný čas a příprava před soubojem). Kvalitu a počítadlo snímků nastavíte ve hře v nabídce Ovládání, část Obraz. Ovládání klávesnicí, myší a dotykem je v `main.js`, ovladač Xbox (souboj, nabídky, vibrace) v `ovladac.js`. Zvuky přehrává `audio.js` z `hra/snd/zvuky.mp3`; soubor skládá z volných nahrávek (CC0, viz `hra/snd/LICENCE.txt`) skript `hra/nastroje/zvuky.py`. Povrchy a pleť v `hra/tex/` jsou z volných skenů (CC0, viz `hra/tex/LICENCE.txt`); sestavují je skripty `hra/nastroje/povrchy.py` a `hra/nastroje/hlavy.py`, které zároveň zapisují `js/povrchy.js` a `js/hlavy.js`. Diváky (těla, oděvy ze simulace látky, zapečené záhyby) staví z dat MakeHuman (CC0) v Blenderu skript `hra/nastroje/lide.py` a ukládá je i s obrázky do `js/lide.js`. Rytíře (tělo s kostrou, prošívanici, kroužkovou a plátovou zbroj) staví stejným způsobem `hra/nastroje/rytiri.py`: zapisuje `js/rytiri.js` a zapečené záhyby `tex/rytir0–2_n.jpg`. Stromy a hrad v pozadí modelují a v Blenderu nasvěcují ze šesti stran `hra/nastroje/les.py` a `hrad.py`; výsledkem jsou obrázky `tex/les*` a `tex/hrad*` (s `1` v názvu menší pro telefon), na kterých hra mění světlo podle denní doby. Při otevření přímo z disku prohlížeč nahrávky ani skeny nenačte a hra použije jednoduché počítané zvuky a povrchy. Stejné počítané povrchy mají i telefony.

## Rytířské klání v Unrealu (`unreal/`)

Začátek realistické verze pro PC. Postup, nastavení a licence jsou v `unreal/PLAN.md`.
