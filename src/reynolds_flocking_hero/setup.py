import os
from glob import glob

from setuptools import setup

# CHANGED: new package name (the Python folder is renamed the same way)
package_name = 'reynolds_flocking_hero'

setup(
    name=package_name,
    version='1.0.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
        # CHANGED: install our RViz settings, flocking.launch.py opens RViz with them
        (os.path.join('share', package_name, 'rviz'), glob('rviz/*.rviz')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='haadi',
    maintainer_email='tasneemkauseramu@gmail.com',
    # CHANGED: Lab 3 runs on hero_sim and the real herovers, not on Stage
    description='Reynolds flocking rules with obstacle avoidance and goal navigation for the herover robots',
    license='MIT',
    entry_points={
        'console_scripts': [
            # CHANGED: the Python folder is now reynolds_flocking_hero
            'flocking_node = reynolds_flocking_hero.flocking_node:main',
            'path_publisher = reynolds_flocking_hero.path_publisher:main',
            'plot_flocking = reynolds_flocking_hero.plot_flocking:main',
        ],
    },
)
