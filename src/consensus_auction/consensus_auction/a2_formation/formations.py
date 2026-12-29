# The shapes: the place of every robot, measured from the centre of the formation.
#
# To add a new shape, write a function that returns a list of (x, y) places, and add its
# name to SHAPES at the end of the shapes.

import math

from consensus_auction.common.config import get_herover_names
from consensus_auction.common.robot_state import vector_length


def make_horizontal_line(number_of_robots, size):
    """Next to each other along x. size = length of the whole line."""
    spacing = size / (number_of_robots - 1) # Distance between two neighbours. 4 robots have only 3 gaps between them, so -1
    places = []
    for k in range(number_of_robots):
        x = -size / 2.0 + k * spacing # -size / 2 is the left end of the line. Then go k gaps to the right
        places.append((x, 0.0)) # y is always 0, so the line is horizontal
    return places


def make_vertical_line(number_of_robots, size):
    """The horizontal line, turned by 90 degrees."""
    places = []
    for x, y in make_horizontal_line(number_of_robots, size):
        places.append((y, x))
    return places


def add_middles_of_sides(corners):
    """The corners first, and then the middle of every side. The last side
    goes from the last corner back to the first one."""
    places = list(corners)
    for k in range(len(corners)):
        x1, y1 = corners[k]
        x2, y2 = corners[(k + 1) % len(corners)]
        middle_x = (x1 + x2) / 2.0
        middle_y = (y1 + y2) / 2.0
        places.append((middle_x, middle_y))
    return places


def make_square(number_of_robots, size):
    """size = length of one side. Robots 5 to 8 stand in the middle of the sides."""
    half = size / 2.0
    corners = [(-half, half), (half, half), (half, -half), (-half, -half)]
    places = add_middles_of_sides(corners)
    return places[:number_of_robots]


def make_triangle(number_of_robots, size):
    """Three equal sides, size = length of one side. The centre has the same distance to all
    corners. Robots 4 to 6 stand in the middle of the sides."""
    height = size * math.sqrt(3.0) / 2.0 # The height of a triangle with equal sides. 
    # It comes from Pythagoras: height² + (size/2)² = size²
    left = (-size / 2.0, -height / 3.0) # Half a side to the left, and one third of the height below the centre
    right = (size / 2.0, -height / 3.0) # The same on the right
    top = (0.0, 2.0 * height / 3.0) # In the middle, and two thirds of the height above the centre
    # The first side is left-right, so robot 4 stands in the middle of the lowest side
    places = add_middles_of_sides([left, right, top])
    return places[:number_of_robots]


def make_v_shape(number_of_robots, size):
    """Like birds: robot 1 is the tip, the others stand behind it on the left and on the right.
    The tip looks along +x. size = distance between two robots on one side."""
    step = size / math.sqrt(2.0) # A robot stands one step back and one step sideways. 
    # By Pythagoras, that diagonal is √(0.495² + 0.495²) = 0.7 = size
    places = [(0.0, 0.0)] # Which row behind the tip. // divides and rounds down, so every two robots share a row
    for k in range(1, number_of_robots):
        row = (k + 1) // 2 # 1, 1, 2, 2, 3, 3, ...
        if k % 2 == 1: # Odd k goes left (side = 1), even k goes right (side = -1)
            side = 1.0
        else:
            side = -1.0 
        places.append((-row * step, side * row * step)) # x: minus = behind the tip. y: left or right. 
        # Each row is farther back and farther out
    return places


SHAPES = {
    'line_horizontal': make_horizontal_line,
    'line_vertical': make_vertical_line,
    'square': make_square,
    'triangle': make_triangle,
    'v_shape': make_v_shape,
}


def make_places(shape, number_of_robots, size):
    """The places of a shape, for example make_places('square', 4, 0.9)"""
    if shape not in SHAPES:
        raise ValueError('Unknown shape ' + shape + '. Use one of ' + str(list(SHAPES)))
    places = SHAPES[shape](number_of_robots, size)
    if len(places) < number_of_robots:
        raise ValueError('The shape ' + shape + ' has only ' + str(len(places)) + ' places')
    return places


def get_offsets(experiment):
    """The offset xi of everybody: name -> (x, y).

    With a section 'formation' in the experiment file, the first robot gets the first place of
    the shape, and so on. Without it, every robot has its own 'offset' in the file."""
    names = get_herover_names(experiment)
    offsets = {'virtual': (0.0, 0.0), 'leader': (0.0, 0.0)}
    if 'formation' in experiment:
        formation = experiment['formation']
        places = make_places(formation['shape'], len(names), formation['size'])
        for k in range(len(names)):
            offsets[names[k]] = places[k]
    else:
        for name in names:
            offset = experiment['robots'][name]['offset']
            offsets[name] = (offset[0], offset[1])
    return offsets


def find_smallest_spacing(names, offsets):
    """The distance between the two places that are closest to each other."""
    smallest = math.inf
    for name in names:
        for other_name in names:
            if name == other_name:
                continue
            dx = offsets[name][0] - offsets[other_name][0]
            dy = offsets[name][1] - offsets[other_name][1]
            smallest = min(smallest, vector_length(dx, dy))
    return smallest
