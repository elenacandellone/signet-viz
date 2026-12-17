"""Draw signed graphs with matplotlib."""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection

from ._graphs import read_graph
from .layout import signed_spring_layout


def draw(graph, pos=None, sign='sign', ax=None, positive_color='blue', negative_color='red', node_color='black',
         node_size=None, edge_width=None, alpha=0.5, labels=False):
    """Draw a signed graph from igraph, networkx or graph-tool; returns the matplotlib axes.

    `pos` is what `signed_spring_layout` returns, and is computed if not given.
    `node_color` is one colour, or one value per node. `labels` is True to use
    the node names, or a list with one label per node.
    """
    if pos is None:
        pos = signed_spring_layout(graph, sign=sign)
    nodes, edges, signs, _ = read_graph(graph, sign)
    if isinstance(pos, dict) or hasattr(pos, 'get_2d_array'):  # networkx, graph-tool
        pos = [pos[v] for v in nodes]
    xy = np.array([list(p) for p in pos], dtype=float).reshape(-1, 2)

    if ax is None:
        ax = plt.gca()
    if node_size is None:
        node_size = max(4, 300 / np.sqrt(max(len(nodes), 1)))
    if edge_width is None:
        edge_width = min(1.5, max(0.2, 15 / np.sqrt(max(len(edges), 1))))

    for selected, color in ((signs < 0, negative_color), (signs > 0, positive_color)):
        ax.add_collection(LineCollection(xy[edges[selected]], colors=color, linewidths=edge_width, alpha=alpha, zorder=1))
    ax.scatter(xy[:, 0], xy[:, 1], s=node_size, c=node_color, zorder=2)

    if labels is True:
        has_names = hasattr(graph, 'vs') and 'name' in graph.vs.attributes()
        labels = graph.vs['name'] if has_names else nodes
    if labels is not False and labels is not None:
        for point, label in zip(xy, labels):
            ax.annotate(str(label), point, xytext=(4, 4), textcoords='offset points', fontsize=8, zorder=3)

    ax.set_aspect('equal')
    ax.margins(0.05)
    ax.axis('off')
    return ax
