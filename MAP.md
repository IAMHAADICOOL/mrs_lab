# Maps: where they are defined and how to make a new one

This file collects everything about maps for Labs 3, 4 and 5. The lab sheets say very little about it. The real
instructions are in the README files of the course packages `hero_mrs` and `hero_sim`.

- [1. What the lab sheets say](#1-what-the-lab-sheets-say)
- [2. Three ways to define the world](#2-three-ways-to-define-the-world)
- [3. Where the maps are defined](#3-where-the-maps-are-defined)
- [4. Make a new image map](#4-make-a-new-image-map)
- [5. Use pillars instead of a map](#5-use-pillars-instead-of-a-map)
- [6. Maps in the Lab 4 and 5 package](#6-maps-in-the-lab-4-and-5-package)
- [7. Maps on the real robots](#7-maps-on-the-real-robots)
- [8. Common problems](#8-common-problems)
- [9. Where this information comes from](#9-where-this-information-comes-from)

## 1. What the lab sheets say

**Lab 3:**

- The robots and the map are set in a config file. Change the config of the example, or make a new one.
- The maps to use are given in `hero_sim/maps`.
- For an own scenario, the sheet links to the instructions of the course (section 9).
- The assessment uses only the given maps: Empty and Simple Maze.

**Labs 4 and 5** (this sheet does not explain how to make a new map):

- `hero_sim/config/mrs_leader_example.yaml` is an example with herovers and one Crazyflie on the map `empty_4x4`.
  Copy it and change it for own tests.
- **Tip 11:** the given mission does not fit on `empty_4x4`. Set `map: null` under `sim:` in the scenario file.
  This removes the map and its walls.
- **Tip 11:** the own mission should fit inside the area of 4 x 4 m, so that the real robots can do it.

## 2. Three ways to define the world

A **scenario** is one `.yaml` file. It says which robots there are, where they start, and what is in the world.
The world comes from one of these three places:

| Type | In the scenario file | Good to know |
|---|---|---|
| Image | `sim: {map: simple_maze_4x4}` | the format used in this course. Also published on the topic `/map` |
| Octomap (3D, a `.bt` file) | `sim: {map: icuas26_1}` | not published on `/map`. `icuas26_1` is the default if no map is written |
| Pillars | a list `obstacles:` | not published on `/map` |

- `map` and `obstacles` cannot be used together. That gives an error.
- For an empty floor, write `map: null` and no `obstacles`.

## 3. Where the maps are defined

The maps are inside the container. Each image map is a folder with two files:

```
~/ros2_ws/src/hero_sim/maps/simple_maze_4x4/
    simple_maze_4x4.bmp      the picture
    simple_maze_4x4.yaml     its description
```

The given image maps:

| Map | What is in it |
|---|---|
| `empty_4x4` | only walls around the edge |
| `simple_maze_4x4` | two walls that split the floor |
| `hard_maze_4x4` | a maze, open at the top and at the bottom |
| `random_4x4` | boxes and posts in different places |
| `test_4x4` | boxes, discs, triangles and posts |

All of them are 4 x 4 m.

## 4. Make a new image map

### Step 1: draw the picture

The picture shows the floor from above. **Black is a wall, white is free.**

- The file can be a `.bmp`, `.png` or `.pgm`.
- The given maps have 200 x 200 pixels. One pixel is 0.02 m, so the map is 200 · 0.02 = 4 m wide.
- Everything outside the picture is open floor. Draw the outer walls too.
- A herover has a radius of 0.17 m. A gap between two walls must be wider than 0.34 m (17 pixels).

### Step 2: write the description

Make a `.yaml` file next to the picture:

```yaml
image: my_map.bmp
resolution: 0.02            # metres per pixel
origin: [-2.0, -2.0, 0.0]   # x, y of the bottom-left corner. The third number must be 0
occupied_thresh: 0.8        # a pixel darker than this is a wall (0 = white, 1 = black)
free_thresh: 0.2
negate: 0                   # 1 = the light pixels are the walls
```

With this origin, the point (0, 0) is in the middle of a map of 4 x 4 m. For another size, use minus half of the
width and minus half of the height.

Maps saved with nav2's `map_saver` or with `slam_toolbox` have the same format, so they work too.

### Step 3: put the map in a folder

There are two possibilities:

| Place | Rule | In the scenario file |
|---|---|---|
| in `hero_sim/maps/my_map/` | the folder and the `.yaml` file need the same name. Run `colcon build` again | `map: my_map` |
| in any other folder | no build is needed for the map | the full path, `map: /full/path/to/my_map.yaml` |

`hero_sim` is only in the container, so a map there is not saved on the laptop. The second way, with a folder in
an own package, is better.

### Step 4: use the map in a scenario file

```yaml
sim:
  map: /full/path/to/my_map.yaml
  wall_height: 0.1    # only for the drawing. The default is 2 m
  collision: true     # the simulated robots stop at walls
```

Check the start positions of the robots too. They must not be in a wall.

### Step 5: start the simulator

This is the way of Lab 3. For Labs 4 and 5, see [section 6](#6-maps-in-the-lab-4-and-5-package).

```bash
cd ~/ros2_ws/src/hero_sim/startup
bash start.sh ~/path/to/my_scenario.yaml
```

## 5. Use pillars instead of a map

Write a list in the scenario file, and no `map`:

```yaml
obstacles:
  - {x: 2.0, y: 1.0, radius: 0.3}
  - {x: 3.0, y: -1.0, radius: 0.2, height: 0.5}   # the default height is 2 m
```

All values are in metres. The simulator makes an octomap from the pillars and saves it as
`/tmp/hero_sim/<scenario>_obstacles.bt`. To keep it, copy this file and use its path as `map` in another scenario.

## 6. Maps in the Lab 4 and 5 package

The launch file of `consensus_auction` writes the scenario file itself. So the map is set in the **experiment file**,
for example in [a4_own_mission/mission.yaml](src/consensus_auction/config/a4_own_mission/mission.yaml):

```yaml
simulation:
  map: empty_4x4      # a name, a full path, or null for no map
```

**To use a new map:**

1. Make the folder `src/consensus_auction/maps/my_map/` on the laptop. Put the picture and the `.yaml` file in it.
2. Write the path **in the container** in the experiment file:

   ```yaml
   simulation:
     map: /root/ros2_ws/src/consensus_auction/maps/my_map/my_map.yaml
   ```

3. Upload with `./start_container.sh upload`, in `src/consensus_auction` on the laptop.
4. Start the simulator again.

**Good to know:**

- Pillars (`obstacles:`) are not supported in the experiment files.
- **The robots do not plan a way around walls in Labs 4 and 5.** They only keep away from each other. If a wall is in
  the way, the simulated robot stops there. Lab 3 is different: there the robots avoid obstacles.

## 7. Maps on the real robots

The map is set in `herover/config/robots.yaml`:

```yaml
map:
  name: simple_maze_4x4   # a map of hero_sim, or a path to a .yaml file, relative to robots.yaml
  wall_height: 0.1
```

It can also be given at the start, only for this run:

```bash
cd ~/ros2_ws/src/herover/startup
bash start.sh path/to/my_map.yaml
```

- Only image maps work here, no octomaps and no pillars.
- **The walls are only drawn. A real robot does not stop at them by itself.**

## 8. Common problems

| Problem | Reason and solution |
|---|---|
| `hero_sim map not found` | the name is wrong, or `colcon build` is missing after a new map was added to `hero_sim/maps` |
| `sim.map must be an octomap .bt or a map .yaml` | the path leads to the picture. Write the path of the `.yaml` file |
| `sim.map and obstacles: are both set` | only one of them is allowed. Remove the other |
| `a rotated map ... is not supported` | the third number of `origin` must be 0 |
| a robot does not move | it may touch a wall. Send it away from the wall, or change its start position |
| an own node does not receive `/map` | the map is sent only once. Subscribe with the durability `TRANSIENT_LOCAL` |

The subscription for the last problem:

```python
from nav_msgs.msg import OccupancyGrid
from rclpy.qos import QoSProfile, DurabilityPolicy

map_qos = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
self.create_subscription(OccupancyGrid, '/map', self.map_callback, map_qos)
```

On `/map`, a wall has the value 100, free floor 0, and unknown -1.

## 9. Where this information comes from

| Source | Part |
|---|---|
| Lab 3 sheet | "Software" and "Assignment" |
| Lab 4 and 5 sheet | the page about the environment, and tip 11 |
| README of `hero_mrs` (`src/mrs_docker_hero` on the laptop) | "Your own scenario: robots and map" |
| README of `hero_sim` (`~/ros2_ws/src/hero_sim` in the container) | "Scenarios", "Maps", "Obstacles", "Troubleshooting" |
| `hero_sim/config/example.yaml` | explains every option of a scenario |
| `herover/docs/reference.md` | "Start script", for the real robots |
