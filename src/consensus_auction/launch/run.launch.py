# Starts our nodes for one experiment. Start the simulator (or the real robots) first.
#
#     ros2 launch consensus_auction run.launch.py experiment:=a1_rendezvous/ring.yaml bag_name:=ring1 use_sim:=true
#
# Other arguments:
#     use_sim:=true      for the simulator. Leave it out for the real robots
#     rviz:=false        do not open RViz
#     run_time:=60       stop after 60 seconds (0 = until Ctrl+C). Default: from the experiment file
#
# Everything of the run is saved in results/<bag_name>. Without bag_name it is
# results/last_run, which is replaced every time.

import os
import shutil

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, EmitEvent, ExecuteProcess, OpaqueFunction, TimerAction
from launch.events import Shutdown
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

from consensus_auction.common.config import find_config_file, get_herover_names, load_experiment, write_yaml

PACKAGE = 'consensus_auction'


def make_run_folder(experiment, bag_name):
    results_folder = os.path.expanduser(experiment['results_folder'])
    if bag_name == '':
        run_folder = os.path.join(results_folder, 'last_run')
        if os.path.isdir(run_folder):
            shutil.rmtree(run_folder)
    else:
        run_folder = os.path.join(results_folder, bag_name)
        if os.path.isdir(run_folder):
            raise RuntimeError(run_folder + ' already exists. Choose another bag_name.')
    os.makedirs(run_folder)
    return run_folder


def make_robot_nodes(experiment, parameters):
    """One controller node for every robot. They all run the same program, only the
    parameter 'robot' is different."""
    # The experiment files of assignment 1 have no line 'assignment'
    if experiment.get('assignment') == 'a2_formation':
        executable = 'formation_node'
    elif experiment.get('assignment') == 'a3_auction':
        executable = 'controller_node'
    else:
        executable = 'rendezvous_node'

    nodes = []
    for name in get_herover_names(experiment):
        node = Node(package=PACKAGE, executable=executable, name='controller_' + name,
                    output='screen', parameters=[parameters, {'robot': name}])
        nodes.append(node)
    return nodes


def make_auction_nodes(experiment, parameters):
    """One auctioneer, and one bidder for every robot. When the auctioneer stops, the mission
    is finished, and everything else stops too."""
    stop = EmitEvent(event=Shutdown(reason='the auctioneer has stopped'))
    nodes = [Node(package=PACKAGE, executable='auctioneer_node', name='auctioneer',
                  output='screen', parameters=[parameters], on_exit=[stop])]
    for name in get_herover_names(experiment):
        node = Node(package=PACKAGE, executable='bidder_node', name='bidder_' + name,
                    output='screen', parameters=[parameters, {'robot': name}])
        nodes.append(node)
    return nodes


def make_virtual_robot_node(parameters):
    node = Node(package=PACKAGE, executable='virtual_robot_node', name='virtual_robot',
                output='screen', parameters=[parameters])
    return node


def make_leader_node(experiment):
    """The script of the course (mrs_docker_hero) that flies the Crazyflie along its path."""
    leader = experiment['leader']
    leader_parameters = {
        'path_file': find_config_file(leader['path_file']),
        'cf_name': 'cf_1',
        'wait': True,
        'wait_time': float(leader['wait_time']),
    }
    node = Node(package='hero_mrs', executable='waypoint_leader.py', name='waypoint_leader',
                output='screen', parameters=[leader_parameters])
    return node


def start_everything(context):
    experiment_file = LaunchConfiguration('experiment').perform(context)
    bag_name = LaunchConfiguration('bag_name').perform(context)
    use_sim = LaunchConfiguration('use_sim').perform(context) == 'true'
    use_rviz = LaunchConfiguration('rviz').perform(context) == 'true'
    run_time = LaunchConfiguration('run_time').perform(context)

    experiment = load_experiment(experiment_file, use_sim)
    run_folder = make_run_folder(experiment, bag_name)
    # Keep the settings of this run next to its bag. The plots read them from here.
    write_yaml(os.path.join(run_folder, 'experiment.yaml'), experiment)

    # All nodes get the same parameters
    parameters = {
        'experiment': find_config_file(experiment_file),
        'use_sim': use_sim,
    }

    record_bag = ExecuteProcess(
        cmd=['ros2', 'bag', 'record', '-o', os.path.join(run_folder, 'bag'), '-e',
             '/herover_[0-9]+/(cmd_vel|odom|links)$|/virtual_robot/pose$|/cf_1/pose$|/auction/.*|/mission/.*'],
        output='log')

    nodes = make_robot_nodes(experiment, parameters)
    if 'tasks' in experiment:
        nodes.extend(make_auction_nodes(experiment, parameters))
    if 'virtual_robot' in experiment:
        nodes.append(make_virtual_robot_node(parameters))
    if 'leader' in experiment:
        nodes.append(make_leader_node(experiment))
    if experiment['publish_debug_topics']:
        nodes.append(Node(package=PACKAGE, executable='visualizer_node', name='visualizer',
                          output='screen', parameters=[parameters]))
    if use_rviz:
        # The missions have their own view, because they need more space
        rviz_name = experiment.get('rviz_file', 'lab4.rviz')
        rviz_file = os.path.join(get_package_share_directory(PACKAGE), 'rviz', rviz_name)
        nodes.append(Node(package='rviz2', executable='rviz2', name='lab4_rviz',
                          output='log', arguments=['-d', rviz_file]))

    if run_time == '':
        run_time = experiment.get('run_time', 0)
    actions = [record_bag]
    # The recorder needs a moment to start, so the robots start 2 seconds later
    actions.append(TimerAction(period=2.0, actions=nodes))
    if float(run_time) > 0.0:
        stop = EmitEvent(event=Shutdown(reason='run_time is over'))
        actions.append(TimerAction(period=2.0 + float(run_time), actions=[stop]))
    return actions


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('experiment', description='experiment file: a name in config/, or a full path'),
        DeclareLaunchArgument('bag_name', default_value='', description='name of this run'),
        DeclareLaunchArgument('use_sim', default_value='false', description='true = simulator'),
        DeclareLaunchArgument('rviz', default_value='true', description='open RViz'),
        DeclareLaunchArgument('run_time', default_value='', description='stop after this time (s)'),
        OpaqueFunction(function=start_everything),
    ])
