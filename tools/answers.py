"""Quick answers: the final number of every problem, in one appendix.

The answer is the last calculated value printed in the problem's solution,
in the same format as there. Multiple choice gives the letter. Questions with
no single number (concepts, cases, programs) are left out; their full
solutions are in the solutions appendices.

  bank/chNN/*.yaml  ->  appendices/answers.qmd
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from ee.engine import compute, render  # noqa: E402
from build import load_bank, num_word  # noqa: E402

LETTERS = ["أ", "ب", "ج", "د", "هـ"]
COLS = 3   # problem and answer pairs per table row


def final_answer(it, env):
    if it.get("kind") == "mcq":
        return f"({LETTERS[it['correct']]})"
    if not it.get("calc") or it.get("kind") not in ("problem", "case"):
        return None
    calc_vars = {ln.split("=", 1)[0].strip() for ln in it["calc"]}
    given = set(it.get("vars") or {})
    # the final answer is in the worked solution, not in a code line
    sol = re.sub(r"```.*?```", "", it.get("solution", ""), flags=re.S)
    marks = []
    for line in sol.split("\n"):
        for var, fmt in re.findall(r"\[\[([A-Za-z_]\w*)\|([^\]]*)\]\]", line):
            marks.append((var, fmt, line.lstrip().startswith("|")))
    for var, fmt, in_table in reversed(marks):
        if var in calc_vars and var not in given:
            if in_table:
                # a solution that ends in a table has no single final number
                return None
            if fmt in ("f4", "4", "r") and not isinstance(env[var], str) and abs(env[var]) >= 100:
                fmt = "2"
            text = render(f"[[{var}|{fmt}]]", env).strip()
            if 0 < len(text) <= 24 and re.search(r"\d", text):
                return text
            return None
    return None


def main():
    out = ["# إجابات سريعة {#sec-answers}", "",
           "الجواب النهائي لكل مسألة فيها رقم واحد يقاس به الحل، بنفس تقريب الحل الكامل. "
           "قارن جوابك بهذا الجدول أولا، وإذا اختلف فافتح الحل الكامل في ملحق حلول الفصل. "
           "المسائل التي جوابها شرح أو قرار أو برنامج ليست في الجدول.", ""]
    total = 0
    for n in range(1, 15):
        ch = f"ch{n:02d}"
        meta, items = load_bank(ch)
        probs = [it for it in items if it.get("kind") in ("problem", "concept", "mcq", "case")]
        rows, k = [], 0
        for part in meta["parts"]:
            for it in [x for x in probs if x["part"] == part["key"]]:
                k += 1
                ans = final_answer(it, compute(it))
                if ans:
                    rows.append((f"{n}.{k}", ans))
        total += len(rows)
        out += [f"## الفصل {num_word(n)} {{.unnumbered}}", ""]
        head = "| " + " | ".join(["المسألة", "الجواب"] * COLS) + " |"
        out += [head, "|" + " --- |" * (2 * COLS)]
        for r in range(0, len(rows), COLS):
            cells = []
            for tag, ans in rows[r:r + COLS]:
                cells += [f"[{tag}](#sol-{tag.replace('.', '-')})", ans]
            cells += [" ", " "] * (COLS - len(rows[r:r + COLS]))
            out.append("| " + " | ".join(cells) + " |")
        out.append("")
    (ROOT / "appendices" / "answers.qmd").write_text("\n".join(out), encoding="utf-8")
    print(f"answers: {total} quick answers")


if __name__ == "__main__":
    main()
