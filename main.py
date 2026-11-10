import geopandas as gpd
from shapely.geometry import Point
import pprint

nwi_path = r"C:\Users\sperks\.vscode\projects\EELS\gis\testing\NWI_WA_Target_Wetlands_.shp"
nhd_path = r"C:\Users\sperks\.vscode\projects\EELS\gis\testing\WA_3dhp_Flowline_.shp"

print("Loading data...")
nwi = gpd.read_file(nwi_path)
nhd = gpd.read_file(nhd_path)

def build_nhd_river_graph(nhd_gdf, snap_distance=1e-6):
    """
    Build a graph from the NHD river linework.

    A graph is a way to represent a network as:
        - nodes = points or junctions
        - edges = connections between nodes

    In this case:
        - node = the start or end coordinate of a river segment
        - edge = the river segment itself

    Parameters
    ----------
    nhd_gdf : geopandas.GeoDataFrame
        A GeoDataFrame containing NHD river lines.
    snap_distance : float
        Small tolerance used to snap nearly identical endpoints together.
        This prevents tiny floating-point differences from creating false
        breaks in the network.

    Returns
    -------
    graph : dict
        A dictionary where each key is a node and each value is a set of
        neighboring nodes.
    segment_to_nodes : dict
        A mapping from a river segment index to its two endpoint nodes.
    """

    # graph is the actual network. It is a dictionary where:
    #   key = a node (a coordinate tuple such as (x, y))
    #   value = a set of nodes connected to it
    #
    # Example:
    #   graph = {
    #       (0, 0): {(1, 0), (0, 1)},
    #       (1, 0): {(0, 0)},
    #       (0, 1): {(0, 0)}
    #   }
    #
    # This means the node (0,0) is connected to (1,0) and (0,1).
    graph = {}

    # segment_to_nodes stores the two endpoints of each river segment.
    # This is needed later because after we build the graph, we still need to
    # know which actual river segment is associated with which graph connection.
    #
    # Example:
    #   segment_to_nodes[17] = ((100, 200), (110, 210))
    # meaning segment 17 starts at (100,200) and ends at (110,210)
    segment_to_nodes = {}

    # --------------------------------------------------------------------
    # 2) Define a helper that snaps coordinates into a shared node ID.
    # --------------------------------------------------------------------
    # We do this because two line endpoints may be numerically very close but not
    # exactly identical due to floating-point noise or GIS processing.
    #
    # Example:
    #   (123.456, 789.012) and (123.4560001, 789.0120002)
    # should probably be treated as the same connection point in a stream network.
    #
    # The snap_distance is used to collapse nearly identical coordinates into one
    # node. We divide by snap_distance and round to an integer to create a stable key.
    def snap_point(xy):
        # Convert the coordinate tuple to a Python tuple so we can safely index it.
        xy = tuple(xy)

        # We only need x and y. Some geometries may include a z value, such as
        # (x, y, z). We ignore z for graph connectivity, because the network is in 2D.
        if len(xy) < 2:
            raise ValueError(f"Point must have at least x,y: {xy}")
        x, y = xy[:2]

        # This makes coordinates into a stable integer-like key.
        # Example: (1000.123, 2000.456) with snap_distance=1e-6 becomes
        # (1000123000, 2000456000) approximately.
        # This is just a way to group near-identical coordinates together.
        return (round(x / snap_distance), round(y / snap_distance))

    # --------------------------------------------------------------------
    # 3) Loop through every river feature in the NHD dataset.
    # --------------------------------------------------------------------
    for segment_id, row in nhd_gdf.iterrows():
        geom = row.geometry

        # Skip null or empty geometries. These cannot form network connections.
        if geom is None or geom.is_empty:
            continue

        # Some NHD features may be MultiLineString, meaning one row contains
        # multiple connected line pieces. We break each piece into its own part
        # so that we can treat each one as a segment.
        parts = []
        if geom.geom_type == 'MultiLineString':
            parts = list(geom.geoms)
        else:
            parts = [geom]
    
        # Handle each line piece separately.
        for part in parts:
            if part is None or part.is_empty:
                continue

            # Extract the coordinates of the line.
            # A line is a sequence of vertices, like:
            #   [(x1, y1), (x2, y2), (x3, y3), ...]
            coords = list(part.coords)

            # A line with fewer than 2 points cannot form an edge.
            if len(coords) < 2:
                continue

            # The start is the first coordinate and the end is the last coordinate.
            # These are the two endpoints of the river segment.
            start_xy = coords[0]
            end_xy = coords[-1]

            # Snap those coordinates to a shared node key so endpoints that are
            # effectively the same are treated as the same graph node.
            start_node = snap_point(start_xy)
            end_node = snap_point(end_xy)

            # Save which graph nodes belong to this segment.
            # This lets us map each actual river feature back to the node pairs.
            segment_to_nodes[segment_id] = (start_node, end_node)

            # Make sure both endpoints exist as keys in the graph.
            # setdefault only adds the key if it does not already exist.
            # If it already exists, we leave it alone.
            graph.setdefault(start_node, set())
            graph.setdefault(end_node, set())

            # Add the connection between the two endpoints.
            # This is the essence of the graph.
            # If one endpoint connects to the other, then the river segment is an edge.
            graph[start_node].add(end_node)
            graph[end_node].add(start_node)

    # --------------------------------------------------------------------
    # 4) Return both the graph and the segment mapping.
    # --------------------------------------------------------------------
    # We return both because they answer two different questions:
    #
    #   graph:
    #       "Which nodes are connected to which other nodes?"
    #
    #   segment_to_nodes:
    #       "Which river segment belongs to this node pair?"
    #
    # Later we will use the graph to find connected network components, and the
    # segment_to_nodes mapping to identify which actual river segments are in each component.
    return graph, segment_to_nodes


print("\nStarting graph..")
# Example usage:
graph, segment_to_nodes = build_nhd_river_graph(nhd)
print(f"Nodes in graph: {len(graph)}")
print(f"Segments mapped: {len(segment_to_nodes)}")
#pprint.pp(graph)
