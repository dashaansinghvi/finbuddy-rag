"""FinBuddy: a money buddy for college students (Streamlit UI).

Chat answers money questions ONLY from official RBI / DICGC consumer guides (RAG,
with sources shown), and declines what those guides can't support. Around the chat:
a spend tracker (type "cafe 350"), spending holes + advice, a savings goal (gullak),
a Financial Health Score and a daily quiz.

Presentation lives in ui_theme.py ("The Security Press"). This file keeps the logic.

Run:  streamlit run app.py
"""
import re
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st

import ui_theme as ui
from finbuddy import rag, tracker

_ICON = Path(__file__).parent / "assets" / "favicon.png"
st.set_page_config(page_title="FinBuddy · money answers with the page number",
                   page_icon=str(_ICON) if _ICON.exists() else "🪙", layout="wide",
                   initial_sidebar_state="collapsed")
st.html(ui.STYLE)   # style-only st.html: takes no space, identical every run


def show(h: str):
    """Custom HTML goes through markdown: st.html in 1.68 strips every <svg> (DOMPurify html profile)."""
    st.markdown(h, unsafe_allow_html=True)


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
    with st.container(key="cover"):
        show(ui.appbar_html(None))
        with st.container(key="hero"):
            show(f'<div class="fb-hero-seal">{ui.seal_svg(draw=True)}</div>')
            hc1, hc2 = st.columns([7, 5], vertical_alignment="center", gap="large")
            with hc1:
                show(ui.hero_copy_html())
                if st.button("Start chatting", key="start_chatting", type="primary",
                             icon=":material/arrow_forward:", icon_position="right"):
                    ss.started = True
                    st.rerun()
            with hc2:
                show(ui.demo_slip_html("fb-dk"))
        show(ui.demo_slip_html("fb-ph"))
        show(ui.trust_html())
        show(ui.bento_html())
        show(ui.cover_how_html())
        with st.container(key="cta2"):
            show(ui.closing_html())
            if st.button("Start chatting", key="start_chatting_2", type="primary",
                         icon=":material/arrow_forward:", icon_position="right"):
                ss.started = True
                st.rerun()
            show(f'<p class="fb-safety">{ui.SAFETY_FULL}</p>')
        show(f'<p class="fb-foot">{ui.FOOTER}</p>')
    st.stop()


# ---------------------------------------------------------------- app bar (filled at the end of the run)
with st.container(key="fb_appbar"):
    appbar_slot = st.empty()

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



def short_title(title: str) -> str:
    """'Financial Awareness Messages (FAME), 4th edition' -> 'FAME 4th ed.'"""
    m = re.search(r"\(([^)]+)\)[,\s]*(.*)", title)
    t = f"{m.group(1)} {m.group(2)}".strip() if m else title
    t = t.replace("edition", "ed.")
    return t if len(t) <= 30 else t[:29] + "…"



def show_reply(r: dict, fresh: bool = False, idx: int = 0):
    """One assistant reply. The state changes the object: slip + thread (grounded), stamp (declined),
    receipt (spend/allowance), broken red thread (error). Display copies only; r["text"] is never changed."""
    show(ui.head_html(r["kind"], fresh))
    text = r["text"]
    if r["kind"] == "spend":
        st.markdown(text.replace(" ⚠️ vague, try naming it", " (vague, try naming it)"))
    elif r["kind"] in ("answered", "declined_evidence"):
        st.markdown(ui.cite_marks(ui.esc(text, quote=False)), unsafe_allow_html=True)
    else:
        st.markdown(text)
    if r.get("sources"):
        show(ui.tickets_html(r["sources"], short_title))
        with st.expander(f"Sources ({len(r['sources'])})", expanded=False, key=f"src_{idx}"):
            for s in r["sources"]:
                show(ui.source_card(s))
    if r["kind"] in ("answered", "declined_evidence") and r.get("retrieved"):
        with st.expander("Why this answer? (retrieval scores)", key=f"why_{idx}"):
            st.caption(f"Best cosine similarity {r['top']:.3f} (needs ≥ {rag.MIN_SCORE}) · "
                       f"best re-ranker score {r['ce']:.2f} (needs ≥ {rag.MIN_RERANK})")
            st.dataframe(pd.DataFrame(r["retrieved"], columns=["re-rank", "cosine", "section", "where"]),
                         hide_index=True, use_container_width=True)


CHIPS = ["How do I start budgeting?", "Is my money safe if the bank fails?", "What is a credit score?",
         "Someone asked for my OTP", "Which mutual fund should I buy?", "cafe 350"]

with tab_chat:
    if not KB_OK:
        show(ui.kb_error_html(KB_ERR))
    box = st.container(height=600, border=False, key="fb_box")
    with box:
        slot = st.empty()
        if not ss.messages:
            with slot.container():
                show(ui.empty_chat_html())
                with st.container(horizontal=True, horizontal_alignment="center", key="fb_chips"):
                    for q in CHIPS:
                        if st.button(q, key="chip_" + q, icon=":material/receipt_long:" if q == "cafe 350" else None):
                            ss.pending = q
        for i, m in enumerate(ss.messages):
            with st.chat_message(m["role"]):
                if m["role"] == "user":
                    show(ui.user_html(m["text"]))
                else:
                    show_reply(m, fresh=False, idx=i)
    typed = st.chat_input("Ask, or type cafe 350")
    with st.container(horizontal=True, key="fb_under", vertical_alignment="center"):
        show(f'<p class="fb-under-t">{ui.SAFETY_SHORT}</p>')
        if st.button("Clear chat and spends", key="sb_clear", type="tertiary"):
            ss.ledger = tracker.new_ledger()
            ss.messages = []
            st.rerun()
    query = typed or ss.pending
    if query:
        ss.pending = None
        ss.messages.append({"role": "user", "text": query})
        with box:
            slot.empty()
            with st.chat_message("user"):
                show(ui.user_html(query, fresh=True))
            with st.chat_message("assistant"):
                wait = st.empty()
                wait.markdown(ui.THINKING_HTML, unsafe_allow_html=True)
                reply = route(query)
                wait.empty()
                show_reply(reply, fresh=True, idx=len(ss.messages))
        ss.messages.append({"role": "assistant", **reply})


# ---------------------------------------------------------------- my money
with tab_money:
    with st.container(key="mm_toolbar"):
        a1_, a2_, a3_ = st.columns([2, 1, 1], vertical_alignment="bottom")
        if a2_.button("Load sample month", key="mm_sample", use_container_width=True):
            ss.ledger = tracker.sample_ledger()
            ss.allowance = 15000
            st.rerun()
        if a3_.button("Clear my data", key="mm_clear", type="tertiary"):
            ss.ledger = tracker.new_ledger()
            ss.messages = []
            st.rerun()
        a1_.number_input("Monthly allowance (₹)", min_value=0, step=500, key="allowance")
    rep = tracker.analyse(ss.ledger, ss.allowance)
    show(ui.month_panel_html(rep, ss.allowance))
    if not rep["empty"]:
        c1, c2 = st.columns([7, 5], gap="large")
        with c1:
            show('<h2 class="fb-d2 fb-sec">Where it went</h2>' + ui.bars_html(rep["by_cat"], tracker.WANTS))
        with c2:
            show('<h2 class="fb-d2 fb-sec">Spending holes</h2>'
                 + ui.notes_html(rep["holes"] or ["No big holes found. Nice."], "holes")
                 + '<h3 class="fb-h3">Advice for next month</h3>' + ui.notes_html(rep["advice"], "advice"))

    show('<h2 class="fb-d2 fb-sec fb-h-sec">Health score</h2>')
    h_left, h_right = st.columns([5, 7], gap="large", vertical_alignment="center")
    with h_left:
        with st.container(key="hs_form_wrap"):
            with st.form("score"):
                f1, f2 = st.columns(2, vertical_alignment="bottom")
                saving = f1.number_input("Saved per month (₹)", min_value=0, step=100, value=1500)
                borrowed = f2.number_input("Borrowed from friends/apps (₹)", min_value=0, step=100, value=0)
                f3, f4 = st.columns(2, vertical_alignment="center")
                dues = f3.number_input("Card / BNPL due (₹)", min_value=0, step=100, value=0)
                missed = f4.checkbox("Missed a payment this month")
                go = st.form_submit_button("Calculate my score", type="primary", use_container_width=True)
    hs = None
    if go:
        spent = 0 if rep["empty"] else rep["total"]
        hs = tracker.health_score(ss.allowance, spent, 0 if rep["empty"] else rep["vague_total"],
                                  0 if rep["empty"] else rep["wants_total"], saving, borrowed, dues, missed)
    with h_right:
        show(ui.score_side_html(hs, animate=bool(go and hs and hs["ok"])))
        if hs and hs["ok"] and hs["tips"]:
            show(ui.notes_html(hs["tips"], "advice"))

    show('<h2 class="fb-d2 fb-sec fb-h-sec">Your spends</h2>')
    with st.container(key="add_wrap"):
        with st.form("add", clear_on_submit=True):
            a1, a2, a3 = st.columns([3, 1.3, 1], vertical_alignment="center")
            item = a1.text_input("What", placeholder="What did you buy? e.g. chai", label_visibility="collapsed")
            amt = a2.number_input("₹", min_value=0, step=10, label_visibility="collapsed")
            add = a3.form_submit_button("Add", use_container_width=True)
    if add:
        if not item.strip() or amt <= 0:
            show(f'<div class="fb-note-slip">{ui.stamp("Check it", "grey", new=True)}<p>Add a name and an amount above ₹0.</p></div>')
        else:
            ss.ledger = tracker.add_spends(ss.ledger, [(item.strip().lower(), float(amt))])
            st.rerun()
    if len(ss.ledger):
        show(ui.passbook_html(ss.ledger, tracker.WANTS))
        with st.expander(f"All entries ({len(ss.ledger)})"):
            st.dataframe(ss.ledger.sort_values("date", ascending=False), hide_index=True, use_container_width=True)
        st.download_button("Download as CSV", ss.ledger.to_csv(index=False).encode(), "finbuddy_spends.csv", "text/csv",
                           icon=":material/download:")


# ---------------------------------------------------------------- gullak
with tab_goal:
    g = ss.goal
    pot_col, plan_col = st.columns([5, 7], gap="large")
    pot_slot = pot_col.empty()
    with plan_col:
        plan_slot = st.container()
        with st.container(key="goal_sheet"):
            g1, g2 = st.columns(2)
            g["name"] = g1.text_input("Saving for", value=g["name"])
            g["target"] = g2.number_input("Target (₹)", min_value=0.0, step=500.0, value=float(g["target"]))
            g3, g4 = st.columns(2)
            g["deadline"] = g3.date_input("By", value=g["deadline"], min_value=date.today() + timedelta(days=1))
            g["saved"] = g4.number_input("Already saved (₹)", min_value=0.0, step=100.0, value=float(g["saved"]))
    plan = tracker.goal_plan(g["target"], g["deadline"], g["saved"])
    p_now = plan["progress"] if plan["ok"] else 0.0
    pot_slot.markdown(ui.gullak_left_html(p_now, ss.get("gullak_prev", 0.0), g["saved"], g["target"]),
                      unsafe_allow_html=True)
    ss.gullak_prev = p_now          # next rerun from == to, so the pot only moves when progress changes
    with plan_slot:
        if not plan["ok"]:
            show(ui.plan_html(g["name"], plan, "", False))
        else:
            steep = bool(ss.allowance and plan["per_month"] > 0.3 * ss.allowance)
            if steep:
                sentence = (f"That's ₹{plan['per_month']:,.0f}/month, over 30% of your allowance. "
                            f"Push the date back or lower the target.")
            else:
                sentence = (f"Drop **₹{plan['per_day']:,.0f} a day** in the gullak and you'll reach {g['name']} by "
                            f"{g['deadline']:%d %b %Y}.")
            show(ui.plan_html(g["name"], plan, sentence, steep))
    show(ui.milestones_html(g["target"], g["saved"], plan.get("per_day"), plan["ok"]))


# ---------------------------------------------------------------- quiz
with tab_quiz:
    qi, q = tracker.quiz_of_the_day()
    q_main, q_side = st.columns([8, 4], gap="large")
    with q_main:
        show(ui.quiz_panel_html(q["q"]))
        pick = st.radio("Your answer", q["options"], index=None, key=f"quiz_{qi}",
                        label_visibility="collapsed", width="stretch")
        if pick is not None:
            pi = q["options"].index(pick)
            st.html(ui.quiz_style(qi, q["a"], pi))
            show(ui.quiz_result_html(pi == q["a"], q["options"][q["a"]], q["why"]))
    with q_side:
        show(ui.quiz_side_html(q))


# ---------------------------------------------------------------- how it works
with tab_how:
    _, chunks = rag.load() if KB_OK else (None, [])
    show('<h2 class="fb-d1 fb-h-sec">How FinBuddy finds the page.</h2>')
    hw_l, hw_r = st.columns([4, 8], gap="large")
    with hw_l:
        with st.container(key="how_left"):
            show(ui.how_panel_html(len(chunks), rag.MIN_SCORE, rag.MIN_RERANK))
    with hw_r:
        show(ui.pipeline_html(len(chunks), rag.MIN_SCORE, rag.MIN_RERANK))
    if chunks:
        src = pd.DataFrame(chunks).groupby(["title", "publisher", "url"]).size().reset_index(name="chunks")
        show('<h2 class="fb-d2 fb-sec fb-h-sec">The four guides</h2>' + ui.guide_cards_html(src.to_dict("records")))
        with st.expander("As a table"):
            st.dataframe(src, hide_index=True, use_container_width=True,
                         column_config={"url": st.column_config.LinkColumn("link")})


# ---------------------------------------------------------------- app bar allowance (last, so it shows this run's value)
appbar_slot.markdown(ui.appbar_html(ss.allowance), unsafe_allow_html=True)
