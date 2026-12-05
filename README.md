# FinBuddy 🪙: a money buddy for college students (RAG chatbot)

FinBuddy helps Indian college students manage pocket money. It has two parts:

1. **Ask:** a question-answering chatbot built with **RAG** (Retrieval-Augmented Generation) over official
   **RBI and DICGC** consumer-education documents. Every answer quotes the guide and shows its **source**
   (document, page and link). If the guides don't cover a question, FinBuddy **declines** instead of guessing.
2. **Track:** log spends in chat ("cafe 350"). It finds spending holes, gives advice for next month,
   runs a savings goal (gullak), gives a Financial Health Score and offers a daily money quiz. All of this runs in your browser session.
   It never needs bank data, SMS or UPI history.

**Live app:** https://finbuddy-rag-students.streamlit.app **Stack:** Python, Streamlit, fastembed (BAAI/bge-small-en-v1.5),
FAISS, ms-marco MiniLM cross-encoder. No paid API and no API key.

---

## 1. Problem and users

- **Problem:** first-year students get a monthly allowance and run out of it by the third week. They don't know where it went.
  They also meet loan apps, OTP scams and "UPI refund" frauds, and free advice online is often wrong or selling something.
- **Users:** Indian college students aged 17-23 who live on Rs 5,000-20,000 a month.
- **What they need:** quick, *trustworthy* answers to basic money questions, plus a simple way to see where the money goes.
  "Trustworthy" is why we use RAG: the answer must come from an official source the student can open and check.

## 2. Dataset

These are four public documents from India's central bank and its deposit-insurance arm. They are aimed at ordinary people, in plain English.

| Source | Publisher | Year | What it covers | Chunks |
|---|---|---|---|---|
| [Financial Awareness Messages (FAME), 4th ed.](https://rbi.org.in/commonperson/images/FAME202426022024.pdf) | RBI (FIDD) | 2024 | 30 messages: budgeting, saving, credit score, compounding, inflation, UPI, cards, frauds, grievance redressal, deposit insurance | 69 |
| [BE(A)WARE: modus operandi of financial fraudsters](https://www.rbi.org.in/scripts/BS_PressReleaseDisplay.aspx?prid=53372) | RBI Ombudsman | 2022 | OTP fraud, fake loan apps, phishing, QR-code scams, SIM swap, etc. | 42 |
| [FAQs on Education Loans](https://rbi.org.in/Scripts/FAQView.aspx?Id=150) | RBI | 2023 | collateral, interest, grievance for education loans | 6 |
| [Deposit insurance FAQs](https://www.dicgc.org.in/FAQs) | DICGC (RBI subsidiary) | 2024 | what happens to deposits if a bank fails (Rs 5 lakh cover) | 25 |

- **Total:** 142 chunks, median 126 words each.
- **Note:** the BE(A)WARE booklet is linked from the RBI press release above. Its text was taken from a public copy of the same booklet (taxguru.in). Citations point to the official RBI page.

`data/sources/*.json` holds the cleaned text, split by section, with page numbers. `data/chunks.json` and `data/index.faiss`
hold the ready-made index, so the app starts without downloading anything except the two small models.

## 3. Pipeline (and why each choice)

```
 question ──► scope guard ──► embed ──► FAISS top-12 ──► cross-encoder re-rank ──► evidence guard ──► extractive answer + sources
                 │                                                              │
                 └─► decline (topic we chose not to cover)                      └─► decline (no good source)
```

| Step | What we did | Why |
|---|---|---|
| **Chunking** | ~150 words, cut on sentence boundaries, 30-word overlap. A short section or FAQ answer stays whole. | Large enough to hold one idea, small enough to cite precisely. Overlap keeps an idea that crosses a cut intact. |
| **Embeddings** | `BAAI/bge-small-en-v1.5` (384-d) via fastembed. We embed "heading + text". | Free, CPU-only (ONNX), ~67 MB, and strong on retrieval benchmarks for its size. The heading adds the topic ("Message 3: Credit Scores"). |
| **Vector store** | FAISS `IndexFlatIP` on normalised vectors (= cosine similarity) | Exact search. 142 vectors take under 1 ms. No server, and the index is a single file. |
| **Retrieval** | top-12 by cosine, then re-rank with the cross-encoder `ms-marco-MiniLM-L-6-v2` | The bi-encoder is fast but rough. The cross-encoder reads the question and passage together and orders them much better. |
| **Generation** | **Extractive**: pick the 1-3 sentences from the cited passages that best answer the question. Each is tagged [n]. | It cannot hallucinate. Every sentence exists in an official document. Free, with no LLM API. |
| **Decline: scope** | Regex guard for mutual funds/SIPs, stocks, crypto, tax filing, insurance products, and bank/SMS/UPI linking | Our dataset has no authoritative content on these, and wrong advice there costs real money. Linking bank data is a deliberate privacy no. |
| **Decline: evidence** | Answer only if best cosine ≥ 0.60 **and** best re-rank score ≥ -5.5 | Calibrated on test questions: in-scope 0.63-0.88, off-topic ≤ 0.58. Both guards must pass. |

**The UI (Streamlit):**
- the answer
- clickable source cards (document, page, the quoted passage, "open the original")
- a "Why this answer?" panel showing the retrieval scores
- clear badges for *Answered* / *Out of scope* / *No reliable source*
- an error message if the knowledge base fails to load
- empty states on every tab

## 4. Testing

`tests/queries.csv` has 20 varied queries:
- 11 in-scope
- 1 Hinglish/slang
- 3 out-of-scope
- 3 no-evidence
- 1 empty
- 1 spend log

Run:

```bash
python tests/run_eval.py      # writes tests/results.csv
```

**Result: 18/20 pass** (17/20 before the allowance update on 5 Dec). All 6 unsupported queries were declined correctly, and no answers were made up.
The failures were:
- an inflation question that cited the neighbouring section;
- a complaint question where the re-ranker preferred the "mis-selling" page;
- a Hinglish question ("my paisa keeps vanishing") that was declined because the models are English-only.

The full table and failure analysis are in **[tests/results.md](tests/results.md)**.

## 5. Run it yourself

```bash
python -m venv .venv && source .venv/bin/activate     # Python 3.12
pip install -r requirements.txt
streamlit run app.py
```

The first start downloads the two models (~150 MB) and then caches them. To rebuild the index after editing `data/sources`, run:

```bash
python scripts/build_index.py
```

(`scripts/prepare_sources.py` turns the raw downloaded PDFs/pages into `data/sources/*.json`. The raw files are not committed.)

## 6. Project layout

```
app.py                     Streamlit UI (Chat · My Money · Gullak · Daily quiz · How it works)
finbuddy/embed.py          embeddings + cross-encoder (fastembed)
finbuddy/rag.py            retrieve → re-rank → guards → extractive answer with citations
finbuddy/tracker.py        spend parser, categories, holes, advice, gullak, health score, quiz
scripts/prepare_sources.py raw docs → cleaned sections with page numbers
scripts/build_index.py     chunk → embed → FAISS
data/                      cleaned sources, chunks.json, index.faiss
tests/                     queries.csv, run_eval.py, results.csv, results.md
```

## 7. Limits and privacy

- It answers only from 4 documents, so many good questions (investing, tax) are out of scope on purpose.
- The models are English-only, so Hinglish and slang often get declined. Next steps: a synonym map or a multilingual model.
- The guides date from 2022-24. FinBuddy cannot give live numbers like today's repo rate, and says so.
- **Privacy:** spends you log stay in your browser session and are gone when you close the tab. There is no login, no bank, no SMS and no UPI linking.
- This is a student project for learning. It is not financial advice.
