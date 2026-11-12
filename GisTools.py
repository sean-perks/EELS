from ColorTools import *
import matplotlib.pyplot as plt
import matplotlib.animation as animation

from input_validation import *
import geopandas as gpd
from shapely.geometry import Point, LineString
import numpy as np

class GisTools:

    @staticmethod
    def many_x_y_to_gdf(list_xy, crs):
        points= []
        for t in list_xy:
            point = Point(t[0], t[1])
            points.append(point)
        gdf = gpd.GeoDataFrame(
            geometry=points,
            crs=crs
        )
        return gdf
    
    @staticmethod
    def x_y_to_gdf(x, y, crs):
        point = Point(x, y)
        gdf = gpd.GeoDataFrame(
            geometry=[point],
            crs=crs
        )
        return gdf

    @staticmethod
    def fast_read_gdb(file_path, layer):
        gdf = gpd.read_file(file_path, layer=layer, engine='pyogrio', use_arrow=True)
        return gdf

    @staticmethod
    def write_shapefile_from_gdf(gdf, file_path=None):
        if file_path is None:
            file_path = ask_open_file_or_folder(file=False)
            file_name = input_string("\nEnter filename (NO FILE EXTENSION NEEDED): ")
            if not file_name.endswith(".shp"):
                file_name += ".shp"
            file_path = os.path.join(file_path, file_name)
        gdf.to_file(file_path, driver='ESRI Shapefile')

    @staticmethod
    def plot_gdf(gdfs, title="GeoDataFrame Plot", colors=None, figsize=(10, 10), alpha=0.5, basemap=None):
        """
        plot a single, or multiple geopandas geodataframes

        Parameters:
        gdfs (list): a list of geodataframes to plot
        title (str): Title of the plot.
        figsize (tuple): Size of the figure (width, height).
        colors (tuple): Color of the geometries as touple. will not throw an error if not the same length as gdfs
        but you will really want it to be the same length of the list of gdf's
        alpha (float): Transparency level of the geometries (0 to 1).
        """
        # Create a plot
        fig, ax = plt.subplots(figsize=figsize)
        c = 0
        bm_count = 0
        if basemap is not None:
            basemaps = []
            if isinstance(basemap, list):
                for p in basemap:
                    bm = gpd.read_file(p)
                    bm = bm.to_crs(gdfs[0].crs)
                    basemaps.append(bm)
                    bm_count += 1
            else:
                bm = gpd.read_file(basemap)
                bm = bm.to_crs(gdfs[0].crs)
                basemaps.append(bm)
                bm_count += 1
            gdfs = basemaps + gdfs

        if colors is None:
            colors = ColorTools.get_random_color_list(len(gdfs) + bm_count)

        for gdf in gdfs:
            if gdf is not None:
                # Plot the GeoDataFrame
                c += 1
        if c > 0:
            # Set title and labels
            ax.set_title(title)
            ax.set_xlabel("Longitude")
            ax.set_ylabel("Latitude")

            # Show the plot
            plt.show()
        else:
            print("nothing to plot")

    @staticmethod
    def animate_list_of_geoms(data_list, interval=100, color=None, accumulate=True):
            fig, ax = plt.subplots()
    
            if not isinstance(data_list[0], list):
                data_list = [data_list]
    
            artists = []
            accumulated = []
    
            has_color = True
            if not color:
                colors = ColorTools.get_random_color_list(sum([len(d) for d in data_list]))
                has_color
    
            for data in data_list:
                for i, geom in enumerate(data):
                
                    # draw the line
                    if has_color is False:
                        color = colors[i]
                    # POINT
                    if isinstance(geom, Point):
                        p, = ax.plot(
                            [geom.x], [geom.y],
                            linestyle='None',
                            marker='o',
                            color=color,
                            markersize=4
                        )
    
                        if accumulate:
                            accumulated.append(p)
                            artists.append(list(accumulated))
                        else:
                            artists.append([p])
                # LINESTRING
                    elif isinstance(geom, LineString):
                        x, y = geom.xy
                        line, = ax.plot(x, y, color=color, linewidth=2)
    
                        if accumulate:
                            accumulated.append(line)
                            artists.append(list(accumulated))
                        else:
                            artists.append([line])
    
    
    
            ani = animation.ArtistAnimation(fig=fig, artists=artists, interval=interval)
            plt.show()

if __name__ == "__main__":

   pass