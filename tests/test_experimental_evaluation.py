import os
import sys
from pathlib import Path
import pytest
import pandas as pd

# Ensure project root is in sys.path
root_path = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root_path))


def test_experimental_results_csv_exists():
    """Verify raw trial results CSV file exists and has valid schema."""
    csv_path = os.path.join(root_path, "data", "processed", "experimental_results.csv")
    assert os.path.exists(csv_path)

    df = pd.read_csv(csv_path)
    assert len(df) >= 45

    required_cols = [
        "trial_id", "scenario_key", "scenario_name", "method_key", "method_name",
        "distance_meters", "predicted_eta_seconds", "actual_journey_time_seconds",
        "eta_error_seconds", "average_speed_kmh", "reroutes_count", "congestion_encountered"
    ]
    for col in required_cols:
        assert col in df.columns, f"Missing required CSV column '{col}'"


def test_experimental_summary_csv_exists():
    """Verify aggregated summary CSV file exists and has summary metrics."""
    csv_path = os.path.join(root_path, "data", "processed", "experimental_summary.csv")
    assert os.path.exists(csv_path)

    df = pd.read_csv(csv_path)
    assert len(df) >= 15  # 5 scenarios x 3 methods

    required_cols = [
        "scenario_name", "method_name", "mean_actual_time_sec",
        "std_actual_time_sec", "mean_eta_error_sec", "mean_distance_m",
        "mean_speed_kmh", "total_reroutes"
    ]
    for col in required_cols:
        assert col in df.columns, f"Missing summary column '{col}'"


def test_experimental_charts_exist():
    """Verify Matplotlib PNG charts exist in docs/images/."""
    chart_dir = os.path.join(root_path, "docs", "images")
    assert os.path.exists(os.path.join(chart_dir, "chart_travel_times.png"))
    assert os.path.exists(os.path.join(chart_dir, "chart_eta_error.png"))
    assert os.path.exists(os.path.join(chart_dir, "chart_reroute_counts.png"))
