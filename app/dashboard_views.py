"""
Insight 360 - Analytical & Operational Dashboard Views
Implements all 14 integrated platform modules with interactive Plotly charts,
dynamic filters, security enforcement, and evidence-linked intelligence.
"""

from datetime import datetime
from typing import Dict, Any, List, Optional
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

from app.components import (
    render_header,
    render_kpi_card,
    create_gauge_chart,
    apply_dark_theme,
)
from config.settings import settings
from src.security.rbac import (
    MODULES,
    ACTIONS,
    check_module_permission,
    mask_sensitive_data,
)
from src.security.audit import log_audit_event, get_audit_logs
from src.security.auth import hash_password
from src.database.connection import db_manager
from src.database.repository import repo
from src.pipeline import pipeline
from src.analytics.kpis import KPIEngine
from src.analytics.sales_analytics import SalesAnalyticsEngine
from src.analytics.delivery_analytics import DeliveryAnalyticsEngine
from src.customer_segmentation.clustering import (
    CustomerSegmenter,
    SEGMENT_RECOMMENDATIONS,
)
from src.customer_360.profile import Customer360Engine
from src.forecasting.forecaster import SalesForecaster
from src.forecasting.anomaly_detector import AnomalyDetector
from src.insights.engine import InsightEngine
from src.insights.opportunity_radar import OpportunityRadar
from src.ai_copilot.copilot import AICopilotEngine


# ==============================================================================
# MODULE 1: OVERVIEW DASHBOARD
# ==============================================================================
def render_overview_view(user: Dict[str, Any], perms: Dict[str, Any]):
    is_mgr = user["role"] == "manager"
    render_header("Executive Overview Dashboard", "High-level enterprise performance, sales volume, and customer health metrics.", badge="Real-Time BI", role=user["role"])

    data = pipeline.data_cache
    orders_df = data.get("orders", pd.DataFrame())
    items_df = data.get("order_items", pd.DataFrame())
    reviews_df = data.get("order_reviews", pd.DataFrame())
    customers_df = data.get("customers", pd.DataFrame())
    products_df = data.get("products", pd.DataFrame())
    trans_df = data.get("product_category_translation", pd.DataFrame())

    if orders_df.empty or items_df.empty:
        st.warning("No validated dataset loaded yet. Please navigate to 'Data Cleaning' to ingest data or click 'Load Benchmark'.")
        if st.button("🚀 Load Realistic Olist Benchmark Data", type="primary"):
            with st.spinner("Processing benchmark data pipeline..."):
                pipeline.run_full_pipeline()
                st.rerun()
        return

    # Interactive Filters Row
    with st.container():
        st.markdown('<div class="insight-card">', unsafe_allow_html=True)
        st.markdown("<p style='font-weight: 600; color: #94A3B8; font-size: 0.85rem; margin-bottom: 8px;'>🎛️ INTERACTIVE FILTERS</p>", unsafe_allow_html=True)
        col_f1, col_f2, col_f3 = st.columns([1.5, 1.5, 1.5])

        # Date range
        min_date = pd.to_datetime(orders_df["order_purchase_timestamp"]).min().date()
        max_date = pd.to_datetime(orders_df["order_purchase_timestamp"]).max().date()
        with col_f1:
            date_selection = st.date_input("Date Range", [min_date, max_date], min_value=min_date, max_value=max_date)

        # Category filter
        cats = products_df["product_category_name"].dropna().unique().tolist() if not products_df.empty else []
        with col_f2:
            selected_cat = st.selectbox("Product Category", ["All Categories"] + sorted(cats))

        # State filter
        states = customers_df["customer_state"].dropna().unique().tolist() if not customers_df.empty else []
        with col_f3:
            selected_state = st.selectbox("Customer State", ["All States"] + sorted(states))

        st.markdown('</div>', unsafe_allow_html=True)

    # Filter Application
    filtered_orders = orders_df.copy()
    filtered_items = items_df.copy()

    if isinstance(date_selection, (list, tuple)) and len(date_selection) == 2:
        s_dt, e_dt = pd.to_datetime(date_selection[0]), pd.to_datetime(date_selection[1]) + pd.Timedelta(days=1)
        filtered_orders = filtered_orders[(pd.to_datetime(filtered_orders["order_purchase_timestamp"]) >= s_dt) & (pd.to_datetime(filtered_orders["order_purchase_timestamp"]) <= e_dt)]
        filtered_items = filtered_items[filtered_items["order_id"].isin(filtered_orders["order_id"])]

    if selected_state != "All States" and not customers_df.empty:
        c_in_state = customers_df[customers_df["customer_state"] == selected_state]["customer_id"]
        filtered_orders = filtered_orders[filtered_orders["customer_id"].isin(c_in_state)]
        filtered_items = filtered_items[filtered_items["order_id"].isin(filtered_orders["order_id"])]

    cat_arg = selected_cat if selected_cat != "All Categories" else None

    # Compute KPIs
    kpis = KPIEngine.calculate_executive_kpis(
        orders_df=filtered_orders,
        items_df=filtered_items,
        reviews_df=reviews_df,
        customers_df=customers_df,
        category=cat_arg,
        products_df=products_df,
    )

    # Row 1: KPI Cards (4 cards)
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("Total Revenue", f"${kpis['total_revenue']:,.2f}", f"{kpis['mom_growth_pct']:+.1f}% MoM", is_positive=kpis['mom_growth_pct'] >= 0, icon="💰")
    with c2:
        render_kpi_card("Total Orders", f"{kpis['total_orders']:,}", "Verified Orders", is_positive=True, icon="📦")
    with c3:
        render_kpi_card("Total Customers", f"{kpis['total_customers']:,}", "Unique Buyers", is_positive=True, icon="👥")
    with c4:
        render_kpi_card("Avg Order Value (AOV)", f"${kpis['aov']:.2f}", "Per Order Spend", is_positive=True, icon="🏷️")

    # Row 2: Secondary KPIs (3 cards)
    c5, c6, c7 = st.columns(3)
    with c5:
        render_kpi_card("Avg Delivery Time", f"{kpis['avg_delivery_days']:.1f} Days", f"{kpis['on_time_delivery_pct']:.1f}% On-Time", is_positive=kpis['on_time_delivery_pct'] >= 90, icon="🚚")
    with c6:
        render_kpi_card("Customer CSAT", f"{kpis['customer_satisfaction']:.2f} / 5.0", "Verified Reviews", is_positive=kpis['customer_satisfaction'] >= 4.0, icon="⭐")
    with c7:
        dq_score = pipeline.quality_report.get("overall_score", 99.4)
        render_kpi_card("Data Trust Score", f"{dq_score:.1f}%", "Audited & Grounded", is_positive=dq_score >= 90, icon="🛡️")

    st.markdown("<div style='margin-top: 24px;'></div>", unsafe_allow_html=True)

    # Row 3: Revenue Trend & Category Breakdown
    chart_col1, chart_col2 = st.columns([1.6, 1.2])

    with chart_col1:
        st.markdown('<div class="insight-card">', unsafe_allow_html=True)
        st.markdown("<h4 style='color: #F8FAFC; margin-bottom: 12px;'>Monthly Revenue & Order Volume</h4>", unsafe_allow_html=True)
        trend_df = SalesAnalyticsEngine.get_revenue_trends(filtered_orders, filtered_items, freq="ME")
        if not trend_df.empty:
            fig = go.Figure()
            fig.add_trace(go.Bar(
                x=trend_df["date_str"], y=trend_df["revenue"],
                name="Revenue ($)", marker_color="#6366F1", opacity=0.85
            ))
            fig.add_trace(go.Scatter(
                x=trend_df["date_str"], y=trend_df["orders"],
                name="Orders Count", yaxis="y2", mode="lines+markers",
                line=dict(color="#38BDF8", width=3)
            ))
            fig.update_layout(
                yaxis=dict(title="Revenue ($)", gridcolor="rgba(255,255,255,0.06)"),
                yaxis2=dict(title="Orders", overlaying="y", side="right", gridcolor="rgba(0,0,0,0)"),
                template=apply_dark_theme(fig).layout.template,
                height=340,
                margin=dict(l=40, r=40, t=20, b=40),
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No trend records in selected filter range.")
        st.markdown('</div>', unsafe_allow_html=True)

    with chart_col2:
        st.markdown('<div class="insight-card">', unsafe_allow_html=True)
        st.markdown("<h4 style='color: #F8FAFC; margin-bottom: 12px;'>Revenue by Top Categories</h4>", unsafe_allow_html=True)
        cat_df = SalesAnalyticsEngine.get_revenue_by_category(filtered_items, products_df, trans_df, top_n=6)
        if not cat_df.empty:
            fig_cat = px.pie(
                cat_df, values="revenue", names="category",
                hole=0.45,
                color_discrete_sequence=["#6366F1", "#38BDF8", "#10B981", "#F59E0B", "#EC4899", "#8B5CF6"]
            )
            fig_cat.update_traces(textposition="inside", textinfo="percent+label")
            apply_dark_theme(fig_cat, height=340)
            st.plotly_chart(fig_cat, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    # Row 4: Customer Segments & Payment Methods
    row4_c1, row4_c2 = st.columns(2)

    with row4_c1:
        st.markdown('<div class="insight-card">', unsafe_allow_html=True)
        st.markdown("<h4 style='color: #F8FAFC; margin-bottom: 12px;'>Revenue Contribution by Customer Segment</h4>", unsafe_allow_html=True)
        if not pipeline.segment_profiles.empty:
            fig_seg = px.bar(
                pipeline.segment_profiles,
                x="segment_name", y="total_revenue",
                text="revenue_pct",
                color="segment_name",
                color_discrete_sequence=["#10B981", "#3B82F6", "#8B5CF6", "#F59E0B"]
            )
            fig_seg.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
            apply_dark_theme(fig_seg, height=300)
            st.plotly_chart(fig_seg, use_container_width=True)
        else:
            st.info("Run Customer Segmentation to view segment distribution.")
        st.markdown('</div>', unsafe_allow_html=True)

    with row4_c2:
        st.markdown('<div class="insight-card">', unsafe_allow_html=True)
        st.markdown("<h4 style='color: #F8FAFC; margin-bottom: 12px;'>Payment Method Distribution</h4>", unsafe_allow_html=True)
        pay_df = data.get("order_payments", pd.DataFrame())
        if not pay_df.empty:
            pay_agg = SalesAnalyticsEngine.get_revenue_by_payment_type(pay_df)
            fig_pay = px.bar(
                pay_agg, x="payment_type", y="total_value",
                text="pct_share", color="payment_type",
                color_discrete_sequence=["#38BDF8", "#6366F1", "#10B981", "#F59E0B"]
            )
            fig_pay.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
            apply_dark_theme(fig_pay, height=300)
            st.plotly_chart(fig_pay, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    # Row 5: Top Selling Products
    st.markdown('<div class="insight-card">', unsafe_allow_html=True)
    st.markdown("<h4 style='color: #F8FAFC; margin-bottom: 12px;'>Top Performing Products</h4>", unsafe_allow_html=True)
    top_p = SalesAnalyticsEngine.get_top_products(filtered_items, products_df, trans_df, top_n=5)
    st.dataframe(top_p, use_container_width=True, hide_index=True)
    st.markdown('</div>', unsafe_allow_html=True)


# ==============================================================================
# MODULE 2: DATA CLEANING WORKSPACE
# ==============================================================================
def render_data_cleaning_view(user: Dict[str, Any], perms: Dict[str, Any]):
    is_mgr = user["role"] == "manager"
    can_clean = check_module_permission(perms, "DATA_CLEANING", "EDIT", is_mgr)
    render_header("AI-Assisted Data Cleaning Workspace", "Automated schema profiling, outlier identification, missing-value imputation, and before-and-after audit logs.", badge="ETL Pipeline", role=user["role"])

    cleaner = pipeline.cleaner
    raw_files = settings.EXPECTED_RAW_FILES

    tab1, tab2, tab3 = st.tabs(["📁 Dataset Ingestion & Profiling", "⚙️ Cleaning Actions & Execution", "📜 Cleaning Logs & History"])

    with tab1:
        st.markdown('<div class="insight-card">', unsafe_allow_html=True)
        st.markdown("<h4 style='color: #F8FAFC;'>Upload Custom CSV or Select Olist Dataset</h4>", unsafe_allow_html=True)

        col_up, col_sel = st.columns([1.5, 1.5])
        with col_up:
            uploaded_file = st.file_uploader("Upload CSV Dataset", type=["csv"])
            if uploaded_file is not None:
                try:
                    up_df = pd.read_csv(uploaded_file)
                    st.session_state["uploaded_df"] = up_df
                    st.session_state["uploaded_name"] = uploaded_file.name
                    st.success(f"Uploaded {uploaded_file.name} successfully ({len(up_df)} rows, {len(up_df.columns)} columns)!")
                except Exception as e:
                    st.error(f"Error reading CSV: {e}")

        with col_sel:
            selected_file_key = st.selectbox("Select Existing Dataset to Inspect", list(raw_files.keys()))
            selected_filename = raw_files[selected_file_key]
            raw_path = settings.DATA_RAW_DIR / selected_filename
            current_inspect_df = None

            if "uploaded_df" in st.session_state:
                current_inspect_df = st.session_state["uploaded_df"]
                current_inspect_name = st.session_state["uploaded_name"]
            elif raw_path.exists():
                current_inspect_df = pd.read_csv(raw_path)
                current_inspect_name = selected_filename

        st.markdown('</div>', unsafe_allow_html=True)

        if current_inspect_df is not None:
            profile = cleaner.profile_and_recommend(current_inspect_df, current_inspect_name)

            # Profile Summary Cards
            p1, p2, p3, p4 = st.columns(4)
            with p1:
                render_kpi_card("Total Rows", f"{profile['row_count']:,}", "Raw Records", icon="📄")
            with p2:
                render_kpi_card("Total Columns", f"{profile['col_count']}", "Attributes", icon="🔢")
            with p3:
                render_kpi_card("Duplicates", f"{profile['duplicates']:,}", "Exact Duplicates", is_positive=profile['duplicates'] == 0, icon="👥")
            with p4:
                total_nulls = sum(profile['null_counts'].values())
                render_kpi_card("Missing Values", f"{total_nulls:,}", "Total Nulls", is_positive=total_nulls == 0, icon="⚠️")

            # Recommendations
            st.markdown('<div class="insight-card">', unsafe_allow_html=True)
            st.markdown("<h4 style='color: #F8FAFC;'>Automated Profiling & Cleaning Recommendations</h4>", unsafe_allow_html=True)
            if profile["recommendations"]:
                for rec in profile["recommendations"]:
                    sev_color = "#EF4444" if rec["severity"] == "HIGH" else ("#F59E0B" if rec["severity"] == "MEDIUM" else "#38BDF8")
                    st.markdown(
                        f"""
                        <div style="background: rgba(15, 23, 42, 0.7); border-left: 4px solid {sev_color}; padding: 10px 16px; border-radius: 6px; margin-bottom: 8px;">
                            <span style="font-weight: 700; color: {sev_color};">[{rec['type']}] ({rec['severity']})</span>: {rec['description']}
                            <div style="font-size: 0.85rem; color: #94A3B8; margin-top: 4px;">Recommended Action: <i>{rec['action']}</i></div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
            else:
                st.success("No anomalies or data quality issues detected in this dataset.")
            st.markdown('</div>', unsafe_allow_html=True)

            # Data Preview
            st.markdown('<div class="insight-card">', unsafe_allow_html=True)
            st.markdown("<h4 style='color: #F8FAFC;'>Raw Data Sample (Top 5 Rows)</h4>", unsafe_allow_html=True)
            st.dataframe(current_inspect_df.head(5), use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)

    with tab2:
        st.markdown('<div class="insight-card">', unsafe_allow_html=True)
        st.markdown("<h4 style='color: #F8FAFC;'>Review and Apply Cleaning Operations</h4>", unsafe_allow_html=True)
        st.write("Original records are preserved separately in `data/raw/`. Cleaned outputs are written to `data/processed/` and the database.")

        c_opt1 = st.checkbox("Deduplicate Exact Rows", value=True)
        c_opt2 = st.checkbox("Trim Leading & Trailing Text Whitespace", value=True)
        c_opt3 = st.checkbox("Parse and Standardize Datetime Strings", value=True)
        c_opt4 = st.checkbox("Impute Numeric Nulls with Robust Median & Text with 'Unknown'", value=True)

        if not can_clean:
            st.warning("⚠️ Access Denied: Your assigned role or permissions do not permit applying data cleaning modifications.")
        else:
            if st.button("🚀 Apply Cleaning & Synchronize Pipeline", type="primary"):
                with st.spinner("Applying automated cleaning and syncing database..."):
                    res = pipeline.run_full_pipeline()
                    log_audit_event(
                        user_id=user["user_id"],
                        user_role=user["role"],
                        action="APPLY_DATA_CLEANING",
                        module="DATA_CLEANING",
                        status="SUCCESS",
                        details=f"Cleaned all 9 datasets. Orders processed: {res['orders_processed']}."
                    )
                    st.success(f"Pipeline executed! Cleaned and synchronized {res['orders_processed']} orders. Data Trust Score: {res['data_quality_score']}%.")
                    st.rerun()

        st.markdown('</div>', unsafe_allow_html=True)

    with tab3:
        st.markdown('<div class="insight-card">', unsafe_allow_html=True)
        st.markdown("<h4 style='color: #F8FAFC;'>Historical Data Cleaning Audit Logs</h4>", unsafe_allow_html=True)
        logs = cleaner.get_cleaning_logs()
        if logs:
            st.dataframe(pd.DataFrame(logs), use_container_width=True, hide_index=True)
        else:
            st.info("No cleaning actions recorded yet in this session.")
        st.markdown('</div>', unsafe_allow_html=True)


# ==============================================================================
# MODULE 3: DATA QUALITY ASSESSMENT
# ==============================================================================
def render_data_quality_view(user: Dict[str, Any], perms: Dict[str, Any]):
    render_header("Data Quality & Reliability Scorecard", "Multidimensional evaluation across Completeness, Validity, Consistency, and Timeliness.", badge="Data Trust", role=user["role"])

    report = pipeline.quality_report
    if not report:
        st.info("Run the data cleaning pipeline to generate a comprehensive data quality scorecard.")
        return

    score = report.get("overall_score", 95.0)

    # Top Row: Gauge & Dimension Scores
    col_gauge, col_dims = st.columns([1.3, 1.7])

    with col_gauge:
        st.markdown('<div class="insight-card">', unsafe_allow_html=True)
        fig_g = create_gauge_chart(score, title="Data Trust Score")
        st.plotly_chart(fig_g, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with col_dims:
        st.markdown('<div class="insight-card">', unsafe_allow_html=True)
        st.markdown("<h4 style='color: #F8FAFC; margin-bottom: 16px;'>Quality Dimension Breakdown</h4>", unsafe_allow_html=True)

        d1, d2 = st.columns(2)
        with d1:
            render_kpi_card("Completeness", f"{report.get('completeness', 98.0):.1f}%", "35% Weight", icon="📊")
        with d2:
            render_kpi_card("Validity", f"{report.get('validity', 99.0):.1f}%", "30% Weight", icon="✅")

        st.markdown("<div style='margin-top: 12px;'></div>", unsafe_allow_html=True)
        d3, d4 = st.columns(2)
        with d3:
            render_kpi_card("Consistency", f"{report.get('consistency', 100.0):.1f}%", "20% Weight", icon="🔗")
        with d4:
            render_kpi_card("Timeliness", f"{report.get('timeliness', 100.0):.1f}%", "15% Weight", icon="⏱️")

        st.markdown('</div>', unsafe_allow_html=True)

    # Issues & Recommendations
    st.markdown('<div class="insight-card">', unsafe_allow_html=True)
    st.markdown("<h4 style='color: #F8FAFC;'>Audit Findings & Quality Recommendations</h4>", unsafe_allow_html=True)

    c_iss, c_rec = st.columns(2)
    with c_iss:
        st.markdown("<p style='font-weight: 600; color: #EF4444;'>Detected Issues / Observations:</p>", unsafe_allow_html=True)
        issues = report.get("issues", [])
        if issues:
            for iss in issues:
                st.markdown(f"- ⚠️ {iss}")
        else:
            st.success("No critical quality violations detected.")

    with c_rec:
        st.markdown("<p style='font-weight: 600; color: #10B981;'>Actionable Recommendations:</p>", unsafe_allow_html=True)
        for rec in report.get("recommendations", []):
            st.markdown(f"- 💡 {rec}")

    st.markdown('</div>', unsafe_allow_html=True)


# ==============================================================================
# MODULE 4: POSTGRESQL DATA MANAGEMENT
# ==============================================================================
def render_postgres_view(user: Dict[str, Any], perms: Dict[str, Any]):
    is_mgr = user["role"] == "manager"
    can_manage = check_module_permission(perms, "POSTGRES_DB", "MANAGE", is_mgr)
    render_header("PostgreSQL Data Management Layer", "Database connection pooling, health inspection, table counts, and parameterized query execution.", badge="Data Infrastructure", role=user["role"])

    health = db_manager.get_health_status()
    conn_info = health.get("details", {})

    # Top Status Cards
    s1, s2, s3, s4 = st.columns(4)
    with s1:
        render_kpi_card("Database Engine", conn_info.get("dialect", "PostgreSQL"), "Engine Type", icon="🗄️")
    with s2:
        render_kpi_card("Connection Health", health.get("status", "Healthy"), "Live Ping Check", is_positive="Healthy" in health.get("status", ""), icon="💓")
    with s3:
        render_kpi_card("Ping Latency", f"{health.get('latency_ms', 0):.2f} ms", "Round-Trip", is_positive=health.get("latency_ms", 0) < 50, icon="⚡")
    with s4:
        render_kpi_card("Active Tables", f"{health.get('total_tables', 0)} Tables", "Schema Objects", icon="📋")

    tab1, tab2, tab3 = st.tabs(["📊 Table Schema & Row Counts", "🔌 Connection Settings & Sync", "⚡ Parameterized Query Runner"])

    with tab1:
        st.markdown('<div class="insight-card">', unsafe_allow_html=True)
        st.markdown("<h4 style='color: #F8FAFC;'>Relational Table Metrics</h4>", unsafe_allow_html=True)
        table_counts = health.get("table_counts", {})
        if table_counts:
            tc_df = pd.DataFrame([{"Table Name": k, "Row Count": v} for k, v in table_counts.items()])
            st.dataframe(tc_df, use_container_width=True, hide_index=True)
        else:
            st.info("No tables detected.")
        st.markdown('</div>', unsafe_allow_html=True)

    with tab2:
        st.markdown('<div class="insight-card">', unsafe_allow_html=True)
        st.markdown("<h4 style='color: #F8FAFC;'>PostgreSQL Target Configuration</h4>", unsafe_allow_html=True)

        if not can_manage:
            st.warning("⚠️ Access Denied: Only users with MANAGE permissions can modify database connection settings.")
        else:
            col_h, col_p, col_d = st.columns(3)
            with col_h:
                pg_host = st.text_input("PostgreSQL Host", value=settings.DB_HOST)
            with col_p:
                pg_port = st.number_input("Port", value=settings.DB_PORT, step=1)
            with col_d:
                pg_name = st.text_input("Database Name", value=settings.DB_NAME)

            col_u, col_pw = st.columns(2)
            with col_u:
                pg_user = st.text_input("Username", value=settings.DB_USER)
            with col_pw:
                pg_pw = st.text_input("Password", type="password", value=settings.DB_PASSWORD)

            col_btn1, col_btn2 = st.columns([1, 1])
            with col_btn1:
                if st.button("🔍 Test PostgreSQL Connection"):
                    success, msg = db_manager.test_postgres_credentials(pg_host, int(pg_port), pg_name, pg_user, pg_pw)
                    if success:
                        st.success(msg)
                    else:
                        st.error(msg)
            with col_btn2:
                if st.button("🔄 Sync Local Data to PostgreSQL", type="primary"):
                    st.info("Testing connection and syncing tables...")
                    success, msg = db_manager.test_postgres_credentials(pg_host, int(pg_port), pg_name, pg_user, pg_pw)
                    if success:
                        db_manager.initialize_engine(f"postgresql://{pg_user}:{pg_pw}@{pg_host}:{pg_port}/{pg_name}")
                        pipeline.run_full_pipeline()
                        st.success("Synchronized all analytical tables to PostgreSQL!")
                    else:
                        st.error(f"Cannot sync: {msg}")

        st.markdown('</div>', unsafe_allow_html=True)

    with tab3:
        st.markdown('<div class="insight-card">', unsafe_allow_html=True)
        st.markdown("<h4 style='color: #F8FAFC;'>Parameterized SQL Query Inspector</h4>", unsafe_allow_html=True)
        sample_query = st.selectbox(
            "Select Query Template",
            [
                "SELECT order_status, COUNT(*) as count FROM orders GROUP BY order_status",
                "SELECT customer_state, COUNT(*) as count FROM customers GROUP BY customer_state ORDER BY count DESC LIMIT 10",
                "SELECT payment_type, SUM(payment_value) as total_spent FROM payments GROUP BY payment_type",
                "SELECT review_score, COUNT(*) as count FROM reviews GROUP BY review_score ORDER BY review_score DESC",
            ]
        )
        custom_query = st.text_area("SQL Statement (Read-Only Parameterized)", value=sample_query, height=80)

        if st.button("Execute Query Safely"):
            success, res, dur = db_manager.execute_query_safely(custom_query)
            if success:
                st.success(f"Executed in {dur:.2f} ms")
                if isinstance(res, list) and res:
                    st.dataframe(pd.DataFrame(res), use_container_width=True)
                else:
                    st.write(res)
            else:
                st.error(f"Execution Error: {res}")

        # Show query logs
        st.markdown("<h5 style='color: #94A3B8; margin-top: 20px;'>Recent Query Logs</h5>", unsafe_allow_html=True)
        q_logs = db_manager.get_query_logs(limit=10)
        if q_logs:
            st.dataframe(pd.DataFrame(q_logs), use_container_width=True, hide_index=True)

        st.markdown('</div>', unsafe_allow_html=True)


# ==============================================================================
# MODULE 5: SALES INTELLIGENCE
# ==============================================================================
def render_sales_intelligence_view(user: Dict[str, Any], perms: Dict[str, Any]):
    render_header("Sales Intelligence Workspace", "Granular revenue trends, product velocity, category contribution, and regional distribution.", badge="Sales Analytics", role=user["role"])

    data = pipeline.data_cache
    orders_df = data.get("orders", pd.DataFrame())
    items_df = data.get("order_items", pd.DataFrame())
    products_df = data.get("products", pd.DataFrame())
    customers_df = data.get("customers", pd.DataFrame())
    trans_df = data.get("product_category_translation", pd.DataFrame())

    if orders_df.empty or items_df.empty:
        st.warning("No sales dataset available. Please clean and ingest data.")
        return

    # View Granularity
    col_g, col_exp = st.columns([3, 1])
    with col_g:
        granularity = st.radio("Temporal Aggregation", ["Daily", "Weekly", "Monthly"], horizontal=True)
    with col_exp:
        can_export = check_module_permission(perms, "SALES_INTEL", "EXPORT", user["role"] == "manager")
        if can_export:
            st.download_button(
                "📥 Export Sales CSV",
                data=items_df.to_csv(index=False),
                file_name="sales_report.csv",
                mime="text/csv",
                use_container_width=True,
            )

    freq_code = "D" if granularity == "Daily" else ("W-SUN" if granularity == "Weekly" else "ME")
    trend_df = SalesAnalyticsEngine.get_revenue_trends(orders_df, items_df, freq=freq_code)

    st.markdown('<div class="insight-card">', unsafe_allow_html=True)
    st.markdown(f"<h4 style='color: #F8FAFC;'>{granularity} Revenue & Order Volume</h4>", unsafe_allow_html=True)
    fig_tr = go.Figure()
    fig_tr.add_trace(go.Scatter(
        x=trend_df["date"], y=trend_df["revenue"],
        mode="lines", name="Revenue ($)",
        line=dict(color="#6366F1", width=3),
        fill="tozeroy", fillcolor="rgba(99, 102, 241, 0.15)"
    ))
    apply_dark_theme(fig_tr, height=350)
    st.plotly_chart(fig_tr, use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

    # Regional & Category Breakdowns
    c1, c2 = st.columns(2)
    with c1:
        st.markdown('<div class="insight-card">', unsafe_allow_html=True)
        st.markdown("<h4 style='color: #F8FAFC;'>Top 10 Revenue Categories</h4>", unsafe_allow_html=True)
        cat_df = SalesAnalyticsEngine.get_revenue_by_category(items_df, products_df, trans_df, top_n=10)
        fig_c = px.bar(
            cat_df, x="revenue", y="category", orientation="h",
            text="revenue", color="revenue",
            color_continuous_scale="Purples"
        )
        fig_c.update_traces(texttemplate="$%{text:,.0f}", textposition="inside")
        fig_c.update_layout(yaxis=dict(autorange="reversed"))
        apply_dark_theme(fig_c, height=350)
        st.plotly_chart(fig_c, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with c2:
        st.markdown('<div class="insight-card">', unsafe_allow_html=True)
        st.markdown("<h4 style='color: #F8FAFC;'>Regional Sales Performance (Top States)</h4>", unsafe_allow_html=True)
        reg_df = SalesAnalyticsEngine.get_regional_sales(orders_df, items_df, customers_df)
        fig_reg = px.bar(
            reg_df.head(10), x="state", y="revenue",
            text="orders", color="revenue",
            color_continuous_scale="Blues"
        )
        fig_reg.update_traces(texttemplate="%{text} orders", textposition="outside")
        apply_dark_theme(fig_reg, height=350)
        st.plotly_chart(fig_reg, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)


# ==============================================================================
# MODULE 6: CUSTOMER 360
# ==============================================================================
def render_customer_360_view(user: Dict[str, Any], perms: Dict[str, Any]):
    is_mgr = user["role"] == "manager"
    has_sensitive = check_module_permission(perms, "SENSITIVE_CUSTOMER_DETAILS", "VIEW", is_mgr)
    render_header("Customer 360 Degree Intelligence Profile", "Individual customer drill-down, lifetime value, chronological purchase timeline, and delivery experience.", badge="Customer 360", role=user["role"])

    data = pipeline.data_cache
    customers_df = data.get("customers", pd.DataFrame())
    orders_df = data.get("orders", pd.DataFrame())
    items_df = data.get("order_items", pd.DataFrame())
    payments_df = data.get("order_payments", pd.DataFrame())
    reviews_df = data.get("order_reviews", pd.DataFrame())
    products_df = data.get("products", pd.DataFrame())

    if customers_df.empty:
        st.warning("Customer data not available.")
        return

    # Search Bar
    st.markdown('<div class="insight-card">', unsafe_allow_html=True)
    c_s1, c_s2 = st.columns([3, 1])
    with c_s1:
        search_query = st.text_input("🔍 Search Customer (by Unique ID, Customer ID, City, or State)", placeholder="e.g. sao paulo or uniq_")
    with c_s2:
        search_btn = st.button("Search Customer", use_container_width=True)

    matches = Customer360Engine.search_customers(search_query or "a", customers_df, orders_df, items_df, limit=10)

    if not matches.empty:
        # Mask sensitive data if needed
        disp_matches = mask_sensitive_data(matches, has_sensitive)
        selected_uid = st.selectbox("Select Customer to Profile", matches["customer_unique_id"].tolist())
    else:
        st.info("No matching customers found.")
        st.markdown('</div>', unsafe_allow_html=True)
        return

    st.markdown('</div>', unsafe_allow_html=True)

    # Build 360 Profile
    profile = Customer360Engine.get_customer_profile(
        customer_unique_id=selected_uid,
        customers_df=customers_df,
        orders_df=orders_df,
        items_df=items_df,
        payments_df=payments_df,
        reviews_df=reviews_df,
        products_df=products_df,
        segment_df=pipeline.customer_segments,
    )

    if not profile:
        st.error("Could not construct 360 profile for this customer.")
        return

    # Role-based PII Masking
    disp_cust_id = profile["sample_customer_id"] if has_sensitive else f"***{profile['sample_customer_id'][-4:]}"
    disp_zip = profile["zip_code"] if has_sensitive else "***"

    if not has_sensitive:
        st.caption("🔒 Sensitive Customer Details (Customer ID, Postal Code) are masked according to your role permissions.")

    # Profile Hero Banner
    st.markdown(
        f"""
        <div class="insight-card" style="border-left: 4px solid #6366F1;">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <div>
                    <h3 style="color: #FFFFFF; margin-bottom: 4px;">Customer Profile: {disp_cust_id}</h3>
                    <p style="color: #94A3B8; font-size: 0.9rem; margin-bottom: 0;">
                        Location: <b>{profile['city']}, {profile['state']}</b> (ZIP: {disp_zip}) | 
                        Segment: <span class="badge-pill">{profile['segment_name']}</span>
                    </p>
                </div>
                <div style="text-align: right;">
                    <div style="font-size: 1.6rem; font-weight: 800; color: #10B981;">${profile['total_spending']:,.2f}</div>
                    <div style="font-size: 0.8rem; color: #94A3B8;">Cumulative Spend</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 360 Profile KPI Cards
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Total Orders", f"{profile['total_orders']}", "Lifetime Purchases", icon="🛍️")
    with k2:
        render_kpi_card("Average Order Value", f"${profile['aov']:.2f}", "Basket Value", icon="🏷️")
    with k3:
        render_kpi_card("Delivery Satisfaction", f"{profile['avg_review_rating']:.1f} / 5.0", "CSAT Rating", is_positive=profile['avg_review_rating'] >= 4.0, icon="⭐")
    with k4:
        render_kpi_card("Delivery Track Record", profile["delivery_experience"], f"{profile['avg_delivery_days']:.1f}d Avg Transit", is_positive="Detected" not in profile["delivery_experience"], icon="🚚")

    # Purchase Timeline & Details
    tab_tl, tab_pref = st.tabs(["🕒 Chronological Order Timeline", "🛒 Behavioral & Review Records"])

    with tab_tl:
        st.markdown('<div class="insight-card">', unsafe_allow_html=True)
        st.markdown("<h4 style='color: #F8FAFC;'>Purchase History</h4>", unsafe_allow_html=True)
        if profile["timeline"]:
            tl_df = pd.DataFrame(profile["timeline"])
            st.dataframe(tl_df, use_container_width=True, hide_index=True)
        else:
            st.info("No recorded transactions.")
        st.markdown('</div>', unsafe_allow_html=True)

    with tab_pref:
        st.markdown('<div class="insight-card">', unsafe_allow_html=True)
        c_pref1, c_pref2 = st.columns(2)
        with c_pref1:
            st.markdown("<p style='font-weight: 600; color: #38BDF8;'>Preferred Product Categories:</p>", unsafe_allow_html=True)
            for cat in profile["preferred_categories"]:
                st.markdown(f"- 🏷️ {cat}")
            st.markdown("<p style='font-weight: 600; color: #38BDF8; margin-top: 16px;'>Payment Methods Used:</p>", unsafe_allow_html=True)
            for pm in profile["payment_methods"]:
                st.markdown(f"- 💳 {pm}")
        with c_pref2:
            st.markdown("<p style='font-weight: 600; color: #38BDF8;'>Customer Reviews & Comments:</p>", unsafe_allow_html=True)
            if profile["reviews"]:
                for r in profile["reviews"]:
                    st.markdown(f"⭐ **{r['score']} Stars**: \"{r['comment']}\"")
            else:
                st.write("No review feedback recorded.")
        st.markdown('</div>', unsafe_allow_html=True)


# ==============================================================================
# MODULE 7: CUSTOMER SEGMENTATION (RFM & K-MEANS)
# ==============================================================================
def render_customer_segmentation_view(user: Dict[str, Any], perms: Dict[str, Any]):
    render_header("Explainable Customer Segmentation", "Behavioral RFM analysis and standardized K-Means clustering with documented business rules.", badge="Machine Learning", role=user["role"])

    profiles = pipeline.segment_profiles
    cust_segments = pipeline.customer_segments

    if profiles.empty or cust_segments.empty:
        st.warning("Customer segmentation has not been computed yet.")
        if st.button("Run RFM & K-Means Clustering Now", type="primary"):
            pipeline.run_full_pipeline()
            st.rerun()
        return

    # Segment Cards Row
    cols = st.columns(len(profiles))
    for idx, (_, row) in enumerate(profiles.iterrows()):
        seg_info = SEGMENT_RECOMMENDATIONS.get(row["segment_name"], {"color": "#6366F1", "description": "", "action": ""})
        with cols[idx]:
            st.markdown(
                f"""
                <div class="kpi-container" style="border-top: 3px solid {seg_info['color']};">
                    <div class="kpi-title" style="color: {seg_info['color']};">{row['segment_name']}</div>
                    <div class="kpi-value">{row['customer_count']:,}</div>
                    <div style="font-size: 0.8rem; color: #94A3B8; margin-top: 4px;">
                        {row['customer_pct']:.1f}% Customers | <b>{row['revenue_pct']:.1f}% GMV</b>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("<div style='margin-top: 24px;'></div>", unsafe_allow_html=True)

    # 2D/3D Cluster Scatter & Segment Profiles Table
    sc_col1, sc_col2 = st.columns([1.5, 1.5])

    with sc_col1:
        st.markdown('<div class="insight-card">', unsafe_allow_html=True)
        st.markdown("<h4 style='color: #F8FAFC;'>RFM Cluster Visualization (Recency vs Monetary)</h4>", unsafe_allow_html=True)
        fig_scatter = px.scatter(
            cust_segments.sample(min(len(cust_segments), 600), random_state=42),
            x="recency", y="monetary",
            color="segment_name",
            size="frequency",
            hover_data=["customer_unique_id"],
            log_y=True,
            color_discrete_sequence=["#10B981", "#3B82F6", "#8B5CF6", "#F59E0B"]
        )
        apply_dark_theme(fig_scatter, height=360)
        st.plotly_chart(fig_scatter, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with sc_col2:
        st.markdown('<div class="insight-card">', unsafe_allow_html=True)
        st.markdown("<h4 style='color: #F8FAFC;'>Cluster Centroid Statistics</h4>", unsafe_allow_html=True)
        disp_profiles = profiles[["segment_name", "recency_mean", "frequency_mean", "monetary_mean", "customer_count", "revenue_pct"]].copy()
        disp_profiles.columns = ["Segment", "Avg Recency (d)", "Avg Freq", "Avg Monetary ($)", "Customers", "Revenue %"]
        st.dataframe(disp_profiles, use_container_width=True, hide_index=True)

        st.markdown("<h5 style='color: #94A3B8; margin-top: 16px;'>Strategic Action Guide:</h5>", unsafe_allow_html=True)
        for _, row in profiles.iterrows():
            rec = SEGMENT_RECOMMENDATIONS.get(row["segment_name"], {})
            st.markdown(f"- **{row['segment_name']}**: {rec.get('action', 'N/A')}")
        st.markdown('</div>', unsafe_allow_html=True)

    # Explainable Customer Segment Inspector
    st.markdown('<div class="insight-card">', unsafe_allow_html=True)
    st.markdown("<h4 style='color: #F8FAFC;'>Explainable Segment Membership Inspector</h4>", unsafe_allow_html=True)
    st.write("Demonstrates why any individual customer was classified into their specific segment.")

    sample_cust = st.selectbox("Inspect Customer Explanation", cust_segments["customer_unique_id"].head(20).tolist())
    c_row = cust_segments[cust_segments["customer_unique_id"] == sample_cust].iloc[0]

    explanation = CustomerSegmenter.explain_segment_membership(
        recency=c_row["recency"],
        frequency=c_row["frequency"],
        monetary=c_row["monetary"],
        segment_name=c_row["segment_name"],
        avg_recency=cust_segments["recency"].mean(),
        avg_monetary=cust_segments["monetary"].mean(),
    )
    st.info(explanation)
    st.markdown('</div>', unsafe_allow_html=True)


# ==============================================================================
# MODULE 8: DELIVERY INTELLIGENCE
# ==============================================================================
def render_delivery_intelligence_view(user: Dict[str, Any], perms: Dict[str, Any]):
    render_header("Delivery & Fulfillment Intelligence", "Carrier dispatch lead times, actual versus estimated transit variance, and logistics review correlation.", badge="Logistics Intelligence", role=user["role"])

    data = pipeline.data_cache
    orders_df = data.get("orders", pd.DataFrame())
    reviews_df = data.get("order_reviews", pd.DataFrame())
    customers_df = data.get("customers", pd.DataFrame())

    if orders_df.empty:
        st.warning("Orders data not available.")
        return

    deliv_kpis = DeliveryAnalyticsEngine.calculate_delivery_kpis(orders_df)

    d1, d2, d3, d4 = st.columns(4)
    with d1:
        render_kpi_card("Avg Delivery Days", f"{deliv_kpis['avg_delivery_days']:.1f} Days", "Door-to-Door", icon="⏱️")
    with d2:
        render_kpi_card("Carrier Dispatch", f"{deliv_kpis['avg_carrier_days']:.1f} Days", "Approval to Carrier", icon="🚚")
    with d3:
        render_kpi_card("Late Delivery Rate", f"{deliv_kpis['late_delivery_rate']:.1f}%", f"{deliv_kpis['late_count']} Delayed Orders", is_positive=deliv_kpis['late_delivery_rate'] < 10.0, icon="⚠️")
    with d4:
        render_kpi_card("Estimate Delta", f"{deliv_kpis['avg_estimate_error_days']:+.1f} Days", "Actual vs Promised", is_positive=deliv_kpis['avg_estimate_error_days'] <= 0, icon="🎯")

    # Review Correlation & Regional Delivery
    c_rev, c_reg = st.columns(2)

    with c_rev:
        st.markdown('<div class="insight-card">', unsafe_allow_html=True)
        st.markdown("<h4 style='color: #F8FAFC;'>Customer Rating vs Delivery Delay Impact</h4>", unsafe_allow_html=True)
        st.caption("Demonstrates statistical correlation between fulfillment delays and low review scores.")
        corr_df = DeliveryAnalyticsEngine.get_review_delivery_correlation(orders_df, reviews_df)
        if not corr_df.empty:
            fig_corr = px.bar(
                corr_df, x="delivery_bucket", y="avg_review_score",
                text="avg_review_score", color="avg_review_score",
                color_continuous_scale="RdYlGn", range_color=[1, 5]
            )
            fig_corr.update_traces(texttemplate="%{text:.2f} ⭐", textposition="outside")
            fig_corr.update_layout(yaxis=dict(range=[0, 5.5]))
            apply_dark_theme(fig_corr, height=340)
            st.plotly_chart(fig_corr, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with c_reg:
        st.markdown('<div class="insight-card">', unsafe_allow_html=True)
        st.markdown("<h4 style='color: #F8FAFC;'>Late Delivery Rate by Destination State</h4>", unsafe_allow_html=True)
        reg_del = DeliveryAnalyticsEngine.get_regional_delivery_performance(orders_df, customers_df)
        if not reg_del.empty:
            fig_reg = px.bar(
                reg_del.head(10), x="state", y="late_rate_pct",
                text="late_rate_pct", color="late_rate_pct",
                color_continuous_scale="Reds"
            )
            fig_reg.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
            apply_dark_theme(fig_reg, height=340)
            st.plotly_chart(fig_reg, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)


# ==============================================================================
# MODULE 9: SALES FORECASTING & ANOMALY DETECTION
# ==============================================================================
def render_sales_forecast_view(user: Dict[str, Any], perms: Dict[str, Any]):
    render_header("Sales Forecasting & Statistical Anomaly Detection", "Time-series revenue projection with confidence bounds, model evaluation (MAE, RMSE, MAPE), and Isolation Forest anomaly flags.", badge="Predictive ML", role=user["role"])

    forecast_df = pipeline.forecast_df
    metrics = pipeline.forecast_metrics
    anomalies_df = pipeline.anomalies_df

    if forecast_df.empty:
        st.warning("Forecasting models have not run yet.")
        return

    # Metrics Row
    m1, m2, m3, m4 = st.columns(4)
    with m1:
        render_kpi_card("Forecast Horizon", "30 Days Ahead", "Daily Projection", icon="📅")
    with m2:
        render_kpi_card("Mean Absolute Error (MAE)", f"${metrics.get('mae', 0.0):.2f}", "Holdout Test Set", icon="📐")
    with m3:
        render_kpi_card("Root Mean Sq Error (RMSE)", f"${metrics.get('rmse', 0.0):.2f}", "Holdout Test Set", icon="📊")
    with m4:
        render_kpi_card("Mean Abs % Error (MAPE)", f"{metrics.get('mape', 0.0):.1f}%", "Accuracy Metric", is_positive=metrics.get('mape', 100) < 25, icon="🎯")

    # Time-Series Forecast Plot
    st.markdown('<div class="insight-card">', unsafe_allow_html=True)
    st.markdown("<h4 style='color: #F8FAFC;'>Historical Revenue & 30-Day Predictive Projection (with 90% Confidence Bounds)</h4>", unsafe_allow_html=True)

    fig_f = go.Figure()
    # Historical
    if not anomalies_df.empty:
        fig_f.add_trace(go.Scatter(
            x=anomalies_df["date"], y=anomalies_df["revenue"],
            name="Actual Historical Revenue", mode="lines",
            line=dict(color="#94A3B8", width=1.5)
        ))
    # Forecast
    fig_f.add_trace(go.Scatter(
        x=forecast_df["date"], y=forecast_df["predicted_revenue"],
        name="Predicted Revenue", mode="lines+markers",
        line=dict(color="#38BDF8", width=3)
    ))
    # Upper Bound
    fig_f.add_trace(go.Scatter(
        x=forecast_df["date"], y=forecast_df["upper_bound"],
        name="Upper Confidence Bound", mode="lines",
        line=dict(width=0), showlegend=False
    ))
    # Lower Bound
    fig_f.add_trace(go.Scatter(
        x=forecast_df["date"], y=forecast_df["lower_bound"],
        name="Lower Confidence Bound", mode="lines",
        fill="tonexty", fillcolor="rgba(56, 189, 248, 0.15)",
        line=dict(width=0), showlegend=True
    ))

    apply_dark_theme(fig_f, height=380)
    st.plotly_chart(fig_f, use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

    # Anomaly Detection Section
    st.markdown('<div class="insight-card">', unsafe_allow_html=True)
    st.markdown("<h4 style='color: #F8FAFC;'>Detected Business Anomalies (Isolation Forest & Rolling Z-Score)</h4>", unsafe_allow_html=True)

    flagged = anomalies_df[anomalies_df["is_anomaly"]].copy() if not anomalies_df.empty else pd.DataFrame()
    if not flagged.empty:
        fig_anom = go.Figure()
        fig_anom.add_trace(go.Scatter(
            x=anomalies_df["date"], y=anomalies_df["revenue"],
            name="Revenue Trend", mode="lines",
            line=dict(color="#64748B", width=1.5)
        ))
        spikes = flagged[flagged["anomaly_type"] == "REVENUE_SPIKE"]
        drops = flagged[flagged["anomaly_type"] == "REVENUE_DROP"]

        fig_anom.add_trace(go.Scatter(
            x=spikes["date"], y=spikes["revenue"],
            name="Revenue Spike", mode="markers",
            marker=dict(color="#10B981", size=10, symbol="triangle-up")
        ))
        fig_anom.add_trace(go.Scatter(
            x=drops["date"], y=drops["revenue"],
            name="Revenue Drop", mode="markers",
            marker=dict(color="#EF4444", size=10, symbol="triangle-down")
        ))
        apply_dark_theme(fig_anom, height=300)
        st.plotly_chart(fig_anom, use_container_width=True)

        disp_flagged = flagged[["date", "revenue", "rolling_mean", "z_score", "anomaly_type", "severity", "explanation"]].copy()
        disp_flagged["date"] = disp_flagged["date"].dt.strftime("%Y-%m-%d")
        disp_flagged["revenue"] = disp_flagged["revenue"].apply(lambda v: f"${v:,.2f}")
        disp_flagged["rolling_mean"] = disp_flagged["rolling_mean"].apply(lambda v: f"${v:,.2f}")
        disp_flagged["z_score"] = disp_flagged["z_score"].round(2)
        st.dataframe(disp_flagged, use_container_width=True, hide_index=True)
    else:
        st.info("No statistical anomalies detected in the current transaction window.")

    st.markdown('</div>', unsafe_allow_html=True)


# ==============================================================================
# MODULE 10: INSIGHT CENTER & OPPORTUNITY RADAR
# ==============================================================================
def render_insight_center_view(user: Dict[str, Any], perms: Dict[str, Any]):
    render_header("Insight Center & Strategic Opportunity Radar", "Evidence-linked business intelligence recommendation engine and cross-domain opportunity rankings.", badge="Insight Engine", role=user["role"])

    tab_rec, tab_rad = st.tabs(["💡 Evidence-Linked Recommendations", "🎯 Strategic Opportunity Radar"])

    with tab_rec:
        for ins in pipeline.insights:
            st.markdown(
                f"""
                <div class="insight-card" style="border-left: 4px solid #6366F1;">
                    <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 8px;">
                        <h4 style="color: #FFFFFF; margin-bottom: 0;">{ins['title']}</h4>
                        <span class="badge-pill">{ins['category']}</span>
                    </div>
                    <div style="margin-bottom: 10px;">
                        <span style="font-weight: 600; color: #38BDF8;">What Happened?</span>
                        <p style="color: #E2E8F0; margin-bottom: 6px;">{ins['what_happened']}</p>
                    </div>
                    <div style="margin-bottom: 10px;">
                        <span style="font-weight: 600; color: #F59E0B;">Why Did It Happen?</span>
                        <p style="color: #CBD5E1; margin-bottom: 6px;">{ins['why_happened']}</p>
                    </div>
                    <div style="background: rgba(15, 23, 42, 0.6); padding: 10px 14px; border-radius: 8px; margin-bottom: 10px;">
                        <span style="font-weight: 600; color: #10B981;">📊 Supporting Evidence:</span>
                        <p style="color: #94A3B8; font-size: 0.88rem; margin-bottom: 2px;">{ins['evidence']}</p>
                        <span style="font-size: 0.8rem; color: #64748B;">Method: {ins['source_method']} | Period: {ins['date_range']}</span>
                    </div>
                    <div style="margin-bottom: 10px;">
                        <span style="font-weight: 600; color: #EF4444;">Business Impact:</span>
                        <p style="color: #E2E8F0; margin-bottom: 6px;">{ins['business_impact']}</p>
                    </div>
                    <div>
                        <span style="font-weight: 600; color: #34D399;">Recommended Strategic Action:</span>
                        <p style="color: #FFFFFF; font-weight: 600; margin-bottom: 0;">👉 {ins['recommended_action']}</p>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with tab_rad:
        st.markdown('<div class="insight-card">', unsafe_allow_html=True)
        st.markdown("<h4 style='color: #F8FAFC;'>Cross-Domain Opportunity Rankings</h4>", unsafe_allow_html=True)
        st.caption("Combines sales momentum, churn risk, logistics bottlenecks, and anomalies to identify high-leverage business opportunities.")

        for opp in pipeline.opportunities:
            st.markdown(
                f"""
                <div class="opportunity-box">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
                        <span style="font-weight: 700; color: #F8FAFC; font-size: 1.05rem;">{opp['opportunity_title']}</span>
                        <div>
                            <span class="badge-pill" style="margin-right: 6px;">{opp['quadrant']}</span>
                            <span class="badge-granted">Confidence: {opp['confidence_score']}%</span>
                        </div>
                    </div>
                    <p style="color: #94A3B8; font-size: 0.88rem; margin-bottom: 6px;">{opp['signal_summary']}</p>
                    <div style="display: flex; justify-content: space-between; align-items: center; font-size: 0.85rem;">
                        <span style="color: #10B981; font-weight: 700;">Potential Value: {opp['potential_value']}</span>
                        <span style="color: #818CF8;">Leverage: {opp['actionable_leverage']}</span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        st.markdown('</div>', unsafe_allow_html=True)


# ==============================================================================
# MODULE 11: AI BUSINESS COPILOT
# ==============================================================================
def render_ai_copilot_view(user: Dict[str, Any], perms: Dict[str, Any]):
    is_mgr = user["role"] == "manager"
    render_header("Insight 360 AI Business Copilot", "Grounded natural language assistant executing controlled, permission-checked analytical functions without direct SQL exposure.", badge="Grounded AI", role=user["role"])

    copilot = AICopilotEngine(pipeline.data_cache)

    if "chat_history" not in st.session_state:
        st.session_state["chat_history"] = [
            {
                "role": "bot",
                "message": (
                    f"Hello {user['full_name']}! I am your Insight 360 Business Copilot. "
                    "I answer business questions using verified PostgreSQL data, analytical models, and permission-checked tools. "
                    "How can I assist your business decisions today?"
                ),
            }
        ]

    # Quick Question Chips
    st.markdown("<p style='font-weight: 600; color: #94A3B8; font-size: 0.85rem; margin-bottom: 8px;'>💡 SUGGESTED QUESTIONS (CLICK TO ASK):</p>", unsafe_allow_html=True)
    chip_cols = st.columns(4)
    chips = [
        "What was our total revenue?",
        "Which customer segment generates the most revenue?",
        "Why are customers receiving low delivery ratings?",
        "What is the expected revenue next month?",
    ]
    auto_query = None
    for idx, c in enumerate(chips):
        with chip_cols[idx]:
            if st.button(c, use_container_width=True):
                auto_query = c

    # Chat Container
    st.markdown('<div class="insight-card" style="min-height: 380px;">', unsafe_allow_html=True)
    for msg in st.session_state["chat_history"]:
        if msg["role"] == "user":
            st.markdown(f'<div class="chat-user-bubble">🧑‍💼 <b>You:</b> {msg["message"]}</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="chat-bot-bubble">⚡ <b>Insight 360 Copilot:</b><br>{msg["message"]}</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    # Input Form
    user_query = st.chat_input("Ask a business intelligence question...") or auto_query

    if user_query:
        st.session_state["chat_history"].append({"role": "user", "message": user_query})
        with st.spinner("Executing analytical dispatch and synthesizing response..."):
            res = copilot.ask(user_query, perms, is_manager=is_mgr)
            bot_text = res["answer"]
            if res.get("methodology"):
                bot_text += f"\n\n*Analytical Method: {res['methodology']}*"
            st.session_state["chat_history"].append({"role": "bot", "message": bot_text})
        st.rerun()


# ==============================================================================
# MODULE 12: SECURITY CENTER (RBAC & AUDIT LOGS)
# ==============================================================================
def render_security_center_view(user: Dict[str, Any], perms: Dict[str, Any]):
    is_mgr = user["role"] == "manager"
    render_header("Security Center & Access Control Administration", "Role-based user management, granular permission matrices, account status toggles, and compliance audit logs.", badge="RBAC Security", role=user["role"])

    if not is_mgr:
        st.error("🔒 Access Denied: Security Center is strictly restricted to Manager accounts. Your attempt has been logged.")
        log_audit_event(
            user_id=user["user_id"],
            user_role=user["role"],
            action="UNAUTHORIZED_PAGE_ACCESS",
            module="SECURITY_CENTER",
            status="DENIED",
            details="Employee attempted to access Security Center."
        )
        return

    tab_users, tab_perms, tab_audit = st.tabs(["👥 Employee Accounts", "🛡️ Granular Permission Matrix", "📜 System Audit Logs"])

    with tab_users:
        st.markdown('<div class="insight-card">', unsafe_allow_html=True)
        st.markdown("<h4 style='color: #F8FAFC;'>Active System Users</h4>", unsafe_allow_html=True)
        all_users = repo.get_all_users()
        st.dataframe(pd.DataFrame(all_users), use_container_width=True, hide_index=True)

        st.markdown("<hr style='border-color: rgba(255,255,255,0.08); margin: 20px 0;'>", unsafe_allow_html=True)
        st.markdown("<h4 style='color: #F8FAFC;'>Create New Employee Account</h4>", unsafe_allow_html=True)

        with st.form("create_user_form"):
            c_u1, c_u2 = st.columns(2)
            with c_u1:
                new_uname = st.text_input("Username", placeholder="e.g. jsmith")
                new_email = st.text_input("Email", placeholder="e.g. jsmith@insight360.com")
                new_fname = st.text_input("Full Name", placeholder="e.g. John Smith")
            with c_u2:
                new_pass = st.text_input("Password", type="password", placeholder="Set password")
                new_role = st.selectbox("Role", ["employee", "manager"])
                new_dept = st.text_input("Department", value="Analytics")

            create_submit = st.form_submit_button("Create Account")
            if create_submit:
                if not new_uname or not new_pass or not new_email:
                    st.error("Please fill in all required fields.")
                else:
                    pw_hash = hash_password(new_pass)
                    uid = repo.create_user(
                        username=new_uname,
                        email=new_email,
                        password_hash=pw_hash,
                        role=new_role,
                        full_name=new_fname,
                        department=new_dept,
                    )
                    if uid:
                        log_audit_event(
                            user_id=user["user_id"],
                            user_role="manager",
                            action="CREATE_USER",
                            module="SECURITY_CENTER",
                            status="SUCCESS",
                            details=f"Created user {new_uname} with role {new_role}."
                        )
                        st.success(f"User {new_uname} created successfully!")
                        st.rerun()
                    else:
                        st.error("Failed to create user. Username or email may already exist.")

        st.markdown('</div>', unsafe_allow_html=True)

    with tab_perms:
        st.markdown('<div class="insight-card">', unsafe_allow_html=True)
        st.markdown("<h4 style='color: #F8FAFC;'>Manage Granular Module Permissions</h4>", unsafe_allow_html=True)
        st.write("Changes made here take effect immediately on subsequent user requests and API calls.")

        target_username = st.selectbox("Select User to Edit Permissions", [u["username"] for u in all_users if u["username"] != "manager"])
        target_record = repo.get_user_by_username(target_username)

        if target_record:
            target_perms = repo.get_user_permissions(target_record["user_id"])

            # Account status toggle
            is_active_toggle = st.toggle("Account Active Status", value=target_record["is_active"])
            if is_active_toggle != target_record["is_active"]:
                repo.set_user_active_status(target_record["user_id"], is_active_toggle)
                log_audit_event(
                    user_id=user["user_id"],
                    user_role="manager",
                    action="TOGGLE_USER_STATUS",
                    module="SECURITY_CENTER",
                    status="SUCCESS",
                    details=f"Set user {target_username} active status to {is_active_toggle}."
                )
                st.rerun()

            st.markdown("<h5 style='color: #38BDF8; margin-top: 16px;'>Module Permission Controls:</h5>", unsafe_allow_html=True)

            for mod_k, mod_v in MODULES.items():
                m_perms = target_perms.get(mod_k, {})
                col_m_name, col_view, col_export = st.columns([2, 1, 1])
                with col_m_name:
                    st.write(f"**{mod_v['name']}** ({mod_v['category']})")
                with col_view:
                    v_val = st.checkbox("Can VIEW", value=m_perms.get("VIEW", False), key=f"view_{mod_k}_{target_username}")
                    if v_val != m_perms.get("VIEW", False):
                        repo.update_user_permission(target_record["user_id"], mod_k, "VIEW", v_val)
                        log_audit_event(
                            user_id=user["user_id"],
                            user_role="manager",
                            action="UPDATE_PERMISSION",
                            module="SECURITY_CENTER",
                            status="SUCCESS",
                            details=f"Updated VIEW permission for {target_username} on {mod_k} to {v_val}."
                        )
                with col_export:
                    e_val = st.checkbox("Can EXPORT", value=m_perms.get("EXPORT", False), key=f"exp_{mod_k}_{target_username}")
                    if e_val != m_perms.get("EXPORT", False):
                        repo.update_user_permission(target_record["user_id"], mod_k, "EXPORT", e_val)

        st.markdown('</div>', unsafe_allow_html=True)

    with tab_audit:
        st.markdown('<div class="insight-card">', unsafe_allow_html=True)
        st.markdown("<h4 style='color: #F8FAFC;'>Tamper-Evident Security Audit Logs</h4>", unsafe_allow_html=True)
        logs = get_audit_logs(limit=100)
        st.dataframe(pd.DataFrame(logs), use_container_width=True, hide_index=True)
        st.markdown('</div>', unsafe_allow_html=True)


# ==============================================================================
# MODULE 13: MY ACCESS & PERMISSIONS
# ==============================================================================
def render_my_access_view(user: Dict[str, Any], perms: Dict[str, Any]):
    render_header("My Access & Permissions Transparency", "Transparent, real-time audit of your assigned role, active permissions, and module restrictions.", badge="Security Transparency", role=user["role"])

    is_mgr = user["role"] == "manager"

    # User Profile Header Card
    st.markdown(
        f"""
        <div class="insight-card" style="border-left: 4px solid #10B981;">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <div>
                    <h3 style="color: #FFFFFF; margin-bottom: 4px;">User: {user['full_name']} (@{user['username']})</h3>
                    <p style="color: #94A3B8; font-size: 0.9rem; margin-bottom: 0;">
                        User ID: <code>{user['user_id']}</code> | Email: {user['email']} | Department: {user['department']}
                    </p>
                </div>
                <div>
                    <span class="badge-granted" style="font-size: 0.9rem; padding: 6px 14px;">Role: {user['role'].upper()}</span>
                    <span class="badge-granted" style="margin-left: 8px;">STATUS: ACTIVE</span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Permission Matrix View
    st.markdown('<div class="insight-card">', unsafe_allow_html=True)
    st.markdown("<h4 style='color: #F8FAFC; margin-bottom: 16px;'>Active Module Permission Breakdown</h4>", unsafe_allow_html=True)

    perm_records = []
    for mod_k, mod_v in MODULES.items():
        is_granted = check_module_permission(perms, mod_k, "VIEW", is_mgr)
        can_exp = check_module_permission(perms, mod_k, "EXPORT", is_mgr)
        can_man = check_module_permission(perms, mod_k, "MANAGE", is_mgr)

        perm_records.append({
            "Module": mod_v["name"],
            "Category": mod_v["category"],
            "Access Status": "GRANTED" if is_granted else "DENIED",
            "View": "✅ Yes" if is_granted else "❌ No",
            "Export": "✅ Yes" if can_exp else "❌ No",
            "Manage": "✅ Yes" if can_man else "❌ No",
        })

    p_df = pd.DataFrame(perm_records)

    # Display as styled badges/cards
    for _, row in p_df.iterrows():
        b_class = "badge-granted" if row["Access Status"] == "GRANTED" else "badge-denied"
        st.markdown(
            f"""
            <div style="display: flex; justify-content: space-between; align-items: center; padding: 10px 16px; background: rgba(15, 23, 42, 0.6); border-radius: 8px; margin-bottom: 8px;">
                <div>
                    <span style="font-weight: 700; color: #FFFFFF;">{row['Module']}</span>
                    <span style="color: #64748B; font-size: 0.82rem; margin-left: 8px;">({row['Category']})</span>
                </div>
                <div>
                    <span class="{b_class}">{row['Access Status']}</span>
                    <span style="font-size: 0.85rem; color: #94A3B8; margin-left: 12px;">View: {row['View']} | Export: {row['Export']}</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown('</div>', unsafe_allow_html=True)


# ==============================================================================
# MODULE 14: ABOUT PROJECT & VIVA DOCUMENTATION
# ==============================================================================
def render_about_project_view(user: Dict[str, Any], perms: Dict[str, Any]):
    render_header("About Project: INSIGHT 360", "Final-Year B.Tech Computer Science (Data Science) Project Documentation & System Architecture.", badge="B.Tech Viva Guide", role=user["role"])

    st.markdown(
        """
        <div class="insight-card">
            <h3 style="color: #38BDF8; margin-bottom: 8px;">Project Vision & Architecture</h3>
            <p style="color: #E2E8F0; font-size: 1.05rem; line-height: 1.6;">
                <b>INSIGHT 360</b> is an enterprise-grade AI-Powered Business Intelligence and Customer Analytics Platform. 
                Built to solve the critical enterprise disconnect between raw e-commerce logs and actionable executive decision-making, 
                Insight 360 enforces a verified linear pipeline:
                <br><br>
                <code style="color: #818CF8; font-size: 0.95rem;">Raw Data → Validation → Cleaning → PostgreSQL → Analytics → Machine Learning → Insights → AI Copilot → Business Decisions</code>
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    t1, t2, t3, t4 = st.tabs(["🏛️ System Architecture", "🔬 Data Science & ML Methodology", "🌍 UN SDG Mapping (SDG 8 & 9)", "🎓 Viva Defense Highlights"])

    with t1:
        st.markdown('<div class="insight-card">', unsafe_allow_html=True)
        st.markdown("<h4>7-Layer Enterprise Architecture</h4>", unsafe_allow_html=True)
        st.markdown(
            """
            1. **Layer 1: Ingestion & Data Sources**: Raw Brazilian E-Commerce dataset by Olist (9 relational CSVs) and custom CSV upload interfaces.
            2. **Layer 2: Data Engineering & Validation**: Automated deduplication, IQR outlier detection, median imputation, and multidimensional Data Quality scoring (0-100%).
            3. **Layer 3: Centralized Database Layer**: Enterprise PostgreSQL engine with SQLAlchemy ORM, relational indexing, parameterized SQL queries, and automatic local fallback.
            4. **Layer 4: Analytical & ML Intelligence**: RFM behavioral feature scaling, K-Means clustering, Double Exponential Smoothing forecasting, and Isolation Forest anomaly detection.
            5. **Layer 5: Evidence-Linked Insight Engine**: Translates analytical findings into structured business recommendations (What happened, Why, Evidence, Impact, Action).
            6. **Layer 6: Grounded AI Copilot**: Natural-language assistant executing controlled analytical functions without direct SQL exposure or hallucinated answers.
            7. **Layer 7: Security & Presentation**: Role-Based Access Control (RBAC), bcrypt hashing, full audit logging, and responsive dark SaaS UI.
            """
        )
        st.markdown('</div>', unsafe_allow_html=True)

    with t2:
        st.markdown('<div class="insight-card">', unsafe_allow_html=True)
        st.markdown("<h4>Core Machine Learning & Analytical Methodologies</h4>", unsafe_allow_html=True)
        st.markdown(
            """
            - **RFM Segmentation**: Features (Recency, Frequency, Monetary) are computed per unique customer, log-transformed to mitigate skew, scaled with `StandardScaler`, and clustered with `KMeans(k=4)`. Centroid rankings ground segment names (Champions, Loyal Customers, Potential Loyalists, At-Risk).
            - **Sales Forecasting**: Holt-Winters / Double Exponential Smoothing with level and trend components, generating 30-day forward forecasts with 90% confidence intervals, evaluated using MAE, RMSE, and MAPE on holdout test splits.
            - **Anomaly Detection**: Combines rolling 7-day Z-Score thresholds (|Z| > 2.5) with Scikit-learn's `IsolationForest` to flag revenue spikes, drops, and logistics bottlenecks.
            - **Delivery CSAT Correlation**: Bivariate delay analysis quantifying the empirical rating penalty associated with delayed delivery windows.
            """
        )
        st.markdown('</div>', unsafe_allow_html=True)

    with t3:
        st.markdown('<div class="insight-card">', unsafe_allow_html=True)
        st.markdown("<h4>United Nations Sustainable Development Goals (SDG) Alignment</h4>", unsafe_allow_html=True)
        col_sdg1, col_sdg2 = st.columns(2)
        with col_sdg1:
            st.markdown(
                """
                <div style="background: rgba(16, 185, 129, 0.1); border-left: 4px solid #10B981; padding: 14px 18px; border-radius: 8px;">
                    <h5 style="color: #34D399; margin-bottom: 4px;">🎯 SDG 8: Decent Work & Economic Growth</h5>
                    <p style="color: #CBD5E1; font-size: 0.88rem; margin-bottom: 0;">
                        Empowers small-to-medium digital merchants and operational teams with explainable analytics, eliminating guesswork, optimizing logistics efficiency, and promoting sustainable business scaling.
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with col_sdg2:
            st.markdown(
                """
                <div style="background: rgba(56, 189, 248, 0.1); border-left: 4px solid #38BDF8; padding: 14px 18px; border-radius: 8px;">
                    <h5 style="color: #38BDF8; margin-bottom: 4px;">🎯 SDG 9: Industry, Innovation & Infrastructure</h5>
                    <p style="color: #CBD5E1; font-size: 0.88rem; margin-bottom: 0;">
                        Fosters resilient digital infrastructure by demonstrating secure, role-governed data pipelines, grounded AI assistants, and enterprise data quality scoring.
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )
        st.markdown('</div>', unsafe_allow_html=True)

    with t4:
        st.markdown('<div class="insight-card">', unsafe_allow_html=True)
        st.markdown("<h4>Key Viva & Demonstration Highlights</h4>", unsafe_allow_html=True)
        st.markdown(
            """
            1. **Zero Hallucination AI Copilot**: Unlike generic LLM chat interfaces that invent numbers or risk SQL injection, the Copilot executes strict, pre-approved, permission-checked analytical functions.
            2. **Grounded Segments**: Clusters are assigned using documented mathematical characteristics rather than arbitrary subjective rules.
            3. **Resilient Data Engine**: Supports live PostgreSQL connections with automatic zero-configuration fallback to embedded analytical databases for portable vivas.
            4. **Enforced Security (RBAC)**: Role checks are implemented at the server/pipeline level, not just cosmetic CSS hiding.
            """
        )
        st.markdown('</div>', unsafe_allow_html=True)
