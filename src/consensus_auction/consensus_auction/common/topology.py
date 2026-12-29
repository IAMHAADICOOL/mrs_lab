# The communication topology as a directed graph, with the networkx package (tip 6).
#
# An edge  herover_1 -> herover_2  means: herover_1 talks, herover_2 hears it.
# So information flows along the arrow, and a_21 = 1 in the adjacency matrix.

import networkx
import numpy


def build_topology(experiment):
    """Reads 'hears' of every robot in the experiment file and makes the graph."""
    graph = networkx.DiGraph()
    for name in experiment['robots']:
        graph.add_node(name)
    for name in experiment['robots']:
        for heard_name in experiment['robots'][name].get('hears', []):
            graph.add_edge(heard_name, name)
    return graph


def has_spanning_tree(graph):
    """True if there is a robot whose information reaches all other robots.
    Without it the robots cannot agree on one meeting point."""
    number_of_robots = graph.number_of_nodes()
    for root in graph.nodes:
        reached = networkx.descendants(graph, root)
        if len(reached) == number_of_robots - 1:
            return True
    return False


def is_balanced(graph):
    """True if every robot hears as many robots as it is heard by."""
    for name in graph.nodes:
        if graph.in_degree(name) != graph.out_degree(name):
            return False
    return True


def compute_robot_weights(graph):
    """How much the start position of every robot counts for the meeting point.

    The consensus is  dx/dt = -L x , with the Laplacian  L = D - A.
    There is one row vector w with  w L = 0  (left eigenvector of the eigenvalue 0).
    Then  w x  never changes, so the robots meet at the weighted average  sum(w_i * x_i(0)).
    For a balanced graph all weights are 1/n: the robots meet at the centroid.

    Returns a dictionary name -> weight, or None without a spanning tree."""
    if not has_spanning_tree(graph):
        return None

    names = list(graph.nodes)
    # networkx writes an edge j -> i at [j][i]. We want a_ij (i hears j), so transpose it.
    adjacency = networkx.to_numpy_array(graph, nodelist=names).T
    degree = numpy.diag(adjacency.sum(axis=1))
    laplacian = degree - adjacency

    # The left eigenvectors of L are the normal eigenvectors of L transposed
    eigenvalues, eigenvectors = numpy.linalg.eig(laplacian.T)
    index = numpy.argmin(abs(eigenvalues))
    vector = eigenvectors[:, index].real
    vector = vector / vector.sum()

    weights = {}
    for k in range(len(names)):
        weights[names[k]] = float(vector[k])
    return weights
