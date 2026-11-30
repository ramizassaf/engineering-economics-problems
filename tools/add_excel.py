"""Add an Excel line to short solutions that show only the equation.

For each problem whose solution is short and has no code block, the answer
variable (the last calculated value printed in the solution) is traced back
through the calc lines to the item's inputs, and the expression is written
as one Excel formula. Inputs are filled by the template, so the formula
changes with every new set of numbers.

Every formula is checked before it is written: it is rendered with the
default numbers and with random draws, evaluated by a small Excel evaluator
that does not use the bank's helpers, and compared with the bank's answer.

Usage: python3 tools/add_excel.py [--write]
"""
import ast
import math
import random
import re
import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ee.engine import compute, draw, render  # noqa: E402

LIMIT = 120
SKIP = {"NPV", "IRR", "yrs", "lcm", "RATEF", "YTM", "GROWTH", "r4", "r2"}


class Tr(ast.NodeVisitor):
    def __init__(self, defs, leaves):
        self.defs, self.leaves = defs, leaves

    def x(self, node, parent_prec=0):
        prec, s = self.v(node)
        return f"({s})" if prec < parent_prec else s

    def v(self, n):
        if isinstance(n, ast.Constant):
            if isinstance(n.value, str):
                raise ValueError("string")
            return 9, repr(n.value) if not float(n.value).is_integer() else str(int(n.value))
        if isinstance(n, ast.Name):
            if n.id in self.leaves:
                return 9, f"[[{n.id}|r]]"
            if n.id in self.defs:
                return self.v(self.defs[n.id])
            raise ValueError(f"unknown {n.id}")
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
            return 6, "-" + self.x(n.operand, 7)
        if isinstance(n, ast.BinOp):
            ops = {ast.Add: ("+", 4), ast.Sub: ("-", 4), ast.Mult: ("*", 5), ast.Div: ("/", 5), ast.Pow: ("^", 7)}
            sym, p = ops[type(n.op)]
            right_p = p + 1 if sym in "-/^" else p
            left_p = p + 1 if sym == "^" else p
            return p, f"{self.x(n.left, left_p)}{sym}{self.x(n.right, right_p)}"
        if isinstance(n, ast.Compare) and len(n.ops) == 1:
            ops = {ast.Lt: "<", ast.Gt: ">", ast.LtE: "<=", ast.GtE: ">=", ast.Eq: "=", ast.NotEq: "<>"}
            return 3, f"{self.x(n.left, 4)}{ops[type(n.ops[0])]}{self.x(n.comparators[0], 4)}"
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
            f = n.func.id
            if f in SKIP:
                raise ValueError(f)
            a = [self.x(z) for z in n.args]
            if f == "FP" and isinstance(n.args[1], ast.Constant) and n.args[1].value == 1:
                return 9, f"(1+{a[0]})"
            if f == "FP":
                return 7, f"(1+{a[0]})^{self.x(n.args[1], 8)}"
            if f == "PF":
                return 7, f"(1+{a[0]})^-{self.x(n.args[1], 8)}"
            if f == "PA":
                return 9, f"PV({a[0]},{a[1]},-1)"
            if f == "AP":
                return 9, f"PMT({a[0]},{a[1]},-1)"
            if f == "FA":
                return 9, f"FV({a[0]},{a[1]},-1)"
            if f == "AF":
                return 9, f"PMT({a[0]},{a[1]},0,-1)"
            if f == "PG":
                return 5, f"(PV({a[0]},{a[1]},-1)-{self.x(n.args[1], 5)}*(1+{a[0]})^-{self.x(n.args[1], 8)})/{self.x(n.args[0], 6)}"
            if f == "AG":
                return 4, f"1/{self.x(n.args[0], 6)}-{self.x(n.args[1], 6)}/((1+{a[0]})^{self.x(n.args[1], 8)}-1)"
            if f == "PGEO":
                g, i, m = a
                return 9, (f"IF({i}={g},{self.x(n.args[2], 6)}/(1+{i}),"
                           f"(1-((1+{g})/(1+{i}))^{self.x(n.args[2], 8)})/({i}-{g}))")
            if f == "NORMS":
                return 9, f"NORM.S.DIST({a[0]},TRUE)"
            if f == "RATE":
                return 9, f"RATE({a[0]},{a[1]},-{self.x(n.args[2], 7)})"
            names = {"ln": "LN", "exp": "EXP", "sqrt": "SQRT", "abs": "ABS", "min": "MIN", "max": "MAX",
                     "floor": "INT", "ceil": "ROUNDUP", "pick": "IF"}
            if f not in names:
                raise ValueError(f)
            if f == "ceil":
                return 9, f"ROUNDUP({a[0]},0)"
            return 9, f"{names[f]}({','.join(a)})"
        raise ValueError(type(n).__name__)


# ---------------------------------------------------------------- independent Excel evaluator

def _pv(r, n, pmt, fv=0.0):
    if abs(r) < 1e-12:
        return -(pmt * n + fv)
    return -(pmt * (1 - (1 + r) ** -n) / r + fv * (1 + r) ** -n)


def _pmt(r, n, pv, fv=0.0):
    if abs(r) < 1e-12:
        return -(pv + fv) / n
    return -(pv * (1 + r) ** n + fv) * r / ((1 + r) ** n - 1)


def _fv(r, n, pmt, pv=0.0):
    if abs(r) < 1e-12:
        return -(pv + pmt * n)
    return -(pv * (1 + r) ** n + pmt * ((1 + r) ** n - 1) / r)


def _rate(n, pmt, pv):
    lo, hi = -0.95, 10.0
    f = lambda r: _pv(r, n, pmt) + pv  # noqa: E731
    for _ in range(300):
        mid = (lo + hi) / 2
        if (f(lo) > 0) == (f(mid) > 0):
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


XL = {"PV": _pv, "PMT": _pmt, "FV": _fv, "RATE": _rate, "LN": math.log, "EXP": math.exp, "SQRT": math.sqrt,
      "ABS": abs, "MIN": min, "MAX": max, "INT": math.floor, "ROUNDUP": lambda x, d: math.ceil(x),
      "IF": lambda c, a, b: a if c else b, "TRUE": True,
      "NORM_S_DIST": lambda z, c: 0.5 * (1 + math.erf(z / math.sqrt(2)))}


def xl_eval(formula):
    s = formula.lstrip("=").replace("^", "**").replace("<>", "!=").replace("NORM.S.DIST", "NORM_S_DIST")
    s = re.sub(r"(?<![<>!=])=(?!=)", "==", s)
    # numbers as numpy floats: a branch IF does not take may divide by zero, as in Excel
    s = re.sub(r"(?<![\w.])(\d+\.?\d*(?:[eE][-+]?\d+)?)", r"F(\1)", s)
    with np.errstate(all="ignore"):
        return float(eval(s, {"__builtins__": {}}, {**XL, "F": np.float64}))


# ---------------------------------------------------------------- main

def answer_var(item):
    calc_vars = [ln.split("=", 1)[0].strip() for ln in item.get("calc") or []]
    found = re.findall(r"\[\[([A-Za-z_]\w*)\|", item["solution"])
    for v in reversed(found):
        if v in calc_vars and v not in (item.get("vars") or {}):
            return v
    return None


def formula_for(item):
    # inputs, and calculated values the problem prints as given data, stay as numbers
    shown = set(re.findall(r"\[\[([A-Za-z_]\w*)\|", item.get("text", "") + " ".join(item.get("options") or [])))
    leaves = set(item.get("vars") or {}) | shown
    defs = {}
    for ln in item.get("calc") or []:
        name, expr = ln.split("=", 1)
        name = name.strip()
        if name in leaves:
            continue
        defs[name] = ast.parse(expr.strip(), mode="eval").body
    v = answer_var(item)
    if not v or v not in defs:
        return None, None
    return v, "=" + Tr(defs, leaves).x(defs[v])


def main(write):
    rng = random.Random(11)
    added = skipped = 0
    for f in sorted((ROOT / "bank").glob("ch*/*.yaml")):
        text = f.read_text(encoding="utf-8")
        data = yaml.safe_load(text)
        changed = False
        for it in data.get("items") or []:
            if it.get("kind") not in ("problem", "mcq") or not it.get("calc"):
                continue
            sol = it.get("solution") or ""
            if len(sol.strip()) >= LIMIT or "```" in sol:
                continue
            try:
                var, form = formula_for(it)
            except (ValueError, KeyError, SyntaxError) as e:
                print(f"skip {it['id']}: {e}")
                skipped += 1
                continue
            if not form or len(form) > 160:
                print(f"skip {it['id']}: {'no answer' if not form else 'long'}")
                skipped += 1
                continue
            ok = True
            for vals in [{}] + [draw(it, rng) for _ in range(40 if it.get("random") else 0)]:
                env = compute(it, vals)
                try:
                    got = xl_eval(render(form, env))
                except Exception as e:  # noqa: BLE001
                    ok = False
                    print(f"bad {it['id']}: {e} :: {render(form, env)}")
                    break
                want = env[var]
                if isinstance(want, str) or not math.isclose(got, want, rel_tol=1e-7, abs_tol=1e-6):
                    ok = False
                    print(f"bad {it['id']}: {got} vs {want} :: {render(form, env)}")
                    break
            if not ok:
                skipped += 1
                continue
            added += 1
            if write:
                old = it["solution"]
                new = old.rstrip("\n") + "\n\nفي Excel:\n\n```excel\n" + form + "\n```\n"
                # replace the exact solution block in the file text
                old_block = "\n".join("    " + ln if ln else "" for ln in old.rstrip("\n").split("\n"))
                new_block = "\n".join("    " + ln if ln else "" for ln in new.rstrip("\n").split("\n"))
                start = text.find(f"- id: {it['id']}\n")
                pos = text.find(old_block, start) if start >= 0 else -1
                nxt = text.find("\n- id: ", start + 1)
                if pos < 0 or (nxt >= 0 and pos > nxt):
                    print(f"cannot place {it['id']}")
                    added -= 1
                    continue
                text = text[:pos] + new_block + text[pos + len(old_block):]
                changed = True
            else:
                print(f"{it['id']}: {form}")
        if write and changed:
            f.write_text(text, encoding="utf-8")
    print(f"added {added}, skipped {skipped}")


if __name__ == "__main__":
    main("--write" in sys.argv)
