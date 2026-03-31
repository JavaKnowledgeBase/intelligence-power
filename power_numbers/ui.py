from __future__ import annotations

from datetime import UTC, datetime

import pandas as pd
import streamlit as st

from power_numbers.data import DrawRecord, load_draws, to_frame
from power_numbers.generator import generate_lines
from power_numbers.vector_store import rebuild_store


PAGE_CSS = """
<style>
    /* ── App background ── */
    .stApp {
        background: linear-gradient(135deg, #0f172a 0%, #1a1f3a 50%, #0f172a 100%);
        color: #e2e8f0;
    }

    [data-testid="stSidebar"] { display: none; }
    [data-testid="stHeader"]  { background: transparent; }

    .block-container {
        max-width: 1100px;
        padding-top: 2rem;
        padding-bottom: 2rem;
    }

    /* ── Hero title ── */
    .hero-title {
        font-size: 2.6rem;
        font-weight: 900;
        letter-spacing: -0.02em;
        background: linear-gradient(90deg, #f59e0b, #fbbf24, #f59e0b);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        margin-bottom: 0.3rem;
    }

    .hero-sub {
        font-size: 1.55rem;
        font-weight: 800;
        letter-spacing: -0.01em;
        background: linear-gradient(90deg, #f59e0b, #fb923c, #f59e0b);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        margin-bottom: 1rem;
        line-height: 1.25;
    }

    /* ── Panels ── */
    .panel-card {
        background: #1e293b;
        border: 1px solid #334155;
        border-radius: 16px;
        padding: 1.2rem 1.4rem;
        margin-bottom: 1rem;
    }

    .panel-title {
        font-size: 0.85rem;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: #94a3b8;
        margin-bottom: 0.8rem;
    }

    .panel-note {
        color: #475569;
        font-size: 0.75rem;
        margin-top: 0.6rem;
    }

    /* ── Ticket lines ── */
    .ticket-line {
        display: flex;
        align-items: center;
        gap: 0.8rem;
        padding: 0.65rem 0.8rem;
        background: #0f172a;
        border: 1px solid #334155;
        border-radius: 10px;
        margin-bottom: 0.5rem;
    }

    .ticket-label {
        font-size: 0.72rem;
        font-weight: 700;
        color: #64748b;
        min-width: 3rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }

    .ticket-balls {
        display: flex;
        gap: 0.45rem;
        flex-wrap: wrap;
    }

    .ball {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 2rem;
        height: 2rem;
        border-radius: 50%;
        font-weight: 800;
        font-size: 0.78rem;
        background: linear-gradient(145deg, #1d4ed8, #2563eb);
        color: #fff;
        box-shadow: 0 2px 6px rgba(37,99,235,0.4);
    }

    .ball-pb {
        background: linear-gradient(145deg, #dc2626, #ef4444);
        box-shadow: 0 2px 6px rgba(220,38,38,0.4);
    }

    .ball-divider {
        color: #475569;
        font-weight: 300;
        font-size: 1rem;
        padding: 0 0.1rem;
    }

    /* ── Buttons ── */
    .stButton > button {
        border-radius: 10px !important;
        font-weight: 700 !important;
        font-size: 0.88rem !important;
        border: none !important;
        min-height: 2.4rem !important;
        transition: opacity 0.15s !important;
    }

    .stButton > button:hover { opacity: 0.88 !important; }

    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #f59e0b, #d97706) !important;
        color: #0f172a !important;
    }

    .stButton > button[kind="secondary"] {
        background: #1e293b !important;
        color: #94a3b8 !important;
        border: 1px solid #334155 !important;
    }

    /* ── Number input ── */
    div[data-testid="stNumberInput"] input {
        text-align: center;
        font-weight: 800;
        color: #f1f5f9;
        background: #0f172a;
        border: 1px solid #334155;
        border-radius: 10px;
    }

    .numbers-label {
        padding-top: 0.6rem;
        font-weight: 600;
        color: #64748b;
        font-size: 0.85rem;
        white-space: nowrap;
    }

    /* ── Nice table ── */
    .nice-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 0.83rem;
        border-radius: 10px;
        overflow: hidden;
    }

    .nice-table th {
        background: #0f172a;
        color: #94a3b8;
        font-weight: 700;
        font-size: 0.72rem;
        letter-spacing: 0.07em;
        text-transform: uppercase;
        padding: 0.5rem 0.75rem;
        border-bottom: 1px solid #334155;
        text-align: left;
    }

    .nice-table td {
        background: #1e293b;
        color: #e2e8f0;
        padding: 0.32rem 0.75rem;
        border-bottom: 1px solid #263347;
    }

    .nice-table tr:nth-child(even) td {
        background: #172032;
    }

    .nice-table tr:last-child td {
        border-bottom: none;
    }

    /* ── Empty-state ── */
    .empty-state {
        text-align: center;
        color: #475569;
        font-size: 0.88rem;
        padding: 1.5rem 0;
    }
</style>
"""


def _bootstrap_data(force_refresh: bool, lookback_years: int = 10):
    records = load_draws(lookback_years=lookback_years, force_refresh=force_refresh)
    stored_count = rebuild_store(records)
    return records, stored_count


def _ensure_state() -> None:
    if "records" not in st.session_state:
        records, stored_count = _bootstrap_data(False)
        st.session_state["records"] = records
        st.session_state["stored_count"] = stored_count


def _render_table(df: pd.DataFrame) -> None:
    rows_html = ""
    for _, row in df.iterrows():
        cells = "".join(f"<td>{val}</td>" for val in row)
        rows_html += f"<tr>{cells}</tr>"
    headers = "".join(f"<th>{col}</th>" for col in df.columns)
    st.markdown(
        f'<table class="nice-table"><thead><tr>{headers}</tr></thead>'
        f'<tbody>{rows_html}</tbody></table>',
        unsafe_allow_html=True,
    )


def _neighbor_frame(neighbors: list[dict]) -> pd.DataFrame:
    rows = []
    for match in neighbors[:5]:
        metadata = match["metadata"]
        rows.append({
            "Draw Date": metadata["draw_date"],
            "White Balls": "  ".join(str(metadata["white_balls"]).strip("[]").replace(",", " ").split()),
            "PB": metadata["powerball"],
        })
    while len(rows) < 5:
        rows.append({"Draw Date": "—", "White Balls": "—", "PB": "—"})
    return pd.DataFrame(rows)


def _recent_frame(records: list[DrawRecord]) -> pd.DataFrame:
    recent = to_frame(records[-5:])
    recent["White Balls"] = (
        recent[["white_1", "white_2", "white_3", "white_4", "white_5"]]
        .astype(str)
        .agg("  ".join, axis=1)
    )
    recent = recent[["draw_date", "White Balls", "powerball"]]
    recent.columns = ["Draw Date", "White Balls", "PB"]
    return recent


def _render_ticket(suggestions) -> None:
    st.markdown('<div class="panel-title">Generated Lines</div>', unsafe_allow_html=True)

    if not suggestions:
        st.markdown(
            '<div class="empty-state">Hit <strong>Generate</strong> to get your lucky numbers.</div>',
            unsafe_allow_html=True,
        )
        return

    for index, suggestion in enumerate(suggestions, start=1):
        balls_html = "".join(
            f'<span class="ball">{b}</span>' for b in suggestion.white_balls
        )
        pb_html = f'<span class="ball ball-pb">{suggestion.powerball}</span>'
        st.markdown(
            f'<div class="ticket-line">'
            f'<span class="ticket-label">Line {index:02d}</span>'
            f'<div class="ticket-balls">{balls_html}'
            f'<span class="ball-divider">|</span>{pb_html}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    ts = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S UTC")
    st.markdown(f'<div class="panel-note">Generated {ts}</div>', unsafe_allow_html=True)


def run_app() -> None:
    st.set_page_config(page_title="Power Numbers", page_icon="🎟️", layout="wide")
    st.markdown(PAGE_CSS, unsafe_allow_html=True)

    try:
        _ensure_state()
    except Exception as exc:
        st.error(f"Could not load Powerball history: {exc}")
        st.stop()

    left_col, right_col = st.columns([1.1, 0.9], gap="large")

    with left_col:
        st.markdown('<div class="hero-sub">Generate lucky Powerball lines using historical draw patterns</div>', unsafe_allow_html=True)
        # Controls row
        c1, c2, c3, c4 = st.columns([2, 0.7, 0.7, 1.5], gap="small")
        with c1:
            generate_clicked = st.button("Generate Lines", type="primary", use_container_width=True)
        with c2:
            line_count = st.number_input(
                "Lines",
                min_value=1,
                max_value=5,
                value=1,
                step=1,
                label_visibility="collapsed",
            )
        with c3:
            st.markdown('<div class="numbers-label">lines</div>', unsafe_allow_html=True)
        with c4:
            refresh_clicked = st.button("Refresh Data", type="secondary", use_container_width=True)

        if refresh_clicked:
            with st.spinner("Refreshing draw history..."):
                try:
                    records, stored_count = _bootstrap_data(True)
                except Exception as exc:
                    st.error(f"Could not refresh store: {exc}")
                    st.stop()
            st.session_state["records"] = records
            st.session_state["stored_count"] = stored_count
            st.session_state.pop("suggestions", None)
            st.session_state.pop("neighbors", None)

        records: list[DrawRecord] = st.session_state["records"]
        if generate_clicked:
            try:
                suggestions, neighbors = generate_lines(records, line_count=int(line_count), seed=None)
            except Exception as exc:
                st.error(f"Could not generate lines: {exc}")
                st.stop()
            st.session_state["suggestions"] = suggestions
            st.session_state["neighbors"] = neighbors

        with st.container(border=True):
            _render_ticket(st.session_state.get("suggestions", []))

    with right_col:
        neighbors = st.session_state.get("neighbors", [])
        records = st.session_state["records"]

        with st.container(border=True):
            st.markdown('<div class="panel-title">Closest Historical Matches</div>', unsafe_allow_html=True)
            if neighbors:
                _render_table(_neighbor_frame(neighbors))
            else:
                st.markdown('<div class="empty-state">Generate lines to see closest historical matches.</div>', unsafe_allow_html=True)

        with st.container(border=True):
            st.markdown('<div class="panel-title">Recent Draws</div>', unsafe_allow_html=True)
            _render_table(_recent_frame(records))
            st.markdown(
                f'<div class="panel-note">Draws stored: {st.session_state["stored_count"]} '
                f'| Updated {datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")}</div>',
                unsafe_allow_html=True,
            )
