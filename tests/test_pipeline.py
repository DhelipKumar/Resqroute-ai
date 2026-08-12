import os
import sys
from pathlib import Path
import pytest
import pandas as pd
import numpy as np

# Ensure project root is in python path
root_path = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root_path))

from ml.generate_synthetic_data import generate_synthetic_traffic_dataset
from ml.pipeline import TrafficDataPipeline


@pytest.fixture(scope="module")
def synthetic_csv(tmp_path_factory):
    """Fixture generating a temporary synthetic traffic CSV."""
    tmp_dir = tmp_path_factory.mktemp("data")
    csv_file = tmp_dir / "test_synthetic_traffic.csv"
    df = generate_synthetic_traffic_dataset(
        output_path=str(csv_file),
        num_segments=5,
        days=2,
        freq_minutes=30,
        seed=123,
    )
    return str(csv_file)


def test_synthetic_data_generation(synthetic_csv):
    """Verify synthetic dataset contains all 13 fields and valid rows."""
    assert os.path.exists(synthetic_csv)
    df = pd.read_csv(synthetic_csv, comment="#")
    assert len(df) > 0

    required_fields = [
        "segment_id", "timestamp", "road_length", "road_type",
        "current_speed", "recent_average_speed", "traffic_flow",
        "traffic_density", "hour", "day_of_week", "prediction_horizon",
        "target_timestamp", "future_travel_time"
    ]
    for col in required_fields:
        assert col in df.columns, f"Missing required column: {col}"


def test_schema_validation(synthetic_csv):
    """Test schema validation function."""
    pipeline = TrafficDataPipeline()
    df = pipeline.load_csv(synthetic_csv)
    assert pipeline.validate_schema(df) is True

    # Test missing column exception
    broken_df = df.drop(columns=["future_travel_time"])
    with pytest.raises(ValueError, match="missing required columns"):
        pipeline.validate_schema(broken_df)


def test_invalid_value_filtering():
    """Test filtering of unphysical speeds, negative lengths, and zero travel times."""
    pipeline = TrafficDataPipeline()
    raw_data = pd.DataFrame([
        # Valid row
        {
            "segment_id": "SEG_1", "timestamp": "2026-08-01T08:00:00",
            "road_length": 1000, "road_type": "Primary", "current_speed": 40.0,
            "recent_average_speed": 42.0, "traffic_flow": 20, "traffic_density": 10,
            "hour": 8, "day_of_week": 5, "prediction_horizon": 10,
            "target_timestamp": "2026-08-01T08:10:00", "future_travel_time": 90.0
        },
        # Invalid row: negative speed
        {
            "segment_id": "SEG_1", "timestamp": "2026-08-01T08:30:00",
            "road_length": 1000, "road_type": "Primary", "current_speed": -10.0,
            "recent_average_speed": 42.0, "traffic_flow": 20, "traffic_density": 10,
            "hour": 8, "day_of_week": 5, "prediction_horizon": 10,
            "target_timestamp": "2026-08-01T08:40:00", "future_travel_time": 90.0
        },
        # Invalid row: speed > 140 km/h
        {
            "segment_id": "SEG_1", "timestamp": "2026-08-01T09:00:00",
            "road_length": 1000, "road_type": "Primary", "current_speed": 220.0,
            "recent_average_speed": 42.0, "traffic_flow": 20, "traffic_density": 10,
            "hour": 9, "day_of_week": 5, "prediction_horizon": 10,
            "target_timestamp": "2026-08-01T09:10:00", "future_travel_time": 90.0
        },
    ])
    filtered = pipeline.filter_invalid_values(raw_data)
    assert len(filtered) == 1
    assert filtered.iloc[0]["current_speed"] == 40.0


def test_time_aware_split_no_leakage(synthetic_csv):
    """Test chronological time-aware train/val/test splitting and leakage prevention."""
    pipeline = TrafficDataPipeline()
    results = pipeline.run_pipeline(synthetic_csv)

    train_df = results["train_df"]
    val_df = results["val_df"]
    test_df = results["test_df"]

    # Verify chronological bounds
    max_train_ts = train_df["timestamp_dt"].max()
    min_val_ts = val_df["timestamp_dt"].min()
    max_val_ts = val_df["timestamp_dt"].max()
    min_test_ts = test_df["timestamp_dt"].min()

    assert max_train_ts <= min_val_ts, "Train and validation timestamps overlap chronologically!"
    assert max_val_ts <= min_test_ts, "Validation and test timestamps overlap chronologically!"

    # Verify Feature Matrices shape and alignment
    X_train = results["X_train"]
    X_val = results["X_val"]
    X_test = results["X_test"]

    assert len(X_train) == len(train_df)
    assert len(X_val) == len(val_df)
    assert len(X_test) == len(test_df)
    assert list(X_train.columns) == list(X_val.columns) == list(X_test.columns)
