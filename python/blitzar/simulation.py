"""NumPy-facing simulation handle over the BLITZAR C ABI."""

from __future__ import annotations

import ctypes
import dataclasses
import threading

import numpy as np
import numpy.typing as npt

from blitzar import abi
from blitzar import state as particles
from blitzar.abi import Backend, Solver, check
from blitzar.state import State


@dataclasses.dataclass(frozen=True)
class BarnesHut:
    """Barnes-Hut tree settings.

    ``max_particles`` and ``max_cells`` default to the library's own sizing for
    the simulation: N particles and 8 N + 1 cells.
    """

    opening_angle: float = 0.5
    max_particles: int | None = None
    max_cells: int | None = None
    leaf_capacity: int = 8
    max_depth: int = 32

    def to_abi(self, particle_count: int) -> abi.BarnesHutConfigV2:
        config = abi.versioned(abi.BarnesHutConfigV2)
        config.opening_angle = self.opening_angle
        config.max_particles = particle_count if self.max_particles is None else self.max_particles
        config.max_cells = 8 * particle_count + 1 if self.max_cells is None else self.max_cells
        config.leaf_capacity = self.leaf_capacity
        config.max_depth = self.max_depth
        return config


@dataclasses.dataclass(frozen=True)
class Units:
    length: float = 1.0
    mass: float = 1.0
    time: float = 1.0


class Simulation:
    """One BLITZAR simulation with its own particle storage.

    ``positions`` and ``velocities`` are ``(N, 3)`` arrays and ``masses`` is
    ``(N,)``. The input arrays are copied, so later edits to them do not
    affect the simulation. Use it as a context manager, or call
    :meth:`close`, to release native memory deterministically. Calls on one
    simulation are serialized, so it may be shared between threads.
    """

    def __init__(
        self,
        positions: npt.ArrayLike,
        velocities: npt.ArrayLike,
        masses: npt.ArrayLike,
        *,
        timestep: float,
        solver: Solver | str = Solver.DIRECT,
        gravitational_constant: float = 1.0,
        softening: float = 0.0,
        units: Units | None = None,
        barnes_hut: BarnesHut | None = None,
        seed: int | None = None,
    ) -> None:
        self._lock = threading.Lock()
        self._handle = abi.HANDLE()
        self._library = abi.library()
        self._count = int(particles.vectors("positions", positions, None).shape[0])
        if self._count < 1:
            raise ValueError("a simulation needs at least one particle")
        settings = {
            "set_solver": (int(abi.as_solver(solver)),),
            "set_integrator": (0,),
            "set_gravity": (float(gravitational_constant), float(softening)),
            "set_units": None if units is None else (units.length, units.mass, units.time),
            "set_barnes_hut_v2": None
            if barnes_hut is None
            else (ctypes.byref(barnes_hut.to_abi(self._count)),),
            "set_timestep": (float(timestep),),
            "set_seed": None if seed is None else (int(seed),),
        }
        self._create()
        try:
            self._configure(settings)
            self.set_particles(positions, velocities, masses)
        except BaseException:
            self.close()
            raise

    def _create(self) -> None:
        context = abi.HANDLE()
        check(self._library.blitzar_context_create(ctypes.byref(context)), "context_create")
        try:
            status = self._library.blitzar_simulation_create(
                context, self._count, ctypes.byref(self._handle)
            )
        finally:
            # The simulation copies what it needs; the context is not borrowed.
            self._library.blitzar_context_destroy(context)
        check(status, "simulation_create")

    def _configure(self, settings: dict[str, tuple[object, ...] | None]) -> None:
        """Apply ``blitzar_simulation_<name>`` setters in order; None skips one."""
        for name, arguments in settings.items():
            if arguments is not None:
                function = getattr(self._library, f"blitzar_simulation_{name}")
                check(function(self._handle, *arguments), name)

    def _live_handle(self) -> abi.HANDLE:
        if not self._handle:
            raise RuntimeError("simulation is closed")
        return self._handle

    @property
    def particle_count(self) -> int:
        return self._count

    @property
    def closed(self) -> bool:
        return not self._handle

    @property
    def backend(self) -> Backend:
        value = ctypes.c_int32()
        with self._lock:
            status = self._library.blitzar_simulation_backend(
                self._live_handle(), ctypes.byref(value)
            )
        check(status, "backend")
        return Backend(value.value)

    def set_particles(
        self, positions: npt.ArrayLike, velocities: npt.ArrayLike, masses: npt.ArrayLike
    ) -> None:
        """Replace the whole particle state; the particle count is fixed."""
        arrays = particles.columns(positions, velocities, masses, self._count)
        view = abi.versioned(abi.ParticleInputV2)
        view.particle_count = self._count
        particles.bind(view, arrays)
        with self._lock:
            status = self._library.blitzar_simulation_set_particles_v2(
                self._live_handle(), ctypes.byref(view)
            )
        check(status, "set_particles")

    def step(self, count: int = 1) -> None:
        """Advance ``count`` fixed timesteps."""
        if count < 0:
            raise ValueError("step count must be non-negative")
        with self._lock:
            handle = self._live_handle()
            for _ in range(count):
                check(self._library.blitzar_simulation_step(handle), "step")

    def state(self) -> State:
        """Return a copy of positions (N, 3), velocities (N, 3) and masses (N,)."""
        arrays = [np.empty(self._count, dtype=np.float64) for _ in particles.FIELDS]
        view = abi.versioned(abi.ParticleOutputV2)
        view.capacity = self._count
        particles.bind(view, arrays)
        with self._lock:
            status = self._library.blitzar_simulation_get_state_v2(
                self._live_handle(), ctypes.byref(view)
            )
        check(status, "get_state")
        return particles.from_columns(arrays)

    @property
    def positions(self) -> npt.NDArray[np.float64]:
        return self.state().positions

    @property
    def velocities(self) -> npt.NDArray[np.float64]:
        return self.state().velocities

    @property
    def masses(self) -> npt.NDArray[np.float64]:
        return self.state().masses

    def close(self) -> None:
        with self._lock:
            if self._handle:
                self._library.blitzar_simulation_destroy(self._handle)
                self._handle = abi.HANDLE()

    def __enter__(self) -> Simulation:
        return self

    def __exit__(self, *exception: object) -> None:
        self.close()

    def __del__(self) -> None:
        handle = getattr(self, "_handle", None)
        if handle:
            self._library.blitzar_simulation_destroy(handle)

    def __repr__(self) -> str:
        state = "closed" if self.closed else f"{self._count} particles"
        return f"<blitzar.Simulation {state}>"
