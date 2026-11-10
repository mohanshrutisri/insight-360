"""
Insight 360 - Data Cleaning & Quality Scoring Test Suite
Validates schema profiling, deduplication, missing value imputation, quality score calculations, and DB storage.
"""

import pytest
import pandas as pd
import numpy as np
from src.data_cleaning.cleaner import DataCleaner
from src.data_cleaning.quality_scorer import DataQualityScorer
from src.data_cleaning.benchmark_data import generate_olist_benchmark
from src.database.connection import db_manager
from src.database.repository import repo


def test_data_cleaning_operations():
    """Verify deduplication, whitespace trimming, date parsing, and missing value handling."""
    cleaner = DataCleaner()
    df_raw = pd.DataFrame({
        "order_id": ["o1", "o2", "o2"],  # Has duplicate
        "customer_city": [" sao paulo ", "rio de janeiro", "rio de janeiro"],  # Whitespace
        "order_purchase_timestamp": ["2023-01-01 10:00:00", "2023-01-02 12:00:00", "2023-01-02 12:00:00"],
        "price": [100.0, np.nan, np.nan],  # Missing value
    })

    cleaned_df, summary = cleaner.clean_dataset(
        df_raw,
        dataset_name="test_dataset",
        drop_duplicates=True,
        trim_whitespace=True,
        parse_dates=True,
        fill_missing=True,
    )

    assert len(cleaned_df) == 2  # 1 duplicate removed
    assert summary["initial_rows"] == 3
    assert summary["final_rows"] == 2
    assert cleaned_df["customer_city"].iloc[0] == "sao paulo"  # Whitespace trimmed
    assert pd.api.types.is_datetime64_any_dtype(cleaned_df["order_purchase_timestamp"])
    assert cleaned_df["price"].isnull().sum() == 0  # Imputed


def test_data_quality_scoring():
    """Verify multidimensional scoring across Completeness, Validity, Consistency, and Timeliness."""
    scorer = DataQualityScorer()
    df = pd.DataFrame({
        "order_id": ["o1", "o2", "o3"],
        "order_purchase_timestamp": ["2023-01-01", "2023-01-02", "2023-01-03"],
        "order_delivered_customer_date": ["2023-01-05", "2023-01-06", "2023-01-08"],
        "price": [50.0, 120.0, 85.0],
    })

    report = scorer.evaluate_dataset(
        df,
        dataset_name="valid_test",
        critical_cols=["order_id", "price"],
        date_cols=["order_purchase_timestamp", "order_delivered_customer_date"],
        numeric_range_checks={"price": (0.0, 10000.0)},
    )

    assert report["overall_score"] >= 95.0
    assert report["completeness"] == 100.0
    assert report["validity"] == 100.0
    assert report["consistency"] == 100.0
    assert report["timeliness"] == 100.0


def test_benchmark_data_generation_schema(tmp_path):
    """Verify benchmark generator outputs all 9 required Olist CSV datasets."""
    datasets = generate_olist_benchmark(
        num_customers=50,
        num_orders=60,
        output_dir=tmp_path,
        seed=123,
    )

    expected_keys = [
        "customers",
        "orders",
        "order_items",
        "products",
        "order_payments",
        "order_reviews",
        "sellers",
        "geolocation",
        "product_category_translation",
    ]
    for k in expected_keys:
        assert k in datasets
        assert not datasets[k].empty

    # Check file persistence
    for f in tmp_path.glob("*.csv"):
        assert f.stat().st_size > 0


def test_database_persistence_and_querying():
    """Verify database repository inserting and reading DataFrames."""
    test_df = pd.DataFrame({
        "order_id": ["test_ord_1", "test_ord_2"],
        "payment_type": ["credit_card", "boleto"],
        "payment_value": [150.0, 75.0],
    })

    inserted = repo.insert_dataframe("test_payments_tbl", test_df, if_exists="replace")
    assert inserted == 2

    loaded = repo.load_table("test_payments_tbl")
    assert len(loaded) == 2
    assert "payment_value" in loaded.columns
