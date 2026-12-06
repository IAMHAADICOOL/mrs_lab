# Starts the flocking node.
#
# CHANGED: Lab 3 uses hero_sim instead of Stage. Start the simulator first (in its own
# tmux window), with a scenario file from config/ of this package:
#     cd ~/ros2_ws/src/hero_sim/startup
#     bash start.sh ~/ros2_ws/src/reynolds_flocking_hero/config/hero_simple_maze_4x4.yaml
# Then (in a new tmux window, Ctrl+b then c), with the same scenario:
#     ros2 launch reynolds_flocking_hero flocking.launch.py scenario:=hero_simple_maze_4x4.yaml
#
# Optional arguments:
#     params_file:=/path/to/my_params.yaml   use another parameter file
# CHANGED: two new arguments
#     scenario:=hero_empty_4x4.yaml          the hero_sim scenario: a file name in config/ of
#                                            this package, or the full path of a scenario file
#     rviz:=false                            do not open our RViz window

import os

import yaml

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
# CHANGED: OpaqueFunction is needed to read the scenario file given as an argument
from launch.actions import DeclareLaunchArgument, OpaqueFunction
# CHANGED: IfCondition is needed for the rviz:=true/false argument
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def read_number_of_robots(scenario_value):
    """CHANGED: the number of robots now comes from the hero_sim scenario file
    (the list 'ground_robots'), not from sphero_stage's launch_params.yaml."""
    scenario_value = os.path.expanduser(scenario_value)
    if os.path.isfile(scenario_value):
        scenario_path = scenario_value
    else:
        # Only a file name was given: look for it in config/ of this package
        flocking_folder = get_package_share_directory('reynolds_flocking_hero')
        scenario_path = os.path.join(flocking_folder, 'config', scenario_value)

    with open(scenario_path, 'r') as scenario_file:
        scenario = yaml.safe_load(scenario_file)
    robot_list = scenario['ground_robots']
    num_robots = len(robot_list)
    return num_robots


def start_nodes(context):
    """CHANGED: the nodes are made here, because the number of robots is only known
    after the 'scenario' argument has been read."""
    scenario_value = LaunchConfiguration('scenario').perform(context)
    # Read the number of robots from the simulator settings, so the
    # flocking node always controls exactly the robots that exist.
    num_robots = read_number_of_robots(scenario_value)

    flocking_node = Node(
        # CHANGED: new package name
        package='reynolds_flocking_hero',
        executable='flocking_node',
        name='reynolds_flocking',
        output='screen',
        parameters=[
            LaunchConfiguration('params_file'),
            {'num_robots': num_robots},
        ],
    )

    # Draws the way of every robot as a line in RViz (/herover_X/path)
    path_publisher = Node(
        # CHANGED: new package name
        package='reynolds_flocking_hero',
        executable='path_publisher',
        name='path_publisher',
        output='screen',
        parameters=[{'num_robots': num_robots}],
    )

    nodes = [flocking_node, path_publisher]
    return nodes


def generate_launch_description():
    # CHANGED: new package name
    flocking_folder = get_package_share_directory('reynolds_flocking_hero')
    default_params_file = os.path.join(flocking_folder, 'config', 'flocking_params.yaml')

    params_file_argument = DeclareLaunchArgument(
        'params_file',
        default_value=default_params_file,
        description='YAML file with the flocking parameters')

    # CHANGED: the hero_sim scenario, it says how many robots there are
    scenario_argument = DeclareLaunchArgument(
        'scenario',
        default_value='hero_simple_maze_4x4.yaml',
        description='hero_sim scenario: a file name in config/ of this package, or a full path')

    # CHANGED: our own RViz window with the map, the path field, the route and the paths.
    # (Stage opened it before, hero_sim opens only its own RViz window.)
    rviz_argument = DeclareLaunchArgument(
        'rviz',
        default_value='true',
        description='open our RViz window')
    rviz_settings_path = os.path.join(flocking_folder, 'rviz', 'flocking_hero.rviz')
    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='flocking_rviz',
        output='screen',
        arguments=['-d', rviz_settings_path],
        condition=IfCondition(LaunchConfiguration('rviz')),
    )

    return LaunchDescription([
        params_file_argument,
        scenario_argument,
        rviz_argument,
        OpaqueFunction(function=start_nodes),
        # Many launch objects accept placeholders and fill them in themselves when they run. 
        # For example, at line 64:
        # parameters=[LaunchConfiguration('params_file'), {'num_robots': num_robots}],
        # The Node action fills in params_file when it starts the node, so this works without any 
        # extra step.
        # But our own Python code can't use a placeholder. read_number_of_robots has to open a file, 
        # and you can't open a file whose name is "whatever scenario turns out to be". It needs the
        # real text 'hero_empty_4x4.yaml'.
        # OpaqueFunction solves this. It is an action that means: "when you reach me in the 
        # execute phase, call this Python function and give it the context, then carry out 
        # whatever actions it returns." The context holds everything known at that moment, 
        # including the argument values. That's why .perform(context) can turn the placeholder
        # into real text.
        rviz_node,
    ])
