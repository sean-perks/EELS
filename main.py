import geopandas as gpd
from shapely.geometry import Point


nwi_path = r"C:\Users\sperks\.vscode\projects\EELS\gis\testing\NWI_WA_Target_Wetlands_.shp"
nhd_path = r"C:\Users\sperks\.vscode\projects\EELS\gis\testing\WA_3dhp_Flowline_.shp"

nwi = gpd.read_file(nwi_path)
nhd = gpd.read_file(nhd_path)


def build_river_network(nhd_gdf, tolerance=0.000001):
    """Build a graph of river segments where each segment is an edge between its two endpoints.

    This is the key to allowing a whole river chain to be treated as a single connected feature.
    If segment 1 touches segment 2 at a shared endpoint, and segment 2 touches segment 3, then
    the graph recognizes that all 3 segments are part of the same connected component.

    Parameters
    ----------
    nhd_gdf : geopandas.GeoDataFrame
        A line GeoDataFrame representing NHD river segments.
    tolerance : float
        The snapping distance used to merge nearby endpoints into a single graph node.
        This is important because line endpoints rarely are identical down to the last floating-point
        decimal, especially when a dataset was split or reprojected. A small tolerance is used to
        treat near-identical endpoints as the same network junction.

    Returns
    -------
    graph : dict
        A dictionary adjacency list. For example, graph[node_id] = {neighbor_node_id, ...}
        This represents the network of connected river segments.
    segment_to_nodes : dict
        A mapping from segment index to the two graph node IDs used by that segment.
        Example: {15: ('node_1', 'node_2')}
    """
    # 1) Drop null or empty geometries so we don't try to build a graph from broken features.
    nhd_gdf = nhd_gdf[nhd_gdf.geometry.notnull() & ~nhd_gdf.geometry.is_empty].copy()

    # 2) Create an empty adjacency dictionary. In graph terminology this is the data structure
    #    that stores each node and the other nodes it is connected to.
    graph = {}

    # 3) A mapping of segment ID -> [start_node, end_node].
    #    We will use this later to know which segments belong to which network component.
    segment_to_nodes = {}

    # 4) Iterate through each river segment.
    for segment_id, river in nhd_gdf.iterrows():
        geom = river.geometry
        if geom is None or geom.is_empty:
            continue

        # 5) Read the first and last coordinate of the line. These are the ends of the segment.
        coords = list(geom.coords)
        start_xy = coords[0]
        end_xy = coords[-1]

        # 6) Snap each coordinate into a "node key" so that nearby endpoints are treated as the same node.
        #    We do not want small floating-point differences to create artificial graph breaks.
        def snap_point(xy):
            x, y = xy
            return (round(x / tolerance), round(y / tolerance))

        start_node = snap_point(start_xy)
        end_node = snap_point(end_xy)

        # 7) Record which nodes belong to this segment.
        segment_to_nodes[segment_id] = (start_node, end_node)

        # 8) Add both endpoints to the graph as nodes. If they already exist, we do nothing.
        graph.setdefault(start_node, set())
        graph.setdefault(end_node, set())

        # 9) Connect the start and end nodes with an edge. This is a graph representation of the river segment.
        #    In an undirected graph, we connect both directions.
        graph[start_node].add(end_node)
        graph[end_node].add(start_node)

    return graph, segment_to_nodes


def connected_components_from_graph(graph):
    """Return connected components of the graph as lists of nodes.

    A connected component is a set of graph nodes that are all linked by some path.
    In river terms, if a line touches another line at a shared endpoint, they are in the same component.
    """
    visited = set()
    components = []

    for node in graph:
        if node in visited:
            continue

        # Depth-first search (DFS) to walk every node reachable from this starting node.
        stack = [node]
        component = []

        while stack:
            current = stack.pop()
            if current in visited:
                continue
            visited.add(current)
            component.append(current)

            for neighbor in graph.get(current, set()):
                if neighbor not in visited:
                    stack.append(neighbor)

        components.append(component)

    return components


def get_wetland_ids_touching_line_endpoints(nwi_gdf, nhd_gdf, tolerance=0.000001):
    """Map each river segment to the wetland polygons it touches at either endpoint.

    This is the part that turns a geometrical river network into a hydrologic relationship:
    a river segment is considered 'connected to a wetland' if either its start point or end point
    intersects a buffered wetland polygon. The tiny buffer makes the test tolerant of very slight
    gaps or digitization noise.
    """
    # Buffer wetlands by a small distance so a line ending almost on a wetland still counts.
    buffered_wetlands = nwi_gdf.geometry.buffer(tolerance)

    # Create a lookup for each segment ID: which wetland IDs touch its ends.
    segment_to_wetlands = {}

    for segment_id, river in nhd_gdf.iterrows():
        geom = river.geometry
        if geom is None or geom.is_empty:
            continue

        coords = list(geom.coords)
        start = Point(coords[0])
        end = Point(coords[-1])

        touching = set()

        # 1) See which wetlands intersect the start point (or tiny buffer around it).
        start_matches = nwi_gdf[buffered_wetlands.intersects(start)].index.tolist()
        end_matches = nwi_gdf[buffered_wetlands.intersects(end)].index.tolist()

        touching.update(start_matches)
        touching.update(end_matches)
        segment_to_wetlands[segment_id] = touching

    return segment_to_wetlands


def wetland_connected_river_components(nwi_gdf, nhd_gdf, endpoint_tolerance=0.5):
    """Return all river segments that belong to a connected component connecting two distinct wetlands.

    This is the function that implements the logic for the chain:
        wetland A -> segment 1 -> segment 2 -> segment 3 -> wetland B

    The procedure is:
    1) Build a graph where each river line segment is represented as an edge between its endpoints.
    2) Find connected components of that graph.
    3) For each component, identify which wetland polygons touch any segment endpoint in that component.
    4) Keep only components that touch at least two distinct wetlands.
    5) Return the river segments that belong to those components.

    Parameters
    ----------
    nwi_gdf : geopandas.GeoDataFrame
        Wetland polygons.
    nhd_gdf : geopandas.GeoDataFrame
        River line segments.
    endpoint_tolerance : float
        Distance in the same units as the data used to decide if a river endpoint is 'close enough'
        to a wetland polygon to count as touching. A value around 0.5 is often a useful starting point
        for projected GIS data in meters/feet depending on the CRS.

    Returns
    -------
    connected_rivers : geopandas.GeoDataFrame
        All river segments belonging to components that connect two wetlands.
    """
    # 1) Sanity check: if either layer is empty, return empty output.
    if nwi_gdf.empty or nhd_gdf.empty:
        return gpd.GeoDataFrame(columns=nhd_gdf.columns, geometry="geometry", crs=nhd_gdf.crs)

    # 2) Reproject wetlands to the river CRS so geometry comparisons are valid.
    nwi_gdf = nwi_gdf.to_crs(nhd_gdf.crs)

    # 3) Build the graph of connected river segments.
    graph, segment_to_nodes = build_river_network(nhd_gdf, tolerance=endpoint_tolerance)

    # 4) Find each connected component of the river network.
    components = connected_components_from_graph(graph)

    # 5) For each component, determine which wetland IDs intersect any segment endpoint in that component.
    components_to_keep = []

    for component_nodes in components:
        # Convert the nodes back to segment IDs. Each segment is represented by its two endpoint nodes.
        # A segment belongs to this component if its start or end node is in the component.
        segments_in_component = []

        for segment_id, (start_node, end_node) in segment_to_nodes.items():
            if start_node in component_nodes or end_node in component_nodes:
                segments_in_component.append(segment_id)

        if not segments_in_component:
            continue

        # 6) Build a set of all wetland IDs that intersect any endpoint of any segment in this component.
        component_wetlands = set()

        for segment_id in segments_in_component:
            segment = nhd_gdf.loc[segment_id]
            geom = segment.geometry
            if geom is None or geom.is_empty:
                continue

            coords = list(geom.coords)
            start = Point(coords[0])
            end = Point(coords[-1])

            # Use a small buffer to allow minor gaps at the wetland boundary.
            wetland_buffer = nwi_gdf.geometry.buffer(endpoint_tolerance)
            start_matches = nwi_gdf[wetland_buffer.intersects(start)].index.tolist()
            end_matches = nwi_gdf[wetland_buffer.intersects(end)].index.tolist()

            component_wetlands.update(start_matches)
            component_wetlands.update(end_matches)

        # 7) A valid component must connect at least two distinct wetlands.
        #    This is what allows a chain like A -> 1 -> 2 -> 3 -> B to survive.
        if len(component_wetlands) >= 2:
            components_to_keep.extend(segments_in_component)

    # 8) Deduplicate segments in case a segment was counted in multiple components.
    #    In a properly built graph, each segment belongs to exactly one component, but we keep this safe.
    keep_ids = list(dict.fromkeys(components_to_keep))

    # 9) Return only those river segments.
    connected_rivers = nhd_gdf.loc[keep_ids].copy()
    return connected_rivers


# -----------------------------------------------------------------------------
# Example usage
# -----------------------------------------------------------------------------
# This is a graph-style network extraction: network A -> segment 1 -> segment 2 -> segment 3 -> network B
# The function above keeps the entire chain, not just individual terminal segments.
#
# connected = wetland_connected_river_components(
#     nwi_gdf=nwi,
#     nhd_gdf=nhd,
#     endpoint_tolerance=0.5,
# )
# print(f"Kept {len(connected)} connected river segments")
# connected.to_file(r"C:\Users\sperks\.vscode\projects\EELS\gis\testing\NHD_wetland_connected_network.shp")

