from tkinter import Tk
from tkinter import filedialog


def ask_open_file_or_folder(file=True, file_types=(("All Files", "*.*"),)):
    """If the input is None, then prompt to open a file with Tkinter ask open file
    returns a file path either way
    """
    Tk().withdraw()
    if not file:
        path = filedialog.askdirectory()
    else:
        path = filedialog.askopenfilename(filetypes=file_types)

    return path

def num_in_range(value, ge, gt, le, lt):
    if ge is not None and value < ge:
        return False
    if gt is not None and value <= gt:
        return False
    if le is not None and value > le:
        return False
    if lt is not None and value >= lt:
        return False
    return True

def input_int(prompt="Enter an integer: ", error="Invalid!",
              ge=None, gt=None, le=None, lt=None):
    while True:
        try:
            val_string = input(prompt)
            val_int = int(val_string)
            if num_in_range(val_int, ge, gt, le, lt):
                return val_int
            print(error)
        except ValueError:
            print(error)


# An input_float function that asks the user to type in a decimal number.
def input_float(prompt="Enter a float: ", error="Invalid!",
                ge=None, gt=None, le=None, lt=None):
    while True:
        try:
            val_string = input(prompt)
            val_float = float(val_string)
            if num_in_range(val_float, ge, gt, le, lt):
                return val_float
            print(error)
        except ValueError:
            print(error)


# An input_string function that asks the user to type in a piece of text.
def input_string(
        prompt="Input a string: ",
        error="Invalid. Must not be empty.",
        valid=lambda s: len(s) > 0
):
    while True:
        try:
            val = input(prompt)
            if valid(val):
                return val
            print(error)
        except ValueError:
            print(error)


# function to check yes/no
def y_n(
        prompt="Enter yes or no (y/n): ",
        error="Invalid, try again."
):
    while True:
        try:
            yn = input(prompt).lower()
            if yn in ['y', 'yes', 'yep', 'yeppers']:
                return True
            if yn in ['n', 'no', 'nope', 'hell no']:
                return False
            print(error)
        except ValueError:
            print(error)


def select_item(
        prompt="Enter yes or no: ",
        error="Answer must be yes or no!",
        choices=["y", "n"],
        map=None
):
    value_dict = {}
    for choice in choices:
        value_dict[choice.lower()] = choice
    if map is not None:
        for key in map:
            value_dict[key.lower()] = map[key]
    while True:
        val = input(prompt).lower()
        if val in value_dict:
            return value_dict[val]
        print(error)

def select_dictionary_item(dict, prompt="Select item: ", error="Invalid", add_choice=None):
    c = 1
    key_list = list(dict.keys())

    for key, value in dict.items():
        print(f"\n{c}. {key}:")
        for k, v in value.items():
            print(f"    {k}: {v}")

        c += 1

    if add_choice is not None:
        print(f"\n{c}. {add_choice}")



def select_item_by_number(
        prompt="Enter the number of the item to choose: ",
        error="Answer must be a number in the range below.",
        choices=["yes", "no"],
        number=False):
    """if number is true it returns the INDEX :)"""
    c = 1
    val = -1
    for i in choices:
        print(f"{c}. {i}")
        c += 1
    while val not in list(range(1, len(choices) + 1)):
        val = input_int(prompt, error)

    if number:
        val = val - 1
        return val
    else:
        return choices[val-1]


def input_item(type="int", *args, **kwargs):
    if type == "int":
        return input_int(*args, **kwargs)
    elif type == "y_or_n":
        return y_n(*args, **kwargs)
    elif type == "string":
        return input_string(*args, **kwargs)
    elif type == "select":
        return select_item(*args, **kwargs)
    else:
        print("Error! Unknown type", type)

def input_latitude(prompt="Enter latitude: ",
                  error="Invalid. Must be between -90 and 90",
                   ge=-90.0,
                   le=90.0):
    lat = input_float(prompt=prompt, error=error, ge=ge, le=le)
    return lat

def input_longitude(prompt="Enter longitude: ",
                  error="Invalid. Must be between -180 and 180",
                    ge=-180.0,
                    le=180.0):
    lon = input_float(prompt=prompt, error=error, ge=ge, le=le)

    return lon

def input_lat_lon_box():
    box = {}
    ne_lat = input_latitude(prompt="Enter the northeast latitude: ")
    ne_lon = input_longitude(prompt="Enter the northeast longitude: ")
    sw_lat = input_latitude(prompt="Enter the southwest latitude: ",
                            error=f"No. Must be between -90 and 90 and less than the northern bound of {ne_lat}",
                            le=ne_lat)
    sw_lon = input_longitude(prompt="Enter the southwest longitude: ",
                             error=f"No. Must be between -180 and 180 and less than the northern bound of {ne_lon}",
                             le=ne_lon)
    box["ne_lat"] = ne_lat
    box["ne_lon"] = ne_lon
    box["sw_lat"] = sw_lat
    box["sw_lon"] = sw_lon

    return box


if __name__ == "__main__":
    pass