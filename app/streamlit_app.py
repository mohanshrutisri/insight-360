"""
Insight 360 - Main Streamlit Application Entrypoint
AI-Powered Business Intelligence & Customer Analytics Platform.
Enforces role-based navigation, server-side authorization checks, and unified data states.
"""

import sys
from pathlib import Path

# Ensure project root directory is on Python search path
BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

import streamlit as st

# Configure page settings
st.set_page_config(
    page_title="INSIGHT 360 – BI & Customer Analytics",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Apply Custom CSS
from app.styles import CUSTOM_CSS
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

from app.auth_views import render_login_page, logout_user
from app.dashboard_views import (
    render_overview_view,
    render_data_cleaning_view,
    render_data_quality_view,
    render_postgres_view,
    render_sales_intelligence_view,
    render_customer_360_view,
    render_customer_segmentation_view,
    render_delivery_intelligence_view,
    render_sales_forecast_view,
    render_insight_center_view,
    render_ai_copilot_view,
    render_security_center_view,
    render_my_access_view,
    render_about_project_view,
)
from src.security.rbac import check_module_permission, MODULES
from src.security.audit import log_audit_event
from src.pipeline import pipeline


def initialize_session():
    """Initialize session variables and execute initial data ingestion."""
    if "authenticated" not in st.session_state:
        st.session_state["authenticated"] = False
    if "user" not in st.session_state:
        st.session_state["user"] = None
    if "permissions" not in st.session_state:
        st.session_state["permissions"] = {}
    if "current_page" not in st.session_state:
        st.session_state["current_page"] = "Overview"

    # Pre-populate pipeline on startup
    if not pipeline.is_loaded:
        pipeline.run_full_pipeline()


def main():
    initialize_session()

    # Authentication Gate
    if not st.session_state["authenticated"]:
        render_login_page()
        return

    user = st.session_state["user"]
    perms = st.session_state["permissions"]
    is_mgr = user["role"] == "manager"

    # Sidebar Header & Profile Card
    with st.sidebar:
        st.markdown(
            """
            <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 14px;">
                <div style="width: 38px; height: 38px; border-radius: 10px; background: linear-gradient(135deg, #6366F1, #38BDF8); display: flex; align-items: center; justify-content: center; font-size: 1.3rem;">
                    ⚡
                </div>
                <div>
                    <div style="font-weight: 800; font-size: 1.15rem; color: #FFFFFF; letter-spacing: -0.02em;">INSIGHT 360</div>
                    <div style="font-size: 0.72rem; color: #38BDF8; font-weight: 600;">ENTERPRISE BI & ANALYTICS</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        role_badge = "badge-granted" if is_mgr else "badge-pill"
        st.markdown(
            f"""
            <div style="background: rgba(19, 27, 46, 0.7); border: 1px solid rgba(255,255,255,0.08); border-radius: 10px; padding: 12px; margin-bottom: 18px;">
                <div style="font-size: 0.85rem; font-weight: 700; color: #F8FAFC;">{user['full_name']}</div>
                <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 4px;">
                    <span class="{role_badge}">{user['role'].upper()}</span>
                    <span style="font-size: 0.75rem; color: #94A3B8;">{user['department']}</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("<p style='font-size: 0.75rem; font-weight: 700; color: #64748B; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 6px;'>NAVIGATION</p>", unsafe_allow_html=True)

        # Nav Mapping: (Label, Module Key, Icon)
        nav_items = [
            ("Overview", "OVERVIEW", "📊"),
            ("Data Cleaning", "DATA_CLEANING", "🧹"),
            ("Data Quality", "DATA_QUALITY", "🛡️"),
            ("PostgreSQL Data Layer", "POSTGRES_DB", "🗄️"),
            ("Sales Intelligence", "SALES_INTEL", "📈"),
            ("Customer 360", "CUSTOMER_360", "👤"),
            ("Customer Segmentation", "CUSTOMER_SEGMENTATION", "🎯"),
            ("Delivery Intelligence", "DELIVERY_INTEL", "🚚"),
            ("Sales Forecast & Anomalies", "SALES_FORECAST", "🔮"),
            ("Insight Center", "INSIGHT_CENTER", "💡"),
            ("AI Business Copilot", "AI_COPILOT", "⚡"),
            ("Security Center", "SECURITY_CENTER", "🔒"),
            ("My Access & Permissions", "MY_ACCESS", "👁️"),
            ("About Project", "ABOUT_PROJECT", "ℹ️"),
        ]

        # Filter navigation items based on user authorization
        accessible_items = []
        for label, mod_key, icon in nav_items:
            if check_module_permission(perms, mod_key, "VIEW", is_mgr):
                accessible_items.append((f"{icon} {label}", label, mod_key))

        # Guarantee fallback navigation so user is never trapped with 0 modules
        if not accessible_items:
            accessible_items.append(("👁️ My Access & Permissions", "My Access & Permissions", "MY_ACCESS"))
            accessible_items.append(("ℹ️ About Project", "About Project", "ABOUT_PROJECT"))

        labels_display = [item[0] for item in accessible_items]
        clean_labels = [item[1] for item in accessible_items]

        # Keep current selection active if authorized
        default_idx = 0
        if st.session_state.get("current_page") in clean_labels:
            default_idx = clean_labels.index(st.session_state["current_page"])

        if labels_display:
            selected_display = st.radio(
                "Go to Module",
                labels_display,
                index=default_idx,
                label_visibility="collapsed",
            )
            if selected_display and selected_display in labels_display:
                selected_clean = clean_labels[labels_display.index(selected_display)]
            else:
                selected_clean = clean_labels[0]
        else:
            selected_clean = "My Access & Permissions"

        st.session_state["current_page"] = selected_clean

        st.markdown("<hr style='border-color: rgba(255,255,255,0.08); margin: 20px 0 16px 0;'>", unsafe_allow_html=True)

        if st.button("🚪 Logout", use_container_width=True, type="secondary"):
            logout_user()

    # Route Page with Strict Server-Side Authorization Check
    current_page = st.session_state["current_page"]

    # Map page name to mod_key
    name_to_mod = {
        "Overview": "OVERVIEW",
        "Data Cleaning": "DATA_CLEANING",
        "Data Quality": "DATA_QUALITY",
        "PostgreSQL Data Layer": "POSTGRES_DB",
        "Sales Intelligence": "SALES_INTEL",
        "Customer 360": "CUSTOMER_360",
        "Customer Segmentation": "CUSTOMER_SEGMENTATION",
        "Delivery Intelligence": "DELIVERY_INTEL",
        "Sales Forecast & Anomalies": "SALES_FORECAST",
        "Insight Center": "INSIGHT_CENTER",
        "AI Business Copilot": "AI_COPILOT",
        "Security Center": "SECURITY_CENTER",
        "My Access & Permissions": "MY_ACCESS",
        "About Project": "ABOUT_PROJECT",
    }
    target_mod = name_to_mod.get(current_page, "OVERVIEW")

    if not check_module_permission(perms, target_mod, "VIEW", is_mgr):
        st.error(f"⛔ Access Denied: You are not authorized to access '{current_page}'.")
        log_audit_event(
            user_id=user["user_id"],
            user_role=user["role"],
            action="DENIED_PAGE_ACCESS",
            module=target_mod,
            status="DENIED",
            details=f"Unauthorized access attempt to {current_page}."
        )
        return

    # Dispatch to specific module view
    if current_page == "Overview":
        render_overview_view(user, perms)
    elif current_page == "Data Cleaning":
        render_data_cleaning_view(user, perms)
    elif current_page == "Data Quality":
        render_data_quality_view(user, perms)
    elif current_page == "PostgreSQL Data Layer":
        render_postgres_view(user, perms)
    elif current_page == "Sales Intelligence":
        render_sales_intelligence_view(user, perms)
    elif current_page == "Customer 360":
        render_customer_360_view(user, perms)
    elif current_page == "Customer Segmentation":
        render_customer_segmentation_view(user, perms)
    elif current_page == "Delivery Intelligence":
        render_delivery_intelligence_view(user, perms)
    elif current_page == "Sales Forecast & Anomalies":
        render_sales_forecast_view(user, perms)
    elif current_page == "Insight Center":
        render_insight_center_view(user, perms)
    elif current_page == "AI Business Copilot":
        render_ai_copilot_view(user, perms)
    elif current_page == "Security Center":
        render_security_center_view(user, perms)
    elif current_page == "My Access & Permissions":
        render_my_access_view(user, perms)
    elif current_page == "About Project":
        render_about_project_view(user, perms)


if __name__ == "__main__":
    main()
