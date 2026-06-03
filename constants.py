"""
constants.py
============
Alle Konstanten: Themes, Farben, Einheitendaten, Plot-Farben.
"""

from __future__ import annotations

# ── Themes ─────────────────────────────────────────────────────────────────────
THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "bg":         "#1c1c1e",
        "bg2":        "#2c2c2e",
        "bg3":        "#3a3a3c",
        "fg":         "#f5f5f7",
        "fg_dim":     "#888888",
        "accent":     "#ff9f0a",
        "btn_num":    "#3a3a3c",
        "btn_op":     "#ff9f0a",
        "btn_func":   "#636366",
        "btn_equal":  "#30d158",
        "btn_sci":    "#0a84ff",
        "btn_red":    "#ff453a",
        "btn_paren":  "#5e5ce6",
        "btn_mem":    "#30b0c7",
        "plot_bg":    "#2c2c2e",
        "plot_fig":   "#1c1c1e",
        "plot_grid":  "#3a3a3c",
        "plot_tick":  "#aeaeb2",
        "plot_spine": "#3a3a3c",
    },
    "light": {
        "bg":         "#f2f2f7",
        "bg2":        "#ffffff",
        "bg3":        "#e5e5ea",
        "fg":         "#1c1c1e",
        "fg_dim":     "#6c6c70",
        "accent":     "#ff9500",
        "btn_num":    "#e5e5ea",
        "btn_op":     "#ff9500",
        "btn_func":   "#aeaeb2",
        "btn_equal":  "#34c759",
        "btn_sci":    "#007aff",
        "btn_red":    "#ff3b30",
        "btn_paren":  "#5856d6",
        "btn_mem":    "#32ade6",
        "plot_bg":    "#ffffff",
        "plot_fig":   "#f2f2f7",
        "plot_grid":  "#d1d1d6",
        "plot_tick":  "#3a3a3c",
        "plot_spine": "#c7c7cc",
    },
}

HOVER_AMOUNT = 0.18   # Aufhellungs-Stärke beim Hover (Dark Mode)

# ── Plot-Farben ────────────────────────────────────────────────────────────────
PLOT_COLORS: list[str] = [
    "#ff9f0a", "#0a84ff", "#30d158", "#ff453a", "#bf5af2",
    "#ff2d55", "#5ac8fa", "#ffcc00", "#64d2ff", "#4cd964",
]

# ── Einheitendaten ─────────────────────────────────────────────────────────────
# Wert = Faktor relativ zur SI-Basiseinheit der jeweiligen Kategorie.
# Temperatur hat eigene Konvertierungslogik (None als Platzhalter).
UNITS: dict[str, dict[str, float | None]] = {
    "Länge": {
        "Meter":           1.0,
        "Kilometer":       1e-3,
        "Zentimeter":      100.0,
        "Millimeter":      1_000.0,
        "Meile":           1 / 1_609.344,
        "Yard":            1 / 0.9144,
        "Fuß":             1 / 0.3048,
        "Zoll":            1 / 0.0254,
        "Nautische Meile": 1 / 1_852.0,
    },
    "Gewicht": {
        "Kilogramm":  1.0,
        "Gramm":      1_000.0,
        "Milligramm": 1e6,
        "Tonne":      1e-3,
        "Pfund":      2.20462,
        "Unze":       35.274,
    },
    "Temperatur": {
        "Celsius":    None,
        "Fahrenheit": None,
        "Kelvin":     None,
    },
    "Geschwindigkeit": {
        "m/s":    1.0,
        "km/h":   3.6,
        "mph":    2.23694,
        "Knoten": 1.94384,
    },
    "Fläche": {
        "m²":     1.0,
        "km²":    1e-6,
        "cm²":    1e4,
        "Hektar": 1e-4,
        "Acre":   1 / 4_046.856,
    },
    "Volumen": {
        "Liter":        1.0,
        "Milliliter":   1_000.0,
        "Kubikmeter":   1e-3,
        "Gallone (US)": 1 / 3.78541,
        "Pint (US)":    1 / 0.473176,
    },
    "Druck": {
        "Pascal":     1.0,
        "Bar":        1e-5,
        "Atmosphäre": 1 / 101_325.0,
        "PSI":        1 / 6_894.757,
        "mmHg":       1 / 133.322,
    },
    "Energie": {
        "Joule":          1.0,
        "Kilojoule":      1e-3,
        "Kalorie":        1 / 4.184,
        "Kilowattstunde": 1 / 3.6e6,
        "Elektronenvolt": 1 / 1.602e-19,
    },
    "Leistung": {
        "Watt":     1.0,
        "Kilowatt": 1e-3,
        "Megawatt": 1e-6,
        "PS":       1 / 745.7,
    },
    "Datenmenge": {
        "Byte":     1.0,
        "Kilobyte": 1 / 1_024,
        "Megabyte": 1 / 1_024**2,
        "Gigabyte": 1 / 1_024**3,
        "Terabyte": 1 / 1_024**4,
    },
}