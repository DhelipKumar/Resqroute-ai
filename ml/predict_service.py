"""
ResQRoute AI - Reusable Travel-Time Prediction Service
------------------------------------------------------
Provides a production inference service interface for estimating future segment
travel times using the trained XGBoost Regressor model.
"""

import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Union
import joblib
import numpy as np
import pandas as pd
import xgboost as xgb

# Ensure project root is in sys.path
root_path = Path(__file__).resolve().parent.parent
if str(root_path) not in sys.path:
    sys.path.insert(0, str(root_path))



class TravelTimePredictor:
    """
    Singleton predictor class managing model loading & feature transformation.
    """

    _instance = None

    def __new__(cls, model_dir: str = "ml/models"):
        if cls._instance is None:
            cls._instance = super(TravelTimePredictor, cls).__new__(cls)
            cls._instance.model_dir = model_dir
            cls._instance._load_artifacts()
        return cls._instance

    def _load_artifacts(self):
        model_path = os.path.join(self.model_dir, "xgboost_travel_time.json")
        meta_path = os.path.join(self.model_dir, "pipeline_meta.joblib")

        if not os.path.exists(model_path) or not os.path.exists(meta_path):
            raise FileNotFoundError(
                f"Model artifacts not found in '{self.model_dir}'. Run 'python ml/train_xgboost.py' first."
            )

        self.model = xgb.XGBRegressor()
        self.model.load_model(model_path)

        meta = joblib.load(meta_path)
        self.encoder = meta["encoder"]
        self.feature_names = meta["feature_names"]
        self.numerical_features = meta["numerical_features"]

    def predict(
        self,
        segment_id: str,
        target_time: Union[str, datetime],
        traffic_state: Dict[str, Any],
    ) -> float:
        """
        Predicts future travel time (in seconds) for a road segment at target_time.

        Parameters:
        -----------
        segment_id: str
            Unique segment identifier (e.g. 'SEG_101')
        target_time: str or datetime
            Projected arrival timestamp (e.g. '2026-08-01T08:15:00' or datetime object)
        traffic_state: dict
            Dictionary containing:
            - current_speed (km/h)
            - recent_average_speed (km/h)
            - traffic_flow (veh/min)
            - traffic_density (veh/km)
            - road_length (meters)
            - road_type ('Primary', 'Secondary', 'Residential', 'Highway')
            - prediction_horizon (minutes)
        """
        # Parse timestamp
        if isinstance(target_time, str):
            dt = datetime.fromisoformat(target_time.replace("Z", "+00:00"))
        else:
            dt = target_time

        hour = dt.hour
        day_of_week = dt.weekday()

        horizon_mins = float(traffic_state.get("prediction_horizon", 10.0))
        horizon_sec = horizon_mins * 60.0

        # Build feature dictionary
        row = {
            "road_length": float(traffic_state.get("road_length", 1000.0)),
            "current_speed": float(traffic_state.get("current_speed", 40.0)),
            "recent_average_speed": float(traffic_state.get("recent_average_speed", 38.0)),
            "traffic_flow": float(traffic_state.get("traffic_flow", 25.0)),
            "traffic_density": float(traffic_state.get("traffic_density", 15.0)),
            "hour": hour,
            "day_of_week": day_of_week,
            "prediction_horizon": horizon_mins,
            "horizon_seconds": horizon_sec,
        }

        road_type = traffic_state.get("road_type", "Primary")
        cat_df = pd.DataFrame([{"road_type": road_type}])
        cat_encoded = self.encoder.transform(cat_df)
        cat_feature_names = list(self.encoder.get_feature_names_out(["road_type"]))
        cat_dict = dict(zip(cat_feature_names, cat_encoded[0]))

        full_row = {**row, **cat_dict}

        # Align with exact feature order used during training
        X_input = pd.DataFrame([full_row])
        for col in self.feature_names:
            if col not in X_input.columns:
                X_input[col] = 0.0
        X_input = X_input[self.feature_names]

        # Model Inference
        predicted_seconds = float(self.model.predict(X_input)[0])
        # Ensure positive physical travel time
        return max(1.0, round(predicted_seconds, 2))


# Standalone reusable API function requested by spec
def predict_travel_time(
    segment_id: str,
    target_time: Union[str, datetime],
    traffic_state: Dict[str, Any],
) -> float:
    """
    Reusable prediction function:
    predict_travel_time(segment_id, target_time, traffic_state) -> predicted_travel_time_seconds
    """
    predictor = TravelTimePredictor()
    return predictor.predict(segment_id, target_time, traffic_state)
