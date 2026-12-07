# Draws graphs from a ROS 2 bag recorded during a flocking run.
#
# Usage:
#     ros2 run reynolds_flocking plot_flocking --bag_name my_test
#     ros2 run reynolds_flocking plot_flocking --bag_name my_test --robot 3
#     ros2 run reynolds_flocking plot_flocking --bag_name my_test --goal 4.0 4.0
#     ros2 run reynolds_flocking plot_flocking --bag_name my_test --plot_folder ~/my_plots
#     ros2 run reynolds_flocking plot_flocking --bag_name my_test --show
#     ros2 run reynolds_flocking plot_flocking --bag_folder ~/somewhere/my_test
#
# It saves these pictures in <log_folder>/plots/<bag name>, or in 'plot_folder':
#     velocities_all_robots.png           commanded vs. actual vx and vy of every robot
#     velocity_robot_X.png                commanded vs. actual vx and vy of one robot
#     accelerations_robot_X.png           separation, alignment, cohesion, obstacle, goal and total
#     centroid_distance_and_velocity.png  distance of centroid to goal and mean velocity over time
#     trajectories_map.png                2D trajectories of all robots, centroid, goal and obstacles

import argparse
import math
import os

import matplotlib
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
from nav_msgs.msg import OccupancyGrid
import rosbag2_py
import yaml

from ament_index_python.packages import get_package_share_directory
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message


# Actual velocity is measured over this many odom messages. Odom arrives
# 100 times per second, so 20 messages is 0.2 seconds.
ACTUAL_VELOCITY_MESSAGES = 20


def fetch_map_from_ros():
    """Subscribes to /map using the exact same TRANSIENT_LOCAL QoS as flocking_node.py."""
    received = {'msg': None}

    class MapListener(Node):
        def __init__(self):
            super().__init__('plot_flocking_map_listener')
            map_qos = QoSProfile(depth=1)
            map_qos.durability = DurabilityPolicy.TRANSIENT_LOCAL
            map_qos.reliability = ReliabilityPolicy.RELIABLE
            self.create_subscription(OccupancyGrid, '/map', self.map_callback, map_qos)

        def map_callback(self, msg):
            received['msg'] = msg

    try:
        rclpy.init()
        node = MapListener()
        for _ in range(10):
            rclpy.spin_once(node, timeout_sec=0.1)
            if received['msg'] is not None:
                break
        node.destroy_node()
        rclpy.shutdown()
    except Exception:
        try:
            if rclpy.ok():
                rclpy.shutdown()
        except Exception:
            pass

    return received['msg']


def read_config_parameters():
    """Read log_folder and default goal parameters from flocking_params.yaml."""
    package_folder = get_package_share_directory('reynolds_flocking')
    parameters_path = os.path.join(package_folder, 'config', 'flocking_params.yaml')
    with open(parameters_path, 'r') as parameters_file:
        parameters = yaml.safe_load(parameters_file)

    log_folder = os.path.expanduser(parameters['logging']['ros__parameters']['log_folder'])

    flocking_params = parameters.get('reynolds_flocking', {}).get('ros__parameters', {})
    goal_x = flocking_params.get('goal_x', 4.0)
    goal_y = flocking_params.get('goal_y', 4.0)
    slowdown_radius = flocking_params.get('slowdown_radius', 1.5)

    return log_folder, goal_x, goal_y, slowdown_radius


def create_empty_robot():
    robot = {
        'yaw': 0.0,
        'command_time': [], 'command_vx': [], 'command_vy': [],
        'odom_time': [], 'odom_x': [], 'odom_y': [],
        'actual_time': [], 'actual_vx': [], 'actual_vy': [],
    }
    for name in ['separation', 'alignment', 'cohesion', 'obstacle', 'goal', 'total_acceleration']:
        robot[name + '_time'] = []
        robot[name + '_x'] = []
        robot[name + '_y'] = []
    return robot


def yaw_from_odom(message):
    q = message.pose.pose.orientation
    return math.atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z))


def read_bag(bag_folder):
    """Returns (robots_dict, map_message, bag_goal_info)."""
    reader = rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=bag_folder, storage_id=''),
                rosbag2_py.ConverterOptions('', ''))

    message_classes = {}
    for topic in reader.get_all_topics_and_types():
        message_classes[topic.name] = get_message(topic.type)

    robots = {}
    map_message = None
    bag_goal_info = None

    while reader.has_next():
        topic_name, raw_data, time_nanoseconds = reader.read_next()
        seconds = time_nanoseconds / 1000000000.0

        if topic_name == '/map':
            map_message = deserialize_message(raw_data, message_classes[topic_name])
            continue

        if topic_name == '/flocking/goal_info':
            message = deserialize_message(raw_data, message_classes[topic_name])
            bag_goal_info = (message.vector.x, message.vector.y, message.vector.z)
            continue

        # A topic name looks like /robot_3/cmd_vel or /robot_3/flocking/alignment.
        parts = topic_name.split('/')
        if len(parts) < 3 or not parts[1].startswith('herover_'):
            continue
        robot_id = int(parts[1].replace('herover_', '')) - 1
        if robot_id < 0:
            continue
        if robot_id not in robots:
            robots[robot_id] = create_empty_robot()
        robot = robots[robot_id]

        message = deserialize_message(raw_data, message_classes[topic_name])

        if parts[2] == 'odom':
            robot['yaw'] = yaw_from_odom(message)
            robot['odom_time'].append(seconds)
            robot['odom_x'].append(message.pose.pose.position.x)
            robot['odom_y'].append(message.pose.pose.position.y)

        elif parts[2] == 'cmd_vel':
            # cmd_vel is in the robot's own frame, so rotate it to the world frame
            yaw = robot['yaw']
            robot['command_time'].append(seconds)
            robot['command_vx'].append(math.cos(yaw) * message.linear.x - math.sin(yaw) * message.linear.y)
            robot['command_vy'].append(math.sin(yaw) * message.linear.x + math.cos(yaw) * message.linear.y)

        elif parts[2] == 'flocking':
            name = parts[3]
            if name == 'goal_info':
                bag_goal_info = (message.vector.x, message.vector.y, message.vector.z)
            elif name + '_time' in robot:
                robot[name + '_time'].append(seconds)
                robot[name + '_x'].append(message.vector.x)
                robot[name + '_y'].append(message.vector.y)

    return robots, map_message, bag_goal_info


def compute_actual_velocity(robot):
    """Actual velocity = change of position / change of time."""
    steps = ACTUAL_VELOCITY_MESSAGES
    for k in range(len(robot['odom_time']) - steps):
        time_difference = robot['odom_time'][k + steps] - robot['odom_time'][k]
        if time_difference <= 0.0:
            continue
        x_difference = robot['odom_x'][k + steps] - robot['odom_x'][k]
        y_difference = robot['odom_y'][k + steps] - robot['odom_y'][k]
        robot['actual_time'].append(robot['odom_time'][k + steps // 2])
        robot['actual_vx'].append(x_difference / time_difference)
        robot['actual_vy'].append(y_difference / time_difference)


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

        kept_otime = []
        kept_ox = []
        kept_oy = []
        for k in range(len(robot['odom_time'])):
            if robot['odom_time'][k] <= end_time:
                kept_otime.append(robot['odom_time'][k])
                kept_ox.append(robot['odom_x'][k])
                kept_oy.append(robot['odom_y'][k])
        robot['odom_time'] = kept_otime
        robot['odom_x'] = kept_ox
        robot['odom_y'] = kept_oy


def shift_all_times(robots):
    """Make time 0 the moment of the first velocity command."""
    start_time = None
    for robot in robots.values():
        if len(robot['command_time']) == 0:
            continue
        if start_time is None or robot['command_time'][0] < start_time:
            start_time = robot['command_time'][0]

    if start_time is None:
        return

    for robot in robots.values():
        for name in robot:
            if name.endswith('_time'):
                shifted_times = []
                for value in robot[name]:
                    shifted_times.append(value - start_time)
                robot[name] = shifted_times


def length(x, y):
    return math.sqrt(x * x + y * y)


def compute_swarm_centroid_data(robots, goal_x, goal_y):
    """Computes the swarm centroid trajectory, its distance to the goal,
    and the velocity of the centroid (mean velocity of all robots) over time."""
    robot_list = list(robots.values())
    ref_robot = robot_list[0]

    common_odom_t = np.array(ref_robot['odom_time'])
    common_vel_t = np.array(ref_robot['actual_time'])

    all_x = np.zeros_like(common_odom_t)
    all_y = np.zeros_like(common_odom_t)
    for r in robot_list:
        all_x += np.interp(common_odom_t, r['odom_time'], r['odom_x'])
        all_y += np.interp(common_odom_t, r['odom_time'], r['odom_y'])
    centroid_x = all_x / len(robot_list)
    centroid_y = all_y / len(robot_list)

    dist_to_goal = np.sqrt((centroid_x - goal_x) ** 2 + (centroid_y - goal_y) ** 2)

    all_vx = np.zeros_like(common_vel_t)
    all_vy = np.zeros_like(common_vel_t)
    mean_speed_scalar = np.zeros_like(common_vel_t)
    for r in robot_list:
        vx_interp = np.interp(common_vel_t, r['actual_time'], r['actual_vx'])
        vy_interp = np.interp(common_vel_t, r['actual_time'], r['actual_vy'])
        all_vx += vx_interp
        all_vy += vy_interp
        mean_speed_scalar += np.sqrt(vx_interp ** 2 + vy_interp ** 2)

    centroid_vx = all_vx / len(robot_list)
    centroid_vy = all_vy / len(robot_list)
    centroid_speed = np.sqrt(centroid_vx ** 2 + centroid_vy ** 2)
    mean_robot_speed = mean_speed_scalar / len(robot_list)

    return {
        'odom_time': common_odom_t,
        'x': centroid_x,
        'y': centroid_y,
        'dist_to_goal': dist_to_goal,
        'vel_time': common_vel_t,
        'centroid_speed': centroid_speed,
        'mean_robot_speed': mean_robot_speed,
    }


def plot_centroid_distance_and_velocity(centroid_data, goal_x, goal_y, slowdown_radius, output_folder, pyplot):
    """Plots the distance of the swarm centroid to the goal over time,
    together with the velocity of the centroid."""
    figure, axes = pyplot.subplots(2, 1, figsize=(8, 5.5), sharex=True)

    axes[0].plot(centroid_data['odom_time'], centroid_data['dist_to_goal'],
                 color='tab:blue', linewidth=2.0, label='Centroid distance to goal')
    axes[0].axhline(y=slowdown_radius, color='tab:orange', linestyle='--',
                    label=f'Slowdown radius ({slowdown_radius} m)')
    axes[0].set_ylabel('Distance to goal [m]')
    axes[0].set_ylim(bottom=0.0)
    axes[0].legend(loc='upper right')
    axes[0].grid(True)

    axes[1].plot(centroid_data['vel_time'], centroid_data['centroid_speed'],
                 color='tab:green', linewidth=2.0, label='Centroid velocity |mean(v_i)|')
    axes[1].plot(centroid_data['vel_time'], centroid_data['mean_robot_speed'],
                 color='tab:gray', linestyle='--', linewidth=1.2, label='Mean robot speed mean(|v_i|)')
    axes[1].set_ylabel('Velocity [m/s]')
    axes[1].set_xlabel('time [s]')
    axes[1].set_xlim(left=0.0)
    axes[1].set_ylim(bottom=0.0)
    axes[1].legend(loc='upper right')
    axes[1].grid(True)

    figure.suptitle(f'Swarm Centroid Distance and Velocity (Goal: {goal_x}, {goal_y})', fontsize=13)
    figure.tight_layout()
    path = os.path.join(output_folder, 'centroid_distance_and_velocity.png')
    figure.savefig(path, dpi=200)
    return path


def plot_trajectories(robots, centroid_data, map_message, goal_x, goal_y, slowdown_radius, output_folder, pyplot):
    """Plots 2D trajectories of all robots, the swarm centroid, the goal, and map obstacles."""
    figure, axis = pyplot.subplots(1, 1, figsize=(8, 8))

    # 1. If /map was not in the bag, try fetching it live from /map (same QoS as flocking_node.py)
    if map_message is None:
        map_message = fetch_map_from_ros()

    # 2. Draw map from OccupancyGrid message (if obtained from bag or live ROS topic)
    if map_message is not None:
        info = map_message.info
        grid = np.array(map_message.data).reshape((info.height, info.width))
        wall_mask = np.where(grid >= 50, 1.0, 0.0)
        extent = [
            info.origin.position.x,
            info.origin.position.x + info.width * info.resolution,
            info.origin.position.y,
            info.origin.position.y + info.height * info.resolution,
        ]
        axis.imshow(wall_mask, cmap='Greys', origin='lower', extent=extent, alpha=0.8, vmin=0, vmax=1)
        axis.set_xlim(extent[0], extent[1])
        axis.set_ylim(extent[2], extent[3])
    # 3. Fallback: if Stage was already closed, load the OccupancyGrid cached by flocking_node.py
    elif os.path.exists('/tmp/flocking_last_map.npz'):
        try:
            cached = np.load('/tmp/flocking_last_map.npz')
            grid = cached['grid']
            extent = cached['extent'].tolist()
            wall_mask = np.where(grid >= 50, 1.0, 0.0)
            axis.imshow(wall_mask, cmap='Greys', origin='lower', extent=extent, alpha=0.8, vmin=0, vmax=1)
            axis.set_xlim(extent[0], extent[1])
            axis.set_ylim(extent[2], extent[3])
        except Exception as e:
            print(f'Could not load cached map: {e}')

    for robot_id in sorted(robots.keys()):
        r = robots[robot_id]
        if len(r['odom_x']) == 0:
            continue
        line, = axis.plot(r['odom_x'], r['odom_y'], linewidth=1.2, alpha=0.75, label=f'robot_{robot_id}')
        axis.plot(r['odom_x'][0], r['odom_y'][0], 'o', color=line.get_color(), markersize=4)
        axis.plot(r['odom_x'][-1], r['odom_y'][-1], '^', color=line.get_color(), markersize=5)

    axis.plot(centroid_data['x'], centroid_data['y'], 'k--', linewidth=2.2, label='Swarm Centroid')
    axis.plot(goal_x, goal_y, 'r*', markersize=15, label=f'Goal ({goal_x}, {goal_y})')

    slowdown_circle = pyplot.Circle((goal_x, goal_y), slowdown_radius,
                                    color='red', fill=False, linestyle=':', linewidth=1.5,
                                    label=f'Slowdown radius ({slowdown_radius} m)')
    axis.add_patch(slowdown_circle)

    axis.set_xlabel('x [m]')
    axis.set_ylabel('y [m]')
    axis.set_title('Swarm Trajectories and Obstacle Avoidance')
    axis.set_aspect('equal', adjustable='box')
    axis.grid(True, linestyle='--', alpha=0.5)
    axis.legend(loc='best', fontsize=8, ncol=2)

    figure.tight_layout()
    path = os.path.join(output_folder, 'trajectories_map.png')
    figure.savefig(path, dpi=200)
    return path


def plot_all_velocities(robots, output_folder, pyplot):
    """One row per robot: vx on the left and vy on the right."""
    robot_ids = sorted(robots.keys())
    rows = len(robot_ids)

    figure, axes = pyplot.subplots(rows, 2, figsize=(18, 2.6 * rows), sharex=True, squeeze=False)
    for row in range(rows):
        robot = robots[robot_ids[row]]
        name = 'robot_' + str(robot_ids[row])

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

    figure.suptitle('robot_' + str(robot_id) + ': commanded vs. actual velocity')
    figure.tight_layout()
    path = os.path.join(output_folder, 'velocity_robot_' + str(robot_id) + '.png')
    figure.savefig(path, dpi=120)
    return path


def plot_accelerations(robots, robot_id, output_folder, pyplot):
    robot = robots[robot_id]
    names = ['separation', 'alignment', 'cohesion', 'obstacle', 'goal', 'total_acceleration']

    figure, axes = pyplot.subplots(3, 1, figsize=(7, 5.5), sharex=True)
    for name in names:
        times = robot[name + '_time']
        if len(times) == 0:
            continue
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
    figure.suptitle('robot_' + str(robot_id) + ': acceleration of every rule and the total')
    figure.tight_layout()
    path = os.path.join(output_folder, 'accelerations_robot_' + str(robot_id) + '.png')
    figure.savefig(path, dpi=120)
    return path


def main():
    parser = argparse.ArgumentParser(description='Plot a flocking run from a ROS 2 bag')
    parser.add_argument('--bag_name', default=None, help='name of a bag in <log_folder>/bags')
    parser.add_argument('--bag_folder', default=None, help='full path of a bag saved somewhere else')
    parser.add_argument('--robot', type=int, default=0, help='robot used for the detailed plots')
    parser.add_argument('--goal', type=float, nargs=2, default=None,
                        metavar=('GOAL_X', 'GOAL_Y'), help='override goal coordinates (x y)')
    parser.add_argument('--show', action='store_true', help='open the plot windows')
    parser.add_argument('--plot_folder', default=None,
                        help='folder for the pictures (default: <log_folder>/plots/<bag name>)')
    arguments = parser.parse_args()

    if arguments.bag_name is None and arguments.bag_folder is None:
        parser.error('give --bag_name or --bag_folder')

    if not arguments.show:
        matplotlib.use('Agg')   # only save pictures, do not open windows
    from matplotlib import pyplot

    log_folder, yaml_goal_x, yaml_goal_y, slowdown_radius = read_config_parameters()
    if arguments.bag_folder is None:
        bag_folder = os.path.join(log_folder, 'bags', arguments.bag_name)
    else:
        bag_folder = os.path.abspath(os.path.expanduser(arguments.bag_folder)).rstrip('/')
    print('Reading ' + bag_folder)

    robots, map_message, bag_goal_info = read_bag(bag_folder)
    if arguments.robot not in robots:
        print('Robot ' + str(arguments.robot) + ' is not in the bag')
        return

    # Priority: 1. --goal CLI flag, 2. goal stored inside the bag, 3. YAML config
    if arguments.goal is not None:
        goal_x, goal_y = arguments.goal[0], arguments.goal[1]
    elif bag_goal_info is not None:
        goal_x, goal_y, slowdown_radius = bag_goal_info
        print(f'Goal loaded from bag: ({goal_x}, {goal_y}), slowdown_radius={slowdown_radius}')
    else:
        goal_x, goal_y = yaml_goal_x, yaml_goal_y

    for robot in robots.values():
        compute_actual_velocity(robot)
    remove_data_after_last_command(robots)
    shift_all_times(robots)

    if arguments.plot_folder is None:
        output_folder = os.path.join(log_folder, 'plots', os.path.basename(bag_folder))
    else:
        output_folder = os.path.abspath(os.path.expanduser(arguments.plot_folder))
    os.makedirs(output_folder, exist_ok=True)

    centroid_data = compute_swarm_centroid_data(robots, goal_x, goal_y)

    saved_files = []
    saved_files.append(plot_all_velocities(robots, output_folder, pyplot))
    saved_files.append(plot_one_robot_velocity(robots, arguments.robot, output_folder, pyplot))
    saved_files.append(plot_accelerations(robots, arguments.robot, output_folder, pyplot))
    saved_files.append(plot_centroid_distance_and_velocity(
        centroid_data, goal_x, goal_y, slowdown_radius, output_folder, pyplot))
    saved_files.append(plot_trajectories(
        robots, centroid_data, map_message, goal_x, goal_y, slowdown_radius, output_folder, pyplot))

    print('Saved plots:')
    for path in saved_files:
        print('  ' + path)

    if arguments.show:
        pyplot.show()


if __name__ == '__main__':
    main()