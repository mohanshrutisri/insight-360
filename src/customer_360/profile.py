"""
Insight 360 - Customer 360 Degree Intelligence
Aggregates end-to-end individual customer profiles: lifetime spending, timeline,
preferred categories, payment habits, review sentiments, and delivery track records.
"""

from typing import Dict, Any, List, Optional
import pandas as pd
import numpy as np


class Customer360Engine:
    """Extracts granular 360-degree profiles and chronological timelines for individual customers."""

    @staticmethod
    def get_customer_profile(
        customer_unique_id: str,
        customers_df: pd.DataFrame,
        orders_df: pd.DataFrame,
        items_df: pd.DataFrame,
        payments_df: Optional[pd.DataFrame] = None,
        reviews_df: Optional[pd.DataFrame] = None,
        products_df: Optional[pd.DataFrame] = None,
        segment_df: Optional[pd.DataFrame] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        Assemble comprehensive 360-degree intelligence for a single customer.
        """
        if customers_df.empty or orders_df.empty:
            return None

        # Filter customer records
        c_records = customers_df[customers_df["customer_unique_id"] == customer_unique_id]
        if c_records.empty:
            # Fallback check on customer_id directly
            c_records = customers_df[customers_df["customer_id"] == customer_unique_id]
            if c_records.empty:
                return None
            customer_unique_id = c_records.iloc[0]["customer_unique_id"]

        cust_ids = c_records["customer_id"].unique()
        city = c_records.iloc[0].get("customer_city", "Unknown")
        state = c_records.iloc[0].get("customer_state", "Unknown")
        zip_code = c_records.iloc[0].get("customer_zip_code_prefix", "Unknown")

        # Matching orders
        c_orders = orders_df[orders_df["customer_id"].isin(cust_ids)].copy()
        if c_orders.empty:
            return None

        for col in ["order_purchase_timestamp", "order_delivered_customer_date", "order_estimated_delivery_date"]:
            if col in c_orders.columns:
                c_orders[col] = pd.to_datetime(c_orders[col], errors="coerce")

        order_ids = c_orders["order_id"].unique()

        # Items & Spending
        c_items = items_df[items_df["order_id"].isin(order_ids)].copy() if not items_df.empty else pd.DataFrame()
        total_spending = float(c_items["price"].sum()) if not c_items.empty else 0.0
        total_freight = float(c_items["freight_value"].sum()) if not c_items.empty else 0.0
        total_orders = len(c_orders)
        aov = round(total_spending / total_orders, 2) if total_orders > 0 else 0.0

        # Last purchase date
        last_dt = c_orders["order_purchase_timestamp"].max()
        first_dt = c_orders["order_purchase_timestamp"].min()

        # Preferred categories
        top_categories = []
        if not c_items.empty and products_df is not None and not products_df.empty:
            m_items = c_items.merge(products_df[["product_id", "product_category_name"]], on="product_id", how="left")
            cat_counts = m_items["product_category_name"].value_counts().head(3)
            top_categories = [c.replace("_", " ").title() for c in cat_counts.index.tolist()]

        # Payment history
        payment_methods = []
        if payments_df is not None and not payments_df.empty:
            c_pay = payments_df[payments_df["order_id"].isin(order_ids)]
            if not c_pay.empty:
                payment_methods = c_pay["payment_type"].str.replace("_", " ").str.title().unique().tolist()

        # Reviews & satisfaction
        avg_rating = 0.0
        customer_reviews = []
        if reviews_df is not None and not reviews_df.empty:
            c_rev = reviews_df[reviews_df["order_id"].isin(order_ids)]
            if not c_rev.empty:
                avg_rating = round(float(c_rev["review_score"].mean()), 1)
                for _, r in c_rev.iterrows():
                    customer_reviews.append({
                        "order_id": r["order_id"],
                        "score": int(r["review_score"]),
                        "comment": r.get("review_comment_message", "") or "No comment left.",
                    })

        # Delivery Experience
        deliv_experience = "Positive"
        late_orders = 0
        deliv_days_list = []
        for _, ord_row in c_orders.iterrows():
            if pd.notna(ord_row.get("order_delivered_customer_date")) and pd.notna(ord_row.get("order_purchase_timestamp")):
                diff = (ord_row["order_delivered_customer_date"] - ord_row["order_purchase_timestamp"]).total_seconds() / (24 * 3600)
                deliv_days_list.append(diff)
            if pd.notna(ord_row.get("order_delivered_customer_date")) and pd.notna(ord_row.get("order_estimated_delivery_date")):
                if ord_row["order_delivered_customer_date"] > ord_row["order_estimated_delivery_date"]:
                    late_orders += 1

        avg_deliv_days = round(float(np.mean(deliv_days_list)), 1) if deliv_days_list else 0.0
        if late_orders > 0:
            deliv_experience = f"Issues Detected ({late_orders} order(s) delayed)"

        # Segment lookup
        segment_name = "Standard Customer"
        if segment_df is not None and not segment_df.empty and "customer_unique_id" in segment_df.columns:
            seg_match = segment_df[segment_df["customer_unique_id"] == customer_unique_id]
            if not seg_match.empty and "segment_name" in seg_match.columns:
                segment_name = seg_match.iloc[0]["segment_name"]

        # Chronological Purchase Timeline
        timeline = []
        for _, ord_row in c_orders.sort_values("order_purchase_timestamp", ascending=False).iterrows():
            o_id = ord_row["order_id"]
            o_items = c_items[c_items["order_id"] == o_id] if not c_items.empty else pd.DataFrame()
            o_price = float(o_items["price"].sum()) if not o_items.empty else 0.0
            timeline.append({
                "order_id": o_id,
                "date": ord_row["order_purchase_timestamp"].strftime("%Y-%m-%d %H:%M") if pd.notna(ord_row["order_purchase_timestamp"]) else "N/A",
                "status": ord_row["order_status"].title(),
                "amount": round(o_price, 2),
                "items_count": len(o_items),
                "delivered_date": ord_row["order_delivered_customer_date"].strftime("%Y-%m-%d") if pd.notna(ord_row.get("order_delivered_customer_date")) else "Pending",
            })

        return {
            "customer_unique_id": customer_unique_id,
            "sample_customer_id": cust_ids[0],
            "city": city.title(),
            "state": state.upper(),
            "zip_code": zip_code,
            "total_orders": total_orders,
            "total_spending": round(total_spending, 2),
            "total_freight": round(total_freight, 2),
            "aov": aov,
            "first_purchase": first_dt.strftime("%Y-%m-%d") if pd.notna(first_dt) else "N/A",
            "last_purchase": last_dt.strftime("%Y-%m-%d") if pd.notna(last_dt) else "N/A",
            "preferred_categories": top_categories or ["Diverse Categories"],
            "payment_methods": payment_methods or ["Credit Card"],
            "avg_review_rating": avg_rating,
            "reviews": customer_reviews,
            "avg_delivery_days": avg_deliv_days,
            "delivery_experience": deliv_experience,
            "segment_name": segment_name,
            "timeline": timeline,
        }

    @staticmethod
    def search_customers(
        query: str,
        customers_df: pd.DataFrame,
        orders_df: pd.DataFrame,
        items_df: pd.DataFrame,
        limit: int = 15,
    ) -> pd.DataFrame:
        """Search customers by ID, unique ID, city, or state."""
        if customers_df.empty:
            return pd.DataFrame()

        q = query.strip().lower()
        matches = customers_df[
            customers_df["customer_unique_id"].str.lower().str.contains(q, na=False) |
            customers_df["customer_id"].str.lower().str.contains(q, na=False) |
            customers_df["customer_city"].str.lower().str.contains(q, na=False) |
            customers_df["customer_state"].str.lower().str.contains(q, na=False)
        ]

        if matches.empty:
            return pd.DataFrame()

        # Summarize for table display
        unique_matches = matches[["customer_unique_id", "customer_city", "customer_state"]].drop_duplicates().head(limit)
        return unique_matches
