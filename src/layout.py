import igraph as ig
import numpy as np
import matplotlib.pyplot as plt

def _read_graph(graph, sign):
    """Return (nodes, edges, signs, to_native) for an igraph, networkx or graph-tool graph.

    `edges` holds positions in `nodes`; `to_native` converts an array of
    coordinates to the format the library's own drawing functions expect.
    """
    if hasattr(graph, 'vs') and hasattr(graph, 'es'):  # igraph
        nodes = range(graph.vcount())
        edges, signs = graph.get_edgelist(), graph.es[sign] if graph.ecount() else []
        to_native = lambda pos: pos
    elif hasattr(graph, 'get_vertices') and hasattr(graph, 'edge_properties'):  # graph-tool
        nodes = [int(v) for v in graph.get_vertices()]
        # A property map can be given directly, or the name of an internal one
        values = graph.edge_properties[sign] if isinstance(sign, str) else sign
        edges, signs = [], []
        for e in graph.edges():
            edges.append((int(e.source()), int(e.target())))
            signs.append(values[e])

        def to_native(pos):
            prop = graph.new_vertex_property('vector<double>')
            for v, xy in zip(nodes, pos):
                prop[graph.vertex(v)] = xy
            return prop
    elif hasattr(graph, 'nodes') and hasattr(graph, 'edges'):  # networkx
        nodes = list(graph.nodes())
        edges, signs = [], []
        for u, v, data in graph.edges(data=True):
            edges.append((u, v))
            signs.append(data[sign])
        to_native = lambda pos: dict(zip(nodes, pos))
    else:
        raise TypeError(f'Expected an igraph, networkx or graph-tool graph, got {type(graph).__name__}')

    index = {v: i for i, v in enumerate(nodes)}
    edges = np.array([(index[u], index[v]) for u, v in edges], dtype=int).reshape(-1, 2)
    return nodes, edges, np.array(signs, dtype=float), to_native

def signed_fruchterman_reingold(graph, iterations=100, area=100.0, t=1.0, cooling_factor=0.99, radius=50.0, seed=42, gravity=0.3, sign='sign'):
    """Force-directed layout for signed graphs from igraph, networkx or graph-tool.

    All nodes repel each other; positive edges attract and negative edges add
    extra repulsion. `gravity` pulls nodes towards the centre, so that groups
    without positive ties between them settle instead of drifting apart
    (0 disables it). Self-loops have no effect on the layout.

    `sign` is the name of the edge attribute holding the signs (for graph-tool,
    an internal edge property name or an edge property map).

    Returns the positions in the format each library draws with: an array for
    igraph, a {node: position} dict for networkx, and a vertex property map for
    graph-tool.
    """
    nodes, edges, signs, to_native = _read_graph(graph, sign)
    n = len(nodes)
    if n == 0:
        return to_native(np.zeros((0, 2)))

    # Local generator: does not touch NumPy's global random state
    rng = np.random.RandomState(seed)
    side = np.sqrt(area)
    pos = rng.rand(n, 2) * side - side / 2
    k = np.sqrt(area / n)
    eps = 1e-9  # avoids division by zero

    not_loop = edges[:, 0] != edges[:, 1]
    positive, negative = edges[(signs > 0) & not_loop], edges[(signs < 0) & not_loop]

    def add_edge_forces(displacement, pairs, magnitude):
        # magnitude(distance) > 0 pushes the endpoints apart, < 0 pulls them together
        source, target = pairs.T
        delta = pos[source] - pos[target]
        distance = np.maximum(np.linalg.norm(delta, axis=1, keepdims=True), eps)
        force = (delta / distance) * magnitude(distance)
        np.add.at(displacement, source, force)
        np.add.at(displacement, target, -force)

    for _ in range(iterations):
        # Repulsion between all pairs of nodes
        dx = np.subtract.outer(pos[:, 0], pos[:, 0])
        dy = np.subtract.outer(pos[:, 1], pos[:, 1])
        weight = k ** 2 / np.maximum(dx * dx + dy * dy, eps ** 2)
        displacement = np.column_stack([np.einsum('ij,ij->i', weight, dx),
                                        np.einsum('ij,ij->i', weight, dy)])

        # Attraction along positive edges, extra repulsion along negative edges
        add_edge_forces(displacement, positive, lambda x: -(x ** 2) / k)
        add_edge_forces(displacement, negative, lambda x: (k ** 2) / x)

        # Pull towards the centre
        displacement -= gravity * pos

        # Limit displacement to the temperature t and update positions
        norm = np.maximum(np.linalg.norm(displacement, axis=1, keepdims=True), eps)
        pos += (displacement / norm) * np.minimum(norm, t)

        # Keep nodes within the given radius
        norm = np.maximum(np.linalg.norm(pos, axis=1, keepdims=True), eps)
        pos *= np.minimum(1, radius / norm)

        # Cool down
        t *= cooling_factor

    return to_native(pos)
