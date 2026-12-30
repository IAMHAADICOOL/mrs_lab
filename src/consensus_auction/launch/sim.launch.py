# Starts the simulator (hero_sim) for one experiment:
#
#     ros2 launch consensus_auction sim.launch.py experiment:=a1_rendezvous/ring.yaml
#
# It opens the window of the simulator, as in Lab 3. Our own RViz window comes with run.launch.py.
#     rviz:=false        do not open the window of the simulator
#
# The start positions and the map come from the experiment file. Do not use hero_sim's own
# start.sh for Lab 4: it also starts the Crazyflie leader after 5 seconds, always.

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

from consensus_auction.common.config import load_experiment, write_yaml
from consensus_auction.common.scenario import make_scenario


def start_simulator(context):
    experiment_file = LaunchConfiguration('experiment').perform(context)
    experiment = load_experiment(experiment_file, True)
    open_window = LaunchConfiguration('rviz').perform(context) == 'true'

    # Write the scenario file for hero_sim
    os.makedirs('/tmp/lab4', exist_ok=True)
    file_name = 'scenario_' + os.path.basename(experiment_file)
    scenario_path = os.path.join('/tmp/lab4', file_name)
    write_yaml(scenario_path, make_scenario(experiment, open_window))

    hero_sim_launch = os.path.join(get_package_share_directory('hero_sim'), 'launch')
    simulator = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(hero_sim_launch, 'sim.launch.py')),
        launch_arguments={'config': scenario_path}.items())
    # Publishes the map
    map_server = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(hero_sim_launch, 'octomap.launch.py')),
        launch_arguments={'config': scenario_path}.items())
    actions = [simulator, map_server]

    # The pictures of the robots for RViz. hero_sim only starts this program together with its own
    # window. Our RViz window needs it too, so without the window of hero_sim we start it here
    if not open_window:
        actions.append(Node(package='hero_sim', executable='robot_models', name='robot_models',
                            parameters=[{'config_path': scenario_path}]))
    return actions


def generate_launch_description():
    experiment_argument = DeclareLaunchArgument(
        'experiment', description='experiment file: a name in config/, or a full path')
    return LaunchDescription([
        experiment_argument,
        DeclareLaunchArgument('rviz', default_value='true', description='open the window of the simulator'),
        OpaqueFunction(function=start_simulator),
    ])
