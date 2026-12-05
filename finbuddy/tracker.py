"""FinBuddy's money-buddy side: log spends by chat, find spending holes, savings goals
(gullak), a Financial Health Score and a daily quiz.

Everything here is plain, transparent arithmetic - no AI guessing - so every number
on screen can be explained in class. Data lives only in the user's browser session.
"""
import hashlib
import re
from datetime import date

import pandas as pd

# ---------- 1. logging spends by chat -------------------------------------------------
CATEGORIES = {
    "Food & cafes": ["cafe", "coffee", "chai", "tea", "food", "lunch", "dinner", "breakfast", "snack",
                     "swiggy", "zomato", "pizza", "burger", "maggi", "canteen", "mess", "restaurant",
                     "biryani", "momos", "juice", "starbucks", "dominos", "blinkit", "zepto", "grocery",
                     "groceries", "milk", "fruits"],
    "Transport": ["uber", "ola", "rapido", "auto", "metro", "bus", "cab", "petrol", "fuel", "train",
                  "flight", "taxi", "parking"],
    "Shopping": ["shopping", "clothes", "shoes", "amazon", "flipkart", "myntra", "ajio", "nykaa",
                 "makeup", "gift", "tshirt", "jeans", "watch", "headphones", "gadget"],
    "Fun & going out": ["movie", "movies", "party", "club", "drinks", "beer", "concert", "game", "games",
                        "bowling", "trip", "outing", "pvr", "netflix party"],
    "Subscriptions": ["netflix", "spotify", "prime", "hotstar", "youtube", "subscription", "gym",
                      "icloud", "chatgpt", "recharge", "wifi", "internet"],
    "Study & essentials": ["books", "book", "stationery", "rent", "pg", "hostel", "fees", "course",
                           "printout", "xerox", "medicine", "pharmacy", "doctor", "laundry", "electricity",
                           "toiletries", "soap", "shampoo"],
}
WANTS = {"Food & cafes", "Shopping", "Fun & going out", "Subscriptions"}
VAGUE_WORDS = {"misc", "miscellaneous", "stuff", "random", "other", "others", "things", "something",
               "idk", "dont know", "don't know", "general", "extra", "spent", "expense"}

SPEND_RE = re.compile(
    r"^\s*(?:spent\s+|paid\s+)?(?:(?:rs\.?|₹|inr)\s*)?(\d[\d,]*(?:\.\d+)?)\s*(?:rs|₹|rupees)?\s+(?:on\s+|for\s+)?([a-z][\w &'-]{0,40})\s*$"
    r"|^\s*(?:spent\s+on\s+|paid\s+for\s+)?([a-z][\w &'-]{0,40}?)\s*[-:=]?\s*(?:rs\.?|₹|inr)?\s*(\d[\d,]*(?:\.\d+)?)\s*(?:rs|₹|rupees)?\s*$",
    re.I,
)


# Money coming IN, not a spend: "my allowance is 10000", "pocket money 8000", "I get 12k a month".
INCOME_WORDS = re.compile(r"\b(allowance|pocket\s?money|stipend|salary|income|budget)\b", re.I)
ALLOWANCE_RE = re.compile(
    r"^\s*(?:(?:my|monthly|the)\s+)*(?:allowance|pocket\s?money|stipend|salary|income|budget)"
    r"(?:\s+(?:is|=|of|:))?\s*[-:=]?\s*(?:(?:rs\.?|₹|inr)\s*)?(\d[\d,]*)\s*(k)?\s*(?:rs|rupees)?"
    r"(?:\s*(?:per|a|/|every)\s*month|\s*monthly|\s*pm)?\s*[.!]?\s*$"
    r"|^\s*i\s+(?:get|receive|have)\s+(?:(?:rs\.?|₹|inr)\s*)?(\d[\d,]*)\s*(k)?\s*(?:rs|rupees)?\s*"
    r"(?:as\s+)?(?:(?:my|monthly)\s+)*(?:allowance|pocket\s?money|stipend|salary|income|budget)?"
    r"(?:\s*(?:per|a|/|every)\s*month|\s*monthly|\s*pm)?\s*[.!]?\s*$",
    re.I,
)


def parse_allowance(text: str):
    """'my allowance is 10000', 'pocket money 8k', 'I get 12000 a month' -> 10000.0 (or None).
    Plain statements only; questions ("how do I save from my 8000 allowance?") go to the RAG."""
    t = (text or "").strip()
    if "?" in t:
        return None
    m = ALLOWANCE_RE.match(t)
    if not m:
        return None
    num, k = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
    if not m.group(1) and not INCOME_WORDS.search(t) and not re.search(r"month|pm\b", t, re.I):
        return None          # "i have 500" alone is too vague to be an allowance
    amount = float(num.replace(",", "")) * (1000 if k else 1)
    return amount if 0 < amount <= 1_000_000 else None


def parse_spend(text: str):
    """'cafe 350', '350 cafe', 'spent 120 on auto', 'uber - ₹240' -> (item, amount) or None.
    Income ('allowance 10000') is never logged as a spend."""
    if INCOME_WORDS.search(text or "") or re.match(r"\s*i\s+(?:get|have|receive|got|earn)\b", text or "", re.I):
        return None
    parts = [p.strip() for p in re.split(r"[,;\n]+", text or "") if p.strip()]
    out = []
    for p in parts:
        m = SPEND_RE.match(p)
        if not m:
            return None
        amt, item = (m.group(1), m.group(2)) if m.group(1) else (m.group(4), m.group(3))
        amount = float(amt.replace(",", ""))
        if amount <= 0 or amount > 500000:
            return None
        out.append((item.strip().lower(), amount))
    return out or None


def categorise(item: str) -> tuple[str, bool]:
    """Returns (category, is_vague)."""
    words = set(re.findall(r"[a-z]+", item.lower()))
    if item.lower().strip() in VAGUE_WORDS or words & VAGUE_WORDS:
        return "Unclear", True
    for cat, keys in CATEGORIES.items():
        if words & set(keys) or any(k in item.lower() for k in keys if " " in k):
            return cat, False
    return "Unclear", True


def new_ledger() -> pd.DataFrame:
    return pd.DataFrame(columns=["date", "item", "amount", "category", "vague"])


def add_spends(ledger: pd.DataFrame, items, on: date | None = None) -> pd.DataFrame:
    on = on or date.today()
    rows = []
    for item, amount in items:
        cat, vague = categorise(item)
        rows.append({"date": on.isoformat(), "item": item, "amount": amount, "category": cat, "vague": vague})
    return pd.concat([ledger, pd.DataFrame(rows)], ignore_index=True) if len(ledger) else pd.DataFrame(rows)


def sample_ledger() -> pd.DataFrame:
    """A realistic month for a student on a ₹15,000 allowance (demo data, clearly labelled)."""
    rows = [
        ("2026-11-01", "pg rent share", 6000), ("2026-11-02", "cafe", 220), ("2026-11-03", "swiggy", 340),
        ("2026-11-03", "uber", 180), ("2026-11-04", "cafe", 250), ("2026-11-05", "books", 450),
        ("2026-11-06", "misc", 600), ("2026-11-07", "movie", 400), ("2026-11-08", "zomato", 410),
        ("2026-11-09", "cafe", 240), ("2026-11-10", "spotify", 119), ("2026-11-10", "netflix", 199),
        ("2026-11-11", "myntra", 1300), ("2026-11-12", "auto", 90), ("2026-11-13", "cafe", 260),
        ("2026-11-14", "party", 900), ("2026-11-15", "random stuff", 450), ("2026-11-16", "swiggy", 380),
        ("2026-11-17", "metro", 60), ("2026-11-18", "cafe", 230), ("2026-11-19", "stationery", 120),
        ("2026-11-20", "zomato", 290), ("2026-11-21", "gym", 800), ("2026-11-22", "cafe", 270),
        ("2026-11-23", "rapido", 110), ("2026-11-24", "blinkit", 520), ("2026-11-25", "cafe", 210),
        ("2026-11-26", "amazon", 700), ("2026-11-27", "others", 350), ("2026-11-28", "swiggy", 360),
    ]
    df = new_ledger()
    for d, item, amt in rows:
        df = add_spends(df, [(item, amt)], date.fromisoformat(d))
    return df


# ---------- 2. spending holes + advice for next month ---------------------------------
def analyse(ledger: pd.DataFrame, allowance: float) -> dict:
    if ledger is None or ledger.empty:
        return {"empty": True}
    df = ledger.copy()
    df["amount"] = df["amount"].astype(float)
    total = df["amount"].sum()
    by_cat = df.groupby("category")["amount"].sum().sort_values(ascending=False)
    vague_total = df.loc[df["vague"].astype(bool), "amount"].sum()
    wants_total = df.loc[df["category"].isin(WANTS), "amount"].sum()

    # "latte factor": small (< ₹400) spends on the same item, 4+ times
    small = df[df["amount"] < 400].groupby("item")["amount"].agg(["count", "sum"])
    repeats = small[small["count"] >= 4].sort_values("sum", ascending=False)

    holes, advice = [], []
    for item, r in repeats.iterrows():
        holes.append(f"**{item}** {int(r['count'])} times = ₹{r['sum']:,.0f}. Small spends add up.")
        cut = r["sum"] / 2
        advice.append(f"Halve **{item}** (e.g. every other day): saves about **₹{cut:,.0f}/month**.")
    if vague_total > 0:
        share = vague_total / total * 100
        holes.append(f"₹{vague_total:,.0f} ({share:.0f}%) went on things you labelled vaguely (misc, stuff, others).")
        advice.append("Name every spend when you log it. You can't cut what you can't see.")
    for cat in by_cat.index:
        if cat in WANTS and by_cat[cat] / total > 0.25:
            holes.append(f"**{cat}** is {by_cat[cat] / total * 100:.0f}% of your spending.")
    if allowance > 0:
        left = allowance - total
        if left < 0:
            holes.append(f"You overspent your allowance by **₹{-left:,.0f}**.")
            advice.append("Set a weekly cap = allowance ÷ 4, and stop 'wants' once it's used up.")
        elif left / allowance < 0.10:
            advice.append(f"Only ₹{left:,.0f} ({left / allowance * 100:.0f}%) is left. Try to save 10-20% first, at the start of the month.")
        else:
            advice.append(f"Nice: ₹{left:,.0f} ({left / allowance * 100:.0f}%) is left. Move it to savings now, before it's spent.")
    advice.append("RBI's tip (FAME Message 1): set aside a portion of your income *before* you spend anything, and compare your budget with what you actually spent.")
    return {
        "empty": False, "total": total, "by_cat": by_cat, "vague_total": vague_total,
        "wants_total": wants_total, "holes": holes, "advice": advice,
        "left": allowance - total if allowance else None,
    }


# ---------- 3. savings goals (gullak) --------------------------------------------------
def goal_plan(target: float, deadline: date, saved: float = 0.0, today: date | None = None) -> dict:
    today = today or date.today()
    days = (deadline - today).days
    remaining = max(target - saved, 0)
    if days <= 0:
        return {"ok": False, "msg": "Pick a deadline in the future."}
    if target <= 0:
        return {"ok": False, "msg": "Set a target above ₹0."}
    per_day = remaining / days
    return {"ok": True, "days": days, "remaining": remaining, "per_day": per_day,
            "per_week": per_day * 7, "per_month": per_day * 30,
            "progress": min(saved / target, 1.0)}


# ---------- 4. Financial Health Score --------------------------------------------------
def health_score(allowance: float, total_spent: float, vague_total: float, wants_total: float,
                 saving_monthly: float, borrowed: float, bnpl_or_card_due: float, missed_payment: bool) -> dict:
    """0-100. Saving habits 40 + spending discipline 35 + debt management 25."""
    if allowance <= 0:
        return {"ok": False, "msg": "Add your monthly allowance or income in the sidebar first."}
    save_rate = saving_monthly / allowance
    saving = 40 * min(save_rate / 0.20, 1.0)                    # 20%+ saved = full marks
    over = max(total_spent - allowance, 0) / allowance
    vague_share = vague_total / total_spent if total_spent else 0
    wants_share = wants_total / total_spent if total_spent else 0
    discipline = 35 * max(0.0, 1 - over * 2 - max(vague_share - 0.05, 0) * 1.5 - max(wants_share - 0.5, 0))
    debt_ratio = (borrowed + bnpl_or_card_due) / allowance
    debt = 25 * max(0.0, 1 - debt_ratio / 0.5) * (0.5 if missed_payment else 1.0)
    score = round(saving + discipline + debt)
    band = "Strong" if score >= 75 else "Okay" if score >= 50 else "Needs work"
    tips = []
    if saving < 30:
        tips.append("Save first: move 10-20% of your allowance to a separate account the day it arrives.")
    if discipline < 25:
        tips.append("Cut vague and 'wants' spending: log every spend with a clear name.")
    if debt < 20:
        tips.append("Pay card/BNPL dues in full and on time. Late payments hurt your credit score (FAME Message 3).")
    return {"ok": True, "score": score, "band": band, "saving": round(saving), "discipline": round(discipline),
            "debt": round(debt), "tips": tips}


# ---------- 5. helpers from the group's plan ------------------------------------------
def emi(principal: float, annual_rate_pct: float, months: int) -> float:
    if months <= 0:
        raise ValueError("months must be > 0")
    if annual_rate_pct == 0:
        return principal / months
    r = annual_rate_pct / 1200
    return principal * r * (1 + r) ** months / ((1 + r) ** months - 1)


def budget_check(income: float, spending: float) -> dict:
    left = income - spending
    rate = (left / income * 100) if income > 0 else None
    return {"left": left, "save_rate": rate}


# ---------- 6. daily quiz (Duolingo-style) ---------------------------------------------
QUIZ = [
    {"q": "You have ₹10,000. A ₹5,000 jacket is 30% off. How much do you keep by NOT buying it?",
     "options": ["₹1,500", "₹3,500", "₹5,000", "₹10,000"], "a": 1,
     "why": "30% off ₹5,000 = ₹3,500 price. Not buying keeps that ₹3,500. A discount only saves you money on things you were going to buy anyway."},
    {"q": "Your bank 'calls' and asks for the OTP to stop your card being blocked. You should…",
     "options": ["Share it quickly", "Share only the first 3 digits", "Never share it; call the number on your card", "Send it by SMS instead"], "a": 2,
     "why": "RBI: banks never ask for OTP, PIN or CVV. Sharing it can make you liable for the loss (FAME Message 14, BE(A)WARE)."},
    {"q": "Which is the RIGHT order according to RBI's budgeting message?",
     "options": ["Spend, then save what's left", "Save first, then spend", "Borrow, then save", "Invest everything"], "a": 1,
     "why": "FAME Message 1: 'You should set aside a portion of your income BEFORE you spend anything.'"},
    {"q": "₹1,000 grows at 10% a year, compounded. After 2 years you have…",
     "options": ["₹1,200", "₹1,210", "₹1,100", "₹2,000"], "a": 1,
     "why": "Compounding: 1,000 × 1.1 × 1.1 = ₹1,210. You earn interest on interest (FAME Message 7)."},
    {"q": "Prices rise 6% a year and your savings earn 4%. Your money's buying power…",
     "options": ["Grows", "Stays the same", "Falls", "Doubles"], "a": 2,
     "why": "Inflation (6%) is higher than your return (4%), so real value falls about 2% a year (FAME Message 8)."},
    {"q": "Up to how much of your bank deposit is insured by DICGC if the bank fails?",
     "options": ["₹1 lakh", "₹5 lakh", "₹10 lakh", "Everything"], "a": 1,
     "why": "DICGC insures up to ₹5 lakh per depositor per bank (principal + interest)."},
    {"q": "What helps your credit score most?",
     "options": ["Many loan applications", "Paying dues on time", "Using 100% of the card limit", "Closing all accounts"], "a": 1,
     "why": "On-time repayment builds your credit history. Late payments and over-borrowing lower it (FAME Message 3)."},
    {"q": "A loan app offers instant cash but wants access to your contacts and photos. It is probably…",
     "options": ["Safe", "A fraud / unregulated lender", "Run by RBI", "A government scheme"], "a": 1,
     "why": "RBI: check the app is tied to an RBI-regulated bank/NBFC, check the permissions it asks for, and report suspicious apps (FAME Message 25)."},
    {"q": "You spend ₹250 on coffee 5 days a week. Roughly how much is that a month?",
     "options": ["₹1,250", "₹2,500", "₹5,000", "₹7,500"], "a": 2,
     "why": "₹250 × 5 × 4 weeks = ₹5,000. Small daily spends are the most common 'spending hole'."},
    {"q": "You notice an unauthorised UPI debit. When should you report it to your bank?",
     "options": ["After a month", "Immediately", "Only if it's over ₹10,000", "Never"], "a": 1,
     "why": "Report at once. RBI rules limit your liability if you report quickly (FAME Message 16)."},
    {"q": "A ₹12,000 phone on a '0% EMI' for 12 months costs how much per month (no fees)?",
     "options": ["₹800", "₹1,000", "₹1,200", "₹12,000"], "a": 1,
     "why": "₹12,000 ÷ 12 = ₹1,000. Always check processing fees: they make '0%' EMI cost more."},
    {"q": "'Guaranteed 30% return a month, just send ₹2,000 to join.' This is…",
     "options": ["A great deal", "Too good to be true: likely a scam", "RBI approved", "A fixed deposit"], "a": 1,
     "why": "FAME Message 19: if it sounds too good to be true, it probably is. Check Sachet (sachet.rbi.org.in)."},
]


def quiz_of_the_day(on: date | None = None) -> tuple[int, dict]:
    on = on or date.today()
    i = int(hashlib.sha256(on.isoformat().encode()).hexdigest(), 16) % len(QUIZ)
    return i, QUIZ[i]
