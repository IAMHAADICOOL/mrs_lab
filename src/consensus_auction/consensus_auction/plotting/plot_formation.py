# Plots for assignment 2:
#     ros2 run consensus_auction plot_formation --bag_name square1

import numpy
from matplotlib import pyplot

from consensus_auction.a2_formation.formations import get_offsets
from consensus_auction.common.topology import build_topology
from consensus_auction.plotting.draw_graphs import draw_topology
from consensus_auction.plotting.read_run import DARK, GRAY, ROBOT_COLORS, draw_paths, herover_names, make_time_axis, plot_velocities, positions_at, read_arguments, read_run, save_figure, short_name, smallest_distance

ROBOT_RADIUS = 0.17


def plot_paths(run, times):
    """The paths, and the robots at 5 moments, so that you can see the shape while it moves."""
    figure, axes = pyplot.subplots(1, 2, figsize=(12, 6), gridspec_kw={'width_ratios': [2.2, 1]})
    draw_paths(axes[0], run)
    for part in [0.4, 0.55, 0.7, 0.85, 1.0]:
        moment = part * times[-1]
        for name in herover_names(run):
            x, y = positions_at(run['robots'][name], [moment])
            disc = pyplot.Circle((x[0], y[0]), ROBOT_RADIUS, color=ROBOT_COLORS[name], alpha=0.25, linewidth=0)
            axes[0].add_patch(disc)
    axes[0].set_title(run['name'] + ', the discs are the robots at 5 moments', loc='left')
    axes[0].legend(loc='best', fontsize=9)
    draw_topology(axes[1], build_topology(run['experiment']), None)
    save_figure(figure, run, 'trajectories.png')


def compute_place_errors(run, times):
    """For every robot: how far it is from its place = centre of the formation + its offset."""
    offsets = get_offsets(run['experiment'])
    centre_x, centre_y = positions_at(run['centre'], times)
    errors = {}
    for name in herover_names(run):
        x, y = positions_at(run['robots'][name], times)
        error_x = x - (centre_x + offsets[name][0])
        error_y = y - (centre_y + offsets[name][1])
        errors[name] = numpy.hypot(error_x, error_y)
    return errors


def compute_shape_error(run, times):
    """How much the shape is deformed. It does not matter where the shape is: robots and places are
    both measured from their own middle. The result is the error of the worst robot."""
    offsets = get_offsets(run['experiment'])
    names = herover_names(run)
    all_x = []
    all_y = []
    for name in names:
        x, y = positions_at(run['robots'][name], times)
        # Position minus offset: this is the same point for all robots if the shape is correct
        all_x.append(x - offsets[name][0])
        all_y.append(y - offsets[name][1])
    middle_x = numpy.mean(all_x, axis=0)
    middle_y = numpy.mean(all_y, axis=0)
    worst = numpy.zeros(len(times))
    for k in range(len(names)):
        error = numpy.hypot(all_x[k] - middle_x, all_y[k] - middle_y)
        worst = numpy.maximum(worst, error)
    return worst


def find_moving_times(run, times):
    """True at the times when the centre of the formation moves."""
    speed = numpy.hypot(run['centre']['vx'], run['centre']['vy'])
    speed_at_times = numpy.interp(times, run['centre']['time'], speed)
    is_moving = speed_at_times > 0.01
    return is_moving


def plot_errors(run, times):
    place_errors = compute_place_errors(run, times)
    shape_error = compute_shape_error(run, times)
    smallest = smallest_distance(run, times)
    is_moving = find_moving_times(run, times)

    figure, axes = pyplot.subplots(3, 1, figsize=(9, 8), sharex=True)
    for name in place_errors:
        axes[0].plot(times, place_errors[name], color=ROBOT_COLORS[name], linewidth=1.8, label=short_name(name))
    axes[0].set_title('Distance of every robot to its place', loc='left')
    axes[0].legend(ncol=4, fontsize=9)
    axes[1].plot(times, shape_error, color=DARK, linewidth=1.8)
    axes[1].set_title('Deformation of the shape (worst robot)', loc='left')
    axes[2].plot(times, smallest, color=DARK, linewidth=1.8)
    axes[2].axhline(2.0 * ROBOT_RADIUS, color='#dc3c3d', linestyle='--', linewidth=1.2)
    axes[2].text(times[-1], 0.32, 'two herovers touch', color=GRAY, ha='right', va='top', fontsize=9)
    axes[2].set_title('Smallest distance between two robots', loc='left')
    axes[2].set_xlabel('time [s]')
    for axis in axes:
        axis.set_ylabel('[m]')
        axis.set_ylim(bottom=0.0)
        top = axis.get_ylim()[1]
        axis.fill_between(times, 0.0, top, where=is_moving, color='#efefef', linewidth=0, zorder=0)
        axis.set_ylim(0.0, top)
    if is_moving.any():
        figure.text(0.99, 0.985, 'gray background: the centre of the formation (' + run['centre_name'] + ') moves',
                    ha='right', color=GRAY, fontsize=9)
    save_figure(figure, run, 'formation_error.png')
    print_numbers(times, place_errors, shape_error, smallest, is_moving)


def print_numbers(times, place_errors, shape_error, smallest, is_moving):
    worst_place_error = numpy.max(list(place_errors.values()), axis=0)
    is_formed = worst_place_error < 0.05
    if is_formed.any():
        print('formation complete (every robot closer than 5 cm to its place) after %.0f s' % times[is_formed.argmax()])
    else:
        print('the formation was never complete')

    # While it moves, only the times after the formation was complete
    after_forming = numpy.arange(len(times)) >= is_formed.argmax()
    moving = is_moving & after_forming
    if moving.any():
        for name in place_errors:
            print('while moving: %s is on average %.2f m from its place' % (short_name(name), place_errors[name][moving].mean()))
        print('while moving: deformation of the shape on average %.2f m, at most %.2f m'
              % (shape_error[moving].mean(), shape_error[moving].max()))
    print('at the end: worst distance to a place %.3f m, deformation %.3f m' % (worst_place_error[-1], shape_error[-1]))
    print('smallest distance between two robots: %.2f m' % smallest.min())


def main():
    arguments = read_arguments('Plots of a formation run')
    run = read_run(arguments.bag_name)
    if run['centre_name'] is None:
        raise SystemExit('This run has no virtual robot and no leader. Use plot_rendezvous for assignment 1.')
    times = make_time_axis(run)
    plot_paths(run, times)
    plot_errors(run, times)
    plot_velocities(run)


if __name__ == '__main__':
    main()
