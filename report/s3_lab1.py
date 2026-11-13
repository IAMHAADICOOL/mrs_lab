PLOTS = '/home/haadi/University_of_Zagreb/mrs_ws/flocking_logs/plots/'


def pair(c, key, set_name, robot, caption):
    c.figure_row(key, [f'{PLOTS}{set_name}/velocity_robot_{robot}.png', f'{PLOTS}{set_name}/accelerations_robot_{robot}.png'],
                 caption, widths_cm=[7.4, 8.1])


def build(c):
    c.heading(1, 'lab1', 'Lab 1: effect of the parameters')

    # ------------------------------------------------------------------ setup
    c.heading(2, 'lab1sets', 'Test setup')
    c.p('We ran ten parameter sets in Stage, each for about 90 s, and recorded every run with `ros2 bag`. Unless stated '
        'otherwise, a set has 10 robots on the empty 10 m map, starting on a circle of radius 1 m. Set A is the base case. '
        'Each other set changes one thing (set J also moves the start circle, because of the maze), except set B, which changes two because it is the fix for set A. The separation '
        'power is *p* = 3 in all sets, and the speed stays between 0.15 and 0.3 m/s ({tab:lab1sets}).')
    rows = [
        ['A  Base', '0.06', '1.0', '0.5', '1.0', '270°', '10', 'Empty 10×10', '0.5', 'r 1'],
        ['B  Corrected', '**0.12**', '1.0', '0.5', '1.0', '270°', '10', 'Empty 10×10', '**1.0**', 'r 1'],
        ['C  No alignment', '0.06', '**0**', '0.5', '1.0', '270°', '10', 'Empty 10×10', '0.5', 'r 1'],
        ['D  High cohesion', '0.06', '1.0', '**2.0**', '1.0', '270°', '10', 'Empty 10×10', '0.5', 'r 1'],
        ['E  Low separation', '**0.005**', '1.0', '0.5', '1.0', '270°', '10', 'Empty 10×10', '0.5', 'r 1'],
        ['F  Small radius', '0.06', '1.0', '0.5', '**0.4**', '270°', '10', 'Empty 10×10', '0.5', 'r 1'],
        ['G  Narrow view', '0.06', '1.0', '0.5', '1.0', '**90°**', '10', 'Empty 10×10', '0.5', 'r 1'],
        ['H  Many robots', '0.06', '1.0', '0.5', '1.0', '270°', '**30**', 'Empty 10×10', '0.5', 'r 1'],
        ['I  Small map', '0.06', '1.0', '0.5', '1.0', '270°', '10', '**Empty 3×3**', '0.5', 'r 1'],
        ['J  Hard maze', '0.06', '1.0', '0.5', '1.0', '270°', '10', '**Hard maze**', '0.5', '**r 0.6**, (-1.5, 0)'],
    ]
    c.table('lab1sets', 'The ten Lab 1 parameter sets. Bold values differ from set A. *c*_{s}, *c*_{a}, *c*_{c}: weights of separation, '
            'alignment and cohesion. *R*: neighbour radius in m. FOV: field of view. *a*_{max}: largest acceleration in m/s². '
            'Start: radius of the start circle in m, and its centre when it is not the origin.',
            ['Set', '*c*_{s}', '*c*_{a}', '*c*_{c}', '*R*', 'FOV', 'Robots', 'Map', '*a*_{max}', 'Start'], rows,
            [2.9, 1.1, 1.1, 1.1, 1.0, 1.1, 1.3, 2.4, 1.2, 2.8], align=['l', 'c', 'c', 'c', 'c', 'c', 'c', 'l', 'c', 'c'])
    c.p('The plots come from our script `plot_flocking`, which reads the bag of a run. Each velocity plot shows the commanded '
        'velocity of one robot (from `cmd_vel`) and its actual velocity. We compute the actual velocity from the change of the '
        'odometry position, because Stage copies the commanded velocity into the velocity of the odometry even when a robot is '
        'blocked. Each acceleration plot shows, for the same robot, the x part, the y part and the size of the acceleration of '
        'each rule and of the total, which is the black line.')

    # ------------------------------------------------------------------ results table
    c.heading(2, 'lab1results', 'Results of the ten sets')
    c.p('{tab:lab1res} lists what happened in each set and the fix we tested. A collision means that two robots, or a robot and a '
        'wall, touched, which we found from the logged positions. Each fix was tested in a separate run.', keep_next=True)
    rows = [
        ['A', '1 robot-robot', 'One flock forms and turns smoothly at the walls. Two robots touch as the start circle closes, because '
         'cohesion pulls everyone in and the minimum speed stops them from slowing down.', 'Set B: *c*_{s} 0.12, *a*_{max} 1.0. No collisions.'],
        ['B', 'none', 'The best set. One flock. The stronger separation keeps the robots apart as the circle closes.', 'None needed.'],
        ['C', '2 robot-robot', 'No proper flock, 2 to 3 groups. Nothing makes the robots agree on a direction, so their paths cross.',
         '*c*_{a} 0.5 with set B. One flock, no collisions.'],
        ['D', '1 robot-robot', 'Too tight. The pull to the centre is much stronger than separation.',
         '*c*_{s} 0.24, *c*_{a} 2.0, *a*_{max} 1.0. One flock, no collisions.'],
        ['E', '4 robot-robot', 'The robots almost touch. Separation is too weak against cohesion, and the actual velocity drops to zero while '
         'a robot is blocked.', 'Use set B. No collisions.'],
        ['F', '2 robot-robot', 'About 10 single robots. The radius is too small, so no robot sees another.',
         '*R* 1.0 m with set B. One flock, no collisions.'],
        ['G', '4 robot-robot', 'About 6 groups. Two robots crash side-on and neither can see the other, so no rule pushes them apart. '
         'One pair stays stuck until the end.', 'Use set B, which has FOV 270°. One flock, no collisions.'],
        ['H', '19 robot-robot', 'One flock, but crowded. Separation is divided by the number of neighbours, so each of 29 neighbours pushes '
         'about a third as hard as each of 9.', '*c*_{s} 0.4, *R* 2.0 m, *a*_{max} 1.0, start radius 2 m. One flock, no collisions.'],
        ['I', '1 robot-robot, 1 wall', 'The flock circles the small room. The walls are always near, so there is little room to turn.',
         'Set B on this map. One flock, no collisions.'],
        ['J', '2 robot-robot', 'One flock, but the tight corridors squeeze it.', 'Set B with *R* 2.0 m. One flock, no collisions.'],
    ]
    c.table('lab1res', 'What happened in each Lab 1 set, and the fix.', ['Set', 'Collisions', 'What happened and why', 'Fix and result'], rows,
            [0.9, 2.2, 8.3, 5.6], align=['c', 'l', 'l', 'l'], size=8.2)

    # ------------------------------------------------------------------ separation
    c.heading(2, 'lab1sep', 'Separation (sets A, B and E)')
    c.p('Separation sets the smallest spacing in the flock. In set A (*c*_{s} = 0.06) two robots touched while the start circle '
        'closed. Raising *c*_{s} to 0.12 and *a*_{max} to 1.0 (set B) removed the contact. We changed two things at once there, so '
        'this test cannot say how much each one helped. {fig:setB} shows robot 0 in set B. The actual velocity follows the command '
        'for the whole run. The separation and cohesion accelerations are about equal and opposite, around 0.2 m/s², so their sum '
        'stays close to zero. This is the balance that gives a stable spacing.')
    pair(c, 'setB', 'set_B', 0, 'Set B, robot 0. Left: commanded and actual velocity. Right: acceleration of each rule and the total.')
    c.p('In set E, *c*_{s} is almost zero (0.005), and cohesion wins. There were four collisions. {fig:setE} shows why the '
        'robot cannot move: its actual velocity is zero at about 4 to 10 s and again at about 13 to 18 s, although the command '
        'goes on, because it is pressed against other robots. The separation acceleration is too small to push it free.')
    pair(c, 'setE', 'set_E', 2, 'Set E (low separation), robot 2. The actual velocity drops to zero while the command continues.')

    # ------------------------------------------------------------------ alignment and cohesion
    c.heading(2, 'lab1align', 'Alignment and cohesion (sets C and D)')
    c.p('Without alignment (set C, *c*_{a} = 0) the robots do not agree on a direction. We saw 2 to 3 groups and two collisions. '
        '{fig:setC} shows it for one robot: the velocity swings between about -0.3 and 0.3 m/s all the time, because only separation '
        'and cohesion act on it, and nothing smooths their changes. With *c*_{a} = 0.5 and the other values of set B, one flock '
        'formed and there were no collisions.')
    pair(c, 'setC', 'set_C', 0, 'Set C (no alignment), robot 0. The velocity swings and the accelerations of separation and cohesion are large.')
    c.p('Too much cohesion (set D, *c*_{c} = 2.0) pulls the robots together harder than separation can push them apart. In '
        '{fig:setD} the cohesion and separation accelerations are 0.5 to 1 m/s², several times larger than the 0.2 m/s² of set B, and almost '
        'cancel. The flock is therefore held together by two large forces that nearly cancel, which makes it tight, and one pair '
        'of robots touched. Raising separation to 0.24 and alignment to 2.0 gave one flock with no collisions, so separation has '
        'to grow with cohesion.')
    pair(c, 'setD', 'set_D', 0, 'Set D (high cohesion), robot 0. Separation and cohesion are large and opposite.')

    # ------------------------------------------------------------------ radius and FOV
    c.heading(2, 'lab1view', 'Neighbour radius and field of view (sets F and G)')
    c.p('The radius and the FOV decide how much each robot knows, and the flock breaks up when they are too small. On the start circle '
        'the distance between neighbours is 0.62 m, so with *R* = 0.4 m (set F) no robot sees another one at the start. We got about ten '
        'single robots. {fig:setF} shows that after the first seconds the velocity of the robot is almost constant and its '
        'accelerations are zero, because it has no neighbours. At about 50 s it meets another robot, the separation acceleration '
        'jumps to about 10 m/s², and then it is quiet again. *R* = 1.0 m (set B) fixed this.')
    pair(c, 'setF', 'set_F', 2, 'Set F (small radius), robot 2. Almost no acceleration, except one spike when it meets a robot.')
    c.p('With an FOV of 90° (set G) a robot sees only a narrow cone in front of it. We got about six groups and four collisions. '
        'Two robots that meet side-on do not see each other, so no rule pushes them apart. In {fig:setG} the robot is commanded '
        'to move from 1.7 s on, but it stands still, and all its accelerations are zero after one spike, because it sees nobody. '
        'One pair stayed stuck until the end. The 270° of set B has a blind spot behind the robot, and it was enough.')
    pair(c, 'setG', 'set_G', 1, 'Set G (FOV 90°), robot 1. It is commanded to move but is stuck, and sees no neighbour.')

    # ------------------------------------------------------------------ number of robots, map
    c.heading(2, 'lab1many', 'Number of robots, map size and obstacles (sets H, I and J)')
    c.p('With 30 robots (set H) the flock formed, but it was crowded and there were 19 collisions. Separation is divided by the number '
        'of neighbours, so with 29 neighbours each one pushes with about a third of the strength it has with 9. Raising *c*_{s} to 0.4, '
        'the radius to 2.0 m and the start radius to 2 m gave no collisions. {fig:setH} shows that robot 13 has large accelerations '
        'in the first seconds, up to about 2 m/s², while the crowd sorts itself out, and is calm afterwards.')
    pair(c, 'setH', 'set_H', 13, 'Set H (30 robots), robot 13. Large accelerations at the start, calm later.')
    c.p('On the small 3×3 map (set I) the flock circles the room and has to turn at every wall. One robot touched a wall and one '
        'touched another robot. On the hard maze (set J) the flock stayed in one piece, but the narrow corridors squeezed it, and two robots '
        'touched. Set B with a radius of 2.0 m removed the collisions on this map. This is why the hard maze needs *R* = 2.0 m in Lab 2 as well.')

    # ------------------------------------------------------------------ summary
    c.heading(2, 'lab1sum', 'What each parameter does')
    c.p('Separation and cohesion work against each other, and their balance sets the spacing. Alignment sets how well the robots agree '
        'on a direction. The radius and the FOV set how much each robot knows, and too little of either breaks the flock into groups. '
        'More robots need more separation and a larger radius. We used set B (*c*_{s} 0.12, *a*_{max} 1.0) as the starting point for Lab 2.')
