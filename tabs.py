"""
tabs.py
=======
Jeder Tab ist eine eigene Klasse mit einer build(parent)-Methode.
Die Klassen erhalten app als Rückruf-Referenz (für Theme, Calculator usw.).
"""

from __future__ import annotations
import tkinter as tk
from tkinter import messagebox
import math

import numpy as np
import scipy.optimize as opt
import scipy.linalg as la
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

from grafik_rechner.constants import PLOT_COLORS, UNITS
from grafik_rechner.utils import fmt, safe_eval, prep_expr, hex_lighten, convert_temperature
from grafik_rechner.widgets import make_button, make_entry, make_label, HistoryPanel


# ── Basisklasse ───────────────────────────────────────────────────────────────
class _BaseTab:
    """
    Gemeinsame Hilfsmethoden für alle Tab-Klassen.
    app wird als Referenz gehalten, damit Tabs auf Theme, Calculator etc. zugreifen können.
    """

    def __init__(self, app) -> None:
        self.app = app

    # Shortcut-Properties
    @property
    def T(self) -> dict:
        return self.app.T

    @property
    def is_dark(self) -> bool:
        return self.app.is_dark

    def btn(self, parent, text, color_key, cmd, *, width=5, height=2, fontsize=14) -> tk.Button:
        return make_button(
            parent, text, color_key, self.T, cmd,
            is_dark=self.is_dark, width=width, height=height, fontsize=fontsize,
        )

    def lbl(self, parent, text, font_size=12, **kw) -> tk.Label:
        return make_label(parent, text, self.T, font_size, **kw)

    def ent(self, parent, width=12, font_size=12) -> tk.Entry:
        return make_entry(parent, self.T, width=width, font_size=font_size)

    def _menu_cfg(self) -> dict:
        T = self.T
        return dict(
            bg=T["btn_func"], fg=T["fg"],
            activebackground=hex_lighten(T["btn_func"], 0.15),
            activeforeground=T["fg"],
            font=("SF Pro Display", 12),
            relief="flat", bd=0, highlightthickness=0,
        )

    @staticmethod
    def fill_option_menu(menu_widget, var, options, default) -> None:
        m = menu_widget["menu"]
        m.delete(0, "end")
        for opt_item in options:
            m.add_command(label=opt_item, command=lambda v=opt_item: var.set(v))
        var.set(default)


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 1 – RECHNER
# ═══════════════════════════════════════════════════════════════════════════════
class CalcTab(_BaseTab):
    """Taschenrechner mit wissenschaftlichem Panel und Verlauf."""

    def build(self, parent: tk.Widget) -> None:
        T = self.T
        calc = self.app.calc

        outer = tk.Frame(parent, bg=T["bg"])
        outer.pack(fill="both", expand=True)
        outer.columnconfigure(0, weight=4)
        outer.columnconfigure(1, weight=0)   # Trennlinie
        outer.columnconfigure(2, weight=1)   # Verlauf
        outer.rowconfigure(0, weight=1)

        # ── Linke Seite: Display + Buttons ────────────────────────────────────
        left = tk.Frame(outer, bg=T["bg"])
        left.grid(row=0, column=0, sticky="nsew")

        self._build_display(left)
        tk.Frame(left, bg=T["bg3"], height=2).pack(fill="x")
        grid = tk.Frame(left, bg=T["bg"])
        grid.pack(padx=6, pady=6, fill="both", expand=True)
        self._build_button_grid(grid)

        # ── Trennlinie ─────────────────────────────────────────────────────────
        tk.Frame(outer, bg=T["bg3"], width=2).grid(
            row=0, column=1, sticky="ns", pady=8)

        # ── Rechte Seite: Verlauf ──────────────────────────────────────────────
        self._history = HistoryPanel(
            outer, T, self.is_dark,
            on_copy=self._copy_history,
            on_clear=self._clear_history,
            on_pick=self._pick_history,
        )
        self._history.grid(row=0, column=2, sticky="nsew", padx=(0, 4), pady=4)

    # ── Display ───────────────────────────────────────────────────────────────
    def _build_display(self, parent: tk.Widget) -> None:
        T   = self.T
        app = self.app
        disp = tk.Frame(parent, bg=T["bg2"], padx=20, pady=10)
        disp.pack(fill="x")

        tk.Label(disp, textvariable=app.paren_var,
                 bg=T["bg2"], fg=T["btn_paren"],
                 font=("SF Pro Display", 11), anchor="w").pack(fill="x")
        tk.Label(disp, textvariable=app.prev_var,
                 bg=T["bg2"], fg=T["fg_dim"],
                 font=("SF Pro Display", 13), anchor="e").pack(fill="x")

        main_lbl = tk.Label(
            disp, textvariable=app.main_var,
            bg=T["bg2"], fg=T["fg"],
            font=("SF Pro Display", 42, "bold"), anchor="e",
        )
        main_lbl.pack(fill="x")
        app.main_labels.append(main_lbl)

        tk.Label(disp, textvariable=app.mem_var,
                 bg=T["bg2"], fg=T["btn_mem"],
                 font=("SF Pro Display", 10), anchor="w").pack(fill="x")

    # ── Button-Grid (8 Spalten) ───────────────────────────────────────────────
    def _build_button_grid(self, parent: tk.Widget) -> None:
        T = self.T

        # Spalten-Beschriftungen
        tk.Label(parent, text="Wissenschaftlich", bg=T["bg"], fg=T["fg_dim"],
                 font=("SF Pro Display", 9)).grid(
            row=0, column=0, columnspan=4, sticky="w", padx=4, pady=(0, 2))
        tk.Frame(parent, bg=T["bg3"], width=2).grid(
            row=0, column=4, rowspan=9, sticky="ns", padx=6)
        tk.Label(parent, text="Standard", bg=T["bg"], fg=T["fg_dim"],
                 font=("SF Pro Display", 9)).grid(
            row=0, column=5, columnspan=4, sticky="w", padx=4, pady=(0, 2))

        a = self.app   # Shortcut
        c = self.app.calc

        # ── Wissenschaftlich (Spalten 0–3) ─────────────────────────────────────
        sci_buttons = [
            # (label, col, row, color_key, command)
            # Zeile 1 – Steuerung
            ("AC",    0, 1, "btn_red",   a.c_ac),
            ("⌫",     1, 1, "btn_func",  a.c_bs),
            ("(",     2, 1, "btn_paren", a.c_open_paren),
            (")",     3, 1, "btn_paren", a.c_close_paren),
            # Zeile 2 – Trigonometrie
            ("sin",   0, 2, "btn_sci",   lambda: a.c_sci("sin")),
            ("cos",   1, 2, "btn_sci",   lambda: a.c_sci("cos")),
            ("tan",   2, 2, "btn_sci",   lambda: a.c_sci("tan")),
            ("π",     3, 2, "btn_num",   lambda: a.c_sci("π")),
            # Zeile 3 – Inverse Trig
            ("asin",  0, 3, "btn_sci",   lambda: a.c_sci("asin")),
            ("acos",  1, 3, "btn_sci",   lambda: a.c_sci("acos")),
            ("atan",  2, 3, "btn_sci",   lambda: a.c_sci("atan")),
            ("e",     3, 3, "btn_num",   lambda: a.c_sci("e")),
            # Zeile 4 – Hyperbolisch
            ("sinh",  0, 4, "btn_sci",   lambda: a.c_sci("sinh")),
            ("cosh",  1, 4, "btn_sci",   lambda: a.c_sci("cosh")),
            ("tanh",  2, 4, "btn_sci",   lambda: a.c_sci("tanh")),
            ("√²",    3, 4, "btn_sci",   lambda: a.c_sci("√²")),
            # Zeile 5 – Potenzen / Wurzel
            ("√",     0, 5, "btn_sci",   lambda: a.c_sci("√")),
            ("x²",    1, 5, "btn_sci",   lambda: a.c_sci("x²")),
            ("x³",    2, 5, "btn_sci",   lambda: a.c_sci("x³")),
            ("1/x",   3, 5, "btn_sci",   lambda: a.c_sci("1/x")),
            # Zeile 6 – Logarithmen / Exp
            ("log",   0, 6, "btn_sci",   lambda: a.c_sci("log")),
            ("ln",    1, 6, "btn_sci",   lambda: a.c_sci("ln")),
            ("exp",   2, 6, "btn_sci",   lambda: a.c_sci("exp")),
            ("10^x",  3, 6, "btn_sci",   lambda: a.c_sci("10^x")),
            # Zeile 7 – Sonstiges
            ("|x|",   0, 7, "btn_sci",   lambda: a.c_sci("|x|")),
            ("n!",    1, 7, "btn_sci",   lambda: a.c_sci("n!")),
            ("xʸ",    2, 7, "btn_op",    lambda: a.c_op("xʸ")),
            ("mod",   3, 7, "btn_func",  lambda: a.c_op("mod")),
            # Zeile 8 – Speicher
            ("MC",    0, 8, "btn_mem",   c.mem_clear),
            ("MS",    1, 8, "btn_mem",   a.c_ms),
            ("MR",    2, 8, "btn_mem",   a.c_mr),
            ("M+",    3, 8, "btn_mem",   a.c_madd),
        ]

        # ── Standard (Spalten 5–8) ─────────────────────────────────────────────
        std_buttons = [
            ("+/−",  5, 1, "btn_func",  a.c_sign),
            ("%",    6, 1, "btn_func",  a.c_pct),
            ("CE",   7, 1, "btn_red",   a.c_ce),
            ("÷",    8, 1, "btn_op",    lambda: a.c_op("÷")),

            ("7",    5, 2, "btn_num",   lambda: a.c_d("7")),
            ("8",    6, 2, "btn_num",   lambda: a.c_d("8")),
            ("9",    7, 2, "btn_num",   lambda: a.c_d("9")),
            ("×",    8, 2, "btn_op",    lambda: a.c_op("×")),

            ("4",    5, 3, "btn_num",   lambda: a.c_d("4")),
            ("5",    6, 3, "btn_num",   lambda: a.c_d("5")),
            ("6",    7, 3, "btn_num",   lambda: a.c_d("6")),
            ("−",    8, 3, "btn_op",    lambda: a.c_op("−")),

            ("1",    5, 4, "btn_num",   lambda: a.c_d("1")),
            ("2",    6, 4, "btn_num",   lambda: a.c_d("2")),
            ("3",    7, 4, "btn_num",   lambda: a.c_d("3")),
            ("+",    8, 4, "btn_op",    lambda: a.c_op("+")),

            ("0",    5, 5, "btn_num",   lambda: a.c_d("0")),
            (".",    6, 5, "btn_num",   a.c_dot),
            ("ANS",  7, 5, "btn_func",  a.c_ans),
            ("=",    8, 5, "btn_equal", a.c_eq),
        ]

        for label, col, row, ck, cmd in sci_buttons + std_buttons:
            fs = 12 if col < 4 else 14
            self.btn(parent, label, ck, cmd, width=5, height=2, fontsize=fs).grid(
                row=row, column=col, padx=3, pady=3, sticky="nsew")

    # ── Verlauf-Callbacks ─────────────────────────────────────────────────────
    def refresh_history(self) -> None:
        self._history.refresh(self.app.calc.history)

    def _copy_history(self) -> None:
        h = self.app.calc.history
        if not h:
            return
        self.app.root.clipboard_clear()
        self.app.root.clipboard_append("\n".join(f"{e} = {r}" for e, r in h))

    def _clear_history(self) -> None:
        self.app.calc.history.clear()
        self.refresh_history()

    def _pick_history(self, result: str) -> None:
        self.app.calc.current    = result
        self.app.calc.just_equal = True
        self.app.update_display()


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 2 – 2D-PLOT
# ═══════════════════════════════════════════════════════════════════════════════
class Plot2DTab(_BaseTab):
    """Bis zu 5 Funktionen f(x) gleichzeitig plotten."""

    def build(self, parent: tk.Widget) -> None:
        T = self.T
        top = tk.Frame(parent, bg=T["bg"], padx=12, pady=8)
        top.pack(fill="x", side="top")

        ent_cfg = dict(bg=T["bg2"], fg=T["fg"], insertbackground=T["fg"],
                       font=("SF Mono", 12), relief="flat", bd=0)

        # Funktionseingaben
        self.lbl(top, "Funktionen  f(x) =").grid(row=0, column=0, sticky="w", pady=4)
        self._entries: list[tk.Entry] = []
        for i in range(5):
            e = tk.Entry(top, **ent_cfg, width=28)
            e.grid(row=i, column=1, padx=8, pady=2, ipady=4, sticky="w")
            if i == 0: e.insert(0, "sin(x)")
            if i == 1: e.insert(0, "cos(x)")
            self._entries.append(e)
            tk.Label(top, text="●", bg=T["bg"], fg=PLOT_COLORS[i],
                     font=("SF Pro Display", 16)).grid(row=i, column=2, padx=4)

        # Bereichseinstellungen
        rf = tk.Frame(top, bg=T["bg"])
        rf.grid(row=0, column=3, rowspan=3, padx=20, sticky="nw")
        self._xmin = self._range_entry(rf, "x von:", 0, "-10")
        self._xmax = self._range_entry(rf, "x bis:", 1, "10")
        self._pts  = self._range_entry(rf, "Punkte:", 2, "1000")

        self._grid_var   = tk.BooleanVar(value=True)
        self._legend_var = tk.BooleanVar(value=True)
        for r, (txt, var) in enumerate(
            [("Gitter", self._grid_var), ("Legende", self._legend_var)], start=3
        ):
            tk.Checkbutton(rf, text=txt, variable=var,
                           bg=T["bg"], fg=T["fg"], selectcolor=T["bg3"],
                           activebackground=T["bg"],
                           font=("SF Pro Display", 11)).grid(
                               row=r, column=0, columnspan=2, sticky="w")

        self.btn(top, "📈 Zeichnen", "btn_op", self._draw,
                 width=12, height=1, fontsize=12).grid(
                     row=4, column=3, padx=20, pady=4, sticky="w")

        self._canvas = self._make_canvas(parent)

    def _range_entry(self, parent, label: str, row: int, default: str) -> tk.Entry:
        T = self.T
        tk.Label(parent, text=label, bg=T["bg"], fg=T["fg"],
                 font=("SF Pro Display", 11)).grid(row=row, column=0, sticky="w", pady=3)
        e = tk.Entry(parent, bg=T["bg2"], fg=T["fg"], insertbackground=T["fg"],
                     font=("SF Mono", 12), relief="flat", bd=0, width=8)
        e.insert(0, default)
        e.grid(row=row, column=1, padx=6, ipady=3, sticky="w")
        return e

    def _make_canvas(self, parent: tk.Widget):
        T = self.T
        cf = tk.Frame(parent, bg=T["bg"])
        cf.pack(fill="both", expand=True, padx=4, pady=(0, 4))

        self._fig = Figure(facecolor=T["plot_fig"])
        self._ax  = self._fig.add_subplot(111)
        self._fig.subplots_adjust(left=0.07, right=0.97, top=0.95, bottom=0.08)
        self._style_ax(init=True)

        cv = FigureCanvasTkAgg(self._fig, master=cf)
        cv.get_tk_widget().pack(fill="both", expand=True)
        tbf = tk.Frame(cf, bg=T["bg2"])
        tbf.pack(fill="x")
        tb = NavigationToolbar2Tk(cv, tbf)
        tb.config(bg=T["bg2"]); tb.update()
        self._fig.canvas.draw()
        return cv

    def _style_ax(self, init=False) -> None:
        T = self.T
        self._ax.set_facecolor(T["plot_bg"])
        self._ax.tick_params(colors=T["plot_tick"], labelsize=9)
        for sp in self._ax.spines.values():
            sp.set_edgecolor(T["plot_spine"])
        self._ax.figure.patch.set_facecolor(T["plot_fig"])
        if init:
            self._ax.set_title(
                "Funktionen eingeben und  📈 Zeichnen  drücken",
                color=T["fg_dim"], fontsize=11)

    def _draw(self) -> None:
        T = self.T
        try:
            xmin = float(self._xmin.get())
            xmax = float(self._xmax.get())
            pts  = max(10, int(self._pts.get()))
        except ValueError:
            messagebox.showerror("Fehler", "Ungültiger Bereich.")
            return

        x = np.linspace(xmin, xmax, pts)
        self._ax.cla()
        self._style_ax()
        self._ax.axhline(0, color=T["plot_grid"], linewidth=0.8, linestyle="--")
        self._ax.axvline(0, color=T["plot_grid"], linewidth=0.8, linestyle="--")
        if self._grid_var.get():
            self._ax.grid(True, color=T["plot_grid"], linewidth=0.5, alpha=0.6)
        self._ax.set_xlabel("x",    color=T["plot_tick"], fontsize=10)
        self._ax.set_ylabel("f(x)", color=T["plot_tick"], fontsize=10)

        drawn = 0
        for i, entry in enumerate(self._entries):
            expr = entry.get().strip()
            if not expr:
                continue
            try:
                y = safe_eval(prep_expr(expr), {"x": x})
                y = np.where(np.abs(y) > 1e10, np.nan, y)
                self._ax.plot(x, y, label=f"f{i+1}={expr}",
                              color=PLOT_COLORS[i], linewidth=1.8)
                drawn += 1
            except Exception as ex:
                messagebox.showwarning("Ausdruck-Fehler", f"f{i+1}: {ex}")

        if drawn and self._legend_var.get():
            self._ax.legend(facecolor=T["bg2"], edgecolor=T["plot_grid"],
                            labelcolor=T["fg"], fontsize=10)
        self._fig.subplots_adjust(left=0.07, right=0.97, top=0.95, bottom=0.08)
        self._fig.canvas.draw()


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 3 – 3D-PLOT
# ═══════════════════════════════════════════════════════════════════════════════
class Plot3DTab(_BaseTab):
    """3D-Visualisierung von f(x, y)."""

    _CMAPS = ["plasma", "viridis", "inferno", "magma", "cool", "hot", "RdYlBu", "Spectral"]
    _TYPES = ["Fläche", "Drahtgitter", "Kontur"]

    def build(self, parent: tk.Widget) -> None:
        T = self.T
        top = tk.Frame(parent, bg=T["bg"], padx=12, pady=8)
        top.pack(fill="x", side="top")

        ent_cfg = dict(bg=T["bg2"], fg=T["fg"], insertbackground=T["fg"],
                       font=("SF Mono", 12), relief="flat", bd=0)
        lbl_cfg = dict(bg=T["bg"], fg=T["fg"], font=("SF Pro Display", 11))
        mc = self._menu_cfg()

        # Formel
        tk.Label(top, text="f(x, y) =", **lbl_cfg).grid(row=0, column=0, sticky="w")
        self._expr = tk.Entry(top, **ent_cfg, width=35)
        self._expr.insert(0, "sin(sqrt(x**2 + y**2))")
        self._expr.grid(row=0, column=1, padx=8, ipady=4, sticky="w")

        # Plottyp
        tk.Label(top, text="Typ:", **lbl_cfg).grid(row=0, column=2, padx=(20, 4))
        self._plot_type = tk.StringVar(value="Fläche")
        self._make_option_menu(top, self._plot_type, self._TYPES, row=0, col=3)

        # Colormap
        tk.Label(top, text="Farbe:", **lbl_cfg).grid(row=0, column=4, padx=(16, 4))
        self._cmap = tk.StringVar(value="plasma")
        self._make_option_menu(top, self._cmap, self._CMAPS, row=0, col=5)

        # Bereichs-Einträge (Zeile 1)
        self._xmin, self._xmax = self._range_pair(top, "x", 0, 1)
        self._ymin, self._ymax = self._range_pair(top, "y", 2, 3)
        self._pts = self._single_range(top, "Punkte:", 4, "60")

        self.btn(top, "🌐 Zeichnen", "btn_op", self._draw,
                 width=12, height=1, fontsize=12).grid(
                     row=1, column=10, padx=16, sticky="w")

        # Canvas
        cf = tk.Frame(parent, bg=T["bg"])
        cf.pack(fill="both", expand=True, padx=4, pady=(0, 4))
        self._fig = Figure(facecolor=T["plot_fig"])
        self._ax  = self._fig.add_subplot(111, projection="3d")
        self._ax.set_facecolor(T["plot_bg"])
        cv = FigureCanvasTkAgg(self._fig, master=cf)
        cv.get_tk_widget().pack(fill="both", expand=True)
        tbf = tk.Frame(cf, bg=T["bg2"])
        tbf.pack(fill="x")
        tb = NavigationToolbar2Tk(cv, tbf)
        tb.config(bg=T["bg2"]); tb.update()
        self._cv = cv
        self._fig.canvas.draw()

    def _make_option_menu(self, parent, var, options, row, col) -> None:
        mc = self._menu_cfg()
        om = tk.OptionMenu(parent, var, *options)
        om.config(**mc, width=10)
        om["menu"].config(bg=self.T["btn_func"], fg=self.T["fg"],
                          font=("SF Pro Display", 11))
        om.grid(row=row, column=col, padx=4)

    def _range_pair(self, parent, axis, col_from, col_to) -> tuple[tk.Entry, tk.Entry]:
        T = self.T
        lc = dict(bg=T["bg"], fg=T["fg"], font=("SF Pro Display", 11))
        ec = dict(bg=T["bg2"], fg=T["fg"], insertbackground=T["fg"],
                  font=("SF Mono", 12), relief="flat", bd=0, width=6)
        tk.Label(parent, text=f"{axis} von:", **lc).grid(
            row=1, column=col_from * 2, sticky="w", pady=4)
        e1 = tk.Entry(parent, **ec); e1.insert(0, "-5")
        e1.grid(row=1, column=col_from * 2 + 1, padx=4, ipady=3, sticky="w")
        tk.Label(parent, text=f"{axis} bis:", **lc).grid(
            row=1, column=col_to * 2, sticky="w", pady=4)
        e2 = tk.Entry(parent, **ec); e2.insert(0, "5")
        e2.grid(row=1, column=col_to * 2 + 1, padx=4, ipady=3, sticky="w")
        return e1, e2

    def _single_range(self, parent, label, col, default) -> tk.Entry:
        T = self.T
        tk.Label(parent, text=label, bg=T["bg"], fg=T["fg"],
                 font=("SF Pro Display", 11)).grid(row=1, column=col * 2, sticky="w")
        e = tk.Entry(parent, bg=T["bg2"], fg=T["fg"], insertbackground=T["fg"],
                     font=("SF Mono", 12), relief="flat", bd=0, width=6)
        e.insert(0, default)
        e.grid(row=1, column=col * 2 + 1, padx=4, ipady=3, sticky="w")
        return e

    def _draw(self) -> None:
        T = self.T
        try:
            xmin = float(self._xmin.get()); xmax = float(self._xmax.get())
            ymin = float(self._ymin.get()); ymax = float(self._ymax.get())
            pts  = max(5, int(self._pts.get()))
        except ValueError:
            messagebox.showerror("Fehler", "Ungültiger Bereich.")
            return

        X, Y = np.meshgrid(np.linspace(xmin, xmax, pts),
                           np.linspace(ymin, ymax, pts))
        try:
            Z = safe_eval(prep_expr(self._expr.get().strip()), {"x": X, "y": Y})
            Z = np.where(np.isfinite(Z), Z, np.nan)
        except Exception as ex:
            messagebox.showerror("Ausdruck-Fehler", str(ex))
            return

        self._fig.clf()
        ax = self._fig.add_subplot(111, projection="3d")
        ax.set_facecolor(T["plot_bg"])
        ax.tick_params(colors=T["plot_tick"], labelsize=8)
        self._fig.patch.set_facecolor(T["plot_fig"])

        cmap = self._cmap.get()
        match self._plot_type.get():
            case "Fläche":
                ax.plot_surface(X, Y, Z, cmap=cmap, alpha=0.9, linewidth=0)
            case "Drahtgitter":
                ax.plot_wireframe(X, Y, Z, color=PLOT_COLORS[0], linewidth=0.6, alpha=0.7)
            case "Kontur":
                ax.contourf(X, Y, Z, zdir="z", offset=np.nanmin(Z),
                            cmap=cmap, alpha=0.9)
                ax.contour(X, Y, Z, colors="white", linewidths=0.5, alpha=0.5)

        ax.set_xlabel("x",     color=T["plot_tick"], fontsize=9)
        ax.set_ylabel("y",     color=T["plot_tick"], fontsize=9)
        ax.set_zlabel("f(x,y)",color=T["plot_tick"], fontsize=9)
        ax.set_title(self._expr.get(), color=T["fg_dim"], fontsize=10)
        self._fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
        self._fig.canvas.draw()


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 4 – GLEICHUNGSLÖSER
# ═══════════════════════════════════════════════════════════════════════════════
class EquationTab(_BaseTab):
    """Quadratisch · Lineares System · Numerischer Nullstellenfinder."""

    def build(self, parent: tk.Widget) -> None:
        T = self.T
        main = tk.Frame(parent, bg=T["bg"])
        main.pack(fill="both", expand=True, padx=20, pady=16)

        hdr = dict(bg=T["bg"], fg=T["accent"], font=("SF Pro Display", 14, "bold"))
        sep = dict(bg=T["bg3"], height=2)

        self._build_quadratic(main, hdr)
        tk.Frame(main, **sep).grid(row=3, column=0, columnspan=7, sticky="ew", pady=14)
        self._build_linear(main, hdr)
        tk.Frame(main, **sep).grid(row=9, column=0, columnspan=7, sticky="ew", pady=14)
        self._build_numerical(main, hdr)

    # ── Quadratisch ───────────────────────────────────────────────────────────
    def _build_quadratic(self, parent, hdr: dict) -> None:
        T = self.T
        tk.Label(parent, text="📐 Quadratische Gleichung  ax² + bx + c = 0",
                 **hdr).grid(row=0, column=0, columnspan=6, sticky="w", pady=(0, 8))

        self._qa = self.ent(parent, width=8)
        self._qb = self.ent(parent, width=8)
        self._qc = self.ent(parent, width=8)

        for ci, (lbl_t, entry) in enumerate(
            [("a =", self._qa), ("b =", self._qb), ("c =", self._qc)]
        ):
            tk.Label(parent, text=lbl_t, bg=T["bg"], fg=T["fg"],
                     font=("SF Pro Display", 12)).grid(
                row=1, column=ci * 2, sticky="e", padx=(16, 4))
            entry.insert(0, "1")
            entry.grid(row=1, column=ci * 2 + 1, padx=4, ipady=5, sticky="w")

        self.btn(parent, "Lösen", "btn_sci", self._solve_quad,
                 width=8, height=1, fontsize=12).grid(
                     row=1, column=6, padx=12, sticky="w")

        self._quad_res = tk.Label(
            parent, text="", bg=T["bg"], fg=T["btn_equal"],
            font=("SF Mono", 13))
        self._quad_res.grid(row=2, column=0, columnspan=7, sticky="w", pady=4, padx=16)

    def _solve_quad(self) -> None:
        try:
            a = float(self._qa.get())
            b = float(self._qb.get())
            c = float(self._qc.get())
            if a == 0:
                self._quad_res.config(text="a darf nicht 0 sein.")
                return
            D = b**2 - 4*a*c
            if D > 0:
                x1 = (-b + math.sqrt(D)) / (2 * a)
                x2 = (-b - math.sqrt(D)) / (2 * a)
                self._quad_res.config(
                    text=f"Δ={fmt(D)} > 0  →  x₁={fmt(x1)},  x₂={fmt(x2)}")
            elif D == 0:
                x = -b / (2 * a)
                self._quad_res.config(
                    text=f"Δ=0  →  x={fmt(x)}  (doppelte Nullstelle)")
            else:
                r = -b / (2 * a)
                i = math.sqrt(-D) / (2 * a)
                self._quad_res.config(
                    text=f"Δ={fmt(D)} < 0  →  x₁={fmt(r)}+{fmt(i)}i,  x₂={fmt(r)}-{fmt(i)}i")
        except Exception as ex:
            self._quad_res.config(text=f"Fehler: {ex}")

    # ── Lineares System ───────────────────────────────────────────────────────
    def _build_linear(self, parent, hdr: dict) -> None:
        T = self.T
        tk.Label(parent, text="🔢 Lineares Gleichungssystem  Ax = b",
                 **hdr).grid(row=4, column=0, columnspan=6, sticky="w", pady=(0, 8))

        ctrl = tk.Frame(parent, bg=T["bg"])
        ctrl.grid(row=5, column=0, columnspan=7, sticky="w", pady=4)
        tk.Label(ctrl, text="Größe n×n:", bg=T["bg"], fg=T["fg"],
                 font=("SF Pro Display", 12)).pack(side="left")

        self._lin_n = tk.IntVar(value=2)
        for n in (2, 3, 4):
            tk.Radiobutton(
                ctrl, text=str(n), variable=self._lin_n, value=n,
                bg=T["bg"], fg=T["fg"], selectcolor=T["bg3"],
                activebackground=T["bg"], font=("SF Pro Display", 12),
                command=self._rebuild_lin_matrix,
            ).pack(side="left", padx=6)

        self._lin_frame = tk.Frame(parent, bg=T["bg"])
        self._lin_frame.grid(row=6, column=0, columnspan=7, sticky="w", pady=4)
        self._lin_entries:   list[list[tk.Entry]] = []
        self._lin_b_entries: list[tk.Entry]       = []
        self._rebuild_lin_matrix()

        self.btn(parent, "Lösen", "btn_sci", self._solve_lin,
                 width=8, height=1, fontsize=12).grid(
                     row=7, column=0, pady=8, sticky="w")

        self._lin_res = tk.Label(
            parent, text="", bg=T["bg"], fg=T["btn_equal"],
            font=("SF Mono", 12), justify="left")
        self._lin_res.grid(row=8, column=0, columnspan=7, sticky="w", padx=4)

    def _rebuild_lin_matrix(self) -> None:
        for w in self._lin_frame.winfo_children():
            w.destroy()
        self._lin_entries.clear()
        self._lin_b_entries.clear()

        n = self._lin_n.get()
        T = self.T
        ec = dict(bg=T["bg2"], fg=T["fg"], insertbackground=T["fg"],
                  font=("SF Mono", 12), relief="flat", bd=0, width=6)

        for r in range(n):
            row_entries = []
            for c in range(n):
                e = tk.Entry(self._lin_frame, **ec)
                e.insert(0, "1" if r == c else "0")
                e.grid(row=r, column=c, padx=3, pady=2, ipady=4)
                row_entries.append(e)
            self._lin_entries.append(row_entries)
            tk.Label(self._lin_frame, text=" x = ",
                     bg=T["bg"], fg=T["fg_dim"],
                     font=("SF Pro Display", 12)).grid(row=r, column=n, padx=4)
            b = tk.Entry(self._lin_frame, **ec)
            b.insert(0, str(r + 1))
            b.grid(row=r, column=n + 1, padx=3, pady=2, ipady=4)
            self._lin_b_entries.append(b)

    def _solve_lin(self) -> None:
        try:
            n = self._lin_n.get()
            A = np.array(
                [[float(self._lin_entries[r][c].get()) for c in range(n)]
                 for r in range(n)], dtype=float)
            b = np.array(
                [float(self._lin_b_entries[r].get()) for r in range(n)], dtype=float)
            x = la.solve(A, b)
            self._lin_res.config(
                text=",   ".join(f"x{i+1}={fmt(xi)}" for i, xi in enumerate(x)))
        except la.LinAlgError:
            self._lin_res.config(text="Singuläre Matrix – kein eindeutiger Lösung.")
        except Exception as ex:
            self._lin_res.config(text=f"Fehler: {ex}")

    # ── Numerischer Löser ─────────────────────────────────────────────────────
    def _build_numerical(self, parent, hdr: dict) -> None:
        T = self.T
        tk.Label(parent, text="🔍 Numerischer Nullstellen-Finder  f(x) = 0",
                 **hdr).grid(row=10, column=0, columnspan=6, sticky="w", pady=(0, 8))

        row_f = tk.Frame(parent, bg=T["bg"])
        row_f.grid(row=11, column=0, columnspan=7, sticky="w")

        tk.Label(row_f, text="f(x) =", bg=T["bg"], fg=T["fg"],
                 font=("SF Pro Display", 12)).pack(side="left")
        self._num_expr = tk.Entry(
            row_f, bg=T["bg2"], fg=T["fg"], insertbackground=T["fg"],
            font=("SF Mono", 12), relief="flat", bd=0, width=30)
        self._num_expr.insert(0, "x**3 - 2*x - 5")
        self._num_expr.pack(side="left", padx=8, ipady=4)

        tk.Label(row_f, text="Startpunkt:", bg=T["bg"], fg=T["fg"],
                 font=("SF Pro Display", 12)).pack(side="left", padx=(16, 4))
        self._num_x0 = tk.Entry(
            row_f, bg=T["bg2"], fg=T["fg"], insertbackground=T["fg"],
            font=("SF Mono", 12), relief="flat", bd=0, width=8)
        self._num_x0.insert(0, "2")
        self._num_x0.pack(side="left", ipady=4)

        self.btn(row_f, "Suchen", "btn_sci", self._solve_num,
                 width=8, height=1, fontsize=12).pack(side="left", padx=12)

        self._num_res = tk.Label(
            parent, text="", bg=T["bg"], fg=T["btn_equal"],
            font=("SF Mono", 13))
        self._num_res.grid(row=12, column=0, columnspan=7, sticky="w", pady=4)

    def _solve_num(self) -> None:
        expr_str = prep_expr(self._num_expr.get())
        try:
            x0  = float(self._num_x0.get())
            f   = lambda x: safe_eval(expr_str, {"x": x})
            sol = opt.brentq(f, x0 - 50, x0 + 50, xtol=1e-12, maxiter=200)
            self._num_res.config(
                text=f"x = {sol:.14g}   (f(x) ≈ {f(sol):.2e})")
        except Exception:
            try:
                sol = opt.newton(f, x0, tol=1e-12, maxiter=200)
                self._num_res.config(
                    text=f"x = {sol:.14g}   (f(x) ≈ {f(sol):.2e})")
            except Exception as ex2:
                self._num_res.config(text=f"Keine Lösung gefunden: {ex2}")


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 5 – MATRIX-RECHNER
# ═══════════════════════════════════════════════════════════════════════════════
class MatrixTab(_BaseTab):
    """Addition, Subtraktion, Multiplikation, det, inv, Transponierte, Eigenwerte."""

    _OPERATIONS = [
        ("A + B",        "add"),
        ("A − B",        "sub"),
        ("A × B",        "mul"),
        ("A · Skalar",   "scalar"),
        ("det(A)",       "det"),
        ("A⁻¹",          "inv"),
        ("Aᵀ",           "T"),
        ("Rang(A)",      "rank"),
        ("Eigenwerte A", "eig"),
    ]

    def build(self, parent: tk.Widget) -> None:
        T = self.T
        main = tk.Frame(parent, bg=T["bg"])
        main.pack(fill="both", expand=True, padx=16, pady=12)

        tk.Label(main, text="🔢 Matrix-Rechner",
                 bg=T["bg"], fg=T["accent"],
                 font=("SF Pro Display", 13, "bold")).grid(
            row=0, column=0, columnspan=12, sticky="w", pady=(0, 10))

        # Größenauswahl
        sz_f = tk.Frame(main, bg=T["bg"])
        sz_f.grid(row=1, column=0, columnspan=12, sticky="w", pady=4)
        tk.Label(sz_f, text="Größe:", bg=T["bg"], fg=T["fg"],
                 font=("SF Pro Display", 11)).pack(side="left")
        self._mat_n = tk.IntVar(value=2)
        for n in (2, 3, 4):
            tk.Radiobutton(sz_f, text=f"{n}×{n}", variable=self._mat_n, value=n,
                           bg=T["bg"], fg=T["fg"], selectcolor=T["bg3"],
                           activebackground=T["bg"],
                           font=("SF Pro Display", 11),
                           command=self._rebuild_matrices).pack(side="left", padx=6)

        # Matrix-Eingabe-Frames
        self._mat_a_frame = tk.Frame(main, bg=T["bg"])
        self._mat_a_frame.grid(row=2, column=0, columnspan=5,
                               sticky="nw", padx=(0, 20), pady=4)
        self._mat_b_frame = tk.Frame(main, bg=T["bg"])
        self._mat_b_frame.grid(row=2, column=5, columnspan=5, sticky="nw", pady=4)
        self._mat_a_ent: list[list[tk.Entry]] = []
        self._mat_b_ent: list[list[tk.Entry]] = []
        self._rebuild_matrices()

        # Operationen
        ops_f = tk.Frame(main, bg=T["bg"])
        ops_f.grid(row=3, column=0, columnspan=12, sticky="w", pady=10)
        for label, op_key in self._OPERATIONS:
            self.btn(ops_f, label, "btn_sci", lambda k=op_key: self._run_op(k),
                     width=10, height=1, fontsize=11).pack(side="left", padx=3)

        # Skalar-Eingabe
        sk_f = tk.Frame(main, bg=T["bg"])
        sk_f.grid(row=4, column=0, columnspan=12, sticky="w")
        tk.Label(sk_f, text="Skalar:", bg=T["bg"], fg=T["fg"],
                 font=("SF Pro Display", 11)).pack(side="left")
        self._scalar_e = tk.Entry(
            sk_f, bg=T["bg2"], fg=T["fg"], insertbackground=T["fg"],
            font=("SF Mono", 12), relief="flat", bd=0, width=8)
        self._scalar_e.insert(0, "2")
        self._scalar_e.pack(side="left", padx=6, ipady=4)

        # Ergebnis-Anzeige
        self._result_lbl = tk.Label(
            main, text="", bg=T["bg"], fg=T["btn_equal"],
            font=("SF Mono", 12), justify="left", anchor="w")
        self._result_lbl.grid(row=5, column=0, columnspan=12, sticky="w", pady=8)

    def _rebuild_matrices(self) -> None:
        for frame, entries in [
            (self._mat_a_frame, self._mat_a_ent),
            (self._mat_b_frame, self._mat_b_ent),
        ]:
            for w in frame.winfo_children():
                w.destroy()
            entries.clear()

        n = self._mat_n.get()
        T = self.T
        ec = dict(bg=T["bg2"], fg=T["fg"], insertbackground=T["fg"],
                  font=("SF Mono", 12), relief="flat", bd=0, width=7)

        for title, frame, entries, default in [
            ("Matrix A", self._mat_a_frame, self._mat_a_ent,
             lambda r, c: "1" if r == c else "0"),
            ("Matrix B", self._mat_b_frame, self._mat_b_ent,
             lambda r, c: "1"),
        ]:
            tk.Label(frame, text=title, bg=T["bg"], fg=T["accent"],
                     font=("SF Pro Display", 12, "bold")).grid(
                row=0, column=0, columnspan=n, pady=(0, 4))
            for r in range(n):
                row_entries = []
                for c in range(n):
                    e = tk.Entry(frame, **ec)
                    e.insert(0, default(r, c))
                    e.grid(row=r + 1, column=c, padx=2, pady=2, ipady=5)
                    row_entries.append(e)
                entries.append(row_entries)

    def _read_matrix(self, entries: list[list[tk.Entry]]) -> np.ndarray:
        return np.array(
            [[float(entries[r][c].get()) for c in range(len(entries[r]))]
             for r in range(len(entries))],
            dtype=float,
        )

    def _run_op(self, op: str) -> None:
        try:
            A = self._read_matrix(self._mat_a_ent)
            B = self._read_matrix(self._mat_b_ent) if op in ("add","sub","mul") else None

            match op:
                case "add":    R = A + B
                case "sub":    R = A - B
                case "mul":    R = A @ B
                case "scalar": R = A * float(self._scalar_e.get())
                case "det":    R = la.det(A)
                case "inv":    R = la.inv(A)
                case "T":      R = A.T
                case "rank":   R = np.linalg.matrix_rank(A)
                case "eig":    R, _ = la.eig(A)
                case _:        return

            if isinstance(R, np.ndarray) and R.ndim == 2:
                text = "\n".join(
                    "  [" + "  ".join(f"{v:10.4g}" for v in row) + "]"
                    for row in R)
            elif isinstance(R, np.ndarray):
                text = "  [" + "  ".join(f"{v:.6g}" for v in R) + "]"
            else:
                text = f"  {R:.10g}"
            self._result_lbl.config(text=text)
        except Exception as ex:
            self._result_lbl.config(text=f"Fehler: {ex}")


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 6 – EINHEITENUMRECHNER
# ═══════════════════════════════════════════════════════════════════════════════
class UnitsTab(_BaseTab):
    """Umrechnung zwischen Einheiten aus 10 Kategorien."""

    def build(self, parent: tk.Widget) -> None:
        T = self.T
        self._last_result: str | None = None

        tk.Label(parent, text="📐 Einheitenumrechner",
                 bg=T["bg"], fg=T["accent"],
                 font=("SF Pro Display", 16, "bold")).pack(padx=16, pady=(14, 6), anchor="w")

        form = tk.Frame(parent, bg=T["bg"], padx=20)
        form.pack(fill="x")

        lbl_cfg = dict(bg=T["bg"], fg=T["fg"], font=("SF Pro Display", 12), anchor="w")
        ent_cfg = dict(bg=T["bg2"], fg=T["fg"], insertbackground=T["fg"],
                       font=("SF Pro Display", 14), relief="flat", bd=0, width=22)
        mc = self._menu_cfg()

        # Kategorie
        tk.Label(form, text="Kategorie", **lbl_cfg).grid(
            row=0, column=0, sticky="w", pady=4)
        self._cat_var = tk.StringVar(value="Länge")
        cat_menu = tk.OptionMenu(form, self._cat_var, *UNITS.keys(),
                                 command=self._on_category_change)
        cat_menu.config(**mc, width=18)
        cat_menu["menu"].config(bg=T["btn_func"], fg=T["fg"],
                                font=("SF Pro Display", 11))
        cat_menu.grid(row=0, column=1, sticky="w", padx=8, pady=4)

        # Wert-Eingabe
        tk.Label(form, text="Wert", **lbl_cfg).grid(row=1, column=0, sticky="w", pady=4)
        self._val_entry = tk.Entry(form, **ent_cfg)
        self._val_entry.insert(0, "1")
        self._val_entry.grid(row=1, column=1, sticky="w", padx=8, pady=4, ipady=6)
        self._val_entry.bind("<KeyRelease>", lambda _: self._convert())

        # Von / Nach
        self._from_var = tk.StringVar()
        self._to_var   = tk.StringVar()
        for row_i, (label, var) in enumerate(
            [("Von", self._from_var), ("Nach", self._to_var)], start=2
        ):
            tk.Label(form, text=label, **lbl_cfg).grid(
                row=row_i, column=0, sticky="w", pady=4)
            mw = tk.OptionMenu(form, var, "")
            mw.config(**mc, width=18)
            mw["menu"].config(bg=T["btn_func"], fg=T["fg"],
                              font=("SF Pro Display", 11))
            mw.grid(row=row_i, column=1, sticky="w", padx=8, pady=4)
            setattr(self, f"_{'from' if row_i == 2 else 'to'}_menu", mw)
            var.trace_add("write", lambda *_: self._convert())

        # Buttons
        bf = tk.Frame(form, bg=T["bg"])
        bf.grid(row=4, column=0, columnspan=2, pady=8, sticky="w")
        self.btn(bf, "⇄ Umrechnen", "btn_op",   self._convert,     width=12, height=1, fontsize=12).pack(side="left")
        self.btn(bf, "⇅ Tauschen",  "btn_func", self._swap_units,  width=10, height=1, fontsize=12).pack(side="left", padx=8)

        # Ergebnis
        self._result_lbl = tk.Label(
            parent, text="",
            bg=T["bg2"], fg=T["btn_equal"],
            font=("SF Pro Display", 20, "bold"),
            anchor="w", padx=20, pady=12)
        self._result_lbl.pack(fill="x", padx=20, pady=4)

        self.btn(parent, "➡ Ergebnis in Rechner übernehmen", "btn_sci",
                 self._send_to_calc, width=30, height=1, fontsize=12).pack(
                     anchor="w", padx=20, pady=(0, 8))

        self._on_category_change("Länge")

    def _on_category_change(self, cat: str) -> None:
        units = list(UNITS[cat].keys())
        self.fill_option_menu(self._from_menu, self._from_var, units, units[0])
        self.fill_option_menu(self._to_menu,   self._to_var,   units, units[1])
        self._result_lbl.config(text="")

    def _convert(self) -> None:
        try:
            val = float(self._val_entry.get().replace(",", "."))
            cat = self._cat_var.get()
            src = self._from_var.get()
            dst = self._to_var.get()

            if cat == "Temperatur":
                result = convert_temperature(val, src, dst)
            else:
                f = UNITS[cat]
                result = (val / f[src]) * f[dst]

            if src == dst:
                self._result_lbl.config(text=f"{fmt(val)} {src}")
                self._last_result = fmt(val)
            else:
                self._result_lbl.config(
                    text=f"{fmt(val)} {src}  =  {fmt(result)} {dst}")
                self._last_result = fmt(result)
        except Exception:
            self._result_lbl.config(text="Ungültige Eingabe")
            self._last_result = None

    def _swap_units(self) -> None:
        a, b = self._from_var.get(), self._to_var.get()
        self._from_var.set(b)
        self._to_var.set(a)
        self._convert()

    def _send_to_calc(self) -> None:
        if self._last_result is None:
            return
        self.app.calc.current    = self._last_result
        self.app.calc.just_equal = True
        self.app.update_display()
        self.app.nb.select(0)