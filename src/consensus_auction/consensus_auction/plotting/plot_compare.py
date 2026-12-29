# CHANGED A4: this whole file is new
#
# Compares two runs of the same assignment, for example the simulation and the real robots:
#     ros2 run consensus_auction plot_compare --first a4_mission --second a4_real
#
# The pictures are saved in results/compare_<first>_<second>/plots:
#   paths.png       always: the paths of both runs, next to each other
#   schedules.png   missions (assignments 3 and 4): what every robot did in both runs
#   errors.png      formations (assignment 2): how far the worst robot is from its place
#                   rendezvous (assignment 1): how far the robots are from their middle

import argparse
import os

import numpy
from matplotlib import pyplot

from consensus_auction.a3_auction.task_graph import read_tasks
from consensus_auction.plotting.plot_formation import compute_place_errors
from consensus_auction.plotting.plot_mission import draw_bars, draw_tasks, finish_schedule_axis
from consensus_auction.plotting.read_mission import get_makespan, get_task_times, keep_finished_tasks, read_mission
from consensus_auction.plotting.read_run import DARK, ROBOT_COLORS, draw_paths, get_results_folder, herover_names, make_time_axis, positions_at, read_run, save_figure, short_name, smallest_distance


def read_two_names():
    parser = argparse.ArgumentParser(description='Compares two runs')
    parser.add_argument('--first', required=True, help='name of the first run')
    parser.add_argument('--second', required=True, help='name of the second run')
    arguments, unknown = parser.parse_known_args()
    return arguments


def make_label(run):
    """The name of the run, and where it was done."""
    if run['experiment']['use_sim']:
        label = run['name'] + ' (simulation)'
    else:
        label = run['name'] + ' (real robots)'
    return label


def get_kind(run):
    """mission, formation or rendezvous"""
    if 'tasks' in run['experiment']:
        return 'mission'
    if run['centre_name'] is not None:
        return 'formation'
    return 'rendezvous'


def plot_both_paths(runs, comparison):
    # The same limits in both pictures, so that they are easy to compare
    figure, axes = pyplot.subplots(1, 2, figsize=(14, 8), sharex=True, sharey=True)
    for k in range(2):
        draw_paths(axes[k], runs[k])
        axes[k].set_aspect('equal', adjustable='box')
        if get_kind(runs[k]) == 'mission':
            draw_tasks(axes[k], read_tasks(runs[k]['experiment']))
        axes[k].set_title(make_label(runs[k]), loc='left')
    handles, labels = axes[0].get_legend_handles_labels()
    figure.legend(handles, labels, loc='lower center', ncol=len(labels), fontsize=9)
    # Some space for the legend below the pictures
    axes[0].set_xlabel('x [m]\n\n')
    save_figure(figure, comparison, 'paths.png')


def read_actual_schedule(run):
    planned, actual = read_mission(run['folder'], herover_names(run))
    finished = keep_finished_tasks(actual)
    return finished


def plot_both_schedules(runs, comparison):
    """Two rows for every robot: the first run and the second run."""
    first = read_actual_schedule(runs[0])
    second = read_actual_schedule(runs[1])
    figure, axis = pyplot.subplots(figsize=(12, 6.5))
    rows = []
    labels = []
    row = 0.0
    for name in first:
        draw_bars(axis, row, first[name], ROBOT_COLORS[name])
        draw_bars(axis, row + 0.85, second[name], ROBOT_COLORS[name])
        rows.extend([row, row + 0.85])
        labels.extend([short_name(name) + ' ' + runs[0]['name'], short_name(name) + ' ' + runs[1]['name']])
        row = row + 2.1
    axis.set_title('Actual schedules. %s: %.1f s, %s: %.1f s' % (
        make_label(runs[0]), get_makespan(first), make_label(runs[1]), get_makespan(second)), loc='left')
    finish_schedule_axis(axis, rows, labels)
    save_figure(figure, comparison, 'schedules.png')
    print_both_times(runs, first, second)


def print_both_times(runs, first, second):
    print('actual start of every task')
    print('task   %20s   %20s   difference' % (runs[0]['name'], runs[1]['name']))
    for task_id in runs[0]['experiment']['tasks']:
        first_starts, first_ends = get_task_times(first, task_id)
        second_starts, second_ends = get_task_times(second, task_id)
        if len(first_starts) == 0 or len(second_starts) == 0:
            print('%-5s  not finished in both runs' % task_id)
            continue
        difference = max(second_starts) - max(first_starts)
        print('%-5s  %18.1f s   %18.1f s   %+8.1f s' % (task_id, max(first_starts), max(second_starts), difference))
    print('makespan %16.1f s   %18.1f s   %+8.1f s' % (
        get_makespan(first), get_makespan(second), get_makespan(second) - get_makespan(first)))


def compute_error(run, times):
    """Formation: the worst distance of a robot to its place. Rendezvous: the worst distance of a
    robot to the middle of the group."""
    if get_kind(run) == 'formation':
        errors = list(compute_place_errors(run, times).values())
    else:
        all_x = []
        all_y = []
        for name in herover_names(run):
            x, y = positions_at(run['robots'][name], times)
            all_x.append(x)
            all_y.append(y)
        middle_x = numpy.mean(all_x, axis=0)
        middle_y = numpy.mean(all_y, axis=0)
        errors = []
        for k in range(len(all_x)):
            errors.append(numpy.hypot(all_x[k] - middle_x, all_y[k] - middle_y))
    worst = numpy.max(errors, axis=0)
    return worst


def plot_both_errors(runs, comparison):
    figure, axis = pyplot.subplots(figsize=(9, 4))
    colors = [DARK, '#dc3c3d']
    styles = ['-', '--']
    for k in range(2):
        times = make_time_axis(runs[k])
        error = compute_error(runs[k], times)
        axis.plot(times, error, styles[k], color=colors[k], linewidth=1.8, label=make_label(runs[k]))
        print('%s: worst distance at the end %.3f m' % (make_label(runs[k]), error[-1]))
    if get_kind(runs[0]) == 'formation':
        axis.set_title('Distance of the worst robot to its place', loc='left')
    else:
        axis.set_title('Distance of the worst robot to the middle of the group', loc='left')
    axis.set_xlabel('time [s]')
    axis.set_ylabel('[m]')
    axis.set_ylim(bottom=0.0)
    axis.legend(fontsize=9)
    save_figure(figure, comparison, 'errors.png')


def main():
    arguments = read_two_names()
    runs = [read_run(arguments.first), read_run(arguments.second)]
    if get_kind(runs[0]) != get_kind(runs[1]):
        raise SystemExit('These runs are from different assignments, they cannot be compared')

    comparison_name = 'compare_' + arguments.first + '_' + arguments.second
    comparison = {'folder': os.path.join(get_results_folder(), comparison_name)}
    plot_both_paths(runs, comparison)
    if get_kind(runs[0]) == 'mission':
        plot_both_schedules(runs, comparison)
    else:
        plot_both_errors(runs, comparison)
    for run in runs:
        smallest = smallest_distance(run, make_time_axis(run)).min()
        print('%s: smallest distance between two robots %.2f m' % (make_label(run), smallest))


if __name__ == '__main__':
    main()
