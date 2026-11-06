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

    Each river segment becomes an edge between two nodes:
        node = (x, y) coordinate at a segment end
        edge = the river segment that connects those two nodes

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
    graph = {}
    segment_to_nodes = {}

    def snap_point(xy):
        xy = tuple(xy)
        if len(xy) < 2:
            raise ValueError(f"Point must have at least x,y: {xy}")
        x, y = xy[:2]
        return (round(x / snap_distance), round(y / snap_distance))

    for segment_id, row in nhd_gdf.iterrows():
        geom = row.geometry
        if geom is None or geom.is_empty:
            continue

        parts = []
        if geom.geom_type == 'MultiLineString':
            parts = list(geom.geoms)
        else:
            parts = [geom]

        for part in parts:
            if part is None or part.is_empty:
                continue

            coords = list(part.coords)
            if len(coords) < 2:
                continue

            start_xy = coords[0]
            end_xy = coords[-1]

            start_node = snap_point(start_xy)
            end_node = snap_point(end_xy)

            segment_to_nodes[segment_id] = (start_node, end_node)

            graph.setdefault(start_node, set())
            graph.setdefault(end_node, set())

            graph[start_node].add(end_node)
            graph[end_node].add(start_node)

    return graph, segment_to_nodes


print("\nStarting graph..")
# Example usage:
graph, segment_to_nodes = build_nhd_river_graph(nhd)
print(f"Nodes in graph: {len(graph)}")
print(f"Segments mapped: {len(segment_to_nodes)}")
pprint.pp(graph)
