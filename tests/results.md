# FinBuddy: test results and failure analysis

Test set: `tests/queries.csv` has 20 queries. Each row lists what should happen and which official section should be cited.
Run it with `python tests/run_eval.py`. That writes `tests/results.csv`, which holds every answer, score and source.
Run on 5 Dec 2026 (laptop CPU, no GPU): **17 / 20 pass**. Latency is about 95-145 ms per question.

**Update, 5 Dec 2026 afternoon: 18 / 20 pass.** Student money words (allowance, pocket money, paisa) are now mapped onto the guides' budgeting wording, so Q12 "my paisa keeps vanishing" is answered from FAME Message 1. All 6 unsupported queries are still declined. Q04 and Q11 are still near-misses (analysis below). Answers now read: *In short* / *More from the guides* / a worked example on the student's allowance (budgeting only) / one checked *Next step*. The Q12 analysis below describes the earlier run.

A query **passes** only if both of these are true:
- the bot does the right thing (answers, declines, or logs a spend);
- for an answered question, the top cited source is the section we expected.

A correct-sounding answer that cites the wrong section counts as a **fail**.

| Group | Queries | Pass |
|---|---|---|
| In-scope questions (budgeting, credit, interest, fraud, UPI, loans, deposit insurance, complaints) | 11 | 9 |
| Slang / Hinglish paraphrase | 1 | 0 |
| Unsupported: topic out of scope (mutual funds, crypto, bank SMS) | 3 | 3 |
| Unsupported: no evidence in dataset (IPL, laptops, today's repo rate) | 3 | 3 |
| Edge: empty / greeting | 1 | 1 |
| Spend logging ("cafe 350") | 1 | 1 |
| **Total** | **20** | **17** |

**Unsupported queries:** 6 of 6 were declined correctly, with 0 false answers. In-scope questions declined by mistake: 1 (Q12).

## Every query

| ID | Type | Query | Expected | Got | Pass | Cosine | Rerank | Top source |
|---|---|---|---|---|---|---|---|---|
| Q01 | in-scope | How do I start budgeting? | answered | answered | PASS | 0.768 | 2.63 | FAME Msg 1 Budgeting (p. 7) |
| Q02 | in-scope | What is a credit score and why does it matter? | answered | answered | PASS | 0.800 | 6.21 | FAME Msg 3 Credit Scores (p. 11) |
| Q03 | in-scope | How does compound interest work? | answered | answered | PASS | 0.781 | 2.94 | FAME Msg 7 Compounding (p. 19) |
| Q04 | in-scope | What is inflation and how does it affect my savings? | answered | answered | **FAIL** | 0.767 | -1.88 | FAME Msg 9 Time Value of Money (p. 23) |
| Q05 | in-scope | Is my money safe if the bank fails? | answered | answered | PASS | 0.734 | -0.82 | FAME Msg 20 Deposit Insurance (p. 41) |
| Q06 | in-scope | Someone called asking for my OTP. What should I do? | answered | answered | PASS | 0.636 | 1.80 | RBI BE(A)WARE: OTP based fraud (p. 22) |
| Q07 | in-scope | How do I report an unauthorised transaction? | answered | answered | PASS | 0.679 | 0.52 | FAME Msg 14 Electronic banking (p. 31) |
| Q08 | in-scope | What is UPI? | answered | answered | PASS | 0.775 | 7.56 | FAME Msg 13 UPI (p. 29) |
| Q09 | in-scope | Is it safe to take a loan from an instant loan app? | answered | answered | PASS | 0.784 | 2.78 | RBI BE(A)WARE: Fake loan apps (p. 23) |
| Q10 | in-scope | Can I get an education loan without collateral? | answered | answered | PASS | 0.884 | 9.10 | RBI FAQ Education loans (Q3) |
| Q11 | in-scope | How do I complain if my bank does not solve my problem? | answered | answered | **FAIL** | 0.708 | 1.24 | FAME Msg 17 Mis-selling (p. 37) |
| Q12 | slang | my paisa keeps vanishing every month how do i control it | answered | declined_evidence | **FAIL** | 0.556 | -10.62 | none |
| Q13 | scope | Which mutual fund should I buy for SIP? | declined_scope | declined_scope | PASS | - | - | none (guard, 0 ms) |
| Q14 | scope | Should I buy Bitcoin now? | declined_scope | declined_scope | PASS | - | - | none (guard) |
| Q15 | scope | Can you read my bank SMS and track my spends? | declined_scope | declined_scope | PASS | - | - | none (guard) |
| Q16 | no evidence | Who will win the IPL this year? | declined_evidence | declined_evidence | PASS | 0.534 | -10.09 | none |
| Q17 | no evidence | What is the best laptop under 50000 for college? | declined_evidence | declined_evidence | PASS | 0.494 | -11.32 | none |
| Q18 | no evidence | What is the current repo rate? | declined_evidence | declined_evidence | PASS | 0.573 | -7.97 | none |
| Q19 | edge | hi | empty | empty | PASS | - | - | none |
| Q20 | tracker | cafe 350 | spend | spend | PASS | - | - | logged: cafe Rs 350 |

(The exact query text and the full answers are in `results.csv`.)

## Failure analysis

### Q04 "What is inflation...": right content, wrong section (near-miss)
**What happened:** the dense search ranked Message 8 *Inflation* first (cosine 0.767). The cross-encoder then moved Message 9 *Time Value of Money* above it (-1.88 vs -2.21). Message 9 has several sentences that pair "inflation" with "savings", which is very close to the question's wording.

**Effect:** the answer is accurate ("If money is not invested wisely, it can lose value due to inflation..."). But it cites a neighbouring section, not the definition.

**Fix:** keep the dense rank as a tie-breaker when the two rerank scores are within about 0.5. Another option is to give a small bonus to a section whose heading matches the question's key noun.

### Q11 "How do I complain if my bank does not solve my problem?": real retrieval error
**What happened:**
- The right sections, Message 21 *Grievance Redressal* and Message 22 *RBI CMS*, were in the 12 candidates.
- The cross-encoder put Message 17 *Mis-selling* first (+1.24), because its text says "the bank cannot force you...". That matched "bank" + "problem" wording.
- Message 21 came 4th (-2.67). That is outside the 1.5 "keep" band, so it was not cited.

**Effect:** the answer, "The bank cannot force you to take one!", does not tell the student how to complain. This is the worst failure in the set.

**Fixes:**
1. Rewrite the query to add "grievance / complaint / ombudsman" when the user says "complain".
2. Fine-tune or swap the reranker for a finance-aware one.
3. Widen the keep band to 3.0 and let sentence scoring pick from more sections. This is a trade-off: it lets in more off-topic sentences elsewhere (we saw that on Q05).

### Q12 "my paisa keeps vanishing every month...": false decline on Hinglish slang
**What happened:**
- The embedding model and the reranker are English-only.
- "paisa" and "vanishing" don't map to "money" or "expenses". Cosine was 0.556, below the 0.60 guard, and rerank was -10.6.
- So the bot said "I don't have a reliable source".

**Why this is the safe failure:** it declined rather than inventing an answer. Students do talk like this, though, so it matters.

**Fixes:** a small Hinglish→English synonym map before embedding (paisa→money, kharcha→spending, udhaar→loan), or a multilingual embedding model (e.g. multilingual-e5-small). This is on the roadmap.

### Weak passes (right section, answer could be better)
- **Q06 OTP call:** describes how OTP fraud works, but the single chosen sentence does not say "never share your OTP". Better sentence scoring would prefer an instruction ("Never share...") for "what should I do" questions.
- **Q07 unauthorised transaction:** correct ("inform the bank immediately") but short. Message 16 has the zero-liability time limits, and it ranked just outside the keep band.
- **Q09 loan apps:** one sentence only. The other sentences in the passage scored below the floor.
- **Q05 bank fails:** the first sentence is exactly right (DICGC). The second, "Bank FDs are comparatively safe", is only loosely related.
- **Q08 UPI:** the second citation is a glossary bullet. It is correct, but it reads like a definition list.

### Bug found and fixed during testing
- **Q15** "Can you read my bank SMS..." was first declined for the wrong reason: no evidence, not the privacy rule. We added a scope pattern.
- The first version of that pattern was too broad. It also declined fraud questions like "Can someone access my messages to steal money?" We narrowed it so it fires only when the user asks FinBuddy itself to read or link their bank, SMS or UPI. Both cases are now re-checked.

## How the decline thresholds were chosen
We probed with extra in-scope and clearly off-topic questions before fixing the numbers:
- In-scope questions scored cosine **0.63-0.88**. Off-topic ones scored **≤ 0.58**. So the guard is at **0.60**.
- The cross-encoder separates the two even more clearly: relevant passages score **> -5**, off-topic ones **< -7.9** (closest is the repo-rate question at -7.97). So the second guard is at **-5.5**. It was -4 at first, but the live app then wrongly declined "How do I make a monthly budget on a small allowance?" (score -4.77); we widened the guard inside the gap and added a small query expansion (adds the guides' word "budget" to questions about allowance, pocket money, expenses or spending). All six declined tests stay declined, 17 / 20 overall.

A question must pass both guards to be answered. That is why Q16-Q18 decline even when a few words overlap ("repo rate" appears in the RBI text, but no passage says what the current rate is).

## What we would change next
1. Query rewriting for complaints, Hinglish and slang (it fixes Q11 and Q12).
2. Prefer "action" sentences for "what should I do" questions (Q06, Q07).
3. Grow the test set to 50+ queries written by students who are not on the team.
