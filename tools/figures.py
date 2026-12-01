"""Illustrations for the chapters: four per chapter.

Every number in a figure is computed here, most of them with the book's own
engine (ee/engine.py), so a figure cannot disagree with the text it explains.
Labels are Arabic, in Amiri, the book's font. Matplotlib 3.11 shapes Arabic
and orders right-to-left text itself, so labels are passed as written. Text is stored as outlines, so the site needs no font.

Output, one pair per figure:
  _generated/figs/chNN-k.pdf   for the printed book
  _generated/figs/chNN-k.svg   for the website
  _generated/figs/preview.pdf  all figures in one file, for review

Run from the project root:  python3 tools/figures.py [ch01 ch02 ...]
"""
import math
import re
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402
from matplotlib.ticker import FuncFormatter, MaxNLocator  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ee.engine import FP, PF, PA, AP, AF, FA, PG, AG, NPV, IRR  # noqa: E402,F401

OUT = ROOT / "_generated" / "figs"

# the book's colours (tex/preamble.tex, styles.css)
NAVY, GOLD, TEAL, RED, GREY, LIGHT = "#12324E", "#E0B04A", "#2A7F8E", "#B5473A", "#8A96A3", "#EAF1F8"
INK, GRID = "#1b2a38", "#dfe5eb"

for f in ("/usr/share/fonts/opentype/fonts-hosny-amiri/Amiri-Regular.ttf",
          "/usr/share/fonts/opentype/fonts-hosny-amiri/Amiri-Bold.ttf"):
    font_manager.fontManager.addfont(f)
plt.rcParams.update({
    "font.family": "Amiri", "font.size": 11, "axes.titlesize": 12, "axes.labelsize": 11,
    "axes.edgecolor": GREY, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.8, "legend.frameon": False,
    "svg.fonttype": "path", "pdf.fonttype": 42, "axes.unicode_minus": False,
    "mathtext.fontset": "dejavuserif",
})
SIZE = (6.4, 3.5)


ARABIC = re.compile(r"[\u0600-\u06FF]")


def ar(s):
    """Arabic label, read right to left even when it starts with a Latin letter.
    A percentage is isolated left to right, so 10% keeps its sign on the right,
    as in the book's text."""
    s = re.sub(r"(\u2212?-?[\d,.]+%)", "\u2066\\1\u2069", s)
    return ("\u200f" + s) if ARABIC.search(s) else s


def money(v, _pos=None):
    """1,234 with a true minus sign; no decimals on an axis."""
    s = f"{abs(v):,.0f}"
    return ("−" + s) if v < 0 else s


def pct(v, _pos=None):
    return f"{v:.0f}%" if abs(v - round(v)) < 1e-9 else f"{v:.1f}%"


def axes(xlabel=None, ylabel=None, size=SIZE):
    fig, ax = plt.subplots(figsize=size)
    if xlabel:
        ax.set_xlabel(ar(xlabel))
    if ylabel:
        ax.set_ylabel(ar(ylabel))
    return fig, ax


def label_end(ax, x, y, text, color, dy=0, ha="left", **kw):
    ax.annotate(ar(text), (x, y), xytext=(4, dy), textcoords="offset points",
                color=color, ha=ha, va="center", fontsize=10, **kw)


# ======================================================================= chapter 1

def ch01_1():
    """Simple and compound interest on 1,000 at 10%."""
    P, i, N = 1000, 0.10, 20
    n = list(range(N + 1))
    simple = [P * (1 + i * k) for k in n]
    comp = [P * (1 + i) ** k for k in n]
    fig, ax = axes("السنة", "الرصيد، دينار")
    ax.plot(n, comp, color=NAVY, lw=2.2)
    ax.plot(n, simple, color=GOLD, lw=2.2)
    ax.fill_between(n, simple, comp, color=LIGHT)
    label_end(ax, N, comp[-1], f"مركبة: {comp[-1]:,.0f}", NAVY)
    label_end(ax, N, simple[-1], f"بسيطة: {simple[-1]:,.0f}", GOLD)
    mid = 15
    ax.annotate(ar(f"الفرق في السنة {mid}: {comp[mid] - simple[mid]:,.0f} دينار، فائدة على الفوائد"),
                (mid, (comp[mid] + simple[mid]) / 2), xytext=(-150, 28), textcoords="offset points",
                fontsize=10, color=INK, arrowprops=dict(arrowstyle="->", color=GREY))
    ax.set_xlim(0, N + 5)
    ax.set_xticks(range(0, N + 1, 5))
    ax.yaxis.set_major_formatter(FuncFormatter(money))
    return fig


def ch01_2():
    """F/P grows, P/F shrinks: 1,000 moved forward and back at three rates."""
    fig, (a2, a1) = plt.subplots(1, 2, figsize=(6.6, 3.3))   # right panel first, as Arabic reads
    n = list(range(31))
    for i, c in ((0.05, TEAL), (0.10, NAVY), (0.15, GOLD)):
        f = [1000 * FP(i, k) if k else 1000 for k in n]
        p = [1000 * PF(i, k) if k else 1000 for k in n]
        a1.plot(n, f, color=c, lw=2)
        a2.plot(n, p, color=c, lw=2)
        a1.annotate(pct(i * 100), (30, f[-1]), xytext=(3, 0), textcoords="offset points", color=c,
                    va="center", fontsize=10)
        a2.annotate(pct(i * 100), (30, p[-1]), xytext=(3, 0), textcoords="offset points", color=c,
                    va="center", fontsize=10)
    a1.set_title(ar("1,000 دينار اليوم تصبح بعد n سنة"), fontsize=11)
    a2.set_title(ar("1,000 دينار بعد n سنة تساوي اليوم"), fontsize=11)
    for a in (a1, a2):
        a.set_xlabel(ar("عدد السنوات n"))
        a.set_xlim(0, 34)
        a.yaxis.set_major_formatter(FuncFormatter(money))
    a1.set_yscale("log")
    a1.set_yticks([1000, 2000, 5000, 10000, 20000, 50000])
    a1.yaxis.set_major_formatter(FuncFormatter(money))
    a1.minorticks_off()
    fig.tight_layout()
    return fig


def ch01_3():
    """One amount, many equivalent forms: 1,000 today at 10%, seen in years 0 to 8."""
    i, N = 0.10, 8
    n = list(range(N + 1))
    v = [1000 * FP(i, k) if k else 1000 for k in n]
    fig, ax = axes("السنة التي ننقل إليها المبلغ", "القيمة، دينار")
    bars = ax.bar(n, v, color=[NAVY] + [TEAL] * N, width=0.62)
    for b, val in zip(bars, v):
        ax.annotate(f"{val:,.0f}", (b.get_x() + b.get_width() / 2, val), xytext=(0, 3),
                    textcoords="offset points", ha="center", fontsize=9, color=INK)
    ax.set_xticks(n)
    ax.set_ylim(0, max(v) * 1.15)
    ax.yaxis.set_major_formatter(FuncFormatter(money))
    ax.grid(axis="x", visible=False)
    return fig


def ch01_4():
    """Years to double money: exact, and the rule of 72."""
    rates = [r / 2 for r in range(4, 41)]             # 2% to 20%
    exact = [math.log(2) / math.log(1 + r / 100) for r in rates]
    rule = [72 / r for r in rates]
    fig, ax = axes("نسبة الفائدة السنوية", "عدد السنوات حتى يتضاعف المبلغ")
    ax.plot(rates, exact, color=NAVY, lw=2.2)
    ax.plot(rates, rule, color=GOLD, lw=2, ls="--")
    ax.annotate(ar("الحساب الدقيق: ln 2 ÷ ln(1 + i)"), (15, math.log(2) / math.log(1.15)), xytext=(10, 34),
                textcoords="offset points", color=NAVY, fontsize=10, arrowprops=dict(arrowstyle="-", color=NAVY))
    ax.annotate(ar("قاعدة 72: 72 ÷ النسبة"), (4, 18), xytext=(18, 20), textcoords="offset points",
                color=GOLD, fontsize=10, arrowprops=dict(arrowstyle="-", color=GOLD))
    for r in (6, 12):
        e = math.log(2) / math.log(1 + r / 100)
        ax.plot([r], [e], "o", color=NAVY, ms=5)
        ax.annotate(ar(f"{e:.2f} سنة، والقاعدة {72 / r:.0f}"), (r, e), xytext=(8, 8),
                    textcoords="offset points", fontsize=9.5, color=INK)
    ax.xaxis.set_major_formatter(FuncFormatter(pct))
    ax.set_xlim(2, 20)
    ax.set_ylim(0, 37)
    return fig


# ======================================================================= helpers for diagrams

def flow_axes(n, size=(6.4, 3.0)):
    """A time line from 0 to n, no y axis: the frame for a cash flow diagram."""
    fig, ax = plt.subplots(figsize=size)
    ax.axhline(0, color=INK, lw=1.2)
    for k in range(n + 1):
        ax.plot([k, k], [-0.04, 0.04], color=INK, lw=1)
        ax.annotate(str(k), (k, 0), xytext=(0, -14) if k else (-8, -14), textcoords="offset points",
                    ha="center", fontsize=10, color=INK)
    ax.set_xlim(-0.8, n + 0.8)
    ax.axis("off")
    return fig, ax


def arrow(ax, x, h, color, text=None, side=1):
    """Arrow from the time line: up for money in, down for money out."""
    ax.annotate("", (x, h), xytext=(x, 0), arrowprops=dict(arrowstyle="-|>", color=color, lw=2,
                                                          mutation_scale=12, shrinkA=0, shrinkB=0))
    if text:
        ax.annotate(ar(text), (x, h), xytext=(0, 6 if h > 0 else -14), textcoords="offset points",
                    ha="center", fontsize=10, color=color)


# ======================================================================= chapter 2

def ch02_1():
    """The uniform series: A at years 1 to n, P one year before the first, F with the last."""
    n = 6
    fig, ax = flow_axes(n, size=(6.4, 3.2))
    for k in range(1, n + 1):
        arrow(ax, k, -0.55, TEAL, "A")
    arrow(ax, 0, 0.9, NAVY, "P")
    arrow(ax, n, 0.9, GOLD, "F")
    ax.annotate("", (0.05, 0.5), xytext=(0.95, -0.25),
                arrowprops=dict(arrowstyle="-|>", color=NAVY, lw=1.2, ls="--", connectionstyle="arc3,rad=0.3"))
    ax.annotate(ar("P/A: إلى السنة 0، قبل أول دفعة بسنة"), (1.05, 0.62), fontsize=10, color=NAVY)
    ax.annotate(ar("F/A: إلى السنة n، مع آخر دفعة"), (n - 0.1, 0.62), fontsize=10, color=GOLD, ha="right")
    ax.set_ylim(-0.85, 1.15)
    ax.annotate(ar("السنة"), (n + 0.55, 0), xytext=(0, -14), textcoords="offset points", fontsize=10,
                color=GREY, ha="center")
    return fig


def ch02_2():
    """A loan of 30,000 at 8% over 5 years: each payment split into interest and principal."""
    P, i, n = 30000, 0.08, 5
    A = P * AP(i, n)
    bal, inte, prin = P, [], []
    for _ in range(n):
        it = bal * i
        inte.append(it)
        prin.append(A - it)
        bal -= A - it
    k = list(range(1, n + 1))
    fig, ax = axes("السنة", "دينار")
    ax.bar(k, prin, color=NAVY, width=0.6, label=ar("سداد من أصل القرض"))
    ax.bar(k, inte, bottom=prin, color=GOLD, width=0.6, label=ar("فائدة"))
    for x, a, b in zip(k, prin, inte):
        ax.annotate(f"{b:,.0f}", (x, a + b / 2), ha="center", va="center", fontsize=9, color=INK)
        ax.annotate(f"{a:,.0f}", (x, a / 2), ha="center", va="center", fontsize=9, color="white")
    ax.axhline(A, color=GREY, lw=0.8, ls=":")
    ax.annotate(ar(f"القسط ثابت: {A:,.2f}"), (n + 0.35, A), va="bottom", fontsize=10, color=INK)
    ax.set_xticks(k)
    ax.set_xlim(0.4, n + 2.2)
    ax.set_ylim(0, A * 1.38)
    ax.yaxis.set_major_formatter(FuncFormatter(money))
    ax.legend(loc="upper left", ncol=2, fontsize=10)
    ax.grid(axis="x", visible=False)
    return fig


def ch02_3():
    """An arithmetic gradient is a uniform series plus a staircase that starts at zero."""
    A1, G, n = 1000, 200, 6
    k = list(range(1, n + 1))
    grad = [(j - 1) * G for j in k]
    fig, ax = axes("السنة", "الدفعة، دينار")
    ax.bar(k, [A1] * n, color=NAVY, width=0.6, label=ar("سلسلة ثابتة A1 = 1,000: المعامل P/A"))
    ax.bar(k, grad, bottom=[A1] * n, color=GOLD, width=0.6, label=ar("الجزء المتدرج: 0 ثم G ثم 2G: المعامل P/G"))
    for x, g in zip(k, grad):
        ax.annotate(f"{A1 + g:,.0f}", (x, A1 + g), xytext=(0, 3), textcoords="offset points", ha="center",
                    fontsize=9, color=INK)
    ax.set_xticks(k)
    ax.set_ylim(0, (A1 + grad[-1]) * 1.45)
    ax.yaxis.set_major_formatter(FuncFormatter(money))
    ax.legend(loc="upper left", fontsize=10)
    ax.grid(axis="x", visible=False)
    return fig


def ch02_4():
    """Arithmetic and geometric growth from the same start: 4,000, first rise 240."""
    A1, g, n = 4000, 0.06, 20
    k = list(range(1, n + 1))
    arith = [A1 + (j - 1) * A1 * g for j in k]
    geo = [A1 * (1 + g) ** (j - 1) for j in k]
    fig, ax = axes("السنة", "الدفعة، دينار")
    ax.plot(k, geo, color=NAVY, lw=2.2, marker="o", ms=3)
    ax.plot(k, arith, color=GOLD, lw=2.2, marker="o", ms=3)
    label_end(ax, n, geo[-1], f"نسبيا، 6% كل سنة: {geo[-1]:,.0f}", NAVY)
    label_end(ax, n, arith[-1], f"خطيا، 240 كل سنة: {arith[-1]:,.0f}", GOLD)
    ax.set_xlim(1, n + 7.5)
    ax.set_xticks([1, 5, 10, 15, 20])
    ax.yaxis.set_major_formatter(FuncFormatter(money))
    return fig


# ======================================================================= chapter 3

def ch03_1():
    """Effective annual rate of 12% nominal as interest is added more often."""
    r = 0.12
    ms = [(1, "سنويا"), (2, "نصف سنوي"), (4, "ربع سنوي"), (12, "شهريا"), (52, "أسبوعيا"), (365, "يوميا")]
    eff = [((1 + r / m) ** m - 1) * 100 for m, _ in ms]
    cont = (math.exp(r) - 1) * 100
    fig, ax = axes(None, "النسبة الفعلية السنوية")
    x = list(range(len(ms)))
    bars = ax.bar(x, eff, color=TEAL, width=0.6)
    bars[0].set_color(NAVY)
    for b, e in zip(bars, eff):
        ax.annotate(f"{e:.2f}%", (b.get_x() + b.get_width() / 2, e), xytext=(0, 3), textcoords="offset points",
                    ha="center", fontsize=9, color=INK)
    ax.axhline(cont, color=GOLD, ls="--", lw=1.6)
    ax.annotate(ar(f"الحد الأعلى، فائدة مستمرة: {cont:.2f}%"), (-0.4, cont), xytext=(0, 5),
                textcoords="offset points", fontsize=10, color="#9a7417")
    ax.set_xticks(x)
    ax.set_xticklabels([ar(t) for _, t in ms])
    ax.set_ylim(11.5, 13.0)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _p: f"{v:.1f}%"))
    ax.grid(axis="x", visible=False)
    return fig


def ch03_2():
    """Present worth of a project at different MARR values: accept left of the crossing."""
    C, R, S, n = 50000, 14000, 5000, 6
    rates = [r / 2 for r in range(0, 61)]
    pw = [-C + R * (PA(r / 100, n) if r else n) + S * (PF(r / 100, n) if r else 1) for r in rates]
    irr = IRR([-C] + [R] * (n - 1) + [R + S]) * 100
    fig, ax = axes("الحد الأدنى للعائد", "القيمة الحالية، دينار")
    ax.plot(rates, pw, color=NAVY, lw=2.2)
    ax.axhline(0, color=INK, lw=0.9)
    ax.fill_between(rates, pw, 0, where=[p >= 0 for p in pw], color=LIGHT)
    ax.fill_between(rates, pw, 0, where=[p < 0 for p in pw], color="#f6e2df")
    ax.annotate(ar("موجبة: يقبل"), (4, 8000), fontsize=11, color=NAVY)
    ax.annotate(ar("سالبة: يرفض"), (25.3, -2900), fontsize=11, color=RED)
    ax.plot([irr], [0], "o", color=GOLD, ms=6)
    ax.annotate(ar(f"صفر عند {irr:.2f}%"), (irr, 0), xytext=(8, 10), textcoords="offset points", fontsize=10)
    pw10 = -C + R * PA(0.10, n) + S * PF(0.10, n)
    ax.plot([10], [pw10], "o", color=NAVY, ms=5)
    ax.annotate(f"{pw10:,.0f}", (10, pw10), xytext=(6, 6), textcoords="offset points", fontsize=9)
    ax.xaxis.set_major_formatter(FuncFormatter(pct))
    ax.yaxis.set_major_formatter(FuncFormatter(money))
    ax.set_xlim(0, 30)
    return fig


def ch03_3():
    """Unequal lives: lives of 3 and 4 years repeated to 12 years, their common multiple."""
    fig, ax = axes("السنة", None, size=(6.4, 2.4))
    for row, life, color, name in ((1, 3, NAVY, "آلة عمرها 3 سنوات: أربع دورات"),
                                   (0, 4, GOLD, "آلة عمرها 4 سنوات: ثلاث دورات")):
        for start in range(0, 12, life):
            ax.barh(row, life - 0.12, left=start + 0.06, height=0.5, color=color, alpha=0.9)
            ax.annotate(ar("شراء"), (start + 0.15, row), va="center", fontsize=9, color="white")
        ax.annotate(ar(name), (12.3, row), va="center", fontsize=10, color=color)
    ax.set_xlim(0, 17.5)
    ax.set_xticks(range(0, 13))
    ax.set_yticks([])
    ax.set_ylim(-0.6, 1.6)
    ax.spines["left"].set_visible(False)
    ax.grid(axis="y", visible=False)
    return fig


def ch03_4():
    """Payback: cumulative cash flow, without and with interest at 10%."""
    flows = [-40000, 12000, 14000, 15000, 13000, 11000, 9000]
    i = 0.10
    cum, dcum, s, d = [], [], 0, 0
    for k, f in enumerate(flows):
        s += f
        d += f / (1 + i) ** k
        cum.append(s)
        dcum.append(d)

    def cross(c):
        for k in range(1, len(c)):
            if c[k - 1] < 0 <= c[k]:
                return k - 1 + (-c[k - 1]) / (c[k] - c[k - 1])
    fig, ax = axes("السنة", "التدفق المتراكم، دينار")
    k = list(range(len(flows)))
    ax.plot(k, cum, color=NAVY, lw=2.2, marker="o", ms=4)
    ax.plot(k, dcum, color=GOLD, lw=2.2, marker="o", ms=4)
    ax.axhline(0, color=INK, lw=0.9)
    for c, col, name, dy in ((cum, NAVY, "بسيطة", 12), (dcum, GOLD, "مخصومة بنسبة 10%", -22)):
        x = cross(c)
        ax.plot([x], [0], "D", color=col, ms=6)
        text = (f"فترة الاسترداد البسيطة: {x:.2f} سنة" if name == "بسيطة"
                else f"فترة الاسترداد المخصومة بنسبة 10%: {x:.2f} سنة")
        ax.annotate(ar(text), (x, 0), xytext=(-175, 45) if dy > 0 else (25, -45), textcoords="offset points",
                    fontsize=10, color=col, arrowprops=dict(arrowstyle="-", color=col, lw=0.8))
    ax.set_xticks(k)
    ax.yaxis.set_major_formatter(FuncFormatter(money))
    return fig


# ======================================================================= chapter 4

def npv(i, flows):
    return sum(f / (1 + i) ** k for k, f in enumerate(flows))


def ch04_1():
    """NPV profile of a project: the curve crosses zero at the IRR."""
    flows = [-10000] + [4000] * 5
    irr = IRR(flows) * 100
    rates = [r / 2 for r in range(0, 101)]
    fig, ax = axes("نسبة الخصم", "القيمة الحالية، دينار")
    ax.plot(rates, [npv(r / 100, flows) for r in rates], color=NAVY, lw=2.2)
    ax.axhline(0, color=INK, lw=0.9)
    ax.plot([irr], [0], "o", color=GOLD, ms=7)
    ax.annotate(ar(f"المعدل الداخلي {irr:.2f}%: القيمة الحالية صفر"), (irr, 0), xytext=(6, 16),
                textcoords="offset points", fontsize=10)
    ax.annotate(ar("عند نسبة 0%: مجموع التدفقات 10,000"), (0, 10000), xytext=(10, -4), textcoords="offset points",
                fontsize=10, color=INK)
    ax.xaxis.set_major_formatter(FuncFormatter(pct))
    ax.yaxis.set_major_formatter(FuncFormatter(money))
    ax.set_xlim(0, 50)
    return fig


def ch04_2():
    """Two projects: the higher IRR is not the higher present worth below the crossing rate."""
    X = [-10000] + [4000] * 5
    Y = [-30000] + [10000] * 5
    rx, ry = IRR(X) * 100, IRR(Y) * 100
    rc = IRR([y - x for x, y in zip(X, Y)]) * 100
    rates = [r / 2 for r in range(0, 71)]
    fig, ax = axes("نسبة الخصم", "القيمة الحالية، دينار")
    ax.plot(rates, [npv(r / 100, X) for r in rates], color=GOLD, lw=2.2)
    ax.plot(rates, [npv(r / 100, Y) for r in rates], color=NAVY, lw=2.2)
    ax.axhline(0, color=INK, lw=0.9)
    ax.axvline(rc, color=GREY, lw=0.9, ls="--")
    ax.annotate(ar(f"التقاطع عند {rc:.2f}%، وهو معدل الفرق بين البديلين"), (rc, npv(rc / 100, X)), xytext=(8, 22),
                textcoords="offset points", fontsize=10)
    ax.annotate(ar(f"البديل Y: استثمار 30,000، معدله {ry:.2f}%"), (3, npv(0.03, Y)), xytext=(8, 2),
                textcoords="offset points", fontsize=10, color=NAVY)
    ax.annotate(ar(f"البديل X: استثمار 10,000، معدله {rx:.2f}%"), (24, npv(0.24, X)), xytext=(8, 10),
                textcoords="offset points", fontsize=10, color="#9a7417")
    ax.annotate(ar("هنا البديل Y أفضل"), (rc / 2, -6500), ha="center", fontsize=10, color=NAVY)
    ax.annotate(ar("هنا البديل X أفضل"), (rc + 6, -6500), ha="center", fontsize=10, color="#9a7417")
    ax.xaxis.set_major_formatter(FuncFormatter(pct))
    ax.yaxis.set_major_formatter(FuncFormatter(money))
    ax.set_xlim(0, 35)
    ax.set_ylim(-9000, 21000)
    return fig


def ch04_3():
    """Two sign changes, two rates: -1,000, then 2,300, then -1,320."""
    flows = [-1000, 2300, -1320]
    rates = [r / 4 for r in range(0, 141)]
    v = [npv(r / 100, flows) for r in rates]
    fig, ax = axes("نسبة الخصم", "القيمة الحالية، دينار")
    ax.plot(rates, v, color=NAVY, lw=2.2)
    ax.axhline(0, color=INK, lw=0.9)
    for r in (10, 20):
        ax.plot([r], [0], "o", color=GOLD, ms=7)
        ax.annotate(f"{r}%", (r, 0), xytext=(0, -16), textcoords="offset points", ha="center", fontsize=10)
    ax.annotate(ar("القيمة الحالية موجبة بين المعدلين فقط"), (15, max(v)), xytext=(0, 8),
                textcoords="offset points", ha="center", fontsize=10)
    ax.xaxis.set_major_formatter(FuncFormatter(pct))
    ax.set_xlim(0, 35)
    return fig


def ch04_4():
    """The meaning of the IRR: the unrecovered balance earns the IRR and reaches zero at the end."""
    C, R, n = 10000, 3200, 4
    r = IRR([-C] + [R] * n)
    bal, start, intr, after = C, [], [], []
    for _ in range(n):
        start.append(bal)
        intr.append(bal * r)
        bal = bal * (1 + r) - R
        after.append(max(bal, 0))
    k = list(range(1, n + 1))
    fig, ax = axes("السنة", "الرصيد غير المسترد، دينار")
    ax.bar([x - 0.2 for x in k], start, width=0.38, color=NAVY, label=ar("في بداية السنة"))
    ax.bar([x - 0.2 for x in k], intr, bottom=start, width=0.38, color=GOLD, label=ar(f"عائد {r * 100:.2f}% عليه"))
    ax.bar([x + 0.2 for x in k], after, width=0.38, color=TEAL, label=ar("بعد دفعة 3,200"))
    for x, a in zip(k, after):
        ax.annotate(f"{a:,.0f}", (x + 0.2, a), xytext=(0, 3), textcoords="offset points", ha="center", fontsize=9)
    ax.set_xticks(k)
    ax.yaxis.set_major_formatter(FuncFormatter(money))
    ax.legend(loc="upper right", fontsize=10)
    ax.set_ylim(0, C * 1.35)
    ax.grid(axis="x", visible=False)
    return fig


# ======================================================================= chapter 5

def dep_tables(B=50000, S=5000, n=5):
    sl = [(B - S) / n] * n
    tot = n * (n + 1) / 2
    syd = [(n - k + 1) / tot * (B - S) for k in range(1, n + 1)]
    ddb, bv = [], B
    for k in range(1, n + 1):
        d = max(2 / n * bv, (bv - S) / (n - k + 1))
        d = min(d, bv - S)
        ddb.append(d)
        bv -= d
    return {"القسط الثابت": (sl, NAVY), "مجموع أرقام السنوات": (syd, TEAL), "المتناقص المضاعف": (ddb, GOLD)}


def ch05_1():
    """Book value of a 50,000 asset, salvage 5,000, five years, by three methods."""
    B, S, n = 50000, 5000, 5
    fig, ax = axes("السنة", "القيمة الدفترية، دينار")
    for name, (dep, col) in dep_tables(B, S, n).items():
        bv = [B]
        for d in dep:
            bv.append(bv[-1] - d)
        ax.plot(range(n + 1), bv, color=col, lw=2.2, marker="o", ms=4, label=ar(name))
    ax.legend(fontsize=10, loc="upper right")
    ax.axhline(S, color=GREY, ls=":", lw=1)
    ax.annotate(ar("القيمة المقدرة 5,000"), (4.2, S), xytext=(0, 4), textcoords="offset points", fontsize=9.5,
                color=GREY)
    ax.yaxis.set_major_formatter(FuncFormatter(money))
    ax.set_xticks(range(n + 1))
    return fig


def ch05_2():
    """Depreciation each year by three methods: the same total, a different timing."""
    n = 5
    t = dep_tables()
    fig, ax = axes("السنة", "استهلاك السنة، دينار")
    w = 0.26
    for j, (name, (dep, col)) in enumerate(t.items()):
        ax.bar([k + (j - 1) * w for k in range(1, n + 1)], dep, width=w, color=col, label=ar(name))
    ax.set_xticks(range(1, n + 1))
    ax.yaxis.set_major_formatter(FuncFormatter(money))
    ax.legend(fontsize=10)
    ax.grid(axis="x", visible=False)
    ax.set_title(ar("المجموع في كل طريقة 45,000 دينار"), fontsize=10.5, color=INK)
    return fig


def ch05_3():
    """Present worth at 10% of the tax savings from depreciation, tax rate 20%."""
    t, i = 0.20, 0.10
    names, vals, cols = [], [], []
    for name, (dep, col) in dep_tables().items():
        names.append(name)
        vals.append(sum(t * d / (1 + i) ** k for k, d in enumerate(dep, start=1)))
        cols.append(col)
    fig, ax = axes(None, None, size=(6.4, 2.8))
    bars = ax.barh(range(len(names)), vals, color=cols, height=0.55)
    for b, v in zip(bars, vals):
        ax.annotate(f"{v:,.0f}", (v, b.get_y() + b.get_height() / 2), xytext=(4, 0), textcoords="offset points",
                    va="center", fontsize=10)
    ax.set_yticks(range(len(names)))
    ax.set_yticklabels([ar(x) for x in names])
    ax.set_xlim(0, 9000)
    ax.axvline(9000, color=GREY, ls=":", lw=1)
    ax.xaxis.set_major_formatter(FuncFormatter(money))
    ax.set_xlabel(ar("القيمة الحالية بنسبة 10%، دينار. بدون خصم يكون الوفر 9,000 دينار في كل طريقة"))
    ax.grid(axis="y", visible=False)
    return fig


def ch05_4():
    """From revenue to cash flow in one year: depreciation lowers the tax, not the cash."""
    R, O, D, t = 100000, 40000, 20000, 0.20
    TI = R - O - D
    T = t * TI
    steps = [("الإيراد", R, NAVY), ("تكاليف\nنقدية", -O, RED), ("الاستهلاك", -D, GREY),
             ("الدخل\nالخاضع للضريبة", None, TEAL), ("الضريبة\n20%", -T, RED), ("صافي\nالربح", None, TEAL),
             ("يضاف\nالاستهلاك", D, GREY), ("التدفق\nالنقدي", None, GOLD)]
    fig, ax = axes(None, "دينار", size=(6.6, 3.5))
    level = 0
    for x, (name, v, col) in enumerate(steps):
        if v is None:
            ax.bar(x, level, color=col, width=0.62)
            top = level
        else:
            lo, hi = sorted((level, level + v))
            ax.bar(x, hi - lo, bottom=lo, color=col, width=0.62)
            level += v
            top = hi
        ax.annotate(money(level if v is None else v), (x, top), xytext=(0, 3), textcoords="offset points",
                    ha="center", fontsize=9)
    ax.set_xticks(range(len(steps)))
    ax.set_xticklabels(["\n".join(ar(x) for x in n.split("\n")) for n, _, _ in steps], fontsize=9.5)
    ax.yaxis.set_major_formatter(FuncFormatter(money))
    ax.grid(axis="x", visible=False)
    ax.set_ylim(0, R * 1.12)
    return fig


# ======================================================================= chapter 6

def ch06_1():
    """Average unit cost falls with volume toward the variable cost per unit."""
    FC, p, v = 1910, 0.50, 0.27
    Q = [q for q in range(1000, 20001, 250)]
    avg = [FC / q + v for q in Q]
    q_star = FC / (p - v)
    fig, ax = axes("عدد الأرغفة في الشهر", "متوسط تكلفة الرغيف، دينار")
    ax.plot(Q, avg, color=NAVY, lw=2.2)
    ax.axhline(p, color=GOLD, lw=1.6)
    ax.axhline(v, color=GREY, lw=1, ls="--")
    ax.annotate(ar("السعر 0.50"), (19000, p), xytext=(0, 4), textcoords="offset points", ha="right", fontsize=10,
                color="#9a7417")
    ax.annotate(ar("التكلفة المتغيرة 0.27: حد لا ينزل تحته المتوسط"), (19000, v), xytext=(0, 4),
                textcoords="offset points", ha="right", fontsize=10, color=GREY)
    ax.plot([q_star], [p], "o", color=GOLD, ms=6)
    ax.annotate(ar(f"التعادل: {q_star:,.0f} رغيف"), (q_star, p), xytext=(10, 18), textcoords="offset points",
                fontsize=10, arrowprops=dict(arrowstyle="-", color=GREY))
    ax.set_ylim(0.2, 1.0)
    ax.xaxis.set_major_formatter(FuncFormatter(money))
    return fig


def ch06_2():
    """Make or buy: the cheaper choice changes at the volume where the two costs meet."""
    FC, vm, vb = 6000, 3.0, 5.0
    Q = list(range(0, 6001, 100))
    q = FC / (vb - vm)
    fig, ax = axes("الكمية في الشهر، قطعة", "التكلفة الشهرية، دينار")
    ax.plot(Q, [FC + vm * x for x in Q], color=NAVY, lw=2.2)
    ax.plot(Q, [vb * x for x in Q], color=GOLD, lw=2.2)
    ax.annotate(ar("التصنيع: 6,000 ثابتة، و3 لكل قطعة"), (5950, 17500), ha="right", fontsize=10, color=NAVY)
    ax.annotate(ar("الشراء: 5 لكل قطعة"), (2000, vb * 2000), xytext=(-8, 10), textcoords="offset points",
                ha="right", fontsize=10, color="#9a7417")
    ax.plot([q], [vb * q], "o", color=INK, ms=6)
    ax.annotate(ar(f"{q:,.0f} قطعة"), (q, vb * q), xytext=(8, -16), textcoords="offset points", fontsize=10)
    ax.annotate(ar("الشراء أرخص"), (1500, 20000), ha="center", fontsize=10, color="#9a7417")
    ax.annotate(ar("التصنيع أرخص"), (4800, 6000), ha="center", fontsize=10, color=NAVY)
    ax.xaxis.set_major_formatter(FuncFormatter(money))
    ax.yaxis.set_major_formatter(FuncFormatter(money))
    return fig


def ch07_1():
    """Power-sizing: cost grows slower than capacity when the exponent is below 1."""
    C1, Q1 = 1_000_000, 100
    Q = list(range(25, 401, 5))
    fig, ax = axes("الطاقة الإنتاجية، طن في اليوم", "تكلفة المصنع، دينار")
    for X, col in ((1.0, GREY), (0.8, TEAL), (0.6, NAVY)):
        c = [C1 * (q / Q1) ** X for q in Q]
        ax.plot(Q, c, color=col, lw=2.2 if X < 1 else 1.4, ls="-" if X < 1 else "--")
        ax.annotate(ar(f"الأس {X:g}: {c[-1] / 1e6:.2f} مليون"), (Q[-1], c[-1]), xytext=(4, 0),
                    textcoords="offset points", va="center", fontsize=10, color=col)
    ax.plot([Q1], [C1], "o", color=GOLD, ms=7)
    ax.annotate(ar("المصنع المعروف: 100 طن بمليون دينار"), (Q1, C1), xytext=(30, -45), textcoords="offset points",
                fontsize=10, arrowprops=dict(arrowstyle="-", color=GREY))
    ax.set_xlim(0, 540)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _p: f"{v / 1e6:.1f}"))
    ax.set_ylabel(ar("تكلفة المصنع، مليون دينار"))
    return fig


def ch07_2():
    """Learning curves: time per unit falls by a fixed ratio each time output doubles."""
    K = 100
    u = list(range(1, 65))
    fig, ax = axes("رقم الوحدة", "ساعات الوحدة")
    for r, col in ((0.90, TEAL), (0.80, NAVY)):
        b = math.log(r) / math.log(2)
        z = [K * x ** b for x in u]
        ax.plot(u, z, color=col, lw=2.2)
        ax.annotate(ar(f"منحنى {r * 100:.0f}%: الوحدة 64 تأخذ {z[-1]:.1f} ساعة"), (64, z[-1]), xytext=(-4, 8),
                    textcoords="offset points", ha="right", fontsize=10, color=col)
    for x in (1, 2, 4, 8, 16, 32, 64):
        ax.plot([x], [K * x ** (math.log(0.8) / math.log(2))], "o", color=NAVY, ms=4)
    ax.annotate(ar("النقاط عند الوحدات 1 و2 و4 و8 ...: كل نقطة 80% من التي قبلها"), (16, 41), xytext=(12, 90),
                textcoords="data", fontsize=10, arrowprops=dict(arrowstyle="-", color=GREY))
    ax.set_ylim(0, 105)
    return fig


# ======================================================================= chapter 7

def ch08_1():
    """A project's cash flows by type: investment, working capital, operating, salvage."""
    n = 5
    inv = [-100000] + [0] * n
    wc = [-15000] + [0] * (n - 1) + [15000]
    op = [0] + [30000] * n
    sv = [0] * n + [10000]
    k = list(range(n + 1))
    fig, ax = axes("السنة", "دينار")
    pos = [0] * (n + 1)
    neg = [0] * (n + 1)
    for vals, col, name in ((inv, NAVY, "استثمار: شراء الأصل"), (wc, GOLD, "رأس المال العامل"),
                            (op, TEAL, "تشغيل: بعد الضريبة"), (sv, GREY, "بيع الأصل بعد الضريبة")):
        bottom = [pos[j] if v >= 0 else neg[j] for j, v in enumerate(vals)]
        ax.bar(k, vals, bottom=bottom, color=col, width=0.6, label=ar(name))
        for j, v in enumerate(vals):
            if v >= 0:
                pos[j] += v
            else:
                neg[j] += v
    ax.axhline(0, color=INK, lw=0.9)
    ax.set_xticks(k)
    ax.yaxis.set_major_formatter(FuncFormatter(money))
    ax.legend(loc="lower right", fontsize=9.5)
    ax.grid(axis="x", visible=False)
    return fig


def ch08_2():
    """Same project, two depreciation methods: DDB moves cash toward the early years."""
    B, n, t, R = 100000, 5, 0.20, 34000
    sl = [B / n] * n
    ddb, bv = [], B
    for k in range(1, n + 1):
        d = max(2 / n * bv, bv / (n - k + 1))
        d = min(d, bv)
        ddb.append(d)
        bv -= d
    cf_sl = [R * (1 - t) + t * d for d in sl]
    cf_ddb = [R * (1 - t) + t * d for d in ddb]
    pv = lambda c: sum(x / 1.1 ** k for k, x in enumerate(c, start=1))
    k = list(range(1, n + 1))
    diff = [b - a for a, b in zip(cf_sl, cf_ddb)]
    fig, ax = axes("السنة", "الفرق في التدفق بعد الضريبة، دينار")
    ax.bar(k, diff, color=[GOLD if d >= 0 else NAVY for d in diff], width=0.55)
    for x, d in zip(k, diff):
        ax.annotate(money(d), (x, d), xytext=(0, 3 if d >= 0 else -12), textcoords="offset points", ha="center",
                    fontsize=9.5)
    ax.axhline(0, color=INK, lw=0.9)
    ax.set_title(ar(f"المتناقص المضاعف ناقص القسط الثابت. القيمة الحالية بنسبة 10%: {pv(cf_ddb) - pv(cf_sl):+,.0f} دينار"),
                 fontsize=10.5)
    ax.set_xticks(k)
    ax.yaxis.set_major_formatter(FuncFormatter(money))
    ax.grid(axis="x", visible=False)
    return fig


def ch08_3():
    """Borrowing half the investment: the owners' cash flows against the project's."""
    C, n, t, i_loan = 100000, 5, 0.20, 0.08
    op = 30000
    L = C / 2
    A = L * AP(i_loan, n)
    bal, eq = L, [-(C - L)]
    for _ in range(n):
        it = bal * i_loan
        bal -= A - it
        eq.append(op - A + t * it)
    proj = [-C] + [op] * n
    k = list(range(n + 1))
    fig, ax = axes("السنة", "دينار")
    ax.bar([x - 0.18 for x in k], proj, width=0.34, color=NAVY, label=ar(f"المشروع كله: معدل {IRR(proj) * 100:.2f}%"))
    ax.bar([x + 0.18 for x in k], eq, width=0.34, color=GOLD, label=ar(f"مال المالكين: معدل {IRR(eq) * 100:.2f}%"))
    ax.axhline(0, color=INK, lw=0.9)
    ax.set_xticks(k)
    ax.yaxis.set_major_formatter(FuncFormatter(money))
    ax.legend(fontsize=10, loc="lower right")
    ax.grid(axis="x", visible=False)
    return fig


def ch08_4():
    """Lease or buy: after-tax present cost of each, by the discount rate."""
    B, S, n, t, lease = 60000, 10000, 5, 0.20, 14000
    dep = (B - S) / n

    def buy(i):
        return B - sum(t * dep / (1 + i) ** k for k in range(1, n + 1)) - S / (1 + i) ** n

    def rent(i):
        return sum(lease * (1 - t) / (1 + i) ** k for k in range(1, n + 1))   # end of year, as in the text

    rates = [r / 4 for r in range(4, 81)]
    fig, ax = axes("نسبة الخصم بعد الضريبة", "القيمة الحالية للتكلفة، دينار")
    ax.plot(rates, [buy(r / 100) for r in rates], color=NAVY, lw=2.2)
    ax.plot(rates, [rent(r / 100) for r in rates], color=GOLD, lw=2.2)
    lo, hi = 1.0, 20.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if (buy(lo / 100) - rent(lo / 100)) * (buy(mid / 100) - rent(mid / 100)) <= 0:
            hi = mid
        else:
            lo = mid
    ax.axvline(lo, color=GREY, ls="--", lw=0.9)
    ax.annotate(ar(f"تتساويان عند {lo:.2f}%"), (lo, buy(lo / 100)), xytext=(8, 18), textcoords="offset points",
                fontsize=10)
    ax.annotate(ar("الشراء"), (18, buy(0.18)), xytext=(4, -14), textcoords="offset points", fontsize=10, color=NAVY)
    ax.annotate(ar("الاستئجار"), (18, rent(0.18)), xytext=(4, 6), textcoords="offset points", fontsize=10,
                color="#9a7417")
    ax.annotate(ar("الشراء أرخص"), (lo / 2 + 0.5, 53500), ha="center", fontsize=10.5, color=NAVY)
    ax.annotate(ar("الاستئجار أرخص"), ((lo + 20) / 2, 53500), ha="center", fontsize=10.5, color="#9a7417")
    ax.xaxis.set_major_formatter(FuncFormatter(pct))
    ax.yaxis.set_major_formatter(FuncFormatter(money))
    ax.set_xlim(1, 20)
    return fig


# ======================================================================= chapter 8

def ch09_1():
    """A fixed 1,000 a year in actual dinars loses purchasing power at 5% inflation."""
    f, n = 0.05, 10
    k = list(range(0, n + 1))
    const = [1000 / (1 + f) ** j for j in k]
    keep = [1000 * (1 + f) ** j for j in k]
    fig, ax = axes("السنة", "دينار")
    ax.plot(k, [1000] * len(k), color=NAVY, lw=2.2)
    ax.plot(k, const, color=RED, lw=2.2, marker="o", ms=3)
    ax.plot(k, keep, color=GOLD, lw=2.2, marker="o", ms=3)
    label_end(ax, n, 1000, "1,000 فعلي كل سنة", NAVY)
    label_end(ax, n, const[-1], f"قيمتها بأسعار اليوم: {const[-1]:,.0f}", RED)
    label_end(ax, n, keep[-1], f"ما يلزم فعليا لنفس القوة الشرائية: {keep[-1]:,.0f}", "#9a7417")
    ax.set_xlim(0, n + 7.5)
    ax.yaxis.set_major_formatter(FuncFormatter(money))
    return fig


def ch09_2():
    """Market rate needed for a real return of 5%, by the inflation rate."""
    ir = 0.05
    fs = [x / 2 for x in range(0, 41)]
    exact = [((1 + ir) * (1 + f / 100) - 1) * 100 for f in fs]
    approx = [ir * 100 + f for f in fs]
    fig, ax = axes("نسبة التضخم", "النسبة السوقية")
    ax.plot(fs, exact, color=NAVY, lw=2.2)
    ax.plot(fs, approx, color=GOLD, lw=1.6, ls="--")
    ax.annotate(ar("العلاقة الدقيقة"), (12, ((1.05) * 1.12 - 1) * 100), xytext=(-90, 18),
                textcoords="offset points", fontsize=10, color=NAVY, arrowprops=dict(arrowstyle="-", color=NAVY))
    ax.annotate(ar("التقريب: جمع النسبتين"), (15, 20), xytext=(12, -24), textcoords="offset points", fontsize=10,
                color="#9a7417", arrowprops=dict(arrowstyle="-", color=GOLD))
    ax.annotate(ar(f"عند تضخم 20%: الفرق {exact[-1] - approx[-1]:.0f} نقطة مئوية"), (20, 6), ha="right", fontsize=10)
    ax.xaxis.set_major_formatter(FuncFormatter(pct))
    ax.yaxis.set_major_formatter(FuncFormatter(pct))
    return fig


def ch09_3():
    """A deposit of 10,000 at 4% while prices rise 6%: more dinars, less purchasing power."""
    P, i, f, n = 10000, 0.04, 0.06, 10
    k = list(range(n + 1))
    nominal = [P * (1 + i) ** j for j in k]
    real = [P * ((1 + i) / (1 + f)) ** j for j in k]
    fig, ax = axes("السنة", "دينار")
    ax.plot(k, nominal, color=NAVY, lw=2.2, marker="o", ms=3)
    ax.plot(k, real, color=RED, lw=2.2, marker="o", ms=3)
    ax.axhline(P, color=GREY, ls=":", lw=1)
    label_end(ax, n, nominal[-1], f"الرصيد المكتوب: {nominal[-1]:,.0f}", NAVY)
    label_end(ax, n, real[-1], f"قوته الشرائية بأسعار اليوم: {real[-1]:,.0f}", RED)
    ax.set_xlim(0, n + 6.5)
    ax.yaxis.set_major_formatter(FuncFormatter(money))
    return fig


def ch09_4():
    """Inflation lowers a project's real after-tax present worth: depreciation does not rise with prices."""
    B, n, t, ir, net = 100000, 5, 0.20, 0.08, 30000
    dep = B / n

    def pw(f):
        im = (1 + ir) * (1 + f) - 1
        v = -B
        for k in range(1, n + 1):
            before = net * (1 + f) ** k
            v += (before - t * (before - dep)) / (1 + im) ** k
        return v

    fs = [x / 2 for x in range(0, 31)]
    fig, ax = axes("نسبة التضخم", "القيمة الحالية بعد الضريبة، دينار")
    v = [pw(f / 100) for f in fs]
    ax.plot(fs, v, color=NAVY, lw=2.2)
    ax.annotate(f"{v[0]:,.0f}", (0, v[0]), xytext=(6, 4), textcoords="offset points", fontsize=10)
    ax.annotate(f"{v[-1]:,.0f}", (15, v[-1]), xytext=(-6, 8), textcoords="offset points", ha="right", fontsize=10)
    ax.xaxis.set_major_formatter(FuncFormatter(pct))
    ax.yaxis.set_major_formatter(FuncFormatter(money))
    return fig


# ======================================================================= chapter 9

def esl_data(C=40000, keep=0.75, O1=5000, G=2000, i=0.10, N=10):
    rows = []
    for n in range(1, N + 1):
        M = C * keep ** n
        cr = C * AP(i, n) - M * AF(i, n)
        pw_o = sum((O1 + G * (k - 1)) / (1 + i) ** k for k in range(1, n + 1))
        om = pw_o * AP(i, n)
        rows.append((n, cr, om, cr + om))
    return rows


def ch10_1():
    """Economic service life: capital recovery falls with age, operating cost rises, the total has a minimum."""
    rows = esl_data()
    n = [r[0] for r in rows]
    fig, ax = axes("عدد سنوات الاحتفاظ بالأصل", "القيمة السنوية للتكلفة، دينار")
    ax.plot(n, [r[1] for r in rows], color=TEAL, lw=2, marker="o", ms=3)
    ax.plot(n, [r[2] for r in rows], color=GOLD, lw=2, marker="o", ms=3)
    ax.plot(n, [r[3] for r in rows], color=NAVY, lw=2.4, marker="o", ms=4)
    best = min(rows, key=lambda r: r[3])
    ax.plot([best[0]], [best[3]], "o", color=RED, ms=8, zorder=5)
    ax.annotate(ar(f"العمر الاقتصادي: {best[0]} سنوات، {best[3]:,.0f} سنويا"), (best[0], best[3]), xytext=(0, -22),
                textcoords="offset points", ha="center", fontsize=10, color=RED)
    label_end(ax, n[-1], rows[-1][1], "استرداد رأس المال", TEAL)
    label_end(ax, n[-1], rows[-1][2], "التشغيل والصيانة", "#9a7417")
    label_end(ax, n[-1], rows[-1][3], "المجموع", NAVY)
    ax.set_xticks(n)
    ax.set_xlim(0.5, n[-1] + 3.2)
    ax.yaxis.set_major_formatter(FuncFormatter(money))
    return fig


def ch10_2():
    """Keep the defender one more year while its marginal cost stays below the challenger's annual cost."""
    M0, keep, O1, G, i = 12000, 0.80, 7000, 1800, 0.10
    challenger = 11800
    k = list(range(1, 6))
    marg, M = [], M0
    for j in k:
        M1 = M * keep
        marg.append(M - M1 + i * M + O1 + G * (j - 1))
        M = M1
    fig, ax = axes("سنة الاحتفاظ بالمدافع", "دينار")
    ax.bar(k, marg, color=[NAVY if m <= challenger else RED for m in marg], width=0.55)
    for x, m in zip(k, marg):
        ax.annotate(f"{m:,.0f}", (x, m), xytext=(0, 3), textcoords="offset points", ha="center", fontsize=9.5)
    ax.axhline(challenger, color=GOLD, lw=2)
    ax.set_title(ar(f"الخط الأصفر: القيمة السنوية للمتحدي عند عمره الاقتصادي، {challenger:,.0f}"), fontsize=10.5,
                 color="#9a7417")
    ax.set_xticks(k)
    ax.set_ylim(0, max(marg) * 1.18)
    ax.yaxis.set_major_formatter(FuncFormatter(money))
    ax.grid(axis="x", visible=False)
    return fig


def ch10_3():
    """Which value of the old machine enters the analysis: only its market value today."""
    items = [("الثمن الأصلي قبل 4 سنوات", 50000, GREY), ("القيمة الدفترية اليوم", 30000, GREY),
             ("القيمة السوقية اليوم", 18000, NAVY)]
    fig, ax = axes(None, None, size=(6.4, 2.6))
    for y, (name, v, col) in enumerate(reversed(items)):
        ax.barh(y, v, color=col, height=0.55)
        ax.annotate(f"{v:,.0f}", (v, y), xytext=(4, 0), textcoords="offset points", va="center", fontsize=10)
    ax.set_yticks(range(len(items)))
    ax.set_yticklabels([ar(n) for n, _, _ in reversed(items)])
    ax.annotate(ar("تكلفة غارقة: لا تدخل القرار"), (51000, 2), xytext=(36, 0), textcoords="offset points",
                va="center", fontsize=10, color=GREY)
    ax.annotate(ar("رقم محاسبي: لا يدخل القرار"), (31000, 1), xytext=(36, 0), textcoords="offset points",
                va="center", fontsize=10, color=GREY)
    ax.annotate(ar("ما تتنازل عنه إذا احتفظت بالآلة"), (19000, 0), xytext=(36, 0), textcoords="offset points",
                va="center", fontsize=10, color=NAVY)
    ax.set_xlim(0, 80000)
    ax.xaxis.set_major_formatter(FuncFormatter(money))
    ax.grid(axis="y", visible=False)
    return fig


def ch10_4():
    """An overhaul in year 4: a large cost now, lower operating costs after it."""
    k = list(range(1, 9))
    without = [6000 + 1500 * (j - 1) + (0 if j < 5 else 900 * (j - 4) ** 2) for j in k]
    withov = [w if j < 5 else 6500 + 1200 * (j - 5) for j, w in zip(k, without)]
    fig, ax = axes("السنة", "تكاليف التشغيل والصيانة، دينار")
    ax.plot(k, without, color=RED, lw=2.2, marker="o", ms=4)
    ax.plot(k, withov, color=NAVY, lw=2.2, marker="o", ms=4)
    ax.bar([4], [15000], color=GOLD, width=0.45, alpha=0.9)
    ax.annotate(ar("الإصلاح الشامل: 15,000 مرة واحدة"), (4, 15000), xytext=(-8, 6), textcoords="offset points",
                ha="right", fontsize=10, color="#9a7417")
    label_end(ax, 8, without[-1], "بدون إصلاح", RED)
    label_end(ax, 8, withov[-1], "بعد الإصلاح", NAVY)
    ax.set_xticks(k)
    ax.set_xlim(0.5, 9.8)
    ax.yaxis.set_major_formatter(FuncFormatter(money))
    return fig


# ======================================================================= chapter 10

def ch11_1():
    """Two projects with the same expected present worth and different risk."""
    A = [(-5000, 0.25), (10000, 0.50), (25000, 0.25)]
    B = [(5000, 0.25), (10000, 0.50), (15000, 0.25)]
    fig, (a2, a1) = plt.subplots(1, 2, figsize=(6.6, 3.0), sharey=True)
    for ax, data, name, col in ((a1, A, "المشروع أ", NAVY), (a2, B, "المشروع ب", TEAL)):
        ev = sum(x * p for x, p in data)
        sd = math.sqrt(sum(p * (x - ev) ** 2 for x, p in data))
        ax.bar([x / 1000 for x, _ in data], [p for _, p in data], width=3.2, color=[RED if x < 0 else col for x, _ in data])
        ax.axvline(ev / 1000, color=GOLD, lw=1.6, ls="--")
        ax.set_title(ar(f"{name}: المتوقع {ev:,.0f}، الانحراف {sd:,.0f}"), fontsize=10.5)
        ax.set_xlabel(ar("القيمة الحالية، ألف دينار"))
        ax.set_xlim(-9, 29)
        ax.grid(axis="x", visible=False)
    a2.set_ylabel(ar("الاحتمال"))
    a1.tick_params(labelleft=True)
    a1.set_ylabel("")
    fig.tight_layout()
    return fig


def ch11_2():
    """A decision tree: a square for the decision, circles for chance, values rolled back."""
    fig, ax = plt.subplots(figsize=(6.6, 3.4))
    ax.axis("off")
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6)

    def node(x, y, kind, color):
        if kind == "d":
            ax.add_patch(plt.Rectangle((x - 0.22, y - 0.22), 0.44, 0.44, color=color))
        else:
            ax.add_patch(plt.Circle((x, y), 0.24, color=color))

    def line(x1, y1, x2, y2, text=None, above=True):
        ax.plot([x1, x2], [y1, y2], color=GREY, lw=1.3)
        if text:
            ax.annotate(ar(text), ((x1 + x2) / 2, (y1 + y2) / 2), xytext=(0, 5 if above else -13),
                        textcoords="offset points", ha="center", fontsize=9.5, color=INK)

    big = 0.6 * 900000 + 0.4 * (-300000)
    small = 0.6 * 450000 + 0.4 * 100000
    node(1, 3, "d", NAVY)
    line(1.2, 3, 3.6, 4.6, "مصنع كبير")
    line(1.2, 3, 3.6, 1.4, "مصنع صغير", above=False)
    node(3.8, 4.6, "c", TEAL)
    node(3.8, 1.4, "c", TEAL)
    for (y0, outs) in ((4.6, [("طلب مرتفع 0.6", 900000, 5.5), ("طلب منخفض 0.4", -300000, 3.7)]),
                       (1.4, [("طلب مرتفع 0.6", 450000, 2.3), ("طلب منخفض 0.4", 100000, 0.5)])):
        for text, v, y in outs:
            line(4.04, y0, 7.6, y, text, above=y > y0)
            ax.annotate(money(v), (7.7, y), va="center", fontsize=10, color=RED if v < 0 else INK)
    ax.annotate(ar(f"المتوقع {big:,.0f}"), (3.8, 4.6), xytext=(0, -24), textcoords="offset points", ha="center",
                fontsize=10, color=TEAL)
    ax.annotate(ar(f"المتوقع {small:,.0f}"), (3.8, 1.4), xytext=(0, 14), textcoords="offset points", ha="center",
                fontsize=10, color=TEAL)
    ax.annotate(ar(f"القرار: الكبير، {max(big, small):,.0f}"), (1, 3), xytext=(0, -26), textcoords="offset points",
                ha="center", fontsize=10, color=NAVY)
    ax.annotate(ar("مربع: قرار نختاره. دائرة: احتمال لا نتحكم به"), (9.9, 0.05), ha="right", fontsize=9.5, color=GREY)
    return fig


def ch11_3():
    """A normal present worth: mean 5,000, standard deviation 4,000. The shaded area is the chance of a loss."""
    mu, sd = 5000, 4000
    xs = [mu + sd * (z / 20) for z in range(-80, 81)]
    pdf = [math.exp(-0.5 * ((x - mu) / sd) ** 2) / (sd * math.sqrt(2 * math.pi)) for x in xs]
    p_loss = 0.5 * (1 + math.erf((0 - mu) / (sd * math.sqrt(2))))
    fig, ax = axes("القيمة الحالية، دينار", None)
    ax.plot(xs, pdf, color=NAVY, lw=2.2)
    ax.fill_between([x for x in xs if x <= 0], [p for x, p in zip(xs, pdf) if x <= 0], color=RED, alpha=0.5)
    ax.axvline(0, color=INK, lw=0.9)
    ax.axvline(mu, color=GOLD, lw=1.4, ls="--")
    ax.annotate(ar(f"احتمال الخسارة {p_loss * 100:.2f}%"), (-2000, max(pdf) * 0.15), xytext=(-70, 40),
                textcoords="offset points", fontsize=10, color=RED, arrowprops=dict(arrowstyle="-", color=RED))
    ax.annotate(ar("المتوسط 5,000"), (mu, max(pdf)), xytext=(6, -4), textcoords="offset points", fontsize=10)
    ax.set_yticks([])
    ax.xaxis.set_major_formatter(FuncFormatter(money))
    ax.spines["left"].set_visible(False)
    return fig


def ch11_4():
    """The option to abandon cuts off the worst outcome and raises the expected value."""
    outs = [("فشل", 0.3, -40000), ("متوسط", 0.4, 10000), ("نجاح", 0.3, 50000)]
    salvage = -8000
    fig, ax = axes(None, "القيمة الحالية، دينار")
    x = list(range(len(outs)))
    without = [v for _, _, v in outs]
    withopt = [max(v, salvage) for v in without]
    ax.bar([j - 0.18 for j in x], without, width=0.34, color=GREY, label=ar("بدون خيار"))
    ax.bar([j + 0.18 for j in x], withopt, width=0.34, color=NAVY, label=ar("مع خيار الإيقاف والبيع"))
    ax.axhline(0, color=INK, lw=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels([ar(f"{n}، احتمال {p:g}") for n, p, _ in outs])
    e0 = sum(p * v for _, p, v in outs)
    e1 = sum(p * max(v, salvage) for _, p, v in outs)
    ax.set_title(ar(f"المتوقع بدون خيار {e0:,.0f}، ومع الخيار {e1:,.0f}. قيمة الخيار {e1 - e0:,.0f}"), fontsize=10.5)
    ax.yaxis.set_major_formatter(FuncFormatter(money))
    ax.legend(fontsize=10, loc="upper left")
    ax.grid(axis="x", visible=False)
    return fig


# ======================================================================= chapter 11

def ch12_1():
    """Cost of capital and the debt ratio: debt is cheaper, but both costs rise with debt."""
    ws = [w / 100 for w in range(0, 81, 2)]
    kd = [0.07 + 0.10 * w ** 2 for w in ws]
    ke = [0.14 + 0.12 * w ** 2 / (1 - w + 0.2) for w in ws]
    t = 0.20
    wacc = [w * k * (1 - t) + (1 - w) * e for w, k, e in zip(ws, kd, ke)]
    x = [w * 100 for w in ws]
    fig, ax = axes("نسبة الدين في التمويل", "التكلفة")
    ax.plot(x, [e * 100 for e in ke], color=GOLD, lw=2)
    ax.plot(x, [k * (1 - t) * 100 for k in kd], color=TEAL, lw=2)
    ax.plot(x, [c * 100 for c in wacc], color=NAVY, lw=2.6)
    j = min(range(len(wacc)), key=lambda q: wacc[q])
    ax.plot([x[j]], [wacc[j] * 100], "o", color=RED, ms=7)
    ax.annotate(ar(f"أقل متوسط: {wacc[j] * 100:.2f}% عند دين {x[j]:.0f}%"), (x[j], wacc[j] * 100), xytext=(0, -22),
                textcoords="offset points", ha="center", fontsize=10, color=RED)
    label_end(ax, x[-1], ke[-1] * 100, "تكلفة حقوق الملكية", "#9a7417")
    label_end(ax, x[-1], kd[-1] * (1 - t) * 100, "تكلفة الدين بعد الضريبة", TEAL)
    label_end(ax, x[-1], wacc[-1] * 100, "المتوسط المرجح", NAVY)
    ax.xaxis.set_major_formatter(FuncFormatter(pct))
    ax.yaxis.set_major_formatter(FuncFormatter(pct))
    ax.set_xlim(0, 112)
    return fig


def ch12_2():
    """Price of a 1,000 bond with an 8% coupon and 10 years left, by the market yield."""
    F, c, n = 1000, 0.08, 10
    ys = [y / 4 for y in range(8, 65)]
    price = [c * F * PA(y / 100, n) + F * PF(y / 100, n) for y in ys]
    fig, ax = axes("العائد حتى الاستحقاق", "سعر السند، دينار")
    ax.plot(ys, price, color=NAVY, lw=2.2)
    ax.axhline(F, color=GREY, ls=":", lw=1)
    ax.axvline(8, color=GREY, ls=":", lw=1)
    ax.plot([8], [F], "o", color=GOLD, ms=7)
    ax.annotate(ar("العائد = نسبة الكوبون 8%: السعر = القيمة الاسمية"), (8, F), xytext=(12, 22),
                textcoords="offset points", fontsize=10)
    ax.annotate(ar("سعر أعلى من 1,000: العائد أقل من 8%"), (8.8, 1300), fontsize=10, color=NAVY)
    ax.annotate(ar("سعر أقل من 1,000: العائد أعلى من 8%"), (2.3, 740), fontsize=10, color=NAVY)
    ax.xaxis.set_major_formatter(FuncFormatter(pct))
    ax.yaxis.set_major_formatter(FuncFormatter(money))
    return fig


def ch12_3():
    """The budget example: projects in order of profitability index, against the budget of 100,000."""
    pr = {"A": (30000, 9000), "B": (40000, 14000), "C": (25000, 6500), "D": (50000, 15500), "E": (20000, 7000)}
    order = sorted(pr, key=lambda k: -pr[k][1] / pr[k][0])
    fig, ax = axes("الاستثمار المتراكم، دينار", "مؤشر الربحية")
    x = 0
    for name in order:
        c, v = pr[name]
        ax.bar(x, v / c, width=c, align="edge", color=NAVY if x + c <= 100000 else GREY, edgecolor="white")
        ax.annotate(name, (x + c / 2, v / c), xytext=(0, 3), textcoords="offset points", ha="center", fontsize=11)
        x += c
    ax.axvline(100000, color=RED, lw=1.8)
    ax.annotate(ar("الميزانية 100,000"), (100000, 0.37), xytext=(5, 0), textcoords="offset points", fontsize=10,
                color=RED)
    ax.set_ylim(0, 0.40)
    ax.set_xlim(0, 170000)
    ax.xaxis.set_major_formatter(FuncFormatter(money))
    ax.grid(axis="x", visible=False)
    return fig


def ch12_4():
    """Owners' return against the project's return, for three debt ratios; loan at 8%, tax 20%."""
    kd, t = 0.08, 0.20
    rs = [r / 2 for r in range(0, 41)]
    fig, ax = axes("عائد المشروع قبل الضريبة", "عائد المالكين بعد الضريبة")
    for w, col, name in ((0.0, GREY, "بدون دين"), (0.5, TEAL, "نصف التمويل دين"), (0.7, NAVY, "دين بنسبة 70%")):
        roe = [((r / 100 - w * kd) * (1 - t) / (1 - w)) * 100 for r in rs]
        ax.plot(rs, roe, color=col, lw=2.2)
        label_end(ax, rs[-1], roe[-1], name, col)
    ax.axvline(kd * 100, color=GOLD, ls="--", lw=1.2)
    ax.annotate(ar("عند 8%، فائدة القرض، تلتقي الخطوط"), (8, 6.4), xytext=(10, -40), textcoords="offset points",
                fontsize=10, arrowprops=dict(arrowstyle="-", color=GREY))
    ax.axhline(0, color=INK, lw=0.8)
    ax.set_xlim(0, 27)
    ax.xaxis.set_major_formatter(FuncFormatter(pct))
    ax.yaxis.set_major_formatter(FuncFormatter(pct))
    return fig


# ======================================================================= chapter 12

PUB = {"A": (4000000, 120000, 520000, 40000), "B": (5500000, 150000, 680000, 50000),
       "C": (7500000, 180000, 820000, 60000)}


def ch13_1():
    """Each public project's flows sorted by who bears them: people (benefits, disbenefits) or government (costs)."""
    fig, ax = axes(None, "مليون دينار في السنة")
    pa = PA(0.06, 30)
    x = list(range(len(PUB)))
    for j, (name, (I, M, B, D)) in enumerate(PUB.items()):
        cap = I * AP(0.06, 30)
        ax.bar(j - 0.18, B / 1e6, width=0.34, color=TEAL)
        ax.bar(j - 0.18, -D / 1e6, width=0.34, color=RED)
        ax.bar(j + 0.18, -(cap + M) / 1e6, width=0.34, color=NAVY)
    ax.axhline(0, color=INK, lw=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels([ar(f"البديل {k}") for k in PUB])
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=TEAL, label=ar("منافع للناس")), Patch(color=RED, label=ar("أضرار للناس")),
                       Patch(color=NAVY, label=ar("تكاليف الحكومة: الاستثمار سنويا والتشغيل"))],
              fontsize=9.5, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=3, frameon=False)
    ax.set_ylim(-0.85, 0.95)
    ax.grid(axis="x", visible=False)
    return fig


def ch13_2():
    """Incremental B/C: compare each alternative with the best so far, not with zero."""
    pa = PA(0.06, 30)
    pts = sorted(((I + M * pa) / 1e6, (B - D) * pa / 1e6, k) for k, (I, M, B, D) in PUB.items())
    fig, ax = axes("القيمة الحالية للتكاليف، مليون دينار", "القيمة الحالية للمنافع الصافية، مليون دينار")
    lim = 11
    ax.plot([0, lim], [0, lim], color=GREY, ls="--", lw=1)
    ax.annotate(ar("خط النسبة 1"), (2.5, 2.5), xytext=(6, -14), textcoords="offset points", fontsize=10, color=GREY)
    prev = (0, 0, "لا شيء")
    for c, b, k in pts:
        ax.plot([c], [b], "o", color=NAVY, ms=8)
        ax.annotate(ar(f"البديل {k}، نسبته {b / c:.2f}"), (c, b), xytext=(9, -14), textcoords="offset points",
                    fontsize=10)
        r = (b - prev[1]) / (c - prev[0])
        ax.annotate("", (c, b), xytext=(prev[0], prev[1]),
                    arrowprops=dict(arrowstyle="-|>", color=GOLD if r >= 1 else RED, lw=1.6))
        ax.annotate(f"{r:.2f}", ((c + prev[0]) / 2, (b + prev[1]) / 2), xytext=(-24, 6), textcoords="offset points",
                    fontsize=10, color="#9a7417" if r >= 1 else RED)
        if r >= 1:
            prev = (c, b, k)
    ax.set_xlim(0, lim)
    ax.set_ylim(0, lim)
    ax.set_aspect("equal")
    return fig


def ch13_3():
    """The discount rate decides long projects: B/C of a 50-year dam by the rate."""
    I, B = 10e6, 0.9e6
    rs = [r / 4 for r in range(4, 49)]
    bc = [B * PA(r / 100, 50) / I for r in rs]
    lo, hi = 1, 12
    for _ in range(60):
        m = (lo + hi) / 2
        if B * PA(m / 100, 50) / I > 1:
            lo = m
        else:
            hi = m
    fig, ax = axes("نسبة الخصم", "نسبة المنفعة إلى التكلفة")
    ax.plot(rs, bc, color=NAVY, lw=2.2)
    ax.axhline(1, color=INK, lw=0.9)
    ax.axvline(lo, color=GREY, ls="--", lw=1)
    ax.annotate(ar(f"تصبح النسبة 1 عند {lo:.2f}%"), (lo, 1), xytext=(8, 20), textcoords="offset points", fontsize=10)
    for r in (3, 7, 10):
        v = B * PA(r / 100, 50) / I
        ax.plot([r], [v], "o", color=GOLD, ms=5)
        ax.annotate(f"{v:.2f}", (r, v), xytext=(6, 4), textcoords="offset points", fontsize=9.5)
    ax.xaxis.set_major_formatter(FuncFormatter(pct))
    return fig


def ch13_4():
    """Cost-effectiveness: options by cost and lives saved; the efficient ones form the lower edge."""
    opts = {"أ": (2.0, 4), "ب": (3.0, 9), "ج": (4.5, 10), "د": (5.0, 14), "هـ": (7.5, 17), "و": (6.0, 12)}
    fig, ax = axes("التكلفة، مليون دينار", "حوادث قاتلة تمنع في السنة")
    pts = sorted(opts.items(), key=lambda kv: kv[1][0])
    # strong dominance: another option costs no more and prevents no fewer
    strong = {n for n, (c, e) in pts if any(c2 <= c and e2 >= e and (c2, e2) != (c, e) for c2, e2 in opts.values())}
    # extended dominance: on the frontier the cost of each extra accident must rise;
    # an option whose incremental cost is above the next one's is skipped
    eff = [(n, c, e) for n, (c, e) in pts if n not in strong]
    changed = True
    while changed:
        changed = False
        for j in range(1, len(eff) - 1):
            r1 = (eff[j][1] - eff[j - 1][1]) / (eff[j][2] - eff[j - 1][2])
            r2 = (eff[j + 1][1] - eff[j][1]) / (eff[j + 1][2] - eff[j][2])
            if r1 > r2:
                eff.pop(j)
                changed = True
                break
    keep = {n for n, _, _ in eff}
    for name, (c, e) in pts:
        col = NAVY if name in keep else GREY
        ax.plot([c], [e], "o" if name not in strong else "o", color=col, ms=8,
                mfc=col if name in keep or name in strong else "white")
        ax.annotate(ar(f"{name}: {c / e * 1000:,.0f} ألف للحادث"), (c, e), xytext=(7, -4), textcoords="offset points",
                    fontsize=9.5, color=INK if name in keep else GREY)
    ax.plot([c for _, c, _ in eff], [e for _, _, e in eff], color=TEAL, lw=1.4, ls="--")
    for (n1, c1, e1), (n2, c2, e2) in zip(eff, eff[1:]):
        ax.annotate(ar(f"{(c2 - c1) / (e2 - e1) * 1000:,.0f} ألف"), ((c1 + c2) / 2, (e1 + e2) / 2), xytext=(-6, 6),
                    textcoords="offset points", ha="right", fontsize=9, color=TEAL)
    ax.annotate(ar("الرمادي المملوء: بديل أرخص يمنع حوادث أكثر. الرمادي المفرغ: هيمنة ممتدة"), (9.3, 2.6), ha="right",
                fontsize=9.5, color=GREY)
    ax.set_xlim(1.5, 9.5)
    ax.set_ylim(2, 19)
    return fig


# ======================================================================= chapter 13

ALTS = {"A": [41000, 8, 12], "B": [38000, 6, 15], "C": [47000, 9, 10]}
BETTER = ["low", "high", "low"]
W = [0.5, 0.3, 0.2]
CRIT = ["التكلفة", "الجودة", "مدة التسليم"]


def scaled():
    cols = list(zip(*ALTS.values()))
    out = {}
    for name, row in ALTS.items():
        s = []
        for j, x in enumerate(row):
            lo, hi = min(cols[j]), max(cols[j])
            s.append((x - lo) / (hi - lo) if BETTER[j] == "high" else (hi - x) / (hi - lo))
        out[name] = s
    return out


def ch14_1():
    """Dominance: a supplier worse or equal on both criteria and worse on one is removed."""
    pts = {"A": (41, 8), "B": (38, 6), "C": (47, 9), "D": (44, 7), "E": (40, 9)}
    fig, ax = axes("التكلفة، ألف دينار: الأقل أفضل", "الجودة من 10: الأعلى أفضل")
    for k, (c, q) in pts.items():
        dom = [k2 for k2, (c2, q2) in pts.items() if k2 != k and c2 <= c and q2 >= q and (c2, q2) != (c, q)]
        ax.plot([c], [q], "o", color=GREY if dom else NAVY, ms=9)
        ax.annotate(ar(f"البديل {k}" + (f"، يسيطر عليه {dom[0]}" if dom else "")), (c, q), xytext=(8, -4),
                    textcoords="offset points", fontsize=10.5, color=GREY if dom else INK)
    ax.annotate("", (39.6, 8.4), xytext=(46.5, 5.4), arrowprops=dict(arrowstyle="-|>", color=GOLD, lw=1.4))
    ax.annotate(ar("اتجاه الأفضل"), (39.6, 8.4), xytext=(-4, -14), textcoords="offset points", ha="right", fontsize=10,
                color="#9a7417")
    ax.set_xlim(37, 51)
    ax.set_ylim(5, 10)
    ax.invert_xaxis()
    return fig


def ch14_2():
    """Scaling to 0 to 1: the worst value becomes 0 and the best becomes 1, in either direction."""
    fig, (a2, a1) = plt.subplots(1, 2, figsize=(6.6, 3.0), sharey=True)
    lo, hi = 6, 9
    a1.plot([lo, hi], [0, 1], color=NAVY, lw=2.2)
    for k, v in (("A", 8), ("B", 6), ("C", 9)):
        u = (v - lo) / (hi - lo)
        a1.plot([v], [u], "o", color=GOLD, ms=7)
        a1.annotate(f"{k}: {u:.2f}", (v, u), xytext=(6, -12), textcoords="offset points", fontsize=10)
    a1.set_title(ar("الجودة: الأعلى أفضل"), fontsize=10.5)
    a1.set_xlabel(ar("التقييم من 10"))
    lo, hi = 38, 47
    a2.plot([lo, hi], [1, 0], color=NAVY, lw=2.2)
    for k, v in (("A", 41), ("B", 38), ("C", 47)):
        u = (hi - v) / (hi - lo)
        a2.plot([v], [u], "o", color=GOLD, ms=7)
        a2.annotate(f"{k}: {u:.2f}", (v, u), xytext=(6, 4), textcoords="offset points", fontsize=10)
    a2.set_title(ar("التكلفة: الأقل أفضل"), fontsize=10.5)
    a2.set_xlabel(ar("ألف دينار"))
    a2.set_ylabel(ar("الدرجة الموحدة u"))
    a1.tick_params(labelleft=True)
    fig.tight_layout()
    return fig


def ch14_3():
    """Weighted sum: each bar is an alternative's score, split by what each criterion adds."""
    sc = scaled()
    cols = [NAVY, GOLD, TEAL]
    fig, ax = axes(None, "الدرجة المرجحة", size=(6.4, 3.2))
    names = list(ALTS)
    left = [0] * len(names)
    for j in range(3):
        vals = [W[j] * sc[n][j] for n in names]
        ax.barh(range(len(names)), vals, left=left, color=cols[j], height=0.55,
                label=ar(f"{CRIT[j]}، الوزن {W[j]:g}"))
        left = [a + b for a, b in zip(left, vals)]
    for y, v in enumerate(left):
        ax.annotate(f"{v:.3f}", (v, y), xytext=(4, 0), textcoords="offset points", va="center", fontsize=10.5)
    ax.set_yticks(range(len(names)))
    ax.set_yticklabels([ar(f"البديل {n}") for n in names])
    ax.set_xlim(0, 1)
    ax.set_ylabel("")
    ax.legend(fontsize=9.5, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3, frameon=False)
    ax.grid(axis="y", visible=False)
    return fig


def ch14_4():
    """How the best alternative changes with the weight of cost; the other two weights keep their 3 : 2 ratio."""
    sc = scaled()
    ws = [k / 100 for k in range(0, 101)]
    cols = {"A": GOLD, "B": NAVY, "C": TEAL}
    fig, ax = axes("وزن التكلفة", "الدرجة المرجحة")
    for n, s in sc.items():
        y = [wc * s[0] + (1 - wc) * 0.6 * s[1] + (1 - wc) * 0.4 * s[2] for wc in ws]
        ax.plot([w * 100 for w in ws], y, color=cols[n], lw=2.2)
        ax.annotate(ar(f"البديل {n}"), (100, y[-1]), xytext=(5, 0), textcoords="offset points", va="center",
                    fontsize=10.5, color=cols[n])
    # where the leader changes
    lead = []
    for wc in ws:
        v = {n: wc * s[0] + (1 - wc) * 0.6 * s[1] + (1 - wc) * 0.4 * s[2] for n, s in sc.items()}
        lead.append(max(v, key=v.get))
    for k in range(1, len(ws)):
        if lead[k] != lead[k - 1]:
            # exact crossing of the two lines, not the grid point after it
            p1, p2 = sc[lead[k - 1]], sc[lead[k]]
            f = lambda s_, wc: wc * s_[0] + (1 - wc) * (0.6 * s_[1] + 0.4 * s_[2])
            d0 = f(p1, 0) - f(p2, 0)
            d1 = f(p1, 1) - f(p2, 1)
            wx = d0 / (d0 - d1)
            ax.axvline(wx * 100, color=GREY, ls="--", lw=1)
            ax.annotate(ar(f"يتغير الأفضل عند {wx * 100:.0f}%"), (wx * 100, 0.02), xytext=(4, 0),
                        textcoords="offset points", fontsize=9.5, color=GREY)
    ax.axvline(50, color=RED, lw=1, ls=":")
    ax.annotate(ar("الوزن المختار 50%"), (50, 0.95), xytext=(4, 0), textcoords="offset points", fontsize=9.5, color=RED)
    ax.xaxis.set_major_formatter(FuncFormatter(pct))
    ax.set_xlim(0, 112)
    ax.set_ylim(0, 1.02)
    return fig


# ======================================================================= chapter 7

def ch07_3():
    """From the observed time to the time the company pays for: one part, in minutes."""
    OT, R, al, e = 4.2, 1.10, 0.15, 0.90
    NT = OT * R
    ST = NT * (1 + al)
    paid = ST / e
    steps = [("الزمن المرصود", OT, GREY), ("تصحيح الأداء 110%", NT - OT, TEAL), ("السماحات 15%", ST - NT, GOLD),
             ("الكفاءة 90%", paid - ST, RED)]
    fig, ax = axes(None, "دقيقة لكل قطعة")
    level = 0
    for x, (name, v, col) in enumerate(steps):
        ax.bar(x, v, bottom=level, color=col, width=0.6)
        level += v
        ax.annotate(f"{level:.2f}", (x, level), xytext=(0, 3), textcoords="offset points", ha="center", fontsize=10)
    ax.bar(len(steps), level, color=NAVY, width=0.6)
    ax.annotate(f"{level:.2f}", (len(steps), level), xytext=(0, 3), textcoords="offset points", ha="center", fontsize=10)
    names = [n for n, _, _ in steps] + ["الزمن المدفوع"]
    ax.set_xticks(range(len(names)))
    ax.set_xticklabels([ar(n) for n in names], fontsize=9.5)
    ax.set_ylim(0, level * 1.15)
    ax.grid(axis="x", visible=False)
    ax.set_title(ar(f"الزمن المعياري {ST:.2f} دقيقة، والمدفوع أكثر من المرصود بنسبة {(paid / OT - 1) * 100:.0f}%"),
                 fontsize=10.5)
    return fig


def ch07_4():
    """Material bought for one good shaft, in kilograms: what stays in it and where the rest goes."""
    Wn, h, r = 2.0, 0.20, 0.04
    Wg = Wn / (1 - h)
    Wb = Wg / (1 - r)
    parts = [("في العمود", Wn, NAVY), ("رايش التشغيل", Wg - Wn, GOLD), ("مع المرفوض", Wb - Wg, RED)]
    fig, ax = axes("كيلوغرام لكل عمود جيد", None, size=(6.4, 2.3))
    left = 0
    for name, v, col in parts:
        ax.barh(0, v, left=left, color=col, height=0.5)
        if v > 0.3:
            ax.annotate(ar(f"{name}\n{v:.3f}"), (left + v / 2, 0), ha="center", va="center", fontsize=9.5,
                        color="white" if col == NAVY else INK)
        else:                                    # too narrow: label above, with a leader
            ax.annotate(ar(f"{name}: {v:.3f}"), (left + v / 2, 0.25), xytext=(0, 16), textcoords="offset points",
                        ha="center", fontsize=9.5, color=INK, arrowprops=dict(arrowstyle="-", color=GREY))
        left += v
    ax.annotate(ar(f"المشترى {Wb:.3f} كغ"), (Wb, 0), xytext=(6, 0), textcoords="offset points", va="center",
                fontsize=10.5)
    ax.set_yticks([])
    ax.set_xlim(0, Wb * 1.3)
    ax.set_ylim(-0.5, 0.9)
    ax.grid(axis="y", visible=False)
    ax.spines["left"].set_visible(False)
    return fig


# ======================================================================= appendix: design optimization

def opt_1():
    """A truck's cost per kilometre by speed: one part rises, one falls, the total has a minimum."""
    a, b, k = 0.0016, 18, 0.15
    vs = list(range(40, 141, 2))
    up = [a * v for v in vs]
    down = [b / v for v in vs]
    tot = [a * v + b / v + k for v in vs]
    vstar = math.sqrt(b / a)
    fig, ax = axes("السرعة، كم في الساعة", "دينار لكل كيلومتر")
    ax.plot(vs, tot, color=NAVY, lw=2.6)
    ax.plot(vs, up, color=GOLD, lw=2)
    ax.plot(vs, down, color=TEAL, lw=2)
    ax.axhline(k, color=GREY, ls=":", lw=1)
    ax.axvline(100, color=RED, lw=1.2, ls="--")
    ax.plot([vstar], [a * vstar + b / vstar + k], "o", color=NAVY, ms=7)
    ax.annotate(ar(f"أقل تكلفة عند {vstar:.0f} كم/ساعة"), (vstar, a * vstar + b / vstar + k), xytext=(-10, 16),
                textcoords="offset points", ha="right", fontsize=10)
    ax.annotate(ar("الحد القانوني 100"), (100, 0.05), xytext=(-4, 0), textcoords="offset points", ha="right",
                fontsize=10, color=RED)
    label_end(ax, vs[-1], tot[-1], "المجموع", NAVY)
    label_end(ax, vs[-1], up[-1], "الوقود والإهلاك: يزيد مع السرعة", "#9a7417")
    label_end(ax, vs[-1], down[-1], "أجر السائق والشاحنة: يقل مع السرعة", TEAL)
    label_end(ax, vs[-1], k, "ثابت", GREY)
    ax.set_xlim(40, 200)
    ax.set_ylim(0, 0.65)
    return fig


def opt_2():
    """The bottom of the cost curve is flat: missing the optimum by 20% costs about 2% more."""
    rs = [r / 100 for r in range(40, 251)]
    extra = [((r + 1 / r) / 2 - 1) * 100 for r in rs]
    fig, ax = axes("القيمة المختارة مقسومة على القيمة المثلى", "زيادة التكلفة المتغيرة")
    ax.plot(rs, extra, color=NAVY, lw=2.4)
    for r in (0.8, 1.2, 1.5, 2.0):
        e = ((r + 1 / r) / 2 - 1) * 100
        ax.plot([r], [e], "o", color=GOLD, ms=6)
        ax.annotate(f"{e:.1f}%", (r, e), xytext=(6, 4), textcoords="offset points", fontsize=10)
    ax.axvspan(0.8, 1.2, color=LIGHT)
    ax.annotate(ar("بين 80% و120% من القيمة المثلى: أقل من 2.5%"), (1.0, 40), ha="center", fontsize=10)
    ax.yaxis.set_major_formatter(FuncFormatter(pct))
    ax.set_xlim(0.4, 2.5)
    ax.set_ylim(0, 60)
    return fig


FIGURES = {
    "ch01": [ch01_1, ch01_2, ch01_3, ch01_4],
    "ch02": [ch02_1, ch02_2, ch02_3, ch02_4],
    "ch03": [ch03_1, ch03_2, ch03_3, ch03_4],
    "ch04": [ch04_1, ch04_2, ch04_3, ch04_4],
    "ch05": [ch05_1, ch05_2, ch05_3, ch05_4],
    "ch06": [ch06_1, ch06_2, opt_1, opt_2],
    "ch07": [ch07_1, ch07_2, ch07_3, ch07_4],
    "ch08": [ch08_1, ch08_2, ch08_3, ch08_4],
    "ch09": [ch09_1, ch09_2, ch09_3, ch09_4],
    "ch10": [ch10_1, ch10_2, ch10_3, ch10_4],
    "ch11": [ch11_1, ch11_2, ch11_3, ch11_4],
    "ch12": [ch12_1, ch12_2, ch12_3, ch12_4],
    "ch13": [ch13_1, ch13_2, ch13_3, ch13_4],
    "ch14": [ch14_1, ch14_2, ch14_3, ch14_4],
}


def main():
    chapters = sys.argv[1:] or list(FIGURES)
    OUT.mkdir(parents=True, exist_ok=True)
    with PdfPages(OUT / "preview.pdf") as book:
        for ch in chapters:
            for k, make in enumerate(FIGURES[ch], start=1):
                fig = make()
                fig.tight_layout()
                for ext in ("pdf", "svg"):
                    fig.savefig(OUT / f"{ch}-{k}.{ext}", bbox_inches="tight", pad_inches=0.04)
                book.savefig(fig)
                plt.close(fig)
                print(f"{ch}-{k}: {make.__doc__.strip().splitlines()[0]}")


if __name__ == "__main__":
    main()
