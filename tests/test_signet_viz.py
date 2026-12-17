import json
from pathlib import Path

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


def test_large_layout_is_the_same_with_and_without_numba(monkeypatch):
    pytest.importorskip('numba')
    g = sv.generate_signed_polarized_network(300, p_intra=0.05, p_inter=0.02, seed=1)
    with_numba = sv.signed_spring_layout(g, iterations=10)
    monkeypatch.setattr(_repulsion, 'numba', None)
    np.testing.assert_allclose(with_numba, sv.signed_spring_layout(g, iterations=10), atol=1e-6)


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


def test_draw_uses_the_current_axes(graph):
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots()
    assert sv.draw(graph, node_size=5, edge_width=1) is ax
    plt.close(fig)


def test_draw_graph_tool(graph):
    from matplotlib.figure import Figure
    T, signs = to_graph_tool(graph)
    ax = sv.draw(T, sv.signed_spring_layout(T, sign=signs), sign=signs, ax=Figure().subplots())
    assert len(ax.collections[0].get_segments()) == graph.es['sign'].count(-1)


# Nodes without positive edges

@pytest.fixture
def graph_with_outlier(graph):
    graph.add_vertex()
    graph.add_edges([(40, i) for i in range(0, 40, 2)], attributes={'sign': [-1] * 20})
    return graph


def test_pull_outliers(graph_with_outlier):
    before = sv.signed_spring_layout(graph_with_outlier)
    after = sv.signed_spring_layout(graph_with_outlier, pull_outliers=True)
    centre = before[:40].mean(axis=0)
    np.testing.assert_array_equal(after[:40], before[:40])  # the others stay where they were
    distance_before, distance_after = (np.linalg.norm(p[40] - centre) for p in (before, after))
    assert distance_after < distance_before
    assert distance_after > np.median(np.linalg.norm(after[:40] - centre, axis=1))
    np.testing.assert_allclose((after[40] - centre) / distance_after, (before[40] - centre) / distance_before)


@pytest.mark.parametrize('signs', [[1, 1], [-1, -1]])
def test_pull_outliers_does_nothing_if_all_nodes_are_alike(signs):
    g = make_igraph(3, [(0, 1), (1, 2)], signs)
    np.testing.assert_array_equal(sv.signed_spring_layout(g, pull_outliers=True), sv.signed_spring_layout(g))


@pytest.mark.parametrize('convert', [lambda g: g, to_networkx])
def test_hide_outliers(graph_with_outlier, convert):
    from matplotlib.figure import Figure
    old = graph_with_outlier
    # Put the outlier first, so that every later node changes position when it is hidden
    g = make_igraph(41, [((a + 1) % 41, (b + 1) % 41) for a, b in old.get_edgelist()], old.es['sign'])
    colors, sizes = ['green'] + ['black'] * 40, [99] + [5] * 40
    ax = sv.draw(convert(g), ax=Figure().subplots(), node_color=colors, node_size=sizes,
                 labels=['outlier'] + ['x'] * 40, hide_outliers=True)
    negative, positive, nodes = ax.collections
    assert len(nodes.get_offsets()) == 40
    assert set(nodes.get_sizes()) == {5}
    assert len(np.unique(nodes.get_facecolors(), axis=0)) == 1
    assert {text.get_text() for text in ax.texts} == {'x'}
    assert len(negative.get_segments()) == g.es['sign'].count(-1) - 20
    assert len(positive.get_segments()) == g.es['sign'].count(1)
    points = {tuple(p) for p in nodes.get_offsets()}
    assert all(tuple(end) in points for lines in (negative, positive) for s in lines.get_segments() for end in s)


# Input that used to give wrong results without an error

@pytest.mark.parametrize('signs, message', [
    ([1, None], '1 of 2 edges have no sign'),
    ([1, float('nan')], '1 of 2 edges have no sign'),
    ([True, False], 'True/False'),
    (['+', '-'], 'must be numbers'),
])
def test_unusable_signs(signs, message):
    g = make_igraph(3, [(0, 1), (1, 2)], signs)
    for graph in (g, to_networkx(g)):
        with pytest.raises(ValueError, match=message):
            sv.signed_spring_layout(graph)


def test_unusable_signs_graph_tool(graph):
    T, signs = to_graph_tool(graph)
    with pytest.raises(KeyError, match="no attribute 'sign'"):
        sv.signed_spring_layout(T)
    with pytest.raises(ValueError, match='True/False'):
        sv.signed_spring_layout(T, sign=signs.copy('bool'))


@pytest.mark.parametrize('g', [ig.Graph.Ring(4), nx.cycle_graph(4)])
def test_missing_sign_attribute(g):
    with pytest.raises(KeyError, match="no attribute 'sign'"):
        sv.signed_spring_layout(g)


def test_zero_sign_means_no_edge():
    with_zero = make_igraph(4, [(0, 1), (1, 2), (2, 3)], [1, 0, -1])
    without = make_igraph(4, [(0, 1), (2, 3)], [1, -1])
    np.testing.assert_array_equal(sv.signed_spring_layout(with_zero), sv.signed_spring_layout(without))


@pytest.mark.parametrize('options', [
    {'area': 0}, {'area': -1}, {'area': float('nan')}, {'radius': 0}, {'iterations': -1}, {'t': -1},
    {'cooling_factor': -1}, {'gravity': -1}, {'negative_strength': -1},
])
def test_invalid_parameters(graph, options):
    with pytest.raises(ValueError, match=next(iter(options))):
        sv.signed_spring_layout(graph, **options)


def test_matrix_with_numeric_names_read_from_csv(tmp_path):
    names = [1, 2, 3]
    pd.DataFrame([[0, 1, -1], [1, 0, 1], [-1, 1, 0]], index=names, columns=names).to_csv(tmp_path / 'm.csv')
    edgelist = sv.edgelist_from_adjacency_matrix(pd.read_csv(tmp_path / 'm.csv', index_col=0))
    assert edgelist.values.tolist() == [[1, 2, 1], [1, 3, -1], [2, 3, 1]]


def test_symmetric_matrix_with_columns_in_another_order():
    matrix = sv.load_mickey()
    shuffled = matrix[matrix.columns[::-1]]
    pd.testing.assert_frame_equal(sv.edgelist_from_adjacency_matrix(shuffled),
                                  sv.edgelist_from_adjacency_matrix(matrix))


def test_symmetric_matrix_with_rounding_errors():
    df = pd.DataFrame([[0, 0.3], [0.1 + 0.2, 0]], index=list('ab'), columns=list('ab'))
    assert len(sv.edgelist_from_adjacency_matrix(df)) == 1


def test_rectangular_matrix():
    df = pd.DataFrame([[1, 0, -1]], index=['a'], columns=list('xyz'))
    assert sv.edgelist_from_adjacency_matrix(df).values.tolist() == [['a', 'x', 1], ['a', 'z', -1]]


@pytest.mark.parametrize('df, message', [
    (pd.DataFrame([['', '+'], ['+', '']], index=list('ab'), columns=list('ab')), 'only numbers'),
    (pd.DataFrame([[0, 1], [1, 0]], index=list('aa'), columns=list('aa')), 'repeated'),
])
def test_unusable_matrix(df, message):
    with pytest.raises(ValueError, match=message):
        sv.edgelist_from_adjacency_matrix(df)


@pytest.mark.parametrize('columns', [
    {'source': ['a'], 'target': ['b'], 'sign': [-1]},
    {'sign': [-1], 'target': ['b'], 'source': ['a']},
    {'year': [1999], 'source': ['a'], 'target': ['b'], 'weight': [-1]},
    {'from': ['a'], 'to': ['b'], 'relation': [-1], 'year': [1999]},
])
def test_edge_list_columns(columns):
    g = sv.graph_from_edgelist(pd.DataFrame(columns))
    assert g.vs['name'] == ['a', 'b']
    assert g.es['sign'] == [-1]


@pytest.mark.parametrize('columns', [{'source': ['a'], 'target': ['b']}, {'from': ['a'], 'to': ['b']}])
def test_edge_list_without_signs(columns):
    with pytest.raises(ValueError, match='sign'):
        sv.graph_from_edgelist(pd.DataFrame(columns))


def test_generator_rejects_impossible_probabilities():
    with pytest.raises(ValueError, match='p_intra'):
        sv.generate_signed_polarized_network(5, p_intra=2)


def test_draw_rejects_wrong_number_of_positions(graph):
    with pytest.raises(ValueError, match='positions for 5 nodes'):
        sv.draw(graph, [[0, 0]] * 5)


@pytest.mark.parametrize('g', [ig.Graph(), ig.Graph(1), make_igraph(3, [(0, 1), (1, 2)], [-1, -1])])
def test_draw_small_graphs(g):
    from matplotlib.figure import Figure
    for hide in (False, True):
        sv.draw(g, ax=Figure().subplots(), hide_outliers=hide)


# Properties that should hold for any graph

@pytest.mark.parametrize('seed', range(10))
def test_random_graphs(seed):
    rng = np.random.default_rng(seed)
    n, m = rng.integers(2, 80), rng.integers(0, 300)
    g = make_igraph(int(n), rng.integers(0, n, (m, 2)).tolist(), rng.choice([-2.5, -1, 0, 1, 3], m).tolist())
    pos = sv.signed_spring_layout(g, seed=seed, pull_outliers=bool(seed % 2))
    assert pos.shape == (n, 2)
    assert np.isfinite(pos).all()
    assert np.linalg.norm(pos, axis=1).max() <= 50 + 1e-9
    np.testing.assert_array_equal(pos, sv.signed_spring_layout(g, seed=seed, pull_outliers=bool(seed % 2)))


def test_only_the_sign_of_the_weights_matters(graph):
    expected = sv.signed_spring_layout(graph)
    graph.es['sign'] = [7.5 * s for s in graph.es['sign']]
    np.testing.assert_array_equal(sv.signed_spring_layout(graph), expected)


def test_seed_changes_the_layout(graph):
    assert not np.allclose(sv.signed_spring_layout(graph, seed=1), sv.signed_spring_layout(graph, seed=2))


def test_input_graph_is_not_changed(graph):
    before = graph.copy()
    sv.signed_spring_layout(graph, pull_outliers=True)
    assert graph.get_edgelist() == before.get_edgelist()
    assert graph.es['sign'] == before.es['sign']
    assert graph.attributes() == before.attributes() and graph.vs.attributes() == before.vs.attributes()


@pytest.mark.parametrize('p_intra, p_inter', [(0.8, 0.2), (0.3, 0.3), (0.15, 0.1)])
@pytest.mark.parametrize('seed', range(3))
def test_recovers_planted_groups(p_intra, p_inter, seed):
    g = sv.generate_signed_polarized_network(40, p_intra, p_inter, seed=seed)
    pos = sv.signed_spring_layout(g, seed=seed)
    to_a, to_b = (np.linalg.norm(pos - pos[group].mean(axis=0), axis=1) for group in (slice(0, 40), slice(40, 80)))
    correct = np.where(np.arange(80) < 40, to_a < to_b, to_b < to_a)
    assert correct.mean() > 0.95


def test_version_is_the_same_everywhere():
    root = Path(__file__).parents[1]
    assert f'\nversion: {sv.__version__}\n' in (root / 'CITATION.cff').read_text(encoding='utf-8')
    assert json.loads((root / 'codemeta.json').read_text(encoding='utf-8'))['version'] == sv.__version__
