#!/bin/sh
# přepočítá všechny pohyby ze zaznam.json (nahraj.js) a chůzi (chuze.py) do Content/Python/pohyby.json
cd "$(dirname "$0")" && python3 prevod.py "$PWD/../Content/Python/pohyby.json" && python3 chuze.py "$PWD/../Content/Python/pohyby.json"
