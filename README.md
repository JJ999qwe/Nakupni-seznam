# Nákupní seznam

Aplikace do mobilu: funguje bez internetu a umí společný rodinný seznam (Firebase Firestore).

- `src/` zdrojové soubory, `docs/` hotová aplikace pro GitHub Pages
- `src/config.js` údaje z Firebase; dokud jsou prázdné, sdílení je vypnuté
- `firestore.rules` pravidla, která se vkládají do Firebase (Firestore → Rules)
- Sestavení: `npm install && node build.mjs`

## Rytířské klání (`hra/`)

Samostatná 3D hra, se seznamem nesouvisí. Bez sestavení: stačí otevřít `hra/index.html` (three.js a písma se načítají z internetu).
Pravidla souboje jsou v `hra/js/combat.js`, zbraně, zbroje a soupeři v `hra/js/data.js`. Vzhled: `world.js` (aréna), `knight.js` (postavy), `anim.js` (pohyb a kroky), `geo.js` (tvary), `face.js` (obličeje), `crowd.js` (diváci), `yard.js` (hradní nádvoří), `weather.js` (déšť, blesky, oheň), `post.js` (stíny, opotřebení, mlha, barvy). Zvuky přehrává `audio.js` z `hra/snd/zvuky.mp3`; soubor skládá z volných nahrávek (CC0, viz `hra/snd/LICENCE.txt`) skript `hra/nastroje/zvuky.py`. Při otevření přímo z disku prohlížeč nahrávky nenačte a hra použije jednoduché počítané zvuky.

## Rytířské klání v Unrealu (`unreal/`)

Začátek realistické verze pro PC. Postup, nastavení a licence jsou v `unreal/PLAN.md`.
