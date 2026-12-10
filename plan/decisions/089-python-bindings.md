# Decision 089: Python Bindings over the Stable C ABI

Status: active. Plan version: 1.0.73. Issue: 764.

## Decided

BLITZAR ships a Python package, `blitzar`, so that research groups can drive
simulations from NumPy without writing C or C++.

- **Mechanism.** The bindings are pure Python and call the public C ABI in
  `include/blitzar/c/blitzar.h` through `ctypes`. There is no compiled
  extension module, and no new C++ code. This keeps the native boundary
  unchanged: the C ABI remains the only public contract, and one wheel per
  platform (`py3-none-<platform>`) serves every Python 3 version.
- **Layout.** `python/blitzar/abi.py` is the only place that mirrors the C
  layout: the V2 structures and every prototype with exact argument and result
  types. `python/blitzar/simulation.py` holds the NumPy API: `Simulation`,
  `State`, `BarnesHut`, `Units`, the `Solver`, `Backend` and `Status` enums, and
  `BlitzarError`. `python/blitzar/__init__.py` holds `version()`,
  `plan_version()`, and `capabilities()`.
- **API.** `Simulation(positions, velocities, masses, *, timestep, ...)` takes
  `(N, 3)` and `(N,)` arrays and copies them. `step(count)`, `state()`, and
  `set_particles()` map one-to-one onto the V2 entry points. A non-OK status
  raises `BlitzarError` carrying the `Status`, and shape errors raise
  `ValueError`. Handles are released by `close()`, by the context manager, or
  at garbage collection. A per-simulation lock serializes calls, because the C
  ABI rejects concurrent operations on one handle and ctypes releases the GIL.
- **Barnes-Hut sizing.** `max_particles` and `max_cells` default to the
  library's own sizing for the simulation (N and 8 N + 1). The C ABI rejects
  zero capacities.
- **Library discovery.** The `BLITZAR_LIBRARY` environment variable takes
  precedence, then the copy bundled next to the package. A missing library
  raises an `ImportError` that says how to build it.
- **Packaging.** `pyproject.toml` uses scikit-build-core. It builds the shared
  library with tests, the CLI, examples, MPI, HIP, and HDF5 disabled, and reads
  the version from `plan/manifest.json`. When `SKBUILD` is set,
  `cmake/python.cmake` replaces `cmake/package.cmake` and installs only the
  shared library into the `blitzar` package directory. The C/C++ SDK install is
  unchanged.

## Qualified

- `python/tests/numerics_test.py` and `python/tests/interface_test.py`, which
  share `python/tests/particle_fixtures.py`, contain 17 tests in four groups:
  - Metadata: versions equal `plan/manifest.json`, and capabilities are
    consistent.
  - Numerics:
    - the Direct solver matches an independent NumPy KDK direct-summation
      oracle within 1e-12, and was bitwise identical in positions when
      measured;
    - a circular two-body orbit closes after one period;
    - Barnes-Hut with opening angle 0.2 is within 1e-6 of Direct;
    - every implemented solver steps to a finite state;
    - repeated Direct and Barnes-Hut runs are bitwise identical.
  - Interface: inputs are copied; shape errors and library rejections are
    reported, including the `INVALID_ARGUMENT` and `SINGULARITY` statuses; a
    closed handle is rejected; and concurrent `step()` calls are serialized to
    the serial result.
  - Loader: the actionable `ImportError`, and the 64-bit structure sizes of
    the C header.
- The tests skip without the library, unless `BLITZAR_REQUIRE_LIBRARY=1` is
  set.
- The new required CI lane `python-bindings` runs the tests against the build
  tree. It then builds and installs the wheel with pip and runs the tests
  again against the installed wheel. The lane is registered in
  `plan/final_audit.json` and in the final-audit job.

## Registered

- `python`, `python/blitzar`, and `python/tests` are manifest roots.
- `python` is a root of the existing `tools` architecture profile, which
  already covers Python code. `tools.gates.plan_check` fixes the set of
  profile names. The modules are split by responsibility (`abi`, `state`,
  `simulation`) to stay within its thresholds.
- The `parameter_count` signal on `python/blitzar/simulation.py`
  (`Simulation.__init__` keyword options) is an accepted review in
  `plan/architecture_reviews.json` (issue 764).
- `pyproject.toml` joins the `build-metadata` profile, and
  `cmake/python.cmake` joins the configured CMake sources.
- `python/` is owned by `sdk-maintainers` and `pyproject.toml` by
  `build-maintainers`, both with the `python-bindings` lane as review gate.

## Not decided

- Publishing to PyPI, including manylinux repair of the OpenMP runtime with
  auditwheel or cibuildwheel, is a separate release decision.
- Snapshot I/O, the CLI configuration format, and SPH state are not exposed
  in Python until they have a public C ABI.

## Unchanged

- No C ABI, C++ wrapper, solver, integrator, output, `TST-*` or `CHK-*`
  contract changes.
