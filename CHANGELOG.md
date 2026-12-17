# Changelog

## 0.1.4 - 2026-12-17

First version on PyPI: install it with `pip install signet-viz`. The layout code is unchanged.

## 0.1.3 - 2026-12-17

- Add the DOI [10.5281/zenodo.25341910](https://doi.org/10.5281/zenodo.25341910), which covers all versions.
- Correct the version number, which was still 0.1.1 in release 0.1.2.

## 0.1.2 - 2026-12-17

First version archived on Zenodo. The code is the same as in 0.1.1, and so is the version number it reports.

## 0.1.1 - 2026-12-17

Fixed: input that gave wrong layouts or networks without an error.

- Matrices with numeric names read from a file no longer get every node and edge twice.
- Symmetric matrices with their columns in another order, or with small rounding differences, no longer get every edge twice.
- `graph_from_edgelist` uses the columns called source, target and sign (or weight) in any order, and ignores extra columns.
- Missing, True/False and text signs now raise an error, as do impossible parameter values. Before, edges with missing signs were ignored.

Added:

- Minimum versions of the dependencies.
- A validation of the method, a changelog, contributing guidelines, and a description and licence for the example data.

## 0.1.0 - 2026-12-17

First release of the package: signed force-directed layout for igraph, networkx and graph-tool, with optional Numba, drawing, import and test-network functions.

The original version of the code, from before it was a package, is available as release [`code`](https://github.com/elenacandellone/signet-viz/releases/tag/code).
