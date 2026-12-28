"""Spustí najednou celý základ: arénu, světlo, mlhu a materiály zbroje.
V Unrealu: Tools > Execute Python Script > vse.py
"""
import os
import runpy

SLOZKA = os.path.dirname(os.path.abspath(__file__))

for skript in ("atmosfera.py", "materialy.py"):
    runpy.run_path(os.path.join(SLOZKA, skript), run_name="__main__")
