"""Shared fixtures for the Python binding tests.

The tests need the shared library (``-DBLITZAR_BUILD_SHARED=ON``) through
``BLITZAR_LIBRARY`` or a bundled copy. Without it, library tests are skipped,
unless ``BLITZAR_REQUIRE_LIBRARY=1`` is set (as in CI), in which case they
fail.

Run from the repository root::

    PYTHONPATH=python BLITZAR_LIBRARY=../.blitzar-build-shared/libblitzar.so \\
        python -m unittest discover -s python/tests -p '*_test.py'
"""

from __future__ import annotations

import os
import pathlib
import unittest

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]

try:
    import blitzar

    blitzar.version()
    LIBRARY_ERROR = None
except ImportError as error:  # library missing, not a code error
    LIBRARY_ERROR = str(error)

if LIBRARY_ERROR is not None and os.environ.get("BLITZAR_REQUIRE_LIBRARY") == "1":
    raise ImportError(LIBRARY_ERROR)

requires_library = unittest.skipIf(LIBRARY_ERROR is not None, f"no library: {LIBRARY_ERROR}")


def circular_pair() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Two bodies of mass 0.5 on a unit-separation circular orbit (G = 1)."""
    positions = np.array([[-0.5, 0.0, 0.0], [0.5, 0.0, 0.0]])
    velocities = np.array([[0.0, -0.5, 0.0], [0.0, 0.5, 0.0]])
    return positions, velocities, np.array([0.5, 0.5])


def random_cluster(count: int, seed: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    generator = np.random.default_rng(seed)
    positions = generator.normal(size=(count, 3))
    velocities = 0.1 * generator.normal(size=(count, 3))
    return positions, velocities, generator.uniform(0.5, 1.5, count)
