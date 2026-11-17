import geopandas as gpd
from shapely.geometry import Point, LineString
import matplotlib.pyplot as plt
from GisTools import *


#  1. Inputs
NHD_PATH = r"gis\testing\Test_Area_1.shp"
NWI_PATH = r"gis\testing\NWI_test_area.shp"
CRS = "EPSG:9674"
SNAP_DISTANCE = 1e-6



# 2. Graph helpers
def snap_point(xy, snap_distance=SNAP_DISTANCE):
    """
    Convert a real x/y coordinate into a stable graph node key.

    The goal is to collapse near-identical endpoints together so a single
    channel junction does not get split into tiny floating-point differences.
    """
    xy = tuple(xy)
    if len(xy) < 2:
        raise ValueError(f"Need at least x,y: {xy}")

    x, y = xy[:2]
    return (round(x / snap_distance), round(y / snap_distance))


def build_river_graph(river_gdf):
    """
    Build an undirected graph from the river network.

    graph[node] = set(neighbor_nodes)
    node_to_exact_xy[node] = (x, y)
    edge_geom_lookup[(min_node, max_node)] = original_line_geometry

    The graph stores connectivity only. We keep exact spatial coordinates
    separately so we can later convert a node path back into a plottable line.
    """
    graph = {}
    # nodes as key, value is node original coords
    node_to_exact_xy = {}
    # edge geom is start/end points of each seg s the key, nd the full lineString as value.
    edge_geom_lookup = {}

    for index, row in river_gdf.iterrows():
        geom = row.geometry
        if geom is None or geom.is_empty:
            continue

        # Some features may be MultiLineString. Treat each part separately.
        if geom.geom_type == "MultiLineString":
            parts = list(geom.geoms)
        else:
            parts = [geom]

        for part in parts:
            coords = list(part.coords)
            if len(coords) < 2:
                continue

            start_xy = tuple(coords[0][:2])
            end_xy = tuple(coords[-1][:2])

            start_node = snap_point(start_xy)
            end_node = snap_point(end_xy)

            # Store the exact original coordinate for each node.
            node_to_exact_xy.setdefault(start_node, start_xy)
            node_to_exact_xy.setdefault(end_node, end_xy)

            graph.setdefault(start_node, set())
            graph.setdefault(end_node, set())
            graph[start_node].add(end_node)
            graph[end_node].add(start_node)

            edge_key = tuple(sorted((start_node, end_node)))
            edge_geom_lookup[edge_key] = part

    return graph, node_to_exact_xy, edge_geom_lookup


def node_to_point(node, node_to_exact_xy):
    """Return the exact original point for a graph node."""
    return Point(node_to_exact_xy[node])


# -----------------------------------------------------------------------------
# 3) Wetland tagging
# -----------------------------------------------------------------------------
def get_wetland_touching_nodes(graph, node_to_exact_xy, wetland_gdf):
    """
    Any node whose exact coordinate falls inside or on a wetland polygon is a
    wetland-touching node.

    This is the key to turning the graph into wetland-to-wetland paths.
    """
    wetland_nodes = set()

    for node, xy in node_to_exact_xy.items():
        point = Point(xy)
        for _, wetland_row in wetland_gdf.iterrows():
            poly = wetland_row.geometry
            if poly is None or poly.is_empty:
                continue

            # Use intersects so boundary hits are included.
            if poly.intersects(point):
                wetland_nodes.add(node)
                break

    return wetland_nodes


# -----------------------------------------------------------------------------
# 4) Path enumeration
# -----------------------------------------------------------------------------
def find_all_simple_wetland_paths(graph, wetland_nodes):
    """
    Return all simple paths between wetland nodes.

    A path is a node sequence like:
        [wetland_node_A, river_node_1, river_node_2, wetland_node_B]

    Important:
    - This is not connected components.
    - This is not just one big network.
    - This is every route from one wetland-touching node to another.
    - We do not revisit nodes within a single path.
    """
    all_paths = []
    wetland_list = sorted(wetland_nodes)

    for start in wetland_list:
        stack = [(start, [start], {start})]

        while stack:
            current, path, visited = stack.pop()

            for neighbor in sorted(graph.get(current, set())):
                if neighbor in visited:
                    continue

                new_path = path + [neighbor]

                # If this neighbor is a wetland node, record the path.
                if neighbor in wetland_nodes and neighbor != start:
                    all_paths.append(new_path)

                # Continue walking only if we have not reached a wetland node yet.
                # This keeps the search focused on simple routes between wetlands.
                if neighbor not in wetland_nodes:
                    stack.append((neighbor, new_path, visited | {neighbor}))

    # Optional cleanup: remove exact duplicate paths created by different search orders.
    # Also canonicalize reversed paths so [A, B, C] and [C, B, A] are treated as one.
    unique = []
    seen = set()
    for p in all_paths:
        route = tuple(p)
        reverse_route = tuple(reversed(route))
        key = min(route, reverse_route)
        if key not in seen:
            seen.add(key)
            unique.append(p)

    return unique


def path_to_linestring(path, node_to_exact_xy, edge_geom_lookup):
    """Convert a node path into the actual river geometry along the path."""
    coords = []

    for i in range(len(path) - 1):
        a = path[i]
        b = path[i + 1]
        edge_key = tuple(sorted((a, b)))
        seg = edge_geom_lookup.get(edge_key)

        if seg is None:
            # This should be rare if the path is valid and the graph was built from
            # the same segment layer. Do not draw a straight line here; instead,
            # fall back to the exact node coordinates so the failure is visible.
            coords.extend([node_to_exact_xy[a], node_to_exact_xy[b]])
            continue

        seg_coords = list(seg.coords)
        if not coords:
            coords.extend(seg_coords)
        else:
            # Avoid repeating the shared join point at the end of the prior segment.
            coords.extend(seg_coords[1:])

    if len(coords) < 2:
        return None

    return LineString(coords)


# -----------------------------------------------------------------------------
# 5) Optional GIS preprocessing: remove wetland-overlapping river pieces
# -----------------------------------------------------------------------------
def remove_wetland_overlap(river_gdf, wetland_gdf):
    """
    This step is a spatial preprocessing choice.

    If you want to keep only the river pieces that are outside wetlands, use
    overlay(..., how='difference').

    If you want the river pieces that are inside wetlands, use
    overlay(..., how='intersection').

    For a wetland-to-wetland path problem, the safer move is usually to:
    1) split river at wetland boundaries
    2) build graph from the split river
    3) then find wetland paths from the graph
    """
    river_outside_wetlands = gpd.overlay(
        river_gdf,
        wetland_gdf,
        how="difference"
    )

    return river_outside_wetlands


# -----------------------------------------------------------------------------
# 6) Example workflow
# -----------------------------------------------------------------------------
if __name__ == "__main__":
    print("Loading NWI and NHD")
    nwi = gpd.read_file(NWI_PATH).to_crs(CRS)
    nhd = gpd.read_file(NHD_PATH).to_crs(CRS)

    # Step A: optionally remove wetland-overlapping river geometry.
    # For the graph-based path workflow, this is often useful before graphing.
    nhd_trimmed = remove_wetland_overlap(nhd, nwi)
    nhd_trimmed = nhd_trimmed[nhd_trimmed.geometry.length > 1e-6]
    nhd_trimmed = nhd_trimmed[~nhd_trimmed.geometry.is_empty]

    print(f"River features after wetland cleanup: {len(nhd_trimmed)}")

    # Step B: build the graph
    graph, node_to_exact_xy, edge_geom_lookup = build_river_graph(nhd_trimmed)
    print(f"Graph nodes: {len(graph)}")
    print(f"Graph edges: {sum(len(v) for v in graph.values()) // 2}")

    # Step C: tag nodes that touch a wetland
    wetland_nodes = get_wetland_touching_nodes(graph, node_to_exact_xy, nwi)
    print(f"Wetland-touching nodes: {len(wetland_nodes)}")

    # Step D: enumerate all simple wetland-to-wetland paths
    all_paths = find_all_simple_wetland_paths(graph, wetland_nodes)
    print(f"Wetland-to-wetland paths found: {len(all_paths)}")

    # Revert the over-filtering. The graph should include valid wetland-to-wetland
    # connections, including direct links and multi-segment chains.
    # If a path has only a single wetland-to-wetland edge, that is still a valid
    # connection in the network; we keep the actual river geometry reconstruction
    # logic and let downstream filtering decide whether to show it.
    valid_paths = all_paths
    print(f"Valid wetland paths retained: {len(valid_paths)}")

    # Step E: convert each path to a LineString using the actual river segments.
    river_paths = []
    for path in valid_paths[:10]:
        coords = []
        valid = True

        for a, b in zip(path, path[1:]):
            edge_key = tuple(sorted((a, b)))
            seg = edge_geom_lookup.get(edge_key)

            if seg is None:
                valid = False
                break

            seg_coords = list(seg.coords)
            if not coords:
                coords.extend(seg_coords)
            else:
                coords.extend(seg_coords[1:])

        if valid and len(coords) >= 2:
            river_paths.append(LineString(coords))

    # Just as a sanity check, print the first few paths
    for i, p in enumerate(valid_paths[:5]):
        print(f"Path {i}: {p}")

    # Optional plotting
    fig, ax = plt.subplots()
    nhd_trimmed.plot(ax=ax, color='blue', linewidth=1)
    nwi.plot(ax=ax, color='green', alpha=0.3)
    for path in river_paths:
        x, y = path.xy
        ax.plot(x, y, color='red', linewidth=2)
    plt.show()

    # If you want a GeoDataFrame of the river-only paths, this is the correct one:
    path_gdf = gpd.GeoDataFrame(geometry=river_paths, crs=CRS)
    GisTools.write_shapefile_from_gdf(path_gdf)
    GisTools.plot_gdf([nhd_trimmed, path_gdf])

