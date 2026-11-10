"""
Insight 360 - Explainable Customer Segmentation (K-Means & RFM)
Applies feature scaling, K-Means clustering, grounded segment labeling,
centroid profiling, and strategic marketing recommendations.
"""

from typing import Dict, Any, List, Tuple, Optional
import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans


SEGMENT_RECOMMENDATIONS = {
    "Champions": {
        "description": "High frequency, high monetary value, and recent purchases. Your best customers.",
        "action": "Reward with VIP loyalty perks, early access to new releases, and advocate programs.",
        "color": "#10B981",  # Emerald Green
    },
    "Loyal Customers": {
        "description": "Consistent buyers with strong lifetime spend and steady engagement.",
        "action": "Upsell higher-tier products, offer bundle incentives, and solicit reviews.",
        "color": "#3B82F6",  # Electric Blue
    },
    "Potential Loyalists": {
        "description": "Recent shoppers with average order value who show repeat potential.",
        "action": "Offer personalized product recommendations and time-limited discount coupons.",
        "color": "#8B5CF6",  # Violet
    },
    "New Customers": {
        "description": "Transacted recently for the first time. Engagement window is open.",
        "action": "Provide welcoming onboarding emails, seamless support, and a second-order incentive.",
        "color": "#06B6D4",  # Cyan
    },
    "At-Risk Customers": {
        "description": "Substantial spend in the past, but haven't purchased in a significant duration.",
        "action": "Trigger win-back email campaigns, targeted surveys, and renewal discounts.",
        "color": "#F59E0B",  # Amber
    },
    "Customers Needing Attention": {
        "description": "Low frequency, low spend, and long period since transaction.",
        "action": "Re-engage via seasonal reactivation broadcasts or low-friction clearance offers.",
        "color": "#EF4444",  # Rose Red
    },
}


class CustomerSegmenter:
    """Performs K-Means clustering on scaled RFM vectors and generates explainable profiles."""

    def __init__(self, n_clusters: int = 4):
        self.n_clusters = n_clusters
        self.scaler = StandardScaler()
        self.model = None

    def fit_predict(self, rfm_df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        Fit K-Means on log-transformed scaled RFM data and return:
        1. Customer-level RFM dataframe with cluster and segment labels.
        2. Cluster centroid summary profile dataframe.
        """
        if rfm_df.empty or len(rfm_df) < self.n_clusters:
            return rfm_df, pd.DataFrame()

        df = rfm_df.copy()

        # Handle zeroes/negatives before log-transform
        rec_log = np.log1p(df["recency"].clip(lower=0))
        freq_log = np.log1p(df["frequency"].clip(lower=1))
        mon_log = np.log1p(df["monetary"].clip(lower=1))

        X = np.column_stack([rec_log, freq_log, mon_log])
        X_scaled = self.scaler.fit_transform(X)

        self.model = KMeans(n_clusters=self.n_clusters, random_state=42, n_init=10)
        df["cluster_id"] = self.model.fit_predict(X_scaled)

        # Profile raw cluster centroids
        profiles = df.groupby("cluster_id").agg(
            recency_mean=("recency", "mean"),
            frequency_mean=("frequency", "mean"),
            monetary_mean=("monetary", "mean"),
            customer_count=("customer_unique_id", "count"),
            total_revenue=("monetary", "sum"),
        ).reset_index()

        total_customers = len(df)
        total_rev = df["monetary"].sum()
        profiles["customer_pct"] = (profiles["customer_count"] / total_customers * 100).round(1)
        profiles["revenue_pct"] = (profiles["total_revenue"] / total_rev * 100).round(1) if total_rev > 0 else 0.0

        # Assign documented segment labels based on centroid characteristics
        # Rank clusters: lower recency is better (rank ascending), higher freq & monetary are better (rank descending)
        profiles["r_rank"] = profiles["recency_mean"].rank(ascending=True)   # 1 is lowest recency (most recent)
        profiles["f_rank"] = profiles["frequency_mean"].rank(ascending=False) # 1 is highest freq
        profiles["m_rank"] = profiles["monetary_mean"].rank(ascending=False)  # 1 is highest spend

        profiles["composite_score"] = profiles["r_rank"] + profiles["f_rank"] * 1.5 + profiles["m_rank"] * 1.5
        profiles = profiles.sort_values("composite_score").reset_index(drop=True)

        candidate_labels = [
            "Champions",
            "Loyal Customers",
            "Potential Loyalists",
            "At-Risk Customers",
            "Customers Needing Attention",
            "New Customers",
        ]

        cluster_to_label = {}
        for idx, row in profiles.iterrows():
            lbl = candidate_labels[idx] if idx < len(candidate_labels) else f"Segment {idx+1}"
            cluster_to_label[row["cluster_id"]] = lbl

        profiles["segment_name"] = profiles["cluster_id"].map(cluster_to_label)
        df["segment_name"] = df["cluster_id"].map(cluster_to_label)

        # Round display metrics
        profiles["recency_mean"] = profiles["recency_mean"].round(1)
        profiles["frequency_mean"] = profiles["frequency_mean"].round(2)
        profiles["monetary_mean"] = profiles["monetary_mean"].round(2)
        profiles["total_revenue"] = profiles["total_revenue"].round(2)

        return df, profiles

    @staticmethod
    def explain_segment_membership(
        recency: float,
        frequency: int,
        monetary: float,
        segment_name: str,
        avg_recency: float,
        avg_monetary: float
    ) -> str:
        """
        Produce a human-readable, grounded explanation of why a customer was assigned to their segment.
        Never relies on opaque black-box assertions.
        """
        reasons = []
        if recency < avg_recency:
            reasons.append(f"Recent engagement ({recency:.0f} days ago vs {avg_recency:.0f} day platform average)")
        else:
            reasons.append(f"Inactivity period of {recency:.0f} days exceeding the average")

        if frequency > 1:
            reasons.append(f"Repeat purchase history ({frequency} lifetime orders)")
        else:
            reasons.append("Single-order customer transaction")

        if monetary > avg_monetary:
            reasons.append(f"High cumulative spending (${monetary:.2f} above average of ${avg_monetary:.2f})")
        else:
            reasons.append(f"Total spending (${monetary:.2f}) below platform average")

        return f"Assigned to **{segment_name}** because of: {'; '.join(reasons)}."
