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

APP_VERSION = "9.2"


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

# --- LEFT SIDEBAR (OPENS ON CLICK OF '>>') ---
with st.sidebar:
    st.markdown(
        f"""
        <div style="padding: 6px 0px 12px 0px; border-bottom: 1px solid {border_color}; margin-bottom: 12px;">
            <div style="font-size: 1.2em; font-weight: 900; color: {text_primary};">📈 AVP SWING</div>
            <div style="font-size: 0.78em; color: {text_secondary};">Quantitative Swing Terminal</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(f"<div style='font-size: 0.74em; font-weight: 800; color: {text_secondary}; text-transform: uppercase; letter-spacing: 0.8px; margin-bottom: 8px;'>NAVIGATION MENU</div>", unsafe_allow_html=True)
    nav_page = st.radio(
        "Terminal Navigation",
        options=["🔍 Live Scanner", "📈 Backtesting Hub", "🛡️ All Sectors Detail", "📖 Trading Runbook"],
        index=0,
        key="main_terminal_nav",
        label_visibility="collapsed",
    )
    st.markdown("---")
    st.markdown(f"### ⚙️ Terminal Settings")
    st.caption(f"System Version: **v{APP_VERSION}**")
    if st.button("🔄 Clear Cache & Reload", use_container_width=True):
        st.cache_data.clear()
        st.session_state.clear()
        st.rerun()

    st.markdown("---")
    st.markdown("### 📥 Live Data Feeds")
    if st.button("📥 Fetch Latest EOD Candles", use_container_width=True, help="Downloads fresh daily candles from Yahoo Finance across all 504 Nifty 500 stocks + all 20+ sector & benchmark indices"):
        with st.spinner("Syncing latest daily candles across all 504 stocks and 20+ sector indices..."):
            try:
                synced_df = sync_fresh_candles_to_parquet(lookback_days=35)
                st.cache_data.clear()
                st.session_state.pop("scan_results", None)
                st.success(f"Synced up to {synced_df['Date'].max().strftime('%d-%b-%Y')}!")
                st.rerun()
            except Exception as e:
                st.error(f"Sync error: {e}")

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
        sync_eod_btn = st.button("📥 Sync", key="sync_btn_mini", help="Fetch latest daily candles from Yahoo Finance across all 504 stocks + 20+ sector indices")

if sync_eod_btn:
    with st.spinner("Fetching latest EOD candles across all 504 stocks and 20+ sector indices..."):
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

    /* CLICKABLE STOCK CARD & TRADER TABLE ROW OVERLAY */
    div[class*="st-key-card_wrap_"],
    div[class*="st-key-row_wrap_"],
    div[class*="st-key-m_card_wrap_"] {{
        position: relative !important;
        cursor: pointer !important;
        margin-bottom: 2px !important;
    }}
    div[class*="st-key-card_wrap_"]:hover,
    div[class*="st-key-row_wrap_"]:hover,
    div[class*="st-key-m_card_wrap_"]:hover {{
        transform: translateY(-1px);
        transition: transform 0.12s ease;
    }}
    div[class*="st-key-btn_overlay_"],
    div[class*="st-key-m_btn_"] {{
        position: absolute !important;
        top: 0 !important;
        left: 0 !important;
        width: 100% !important;
        height: 100% !important;
        z-index: 10 !important;
        margin: 0 !important;
        padding: 0 !important;
    }}
    div[class*="st-key-btn_overlay_"] button,
    div[class*="st-key-m_btn_"] button {{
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

    /* ACTIVE STOCK CONTAINER & BOX MODEL WRAPPER */
    div[data-testid="stVerticalBlockBorderWrapper"] {{
        background-color: {bg_card} !important;
        border: 1px solid {border_color} !important;
        border-radius: {'8px' if is_compact else '10px'} !important;
        padding: {'8px 12px' if is_compact else '12px 16px'} !important;
        box-shadow: 0 1px 4px rgba(0,0,0,0.05) !important;
        margin-top: 4px !important;
        margin-bottom: {'8px' if is_compact else '14px'} !important;
    }}

    /* TRADER TABLE BOX: ZERO VERTICAL GAPS */
    div[class*="st-key-table_box_wrap"] div[data-testid="stVerticalBlock"] {{
        gap: 0px !important;
    }}
    div[class*="st-key-row_wrap_"] {{
        position: relative !important;
        cursor: pointer !important;
        margin: 0px !important;
        padding: 0px !important;
    }}
    div[class*="st-key-row_wrap_"]:hover {{
        background-color: rgba(56, 189, 248, 0.08) !important;
    }}

    /* HORIZONTAL MOBILE CAROUSEL */
    div[class*="st-key-mobile_scroll_row"] div[data-testid="stHorizontalBlock"] {{
        display: flex !important;
        flex-direction: row !important;
        flex-wrap: nowrap !important;
        overflow-x: auto !important;
        overflow-y: hidden !important;
        -webkit-overflow-scrolling: touch !important;
        gap: 6px !important;
        padding-bottom: 4px !important;
        margin-bottom: 4px !important;
        width: 100% !important;
    }}
    div[class*="st-key-mobile_scroll_row"] div[data-testid="stHorizontalBlock"] > div[data-testid="column"] {{
        flex: 0 0 98px !important;
        min-width: 98px !important;
        max-width: 98px !important;
        width: 98px !important;
    }}
    div[class*="st-key-m_card_wrap_"] {{
        position: relative !important;
        cursor: pointer !important;
        margin: 0px !important;
        padding: 0px !important;
    }}

    /* STREAMLIT PILLS (BOX MODEL HEADER) */
    [data-testid="stPills"] {{
        display: flex !important;
        gap: 6px !important;
    }}
    [data-testid="stPills"] button {{
        background-color: {badge_bg} !important;
        color: {text_primary} !important;
        border: 1px solid {border_color} !important;
        border-radius: 20px !important;
        font-weight: 700 !important;
        font-size: 0.84em !important;
        padding: 4px 14px !important;
        height: 36px !important;
        transition: all 0.15s ease !important;
    }}
    [data-testid="stPills"] button * {{
        color: {text_primary} !important;
        font-weight: 700 !important;
        font-size: 0.92em !important;
    }}
    [data-testid="stPills"] button[aria-checked="true"],
    [data-testid="stPills"] button[data-selected="true"] {{
        background-color: {accent_blue} !important;
        border-color: {accent_blue} !important;
        color: #FFFFFF !important;
    }}
    [data-testid="stPills"] button[aria-checked="true"] *,
    [data-testid="stPills"] button[data-selected="true"] * {{
        color: #FFFFFF !important;
    }}
    [data-testid="stPills"] button:hover {{
        border-color: {accent_blue} !important;
    }}

    /* SIDEBAR NAVIGATION MENU */
    [data-testid="stSidebar"] {{
        background-color: {bg_card} !important;
        border-right: 1px solid {border_color} !important;
    }}
    [data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] {{
        gap: 4px !important;
    }}
    [data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] label {{
        background-color: {bg_subcard} !important;
        border: 1px solid {border_color} !important;
        border-radius: 8px !important;
        padding: 8px 12px !important;
        margin-bottom: 4px !important;
        cursor: pointer !important;
        transition: all 0.15s ease !important;
        width: 100% !important;
    }}
    [data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] label:hover {{
        border-color: {accent_blue} !important;
        background-color: {badge_bg} !important;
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

    # 4 Execution KPI Cards (Color-Coded like Template 4)
    de_pct = getattr(active_r, "dist_from_entry_pct", 0.0)
    tgt_r = getattr(active_r, "target_price", active_r.entry_price * 1.1)
    be_r = getattr(active_r, "breakeven_trigger_price", active_r.entry_price * 1.05)

    kpi_html = f"""
    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: 8px; margin-top: 10px; margin-bottom: 8px;">
        <div style="background-color: {bg_card}; border: 1.5px solid {accent_green}; border-radius: 8px; padding: {'8px 10px' if is_compact else '10px 14px'};">
            <div style="font-size: 0.72em; font-weight: 800; color: {accent_green}; text-transform: uppercase; letter-spacing: 0.5px;">Trigger (Buy Above)</div>
            <div style="font-size: {'1.15em' if is_compact else '1.3em'}; font-weight: 900; color: {text_primary}; margin-top: 2px;">₹{active_r.entry_price:,.2f}</div>
            <div style="font-size: 0.72em; color: {text_secondary};">({de_pct:+.1f}% from close)</div>
        </div>
        <div style="background-color: {bg_card}; border: 1.5px solid {accent_rose}; border-radius: 8px; padding: {'8px 10px' if is_compact else '10px 14px'};">
            <div style="font-size: 0.72em; font-weight: 800; color: {accent_rose}; text-transform: uppercase; letter-spacing: 0.5px;">Stop Loss</div>
            <div style="font-size: {'1.15em' if is_compact else '1.3em'}; font-weight: 900; color: {accent_rose}; margin-top: 2px;">₹{active_r.stop_loss_price:,.2f}</div>
            <div style="font-size: 0.72em; color: {text_secondary};">(-{active_r.risk_pct:.1f}% risk)</div>
        </div>
        <div style="background-color: {bg_card}; border: 1.5px solid {accent_blue}; border-radius: 8px; padding: {'8px 10px' if is_compact else '10px 14px'};">
            <div style="font-size: 0.72em; font-weight: 800; color: {accent_blue}; text-transform: uppercase; letter-spacing: 0.5px;">Target (+2.0R)</div>
            <div style="font-size: {'1.15em' if is_compact else '1.3em'}; font-weight: 900; color: {accent_blue}; margin-top: 2px;">₹{tgt_r:,.2f}</div>
            <div style="font-size: 0.72em; color: {text_secondary};">BE: ₹{be_r:,.1f} (+1.5R)</div>
        </div>
        <div style="background-color: {bg_card}; border: 1.5px solid {accent_amber}; border-radius: 8px; padding: {'8px 10px' if is_compact else '10px 14px'};">
            <div style="font-size: 0.72em; font-weight: 800; color: {accent_amber}; text-transform: uppercase; letter-spacing: 0.5px;">1R Position Sizing</div>
            <div style="font-size: {'1.15em' if is_compact else '1.3em'}; font-weight: 900; color: {accent_amber}; margin-top: 2px;">{active_r.quantity} Shares</div>
            <div style="font-size: 0.72em; color: {text_secondary};">₹{active_r.actual_risk_amount:,.0f} Max Risk</div>
        </div>
    </div>
    """
    render_html_block(kpi_html)

    # Dhan / Zerodha GTT Copy Helper
    with st.expander("📋 View GTT Order Values (Dhan / Zerodha)"):
        st.code(
            f"Symbol: {active_r.symbol} (NSE)\n"
            f"Trigger Price: {active_r.entry_price:.2f}\n"
            f"Limit Price: {active_r.entry_price + max(0.5, active_r.current_price * 0.002):.2f}\n"
            f"Stop-Loss: {active_r.stop_loss_price:.2f}\n"
            f"Target (+2R): {tgt_r:.2f}\n"
            f"Quantity: {active_r.quantity} shares",
            language="yaml",
        )

# --- NAVIGATION ROUTING (BOX MODEL) ---
if "Live Scanner" in nav_page:
    # ==========================================
    # VIEW 1: LIVE SCANNER
    # ==========================================
    raw_results = st.session_state.get("scan_results", [])
    
    # Active Strategy selection (default: 200_EMA)
    selected_strategy = st.session_state.get("strat_pill_val", "200_EMA")
    if selected_strategy not in ["200_EMA", "50_EMA"]:
        selected_strategy = "200_EMA"

    # Pre-filter by strategy to calculate dynamic readiness counts
    strat_results = [
        r for r in raw_results
        if (r.strategy_id == selected_strategy or (selected_strategy == "50_EMA" and "50" in r.strategy_id))
    ]
    act_count = sum(1 for r in strat_results if getattr(r, "setup_status", "ACTIONABLE") == "ACTIONABLE")
    watch_count = sum(1 for r in strat_results if getattr(r, "setup_status", "ACTIONABLE") == "WATCHLIST")
    all_count = len(strat_results)

    # Box Model Header: Strategy Pills, Readiness Pills, Run Scan
    with st.container(border=True, key="scanner_header_box"):
        col_strat, col_ready, col_scan = st.columns([1.1, 1.8, 0.7], gap="small")
        with col_strat:
            strat_choice = st.pills(
                "Strategy",
                options=["200_EMA", "50_EMA"],
                default=selected_strategy,
                format_func=lambda x: "🛡️ 200 EMA" if x == "200_EMA" else "🔥 50 EMA",
                key="strat_pill_val",
                label_visibility="collapsed",
            )
            if strat_choice:
                selected_strategy = strat_choice

        # Recompute if strategy changed in current run
        strat_results = [
            r for r in raw_results
            if (r.strategy_id == selected_strategy or (selected_strategy == "50_EMA" and "50" in r.strategy_id))
        ]
        act_count = sum(1 for r in strat_results if getattr(r, "setup_status", "ACTIONABLE") == "ACTIONABLE")
        watch_count = sum(1 for r in strat_results if getattr(r, "setup_status", "ACTIONABLE") == "WATCHLIST")
        all_count = len(strat_results)

        with col_ready:
            readiness_choice = st.pills(
                "Readiness",
                options=["ACTIONABLE", "WATCHLIST", "ALL"],
                default=st.session_state.get("ready_pill_val", "ACTIONABLE"),
                format_func=lambda x: {
                    "ACTIONABLE": f"🔥 Actionable ({act_count})",
                    "WATCHLIST": f"👀 Watchlist ({watch_count})",
                    "ALL": f"⚡ All ({all_count})",
                }.get(x, x),
                key="ready_pill_val",
                label_visibility="collapsed",
            )
            if not readiness_choice:
                readiness_choice = "ACTIONABLE"

        with col_scan:
            run_scan_btn = st.button("🚀 Run Scan", type="primary", use_container_width=True, help="Scan all 504 stocks across 50 EMA and 200 EMA")

    if run_scan_btn:
        with st.spinner("Scanning Nifty 500 stocks across 50 EMA & 200 EMA..."):
            raw_results = run_full_scan(df_all, strategy_id=None)
            st.session_state["scan_results"] = raw_results
            st.rerun()

    # Apply readiness filter to selected strategy results
    if readiness_choice == "ACTIONABLE":
        results = [r for r in strat_results if getattr(r, "setup_status", "ACTIONABLE") == "ACTIONABLE"]
    elif readiness_choice == "WATCHLIST":
        results = [r for r in strat_results if getattr(r, "setup_status", "ACTIONABLE") == "WATCHLIST"]
    else:
        results = strat_results

    if not results:
        st.info("No stocks currently match the setup criteria. Market may be extended or in consolidation.")
    else:
        unique_symbols = []
        for r in results:
            if r.symbol not in unique_symbols:
                unique_symbols.append(r.symbol)

        current_active = st.session_state.get("active_symbol")
        if not current_active or current_active not in unique_symbols:
            current_active = unique_symbols[0]
            st.session_state["active_symbol"] = current_active

        if layout_mode == "INLINE":
            # MOBILE INLINE VIEW: Compact Horizontal Carousel at the top + Chart & Execution Tiles immediately below
            with st.container(border=True, key="mobile_carousel_box"):
                st.markdown(
                    f"""
                    <div style="display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 6px;">
                        <span style="font-weight: 800; font-size: 0.9em; color: {text_primary};">📋 Setups ({len(results)} Found • 🔥 {act_count} Ready)</span>
                        <span style="font-size: 0.74em; color: {text_secondary};">👈 Swipe to browse</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                with st.container(key="mobile_scroll_row"):
                    m_cols = st.columns(len(results))
                    for i, r in enumerate(results):
                        with m_cols[i]:
                            is_selected = (r.symbol == current_active)
                            selected_style = f"background-color: rgba(56, 189, 248, 0.18); border: 1.5px solid {accent_blue};" if is_selected else f"background-color: {bg_card}; border: 1px solid {border_color};"
                            short_sector = r.sector_name.replace("Nifty ", "").replace("Financial Services", "Finance").replace("Oil & Gas", "Energy").replace("Consumer Durables", "Durables")
                            if not short_sector:
                                short_sector = r.industry[:10]

                            mini_card = f"""
                            <div style="{selected_style} border-radius: 6px; padding: 4px 6px; cursor: pointer; text-align: center; height: 44px; display: flex; flex-direction: column; justify-content: center; box-sizing: border-box;">
                                <div style="font-weight: 800; font-size: 0.82em; color: {text_primary}; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">{i+1}. {r.symbol}</div>
                                <div style="font-size: 0.70em; font-weight: 600; color: {text_secondary}; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; margin-top: 1px;">{short_sector}</div>
                            </div>
                            """
                            with st.container(key=f"m_card_wrap_{r.symbol}_{r.strategy_id}"):
                                render_html_block(mini_card)
                                btn_clicked = st.button(
                                    f"Pick {r.symbol}",
                                    key=f"m_btn_{r.symbol}_{r.strategy_id}",
                                    use_container_width=True,
                                )
                            if btn_clicked:
                                st.session_state["active_symbol"] = r.symbol
                                st.rerun()

            active_r = next((r for r in results if r.symbol == current_active), results[0])
            with st.container(border=True, key="mobile_terminal_box"):
                render_active_stock_view(active_r, df_all, is_dark=is_dark, is_compact=is_compact)

        else:
            # DESKTOP VIEW: Split Screen (Left: Dense Continuous Table Box | Right: Terminal View Box)
            col_table, col_terminal = st.columns([1.12, 1.88], gap="medium")

            with col_table:
                with st.container(border=True, key="table_box_wrap"):
                    st.markdown(
                        f"""
                        <div style="display: flex; justify-content: space-between; align-items: baseline; border-bottom: 1px solid {border_color}; padding-bottom: 6px; margin-bottom: 6px;">
                            <span style="font-weight: 800; font-size: 0.95em; color: {text_primary};">📋 Setups ({len(results)} Found • 🔥 {act_count} Ready)</span>
                            <span style="font-size: 0.74em; color: {text_secondary};">Click row to inspect</span>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                    # Table Header
                    table_header = f"""
                    <div style="background-color: {badge_bg}; border: 1px solid {border_color}; border-radius: 6px; padding: 6px 10px; display: flex; align-items: center; justify-content: space-between; font-size: 0.74em; font-weight: 800; color: {text_secondary}; text-transform: uppercase; letter-spacing: 0.5px; margin-bottom: 2px;">
                        <div style="width: 26%;">Ticker</div>
                        <div style="width: 25%;">Sector</div>
                        <div style="width: 22%;">Stage</div>
                        <div style="width: 13%; text-align: right;">ATR %</div>
                        <div style="width: 14%; text-align: right;">Dist</div>
                    </div>
                    """
                    render_html_block(table_header)

                    for r in results:
                        is_selected = (r.symbol == current_active)
                        selected_style = f"background-color: rgba(56, 189, 248, 0.16) !important; border-left: 4px solid {accent_blue} !important;" if is_selected else f"background-color: {bg_card} !important; border-left: 4px solid transparent !important;"
                        is_act = getattr(r, "setup_status", "ACTIONABLE") == "ACTIONABLE"
                        status_pill = f'<span style="color:#10B981; font-weight:800; font-size:0.75em;">● Ready</span>' if is_act else f'<span style="color:#F59E0B; font-weight:700; font-size:0.75em;">● Base</span>'
                        de_pct = getattr(r, "dist_from_entry_pct", 0.0)
                        dist_color = accent_green if de_pct >= -1.0 else (accent_amber if de_pct >= -2.5 else accent_rose)
                        atr_pct_val = getattr(r, "atr_pct", 0.0)
                        short_sector = r.sector_name.replace("Nifty ", "").replace("Financial Services", "Finance")

                        row_snippet = f"""
                        <div style="{selected_style} border-bottom: 1px solid {border_color}; padding: {'5px 8px' if is_compact else '7px 10px'}; display: flex; align-items: center; justify-content: space-between; font-size: {'0.82em' if is_compact else '0.86em'}; cursor: pointer;">
                            <div style="width: 26%; font-weight: 800; color: {text_primary};">{r.symbol}</div>
                            <div style="width: 25%; color: {text_secondary}; font-size: 0.85em; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">{short_sector}</div>
                            <div style="width: 22%;">{status_pill}</div>
                            <div style="width: 13%; color: {text_secondary}; text-align: right; font-size: 0.85em;">{atr_pct_val:.1f}%</div>
                            <div style="width: 14%; font-weight: 800; color: {dist_color}; text-align: right;">{de_pct:+.1f}%</div>
                        </div>
                        """

                        with st.container(key=f"row_wrap_{r.symbol}_{r.strategy_id}"):
                            render_html_block(row_snippet)
                            row_clicked = st.button(
                                f"Select {r.symbol}",
                                key=f"btn_overlay_{r.symbol}_{r.strategy_id}",
                                use_container_width=True,
                            )

                        if row_clicked:
                            st.session_state["active_symbol"] = r.symbol
                            st.rerun()

            with col_terminal:
                active_r = next((r for r in results if r.symbol == current_active), results[0])
                with st.container(border=True, key="terminal_chart_box"):
                    render_active_stock_view(active_r, df_all, is_dark=is_dark, is_compact=is_compact)

elif "Backtesting Hub" in nav_page:
    # ==========================================
    # VIEW 2: BACKTESTING HUB (BOX MODEL)
    # ==========================================
    with st.container(border=True, key="backtest_main_box"):
        st.markdown(
            f"""
            <div style="display: flex; justify-content: space-between; align-items: baseline; border-bottom: 1px solid {border_color}; padding-bottom: 8px; margin-bottom: 12px; flex-wrap: wrap; gap: 8px;">
                <div>
                    <span style="font-size: {'1.15em' if is_compact else '1.35em'}; font-weight: 900; color: {text_primary};">📈 8.5-Year Systematic Simulation Hub</span>
                    <div style="font-size: 0.8em; color: {text_secondary}; margin-top: 2px;">2018 – Present • 50 EMA vs 200 EMA Systematic Simulation</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        col_bt1, col_bt2 = st.columns([2.5, 1.0])
        with col_bt1:
            bt_strat = st.selectbox(
                "Select Backtest Strategy",
                options=["200_EMA", "50_EMA", "COMBINED"],
                format_func=lambda x: "Combined Portfolio (50 EMA + 200 EMA)" if x == "COMBINED" else STRATEGIES[x].name,
                key="bt_strat_select",
                label_visibility="collapsed",
            )
        with col_bt2:
            run_bt_btn = st.button("🔄 Run Simulation", type="primary", use_container_width=True)

        if run_bt_btn:
            with st.spinner("Simulating multi-stock trades across 8.5 years of historical candles..."):
                summary, trades_df = run_full_backtest(df_all, strategy_id=bt_strat)
                st.session_state["bt_summary"] = summary
                st.session_state["bt_trades"] = trades_df

        if st.session_state.get("bt_summary"):
            s = st.session_state["bt_summary"]
            t = st.session_state["bt_trades"]

            # 4 KPI Metrics in Box container
            kpi_metrics_html = f"""
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: 8px; margin-top: 10px; margin-bottom: 14px;">
                <div style="background-color: {bg_card}; border: 1.5px solid {accent_blue}; border-radius: 8px; padding: {'8px 10px' if is_compact else '10px 14px'};">
                    <div style="font-size: 0.72em; font-weight: 800; color: {accent_blue}; text-transform: uppercase;">Total Trades</div>
                    <div style="font-size: {'1.2em' if is_compact else '1.4em'}; font-weight: 900; color: {text_primary}; margin-top: 2px;">{s.total_trades}</div>
                    <div style="font-size: 0.72em; color: {text_secondary};">8.5-Year History</div>
                </div>
                <div style="background-color: {bg_card}; border: 1.5px solid {accent_green}; border-radius: 8px; padding: {'8px 10px' if is_compact else '10px 14px'};">
                    <div style="font-size: 0.72em; font-weight: 800; color: {accent_green}; text-transform: uppercase;">Win Rate</div>
                    <div style="font-size: {'1.2em' if is_compact else '1.4em'}; font-weight: 900; color: {accent_green}; margin-top: 2px;">{s.win_rate_pct}%</div>
                    <div style="font-size: 0.72em; color: {text_secondary};">{s.winning_trades}W / {s.losing_trades}L</div>
                </div>
                <div style="background-color: {bg_card}; border: 1.5px solid {accent_green}; border-radius: 8px; padding: {'8px 10px' if is_compact else '10px 14px'};">
                    <div style="font-size: 0.72em; font-weight: 800; color: {accent_green}; text-transform: uppercase;">Net Realized R</div>
                    <div style="font-size: {'1.2em' if is_compact else '1.4em'}; font-weight: 900; color: {text_primary}; margin-top: 2px;">+{s.net_r:,.1f} R</div>
                    <div style="font-size: 0.72em; color: {accent_green}; font-weight: 700;">₹{s.net_pnl:,.0f} Net PnL</div>
                </div>
                <div style="background-color: {bg_card}; border: 1.5px solid {accent_amber}; border-radius: 8px; padding: {'8px 10px' if is_compact else '10px 14px'};">
                    <div style="font-size: 0.72em; font-weight: 800; color: {accent_amber}; text-transform: uppercase;">Profit Factor</div>
                    <div style="font-size: {'1.2em' if is_compact else '1.4em'}; font-weight: 900; color: {accent_amber}; margin-top: 2px;">{s.profit_factor}</div>
                    <div style="font-size: 0.72em; color: {text_secondary};">Max DD: {s.max_drawdown_r}R</div>
                </div>
            </div>
            """
            render_html_block(kpi_metrics_html)

            with st.container(border=True):
                st.markdown(f"<div style='font-weight: 800; font-size: 0.95em; color: {text_primary}; margin-bottom: 6px;'>📊 Cumulative Performance (Equity Curve)</div>", unsafe_allow_html=True)
                fig = go.Figure()
                fig.add_trace(go.Scatter(x=t["ExitDate"], y=t["CumR"], mode="lines", name="Cumulative R", line=dict(color=accent_green, width=2.5)))
                fig.update_layout(
                    template="plotly_dark" if is_dark else "plotly_white",
                    paper_bgcolor=bg_main,
                    plot_bgcolor=bg_card,
                    margin=dict(l=20, r=20, t=20, b=20),
                    height=360 if is_compact else 440,
                    xaxis_title="Date",
                    yaxis_title="Realized R-Multiple",
                    hovermode="x unified",
                )
                st.plotly_chart(fig, use_container_width=True)

            with st.container(border=True):
                col_th1, col_th2 = st.columns([1.5, 1.0])
                with col_th1:
                    st.markdown(f"<div style='font-weight: 800; font-size: 0.95em; color: {text_primary};'>📜 Historical Trade Log</div>", unsafe_allow_html=True)
                with col_th2:
                    search_sym = st.text_input("Filter by Symbol", "", placeholder="e.g. HAL, DIXON, RELIANCE", label_visibility="collapsed").strip().upper()
                display_df = t if not search_sym else t[t["Symbol"].str.contains(search_sym)]
                st.dataframe(
                    display_df[["Symbol", "Strategy", "Grade", "EntryDate", "EntryPrice", "ExitDate", "ExitPrice", "Quantity", "RealizedR", "RealizedPnL", "ExitReason"]],
                    use_container_width=True,
                    height=320,
                )
        else:
            st.info("Click 'Run Simulation' above to simulate 8.5 years of trades in real-time.")

elif "All Sectors Detail" in nav_page:
    # ==========================================
    # VIEW 3: ALL SECTORS DETAIL (BOX MODEL)
    # ==========================================
    with st.container(border=True, key="sectors_main_box"):
        pure_sectors_list = [
            s for s in sector_regimes.values()
            if s.symbol not in BROAD_MARKET_SYMBOLS and s.symbol.replace("^", "") not in BROAD_MARKET_SYMBOLS
        ]
        broad_market_list = [
            s for s in sector_regimes.values()
            if s.symbol in BROAD_MARKET_SYMBOLS or s.symbol.replace("^", "") in BROAD_MARKET_SYMBOLS
        ]

        st.markdown(
            f"""
            <div style="border-bottom: 1px solid {border_color}; padding-bottom: 8px; margin-bottom: 12px;">
                <span style="font-size: {'1.15em' if is_compact else '1.35em'}; font-weight: 900; color: {text_primary};">📊 Sectoral & Thematic Indices ({len(pure_sectors_list)} Sectors)</span>
                <div style="font-size: 0.8em; color: {text_secondary}; margin-top: 2px;">Ranked by momentum relative to 50 EMA:</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        for s in sorted(pure_sectors_list, key=lambda x: x.pct_from_50_dema, reverse=True):
            st_color = accent_green if s.is_above_50_dema else (accent_amber if s.is_above_200_ema else accent_rose)
            render_html_block(
                f"""
                <div style="background-color: {bg_card}; border-left: 5px solid {st_color}; border: 1px solid {border_color}; border-left-width: 5px; padding: {'8px 12px' if is_compact else '12px 16px'}; margin-bottom: 6px; border-radius: 8px;">
                    <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 4px;">
                        <span style="font-weight: 800; font-size: {'0.95em' if is_compact else '1.05em'}; color: {text_primary};">{s.index_name} <span style="font-weight: 500; color: {text_secondary}; font-size: 0.85em;">({s.symbol})</span></span>
                        <span style="font-weight: 800; color: {st_color}; font-size: 0.9em;">{s.pct_from_50_dema:+.1f}% vs 50 EMA</span>
                    </div>
                    <div style="font-size: 0.8em; color: {text_secondary}; margin-top: 3px;">
                        Close: ₹{s.close:,.2f} • 50 EMA: ₹{s.dema_50:,.2f} • 200 EMA: ₹{s.ema_200:,.2f} ({s.pct_from_200_ema:+.1f}%) • State: <b style="color: {st_color};">{s.trend_state}</b>
                    </div>
                </div>
                """
            )

        if broad_market_list:
            st.markdown(
                f"""
                <div style="border-bottom: 1px solid {border_color}; padding-bottom: 8px; margin-top: 20px; margin-bottom: 12px;">
                    <span style="font-size: {'1.15em' if is_compact else '1.35em'}; font-weight: 900; color: {text_primary};">🏛️ Broad Market Benchmarks ({len(broad_market_list)} Indices)</span>
                    <div style="font-size: 0.8em; color: {text_secondary}; margin-top: 2px;">Market-cap universe health (Large, Mid, Small, Banking, VIX):</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            for s in sorted(broad_market_list, key=lambda x: x.pct_from_50_dema, reverse=True):
                st_color = accent_green if s.is_above_50_dema else (accent_amber if s.is_above_200_ema else accent_rose)
                render_html_block(
                    f"""
                    <div style="background-color: {bg_card}; border-left: 5px solid {st_color}; border: 1px solid {border_color}; border-left-width: 5px; padding: {'8px 12px' if is_compact else '12px 16px'}; margin-bottom: 6px; border-radius: 8px;">
                        <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 4px;">
                            <span style="font-weight: 800; font-size: {'0.95em' if is_compact else '1.05em'}; color: {text_primary};">{s.index_name} <span style="font-weight: 500; color: {text_secondary}; font-size: 0.85em;">({s.symbol})</span></span>
                            <span style="font-weight: 800; color: {st_color}; font-size: 0.9em;">{s.pct_from_50_dema:+.1f}% vs 50 EMA</span>
                        </div>
                        <div style="font-size: 0.8em; color: {text_secondary}; margin-top: 3px;">
                            Close: ₹{s.close:,.2f} • 50 EMA: ₹{s.dema_50:,.2f} • 200 EMA: ₹{s.ema_200:,.2f} ({s.pct_from_200_ema:+.1f}%) • State: <b style="color: {st_color};">{s.trend_state}</b>
                        </div>
                    </div>
                    """
                )

elif "Runbook" in nav_page:
    # ==========================================
    # VIEW 4: TRADING RUNBOOK & PLAYBOOK (BOX MODEL)
    # ==========================================
    card_p = "10px 12px" if is_compact else "14px 18px"
    title_sz = "1.15em" if is_compact else "1.35em"
    sub_sz = "0.78em" if is_compact else "0.84em"
    body_sz = "0.82em" if is_compact else "0.88em"

    with st.container(border=True, key="runbook_header_box"):
        render_html_block(
            f"""
            <div style="display: flex; justify-content: space-between; align-items: baseline; flex-wrap: wrap; gap: 8px;">
                <div>
                    <div style="font-size: {title_sz}; font-weight: 900; color: {text_primary};">📖 AVP Trading Runbook & Execution Playbook</div>
                    <div style="font-size: {sub_sz}; color: {text_secondary}; margin-top: 2px;">Systematic Rules, Empirical Journal Findings & Daily Execution SOP • Built for 30-Trade Block Discipline</div>
                </div>
                <span class="sector-pill pill-blue">Live SOP • v{APP_VERSION}</span>
            </div>
            """
        )

    # SECTION 1: PRE-TRADE GATEKEEPER & POSITION SIZING
    with st.container(border=True, key="runbook_gatekeeper_box"):
        render_html_block(
            f"""
            <div style="border-bottom: 1px solid {border_color}; padding-bottom: 6px; margin-bottom: 10px;">
                <span style="font-weight: 800; font-size: {'0.98em' if is_compact else '1.08em'}; color: {text_primary};">1. Market Regime & Dynamic Risk Scaling (Before Placing Any Order)</span>
            </div>
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 10px;">
                <div style="background-color: {bg_subcard}; border: 1px solid {border_color}; border-left: 4px solid {accent_green}; border-radius: 8px; padding: {card_p};">
                    <div style="font-weight: 800; color: {accent_green}; font-size: {body_sz}; margin-bottom: 4px;">🟢 Gatekeeper Regime Check</div>
                    <div style="font-size: {body_sz}; color: {text_secondary}; line-height: 1.45;">
                        • <b style="color:{text_primary};">PASS (8–10):</b> Indices cleanly above 50 EMA. Deploy full planned 1R.<br/>
                        • <b style="color:{text_primary};">CAUTION (5–7):</b> Market near MAs. Favor <b style="color:{accent_green};">Grade A+ Confirmed Higher-Low</b> setups only.<br/>
                        • <b style="color:{text_primary};">BLOCK (0–4):</b> Below 200 EMA. Pause new breakouts.
                    </div>
                </div>
                <div style="background-color: {bg_subcard}; border: 1px solid {border_color}; border-left: 4px solid {accent_amber}; border-radius: 8px; padding: {card_p};">
                    <div style="font-weight: 800; color: {accent_amber}; font-size: {body_sz}; margin-bottom: 4px;">⚖️ Extended-Market 50% Risk Rule</div>
                    <div style="font-size: {body_sz}; color: {text_secondary}; line-height: 1.45;">
                        • When Nifty moves rapidly (e.g. +10–15% in ~10 days) and sectors are stretched above 50 EMA, <b style="color:{text_primary};">cut 1R to 50%</b>.<br/>
                        • Log the actual budgeted risk in <code style="color:{accent_blue};">Planned 1R</code> (e.g., ₹2,000 → ₹1,000) so R-Multiples stay exact.
                    </div>
                </div>
                <div style="background-color: {bg_subcard}; border: 1px solid {border_color}; border-left: 4px solid {accent_blue}; border-radius: 8px; padding: {card_p};">
                    <div style="font-weight: 800; color: {accent_blue}; font-size: {body_sz}; margin-bottom: 4px;">🧭 Sector Tailwind Filter</div>
                    <div style="font-size: {body_sz}; color: {text_secondary}; line-height: 1.45;">
                        • Prioritize stocks whose parent sector index is <b style="color:{accent_green};">Above 50 EMA</b> in Sector Radar.<br/>
                        • Avoid buying weak sectors lagging below 200 EMA even if an individual chart looks tight.
                    </div>
                </div>
            </div>
            """
        )

    # SECTION 2: STRATEGY PLAYBOOK (200 EMA vs 50 EMA vs MARUBOZU BENCHMARK)
    with st.container(border=True, key="runbook_strategies_box"):
        render_html_block(
            f"""
            <div style="border-bottom: 1px solid {border_color}; padding-bottom: 6px; margin-bottom: 10px;">
                <span style="font-weight: 800; font-size: {'0.98em' if is_compact else '1.08em'}; color: {text_primary};">2. Strategy Definitions & Setup Criteria</span>
            </div>
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 10px;">
                <div style="background-color: {bg_subcard}; border: 1.5px solid {accent_blue}; border-radius: 8px; padding: {card_p};">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
                        <span style="font-weight: 900; color: {text_primary}; font-size: {'0.95em' if is_compact else '1.02em'};">🛡️ 200 EMA Pullback</span>
                        <span class="sector-pill pill-blue" style="margin:0;">Core • 1R = ₹2,000*</span>
                    </div>
                    <div style="font-size: {body_sz}; color: {text_secondary}; line-height: 1.5;">
                        • <b style="color:{text_primary};">Leader Filter:</b> True 52W/ATH active within last 180 bars.<br/>
                        • <b style="color:{text_primary};">Pullback Zone:</b> Tests within <b>±2.0%</b> of rising 200 EMA.<br/>
                        • <b style="color:{text_primary};">VCP Base:</b> Tight 4–12 bar base (range <b>≤ 7%</b>).<br/>
                        • <b style="color:{text_primary};">Grade A+:</b> Higher-Low pivot after <b>≥ 4%</b> initial bounce.<br/>
                        • <b style="color:{text_primary};">Block 2 Live Edge:</b> 50.0% win rate on intended entries; ~4.0d avg loss cut.
                    </div>
                </div>
                <div style="background-color: {bg_subcard}; border: 1.5px solid {accent_amber}; border-radius: 8px; padding: {card_p};">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
                        <span style="font-weight: 900; color: {text_primary}; font-size: {'0.95em' if is_compact else '1.02em'};">🔥 50 EMA Pullback</span>
                        <span class="sector-pill pill-blue" style="margin:0;">Trial • 1R = ₹1,000</span>
                    </div>
                    <div style="font-size: {body_sz}; color: {text_secondary}; line-height: 1.5;">
                        • <b style="color:{text_primary};">Leader Filter:</b> Active ATH momentum within 180 bars.<br/>
                        • <b style="color:{text_primary};">Pullback Zone:</b> Tighter <b>±1.5%</b> kiss of 50 EMA.<br/>
                        • <b style="color:{text_primary};">VCP Base:</b> Fast 3–8 bar base (range <b>≤ 7%</b>).<br/>
                        • <b style="color:{text_primary};">Grade A+:</b> Higher-Low pivot after <b>≥ 3%</b> reaction bounce.<br/>
                        • <b style="color:{text_primary};">Trial Rule:</b> Keep at ₹1k risk & enter only after 10:15 AM until 30-trade sample proves positive expectancy.
                    </div>
                </div>
                <div style="background-color: {bg_subcard}; border: 1.5px solid {accent_green}; border-radius: 8px; padding: {card_p};">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
                        <span style="font-weight: 900; color: {text_primary}; font-size: {'0.95em' if is_compact else '1.02em'};">⚡ 200 EMA + Marubozu</span>
                        <span class="sector-pill pill-green" style="margin:0;">1.67 PF Backtest</span>
                    </div>
                    <div style="font-size: {body_sz}; color: {text_secondary}; line-height: 1.5;">
                        • <b style="color:{text_primary};">Setup:</b> 200 EMA support test → Higher Low pivot (T2 &gt; T1).<br/>
                        • <b style="color:{text_primary};">Signal Candle:</b> Bullish bar (≥0.5× ATR) with <b>wick ≤ 5%–10%</b>.<br/>
                        • <b style="color:{text_primary};">Execution:</b> Buy above Signal High (+₹0.05) within 3 bars.<br/>
                        • <b style="color:{text_primary};">Risk/Reward:</b> SL = <b>1.0 ATR</b> | Target = <b>2.0 ATR</b> (1:2 fixed).<br/>
                        • <b style="color:{text_primary};">8.5Y Empirical Stat:</b> ≤5% wick → 45.7% WR (1.67 PF); ≤10% wick → 39.9% WR (+104.9R).
                    </div>
                </div>
            </div>
            """
        )

    # SECTION 3: EMPIRICAL RULES FROM JOURNAL AUTOPSY (NON-NEGOTIABLE GUARDRAILS)
    with st.container(border=True, key="runbook_rules_box"):
        render_html_block(
            f"""
            <div style="border-bottom: 1px solid {border_color}; padding-bottom: 6px; margin-bottom: 10px;">
                <span style="font-weight: 800; font-size: {'0.98em' if is_compact else '1.08em'}; color: {text_primary};">3. Non-Negotiable Execution Guardrails (Learned from MasterJournal Autopsy)</span>
            </div>
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 10px;">
                <div style="background-color: {bg_subcard}; border: 1px solid {border_color}; border-top: 3px solid {accent_rose}; border-radius: 8px; padding: {card_p};">
                    <div style="font-weight: 800; color: {accent_rose}; font-size: {body_sz}; margin-bottom: 4px;">⏰ Rule #1: Wait Until 10:00–10:15 AM</div>
                    <div style="font-size: {body_sz}; color: {text_secondary}; line-height: 1.45;">
                        Block 2 journal audit showed a stark split:<br/>
                        • <b style="color:{accent_rose};">Before 10:00 AM (09:19–09:59):</b> 0W / 7L (<b>0.0% WR</b>, -₹9,948).<br/>
                        • <b style="color:{accent_green};">After 10:00 AM (10:23–15:02):</b> 7W / 5L (<b>58.3% WR</b>, +₹2,300+ realized + runners).<br/>
                        <i>Let opening noise settle before firing GTT/limit entries.</i>
                    </div>
                </div>
                <div style="background-color: {bg_subcard}; border: 1px solid {border_color}; border-top: 3px solid {accent_amber}; border-radius: 8px; padding: {card_p};">
                    <div style="font-weight: 800; color: {accent_amber}; font-size: {body_sz}; margin-bottom: 4px;">🛑 Rule #2: 2-Strike Cooldown per Stock</div>
                    <div style="font-size: {body_sz}; color: {text_secondary}; line-height: 1.45;">
                        If a stock stops you out twice within 30 days, <b style="color:{text_primary};">ban it for 30 days</b>.<br/>
                        • Prevents chop/revenge loops (e.g., 3 repeat losses on the same name cost -3.02R in Block 2 50 EMA).
                    </div>
                </div>
                <div style="background-color: {bg_subcard}; border: 1px solid {border_color}; border-top: 3px solid {accent_green}; border-radius: 8px; padding: {card_p};">
                    <div style="font-weight: 800; color: {accent_green}; font-size: {body_sz}; margin-bottom: 4px;">💰 Rule #3: +1.5R Breakeven & +2.0R 50% Lock</div>
                    <div style="font-size: {body_sz}; color: {text_secondary}; line-height: 1.45;">
                        • At <b style="color:{text_primary};">+1.5R peak</b>: Ratchet Stop-Loss to entry (eliminated Round-Trip Failures: <b>3 → 0</b> from Block 1 to Block 2).<br/>
                        • At <b style="color:{text_primary};">+2.0R target</b>: Book <b>50%</b> and trail the remaining runner on the strategy EMA close.
                    </div>
                </div>
                <div style="background-color: {bg_subcard}; border: 1px solid {border_color}; border-top: 3px solid {accent_blue}; border-radius: 8px; padding: {card_p};">
                    <div style="font-weight: 800; color: {accent_blue}; font-size: {body_sz}; margin-bottom: 4px;">✂️ Rule #4: Fast Cut & Tail-Loss Cap</div>
                    <div style="font-size: {body_sz}; color: {text_secondary}; line-height: 1.45;">
                        • Block 2 cut loser hold time from <b>18.0d → 4.0d</b>. Never hold dead bases.<br/>
                        • Keep single-trade tail risk capped near <b>1.0R–1.2R</b> (avoiding -2.3R overnight gap hits).<br/>
                        • Cutting early and cleanly re-entering next day when structure re-confirms is valid & profitable.
                    </div>
                </div>
            </div>
            """
        )

    # SECTION 4: POST-TRADE JOURNALING & WEEKLY SYNC SOP
    with st.container(border=True, key="runbook_sop_box"):
        render_html_block(
            f"""
            <div style="border-bottom: 1px solid {border_color}; padding-bottom: 6px; margin-bottom: 10px;">
                <span style="font-weight: 800; font-size: {'0.98em' if is_compact else '1.08em'}; color: {text_primary};">4. Broker Sync & MasterJournal Workflow (D:\\TradingJournal\\MasterJournal.xlsx)</span>
            </div>
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 10px;">
                <div style="background-color: {bg_subcard}; border: 1px solid {border_color}; border-radius: 8px; padding: {card_p};">
                    <div style="font-weight: 800; color: {accent_blue}; font-size: {body_sz}; margin-bottom: 6px;">Step A — Sync Dhan Executions</div>
                    <div style="font-size: {body_sz}; color: {text_secondary}; line-height: 1.5;">
                        1. Run <code style="color:{accent_blue};">DhanTradingJournal.exe</code> and pick <b>Option 1</b> (Sync Trades) or <b>Option 5</b> (Full Run).<br/>
                        2. Enter your daily Dhan access token when prompted (Client ID is saved via <code style="color:{accent_blue};">DHAN_CLIENT_ID</code>).<br/>
                        3. FIFO matcher aggregates partial exits automatically by <code style="color:{accent_blue};">TradeId</code> while keeping all manual tags safe.
                    </div>
                </div>
                <div style="background-color: {bg_subcard}; border: 1px solid {border_color}; border-radius: 8px; padding: {card_p};">
                    <div style="font-weight: 800; color: {accent_green}; font-size: {body_sz}; margin-bottom: 6px;">Step B — Tag 4 Clean Fields in MatchedTrades</div>
                    <div style="font-size: {body_sz}; color: {text_secondary}; line-height: 1.5;">
                        • <b>Trade Type:</b> <code style="color:{text_primary};">Swing</code> or <code style="color:{text_primary};">Positional</code><br/>
                        • <b>Strategy:</b> <code style="color:{text_primary};">200 EMA</code>, <code style="color:{text_primary};">50 EMA</code>, or <code style="color:{text_primary};">200 WEMA</code><br/>
                        • <b>Block:</b> <code style="color:{text_primary};">Block 1</code>, <code style="color:{text_primary};">Block 2</code>, <code style="color:{text_primary};">Block 3</code>... (30-trade cycles)<br/>
                        • <b>Planned 1R:</b> Actual ₹ risk budgeted (e.g., 1000, 2000, or half-risk) — <code style="color:{text_primary};">R-Multiple</code> auto-computes.
                    </div>
                </div>
                <div style="background-color: {bg_subcard}; border: 1px solid {border_color}; border-radius: 8px; padding: {card_p};">
                    <div style="font-weight: 800; color: {accent_amber}; font-size: {body_sz}; margin-bottom: 6px;">Step C — Review Segregated Matrix & Autopsy</div>
                    <div style="font-size: {body_sz}; color: {text_secondary}; line-height: 1.5;">
                        1. Run <b>Option 4</b> (Swing) / <b>Option 12</b> (Positional) in the console app.<br/>
                        2. Compare blocks & strategies side-by-side in the unified <code style="color:{accent_blue};">Stats</code> tab (Win Rate, Profit Factor, True Net R, Expectancy).<br/>
                        3. Inspect MAE/MFE & round-trip diagnostics in <code style="color:{accent_blue};">TradeReview - Swing B1 / B2 (200) / B2 (50)</code>.
                    </div>
                </div>
            </div>
            """
        )
