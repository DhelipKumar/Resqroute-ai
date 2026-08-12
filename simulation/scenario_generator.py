"""
ResQRoute AI - SUMO & TraCI Scenario Generator
-----------------------------------------------
Generates SUMO network XML and vehicle route XML files for 5 controlled traffic scenarios.
NOTE: SUMO-GENERATED TRAFFIC IS A CONTROLLED SIMULATION ENVIRONMENT, NOT REAL-WORLD LIVE TRAFFIC.
"""

import os
import sys
import xml.etree.ElementTree as ET
from xml.dom import minidom
from pathlib import Path
from typing import Dict, Any, List

# Ensure project root is in sys.path
root_path = Path(__file__).resolve().parent.parent
if str(root_path) not in sys.path:
    sys.path.insert(0, str(root_path))


class SUMOScenarioGenerator:
    """
    Generates SUMO XML configuration, network, and demand route files.
    """

    SCENARIOS = [
        "normal_traffic",
        "peak_traffic",
        "increasing_congestion",
        "congestion_after_departure",
        "dynamic_congestion",
    ]

    def __init__(self, output_dir: str = "simulation"):
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)

    def generate_sumo_network_xml(self, filename: str = "network.net.xml") -> str:
        """Generates a valid XML representation of SUMO road network nodes and edges."""
        filepath = os.path.join(self.output_dir, filename)

        net_xml = """<?xml version="1.0" encoding="UTF-8"?>
<net version="1.16" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
    <location netOffset="0.00,0.00" convBoundary="0.00,0.00,3000.00,3000.00" origBoundary="0.00,0.00,3000.00,3000.00" projParameter="!"/>
    
    <edge id="SEG_101" from="node_1" to="node_2" priority="2" type="primary">
        <lane id="SEG_101_0" index="0" speed="13.89" length="1200.00" shape="0.00,0.00 1200.00,0.00"/>
    </edge>
    <edge id="SEG_102" from="node_2" to="node_3" priority="2" type="primary">
        <lane id="SEG_102_0" index="0" speed="11.11" length="1400.00" shape="1200.00,0.00 2600.00,0.00"/>
    </edge>
    <edge id="SEG_103" from="node_2" to="node_4" priority="1" type="secondary">
        <lane id="SEG_103_0" index="0" speed="13.89" length="1600.00" shape="1200.00,0.00 2800.00,500.00"/>
    </edge>
    <edge id="SEG_104" from="node_3" to="node_5" priority="3" type="highway">
        <lane id="SEG_104_0" index="0" speed="22.22" length="1500.00" shape="2600.00,0.00 4100.00,0.00"/>
    </edge>

    <junction id="node_1" type="priority" x="0.00" y="0.00"/>
    <junction id="node_2" type="priority" x="1200.00" y="0.00"/>
    <junction id="node_3" type="priority" x="2600.00" y="0.00"/>
    <junction id="node_4" type="priority" x="2800.00" y="500.00"/>
    <junction id="node_5" type="priority" x="4100.00" y="0.00"/>
</net>
"""
        with open(filepath, "w") as f:
            f.write(net_xml)

        print(f"[ScenarioGenerator] Created SUMO network file at '{filepath}'.")
        return filepath

    def generate_routes_xml(
        self,
        scenario_name: str = "congestion_after_departure",
        filename: str = "routes.rou.xml",
    ) -> str:
        """Generates SUMO vehicle types, flows, and emergency vehicle routes for specified scenario."""
        if scenario_name not in self.SCENARIOS:
            raise ValueError(f"Unknown scenario '{scenario_name}'. Valid options: {self.SCENARIOS}")

        filepath = os.path.join(self.output_dir, filename)

        # Base vehicle parameters per scenario
        if scenario_name == "normal_traffic":
            flow_veh_per_hour = 300
        elif scenario_name == "peak_traffic":
            flow_veh_per_hour = 1200
        elif scenario_name == "increasing_congestion":
            flow_veh_per_hour = 900
        elif scenario_name == "congestion_after_departure":
            flow_veh_per_hour = 1100
        else:  # dynamic_congestion
            flow_veh_per_hour = 800

        routes_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<routes xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
    <!-- Vehicle Types -->
    <vType id="passenger" vClass="passenger" accel="2.6" decel="4.5" sigma="0.5" length="4.5" minGap="2.5" maxSpeed="14.0"/>
    <vType id="truck" vClass="truck" accel="1.2" decel="3.0" sigma="0.5" length="10.0" minGap="3.0" maxSpeed="10.0"/>
    <vType id="emergency" vClass="emergency" accel="3.5" decel="5.0" sigma="0.1" length="6.0" minGap="1.5" maxSpeed="25.0" speedFactor="1.3" guiShape="emergency"/>

    <!-- Routes -->
    <route id="route_main" edges="SEG_101 SEG_102 SEG_104"/>
    <route id="route_bypass" edges="SEG_101 SEG_103"/>

    <!-- Background Traffic Flow -->
    <flow id="flow_background" type="passenger" route="route_main" begin="0" end="3600" vehsPerHour="{flow_veh_per_hour}"/>
    <flow id="flow_heavy" type="truck" route="route_main" begin="0" end="3600" vehsPerHour="{int(flow_veh_per_hour * 0.2)}"/>

    <!-- Emergency Vehicle Departure -->
    <vehicle id="EMERGENCY_AMB_104" type="emergency" route="route_main" depart="10"/>
</routes>
"""
        with open(filepath, "w") as f:
            f.write(routes_xml)

        print(f"[ScenarioGenerator] Created SUMO route XML for scenario '{scenario_name}' at '{filepath}'.")
        return filepath

    def generate_sumocfg_xml(
        self,
        net_file: str = "network.net.xml",
        route_file: str = "routes.rou.xml",
        cfg_file: str = "simulation.sumocfg",
    ) -> str:
        """Generates SUMO main configuration file."""
        filepath = os.path.join(self.output_dir, cfg_file)

        cfg_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<configuration xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
    <input>
        <net-file value="{net_file}"/>
        <route-files value="{route_file}"/>
    </input>
    <time>
        <begin value="0"/>
        <end value="3600"/>
        <step-length value="1.0"/>
    </time>
</configuration>
"""
        with open(filepath, "w") as f:
            f.write(cfg_xml)

        print(f"[ScenarioGenerator] Created SUMO config file at '{filepath}'.")
        return filepath


if __name__ == "__main__":
    gen = SUMOScenarioGenerator()
    gen.generate_sumo_network_xml()
    gen.generate_routes_xml("congestion_after_departure")
    gen.generate_sumocfg_xml()
