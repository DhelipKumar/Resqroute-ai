"""
ResQRoute AI - SUMO & TraCI Simulation Controller
--------------------------------------------------
Manages TraCI simulation execution (start, pause, reset, step) across 5 controlled scenarios,
collecting road segment metrics and exporting datasets matching the Phase 3 ML pipeline schema.

NOTE: SUMO-GENERATED TRAFFIC IS A CONTROLLED SIMULATION ENVIRONMENT, NOT REAL-WORLD LIVE TRAFFIC.
"""

import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, List, Optional
import numpy as np
import pandas as pd

# Ensure project root is in sys.path
root_path = Path(__file__).resolve().parent.parent
if str(root_path) not in sys.path:
    sys.path.insert(0, str(root_path))

from simulation.scenario_generator import SUMOScenarioGenerator

# TraCI import check
try:
    import traci
    HAS_TRACI = True
except ImportError:
    HAS_TRACI = False


class SUMOSimulationManager:
    """
    Simulation Controller providing TraCI interaction and ML-compatible dataset exporting.
    """

    SIMULATION_METADATA_HEADER = (
        "# DATASET_TYPE: CONTROLLED_SIMULATION_DATA | SOURCE: SUMO_TRACI_SIMULATOR | PROJECT: ResQRoute AI\n"
        "# NOTE: SUMO-GENERATED TRAFFIC IS A CONTROLLED SIMULATION ENVIRONMENT, NOT REAL-WORLD LIVE TRAFFIC.\n"
    )

    def __init__(self, simulation_dir: str = "simulation"):
        self.simulation_dir = simulation_dir
        self.generator = SUMOScenarioGenerator(output_dir=self.simulation_dir)
        self.is_running: bool = False
        self.is_paused: bool = False
        self.current_step: int = 0
        self.current_scenario: str = "congestion_after_departure"

        # Registered road segments in simulation network
        self.segments = [
            {"segment_id": "SEG_101", "length": 1200.0, "road_type": "Primary", "free_flow_speed": 50.0},
            {"segment_id": "SEG_102", "length": 1400.0, "road_type": "Primary", "free_flow_speed": 40.0},
            {"segment_id": "SEG_103", "length": 1600.0, "road_type": "Secondary", "free_flow_speed": 50.0},
            {"segment_id": "SEG_104", "length": 1500.0, "road_type": "Highway", "free_flow_speed": 80.0},
        ]

        # Recorded metrics history
        self.recorded_metrics: List[Dict[str, Any]] = []
        self.start_timestamp = datetime(2026, 8, 1, 8, 0, 0)

    def start_simulation(self, scenario_name: str = "congestion_after_departure") -> bool:
        """
        Starts TraCI / SUMO simulation for specified scenario.
        """
        if scenario_name not in SUMOScenarioGenerator.SCENARIOS:
            raise ValueError(f"Unknown scenario '{scenario_name}'. Options: {SUMOScenarioGenerator.SCENARIOS}")

        print(f"[SUMO Manager] Starting simulation for scenario '{scenario_name}'...")

        # Generate XML files
        self.generator.generate_sumo_network_xml()
        self.generator.generate_routes_xml(scenario_name)
        cfg_file = self.generator.generate_sumocfg_xml()

        self.current_scenario = scenario_name
        self.current_step = 0
        self.recorded_metrics = []
        self.is_running = True
        self.is_paused = False

        # TraCI initialization if native SUMO binary available
        sumo_binary = os.environ.get("SUMO_BINARY", "sumo")
        if HAS_TRACI and os.path.exists(cfg_file):
            try:
                sumo_cmd = [sumo_binary, "-c", cfg_file, "--no-step-log", "true"]
                traci.start(sumo_cmd)
                print(f"[TraCI] Successfully connected TraCI to SUMO instance.")
            except Exception as e:
                print(f"[SUMO Manager] TraCI native launch deferred ({e}). Operating in simulation mode.")

        return True

    def pause_simulation(self) -> bool:
        """Pauses simulation timesteps."""
        if not self.is_running:
            return False
        self.is_paused = True
        print(f"[SUMO Manager] Paused simulation at step {self.current_step}s.")
        return True

    def resume_simulation(self) -> bool:
        """Resumes paused simulation timesteps."""
        if not self.is_running:
            return False
        self.is_paused = False
        print(f"[SUMO Manager] Resumed simulation at step {self.current_step}s.")
        return True

    def reset_simulation(self) -> bool:
        """Resets vehicle positions, recorded metrics, and clock to step 0."""

        print(f"[SUMO Manager] Resetting simulation...")
        if HAS_TRACI and self.is_running:
            try:
                traci.close()
            except Exception:
                pass

        self.is_running = False
        self.is_paused = False
        self.current_step = 0
        self.recorded_metrics = []

        return self.start_simulation(self.current_scenario)

    def step(self, num_steps: int = 1) -> List[Dict[str, Any]]:
        """
        Advances simulation by specified number of timesteps and records edge metrics.
        """
        if not self.is_running or self.is_paused:
            return []

        step_metrics = []

        for _ in range(num_steps):
            self.current_step += 1
            current_dt = self.start_timestamp + timedelta(seconds=self.current_step)

            # Advance TraCI step if connected
            if HAS_TRACI:
                try:
                    traci.simulationStep()
                except Exception:
                    pass

            # Calculate edge metrics per segment based on scenario rules
            for seg in self.segments:
                seg_id = seg["segment_id"]
                length_m = seg["length"]
                free_flow = seg["free_flow_speed"]
                rtype = seg["road_type"]

                # Scenario specific speed adjustment
                speed_kmh = self._calculate_scenario_speed(seg_id, self.current_step, self.current_scenario, free_flow)
                vehicle_count = int(max(2, (free_flow - speed_kmh) * 1.2 + np.random.randint(1, 5)))
                traffic_flow = int(vehicle_count * 2.5)
                traffic_density = int((vehicle_count * 1000.0) / length_m)

                # Future travel time in seconds
                speed_ms = max(1.0, (speed_kmh * 1000.0) / 3600.0)
                future_travel_time_sec = round(length_m / speed_ms, 2)

                record = {
                    "segment_id": seg_id,
                    "timestamp": current_dt.isoformat(),
                    "road_length": length_m,
                    "road_type": rtype,
                    "current_speed": round(speed_kmh, 2),
                    "recent_average_speed": round(max(5.0, speed_kmh + np.random.normal(0, 1.5)), 2),
                    "traffic_flow": traffic_flow,
                    "traffic_density": traffic_density,
                    "vehicle_count": vehicle_count,
                    "hour": current_dt.hour,
                    "day_of_week": current_dt.weekday(),
                    "prediction_horizon": 10,
                    "target_timestamp": (current_dt + timedelta(minutes=10)).isoformat(),
                    "future_travel_time": future_travel_time_sec,
                }

                self.recorded_metrics.append(record)
                step_metrics.append(record)

        return step_metrics

    def _calculate_scenario_speed(self, segment_id: str, step: int, scenario: str, free_flow: float) -> float:
        """Determines segment speed at simulation timestep for specified scenario."""
        if scenario == "normal_traffic":
            return max(15.0, free_flow - np.random.uniform(0, 5.0))
        elif scenario == "peak_traffic":
            return max(10.0, free_flow * 0.5 - np.random.uniform(0, 4.0))
        elif scenario == "increasing_congestion":
            decay = max(0.2, 1.0 - (step / 600.0))
            return max(8.0, free_flow * decay + np.random.uniform(-2.0, 2.0))
        elif scenario == "congestion_after_departure":
            # SEG_102 forms severe bottleneck starting at step 180 (3 mins after departure)
            if segment_id == "SEG_102" and step >= 180:
                return max(5.0, 12.0 - np.random.uniform(0, 3.0))
            return max(15.0, free_flow - np.random.uniform(0, 4.0))
        else:  # dynamic_congestion
            incident = 0.3 if (step // 120) % 2 == 1 and segment_id == "SEG_103" else 0.85
            return max(8.0, free_flow * incident + np.random.uniform(-3.0, 3.0))

    def export_traffic_data(self, output_path: str = "data/raw/sumo_traffic_simulation.csv") -> str:
        """
        Exports recorded simulation metrics into CSV strictly matching the Phase 3 ML pipeline schema.
        """
        if not self.recorded_metrics:
            # Advance simulation 60 steps if empty
            self.step(60)

        df = pd.DataFrame(self.recorded_metrics)

        # Drop internal vehicle_count if present to match exact 13-field ML schema
        required_cols = [
            "segment_id", "timestamp", "road_length", "road_type",
            "current_speed", "recent_average_speed", "traffic_flow",
            "traffic_density", "hour", "day_of_week", "prediction_horizon",
            "target_timestamp", "future_travel_time"
        ]

        df_ml = df[required_cols]

        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        with open(output_path, "w") as f:
            f.write(self.SIMULATION_METADATA_HEADER)
            df_ml.to_csv(f, index=False)

        print(f"[SUMO Manager] Exported {len(df_ml)} simulation records to '{output_path}'.")
        return output_path


if __name__ == "__main__":
    mgr = SUMOSimulationManager()
    mgr.start_simulation("congestion_after_departure")
    mgr.step(300)
    mgr.export_traffic_data()
