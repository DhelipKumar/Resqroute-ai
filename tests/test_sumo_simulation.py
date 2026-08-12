import os
import sys
from pathlib import Path
import pytest
import pandas as pd

# Ensure project root is in sys.path
root_path = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root_path))

from simulation.scenario_generator import SUMOScenarioGenerator
from simulation.sumo_manager import SUMOSimulationManager
from ml.pipeline import TrafficDataPipeline


def test_scenario_generator_all_scenarios(tmp_path):
    """Verify scenario generator builds XML files for all 5 scenarios."""
    gen = SUMOScenarioGenerator(output_dir=str(tmp_path))
    gen.generate_sumo_network_xml()

    for sc in SUMOScenarioGenerator.SCENARIOS:
        rou_file = gen.generate_routes_xml(sc, f"routes_{sc}.rou.xml")
        assert os.path.exists(rou_file)


def test_sumo_simulation_controls(tmp_path):
    """Test start, pause, resume, reset, and step simulation controls."""
    mgr = SUMOSimulationManager(simulation_dir=str(tmp_path))

    # Test Start
    assert mgr.start_simulation("congestion_after_departure") is True
    assert mgr.is_running is True

    # Test Step
    step_data = mgr.step(10)
    assert len(step_data) > 0
    assert mgr.current_step == 10

    # Test Pause & Resume
    assert mgr.pause_simulation() is True
    assert mgr.is_paused is True
    assert mgr.resume_simulation() is True
    assert mgr.is_paused is False

    # Test Reset
    assert mgr.reset_simulation() is True
    assert mgr.current_step == 0


def test_export_traffic_data_ml_schema(tmp_path):
    """Verify exported simulation dataset strictly matches Phase 3 ML pipeline schema."""
    mgr = SUMOSimulationManager(simulation_dir=str(tmp_path))
    mgr.start_simulation("congestion_after_departure")
    mgr.step(30)

    export_csv = str(tmp_path / "sumo_traffic_export.csv")
    out_path = mgr.export_traffic_data(export_csv)

    assert os.path.exists(out_path)

    # Validate using TrafficDataPipeline
    pipeline = TrafficDataPipeline()
    df = pipeline.load_csv(out_path)

    assert pipeline.validate_schema(df) is True
    assert len(df) >= 30

    required_fields = [
        "segment_id", "timestamp", "road_length", "road_type",
        "current_speed", "recent_average_speed", "traffic_flow",
        "traffic_density", "hour", "day_of_week", "prediction_horizon",
        "target_timestamp", "future_travel_time"
    ]
    for col in required_fields:
        assert col in df.columns, f"Exported SUMO CSV missing field '{col}'!"
