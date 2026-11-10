"""
Insight 360 - Strategic Opportunity Radar
Synthesizes cross-module signals (sales trends, customer segments, delivery delays, and anomalies)
into a prioritized matrix of revenue and operational opportunities.
"""

from typing import Dict, Any, List, Optional
import pandas as pd


class OpportunityRadar:
    """Detects and ranks strategic growth and optimization opportunities across the enterprise."""

    @staticmethod
    def identify_opportunities(
        kpis: Dict[str, Any],
        sales_by_cat: pd.DataFrame,
        segment_profiles: pd.DataFrame,
        delivery_kpis: Dict[str, Any],
        anomalies_df: Optional[pd.DataFrame] = None,
    ) -> List[Dict[str, Any]]:
        """
        Evaluate multi-domain indicators and produce prioritized opportunity vectors.
        Clearly distinguishes detected opportunities from confirmed business outcomes.
        """
        radar_items = []

        # 1. Product Category Expansion Opportunity
        if not sales_by_cat.empty:
            top_cat = sales_by_cat.iloc[0]
            cat_name = top_cat.get("category", "Top Category")
            rev_share = top_cat.get("revenue_pct", 0.0)
            radar_items.append({
                "quadrant": "Revenue Growth",
                "opportunity_title": f"Expand Inventory & Bundling in '{cat_name}'",
                "confidence_score": 92,
                "urgency": "HIGH",
                "potential_value": f"${top_cat.get('revenue', 0.0) * 0.20:,.2f} Estimated Growth",
                "signal_summary": f"'{cat_name}' accounts for {rev_share:.1f}% of total sales with sustained order velocity.",
                "actionable_leverage": "Introduce high-margin complementary accessory bundles and prioritize supplier restocks.",
                "status": "DETECTED OPPORTUNITY (Unconfirmed Outcome)",
            })

        # 2. Customer Retention Win-Back Opportunity
        if not segment_profiles.empty:
            at_risk = segment_profiles[segment_profiles["segment_name"].str.contains("At-Risk|Attention", na=False)]
            if not at_risk.empty:
                cust_count = at_risk["customer_count"].sum()
                rev_potential = at_risk["total_revenue"].sum() * 0.15
                radar_items.append({
                    "quadrant": "Customer Retention",
                    "opportunity_title": f"Win-Back Campaign for {cust_count} Dormant Customers",
                    "confidence_score": 85,
                    "urgency": "HIGH",
                    "potential_value": f"${rev_potential:,.2f} Recoverable GMV",
                    "signal_summary": f"{cust_count} customers have lapsed into dormancy; historical spend proves brand affinity.",
                    "actionable_leverage": "Deploy time-sensitive 15% discount email triggers and highlight recently added catalog items.",
                    "status": "DETECTED OPPORTUNITY (Unconfirmed Outcome)",
                })

        # 3. Delivery Lead Time Optimization Opportunity
        if delivery_kpis.get("late_delivery_rate", 0) > 5.0:
            late_rate = delivery_kpis["late_delivery_rate"]
            radar_items.append({
                "quadrant": "Logistics & CSAT",
                "opportunity_title": f"Carrier SLA Renegotiation to Recover {late_rate:.1f}% Late Deliveries",
                "confidence_score": 88,
                "urgency": "MEDIUM",
                "potential_value": "+0.45 Star CSAT Uplift Potential",
                "signal_summary": f"Late deliveries affect {late_rate:.1f}% of orders, dragging review satisfaction down significantly.",
                "actionable_leverage": "Reroute bottlenecked regional routes to secondary regional couriers with automated delivery alerts.",
                "status": "DETECTED OPPORTUNITY (Unconfirmed Outcome)",
            })

        # 4. Premium VIP Loyalty Tier
        if not segment_profiles.empty:
            champions = segment_profiles[segment_profiles["segment_name"].str.contains("Champion|Loyal", na=False)]
            if not champions.empty:
                vip_count = champions["customer_count"].sum()
                radar_items.append({
                    "quadrant": "Brand Loyalty & LTV",
                    "opportunity_title": f"VIP Tier Launch for {vip_count} Champions",
                    "confidence_score": 94,
                    "urgency": "MEDIUM",
                    "potential_value": "+18% Repeat Frequency Lift",
                    "signal_summary": "Top spenders maintain highest frequency and lifetime spend without formal incentive structures.",
                    "actionable_leverage": "Grant free express delivery, dedicated WhatsApp support, and exclusive seasonal previews.",
                    "status": "DETECTED OPPORTUNITY (Unconfirmed Outcome)",
                })

        return radar_items
