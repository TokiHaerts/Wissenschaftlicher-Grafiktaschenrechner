"""
widgets.py
==========
Wiederverwendbare UI-Bausteine.
Alle Widgets kennen das aktive Theme-Dict (T) und passen sich an.
"""

from __future__ import annotations
import tkinter as tk
from grafik_rechner.constants import HOVER_AMOUNT
from grafik_rechner.utils import hex_lighten, hex_darken


# ── Button-Fabrik ─────────────────────────────────────────────────────────────
def make_button(
    parent: tk.Widget,
    text: str,
    color_key: str,
    theme: dict[str, str],
    cmd,
    *,
    is_dark: bool = True,
    width: int = 5,
    height: int = 2,
    fontsize: int = 14,
) -> tk.Button:
    """
    Erstellt einen einheitlich gestalteten Taschenrechner-Button.

    color_key muss ein Schlüssel des Theme-Dicts sein, z. B. 'btn_num'.
    """
    bg = theme[color_key]
    # Textfarbe: Operatoren haben dunklen Text im Light-Mode
    fg = theme["fg"] if color_key in ("btn_num", "btn_func") else theme["fg"]
    if color_key == "btn_op" and not is_dark:
        fg = "#1c1c1e"

    hover = hex_lighten(bg, HOVER_AMOUNT) if is_dark else hex_darken(bg, 0.10)

    btn = tk.Button(
        parent,
        text=text,
        width=width,
        height=height,
        font=("SF Pro Display", fontsize, "bold"),
        bg=bg, fg=fg,
        activebackground=hover, activeforeground=fg,
        relief="flat", bd=0, cursor="hand2",
        command=cmd,
    )
    btn.bind("<Enter>", lambda _: btn.configure(bg=hover))
    btn.bind("<Leave>", lambda _: btn.configure(bg=bg))
    return btn


# ── Verlauf-Panel ─────────────────────────────────────────────────────────────
class HistoryPanel:
    """
    Scrollbare Verlaufs-Liste mit Kopieren- und Löschen-Button.
    Wird als rechte Spalte im Rechner-Tab eingebettet.

    Nutzung:
        panel = HistoryPanel(outer_frame, theme, on_copy=..., on_clear=...)
        panel.grid(row=0, column=2, sticky="nsew")
        panel.refresh(calc.history)
    """

    def __init__(
        self,
        parent: tk.Widget,
        theme: dict[str, str],
        is_dark: bool,
        on_copy: callable,
        on_clear: callable,
        on_pick: callable,
    ) -> None:
        self._on_pick = on_pick
        T = theme

        self._frame = tk.Frame(parent, bg=T["bg"])

        # Header
        hdr = tk.Frame(self._frame, bg=T["bg"])
        hdr.pack(fill="x", padx=8, pady=(8, 4))

        tk.Label(
            hdr, text="Verlauf", bg=T["bg"], fg=T["accent"],
            font=("SF Pro Display", 13, "bold"),
        ).pack(side="left")

        btn_box = tk.Frame(hdr, bg=T["bg"])
        btn_box.pack(side="right")
        for txt, ck, cmd in [("📋", "btn_sci", on_copy), ("🗑", "btn_func", on_clear)]:
            make_button(
                btn_box, txt, ck, theme, cmd,
                is_dark=is_dark, width=3, height=1, fontsize=11,
            ).pack(side="left", padx=2)

        # Listbox
        cont = tk.Frame(self._frame, bg=T["bg"])
        cont.pack(fill="both", expand=True, padx=4)

        sb = tk.Scrollbar(cont, width=8, relief="flat")
        sb.pack(side="right", fill="y")

        self._lb = tk.Listbox(
            cont,
            bg=T["bg2"], fg=T["fg"],
            selectbackground=T["accent"], selectforeground="#1c1c1e",
            font=("SF Mono", 11),
            relief="flat", bd=0, activestyle="none",
            yscrollcommand=sb.set,
        )
        self._lb.pack(fill="both", expand=True)
        sb.config(command=self._lb.yview)
        self._lb.bind("<Double-Button-1>", self._on_double_click)

        tk.Label(
            self._frame, text="↑ Doppelklick = übernehmen",
            bg=T["bg"], fg=T["fg_dim"],
            font=("SF Pro Display", 9),
        ).pack(pady=(2, 6))

    # ── Öffentliche Methoden ──────────────────────────────────────────────────
    def grid(self, **kw) -> None:
        self._frame.grid(**kw)

    def refresh(self, history: list[tuple[str, str]]) -> None:
        self._lb.delete(0, "end")
        for expr, result in reversed(history):
            self._lb.insert("end", f"  {expr} = {result}")

    def _on_double_click(self, _event) -> None:
        sel = self._lb.curselection()
        if not sel:
            return
        result = self._lb.get(sel[0]).split("=")[-1].strip()
        self._on_pick(result)


# ── Einfache Hilfsfunktionen für konsistente Widgets ─────────────────────────
def make_label(parent, text: str, theme: dict, font_size: int = 12, **kw) -> tk.Label:
    return tk.Label(
        parent, text=text,
        bg=theme["bg"], fg=theme["fg"],
        font=("SF Pro Display", font_size),
        **kw,
    )


def make_entry(parent, theme: dict, width: int = 12, font_size: int = 12) -> tk.Entry:
    return tk.Entry(
        parent,
        bg=theme["bg2"], fg=theme["fg"],
        insertbackground=theme["fg"],
        font=("SF Mono", font_size),
        relief="flat", bd=0,
        width=width,
    )