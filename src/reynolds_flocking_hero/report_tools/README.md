# Report tools

Scripts that make the report figures and numbers. They are not part of the ROS package and are not built by colcon.
Run them from any folder after `source /opt/ros/jazzy/setup.bash` (they need `rosbag2_py`).

| Script | What it makes | How to run |
|---|---|---|
| `report_figs.py` | The diagrams for report sections 1 and 2 (maps, node and topic diagram, steer tube, avoidance strength, arrival rule, straight versus path field). Output: `flocking_logs/plots/report/section1` and `section2`. Needs Graphviz (`dot`) for the node diagram. | `python3 report_figs.py` |
| `ffanalyze.py` | Numbers for one or more bags: time to the goal, end distance, contacts with walls and robots, closest wall distance, how long the swarm is one group. | `python3 ffanalyze.py <bag_name> [<bag_name> ...]` (bags are in `flocking_logs/bags`) |
| `ffplots.py` | The force-field comparison figures for the 6 maps (`force_field_no_goal.png`, `force_field_with_goal.png`, `centroid_distance.png`). Needs the bags `ff_<map>_free` and `ff_<map>_goal`. | `python3 ffplots.py` |

The plots of one run (trajectories, centroid distance and velocity, velocities, accelerations) come from `plot_flocking`:
`ros2 run reynolds_flocking plot_flocking --bag_name <bag_name> --plot_folder <folder>`
