"""Steps 1-3 of the pipeline: chunk -> embed -> store in a FAISS vector index.

Input : data/sources/*.json   (made by prepare_sources.py)
Output: data/chunks.json      (the text + citation of every chunk)
        data/index.faiss      (one 384-d vector per chunk, cosine similarity)

Chunking choice: ~150 words, cut on sentence boundaries, 30 words of overlap so an
idea that crosses a cut still lands whole in one chunk. A short FAQ answer is kept
as one chunk (the question + its answer belong together).

Usage:  python scripts/build_index.py
"""
import json
import re
import sys
from pathlib import Path

import faiss
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from finbuddy.embed import embed_passages  # noqa: E402

SRC = ROOT / "data" / "sources"
TARGET_WORDS, OVERLAP_WORDS, MIN_WORDS = 150, 30, 25


def sentences(text: str) -> list[str]:
    text = re.sub(r"\n(?=•)", " ", text)               # keep bullets inside their sentence
    parts = re.split(r"(?<=[.?!:])\s+(?=[A-Z0-9•(\"'])|\n(?=[A-Z0-9•])", text)
    return [p.replace("\n", " ").strip() for p in parts if p.strip()]


def chunk_section(text: str) -> list[str]:
    words = text.split()
    if len(words) <= TARGET_WORDS * 1.3:
        return [" ".join(words)]
    chunks, cur = [], []
    for s in sentences(text):
        cur.append(s)
        if sum(len(x.split()) for x in cur) >= TARGET_WORDS:
            chunks.append(" ".join(cur))
            tail, n = [], 0                                # carry ~30 words of overlap
            for x in reversed(cur):
                if n >= OVERLAP_WORDS:
                    break
                tail.insert(0, x)
                n += len(x.split())
            cur = tail if n < TARGET_WORDS else []
    if cur and sum(len(x.split()) for x in cur) >= MIN_WORDS:
        chunks.append(" ".join(cur))
    return chunks


def main():
    chunks = []
    for path in sorted(SRC.glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        for sec in doc["sections"]:
            for i, text in enumerate(chunk_section(sec["text"])):
                chunks.append({
                    "id": len(chunks),
                    "source_id": doc["id"],
                    "title": doc["title"],
                    "publisher": doc["publisher"],
                    "year": doc["year"],
                    "url": doc["url"],
                    "loc": sec["loc"],
                    "heading": sec["heading"],
                    "text": text,
                })
    # Embed heading + text: the heading carries the topic (e.g. "Message 3: Credit Scores").
    vecs = embed_passages([f"{c['heading']}. {c['text']}" for c in chunks])
    index = faiss.IndexFlatIP(vecs.shape[1])
    index.add(vecs)
    faiss.write_index(index, str(ROOT / "data" / "index.faiss"))
    (ROOT / "data" / "chunks.json").write_text(json.dumps(chunks, ensure_ascii=False, indent=1), encoding="utf-8")
    lens = [len(c["text"].split()) for c in chunks]
    print(f"chunks={len(chunks)} dim={vecs.shape[1]} words/chunk min={min(lens)} "
          f"median={int(np.median(lens))} max={max(lens)}")
    for sid in sorted({c['source_id'] for c in chunks}):
        print(f"  {sid:26s} {sum(c['source_id'] == sid for c in chunks)}")


if __name__ == "__main__":
    main()
