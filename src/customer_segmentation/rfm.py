"""
Insight 360 - RFM (Recency, Frequency, Monetary) Engine
Calculates behavioral transaction metrics for customer segmentation.
"""

from typing import Dict, Any, Tuple, Optional
from datetime import datetime
import pandas as pd
import numpy as np


class RFMEngine:
    """Computes Recency, Frequency, and Monetary metrics for unique customers."""

    @staticmethod
    def calculate_rfm(
        orders_df: pd.DataFrame,
        items_df: pd.DataFrame,
        customers_df: pd.DataFrame,
        reference_date: Optional[datetime] = None,
    ) -> pd.DataFrame:
        """
        Compute RFM table per customer_unique_id.
        - Recency: Days between last order and snapshot date.
        - Frequency: Number of unique orders placed.
        - Monetary: Total monetary sum of all purchased items.
        """
        if orders_df.empty or items_df.empty or customers_df.empty:
            return pd.DataFrame(columns=["customer_unique_id", "recency", "frequency", "monetary"])

        # Merge orders with items to get price, then with customers for unique_id
        merged = items_df.merge(orders_df[["order_id", "customer_id", "order_purchase_timestamp", "order_status"]], on="order_id", how="inner")
        merged = merged[merged["order_status"] != "canceled"]
        merged = merged.merge(customers_df[["customer_id", "customer_unique_id"]], on="customer_id", how="inner")

        if not pd.api.types.is_datetime64_any_dtype(merged["order_purchase_timestamp"]):
            merged["order_purchase_timestamp"] = pd.to_datetime(merged["order_purchase_timestamp"], errors="coerce")
        merged = merged.dropna(subset=["order_purchase_timestamp"])

        if merged.empty:
            return pd.DataFrame(columns=["customer_unique_id", "recency", "frequency", "monetary"])

        # Reference snapshot date is 1 day after latest order in dataset if not provided
        max_date = merged["order_purchase_timestamp"].max()
        ref_dt = reference_date or (max_date + pd.Timedelta(days=1))

        # Order-level aggregation first (to get true monetary spend per order)
        order_spend = merged.groupby(["order_id", "customer_unique_id", "order_purchase_timestamp"])["price"].sum().reset_index()

        # Customer-level RFM aggregation
        rfm = order_spend.groupby("customer_unique_id").agg(
            last_purchase=("order_purchase_timestamp", "max"),
            frequency=("order_id", "nunique"),
            monetary=("price", "sum"),
        ).reset_index()

        rfm["recency"] = (ref_dt - rfm["last_purchase"]).dt.total_seconds() / (24 * 3600)
        rfm["recency"] = rfm["recency"].round(1)
        rfm["monetary"] = rfm["monetary"].round(2)

        # Drop temporary last_purchase
        rfm = rfm.drop(columns=["last_purchase"])

        return rfm
