# Lab 4, Assignment 3: The auction and the given mission

This guide explains how to run Assignment 3, how it works, and what every new file does. It uses the controller of
Assignment 2, so read [GUIDE_A2.md](GUIDE_A2.md) first.

**Contents**

1. [What the assignment asks](#1-what-the-assignment-asks)
2. [Run it](#2-run-it)
3. [The idea behind it](#3-the-idea-behind-it)
4. [The auction with real numbers](#4-the-auction-with-real-numbers)
5. [The results](#5-the-results)
6. [What is new: files, nodes and topics](#6-what-is-new-files-nodes-and-topics)
7. [The new code, file by file](#7-the-new-code-file-by-file)
8. [What was added to the older files](#8-what-was-added-to-the-older-files)
9. [The config files](#9-the-config-files)
10. [Experiments to try](#10-experiments-to-try)
11. [If something goes wrong](#11-if-something-goes-wrong)
12. [Notes for the report](#12-notes-for-the-report)

---

## 1. What the assignment asks

| The lab sheet asks for | Where |
|---|---|
| A central auctioneer and decentralized bidders (sIA) | `auctioneer_node.py`, `bidder_node.py` |
| Task sets T_F, T_L, T_H from the precedence constraints | `task_graph.py` |
| A bidder tries a new task at all positions of its schedule | `schedule.py` |
| Multi-robot (MR) tasks: the best n bids win, and all start together | `winners.py`, `auctioneer_node.py` |
| The robots do the formations with the consensus controller | `controller_node.py` |
| A picture of the planned schedules | `plot_mission.py` |
| The given mission with 10 tasks, in simulation | `config/a3_given_mission/mission.yaml` |

Three words that are used everywhere:

- **SR task:** a single-robot task. One robot drives there and works.
- **MR task:** a multi-robot task. Two or more robots make a formation there and work together.
- **Makespan:** the time when the last task is finished.

---

## 2. Run it

**Terminal 1: load the container and start the simulator**

```bash
cd ~/University_of_Zagreb/mrs_ws/src/consensus_auction
./start_container.sh
ros2 launch consensus_auction sim.launch.py experiment:=a3_given_mission/mission.yaml
```

**Terminal 2: the auction, the robots and RViz**

```bash
docker exec -it mrs_hero_container bash
ros2 launch consensus_auction run.launch.py experiment:=a3_given_mission/mission.yaml bag_name:=my_mission use_sim:=true
```

The auction needs less than a second. Then the robots drive for a bit more than two minutes. **The run stops by itself**
when all tasks are finished.

**The plots,** when the run is over:

```bash
ros2 run consensus_auction plot_mission --bag_name my_mission
```

### What you see in RViz

![RViz](guide_images/a3_rviz.png)

| Drawing | Meaning |
|---|---|
| small disc with T1, T2, ... | a task: **white** = not started, **red** = a robot is working on it, **gray** with `done` = finished |
| text above a robot | its task and its state, for example `T7:READY` |
| coloured ring | the place where the robot of this colour is driving to |
| white arrow from a task to a robot | the robot hears the virtual robot, which stands at its task. The arrow disappears when the robot is closer than 0.34 m |
| white arrow from robot A to robot B | B hears A. Only the robots of one formation hear each other |

---

## 3. The idea behind it

### 3.1 First the plan, then the mission

There are two parts, one after the other (tip 8 of the lab sheet):

1. **The auction** decides which robot does which task, and in which order. No robot moves.
2. **The mission:** every robot goes through its own schedule, task by task.

### 3.2 The layers

Some tasks must wait for others. T7 can only start when T1 and T2 are finished. This makes a graph:

![task graph](guide_images/a3_task_graph.png)

The auctioneer divides the tasks into three sets:

| Set | Meaning | At the start |
|---|---|---|
| T_F | free tasks: they wait for nobody. They are sold now | T1 to T6 |
| T_L | the next layer: free when T_F is done | T7, T8 |
| T_H | hidden: all others | T9, T10 |

When T_F is sold, its tasks are taken out of the graph, and the three sets are made again. Now T7 and T8 are free.

### 3.3 One round of the auction

In every round, **one task** is sold:

```
auctioneer:   "T1 to T6 are for sale"
herover_1:    "I would take T6, then I am finished after 16.2 s"
herover_2:    "I would take T6, then I am finished after 19.1 s"
herover_3:    "I would take T6, then I am finished after 12.1 s"      <- the smallest makespan wins
herover_4:    "I would take T6, then I am finished after 16.2 s"
auctioneer:   "T6 goes to herover_3"
```

Then the next round starts with the tasks that are left. When the layer is empty, every bidder **locks** its schedule: these
tasks can not move any more. Then the next layer is sold.

The auctioneer never decides how a robot plans. It only compares the numbers. The bidders make the plans, so
the calculation is decentralized.

### 3.4 How a bidder calculates its bid

For every task in the offer, a bidder asks: *when would I be finished with everything, if I also do this task?* It
tries the new task at **every position** in its schedule. For a schedule with T4 and a new task T1:

```
T1 first:   start -> T1 -> T4     finished after 61.2 s
T1 last:    start -> T4 -> T1     finished after 45.8 s     <- better, so this is the bid for T1
```

It does this for every offered task, and bids only on its best one.

The times of one task in a schedule:

```
travel_start    arrival        start         end
     |------------|-------------|-------------|
        driving       waiting       working
```

```
arrival = travel_start + distance / 0.1 m/s
start   = the later one of:  arrival,  all predecessors finished
end     = start + duration
```

### 3.5 Early travel

A robot does not wait at its old task until the next one is free. It already drives there and waits at the new place. So
it can start as soon as the predecessors are finished. This is the bar "waiting" in the schedule.

### 3.6 MR tasks

An MR task is offered like any other task, but some things are different:

- **n winners:** a task for 2 robots goes to the 2 best bids.
- **The changed bid:** all robots start together, so they have to wait for the slowest one. The auctioneer
  tells all winners the makespan and the start time of the slowest one.
- **Places:** the auctioneer calculates the places of the formation (with `formations.py` from Assignment 2) and
  decides who stands where. It takes the solution with the shortest way for all robots together.
- **Only one task per robot in a layer with an MR task.** If a robot could put another task before the MR task,
  it would arrive later than the auctioneer has told the others.
- **Too few bids:** maybe 2 robots bid on T7 and 2 on T8, but both need 3. Then the auctioneer offers one of them
  alone, and everybody has to bid on it.

### 3.7 How the robots keep the order during the mission

The real robots are never exactly as fast as in the plan. So nobody starts by the clock. Every robot
tells everybody 10 times per second what it is doing, and which tasks it has finished:

| State | Meaning |
|---|---|
| `IDLE` | no task |
| `TRAVELLING` | it drives to its place |
| `READY` | it is at its place and waits |
| `WORKING` | it works, for as long as `duration` says |

A robot goes from `READY` to `WORKING` when **both** are true:

1. All predecessors of the task are finished. With the award, the auctioneer told the winner which robots do them.
2. For an MR task: all teammates are also at their places.

This is tip 10a: the robots inform each other. With `start_permission: auctioneer`, the auctioneer checks the same two
things and gives the permission (tip 10b).

### 3.8 How the robots drive

This is the consensus controller of Assignment 2. **The formulas are exactly the same functions.** Only the
adjacency matrix and the offsets change with every task (tip 3):

| The robot | hears | its offset |
|---|---|---|
| has no task | nobody (all a_ij = 0) | (0, 0) |
| does an SR task | the virtual robot, which stands at the task | (0, 0) |
| does an MR task | the virtual robot, which stands at the centre, and every teammate that has already arrived | its place in the formation |

With only the virtual robot, the consensus is the P controller `velocity = goal - position`, as in `virtual_robot_p.yaml`.

**Why is a teammate only heard after it has arrived?** R3 waits at its place of T8, and R4 is still 2 m
away. If R3 listened to R4, the consensus would say "R4 is too far away, drive towards it", and R3 would leave its place.

The separation always works, for all robots. A robot without a task also makes room for the others.

---

## 4. The auction with real numbers

This is the real output of the auctioneer for the given mission.

**Layer 1: T1 to T6**

| Round | herover_1 | herover_2 | herover_3 | herover_4 | Sold |
|---|---|---|---|---|---|
| 1 | T6, 16.2 | T6, 19.1 | **T6, 12.1** | T6, 16.2 | T6 to R3 |
| 2 | **T4, 25.0** | T4, 30.0 | T4, 35.1 | T4, 30.5 | T4 to R1 |
| 3 | T1, 45.8 | T2, 44.1 | T2, 42.1 | **T2, 41.1** | T2 to R4 |
| 4 | T1, 45.8 | **T1, 45.3** | T5, 47.1 | T3, 64.1 | T1 to R2 |
| 5 | T3, 70.3 | T3, 80.7 | **T5, 47.1** | T3, 64.1 | T5 to R3 |
| 6 | T3, 70.3 | T3, 80.7 | T3, 87.4 | **T3, 64.1** | T3 to R4 |

**Layer 2: T7 and T8, both for 2 robots**

| Round | herover_1 | herover_2 | herover_3 | herover_4 | Sold |
|---|---|---|---|---|---|
| 7 | **T7, 60.3** | **T7, 71.5** | T8, 79.1 | T8, 99.1 | T7 to R1 and R2 |
| 8 | busy | busy | **T8, 79.1** | **T8, 99.1** | T8 to R3 and R4 |

In round 7, R1 could finish T7 after 60.3 s, but R2 needs until 71.5 s. So the changed bid is 71.5 s for both, and both start at
71.5 - 15 = 56.5 s.

**Layer 3: T9 for 3 robots, and T10**

| Round | herover_1 | herover_2 | herover_3 | herover_4 | Sold |
|---|---|---|---|---|---|
| 9 | **T10, 107.1** | T10, 109.6 | T10, 123.0 | T10, 130.1 | T10 to R1 |
| 10 | busy | **T9, 119.1** | **T9, 134.1** | **T9, 136.6** | T9 to R2, R3 and R4 |

The planned makespan of the mission is **136.6 s**.

All bids of all rounds are calculated step by step in [HAND_CALCULATION_A3.md](HAND_CALCULATION_A3.md).

**Check one number:** the bid of R1 for T4 in round 2. R1 starts at (0.5, 0.5) and T4 is at (0.5, 2.5). That is 2.0 m, so 20 s at 0.1 m/s,
and 5 s of work: 25.0 s.

---

## 5. The results

All runs are from the simulator.

| Experiment | Planned makespan | Actual makespan | Smallest distance of two robots |
|---|---|---|---|
| `mission` | 136.6 s | 133.2 s | 0.44 m |
| `auctioneer_permission` | 136.6 s | 132.8 s | 0.45 m |
| `no_early_travel` | 136.6 s | 135.8 s | 0.45 m |

In all three runs:

- All 10 tasks were finished, and no task started before its predecessors were finished.
- The robots of an MR task started within 0.1 s.
- Two herovers touch at 0.34 m, so there was no collision.

In `mission`, the robots were at most 4 cm from their places when an MR task started, and exactly at their places when it ended.

### The plan

![planned schedule](guide_images/a3_schedule_planned.png)

Light colour = driving, striped = waiting, full colour = working. R1 and R2 start T7 together, R3 and R4 start T8 together, and R2, R3 and R4 start T9 together.

### The paths

![paths](guide_images/a3_trajectories.png)

The dashed shapes are the formations. The lines are not always straight, because robots that come close drive around each other.

### Plan and reality

![comparison](guide_images/a3_schedule_comparison.png)

| Task | Planned start | Actual start | Difference |
|---|---|---|---|
| T1 | 40.3 s | 41.2 s | +0.9 s |
| T2 | 36.1 s | 38.8 s | +2.7 s |
| T3 | 59.1 s | 61.9 s | +2.8 s |
| T4 | 20.0 s | 20.1 s | +0.1 s |
| T5 | 42.1 s | 46.2 s | +4.1 s |
| T6 | 7.1 s | 7.0 s | -0.1 s |
| T7 | 56.5 s | 53.8 s | -2.7 s |
| T8 | 84.1 s | 82.8 s | -1.3 s |
| T9 | 116.6 s | 113.2 s | -3.4 s |
| T10 | 102.1 s | 99.4 s | -2.7 s |

The plan is an estimate, made before the robots move. It simplifies two things:

| The plan assumes | In reality | Effect |
|---|---|---|
| robots drive in straight lines and never meet | they drive around each other | slower |
| for an MR task, a robot drives to the **centre** of the formation | it drives to its own **place**, which can be closer | faster |

**Why is the mission 3.4 s faster than planned?** Follow herover_4. It is the last robot to arrive at T8 and at T9, so it decides when the
mission ends. Its tasks are T2 → T3 → T8 → T9:

| Part | Planned | Actual | Difference |
|---|---|---|---|
| until T3 starts | 59.1 s | 61.9 s | **+2.8 s** |
| drive from T3 to T8 | 20.0 s | 15.9 s | **-4.1 s** |
| drive from T8 to T9 | 17.5 s | 15.4 s | **-2.1 s** |
| together | | | **-3.4 s** |

- **+2.8 s:** herover_4 meets herover_3 near T6, and they drive around each other. This is also why T2 and T5 start later than planned.
- **-4.1 s:** from T3 to the centre of T8 it is 2.0 m, so 20 s. But the place of herover_4 is the upper end of the line, 0.4 m before the
  centre. It drives only 1.6 m.
- **-2.1 s:** the same at T9. Its place in the triangle is closer than the centre.

The working times are the same in both. T10 also starts earlier than planned, because it waits for T8, and T8 is finished earlier.

**Why does the plan use the centre?** A bidder does not know its place yet when it makes its bid. The places are given out after the winners are
known. The lab sheet also says that the bidders should use the centre.

### With and without early travel

![no early travel](guide_images/a3_no_early_travel.png)

The white gaps are robots that stand at their old task, because the predecessors of their next task are not finished.

| | Early travel | No early travel |
|---|---|---|
| T7 starts (planned) | 56.5 s | 63.3 s |
| T10 is finished (planned) | 107.1 s | 123.0 s |
| Planned makespan | 136.6 s | 136.6 s |

Some tasks are earlier with early travel, but the planned makespan is the same. The reason is R4: it is always the last robot to arrive, and
it never has to wait. So nothing can be saved there. In a mission where the slowest robot has to wait, early travel also
makes the makespan shorter.

### Who gives the permission?

With `auctioneer_permission` the result is practically the same (0.4 s difference). The difference is who is needed: with tip 10b,
no robot can start a task without the auctioneer. With tip 10a, the robots decide among themselves, and the auctioneer only watches. (Our launch
file still stops everything when the auctioneer stops, because this is how a run ends.)

---

## 6. What is new: files, nodes and topics

```
consensus_auction/
├── config/a3_given_mission/      three experiment files
├── rviz/lab4_mission.rviz        the view of RViz, for a bigger area
└── consensus_auction/
    ├── a3_auction/
    │   ├── task_graph.py         reads the tasks, makes the graph and T_F, T_L, T_H
    │   ├── schedule.py           calculates the times, finds the best position for a new task
    │   ├── winners.py            who wins, and who stands where in the formation
    │   ├── mission_checks.py     "is this task finished?", "is the team complete?"
    │   ├── auctioneer_node.py    the auctioneer
    │   ├── bidder_node.py        the bidder of one robot: makes the bids, then executes the schedule
    │   └── controller_node.py    drives one robot. Copied from Assignment 2 and changed
    └── plotting/
        ├── read_mission.py       reads the planned and the actual schedule from the bag
        └── plot_mission.py       the plots
```

The first four files contain only rules and calculations, no ROS nodes. So they are easy to read, and the nodes stay short.

| Node | How many | Job |
|---|---|---|
| `auctioneer_node` | 1 | sells the tasks, then watches the mission |
| `bidder_node` | 1 per robot | the "brain" of the robot: its bids, its schedule, what it does next |
| `controller_node` | 1 per robot | the "legs" of the robot: calculates the velocity |
| `visualizer` | 1 | draws in RViz |

For 4 herovers, these are 10 nodes.

| Topic | From → to | Message | What it says |
|---|---|---|---|
| `/auction/task_list` | auctioneer → bidders | `TaskList` | these tasks are for sale. Without tasks: lock your schedule |
| `/auction/bid` | bidder → auctioneer | `Bid` | my best task, and my makespan with it |
| `/auction/award` | auctioneer → bidders | `Award` | who won, the start time, the places, and who does the predecessors |
| `/auction/schedule` | bidder → auctioneer | `Schedule` | my locked schedule of this layer |
| `/mission/start` | auctioneer → bidders | `Empty` | all tasks are sold, go |
| `/mission/status` | bidder → everybody | `TaskStatus` | my task, my state, everything I have finished |
| `/mission/permission` | auctioneer → bidders | `String` | this task may start (only for tip 10b) |
| `/herover_1/formation_command` | bidder → controller of the same robot | `FormationCommand` | where the virtual robot is, whom to hear, the offsets |

If you have little time, read `schedule.py`, then `winners.py`, then `bidder_node.py`.

---

## 7. The new code, file by file

### 7.1 `task_graph.py`: the tasks and their order

[Open the file](consensus_auction/a3_auction/task_graph.py)

| Function | What it does |
|---|---|
| `read_tasks` | makes one `Task` message for every line under `tasks:` in the config file. `settings.get('robots', 1)` means: if there is no `robots`, use 1 |
| `build_task_graph` | every task is a node, and every `after` is an arrow. It uses `networkx` (tip 6) |
| `check_tasks` | stops with a clear message if the config file has a mistake: an unknown task, tasks that wait for each other in a circle, or too few robots |
| `find_free_tasks` | the `free(T)` of the lab sheet: all tasks with **in-degree 0**, so no arrow points to them |
| `remove_tasks` | a copy of the graph without some tasks |
| `make_task_sets` | T_F, T_L and T_H |
| `find_layers` | all layers, only for the picture |

The three sets are made exactly as in the lab sheet:

```python
free_tasks = find_free_tasks(graph)                      # T_F = free(T)
graph_without_free = remove_tasks(graph, free_tasks)     # T without T_F
next_tasks = find_free_tasks(graph_without_free)         # T_L = free(T without T_F)
```

When T1 and T2 are removed, their arrows to T7 disappear too. Then T7 has in-degree 0 and is free.

### 7.2 `schedule.py`: the times

[Open the file](consensus_auction/a3_auction/schedule.py)

- **`ScheduledTask`** is one task in the schedule of one robot: the task, its four times (`travel_start` = it starts to
  drive there, `arrival` = it arrives, `start` = it starts to work, `end` = it is finished), and for MR tasks the place, the teammates and the
  common start time (`group_start`).
- **`StartPoint`** says where and when the robot is free: at the beginning its start position and time 0, later the end of the
  locked schedule.

**`calculate_times(...)`** goes through the list, one task after the other:

```python
scheduled.arrival = scheduled.travel_start + distance / speed
scheduled.start = max(scheduled.arrival, task.earliest_start, scheduled.group_start)
scheduled.end = scheduled.start + task.duration
```

`max` takes the latest of the three: the robot is there, all predecessors are finished, and the group is complete. Then the
end of this task is the beginning of the next one.

**`find_best_position(...)`** tries every position and keeps the best one:

```python
for position in positions:
    tried_list = insert_at(scheduled_tasks, position, new_task)
    makespan, distance = calculate_times(tried_list, ...)
```

With 2 tasks in the list there are 3 positions: 0 (first), 1 (between them) and 2 (last). That is why it is
`range(len(scheduled_tasks) + 1)`.

**`is_better(...)`** compares two results. The smaller makespan wins. If they are equal, the shorter way wins.

"Way" means the driving distance in metres: how far the robot drives in total for the tasks in its plan. If two options finish at the
same time, the bidder takes the one with less driving.

*How can two options finish at the same time?* Through waiting. For example, a robot can choose between two tasks. Both take 5 s, and
neither may start before 60 s:

| | Distance | Arrives | Waits until | Finished |
|---|---|---|---|---|
| Task A | **1 m** | 10 s | 60 s | **65 s** |
| Task B | 4 m | 40 s | 60 s | **65 s** |

The makespan is 65 s for both, so it cannot decide. But for task A the robot drives only 1 m, and for task B 4 m. So it bids on task A.
It is finished at the same time, but it uses less battery and has less chance of meeting other robots.

### 7.3 `winners.py`: the decision of the auctioneer

[Open the file](consensus_auction/a3_auction/winners.py)

**`choose_winners(bids, tasks)`** does this for every offered task:

1. Collect all bids for this task.
2. Are there fewer bids than robots needed? Then this task cannot be sold now.
3. Sort the bids and take the first n. The last one of them is the slowest robot, and its makespan counts for the group.

In the end, the task with the smallest makespan is sold. For an SR task n is 1, so the same code works for both.

**`get_sorting_key(bid)`** says how to sort: first by makespan, then by the length of the way, then by the name. The name only
makes sure that the result is always the same.

**`give_places(task, winning_bids)`** decides who stands where. `itertools.permutations` gives all possible orders of the places: 2 for two
robots, 6 for three, 24 for four. The order with the shortest way for all robots together is used.

### 7.4 `mission_checks.py`: small questions

[Open the file](consensus_auction/a3_auction/mission_checks.py)

These functions look at the last `TaskStatus` of every robot:

| Function | Question |
|---|---|
| `has_finished` | Has this robot finished this task? |
| `are_all_finished` | Are all of these tasks finished? |
| `is_at_task` | Is this robot at its place for this task? (`READY` or `WORKING`) |
| `are_all_at_task` | Is the whole team there? |

The bidders use them for tip 10a and the auctioneer for tip 10b. The rules are the same, only the one who checks is different.

### 7.5 `auctioneer_node.py`

[Open the file](consensus_auction/a3_auction/auctioneer_node.py)

It goes through four phases: `connecting` → `auction` → `mission` → `finished`.

**Phase connecting.** `is_everybody_connected` waits until every bidder has sent a status and is subscribed to the topics.
Without this, the first offer could be lost, and the auction would wait for ever.

**Phase auction.** The functions call each other in this order:

```
start_layer            make T_F, T_L, T_H, and calculate when every task can start at the earliest
   └─> start_round     offer the tasks that are left  (or lock_layer, if there are none)
          └─> offer    publish the TaskList
                 ...   the bidders answer
bid_callback           count the bids. All here?
   └─> sell_one_task   choose the winners, publish the award, and start the next round
lock_layer             publish a TaskList without tasks: "lock your schedule"
                 ...   the bidders answer
schedule_callback      all schedules here? Remove the sold tasks from the graph -> start_layer
```

- **`earliest_start`** is the planned end of the latest predecessor. The predecessors are in older layers, so their times are already known.
- **`busy_robots`** are the robots that already won a task in a layer with an MR task. They may not bid any more in this layer.
- **If all robots are busy, but tasks are left:** the layer is locked anyway. The tasks that are left are still in the graph, so they are
  simply offered again in the next layer. The given mission does not need this, but other missions can.
- **`publish_award`** also adds the predecessors and the robots that do them, for example for T7: (T1, herover_2) and (T2, herover_4).

**Phase mission.** `watch_mission` waits until all robots have finished everything. With `start_permission: auctioneer` it also calls
`give_permissions`.

**Phase finished.** After 3 seconds, `signal.raise_signal(signal.SIGINT)` does the same as pressing Ctrl+C in this program. The launch file
sees that the auctioneer has stopped, and then stops everything else.

### 7.6 `bidder_node.py`

[Open the file](consensus_auction/a3_auction/bidder_node.py)

**Part 1: the auction**

| Function | What it does |
|---|---|
| `task_list_callback` | an offer has arrived. At the first one, it saves the start position of the robot |
| `answer_offer` | makes a bid, or locks the schedule |
| `make_bid` | tries every offered task and publishes the best one |
| `award_callback` | somebody won a task. If it was this robot, `add_to_schedule` puts it into the schedule |
| `lock_schedule` | sends the times to the auctioneer. The next layer starts where and when this one ends |

There are two lists: `locked_tasks` (older layers, never changed again) and `open_tasks` (this layer). New tasks are only put into
`open_tasks`.

**What is `awards_before`?** Offers and awards come on two different topics, so ROS does not promise which one arrives
first. If a bidder got the next offer before its own award, it would bid with an old schedule. So every offer says how many
awards were sent before it. A bidder that has not received all of them waits, and `award_callback` calls
`answer_offer` again.

**Part 2: the mission**

`step` runs 10 times per second:

1. `update_state`: is it time for the next state?
2. `publish_command`: tell the controller what to do.
3. `publish_status`: tell everybody what this robot is doing.

`update_state` is the table of section 3.7 as code:

```
IDLE        take the next task                                   -> TRAVELLING
TRAVELLING  closer than 5 cm to the place (is_at_place)?         -> READY
READY       predecessors finished and team complete (may_start)? -> WORKING
WORKING     duration over?                                       -> finished, take the next task
```

`publish_command` is the table of section 3.8 as code. For an SR task, `teammates` is empty, so the robot hears only the virtual robot.

### 7.7 `controller_node.py`

[Open the file](consensus_auction/a3_auction/controller_node.py)

This is a copy of `formation_node.py` from Assignment 2. The comment on top says what is different:

- Whom the robot hears, and the offsets, come from the bidder and not from the config file.
- The virtual robot has no node and no topic of its own. T7 and T8 are done at the same time, and each needs its own virtual
  robot. So its position is simply in the command.

`command_callback` writes the robot's row of the adjacency matrix again. First everything is set to 0, then the
virtual robot and the heard teammates get a 1:

```python
self.forget_everybody()                    # all a_ij = 0
self.heard_names.append('virtual')
...
for name in self.heard_names:
    self.adjacency_row[name] = 1
```

`compute_velocity` is the same as in Assignment 2. Without a task all a_ij are 0, so the consensus is (0, 0) and only the separation is left.

### 7.8 `plotting/read_mission.py` and `plotting/plot_mission.py`

[read_mission.py](consensus_auction/plotting/read_mission.py) makes two schedules with the same form:

- **planned:** from the `Schedule` messages.
- **actual:** from the `TaskStatus` messages. `add_status` saves the time when a robot is in a new state for the first time.

[plot_mission.py](consensus_auction/plotting/plot_mission.py) saves these pictures in `results/<bag_name>/plots`:

| Picture | Shows |
|---|---|
| `task_graph.png` | the tasks, their layers and the precedence constraints |
| `schedule_planned.png` | the planned schedules, like Figure 3 of the lab sheet |
| `schedule_comparison.png` | plan and reality, for every robot |
| `trajectories.png` | the paths, the tasks and the formations |
| `velocities.png` | commanded and actual velocities, as in Assignment 2 |

It also prints the times of every task, and checks that no task started too early (`check_precedence`).

---

## 8. What was added to the older files

Assignments 1 and 2 work as before. The new parts are only used if the config file asks for them.

| File | What is new |
|---|---|
| `common/config.py` | `based_on`: an experiment file can take everything from another one, and change only a few values |
| `common/visualizer_node.py` | draws the tasks, the state of every robot, its place and the arrow from its virtual robot, if the config file has `tasks` |
| `launch/run.launch.py` | starts the auctioneer, the bidders and the new controller. Stops everything when the auctioneer stops. Records the new topics |
| `plotting/draw_graphs.py` | `draw_task_graph` |
| `config/common.yaml` | the sections `auction` and `mission` |
| `consensus_auction_msgs` | `awards_before` in `TaskList`, and some comments. The other messages were already there |

---

## 9. The config files

| File in `config/a3_given_mission/` | What it is |
|---|---|
| `mission.yaml` | the mission of the lab sheet |
| `auctioneer_permission.yaml` | the same mission, the auctioneer gives the permission to start (tip 10b) |
| `no_early_travel.yaml` | the same mission, without early travel |

**One task is one line:**

```yaml
T7: {location: [2.0, 3.5], duration: 15, robots: 2, formation: line_horizontal, size: 0.8, after: [T1, T2]}
```

| Setting | Meaning |
|---|---|
| `location` | where the work is. For an MR task: the centre of the formation |
| `duration` | how long the work takes, in seconds |
| `after` | tasks that must be finished before. Without it, the task is free from the start |
| `robots` | how many robots. Without it: 1 |
| `formation`, `size` | only for MR tasks, the same words as in Assignment 2 |

The lab sheet does not give the size of the formations. 0.8 m for the lines and 0.9 m for the triangle keep the robots more than 0.5 m apart, so the
separation does not disturb them. T7 is horizontal and T8 vertical, as in Figure 4 of the sheet.

**The settings for planning and executing** are in [common.yaml](config/common.yaml). Every experiment file can change them:

| Setting | Values |
|---|---|
| `auction: insertion` | `best` = try all positions, `append` = only at the end |
| `auction: early_travel` | `true` or `false` |
| `mission: drive` | `false` = only the auction, the robots stay where they are |
| `mission: start_permission` | `robots` (tip 10a) or `auctioneer` (tip 10b) |
| `mission: arrive_distance` | how close a robot must be to its place, in metres |

**`based_on`** saves writing the mission again. This is the complete file `auctioneer_permission.yaml`, without the comments:

```yaml
based_on: a3_given_mission/mission.yaml

mission:
  start_permission: auctioneer
```

---

## 10. Experiments to try

After every change: `./start_container.sh upload`. If you change a start position, start the simulator again too.

1. **Only the plan:** set `mission: {drive: false}` in `mission.yaml`. The plan is ready after a few seconds, and `plot_mission`
   shows it. This is good for trying many missions quickly.
2. **Your own task:** add `T11: {location: [0.5, 1.5], duration: 5, after: [T4]}`. Look at the output of the auctioneer: R1 wins T11 in
   layer 2 and may not bid any more. Then T7 has only one bidder left, so it moves to the next layer.
3. **Another order:** write `after: [T10]` for T9. Now T9 is alone in layer 4. The planned makespan stays 136.6 s, because R1 does T10 while
   the others are still on their way to T9.
4. **A mistake:** write `after: [T9]` for T1. Now T1 waits for T9, and T9 waits (through T7) for T1. You get a clear error.
5. **Another formation:** `robots: 4, formation: square, size: 0.9` for T9. R1 wins T10 first, and then there are only
   three bidders for T9. So T9 moves to layer 4, and the planned makespan is 142.9 s.
6. **Only at the end:** `auction: {insertion: append}`. In this mission the plan is exactly the same. In the mission of Assignment 4 it makes a big difference, see [GUIDE_A4.md](GUIDE_A4.md#5-why-the-position-of-a-new-task-matters).

---

## 11. If something goes wrong

| Problem | Reason and solution |
|---|---|
| `waiting for the bidder of herover_1` again and again | the bidder does not know its position. Start the simulator with the same experiment file, and use `use_sim:=true` |
| `waiting for an answer of herover_1` | the program of this bidder has stopped. Look for an error above |
| `The tasks wait for each other in a circle` | a mistake in the `after` lists. The message shows the circle |
| `A task is after T99, but there is no task T99` | a typing mistake in an `after` list |
| `T9 needs 5 robots, but there are only 4` | make `robots` smaller, or add a robot |
| `two places are only ... m apart` | make the `size` of this task bigger |
| a robot stays `TRAVELLING` close to its place | another robot stands too close, and pushes it away. Move the tasks so that the places of robots that are there at the same time are more than 0.5 m apart |
| everything stops after 300 s, but the mission is not finished | `run_time: 300` is a safety limit. Make it bigger for a longer mission |

More general problems are in [GUIDE_A1.md](GUIDE_A1.md#10-if-something-goes-wrong).

---

## 12. Notes for the report

The report asks for changes compared with the algorithms from class, and for an analysis of the missions. These points belong there.

**Differences between plan and reality.** Section 5 has the numbers and the reasons. In short: driving around other robots costs time, and places that are
closer than the centre of a formation save time. The lab sheet expects a difference (tip 9).

**Decisions that the lab sheet leaves open**

| Topic | What the lab sheet says | What was done | Why |
|---|---|---|---|
| Work in an MR task | the robots clear the debris together in formation | they hold the formation and stand still for the whole duration | the sheet gives only one location for each task, no path. Ask the assistants if this is enough |
| Size of the formations | nothing | lines 0.8 m, triangle 0.9 m | the robots are more than 0.5 m apart, so the separation does not push them |
| When a robot has arrived | nothing | closer than 5 cm to its place | |
| Who stands where in a formation | the auctioneer sends the offsets | the order with the shortest way for all robots together | less driving |
| When teammates hear each other | a_ij = 1 for the robots that run the MR task | only after the teammate has arrived | a robot that is still far away would pull the others from their places |
| Too few bids for an MR task | nothing | this task is offered alone, so every robot that is still free bids on it | every robot sends only one bid, so the bids can be split, and the same offer would get the same bids for ever |
| All robots of an MR layer are busy, but tasks are left | the mission should not have this | these tasks move to the next layer | other missions can need it |

The last two cases do not happen in the given mission.

**Comparisons that can be discussed**

| Comparison | Result in this mission |
|---|---|
| Tip 10a against tip 10b | practically the same: 133.2 s and 132.8 s |
| With and without early travel | the same plan (136.6 s). In reality 133.2 s and 135.8 s, one run each |
| `insertion: best` against `append` | the same plan. The mission of Assignment 4 shows the difference (GUIDE_A4.md, section 5) |

**Figures:** `task_graph.png`, `schedule_planned.png`, `schedule_comparison.png` and `trajectories.png` in `results/a3_mission/plots`.
