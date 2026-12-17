"""Read graphs from igraph, networkx and graph-tool in a common format."""
import numpy as np


def has_positive_edge(n, edges, signs):
    """For each of the n nodes, whether it has a positive edge to another node."""
    mask = np.zeros(n, dtype=bool)
    mask[edges[(signs > 0) & (edges[:, 0] != edges[:, 1])]] = True
    return mask


def read_graph(graph, sign):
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
