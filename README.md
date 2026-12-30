# MRS Labs 1–5: Flocking, Formations and Task Auctions

Ten simulated robots move together as one flock and avoid walls, using Reynolds' rules: separation, alignment and cohesion.

Labs 1 and 2 use the Stage simulator. The robot control code is in `src/reynolds_flocking`.

Lab 3 runs the same code on the herover robots: first in the hero_sim simulator, then on the real robots. Both run inside a Docker container. The Lab 3 version of the code is in `src/reynolds_flocking_hero`, and the Docker setup is in `src/mrs_docker_hero`. See [Lab 3: herovers in hero_sim (Docker)](#lab-3-herovers-in-hero_sim-docker).

Labs 4 and 5 are one project: four herovers meet, drive in formation, and share the tasks of a mission with an auction. They use the same Docker container as Lab 3. The code is in `src/consensus_auction` and `src/consensus_auction_msgs`. See [Labs 4 and 5: consensus and task auction](#labs-4-and-5-consensus-and-task-auction).

## What you need

- Ubuntu 24.04
- ROS 2 Jazzy (desktop install)

## Set up the workspace

Do these steps once.

**1. Download the code.** The `--recurse-submodules` part is needed, because it also downloads the `Stage`, `stage_ros2` and `mrs_docker_hero` folders.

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

## Lab 3: herovers in hero_sim (Docker)

Lab 3 runs the flocking and the navigation to a goal on four herovers, in the [hero_sim](https://github.com/larics/hero_sim) simulator. hero_sim uses the same ROS 2 topics as the real herovers, so the same code later drives the real robots.

Everything runs inside a Docker container with ROS 2 Humble. You don't need Humble on your laptop. Two folders are shared between the laptop and the container:

| Folder on the laptop | Folder in the container | What it is |
|---|---|---|
| `src/mrs_docker_hero` | `~/ros2_ws/src/hero_mrs` | the Docker setup ([larics/mrs_docker_hero](https://github.com/larics/mrs_docker_hero), a submodule of this repository) |
| `src/reynolds_flocking_hero` | `~/ros2_ws/src/reynolds_flocking_hero` | the Lab 3 flocking package |

You edit the code on your laptop and build and run it in the container.

### Install Docker, build the image and bind the package

Do this once. Follow the official instructions in [mrs_docker_hero/docs/installation.md](https://github.com/larics/mrs_docker_hero/blob/master/docs/installation.md), with these differences:

- **Step 2.1 (download the repository):** skip it. The repository is already in `src/mrs_docker_hero`, so use that folder wherever the instructions say `~/mrs_docker_hero`:
  ```bash
  cd src/mrs_docker_hero
  docker build -t mrs_hero_image .
  ```
- **Step 3.1 (bind your package):** in `src/mrs_docker_hero/first_run.sh`, set `MY_PACKAGE_PATH` to the full path of the Lab 3 package. If the workspace is in another folder, change the path:
  ```bash
  MY_PACKAGE_PATH="~/University_of_Zagreb/mrs_ws/src/reynolds_flocking_hero"
  ```
  After this edit, `git status` shows `src/mrs_docker_hero` as modified. That is expected: keep the change on your laptop and don't commit it.
- **Step 3.4 (create the container):** run `first_run.sh` from its own folder, because it shares the folder it is started from:
  ```bash
  cd src/mrs_docker_hero
  ./first_run.sh
  ```

The package is bound only when the container is created. If the container already existed before you set `MY_PACKAGE_PATH`, delete it with `docker rm mrs_hero_container` and run `./first_run.sh` again (see [Create the container again](https://github.com/larics/mrs_docker_hero/blob/master/docs/installation.md#create-the-container-again)).

### tmux basics

hero_sim starts in a tmux session called `hero_sim`. tmux gives you many terminals in one window: a **session** holds **windows** (like browser tabs), and a window can be split into **panes**.

`Ctrl+b, c` means: press `Ctrl+b`, let go, then press `c`.

| Keys | What it does |
|---|---|
| `Ctrl+b, c` | open a new window |
| `Shift` + left/right arrow | go to the previous/next window |
| `Ctrl` + arrows | go to the pane left, right, up or down |
| `Ctrl+b, %` | split the pane left and right |
| `Ctrl+b, "` | split the pane top and bottom |
| `Ctrl+b, [` | scroll through a pane's output (arrows or PgUp/PgDn, `q` to stop) |
| `Ctrl+b, d` | leave the session; it keeps running (`tmux attach -t hero_sim` to go back) |
| `Ctrl+b, k` | **stop everything in the session** and close it |

The bottom bar lists the windows by number, starting at 0, and the current one is marked with `*`. More is in the [Docker and tmux tutorial](https://github.com/larics/mrs_docker_hero/blob/master/docs/tutorial_docker_tmux.md#tmux).

### Run Lab 3, step by step

Task 3 has two test runs. Each has all its steps below:

- [Empty map (task 3a)](#empty-map-task-3a): the swarm drives from point to point.
- [Simple maze (task 3b)](#simple-maze-task-3b): the swarm drives from Start (lower left) to Finish (upper right).

The same missions on the real robots are in [Real herovers (lab session)](#real-herovers-lab-session).

### Empty map (task 3a)

**1. Get a terminal inside the container.**

- **The very first time:** `./first_run.sh` (see [Install Docker, build the image and bind the package](#install-docker-build-the-image-and-bind-the-package)) creates the container and already leaves you inside it, with the prompt `root@...:~/ros2_ws#`. Skip to step 2.
- **Every time after that:** the container still exists, it was only stopped when you left it. Start it again from a terminal on the laptop:
  ```bash
  docker start -i mrs_hero_container
  ```

**2. Start hero_sim with the 4-herover scenario from our package.** The hero_sim RViz window opens, and you are now in the tmux session `hero_sim`, in window 0. It has two panes: the simulator and the octomap server.

```bash
cd ~/ros2_ws/src/hero_sim/startup
bash start.sh ~/ros2_ws/src/reynolds_flocking_hero/config/hero_empty_4x4.yaml
```

**3. `Ctrl+b, c`: new window (1). Start recording a bag.** Use a new name for each run, because the bag folder must not exist yet:

```bash
source ~/ros2_ws/install/setup.bash
ros2 launch reynolds_flocking_hero record_bag.launch.py bag_name:=empty_run1
```

**4. `Ctrl+b, c`: new window (2). Start the flocking.** Use the same scenario file as in step 2, because the launch file reads the number of robots from it. Our own RViz window opens, with the map, the path field heat map, the planned route, the goal and the path of every robot. The robots start to flock.

```bash
source ~/ros2_ws/install/setup.bash
ros2 launch reynolds_flocking_hero flocking.launch.py scenario:=hero_empty_4x4.yaml
```

**5. Give the goals.** In our RViz window (not the hero_sim one), click **2D Goal Pose**, then click a point on the map. Or `Ctrl+b, c` for a new window (3) and publish them from there. Send them one after another, and wait until the swarm has stopped at a goal before you send the next one, which takes about 40 s:

```bash
ros2 topic pub --times 2 --rate 1 /goal_pose geometry_msgs/msg/PoseStamped "{header: {frame_id: world}, pose: {position: {x: 1.3, y: 1.3}}}"
ros2 topic pub --times 2 --rate 1 /goal_pose geometry_msgs/msg/PoseStamped "{header: {frame_id: world}, pose: {position: {x: 1.3, y: -1.3}}}"
ros2 topic pub --times 2 --rate 1 /goal_pose geometry_msgs/msg/PoseStamped "{header: {frame_id: world}, pose: {position: {x: -1.3, y: 1.3}}}"
```

The frame is `world`, not `map` as in Stage.

**6. Optional: live plot of commanded and actual velocity, with PlotJuggler.** In a new window (`Ctrl+b, c`).

PlotJuggler is not in the image. If it is not installed in this container yet, install it first (as root, no `sudo`). It stays installed until the container is deleted with `docker rm`:

```bash
apt-get update && apt-get install -y ros-humble-plotjuggler-ros
```

Start it with the layout from our package:

```bash
ros2 run plotjuggler plotjuggler --layout ~/ros2_ws/src/reynolds_flocking_hero/config/plotjuggler_velocities.xml
```

1. PlotJuggler asks **Start the previously used streaming plugin? ROS2 Topic Subscriber**: click **Yes**.
2. The `cmd_vel` and `odom` topics of `herover_1` to `herover_4` are already selected: click **OK**.
3. The upper plot shows vx of all four robots and the lower plot vy. Each robot has its own colour, dark for the commanded velocity and light for the actual one: herover_1 blue, herover_2 orange, herover_3 green, herover_4 red. Both topics give the velocity in the robot's own frame, so they can be compared directly.
4. **Buffer** (top left, under Streaming) is how many seconds the plots keep, 5 by default. Set it higher, for example 200, to see the whole run.

PlotJuggler can also open a recorded bag afterwards: load the `.db3` file in `flocking_logs/bags/<bag name>/`.

**7. Stop, in this order:**

1. Go to window 2 (flocking) with `Shift` + arrows and press `Ctrl+C`. Every robot gets a stop command.
2. Go to window 1 (bag) and press `Ctrl+C`. The bag is only finished when the recorder closes it.
3. Press `Ctrl+b, k` to stop the simulator and close the session.
4. `exit` leaves the container.

**8. Plot the bag.** In the container (start it again with `docker start -i mrs_hero_container` if you left it):

```bash
source ~/ros2_ws/install/setup.bash
ros2 run reynolds_flocking_hero plot_flocking --bag_name empty_run1
```

The plots are the same as in Labs 1 and 2. The robots are named `herover_1` to `herover_4`, so the files are called `velocity_herover_1.png`, `accelerations_herover_1.png` and so on. Choose another robot with `--robot 3`. On the laptop, bags and plots are in `src/reynolds_flocking_hero/flocking_logs/`.

### Simple maze (task 3b)

The swarm drives from Start (lower left) to Finish (upper right).

**1. Get a terminal inside the container.** On the laptop:

```bash
docker start -i mrs_hero_container
```

If you are still inside the container from task 3a, skip this step.

**2. Start hero_sim with the simple maze scenario from our package.** The hero_sim RViz window opens, and you are now in the tmux session `hero_sim`, in window 0. It has two panes: the simulator and the octomap server.

```bash
cd ~/ros2_ws/src/hero_sim/startup
bash start.sh ~/ros2_ws/src/reynolds_flocking_hero/config/hero_simple_maze_4x4.yaml
```

**3. `Ctrl+b, c`: new window (1). Start recording a bag.** Use a new name for each run, because the bag folder must not exist yet:

```bash
source ~/ros2_ws/install/setup.bash
ros2 launch reynolds_flocking_hero record_bag.launch.py bag_name:=maze_run1
```

**4. `Ctrl+b, c`: new window (2). Start the flocking.** Use the same scenario file as in step 2, because the launch file reads the number of robots from it. Our own RViz window opens, with the map, the path field heat map, the planned route, the goal and the path of every robot. The robots start to flock.

```bash
source ~/ros2_ws/install/setup.bash
ros2 launch reynolds_flocking_hero flocking.launch.py scenario:=hero_simple_maze_4x4.yaml
```

**5. Give the goal: the Finish point in the upper right.** In our RViz window (not the hero_sim one), click **2D Goal Pose**, then click the Finish point. Or `Ctrl+b, c` for a new window (3) and publish it from there:

```bash
ros2 topic pub --times 2 --rate 1 /goal_pose geometry_msgs/msg/PoseStamped "{header: {frame_id: world}, pose: {position: {x: 1.3, y: 1.35}}}"
```

The frame is `world`, not `map` as in Stage. The swarm follows the path field around the walls and reaches the Finish in about two minutes.

**6. Optional: live plot of commanded and actual velocity, with PlotJuggler.** In a new window (`Ctrl+b, c`).

PlotJuggler is not in the image. If it is not installed in this container yet, install it first (as root, no `sudo`). It stays installed until the container is deleted with `docker rm`:

```bash
apt-get update && apt-get install -y ros-humble-plotjuggler-ros
```

Start it with the layout from our package:

```bash
ros2 run plotjuggler plotjuggler --layout ~/ros2_ws/src/reynolds_flocking_hero/config/plotjuggler_velocities.xml
```

1. PlotJuggler asks **Start the previously used streaming plugin? ROS2 Topic Subscriber**: click **Yes**.
2. The `cmd_vel` and `odom` topics of `herover_1` to `herover_4` are already selected: click **OK**.
3. The upper plot shows vx of all four robots and the lower plot vy. Each robot has its own colour, dark for the commanded velocity and light for the actual one: herover_1 blue, herover_2 orange, herover_3 green, herover_4 red. Both topics give the velocity in the robot's own frame, so they can be compared directly.
4. **Buffer** (top left, under Streaming) is how many seconds the plots keep, 5 by default. Set it higher, for example 200, to see the whole run.

**7. Stop, in this order:**

1. Go to window 2 (flocking) with `Shift` + arrows and press `Ctrl+C`. Every robot gets a stop command.
2. Go to window 1 (bag) and press `Ctrl+C`. The bag is only finished when the recorder closes it.
3. Press `Ctrl+b, k` to stop the simulator and close the session.
4. `exit` leaves the container.

**8. Plot the bag.** In the container (start it again with `docker start -i mrs_hero_container` if you left it):

```bash
source ~/ros2_ws/install/setup.bash
ros2 run reynolds_flocking_hero plot_flocking --bag_name maze_run1
```

The plots are saved in `flocking_logs/plots/maze_run1`. Besides the velocity and acceleration plots, `trajectories_on_map.png` shows the way of every robot through the maze, and `centroid_to_goal.png` shows how the distance of the swarm centre to the Finish goes down.

### Real herovers (lab session)

The teaching assistants give the exact steps in the lab session. The steps below are the most likely ones, based on the real-robot package `herover`, which is already in the container at `~/ros2_ws/src/herover`.

Our flocking code does not change: the real robots use the same topics as hero_sim (`/herover_N/cmd_vel`, `/herover_N/odom`, `/map`). Only the program behind those topics changes:

| | Simulation | Real robots |
|---|---|---|
| Start with | hero_sim's `start.sh` | herover's `start.sh` |
| `/herover_N/odom` comes from | the simulator | the OptiTrack cameras (motion capture), through `pose_filter` |
| `cmd_vel` goes to | the simulator | `cmd_vel_bridge`, which sends it to the robots over Wi-Fi |
| `/map` comes from | the map file, through hero_sim's map server | the same map file and map server |

Before we start:

- Connect the laptop to the lab Wi-Fi, the same network as the robots. The container uses the laptop's network, so nothing else needs to be set up.
- Never run hero_sim at the same time. It would also publish `/herover_N/odom` and `/map`.
- Only one person at a time may run the herover stack. Two laptops would send commands to the same robots.
- The map is not measured: it is the same picture as in hero_sim. In RViz, check that each robot appears among the walls where it really stands.
- Place the robots in free space, about 0.4 m apart and not touching a wall. For the maze, put them in the Start area (lower left). The start positions in the scenario file are not used, because the positions come from OptiTrack.
- Real robots do not stop when they touch a wall or each other, as they do in hero_sim. They push.

**1. Get a terminal inside the container.** On the laptop:

```bash
docker start -i mrs_hero_container
```

The prompt changes to `root@...:~/ros2_ws#`. If you are already inside the container, skip this step.

**2. Start the real-robot stack with the map of the task.** Use `empty_4x4` for task 3a and `simple_maze_4x4` for task 3b. You are now in the tmux session `herover`, in window 0. It has three panes: the drive stack (Wi-Fi bridge, OptiTrack, `pose_filter`), the map server, and hero_sim's RViz window.

```bash
cd ~/ros2_ws/src/herover/startup
bash start.sh simple_maze_4x4 teleop:=false
```

At the start it looks up the robots on the Wi-Fi. Check that it finds all four. `teleop:=false` turns off the gamepad: holding its LB button would drive herover_1 against the flocking.

**3. Check that the robots are seen.** In a new window (`Ctrl+b, c`):

```bash
ros2 topic hz /herover_1/odom      # Ctrl+C to stop. No messages: OptiTrack is not running or does not see the robot
ros2 topic info /map               # should show 1 publisher
```

**4. `Ctrl+b, c`: new window. Start recording a bag.** Use a new name for each run, because the bag folder must not exist yet:

```bash
source ~/ros2_ws/install/setup.bash
ros2 launch reynolds_flocking_hero record_bag.launch.py bag_name:=maze_real1
```

**5. `Ctrl+b, c`: new window. Start the flocking**, with the same command as in simulation. Here the scenario file is only used to count the robots (4). On the empty map the robots start to move straight away.

```bash
source ~/ros2_ws/install/setup.bash
ros2 launch reynolds_flocking_hero flocking.launch.py scenario:=hero_simple_maze_4x4.yaml    # task 3b
ros2 launch reynolds_flocking_hero flocking.launch.py scenario:=hero_empty_4x4.yaml          # task 3a
```

Our RViz window shows everything as in simulation (map, path field heat map, route, goal, the path of each robot), except the 3D robot models: hero_sim's `robot_models` node draws them, and it is not started on the real robots. Each robot is shown by its TF axes instead.

**6. Optional: 3D robot models in RViz.** In a new window (`Ctrl+b, c`). This only reads the robot names and model from the file. The models follow the robots' real positions from OptiTrack:

```bash
ros2 run hero_sim robot_models --ros-args -p config_path:=$HOME/ros2_ws/src/reynolds_flocking_hero/config/hero_simple_maze_4x4.yaml
```

**7. Give the goals.** In our RViz window (not the hero_sim one), click **2D Goal Pose**, then click a point on the map. Or `Ctrl+b, c` for a new window and publish them from there.

For the simple maze (task 3b), the Finish point in the upper right:

```bash
ros2 topic pub --times 2 --rate 1 /goal_pose geometry_msgs/msg/PoseStamped "{header: {frame_id: world}, pose: {position: {x: 1.3, y: 1.35}}}"
```

For the empty map (task 3a), one after another. Wait until the swarm has stopped at a goal before you send the next one:

```bash
ros2 topic pub --times 2 --rate 1 /goal_pose geometry_msgs/msg/PoseStamped "{header: {frame_id: world}, pose: {position: {x: 1.3, y: 1.3}}}"
ros2 topic pub --times 2 --rate 1 /goal_pose geometry_msgs/msg/PoseStamped "{header: {frame_id: world}, pose: {position: {x: 1.3, y: -1.3}}}"
ros2 topic pub --times 2 --rate 1 /goal_pose geometry_msgs/msg/PoseStamped "{header: {frame_id: world}, pose: {position: {x: -1.3, y: 1.3}}}"
```

**8. Live plot of commanded and actual velocity, with PlotJuggler.** The lab assessment asks for this plot. In a new window (`Ctrl+b, c`). PlotJuggler must already be installed, as in step 6 of task 3a. Do that at home, because installing needs internet.

Start it with the layout from our package:

```bash
ros2 run plotjuggler plotjuggler --layout ~/ros2_ws/src/reynolds_flocking_hero/config/plotjuggler_velocities.xml
```

1. PlotJuggler asks **Start the previously used streaming plugin? ROS2 Topic Subscriber**: click **Yes**.
2. The `cmd_vel` and `odom` topics of `herover_1` to `herover_4` are already selected: click **OK**.
3. The upper plot shows vx of all four robots and the lower plot vy. Each robot has its own colour, dark for the commanded velocity and light for the actual one: herover_1 blue, herover_2 orange, herover_3 green, herover_4 red.
4. **Buffer** (top left, under Streaming) is how many seconds the plots keep, 5 by default. Set it higher, for example 200, to see the whole run.

On the real robots the actual velocity is computed from the change of the OptiTrack position, so it is noisier than in simulation and comes a little later than the commanded one.

**9. Stop, in this order:**

1. `Ctrl+C` in the flocking window. Every robot gets a stop command.
2. `Ctrl+C` in the bag window. The bag is only finished when the recorder closes it.
3. `Ctrl+b, k` to stop the real-robot stack and close the session (or, from another terminal, `tmux kill-session -t herover`).

If a program crashes, the robots still stop by themselves: the bridge sends a stop after 2 s without commands, and each robot stops itself after 2 s without messages over Wi-Fi.

**10. Plot the bag.** In the container:

```bash
source ~/ros2_ws/install/setup.bash
ros2 run reynolds_flocking_hero plot_flocking --bag_name maze_real1
```

The plots are saved in `flocking_logs/plots/maze_real1`, the same plots as in simulation.

**If the stack runs on the assistants' computer** (they start OptiTrack and the bridge, and you only run the flocking), skip step 2 and let your container talk to theirs. Type this in every new window before the other commands, with the domain ID they give you:

```bash
export ROS_LOCALHOST_ONLY=0
export ROS_DOMAIN_ID=<their number>
```

**If `/map` has no publisher**, start the map server yourself with the scenario of the task. It only publishes the map and does not start any simulated robots:

```bash
ros2 launch hero_sim octomap.launch.py config:=$HOME/ros2_ws/src/reynolds_flocking_hero/config/hero_simple_maze_4x4.yaml
```

### Lab 3 settings and notes

| What to change | File |
|---|---|
| Robots, start positions, map | `src/reynolds_flocking_hero/config/hero_simple_maze_4x4.yaml` and `hero_empty_4x4.yaml` (hero_sim scenarios) |
| Flocking strengths, speeds, obstacle avoidance, goal | `src/reynolds_flocking_hero/config/flocking_params.yaml` |

- The Lab 3 values are for robots that may drive at most 0.1 m/s: `max_speed` 0.1, `min_speed` 0.0, separation 0.05, alignment 0.5, cohesion 0.2, `goal_mode: 'path'`, `obstacle_mode: 'steer'`. The Lab 2 values are written next to them in the comments.
- Every change made for Lab 3 is marked with a `CHANGED` comment that says what was changed and why. In VS Code they are highlighted in orange, including the comment lines that continue them, and listed in the TODOs panel on the left. To see this:
  1. Install the extension **Todo Tree** (`gruntfuggly.todo-tree`): `code --install-extension gruntfuggly.todo-tree`
  2. Open the workspace folder (`mrs_ws`) in VS Code. The settings are in `.vscode/settings.json`.
  3. Check the path in `todo-tree.ripgrep.ripgrep` in that file. Todo Tree 0.0.226 does not find the search tool (ripgrep) of newer VS Code versions by itself. Without this path it shows "Nothing found" and highlights nothing. If your VS Code keeps ripgrep somewhere else, find it with `find /usr/share/code -name rg -type f` and put that path there.
  4. Reload the window: `Ctrl+Shift+P`, then **Developer: Reload Window**. Todo Tree only looks for ripgrep when it starts.
- No build is needed after editing Python or yaml files, because the workspace is built with `--symlink-install`. After adding new files, build again in the container: `cd ~/ros2_ws && colcon build --symlink-install --packages-select reynolds_flocking_hero`.
- Files created in the container (bags, plots) belong to root. If you can't edit or delete them on the laptop, run `sudo chown -R $USER src/reynolds_flocking_hero` there.
- RViz may print `GL_INVALID_VALUE` errors in the terminal. They are harmless.

## Labs 4 and 5: consensus and task auction

Labs 4 and 5 have one lab sheet with several assignments. Assignments 1 to 4 are finished in the simulator. The runs on the real herovers are still to do.

| Assignment | What the robots do | Guide |
|---|---|---|
| 1 | meet at one point (rendezvous), with five different communication topologies | [GUIDE_A1.md](src/consensus_auction/GUIDE_A1.md) |
| 2 | drive in a square, triangle or line, and follow a Crazyflie | [GUIDE_A2.md](src/consensus_auction/GUIDE_A2.md) |
| 3 | share the 10 tasks of the given mission with an auction, and do them | [GUIDE_A3.md](src/consensus_auction/GUIDE_A3.md) |
| 4 | the same with our own mission of 13 tasks | [GUIDE_A4.md](src/consensus_auction/GUIDE_A4.md) |

**This README only shows how to run everything. To understand the code, read the guides.** They explain the idea, every file, the config files, the results and the most common problems. Each guide builds on the one before, so start with Assignment 1.

All bids and schedules of the two missions are also calculated step by step, and compared with the code and the simulation: [HAND_CALCULATION_A3.md](src/consensus_auction/HAND_CALCULATION_A3.md) and [HAND_CALCULATION_A4.md](src/consensus_auction/HAND_CALCULATION_A4.md).

Where the maps are defined, and how to make a new one, is in [MAP.md](MAP.md).

### Load the packages into the container

You need the container `mrs_hero_container` from Lab 3. If you don't have it yet, do [Install Docker, build the image and bind the package](#install-docker-build-the-image-and-bind-the-package) first. The Lab 4 packages don't have to be bound: a script copies them into the container.

| Command, in `src/consensus_auction` on the laptop | What it does |
|---|---|
| `./start_container.sh` | starts the container, copies and builds both packages, and opens a terminal in it. When you type `exit`, the results are copied to the laptop |
| `./start_container.sh upload` | only copies and builds again. Use it after every change |
| `./start_container.sh results` | only copies the results to the laptop |

Always edit the files on the laptop, because the next upload replaces the ones in the container. The first upload needs internet, because it installs `networkx`.

### Run an assignment, step by step

These steps are the same for all four assignments. Only the experiment file and the plot program change. They are in the [table below](#all-experiments). The example is the ring of Assignment 1.

**1. Terminal 1: open the container and start the simulator.**

```bash
cd src/consensus_auction
./start_container.sh
ros2 launch consensus_auction sim.launch.py experiment:=a1_rendezvous/ring.yaml
```

The window of the simulator opens, as in Lab 3. It only shows the robots, their names and the map. Add `rviz:=false` if you don't want this window.

Don't use hero_sim's `start.sh` from Lab 3 here: it also starts the Crazyflie, always.

**2. Terminal 2: start the robots, the recording and RViz.** Use the same experiment file as in step 1:

```bash
docker exec -it mrs_hero_container bash
ros2 launch consensus_auction run.launch.py experiment:=a1_rendezvous/ring.yaml bag_name:=my_ring use_sim:=true
```

Our own RViz window opens, with all the drawings: paths, arrows, goals and tasks. It looks at the same world from another angle than the simulator window. One grid square is 1 m in both.

- `bag_name` is the name of the run. If you use the same name again, the old run is replaced.
- `use_sim:=true` is needed for the simulator. Without it, the settings of the real robots are used.
- The run stops by itself. `Ctrl+C` stops it earlier, and then every robot gets a stop command.

**3. Terminal 2: make the plots.**

```bash
ros2 run consensus_auction plot_rendezvous --bag_name my_ring
```

**4. Get the plots on the laptop.** Press `Ctrl+C` in terminal 1 and type `exit`. The bags and plots are now in `src/consensus_auction/results/my_ring`.

**For the next experiment,** start the simulator again too. Otherwise the robots begin where the last run ended.

### All experiments

| Assignment | Experiment files | Plot program | Time of one run |
|---|---|---|---|
| 1 | `a1_rendezvous/`: `ring.yaml`, `full.yaml`, `star.yaml`, `unbalanced.yaml`, `no_spanning_tree.yaml` | `plot_rendezvous` | 1 min |
| 2 | `a2_formation/`: `square.yaml`, `triangle.yaml`, `line.yaml`, `move.yaml`, `virtual_robot_p.yaml` | `plot_formation` | 1 to 2.5 min |
| 2, with the Crazyflie | `a2_formation/`: `leader_all_hear.yaml`, `leader_one_hears.yaml` | `plot_formation` | 3.5 min |
| 3 | `a3_given_mission/`: `mission.yaml`, `auctioneer_permission.yaml`, `no_early_travel.yaml` | `plot_mission` | 2.5 min |
| 4 | `a4_own_mission/`: `mission.yaml`, `append.yaml`, `no_early_travel.yaml` | `plot_mission` | 3 to 3.5 min |

The commands for one experiment of each other assignment. The first line is for terminal 1, the others are for terminal 2.

**Assignment 2: formation**

```bash
ros2 launch consensus_auction sim.launch.py experiment:=a2_formation/square.yaml
```
```bash
ros2 launch consensus_auction run.launch.py experiment:=a2_formation/square.yaml bag_name:=my_square use_sim:=true
ros2 run consensus_auction plot_formation --bag_name my_square
```

With `leader_all_hear.yaml` or `leader_one_hears.yaml`, the Crazyflie starts and flies by itself.

**Assignment 3: the given mission**

```bash
ros2 launch consensus_auction sim.launch.py experiment:=a3_given_mission/mission.yaml
```
```bash
ros2 launch consensus_auction run.launch.py experiment:=a3_given_mission/mission.yaml bag_name:=my_mission use_sim:=true
ros2 run consensus_auction plot_mission --bag_name my_mission
```

**Assignment 4: our own mission**

```bash
ros2 launch consensus_auction sim.launch.py experiment:=a4_own_mission/mission.yaml
```
```bash
ros2 launch consensus_auction run.launch.py experiment:=a4_own_mission/mission.yaml bag_name:=my_a4 use_sim:=true
ros2 run consensus_auction plot_mission --bag_name my_a4
```

### Compare two runs

`plot_compare` puts two runs of the same assignment next to each other, for example the simulation and the real robots:

```bash
ros2 run consensus_auction plot_compare --first my_a4 --second a4_real
```

The pictures are in `results/compare_my_a4_a4_real/plots`.

### Real herovers (Assignments 1, 2 and 4)

**Not tested yet.** The lab sheet asks for one topology (A1), one formation with the real Crazyflie (A2) and our own mission (A4).

1. Read the list "Before we start" in [Real herovers (lab session)](#real-herovers-lab-session) of Lab 3. Don't start `sim.launch.py`.
2. In the container, start the real-robot stack with the empty map, as in steps 2 and 3 there:
   ```bash
   cd ~/ros2_ws/src/herover/startup
   bash start.sh empty_4x4 teleop:=false
   ```
3. Put the robots at the start positions of the experiment file.
4. Start the run **without** `use_sim:=true`:
   ```bash
   ros2 launch consensus_auction run.launch.py experiment:=a4_own_mission/mission.yaml bag_name:=a4_real
   ```

For the real Crazyflie, ask the assistants how to start it together with the herovers: both stacks start the motion capture, but only one may run. More is in [GUIDE_A2.md](src/consensus_auction/GUIDE_A2.md#the-real-robots) and, for the mission, in [GUIDE_A4.md](src/consensus_auction/GUIDE_A4.md#6-on-the-real-robots).

### Labs 4 and 5 settings and notes

| What to change | File in `src/consensus_auction/config` |
|---|---|
| Topology, formation, tasks, start positions, map | the experiment files in `a1_rendezvous`, `a2_formation`, `a3_given_mission` and `a4_own_mission` |
| Speeds, gains, separation, auction rules, for all experiments | `common.yaml` |
| Path of the Crazyflie | `leader/square_path.yaml` |

- An experiment file can also change a value of `common.yaml`, only for this experiment.
- Everything can be tried by changing only these files. Afterwards, run `./start_container.sh upload`.
- `CHANGED` comments show what was changed when code was copied from an older lab or assignment. What Assignment 4 changed is marked with `CHANGED A4`, and is blue in VS Code instead of orange (with Todo Tree, see [Lab 3 settings and notes](#lab-3-settings-and-notes)).

## Report

The Lab 1 and Lab 2 report is in the `report` folder. How to make its figures and numbers again, and how to build it, is in [report/README.md](report/README.md).
