# MRS Labs 1–3: Reynolds Flocking

Ten simulated robots move together as one flock and avoid walls, using Reynolds' rules: separation, alignment and cohesion.

Labs 1 and 2 use the Stage simulator. The robot control code is in `src/reynolds_flocking`.

Lab 3 runs the same code on the herover robots: first in the hero_sim simulator, then on the real robots. Both run inside a Docker container. The Lab 3 version of the code is in `src/reynolds_flocking_hero`, and the Docker setup is in `src/mrs_docker_hero`. See [Lab 3: herovers in hero_sim (Docker)](#lab-3-herovers-in-hero_sim-docker).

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

### Lab 3 settings and notes

| What to change | File |
|---|---|
| Robots, start positions, map | `src/reynolds_flocking_hero/config/hero_simple_maze_4x4.yaml` and `hero_empty_4x4.yaml` (hero_sim scenarios) |
| Flocking strengths, speeds, obstacle avoidance, goal | `src/reynolds_flocking_hero/config/flocking_params.yaml` |

- The Lab 3 values are for robots that may drive at most 0.1 m/s: `max_speed` 0.1, `min_speed` 0.0, separation 0.025, alignment 0.4, cohesion 0.1, `goal_mode: 'path'`, `obstacle_mode: 'steer'`. The Lab 2 values are written next to them in the comments.
- Every change made for Lab 3 is marked with a `CHANGED` comment that says what was changed and why. In VS Code they are highlighted in orange, including the comment lines that continue them, and listed in the TODOs panel on the left. To see this:
  1. Install the extension **Todo Tree** (`gruntfuggly.todo-tree`): `code --install-extension gruntfuggly.todo-tree`
  2. Open the workspace folder (`mrs_ws`) in VS Code. The settings are in `.vscode/settings.json`.
  3. Check the path in `todo-tree.ripgrep.ripgrep` in that file. Todo Tree 0.0.226 does not find the search tool (ripgrep) of newer VS Code versions by itself. Without this path it shows "Nothing found" and highlights nothing. If your VS Code keeps ripgrep somewhere else, find it with `find /usr/share/code -name rg -type f` and put that path there.
  4. Reload the window: `Ctrl+Shift+P`, then **Developer: Reload Window**. Todo Tree only looks for ripgrep when it starts.
- No build is needed after editing Python or yaml files, because the workspace is built with `--symlink-install`. After adding new files, build again in the container: `cd ~/ros2_ws && colcon build --symlink-install --packages-select reynolds_flocking_hero`.
- Files created in the container (bags, plots) belong to root. If you can't edit or delete them on the laptop, run `sudo chown -R $USER src/reynolds_flocking_hero` there.
- RViz may print `GL_INVALID_VALUE` errors in the terminal. They are harmless.

## Report

The Lab 1 and Lab 2 report is in the `report` folder. How to make its figures and numbers again, and how to build it, is in [report/README.md](report/README.md).
