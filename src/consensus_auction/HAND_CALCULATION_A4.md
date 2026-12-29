# Our own mission, calculated by hand

This document does the auction of `config/a4_own_mission/mission.yaml` on paper: all bids of all rounds, and the schedule of every
robot. Then it compares the numbers with the code and with the simulation, and explains the differences. The mission itself
is explained in [GUIDE_A4.md](GUIDE_A4.md). The same for the mission of the lab sheet is in [HAND_CALCULATION_A3.md](HAND_CALCULATION_A3.md).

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
| Plan, calculated by hand | **163.6 s** |
| Plan of the code | **163.66 s** |
| By hand, but every robot drives to its own place in a formation | **159.0 s** |
| Simulation | **159.1 s** |

- **By hand and code:** all 13 rounds have the same bids, the same winners and the same places in the formations. No bid differs by more than
  0.06 s. The only reason is rounding (section 6).
- **Plan and simulation:** the simulation is 4.6 s faster, because the places of the robots are closer than the centres of the formations. The robots
  never come close enough to push each other, so no time is lost there (section 7).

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
| R1 | (-1.2, -1.5) |
| R2 | (-0.4, -1.5) |
| R3 | (0.4, -1.5) |
| R4 | (1.2, -1.5) |

| Task | Place (x, y) | Duration | Robots | Shape and size | After |
|---|---|---|---|---|---|
| T1 | (-0.3, 0.5) | 10 s | 1 | - | - |
| T2 | (-0.9, -0.6) | 10 s | 1 | - | - |
| T3 | (1.4, -0.4) | 10 s | 1 | - | - |
| T4 | (0.5, 0) | 5 s | 1 | - | - |
| T5 | (1.0, 1.1) | 5 s | 1 | - | - |
| T6 | (0.9, -1.2) | 15 s | 2 | line horizontal, 0.8 m | T1, T2 |
| T7 | (-1.5, -0.7) | 15 s | 2 | line vertical, 0.8 m | T3, T4, T5 |
| T8 | (0, -0.6) | 10 s | 1 | - | T6 |
| T9 | (-0.6, 1.2) | 20 s | 1 | - | T6, T7 |
| T10 | (0.2, 0.5) | 5 s | 1 | - | T7 |
| T11 | (1.0, -1.1) | 20 s | 3 | triangle, 0.9 m | T8, T9 |
| T12 | (0, 1.5) | 5 s | 1 | - | T10 |
| T13 | (-0.3, 0.2) | 20 s | 4 | square, 0.9 m | T11, T12 |

**Offsets of the formations** (measured from the centre):

| Task | Offsets |
|---|---|
| T6, horizontal line, 0.8 m | (-0.4, 0) and (0.4, 0) |
| T7, vertical line, 0.8 m | (0, -0.4) and (0, 0.4) |
| T11, triangle, 0.9 m | (-0.45, -0.26), (0.45, -0.26) and (0, 0.52) |
| T13, square, 0.9 m | (-0.45, -0.45), (0.45, -0.45), (0.45, 0.45) and (-0.45, 0.45) |

---

## 4. The auction, round by round

**One number in detail:** the bid of R1 for T2 in round 1. R1 is at (-1.2, -1.5), T2 is at (-0.9, -0.6).

```
distance = √( (-0.9 + 1.2)² + (-0.6 + 1.5)² ) = √( 0.09 + 0.81 ) = √0.90 = 0.95 m
drive    = 0.95 / 0.1 = 9.5 s
end      = 0 + 9.5 + 10 = 19.5 s
```

All other numbers are made in the same way. In every round, the best option of a robot is **bold**.

### Layer 1: T1, T2, T3, T4, T5

Nobody has to wait for anything. All robots are free at 0 s, at their start positions.

**Distances in metres** (× 10 = driving time in seconds):

| from | to T1 | to T2 | to T3 | to T4 | to T5 |
|---|---|---|---|---|---|
| R1 at (-1.2, -1.5) | 2.19 | 0.95 | 2.82 | 2.27 | 3.41 |
| R2 at (-0.4, -1.5) | 2.00 | 1.03 | 2.11 | 1.75 | 2.95 |
| R3 at (0.4, -1.5) | 2.12 | 1.58 | 1.49 | 1.50 | 2.67 |
| R4 at (1.2, -1.5) | 2.50 | 2.28 | 1.12 | 1.66 | 2.61 |
| T1 | - | 1.25 | 1.92 | 0.94 | 1.43 |
| T2 | 1.25 | - | 2.31 | 1.52 | 2.55 |
| T3 | 1.92 | 2.31 | - | 0.98 | 1.55 |
| T4 | 0.94 | 1.52 | 0.98 | - | 1.21 |
| T5 | 1.43 | 2.55 | 1.55 | 1.21 | - |

#### Round 1: for sale T1, T2, T3, T4, T5

| Robot | Task | Order that is tried | Calculation [s] | Finished [s] |
|---|---|---|---|---|
| R1 | T1 | T1 | 0 + 21.9 + 10 | 31.9 |
| R1 | T2 | T2 | 0 + 9.5 + 10 | **19.5** |
| R1 | T3 | T3 | 0 + 28.2 + 10 | 38.2 |
| R1 | T4 | T4 | 0 + 22.7 + 5 | 27.7 |
| R1 | T5 | T5 | 0 + 34.1 + 5 | 39.1 |
| R2 | T1 | T1 | 0 + 20.0 + 10 | 30.0 |
| R2 | T2 | T2 | 0 + 10.3 + 10 | **20.3** |
| R2 | T3 | T3 | 0 + 21.1 + 10 | 31.1 |
| R2 | T4 | T4 | 0 + 17.5 + 5 | 22.5 |
| R2 | T5 | T5 | 0 + 29.5 + 5 | 34.5 |
| R3 | T1 | T1 | 0 + 21.2 + 10 | 31.2 |
| R3 | T2 | T2 | 0 + 15.8 + 10 | 25.8 |
| R3 | T3 | T3 | 0 + 14.9 + 10 | 24.9 |
| R3 | T4 | T4 | 0 + 15.0 + 5 | **20.0** |
| R3 | T5 | T5 | 0 + 26.7 + 5 | 31.7 |
| R4 | T1 | T1 | 0 + 25.0 + 10 | 35.0 |
| R4 | T2 | T2 | 0 + 22.8 + 10 | 32.8 |
| R4 | T3 | T3 | 0 + 11.2 + 10 | **21.2** |
| R4 | T4 | T4 | 0 + 16.6 + 5 | 21.6 |
| R4 | T5 | T5 | 0 + 26.1 + 5 | 31.1 |

The bids:

| Robot | Bids on | By hand [s] | Code [s] | Difference [s] |
|---|---|---|---|---|
| R1 | T2 | 19.5 | 19.49 | +0.01 |
| R2 | T2 | 20.3 | 20.30 | +0.00 |
| R3 | T4 | 20.0 | 20.03 | -0.03 |
| R4 | T3 | 21.2 | 21.18 | +0.02 |

**T2 is sold to R1.** Its schedule ends at 19.5 s.

#### Round 2: for sale T1, T3, T4, T5

| Robot | Task | Order that is tried | Calculation [s] | Finished [s] |
|---|---|---|---|---|
| R1 | T1 | T1 → T2 | 0 + 21.9 + 10 + 12.5 + 10 | 54.4 |
| R1 | T1 | T2 → T1 | 0 + 9.5 + 10 + 12.5 + 10 | 42.0 |
| R1 | T3 | T3 → T2 | 0 + 28.2 + 10 + 23.1 + 10 | 71.3 |
| R1 | T3 | T2 → T3 | 0 + 9.5 + 10 + 23.1 + 10 | 52.6 |
| R1 | T4 | T4 → T2 | 0 + 22.7 + 5 + 15.2 + 10 | 52.9 |
| R1 | T4 | T2 → T4 | 0 + 9.5 + 10 + 15.2 + 5 | **39.7** |
| R1 | T5 | T5 → T2 | 0 + 34.1 + 5 + 25.5 + 10 | 74.6 |
| R1 | T5 | T2 → T5 | 0 + 9.5 + 10 + 25.5 + 5 | 50.0 |

Nothing changed for these robots since the last round, so their numbers are still valid, without the task that was sold:

| Robot | Finished [s] with each task, best order |
|---|---|
| R2 | T1 30.0, T3 31.1, **T4 22.5**, T5 34.5 |
| R3 | T1 31.2, T3 24.9, **T4 20.0**, T5 31.7 |
| R4 | T1 35.0, **T3 21.2**, T4 21.6, T5 31.1 |

The bids:

| Robot | Bids on | By hand [s] | Code [s] | Difference [s] |
|---|---|---|---|---|
| R1 | T4 | 39.7 | 39.72 | -0.02 |
| R2 | T4 | 22.5 | 22.49 | +0.01 |
| R3 | T4 | 20.0 | 20.03 | -0.03 |
| R4 | T3 | 21.2 | 21.18 | +0.02 |

**T4 is sold to R3.** Its schedule ends at 20.0 s.

R1 already has T2, so it tries every task before and after T2.

#### Round 3: for sale T1, T3, T5

| Robot | Task | Order that is tried | Calculation [s] | Finished [s] |
|---|---|---|---|---|
| R3 | T1 | T1 → T4 | 0 + 21.2 + 10 + 9.4 + 5 | 45.6 |
| R3 | T1 | T4 → T1 | 0 + 15.0 + 5 + 9.4 + 10 | 39.4 |
| R3 | T3 | T3 → T4 | 0 + 14.9 + 10 + 9.8 + 5 | 39.7 |
| R3 | T3 | T4 → T3 | 0 + 15.0 + 5 + 9.8 + 10 | 39.8 |
| R3 | T5 | T5 → T4 | 0 + 26.7 + 5 + 12.1 + 5 | 48.8 |
| R3 | T5 | T4 → T5 | 0 + 15.0 + 5 + 12.1 + 5 | **37.1** |

Nothing changed for these robots since the last round, so their numbers are still valid, without the task that was sold:

| Robot | Finished [s] with each task, best order |
|---|---|
| R1 | **T1 42.0**, T3 52.6, T5 50.0 |
| R2 | **T1 30.0**, T3 31.1, T5 34.5 |
| R4 | T1 35.0, **T3 21.2**, T5 31.1 |

The bids:

| Robot | Bids on | By hand [s] | Code [s] | Difference [s] |
|---|---|---|---|---|
| R1 | T1 | 42.0 | 42.02 | -0.02 |
| R2 | T1 | 30.0 | 30.02 | -0.02 |
| R3 | T5 | 37.1 | 37.12 | -0.02 |
| R4 | T3 | 21.2 | 21.18 | +0.02 |

**T3 is sold to R4.** Its schedule ends at 21.2 s.

For R3, T3 is almost the same before (39.7 s) or after T4 (39.8 s). It does not matter, because T5 is better.

#### Round 4: for sale T1, T5

| Robot | Task | Order that is tried | Calculation [s] | Finished [s] |
|---|---|---|---|---|
| R4 | T1 | T1 → T3 | 0 + 25.0 + 10 + 19.2 + 10 | 64.2 |
| R4 | T1 | T3 → T1 | 0 + 11.2 + 10 + 19.2 + 10 | 50.4 |
| R4 | T5 | T5 → T3 | 0 + 26.1 + 5 + 15.5 + 10 | 56.6 |
| R4 | T5 | T3 → T5 | 0 + 11.2 + 10 + 15.5 + 5 | **41.7** |

Nothing changed for these robots since the last round, so their numbers are still valid, without the task that was sold:

| Robot | Finished [s] with each task, best order |
|---|---|
| R1 | **T1 42.0**, T5 50.0 |
| R2 | **T1 30.0**, T5 34.5 |
| R3 | T1 39.4, **T5 37.1** |

The bids:

| Robot | Bids on | By hand [s] | Code [s] | Difference [s] |
|---|---|---|---|---|
| R1 | T1 | 42.0 | 42.02 | -0.02 |
| R2 | T1 | 30.0 | 30.02 | -0.02 |
| R3 | T5 | 37.1 | 37.12 | -0.02 |
| R4 | T5 | 41.7 | 41.70 | +0.00 |

**T1 is sold to R2.** Its schedule ends at 30.0 s.

#### Round 5: for sale T5

| Robot | Task | Order that is tried | Calculation [s] | Finished [s] |
|---|---|---|---|---|
| R2 | T5 | T5 → T1 | 0 + 29.5 + 5 + 14.3 + 10 | 58.8 |
| R2 | T5 | T1 → T5 | 0 + 20.0 + 10 + 14.3 + 5 | **49.3** |

Nothing changed for these robots since the last round, so their numbers are still valid, without the task that was sold:

| Robot | Finished [s] with each task, best order |
|---|---|
| R1 | **T5 50.0** |
| R3 | **T5 37.1** |
| R4 | **T5 41.7** |

The bids:

| Robot | Bids on | By hand [s] | Code [s] | Difference [s] |
|---|---|---|---|---|
| R1 | T5 | 50.0 | 49.98 | +0.02 |
| R2 | T5 | 49.3 | 49.34 | -0.04 |
| R3 | T5 | 37.1 | 37.12 | -0.02 |
| R4 | T5 | 41.7 | 41.70 | +0.00 |

**T5 is sold to R3.** Its schedule ends at 37.1 s.

**The layer is sold. Every robot locks its schedule.** From now on these times do not change any more:

| Robot | Tasks of this layer (start to end) [s] |
|---|---|
| R1 | T2 (9.5 to 19.5) |
| R2 | T1 (20.0 to 30.0) |
| R3 | T4 (15.0 to 20.0), T5 (32.1 to 37.1) |
| R4 | T3 (11.2 to 21.2) |

### Layer 2: T6, T7

**When are these tasks free?** When their last predecessor is finished:

| Task | Predecessors and their end | Free at [s] |
|---|---|---|
| T6 | T1 (30.0), T2 (19.5) | **30.0** |
| T7 | T3 (21.2), T4 (20.0), T5 (37.1) | **37.1** |

**Where are the robots, and when are they free?**

| Robot | Free at [s] | Place |
|---|---|---|
| R1 | 19.5 | (-0.9, -0.6) |
| R2 | 30.0 | (-0.3, 0.5) |
| R3 | 37.1 | (1.0, 1.1) |
| R4 | 21.2 | (1.4, -0.4) |

**Distances in metres** (× 10 = driving time in seconds):

| from | to T6 | to T7 |
|---|---|---|
| R1 at (-0.9, -0.6) | 1.90 | 0.61 |
| R2 at (-0.3, 0.5) | 2.08 | 1.70 |
| R3 at (1.0, 1.1) | 2.30 | 3.08 |
| R4 at (1.4, -0.4) | 0.94 | 2.92 |

#### Round 6: for sale T6, T7

| Robot | Task | Order that is tried | Calculation [s] | Finished [s] |
|---|---|---|---|---|
| R1 | T6 | T6 | 19.5 + 19.0 + 15 | 53.5 |
| R1 | T7 | T7 | 19.5 + 6.1 = 25.6 → waits until 37.1, + 15 | **52.1** |
| R2 | T6 | T6 | 30.0 + 20.8 + 15 | 65.8 |
| R2 | T7 | T7 | 30.0 + 17.0 + 15 | **62.0** |
| R3 | T6 | T6 | 37.1 + 23.0 + 15 | **75.1** |
| R3 | T7 | T7 | 37.1 + 30.8 + 15 | 82.9 |
| R4 | T6 | T6 | 21.2 + 9.4 + 15 | **45.6** |
| R4 | T7 | T7 | 21.2 + 29.2 + 15 | 65.4 |

The bids:

| Robot | Bids on | By hand [s] | Code [s] | Difference [s] |
|---|---|---|---|---|
| R1 | T7 | 52.1 | 52.12 | -0.02 |
| R2 | T7 | 62.0 | 62.00 | +0.00 |
| R3 | T6 | 75.1 | 75.14 | -0.04 |
| R4 | T6 | 45.6 | 45.61 | -0.01 |

**T7 is sold to R1 and R2.** The slowest one is R2 with 62.0 s, so this is the changed bid of the whole group. All of them start together at 62.0 - 15 = **47.0 s**.

Both tasks have two bids. The changed bid of T7 is 62.0 s, the one of T6 is 75.1 s. So T7 is sold first. All four robots will work at the same time, in two teams.

**Who stands where?** The places of T7 are its centre (-1.5, -0.7) plus the offsets of the shape. The auctioneer takes the order with the shortest way for all robots together:

| place of R1 | place of R2 | way together [m] |
|---|---|---|
| (-1.5, -1.1) | (-1.5, -0.3) | **0.78 + 1.44 = 2.22** |
| (-1.5, -0.3) | (-1.5, -1.1) | 0.67 + 2.00 = 2.67 |

#### Round 7: for sale T6

Nothing changed for these robots since the last round, so their numbers are still valid, without the task that was sold:

| Robot | Finished [s] with each task, best order |
|---|---|
| R3 | **T6 75.1** |
| R4 | **T6 45.6** |

The bids:

| Robot | Bids on | By hand [s] | Code [s] | Difference [s] |
|---|---|---|---|---|
| R3 | T6 | 75.1 | 75.14 | -0.04 |
| R4 | T6 | 45.6 | 45.61 | -0.01 |

**T6 is sold to R4 and R3.** The slowest one is R3 with 75.1 s, so this is the changed bid of the whole group. All of them start together at 75.1 - 15 = **60.1 s**.

**Who stands where?** The places of T6 are its centre (0.9, -1.2) plus the offsets of the shape. The auctioneer takes the order with the shortest way for all robots together:

| place of R4 | place of R3 | way together [m] |
|---|---|---|
| (1.3, -1.2) | (0.5, -1.2) | **0.81 + 2.35 = 3.16** |
| (0.5, -1.2) | (1.3, -1.2) | 1.20 + 2.32 = 3.52 |

**The layer is sold. Every robot locks its schedule.** From now on these times do not change any more:

| Robot | Tasks of this layer (start to end) [s] |
|---|---|
| R1 | T7 (47.0 to 62.0) |
| R2 | T7 (47.0 to 62.0) |
| R3 | T6 (60.1 to 75.1) |
| R4 | T6 (60.1 to 75.1) |

### Layer 3: T8, T9, T10

**When are these tasks free?** When their last predecessor is finished:

| Task | Predecessors and their end | Free at [s] |
|---|---|---|
| T8 | T6 (75.1) | **75.1** |
| T9 | T6 (75.1), T7 (62.0) | **75.1** |
| T10 | T7 (62.0) | **62.0** |

**Where are the robots, and when are they free?**

| Robot | Free at [s] | Place |
|---|---|---|
| R1 | 62.0 | (-1.5, -1.1) |
| R2 | 62.0 | (-1.5, -0.3) |
| R3 | 75.1 | (0.5, -1.2) |
| R4 | 75.1 | (1.3, -1.2) |

**Distances in metres** (× 10 = driving time in seconds):

| from | to T8 | to T9 | to T10 |
|---|---|---|---|
| R1 at (-1.5, -1.1) | 1.58 | 2.47 | 2.33 |
| R2 at (-1.5, -0.3) | 1.53 | 1.75 | 1.88 |
| R3 at (0.5, -1.2) | 0.78 | 2.64 | 1.73 |
| R4 at (1.3, -1.2) | 1.43 | 3.06 | 2.02 |
| T8 | - | 1.90 | 1.12 |
| T9 | 1.90 | - | 1.06 |
| T10 | 1.12 | 1.06 | - |

#### Round 8: for sale T8, T9, T10

| Robot | Task | Order that is tried | Calculation [s] | Finished [s] |
|---|---|---|---|---|
| R1 | T8 | T8 | 62.0 + 15.8 + 10 | **87.8** |
| R1 | T9 | T9 | 62.0 + 24.7 + 20 | 106.7 |
| R1 | T10 | T10 | 62.0 + 23.3 + 5 | 90.3 |
| R2 | T8 | T8 | 62.0 + 15.3 + 10 | 87.3 |
| R2 | T9 | T9 | 62.0 + 17.5 + 20 | 99.5 |
| R2 | T10 | T10 | 62.0 + 18.8 + 5 | **85.8** |
| R3 | T8 | T8 | 75.1 + 7.8 + 10 | **92.9** |
| R3 | T9 | T9 | 75.1 + 26.4 + 20 | 121.5 |
| R3 | T10 | T10 | 75.1 + 17.3 + 5 | 97.4 |
| R4 | T8 | T8 | 75.1 + 14.3 + 10 | **99.4** |
| R4 | T9 | T9 | 75.1 + 30.6 + 20 | 125.7 |
| R4 | T10 | T10 | 75.1 + 20.2 + 5 | 100.3 |

The bids:

| Robot | Bids on | By hand [s] | Code [s] | Difference [s] |
|---|---|---|---|---|
| R1 | T8 | 87.8 | 87.81 | -0.01 |
| R2 | T10 | 85.8 | 85.78 | +0.02 |
| R3 | T8 | 92.9 | 92.95 | -0.05 |
| R4 | T8 | 99.4 | 99.46 | -0.06 |

**T10 is sold to R2.** Its schedule ends at 85.8 s.

R2 bids on T10 and not on T8, because 85.8 s is a bit less than 87.3 s.

#### Round 9: for sale T8, T9

| Robot | Task | Order that is tried | Calculation [s] | Finished [s] |
|---|---|---|---|---|
| R2 | T8 | T8 → T10 | 62.0 + 15.3 + 10 + 11.2 + 5 | **103.5** |
| R2 | T8 | T10 → T8 | 62.0 + 18.8 + 5 + 11.2 + 10 | 107.0 |
| R2 | T9 | T9 → T10 | 62.0 + 17.5 + 20 + 10.6 + 5 | 115.1 |
| R2 | T9 | T10 → T9 | 62.0 + 18.8 + 5 + 10.6 + 20 | 116.4 |

Nothing changed for these robots since the last round, so their numbers are still valid, without the task that was sold:

| Robot | Finished [s] with each task, best order |
|---|---|
| R1 | **T8 87.8**, T9 106.7 |
| R3 | **T8 92.9**, T9 121.5 |
| R4 | **T8 99.4**, T9 125.7 |

The bids:

| Robot | Bids on | By hand [s] | Code [s] | Difference [s] |
|---|---|---|---|---|
| R1 | T8 | 87.8 | 87.81 | -0.01 |
| R2 | T8 | 103.5 | 103.47 | +0.03 |
| R3 | T8 | 92.9 | 92.95 | -0.05 |
| R4 | T8 | 99.4 | 99.46 | -0.06 |

**T8 is sold to R1.** Its schedule ends at 87.8 s.

R2 already has T10. It could do T8 **before** T10 (103.5 s). This is better than after it (107.0 s).

#### Round 10: for sale T9

| Robot | Task | Order that is tried | Calculation [s] | Finished [s] |
|---|---|---|---|---|
| R1 | T9 | T9 → T8 | 62.0 + 24.7 + 20 + 19.0 + 10 | 135.7 |
| R1 | T9 | T8 → T9 | 62.0 + 15.8 + 10 + 19.0 + 20 | **126.8** |

Nothing changed for these robots since the last round, so their numbers are still valid, without the task that was sold:

| Robot | Finished [s] with each task, best order |
|---|---|
| R2 | **T9 115.1** |
| R3 | **T9 121.5** |
| R4 | **T9 125.7** |

The bids:

| Robot | Bids on | By hand [s] | Code [s] | Difference [s] |
|---|---|---|---|---|
| R1 | T9 | 126.8 | 126.78 | +0.02 |
| R2 | T9 | 115.1 | 115.12 | -0.02 |
| R3 | T9 | 121.5 | 121.54 | -0.04 |
| R4 | T9 | 125.7 | 125.75 | -0.05 |

**T9 is sold to R2.** Its schedule ends at 115.1 s.

**This is the important round.** R2 puts T9 **before** T10: 115.1 s and not 116.4 s. It is only 1.3 s better, but now T9 is finished at 99.5 s and not at 116.4 s, and T11 has to wait for T9. Section 8 shows what happens without this.

**The layer is sold. Every robot locks its schedule.** From now on these times do not change any more:

| Robot | Tasks of this layer (start to end) [s] |
|---|---|
| R1 | T8 (77.8 to 87.8) |
| R2 | T9 (79.5 to 99.5), T10 (110.1 to 115.1) |
| R3 | none |
| R4 | none |

### Layer 4: T11, T12

**When are these tasks free?** When their last predecessor is finished:

| Task | Predecessors and their end | Free at [s] |
|---|---|---|
| T11 | T8 (87.8), T9 (99.5) | **99.5** |
| T12 | T10 (115.1) | **115.1** |

**Where are the robots, and when are they free?**

| Robot | Free at [s] | Place |
|---|---|---|
| R1 | 87.8 | (0, -0.6) |
| R2 | 115.1 | (0.2, 0.5) |
| R3 | 75.1 | (0.5, -1.2) |
| R4 | 75.1 | (1.3, -1.2) |

**Distances in metres** (× 10 = driving time in seconds):

| from | to T11 | to T12 |
|---|---|---|
| R1 at (0, -0.6) | 1.12 | 2.10 |
| R2 at (0.2, 0.5) | 1.79 | 1.02 |
| R3 at (0.5, -1.2) | 0.51 | 2.75 |
| R4 at (1.3, -1.2) | 0.32 | 3.00 |

#### Round 11: for sale T11, T12

| Robot | Task | Order that is tried | Calculation [s] | Finished [s] |
|---|---|---|---|---|
| R1 | T11 | T11 | 87.8 + 11.2 = 99.0 → waits until 99.5, + 20 | **119.5** |
| R1 | T12 | T12 | 87.8 + 21.0 = 108.8 → waits until 115.1, + 5 | 120.1 |
| R2 | T11 | T11 | 115.1 + 17.9 + 20 | 153.0 |
| R2 | T12 | T12 | 115.1 + 10.2 + 5 | **130.3** |
| R3 | T11 | T11 | 75.1 + 5.1 = 80.2 → waits until 99.5, + 20 | **119.5** |
| R3 | T12 | T12 | 75.1 + 27.5 = 102.6 → waits until 115.1, + 5 | 120.1 |
| R4 | T11 | T11 | 75.1 + 3.2 = 78.3 → waits until 99.5, + 20 | **119.5** |
| R4 | T12 | T12 | 75.1 + 30.0 = 105.1 → waits until 115.1, + 5 | 120.1 |

The bids:

| Robot | Bids on | By hand [s] | Code [s] | Difference [s] |
|---|---|---|---|---|
| R1 | T11 | 119.5 | 119.49 | +0.01 |
| R2 | T12 | 130.3 | 130.32 | -0.02 |
| R3 | T11 | 119.5 | 119.49 | +0.01 |
| R4 | T11 | 119.5 | 119.49 | +0.01 |

**T11 is sold to R4, R3 and R1.** The slowest one is R1 with 119.5 s, so this is the changed bid of the whole group. All of them start together at 119.5 - 20 = **99.5 s**.

R1, R3 and R4 are all there before T9 is finished, so they have the same end. The shorter way decides the order. T12 has only one bid, with 130.3 s, so T11 is sold first.

**Who stands where?** The places of T11 are its centre (1.0, -1.1) plus the offsets of the shape. The auctioneer takes the order with the shortest way for all robots together:

| place of R4 | place of R3 | place of R1 | way together [m] |
|---|---|---|---|
| (1.45, -1.36) | (0.55, -1.36) | (1.0, -0.58) | **0.22 + 0.17 + 1.00 = 1.39** |
| (1.45, -1.36) | (1.0, -0.58) | (0.55, -1.36) | 0.22 + 0.80 + 0.94 = 1.96 |
| (1.0, -0.58) | (0.55, -1.36) | (1.45, -1.36) | 0.69 + 0.17 + 1.64 = 2.50 |
| (1.0, -0.58) | (1.45, -1.36) | (0.55, -1.36) | 0.69 + 0.96 + 0.94 = 2.59 |
| (0.55, -1.36) | (1.45, -1.36) | (1.0, -0.58) | 0.77 + 0.96 + 1.00 = 2.73 |
| (0.55, -1.36) | (1.0, -0.58) | (1.45, -1.36) | 0.77 + 0.80 + 1.64 = 3.21 |

#### Round 12: for sale T12

Nothing changed for these robots since the last round, so their numbers are still valid, without the task that was sold:

| Robot | Finished [s] with each task, best order |
|---|---|
| R2 | **T12 130.3** |

The bids:

| Robot | Bids on | By hand [s] | Code [s] | Difference [s] |
|---|---|---|---|---|
| R2 | T12 | 130.3 | 130.32 | -0.02 |

**T12 is sold to R2.** Its schedule ends at 130.3 s.

Only R2 is free, so there is only one bid.

**The layer is sold. Every robot locks its schedule.** From now on these times do not change any more:

| Robot | Tasks of this layer (start to end) [s] |
|---|---|
| R1 | T11 (99.5 to 119.5) |
| R2 | T12 (125.3 to 130.3) |
| R3 | T11 (99.5 to 119.5) |
| R4 | T11 (99.5 to 119.5) |

### Layer 5: T13

**When are these tasks free?** When their last predecessor is finished:

| Task | Predecessors and their end | Free at [s] |
|---|---|---|
| T13 | T11 (119.5), T12 (130.3) | **130.3** |

**Where are the robots, and when are they free?**

| Robot | Free at [s] | Place |
|---|---|---|
| R1 | 119.5 | (1.0, -0.58) |
| R2 | 130.3 | (0, 1.5) |
| R3 | 119.5 | (0.55, -1.36) |
| R4 | 119.5 | (1.45, -1.36) |

**Distances in metres** (× 10 = driving time in seconds):

| from | to T13 |
|---|---|
| R1 at (1.0, -0.58) | 1.52 |
| R2 at (0, 1.5) | 1.33 |
| R3 at (0.55, -1.36) | 1.78 |
| R4 at (1.45, -1.36) | 2.34 |

#### Round 13: for sale T13

| Robot | Task | Order that is tried | Calculation [s] | Finished [s] |
|---|---|---|---|---|
| R1 | T13 | T13 | 119.5 + 15.2 + 20 | **154.7** |
| R2 | T13 | T13 | 130.3 + 13.3 + 20 | **163.6** |
| R3 | T13 | T13 | 119.5 + 17.8 + 20 | **157.3** |
| R4 | T13 | T13 | 119.5 + 23.4 + 20 | **162.9** |

The bids:

| Robot | Bids on | By hand [s] | Code [s] | Difference [s] |
|---|---|---|---|---|
| R1 | T13 | 154.7 | 154.65 | +0.05 |
| R2 | T13 | 163.6 | 163.66 | -0.06 |
| R3 | T13 | 157.3 | 157.25 | +0.05 |
| R4 | T13 | 162.9 | 162.93 | -0.03 |

**T13 is sold to R1, R3, R4 and R2.** The slowest one is R2 with 163.6 s, so this is the changed bid of the whole group. All of them start together at 163.6 - 20 = **143.6 s**.

All four robots are needed, so all four bids win.

**Who stands where?** The places of T13 are its centre (-0.3, 0.2) plus the offsets of the shape. The auctioneer takes the order with the shortest way for all robots together:

Distance of every robot to every place, in metres:

| from | (-0.75, -0.25) | (0.15, -0.25) | (0.15, 0.65) | (-0.75, 0.65) |
|---|---|---|---|---|
| R1 at (1.0, -0.58) | 1.78 | 0.91 | **1.50** | 2.14 |
| R3 at (0.55, -1.36) | **1.71** | 1.18 | 2.05 | 2.39 |
| R4 at (1.45, -1.36) | 2.46 | **1.71** | 2.39 | 2.98 |
| R2 at (0, 1.5) | 1.90 | 1.76 | 0.86 | **1.13** |

There are 24 ways to give 4 places to 4 robots. The three best sums are 6.05 m, 6.14 m, 6.27 m. The best one is bold in the table: 1.50 + 1.71 + 1.71 + 1.13 = 6.05 m.

**The layer is sold. Every robot locks its schedule.** From now on these times do not change any more:

| Robot | Tasks of this layer (start to end) [s] |
|---|---|
| R1 | T13 (143.6 to 163.6) |
| R2 | T13 (143.6 to 163.6) |
| R3 | T13 (143.6 to 163.6) |
| R4 | T13 (143.6 to 163.6) |

All tasks are sold. The last task ends at **163.6 s**: this is the planned makespan.

---

## 5. The schedule of every robot

`Waits` is the time at the new place until the predecessors are finished and the team is complete. The last two columns are the plan of the code.
For a formation, the distance goes to the **centre**, as in the bids.

**herover_1:** T2 → T7 → T8 → T11 → T13

| Task | Leaves | Drives | Arrives | Waits | Starts | Ends | Code: starts | Code: ends |
|---|---|---|---|---|---|---|---|---|
| T2 | 0.0 | 0.95 m = 9.5 s | 9.5 | - | 9.5 | 19.5 | 9.49 | 19.49 |
| T7 | 19.5 | 0.61 m = 6.1 s | 25.6 | 21.4 | 47.0 | 62.0 | 47.00 | 62.00 |
| T8 | 62.0 | 1.58 m = 15.8 s | 77.8 | - | 77.8 | 87.8 | 77.81 | 87.81 |
| T11 | 87.8 | 1.12 m = 11.2 s | 99.0 | 0.5 | 99.5 | 119.5 | 99.49 | 119.49 |
| T13 | 119.5 | 1.52 m = 15.2 s | 134.7 | 8.9 | 143.6 | 163.6 | 143.66 | 163.66 |

**herover_2:** T1 → T7 → T9 → T10 → T12 → T13

| Task | Leaves | Drives | Arrives | Waits | Starts | Ends | Code: starts | Code: ends |
|---|---|---|---|---|---|---|---|---|
| T1 | 0.0 | 2.00 m = 20.0 s | 20.0 | - | 20.0 | 30.0 | 20.02 | 30.02 |
| T7 | 30.0 | 1.70 m = 17.0 s | 47.0 | - | 47.0 | 62.0 | 47.00 | 62.00 |
| T9 | 62.0 | 1.75 m = 17.5 s | 79.5 | - | 79.5 | 99.5 | 79.49 | 99.49 |
| T10 | 99.5 | 1.06 m = 10.6 s | 110.1 | - | 110.1 | 115.1 | 110.12 | 115.12 |
| T12 | 115.1 | 1.02 m = 10.2 s | 125.3 | - | 125.3 | 130.3 | 125.32 | 130.32 |
| T13 | 130.3 | 1.33 m = 13.3 s | 143.6 | - | 143.6 | 163.6 | 143.66 | 163.66 |

**herover_3:** T4 → T5 → T6 → T11 → T13

| Task | Leaves | Drives | Arrives | Waits | Starts | Ends | Code: starts | Code: ends |
|---|---|---|---|---|---|---|---|---|
| T4 | 0.0 | 1.50 m = 15.0 s | 15.0 | - | 15.0 | 20.0 | 15.03 | 20.03 |
| T5 | 20.0 | 1.21 m = 12.1 s | 32.1 | - | 32.1 | 37.1 | 32.12 | 37.12 |
| T6 | 37.1 | 2.30 m = 23.0 s | 60.1 | - | 60.1 | 75.1 | 60.14 | 75.14 |
| T11 | 75.1 | 0.51 m = 5.1 s | 80.2 | 19.3 | 99.5 | 119.5 | 99.49 | 119.49 |
| T13 | 119.5 | 1.78 m = 17.8 s | 137.3 | 6.3 | 143.6 | 163.6 | 143.66 | 163.66 |

**herover_4:** T3 → T6 → T11 → T13

| Task | Leaves | Drives | Arrives | Waits | Starts | Ends | Code: starts | Code: ends |
|---|---|---|---|---|---|---|---|---|
| T3 | 0.0 | 1.12 m = 11.2 s | 11.2 | - | 11.2 | 21.2 | 11.18 | 21.18 |
| T6 | 21.2 | 0.94 m = 9.4 s | 30.6 | 29.5 | 60.1 | 75.1 | 60.14 | 75.14 |
| T11 | 75.1 | 0.32 m = 3.2 s | 78.3 | 21.2 | 99.5 | 119.5 | 99.49 | 119.49 |
| T13 | 119.5 | 2.34 m = 23.4 s | 142.9 | 0.7 | 143.6 | 163.6 | 143.66 | 163.66 |

**Check of the order:** no task starts before its predecessors are finished.

| Task | Starts at | Predecessors end at |
|---|---|---|
| T6 | 60.1 | T1 30.0, T2 19.5 |
| T7 | 47.0 | T3 21.2, T4 20.0, T5 37.1 |
| T8 | 77.8 | T6 75.1 |
| T9 | 79.5 | T6 75.1, T7 62.0 |
| T10 | 110.1 | T7 62.0 |
| T11 | 99.5 | T8 87.8, T9 99.5 |
| T12 | 125.3 | T10 115.1 |
| T13 | 143.6 | T11 119.5, T12 130.3 |

**Which chain decides the makespan?** R2 never waits, and it is the last robot at T7 and at T13. So the makespan is simply the sum of its schedule:

```
20.0 + 10  +  17.0 + 15  +  17.5 + 20  +  10.6 + 5  +  10.2 + 5  +  13.3 + 20  =  163.6 s
    T1            T7            T9           T10          T12           T13
```

---

## 6. By hand and code: why they differ

**The only reason is rounding.** The formulas are the same. Example: the schedule of R2, which decides the makespan:

| Step | By hand | Code |
|---|---|---|
| drive to T1 | 20.0 | 20.025 |
| work | 10 | 10 |
| drive to T7 | 17.0 | 16.971 |
| work | 15 | 15 |
| drive to T9 | 17.5 | 17.493 |
| work | 20 | 20 |
| drive to T10 | 10.6 | 10.630 |
| work | 5 | 5 |
| drive to T12 | 10.2 | 10.198 |
| work | 5 | 5 |
| drive to T13 | 13.3 | 13.342 |
| work | 20 | 20 |
| **sum** | **163.6** | **163.658** |

One drive can be wrong by about 0.05 s at most, because the distance is rounded to 0.01 m. In a chain of drives these errors add up, but some are positive
and some are negative, so they stay small.

**Can rounding change the winner?** Only if two bids are almost equal. Two rounds are interesting here:

- **Round 1:** this is the closest decision. T2 is sold with 19.5 s, and T4 would have been next with 20.0 s: 0.5 s apart, much more than the rounding error.
- **Round 11:** R1, R3 and R4 all bid exactly 119.5 s for T11, because all three have to wait for T9. This is a real tie, also in the code (119.49 s). Then the
  shorter way decides the order: R4 (0.32 m), R3 (0.51 m), R1 (1.12 m). It changes nothing here, because T11 needs three robots and gets all three.

---

## 7. Plan and simulation: why they differ

The plan and the simulation differ because the plan is simpler than reality. To see how much each reason counts, this
section uses a third calculation: **by hand with the own places**. It has the same robots and the same order, but every robot drives to its own place in the formation and not
to the centre.

### Every drive

| Robot | Drive to | Plan: to the centre | By hand: to its own place | Simulation | Own place - centre | Simulation - by hand | Closest other robot on this drive |
|---|---|---|---|---|---|---|---|
| R1 | T2 | 9.5 | 9.5 | 9.4 | +0.0 | -0.1 | 0.56 m |
| R1 | T7 | 6.1 | 7.8 | 7.7 | +1.7 | -0.1 | 1.19 m |
| R1 | T8 | 15.8 | 15.8 | 15.7 | +0.0 | -0.1 | 0.80 m |
| R1 | T11 | 11.2 | 10.0 | 9.7 | -1.2 | -0.3 | 0.77 m |
| R1 | T13 | 15.2 | 15.0 | 14.8 | -0.2 | -0.2 | 0.74 m |
| R2 | T1 | 20.0 | 20.0 | 19.9 | +0.0 | -0.1 | 0.56 m |
| R2 | T7 | 17.0 | 14.4 | 14.1 | -2.6 | -0.3 | 0.83 m |
| R2 | T9 | 17.5 | 17.5 | 17.4 | +0.0 | -0.1 | 0.80 m |
| R2 | T10 | 10.6 | 10.6 | 10.5 | +0.0 | -0.1 | 1.39 m |
| R2 | T12 | 10.2 | 10.2 | 10.1 | +0.0 | -0.1 | 1.34 m |
| R2 | T13 | 13.3 | 11.3 | 11.0 | -2.0 | -0.3 | 0.68 m |
| R3 | T4 | 15.0 | 15.0 | 15.0 | +0.0 | +0.0 | 0.80 m |
| R3 | T5 | 12.1 | 12.1 | 12.0 | +0.0 | -0.1 | 0.93 m |
| R3 | T6 | 23.0 | 23.5 | 23.3 | +0.5 | -0.2 | 0.78 m |
| R3 | T11 | 5.1 | 1.7 | 1.6 | -3.4 | -0.1 | 0.79 m |
| R3 | T13 | 17.8 | 17.1 | 16.8 | -0.7 | -0.3 | 0.90 m |
| R4 | T3 | 11.2 | 11.2 | 11.1 | +0.0 | -0.1 | 0.80 m |
| R4 | T6 | 9.4 | 8.1 | 7.9 | -1.3 | -0.2 | 0.99 m |
| R4 | T11 | 3.2 | 2.2 | 2.0 | -1.0 | -0.2 | 0.80 m |
| R4 | T13 | 23.4 | 17.1 | 16.8 | -6.3 | -0.3 | 0.90 m |

### Every start

| Start of | Plan by hand | Plan of the code | By hand with the own places | Simulation | Simulation - by hand with places |
|---|---|---|---|---|---|
| T1 | 20.0 | 20.0 | 20.0 | 20.1 | +0.1 |
| T2 | 9.5 | 9.5 | 9.5 | 9.6 | +0.1 |
| T3 | 11.2 | 11.2 | 11.2 | 11.2 | +0.0 |
| T4 | 15.0 | 15.0 | 15.0 | 15.2 | +0.2 |
| T5 | 32.1 | 32.1 | 32.1 | 32.4 | +0.3 |
| T6 | 60.1 | 60.1 | 60.6 | 60.8 | +0.2 |
| T7 | 47.0 | 47.0 | 44.4 | 44.4 | +0.0 |
| T8 | 77.8 | 77.8 | 75.6 | 76.0 | +0.4 |
| T9 | 79.5 | 79.5 | 76.9 | 76.9 | +0.0 |
| T10 | 110.1 | 110.1 | 107.5 | 107.6 | +0.1 |
| T11 | 99.5 | 99.5 | 96.9 | 97.1 | +0.2 |
| T12 | 125.3 | 125.3 | 122.7 | 122.9 | +0.2 |
| T13 | 143.6 | 143.7 | 139.0 | 139.0 | +0.0 |
| **end** | **163.6** | **163.7** | **159.0** | **159.1** | **+0.1** |

### Reason 1: the plan drives to the centre

A bidder does not know its place yet when it makes its bid, so it uses the centre (the lab sheet says so too). In reality the robot drives to
its place. Look at the column "Own place - centre":

- **R2 to T7: 2.6 s faster.** It comes from T1. Its place (-1.5, -0.3) is the upper end of the line, 0.4 m before the centre.
- **R2 to T13: 2.0 s faster.** It comes from T12 above. Its place (-0.75, 0.65) is the upper left corner of the square.
- **R4 to T13: 6.3 s faster.** This is the biggest number, but it does not count: R4 only waits longer for R2.
- **R3 to T6: 0.5 s slower.** A place can also be farther away than the centre. So T6 starts a bit later than planned.

R2 decides the makespan (section 5), so only its numbers count: 163.6 - 2.6 - 2.0 = **159.0 s**.

### Reason 2: robots drive around each other? Not here

In the given mission of Assignment 3, this costs 2.6 s. Here the robots are never closer than 0.56 m, and the separation rule only pushes below 0.5 m. So
all robots drive in straight lines with full speed, just as the plan says.

### Reason 3: small effects

The drives in the simulation are 0.0 to 0.3 s shorter than by hand, and the starts are 0.0 to 0.4 s later. Several small effects almost cancel each other:

| Effect | Size | Direction |
|---|---|---|
| A robot counts as arrived when it is 5 cm from its place (`arrive_distance`) | 0.5 s | faster |
| It does not have its full speed at once (`max_acceleration: 0.3`) | about 0.2 s | slower |
| It slows down in the last 10 cm before its place | about 0.2 s | slower |
| A robot checks its state only 10 times per second, so work starts and ends one step later | about 0.1 s each | slower |

### Everything together

| For R2, the robot that decides the makespan | Seconds |
|---|---|
| Plan | 163.6 |
| Own place in T7 | -2.6 |
| Own place in T13 | -2.0 |
| Driving around other robots | 0.0 |
| Small effects | +0.1 |
| **Sum** | **159.1** |
| **Simulation** | **159.1** |

The small effects are what is left over after the other reasons. The other rows come from the tables above.

On the real robots, reason 1 will be the same. The other two can become bigger: wheels slip, and the measured positions shake.

---

## 8. The other config files

These tables show only the best order of each robot. The rounds before are the same as in section 4.

### `append.yaml`

A new task can only go to the **end** of a schedule. The first bid that changes is the one of R2 in round 9.

**Round 9 (layer 3): for sale T8 (free at 75.1), T9 (free at 75.1)**

| Robot | Best order | Calculation [s] | By hand [s] | Code [s] |
|---|---|---|---|---|
| R1 | T8 | 62.0 + 15.8 + 10 | 87.8 | 87.81 |
| R2 | T10 → T8 | 62.0 + 18.8 + 5 + 11.2 + 10 | 107.0 | 106.96 |
| R3 | T8 | 75.1 + 7.8 + 10 | 92.9 | 92.95 |
| R4 | T8 | 75.1 + 14.3 + 10 | 99.4 | 99.46 |

**T8 is sold to R1.** Its schedule ends at 87.8 s.

**Round 10 (layer 3): for sale T9 (free at 75.1)**

| Robot | Best order | Calculation [s] | By hand [s] | Code [s] |
|---|---|---|---|---|
| R1 | T8 → T9 | 62.0 + 15.8 + 10 + 19.0 + 20 | 126.8 | 126.78 |
| R2 | T10 → T9 | 62.0 + 18.8 + 5 + 10.6 + 20 | 116.4 | 116.41 |
| R3 | T9 | 75.1 + 26.4 + 20 | 121.5 | 121.54 |
| R4 | T9 | 75.1 + 30.6 + 20 | 125.7 | 125.75 |

**T9 is sold to R2.** Its schedule ends at 116.4 s.

**Round 11 (layer 4): for sale T11 (free at 116.4), T12 (free at 85.8)**

| Robot | Best order | Calculation [s] | By hand [s] | Code [s] |
|---|---|---|---|---|
| R1 | T12 | 87.8 + 21.0 + 5 | 113.8 | 113.81 |
| R2 | T12 | 116.4 + 6.7 + 5 | 128.1 | 128.12 |
| R3 | T12 | 75.1 + 27.5 + 5 | 107.6 | 107.60 |
| R4 | T12 | 75.1 + 30.0 + 5 | 110.1 | 110.10 |

**T12 is sold to R3.** Its schedule ends at 107.6 s.

**Round 12 (layer 4): for sale T11 (free at 116.4)**

| Robot | Best order | Calculation [s] | By hand [s] | Code [s] |
|---|---|---|---|---|
| R1 | T11 | 87.8 + 11.2 = 99.0 → waits until 116.4, + 20 | 136.4 | 136.41 |
| R2 | T11 | 116.4 + 28.0 + 20 | 164.4 | 164.43 |
| R4 | T11 | 75.1 + 3.2 = 78.3 → waits until 116.4, + 20 | 136.4 | 136.41 |

**T11 is sold to R4, R1 and R2.** The slowest one is R2 with 164.4 s, so this is the changed bid of the whole group. All of them start together at 164.4 - 20 = **144.4 s**.

Places: R4 (1.45, -1.36), R1 (0.55, -1.36), R2 (1.0, -0.58).

**Round 13 (layer 5): for sale T13 (free at 164.4)**

| Robot | Best order | Calculation [s] | By hand [s] | Code [s] |
|---|---|---|---|---|
| R1 | T13 | 164.4 + 17.8 + 20 | 202.2 | 202.20 |
| R2 | T13 | 164.4 + 15.2 + 20 | 199.6 | 199.59 |
| R3 | T13 | 107.6 + 13.3 = 120.9 → waits until 164.4, + 20 | 184.4 | 184.43 |
| R4 | T13 | 164.4 + 23.4 + 20 | 207.8 | 207.87 |

**T13 is sold to R3, R2, R1 and R4.** The slowest one is R4 with 207.8 s, so this is the changed bid of the whole group. All of them start together at 207.8 - 20 = **187.8 s**.

Places: R3 (-0.75, 0.65), R2 (0.15, 0.65), R1 (-0.75, -0.25), R4 (0.15, -0.25).

**The new schedules**

| Robot | Schedule (start to end) [s] |
|---|---|
| R1 | T2 (9.5 to 19.5), T7 (47.0 to 62.0), T8 (77.8 to 87.8), T11 (144.4 to 164.4), T13 (187.8 to 207.8) |
| R2 | T1 (20.0 to 30.0), T7 (47.0 to 62.0), T10 (80.8 to 85.8), T9 (96.4 to 116.4), T11 (144.4 to 164.4), T13 (187.8 to 207.8) |
| R3 | T4 (15.0 to 20.0), T5 (32.1 to 37.1), T6 (60.1 to 75.1), T12 (102.6 to 107.6), T13 (187.8 to 207.8) |
| R4 | T3 (11.2 to 21.2), T6 (60.1 to 75.1), T11 (144.4 to 164.4), T13 (187.8 to 207.8) |

**What went wrong?** In round 10, R2 must do T9 after T10. T9 now ends at 116.4 s and not at 99.5 s. T11 has to wait for T9, so in round 11 the short task T12 has the
smaller bids and is sold first, to R3. For T11 only R1, R2 and R4 are left. R2 has to drive 2.8 m from T9, so T11 starts at 144.4 s and not at 99.5 s.

### `no_early_travel.yaml`

A robot stays at its old place until all predecessors of its next task are finished. Only then does it drive:

```
leave   = the later one of:  robot is free,  all predecessors are finished
arrive  = leave + drive
```

Layer 1 has no predecessors, so rounds 1 to 5 are the same as in section 4.

**Round 6 (layer 2): for sale T6 (free at 30.0), T7 (free at 37.1)**

| Robot | Best order | Calculation [s] | By hand [s] | Code [s] |
|---|---|---|---|---|
| R1 | T7 | 19.5 → stands until 37.1, + 6.1 = 43.2 + 15 | 58.2 | 58.20 |
| R2 | T6 | 30.0 + 20.8 + 15 | 65.8 | 65.83 |
| R3 | T6 | 37.1 + 23.0 + 15 | 75.1 | 75.14 |
| R4 | T6 | 21.2 → stands until 30.0, + 9.4 = 39.4 + 15 | 54.4 | 54.46 |

**T6 is sold to R4 and R2.** The slowest one is R2 with 65.8 s, so this is the changed bid of the whole group. All of them start together at 65.8 - 15 = **50.8 s**.

Places: R4 (1.3, -1.2), R2 (0.5, -1.2).

**Round 7 (layer 2): for sale T7 (free at 37.1)**

| Robot | Best order | Calculation [s] | By hand [s] | Code [s] |
|---|---|---|---|---|
| R1 | T7 | 19.5 → stands until 37.1, + 6.1 = 43.2 + 15 | 58.2 | 58.20 |
| R3 | T7 | 37.1 + 30.8 + 15 | 82.9 | 82.92 |

**T7 is sold to R1 and R3.** The slowest one is R3 with 82.9 s, so this is the changed bid of the whole group. All of them start together at 82.9 - 15 = **67.9 s**.

Places: R1 (-1.5, -1.1), R3 (-1.5, -0.3).

**Round 8 (layer 3): for sale T8 (free at 65.8), T9 (free at 82.9), T10 (free at 82.9)**

| Robot | Best order | Calculation [s] | By hand [s] | Code [s] |
|---|---|---|---|---|
| R1 | T8 | 82.9 + 15.8 + 10 | 108.7 | 108.73 |
| R2 | T8 | 65.8 + 7.8 + 10 | 83.6 | 83.64 |
| R3 | T10 | 82.9 + 18.8 + 5 | 106.7 | 106.71 |
| R4 | T8 | 65.8 + 14.3 + 10 | 90.1 | 90.15 |

**T8 is sold to R2.** Its schedule ends at 83.6 s.

**Round 9 (layer 3): for sale T9 (free at 82.9), T10 (free at 82.9)**

| Robot | Best order | Calculation [s] | By hand [s] | Code [s] |
|---|---|---|---|---|
| R1 | T10 | 82.9 + 23.3 + 5 | 111.2 | 111.27 |
| R2 | T8 → T10 | 65.8 + 7.8 + 10 + 11.2 + 5 | 99.8 | 99.82 |
| R3 | T10 | 82.9 + 18.8 + 5 | 106.7 | 106.71 |
| R4 | T10 | 65.8 → stands until 82.9, + 20.2 = 103.1 + 5 | 108.1 | 108.17 |

**T10 is sold to R2.** Its schedule ends at 99.8 s.

**Round 10 (layer 3): for sale T9 (free at 82.9)**

| Robot | Best order | Calculation [s] | By hand [s] | Code [s] |
|---|---|---|---|---|
| R1 | T9 | 82.9 + 24.7 + 20 | 127.6 | 127.62 |
| R2 | T8 → T10 → T9 | 65.8 + 7.8 + 10 + 11.2 + 5 + 10.6 + 20 | 130.4 | 130.45 |
| R3 | T9 | 82.9 + 17.5 + 20 | 120.4 | 120.42 |
| R4 | T9 | 65.8 → stands until 82.9, + 30.6 = 113.5 + 20 | 133.5 | 133.53 |

**T9 is sold to R3.** Its schedule ends at 120.4 s.

**Round 11 (layer 4): for sale T11 (free at 120.4), T12 (free at 99.8)**

| Robot | Best order | Calculation [s] | By hand [s] | Code [s] |
|---|---|---|---|---|
| R1 | T12 | 82.9 → stands until 99.8, + 30.0 = 129.8 + 5 | 134.8 | 134.84 |
| R2 | T12 | 99.8 + 10.2 + 5 | 115.0 | 115.02 |
| R3 | T12 | 120.4 + 6.7 + 5 | 132.1 | 132.12 |
| R4 | T12 | 65.8 → stands until 99.8, + 30.0 = 129.8 + 5 | 134.8 | 134.79 |

**T12 is sold to R2.** Its schedule ends at 115.0 s.

**Round 12 (layer 4): for sale T11 (free at 120.4)**

| Robot | Best order | Calculation [s] | By hand [s] | Code [s] |
|---|---|---|---|---|
| R1 | T11 | 82.9 → stands until 120.4, + 25.0 = 145.4 + 20 | 165.4 | 165.42 |
| R3 | T11 | 120.4 + 28.0 + 20 | 168.4 | 168.43 |
| R4 | T11 | 65.8 → stands until 120.4, + 3.2 = 123.6 + 20 | 143.6 | 143.58 |

**T11 is sold to R4, R1 and R3.** The slowest one is R3 with 168.4 s, so this is the changed bid of the whole group. All of them start together at 168.4 - 20 = **148.4 s**.

Places: R4 (1.45, -1.36), R1 (0.55, -1.36), R3 (1.0, -0.58).

**Round 13 (layer 5): for sale T13 (free at 168.4)**

| Robot | Best order | Calculation [s] | By hand [s] | Code [s] |
|---|---|---|---|---|
| R1 | T13 | 168.4 + 17.8 + 20 | 206.2 | 206.20 |
| R2 | T13 | 115.0 → stands until 168.4, + 13.3 = 181.7 + 20 | 201.7 | 201.77 |
| R3 | T13 | 168.4 + 15.2 + 20 | 203.6 | 203.60 |
| R4 | T13 | 168.4 + 23.4 + 20 | 211.8 | 211.88 |

**T13 is sold to R2, R3, R1 and R4.** The slowest one is R4 with 211.8 s, so this is the changed bid of the whole group. All of them start together at 211.8 - 20 = **191.8 s**.

Places: R2 (-0.75, 0.65), R3 (0.15, 0.65), R1 (-0.75, -0.25), R4 (0.15, -0.25).

**The new schedules**

| Robot | Schedule (start to end) [s] |
|---|---|
| R1 | T2 (9.5 to 19.5), T7 (67.9 to 82.9), T11 (148.4 to 168.4), T13 (191.8 to 211.8) |
| R2 | T1 (20.0 to 30.0), T6 (50.8 to 65.8), T8 (73.6 to 83.6), T10 (94.8 to 99.8), T12 (110.0 to 115.0), T13 (191.8 to 211.8) |
| R3 | T4 (15.0 to 20.0), T5 (32.1 to 37.1), T7 (67.9 to 82.9), T9 (100.4 to 120.4), T11 (148.4 to 168.4), T13 (191.8 to 211.8) |
| R4 | T3 (11.2 to 21.2), T6 (50.8 to 65.8), T11 (148.4 to 168.4), T13 (191.8 to 211.8) |

### All three compared

| | Plan by hand | Plan of the code | By hand with the own places | Simulation |
|---|---|---|---|---|
| `mission` | 163.6 | 163.66 | 159.0 | 159.1 |
| `append` | 207.8 | 207.87 | 194.8 | 196.3 |
| `no_early_travel` | 211.8 | 211.88 | 199.3 | 199.4 |

In `append`, about 1.5 s are left between the own places and the simulation. There R2 meets R3 on its way to T11. They come as close as 0.44 m, and R2 needs 25.5 s and
not 23.9 s. In the other two runs nobody comes closer than 0.56 m.

---

## 9. Check it yourself

The numbers of the code are in the output of the auctioneer. This shows the plan without driving, if you write `mission: {drive: false}` into the config file:

```bash
ros2 launch consensus_auction run.launch.py experiment:=a4_own_mission/mission.yaml use_sim:=true
```

The start of the simulator (terminal 1) is still necessary, because the bidders need the positions of the robots.

The simulation in this document is the run `results/a4_mission`. This prints its times again:

```bash
ros2 run consensus_auction plot_mission --bag_name a4_mission
```

**How the tables were made:** a small script did the arithmetic with the rules of section 2 and the rounding of a calculation on paper. It does not
use the code of the auction. The column "Code" comes from the messages that the robots really sent in the recorded runs.
