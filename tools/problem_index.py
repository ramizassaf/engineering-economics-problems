"""Write tools/problem_index.csv: each bank id with its printed number and pages.

The PDF prints problem numbers such as 12.48, not bank ids such as c12-e-04.
A reviewer who reads the PDF needs this table to find the item behind a number.
Run after `quarto render --to pdf`:  python3 tools/problem_index.py [book.pdf]
"""
import csv
import re
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
LABEL = re.compile(r'data-id="([^"]+)" data-kind="problem" data-label="([^"]+)"')


def main():
    pdf = Path(sys.argv[1]) if len(sys.argv) > 1 else next((ROOT / "_book").glob("*.pdf"))
    items = []
    for ch in range(1, 14):
        text = (ROOT / "chapters" / f"ch{ch:02d}.qmd").read_text(encoding="utf-8")
        items += [(i, lab, ch) for i, lab in LABEL.findall(text)]
    doc = pymupdf.open(pdf)
    H = doc[0].rect.height
    where, printed = {}, []
    for n, page in enumerate(doc):
        num = ""
        for b in page.get_text("dict")["blocks"]:
            for line in b.get("lines", []):
                for s in line["spans"]:
                    t = s["text"].strip()
                    if t.isdigit() and s["bbox"][1] > H - 62:
                        num = t
                    elif "Bold" in s["font"] and s["size"] < 11.5 and (m := re.match(r"(\d+\.\d+)(?![\d.])", t)):
                        where.setdefault(m.group(1), []).append(n)
        printed.append(num)
    # a problem's number also names a section (4.1 is a section and a problem),
    # so a problem is looked for only after its chapter's problems heading
    # the PDF bookmarks give the page of each "مسائل الفصل ..." heading
    sys.path.insert(0, str(ROOT / "tools"))
    from build import WORDS
    start = {}
    for _level, title, page in doc.get_toc():
        for ch, word in WORDS.items():
            if title.strip() == f"مسائل الفصل {word}":
                start[ch] = page - 1
    if len(start) != 13:
        raise SystemExit(f"problems headings found for {len(start)} chapters, not 13")
    out = ROOT / "tools" / "problem_index.csv"
    with out.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "chapter", "number", "problem_pdf_page", "problem_printed_page",
                    "solution_pdf_page", "solution_printed_page"])
        missing = 0
        for iid, lab, ch in items:
            pages = where.get(lab, [])
            after = [n for n in pages if n >= start.get(ch, 0)]
            # the problem: first bold label after the problems heading; its solution: the last one
            p, s = (after[0], pages[-1]) if len(after) >= 2 else (None, None)
            if p is None:
                missing += 1
            w.writerow([iid, ch, lab,
                        "" if p is None else p + 1, "" if p is None else printed[p],
                        "" if s is None else s + 1, "" if s is None else printed[s]])
    print(f"{len(items)} problems written to {out.relative_to(ROOT)}; {missing} without pages")


if __name__ == "__main__":
    main()
