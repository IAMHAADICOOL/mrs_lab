# Plots for assignment 1:
#     ros2 run consensus_auction plot_rendezvous --bag_name ring1

import numpy
from matplotlib import pyplot

from consensus_auction.common.topology import build_topology, compute_robot_weights, is_balanced
from consensus_auction.plotting.draw_graphs import draw_topology
from consensus_auction.plotting.read_run import DARK, GRAY, ROBOT_COLORS, draw_paths, herover_names, make_time_axis, plot_velocities, positions_at, read_arguments, read_run, save_figure, short_name, smallest_distance


def find_centroid(points):
    """points is a dictionary name -> (x, y)"""
    sum_x = 0.0
    sum_y = 0.0
    for x, y in points.values():
        sum_x = sum_x + x
        sum_y = sum_y + y
    centroid_x = sum_x / len(points)
    centroid_y = sum_y / len(points)
    return centroid_x, centroid_y


def plot_paths(run, graph):
    starts = {}
    ends = {}
    for name in herover_names(run):
        robot = run['robots'][name]
        starts[name] = (robot['x'][0], robot['y'][0])
        ends[name] = (robot['x'][-1], robot['y'][-1])
    centroid_x, centroid_y = find_centroid(starts)
    end_x, end_y = find_centroid(ends)

    figure, axes = pyplot.subplots(1, 2, figsize=(12, 6), gridspec_kw={'width_ratios': [2.2, 1]})
    draw_paths(axes[0], run)
    axes[0].plot(centroid_x, centroid_y, '+', color=DARK, markersize=16, markeredgewidth=2,
                 label='centroid of the start positions')

    print('centroid of the start positions: (%.2f, %.2f)' % (centroid_x, centroid_y))
    print('middle of the robots at the end: (%.2f, %.2f)' % (end_x, end_y))
    weights = compute_robot_weights(graph)
    if weights is None:
        title = 'no spanning tree, so there is no common meeting point'
    else:
        predicted_x = 0.0
        predicted_y = 0.0
        for name in weights:
            predicted_x = predicted_x + weights[name] * starts[name][0]
            predicted_y = predicted_y + weights[name] * starts[name][1]
        axes[0].plot(predicted_x, predicted_y, 'x', color='#dc3c3d', markersize=12, markeredgewidth=2.5,
                     label='meeting point from the theory')
        print('meeting point from the theory:   (%.2f, %.2f)' % (predicted_x, predicted_y))
        print('weights of the robots: ' + str({short_name(name): round(weights[name], 2) for name in weights}))
        if is_balanced(graph):
            title = 'balanced graph, theory: meeting at the centroid'
        else:
            title = 'not balanced, theory: meeting at a weighted average'
    axes[0].set_title(run['name'] + ', ' + title, loc='left')
    axes[0].legend(loc='best', fontsize=9)
    draw_topology(axes[1], graph, weights)
    save_figure(figure, run, 'trajectories.png')


def plot_distances(run):
    """Distance of every robot to the middle of the group, and the smallest distance
    between two robots (a collision is 0.34 m)."""
    times = make_time_axis(run)
    names = herover_names(run)
    all_x = []
    all_y = []
    for name in names:
        x, y = positions_at(run['robots'][name], times)
        all_x.append(x)
        all_y.append(y)
    middle_x = numpy.mean(all_x, axis=0)
    middle_y = numpy.mean(all_y, axis=0)

    figure, axes = pyplot.subplots(2, 1, figsize=(9, 6), sharex=True)
    for k in range(len(names)):
        distance = numpy.hypot(all_x[k] - middle_x, all_y[k] - middle_y)
        axes[0].plot(times, distance, color=ROBOT_COLORS[names[k]], linewidth=1.8, label=short_name(names[k]))
    axes[0].set_title('Distance to the middle of the group', loc='left')
    axes[0].set_ylabel('[m]')
    axes[0].legend(ncol=4, fontsize=9)

    smallest = smallest_distance(run, times)
    axes[1].plot(times, smallest, color=DARK, linewidth=1.8)
    axes[1].axhline(0.34, color='#dc3c3d', linestyle='--', linewidth=1.2)
    axes[1].text(times[-1], 0.32, 'two herovers touch', color=GRAY, ha='right', va='top', fontsize=9)
    axes[1].set_title('Smallest distance between two robots', loc='left')
    axes[1].set_ylabel('[m]')
    axes[1].set_xlabel('time [s]')
    axes[1].set_ylim(bottom=0.0)
    print('smallest distance between two robots: %.2f m' % smallest.min())
    save_figure(figure, run, 'distances.png')


def main():
    arguments = read_arguments('Plots of a rendezvous run')
    run = read_run(arguments.bag_name)
    graph = build_topology(run['experiment'])
    plot_paths(run, graph)
    plot_distances(run)
    plot_velocities(run)


if __name__ == '__main__':
    main()
