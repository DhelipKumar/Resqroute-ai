import os
import sys
import json
from pathlib import Path
import pytest

# Ensure project root is in sys.path
root_path = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root_path))

from ml.train_xgboost import train_and_evaluate_xgboost
from ml.predict_service import TravelTimePredictor, predict_travel_time


@pytest.fixture(scope="module")
def trained_model_dir(tmp_path_factory):
    """Fixture ensuring a model is trained and saved in a temporary directory."""
    tmp_dir = tmp_path_factory.mktemp("models")
    data_path = "data/raw/synthetic_traffic_dev.csv"
    train_and_evaluate_xgboost(data_path=data_path, model_dir=str(tmp_dir))
    return str(tmp_dir)


def test_evaluation_metrics_persisted(trained_model_dir):
    """Verify empirical metrics are computed and stored without fabrication."""
    metrics_path = os.path.join(trained_model_dir, "evaluation_metrics.json")
    assert os.path.exists(metrics_path)

    with open(metrics_path, "r") as f:
        data = json.load(f)

    assert data["model"] == "XGBoost Regressor"
    assert "metrics" in data
    metrics = data["metrics"]

    assert "mae_seconds" in metrics and isinstance(metrics["mae_seconds"], float)
    assert "rmse_seconds" in metrics and isinstance(metrics["rmse_seconds"], float)
    assert "r2_score" in metrics and isinstance(metrics["r2_score"], float)
    assert metrics["r2_score"] <= 1.0


def test_predict_travel_time_function(trained_model_dir):
    """Test model loading and standalone predict_travel_time function."""
    predictor = TravelTimePredictor(model_dir=trained_model_dir)

    traffic_state_clear = {
        "current_speed": 55.0,
        "recent_average_speed": 52.0,
        "traffic_flow": 15,
        "traffic_density": 8,
        "road_length": 1500,
        "road_type": "Primary",
        "prediction_horizon": 10,
    }

    predicted_sec_clear = predictor.predict(
        segment_id="SEG_101",
        target_time="2026-08-01T08:15:00",
        traffic_state=traffic_state_clear,
    )

    assert isinstance(predicted_sec_clear, float)
    assert predicted_sec_clear > 0.0

    # Test sensitivity to traffic congestion (heavy traffic should increase predicted travel time)
    traffic_state_congested = {
        "current_speed": 12.0,
        "recent_average_speed": 14.0,
        "traffic_flow": 80,
        "traffic_density": 45,
        "road_length": 1500,
        "road_type": "Primary",
        "prediction_horizon": 10,
    }

    predicted_sec_congested = predictor.predict(
        segment_id="SEG_101",
        target_time="2026-08-01T08:15:00",
        traffic_state=traffic_state_congested,
    )

    assert predicted_sec_congested > predicted_sec_clear, (
        f"Congested route travel time ({predicted_sec_congested}s) should exceed clear route ({predicted_sec_clear}s)!"
    )
