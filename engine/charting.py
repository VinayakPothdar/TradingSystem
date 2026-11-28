"""
Interactive Candlestick Charting Module for AVP Swing Intelligence.
Plots high-performance Plotly candlestick charts with:
- Candlesticks (OHLC)
- 50 DEMA & 200 EMA overlays
- Trade trigger levels: Buy Entry (Green dashed), Stop-Loss (Rose dashed), Breakeven (+1.5R), Target (+2.0R)
- Volume subchart with 20-period Volume MA
"""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def build_stock_candlestick_chart(
    stock_df: pd.DataFrame,
    setup_result,
    is_dark: bool = True,
    lookback_bars: int = 75,
) -> go.Figure:
    """
    Creates an institutional-grade, interactive candlestick chart for the selected stock.
    Overlays 50 DEMA, 200 EMA, and key trade execution price lines.
    """
    df = stock_df.tail(lookback_bars).copy().reset_index(drop=True)
    if "Date" in df.columns:
        df["Date_Str"] = pd.to_datetime(df["Date"]).dt.strftime("%d %b")
    else:
        df["Date_Str"] = [f"Bar {i}" for i in range(len(df))]

    # Colors based on theme
    bg_paper = "#080C14" if is_dark else "#FFFFFF"
    bg_plot = "#0F172A" if is_dark else "#F8FAFC"
    grid_color = "rgba(148, 163, 184, 0.12)" if is_dark else "rgba(148, 163, 184, 0.25)"
    text_color = "#F8FAFC" if is_dark else "#0F172A"
    sec_text_color = "#94A3B8" if is_dark else "#64748B"

    bull_color = "#10B981"  # Emerald Green
    bear_color = "#F43F5E"  # Rose Red
    dema_color = "#F59E0B"  # Amber Orange
    ema_color = "#A855F7"   # Purple

    # Compute volume MA
    df["Vol_MA20"] = df["Volume"].rolling(20, min_periods=5).mean()

    # Create subplots (Candles on top, Volume on bottom)
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.04,
        row_heights=[0.78, 0.22],
    )

    # 1. Candlestick Trace
    fig.add_trace(
        go.Candlestick(
            x=df["Date_Str"],
            open=df["Open"],
            high=df["High"],
            low=df["Low"],
            close=df["Close"],
            name="Price",
            increasing_line_color=bull_color,
            increasing_fillcolor=bull_color,
            decreasing_line_color=bear_color,
            decreasing_fillcolor=bear_color,
        ),
        row=1,
        col=1,
    )

    # 2. 50 EMA Line
    ma_50_col = "EMA_50" if "EMA_50" in df.columns else ("DEMA_50" if "DEMA_50" in df.columns else None)
    if ma_50_col:
        fig.add_trace(
            go.Scatter(
                x=df["Date_Str"],
                y=df[ma_50_col],
                mode="lines",
                name="50 EMA",
                line=dict(color=dema_color, width=2.2),
            ),
            row=1,
            col=1,
        )

    # 3. 200 EMA Line
    if "EMA_200" in df.columns:
        fig.add_trace(
            go.Scatter(
                x=df["Date_Str"],
                y=df["EMA_200"],
                mode="lines",
                name="200 EMA",
                line=dict(color=ema_color, width=1.8, dash="dot"),
            ),
            row=1,
            col=1,
        )

    # 4. Horizontal Trade Execution Levels
    if setup_result is not None:
        entry_p = getattr(setup_result, "entry_price", None)
        sl_p = getattr(setup_result, "stop_loss_price", None)
        be_p = getattr(setup_result, "breakeven_trigger_price", None)
        tgt_p = getattr(setup_result, "target_price", None)

        # Buy Entry Level (Green Dashed)
        if entry_p:
            fig.add_hline(
                y=entry_p,
                line=dict(color=bull_color, width=1.8, dash="dash"),
                annotation_text=f"BUY ABOVE ₹{entry_p:,.2f}",
                annotation_position="top left",
                annotation_font=dict(color=bull_color, size=11, family="sans-serif"),
                row=1,
                col=1,
            )

        # Stop-Loss Level (Red Dashed)
        if sl_p:
            fig.add_hline(
                y=sl_p,
                line=dict(color=bear_color, width=1.8, dash="dash"),
                annotation_text=f"SL ₹{sl_p:,.2f}",
                annotation_position="bottom left",
                annotation_font=dict(color=bear_color, size=11, family="sans-serif"),
                row=1,
                col=1,
            )

        # Target Level (Cyan Solid)
        if tgt_p:
            fig.add_hline(
                y=tgt_p,
                line=dict(color="#38BDF8", width=1.8, dash="dot"),
                annotation_text=f"TARGET (+2R) ₹{tgt_p:,.2f}",
                annotation_position="top right",
                annotation_font=dict(color="#38BDF8", size=11, family="sans-serif"),
                row=1,
                col=1,
            )

    # 5. Volume Bar Trace (Row 2)
    vol_colors = [bull_color if c >= o else bear_color for c, o in zip(df["Close"], df["Open"])]
    fig.add_trace(
        go.Bar(
            x=df["Date_Str"],
            y=df["Volume"],
            name="Volume",
            marker_color=vol_colors,
            opacity=0.75,
        ),
        row=2,
        col=1,
    )

    # Volume 20 MA Line
    fig.add_trace(
        go.Scatter(
            x=df["Date_Str"],
            y=df["Vol_MA20"],
            name="Vol MA 20",
            line=dict(color=sec_text_color, width=1.2),
        ),
        row=2,
        col=1,
    )

    # Layout styling
    fig.update_layout(
        template="plotly_dark" if is_dark else "plotly_white",
        paper_bgcolor=bg_paper,
        plot_bgcolor=bg_plot,
        margin=dict(l=10, r=10, t=10, b=10),
        height=620,
        showlegend=True,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.01,
            xanchor="right",
            x=1,
            font=dict(size=10, color=sec_text_color),
        ),
        xaxis_rangeslider_visible=False,
        hovermode="x unified",
    )

    # X-Axes styling: Hide tick labels on top row so dates appear ONLY ONCE at the bottom
    fig.update_xaxes(
        row=1,
        col=1,
        showgrid=True,
        gridcolor=grid_color,
        showticklabels=False,
    )

    fig.update_xaxes(
        row=2,
        col=1,
        showgrid=True,
        gridcolor=grid_color,
        tickfont=dict(color=sec_text_color, size=9),
        showticklabels=True,
        nticks=10,
        tickangle=0,
    )

    fig.update_yaxes(
        showgrid=True,
        gridcolor=grid_color,
        tickfont=dict(color=sec_text_color, size=10),
        side="right",
    )

    return fig
