import geopandas as gpd
from GisTools import *
import time
from functools import wraps


"""
EELS takes large statewide datasets that need cleaning and refined for easier and quicker use down the pipeline
This module reads and clips/standardizes each layer as needed.
contact sean perks for help/questions seanperks@proton.me


1. Download and unzip the National Wetland Inventory GeoDatabase to the fix_me folder: 
https://www.fws.gov/program/national-wetlands-inventory/download-state-wetlands-data
    
    a. Use build_state_national_wetland_inventory() function to filter the nwi to target wetland types then save it to a shapefile
    b. Optionally clip to county to make it more manageable.
    
2. Download and unzip the 3dhp flowline geodatabase to the fix_me folder:
https://www.sciencebase.gov/catalog/item/69743a66d4be0260181a1222
    
    a. This is too large to load to memory to use arcpro to PAIRWISE clip to the STATE of interest and save it to the 
    fix_me folder
    b. Optionally use the fix_me function to clip it to a county for testing or batch processing.
    
    
"""
# Easement Eligibility and Landowner Search
##  EELS ##

###########------------- EDIT PATHS ----------------##################
# FILEPATHS AND NAMES OF STUFF!! FIX AS NEEDED
CRS = "EPSG:9674"

# National wetland Inventory
NWI_FILEPATH_GDB = r"gis/WA_geodatabase_wetlands.gdb"
NWI_LAYER = "WA_Wetlands"
NWI_TARGET_WETLANDS = ['Lake' 'Freshwater Pond', 'Freshwater Emergent Wetland',
                             'Freshwater Forested/Shrub Wetland',
                             'Other',
                             'Freshwater Emergent Wetlands'
                       ]

CLIPPED_NWI_SHP = r"gis/NWI_WA_Target_Wetlands.shp"


# 3DHP Flowlines
NHD_CONUS_GDB = r"gis/3dhp_all_CONUS_20260112_GDB.gdb"
NHD_FLOWLINE_LAYER = 'hydro_3dhp_all_flowline'
CLIPPED_3DHP_FLOWLINE_SHP = r"gis/WA_3dhp_Flowline.shp"


## State and Counties
STATE = gpd.read_file(r"gis/WA_geodatabase_wetlands.gdb", layer='Washington')

COUNTIES_SHP = r"gis/WA_County_Boundaries.shp"
COUNTY_COLUMN = "JURISDIC_2"
COUNTY = "Grays Harbor"

### IMPORTANT ### These are the clipped layers needed for this analysis
# Must be shapefiles ready for analysis
BUILD_LIST = [CLIPPED_NWI_SHP, CLIPPED_3DHP_FLOWLINE_SHP]

###########------------- END EDIT PATHS ----------------##################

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

# NWI layer for WA downloaded from: https://www.fws.gov/program/national-wetlands-inventory/download-state-wetlands-data
@timer
def build_state_national_wetland_inventory(file=NWI_FILEPATH_GDB, layer=NWI_LAYER, nwi_wetland_types_to_keep=NWI_TARGET_WETLANDS):
    """Load the NWI layer, filter to the target wetland type list: NWI_TARGET_WETLANDS,
    then save to a shapefile
    """
    nwi = gpd.read_file(file, layer=layer)
    # filter NWI to include only wetland types of interest
    # WETLAND_TYPE is the column (attribute) name that contains the wetland type labels for NWI data
    # @fixme fail point potential hard coding the attribute name "WETLAND TYPE"
    nwi = nwi[nwi["WETLAND_TYPE"].isin(nwi_wetland_types_to_keep)]
    nwi = nwi.to_crs(CRS)
    # save results for future use
    GisTools.write_shapefile_from_gdf(nwi, file_path=CLIPPED_NWI_SHP)

    return nwi


# @fixme Do not use this function! the 3dhp data is too large for memory and may crash the computer. Clip PAIRWISE in arcpro then load that
@timer
def build_nhd(file_path=NHD_CONUS_GDB, layer=NHD_FLOWLINE_LAYER):
    # this is too large to complete on memory so just clip to a state level shp in arcpro then load that.
    # NHD most current version is the 3DHP: https://www.sciencebase.gov/catalog/item/69743a66d4be0260181a1222
    # Clip nhd to state of interest
    nhd = gpd.read_file(
        file_path,
        layer=layer,
    )
    nhd = nhd.to_crs(CRS)
    nhd.to_file(r"gis/NHD_WA_FLOWLINES.shp")
    return nhd


@timer
def read_shp_to_gdf(shp_path):
    """read the smaller clipped files and update crs"""
    shp = gpd.read_file(shp_path)
    shp = shp.to_crs(CRS)
    return shp

@timer
def build_test_data(build_list, clip_gdf, out_dir, out_extension=""):
    """Build list must be shapefiles"""
    gdf_list = []
    for f in build_list:
        filename = os.path.basename(f).replace(".shp", f"_{out_extension}.shp")
        gdf = gpd.read_file(f)
        gdf = gdf.to_crs(CRS)
        clip_gdf = clip_gdf.to_crs(CRS)
        gdf = gdf.clip(clip_gdf)
        filepath = os.path.join(out_dir, filename)
        GisTools.write_shapefile_from_gdf(gdf, filepath)
        gdf_list.append(gdf)
    return gdf_list

if __name__ == "__main__":
    # washington polygon bloated to include waterways (puget sound)
    #state = STATE.to_crs(CRS)
    #county = gpd.read_file(COUNTIES_SHP)
    #county = county[county[COUNTY_COLUMN]==COUNTY]

    #gdf_list = build_test_data(BUILD_LIST, county, r"gis/testing")
    nwi = read_shp_to_gdf("gis/testing/NWI_WA_Target_Wetlands_.shp")
    nhd = read_shp_to_gdf("gis/testing/WA_3dhp_Flowline_.shp")
    GisTools.plot_gdf([nhd, nwi])


"""
Land and Landowner Eligibility Policy Document
    1. Any riparian corridor between two protected wetlands. 
    Needs:
        - Map and consolidate protected areas
        - NWI map wetlands on protected lands (usfws) (exclude marine or esturine) 
            Lac and pal from NWI
            Rivers from National Hydrology Dataset. 
            # owners between TWO wetlands that are connected by rivers. 
            max 3 OWNERS between two protected wetlands. 
            2 acre wetland minimum


    2.  field that 
        1. has not been farmed for 5+ years, 
        2. contains any wetland (protected or not) 
        basically an increasingly wet farm
        usa annual nlcd-landcover!
            - Cultivated crops
            - pasture/hay
            -grassland/herbaceous
            -sedge/herbaceous

            - open water
            - emergant/herbaceous wetland
            - woody wetland

    3. 


"""