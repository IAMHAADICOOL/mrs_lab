# Analysis of the force-field runs: is it still flocking, does it hit walls, does it reach the goal?
# usage: python3 ffanalyze.py <bag> [<bag> ...]      (also importable: analyse(bag), load_map(name))
import json
import math
import os
import sys

import numpy as np
import rosbag2_py
import yaml
from PIL import Image
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message
from scipy.ndimage import distance_transform_edt
from scipy.sparse.csgraph import connected_components

WS = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
BAGS = WS + '/flocking_logs/bags/'
MAPS = WS + '/src/sphero_simulation/sphero_stage/config/maps/'
KEYS = {'empty10': 'empty_10x10', 'empty3': 'empty_3x3', 'test': 'test_10x10',
        'random': 'random_10x10', 'simple': 'simple_maze_10x10', 'hard': 'hard_maze_10x10'}
HALF = 0.0375          # half the size of a robot (m)
TOL = 0.0015           # contact tolerance (m)
DT = 0.05
PAD = 6                # cells of "outside the map = wall" around the image


def map_name_of(bag):
    return KEYS[bag.split('_')[1]]


def load_map(name):
    info = yaml.safe_load(open(MAPS + name + '/' + name + '.yaml'))
    img = np.array(Image.open(MAPS + name + '/' + name + '.bmp').convert('L')) < 128   # row 0 = top
    return img, info['resolution'], info['origin'][0], info['origin'][1]


def load_bag(bag):
    r = rosbag2_py.SequentialReader()
    r.open(rosbag2_py.StorageOptions(uri=BAGS + bag, storage_id=''), rosbag2_py.ConverterOptions('', ''))
    cls = {t.name: get_message(t.type) for t in r.get_all_topics_and_types()}
    odom, first, last, goal = {}, None, None, None
    while r.has_next():
        topic, raw, ns = r.read_next()
        t = ns / 1e9
        p = topic.split('/')
        if topic == '/goal_pose' and goal is None:
            m = deserialize_message(raw, cls[topic])
            goal = (t, m.pose.position.x, m.pose.position.y)
            continue
        if len(p) < 3 or not p[1].startswith('robot_'):
            continue
        rid = int(p[1][6:])
        if p[2] == 'cmd_vel':
            first = t if first is None else first
            last = t
        elif p[2] == 'odom':
            m = deserialize_message(raw, cls[topic])
            odom.setdefault(rid, []).append((t, m.pose.pose.position.x, m.pose.pose.position.y))
    return odom, first, last, goal


def trajectories(bag):
    """X, Y arrays [time, robot] on a 0.05 s grid starting when the flocking node starts, and the goal."""
    odom, t0, t1, goal = load_bag(bag)
    n = len(odom)
    times = np.arange(t0, t1, DT)
    X = np.zeros((len(times), n))
    Y = np.zeros((len(times), n))
    for i in range(n):
        a = np.array(odom[i])
        X[:, i] = np.interp(times, a[:, 0], a[:, 1])
        Y[:, i] = np.interp(times, a[:, 0], a[:, 2])
    return times - t0, X, Y, (None if goal is None else (goal[0] - t0, goal[1], goal[2]))


def episodes(flag):
    return int((flag & ~np.r_[False, flag[:-1]]).sum())


def analyse(bag, link_radius=None):
    name = map_name_of(bag)
    img, res, ox, oy = load_map(name)
    H, W = img.shape
    t, X, Y, goal = trajectories(bag)
    n = X.shape[1]
    if link_radius is None:
        link_radius = 2.0 if 'hard' in bag else 1.0     # = neighbour_radius of the run
    cx, cy = X.mean(1), Y.mean(1)
    out = dict(bag=bag, map=name, n=n, T=float(t[-1]))

    # --- flocking quality -------------------------------------------------------------------
    k = int(0.5 / DT)                                    # velocity from a 0.5 s window
    vx = (X[k:] - X[:-k]) / 0.5
    vy = (Y[k:] - Y[:-k]) / 0.5
    sp = np.hypot(vx, vy)
    ux = np.where(sp > 0.05, vx / np.maximum(sp, 1e-9), 0.0)
    uy = np.where(sp > 0.05, vy / np.maximum(sp, 1e-9), 0.0)
    moving = (sp > 0.05).sum(1)
    order = np.hypot(ux.sum(1), uy.sum(1)) / np.maximum(moving, 1)    # 1 = all robots head the same way
    tv = t[k:]
    sel = (tv > 5.0) & (moving >= 2)
    out['order_mean'] = float(order[sel].mean()) if sel.any() else float('nan')
    out['order_p5'] = float(np.percentile(order[sel], 5)) if sel.any() else float('nan')
    out['speed_mean'] = float(sp.mean())
    # connected? every 0.5 s, are all robots in one group when robots closer than link_radius are linked?
    one_group = []
    biggest = []
    for idx in range(0, len(t), int(0.5 / DT)):
        d = np.hypot(X[idx][:, None] - X[idx][None, :], Y[idx][:, None] - Y[idx][None, :])
        ncomp, labels = connected_components(d <= link_radius, directed=False)
        one_group.append(ncomp == 1)
        biggest.append(np.bincount(labels).max())
    one_group = np.array(one_group)
    out['link_radius'] = link_radius
    out['one_group_pct'] = float(100.0 * one_group.mean())
    out['min_group_size'] = int(min(biggest))
    out['spread_max'] = float(np.hypot(X - cx[:, None], Y - cy[:, None]).max())
    out['spread_mean'] = float(np.hypot(X - cx[:, None], Y - cy[:, None]).max(1).mean())
    # robot-robot contacts
    dx = X[:, :, None] - X[:, None, :]
    dy = Y[:, :, None] - Y[:, None, :]
    dd = np.hypot(dx, dy)
    robot_hits, robot_sec, min_rr = 0, 0.0, 9.0
    for i in range(n):
        for j in range(i + 1, n):
            f = np.maximum(np.abs(dx[:, i, j]), np.abs(dy[:, i, j])) <= 2 * HALF + TOL
            robot_hits += episodes(f)
            robot_sec += f.sum() * DT
            min_rr = min(min_rr, dd[:, i, j].min())
    out.update(robot_hits=robot_hits, robot_sec=float(robot_sec), min_robot_dist=float(min_rr))

    # --- walls (outside the map counts as wall) ---------------------------------------------
    big = np.pad(img, PAD, constant_values=True)
    clear = distance_transform_edt(~big) * res - res / 2
    wall_hits, wall_sec, min_wall, robots_hit = 0, 0.0, 9.0, 0
    for i in range(n):
        c = ((X[:, i] - ox) / res).astype(int) + PAD
        r = ((oy + H * res - Y[:, i]) / res).astype(int) + PAD          # row 0 = top of the picture
        c = np.clip(c, 0, big.shape[1] - 1)
        r = np.clip(r, 0, big.shape[0] - 1)
        d = clear[r, c]
        min_wall = min(min_wall, float(d.min()))
        f = np.zeros(len(t), bool)
        for kk in np.flatnonzero(d < 0.13):
            c0 = int((X[kk, i] - HALF - TOL - ox) / res) + PAD
            c1 = int((X[kk, i] + HALF + TOL - ox) / res) + PAD
            r0 = int((oy + H * res - (Y[kk, i] + HALF + TOL)) / res) + PAD
            r1 = int((oy + H * res - (Y[kk, i] - HALF - TOL)) / res) + PAD
            f[kk] = big[max(r0, 0):r1 + 1, max(c0, 0):c1 + 1].any()
        wall_hits += episodes(f)
        wall_sec += f.sum() * DT
        robots_hit += int(f.any())
    out.update(wall_hits=wall_hits, wall_sec=float(wall_sec), min_wall=min_wall, robots_hit_wall=robots_hit)

    # --- goal -------------------------------------------------------------------------------
    out['path'] = float(np.hypot(np.diff(cx), np.diff(cy)).sum())
    out['goal'] = None
    if goal is not None:
        tg, gx, gy = goal
        dist = np.hypot(cx - gx, cy - gy)
        last2 = t >= t[-1] - 2.0
        reach = np.flatnonzero((dist < 0.3) & (t > tg))
        speed_c = np.hypot(np.gradient(cx, t), np.gradient(cy, t))
        out['goal'] = (gx, gy)
        out.update(d0=float(dist[min(int(tg / DT) + 1, len(dist) - 1)]), d_end=float(dist[last2].mean()),
                   d_min=float(dist.min()), t_reach=(float(t[reach[0]] - tg) if len(reach) else None),
                   v_end=float(speed_c[last2].mean()),
                   near=int((np.hypot(X[-1] - gx, Y[-1] - gy) < 1.0).sum()),
                   far_end=float(np.hypot(X[-1] - gx, Y[-1] - gy).max()))
    return out


def fmt(r):
    s = (f"{r['bag']:<20}order {r['order_mean']:.2f} (p5 {r['order_p5']:.2f}) | one group {r['one_group_pct']:5.1f}% "
         f"(link {r['link_radius']:.0f} m, smallest big group {r['min_group_size']}/{r['n']}) | spread max {r['spread_max']:.2f} m | "
         f"robot hits {r['robot_hits']} (min {r['min_robot_dist']:.2f} m) | wall hits {r['wall_hits']} "
         f"({r['wall_sec']:.1f} s, {r['robots_hit_wall']} robots, min clear {r['min_wall']:.2f} m)")
    if r['goal'] is not None:
        reach = '-' if r['t_reach'] is None else f"{r['t_reach']:.0f} s"
        s += (f" | GOAL end {r['d_end']:.2f} m, reach {reach}, v_end {r['v_end']:.3f}, within 1 m: {r['near']}/{r['n']}, "
              f"farthest robot {r['far_end']:.2f} m")
    return s


if __name__ == '__main__':
    results = []
    for bag in sys.argv[1:]:
        r = analyse(bag)
        results.append(r)
        print(fmt(r), flush=True)
    json.dump(results, open(WS + '/flocking_logs/results_ff.json', 'w'), indent=1)
