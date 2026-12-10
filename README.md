# BLITZAR

*Created and maintained by Luis Fernandes. Licensed under Apache-2.0.*

BLITZAR is a **deterministic particle-simulation library** for gravitational
N-body work, with SPH in progress. It is written in C++20 and ships three
layers:

- a small, opaque, stable **C ABI**: [`include/blitzar/c/blitzar.h`](include/blitzar/c/blitzar.h)
- a **C++20 RAII wrapper**: [`include/blitzar/cpp/blitzar.hpp`](include/blitzar/cpp/blitzar.hpp)
- a standalone **CLI** (`blitzar_cli`) built on the same public SDK

The design focuses on reproducibility and on being easy to embed. Strict mode
gives byte-identical restarts for a recorded compiler, precision, and plan
identity. After warmup, the steady state does no heap allocation. Every
feature is backed by a written contract and a numerical reference test.

> **Status:** early-stage and developed by one maintainer. The CPU solvers are
> implemented and qualified on a single rank. MPI and HIP are qualified
> locally; real multi-node runs have not been verified yet. See
> [`PLAN.md`](PLAN.md) for the exact capability statement.

## Features

| Area | What is there |
| --- | --- |
| Gravity solvers | Direct (reference oracle), Barnes-Hut, CPU FMM / KIFMM, PM, TreePM |
| Integration | Fixed-step KDK leapfrog, comoving leapfrog |
| SPH (in progress) | Cell-linked neighbor index, density summation |
| Output | Versioned binary snapshots, deterministic restart, conservation diagnostics, post-processing, optional HDF5 |
| Optional backends | OpenMP (CPU), HIP for AMD or NVIDIA (`BLITZAR_HIP_MODE`), MPI (`BLITZAR_MPI_MODE`) |

At runtime, `blitzar_get_capabilities_v2` reports which solver contracts and
optional backends this particular build has compiled in.

## Quick start

You need CMake ≥ 3.25, Ninja, and a C++20 compiler (GCC, Clang, or MSVC).

```sh
git clone https://github.com/Luis1454/BLITZAR.git
cd BLITZAR
cmake -S . -B ../.blitzar-build -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build ../.blitzar-build --parallel
../.blitzar-build/blitzar_orbit_example
```

The example integrates one period of a circular two-body orbit. It prints
the separation and the relative energy error:

```text
BLITZAR 1.0.0 - two-body circular orbit
  step    separation     energy error
   100      1.000002         3.72e-11
   ...
  1000      1.000000         2.00e-15
orbit closed after one period; worst energy error 3.90e-10
```

Its source, [`examples/cpp/CppOrbitExample.cpp`](examples/cpp/CppOrbitExample.cpp),
is the shortest tour of the C++ API. The minimal C equivalent is
[`examples/c/CExample.c`](examples/c/CExample.c).

### Using the API

```cpp
#include <blitzar/cpp/blitzar.hpp>

blitzar::Context context{};
blitzar::Simulation simulation(context, particle_count);

simulation.set_solver(blitzar::SolverKind::BarnesHut);
simulation.set_gravity(/*G=*/1.0, /*softening=*/0.01);
simulation.set_timestep(1.0e-3);
simulation.set_particles({x, y, z, vx, vy, vz, mass});   // std::span<const double>
simulation.step();
simulation.get_state({x, y, z, vx, vy, vz, mass});       // std::span<double>
```

Every call returns a `blitzar::Status`, and none of them throw.

### Using the CLI

```sh
../.blitzar-build/blitzar_cli --config tests/fixtures/FixtureRun.ini
../.blitzar-build/blitzar_cli --config run.ini --format json
```

A configuration file looks like this:

```ini
simulation(particle_count=4, dt=0.01, solver=direct, integrator=leapfrog_kdk)
gravity(gravitational_constant=1.0, softening=0.01)
units(length_scale=1.0, mass_scale=1.0, time_scale=1.0)
generation(seed=42, deterministic=true)
run(steps=2)
```

### Consuming BLITZAR from CMake

```cmake
find_package(BLITZAR CONFIG REQUIRED)
target_link_libraries(my_app PRIVATE BLITZAR::blitzar)
```

[`tests/package/ConsumerTest.cmake`](tests/package/ConsumerTest.cmake)
checks the installed-package flow.

## Build options

| Option | Default | Meaning |
| --- | --- | --- |
| `BLITZAR_BUILD_TESTS` | `ON` | Build the test suite (`ctest`) |
| `BLITZAR_BUILD_CLI` | `ON` | Build `blitzar_cli` |
| `BLITZAR_BUILD_EXAMPLES` | `ON` | Build the SDK examples |
| `BLITZAR_BUILD_SHARED` | `OFF` | Shared library; incompatible with tests and the CLI |
| `BLITZAR_ENABLE_OPENMP` | `ON` | CPU OpenMP parallelism |
| `BLITZAR_ENABLE_SANITIZERS` | `OFF` | ASan + UBSan (Clang/GCC) |
| `BLITZAR_HIP_MODE` / `BLITZAR_MPI_MODE` / `BLITZAR_HDF5_MODE` | `AUTO` | `AUTO`, `ON` or `OFF`. `AUTO` falls back silently when the dependency is missing. HIP `ON` needs `HIP_PLATFORM=amd` or `nvidia` |

## Testing

```sh
ctest --test-dir ../.blitzar-build --output-on-failure
ctest --test-dir ../.blitzar-build -R '^TST-P1-002$' --output-on-failure   # one test id
python -m tools.gates.quality_gate --root . --group static                  # static policy gates
```

## Repository layout

```text
include/blitzar/   public C ABI and C++ wrapper (the only public headers)
src/               library implementation
apps/blitzar/      the CLI
examples/          SDK consumption examples
tests/             C/C++ tests, one TST-* id per behavior
tools/             Python gates, formatters, evidence runners
plan/              frozen contracts (JSON) and decision records
PLAN.md            product boundary and capability statement
```

## How the project is developed

BLITZAR is **plan-driven**. The contracts in [`plan/`](plan) are the source of
truth, and the decision records in [`plan/decisions/`](plan/decisions) explain
why things are the way they are. Read those before you change a subsystem.

## Contributing

Contributions are welcome. [`CONTRIBUTING.md`](CONTRIBUTING.md) explains which
changes are lightweight and which go through the plan process, and how to
register a new test with one command.

## Citing BLITZAR

If BLITZAR contributes to published work, please cite it. GitHub's "Cite this
repository" button reads [`CITATION.cff`](CITATION.cff), or you can use:

```bibtex
@software{fernandes_blitzar,
  author  = {Fernandes, Luis},
  title   = {{BLITZAR}: a deterministic particle-simulation library},
  url     = {https://github.com/Luis1454/BLITZAR},
  version = {1.0.0},
  license = {Apache-2.0}
}
```

## License

Copyright 2026 Luis Fernandes.

BLITZAR is licensed under the [Apache License, Version 2.0](LICENSE). You may
use it in academic, commercial, and closed-source work. When you redistribute
BLITZAR or a derivative work, you must keep the copyright and attribution
notices in [`NOTICE`](NOTICE) (section 4 of the license). The license grants
no right to use the BLITZAR name, except to describe where the work comes from
(section 6).
