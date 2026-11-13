# MRS Lab 1: Reynolds Flocking

Ten simulated robots move together as one flock and avoid walls, using Reynolds' rules: separation, alignment and cohesion.

The simulator is Stage. The robot control code is in `src/reynolds_flocking`.

## What you need

- Ubuntu 24.04
- ROS 2 Jazzy (desktop install)

## Set up the workspace

Do these steps once.

**1. Download the code.** The `--recurse-submodules` part is needed, because it also downloads the `Stage` and `stage_ros2` folders.

```bash
git clone --recurse-submodules https://github.com/IAMHAADICOOL/mrs_lab1.git
cd mrs_lab1
```

**2. Install the required packages.**

```bash
source /opt/ros/jazzy/setup.bash
sudo apt update
sudo apt install ros-jazzy-ackermann-msgs
rosdep update
rosdep install --from-paths src --ignore-src -r -y
```

**3. Build the workspace.**

```bash
colcon build --symlink-install
```

## Run the lab

You need three terminals. Run these commands from the workspace folder.

**Terminal 1: start the simulator.** A Stage window should open. Add `start_rviz:=true` to also open RViz (see [Navigation to a goal](#navigation-to-a-goal-lab-2)).

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
ros2 launch sphero_stage start.launch.py
```

**Terminal 2: start recording a bag.**

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
ros2 launch reynolds_flocking record_bag.launch.py bag_name:=my_test
```

`my_test` is the name of this run. The bag is saved in `flocking_logs/bags/my_test`. The bag is a folder, and that folder must not exist yet, so use a new name for each run.

It records these topics for every robot:

- `cmd_vel`: the commanded velocity
- `odom`: the position, used to work out the actual velocity
- `flocking/...`: the acceleration of each rule and the total
- `/goal_pose` and `/map`: the goal and the map, for the Lab 2 plots

**Terminal 3: start the flocking.** The robots should start moving.

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
ros2 launch reynolds_flocking flocking.launch.py
```

**To stop:** press `Ctrl+C` in Terminal 3, then Terminal 2, then Terminal 1. Always stop the recording with `Ctrl+C`, because the bag is only finished when the recorder closes it.

## See the results

After stopping, plot the bag:

```bash
ros2 run reynolds_flocking plot_flocking --bag_name my_test
```

This saves three plots in `flocking_logs/plots/my_test`:

- `velocities_all_robots.png`: commanded and actual vx and vy of every robot over time
- `velocity_robot_0.png`: commanded and actual velocity of one robot, in x and y
- `accelerations_robot_0.png`: the acceleration of each rule and the total, for one robot

When the bag has a goal, there are two more plots:

- `trajectories_on_map.png`: the way of every robot, drawn on the map
- `centroid_to_goal.png`: distance of the swarm centroid to the goal, and the velocity of the centroid

For a bag recorded before this was added, tell the script which map was used with `--map_name`, for example `--map_name simple_maze_10x10`.

You can also choose the robot and where to save the plots:

```bash
ros2 run reynolds_flocking plot_flocking --bag_name my_test --robot 3 --plot_folder ~/my_plots
```

The plot folder is created if it does not exist. Plots already in that folder are replaced.

## Navigation to a goal (Lab 2)

The swarm drives to a goal point, slows down as it gets close, and stops. There is no goal until you give one, so the swarm flocks freely as in Lab 1.

**Give a goal in RViz.** Start the simulator with RViz:

```bash
ros2 launch sphero_stage start.launch.py start_rviz:=true
```

In RViz, click **2D Goal Pose** in the toolbar, then click a free point on the map. You can click again at any time for a new goal.

**Or give a goal from a terminal.** It is published twice, one second apart, so that every node is sure to get it:

```bash
ros2 topic pub --times 2 --rate 1 /goal_pose geometry_msgs/PoseStamped "{header: {frame_id: map}, pose: {position: {x: 3.5, y: -3.5}}}"
```

**Two ways to find the way to the goal.** Set `goal_mode` in `flocking_params.yaml`:

| `goal_mode` | What it does |
|---|---|
| `straight` | Goes along the straight line to the goal. Fine in open space, but a wall in the way can trap the swarm |
| `path` | Goes around walls, using the walking distance to the goal. It finds the way through the mazes |

The other goal settings are in the same file: `weight_goal`, `slow_radius` (where the slowing down starts), `stop_radius` and `wall_margin`.

The defaults in `flocking_params.yaml` are the Lab 2 values: FOV 360°, `weight_separation` 0.12, `max_acceleration` 1.0 and `goal_mode: 'path'`. The Lab 1 report sets list their own values. For the hard maze also set `neighbour_radius: 2.0`.

**What RViz shows.** Besides the map and the robots:

- `PathField heat map`: the walking distance to the goal, as colours
- `Planned route`: the way from the centre of the swarm to the goal
- `Goal markers`: the goal, and circles for the slowing and stopping radius
- `Path robot_0` to `Path robot_9`: the way every robot has driven

## Change the settings

| What to change | File |
|---|---|
| Map, number of robots, start positions | `src/sphero_simulation/sphero_stage/launch/launch_params.yaml` |
| Flocking strengths, speeds, obstacle avoidance | `src/reynolds_flocking/config/flocking_params.yaml` |
| Where bags and plots are saved (`log_folder`) | `src/reynolds_flocking/config/flocking_params.yaml` |

You do not need to build again after editing these files. Just stop and start the launch commands again.

`log_folder` is a full path, so change it if your workspace is in a different place.

Maps you can use for `map_name`:

- `empty_10x10`
- `empty_3x3`
- `test_10x10`
- `random_10x10`
- `simple_maze_10x10`
- `hard_maze_10x10`
