# The goal rule is an "arrival" rule. The robot wants to drive towards the
# goal at full speed, slow down inside 'slow_radius' and stop at the goal:
#
#   desired speed    = max_speed * min(1, d / slow_radius)    (0 inside stop_radius)
#   desired velocity = desired speed * (unit vector towards the goal)
#   acceleration     = weight_goal * (desired velocity - current velocity)
#
# "d" (distance left) and the unit vector can come from two places:
#
#   'straight'  the straight line to the goal. Simple, but a wall between the
#               robot and the goal can trap the robot (local minimum).
#   'path'      the walking distance around the walls, taken from a
#               "path-distance field": for every free cell of the map we store
#               how far it is to walk to the goal. The robot just walks
#               downhill. There is no trap, because the goal is the only
#               lowest point.

import heapq
import math

from geometry_msgs.msg import Point, PoseStamped
from nav_msgs.msg import OccupancyGrid, Path
from visualization_msgs.msg import Marker, MarkerArray

# CHANGED: the Python folder of this package is now reynolds_flocking_hero
from reynolds_flocking_hero.reynolds_rules import vector_length

# CHANGED: name of the map frame. It was 'map' in Stage, hero_sim and the
# real robots (motion capture) use 'world'.
MAP_FRAME = 'world'

# Cost of a cell that cannot be reached
NOT_REACHABLE = 1.0e9

# A step through a cell that is close to a wall costs this many times more,
# so the route keeps away from the walls when there is room.
NEAR_WALL_COST_FACTOR = 4.0

# The 8 cells around a cell: (row change, column change)
NEIGHBOUR_STEPS = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)]


# The goal rule
def arrival_factor(distance, slow_radius):
    """1.0 far away from the goal, falling to 0.0 at the goal."""
    if distance >= slow_radius:
        return 1.0
    return distance / slow_radius


def goal_rule(robot, distance, direction_x, direction_y,
              weight_goal, max_speed, slow_radius, stop_radius):
    """Acceleration towards the goal. 'distance' is the distance left and
    (direction_x, direction_y) is the unit vector towards the goal."""
    if distance <= stop_radius:
        desired_speed = 0.0
    else:
        desired_speed = max_speed * arrival_factor(distance, slow_radius)

    desired_vx = desired_speed * direction_x
    desired_vy = desired_speed * direction_y

    acceleration_x = weight_goal * (desired_vx - robot.command_vx)
    acceleration_y = weight_goal * (desired_vy - robot.command_vy)
    return acceleration_x, acceleration_y


def straight_to_goal(robot, goal_x, goal_y):
    """Distance and unit vector along the straight line to the goal."""
    difference_x = goal_x - robot.x
    difference_y = goal_y - robot.y
    distance = vector_length(difference_x, difference_y)
    if distance < 0.000001:
        return 0.0, 0.0, 0.0
    return distance, difference_x / distance, difference_y / distance


# The path-distance field
class PathField:
    """For every cell of the map: the walking distance (in metres) to the goal.

    The goal cell gets 0, its neighbours get one step more, and so on. Walls get no number, so the
    numbers flow around the walls. Cells close to a wall count more, so the route stays away from 
    the walls.
    """

    def __init__(self, obstacle_map, goal_x, goal_y, wall_margin):
        self.width = obstacle_map.width
        self.height = obstacle_map.height
        self.resolution = obstacle_map.resolution
        self.origin_x = obstacle_map.origin_x
        self.origin_y = obstacle_map.origin_y
        number_of_cells = self.width * self.height
        # OccupancyGrid that comes from the map server has one 
        # value per cell in a single list of 200 X 200 = 40,000
        # entries
        
        # Which cells are walls?
        is_wall = [False] * number_of_cells
        for index in range(number_of_cells):
            if obstacle_map.cells[index] >= 50:
                is_wall[index] = True
        self.is_wall = is_wall
        # So this above vector has both True and False values, 
        # where True means the cell is a wall and False means 
        # it is free space.
        
        # Which cells are close to a wall? (inside 'wall_margin')
        margin_cells = int(math.ceil(wall_margin / self.resolution))
        offsets = []
        # The following code would make a circular margin, but it is complex.
        # for row_change in range(-margin_cells, margin_cells + 1):
        #     for column_change in range(-margin_cells, margin_cells + 1):
        #         if row_change * row_change + column_change * column_change <= margin_cells * margin_cells:
        #             offsets.append((row_change, column_change))
        
        # This one is a normal square.
        for row_change in range(-margin_cells, margin_cells + 1):
            for column_change in range(-margin_cells, margin_cells + 1):
                offsets.append((row_change, column_change))

        near_wall = [False] * number_of_cells
        for index in range(number_of_cells):
            if not is_wall[index]:
                continue
            row = index // self.width
            column = index % self.width
            for offset in offsets:
                near_row = row + offset[0]
                near_column = column + offset[1]
                if near_row < 0 or near_row >= self.height:
                    continue
                if near_column < 0 or near_column >= self.width:
                    continue
                near_wall[near_row * self.width + near_column] = True

        # (Dijkstra's algorithm)
        self.cost = [NOT_REACHABLE] * number_of_cells
        goal_column, goal_row = self.cell_of(goal_x, goal_y)
        goal_index = goal_row * self.width + goal_column
        self.cost[goal_index] = 0.0
        
        # A heap is used because of the concern with time complexity. 
        # The heap is a priority queue that always pops the 
        # cell with the lowest cost first.
        waiting_cells = [(0.0, goal_index)]

        while len(waiting_cells) > 0:
            current_cost, index = heapq.heappop(waiting_cells)
            if current_cost > self.cost[index]:
                continue   # an older, longer entry
            
            row = index // self.width
            column = index % self.width

            for step in NEIGHBOUR_STEPS:
                next_row = row + step[0]
                next_column = column + step[1]
                if next_row < 0 or next_row >= self.height:
                    continue
                if next_column < 0 or next_column >= self.width:
                    continue
                next_index = next_row * self.width + next_column
                if is_wall[next_index]:
                    continue

                # A diagonal step must not squeeze between two wall corners
                if step[0] != 0 and step[1] != 0:
                    if is_wall[row * self.width + next_column]:
                        continue
                    if is_wall[next_row * self.width + column]:
                        continue

                step_length = math.sqrt(step[0] * step[0] + step[1] * step[1]) * self.resolution
                if near_wall[next_index]:
                    step_length = step_length * NEAR_WALL_COST_FACTOR
                new_cost = current_cost + step_length
                if new_cost < self.cost[next_index]:
                    self.cost[next_index] = new_cost
                    heapq.heappush(waiting_cells, (new_cost, next_index))

    def cell_of(self, x, y):
        """Column and row of the cell that contains the world point (x, y)."""
        column = int(math.floor((x - self.origin_x) / self.resolution))
        row = int(math.floor((y - self.origin_y) / self.resolution))
        return column, row

    def cost_of_cell(self, column, row):
        """Walking distance of a cell, or NOT_REACHABLE (also outside the map)."""
        if column < 0 or column >= self.width or row < 0 or row >= self.height:
            return NOT_REACHABLE
        return self.cost[row * self.width + column]

    def lowest_neighbour(self, column, row):
        """The lowest of the 8 cells around this cell. If no neighbour is
        lower, this cell itself is returned (it is the goal)."""
        lowest_cost = self.cost_of_cell(column, row)
        lowest_column = column
        lowest_row = row
        for step in NEIGHBOUR_STEPS:
            next_row = row + step[0]
            next_column = column + step[1]
            neighbour_cost = self.cost_of_cell(next_column, next_row)
            if neighbour_cost >= lowest_cost:
                continue
            # Do not cut a corner of a wall when moving diagonally
            if step[0] != 0 and step[1] != 0:
                if self.is_wall[row * self.width + next_column]:
                    continue
                if self.is_wall[next_row * self.width + column]:
                    continue
            lowest_cost = neighbour_cost
            lowest_column = next_column
            lowest_row = next_row
        return lowest_column, lowest_row

    def walk_downhill(self, column, row, max_steps):
        """The cells you pass when you always step to the lowest neighbour."""
        cells = [(column, row)]
        for count in range(max_steps):
            next_column, next_row = self.lowest_neighbour(column, row)
            if next_column == column and next_row == row:
                break   # no lower neighbour: this is the goal
            column = next_column
            row = next_row
            cells.append((column, row))
        return cells

    def centre_of_cell(self, column, row):
        return (self.origin_x + (column + 0.5) * self.resolution,
                self.origin_y + (row + 0.5) * self.resolution)
        # This 0.5 is because the centre of the cell is half a cell away from the corner.

    def distance_and_direction(self, x, y):
        """Walking distance left, and the unit vector from the robot to the
        centre of the lowest neighbour cell (one step downhill). Returns None
        if the robot is in a cell without a number."""
        column, row = self.cell_of(x, y)
        centre_cost = self.cost_of_cell(column, row)
        if centre_cost >= NOT_REACHABLE:
            return None

        next_column, next_row = self.lowest_neighbour(column, row)
        target_x, target_y = self.centre_of_cell(next_column, next_row)
        difference_x = target_x - x
        difference_y = target_y - y
        length = vector_length(difference_x, difference_y)
        if length < 0.000001:
            return centre_cost, 0.0, 0.0   # at the goal
        return centre_cost, difference_x / length, difference_y / length

    def route_from(self, x, y):
        """List of (x, y) points: the way downhill from (x, y) to the goal."""
        column, row = self.cell_of(x, y)
        points = []
        if self.cost_of_cell(column, row) >= NOT_REACHABLE:
            return points
        for cell in self.walk_downhill(column, row, 5000):
            points.append(self.centre_of_cell(cell[0], cell[1]))
        return points


# Messages for RViz
def build_heat_map_message(obstacle_map, goal_x, goal_y, path_field, stamp):
    """A picture of the potential: every free cell gets a number from 1 to 98
    that grows with the distance to the goal (-1 = wall, shown transparent).
    With a path field it is the walking distance, without it the straight
    distance."""
    number_of_cells = obstacle_map.width * obstacle_map.height

    values = []
    largest_value = 0.0
    for index in range(number_of_cells):
        row = index // obstacle_map.width
        column = index % obstacle_map.width
        if obstacle_map.cells[index] >= 50:
            value = -1.0
        elif path_field is not None:
            value = path_field.cost[index]
            if value >= NOT_REACHABLE:
                value = -1.0
        else:
            x = obstacle_map.origin_x + (column + 0.5) * obstacle_map.resolution
            y = obstacle_map.origin_y + (row + 0.5) * obstacle_map.resolution
            value = vector_length(x - goal_x, y - goal_y)
        values.append(value)
        if value > largest_value:
            largest_value = value
            # This value is used to scale the numbers to 1..98, so the largest number is always 98.
            # For the heatmap to be visible, the largest value must be larger than 0.0. 
            # If it is 0.0, we set it to 1.0.
    if largest_value <= 0.0:
        largest_value = 1.0

    message = OccupancyGrid()
    # CHANGED: frame 'world' instead of 'map' (see MAP_FRAME at the top)
    message.header.frame_id = MAP_FRAME
    message.header.stamp = stamp
    message.info.resolution = obstacle_map.resolution
    message.info.width = obstacle_map.width
    message.info.height = obstacle_map.height
    message.info.origin.position.x = obstacle_map.origin_x
    message.info.origin.position.y = obstacle_map.origin_y
    message.info.origin.orientation.w = 1.0
    data = []
    for value in values:
        if value < 0.0:
            data.append(-1)
        else:
            data.append(1 + int(97.0 * value / largest_value))
    message.data = data
    return message


def build_route_message(path_field, centroid_x, centroid_y, goal_x, goal_y, stamp):
    """The planned way from the centre of the swarm to the goal."""
    points = []
    if path_field is not None:
        points = path_field.route_from(centroid_x, centroid_y)
    if len(points) == 0:
        points.append((centroid_x, centroid_y))
    points.append((goal_x, goal_y))
    # In straight mode, there are only two points: the centroid and the goal. 
    # Which are enough to draw a line in RViz. In path mode, there are many 
    # points, so the line follows the path around the walls.
    message = Path()
    # CHANGED: frame 'world' instead of 'map' (see MAP_FRAME at the top)
    message.header.frame_id = MAP_FRAME
    message.header.stamp = stamp
    for point in points:
        pose = PoseStamped()
        # CHANGED: frame 'world' instead of 'map' (see MAP_FRAME at the top)
        pose.header.frame_id = MAP_FRAME
        pose.header.stamp = stamp
        pose.pose.position.x = point[0]
        pose.pose.position.y = point[1]
        pose.pose.position.z = 0.05
        pose.pose.orientation.w = 1.0
        message.poses.append(pose)
    return message


def build_circle_marker(marker_id, goal_x, goal_y, radius, red, green, blue, stamp):
    marker = Marker()
    # CHANGED: frame 'world' instead of 'map' (see MAP_FRAME at the top)
    marker.header.frame_id = MAP_FRAME
    marker.header.stamp = stamp
    marker.ns = 'goal'
    marker.id = marker_id
    marker.type = Marker.LINE_STRIP
    marker.action = Marker.ADD
    marker.pose.orientation.w = 1.0
    marker.scale.x = 0.03
    marker.color.r = red
    marker.color.g = green
    marker.color.b = blue
    marker.color.a = 1.0
    for count in range(65):
        angle = 2.0 * math.pi * count / 64.0
        point = Point()
        point.x = goal_x + radius * math.cos(angle)
        point.y = goal_y + radius * math.sin(angle)
        point.z = 0.05
        marker.points.append(point)
    return marker


def build_goal_markers(goal_x, goal_y, slow_radius, stop_radius, stamp):
    """A red dot on the goal, a yellow circle where the swarm starts to slow
    down and a green circle where the desired speed is zero."""
    dot = Marker()
    # CHANGED: frame 'world' instead of 'map' (see MAP_FRAME at the top)
    dot.header.frame_id = MAP_FRAME
    dot.header.stamp = stamp
    dot.ns = 'goal'
    dot.id = 0
    dot.type = Marker.SPHERE
    dot.action = Marker.ADD
    dot.pose.position.x = goal_x
    dot.pose.position.y = goal_y
    dot.pose.position.z = 0.05
    dot.pose.orientation.w = 1.0
    dot.scale.x = 0.2
    dot.scale.y = 0.2
    dot.scale.z = 0.2
    dot.color.r = 1.0
    dot.color.a = 1.0

    markers = MarkerArray()
    markers.markers.append(dot)
    markers.markers.append(build_circle_marker(1, goal_x, goal_y, slow_radius, 1.0, 0.9, 0.0, stamp))
    markers.markers.append(build_circle_marker(2, goal_x, goal_y, stop_radius, 0.0, 0.9, 0.2, stamp))
    return markers
