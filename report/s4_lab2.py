import re

PLOTS = '/home/haadi/University_of_Zagreb/mrs_ws/flocking_logs/plots/report/'
LAB2 = PLOTS + 'lab2/'


def metrics():
    d = {}
    for ln in open(LAB2 + 'metrics_all_runs.txt'):
        ln = ln.strip()
        m0 = re.match(r'(rep65_[a-z0-9_]+?(?:steer|field))', ln)
        if not m0:
            continue
        g = {}
        g['one'] = float(re.search(r'one group\s+([\d.]+)%', ln).group(1))
        m = re.search(r'robot hits (\d+) \(min ([\d.]+) m\)', ln)
        g['rhits'] = int(m.group(1))
        m = re.search(r'wall hits (\d+) \(([\d.]+) s, (\d+) robots, min clear ([\d.]+) m\)', ln)
        g['whits'], g['minwall'] = int(m.group(1)), float(m.group(4))
        m = re.search(r'GOAL end ([\d.]+) m, reach (-|\d+) ?s?', ln)
        g['end'] = float(m.group(1))
        g['reach'] = None if m.group(2) == '-' else int(m.group(2))
        g['near'] = int(re.search(r'within 1 m: (\d+)/', ln).group(1))
        g['far'] = float(re.search(r'farthest robot ([\d.]+) m', ln).group(1))
        d[m0.group(1)[len('rep65_'):]] = g
    return d


def img(run, name):
    return f'{LAB2}{run}/{name}.png'


def build(c):
    m = metrics()
    s = lambda k: m[k + '_path_steer']       # noqa: E731
    f = lambda k: m[k + '_path_field']       # noqa: E731
    st = lambda k: m[k + '_straight_steer']  # noqa: E731

    c.heading(1, 'lab2', 'Lab 2: maps and obstacles')

    # ------------------------------------------------------------------ setup
    c.heading(2, 'lab2setup', 'Test setup')
    c.p('We ran the swarm on four maps: the empty map, the test map, the simple maze and the hard maze ({fig:maps}). In every run ten '
        'robots start on a circle, and the goal is sent 3 s after the program has received the map. {tab:lab2setup} lists the start circle, '
        'the goal and the length of the route on each map. The goals are placed so that the route is long and, in the mazes, indirect. '
        'In the simple maze the goal is only 2.6 m from the start in a straight line, but it is behind a wall, so the swarm has to go to '
        'the end of the wall and come back, which is 6.8 m. In the hard maze the swarm has to find its way through the corridors.',
        keep_next=True)
    rows = [
        ['Empty', '(0, 0), 1.0 m', '(3.5, 3.5)', '4.95 m', '4.95 m', '1.0 m'],
        ['Test', '(0, 0), 0.6 m', '(3.5, -3.5)', '4.95 m', '5.21 m', '1.0 m'],
        ['Simple maze', '(-2.5, -1.2), 0.6 m', '(-2.5, -3.8)', '2.60 m', '6.79 m', '1.0 m'],
        ['Hard maze', '(-1.5, 0), 0.6 m', '(3.5, -3.5)', '6.10 m', '7.94 m', '2.0 m'],
    ]
    c.table('lab2setup', 'Start circle (centre and radius), goal, and the length of the route from the centre of the start circle '
            '(straight line and the downhill route of path mode).',
            ['Map', 'Start circle', 'Goal', 'Straight line', 'Route', 'Radius *R*'], rows, [2.6, 3.8, 2.6, 2.6, 2.4, 2.2],
            align=['l', 'c', 'c', 'c', 'c', 'c'])
    c.p('The FOV is 360°, and the other values are in {tab:params}. One of them differs from Lab 1: the cohesion weight is 0.65 instead '
        'of 0.5. We raised it after robots drifted away from the flock on the simple maze when there was no goal. We then checked it on '
        '12 runs on that map without a goal. With steer, the swarm split in 2 of 3 seeds at 0.5 and in 1 of 3 at 0.65. With the force '
        'field, it did not split at 0.5 and had a short split in 1 of 3 seeds at 0.65. So the change helps a little with steer and not '
        'with the field. The tests in {sec:tuning} were made at 0.5 and the runs below at 0.65, and times differ by 3 to 10 s between the '
        'two, which is inside the run-to-run noise we measured there.')
    c.p('Every figure in this section comes from one run with random seed 42. Stage is not deterministic, so a repeated run gives slightly '
        'different times.')

    # ------------------------------------------------------------------ tuning
    c.heading(2, 'tuning', 'How the obstacle and goal parameters were chosen')
    c.p('We started from the Lab 1 values and changed one parameter at a time on the three maps with obstacles, running each change once '
        'with seed 42 and comparing it with a baseline of three seeds. The same settings give different times from run to run, for example '
        '21 to 28 s on the test map and 41 to 61 s on the hard maze with our first steer values. We therefore accepted a change only if it '
        'removed a contact, beat the baseline by more than this spread, or helped in every seed. Candidates that passed were repeated on '
        'two more seeds. This study has about 85 runs. {tab:tuning} lists what mattered.', keep_next=True)
    rows = [
        ['Look-ahead 0.8 to 1.2 m and touch distance 0.2 to 0.3 m, together (steer)',
         'Closest wall 0.13 to 0.18 m (was 0.08 to 0.12 m), one group 100% in all 6 runs (2 seeds, 3 maps), times equal or better', 'Adopted'],
        ['Touch distance 0.2 to 0.3 m, alone (steer)', 'Closest wall 0.13 to 0.18 m on all three maps (was 0.08 to 0.12 m), times about equal',
         'Part of the adopted pair'],
        ['Clearance 0.15 to 0.20 m', 'One wall contact on the test map', 'Rejected'],
        ['Obstacle weight 1 to 2', 'Steer: no clear gain. Field: wall distance +8 cm, but 3 to 4 s slower', 'Kept 1.0'],
        ['Neighbour radius 1 to 2 m (steer, test and simple map)', 'Test: one wall contact. Simple: swarm split for part of the run, closest wall 0.05 m',
         'Kept 1.0; the hard maze keeps 2.0'],
        ['Wall margin 0.3 m, slow radius 1.0 m', 'No change in time or wall distance', 'Kept 0.2 m and 1.5 m'],
        ['Goal weight 2.0, slow radius 1.0 or 2.0 m, stop radius 0.05 or 0.2 m (empty map)', 'Times 21 to 25 s against 24 s, same end distance', 'Kept'],
        ['Field width 0.15 to 0.10 m', 'Hard maze: 34 to 38 s against 45 to 48 s, wall distance 0.18 m (was 0.13 m). Test and simple: same time, thinner margin',
         '0.10 m on the hard maze only'],
        ['Field width 0.20 m, and 0.25 m in an early test', '0.20 m: slower. 0.25 m: the swarm stopped 0.44 m short of a goal that was 0.45 m from a wall', 'Rejected'],
    ]
    c.table('tuning', 'The main trials for the obstacle and goal parameters, and what we decided.',
            ['Change', 'Result', 'Decision'], rows, [6.0, 8.0, 3.0], size=8.2)
    c.p('The values are nearly the same on all maps. The hard maze differs in two ways. It needs *R* = 2.0 m. In Lab 1 (set J) the corridors squeezed the flock at *R* = 1 m, and our earlier '
        'notes say that the swarm can split on this map at 1 m, because the walls keep robots apart and they lose sight of each other. It also does better with a '
        'thinner force field. The start circle is limited by the distance from its points to the walls. With a radius of 0.6 m the nearest '
        'start point is at least 0.23 m from a wall on all maps. A radius of 1.0 m would leave only 0.08 m on the hard maze, and 0.33 m on '
        'the simple maze, so we used 0.6 m there, and 1.0 m on the empty map.')

    # ------------------------------------------------------------------ results on each map
    c.heading(2, 'mapresults', 'Results on the four maps')
    c.p('In the figures below, the left plot shows the paths of the ten robots. Circles mark the start, triangles the end, and the star is '
        'the goal. The right plot shows the distance of the swarm centroid to the goal (top) and the velocity of the centroid (bottom). '
        'The dashed line is the moment the goal was given. All runs use steer to avoid and path mode ({tab:params}).')

    def run_pair(key, run, caption):
        c.figure_row(key, [img(run, 'trajectories_on_map'), img(run, 'centroid_to_goal')], caption, widths_cm=[7.0, 8.1])

    e, t, si, h = s('empty10'), s('test'), s('simple'), s('hard')
    c.heading(3, 'rempty', 'Empty map')
    c.p(f'The swarm drives almost in a straight line to the goal ({{fig:rempty}}). The speed of the centroid rises to about 0.29 m/s within '
        f'a few seconds of the goal and stays there until the swarm is 1.5 m from the goal. Inside the slow radius the speed falls, '
        f'and the swarm stops. The centroid was within 0.3 m of the goal after {e["reach"]} s and ended {e["end"]:.2f} m from it. All ten robots '
        f'stopped within {e["far"]:.2f} m of the goal, spread around it because separation keeps them apart.')
    run_pair('rempty', 'empty10_path_steer', 'Empty map, steer, path mode.')

    c.heading(3, 'rtest', 'Test map')
    c.p(f'On the test map the swarm goes between the obstacles in the lower right and reaches the goal ({{fig:rtest}}). The speed drops a little '
        f'while it passes them. The centroid was within 0.3 m after {t["reach"]} s, which is only 2 s more than on the empty map, although '
        f'the route is 0.26 m longer. The closest a robot came to a wall was {t["minwall"]:.2f} m.')
    run_pair('rtest', 'test_path_steer', 'Test map, steer, path mode.')

    c.heading(3, 'rsimple', 'Simple maze')
    c.p(f'The goal is 2.6 m away in a straight line, but a wall is in the way. In {{fig:rsimple}} the swarm first moves away from the '
        f'goal along the wall, to its end at about x = 0, and then turns back to the goal. This shows in the plot of the distance: it falls, '
        f'rises to about 3.1 m at 20 s, and falls again. The speed of the centroid drops to about 0.11 m/s at the turn. The centroid was within '
        f'0.3 m after {si["reach"]} s and ended {si["end"]:.2f} m from the goal. The closest robot came {si["minwall"]:.2f} m to a wall.')
    run_pair('rsimple', 'simple_path_steer', 'Simple maze, steer, path mode. The swarm goes around the end of the wall.')

    c.heading(3, 'rhard', 'Hard maze')
    c.p(f'The swarm leaves the start area, drives east through the first corridor, turns south at x = 3.5 m, and stops at the goal ({{fig:rhard}}). '
        f'The route is 7.94 m long. The speed is about 0.15 to 0.25 m/s along the corridor and dips at the turn, between 30 and 38 s, where the velocity '
        f'changes from the x direction to the y direction. The centroid was within 0.3 m after {h["reach"]} s and ended {h["end"]:.2f} m from the goal. '
        f'The swarm stayed in one group the whole time, and the closest wall distance was {h["minwall"]:.2f} m.')
    run_pair('rhard', 'hard_path_steer', 'Hard maze, steer, path mode (*R* = 2 m).')
    c.placeholder_figure('rviz_end', 'RViz at the end of a hard maze run: all robots stopped around the goal, with the Path robot_i lines showing the way every robot drove.',
                         'The swarm at the goal in RViz, with the path of every robot.', 'Crop to the RViz map area, about 12 cm wide.')

    # ------------------------------------------------------------------ comparison
    c.heading(2, 'compare', 'Comparison across the maps')
    rows = []
    for label, k, route in (('Empty', 'empty10', '4.95'), ('Test', 'test', '5.21'), ('Simple maze', 'simple', '6.79'), ('Hard maze', 'hard', '7.94')):
        r = s(k)
        rows.append([label, f'{route} m', f'{r["reach"]} s', f'{r["end"]:.2f} m', f'{r["near"]}/10',
                     f'{r["minwall"]:.2f} m' if k != 'empty10' else 'no walls near', f'{r["whits"]} / {r["rhits"]}', f'{r["one"]:.0f}%'])
    c.table('lab2all', 'Results of the four runs (steer, path mode). Contacts are wall / robot-robot. One group is the share of the time that '
            'all ten robots were connected through links of 1 m (2 m on the hard maze).',
            ['Map', 'Route', 'Time to 0.3 m', 'End distance', 'Robots within 1 m', 'Closest wall', 'Contacts', 'One group'], rows,
            [2.4, 1.7, 2.1, 2.1, 2.2, 2.3, 1.9, 2.0], align=['l', 'c', 'c', 'c', 'c', 'c', 'c', 'c'])
    c.p('The swarm reached the goal on every map, with all ten robots within 1 m of it and stopped, and no robot touched a wall or another '
        'robot. The time grows with the length of the route: 20, 22, 32 and 45 s for routes of 4.95, 5.21, 6.79 and 7.94 m. The two mazes '
        'also take longer for each metre, because the swarm slows down at the turns and, in the simple maze, first moves away from the goal. '
        'The closest wall distance is 0.13 m on the three maps with walls. A robot is 7.5 cm wide, so this leaves a gap of about 9 cm. '
        'The final distance of the centroid is 0.02 to 0.03 m, and it does not need to be zero: the ten robots keep about 0.3 m between each '
        'other, so they form a cluster around the goal and not a point on it.')

    # ------------------------------------------------------------------ straight vs path
    c.heading(2, 'straightpath', 'Straight mode and path mode')
    rows = []
    for label, k in (('Test', 'test'), ('Simple maze', 'simple'), ('Hard maze', 'hard')):
        for mode, r in (('straight', st(k)), ('path', s(k))):
            reach = f'{r["reach"]} s' if r['reach'] is not None else 'never'
            rows.append([label, mode, reach, f'{r["end"]:.2f} m', f'{r["near"]}/10', f'{r["whits"]} / {r["rhits"]}'])
    c.table('lab2sp', 'Straight mode against path mode (steer). Contacts are wall / robot-robot.',
            ['Map', 'Mode', 'Time to 0.3 m', 'End distance', 'Robots within 1 m', 'Contacts'], rows, [3.0, 2.4, 3.0, 3.0, 3.2, 2.4],
            align=['l', 'c', 'c', 'c', 'c', 'c'])
    ss, hs = st('simple'), st('hard')
    c.p(f'On the test map there is no wall between the start and the goal, so straight mode works as well as path mode ({st("test")["reach"]} s against {t["reach"]} s). '
        f'In both mazes it fails ({{fig:straight}}). In the simple maze the robots are pulled towards the goal through the wall and stay pressed '
        f'against it; the centroid ended {ss["end"]:.2f} m from the goal and none of the ten robots was within 1 m of it. In the hard maze the swarm '
        f'drives into the wall above the goal; the centroid ended {hs["end"]:.2f} m away and no robot was within 1 m. These are local minima '
        f'of the straight-line distance. Path mode has none, because its field has only one lowest point, the goal ({{fig:fields}}). '
        f'In the two mazes the swarm also loses some of its order: it was one group for about 82% of the time, against 100% in path mode, and '
        f'there were {ss["rhits"] + hs["rhits"]} robot-robot touches.')
    c.figure_row('straight', [img('simple_straight_steer', 'trajectories_on_map'), img('hard_straight_steer', 'trajectories_on_map')],
                 'Straight mode in the simple maze (left) and the hard maze (right). The swarm is stuck against a wall and never reaches the goal.',
                 widths_cm=[7.6, 7.6])

    # ------------------------------------------------------------------ steer vs field
    c.heading(2, 'steerfield', 'Steer to avoid and force field')
    rows = []
    for label, k in (('Empty', 'empty10'), ('Test', 'test'), ('Simple maze', 'simple'), ('Hard maze', 'hard')):
        a, b = s(k), f(k)
        rows.append([label, f'{a["reach"]} s', f'{a["end"]:.2f} m', 'far' if k == 'empty10' else f'{a["minwall"]:.2f} m',
                     f'{b["reach"]} s', f'{b["end"]:.2f} m', 'far' if k == 'empty10' else f'{b["minwall"]:.2f} m'])
    c.table('lab2sf', 'Steer to avoid against the force field (path mode). The field width is 0.15 m, and 0.10 m on the hard maze.',
            ['Map', 'Steer: time', 'Steer: end', 'Steer: closest wall', 'Field: time', 'Field: end', 'Field: closest wall'], rows,
            [2.6, 2.2, 2.2, 2.6, 2.2, 2.2, 3.0], align=['l', 'c', 'c', 'c', 'c', 'c', 'c'])
    c.p(f'Both methods reached the goal on every map without a contact ({{tab:lab2sf}}). The times are close: {s("test")["reach"]} and {f("test")["reach"]} s on the test '
        f'map, {s("simple")["reach"]} and {f("simple")["reach"]} s on the simple maze, and {s("hard")["reach"]} and {f("hard")["reach"]} s on the hard maze. The force field keeps '
        f'more distance from the walls on the test map ({f("test")["minwall"]:.2f} m against {s("test")["minwall"]:.2f} m) and on the simple maze '
        f'({f("simple")["minwall"]:.2f} m against {s("simple")["minwall"]:.2f} m). A likely reason is that the field starts to push from 0.45 m '
        f'away, while steer only reacts to a wall that the tube hits. We also saw the weak points that the lecture describes. In an early Lab 1 '
        f'test on the empty map, the field made the flock reverse at a corner instead of turning along the wall. And with a field width of '
        f'0.25 m, the field pushed back against the goal and the swarm stopped 0.44 m short of a goal near a wall ({{sec:tuning}}).')
    c.p('We keep steer to avoid as the default. It performed as well as the field in these runs, and in Lab 1 it turned '
        'the flock smoothly at the walls. The force field gives a larger distance to the walls on two '
        'of the maps and was faster on the hard maze with the thinner field, so it is a good second choice.')
