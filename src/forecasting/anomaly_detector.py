"""
Insight 360 - Statistical & ML Anomaly Detection Engine
Identifies unusual revenue spikes, sudden sales drops, order volume collapses,
and delivery latency bottlenecks using Isolation Forest and statistical Z-Score thresholds.
"""

from typing import Dict, Any, List, Optional
import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest
from config.settings import settings


class AnomalyDetector:
    """Detects and explains e-commerce anomalies across revenue, volume, and logistics."""

    def __init__(self, z_threshold: float = settings.ANOMALY_ZSCORE_THRESHOLD, contamination: float = 0.04):
        self.z_threshold = z_threshold
        self.contamination = contamination

    def detect_revenue_anomalies(self, daily_sales_df: pd.DataFrame) -> pd.DataFrame:
        """
        Detect revenue anomalies using rolling statistics and Isolation Forest.
        Clearly distinguishes actual observations from expected values and detected anomalies.
        """
        if daily_sales_df.empty or len(daily_sales_df) < 7:
            return pd.DataFrame()

        df = daily_sales_df.copy().sort_values("date").reset_index(drop=True)

        # 7-day rolling baseline
        df["rolling_mean"] = df["revenue"].rolling(window=7, min_periods=1).mean()
        df["rolling_std"] = df["revenue"].rolling(window=7, min_periods=1).std().fillna(df["revenue"].std() or 1.0)

        # Z-Score
        df["z_score"] = (df["revenue"] - df["rolling_mean"]) / df["rolling_std"].replace(0, 1.0)

        # Isolation Forest
        iso = IsolationForest(contamination=self.contamination, random_state=42)
        X = df[["revenue", "z_score"]].values
        df["iso_forest_pred"] = iso.fit_predict(X)  # -1 indicates anomaly

        # Flag anomalies: Either high z-score (|z| > threshold) or IsoForest negative flag
        is_spike = (df["z_score"] > self.z_threshold) | ((df["iso_forest_pred"] == -1) & (df["revenue"] > df["rolling_mean"]))
        is_drop = (df["z_score"] < -self.z_threshold) | ((df["iso_forest_pred"] == -1) & (df["revenue"] < df["rolling_mean"]))

        df["is_anomaly"] = is_spike | is_drop
        df["anomaly_type"] = "NORMAL"
        df.loc[is_spike, "anomaly_type"] = "REVENUE_SPIKE"
        df.loc[is_drop, "anomaly_type"] = "REVENUE_DROP"

        # Severity
        df["severity"] = "LOW"
        df.loc[df["z_score"].abs() > 2.0, "severity"] = "MEDIUM"
        df.loc[df["z_score"].abs() > 3.0, "severity"] = "HIGH"
        df.loc[df["z_score"].abs() > 4.0, "severity"] = "CRITICAL"

        # Generate explainable text
        explanations = []
        for _, row in df.iterrows():
            if not row["is_anomaly"]:
                explanations.append("Within standard statistical bounds.")
            elif row["anomaly_type"] == "REVENUE_SPIKE":
                pct_above = ((row["revenue"] - row["rolling_mean"]) / row["rolling_mean"] * 100) if row["rolling_mean"] > 0 else 0
                explanations.append(
                    f"Revenue surged to ${row['revenue']:.2f} ({pct_above:+.1f}% above 7-day rolling average of ${row['rolling_mean']:.2f}, Z-Score: {row['z_score']:.2f}). Possible promotion or seasonal flash sale."
                )
            else:
                pct_below = ((row["rolling_mean"] - row["revenue"]) / row["rolling_mean"] * 100) if row["rolling_mean"] > 0 else 0
                explanations.append(
                    f"Revenue dropped sharply to ${row['revenue']:.2f} ({pct_below:.1f}% below rolling baseline of ${row['rolling_mean']:.2f}, Z-Score: {row['z_score']:.2f}). Investigate checkout gateway or stockouts."
                )

        df["explanation"] = explanations

        return df

    def detect_delivery_anomalies(self, orders_df: pd.DataFrame) -> pd.DataFrame:
        """Identify severe logistics bottlenecks and late delivery clusters."""
        if orders_df.empty:
            return pd.DataFrame()

        delivered = orders_df[orders_df["order_status"] == "delivered"].copy()
        delivered["order_purchase_timestamp"] = pd.to_datetime(delivered["order_purchase_timestamp"], errors="coerce")
        delivered["order_delivered_customer_date"] = pd.to_datetime(delivered["order_delivered_customer_date"], errors="coerce")
        delivered["order_estimated_delivery_date"] = pd.to_datetime(delivered["order_estimated_delivery_date"], errors="coerce")

        delivered = delivered.dropna(subset=["order_delivered_customer_date", "order_estimated_delivery_date"])
        delivered["delay_days"] = (
            delivered["order_delivered_customer_date"] - delivered["order_estimated_delivery_date"]
        ).dt.total_seconds() / (24 * 3600)

        # Anomalous delay: delayed by more than 7 days past estimate
        anomalies = delivered[delivered["delay_days"] > 7].copy()
        anomalies["severity"] = anomalies["delay_days"].apply(
            lambda d: "CRITICAL" if d > 14 else "HIGH"
        )
        anomalies["explanation"] = anomalies["delay_days"].apply(
            lambda d: f"Severe delivery delay of {d:.1f} days past the promised estimated delivery date."
        )

        return anomalies
