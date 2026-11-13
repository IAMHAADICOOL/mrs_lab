def build(c):
    c.heading(1, 'conclusion', 'Conclusion')
    c.p('We built a controller in which ten robots flock with local rules only, avoid walls, and drive to a goal and stop there. The '
        'Lab 1 tests showed that the swarm depends on balance: separation against cohesion sets the spacing, alignment gives a common '
        'direction, and the radius and field of view must be large enough for the robots to see each other. Too weak a separation gave '
        'collisions, too small a radius or field of view split the swarm into groups, and more robots needed a stronger separation.')
    c.p('The Lab 2 tests showed that the goal rule works on all four maps when the distance to the goal is the walking distance. In path mode '
        'the swarm reached the goal on every map, stopped, stayed in one group, and had no contact with a wall or another robot. In straight '
        'mode it got stuck at the walls of both mazes, so the extra work of the path field is needed. Steer to avoid and the force field both '
        'worked, with similar times. The force field kept more distance from the walls on two maps, but steer turned the flock smoothly at walls in Lab 1 and '
        'worked as well here, so we kept steer as the default.')
    c.p('There are limits to what we showed. Most Lab 2 numbers come from one run per setting and one goal per map, and Stage is not '
        'deterministic, so the times are accurate to a few seconds at best. We did not test other goals, other numbers of robots in the '
        'mazes, or a goal that changes during a run. Without a goal, part of the swarm can drift out of sight of the others and the swarm '
        'splits, because the cohesion rule cannot pull back a robot that nobody sees; this happened in 4 of 18 of our force-field runs without a '
        'goal. With a goal, every swarm came back together. The robots also read walls from the map and not from sensors, so the look-ahead tube '
        'and the touch sensor are emulated. A real robot would need range sensors or a map.')
    c.p('Possible next steps are to replace the emulated sensors with range measurements, to repeat each test on several seeds and goals '
        'so that the numbers can be averaged, and to send new goals while the swarm is moving. The code already accepts a new goal at any time.')

    c.unnumbered_heading('References')
    refs = [
        'Reynolds, C. W. (1987). Flocks, herds and schools: a distributed behavioral model. *ACM SIGGRAPH Computer Graphics*, 21(4), 25-34.',
        'Dijkstra, E. W. (1959). A note on two problems in connexion with graphs. *Numerische Mathematik*, 1, 269-271.',
        'Gerkey, B. P., Vaughan, R. T., and Howard, A. (2003). The Player/Stage project: tools for multi-robot and distributed sensor systems. '
        '*Proceedings of the 11th International Conference on Advanced Robotics (ICAR)*, 317-323.',
        'Multi-Robot Systems, AY 2026-2027, University of Zagreb. Lecture slides on flocking and obstacle avoidance, and the descriptions of '
        'laboratory exercises 1 and 2.',
    ]
    for i, r in enumerate(refs, 1):
        c.p(f'[{i}]  {r}', size=9, space_after=2)
