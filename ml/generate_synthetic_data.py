"""
ResQRoute AI - Synthetic Traffic Development Data Generator
-----------------------------------------------------------
Generates a small, realistic synthetic temporal traffic dataset for model development.
NOTE: THIS DATASET IS STRICTLY SYNTHETIC DEVELOPMENT DATA FOR PREPROCESSING PIPELINE TESTING.
IT MUST NOT BE PRESENTED AS REAL EXPERIMENTAL OR EMPIRICAL RESULTS.
"""

import os
from datetime import datetime, timedelta
import numpy as np
import pandas as pd

DATASET_HEADER_COMMENT = "# DATASET_TYPE: SYNTHETIC_DEVELOPMENT_DATA | PROJECT: ResQRoute AI\n"


def generate_synthetic_traffic_dataset(
    output_path: str = "data/raw/synthetic_traffic_dev.csv",
    num_segments: int = 10,
    days: int = 7,
    freq_minutes: int = 15,
    seed: int = 42,
) -> pd.DataFrame:
    """
    Generates a synthetic time-series traffic dataset with all 13 specified fields.
    """
    np.random.seed(seed)

    # Road network configuration
    road_types = ["Primary", "Secondary", "Residential", "Highway"]
    segments = [f"SEG_{101 + i}" for i in range(num_segments)]
    segment_lengths = {seg: np.random.randint(600, 2800) for seg in segments}  # meters
    segment_types = {seg: np.random.choice(road_types) for seg in segments}

    # Time range generation
    start_time = datetime(2026, 8, 1, 0, 0, 0)
    total_steps = (days * 24 * 60) // freq_minutes
    timestamps = [start_time + timedelta(minutes=i * freq_minutes) for i in range(total_steps)]

    rows = []

    for seg in segments:
        length_m = segment_lengths[seg]
        rtype = segment_types[seg]
        free_flow_speed = 80.0 if rtype == "Highway" else (50.0 if rtype == "Primary" else 35.0)

        for ts in timestamps:
            hour = ts.hour
            dow = ts.weekday()

            # Peak hour congestion factor (8-9 AM and 5-7 PM)
            is_morning_peak = 8 <= hour <= 9
            is_evening_peak = 17 <= hour <= 19
            is_weekend = dow >= 5

            congestion_factor = 1.0
            if is_morning_peak:
                congestion_factor = 0.45 if not is_weekend else 0.85
            elif is_evening_peak:
                congestion_factor = 0.50 if not is_weekend else 0.80

            # Add stochastic noise
            current_speed_kmh = max(8.0, free_flow_speed * congestion_factor + np.random.normal(0, 4.0))
            recent_avg_speed_kmh = max(8.0, current_speed_kmh + np.random.normal(0, 2.0))

            traffic_flow = int(max(5, (100 - current_speed_kmh) * 1.5 + np.random.normal(0, 5)))
            traffic_density = int(max(3, traffic_flow / (current_speed_kmh / 60.0)))

            # Random horizon selection: 5, 10, 15, or 20 minutes
            horizon_mins = int(np.random.choice([5, 10, 15, 20]))
            target_ts = ts + timedelta(minutes=horizon_mins)

            # Target future speed & future travel time in seconds
            # Future speed accounts for developing traffic trend
            future_hour = target_ts.hour
            future_peak = (8 <= future_hour <= 9) or (17 <= future_hour <= 19)
            future_congestion = 0.45 if (future_peak and not is_weekend) else 0.90
            future_speed_kmh = max(6.0, free_flow_speed * future_congestion + np.random.normal(0, 3.5))

            future_speed_ms = (future_speed_kmh * 1000.0) / 3600.0
            future_travel_time_sec = round(length_m / future_speed_ms, 2)

            rows.append({
                "segment_id": seg,
                "timestamp": ts.isoformat(),
                "road_length": length_m,
                "road_type": rtype,
                "current_speed": round(current_speed_kmh, 2),
                "recent_average_speed": round(recent_avg_speed_kmh, 2),
                "traffic_flow": traffic_flow,
                "traffic_density": traffic_density,
                "hour": hour,
                "day_of_week": dow,
                "prediction_horizon": horizon_mins,
                "target_timestamp": target_ts.isoformat(),
                "future_travel_time": future_travel_time_sec,
            })

    df = pd.DataFrame(rows)

    # Sort chronologically
    df["timestamp_dt"] = pd.to_datetime(df["timestamp"])
    df = df.sort_values(by=["timestamp_dt", "segment_id"]).drop(columns=["timestamp_dt"]).reset_index(drop=True)

    # Ensure parent directory exists
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    # Save to CSV
    df.to_csv(output_path, index=False)
    print(f"[Synthetic Generator] Generated {len(df)} synthetic traffic rows at '{output_path}'.")
    return df


if __name__ == "__main__":
    generate_synthetic_traffic_dataset()
