"""streamlit run app.py — ask a question, ask it again, watch the cache kick in."""
import html

import streamlit as st

import lab

MODE_LABELS = ["No caching", "Prompt caching", "Caching + timestamp bug"]
MODE_KEYS = {"No caching": "no_cache", "Prompt caching": "cache", "Caching + timestamp bug": "broken"}

STRIP_CAPTION = {
    "no_cache": "Everything is billed at full price, every call.",
    "cache": "Everything up to the marker is reused for 5 minutes at 10% of the price.",
    "broken": "The first line changes every call, so the prefix never matches. The cache is rewritten every time.",
}

INK = "#1C1B19"
PAPER = "#F5F1E8"
CARD = "#FBF8F2"
HAIRLINE = "#D9D2C3"
READ_COLOR = "#1F5C4A"
WRITE_COLOR = "#C0532F"
FULL_COLOR = "#6B665C"

st.set_page_config(page_title="Cache Lab", page_icon="⚡", layout="wide")

TOKENS_DISPLAY = "10,894"

# ---------------------------------------------------------------- styling --
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500;600&display=swap');

#MainMenu, footer, [data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"] {
    visibility: hidden;
    height: 0;
}
.block-container {
    max-width: 1150px;
    padding-top: 2.5rem;
    padding-bottom: 4rem;
}
html, body, [data-testid="stAppViewContainer"] {
    background-color: #F5F1E8;
    color: #1C1B19;
    font-family: 'Inter', sans-serif;
}

.cl-mono { font-family: 'JetBrains Mono', monospace; }
.cl-label {
    font-family: 'JetBrains Mono', monospace;
    font-size: 12px;
    letter-spacing: 0.18em;
    text-transform: uppercase;
    color: #6B665C;
    margin-bottom: 0.4rem;
}
.cl-title {
    font-family: 'Instrument Serif', serif;
    font-size: 64px;
    font-weight: 400;
    line-height: 1.05;
    margin: 0 0 0.6rem 0;
    color: #1C1B19;
}
.cl-subtitle {
    font-family: 'Instrument Serif', serif;
    font-style: italic;
    font-size: 21px;
    color: #44403A;
    max-width: 760px;
    line-height: 1.4;
    margin-bottom: 2.2rem;
}
/* buttons -> ink pills */
.stButton > button, .stLinkButton > a {
    border-radius: 999px !important;
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 12px !important;
    letter-spacing: 0.12em !important;
    text-transform: uppercase !important;
    padding: 0.55rem 1.3rem !important;
}
.stButton > button[kind="primary"] {
    background-color: #1C1B19 !important;
    color: #F5F1E8 !important;
    border: 1px solid #1C1B19 !important;
}
.stButton > button[kind="primary"]:hover { background-color: #33312C !important; color: #F5F1E8 !important; }
.stButton > button[kind="secondary"] {
    background-color: transparent !important;
    color: #1C1B19 !important;
    border: 1px solid #D9D2C3 !important;
}
.stButton > button[kind="secondary"]:hover { border-color: #1C1B19 !important; }

[data-testid="stSegmentedControl"] label, [data-testid="stSegmentedControl"] p {
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 11.5px !important;
    letter-spacing: 0.08em !important;
    text-transform: uppercase !important;
}

[data-testid="stSelectbox"] div[data-baseweb="select"] > div {
    border-radius: 10px;
    border: 1px solid #D9D2C3;
    background-color: #FBF8F2;
}

/* cards */
.cl-card {
    background-color: #FBF8F2;
    border: 1px solid #D9D2C3;
    border-radius: 14px;
    padding: 1.4rem 1.6rem;
}
.cl-verdict {
    font-family: 'Instrument Serif', serif;
    font-size: 38px;
    margin: 0 0 1rem 0;
}
.cl-stat-row { display: flex; gap: 14px; margin-bottom: 1.2rem; flex-wrap: wrap; }
.cl-stat {
    flex: 1 1 150px;
    background-color: #F5F1E8;
    border: 1px solid #D9D2C3;
    border-radius: 12px;
    padding: 0.8rem 1rem;
}
.cl-stat-label {
    font-family: 'JetBrains Mono', monospace;
    font-size: 10.5px;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: #6B665C;
    margin-bottom: 0.3rem;
}
.cl-stat-value {
    font-family: 'JetBrains Mono', monospace;
    font-size: 22px;
    color: #1C1B19;
}
.cl-bar {
    display: flex;
    height: 14px;
    border-radius: 7px;
    overflow: hidden;
    border: 1px solid #D9D2C3;
    margin-bottom: 0.5rem;
}
.cl-legend { display: flex; gap: 18px; font-family: 'JetBrains Mono', monospace; font-size: 11px; color: #6B665C; margin-bottom: 1.2rem;}
.cl-dot { display:inline-block; width:8px; height:8px; border-radius:50%; margin-right:6px; }
.cl-answer-card {
    background-color: #F5F1E8;
    border: 1px solid #D9D2C3;
    border-radius: 12px;
    padding: 1rem 1.2rem;
    font-family: 'Inter', sans-serif;
    font-size: 14.5px;
    white-space: pre-wrap;
}
.cl-answer-verdict { font-family: 'JetBrains Mono', monospace; font-size: 12px; margin-top: 0.7rem; letter-spacing: 0.03em; }

.cl-error-card {
    background-color: #FBF8F2;
    border: 1px solid #C0532F;
    border-radius: 14px;
    padding: 1.2rem 1.4rem;
    color: #C0532F;
    font-family: 'JetBrains Mono', monospace;
    font-size: 13px;
}

/* ledger */
table.cl-ledger { width: 100%; border-collapse: collapse; font-family: 'JetBrains Mono', monospace; font-size: 12px; }
table.cl-ledger th {
    text-align: left; font-size: 10.5px; letter-spacing: 0.08em; text-transform: uppercase;
    color: #6B665C; border-bottom: 1px solid #D9D2C3; padding: 6px 10px;
}
table.cl-ledger td { padding: 7px 10px; border-bottom: 1px solid #ECE6D9; color: #1C1B19; }
table.cl-ledger tr:last-child td { border-bottom: none; }
.cl-pill {
    display: inline-block; padding: 2px 9px; border-radius: 999px; font-size: 10px;
    letter-spacing: 0.06em; text-transform: uppercase; color: #FBF8F2;
}
.cl-pill-read { background-color: #1F5C4A; }
.cl-pill-write { background-color: #C0532F; }
.cl-pill-full { background-color: #6B665C; }

.cl-summary {
    font-family: 'JetBrains Mono', monospace;
    font-size: 12.5px;
    color: #44403A;
    margin-top: 0.8rem;
}
.cl-footer {
    font-family: 'JetBrains Mono', monospace;
    font-size: 11px;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: #9B9586;
    text-align: center;
    margin-top: 3rem;
    padding-top: 1.4rem;
    border-top: 1px solid #D9D2C3;
}
</style>
""", unsafe_allow_html=True)

# ------------------------------------------------------------------ state --
st.session_state.setdefault("log", [])
st.session_state.setdefault("last", None)
st.session_state.setdefault("error", None)

# ----------------------------------------------------------------- header --
st.markdown(f"""
<div class="cl-label">BUILD 06 &middot; PROMPT CACHING</div>
<h1 class="cl-title">Cache Lab</h1>
<p class="cl-subtitle">The same {TOKENS_DISPLAY}-token handbook rides along with every question.
Pay for it every time, or pay once.</p>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------- controls --
qs = lab.questions()

mode_label = st.segmented_control("Mode", MODE_LABELS, default="Prompt caching",
                                   label_visibility="collapsed", key="mode_picker")
if mode_label is None:
    mode_label = "Prompt caching"
mode = MODE_KEYS[mode_label]

c1, c2, c3 = st.columns([3, 1.1, 0.9], vertical_alignment="center")
with c1:
    pick = st.selectbox("Question", range(len(qs)), format_func=lambda i: qs[i]["q"],
                         label_visibility="collapsed")
with c2:
    st.markdown(f'<div class="cl-mono" style="padding-top:8px;color:#6B665C;font-size:13px;">'
                f'ANSWER&nbsp;&nbsp;<b style="color:#1C1B19;">{html.escape(str(qs[pick]["answer"]))}</b></div>',
                unsafe_allow_html=True)
with c3:
    ask_clicked = st.button("Ask", type="primary", width="stretch")

# ----------------------------------------------------------- anatomy strip --
MARKER_COLOR = "#C9A227"
STRIP_BG = {
    "no_cache": {"instructions": FULL_COLOR, "handbook": FULL_COLOR, "question": FULL_COLOR},
    "cache": {"instructions": READ_COLOR, "handbook": READ_COLOR, "question": FULL_COLOR},
    "broken": {"instructions": WRITE_COLOR, "handbook": WRITE_COLOR, "question": FULL_COLOR},
}[mode]
STRIP_SUB = {"no_cache": "billed every call", "cache": "read at 10%", "broken": "rewritten every call"}[mode]


def _strip_block(bg, grow, label, sub, min_width=92):
    return ('<div style="flex-grow:' + str(grow) + ';flex-basis:0;min-width:' + str(min_width) + 'px;min-height:64px;'
            'border-radius:12px;padding:14px;background-color:' + bg + ';color:#F5F1E8;'
            "display:flex;flex-direction:column;justify-content:center;gap:3px;box-sizing:border-box;\">"
            '<div style="font-family:Inter,sans-serif;font-weight:600;font-size:14px;line-height:1.3;'
            "overflow:hidden;text-overflow:ellipsis;white-space:nowrap;\">" + label + '</div>'
            "<div style=\"font-family:'JetBrains Mono',monospace;font-size:12px;line-height:1.3;opacity:0.85;"
            'letter-spacing:0.02em;">' + sub + '</div></div>')


blocks = []
if mode == "broken":
    blocks.append(_strip_block(WRITE_COLOR, 10, "10:31:05", "changes every call"))
blocks.append(_strip_block(STRIP_BG["instructions"], 9, "Instructions", STRIP_SUB, min_width=110))
blocks.append(_strip_block(STRIP_BG["handbook"], 65, "Handbook &middot; " + TOKENS_DISPLAY + " tokens", STRIP_SUB))
if mode != "no_cache":
    blocks.append('<div style="flex:0 0 28px;min-height:64px;display:flex;flex-direction:column;'
                   'align-items:center;justify-content:center;gap:6px;">'
                   "<div style=\"font-family:'JetBrains Mono',monospace;font-size:8.5px;color:" + MARKER_COLOR + ';'
                   'letter-spacing:0.03em;text-transform:uppercase;text-align:center;white-space:nowrap;">'
                   '&#9670; cache marker</div>'
                   '<div style="width:3px;flex:1 1 auto;min-height:18px;background-color:' + MARKER_COLOR
                   + ';border-radius:2px;"></div></div>')
blocks.append(_strip_block(STRIP_BG["question"], 10, "Question", "~20 tokens, always full price"))

strip_html = ('<div style="display:flex;gap:8px;align-items:stretch;">' + "".join(blocks) + '</div>'
              "<div style=\"font-family:'JetBrains Mono',monospace;font-size:12px;color:#6B665C;"
              'margin-top:10px;">' + STRIP_CAPTION[mode] + '</div>')
st.html(strip_html)
st.html('<hr style="border:none;border-top:1px solid #D9D2C3;margin:1.6rem 0 1.8rem 0;"/>')

# -------------------------------------------------------------------- ask --
if ask_clicked:
    try:
        with st.spinner("Asking..."):
            r = lab.ask(lab.get_client(), mode, qs[pick]["q"])
    except Exception as e:
        st.session_state["error"] = f"{type(e).__name__}: {e}"
    else:
        st.session_state["error"] = None
        u = r["usage"]
        correct = lab.is_correct(r["answer"], qs[pick]["answer"])
        st.session_state["last"] = {"r": r, "question": qs[pick]["q"], "answer": qs[pick]["answer"],
                                     "correct": correct, "mode_label": mode_label}
        st.session_state["log"].append({
            "n": len(st.session_state["log"]) + 1, "mode_label": mode_label,
            "question": qs[pick]["q"], "cache_read": u["cache_read"], "cache_write": u["cache_write"],
            "full_price": u["input"], "output": u["output"], "ttft": r["ttft"], "cost": r["cost"],
            "correct": correct,
        })

if st.session_state["error"]:
    st.markdown(f"""
    <div class="cl-error-card">
        {html.escape(st.session_state["error"])}<br/><br/>
        Run <b>python diagnose.py</b>
    </div>
    """, unsafe_allow_html=True)

# --------------------------------------------------------------- result card --
last = st.session_state["last"]
if last:
    r, u = last["r"], last["r"]["usage"]
    if u["cache_read"]:
        verdict, vcolor = "Read from cache.", READ_COLOR
    elif u["cache_write"]:
        verdict, vcolor = "Written to cache.", WRITE_COLOR
    else:
        verdict, vcolor = "Full price.", FULL_COLOR

    bar_total = max(u["cache_read"] + u["cache_write"] + u["input"], 1)
    read_pct = u["cache_read"] / bar_total * 100
    write_pct = u["cache_write"] / bar_total * 100
    full_pct = u["input"] / bar_total * 100

    st.markdown(f"""
    <div class="cl-card">
        <div class="cl-verdict" style="color:{vcolor};">{verdict}</div>
        <div class="cl-stat-row">
            <div class="cl-stat"><div class="cl-stat-label">Tokens from cache</div>
                <div class="cl-stat-value">{u['cache_read']:,}</div></div>
            <div class="cl-stat"><div class="cl-stat-label">Tokens written</div>
                <div class="cl-stat-value">{u['cache_write']:,}</div></div>
            <div class="cl-stat"><div class="cl-stat-label">First token (s)</div>
                <div class="cl-stat-value">{r['ttft']:.2f}</div></div>
            <div class="cl-stat"><div class="cl-stat-label">Cost / 1,000 questions</div>
                <div class="cl-stat-value">${r['cost'] * 1000:,.2f}</div></div>
        </div>
        <div class="cl-bar">
            <div style="flex-basis:{read_pct}%; background-color:{READ_COLOR};"></div>
            <div style="flex-basis:{write_pct}%; background-color:{WRITE_COLOR};"></div>
            <div style="flex-basis:{full_pct}%; background-color:{FULL_COLOR};"></div>
        </div>
        <div class="cl-legend">
            <span><span class="cl-dot" style="background:{READ_COLOR};"></span>read {u['cache_read']:,}</span>
            <span><span class="cl-dot" style="background:{WRITE_COLOR};"></span>written {u['cache_write']:,}</span>
            <span><span class="cl-dot" style="background:{FULL_COLOR};"></span>full price {u['input']:,}</span>
        </div>
        <div class="cl-answer-card">{html.escape(r['answer'])}</div>
        <div class="cl-answer-verdict" style="color:{READ_COLOR if last['correct'] else WRITE_COLOR};">
            {'&#10003; correct' if last['correct'] else '&#10007; incorrect'} &mdash; expected {html.escape(str(last['answer']))}
        </div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<div style='height:2.2rem;'></div>", unsafe_allow_html=True)

# ------------------------------------------------------------------ ledger --
log = st.session_state["log"]
if log:
    h1, h2 = st.columns([5, 1])
    with h1:
        st.markdown('<div class="cl-label" style="margin-top:0.4rem;">LEDGER</div>', unsafe_allow_html=True)
    with h2:
        if st.button("Clear ledger", type="secondary"):
            st.session_state["log"] = []
            st.rerun()

    rows = ""
    for row in st.session_state["log"]:
        if row["cache_read"]:
            status = '<span class="cl-pill cl-pill-read">READ</span>'
        elif row["cache_write"]:
            status = '<span class="cl-pill cl-pill-write">WRITE</span>'
        else:
            status = '<span class="cl-pill cl-pill-full">FULL</span>'
        q_short = row["question"] if len(row["question"]) <= 46 else row["question"][:43] + "..."
        rows += f"""<tr>
            <td>{row['n']}</td><td>{html.escape(row['mode_label'])}</td>
            <td>{html.escape(q_short)}</td><td>{status}</td>
            <td>{row['cache_read']:,}</td><td>{row['cache_write']:,}</td>
            <td>{row['full_price']:,}</td><td>{row['ttft']:.2f}s</td>
            <td>${row['cost']:.5f}</td>
        </tr>"""

    st.markdown(f"""
    <table class="cl-ledger">
        <tr><th>#</th><th>Mode</th><th>Question</th><th>Status</th><th>Read</th><th>Write</th>
            <th>Full price</th><th>First token</th><th>Cost</th></tr>
        {rows}
    </table>
    """, unsafe_allow_html=True)

    this_session = sum(row["cost"] for row in log)
    without_caching = sum(
        (row["cache_read"] + row["cache_write"] + row["full_price"]) * lab.PRICE["input"]
        + row["output"] * lab.PRICE["output"]
        for row in log
    ) / 1_000_000
    st.markdown(f"""<div class="cl-summary">This session: ${this_session:.4f}.
    Without caching it would have cost ${without_caching:.4f}.</div>""", unsafe_allow_html=True)

st.markdown('<div class="cl-footer">Python &middot; Claude Sonnet &middot; Anthropic prompt caching &middot; Streamlit</div>',
            unsafe_allow_html=True)
