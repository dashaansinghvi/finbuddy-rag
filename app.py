"""FinBuddy: a money buddy for college students (Streamlit UI).

Chat answers money questions ONLY from official RBI / DICGC consumer guides (RAG,
with sources shown), and declines what those guides can't support. Around the chat:
a spend tracker (type "cafe 350"), spending holes + advice, a savings goal (gullak),
a Financial Health Score and a daily quiz.

Run:  streamlit run app.py
"""
import re
from datetime import date, timedelta

import pandas as pd
import streamlit as st

from finbuddy import rag, tracker

st.set_page_config(page_title="FinBuddy · money buddy for students", page_icon="🪙", layout="wide")

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Instrument+Serif&display=swap');
:root { --paper:#FAF7F2; --sand:#F1ECE2; --rule:#E4DED3; --ink:#1F2A28; --muted:#667069; --teal:#0F766E; --clay:#9A5316; }
html, body, [data-testid="stApp"], [data-testid="stMarkdownContainer"], [data-testid="stChatMessage"],
[data-testid="stSidebar"], button, input, textarea { font-family:'Inter', sans-serif; }
.stApp { color:var(--ink); }
[data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li { font-size:16px; line-height:1.6; }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p { color:var(--muted); font-size:12px; line-height:1.4; }
.block-container { padding-top:2.5rem; padding-left:24px; padding-right:24px; max-width:1100px; }
html, body { overflow-x:hidden; }

/* hero */
.fb-eyebrow { font-size:12px; line-height:1.4; letter-spacing:.08em; text-transform:uppercase; color:var(--muted); margin:0 0 4px; }
.fb-hero, h1.fb-hero { font-family:'Instrument Serif', Georgia, serif !important; font-weight:400 !important; font-size:44px !important; line-height:1.05 !important; color:var(--ink); margin:0 0 12px; padding:0 !important; letter-spacing:-.01em; }
.fb-tag { color:var(--muted); font-size:16px; line-height:1.6; max-width:46ch; margin:0 0 8px; }
.fb-note { color:var(--muted); font-size:12px; line-height:1.4; margin:0 0 40px; }
.fb-tag2 { display:inline; }

/* tabs */
[data-testid="stTabs"] [role="tablist"] { gap:8px; overflow-x:auto; scrollbar-width:none; }
[data-testid="stTabs"] [role="tablist"]::-webkit-scrollbar { display:none; }
[data-testid="stTabs"] button[role="tab"] { color:var(--muted); font-size:14px; font-weight:500; min-height:44px; white-space:nowrap; }
[data-testid="stTabs"] button[role="tab"] p { font-size:14px; font-weight:500; color:inherit; }
[data-testid="stTabs"] button[role="tab"][aria-selected="true"] { color:var(--ink); }
[data-testid="stTabs"] [role="tabpanel"] { animation:fb-fade 180ms ease-out both; }
@keyframes fb-fade { from { opacity:0; } to { opacity:1; } }

/* chat */
[data-testid="stChatMessage"] { background:transparent; border:0; padding:0; margin-bottom:20px; gap:12px; }
[data-testid="stChatMessage"]:has(.fb-u) > div:first-child { display:none; }
[data-testid="stChatMessage"] > div:first-child { width:28px; height:28px; min-width:28px; font-size:16px; }
[data-testid="stChatMessage"]:has(.fb-u) { justify-content:flex-end; }
[data-testid="stChatMessage"]:has(.fb-u) [data-testid="stChatMessageContent"] { flex:0 1 auto; max-width:80%; margin:0 0 0 auto !important; }
[data-testid="stChatMessage"]:has(.fb-u) [data-testid="stMarkdownContainer"] { background:var(--sand); padding:10px 14px; border-radius:16px 16px 4px 16px; }
[data-testid="stChatMessage"]:not(:has(.fb-u)) [data-testid="stChatMessageContent"] {
  border-left:2px solid var(--teal); padding-left:14px; width:100%; }
[data-testid="stChatMessage"]:has(.fb-u) p { margin:0; }
[data-testid="stLayoutWrapper"]:last-child > [data-testid="stChatMessage"] { animation:fb-in 280ms cubic-bezier(.2,.7,.2,1) both; }
@keyframes fb-in { from { opacity:0; transform:translateY(6px); } to { opacity:1; transform:none; } }
[data-testid="stChatInput"], [data-testid="stChatInput"] > div, [data-testid="stChatInput"] [data-baseweb] { border-radius:14px; border-color:var(--rule); background:#fff; }
[data-testid="stChatInput"] textarea { font-size:16px; }
[data-testid="stChatInput"]:focus-within { border-color:var(--teal); box-shadow:0 0 0 2px rgba(15,118,110,.25); }

/* badges */
.fb-pill { display:inline-flex; align-items:center; gap:6px; padding:3px 10px; border-radius:999px; font-size:12px; line-height:1.4; font-weight:600; margin-bottom:6px; }
.fb-pill::before { content:""; width:6px; height:6px; border-radius:50%; background:currentColor; }
.fb-ok { background:#DDEFEA; color:#0B5F58; }
.fb-warn { background:#F6E7D3; color:#8A4B12; }
.fb-sand { background:#F1ECE2; color:#4A524D; }
.fb-info { background:#E3EAF2; color:#2F4A66; }
.fb-err { background:#F7DEDA; color:#8C2F25; }

/* sources */
.fb-chips { display:flex; flex-wrap:wrap; gap:8px; margin:8px 0; }
.fb-chip { display:inline-flex; align-items:center; font-size:13px; background:var(--sand); border:1px solid var(--rule); border-radius:999px; padding:6px 12px; min-height:32px; box-sizing:border-box; }
.fb-src { background:#fff; border:1px solid var(--rule); border-radius:10px; padding:12px 14px; margin:8px 0; }
.fb-src-t { font-size:14px; font-weight:600; line-height:1.4; }
.fb-src-m { font-size:12px; color:var(--muted); line-height:1.4; }
.fb-src-h { font-style:italic; }
.fb-src-x { font-size:13px; line-height:1.5; margin:6px 0 0; color:var(--ink); }
.fb-src a { display:inline-block; font-size:13px; font-weight:500; color:var(--teal); text-underline-offset:3px; padding:12px 0 4px; }
[data-testid="stExpander"] details { border-color:var(--rule); border-radius:10px; background:transparent; }

/* empty state */
.fb-empty { text-align:center; padding:40px 0 16px; }
.fb-empty h2 { font-family:'Instrument Serif', Georgia, serif; font-weight:400; font-size:28px; line-height:1.2; margin:0 0 8px; padding:0; }
.fb-empty p { font-size:14px; color:var(--muted); margin:0; }
.fb-empty code, .fb-note code { font-size:13px; }
[data-testid="stHorizontalBlock"] { gap:16px; }
.st-key-fb_chips { justify-content:center; gap:8px; flex-wrap:wrap; }
.st-key-fb_chips button p { white-space:normal; }
.st-key-fb_chips button { font-size:14px; height:auto; font-weight:500; min-height:40px; padding:8px 14px; background:var(--sand); border:1px solid var(--rule); border-radius:999px; transition:border-color 120ms, color 120ms; }
.st-key-fb_chips button:hover { border-color:var(--teal); color:var(--teal); }
.fb-label { font-size:12px; text-transform:uppercase; letter-spacing:.06em; color:var(--muted); margin:0 0 4px; }

/* metrics */
[data-testid="stMetric"] { border-top:1px solid var(--rule); padding-top:12px; background:transparent; }
[data-testid="stMetricLabel"], [data-testid="stMetricLabel"] p { font-size:12px; text-transform:uppercase; letter-spacing:.06em; color:var(--muted); }
[data-testid="stMetricValue"] { font-size:28px; font-weight:600; font-variant-numeric:tabular-nums; }
.fb-score { font-size:64px; line-height:1; font-family:'Instrument Serif', Georgia, serif; color:var(--ink); }
.fb-score span { font-family:'Inter', sans-serif; }

/* buttons, inputs, progress */
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"] { background:var(--teal); color:#fff; border:1px solid var(--teal); border-radius:10px; min-height:40px; }
[data-testid="stBaseButton-secondary"], [data-testid="stBaseButton-secondaryFormSubmit"], [data-testid="stDownloadButton"] button { background:transparent; border:1px solid var(--rule); border-radius:10px; color:var(--ink); min-height:40px; transition:border-color 120ms, color 120ms; }
[data-testid="stBaseButton-secondary"]:hover, [data-testid="stBaseButton-secondaryFormSubmit"]:hover, [data-testid="stDownloadButton"] button:hover { border-color:var(--teal); color:var(--teal); }
[data-testid="stTextInput"] [data-baseweb="base-input"], [data-testid="stNumberInput"] [data-baseweb="base-input"], [data-testid="stDateInput"] [data-baseweb="base-input"] { background:#fff; }
[data-testid="stTextInput"] [data-baseweb="input"], [data-testid="stNumberInput"] [data-baseweb="input"], [data-testid="stDateInput"] [data-baseweb="input"] { background:#fff; border:1px solid var(--rule); border-radius:10px; }
[data-testid="stTextInput"] [data-baseweb="input"]:focus-within, [data-testid="stNumberInput"] [data-baseweb="input"]:focus-within, [data-testid="stDateInput"] [data-baseweb="input"]:focus-within { border-color:var(--teal); box-shadow:0 0 0 2px rgba(15,118,110,.25); }
[data-testid="stProgress"] [role="progressbar"] > div, [data-testid="stProgress"] > div > div { height:6px; }
[data-testid="stSidebar"] { border-right:1px solid var(--rule); }

/* cover */
.fb-cover { padding:12vh 0 8px; animation:fb-fade 400ms ease-out both; }
.fb-cover .fb-hero, .fb-cover h1.fb-hero { font-size:64px !important; margin-bottom:16px; }
.fb-cover .fb-tag { font-size:18px; max-width:48ch; margin-bottom:24px; }
.fb-facts { display:flex; flex-wrap:wrap; gap:8px 24px; font-size:14px; color:var(--muted); margin:0 0 32px; }
.fb-facts span::before { content:""; display:inline-block; width:6px; height:6px; border-radius:50%; background:var(--teal); margin-right:8px; vertical-align:middle; }
.st-key-start_chatting button { min-height:48px; padding:0 32px; font-size:16px; font-weight:600; }

/* phone */
@media (max-width: 640px) {
  .block-container { padding-left:16px; padding-right:16px; padding-bottom:6rem; padding-top:3rem; }
  .fb-hero, h1.fb-hero { font-size:34px !important; }
  /* phone: no scroll-inside-a-box; the chat grows and the page scrolls (long answers stay readable) */
  .st-key-fb_box { height:auto !important; max-height:none !important; overflow:visible !important; }
  .fb-tag2 { display:none; }
  .fb-cover { padding-top:5vh; }
  .fb-cover .fb-hero, .fb-cover h1.fb-hero { font-size:44px !important; }
  .fb-cover .fb-tag { font-size:16px; }
  .fb-cover .fb-tag2 { display:inline; }
  .fb-facts { flex-direction:column; gap:6px; margin-bottom:24px; }
  .st-key-start_chatting, .st-key-start_chatting > div, .st-key-start_chatting button { width:100%; }
  .fb-note { margin-bottom:24px; }
  [data-testid="stHorizontalBlock"] { gap:16px; }
  button, input, textarea { font-size:16px !important; }
  [data-testid="stBaseButton-primary"], [data-testid="stBaseButton-secondary"], [data-testid="stBaseButton-primaryFormSubmit"], [data-testid="stBaseButton-secondaryFormSubmit"] { min-height:44px; }
  .st-key-fb_chips button { min-height:44px; }
  .st-key-fb_chips > div { flex:1 1 calc(50% - 8px); }
  .st-key-fb_chips button { width:100%; }
  .fb-src-h { display:none; }
  [data-testid="stChatMessage"]:has(.fb-u) [data-testid="stChatMessageContent"] { max-width:88%; }
}
@media (prefers-reduced-motion: reduce) { * { animation:none !important; transition:none !important; } }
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
    ss.setdefault("started", False)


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


# ---------------------------------------------------------------- cover
if not ss.started:
    st.markdown(
        '<style>[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="stSidebarCollapseButton"] { display:none; }</style>'
        '<div class="fb-cover"><p class="fb-eyebrow">A money buddy for college</p>'
        '<h1 class="fb-hero">FinBuddy</h1>'
        '<p class="fb-tag">Straight answers to money questions from RBI and DICGC guides, with the page they came from.'
        '<span class="fb-tag2"> Log spends, save for a goal.</span></p>'
        '<div class="fb-facts"><span>Answers from official guides</span><span>Says no instead of guessing</span>'
        '<span>Your data stays in this tab</span></div></div>',
        unsafe_allow_html=True)
    if st.button("Start chatting", key="start_chatting", type="primary"):
        ss.started = True
        st.rerun()
    st.markdown('<p class="fb-note" style="margin-top:16px">Educational prototype. Never type passwords, PINs or OTPs.</p>',
                unsafe_allow_html=True)
    st.stop()


# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.markdown("### FinBuddy")
    allowance_note = st.empty()     # filled at the end of the run, after chat may have changed the allowance
    if st.button("Clear my data", key="sb_clear", use_container_width=True):
        ss.ledger = tracker.new_ledger()
        ss.messages = []
        st.rerun()
    st.markdown('<p class="fb-label">Try asking</p>', unsafe_allow_html=True)
    for q in ["What is a credit score?", "Which mutual fund should I buy?"]:
        if st.button(q, key="ex_" + q, use_container_width=True):
            ss.pending = q
    st.divider()
    st.caption("🔒 Educational prototype. Your data stays in this browser session and is gone when you close it. "
               "Never type passwords, PINs, OTPs or account numbers. FinBuddy never asks for bank, SMS or UPI access.")
    st.caption("Answers come from RBI and DICGC consumer guides. Not financial advice.")


# ---------------------------------------------------------------- header
st.markdown(
    '<p class="fb-eyebrow">A money buddy for college</p>'
    '<h1 class="fb-hero">FinBuddy</h1>'
    '<p class="fb-tag">Straight answers from RBI and DICGC guides, with the page they came from.'
    '<span class="fb-tag2"> Log spends, save for a goal.</span></p>'
    '<p class="fb-note">Educational prototype. Never type passwords, PINs or OTPs.</p>',
    unsafe_allow_html=True)

if not KB_OK:
    st.error(f"The knowledge base could not load, so questions can't be answered right now. "
             f"Spend logging still works. Details: {KB_ERR}")

tab_chat, tab_money, tab_goal, tab_quiz, tab_how = st.tabs(
    ["Chat", "My Money", "Gullak", "Quiz", "How it works"])


# ---------------------------------------------------------------- chat routing
def route(text: str) -> dict:
    """Decide what a chat message is: an allowance to set, a spend to log, or a question for the RAG pipeline."""
    new_allowance = tracker.parse_allowance(text)
    if new_allowance:
        ss.allowance = int(new_allowance)       # same key as the My Money input, which renders later in this run
        spent = ss.ledger["amount"].astype(float).sum() if len(ss.ledger) else 0.0
        msg = (f"Got it: your monthly allowance is now **₹{new_allowance:,.0f}**. "
               f"That's about ₹{new_allowance / 30:,.0f} a day.")
        if spent:
            msg += f" You've spent ₹{spent:,.0f} so far, so ₹{new_allowance - spent:,.0f} is left."
        msg += "\n\nAsk *How should I manage my allowance?* for a plan on your number, or log a spend like `cafe 350`."
        return {"kind": "allowance", "text": msg}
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
        a = rag.answer(text, allowance=ss.allowance or None)
    except Exception as e:
        return {"kind": "error", "text": f"Something went wrong while searching the guides ({type(e).__name__}). Please try again."}
    return {"kind": a.status, "text": a.text, "sources": [s.__dict__ for s in a.sources],
            "top": a.top_score, "ce": a.rerank_score, "retrieved": a.retrieved}


BADGE = {
    "answered": '<span class="fb-pill fb-ok">Grounded in RBI guides</span>',
    "declined_scope": '<span class="fb-pill fb-warn">Outside scope</span>',
    "declined_evidence": '<span class="fb-pill fb-sand">Not in my sources</span>',
    "empty": '<span class="fb-pill fb-sand">Ask me something</span>',
    "allowance": '<span class="fb-pill fb-info">Allowance set</span>',
    "spend": '<span class="fb-pill fb-info">Spend logged</span>',
    "error": '<span class="fb-pill fb-err">Error</span>',
}


def short_title(title: str) -> str:
    """'Financial Awareness Messages (FAME), 4th edition' -> 'FAME 4th ed.'"""
    m = re.search(r"\(([^)]+)\)[,\s]*(.*)", title)
    t = f"{m.group(1)} {m.group(2)}".strip() if m else title
    t = t.replace("edition", "ed.")
    return t if len(t) <= 30 else t[:29] + "…"


def show_reply(r: dict):
    st.markdown(BADGE.get(r["kind"], ""), unsafe_allow_html=True)
    st.markdown(r["text"])
    if r.get("sources"):
        chips = "".join(f'<span class="fb-chip">[{s["n"]}] {short_title(s["title"])} · {s["loc"]}</span>' for s in r["sources"])
        st.markdown(f'<div class="fb-chips">{chips}</div>', unsafe_allow_html=True)
        with st.expander(f"Sources ({len(r['sources'])})", expanded=False):
            for s in r["sources"]:
                snippet = s["text"][:180] + ("…" if len(s["text"]) > 180 else "")
                st.markdown(
                    f'<div class="fb-src"><div class="fb-src-t">[{s["n"]}] {s["title"]}</div>'
                    f'<div class="fb-src-m">{s["publisher"]} · {s["loc"]}<span class="fb-src-h"> · {s["heading"]}</span></div>'
                    f'<p class="fb-src-x">{snippet}</p>'
                    f'<a href="{s["url"]}" target="_blank">Open original ↗</a></div>',
                    unsafe_allow_html=True)
    if r["kind"] in ("answered", "declined_evidence") and r.get("retrieved"):
        with st.expander("Why this answer? (retrieval scores)"):
            st.caption(f"Best cosine similarity {r['top']:.3f} (needs ≥ {rag.MIN_SCORE}) · "
                       f"best re-ranker score {r['ce']:.2f} (needs ≥ {rag.MIN_RERANK})")
            st.dataframe(pd.DataFrame(r["retrieved"], columns=["re-rank", "cosine", "section", "where"]),
                         hide_index=True, use_container_width=True)


CHIPS = ["How do I start budgeting?", "Is my money safe if the bank fails?", "cafe 350", "Someone asked for my OTP"]

with tab_chat:
    box = st.container(height=520, border=False, key="fb_box")
    with box:
        slot = st.empty()
        if not ss.messages:
            with slot.container():
                st.markdown('<div class="fb-empty"><h2>What do you want to know?</h2>'
                            '<p>Ask a money question, or type a spend like <code>cafe 350</code>.</p></div>',
                            unsafe_allow_html=True)
                with st.container(horizontal=True, horizontal_alignment="center", key="fb_chips"):
                    for q in CHIPS:
                        if st.button(q, key="chip_" + q):
                            ss.pending = q
        for m in ss.messages:
            with st.chat_message(m["role"], avatar="🪙" if m["role"] == "assistant" else "🙂"):
                if m["role"] == "user":
                    st.markdown('<span class="fb-u"></span>' + m["text"], unsafe_allow_html=True)
                else:
                    show_reply(m)
    typed = st.chat_input("Type a spend (cafe 350) or ask a money question…")
    query = typed or ss.pending
    if query:
        ss.pending = None
        ss.messages.append({"role": "user", "text": query})
        with box:
            slot.empty()
            with st.chat_message("user", avatar="🙂"):
                st.markdown('<span class="fb-u"></span>' + query, unsafe_allow_html=True)
            with st.chat_message("assistant", avatar="🪙"):
                with st.spinner("Searching the RBI guides…"):
                    reply = route(query)
                show_reply(reply)
        ss.messages.append({"role": "assistant", **reply})


# ---------------------------------------------------------------- my money
with tab_money:
    a1_, a2_, a3_ = st.columns([2, 1, 1], vertical_alignment="bottom")
    if a2_.button("Load sample month", key="mm_sample", use_container_width=True):
        ss.ledger = tracker.sample_ledger()
        ss.allowance = 15000
        st.rerun()
    if a3_.button("Clear my data", key="mm_clear", use_container_width=True):
        ss.ledger = tracker.new_ledger()
        ss.messages = []
        st.rerun()
    a1_.number_input("Monthly allowance / income (₹)", min_value=0, step=500, key="allowance")
    rep = tracker.analyse(ss.ledger, ss.allowance)
    if rep["empty"]:
        st.info("No spends yet. Type one in Chat (e.g. `cafe 350`), add one below, or press **Load sample month** above.")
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
            st.bar_chart(rep["by_cat"], color="#0F766E", horizontal=True)
        with c2:
            st.markdown("##### Spending holes")
            for h in rep["holes"] or ["No big holes found. Nice."]:
                st.markdown(f"- {h}")
            st.markdown("##### Advice for next month")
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
            s1.markdown(f'<div class="fb-score">{hs["score"]}<span style="font-size:1.2rem;color:#667069">/100</span></div>'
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


# ---------------------------------------------------------------- sidebar allowance (last, so it shows this run's value)
allowance_note.caption(f"Monthly allowance: ₹{int(ss.allowance):,}. Change it in My Money or type `my allowance is 8000` in Chat.")
