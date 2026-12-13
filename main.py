import geopandas as gpd
from shapely.geometry import Point, LineString
import matplotlib.pyplot as plt
from GisTools import *
from functools import wraps
import time
import pprint

"""
IN PROGRESS - need to finish

"""


#  inputs
NHD_PATH = r"gis\testing\Test_Area_1.shp"
NWI_PATH = r"gis\testing\NWI_test_area.shp"
CRS = "EPSG:9674"
SNAP_DISTANCE = 1e-6

def timer(func):
    """Used for testing to time function run times"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = func(*args, **kwargs)
        elapsed = time.perf_counter() - start
        print(f"{func.__name__} took {elapsed:.4f} seconds")
        return result
    return wrapper

# graph/GIS helpers
def snap_point(xy, snap_distance=SNAP_DISTANCE):
    """
    convert a real x/y coordinate into a stable graph node key

    goal is to collapse near identical endpoints together so a single channel junction does not get split 
    into tiny floating-point differences
    """
    xy = tuple(xy)
    if len(xy) < 2:
        raise ValueError(f"Need at least x,y: {xy}")

    x, y = xy[:2]
    return (round(x / snap_distance), round(y / snap_distance))


def build_river_graph(river_gdf):
    """
    builds an undirected graph from the river network

    graph[node] = set(neighbor_nodes)
    node_to_exact_xy[node] = (x, y)
    edge_geom_lookup[(min_node, max_node)] = original_line_geometry

<<<<<<< Updated upstream
    The graph stores connectivity only. keep exact spatial coordinates
    separately to later convert a node path back into a line
=======
    The graph stores connectivity only. exact spatial coordinate stored separately so we can later convert a node path back into a plottable line.
>>>>>>> Stashed changes
    """
    graph = {}
    # nodes as key, value is node original coords
    node_to_exact_xy = {}
    # edge geom is start/end points of each seg s the key, nd the full lineString as value.
    edge_geom_lookup = {}

    edge_id = 0


    for index, row in river_gdf.iterrows():
        geom = row.geometry
        if geom is None or geom.is_empty:
            continue

<<<<<<< Updated upstream
        # ome features may be MultiLineString. Treat each part separately.
=======
        #ome features may be MultiLineString - treat each part separately
>>>>>>> Stashed changes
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

def graph_nodes_to_gdf(nodes, node_to_exact_xy, crs=CRS):
    geoms = [node_to_point(node, node_to_exact_xy) for node in nodes]
    gdf = gpd.GeoDataFrame(
            geometry=geoms,
            crs=crs
        )
    return gdf

def remove_wetland_overlap(river_gdf, wetland_gdf):
    river_outside_wetlands = gpd.overlay(
        river_gdf,
        wetland_gdf,
        how="difference"
    )

    return river_outside_wetlands


# wetland tagging
@timer
def get_wetland_touching_nodes(graph, node_to_exact_xy, wetland_gdf):
    node_points = gpd.GeoDataFrame(
        {
            "node": list(node_to_exact_xy.keys()),
            "geometry": [Point(xy) for xy in node_to_exact_xy.values()]
        },
        crs=wetland_gdf.crs
    )

    hits = gpd.sjoin(
        node_points,
        wetland_gdf[["geometry"]],
        how="inner",
        predicate="intersects"
    )

    return set(hits["node"])

# @fixme this function is NOT correct. I am still working out the logic. Once it is complete, it will return
# all rivers that touch two protected wetlands. Then I will intersect them on the parcel data
# and any line that intersects 6 or less parcels will be returned fo potential easements.
# path enumeration
def find_all_simple_wetland_paths(graph, wetland_nodes):
    """
    Return all simple paths between wetland nodes.

    A path is a node sequence like:
        [wetland_node_A, river_node_1, river_node_2, wetland_node_B]

    - This is every route from one wetland-touching node to another.
    - do not revisit nodes within a single path.
    """
    all_paths = []
    dead_ends = []
    wetland_list = sorted(wetland_nodes)

    for start in wetland_list:
        stack = [(None, start, [start], {start})]
        while stack:
            prev, current, path, visited = stack.pop()

            for neighbor in sorted(graph.get(current, set())):
                if neighbor in visited:
                    continue
                if prev and neighbor not in graph.get(prev, set()):
                    continue
                if len(graph.get(neighbor, set())) <= 1 and neighbor not in wetland_nodes:
                    print(graph.get(neighbor, set()))
                    continue

                new_path = path + [neighbor]

                # If this neighbor is a wetland node, record the path.
                if neighbor in wetland_nodes and neighbor != start:
                    all_paths.append(new_path)

                # Continue walking only if we have not reached a wetland node yet.
                if neighbor not in wetland_nodes:
                    stack.append((current, neighbor, new_path, visited | {neighbor}))

    # cleanup to remove exact duplicate paths created by different search orders.
    # fix reversed paths so [A, B, C] and [C, B, A] are treated as one.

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


        seg_coords = list(seg.coords)
        if not coords:
            coords.extend(seg_coords)
        else:
            # Avoid repeating the shared join point at the end of the prior segment.
            coords.extend(seg_coords[1:])

    if len(coords) < 2:
        return None

    return LineString(coords)




if __name__ == "__main__":

    print("Loading NWI and NHD")
    nwi = gpd.read_file(NWI_PATH).to_crs(CRS)
    nhd = gpd.read_file(NHD_PATH).to_crs(CRS)

    # Remove wetland-overlapping river geometry
    nhd_trimmed = remove_wetland_overlap(nhd, nwi)
    nhd_trimmed = nhd_trimmed[nhd_trimmed.geometry.length > 1e-6]
    nhd_trimmed = nhd_trimmed[~nhd_trimmed.geometry.is_empty]

    print("Building graph..")
    # Step B: build the graph
    graph, node_to_exact_xy, edge_geom_lookup = build_river_graph(nhd_trimmed)

    print(f"Graph nodes: {len(graph)}")
    print(f"Graph edges: {sum(len(v) for v in graph.values()) // 2}")

    # tag nodes that touch a wetland USING 3 Meter BUFFER
    wetland_nodes = get_wetland_touching_nodes(graph, node_to_exact_xy, GisTools.buffer_gdf(nwi, 1))

    # check touching wetland nodes
    GisTools.plot_gdf([nwi, nhd_trimmed, graph_nodes_to_gdf(wetland_nodes, node_to_exact_xy, crs=CRS)])


    # enumerate all simple wetland-to-wetland paths
    all_paths = find_all_simple_wetland_paths(graph, wetland_nodes)
    print(f"Wetland-to-wetland paths found: {len(all_paths)}")


    valid_paths = all_paths
    print(f"Valid wetland paths retained: {len(valid_paths)}")

    # convert each path to a LineString using the actual river segments.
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


    fig, ax = plt.subplots()
    nhd_trimmed.plot(ax=ax, color='blue', linewidth=1)
    nwi.plot(ax=ax, color='green', alpha=0.3)
    for path in river_paths:
        x, y = path.xy
        ax.plot(x, y, color='red', linewidth=2)
    plt.show()

    # gdf of the river-only paths, this is the correct one:
    path_gdf = gpd.GeoDataFrame(geometry=river_paths, crs=CRS)
    #GisTools.write_shapefile_from_gdf(path_gdf)
    GisTools.plot_gdf([nhd_trimmed, path_gdf])

