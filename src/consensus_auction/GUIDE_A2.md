# Lab 4, Assignment 2: Formations with consensus

This guide explains how to run Assignment 2, how it works, and what every new file does. Assignment 2 is built on
Assignment 1, so read [GUIDE_A1.md](GUIDE_A1.md) first.

**Contents**

1. [What the assignment asks](#1-what-the-assignment-asks)
2. [Run it](#2-run-it)
3. [The idea behind it](#3-the-idea-behind-it)
4. [The experiments and the results](#4-the-experiments-and-the-results)
5. [What is new: files, nodes and topics](#5-what-is-new-files-nodes-and-topics)
6. [What happens in one control step](#6-what-happens-in-one-control-step)
7. [The new code, file by file](#7-the-new-code-file-by-file)
8. [What was added to the files of Assignment 1](#8-what-was-added-to-the-files-of-assignment-1)
9. [The config files](#9-the-config-files)
10. [Experiments to try](#10-experiments-to-try)
11. [If something goes wrong](#11-if-something-goes-wrong)

---

## 1. What the assignment asks

| The lab sheet asks for | Config file in `config/a2_formation/` |
|---|---|
| Square, triangle and line with 4 herovers, and moving in formation from one point to another | `square.yaml`, `triangle.yaml`, `line.yaml` (each one forms the shape and then moves), `move.yaml` (a longer way) |
| The virtual robot as a P controller (formulas 2 and 3 of the sheet) | `virtual_robot_p.yaml` |
| Following the Crazyflie over at least 4 waypoints, every robot hears it | `leader_all_hear.yaml` |
| The same, but only one robot hears it | `leader_one_hears.yaml` |
| One formation on the real herovers with the real Crazyflie | not done yet, see [the real robots](#the-real-robots) |

---

## 2. Run it

It works like Assignment 1, only the name of the experiment file is different.

**Terminal 1: load the container and start the simulator**

```bash
cd ~/University_of_Zagreb/mrs_ws/src/consensus_auction
./start_container.sh
ros2 launch consensus_auction sim.launch.py experiment:=a2_formation/square.yaml
```

**Terminal 2: the controllers and RViz**

```bash
docker exec -it mrs_hero_container bash
ros2 launch consensus_auction run.launch.py experiment:=a2_formation/square.yaml bag_name:=my_square use_sim:=true
```

**The plots,** when the run is over. This is another script than in Assignment 1:

```bash
ros2 run consensus_auction plot_formation --bag_name my_square
```

For the Crazyflie, use `a2_formation/leader_all_hear.yaml` in **both** terminals. Terminal 1 then also puts the
Crazyflie into the simulator, and terminal 2 flies it. You do not have to start anything else.

| Experiment | Time |
|---|---|
| `virtual_robot_p` | 60 s |
| `square`, `triangle`, `line` | about 100 s |
| `move` | 140 s |
| `leader_all_hear`, `leader_one_hears` | 195 s |

### What you see in RViz

| Drawing | Meaning |
|---|---|
| coloured disc, name and line | a robot and the way it drove, as in Assignment 1 |
| **black disc** with the name `virtual` or `leader` | the centre of the formation. For the Crazyflie it is its position on the floor |
| **coloured ring** | the place where the robot of this colour should be **right now**: the current position of the centre + the offset of the robot. The ring moves together with the centre |
| white arrow from A to B | B hears A |

When every disc is inside its ring, the formation is correct.

---

## 3. The idea behind it

### The offsets ξ

In Assignment 1 all robots wanted to be at the same point. In a formation every robot has its own **place**. The offset ξ
is the arrow from the centre of the formation to that place. For the square with side 0.9 m:

```
   herover_1 (-0.45, 0.45)  ●───────●  herover_2 (0.45, 0.45)
                            │   +   │        + = centre (0, 0)
  herover_4 (-0.45, -0.45)  ●───────●  herover_3 (0.45, -0.45)
```

The complete formula of the lab sheet is:

```
velocity of robot i = sum over all robots j of  a_ij * [ (x_j - x_i)  -  (ξ_j - ξ_i) ]
                                                          where j is      where j should be
                                                             (both seen from robot i)
```

So a robot compares where the other robot **is** with where it **should be**. If both are the same, the bracket is zero and the
robot stops. If the other robot is 20 cm too far to the right, this robot drives to the right, until the distance is correct.

If all ξ are zero, this is exactly the formula of Assignment 1.

### The virtual robot

The consensus only makes the **shape**. It does not say **where** the shape should be, because the robots only know their
distances to each other. For this we need one point that is fixed. That is the virtual robot.

It is not a real robot. It is a small program that publishes a position. The robots can hear it like any other robot, and
its offset is (0, 0), so it is the centre of the formation:

- The virtual robot stands still: the formation stands around it.
- The virtual robot moves: the formation moves with it.

It does not listen to anybody. It is like the "stubborn" robot of the star topology in Assignment 1.

### The virtual robot as a P controller

What happens if a robot hears **only** the virtual robot, and the virtual robot stays at (0, 0)? Then the sum has only one part:

```
velocity of robot i = (0 - x_i) - (0 - ξ_i)  =  ξ_i - x_i
```

This is "goal minus position", a proportional controller. The offset ξ is now simply the goal of the robot in the world. This
is how a single robot will drive to its task in Assignment 3. In `virtual_robot_p.yaml` you can try it by changing only the offsets.

### The Crazyflie as the leader

It is the same trick. The Crazyflie takes the place of the virtual robot: the herovers hear its position, and its offset is (0, 0).
The Crazyflie does not know about the herovers. It only flies along its own path.

### The sideways push

In a formation two robots can meet head-on, because each one drives to its own place. With the separation of Assignment 1,
they push each other straight back and block each other for ever.

So a part of the push now goes **sideways** (lecture 4, slide 11): the push is turned by 90 degrees and added. Both robots go to their own
right side, and drive around each other.

```
without:   → ● ● ←    blocked         with:    ● ↘
                                                 ↖ ●     they pass each other
```

I tried different strengths in a small calculation, with 180 random starts and one exact head-on meeting:

| `separation_sideways` | Head-on meeting | Random starts that did not form after 90 s |
|---|---|---|
| 0.0 | blocked | 0 of 180 |
| **0.25 (used)** | **passes** | **0 of 180** |
| 0.5 (lecture) | passes | 2 of 180, robots kept circling around each other |
| 1.0 | passes | 1 of 180 |

### Why is there no resting rule?

In Assignment 1 all robots wanted the same point, so they kept pushing each other. Here the places are more than 0.5 m
apart. When all robots are at their places, nobody pushes, and all velocities are zero without an extra rule.

---

## 4. The experiments and the results

All runs are from the simulator, with the same random start positions as in Assignment 1. The words in the table:

- **Place:** the spot in the formation that belongs to one robot = the current position of the centre + the offset of the robot.
  In RViz it is the middle of the coloured ring.
- **Complete:** every robot is closer than 5 cm to its place.
- **Distance to the place while moving:** how far a robot is from its place while the formation drives. It shows how well the robot keeps up.
- **Deformation:** how wrong the shape is, no matter where it is. If all robots are 5 cm behind in the same direction, each one is
  5 cm from its place, but the square is still a perfect square, so the deformation is 0.

| Experiment | Complete after | Distance to the place while moving | Deformation while moving | Smallest distance of two robots |
|---|---|---|---|---|
| `square` | 30 s | 0.05 m | 0.00 m | 0.45 m |
| `triangle` | 24 s | 0.05 m | 0.00 m | 0.46 m |
| `line` | 25 s | 0.05 m | 0.00 m | 0.44 m |
| `move` (V shape) | 31 s | 0.05 m | 0.00 m | 0.42 m |
| `virtual_robot_p` | 26 s | does not move | does not move | 0.48 m |
| `leader_all_hear` | 29 s | 0.05 m | 0.00 m | 0.45 m |
| `leader_one_hears` | 37 s | 0.16 to 0.28 m on average | 0.06 m on average | 0.46 m |

Two herovers touch at 0.34 m, so there was no collision.

### Square, triangle and line

First the robots make the shape around the virtual robot. After 45 seconds the virtual robot starts to move, and the formation follows.

![square](guide_images/a2_square.png)

![triangle](guide_images/a2_triangle.png)

![line](guide_images/a2_line.png)

### The virtual robot as a P controller

Every robot drives to its own goal. Where a line has a small bend, two robots came close and drove around each other.

![virtual robot](guide_images/a2_virtual_robot_p.png)

### The Crazyflie: every robot hears it, or only one

This is the most interesting comparison. The two config files are the same, only the lines `hears` are different.

**Every robot hears the leader:** the square keeps its shape. All robots are 5 cm behind their places.

![all hear](guide_images/a2_leader_all_hear.png)
![all hear, error](guide_images/a2_leader_all_hear_error.png)

**Only herover_1 hears the leader:** the robots are much further behind, and each one is further behind than the one before it.

![one hears](guide_images/a2_leader_one_hears.png)
![one hears, error](guide_images/a2_leader_one_hears_error.png)

When the leader has been moving for a while, the distances to the places are:

| | R1 | R2 | R3 | R4 |
|---|---|---|---|---|
| Every robot hears the leader | 0.05 m | 0.05 m | 0.05 m | 0.05 m |
| Only herover_1 hears it | 0.20 m | 0.25 m | 0.30 m | 0.35 m |

**Why are they behind at all?** The velocity comes from the error. A robot that is exactly at its place has the velocity zero, so it can
only drive if it is a little behind. To drive at 0.05 m/s with gain 1, it needs an error of 0.05 m.

**Why is every robot further behind when only one hears the leader?** The information goes through a chain:
leader → R1 → R2 → R3 → R4. R2 only reacts when R1 has moved, R3 only when R2 has moved, and so on. Every step adds 0.05 m.

**Why is R1 also far behind, although it hears the leader?** R1 also hears R4, the last robot of the chain. The leader pulls it
forward and R4 holds it back.

**The shape is deformed because the robots are not all behind by the same distance.** When the leader waits at a waypoint, the robots catch up and
the square becomes correct again. You can see this in the error plot: the gray background shows when the leader moves.

So a leader that everybody hears is better for the formation. The other version needs less communication: only one robot must
hear the leader.

### The velocities

The dashed line is the leader. With only one robot hearing it, the robots need about 10 to 20 seconds to reach its speed.

![velocities](guide_images/a2_leader_one_hears_velocities.png)

---

## 5. What is new: files, nodes and topics

```
consensus_auction/
├── config/
│   ├── a2_formation/             seven experiment files
│   └── leader/square_path.yaml   the path of the Crazyflie
└── consensus_auction/
    ├── a2_formation/
    │   ├── consensus.py          THE MATHS: consensus with offsets, separation with the sideways push
    │   ├── formations.py         calculates the places of a shape
    │   ├── formation_node.py     the controller of one robot
    │   └── virtual_robot_node.py the virtual robot
    └── plotting/plot_formation.py   the plots
```

| Node | How many | Job |
|---|---|---|
| `formation_node` | 1 per herover | drives this robot to its place in the formation |
| `virtual_robot_node` | 1, only if the config file has `virtual_robot` | publishes `/virtual_robot/pose` |
| `waypoint_leader` | 1, only if the config file has `leader` | the script of the course that flies the Crazyflie. The simulator, or the real Crazyflie, publishes `/cf_1/pose` |
| `visualizer` | 1 | draws in RViz |

If you have little time, read `consensus.py`, then `formation_node.py`, then `formations.py`.

---

## 6. What happens in one control step

20 times per second in every `formation_node`. **Bold** is new or changed compared to Assignment 1.

1. Is the position of every herover known? If not: wait. **The same for the virtual robot or the leader, if this robot hears it.**
2. **consensus = gain · sum of a_ij · [(x_j - x_i) - (ξ_j - ξ_i)]**, limited to 0.1 m/s
3. **separation = push away from robots closer than 0.5 m, plus the sideways part**
4. velocity = consensus + separation, limited to 0.1 m/s
5. do not change the velocity too suddenly
6. turn it into the robot's own frame and publish `cmd_vel`

**An example with real numbers.** The first step of herover_1 in `square.yaml`. It hears herover_4 and the virtual robot.

```
herover_1 is at (-1.45, 1.39)   its offset is (-0.45,  0.45)
herover_4 is at ( 1.18, 0.52)   its offset is (-0.45, -0.45)
virtual   is at (-0.90, -0.60)  its offset is ( 0.00,  0.00)

                     where it is           where it should be      difference
from herover_4:    ( 2.63, -0.87)    -    ( 0.00, -0.90)     =   ( 2.63,  0.03)
from virtual:      ( 0.55, -1.99)    -    ( 0.45, -0.45)     =   ( 0.10, -1.54)
                                                       sum   =   ( 2.73, -1.51)
limited to 0.1 m/s                                           =   ( 0.09, -0.05)
```

---

## 7. The new code, file by file

### 7.1 `a2_formation/consensus.py`: the maths

[Open the file](consensus_auction/a2_formation/consensus.py). Both functions are copied from Assignment 1 and then changed. The comment
above each function says what is different. Assignment 1 still uses its own versions.

**`consensus_rule(my_robot, robots, adjacency_row, offsets)`**

```python
actual_x = robots[name].x - my_robot.x
wanted_x = offset_x - my_offset_x
sum_x = sum_x + a_ij * (actual_x - wanted_x)
```

- `actual_x` is where the other robot is, seen from this robot.
- `wanted_x` is where the other robot should be, seen from this robot.
- `a_ij` is 1 if this robot hears the other one, and 0 if not.

**`separation_rule(..., sideways)`**

```python
away_x = -push * dx / distance
away_y = -push * dy / distance
velocity_x = velocity_x + away_x - sideways * away_y
velocity_y = velocity_y + away_y + sideways * away_x
```

`(away_x, away_y)` is the push of Assignment 1. Turned by 90 degrees to the left, an arrow (x, y) becomes (-y, x). This is what the last part of the last two
lines adds, multiplied by `sideways` (0.25).

### 7.2 `a2_formation/formations.py`: the shapes

[Open the file](consensus_auction/a2_formation/formations.py)

| Function | What it does |
|---|---|
| `make_horizontal_line`, `make_vertical_line` | places next to each other, or behind each other. `size` = length of the whole line |
| `make_square` | 4 corners, then the middles of the sides. `size` = length of one side |
| `make_triangle` | 3 corners, then the middles of the sides. The fourth robot stands in the middle of the lowest side |
| `make_v_shape` | robot 1 is the tip, the others stand behind it on the left and on the right |
| `add_middles_of_sides` | helper for the square and the triangle |
| `make_places` | calls the right function for a name such as `'square'`, and gives a clear error for a wrong name |
| `get_offsets` | the offset of everybody. With `formation` in the config file they come from the shape. Without it, every robot has its own `offset` |
| `find_smallest_spacing` | the two places that are closest to each other |

```python
SHAPES = {
    'line_horizontal': make_horizontal_line,
    'square': make_square,
    ...
}
```

`SHAPES` is a dictionary from a name to a **function**. `SHAPES['square'](4, 0.9)` is the same as `make_square(4, 0.9)`. So for a new
shape you only write its function and add one line here.

The robots get the places in order: herover_1 the first place, herover_2 the second, and so on.

### 7.3 `a2_formation/formation_node.py`: the controller of one robot

[Open the file](consensus_auction/a2_formation/formation_node.py). Like the `rendezvous_node` it is built on `BaseRobotNode`, so subscribing to the
robots, sending velocities and stopping safely are not repeated here.

**`__init__`**

```python
self.everybody = dict(self.robots)
self.everybody['virtual'] = self.virtual
self.everybody['leader'] = self.leader
```

There are two lists. `self.robots` has only the herovers and is used for the **separation**. `self.everybody` also has the virtual robot and the leader, and is
used for the **consensus**. The reason: nobody can crash into the virtual robot, and the Crazyflie flies above the robots.

The node always subscribes to both `/virtual_robot/pose` and `/cf_1/pose`. If one of them does not exist, no message comes. That does not matter, because then `a_ij` is 0.

**`check_spacing`** prints a warning if two places are closer than 0.5 m. Then the separation would push the robots away from their places.

**`save_virtual_or_leader_position`** is used by the two callbacks `virtual_callback` and `leader_callback`.

**`compute_velocity`** does steps 1 to 4 of [section 6](#6-what-happens-in-one-control-step).

### 7.4 `a2_formation/virtual_robot_node.py`: the virtual robot

[Open the file](consensus_auction/a2_formation/virtual_robot_node.py)

- **`step`** runs 20 times per second and publishes the position. After `start_delay` seconds it also calls `move`.
- **`move`** goes one small step towards the next waypoint. With 0.05 m/s and 20 steps per second, one step is 0.0025 m. If the waypoint is closer than one
  step, the virtual robot is put exactly on it, and the next waypoint is chosen.

### 7.5 `config/leader/square_path.yaml`: the path of the Crazyflie

[Open the file](config/leader/square_path.yaml). The script `waypoint_leader.py` of the course reads it. It is different from the path of the course in three ways:

| | Course | Ours | Why |
|---|---|---|---|
| Size | ±1.5 m | ±0.7 m | the walls are at ±2 m, and the formation around the leader needs space |
| Speed | 0.1 m/s | 0.05 m/s | the herovers drive at most 0.1 m/s. A robot that is behind must be able to catch up |
| Height | 0.2 m | 0.5 m | more space above the herovers |

The script gives the first waypoint the same time as the second one. The Crazyflie already stands there, so it hovers for about 28 seconds. In this time the robots make the formation.

### 7.6 `plotting/plot_formation.py`: the plots

[Open the file](consensus_auction/plotting/plot_formation.py)

| Picture | What it shows |
|---|---|
| `trajectories.png` | the paths, the robots at 5 moments, and the topology |
| `formation_error.png` | the distance of every robot to its place, the deformation of the shape, and the smallest distance between two robots |
| `velocities.png` | the commanded and the actual velocity of every robot, and the velocity of the leader or the virtual robot |

- **`compute_place_errors`**: how far is every robot from *centre + offset*?
- **`compute_shape_error`**: is the shape correct, no matter where it is? If all robots are 5 cm behind, the place error is 5 cm, but the shape is perfect and the deformation is 0.
- **`find_moving_times`**: when does the centre move? This makes the gray background.
- **`print_numbers`**: prints the numbers of the table in section 4.

---

## 8. What was added to the files of Assignment 1

The code of Assignment 1 (`a1_rendezvous/`) did not change. These shared files got additions. They only do something if the config file has a
`virtual_robot` or a `leader`. I ran all five topologies of Assignment 1 again, and the results are the same as before.

| File | Addition |
|---|---|
| [run.launch.py](launch/run.launch.py) | starts `formation_node` if the config file says `assignment: a2_formation`. `make_virtual_robot_node` and `make_leader_node` start the other two. The recording also saves `/virtual_robot/pose` and `/cf_1/pose` |
| [scenario.py](consensus_auction/common/scenario.py) | puts the Crazyflie into the simulator |
| [visualizer_node.py](consensus_auction/common/visualizer_node.py) | `draw_formation` draws the centre and the rings. `centre_callback` reads the position of the centre |
| [read_run.py](consensus_auction/plotting/read_run.py) | reads the positions of the centre. `add_velocity_from_positions` calculates its velocity, because `/cf_1/velocity` does not exist in the simulator |
| [common.yaml](config/common.yaml) | the setting `separation_sideways` |

---

## 9. The config files

| Setting | Meaning |
|---|---|
| `assignment: a2_formation` | says which controller is started. It must be in every file of Assignment 2 |
| `formation: shape` | `line_horizontal`, `line_vertical`, `square`, `triangle` or `v_shape` |
| `formation: size` | in metres. For lines the whole length, for square and triangle one side, for the V the distance between two robots on one side |
| `virtual_robot: waypoints` | the first point is the start. With only one point it stays there |
| `virtual_robot: speed` | m/s, below 0.1 |
| `virtual_robot: start_delay` | seconds until it starts to move |
| `leader: path_file` | the path of the Crazyflie |
| `leader: start` | where the Crazyflie stands in the simulator. Use the first point of its path |
| `leader: wait_time` | how long it waits at every waypoint, in seconds |
| `robots: herover_X: hears` | the topology. Next to the herovers you can write `virtual` or `leader` |
| `robots: herover_X: offset` | the place of this robot. Only used if there is no `formation` |

Use either `virtual_robot` or `leader`, not both.

The controller settings are in [common.yaml](config/common.yaml). Assignment 2 uses `consensus_gain: 1.0`, not the small gains of Assignment 1. The small gains were only needed
so that the robots meet exactly at the centroid. Here the virtual robot or the leader says where the formation is.

---

## 10. Experiments to try

After every change: `./start_container.sh upload`.

1. **Another shape:** change `shape` in `square.yaml` to `v_shape` and `size` to 0.7.
2. **Too small:** set `size: 0.4` in `square.yaml`. You get a warning, and the robots stop about 4 cm away from their
   places, because they push each other.
3. **Another gain:** add this to `leader_one_hears.yaml`. With a gain of 2 the robots are only half as far behind.

   ```yaml
   controller:
     consensus_gain: 2.0
   ```

4. **Two robots hear the leader:** add `leader` to herover_3 in `leader_one_hears.yaml`. Think first: who is the furthest behind now?
   (Calculated: R1 and R3 are 0.10 m behind, R2 and R4 0.15 m.)
5. **No spanning tree:** remove `leader` from herover_1 in `leader_one_hears.yaml`. The robots still make a square, but not around the Crazyflie, and they do not follow it.
6. **A faster leader:** set `velocity: 0.1` in `square_path.yaml`. Now the leader is as fast as the robots, so the distances get about
   twice as big, and a robot that is behind can only catch up when the leader waits.

### The real robots

Not tested yet. For the lab:

- Leave out `use_sim:=true`, and do not start terminal 1.
- The real Crazyflie accelerates and brakes smoothly on every part of the path. In the middle of a part it flies about twice as fast as `velocity`. With 0.05 m/s that is already the
  maximum speed of the herovers. Start with `velocity: 0.04` in `square_path.yaml`, and make `run_time` longer (230 s).
- Put the Crazyflie at the first point of its path, looking along +x (yaw = 0), as the lab sheet says.
- If you press Ctrl+C in terminal 2, the script of the course lands the Crazyflie. In the simulator this worked. Keep the emergency stop ready anyway.

---

## 11. If something goes wrong

| Problem | Reason and solution |
|---|---|
| `waiting for the position of leader` | there is no Crazyflie. Start the simulator with the same experiment file, or check the real one |
| `waiting for the position of virtual` for a moment at the start | normal, the virtual robot starts at the same time |
| `two places in the formation are only ... m apart` | make `size` bigger |
| `Unknown shape` | a typing mistake in `shape`. The error shows the possible names |
| `This run has no virtual robot and no leader` | it is a run of Assignment 1. Use `plot_rendezvous` |
| the robots meet at one point and do not make a shape | the line `assignment: a2_formation` is missing in the config file |

More general problems are in [GUIDE_A1.md](GUIDE_A1.md#10-if-something-goes-wrong).
