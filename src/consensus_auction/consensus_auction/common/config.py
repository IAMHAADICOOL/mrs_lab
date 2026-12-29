# Reads the experiment files (YAML).

import os

import yaml

from ament_index_python.packages import get_package_share_directory


def find_config_file(file_name):
    """Returns the full path of a config file. file_name is a full path, or a
    name inside the config folder, for example a1_rendezvous/ring.yaml"""
    path = os.path.expanduser(file_name)
    if os.path.isfile(path):
        full_path = os.path.abspath(path)
        return full_path

    share_folder = get_package_share_directory('consensus_auction')
    path = os.path.join(share_folder, 'config', file_name)
    if not os.path.isfile(path):
        raise FileNotFoundError('Config file not found: ' + file_name
                                + ' (after making a new file, build the package again)')
    return path


def read_yaml(path):
    with open(path, 'r') as yaml_file:
        content = yaml.safe_load(yaml_file)
    return content


def write_yaml(path, content):
    with open(path, 'w') as yaml_file:
        yaml.safe_dump(content, yaml_file, sort_keys=False, default_flow_style=None)


def change_settings(settings, changes):
    """Writes the values of 'changes' into 'settings'. Values that are not in
    'changes' stay as they are, also inside a section."""
    for key in changes:
        both_are_sections = isinstance(changes[key], dict) and isinstance(settings.get(key), dict)
        if both_are_sections:
            change_settings(settings[key], changes[key])
        else:
            settings[key] = changes[key]


def load_experiment(file_name, use_sim):
    """common.yaml, changed by the experiment file, and by the section
    'real_robots' when we use the real robots."""
    experiment = read_yaml(find_config_file('common.yaml'))
    changes = read_yaml(find_config_file(file_name))
    # From assignment 3 on: an experiment file can be based on another one. Then it only
    # contains what is different
    if 'based_on' in changes:
        change_settings(experiment, read_yaml(find_config_file(changes['based_on'])))
    change_settings(experiment, changes)
    if not use_sim:
        change_settings(experiment, experiment['real_robots'])
    experiment['use_sim'] = use_sim
    return experiment


def get_herover_names(experiment):
    """The names of all ground robots, for example ['herover_1', 'herover_2']"""
    names = []
    for name in experiment['robots']:
        if name.startswith('herover_'):
            names.append(name)
    return names
