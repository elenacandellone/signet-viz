"""Signed force-directed layout."""
import numpy as np

from ._graphs import has_positive_edge, read_graph
from ._repulsion import EPS, repulsion


def _pull_in(pos, outliers):
    """Move outliers that are far away to a circle just outside the other nodes."""
    if outliers.all() or not outliers.any():
        return pos
    centre = pos[~outliers].mean(axis=0)
    offset = pos - centre
    distance = np.linalg.norm(offset, axis=1)
    # A percentile, so that a few other distant nodes don't make the circle huge
    limit = 1.25 * np.percentile(distance[~outliers], 95)
    far = outliers & (distance > limit)
    pos = pos.copy()
    pos[far] = centre + offset[far] / distance[far, None] * limit
    return pos


def signed_spring_layout(graph, iterations=100, area=100.0, t=1.0, cooling_factor=0.99, radius=50.0, seed=42,
                         gravity=0.3, sign='sign', negative_strength=1.0, pull_outliers=False):
    """Fruchterman-Reingold layout for signed graphs from igraph, networkx or graph-tool.

    All nodes repel each other; positive edges attract and negative edges add
    extra repulsion. Self-loops have no effect.

    Parameters
    ----------
    graph : igraph, networkx or graph-tool graph
    iterations : number of steps
    area : sets the scale of the layout, together with the number of nodes
    t : largest distance a node can move in the first step
    cooling_factor : `t` is multiplied by this after every step
    radius : nodes are kept within this distance of the centre
    seed : seed for the starting positions; None gives a different layout every time
    gravity : pull towards the centre, so that groups without positive ties
        between them settle instead of drifting apart (0 disables it)
    sign : name of the edge attribute holding the signs; only whether it is
        above or below zero matters, and edges with sign 0 are ignored. For graph-tool, an internal edge property
        name or an edge property map
    negative_strength : multiplies the extra repulsion along negative edges
        (0 ignores them)
    pull_outliers : nodes without positive edges end up far from the rest; True
        moves them to a circle just outside the other nodes, keeping their direction

    Returns
    -------
    Positions in the format each library draws with: an array for igraph, a
    {node: position} dict for networkx, a vertex property map for graph-tool.
    """
    for name, value in (('area', area), ('radius', radius)):
        if not value > 0:
            raise ValueError(f'{name} must be above 0, got {value}')
    for name, value in (('iterations', iterations), ('t', t), ('cooling_factor', cooling_factor),
                        ('gravity', gravity), ('negative_strength', negative_strength)):
        if not value >= 0:
            raise ValueError(f'{name} must be 0 or more, got {value}')

    nodes, edges, signs, to_native = read_graph(graph, sign)
    n = len(nodes)
    if n == 0:
        return to_native(np.zeros((0, 2)))

    # Local generator: does not touch NumPy's global random state
    rng = np.random.RandomState(seed)
    side = np.sqrt(area)
    pos = rng.rand(n, 2) * side - side / 2
    k = np.sqrt(area / n)

    not_loop = edges[:, 0] != edges[:, 1]
    positive, negative = edges[(signs > 0) & not_loop], edges[(signs < 0) & not_loop]

    def add_edge_forces(displacement, pairs, magnitude):
        # magnitude(distance) > 0 pushes the endpoints apart, < 0 pulls them together
        source, target = pairs.T
        delta = pos[source] - pos[target]
        distance = np.maximum(np.linalg.norm(delta, axis=1, keepdims=True), EPS)
        force = (delta / distance) * magnitude(distance)
        np.add.at(displacement, source, force)
        np.add.at(displacement, target, -force)

    for _ in range(iterations):
        displacement = repulsion(pos, k)
        add_edge_forces(displacement, positive, lambda x: -(x ** 2) / k)
        add_edge_forces(displacement, negative, lambda x: negative_strength * (k ** 2) / x)
        displacement -= gravity * pos

        # Limit displacement to the temperature t and update positions
        norm = np.maximum(np.linalg.norm(displacement, axis=1, keepdims=True), EPS)
        pos += (displacement / norm) * np.minimum(norm, t)

        # Keep nodes within the given radius
        norm = np.maximum(np.linalg.norm(pos, axis=1, keepdims=True), EPS)
        pos *= np.minimum(1, radius / norm)

        # Cool down
        t *= cooling_factor

    if pull_outliers:
        pos = _pull_in(pos, ~has_positive_edge(n, edges, signs))
    return to_native(pos)


signed_fruchterman_reingold = signed_spring_layout  # original name
