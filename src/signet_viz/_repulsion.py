"""Repulsion between all pairs of nodes, with Numba when it is installed."""
import numpy as np

try:
    import numba
except ImportError:
    numba = None

EPS = 1e-9  # avoids division by zero
NUMBA_MIN_NODES = 500  # below this, compiling takes longer than it saves
_MAX_PAIRS = 2_000_000  # pairs handled at once by NumPy, to limit memory use


def _repulsion_numpy(pos, k):
    n = len(pos)
    x, y = pos[:, 0], pos[:, 1]
    displacement = np.empty((n, 2))
    rows = max(1, _MAX_PAIRS // max(n, 1))
    for start in range(0, n, rows):
        part = slice(start, start + rows)
        dx = np.subtract.outer(x[part], x)
        dy = np.subtract.outer(y[part], y)
        weight = k ** 2 / np.maximum(dx * dx + dy * dy, EPS ** 2)
        displacement[part, 0] = np.einsum('ij,ij->i', weight, dx)
        displacement[part, 1] = np.einsum('ij,ij->i', weight, dy)
    return displacement


if numba is not None:
    @numba.njit(parallel=True, fastmath=True, cache=True)
    def _repulsion_numba(pos, k):
        n = len(pos)
        displacement = np.empty((n, 2))
        for i in numba.prange(n):
            fx = fy = 0.0
            for j in range(n):
                dx = pos[i, 0] - pos[j, 0]
                dy = pos[i, 1] - pos[j, 1]
                weight = k ** 2 / max(dx * dx + dy * dy, EPS ** 2)
                fx += weight * dx
                fy += weight * dy
            displacement[i, 0] = fx
            displacement[i, 1] = fy
        return displacement


def repulsion(pos, k):
    if numba is not None and len(pos) >= NUMBA_MIN_NODES:
        return _repulsion_numba(pos, k)
    return _repulsion_numpy(pos, k)
