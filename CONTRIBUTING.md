# Contributing

Questions, bug reports and ideas are welcome as [issues](https://github.com/elenacandellone/signet-viz/issues). For a bug, please include a small example that shows it, and the versions of Python and signet-viz you use.

To change the code:

1. Fork the repository and install it with `pip install -e ".[fast,test]"`.
2. Make your change on a new branch, with a test in `tests/` for anything that changes behaviour.
3. Run `pytest`. The graph-tool tests are skipped if graph-tool is not installed; they also run on GitHub.
4. Add a line to `CHANGELOG.md` and open a pull request.

If you change the layout itself, also run `python validation/validate.py` and include the updated `validation/results.csv`.

By contributing, you agree that your work is released under the [MIT licence](LICENSE).

## Releasing a new version

1. On a new branch, set the version in `src/signet_viz/__init__.py`, `CITATION.cff` and `codemeta.json`, update the dates, and describe the changes in `CHANGELOG.md`.
2. Open a pull request, wait for the checks, and merge it.
3. Only then publish a GitHub release from `main` with the tag `v` + version, such as `v0.1.4`.

Publishing the release uploads the package to PyPI and archives it on Zenodo. Neither can be undone, so a mistake needs a new version. The upload stops if the tag and the package version differ.
