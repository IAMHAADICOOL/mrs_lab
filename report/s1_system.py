PLOTS = '/home/haadi/University_of_Zagreb/mrs_ws/flocking_logs/plots/report/'


def build(c):
    c.heading(1, 'system', 'System description')

    c.heading(2, 'task', 'The task')
    c.p('The two exercises ask for a group of ten robots that behaves like a flock. In Lab 1 every robot follows three local '
        'rules from Reynolds (1987): it keeps away from close neighbours (separation), it matches their velocity '
        '(alignment) and it moves towards their centre (cohesion). In Lab 2 the swarm also has to avoid walls and '
        'obstacles, and to drive to a goal point that the user clicks in RViz, slow down, and stop there. There is no '
        'leader, and no robot has a fixed place in the group.')

    c.heading(2, 'sim', 'Simulator and robots')
    c.p('We use the Stage simulator (Gerkey et al., 2003) through ROS 2 Jazzy. Each robot is a cube of 7.5 cm with an omnidirectional drive, '
        'so it can move in any direction without turning first. Stage publishes the position and velocity of every robot on '
        '`/robot_i/odom` and accepts a velocity command on `/robot_i/cmd_vel`. We never rotate the robots. Their speed is '
        'kept between 0.15 and 0.3 m/s in all runs, although Stage would allow up to 1 m/s. At the start the robots '
        'stand evenly spaced on a circle.')
    c.placeholder_figure('stage', 'Stage window with the 10 robots on their start circle in the hard maze, just before the goal is given.',
                         'The simulation in Stage: ten robots on their start circle.',
                         'Crop to the Stage window only, about 12 cm wide.')

    c.heading(2, 'software', 'Software structure')
    c.p('The control code is one ROS 2 package, `reynolds_flocking`. Its main node, `flocking_node`, runs at 20 Hz. On every '
        'tick it reads the latest odometry of all robots, computes an acceleration for each robot from the rules in '
        '{sec:approach}, updates the commanded velocity and publishes it. The same node reads the map from `/map` and the goal '
        'from `/goal_pose`. A second small node, `path_publisher`, draws the path of each robot in RViz. Runs are recorded '
        'with `ros2 bag` and plotted afterwards by our script `plot_flocking`. Everything that can be tuned is in two YAML '
        'files: `launch_params.yaml` (map, number of robots, start circle) and `flocking_params.yaml` (weights, limits, '
        'obstacle and goal settings). {fig:arch} shows how the parts are connected.')
    c.figure('arch', PLOTS + 'section1/architecture.png',
             'Nodes, topics and parameter files. Dashed arrows are files that are read at start-up.', width_cm=17.0)
    c.p('One node computes all ten robots, because that is the simplest way to run it in a simulation. The rules themselves are '
        'local: a robot only uses the positions and velocities of the neighbours it can see, so the same code could run on '
        'each robot separately.')

    c.heading(2, 'maps', 'Maps used')
    c.p('We used five maps from the course package ({fig:maps}). `empty_10x10` and `empty_3x3` are free of obstacles, and '
        '`empty_3x3` is a small room, so the flock has to turn at every wall. `test_10x10` has obstacles of different shapes '
        'scattered in the free space. `simple_maze_10x10` has long walls with gaps at their ends, so a goal behind one of '
        'them cannot be reached in a straight line. `hard_maze_10x10` has narrow corridors and dead ends. Lab 1 used the '
        'two empty maps and the hard maze. Lab 2 used the 10 m maps: empty, test, simple maze and hard maze.')
    c.figure('maps', PLOTS + 'section1/maps.png',
             'The maps. Hollow circles are the ten start positions of Lab 2 (and of Lab 1 on `empty_3x3`), the star is the Lab 2 goal.',
             width_cm=14.5)
