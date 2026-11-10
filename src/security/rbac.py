"""
Insight 360 - Role-Based & Permission-Based Access Control (RBAC/PBAC)
Defines granular module permissions, access validation, and sensitive data masking.
"""

from typing import Dict, Any, List, Optional
import pandas as pd

# Core Platform Modules
MODULES = {
    "OVERVIEW": {
        "name": "Overview Dashboard",
        "description": "Executive KPI overview, trend graphs, and high-level business health.",
        "icon": "bar-chart-2",
        "category": "Analytics",
    },
    "DATA_CLEANING": {
        "name": "Data Cleaning",
        "description": "Upload CSVs, detect missing values, duplicates, and outliers.",
        "icon": "tool",
        "category": "Data Engineering",
    },
    "DATA_QUALITY": {
        "name": "Data Quality",
        "description": "Dataset profiling, quality score gauge (0-100), and validation logs.",
        "icon": "shield-check",
        "category": "Data Engineering",
    },
    "POSTGRES_DB": {
        "name": "PostgreSQL Data Management",
        "description": "PostgreSQL health status, schema inspector, analytical tables, query logs.",
        "icon": "database",
        "category": "Database",
    },
    "SALES_INTEL": {
        "name": "Sales Intelligence",
        "description": "Daily/weekly/monthly revenue, growth rate, top products, payment methods.",
        "icon": "trending-up",
        "category": "Analytics",
    },
    "CUSTOMER_360": {
        "name": "Customer 360",
        "description": "Individual customer profiles, purchase history, timeline, and delivery experience.",
        "icon": "users",
        "category": "Customer Intelligence",
    },
    "CUSTOMER_SEGMENTATION": {
        "name": "Customer Segmentation",
        "description": "RFM analysis and K-Means clustering with explainable segments.",
        "icon": "pie-chart",
        "category": "Customer Intelligence",
    },
    "DELIVERY_INTEL": {
        "name": "Delivery Intelligence",
        "description": "Lead time, late deliveries, seller performance, and review correlation.",
        "icon": "truck",
        "category": "Operations",
    },
    "SALES_FORECAST": {
        "name": "Sales Forecast & Anomalies",
        "description": "Time-series revenue forecasting, evaluation metrics, and anomaly detection.",
        "icon": "activity",
        "category": "Machine Learning",
    },
    "INSIGHT_CENTER": {
        "name": "Insight Center & Opportunity Radar",
        "description": "Evidence-linked business recommendations and opportunity matrix.",
        "icon": "zap",
        "category": "Strategy",
    },
    "AI_COPILOT": {
        "name": "AI Business Copilot",
        "description": "Grounded natural-language assistant executing controlled analytical functions.",
        "icon": "cpu",
        "category": "AI Integration",
    },
    "SECURITY_CENTER": {
        "name": "Security Center",
        "description": "User creation, role assignments, permission matrix, audit logs.",
        "icon": "lock",
        "category": "Administration",
    },
    "MY_ACCESS": {
        "name": "My Access & Permissions",
        "description": "Transparent visibility into assigned roles, rights, and allowed actions.",
        "icon": "eye",
        "category": "User Profile",
    },
    "ABOUT_PROJECT": {
        "name": "About Project",
        "description": "Architecture, methodology, SDG mapping, and viva documentation.",
        "icon": "info",
        "category": "Documentation",
    },
}

ACTIONS = ["VIEW", "CREATE", "EDIT", "DELETE", "EXPORT", "MANAGE"]

# Default Manager Permissions (Complete unrestricted access)
MANAGER_DEFAULT_PERMISSIONS = {
    mod: {act: True for act in ACTIONS} for mod in MODULES
}
MANAGER_DEFAULT_PERMISSIONS["SENSITIVE_CUSTOMER_DETAILS"] = {"VIEW": True}

# Default Employee Permissions (Curated operational access)
EMPLOYEE_DEFAULT_PERMISSIONS = {
    "OVERVIEW": {"VIEW": True, "CREATE": False, "EDIT": False, "DELETE": False, "EXPORT": True, "MANAGE": False},
    "SALES_INTEL": {"VIEW": True, "CREATE": False, "EDIT": False, "DELETE": False, "EXPORT": True, "MANAGE": False},
    "DELIVERY_INTEL": {"VIEW": True, "CREATE": False, "EDIT": False, "DELETE": False, "EXPORT": False, "MANAGE": False},
    "CUSTOMER_SEGMENTATION": {"VIEW": True, "CREATE": False, "EDIT": False, "DELETE": False, "EXPORT": False, "MANAGE": False},
    "CUSTOMER_360": {"VIEW": True, "CREATE": False, "EDIT": False, "DELETE": False, "EXPORT": False, "MANAGE": False},
    "INSIGHT_CENTER": {"VIEW": True, "CREATE": False, "EDIT": False, "DELETE": False, "EXPORT": False, "MANAGE": False},
    "AI_COPILOT": {"VIEW": True, "CREATE": False, "EDIT": False, "DELETE": False, "EXPORT": False, "MANAGE": False},
    "SALES_FORECAST": {"VIEW": True, "CREATE": False, "EDIT": False, "DELETE": False, "EXPORT": False, "MANAGE": False},
    "DATA_QUALITY": {"VIEW": True, "CREATE": False, "EDIT": False, "DELETE": False, "EXPORT": False, "MANAGE": False},
    "DATA_CLEANING": {"VIEW": False, "CREATE": False, "EDIT": False, "DELETE": False, "EXPORT": False, "MANAGE": False},
    "POSTGRES_DB": {"VIEW": False, "CREATE": False, "EDIT": False, "DELETE": False, "EXPORT": False, "MANAGE": False},
    "SECURITY_CENTER": {"VIEW": False, "CREATE": False, "EDIT": False, "DELETE": False, "EXPORT": False, "MANAGE": False},
    "MY_ACCESS": {"VIEW": True, "CREATE": False, "EDIT": False, "DELETE": False, "EXPORT": False, "MANAGE": False},
    "ABOUT_PROJECT": {"VIEW": True, "CREATE": False, "EDIT": False, "DELETE": False, "EXPORT": False, "MANAGE": False},
    "SENSITIVE_CUSTOMER_DETAILS": {"VIEW": False},
}


def check_module_permission(
    user_permissions: Dict[str, Any],
    module_key: str,
    action: str = "VIEW",
    is_manager: bool = False
) -> bool:
    """
    Check if a user has permission to perform an action on a module.
    Server-side authorization enforcement.
    """
    if is_manager:
        return True

    if not user_permissions:
        return False

    module_perms = user_permissions.get(module_key)
    if not module_perms:
        return False

    if isinstance(module_perms, dict):
        return bool(module_perms.get(action, False))
    elif isinstance(module_perms, bool):
        return module_perms if action == "VIEW" else False

    return False


def mask_sensitive_data(df: pd.DataFrame, has_sensitive_permission: bool) -> pd.DataFrame:
    """
    Mask sensitive columns (e.g. customer ID, zip code) for unauthorized roles.
    Never exposes raw PII to unauthorized employees.
    """
    if has_sensitive_permission or df.empty:
        return df

    masked_df = df.copy()

    for col in ["customer_id", "customer_unique_id"]:
        if col in masked_df.columns:
            masked_df[col] = masked_df[col].astype(str).apply(
                lambda val: f"***{val[-4:]}" if len(val) >= 4 else "***"
            )

    for col in ["customer_zip_code_prefix", "seller_zip_code_prefix"]:
        if col in masked_df.columns:
            masked_df[col] = "***"

    return masked_df
