"""Figure 2 of the report: nodes, topics and parameter files.

This is the version for the final implementation, where the goal is a fixed point from
flocking_params.yaml (goal_x, goal_y) and RViz is not used. The diagram is drawn with Graphviz.

Run:  python3 architecture_figure.py      (needs Graphviz: sudo apt install graphviz)
It writes architecture.dot and architecture.png next to this file.
"""
import os
import subprocess

DOT = r'''
digraph G {
  rankdir=LR; splines=true; nodesep=0.5; ranksep=0.45;
  node [shape=box, style="rounded,filled", fillcolor="#f6f8fa", color="#8c959f", fontname="DejaVu Sans", fontsize=12];
  edge [color="#57606a", fontname="DejaVu Sans", fontsize=10, fontcolor="#24292f"];

  lp   [label="launch_params.yaml\n(map, robots, start circle)", shape=note, fillcolor="#fff8e6"];
  fp   [label="flocking_params.yaml\n(weights, limits, avoidance,\ngoal_x, goal_y)", shape=note, fillcolor="#fff8e6"];
  ms   [label="map_server\n(nav2)"];
  st   [label="Stage simulator\n(stage_ros2)\n10 Sphero robots"];
  fn   [label="flocking_node\n(reynolds_flocking)\nReynolds rules, obstacle avoidance,\nWavefront navigation to the goal, 20 Hz", fillcolor="#e7f0fb", color="#2f6fb5", penwidth=1.6];
  img  [label="attraction_field.png\n(picture of the Wavefront map)", shape=note, fillcolor="#eef7ee"];
  rec  [label="ros2 bag record\n(record_bag.launch.py)"];
  plot [label="plot_flocking\n(offline plots)"];

  lp -> ms [label="map file", style=dashed];
  lp -> st [label="world file", style=dashed];
  lp -> fn [label="num_robots", style=dashed];
  fp -> fn [style=dashed];
  fp -> plot [label="goal", style=dashed];
  ms -> fn [label="/map"];
  st -> fn [label="/robot_i/odom"];
  fn -> st [label="/robot_i/cmd_vel"];
  fn -> img [label="saved once", style=dashed];
  fn -> rec [label="/robot_i/cmd_vel\n/robot_i/flocking/*"];
  st -> rec [label="/robot_i/odom"];
  rec -> plot [label="bag", style=dashed];
}
'''

here = os.path.dirname(os.path.abspath(__file__))
dot_path = os.path.join(here, 'architecture.dot')
png_path = os.path.join(here, 'architecture.png')
with open(dot_path, 'w') as dot_file:
    dot_file.write(DOT)
subprocess.run(['dot', '-Tpng', '-Gdpi=200', dot_path, '-o', png_path], check=True)
print('saved', png_path)
