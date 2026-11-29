"""Faded background art for the chapter opening pages, one per chapter.

Each background is a quiet drawing of the chapter's main idea, built from real
curves (compound growth for chapter 1, present-worth curves for chapter 4, the
U-shaped annual cost for chapter 9, ...), with no text. The lower part of the
page carries the drawing; the top stays clear for the chapter title.

Output:
  _generated/figs/opener-chNN.pdf   full A4 page, for the printed book
  _generated/figs/opener-chNN.svg   a wide band, for the website

Run from the project root:  python3 tools/openers.py
"""
import math
import random
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Arc, Circle, FancyArrow, Rectangle  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ee.engine import PA, PF, AP, AF  # noqa: E402

OUT = ROOT / "_generated" / "figs"
NAVY, GOLD, TEAL, RED = "#12324E", "#E0B04A", "#2A7F8E", "#B5473A"
A = 0.22          # how faded the drawing is
TOP = 0.62        # the drawing stays below this height, in drawing units
BAND = 0.42       # share of the page height the drawing takes, from the bottom


def canvas():
    """A unit square, 0..1 by 0..1, with no frame."""
    fig = plt.figure(figsize=(8.27, 11.69))
    ax = fig.add_axes([0, 0, 1, BAND])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, TOP)
    ax.axis("off")
    return fig, ax


def curve(ax, xs, ys, color=NAVY, lw=2.0, a=A, **kw):
    """A line that stops where it leaves the drawing area, instead of running flat along its edge."""
    ys = [y if 0 <= y <= TOP else float("nan") for y in ys]
    ax.plot(xs, ys, color=color, lw=lw, alpha=a, solid_capstyle="round", **kw)


def grid(ax, top=TOP):
    for k in range(0, 21):
        ax.plot([k / 20, k / 20], [0, top], color=NAVY, lw=0.5, alpha=0.05)
    for k in range(0, int(top * 20) + 1):
        ax.plot([0, 1], [k / 20, k / 20], color=NAVY, lw=0.5, alpha=0.05)


def ch01(ax):
    grid(ax)
    for j, i in enumerate([0.03, 0.05, 0.07, 0.09, 0.11, 0.13, 0.15]):
        xs = [x / 200 for x in range(201)]
        ys = [0.04 + 0.04 * (1 + i) ** (x * 30) for x in xs]
        curve(ax, xs, ys, [NAVY, TEAL, GOLD][j % 3], lw=2.4)
    xs = [x / 200 for x in range(201)]
    curve(ax, xs, [0.04 + 0.04 * (1 + 0.15 * x * 30) for x in xs], GOLD, lw=2.4, ls="--")


def ch02(ax):
    grid(ax)
    ax.plot([0.05, 0.95], [0.30, 0.30], color=NAVY, lw=2, alpha=A)
    for k in range(12):
        x = 0.08 + k * 0.075
        h = 0.05 + 0.018 * k
        ax.add_patch(FancyArrow(x, 0.30, 0, -h, width=0.008, head_width=0.025, head_length=0.02,
                                color=TEAL, alpha=A, lw=0))
        g = 0.04 * 1.17 ** k
        ax.add_patch(FancyArrow(x, 0.30, 0, min(g, 0.30), width=0.008, head_width=0.025, head_length=0.02,
                                color=GOLD, alpha=A, lw=0))
    ax.add_patch(FancyArrow(0.08, 0.30, 0, 0.26, width=0.012, head_width=0.035, head_length=0.03,
                            color=NAVY, alpha=A, lw=0))


def ch03(ax):
    grid(ax)
    xs = [x / 300 for x in range(301)]
    for C, R in ((0.32, 0.105), (0.40, 0.12), (0.26, 0.08)):
        ys = [0.30 + (-C + R * (PA(0.002 + x * 0.4, 6))) for x in xs]
        curve(ax, xs, ys, NAVY, lw=2.4)
    ax.plot([0, 1], [0.30, 0.30], color=GOLD, lw=2, alpha=A)
    for k, life in enumerate((3, 4)):
        for s in range(0, 12, life):
            ax.add_patch(Rectangle((0.05 + s * 0.075, 0.06 + k * 0.06), life * 0.075 - 0.01, 0.04,
                                   color=[TEAL, GOLD][k], alpha=A, lw=0))


def ch04(ax):
    grid(ax)
    xs = [x / 300 for x in range(301)]
    for flows, col in (([-1, .4, .4, .4, .4, .4], NAVY), ([-3, 1, 1, 1, 1, 1], TEAL), ([-2, .9, .7, .6, .5, .4], GOLD)):
        ys = []
        for x in xs:
            r = x * 0.45
            ys.append(0.30 + 0.07 * sum(f / (1 + r) ** k for k, f in enumerate(flows)))
        curve(ax, xs, ys, col, lw=2.6)
    ax.plot([0, 1], [0.30, 0.30], color=NAVY, lw=1.5, alpha=A)


def ch05(ax):
    grid(ax)
    B, n = 0.55, 10
    for d, col in ((0.2, GOLD), (0.1, NAVY), (0.15, TEAL)):
        x, y = 0.05, B
        for k in range(n):
            nx = x + 0.09
            ny = y * (1 - d) if col != NAVY else y - B * d * 0.9
            ax.plot([x, nx, nx], [y, y, ny], color=col, lw=2.4, alpha=A)
            x, y = nx, ny


def ch06(ax):
    grid(ax)
    ax.add_patch(plt.Polygon([(0.0, 0.18), (0.45, 0.33), (0.0, 0.0)], color=RED, alpha=0.06, lw=0))
    ax.add_patch(plt.Polygon([(0.45, 0.33), (1.0, 0.62), (1.0, 0.51)], color=TEAL, alpha=0.08, lw=0))
    curve(ax, [0, 1], [0.0, 0.62], GOLD, lw=3)
    curve(ax, [0, 1], [0.18, 0.51], NAVY, lw=3)
    curve(ax, [0, 1], [0.18, 0.18], NAVY, lw=1.5, ls="--")
    xs = [0.02 + x / 200 for x in range(196)]
    curve(ax, xs, [0.08 + 0.006 / x for x in xs], TEAL, lw=2.2)


def ch07(ax):
    grid(ax)
    xs = [1 + x / 4 for x in range(0, 257)]
    for r, col in ((0.75, NAVY), (0.85, TEAL), (0.92, GOLD)):
        b = math.log(r) / math.log(2)
        curve(ax, [(u - 1) / 64 for u in xs], [0.05 + 0.5 * u ** b for u in xs], col, lw=2.6)
    for k, (m, l, o) in enumerate([(0.10, 0.05, 0.07), (0.13, 0.06, 0.08), (0.08, 0.09, 0.12), (0.16, 0.04, 0.06)]):
        x = 0.58 + k * 0.1
        y = 0.04
        for v, col in ((m, NAVY), (l, TEAL), (o, GOLD)):
            ax.add_patch(Rectangle((x, y), 0.065, v, color=col, alpha=A, lw=0))
            y += v


def ch08(ax):
    grid(ax)
    base = 0.32
    ax.plot([0.03, 0.97], [base, base], color=NAVY, lw=1.5, alpha=A)
    vals = [-0.26, 0.12, 0.14, 0.15, 0.14, 0.13, 0.12, 0.11, 0.10, 0.18]
    for k, v in enumerate(vals):
        x = 0.06 + k * 0.093
        ax.add_patch(Rectangle((x, base if v > 0 else base + v), 0.06, abs(v),
                               color=NAVY if v < 0 else (GOLD if k == len(vals) - 1 else TEAL), alpha=A, lw=0))


def ch09(ax):
    grid(ax)
    xs = [x / 200 for x in range(201)]
    for f, col in ((0.03, TEAL), (0.06, NAVY), (0.09, GOLD)):
        curve(ax, xs, [0.15 * (1 + f) ** (x * 25) for x in xs], col, lw=2.4)
        curve(ax, xs, [0.15 / (1 + f) ** (x * 25) for x in xs], col, lw=1.6, ls="--")
    for k in range(7):
        r = 0.045 * 0.88 ** k
        ax.add_patch(Circle((0.12 + k * 0.13, 0.52), r, fill=False, color=GOLD, lw=2, alpha=A))


def ch10(ax):
    grid(ax)
    xs = [1 + x / 30 for x in range(0, 271)]
    for C, G in ((0.5, 0.010), (0.4, 0.016), (0.6, 0.007)):
        ys = [C * AP(0.1, n) - C * 0.3 * AF(0.1, n) + 0.05 + G * (n - 1) for n in xs]
        curve(ax, [(n - 1) / 9 for n in xs], [y for y in ys], [NAVY, TEAL, GOLD][int(C * 10) % 3], lw=2.6)


def ch11(ax):
    grid(ax)
    xs = [x / 300 for x in range(301)]
    for mu, sd, col in ((0.35, 0.08, NAVY), (0.55, 0.13, TEAL), (0.7, 0.05, GOLD)):
        curve(ax, xs, [0.04 + 0.032 / sd * math.exp(-0.5 * ((x - mu) / sd) ** 2) for x in xs], col, lw=2.4)
    random.seed(4)
    def branch(x, y, dx, depth):
        if depth == 0:
            return
        for s in (-1, 1):
            ny = y + s * 0.07 * depth / 3
            ax.plot([x, x + dx], [y, ny], color=NAVY, lw=1.6, alpha=A)
            branch(x + dx, ny, dx, depth - 1)
    branch(0.05, 0.50, 0.14, 3)


def ch12(ax):
    grid(ax)
    xs = [x / 200 for x in range(201)]
    curve(ax, xs, [0.10 + 0.45 * (x - 0.38) ** 2 + 0.05 for x in xs], NAVY, lw=3)
    curve(ax, xs, [0.08 + 0.2 * x ** 2 for x in xs], TEAL, lw=2)
    curve(ax, xs, [0.22 + 0.35 * x ** 2.5 for x in xs], GOLD, lw=2)
    for k, w in enumerate([0.18, 0.12, 0.2, 0.1, 0.15]):
        ax.add_patch(Rectangle((0.05 + sum([0.18, 0.12, 0.2, 0.1, 0.15][:k]), 0.40),
                               w - 0.006, 0.18 - 0.025 * k, color=[NAVY, TEAL][k % 2], alpha=0.09, lw=0))


def ch13(ax):
    grid(ax)
    ax.plot([0, 1], [0.18, 0.18], color=NAVY, lw=2.5, alpha=A)
    for k in range(5):
        x = 0.1 + k * 0.2
        ax.add_patch(Arc((x, 0.18), 0.2, 0.22, theta1=0, theta2=180, color=NAVY, lw=2.4, alpha=A))
        ax.plot([x - 0.1, x - 0.1], [0.0, 0.18], color=NAVY, lw=2, alpha=A)
    ax.plot([0.0, 1.0], [0.30, 0.30], color=TEAL, lw=2, alpha=A)
    for k in range(21):
        ax.plot([k / 20, k / 20], [0.18, 0.30], color=TEAL, lw=1, alpha=0.10)
    xs = [x / 200 for x in range(201)]
    curve(ax, xs, [0.36 + 0.24 * PA(0.01 + 0.11 * x, 50) / PA(0.01, 50) for x in xs], GOLD, lw=2.4)


def ch14(ax):
    random.seed(13)
    for r in range(7):
        for c in range(9):
            v = random.random()
            ax.add_patch(Circle((0.08 + c * 0.105, 0.06 + r * 0.08), 0.012 + 0.025 * v,
                                color=[NAVY, TEAL, GOLD][(r + c) % 3], alpha=0.10 + 0.08 * v, lw=0))
    for k in range(10):
        ax.plot([0.03 + k * 0.105, 0.03 + k * 0.105], [0.02, 0.6], color=NAVY, lw=0.6, alpha=0.06)


ART = [ch01, ch02, ch03, ch04, ch05, ch06, ch07, ch08, ch09, ch10, ch11, ch12, ch13, ch14]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for k, draw in enumerate(ART, start=1):
        fig, ax = canvas()
        draw(ax)
        fig.savefig(OUT / f"opener-ch{k:02d}.pdf")
        # the website gets the drawing alone, as a wide band
        fig.set_size_inches(8.27, 11.69 * BAND)
        ax.set_position([0, 0, 1, 1])
        fig.savefig(OUT / f"opener-ch{k:02d}.svg")
        plt.close(fig)
    print(f"{len(ART)} chapter opening backgrounds")


if __name__ == "__main__":
    main()
