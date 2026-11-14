import geopandas as gpd
from shapely.geometry import Point, LineString
from GisTools import *
import pprint
import time


# learning module for network analysis


#constants
SNAP_DISTANCE = 1e-6
NHD_PATH = r"gis\testing\Test_Area_1.shp"
NWI_PATH = r"gis\testing\NWI_test_area.shp"
CRS = "EPSG:9674"


# will not return the exact original coordinate but VERY close (within the snap distance)
def node_to_coord(node_xy, snap_distance=SNAP_DISTANCE, fuzz=None):
    if not fuzz:
        fuzz = 0

    x = node_xy[0] * snap_distance + fuzz
    y = node_xy[1] * snap_distance + fuzz

    return (x, y)

     
# SNAP points together that are within eror distance apart. 
def snap_point(xy, snap_distance=SNAP_DISTANCE):
        # convert the coordinate tuple to a python tuple so we can safely index it.
        xy = tuple(xy)

        # We only need x and y. Some geometries may include a z value, such as
        # (x, y, z). We ignore z for graph connectivity, because the network is in 2D.
        if len(xy) < 2:
            raise ValueError(f"Point must have at least x,y: {xy}")
        # nTHIS line is what removes the 'z'
        x, y = xy[:2]

        # This makes coordinates into a stable integer-like key.
        # Example: (1000.123, 2000.456) with snap_distance=1e-6 becomes
        # (1000123000, 2000456000) approximately.
        # This is just a way to group near-identical coordinates together.
        return (round(x / snap_distance), round(y / snap_distance))


def build_graph(nhd):
    # for testing/network visualization
    gdfs = [nhd]

    # graph will store the connections of each verticie in the river network
    # the key is a point coordinate (node) and the values are a set of tuples that each key is directly connected to
    graph = {}
    # reverse lookup for each river segment and its start/end coordinates. 
    segment_to_nodes = {}

    for index, row in nhd.iterrows():
        # get geometry for each line. Geometry is a set of verticies (points) 
        # coordinate pairs thta make up the line
        geom = row.geometry
        # ignore empty geometries
        if geom is None or geom.is_empty:
            continue

        # parts are a line segment that may contain multiple verticies
        # if it is a multistring, parts contains two lines in one geom. This is NOT expected but 
        # is handled for just in case. Multistrings would be separated into two lines.  
        parts = []
        if geom.geom_type == 'MultiLineString':
            parts = list(geom.geoms)
        else:
            parts = [geom]
        # for loop really only needed if it ws a multistring. should be a list len = 1 of a LINESTRING
        for part in parts:
            coords = list(part.coords)

            start_xy = coords[0]
            end_xy = coords[-1]

            start_node = snap_point(start_xy)
            end_node = snap_point(end_xy)

            # add start end to the reverse lookup
            segment_to_nodes[row['id3dhp']] = (start_node, end_node)

            # setdefault only adds the key if it does not already exist.
            # If it already exists, we leave it alone.
            graph.setdefault(start_node, set())
            graph.setdefault(end_node, set())

            # Add the connection between the two endpoints.
            # This is the essence of the graph.
            # If one endpoint connects to the other, then the river segment is an edge.
            graph[start_node].add(end_node)
            graph[end_node].add(start_node)

            gdfs.append(GisTools.x_y_to_gdf(start_xy[0], start_xy[1], nhd.crs))
            gdfs.append(GisTools.x_y_to_gdf(end_xy[0], end_xy[1], nhd.crs))
    return graph, segment_to_nodes, gdfs

def return_node_geoms(graph, fuzz=None):
    gdfs= []
    for k, v in graph.items():
        nets = []
        c = node_to_coord((k[0], k[1]))
        #print(c)
        nets.append(c)
        for xy in v:
            nets.append(node_to_coord((xy[0], xy[1]), fuzz=fuzz))
        gdfs.append(GisTools.many_x_y_to_gdf(nets, crs=CRS).geometry)
    node_data = []
    for p in gdfs:
        for n in p:
            node_data.append(n)

    return node_data

if __name__ == "__main__":



    nhd = gpd.read_file(NHD_PATH).to_crs(CRS)
    nwi = gpd.read_file(NWI_PATH).to_crs(CRS)


    nhd_dif = gpd.overlay(
        nhd,
        nwi,
        how="difference"
    )

    nhd_dif = nhd_dif[nhd_dif.geometry.length > 1e-6]
    nhd_dif = nhd_dif[~nhd_dif.geometry.is_empty]
    nhd_dif = nhd_dif[nhd_dif.geometry.length > 0]

    graph, segment_to_nodes, gdfs = build_graph(nhd_dif)


    nhd_data = [geom for geom in nhd_dif.geometry]
    node_data = return_node_geoms(graph)
    node_gdf = gpd.GeoDataFrame(geometry=node_data, crs=CRS)


    gdf1 = gpd.read_file(r"C:\Users\sperks\Documents\ArcGIS\Projects\EELS\test_diff_clip.shp")
    gdf2 = gpd.read_file(r"C:\Users\sperks\Documents\ArcGIS\Projects\EELS\test_node_points.shp")

    GisTools.plot_gdf([gdf1, gdf2])
    GisTools.plot_gdf([nhd_dif, node_gdf])

    

    #pprint.pp(graph)



    
 