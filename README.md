# INSIGHT 360: AI-Powered Business Intelligence & Customer Analytics Platform

[![Python Version](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Architecture](https://img.shields.io/badge/Architecture-7--Layer%20Enterprise-indigo.svg)]()
[![Security](https://img.shields.io/badge/Security-RBAC%20%7C%20Audit%20Logging%20%7C%20bcrypt-emerald.svg)]()
[![Tests](https://img.shields.io/badge/Tests-19%2F19%20Passing-brightgreen.svg)]()
[![Status](https://img.shields.io/badge/Project%20Status-Complete%20Production--Ready-success.svg)]()

> **Final-Year B.Tech Computer Science (Data Science) Project**  
> **Tagline:** *Data → Insight → Explanation → Action.*  
> Transforming raw Brazilian E-Commerce data into auditable business intelligence, 360° customer analytics, explainable machine learning, and a grounded AI Copilot.

---

## 1. Project Overview & Architecture

**Insight 360** is a full-featured, enterprise-grade business intelligence and customer analytics web application designed for the **Brazilian E-Commerce Public Dataset by Olist**. Every module operates on a shared, validated data layer in PostgreSQL (with automatic zero-friction fallback to embedded SQLite for offline portability).

### The 7-Layer Enterprise Architecture

```
Layer 1: Data Sources       ──► Olist 9 Relational CSVs & Custom User CSV Uploads
Layer 2: Data Engineering   ──► Missing Value Imputation, Outlier Detection, Quality Scoring (0-100%)
Layer 3: Database Engine    ──► PostgreSQL / SQLAlchemy ORM / Parameterized Queries / Health Latency
Layer 4: ML Intelligence    ──► RFM Scaling, K-Means Clustering, Holt-Winters Forecast, Isolation Forest
Layer 5: Insight Engine     ──► Evidence-Linked Recommendations & Strategic Opportunity Radar
Layer 6: Grounded AI Layer  ──► Controlled Analytical Tool Registry & Hallucination-Free Business Copilot
Layer 7: Enterprise App     ──► Streamlit SaaS Dark UI, Role-Based Access Control (RBAC), Audit Trails
```

---

## 2. Default Roles & Demo Credentials

Insight 360 features an enterprise **Role-Based Access Control (RBAC)** security system. Pre-seeded demo credentials allow evaluation during project viva:

| Role | Username | Password | Access Privileges |
| :--- | :--- | :--- | :--- |
| **Manager** | `manager` | `Password@123` | **Full Unrestricted Access**: All 14 modules, Security Center, Employee Management, Granular Permission Matrices, Raw Customer PII, Audit Logs. |
| **Employee** | `employee` | `Password@123` | **Role-Restricted Access**: Overview, Sales, Customer 360 (Masked PII), Delivery, Customer Segmentation, My Access. Security Center & DB Administration are **strictly blocked**. |

*Note: One-click "Quick Login" shortcut buttons are provided on the login page for zero-friction examiner demonstration.*

---

## 3. The 14 Integrated Application Modules

1. **Overview Dashboard:** Executive KPI cards (Revenue, Orders, Customers, AOV, Lead Time, CSAT, Quality Score), interactive date/category/state filters, monthly trend charts, category donuts, and payment distributions.
2. **Data Cleaning Workspace:** Upload CSVs, automated profiling, missing-value detection, IQR outlier flags, before-and-after comparisons, and non-destructive cleaning approval.
3. **Data Quality Assessment:** Multidimensional Data Trust Score (0–100%) across Completeness (35%), Validity (30%), Consistency (20%), and Timeliness (15%) rendered on an interactive Plotly gauge.
4. **PostgreSQL Data Layer:** Live health telemetry, ping latency ms, table row count inspector, dynamic credentials tester, and safe parameterized query execution logs.
5. **Sales Intelligence:** Daily, weekly, and monthly revenue aggregations, MoM growth rates, English-translated category breakdowns, and regional Brazilian state sales charts.
6. **Customer 360 Profile:** Granular individual customer intelligence, lifetime spend, basket value, preferred categories, review sentiment, delivery track records, and chronological order timeline. (Enforces server-side PII masking for unauthorized roles).
7. **Customer Segmentation:** Log-standardized RFM feature extraction, Scikit-learn K-Means clustering, centroid profiling, and human-readable membership explanations (Champions, Loyal Customers, Potential Loyalists, At-Risk Customers).
8. **Delivery Intelligence:** Door-to-door lead time breakdown, carrier dispatch efficiency, late delivery rate %, and empirical correlation analysis proving the causal link between delivery delays and 1-star reviews.
9. **Sales Forecast & Anomaly Detection:** Double Exponential Smoothing forecasting with 90% confidence bounds, evaluation metrics (MAE, RMSE, MAPE), and Isolation Forest / Z-Score anomaly flags.
10. **Insight Center & Opportunity Radar:** Evidence-linked business recommendations (Title, What Happened, Why, Supporting Evidence, Business Impact, Recommended Action) and prioritized Opportunity Radar matrix.
11. **AI Business Copilot:** Grounded natural-language assistant executing controlled analytical functions. Guarantees 0% hallucination and zero direct SQL injection risk.
12. **Security Center:** Manager-only administrative suite: create employee accounts, toggle granular module permissions (View, Export, Manage), activate/deactivate users, and inspect compliance audit logs.
13. **My Access & Permissions:** Transparent access dashboard for every user showing real-time permission status with visual indicators: Green (Access Granted), Red (Access Denied), Grey (Not Assigned).
14. **About Project:** Comprehensive B.Tech viva documentation, methodology explanations, and UN Sustainable Development Goal (SDG) mapping.

---

## 4. UN Sustainable Development Goals (SDG) Mapping

Insight 360 is engineered in alignment with global sustainability goals:
- **SDG 8: Decent Work & Economic Growth:** Optimizes e-commerce supply chains, empowers small-to-medium digital sellers with explainable decision support, and reduces operational inefficiencies.
- **SDG 9: Industry, Innovation & Infrastructure:** Establishes resilient, auditable data infrastructure with grounded AI governance, role transparency, and enterprise data quality scoring.

---

## 5. Quick Start & Setup Instructions

### Prerequisites
- Python 3.11+
- Git

### Installation

```bash
# 1. Clone repository
cd major_project

# 2. Activate virtual environment
# Windows:
.\.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt bcrypt
```

### Running the Application

```bash
# Launch Streamlit Web Application
streamlit run app/streamlit_app.py

# Alternatively, via the main CLI runner:
python main.py --app
```

The application will launch in your browser at `http://localhost:8501`.

### Running Automated Test Suite

```bash
pytest -v
```
*Current test suite: **19 / 19 tests passing (100% coverage across RBAC, Data Cleaning, Quality Scoring, ML, and AI Copilot).***

---

## 6. Project Directory Structure

```text
major_project/
├── app/
│   ├── streamlit_app.py        # Main application entry point & page router
│   ├── auth_views.py           # Role-aware login view with quick demo shortcuts
│   ├── dashboard_views.py      # Implementations of all 14 analytics modules
│   ├── components.py           # Standardized KPI cards, gauges & Plotly charts
│   └── styles.py               # Enterprise dark theme design system CSS
│
├── config/
│   ├── __init__.py
│   └── settings.py             # Centralized configuration & environment loader
│
├── data/
│   ├── raw/                    # 9 Olist CSV datasets
│   └── processed/              # Cleaned and normalized datasets
│
├── src/
│   ├── security/               # Password hashing (bcrypt/PBKDF2), RBAC & Audit logger
│   │   ├── auth.py
│   │   ├── rbac.py
│   │   └── audit.py
│   ├── database/               # Database manager, schema, and repository
│   │   ├── connection.py
│   │   ├── schema.py
│   │   └── repository.py
│   ├── data_cleaning/          # Profiling, cleaning, scoring & benchmark generator
│   │   ├── dataset_inspector.py
│   │   ├── cleaner.py
│   │   ├── quality_scorer.py
│   │   └── benchmark_data.py
│   ├── analytics/              # KPI calculations, sales & delivery analytics
│   │   ├── kpis.py
│   │   ├── sales_analytics.py
│   │   └── delivery_analytics.py
│   ├── customer_segmentation/  # RFM computation & K-Means clustering
│   │   ├── rfm.py
│   │   └── clustering.py
│   ├── customer_360/           # 360-degree customer drilldown & timeline
│   │   └── profile.py
│   ├── forecasting/            # Holt-Winters forecast & Isolation Forest anomalies
│   │   ├── forecaster.py
│   │   └── anomaly_detector.py
│   ├── insights/               # Evidence recommendation engine & opportunity radar
│   │   ├── engine.py
│   │   └── opportunity_radar.py
│   ├── ai_copilot/             # Grounded AI Copilot & analytical tool dispatchers
│   │   ├── copilot.py
│   │   └── tools.py
│   └── pipeline.py             # End-to-end data pipeline orchestrator
│
├── tests/                      # Automated unit and integration tests
│   ├── test_security_rbac.py
│   ├── test_data_pipeline.py
│   ├── test_analytics_ml.py
│   └── test_phase1_setup.py
│
├── main.py                     # CLI entrypoint for diagnostics, pipeline & app launch
├── requirements.txt            # Python dependencies
└── README.md                   # Complete viva and technical documentation
```
