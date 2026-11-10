"""
Insight 360 - Sales Intelligence Analytics
Provides multi-dimensional sales analysis: revenue trends, category breakdown,
payment distribution, regional metrics, and top-performing products.
"""

from typing import Dict, Any, List, Optional
import pandas as pd
import numpy as np


class SalesAnalyticsEngine:
    """Computes comprehensive sales intelligence and breakdowns."""

    @staticmethod
    def get_revenue_trends(
        orders_df: pd.DataFrame,
        items_df: pd.DataFrame,
        freq: str = "ME",  # 'D' for daily, 'W' for weekly, 'ME' for monthly
    ) -> pd.DataFrame:
        """
        Aggregate revenue, order volume, and average order value across time periods.
        """
        if orders_df.empty or items_df.empty:
            return pd.DataFrame(columns=["date", "revenue", "orders", "aov", "growth_pct"])

        merged = items_df.merge(orders_df[["order_id", "order_purchase_timestamp"]], on="order_id", how="inner")
        if not pd.api.types.is_datetime64_any_dtype(merged["order_purchase_timestamp"]):
            merged["order_purchase_timestamp"] = pd.to_datetime(merged["order_purchase_timestamp"], errors="coerce")
        merged = merged.dropna(subset=["order_purchase_timestamp"]).sort_values("order_purchase_timestamp")

        merged = merged.set_index("order_purchase_timestamp")
        
        # Resample
        grouped = merged.resample(freq).agg(
            revenue=("price", "sum"),
            orders=("order_id", "nunique"),
        ).reset_index()

        grouped.rename(columns={"order_purchase_timestamp": "date"}, inplace=True)
        grouped["revenue"] = grouped["revenue"].round(2)
        grouped["aov"] = (grouped["revenue"] / grouped["orders"].replace(0, np.nan)).fillna(0).round(2)
        grouped["growth_pct"] = grouped["revenue"].pct_change().fillna(0).mul(100).round(1)
        grouped["date_str"] = grouped["date"].dt.strftime("%Y-%m-%d" if freq == "D" else "%b %Y")

        return grouped

    @staticmethod
    def get_revenue_by_category(
        items_df: pd.DataFrame,
        products_df: pd.DataFrame,
        translation_df: Optional[pd.DataFrame] = None,
        top_n: int = 10,
    ) -> pd.DataFrame:
        """
        Calculate revenue, items sold, and percentage contribution by product category.
        Translates Portuguese category names to English if translations exist.
        """
        if items_df.empty or products_df.empty:
            return pd.DataFrame(columns=["category", "revenue", "units_sold", "revenue_pct"])

        merged = items_df.merge(products_df[["product_id", "product_category_name"]], on="product_id", how="left")
        merged["category"] = merged["product_category_name"].fillna("unclassified")

        if translation_df is not None and not translation_df.empty:
            merged = merged.merge(translation_df, left_on="category", right_on="product_category_name", how="left")
            merged["category"] = merged["product_category_name_english"].fillna(merged["category"])

        # Format category names nicely
        merged["category"] = merged["category"].astype(str).str.replace("_", " ").str.title()

        agg = merged.groupby("category").agg(
            revenue=("price", "sum"),
            units_sold=("order_item_id", "count"),
        ).reset_index()

        total_rev = agg["revenue"].sum()
        agg["revenue"] = agg["revenue"].round(2)
        agg["revenue_pct"] = (agg["revenue"] / total_rev * 100).round(1) if total_rev > 0 else 0.0
        agg = agg.sort_values(by="revenue", ascending=False).head(top_n).reset_index(drop=True)

        return agg

    @staticmethod
    def get_revenue_by_payment_type(payments_df: pd.DataFrame) -> pd.DataFrame:
        """
        Analyze sales volume, total value, and installment counts by payment method.
        """
        if payments_df.empty:
            return pd.DataFrame(columns=["payment_type", "total_value", "transactions", "pct_share"])

        agg = payments_df.groupby("payment_type").agg(
            total_value=("payment_value", "sum"),
            transactions=("order_id", "count"),
            avg_installments=("payment_installments", "mean"),
        ).reset_index()

        total_val = agg["total_value"].sum()
        agg["total_value"] = agg["total_value"].round(2)
        agg["avg_installments"] = agg["avg_installments"].round(1)
        agg["pct_share"] = (agg["total_value"] / total_val * 100).round(1) if total_val > 0 else 0.0
        agg["payment_type"] = agg["payment_type"].str.replace("_", " ").str.title()
        agg = agg.sort_values("total_value", ascending=False).reset_index(drop=True)

        return agg

    @staticmethod
    def get_top_products(
        items_df: pd.DataFrame,
        products_df: pd.DataFrame,
        translation_df: Optional[pd.DataFrame] = None,
        top_n: int = 10,
    ) -> pd.DataFrame:
        """Identify top-performing products by total revenue and unit velocity."""
        if items_df.empty or products_df.empty:
            return pd.DataFrame(columns=["product_id", "category", "revenue", "units_sold", "avg_price"])

        merged = items_df.merge(products_df[["product_id", "product_category_name"]], on="product_id", how="left")
        merged["category"] = merged["product_category_name"].fillna("unclassified")

        if translation_df is not None and not translation_df.empty:
            merged = merged.merge(translation_df, left_on="category", right_on="product_category_name", how="left")
            merged["category"] = merged["product_category_name_english"].fillna(merged["category"])

        merged["category"] = merged["category"].astype(str).str.replace("_", " ").str.title()

        agg = merged.groupby(["product_id", "category"]).agg(
            revenue=("price", "sum"),
            units_sold=("order_item_id", "count"),
            avg_price=("price", "mean"),
        ).reset_index()

        agg["revenue"] = agg["revenue"].round(2)
        agg["avg_price"] = agg["avg_price"].round(2)
        agg = agg.sort_values("revenue", ascending=False).head(top_n).reset_index(drop=True)

        return agg

    @staticmethod
    def get_regional_sales(
        orders_df: pd.DataFrame,
        items_df: pd.DataFrame,
        customers_df: pd.DataFrame,
    ) -> pd.DataFrame:
        """Aggregate sales and order volume across Brazilian states."""
        if orders_df.empty or items_df.empty or customers_df.empty:
            return pd.DataFrame(columns=["state", "revenue", "orders", "customers"])

        merged = items_df.merge(orders_df[["order_id", "customer_id"]], on="order_id", how="inner")
        merged = merged.merge(customers_df[["customer_id", "customer_state", "customer_city"]], on="customer_id", how="inner")

        agg = merged.groupby("customer_state").agg(
            revenue=("price", "sum"),
            orders=("order_id", "nunique"),
            customers=("customer_id", "nunique"),
        ).reset_index()

        agg.rename(columns={"customer_state": "state"}, inplace=True)
        agg["revenue"] = agg["revenue"].round(2)
        agg = agg.sort_values("revenue", ascending=False).reset_index(drop=True)

        return agg
