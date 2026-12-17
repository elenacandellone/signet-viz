# signet-viz: signed force-directed layout
[![Tests](https://github.com/elenacandellone/signet-viz/actions/workflows/tests.yml/badge.svg)](https://github.com/elenacandellone/signet-viz/actions/workflows/tests.yml)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25341910.svg)](https://doi.org/10.5281/zenodo.25341910)

Based on the world-famous Fruchterman-Reingold algorithm for network visualization, this (naive) adaptation for signed networks considers <span style="color:blue">attractive</span> forces for <span style="color:blue">positive</span> edges and <span style="color:red">repulsive</span> forces for <span style="color:red">negative</span> edges. This approach helps visualize the structural relationships and tensions within the network, highlighting both cohesion and division among communities.

## Installation

```
pip install signet-viz
```

For networks with thousands of nodes, install it with [Numba](https://numba.pydata.org), which makes the layout much faster:

```
pip install "signet-viz[fast]"
```

To get the newest, unreleased version from GitHub instead:

```
pip install git+https://github.com/elenacandellone/signet-viz.git
```

## Usage

```python
import signet_viz as sv

g = sv.generate_signed_polarized_network(num_nodes_per_community=50)
pos = sv.signed_spring_layout(g)
sv.draw(g, pos)
```

See `viz.ipynb` for more examples, including how to use your own adjacency matrix or edge list, and real networks with factions. To run it, also install Jupyter (`pip install notebook`).

### igraph, networkx and graph-tool

`signed_spring_layout` and `draw` accept graphs from any of the three libraries. Edges need a `sign` attribute (use `sign='other_name'` if yours is called something else); only whether it is above or below zero matters.

The positions also work with each library's own drawing functions:

```python
# igraph
ig.plot(g, layout=sv.signed_spring_layout(g))

# networkx
nx.draw(G, pos=sv.signed_spring_layout(G))

# graph-tool: an internal edge property called 'sign', or any edge property map
graph_draw(g, pos=sv.signed_spring_layout(g, sign=my_signs))
```

igraph and networkx are installed with the package. graph-tool is optional and not on PyPI (see its [installation instructions](https://graph-tool.skewed.de/installation.html)).

### Adjusting the layout

- `negative_strength` (default 1) sets how strongly negative edges push nodes apart; 0 ignores them. Try 10 if the groups show mainly in the negative edges.
- `gravity` (default 0.3) is a weak pull towards the centre that keeps groups without positive edges between them from drifting apart; 0 turns it off.
- `iterations` (default 100) sets the number of steps.

Nodes without any positive edges end up far from the rest and can squash the picture. There are two ways around this:

```python
# Move them to just outside the other nodes
pos = sv.signed_spring_layout(g, pull_outliers=True)

# Or leave them, and their edges, out of the plot
sv.draw(g, hide_outliers=True)
```

`signed_spring_layout` was previously called `signed_fruchterman_reingold`; the old name still works.

## How well does it work?

`validation/validate.py` generates networks with two known groups and checks how many nodes end up nearest to their own group (1 is perfect, about 0.5 is chance). Averages over 20 networks of 100 nodes, where all edges agree with the groups:

| Network | Signed layout | With `negative_strength=10` | Negative edges ignored | Signs ignored (igraph) |
|---|---|---|---|---|
| Dense | 1.00 | 1.00 | 1.00 | 0.99 |
| Sparse | 1.00 | 1.00 | 1.00 | 0.60 |
| Very sparse | 0.97 | 0.99 | 0.96 | 0.58 |
| Mostly negative edges | 0.99 | 1.00 | 0.96 | 0.51 |
| Only negative edges | 0.66 | 0.90 | 0.55 | 0.49 |

[All results](https://github.com/elenacandellone/signet-viz/blob/main/validation/results.csv) include networks where 10% or 20% of the signs are flipped.

Keep in mind that:

- Positive edges do most of the work. If they already separate the groups, negative edges change little.
- When negative edges dominate, flipped signs quickly hide the groups: with 10% flipped, the score for mostly negative edges drops from 0.99 to 0.60.
- These are simple networks with two equal groups. Distances in a layout are a visual aid, not a measurement: use a community detection method to draw conclusions about groups.
- Only the sign of the weights is used, and the direction of edges is ignored.
- Every pair of nodes is compared, so the time grows with the square of the number of nodes. With Numba, about 6,000 nodes took 1.5 seconds and 82,000 nodes about 3 minutes on an 8-core Mac.

## Reproducibility

The starting positions come from `seed`, which is 42 by default, so the same input gives the same layout on the same computer. Rounding differences can grow during the layout, so other computers, library versions or edge orders can give slightly different positions. To be able to reproduce a figure exactly, save its positions, and report the signet-viz version (`signet_viz.__version__`), the seed and any other options you used.

## Data

- The Mickey and friends network is included in the package and [described here](https://github.com/elenacandellone/signet-viz/blob/main/src/signet_viz/data/README.md) (CC0).
- The notebook downloads the US Senate and House networks from [Netzschleuder](https://networks.skewed.de) and cites their authors. They are not part of this package.

## How to cite

Candellone, E. (2026). *signet-viz: force-directed layouts for signed networks*. Zenodo. https://doi.org/10.5281/zenodo.25341910

This DOI covers all versions. To cite the exact version you used, take its own DOI from the Zenodo page. You can also use the "Cite this repository" button on GitHub, or the details in [CITATION.cff](https://github.com/elenacandellone/signet-viz/blob/main/CITATION.cff). Please also cite Fruchterman and Reingold (1991), below.

## Development

See [CONTRIBUTING.md](https://github.com/elenacandellone/signet-viz/blob/main/CONTRIBUTING.md) for how to report problems or contribute, and [CHANGELOG.md](https://github.com/elenacandellone/signet-viz/blob/main/CHANGELOG.md) for what changed in each version.


```
git clone https://github.com/elenacandellone/signet-viz.git
cd signet-viz
pip install -e ".[test]"
pytest
```

## Reference

Fruchterman, T. M., & Reingold, E. M. (1991). Graph drawing by force‐directed placement. Software: Practice and experience, 21(11), 1129-1164. https://doi.org/10.1002/spe.4380211102

## Licence

The code is released under the [MIT licence](https://github.com/elenacandellone/signet-viz/blob/main/LICENSE), and the example data under [CC0](https://github.com/elenacandellone/signet-viz/blob/main/src/signet_viz/data/README.md).

An AI assistant (Claude) helped write the code, tests and documentation; Elena Candellone is responsible for the package.

## Contact
- Elena Candellone [e.candellone@uu.nl](mailto:e.candellone@uu.nl)
