# Figures for the report, sections 1 and 2. Everything is computed from the real code and maps.
# Output: flocking_logs/plots/report/section1 and section2
import math
import os
import subprocess
import sys
from types import SimpleNamespace

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import yaml
from matplotlib.patches import Circle, Polygon
from PIL import Image

WS = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
sys.path.insert(0, WS + '/src/reynolds_flocking')
from reynolds_flocking import navigation as nav            # noqa: E402
from reynolds_flocking import obstacle_avoidance as oa      # noqa: E402

MAPS = WS + '/src/sphero_simulation/sphero_stage/config/maps/'
OUT = WS + '/flocking_logs/plots/report/'
INK, MUTED, GRID, WALL = '#1f2328', '#656d76', '#d0d7de', '#3b4048'
BLUE, BLUE_DARK, TEAL, AMBER, RED, GREEN = '#2f6fb5', '#0b3d75', '#1a8a7a', '#d97706', '#c2410c', '#15803d'
plt.rcParams.update({'font.size': 9, 'axes.edgecolor': '#8c959f', 'axes.labelcolor': INK, 'xtick.color': MUTED,
                     'ytick.color': MUTED, 'axes.titlesize': 10, 'axes.titlecolor': INK, 'savefig.dpi': 200,
                     'savefig.bbox': 'tight', 'font.family': 'DejaVu Sans'})

# start circle and goal of each Lab 2 map (as in launch_params.yaml and PARAMETER_TUNING.md)
LAB2 = {'empty_10x10': ((0, 0), 1.0, (3.5, 3.5)), 'test_10x10': ((0, 0), 0.6, (3.5, -3.5)),
        'simple_maze_10x10': ((-2.5, -1.2), 0.6, (-2.5, -3.8)), 'hard_maze_10x10': ((-1.5, 0), 0.6, (3.5, -3.5))}


def load_map(name):
    info = yaml.safe_load(open(MAPS + name + '/' + name + '.yaml'))
    img = np.array(Image.open(MAPS + name + '/' + name + '.bmp').convert('L')) < 128   # row 0 = top
    return img, info['resolution'], info['origin'][0], info['origin'][1]


def draw_map(ax, name, frame=True):
    img, res, ox, oy = load_map(name)
    h, w = img.shape
    ax.imshow(np.where(img, 0.0, 1.0), cmap='gray', vmin=-0.3, vmax=1.0, origin='upper',
              extent=(ox, ox + w * res, oy, oy + h * res), interpolation='nearest')
    if frame:   # the map border (outside the map counts as wall for the controller)
        ax.add_patch(plt.Rectangle((ox, oy), w * res, h * res, fill=False, ec=WALL, lw=1.2))
    ax.set_xlim(ox - 0.15, ox + w * res + 0.15)
    ax.set_ylim(oy - 0.15, oy + h * res + 0.15)
    ax.set_aspect('equal')
    ax.set_xlabel('x [m]')
    ax.set_ylabel('y [m]')


def start_points(centre, radius, n=10):
    return [(centre[0] + radius * math.cos(k / n * 2 * math.pi), centre[1] + radius * math.sin(k / n * 2 * math.pi))
            for k in range(n)]


def fake_grid(name):
    """The map as the node sees it (OccupancyGrid: row 0 = bottom)."""
    img, res, ox, oy = load_map(name)
    grid = np.flipud(np.where(img, 100, 0))
    m = SimpleNamespace(width=img.shape[1], height=img.shape[0], resolution=res, origin_x=ox, origin_y=oy,
                        cells=[int(v) for v in grid.flatten()])
    return m


# ---------------------------------------------------------------- section 1: maps
def maps_figure():
    names = [('empty_10x10', 'empty_10x10 (Lab 1, Lab 2)'), ('empty_3x3', 'empty_3x3 (Lab 1)'),
             ('test_10x10', 'test_10x10 (Lab 2)'), ('simple_maze_10x10', 'simple_maze_10x10 (Lab 2)'),
             ('hard_maze_10x10', 'hard_maze_10x10 (Lab 1, Lab 2)')]
    fig, axes = plt.subplots(2, 3, figsize=(11.5, 7.4))
    for ax, (name, title) in zip(axes.flat, names):
        draw_map(ax, name)
        if name in LAB2:
            centre, radius, goal = LAB2[name]
            pts = np.array(start_points(centre, radius))
            ax.scatter(pts[:, 0], pts[:, 1], s=26, facecolors='white', edgecolors=BLUE, linewidths=1.4, zorder=5)
            ax.scatter([goal[0]], [goal[1]], marker='*', s=260, color=AMBER, edgecolors='white', linewidths=0.8, zorder=6)
        else:
            pts = np.array(start_points((0, 0), 1.0))
            ax.scatter(pts[:, 0], pts[:, 1], s=26, facecolors='white', edgecolors=BLUE, linewidths=1.4, zorder=5)
        ax.set_title(title, loc='left', fontsize=12)
        ax.tick_params(labelsize=10)
        ax.xaxis.label.set_size(10.5)
        ax.yaxis.label.set_size(10.5)
    key = axes.flat[5]
    key.axis('off')
    key.scatter([], [], s=40, facecolors='white', edgecolors=BLUE, linewidths=1.4, label='start position of a robot')
    key.scatter([], [], marker='*', s=200, color=AMBER, edgecolors='white', label='goal (Lab 2)')
    key.add_patch(plt.Rectangle((0, 0), 0, 0, fc=WALL, label='wall or obstacle'))
    key.legend(loc='center left', frameon=False, fontsize=12)
    fig.tight_layout()
    fig.savefig(OUT + 'section1/maps.png')
    plt.close(fig)


# ---------------------------------------------------------------- section 1: architecture
DOT = r'''
digraph G {
  rankdir=LR; splines=true; nodesep=0.35; ranksep=0.7;
  node [shape=box, style="rounded,filled", fillcolor="#f6f8fa", color="#8c959f", fontname="DejaVu Sans", fontsize=11];
  edge [color="#57606a", fontname="DejaVu Sans", fontsize=9, fontcolor="#24292f"];

  lp   [label="launch_params.yaml\n(map, robots, start circle)", shape=note, fillcolor="#fff8e6"];
  fp   [label="flocking_params.yaml\n(weights, limits, avoidance, goal)", shape=note, fillcolor="#fff8e6"];
  ms   [label="map_server\n(nav2)"];
  st   [label="Stage simulator\n(stage_ros2)\n10 Sphero robots"];
  fn   [label="flocking_node\n(reynolds_flocking)\nReynolds rules, obstacle avoidance,\nnavigation to a goal, 20 Hz", fillcolor="#e7f0fb", color="#2f6fb5", penwidth=1.6];
  pp   [label="path_publisher"];
  rv   [label="RViz"];
  rec  [label="ros2 bag record\n(record_bag.launch.py)"];
  plot [label="plot_flocking\n(offline plots)"];

  lp -> st [label="world file", style=dashed];
  lp -> fn [label="num_robots", style=dashed];
  fp -> fn [style=dashed];
  ms -> fn [label="/map"];
  ms -> rv [label="/map"];
  st -> fn [label="/robot_i/odom"];
  st -> pp [label="/robot_i/odom"];
  fn -> st [label="/robot_i/cmd_vel"];
  rv -> fn [label="/goal_pose\n(2D Goal Pose)"];
  fn -> rv [label="/flocking/path_field\n/flocking/route\n/flocking/goal_markers"];
  pp -> rv [label="/robot_i/path"];
  fn -> rec [label="/robot_i/cmd_vel\n/robot_i/flocking/*"];
  st -> rec [label="/robot_i/odom"];
  rec -> plot [label="bag", style=dashed];
}
'''


def architecture_figure():
    path = OUT + 'section1/architecture.dot'
    open(path, 'w').write(DOT)
    subprocess.run(['dot', '-Tpng', '-Gdpi=200', path, '-o', OUT + 'section1/architecture.png'], check=True)


# ---------------------------------------------------------------- section 2: steer to avoid
def steer_figure():
    res, ox, oy, size = 0.05, -0.6, -1.2, 2.4
    n = int(size / res)
    occ = np.zeros((n, n), int)                               # row 0 = bottom

    def wall(x0, x1, y0, y1):
        for r in range(n):
            for c in range(n):
                x, y = ox + (c + 0.5) * res, oy + (r + 0.5) * res
                if x0 <= x <= x1 and y0 <= y <= y1:
                    occ[r, c] = 100
    wall(0.70, 0.80, -0.70, 0.25)                             # a wall in front of the robot
    msg = SimpleNamespace(info=SimpleNamespace(resolution=res, width=n, height=n,
                                               origin=SimpleNamespace(position=SimpleNamespace(x=ox, y=oy))),
                          data=[int(v) for v in occ.flatten()])
    m = oa.ObstacleMap(msg)
    look, clear, touch = 1.2, 0.15, 0.3
    robot = SimpleNamespace(x=0.0, y=0.0, heading=0.0)
    ax_acc, ay_acc = oa.steer_to_avoid(m, robot, look, clear, 1.0)

    # the order the code tries the directions: 0, +20, -20, +40, -40, ...
    tried = [(0.0, m.free_distance(0, 0, 0.0, look, clear))]
    done = tried[0][1] >= look
    t = 20
    while not done and t <= 180:
        for ang in (math.radians(t), -math.radians(t)):
            free = m.free_distance(0, 0, ang, look, clear)
            tried.append((ang, free))
            if free >= look:
                done = True
                break
        t += 20

    fig, ax = plt.subplots(figsize=(6.6, 5.4))
    ax.imshow(np.where(np.flipud(occ) > 50, 0.0, 1.0), cmap='gray', vmin=-0.3, vmax=1.0, origin='upper',
              extent=(ox, ox + size, oy, oy + size), interpolation='nearest')
    for i, (ang, free) in enumerate(tried):
        chosen = (i == len(tried) - 1) and free >= look
        col = GREEN if chosen else (RED if free < look else MUTED)
        d = np.linspace(0, free, 50)
        half = np.minimum(d * 1.0, clear)
        ux, uy = math.cos(ang), math.sin(ang)
        sx, sy = -uy, ux
        left = np.c_[d * ux + half * sx, d * uy + half * sy]
        right = np.c_[d * ux - half * sx, d * uy - half * sy]
        if chosen:
            ax.add_patch(Polygon(np.r_[left, right[::-1]], closed=True, fc=col, ec=col, alpha=0.25, lw=0.8))
        else:
            ax.add_patch(Polygon(np.r_[left, right[::-1]], closed=True, fc='none', ec=col, alpha=0.7, lw=0.9, ls='--'))
        ax.plot(d * ux, d * uy, color=col, lw=1.0)
        lab = 'heading (0°)' if ang == 0 else f'{math.degrees(ang):+.0f}°'
        if free < look:
            ax.plot(free * ux, free * uy, marker='x', color=RED, ms=7, mew=2)
            ax.text(free * ux - 0.42, free * uy + (0.05 if ang >= 0 else -0.09), lab, color=col, fontsize=8)
        else:
            ax.text((free + 0.05) * ux, (free + 0.05) * uy, lab, color=col, fontsize=8)
    ax.add_patch(Circle((0, 0), touch, fill=False, ls='--', ec=MUTED, lw=1.0))
    ax.text(-0.28, -0.36, f'touch sensor\n{touch} m', color=MUTED, fontsize=8, ha='center')
    ax.add_patch(Circle((0, 0), 0.0375, fc=BLUE, ec=BLUE_DARK, zorder=6))
    acc_len = math.hypot(ax_acc, ax_acc * 0 + ay_acc)
    ax.annotate('', xy=(0.45 * ax_acc / acc_len * 0.9, 0.45 * ay_acc / acc_len * 0.9), xytext=(0, 0),
                arrowprops=dict(arrowstyle='-|>', color=BLUE_DARK, lw=2.0), zorder=7)
    ax.text(0.02, 0.5, f'steering acceleration\n{acc_len:.2f} m/s²', color=BLUE_DARK, fontsize=8)
    ax.set_xlim(-0.6, 1.6)
    ax.set_ylim(-1.0, 1.15)
    ax.set_aspect('equal')
    ax.set_xlabel('x [m]')
    ax.set_ylabel('y [m]')
    ax.set_title('Steer to avoid: look-ahead tube (look_ahead 1.2 m, clearance 0.15 m)', loc='left')
    ax.text(-0.58, -0.98, 'Red: tube hits the wall (x). Green: first free direction, the robot steers towards it.\n'
            'Directions are tried in this order: 0°, +20°, -20°, +40°, -40°, ... Computed with steer_to_avoid().',
            color=MUTED, fontsize=7.5)
    fig.savefig(OUT + 'section2/steer_to_avoid.png')
    plt.close(fig)
    return tried, (ax_acc, ay_acc)


# ---------------------------------------------------------------- section 2: steer tube and touch sensor
def steer_touch_figure():
    """Two panels with the real functions: (a) the look-ahead tube, (b) a wall at the side that the tube cannot see."""
    res, ox, oy, size = 0.05, -0.8, -1.2, 2.4
    n = int(size / res)
    look, clear, touch, wo = 1.2, 0.15, 0.3, 1.0
    LAB = dict(fontsize=9.5, zorder=9)
    BOX = dict(fc='white', ec='none', alpha=0.85, pad=1.5)

    def build(rects):
        occ = np.zeros((n, n), int)
        for r in range(n):
            for c in range(n):
                x, y = ox + (c + 0.5) * res, oy + (r + 0.5) * res
                if any(x0 <= x <= x1 and y0 <= y <= y1 for x0, x1, y0, y1 in rects):
                    occ[r, c] = 100
        msg = SimpleNamespace(info=SimpleNamespace(resolution=res, width=n, height=n,
                                                   origin=SimpleNamespace(position=SimpleNamespace(x=ox, y=oy))),
                              data=[int(v) for v in occ.flatten()])
        return oa.ObstacleMap(msg)

    def tube(ax, ang, length, color, filled, lw=1.2, ls='-'):
        d = np.linspace(0, length, 60)
        half = np.minimum(d, clear)
        ux, uy = math.cos(ang), math.sin(ang)
        sx, sy = -uy, ux
        left = np.c_[d * ux + half * sx, d * uy + half * sy]
        right = np.c_[d * ux - half * sx, d * uy - half * sy]
        ax.add_patch(Polygon(np.r_[left, right[::-1]], closed=True, fc=color if filled else 'none', ec=color,
                             alpha=0.22 if filled else 0.9, lw=lw, ls=ls))

    def frame(ax, rects, xlim, ylim, heading_y=0.045, heading_va='bottom'):
        for x0, x1, y0, y1 in rects:
            ax.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, fc=WALL, ec=WALL, zorder=2))
        ax.set_xlim(*xlim)
        ax.set_ylim(*ylim)
        ax.set_aspect('equal')
        ax.set_xlabel('x [m]')
        ax.set_ylabel('y [m]')
        ax.add_patch(Circle((0, 0), 0.0375, fc=BLUE, ec=BLUE_DARK, zorder=6))
        ax.annotate('', xy=(0.22, 0), xytext=(0.0375, 0), arrowprops=dict(arrowstyle='-|>', color=INK, lw=1.6), zorder=7)
        ax.text(0.10, heading_y, 'heading', color=INK, ha='left', va=heading_va, bbox=BOX, **LAB)

    def dim(ax, p, q, text, color=MUTED, off=(0, 0), ha='center'):
        ax.annotate('', xy=q, xytext=p, arrowprops=dict(arrowstyle='<->', color=color, lw=1.1), zorder=8)
        if text:
            ax.text((p[0] + q[0]) / 2 + off[0], (p[1] + q[1]) / 2 + off[1], text, color=color, ha=ha, va='center', bbox=BOX, **LAB)

    robot = SimpleNamespace(x=0.0, y=0.0, heading=0.0)
    fig, (a, b) = plt.subplots(1, 2, figsize=(10.4, 5.3))

    # ---- (a) the tube: wall in front
    wall_a = [(0.70, 0.80, -0.55, 0.25)]
    m = build(wall_a)
    sa = oa.steer_to_avoid(m, robot, look, clear, wo)
    ta = oa.touch_sensor(m, robot, touch, wo)
    frame(a, wall_a, (-0.45, 1.65), (-1.08, 1.1))
    d_ahead = m.free_distance(0, 0, 0.0, look, clear)
    tube(a, 0.0, look, MUTED, False, lw=1.0, ls=':')                  # the whole tube, as long as look_ahead
    tube(a, 0.0, d_ahead, RED, True)                                  # the part up to the wall
    for ang in (math.radians(20), -math.radians(20)):
        tube(a, ang, m.free_distance(0, 0, ang, look, clear), RED, False, lw=0.8, ls='--')
    tube(a, math.radians(40), look, GREEN, True)
    a.plot([d_ahead], [0], marker='x', color=RED, ms=9, mew=2.2, zorder=8)
    a.add_patch(Circle((0, 0), touch, fill=False, ls='--', ec=TEAL, lw=1.1))
    L2 = math.hypot(*sa)
    a.annotate('', xy=(0.55 * sa[0] / L2, 0.55 * sa[1] / L2), xytext=(0, 0), arrowprops=dict(arrowstyle='-|>', color=BLUE_DARK, lw=2.4), zorder=8)
    a.text(-0.42, 0.80, 'a_steer\n%.2f m/s²' % L2, color=BLUE_DARK, fontsize=10.5, fontweight='bold', zorder=9)
    dim(a, (0, -0.68), (look, -0.68), 'look_ahead  L = 1.2 m  (length of every tube)', off=(0.0, -0.09))
    dim(a, (0, 0.50), (d_ahead, 0.50), 'd_ahead = %.1f m' % d_ahead, color=RED, off=(-0.05, 0.09))
    a.plot([d_ahead, d_ahead], [0.03, 0.50], color=RED, lw=0.8, ls=':', zorder=3)
    dim(a, (0.50, -0.15), (0.50, 0.15), '')
    a.text(0.50, -0.20, 'clearance\n0.15 m', color=INK, ha='center', va='top', bbox=BOX, **LAB)
    a.text(1.64, 0.97, '+40°: first tube that is free,\nthe robot steers towards it', color=GREEN, ha='right', va='top', **LAB)
    a.text(1.64, 0.40, '0°, ±20°: the tube\nhits the wall (x)', color=RED, ha='right', va='bottom', **LAB)
    a.text(-0.42, -0.90, 'dashed circle: touch_distance 0.3 m, no wall inside, a_touch = 0', color=TEAL, ha='left', va='top', fontsize=9, zorder=9)
    a.set_title('(a) Tube: a wall in front', loc='left', fontsize=11.5)

    # ---- (b) a wall at the side
    wall_b = [(-0.75, 1.55, 0.22, 0.32)]
    m2 = build(wall_b)
    sb = oa.steer_to_avoid(m2, robot, look, clear, wo)
    found, wx, wy, dist = m2.nearest_wall_point(0.0, 0.0, touch)
    tb = oa.touch_sensor(m2, robot, touch, wo)
    frame(b, wall_b, (-0.45, 1.65), (-1.08, 1.1), heading_y=-0.04, heading_va='top')
    tube(b, 0.0, look, GREEN, True)
    b.add_patch(Circle((0, 0), touch, fill=False, ls='--', ec=TEAL, lw=1.3))
    b.plot([wx], [wy], marker='o', color=RED, ms=7, zorder=8)
    b.plot([0, wx], [0, wy], color=RED, lw=1.2, zorder=7)
    b.text(wx + 0.05, wy / 2 + 0.03, 'd = %.2f m' % dist, color=RED, ha='left', va='center', bbox=BOX, **LAB)
    tl = math.hypot(*tb)
    b.annotate('', xy=(tb[0] / tl * 0.52, tb[1] / tl * 0.52), xytext=(0, 0), arrowprops=dict(arrowstyle='-|>', color=AMBER, lw=2.6), zorder=8)
    b.text(0.10, -0.40, 'a_touch\n%.2f m/s²' % tl, color=AMBER, fontsize=10.5, fontweight='bold', ha='left', zorder=9)
    dim(b, (0.62, -0.15), (0.62, 0.15), '')
    b.text(0.66, -0.19, 'tube half-width 0.15 m', color=INK, ha='left', va='top', **LAB)
    b.text(1.64, 0.97, 'the tube is free: the wall is outside it\n(0.22 m > 0.15 m), so a_steer = %.2f' % math.hypot(*sb),
           color=GREEN, ha='right', va='top', **LAB)
    b.text(-0.42, -0.74, 'dashed circle: touch_distance 0.3 m\nthe nearest wall point (red dot) is inside it:\n'
           'a_touch = c_o (1 - d / d_touch), pointing away', color=AMBER, ha='left', va='top', fontsize=9, zorder=9)
    b.set_title('(b) Touch sensor: a wall at the side', loc='left', fontsize=11.5)
    for ax in (a, b):
        for s in ('top', 'right'):
            ax.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT + 'section2/steer_and_touch.png')
    plt.close(fig)
    return sa, ta, sb, tb, dist


# ---------------------------------------------------------------- section 2: strength curves
def strength_figure():
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10.5, 3.6))
    d = np.linspace(0, 0.8, 400)
    for w, col, ls, lab in ((0.15, BLUE, '-', 'field_width 0.15 (empty, test, simple)'),
                            (0.10, TEAL, '-', 'field_width 0.10 (hard maze)'),
                            (0.25, MUTED, '--', 'field_width 0.25 (first value, not used)')):
        r = d / w
        s = r * np.exp(0.5 * (1 - r * r))
        s[d > 3 * w] = 0.0                                    # the code only looks up to 3 * field_width
        a1.plot(d, s, color=col, ls=ls, lw=1.8, label=lab)
    a1.set_xlabel('distance from the robot to the nearest wall [m]')
    a1.set_ylabel('push away from the wall [m/s²]')
    a1.set_title('Force field (weight_obstacle 1.0)', loc='left')
    a1.legend(frameon=False, fontsize=8)
    a1.grid(color=GRID, lw=0.6)
    a1.set_ylim(0, 1.1)

    L = 1.2
    da = np.linspace(0, L, 300)
    a2.plot(da, (1 - da / L) ** 2, color=BLUE, lw=1.8, label='steering: urgency (1 - d/look_ahead)², look_ahead 1.2')
    dt = np.linspace(0, 0.3, 100)
    a2.plot(dt, 1 - dt / 0.3, color=TEAL, lw=1.8, label='touch sensor: 1 - d/touch_distance, touch_distance 0.3')
    a2.set_xlabel('distance to the wall ahead (steering) or nearest wall (touch) [m]')
    a2.set_ylabel('acceleration [m/s²]')
    a2.set_title('Steer to avoid (weight_obstacle 1.0)', loc='left')
    a2.legend(frameon=False, fontsize=8)
    a2.grid(color=GRID, lw=0.6)
    a2.set_ylim(0, 1.1)
    for a in (a1, a2):
        for s in ('top', 'right'):
            a.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT + 'section2/avoidance_strength.png')
    plt.close(fig)


# ---------------------------------------------------------------- section 2: arrival rule
def arrival_figure():
    max_speed, min_speed, slow, stop = 0.3, 0.15, 1.5, 0.1
    d = np.linspace(0, 3.0, 600)
    v = np.where(d <= stop, 0.0, max_speed * np.minimum(1.0, d / slow))
    floor = np.where(d < slow, 0.0, min_speed)
    fig, ax = plt.subplots(figsize=(6.4, 3.3))
    ax.fill_between(d, floor, max_speed, color=BLUE, alpha=0.08, lw=0, label='allowed speed (min_speed is off inside slow_radius)')
    ax.plot(d, v, color=BLUE, lw=2.0, label='desired speed towards the goal')
    ax.axvline(slow, color=MUTED, ls=':', lw=1)
    ax.axvline(stop, color=MUTED, ls=':', lw=1)
    ax.text(slow + 0.03, 0.02, 'slow_radius 1.5 m', color=MUTED, fontsize=8)
    ax.text(stop + 0.03, 0.27, 'stop_radius 0.1 m', color=MUTED, fontsize=8)
    ax.set_xlabel('distance to the goal [m]')
    ax.set_ylabel('speed [m/s]')
    ax.set_ylim(0, 0.33)
    ax.set_title('Arrival rule: desired speed = max_speed · min(1, d / slow_radius)', loc='left')
    ax.legend(frameon=False, fontsize=8, loc='upper center', bbox_to_anchor=(0.5, -0.2), ncol=2)
    ax.grid(color=GRID, lw=0.6)
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
    fig.savefig(OUT + 'section2/arrival_rule.png')
    plt.close(fig)


# ---------------------------------------------------------------- section 2: straight vs path field
def fields_figure():
    name = 'simple_maze_10x10'
    centre, radius, goal = LAB2[name]
    img, res, ox, oy = load_map(name)
    h, w = img.shape
    m = fake_grid(name)
    field = nav.PathField(m, goal[0], goal[1], 0.2)
    walk = np.array(field.cost, float).reshape(h, w)            # row 0 = bottom
    walk[walk >= nav.NOT_REACHABLE] = np.nan
    xs = ox + (np.arange(w) + 0.5) * res
    ys = oy + (np.arange(h) + 0.5) * res
    X, Y = np.meshgrid(xs, ys)
    straight = np.hypot(X - goal[0], Y - goal[1])
    wall = np.flipud(img)
    straight[wall] = np.nan
    vmax = np.nanmax(walk)
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.0))
    for ax, data, title in ((axes[0], straight, "goal_mode 'straight': straight-line distance"),
                            (axes[1], walk, "goal_mode 'path': walking distance (PathField)")):
        im = ax.imshow(data, origin='lower', extent=(ox, ox + w * res, oy, oy + h * res), cmap='Blues', vmin=0, vmax=vmax,
                       interpolation='nearest')
        ax.imshow(np.where(wall, 1.0, np.nan), origin='lower', extent=(ox, ox + w * res, oy, oy + h * res),
                  cmap='gray_r', vmin=0, vmax=1.3, interpolation='nearest')
        ax.contour(X, Y, data, levels=np.arange(1, vmax, 1.0), colors='white', linewidths=0.6, alpha=0.9)
        pts = np.array(start_points(centre, radius))
        ax.scatter(pts[:, 0], pts[:, 1], s=14, facecolors='white', edgecolors=BLUE_DARK, linewidths=1.0, zorder=5)
        ax.scatter([goal[0]], [goal[1]], marker='*', s=220, color=AMBER, edgecolors='white', linewidths=0.6, zorder=6)
        ax.add_patch(plt.Rectangle((ox, oy), w * res, h * res, fill=False, ec=WALL, lw=1.2))
        ax.set_aspect('equal')
        ax.set_title(title, loc='left')
        ax.set_xlabel('x [m]')
        ax.set_ylabel('y [m]')
    axes[0].annotate('', xy=(goal[0], -2.45), xytext=centre, arrowprops=dict(arrowstyle='-|>', color=RED, lw=2.0))
    axes[0].text(-1.55, -2.2, 'downhill = straight into\nthe wall (local minimum)', color=RED, fontsize=8)
    route = np.array(field.route_from(*centre))
    axes[1].plot(route[:, 0], route[:, 1], color=INK, lw=2.0, zorder=4)
    axes[1].text(1.0, -2.0, 'downhill = around\nthe wall to the goal', color=INK, fontsize=8)
    cb = fig.colorbar(im, ax=axes, shrink=0.8, pad=0.02)
    cb.set_label('distance to the goal [m] (white lines every 1 m)')
    fig.savefig(OUT + 'section2/straight_vs_path_field.png')
    plt.close(fig)


if __name__ == '__main__':
    os.makedirs(OUT + 'section1', exist_ok=True)
    os.makedirs(OUT + 'section2', exist_ok=True)
    maps_figure()
    architecture_figure()
    tried, acc = steer_figure()
    print('steer: tried directions (deg, free distance):', [(round(math.degrees(a)), round(f, 2)) for a, f in tried],
          'acceleration', [round(v, 3) for v in acc])
    print('steer+touch:', [tuple(round(v, 3) for v in x) if isinstance(x, tuple) else round(x, 3) for x in steer_touch_figure()])
    strength_figure()
    arrival_figure()
    fields_figure()
    print('written to', OUT)
