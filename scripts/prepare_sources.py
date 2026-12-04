"""Step 0 of the pipeline: turn the raw official documents into clean, citable text.

Input : a folder with the raw downloads (see SOURCES below for the original URLs).
Output: data/sources/<id>.json  ->  {id, title, publisher, year, url, sections:[{loc, heading, text}]}

Each section keeps its location (page number or FAQ number) so every answer can
cite exactly where it came from.

Usage:  python scripts/prepare_sources.py <raw_dir>
raw_dir must hold: fame2024.pdf, beaware.pdf, faq150.html, dicgc.html
"""
import html
import json
import re
import sys
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "sources"

SOURCES = {
    "rbi_fame_2024": {
        "title": "Financial Awareness Messages (FAME), 4th edition",
        "publisher": "Reserve Bank of India (FIDD)",
        "year": 2024,
        "url": "https://rbi.org.in/commonperson/images/FAME202426022024.pdf",
    },
    "rbi_beaware": {
        "title": "BE(A)WARE: A booklet on modus operandi of financial fraudsters",
        "publisher": "Reserve Bank of India (Office of RBI Ombudsman, Mumbai-II)",
        "year": 2022,
        "url": "https://www.rbi.org.in/scripts/BS_PressReleaseDisplay.aspx?prid=53372",
    },
    "rbi_faq_education_loans": {
        "title": "FAQs on Education Loans",
        "publisher": "Reserve Bank of India",
        "year": 2023,
        "url": "https://rbi.org.in/Scripts/FAQView.aspx?Id=150",
    },
    "dicgc_faq": {
        "title": "Deposit insurance FAQs (for depositors)",
        "publisher": "Deposit Insurance and Credit Guarantee Corporation (DICGC, an RBI subsidiary)",
        "year": 2024,
        "url": "https://www.dicgc.org.in/FAQs",
    },
}


FAME_TITLES = {
    1: "Budgeting, Saving and Responsible Borrowing", 2: "Deposit Accounts", 3: "Credit Scores",
    4: "New Categories of Banks and Business Correspondents", 5: "Inoperative Accounts",
    6: "Interest on Loan", 7: "Compounding", 8: "Inflation", 9: "Time Value of Money",
    10: "Risk vs. Return", 11: "Diversification", 12: "Retail Remittances",
    13: "Unified Payments Interface", 14: "Dos and Don'ts for Electronic Banking Transactions",
    15: "Dos and Don'ts for ATM Transactions", 16: "Customer Liability for Fraudulent (Digital) Transactions",
    17: "Mis-selling", 18: "Sachet Portal", 19: "Too Good to be True", 20: "Deposit Insurance",
    21: "Grievance Redressal Mechanism", 22: "Complaint Management System (CMS) of the RBI",
    23: "Relief from Calamities", 24: "Account Aggregator (AA)", 25: "Digital Lending Apps",
    26: "MANI App", 27: "Exchange of Soiled/Mutilated/Defective Notes",
    28: "Dispel misleading information about coins", 29: "Digital Rupee", 30: "UDGAM portal",
}


def clean(t: str) -> str:
    t = t.replace(" ", " ").replace("➢", "•").replace("", "•")
    t = re.sub(r"-\n(?=[a-z])", "", t)          # re-join hyphenated words
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\s*\n\s*", "\n", t)
    return t.strip()


def mostly_latin(line: str) -> bool:
    letters = [c for c in line if c.isalpha()]
    return not letters or sum(c.isascii() for c in letters) / len(letters) > 0.85


def html_text(path: Path) -> list[str]:
    t = path.read_text(encoding="utf-8", errors="ignore")
    t = re.sub(r"(?is)<script.*?</script>|<style.*?</style>|<noscript.*?</noscript>", "", t)
    t = re.sub(r"(?i)<br\s*/?>|</p>|</li>|</h\d>|</tr>|</div>", "\n", t)
    t = re.sub(r"<[^>]+>", " ", t)
    t = html.unescape(t)
    t = re.sub(r"[ \t\xa0]+", " ", t)
    return [ln.strip() for ln in t.split("\n") if len(ln.strip()) > 30]


def fame(path: Path):
    sections, current, last_n = [], "Preface", 0
    for i, page in enumerate(PdfReader(path).pages, start=1):
        if i in (1, 2, 5):               # cover, copyright, table of contents
            continue
        raw = page.extract_text() or ""
        lines = [ln for ln in raw.split("\n") if mostly_latin(ln)]
        lines = [ln for ln in lines if not re.fullmatch(
            r"\s*(FAME|\d+|FINANCIAL AWARENESS MESSAGES|Financial Inclusion and Development Department, RBI|"
            r"Financial Awareness Messages \(FAME\))\s*", ln)]
        text = clean("\n".join(lines))
        text = re.sub(r"(?m)^l ", "• ", text)        # 'l' is the booklet's bullet glyph
        for m in re.finditer(r"(?m)^Message\s+(\d+)\b", text):
            n = int(m.group(1))
            if n in FAME_TITLES and n >= last_n:
                current, last_n = f"Message {n}: {FAME_TITLES[n]}", n
        if len(text.split()) < 25:
            continue
        sections.append({"loc": f"p. {i}", "heading": current, "text": text})
    return sections


def beaware(path: Path):
    sections = []
    for i, page in enumerate(PdfReader(path).pages, start=1):
        raw = page.extract_text() or ""
        raw = re.sub(r"www\.taxguru\.in|Office of RBI Ombudsman, Mumbai-II|https://cms\.rbi\.org\.in/", "", raw)
        text = clean(raw)
        text = re.sub(r"^\d+\s*\n", "", text)          # page number line
        if len(text.split()) < 40 or "Table of Contents" in text:
            continue
        first = text.split("\n")[0]
        heading = first if len(first) < 90 else "Frauds"
        sections.append({"loc": f"p. {i}", "heading": heading, "text": text})
    return sections


def faq_education(path: Path):
    lines = html_text(path)
    start = next(i for i, l in enumerate(lines) if l.startswith("1. What are the RBI guidelines"))
    end = next(i for i, l in enumerate(lines) if l.startswith("Disclaimer:"))
    sections, cur = [], None
    for l in lines[start:end]:
        m = re.match(r"(\d+)\.\s+(.*\?)$", l)
        if m:
            cur = {"loc": f"Q{m.group(1)}", "heading": m.group(2), "text": l}
            sections.append(cur)
        elif cur:
            cur["text"] += "\n" + l
    return sections


def dicgc(path: Path):
    lines = html_text(path)
    idx = [i for i, l in enumerate(lines) if l.startswith("Which banks are insured by the DICGC")]
    start = idx[-1]
    stop = next(i for i, l in enumerate(lines) if l.startswith("What is cut off date"))
    sections, cur, n = [], None, 0
    for l in lines[start:stop]:
        if l.endswith("?") and len(l) < 220:
            n += 1
            cur = {"loc": f"Q{n}", "heading": l, "text": l}
            sections.append(cur)
        elif cur:
            cur["text"] += "\n" + l
    return [s for s in sections if len(s["text"].split()) > 15]


def main(raw_dir: str):
    raw = Path(raw_dir)
    OUT.mkdir(parents=True, exist_ok=True)
    built = {
        "rbi_fame_2024": fame(raw / "fame2024.pdf"),
        "rbi_beaware": beaware(raw / "beaware.pdf"),
        "rbi_faq_education_loans": faq_education(raw / "faq150.html"),
        "dicgc_faq": dicgc(raw / "dicgc.html"),
    }
    for sid, secs in built.items():
        doc = {"id": sid, **SOURCES[sid], "sections": secs}
        (OUT / f"{sid}.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
        words = sum(len(s["text"].split()) for s in secs)
        print(f"{sid:28s} sections={len(secs):3d} words={words}")


if __name__ == "__main__":
    main(sys.argv[1])
