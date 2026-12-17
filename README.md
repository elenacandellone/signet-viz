# signet-viz: signed force-directed layout
Based on the world-famous Fruchterman-Reingold algorithm for network visualization, this (naive) adaptation for signed networks considers <span style="color:blue">attractive</span> forces for <span style="color:blue">positive</span> edges and <span style="color:red">repulsive</span> forces for <span style="color:red">negative</span> edges. This approach helps visualize the structural relationships and tensions within the network, highlighting both cohesion and division among communities.

## Installation

```
pip install git+https://github.com/elenacandellone/signet-viz.git
```

For networks with thousands of nodes, install it with [Numba](https://numba.pydata.org), which makes the layout much faster:

```
pip install "signet-viz[fast] @ git+https://github.com/elenacandellone/signet-viz.git"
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

- `negative_strength` (default 1) sets how strongly negative edges push nodes apart; 0 ignores them.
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

## Development

```
git clone https://github.com/elenacandellone/signet-viz.git
cd signet-viz
pip install -e ".[test]"
pytest
```

## Reference

Fruchterman, T. M., & Reingold, E. M. (1991). Graph drawing by force‐directed placement. Software: Practice and experience, 21(11), 1129-1164.

## Contact
- Elena Candellone [e.candellone@uu.nl](mailto:e.candellone@uu.nl)
