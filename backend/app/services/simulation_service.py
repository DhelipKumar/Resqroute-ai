"""
Simulation Service Layer - Decouples SUMO / TraCI simulation interaction from API route handlers.
"""

from typing import Dict, Any
from simulation.sumo_manager import SUMOSimulationManager


class SimulationService:

    def __init__(self):
        self.manager = SUMOSimulationManager()

    def start(self, scenario_name: str = "congestion_after_departure") -> Dict[str, Any]:
        success = self.manager.start_simulation(scenario_name)
        return {
            "success": success,
            "action": "start",
            "scenario_name": scenario_name,
            "current_step": self.manager.current_step,
            "is_running": self.manager.is_running,
            "is_paused": self.manager.is_paused,
        }

    def pause(self) -> Dict[str, Any]:
        success = self.manager.pause_simulation()
        return {
            "success": success,
            "action": "pause",
            "scenario_name": self.manager.current_scenario,
            "current_step": self.manager.current_step,
            "is_running": self.manager.is_running,
            "is_paused": self.manager.is_paused,
        }

    def reset(self) -> Dict[str, Any]:
        success = self.manager.reset_simulation()
        return {
            "success": success,
            "action": "reset",
            "scenario_name": self.manager.current_scenario,
            "current_step": self.manager.current_step,
            "is_running": self.manager.is_running,
            "is_paused": self.manager.is_paused,
        }

    def get_status(self) -> Dict[str, Any]:
        return {
            "is_running": self.manager.is_running,
            "is_paused": self.manager.is_paused,
            "current_step": self.manager.current_step,
            "scenario_name": self.manager.current_scenario,
            "recorded_records_count": len(self.manager.recorded_metrics),
        }


simulation_service = SimulationService()
