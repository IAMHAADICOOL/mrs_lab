# Lab 4, Assignment 1: Rendezvous with consensus

This guide explains how to run Assignment 1, how it works, and what every file does.
It covers Assignment 1 only. The other assignments are in [GUIDE_A2.md](GUIDE_A2.md), [GUIDE_A3.md](GUIDE_A3.md) and
[GUIDE_A4.md](GUIDE_A4.md).

**Contents**

1. [What the assignment asks](#1-what-the-assignment-asks)
2. [Run it](#2-run-it)
3. [The idea behind it](#3-the-idea-behind-it)
4. [The five topologies and the results](#4-the-five-topologies-and-the-results)
5. [The big picture: files, nodes and topics](#5-the-big-picture-files-nodes-and-topics)
6. [What happens in one control step](#6-what-happens-in-one-control-step)
7. [The code, file by file](#7-the-code-file-by-file)
8. [The config files](#8-the-config-files)
9. [Experiments to try](#9-experiments-to-try)
10. [If something goes wrong](#10-if-something-goes-wrong)

---

## 1. What the assignment asks

| The lab sheet asks for | Where it is |
|---|---|
| The consensus protocol, formula (1), with all offsets equal to zero | `consensus_rule` in [consensus.py](consensus_auction/a1_rendezvous/consensus.py) |
| A separation rule against collisions | `separation_rule` in the same file |
| At least three directed topologies | five files in [config/a1_rendezvous/](config/a1_rendezvous/) |
| Record the trajectories and plot them | [run.launch.py](launch/run.launch.py) records, [plot_rendezvous.py](consensus_auction/plotting/plot_rendezvous.py) plots |
| When do the robots meet at the centroid? | [section 4](#when-do-the-robots-meet-at-the-centroid) |

---

## 2. Run it

The packages are on your laptop, in `mrs_ws/src/consensus_auction` and `mrs_ws/src/consensus_auction_msgs`.
They run inside the Docker container. The script `start_container.sh` starts the container, uploads the two
packages into it, builds them, and opens a terminal in the container.

**Terminal 1: load the container and start the simulator**

```bash
cd ~/University_of_Zagreb/mrs_ws/src/consensus_auction
./start_container.sh
```

You are now in the container. Start the simulator there:

```bash
ros2 launch consensus_auction sim.launch.py experiment:=a1_rendezvous/ring.yaml
```

The window of the simulator opens, as in Lab 3. It only shows the robots, their names and the map.

**Terminal 2: our robots' controllers and RViz**

```bash
docker exec -it mrs_hero_container bash
ros2 launch consensus_auction run.launch.py experiment:=a1_rendezvous/ring.yaml bag_name:=my_ring use_sim:=true
```

A second window opens: our RViz, with all the drawings.
The robots drive for 60 seconds and then the program in terminal 2 stops by itself.
Now make the plots in terminal 2:

```bash
ros2 run consensus_auction plot_rendezvous --bag_name my_ring
```

**Get the pictures on your laptop:** stop the simulator in terminal 1 with Ctrl+C and type `exit`. The script then copies
all results to `src/consensus_auction/results/` on the laptop. To copy them without leaving the container, run
`./start_container.sh results` in a terminal of the laptop.

**For another topology,** press Ctrl+C in terminal 1 and start both programs again with
another file name: `full.yaml`, `star.yaml`, `unbalanced.yaml` or `no_spanning_tree.yaml`.
Always restart the simulator too. Otherwise the robots begin where the last run ended.

### What you see in our RViz (terminal 2)

| Drawing | Meaning |
|---|---|
| coloured disc and name | a robot |
| coloured line | the way it drove |
| white arrow from A to B | B hears A, so the information goes from A to B |
| red cross | the meeting point from the theory |

The map fills the window. The Displays panel, where you can switch drawings on and off, is folded away.
To open it, click the small arrow at the left edge of the window. Zoom with the mouse wheel.

**The two windows look different in size, but they show the same world.** Only the camera is different: the
simulator window looks at the floor from the side, and our RViz looks almost from above. One square of the
grid is 1 m in both windows. If you don't want the window of the simulator, add `rviz:=false` to the command
in terminal 1.

### Options of `run.launch.py`

| Option | Meaning |
|---|---|
| `bag_name:=my_ring` | name of the run. Without it the run is called `last_run`, and it is replaced every time |
| `rviz:=false` | do not open RViz |
| `run_time:=30` | stop after 30 seconds. `0` = drive until Ctrl+C |
| `use_sim:=true` | write it every time you use the simulator. Leave it out for the real robots: then the section `real_robots` of the settings is used (not tested on the real robots yet). Write `true` in small letters |

### After changing something

Always change the files **on the laptop**, because the upload replaces the copy in the container. Then upload
again, from a terminal of the laptop:

```bash
cd ~/University_of_Zagreb/mrs_ws/src/consensus_auction
./start_container.sh upload
```

After that, start the programs again. The terminals in the container can stay open.

---

## 3. The idea behind it

### Consensus

Every robot repeats the same simple thing: *look at the robots it can hear, and drive
towards them.* Nobody knows the meeting point, and there is no boss. The formula is:

```
velocity of robot i  =  sum over all robots j of   a_ij * (position of j - position of i)
```

- `position of j - position of i` is an arrow that points from robot i to robot j.
- `a_ij` is 1 if robot i hears robot j, and 0 if not.

When everybody is at the same place, all arrows have length zero and the robots stop.

The lab sheet also has offsets ξ in this formula. They are for formations (Assignment 2).
In a rendezvous they are all zero, so they are left out.

### Topology and adjacency matrix

The topology says who hears whom. For the ring, `a_ij` is this matrix (row i = what robot i hears):

```
          R1 R2 R3 R4
   R1   [  0  0  0  1 ]     R1 hears R4
   R2   [  1  0  0  0 ]     R2 hears R1
   R3   [  0  1  0  0 ]     R3 hears R2
   R4   [  0  0  1  0 ]     R4 hears R3
```

In the config file it is one line per robot, for example `herover_2: {hears: [herover_1]}`.
Every node only uses **its own row**. That is why the system is decentralized.

It is also a *directed* topology: R2 hears R1, but R1 does not hear R2.

### Separation

The consensus wants all robots at the same point, which would be a crash. So robots that are
closer than 0.5 m push each other away. Two herovers touch when their centres are 0.34 m apart.
With our settings the push grows like this:

| Distance | 0.50 m | 0.45 m | 0.42 m | 0.40 m | 0.34 m |
|---|---|---|---|---|---|
| Push | 0 m/s | 0.06 m/s | 0.10 m/s | 0.14 m/s | 0.28 m/s |

The consensus part is never faster than 0.1 m/s, so one robot that drives straight at another
is stopped at about 0.42 m. The robots therefore do not meet *in* a point. They stand
*around* it.

The separation uses **all** robots that are close, also those that robot i does not hear. The
topology is only for the consensus. Avoiding a crash is always needed.

### Resting

There is one problem when you add the two rules. The push works in both directions, but the
consensus does not. In the star, the other robots push herover_1 away and then follow it, so
the whole group drifts away slowly and never stops. In the ring, the group keeps circling.

So there is one extra rule: **a robot that is close to another robot, and only wants to move
very slowly (below 0.02 m/s), stands still.** It starts again when it wants to go faster than
0.03 m/s.

---

## 4. The five topologies and the results

All five runs have the same start positions, so only the topology is different. These are
results from the simulator:

| Config file | Who hears whom | Meeting point from the theory | Middle of the group at the end | Difference | Smallest distance |
|---|---|---|---|---|---|
| `ring.yaml` | 1 → 2 → 3 → 4 → 1 | (0.02, -0.08), the centroid | (0.07, -0.09) | 0.05 m | 0.46 m |
| `full.yaml` | everybody hears everybody | (0.02, -0.09), the centroid | (0.06, -0.10) | 0.04 m | 0.49 m |
| `star.yaml` | everybody hears only R1 | (-1.45, 1.39), start of R1 | (-1.15, 1.08) | 0.43 m | 0.49 m |
| `unbalanced.yaml` | 1 hears 2, 2 hears 1 and 3, 3 hears 4, 4 hears 1 | (-0.27, 0.21), weighted average | (-0.22, 0.13) | 0.09 m | 0.47 m |
| `no_spanning_tree.yaml` | 1 and 2 hear each other, 3 and 4 hear each other | none | the pairs meet separately | | 0.46 m |

In the star, R1 did not move at all. The difference of 0.43 m is there because the other three
all come from the same side and stop next to R1, so the middle of the group is beside R1.

The small differences in the other runs have three causes: the robots stop around the point and
not in it, the resting rule stops them a little early, and the speed limit is reached for a few
seconds at the start.

**Ring.** The paths are curved, because every robot follows another robot that is moving too.

![ring](guide_images/a1_ring.png)

**Fully connected.** Straight lines to the centroid.

![full](guide_images/a1_full.png)

**Star.** R1 hears nobody, so it stays. It works like a leader. (Its end marker is under the red cross.)

![star](guide_images/a1_star.png)

**Unbalanced.** They do meet, but closer to R1, because two robots hear R1 and only one robot
hears each of the others.

![unbalanced](guide_images/a1_unbalanced.png)

**No spanning tree.** R1 meets R2, and R3 meets R4. In this run the two meeting points happen to
be near each other, because the pairs start on opposite sides. The pairs do not know about each
other. With other start positions they end up far apart: try `seed: 4`, where the two meeting points are 2.2 m from each other.

![no spanning tree](guide_images/a1_no_spanning_tree.png)

### When do the robots meet at the centroid?

This is the "Test your knowledge" question of the lab sheet. Two conditions come from the theory:

1. **The graph has a spanning tree:** there is at least one robot whose information reaches
   all others, directly or through other robots. Without it they do not meet at all.
2. **The graph is balanced:** every robot hears as many robots as it is heard by.

Why does balance matter? Suppose R1 hears R2, and R2 hears R1. R1 moves towards R2 exactly as
much as R2 moves towards R1, so their middle stays where it is. In a balanced graph all these
movements cancel for the whole group: the average position never changes. When the robots meet,
they must be at the average of the start positions, and that is the centroid.

In a graph that is not balanced, a **weighted** average stays constant instead. A robot that
influences many others has a bigger weight. The plots show the weights in the circles.

**A third condition in practice: the speed limit must not change the speeds.** The robots only meet in the exact middle
if each robot drives at the speed the formula gives it.

**1. The formula gives far robots a higher speed.** A robot that is far from the others should drive fast, and a robot
that is close should drive slowly. For example:

- R3 is far away on the right, so it should drive left at speed 9.
- R1 and R2 are on the left, so they should drive right at speeds 6 and 3.

The movement to the left is 9, and the movement to the right is 6 + 3 = 9. They are equal, so the middle of the group
does not move, and the robots meet there.

**2. The speed limit breaks this.** Suppose no robot can drive faster than 1. Now all three drive at speed 1:

- The movement to the left is 1 (R3).
- The movement to the right is 1 + 1 = 2 (R1 and R2).

They are no longer equal. The whole group shifts to the right, and the robots meet too far to the right. R3 had to come
the longest way, but it was not allowed to drive faster than the others.

**3. The small gain fixes it.** `consensus_gain` multiplies every speed by the same number. If all speeds are 10 times
smaller, they are 0.9 to the left, and 0.6 and 0.3 to the right:

- All of them are below the limit of 1, so no speed is cut.
- The movement to the left is 0.9, and to the right 0.6 + 0.3 = 0.9. They are equal again, so the robots meet in the middle.

**In short:**

| | What happens to the speeds | Where they meet |
|---|---|---|
| High gain | the limit cuts the fast robots, so all drive equally fast | not in the middle |
| Small gain | all robots are slower, but the far ones are still faster | in the middle |

The price of a small gain is that the robots need more time. The real speed limit of the herovers is 0.1 m/s, and the
gains in the config files are between 0.015 and 0.04.

---

## 5. The big picture: files, nodes and topics

### Files

```
mrs_ws/src/
├── consensus_auction_msgs/       our own message types
│   └── msg/Links.msg             the only one that Assignment 1 uses
└── consensus_auction/            the ROS 2 package with the code
    ├── GUIDE_A1.md               this file
    ├── GUIDE_A2.md               the guide for Assignment 2
    ├── guide_images/             the pictures in this guide
    ├── start_container.sh        uploads the packages into the container and builds them
    ├── results/                  one folder per run: bag, settings, plots (copied from the container)
    ├── package.xml               name of the package and what it needs
    ├── setup.py, setup.cfg       which programs and files get installed
    ├── launch/
    │   ├── sim.launch.py         starts the simulator
    │   └── run.launch.py         starts our nodes, RViz and the recording
    ├── rviz/lab4.rviz            the RViz window
    ├── config/
    │   ├── common.yaml           settings for all experiments
    │   └── a1_rendezvous/        one file per topology
    └── consensus_auction/
        ├── a1_rendezvous/
        │   ├── consensus.py          THE MATHS: consensus and separation
        │   └── rendezvous_node.py    the controller of one robot
        ├── common/
        │   ├── base_robot_node.py    reads positions, sends velocities, stops safely
        │   ├── robot_state.py        what we know about a robot, vector functions
        │   ├── config.py             reads the YAML files
        │   ├── scenario.py           makes the file for the simulator
        │   ├── topology.py           the graph: spanning tree, balanced, weights
        │   └── visualizer_node.py    draws in RViz
        └── plotting/
            ├── read_run.py           reads a recorded run, functions for drawing
            ├── draw_graphs.py        draws the topology
            └── plot_rendezvous.py    makes the three plots
```

The empty `__init__.py` files tell Python that a folder contains code that can be imported.
The other messages in `consensus_auction_msgs` are prepared for the auction and not used yet.

If you have little time, read `consensus.py`, then `rendezvous_node.py`, then `base_robot_node.py`.

### Nodes and topics

```
                 /herover_1..4/odom (positions, 50 times per second)
   ┌───────────┐ ─────────────────────────►  ┌──────────────────────┐
   │ hero_sim  │                             │ controller_herover_1 │ ─┐
   │ simulator │ ◄─────────────────────────  │ controller_herover_2 │  │ /herover_X/links
   └───────────┘  /herover_X/cmd_vel         │ controller_herover_3 │  │ (who hears whom)
         │        (20 times per second)      │ controller_herover_4 │  │
         │                                   └──────────────────────┘  │
         │ odom                                                        ▼
         └─────────────────────────────────────────────────►  ┌────────────┐
                                             RViz  ◄───────── │ visualizer │
                                                /lab4/markers └────────────┘
```

There are **four separate controller nodes**, one for each robot. All four run the same program,
`rendezvous_node`. Only the parameter `robot` is different.

---

## 6. What happens in one control step

This happens 20 times per second in every controller node:

```
1. Is the position of every robot known?         if not: wait            base_robot_node.py
2. consensus = gain * sum of a_ij * (x_j - x_i)                          consensus.py
3. limit the consensus to 0.1 m/s                                        rendezvous_node.py
4. separation = push away from robots closer than 0.5 m                  consensus.py
5. velocity = consensus + separation, limited to 0.1 m/s                 rendezvous_node.py
6. resting?  then velocity = 0                                           rendezvous_node.py
7. do not change the velocity too suddenly                               base_robot_node.py
8. turn it into the robot's own frame and publish cmd_vel                base_robot_node.py
```

**An example with real numbers.** The first step of herover_2 in the ring. It hears only herover_1.

```
herover_1 is at (-1.45, 1.39), herover_2 is at (1.17, -1.28)

x_1 - x_2      = (-2.62, 2.67)
times gain 0.04  = (-0.105, 0.107)      length 0.15 m/s, that is above the limit
limited to 0.1   = (-0.070, 0.071)
separation       = (0, 0)                nobody is close
```

You can find these two values in the velocity plot: at the start, herover_2 has vx = -0.07 and vy = 0.07.

---

## 7. The code, file by file

### 7.1 `a1_rendezvous/consensus.py`: the maths

[Open the file](consensus_auction/a1_rendezvous/consensus.py). There is no ROS in it,
only two functions.

**`consensus_rule(my_robot, robots, adjacency_row)`**

```python
for name in robots:
    a_ij = adjacency_row[name]
    sum_x = sum_x + a_ij * (robots[name].x - my_robot.x)
    sum_y = sum_y + a_ij * (robots[name].y - my_robot.y)
```

This is the formula, once for x and once for y. `robots` contains all robots, also robot i
itself. For a robot that robot i does not hear, `a_ij` is 0 and it adds nothing.

**`separation_rule(my_robot, robots, weight_separation, separation_radius)`**

It is copied from Lab 3 and changed. The comment above the function lists the changes.

```python
if distance > separation_radius:
    continue
```

Robots that are far away are skipped.

```python
push = weight_separation * (1.0 / distance ** 2 - 1.0 / separation_radius ** 2)
```

`1 / distance²` grows quickly when a robot comes closer. The second part makes the push exactly
zero at 0.5 m, so it starts softly. Without it there would be a jump at 0.5 m and the robot would shake.

```python
velocity_x = velocity_x - push * dx / distance
```

`dx / distance` is the direction towards the other robot, with length 1. The minus sign turns it
into *away from* the other robot.

### 7.2 `a1_rendezvous/rendezvous_node.py`: the controller of one robot

[Open the file](consensus_auction/a1_rendezvous/rendezvous_node.py)

`class RendezvousNode(BaseRobotNode)` means: take everything from `BaseRobotNode` (section 7.3)
and add what is special for the rendezvous.

**`__init__`** reads the line `hears` of this robot from the experiment file and makes its row of
the adjacency matrix. For herover_2 in the ring it is:

```python
{'herover_1': 1, 'herover_2': 0, 'herover_3': 0, 'herover_4': 0}
```

**`get_heard_names`** returns the list `hears`. The base node publishes it for RViz.

**`compute_velocity`** does steps 2 to 6 of [section 6](#6-what-happens-in-one-control-step).
The consensus is limited *before* the separation is added. A robot that is far from the meeting
point has a very large consensus velocity. Without this first limit it could be stronger
than the push, and the robots would touch.

**`check_rest`** decides if the robot stands still:

```python
if self.is_resting:
    resting = speed < 1.5 * rest_speed
else:
    resting = somebody_is_close and speed < rest_speed
```

There are two limits: 0.02 m/s to begin resting and 0.03 m/s to start again. With only one limit, a robot
that wants exactly 0.02 m/s would switch between stop and go many times per second. That happened in the
first test.

**`main`** calls `run_node(RendezvousNode)`, which starts the node.

### 7.3 `common/base_robot_node.py`: the connection with the robot

[Open the file](consensus_auction/common/base_robot_node.py)

It has nothing to do with rendezvous. It contains what every controller needs.

**`__init__`**
- Reads the three parameters: the experiment file, the name of this robot, and `use_sim`.
- Makes a `RobotState` for every robot and subscribes to all `/herover_X/odom` topics.
  `self.me` is the state of this robot.
- Makes the publishers and two timers: `control_step` runs 20 times per second, and
  `publish_links` runs 2 times per second.

**`odom_callback`** runs when a position arrives. One function is used for all robots. The name of
the robot is inside the message, in `child_frame_id`.

**`compute_velocity`** and **`get_heard_names`** are empty here (`raise NotImplementedError`).
`RendezvousNode` fills them in.

**`control_step`** first waits until the position of every robot is known. Then it asks for the wanted
velocity and limits how fast the velocity may change:

```python
max_change = self.settings['max_acceleration'] * self.dt
```

That is 0.3 m/s² · 0.05 s = 0.015 m/s per step, so a robot needs about 0.3 s to reach full speed.

**`send_velocity`** changes the frame. Our velocity is in the *world* frame (x of the map), but
`cmd_vel` is in the *robot's* frame (x is where the robot looks). So we rotate it by minus the yaw angle.
A herover can drive sideways, so it never has to turn: `angular.z` is always 0.

**`publish_links`** publishes who this robot hears. It is only for RViz and the recording.

**`stop`** sends the velocity zero. This is important: the simulator keeps driving with the last velocity
it received.

**`run_node`** is the main loop of all our nodes:

```python
try:
    while len(stop_requests) == 0:
        executor.spin_once(timeout_sec=0.1)
finally:
    node.stop()
```

- `spin_once` handles one message or timer.
- Ctrl+C does not interrupt the program. It only adds something to the list `stop_requests`, and the
  loop ends after the current message.
- `finally` is always executed, also after an error. So the robot always gets its stop command.

### 7.4 `common/robot_state.py`: small helpers

[Open the file](consensus_auction/common/robot_state.py)

| Name | What it does |
|---|---|
| `RobotState` | everything we know about one robot: name, position, yaw, the velocity we command |
| `vector_length(x, y)` | the length of a vector |
| `limit_vector(x, y, max_length)` | makes a vector shorter if it is too long, in the same direction |
| `yaw_from_quaternion(q)` | ROS stores a rotation as four numbers. This makes one angle out of them |

### 7.5 `common/config.py`: reading the settings

[Open the file](consensus_auction/common/config.py)

| Function | What it does |
|---|---|
| `find_config_file` | finds a file from a short name (`a1_rendezvous/ring.yaml`) or a full path |
| `read_yaml`, `write_yaml` | YAML file to Python dictionary, and back |
| `change_settings` | writes new values over old ones. Values that are not mentioned stay the same |
| `load_experiment` | the complete settings: `common.yaml`, changed by the experiment file, changed by `real_robots` if `use_sim` is false |
| `get_herover_names` | `['herover_1', 'herover_2', ...]` |

`change_settings` calls itself for a section inside a section. So an experiment file can change only
`controller: consensus_gain`, and the other controller settings stay as they are.

### 7.6 `common/topology.py`: the theory

[Open the file](consensus_auction/common/topology.py). It uses the package `networkx`.
The controllers do **not** use this file. It is only for RViz and the plots.

- **`build_topology`** makes a graph from the `hears` lines. An arrow goes from the robot that talks to
  the robot that hears it.
- **`has_spanning_tree`** tries every robot: can its information reach all the others?
- **`is_balanced`** compares for every robot the number of incoming and outgoing arrows.
- **`compute_robot_weights`** calculates how much every start position counts:
  1. `adjacency` is the matrix A with the elements a_ij.
  2. `degree` is a matrix D with the number of heard robots on the diagonal.
  3. `laplacian` is L = D - A. The whole consensus can be written as `velocity = -L · x`.
  4. We look for weights w with `w · L = 0`. Then `w · x` cannot change:
     its velocity is `w · (-L · x) = 0`.
  5. We divide by the sum, so that all weights together are 1.

  The meeting point is the sum of weight · start position. For the ring all weights are 0.25, which gives
  the centroid. For `unbalanced.yaml` they are 0.4, 0.2, 0.2 and 0.2.

### 7.7 `common/scenario.py`: the file for the simulator

[Open the file](consensus_auction/common/scenario.py)

hero_sim needs its own scenario file with the robots and the map. We make it from our experiment file, so
you only have to edit one file.

- **`make_random_positions`** picks random positions and tries again if two robots are too close.
  With the same `seed` it always gives the same positions. That makes the comparison of the topologies fair.
- **`get_start_positions`** uses `random_start` if it is in the config file, and otherwise the `start` of every robot.
- **`make_scenario`** puts everything in the format of hero_sim.

### 7.8 `common/visualizer_node.py`: the drawings in RViz

[Open the file](consensus_auction/common/visualizer_node.py)

It only watches. Without this node the robots drive exactly the same.

- **`odom_callback`** saves the position, and adds a point to the path after every 2 cm.
- **`links_callback`** saves who hears whom.
- **`find_meeting_point`** runs once and calculates the red cross with the weights from `topology.py`.
- **`draw`** runs 10 times per second. It makes a list of *markers* (simple shapes) and publishes them.
  The first marker, `DELETEALL`, removes the old drawing.
- **`create_marker`** fills in what all markers have in common. `draw_robot`, `draw_arrow` and
  `draw_meeting_point` make the shapes.

### 7.9 `launch/sim.launch.py`: starting the simulator

[Open the file](launch/sim.launch.py)

It writes the scenario file to `/tmp/lab4/`, and starts three things: hero_sim's own launch file, the map,
and the pictures of the robots. The option `rviz` decides if the simulator opens its own window. It is
written into the scenario (`'rviz': open_window` in `scenario.py`). With the window, hero_sim starts the
pictures of the robots itself. Without it (`rviz:=false`), this launch file starts them, because our RViz
needs them too.

### 7.10 `launch/run.launch.py`: starting our nodes

[Open the file](launch/run.launch.py)

- **`make_run_folder`** makes `~/lab4_results/<bag_name>/` in the container. If the name already exists you get an error,
  so you cannot overwrite a good run by accident. Only `last_run` is replaced.
- **`make_robot_nodes`** starts `rendezvous_node` once for every robot, with a different parameter `robot`.
- **`start_everything`** loads the settings, saves a copy next to the recording, starts the recording, and
  2 seconds later the nodes. After `run_time` it stops everything.
- **`generate_launch_description`** lists the options that you can write with `:=`. `OpaqueFunction` is needed
  because the number of robots is only known after reading the config file.

### 7.11 `plotting/`: from recording to pictures

**[read_run.py](consensus_auction/plotting/read_run.py)** reads a run.

- `read_run` goes through all recorded messages and sorts them into lists: time, x, y, vx and vy for every robot.
- `body_to_world` rotates velocities back to the world frame. It is the opposite of `send_velocity`.
- `shift_all_times` and `cut_and_shift` make time 0 the moment when the robots start.
- `positions_at` calculates positions between two measurements, because the robots are not measured at exactly the
  same moments.
- `smallest_distance` checks every pair of robots and keeps the smallest distance.
- `draw_paths`, `plot_velocities` and `save_figure` do the drawing.

**[draw_graphs.py](consensus_auction/plotting/draw_graphs.py)** draws the circles and arrows of the topology.

**[plot_rendezvous.py](consensus_auction/plotting/plot_rendezvous.py)** is the program that you start. It makes:

| Picture | What it shows |
|---|---|
| `trajectories.png` | the paths, the centroid, the meeting point from the theory, and the topology |
| `distances.png` | how the group comes together, and the smallest distance between two robots |
| `velocities.png` | the commanded and the actual velocity of every robot |

It also prints the numbers that are in the table of section 4.

![distances](guide_images/a1_ring_distances.png)

![velocities](guide_images/a1_ring_velocities.png)

In the velocity plot, herover_4 stands still from about 12 to 18 s and then drives again. This is the resting rule:
herover_2 comes close, herover_4 waits, and it continues when the robot that it hears has moved on.

### 7.12 `start_container.sh`: from the laptop into the container

[Open the file](start_container.sh). It runs on the laptop, not in the container.

- **`upload_packages`** deletes the old copy of the two packages in the container, sends the new one, installs `networkx`
  if it is missing, and builds the packages.
- **`check_changes_in_container`** looks for files that were edited inside the container after the last upload. If there are
  any, the script shows them and asks before it deletes them.
- **`copy_results`** copies the runs from `~/lab4_results` in the container to `results/` on the laptop.
- The last part looks at the word after the command. Without a word it does everything: start, upload, build, open a
  terminal, and copy the results when you leave.

### 7.13 `package.xml`, `setup.py`, `setup.cfg` and `Links.msg`

- [package.xml](package.xml) lists the packages that ours needs.
- [setup.py](setup.py) tells ROS what to install. The part `console_scripts` gives every program its name:
  `rendezvous_node = ...rendezvous_node:main` means that `ros2 run consensus_auction rendezvous_node`
  starts the function `main` in that file.
- [setup.cfg](setup.cfg) says where the programs go, so that `ros2 run` finds them.
- [Links.msg](../consensus_auction_msgs/msg/Links.msg) has two fields: the name of a robot, and the names of the robots it hears.

---

## 8. The config files

There are two levels. [common.yaml](config/common.yaml) has the settings for all experiments.
An experiment file such as [ring.yaml](config/a1_rendezvous/ring.yaml) only contains what is
special for that experiment. **If a value is in both, the experiment file wins.**

### An experiment file

| Setting | Meaning |
|---|---|
| `simulation: map` | a map of hero_sim |
| `simulation: random_start: seed` | another number gives other start positions |
| `simulation: random_start: area` | x and y are between -area and +area |
| `simulation: random_start: min_distance` | smallest distance between two robots at the start |
| `robots: herover_X: hears` | the topology: the robots that herover_X hears |
| `robots: herover_X: start` | a fixed start position `[x, y]`. Only used if you put a `#` in front of the line `random_start` |
| `controller: ...` | any controller setting that should be different from `common.yaml` |
| `run_time` | seconds until the run stops |

### Controller settings in `common.yaml`

| Setting | Value | If you make it bigger |
|---|---|---|
| `control_rate` | 20 | more control steps per second |
| `consensus_gain` | 1.0 (the topology files use 0.015 to 0.04) | faster, but the speed limit is active more often and the meeting point moves away from the theory |
| `max_speed` | 0.1 m/s | faster robots. Keep 0.1 for the real ones |
| `max_acceleration` | 0.3 m/s² | faster changes of the velocity |
| `separation_radius` | 0.5 m | the robots notice each other earlier and stand further apart |
| `weight_separation` | 0.06 | stronger push |
| `rest_speed` | 0.02 m/s | the robots rest earlier. 0 = never rest |

`publish_debug_topics: false` switches off the drawings and the `links` topic. This saves computing time on weak computers
(tip 4 of the lab sheet).

---

## 9. Experiments to try

Copy a file, for example to `config/a1_rendezvous/my_test.yaml`, change it, and
[upload again](#after-changing-something).

1. **Other start positions:** change `seed`. Or put a `#` in front of the line `random_start` and write your own
   positions in `start` of every robot.
2. **A chain:** R1 hears nobody, R2 hears R1, R3 hears R2, R4 hears R3. Where will they meet? Think first, then look at the
   weights in the plot.
3. **A high gain:** `consensus_gain: 1.0` in the ring. In our test the group missed the centroid by 0.29 m and kept driving
   in a circle until the end.
4. **No resting:** add `rest_speed: 0.0` below `controller:` in the star, and use `run_time: 180`.
   The group drifts away slowly.
5. **Your own topology:** change the `hears` lines. Is it balanced? Does it have a spanning tree?

---

## 10. If something goes wrong

| Problem | Reason and solution |
|---|---|
| `waiting for the position of herover_1` | the simulator is not running. Start terminal 1 first |
| `... already exists. Choose another bag_name.` | there is already a run with this name. Use another name |
| `Config file not found` | a typing mistake, or a new file that is not uploaded yet: `./start_container.sh upload` |
| `Package 'consensus_auction' not found` | run `source ~/ros2_ws/install/setup.bash` |
| the robots start at the wrong places | the simulator still runs the last experiment. Restart terminal 1 with the same `experiment:=` as terminal 2 |
| `process has died` after Ctrl+C in terminal 1 | hero_sim always prints this when it stops. It is harmless |
| my change has no effect | upload again: `./start_container.sh upload`, then restart the program |
| a deleted run comes back in `results/` | it is still in the container. Delete it there too: `rm -r ~/lab4_results/my_ring` |
| the container was deleted and made again | nothing special: `./start_container.sh` uploads and installs everything that Lab 4 needs |
