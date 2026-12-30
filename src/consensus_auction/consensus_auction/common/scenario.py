# Makes the scenario file of hero_sim from our experiment file, so that the start
# positions, the map and the number of robots are written in one place only.
# The result has the same format as hero_sim/config/mrs_leader_example.yaml.

import math
import random

from consensus_auction.common.config import get_herover_names


def make_random_positions(names, seed, area, min_distance):
    """Random start positions with |x| and |y| smaller than area. Two robots are never
    closer than min_distance. The same seed always gives the same positions."""
    generator = random.Random(seed)
    positions = {}
    for name in names:
        found = False
        while not found:
            x = generator.uniform(-area, area)
            y = generator.uniform(-area, area)
            found = True
            for other in positions.values():
                distance = math.hypot(other[0] - x, other[1] - y)
                if distance < min_distance:
                    found = False
        positions[name] = [round(x, 2), round(y, 2)]
    return positions


def get_start_positions(experiment):
    names = get_herover_names(experiment)
    simulation = experiment['simulation']
    if 'random_start' in simulation:
        random_start = simulation['random_start']
        positions = make_random_positions(names, random_start['seed'], random_start['area'],
                                          random_start['min_distance'])
        return positions

    positions = {}
    for name in names:
        positions[name] = experiment['robots'][name]['start']
    return positions


def make_scenario(experiment, open_window):
    """open_window: True = the simulator opens its own window (hero_sim's RViz), as in Lab 3."""
    positions = get_start_positions(experiment)

    ground_robots = []
    for name in positions:
        robot = {
            'name': name,
            'pose': {'x': positions[name][0], 'y': positions[name][1], 'yaw': 0.0},
            'drive': 'omni',
            'model': 'herover',
            'radius': 0.17,
        }
        ground_robots.append(robot)

    # The Crazyflie, only if the experiment file has a leader. hero_sim names it cf_1
    crazyflies = []
    if 'leader' in experiment:
        x, y = experiment['leader']['start']
        crazyflies.append({'pose': {'x': x, 'y': y, 'z': 0.03}})

    scenario = {
        'ground_robots': ground_robots,
        'crazyflies': crazyflies,
        'sim': {
            'map': experiment['simulation']['map'],
            'wall_height': 0.1,
            'collision': True,
            'rviz': open_window,
        },
    }
    return scenario
