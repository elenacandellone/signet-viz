"""Test how well the layout separates groups that are known in advance.

Each network has two groups. A pair of nodes in the same group is linked with
probability p_intra, and a pair in different groups with probability p_inter.
Edges are positive within groups and negative between them, except for a share
`noise` of edges whose sign is flipped.

The score is the share of nodes whose position is closer to the centre of their
own group than to the centre of the other one: 1 is perfect and about 0.5 is
chance. (Slightly above 0.5, because a node counts towards its own centre.)

The signed layout is compared with the same layout ignoring negative edges, and
with igraph's Fruchterman-Reingold layout treating all edges as positive.

Run: python validation/validate.py   (writes validation/results.csv)
"""
import random
from pathlib import Path

import igraph as ig
import numpy as np
import pandas as pd

import signet_viz as sv

NODES_PER_GROUP = 50
REPEATS = 20
NETWORKS = {  # name: (p_intra, p_inter)
    'dense': (0.5, 0.2),
    'sparse': (0.12, 0.08),
    'very sparse': (0.06, 0.04),
    'mostly negative': (0.06, 0.3),
    'only negative': (0.0, 0.3),
}
NOISE = [0, 0.1, 0.2]


def score(pos):
    n = NODES_PER_GROUP
    own = np.arange(2 * n) // n
    centres = np.array([pos[own == group].mean(axis=0) for group in (0, 1)])
    distance = np.linalg.norm(pos[:, None] - centres[None], axis=2)
    return (distance.argmin(axis=1) == own).mean()


def unsigned_layout(g, seed):
    random.seed(seed)
    ig.set_random_number_generator(random)
    return np.array(g.layout_fruchterman_reingold().coords)


LAYOUTS = {
    'signed': lambda g, seed: sv.signed_spring_layout(g, seed=seed),
    'signed, negative_strength=10': lambda g, seed: sv.signed_spring_layout(g, seed=seed, negative_strength=10),
    'negative edges ignored': lambda g, seed: sv.signed_spring_layout(g, seed=seed, negative_strength=0),
    'signs ignored (igraph)': unsigned_layout,
}

if __name__ == '__main__':
    rows = []
    for network, (p_intra, p_inter) in NETWORKS.items():
        for noise in NOISE:
            for seed in range(REPEATS):
                g = sv.generate_signed_polarized_network(NODES_PER_GROUP, p_intra, p_inter, seed=seed)
                flip = np.random.default_rng(seed).random(g.ecount()) < noise
                g.es['sign'] = np.where(flip, -1, 1) * np.array(g.es['sign'])
                for layout, function in LAYOUTS.items():
                    rows.append((network, noise, layout, score(function(g, seed))))
    results = pd.DataFrame(rows, columns=['network', 'noise', 'layout', 'score'])
    summary = results.groupby(['network', 'noise', 'layout'], sort=False)['score'].agg(['mean', 'std']).round(2)
    summary.to_csv(Path(__file__).with_name('results.csv'))
    print(summary['mean'].unstack('layout')[list(LAYOUTS)].to_string())
