"""FinBuddy presentation layer ("The Security Press").

CSS, inline SVG drawings and small HTML builders for app.py. Presentation only:
it imports nothing from finbuddy and never changes a value, it only draws it.

Streamlit 1.68 note: st.html sanitises with DOMPurify's HTML-only profile, which
strips every <svg>. So all custom blocks go through st.markdown(unsafe_allow_html=True)
(see show()), and st.html is used only for the <style> block.
"""
import html
import math
import random
import re
import urllib.parse
from datetime import date, timedelta

esc = html.escape


def md(s: str) -> str:
    """Collapse an HTML string onto one line so markdown treats it as one raw HTML block."""
    return " ".join(line.strip() for line in s.splitlines() if line.strip())


def inr(x) -> str:
    """Indian digit grouping: 1680800 -> 16,80,800 (display only)."""
    n = int(round(float(x)))
    sign = "-" if n < 0 else ""
    s = str(abs(n))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        head = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", head)
        s = head + "," + tail
    return sign + s


# ------------------------------------------------------------------ the seal
def _ring(cx, cy, r, amp, lobes, phase, n):
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        rr = r + amp * math.sin(lobes * t + phase)
        pts.append(f"{cx + rr * math.cos(t):.0f},{cy + rr * math.sin(t):.0f}")
    return "M" + " ".join(pts) + "Z"


def _seal_paths():
    p = [_ring(200, 200, 168, 14, 24, k * 2 * math.pi / 12, 240) for k in range(12)]
    p += [_ring(200, 200, 104, 24, 12, k * 2 * math.pi / 8, 168) for k in range(8)]
    p += [_ring(200, 200, 60, 5, 36, k * 2 * math.pi / 9, 216) for k in range(3)]
    return p


SEAL_PATHS = _seal_paths()


def seal_svg(cls="fb-seal", draw=False):
    paths = "".join(f'<path pathLength="1" style="--i:{i}" d="{d}"/>' for i, d in enumerate(SEAL_PATHS))
    return (f'<svg class="{cls}{" is-draw" if draw else ""}" viewBox="0 0 400 400" aria-hidden="true" '
            f'fill="none" stroke="currentColor" stroke-width="1">{paths}'
            '<circle pathLength="1" style="--i:23" cx="200" cy="200" r="190" stroke-width="2"/>'
            '<circle pathLength="1" style="--i:24" cx="200" cy="200" r="185"/>'
            '<circle pathLength="1" style="--i:25" cx="200" cy="200" r="44" stroke-width="2"/></svg>')


SEAL_URI = "data:image/svg+xml;utf8," + urllib.parse.quote(
    seal_svg().replace('<svg ', '<svg xmlns="http://www.w3.org/2000/svg" ', 1).replace('stroke="currentColor"', 'stroke="#000"'))


# ------------------------------------------------------------------ the logo mark
def _scallop():
    sc = []
    for i in range(200):
        t = 2 * math.pi * i / 200
        r = 21.6 + 1.4 * math.sin(20 * t)
        sc.append(f"{24 + r * math.cos(t):.1f},{24 + r * math.sin(t):.1f}")
    return "M" + " ".join(sc) + "Z"


_SCALLOP = _scallop()


def logo_svg(size=32, cls="fb-mark"):
    return (f'<svg class="{cls}" width="{size}" height="{size}" viewBox="0 0 48 48" aria-hidden="true">'
            f'<path d="{_SCALLOP}" fill="#0C2A21"/>'
            '<circle cx="24" cy="24" r="17.2" fill="none" stroke="#9FD3B9" stroke-width=".8"/>'
            '<path d="M17 13.5h10.5l4.5 4.5v16.5h-15z" fill="#ECF0E7"/>'
            '<path d="M27.5 13.5v4.5h4.5" fill="#9FD3B9"/>'
            '<path d="M19.8 21.5h9.4M19.8 24.8h9.4M19.8 31.4h6" stroke="#0C2A21" stroke-width="1.3" stroke-linecap="round"/>'
            '<path d="M19.3 28.1h10.4" stroke="#F5B301" stroke-width="2.6" stroke-linecap="round"/></svg>')


LOGO_URI = "data:image/svg+xml;utf8," + urllib.parse.quote(
    logo_svg(48).replace('<svg ', '<svg xmlns="http://www.w3.org/2000/svg" ', 1))


# ------------------------------------------------------------------ the health dial
def gauge_svg(score, uid="score", animate=False):
    known = score is not None
    s = max(0, min(100, int(score or 0)))
    f = s * 0.75
    rot = 'transform="rotate(135 160 160)"'
    centre = (f'<span class="fb-sr">{s} out of 100</span><span class="g-num fb-count" aria-hidden="true"></span>'
              '<span class="g-of">OUT OF 100</span>') if known else \
        '<span class="g-num g-q">?</span><span class="g-of">NOT YET</span>'
    return f'''<div class="fb-gauge{' is-anim' if animate else ''}" style="--to:{s}" role="img" aria-label="{'Health score ' + str(s) + ' out of 100' if known else 'Health score not calculated yet'}">
<div class="fb-wm g-wm"></div>
<svg viewBox="0 0 320 320" aria-hidden="true">
<defs>
<mask id="arc-{uid}"><circle cx="160" cy="160" r="138" fill="none" stroke="#fff" stroke-width="22" pathLength="100" stroke-dasharray="75 100" {rot}/></mask>
<mask id="fill-{uid}"><circle class="g-grow" cx="160" cy="160" r="138" fill="none" stroke="#fff" stroke-width="22" pathLength="100" stroke-dasharray="{f} 100" {rot}/></mask>
</defs>
<g mask="url(#arc-{uid})"><circle cx="160" cy="160" r="138" fill="none" stroke="#C9D3C6" stroke-width="14" pathLength="100" stroke-dasharray=".35 1.15" {rot}/></g>
<g mask="url(#fill-{uid})"><circle cx="160" cy="160" r="138" fill="none" stroke="#0C2A21" stroke-width="14" pathLength="100" stroke-dasharray=".35 1.15" {rot}/></g>
<circle cx="160" cy="160" r="118" fill="none" stroke="#C9D3C6" stroke-width="3" pathLength="100" stroke-dasharray="75 100" {rot}/>
{f'<circle class="g-grow" cx="160" cy="160" r="118" fill="none" stroke="#0C2A21" stroke-width="10" stroke-linecap="round" pathLength="100" stroke-dasharray="{f} 100" {rot}/>' if known and s > 0 else ''}
<g font-family="Geist Mono, monospace" font-size="11" fill="#4E6157" text-anchor="middle"><text x="44" y="290">0</text><text x="276" y="290">100</text></g>
</svg>
<div class="g-centre">{centre}</div>
</div>'''


# ------------------------------------------------------------------ the gullak
def gullak_svg(p, prev, uid="goal", width=None):
    p = max(0.0, min(1.0, float(p or 0)))
    prev = max(0.0, min(1.0, float(prev or 0)))
    rnd = random.Random(7)
    coins = []
    for row in range(14):
        y = 222 - row * 11
        off = 6 if row % 2 else 0
        for i in range(9):
            x = 48 + off + i * 18 + rnd.uniform(-2, 2)
            coins.append(f'<ellipse cx="{x:.1f}" cy="{y + rnd.uniform(-1.5, 1.5):.1f}" rx="12" ry="5"/>')
    body = "M96 74 C40 84 22 150 44 196 C62 234 178 234 196 196 C218 150 200 84 144 74 Q120 60 96 74 Z"
    cav = "M70 104 C46 128 42 170 58 196 C74 222 166 222 182 196 C198 170 194 128 170 104 Z"
    drop = " has-drop" if p > prev + 1e-6 else ""
    # Linear in height over the real inner cavity: cavity runs y=104 (rim) to y=215.5 (floor); the top
    # coin row's upper edge sits at y=74 untranslated, so translate t puts it at 74+t.
    def _t(v):
        return 215.5 - v * 111.5 - 74
    style = f"--from:{_t(prev):.1f}px;--to:{_t(p):.1f}px" + (f";width:{width}px" if width else "")
    return f'''<svg class="fb-gullak{drop}" viewBox="0 0 240 260" role="img" aria-label="Gullak {round(p * 100)} percent full" style="{style}">
<defs>
<clipPath id="cav-{uid}"><path d="{cav}"/></clipPath>
<pattern id="hatch-{uid}" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(-35)"><path d="M0 0V5" stroke="#7E3519" stroke-width="1.1" opacity=".55"/></pattern>
<radialGradient id="clay-{uid}" cx=".32" cy=".3" r=".7"><stop offset="0" stop-color="#E58A5E"/><stop offset=".55" stop-color="#B4532F"/><stop offset="1" stop-color="#7E3519"/></radialGradient>
</defs>
<ellipse cx="120" cy="240" rx="58" ry="9" fill="#0C2A21" opacity=".16"/>
<path d="M100 226h40l6 12h-52z" fill="#8E3F21"/>
<g class="g-pot">
<path d="{body}" fill="url(#clay-{uid})"/><path d="{body}" fill="url(#hatch-{uid})" opacity=".5"/>
<path d="M108 58q12-20 24 0" fill="#9A4526"/><circle cx="120" cy="44" r="9" fill="#B4532F"/><circle cx="117" cy="41" r="3" fill="#E58A5E"/>
<rect x="101" y="84" width="38" height="7" rx="3.5" fill="#3A1A0C"/>
<path d="{cav}" fill="#3A1A0C"/>
<g clip-path="url(#cav-{uid})"><g class="g-coins" fill="#F5B301" stroke="#9A6E00" stroke-width="1.2">{"".join(coins)}</g></g>
<path d="{cav}" fill="none" stroke="#E58A5E" stroke-width="3"/>
<path d="M60 92q60-22 120 0" fill="none" stroke="#F5B301" stroke-width="3" stroke-dasharray="1 7" stroke-linecap="round"/>
<g fill="#F7F9F3"><circle cx="54" cy="150" r="2.2"/><circle cx="186" cy="150" r="2.2"/><circle cx="60" cy="178" r="2"/><circle cx="180" cy="178" r="2"/></g>
</g>
<ellipse class="g-drop" cx="120" cy="80" rx="3.5" ry="11" fill="#F5B301" stroke="#9A6E00" stroke-width="1.2"/>
</svg>'''


# ------------------------------------------------------------------ small pieces
def stamp(text, tone="", new=False, cls=""):
    return f'<span class="fb-stamp {tone}{" is-new" if new else ""} {cls}">{esc(text)}</span>'


def badge_grounded():
    return f'<span class="fb-badge">{logo_svg(16)}Grounded in RBI guides</span>'


MARKERS = {
    "answered": lambda: badge_grounded(),
    "declined_scope": lambda: stamp("Outside scope"),
    "declined_evidence": lambda: stamp("Not in my sources", "grey"),
    "empty": lambda: stamp("Ask me something", "grey"),
    "allowance": lambda: stamp("Allowance set", "mari"),
    "spend": lambda: stamp("Logged", "mari"),
    "error": lambda: stamp("Error"),
}


def head_html(kind, fresh=False):
    """First block of every assistant reply: mark + name + the state marker (badge or stamp).
    Carries fb-k-<kind> (CSS picks the object) and fb-fresh only on the run that created it."""
    marker = MARKERS.get(kind, lambda: "")()
    date_cell = f'<span class="fb-date">{date.today():%d %b}</span>' if kind in ("spend", "allowance") else ""
    return md(f'''<div class="fb-head fb-k-{esc(kind)}{' fb-fresh' if fresh else ''}">
{logo_svg(26)}<span class="fb-who">FinBuddy</span><span class="fb-marker fb-pill">{marker}</span>{date_cell}</div>''')


def user_html(text, fresh=False):
    return f'<span class="fb-u{" fb-fresh" if fresh else ""}"></span>{esc(text)}'


def ticket(n, title, loc):
    return (f'<span class="fb-ticket"><b>{esc(str(n))}</b><span>{esc(title)}</span>'
            f'<i>{esc(loc)}</i></span>')


def tickets_html(sources, short_title):
    return md('<div class="fb-tickets">' + "".join(
        ticket(s["n"], short_title(s["title"]), s["loc"]) for s in sources) + '</div>')


def _pub_short(p):
    p = re.sub(r"\s*\(.*?\)", "", p or "").strip()
    return p


def source_card(s):
    snippet = s["text"][:180] + ("…" if len(s["text"]) > 180 else "")
    page = re.sub(r"^p\.\s*", "", s.get("loc") or "")
    is_page = bool(re.match(r"^p\.", s.get("loc") or ""))
    page_cell = (f'<span class="fb-src-pg"><small>p.</small>{esc(page)}</span>' if is_page
                 else f'<span class="fb-src-pg sm">{esc(s.get("loc") or "")}</span>')
    return md(f'''<div class="fb-src">
<div class="fb-src-r1"><span class="fb-src-pub">[{esc(str(s["n"]))}] {esc(_pub_short(s["publisher"]))}</span>{page_cell}</div>
<div class="fb-src-t">{esc(s["title"])}</div>
<p class="fb-src-x">{esc(snippet)}</p>
<a class="fb-open" href="{esc(s["url"])}" target="_blank" rel="noopener noreferrer"><span>Open the original</span><i>↗</i></a>
</div>''')


def md_inline(s):
    """escape, then **x** -> <b>, *x* -> <i>, `x` -> <code> (display only)."""
    t = esc(s or "")
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", t)
    t = re.sub(r"`(.+?)`", r'<code class="fb-token">\1</code>', t)
    return t


def cite_marks(s):
    """Answer text only: [1] -> a small ink square with a marigold numeral (copy, never stored)."""
    return re.sub(r"\[(\d+)\]", r'<sup class="fb-ref">\1</sup>', s or "")


THINKING_HTML = md(f'''<div class="fb-head fb-think">{logo_svg(26)}<span class="fb-who">FinBuddy</span>
<span class="fb-bars" aria-hidden="true"><i></i><i></i><i></i></span><span class="fb-think-t">Checking the guides</span></div>''')


def appbar_html(allowance):
    chip = (f'<span class="fb-allow"><span class="fb-allow-l">Allowance</span>'
            f'<span class="fb-allow-v">₹{inr(allowance)}<span class="fb-allow-m"> a month</span></span></span>') if allowance else ""
    return md(f'''<header class="fb-bar">
<span class="fb-brand">{logo_svg(32)}<span class="fb-word">FinBuddy</span></span>{chip}</header>''')


# ------------------------------------------------------------------ cover
DEMO_Q = "What happens to my money if my bank fails?"


def demo_slip_html(cls=""):
    return md(f'''<div class="fb-demo {cls}" aria-label="Example answer from FinBuddy">
<div class="fb-demo-u">{esc(DEMO_Q)}</div>
<div class="fb-demo-think">{logo_svg(22)}<span class="fb-bars"><i></i><i></i><i></i></span><span>Checking the guides</span></div>
<div class="fb-demo-slip">
<div class="fb-head">{logo_svg(26)}<span class="fb-who">FinBuddy</span><span class="fb-marker">{badge_grounded()}</span></div>
<p><b>In short:</b> Once an insured bank is placed under “All Inclusive Directions” (AID) … DICGC is liable to pay to each depositor … upto a maximum limit of ₹5 lakh.<sup class="fb-ref">1</sup></p>
<div class="fb-tickets">{ticket(1, "FAME 4th ed.", "p. 42")}</div>
</div>
</div>''')


def hero_copy_html():
    return md('''<h1 class="fb-h1">Money answers with the <em>page number.</em></h1>
<p class="fb-lead">FinBuddy answers only from RBI and DICGC guides, logs spends like <span class="fb-token">cafe 350</span>, and fills your gullak.</p>''')


GUIDES = [  # short label, publisher line, matched to data/chunks.json titles
    ("FAME, 4th edition", "Reserve Bank of India", "FAME"),
    ("BE(A)WARE", "RBI Ombudsman, Mumbai-II", "BE(A)WARE"),
    ("Deposit insurance FAQs", "DICGC", "Deposit insurance"),
    ("FAQs on Education Loans", "Reserve Bank of India", "Education"),
]


def trust_html():
    names = "".join(f"<span>{esc(t)}</span><span>{esc(p)}</span>" for t, p, _ in GUIDES)
    tabs = "".join(f'<div class="fb-doc"><b>{esc(t)}</b><span>{esc(p)}</span></div>' for t, p, _ in GUIDES)
    return md(f'''<section class="fb-trust">
<p class="fb-trust-l">Every answer comes from these four official guides.</p>
<div class="fb-band" aria-hidden="true"><div class="fb-band-track">{names}{names}</div></div>
<div class="fb-docs">{tabs}</div>
</section>''')


def receipt_html(item="cafe", cat="Food & cafes", amt="₹350", left="₹14,650", of="₹15,000", stamp_new=False):
    return md(f'''<div class="fb-rc-wrap"><div class="fb-receipt">
<div class="fb-rc-h">{stamp("Logged", "mari", new=stamp_new)}<span class="fb-date">{date.today():%d %b}</span></div>
<div class="fb-rc-row"><span><b>{esc(item)}</b><small>{esc(cat)}</small></span><span>{esc(amt)}</span></div>
<div class="fb-rc-row fb-rc-tot"><span>Left of {esc(of)}</span><span>{esc(left)}</span></div>
</div></div>''')


def bento_html():
    return md(f'''<section class="fb-bento">
<article class="fb-cell c-ask">
<h3>Ask anything about money.</h3><p>It quotes the guide and shows you the page.</p>
<div class="c-vis">
<div class="fb-mini-u">{esc(DEMO_Q)}</div>
<div class="fb-mini-a"><span class="fb-mini-thread"></span><p>… upto a maximum limit of ₹5 lakh.<sup class="fb-ref">1</sup></p>{ticket(1, "FAME 4th ed.", "p. 42")}</div>
</div>
</article>
<article class="fb-cell c-no">
<h3>Says no instead of guessing.</h3><p>If the guides don’t cover it, you’ll hear it.</p>
<div class="c-vis"><div class="fb-mini-u">Which mutual fund should I buy?</div>{stamp("Outside scope", cls="big")}</div>
</article>
<article class="fb-cell c-log">
<h3>Type <span class="fb-token">cafe 350</span>. Done.</h3><p>It files the spend and shows what’s left.</p>
<div class="c-vis">{receipt_html()}</div>
</article>
<article class="fb-cell c-save">
<div class="c-txt"><h3>Name a goal. Get a daily number.</h3><p>Goa trip, ₹9,000, 90 days: ₹100 a day.</p>
<div class="c-num"><span>₹100</span><small>a day</small></div></div>
<div class="c-pot">{gullak_svg(0.4, 0.4, uid="bento")}</div>
</article>
</section>''')


def cover_how_html():
    fork = '''<svg class="fb-fork" viewBox="0 0 120 120" aria-hidden="true" preserveAspectRatio="none">
<defs><linearGradient id="thr-cov" x1="0" x2="1"><stop offset="0" stop-color="#7FA392"/><stop offset=".4" stop-color="#E7CF7A"/><stop offset=".7" stop-color="#2F7D63"/><stop offset="1" stop-color="#BFD8C9"/></linearGradient></defs>
<path d="M0 60 C50 60 60 18 120 18" fill="none" stroke="url(#thr-cov)" stroke-width="8" stroke-dasharray="16 10"/>
<path d="M0 60 C50 60 60 102 120 102" fill="none" stroke="#C8321A" stroke-width="3" stroke-dasharray="2 6" stroke-linecap="round"/></svg>'''
    return md(f'''<section class="fb-how">
<h2 class="fb-d1">Three things happen when you ask.</h2>
<div class="fb-how-row">
<div class="fb-how-line"><span class="fb-thread h"></span></div>
<div class="fb-node">{logo_svg(40)}<b>You ask</b><span>A money question, in your own words.</span></div>
<div class="fb-node">{logo_svg(40)}<b>It finds the passage</b><span>Searches the four official guides for the best match.</span></div>
<div class="fb-node fb-node-fork">{logo_svg(40)}<b>It answers with the page, or says no</b>
<div class="fb-outs">{fork}<div class="fb-out ok"><span class="fb-okseal">✓</span>Answers, with the page</div>
<div class="fb-out no">{stamp("Says no")}</div></div></div>
</div>
</section>''')


def closing_html():
    return md('''<div class="fb-wm fb-wm-close"></div><h2 class="fb-d1 on-ink">Ask your first question.</h2>''')


SAFETY_FULL = ("Educational prototype. Never type passwords, PINs or OTPs. "
               "FinBuddy never asks for bank, SMS or UPI access.")
SAFETY_SHORT = "Educational prototype. Never type passwords, PINs or OTPs."
FOOTER = "FinBuddy, a college project. Answers come from RBI and DICGC consumer guides. Not financial advice."


# ------------------------------------------------------------------ chat empty state
def empty_chat_html():
    return md(f'''<div class="fb-empty">
<div class="fb-empty-seal">{seal_svg("fb-seal sm", draw=True)}</div>
<h2 class="fb-d2">What do you want to know?</h2>
<p>Ask a money question, or log a spend like <span class="fb-token">cafe 350</span>.</p>
</div>''')


def kb_error_html(err):
    return md(f'''<div class="fb-note-slip err">{stamp("Error")}
<p>The guides could not load, so questions can't be answered right now. Spend logging still works.</p>
<code class="fb-errcode">{esc(err)}</code></div>''')


# ------------------------------------------------------------------ my money
def month_panel_html(rep, allowance):
    if rep["empty"]:
        return md(f'''<section class="fb-ink fb-month is-empty">
<div class="fb-empty-seal on-ink">{seal_svg("fb-seal")}</div>
<div class="fb-month-l"><span class="fb-lab">Spent this month</span>
<h2 class="fb-d2 on-ink">No spends yet.</h2>
<p class="fb-month-sub">Type one in Chat, like <span class="fb-token ink">cafe 350</span>, add one below, or press Load sample month.</p></div>
</section>''')
    total, left = float(rep["total"]), rep["left"]
    a = float(allowance or 0)
    if a > 0:
        scale = max(total, a)
        a_pct = a / scale * 100
        fill_pct = min(total, a) / scale * 100
        over = total - a
        if over > 0:
            meter = f'''<div class="fb-meter"><div class="m-track" style="width:{a_pct:.2f}%"></div>
<div class="m-fill" style="width:{fill_pct:.2f}%"></div>
<div class="m-over" style="left:{a_pct:.2f}%;width:{100 - a_pct:.2f}%"></div>
<span class="m-end" style="left:{a_pct:.2f}%"></span>
{stamp("₹" + inr(over) + " over", cls="m-stamp is-new")}</div>
<div class="m-labels"><span>₹0</span><span style="left:{a_pct:.2f}%">₹{inr(a)} allowance</span></div>'''
        else:
            meter = f'''<div class="fb-meter"><div class="m-track" style="width:100%"></div>
<div class="m-fill" style="width:{fill_pct:.2f}%"></div>
<span class="m-left" style="left:{fill_pct:.2f}%">₹{inr(left)} left</span></div>
<div class="m-labels"><span>₹0</span><span style="left:100%">₹{inr(a)}</span></div>'''
        sub = f"of ₹{inr(a)} allowance"
    else:
        meter, sub = "", "No allowance set"
    return md(f'''<section class="fb-ink fb-month">
<div class="fb-wm fb-wm-br"></div>
<div class="fb-month-grid">
<div class="fb-month-l">
<span class="fb-lab">Spent this month</span>
<div class="fb-bignum fb-print">₹{inr(total)}</div>
<p class="fb-month-sub">{sub}</p>
</div>
<div class="fb-month-r">
<div class="fb-stat"><span>Vague spends</span><b>₹{inr(rep["vague_total"])}</b><small>Spends named misc, stuff, others</small></div>
<div class="fb-stat"><span>‘Wants’</span><b>₹{inr(rep["wants_total"])}</b><small>Food, shopping, going out, subscriptions</small></div>
</div>
</div>
{meter}
</section>''')


def cat_kind(cat, wants):
    if cat == "Unclear":
        return "unclear"
    return "wants" if cat in wants else "needs"


def bars_html(by_cat, wants):
    mx = float(by_cat.max()) if len(by_cat) else 1.0
    rows = []
    for i, (cat, amt) in enumerate(by_cat.items()):
        k = cat_kind(cat, wants)
        rows.append(f'<div class="fb-bar-row" style="--d:{i * 60}ms"><span class="b-name">{esc(cat)}</span>'
                    f'<span class="b-bar"><i class="{k}" style="width:{float(amt) / mx * 100:.1f}%"></i></span>'
                    f'<span class="b-amt">₹{inr(amt)}</span></div>')
    legend = ('<div class="fb-legend"><span><i class="needs"></i>Needs</span><span><i class="wants"></i>Wants</span>'
              '<span><i class="unclear"></i>Unclear</span></div>')
    return md('<div class="fb-bars-chart">' + "".join(rows) + '</div>' + legend)


def notes_html(items, kind):
    out = []
    for t in items:
        if kind == "advice" and t.startswith("RBI's tip"):
            out.append(f'<div class="fb-note cited">{logo_svg(26, "fb-mark n-ic")}<span class="n-thread"></span>'
                       f'<span>{md_inline(t)}</span></div>')
        elif t.startswith("No big holes"):
            out.append(f'<div class="fb-note"><span class="n-ic ok">✓</span><span>{md_inline(t)}</span></div>')
        elif kind == "holes":
            out.append(f'<div class="fb-note"><span class="n-ic bad">!</span><span>{md_inline(t)}</span></div>')
        else:
            out.append(f'<div class="fb-note"><span class="n-ic adv">✓</span><span>{md_inline(t)}</span></div>')
    return md('<div class="fb-notes">' + "".join(out) + '</div>')


def score_side_html(hs, animate):
    """Right side of the health score: dial, band stamp, tick meters."""
    if hs is None:
        return md(f'''<div class="fb-score is-wait">{gauge_svg(None)}
<p class="fb-score-hint">Fill the four numbers to get your score out of 100.</p></div>''')
    if not hs["ok"]:
        return md(f'''<div class="fb-score is-wait">{gauge_svg(None)}
<div class="fb-note-slip">{stamp("Not yet", "grey", new=True)}<p>Add your monthly allowance above first.</p></div></div>''')
    tone = {"Strong": "green", "Okay": "mari-soft", "Needs work": ""}.get(hs["band"], "")
    meters = []
    for label, val, mx in (("Saving habits", hs["saving"], 40), ("Spending discipline", hs["discipline"], 35),
                           ("Debt management", hs["debt"], 25)):
        meters.append(f'<div class="fb-tm"><span class="tm-l">{label} <b>{val}/{mx}</b></span>'
                      f'<span class="tm-bar" style="width:{mx * 6}px" role="img" aria-label="{label} {val} of {mx}">'
                      f'<i style="width:{val * 6}px"></i></span></div>')
    return md(f'''<div class="fb-score{' is-anim' if animate else ''}">
<div class="fb-score-dial">{gauge_svg(hs["score"], animate=animate)}
<div class="fb-band-stamp">{stamp(hs["band"], tone, new=animate)}</div></div>
<div class="fb-meters">{"".join(meters)}</div>
</div>''')


def passbook_html(ledger, wants):
    df = ledger.sort_values("date", ascending=False).head(12)
    rows = []
    for _, r in df.iterrows():
        try:
            d = date.fromisoformat(str(r["date"])[:10]).strftime("%d %b")
        except ValueError:
            d = esc(str(r["date"]))
        vague = bool(r.get("vague", False))
        k = cat_kind(r["category"], wants)
        q = '<span class="pb-q" title="Vague: try naming it">?</span>' if vague else ""
        rows.append(f'<div class="pb-row"><span class="pb-d">{d}</span><span class="pb-i">{esc(str(r["item"]))}{q}</span>'
                    f'<span class="pb-c"><i class="{k}"></i>{esc(str(r["category"]))}</span>'
                    f'<span class="pb-a">₹{inr(r["amount"])}</span></div>')
    head = ('<div class="pb-row pb-h"><span>Date</span><span>What</span><span>Category</span>'
            '<span class="pb-a">Amount</span></div>')
    return md('<div class="fb-passbook">' + head + "".join(rows) + '</div>')


# ------------------------------------------------------------------ gullak tab
def gullak_left_html(p, prev, saved, target):
    return md(f'''<div class="fb-pot-stage">
<span class="fb-deva" lang="hi">गुल्लक</span>
<div class="fb-pot-glow"></div><div class="fb-wm fb-wm-pot"></div>
{gullak_svg(p, prev)}
<div class="fb-pot-cap"><span class="fb-mono">₹{inr(saved)} of ₹{inr(target)}</span><b>{round(p * 100)}%</b></div>
</div>''')


def plan_html(name, plan, sentence, too_steep):
    if not plan["ok"]:
        return md(f'''<div class="fb-plan"><h2 class="fb-d1">{esc(name)}</h2>
<div class="fb-note-slip">{stamp("Check the plan", "grey", new=True)}<p>{esc(plan["msg"])}</p></div></div>''')
    msg = (f'<div class="fb-note-slip err">{stamp("Too steep", new=True)}<p>{md_inline(sentence)}</p></div>'
           if too_steep else f'<p class="fb-plan-s">{md_inline(sentence)}</p>')
    return md(f'''<div class="fb-plan">
<h2 class="fb-d1">{esc(name)}</h2>
<div class="fb-perday"><span>Drop</span><b>₹{inr(plan["per_day"])}</b><span>a day</span></div>
<div class="fb-pills"><span>₹{inr(plan["per_week"])} a week</span><span>{plan["days"]} days left</span></div>
{msg}
</div>''')


# ------------------------------------------------------------------ quiz
def quiz_panel_html(question):
    return md(f'''<section class="fb-ink fb-quiz-q">
<div class="fb-wm fb-wm-tr"></div>
<span class="fb-lab mari">Today's question, {date.today():%d %b}</span>
<h2 class="fb-d2 on-ink">{esc(question)}</h2>
</section>''')


def quiz_result_html(right, answer, why):
    if right:
        return md(f'''<div class="fb-result">{stamp("Correct", "green", new=True, cls="big")}
<p>Correct. {md_inline(why)}</p></div>''')
    return md(f'''<div class="fb-result">{stamp("Not quite", new=True, cls="big")}
<p>Not quite. The answer is <b>{esc(answer)}</b>. {md_inline(why)}</p></div>''')


def quiz_style(qi, right_i, pick_i):
    base = f'.st-key-quiz_{qi} [role="radiogroup"] > div'
    css = [f'{base}:nth-child({right_i + 1}) > label{{background:var(--mint-soft);box-shadow:inset 0 0 0 1.5px var(--engrave),var(--sh-1);}}',
           f'{base}:nth-child({right_i + 1}) > label::before{{content:"✓";background:var(--engrave);color:#fff;box-shadow:none;}}']
    if pick_i != right_i:
        css += [f'{base}:nth-child({pick_i + 1}) > label{{background:var(--verm-soft);box-shadow:inset 0 0 0 1.5px var(--verm),var(--sh-1);}}',
                f'{base}:nth-child({pick_i + 1}) p{{color:var(--verm-deep)!important;text-decoration:line-through;}}',
                f'{base}:nth-child({pick_i + 1}) > label::before{{content:"×";background:var(--verm);color:#fff;box-shadow:none;}}']
    for i in range(4):
        if i not in (right_i, pick_i):
            css.append(f'{base}:nth-child({i + 1}) > label{{opacity:.5;}}')
    return "<style>" + "".join(css) + "</style>"


def quiz_side_html(q):
    """Right column of the quiz: where the reason comes from (parsed from the question's own text),
    when the next question arrives, and how questions are checked. Nothing invented."""
    why = q.get("why", "")
    tix = []
    for m in re.finditer(r"FAME Message (\d+)", why):
        tix.append(("FAME 4th ed.", f"Message {m.group(1)}"))
    if "BE(A)WARE" in why:
        tix.append(("BE(A)WARE", "RBI booklet"))
    if "DICGC" in why and not tix:
        tix.append(("Deposit insurance FAQs", "DICGC"))
    if "sachet.rbi.org.in" in why:
        tix.append(("Sachet", "sachet.rbi.org.in"))
    if tix:
        src = '<div class="fb-tickets">' + "".join(ticket(i + 1, t, l) for i, (t, l) in enumerate(tix)) + '</div>'
    else:
        src = '<p class="qs-p">A worked sum. The reason shows the arithmetic, so there is no guide page to cite.</p>'
    tomorrow = date.today() + timedelta(days=1)
    return md(f'''<div class="fb-quiz-side">
<div class="qs-card"><span class="fb-lab dark">Checked against</span>{src}</div>
<div class="qs-card"><span class="fb-lab dark">Next question</span><b class="qs-date">{tomorrow:%d %b}</b>
<p class="qs-p">A new question every day, picked by the date.</p></div>
<div class="qs-note">{logo_svg(32)}<p>One question a day. Every answer is checked against the RBI guides FinBuddy uses.</p></div>
</div>''')


def milestones_html(target, saved, per_day, ok):
    """25/50/75/100% of the goal with the date each is reached at the plan's own daily pace."""
    if not ok or not target or target <= 0:
        return ""
    today = date.today()
    cells = []
    for f in (0.25, 0.5, 0.75, 1.0):
        amt = target * f
        if saved >= amt:
            when, cls = "Reached", " done"
        elif per_day and per_day > 0:
            when, cls = f"by {today + timedelta(days=math.ceil((amt - saved) / per_day)):%d %b %Y}", ""
        else:
            when, cls = "", ""
        cells.append(f'<div class="ms-cell{cls}"><span class="ms-dot"></span><b>{int(f * 100)}%</b>'
                     f'<span class="ms-amt">₹{inr(amt)}</span><span class="ms-when">{when}</span></div>')
    reached = min(max((saved / target - 0.25) / 0.75, 0), 1)   # line runs from the 25% dot to the 100% dot
    return md(f'''<section class="fb-ms">
<h3 class="fb-h3 ms-h">On this pace</h3>
<div class="ms-row"><div class="ms-line"><span class="fb-thread h"></span><i style="width:{reached * 100:.1f}%"></i></div>{"".join(cells)}</div>
</section>''')


# ------------------------------------------------------------------ how it works tab
def how_panel_html(n_chunks, min_score, min_rerank):
    return md(f'''<aside class="fb-ink fb-how-panel">
<div class="fb-wm fb-wm-br"></div>
<div class="hp-n"><b>4</b><span>official guides</span></div>
<div class="hp-n"><b>{n_chunks}</b><span>passages</span></div>
<div class="hp-n sm"><b>≥ {min_score} / ≥ {min_rerank}</b><span>the two bars an answer must clear</span></div>
</aside>''')


def pipeline_html(n_chunks, min_score, min_rerank):
    steps = [
        ("Dataset", f"4 official consumer guides from the RBI and DICGC, {n_chunks} passages."),
        ("Chunking", "About 150 words each, cut on sentence boundaries with a 30-word overlap. Short FAQ answers stay whole."),
        ("Embeddings", '<code>BAAI/bge-small-en-v1.5</code>: free, runs on a CPU, 384 dimensions.'),
        ("Vector store", "FAISS, cosine similarity. The top 12 candidates go forward."),
        ("Re-ranking", 'A small cross-encoder (<code>ms-marco-MiniLM-L-6-v2</code>) re-reads question and passage, then re-orders.'),
        ("Generation", "Extractive. The answer is made only of sentences from the cited passages, each tagged [n]."),
        ("Declining", "Out-of-scope topics (stock tips, mutual funds, crypto, tax filing, bank or SMS linking) are declined up front."),
    ]
    nodes = "".join(f'<li class="pl-node" style="--k:{i}">{logo_svg(28)}<div><b>{t}</b><p>{d}</p></div></li>'
                    for i, (t, d) in enumerate(steps))
    fork = '''<svg class="pl-fork" viewBox="0 0 620 70" preserveAspectRatio="none" aria-hidden="true">
<defs><linearGradient id="thr-pl" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#2F7D63"/><stop offset=".5" stop-color="#E7CF7A"/><stop offset="1" stop-color="#7FA392"/></linearGradient></defs>
<path d="M14 0 C14 46 151 22 151 70" fill="none" stroke="url(#thr-pl)" stroke-width="8" stroke-dasharray="16 10" vector-effect="non-scaling-stroke"/>
<path d="M14 0 C14 46 469 22 469 70" fill="none" stroke="#C8321A" stroke-width="3" stroke-dasharray="2 6" stroke-linecap="round" vector-effect="non-scaling-stroke"/></svg>'''
    return md(f'''<div class="fb-pipe">
<div class="pl-list"><span class="pl-thread"></span>
<ol>{nodes}</ol></div>
<div class="pl-forkwrap" style="--k:7">{fork}
<div class="pl-outs">
<div class="pl-out ok"><span class="fb-okseal">✓</span><b>Answers, with the page</b><p>Only when a passage clears both bars.</p></div>
<div class="pl-out no">{stamp("Says no")}<p>When cosine &lt; {min_score} or re-rank &lt; {min_rerank}, or the topic is out of scope.</p></div>
</div></div>
</div>''')


def guide_cards_html(src_rows):
    """src_rows: list of dicts with title, publisher, url, chunks (grouped from data, real)."""
    cards = []
    for i, r in enumerate(src_rows):
        cards.append(f'''<a class="fb-guide" style="--ang:{[0, 45, 90, 135][i % 4]}deg" href="{esc(r["url"])}" target="_blank" rel="noopener noreferrer">
<span class="g-band"></span><span class="fb-lab">{esc(_pub_short(r["publisher"]))}</span>
<b class="g-t">{esc(r["title"])}</b>
<span class="g-n"><b>{r["chunks"]}</b> passages</span>
<span class="fb-open"><span>Open the guide</span><i>↗</i></span></a>''')
    return md('<div class="fb-guides">' + "".join(cards) + '</div>')


# ------------------------------------------------------------------ CSS
_GRAIN = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='160' height='160'%3E%3Cfilter id='n'%3E"
          "%3CfeTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='3' stitchTiles='stitch'/%3E%3CfeColorMatrix "
          "values='0 0 0 0 .05 0 0 0 0 .16 0 0 0 0 .13 0 0 0 .5 0'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' "
          "filter='url(%23n)'/%3E%3C/svg%3E")
_SPECKLE = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='120' height='60'%3E%3Cfilter id='i'%3E"
            "%3CfeTurbulence type='fractalNoise' baseFrequency='.7' numOctaves='2' seed='3'/%3E%3CfeColorMatrix values='0 0 0 0 0 "
            "0 0 0 0 0 0 0 0 0 0 0 0 0 -1.4 1.9'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23i)'/%3E%3C/svg%3E")
_WAVE = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='40' height='10'%3E%3Cpath d='M0 5 Q10 0 20 5 T40 5' "
         "fill='none' stroke='%239FD3B9' stroke-opacity='.35'/%3E%3Cpath d='M0 5 Q10 10 20 5 T40 5' fill='none' stroke='%239FD3B9' "
         "stroke-opacity='.35'/%3E%3C/svg%3E")

CSS = r"""
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wdth,wght@12..96,75..100,400..800&family=Geist:wght@400..700&family=Geist+Mono:wght@400..600&display=swap');
@import url('https://fonts.googleapis.com/css2?family=Rozha+One&text=%E0%A4%97%E0%A5%81%E0%A4%B2%E0%A5%8D%E0%A4%B2%E0%A4%95&display=swap');
@property --n { syntax:'\3c integer>'; inherits:false; initial-value:0; }
:root{
  --paper:#ECF0E7; --paper-2:#F7F9F3; --sheet:#FFFFFF; --rule:#C9D3C6; --edge:#6F8278;
  --ink:#0C2A21; --ink-2:#14382D; --muted:#4E6157; --engrave:#1F6B52; --mint:#9FD3B9; --mint-2:#BFD3C8; --mint-soft:#DCEFE3;
  --mari:#F5B301; --mari-deep:#7A5600; --mari-soft:#FDF0C4;
  --verm:#C8321A; --verm-deep:#A3260F; --verm-soft:#FBE3DC;
  --thread:linear-gradient(180deg,#7FA392 0%,#E7CF7A 35%,#2F7D63 65%,#BFD8C9 100%);
  --thread-h:linear-gradient(90deg,#7FA392 0%,#E7CF7A 35%,#2F7D63 65%,#BFD8C9 100%);
  --sh-1:0 1px 0 rgba(12,42,33,.05),0 8px 18px -12px rgba(12,42,33,.30);
  --sh-2:0 1px 0 rgba(12,42,33,.06),0 18px 40px -20px rgba(12,42,33,.38);
  --sh-3:0 2px 0 rgba(12,42,33,.06),0 30px 70px -30px rgba(12,42,33,.50);
  --hl-in:inset 0 1px 0 rgba(255,255,255,.7);
  --r-pill:999px; --r-xl:32px; --r-l:22px; --r-m:14px; --r-s:6px;
  --ease-out:cubic-bezier(.16,1,.3,1); --ease-stamp:cubic-bezier(.3,1.5,.6,1); --ease-in:cubic-bezier(.55,0,1,.45);
  --f-display:"Bricolage Grotesque",system-ui,"Noto Sans",sans-serif;
  --f-ui:"Geist",system-ui,"Noto Sans",sans-serif;
  --f-mono:"Geist Mono",ui-monospace,"Noto Sans Mono",monospace;
  --seal-url:url("__SEAL__"); --wave:url("__WAVE__");
}

/* ---------- base + chrome ---------- */
html,body{overflow-x:hidden;background:var(--paper);}
.stApp,[data-testid="stAppViewContainer"]{background:var(--paper);color:var(--ink);font-family:var(--f-ui);}
.stApp *{-webkit-font-smoothing:antialiased;}
[data-testid="stHeader"],[data-testid="stToolbar"],[data-testid="stMainMenu"],[data-testid="stAppDeployButton"],
[data-testid="stStatusWidget"],[data-testid="stDecoration"],#MainMenu,footer{display:none!important;}
[data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"],[data-testid="stExpandSidebarButton"],[data-testid="stSidebarCollapseButton"]{display:none!important;}
[data-testid="stElementContainer"][data-stale="true"],[data-stale="true"]{opacity:1!important;}
[data-testid="stMainBlockContainer"]{max-width:1240px;padding:20px 48px 112px;}
[data-testid="stAppViewContainer"]::after{content:"";position:fixed;inset:0;pointer-events:none;z-index:2;opacity:.22;mix-blend-mode:multiply;background-image:url("__GRAIN__");}
[data-testid="stMarkdownContainer"],[data-testid="stMarkdownContainer"] p,[data-testid="stMarkdownContainer"] li{font-family:var(--f-ui);color:var(--ink);}
[data-testid="stMarkdownContainer"] p,[data-testid="stMarkdownContainer"] li{font-size:16px;line-height:1.65;}
[data-testid="stMarkdownContainer"] strong,[data-testid="stMarkdownContainer"] b{font-weight:650;}
[data-testid="stMarkdownContainer"] h1,[data-testid="stMarkdownContainer"] h2,[data-testid="stMarkdownContainer"] h3{padding:0;}
[data-testid="stMarkdownContainer"] h1 a,[data-testid="stMarkdownContainer"] h2 a,[data-testid="stMarkdownContainer"] h3 a,
[data-testid="stHeaderActionElements"]{display:none!important;}
[data-testid="stCaptionContainer"],[data-testid="stCaptionContainer"] p{color:var(--muted);font-size:13px;line-height:1.45;}
.fb-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;}
:focus-visible{outline:none;}
code.fb-token,.fb-token{display:inline-block;font:500 .88em/1.35 var(--f-mono);color:var(--ink);background:var(--sheet);border:1.5px dashed var(--edge);border-radius:6px;padding:1px 8px;vertical-align:baseline;}
.fb-token.ink{background:transparent;color:var(--paper);border-color:var(--mint);}

/* type */
.fb-h1{font-family:var(--f-display)!important;font-weight:800!important;font-stretch:75%;font-variation-settings:"wdth" 75,"opsz" 96;letter-spacing:-.02em;line-height:.92!important;font-size:104px!important;color:var(--paper)!important;margin:0!important;padding:0!important;text-wrap:balance;}
.fb-h1 em{font-style:normal;color:var(--mari);}
.fb-d1,.fb-d2,.fb-cell h3{font-family:var(--f-display)!important;font-weight:700!important;font-stretch:88%;font-variation-settings:"wdth" 88,"opsz" 48;color:var(--ink);margin:0;padding:0!important;}
.fb-d1{font-size:64px!important;line-height:1!important;letter-spacing:-.015em;}
.fb-d2{font-size:40px!important;line-height:1.08!important;letter-spacing:-.01em;}
.fb-cell h3{font-size:28px!important;line-height:1.12!important;letter-spacing:-.01em;}
.on-ink{color:var(--paper)!important;}
.fb-lead{font:400 19px/1.55 var(--f-ui)!important;color:var(--mint-2)!important;max-width:40ch;margin:24px 0 0!important;}
.fb-lead .fb-token{background:transparent;color:var(--paper);border-color:var(--mint);}
.fb-lab{display:block;font:600 12px/1.2 var(--f-mono);letter-spacing:.12em;text-transform:uppercase;color:var(--mint);}
.fb-lab.mari{color:var(--mari);}
.fb-mono{font-family:var(--f-mono);font-variant-numeric:tabular-nums;}
.fb-h-sec{margin:0 0 20px!important;}

/* ---------- seal + watermark ---------- */
.fb-seal{display:block;color:var(--mint);width:100%;height:auto;}
.fb-seal.is-draw path,.fb-seal.is-draw circle{stroke-dasharray:1;stroke-dashoffset:1;animation:fb-draw 1600ms var(--ease-out) forwards;animation-delay:calc(300ms + var(--i) * 40ms);}
.fb-seal.sm.is-draw path,.fb-seal.sm.is-draw circle{animation-duration:1100ms;animation-delay:calc(120ms + var(--i) * 22ms);}
@keyframes fb-draw{to{stroke-dashoffset:0;}}
.fb-wm{position:absolute;width:520px;aspect-ratio:1;background:currentColor;color:var(--mint);opacity:.10;-webkit-mask:var(--seal-url) center/contain no-repeat;mask:var(--seal-url) center/contain no-repeat;pointer-events:none;}
.fb-wm-br{right:-140px;bottom:-200px;}
.fb-wm-tr{right:-150px;top:-190px;width:440px;}

/* ---------- ink panels (markdown + keyed containers) ---------- */
.fb-ink,.st-key-hero,.st-key-cta2{position:relative;background:var(--ink) radial-gradient(120% 90% at 85% 0%,rgba(31,107,82,.55),transparent 60%);border-radius:var(--r-xl);color:var(--paper);overflow:hidden;box-shadow:var(--sh-3);isolation:isolate;}
.fb-ink::before,.st-key-hero::before,.st-key-cta2::before{content:"";position:absolute;inset:12px;border:1px solid rgba(159,211,185,.22);border-radius:calc(var(--r-xl) - 12px);pointer-events:none;z-index:0;}
.fb-ink::after,.st-key-hero::after,.st-key-cta2::after{content:"";position:absolute;left:24px;right:24px;top:20px;height:10px;background:var(--wave) repeat-x;opacity:.7;pointer-events:none;z-index:0;
  box-shadow:none;}
.fb-ink > *{position:relative;z-index:1;}
.fb-ink > .fb-wm{position:absolute;z-index:0;}

/* ---------- app bar + nav ---------- */
.fb-bar{display:flex;align-items:center;justify-content:space-between;height:64px;}
.fb-brand{display:inline-flex;align-items:center;gap:10px;}
.fb-word{font:800 24px/1 var(--f-display);font-stretch:80%;font-variation-settings:"wdth" 80,"opsz" 48;letter-spacing:-.02em;color:var(--ink);}
.fb-allow{display:inline-flex;align-items:center;gap:8px;height:36px;padding:0 14px;background:var(--sheet);border-radius:var(--r-pill);box-shadow:var(--sh-1),inset 0 0 0 1px var(--rule);}
.fb-allow-l{font:400 13px/1 var(--f-ui);color:var(--muted);}
.fb-allow-v{font:500 14px/1 var(--f-mono);color:var(--ink);font-variant-numeric:tabular-nums;}
.fb-allow-m{font-family:var(--f-ui);color:var(--muted);}
.st-key-fb_appbar{position:relative;z-index:6;}
[data-testid="stTabs"]{overflow:visible;}
[data-testid="stTabs"] > div{overflow:visible;}
[data-testid="stTabs"] [role="tablist"]{position:sticky;top:10px;z-index:7;width:max-content;max-width:100%;margin:-66px auto 32px;padding:5px;gap:2px;background:transparent;border-radius:var(--r-pill);box-shadow:none;overflow:visible;isolation:isolate;}
[data-testid="stTabs"] [role="tablist"]::before{content:""!important;display:block!important;position:absolute;inset:-8px -10px;border-radius:var(--r-pill);background:rgba(236,240,231,.9);-webkit-backdrop-filter:blur(10px);backdrop-filter:blur(10px);z-index:-2;pointer-events:none;}
[data-testid="stTabs"] [role="tablist"]::after{content:""!important;display:block!important;position:absolute;inset:0;border-radius:var(--r-pill);background:var(--ink);box-shadow:var(--sh-2);z-index:-1;pointer-events:none;height:auto!important;width:auto!important;}
@supports not ((backdrop-filter:blur(1px)) or (-webkit-backdrop-filter:blur(1px))){[data-testid="stTabs"] [role="tablist"]::before{background:var(--paper);}}
[data-testid="stTab"]{height:44px;padding:0 18px;border-radius:var(--r-pill);color:var(--mint-2);font:500 15px/1 var(--f-ui);isolation:isolate;position:relative;transition:color 200ms var(--ease-out);margin:0!important;background:transparent;}
[data-testid="stTab"] [data-testid="stMarkdownContainer"],.stButton button [data-testid="stMarkdownContainer"],[data-testid="stFormSubmitButton"] button [data-testid="stMarkdownContainer"],[data-testid="stDownloadButton"] button [data-testid="stMarkdownContainer"]{color:inherit!important;}
.stButton button p,[data-testid="stFormSubmitButton"] button p,[data-testid="stDownloadButton"] button p{color:inherit!important;}
[data-testid="stTab"] p{font:inherit!important;color:inherit!important;white-space:nowrap;margin:0!important;}
[data-testid="stTab"][data-hovered]{color:var(--paper);}
[data-testid="stTab"][data-selected]{color:var(--ink);font-weight:600;}
[data-testid="stTab"] .react-aria-SelectionIndicator{position:absolute;left:0;right:0;top:0!important;bottom:0!important;height:100%!important;width:100%;border-radius:var(--r-pill);z-index:-1;background:var(--mari)!important;box-shadow:inset 0 1px 0 rgba(255,255,255,.45);transition:translate 380ms var(--ease-out),width 380ms var(--ease-out)!important;}
[data-testid="stTab"][data-focus-visible]{box-shadow:0 0 0 3px var(--ink),0 0 0 5px var(--mari);}
[data-testid="stTabsScrollLeft"],[data-testid="stTabsScrollRight"]{display:none!important;}
[data-testid="stTabPanel"]{padding-top:0!important;}
[data-testid="stTabPanel"]:not([data-st-inactive]) > [data-testid="stVerticalBlock"] > *:not(:has(.st-key-fb_box)){animation:fb-rise 520ms var(--ease-out) both;}
[data-testid="stTabPanel"]:not([data-st-inactive]) > [data-testid="stVerticalBlock"] > *:nth-child(2){animation-delay:50ms;}
[data-testid="stTabPanel"]:not([data-st-inactive]) > [data-testid="stVerticalBlock"] > *:nth-child(3){animation-delay:100ms;}
[data-testid="stTabPanel"]:not([data-st-inactive]) > [data-testid="stVerticalBlock"] > *:nth-child(4){animation-delay:150ms;}
[data-testid="stTabPanel"]:not([data-st-inactive]) > [data-testid="stVerticalBlock"] > *:nth-child(5){animation-delay:200ms;}
[data-testid="stTabPanel"]:not([data-st-inactive]) > [data-testid="stVerticalBlock"] > *:nth-child(n+6){animation-delay:250ms;}
@keyframes fb-rise{from{opacity:0;transform:translateY(14px);}}

/* ---------- buttons ---------- */
.stButton button,[data-testid="stFormSubmitButton"] button,[data-testid="stDownloadButton"] button{font:500 15px/1.3 var(--f-ui);border-radius:var(--r-pill);min-height:44px;padding:0 20px;transition:transform 220ms var(--ease-out),box-shadow 220ms var(--ease-out),background-color 200ms,color 200ms,border-color 200ms;}
.stButton button p,[data-testid="stFormSubmitButton"] button p,[data-testid="stDownloadButton"] button p{font:inherit;color:inherit;}
.stButton button:active,[data-testid="stFormSubmitButton"] button:active,[data-testid="stDownloadButton"] button:active{transform:scale(.98);transition-duration:100ms;}
[data-testid="stBaseButton-primary"],[data-testid="stBaseButton-primaryFormSubmit"]{background:var(--mari)!important;color:var(--ink)!important;border:0!important;font-weight:600!important;box-shadow:inset 0 1px 0 rgba(255,255,255,.45),var(--sh-1);}
[data-testid="stBaseButton-primary"]:hover,[data-testid="stBaseButton-primaryFormSubmit"]:hover{transform:translateY(-2px);box-shadow:inset 0 1px 0 rgba(255,255,255,.45),var(--sh-2);}
[data-testid="stBaseButton-secondary"],[data-testid="stBaseButton-secondaryFormSubmit"],[data-testid="stDownloadButton"] button{background:var(--sheet)!important;color:var(--ink)!important;border:0!important;box-shadow:inset 0 0 0 1px var(--edge),var(--sh-1);}
[data-testid="stBaseButton-secondary"]:hover,[data-testid="stBaseButton-secondaryFormSubmit"]:hover,[data-testid="stDownloadButton"] button:hover{transform:translateY(-2px);box-shadow:inset 0 0 0 1.5px var(--ink),var(--sh-2);}
[data-testid="stBaseButton-tertiary"]{color:var(--muted)!important;background:transparent!important;border:0!important;padding:0 6px!important;min-height:44px;}
[data-testid="stBaseButton-tertiary"]:hover{color:var(--verm)!important;}
.stButton button:focus-visible,[data-testid="stFormSubmitButton"] button:focus-visible,[data-testid="stDownloadButton"] button:focus-visible{box-shadow:0 0 0 3px var(--paper),0 0 0 5px var(--mari)!important;}
[data-testid="stBaseButton-primary"]:focus-visible,[data-testid="stBaseButton-primaryFormSubmit"]:focus-visible{box-shadow:0 0 0 3px var(--paper),0 0 0 5px var(--ink)!important;}
.st-key-mm_add button,[data-testid="stFormSubmitButton"].st-key-add_btn button{background:var(--ink)!important;color:var(--paper)!important;box-shadow:var(--sh-1)!important;}

/* the big CTA: button-in-button */
.st-key-start_chatting button,.st-key-start_chatting_2 button{min-height:60px;height:60px;padding:0 10px 0 28px;gap:14px;font-size:17px!important;}
.st-key-start_chatting button p,.st-key-start_chatting_2 button p{font-size:17px!important;font-weight:600!important;}
.st-key-start_chatting button [data-testid="stIconMaterial"],.st-key-start_chatting_2 button [data-testid="stIconMaterial"]{display:grid;place-items:center;width:40px;height:40px;border-radius:50%;background:var(--ink);color:var(--mari);font-size:22px;transition:transform 220ms var(--ease-out);}
.st-key-start_chatting button span:has(> [data-testid="stIconMaterial"]),.st-key-start_chatting_2 button span:has(> [data-testid="stIconMaterial"]){display:inline-flex;width:auto!important;height:auto!important;flex:none;overflow:visible;margin:0!important;}
.st-key-start_chatting button [data-testid="stIconMaterial"],.st-key-start_chatting_2 button [data-testid="stIconMaterial"]{flex:none;box-sizing:border-box;line-height:40px;text-align:center;}
.st-key-start_chatting button > div > span,.st-key-start_chatting_2 button > div > span{gap:14px;align-items:center;}
.st-key-start_chatting button:hover [data-testid="stIconMaterial"],.st-key-start_chatting_2 button:hover [data-testid="stIconMaterial"]{transform:translate(3px,-1px) scale(1.06);}
.st-key-start_chatting{margin-top:40px;}
.st-key-start_chatting button:focus-visible,.st-key-start_chatting_2 button:focus-visible{box-shadow:0 0 0 3px var(--ink),0 0 0 5px var(--mari)!important;}

/* ---------- inputs ---------- */
[data-testid="stWidgetLabel"] p,[data-testid="stWidgetLabel"] label{font:500 13px/1.3 var(--f-ui)!important;color:var(--muted)!important;}
[data-testid="stTextInput"] [data-baseweb="input"],[data-testid="stNumberInput"] [data-baseweb="input"],[data-testid="stDateInput"] [data-baseweb="input"]{background:var(--sheet)!important;border:0!important;border-radius:var(--r-m)!important;box-shadow:inset 0 0 0 1px var(--edge);min-height:52px;transition:box-shadow 160ms;}
[data-testid="stTextInput"] [data-baseweb="base-input"],[data-testid="stNumberInput"] [data-baseweb="base-input"],[data-testid="stDateInput"] [data-baseweb="base-input"]{background:transparent!important;}
[data-testid="stTextInput"] input,[data-testid="stNumberInput"] input,[data-testid="stDateInput"] input{font:500 16px/1.3 var(--f-ui)!important;color:var(--ink)!important;}
[data-testid="stNumberInput"] input{font-family:var(--f-mono)!important;font-variant-numeric:tabular-nums;}
[data-testid="stTextInput"] [data-baseweb="input"]:focus-within,[data-testid="stNumberInput"] [data-baseweb="input"]:focus-within,[data-testid="stDateInput"] [data-baseweb="input"]:focus-within{box-shadow:inset 0 0 0 1.5px var(--ink),0 0 0 3px rgba(245,179,1,.45);}
[data-testid="stNumberInputStepDown"],[data-testid="stNumberInputStepUp"]{background:transparent!important;color:var(--muted)!important;border-radius:10px;}
[data-testid="stNumberInputStepDown"]:hover,[data-testid="stNumberInputStepUp"]:hover{background:var(--paper)!important;color:var(--ink)!important;}
[data-testid="stCheckbox"] label p{font:500 15px/1.3 var(--f-ui)!important;color:var(--ink)!important;}
[data-testid="stForm"]{border:0!important;padding:0!important;background:transparent;}

/* expanders: the slip's tear-off stub */
[data-testid="stExpander"] details{border:0!important;border-top:1.5px dashed var(--rule)!important;border-radius:0!important;background:transparent!important;}
[data-testid="stExpander"] summary{background:transparent!important;min-height:44px;padding:0 2px!important;font:600 14px/1.3 var(--f-ui);color:var(--ink);}
[data-testid="stExpander"] summary p{font:600 14px/1.3 var(--f-ui)!important;color:var(--ink)!important;}
[data-testid="stExpander"] summary [data-testid="stIconMaterial"]{color:var(--muted);}
[data-testid="stExpander"] summary:hover p{color:var(--engrave)!important;}
[data-testid="stExpanderDetails"]{padding:4px 0 12px!important;}
.st-key-why_box [data-testid="stExpander"] summary p,[data-testid="stExpander"]:has(.fb-why) summary p{font-weight:500!important;font-size:13px!important;color:var(--muted)!important;}
[data-testid="stDataFrame"]{border-radius:var(--r-m);overflow:hidden;box-shadow:var(--sh-1),inset 0 0 0 1px var(--rule);background:var(--sheet);}

/* ---------- stamps, badge, tickets ---------- */
.fb-stamp{display:inline-block;width:max-content;align-self:flex-start;font:700 13px/1 var(--f-mono);letter-spacing:.14em;text-transform:uppercase;color:var(--verm);padding:7px 11px;border-radius:var(--r-s);border:2px solid currentColor;box-shadow:inset 0 0 0 2px var(--paper-2),inset 0 0 0 3px currentColor;transform:rotate(-3deg);
  -webkit-mask-image:url("__SPECKLE__");mask-image:url("__SPECKLE__");-webkit-mask-size:120px 60px;mask-size:120px 60px;white-space:nowrap;}
.fb-stamp.grey{color:var(--muted);} .fb-stamp.green{color:var(--engrave);}
.fb-stamp.mari{color:var(--ink);background:var(--mari);box-shadow:none;border-color:var(--mari);}
.fb-stamp.mari-soft{color:var(--mari-deep);background:var(--mari-soft);border-color:var(--mari-deep);box-shadow:inset 0 0 0 2px var(--mari-soft),inset 0 0 0 3px var(--mari-deep);}
.fb-stamp.big{font-size:18px;padding:10px 14px;border-width:2.5px;transform:rotate(-4deg);}
.fb-fresh .fb-stamp,.fb-stamp.is-new{animation:fb-thud 260ms var(--ease-stamp) both;}
@keyframes fb-thud{from{opacity:0;transform:rotate(-8deg) scale(1.35);}}
.fb-badge{display:inline-flex;align-items:center;gap:7px;height:28px;padding:0 12px 0 6px;border-radius:var(--r-pill);background:var(--mint-soft);color:var(--engrave);font:600 13px/1 var(--f-ui);white-space:nowrap;}
.fb-fresh .fb-badge{animation:fb-pop 260ms var(--ease-out) 120ms both;}
@keyframes fb-pop{from{opacity:0;transform:scale(.9);}}
.fb-tickets{display:flex;flex-wrap:wrap;gap:8px;margin:4px 0 6px;}
.fb-ticket{display:inline-flex;align-items:stretch;height:34px;background:var(--sheet);border-radius:10px;box-shadow:inset 0 0 0 1px var(--rule),var(--sh-1);font:500 13px/34px var(--f-ui);color:var(--ink);overflow:hidden;white-space:nowrap;}
.fb-ticket b{display:grid;place-items:center;min-width:34px;background:var(--ink);color:var(--mari);font:600 13px/1 var(--f-mono);}
.fb-ticket span{padding:0 12px;border-right:1.5px dashed var(--rule);}
.fb-ticket i{font:500 13px/34px var(--f-mono);font-style:normal;color:var(--mari-deep);padding:0 12px;background:linear-gradient(var(--mari),var(--mari)) no-repeat left 10px bottom 7px/0% 2px;}
.fb-ref{display:inline-grid;place-items:center;min-width:17px;height:17px;padding:0 3px;margin-left:3px;border-radius:4px;background:var(--ink);color:var(--mari);font:600 11px/1 var(--f-mono);vertical-align:2px;}
.fb-date{margin-left:auto;font:500 12px/1 var(--f-mono);color:var(--muted);letter-spacing:.04em;}

/* ---------- cover ---------- */
.st-key-hero{min-height:min(720px,calc(100dvh - 120px));padding:72px 64px!important;justify-content:center;margin-top:8px;}
.st-key-hero > [data-testid="stElementContainer"]:first-child{position:absolute!important;inset:0;z-index:0;pointer-events:none;margin:0;width:auto!important;}
.st-key-hero [data-testid="stHorizontalBlock"]{position:relative;z-index:1;}
.fb-hero-seal{position:absolute;right:-90px;top:-70px;width:460px;opacity:.85;}
.fb-hero-seal .fb-seal{color:var(--mint);}
.fb-dk{display:block;} .fb-ph{display:none;}
.fb-demo{position:relative;width:420px;max-width:100%;margin-left:auto;transform:rotate(-2deg);}
.fb-demo-u{margin-left:auto;width:max-content;max-width:86%;background:var(--paper);color:var(--ink);font:500 15px/1.45 var(--f-ui);padding:11px 16px;border-radius:20px 20px 6px 20px;box-shadow:var(--sh-2);animation:fb-rise 500ms var(--ease-out) 900ms both;}
.fb-demo-think{display:flex;align-items:center;gap:10px;margin:14px 0 0 4px;color:var(--mint-2);font:500 14px/1 var(--f-ui);opacity:0;animation:fb-think-show 900ms linear 1500ms both;}
.fb-demo-think .fb-bars i{background:var(--mint);}
@keyframes fb-think-show{0%,100%{opacity:0;}8%,90%{opacity:1;}}
.fb-demo-slip{position:relative;margin-top:-24px;background:var(--paper-2);color:var(--ink);border-radius:var(--r-l);padding:20px 24px 18px 44px;box-shadow:var(--sh-3),var(--hl-in);animation:fb-print-in 700ms var(--ease-out) 2400ms backwards;}
.fb-demo-slip::before{content:"";position:absolute;left:18px;top:22px;bottom:22px;width:8px;border-radius:2px;background:var(--thread);background-size:100% 160%;-webkit-mask:repeating-linear-gradient(#000 0 16px,transparent 16px 26px);mask:repeating-linear-gradient(#000 0 16px,transparent 16px 26px);transform-origin:top;animation:fb-thread 600ms var(--ease-out) 3100ms backwards;}
.fb-demo-slip p{font:400 15px/1.6 var(--f-ui)!important;margin:12px 0 14px!important;color:var(--ink)!important;}
.fb-demo-slip .fb-badge{animation:fb-pop 260ms var(--ease-out) 2500ms backwards;}
.fb-demo-slip .fb-ticket{animation:fb-ticket 320ms var(--ease-stamp) 3700ms backwards;}
.fb-demo-slip .fb-ticket i{animation:fb-swipe 400ms var(--ease-out) 4000ms forwards;}
@keyframes fb-print-in{from{clip-path:inset(0 0 100% 0);} to{clip-path:inset(-40px -40px -60px -40px);}}
@keyframes fb-thread{from{transform:scaleY(0);}}
@keyframes fb-ticket{from{opacity:0;transform:translateY(8px) scale(.96);}}
@keyframes fb-swipe{to{background-size:calc(100% - 24px) 2px;}}
.fb-trust{margin-top:72px;}
.fb-trust-l{font:400 15px/1.5 var(--f-ui)!important;color:var(--muted)!important;margin:0 0 14px!important;}
.fb-band{position:relative;height:22px;border-radius:3px;overflow:hidden;background:var(--thread-h);background-size:160% 100%;box-shadow:inset 0 0 0 1px rgba(12,42,33,.12);}
.fb-band::before,.fb-band::after{content:"";position:absolute;left:0;right:0;height:3px;background:repeating-linear-gradient(90deg,var(--paper) 0 10px,transparent 10px 32px);pointer-events:none;z-index:1;}
.fb-band::before{top:0;} .fb-band::after{bottom:0;}
.fb-band-track{display:flex;width:max-content;gap:40px;padding-left:20px;animation:fb-marquee 40s linear infinite;}
.fb-band:hover .fb-band-track{animation-play-state:paused;}
.fb-band-track span{font:600 11px/22px var(--f-mono);letter-spacing:.14em;text-transform:uppercase;color:var(--ink);white-space:nowrap;}
@keyframes fb-marquee{to{transform:translateX(-50%);}}
.fb-docs{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;margin-top:20px;}
.fb-doc{background:var(--sheet);border-radius:var(--r-m);box-shadow:var(--sh-1),inset 0 0 0 1px rgba(201,211,198,.6);padding:14px 18px;display:flex;flex-direction:column;gap:3px;position:relative;}
.fb-doc::before{content:"";position:absolute;left:18px;top:-1px;width:28px;height:3px;border-radius:0 0 2px 2px;background:var(--mari);}
.fb-doc b{font:600 15px/1.3 var(--f-ui);color:var(--ink);}
.fb-doc span{font:400 13px/1.4 var(--f-ui);color:var(--muted);}
.fb-bento{display:grid;grid-template-columns:repeat(12,1fr);gap:16px;margin-top:112px;}
.fb-cell{position:relative;border-radius:var(--r-l);padding:32px;min-height:340px;overflow:hidden;display:flex;flex-direction:column;box-shadow:var(--sh-2),var(--hl-in);}
.fb-cell > p{font:400 16px/1.55 var(--f-ui)!important;color:var(--muted)!important;margin:10px 0 0!important;max-width:36ch;}
.fb-cell .c-vis{margin-top:auto;padding-top:28px;display:flex;flex-direction:column;gap:12px;}
.c-ask{grid-column:1 / span 7;background:var(--paper-2);}
.c-no{grid-column:8 / span 5;background:var(--verm-soft) repeating-linear-gradient(135deg,rgba(200,50,26,.06) 0 1.5px,transparent 1.5px 7px);}
.c-no > p{color:var(--verm-deep)!important;}
.c-no .c-vis{align-items:flex-start;}
.c-no .fb-stamp{margin:6px 0 0 8px;background:rgba(251,227,220,.6);box-shadow:inset 0 0 0 2px var(--verm-soft),inset 0 0 0 3px currentColor;}
.c-log{grid-column:1 / span 5;background:var(--mint-soft);}
.c-save{grid-column:6 / span 7;background:var(--mari);flex-direction:row;gap:16px;}
.c-save .c-txt{display:flex;flex-direction:column;flex:1;}
.c-save > .c-txt > p{font:400 16px/1.55 var(--f-ui)!important;color:var(--ink)!important;opacity:.82;margin:10px 0 0!important;}
.c-save .c-num{margin-top:auto;display:flex;align-items:baseline;gap:8px;}
.c-save .c-num span{font:800 96px/.85 var(--f-display);font-stretch:75%;font-variation-settings:"wdth" 75,"opsz" 96;letter-spacing:-.02em;color:var(--ink);}
.c-save .c-num small{font:500 18px/1 var(--f-ui);color:var(--ink);}
.c-save .c-pot{width:220px;flex:none;align-self:flex-end;margin:0 -8px -12px 0;}
.c-save .fb-gullak{width:220px;}
.fb-mini-u{align-self:flex-end;max-width:80%;background:var(--ink);color:var(--paper);font:500 14px/1.45 var(--f-ui);padding:10px 15px;border-radius:18px 18px 6px 18px;}
.fb-mini-a{position:relative;background:var(--sheet);border-radius:16px;padding:14px 16px 14px 34px;box-shadow:var(--sh-1);}
.fb-mini-a p{font:400 15px/1.5 var(--f-ui)!important;margin:0 0 10px!important;}
.fb-mini-thread{position:absolute;left:14px;top:14px;bottom:14px;width:6px;border-radius:2px;background:var(--thread);-webkit-mask:repeating-linear-gradient(#000 0 12px,transparent 12px 19px);mask:repeating-linear-gradient(#000 0 12px,transparent 12px 19px);}
.fb-rc-wrap{filter:drop-shadow(0 10px 18px rgba(12,42,33,.18));max-width:400px;}
.fb-receipt{background:var(--sheet);padding:16px 20px 28px;font-family:var(--f-mono);-webkit-mask:conic-gradient(from -45deg at bottom,#0000,#000 1deg 89deg,#0000 90deg) 50%/20px 100%;mask:conic-gradient(from -45deg at bottom,#0000,#000 1deg 89deg,#0000 90deg) 50%/20px 100%;}
.fb-rc-h{display:flex;align-items:center;padding-bottom:12px;border-bottom:1.5px dashed var(--rule);}
.fb-rc-h .fb-stamp{transform:rotate(-2deg);}
.fb-rc-row{display:flex;justify-content:space-between;gap:12px;padding:10px 0;border-bottom:1.5px dashed var(--rule);font:500 14px/1.4 var(--f-mono);color:var(--ink);font-variant-numeric:tabular-nums;}
.fb-rc-row:last-child{border-bottom:0;}
.fb-rc-row b{display:block;font-weight:600;}
.fb-rc-row small{display:block;font:400 12px/1.4 var(--f-mono);color:var(--muted);}
.fb-rc-tot{font-weight:600;font-size:15px;}
.fb-how{margin-top:112px;}
.fb-how .fb-d1{max-width:16ch;}
.fb-how-row{position:relative;display:grid;grid-template-columns:1fr 1fr 1.4fr;gap:32px;margin-top:48px;}
.fb-how-line{position:absolute;left:0;right:0;top:16px;height:8px;}
.fb-thread{display:block;width:8px;border-radius:2px;background:var(--thread);background-size:100% 160%;-webkit-mask:repeating-linear-gradient(#000 0 16px,transparent 16px 26px);mask:repeating-linear-gradient(#000 0 16px,transparent 16px 26px);}
.fb-thread.h{width:auto;height:8px;background:var(--thread-h);-webkit-mask:repeating-linear-gradient(90deg,#000 0 22px,transparent 22px 32px);mask:repeating-linear-gradient(90deg,#000 0 22px,transparent 22px 32px);}
.fb-how-line .fb-thread{width:calc(100% - 300px);}
.fb-node{position:relative;display:flex;flex-direction:column;gap:6px;}
.fb-node .fb-mark{background:var(--paper);border-radius:50%;box-shadow:0 0 0 6px var(--paper);margin-bottom:12px;}
.fb-node b{font:700 24px/1.15 var(--f-display);font-stretch:88%;font-variation-settings:"wdth" 88,"opsz" 48;color:var(--ink);}
.fb-node > span{font:400 15px/1.5 var(--f-ui);color:var(--muted);max-width:30ch;}
.fb-outs{position:relative;display:grid;grid-template-columns:90px 1fr;grid-template-rows:auto auto;gap:14px 12px;margin-top:14px;align-items:center;}
.fb-fork{grid-row:1 / span 2;width:90px;height:100%;min-height:96px;}
.fb-out{display:flex;align-items:center;gap:10px;font:600 15px/1.3 var(--f-ui);color:var(--engrave);}
.fb-okseal{display:inline-grid;place-items:center;width:30px;height:30px;border-radius:50%;background:var(--engrave);color:#fff;font:700 15px/1 var(--f-ui);box-shadow:0 0 0 3px var(--mint-soft),0 0 0 4px var(--engrave);}
.st-key-cta2{margin-top:112px;padding:72px 64px!important;min-height:340px;justify-content:center;}
.st-key-cta2 > [data-testid="stElementContainer"]{position:relative;z-index:1;}
.fb-wm-close{left:-180px;top:-160px;width:620px;opacity:.12;position:absolute;}
.st-key-cta2 > [data-testid="stElementContainer"]:first-child{position:static!important;}
.fb-safety{font:400 13px/1.5 var(--f-ui)!important;color:var(--mint)!important;max-width:60ch;margin:16px 0 0!important;}
.fb-foot{font:400 13px/1.5 var(--f-ui)!important;color:var(--muted)!important;margin:40px 0 0!important;padding-top:20px;border-top:1px solid var(--rule);}
.st-key-cover > *{animation:fb-rise 700ms var(--ease-out) both;}

/* ---------- chat ---------- */
.st-key-fb_box{max-width:780px;width:100%;margin:0 auto;-webkit-mask-image:linear-gradient(to bottom,transparent 0,#000 12px,#000 calc(100% - 12px),transparent 100%);mask-image:linear-gradient(to bottom,transparent 0,#000 12px,#000 calc(100% - 12px),transparent 100%);scrollbar-width:thin;scrollbar-color:var(--rule) transparent;padding:36px 6px 28px!important;}
[data-testid="stTabPanel"] [data-testid="stChatInput"]{max-width:780px;width:100%;margin:8px auto 0;}
.st-key-fb_under{max-width:780px;width:100%;margin:6px auto 0;justify-content:space-between;align-items:center;}
.st-key-fb_under [data-testid="stMarkdownContainer"]{margin-bottom:0!important;}
.fb-under-t{font:400 13px/1.45 var(--f-ui)!important;color:var(--muted)!important;margin:0!important;}
.fb-empty{text-align:center;padding:40px 0 20px;}
.fb-empty-seal{width:150px;margin:0 auto 22px;color:var(--engrave);opacity:.7;}
.fb-empty-seal .fb-seal{color:var(--engrave);}
.fb-empty .fb-d2{animation:fb-rise 520ms var(--ease-out) 200ms both;}
.fb-empty p{font:400 16px/1.6 var(--f-ui)!important;color:var(--muted)!important;margin:10px 0 0!important;animation:fb-rise 520ms var(--ease-out) 280ms both;}
.st-key-fb_chips{justify-content:center;gap:10px!important;flex-wrap:wrap;max-width:720px;margin:6px auto 0;}
.st-key-fb_chips button{min-height:44px;padding:0 18px;background:var(--sheet)!important;box-shadow:var(--sh-1),inset 0 0 0 1px var(--rule)!important;font:500 15px/1.3 var(--f-ui)!important;}
.st-key-fb_chips button:hover{transform:translateY(-2px);box-shadow:var(--sh-2),inset 0 0 0 1.5px var(--ink)!important;}
.st-key-fb_chips button:active{transform:scale(.97);}
.st-key-fb_chips > div{animation:fb-rise 420ms var(--ease-out) both;}
.st-key-fb_chips > div:nth-child(1){animation-delay:340ms}.st-key-fb_chips > div:nth-child(2){animation-delay:380ms}.st-key-fb_chips > div:nth-child(3){animation-delay:420ms}
.st-key-fb_chips > div:nth-child(4){animation-delay:460ms}.st-key-fb_chips > div:nth-child(5){animation-delay:500ms}.st-key-fb_chips > div:nth-child(6){animation-delay:540ms}
.st-key-chip_cafe_350 button{font-family:var(--f-mono)!important;font-size:14px!important;box-shadow:var(--sh-1)!important;outline:1.5px dashed var(--edge);outline-offset:-1.5px;}
.st-key-chip_cafe_350 button [data-testid="stIconMaterial"]{color:var(--mari-deep);font-size:18px;}

[data-testid="stChatMessage"]{background:transparent!important;border:0;padding:0!important;margin:0 0 22px!important;gap:0!important;}
[data-testid="stChatMessage"] > [data-testid^="stChatMessageAvatar"]{display:none!important;}
[data-testid="stChatMessageContent"]{position:relative;min-width:0;}
/* user bubble */
[data-testid="stChatMessage"]:has(.fb-u){justify-content:flex-end;}
[data-testid="stChatMessage"]:has(.fb-u) [data-testid="stChatMessageContent"]{flex:0 1 auto;max-width:72%;margin:0 0 0 auto!important;background:var(--ink);border-radius:22px 22px 6px 22px;padding:12px 18px;box-shadow:var(--sh-1);}
[data-testid="stChatMessage"]:has(.fb-u) [data-testid="stMarkdownContainer"] p{color:var(--paper)!important;font:400 16px/1.5 var(--f-ui)!important;margin:0!important;}
[data-testid="stChatMessage"]:has(.fb-u) [data-testid="stMarkdownContainer"]{margin-bottom:0!important;}
[data-testid="stChatMessage"]:has(.fb-u.fb-fresh) [data-testid="stChatMessageContent"]{animation:fb-user 320ms var(--ease-out) both;}
@keyframes fb-user{from{opacity:0;transform:translateX(16px);}}
/* assistant: every kind starts as a slip */
[data-testid="stChatMessage"]:not(:has(.fb-u)) [data-testid="stChatMessageContent"]{width:100%;background:var(--paper-2);border-radius:var(--r-l);padding:20px 26px 10px 26px;box-shadow:var(--sh-2),var(--hl-in);}
[data-testid="stChatMessage"]:has(.fb-think) [data-testid="stChatMessageContent"]{background:transparent;box-shadow:none;padding:6px 0;}
.fb-head{display:flex;align-items:center;gap:9px;min-height:30px;margin-bottom:4px;}
.fb-who{font:600 13px/1 var(--f-ui);color:var(--ink);}
.fb-marker{display:inline-flex;align-items:center;margin-left:4px;}
[data-testid="stChatMessageContent"] [data-testid="stMarkdownContainer"] p,[data-testid="stChatMessageContent"] [data-testid="stMarkdownContainer"] li{font-size:16px;line-height:1.65;max-width:68ch;}
[data-testid="stChatMessageContent"] [data-testid="stMarkdownContainer"] ul{list-style:none;padding-left:18px;}
[data-testid="stChatMessageContent"] [data-testid="stMarkdownContainer"] ul > li{position:relative;}
[data-testid="stChatMessageContent"] [data-testid="stMarkdownContainer"] ul > li::before{content:"";position:absolute;left:-16px;top:.68em;width:6px;height:6px;background:var(--ink);transform:rotate(45deg);}
/* grounded: the security thread */
[data-testid="stChatMessage"]:has(.fb-k-answered) [data-testid="stChatMessageContent"]{padding-left:48px;}
[data-testid="stChatMessage"]:has(.fb-k-answered) [data-testid="stChatMessageContent"]::before{content:"";position:absolute;left:20px;top:22px;bottom:22px;width:8px;border-radius:2px;background:var(--thread);background-size:100% 160%;background-position:0 0;-webkit-mask:repeating-linear-gradient(#000 0 16px,transparent 16px 26px);mask:repeating-linear-gradient(#000 0 16px,transparent 16px 26px);transition:background-position 600ms var(--ease-out);transform-origin:top;}
[data-testid="stChatMessage"]:has(.fb-k-answered) [data-testid="stChatMessageContent"]:hover::before{background-position:0 60%;}
[data-testid="stChatMessage"]:has(.fb-fresh.fb-k-answered) [data-testid="stChatMessageContent"]{animation:fb-print-in 700ms var(--ease-out) backwards;}
[data-testid="stChatMessage"]:has(.fb-fresh.fb-k-answered) [data-testid="stChatMessageContent"]::before{animation:fb-thread 600ms var(--ease-out) 700ms backwards;}
[data-testid="stChatMessage"]:has(.fb-fresh) .fb-ticket{animation:fb-ticket 320ms var(--ease-stamp) 1300ms backwards;}
[data-testid="stChatMessage"]:has(.fb-fresh) .fb-ticket i{animation:fb-swipe 400ms var(--ease-out) 1600ms forwards;}
[data-testid="stChatMessage"]:has(.fb-k-answered):not(:has(.fb-fresh)) .fb-ticket i{background-size:calc(100% - 24px) 2px;}
/* declined: no thread; evidence gets a dashed inner edge */
[data-testid="stChatMessage"]:has(.fb-k-declined_evidence) [data-testid="stChatMessageContent"]{outline:1.5px dashed var(--rule);outline-offset:-8px;}
[data-testid="stChatMessage"]:has(.fb-k-empty) [data-testid="stChatMessageContent"]{width:auto;max-width:460px;}
/* error: broken red thread */
[data-testid="stChatMessage"]:has(.fb-k-error) [data-testid="stChatMessageContent"]{background:var(--verm-soft);padding-left:44px;}
[data-testid="stChatMessage"]:has(.fb-k-error) [data-testid="stChatMessageContent"]::before{content:"";position:absolute;left:20px;top:22px;bottom:22px;width:4px;border-radius:2px;background:linear-gradient(var(--verm) 0 42%,transparent 42% 52%,var(--verm) 52%);}
/* spend + allowance: a torn receipt */
[data-testid="stChatMessage"]:has(.fb-k-spend),[data-testid="stChatMessage"]:has(.fb-k-allowance){filter:drop-shadow(0 12px 18px rgba(12,42,33,.16));}
[data-testid="stChatMessage"]:has(.fb-k-spend) [data-testid="stChatMessageContent"],[data-testid="stChatMessage"]:has(.fb-k-allowance) [data-testid="stChatMessageContent"]{flex:0 1 auto;width:100%;max-width:400px;margin:0!important;background:var(--sheet);box-shadow:none;border-radius:4px 4px 0 0;padding:16px 22px 30px;
  -webkit-mask:conic-gradient(from -45deg at bottom,#0000,#000 1deg 89deg,#0000 90deg) 50%/20px 100%;mask:conic-gradient(from -45deg at bottom,#0000,#000 1deg 89deg,#0000 90deg) 50%/20px 100%;}
[data-testid="stChatMessage"]:has(.fb-k-spend) .fb-head,[data-testid="stChatMessage"]:has(.fb-k-allowance) .fb-head{padding-bottom:10px;margin-bottom:6px;border-bottom:1.5px dashed var(--rule);}
[data-testid="stChatMessage"]:has(.fb-k-spend) [data-testid="stMarkdownContainer"] p,[data-testid="stChatMessage"]:has(.fb-k-spend) [data-testid="stMarkdownContainer"] li,
[data-testid="stChatMessage"]:has(.fb-k-allowance) [data-testid="stMarkdownContainer"] p{font:400 14px/1.6 var(--f-mono)!important;font-variant-numeric:tabular-nums;}
[data-testid="stChatMessage"]:has(.fb-k-spend) [data-testid="stMarkdownContainer"] > p:first-child{display:none;}
[data-testid="stChatMessage"]:has(.fb-k-spend) [data-testid="stMarkdownContainer"] ul{padding-left:0;margin:4px 0 8px;}
[data-testid="stChatMessage"]:has(.fb-k-spend) [data-testid="stMarkdownContainer"] ul > li{padding:8px 0;border-bottom:1.5px dashed var(--rule);margin:0;}
[data-testid="stChatMessage"]:has(.fb-k-spend) [data-testid="stMarkdownContainer"] ul > li::before{display:none;}
[data-testid="stChatMessage"]:has(.fb-k-spend) [data-testid="stMarkdownContainer"] p:last-child{font-weight:600!important;font-size:15px!important;}
[data-testid="stChatMessage"]:has(.fb-k-spend) [data-testid="stMarkdownContainer"] code,[data-testid="stChatMessage"]:has(.fb-k-allowance) [data-testid="stMarkdownContainer"] code{font-family:var(--f-mono);background:var(--paper);border:1.5px dashed var(--edge);border-radius:6px;padding:1px 6px;color:var(--ink);}
[data-testid="stChatMessage"]:has(.fb-fresh.fb-k-spend) [data-testid="stChatMessageContent"],[data-testid="stChatMessage"]:has(.fb-fresh.fb-k-allowance) [data-testid="stChatMessageContent"]{animation:fb-receipt 600ms var(--ease-out) backwards;}
@keyframes fb-receipt{from{clip-path:inset(0 0 100% 0);transform:translateY(-6px);} to{clip-path:inset(-20px -20px -20px -20px);transform:none;}}
[data-testid="stChatMessageContent"] [data-testid="stMarkdownContainer"] code{font-family:var(--f-mono);font-size:.9em;}
/* sources */
.fb-src{background:var(--sheet);border-radius:var(--r-m);box-shadow:var(--sh-1),inset 0 0 0 1px rgba(201,211,198,.6);padding:16px 18px 6px;margin:0 0 10px;}
.fb-src-r1{display:flex;align-items:flex-start;justify-content:space-between;gap:12px;}
.fb-src-pub{font:600 12px/1.3 var(--f-mono);letter-spacing:.1em;text-transform:uppercase;color:var(--muted);padding-top:6px;}
.fb-src-pg{font:800 32px/1 var(--f-display);font-stretch:75%;font-variation-settings:"wdth" 75,"opsz" 96;color:var(--ink);white-space:nowrap;}
.fb-src-pg small{font:600 14px/1 var(--f-mono);color:var(--mari-deep);margin-right:3px;letter-spacing:0;}
.fb-src-pg.sm{font:600 13px/1.3 var(--f-mono);color:var(--mari-deep);max-width:50%;text-align:right;white-space:normal;}
.fb-src-t{font:600 15px/1.35 var(--f-ui);color:var(--ink);margin:4px 0 8px;}
.fb-src-x{font:400 14px/1.55 var(--f-ui)!important;color:rgba(12,42,33,.8)!important;border-left:2px solid var(--mint);padding-left:12px;margin:0 0 4px!important;}
.fb-open{display:inline-flex;align-items:center;gap:10px;min-height:44px;font:600 14px/1 var(--f-ui);color:var(--ink)!important;text-decoration:none!important;}
.fb-open i{display:grid;place-items:center;width:28px;height:28px;border-radius:50%;background:var(--ink);color:var(--mari);font-style:normal;font-size:14px;transition:transform 200ms var(--ease-out);}
.fb-open:hover i{transform:translate(2px,-2px);}
.fb-open:hover span{text-decoration:underline;text-underline-offset:3px;}
/* thinking */
.fb-bars{display:inline-flex;align-items:center;gap:4px;height:16px;margin-left:4px;}
.fb-bars i{display:block;width:6px;height:16px;border-radius:2px;background:var(--ink);transform-origin:bottom;animation:fb-bar 900ms var(--ease-out) infinite;}
.fb-bars i:nth-child(2){animation-delay:150ms}.fb-bars i:nth-child(3){animation-delay:300ms}
@keyframes fb-bar{0%,100%{transform:scaleY(.35);}50%{transform:scaleY(1);}}
.fb-think-t{font:400 14px/1 var(--f-ui);color:var(--muted);}
/* chat input */
[data-testid="stChatInput"] > div{background:var(--sheet)!important;border-radius:28px!important;min-height:60px;box-shadow:var(--sh-2),inset 0 0 0 1px var(--edge);border:0!important;align-items:center;}
[data-testid="stChatInput"] [data-baseweb="textarea"],[data-testid="stChatInput"] [data-baseweb="base-input"]{background:transparent!important;border:0!important;}
[data-testid="stChatInputTextArea"],[data-testid="stChatInput"] textarea{font:400 16px/1.5 var(--f-ui)!important;color:var(--ink)!important;padding-left:22px!important;background:transparent!important;}
[data-testid="stChatInput"] textarea::placeholder{color:var(--muted)!important;opacity:1;}
[data-testid="stChatInput"]:focus-within > div{box-shadow:0 0 0 3px rgba(245,179,1,.45),var(--sh-2),inset 0 0 0 1.5px var(--ink);}
[data-testid="stChatInputSubmitButton"]{width:44px!important;height:44px!important;min-width:44px;border-radius:50%!important;background:var(--ink)!important;color:var(--mari)!important;margin-right:8px;}
[data-testid="stChatInputSubmitButton"] svg,[data-testid="stChatInputSubmitButton"] span{color:var(--mari)!important;fill:var(--mari)!important;}
[data-testid="stChatInputSubmitButton"]:disabled{background:var(--rule)!important;}
[data-testid="stChatInputSubmitButton"]:disabled svg,[data-testid="stChatInputSubmitButton"]:disabled span{color:var(--paper-2)!important;fill:var(--paper-2)!important;}
.fb-note-slip{position:relative;display:flex;flex-direction:column;gap:12px;background:var(--paper-2);border-radius:var(--r-l);padding:20px 24px;box-shadow:var(--sh-1),var(--hl-in);margin:0 0 16px;}
.fb-note-slip p{margin:0!important;font:400 16px/1.55 var(--f-ui)!important;}
.fb-note-slip.err{background:var(--verm-soft);}
.fb-errcode{font:400 12px/1.5 var(--f-mono);color:var(--verm-deep);background:transparent;word-break:break-word;}

/* ---------- my money ---------- */
.st-key-mm_toolbar{margin-bottom:12px;}
.fb-month{padding:48px 56px 44px;}
.fb-month-grid{display:grid;grid-template-columns:7fr 5fr;gap:40px;}
.fb-month-l .fb-lab{margin-bottom:14px;}
.fb-bignum{font:800 128px/.85 var(--f-display);font-stretch:75%;font-variation-settings:"wdth" 75,"opsz" 96;letter-spacing:-.02em;color:var(--paper);}
.fb-print{animation:fb-print-x 600ms var(--ease-out) both;}
@keyframes fb-print-x{from{clip-path:inset(-10% 100% -10% 0);} to{clip-path:inset(-10% -2% -10% 0);}}
.fb-month-sub{font:400 17px/1.4 var(--f-ui)!important;color:var(--mint-2)!important;margin:14px 0 0!important;}
.fb-month-r{display:flex;flex-direction:column;justify-content:center;gap:24px;padding-left:40px;border-left:1px solid rgba(159,211,185,.25);}
.fb-stat span{display:block;font:500 14px/1.3 var(--f-ui);color:var(--mint);}
.fb-stat b{display:block;font:800 48px/1 var(--f-display);font-stretch:75%;font-variation-settings:"wdth" 75,"opsz" 96;color:var(--paper);margin:6px 0 4px;}
.fb-stat small{display:block;font:400 13px/1.4 var(--f-ui);color:var(--mint-2);}
.fb-meter{position:relative;height:14px;margin-top:64px;}
.fb-meter > div{position:absolute;top:0;bottom:0;left:0;-webkit-mask:repeating-linear-gradient(90deg,#000 0 22px,transparent 22px 32px);mask:repeating-linear-gradient(90deg,#000 0 22px,transparent 22px 32px);border-radius:2px;}
.m-track{background:rgba(159,211,185,.18);}
.m-fill{background:var(--mari);transform-origin:left;animation:fb-grow 900ms var(--ease-out) 150ms both;}
.m-over{background:repeating-linear-gradient(135deg,var(--verm) 0 2px,transparent 2px 5px)!important;-webkit-mask:none!important;mask:none!important;outline:1.5px dashed var(--verm);outline-offset:2px;transform-origin:left;animation:fb-grow 700ms var(--ease-out) 900ms both;}
.m-end{position:absolute;top:-8px;bottom:-8px;width:2px;background:var(--paper);margin-left:-1px;}
.m-stamp{position:absolute!important;right:0;bottom:30px;animation-delay:1000ms!important;}
.fb-meter .fb-stamp{box-shadow:inset 0 0 0 2px var(--ink),inset 0 0 0 3px currentColor;color:#FF6A4D;}
.m-left{position:absolute;bottom:24px;transform:translateX(-50%);font:500 14px/1 var(--f-mono);color:var(--mari);white-space:nowrap;}
.m-labels{position:relative;height:16px;margin-top:10px;font:500 12px/1 var(--f-mono);color:var(--mint);}
.m-labels span{position:absolute;left:0;white-space:nowrap;}
.m-labels span + span{transform:translateX(-100%);}
@keyframes fb-grow{from{transform:scaleX(0);}}
.fb-month.is-empty{display:flex;align-items:center;gap:40px;min-height:280px;}
.fb-month.is-empty .fb-empty-seal{width:180px;flex:none;margin:0;opacity:.3;}
.fb-month.is-empty .fb-empty-seal .fb-seal{color:var(--mint);}
.fb-month.is-empty .fb-d2{margin-top:8px!important;}
.fb-sec{margin-top:48px!important;}
.fb-month{margin-bottom:8px;}
[data-testid="stCheckbox"] label p,[data-testid="stCheckbox"] [data-testid="stMarkdownContainer"]{white-space:normal!important;overflow:visible!important;text-overflow:clip!important;}
.fb-bars-chart{display:flex;flex-direction:column;margin-top:16px;}
.fb-bar-row{display:grid;grid-template-columns:160px 1fr 90px;align-items:center;gap:16px;min-height:52px;border-bottom:1px solid rgba(201,211,198,.6);}
.b-name{font:500 15px/1.3 var(--f-ui);color:var(--ink);}
.b-bar{display:block;height:18px;}
.b-bar i{display:block;height:100%;border-radius:0 4px 4px 0;transform-origin:left;animation:fb-grow 700ms var(--ease-out) var(--d) both;}
.b-bar i.needs,.fb-legend i.needs,.pb-c i.needs{background:repeating-linear-gradient(135deg,var(--ink) 0 1.5px,transparent 1.5px 5px);box-shadow:inset 0 0 0 1.5px var(--ink);}
.b-bar i.wants,.fb-legend i.wants,.pb-c i.wants{background:repeating-linear-gradient(135deg,rgba(12,42,33,.25) 0 1.5px,transparent 1.5px 5px),var(--mari);}
.b-bar i.unclear,.fb-legend i.unclear,.pb-c i.unclear{background:repeating-linear-gradient(135deg,var(--verm) 0 1.5px,transparent 1.5px 5px);box-shadow:inset 0 0 0 1.5px var(--verm);}
.b-amt{font:500 15px/1 var(--f-mono);font-variant-numeric:tabular-nums;text-align:right;color:var(--ink);}
.fb-legend{display:flex;gap:18px;margin-top:14px;font:400 13px/1 var(--f-ui);color:var(--muted);}
.fb-legend span{display:inline-flex;align-items:center;gap:7px;}
.fb-legend i{display:inline-block;width:12px;height:12px;border-radius:2px;}
.fb-notes{display:flex;flex-direction:column;gap:10px;margin:14px 0 8px;}
.fb-note{position:relative;background:var(--paper-2);border-radius:var(--r-m);padding:14px 16px 14px 50px;box-shadow:var(--sh-1),var(--hl-in);font:400 15px/1.55 var(--f-ui);color:var(--ink);}
.fb-note b{font-weight:650;}
.n-ic{position:absolute;left:14px;top:13px;display:grid;place-items:center;width:24px;height:24px;border-radius:50%;font:700 13px/1 var(--f-ui);}
.n-ic.bad{background:var(--verm);color:#fff;}
.n-ic.adv{background:var(--mari);color:var(--ink);}
.n-ic.ok{background:var(--engrave);color:#fff;}
.fb-note.cited{padding-left:58px;}
.fb-note.cited .fb-mark{position:absolute;left:22px;top:12px;}
.fb-note.cited .n-thread{position:absolute;left:10px;top:12px;bottom:12px;width:5px;border-radius:2px;background:var(--thread);-webkit-mask:repeating-linear-gradient(#000 0 10px,transparent 10px 16px);mask:repeating-linear-gradient(#000 0 10px,transparent 10px 16px);}
.fb-h3{font:700 22px/1.2 var(--f-display)!important;font-stretch:88%;font-variation-settings:"wdth" 88,"opsz" 48;margin:28px 0 0!important;color:var(--ink);}
.st-key-hs_form_wrap{background:var(--sheet);border-radius:var(--r-l);box-shadow:var(--sh-1),inset 0 0 0 1px rgba(201,211,198,.6);padding:24px!important;}
.st-key-hs_form_wrap [data-testid="stFormSubmitButton"] button{width:100%;min-height:52px;}
.fb-score{display:grid;grid-template-columns:auto 1fr;gap:32px;align-items:center;}
.fb-score.is-wait{grid-template-columns:auto 1fr;}
.fb-score-dial{position:relative;}
.fb-gauge{position:relative;width:320px;max-width:100%;aspect-ratio:1;}
.fb-gauge svg{position:relative;width:100%;height:100%;display:block;}
.g-wm{inset:40px;width:auto;color:var(--engrave);opacity:.07;}
.g-centre{position:absolute;inset:0;display:grid;place-content:center;text-align:center;}
.g-num{font:800 96px/.9 var(--f-display);font-stretch:75%;font-variation-settings:"wdth" 75,"opsz" 96;color:var(--ink);}
.g-num.g-q{color:var(--muted);}
.g-of{font:600 12px/1.2 var(--f-mono);letter-spacing:.12em;color:var(--muted);margin-top:6px;}
.fb-count{--n:var(--to);counter-reset:n var(--n);}
.fb-count::after{content:counter(n);}
.is-anim .fb-count{animation:fb-count 1200ms var(--ease-out) both;}
@keyframes fb-count{from{--n:0;} to{--n:var(--to);}}
.is-anim .g-grow{animation:g-grow 1200ms var(--ease-out) both;}
@keyframes g-grow{from{stroke-dasharray:0 100;}}
.fb-band-stamp{position:absolute;left:50%;bottom:22px;transform:translateX(-50%);}
.fb-score .fb-band-stamp .fb-stamp.is-new{animation-delay:1200ms;}
.fb-score-hint{font:400 15px/1.5 var(--f-ui)!important;color:var(--muted)!important;max-width:24ch;margin:0!important;}
.fb-meters{display:flex;flex-direction:column;gap:20px;}
.fb-tm{display:flex;flex-direction:column;gap:8px;}
.tm-l{font:500 13px/1 var(--f-mono);color:var(--muted);}
.tm-l b{color:var(--ink);font-weight:600;}
.tm-bar{position:relative;display:block;max-width:100%;height:16px;background:repeating-linear-gradient(90deg,var(--rule) 0 3px,transparent 3px 6px);}
.tm-bar i{position:absolute;left:0;top:0;bottom:0;max-width:100%;background:repeating-linear-gradient(90deg,var(--ink) 0 3px,transparent 3px 6px);transform-origin:left;}
.is-anim .tm-bar i{animation:fb-grow 1000ms var(--ease-out) 300ms both;}
.st-key-add_wrap{background:var(--sheet);border-radius:var(--r-pill);box-shadow:var(--sh-1),inset 0 0 0 1px var(--edge);padding:6px 6px 6px 10px!important;}
.st-key-add_wrap [data-baseweb="input"]{box-shadow:none!important;min-height:44px!important;background:transparent!important;}
.st-key-add_wrap [data-baseweb],.st-key-add_wrap [data-testid="stNumberInputContainer"]{border:0!important;background:transparent!important;}
.st-key-add_wrap [data-testid="stColumn"]:nth-child(2){border-left:1.5px dashed var(--rule);padding-left:8px;}
.st-key-add_wrap input{font-size:16px!important;}
.st-key-add_wrap [data-testid="stWidgetLabel"]{display:none;}
.st-key-add_wrap [data-testid="stFormSubmitButton"] button{background:var(--ink)!important;color:var(--paper)!important;width:100%;box-shadow:none!important;}
.fb-passbook{margin-top:18px;background:var(--paper-2);border-radius:var(--r-l);box-shadow:var(--sh-1),var(--hl-in);padding:6px 24px 10px;background-image:repeating-linear-gradient(to bottom,transparent 0 47px,rgba(12,42,33,.07) 47px 48px);background-position:0 6px;}
.pb-row{display:grid;grid-template-columns:90px 1fr 200px 110px;align-items:center;height:48px;gap:12px;}
.pb-h span{font:600 12px/1 var(--f-mono);letter-spacing:.12em;text-transform:uppercase;color:var(--muted);}
.pb-d{font:500 13px/1 var(--f-mono);color:var(--muted);}
.pb-i{font:500 15px/1.2 var(--f-ui);color:var(--ink);display:flex;align-items:center;gap:8px;}
.pb-q{display:inline-grid;place-items:center;width:18px;height:18px;border-radius:50%;background:var(--verm);color:#fff;font:700 11px/1 var(--f-ui);}
.pb-c{display:flex;align-items:center;gap:8px;font:400 13px/1.2 var(--f-ui);color:var(--muted);}
.pb-c i{display:inline-block;width:10px;height:10px;border-radius:2px;flex:none;}
.pb-a{font:500 15px/1 var(--f-mono);font-variant-numeric:tabular-nums;text-align:right;color:var(--ink);}

/* ---------- gullak ---------- */
.fb-pot-stage{position:relative;display:flex;flex-direction:column;align-items:center;padding:0 0 8px;}
.fb-pot-glow{position:absolute;top:58px;width:420px;max-width:110%;aspect-ratio:1;border-radius:50%;background:radial-gradient(closest-side,rgba(245,179,1,.28),transparent);pointer-events:none;}
.fb-wm-pot{top:48px;width:440px;max-width:110%;color:var(--engrave);opacity:.08;}
.fb-deva{position:relative;z-index:1;font:400 22px/1.5 "Rozha One",var(--f-display);color:var(--muted);margin:0 0 22px;}
.fb-gullak{position:relative;width:340px;max-width:100%;overflow:visible;}
.fb-gullak .g-coins{transform:translateY(var(--to));animation:g-fill 1200ms var(--ease-out) both;}
.fb-gullak.has-drop .g-coins{animation-delay:480ms;}
@keyframes g-fill{from{transform:translateY(var(--from));}}
.fb-gullak .g-drop{opacity:0;}
.fb-gullak.has-drop .g-drop{animation:g-drop 520ms var(--ease-in) both;}
@keyframes g-drop{0%{opacity:1;transform:translateY(-70px);}90%{opacity:1;}100%{opacity:0;transform:translateY(8px);}}
.fb-gullak.has-drop .g-pot{transform-origin:120px 238px;animation:g-squash 180ms ease-out 500ms both;}
@keyframes g-squash{50%{transform:scale(1.02,.97);}}
.fb-pot-cap{position:relative;display:flex;align-items:baseline;gap:14px;margin-top:6px;}
.fb-pot-cap .fb-mono{font:500 15px/1 var(--f-mono);color:var(--ink);}
.fb-pot-cap b{font:700 28px/1 var(--f-display);font-stretch:88%;color:var(--ink);}
.fb-plan{display:flex;flex-direction:column;gap:18px;}
.fb-plan .fb-d1{overflow-wrap:anywhere;}
.fb-perday{display:flex;align-items:baseline;gap:14px;flex-wrap:wrap;}
.fb-perday span{font:400 20px/1 var(--f-ui);color:var(--muted);}
.fb-perday b{font:800 128px/.85 var(--f-display);font-stretch:75%;font-variation-settings:"wdth" 75,"opsz" 96;letter-spacing:-.02em;color:var(--ink);}
.fb-pills{display:flex;gap:10px;flex-wrap:wrap;}
.fb-pills span{display:inline-flex;align-items:center;height:36px;padding:0 14px;border-radius:var(--r-pill);background:var(--paper-2);box-shadow:var(--sh-1),inset 0 0 0 1px var(--rule);font:500 14px/1 var(--f-mono);color:var(--ink);}
.fb-plan-s{font:400 16px/1.6 var(--f-ui)!important;color:var(--ink)!important;margin:0!important;max-width:52ch;}
.st-key-goal_sheet{background:var(--sheet);border-radius:var(--r-l);box-shadow:var(--sh-1),inset 0 0 0 1px rgba(201,211,198,.6);padding:22px 24px 10px!important;margin-top:28px;}

/* ---------- quiz ---------- */
.fb-quiz-q{padding:44px 44px 48px;}
.fb-quiz-q .fb-lab{margin-bottom:18px;}
.fb-quiz-q .fb-d2{font-size:36px!important;max-width:24ch;}
[class*="st-key-quiz_"] [role="radiogroup"]{display:grid!important;grid-template-columns:1fr 1fr;gap:14px;counter-reset:opt;margin-top:20px;width:100%;}
[class*="st-key-quiz_"] [data-testid="stRadio"]{width:100%;}
[class*="st-key-quiz_"] [role="radiogroup"] > div{counter-increment:opt;margin:0!important;display:flex;}
[class*="st-key-quiz_"] [data-testid="stRadioOption"]{position:relative;display:flex;align-items:center;width:100%;min-height:72px;padding:18px 20px 18px 66px!important;margin:0!important;background:var(--sheet);border-radius:var(--r-m);box-shadow:var(--sh-1),inset 0 0 0 1px rgba(201,211,198,.7);cursor:pointer;transition:transform 200ms var(--ease-out),box-shadow 200ms var(--ease-out),opacity 300ms,background-color 300ms;}
[class*="st-key-quiz_"] [data-testid="stRadioOption"]::before{content:counter(opt,upper-alpha);position:absolute;left:18px;top:50%;margin-top:-16px;display:grid;place-items:center;width:32px;height:32px;border-radius:50%;background:var(--paper);box-shadow:inset 0 0 0 1px var(--rule);font:600 14px/1 var(--f-mono);color:var(--ink);transition:background-color 300ms,color 300ms;}
[class*="st-key-quiz_"] [data-testid="stRadioOption"]:hover{transform:translateY(-2px);box-shadow:var(--sh-2),inset 0 0 0 1.5px var(--ink);}
[class*="st-key-quiz_"] [data-testid="stRadioOption"] > div > div:first-child:not([data-testid]){display:none!important;}
[class*="st-key-quiz_"] [data-testid="stRadioOption"] p{font:500 16px/1.4 var(--f-ui)!important;color:var(--ink)!important;margin:0!important;}
[class*="st-key-quiz_"] [data-testid="stRadioOption"]:focus-within{box-shadow:0 0 0 3px var(--paper),0 0 0 5px var(--mari),var(--sh-1);}
.fb-result{display:flex;flex-direction:column;gap:16px;background:var(--paper-2);border-radius:var(--r-l);box-shadow:var(--sh-2),var(--hl-in);padding:24px 28px;margin-top:20px;}
.fb-result p{margin:0!important;font:400 16px/1.65 var(--f-ui)!important;max-width:64ch;}
.fb-quiz-side{display:flex;flex-direction:column;gap:14px;padding:24px 0 0 8px;}
.fb-quiz-side p{font:400 15px/1.55 var(--f-ui)!important;color:var(--muted)!important;max-width:28ch;margin:0!important;}

/* ---------- how it works tab ---------- */
.fb-how-panel{padding:40px 36px;display:flex;flex-direction:column;gap:28px;}
.hp-n b{display:block;font:800 96px/.9 var(--f-display);font-stretch:75%;font-variation-settings:"wdth" 75,"opsz" 96;color:var(--paper);}
.hp-n.sm b{font:700 28px/1.1 var(--f-display);font-stretch:88%;}
.hp-n span{display:block;font:400 15px/1.4 var(--f-ui);color:var(--mint-2);margin-top:6px;}
.st-key-how_left{position:sticky;top:84px;}
.fb-pipe{position:relative;padding-left:0;}
.pl-list{position:relative;}
.pl-thread{position:absolute;left:10px;top:14px;bottom:-6px;width:8px;border-radius:2px;background:var(--thread);background-size:100% 160%;-webkit-mask:repeating-linear-gradient(#000 0 16px,transparent 16px 26px);mask:repeating-linear-gradient(#000 0 16px,transparent 16px 26px);transform-origin:top;}
[data-testid="stTabPanel"]:not([data-st-inactive]) .pl-thread{animation:fb-thread 1400ms var(--ease-out) 200ms both;}
.fb-pipe ol{list-style:none!important;margin:0!important;padding:0!important;display:flex;flex-direction:column;gap:26px;}
.pl-node{position:relative;display:grid;grid-template-columns:28px 1fr;gap:20px;margin:0!important;padding:0!important;}
.pl-node::before{display:none;}
.pl-node .fb-mark{background:var(--paper);border-radius:50%;box-shadow:0 0 0 5px var(--paper);}
[data-testid="stTabPanel"]:not([data-st-inactive]) .pl-node,[data-testid="stTabPanel"]:not([data-st-inactive]) .pl-forkwrap{animation:fb-pop-node 420ms var(--ease-stamp) both;animation-delay:calc(260ms + var(--k) * 160ms);}
@keyframes fb-pop-node{from{opacity:0;transform:translateY(8px) scale(.97);}}
.pl-node b{display:block;font:700 28px/1.12 var(--f-display);font-stretch:88%;font-variation-settings:"wdth" 88,"opsz" 48;color:var(--ink);}
.pl-node p{font:400 15px/1.55 var(--f-ui)!important;color:var(--muted)!important;margin:4px 0 0!important;max-width:58ch;}
.pl-node code,.fb-pipe code{font:500 13px/1.4 var(--f-mono);background:var(--sheet);border:1px solid var(--rule);border-radius:6px;padding:1px 6px;color:var(--ink);}
.pl-forkwrap{position:relative;margin:6px 0 0;width:min(620px,100%);}
.pl-fork{display:block;width:100%;height:70px;}
.pl-outs{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin:4px 0 0;width:100%;}
.pl-out{background:var(--paper-2);border-radius:var(--r-m);box-shadow:var(--sh-1),var(--hl-in);padding:16px 18px;display:flex;flex-direction:column;gap:10px;}
.pl-out b{font:600 16px/1.3 var(--f-ui);color:var(--engrave);}
.pl-out p{font:400 14px/1.5 var(--f-ui)!important;color:var(--muted)!important;margin:0!important;}
.pl-out.ok{flex-direction:column;}
.fb-guides{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-top:18px;}
.fb-guide{position:relative;display:flex;flex-direction:column;gap:8px;background:var(--sheet);border-radius:var(--r-m);box-shadow:var(--sh-1),inset 0 0 0 1px rgba(201,211,198,.6);padding:26px 22px 10px;text-decoration:none!important;overflow:hidden;transition:transform 220ms var(--ease-out),box-shadow 220ms var(--ease-out);}
.fb-guide:hover{transform:translateY(-3px);box-shadow:var(--sh-2),inset 0 0 0 1.5px var(--ink);}
.fb-guide .g-band{position:absolute;left:0;right:0;top:0;height:10px;background:repeating-linear-gradient(var(--ang),var(--ink) 0 1.5px,transparent 1.5px 5px);opacity:.8;}
.fb-guide .fb-lab{color:var(--muted);}
.fb-guide .g-t{font:600 17px/1.35 var(--f-ui);color:var(--ink);}
.fb-guide .g-n{font:400 14px/1 var(--f-ui);color:var(--muted);display:flex;align-items:baseline;gap:6px;margin-top:6px;}
.fb-guide .g-n b{font:800 40px/1 var(--f-display);font-stretch:75%;font-variation-settings:"wdth" 75,"opsz" 96;color:var(--ink);}
.fb-guide .fb-open{margin-top:auto;}

.fb-lab.dark{color:var(--muted);margin-bottom:12px;}
.fb-quiz-side{display:flex;flex-direction:column;gap:14px;padding:0;}
.qs-card{background:var(--paper-2);border-radius:var(--r-l);box-shadow:var(--sh-1),var(--hl-in);padding:20px 22px;}
.qs-card .fb-tickets{flex-direction:column;align-items:flex-start;margin:0;}
.qs-date{display:block;font:800 56px/.9 var(--f-display);font-stretch:75%;font-variation-settings:"wdth" 75,"opsz" 96;color:var(--ink);margin:2px 0 8px;}
.qs-p{font:400 14px/1.5 var(--f-ui)!important;color:var(--muted)!important;margin:0!important;}
.qs-note{display:flex;gap:12px;align-items:flex-start;padding:6px 4px 0;}
.qs-note p{font:400 14px/1.5 var(--f-ui)!important;color:var(--muted)!important;margin:0!important;}
.fb-ms{margin-top:44px;}
.ms-h{margin:0 0 18px!important;}
.ms-row{position:relative;display:grid;grid-template-columns:repeat(4,1fr);gap:16px;}
.ms-line{position:absolute;left:9px;right:calc(25% - 9px);top:8px;height:8px;}
.ms-line .fb-thread{width:100%;opacity:.45;}
.ms-line i{position:absolute;left:0;top:0;height:8px;max-width:100%;background:var(--mari);border-radius:2px;-webkit-mask:repeating-linear-gradient(90deg,#000 0 22px,transparent 22px 32px);mask:repeating-linear-gradient(90deg,#000 0 22px,transparent 22px 32px);}
.ms-cell{position:relative;display:flex;flex-direction:column;gap:4px;}
.ms-dot{width:24px;height:24px;border-radius:50%;background:var(--paper);box-shadow:inset 0 0 0 2px var(--edge),0 0 0 5px var(--paper);margin-bottom:10px;}
.ms-cell.done .ms-dot{background:var(--mari);box-shadow:inset 0 0 0 2px #9A6E00,0 0 0 5px var(--paper);}
.ms-cell b{font:700 28px/1 var(--f-display);font-stretch:88%;font-variation-settings:"wdth" 88,"opsz" 48;color:var(--ink);}
.ms-amt{font:500 15px/1.3 var(--f-mono);color:var(--ink);font-variant-numeric:tabular-nums;}
.ms-when{font:500 13px/1.3 var(--f-mono);color:var(--muted);}
.ms-cell.done .ms-when{color:var(--mari-deep);font-weight:600;}

/* ---------- reduced motion ---------- */
@media (prefers-reduced-motion: reduce){
  *,*::before,*::after{animation-duration:1ms!important;animation-iteration-count:1!important;animation-delay:0ms!important;transition-duration:1ms!important;scroll-behavior:auto!important;}
  .fb-demo-think{display:none;}
  .fb-band-track{animation:none!important;}
}

/* ---------- tablet ---------- */
@media (max-width:1100px){
  .fb-h1{font-size:84px!important;}
  .fb-bignum,.fb-perday b{font-size:104px;}
}
/* ---------- phone ---------- */
@media (max-width:640px){
  [data-testid="stMainBlockContainer"]{padding:8px 16px 120px;}
  .fb-bar{height:56px;}
  .fb-brand .fb-mark{width:28px;height:28px;}
  .fb-word{font-size:20px;}
  .fb-allow{height:34px;padding:0 12px;}
  .fb-allow-l,.fb-allow-m{display:none;}
  [data-testid="stTabs"] [role="tablist"]{margin:6px 0 24px;width:100%;justify-content:space-between;top:8px;}
  [data-testid="stTab"]{padding:0 9px;font-size:13px;height:42px;flex:1 1 auto;justify-content:center;}
  .fb-h1{font-size:54px!important;line-height:.94!important;}
  .fb-d1{font-size:40px!important;line-height:1.02!important;}
  .fb-d2{font-size:30px!important;line-height:1.1!important;}
  .fb-cell h3{font-size:24px!important;}
  .fb-lead{font-size:17px!important;margin-top:18px!important;}
  .st-key-hero{min-height:0;padding:32px 20px 56px!important;border-radius:24px;}
  .st-key-hero::before{border-radius:12px;}
  .fb-hero-seal{width:280px;right:-80px;top:-60px;opacity:.35;}
  .st-key-start_chatting{margin-top:28px;}
  .st-key-start_chatting button,.st-key-start_chatting_2 button{width:100%;justify-content:space-between;}
  .fb-dk{display:none!important;} .fb-ph{display:block;}
  .st-key-hero [data-testid="stColumn"]:nth-child(2){display:none;}
  .fb-demo.fb-ph{width:auto;margin:-36px 6px 0;transform:none;z-index:3;}
  .st-key-cover > [data-testid="stElementContainer"]:has(.fb-demo.fb-ph){position:relative;z-index:3;}
  .fb-trust{margin-top:48px;}
  .fb-docs{grid-template-columns:1fr 1fr;gap:10px;}
  .fb-doc{padding:12px 14px;}
  .fb-bento{display:flex;flex-direction:column;margin-top:72px;}
  .fb-cell{min-height:260px;padding:24px;}
  .c-save{flex-direction:column;}
  .c-save .c-pot{align-self:flex-end;width:180px;margin:-110px -6px -10px 0;}
  .c-save .fb-gullak{width:180px;}
  .c-save .c-num span{font-size:76px;}
  .fb-how{margin-top:72px;}
  .fb-how-row{grid-template-columns:1fr;gap:28px;padding-left:44px;}
  .fb-how-line{left:16px;right:auto;top:8px;bottom:120px;width:8px;height:auto;}
  .fb-how-line .fb-thread{width:8px;height:100%;background:var(--thread);-webkit-mask:repeating-linear-gradient(#000 0 16px,transparent 16px 26px);mask:repeating-linear-gradient(#000 0 16px,transparent 16px 26px);}
  .fb-node .fb-mark{position:absolute;left:-44px;top:-4px;}
  .fb-outs{grid-template-columns:60px 1fr;}
  .fb-fork{width:60px;}
  .st-key-cta2{margin-top:72px;padding:40px 22px!important;border-radius:24px;}
  /* chat */
  [data-testid="stLayoutWrapper"]:has(> .st-key-fb_box){height:auto!important;max-height:none!important;}
  .st-key-fb_box{height:auto!important;max-height:none!important;overflow:visible!important;-webkit-mask-image:none;mask-image:none;padding:4px 0 8px!important;}
  [data-testid="stChatMessage"]:has(.fb-u) [data-testid="stChatMessageContent"]{max-width:86%;}
  [data-testid="stChatMessage"]:not(:has(.fb-u)) [data-testid="stChatMessageContent"]{padding:16px 16px 8px 16px;}
  [data-testid="stChatMessage"]:has(.fb-k-answered) [data-testid="stChatMessageContent"]{padding-left:36px;}
  [data-testid="stChatMessage"]:has(.fb-k-answered) [data-testid="stChatMessageContent"]::before{left:14px;width:7px;}
  [data-testid="stChatMessage"]:has(.fb-k-error) [data-testid="stChatMessageContent"]{padding-left:34px;}
  [data-testid="stChatMessage"]:has(.fb-k-error) [data-testid="stChatMessageContent"]::before{left:16px;}
  .fb-head{flex-wrap:wrap;row-gap:8px;}
  .fb-empty{padding:16px 0 12px;}
  .fb-empty-seal{width:120px;}
  .st-key-fb_chips > div{flex:1 1 calc(50% - 10px);}
  .st-key-fb_chips button{width:100%;padding:8px 12px;height:auto;min-height:48px;}
  .st-key-fb_chips button p{white-space:normal;font-size:14px;}
  .st-key-fb_under{flex-direction:column;align-items:flex-start;gap:0;}
  .fb-ticket span{max-width:150px;overflow:hidden;text-overflow:ellipsis;}
  /* my money */
  .fb-month{padding:30px 22px 28px;}
  .fb-month-grid{grid-template-columns:1fr;gap:20px;}
  .fb-bignum,.fb-perday b{font-size:76px;line-height:.88;}
  .fb-month-r{flex-direction:row;padding:20px 0 0;border-left:0;border-top:1px solid rgba(159,211,185,.25);gap:16px;}
  .fb-month-r .fb-stat{flex:1;}
  .fb-stat b{font-size:36px;}
  .fb-meter{margin-top:56px;}
  .fb-month.is-empty{flex-direction:column;align-items:flex-start;gap:16px;min-height:0;}
  .fb-month.is-empty .fb-empty-seal{width:120px;position:absolute;right:-20px;top:-20px;}
  .fb-bar-row{grid-template-columns:1fr auto;grid-template-rows:auto 10px;row-gap:6px;padding:10px 0;min-height:0;}
  .b-bar{grid-column:1 / -1;grid-row:2;height:10px;}
  .fb-score,.fb-score.is-wait{grid-template-columns:1fr;justify-items:center;gap:20px;}
  .fb-gauge{width:260px;}
  .g-num{font-size:72px;}
  .fb-meters{width:100%;}
  .tm-bar{width:100%!important;}
  .tm-bar i{max-width:none;}
  .st-key-add_wrap{border-radius:var(--r-l);padding:10px!important;}
  .fb-passbook{padding:4px 16px;background-image:none;}
  .pb-h{display:none!important;}
  .pb-row{grid-template-columns:1fr auto;grid-template-areas:"i a" "d c";height:auto;padding:12px 0;row-gap:4px;border-bottom:1px solid rgba(201,211,198,.7);}
  .pb-row:last-child{border-bottom:0;}
  .pb-i{grid-area:i;} .pb-a{grid-area:a;} .pb-d{grid-area:d;} .pb-c{grid-area:c;justify-content:flex-end;}
  /* gullak */
  .fb-gullak{width:220px;}
  .fb-pot-glow{width:300px;}
  .fb-wm-pot{width:300px;}
  .fb-perday span{font-size:17px;}
  /* quiz */
  .fb-quiz-q{padding:30px 22px 32px;border-radius:24px;}
  .fb-quiz-q .fb-d2{font-size:28px!important;}
  [class*="st-key-quiz_"] [role="radiogroup"]{grid-template-columns:1fr;}
  .fb-quiz-side{padding:8px 0 0;}
  .ms-row{grid-template-columns:1fr 1fr;row-gap:22px;}
  .ms-line{display:none;}
  /* how */
  .fb-how-panel{flex-direction:row;padding:28px 20px;gap:12px;justify-content:space-between;}
  .hp-n b{font-size:52px;}
  .hp-n.sm b{font-size:17px;}
  .hp-n span{font-size:12px;}
  .st-key-how_left{position:static;}
  .pl-node b{font-size:22px;}
  .pl-fork{display:none;}
  .pl-forkwrap{padding-left:40px;margin-top:0;}
  .pl-forkwrap::before{content:"";position:absolute;left:10px;top:0;height:28px;width:8px;background:var(--thread);-webkit-mask:repeating-linear-gradient(#000 0 16px,transparent 16px 26px);mask:repeating-linear-gradient(#000 0 16px,transparent 16px 26px);}
  .pl-outs{grid-template-columns:1fr;margin-top:18px;}
  .st-key-mm_toolbar [data-testid="stHorizontalBlock"]{flex-wrap:wrap!important;gap:10px!important;}
  .st-key-mm_toolbar [data-testid="stColumn"]{min-width:0!important;flex:1 1 40%!important;width:auto!important;}
  .st-key-mm_toolbar [data-testid="stColumn"]:first-child{flex-basis:100%!important;}
  .fb-guides{grid-template-columns:1fr;}
  .fb-ink::after,.st-key-hero::after,.st-key-cta2::after{left:18px;right:18px;top:16px;}
}
@media (max-width:370px){ [data-testid="stTab"]{padding:0 7px;font-size:12.5px;} }
"""

CSS = (CSS.replace("__SEAL__", SEAL_URI).replace("__WAVE__", _WAVE).replace("__GRAIN__", _GRAIN)
       .replace("__SPECKLE__", _SPECKLE))
STYLE = "<style>" + CSS + "</style>"
