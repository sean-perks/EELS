import geopandas as gpd

# learning module for network analysis

nhd_path = r"gis\testing\Test_Area_1.shp"

nhd = gpd.read_file(nhd_path)
print(nhd.columns)

# iterate through each river segment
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
    # for loop really only if it ws a multipart. should be a list len 1 of a LINESTRING
    for part in parts:
        print(part)
    print()
    print()
    #print(list(geom.coords))
    
    