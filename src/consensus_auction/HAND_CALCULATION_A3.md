# The given mission, calculated by hand

This document does the auction of `config/a3_given_mission/mission.yaml` on paper: all bids of all rounds, and the schedule of every
robot. Then it compares the numbers with the code and with the simulation, and explains the differences. How the code works is
in [GUIDE_A3.md](GUIDE_A3.md). The same for the mission of Assignment 4 is in [HAND_CALCULATION_A4.md](HAND_CALCULATION_A4.md).

R1 to R4 mean herover_1 to herover_4. All times are in seconds after the start of the mission.

**Contents**

1. [The result first](#1-the-result-first)
2. [The rules](#2-the-rules)
3. [The mission](#3-the-mission)
4. [The auction, round by round](#4-the-auction-round-by-round)
5. [The schedule of every robot](#5-the-schedule-of-every-robot)
6. [By hand and code: why they differ](#6-by-hand-and-code-why-they-differ)
7. [Plan and simulation: why they differ](#7-plan-and-simulation-why-they-differ)
8. [The other config files](#8-the-other-config-files)
9. [Check it yourself](#9-check-it-yourself)

---

## 1. The result first

| | Makespan |
|---|---|
| Plan, calculated by hand | **136.6 s** |
| Plan of the code | **136.58 s** |
| By hand, but every robot drives to its own place in a formation | **130.6 s** |
| Simulation | **133.2 s** |

- **By hand and code:** all 10 rounds have the same bids, the same winners and the same places in the formations. No bid differs by more than
  0.08 s. The only reason is rounding (section 6).
- **Plan and simulation:** the simulation is 3.4 s faster. Places that are closer than the centre save 6.0 s, and driving around
  other robots costs about 2.6 s (section 7).

---

## 2. The rules

These are the same rules that the bidders and the auctioneer use.

**Time for one task**

```
distance  = √( (x2 - x1)² + (y2 - y1)² )
drive     = distance / 0.1 m/s          so 1 m needs 10 s
arrive    = the time when the robot is free + drive
start     = the later one of:  arrive,  all predecessors are finished
end       = start + duration
```

**One bid**

1. The robot takes every task that is for sale, and tries it at **every position** between the tasks it has already won in this layer.
2. For each order it calculates when it would be finished with everything.
3. It bids on the task with the **smallest** end. If two are equal, the shorter way wins.

**One round**

- A task for 1 robot goes to the smallest bid.
- A task for n robots (MR task) goes to its n smallest bids. The slowest of them decides: all n robots start together with it. This is the *changed bid*.
- If several tasks have enough bids, the one with the smallest (changed) bid is sold.

**One layer**

- Only tasks without open predecessors are for sale.
- In a layer with an MR task, every robot can win only one task.
- When everything is sold, the schedules are locked. The next layer starts where the robots are then. After an MR task this is the robot's own
  **place** in the formation, not the centre.

**How the calculation by hand rounds**

Every distance is rounded to 0.01 m, so every drive is rounded to 0.1 s. The next step uses the rounded number, as you would do it on paper.
The code does not round.

**How to read a calculation**

| Text | Meaning |
|---|---|
| `0 + 7.1 + 5 + 30.0 + 5` | free at 0 s, drives 7.1 s, works 5 s, drives 30.0 s, works 5 s |
| `25.0 + 18.0 = 43.0 → waits until 45.3, + 15` | arrives at 43.0 s, but may only start at 45.3 s, then works 15 s |

---

## 3. The mission

| Robot | Start |
|---|---|
| R1 | (0.5, 0.5) |
| R2 | (0.5, 0) |
| R3 | (1.0, 0.5) |
| R4 | (1.0, 0) |

| Task | Place (x, y) | Duration | Robots | Shape and size | After |
|---|---|---|---|---|---|
| T1 | (1.0, 4.0) | 5 s | 1 | - | - |
| T2 | (3.0, 3.0) | 5 s | 1 | - | - |
| T3 | (4.0, 4.5) | 5 s | 1 | - | - |
| T4 | (0.5, 2.5) | 5 s | 1 | - | - |
| T5 | (4.5, 1.0) | 5 s | 1 | - | - |
| T6 | (1.5, 1.0) | 5 s | 1 | - | - |
| T7 | (2.0, 3.5) | 15 s | 2 | line horizontal, 0.8 m | T1, T2 |
| T8 | (4.0, 2.5) | 15 s | 2 | line vertical, 0.8 m | T3, T5 |
| T9 | (2.5, 2.0) | 20 s | 3 | triangle, 0.9 m | T7, T8 |
| T10 | (3.0, 0.5) | 5 s | 1 | - | T6, T8 |

**Offsets of the formations** (measured from the centre):

| Task | Offsets |
|---|---|
| T7, horizontal line, 0.8 m | (-0.4, 0) and (0.4, 0) |
| T8, vertical line, 0.8 m | (0, -0.4) and (0, 0.4) |
| T9, triangle, 0.9 m | (-0.45, -0.26), (0.45, -0.26) and (0, 0.52) |

The triangle has three equal sides of 0.9 m. Its height is 0.9 × 0.866 = 0.78 m, and the centre is at one third of it: 0.26 m below and 0.52 m above.

---

## 4. The auction, round by round

**One number in detail:** the bid of R3 for T6 in round 1. R3 is at (1.0, 0.5), T6 is at (1.5, 1.0).

```
distance = √( (1.5 - 1.0)² + (1.0 - 0.5)² ) = √( 0.25 + 0.25 ) = √0.50 = 0.71 m
drive    = 0.71 / 0.1 = 7.1 s
end      = 0 + 7.1 + 5 = 12.1 s
```

All other numbers are made in the same way. In every round, the best option of a robot is **bold**.

### Layer 1: T1, T2, T3, T4, T5, T6

Nobody has to wait for anything. All robots are free at 0 s, at their start positions.

**Distances in metres** (× 10 = driving time in seconds):

| from | to T1 | to T2 | to T3 | to T4 | to T5 | to T6 |
|---|---|---|---|---|---|---|
| R1 at (0.5, 0.5) | 3.54 | 3.54 | 5.32 | 2.00 | 4.03 | 1.12 |
| R2 at (0.5, 0) | 4.03 | 3.91 | 5.70 | 2.50 | 4.12 | 1.41 |
| R3 at (1.0, 0.5) | 3.50 | 3.20 | 5.00 | 2.06 | 3.54 | 0.71 |
| R4 at (1.0, 0) | 4.00 | 3.61 | 5.41 | 2.55 | 3.64 | 1.12 |
| T1 | - | 2.24 | 3.04 | 1.58 | 4.61 | 3.04 |
| T2 | 2.24 | - | 1.80 | 2.55 | 2.50 | 2.50 |
| T3 | 3.04 | 1.80 | - | 4.03 | 3.54 | 4.30 |
| T4 | 1.58 | 2.55 | 4.03 | - | 4.27 | 1.80 |
| T5 | 4.61 | 2.50 | 3.54 | 4.27 | - | 3.00 |
| T6 | 3.04 | 2.50 | 4.30 | 1.80 | 3.00 | - |

#### Round 1: for sale T1, T2, T3, T4, T5, T6

| Robot | Task | Order that is tried | Calculation [s] | Finished [s] |
|---|---|---|---|---|
| R1 | T1 | T1 | 0 + 35.4 + 5 | 40.4 |
| R1 | T2 | T2 | 0 + 35.4 + 5 | 40.4 |
| R1 | T3 | T3 | 0 + 53.2 + 5 | 58.2 |
| R1 | T4 | T4 | 0 + 20.0 + 5 | 25.0 |
| R1 | T5 | T5 | 0 + 40.3 + 5 | 45.3 |
| R1 | T6 | T6 | 0 + 11.2 + 5 | **16.2** |
| R2 | T1 | T1 | 0 + 40.3 + 5 | 45.3 |
| R2 | T2 | T2 | 0 + 39.1 + 5 | 44.1 |
| R2 | T3 | T3 | 0 + 57.0 + 5 | 62.0 |
| R2 | T4 | T4 | 0 + 25.0 + 5 | 30.0 |
| R2 | T5 | T5 | 0 + 41.2 + 5 | 46.2 |
| R2 | T6 | T6 | 0 + 14.1 + 5 | **19.1** |
| R3 | T1 | T1 | 0 + 35.0 + 5 | 40.0 |
| R3 | T2 | T2 | 0 + 32.0 + 5 | 37.0 |
| R3 | T3 | T3 | 0 + 50.0 + 5 | 55.0 |
| R3 | T4 | T4 | 0 + 20.6 + 5 | 25.6 |
| R3 | T5 | T5 | 0 + 35.4 + 5 | 40.4 |
| R3 | T6 | T6 | 0 + 7.1 + 5 | **12.1** |
| R4 | T1 | T1 | 0 + 40.0 + 5 | 45.0 |
| R4 | T2 | T2 | 0 + 36.1 + 5 | 41.1 |
| R4 | T3 | T3 | 0 + 54.1 + 5 | 59.1 |
| R4 | T4 | T4 | 0 + 25.5 + 5 | 30.5 |
| R4 | T5 | T5 | 0 + 36.4 + 5 | 41.4 |
| R4 | T6 | T6 | 0 + 11.2 + 5 | **16.2** |

The bids:

| Robot | Bids on | By hand [s] | Code [s] | Difference [s] |
|---|---|---|---|---|
| R1 | T6 | 16.2 | 16.18 | +0.02 |
| R2 | T6 | 19.1 | 19.14 | -0.04 |
| R3 | T6 | 12.1 | 12.07 | +0.03 |
| R4 | T6 | 16.2 | 16.18 | +0.02 |

**T6 is sold to R3.** Its schedule ends at 12.1 s.

T6 is the closest task for everybody, so all four robots bid on it. R3 stands nearest.

#### Round 2: for sale T1, T2, T3, T4, T5

| Robot | Task | Order that is tried | Calculation [s] | Finished [s] |
|---|---|---|---|---|
| R3 | T1 | T1 → T6 | 0 + 35.0 + 5 + 30.4 + 5 | 75.4 |
| R3 | T1 | T6 → T1 | 0 + 7.1 + 5 + 30.4 + 5 | 47.5 |
| R3 | T2 | T2 → T6 | 0 + 32.0 + 5 + 25.0 + 5 | 67.0 |
| R3 | T2 | T6 → T2 | 0 + 7.1 + 5 + 25.0 + 5 | 42.1 |
| R3 | T3 | T3 → T6 | 0 + 50.0 + 5 + 43.0 + 5 | 103.0 |
| R3 | T3 | T6 → T3 | 0 + 7.1 + 5 + 43.0 + 5 | 60.1 |
| R3 | T4 | T4 → T6 | 0 + 20.6 + 5 + 18.0 + 5 | 48.6 |
| R3 | T4 | T6 → T4 | 0 + 7.1 + 5 + 18.0 + 5 | **35.1** |
| R3 | T5 | T5 → T6 | 0 + 35.4 + 5 + 30.0 + 5 | 75.4 |
| R3 | T5 | T6 → T5 | 0 + 7.1 + 5 + 30.0 + 5 | 47.1 |

Nothing changed for these robots since the last round, so their numbers are still valid, without the task that was sold:

| Robot | Finished [s] with each task, best order |
|---|---|
| R1 | T1 40.4, T2 40.4, T3 58.2, **T4 25.0**, T5 45.3 |
| R2 | T1 45.3, T2 44.1, T3 62.0, **T4 30.0**, T5 46.2 |
| R4 | T1 45.0, T2 41.1, T3 59.1, **T4 30.5**, T5 41.4 |

The bids:

| Robot | Bids on | By hand [s] | Code [s] | Difference [s] |
|---|---|---|---|---|
| R1 | T4 | 25.0 | 25.00 | +0.00 |
| R2 | T4 | 30.0 | 30.00 | +0.00 |
| R3 | T4 | 35.1 | 35.10 | +0.00 |
| R4 | T4 | 30.5 | 30.50 | +0.00 |

**T4 is sold to R1.** Its schedule ends at 25.0 s.

R3 already has T6, so it tries every task before and after T6. After T6 is always better here.

#### Round 3: for sale T1, T2, T3, T5

| Robot | Task | Order that is tried | Calculation [s] | Finished [s] |
|---|---|---|---|---|
| R1 | T1 | T1 → T4 | 0 + 35.4 + 5 + 15.8 + 5 | 61.2 |
| R1 | T1 | T4 → T1 | 0 + 20.0 + 5 + 15.8 + 5 | **45.8** |
| R1 | T2 | T2 → T4 | 0 + 35.4 + 5 + 25.5 + 5 | 70.9 |
| R1 | T2 | T4 → T2 | 0 + 20.0 + 5 + 25.5 + 5 | 55.5 |
| R1 | T3 | T3 → T4 | 0 + 53.2 + 5 + 40.3 + 5 | 103.5 |
| R1 | T3 | T4 → T3 | 0 + 20.0 + 5 + 40.3 + 5 | 70.3 |
| R1 | T5 | T5 → T4 | 0 + 40.3 + 5 + 42.7 + 5 | 93.0 |
| R1 | T5 | T4 → T5 | 0 + 20.0 + 5 + 42.7 + 5 | 72.7 |

Nothing changed for these robots since the last round, so their numbers are still valid, without the task that was sold:

| Robot | Finished [s] with each task, best order |
|---|---|
| R2 | T1 45.3, **T2 44.1**, T3 62.0, T5 46.2 |
| R3 | T1 47.5, **T2 42.1**, T3 60.1, T5 47.1 |
| R4 | T1 45.0, **T2 41.1**, T3 59.1, T5 41.4 |

The bids:

| Robot | Bids on | By hand [s] | Code [s] | Difference [s] |
|---|---|---|---|---|
| R1 | T1 | 45.8 | 45.81 | -0.01 |
| R2 | T2 | 44.1 | 44.05 | +0.05 |
| R3 | T2 | 42.1 | 42.07 | +0.03 |
| R4 | T2 | 41.1 | 41.06 | +0.04 |

**T2 is sold to R4.** Its schedule ends at 41.1 s.

#### Round 4: for sale T1, T3, T5

| Robot | Task | Order that is tried | Calculation [s] | Finished [s] |
|---|---|---|---|---|
| R4 | T1 | T1 → T2 | 0 + 40.0 + 5 + 22.4 + 5 | 72.4 |
| R4 | T1 | T2 → T1 | 0 + 36.1 + 5 + 22.4 + 5 | 68.5 |
| R4 | T3 | T3 → T2 | 0 + 54.1 + 5 + 18.0 + 5 | 82.1 |
| R4 | T3 | T2 → T3 | 0 + 36.1 + 5 + 18.0 + 5 | **64.1** |
| R4 | T5 | T5 → T2 | 0 + 36.4 + 5 + 25.0 + 5 | 71.4 |
| R4 | T5 | T2 → T5 | 0 + 36.1 + 5 + 25.0 + 5 | 71.1 |

Nothing changed for these robots since the last round, so their numbers are still valid, without the task that was sold:

| Robot | Finished [s] with each task, best order |
|---|---|
| R1 | **T1 45.8**, T3 70.3, T5 72.7 |
| R2 | **T1 45.3**, T3 62.0, T5 46.2 |
| R3 | T1 47.5, T3 60.1, **T5 47.1** |

The bids:

| Robot | Bids on | By hand [s] | Code [s] | Difference [s] |
|---|---|---|---|---|
| R1 | T1 | 45.8 | 45.81 | -0.01 |
| R2 | T1 | 45.3 | 45.31 | -0.01 |
| R3 | T5 | 47.1 | 47.07 | +0.03 |
| R4 | T3 | 64.1 | 64.08 | +0.02 |

**T1 is sold to R2.** Its schedule ends at 45.3 s.

Two robots want T1. R2 is only 0.5 s better than R1, although it starts farther away: R1 first has to do T4.

#### Round 5: for sale T3, T5

| Robot | Task | Order that is tried | Calculation [s] | Finished [s] |
|---|---|---|---|---|
| R2 | T3 | T3 → T1 | 0 + 57.0 + 5 + 30.4 + 5 | 97.4 |
| R2 | T3 | T1 → T3 | 0 + 40.3 + 5 + 30.4 + 5 | **80.7** |
| R2 | T5 | T5 → T1 | 0 + 41.2 + 5 + 46.1 + 5 | 97.3 |
| R2 | T5 | T1 → T5 | 0 + 40.3 + 5 + 46.1 + 5 | 96.4 |

Nothing changed for these robots since the last round, so their numbers are still valid, without the task that was sold:

| Robot | Finished [s] with each task, best order |
|---|---|
| R1 | **T3 70.3**, T5 72.7 |
| R3 | T3 60.1, **T5 47.1** |
| R4 | **T3 64.1**, T5 71.1 |

The bids:

| Robot | Bids on | By hand [s] | Code [s] | Difference [s] |
|---|---|---|---|---|
| R1 | T3 | 70.3 | 70.31 | -0.01 |
| R2 | T3 | 80.7 | 80.73 | -0.03 |
| R3 | T5 | 47.1 | 47.07 | +0.03 |
| R4 | T3 | 64.1 | 64.08 | +0.02 |

**T5 is sold to R3.** Its schedule ends at 47.1 s.

R3 would be finished with T3 at 60.1 s, earlier than R4 (64.1 s). But every robot sends only its **best** bid, and for R3 this is T5.

#### Round 6: for sale T3

| Robot | Task | Order that is tried | Calculation [s] | Finished [s] |
|---|---|---|---|---|
| R3 | T3 | T3 → T6 → T5 | 0 + 50.0 + 5 + 43.0 + 5 + 30.0 + 5 | 138.0 |
| R3 | T3 | T6 → T3 → T5 | 0 + 7.1 + 5 + 43.0 + 5 + 35.4 + 5 | 100.5 |
| R3 | T3 | T6 → T5 → T3 | 0 + 7.1 + 5 + 30.0 + 5 + 35.4 + 5 | **87.5** |

Nothing changed for these robots since the last round, so their numbers are still valid, without the task that was sold:

| Robot | Finished [s] with each task, best order |
|---|---|
| R1 | **T3 70.3** |
| R2 | **T3 80.7** |
| R4 | **T3 64.1** |

The bids:

| Robot | Bids on | By hand [s] | Code [s] | Difference [s] |
|---|---|---|---|---|
| R1 | T3 | 70.3 | 70.31 | -0.01 |
| R2 | T3 | 80.7 | 80.73 | -0.03 |
| R3 | T3 | 87.5 | 87.43 | +0.07 |
| R4 | T3 | 64.1 | 64.08 | +0.02 |

**T3 is sold to R4.** Its schedule ends at 64.1 s.

Now R3 has two tasks, so there are three positions for T3: first, in the middle, or last.

**The layer is sold. Every robot locks its schedule.** From now on these times do not change any more:

| Robot | Tasks of this layer (start to end) [s] |
|---|---|
| R1 | T4 (20.0 to 25.0) |
| R2 | T1 (40.3 to 45.3) |
| R3 | T6 (7.1 to 12.1), T5 (42.1 to 47.1) |
| R4 | T2 (36.1 to 41.1), T3 (59.1 to 64.1) |

### Layer 2: T7, T8

**When are these tasks free?** When their last predecessor is finished:

| Task | Predecessors and their end | Free at [s] |
|---|---|---|
| T7 | T1 (45.3), T2 (41.1) | **45.3** |
| T8 | T3 (64.1), T5 (47.1) | **64.1** |

**Where are the robots, and when are they free?**

| Robot | Free at [s] | Place |
|---|---|---|
| R1 | 25.0 | (0.5, 2.5) |
| R2 | 45.3 | (1.0, 4.0) |
| R3 | 47.1 | (4.5, 1.0) |
| R4 | 64.1 | (4.0, 4.5) |

**Distances in metres** (× 10 = driving time in seconds):

| from | to T7 | to T8 |
|---|---|---|
| R1 at (0.5, 2.5) | 1.80 | 3.50 |
| R2 at (1.0, 4.0) | 1.12 | 3.35 |
| R3 at (4.5, 1.0) | 3.54 | 1.58 |
| R4 at (4.0, 4.5) | 2.24 | 2.00 |

#### Round 7: for sale T7, T8

| Robot | Task | Order that is tried | Calculation [s] | Finished [s] |
|---|---|---|---|---|
| R1 | T7 | T7 | 25.0 + 18.0 = 43.0 → waits until 45.3, + 15 | **60.3** |
| R1 | T8 | T8 | 25.0 + 35.0 = 60.0 → waits until 64.1, + 15 | 79.1 |
| R2 | T7 | T7 | 45.3 + 11.2 + 15 | **71.5** |
| R2 | T8 | T8 | 45.3 + 33.5 + 15 | 93.8 |
| R3 | T7 | T7 | 47.1 + 35.4 + 15 | 97.5 |
| R3 | T8 | T8 | 47.1 + 15.8 = 62.9 → waits until 64.1, + 15 | **79.1** |
| R4 | T7 | T7 | 64.1 + 22.4 + 15 | 101.5 |
| R4 | T8 | T8 | 64.1 + 20.0 + 15 | **99.1** |

The bids:

| Robot | Bids on | By hand [s] | Code [s] | Difference [s] |
|---|---|---|---|---|
| R1 | T7 | 60.3 | 60.31 | -0.01 |
| R2 | T7 | 71.5 | 71.49 | +0.01 |
| R3 | T8 | 79.1 | 79.08 | +0.02 |
| R4 | T8 | 99.1 | 99.08 | +0.02 |

**T7 is sold to R1 and R2.** The slowest one is R2 with 71.5 s, so this is the changed bid of the whole group. All of them start together at 71.5 - 15 = **56.5 s**.

Both tasks have two bids, so both could be sold. The changed bid of T7 is 71.5 s, the one of T8 is 99.1 s. The smaller one is sold. R1 and R2 are now busy, because every robot can win only one task in a layer with an MR task.

**Who stands where?** The places of T7 are its centre (2.0, 3.5) plus the offsets of the shape. The auctioneer takes the order with the shortest way for all robots together:

| place of R1 | place of R2 | way together [m] |
|---|---|---|
| (2.4, 3.5) | (1.6, 3.5) | **2.15 + 0.78 = 2.93** |
| (1.6, 3.5) | (2.4, 3.5) | 1.49 + 1.49 = 2.98 |

#### Round 8: for sale T8

Nothing changed for these robots since the last round, so their numbers are still valid, without the task that was sold:

| Robot | Finished [s] with each task, best order |
|---|---|
| R3 | **T8 79.1** |
| R4 | **T8 99.1** |

The bids:

| Robot | Bids on | By hand [s] | Code [s] | Difference [s] |
|---|---|---|---|---|
| R3 | T8 | 79.1 | 79.08 | +0.02 |
| R4 | T8 | 99.1 | 99.08 | +0.02 |

**T8 is sold to R3 and R4.** The slowest one is R4 with 99.1 s, so this is the changed bid of the whole group. All of them start together at 99.1 - 15 = **84.1 s**.

**Who stands where?** The places of T8 are its centre (4.0, 2.5) plus the offsets of the shape. The auctioneer takes the order with the shortest way for all robots together:

| place of R3 | place of R4 | way together [m] |
|---|---|---|
| (4.0, 2.1) | (4.0, 2.9) | **1.21 + 1.60 = 2.81** |
| (4.0, 2.9) | (4.0, 2.1) | 1.96 + 2.40 = 4.36 |

**The layer is sold. Every robot locks its schedule.** From now on these times do not change any more:

| Robot | Tasks of this layer (start to end) [s] |
|---|---|
| R1 | T7 (56.5 to 71.5) |
| R2 | T7 (56.5 to 71.5) |
| R3 | T8 (84.1 to 99.1) |
| R4 | T8 (84.1 to 99.1) |

### Layer 3: T9, T10

**When are these tasks free?** When their last predecessor is finished:

| Task | Predecessors and their end | Free at [s] |
|---|---|---|
| T9 | T7 (71.5), T8 (99.1) | **99.1** |
| T10 | T6 (12.1), T8 (99.1) | **99.1** |

**Where are the robots, and when are they free?**

| Robot | Free at [s] | Place |
|---|---|---|
| R1 | 71.5 | (2.4, 3.5) |
| R2 | 71.5 | (1.6, 3.5) |
| R3 | 99.1 | (4.0, 2.1) |
| R4 | 99.1 | (4.0, 2.9) |

**Distances in metres** (× 10 = driving time in seconds):

| from | to T9 | to T10 |
|---|---|---|
| R1 at (2.4, 3.5) | 1.50 | 3.06 |
| R2 at (1.6, 3.5) | 1.75 | 3.31 |
| R3 at (4.0, 2.1) | 1.50 | 1.89 |
| R4 at (4.0, 2.9) | 1.75 | 2.60 |

#### Round 9: for sale T9, T10

| Robot | Task | Order that is tried | Calculation [s] | Finished [s] |
|---|---|---|---|---|
| R1 | T9 | T9 | 71.5 + 15.0 = 86.5 → waits until 99.1, + 20 | 119.1 |
| R1 | T10 | T10 | 71.5 + 30.6 + 5 | **107.1** |
| R2 | T9 | T9 | 71.5 + 17.5 = 89.0 → waits until 99.1, + 20 | 119.1 |
| R2 | T10 | T10 | 71.5 + 33.1 + 5 | **109.6** |
| R3 | T9 | T9 | 99.1 + 15.0 + 20 | 134.1 |
| R3 | T10 | T10 | 99.1 + 18.9 + 5 | **123.0** |
| R4 | T9 | T9 | 99.1 + 17.5 + 20 | 136.6 |
| R4 | T10 | T10 | 99.1 + 26.0 + 5 | **130.1** |

The bids:

| Robot | Bids on | By hand [s] | Code [s] | Difference [s] |
|---|---|---|---|---|
| R1 | T10 | 107.1 | 107.09 | +0.01 |
| R2 | T10 | 109.6 | 109.60 | +0.00 |
| R3 | T10 | 123.0 | 122.95 | +0.05 |
| R4 | T10 | 130.1 | 130.08 | +0.02 |

**T10 is sold to R1.** Its schedule ends at 107.1 s.

All robots prefer T10, because it takes only 5 s and T9 takes 20 s. T9 needs 3 bids and gets none in this round.

#### Round 10: for sale T9

Nothing changed for these robots since the last round, so their numbers are still valid, without the task that was sold:

| Robot | Finished [s] with each task, best order |
|---|---|
| R2 | **T9 119.1** |
| R3 | **T9 134.1** |
| R4 | **T9 136.6** |

The bids:

| Robot | Bids on | By hand [s] | Code [s] | Difference [s] |
|---|---|---|---|---|
| R2 | T9 | 119.1 | 119.08 | +0.02 |
| R3 | T9 | 134.1 | 134.12 | -0.02 |
| R4 | T9 | 136.6 | 136.58 | +0.02 |

**T9 is sold to R2, R3 and R4.** The slowest one is R4 with 136.6 s, so this is the changed bid of the whole group. All of them start together at 136.6 - 20 = **116.6 s**.

R1 is busy with T10. Exactly three robots are left, and T9 needs three.

**Who stands where?** The places of T9 are its centre (2.5, 2.0) plus the offsets of the shape. The auctioneer takes the order with the shortest way for all robots together:

| place of R2 | place of R3 | place of R4 | way together [m] |
|---|---|---|---|
| (2.05, 1.74) | (2.95, 1.74) | (2.5, 2.52) | **1.82 + 1.11 + 1.55 = 4.48** |
| (2.5, 2.52) | (2.95, 1.74) | (2.05, 1.74) | 1.33 + 1.11 + 2.27 = 4.71 |
| (2.5, 2.52) | (2.05, 1.74) | (2.95, 1.74) | 1.33 + 1.98 + 1.56 = 4.87 |
| (2.05, 1.74) | (2.5, 2.52) | (2.95, 1.74) | 1.82 + 1.56 + 1.56 = 4.94 |
| (2.95, 1.74) | (2.05, 1.74) | (2.5, 2.52) | 2.22 + 1.98 + 1.55 = 5.75 |
| (2.95, 1.74) | (2.5, 2.52) | (2.05, 1.74) | 2.22 + 1.56 + 2.27 = 6.05 |

**The layer is sold. Every robot locks its schedule.** From now on these times do not change any more:

| Robot | Tasks of this layer (start to end) [s] |
|---|---|
| R1 | T10 (102.1 to 107.1) |
| R2 | T9 (116.6 to 136.6) |
| R3 | T9 (116.6 to 136.6) |
| R4 | T9 (116.6 to 136.6) |

All tasks are sold. The last task ends at **136.6 s**: this is the planned makespan.

---

## 5. The schedule of every robot

`Waits` is the time at the new place until the predecessors are finished and the team is complete. The last two columns are the plan of the code.
For a formation, the distance goes to the **centre**, as in the bids.

**herover_1:** T4 → T7 → T10

| Task | Leaves | Drives | Arrives | Waits | Starts | Ends | Code: starts | Code: ends |
|---|---|---|---|---|---|---|---|---|
| T4 | 0.0 | 2.00 m = 20.0 s | 20.0 | - | 20.0 | 25.0 | 20.00 | 25.00 |
| T7 | 25.0 | 1.80 m = 18.0 s | 43.0 | 13.5 | 56.5 | 71.5 | 56.49 | 71.49 |
| T10 | 71.5 | 3.06 m = 30.6 s | 102.1 | - | 102.1 | 107.1 | 102.09 | 107.09 |

**herover_2:** T1 → T7 → T9

| Task | Leaves | Drives | Arrives | Waits | Starts | Ends | Code: starts | Code: ends |
|---|---|---|---|---|---|---|---|---|
| T1 | 0.0 | 4.03 m = 40.3 s | 40.3 | - | 40.3 | 45.3 | 40.31 | 45.31 |
| T7 | 45.3 | 1.12 m = 11.2 s | 56.5 | - | 56.5 | 71.5 | 56.49 | 71.49 |
| T9 | 71.5 | 1.75 m = 17.5 s | 89.0 | 27.6 | 116.6 | 136.6 | 116.58 | 136.58 |

**herover_3:** T6 → T5 → T8 → T9

| Task | Leaves | Drives | Arrives | Waits | Starts | Ends | Code: starts | Code: ends |
|---|---|---|---|---|---|---|---|---|
| T6 | 0.0 | 0.71 m = 7.1 s | 7.1 | - | 7.1 | 12.1 | 7.07 | 12.07 |
| T5 | 12.1 | 3.00 m = 30.0 s | 42.1 | - | 42.1 | 47.1 | 42.07 | 47.07 |
| T8 | 47.1 | 1.58 m = 15.8 s | 62.9 | 21.2 | 84.1 | 99.1 | 84.08 | 99.08 |
| T9 | 99.1 | 1.50 m = 15.0 s | 114.1 | 2.5 | 116.6 | 136.6 | 116.58 | 136.58 |

**herover_4:** T2 → T3 → T8 → T9

| Task | Leaves | Drives | Arrives | Waits | Starts | Ends | Code: starts | Code: ends |
|---|---|---|---|---|---|---|---|---|
| T2 | 0.0 | 3.61 m = 36.1 s | 36.1 | - | 36.1 | 41.1 | 36.06 | 41.06 |
| T3 | 41.1 | 1.80 m = 18.0 s | 59.1 | - | 59.1 | 64.1 | 59.08 | 64.08 |
| T8 | 64.1 | 2.00 m = 20.0 s | 84.1 | - | 84.1 | 99.1 | 84.08 | 99.08 |
| T9 | 99.1 | 1.75 m = 17.5 s | 116.6 | - | 116.6 | 136.6 | 116.58 | 136.58 |

**Check of the order:** no task starts before its predecessors are finished.

| Task | Starts at | Predecessors end at |
|---|---|---|
| T7 | 56.5 | T1 45.3, T2 41.1 |
| T8 | 84.1 | T3 64.1, T5 47.1 |
| T9 | 116.6 | T7 71.5, T8 99.1 |
| T10 | 102.1 | T6 12.1, T8 99.1 |

**Which chain decides the makespan?** R4 is the last robot at T8 and at T9, and it never waits. So the makespan is simply the sum of its schedule:

```
36.1 + 5   +   18.0 + 5   +   20.0 + 15   +   17.5 + 20   =   136.6 s
   T2             T3              T8              T9
```

---

## 6. By hand and code: why they differ

**The only reason is rounding.** The formulas are the same. Example: R3 in round 6, with the order T6 → T5 → T3. This is the biggest difference of all bids:

| Step | By hand | Code |
|---|---|---|
| drive to T6 | 7.1 | 7.071 |
| work | 5 | 5 |
| T6 to T5 | 30.0 | 30.000 |
| work | 5 | 5 |
| T5 to T3 | 35.4 | 35.355 |
| work | 5 | 5 |
| **sum** | **87.5** | **87.426** |

One drive can be wrong by about 0.05 s at most, because the distance is rounded to 0.01 m. In a chain of drives these errors add up, but some are positive
and some are negative, so they stay small. That is why the makespan of 136.6 s is only 0.02 s away from the code.

**Can rounding change the winner?** Only if two bids are almost equal. The closest decision in this mission is round 4, where T1 goes to R2 with 45.3 s and
not to R1 with 45.8 s: 0.5 s apart. The closest choice of a single robot is R4 in round 3: T2 with 41.1 s or T5 with 41.4 s, 0.3 s apart. Both are much more
than the rounding error.

---

## 7. Plan and simulation: why they differ

The plan and the simulation differ because the plan is simpler than reality. To see how much each reason counts, this
section uses a third calculation: **by hand with the own places**. It has the same robots and the same order, but every robot drives to its own place in the formation and not
to the centre.

### Every drive

| Robot | Drive to | Plan: to the centre | By hand: to its own place | Simulation | Own place - centre | Simulation - by hand | Closest other robot on this drive |
|---|---|---|---|---|---|---|---|
| R1 | T4 | 20.0 | 20.0 | 19.9 | +0.0 | -0.1 | 0.50 m |
| R1 | T7 | 18.0 | 21.5 | 24.4 | +3.5 | +2.9 | **0.46 m** (R2) |
| R1 | T10 | 30.6 | 30.6 | 30.5 | +0.0 | -0.1 | 0.71 m |
| R2 | T1 | 40.3 | 40.3 | 41.0 | +0.0 | +0.7 | **0.46 m** (R1) |
| R2 | T7 | 11.2 | 7.8 | 7.5 | -3.4 | -0.3 | 0.84 m |
| R2 | T9 | 17.5 | 18.2 | 18.0 | +0.7 | -0.2 | 0.71 m |
| R3 | T6 | 7.1 | 7.1 | 6.9 | +0.0 | -0.2 | **0.48 m** (R4) |
| R3 | T5 | 30.0 | 30.0 | 34.1 | +0.0 | +4.1 | **0.45 m** (R4) |
| R3 | T8 | 15.8 | 12.1 | 12.0 | -3.7 | -0.1 | 2.17 m |
| R3 | T9 | 15.0 | 11.1 | 10.8 | -3.9 | -0.3 | 0.80 m |
| R4 | T2 | 36.1 | 36.1 | 38.6 | +0.0 | +2.5 | **0.44 m** (R3) |
| R4 | T3 | 18.0 | 18.0 | 17.9 | +0.0 | -0.1 | 0.95 m |
| R4 | T8 | 20.0 | 16.0 | 15.7 | -4.0 | -0.3 | 0.85 m |
| R4 | T9 | 17.5 | 15.5 | 15.2 | -2.0 | -0.3 | 0.80 m |

A bold distance is smaller than 0.5 m. There the separation rule pushes the robots away from each other.

### Every start

| Start of | Plan by hand | Plan of the code | By hand with the own places | Simulation | Simulation - by hand with places |
|---|---|---|---|---|---|
| T1 | 40.3 | 40.3 | 40.3 | 41.2 | +0.9 |
| T2 | 36.1 | 36.1 | 36.1 | 38.8 | +2.7 |
| T3 | 59.1 | 59.1 | 59.1 | 61.9 | +2.8 |
| T4 | 20.0 | 20.0 | 20.0 | 20.1 | +0.1 |
| T5 | 42.1 | 42.1 | 42.1 | 46.2 | +4.1 |
| T6 | 7.1 | 7.1 | 7.1 | 7.0 | -0.1 |
| T7 | 56.5 | 56.5 | 53.1 | 53.8 | +0.7 |
| T8 | 84.1 | 84.1 | 80.1 | 82.8 | +2.7 |
| T9 | 116.6 | 116.6 | 110.6 | 113.2 | +2.6 |
| T10 | 102.1 | 102.1 | 98.7 | 99.4 | +0.7 |
| **end** | **136.6** | **136.6** | **130.6** | **133.2** | **+2.6** |

### Reason 1: the plan drives to the centre

A bidder does not know its place yet when it makes its bid, so it uses the centre (the lab sheet says so too). In reality the robot drives to
its place. Look at the column "Own place - centre":

- **R4 to T8: 4.0 s faster.** It comes from T3 above. Its place (4.0, 2.9) is 0.4 m before the centre.
- **R4 to T9: 2.0 s faster.** Its place (2.5, 2.52) is closer than the centre too.
- **R1 to T7: 3.5 s slower.** Its place (2.4, 3.5) is on the far side. But this does not count: R2 arrives after R1, so R1 waits anyway.

R4 decides the makespan (section 5), so only its numbers count: 136.6 - 4.0 - 2.0 = **130.6 s**.

### Reason 2: robots drive around each other

The plan uses straight lines, as if the robots could drive through each other. In the simulation, the separation rule pushes robots that are closer than
0.5 m. They make a curve, or drive more slowly for a moment.

- **R3 and R4 meet near T6.** R3 works there and then drives to the right, while R4 wants to go up to T2. They come as close as 0.44 m. R4 loses 2.5 s, and R3 loses 4.1 s.
- **R1 and R2 meet on the left side.** Both drive up, and later R1 leaves T4 when R2 passes it. R1 loses 2.9 s and R2 0.7 s.

Again only R4 counts for the makespan. Its 2.5 s are almost the whole difference between 130.6 s and 133.2 s. The delay of R3 does not matter,
because R3 has to wait for R4 at T8 anyway.

### Reason 3: small effects

These are about 0.1 to 0.3 s for each drive, and they almost cancel each other:

| Effect | Size | Direction |
|---|---|---|
| A robot counts as arrived when it is 5 cm from its place (`arrive_distance`) | 0.5 s | faster |
| It does not have its full speed at once (`max_acceleration: 0.3`) | about 0.2 s | slower |
| It slows down in the last 10 cm before its place | about 0.2 s | slower |
| A robot checks its state only 10 times per second, so work starts and ends one step later | about 0.1 s each | slower |

### Everything together

| For R4, the robot that decides the makespan | Seconds |
|---|---|
| Plan | 136.6 |
| Own place in T8 | -4.0 |
| Own place in T9 | -2.0 |
| Driving around R3 on the way to T2 | +2.5 |
| Small effects | +0.1 |
| **Sum** | **133.2** |
| **Simulation** | **133.2** |

The small effects are what is left over after the other reasons. The other rows come from the tables above.

---

## 8. The other config files

### `auctioneer_permission.yaml`

It changes only who allows a task to start **during** the mission. The auction is the same, so all bids and the plan above are also valid for this file. The simulation needed 132.8 s.

### `no_early_travel.yaml`

Now a robot stays at its old place until all predecessors of its next task are finished. Only then does it drive:

```
leave   = the later one of:  robot is free,  all predecessors are finished
arrive  = leave + drive
```

Layer 1 has no predecessors, so rounds 1 to 6 are the same as above. The rest changes:

**Round 7 (layer 2): for sale T7 (free at 45.3), T8 (free at 64.1)**

| Robot | Best order | Calculation [s] | By hand [s] | Code [s] |
|---|---|---|---|---|
| R1 | T7 | 25.0 → stands until 45.3, + 18.0 = 63.3 + 15 | 78.3 | 78.34 |
| R2 | T7 | 45.3 + 11.2 + 15 | 71.5 | 71.49 |
| R3 | T8 | 47.1 → stands until 64.1, + 15.8 = 79.9 + 15 | 94.9 | 94.89 |
| R4 | T8 | 64.1 + 20.0 + 15 | 99.1 | 99.08 |

**T7 is sold to R2 and R1.** The slowest one is R1 with 78.3 s, so this is the changed bid of the whole group. All of them start together at 78.3 - 15 = **63.3 s**.

Places: R2 (1.6, 3.5), R1 (2.4, 3.5).

**Round 8 (layer 2): for sale T8 (free at 64.1)**

| Robot | Best order | Calculation [s] | By hand [s] | Code [s] |
|---|---|---|---|---|
| R3 | T8 | 47.1 → stands until 64.1, + 15.8 = 79.9 + 15 | 94.9 | 94.89 |
| R4 | T8 | 64.1 + 20.0 + 15 | 99.1 | 99.08 |

**T8 is sold to R3 and R4.** The slowest one is R4 with 99.1 s, so this is the changed bid of the whole group. All of them start together at 99.1 - 15 = **84.1 s**.

Places: R3 (4.0, 2.1), R4 (4.0, 2.9).

**Round 9 (layer 3): for sale T9 (free at 99.1), T10 (free at 99.1)**

| Robot | Best order | Calculation [s] | By hand [s] | Code [s] |
|---|---|---|---|---|
| R1 | T9 | 78.3 → stands until 99.1, + 15.0 = 114.1 + 20 | 134.1 | 134.12 |
| R2 | T9 | 78.3 → stands until 99.1, + 17.5 = 116.6 + 20 | 136.6 | 136.58 |
| R3 | T10 | 99.1 + 18.9 + 5 | 123.0 | 122.95 |
| R4 | T10 | 99.1 + 26.0 + 5 | 130.1 | 130.08 |

**T10 is sold to R3.** Its schedule ends at 123.0 s.

**Round 10 (layer 3): for sale T9 (free at 99.1)**

| Robot | Best order | Calculation [s] | By hand [s] | Code [s] |
|---|---|---|---|---|
| R1 | T9 | 78.3 → stands until 99.1, + 15.0 = 114.1 + 20 | 134.1 | 134.12 |
| R2 | T9 | 78.3 → stands until 99.1, + 17.5 = 116.6 + 20 | 136.6 | 136.58 |
| R4 | T9 | 99.1 + 17.5 + 20 | 136.6 | 136.58 |

**T9 is sold to R1, R2 and R4.** The slowest one is R4 with 136.6 s, so this is the changed bid of the whole group. All of them start together at 136.6 - 20 = **116.6 s**.

Places: R1 (2.5, 2.52), R2 (2.05, 1.74), R4 (2.95, 1.74).

**The new schedules**

| Robot | Schedule (start to end) [s] |
|---|---|
| R1 | T4 (20.0 to 25.0), T7 (63.3 to 78.3), T9 (116.6 to 136.6) |
| R2 | T1 (40.3 to 45.3), T7 (63.3 to 78.3), T9 (116.6 to 136.6) |
| R3 | T6 (7.1 to 12.1), T5 (42.1 to 47.1), T8 (84.1 to 99.1), T10 (118.0 to 123.0) |
| R4 | T2 (36.1 to 41.1), T3 (59.1 to 64.1), T8 (84.1 to 99.1), T9 (116.6 to 136.6) |

| | Plan by hand | Plan of the code | By hand with the own places | Simulation |
|---|---|---|---|---|
| `mission` | 136.6 | 136.58 | 130.6 | 133.2 |
| `no_early_travel` | 136.6 | 136.58 | 133.3 | 135.8 |

**Why is the plan the same?** R4 never waits, so it leaves at the same times as before, and it still decides the makespan.

**Why is the simulation 2.6 s slower then?** Because of the own places again. With them, T8 is finished at 95.1 s in both files, and then:

| | `mission` | `no_early_travel` |
|---|---|---|
| R2 leaves for T9 | 68.1, directly after T7 | 95.1, only after T8 |
| R2 drives to its place | 18.2 | 18.2 |
| R2 arrives | 86.3 | **113.3** |
| R4 arrives | **110.6** | 110.7 |
| T9 starts, when the last one is there | 110.6 | 113.3 |

So without early travel R2 is the last robot, and not R4. The plan does not see this: to the centre, both need 17.5 s.

---

## 9. Check it yourself

The numbers of the code are in the output of the auctioneer. This shows the plan without driving, if you write `mission: {drive: false}` into the config file:

```bash
ros2 launch consensus_auction run.launch.py experiment:=a3_given_mission/mission.yaml use_sim:=true
```

The start of the simulator (terminal 1) is still necessary, because the bidders need the positions of the robots.

The simulation in this document is the run `results/a3_mission`. This prints its times again:

```bash
ros2 run consensus_auction plot_mission --bag_name a3_mission
```

**How the tables were made:** a small script did the arithmetic with the rules of section 2 and the rounding of a calculation on paper. It does not
use the code of the auction. The column "Code" comes from the messages that the robots really sent in the recorded run.
