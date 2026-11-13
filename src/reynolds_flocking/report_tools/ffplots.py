# Figures for the force-field runs. One figure for the runs without a goal, one for the runs with a goal,
# and one for the distance of the swarm centre to the goal.
# usage: python3 ffplots.py [suffix]
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ffanalyze as fa  # noqa: E402

SUF = sys.argv[1] if len(sys.argv) > 1 else ''
OUT = fa.WS + '/flocking_logs/plots/force_field/'
ORDER = ['empty10', 'empty3', 'test', 'random', 'simple', 'hard']
TITLE = {'empty10': 'empty 10x10', 'empty3': 'empty 3x3', 'test': 'test 10x10', 'random': 'random 10x10',
         'simple': 'simple maze', 'hard': 'hard maze'}
# neutral greys for the map, one blue for the robots, one amber for the goal
INK, MUTED, WALL, TRACK, END, GOAL = '#1f2328', '#656d76', '#3b4048', '#2f6fb5', '#0b3d75', '#d97706'


def draw_map(ax, name):
    img, res, ox, oy = fa.load_map(name)
    h, w = img.shape
    ax.imshow(np.where(img, 0.0, 1.0), cmap='gray', vmin=-0.25, vmax=1.0, origin='upper',
              extent=(ox, ox + w * res, oy, oy + h * res), interpolation='nearest')
    ax.set_xlim(ox - 0.1, ox + w * res + 0.1)
    ax.set_ylim(oy - 0.1, oy + h * res + 0.1)
    ax.set_aspect('equal')
    ax.tick_params(labelsize=7, colors=MUTED)
    for s in ax.spines.values():
        s.set_color('#c9ced4')


def panel(ax, bag):
    r = fa.analyse(bag)
    t, X, Y, goal = fa.trajectories(bag)
    draw_map(ax, r['map'])
    for i in range(X.shape[1]):
        ax.plot(X[:, i], Y[:, i], color=TRACK, lw=0.8, alpha=0.75)
    ax.scatter(X[0], Y[0], s=22, facecolors='white', edgecolors=TRACK, linewidths=1.1, zorder=5)   # start
    ax.scatter(X[-1], Y[-1], s=18, color=END, zorder=6)                                          # end
    if goal is not None:
        ax.scatter([goal[1]], [goal[2]], marker='*', s=230, color=GOAL, edgecolors='white', linewidths=0.8, zorder=7)
    line1 = f"walls: {r['wall_hits']} hits, min gap {r['min_wall']:.2f} m   robots: {r['robot_hits']} hits"
    if goal is not None:
        reach = 'not reached' if r['t_reach'] is None else f"reached in {r['t_reach']:.0f} s"
        line2 = f"goal {reach}, end {r['d_end']:.2f} m"
    else:
        line2 = f"alignment {r['order_mean']:.2f}, one group {r['one_group_pct']:.0f}% of the time"
    ax.set_title(TITLE[bag.split('_')[1]] + '\n' + line1 + '\n' + line2, fontsize=8, color=INK, loc='left', pad=4)
    return r


def figure(kind, suptitle, fname):
    fig, axes = plt.subplots(2, 3, figsize=(13.5, 10.2))
    fig.patch.set_facecolor('white')
    for ax, key in zip(axes.flat, ORDER):
        panel(ax, f'ff_{key}_{kind}{SUF}')
    fig.suptitle(suptitle, fontsize=12, color=INK, x=0.01, ha='left')
    fig.text(0.01, 0.005, 'Hollow circle = start, dark dot = end, star = goal. One line per robot.',
             fontsize=8, color=MUTED)
    fig.tight_layout(rect=(0, 0.02, 1, 0.965))
    fig.savefig(OUT + fname, dpi=130)
    plt.close(fig)


def distance_figure():
    fig, axes = plt.subplots(2, 3, figsize=(13.5, 6.4), sharey=False)
    for ax, key in zip(axes.flat, ORDER):
        bag = f'ff_{key}_goal{SUF}'
        t, X, Y, goal = fa.trajectories(bag)
        d = np.hypot(X.mean(1) - goal[1], Y.mean(1) - goal[2])
        far = np.hypot(X - goal[1], Y - goal[2])
        ax.fill_between(t, far.min(1), far.max(1), color=TRACK, alpha=0.15, lw=0)
        ax.plot(t, d, color=TRACK, lw=2.0)
        ax.axhline(0.3, color=GOAL, lw=1.0, ls='--')
        ax.axvline(goal[0], color=MUTED, lw=0.8, ls=':')
        ax.set_title(TITLE[key], fontsize=9, color=INK, loc='left')
        ax.set_xlabel('time (s)', fontsize=8, color=MUTED)
        ax.set_ylabel('distance to goal (m)', fontsize=8, color=MUTED)
        ax.tick_params(labelsize=8, colors=MUTED)
        ax.set_ylim(bottom=0)
        for s in ('top', 'right'):
            ax.spines[s].set_visible(False)
        for s in ('left', 'bottom'):
            ax.spines[s].set_color('#c9ced4')
        ax.grid(axis='y', color='#e5e8eb', lw=0.6)
    fig.suptitle('Force field + path navigation: distance of the swarm centre to the goal (line), '
                 'closest to farthest robot (band)', fontsize=11, color=INK, x=0.01, ha='left')
    fig.text(0.01, 0.005, 'Dashed amber line = 0.3 m. Dotted line = moment the goal was given.', fontsize=8, color=MUTED)
    fig.tight_layout(rect=(0, 0.03, 1, 0.94))
    fig.savefig(OUT + f'centroid_distance{SUF}.png', dpi=130)
    plt.close(fig)


if __name__ == '__main__':
    import os
    os.makedirs(OUT, exist_ok=True)
    figure('free', 'Force field only, no goal: 10 robots, 60 s on every map', f'force_field_no_goal{SUF}.png')
    figure('goal', 'Force field + path navigation to a goal, every map', f'force_field_with_goal{SUF}.png')
    distance_figure()
    print('figures written to', OUT)
