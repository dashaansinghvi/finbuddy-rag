"""Steps 4-5 of the pipeline: retrieve -> generate a grounded answer (or decline).

Generation is EXTRACTIVE: the answer is built only from sentences that exist in the
retrieved official passages, each tagged with a [n] citation. Nothing is invented,
so the bot cannot hallucinate a rule or a number that the RBI never wrote.

Two guards decide when to DECLINE:
  1. Scope guard  - topics the team chose to leave out (investing tips, mutual funds,
                    crypto, tax filing...). Reason: the dataset has no authoritative
                    content on them and wrong advice there costs real money.
  2. Evidence guard - if the best passage is not similar enough to the question
                    (cosine < MIN_SCORE, or re-ranker score < MIN_RERANK), the
                    dataset does not cover it -> decline.

Retrieval is two-stage: FAISS finds 12 candidates fast (bi-encoder), then a small
cross-encoder re-reads question + passage together and re-orders them (more accurate).
"""
import json
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import faiss
import numpy as np

from .embed import embed_query, rerank

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

CANDIDATES = 12      # passages pulled from FAISS, then re-ranked
MIN_SCORE = 0.60     # evidence guard 1: best cosine similarity (bi-encoder)
MIN_RERANK = -5.5    # evidence guard 2: best cross-encoder score (relevant > -5, off-topic < -7.9; was -4.0, which wrongly declined plain budgeting questions)
KEEP_WITHIN = 1.5    # also cite passages whose rerank score is within this of the best
MAX_SENTENCES = 4

OUT_OF_SCOPE = [
    (r"\bmutual funds?\b|\bsips?\b|\bnav\b|\belss\b|\bindex funds?\b",
     "mutual funds and SIPs"),
    (r"\bstocks?\b|\bshare market\b|\bshares to buy\b|\bnifty\b|\bsensex\b|\bintraday\b|\btrading\b|\bipo\b|\bmultibagger\b",
     "stock picks and trading"),
    (r"\bcrypto\w*\b|\bbitcoin\b|\bethereum\b|\bnft\b|\bdogecoin\b",
     "crypto"),
    (r"\bincome tax\b|\bitr\b|\btax(?:es)?\b|\bgst\b|\b80c\b",
     "tax filing"),
    (r"\binsurance (?:policy|plan|premium)\b|\bterm plan\b|\bulip\b",
     "insurance products"),
    (r"\bbank statement\b|\b(?:can|could|will) (?:you|finbuddy)\b.{0,20}\b(?:read|access|scan|track|check)\b.{0,15}\b(?:sms|messages|inbox|bank account)\b"
     r"|\b(?:connect|link|sync)\b.{0,10}\b(?:bank|upi|sms|account)\b|\bupi history\b",
     "connecting your bank, SMS or UPI history (FinBuddy never asks for these)"),
]


@dataclass
class Source:
    n: int
    title: str
    publisher: str
    loc: str
    heading: str
    url: str
    text: str
    score: float


@dataclass
class Answer:
    status: str                       # "answered" | "declined_scope" | "declined_evidence" | "empty"
    text: str
    sources: list = field(default_factory=list)
    top_score: float = 0.0
    rerank_score: float = 0.0
    retrieved: list = field(default_factory=list)   # (score, heading) for the "how it works" view
    topic: str = ""                                 # which "next step" applies (see NEXT_STEPS)


@lru_cache(maxsize=1)
def load():
    index = faiss.read_index(str(DATA / "index.faiss"))
    chunks = json.loads((DATA / "chunks.json").read_text(encoding="utf-8"))
    return index, chunks


def retrieve(query: str, k: int = CANDIDATES):
    """Dense retrieval: cosine similarity between the question and every chunk (FAISS)."""
    index, chunks = load()
    scores, ids = index.search(embed_query(query), k)
    return [(float(s), chunks[i]) for s, i in zip(scores[0], ids[0]) if i >= 0]


def scope_check(query: str):
    q = query.lower()
    for pattern, label in OUT_OF_SCOPE:
        if re.search(pattern, q):
            return label
    return None


# Student wording the guides never use ("allowance", "pocket money", "paisa"). Questions about
# handling everyday money are mapped onto the guides' own words before retrieval, so slang like
# "my paisa keeps vanishing" finds FAME Message 1 (Budgeting, Saving). Applied to the retrieval
# query only; the scope check runs on the original and the evidence guard still runs on the result.
_MONEY_WORDS = re.compile(r"\b(allowance|pocket\s?money|stipend|paisa|pocket|my money|spending money|"
                          r"expenses?|spending|spends?|overspend\w*|wast\w* money)\b", re.I)
_HANDLE_WORDS = re.compile(r"\b(manage|managing|track|control|plan|planning|save|saving|budget\w*|vanish\w*|"
                           r"runs? out|ran out|finish\w*|over\s?spend\w*|wast\w*|wisely|stretch|last|divide|"
                           r"handle|enough|leak\w*|disappear\w*)\b", re.I)
_STUDENT_WORDS = re.compile(r"\b(allowance|pocket\s?money|stipend|paisa)\b", re.I)
# other topics the guides cover: never hijack these into "budgeting"
_OTHER_TOPIC = re.compile(r"\b(loan|borrow\w*|credit|card|upi|otp|pin|fraud|scam|bank fails?|insur\w*|interest|"
                          r"inflation|complain\w*|ombudsman|atm|deposit|fd|account|cheque|note|coin|rupee|"
                          r"bet\w*|gambl\w*|tax\w*|earn\w*|make money|making money|invest\w*|lend\w*|rent|split\w*|"
                          r"stock|share|crypto|trip|buy|laptop|phone)\b", re.I)
BUDGET_QUERY = "How do I make a budget to control my expenses and save part of my income?"


def is_budget_intent(query: str) -> bool:
    """Everyday money handling in student words (allowance, pocket money, overspending...)."""
    if _OTHER_TOPIC.search(query):
        return False
    if _STUDENT_WORDS.search(query):
        return True
    return bool(_MONEY_WORDS.search(query) and _HANDLE_WORDS.search(query))


def _expand(query: str) -> str:
    if is_budget_intent(query):
        return BUDGET_QUERY + " " + query
    return query


def _split_sentences(text: str, heading: str) -> list[str]:
    title = heading.split(": ", 1)[-1]
    text = re.sub(r"^Message \d+\s*" + re.escape(title) + r"\s*", "", text)   # drop the page's title line
    text = re.sub(r"\b[A-Z]{4,}(?: [A-Z]{3,})*\s+(?=[A-Z][a-z])", "", text)    # drop ALL-CAPS banners
    text = re.sub(r"`\s?(?=\d)", "₹", text)   # the PDFs' rupee glyph extracts as a backtick
    # FAME prints its saving formula as two bare lines; join them into one readable sentence
    text = re.sub(r"(Saving = Income - Expenditure)\s+(Expenditure = Income - Saving)\s+", r"\1, so \2. ", text)
    parts = re.split(r"(?<=[.?!])\s+(?=[A-Z•(])|\s+•\s+", text)
    out = []
    for p in parts:
        p = p.strip(" •")
        if 7 <= len(p.split()) <= 85 and not p.endswith("?"):
            out.append(p)
    return out


# "Next step" lines shown under an answer, chosen by the topic of the best source. Each one is
# either an action inside FinBuddy, or a close paraphrase of a FAME line with its page cited.
# They are fixed, checked text: nothing here is generated.
NEXT_STEPS = [
    ("budget", r"^Message 1:",
     "Log this week's spends here (type `cafe 350`), then open **My Money**: comparing your plan with "
     "what you actually spent shows where the money went *(RBI FAME, Message 1, p. 7)*."),
    ("save", r"^Message (2|7|8|9|10|11):",
     "Pick a goal in **Gullak** to see how much to put aside each day. Keep part of your savings "
     "where you can withdraw it when needed *(RBI FAME, Message 1, p. 8)*."),
    ("loan", r"[Ll]oan", None),
    ("upi", r"^Message (12|13):",
     "Never share your PIN or OTP with anyone *(RBI FAME, Message 2, p. 10)*. If you see a payment you "
     "didn't make, inform your bank immediately *(Message 14, p. 31)*."),
    ("fraud", r"^Message (14|15|16|19):|^\d+\. |^(General|For Safe)",
     "If money has already gone, tell your bank right away. If it wasn't your fault and you report within "
     "3 working days, you have no liability; if a PIN or OTP was shared, you bear the loss until you report "
     "*(RBI FAME, Message 16, pp. 34-35)*."),
    ("complain", r"^Message (17|21|22):",
     "Complain to your bank first. No reply in 30 days, or not happy with it? File free on the RBI CMS "
     "portal, cms.rbi.org.in *(RBI FAME, Message 21, pp. 44-45)*."),
    ("credit", r"^Message 3:",
     "You can get one free full credit report, with your score, once a year *(RBI FAME, Message 3, p. 11)*."),
    ("loan", r"^Message (6|25):|[Ee]ducation [Ll]oan|Q\d",
     "Before borrowing through an app, check on the bank/NBFC's own website that the app is linked to an "
     "RBI-regulated lender *(RBI FAME, Message 25, p. 52)*."),
    ("deposit", r"^Message 20:|DICGC|[Dd]eposit [Ii]nsurance",
     "Check that your bank is on DICGC's list of insured banks *(RBI FAME, Message 20, p. 42)*."),
]
# a number counts as the allowance only when it sits next to an allowance word
_AMOUNT = re.compile(r"(?:allowance|pocket\s?money|stipend|income|budget)\D{0,15}?(?:₹|rs\.?|inr)?\s*(\d[\d,]*)\s*(k\b)?"
                     r"|(?:₹|rs\.?|inr)?\s*(\d[\d,]*)\s*(k\b)?\s*(?:rs|rupees)?\s*(?:as\s+|of\s+)?(?:my\s+|monthly\s+)*"
                     r"(?:allowance|pocket\s?money|stipend|income|budget)", re.I)


_ASKS_ADVICE = re.compile(r"\b(what (?:should|do|can) i|how (?:do|can|should) i|should i|what to do|tips?)\b", re.I)
_ADVICE = re.compile(r"\b(never|always|do not|don't|should|must|ensure|avoid|report|inform|check|verify|contact|"
                     r"approach|lodge|set aside|keep)\b", re.I)


def _topic(heading: str, title: str, budget: bool) -> str:
    if budget:
        return "budget"
    if "Education Loans" in title:
        return ""            # the loan-app step does not fit education-loan FAQs
    for key, pat, _ in NEXT_STEPS:
        if re.search(pat, heading) \
                or (key == "deposit" and title.startswith("Deposit insurance")) \
                or (key == "fraud" and title.startswith("BE(A)WARE")):
            return key
    return ""


def worked_example(query: str, allowance: float | None) -> str:
    """Budget arithmetic on the student's own number. The rule (save first) is FAME's; the
    10% is only an example amount and is labelled as such."""
    m = _AMOUNT.search(query)
    amt = None
    if m:
        num, k = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
        amt = float(num.replace(",", "")) * (1000 if k else 1)
        if not 500 <= amt <= 500000:
            amt = None
    if amt is None and allowance:
        amt = float(allowance)
    whose = "your" if amt else "an example"
    amt = amt or 10000.0
    save = round(amt * 0.10 / 50) * 50 or 50
    spend = amt - save
    return (f"**Try it with your numbers** · {whose} allowance of ₹{amt:,.0f}/month\n"
            f"1. The guide's rule: set aside savings *before* you spend anything *(RBI FAME, Message 1, p. 8)*. "
            f"Say you put away 10% first: **₹{save:,.0f}**.\n"
            f"2. That leaves **₹{spend:,.0f}** to spend, about **₹{spend / 30:,.0f} a day** or "
            f"₹{spend * 7 / 30:,.0f} a week.\n"
            f"3. Saving = Income − Expenditure *(p. 8)*: if you spend less than ₹{spend:,.0f}, the rest is extra savings.\n\n"
            f"*The 10% is just an example amount; pick what fits you.*")


def answer(query: str, allowance: float | None = None) -> Answer:
    query = (query or "").strip()
    if len(query) < 3:
        return Answer("empty", "Ask me a money question, e.g. *How do I start budgeting?*")

    topic = scope_check(query)
    if topic:
        return Answer(
            "declined_scope",
            f"I can't help with **{topic}**. My knowledge comes only from RBI and DICGC "
            "consumer guides (budgeting, saving, credit, loans, digital payments, fraud safety, "
            "deposit insurance), and they don't give advice on this. For investments, talk to a "
            "SEBI-registered adviser.",
        )

    search_q = _expand(query)
    hits = retrieve(search_q)
    dense_top = hits[0][0] if hits else 0.0
    ce = rerank(search_q, [f"{c['heading']}. {c['text']}" for _, c in hits])
    ranked = sorted(zip(ce, hits), key=lambda x: -x[0])
    ce_top = ranked[0][0] if ranked else -99.0
    retrieved = [(round(r, 2), round(d, 3), c["heading"], c["loc"]) for r, (d, c) in ranked[:5]]
    if dense_top < MIN_SCORE or ce_top < MIN_RERANK:
        return Answer(
            "declined_evidence",
            "I don't have a reliable source for that, so I won't guess. I only answer from "
            "official RBI/DICGC guides on budgeting, saving, credit scores, loans, UPI and "
            "card safety, frauds and deposit insurance. Try rephrasing, or ask about one of those.",
            top_score=dense_top, rerank_score=ce_top, retrieved=retrieved,
        )

    used = [(r, c) for r, (d, c) in ranked if r >= max(ce_top - KEEP_WITHIN, MIN_RERANK)][:3]
    budget = is_budget_intent(query) and used[0][1]["heading"].startswith("Message 1:")
    if budget and not any("BEFORE you spend" in c["text"] for _, c in used):
        # budgeting questions also get FAME's saving rule (p. 8), the most useful line for students
        _, chunks = load()
        extra = next((c for c in chunks if "BEFORE you spend" in c["text"]), None)
        if extra:
            used.append((used[-1][0], extra))
    sources = [Source(n, c["title"], c["publisher"], c["loc"], c["heading"], c["url"], c["text"], r)
               for n, (r, c) in enumerate(used, start=1)]

    # Generation = pick the sentences (from the cited passages only) that best answer the question
    cands = [(src.n, s) for src in sources for s in _split_sentences(src.text, src.heading)]
    if not cands:
        cands = [(src.n, src.text[:400]) for src in sources]
    src_score = {src.n: src.score for src in sources}
    # sentence relevance + a nudge towards sentences from the best-ranked passage
    sims = np.asarray(rerank(search_q if budget else query, [s for _, s in cands])) + 0.5 * np.asarray([src_score[n] for n, _ in cands])
    # "what should I do" questions: prefer the guide's own advice lines over descriptions of the problem
    if _ASKS_ADVICE.search(query):
        sims = sims + 2.5 * np.asarray([bool(_ADVICE.search(s)) for _, s in cands])
    order = np.argsort(-np.asarray(sims))
    # drop sentences far weaker than the best one (budgeting: every candidate is from FAME Message 1)
    floor = -8.5 if budget else max(float(sims[order[0]]) - 8.0, -6.0)
    picked, seen = [], set()
    for i in order:
        n, s = cands[i]
        key = s[:60].lower()
        if key in seen or (picked and sims[i] < floor):
            continue
        seen.add(key)
        picked.append((n, s))
        if len(picked) == MAX_SENTENCES:
            break

    # renumber the cited sources 1..k in the order they are first used
    renum = {}
    for n, _ in picked:
        renum.setdefault(n, len(renum) + 1)
    lines = [f"- {s} **[{renum[n]}]**" for n, s in picked]
    sources = sorted((src for src in sources if src.n in renum), key=lambda x: renum[x.n])
    for src in sources:
        src.n = renum[src.n]
    # Layout: the strongest line first, then the rest, then (budgeting only) a worked example
    # on the student's own number, then one checked next step. Every fact stays cited.
    text = "**In short:** " + lines[0][2:]
    if len(lines) > 1:
        text += "\n\n**More from the guides**\n" + "\n".join(lines[1:])
    topic = _topic(sources[0].heading, sources[0].title, budget)
    if budget:
        text += "\n\n" + worked_example(query, allowance)
    step = next((t for k, _, t in NEXT_STEPS if k == topic and t), "")
    text += "\n\n**Next step:** " + (step or "open the source below to read the full section.")
    return Answer("answered", text, sources=sources, top_score=dense_top, rerank_score=ce_top,
                  retrieved=retrieved, topic=topic)
