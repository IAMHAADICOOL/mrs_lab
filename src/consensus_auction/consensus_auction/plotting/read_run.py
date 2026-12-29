# Reads everything of one run (results/<bag_name>) for the plot scripts.

import argparse
import math
import os

import matplotlib
matplotlib.use('Agg')   # save pictures, do not open a window
from matplotlib import pyplot
import numpy
import rosbag2_py
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message

from consensus_auction.common.config import load_experiment, read_yaml
from consensus_auction.common.robot_state import yaw_from_quaternion

# One fixed colour for every robot, in all plots
ROBOT_COLORS = {
    'herover_1': '#257de0',   # blue
    'herover_2': '#f47230',   # orange
    'herover_3': '#00b894',   # aqua
    'herover_4': '#f2a600',   # yellow
    'herover_5': '#ee7fac',   # magenta
    'herover_6': '#008a17',   # green
    'herover_7': '#6a4ce2',   # violet
    'herover_8': '#ec4647',   # red
    'virtual': '#c8c8c8',     # gray: the centre of a formation
    'leader': '#c8c8c8',
}
# Topics of the robots that are not herovers: first part of the topic -> name in the config files
CENTRE_TOPICS = {'virtual_robot': 'virtual', 'cf_1': 'leader'}
DARK = '#191919'
GRAY = '#666666'

pyplot.rcParams.update({
    'font.size': 10, 'text.color': DARK, 'axes.labelcolor': GRAY, 'axes.titlecolor': DARK,
    'xtick.color': GRAY, 'ytick.color': GRAY, 'axes.edgecolor': '#c8c8c8',
    'axes.grid': True, 'grid.color': '#e8e8e8', 'grid.linewidth': 0.7, 'axes.axisbelow': True,
    'axes.spines.top': False, 'axes.spines.right': False,
    'legend.frameon': False, 'figure.dpi': 130,
})


def short_name(name):
    """herover_1 -> R1"""
    text = name.replace('herover_', 'R')
    return text


def read_arguments(description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument('--bag_name', default='last_run', help='name of the run (default: last_run)')
    arguments, unknown = parser.parse_known_args()
    return arguments


def get_results_folder():
    common = load_experiment('common.yaml', True)
    folder = os.path.expanduser(common['results_folder'])
    return folder


def create_empty_robot():
    robot = {'time': [], 'x': [], 'y': [], 'vx': [], 'vy': [],
             'command_time': [], 'command_vx': [], 'command_vy': [],
             'yaw': 0.0}
    return robot


def read_run(bag_name):
    """Returns a dictionary with:
        folder, experiment (the settings),
        robots: name -> positions and velocities over time
        centre: the same for the virtual robot or the Crazyflie leader, empty without them
        centre_name: 'virtual', 'leader' or None
    Time 0 is the first velocity command."""
    folder = os.path.join(get_results_folder(), bag_name)
    if not os.path.isdir(folder):
        raise SystemExit('There is no run ' + folder)

    run = {'name': bag_name, 'folder': folder, 'robots': {},
           'centre': create_empty_robot(), 'centre_name': None,
           'experiment': read_yaml(os.path.join(folder, 'experiment.yaml'))}
    for name in run['experiment']['robots']:
        run['robots'][name] = create_empty_robot()

    reader = rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=os.path.join(folder, 'bag'), storage_id=''),
                rosbag2_py.ConverterOptions('', ''))
    message_classes = {}
    for topic in reader.get_all_topics_and_types():
        message_classes[topic.name] = get_message(topic.type)

    while reader.has_next():
        topic_name, raw_data, time_nanoseconds = reader.read_next()
        seconds = time_nanoseconds / 1000000000.0
        message = deserialize_message(raw_data, message_classes[topic_name])

        # /herover_1/odom -> ['', 'herover_1', 'odom']
        parts = topic_name.split('/')
        if parts[1] in CENTRE_TOPICS:
            run['centre_name'] = CENTRE_TOPICS[parts[1]]
            run['centre']['time'].append(seconds)
            run['centre']['x'].append(message.pose.position.x)
            run['centre']['y'].append(message.pose.position.y)
            continue
        if parts[1] not in run['robots']:
            continue
        robot = run['robots'][parts[1]]

        if parts[2] == 'odom':
            robot['yaw'] = yaw_from_quaternion(message.pose.pose.orientation)
            robot['time'].append(seconds)
            robot['x'].append(message.pose.pose.position.x)
            robot['y'].append(message.pose.pose.position.y)
            vx, vy = body_to_world(message.twist.twist, robot['yaw'])
            robot['vx'].append(vx)
            robot['vy'].append(vy)
        elif parts[2] == 'cmd_vel':
            robot['command_time'].append(seconds)
            vx, vy = body_to_world(message, robot['yaw'])
            robot['command_vx'].append(vx)
            robot['command_vy'].append(vy)

    shift_all_times(run)
    add_velocity_from_positions(run['centre'])
    return run


def body_to_world(twist, yaw):
    vx = math.cos(yaw) * twist.linear.x - math.sin(yaw) * twist.linear.y
    vy = math.sin(yaw) * twist.linear.x + math.cos(yaw) * twist.linear.y
    return vx, vy


def shift_all_times(run):
    """Make time 0 the first velocity command, and remove what was recorded before
    it and after the last command."""
    start_time = None
    end_time = 0.0
    for robot in run['robots'].values():
        if len(robot['command_time']) == 0:
            continue
        if start_time is None or robot['command_time'][0] < start_time:
            start_time = robot['command_time'][0]
        end_time = max(end_time, robot['command_time'][-1])
    if start_time is None:
        raise SystemExit('No velocity command in this run. Did the robots start?')

    for robot in run['robots'].values():
        cut_and_shift(robot, 'time', ['x', 'y', 'vx', 'vy'], start_time, end_time)
        cut_and_shift(robot, 'command_time', ['command_vx', 'command_vy'], start_time, end_time)
    cut_and_shift(run['centre'], 'time', ['x', 'y'], start_time, end_time)


def cut_and_shift(data, time_name, value_names, start_time, end_time):
    times = data[time_name]
    kept = []
    for k in range(len(times)):
        if times[k] >= start_time and times[k] <= end_time:
            kept.append(k)
    for value_name in value_names:
        values = data[value_name]
        data[value_name] = [values[k] for k in kept]
    data[time_name] = [times[k] - start_time for k in kept]


def add_velocity_from_positions(robot):
    """The virtual robot and the Crazyflie only send positions (/cf_1/velocity does not exist in
    the simulator). The velocity is how far they moved in the last second."""
    times = robot['time']
    first = 0
    for k in range(len(times)):
        while times[k] - times[first] > 1.0:
            first = first + 1
        passed_time = times[k] - times[first]
        vx = 0.0
        vy = 0.0
        if passed_time > 0.5:
            vx = (robot['x'][k] - robot['x'][first]) / passed_time
            vy = (robot['y'][k] - robot['y'][first]) / passed_time
        robot['vx'].append(vx)
        robot['vy'].append(vy)


def positions_at(robot, times):
    """x and y of a robot at the given times (the robots are not measured at
    exactly the same moments, so we interpolate)."""
    x = numpy.interp(times, robot['time'], robot['x'])
    y = numpy.interp(times, robot['time'], robot['y'])
    return x, y


def herover_names(run):
    names = []
    for name in run['robots']:
        if name.startswith('herover_'):
            names.append(name)
    return names


def make_time_axis(run):
    """Times from 0 to the end of the run, every 0.1 s"""
    end = 0.0
    for name in herover_names(run):
        end = max(end, run['robots'][name]['time'][-1])
    times = numpy.arange(0.0, end, 0.1)
    return times


def smallest_distance(run, times):
    """The smallest distance between two herovers over time."""
    names = herover_names(run)
    smallest = numpy.full(len(times), numpy.inf)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            x1, y1 = positions_at(run['robots'][names[i]], times)
            x2, y2 = positions_at(run['robots'][names[j]], times)
            distance = numpy.hypot(x1 - x2, y1 - y2)
            smallest = numpy.minimum(smallest, distance)
    return smallest


def draw_paths(axis, run):
    """x-y graph: the way of every robot, with its start (circle) and end (triangle)."""
    for name in run['robots']:
        robot = run['robots'][name]
        if len(robot['x']) == 0:
            continue
        color = ROBOT_COLORS[name]
        axis.plot(robot['x'], robot['y'], color=color, linewidth=1.6)
        axis.plot(robot['x'][0], robot['y'][0], 'o', color=color, markersize=8, markeredgecolor='white')
        axis.plot(robot['x'][-1], robot['y'][-1], '^', color=color, markersize=9, markeredgecolor='white')
        axis.annotate(short_name(name), (robot['x'][0], robot['y'][0]), textcoords='offset points',
                      xytext=(7, 7), fontsize=9, color=DARK)
    if run['centre_name'] is not None:
        axis.plot(run['centre']['x'], run['centre']['y'], '--', color=DARK, linewidth=1.2,
                  label=run['centre_name'])
    axis.plot([], [], 'o', color=GRAY, label='start')
    axis.plot([], [], '^', color=GRAY, label='end')
    axis.set_aspect('equal', adjustable='datalim')
    axis.set_xlabel('x [m]')
    axis.set_ylabel('y [m]')


def plot_velocities(run):
    """Commanded and actual vx and vy of every robot over time."""
    names = list(run['robots'])
    figure, axes = pyplot.subplots(len(names), 2, figsize=(11, 1.7 * len(names) + 0.8),
                                   sharex=True, sharey=True, squeeze=False)
    for row in range(len(names)):
        name = names[row]
        robot = run['robots'][name]
        color = ROBOT_COLORS[name]
        for column in range(2):
            axis = axes[row][column]
            part = ['vx', 'vy'][column]
            axis.plot(robot['time'], robot[part], color=color, linewidth=1.8, label='actual')
            axis.plot(robot['command_time'], robot['command_' + part], color=DARK, linewidth=0.8,
                      label='commanded')
            if run['centre_name'] is not None:
                axis.plot(run['centre']['time'], run['centre'][part], '--', color=GRAY, linewidth=1.2,
                          label=run['centre_name'])
            axis.set_title(name + '  ' + part, fontsize=9, loc='left')
        axes[row][0].set_ylabel('[m/s]')
    axes[0][1].legend(loc='upper right', fontsize=8, ncol=3)
    axes[-1][0].set_xlabel('time [s]')
    axes[-1][1].set_xlabel('time [s]')
    save_figure(figure, run, 'velocities.png')


def save_figure(figure, run, file_name):
    plots_folder = os.path.join(run['folder'], 'plots')
    os.makedirs(plots_folder, exist_ok=True)
    path = os.path.join(plots_folder, file_name)
    figure.tight_layout()
    figure.savefig(path)
    pyplot.close(figure)
    print('saved ' + path)
