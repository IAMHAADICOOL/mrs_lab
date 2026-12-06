# The report: how to make its figures and numbers again

This folder has the Lab 1 and Lab 2 report (`MRS_Lab1_Lab2_Report.docx` and `.pdf`) and everything that makes its figures.
Figures and bags are not in git (`flocking_logs/` is ignored), so you make them again with the steps below.

Paths are from the workspace folder. Commands that use ROS need this first:

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
```

Use the system Python (`/usr/bin/python3`) for the scripts below. If a virtual environment is active (the prompt starts with `(venv)`), run `deactivate` first, or `ffanalyze.py` fails with a NumPy and SciPy error.

## Which figure comes from where

The figure numbers are the ones in the current .docx. If you add or remove a figure they move.

| Figure | What | How it is made |
|---|---|---|
| 1 | Stage with the ten robots on the start circle | Screenshot, see [Screenshots](#screenshots) |
| 2, 3 | Node and topic diagram, the maps | [Diagrams](#diagrams-sections-1-and-2) |
| 4, 5, 6, 7 | Steer and touch sensor, avoidance strength, arrival rule, straight and path field | [Diagrams](#diagrams-sections-1-and-2) |
| 8 | The field and the route in RViz | Screenshot |
| 9, 10, 11, 12, 14, 15, 16 | Velocity and acceleration of one robot in Lab 1 sets B, E, C, D, F, G, H | [Lab 1 figures](#lab-1-figures-sets-a-to-j) |
| 13 | Distance between two robots on the start circle | `python3 report/start_circle_figure.py`, see [Diagrams](#diagrams-sections-1-and-2) |
| 17, 18, 19, 20 | Paths and centroid distance on the empty map, test map, simple maze, hard maze | [Lab 2 figures](#lab-2-figures-and-numbers) |
| 21 | RViz at the end of a hard maze run | Screenshot |
| 22 | Straight mode in the simple and hard maze | [Lab 2 figures](#lab-2-figures-and-numbers) |
| Tables of Section 4 | Times, contacts, wall distances | `ffanalyze.py`, see [Lab 2 figures](#lab-2-figures-and-numbers) |

## Diagrams (sections 1 and 2)

```bash
/usr/bin/python3 src/reynolds_flocking/report_tools/report_figs.py
```

This needs `matplotlib` and Graphviz (`sudo apt install graphviz`, for the node diagram). It saves in `flocking_logs/plots/report/`:

| File | Figure |
|---|---|
| `section1/architecture.png` | 2 |
| `section1/maps.png` | 3 |
| `section2/steer_and_touch.png` | 4 |
| `section2/avoidance_strength.png` | 5 |
| `section2/arrival_rule.png` | 6 |
| `section2/straight_vs_path_field.png` | 7 |

Figure 13 (the start circle) has its own script. It calculates the distance with *d* = 2 *r* sin(π/*N*) and saves `report/start_circle.png`:

```bash
/usr/bin/python3 report/start_circle_figure.py
```

## Lab 1 figures (sets A to J)

**Record a set.** Start from the Lab 1 parameter file, which is in git history, change what the set changes, and run for about 90 s:

```bash
git show 41740d2:src/reynolds_flocking/config/flocking_params.yaml > ~/lab1_params.yaml
```

Then edit `~/lab1_params.yaml` for the set. The values below are the ones that differ from set A (Table 2 of the report). Everything else stays as in the file: `obstacle_mode: 'steer'`, `look_ahead` 0.8, `touch_distance` 0.2, separation power 3, speeds 0.15 to 0.3 m/s, seed 42. The robots, map and start circle are set in `src/sphero_simulation/sphero_stage/launch/launch_params.yaml`. Unless the table says otherwise, use 10 robots, `map_name: 'empty_10x10'` and `radius: 1.0` (centre 0, 0).

| Set | Change from set A |
|---|---|
| A | none (`weight_separation` 0.06, `weight_alignment` 1.0, `weight_cohesion` 0.5, `neighbour_radius` 1.0, `fov_degrees` 270, `max_acceleration` 0.5) |
| B | `weight_separation: 0.12`, `max_acceleration: 1.0` |
| C | `weight_alignment: 0` |
| D | `weight_cohesion: 2.0` |
| E | `weight_separation: 0.005` |
| F | `neighbour_radius: 0.4` |
| G | `fov_degrees: 90` |
| H | 30 robots (`num_of_robots: 30`) |
| I | `map_name: 'empty_3x3'` |
| J | `map_name: 'hard_maze_10x10'`, start circle centre (-1.5, 0), `radius: 0.6` |

Terminals 1 and 2 are the same as in the main [README](../README.md#run-the-lab). In Terminal 3 give the edited file, and stop everything with `Ctrl+C` after about 90 s:

```bash
ros2 launch sphero_stage start.launch.py
ros2 launch reynolds_flocking record_bag.launch.py bag_name:=set_B
ros2 launch reynolds_flocking flocking.launch.py params_file:=$HOME/lab1_params.yaml
```

**Make the plots.** The plot folder is `flocking_logs/plots/<bag_name>` by default, which is where the report looks. The robot is chosen with `--robot`. The report uses these robots:

```bash
ros2 run reynolds_flocking plot_flocking --bag_name set_B --robot 0     # Figure 9
ros2 run reynolds_flocking plot_flocking --bag_name set_E --robot 2     # Figure 10
ros2 run reynolds_flocking plot_flocking --bag_name set_C --robot 0     # Figure 11
ros2 run reynolds_flocking plot_flocking --bag_name set_D --robot 0     # Figure 12
ros2 run reynolds_flocking plot_flocking --bag_name set_F --robot 2     # Figure 14
ros2 run reynolds_flocking plot_flocking --bag_name set_G --robot 1     # Figure 15
ros2 run reynolds_flocking plot_flocking --bag_name set_H --robot 13    # Figure 16
```

Each command makes `velocity_robot_<n>.png` (left half of the figure) and `accelerations_robot_<n>.png` (right half). The Lab 1 bags were recorded with the Lab 1 version of the code. The current code has the Lab 2 parts as well, but they do nothing without a goal, so a new run should be similar. Stage is not deterministic, so it will not be the same: the counts of collisions and the times of the spikes can differ.

## Lab 2 figures and numbers

**The runs.** There are 11 runs, all with the names `rep65_<map>_<goal mode>_<avoidance>`. In each run ten robots start on the circle, the goal is sent 3 s after the node has printed `Map received`, and the run goes on for the seconds in the table after that.

These values are the same in all runs (put them in a copy of `flocking_params.yaml` and give it with `params_file:=`):

```
fov_degrees: 360.0   weight_separation: 0.12   weight_alignment: 1.0   weight_cohesion: 0.65
max_acceleration: 1.0   random_seed: 42   look_ahead: 1.2   clearance: 0.15
touch_distance: 0.3   weight_obstacle: 1.0
```

The values that change with the run:

| Map (`map_name`) | Start circle centre, radius | Goal | Seconds | `neighbour_radius` | `field_width` |
|---|---|---|---|---|---|
| `empty_10x10` | (0, 0), 1.0 | (3.5, 3.5) | 50 | 1.0 | 0.15 |
| `test_10x10` | (0, 0), 0.6 | (3.5, -3.5) | 60 | 1.0 | 0.15 |
| `simple_maze_10x10` | (-2.5, -1.2), 0.6 | (-2.5, -3.8) | 70 | 1.0 | 0.15 |
| `hard_maze_10x10` | (-1.5, 0), 0.6 | (3.5, -3.5) | 85 | 2.0 | 0.10 |

| Bag name | `goal_mode` | `obstacle_mode` |
|---|---|---|
| `rep65_empty10_path_steer`, `rep65_test_path_steer`, `rep65_simple_path_steer`, `rep65_hard_path_steer` | `'path'` | `'steer'` |
| `rep65_test_straight_steer`, `rep65_simple_straight_steer`, `rep65_hard_straight_steer` | `'straight'` | `'steer'` |
| `rep65_empty10_path_field`, `rep65_test_path_field`, `rep65_simple_path_field`, `rep65_hard_path_field` | `'path'` | `'field'` |

The map, start circle and number of robots are set in `launch_params.yaml`. Run the three launch commands as for Lab 1, and send the goal from a terminal (this is the command from the main README):

```bash
ros2 topic pub --times 2 --rate 1 /goal_pose geometry_msgs/PoseStamped "{header: {frame_id: map}, pose: {position: {x: 3.5, y: -3.5}}}"
```

Check in the node log that `New goal` appears. If the goal is sent before the node has subscribed, it is lost, and you must send it again.

**Plots.** The report looks for the plots of each run in `flocking_logs/plots/report/lab2/<map>_<goal mode>_<avoidance>`, for example for `rep65_empty10_path_steer`:

```bash
ros2 run reynolds_flocking plot_flocking --bag_name rep65_empty10_path_steer \
    --plot_folder flocking_logs/plots/report/lab2/empty10_path_steer
```

The figures use `trajectories_on_map.png` and `centroid_to_goal.png`. Figures 17 to 20 are the four `path_steer` runs, and Figure 22 is the `trajectories_on_map.png` of `simple_straight_steer` and `hard_straight_steer`.

**Numbers.** The tables of Section 4 come from `ffanalyze.py`. It reads the map from the bag name, so the name must contain `empty10`, `test`, `simple` or `hard` as the second part (as in `rep65_test_path_steer`). Save the result of all 11 bags in the file the report reads:

```bash
/usr/bin/python3 src/reynolds_flocking/report_tools/ffanalyze.py \
    rep65_empty10_path_steer rep65_test_path_steer rep65_simple_path_steer rep65_hard_path_steer \
    rep65_test_straight_steer rep65_simple_straight_steer rep65_hard_straight_steer \
    rep65_empty10_path_field rep65_test_path_field rep65_simple_path_field rep65_hard_path_field \
    > flocking_logs/plots/report/lab2/metrics_all_runs.txt
```

The script prints one line per bag: whether it stayed in one group, robot and wall contacts, the closest wall distance, and the time to the goal. It also writes `flocking_logs/results_ff.json`.

## Screenshots

Three figures are screenshots, not scripts. Crop them to the map area.

- **Figure 1:** the Stage window right after `ros2 launch sphero_stage start.launch.py`, with ten robots on the start circle.
- **Figure 8:** RViz with the `PathField heat map` and the `Planned route` of the simple maze. Start the simulator with `start_rviz:=true`, start the flocking, and click **2D Goal Pose** on the far side of the wall.
- **Figure 21:** RViz at the end of the hard maze run, with the `Path robot_0` to `Path robot_9` lines.

## Build the report again

```bash
cd report
/usr/bin/python3 build_report.py
soffice --headless --convert-to pdf MRS_Lab1_Lab2_Report.docx
```

`build_report.py` needs `python-docx` and `matplotlib`. Each `s*.py` file writes one section, and the equations in `eq/` are drawn at the same time. The scripts read the figures from `flocking_logs/plots` and the code listings from `src/reynolds_flocking/reynolds_flocking`. The folder paths are written at the top of `s3_lab1.py`, `s4_lab2.py` and `s6_code.py`, so change them if your workspace is somewhere else.

**Warning:** the .docx was edited by hand after the last build (text changes, Figure 13, and the `free_distance` explanation and listing in Section 6.3). Building again makes a new file from the `s*.py` files and loses those edits. Copy the edits into the `s*.py` files first, or copy the .docx to another name before you build, because the build writes to the same file name.
