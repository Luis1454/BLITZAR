"""ctypes mirror of the public C ABI in ``include/blitzar/c/blitzar.h``.

This module is the only place that knows the C layout. It loads the shared
library and declares every entry point with exact argument and result types,
so a signature drift fails loudly at import time rather than corrupting memory.
Nothing here is part of the Python API; use :mod:`blitzar` instead.
"""

from __future__ import annotations

import ctypes
import enum
import os
import pathlib
import sys
import threading

ABI_VERSION_V2 = 2

STATUS_OK = 0

LIBRARY_ENVIRONMENT_VARIABLE = "BLITZAR_LIBRARY"


class Status(enum.IntEnum):
    """``blitzar_status`` values."""

    OK = 0
    INVALID_ARGUMENT = 1
    ALLOCATION_FAILURE = 2
    INTERNAL_ERROR = 3
    SINGULARITY = 4
    UNSUPPORTED = 5


class Solver(enum.IntEnum):
    """``blitzar_solver_kind`` values; bit ``1 << value`` in solver masks."""

    DIRECT = 0
    BARNES_HUT = 1
    FMM = 2
    PM = 3
    TREEPM = 4
    KIFMM = 5


class Backend(enum.IntEnum):
    """``blitzar_backend_kind`` values."""

    CPU = 0
    HIP = 1


def as_solver(value: Solver | str | int) -> Solver:
    """Accept a Solver, its integer value, or a name such as ``"barnes-hut"``."""
    if isinstance(value, str):
        try:
            return Solver[value.strip().upper().replace("-", "_")]
        except KeyError:
            names = ", ".join(item.name.lower() for item in Solver)
            raise ValueError(f"unknown solver {value!r}; expected one of: {names}") from None
    return Solver(value)


class ParticleInputV2(ctypes.Structure):
    _fields_ = [
        ("struct_size", ctypes.c_uint32),
        ("abi_version", ctypes.c_uint32),
        ("particle_count", ctypes.c_int64),
        ("position_x", ctypes.POINTER(ctypes.c_double)),
        ("position_y", ctypes.POINTER(ctypes.c_double)),
        ("position_z", ctypes.POINTER(ctypes.c_double)),
        ("velocity_x", ctypes.POINTER(ctypes.c_double)),
        ("velocity_y", ctypes.POINTER(ctypes.c_double)),
        ("velocity_z", ctypes.POINTER(ctypes.c_double)),
        ("mass", ctypes.POINTER(ctypes.c_double)),
    ]


class ParticleOutputV2(ctypes.Structure):
    _fields_ = [
        ("struct_size", ctypes.c_uint32),
        ("abi_version", ctypes.c_uint32),
        ("capacity", ctypes.c_int64),
        ("position_x", ctypes.POINTER(ctypes.c_double)),
        ("position_y", ctypes.POINTER(ctypes.c_double)),
        ("position_z", ctypes.POINTER(ctypes.c_double)),
        ("velocity_x", ctypes.POINTER(ctypes.c_double)),
        ("velocity_y", ctypes.POINTER(ctypes.c_double)),
        ("velocity_z", ctypes.POINTER(ctypes.c_double)),
        ("mass", ctypes.POINTER(ctypes.c_double)),
    ]


class BarnesHutConfigV2(ctypes.Structure):
    _fields_ = [
        ("struct_size", ctypes.c_uint32),
        ("abi_version", ctypes.c_uint32),
        ("opening_angle", ctypes.c_double),
        ("max_particles", ctypes.c_int64),
        ("max_cells", ctypes.c_int64),
        ("leaf_capacity", ctypes.c_int64),
        ("max_depth", ctypes.c_int64),
    ]


class CapabilitiesV2(ctypes.Structure):
    _fields_ = [
        ("struct_size", ctypes.c_uint32),
        ("abi_version", ctypes.c_uint32),
        ("implemented_solver_mask", ctypes.c_uint32),
        ("unsupported_solver_mask", ctypes.c_uint32),
        ("deferred_feature_mask", ctypes.c_uint32),
        ("compiled_backend_mask", ctypes.c_uint32),
    ]


def versioned(structure: type[ctypes.Structure]) -> ctypes.Structure:
    """Return an empty V2 structure with its size and ABI version filled in."""
    value = structure()
    value.struct_size = ctypes.sizeof(structure)
    value.abi_version = ABI_VERSION_V2
    return value


DOUBLE_POINTER = ctypes.POINTER(ctypes.c_double)
HANDLE = ctypes.c_void_p
STATUS = ctypes.c_int32

PROTOTYPES: dict[str, tuple[object, list[object]]] = {
    "blitzar_version": (ctypes.c_char_p, []),
    "blitzar_plan_version": (ctypes.c_char_p, []),
    "blitzar_status_message": (ctypes.c_char_p, [STATUS]),
    "blitzar_get_capabilities_v2": (STATUS, [ctypes.POINTER(CapabilitiesV2)]),
    "blitzar_context_create": (STATUS, [ctypes.POINTER(HANDLE)]),
    "blitzar_context_destroy": (None, [HANDLE]),
    "blitzar_simulation_create": (STATUS, [HANDLE, ctypes.c_int64, ctypes.POINTER(HANDLE)]),
    "blitzar_simulation_destroy": (None, [HANDLE]),
    "blitzar_simulation_backend": (STATUS, [HANDLE, ctypes.POINTER(ctypes.c_int32)]),
    "blitzar_simulation_particle_count": (STATUS, [HANDLE, ctypes.POINTER(ctypes.c_int64)]),
    "blitzar_simulation_set_solver": (STATUS, [HANDLE, ctypes.c_int32]),
    "blitzar_simulation_set_integrator": (STATUS, [HANDLE, ctypes.c_int32]),
    "blitzar_simulation_set_gravity": (STATUS, [HANDLE, ctypes.c_double, ctypes.c_double]),
    "blitzar_simulation_set_units": (
        STATUS,
        [HANDLE, ctypes.c_double, ctypes.c_double, ctypes.c_double],
    ),
    "blitzar_simulation_set_barnes_hut_v2": (STATUS, [HANDLE, ctypes.POINTER(BarnesHutConfigV2)]),
    "blitzar_simulation_set_timestep": (STATUS, [HANDLE, ctypes.c_double]),
    "blitzar_simulation_set_seed": (STATUS, [HANDLE, ctypes.c_uint64]),
    "blitzar_simulation_set_particles_v2": (STATUS, [HANDLE, ctypes.POINTER(ParticleInputV2)]),
    "blitzar_simulation_get_state_v2": (STATUS, [HANDLE, ctypes.POINTER(ParticleOutputV2)]),
    "blitzar_simulation_step": (STATUS, [HANDLE]),
}


def library_names() -> tuple[str, ...]:
    if sys.platform == "win32":
        return ("blitzar.dll", "libblitzar.dll")
    if sys.platform == "darwin":
        return ("libblitzar.dylib",)
    return ("libblitzar.so",)


def library_candidates() -> list[pathlib.Path]:
    """Explicit override first, then the copy bundled next to this package."""
    candidates: list[pathlib.Path] = []
    override = os.environ.get(LIBRARY_ENVIRONMENT_VARIABLE)
    if override:
        candidates.append(pathlib.Path(override))
    package = pathlib.Path(__file__).resolve().parent
    candidates.extend(package / name for name in library_names())
    return candidates


def load_library() -> ctypes.CDLL:
    tried: list[str] = []
    for candidate in library_candidates():
        if not candidate.is_file():
            tried.append(str(candidate))
            continue
        return declare(ctypes.CDLL(str(candidate)))
    raise ImportError(
        "BLITZAR shared library not found. Build it with "
        "-DBLITZAR_BUILD_SHARED=ON and set "
        f"{LIBRARY_ENVIRONMENT_VARIABLE} to its path, or install the wheel. "
        f"Tried: {', '.join(tried)}"
    )


def declare(library: ctypes.CDLL) -> ctypes.CDLL:
    for name, (result, arguments) in PROTOTYPES.items():
        function = getattr(library, name)
        function.restype = result
        function.argtypes = arguments
    return library


_LIBRARY: ctypes.CDLL | None = None
_LIBRARY_LOCK = threading.Lock()


def library() -> ctypes.CDLL:
    """The process-wide loaded library, loaded on first use."""
    global _LIBRARY
    with _LIBRARY_LOCK:
        if _LIBRARY is None:
            _LIBRARY = load_library()
        return _LIBRARY


class BlitzarError(RuntimeError):
    """A BLITZAR call returned a non-OK status."""

    def __init__(self, status: int, operation: str) -> None:
        known = status in Status._value2member_map_
        self.status: Status | int = Status(status) if known else status
        self.operation = operation
        message = library().blitzar_status_message(status).decode("utf-8", "replace")
        super().__init__(f"{operation}: {message} (status {int(status)})")


def check(status: int, operation: str) -> None:
    if status != STATUS_OK:
        raise BlitzarError(status, operation)
