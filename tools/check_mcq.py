"""Multiple-choice options must all differ, in print and in random draws.

Two options that print the same text leave the student with two right
answers or two identical wrong ones (8.116 printed 20,000.00 twice).
"""
import random
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ee.engine import compute, draw, render  # noqa: E402


def main():
    rng = random.Random(4)
    bad = n = 0
    for f in sorted((ROOT / "bank").glob("ch*/*.yaml")):
        for it in yaml.safe_load(f.read_text(encoding="utf-8")).get("items") or []:
            if it.get("kind") != "mcq":
                continue
            n += 1
            tries = [{}] + [draw(it, rng) for _ in range(100 if it.get("random") else 0)]
            for k, vals in enumerate(tries):
                try:
                    env = compute(it, vals)
                except Exception:  # noqa: BLE001
                    continue
                opts = [render(o, env).strip() for o in it["options"]]
                if len(set(opts)) < len(opts):
                    where = "printed" if k == 0 else "a random draw"
                    print(f"{it['id']}: repeated option in {where}: {opts}")
                    bad += 1
                    break
    print(f"{n} multiple-choice questions, {bad} with repeated options")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
