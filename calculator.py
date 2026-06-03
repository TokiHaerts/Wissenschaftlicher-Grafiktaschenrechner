"""
calculator.py
=============
Zustandsmaschine für den Taschenrechner.
Kein tkinter – vollständig testbar ohne GUI.
"""

from __future__ import annotations
import math
from grafik_rechner.utils import fmt

# ── Wissenschaftliche Operationen ─────────────────────────────────────────────
SCI_OPS: dict[str, callable] = {
    # Trigonometrie (Eingabe in Grad)
    "sin":   lambda x: math.sin(math.radians(x)),
    "cos":   lambda x: math.cos(math.radians(x)),
    "tan":   lambda x: math.tan(math.radians(x)),
    "asin":  lambda x: math.degrees(math.asin(x)),
    "acos":  lambda x: math.degrees(math.acos(x)),
    "atan":  lambda x: math.degrees(math.atan(x)),
    # Hyperbolisch
    "sinh":  math.sinh,
    "cosh":  math.cosh,
    "tanh":  math.tanh,
    # Potenzen / Wurzeln
    "√":     math.sqrt,
    "√²":    lambda x: math.sqrt(abs(x)),   # auch für negative Werte
    "x²":    lambda x: x ** 2,
    "x³":    lambda x: x ** 3,
    "1/x":   lambda x: 1 / x,
    # Logarithmen / Exponential
    "log":   math.log10,
    "ln":    math.log,
    "exp":   math.exp,
    "10^x":  lambda x: 10 ** x,
    # Sonstiges
    "|x|":   abs,
    "n!":    lambda x: float(math.factorial(int(x))),
    # Konstanten (ignorieren ihr Argument)
    "π":     lambda _: math.pi,
    "e":     lambda _: math.e,
}


class Calculator:
    """
    Verwaltet den gesamten Rechner-Zustand.

    Attribute (lesbar von außen):
        current     – aktuell angezeigte Zahl (str)
        previous    – linker Operand des letzten Operators (str)
        operator    – aktuell wartender Operator (str | None)
        just_equal  – True direkt nach = oder sci-Operation
        history     – Liste aller (Ausdruck, Ergebnis)-Paare
    """

    def __init__(self) -> None:
        self.history:      list[tuple[str, str]] = []
        self._memory:      float                 = 0.0
        self._left:        float | None          = None
        self._paren_stack: list[tuple[float | None, str | None]] = []
        self.reset()

    # ── Zustand zurücksetzen ──────────────────────────────────────────────────
    def reset(self) -> None:
        self.current    = "0"
        self.previous   = ""
        self.operator   = None
        self.just_equal = False
        self._left      = None
        self._paren_stack.clear()

    # ── Zifferneingabe ────────────────────────────────────────────────────────
    def input_digit(self, digit: str) -> None:
        if self.is_error():
            return
        if self.just_equal:
            self.current    = digit
            self.just_equal = False
        elif self.current == "0":
            self.current = digit
        elif len(self.current) < 16:
            self.current += digit

    def input_dot(self) -> None:
        if self.is_error():
            return
        if self.just_equal:
            self.current    = "0."
            self.just_equal = False
        elif "." not in self.current:
            self.current += "."

    # ── Bearbeitungstasten ────────────────────────────────────────────────────
    def backspace(self) -> None:
        if self.is_error():
            self.current = "0"
            return
        if self.just_equal:
            self.current    = "0"
            self.just_equal = False
            return
        self.current = self.current[:-1] if len(self.current) > 1 else "0"

    def toggle_sign(self) -> None:
        if self.is_error() or self.current == "0":
            return
        if self.current.startswith("-"):
            self.current = self.current[1:]
        else:
            self.current = "-" + self.current

    def percent(self) -> None:
        if self.is_error():
            return
        try:
            self.current = fmt(float(self.current) / 100)
        except ValueError:
            pass

    def is_error(self) -> bool:
        return self.current == "Fehler"

    # ── Klammern ──────────────────────────────────────────────────────────────
    def open_paren(self) -> None:
        """Sichert aktuellen Operator-Kontext und startet neuen Teilausdruck."""
        if self.is_error():
            return
        self._paren_stack.append((self._left, self.operator))
        self._left      = None
        self.operator   = None
        self.current    = "0"
        self.just_equal = False

    def close_paren(self) -> None:
        """Wertet den inneren Teilausdruck aus und stellt äußeren Kontext wieder her."""
        if self.is_error() or not self._paren_stack:
            return
        if self.operator:
            self._execute()
        inner              = self.current
        self._left, self.operator = self._paren_stack.pop()
        self.current       = inner
        self.just_equal    = False

    @property
    def paren_depth(self) -> int:
        return len(self._paren_stack)

    # ── Speicher ──────────────────────────────────────────────────────────────
    def mem_store(self) -> None:
        try:
            self._memory = float(self.current)
        except ValueError:
            pass

    def mem_recall(self) -> None:
        self.current    = fmt(self._memory)
        self.just_equal = True

    def mem_clear(self) -> None:
        self._memory = 0.0

    def mem_add(self) -> None:
        try:
            self._memory += float(self.current)
        except ValueError:
            pass

    # ── Wissenschaftliche Operationen ─────────────────────────────────────────
    def apply_sci(self, fn: str) -> None:
        if self.is_error():
            return
        try:
            result          = SCI_OPS[fn](float(self.current))
            expr            = f"{fn}({self.current})"
            self.current    = fmt(result)
            self.just_equal = True
            self.history.append((expr, self.current))
        except Exception:
            self.current = "Fehler"

    # ── Grundrechenarten ──────────────────────────────────────────────────────
    def set_operator(self, op: str) -> None:
        if self.is_error():
            return
        # Kettenrechnung: vorherige Operation zuerst auswerten
        if self.operator and not self.just_equal:
            self._execute()
        self._left      = float(self.current)
        self.previous   = self.current
        self.operator   = op
        self.just_equal = False
        self.current    = "0"

    def calculate(self) -> None:
        if self.is_error():
            return
        # Noch offene Klammern automatisch schließen
        while self._paren_stack:
            self.close_paren()
        if self.operator is None:
            return
        expr = f"{self.previous} {self.operator} {self.current}"
        self._execute()
        if not self.is_error():
            self.history.append((expr, self.current))
        self.operator   = None
        self._left      = None
        self.just_equal = True

    def _execute(self) -> None:
        """Berechnet a OP b und schreibt das Ergebnis nach self.current."""
        try:
            a = self._left if self._left is not None else float(self.previous)
            b = float(self.current)
            if   self.operator == "+":    result = a + b
            elif self.operator == "−":    result = a - b
            elif self.operator == "×":    result = a * b
            elif self.operator == "÷":
                if b == 0:
                    self.current = "Fehler"
                    return
                result = a / b
            elif self.operator == "xʸ":  result = a ** b
            elif self.operator == "mod":  result = a % b
            else:
                return
            self.current = fmt(result)
            self._left   = float(self.current)
        except Exception:
            self.current = "Fehler"