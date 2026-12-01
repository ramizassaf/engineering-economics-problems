"""Independent check of answers: recompute with numpy_financial, not with the bank's own calc lines.

Each check names an item, the variable in its computed environment, and an
formula written separately from the bank.

Separate code is not the same as an independent model. Many checks use a library
(numpy_financial, scipy) or sum the cash flows one by one, but some restate the
same closed-form relation as the solution (for example a break-even equation).
Those catch arithmetic, rounding and template errors, not a wrong choice of
model; the model itself needs a human reader. Run for the fixed numbers and for
random draws."""
import math
import random
import sys
from pathlib import Path

import numpy as np
from scipy.stats import norm
import numpy_financial as npf
from datetime import date
from scipy.optimize import brentq
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ee.engine import compute, draw  # noqa: E402

fv = lambda i, n, p: npf.fv(i, n, 0, -p)
pv = lambda i, n, f: npf.pv(i, n, 0, -f)

CHECKS = {
    "c01-ex-simple-compound": {"B3": lambda v: fv(v["i"], 3, v["P"]), "S": lambda v: v["P"] * (1 + 3 * v["i"])},
    "c01-ex-fp-saving": {"F": lambda v: fv(v["i"], v["n"], v["P"])},
    "c01-ex-pf-target": {"P": lambda v: pv(v["i"], v["n"], v["F"])},
    "c01-ex-pf-line": {"P": lambda v: pv(v["i"], v["n"], v["F"])},
    "c01-ex-cfd-two-deposits": {"F": lambda v: fv(v["i"], v["n"], v["A"]) + fv(v["i"], v["n"] - v["t"], v["B"])},
    "c01-ex-pv-several": {"P": lambda v: npf.npv(v["i"], [0, v["A"], 0, v["B"], 0, v["C"]])},
    "c01-ex-loan-second": {"x": lambda v: pv(v["i"], v["n"] - v["t"], v["R"]) - fv(v["i"], v["t"], v["L"])},
    "c01-ex-equiv-table": {"P2": lambda v: npf.npv(v["i"], [v["a0"], v["a1"], v["a2"], 0, 0, v["a5"], v["a6"]]) * (1 + v["i"]) ** 2,
                           "P5": lambda v: npf.npv(v["i"], [v["a0"], v["a1"], v["a2"], 0, 0, v["a5"], v["a6"]]) * (1 + v["i"]) ** 5},
    "c01-ex-two-payments": {"X": lambda v: solve_linear(lambda X: pv(v["i"], v["t1"], X / 2) + pv(v["i"], v["t2"], X) - v["L"])},
    "c01-ex-find-i": {"i": lambda v: npf.rate(v["n"], 0, -v["P"], v["F"])},
    "c01-ex-double": {"n": lambda v: npf.nper(v["i"], 0, -1, 2)},
    "c01-ex-find-n": {"n": lambda v: npf.nper(v["i"], 0, -v["P"], v["F"])},
    "c01-b-02": {"F": lambda v: fv(v["i"], v["n"], v["P"])},
    "c01-b-13": {"B3": lambda v: v["P"] * (1 + v["i1"]) ** 2 * (1 + v["i2"])},
    "c01-c-04": {"r": lambda v: npf.rate(v["n"], 0, -v["P"], v["S"])},
    "c01-c-16": {"PV": lambda v: pv(v["i"], v["n"], v["F"])},
    "c01-d-03": {"X": lambda v: fv(v["i"], 4, fv(v["i"], 1, v["L"]) - v["a"])},
    "c01-d-04": {"X": lambda v: solve_linear(lambda X: pv(v["i"], v["a"], X / 2) + pv(v["i"], v["b"], X) - v["L"])},
    "c01-d-05": {"X": lambda v: solve_linear(lambda X: pv(v["i"], 3, X / 2) + pv(v["i"], 6, X) + pv(v["i"], 9, X / 2) - v["L"])},
    "c01-d-07": {"X": lambda v: solve_linear(lambda X: fv(v["i"], v["n"], v["A"]) + fv(v["i"], v["n"] - v["t"], X) - v["F"])},
    "c01-d-08": {"P3": lambda v: npf.npv(v["i"], [v["c0"], v["c1"], v["c2"], 0, 0, v["c5"], v["c6"], v["c7"], 0, v["c9"]]) * (1 + v["i"]) ** 3},
    "c01-d-14": {"Y": lambda v: solve_linear(lambda Y: pv(v["i"], v["a"], v["x"]) + pv(v["i"], v["b"], Y) - v["L"])},
    "c01-d-17": {"X": lambda v: solve_linear(lambda X: pv(v["i"], v["a"], X) + pv(v["i"], v["b"], X) - (v["P"] - v["D0"]))},
    "c01-d-19": {"X": lambda v: solve_linear(lambda X: npf.npv(v["i"], [0, 0, X, 0, X, 0, X]) - v["L"])},
    "c01-d-20": {"X": lambda v: solve_linear(lambda X: fv(v["i"], 8, X) + fv(v["i"], 6, X) + fv(v["i"], 4, X) - v["F"])},
    "c01-d-21": {"N": lambda v: npf.npv(v["i"], [-v["C"], v["R1"], v["R2"], v["R3"]])},
    "c01-d-25": {"F": lambda v: fv(v["i"], 6, v["P"]) + fv(v["i"], 4, v["a"]) - fv(v["i"], 1, v["b"])},
    "c01-e-01": {"i": lambda v: npf.rate(v["n"], 0, -v["P"], v["F"])},
    "c01-e-02": {"n": lambda v: npf.nper(v["i"], 0, -1, 3)},
    "c01-e-07": {"n": lambda v: npf.nper(v["i"], 0, -v["P"], v["F"])},
    "c01-f-05": {"P": lambda v: npf.npv(v["i"], [v["c0"], v["c1"], v["c2"], v["c3"], v["c4"], v["c5"]])},
    "c01-f-08": {"X": lambda v: solve_linear(lambda X: pv(v["i"], v["a"], X / 2) + pv(v["i"], v["b"], X) - v["L"])},
    "c01-h-01": {"B4": lambda v: sum(fv(0.05, k, 4000) for k in (1, 2, 3, 4)),
                 "Y": lambda v: solve_linear(lambda Y: pv(0.08, 1, Y / 2) + pv(0.08, 3, Y) - sum(fv(0.05, k, 4000) for k in (1, 2, 3, 4)))},
    "c01-h-02": {"r": lambda v: npf.rate(3, 0, -60000, 75000)},
    "c01-h-03": {"F10": lambda v: fv(0.07, 6, fv(0.05, 4, 20000))},
    # ---------------------------------------------------------------- chapter 2
    "c02-ex-ap-loan": {"A": lambda v: npf.pmt(v["i"], v["n"], -v["P"])},
    "c02-ex-amort": {"I3": lambda v: npf.ipmt(v["i"], 3, 5, -v["P"]), "Q4": lambda v: npf.ppmt(v["i"], 4, 5, -v["P"])},
    "c02-ex-pa-car": {"P": lambda v: npf.pv(v["i"], v["n"], -v["A"])},
    "c02-ex-fa-saving": {"F": lambda v: npf.fv(v["i"], v["n"], -v["A"], 0)},
    "c02-ex-af-retire": {"A": lambda v: npf.pmt(v["i"], v["n"], 0, -v["F"])},
    "c02-ex-deferred-pv": {"P0": lambda v: npf.npv(v["i"], [0] * v["s"] + [v["A"]] * (v["e"] - v["s"] + 1))},
    "c02-ex-machine-salvage": {"N": lambda v: -v["C"] + npf.pv(v["i"], v["n"], -v["S"], -v["R"])},
    "c02-ex-annuity-due": {"P": lambda v: npf.pv(v["i"], v["n"], -v["A"], 0, "begin")},
    "c02-ex-find-n": {"n": lambda v: npf.nper(v["i"], -v["A"], v["P"])},
    "c02-ex-gradient": {"P": lambda v: npf.npv(v["i"], [0] + [v["A1"] + v["G"] * (t - 1) for t in range(1, v["n"] + 1)])},
    "c02-ex-gradient-shift": {"P0": lambda v: npf.npv(v["i"], [0] * v["s"] + [v["A1"] + v["G"] * k for k in range(v["n"])])},
    "c02-ex-geometric": {"P": lambda v: npf.npv(v["i"], [0] + [v["A1"] * (1 + v["g"]) ** (t - 1) for t in range(1, v["n"] + 1)])},
    "c02-ex-irregular": {"P": lambda v: npf.npv(v["i"], [v["c0"], v["c1"], v["c2"], v["c3"], v["c4"], v["c5"]])},
    "c02-b-13": {"B": lambda v: npf.pv(v["i"], v["n"] - v["k"], -npf.pmt(v["i"], v["n"], -v["P"]))},
    "c02-b-18": {"RATEX": lambda v: npf.rate(v["n"], -v["A1"], v["P"], 0)},
    "c02-c-06": {"n": lambda v: npf.nper(v["i"], -v["A"], 0, v["F"])},
    "c02-c-10": {"r": lambda v: npf.rate(v["n"], -v["A"], 0, v["F"])},
    "c02-c-12": {"A": lambda v: npf.pmt(v["i"], v["n"], v["P"], -v["F"])},
    "c02-d-05": {"P": lambda v: npf.npv(v["i"], [0] + [v["A"]] * v["k"] + [v["B"]] * (v["n"] - v["k"]))},
    "c02-d-07": {"A": lambda v: npf.pmt(v["i"], v["n"], -npf.fv(v["i"], v["g"], 0, -v["P"]))},
    "c02-d-14": {"W": lambda v: npf.pmt(v["i"], v["n"], -npf.fv(v["i"], v["k"], 0, -npf.fv(v["i"], v["n"], -v["A"], 0)))},
    "c02-d-16": {"Bk": lambda v: last_payment(v["P"], v["A"], v["i"])},
    "c02-e-07": {"G": lambda v: solve_linear(lambda G: npf.npv(v["i"], [0] + [v["A1"] + G * (t - 1) for t in range(1, v["n"] + 1)]) - v["P"])},
    "c02-e-13": {"P": lambda v: npf.npv(v["i"], [-v["C"]] + [v["A1"] - v["G"] * (t - 1) for t in range(1, v["n"] + 1)])},
    "c02-f-08": {"A1": lambda v: solve_linear(lambda a: npf.npv(v["i"], [0] + [a * (1 + v["g"]) ** (t - 1) for t in range(1, v["n"] + 1)]) - v["P"])},
    "c02-g-07": {"r": lambda v: npf.irr([-v["C"]] + [v["A"]] * v["n"])},
    "c02-i-01": {"A1": lambda v: npf.pmt(0.08, 5, -30000, 10000)},
    "c02-i-02": {"N": lambda v: npf.npv(0.09, [-95000] + [14000 * (1.05 * 0.993) ** (t - 1) - (1500 + 100 * (t - 1)) for t in range(1, 21)])},
    "c02-i-03": {"W": lambda v: npf.pmt(0.06, 20, -npf.fv(0.06, 25, 0, -npf.npv(0.06, [0] + [1200 * 1.03 ** (t - 1) for t in range(1, 26)])))},
    # ---------------------------------------------------------------- chapter 3
    "c03-ex-monthly-payment": {"A": lambda v: npf.pmt(v["r"] / 12, 12 * v["y"], -v["P"])},
    "c03-ex-monthly-deposit": {"A": lambda v: npf.pmt((1 + v["ia"]) ** (1 / 12) - 1, 12 * v["y"], 0, -v["F"])},
    "c03-ex-pw-project": {"PW": lambda v: npf.npv(v["i"], [-v["C"]] + [v["R"]] * (v["n"] - 1) + [v["R"] + v["S"]])},
    "c03-ex-pw-cost": {"PW": lambda v: -npf.npv(v["i"], [-v["C"], -v["O"], -v["O"], -v["O"], -v["O"] - v["H"], -v["O"], -v["O"], -v["O"], -v["O"] + v["S"]])},
    "c03-ex-lcm": {"Pa": lambda v: -npf.npv(v["i"], lcm_flows(v["Ca"], v["Oa"], v["Sa"], 3, 12)),
                   "AWa": lambda v: -npf.pmt(v["i"], 12, -npf.npv(v["i"], lcm_flows(v["Ca"], v["Oa"], v["Sa"], 3, 12)))},
    "c03-ex-aw-project": {"AW": lambda v: npf.pmt(v["i"], v["n"], -npf.npv(v["i"], [-v["C"]] + [v["R"]] * (v["n"] - 1) + [v["R"] + v["S"]]))},
    "c03-ex-capital-recovery": {"CR2": lambda v: npf.pmt(v["i"], v["n"], -v["P"], v["S"])},
    "c03-ex-aw-irregular": {"AW": lambda v: npf.pmt(v["i"], 5, -npf.npv(v["i"], [-v["c0"], v["c1"], v["c2"], v["c3"], v["c4"], v["c5"]]))},
    "c03-ex-capcost-periodic": {"CC": lambda v: v["C"] + (v["M"] + npf.pmt(v["i"], v["k"], 0, -v["R"])) / v["i"]},
    "c03-ex-payback": {"nd": lambda v: npf.nper(v["i"], v["R"], -v["C"])},
    "c03-ex-breakeven": {"R": lambda v: npf.pmt(v["i"], v["n"], -v["C"], v["S"])},
    "c03-ex-monthly-project": {"PW": lambda v: npf.npv((1 + v["ia"]) ** (1 / 12) - 1, [-v["C"]] + [v["rent"]] * 119 + [v["rent"] + v["S"]])},
    "c03-b-10": {"B": lambda v: npf.fv(v["r"] / 12, 12 * v["k"], npf.pmt(v["r"] / 12, 12 * v["y"], -v["P"]), -v["P"])},
    "c03-b-11": {"im": lambda v: npf.rate(12 * v["y"], -v["A"], v["P"], 0)},
    "c03-c-04": {"PW": lambda v: npf.npv(v["i"], [-v["C"]] + [v["A1"] + v["G"] * (t - 1) for t in range(1, v["n"] + 1)])},
    "c03-c-10": {"PW": lambda v: npf.npv(v["i"], [-v["C"]] + [0] * v["d"] + [v["R"]] * v["n"])},
    "c03-d-05": {"R": lambda v: solve_linear(lambda X: npf.pv(v["i"], 8, -X, 0, "begin") - (v["C"] + npf.pv(v["i"], 8, -v["O"])))},
    "c03-e-03": {"Pb": lambda v: -npf.npv(v["i"], lcm_flows(v["Cb"], v["Ob"], v["Sb"], 6, 24))},
    "c03-f-04": {"AW": lambda v: npf.pmt(v["i"], v["n"], -npf.npv(v["i"], [v["C"]] + [v["O1"] + v["G"] * (t - 1) for t in range(1, v["n"] + 1)]))},
    "c03-f-08": {"AW": lambda v: npf.pmt(v["i"], 8, -npf.npv(v["i"], [v["C"]] + [v["O"]] * 3 + [v["O"] + v["H"]] + [v["O"]] * 3 + [v["O"] - v["S"]]))},
    "c03-g-08": {"CC": lambda v: v["C"] + npf.npv(v["i"], [0] + [v["M1"]] * 10) + v["M2"] / v["i"] / (1 + v["i"]) ** 10},
    "c03-h-05": {"x": lambda v: solve_linear(lambda x: npf.pmt(v["i"], v["n"], -v["Fa"]) + v["va"] * x - npf.pmt(v["i"], v["n"], -v["Fb"]) - v["vb"] * x)},
    "c03-i-08": {"r": lambda v: rate_(v["n"], v["Oa"] - v["Ob"], v["Cb"] - v["Ca"])},
    "c03-k-02": {"kmx": lambda v: solve_linear(lambda x: npf.pmt(0.10, 8, -140000, 20000) + 0.42 * x - npf.pmt(0.10, 10, -220000, 30000) - 4000 - 0.144 * x)},
    # ---------------------------------------------------------------- chapter 4
    "c04-ex-irr-trial": {"r": lambda v: npf.irr([-v["C"]] + [v["R"]] * 5 + [v["R"] + v["S"]])},
    "c04-ex-irr-annuity": {"r": lambda v: npf.irr([-v["C"]] + [v["R"]] * v["n"])},
    "c04-ex-irr-decision": {"r": lambda v: npf.irr([-v["C"]] + [v["R"]] * 7 + [v["R"] + v["S"]])},
    "c04-ex-irr-gradient": {"r": lambda v: npf.irr([-v["C"]] + [v["A1"] + v["G"] * k for k in range(5)])},
    "c04-ex-incremental-two": {"rdd": lambda v: npf.rate(8, v["dR"], -v["dC"], 0)},
    "c04-ex-incremental-three": {"r32": lambda v: npf.irr([-15000] + [3000] * 8)},
    "c04-ex-sign-test": {"r": lambda v: npf.irr([-20000, 8000, 9000, 10000, -4000])},
    "c04-ex-mirr": {"M": lambda v: npf.mirr([-v["c0"], v["c1"], v["c2"], v["c3"], v["c4"], v["c5"]], v["rr"], v["rr"])},
    "c04-ex-mirr-multiple": {"M": lambda v: npf.mirr([-1000, 2300, -1320], v["i"], v["i"])},
    "c04-ex-irr-monthly": {"im": lambda v: npf.rate(v["N"], v["A"], -v["P"], 0)},
    "c04-ex-loan-fees": {"re": lambda v: npf.rate(v["n"], npf.pmt(v["r"], v["n"], -v["L"]), -v["L"] * (1 - v["f"]), 0)},
    "c04-b-07": {"r": lambda v: npf.irr([-v["C"]] + [v["A1"] * (1 + v["g"]) ** k for k in range(8)])},
    "c04-b-10": {"r": lambda v: npf.rate(10, v["A"], -v["P"], 1000)},
    "c04-b-12": {"r": lambda v: npf.irr([-v["C"], 0, 0] + [v["R"]] * 6)},
    "c04-d-04": {"rd": lambda v: npf.irr([-v["dC"]] + [v["dO"]] * 5 + [v["dO"] + v["dS"]])},
    "c04-d-13": {"rd": lambda v: npf.irr([-(v["C"] - v["L"])] + [v["L"]] * 4 + [v["S"]])},
    "c04-f-06": {"M": lambda v: npf.mirr([-30000, 18000, -10000, 20000, 12000], v["fr"], v["rr"])},
    "c04-f-07": {"r": lambda v: npf.irr([-50000, 20000, 20000, 20000, 20000, -15000])},
    "c04-h-06": {"r": lambda v: brentq(lambda r: sum(x / (1 + r) ** ((d - date(2026, 1, 1)).days / 365) for x, d in [(-10000, date(2026, 1, 1)), (2750, date(2026, 3, 1)), (4250, date(2026, 10, 30)), (3250, date(2027, 2, 15)), (2750, date(2027, 4, 1))]), -0.5, 2)},
    "c04-j-01": {"rd": lambda v: npf.irr([-80000, 2000, 7000, 12000, 17000] + [22000] * 6),
                 "MB": lambda v: npf.mirr([-200000, 30000, 35000, 40000, 45000] + [50000] * 6, 0.12, 0.12)},
    "c04-j-02": {"im2": lambda v: npf.rate(36, npf.pmt(0.085 / 12, 36, -4500), -4410, 0)},
    # ---------------------------------------------------------------- chapter 5
    "c05-ex-ddb-switch": {"D3": lambda v: ddb_sched(v["B"], v["S"], 6)[2], "b6": lambda v: v["B"] - sum(ddb_sched(v["B"], v["S"], 6))},
    "c05-ex-syd": {"D2": lambda v: syd_sched(v["B"], v["S"], 5)[1]},
    "c05-ex-compare-pv": {"TD": lambda v: v["t"] * npf.npv(v["i"], [0] + ddb_sched(v["B"], 0, 5)),
                          "TY": lambda v: v["t"] * npf.npv(v["i"], [0] + syd_sched(v["B"], 0, 5))},
    "c05-ex-tax-basic": {"CF": lambda v: (v["R"] - v["O"]) * (1 - v["t"]) + v["t"] * v["B"] / 5},
    "c05-ex-tax-shield": {"P": lambda v: npf.pv(v["i"], v["n"], -v["t"] * v["B"] / v["n"])},
    "c05-ex-disposal-gain": {"net": lambda v: v["M"] - v["t"] * (v["M"] - (v["B"] - v["k"] * v["B"] / v["n"]))},
    "c05-c-07": {"D4": lambda v: ddb_sched(v["B"], 0, 5)[3]},
    "c05-c-09": {"dd": lambda v: npf.npv(v["i"], [0] + ddb_sched(v["B"], 0, 5))},
    "c05-e-02": {"half": lambda v: npf.npv(v["i"], [0, v["B"] / v["n"] / 2] + [v["B"] / v["n"]] * (v["n"] - 1) + [v["B"] / v["n"] / 2])},
    "c05-j-01": {"Pdd": lambda v: 0.15 * npf.npv(0.10, [0] + ddb_sched(165000, 0, 6))},
    # ---------------------------------------------------------------- chapter 6
    "c06-ex-breakeven": {"Q": lambda v: solve_linear(lambda q: v["p"] * q - v["F"] - v["v"] * q)},
    "c06-ex-target-profit": {"Q": lambda v: solve_linear(lambda q: (v["p"] - v["v"]) * q - v["F"] - v["T"])},
    "c06-ex-high-low": {"F": lambda v: np.polyfit([v["h1"], v["h2"]], [v["c1"], v["c2"]], 1)[1]},
    "c06-ex-two-processes": {"x": lambda v: solve_linear(lambda q: v["F1"] + v["v1"] * q - v["F2"] - v["v2"] * q)},
    "c06-ex-lcc": {"Pb": lambda v: v["Cb"] - npf.pv(v["i"], 10, v["Eb"] + v["M"])},
    "c06-ex-unit-lcc": {"u": lambda v: (npf.pmt(v["i"], v["n"], -v["C"]) + v["O"]) / v["U"]},
    "c06-c-12": {"Q": lambda v: v["F"] / (v["s"] * (v["pa"] - v["va"]) + (1 - v["s"]) * (v["pb"] - v["vb"]))},
    "c06-h-06": {"x": lambda v: solve_linear(lambda k: v["Cd"] - npf.pv(v["i"], 10, v["Fd"] * k) - v["Ce"] + npf.pv(v["i"], 10, v["Fe"] * k + v["M"]))},
    "c06-k-03": {"Pb": lambda v: 32000 - npf.pv(0.10, 8, 450 + 600) - 4000 / 1.1 ** 8},
    # ch08: project cash flows, rebuilt year by year from an income statement
    "c08-ex-operating": {"CF": lambda v: inc_cf(v["R"], v["O"], v["C"] / 5, v["t"])},
    "c08-ex-simple": {"PW": lambda v: npf.npv(v["i"], proj(v["C"], 0, v["R"], v["O"], 0, v["t"], [v["C"] / 3] * 3))},
    "c08-ex-salvage": {"PW": lambda v: npf.npv(v["i"], proj(v["C"], 0, v["R"], v["O"], v["M"], v["t"], [v["C"] / 3] * 3))},
    "c08-ex-working-capital": {"PW": lambda v: npf.npv(v["i"], proj(v["C"], v["W"], v["R"], v["O"], v["M"], v["t"], [v["C"] / 3] * 3))},
    "c08-ex-full": {"PW": lambda v: npf.npv(v["i"], proj(v["C"], v["W"], v["R"], v["O"], v["M"], v["t"], [v["C"] / 5] * 5)),
                    "r": lambda v: npf.irr(proj(v["C"], v["W"], v["R"], v["O"], v["M"], v["t"], [v["C"] / 5] * 5))},
    "c08-ex-ddb": {"P_dd": lambda v: npf.npv(v["i"], proj(v["C"], 0, v["R"], v["O"], 0, v["t"], ddb_sched(v["C"], 0, 5)))},
    "c08-ex-loan": {"PWe": lambda v: npf.npv(v["i"], equity(v["C"], v["L"], v["r"], v["R"], v["O"], v["t"], 3))},
    "c08-ex-cost-saving": {"PW": lambda v: npf.npv(v["i"], proj(v["C"], 0, v["Sv"], 0, 0, v["t"], [v["C"] / v["n"]] * int(v["n"])))},
    "c08-ex-two-machines": {"Aa": lambda v: npf.pmt(v["i"], 4, npf.npv(v["i"], proj(v["Ca"], 0, 0, v["Oa"], 0, v["t"], [v["Ca"] / 4] * 4))),
                            "Ab": lambda v: npf.pmt(v["i"], 6, npf.npv(v["i"], proj(v["Cb"], 0, 0, v["Ob"], 0, v["t"], [v["Cb"] / 6] * 6)))},
    "c08-ex-irr-tax": {"ra": lambda v: npf.irr(proj(v["C"], 0, v["R"], 0, 0, v["t"], [v["C"] / v["n"]] * int(v["n"])))},
    "c08-ex-breakeven": {"R": lambda v: solve_linear(lambda R: npf.npv(v["i"], proj(v["C"], 0, R, v["O"], 0, v["t"], [v["C"] / v["n"]] * int(v["n"]))))},
    "c08-ex-sensitivity": {"xR": lambda v: brentq(lambda x: npf.npv(v["i"], proj(v["C"], v["W"], v["R"] * (1 + x), v["O"], v["M"], v["t"], [v["C"] / 5] * 5)), -5, 5),
                           "xC": lambda v: brentq(lambda x: npf.npv(v["i"], proj(v["C"] * (1 + x), v["W"], v["R"], v["O"], v["M"], v["t"], [v["C"] * (1 + x) / 5] * 5)), -5, 500)},
    "c08-ex-scenarios": {"Pp": lambda v: npf.npv(v["i"], proj(v["C"], v["W"], 0.85 * v["R"], 1.1 * v["O"], 0.5 * v["M"], v["t"], [v["C"] / 5] * 5))},
    "c08-d-17": {"xO": lambda v: brentq(lambda x: npf.npv(v["i"], proj(v["C"], 0, v["R"], v["O"] * (1 + x), 0, v["t"], [v["C"] / v["n"]] * int(v["n"]))), -50, 50)},
    "c08-d-19": {"r": lambda v: npf.irr(proj(v["C"], 0, v["R"], v["O"], 0, v["t"], [v["C"] / v["n"]] * int(v["n"])))},
    "c08-b-05": {"Dx": lambda v: v["D"]},
    "c08-b-12": {"CF": lambda v: inc_cf(v["R"], v["O"], v["D"], v["t"])},
    "c08-c-03": {"NS": lambda v: v["M"] - v["t"] * (v["M"] - (v["C"] - v["k"] * v["C"] / v["N"]))},
    "c08-c-04": {"NS": lambda v: v["M"] - v["t"] * (v["M"] - (v["C"] - sum(ddb_plain(v["C"], v["n"])[:int(v["k"])])))},
    "c08-c-13": {"M": lambda v: solve_linear(lambda M: M - v["t"] * (M - v["B"]) - v["X"])},
    "c08-d-04": {"PW": lambda v: npf.npv(v["i"], proj(v["C"], v["W"], v["R"], v["O"], v["M"], v["t"], [v["C"] / 5] * 5)),
                 "r": lambda v: npf.irr(proj(v["C"], v["W"], v["R"], v["O"], v["M"], v["t"], [v["C"] / 5] * 5))},
    "c08-d-06": {"PW": lambda v: npf.npv(v["i"], [-v["C"]] + [inc_cf(v["R"] * (1 + v["g"]) ** k, v["O"] * (1 + v["h"]) ** k, v["C"] / 4, v["t"]) for k in range(4)])},
    "c08-d-07": {"PW": lambda v: npf.npv(v["i"], proj(v["C"], 0, v["R"], v["O"], 0, v["t"], ddb_sched(v["C"], 0, 4)))},
    "c08-d-09": {"P": lambda v: npf.npv(v["i"], [0] + [v["t"] * d for d in syd_sched(v["C"], 0, 5)])},
    "c08-d-10": {"PW": lambda v: npf.npv(v["i"], proj(v["C"], 0, v["R"], v["O"], v["M"], v["t"], [(v["C"] - v["S"]) / 5] * 5))},
    "c08-d-11": {"PW": lambda v: npf.npv(v["i"], proj(v["C"], 0, v["R"], v["O"], v["M"], v["t"], [v["C"] / v["N"]] * 4))},
    "c08-d-13": {"p": lambda v: solve_linear(lambda p: npf.npv(v["i"], proj(v["C"], 0, v["Q"] * p, v["Q"] * v["v"] + v["F"], 0, v["t"], [v["C"] / v["n"]] * int(v["n"]))))},
    "c08-d-14": {"C": lambda v: solve_linear(lambda C: npf.npv(v["i"], proj(C, 0, v["R"], v["O"], 0, v["t"], [C / v["n"]] * int(v["n"]))))},
    "c08-e-02": {"I2": lambda v: -npf.ipmt(v["r"], 2, 3, v["L"]), "I3": lambda v: -npf.ipmt(v["r"], 3, 3, v["L"])},
    "c08-e-05": {"P": lambda v: npf.npv(v["i"], [v["L"]] + [npf.pmt(v["r"], 3, v["L"]) - v["t"] * npf.ipmt(v["r"], k, 3, v["L"]) for k in (1, 2, 3)])},
    "c08-e-06": {"PWe": lambda v: npf.npv(v["i"], equity_bullet(v["C"], v["L"], v["r"], v["R"], v["O"], v["t"], 3))},
    "c08-e-07": {"k": lambda v: npf.irr([-v["L"] * (1 - v["fee"])] + [v["L"] * v["r"] * (1 - v["t"])] * 4 + [v["L"] * v["r"] * (1 - v["t"]) + v["L"]])},
    "c08-e-08": {"I": lambda v: sum(v["L"] * (1 - k / v["n"]) * v["r"] for k in range(int(v["n"])))},
    "c08-e-09": {"re": lambda v: npf.irr([-(v["C"] - v["L"])] + [v["CF"] - v["L"] * v["r"] * (1 - v["t"])] * 4 + [v["CF"] - v["L"] * v["r"] * (1 - v["t"]) - v["L"]])},
    "c08-f-03": {"Sv": lambda v: solve_linear(lambda s: npf.npv(v["i"], proj(v["C"], 0, s, 0, 0, v["t"], [v["C"] / v["n"]] * int(v["n"]))))},
    "c08-f-08": {"Ao": lambda v: npf.pmt(v["i"], v["n"], npf.npv(v["i"], [-(v["M"] - v["t"] * (v["M"] - v["B"]))] + [-v["Oo"] * (1 - v["t"]) + v["t"] * v["B"] / v["n"]] * int(v["n"]))),
                 "An": lambda v: npf.pmt(v["i"], v["n"], npf.npv(v["i"], proj(v["C"], 0, 0, v["Onw"], 0, v["t"], [v["C"] / v["n"]] * int(v["n"]))))},
    "c08-f-10": {"r": lambda v: npf.irr(proj(v["C"], 0, v["Sv"], 0, 0, v["t"], [v["C"] / v["n"]] * int(v["n"])))},
    "c08-f-12": {"C": lambda v: solve_linear(lambda C: npf.npv(v["i"], proj(C, 0, v["Sv"], 0, 0, v["t"], [C / v["n"]] * int(v["n"]))))},
    "c08-g-04": {"R": lambda v: solve_linear(lambda R: npf.npv(v["i"], proj(v["C"], v["W"], R, v["O"], v["M"], v["t"], [v["C"] / 5] * 5)))},
    "c08-i-01": {"PW": lambda v: npf.npv(0.11, proj(96000, 8000, 75000, 32000, 10000, 0.15, [19200] * 5)),
                 "r": lambda v: npf.irr(proj(96000, 8000, 75000, 32000, 10000, 0.15, [19200] * 5)),
                 "Rb": lambda v: solve_linear(lambda R: npf.npv(0.11, proj(96000, 8000, R, 32000, 10000, 0.15, [19200] * 5)))},
    "c08-i-02": {"Cmax": lambda v: solve_linear(lambda C: npf.pmt(0.10, 5, npf.npv(0.10, proj(C, 0, 0, 14000, 0, 0.2, [C / 5] * 5)))
                 - npf.pmt(0.10, 5, npf.npv(0.10, [-(9000 + 0.2 * 3000)] + [-28000 * 0.8 + 0.2 * 2400] * 5)))},
    "c08-i-03": {"PWe": lambda v: npf.npv(0.10, [-15000] + [11000 * 1.04 ** k * 0.8 + 0.2 * 45000 / 8 - (npf.pmt(0.06, 4, -30000) + 0.2 * npf.ipmt(0.06, k + 1, 4, 30000) if k < 4 else 0) for k in range(8)])},

    # ch09: inflation and exchange rates, rebuilt from actual-dinar flows
    "c09-ex-index": {"fa": lambda v: npf.rate(3, 0, -100, v["I3"])},
    "c09-ex-purchasing": {"R": lambda v: pv(v["f"], v["n"], v["F"])},
    "c09-ex-market-rate": {"im": lambda v: npf.rate(1, 0, -1, (1 + v["ir"]) * (1 + v["f"]))},
    "c09-ex-two-ways": {"P1": lambda v: npf.npv(v["im"], [-v["C"]] + [v["R"] * (1 + v["f"]) ** k for k in range(1, 5)])},
    "c09-ex-fixed-contract": {"P": lambda v: npf.npv(v["ir"], [0] + [v["A"] / (1 + v["f"]) ** k for k in range(1, int(v["n"]) + 1)])},
    "c09-ex-growing-cost": {"P1": lambda v: npf.npv(v["im"], [0] + [v["A1"] * (1 + v["f"]) ** (k - 1) for k in range(1, int(v["n"]) + 1)])},
    "c09-ex-differential": {"P": lambda v: npf.npv(v["im"], [-v["C"]] + [v["R"] * (1 + v["f"]) ** k - v["E"] * (1 + v["g"]) ** k for k in range(1, 6)])},
    "c09-ex-tax": {"P1": lambda v: npf.npv(v["im"], [-v["C"]] + [inc_cf(v["X"] * (1 + v["f"]) ** k, 0, v["C"] / v["n"], v["t"]) for k in range(1, int(v["n"]) + 1)])},
    "c09-ex-loan": {"rr": lambda v: npf.irr([-v["L"]] + [v["A"] / (1 + v["f"]) ** k for k in (1, 2, 3)])},
    "c09-ex-savings": {"R": lambda v: fv(v["r"], v["n"], v["P"]) / (1 + v["f"]) ** v["n"]},
    "c09-ex-exchange": {"P": lambda v: npf.npv(v["im"], [-v["C"]] + [v["U"] * v["e0"] * (1 + v["d"]) ** k - v["O"] for k in (1, 2, 3)])},
    "c09-ex-currency-rate": {"iu": lambda v: brentq(lambda x: (1 + x) * (1 + v["d"]) - (1 + v["idn"]), -0.5, 1.0)},
    "c09-b-02": {"fa": lambda v: npf.rate(v["n"], 0, -100, v["In"])},
    "c09-b-10": {"k": lambda v: npf.nper(v["f"], 0, -1, 2)},
    "c09-c-06": {"im": lambda v: npf.rate(v["n"], 0, -v["P"], v["X"] * (1 + v["f"]) ** v["n"])},
    "c09-c-11": {"A": lambda v: npf.pmt(v["im"], v["n"], 0, -v["X"] * (1 + v["f"]) ** v["n"])},
    "c09-c-12": {"A1": lambda v: solve_linear(lambda a: sum(a * (1 + v["f"]) ** (k - 1) * (1 + v["im"]) ** (v["n"] - k) for k in range(1, int(v["n"]) + 1)) - v["X"] * (1 + v["f"]) ** v["n"])},
    "c09-d-04": {"P": lambda v: npf.npv(v["im"], [0] + [v["A1"] * (1 + v["f"]) ** (k - 1) for k in range(1, int(v["n"]) + 1)])},
    "c09-d-05": {"PW": lambda v: npf.npv(v["im"], [-v["C"]] + [v["R"] - v["O"] * (1 + v["f"]) ** k for k in range(1, 5)])},
    "c09-d-09": {"rm": lambda v: npf.irr([-v["C"]] + [v["R"] * (1 + v["f"]) ** k for k in range(1, int(v["n"]) + 1)])},
    "c09-d-11": {"P1": lambda v: perpetuity_growing(v["A1"], v["f"], v["im"])},
    "c09-e-02": {"P1": lambda v: npf.npv(v["im"], [0] + [v["E1"] * (1 + v["g"]) ** (k - 1) for k in range(1, int(v["n"]) + 1)])},
    "c09-e-05": {"k": lambda v: brentq(lambda k: v["R"] * (1 + v["f"]) ** k - v["E"] * (1 + v["g"]) ** k, 0, 500)},
    "c09-e-11": {"g": lambda v: brentq(lambda g: npf.npv(v["im"], [-v["C"]] + [v["S1"] * (1 + g) ** (k - 1) for k in range(1, int(v["n"]) + 1)]), -0.5, 1.0)},
    "c09-f-02": {"PW": lambda v: npf.npv(v["im"], [-v["C"]] + [inc_cf(v["X"] * (1 + v["f"]) ** k, 0, v["C"] / 3, v["t"]) for k in (1, 2, 3)])},
    "c09-f-03": {"rr": lambda v: npf.irr([-v["C"]] + [inc_cf(v["X"] * (1 + v["f"]) ** k, 0, v["C"] / 3, v["t"]) / (1 + v["f"]) ** k for k in (1, 2, 3)])},
    "c09-f-06": {"G": lambda v: v["L"] - npf.pv(v["im"], v["n"], -npf.pmt(v["r"], v["n"], -v["L"]))},
    "c09-f-08": {"R": lambda v: (v["C"] * (1 + v["f"]) ** v["n"] - v["t"] * (v["C"] * (1 + v["f"]) ** v["n"] - v["C"])) / (1 + v["f"]) ** v["n"]},
    "c09-g-05": {"P1": lambda v: npf.npv(v["idn"], [-v["C"] * v["e0"]] + [v["U"] * v["e0"] * (1 + v["d"]) ** k for k in (1, 2, 3)])},
    "c09-g-09": {"k": lambda v: npf.irr([-1, (1 + v["ru"]) * (1 + v["d"])])},
    "c09-h-02": {"p6": lambda v: npf.npv(v["ir"] + 0.06 + v["ir"] * 0.06, [-v["C"]] + [inc_cf(v["X"] * 1.06 ** k, 0, v["C"] / v["n"], v["t"]) for k in range(1, int(v["n"]) + 1)])},
    "c09-j-01": {"PW": lambda v: npf.npv(1.07 * 1.06 - 1, [-120000] + [inc_cf(70000 * 1.06 ** k - 15000 * 1.1 ** k - 18000 * 1.05 ** k, 0, 24000, 0.15) for k in range(1, 6)]) + 20000 * 1.06 ** 5 * 0.85 / (1.07 * 1.06) ** 5},
    "c09-j-02": {"A1": lambda v: solve_linear(lambda a: sum(a * 1.05 ** (k - 1) * 1.08 ** (6 - k) for k in range(1, 7)) - 30000 * 1.05 ** 6)},
    "c09-j-03": {"Pi": lambda v: 90000 * 0.71 + npf.npv(0.12, [0] + [6000 * 1.08 ** k + 2000 * 0.71 * 1.02 ** k for k in range(1, 7)])},

    # ch10: replacement, rebuilt from cash flows with numpy_financial
    "c10-ex-outsider": {"Ad": lambda v: npf.pmt(v["i"], v["nd"], -v["M"], v["Sd"]) + v["Od"],
                        "Ac": lambda v: npf.pmt(v["i"], v["nc"], -v["C"], v["Sc"]) + v["Oc"]},
    "c10-ex-esl": {"m": lambda v: min(esl_aw(v["C"], [v["C"] * (v["a"] - v["b"] * k) for k in range(6)], v["O1"], v["G"], v["i"]))},
    "c10-ex-marginal": {"c3": lambda v: v["M0"] * (1 - v["d"]) ** 2 * (1 + v["i"]) - v["M0"] * (1 - v["d"]) ** 3 + v["Od"] + 2 * v["G"]},
    "c10-ex-study": {"Pb": lambda v: npf.npv(v["i"], [v["M"], v["Od"], v["Od"] + v["G"] - v["Sd2"] + v["C"], v["Oc"], v["Oc"], v["Oc"] - v["S3"]])},
    "c10-ex-tax": {"Ad": lambda v: -npf.pmt(v["i"], v["n"], npf.npv(v["i"], [v["M"] - v["t"] * (v["M"] - v["B"])] + [v["Od"] * (1 - v["t"]) - v["t"] * v["B"] / v["n"]] * int(v["n"])))},
    "c10-c-05": {"Ad": lambda v: npf.pmt(v["i"], v["n"], -v["M"]) - npf.pmt(v["i"], v["n"], npf.npv(v["i"], [0] + [v["Od"] + v["G"] * k for k in range(int(v["n"]))]))},
    "c10-c-09": {"Pd": lambda v: npf.npv(v["i"], [v["M"]] + [v["Od"]] * int(v["nd"]) + [0] * int(6 - v["nd"])) + (v["C"] + npf.pv(v["i"], 6 - v["nd"], -v["Oc"])) / (1 + v["i"]) ** v["nd"]},
    "c10-d-05": {"m": lambda v: min(esl_aw(v["C"], [0] * 8, v["O1"], v["G"], v["i"]))},
    "c10-d-07": {"t5": lambda v: esl_aw(v["C"], [v["C"] * (v["a"] - v["b"] * k) for k in range(5)], v["O1"], v["G"], v["i"])[4]},
    "c10-d-09": {"t4": lambda v: -npf.pmt(v["i"], 4, npf.npv(v["i"], [v["C"], v["O1"], v["O2"], v["O3"], v["O4"] - v["M4"]]))},
    "c10-e-07": {"Pw": lambda v: v["mc"] / (1 + v["i"]) + perpetuity_growing(v["Ac"], 0, v["i"], 6000) / (1 + v["i"])},
    "c10-f-02": {"Pb": lambda v: npf.npv(v["i"], [v["M"], v["Od"] - v["S1"] + v["C"], v["Oc"], v["Oc"], v["Oc"], v["Oc"] - v["S4"]])},
    "c10-f-06": {"n2": lambda v: v["R1"] * (1 - v["h"]) - v["O1"] - v["G"] + v["M0"] * (1 - v["d"]) ** 2 - v["M0"] * (1 - v["d"]) * (1 + v["i"])},
    "c10-g-05": {"P": lambda v: npf.npv(v["i"], [-(v["C"] - (v["M"] - v["t"] * (v["M"] - v["B"])))] + [inc_cf(v["Od"] - v["Oc"], 0, (v["C"] - v["B"]) / v["n"], v["t"])] * int(v["n"]))},
    "c10-g-08": {"Mx": lambda v: brentq(lambda M: -npf.pmt(v["i"], v["n"], npf.npv(v["i"], [M - v["t"] * (M - v["B"])] + [v["Od"] * (1 - v["t"]) - v["t"] * v["B"] / v["n"]] * int(v["n"]))) - (-npf.pmt(v["i"], v["n"], npf.npv(v["i"], [v["C"]] + [v["Oc"] * (1 - v["t"]) - v["t"] * v["C"] / v["n"]] * int(v["n"])))), -1e7, 1e7)},
    "c10-j-01": {"Ac": lambda v: min(esl_aw(120000, [90000, 78000, 66000, 54000, 42000], 15000, 7000, 0.10))},
    "c10-j-02": {"Ao": lambda v: -npf.pmt(0.10, 5, npf.npv(0.10, [10400 + 18000] + [13000 * 0.8 - 0.2 * 34000 / 5] * 5))},
    "c10-j-03": {"Pc": lambda v: npf.npv(0.10, [14000, 11000, 11000 - 9000 + 60000, 2500, 2500 - 42000])},

    # ch11: risk, rebuilt with numpy averages, explicit Bayes tables and scipy.stats.norm
    "c11-ex-expected": {"sd": lambda v: wstd([v["x1"], v["x2"], v["x3"]], [v["p1"], v["p2"], 1 - v["p1"] - v["p2"]])},
    "c11-ex-epw": {"m": lambda v: float(np.dot([v["p1"], v["p2"], v["p3"]], [npf.npv(v["i"], [-v["C"]] + [a] * int(v["n"])) for a in (v["A1"], v["A2"], v["A3"])]))},
    "c11-ex-nonlinear": {"m": lambda v: v["p"] * npf.npv(v["i"], [-v["C"]] + [v["A"]] * int(v["na"])) + (1 - v["p"]) * npf.npv(v["i"], [-v["C"]] + [v["A"]] * int(v["nb"]))},
    "c11-ex-independent": {"pl": lambda v: norm.cdf(0, npf.npv(v["i"], [-v["C"], v["m1"], v["m2"], v["m3"]]), np.sqrt(sum((s / (1 + v["i"]) ** t) ** 2 for t, s in enumerate([v["s1"], v["s2"], v["s3"]], 1))))},
    "c11-ex-compare": {"sb": lambda v: wstd([v["b1"], v["b2"], v["b3"]], [v["p1"], v["p2"], 1 - v["p1"] - v["p2"]])},
    "c11-ex-tree": {"EL": lambda v: tree_ev([[v["LH"], v["LL"]]], [v["p"], 1 - v["p"]])},
    "c11-ex-expand": {"ES2": lambda v: v["p"] * max(v["SH"], v["SH"] + v["X"]) + (1 - v["p"]) * v["SL"]},
    "c11-ex-evpi": {"V": lambda v: evpi([[v["LH"], v["LL"]], [v["SH"], v["SL"]]], [v["p"], 1 - v["p"]])},
    "c11-ex-survey": {"V": lambda v: survey_value([[v["LH"], v["LL"]], [v["SH"], v["SL"]]], v["p"], v["a"])},
    "c11-ex-normal": {"pl": lambda v: norm.cdf(v["F"] / (v["p"] - v["v"]), v["mu"], v["s"])},
    "c11-b-02": {"sd": lambda v: wstd([v["x1"], v["x2"], v["x3"]], [v["p1"], v["p2"], 1 - v["p1"] - v["p2"]])},
    "c11-b-04": {"m": lambda v: v["c"] * float(np.dot([0, 1, 2, 3], [v["q0"], v["q1"], v["q2"], 1 - v["q0"] - v["q1"] - v["q2"]]))},
    "c11-b-09": {"s": lambda v: float(np.std(np.add.outer([-v["s1"], v["s1"]], [-v["s2"], v["s2"]]).ravel()))},
    "c11-b-12": {"v": lambda v: wstd([v["x1"], v["x2"], v["x3"]], [v["p1"], v["p2"], 1 - v["p1"] - v["p2"]]) ** 2},
    "c11-c-06": {"m": lambda v: sum(pa * pn * npf.npv(v["i"], [-v["C"]] + [A] * int(n))
                                    for A, pa in ((v["A1"], v["pa"]), (v["A2"], 1 - v["pa"]))
                                    for n, pn in ((v["n1"], v["pn"]), (v["n2"], 1 - v["pn"])))},
    "c11-c-08": {"pl": lambda v: norm.cdf(0, npf.npv(v["i"], [-v["C"], v["m1"], v["m2"]]), np.hypot(v["s1"] / (1 + v["i"]), v["s2"] / (1 + v["i"]) ** 2))},
    "c11-c-10": {"s": lambda v: -v["m"] / norm.ppf(0.05)},
    "c11-c-14": {"si": lambda v: np.sqrt(sum((v["s"] / (1 + v["i"]) ** t) ** 2 for t in range(1, int(v["n"]) + 1)))},
    "c11-d-07": {"p2": lambda v: norm.cdf(0, 2 * v["m"], np.sqrt(2) * v["s"])},
    "c11-d-09": {"mb": lambda v: max(max(a, b) - b for a, b in ((v["a1"], v["b1"]), (v["a2"], v["b2"]), (v["a3"], v["b3"])))},
    "c11-e-06": {"E": lambda v: -v["c1"] + v["ps"] * max(0, v["ph"] * v["H"] + (1 - v["ph"]) * v["L"])},
    "c11-f-05": {"V": lambda v: survey_value([[v["G"], v["L"]], [0, 0]], v["p"], v["a"])},
    "c11-g-03": {"P": lambda v: norm.sf(v["K"], v["m"], v["s"])},
    "c11-g-06": {"q": lambda v: norm.ppf(0.05, v["m"], v["s"])},
    "c11-g-09": {"P": lambda v: norm.sf(v["K"], 4 * v["m"], np.sqrt(4) * v["s"])},
    "c11-j-01": {"Es": lambda v: survey_value([[700000, -200000], [350000, 80000], [0, 0]], 0.5, 0.85) + max(250000, 215000)},
    "c11-j-03": {"m": lambda v: min(600 * sum(p * max(k - d, 0) for d, p in enumerate([0.2, 0.35, 0.25, 0.15, 0.05]))
                                    + 5000 * sum(p * max(d - k, 0) for d, p in enumerate([0.2, 0.35, 0.25, 0.15, 0.05])) for k in range(5))},

}



def inc_cf(R, O, D, t):
    """Operating cash flow from an income statement: net income plus depreciation."""
    taxable = R - O - D
    return taxable - t * taxable + D


def proj(C, W, R, O, M, t, dep):
    """Project flows from year 0, with net salvage on the book value left after `dep`."""
    n = len(dep)
    flows = [-C - W] + [inc_cf(R, O, d, t) for d in dep]
    bv = C - sum(dep)
    flows[n] += M - t * (M - bv) + W
    return flows


def ddb_plain(B, n):
    """Double declining balance without a switch."""
    out, bv = [], B
    for _ in range(n):
        out.append(bv * 2 / n)
        bv -= out[-1]
    return out


def equity(C, L, r, R, O, t, n):
    """Equity flows with an equal-payment loan; interest is deductible."""
    A = -npf.pmt(r, n, L)
    out = [-(C - L)]
    for k in range(1, n + 1):
        I = -npf.ipmt(r, k, n, L)
        out.append(R - O - t * (R - O - C / n - I) - A)
    return out


def equity_bullet(C, L, r, R, O, t, n):
    """Equity flows with an interest-only loan repaid at the end."""
    out = [-(C - L)] + [R - O - t * (R - O - C / n - L * r) - L * r for _ in range(n)]
    out[n] -= L
    return out

def perpetuity_growing(A1, g, i, terms=5000):
    """Sum a growing perpetuity term by term until the terms vanish."""
    total, term = 0.0, A1 / (1 + i)
    for _ in range(terms):
        total += term
        term *= (1 + g) / (1 + i)
    return total


def esl_aw(C, market, O1, G, i):
    """Annual worth for each life n, from year-by-year flows."""
    out = []
    for n in range(1, len(market) + 1):
        flows = [C] + [O1 + G * k for k in range(n)]
        flows[n] -= market[n - 1]
        out.append(-npf.pmt(i, n, npf.npv(i, flows)))
    return out


def wstd(x, p):
    """Standard deviation of a discrete distribution, with numpy."""
    x, p = np.array(x, float), np.array(p, float)
    mu = np.average(x, weights=p)
    return float(np.sqrt(np.average((x - mu) ** 2, weights=p)))


def tree_ev(payoff, p):
    """Best expected value over alternatives (rows) and states (columns)."""
    return float(max(np.array(payoff, float) @ np.array(p, float)))


def evpi(payoff, p):
    payoff, p = np.array(payoff, float), np.array(p, float)
    return float(payoff.max(axis=0) @ p - max(payoff @ p))


def survey_value(payoff, p_high, acc):
    """Value of a two-state study that is right with probability acc, from the joint table."""
    payoff = np.array(payoff, float)
    prior = np.array([p_high, 1 - p_high])
    like = np.array([[acc, 1 - acc], [1 - acc, acc]])     # rows: state, cols: report
    joint = prior[:, None] * like
    value = 0.0
    for r in range(2):
        post = joint[:, r] / joint[:, r].sum()
        value += joint[:, r].sum() * max(max(payoff @ post), 0)
    return value - max(max(payoff @ prior), 0)


def ddb_sched(B, S, n):
    """Double declining balance with the switch to straight line, written independently."""
    out, bv = [], B
    for t in range(n):
        left = n - t
        dep = min(max(bv * 2 / n, (bv - S) / left), bv - S)
        out.append(dep)
        bv -= dep
    return out


def syd_sched(B, S, n):
    tot = n * (n + 1) / 2
    return [(B - S) * (n - t) / tot for t in range(n)]


def lcm_flows(C, O, S, life, L):
    """Cost flows, costs positive, for an asset renewed every `life` years over L years."""
    f = [C] + [O] * L
    for t in range(life, L + 1, life):
        f[t] -= S
        if t < L:
            f[t] += C
    return [-x for x in f]


def last_payment(P, A, i):
    """Simulate the loan year by year and return the final, smaller payment."""
    b = P
    while True:
        b *= 1 + i
        if b <= A:
            return b
        b -= A


def solve_linear(f):
    """Root of a function that is linear in its argument."""
    a, b = f(0.0), f(1.0)
    return -a / (b - a)


# ---------------------------------------------------------------- chapter 11
def ytm(n, C, F, P):
    return float(npf.rate(n, C, -P, F))


def loan_cost(L, r, n, f):
    A = float(npf.pmt(r, n, -L))
    return float(npf.rate(n, -A, L * (1 - f), 0))


def equity_amort(C, CF, L, r, t, n):
    """Owners' flows: they pay C - L, then CF minus the installment plus the tax saved on interest."""
    A = float(npf.pmt(r, n, -L))
    bal, flows = L, [-(C - L)]
    for _ in range(n):
        I = r * bal
        flows.append(CF - A + t * I)
        bal -= A - I
    return flows


def gordon(D1, P, g, f=0.0):
    return D1 / (P * (1 - f)) + g


def capm(rf, b, rm):
    return rf + b * (rm - rf)


def wacc(wd, kd, t, ke, wp=0.0, kp=0.0):
    return wd * kd * (1 - t) + wp * kp + (1 - wd - wp) * ke


CHECKS.update({
    "c12-ex-loan-fee": {"kb": lambda v: loan_cost(v["L"], v["r"], v["n"], v["f"])},
    "c12-ex-bond": {"kd": lambda v: ytm(v["n"], 1000 * v["c"], 1000, v["P"] - v["fee"])},
    "c12-ex-gordon": {"kn": lambda v: gordon(v["D0"] * (1 + v["g"]), v["P0"], v["g"], v["f"])},
    "c12-ex-capm": {"ke": lambda v: capm(v["rf"], v["b"], v["rm"])},
    "c12-ex-wacc": {"W": lambda v: wacc(v["nb"] * v["pb"] / (v["nb"] * v["pb"] + v["ns"] * v["ps"]), v["kd"], v["t"], v["ke"])},
    "c12-ex-structure": {"W4": lambda v: wacc(0.4, 0.08, v["t"], 0.15)},
    "c12-ex-leverage": {"ip": lambda v: float(npf.irr([-v["C"]] + [v["CF"]] * 5)),
                        "ie": lambda v: float(npf.irr(equity_amort(v["C"], v["CF"], v["wd"] * v["C"], v["r"], v["t"], 5)))},
    "c12-b-02": {"kb": lambda v: loan_cost(v["L"], v["r"], v["n"], v["f"])},
    "c12-b-03": {"kd": lambda v: ytm(v["n"], 1000 * v["c"], 1000, v["P"])},
    "c12-b-04": {"kd": lambda v: ytm(v["n"], 1000 * v["c"], 1000, v["P"])},
    "c12-b-05": {"kd": lambda v: ytm(v["n"], 1000 * v["c"], 1000, 1000 - v["fee"])},
    "c12-b-06": {"k2": lambda v: loan_cost(v["L"], v["r2"], v["n"], v["f"])},
    "c12-b-07": {"ie": lambda v: float(npf.fv(v["r"] / 12, 12, 0, -1)) - 1},
    "c12-b-08": {"P": lambda v: float(npf.pv(v["y"], v["n"], -1000 * v["c"], -1000))},
    "c12-b-10": {"ke": lambda v: (1 + ytm(2 * v["n"], 500 * v["c"], 1000, v["P"])) ** 2 - 1},
    "c12-b-11": {"kd": lambda v: float(npf.rate(v["n"], 0, -v["P"], 1000))},
    "c12-b-13": {"kd": lambda v: float(npf.rate(v["n"], -v["r"] * v["L"], v["L"] * (1 - v["f"]), -v["L"]))},
    "c12-c-02": {"kn": lambda v: gordon(v["D0"] * (1 + v["g"]), v["P0"], v["g"], v["f"])},
    "c12-c-05": {"g": lambda v: capm(v["rf"], v["b"], v["rm"]) - v["D1"] / v["P0"]},
    "c12-c-06": {"kp": lambda v: v["Dp"] / (v["Pp"] * (1 - v["f"]))},
    "c12-c-08": {"ka": lambda v: (gordon(v["D1"], v["P0"], v["g"]) + capm(v["rf"], v["b"], v["rm"])) / 2},
    "c12-c-09": {"P0": lambda v: brentq(lambda P: gordon(v["D1"], P, v["g"]) - v["ke"], 1e-6, 1e9)},
    "c12-c-11": {"ke": lambda v: gordon(v["E"] * (1 - v["b"]) * (1 + v["b"] * v["roe"]), v["P0"], v["b"] * v["roe"])},
    "c12-d-02": {"W": lambda v: wacc(v["wd"], v["kd"], v["t"], v["ke"], v["wp"], v["kp"])},
    "c12-d-03": {"W": lambda v: wacc(v["nb"] * v["pb"] / (v["nb"] * v["pb"] + v["ns"] * v["ps"]), v["kd"], v["t"], v["ke"])},
    "c12-d-05": {"ke": lambda v: brentq(lambda k: wacc(v["wd"], v["kd"], v["t"], k) - v["W"], -1, 5)},
    "c12-d-06": {"W": lambda v: wacc(v["de"] / (1 + v["de"]), v["kd"], v["t"], v["ke"])},
    "c12-d-09": {"kd": lambda v: loan_cost(v["L"], v["r"], v["n"], v["f"])},
    "c12-d-10": {"PW": lambda v: float(npf.npv(v["W"], [-v["C"]] + [v["A"]] * int(v["n"])))},
    "c12-d-13": {"Wr": lambda v: (1 + v["W"]) / (1 + v["f"]) - 1},
    "c12-e-02": {"W": lambda v: wacc(v["de"] / (1 + v["de"]), v["kd"], v["t"], v["ku"] + (v["ku"] - v["kd"]) * v["de"] * (1 - v["t"]))},
    "c12-e-05": {"PS": lambda v: v["t"] * v["D"]},
    "c12-e-07": {"Dmax": lambda v: v["EBIT"] / (v["m"] * v["r"])},
    "c12-f-04": {"P2": lambda v: float(npf.npv(v["W"] + v["rp"], [-v["C"]] + [v["A"]] * int(v["n"])))},
    "c12-f-06": {"ip": lambda v: float(npf.irr([-v["C"]] + [v["A"]] * int(v["n"])))},
    "c12-f-10": {"W2": lambda v: wacc(v["wd"], v["kd"], v["t"], capm(v["rf"], v["b2"], v["rm"]))},
    "c12-f-11": {"ip": lambda v: float(npf.irr([-v["C"]] + [v["A"]] * int(v["n"])))},
    "c12-g-02": {"PE": lambda v: float(npf.npv(v["ke"], equity_amort(v["C"], v["CF"], v["wd"] * v["C"], v["r"], v["t"], 4)))},
    "c12-g-03": {"PE": lambda v: float(npf.npv(v["ke"], [-(v["C"] - v["L"]), v["CF"] - v["r"] * v["L"] * (1 - v["t"]),
                                                       v["CF"] - v["r"] * v["L"] * (1 - v["t"]),
                                                       v["CF"] - v["r"] * v["L"] * (1 - v["t"]) - v["L"]]))},
    "c12-g-06": {"ie": lambda v: float(npf.irr(equity_amort(v["C"], v["CF"], v["wd"] * v["C"], v["r"], v["t"], 3)))},
    "c12-g-08": {"Lmax": lambda v: float(npf.pv(v["r"], v["n"], -v["CF"] / v["m"]))},
    "c12-g-09": {"ie": lambda v: float(npf.irr(equity_amort(v["C"], v["CF"], v["wd"] * v["C"], v["r"], v["t"], 4)))},
    "c12-h-08": {"W": lambda v: wacc(15000 * 970 / (15000 * 970 + 24000000), ytm(8, 70, 1000, 970), 0.20, capm(0.04, 1.2, 0.10))},
    "c12-j-01": {"PW": lambda v: float(npf.npv(v["W"], [-1200000] + [300000] * 6)),
                 "kd": lambda v: ytm(10, 80, 1000, 1020)},
    "c12-j-02": {"ie": lambda v: float(npf.irr(equity_amort(800000, 230000, 400000, 0.09, 0.20, 5))),
                 "ieb": lambda v: float(npf.irr(equity_amort(800000, 161000, 400000, 0.09, 0.20, 5)))},
    "c12-j-04": {"V5": lambda v: 1500000 / wacc(0.5, 0.085, 0.2, 0.12 + 0.035 * 0.8)},
})


# ---------------------------------------------------------------- chapters 6 (estimation), 11 (budget), 12, 13
from itertools import combinations as _comb


def best_bundle(costs, values, budget, allowed=lambda names: True):
    names = "ABCD"
    best = 0.0
    for k in range(1, 5):
        for c in _comb(range(4), k):
            nm = "".join(names[i] for i in c)
            if sum(costs[i] for i in c) <= budget and allowed(nm):
                best = max(best, sum(values[i] for i in c))
    return best


def k_vals(v):
    cs = [v["c1"], v["c2"], v["c3"], v["c4"]]
    vs = [round(c * r / 100) * 100 for c, r in zip(cs, [v["r1"], v["r2"], v["r3"], v["r4"]])]
    vs = [math.floor(c * r / 100 + 0.5) * 100 for c, r in zip(cs, [v["r1"], v["r2"], v["r3"], v["r4"]])]
    return cs, vs, v["B"]


def bc(PB, PC):
    return PB / PC


def pw_annuity(i, n):
    return float(-npf.pv(i, n, 1))


def scaled(xs, better):
    lo, hi = min(xs), max(xs)
    return [(x - lo) / (hi - lo) if better == "+" else (hi - x) / (hi - lo) for x in xs]


def mcda_best(v, dirs):
    cols = [[v[f"x{k}{j}"] for k in (1, 2, 3)] for j in (1, 2, 3)]
    s = [scaled(c, d) for c, d in zip(cols, dirs)]
    w = [v["w1"], v["w2"], 1 - v["w1"] - v["w2"]]
    return max(sum(w[j] * s[j][k] for j in range(3)) for k in range(3))


CHECKS.update({
    "c07-ex-power": {"C2": lambda v: v["C"] * (v["S2"] / v["S1"]) ** v["X"] * v["In"] / v["Ik"]},
    "c07-ex-learning": {"Z10": lambda v: v["K"] * 10 ** (math.log10(v["s"]) / math.log10(2))},
    "c07-e-03": {"Cn": lambda v: v["C"] * (v["wm"] * v["m1"] / v["m0"] + (1 - v["wm"]) * v["l1"] / v["l0"])},
    "c07-e-10": {"X": lambda v: math.log(v["C2"] / v["C1"]) / math.log(v["S2"] / v["S1"])},
    "c07-e-12": {"T": lambda v: sum(v["K"] * u ** (math.log2(v["s"])) for u in range(1, 5))},
    "c07-e-14": {"T": lambda v: sum(v["K"] * u ** (math.log2(v["s"])) for u in range(1, int(v["n"]) + 1))},
    "c07-e-16": {"C": lambda v: float(np.polyval(np.polyfit([v["x1"], v["x2"], v["x3"], v["x4"]], [v["y1"], v["y2"], v["y3"], v["y4"]], 1), 250))},
    "c12-k-02": {"PI": lambda v: float(-npf.pv(v["i"], v["n"], v["A"])) / v["I"]},
    "c12-k-04": {"best": lambda v: best_bundle(*k_vals(v))},
    "c12-k-05": {"best": lambda v: best_bundle(*k_vals(v), allowed=lambda nm: not ("A" in nm and "B" in nm))},
    "c12-k-06": {"best": lambda v: best_bundle(*k_vals(v), allowed=lambda nm: not ("C" in nm and "B" not in nm))},
    "c13-ex-rate": {"R2": lambda v: bc(v["B"] * pw_annuity(v["i2"], v["n"]), v["I"] + v["M"] * pw_annuity(v["i2"], v["n"]))},
    "c13-ex-ratios": {"Rc": lambda v: (v["B"] - v["D"]) * pw_annuity(v["i"], v["n"]) / (v["I"] + v["M"] * pw_annuity(v["i"], v["n"]) - v["S"] / (1 + v["i"]) ** v["n"]),
                      "Rm": lambda v: ((v["B"] - v["D"] - v["M"]) * pw_annuity(v["i"], v["n"])) / (v["I"] - v["S"] / (1 + v["i"]) ** v["n"])},
    "c13-ex-perpetual": {"R": lambda v: (v["B"] - v["D"]) / v["i"] / (v["I"] + v["M"] / v["i"])},
    "c13-ex-incremental": {"dBA": lambda v: (630000 - 480000) / ((5500000 - 4000000) / pw_annuity(v["i"], 30) + 30000)},
    "c13-c-03": {"R": lambda v: float(npf.npv(v["i"], [0] + [v["B1"] + v["G"] * (t - 1) for t in range(1, int(v["n"]) + 1)])) / (v["I"] + v["M"] * pw_annuity(v["i"], v["n"]))},
    "c13-c-04": {"R": lambda v: float(npf.npv(v["i"], [0] + [v["B1"] * (1 + v["g"]) ** (t - 1) for t in range(1, int(v["n"]) + 1)])) / (v["I"] + v["M"] * pw_annuity(v["i"], v["n"]))},
    "c13-c-06": {"n": lambda v: float(npf.nper(v["i"], v["B"] - v["M"], -v["I"]))},
    "c13-c-07": {"r": lambda v: float(npf.rate(v["n"], v["B"] - v["M"], -v["I"], 0))},
    "c13-c-09": {"R": lambda v: float(npf.npv(v["i"], [0, 0] + [v["B"]] * int(v["n"]))) / (v["I1"] + v["I2"] / (1 + v["i"]) + float(npf.npv(v["i"], [0, 0] + [v["M"]] * int(v["n"]))))},
    "c13-e-02": {"R1": lambda v: v["B"] / (v["I"] * v["i"] + v["M"] + v["R"] * v["i"] / ((1 + v["i"]) ** v["k"] - 1))},
    "c13-e-08": {"R": lambda v: v["B"] / (v["I"] / pw_annuity(v["i"], v["n"]) + float(npf.npv(v["i"], [0] + [v["M0"] + v["G"] * (t - 1) for t in range(1, int(v["n"]) + 1)])) / pw_annuity(v["i"], v["n"]))},
    "c13-j-01": {"R": lambda v: (12000 * 300 * 8 / 60 * 2.5 + 25 * 40000 + 400000 - 390000) * pw_annuity(0.05, 30) / (30000000 + 230000 * pw_annuity(0.05, 30))},
    "c14-ex-pairwise": {"w1": lambda v: (v["a"] * v["b"]) ** (1 / 3) / ((v["a"] * v["b"]) ** (1 / 3) + (v["c"] / v["a"]) ** (1 / 3) + (1 / (v["b"] * v["c"])) ** (1 / 3))},
    "c14-ex-flip": {"ws": lambda v: brentq(lambda w: w * v["a1"] + (1 - w) * v["a2"] - w * v["b1"] - (1 - w) * v["b2"], 0, 1)},
    "c14-g-01": {"ws": lambda v: brentq(lambda w: w * v["a1"] + (1 - w) * v["a2"] - w * v["b1"] - (1 - w) * v["b2"], 0, 1)},
    "c14-j-01": {"S3": lambda v: 0.5 * scaled([350000 + 42000 * pw_annuity(0.1, 10), 300000 + 55000 * pw_annuity(0.1, 10), 420000 + 30000 * pw_annuity(0.1, 10)], "-")[2] + 0.5},
})
for _iid, _dirs in {
    "c14-ex-additive": "-+-", "c14-e-01": "-+-", "c14-e-02": "--+", "c14-e-03": "-+-", "c14-e-04": "-+-", "c14-e-05": "-+-",
    "c14-e-06": "--+", "c14-e-07": "-++", "c14-e-08": "-+-", "c14-e-09": "-++", "c14-e-10": "-++", "c14-e-11": "-+-", "c14-e-12": "-++",
}.items():
    CHECKS[_iid] = {"Sb": (lambda d: (lambda v: mcda_best(v, d)))(_dirs)}


# ---------------------------------------------------------------- lease or buy (ch08), real options (ch11)
def lease_buy(v):
    i, n, t = v["i"], int(v["n"]), v["t"]
    buy = [-v["C"]] + [t * v["C"] / n] * n
    buy[-1] += v.get("S", 0) * (1 - t)
    return float(npf.npv(i, buy)), float(npf.npv(i, [0] + [-v["L"] * (1 - t)] * n))


def opt_delay(v):
    i, n = v["i"], int(v["n"])
    ph = float(npf.npv(i, [-v["C"]] + [v["AH"]] * n))
    pl = float(npf.npv(i, [-v["C"]] + [v["AL"]] * n))
    return v["p"] * max(ph, 0) / (1 + i) - max(v["p"] * ph + (1 - v["p"]) * pl, 0)


def opt_abandon(v):
    i, n = v["i"], int(v["n"])
    ph = float(npf.npv(i, [-v["C"]] + [v["AH"]] * n))
    keep = float(npf.npv(i, [0] + [v["AL"]] * (n - 1)))
    pl_keep = float(npf.npv(i, [-v["C"]] + [v["AL"]] * n))
    pl_opt = -v["C"] + (v["AL"] + max(keep, v["S"])) / (1 + i)
    return v["p"] * ph + (1 - v["p"]) * pl_opt - (v["p"] * ph + (1 - v["p"]) * pl_keep)


CHECKS.update({
    "c08-ex-lease": {"PB": lambda v: lease_buy(v)[0], "PL": lambda v: lease_buy(v)[1]},
    "c08-l-04": {"PB": lambda v: lease_buy(v)[0], "PL": lambda v: lease_buy(v)[1]},
    "c08-l-05": {"Lmax": lambda v: brentq(lambda L: lease_buy(dict(v, L=L))[1] - lease_buy(dict(v, L=0))[0], 0, 1e7)},
    "c08-l-09": {"Smin": lambda v: brentq(lambda S: lease_buy(dict(v, S=S))[0] - lease_buy(v)[1], -1e7, 1e7)},
    "c08-ex-lease-loan": {"PB": lambda v: -v["C"] + v["t"] * v["C"] / 3 * float(-npf.pv(v["r"] * (1 - v["t"]), 3, 1))},
    "c11-ex-delay": {"V": opt_delay},
    "c11-k-02": {"V": opt_delay},
    "c11-ex-abandon": {"V": opt_abandon},
    "c11-k-03": {"P1": lambda v: opt_abandon(v) + v["p"] * float(npf.npv(v["i"], [-v["C"]] + [v["AH"]] * int(v["n"]))) + (1 - v["p"]) * float(npf.npv(v["i"], [-v["C"]] + [v["AL"]] * int(v["n"])))},
})


# ---------------------------------------------------------------- chapters 4 and 5: remaining items
def irr_(flows, guess=None):
    return float(npf.irr(flows))


def rate_(n, R, C):
    """Rate where the uniform series R over n years is worth C today (bisection, no guess)."""
    return brentq(lambda r: R * (1 - (1 + r) ** -n) / r - C if abs(r) > 1e-12 else R * n - C, -0.99, 50)


def pv_(i, n, A=1.0, F=0.0):
    return float(-npf.pv(i, n, A, F))


def npv_(i, flows):
    return float(npf.npv(i, flows))


def roots(flows, lo, hi):
    """IRR roots of flows inside [lo, hi], found from the polynomial in x = 1/(1+r)."""
    xs = np.roots(flows[::-1])
    rs = sorted(1 / x.real - 1 for x in xs if abs(x.imag) < 1e-9 and x.real > 0)
    rs = [r for r in rs if lo <= r <= hi]
    return rs[0]


def taxes_cf(results, rate, years=None, cap=None):
    """Tax each year with losses carried forward (FIFO), optional expiry and cap."""
    bank, out = [], []
    for y, x in enumerate(results):
        bank = [(yy, amt) for yy, amt in bank if years is None or y - yy <= years]
        if x <= 0:
            if x < 0:
                bank.append((y, -x))
            out.append(0.0)
            continue
        room = x if cap is None else cap * x
        used, nb = 0.0, []
        for yy, amt in bank:
            take = min(amt, room - used)
            used += take
            if amt - take > 1e-9:
                nb.append((yy, amt - take))
        bank = nb
        out.append(rate * (x - used))
    return out


def db_table(B, d, k):
    out, b = [], B
    for _ in range(k):
        D = d * b
        out.append(D)
        b -= D
    return out


CHECKS.update({
    "c04-ex-unrecovered": {"r": lambda v: rate_(4, v["R"], v["C"]), "B4": lambda v: 0.0},
    "c04-ex-ranking-trap": {"PX": lambda v: npv_(0.10, [-10000] + [4000] * 5), "rY": lambda v: rate_(5, 10000, 30000)},
    "c04-ex-incremental-cost": {"rd": lambda v: rate_(6, v["dO"], v["dC"]), "Pb": lambda v: v["Cb"] + pv_(v["i"], 6, v["Ob"])},
    "c04-ex-crossover": {"rc": lambda v: roots([-20000] + [6000] * 5, 0.01, 0.9), "y15": lambda v: npv_(0.15, [-30000] + [10000] * 5)},
    "c04-ex-multiple-irr": {"p10": lambda v: npv_(0.10, [-1000, 2300, -1320])},
    "c04-b-01": {"r": lambda v: rate_(v["n"], v["R"], v["C"])},
    "c04-b-03": {"r": lambda v: irr_([-v["C"]] + [v["R"]] * 4 + [v["R"] + v["S"]])},
    "c04-b-04": {"P1": lambda v: npv_(v["i1"], [-v["C"]] + [v["R"]] * 4 + [v["R"] + v["S"]])},
    "c04-b-05": {"r": lambda v: irr_([-v["c0"], v["c1"], v["c2"], v["c3"], v["c4"]])},
    "c04-b-06": {"r": lambda v: irr_([-v["C"]] + [v["A1"] + k * v["G"] for k in range(6)])},
    "c04-c-04": {"r": lambda v: rate_(v["n"], v["R"], v["C"])},
    "c04-c-05": {"r0": lambda v: irr_([-v["C"]] + [v["R"]] * 4 + [v["R"] + v["S"]]), "r1": lambda v: rate_(5, v["R"], v["C"])},
    "c04-c-06": {"rl": lambda v: rate_(v["n"], v["R"] * (1 - v["t"]), v["C"])},
    "c04-c-07": {"n": lambda v: float(npf.nper(v["i"], v["R"], -v["C"]))},
    "c04-c-08": {"FW": lambda v: npv_(v["i"], [-v["C"]] + [v["R"]] * int(v["n"])) * (1 + v["i"]) ** v["n"], "r": lambda v: rate_(v["n"], v["R"], v["C"])},
    "c04-d-01": {"rdd": lambda v: rate_(6, v["dR"], v["dC"])},
    "c04-d-02": {"P2": lambda v: npv_(v["i"], [-v["C2"]] + [v["R2"]] * 6)},
    "c04-d-03": {"rd": lambda v: rate_(7, v["dO"], v["dC"])},
    "c04-d-05": {"rd": lambda v: rate_(4, 4500, 15000), "PB_": lambda v: npv_(0.08, [-25000] + [8000] * 4)},
    "c04-d-06": {"rc": lambda v: roots([-15000] + [4500] * 4, 0.0, 0.5)},
    "c04-d-07": {"rd": lambda v: rate_(5, v["R2"] - v["R1"], v["C2"] - v["C"])},
    "c04-d-08": {"rd": lambda v: rate_(5, v["Oa"] - v["Ob"], v["Cb"] - v["Ca"]), "Pb": lambda v: v["Cb"] + pv_(v["i"], 5, v["Ob"])},
    "c04-d-09": {"rd": lambda v: rate_(6, v["R2"] - v["R1"], v["C2"] - v["C1"])},
    "c04-d-10": {"rd": lambda v: rate_(8, v["dR"], v["dC"]), "r2": lambda v: rate_(8, v["R1"] + v["dR"], v["C1"] + v["dC"])},
    "c04-d-11": {"rd": lambda v: rate_(10, v["Oa"] - v["Ob"], v["Cb"] - v["Ca"]), "Ab": lambda v: v["Cb"] / pv_(v["i"], 10) + v["Ob"]},
    "c04-d-12": {"rk": lambda v: rate_(5, v["R"], v["C"])},
    "c04-d-14": {"ra": lambda v: irr_([-20000, 15000, 8000, 2000]), "pb10": lambda v: npv_(0.10, [-20000, 2000, 9000, 16000])},
    "c04-e-01": {"P3": lambda v: npv_(v["i"], [-40000] + [10800] * 6), "r32": lambda v: rate_(6, 3000, 15000)},
    "c04-e-02": {"r31": lambda v: rate_(5, 3800, 15000), "P3": lambda v: npv_(0.10, [-25000] + [6800] * 5)},
    "c04-e-03": {"r43": lambda v: rate_(8, 1200, 7000), "P4": lambda v: 29000 + pv_(0.10, 8, 1400)},
    "c04-e-04": {"r3": lambda v: rate_(10, 6900, 40000)},
    "c04-e-05": {"P2": lambda v: npv_(0.09, [-30000] + [5100] * 10), "r32": lambda v: rate_(10, 1800, 10000)},
    "c04-e-06": {"best": lambda v: max(npv_(v["i"], [-50000] + [14000] * 6), npv_(v["i"], [-80000] + [20500] * 6), npv_(v["i"], [-65000] + [17500] * 6))},
    "c04-e-07": {"rdc": lambda v: rate_(5, 1100, 5000)},
    "c04-e-08": {"r30": lambda v: rate_(4, 1000, 3000)},
    "c04-e-09": {"rc": lambda v: rate_(4, 3700, 10000)},
    "c04-e-10": {"best": lambda v: max(npv_(v["i"], [-20000] + [6000] * 8), npv_(v["i"], [-30000] + [8500] * 8), npv_(v["i"], [-45000] + [11500] * 8))},
    "c04-f-03": {"r1": lambda v: roots([-100, 230, -132], 0.05, 0.15), "r2": lambda v: roots([-100, 230, -132], 0.15, 0.5)},
    "c04-f-08": {"r": lambda v: roots([10000] + [-2600] * 5, 0.0, 0.5)},
    "c04-f-09": {"p25": lambda v: npv_(0.25, [-1600, 10000, -10000])},
    "c04-f-12": {"r1": lambda v: roots([-1000, 3900, -5030, 2145], 0.05, 0.15), "r2": lambda v: roots([-1000, 3900, -5030, 2145], 0.2, 0.4), "r3": lambda v: roots([-1000, 3900, -5030, 2145], 0.4, 0.8)},
    "c04-g-05": {"b6": lambda v: v["B"] / (v["I"] * 0.06 + v["M"])},
    "c04-g-07": {"d32": lambda v: 25000 * pv_(0.06, 15) / 250000},
    "c04-g-09": {"BCr": lambda v: 300000 * pv_(0.06, 20) / (2000000 + 30000 * pv_(0.06, 20))},
    "c04-g-10": {"ib": lambda v: rate_(25, v["B"] - v["M"], v["I"])},
    "c04-h-01": {"r": lambda v: irr_([-v["c0"], v["c1"], v["c2"], v["c3"], v["c4"], v["c5"]])},
    "c04-h-02": {"r": lambda v: rate_(v["n"], v["R"], v["C"])},
    "c04-h-03": {"r": lambda v: irr_([-30000, 18000, -10000, 20000, 12000]), "p20": lambda v: npv_(0.20, [-30000, 18000, -10000, 20000, 12000])},
    "c04-h-04": {"r32": lambda v: rate_(8, 3000, 15000)},
    "c04-h-05": {"ia": lambda v: (1 + float(npf.rate(v["N"], v["A"], -v["P"], 0))) ** 12 - 1},
    "c04-h-07": {"rm": lambda v: rate_(v["n"], v["R"] * 0.9, v["C"]), "rc": lambda v: rate_(v["n"], v["R"], v["C"] * 1.1)},
    "c04-h-08": {"M12": lambda v: float(npf.mirr([-v["c0"], v["c1"], v["c2"], v["c3"], v["c4"], v["c5"]], 0.12, 0.12))},
    "c04-h-09": {"b8": lambda v: v["B"] * pv_(0.08, 25) / (v["I"] + v["M"] * pv_(0.08, 25))},
    "c04-h-10": {"re": lambda v: float(npf.rate(v["n"], float(npf.pmt(v["r"], v["n"], -v["L"])), -v["L"] * (1 - v["f"]), 0))},
    "c04-i-01": {"r": lambda v: rate_(v["n"], v["R"], v["C"])},
    "c04-i-07": {"re": lambda v: float(npf.rate(3, float(npf.pmt(v["r"], 3, -v["L"])), -v["L"] * (1 - v["f"]), 0))},
    "c05-b-07": {"b3": lambda v: v["B"] - 3 * (v["B"] - v["S"]) / v["n"]},
    "c05-c-03": {"Dk": lambda v: db_table(v["B"], 2 / v["n"], int(v["k"]))[-1]},
    "c05-c-04": {"D3": lambda v: db_table(v["B"], v["d"], 3)[-1]},
    "c05-c-05": {"n": lambda v: brentq(lambda n: (1 - v["d"]) ** n - 0.1, 0, 200)},
    "c05-c-10": {"d": lambda v: brentq(lambda d: v["B"] * (1 - d) ** v["n"] - v["S"], 0, 1)},
    "c05-c-11": {"S": lambda v: sum(db_table(v["B"], v["d"], int(v["k"])))},
    "c05-c-12": {"s1": lambda v: v["t"] * 2 / v["n"] * v["B"]},
    "c05-d-03": {"BV": lambda v: v["B"] - sum((v["n"] - j) / (v["n"] * (v["n"] + 1) / 2) * (v["B"] - v["S"]) for j in range(int(v["k"])))},
    "c05-d-07": {"sy1": lambda v: 5 / 15 * (v["B"] - v["S"])},
    "c05-d-08": {"D2": lambda v: 2 / 6 * v["B"]},
    "c05-d-09": {"D1u": lambda v: (v["B"] - v["S"]) * v["u1"] / v["U"]},
    "c05-e-06": {"D3": lambda v: db_table(v["B"], v["d"], 3)[-1]},
    "c05-e-10": {"pl": lambda v: v["t"] * npv_(v["i"], [0] + db_table(v["B"], 0.25, 5))},
    "c05-g-06": {"T4": lambda v: taxes_cf([-50000, -30000, 70000, 60000, 70000], 0.20, 5)[3], "T5": lambda v: taxes_cf([-50000, -30000, 70000, 60000, 70000], 0.20, 5)[4]},
    "c05-g-07": {"T4": lambda v: taxes_cf([-120000, 100000, 100000, 100000, 100000], 0.20, None, 0.25)[4]},
    "c05-g-08": {"lost": lambda v: 90000 - sum([10000, 15000, 20000, 25000, 0])},
    "c05-h-03": {"s10": lambda v: v["t"] * npv_(0.10, [0] + [v["B"] / 5] * 5)},
    "c05-h-05": {"D3": lambda v: 0.25 * ((v["O"] + v["A1"]) * 0.75 * 0.75 + v["A2"] * 0.75 + v["A3"])},
    "c05-h-08": {"T4": lambda v: taxes_cf([-40000, 15000, 20000, 30000, 35000], 0.15, 5)[3]},
    "c05-h-09": {"a": lambda v: v["t"] * npv_(v["i"], [0] + db_table(v["B"], 0.25, 10))},
    "c05-j-03": {"T4": lambda v: taxes_cf([-60000, -20000, 30000, 70000, 90000, 90000], 0.15)[3],
                 "T4b": lambda v: taxes_cf([-60000, -20000, 30000, 70000, 90000, 90000], 0.15, None, 0.25)[3],
                 "T6b": lambda v: taxes_cf([-60000, -20000, 30000, 70000, 90000, 90000], 0.15, None, 0.25)[5]},
})


# ---------------------------------------------------------------- chapter 5: depreciation tables
def ddb_floor(B, S, n, k):
    """Book value after k years of double declining balance that never goes below S."""
    b = B
    for _ in range(k):
        b -= max(min(2 / n * b, b - S), 0)
    return b


def ddb_switch(B, S, n):
    """Yearly charges of double declining balance with a switch to straight line (VDB logic)."""
    out, b = [], B
    for y in range(n):
        D = max(2 / n * b, (b - S) / (n - y))
        D = min(D, b - S)
        out.append(D)
        b -= D
    return out


def excel_db_rate(B, S, n):
    from decimal import Decimal, ROUND_HALF_UP
    return float(Decimal(str(1 - (S / B) ** (1 / n))).quantize(Decimal("0.001"), ROUND_HALF_UP))


def syd(B, S, n, y):
    return (B - S) * (n - y + 1) / (n * (n + 1) / 2)


CHECKS.update({
    "c05-ex-loss-carry": {"c4": lambda v: 40000 - 15000 - 20000,
                          "T4": lambda v: taxes_cf([-40000, 15000, 20000, 30000, 35000], 0.15, 5)[3],
                          "T5": lambda v: taxes_cf([-40000, 15000, 20000, 30000, 35000], 0.15, 5)[4]},
    "c05-c-06": {"b3": lambda v: ddb_floor(v["B"], v["S"], 5, 3), "b5": lambda v: ddb_floor(v["B"], v["S"], 5, 5)},
    "c05-c-13": {"r": lambda v: excel_db_rate(v["B"], v["S"], 5),
                 "D2": lambda v: db_table(v["B"], excel_db_rate(v["B"], v["S"], 5), 2)[-1]},
    "c05-e-01": {"D": lambda v: 2 * (v["B"] / v["n"] / 2)},
    "c05-e-03": {"D1": lambda v: v["B"] / v["n"] * (1 if v["m"] <= 6 else 0.5)},
    "c05-e-07": {"E": lambda v: max(0.0, v["X"] - v["O"])},
    "c05-e-09": {"D": lambda v: 0.20 * v["f"] * v["B"]},
    "c05-f-12": {"Tsl": lambda v: v["t"] * (v["R"] - v["O"] - (v["B"] - 0) / 5),
                 "Tdd": lambda v: v["t"] * (v["R"] - v["O"] - db_table(v["B"], 2 / 5, 1)[0])},
    "c05-g-10": {"ns": lambda v: v["M"] - v["t"] * (v["M"] - (v["B"] - 2 * v["B"] / 5)),
                 "nd": lambda v: v["M"] - v["t"] * (v["M"] - (v["B"] - sum(db_table(v["B"], 0.4, 2))))},
    "c05-h-01": {"D": lambda v: (v["B"] - v["S"]) / v["n"], "y1": lambda v: syd(v["B"], v["S"], int(v["n"]), 1)},
    "c05-h-02": {"D1": lambda v: ddb_switch(v["B"], v["S"], 5)[0], "D2": lambda v: ddb_switch(v["B"], v["S"], 5)[1],
                 "D3": lambda v: ddb_switch(v["B"], v["S"], 5)[2]},
    "c05-h-04": {"CF": lambda v: (v["R"] - v["O"]) * (1 - v["t"]) + v["t"] * v["B"] / 5},
    "c05-h-06": {"r": lambda v: excel_db_rate(v["B"], v["S"], 4), "D1": lambda v: v["B"] * excel_db_rate(v["B"], v["S"], 4)},
    "c05-h-07": {"net": lambda v: v["M"] * (1 - v["t"]) + v["t"] * v["B"] * (1 - 3 / v["n"])},
    "c05-h-10": {"sy3": lambda v: syd(v["B"], v["S"], 5, 3)},
    "c05-i-01": {"B": lambda v: v["P"] + v["T"] + v["I"]},
    "c05-ex-ddb": {"b5": lambda v: ddb_floor(v["B"], v["S"], 5, 5), "b3": lambda v: ddb_floor(v["B"], v["S"], 5, 3)},
    "c05-ex-ddb-switch": {"D%d" % k: (lambda k: lambda v: ddb_switch(v["B"], v["S"], 6)[k - 1])(k) for k in range(1, 7)},
})


# ---------------------------------------------------------------- chapter 9: economic life from raw cash flows
def aw_life(C, S, ops, i, extra=None):
    """Equivalent annual cost of keeping an asset len(ops) years: buy at C, pay ops[k] in year k+1,
    sell for S at the end, plus any extra {year: amount} costs."""
    n = len(ops)
    P = C - S / (1 + i) ** n + sum(o / (1 + i) ** (k + 1) for k, o in enumerate(ops))
    for y, x in (extra or {}).items():
        P += x / (1 + i) ** y
    return float(npf.pmt(i, n, -P))


def lin(a, g, k):
    return [a + g * j for j in range(k)]


def life_checks(C, salv, op1, g, i, names):
    return {nm: (lambda k: lambda v: aw_life(C(v), salv(v, k), lin(op1(v), g(v), k), i(v)))(k) for k, nm in names}


CHECKS.update({
    "c10-c-02": {"Ad": lambda v: aw_life(v["M"], v["Sd"], [v["Od"]] * int(v["nd"]), v["i"]),
                 "Ac": lambda v: aw_life(v["C"], v["Sc"], [v["Oc"]] * int(v["nc"]), v["i"])},
    "c10-d-03": {**life_checks(lambda v: v["C"], lambda v, k: v["C"] * (v["a"] - (k - 1) * v["b"]), lambda v: v["O1"], lambda v: v["G"], lambda v: v["i"],
                               [(k, "t%d" % k) for k in range(1, 6)]),
                 "ns": lambda v: 1 + min(range(5), key=lambda j: aw_life(v["C"], v["C"] * (v["a"] - j * v["b"]), lin(v["O1"], v["G"], j + 1), v["i"]))},
    "c10-d-04": life_checks(lambda v: v["C"], lambda v, k: v["C"] * (v["a"] - (k - 1) * v["b"]), lambda v: v["O"], lambda v: 0, lambda v: v["i"],
                            [(k, "t%d" % k) for k in range(1, 5)]),
    "c10-d-08": {**life_checks(lambda v: 30000, lambda v, k: 21000 - 3000 * (k - 1), lambda v: 4000, lambda v: 2000, lambda v: 0.05, [(k, "a%d" % k) for k in range(1, 5)]),
                 **life_checks(lambda v: 30000, lambda v, k: 21000 - 3000 * (k - 1), lambda v: 4000, lambda v: 2000, lambda v: 0.15, [(k, "b%d" % k) for k in range(1, 5)])},
    "c10-d-10": life_checks(lambda v: v["C"], lambda v, k: v["C"] * (v["a"] - (k - 1) * v["b"]), lambda v: v["O1"], lambda v: v["G"], lambda v: v["i"],
                            [(3, "t3"), (8, "t8")]),
    "c10-d-11": {**life_checks(lambda v: v["Ca"], lambda v, k: 0, lambda v: v["Oa"], lambda v: v["Ga"], lambda v: v["i"], [(k, "a%d" % k) for k in range(1, 7)]),
                 **life_checks(lambda v: v["Cb"], lambda v, k: 0, lambda v: v["Ob"], lambda v: v["Gb"], lambda v: v["i"], [(k, "b%d" % k) for k in (4, 6, 8, 10, 12)])},
    "c10-d-12": {"t4": lambda v: aw_life(v["C"], 18400, lin(v["O1"], v["G"], 4), v["i"])},
    "c10-d-13": {"t2": lambda v: aw_life(v["C"], 0, [v["O"]] * 2, v["i"]),
                 **{"t%d" % k: (lambda k: lambda v: aw_life(v["C"], 0, [v["O"]] * k, v["i"], {2: v["X"]}))(k) for k in (3, 4, 5)}},
    "c10-d-14": {"k3": lambda v: aw_life(v["C"], v["C"] * (v["a"] - 2 * v["b"]), [0] * 3, v["i"]),
                 "o5": lambda v: aw_life(0, 0, lin(v["O1"], v["G"], 5), v["i"])},
    "c10-e-02": {"c2": lambda v: v["M0"] * (1 - v["d"]) * v["d"] + v["i"] * v["M0"] * (1 - v["d"]) + v["O1"] + v["G"],
                 "k": lambda v: next((j for j, c in enumerate([v["M0"] * (1 - v["d"]) ** j * (v["d"] + v["i"]) + v["O1"] + j * v["G"] for j in range(3)]) if c > v["Ac"]), 3)},
    "c10-e-05": {"k": lambda v: max(j for j in range(1, 100) if v["i"] * v["M"] + v["O1"] + (j - 1) * v["G"] <= v["Ac"])},
    "c10-e-06": {"aw": lambda v: float(npf.pmt(0.10, 3, -npf.npv(0.10, [0, 12000, 8600, 9050])))},
    "c10-e-10": {"k": lambda v: max(j for j in range(1, 100) if v["O1"] + (j - 1) * v["G"] <= v["Ac"])},
    "c10-e-11": {"c1": lambda v: v["M0"] * v["d"] + v["i"] * v["M0"] + v["O1"]},
    "c10-f-09": {"A3": lambda v: aw_life(v["C"], v["Sc3"], [v["Oc"]] * 3, v["i"]), "A5": lambda v: aw_life(v["C"], v["Sc5"], [v["Oc"]] * 5, v["i"])},
    "c10-h-01": life_checks(lambda v: 40000, lambda v, k: 28000 - 3200 * (k - 1), lambda v: 6000, lambda v: 2000, lambda v: 0.1, [(k, "t%d" % k) for k in range(1, 7)]),
    "c10-h-02": {"c%d" % k: (lambda k: lambda v: 12000 * 0.75 ** (k - 1) * (0.25 + 0.10) + 8000 + 1500 * (k - 1))(k) for k in range(1, 5)},
    "c10-h-03": {"Ad": lambda v: aw_life(9000, 3000, [9000] * 3, 0.1), "Ac": lambda v: aw_life(35000, 5000, [4000] * 8, 0.1)},
    "c10-h-04": {"m": lambda v: min(aw_life(30000, 0, lin(3000, 1500, k), 0.1) for k in range(1, 9))},
    "c10-h-07": {"Pa": lambda v: npv_(0.1, [35000] + [4000] * 4 + [4000 - 8000])},
})


# ---------------------------------------------------------------- chapter 10: discrete and normal risk
from scipy.stats import norm as _norm


def wstats(vals, probs):
    vals, probs = np.array(vals, float), np.array(probs, float)
    m = float(np.average(vals, weights=probs))
    return m, float(np.sqrt(np.average((vals - m) ** 2, weights=probs)))


def pw_u(C, A, i, n):
    return npv_(i, [-C] + [A] * int(n))


CHECKS.update({
    "c11-c-01": {"m": lambda v: wstats([pw_u(v["C"], v["A1"], v["i"], v["n"]), pw_u(v["C"], v["A2"], v["i"], v["n"])], [v["p"], 1 - v["p"]])[0],
                 "sd": lambda v: wstats([pw_u(v["C"], v["A1"], v["i"], v["n"]), pw_u(v["C"], v["A2"], v["i"], v["n"])], [v["p"], 1 - v["p"]])[1]},
    "c11-c-02": {"m": lambda v: wstats([pw_u(v["C"], v[a], v["i"], v["n"]) for a in ("A1", "A2", "A3")], [v["p1"], v["p2"], 1 - v["p1"] - v["p2"]])[0],
                 "sd": lambda v: wstats([pw_u(v["C"], v[a], v["i"], v["n"]) for a in ("A1", "A2", "A3")], [v["p1"], v["p2"], 1 - v["p1"] - v["p2"]])[1]},
    "c11-c-04": {"m": lambda v: v["p"] * pw_u(v["C"], v["A"], v["i1"], v["n"]) + (1 - v["p"]) * pw_u(v["C"], v["A"], v["i2"], v["n"]),
                 "Pe": lambda v: pw_u(v["C"], v["A"], v["p"] * v["i1"] + (1 - v["p"]) * v["i2"], v["n"])},
    "c11-c-05": {"m": lambda v: v["p"] * pw_u(v["C"], v["S"], v["i"], v["na"]) + (1 - v["p"]) * pw_u(v["C"], v["S"], v["i"], v["nb"])},
    "c11-c-12": {"m": lambda v: wstats([v["P1"], v["P2"], v["P3"], v["P4"]], [v["p1"], v["p2"], v["p3"], 1 - v["p1"] - v["p2"] - v["p3"]])[0]},
    "c11-d-01": {"sa": lambda v: wstats([v["a1"], v["a2"], v["a3"]], [v["p1"], v["p2"], 1 - v["p1"] - v["p2"]])[1],
                 "sb": lambda v: wstats([v["b1"], v["b2"], v["b3"]], [v["p1"], v["p2"], 1 - v["p1"] - v["p2"]])[1]},
    "c11-d-03": {"ca": lambda v: v["sa"] / v["ma"], "cb": lambda v: v["sb"] / v["mb"]},
    "c11-d-04": {"ma": lambda v: wstats([v["a1"], v["a2"], v["a3"]], [v["p1"], v["p2"], 1 - v["p1"] - v["p2"]])[0],
                 "mb": lambda v: wstats([v["b1"], v["b2"], v["b3"]], [v["p1"], v["p2"], 1 - v["p1"] - v["p2"]])[0]},
    "c11-d-05": {"pa": lambda v: _norm.cdf(0, v["ma"], v["sa"]), "pb": lambda v: _norm.cdf(0, v["mb"], v["sb"])},
    "c11-d-06": {"P1": lambda v: pw_u(v["C"], v["A"], v["i"] + v["rp"], v["n"])},
    "c11-d-10": {"pa": lambda v: _norm.sf(v["T"], v["ma"], v["sa"]), "pb": lambda v: _norm.sf(v["T"], v["mb"], v["sb"])},
    "c11-e-02": {"B": lambda v: max(v["p"] * v[h] + (1 - v["p"]) * v[l] for h, l in (("aH", "aL"), ("bH", "bL"), ("cH", "cL")))},
    "c11-e-03": {"Ea": lambda v: wstats([v["a1"], v["a2"], v["a3"]], [v["p1"], v["p2"], 1 - v["p1"] - v["p2"]])[0],
                 "Eb": lambda v: wstats([v["b1"], v["b2"], v["b3"]], [v["p1"], v["p2"], 1 - v["p1"] - v["p2"]])[0]},
    "c11-e-05": {"Em": lambda v: v["F"] + v["vm"] * (v["p"] * v["Q1"] + (1 - v["p"]) * v["Q2"]),
                 "Eb": lambda v: v["vb"] * (v["p"] * v["Q1"] + (1 - v["p"]) * v["Q2"])},
    "c11-e-12": {"Ea": lambda v: v["p"] * v["aH"] + (1 - v["p"]) * v["aL"], "Eb": lambda v: v["p"] * v["bH"] + (1 - v["p"]) * v["bL"]},
    "c11-g-02": {"P": lambda v: _norm.cdf(v["b"], v["m"], v["s"]) - _norm.cdf(v["a"], v["m"], v["s"])},
    "c11-g-04": {"P": lambda v: _norm.cdf(v["T"], v["m"], v["s"])},
    "c11-g-10": {"P": lambda v: _norm.sf(0, v["m"], v["s"])},
    "c11-h-01": {"v": lambda v: wstats([40000, 60000, 75000], [0.25, 0.5, 0.25])[1] ** 2},
    "c11-h-02": {"P": lambda v: _norm.cdf(0, 25000, 15000), "q": lambda v: _norm.ppf(0.05, 25000, 15000)},
    "c11-h-03": {"m": lambda v: wstats([pw_u(100000, a, 0.12, 5) for a in (15000, 28000, 40000)], [0.3, 0.5, 0.2])[0]},
    "c11-h-05": {"P": lambda v: _norm.cdf(0, npv_(0.1, [-50000, 22000, 24000, 26000]),
                                          float(np.sqrt(sum((sd / 1.1 ** t) ** 2 for t, sd in ((1, 3000), (2, 5000), (3, 7000))))))},
    "c11-h-06": {"EL": lambda v: 0.6 * 900000 - 0.4 * 250000, "ES": lambda v: 0.6 * 450000 + 0.4 * 50000},
    "c11-h-07": {"P": lambda v: _norm.cdf(0, pw_u(60000, 16000, 0.10, 5), 4000 * pv_(0.10, 5))},
    "c11-h-08": {"Ep": lambda v: 0.6 * max(900000, 450000) + 0.4 * max(-250000, 50000)},
    "c11-i-05": {"P": lambda v: _norm.cdf(0, v["m"], v["s"])},
    "c11-j-02": {**dict(zip(("m", "v"), (lambda f: (lambda v: f()[0], lambda v: f()[1] ** 2))(
                     lambda: wstats([pw_u(140000, r * q - 4000, 0.10, 15) for r in (0.08, 0.11, 0.14) for q in (180000, 220000)],
                                    [pr * pq for pr in (0.3, 0.5, 0.2) for pq in (0.4, 0.6)])))),
                 "pl": lambda v: sum(
                     pr * pq for r, pr in ((0.08, 0.3), (0.11, 0.5), (0.14, 0.2)) for q, pq in ((180000, 0.4), (220000, 0.6))
                     if pw_u(140000, r * q - 4000, 0.10, 15) < 0)},
})


# ---------------------------------------------------------------- chapters 6 and 7: remaining items, from income statements
def project_pw(i, C, W, rev, ops, deps, M=0.0, t=0.0):
    """PW of an after-tax project built line by line: tax on R - O - D each year,
    working capital out at 0 and back at the end, sale taxed on M - book value."""
    n = len(rev)
    flows = [-C - W]
    for k in range(n):
        taxable = rev[k] - ops[k] - deps[k]
        flows.append(rev[k] - ops[k] - t * taxable)
    bv = C - sum(deps)
    flows[-1] += M - t * (M - bv) + W
    return npv_(i, flows)


def loan_interest(L, r, n, equal_principal=False):
    if equal_principal:
        return [(L - k * L / n) * r for k in range(n)]
    return [float(-npf.ipmt(r, k, n, L)) for k in range(1, n + 1)]


CHECKS.update({
    "c06-b-06": {"a%d" % q: (lambda q: lambda v: (v["F"] + v["v"] * q * 1000) / (q * 1000))(q) for q in (1, 5, 10)},
    "c06-b-08": {"inc": lambda v: (v["v"] * v["Q"] * v["g"]) / (v["F"] + v["v"] * v["Q"])},
    "c06-b-10": {"D": lambda v: v["B"] / v["n"], "Dh": lambda v: v["B"] / (v["n"] * v["h"])},
    "c06-b-12": {"g": lambda v: (0.1 * (v["p"] - v["v"]) * v["Q"]) / ((v["p"] - v["v"]) * v["Q"] - v["F"]) if (v["p"] - v["v"]) * v["Q"] > v["F"] else 0.0},
    "c06-c-07": {"m": lambda v: 1 - v["F"] / (v["p"] - v["v"]) / v["Q"]},
    "c06-e-10": {"m1": lambda v: v["b"] * 2001, "m2": lambda v: v["b"] * 4001},
    "c06-f-01": {"keep": lambda v: v["R"] - v["O"]},
    "c06-i-01": {"Q": lambda v: brentq(lambda q: v["p"] * q - v["F"] - v["v"] * q, 0, 1e7)},
    "c06-i-06": {"p%d" % r: (lambda r: lambda v: npv_(r / 100, [v["Ca"]] + [v["Ea"] + v["M"]] * 10) - npv_(r / 100, [v["Cb"]] + [v["Eb"] + v["M"]] * 10))(r) for r in (6, 12)},
    "c08-ex-wc-sales": {"W%d" % k: (lambda k: lambda v: v["w"] * v["S"] * (1 + v["g"]) ** (k - 1))(k) for k in range(1, 5)},
    "c08-b-09": {"c%d" % k: (lambda k: lambda v: (v["R"] - v["O"]) - v["t"] * (v["R"] - v["O"] - db_table(v["C"], 0.4, k)[-1]))(k) for k in (1, 2, 3)},
    "c08-b-14": {"c%d" % k: (lambda k: lambda v: v["R"] * (1 + v["g"]) ** (k - 1) - v["O"] - v["t"] * (v["R"] * (1 + v["g"]) ** (k - 1) - v["O"] - v["C"] / 3))(k) for k in (1, 2, 3)},
    "c08-c-08": {"W%d" % k: (lambda k: lambda v: v["w"] * v["S%d" % k])(k) for k in (1, 2, 3)},
    "c08-d-03": {"PW": lambda v: project_pw(v["i"], v["C"], v["W"], [v["R"]] * 4, [v["O"]] * 4, [v["C"] / 4] * 4, 0, v["t"])},
    "c08-d-18": {"Pm": lambda v: project_pw(v["i"], v["C"], 0, [v["R"]] * int(v["n"]), [v["O"]] * int(v["n"]), [v["C"] / v["n"]] * int(v["n"]), v["M"], v["t"]),
                 "Pp": lambda v: project_pw(v["i"], v["C"], 0, [0.8 * v["R"]] * int(v["n"]), [1.1 * v["O"]] * int(v["n"]), [v["C"] / v["n"]] * int(v["n"]), 0, v["t"]),
                 "Po": lambda v: project_pw(v["i"], v["C"], 0, [1.1 * v["R"]] * int(v["n"]), [0.9 * v["O"]] * int(v["n"]), [v["C"] / v["n"]] * int(v["n"]), 1.5 * v["M"], v["t"])},
    "c08-e-03": {"P": lambda v: v["t"] * npv_(v["i"], [0] + loan_interest(v["L"], v["r"], 3, True))},
    "c08-f-05": {"Aa": lambda v: -float(npf.pmt(v["i"], 5, -project_pw(v["i"], v["Ca"], 0, [0] * 5, [v["Oa"]] * 5, [v["Ca"] / 5] * 5, v["Ma"], v["t"]))),
                 "Ab": lambda v: -float(npf.pmt(v["i"], 5, -project_pw(v["i"], v["Cb"], 0, [0] * 5, [v["Ob"]] * 5, [v["Cb"] / 5] * 5, v["Mb"], v["t"])))},
    "c08-f-09": {"a0": lambda v: aw_life(v["Ca"], 0, [v["Oa"]] * 5, v["i"]), "b0": lambda v: aw_life(v["Cb"], 0, [v["Ob"]] * 5, v["i"]),
                 "a1": lambda v: -float(npf.pmt(v["i"], 5, -project_pw(v["i"], v["Ca"], 0, [0] * 5, [v["Oa"]] * 5, [v["Ca"] / 5] * 5, 0, v["t"]))),
                 "b1": lambda v: -float(npf.pmt(v["i"], 5, -project_pw(v["i"], v["Cb"], 0, [0] * 5, [v["Ob"]] * 5, [v["Cb"] / 5] * 5, 0, v["t"])))},
    "c08-g-01": {"PW": lambda v: project_pw(0.12, 120000, 10000, [90000] * 5, [40000] * 5, [24000] * 5, 15000, 0.2)},
    "c08-g-02": {"d%d" % k: (lambda k: lambda v: ddb_switch(100000, 0, 5)[k - 1])(k) for k in range(1, 5)},
    "c08-g-03": {"P%d" % q: (lambda q: lambda v: project_pw(0.12, 120000, 10000, [90000 * q / 100] * 5, [40000] * 5, [24000] * 5, 15000, 0.2))(q) for q in (80, 90, 100, 110)},
    "c08-g-05": {"Psl": lambda v: 0.2 * npv_(0.1, [0] + [20000] * 5), "Pdd": lambda v: 0.2 * npv_(0.1, [0] + ddb_switch(100000, 0, 5)),
                 "Psy": lambda v: 0.2 * npv_(0.1, [0] + [syd(100000, 0, 5, y) for y in range(1, 6)])},
    "c08-g-06": {"I%d" % k: (lambda k: lambda v: loan_interest(60000, 0.08, 4)[k - 1])(k) for k in range(1, 5)},
    "c08-g-07": {"W2": lambda v: 0.15 * 65000},
    "c08-g-08": {"rb": lambda v: rate_(5, 30000, 80000), "ra": lambda v: rate_(5, 30000 - 0.2 * (30000 - 16000), 80000)},
    "c08-h-08": {"a": lambda v: v["Sv"] - v["t"] * v["Sv"]},
    "c08-l-11": {"B20": lambda v: project_pw(v["i"], v["C"], 0, [0] * int(v["n"]), [0] * int(v["n"]), [v["C"] / v["n"]] * int(v["n"]), 0, 0.2),
                 "L20": lambda v: npv_(v["i"], [0] + [-v["L"] * 0.8] * int(v["n"])), "L0": lambda v: npv_(v["i"], [0] + [-v["L"]] * int(v["n"]))},
})


# ---------------------------------------------------------------- chapters 12 and 13: remaining items, from cash flow lists
def pw_list(i, flows):
    return npv_(i, flows)


CHECKS.update({
    "c13-d-04": {"Dmax": lambda v: brentq(lambda d: (v["PB"] - d) / v["PC"] - 1, 0, v["PB"])},
    "c13-e-05": {"r": lambda v: brentq(lambda r: (v["B"] - v["M"]) / r - v["I"], 1e-6, 10)},
    "c13-f-02": {"rX": lambda v: pw_list(v["i"], [0] + [170000] * 25) / pw_list(v["i"], [1500000] + [40000] * 25),
                 "dYX": lambda v: pw_list(v["i"], [0] + [70000] * 25) / pw_list(v["i"], [800000] + [10000] * 25),
                 "rY": lambda v: pw_list(v["i"], [0] + [240000] * 25) / pw_list(v["i"], [2300000] + [50000] * 25)},
    "c13-f-11": {"Nb": lambda v: max(0, v["B1"] - v["C1"], v["B2"] - v["C2"], v["B3"] - v["C3"])},
    "c13-f-12": {"ra": lambda v: pw_list(v["i"], [0] + [95000] * 20) / pw_list(v["i"], [600000] + [30000] * 20),
                 "dba": lambda v: pw_list(v["i"], [0] + [30000] * 20) / pw_list(v["i"], [300000] + [-5000] * 20),
                 "rb": lambda v: pw_list(v["i"], [0] + [125000] * 20) / pw_list(v["i"], [900000] + [25000] * 20)},
    "c13-h-01": {"r4": lambda v: pw_list(0.04, [0] + [330000] * 30) / pw_list(0.04, [3000000] + [80000] * 30),
                 "r8": lambda v: pw_list(0.08, [0] + [330000] * 30) / pw_list(0.08, [3000000] + [80000] * 30),
                 "x": lambda v: brentq(lambda r: pw_list(r, [0] + [330000] * 30) - pw_list(r, [3000000] + [80000] * 30), 0.001, 0.5)},
    "c13-h-02": {"N" + a: (lambda B, I, M: lambda v: pw_list(0.06, [-I] + [B - M] * 30))(B, I, M)
                 for a, B, I, M in (("A", 480000, 4000000, 120000), ("B", 630000, 5500000, 150000), ("C", 760000, 7500000, 180000))},
    "c13-h-04": {"r2": lambda v: pw_list(0.05, [0] + [2 * 40000 * 300 * 10 / 60] * 30) / pw_list(0.05, [25000000] + [400000] * 30),
                 "r8": lambda v: pw_list(0.05, [0] + [8 * 40000 * 300 * 10 / 60] * 30) / pw_list(0.05, [25000000] + [400000] * 30),
                 "w": lambda v: brentq(lambda w: pw_list(0.05, [0] + [w * 2000000] * 30) - pw_list(0.05, [25000000] + [400000] * 30), 0.01, 100)},
    "c13-h-05": {"R": lambda v: pw_list(0.06, [0] + [200000 * 1.03 ** k for k in range(25)]) / pw_list(0.06, [2500000] + [50000] * 25)},
    "c13-h-08": {"x": lambda v: brentq(lambda r: pw_list(r, [0] + [650000] * 40) - pw_list(r, [8000000] + [100000] * 40), 0.001, 0.5)},
    "c13-j-02": {"rA": lambda v: pw_list(0.04, [0] + [820000] * 40) / pw_list(0.04, [9000000] + [260000] * 40),
                 "dBA": lambda v: pw_list(0.04, [0] + [260000] * 40) / pw_list(0.04, [3500000] + [40000] * 40),
                 "dCB": lambda v: pw_list(0.04, [0] + [150000] * 40) / pw_list(0.04, [3500000] + [30000] * 40),
                 "dCA": lambda v: pw_list(0.04, [0] + [410000] * 40) / pw_list(0.04, [7000000] + [70000] * 40)},
    "c14-g-02": {"ws": lambda v: brentq(lambda w: (1 - w) * 1 - w * 1, 0, 1)},
    "c14-g-07": {"s%d" % k: (lambda k: lambda v: (max(v["P1"], v["P2"], v["P3"]) - v["P%d" % k]) /
                             (max(v["P1"], v["P2"], v["P3"]) - min(v["P1"], v["P2"], v["P3"])))(k) for k in (1, 2, 3)},
})


# ---------------------------------------------------------------- chapter 8: remaining items, year by year
def actual(base, g, k):
    """Amount in year k at today's prices base, rising by g a year, one year at a time."""
    x = base
    for _ in range(int(k)):
        x *= 1 + g
    return x


def deflate(a, f, k):
    x = a
    for _ in range(int(k)):
        x /= 1 + f
    return x


CHECKS.update({
    "c09-b-06": {"R": lambda v: deflate(v["A"], v["f"], v["k"] - v["b"])},
    "c09-b-12": {**{"S%d" % k: (lambda k: lambda v: v["S"] * np.prod([1 + v["s%d" % j] for j in range(1, k + 1)]))(k) for k in (1, 2, 3)},
                 **{"R%d" % k: (lambda k: lambda v: deflate(v["S"] * np.prod([1 + v["s%d" % j] for j in range(1, k + 1)]), v["f"], k))(k) for k in (1, 2, 3)}},
    "c09-c-09": {"m1": lambda v: brentq(lambda m: (1 + m) / (1 + v["f1"]) - 1 - v["ir"], -0.5, 2),
                 "m2": lambda v: brentq(lambda m: (1 + m) / (1 + v["f2"]) - 1 - v["ir"], -0.5, 2)},
    "c09-e-03": {"e%d" % k: (lambda k: lambda v: actual(v["E"], v["g"], k))(k) for k in range(1, 5)},
    "c09-e-07": {"T": lambda v: sum(v["M"] * s * actual(1, v["g"], k) for k, s in ((1, 0.3), (2, 0.5), (3, 0.2)))},
    "c09-f-09": {"W%d" % k: (lambda k: lambda v: actual(v["W"], v["f"], k))(k) for k in (1, 2)},
    "c09-f-10": {"R": lambda v: deflate(v["A"], v["f"], v["n"]), "x": lambda v: 1 - deflate(1, v["f"], v["n"])},
    "c09-f-12": {"s0": lambda v: v["t"] * npv_(v["ir"], [0] + [v["C"] / 4] * 4),
                 "s1": lambda v: v["t"] * npv_((1 + v["ir"]) * (1 + v["f"]) - 1, [0] + [v["C"] / 4] * 4),
                 "d0": lambda v: v["t"] * npv_(v["ir"], [0] + ddb_switch(v["C"], 0, 4)),
                 "d1": lambda v: v["t"] * npv_((1 + v["ir"]) * (1 + v["f"]) - 1, [0] + ddb_switch(v["C"], 0, 4))},
    "c09-g-10": {"P%s" % nm: (lambda r: lambda v: npv_(v["idn"], [-v["C"]] + [v["U"] * actual(v["e0"], r, k) - v["O"] for k in (1, 2, 3)]))(r)
                 for nm, r in (("m", -0.02), ("0", 0.0), ("p", 0.02))},
    "c09-h-01": {"Pr": lambda v: npv_(v["ir"], [-v["C"]] + [deflate(a, v["f"], k + 1) for k, a in enumerate([12000, 13000, 14500, 15000, 16500])]),
                 "Pm": lambda v: npv_((1 + v["ir"]) * (1 + v["f"]) - 1, [-v["C"], 12000, 13000, 14500, 15000, 16500])},
    "c09-h-03": {"fa": lambda v: float(np.prod([b / a for a, b in zip([100, 103.2, 108.9, 112.0, 118.5], [103.2, 108.9, 112.0, 118.5, 121.3])]) ** 0.2 - 1)},
    "c09-h-04": {"fa": lambda v: brentq(lambda r: 100 * (1 + r) ** 5 - 121.3, 0, 1)},
    "c09-h-05": {"a%d" % k: (lambda k: lambda v: actual(10000, 0.06, k))(k) for k in (1, 2, 3)},
    "c09-h-06": {"P": lambda v: npv_(0.13, [-70000] + [actual(60000, 0.05, k) - actual(18000, 0.10, k) - actual(12000, 0.04, k) for k in range(1, 5)])},
    "c09-h-07": {"q%d" % j: (lambda r: lambda v: npv_(0.12, [-70000 * 0.71] + [40000 * actual(0.71, r, k) - 9000 for k in (1, 2, 3)]))(r)
                 for j, r in enumerate((-0.04, -0.02, 0.0, 0.02, 0.04), 1)},
    "c09-i-04": {"R": lambda v: deflate(v["A"], v["f"], v["k"])},
})


# ---------------------------------------------------------------- chapters 9, 10, 11: remaining items
def keep_cost_after_tax(M, B, O, n, i, t):
    """Annual cost of keeping a defender after tax: the sale given up (net of the tax
    on the gain or loss), its operating cost after tax, less the depreciation shield."""
    sale_given_up = M - t * (M - B)
    return float(npf.pmt(i, n, -sale_given_up)) + O * (1 - t) - t * B / n


def buy_cost_after_tax(C, O, n, i, t):
    return float(npf.pmt(i, n, -C)) + O * (1 - t) - t * C / n


def bond_price(coupon, face, n, y):
    return npv_(y, [0] + [coupon] * (n - 1) + [coupon + face])


def ytm(n, coupon, face, price):
    return brentq(lambda y: bond_price(coupon, face, n, y) - price, -0.5, 1)


def evpi_two(p, G, L):
    return p * max(G, 0) + (1 - p) * max(L, 0) - max(p * G + (1 - p) * L, 0)


def capm(rf, beta, rm):
    return rf + beta * (rm - rf)


def wacc_mm(wd, kd, ku, t):
    ke = ku + (ku - kd) * wd / (1 - wd) * (1 - t)
    return ke, wd * kd * (1 - t) + (1 - wd) * ke


CHECKS.update({
    "c10-g-10": {"d0": lambda v: keep_cost_after_tax(v["M"], v["B"], v["Od"], v["n"], v["i"], 0) - buy_cost_after_tax(v["C"], v["Oc"], v["n"], v["i"], 0) + 0 * v["B"] / v["n"],
                 "d1": lambda v: keep_cost_after_tax(v["M"], v["B"], v["Od"], v["n"], v["i"], 0.25) - buy_cost_after_tax(v["C"], v["Oc"], v["n"], v["i"], 0.25)},
    "c10-h-05": {"Ad": lambda v: keep_cost_after_tax(9000, 15000, 12000, 5, 0.1, 0.2), "Ac": lambda v: buy_cost_after_tax(40000, 5000, 5, 0.1, 0.2)},
    "c10-h-06": {"n%d" % k: (lambda k: lambda v: 9000 * 0.88 ** (k - 1) - (2500 + 600 * (k - 1)) + 20000 * 0.8 ** k - 20000 * 0.8 ** (k - 1) * 1.1)(k) for k in (1, 2, 3)},
    "c11-f-03": {"z": lambda v: v["V"] - v["S"]},
    "c11-i-09": {"V": lambda v: evpi_two(v["p"], v["G"], v["L"])},
    "c12-ex-risk-class": {"m%d" % k: (lambda r: lambda v: v["W"] + r)(r) for k, r in ((1, 0), (2, 0.03), (3, 0.06))},
    "c12-h-01": {"y%d" % k: (lambda pr: lambda v: ytm(10, 70, 1000, pr))(pr) for k, pr in enumerate((900, 950, 1000, 1050, 1100), 1)},
    "c12-h-02": {**{"e%d" % k: (lambda k: lambda v: wacc_mm(k / 10, 0.06 + 0.1 * (k / 10) ** 2, 0.12, 0.2)[0])(k) for k in (3, 4, 5)},
                 **{"w%d" % k: (lambda k: lambda v: wacc_mm(k / 10, 0.06 + 0.1 * (k / 10) ** 2, 0.12, 0.2)[1])(k) for k in (3, 4, 5)}},
    "c12-h-03": {"kr": lambda v: 1.40 * 1.05 / 28 + 0.05, "kn": lambda v: 1.40 * 1.05 / (28 * (1 - 0.06)) + 0.05,
                 "kc": lambda v: capm(0.04, 1.15, 0.105)},
    "c12-h-05": {"A": lambda v: float(npf.pmt(0.08, 5, -300000)),
                 "E1": lambda v: 148800 - float(npf.pmt(0.08, 5, -300000)) + 0.2 * float(-npf.ipmt(0.08, 1, 5, 300000))},
    "c12-h-06": {"w1": lambda v: 0.3 * 0.07 * 0.8 + 0.7 * capm(0.04, 1.0, 0.10), "w2": lambda v: 0.3 * 0.07 * 0.8 + 0.7 * capm(0.04, 2.0, 0.10)},
    "c12-h-07": {"a6": lambda v: bond_price(80, 1000, 15, 0.06), "a12": lambda v: bond_price(80, 1000, 15, 0.12),
                 "b6": lambda v: bond_price(80, 1000, 3, 0.06), "b12": lambda v: bond_price(80, 1000, 3, 0.12)},
})


# ---------------------------------------------------------------- chapters 1, 2, 3: remaining items, with numpy_financial and loops
def fv1(P, i, n):
    return float(npf.fv(i, n, 0, -P))


def pv1(F, i, n):
    return float(npf.pv(i, n, 0, -F))


def pmt(P, i, n):
    return float(npf.pmt(i, n, -P))


def nper(i, A, P):
    return float(npf.nper(i, A, -P))


def eff(r, m):
    return (1 + r / m) ** m - 1


def balance_after(P, i, A, k):
    b = P
    for _ in range(int(k)):
        b = b * (1 + i) - A
    return b


def disc_cum(C, flows, i):
    out, s = [], -C
    for k, x in enumerate(flows, 1):
        s += x / (1 + i) ** k
        out.append(s)
    return out


CHECKS.update({
    "c01-ex-excel-sign": {"F": lambda v: -float(npf.fv(v["i"], v["n"], 0, v["P"]))},
    "c01-ex-any-year": {"PB": lambda v: pv1(v["B"], v["i"], v["n"]), "FA_": lambda v: fv1(v["A"], v["i"], v["n"])},
    "c01-b-14": {**{"S%d" % n: (lambda n: lambda v: v["P"] + v["P"] * v["i"] * n)(n) for n in (2, 5, 10)},
                 **{"C%d" % n: (lambda n: lambda v: fv1(v["P"], v["i"], n))(n) for n in (2, 5, 10)}},
    "c01-c-15": {"F%d" % n: (lambda n: lambda v: fv1(v["P"], v["i"], n))(n) for n in (5, 10, 20)},
    "c01-d-09": {"a": lambda v: sum(c * 1.07 ** (3 - y) for y, c in ((0, v["c0"]), (1, v["c1"]), (2, v["c2"]), (5, v["c5"]), (6, v["c6"]), (7, v["c7"]), (9, v["c9"]))),
                 "b": lambda v: sum(c * 1.09 ** (3 - y) for y, c in ((0, v["c0"]), (1, v["c1"]), (2, v["c2"]), (5, v["c5"]), (6, v["c6"]), (7, v["c7"]), (9, v["c9"])))},
    "c01-d-10": {"X": lambda v: brentq(lambda x: pv1(x, v["i"], v["a"]) + pv1(x, v["i"], v["b"]) - v["L"], 0, 10 * v["L"])},
    "c01-d-24": {"P0": lambda v: pv1(v["B"], v["i"], v["n"]), "Fn": lambda v: fv1(v["A"], v["i"], v["n"])},
    "c01-e-03": {"n": lambda v: float(npf.nper(v["i"], 0, -v["P"], v["F"])), "k": lambda v: next(k for k in range(1, 500) if fv1(v["P"], v["i"], k) >= v["F"] - 1e-9)},
    "c01-e-10": {"n%d" % m: (lambda m: lambda v: float(npf.nper(v["i"], 0, -1, m)))(m) for m in (2, 4, 8)},
    "c01-e-12": {"d": lambda v: float(npf.nper(v["i1"], 0, -1, 2)) - float(npf.nper(v["i2"], 0, -1, 2))},
    "c01-e-14": {"n": lambda v: float(npf.nper(v["i"], 0, -v["P"], v["F"])), "m": lambda v: float(npf.nper(2 * v["i"], 0, -v["P"], v["F"]))},
    "c01-f-01": {"F%d" % n: (lambda n: lambda v: balance_after(v["P"], v["i"], 0, n))(n) for n in (10, 20, 30)},
    "c01-f-02": {"a": lambda v: fv1(v["P"], 0.04, 10), "b": lambda v: fv1(v["P"], 0.08, 10), "c": lambda v: fv1(v["P"], 0.12, 10)},
    "c01-f-03": {"F": lambda v: balance_after(v["P"], v["i"], 0, 10)},
    "c01-f-04": {"n%d" % r: (lambda r: lambda v: float(npf.nper(r / 100, 0, -1, 2)))(r) for r in (5, 10, 15)},
    "c01-f-06": {"i%d" % n: (lambda n: lambda v: float(npf.rate(n, 0, -v["P"], v["F"])))(n) for n in (5, 8, 12)},
    "c01-f-07": {"a": lambda v: pv1(v["F"], 0.05, 5), "b": lambda v: pv1(v["F"], 0.10, 5), "c": lambda v: pv1(v["F"], 0.05, 10), "d": lambda v: pv1(v["F"], 0.10, 10)},
    "c01-f-09": {"s30": lambda v: v["P"] + v["P"] * 0.08 * 30, "c30": lambda v: balance_after(v["P"], 0.08, 0, 30)},
    "c01-g-04": {"n": lambda v: float(npf.nper(v["i"], 0, -1, 2))},
    "c02-b-04": {"I1": lambda v: float(-npf.ipmt(v["i"], 1, v["n"], v["P"])), "Q1": lambda v: float(-npf.ppmt(v["i"], 1, v["n"], v["P"])),
                 "I2": lambda v: float(-npf.ipmt(v["i"], 2, v["n"], v["P"])), "Q2": lambda v: float(-npf.ppmt(v["i"], 2, v["n"], v["P"]))},
    "c02-b-07": {"I1": lambda v: sum(-npf.ipmt(v["i"], k, v["a"], v["P"]) for k in range(1, int(v["a"]) + 1)),
                 "I2": lambda v: sum(-npf.ipmt(v["i"], k, v["b"], v["P"]) for k in range(1, int(v["b"]) + 1))},
    "c02-c-04": {"F%d" % n: (lambda n: lambda v: float(npf.fv(v["i"], n, -v["A"], 0)))(n) for n in (10, 20, 30)},
    "c02-e-10": {"Pu": lambda v: npv_(v["i"], [0] + [v["A1"] + k * v["G"] for k in range(int(v["n"]))]),
                 "Pd": lambda v: npv_(v["i"], [0] + [v["A1"] - k * v["G"] for k in range(int(v["n"]))])},
    "c02-e-14": {"P": lambda v: npv_(v["i"], [0] + [v["A1"] + k * v["G"] for k in range(int(v["n"]))])},
    "c02-f-05": {"P": lambda v: npv_(v["i"], [0] + [v["A1"] * (1 + v["g"]) ** k for k in range(int(v["n"]))])},
    "c02-g-01": {"B%d" % k: (lambda k: lambda v: balance_after(v["P"], v["i"], pmt(v["P"], v["i"], 5), k))(k) for k in range(1, 5)},
    "c02-g-02": {"I3": lambda v: float(-npf.ipmt(v["i"], 3, 5, v["P"])), "Q3": lambda v: float(-npf.ppmt(v["i"], 3, 5, v["P"]))},
    "c02-g-03": {"a": lambda v: pmt(v["P"], 0.06, 5), "b": lambda v: pmt(v["P"], 0.06, 10), "c": lambda v: pmt(v["P"], 0.10, 5), "d": lambda v: pmt(v["P"], 0.10, 10)},
    "c02-g-04": {"F": lambda v: -balance_after(0, v["i"], v["A"], 20)},
    "c02-g-05": {"P": lambda v: npv_(v["i"], [0] + [v["A1"] + k * v["G"] for k in range(int(v["n"]))])},
    "c02-g-06": {"n": lambda v: nper(v["i"], v["A"], v["P"])},
    "c02-g-08": {"P": lambda v: npv_(v["i"], [0] + [v["A1"] * (1 + v["g"]) ** k for k in range(int(v["n"]))])},
    "c02-g-09": {k: (lambda n: lambda v: pmt(v["P"], v["i"], n) * n - v["P"])(n) for k, n in (("a", 10), ("b", 15), ("c", 20), ("d", 25))},
    "c02-g-10": {"Aext": lambda v: brentq(lambda a: balance_after(balance_after(v["L"], v["i"], pmt(v["L"], v["i"], v["n"]) / 2, 2), v["i"], a, v["n"] - 2), 0, v["L"])},
    "c03-ex-nominal-concept": {"e%d" % m: (lambda m: lambda v: eff(v["r"], m))(m) for m in (2, 4, 12, 365)},
    "c03-ex-continuous": {"ec": lambda v: math.exp(v["r"]) - 1},
    "c03-ex-three-projects": {"N%d" % k: (lambda k, c: lambda v: npv_(v["i"], [-c] + [v["R%d" % k]] * 10))(k, c) for k, c in ((1, 100000), (2, 150000), (3, 200000))},
    "c03-b-14": {"m": lambda v: nper(v["r"] / 12, v["A"], v["P"])},
    "c03-b-15": {"e%d" % m: (lambda m: lambda v: eff(v["r"], m))(m) for m in (2, 4, 12, 365)},
    "c03-b-20": {"ec": lambda v: math.exp(v["r"]) - 1, "e12": lambda v: eff(v["r"], 12)},
    "c03-b-21": {"r": lambda v: brentq(lambda r: eff(r, 12) - v["ia"], 0, 1)},
    "c03-b-22": {"e1": lambda v: eff(v["r1"], 12), "e2": lambda v: eff(v["r2"], 4)},
    "c03-c-06": {"S": lambda v: brentq(lambda S: npv_(v["i"], [-v["C"]] + [v["R"]] * (int(v["n"]) - 1) + [v["R"] + S]), -1e7, 1e7)},
    "c03-c-08": {"p%d" % r: (lambda r: lambda v: npv_(r / 100, [-v["C"]] + [v["R"]] * int(v["n"])))(r) for r in (6, 10, 14, 18)},
    "c03-d-09": {"p%d" % r: (lambda r: lambda v: npv_(r / 100, [-v["C"]] + [v["k"]] * int(v["n"])))(r) for r in (5, 10, 15)},
    "c03-d-10": {"N%d" % k: (lambda c, a: lambda v: npv_(v["i"], [-c] + [a] * 6))(c, a) for k, c, a in ((1, 50000, 14000), (2, 80000, 21000), (3, 30000, 8000), (4, 100000, 25000))},
    "c03-e-01": {"Pa": lambda v: -npv_(v["i"], [-v["Ca"], -v["Oa"], -v["Oa"] - v["Ca"], -v["Oa"], -v["Oa"] - v["Ca"], -v["Oa"], -v["Oa"]]),
                 "Pb": lambda v: -npv_(v["i"], [-v["Cb"], -v["Ob"], -v["Ob"], -v["Ob"] - v["Cb"], -v["Ob"], -v["Ob"], -v["Ob"]])},
    "c03-e-05": {"M": lambda v: brentq(lambda M: -npv_(v["i"], [-v["Ca"]] + [-v["Oa"]] * (int(v["T"]) - 1) + [-v["Oa"] + M])
                                        - (-npv_(v["i"], [-v["Cb"]] + [-v["Ob"]] * (int(v["T"]) - 1) + [-v["Ob"] + v["Sb"]])), -1e7, 1e7)},
    "c03-e-10": {"P1x": lambda v: npv_(v["i"], [-v["C1"]] + [v["R1"]] * 4 + [v["R1"] - v["C1"]] + [v["R1"]] * 5)},
    "c03-f-06": {"S": lambda v: brentq(lambda S: npv_(v["i"], [-v["C"]] + [v["R"]] * (int(v["n"]) - 1) + [v["R"] + S]), -1e7, 1e7)},
    "c03-f-10": {"a%d" % r: (lambda r: lambda v: pmt(v["C"], r / 100, v["n"]))(r) for r in (5, 10, 15)},
    "c03-f-11": {"a%d" % r: (lambda r: lambda v: -float(npf.pmt(r / 100, v["n"], npv_(r / 100, [-v["C"]] + [v["R"]] * (int(v["n"]) - 1) + [v["R"] + v["S"]]))))(r) for r in (6, 10, 14)},
    "c03-h-04": {"n": lambda v: nper(v["i"], v["R"], v["C"])},
    "c03-h-07": {"k%d" % k: (lambda k: lambda v: disc_cum(v["C"], [v["A1"] + j * v["G"] for j in range(6)], v["i"])[k - 1])(k) for k in range(1, 7)},
    "c03-i-01": {"PW": lambda v: npv_(v["i"], [-v["c0"], v["c1"], v["c2"], v["c3"], v["c4"], v["c5"]]),
                 "wrong": lambda v: npv_(v["i"], [0, -v["c0"], v["c1"], v["c2"], v["c3"], v["c4"], v["c5"]])},
    "c03-i-02": {"p%d" % r: (lambda r: lambda v: npv_(r / 100, [-v["C"]] + [v["R"]] * (int(v["n"]) - 1) + [v["R"] + v["S"]]))(r) for r in (4, 8, 12, 16, 20)},
    "c03-i-03": {"A": lambda v: pmt(v["P"], v["r"] / 12, 12 * v["y"]), "B12": lambda v: balance_after(v["P"], v["r"] / 12, pmt(v["P"], v["r"] / 12, 12 * v["y"]), 12),
                 "I1": lambda v: sum(-npf.ipmt(v["r"] / 12, k, 12 * v["y"], v["P"]) for k in range(1, 13))},
    "c03-i-04": {"Aa": lambda v: float(npf.pmt(v["i"], 4, npv_(v["i"], [-18000] + [-4000] * 3 + [-4000 + 2000]))),
                 "Ab": lambda v: float(npf.pmt(v["i"], 6, npv_(v["i"], [-30000] + [-3000] * 5 + [-3000 + 4000]))),
                 "Ac": lambda v: float(npf.pmt(v["i"], 9, npv_(v["i"], [-45000] + [-2200] * 8 + [-2200 + 6000])))},
    "c03-i-05": {"e": lambda v: eff(v["r"], 12), "back": lambda v: brentq(lambda r: eff(r, 12) - eff(v["r"], 12), 0, 1)},
    "c03-i-06": {"r8": lambda v: float(npf.pmt(0.08, v["n"], npv_(0.08, [-v["C"]] + [0] * (int(v["n"]) - 1) + [v["S"]]))),
                 "r12": lambda v: float(npf.pmt(0.12, v["n"], npv_(0.12, [-v["C"]] + [0] * (int(v["n"]) - 1) + [v["S"]])))},
    "c03-i-07": {"k%d" % k: (lambda k: lambda v: disc_cum(v["C"], [v["A1"] + j * v["G"] for j in range(8)], v["i"])[k - 1])(k) for k in range(1, 9)},
    "c03-i-09": {"PW": lambda v: -v["C"] + sum(v["rent"] / (1 + v["ia"]) ** (m / 12) for m in range(1, 121)) + v["S"] / (1 + v["ia"]) ** 10},
    "c03-i-10": {"c%d" % r: (lambda r: lambda v: v["C"] + v["M"] / (r / 100) + v["R"] / ((1 + r / 100) ** v["k"] - 1))(r) for r in (4, 6, 8)},
})


# ---- chapter 6: cost-driven design optimization. The optimum is found by a
# numerical search on the cost function itself, not by the square-root formula.
def argmin(f, lo, hi):
    """Lowest point of a smooth one-variable cost: where its numerical slope,
    taken from the cost function alone, changes sign. A direct search of a flat
    minimum stops at about 1e-8; the slope's root is exact to rounding."""
    from scipy.optimize import brentq
    slope = lambda x: (f(x * (1 + 1e-6)) - f(x * (1 - 1e-6))) / (2e-6 * x)
    if slope(hi) <= 0:                           # still falling at the upper limit
        return hi
    return brentq(slope, lo, hi, xtol=1e-14, rtol=1e-15)


def cheapest(f, sizes):
    return min(sizes, key=f)


CHECKS.update({
    "c06-ex-opt-speed": {
        "v": lambda v: argmin(lambda x: v["a"] * x + v["b"] / x, 1, 2000),
        "vc": lambda v: argmin(lambda x: v["a"] * x + v["b"] / x, 1, v["L"]),
        "Tc": lambda v: (lambda x: v["a"] * x + v["b"] / x + v["k"])(argmin(lambda x: v["a"] * x + v["b"] / x, 1, v["L"]))},
    "c06-ex-opt-insul": {
        "X": lambda v: argmin(lambda x: v["P"] * pmt(1, v["i"], v["n"]) * x + v["b"] / x, 0.01, 100),
        "best": lambda v: cheapest(lambda x: v["P"] * pmt(1, v["i"], v["n"]) * x + v["b"] / x,
                                   [2.5 * k for k in range(1, 41)])},
    "c06-ex-opt-eoq": {
        "Q": lambda v: argmin(lambda q: v["D"] * v["S"] / q + v["h"] * q / 2, 1, 1e6),
        "Tm": lambda v: v["D"] * v["S"] / (v["D"] / 12) + v["h"] * v["D"] / 24},
    "c06-o-01": {"X": lambda v: argmin(lambda x: v["a"] * x + v["b"] / x, 0.01, 1e5),
                 "T": lambda v: (lambda x: v["a"] * x + v["b"] / x + v["k"])(argmin(lambda x: v["a"] * x + v["b"] / x, 0.01, 1e5))},
    "c06-o-02": {"v1": lambda v: argmin(lambda x: v["a"] * (1 + v["r"]) * x + v["b"] / x, 1, 2000)},
    "c06-o-03": {"D": lambda v: 1000 * ((v["a"] * v["L"] + v["b"] / v["L"]) -
                                       min(v["a"] * x + v["b"] / x for x in [argmin(lambda y: v["a"] * y + v["b"] / y, 1, 2000)]))},
    "c06-o-04": {"best": lambda v: cheapest(lambda x: v["P"] * pmt(1, v["i"], v["n"]) * x + v["b"] / x,
                                            [2.5 * k for k in range(1, 41)])},
    "c06-o-05": {"Q": lambda v: argmin(lambda q: v["D"] * v["S"] / q + v["h"] * q / 2, 1, 1e6)},
    "c06-o-06": {"Tm": lambda v: v["D"] * v["S"] * v["m"] / v["D"] + v["h"] * v["D"] / v["m"] / 2},
    "c06-o-07": {"best": lambda v: cheapest(lambda x: v["c"] * pmt(1, v["i"], v["n"]) * x + v["b"] / x, [35, 50, 70, 95])},
    "c06-o-08": {"e": lambda v: (lambda a, b, xs: (a * v["r"] * xs + b / (v["r"] * xs)) / (a * xs + b / xs) - 1)(
        3.0, 12.0, argmin(lambda x: 3.0 * x + 12.0 / x, 0.01, 100))},
    "c06-o-10": {"X": lambda v: argmin(lambda x: v["c"] * x ** 2 + v["b"] / x, 0.01, 1e4)},
})


# ---- chapter 7: unit cost estimating. Labor is worked in hours, material by
# following a batch of 1,000 good parts, and sheets by placing parts row by row.
def lab_hours(OT, R, al):
    return OT / 60 * R * (1 + al)


def batch_material(Wn, h, r, p, ps, good=1000):
    started = good / (1 - r)                      # parts made to get `good` accepted ones
    bought = started * Wn / (1 - h)
    scrap = bought - good * Wn
    return bought / good, (bought * p - scrap * ps) / good


def place(L, W, a, b):
    best = 0
    for x, y in ((a, b), (b, a)):
        cols = 0
        while (cols + 1) * x <= L + 1e-12:
            cols += 1
        rows = 0
        while (rows + 1) * y <= W + 1e-12:
            rows += 1
        best = max(best, cols * rows)
    return best


CHECKS.update({
    "c07-ex-labor": {
        "ST": lambda v: lab_hours(v["OT"], v["R"], v["al"]) * 60,
        "cu": lambda v: lab_hours(v["OT"], v["R"], v["al"]) / v["e"] * v["w"] * (1 + v["f"]),
        "n": lambda v: 8 / (lab_hours(v["OT"], v["R"], v["al"]) / v["e"])},
    "c07-ex-sampling": {"cp": lambda v: v["w"] * (1 + v["f"]) * v["N"] / v["k"]},
    "c07-ex-material": {"Wb": lambda v: batch_material(v["Wn"], v["h"], v["r"], v["p"], v["ps"])[0],
                        "cost": lambda v: batch_material(v["Wn"], v["h"], v["r"], v["p"], v["ps"])[1]},
    "c07-ex-nesting": {"n": lambda v: place(v["L"], v["W"], v["a"], v["b"]),
                       "c": lambda v: v["P"] / place(v["L"], v["W"], v["a"], v["b"])},
    "c07-ex-product": {"price": lambda v: (v["m"] + v["l"] * (1 + v["oh"])) * (1 + v["mk"]),
                       "v": lambda v: v["m"] + v["l"] + v["vo"] * v["oh"] * v["l"]},
    "c07-b-01": {"ST": lambda v: lab_hours(v["OT"], v["R"], v["al"]) * 60},
    "c07-b-02": {"cu": lambda v: v["ST"] / 60 * v["w"] * (1 + v["f"])},
    "c07-b-03": {"c2": lambda v: v["ST"] / 60 / v["e"] * v["w"] * (1 + v["f"])},
    "c07-b-04": {"cp": lambda v: v["w"] * (1 + v["f"]) * v["N"] / v["k"]},
    "c07-b-05": {"days": lambda v: v["Q"] * (v["ST"] / 60) / v["e"] / v["h"]},
    "c07-b-06": {"L": lambda v: v["Q"] * lab_hours(v["OT"], v["R"], v["al"]) / v["e"] * v["w"] * (1 + v["f"])},
    "c07-c-01": {"Wg": lambda v: batch_material(v["Wn"], v["h"], 0, 1, 0)[0]},
    "c07-c-02": {"c": lambda v: batch_material(v["Wn"], v["h"], v["r"], v["p"], 0)[1]},
    "c07-c-03": {"c1": lambda v: batch_material(v["Wn"], v["h"], v["r"], v["p"], v["ps"])[1]},
    "c07-c-04": {"n": lambda v: place(v["L"], v["W"], v["a"], v["b"])},
    "c07-c-05": {"C": lambda v: batch_material(v["Wn"], v["h"], v["r"], v["p"], 0, good=v["Q"])[1] * v["Q"]},
    "c07-c-06": {"s": lambda v: batch_material(v["Wn"], v["h"], v["r"], v["p"], 0)[1] -
                               batch_material(v["Wn"], v["h2"], v["r"], v["p"], 0)[1]},
    "c07-d-01": {"price": lambda v: (v["m"] + v["l"] * (1 + v["oh"])) * (1 + v["mk"])},
    "c07-d-02": {"uc": lambda v: v["m"] + v["l"] + v["OH"] * v["Ho"] / v["H"]},
    "c07-d-03": {"Q": lambda v: v["F"] / (v["p"] - (v["m"] + v["l"] + v["vo"] * v["o"]))},
    "c07-d-04": {"price": lambda v: (batch_material(v["Wn"], v["h"], v["r"], v["pm"], 0)[1] +
                                     (1 + v["oh"]) * v["ST"] / 60 / v["e"] * v["w"] * (1 + v["f"])) * (1 + v["mk"])},
    "c07-f-01": {"c40": lambda v: batch_material(v["Wn"], 0.40, v["r"], v["p"], v["ps"])[1]},
})


def lc_sum(K, s, a, b):
    """Learning-curve hours for units a..b, unit model."""
    return sum(K * u ** math.log2(s) for u in range(a, b + 1))


def bar_parts(Lb, Lp, k):
    n, used = 0, 0
    while used + Lp <= Lb + 1e-9:
        n += 1
        used += Lp + k
    return n


CHECKS.update({
    "c07-b-07": {"cl": lambda v: lab_hours(v["S1"] + v["S2"] + v["S3"], 1, 0) / v["e"] * v["w"] * (1 + v["f"])},
    "c07-b-08": {"n": lambda v: math.ceil(v["D"] * v["ST"] / 60 / v["e"] / v["H"] - 1e-9)},
    "c07-b-09": {"L": lambda v: (v["C"] + (v["Q"] * v["ST"] / 60 / v["e"] - v["C"]) * v["k"]) * v["w"] * (1 + v["f"])},
    "c07-b-10": {"ST": lambda v: lab_hours(v["T"] * (1 - v["p"]) / v["Q"], v["R"], v["al"]) * 60},
    "c07-b-11": {"mx": lambda v: (v["S1"] - v["S2"]) / v["S2"] * v["w"] * (1 + v["f"]),
                 "c2": lambda v: v["S2"] / 60 * v["w"] * (1 + v["f"]) + v["S2"] / 60 * v["m"]},
    "c07-b-12": {"S2": lambda v: v["OT"] * v["R"] / (1 - v["a"])},
    "c07-b-13": {"S": lambda v: v["Q"] * v["ST"] / 60 * v["w"] * (1 + v["f"]) * (v["e2"] - v["e1"]) / (v["e1"] * v["e2"])},
    "c07-b-14": {"cl": lambda v: (v["ST"] / v["e"] + v["n"] * v["S"] / v["B"]) / 60 * v["w"] * (1 + v["f"])},
    "c07-c-07": {"n": lambda v: bar_parts(v["Lb"], v["Lp"], v["k"])},
    "c07-c-08": {"C": lambda v: batch_material(v["Wn"], 0, 1 - (1 - v["r1"]) * (1 - v["r2"]), v["p"], 0)[1] * v["Q"]},
    "c07-c-09": {"c": lambda v: v["A"] * v["pp"] / (v["k"] * (1 - v["z"]))},
    "c07-c-10": {"c": lambda v: v["Wn"] / v["y"] / (1 - v["m"]) * (v["p"] - (1 - v["m"]) * v["ps"]) + v["Wn"] * v["ps"]},
    "c07-c-11": {"pb": lambda v: v["p1"] * (1 - v["h2"]) / (1 - v["h1"])},
    "c07-c-12": {"c": lambda v: math.pi * (v["d"] / 10) ** 2 / 4 * (v["L"] / 10) * v["rho"] / 1000 / (1 - v["h"]) * v["p"]},
    "c07-c-13": {"rm": lambda v: 1 - v["Wn"] * v["p"] / ((1 - v["h"]) * v["T"])},
    "c07-c-14": {"c1": lambda v: batch_material(v["Wn"], v["h"], v["r"], v["p1"], 0, good=v["Q"])[1] * v["Q"]},
    "c07-d-05": {"p2": lambda v: v["c"] + v["m"] * v["c"] / (1 - v["m"])},
    "c07-d-06": {"d": lambda v: v["c"] - v["P"] + v["m"] * v["P"]},
    "c07-d-07": {"G": lambda v: v["Q"] * v["po"] - v["Q"] * (v["m"] + v["l"]) - v["Q"] * v["vo"] * v["o"]},
    "c07-d-08": {"uc": lambda v: v["m"] + v["l"] + v["OM"] * v["hm"] / v["HM"] + v["OL"] * v["hl"] / v["HL"]},
    "c07-d-09": {"c": lambda v: (v["cu"] * v["Q"] + v["T"] + v["S"] * v["Q"] / v["B"]) / v["Q"]},
    "c07-d-10": {"p2": lambda v: (v["cu"] * v["Q2"] + v["E"] + v["T"]) * (1 + v["mk"]) / v["Q2"]},
    "c07-d-11": {"p": lambda v: (v["v"] * v["Q"] + v["F"] + v["Pr"]) / v["Q"]},
    "c07-d-12": {"mr": lambda v: (1 + v["mk"]) * (1 - v["d"]) - 1},
    "c07-e-21": {"g": lambda v: (v["In"] / v["Ik"]) ** (1 / v["n"]) - 1},
    "c07-e-22": {"T": lambda v: lc_sum(v["K"], v["s"], 5, 8)},
    "c07-e-23": {"n": lambda v: next(u for u in range(1, 100000) if v["K"] * u ** math.log2(v["s"]) <= v["Zt"] + 1e-9)},
    "c07-e-24": {"d": lambda v: v["C"] * (2 ** (1 - v["X"]) - 1)},
    "c07-e-25": {"Cf": lambda v: v["C"] * (1 + v["g"]) ** v["m"]},
    "c07-e-26": {"P": lambda v: (lc_sum(v["K"], v["s"], 1, 6) * v["w"] * (1 + v["f"]) + 6 * v["M"]) * (1 + v["mk"])},
    "c07-f-03": {"T20": lambda v: lc_sum(v["K"], v["s"], 1, 20), "Z20": lambda v: v["K"] * 20 ** math.log2(v["s"])},
    "c07-f-04": {"ST": lambda v: lab_hours(v["T"] * v["k"] / v["N"] / v["Q"], v["R"], v["al"]) * 60},
    "c07-f-05": {"Xf": lambda v: float(np.polyfit(np.log([10, 20, 40, 80, 160]), np.log([v["C1"], v["C2"], v["C3"], v["C4"], v["C5"]]), 1)[0]),
                 "Cq": lambda v: float(np.exp(np.polyval(np.polyfit(np.log([10, 20, 40, 80, 160]), np.log([v["C1"], v["C2"], v["C3"], v["C4"], v["C5"]]), 1), np.log(60))))},
    "c07-f-06": {"p5000": lambda v: (v["cu"] + v["T"] / 5000 + v["S"] / v["B"]) * (1 + v["mk"])},
    "c07-g-01": {"ST": lambda v: lab_hours(v["OT"], v["R"], v["al"]) * 60},
    "c07-g-03": {"Z4": lambda v: v["K"] * 4 ** math.log2(v["s"])},
    "c07-g-04": {"C2": lambda v: v["C"] * (v["S2"] / v["S1"]) ** 0.6},
    "c07-g-07": {"p": lambda v: v["c"] / (1 - v["m"])},
    "c07-g-08": {"cp": lambda v: v["w"] * (1 + v["f"]) * v["N"] / v["k"]},
    "c07-g-11": {"c": lambda v: v["cu"] + v["T"] / v["Q"] + v["S"] / v["B"]},
    "c07-h-01": {"Qb": lambda v: 12000 / (1.2 * ((45 / place(2.5, 1.25, 0.40, 0.30)) / 0.96 + 1.2 + 2.6 * lab_hours(6.5, 1.05, 0.14) / 0.88 / 0.96 * 4.5 * 1.3)
                                           - ((45 / place(2.5, 1.25, 0.40, 0.30)) / 0.96 + 1.2 + 1.64 * lab_hours(6.5, 1.05, 0.14) / 0.88 / 0.96 * 4.5 * 1.3))},
    "c07-h-02": {"Ct": lambda v: (1400000 * 1.6 ** 0.62 + 520000 * 3.1 * 1.188) * 186 / 152 / 2},
    "c07-h-03": {"loss": lambda v: 1.15 * 2.2 * 8.1 * (lc_sum(240, 0.85, 1, 8) - 8 * 240 * 8 ** math.log2(0.85))},
})



def aw_flows(flows, i):
    """Annual worth of a year-0..n list by discounting and spreading again."""
    n = len(flows) - 1
    return float(-npf.pmt(i, n, npv_(i, flows)))


def keep_aw(M, S, O, n, i):
    return aw_flows([M] + [O] * (n - 1) + [O - S], i)


CHECKS.update({
    "c10-ex-sunk": {"Ad": lambda v: keep_aw(v["M"], v["Sd"], v["Od"], int(v["nd"]), v["i"]),
                    "Ac": lambda v: keep_aw(v["C"], v["Sc"], v["Oc"], int(v["nc"]), v["i"])},
    "c10-ex-maxprice": {"Cmax": lambda v: brentq(lambda C: keep_aw(C, v["Sc"], v["Oc"], int(v["nc"]), v["i"])
                                                 - keep_aw(v["M"], v["Sd"], v["Od"], int(v["nd"]), v["i"]), -1e7, 1e8)},
    "c10-ex-minvalue": {"Ms": lambda v: brentq(lambda M: keep_aw(M, v["Sd"], v["Od"], int(v["nd"]), v["i"])
                                               - keep_aw(v["C"], v["Sc"], v["Oc"], int(v["nc"]), v["i"]), -1e7, 1e8)},
    "c10-ex-remaining": {"best": lambda v: min(aw_flows([v["M"]] + [v["O1"] + v["G"] * k for k in range(n - 1)]
                                                        + [v["O1"] + v["G"] * (n - 1) - v["M"] * (1 - v["d"]) ** n], v["i"])
                                               for n in range(1, 5))},
    "c10-ex-esl-simple": {"nb": lambda v: min(range(1, 200), key=lambda n: (v["C"] + sum(v["O1"] + v["G"] * k for k in range(n))) / n)},
    "c10-ex-capacity": {"A1": lambda v: aw_flows([v["M"] + v["Cs"]] + [v["Od"] + v["Os"]] * int(v["n"]), v["i"]),
                        "A2": lambda v: aw_flows([v["C"]] + [v["Oc"]] * int(v["n"]), v["i"])},
    "c10-ex-lease": {"Ac": lambda v: v["Oc"] + float(npf.fv(v["i"], 1, 0, -v["L"]))},
    "c11-ex-pstar": {"ps": lambda v: brentq(lambda p: p * pv_(v["i"], int(v["n"]), v["As"]) + (1 - p) * pv_(v["i"], int(v["n"]), v["Af"]) - v["I"], -50, 50)},
    "c11-ex-target": {"P0": lambda v: norm.cdf(0, v["mu"], v["s"]), "PT": lambda v: norm.sf(v["T"], v["mu"], v["s"])},
    "c11-ex-mc-hand": {"Pm": lambda v: float(np.mean([-v["I"] + pv_(v["i"], int(v["n"]), v["a"] + r * (v["b"] - v["a"]))
                                                      for r in (0.62, 0.15, 0.88, 0.41, 0.27)]))},
    "c12-ex-debt-tax": {"ka": lambda v: (v["L"] * v["kd"] - v["L"] * v["kd"] * v["t"]) / v["L"]},
    "c12-ex-flotation": {"kn": lambda v: gordon(v["D0"] * (1 + v["g"]), v["P0"], v["g"], v["fc"])},
    "c12-ex-preferred": {"kp": lambda v: brentq(lambda r: v["Dp"] / r - v["Pp"] * (1 - v["fc"]), 1e-6, 5)},
    "c12-ex-wacc3": {"W": lambda v: (v["D"] * v["kd"] * (1 - v["t"]) + v["Pr"] * v["kp"] + v["E"] * v["ke"]) / (v["D"] + v["Pr"] + v["E"])},
    "c12-ex-project-beta": {"P2": lambda v: npv_(capm(v["rf"], v["bp"], v["rm"]), [-v["I"]] + [v["A"]] * int(v["n"]))},
    "c12-ex-breakpoint": {"W2": lambda v: wacc(1 - v["we"], v["kd"], v["t"], v["kn"]), "BP": lambda v: v["RE"] / v["we"]},
    "c13-ex-fees": {"R1": lambda v: v["B"] / (float(-npf.pmt(v["i"], int(v["n"]), v["I"])) + v["O"] - v["F"])},
    "c13-ex-min-benefit": {"Bmin": lambda v: aw_flows([v["I"]] + [v["O"]] * (int(v["n"]) - 1) + [v["O"] - v["S"]], v["i"]) + v["D"]},
    "c13-ex-rate-be": {"r": lambda v: float(npf.irr([-v["I"]] + [v["B"]] * int(v["n"])))},
    "c13-ex-delay": {"R": lambda v: npv_(v["i"], [0] * (int(v["k"]) + 1) + [v["B"]] * int(v["n"])) / npv_(v["i"], [0] + [v["I"] / v["k"]] * int(v["k"]))},
    "c13-ex-lives": {"Ri": lambda v: (v["B2"] - v["B1"]) / (aw_flows([v["I2"]] + [v["O2"]] * int(v["n2"]), v["i"]) - aw_flows([v["I1"]] + [v["O1"]] * int(v["n1"]), v["i"]))},
    "c13-ex-repair": {"Rt": lambda v: v["B"] / (v["i"] * (v["I"] + v["O"] / v["i"] + sum(v["R"] * (1 + v["i"]) ** (-v["k"] * m) for m in range(1, 4000))))},
    "c14-ex-points": {"UA": lambda v: float(np.dot([v["p1"], v["p2"], 100 - v["p1"] - v["p2"]], [v["a1"], v["a2"], v["a3"]]) / 100)},
    "c14-ex-money": {"Ub": lambda v: max(mcda_best_simple(v))},
    "c14-ex-reversal": {"VB": lambda v: 0.6 * 40 / 60 + 0.4 * 3 / 4},
    "c14-ex-tradeoff": {"k": lambda v: brentq(lambda k: v["w"] * k / (v["Cmax"] - v["Cmin"]) - (1 - v["w"]) / (v["qmax"] - v["qmin"]), 0, 1e9)},
    "c14-ex-screen-score": {"Ub": lambda v: max(v["w"] * (52 - c) / 14 + (1 - v["w"]) * (q - 6) / 2 for c, q in ((44, 8), (52, 7), (38, 6)))},
})



CHECKS.update({
    "c06-e-02": {"a4": lambda v: (v["C1"] + 50 * (v["m1"] + v["m2"] + v["m3"])) / 250},
    "c10-d-06": {"nb": lambda v: 1 + int(np.argmin([aw_flows([v["C"]] + [v["O1"] + v["G"] * k for k in range(n)], v["i"]) for n in range(1, 9)]))},
    "c10-e-03": {"k": lambda v: sum(1 for m in (v["M1"], v["M2"], v["M3"], v["M4"]) if m < v["Ac"])},
    "c11-e-13": {"EL": lambda v: v["p"] * v["H1"] + (1 - v["p"]) * max(v["Lc"], v["Ls"]) - v["CL"],
                 "ES": lambda v: v["p"] * max(v["He"] - v["X"], v["Hn"]) + (1 - v["p"]) * v["L2"] - v["CS"]},
    "c11-f-08": {"net": lambda v: v["S"] - v["T"]},
    "c13-f-07": {"kw": lambda v: inc_bc_pick([(v["C1"], v["B1"]), (v["C2"], v["B2"]), (v["C3"], v["B3"])])},
    "c14-b-06": {"c": lambda v: math.comb(int(v["n"]), 2)},
    "c14-b-02": {"R2": lambda v: v["R4"] + v["a"]},
    "c14-b-08": {"A3": lambda v: min(v["A2"], v["A1"] - 1000) + v["d"]},
    "c14-f-08": {"w2": lambda v: v["p2"] / (v["p1"] + v["p2"] + v["p3"] + v["p4"])},
    "c14-g-09": {"lo": lambda v: brentq(lambda w: v["c1"] * w + v["c2"] * (1 - w) - (1 - w), 0, 1),
                 "hi": lambda v: brentq(lambda w: v["c1"] * w + v["c2"] * (1 - w) - w, 0, 1)},
})



# the running case: one plant through all chapters, recomputed with numpy-financial
_RC = [-270000] + [85000] * 7 + [115000]
_CF8 = 85000 * 0.85 + 0.15 * 30000
CHECKS.update({
    "c01-r-01": {"gap": lambda v: 270000 - float(npf.fv(0.06, 3, 0, -60000))},
    "c02-r-01": {"A": lambda v: float(npf.pmt(0.06, 3, 0, -(270000 - 60000 * 1.06 ** 3))),
                 "T": lambda v: 6 * float(npf.pmt(0.08, 6, -200000)) - 200000},
    "c03-r-01": {"PW": lambda v: npv_(0.12, _RC)},
    "c04-r-01": {"r": lambda v: float(npf.irr(_RC)), "M": lambda v: float(npf.mirr(_RC, 0.12, 0.12))},
    "c05-r-01": {"D2": lambda v: ddb_plain(270000, 8)[1]},
    "c06-r-01": {"Q2": lambda v: (30000 + float(npf.pmt(0.12, 8, -270000, 30000))) / 2.3},
    "c07-r-01": {"Ce": lambda v: 180000 * (5 / 3) ** 0.6 * 165 / 140, "cl": lambda v: lab_hours(0.5, 1.1, 0.15) / 0.9 * 4 * 1.3},
    "c08-r-01": {"PW": lambda v: npv_(0.12, [-290000] + [_CF8] * 7 + [_CF8 + 50000])},
    "c09-r-01": {"P0": lambda v: npv_(1.12 / 1.04 - 1, [-270000] + [85000 * 0.85 + 4500] * 7 + [85000 * 0.85 + 4500 + 30000]),
                 "Pin": lambda v: npv_(0.12, [-270000] + [85000 * 1.04 ** k * 0.85 + 4500 for k in range(1, 9)]) + 30000 / 1.12 ** 8},
    "c10-r-01": {"Ac": lambda v: float(npf.pmt(0.12, 8, -300000, 40000)) + 80000,
                 "Ad": lambda v: float(npf.pmt(0.12, 3, -90000, 30000)) + 100000},
    "c11-r-01": {"E": lambda v: sum(p * npv_(0.12, [-270000] + [q * 2.3 - 30000] * 7 + [q * 2.3], ) for p, q in ((0.2, 35000), (0.5, 50000), (0.3, 60000)))},
    "c12-r-01": {"PW": lambda v: npv_(wacc(0.4, 0.08, 0.15, 0.16), [-290000] + [_CF8] * 7 + [_CF8 + 50000])},
    "c13-r-01": {"R1": lambda v: 70000 / (float(npf.pmt(0.06, 20, -400000)) + 15000)},
    "c14-r-01": {"Ub": lambda v: max(0.5 * u + 0.3 * q + 0.2 * sv for u, q, sv in zip(
        scaled([float(npf.pmt(0.12, 8, -c, s)) + o for c, s, o in ((270000, 30000, 95000), (240000, 20000, 101000), (330000, 45000, 90000))], "-"),
        (0.5, 0, 1), (1, 0, 0.5)))},
})

def inc_bc_pick(alts):
    """Mandatory project: start with the cheapest, accept each costlier one if dB/dC >= 1."""
    order = sorted(range(len(alts)), key=lambda k: alts[k][0])
    best = order[0]
    for k in order[1:]:
        if (alts[k][1] - alts[best][1]) / (alts[k][0] - alts[best][0]) >= 1:
            best = k
    return best + 1

def mcda_best_simple(v):
    aws = [aw_flows([v["C%d" % k]] + [v["O%d" % k]] * int(v["n"]), v["i"]) for k in (1, 2, 3)]
    qs = [v["q1"], v["q2"], v["q3"]]
    return [v["w"] * (max(aws) - a) / (max(aws) - min(aws)) + (1 - v["w"]) * (q - min(qs)) / (max(qs) - min(qs))
            for a, q in zip(aws, qs)]


def main():
    items = {}
    for f in sorted((ROOT / "bank").glob("ch*/*.yaml")):
        for it in yaml.safe_load(f.read_text(encoding="utf-8")).get("items", []):
            items[it["id"]] = it
    rng = random.Random(7)
    bad = n = 0
    for iid, checks in CHECKS.items():
        it = items[iid]
        runs = [{}] + [draw(it, rng) for _ in range(80 if it.get("random") else 0)]
        for vals in runs:
            env = compute(it, vals)
            for var, f in checks.items():
                n += 1
                try:
                    got, exp = env[var], float(f(env))
                except Exception as e:  # a broken check counts as a difference
                    bad += 1
                    print(f"{iid} {var}: check failed ({type(e).__name__}: {e})  values={vals}")
                    continue
                if not math.isclose(got, exp, rel_tol=1e-9, abs_tol=1e-6):
                    bad += 1
                    print(f"{iid} {var}: bank {got} vs independent {exp}  values={vals}")
    print(f"{len(CHECKS)} items, {n} answers recomputed by separate code, {bad} differ")
    coverage(items)
    sys.exit(1 if bad else 0)


def coverage(items):
    """Report which items with a calculation have an independent check.

    The cross-engine test proves only that Python and JavaScript agree.
    This report shows how much of the bank is also checked against a
    separate calculation, chapter by chapter, and writes the list of
    unchecked items to tools/coverage.txt."""
    eq_file = ROOT / "tools" / "equation_items.txt"
    eq = set(eq_file.read_text(encoding="utf-8").split()) if eq_file.exists() else set()
    covered = set(CHECKS) | eq
    by_ch = {}
    for iid, it in items.items():
        if not it.get("calc"):
            continue
        ch = iid[:3]
        tot, cov = by_ch.get(ch, (0, 0))
        by_ch[ch] = (tot + 1, cov + (iid in covered))
    lines = [f"{ch}: {cov} of {tot} items with a calculation are recomputed by separate code "
             "(a recomputed answer, or printed steps that recompute)"
             for ch, (tot, cov) in sorted(by_ch.items())]
    missing = sorted(i for i, it in items.items() if it.get("calc") and i not in covered)
    T = sum(t for t, _ in by_ch.values())
    C = sum(c for _, c in by_ch.values())
    (ROOT / "tools" / "coverage.txt").write_text(
        "\n".join(lines) + "\n\nItems without a separate check:\n" + "\n".join(missing) + "\n",
        encoding="utf-8")
    print(f"coverage: {C} of {T} items with a calculation ({C / T:.0%}); details in tools/coverage.txt")


if __name__ == "__main__":
    main()
