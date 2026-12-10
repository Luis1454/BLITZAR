"""Python bindings for BLITZAR, a deterministic particle-simulation library.

Example::

    import numpy as np
    import blitzar

    positions = np.array([[-0.5, 0.0, 0.0], [0.5, 0.0, 0.0]])
    velocities = np.array([[0.0, -0.5, 0.0], [0.0, 0.5, 0.0]])
    masses = np.array([0.5, 0.5])

    with blitzar.Simulation(positions, velocities, masses, timestep=1e-3) as sim:
        sim.step(1000)
        print(sim.positions)

The bindings call the stable C ABI through ctypes. They need the BLITZAR
shared library: either bundled in the wheel, or given by the
``BLITZAR_LIBRARY`` environment variable.
"""

from __future__ import annotations

import ctypes
import dataclasses

from blitzar import abi
from blitzar.abi import Backend, BlitzarError, Solver, Status, check, library
from blitzar.simulation import BarnesHut, Simulation, Units
from blitzar.state import State

__all__ = [
    "BarnesHut",
    "Backend",
    "BlitzarError",
    "Capabilities",
    "Simulation",
    "Solver",
    "State",
    "Status",
    "Units",
    "capabilities",
    "plan_version",
    "version",
]

FEATURE_NAMES = {
    1 << 0: "grid",
    1 << 1: "snapshot_persistence",
    1 << 2: "hdf5",
    1 << 3: "gpu_fmm",
    1 << 4: "multi_node_qualification",
}

BACKEND_NAMES = {1 << 0: "cpu", 1 << 1: "hip", 1 << 2: "mpi"}


@dataclasses.dataclass(frozen=True)
class Capabilities:
    """Compile-time contract of this build; not a hardware qualification."""

    implemented_solvers: frozenset[Solver]
    unsupported_solvers: frozenset[Solver]
    deferred_features: frozenset[str]
    compiled_backends: frozenset[str]


def version() -> str:
    """Product/API semantic version of the loaded library."""
    return library().blitzar_version().decode("ascii")


def plan_version() -> str:
    """Frozen implementation plan revision the library was built from."""
    return library().blitzar_plan_version().decode("ascii")


def solver_set(mask: int) -> frozenset[Solver]:
    return frozenset(solver for solver in Solver if mask & (1 << int(solver)))


def name_set(mask: int, names: dict[int, str]) -> frozenset[str]:
    return frozenset(name for bit, name in names.items() if mask & bit)


def capabilities() -> Capabilities:
    report = abi.versioned(abi.CapabilitiesV2)
    check(library().blitzar_get_capabilities_v2(ctypes.byref(report)), "get_capabilities")
    return Capabilities(
        implemented_solvers=solver_set(report.implemented_solver_mask),
        unsupported_solvers=solver_set(report.unsupported_solver_mask),
        deferred_features=name_set(report.deferred_feature_mask, FEATURE_NAMES),
        compiled_backends=name_set(report.compiled_backend_mask, BACKEND_NAMES),
    )
