"""
Insight 360 - Delivery Intelligence Analytics
Analyzes fulfillment timelines, actual vs estimated delivery, carrier dispatch efficiency,
regional logistics latency, and delivery delay impact on customer satisfaction.
"""

from typing import Dict, Any, List, Optional
import pandas as pd
import numpy as np


class DeliveryAnalyticsEngine:
    """Computes fulfillment logistics intelligence and review correlations."""

    @staticmethod
    def calculate_delivery_kpis(orders_df: pd.DataFrame) -> Dict[str, Any]:
        """Compute core logistics fulfillment metrics."""
        if orders_df.empty:
            return {
                "avg_delivery_days": 0.0,
                "avg_carrier_days": 0.0,
                "late_delivery_rate": 0.0,
                "on_time_count": 0,
                "late_count": 0,
                "avg_estimate_error_days": 0.0,
            }

        delivered = orders_df[orders_df["order_status"] == "delivered"].copy()
        date_cols = [
            "order_purchase_timestamp",
            "order_approved_at",
            "order_delivered_carrier_date",
            "order_delivered_customer_date",
            "order_estimated_delivery_date",
        ]
        for col in date_cols:
            if col in delivered.columns and not pd.api.types.is_datetime64_any_dtype(delivered[col]):
                delivered[col] = pd.to_datetime(delivered[col], errors="coerce")

        delivered = delivered.dropna(subset=["order_purchase_timestamp", "order_delivered_customer_date"])
        if delivered.empty:
            return {
                "avg_delivery_days": 0.0,
                "avg_carrier_days": 0.0,
                "late_delivery_rate": 0.0,
                "on_time_count": 0,
                "late_count": 0,
                "avg_estimate_error_days": 0.0,
            }

        # Delivery days
        delivery_diff = (delivered["order_delivered_customer_date"] - delivered["order_purchase_timestamp"]).dt.total_seconds() / (24 * 3600)
        avg_delivery_days = round(float(delivery_diff[delivery_diff > 0].mean()), 1)

        # Carrier dispatch days
        carrier_diff = (delivered["order_delivered_carrier_date"] - delivered["order_purchase_timestamp"]).dt.total_seconds() / (24 * 3600)
        avg_carrier_days = round(float(carrier_diff[carrier_diff > 0].mean()), 1) if not carrier_diff.empty else 0.0

        # Late delivery analysis
        is_late = (delivered["order_delivered_customer_date"] > delivered["order_estimated_delivery_date"])
        late_count = int(is_late.sum())
        total_delivered = len(delivered)
        late_rate = round((late_count / total_delivered * 100), 1) if total_delivered > 0 else 0.0
        on_time_count = total_delivered - late_count

        # Estimate accuracy (Actual - Estimated, positive means late, negative means early)
        est_diff = (delivered["order_delivered_customer_date"] - delivered["order_estimated_delivery_date"]).dt.total_seconds() / (24 * 3600)
        avg_estimate_error = round(float(est_diff.mean()), 1)

        return {
            "avg_delivery_days": avg_delivery_days,
            "avg_carrier_days": avg_carrier_days,
            "late_delivery_rate": late_rate,
            "on_time_count": on_time_count,
            "late_count": late_count,
            "avg_estimate_error_days": avg_estimate_error,
        }

    @staticmethod
    def get_regional_delivery_performance(
        orders_df: pd.DataFrame, customers_df: pd.DataFrame
    ) -> pd.DataFrame:
        """Analyze delivery duration and late rate by destination state."""
        if orders_df.empty or customers_df.empty:
            return pd.DataFrame(columns=["state", "orders", "avg_delivery_days", "late_rate_pct"])

        delivered = orders_df[orders_df["order_status"] == "delivered"].copy()
        delivered["order_purchase_timestamp"] = pd.to_datetime(delivered["order_purchase_timestamp"], errors="coerce")
        delivered["order_delivered_customer_date"] = pd.to_datetime(delivered["order_delivered_customer_date"], errors="coerce")
        delivered["order_estimated_delivery_date"] = pd.to_datetime(delivered["order_estimated_delivery_date"], errors="coerce")
        delivered = delivered.dropna(subset=["order_purchase_timestamp", "order_delivered_customer_date"])

        merged = delivered.merge(customers_df[["customer_id", "customer_state"]], on="customer_id", how="inner")
        merged["delivery_days"] = (merged["order_delivered_customer_date"] - merged["order_purchase_timestamp"]).dt.total_seconds() / (24 * 3600)
        merged["is_late"] = merged["order_delivered_customer_date"] > merged["order_estimated_delivery_date"]

        agg = merged.groupby("customer_state").agg(
            orders=("order_id", "count"),
            avg_delivery_days=("delivery_days", "mean"),
            late_orders=("is_late", "sum"),
        ).reset_index()

        agg.rename(columns={"customer_state": "state"}, inplace=True)
        agg["avg_delivery_days"] = agg["avg_delivery_days"].round(1)
        agg["late_rate_pct"] = (agg["late_orders"] / agg["orders"] * 100).round(1)
        agg = agg.sort_values("orders", ascending=False).reset_index(drop=True)

        return agg

    @staticmethod
    def get_review_delivery_correlation(
        orders_df: pd.DataFrame, reviews_df: pd.DataFrame
    ) -> pd.DataFrame:
        """
        Evaluate customer review satisfaction scores against delivery performance buckets.
        Demonstrates causal link between logistics delays and negative reviews.
        """
        if orders_df.empty or reviews_df.empty:
            return pd.DataFrame(columns=["delivery_bucket", "order_count", "avg_review_score", "satisfaction_pct"])

        delivered = orders_df[orders_df["order_status"] == "delivered"].copy()
        delivered["order_delivered_customer_date"] = pd.to_datetime(delivered["order_delivered_customer_date"], errors="coerce")
        delivered["order_estimated_delivery_date"] = pd.to_datetime(delivered["order_estimated_delivery_date"], errors="coerce")
        delivered = delivered.dropna(subset=["order_delivered_customer_date", "order_estimated_delivery_date"])

        merged = delivered.merge(reviews_df[["order_id", "review_score"]], on="order_id", how="inner")
        if merged.empty:
            return pd.DataFrame()

        merged["delay_days"] = (
            merged["order_delivered_customer_date"] - merged["order_estimated_delivery_date"]
        ).dt.total_seconds() / (24 * 3600)

        # Categorize into intuitive delay buckets
        def assign_bucket(days):
            if days <= -3:
                return "Early by > 3 days"
            elif -3 < days <= 0:
                return "On-Time (Early 0-3d)"
            elif 0 < days <= 3:
                return "1 to 3 Days Late"
            elif 3 < days <= 7:
                return "4 to 7 Days Late"
            else:
                return "More than 7 Days Late"

        merged["delivery_bucket"] = merged["delay_days"].apply(assign_bucket)

        bucket_order = [
            "Early by > 3 days",
            "On-Time (Early 0-3d)",
            "1 to 3 Days Late",
            "4 to 7 Days Late",
            "More than 7 Days Late",
        ]

        agg = merged.groupby("delivery_bucket").agg(
            order_count=("order_id", "count"),
            avg_review_score=("review_score", "mean"),
        ).reset_index()

        agg["avg_review_score"] = agg["avg_review_score"].round(2)
        agg["satisfaction_pct"] = (agg["avg_review_score"] / 5.0 * 100).round(1)

        # Sort logically
        agg["sort_idx"] = agg["delivery_bucket"].apply(lambda b: bucket_order.index(b) if b in bucket_order else 99)
        agg = agg.sort_values("sort_idx").drop(columns=["sort_idx"]).reset_index(drop=True)

        return agg
