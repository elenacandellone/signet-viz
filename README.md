# Signed force-directed layout
Based on the word-famous Fruchterman-Reingold algorithm for network visualization, this (naive) adaptation for signed networks considers <span style="color:blue">attractive</span> forces for <span style="color:blue">positive</span> edges and <span style="color:red">repulsive</span> forces for <span style="color:red">negative</span> edges. This approach helps visualize the structural relationships and tensions within the network, highlighting both cohesion and division among communities.

## Usage

Clone this repository with the command
```
 git clone https://github.com/elenacandellone/signed-spring-layout.git
```
Install the dependencies (`pycairo`, which igraph uses for plotting, needs the Cairo library and `pkg-config`: `brew install cairo pkg-config` on macOS, `apt install libcairo2-dev pkg-config` on Debian/Ubuntu):
```
 pip install -r requirements.txt
```
Run the notebook `viz.ipynb`.

### igraph, networkx and graph-tool

`signed_fruchterman_reingold` accepts graphs from any of the three libraries and returns positions ready for that library's drawing functions. Edges need a `sign` attribute (use `sign='other_name'` if yours is called something else).

```python
from src.layout import signed_fruchterman_reingold

# igraph
ig.plot(g, layout=signed_fruchterman_reingold(g))

# networkx
nx.draw(G, pos=signed_fruchterman_reingold(G))

# graph-tool: an internal edge property called 'sign', or any edge property map
graph_draw(g, pos=signed_fruchterman_reingold(g, sign=my_signs))
```

networkx and graph-tool are optional; graph-tool is not on PyPI (see its [installation instructions](https://graph-tool.skewed.de/installation.html)).

Groups that share no positive edges are kept from drifting apart by a weak pull towards the centre; change it with `gravity` (0 turns it off).

## Reference

Fruchterman, T. M., & Reingold, E. M. (1991). Graph drawing by force‐directed placement. Software: Practice and experience, 21(11), 1129-1164.

## Contact
- Elena Candellone [e.candellone@uu.nl](mailto:e.candellone@uu.nl)


