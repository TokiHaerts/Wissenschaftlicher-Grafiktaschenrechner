"""
app.py
======
Haupt-App: baut das Fenster, verwaltet Theme und verbindet alle Tabs.
"""

from __future__ import annotations
import tkinter as tk
from tkinter import ttk

from grafik_rechner.constants import THEMES, HOVER_AMOUNT
from grafik_rechner.utils import fmt, hex_lighten, hex_darken
from grafik_rechner.calculator import Calculator
from grafik_rechner.tabs import CalcTab, Plot2DTab, Plot3DTab, EquationTab, MatrixTab, UnitsTab


class App:
    """
    Einstiegspunkt der Anwendung.

    Aufruf:
        root = tk.Tk()
        App(root)
        root.mainloop()
    """

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Wissenschaftlicher Grafiktaschenrechner")
        self.root.resizable(True, True)
        self.root.minsize(1100, 680)

        # ── Zustand ────────────────────────────────────────────────────────────
        self._theme_name = tk.StringVar(value="dark")
        self.T           = THEMES["dark"]
        self.calc        = Calculator()

        # Display-Variablen (geteilt zwischen App und CalcTab)
        self.prev_var  = tk.StringVar(value="")
        self.main_var  = tk.StringVar(value="0")
        self.paren_var = tk.StringVar(value="")
        self.mem_var   = tk.StringVar(value="M: 0")
        self.main_labels: list[tk.Label] = []

        # ── Aufbau ─────────────────────────────────────────────────────────────
        self._build_topbar()
        self._build_style()
        self._build_notebook()

        self.root.bind("<Key>", self._key_handler)
        self._apply_theme()

    # ──────────────────────────────────────────────────────────────────────────
    # Eigenschaften
    # ──────────────────────────────────────────────────────────────────────────
    @property
    def is_dark(self) -> bool:
        return self._theme_name.get() == "dark"

    # ──────────────────────────────────────────────────────────────────────────
    # Aufbau
    # ──────────────────────────────────────────────────────────────────────────
    def _build_topbar(self) -> None:
        self._topbar = tk.Frame(self.root, pady=6, padx=12)
        self._topbar.pack(fill="x", side="top")

        tk.Label(self._topbar, text="🧮 Grafiktaschenrechner",
                 font=("SF Pro Display", 15, "bold")).pack(side="left")

        toggle = tk.Frame(self._topbar)
        toggle.pack(side="right")
        tk.Label(toggle, text="☀ Light", font=("SF Pro Display", 11)).pack(
            side="right", padx=(4, 0))
        tk.Checkbutton(
            toggle,
            variable=self._theme_name,
            onvalue="light", offvalue="dark",
            command=self._apply_theme,
            font=("SF Pro Display", 11), cursor="hand2",
        ).pack(side="right")
        tk.Label(toggle, text="🌙 Dark", font=("SF Pro Display", 11)).pack(
            side="right", padx=(0, 4))

        self._nb_frame = tk.Frame(self.root)
        self._nb_frame.pack(fill="both", expand=True)

    def _build_style(self) -> None:
        self._style = ttk.Style(self.root)
        self._style.theme_use("clam")

    def _build_notebook(self) -> None:
        self.nb = ttk.Notebook(self._nb_frame)
        self.nb.pack(fill="both", expand=True)

        # Tab-Klassen instanziieren und registrieren
        self._calc_tab = CalcTab(self)

        tab_defs = [
            ("  🔢 Rechner  ",     self._calc_tab),
            ("  📈 2D-Plot  ",     Plot2DTab(self)),
            ("  🌐 3D-Plot  ",     Plot3DTab(self)),
            ("  🔣 Gleichungen  ", EquationTab(self)),
            ("  🔢 Matrix  ",      MatrixTab(self)),
            ("  📐 Einheiten  ",   UnitsTab(self)),
        ]
        for title, tab_obj in tab_defs:
            frame = ttk.Frame(self.nb)
            self.nb.add(frame, text=title)
            tab_obj.build(frame)

    # ──────────────────────────────────────────────────────────────────────────
    # Theme
    # ──────────────────────────────────────────────────────────────────────────
    def _apply_theme(self) -> None:
        self.T = THEMES[self._theme_name.get()]
        T      = self.T

        self.root.configure(bg=T["bg"])
        self._topbar.configure(bg=T["bg"])
        for child in self._topbar.winfo_children():
            try:
                child.configure(bg=T["bg"], fg=T["fg"])
            except Exception:
                pass

        self._nb_frame.configure(bg=T["bg"])
        self._style.configure("TNotebook",
                              background=T["bg"], borderwidth=0,
                              tabmargins=[0, 0, 0, 0])
        self._style.configure("TNotebook.Tab",
                              background=T["btn_func"], foreground=T["fg"],
                              padding=[14, 8],
                              font=("SF Pro Display", 12, "bold"),
                              borderwidth=0)
        self._style.map("TNotebook.Tab",
                        background=[("selected", T["accent"])],
                        foreground=[("selected", "#1c1c1e" if self.is_dark else "#ffffff")])
        self._style.configure("TFrame", background=T["bg"])

        self._recolor_widgets()

    def _recolor_widgets(self) -> None:
        """Färbt alle Frame/Label/Checkbutton-Widgets rekursiv um."""
        T = self.T

        def _recolor(widget: tk.Widget) -> None:
            cls = widget.winfo_class()
            try:
                if cls in ("Frame", "Label", "Checkbutton"):
                    widget.configure(bg=T["bg"])
                    if cls in ("Label", "Checkbutton"):
                        widget.configure(fg=T["fg"])
            except Exception:
                pass
            for child in widget.winfo_children():
                _recolor(child)

        _recolor(self.root)
        self.update_display()

    # ──────────────────────────────────────────────────────────────────────────
    # Display aktualisieren
    # ──────────────────────────────────────────────────────────────────────────
    def update_display(self) -> None:
        text = self.calc.current
        size = 42 if len(text) < 10 else 28 if len(text) < 15 else 18
        self.main_var.set(text)
        for lbl in self.main_labels:
            lbl.configure(
                font=("SF Pro Display", size, "bold"),
                bg=self.T["bg2"], fg=self.T["fg"])
        self.prev_var.set(
            f"{self.calc.previous} {self.calc.operator}"
            if self.calc.operator else "")
        d = self.calc.paren_depth
        self.paren_var.set("  ".join(["("] * d) if d else "")
        self.mem_var.set(f"M: {fmt(self.calc._memory)}" if self.calc._memory else "M: 0")

    def _upd(self) -> None:
        """Shortcut: Display + Verlauf aktualisieren."""
        self.update_display()

    def _upd_eq(self) -> None:
        """Shortcut: Display + Verlauf aktualisieren nach = oder sci."""
        self.update_display()
        self._calc_tab.refresh_history()

    # ──────────────────────────────────────────────────────────────────────────
    # Calculator-Callbacks  (kurze Aliase für die Button-Lambdas in CalcTab)
    # ──────────────────────────────────────────────────────────────────────────
    def c_d(self, digit: str) -> None: self.calc.input_digit(digit); self._upd()
    def c_dot(self)           -> None: self.calc.input_dot();         self._upd()
    def c_sign(self)          -> None: self.calc.toggle_sign();       self._upd()
    def c_pct(self)           -> None: self.calc.percent();           self._upd()
    def c_ac(self)            -> None: self.calc.reset();             self._upd()
    def c_ce(self)            -> None: self.calc.current = "0";       self._upd()
    def c_bs(self)            -> None: self.calc.backspace();         self._upd()
    def c_op(self, op: str)   -> None: self.calc.set_operator(op);   self._upd()
    def c_open_paren(self)    -> None: self.calc.open_paren();        self._upd()
    def c_close_paren(self)   -> None: self.calc.close_paren();       self._upd()
    def c_ms(self)            -> None: self.calc.mem_store();         self._upd()
    def c_mr(self)            -> None: self.calc.mem_recall();        self._upd()
    def c_madd(self)          -> None: self.calc.mem_add();           self._upd()

    def c_ans(self) -> None:
        if self.calc.history:
            self.calc.current    = self.calc.history[-1][1]
            self.calc.just_equal = True
            self._upd()

    def c_eq(self)           -> None: self.calc.calculate();       self._upd_eq()
    def c_sci(self, fn: str) -> None: self.calc.apply_sci(fn);     self._upd_eq()

    # ──────────────────────────────────────────────────────────────────────────
    # Tastatur
    # ──────────────────────────────────────────────────────────────────────────
    def _key_handler(self, event: tk.Event) -> None:
        key, sym = event.char, event.keysym
        if   key.isdigit():                               self.c_d(key)
        elif key == ".":                                  self.c_dot()
        elif key == "+":                                  self.c_op("+")
        elif key == "-":                                  self.c_op("−")
        elif key == "*":                                  self.c_op("×")
        elif key == "/":                                  self.c_op("÷")
        elif key in ("\r", "="):                         self.c_eq()
        elif sym  == "BackSpace":                        self.c_bs()
        elif sym  == "Delete" or key.lower() in ("c","a"): self.c_ac()
        elif key  == "%":                                 self.c_pct()
        elif key  == "(":                                 self.c_open_paren()
        elif key  == ")":                                 self.c_close_paren()