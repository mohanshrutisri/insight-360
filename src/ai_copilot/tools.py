"""
Insight 360 - AI Business Copilot Analytical Tools
Predefined, secure, permission-checked analytical functions executed by the AI Copilot.
Prevents unrestricted SQL injection and ensures strictly grounded responses.
"""

from typing import Dict, Any, List, Optional
import pandas as pd
from src.security.rbac import check_module_permission


class AnalyticalToolRegistry:
    """Pre-approved analytical dispatchers for AI Copilot queries."""

    def __init__(self, data_cache: Dict[str, pd.DataFrame]):
        self.data = data_cache

    def get_kpis(self, user_permissions: Dict[str, Any], is_manager: bool = False) -> Dict[str, Any]:
        """Fetch executive business KPIs."""
        if not check_module_permission(user_permissions, "OVERVIEW", "VIEW", is_manager):
            return {"error": "Permission Denied: User lacks VIEW access to Overview Dashboard."}

        from src.analytics.kpis import KPIEngine
        orders = self.data.get("orders", pd.DataFrame())
        items = self.data.get("order_items", pd.DataFrame())
        reviews = self.data.get("order_reviews", pd.DataFrame())
        customers = self.data.get("customers", pd.DataFrame())

        kpis = KPIEngine.calculate_executive_kpis(orders, items, reviews, customers)
        return {
            "status": "SUCCESS",
            "tool": "get_executive_kpis",
            "data": kpis,
            "methodology": "Aggregated from verified transactional orders and order items tables.",
        }

    def get_top_categories(self, user_permissions: Dict[str, Any], is_manager: bool = False, top_n: int = 5) -> Dict[str, Any]:
        """Retrieve top product categories by revenue."""
        if not check_module_permission(user_permissions, "SALES_INTEL", "VIEW", is_manager):
            return {"error": "Permission Denied: User lacks VIEW access to Sales Intelligence."}

        from src.analytics.sales_analytics import SalesAnalyticsEngine
        items = self.data.get("order_items", pd.DataFrame())
        products = self.data.get("products", pd.DataFrame())
        translations = self.data.get("product_category_translation", pd.DataFrame())

        cats = SalesAnalyticsEngine.get_revenue_by_category(items, products, translations, top_n=top_n)
        return {
            "status": "SUCCESS",
            "tool": "get_top_categories",
            "data": cats.to_dict(orient="records") if not cats.empty else [],
            "methodology": f"Ranked sum of price grouped by product category translation (Top {top_n}).",
        }

    def get_customer_segments(self, user_permissions: Dict[str, Any], is_manager: bool = False) -> Dict[str, Any]:
        """Retrieve customer segment distribution and revenue share."""
        if not check_module_permission(user_permissions, "CUSTOMER_SEGMENTATION", "VIEW", is_manager):
            return {"error": "Permission Denied: User lacks VIEW access to Customer Segmentation."}

        from src.customer_segmentation.rfm import RFMEngine
        from src.customer_segmentation.clustering import CustomerSegmenter

        orders = self.data.get("orders", pd.DataFrame())
        items = self.data.get("order_items", pd.DataFrame())
        customers = self.data.get("customers", pd.DataFrame())

        rfm = RFMEngine.calculate_rfm(orders, items, customers)
        segmenter = CustomerSegmenter(n_clusters=4)
        _, profiles = segmenter.fit_predict(rfm)

        return {
            "status": "SUCCESS",
            "tool": "get_customer_segments",
            "data": profiles.to_dict(orient="records") if not profiles.empty else [],
            "methodology": "K-Means clustering on standardized log-transformed RFM vectors.",
        }

    def explain_delivery_issues(self, user_permissions: Dict[str, Any], is_manager: bool = False) -> Dict[str, Any]:
        """Analyze logistics delays and their impact on customer reviews."""
        if not check_module_permission(user_permissions, "DELIVERY_INTEL", "VIEW", is_manager):
            return {"error": "Permission Denied: User lacks VIEW access to Delivery Intelligence."}

        from src.analytics.delivery_analytics import DeliveryAnalyticsEngine
        orders = self.data.get("orders", pd.DataFrame())
        reviews = self.data.get("order_reviews", pd.DataFrame())

        kpis = DeliveryAnalyticsEngine.calculate_delivery_kpis(orders)
        corr = DeliveryAnalyticsEngine.get_review_delivery_correlation(orders, reviews)

        return {
            "status": "SUCCESS",
            "tool": "explain_delivery_issues",
            "data": {
                "delivery_kpis": kpis,
                "review_impact": corr.to_dict(orient="records") if not corr.empty else [],
            },
            "methodology": "Fulfillment delta calculated as actual delivery timestamp minus estimated timestamp.",
        }

    def get_forecast_and_anomalies(self, user_permissions: Dict[str, Any], is_manager: bool = False) -> Dict[str, Any]:
        """Retrieve sales forecast and recent detected anomalies."""
        if not check_module_permission(user_permissions, "SALES_FORECAST", "VIEW", is_manager):
            return {"error": "Permission Denied: User lacks VIEW access to Forecasting & Anomaly Detection."}

        from src.forecasting.forecaster import SalesForecaster
        from src.forecasting.anomaly_detector import AnomalyDetector

        orders = self.data.get("orders", pd.DataFrame())
        items = self.data.get("order_items", pd.DataFrame())

        ts = SalesForecaster.prepare_time_series(orders, items, freq="D")
        forecaster = SalesForecaster(horizon=14, freq="D")
        future_df, metrics, _ = forecaster.generate_forecast(ts)

        detector = AnomalyDetector()
        anomalies = detector.detect_revenue_anomalies(ts)
        flagged = anomalies[anomalies["is_anomaly"]].tail(5)

        return {
            "status": "SUCCESS",
            "tool": "get_forecast_and_anomalies",
            "data": {
                "forecast_summary": {
                    "horizon_days": 14,
                    "expected_next_14d_revenue": round(float(future_df["predicted_revenue"].sum()), 2) if not future_df.empty else 0.0,
                    "evaluation_metrics": metrics,
                },
                "recent_anomalies": flagged[["date", "revenue", "anomaly_type", "severity", "explanation"]].to_dict(orient="records") if not flagged.empty else [],
            },
            "methodology": "Double Exponential Smoothing with 90% confidence bounds and Isolation Forest Z-score detection.",
        }
