"""
Insight 360 - Analytics, Machine Learning & Copilot Test Suite
Validates KPIs, RFM & K-Means clustering, forecasting metrics, anomaly flags, and grounded AI responses.
"""

import pytest
import pandas as pd
from datetime import datetime
from src.analytics.kpis import KPIEngine
from src.customer_segmentation.rfm import RFMEngine
from src.customer_segmentation.clustering import CustomerSegmenter
from src.forecasting.forecaster import SalesForecaster
from src.forecasting.anomaly_detector import AnomalyDetector
from src.insights.engine import InsightEngine
from src.ai_copilot.copilot import AICopilotEngine
from src.security.rbac import MANAGER_DEFAULT_PERMISSIONS, EMPLOYEE_DEFAULT_PERMISSIONS


@pytest.fixture
def mock_dataset():
    """Create consistent sample transactional records."""
    customers = pd.DataFrame({
        "customer_id": ["c1", "c2", "c3", "c4"],
        "customer_unique_id": ["u1", "u2", "u1", "u3"],
        "customer_city": ["sao paulo", "campinas", "sao paulo", "curitiba"],
        "customer_state": ["SP", "SP", "SP", "PR"],
    })

    orders = pd.DataFrame({
        "order_id": ["o1", "o2", "o3", "o4"],
        "customer_id": ["c1", "c2", "c3", "c4"],
        "order_status": ["delivered", "delivered", "delivered", "delivered"],
        "order_purchase_timestamp": pd.to_datetime(["2023-01-01 10:00:00", "2023-01-10 12:00:00", "2023-02-01 14:00:00", "2023-02-15 16:00:00"]),
        "order_delivered_customer_date": pd.to_datetime(["2023-01-08 10:00:00", "2023-01-15 12:00:00", "2023-02-08 14:00:00", "2023-02-25 16:00:00"]),
        "order_estimated_delivery_date": pd.to_datetime(["2023-01-12 10:00:00", "2023-01-14 12:00:00", "2023-02-12 14:00:00", "2023-02-20 16:00:00"]),
    })

    items = pd.DataFrame({
        "order_id": ["o1", "o2", "o3", "o4"],
        "order_item_id": [1, 1, 1, 1],
        "product_id": ["p1", "p2", "p1", "p3"],
        "seller_id": ["s1", "s1", "s2", "s2"],
        "price": [100.0, 250.0, 150.0, 50.0],
        "freight_value": [15.0, 20.0, 15.0, 10.0],
    })

    reviews = pd.DataFrame({
        "order_id": ["o1", "o2", "o3", "o4"],
        "review_score": [5, 2, 5, 1],
    })

    return {"customers": customers, "orders": orders, "order_items": items, "order_reviews": reviews}


def test_kpi_engine_calculations(mock_dataset):
    """Verify executive KPI math: revenue, orders, customers, AOV, delivery time."""
    kpis = KPIEngine.calculate_executive_kpis(
        orders_df=mock_dataset["orders"],
        items_df=mock_dataset["order_items"],
        reviews_df=mock_dataset["order_reviews"],
        customers_df=mock_dataset["customers"],
    )

    assert kpis["total_revenue"] == 550.0
    assert kpis["total_orders"] == 4
    assert kpis["total_customers"] == 3  # u1 ordered twice
    assert kpis["aov"] == 137.5
    assert kpis["customer_satisfaction"] == 3.25


def test_rfm_and_kmeans_segmentation(mock_dataset):
    """Verify RFM calculation and K-Means cluster profiling."""
    rfm = RFMEngine.calculate_rfm(
        mock_dataset["orders"],
        mock_dataset["order_items"],
        mock_dataset["customers"],
    )

    assert len(rfm) == 3  # 3 unique customers: u1, u2, u3
    # u1 ordered o1 ($100) and o3 ($150) -> Monetary 250, Frequency 2
    u1_row = rfm[rfm["customer_unique_id"] == "u1"].iloc[0]
    assert u1_row["frequency"] == 2
    assert u1_row["monetary"] == 250.0

    # Clustering test (with small k)
    segmenter = CustomerSegmenter(n_clusters=2)
    labeled_rfm, profiles = segmenter.fit_predict(rfm)

    assert "segment_name" in labeled_rfm.columns
    assert len(profiles) == 2


def test_sales_forecasting_evaluation(mock_dataset):
    """Verify time series aggregation, forecasting, and evaluation metrics."""
    ts = SalesForecaster.prepare_time_series(mock_dataset["orders"], mock_dataset["order_items"], freq="D")
    assert not ts.empty
    assert "revenue" in ts.columns

    # Generate synthetic 20 days for stable model evaluation
    date_rng = pd.date_range("2023-01-01", periods=25, freq="D")
    synth_ts = pd.DataFrame({"date": date_rng, "revenue": [100 + i * 5 for i in range(25)]})

    forecaster = SalesForecaster(horizon=7, freq="D")
    future_df, metrics, test_df = forecaster.generate_forecast(synth_ts, test_periods=5)

    assert len(future_df) == 7
    assert "predicted_revenue" in future_df.columns
    assert "lower_bound" in future_df.columns
    assert "upper_bound" in future_df.columns
    assert "mae" in metrics
    assert "rmse" in metrics
    assert "mape" in metrics


def test_anomaly_detection():
    """Verify Z-score and Isolation Forest detection on intentional spikes and drops."""
    date_rng = pd.date_range("2023-01-01", periods=30, freq="D")
    revs = [100.0] * 30
    revs[10] = 950.0  # Obvious spike
    revs[20] = 5.0    # Obvious drop

    df = pd.DataFrame({"date": date_rng, "revenue": revs})
    detector = AnomalyDetector(z_threshold=2.0)
    flagged = detector.detect_revenue_anomalies(df)

    anom_rows = flagged[flagged["is_anomaly"]]
    assert len(anom_rows) >= 2
    types = anom_rows["anomaly_type"].tolist()
    assert "REVENUE_SPIKE" in types


def test_ai_copilot_grounded_dispatch(mock_dataset):
    """Verify AI Copilot executes controlled analytical tools and enforces permissions."""
    copilot = AICopilotEngine(mock_dataset)

    # Authorized manager query
    mgr_res = copilot.ask("What was our total revenue?", MANAGER_DEFAULT_PERMISSIONS, is_manager=True)
    assert mgr_res["status"] == "SUCCESS"
    assert "$550.00" in mgr_res["answer"]
    assert "evidence" in mgr_res

    # Permission check: employee querying restricted action
    restricted_perms = {"OVERVIEW": {"VIEW": False}}
    emp_res = copilot.ask("What was our total revenue?", restricted_perms, is_manager=False)
    assert emp_res["status"] == "DENIED"
    assert "Permission Denied" in emp_res["answer"]
