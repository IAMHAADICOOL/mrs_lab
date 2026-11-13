from rlib import extract_function

SRC = '/home/haadi/University_of_Zagreb/mrs_ws/src/reynolds_flocking/reynolds_flocking/'


def build(c):
    c.heading(1, 'code', 'Key parts of the code')
    c.p('The control code is in the package `reynolds_flocking`, in five files: `reynolds_rules.py` (neighbours and the three rules), '
        '`obstacle_avoidance.py` (the map and both avoidance methods), `navigation.py` (goal rule and path field), `flocking_node.py` '
        '(the ROS node that ties everything together) and `plot_flocking.py` (the plots). The listings below are copied from the files, with '
        'comments and docstrings removed to save space.')

    c.heading(2, 'codestep', 'Speed limits')
    c.p('One control step is the sequence in {sec:step}: `compute_robot` in `flocking_node.py` finds the neighbours, calls the rule '
        'functions below, adds the accelerations and updates the velocity. The function `limit_speed` then keeps the speed between the '
        'minimum and the maximum. It uses `min_speed_scale`, which is 0 near the goal, so that the robots can stop there ({sec:goal}). '
        'If the speed is exactly zero, it uses the last heading.')
    c.listing('limit', '`limit_speed` in `flocking_node.py`.', extract_function(SRC + 'flocking_node.py', 'limit_speed'))

    c.heading(2, 'codesep', 'Separation')
    c.p('{eq:sep} in code. Each neighbour adds a vector that points to it and is divided by the distance raised to the power *p*, '
        'and the minus sign at the end turns it into a push away. The distance is never smaller than 1 cm, to avoid a division by zero.')
    c.listing('sep', '`separation_rule` in `reynolds_rules.py`.', extract_function(SRC + 'reynolds_rules.py', 'separation_rule'))

    c.heading(2, 'codesteer', 'Steer to avoid')
    c.p('`free_distance` (not shown) walks along a direction through the tube and returns how far it gets before a wall. The function '
        'below first checks the heading. If the tube is not free, it turns the direction by 20°, 40°, ... to the left and the right '
        'until it finds a free one, and returns an acceleration from the heading towards it, scaled by the squared urgency ({eq:steer}).')
    c.listing('steer', '`steer_to_avoid` in `obstacle_avoidance.py`.', extract_function(SRC + 'obstacle_avoidance.py', 'steer_to_avoid'))

    c.heading(2, 'codegoal', 'Goal rule')
    c.p('The desired speed is the maximum speed, scaled down inside the slow radius and set to zero inside the stop radius. The acceleration '
        'is the weight times the difference between the desired and the current velocity ({eq:goal}).')
    c.listing('goal', '`arrival_factor` and `goal_rule` in `navigation.py`.',
              extract_function(SRC + 'navigation.py', 'arrival_factor') + [''] + extract_function(SRC + 'navigation.py', 'goal_rule'))

    c.heading(2, 'codepath', 'Path field')
    c.p('The first listing is the flood from the goal ({eq:cost}). The heap always gives the cell with the lowest cost, an older longer '
        'entry for the same cell is skipped, and a neighbour is updated when the new route to it is cheaper. A diagonal step may not cut '
        'a wall corner, and cells near a wall cost more. The second listing is what a robot does each tick: it reads the number of its cell, '
        'finds the lowest neighbour cell and aims at its centre.')
    c.listing('dijkstra', 'The flood from the goal in `PathField.__init__` (`navigation.py`).',
              extract_function(SRC + 'navigation.py', '__init__', start_marker='self.cost = [NOT_REACHABLE]'))
    c.listing('lowest', '`distance_and_direction` in `PathField`. `lowest_neighbour` returns the neighbouring cell with the lowest cost, '
              'skipping diagonal steps that would cut a wall corner.',
              extract_function(SRC + 'navigation.py', 'distance_and_direction'))
