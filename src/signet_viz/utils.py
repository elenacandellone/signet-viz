"""Import, generate and load signed networks."""
from importlib.resources import files

import igraph as ig
import numpy as np
import pandas as pd


def generate_signed_polarized_network(num_nodes_per_community=10, p_intra=0.8, p_inter=0.2, seed=None):
    """Random igraph graph with two groups: positive edges within them, negative edges between them."""
    for name, p in (('p_intra', p_intra), ('p_inter', p_inter)):
        if not 0 <= p <= 1:
            raise ValueError(f'{name} must be between 0 and 1, got {p}')
    rng = np.random.default_rng(seed)
    num_nodes = 2 * num_nodes_per_community
    source, target = np.triu_indices(num_nodes, 1)
    same_group = (source < num_nodes_per_community) == (target < num_nodes_per_community)
    keep = rng.random(len(source)) < np.where(same_group, p_intra, p_inter)

    g = ig.Graph(num_nodes)
    g.add_edges(np.column_stack([source, target])[keep].tolist())
    g.es['sign'] = np.where(same_group, 1, -1)[keep].tolist()
    return g


def edgelist_from_adjacency_matrix(df: pd.DataFrame):
    """Edge list (source, target, weight) from a table of signed weights.

    Blank cells and zeros mean "no edge", so nodes without any edges are not in
    the list. If the matrix is symmetric, each edge is listed once.
    """
    if not (df.index.is_unique and df.columns.is_unique):
        raise ValueError('The matrix has repeated row or column names')
    # Reading a file can turn numeric row names into numbers but leave column names as text
    labels = {str(label): label for label in df.index}
    same_labels = set(labels) == {str(label) for label in df.columns}
    if same_labels:
        df = df.set_axis([labels[str(label)] for label in df.columns], axis=1)[list(df.index)]

    values = df.fillna(0).to_numpy()
    if values.dtype == object:
        try:
            values = values.astype(float)
        except (TypeError, ValueError):
            raise ValueError('The matrix must contain only numbers and blank cells') from None
    if same_labels and np.allclose(values, values.T):
        values = np.triu(values)
    source, target = np.where(values != 0)
    weights = values[source, target]
    return pd.DataFrame({
        'source': df.index[source],
        'target': df.columns[target],
        'weight': weights
    })


def graph_from_edgelist(edgelist: pd.DataFrame):
    """igraph graph from a table of edges, with the signs as edge attribute 'sign'.

    Uses the columns called source, target and sign (or weight) if they exist,
    and the first three columns, in that order, if not.
    """
    if {'source', 'target'} <= set(edgelist.columns):
        sign = next((name for name in ('sign', 'weight') if name in edgelist.columns), None)
        if sign is None:
            raise ValueError("The edge list needs a column called 'sign' or 'weight'")
        edgelist = edgelist[['source', 'target', sign]]
    elif len(edgelist.columns) < 3:
        raise ValueError('The edge list needs three columns: source, target and sign')
    return ig.Graph.TupleList(edgelist.iloc[:, :3].itertuples(index=False), edge_attrs='sign')


def load_mickey():
    """Adjacency matrix of friendships and rivalries between Mickey Mouse characters."""
    with (files('signet_viz') / 'data' / 'mickey_and_friends.tsv').open(encoding='utf-8') as f:
        return pd.read_csv(f, sep='\t', index_col=0)
