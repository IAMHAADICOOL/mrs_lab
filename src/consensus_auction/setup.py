import os
from glob import glob

from setuptools import find_packages, setup

package_name = 'consensus_auction'

data_files = [
    ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
    ('share/' + package_name, ['package.xml']),
    (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
    (os.path.join('share', package_name, 'rviz'), glob('rviz/*.rviz')),
    (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
]
# Every folder inside config/ (for example a1_rendezvous) is installed too
for config_folder in glob('config/*/'):
    config_folder = config_folder.rstrip('/')
    data_files.append((os.path.join('share', package_name, config_folder), glob(config_folder + '/*.yaml')))

setup(
    name=package_name,
    version='1.0.0',
    packages=find_packages(),
    data_files=data_files,
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='haadi',
    maintainer_email='tasneemkauseramu@gmail.com',
    description='Lab 4, assignments 1 to 4: consensus-based rendezvous, formations and auction-based missions of the herovers',
    license='MIT',
    entry_points={
        'console_scripts': [
            # Assignment 1
            'rendezvous_node = consensus_auction.a1_rendezvous.rendezvous_node:main',
            # Assignment 2
            'formation_node = consensus_auction.a2_formation.formation_node:main',
            'virtual_robot_node = consensus_auction.a2_formation.virtual_robot_node:main',
            # Assignment 3
            'auctioneer_node = consensus_auction.a3_auction.auctioneer_node:main',
            'bidder_node = consensus_auction.a3_auction.bidder_node:main',
            'controller_node = consensus_auction.a3_auction.controller_node:main',
            # RViz
            'visualizer_node = consensus_auction.common.visualizer_node:main',
            # Plots
            'plot_rendezvous = consensus_auction.plotting.plot_rendezvous:main',
            'plot_formation = consensus_auction.plotting.plot_formation:main',
            'plot_mission = consensus_auction.plotting.plot_mission:main',
            # CHANGED A4: new command
            'plot_compare = consensus_auction.plotting.plot_compare:main',
        ],
    },
)
