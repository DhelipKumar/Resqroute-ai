"""
ResQRoute AI - Traffic Data Preprocessing & Feature Engineering Pipeline
-----------------------------------------------------------------------
Implements end-to-end data validation, cleaning, timestamp extraction,
rolling window calculations, categorical encoding, and time-aware splitting
with strict data-leakage prevention.
"""

from typing import Tuple, Dict, Any, List, Optional
import numpy as np
import pandas as pd
from sklearn.preprocessing import OneHotEncoder


class TrafficDataPipeline:
    """
    Production data pipeline for ResQRoute AI travel-time forecasting.
    """

    REQUIRED_FIELDS = [
        "segment_id",
        "timestamp",
        "road_length",
        "road_type",
        "current_speed",
        "recent_average_speed",
        "traffic_flow",
        "traffic_density",
        "hour",
        "day_of_week",
        "prediction_horizon",
        "target_timestamp",
        "future_travel_time",
    ]

    NUMERICAL_FEATURES = [
        "road_length",
        "current_speed",
        "recent_average_speed",
        "traffic_flow",
        "traffic_density",
        "hour",
        "day_of_week",
        "prediction_horizon",
        "horizon_seconds",
    ]

    TARGET_COL = "future_travel_time"

    def __init__(self):
        self.encoder: Optional[OneHotEncoder] = None
        self.encoded_feature_names: List[str] = []

    def load_csv(self, filepath: str) -> pd.DataFrame:
        """Step 1: CSV loading with comment header handling."""
        df = pd.read_csv(filepath, comment="#")
        return df

    def validate_schema(self, df: pd.DataFrame) -> bool:
        """Step 2: Data schema validation."""
        missing = [col for col in self.REQUIRED_FIELDS if col not in df.columns]
        if missing:
            raise ValueError(f"Dataset is missing required columns: {missing}")
        return True

    def handle_missing_values(self, df: pd.DataFrame) -> pd.DataFrame:
        """Step 3: Missing-value handling using segment medians."""
        df = df.copy()
        num_cols = ["current_speed", "recent_average_speed", "traffic_flow", "traffic_density"]
        for col in num_cols:
            if col in df.columns and df[col].isnull().any():
                df[col] = df.groupby("segment_id")[col].transform(lambda x: x.fillna(x.median()))
                df[col] = df[col].fillna(df[col].median())
        df = df.dropna(subset=[self.TARGET_COL, "timestamp", "target_timestamp"])
        return df

    def filter_invalid_values(self, df: pd.DataFrame) -> pd.DataFrame:
        """Step 4: Invalid-value filtering (unphysical speeds, negative lengths)."""
        df = df.copy()
        valid_mask = (
            (df["current_speed"] >= 0) & (df["current_speed"] <= 140) &
            (df["recent_average_speed"] >= 0) & (df["recent_average_speed"] <= 140) &
            (df["road_length"] > 0) &
            (df[self.TARGET_COL] > 0) & (df[self.TARGET_COL] <= 7200) &
            (df["prediction_horizon"] >= 0)
        )
        filtered_df = df[valid_mask].reset_index(drop=True)
        return filtered_df

    def process_timestamps(self, df: pd.DataFrame) -> pd.DataFrame:
        """Step 5: Timestamp processing."""
        df = df.copy()
        df["timestamp_dt"] = pd.to_datetime(df["timestamp"])
        df["target_timestamp_dt"] = pd.to_datetime(df["target_timestamp"])
        return df

    def extract_hour(self, df: pd.DataFrame) -> pd.DataFrame:
        """Step 6: Hour extraction."""
        df = df.copy()
        if "timestamp_dt" in df.columns:
            df["hour"] = df["timestamp_dt"].dt.hour
        return df

    def extract_day_of_week(self, df: pd.DataFrame) -> pd.DataFrame:
        """Step 7: Day-of-week extraction."""
        df = df.copy()
        if "timestamp_dt" in df.columns:
            df["day_of_week"] = df["timestamp_dt"].dt.dayofweek
        return df

    def calculate_recent_average_speed(self, df: pd.DataFrame, window: int = 3) -> pd.DataFrame:
        """Step 8: Recent average speed calculation using segment rolling window."""
        df = df.copy()
        if "timestamp_dt" in df.columns:
            df = df.sort_values(by=["segment_id", "timestamp_dt"])
            df["recent_average_speed"] = (
                df.groupby("segment_id")["current_speed"]
                .transform(lambda x: x.rolling(window, min_periods=1).mean())
            )
        return df

    def calculate_prediction_horizon(self, df: pd.DataFrame) -> pd.DataFrame:
        """Step 9: Prediction-horizon calculation in seconds."""
        df = df.copy()
        if "target_timestamp_dt" in df.columns and "timestamp_dt" in df.columns:
            delta = (df["target_timestamp_dt"] - df["timestamp_dt"]).dt.total_seconds()
            df["horizon_seconds"] = delta
        else:
            df["horizon_seconds"] = df["prediction_horizon"] * 60.0
        return df

    def encode_categoricals(self, df: pd.DataFrame, fit: bool = False) -> Tuple[np.ndarray, List[str]]:
        """
        Step 10 & 13: Categorical encoding with Data-Leakage Prevention.
        Encoders are fit ONLY when fit=True (i.e. on training split).
        """
        cat_cols = ["road_type"]
        if fit or self.encoder is None:
            self.encoder = OneHotEncoder(sparse_output=False, handle_unknown="ignore")
            encoded_matrix = self.encoder.fit_transform(df[cat_cols])
            self.encoded_feature_names = list(self.encoder.get_feature_names_out(cat_cols))
        else:
            encoded_matrix = self.encoder.transform(df[cat_cols])

        return encoded_matrix, self.encoded_feature_names

    def prepare_features(self, df: pd.DataFrame, fit_encoder: bool = False) -> Tuple[pd.DataFrame, pd.Series]:
        """Step 11: Feature matrix (X) and Target vector (y) preparation."""
        cat_matrix, cat_names = self.encode_categoricals(df, fit=fit_encoder)

        num_features = [col for col in self.NUMERICAL_FEATURES if col in df.columns]
        X_num = df[num_features].reset_index(drop=True)
        X_cat = pd.DataFrame(cat_matrix, columns=cat_names).reset_index(drop=True)

        X = pd.concat([X_num, X_cat], axis=1)
        y = df[self.TARGET_COL].reset_index(drop=True)
        return X, y

    def time_aware_split(
        self,
        df: pd.DataFrame,
        train_ratio: float = 0.70,
        val_ratio: float = 0.15,
        test_ratio: float = 0.15,
    ) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        """
        Step 12 & 13: Time-aware train/validation/test split.
        Ensures strict chronological ordering without shuffling to prevent temporal data leakage.
        """
        if "timestamp_dt" not in df.columns:
            df = self.process_timestamps(df)

        # Sort chronologically by timestamp
        df_sorted = df.sort_values(by="timestamp_dt").reset_index(drop=True)
        n = len(df_sorted)

        train_end = int(n * train_ratio)
        val_end = train_end + int(n * val_ratio)

        train_df = df_sorted.iloc[:train_end].copy()
        val_df = df_sorted.iloc[train_end:val_end].copy()
        test_df = df_sorted.iloc[val_end:].copy()

        return train_df, val_df, test_df

    def run_pipeline(
        self, filepath: str
    ) -> Dict[str, Any]:
        """
        Executes full 13-step pipeline from CSV input to leakage-free X, y splits.
        """
        raw_df = self.load_csv(filepath)
        self.validate_schema(raw_df)
        clean_df = self.handle_missing_values(raw_df)
        filtered_df = self.filter_invalid_values(clean_df)

        ts_df = self.process_timestamps(filtered_df)
        ts_df = self.extract_hour(ts_df)
        ts_df = self.extract_day_of_week(ts_df)
        ts_df = self.calculate_recent_average_speed(ts_df)
        ts_df = self.calculate_prediction_horizon(ts_df)

        # Perform chronological time-aware split BEFORE feature encoding
        train_df, val_df, test_df = self.time_aware_split(ts_df)

        # Fit feature encoders ONLY on train_df to guarantee zero data leakage
        X_train, y_train = self.prepare_features(train_df, fit_encoder=True)
        X_val, y_val = self.prepare_features(val_df, fit_encoder=False)
        X_test, y_test = self.prepare_features(test_df, fit_encoder=False)

        return {
            "X_train": X_train,
            "y_train": y_train,
            "X_val": X_val,
            "y_val": y_val,
            "X_test": X_test,
            "y_test": y_test,
            "feature_names": list(X_train.columns),
            "train_df": train_df,
            "val_df": val_df,
            "test_df": test_df,
        }
