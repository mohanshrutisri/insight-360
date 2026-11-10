"""
Unit tests for Phase 1: Environment Setup, Configuration, and Dataset Verification.
"""

from pathlib import Path
import pytest
from config.settings import settings
from src.data_cleaning.dataset_inspector import DatasetInspector


def test_directory_structure_exists():
    """Verify that all core directories exist."""
    expected_dirs = [
        settings.BASE_DIR / "data" / "raw",
        settings.BASE_DIR / "data" / "processed",
        settings.BASE_DIR / "notebooks",
        settings.BASE_DIR / "src",
        settings.BASE_DIR / "src" / "data_cleaning",
        settings.BASE_DIR / "src" / "database",
        settings.BASE_DIR / "src" / "analytics",
        settings.BASE_DIR / "src" / "customer_segmentation",
        settings.BASE_DIR / "src" / "forecasting",
        settings.BASE_DIR / "src" / "ai_copilot",
        settings.BASE_DIR / "src" / "insights",
        settings.BASE_DIR / "app",
        settings.BASE_DIR / "tests",
        settings.BASE_DIR / "reports",
        settings.BASE_DIR / "config",
    ]
    for d in expected_dirs:
        assert d.exists(), f"Expected directory does not exist: {d}"
        assert d.is_dir(), f"Expected path is not a directory: {d}"


def test_settings_initialization():
    """Verify settings properties and defaults."""
    assert settings.BASE_DIR.exists()
    assert isinstance(settings.EXPECTED_RAW_FILES, dict)
    assert len(settings.EXPECTED_RAW_FILES) == 9
    assert "customers" in settings.EXPECTED_RAW_FILES
    assert "orders" in settings.EXPECTED_RAW_FILES
    assert "order_items" in settings.EXPECTED_RAW_FILES


def test_dataset_inspector_missing_reporting(tmp_path):
    """Test that DatasetInspector correctly identifies missing files without fabricating data."""
    # Use empty temporary directory
    inspector = DatasetInspector(raw_dir=tmp_path)
    status = inspector.check_file_status()

    assert status["all_present"] is False
    assert status["present_count"] == 0
    assert status["missing_count"] == 9
    assert len(status["missing_files"]) == 9


def test_dataset_inspector_present_reporting(tmp_path):
    """Test that DatasetInspector detects present CSV files and profiles columns."""
    # Create dummy csv in tmp_path
    dummy_csv = tmp_path / "olist_customers_dataset.csv"
    dummy_csv.write_text("customer_id,customer_unique_id,customer_zip_code_prefix\ncust1,uniq1,01000\n")

    inspector = DatasetInspector(raw_dir=tmp_path)
    status = inspector.check_file_status()

    assert status["present_count"] == 1
    assert "olist_customers_dataset.csv" in status["present_files"]

    profile = inspector.inspect_file("olist_customers_dataset.csv")
    assert profile["row_count"] == 1
    assert profile["col_count"] == 3
    assert "customer_id" in profile["columns"]
