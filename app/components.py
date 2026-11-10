"""
Insight 360 - Reusable UI Components & Plotly Chart Builders
Provides standardized KPI cards, gauge charts, permission pills, and header wrappers.
"""

from typing import Optional, Dict, Any, List
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
from app.styles import PLOTLY_DARK_TEMPLATE


def render_header(title: str, subtitle: str, badge: Optional[str] = None, role: Optional[str] = None):
    """Render a standardized page title banner with metadata badges."""
    badge_html = f'<span class="badge-pill" style="margin-left: 12px;">{badge}</span>' if badge else ""
    role_html = f'<span class="badge-neutral" style="margin-left: 8px;">Role: {role.upper()}</span>' if role else ""
    
    st.markdown(
        f"""
        <div class="section-header">
            <div style="display: flex; align-items: center; margin-bottom: 4px;">
                <span class="section-title">{title}</span>
                {badge_html}
                {role_html}
            </div>
            <p class="section-subtitle">{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(
    title: str,
    value: str,
    delta: Optional[str] = None,
    is_positive: Optional[bool] = True,
    icon: str = "📈"
):
    """Render an animated, styled KPI metric container."""
    if delta is not None:
        if is_positive is True:
            delta_class = "kpi-delta-pos"
            delta_symbol = "▲"
        elif is_positive is False:
            delta_class = "kpi-delta-neg"
            delta_symbol = "▼"
        else:
            delta_class = "kpi-delta-neutral"
            delta_symbol = "•"
        delta_html = f'<div class="{delta_class}">{delta_symbol} {delta}</div>'
    else:
        delta_html = '<div class="kpi-delta-neutral">• Baseline</div>'

    card_html = f"""
    <div class="kpi-container">
        <div style="display: flex; justify-content: space-between; align-items: center;">
            <span class="kpi-title">{title}</span>
            <span style="font-size: 1.1rem; opacity: 0.85;">{icon}</span>
        </div>
        <div class="kpi-value">{value}</div>
        {delta_html}
    </div>
    """
    st.markdown(card_html, unsafe_allow_html=True)


def create_gauge_chart(score: float, title: str = "Data Quality Score") -> go.Figure:
    """Create a high-impact circular gauge chart for Data Quality scoring."""
    # Determine color gradient step based on score
    if score >= 90:
        bar_color = "#10B981"  # Emerald
    elif score >= 75:
        bar_color = "#38BDF8"  # Cyan
    elif score >= 60:
        bar_color = "#F59E0B"  # Amber
    else:
        bar_color = "#EF4444"  # Red

    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=score,
            number={"suffix": "%", "font": {"size": 42, "color": "#FFFFFF", "family": "Inter"}},
            title={"text": f"<b>{title}</b><br><span style='font-size:0.8em;color:#94A3B8'>Target: > 90% Enterprise Threshold</span>", "font": {"color": "#E2E8F0"}},
            gauge={
                "axis": {"range": [0, 100], "tickwidth": 1, "tickcolor": "#64748B", "tickfont": {"color": "#94A3B8"}},
                "bar": {"color": bar_color, "thickness": 0.28},
                "bgcolor": "rgba(255, 255, 255, 0.05)",
                "borderwidth": 0,
                "steps": [
                    {"range": [0, 60], "color": "rgba(239, 68, 68, 0.15)"},
                    {"range": [60, 80], "color": "rgba(245, 158, 11, 0.15)"},
                    {"range": [80, 100], "color": "rgba(16, 185, 129, 0.15)"},
                ],
                "threshold": {
                    "line": {"color": "#6366F1", "width": 4},
                    "thickness": 0.8,
                    "value": 90,
                },
            },
        )
    )
    fig.update_layout(
        paper_bgcolor="rgba(0, 0, 0, 0)",
        plot_bgcolor="rgba(0, 0, 0, 0)",
        margin=dict(l=25, r=25, t=50, b=25),
        height=260,
    )
    return fig


def apply_dark_theme(fig: go.Figure, height: int = 380, title: Optional[str] = None) -> go.Figure:
    """Apply unified enterprise dark layout to any Plotly figure."""
    fig.update_layout(
        template=PLOTLY_DARK_TEMPLATE,
        height=height,
        margin=dict(l=40, r=30, t=50 if title else 30, b=40),
    )
    if title:
        fig.update_layout(
            title={
                "text": f"<b>{title}</b>",
                "font": {"size": 15, "color": "#F8FAFC"},
                "x": 0.02,
                "xanchor": "left",
            }
        )
    return fig
