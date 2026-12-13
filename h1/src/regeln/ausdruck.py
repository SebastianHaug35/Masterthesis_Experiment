"""Sichere Auswertung kleiner Bedingungen über die Felder eines Befehls.

Feldregeln und Bedingungen von Declare-Constraints sind Ausdrücke in Python-Syntax, die nur lesen und rechnen
dürfen. Verfügbare Namen:

    p   Parameter des geprüften Befehls (Dictionary, Zugriff p.issi oder p["issi"])
    k   Kontext des Falls (Profil, Listen, Zielwerte), Zugriff wie bei p
    a   bei Declare-Bedingungen mit Korrelation: Parameter des früheren Ereignisses

Erlaubt sind Zahlen, Zeichenketten, Listen, Vergleiche (auch verkettet), in / not in, and / or / not, + - * / // %
**, Funktionen abs, len, min, max, all, any, int, float, round, set, sorted und Generatorausdrücke
(z. B. all(b.id in p.eingeladen for b in k.bewerbende if b.geeignet)). Alles andere (Importe, Attribute mit
Unterstrich, Lambdas, Zuweisungen) wird abgelehnt.
"""
from __future__ import annotations

import ast
import operator

_BINOP = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
          ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: operator.pow,
          ast.BitAnd: operator.and_, ast.BitOr: operator.or_, ast.LShift: operator.lshift,
          ast.RShift: operator.rshift}
_CMP = {ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt, ast.LtE: operator.le, ast.Gt: operator.gt,
        ast.GtE: operator.ge, ast.In: lambda a, b: a in b, ast.NotIn: lambda a, b: a not in b}
_FUNKTIONEN = {"abs": abs, "len": len, "min": min, "max": max, "all": all, "any": any, "int": int, "float": float,
               "round": round, "set": set, "sorted": sorted}


class AusdruckFehler(ValueError):
    """Ausdruck ist syntaktisch falsch, verwendet Unerlaubtes oder greift auf ein fehlendes Feld zu."""


class _Dict(dict):
    """Dictionary mit Punktzugriff (p.issi)."""


def _wrap(x):
    if isinstance(x, dict) and not isinstance(x, _Dict):
        return _Dict({k: _wrap(v) for k, v in x.items()})
    if isinstance(x, list):
        return [_wrap(v) for v in x]
    return x


def pruefe_syntax(ausdruck: str) -> None:
    """Wirft AusdruckFehler, wenn der Ausdruck nicht erlaubt ist (ohne ihn auszuwerten)."""
    try:
        baum = ast.parse(ausdruck, mode="eval")
    except SyntaxError as e:
        raise AusdruckFehler(f"Syntaxfehler: {e.msg}") from None
    for knoten in ast.walk(baum):
        if isinstance(knoten, ast.Attribute) and knoten.attr.startswith("_"):
            raise AusdruckFehler("Attribute mit Unterstrich sind nicht erlaubt")
        if isinstance(knoten, (ast.Lambda, ast.NamedExpr, ast.Await, ast.Yield, ast.YieldFrom, ast.Starred,
                               ast.DictComp, ast.SetComp)):
            raise AusdruckFehler(f"nicht erlaubt: {type(knoten).__name__}")


def werte_aus(ausdruck: str, **namen) -> object:
    pruefe_syntax(ausdruck)
    umgebung = {k: _wrap(v) for k, v in namen.items()}
    return _Auswerter(umgebung).wert(ast.parse(ausdruck, mode="eval").body)


def ist_wahr(ausdruck: str | None, **namen) -> bool:
    """Leerer Ausdruck gilt als wahr (keine Bedingung)."""
    if not ausdruck or not ausdruck.strip():
        return True
    return bool(werte_aus(ausdruck, **namen))


class _Auswerter:
    def __init__(self, umgebung: dict):
        self.umgebung = umgebung

    def wert(self, n):  # noqa: C901 - ein Fall je Knotentyp
        if isinstance(n, ast.Constant):
            return n.value
        if isinstance(n, ast.Name):
            if n.id in self.umgebung:
                return self.umgebung[n.id]
            if n.id in ("True", "False", "None"):
                return {"True": True, "False": False, "None": None}[n.id]
            raise AusdruckFehler(f"unbekannter Name '{n.id}'")
        if isinstance(n, ast.Attribute):
            basis = self.wert(n.value)
            if isinstance(basis, dict):
                if n.attr not in basis:
                    raise AusdruckFehler(f"Feld '{n.attr}' fehlt")
                return basis[n.attr]
            raise AusdruckFehler(f"Zugriff .{n.attr} auf {type(basis).__name__}")
        if isinstance(n, ast.Subscript):
            basis, index = self.wert(n.value), self.wert(n.slice)
            try:
                return basis[index]
            except (KeyError, IndexError, TypeError) as e:
                raise AusdruckFehler(f"Zugriff [{index!r}] fehlgeschlagen: {e}") from None
        if isinstance(n, (ast.List, ast.Tuple)):
            return [self.wert(e) for e in n.elts]
        if isinstance(n, ast.Set):
            return {self.wert(e) for e in n.elts}
        if isinstance(n, ast.Dict):
            return {self.wert(k): self.wert(v) for k, v in zip(n.keys, n.values)}
        if isinstance(n, ast.BoolOp):
            if isinstance(n.op, ast.And):
                ergebnis = True
                for e in n.values:
                    ergebnis = self.wert(e)
                    if not ergebnis:
                        return ergebnis
                return ergebnis
            ergebnis = False
            for e in n.values:
                ergebnis = self.wert(e)
                if ergebnis:
                    return ergebnis
            return ergebnis
        if isinstance(n, ast.UnaryOp):
            w = self.wert(n.operand)
            if isinstance(n.op, ast.Not):
                return not w
            if isinstance(n.op, ast.USub):
                return -w
            if isinstance(n.op, ast.UAdd):
                return +w
            raise AusdruckFehler(f"nicht erlaubt: {type(n.op).__name__}")
        if isinstance(n, ast.BinOp):
            op = _BINOP.get(type(n.op))
            if op is None:
                raise AusdruckFehler(f"nicht erlaubt: {type(n.op).__name__}")
            try:
                return op(self.wert(n.left), self.wert(n.right))
            except (TypeError, ZeroDivisionError) as e:
                raise AusdruckFehler(str(e)) from None
        if isinstance(n, ast.Compare):
            links = self.wert(n.left)
            for op, rechts_knoten in zip(n.ops, n.comparators):
                rechts = self.wert(rechts_knoten)
                try:
                    if not _CMP[type(op)](links, rechts):
                        return False
                except TypeError as e:
                    raise AusdruckFehler(str(e)) from None
                links = rechts
            return True
        if isinstance(n, ast.IfExp):
            return self.wert(n.body) if self.wert(n.test) else self.wert(n.orelse)
        if isinstance(n, ast.Call):
            if not isinstance(n.func, ast.Name) or n.func.id not in _FUNKTIONEN or n.keywords:
                raise AusdruckFehler("nur abs, len, min, max, all, any, int, float, round, set, sorted erlaubt")
            argumente = [self.wert(a) for a in n.args]
            try:
                return _FUNKTIONEN[n.func.id](*argumente)
            except (TypeError, ValueError) as e:
                raise AusdruckFehler(str(e)) from None
        if isinstance(n, (ast.GeneratorExp, ast.ListComp)):
            return list(self._comp(n.elt, n.generators, 0))
        raise AusdruckFehler(f"nicht erlaubt: {type(n).__name__}")

    def _comp(self, elt, gens, i):
        if i == len(gens):
            yield self.wert(elt)
            return
        g = gens[i]
        if not isinstance(g.target, ast.Name):
            raise AusdruckFehler("nur einfache Laufvariablen erlaubt")
        alt = self.umgebung.get(g.target.id, _FEHLT := object())
        try:
            for x in self.wert(g.iter):
                self.umgebung[g.target.id] = x
                if all(self.wert(b) for b in g.ifs):
                    yield from self._comp(elt, gens, i + 1)
        finally:
            if alt is _FEHLT:
                self.umgebung.pop(g.target.id, None)
            else:
                self.umgebung[g.target.id] = alt
