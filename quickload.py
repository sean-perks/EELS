import geopandas as gpd
import time
from functools import wraps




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

file = r"WA_3dhp_Flowline.shp"

@timer
def quick_shp_to_gdf(file):
    gdf = gpd.read_file(
        file,
        engine="pyogrio",
    )
    return gdf

@timer
def quick_gdf_shp_bbox_and_col_filter(file, xmin, ymin, xmax, ymax, columns):
    gdf = gpd.read_file(
        file,
        engine="pyogrio",
        columns=columns,
        bbox=(xmin, ymin, xmax, ymax),
    )
    return gdf

@timer
def quick_gdb_to_gdf(gdb_path):
    gdf = gpd.read_file(
    gdb_path,
    layer="LayerName",
    engine="pyogrio",
    )
    return gdf