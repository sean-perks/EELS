import geopandas as gpd
from shapely.geometry import Point
import pprint

nwi_path = r"C:\Users\sperks\.vscode\projects\EELS\gis\testing\NWI_WA_Target_Wetlands_.shp"
nhd_path = r"C:\Users\sperks\.vscode\projects\EELS\gis\testing\WA_3dhp_Flowline_.shp"

print("Loading data...")
nwi = gpd.read_file(nwi_path)
nhd = gpd.read_file(nhd_path)

