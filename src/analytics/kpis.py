"""
Insight 360 - Executive KPI Analytics Engine
Computes high-level business metrics: Total Revenue, Orders, Customers, AOV,
Delivery Time, Customer Satisfaction, and MoM Growth rates with dynamic filtering.
"""

from typing import Dict, Any, Optional
import pandas as pd
import numpy as np


class KPIEngine:
    """Computes executive and filtered e-commerce KPIs."""

    @staticmethod
    def calculate_executive_kpis(
        orders_df: pd.DataFrame,
        items_df: pd.DataFrame,
        reviews_df: Optional[pd.DataFrame] = None,
        customers_df: Optional[pd.DataFrame] = None,
        date_range: Optional[tuple] = None,
        category: Optional[str] = None,
        products_df: Optional[pd.DataFrame] = None,
    ) -> Dict[str, Any]:
        """
        Compute top-level business health KPIs with optional interactive filters.
        """
        if orders_df.empty or items_df.empty:
            return {
                "total_revenue": 0.0,
                "total_orders": 0,
                "total_customers": 0,
                "aov": 0.0,
                "avg_delivery_days": 0.0,
                "customer_satisfaction": 0.0,
                "mom_growth_pct": 0.0,
                "on_time_delivery_pct": 0.0,
            }

        # Merge orders and items
        merged = items_df.merge(orders_df, on="order_id", how="inner")

        # Join product category if filter requested
        if category and products_df is not None and not products_df.empty:
            merged = merged.merge(products_df[["product_id", "product_category_name"]], on="product_id", how="left")
            merged = merged[merged["product_category_name"] == category]

        # Ensure datetime parsing
        if "order_purchase_timestamp" in merged.columns and not pd.api.types.is_datetime64_any_dtype(merged["order_purchase_timestamp"]):
            merged["order_purchase_timestamp"] = pd.to_datetime(merged["order_purchase_timestamp"], errors="coerce")

        # Date range filtering
        if date_range and len(date_range) == 2 and date_range[0] and date_range[1]:
            start_dt, end_dt = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])
            merged = merged[(merged["order_purchase_timestamp"] >= start_dt) & (merged["order_purchase_timestamp"] <= end_dt)]

        if merged.empty:
            return {
                "total_revenue": 0.0,
                "total_orders": 0,
                "total_customers": 0,
                "aov": 0.0,
                "avg_delivery_days": 0.0,
                "customer_satisfaction": 0.0,
                "mom_growth_pct": 0.0,
                "on_time_delivery_pct": 0.0,
            }

        # Delivered or active orders revenue
        total_revenue = float(merged["price"].sum())
        total_orders = int(merged["order_id"].nunique())
        aov = round(total_revenue / total_orders, 2) if total_orders > 0 else 0.0

        # Unique customers
        if customers_df is not None and not customers_df.empty and "customer_id" in merged.columns:
            m_cust = merged.merge(customers_df, on="customer_id", how="inner")
            total_customers = int(m_cust["customer_unique_id"].nunique())
        else:
            total_customers = int(merged["customer_id"].nunique()) if "customer_id" in merged.columns else total_orders

        # Delivery days
        avg_delivery_days = 0.0
        on_time_pct = 0.0
        if "order_delivered_customer_date" in merged.columns and "order_purchase_timestamp" in merged.columns:
            deliv = merged.dropna(subset=["order_delivered_customer_date", "order_purchase_timestamp"]).copy()
            if not pd.api.types.is_datetime64_any_dtype(deliv["order_delivered_customer_date"]):
                deliv["order_delivered_customer_date"] = pd.to_datetime(deliv["order_delivered_customer_date"], errors="coerce")
            
            diff = (deliv["order_delivered_customer_date"] - deliv["order_purchase_timestamp"]).dt.total_seconds() / (24 * 3600)
            diff = diff[diff > 0]
            avg_delivery_days = round(float(diff.mean()), 1) if not diff.empty else 0.0

            if "order_estimated_delivery_date" in deliv.columns:
                est = pd.to_datetime(deliv["order_estimated_delivery_date"], errors="coerce")
                on_time = (deliv["order_delivered_customer_date"] <= est).sum()
                on_time_pct = round((on_time / len(deliv)) * 100.0, 1) if len(deliv) > 0 else 100.0

        # Customer Satisfaction
        satisfaction = 0.0
        if reviews_df is not None and not reviews_df.empty:
            merged_reviews = merged[["order_id"]].drop_duplicates().merge(reviews_df, on="order_id", how="inner")
            if not merged_reviews.empty and "review_score" in merged_reviews.columns:
                satisfaction = round(float(merged_reviews["review_score"].mean()), 2)

        # MoM Growth rate
        mom_growth = 0.0
        try:
            order_dates = merged[["order_id", "price", "order_purchase_timestamp"]].copy().dropna(subset=["order_purchase_timestamp"])
            order_dates["year_month"] = order_dates["order_purchase_timestamp"].dt.to_period("M")
            monthly_sales = order_dates.groupby("year_month")["price"].sum()
            if len(monthly_sales) >= 2:
                last_m = monthly_sales.iloc[-1]
                prev_m = monthly_sales.iloc[-2]
                if prev_m > 0:
                    mom_growth = round(((last_m - prev_m) / prev_m) * 100.0, 1)
        except Exception:
            mom_growth = 0.0

        return {
            "total_revenue": round(total_revenue, 2),
            "total_orders": total_orders,
            "total_customers": total_customers,
            "aov": aov,
            "avg_delivery_days": avg_delivery_days,
            "customer_satisfaction": satisfaction,
            "mom_growth_pct": mom_growth,
            "on_time_delivery_pct": on_time_pct,
        }
