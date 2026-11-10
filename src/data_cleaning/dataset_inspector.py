"""
Insight 360 - Dataset Inspection & Verification Utility
Profiles raw Olist CSV datasets, detects schemas, missing values, and checks file readiness.
"""

from pathlib import Path
from typing import Dict, Any, List
import pandas as pd
from config.settings import settings


class DatasetInspector:
    """Inspector for Olist raw dataset files."""

    def __init__(self, raw_dir: Path = settings.DATA_RAW_DIR):
        self.raw_dir = Path(raw_dir)
        self.expected_files = settings.EXPECTED_RAW_FILES

    def check_file_status(self) -> Dict[str, Any]:
        """Check presence of expected dataset files."""
        status = {}
        missing = []
        present = []

        for key, filename in self.expected_files.items():
            filepath = self.raw_dir / filename
            exists = filepath.is_file()
            status[key] = {
                "filename": filename,
                "path": str(filepath),
                "exists": exists,
                "size_mb": round(filepath.stat().st_size / (1024 * 1024), 2) if exists else 0.0,
            }
            if exists:
                present.append(filename)
            else:
                missing.append(filename)

        return {
            "all_present": len(missing) == 0,
            "present_count": len(present),
            "missing_count": len(missing),
            "present_files": present,
            "missing_files": missing,
            "file_details": status,
        }

    def inspect_file(self, filename: str, sample_rows: int = 5) -> Dict[str, Any]:
        """Profile an individual CSV file schema and basic statistics."""
        filepath = self.raw_dir / filename
        if not filepath.is_file():
            raise FileNotFoundError(f"Dataset file not found: {filepath}")

        # Read sample and full metadata without loading entire file if large
        df = pd.read_csv(filepath)
        row_count, col_count = df.shape

        col_info = []
        for col in df.columns:
            null_count = int(df[col].isnull().sum())
            null_pct = round((null_count / row_count) * 100, 2) if row_count > 0 else 0.0
            col_info.append({
                "column": col,
                "dtype": str(df[col].dtype),
                "non_null_count": row_count - null_count,
                "null_count": null_count,
                "null_pct": null_pct,
                "unique_values": int(df[col].nunique()),
            })

        return {
            "filename": filename,
            "row_count": row_count,
            "col_count": col_count,
            "columns": list(df.columns),
            "column_details": col_info,
            "sample_head": df.head(sample_rows).to_dict(orient="records"),
        }

    def inspect_all_available(self) -> Dict[str, Any]:
        """Profile all present raw dataset files."""
        status = self.check_file_status()
        profiles = {}
        for filename in status["present_files"]:
            try:
                profiles[filename] = self.inspect_file(filename)
            except Exception as e:
                profiles[filename] = {"error": str(e)}

        return {
            "status": status,
            "profiles": profiles,
        }


if __name__ == "__main__":
    inspector = DatasetInspector()
    report = inspector.check_file_status()
    print("Dataset Status Check:")
    print(f"Present files: {report['present_count']} / {len(settings.EXPECTED_RAW_FILES)}")
    print(f"Missing files: {report['missing_count']} / {len(settings.EXPECTED_RAW_FILES)}")
    if report["missing_files"]:
        print("\nMissing Files:")
        for f in report["missing_files"]:
            print(f"  - {f}")
