"""Figure for Section 3.5: distance between neighbouring robots on the start circle.

N robots are spread evenly on a circle of radius r. Two robots next to each other are
360/N degrees apart, and the straight distance between them is the chord

    d = 2 * r * sin(pi / N)

For the empty map (r = 1 m, N = 10) this gives d = 0.62 m. With a neighbour radius
R = 0.4 m (set F) this is outside the radius, so no robot sees another one at the start.

Run:  python3 start_circle_figure.py        (writes start_circle.png next to this file)
"""
import math
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Arc, Circle

N = 10              # number of robots
r = 1.0             # radius of the start circle (m), empty map
R = 0.4             # neighbour radius of set F (m)

step_deg = 360.0 / N                      # angle between two robots next to each other
d = 2.0 * r * math.sin(math.pi / N)       # chord = distance between them

BLUE = '#2F5D8A'
RED = '#C0392B'
GREY = '#595959'
LIGHT = '#BFBFBF'

fig, ax = plt.subplots(figsize=(4.2, 4.6), dpi=220)
ax.set_aspect('equal')
ax.axis('off')

# start circle and centre
ax.add_patch(Circle((0, 0), r, fill=False, ec=LIGHT, lw=1.0))
ax.plot(0, 0, '+', color=GREY, ms=6, mew=1)

# robots, robot A on top, robot B is the next one (counter-clockwise)
angles = [90.0 + k * step_deg for k in range(N)]
points = [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in angles]
ax.scatter([p[0] for p in points[2:]], [p[1] for p in points[2:]], s=34, color=LIGHT, zorder=3)
ax.scatter(*points[0], s=46, color=BLUE, zorder=4)
ax.scatter(*points[1], s=46, color=BLUE, zorder=4)
ax.text(points[0][0] - 0.03, points[0][1] + 0.10, 'A', color=BLUE, fontsize=9, fontweight='bold')
ax.text(points[1][0] - 0.20, points[1][1] + 0.05, 'B', color=BLUE, fontsize=9, fontweight='bold')

# neighbour radius R around A (dashed)
ax.add_patch(Circle(points[0], R, fill=False, ec=BLUE, lw=1.0, ls=(0, (4, 3))))
ax.annotate('', xy=(points[0][0] + R, points[0][1]), xytext=points[0],
            arrowprops=dict(arrowstyle='-|>', color=BLUE, lw=0.9, shrinkA=0, shrinkB=0, mutation_scale=7))
ax.text(points[0][0] + R + 0.06, points[0][1] + 0.02, f'R = {R:g} m', color=BLUE, fontsize=8, ha='left', va='center')

# chord A-B = distance d
ax.plot([points[0][0], points[1][0]], [points[0][1], points[1][1]], color=RED, lw=1.8, zorder=2)
mid = ((points[0][0] + points[1][0]) / 2, (points[0][1] + points[1][1]) / 2)
ax.text(mid[0] - 0.17, mid[1] + 0.15, f'd = {d:.2f} m', color=RED, fontsize=9, fontweight='bold', ha='right')

# radii to A and B, the angle between them, and r
for p in points[:2]:
    ax.plot([0, p[0]], [0, p[1]], color=GREY, lw=0.8, ls=':')
ax.add_patch(Arc((0, 0), 0.7, 0.7, theta1=angles[0], theta2=angles[1], color=GREY, lw=1.0))
mid_angle = math.radians((angles[0] + angles[1]) / 2)
ax.text(0.58 * math.cos(mid_angle) - 0.03, 0.58 * math.sin(mid_angle), f'{step_deg:.0f}°', color=GREY, fontsize=8,
        ha='center', va='center')
ax.text(0.04, 0.42, f'r = {r:g} m', color=GREY, fontsize=8, ha='left', va='center')

# the calculation
ax.text(0, -1.30,
        f'd = 2 · r · sin(π / N) = 2 · {r:g} · sin({step_deg / 2:.0f}°) = {d:.2f} m\n'
        f'{d:.2f} m > R = {R:g} m: B is outside the radius of A',
        ha='center', va='top', fontsize=8.5, color='black', linespacing=1.5)

ax.set_xlim(-1.3, 1.45)
ax.set_ylim(-1.7, 1.5)

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'start_circle.png')
fig.savefig(out, bbox_inches='tight', pad_inches=0.08, facecolor='white')
print(f'N = {N}, r = {r} m, angle between robots = {step_deg:.0f} deg, d = {d:.4f} m, R = {R} m -> saved {out}')
