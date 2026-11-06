import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import random

class ColorTools:
    @staticmethod
    def get_all_colors():
        """Gets a list of all available colors in matplotlib.pyplot"""
        return list(mcolors.CSS4_COLORS)

    @staticmethod
    def filter_list(a_list, exclusion_tuple):
        """Filters out excluded elements from a list."""
        return [list_element for list_element in a_list if list_element not in exclusion_tuple]

    @staticmethod
    def get_random_cmap():
        cmap_list = plt.colormaps()
        random_number = random.randint(0, 165)
        random_cmap = cmap_list[random_number]
        print(random_cmap)
        return random_cmap

    @classmethod
    def get_random_color_list(cls, num, excluded_colors=("white", "snow")):
        """Randomly generateds a list of colors that is the length of the input int
        if the input int is larger than the available colors, then it starts to repeat."""
        all_colors = cls.get_all_colors()
        if excluded_colors is not None:
            all_colors = cls.filter_list(all_colors, excluded_colors)
        acl = len(all_colors)
        random.shuffle(all_colors)
        colors = []

        for n in range(num):
            color = all_colors[n % acl]
            colors.append(color)
            print(f"gdf {n + 1} color: {color}")
        return colors



