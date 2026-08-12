"""
ResQRoute AI - XGBoost Travel-Time Prediction Model Training
------------------------------------------------------------
Trains an XGBoost Regressor on time-series traffic features to predict
road segment travel times at projected future arrival timestamps.
"""

import os
import sys
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import xgboost as xgb
from xgboost import XGBRegressor

# Ensure project root is in sys.path
root_path = Path(__file__).resolve().parent.parent
if str(root_path) not in sys.path:
    sys.path.insert(0, str(root_path))

from ml.pipeline import TrafficDataPipeline



def train_and_evaluate_xgboost(
    data_path: str = "data/raw/synthetic_traffic_dev.csv",
    model_dir: str = "ml/models",
) -> dict:
    """
    Trains XGBoost model on temporal traffic dataset and evaluates performance metrics.
    """
    print(f"[Training] Initializing TrafficDataPipeline for '{data_path}'...")
    pipeline = TrafficDataPipeline()
    results = pipeline.run_pipeline(data_path)

    X_train, y_train = results["X_train"], results["y_train"]
    X_val, y_val = results["X_val"], results["y_val"]
    X_test, y_test = results["X_test"], results["y_test"]

    print(f"[Training] Dataset split sizes -> Train: {len(X_train)}, Val: {len(X_val)}, Test: {len(X_test)}")
    print(f"[Training] Features ({len(X_train.columns)}): {list(X_train.columns)}")

    # Model Configuration
    model_config = {
        "n_estimators": 300,
        "max_depth": 6,
        "learning_rate": 0.05,
        "subsample": 0.8,
        "colsample_bytree": 0.8,
        "random_state": 42,
        "objective": "reg:squarederror",
        "early_stopping_rounds": 30,
    }

    print("[Training] Fitting XGBoost Regressor with early stopping...")
    model = XGBRegressor(**model_config)
    
    model.fit(
        X_train,
        y_train,
        eval_set=[(X_val, y_val)],
        verbose=False,
    )

    # Predictions on Test set
    y_pred = model.predict(X_test)

    # Empirical Evaluation Metrics Calculation
    mae = float(mean_absolute_error(y_test, y_pred))
    mse = float(mean_squared_error(y_test, y_pred))
    rmse = float(np.sqrt(mse))
    r2 = float(r2_score(y_test, y_pred))

    metrics = {
        "model": "XGBoost Regressor",
        "metrics": {
            "mae_seconds": round(mae, 4),
            "rmse_seconds": round(rmse, 4),
            "r2_score": round(r2, 4),
            "test_samples": len(y_test),
        },
        "config": {
            "n_estimators": model_config["n_estimators"],
            "max_depth": model_config["max_depth"],
            "learning_rate": model_config["learning_rate"],
            "best_iteration": int(model.best_iteration) if hasattr(model, "best_iteration") and model.best_iteration is not None else model_config["n_estimators"],
        },
        "feature_names": list(X_train.columns),
    }

    print("\n================ EVALUATION METRICS ================")
    print(f"MAE  : {metrics['metrics']['mae_seconds']} seconds")
    print(f"RMSE : {metrics['metrics']['rmse_seconds']} seconds")
    print(f"R²   : {metrics['metrics']['r2_score']}")
    print("====================================================\n")

    # Ensure output model directory exists
    os.makedirs(model_dir, exist_ok=True)

    # Save trained XGBoost model weights (JSON format)
    model_path = os.path.join(model_dir, "xgboost_travel_time.json")
    model.save_model(model_path)
    print(f"[Save] Saved XGBoost model weights to '{model_path}'.")

    # Save evaluation metrics JSON
    metrics_path = os.path.join(model_dir, "evaluation_metrics.json")
    with open(metrics_path, "w") as f:
        json.dump(metrics, f, indent=2)
    print(f"[Save] Saved empirical evaluation metrics to '{metrics_path}'.")

    # Save pipeline encoder metadata
    pipeline_meta_path = os.path.join(model_dir, "pipeline_meta.joblib")
    joblib.dump({
        "encoder": pipeline.encoder,
        "feature_names": list(X_train.columns),
        "numerical_features": pipeline.NUMERICAL_FEATURES,
    }, pipeline_meta_path)
    print(f"[Save] Saved pipeline metadata & encoder to '{pipeline_meta_path}'.")

    return metrics


if __name__ == "__main__":
    train_and_evaluate_xgboost()
