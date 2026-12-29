# The tasks of a mission, and their precedence constraints as a graph (networkx, tip 6).
#
# In the experiment file:
#   tasks:
#     T1: {location: [1.0, 4.0], duration: 5}
#     T7: {location: [2.0, 3.5], duration: 15, robots: 2, formation: line_horizontal, size: 0.8, after: [T1, T2]}

import networkx

from consensus_auction_msgs.msg import Task


def read_tasks(experiment):
    """Makes one Task message for every task in the experiment file.
    Returns a dictionary: name of the task -> Task message"""
    tasks = {}
    for task_id in experiment['tasks']:
        settings = experiment['tasks'][task_id]
        task = Task()
        task.task_id = task_id
        task.x = float(settings['location'][0])
        task.y = float(settings['location'][1])
        task.duration = float(settings['duration'])
        task.robots_needed = settings.get('robots', 1)
        task.formation = settings.get('formation', '')
        task.formation_size = float(settings.get('size', 0.0))
        task.predecessors = settings.get('after', [])
        task.latest_finish = -1.0      # no limit (only used in assignment 5)
        tasks[task_id] = task
    return tasks


def build_task_graph(tasks):
    """Every task is a node. An edge T1 -> T7 means: T1 must be finished before T7 starts."""
    graph = networkx.DiGraph()
    for task_id in tasks:
        graph.add_node(task_id)
    for task_id in tasks:
        for predecessor in tasks[task_id].predecessors:
            graph.add_edge(predecessor, task_id)
    return graph


def check_tasks(tasks, graph, number_of_robots):
    """Finds mistakes in the experiment file before the auction starts."""
    for task_id in graph.nodes:
        if task_id not in tasks:
            raise ValueError('A task is after ' + task_id + ', but there is no task ' + task_id)
    if not networkx.is_directed_acyclic_graph(graph):
        raise ValueError('The tasks wait for each other in a circle: '
                         + str(networkx.find_cycle(graph)))
    for task in tasks.values():
        if task.robots_needed > number_of_robots:
            raise ValueError(task.task_id + ' needs ' + str(task.robots_needed) + ' robots, but there are only '
                             + str(number_of_robots))
        if task.robots_needed > 1 and task.formation == '':
            raise ValueError(task.task_id + ' needs more than one robot, so it needs a formation')


def find_free_tasks(graph):
    """free(T) of the lab sheet: all tasks without a predecessor in this graph.
    The in-degree of a node is the number of arrows that point to it."""
    free_tasks = []
    for task_id in graph.nodes:
        if graph.in_degree(task_id) == 0:
            free_tasks.append(task_id)
    return free_tasks


def remove_tasks(graph, task_ids):
    """Returns a smaller copy of the graph. The arrows of the removed tasks disappear too."""
    smaller_graph = graph.copy()
    smaller_graph.remove_nodes_from(task_ids)
    return smaller_graph


def make_task_sets(graph):
    """The three sets of the lab sheet, for all tasks that are still in the graph:
        T_F = free(T)          they can be sold now
        T_L = free(T \\ T_F)    the next layer, free when T_F is done
        T_H = all others       hidden"""
    free_tasks = find_free_tasks(graph)
    graph_without_free = remove_tasks(graph, free_tasks)
    next_tasks = find_free_tasks(graph_without_free)
    graph_of_hidden = remove_tasks(graph_without_free, next_tasks)
    hidden_tasks = list(graph_of_hidden.nodes)
    return free_tasks, next_tasks, hidden_tasks


def find_layers(graph):
    """All layers, one after the other. Only used for the picture of the graph.
    The auction itself doesn't use it"""
    layers = []
    while graph.number_of_nodes() > 0:
        free_tasks = find_free_tasks(graph)
        layers.append(free_tasks)
        graph = remove_tasks(graph, free_tasks)
    return layers
