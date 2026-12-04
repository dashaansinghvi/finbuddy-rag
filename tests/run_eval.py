"""Run the test query set through FinBuddy and write tests/results.csv + a summary table.

A query passes when the behaviour matches `expected` (answered / declined_scope /
declined_evidence / empty / spend) AND, for answered ones, the top cited source matches
`expected_source` (regex on heading + title). Answer quality is then judged by hand
in tests/results.md.

Usage: python tests/run_eval.py
"""
import csv
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from finbuddy import rag, tracker  # noqa: E402

rag.answer("warm up")
rows = []
for q in csv.DictReader(open(ROOT / "tests" / "queries.csv", encoding="utf-8")):
    t = time.time()
    if tracker.parse_spend(q["query"]):
        status, text, src, top, ce = "spend", str(tracker.parse_spend(q["query"])), "", "", ""
    else:
        a = rag.answer(q["query"])
        status, text, top, ce = a.status, a.text, round(a.top_score, 3), round(a.rerank_score, 2)
        src = " | ".join(f"[{s.n}] {s.heading} ({s.loc})" for s in a.sources)
        first = f"{a.sources[0].heading} {a.sources[0].title}" if a.sources else ""
    ms = round((time.time() - t) * 1000)
    ok = status == q["expected"]
    if ok and status == "answered" and q["expected_source"]:
        ok = bool(re.search(q["expected_source"], first, re.I))
    rows.append({**q, "got": status, "pass": "PASS" if ok else "FAIL", "cosine": top, "rerank": ce,
                 "sources": src, "ms": ms, "answer": text.replace("Here's what the official guides say:\n\n", "").replace("\n", " ")})

with open(ROOT / "tests" / "results.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

n = sum(r["pass"] == "PASS" for r in rows)
print(f"{n}/{len(rows)} passed")
for r in rows:
    print(f"{r['id']} {r['pass']:4s} exp={r['expected']:18s} got={r['got']:18s} cos={r['cosine']!s:6s} ce={r['rerank']!s:6s} {r['ms']}ms  {r['query']}")
    print(f"      src: {r['sources'][:150]}")
    print(f"      ans: {r['answer'][:300]}")
