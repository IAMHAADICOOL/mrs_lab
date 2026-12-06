# Draws graphs from a ROS 2 bag recorded during a flocking run.
#
# Usage:
#     ros2 run reynolds_flocking_hero plot_flocking --bag_name my_test
#     ros2 run reynolds_flocking_hero plot_flocking --bag_name my_test --robot 3
#     ros2 run reynolds_flocking_hero plot_flocking --bag_name my_test --plot_folder ~/my_plots
#     ros2 run reynolds_flocking_hero plot_flocking --bag_name my_test --show
#     ros2 run reynolds_flocking_hero plot_flocking --bag_folder ~/somewhere/my_test
#     ros2 run reynolds_flocking_hero plot_flocking --bag_name my_test --map_name simple_maze_4x4
# CHANGED: new package name, a hero_sim map name, and --robot is the herover number (1, 2, ...)
#
# --bag_name looks in <log_folder>/bags. log_folder is set in flocking_params.yaml.
#
# It saves these pictures in <log_folder>/plots/<bag name>, or in 'plot_folder'
# if you give one:
#     velocities_all_robots.png  commanded vs. actual vx and vy of every robot
#     velocity_herover_X.png       commanded vs. actual vx and vy of one robot
#     accelerations_herover_X.png  separation, alignment, cohesion, obstacle and total
#     trajectories_on_map.png    the way of every robot drawn on the map
#     centroid_to_goal.png       distance of the swarm centroid to the goal, and the
#                                velocity of the centroid (only if the bag has a goal)
# CHANGED: the file names say herover_X (was robot_X)
#
# The map for trajectories_on_map.png is the map recorded in the bag. For an
# old bag without a map, it is the hero_sim map you give with --map_name.
# CHANGED: the maps come from hero_sim now (sphero_stage is not in the container)
#
# Actual velocity:
#     Stage repeats the commanded velocity in the twist part of /robot_X/odom,
#     even when a robot is blocked and not moving. So we do not use that. We
#     compute the actual velocity from how the position in /robot_X/odom changes.
# CHANGED: hero_sim and the real robots are different. The twist part of
#     /herover_X/odom is the velocity the robot really moved at (hero_sim: 0 when
#     a robot is blocked; real robots: measured with motion capture). The lab asks
#     to compare cmd_vel with exactly this velocity, so we now use it directly.

import argparse
import math
import os

import matplotlib
import numpy
import rosbag2_py
import yaml

from ament_index_python.packages import get_package_share_directory
from PIL import Image
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message


# CHANGED: ACTUAL_VELOCITY_MESSAGES removed, the actual velocity is read from odom now


def read_log_folder():
    """Read log_folder from flocking_params.yaml."""
    # CHANGED: new package name
    package_folder = get_package_share_directory('reynolds_flocking_hero')
    parameters_path = os.path.join(package_folder, 'config', 'flocking_params.yaml')
    with open(parameters_path, 'r') as parameters_file:
        parameters = yaml.safe_load(parameters_file)
    return os.path.expanduser(parameters['logging']['ros__parameters']['log_folder'])


def create_empty_robot():
    robot = {
        'yaw': 0.0,
        'command_time': [], 'command_vx': [], 'command_vy': [],
        'odom_time': [], 'odom_x': [], 'odom_y': [],
        'actual_time': [], 'actual_vx': [], 'actual_vy': [],
    }
    for name in ['separation', 'alignment', 'cohesion', 'obstacle', 'total_acceleration']:
        robot[name + '_time'] = []
        robot[name + '_x'] = []
        robot[name + '_y'] = []
    return robot


def yaw_from_odom(message):
    q = message.pose.pose.orientation
    return math.atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z))


def read_bag(bag_folder):
    """Returns three things:
        robots:  dictionary robot_id -> all the data of that robot
        goals:   list of goals, each one is [time, x, y]
        bag_map: the map recorded in the bag as (picture, resolution, origin), or None
    """
    reader = rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=bag_folder, storage_id=''),
                rosbag2_py.ConverterOptions('', ''))

    message_classes = {}
    for topic in reader.get_all_topics_and_types():
        message_classes[topic.name] = get_message(topic.type)

    robots = {}
    goals = []
    bag_map = None
    while reader.has_next():
        topic_name, raw_data, time_nanoseconds = reader.read_next()
        seconds = time_nanoseconds / 1000000000.0

        # The map of the simulation
        if topic_name == '/map':
            map_message = deserialize_message(raw_data, message_classes[topic_name])
            walls = numpy.array(map_message.data).reshape(map_message.info.height, map_message.info.width) >= 50
            picture = numpy.where(walls, 0, 255)
            # The first row of the message is the bottom of the map, a picture starts at the top
            bag_map = (numpy.flipud(picture), map_message.info.resolution,
                       [map_message.info.origin.position.x, map_message.info.origin.position.y])
            continue

        # The goal clicked in RViz
        if topic_name == '/goal_pose':
            goal_message = deserialize_message(raw_data, message_classes[topic_name])
            goal_x = goal_message.pose.position.x
            goal_y = goal_message.pose.position.y
            # A goal that was sent twice in a row counts only once
            if len(goals) > 0 and goals[-1][1] == goal_x and goals[-1][2] == goal_y:
                continue
            goals.append([seconds, goal_x, goal_y])
            continue

        # A topic name looks like /herover_3/cmd_vel or /herover_3/flocking/alignment.
        # Splitting at '/' gives ['', 'herover_3', 'flocking', 'alignment']
        # CHANGED: herover_X instead of robot_X. robot_id is the herover number (1, 2, ...)
        parts = topic_name.split('/')
        if len(parts) < 3 or not parts[1].startswith('herover_'):
            continue
        robot_id = int(parts[1].replace('herover_', ''))
        if robot_id not in robots:
            robots[robot_id] = create_empty_robot()
        robot = robots[robot_id]

        message = deserialize_message(raw_data, message_classes[topic_name])

        if parts[2] == 'odom':
            robot['yaw'] = yaw_from_odom(message)
            robot['odom_time'].append(seconds)
            robot['odom_x'].append(message.pose.pose.position.x)
            robot['odom_y'].append(message.pose.pose.position.y)

            # CHANGED: the actual velocity is the twist of odom. It is in the robot's own
            # frame, so rotate it into the world frame (the same as cmd_vel below)
            yaw = robot['yaw']
            body_vx = message.twist.twist.linear.x
            body_vy = message.twist.twist.linear.y
            world_vx = math.cos(yaw) * body_vx - math.sin(yaw) * body_vy
            world_vy = math.sin(yaw) * body_vx + math.cos(yaw) * body_vy
            robot['actual_time'].append(seconds)
            robot['actual_vx'].append(world_vx)
            robot['actual_vy'].append(world_vy)

        elif parts[2] == 'cmd_vel':
            # cmd_vel is in the robot's own frame, so rotate it to the world frame
            yaw = robot['yaw']
            robot['command_time'].append(seconds)
            robot['command_vx'].append(math.cos(yaw) * message.linear.x - math.sin(yaw) * message.linear.y)
            robot['command_vy'].append(math.sin(yaw) * message.linear.x + math.cos(yaw) * message.linear.y)

        elif parts[2] == 'flocking':
            name = parts[3]
            robot[name + '_time'].append(seconds)
            robot[name + '_x'].append(message.vector.x)
            robot[name + '_y'].append(message.vector.y)

    return robots, goals, bag_map


# CHANGED: compute_actual_velocity() removed. It computed the velocity from the
# change of position, now the velocity is read from odom in read_bag().


def remove_data_after_last_command(robots):
    """When the flocking node stops, the robots keep moving for a few seconds
    with no control, until Stage stops them. That is not part of the run."""
    end_time = 0.0
    for robot in robots.values():
        if len(robot['command_time']) > 0 and robot['command_time'][-1] > end_time:
            end_time = robot['command_time'][-1]

    for robot in robots.values():
        kept_time = []
        kept_vx = []
        kept_vy = []
        for k in range(len(robot['actual_time'])):
            if robot['actual_time'][k] <= end_time:
                kept_time.append(robot['actual_time'][k])
                kept_vx.append(robot['actual_vx'][k])
                kept_vy.append(robot['actual_vy'][k])
        robot['actual_time'] = kept_time
        robot['actual_vx'] = kept_vx
        robot['actual_vy'] = kept_vy


def shift_all_times(robots, goals):
    """Make time 0 the moment of the first velocity command."""
    start_time = None
    for robot in robots.values():
        if len(robot['command_time']) == 0:
            continue
        if start_time is None or robot['command_time'][0] < start_time:
            start_time = robot['command_time'][0]

    for robot in robots.values():
        for name in robot:
            if name.endswith('_time'):
                shifted_times = []
                for value in robot[name]:
                    shifted_times.append(value - start_time)
                robot[name] = shifted_times

    for goal in goals:
        goal[0] = goal[0] - start_time


def length(x, y):
    return math.sqrt(x * x + y * y)


def last_command_time(robots):
    """Time of the last velocity command. After that the node was stopped."""
    end_time = 0.0
    for robot in robots.values():
        if len(robot['command_time']) > 0 and robot['command_time'][-1] > end_time:
            end_time = robot['command_time'][-1]
    return end_time


# CHANGED: read_map_name() removed. It read the map name from sphero_stage, which is not
# in the container. Without a map in the bag, give the map with --map_name.


def read_map(map_name):
    """The picture of the map (0 = black = wall, 255 = white = free), the size of
    one pixel in metres and the world position of the bottom-left corner."""
    # CHANGED: the maps are in hero_sim/maps/<map_name>/ (was sphero_stage/config/maps)
    package_folder = get_package_share_directory('hero_sim')
    map_folder = os.path.join(package_folder, 'maps', map_name)
    with open(os.path.join(map_folder, map_name + '.yaml'), 'r') as map_file:
        map_info = yaml.safe_load(map_file)
    picture = Image.open(os.path.join(map_folder, map_info['image'])).convert('L')
    return numpy.array(picture), map_info['resolution'], map_info['origin']


def plot_all_velocities(robots, output_folder, pyplot):
    """One row per robot: vx on the left and vy on the right."""
    robot_ids = sorted(robots.keys())
    rows = len(robot_ids)

    figure, axes = pyplot.subplots(rows, 2, figsize=(18, 2.6 * rows), sharex=True, squeeze=False)
    for row in range(rows):
        robot = robots[robot_ids[row]]
        # CHANGED: herover_X instead of robot_X
        name = 'herover_' + str(robot_ids[row])

        axes[row][0].plot(robot['command_time'], robot['command_vx'], label='commanded')
        axes[row][0].plot(robot['actual_time'], robot['actual_vx'], '--', label='actual')
        axes[row][0].set_title(name + ': vx', fontsize=11)
        axes[row][0].set_ylabel('vx [m/s]')

        axes[row][1].plot(robot['command_time'], robot['command_vy'], label='commanded')
        axes[row][1].plot(robot['actual_time'], robot['actual_vy'], '--', label='actual')
        axes[row][1].set_title(name + ': vy', fontsize=11)
        axes[row][1].set_ylabel('vy [m/s]')

        for axis in axes[row]:
            axis.set_xlim(left=0.0)
            axis.grid(True)

    axes[0][0].legend(fontsize=10)
    axes[rows - 1][0].set_xlabel('time [s]')
    axes[rows - 1][1].set_xlabel('time [s]')
    figure.suptitle('Commanded vs. actual velocity of every robot', fontsize=14)
    figure.tight_layout()
    path = os.path.join(output_folder, 'velocities_all_robots.png')
    # High resolution, so the picture stays sharp when you zoom in
    figure.savefig(path, dpi=250)
    return path


def plot_one_robot_velocity(robots, robot_id, output_folder, pyplot):
    robot = robots[robot_id]
    figure, axes = pyplot.subplots(2, 1, figsize=(7, 4.5), sharex=True)

    axes[0].plot(robot['command_time'], robot['command_vx'], label='commanded vx')
    axes[0].plot(robot['actual_time'], robot['actual_vx'], '--', label='actual vx')
    axes[0].set_ylabel('vx [m/s]')
    axes[0].legend()
    axes[0].grid(True)

    axes[1].plot(robot['command_time'], robot['command_vy'], label='commanded vy')
    axes[1].plot(robot['actual_time'], robot['actual_vy'], '--', label='actual vy')
    axes[1].set_ylabel('vy [m/s]')
    axes[1].set_xlabel('time [s]')
    axes[1].set_xlim(left=0.0)
    axes[1].legend()
    axes[1].grid(True)

    # CHANGED: herover_X instead of robot_X
    figure.suptitle('herover_' + str(robot_id) + ': commanded vs. actual velocity')
    figure.tight_layout()
    path = os.path.join(output_folder, 'velocity_herover_' + str(robot_id) + '.png')
    figure.savefig(path, dpi=120)
    return path


def plot_accelerations(robots, robot_id, output_folder, pyplot):
    robot = robots[robot_id]
    names = ['separation', 'alignment', 'cohesion', 'obstacle', 'total_acceleration']

    figure, axes = pyplot.subplots(3, 1, figsize=(7, 5.5), sharex=True)
    for name in names:
        times = robot[name + '_time']
        x_values = robot[name + '_x']
        y_values = robot[name + '_y']
        sizes = []
        for k in range(len(x_values)):
            sizes.append(length(x_values[k], y_values[k]))

        if name == 'total_acceleration':
            label = 'total'
            line_width = 2.0
            line_color = 'black'
        else:
            label = name
            line_width = 1.0
            line_color = None

        axes[0].plot(times, x_values, label=label, linewidth=line_width, color=line_color)
        axes[1].plot(times, y_values, label=label, linewidth=line_width, color=line_color)
        axes[2].plot(times, sizes, label=label, linewidth=line_width, color=line_color)

    axes[0].set_ylabel('a_x [m/s²]')
    axes[1].set_ylabel('a_y [m/s²]')
    axes[2].set_ylabel('|a| [m/s²]')
    axes[2].set_xlabel('time [s]')
    axes[2].set_xlim(left=0.0)
    for axis in axes:
        axis.grid(True)
    axes[0].legend(loc='upper right', fontsize=8)
    # CHANGED: herover_X instead of robot_X
    figure.suptitle('herover_' + str(robot_id) + ': acceleration of every rule and the total')
    figure.tight_layout()
    path = os.path.join(output_folder, 'accelerations_herover_' + str(robot_id) + '.png')
    figure.savefig(path, dpi=120)
    return path


def plot_trajectories_on_map(robots, goals, map_info, map_title, output_folder, pyplot):
    """The way of every robot, drawn on the picture of the map."""
    picture, resolution, origin = map_info
    pixel_rows, pixel_columns = picture.shape
    extent = [origin[0], origin[0] + pixel_columns * resolution,
              origin[1], origin[1] + pixel_rows * resolution]

    end_time = last_command_time(robots)
    figure, axis = pyplot.subplots(figsize=(8, 8))
    axis.imshow(picture, cmap='gray', vmin=0, vmax=255, extent=extent, origin='upper')

    robot_ids = sorted(robots.keys())
    for index in range(len(robot_ids)):
        robot = robots[robot_ids[index]]
        x_values = []
        y_values = []
        for k in range(len(robot['odom_time'])):
            if robot['odom_time'][k] >= 0.0 and robot['odom_time'][k] <= end_time:
                x_values.append(robot['odom_x'][k])
                y_values.append(robot['odom_y'][k])
        color = pyplot.cm.tab10(index % 10)
        axis.plot(x_values, y_values, color=color, linewidth=1.0)
        axis.plot(x_values[0], y_values[0], 'o', color=color, markersize=5, markeredgecolor='black')
        axis.plot(x_values[-1], y_values[-1], '^', color=color, markersize=6, markeredgecolor='black')

    for goal in goals:
        axis.plot(goal[1], goal[2], '*', color='gold', markersize=18, markeredgecolor='black')

    axis.plot([], [], 'o', color='white', markeredgecolor='black', label='start')
    axis.plot([], [], '^', color='white', markeredgecolor='black', label='end')
    if len(goals) > 0:
        axis.plot([], [], '*', color='gold', markeredgecolor='black', markersize=12, label='goal')
    axis.legend(loc='upper right', fontsize=9)
    axis.set_xlabel('x [m]')
    axis.set_ylabel('y [m]')
    axis.set_title('Trajectories on ' + map_title)
    figure.tight_layout()
    path = os.path.join(output_folder, 'trajectories_on_map.png')
    figure.savefig(path, dpi=200)
    return path


def plot_centroid_and_goal(robots, goals, output_folder, pyplot):
    """Top: distance of the swarm centroid to the goal.
    Bottom: velocity of the centroid, which is the mean velocity of all robots."""
    end_time = last_command_time(robots)
    times = numpy.arange(0.0, end_time, 0.1)

    # The centroid is the average position of all robots
    centroid_x = numpy.zeros(len(times))
    centroid_y = numpy.zeros(len(times))
    for robot in robots.values():
        centroid_x = centroid_x + numpy.interp(times, robot['odom_time'], robot['odom_x'])
        centroid_y = centroid_y + numpy.interp(times, robot['odom_time'], robot['odom_y'])
    centroid_x = centroid_x / len(robots)
    centroid_y = centroid_y / len(robots)

    # Its velocity is how fast its position changes (the mean of all velocities)
    velocity_x = numpy.gradient(centroid_x, times)
    velocity_y = numpy.gradient(centroid_y, times)
    speed = numpy.sqrt(velocity_x * velocity_x + velocity_y * velocity_y)

    # The goal that counts at each time is the newest goal sent so far
    goal_x = numpy.full(len(times), numpy.nan)
    goal_y = numpy.full(len(times), numpy.nan)
    for goal in goals:
        goal_x[times >= goal[0]] = goal[1]
        goal_y[times >= goal[0]] = goal[2]
    distance = numpy.sqrt((centroid_x - goal_x) ** 2 + (centroid_y - goal_y) ** 2)

    figure, axes = pyplot.subplots(2, 1, figsize=(9, 6.5), sharex=True)
    axes[0].plot(times, distance, color='tab:blue', linewidth=2.0)
    axes[0].set_ylabel('distance centroid - goal [m]')
    axes[0].set_ylim(bottom=0.0)

    axes[1].plot(times, speed, color='black', linewidth=2.0, label='speed of the centroid')
    axes[1].plot(times, velocity_x, color='tab:blue', linewidth=1.0, label='vx')
    axes[1].plot(times, velocity_y, color='tab:orange', linewidth=1.0, label='vy')
    axes[1].set_ylabel('velocity of the centroid [m/s]')
    axes[1].set_xlabel('time [s]')
    axes[1].legend(loc='upper right', fontsize=9)

    # A dashed line wherever a new goal was sent
    for goal in goals:
        if goal[0] > 0.0:
            axes[0].axvline(goal[0], color='gray', linestyle='--')
            axes[1].axvline(goal[0], color='gray', linestyle='--')
    for axis in axes:
        axis.grid(True)
        axis.set_xlim(left=0.0)
    figure.suptitle('Swarm centroid: distance to the goal and velocity')
    figure.tight_layout()
    path = os.path.join(output_folder, 'centroid_to_goal.png')
    figure.savefig(path, dpi=200)

    # A short summary of the last two seconds of the run
    last = times >= (end_time - 2.0)
    print('Centroid, last 2 s: distance to goal %.2f m, speed %.3f m/s'
          % (numpy.nanmean(distance[last]), numpy.mean(speed[last])))
    return path


def main():
    parser = argparse.ArgumentParser(description='Plot a flocking run from a ROS 2 bag')
    parser.add_argument('--bag_name', default=None, help='name of a bag in <log_folder>/bags')
    parser.add_argument('--bag_folder', default=None, help='full path of a bag saved somewhere else')
    # CHANGED: the robots are herover_1, herover_2, ..., so the first one is 1 (was 0)
    parser.add_argument('--robot', type=int, default=1, help='herover number used for the detailed plots')
    parser.add_argument('--show', action='store_true', help='open the plot windows')
    # CHANGED: a hero_sim map name, only needed if the bag has no /map
    parser.add_argument('--map_name', default=None,
                        help='hero_sim map for the trajectory plot, e.g. simple_maze_4x4 (default: the map in the bag)')
    parser.add_argument('--plot_folder', default=None,
                        help='folder for the pictures (default: <log_folder>/plots/<bag name>)')
    arguments = parser.parse_args()

    if arguments.bag_name is None and arguments.bag_folder is None:
        parser.error('give --bag_name or --bag_folder')

    if not arguments.show:
        matplotlib.use('Agg')   # only save pictures, do not open windows
    from matplotlib import pyplot

    log_folder = read_log_folder()
    if arguments.bag_folder is None:
        bag_folder = os.path.join(log_folder, 'bags', arguments.bag_name)
    else:
        bag_folder = os.path.abspath(os.path.expanduser(arguments.bag_folder)).rstrip('/')
    print('Reading ' + bag_folder)

    robots, goals, bag_map = read_bag(bag_folder)
    if arguments.robot not in robots:
        print('Robot ' + str(arguments.robot) + ' is not in the bag')
        return

    # CHANGED: compute_actual_velocity() is not called any more, see read_bag()
    remove_data_after_last_command(robots)
    shift_all_times(robots, goals)

    if arguments.plot_folder is None:
        output_folder = os.path.join(log_folder, 'plots', os.path.basename(bag_folder))
    else:
        output_folder = os.path.abspath(os.path.expanduser(arguments.plot_folder))
    os.makedirs(output_folder, exist_ok=True)

    saved_files = []
    saved_files.append(plot_all_velocities(robots, output_folder, pyplot))
    saved_files.append(plot_one_robot_velocity(robots, arguments.robot, output_folder, pyplot))
    saved_files.append(plot_accelerations(robots, arguments.robot, output_folder, pyplot))

    # CHANGED: without a map in the bag and without --map_name there is no trajectory plot
    # (before, the map name was read from sphero_stage)
    map_info = None
    if bag_map is not None and arguments.map_name is None:
        map_info = bag_map
        map_title = 'the recorded map'
    elif arguments.map_name is not None:
        map_title = arguments.map_name
        map_info = read_map(map_title)
    else:
        print('No /map in the bag: give --map_name (e.g. simple_maze_4x4) for the trajectory plot')
    if map_info is not None:
        saved_files.append(plot_trajectories_on_map(robots, goals, map_info, map_title, output_folder, pyplot))
    if len(goals) > 0:
        saved_files.append(plot_centroid_and_goal(robots, goals, output_folder, pyplot))
    else:
        print('No /goal_pose in the bag, so there is no centroid plot')

    print('Saved plots:')
    for path in saved_files:
        print('  ' + path)

    if arguments.show:
        pyplot.show()


if __name__ == '__main__':
    main()
