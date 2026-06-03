"""
__main__.py
===========
Startet den Grafiktaschenrechner.

Empfohlener Aufruf (vom übergeordneten Ordner):
    python -m grafik_rechner

Alternativ direkt als Skript:
    python grafik_rechner/__main__.py
"""

import sys
import os

# Elternverzeichnis in sys.path eintragen, damit absolute Imports funktionieren.
# Beispiel: Projektstruktur ist  .../michaela/grafik_rechner/__main__.py
#           → .../michaela/ wird in den Pfad eingetragen.
_pkg_dir    = os.path.dirname(os.path.abspath(__file__))   # .../grafik_rechner/
_parent_dir = os.path.dirname(_pkg_dir)                     # .../michaela/
if _parent_dir not in sys.path:
    sys.path.insert(0, _parent_dir)

import tkinter as tk
import matplotlib
matplotlib.use("TkAgg")

# Absoluter Import – funktioniert immer, egal ob als Modul oder als Skript
from grafik_rechner.app import App


def main() -> None:
    root = tk.Tk()
    App(root)
    root.mainloop()


main()
