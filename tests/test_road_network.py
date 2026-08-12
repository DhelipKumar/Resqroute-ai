import os
import sys
from pathlib import Path
import pytest
import networkx as nx

# Ensure project root is in sys.path
root_path = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root_path))

from ml.road_network import RoadNetworkManager


@pytest.fixture(scope="module")
def road_manager(tmp_path_factory):
    """Fixture providing a initialized RoadNetworkManager with loaded graph."""
    tmp_dir = tmp_path_factory.mktemp("cache")
    rnm = RoadNetworkManager(cache_dir=str(tmp_dir))
    rnm.load_osm_network(center_point=(13.0827, 80.2707), dist=1000)
    return rnm


def test_graph_structure_and_nodes(road_manager):
    """Verify graph creation, node count, and edge count."""
    G = road_manager.graph
    assert G is not None
    assert isinstance(G, nx.MultiDiGraph)
    assert len(G.nodes) > 0
    assert len(G.edges) > 0


def test_edge_attributes_integrity(road_manager):
    """Verify all 8 required edge attributes exist for every segment."""
    G = road_manager.graph
    required_attributes = [
        "segment_id",
        "source",
        "destination",
        "road_length",
        "road_type",
        "speed_info",
        "base_travel_time",
        "geometry",
    ]

    for u, v, k, data in G.edges(keys=True, data=True):
        for attr in required_attributes:
            assert attr in data, f"Edge ({u}, {v}) missing required attribute '{attr}'!"

        # Specific type & range checks
        assert isinstance(data["segment_id"], str)
        assert data["segment_id"].startswith("SEG_")
        assert data["road_length"] > 0
        assert data["speed_info"] > 0
        assert data["base_travel_time"] > 0
        assert data["road_type"] in ["Primary", "Secondary", "Residential", "Highway"]


def test_nearest_node_lookup(road_manager):
    """Test spatial coordinate lookup returning valid node ID."""
    nearest_node = road_manager.get_nearest_node(lat=13.0827, lon=80.2707)
    assert nearest_node in road_manager.graph.nodes


def test_graph_caching(road_manager):
    """Test graph serialization and deserialization from cache."""
    cache_path = road_manager.cache_graph("test_cache.joblib")
    assert os.path.exists(cache_path)

    new_rnm = RoadNetworkManager(cache_dir=os.path.dirname(cache_path))
    loaded_g = new_rnm.load_cached_graph("test_cache.joblib")

    assert len(loaded_g.nodes) == len(road_manager.graph.nodes)
    assert len(loaded_g.edges) == len(road_manager.graph.edges)
