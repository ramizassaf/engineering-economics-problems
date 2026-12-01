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


DECIDE = r"(هل|أي|أيهما|لماذا|ماذا|قارن|فسر|علل|بين|اشرح|متى|كيف|اكتب|ارسم|ابن|حل ب)"
MULTI = r"(قبل\S* \S*\s*وبعد|،\s*و(?:وزن|تكلفة|ما|كم)|\sو(?:انحراف|تكلفت|وزن|قيمت|نسبت)\S*|\bو(?:ما|كم)\b|في الحالتين|لكل منهما|لكل بديل|لكل مشروع|لكل سنة|عند .*و|ثم|من .* إلى|جدول)"


def final_answer(it, env):
    """The final number, only where the problem asks for exactly one number.

    A solution often ends by comparing, or by naming a difference or a
    decision, so its last number is not always the answer. A number is listed
    only when (1) the question has one question mark and asks "كم" or "ما"
    for a single value, not a decision or a comparison, (2) the last
    equation of the solution ends in a calculated value, and (3) nothing
    numeric follows that equation except the same value. An item may also
    give its answer explicitly in an `answer` field.
    """
    if it.get("kind") == "mcq":
        return f"({LETTERS[it['correct']]})"
    if it.get("answer"):
        return render(it["answer"], env).strip()
    if it.get("kind") not in ("problem", "case") or not it.get("calc"):
        return None
    q = render(it["text"], env).strip()
    if q.count("؟") != 1:
        return None
    last = re.split(r"(?<=[.:])\s+", q.split("؟")[0])[-1]
    if not re.search(r"(^|\s)(كم|ما)\s", last) or re.search(DECIDE, last) or re.search(MULTI, last):
        return None
    sol = re.sub(r"```.*?```", "", it.get("solution", ""), flags=re.S)
    calc = {ln.split("=", 1)[0].strip() for ln in it["calc"]} - set(it.get("vars") or {})
    marks = [m for m in re.finditer(r"\[\[([A-Za-z_]\w*)\|([^\]]*)\]\]", sol) if m.group(1) in calc]
    eqs = list(re.finditer(r"\$\$(.*?)\$\$", sol, flags=re.S))
    if not marks or not eqs:
        return None
    m = re.findall(r"\[\[([A-Za-z_]\w*)\|([^\]]*)\]\]\s*$", eqs[-1].group(1).strip())
    if not m or m[-1][0] != marks[-1].group(1):
        return None
    tail = sol[eqs[-1].end():]
    if re.search(r"\[\[(?!%s\|)" % m[-1][0], tail) or re.search(r"^\s*\|", tail, re.M):
        return None
    var, fmt = m[-1]
    if fmt in ("f4", "4", "r") and not isinstance(env[var], str) and abs(env[var]) >= 100:
        fmt = "2"
    text = render(f"[[{var}|{fmt}]]", env).strip()
    return text if 0 < len(text) <= 24 and re.search(r"\d", text) else None


def main():
    out = ["# إجابات سريعة {#sec-answers}", "",
           "الجواب النهائي للمسائل التي تطلب رقما واحدا، بنفس تقريب الحل الكامل، وحرف الجواب الصحيح في أسئلة الاختيار من متعدد. "
           "قارن جوابك بهذا الجدول أولا، وإذا اختلف فافتح الحل الكامل في ملحق حلول الفصل. "
           "المسائل التي تطلب قرارا أو مقارنة أو أكثر من رقم ليست في الجدول، وحلها الكامل في الملحق.", ""]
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
