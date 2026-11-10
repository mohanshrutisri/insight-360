"""
Insight 360 - Automated Data Cleaning & Transformation Pipeline
Cleans and standardizes raw datasets, handles missing values, detects outliers,
performs before-and-after comparison, and maintains transparent audit logs.
"""

from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional
from datetime import datetime, timezone
import pandas as pd
import numpy as np
from config.settings import settings


class DataCleaner:
    """Enterprise data cleaning engine for Olist e-commerce datasets."""

    def __init__(self, raw_dir: Path = settings.DATA_RAW_DIR, processed_dir: Path = settings.DATA_PROCESSED_DIR):
        self.raw_dir = Path(raw_dir)
        self.processed_dir = Path(processed_dir)
        self.processed_dir.mkdir(parents=True, exist_ok=True)
        self._cleaning_logs: List[Dict[str, Any]] = []

    def profile_and_recommend(self, df: pd.DataFrame, dataset_name: str) -> Dict[str, Any]:
        """
        Analyze dataset and produce actionable cleaning recommendations.
        """
        rows, cols = df.shape
        null_counts = df.isnull().sum().to_dict()
        duplicates = int(df.duplicated().sum())

        recommendations = []
        if duplicates > 0:
            recommendations.append({
                "type": "DEDUPLICATION",
                "severity": "HIGH",
                "description": f"Remove {duplicates} exact duplicate rows to prevent distorted metrics.",
                "action": "Drop exact duplicate rows.",
            })

        for col, count in null_counts.items():
            if count > 0:
                pct = (count / rows) * 100
                if "date" in col or "timestamp" in col:
                    action = "Impute with order status logic or retain null for unfulfilled stages."
                elif pd.api.types.is_numeric_dtype(df[col]):
                    action = "Impute with column median to resist outlier skew."
                else:
                    action = "Fill with standard 'unknown' label."
                recommendations.append({
                    "type": "MISSING_VALUES",
                    "column": col,
                    "severity": "HIGH" if pct > 20 else "MEDIUM",
                    "description": f"{count} null values ({pct:.1f}%) in '{col}'.",
                    "action": action,
                })

        # Outlier detection on numeric fields
        outlier_summary = {}
        for col in df.select_dtypes(include=[np.number]).columns:
            series = df[col].dropna()
            if len(series) > 10:
                q25, q75 = series.quantile(0.25), series.quantile(0.75)
                iqr = q75 - q25
                lower_bound = q25 - 1.5 * iqr
                upper_bound = q75 + 1.5 * iqr
                outliers = int(((series < lower_bound) | (series > upper_bound)).sum())
                if outliers > 0:
                    outlier_summary[col] = {
                        "count": outliers,
                        "lower_bound": round(float(lower_bound), 2),
                        "upper_bound": round(float(upper_bound), 2),
                    }
                    recommendations.append({
                        "type": "OUTLIER_FLAG",
                        "column": col,
                        "severity": "LOW",
                        "description": f"{outliers} statistical outliers detected outside [{lower_bound:.2f}, {upper_bound:.2f}].",
                        "action": "Flag records for anomaly analysis without deleting real transactions.",
                    })

        return {
            "dataset_name": dataset_name,
            "row_count": rows,
            "col_count": cols,
            "duplicates": duplicates,
            "null_counts": null_counts,
            "outliers": outlier_summary,
            "recommendations": recommendations,
        }

    def clean_dataset(
        self,
        df: pd.DataFrame,
        dataset_name: str,
        drop_duplicates: bool = True,
        trim_whitespace: bool = True,
        parse_dates: bool = True,
        fill_missing: bool = True,
    ) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """
        Execute cleaning operations and return cleaned DataFrame with before-and-after metrics.
        Never alters raw source files silently.
        """
        initial_rows, initial_cols = df.shape
        initial_nulls = int(df.isnull().sum().sum())
        initial_dups = int(df.duplicated().sum())

        cleaned_df = df.copy()
        actions_taken = []

        # 1. Deduplication
        if drop_duplicates and initial_dups > 0:
            cleaned_df = cleaned_df.drop_duplicates().reset_index(drop=True)
            actions_taken.append(f"Dropped {initial_dups} duplicate records.")
            self._log_action(dataset_name, "DEDUPLICATION", initial_dups)

        # 2. Trim whitespace on text columns
        if trim_whitespace:
            str_cols = cleaned_df.select_dtypes(include=["object"]).columns
            whitespace_fixed = 0
            for sc in str_cols:
                original = cleaned_df[sc]
                cleaned_df[sc] = cleaned_df[sc].astype(str).str.strip()
                # Restore string 'nan' to actual np.nan
                cleaned_df.loc[original.isna(), sc] = np.nan
                whitespace_fixed += int((original.dropna() != cleaned_df[sc].dropna()).sum())
            if whitespace_fixed > 0:
                actions_taken.append(f"Trimmed leading/trailing whitespace in {whitespace_fixed} cell entries.")
                self._log_action(dataset_name, "WHITESPACE_TRIM", whitespace_fixed)

        # 3. Parse and standardize dates
        if parse_dates:
            date_cols = [c for c in cleaned_df.columns if "date" in c.lower() or "timestamp" in c.lower()]
            for dc in date_cols:
                try:
                    cleaned_df[dc] = pd.to_datetime(cleaned_df[dc], errors="coerce")
                    actions_taken.append(f"Parsed column '{dc}' to standardized datetime.")
                except Exception:
                    pass

        # 4. Handle Missing Values
        if fill_missing:
            filled_count = 0
            for col in cleaned_df.columns:
                null_num = int(cleaned_df[col].isna().sum())
                if null_num > 0:
                    if pd.api.types.is_numeric_dtype(cleaned_df[col]):
                        median_val = cleaned_df[col].median()
                        cleaned_df[col] = cleaned_df[col].fillna(median_val)
                        filled_count += null_num
                    elif pd.api.types.is_string_dtype(cleaned_df[col]) or cleaned_df[col].dtype == object:
                        if not ("date" in col.lower() or "timestamp" in col.lower()):
                            cleaned_df[col] = cleaned_df[col].fillna("Unknown")
                            filled_count += null_num
            if filled_count > 0:
                actions_taken.append(f"Imputed {filled_count} missing values using robust median/category rules.")
                self._log_action(dataset_name, "MISSING_IMPUTATION", filled_count)

        # Before & After Summary
        final_rows, final_cols = cleaned_df.shape
        final_nulls = int(cleaned_df.isnull().sum().sum())
        final_dups = int(cleaned_df.duplicated().sum())

        summary = {
            "dataset_name": dataset_name,
            "initial_rows": initial_rows,
            "final_rows": final_rows,
            "rows_removed": initial_rows - final_rows,
            "initial_nulls": initial_nulls,
            "final_nulls": final_nulls,
            "nulls_resolved": initial_nulls - final_nulls,
            "initial_duplicates": initial_dups,
            "final_duplicates": final_dups,
            "actions_taken": actions_taken,
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        }

        return cleaned_df, summary

    def save_cleaned(self, df: pd.DataFrame, filename: str) -> Path:
        """Save cleaned dataset to data/processed directory."""
        dest_path = self.processed_dir / filename
        df.to_csv(dest_path, index=False)
        return dest_path

    def _log_action(self, dataset_name: str, action: str, records_affected: int):
        self._cleaning_logs.append({
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
            "dataset_name": dataset_name,
            "action_taken": action,
            "records_affected": records_affected,
            "status": "APPLIED",
        })

    def get_cleaning_logs(self) -> List[Dict[str, Any]]:
        return list(reversed(self._cleaning_logs))
