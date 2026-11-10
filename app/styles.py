"""
Insight 360 - Enterprise SaaS Design System & CSS Styles
Modern, premium dark navy & deep indigo theme with violet/electric blue accents.
"""

CUSTOM_CSS = """
<style>
/* Main Background & Typography */
[data-testid="stAppViewContainer"] {
    background: linear-gradient(135deg, #070B14 0%, #0D1322 50%, #090E1A 100%);
    color: #F1F5F9;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
}

[data-testid="stHeader"] {
    background: transparent;
}

/* Sidebar Customization */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #090E1A 0%, #0F172A 100%);
    border-right: 1px solid rgba(99, 102, 241, 0.15);
}

[data-testid="stSidebar"] hr {
    border-color: rgba(99, 102, 241, 0.15);
}

/* Card Container Styles */
.insight-card {
    background: rgba(19, 27, 46, 0.75);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 14px;
    padding: 20px 24px;
    margin-bottom: 20px;
    box-shadow: 0 8px 24px -4px rgba(0, 0, 0, 0.45);
    backdrop-filter: blur(12px);
    transition: transform 0.2s ease, border-color 0.2s ease;
}

.insight-card:hover {
    border-color: rgba(99, 102, 241, 0.35);
}

/* KPI Card */
.kpi-container {
    background: linear-gradient(145deg, rgba(23, 32, 54, 0.8) 0%, rgba(15, 23, 42, 0.9) 100%);
    border: 1px solid rgba(99, 102, 241, 0.18);
    border-radius: 12px;
    padding: 18px 20px;
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.3);
    position: relative;
    overflow: hidden;
}

.kpi-container::before {
    content: '';
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 3px;
    background: linear-gradient(90deg, #6366F1, #38BDF8);
}

.kpi-title {
    font-size: 0.82rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #94A3B8;
    margin-bottom: 6px;
}

.kpi-value {
    font-size: 1.85rem;
    font-weight: 800;
    color: #FFFFFF;
    letter-spacing: -0.02em;
    line-height: 1.2;
}

.kpi-delta-pos {
    font-size: 0.8rem;
    color: #10B981;
    font-weight: 600;
    display: inline-flex;
    align-items: center;
    gap: 4px;
    margin-top: 6px;
}

.kpi-delta-neg {
    font-size: 0.8rem;
    color: #EF4444;
    font-weight: 600;
    display: inline-flex;
    align-items: center;
    gap: 4px;
    margin-top: 6px;
}

.kpi-delta-neutral {
    font-size: 0.8rem;
    color: #94A3B8;
    font-weight: 500;
    display: inline-flex;
    align-items: center;
    gap: 4px;
    margin-top: 6px;
}

/* Badges */
.badge-granted {
    background-color: rgba(16, 185, 129, 0.15);
    color: #34D399;
    border: 1px solid rgba(16, 185, 129, 0.35);
    padding: 3px 10px;
    border-radius: 9999px;
    font-size: 0.75rem;
    font-weight: 700;
    letter-spacing: 0.04em;
    display: inline-block;
}

.badge-denied {
    background-color: rgba(239, 68, 68, 0.15);
    color: #F87171;
    border: 1px solid rgba(239, 68, 68, 0.35);
    padding: 3px 10px;
    border-radius: 9999px;
    font-size: 0.75rem;
    font-weight: 700;
    letter-spacing: 0.04em;
    display: inline-block;
}

.badge-neutral {
    background-color: rgba(148, 163, 184, 0.15);
    color: #94A3B8;
    border: 1px solid rgba(148, 163, 184, 0.3);
    padding: 3px 10px;
    border-radius: 9999px;
    font-size: 0.75rem;
    font-weight: 600;
    display: inline-block;
}

.badge-pill {
    background: rgba(99, 102, 241, 0.15);
    color: #818CF8;
    border: 1px solid rgba(99, 102, 241, 0.35);
    padding: 4px 12px;
    border-radius: 9999px;
    font-size: 0.78rem;
    font-weight: 600;
    display: inline-block;
}

/* Section Header */
.section-header {
    margin-bottom: 24px;
}

.section-title {
    font-size: 1.55rem;
    font-weight: 800;
    color: #F8FAFC;
    letter-spacing: -0.02em;
    margin-bottom: 4px;
}

.section-subtitle {
    font-size: 0.92rem;
    color: #94A3B8;
    margin-bottom: 0;
}

/* Opportunity Radar Card */
.opportunity-box {
    background: rgba(17, 24, 39, 0.7);
    border-left: 4px solid #6366F1;
    border-radius: 8px;
    padding: 16px 20px;
    margin-bottom: 14px;
}

/* Copilot Chat Bubble */
.chat-bot-bubble {
    background: rgba(26, 35, 60, 0.85);
    border: 1px solid rgba(99, 102, 241, 0.3);
    border-radius: 12px 12px 12px 2px;
    padding: 16px 20px;
    margin-bottom: 12px;
    color: #F1F5F9;
}

.chat-user-bubble {
    background: rgba(99, 102, 241, 0.2);
    border: 1px solid rgba(99, 102, 241, 0.4);
    border-radius: 12px 12px 2px 12px;
    padding: 14px 18px;
    margin-bottom: 12px;
    color: #FFFFFF;
    text-align: right;
}

/* Button & Select Enhancements */
button[kind="primary"] {
    background: linear-gradient(135deg, #6366F1 0%, #4F46E5 100%) !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
}

button[kind="secondary"] {
    background: rgba(30, 41, 59, 0.8) !important;
    border: 1px solid rgba(255, 255, 255, 0.1) !important;
    color: #F1F5F9 !important;
    border-radius: 8px !important;
}

/* Custom Table / Dataframe styling */
[data-testid="stDataFrame"] {
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 10px;
    overflow: hidden;
}
</style>
"""

# Plotly Theme Defaults for Insight 360
PLOTLY_DARK_TEMPLATE = {
    "layout": {
        "paper_bgcolor": "rgba(0, 0, 0, 0)",
        "plot_bgcolor": "rgba(0, 0, 0, 0)",
        "font": {"color": "#E2E8F0", "family": "Inter, sans-serif"},
        "colorway": ["#6366F1", "#38BDF8", "#10B981", "#F59E0B", "#EC4899", "#8B5CF6", "#14B8A6"],
        "xaxis": {
            "gridcolor": "rgba(255, 255, 255, 0.06)",
            "zerolinecolor": "rgba(255, 255, 255, 0.12)",
            "tickfont": {"color": "#94A3B8"},
        },
        "yaxis": {
            "gridcolor": "rgba(255, 255, 255, 0.06)",
            "zerolinecolor": "rgba(255, 255, 255, 0.12)",
            "tickfont": {"color": "#94A3B8"},
        },
        "legend": {
            "font": {"color": "#CBD5E1"},
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.02,
            "xanchor": "right",
            "x": 1,
        },
        "hoverlabel": {
            "bgcolor": "#1E293B",
            "font": {"color": "#F8FAFC", "family": "Inter"},
            "bordercolor": "rgba(99, 102, 241, 0.5)",
        },
    }
}
