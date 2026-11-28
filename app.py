"""
AVP Swing Intelligence — Modern Quantitative Trading Terminal
Clean UI with Dynamic Theme Switcher (🌙 Dark / ☀️ Light).
- Sector Radar:
  Line 1: Top 3 Leading Sectors Today (vs 50 EMA)
  Line 2: Sectors Above 50 EMA (Short-Term Momentum)
  Line 3: Sectors Above 200 EMA (Long-Term Bullish Trend)
- Minimalist Header with Gatekeeper Market Regime
- Live Scanner: 50 EMA & 200 EMA Systematic Setups
- Grade A+ (Confirmed Higher-Low) vs Grade A (First-Touch Base)
- EMA Respect Scores & 1-Tap GTT Copy Cards
- Backtesting Hub: 8.5-Year Systematic Simulation
- All 17 Sector Indices Detailed Breakdown
"""

import json
from pathlib import Path
import textwrap
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from engine.backtester import run_full_backtest
from engine.charting import build_stock_candlestick_chart
from engine.config import STRATEGIES, StrategyConfig
from engine.data import load_all_candles, sync_fresh_candles_to_parquet
from engine.gatekeeper import (
    BROAD_MARKET_SYMBOLS,
    compute_gatekeeper_score,
    get_all_sector_regimes,
    get_sector_leaderboard,
)
from engine.scanner import export_scan_to_json, run_full_scan
from engine.telegram import format_telegram_digest, send_telegram_message

APP_VERSION = "9.1"


def render_html_block(html_str: str):
    """
    Renders pure HTML cleanly without running into Markdown's 4-space indented code block trap.
    Removes all internal blank lines and leading spaces, and uses st.html when available.
    """
    compact_html = "".join(line.strip() for line in html_str.splitlines() if line.strip())
    if hasattr(st, "html"):
        st.html(compact_html)
    else:
        st.markdown(compact_html, unsafe_allow_html=True)


st.set_page_config(
    page_title="AVP Swing Intelligence",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed",
)

if st.session_state.get("app_version") != APP_VERSION:
    st.session_state.clear()
    st.session_state["app_version"] = APP_VERSION

with st.sidebar:
    st.markdown(f"### ⚙️ Terminal Settings")
    st.caption(f"System Version: **v{APP_VERSION}**")
    if st.button("🔄 Clear Cache & Force Reload", use_container_width=True):
        st.cache_data.clear()
        st.session_state.clear()
        st.rerun()

    st.markdown("---")
    st.markdown("### 📥 Live Data Feeds")
    if st.button("📥 Fetch Latest EOD Candles (All Stocks)", use_container_width=True, help="Downloads missing daily candles from Yahoo Finance across all 504 Nifty 500 stocks"):
        with st.spinner("Syncing latest daily candles from Yahoo Finance across Nifty 500..."):
            try:
                synced_df = sync_fresh_candles_to_parquet(lookback_days=35)
                st.cache_data.clear()
                st.session_state.pop("scan_results", None)
                st.success(f"Synced up to {synced_df['Date'].max().strftime('%d-%b-%Y')}!")
                st.rerun()
            except Exception as e:
                st.error(f"Sync error: {e}")

# --- DATA CACHING & ENGINE INITIALIZATION ---
@st.cache_data(ttl=1800)
def get_cached_candles(version: str):
    try:
        return sync_fresh_candles_to_parquet(lookback_days=35)
    except Exception:
        return load_all_candles()


def get_market_data(df_all):
    indices_dict = {}
    for sym in ["^NSEI", "^NSMIDCP", "^NSEBANK", "^INDIAVIX"]:
        sub = df_all[df_all["Symbol"] == sym]
        if sub.empty:
            sub = df_all[df_all["Symbol"] == sym.replace("^", "")]
        if not sub.empty:
            indices_dict[sym] = sub.sort_values("Date").reset_index(drop=True)
    gk = compute_gatekeeper_score(indices_dict)
    sec_regimes = get_all_sector_regimes(df_all)
    top_3, above_50, above_200, below_200 = get_sector_leaderboard(sec_regimes)
    return gk, sec_regimes, top_3, above_50, above_200, below_200


df_all = get_cached_candles(APP_VERSION)
gatekeeper, sector_regimes, top_3_sectors, sectors_above_50, sectors_above_200, sectors_below_200 = get_market_data(df_all)
latest_date_str = df_all["Date"].max().strftime("%d-%b-%Y")

# --- TOP COMMAND BAR: BRAND, MINI SYNC, AND PAGE-LEVEL SETTINGS ---
col_brand, col_view, col_density, col_theme = st.columns([1.5, 0.85, 0.85, 0.8])

with col_view:
    layout_mode = st.radio(
        "View Mode",
        options=["INLINE", "SPLIT"],
        format_func=lambda x: "📱 Mobile" if x == "INLINE" else "🖥️ Split",
        horizontal=True,
        key="page_layout_mode",
    )

with col_density:
    density_mode = st.radio(
        "Density",
        options=["COMPACT", "RELAX"],
        format_func=lambda x: "📐 Compact" if x == "COMPACT" else "🧘 Relax",
        horizontal=True,
        key="page_density_mode",
    )

with col_theme:
    selected_theme = st.radio(
        "Theme",
        options=["🌙 Dark", "☀️ Light"],
        horizontal=True,
        key="page_theme_toggle",
    )

is_dark = selected_theme == "🌙 Dark"
is_compact = density_mode == "COMPACT"

# Theme Colors
if is_dark:
    bg_main = "#080C14"
    bg_card = "#0F172A"
    bg_subcard = "#090E17"
    border_color = "#1E293B"
    text_primary = "#F8FAFC"
    text_secondary = "#94A3B8"
    accent_blue = "#38BDF8"
    accent_green = "#34D399"
    accent_rose = "#FB7185"
    accent_amber = "#FBBF24"
    badge_bg = "#1E293B"
    badge_border = "#334155"
else:
    bg_main = "#F8FAFC"
    bg_card = "#FFFFFF"
    bg_subcard = "#F1F5F9"
    border_color = "#CBD5E1"
    text_primary = "#0F172A"
    text_secondary = "#475569"
    accent_blue = "#2563EB"
    accent_green = "#059669"
    accent_rose = "#E11D48"
    accent_amber = "#D97706"
    badge_bg = "#E2E8F0"
    badge_border = "#94A3B8"

status_badge_color = accent_green if gatekeeper.status == "PASS" else (accent_amber if gatekeeper.status == "CAUTION" else accent_rose)

# Populate Brand & Mini Sync in col_brand
with col_brand:
    st.markdown(
        f"""
        <div style="display: flex; align-items: baseline; gap: 8px; margin-bottom: 2px; flex-wrap: wrap;">
            <span class="brand-title" style="font-size: {'1.25em' if is_compact else '1.45em'}; font-weight: 800; color: {text_primary};">📈 AVP SWING INTELLIGENCE</span>
            <div style="display: inline-block; background-color: {badge_bg}; border: 1.5px solid {status_badge_color}; border-radius: 20px; padding: 2px 8px; font-weight: 700; font-size: 0.74em; color: {status_badge_color}; white-space: nowrap;">
                ● Market: {gatekeeper.status} ({gatekeeper.score}/10)
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    col_date, col_sync = st.columns([2.6, 1.0])
    with col_date:
        st.markdown(
            f'<div class="brand-subtitle" style="font-size: 0.82em; color: {text_secondary}; line-height: 28px;">ATH & EMA Terminal • Data As-Of: <b style="color:{text_primary};">{latest_date_str}</b></div>',
            unsafe_allow_html=True,
        )
    with col_sync:
        sync_eod_btn = st.button("📥 Sync", key="sync_btn_mini", help="Fetch latest daily candles from Yahoo Finance across all 504 stocks")

if sync_eod_btn:
    with st.spinner("Fetching latest EOD candles from Yahoo Finance across all 504 stocks..."):
        try:
            df_all = sync_fresh_candles_to_parquet(lookback_days=35)
            st.cache_data.clear()
            st.session_state.pop("scan_results", None)
            st.success(f"Synced up to {df_all['Date'].max().strftime('%d-%b-%Y')}!")
            st.rerun()
        except Exception as e:
            st.error(f"Live fetch error: {e}")

if "scan_results" not in st.session_state:
    with st.spinner("Scanning Nifty 500 stocks across 50 EMA & 200 EMA..."):
        raw_results = run_full_scan(df_all, strategy_id=None)
        st.session_state["scan_results"] = raw_results

# Dynamic Layout Density Variables
card_pad = "6px 10px" if is_compact else "12px 14px"
card_margin = "4px" if is_compact else "8px"
radar_pad = "8px 12px" if is_compact else "16px 20px"
radar_margin = "10px" if is_compact else "20px"
tab_pad = "4px 12px" if is_compact else "8px 18px"
tab_font = "0.86em" if is_compact else "0.94em"
sym_size = "1.0em" if is_compact else "1.15em"
font_sm = "0.78em" if is_compact else "0.84em"
font_xs = "0.74em" if is_compact else "0.80em"

st.markdown(
    f"""
    <style>
    .stApp {{
        background-color: {bg_main};
        color: {text_primary};
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }}

    /* GLOBAL TEXT & HEADERS */
    .stApp,
    .stApp p,
    .stApp span,
    .stApp div,
    .stApp label,
    h1, h2, h3, h4, h5, h6,
    [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] span,
    [data-testid="stMarkdownContainer"] h1,
    [data-testid="stMarkdownContainer"] h2,
    [data-testid="stMarkdownContainer"] h3,
    [data-testid="stMarkdownContainer"] h4,
    [data-testid="stMarkdownContainer"] h5,
    [data-testid="stMarkdownContainer"] h6 {{
        color: {text_primary} !important;
    }}

    /* CAPTIONS & SUBTITLES */
    .stCaption,
    [data-testid="stCaptionContainer"],
    [data-testid="stCaptionContainer"] p,
    [data-testid="stCaptionContainer"] span {{
        color: {text_secondary} !important;
    }}

    /* ALL WIDGET LABELS (Above radio, inputs, dropdowns) */
    [data-testid="stWidgetLabel"],
    [data-testid="stWidgetLabel"] *,
    [data-testid="stWidgetLabel"] p,
    [data-testid="stWidgetLabel"] label,
    [data-testid="stWidgetLabel"] span {{
        color: {text_primary} !important;
        font-weight: 700 !important;
        font-size: 0.9em !important;
        opacity: 1 !important;
    }}

    /* ALL RADIO BUTTONS (Theme toggle, Strategy, Quality, Readiness, Layout) */
    [data-testid="stRadio"],
    [data-testid="stRadio"] *,
    [data-testid="stRadio"] label,
    [data-testid="stRadio"] p,
    [data-testid="stRadio"] span,
    [data-testid="stRadio"] div,
    [data-baseweb="radio"],
    [data-baseweb="radio"] * {{
        color: {text_primary} !important;
        fill: {text_primary} !important;
        font-weight: 600 !important;
        opacity: 1 !important;
    }}

    /* EXPANDER HEADERS */
    [data-testid="stExpander"],
    [data-testid="stExpander"] details,
    [data-testid="stExpander"] summary,
    [data-testid="stExpander"] summary * {{
        color: {text_primary} !important;
        background-color: {bg_card} !important;
    }}
    .top-header-bar {{
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 4px 0px 10px 0px;
        border-bottom: 2px solid {border_color};
        margin-bottom: 16px;
    }}
    .brand-title {{
        font-size: 1.5em;
        font-weight: 800;
        color: {text_primary};
        letter-spacing: -0.5px;
    }}
    .brand-subtitle {{
        font-size: 0.85em;
        color: {text_secondary};
        font-weight: 500;
    }}
    .sector-radar-box {{
        background-color: {bg_card};
        border: 1px solid {border_color};
        border-radius: {'8px' if is_compact else '12px'};
        padding: {radar_pad};
        margin-bottom: {radar_margin};
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
    }}
    .radar-title {{
        font-size: 0.85em;
        font-weight: 800;
        text-transform: uppercase;
        letter-spacing: 0.8px;
        color: {text_secondary};
        margin-bottom: 10px;
    }}
    .leader-badge {{
        display: inline-flex;
        align-items: center;
        background-color: {badge_bg};
        border: 1px solid {badge_border};
        border-radius: 8px;
        padding: 6px 14px;
        margin-right: 8px;
        margin-bottom: 8px;
        font-size: 0.95em;
        font-weight: 700;
        color: {text_primary};
    }}
    .sector-pill {{
        display: inline-block;
        padding: 4px 10px;
        border-radius: 6px;
        font-size: 0.82em;
        font-weight: 600;
        margin-right: 6px;
        margin-bottom: 6px;
    }}
    .pill-green {{ background-color: rgba(16, 185, 129, 0.16); color: {accent_green}; border: 1px solid rgba(16, 185, 129, 0.35); }}
    .pill-blue {{ background-color: rgba(56, 189, 248, 0.15); color: {accent_blue}; border: 1px solid rgba(56, 189, 248, 0.35); }}
    .pill-red {{ background-color: rgba(244, 63, 94, 0.14); color: {accent_rose}; border: 1px solid rgba(244, 63, 94, 0.3); }}

    .trade-card {{
        background-color: {bg_card};
        border: 1px solid {border_color};
        border-radius: 12px;
        padding: 16px 20px;
        margin-bottom: 14px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
    }}
    .stock-ticker {{
        font-size: 1.45em;
        font-weight: 800;
        color: {text_primary};
        letter-spacing: -0.3px;
    }}
    .industry-tag {{
        font-size: 0.9em;
        font-weight: 600;
        color: {accent_blue};
        margin-left: 8px;
    }}
    .grade-badge-aplus {{
        background-color: rgba(16, 185, 129, 0.2);
        color: {accent_green};
        border: 1px solid {accent_green};
        padding: 4px 10px;
        border-radius: 20px;
        font-size: 0.82em;
        font-weight: 700;
    }}
    .grade-badge-a {{
        background-color: rgba(245, 158, 11, 0.2);
        color: {accent_amber};
        border: 1px solid {accent_amber};
        padding: 4px 10px;
        border-radius: 20px;
        font-size: 0.82em;
        font-weight: 700;
    }}
    .respect-badge {{
        background-color: {badge_bg};
        color: {text_primary};
        border: 1px solid {badge_border};
        padding: 4px 10px;
        border-radius: 20px;
        font-size: 0.8em;
        font-weight: 600;
        margin-left: 6px;
    }}
    .metric-strip {{
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
        gap: 12px;
        background-color: {bg_subcard};
        border: 1px solid {border_color};
        border-radius: 8px;
        padding: 12px 14px;
        margin-top: 10px;
    }}
    .metric-cell {{
        display: flex;
        flex-direction: column;
    }}
    .m-label {{
        font-size: 0.72em;
        font-weight: 700;
        color: {text_secondary};
        text-transform: uppercase;
        letter-spacing: 0.5px;
        margin-bottom: 2px;
    }}
    .m-value {{
        font-size: 1.05em;
        font-weight: 700;
        color: {text_primary};
    }}
    .m-green {{ color: {accent_green}; }}
    .m-amber {{ color: {accent_amber}; }}
    .m-rose {{ color: {accent_rose}; }}

    /* HIGH-CONTRAST STREAMLIT TABS */
    .stTabs [data-baseweb="tab-list"] {{
        gap: 8px !important;
        background-color: transparent !important;
        border-bottom: 2px solid {border_color} !important;
        padding-bottom: 2px !important;
    }}
    .stTabs [data-baseweb="tab"] {{
        background-color: {bg_card} !important;
        color: {text_secondary} !important;
        border: 1px solid {border_color} !important;
        border-bottom: none !important;
        border-radius: 8px 8px 0px 0px !important;
        padding: {tab_pad} !important;
        font-weight: 700 !important;
        font-size: {tab_font} !important;
    }}
    .stTabs [data-baseweb="tab"]:hover {{
        color: {text_primary} !important;
        background-color: {bg_subcard} !important;
    }}
    .stTabs [aria-selected="true"] {{
        background-color: {bg_subcard} !important;
        color: {accent_blue} !important;
        border: 1px solid {accent_blue} !important;
        border-bottom: 2px solid {accent_blue} !important;
    }}
    .stTabs [data-baseweb="tab"] p {{
        font-weight: 700 !important;
        font-size: 0.95em !important;
        margin: 0 !important;
    }}

    /* BASE & SECONDARY BUTTONS (Default, Sync EOD) */
    button,
    button[data-testid="stBaseButton-secondary"],
    [data-testid="stButton"] button,
    .stButton button,
    button[kind="secondary"] {{
        background-color: {badge_bg} !important;
        background: {badge_bg} !important;
        border: 1px solid {border_color} !important;
        color: {text_primary} !important;
        border-radius: 8px !important;
        font-weight: 700 !important;
        font-size: 0.88em !important;
        height: 38px !important;
        min-height: 38px !important;
        padding: 4px 14px !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        white-space: nowrap !important;
        transition: all 0.2s ease !important;
    }}
    button *,
    button[data-testid="stBaseButton-secondary"] *,
    [data-testid="stButton"] button *,
    .stButton button *,
    button[kind="secondary"] * {{
        color: {text_primary} !important;
        fill: {text_primary} !important;
        font-weight: 700 !important;
        font-size: 0.95em !important;
        opacity: 1 !important;
        visibility: visible !important;
    }}
    button:hover,
    button[data-testid="stBaseButton-secondary"]:hover,
    [data-testid="stButton"] button:hover {{
        border-color: {accent_blue} !important;
        background-color: {border_color} !important;
    }}
    button:hover *,
    button[data-testid="stBaseButton-secondary"]:hover * {{
        color: {accent_blue} !important;
        fill: {accent_blue} !important;
    }}

    /* PRIMARY BUTTONS: Red background with crisp white text */
    button[data-testid="stBaseButton-primary"],
    [data-testid="stButton"] button[data-testid="stBaseButton-primary"],
    .stButton button[data-testid="stBaseButton-primary"],
    button[kind="primary"] {{
        background-color: #EF4444 !important;
        background: #EF4444 !important;
        border: 1px solid #DC2626 !important;
        color: #FFFFFF !important;
    }}
    button[data-testid="stBaseButton-primary"] *,
    [data-testid="stButton"] button[data-testid="stBaseButton-primary"] *,
    .stButton button[data-testid="stBaseButton-primary"] *,
    button[kind="primary"] * {{
        color: #FFFFFF !important;
        fill: #FFFFFF !important;
        font-weight: 800 !important;
        font-size: 0.95em !important;
        opacity: 1 !important;
        visibility: visible !important;
    }}
    button[data-testid="stBaseButton-primary"]:hover,
    [data-testid="stButton"] button[data-testid="stBaseButton-primary"]:hover {{
        background-color: #DC2626 !important;
        background: #DC2626 !important;
    }}

    /* CLICKABLE STOCK CARD OVERLAY (Hides button visually but keeps it clickable) */
    div[class*="st-key-card_wrap_"] {{
        position: relative !important;
        cursor: pointer !important;
        margin-bottom: {card_margin} !important;
    }}
    div[class*="st-key-card_wrap_"]:hover {{
        transform: translateY(-2px);
        transition: transform 0.15s ease;
    }}
    div[class*="st-key-btn_overlay_"] {{
        position: absolute !important;
        top: 0 !important;
        left: 0 !important;
        width: 100% !important;
        height: 100% !important;
        z-index: 10 !important;
        margin: 0 !important;
        padding: 0 !important;
    }}
    div[class*="st-key-btn_overlay_"] button {{
        position: absolute !important;
        top: 0 !important;
        left: 0 !important;
        width: 100% !important;
        height: 100% !important;
        opacity: 0 !important;
        cursor: pointer !important;
        border: none !important;
        background: transparent !important;
        margin: 0 !important;
        padding: 0 !important;
    }}

    /* MINI SYNC BUTTON BESIDE DATE */
    div[class*="st-key-sync_btn_mini"] button {{
        height: 28px !important;
        min-height: 28px !important;
        padding: 2px 10px !important;
        font-size: 0.8em !important;
        font-weight: 700 !important;
        border-radius: 6px !important;
        margin-top: -3px !important;
    }}

    /* ACTIVE STOCK CONTAINER (BORDER WRAPPER - PREVENTS EMPTY BOXES) */
    div[data-testid="stVerticalBlockBorderWrapper"] {{
        background-color: {bg_subcard} !important;
        border: 1.5px solid {accent_blue} !important;
        border-radius: {'8px' if is_compact else '10px'} !important;
        padding: {'8px 10px' if is_compact else '14px 16px'} !important;
        margin-top: 4px !important;
        margin-bottom: {'8px' if is_compact else '14px'} !important;
    }}

    /* SINGLE-LINE LINK BUTTONS */
    a[data-testid="stLinkButton"] {{
        white-space: nowrap !important;
        height: 38px !important;
        min-height: 38px !important;
        padding: 4px 14px !important;
        font-size: 0.86em !important;
        font-weight: 700 !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        background-color: {badge_bg} !important;
        color: {text_primary} !important;
        border: 1px solid {border_color} !important;
        border-radius: 8px !important;
    }}
    a[data-testid="stLinkButton"] p {{
        white-space: nowrap !important;
        color: {text_primary} !important;
        font-weight: 700 !important;
        margin: 0 !important;
    }}
    a[data-testid="stLinkButton"]:hover {{
        border-color: {accent_blue} !important;
        color: {accent_blue} !important;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)



with st.expander("ℹ️ What does the Gatekeeper Score mean?"):
    st.markdown(
        """
        **The Gatekeeper is your Macro Market Traffic Light.**
        * Over **70% of individual stock breakouts fail** when the broad market (Nifty 50 & Nifty Midcap) is falling below its moving averages.
        * **🟢 PASS (8–10)**: Broad indices are cleanly above 50 EMA. Full risk deployment.
        * **🟡 CAUTION (5–7)**: Market is pulling back near moving averages. Deploy selectively—favor **Grade A+ Confirmed Higher-Low** setups only.
        * **🔴 BLOCK (0–4)**: Market is broken below 200 EMA. Pause opening new breakout trades.
        """
    )

# --- SECTOR RADAR (LINE 1: TOP 3, LINE 2: ABOVE 50 EMA, LINE 3: ABOVE 200 EMA) ---
top_3_html = ""
ranks = ["🥇", "🥈", "🥉"]
for i, s in enumerate(top_3_sectors):
    top_3_html += f'<div class="leader-badge">{ranks[i]} {s.index_name} <span style="color:{accent_green}; margin-left:4px;">{s.pct_from_50_dema:+.1f}% vs 50E</span></div>'

above_50_pills = "".join([f'<span class="sector-pill pill-green">🟢 {s.index_name} ({s.pct_from_50_dema:+.1f}%)</span>' for s in sectors_above_50])
above_200_pills = "".join([f'<span class="sector-pill pill-blue">🔵 {s.index_name} ({s.pct_from_200_ema:+.1f}%)</span>' for s in sectors_above_200])

render_html_block(
    f"""
    <div class="sector-radar-box">
        <div class="radar-title">🔥 Leading Sectors vs 50 EMA (% Position Above 50 EMA • Data As-Of: {latest_date_str})</div>
        <div style="margin-bottom: 12px;">{top_3_html}</div>
        <div style="font-size: 0.85em; font-weight: 700; color: {text_primary}; margin-bottom: 4px;">🟢 Sectors Above 50 EMA (Short-Term Momentum):</div>
        <div style="margin-bottom: 10px;">{above_50_pills if above_50_pills else '<span style="color:' + text_secondary + '; font-size:0.85em;">None currently</span>'}</div>
        <div style="font-size: 0.85em; font-weight: 700; color: {text_primary}; margin-bottom: 4px;">🔵 Sectors Above 200 EMA (Long-Term Bullish Trend):</div>
        <div>{above_200_pills if above_200_pills else '<span style="color:' + text_secondary + '; font-size:0.85em;">None currently</span>'}</div>
    </div>
    """
)

# --- HELPER: RENDER ACTIVE STOCK TERMINAL VIEW ---
def render_active_stock_view(active_r, df_candles, is_dark=True, is_compact=False):
    stock_candles = df_candles[df_candles["Symbol"] == active_r.symbol].sort_values("Date").reset_index(drop=True)
    atr_val = getattr(active_r, "atr_14", 0.0)
    atr_pct_val = getattr(active_r, "atr_pct", 0.0)
    if (atr_val == 0.0 or atr_pct_val == 0.0) and not stock_candles.empty:
        from engine.indicators import compute_atr
        s_atr = compute_atr(stock_candles, 14)
        if not s_atr.empty and pd.notna(s_atr.iloc[-1]):
            atr_val = round(float(s_atr.iloc[-1]), 2)
            atr_pct_val = round((atr_val / active_r.current_price) * 100.0, 1) if active_r.current_price > 0 else 0.0

    tv_url = f"https://in.tradingview.com/chart/?symbol=NSE:{active_r.symbol}"
    header_and_audit = f"""
    <div style="margin-bottom: {'4px' if is_compact else '8px'}; margin-top: {'2px' if is_compact else '4px'};">
        <div style="display: flex; align-items: baseline; justify-content: space-between; flex-wrap: wrap; gap: 8px; margin-bottom: {'4px' if is_compact else '6px'};">
            <div style="display: flex; align-items: baseline; gap: 8px; flex-wrap: wrap;">
                <span style="font-size: {'1.3em' if is_compact else '1.55em'}; font-weight: 900; color: {text_primary};">{active_r.symbol}</span>
                <span style="font-size: {'1.05em' if is_compact else '1.15em'}; font-weight: 700; color: {accent_green};">₹{active_r.current_price:,.2f}</span>
                <span style="font-size: {'0.8em' if is_compact else '0.85em'}; color: {text_secondary};">({active_r.dist_from_ma_pct:+.1f}% vs {active_r.strategy_name[:7]})</span>
                <span style="font-size: {'0.78em' if is_compact else '0.82em'}; color: {accent_blue}; font-weight: 600;">● {active_r.sector_name} ({active_r.sector_status_label}) • {active_r.industry}</span>
            </div>
            <div>
                <a href="{tv_url}" target="_blank" style="text-decoration: none; font-size: {'0.78em' if is_compact else '0.82em'}; color: {accent_blue}; background: rgba(56, 189, 248, 0.12); border: 1px solid rgba(56, 189, 248, 0.4); padding: {'3px 8px' if is_compact else '4px 10px'}; border-radius: 6px; font-weight: 700; display: inline-flex; align-items: center; gap: 4px;">
                    ↗ TradingView
                </a>
            </div>
        </div>
        <div style="display: flex; flex-wrap: wrap; gap: 6px;">
            <span class="sector-pill pill-green">✅ 52W Leader ({active_r.bars_since_ath}d ago)</span>
            <span class="sector-pill pill-green">✅ Golden Trend</span>
            <span class="sector-pill pill-green">✅ Sector Tailwind</span>
            <span class="sector-pill pill-green">✅ VCP Base ({active_r.base_range_pct:.1f}%)</span>
            <span class="sector-pill {'pill-green' if active_r.grade == 'A+' else 'pill-blue'}">{'✅ A+ Confirmed Higher-Low' if active_r.grade == 'A+' else '🟡 Grade A Base'}</span>
            <span class="sector-pill pill-blue">🎯 Respect: {active_r.respect_score_pct:.0f}%</span>
            <span class="sector-pill pill-blue">📊 ATR(14): ₹{atr_val:,.2f} ({atr_pct_val:.1f}%)</span>
        </div>
    </div>
    """
    render_html_block(header_and_audit)

    if not stock_candles.empty:
        from engine.indicators import enrich_candles
        enriched_stock = enrich_candles(stock_candles)
        fig = build_stock_candlestick_chart(enriched_stock, active_r, is_dark=is_dark)
        fig.update_layout(height=460 if is_compact else 620)
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

# --- TABS ---
tab1, tab2, tab3 = st.tabs(["🔍 Live Scanner", "📈 Backtesting Hub", "🛡️ All Sectors Detail"])

# ==========================================
# TAB 1: LIVE SCANNER
# ==========================================
with tab1:
    col_c1, col_c2, col_c3, col_c4 = st.columns([1.2, 1.0, 1.3, 0.9])
    with col_c1:
        selected_strategy = st.radio(
            "Strategy Filter",
            options=["50_EMA", "200_EMA"],
            format_func=lambda x: {
                "50_EMA": "🔥 50 EMA",
                "200_EMA": "🛡️ 200 EMA",
            }[x],
            horizontal=True,
            key="strat_filter_box",
        )
    with col_c2:
        grade_filter = st.radio(
            "Quality Filter",
            options=["ALL", "APLUS_ONLY"],
            format_func=lambda x: "All Setups" if x == "ALL" else "⭐ Confirmed A+",
            horizontal=True,
            key="grade_filter_box",
        )
    with col_c3:
        readiness_filter = st.radio(
            "Setup Readiness",
            options=["ACTIONABLE", "WATCHLIST", "ALL"],
            format_func=lambda x: {
                "ACTIONABLE": "🔥 Actionable",
                "WATCHLIST": "👀 Watchlist",
                "ALL": "⚡ All",
            }[x],
            horizontal=True,
            key="readiness_filter_box",
        )
    with col_c4:
        st.markdown("<div style='height: 24px;'></div>", unsafe_allow_html=True)
        run_scan_btn = st.button("🚀 Run Scan", type="primary", use_container_width=True, help="Scan all 504 stocks across 50 EMA and 200 EMA")

    if run_scan_btn:
        with st.spinner("Scanning Nifty 500 stocks across 50 EMA & 200 EMA..."):
            raw_results = run_full_scan(df_all, strategy_id=None)
            st.session_state["scan_results"] = raw_results
            st.rerun()

    results = st.session_state.get("scan_results", [])

    if selected_strategy in ["50_EMA", "200_EMA"]:
        results = [
            r for r in results
            if (r.strategy_id == selected_strategy or (selected_strategy == "50_EMA" and "50" in r.strategy_id))
        ]

    if grade_filter == "APLUS_ONLY":
        results = [r for r in results if getattr(r, "grade", "A") == "A+"]

    if readiness_filter == "ACTIONABLE":
        results = [r for r in results if getattr(r, "setup_status", "ACTIONABLE") == "ACTIONABLE"]
    elif readiness_filter == "WATCHLIST":
        results = [r for r in results if getattr(r, "setup_status", "ACTIONABLE") == "WATCHLIST"]

    if not results:
        st.info("No stocks currently match the setup criteria. Market may be extended or in consolidation.")
    else:
        unique_symbols = []
        for r in results:
            if r.symbol not in unique_symbols:
                unique_symbols.append(r.symbol)

        current_active = st.session_state.get("active_symbol")
        if "active_symbol" not in st.session_state and unique_symbols:
            current_active = unique_symbols[0]
            st.session_state["active_symbol"] = current_active

        if layout_mode == "INLINE":
            # MOBILE INLINE VIEW: Card itself is clickable to expand/collapse chart right below it
            act_count = sum(1 for r in results if getattr(r, "setup_status", "ACTIONABLE") == "ACTIONABLE")
            watch_count = sum(1 for r in results if getattr(r, "setup_status", "ACTIONABLE") == "WATCHLIST")
            st.markdown(f"#### 📋 Setups ({len(results)} Found • 🔥 {act_count} Ready • 👀 {watch_count} Watchlist)")
            st.caption("Click any stock card to expand or collapse its chart directly below it:")

            for r in results:
                is_selected = (r.symbol == current_active)
                selected_border = f"border: 2px solid {accent_blue}; box-shadow: 0 0 10px rgba(56, 189, 248, 0.25);" if is_selected else f"border: 1px solid {border_color};"
                card_bg = bg_subcard if is_selected else bg_card
                
                short_grade = "🟢 A+ Confirmed" if r.grade == "A+" else "🟡 Grade A"
                dist_label = f"{r.dist_from_ma_pct:+.1f}% vs {r.strategy_name[:7]}"
                is_act = getattr(r, "setup_status", "ACTIONABLE") == "ACTIONABLE"
                status_pill = '<span style="color:#34D399; font-weight:700; font-size:0.8em; margin-left:6px;">● Ready</span>' if is_act else '<span style="color:#FBBF24; font-weight:700; font-size:0.8em; margin-left:6px;">● Forming Base</span>'
                de_pct = getattr(r, "dist_from_entry_pct", 0.0)
                click_hint = f'<span style="color:{accent_blue}; font-weight:700; font-size:{font_xs};">▲ Tap to close</span>' if is_selected else f'<span style="color:{text_secondary}; font-size:{font_xs};">👉 Tap to inspect</span>'
                
                card_snippet = f"""
                <div style="background-color: {card_bg}; {selected_border} border-radius: {'8px' if is_compact else '10px'}; padding: {card_pad}; margin-bottom: 0px; cursor: pointer;">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: {'2px' if is_compact else '4px'};">
                        <div>
                            <span style="font-weight: 800; font-size: {sym_size}; color: {text_primary};">{r.symbol}</span>
                            <span style="font-size: {font_sm}; color: {accent_blue}; font-weight: 600; margin-left: 6px;">● {r.industry}</span>
                            {status_pill}
                        </div>
                        <div>
                            <span class="{'grade-badge-aplus' if r.grade == 'A+' else 'grade-badge-a'}">{short_grade}</span>
                        </div>
                    </div>
                    <div style="display: flex; justify-content: space-between; align-items: center; font-size: {font_sm}; color: {text_secondary}; margin-top: {'2px' if is_compact else '4px'};">
                        <span>Close: <b style="color: {text_primary};">₹{r.current_price:,.1f}</b> ({dist_label})</span>
                        <span style="background-color: {badge_bg}; border: 1px solid {badge_border}; padding: 2px 8px; border-radius: 12px; font-weight: 600; color: {text_primary}; font-size: {font_xs};">Respect: {r.respect_score_pct:.0f}%</span>
                    </div>
                    <div style="display: flex; justify-content: space-between; align-items: center; font-size: {font_xs}; color: {text_secondary}; margin-top: {'3px' if is_compact else '6px'};">
                        <span>Buy: <b style="color: {accent_green};">₹{r.entry_price:,.1f}</b> ({de_pct:+.1f}%) • SL: <b style="color: {accent_rose};">₹{r.stop_loss_price:,.1f}</b></span>
                        <div>
                            <span style="color: {accent_amber}; font-weight: 700; margin-right: 8px;">{r.quantity} shares</span>
                            {click_hint}
                        </div>
                    </div>
                </div>
                """
                
                with st.container(key=f"card_wrap_{r.symbol}_{r.strategy_id}"):
                    render_html_block(card_snippet)
                    card_clicked = st.button(
                        f"Select {r.symbol}",
                        key=f"btn_overlay_{r.symbol}_{r.strategy_id}",
                        use_container_width=True,
                    )

                if card_clicked:
                    if is_selected:
                        st.session_state["active_symbol"] = None
                    else:
                        st.session_state["active_symbol"] = r.symbol
                    st.rerun()

                if is_selected:
                    with st.container(border=True):
                        render_active_stock_view(r, df_all, is_dark=is_dark, is_compact=is_compact)

        else:
            # SPLIT-SCREEN (Desktop Side-by-Side View)
            if not current_active or current_active not in unique_symbols:
                current_active = unique_symbols[0]
                st.session_state["active_symbol"] = current_active

            col_list, col_terminal = st.columns([1.15, 1.85], gap="large")

            with col_list:
                act_count = sum(1 for r in results if getattr(r, "setup_status", "ACTIONABLE") == "ACTIONABLE")
                watch_count = sum(1 for r in results if getattr(r, "setup_status", "ACTIONABLE") == "WATCHLIST")
                st.markdown(f"#### 📋 Setups ({len(results)} Found • 🔥 {act_count} Ready • 👀 {watch_count} Watchlist)")
                st.caption("Click any stock card to inspect chart and trade plan:")

                for r in results:
                    is_selected = (r.symbol == current_active)
                    selected_border = f"border: 2px solid {accent_blue}; box-shadow: 0 0 10px rgba(56, 189, 248, 0.25);" if is_selected else f"border: 1px solid {border_color};"
                    card_bg = bg_subcard if is_selected else bg_card
                    
                    short_grade = "🟢 A+ Confirmed" if r.grade == "A+" else "🟡 Grade A"
                    dist_label = f"{r.dist_from_ma_pct:+.1f}% vs {r.strategy_name[:7]}"
                    is_act = getattr(r, "setup_status", "ACTIONABLE") == "ACTIONABLE"
                    status_pill = '<span style="color:#34D399; font-weight:700; font-size:0.8em; margin-left:6px;">● Ready</span>' if is_act else '<span style="color:#FBBF24; font-weight:700; font-size:0.8em; margin-left:6px;">● Forming Base</span>'
                    de_pct = getattr(r, "dist_from_entry_pct", 0.0)
                    click_hint = f'<span style="color:{accent_blue}; font-weight:700; font-size:{font_xs};">● Active</span>' if is_selected else f'<span style="color:{text_secondary}; font-size:{font_xs};">👉 Click card</span>'

                    card_snippet = f"""
                    <div style="background-color: {card_bg}; {selected_border} border-radius: {'8px' if is_compact else '10px'}; padding: {card_pad}; margin-bottom: 0px; cursor: pointer;">
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: {'2px' if is_compact else '4px'};">
                            <div>
                                <span style="font-weight: 800; font-size: {sym_size}; color: {text_primary};">{r.symbol}</span>
                                <span style="font-size: {font_sm}; color: {accent_blue}; font-weight: 600; margin-left: 6px;">● {r.industry}</span>
                                {status_pill}
                            </div>
                            <div>
                                <span class="{'grade-badge-aplus' if r.grade == 'A+' else 'grade-badge-a'}">{short_grade}</span>
                            </div>
                        </div>
                        <div style="display: flex; justify-content: space-between; align-items: center; font-size: {font_sm}; color: {text_secondary}; margin-top: {'2px' if is_compact else '4px'};">
                            <span>Close: <b style="color: {text_primary};">₹{r.current_price:,.1f}</b> ({dist_label})</span>
                            <span style="background-color: {badge_bg}; border: 1px solid {badge_border}; padding: 2px 8px; border-radius: 12px; font-weight: 600; color: {text_primary}; font-size: {font_xs};">Respect: {r.respect_score_pct:.0f}%</span>
                        </div>
                        <div style="display: flex; justify-content: space-between; align-items: center; font-size: {font_xs}; color: {text_secondary}; margin-top: {'3px' if is_compact else '6px'};">
                            <span>Buy: <b style="color: {accent_green};">₹{r.entry_price:,.1f}</b> ({de_pct:+.1f}%) • SL: <b style="color: {accent_rose};">₹{r.stop_loss_price:,.1f}</b></span>
                            <div>
                                <span style="color: {accent_amber}; font-weight: 700; margin-right: 8px;">{r.quantity} shares</span>
                                {click_hint}
                            </div>
                        </div>
                    </div>
                    """
                    
                    with st.container(key=f"card_wrap_{r.symbol}_{r.strategy_id}"):
                        render_html_block(card_snippet)
                        card_clicked = st.button(
                            f"Select {r.symbol}",
                            key=f"btn_overlay_{r.symbol}_{r.strategy_id}",
                            use_container_width=True,
                        )

                    if card_clicked:
                        st.session_state["active_symbol"] = r.symbol
                        st.rerun()

            with col_terminal:
                active_r = next((r for r in results if r.symbol == current_active), results[0])
                render_active_stock_view(active_r, df_all, is_dark=is_dark, is_compact=is_compact)

# ==========================================
# TAB 2: BACKTESTING HUB
# ==========================================
with tab2:
    st.subheader("8.5-Year Systematic Simulation Hub")
    st.caption("2018 – Present • 50 EMA vs 200 EMA Systematic Simulation")

    bt_strat = st.selectbox(
        "Select Backtest Strategy",
        options=["COMBINED", "50_EMA", "200_EMA"],
        format_func=lambda x: "Combined Portfolio (50 EMA + 200 EMA)" if x == "COMBINED" else STRATEGIES[x].name,
        key="bt_strat_select",
    )

    if st.button("🔄 Run Backtest Simulation", type="primary", use_container_width=True):
        with st.spinner("Simulating multi-stock trades across 8.5 years of historical candles..."):
            summary, trades_df = run_full_backtest(df_all, strategy_id=bt_strat)
            st.session_state["bt_summary"] = summary
            st.session_state["bt_trades"] = trades_df

    if st.session_state.get("bt_summary"):
        s = st.session_state["bt_summary"]
        t = st.session_state["bt_trades"]

        m1, m2, m3, m4 = st.columns(4)
        with m1:
            st.metric("Total Trades", s.total_trades)
        with m2:
            st.metric("Win Rate", f"{s.win_rate_pct}%", delta=f"{s.winning_trades}W / {s.losing_trades}L")
        with m3:
            st.metric("Net Realized R", f"+{s.net_r:,.1f} R", delta=f"₹{s.net_pnl:,.0f}")
        with m4:
            st.metric("Profit Factor", f"{s.profit_factor}", delta=f"Max DD: {s.max_drawdown_r}R")

        st.markdown("### Cumulative Performance (Equity Curve)")
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=t["ExitDate"], y=t["CumR"], mode="lines", name="Cumulative R", line=dict(color=accent_green, width=2.5)))
        fig.update_layout(
            template="plotly_dark" if is_dark else "plotly_white",
            paper_bgcolor=bg_main,
            plot_bgcolor=bg_card,
            margin=dict(l=20, r=20, t=30, b=20),
            xaxis_title="Date",
            yaxis_title="Realized R-Multiple",
            hovermode="x unified",
        )
        st.plotly_chart(fig, use_container_width=True)

        st.markdown("### Historical Trade Log")
        search_sym = st.text_input("Filter by Symbol (e.g. HAL, DIXON, RELIANCE)", "").strip().upper()
        display_df = t if not search_sym else t[t["Symbol"].str.contains(search_sym)]
        st.dataframe(
            display_df[["Symbol", "Strategy", "Grade", "EntryDate", "EntryPrice", "ExitDate", "ExitPrice", "Quantity", "RealizedR", "RealizedPnL", "ExitReason"]],
            use_container_width=True,
            height=350,
        )
    else:
        st.info("Click 'Run Backtest Simulation' above to simulate 8.5 years of trades in real-time.")

# ==========================================
# TAB 3: ALL SECTOR INDICES DETAIL
# ==========================================
with tab3:
    pure_sectors_list = [
        s for s in sector_regimes.values()
        if s.symbol not in BROAD_MARKET_SYMBOLS and s.symbol.replace("^", "") not in BROAD_MARKET_SYMBOLS
    ]
    broad_market_list = [
        s for s in sector_regimes.values()
        if s.symbol in BROAD_MARKET_SYMBOLS or s.symbol.replace("^", "") in BROAD_MARKET_SYMBOLS
    ]

    st.subheader(f"📊 Sectoral & Thematic Indices ({len(pure_sectors_list)} Sectors)")
    st.caption("Ranked by momentum relative to 50 EMA:")

    for s in sorted(pure_sectors_list, key=lambda x: x.pct_from_50_dema, reverse=True):
        st_color = accent_green if s.is_above_50_dema else (accent_amber if s.is_above_200_ema else accent_rose)
        render_html_block(
            f"""
            <div style="background-color: {bg_card}; border-left: 5px solid {st_color}; border: 1px solid {border_color}; border-left-width: 5px; padding: 12px 16px; margin-bottom: 8px; border-radius: 8px;">
                <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 4px;">
                    <span style="font-weight: 800; font-size: 1.05em; color: {text_primary};">{s.index_name} <span style="font-weight: 500; color: {text_secondary}; font-size: 0.85em;">({s.symbol})</span></span>
                    <span style="font-weight: 800; color: {st_color};">{s.pct_from_50_dema:+.1f}% vs 50 EMA</span>
                </div>
                <div style="font-size: 0.88em; color: {text_secondary}; margin-top: 4px;">
                    Close: ₹{s.close:,.2f} • 50 EMA: ₹{s.dema_50:,.2f} • 200 EMA: ₹{s.ema_200:,.2f} ({s.pct_from_200_ema:+.1f}%) • State: <b style="color: {st_color};">{s.trend_state}</b>
                </div>
            </div>
            """
        )

    if broad_market_list:
        render_html_block("<div style='margin-top: 24px;'></div>")
        st.subheader(f"🏛️ Broad Market Benchmarks ({len(broad_market_list)} Indices)")
        st.caption("Market-cap universe health (Large, Mid, Small):")

        for s in sorted(broad_market_list, key=lambda x: x.pct_from_50_dema, reverse=True):
            st_color = accent_green if s.is_above_50_dema else (accent_amber if s.is_above_200_ema else accent_rose)
            render_html_block(
                f"""
                <div style="background-color: {bg_card}; border-left: 5px solid {st_color}; border: 1px solid {border_color}; border-left-width: 5px; padding: 12px 16px; margin-bottom: 8px; border-radius: 8px;">
                <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 4px;">
                    <span style="font-weight: 800; font-size: 1.05em; color: {text_primary};">{s.index_name} <span style="font-weight: 500; color: {text_secondary}; font-size: 0.85em;">({s.symbol})</span></span>
                    <span style="font-weight: 800; color: {st_color};">{s.pct_from_50_dema:+.1f}% vs 50 EMA</span>
                </div>
                <div style="font-size: 0.88em; color: {text_secondary}; margin-top: 4px;">
                    Close: ₹{s.close:,.2f} • 50 EMA: ₹{s.dema_50:,.2f} • 200 EMA: ₹{s.ema_200:,.2f} ({s.pct_from_200_ema:+.1f}%) • State: <b style="color: {st_color};">{s.trend_state}</b>
                </div>
            </div>
            """
        )
