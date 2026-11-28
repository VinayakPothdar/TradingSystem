"""
AVP Swing Intelligence — Modern Quantitative Trading Terminal
Clean UI with Dynamic Theme Switcher (🌙 Dark / ☀️ Light).
- Sector Radar:
  Line 1: Top 3 Leading Sectors Today (vs 50 DEMA)
  Line 2: Sectors Above 50 DEMA (Short-Term Momentum)
  Line 3: Sectors Above 200 EMA (Long-Term Bullish Trend)
- Minimalist Header with Gatekeeper Market Regime
- Live Scanner: 50 DEMA (₹1k Risk) & 200 EMA (₹2k Risk)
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
from engine.data import load_all_candles
from engine.gatekeeper import (
    BROAD_MARKET_SYMBOLS,
    compute_gatekeeper_score,
    get_all_sector_regimes,
    get_sector_leaderboard,
)
from engine.scanner import export_scan_to_json, run_full_scan
from engine.telegram import format_telegram_digest, send_telegram_message

APP_VERSION = "9.0"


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

# --- THEME CONTROLLER ---
col_head_left, col_theme = st.columns([4, 1])
with col_theme:
    selected_theme = st.radio(
        "Theme",
        options=["🌙 Dark", "☀️ Light"],
        horizontal=True,
        label_visibility="collapsed",
        key="theme_toggle",
    )

is_dark = selected_theme == "🌙 Dark"

# Dynamic CSS Injection for Theme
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

st.markdown(
    f"""
    <style>
    .stApp {{
        background-color: {bg_main};
        color: {text_primary};
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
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
        border-radius: 12px;
        padding: 16px 20px;
        margin-bottom: 20px;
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
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(ttl=1800)
def get_cached_candles(version: str):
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

# --- MINIMALIST HEADER ---
status_badge_color = accent_green if gatekeeper.status == "PASS" else (accent_amber if gatekeeper.status == "CAUTION" else accent_rose)
with col_head_left:
    render_html_block(
        f"""
        <div class="top-header-bar">
            <div>
                <span class="brand-title">📈 AVP SWING INTELLIGENCE</span>
                <div class="brand-subtitle">ATH & DEMA Quantitative Terminal • 50 DEMA (₹1k Risk) | 200 EMA (₹2k Risk) • Data As-Of: <b style="color:{text_primary};">{latest_date_str}</b></div>
            </div>
            <div>
                <div style="display: inline-block; background-color: {badge_bg}; border: 1.5px solid {status_badge_color}; border-radius: 20px; padding: 4px 14px; font-weight: 700; font-size: 0.88em; color: {status_badge_color};">
                    ● Market: {gatekeeper.status} ({gatekeeper.score}/10)
                </div>
            </div>
        </div>
        """
    )

with st.expander("ℹ️ What does the Gatekeeper Score mean?"):
    st.markdown(
        """
        **The Gatekeeper is your Macro Market Traffic Light.**
        * Over **70% of individual stock breakouts fail** when the broad market (Nifty 50 & Nifty Midcap) is falling below its moving averages.
        * **🟢 PASS (8–10)**: Broad indices are cleanly above 50 DEMA. Full risk deployment.
        * **🟡 CAUTION (5–7)**: Market is pulling back near moving averages. Deploy selectively—favor **Grade A+ Confirmed Higher-Low** setups only.
        * **🔴 BLOCK (0–4)**: Market is broken below 200 EMA. Pause opening new breakout trades.
        """
    )

# --- SECTOR RADAR (LINE 1: TOP 3, LINE 2: ABOVE 50 DEMA, LINE 3: ABOVE 200 EMA) ---
top_3_html = ""
ranks = ["🥇", "🥈", "🥉"]
for i, s in enumerate(top_3_sectors):
    top_3_html += f'<div class="leader-badge">{ranks[i]} {s.index_name} <span style="color:{accent_green}; margin-left:4px;">{s.pct_from_50_dema:+.1f}%</span></div>'

above_50_pills = "".join([f'<span class="sector-pill pill-green">🟢 {s.index_name} ({s.pct_from_50_dema:+.1f}%)</span>' for s in sectors_above_50])
above_200_pills = "".join([f'<span class="sector-pill pill-blue">🔵 {s.index_name} ({s.pct_from_200_ema:+.1f}%)</span>' for s in sectors_above_200])

render_html_block(
    f"""
    <div class="sector-radar-box">
        <div class="radar-title">🔥 Leading Sectors Today (Top 3 vs 50 DEMA)</div>
        <div style="margin-bottom: 12px;">{top_3_html}</div>
        <div style="font-size: 0.85em; font-weight: 700; color: {text_primary}; margin-bottom: 4px;">🟢 Sectors Above 50 DEMA (Short-Term Momentum):</div>
        <div style="margin-bottom: 10px;">{above_50_pills if above_50_pills else '<span style="color:' + text_secondary + '; font-size:0.85em;">None currently</span>'}</div>
        <div style="font-size: 0.85em; font-weight: 700; color: {text_primary}; margin-bottom: 4px;">🔵 Sectors Above 200 EMA (Long-Term Bullish Trend):</div>
        <div>{above_200_pills if above_200_pills else '<span style="color:' + text_secondary + '; font-size:0.85em;">None currently</span>'}</div>
    </div>
    """
)

# --- TABS ---
tab1, tab2, tab3 = st.tabs(["🔍 Live Scanner", "📈 Backtesting Hub", "🛡️ All Sectors Detail"])

# ==========================================
# TAB 1: LIVE SCANNER
# ==========================================
with tab1:
    col_c1, col_c2, col_c3 = st.columns([1.3, 1, 0.7])
    with col_c1:
        selected_strategy = st.selectbox(
            "Strategy Filter",
            options=["50_DEMA", "COMBINED", "200_EMA"],
            format_func=lambda x: {
                "50_DEMA": "🔥 50 DEMA High-Momentum (1R = ₹1,000 Risk)",
                "COMBINED": "⚡ All Setups (50 DEMA + 200 EMA)",
                "200_EMA": "🛡️ 200 EMA Deep Value (1R = ₹2,000 Risk)",
            }[x],
            key="strat_filter_box",
        )
    with col_c2:
        grade_filter = st.radio(
            "Quality Filter",
            options=["ALL", "APLUS_ONLY"],
            format_func=lambda x: "All Valid Setups" if x == "ALL" else "⭐ Confirmed A+ Only",
            horizontal=True,
            key="grade_filter_box",
        )
    with col_c3:
        send_tg = st.checkbox("📱 Push to TG", value=False)
        run_scan_btn = st.button("🚀 Run Live Scan", use_container_width=True, type="primary")

    if "scan_results" not in st.session_state or run_scan_btn:
        with st.spinner("Scanning Nifty 500 stocks across 52W Leaders, DEMA pullbacks & Sectors..."):
            strat_arg = None if selected_strategy == "COMBINED" else selected_strategy
            raw_results = run_full_scan(df_all, strategy_id=strat_arg)
            st.session_state["scan_results"] = raw_results

            if send_tg and raw_results:
                msg = format_telegram_digest(raw_results, gatekeeper)
                send_telegram_message(msg)
                st.success("Alert sent to Telegram!")

    results = st.session_state.get("scan_results", [])

    if selected_strategy in ["50_DEMA", "200_EMA"]:
        results = [r for r in results if r.strategy_id == selected_strategy]

    if grade_filter == "APLUS_ONLY":
        results = [r for r in results if getattr(r, "grade", "A") == "A+"]

    if not results:
        st.info("No stocks currently match the setup criteria. Market may be extended or in consolidation.")
    else:
        # Deduplicate symbols for selection list
        unique_symbols = []
        for r in results:
            if r.symbol not in unique_symbols:
                unique_symbols.append(r.symbol)

        current_active = st.session_state.get("active_symbol")
        if not current_active or current_active not in unique_symbols:
            current_active = unique_symbols[0]
            st.session_state["active_symbol"] = current_active

        # Split-Screen Layout: Left Screener List (40%), Right Interactive Terminal (60%)
        col_list, col_terminal = st.columns([1.15, 1.85], gap="large")

        with col_list:
            st.markdown(f"#### 📋 Active Setups ({len(results)} Found)")
            st.caption("Click any stock card to inspect chart and trade plan:")

            for r in results:
                is_selected = (r.symbol == current_active)
                selected_border = f"border: 2px solid {accent_blue}; box-shadow: 0 0 10px rgba(56, 189, 248, 0.25);" if is_selected else f"border: 1px solid {border_color};"
                card_bg = bg_subcard if is_selected else bg_card
                
                short_grade = "🟢 A+ Confirmed" if r.grade == "A+" else "🟡 Grade A"
                dist_label = f"{r.dist_from_ma_pct:+.1f}% vs {r.strategy_name[:7]}"
                
                card_snippet = f"""
                <div style="background-color: {card_bg}; {selected_border} border-radius: 10px; padding: 12px 14px; margin-bottom: 8px;">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px;">
                        <div>
                            <span style="font-weight: 800; font-size: 1.15em; color: {text_primary};">{r.symbol}</span>
                            <span style="font-size: 0.8em; color: {accent_blue}; font-weight: 600; margin-left: 6px;">● {r.industry}</span>
                        </div>
                        <div>
                            <span class="{'grade-badge-aplus' if r.grade == 'A+' else 'grade-badge-a'}">{short_grade}</span>
                        </div>
                    </div>
                    <div style="display: flex; justify-content: space-between; align-items: center; font-size: 0.84em; color: {text_secondary}; margin-top: 4px;">
                        <span>Close: <b style="color: {text_primary};">₹{r.current_price:,.1f}</b> ({dist_label})</span>
                        <span style="background-color: {badge_bg}; border: 1px solid {badge_border}; padding: 2px 8px; border-radius: 12px; font-weight: 600; color: {text_primary}; font-size: 0.82em;">Respect: {r.respect_score_pct:.0f}%</span>
                    </div>
                    <div style="display: flex; justify-content: space-between; align-items: center; font-size: 0.82em; color: {text_secondary}; margin-top: 6px;">
                        <span>Buy: <b style="color: {accent_green};">₹{r.entry_price:,.1f}</b> • SL: <b style="color: {accent_rose};">₹{r.stop_loss_price:,.1f}</b></span>
                        <span style="color: {accent_amber}; font-weight: 700;">{r.quantity} shares ({r.strategy_name[:7]})</span>
                    </div>
                </div>
                """
                render_html_block(card_snippet)
                if st.button(f"🔍 Inspect {r.symbol} ({r.strategy_name[:7]})", key=f"btn_sel_{r.symbol}_{r.strategy_id}", use_container_width=True):
                    st.session_state["active_symbol"] = r.symbol
                    st.rerun()

        # Active Stock in Right Pane
        active_r = next((r for r in results if r.symbol == current_active), results[0])
        stock_candles = df_all[df_all["Symbol"] == active_r.symbol].sort_values("Date").reset_index(drop=True)

        with col_terminal:
            # Command Bar Header
            c_head1, c_head2 = st.columns([2.2, 1.2])
            with c_head1:
                header_info = f"""
                <div style="display: flex; align-items: baseline; gap: 8px;">
                    <span style="font-size: 1.8em; font-weight: 900; color: {text_primary};">{active_r.symbol}</span>
                    <span style="font-size: 1.15em; font-weight: 700; color: {accent_green};">₹{active_r.current_price:,.2f}</span>
                    <span style="font-size: 0.85em; color: {text_secondary};">({active_r.dist_from_ma_pct:+.1f}% from {active_r.strategy_name})</span>
                </div>
                <div style="font-size: 0.85em; color: {text_secondary}; margin-top: 2px;">
                    Sector: <b style="color: {text_primary};">{active_r.sector_name}</b> ({active_r.sector_status_label}) • Industry: <b>{active_r.industry}</b>
                </div>
                """
                render_html_block(header_info)
            with c_head2:
                tv_url = f"https://in.tradingview.com/chart/?symbol=NSE:{active_r.symbol}"
                st.link_button("↗ Open in TradingView", tv_url, use_container_width=True, type="secondary")

            # 5-Point Institutional Quality Audit Checklist
            check_pills = f"""
            <div style="display: flex; flex-wrap: wrap; gap: 6px; margin: 10px 0 12px 0;">
                <span class="sector-pill pill-green">✅ 52W Leader ({active_r.bars_since_ath}d ago)</span>
                <span class="sector-pill pill-green">✅ Golden Trend (50 DEMA > 200 EMA)</span>
                <span class="sector-pill pill-green">✅ Sector Tailwind</span>
                <span class="sector-pill pill-green">✅ VCP Base ({active_r.base_range_pct:.1f}%)</span>
                <span class="sector-pill {'pill-green' if active_r.grade == 'A+' else 'pill-blue'}">{'✅ A+ Confirmed Higher-Low' if active_r.grade == 'A+' else '🟡 Grade A Base'}</span>
            </div>
            """
            render_html_block(check_pills)

            # Interactive Plotly Candlestick Chart
            if not stock_candles.empty:
                # Enrich with moving averages for chart
                from engine.indicators import enrich_candles
                enriched_stock = enrich_candles(stock_candles)
                fig = build_stock_candlestick_chart(enriched_stock, active_r, is_dark=is_dark)
                st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

            # 1R Execution Blueprint Card
            exec_card_html = f"""
            <div style="background-color: {bg_card}; border: 1px solid {border_color}; border-radius: 10px; padding: 14px 18px; margin-top: 10px;">
                <div style="font-size: 0.85em; font-weight: 800; color: {text_secondary}; text-transform: uppercase; letter-spacing: 0.8px; margin-bottom: 8px;">
                    🎯 1R Execution Blueprint (Target Risk = ₹{active_r.target_risk_amount:,.0f})
                </div>
                <div class="metric-strip" style="margin-top: 0;">
                    <div class="metric-cell">
                        <span class="m-label">Buy Above (Stop-Limit)</span>
                        <span class="m-value m-green">₹{active_r.entry_price:,.2f}</span>
                    </div>
                    <div class="metric-cell">
                        <span class="m-label">Stop-Loss Level</span>
                        <span class="m-value m-rose">₹{active_r.stop_loss_price:,.2f} (-{active_r.risk_pct:.1f}%)</span>
                    </div>
                    <div class="metric-cell">
                        <span class="m-label">1R Position Sizing</span>
                        <span class="m-value m-amber">{active_r.quantity} shares</span>
                    </div>
                    <div class="metric-cell">
                        <span class="m-label">Breakeven Trigger (+1.5R)</span>
                        <span class="m-value">₹{active_r.breakeven_trigger_price:,.2f}</span>
                    </div>
                    <div class="metric-cell">
                        <span class="m-label">Target 1 (+2.0R)</span>
                        <span class="m-value m-green">₹{active_r.target_price:,.2f}</span>
                    </div>
                </div>
                <div style="font-size: 0.84em; color: {text_secondary}; font-style: italic; margin-top: 10px;">
                    Pattern Notes: {active_r.pattern_summary} • 52W High: ₹{active_r.ath_price:,.1f} ({active_r.corr_from_ath_pct:+.1f}% pullback)
                </div>
            </div>
            """
            render_html_block(exec_card_html)

# ==========================================
# TAB 2: BACKTESTING HUB
# ==========================================
with tab2:
    st.subheader("8.5-Year Systematic Simulation Hub")
    st.caption("2018 – Present • 50 DEMA (₹1k Risk) vs 200 EMA (₹2k Risk)")

    bt_strat = st.selectbox(
        "Select Backtest Strategy",
        options=["COMBINED", "50_DEMA", "200_EMA"],
        format_func=lambda x: "Combined Portfolio (50 DEMA + 200 EMA)" if x == "COMBINED" else STRATEGIES[x].name,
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
    st.caption("Ranked by momentum relative to 50 DEMA:")

    for s in sorted(pure_sectors_list, key=lambda x: x.pct_from_50_dema, reverse=True):
        st_color = accent_green if s.is_above_50_dema else (accent_amber if s.is_above_200_ema else accent_rose)
        render_html_block(
            f"""
            <div style="background-color: {bg_card}; border-left: 5px solid {st_color}; border: 1px solid {border_color}; border-left-width: 5px; padding: 12px 16px; margin-bottom: 8px; border-radius: 8px;">
                <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 4px;">
                    <span style="font-weight: 800; font-size: 1.05em; color: {text_primary};">{s.index_name} <span style="font-weight: 500; color: {text_secondary}; font-size: 0.85em;">({s.symbol})</span></span>
                    <span style="font-weight: 800; color: {st_color};">{s.pct_from_50_dema:+.1f}% vs 50 DEMA</span>
                </div>
                <div style="font-size: 0.88em; color: {text_secondary}; margin-top: 4px;">
                    Close: ₹{s.close:,.2f} • 50 DEMA: ₹{s.dema_50:,.2f} • 200 EMA: ₹{s.ema_200:,.2f} ({s.pct_from_200_ema:+.1f}%) • State: <b style="color: {st_color};">{s.trend_state}</b>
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
                        <span style="font-weight: 800; color: {st_color};">{s.pct_from_50_dema:+.1f}% vs 50 DEMA</span>
                    </div>
                    <div style="font-size: 0.88em; color: {text_secondary}; margin-top: 4px;">
                        Close: ₹{s.close:,.2f} • 50 DEMA: ₹{s.dema_50:,.2f} • 200 EMA: ₹{s.ema_200:,.2f} ({s.pct_from_200_ema:+.1f}%) • State: <b style="color: {st_color};">{s.trend_state}</b>
                    </div>
                </div>
                """
            )
