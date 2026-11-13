def build(c):
    c.heading(1, 'video', 'Video of the simulation')
    c.p('The video shows the swarm in Stage and in RViz on the four Lab 2 maps. Stage shows the robots moving, and RViz shows the '
        'PathField heat map, the planned route, the goal and the path of every robot. In every part the goal is given with the '
        '*2D Goal Pose* button in RViz.')
    c.p('**Video link:** [add the link here]')
    rows = [
        ['[00:00]', 'Empty map: start, goal given, the swarm flocks to the goal and stops.'],
        ['[00:00]', 'Test map: the swarm passes the obstacles on the way to the goal.'],
        ['[00:00]', 'Simple maze: the goal is behind a wall. RViz shows the heat map and the route, and the swarm goes around the end of the wall.'],
        ['[00:00]', 'Hard maze: the swarm follows the corridors to the goal (neighbour radius 2 m).'],
        ['[00:00]', 'Straight mode in the simple maze: the swarm gets stuck against the wall (for comparison with path mode).'],
    ]
    c.table('video', 'Contents of the video. Fill in the start time of each part when the video is final.', ['Time', 'What is shown'], rows,
            [2.2, 14.8], align=['c', 'l'])
