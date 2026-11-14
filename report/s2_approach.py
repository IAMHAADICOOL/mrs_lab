PLOTS = '/home/haadi/University_of_Zagreb/mrs_ws/flocking_logs/plots/report/'


def build(c):
    c.heading(1, 'approach', 'Approach and implementation')

    # ------------------------------------------------------------------ one control step
    c.heading(2, 'step', 'One control step')
    c.p('On every tick the node does the following for each robot *i*. It finds the neighbours *N*_{i} ({sec:nbr}), computes the '
        'accelerations of the three Reynolds rules ({sec:rules}), an obstacle acceleration ({sec:obstacle}) and, when a goal '
        'exists, a goal acceleration ({sec:goal}). It adds them up and shrinks the sum if it is longer than the largest '
        'allowed acceleration. It then changes the commanded velocity by a small step and limits the speed ({sec:limits}).',
        keep_next=True)
    c.equation('total', r'\mathbf{a}_i=\mathbf{a}^{\mathrm{sep}}_i+\mathbf{a}^{\mathrm{ali}}_i+\mathbf{a}^{\mathrm{coh}}_i'
                        r'+\mathbf{a}^{\mathrm{obs}}_i+\mathbf{a}^{\mathrm{goal}}_i,\qquad |\mathbf{a}_i|\leq a_{\max}')
    c.equation('vel', r'\mathbf{v}_i(t+\Delta t)=\mathbf{v}_i(t)+\mathbf{a}_i\,\Delta t,\qquad \Delta t=0.05\ \mathrm{s}')
    c.p('The velocity is built up from accelerations and not set directly, so it changes smoothly, and the limit on the '
        'acceleration acts like the limit of a real motor. All robots are computed from the same snapshot of positions, '
        'and the new velocities are sent only after all of them are known, so the order of the robots does not matter.')
    c.p('We add the rules, each with its own weight (the "strength parameter" method from the lecture). The code also has a '
        'priority mode, where the most important rule takes what it needs from the acceleration budget first. On the empty '
        'map it behaved like the weighted sum, so every result in this report uses the weighted sum.')

    # ------------------------------------------------------------------ neighbourhood
    c.heading(2, 'nbr', 'Neighbourhood')
    c.p('Robot *j* is a neighbour of robot *i* when it is at most *R* away (the neighbour radius) and inside the field of '
        'view (FOV) of *i*. The field of view is a cone around the direction of travel. Because the robots are omnidirectional, '
        'the direction of travel is simply the direction of the commanded velocity. With an FOV of 360° the robot sees all '
        'around. The Lab 1 sets use *R* = 1 m and, in most of them, an FOV of 270° (a blind spot behind the robot). '
        'Lab 2 uses 360°, which the exercise allows.')

    # ------------------------------------------------------------------ the three rules
    c.heading(2, 'rules', 'The three Reynolds rules')
    c.p('All three rules use only the neighbours, and each is divided by their number |*N*_{i}|, so a robot with many '
        'neighbours is not pushed harder than one with few.', keep_next=True)
    c.equation('sep', r'\mathbf{a}^{\mathrm{sep}}_i=-\frac{c_s}{|N_i|}\sum_{j\in N_i}'
                      r'\frac{\mathbf{x}_j-\mathbf{x}_i}{|\mathbf{x}_j-\mathbf{x}_i|^{\,p}}')
    c.equation('ali', r'\mathbf{a}^{\mathrm{ali}}_i=c_a\left(\frac{1}{|N_i|}\sum_{j\in N_i}\mathbf{v}_j-\mathbf{v}_i\right)')
    c.equation('coh', r'\mathbf{a}^{\mathrm{coh}}_i=c_c\left(\frac{1}{|N_i|}\sum_{j\in N_i}\mathbf{x}_j-\mathbf{x}_i\right)')
    c.p('**Separation** ({eq:sep}) pushes the robot away from each neighbour, and the push grows as the neighbour gets closer. '
        'The lecture uses *p* = 2, so the push of one neighbour is 1/*d*. We use *p* = 3, so the push is 1/*d*² and rises '
        'faster when two robots are about to touch. We chose this in our first test runs, and it is the same in every set in this '
        'report. **Alignment** ({eq:ali}) accelerates the robot towards the average velocity of its neighbours, using their '
        'measured velocity. **Cohesion** ({eq:coh}) accelerates it towards the centre of its neighbours. Separation and '
        'cohesion work against each other, and their balance sets the spacing of the flock. Alignment makes the robots '
        'agree on a direction.')

    # ------------------------------------------------------------------ speed limits
    c.heading(2, 'limits', 'Speed limits and what keeps the swarm moving')
    c.p('The commanded speed is kept between *v*_{min} = 0.15 m/s and *v*_{max} = 0.3 m/s, and the acceleration below *a*_{max} = 1 m/s². '
        'The minimum speed is needed because the three rules only change the velocity of a robot relative to its neighbours: a '
        'swarm that starts at rest would spread out a little and then stand still. Each robot therefore starts with a velocity '
        'of 0.15 m/s in a random direction (the random generator has a fixed seed, so a run can be repeated), and the minimum '
        'speed means the swarm never stops, like a flock of birds. Near a goal the minimum speed is switched off ({sec:goal}).')

    # ------------------------------------------------------------------ obstacle avoidance
    c.heading(2, 'obstacle', 'Obstacle avoidance')
    c.p('The robots know the obstacles only from the map on `/map`. It is a grid of 5 cm cells, a cell with value 50 or more is a '
        'wall, and everything outside the map counts as a wall. We implemented both methods from the lecture, and `steer` is the '
        'default.')
    c.p('**Steer to avoid.** The robot looks ahead along its heading through a tube of half-width *clearance* = 0.15 m and length '
        '*L* = 1.2 m ({fig:steer}a). The tube is pointed at the robot and widens to full width, so a wall right beside the robot does '
        'not block every direction. If the tube is free, nothing happens. If it hits a wall at distance *d*_{ahead}, the robot tries '
        'directions turned by 20°, 40°, ... to the left and to the right, and takes the first one whose tube is free. It accelerates '
        'from its current heading towards that direction. The push is weak for a far wall and strong for a near one, because it '
        'grows with the square of how close the wall is ({fig:strength}, right). *e*_{free} and *e*_{head} in {eq:steer} are the unit '
        'vectors of the free direction and of the current heading.',
        keep_next=True)
    c.equation('steer', r'\mathbf{a}^{\mathrm{steer}}_i=c_o\left(1-\frac{d_{\mathrm{ahead}}}{L}\right)^{2}'
                        r'\frac{\mathbf{e}_{\mathrm{free}}-\mathbf{e}_{\mathrm{head}}}{|\mathbf{e}_{\mathrm{free}}-\mathbf{e}_{\mathrm{head}}|},\qquad '
                        r'\mathbf{a}^{\mathrm{touch}}_i=c_o\left(1-\frac{d}{d_{\mathrm{touch}}}\right)\frac{\mathbf{x}_i-\mathbf{x}_{\mathrm{wall}}}{d}')
    c.figure('steer', PLOTS + 'section2/steer_and_touch.png',
             'Steer to avoid and the touch sensor, computed with our `steer_to_avoid` and `touch_sensor` functions for a robot heading along '
             'the x axis. (a) A wall in front: the tubes at 0° and ±20° hit it (red), the tube at +40° is free (green), so the robot '
             'accelerates to the left. (b) A wall at the side: the tube is free, so the steering acceleration is zero, but the wall is inside '
             'the touch distance and the sensor pushes the robot away from it.', width_cm=17.0)
    c.p('**Touch sensor.** The tube only looks forward and is narrow, so it cannot see some walls ({fig:steer}b). One is a wall at the side '
        'of the robot: in the figure it is 0.22 m away, but the tube is only 0.15 m wide on each side, so the tube is free and the '
        'steering acceleration is zero. Others are a wall behind the robot, and a wall that the other rules have pushed the robot towards, '
        'for example separation from a neighbour. The touch sensor covers these cases. It takes the nearest wall point within '
        '*d*_{touch} = 0.3 m, in any direction, and pushes the robot straight away from it, with a strength that falls from *c*_{o} at '
        'the wall to zero at 0.3 m ({eq:steer}, right part). The two parts do different jobs. The tube looks 1.2 m ahead and can turn the '
        'robot, but only forwards. The sensor works all around the robot, but it can only push away, so on its own it would only brake a '
        'robot that heads straight at a wall, which is the weak point of the force field below. In our parameter tests ({tab:tuning}), '
        'a longer touch distance alone kept the robots further from the walls.')
    c.p('**Force field.** Only the nearest wall point acts. It pushes the robot away with a strength that is zero at the wall, '
        'peaks at the distance *w* (the field width) and fades out, and the code only looks up to 3*w*. The curve is the bump-shaped '
        'one from the lecture ({fig:strength}, left). Its known weak points are that it also acts on walls the robot has already '
        'passed, and that a robot heading straight at a wall is only slowed down, not turned.', keep_next=True)
    c.equation('field', r'\mathbf{a}^{\mathrm{field}}_i=c_o\,\frac{d}{w}\,e^{\frac{1}{2}\left(1-(d/w)^{2}\right)}\,'
                        r'\frac{\mathbf{x}_i-\mathbf{x}_{\mathrm{wall}}}{d},\qquad d\leq 3w')
    c.figure('strength', PLOTS + 'section2/avoidance_strength.png',
             'Strength of the avoidance acceleration against distance to the wall, for the force field (left) and for steer to '
             'avoid (right).', width_cm=16.0)
    c.p('We kept `steer` as the default, because it only reacts to walls in front of the robot and it turns the robot instead of '
        'braking it. Both methods are compared on all maps in {sec:steerfield}.')

    # ------------------------------------------------------------------ goal
    c.heading(2, 'goal', 'Navigation to a goal')
    c.p('The goal is a point given on `/goal_pose` (the *2D Goal Pose* button in RViz). It is ignored if it lies inside a wall. '
        'Every robot gets the same goal, and each one computes its own acceleration towards it. The robot wants to drive at full '
        'speed when it is far away, and at a speed that falls in proportion to the distance *d* once it is inside *r*_{slow} = 1.5 m '
        '({fig:arrival}). The goal acceleration is the difference between this desired velocity and the current one.',
        keep_next=True)
    c.equation('goal', r'\mathbf{a}^{\mathrm{goal}}_i=c_g\left(\mathbf{v}_{\mathrm{des}}-\mathbf{v}_i\right),\qquad '
                       r'\mathbf{v}_{\mathrm{des}}=v_{\max}\,\min\left(1,\frac{d}{r_{\mathrm{slow}}}\right)\hat{\mathbf{u}}')
    c.figure('arrival', PLOTS + 'section2/arrival_rule.png',
             'Desired speed against the distance to the goal. Inside *r*_{stop} = 0.1 m the desired speed is zero.', width_cm=9.0)
    c.p('Inside *r*_{slow} the minimum speed is switched off. Without this, the 0.15 m/s floor would keep every robot moving '
        'through the goal, and the swarm could never stop. The robots do not all fit inside *r*_{stop} = 0.1 m, because separation '
        'keeps them 0.3 m apart. They stop because the small pull towards the goal is balanced by separation from the robots '
        'around them, so *r*_{stop} had no visible effect in the runs we checked. Changing it to 0.05 m or 0.2 m on the empty map did not change the result.')
    c.p('What is left is how to get the distance *d* and the unit direction **û**. We implemented two ways, selected by `goal_mode`.')
    c.p('**Straight mode** uses the straight line from the robot to the goal. It needs no map, but a wall between the robot and '
        'the goal is a local minimum: the pull points into the wall and the robot stays there ({fig:fields}, left).')
    c.p('**Path mode** uses the walking distance. When a goal arrives, we compute the walking distance from the goal to every free '
        'cell of the map with Dijkstra\'s algorithm (Dijkstra, 1959), as in {eq:cost}. A step goes to one of the 8 neighbouring cells, '
        'and a diagonal step costs √2 times more. A diagonal step is not allowed if it would cut the corner of a wall. The factor '
        '*κ* is 4 for a cell within `wall_margin` = 0.2 m of a wall and 1 elsewhere, so a route stays away from walls when there is '
        'room. The whole computation takes about 0.1 s and is done once per goal.', keep_next=True)
    c.equation('cost', r'C(\mathrm{goal})=0,\qquad C(n)=\min_{m\ \in\ \mathrm{neighbours}(n)}\left[\,C(m)+\kappa_n\,|\mathbf{x}_n-\mathbf{x}_m|\,\right]')
    c.p('Each robot then reads the number of its own cell as *d*, and the direction **û** points from the robot to the centre of '
        'the neighbour cell with the lowest number. No path is stored for any robot. The route comes from always going downhill, '
        'and since the goal is the only lowest point, there are no local minima ({fig:fields}, right). If a robot is in a cell '
        'without a number (inside a wall), it uses the straight line for that one tick. A goal that no robot can reach is '
        'ignored, with a warning.')
    c.figure('fields', PLOTS + 'section2/straight_vs_path_field.png',
             'Distance field of the simple maze for a goal behind the lower wall. In straight mode (left) the lowest neighbour is '
             'on the other side of the wall. In path mode (right) the numbers flow around the end of the wall, and the black line '
             'is the downhill route from the centre of the start circle.', width_cm=15.0)
    c.placeholder_figure('rviz_heat', 'RViz on the simple maze after setting the goal: the PathField heat map, the planned route and the goal markers '
                         '(goal and the two circles for slow and stop radius) must be visible.',
                         'The same field and route as seen in RViz while the program runs.',
                         'Crop to the RViz map area, about 12 cm wide.')

    # ------------------------------------------------------------------ parameter table
    c.heading(2, 'params', 'Parameter values')
    c.p('{tab:params} lists the values used in Lab 2. Lab 1 used different values, which are listed with the results in '
        '{sec:lab1sets}. The values come from the Lab 1 tests (Reynolds weights, radius, FOV) and from the tests in '
        '{sec:tuning} (obstacle and goal settings).', keep_next=True)
    rows = [
        ['Control rate', '20 Hz', 'Speed limits *v*_{min}, *v*_{max}', '0.15, 0.3 m/s'],
        ['Neighbour radius *R*', '1.0 m (2.0 m hard maze)', 'Maximum acceleration *a*_{max}', '1.0 m/s²'],
        ['Field of view', '360°', 'Separation weight *c*_{s}, power *p*', '0.12, 3'],
        ['Alignment weight *c*_{a}', '1.0', 'Cohesion weight *c*_{c}', '0.65'],
        ['Steer: look-ahead *L*, clearance', '1.2 m, 0.15 m', 'Steer: touch distance', '0.3 m'],
        ['Obstacle weight *c*_{o}', '1.0', 'Force field width *w*', '0.15 m (0.10 m hard maze)'],
        ['Goal weight *c*_{g}', '1.0 1/s', 'Slow radius, stop radius', '1.5 m, 0.1 m'],
        ['Path mode wall margin', '0.2 m', 'Random seed, number of robots', '42, 10'],
    ]
    c.table('params', 'Parameters used in all Lab 2 runs.', ['Parameter', 'Value', 'Parameter', 'Value'], rows,
            [4.6, 3.9, 4.6, 3.9])
