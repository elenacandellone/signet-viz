import igraph as ig
import matplotlib
import networkx as nx
import numpy as np
import pandas as pd
import pytest

import signet_viz as sv
from signet_viz import _repulsion

matplotlib.use('Agg')


@pytest.fixture
def graph():
    return sv.generate_signed_polarized_network(20, p_intra=0.5, p_inter=0.2, seed=1)


def make_igraph(n, edges, signs):
    g = ig.Graph(n)
    g.add_edges(edges)
    g.es['sign'] = signs
    return g


def to_networkx(g):
    G = nx.Graph()
    G.add_nodes_from(f'v{i}' for i in range(g.vcount()))
    G.add_edges_from((f'v{e.source}', f'v{e.target}', {'sign': e['sign']}) for e in g.es)
    return G


def to_graph_tool(g):
    gt = pytest.importorskip('graph_tool')
    T = gt.Graph(directed=False)
    T.add_vertex(g.vcount())
    signs = T.new_edge_property('int')
    for e in g.es:
        signs[T.add_edge(e.source, e.target)] = e['sign']
    return T, signs


# Layout

def test_groups_are_separated(graph):
    pos = sv.signed_spring_layout(graph)
    a, b = pos[:20], pos[20:]
    gap = np.linalg.norm(a.mean(axis=0) - b.mean(axis=0))
    assert gap > 2 * max(a.std(axis=0).max(), b.std(axis=0).max())


def test_positive_pair_closer_than_negative_pair():
    def distance(sign, **options):
        pos = sv.signed_spring_layout(make_igraph(2, [(0, 1)], [sign]), iterations=500, **options)
        return np.linalg.norm(pos[0] - pos[1])

    assert distance(1) < distance(-1)
    assert distance(-1, negative_strength=0) < distance(-1) < distance(-1, negative_strength=5)


def test_old_name_still_works():
    assert sv.signed_fruchterman_reingold is sv.signed_spring_layout


def test_networkx_matches_igraph(graph):
    pos = sv.signed_spring_layout(to_networkx(graph))
    assert list(pos) == [f'v{i}' for i in range(40)]
    np.testing.assert_allclose(list(pos.values()), sv.signed_spring_layout(graph), atol=1e-6)


@pytest.mark.parametrize('kind', [nx.DiGraph, nx.MultiGraph, nx.MultiDiGraph])
def test_other_networkx_graphs(graph, kind):
    assert len(sv.signed_spring_layout(kind(to_networkx(graph)))) == 40


def test_graph_tool_matches_igraph(graph):
    T, signs = to_graph_tool(graph)
    expected = sv.signed_spring_layout(graph)
    np.testing.assert_allclose(sv.signed_spring_layout(T, sign=signs).get_2d_array([0, 1]).T, expected, atol=1e-6)
    T.edge_properties['sign'] = signs
    np.testing.assert_allclose(sv.signed_spring_layout(T).get_2d_array([0, 1]).T, expected, atol=1e-6)


def test_graph_tool_filtered_graph(graph):
    T, signs = to_graph_tool(graph)
    import graph_tool as gt
    keep = T.new_vertex_property('bool', val=True)
    keep[3] = False
    view = gt.GraphView(T, vfilt=keep)
    pos = sv.signed_spring_layout(view, sign=signs)
    assert all(len(pos[v]) == 2 for v in view.vertices())


def test_custom_sign_name(graph):
    expected = sv.signed_spring_layout(graph)
    graph.es['weight'] = graph.es['sign']
    del graph.es['sign']
    np.testing.assert_array_equal(sv.signed_spring_layout(graph, sign='weight'), expected)


def test_rejects_other_objects():
    with pytest.raises(TypeError, match='igraph, networkx or graph-tool'):
        sv.signed_spring_layout([1, 2])


@pytest.mark.parametrize('g', [
    ig.Graph(),
    ig.Graph(1),
    make_igraph(5, [(0, 1), (1, 2), (2, 2), (3, 4)], [1, 1, 1, -1]),  # self-loop
])
def test_edge_cases_give_finite_positions(g):
    pos = sv.signed_spring_layout(g)
    assert pos.shape == (g.vcount(), 2)
    assert np.isfinite(pos).all()


def test_separate_pairs_do_not_drift_to_the_boundary():
    g = make_igraph(60, [(i, i + 1) for i in range(0, 60, 2)], [1] * 30)
    assert np.linalg.norm(sv.signed_spring_layout(g), axis=1).max() < 49


def test_global_random_state_is_untouched(graph):
    np.random.seed(5)
    expected = np.random.rand()
    np.random.seed(5)
    sv.signed_spring_layout(graph)
    assert np.random.rand() == expected


def test_repulsion_in_parts_matches_whole(monkeypatch):
    pos = np.random.default_rng(0).random((50, 2))
    whole = _repulsion._repulsion_numpy(pos, 0.5)
    monkeypatch.setattr(_repulsion, '_MAX_PAIRS', 350)
    np.testing.assert_allclose(_repulsion._repulsion_numpy(pos, 0.5), whole)


def test_numba_matches_numpy():
    pytest.importorskip('numba')
    pos = np.random.default_rng(0).random((600, 2))
    np.testing.assert_allclose(_repulsion._repulsion_numba(pos, 0.5), _repulsion._repulsion_numpy(pos, 0.5), rtol=1e-6)


# Importing and generating networks

def test_mickey_edges_are_counted_once():
    edgelist = sv.edgelist_from_adjacency_matrix(sv.load_mickey())
    assert len(edgelist) == 42
    g = sv.graph_from_edgelist(edgelist)
    assert g.vcount() == 11
    assert set(g.es['sign']) == {-1, 1}


def test_blank_cells_are_not_edges():
    names = list('abc')
    df = pd.DataFrame([[0, 1, np.nan], [1, 0, -1], [np.nan, -1, 0]], index=names, columns=names)
    edgelist = sv.edgelist_from_adjacency_matrix(df)
    assert edgelist.values.tolist() == [['a', 'b', 1], ['b', 'c', -1]]


def test_asymmetric_matrix_keeps_all_edges():
    df = pd.DataFrame([[0, 0], [-1, 0]], index=list('ab'), columns=list('ab'))
    assert sv.edgelist_from_adjacency_matrix(df).values.tolist() == [['b', 'a', -1]]


def test_generator():
    g = sv.generate_signed_polarized_network(5, p_intra=1, p_inter=1)
    assert (g.vcount(), g.ecount()) == (10, 45)
    assert all((e['sign'] > 0) == ((e.source < 5) == (e.target < 5)) for e in g.es)
    a, b = (sv.generate_signed_polarized_network(10, seed=3).get_edgelist() for _ in range(2))
    assert a == b


# Drawing

@pytest.mark.parametrize('convert', [lambda g: g, to_networkx])
def test_draw(graph, convert):
    from matplotlib.figure import Figure
    g = convert(graph)
    for options in ({}, {'labels': True}, {'pos': sv.signed_spring_layout(g), 'labels': ['x'] * 40}):
        ax = sv.draw(g, ax=Figure().subplots(), **options)
        negative, positive = ax.collections[:2]
        assert len(negative.get_segments()) == graph.es['sign'].count(-1)
        assert len(positive.get_segments()) == graph.es['sign'].count(1)
        assert len(ax.texts) == (40 if options.get('labels') else 0)


def test_draw_graph_tool(graph):
    from matplotlib.figure import Figure
    T, signs = to_graph_tool(graph)
    ax = sv.draw(T, sv.signed_spring_layout(T, sign=signs), sign=signs, ax=Figure().subplots())
    assert len(ax.collections[0].get_segments()) == graph.es['sign'].count(-1)
