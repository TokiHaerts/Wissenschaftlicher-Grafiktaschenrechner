"""
utils.py
========
Reine Hilfsfunktionen ohne Abhängigkeit zu tkinter.
"""

from __future__ import annotations
import math, cmath, re
from typing import Any

import numpy as np


# ── Zahlenformatierung ─────────────────────────────────────────────────────────
def fmt(v: float) -> str:
    """Gibt eine Zahl lesbar als String zurück."""
    if v != v:           return "Fehler"          # NaN
    if abs(v) > 1e15:    return f"{v:.6e}"
    if v == int(v):      return str(int(v))
    return f"{v:.10f}".rstrip("0")


# ── Sicheres Auswerten von Formeln ────────────────────────────────────────────
def safe_eval(expr: str, ns: dict) -> Any:
    """
    Wertet einen mathematischen Ausdruck in einem Whitelist-Namespace aus.
    ns enthält z. B. {"x": np_array, "y": np_array}.

    numpy-Funktionen haben Vorrang vor math/cmath, damit Array-Eingaben
    (2D/3D-Plot) korrekt vektorisiert werden.
    """
    allowed: dict[str, Any] = {
        # math/cmath als Fallback für skalare Verwendung
        **{k: getattr(math,  k) for k in dir(math)  if not k.startswith("_")},
        **{k: getattr(cmath, k) for k in dir(cmath) if not k.startswith("_")},
        # numpy-Funktionen überschreiben math (Array-kompatibel)
        "sin": np.sin, "cos": np.cos, "tan": np.tan,
        "asin": np.arcsin, "acos": np.arccos, "atan": np.arctan,
        "sinh": np.sinh, "cosh": np.cosh, "tanh": np.tanh,
        "sqrt": np.sqrt, "exp": np.exp, "log": np.log,
        "log2": np.log2, "log10": np.log10,
        "abs":  np.abs,  "ceil": np.ceil,  "floor": np.floor,
        "pi":   math.pi, "e":    math.e,
        "np":   np,
        "round": round, "min": np.minimum, "max": np.maximum,
        **ns,
    }
    return eval(compile(expr, "<expr>", "eval"), {"__builtins__": {}}, allowed)


# ── Ausdrucks-Vorverarbeitung ──────────────────────────────────────────────────
def prep_expr(expr: str) -> str:
    """
    Normalisiert Nutzereingaben für safe_eval:
      ^ → **,  ² → **2,  π → pi,  2x → 2*x,  2( → 2*(
    """
    expr = expr.replace("^", "**").replace("²", "**2").replace("³", "**3")
    expr = expr.replace("π", "pi").replace("×", "*").replace("÷", "/")
    expr = re.sub(r"(\d)(x|y|z|pi|e\b)", r"\1*\2", expr)
    expr = re.sub(r"(\d)\(",              r"\1*(", expr)
    return expr


# ── Farb-Helfer ────────────────────────────────────────────────────────────────
def hex_lighten(hex_color: str, amount: float) -> str:
    """Hellt eine Hex-Farbe auf. amount ∈ [0, 1]."""
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) for i in (0, 2, 4))
    r = min(255, int(r + (255 - r) * amount))
    g = min(255, int(g + (255 - g) * amount))
    b = min(255, int(b + (255 - b) * amount))
    return f"#{r:02x}{g:02x}{b:02x}"


def hex_darken(hex_color: str, amount: float) -> str:
    """Dunkelt eine Hex-Farbe ab. amount ∈ [0, 1]."""
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) for i in (0, 2, 4))
    r = max(0, int(r * (1 - amount)))
    g = max(0, int(g * (1 - amount)))
    b = max(0, int(b * (1 - amount)))
    return f"#{r:02x}{g:02x}{b:02x}"


# ── Temperaturumrechnung ───────────────────────────────────────────────────────
def convert_temperature(val: float, src: str, dst: str) -> float:
    """Rechnet zwischen Celsius, Fahrenheit und Kelvin um."""
    # Erst alles nach Celsius
    if src == "Fahrenheit":
        celsius = (val - 32) * 5 / 9
    elif src == "Kelvin":
        celsius = val - 273.15
    else:
        celsius = val

    # Dann von Celsius nach Ziel
    if dst == "Fahrenheit":
        return celsius * 9 / 5 + 32
    if dst == "Kelvin":
        return celsius + 273.15
    return celsius