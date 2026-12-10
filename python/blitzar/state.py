"""Particle state value type and NumPy conversion for the C ABI views."""

from __future__ import annotations

import dataclasses
from collections.abc import Iterator
from typing import Any

import numpy as np
import numpy.typing as npt

from blitzar import abi

# Column order of the V2 particle views, shared by input and output.
FIELDS = (
    "position_x",
    "position_y",
    "position_z",
    "velocity_x",
    "velocity_y",
    "velocity_z",
    "mass",
)


@dataclasses.dataclass(frozen=True)
class State:
    """A copy of the particle state: positions and velocities are (N, 3)."""

    positions: npt.NDArray[np.float64]
    velocities: npt.NDArray[np.float64]
    masses: npt.NDArray[np.float64]

    def __iter__(self) -> Iterator[npt.NDArray[np.float64]]:
        return iter((self.positions, self.velocities, self.masses))


def vectors(name: str, value: npt.ArrayLike, count: int | None) -> npt.NDArray[np.float64]:
    """Validate an (N, 3) float64 array; ``count=None`` accepts any N."""
    array = np.asarray(value, dtype=np.float64)
    if array.ndim != 2 or array.shape[1] != 3:
        raise ValueError(f"{name} must have shape (N, 3), got {array.shape}")
    if count is not None and array.shape[0] != count:
        raise ValueError(f"{name} has {array.shape[0]} rows, expected {count}")
    return array


def columns(
    positions: npt.ArrayLike, velocities: npt.ArrayLike, masses: npt.ArrayLike, count: int
) -> list[npt.NDArray[np.float64]]:
    """Split validated (N, 3) arrays into the seven contiguous SoA columns."""
    position = vectors("positions", positions, count)
    velocity = vectors("velocities", velocities, count)
    mass = np.ascontiguousarray(masses, dtype=np.float64)
    if mass.shape != (count,):
        raise ValueError(f"masses must have shape ({count},), got {mass.shape}")
    result = [np.ascontiguousarray(position[:, axis]) for axis in range(3)]
    result += [np.ascontiguousarray(velocity[:, axis]) for axis in range(3)]
    result.append(mass)
    return result


def bind(view: Any, arrays: list[npt.NDArray[np.float64]]) -> None:
    """Point a V2 particle view at the given columns (kept alive by the caller)."""
    for name, array in zip(FIELDS, arrays):
        setattr(view, name, array.ctypes.data_as(abi.DOUBLE_POINTER))


def from_columns(arrays: list[npt.NDArray[np.float64]]) -> State:
    return State(
        positions=np.column_stack(arrays[0:3]),
        velocities=np.column_stack(arrays[3:6]),
        masses=arrays[6],
    )
