# Plots for assignment 3 (and later 4):
#     ros2 run consensus_auction plot_mission --bag_name mission1

import os

from matplotlib import pyplot
from matplotlib.patches import Patch

from consensus_auction.a2_formation.formations import make_places
from consensus_auction.a3_auction.task_graph import build_task_graph, read_tasks
from consensus_auction.common.config import get_herover_names, read_yaml
from consensus_auction.plotting.draw_graphs import draw_task_graph
from consensus_auction.plotting.read_mission import get_makespan, get_task_times, keep_finished_tasks, read_mission
from consensus_auction.plotting.read_run import DARK, GRAY, ROBOT_COLORS, draw_paths, get_results_folder, make_time_axis, plot_velocities, read_arguments, read_run, save_figure, short_name, smallest_distance


def draw_bars(axis, row, tasks, color):
    """The schedule of one robot as one row: driving, waiting, working."""
    for task in tasks:
        axis.barh(row, task['arrival'] - task['travel_start'], left=task['travel_start'], height=0.5,
                  color=color, alpha=0.3, linewidth=0)
        axis.barh(row, task['start'] - task['arrival'], left=task['arrival'], height=0.5,
                  facecolor='white', edgecolor='#b0b0b0', hatch='////', linewidth=0.6)
        axis.barh(row, task['end'] - task['start'], left=task['start'], height=0.5,
                  color=color, edgecolor='white', linewidth=1.0)
        middle = (task['start'] + task['end']) / 2.0
        axis.text(middle, row - 0.29, task['task'], ha='center', va='bottom', fontsize=9, color=DARK)


def finish_schedule_axis(axis, rows, labels):
    axis.set_yticks(rows)
    axis.set_yticklabels(labels)
    # Row 0 is at the top, with some space for the names of the tasks
    axis.set_ylim(rows[-1] + 0.45, -0.65)
    axis.grid(axis='y', visible=False)
    axis.set_xlim(left=0.0)
    axis.set_xlabel('time [s]')
    legend = [Patch(facecolor=GRAY, alpha=0.3, label='driving'),
              Patch(facecolor='white', edgecolor='#b0b0b0', hatch='////', label='waiting'),
              Patch(facecolor=GRAY, label='working')]
    axis.legend(handles=legend, loc='upper left', bbox_to_anchor=(0.0, -0.13), ncol=3, fontsize=9)


def plot_planned_schedule(run, planned):
    figure, axis = pyplot.subplots(figsize=(11, 4))
    rows = []
    labels = []
    for name in planned:
        rows.append(len(rows))
        labels.append(short_name(name))
        draw_bars(axis, rows[-1], planned[name], ROBOT_COLORS[name])
    axis.set_title('Planned schedule, makespan %.1f s' % get_makespan(planned), loc='left')
    finish_schedule_axis(axis, rows, labels)
    save_figure(figure, run, 'schedule_planned.png')


def plot_comparison(run, planned, actual):
    """Two rows for every robot: the plan, and what really happened."""
    figure, axis = pyplot.subplots(figsize=(11, 6.5))
    rows = []
    labels = []
    row = 0.0
    for name in planned:
        draw_bars(axis, row, planned[name], ROBOT_COLORS[name])
        draw_bars(axis, row + 0.85, actual[name], ROBOT_COLORS[name])
        rows.extend([row, row + 0.85])
        labels.extend([short_name(name) + ' planned', short_name(name) + ' actual'])
        row = row + 2.1
    axis.set_title('Planned makespan %.1f s, actual makespan %.1f s'
                   % (get_makespan(planned), get_makespan(actual)), loc='left')
    finish_schedule_axis(axis, rows, labels)
    save_figure(figure, run, 'schedule_comparison.png')


def plot_task_graph(run, tasks):
    figure, axis = pyplot.subplots(figsize=(7.5, 6))
    draw_task_graph(axis, build_task_graph(tasks), tasks)
    save_figure(figure, run, 'task_graph.png')


# CHANGED A4: these lines were a part of plot_paths before. Now they are a function of their own,
# so that plot_compare can use them too. The picture is the same
def draw_tasks(axis, tasks):
    """The tasks (x), and the formations of the MR tasks (dashed)."""
    for task in tasks.values():
        axis.plot(task.x, task.y, 'x', color=DARK, markersize=8, markeredgewidth=2)
        axis.annotate(task.task_id, (task.x, task.y), textcoords='offset points', xytext=(7, -14),
                      fontsize=10, color=DARK, fontweight='bold')
        if task.robots_needed > 1:
            places = make_places(task.formation, task.robots_needed, task.formation_size)
            corners_x = []
            corners_y = []
            # The first place again at the end closes the shape
            for place in places + [places[0]]:
                corners_x.append(task.x + place[0])
                corners_y.append(task.y + place[1])
            axis.plot(corners_x, corners_y, '--o', color=GRAY, linewidth=1.2, markersize=5,
                      markerfacecolor='white')
    axis.plot([], [], 'x', color=DARK, markersize=8, markeredgewidth=2, label='task')
    axis.plot([], [], '--o', color=GRAY, markerfacecolor='white', label='formation')


def plot_paths(run, tasks):
    figure, axis = pyplot.subplots(figsize=(8, 8))
    draw_paths(axis, run)
    # CHANGED A4: calls the new function
    draw_tasks(axis, tasks)
    axis.legend(loc='best', fontsize=9)
    axis.set_title(run['name'], loc='left')
    save_figure(figure, run, 'trajectories.png')


def print_times(tasks, planned, actual):
    print('task   planned start    actual start     difference   robots start within')
    for task_id in tasks:
        planned_starts, planned_ends = get_task_times(planned, task_id)
        starts, ends = get_task_times(actual, task_id)
        if len(starts) < tasks[task_id].robots_needed:
            print('%-5s  not finished in this run' % task_id)
            continue
        difference = max(starts) - max(planned_starts)
        text = '%-5s  %9.1f s  %12.1f s  %+11.1f s' % (task_id, max(planned_starts), max(starts), difference)
        if len(starts) > 1:
            text = text + '   %10.1f s' % (max(starts) - min(starts))
        print(text)


def check_precedence(tasks, actual):
    """No task may start before all its predecessors are finished."""
    mistakes = 0
    for task_id in tasks:
        starts, ends = get_task_times(actual, task_id)
        for predecessor in tasks[task_id].predecessors:
            predecessor_starts, predecessor_ends = get_task_times(actual, predecessor)
            if len(starts) == 0 or len(predecessor_ends) == 0:
                continue
            # 0.1 s is the time between two status messages
            if min(starts) < max(predecessor_ends) - 0.1:
                mistakes = mistakes + 1
                print('MISTAKE: %s started before %s was finished' % (task_id, predecessor))
    if mistakes == 0:
        print('precedence constraints: no task started before its predecessors were finished')


def main():
    arguments = read_arguments('Plots of a mission')
    folder = os.path.join(get_results_folder(), arguments.bag_name)
    if not os.path.isdir(folder):
        raise SystemExit('There is no run ' + folder)
    experiment = read_yaml(os.path.join(folder, 'experiment.yaml'))
    if 'tasks' not in experiment:
        raise SystemExit('This run has no tasks. Use plot_rendezvous or plot_formation.')
    tasks = read_tasks(experiment)
    planned, actual = read_mission(folder, get_herover_names(experiment))

    # With drive: false the robots stay where they are, so there is only a plan
    run = {'name': arguments.bag_name, 'folder': folder}
    plot_task_graph(run, tasks)
    plot_planned_schedule(run, planned)
    print('planned makespan: %.1f s' % get_makespan(planned))
    if not experiment['mission']['drive']:
        return

    run = read_run(arguments.bag_name)
    actual = keep_finished_tasks(actual)
    plot_comparison(run, planned, actual)
    plot_paths(run, tasks)
    plot_velocities(run)
    print('actual makespan:  %.1f s' % get_makespan(actual))
    print_times(tasks, planned, actual)
    check_precedence(tasks, actual)
    print('smallest distance between two robots: %.2f m' % smallest_distance(run, make_time_axis(run)).min())


if __name__ == '__main__':
    main()
