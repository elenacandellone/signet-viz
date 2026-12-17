"""Draw signed graphs with matplotlib."""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.colors import is_color_like

from ._graphs import has_positive_edge, read_graph
from .layout import signed_spring_layout


def draw(graph, pos=None, sign='sign', ax=None, positive_color='blue', negative_color='red', node_color='black',
         node_size=None, edge_width=None, alpha=0.5, labels=False, hide_outliers=False):
    """Draw a signed graph from igraph, networkx or graph-tool; returns the matplotlib axes.

    `pos` is what `signed_spring_layout` returns, and is computed if not given.
    `node_color` is one colour, or one value per node. `labels` is True to use
    the node names, or a list with one label per node. `hide_outliers` leaves out
    nodes without positive edges, together with their edges.
    """
    if pos is None:
        pos = signed_spring_layout(graph, sign=sign)
    nodes, edges, signs, _ = read_graph(graph, sign)
    if isinstance(pos, dict) or hasattr(pos, 'get_2d_array'):  # networkx, graph-tool
        pos = [pos[v] for v in nodes]
    xy = np.array([list(p) for p in pos], dtype=float).reshape(-1, 2)
    if len(xy) != len(nodes):
        raise ValueError(f'Got positions for {len(xy)} nodes, but the graph has {len(nodes)}')

    if labels is True:
        has_names = hasattr(graph, 'vs') and 'name' in graph.vs.attributes()
        labels = graph.vs['name'] if has_names else nodes
    elif labels is False or labels is None:
        labels = [''] * len(nodes)

    if hide_outliers:
        keep = has_positive_edge(len(nodes), edges, signs)
        shown = keep[edges].all(axis=1)
        signs = signs[shown]
        edges = (np.cumsum(keep) - 1)[edges[shown]]  # positions among the kept nodes
        if not is_color_like(node_color):
            node_color = [color for color, kept in zip(node_color, keep) if kept]
        if np.ndim(node_size) == 1:
            node_size = np.asarray(node_size)[keep]
        labels = [label for label, kept in zip(labels, keep) if kept]
        xy = xy[keep]

    if ax is None:
        ax = plt.gca()
    if node_size is None:
        node_size = max(4, 300 / np.sqrt(max(len(xy), 1)))
    if edge_width is None:
        edge_width = min(1.5, max(0.2, 15 / np.sqrt(max(len(edges), 1))))

    for selected, color in ((signs < 0, negative_color), (signs > 0, positive_color)):
        ax.add_collection(LineCollection(xy[edges[selected]], colors=color, linewidths=edge_width, alpha=alpha, zorder=1))
    ax.scatter(xy[:, 0], xy[:, 1], s=node_size, c=node_color, zorder=2)

    for point, label in zip(xy, labels):
        if label != '':
            ax.annotate(str(label), point, xytext=(4, 4), textcoords='offset points', fontsize=8, zorder=3)

    ax.set_aspect('equal')
    ax.margins(0.05)
    ax.axis('off')
    return ax
