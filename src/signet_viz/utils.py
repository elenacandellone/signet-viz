"""Import, generate and load signed networks."""
from importlib.resources import files

import igraph as ig
import numpy as np
import pandas as pd


def generate_signed_polarized_network(num_nodes_per_community=10, p_intra=0.8, p_inter=0.2, seed=None):
    """Random igraph graph with two groups: positive edges within them, negative edges between them."""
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
    """Edge list (source, target, weight) from a square table of signed weights."""
    values = df.fillna(0).to_numpy()  # blank cells mean "no edge"
    if list(df.index) == list(df.columns) and (values == values.T).all():
        values = np.triu(values)  # symmetric matrix: list each edge only once
    source, target = np.where(values != 0)
    weights = values[source, target]
    return pd.DataFrame({
        'source': df.index[source],
        'target': df.columns[target],
        'weight': weights
    })


def graph_from_edgelist(edgelist: pd.DataFrame):
    """igraph graph from a table whose columns are source, target and sign, in that order."""
    return ig.Graph.TupleList(edgelist.itertuples(index=False), edge_attrs='sign')


def load_mickey():
    """Adjacency matrix of friendships and rivalries between Mickey Mouse characters."""
    with (files('signet_viz') / 'data' / 'mickey_and_friends.tsv').open() as f:
        return pd.read_csv(f, sep='\t', index_col=0)
