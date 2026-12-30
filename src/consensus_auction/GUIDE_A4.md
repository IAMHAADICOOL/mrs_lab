# Lab 4, Assignment 4: Our own mission

This guide explains the mission of Assignment 4, how to run it in the simulator and on the real robots, and what the
results mean. The auction and the controllers are the ones of Assignment 3, so read [GUIDE_A3.md](GUIDE_A3.md) first.

**Contents**

1. [What the assignment asks](#1-what-the-assignment-asks)
2. [Run it in the simulator](#2-run-it-in-the-simulator)
3. [The mission](#3-the-mission)
4. [The results](#4-the-results)
5. [Why the position of a new task matters](#5-why-the-position-of-a-new-task-matters)
6. [On the real robots](#6-on-the-real-robots)
7. [What is new in the code](#7-what-is-new-in-the-code)
8. [The config files](#8-the-config-files)
9. [Experiments to try](#9-experiments-to-try)
10. [If something goes wrong](#10-if-something-goes-wrong)
11. [Notes for the report](#11-notes-for-the-report)

---

## 1. What the assignment asks

| The lab sheet asks for | Here |
|---|---|
| Our own mission with at least 10 tasks | 13 tasks |
| At least 3 multi-robot (MR) tasks | 4 MR tasks: two lines, a triangle and a square |
| 4 herovers | all four work together in the last task |
| Test it in simulation | done, section 4 |
| Test it with real herovers | **not done yet**, section 6 |
| Comment on the differences from the simulation | after the real run, with `plot_compare` |

---

## 2. Run it in the simulator

**Terminal 1: load the container and start the simulator**

```bash
cd ~/University_of_Zagreb/mrs_ws/src/consensus_auction
./start_container.sh
ros2 launch consensus_auction sim.launch.py experiment:=a4_own_mission/mission.yaml
```

**Terminal 2: the auction, the robots and RViz**

```bash
docker exec -it mrs_hero_container bash
ros2 launch consensus_auction run.launch.py experiment:=a4_own_mission/mission.yaml bag_name:=my_a4 use_sim:=true
```

The mission needs a bit less than three minutes. The run stops by itself when all tasks are finished.

**The plots,** when the run is over:

```bash
ros2 run consensus_auction plot_mission --bag_name my_a4
```

![RViz](guide_images/a4_rviz.png)

Here, herover_1 and herover_2 work on T7. herover_4 waits at its place in T6, and herover_3 is still driving to its place (the empty green ring).
The two arrows at herover_3 mean: it hears the virtual robot at T6, and herover_4, which has already arrived.
What the colours mean is in [GUIDE_A3.md](GUIDE_A3.md#what-you-see-in-rviz).

---

## 3. The mission

After a storm, four robots put a warehouse in order again.

| Layer | Tasks | Story | Robots | Duration |
|---|---|---|---|---|
| 1 | T1, T2, T3 | look at the damage | 1 each | 10 s each |
| 1 | T4, T5 | look at the damage | 1 each | 5 s each |
| 2 | **T6** | put up a fallen shelf | 2, horizontal line | 15 s |
| 2 | **T7** | put up another shelf | 2, vertical line | 15 s |
| 3 | T8, T9, T10 | check the places again | 1 each | 10 s, 20 s, 5 s |
| 4 | **T11** | close off a dangerous corner | 3, triangle | 20 s |
| 4 | T12 | one last check | 1 | 5 s |
| 5 | **T13** | lift a heavy box | 4, square | 20 s |

An arrow in this picture means "must be finished before":

![task graph](guide_images/a4_task_graph.png)

- The whole mission fits into the 4x4 m arena, so it can also be done with the real robots.
- T6 and T7 are in the same layer and need two robots each. So all four robots are busy at the same time, in two teams.
- T13 needs all four robots. Everybody has to wait for the last one.

---

## 4. The results

All runs are from the simulator.

| Experiment | What is different | Planned makespan | Actual makespan | Smallest distance of two robots |
|---|---|---|---|---|
| `mission` | | 163.7 s | 159.1 s | 0.56 m |
| `append` | a new task can only go to the end of a schedule | 207.9 s | 196.3 s | 0.44 m |
| `no_early_travel` | a robot waits at its old place until its next task is free | 211.9 s | 199.4 s | 0.56 m |

`mission` was run twice: 159.1 s and 159.0 s. The other two were run once.

In all these runs:

- All 13 tasks were finished, and no task started before its predecessors were finished.
- The robots of an MR task started within 0.1 s.
- Two herovers touch at 0.34 m, so there was no collision.
- The robots were at most 4 cm from their places when an MR task started, and exactly at their places when it ended.

All bids and schedules are calculated step by step in [HAND_CALCULATION_A4.md](HAND_CALCULATION_A4.md).

### The plan

![planned schedule](guide_images/a4_schedule_planned.png)

Light colour = driving, striped = waiting, full colour = working.

### The paths

![paths](guide_images/a4_trajectories.png)

### Plan and reality

![comparison](guide_images/a4_schedule_comparison.png)

The mission is 4.6 s faster than planned. The reason is the same as in Assignment 3: the plan uses the **centre** of a formation, but a robot drives to
its own **place** in it. herover_2 is the last robot that arrives at T7 and at T13, so it decides when the mission ends:

| Drive of herover_2 | To the centre (plan) | To its place (reality) | Saved |
|---|---|---|---|
| T1 to T7 | 1.70 m, 17.0 s | 1.44 m, 14.4 s | 2.6 s |
| T12 to T13 | 1.34 m, 13.4 s | 1.13 m, 11.3 s | 2.1 s |

A place can also be farther away than the centre. herover_3 drives 2.35 m to its place in T6 and not 2.30 m, so T6 starts 0.6 s later
than planned.

---

## 5. Why the position of a new task matters

A bidder tries a new task at every position in its schedule (`insertion: best`). With `insertion: append` it only tries the end. In the given
mission of Assignment 3 both give the same plan. Here they do not:

![mission against append](guide_images/a4_best_against_append.png)

These are the actual schedules. The first row of every robot is `mission`, the second row is `append`.

**Until round 9 both auctions are the same.** herover_2 has already won T10. Now T9 is for sale:

| | Schedule of herover_2 | Its bid | T9 is finished at |
|---|---|---|---|
| `best` | T9, then T10. The new task goes **before** T10 | 115.1 s | 99.5 s |
| `append` | T10, then T9. The new task must go to the end | 116.4 s | 116.4 s |

The bids are almost equal. But T11 must wait for T9, and T9 is now finished 17 s later. This changes the next layer, where T11
and T12 are for sale:

| | What is sold first | Who does T11 | T11 starts at |
|---|---|---|---|
| `best` | T11, because its bids are the smallest (119.5 s) | herover_1, herover_3, herover_4. The last one arrives just when T9 is finished | 99.5 s |
| `append` | T12 to herover_3, because its bid is the smallest (107.6 s) | the three robots that are left. herover_2 is one of them, and it first has to drive 2.8 m from T9 | 144.4 s |

So 1.3 s in one bid become 44 s in the whole mission.

### Is `best` always better?

**No.** This mission was chosen on purpose, because it shows a big difference. A computer search tried many missions with the same task graph, but
other places and durations. In 83,491 random missions, the planned makespan with `best` was:

| Compared with `append` | How often |
|---|---|
| equal | 89 % |
| shorter | 7 % |
| **longer** | 4 % |

On average, `best` was only 0.3 s shorter, with a makespan of about 199 s.

How can it be longer? The auction is **greedy**: it takes the best bid of this round, and does not look at the later layers. A choice that is good now
can be bad later. So the auction gives a good plan, but not always the best one.

### Early travel

In the given mission, early travel did not make the planned makespan shorter. Here it does: 163.7 s with it, 211.9 s without it. Without it, a
robot stands still while others work on the predecessors of its next task. The drive only begins after that. Other bids then win too, so
the robots also get different tasks.

---

## 6. On the real robots

**Not tested yet.** The programs are the same. Only `use_sim:=true` is left out.

**Before the run**

- [ ] Put the herovers at the start positions of the config file: x = -1.2, -0.4, 0.4 and 1.2 m, all at y = -1.5 m. A few centimetres of error are no problem,
      because the bidders use the measured positions. With errors up to 10 cm, the calculated makespan of `mission` was at most 166.6 s.
- [ ] Start the programs of the real robots with the empty map. They give the positions and send the commands to the robots. The steps are in the main
      [README.md](../../README.md#real-herovers-assignments-1-2-and-4).
- [ ] Check that the motion capture sees all four robots.
- [ ] Check that the arena is empty. The robots avoid each other, but no obstacles.
- [ ] Do not start the simulator (terminal 1). Keep a hand on Ctrl+C: then all robots get zero velocity. This was tested only in the
      simulator, so keep the emergency stop of the lab ready too.

**First only the plan.** Write this into `mission.yaml`, and upload again:

```yaml
mission:
  drive: false
```

Now the auction runs, but no robot moves. If the plan looks right (about 164 s), remove these lines again.

**The run**

```bash
ros2 launch consensus_auction run.launch.py experiment:=a4_own_mission/mission.yaml bag_name:=a4_real
```

Take a video, the report needs one.

**Compare it with the simulation**

```bash
ros2 run consensus_auction plot_compare --first a4_mission --second a4_real
```

The pictures are in `results/compare_a4_mission_a4_real/plots`: the paths next to each other, and the schedules of both runs in one picture.
The terminal shows the start of every task in both runs, and the difference.

**What could be different from the simulation**

These are ideas to check. They are not results.

| What can happen | Where you would see it |
|---|---|
| wheels slip, or a robot drives slower than it is told | tasks start later. The delay grows from layer to layer |
| the measured position shakes or is late | a robot needs longer to come closer than 5 cm to its place: a longer `TRAVELLING` |
| robots accelerate slowly (`max_acceleration: 0.2` in `common.yaml`) | a small delay at every start |
| messages are lost in the wireless network | MR robots do not start at the same time. The table of `plot_mission` shows this |

---

## 7. What is new in the code

The nodes are the ones of Assignment 3. Only these files are new or changed:

| File | What |
|---|---|
| `config/a4_own_mission/` | the three experiments |
| `plotting/plot_compare.py` | **new:** compares two runs |
| `plotting/plot_mission.py` | the lines that draw the tasks are now a function of their own, `draw_tasks`, so that `plot_compare` can use them too |
| `auctioneer_node.py` | the message `waiting for an answer of ...` now comes only after 2 seconds. Before, it could appear for a moment although everything was fine |

### `plot_compare.py`

It works for all assignments. Both runs must be of the same kind:

| Kind of run | Pictures |
|---|---|
| rendezvous (A1) | paths, distance of the worst robot to the middle of the group |
| formation (A2) | paths, distance of the worst robot to its place |
| mission (A3, A4) | paths, schedules |

| Function | What it does |
|---|---|
| `read_two_names` | reads `--first` and `--second` from the command line |
| `make_label` | the name of the run and `(simulation)` or `(real robots)`. The settings of a run are saved with its bag, so the program knows which one it was |
| `get_kind` | mission, formation or rendezvous. It looks at what is in the settings: tasks, or a centre that the robots follow |
| `plot_both_paths` | two pictures next to each other. `sharex` and `sharey` give both the same limits, so a difference is easy to see |
| `read_actual_schedule` | the times at which the robots really drove, waited and worked |
| `plot_both_schedules` | two rows for every robot. `row + 0.85` puts the second row just below the first one, and `row + 2.1` leaves a gap before the next robot |
| `print_both_times` | the table in the terminal. An MR task has one start time for each robot. The latest one counts (`max`), because then the whole team works |
| `compute_error` | one number for every moment: the distance of the robot that is farthest away. For A2 from its place, for A1 from the middle of the group |
| `plot_both_errors` | both curves in one picture |
| `main` | reads both runs, stops if they are of different kinds, and calls the functions above |

---

## 8. The config files

| File | What it changes |
|---|---|
| `mission.yaml` | the whole mission |
| `append.yaml` | `based_on: a4_own_mission/mission.yaml`, and `insertion: append` |
| `no_early_travel.yaml` | the same, and `early_travel: false` |

One task looks like this:

```yaml
T11: {location: [1.0, -1.1], duration: 20, robots: 3, formation: triangle, size: 0.9, after: [T8, T9]}
```

| Word | Meaning |
|---|---|
| `location` | the place. For a formation, its centre |
| `duration` | how long the robots work, in seconds |
| `robots`, `formation`, `size` | only for MR tasks: how many robots, which shape, how big in metres |
| `after` | the tasks that must be finished before |

**Rules for your own tasks**

- Keep all places at least 0.45 m away from the walls (|x| and |y| up to 1.55 m). For a formation, check the places of the robots and not only the centre.
- Tasks that are done at the same time should be at least 0.65 m apart. Closer than 0.5 m, the robots push each other away.
- `run_time` is a safety limit. It must be longer than the mission.

---

## 9. Experiments to try

| Change | What to look at |
|---|---|
| run `append.yaml`, then `plot_compare --first my_a4 --second ...` | T9, T11 and the makespan |
| run `no_early_travel.yaml` | the white gaps in the schedule |
| change one start position by 0.5 m | do the same robots win the same tasks? |
| `mission: {drive: false}` | only the plan, ready in a few seconds. Good for trying many changes |
| remove T9 from `after` of T11 | T11 can start earlier. How much shorter is the mission? |
| `duration: 40` for T8 | who has to wait now? |

---

## 10. If something goes wrong

| Problem | Reason and solution |
|---|---|
| `These runs are from different assignments, they cannot be compared` | `plot_compare` needs two runs of the same kind |
| your plan is not 163.7 s | the simulator was started with another experiment file, so the robots stand somewhere else |
| `waiting for the bidder of ...` with real robots | this robot has no position. Check the motion capture and the name of the robot |
| real robots do not move, but the auction is finished | look for `drive: false` in the config file |

More problems are in [GUIDE_A3.md](GUIDE_A3.md#11-if-something-goes-wrong).

---

## 11. Notes for the report

| Topic | What to say | Where |
|---|---|---|
| The mission | 13 tasks, 4 of them MR, 5 layers. Story, table and task graph | section 3 |
| All positions against `append` | 163.7 s and 207.9 s planned, 159.1 s and 196.3 s actual. Explain it with T9 | section 5 |
| Be honest about this comparison | the mission was chosen to show the difference. In most random missions there is none, and sometimes `append` is better | section 5 |
| The auction is greedy | it does not look at later layers, so the plan is not always the best one | section 5 |
| Early travel | 163.7 s with it, 211.9 s without it (planned). Actual: 159.1 s and 199.4 s | section 5 |
| Plan against simulation | 4.6 s faster, because the places are closer than the centres | section 4 |
| Simulation against real robots | **still open**. The lab sheet asks for a comment on the differences | section 6 |

**Figures:** `task_graph.png`, `schedule_planned.png`, `schedule_comparison.png` and `trajectories.png` in `results/a4_mission/plots`, and
`schedules.png` in `results/compare_a4_mission_a4_append/plots`.
