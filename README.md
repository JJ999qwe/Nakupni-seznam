# Nákupní seznam

Aplikace do mobilu: funguje bez internetu a umí společný rodinný seznam (Firebase Firestore).

- `src/` zdrojové soubory, `docs/` hotová aplikace pro GitHub Pages
- `src/config.js` údaje z Firebase; dokud jsou prázdné, sdílení je vypnuté
- `firestore.rules` pravidla, která se vkládají do Firebase (Firestore → Rules)
- Sestavení: `npm install && node build.mjs`
