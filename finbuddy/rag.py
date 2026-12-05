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
MAX_SENTENCES = 3

OUT_OF_SCOPE = [
    (r"\bmutual funds?\b|\bsips?\b|\bnav\b|\belss\b|\bindex funds?\b",
     "mutual funds and SIPs"),
    (r"\bstocks?\b|\bshare market\b|\bshares to buy\b|\bnifty\b|\bsensex\b|\bintraday\b|\btrading\b|\bipo\b|\bmultibagger\b",
     "stock picks and trading"),
    (r"\bcrypto\w*\b|\bbitcoin\b|\bethereum\b|\bnft\b|\bdogecoin\b",
     "crypto"),
    (r"\bincome tax\b|\bitr\b|\btax (?:return|filing|slab|saving)\b|\bgst\b|\b80c\b",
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


# Student wording the guides never use ("allowance", "pocket money"). If a question is about
# handling everyday money, add the guides' own word "budget" before retrieval. Applied to the
# retrieval query only; the scope check and the evidence guard still run on the result.
_MONEY_WORDS = re.compile(r"\b(allowance|pocket money|expenses?|spending|spends|paisa|pocket)\b", re.I)
_HANDLE_WORDS = re.compile(r"\b(manage|track|control|plan|save|budget|vanish\w*)\b", re.I)


def _expand(query: str) -> str:
    if _MONEY_WORDS.search(query) and _HANDLE_WORDS.search(query) and "budget" not in query.lower():
        return query + " (budget)"
    return query


def _split_sentences(text: str, heading: str) -> list[str]:
    title = heading.split(": ", 1)[-1]
    text = re.sub(r"^Message \d+\s*" + re.escape(title) + r"\s*", "", text)   # drop the page's title line
    text = re.sub(r"\b[A-Z]{4,}(?: [A-Z]{3,})*\s+(?=[A-Z][a-z])", "", text)    # drop ALL-CAPS banners
    parts = re.split(r"(?<=[.?!])\s+(?=[A-Z•(])|\s+•\s+", text)
    out = []
    for p in parts:
        p = p.strip(" •")
        if 7 <= len(p.split()) <= 60 and not p.endswith("?"):
            out.append(p)
    return out


def answer(query: str) -> Answer:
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
    sources = [Source(n, c["title"], c["publisher"], c["loc"], c["heading"], c["url"], c["text"], r)
               for n, (r, c) in enumerate(used, start=1)]

    # Generation = pick the sentences (from the cited passages only) that best answer the question
    cands = [(src.n, s) for src in sources for s in _split_sentences(src.text, src.heading)]
    if not cands:
        cands = [(src.n, src.text[:400]) for src in sources]
    src_score = {src.n: src.score for src in sources}
    # sentence relevance + a nudge towards sentences from the best-ranked passage
    sims = np.asarray(rerank(query, [s for _, s in cands])) + 0.5 * np.asarray([src_score[n] for n, _ in cands])
    order = np.argsort(-np.asarray(sims))
    floor = max(float(sims[order[0]]) - 4.0, -6.0)     # drop sentences far weaker than the best one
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
    text = "Here's what the official guides say:\n\n" + "\n".join(lines)
    return Answer("answered", text, sources=sources, top_score=dense_top, rerank_score=ce_top,
                  retrieved=retrieved)
