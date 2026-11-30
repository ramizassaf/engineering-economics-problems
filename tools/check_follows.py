"""Follow-up problems use the numbers of the problem they follow.

A problem marked `follows: <id>` does not print all its inputs; it relies on the
problem before it. This check makes sure that
1. the printed numbers agree: every input the follow-up shares with its chain
   has the same default value as computed in the problems before it, and
2. on the website, where a chain is drawn together (assets/ee-random.js), the
   draws give finite answers, the same way the script does it.
"""
import math
import random
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ee.engine import compute, draw  # noqa: E402


def chain_of(items, iid):
    root = iid
    while items[root].get("follows") in items:
        root = items[root]["follows"]
    out = [root]
    for x in out:
        out += [k for k, it in items.items() if it.get("follows") == x]
    return [items[x] for x in out]


def draw_chain(chain, rng, defaults=False):
    acc, envs = {}, {}
    for m in chain:
        vals = {} if defaults else draw(m, rng)
        for k in m.get("vars") or {}:
            if k in acc:
                vals[k] = acc[k]
        env = compute(m, vals)
        for k in list(m.get("vars") or {}) + list(m.get("random") or {}):
            acc[k] = env[k]
        envs[m["id"]] = env
    return envs


def main():
    items = {}
    for f in sorted((ROOT / "bank").glob("ch*/*.yaml")):
        for it in yaml.safe_load(f.read_text(encoding="utf-8")).get("items") or []:
            items[it["id"]] = it
    bad = 0
    rng = random.Random(5)
    kids = [it for it in items.values() if it.get("follows")]
    for it in kids:
        if it["follows"] not in items:
            print(f"{it['id']}: follows unknown {it['follows']}")
            bad += 1
            continue
        chain = chain_of(items, it["id"])
        # printed book: own defaults must equal what the chain passes on
        envs = draw_chain(chain, rng, defaults=True)
        own = compute(it)
        for k in it.get("vars") or {}:
            if k in envs[it["id"]] and not math.isclose(own[k], envs[it["id"]][k], rel_tol=1e-12, abs_tol=1e-9):
                print(f"{it['id']}: printed {k}={own[k]} but the chain gives {envs[it['id']][k]}")
                bad += 1
        fails = 0
        for _ in range(200):
            try:
                e = draw_chain(chain, rng)
                if not all(math.isfinite(v) for env in e.values() for v in env.values() if isinstance(v, float)):
                    fails += 1
            except Exception:  # noqa: BLE001
                fails += 1
        if fails > 60:
            print(f"{it['id']}: {fails} of 200 chained draws fail")
            bad += 1
    print(f"{len(kids)} follow-up problems share the numbers of their chain, {bad} problems")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
