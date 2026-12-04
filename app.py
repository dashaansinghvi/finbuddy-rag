"""FinBuddy: a money buddy for college students (Streamlit UI).

Chat answers money questions ONLY from official RBI / DICGC consumer guides (RAG,
with sources shown), and declines what those guides can't support. Around the chat:
a spend tracker (type "cafe 350"), spending holes + advice, a savings goal (gullak),
a Financial Health Score and a daily quiz.

Run:  streamlit run app.py
"""
from datetime import date, timedelta

import pandas as pd
import streamlit as st

from finbuddy import rag, tracker

st.set_page_config(page_title="FinBuddy · money buddy for students", page_icon="🪙", layout="wide")

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"], .stMarkdown, .stChatMessage { font-family: 'Inter', sans-serif; }
.block-container { padding-top: 1.6rem; max-width: 1100px; }
.fb-hero { display:flex; align-items:center; gap:.8rem; margin-bottom:.2rem; }
.fb-hero h1 { font-size:2rem; margin:0; color:#1c1f24; letter-spacing:-.02em; }
.fb-tag { color:#6b7280; margin:0 0 .6rem 0; }
.fb-pill { display:inline-block; padding:.15rem .55rem; border-radius:999px; font-size:.78rem; font-weight:600; }
.fb-ok { background:#ccfbf1; color:#0f766e; }
.fb-warn { background:#fef3c7; color:#92400e; }
.fb-info { background:#dbeafe; color:#1e40af; }
.fb-src { border-left:3px solid #14b8a6; padding:.35rem .7rem; margin:.35rem 0; background:#f8fafa; border-radius:4px; font-size:.86rem; }
.fb-score { font-size:3.2rem; font-weight:700; color:#1c1f24; line-height:1; }
</style>
""",
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------- state (session only)
def init_state():
    ss = st.session_state
    ss.setdefault("ledger", tracker.new_ledger())
    ss.setdefault("messages", [])
    ss.setdefault("allowance", 15000)
    ss.setdefault("goal", {"name": "Goa trip", "target": 9000.0, "deadline": date.today() + timedelta(days=90), "saved": 0.0})
    ss.setdefault("pending", None)


init_state()
ss = st.session_state


@st.cache_resource(show_spinner="Loading the knowledge base (first time only)…")
def warm_up():
    rag.load()
    rag.answer("What is a budget?")   # loads both models once per server
    return True


try:
    warm_up()
    KB_OK = True
except Exception as e:  # missing index / model download failure -> clear error state
    KB_OK = False
    KB_ERR = str(e)


# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.markdown("### 🪙 FinBuddy")
    ss.allowance = st.number_input("Monthly allowance / income (₹)", min_value=0, step=500, value=int(ss.allowance))
    c1, c2 = st.columns(2)
    if c1.button("Load sample month", use_container_width=True):
        ss.ledger = tracker.sample_ledger()
        ss.allowance = 15000
        st.rerun()
    if c2.button("Clear my data", use_container_width=True):
        ss.ledger = tracker.new_ledger()
        ss.messages = []
        st.rerun()
    st.markdown("**Try asking**")
    for q in ["How do I start budgeting?", "What is a credit score?", "Is my money safe if the bank fails?",
              "Someone asked for my OTP. What do I do?", "cafe 350", "Which mutual fund should I buy?"]:
        if st.button(q, key="ex_" + q, use_container_width=True):
            ss.pending = q
    st.divider()
    st.caption("🔒 Educational prototype. Your data stays in this browser session and is gone when you close it. "
               "Never type passwords, PINs, OTPs or account numbers. FinBuddy never asks for bank, SMS or UPI access.")
    st.caption("Answers come from RBI and DICGC consumer guides. Not financial advice.")


# ---------------------------------------------------------------- header
st.markdown('<div class="fb-hero"><span style="font-size:2rem">🪙</span><h1>FinBuddy</h1></div>', unsafe_allow_html=True)
st.markdown('<p class="fb-tag">Your money buddy for college. Log spends by chat, find where your money leaks, '
            'save for a goal, and ask money questions answered from official RBI guides, with sources.</p>',
            unsafe_allow_html=True)

if not KB_OK:
    st.error(f"The knowledge base could not load, so questions can't be answered right now. "
             f"Spend logging still works. Details: {KB_ERR}")

tab_chat, tab_money, tab_goal, tab_quiz, tab_how = st.tabs(
    ["💬 Chat", "📊 My Money", "🏺 Gullak (goal)", "🧠 Daily quiz", "⚙️ How it works"])


# ---------------------------------------------------------------- chat routing
def route(text: str) -> dict:
    """Decide what a chat message is: a spend to log, or a question for the RAG pipeline."""
    spends = tracker.parse_spend(text)
    if spends:
        ss.ledger = tracker.add_spends(ss.ledger, spends)
        lines = []
        for item, amt in spends:
            cat, vague = tracker.categorise(item)
            flag = " ⚠️ vague, try naming it" if vague else ""
            lines.append(f"- ₹{amt:,.0f} · **{item}** → {cat}{flag}")
        total = ss.ledger["amount"].astype(float).sum()
        left = ss.allowance - total
        msg = "Logged:\n" + "\n".join(lines) + f"\n\nThis month: ₹{total:,.0f} spent"
        if ss.allowance:
            msg += f", ₹{left:,.0f} left of ₹{ss.allowance:,.0f}."
        return {"kind": "spend", "text": msg}
    if not KB_OK:
        return {"kind": "error", "text": "Sorry, the knowledge base is not available right now, so I can't answer questions."}
    try:
        a = rag.answer(text)
    except Exception as e:
        return {"kind": "error", "text": f"Something went wrong while searching the guides ({type(e).__name__}). Please try again."}
    return {"kind": a.status, "text": a.text, "sources": [s.__dict__ for s in a.sources],
            "top": a.top_score, "ce": a.rerank_score, "retrieved": a.retrieved}


BADGE = {
    "answered": '<span class="fb-pill fb-ok">✓ grounded answer</span>',
    "declined_scope": '<span class="fb-pill fb-warn">✋ outside FinBuddy\'s scope</span>',
    "declined_evidence": '<span class="fb-pill fb-warn">✋ not in my sources</span>',
    "empty": '<span class="fb-pill fb-info">tip</span>',
    "spend": '<span class="fb-pill fb-info">📒 spend logged</span>',
    "error": '<span class="fb-pill fb-warn">⚠️ error</span>',
}


def show_reply(r: dict):
    st.markdown(BADGE.get(r["kind"], ""), unsafe_allow_html=True)
    st.markdown(r["text"])
    if r.get("sources"):
        with st.expander(f"Sources ({len(r['sources'])})", expanded=True):
            for s in r["sources"]:
                snippet = s["text"][:420] + ("…" if len(s["text"]) > 420 else "")
                st.markdown(
                    f'<div class="fb-src"><b>[{s["n"]}] {s["title"]}</b>, {s["publisher"]}, {s["loc"]}<br>'
                    f'<i>{s["heading"]}</i><br>{snippet}<br><a href="{s["url"]}" target="_blank">Open the original ↗</a></div>',
                    unsafe_allow_html=True)
    if r["kind"] in ("answered", "declined_evidence") and r.get("retrieved"):
        with st.expander("Why this answer? (retrieval scores)"):
            st.caption(f"Best cosine similarity {r['top']:.3f} (needs ≥ {rag.MIN_SCORE}) · "
                       f"best re-ranker score {r['ce']:.2f} (needs ≥ {rag.MIN_RERANK})")
            st.dataframe(pd.DataFrame(r["retrieved"], columns=["re-rank", "cosine", "section", "where"]),
                         hide_index=True, use_container_width=True)


with tab_chat:
    box = st.container(height=520, border=False)
    with box:
        if not ss.messages:
            with st.chat_message("assistant", avatar="🪙"):
                st.markdown("Hi! I'm FinBuddy. Two things I can do here:\n\n"
                            "1. **Log a spend**: just type it, like `cafe 350` or `spent 120 on auto`.\n"
                            "2. **Answer a money question** from official RBI guides, with sources. "
                            "Try *How do I start budgeting?*\n\n"
                            "If the guides don't cover something, I'll say so instead of guessing.")
        for m in ss.messages:
            with st.chat_message(m["role"], avatar="🪙" if m["role"] == "assistant" else "🙂"):
                if m["role"] == "user":
                    st.markdown(m["text"])
                else:
                    show_reply(m)
    typed = st.chat_input("Type a spend (cafe 350) or ask a money question…")
    query = typed or ss.pending
    if query:
        ss.pending = None
        ss.messages.append({"role": "user", "text": query})
        with box:
            with st.chat_message("user", avatar="🙂"):
                st.markdown(query)
            with st.chat_message("assistant", avatar="🪙"):
                with st.spinner("Searching the RBI guides…"):
                    reply = route(query)
                show_reply(reply)
        ss.messages.append({"role": "assistant", **reply})


# ---------------------------------------------------------------- my money
with tab_money:
    rep = tracker.analyse(ss.ledger, ss.allowance)
    if rep["empty"]:
        st.info("No spends yet. Type one in Chat (e.g. `cafe 350`), add one below, or press **Load sample month** in the sidebar.")
    else:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Spent this month", f"₹{rep['total']:,.0f}")
        m2.metric("Left", f"₹{rep['left']:,.0f}" if rep["left"] is not None else "-",
                  delta=None if rep["left"] is None else ("over budget" if rep["left"] < 0 else "on track"),
                  delta_color="inverse" if (rep["left"] or 0) < 0 else "normal")
        m3.metric("Vague spends", f"₹{rep['vague_total']:,.0f}")
        m4.metric("'Wants'", f"₹{rep['wants_total']:,.0f}")
        c1, c2 = st.columns([1.1, 1])
        with c1:
            st.markdown("##### Where it went")
            st.bar_chart(rep["by_cat"], color="#14b8a6", horizontal=True)
        with c2:
            st.markdown("##### 🕳️ Spending holes")
            for h in rep["holes"] or ["No big holes found. Nice."]:
                st.markdown(f"- {h}")
            st.markdown("##### 📅 Advice for next month")
            for a in rep["advice"]:
                st.markdown(f"- {a}")

    st.markdown("##### Financial Health Score")
    with st.form("score"):
        f1, f2, f3, f4 = st.columns(4)
        saving = f1.number_input("Saved per month (₹)", min_value=0, step=100, value=1500)
        borrowed = f2.number_input("Borrowed from friends/apps (₹)", min_value=0, step=100, value=0)
        dues = f3.number_input("Card / BNPL due (₹)", min_value=0, step=100, value=0)
        missed = f4.checkbox("Missed a payment this month")
        go = st.form_submit_button("Calculate my score")
    if go:
        spent = 0 if rep["empty"] else rep["total"]
        hs = tracker.health_score(ss.allowance, spent, 0 if rep["empty"] else rep["vague_total"],
                                  0 if rep["empty"] else rep["wants_total"], saving, borrowed, dues, missed)
        if not hs["ok"]:
            st.warning(hs["msg"])
        else:
            s1, s2 = st.columns([1, 2])
            s1.markdown(f'<div class="fb-score">{hs["score"]}<span style="font-size:1.2rem;color:#6b7280">/100</span></div>'
                        f'<p>{hs["band"]}</p>', unsafe_allow_html=True)
            s2.progress(hs["saving"] / 40, text=f"Saving habits {hs['saving']}/40")
            s2.progress(hs["discipline"] / 35, text=f"Spending discipline {hs['discipline']}/35")
            s2.progress(hs["debt"] / 25, text=f"Debt management {hs['debt']}/25")
            for t in hs["tips"]:
                st.markdown(f"- {t}")

    st.markdown("##### Your spends")
    with st.form("add", clear_on_submit=True):
        a1, a2, a3 = st.columns([2, 1, 1])
        item = a1.text_input("What", placeholder="e.g. chai")
        amt = a2.number_input("₹", min_value=0, step=10)
        add = a3.form_submit_button("Add")
    if add:
        if not item.strip() or amt <= 0:
            st.warning("Add a name and an amount above ₹0.")
        else:
            ss.ledger = tracker.add_spends(ss.ledger, [(item.strip().lower(), float(amt))])
            st.rerun()
    if len(ss.ledger):
        st.dataframe(ss.ledger.sort_values("date", ascending=False), hide_index=True, use_container_width=True)
        st.download_button("Download as CSV", ss.ledger.to_csv(index=False).encode(), "finbuddy_spends.csv", "text/csv")


# ---------------------------------------------------------------- gullak
with tab_goal:
    st.markdown("Pick a goal, and FinBuddy tells you how much to drop in the gullak each day.")
    g = ss.goal
    g1, g2 = st.columns(2)
    g["name"] = g1.text_input("Saving for", value=g["name"])
    g["target"] = g2.number_input("Target (₹)", min_value=0.0, step=500.0, value=float(g["target"]))
    g3, g4 = st.columns(2)
    g["deadline"] = g3.date_input("By", value=g["deadline"], min_value=date.today() + timedelta(days=1))
    g["saved"] = g4.number_input("Already saved (₹)", min_value=0.0, step=100.0, value=float(g["saved"]))
    plan = tracker.goal_plan(g["target"], g["deadline"], g["saved"])
    if not plan["ok"]:
        st.warning(plan["msg"])
    else:
        st.progress(plan["progress"], text=f"{g['name']}: ₹{g['saved']:,.0f} of ₹{g['target']:,.0f}")
        p1, p2, p3 = st.columns(3)
        p1.metric("Per day", f"₹{plan['per_day']:,.0f}")
        p2.metric("Per week", f"₹{plan['per_week']:,.0f}")
        p3.metric("Days left", plan["days"])
        if ss.allowance and plan["per_month"] > 0.3 * ss.allowance:
            st.warning(f"That's ₹{plan['per_month']:,.0f}/month, over 30% of your allowance. Push the date back or lower the target.")
        else:
            st.success(f"Drop **₹{plan['per_day']:,.0f} a day** in the gullak and you'll reach {g['name']} by "
                       f"{g['deadline']:%d %b %Y}.")


# ---------------------------------------------------------------- quiz
with tab_quiz:
    qi, q = tracker.quiz_of_the_day()
    st.markdown(f"**Today's question** ({date.today():%d %b})")
    st.markdown(f"### {q['q']}")
    pick = st.radio("Your answer", q["options"], index=None, key=f"quiz_{qi}")
    if pick is not None:
        if q["options"].index(pick) == q["a"]:
            st.success("Correct! 🔥 " + q["why"])
        else:
            st.error(f"Not quite. The answer is **{q['options'][q['a']]}**. " + q["why"])
    st.caption("One question a day. Every answer is checked against the RBI guides FinBuddy uses.")


# ---------------------------------------------------------------- how it works
with tab_how:
    _, chunks = rag.load() if KB_OK else (None, [])
    st.markdown(
        f"""
**The pipeline (RAG)**
1. **Dataset**: 4 official consumer guides from the RBI and DICGC, {len(chunks)} chunks.
2. **Chunking**: ~150 words, cut on sentence boundaries, 30-word overlap; short FAQ answers stay whole.
3. **Embeddings**: `BAAI/bge-small-en-v1.5` (free, runs on CPU, 384-d).
4. **Vector store**: FAISS (cosine similarity). Top 12 candidates.
5. **Re-ranking**: a small cross-encoder (`ms-marco-MiniLM-L-6-v2`) re-reads question + passage and re-orders.
6. **Generation**: extractive. The answer is made only of sentences from the cited passages, each tagged [n].
7. **Declining**: out-of-scope topics (stock tips, mutual funds, crypto, tax filing, bank/SMS linking) are
   declined up front; anything else is declined when the best match is too weak
   (cosine < {rag.MIN_SCORE} or re-rank < {rag.MIN_RERANK}).
"""
    )
    if chunks:
        src = pd.DataFrame(chunks).groupby(["title", "publisher", "url"]).size().reset_index(name="chunks")
        st.dataframe(src, hide_index=True, use_container_width=True,
                     column_config={"url": st.column_config.LinkColumn("link")})
