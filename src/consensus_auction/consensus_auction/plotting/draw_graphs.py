# Draws the communication topology, and the graph of the tasks, with networkx.

import networkx

from consensus_auction.a3_auction.task_graph import find_layers
from consensus_auction.plotting.read_run import DARK, GRAY, ROBOT_COLORS, short_name


def draw_topology(axis, graph, weights):
    """An arrow from A to B means: B hears A."""
    places = networkx.circular_layout(graph)
    colors = []
    labels = {}
    for name in graph.nodes:
        colors.append(ROBOT_COLORS[name])
        labels[name] = short_name(name)
        if weights is not None:
            labels[name] = labels[name] + '\n%.2f' % abs(weights[name])
    networkx.draw_networkx(graph, places, ax=axis, node_color=colors, labels=labels, node_size=1500,
                           font_size=9, edge_color=GRAY, arrowsize=18, width=1.4,
                           connectionstyle='arc3,rad=0.12', font_color=DARK)
    if weights is not None:
        title = 'Topology (with the weight of every robot)'
    else:
        title = 'Topology'
    axis.set_title(title, loc='left')
    axis.margins(0.25)
    axis.axis('off')


def draw_task_graph(axis, graph, tasks):
    """Every column is one layer of the auction. An arrow from T1 to T7 means: T1 must be finished
    before T7 starts. A blue circle is an MR task."""
    layers = find_layers(graph)
    places = {}
    longest_layer = max(len(layer) for layer in layers)
    for column in range(len(layers)):
        for row in range(len(layers[column])):
            # The middle of every column is at y = 0
            middle = (len(layers[column]) - 1) / 2.0
            places[layers[column][row]] = (column, middle - row)
        axis.text(column, longest_layer / 2.0 + 0.2, 'layer ' + str(column + 1), ha='center', color=GRAY)

    colors = []
    labels = {}
    for task_id in graph.nodes:
        labels[task_id] = task_id
        if tasks[task_id].robots_needed > 1:
            labels[task_id] = task_id + '\n' + str(tasks[task_id].robots_needed) + ' robots'
            colors.append('#c9dbf5')
        else:
            colors.append('#efefef')
    networkx.draw_networkx(graph, places, ax=axis, node_color=colors, labels=labels, node_size=1900,
                           font_size=9, edge_color=GRAY, edgecolors=GRAY, arrowsize=16, width=1.3, font_color=DARK)
    axis.set_title('The tasks and their precedence constraints', loc='left')
    axis.margins(0.15)
    axis.axis('off')
