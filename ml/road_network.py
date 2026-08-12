"""
ResQRoute AI - Road Network Graph Manager
-----------------------------------------
Loads, cleans, enriches, caches, and visualizes urban OpenStreetMap road networks
using OSMnx and NetworkX.
"""

import os
import sys
import joblib
from pathlib import Path
from typing import Tuple, Dict, Any, Optional, List
import numpy as np
import networkx as nx
from shapely.geometry import LineString

# Ensure project root is in sys.path
root_path = Path(__file__).resolve().parent.parent
if str(root_path) not in sys.path:
    sys.path.insert(0, str(root_path))

try:
    import osmnx as ox
    import folium
    HAS_OSMNX = True
except ImportError:
    HAS_OSMNX = False


class RoadNetworkManager:
    """
    Manages spatial road graph creation, attribute enrichment, node lookups, and caching.
    """

    DEFAULT_SPEEDS = {
        "motorway": 80.0,
        "trunk": 70.0,
        "primary": 50.0,
        "secondary": 40.0,
        "tertiary": 35.0,
        "residential": 30.0,
        "unclassified": 30.0,
    }

    def __init__(self, cache_dir: str = "data/processed"):
        self.cache_dir = cache_dir
        os.makedirs(self.cache_dir, exist_ok=True)
        self.graph: Optional[nx.MultiDiGraph] = None

    def load_osm_network(
        self,
        center_point: Tuple[float, float] = (13.0827, 80.2707),  # Chennai Central
        dist: int = 1500,
        network_type: str = "drive",
    ) -> nx.MultiDiGraph:
        """
        Step 1: Download small OpenStreetMap road network for prototype.
        Falls back to offline synthetic grid graph if OSM download is restricted.
        """
        print(f"[RoadNetwork] Loading OSM network near center={center_point}, radius={dist}m...")
        if HAS_OSMNX:
            try:
                # Set OSMnx settings for modern ox v2+
                ox.settings.use_cache = True
                ox.settings.log_console = False
                
                # Fetch graph around center point
                G = ox.graph_from_point(center_point, dist=dist, network_type=network_type)
                print(f"[RoadNetwork] Successfully downloaded OSM graph: {len(G.nodes)} nodes, {len(G.edges)} edges.")
                self.graph = G
                return self.enrich_graph(G)
            except Exception as e:
                print(f"[RoadNetwork] OSMnx live download encountered: {e}. Falling back to offline graph builder.")

        # Fallback synthetic spatial graph
        return self._generate_fallback_network(center_point)

    def _generate_fallback_network(self, center_point: Tuple[float, float]) -> nx.MultiDiGraph:
        """Generates an offline synthetic 4x4 grid road network if offline."""
        print("[RoadNetwork] Constructing offline synthetic grid graph...")
        G = nx.MultiDiGraph()
        lat0, lon0 = center_point

        # Create 4x4 grid of nodes
        for r in range(4):
            for c in range(4):
                node_id = r * 4 + c + 100
                lat = lat0 + (r - 1.5) * 0.005
                lon = lon0 + (c - 1.5) * 0.005
                G.add_node(node_id, y=lat, x=lon, lat=lat, lon=lon)

        # Connect grid edges
        for r in range(4):
            for c in range(4):
                u = r * 4 + c + 100
                # Right neighbor
                if c < 3:
                    v = u + 1
                    G.add_edge(u, v, key=0, length=750.0, highway="primary")
                    G.add_edge(v, u, key=0, length=750.0, highway="primary")
                # Down neighbor
                if r < 3:
                    v = u + 4
                    G.add_edge(u, v, key=0, length=850.0, highway="secondary")
                    G.add_edge(v, u, key=0, length=850.0, highway="secondary")

        self.graph = G
        return self.enrich_graph(G)

    def enrich_graph(self, G: nx.MultiDiGraph) -> nx.MultiDiGraph:
        """
        Executes Steps 2, 3, 4, 5, 6:
        - NetworkX graph creation & unique segment IDs
        - Edge attribute cleaning & standardizing
        - Length & base travel-time calculation
        """
        for u, v, k, data in G.edges(keys=True, data=True):
            # Step 3: Unique Segment ID
            segment_id = f"SEG_{u}_{v}_{k}"
            data["segment_id"] = segment_id
            data["source"] = u
            data["destination"] = v

            # Step 4: Edge attribute cleaning (Road Type & Speed Info)
            hw = data.get("highway", "primary")
            if isinstance(hw, list):
                hw = hw[0]
            hw_str = str(hw).lower()

            if "motorway" in hw_str or "trunk" in hw_str:
                road_type = "Highway"
                speed_kmh = 80.0
            elif "primary" in hw_str:
                road_type = "Primary"
                speed_kmh = 50.0
            elif "secondary" in hw_str or "tertiary" in hw_str:
                road_type = "Secondary"
                speed_kmh = 40.0
            else:
                road_type = "Residential"
                speed_kmh = 30.0

            # Override with maxspeed if available
            maxspeed = data.get("maxspeed", None)
            if maxspeed is not None:
                try:
                    if isinstance(maxspeed, list):
                        maxspeed = maxspeed[0]
                    parsed_speed = float(str(maxspeed).replace("km/h", "").strip())
                    if 10.0 <= parsed_speed <= 140.0:
                        speed_kmh = parsed_speed
                except Exception:
                    pass

            data["road_type"] = road_type
            data["speed_info"] = float(speed_kmh)

            # Step 5: Road-length calculation
            if "length" not in data or data["length"] is None or data["length"] <= 0:
                # Calculate Euclidean length between nodes
                u_node = G.nodes[u]
                v_node = G.nodes[v]
                dx = (u_node["x"] - v_node["x"]) * 111000.0 * np.cos(np.radians(u_node["y"]))
                dy = (u_node["y"] - v_node["y"]) * 111000.0
                data["length"] = float(np.sqrt(dx * dx + dy * dy))

            road_length = float(data["length"])
            data["road_length"] = road_length

            # Step 6: Base travel-time calculation in seconds (t = length / (speed_m_per_s))
            speed_ms = (speed_kmh * 1000.0) / 3600.0
            data["base_travel_time"] = round(road_length / speed_ms, 2)

            # Geometry handling
            if "geometry" not in data or data["geometry"] is None:
                u_node = G.nodes[u]
                v_node = G.nodes[v]
                data["geometry"] = LineString([
                    (u_node["x"], u_node["y"]),
                    (v_node["x"], v_node["y"])
                ])

        self.graph = G
        return G

    def get_nearest_node(self, lat: float, lon: float) -> int:
        """
        Step 7: Nearest-node lookup from (lat, lon) coordinates.
        """
        if self.graph is None:
            raise ValueError("Graph not loaded! Call load_osm_network() first.")

        if HAS_OSMNX:
            try:
                # ox.distance.nearest_nodes expects (G, X=lon, Y=lat)
                return ox.distance.nearest_nodes(self.graph, X=lon, Y=lat)
            except Exception:
                pass

        # Fallback Euclidean/Haversine nearest node lookup
        best_node = None
        min_dist = float("inf")
        for n, data in self.graph.nodes(data=True):
            n_lat = data.get("y", data.get("lat", 0.0))
            n_lon = data.get("x", data.get("lon", 0.0))
            dist = (n_lat - lat) ** 2 + (n_lon - lon) ** 2
            if dist < min_dist:
                min_dist = dist
                best_node = n

        return best_node

    def cache_graph(self, filename: str = "road_network_graph.joblib") -> str:
        """
        Step 8: Graph caching to local filesystem.
        """
        if self.graph is None:
            raise ValueError("No graph available to cache.")

        filepath = os.path.join(self.cache_dir, filename)
        joblib.dump(self.graph, filepath)
        print(f"[Cache] Saved graph object to '{filepath}'.")

        # Also attempt GraphML export if compatible
        try:
            graphml_path = os.path.join(self.cache_dir, "road_network_graph.graphml")
            if HAS_OSMNX:
                ox.save_graphml(self.graph, graphml_path)
                print(f"[Cache] Saved GraphML to '{graphml_path}'.")
        except Exception:
            pass

        return filepath

    def load_cached_graph(self, filename: str = "road_network_graph.joblib") -> nx.MultiDiGraph:
        """Loads cached graph object."""
        filepath = os.path.join(self.cache_dir, filename)
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Cached graph file not found at '{filepath}'.")

        self.graph = joblib.load(filepath)
        print(f"[Cache] Successfully loaded cached graph from '{filepath}'.")
        return self.graph

    def visualize_map(self, output_html: str = "road_network_map.html") -> str:
        """
        Step 9: Map visualization rendering interactive Leaflet map HTML file.
        """
        if self.graph is None:
            raise ValueError("No graph available to visualize.")

        # Find center of graph nodes
        lats = [data.get("y", data.get("lat")) for _, data in self.graph.nodes(data=True)]
        lons = [data.get("x", data.get("lon")) for _, data in self.graph.nodes(data=True)]
        center_lat, center_lon = float(np.mean(lats)), float(np.mean(lons))

        if HAS_OSMNX:
            try:
                m = ox.plot_graph_folium(self.graph, tiles="cartodbdarkmatter", color="#00f0ff", weight=3)
                filepath = os.path.join(self.cache_dir, output_html)
                m.save(filepath)
                print(f"[Map] Rendered OSMnx Folium interactive map at '{filepath}'.")
                return filepath
            except Exception as e:
                print(f"[Map] Folium render fallback: {e}")

        # Fallback basic folium map
        m = folium.Map(location=[center_lat, center_lon], zoom_start=14, tiles="cartodbdarkmatter")
        for u, v, k, data in self.graph.edges(keys=True, data=True):
            u_data = self.graph.nodes[u]
            v_data = self.graph.nodes[v]
            coords = [[u_data["y"], u_data["x"]], [v_data["y"], v_data["x"]]]
            folium.PolyLine(coords, color="#00f0ff", weight=3, opacity=0.8).add_to(m)

        filepath = os.path.join(self.cache_dir, output_html)
        m.save(filepath)
        print(f"[Map] Rendered interactive map at '{filepath}'.")
        return filepath


if __name__ == "__main__":
    rnm = RoadNetworkManager()
    g = rnm.load_osm_network()
    rnm.cache_graph()
    rnm.visualize_map()
