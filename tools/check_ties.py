"""Find items whose answer picks the best of several values that tie.

A calc line such as `Sb = max(S1, S2, S3)` followed by `pick(S1 == Sb, ...)`
names one winner. If two of the values are equal, the printed answer names the
first one in the order of the pick, and the reader sees a tie the text does not
mention. This checks the printed numbers and random draws.
"""
import random
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ee.engine import compute  # noqa: E402
sys.path.insert(0, str(ROOT / "tools"))
from verify_answers import draw  # noqa: E402

LINE = re.compile(r"^\s*(\w+)\s*=\s*(max|min)\(([^()]*)\)\s*$")


def ties(item, env):
    out = []
    calc = item.get("calc") or []
    if any(re.match(r"\s*nt\s*=", l) for l in calc):
        return out                        # the item counts the tied values and says so
    for line in calc:
        m = LINE.match(line)
        if not m:
            continue
        name, args = m.group(1), [a.strip() for a in m.group(3).split(",")]
        if not all(re.fullmatch(r"[A-Za-z_]\w*", a) for a in args):
            continue
        if not any(re.search(rf"==\s*{name}\b", l) for l in calc):
            continue                      # the maximum is not used to name a winner
        best = env[name]
        top = [a for a in args if abs(env[a] - best) <= 1e-9 * max(1, abs(best))]
        if len(top) > 1:
            out.append(f"{name}: {', '.join(top)} = {best:.6g}")
    return out


def main():
    rng = random.Random(11)
    fixed, drawn = [], 0
    for path in sorted(ROOT.glob("bank/ch*/*.yaml")):
        doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        for it in (doc.get("items", []) if isinstance(doc, dict) else doc):
            if not isinstance(it, dict) or not it.get("calc"):
                continue
            t = ties(it, compute(it))
            if t:
                fixed.append(f"{it['id']}: " + "; ".join(t))
            for _ in range(80 if it.get("random") else 0):
                try:
                    if ties(it, compute(it, draw(it, rng))):
                        drawn += 1
                except Exception:
                    pass
    for f in fixed:
        print("tie in the printed numbers:", f)
    print(f"{len(fixed)} items tie in the printed numbers; {drawn} random draws tie without saying so")
    return 1 if fixed or drawn else 0


if __name__ == "__main__":
    sys.exit(main())
