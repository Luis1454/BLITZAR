# Decision 090: Release 1.0.1 and PyPI Distribution

Status: active. Plan version: 1.0.74.

## Decided

The product version moves from 1.0.0 to 1.0.1. This is the first version
published on PyPI as `blitzar`.

- **Why a new version.** The `v1.0.0` tag cannot produce the Windows wheel.
  Before this change, no CI lane compiled BLITZAR with MSVC: the Windows lanes
  configure with Ninja and pick up MinGW GCC. The first MSVC build, the
  Windows wheel, failed on three `/W4 /WX` diagnostics that are fixed on
  `main` but absent from the tag:
  - C4456, a shadowed name in `NeighborIndex.cpp`;
  - C4251 on the private members of the exported C++ wrapper classes;
  - C4244, a narrowing fill in `PostProcessState.cpp`.

  A published version must build from its own tag, so the fixes ship as
  1.0.1. The only other changes since `v1.0.0` are the wheel workflow and
  documentation (the Zenodo DOI and `pip install blitzar`).
- **Compatibility.** 1.0.1 is a patch release: the C ABI, the C++ wrapper, the
  Python API, solver and integrator contracts, and file formats are unchanged.
- **PyPI distribution.** This decision settles the release question that
  decision 089 left open. The `Python wheels` workflow
  (`.github/workflows/wheels.yml`) builds and tests:
  - five `py3-none` platform wheels with cibuildwheel: Linux x86_64 and
    aarch64 (manylinux_2_28), Windows AMD64, and macOS x86_64 and arm64;
  - the sdist.

  The OpenMP runtime is bundled on Linux (auditwheel) and Windows (delvewheel
  `--analyze-existing`). The macOS wheels build without OpenMP and run
  serially, because Apple Clang ships no OpenMP runtime.
- **Publishing.** Distributions are published through PyPI Trusted
  Publishing from the `pypi` GitHub environment; no token is stored. The
  workflow publishes when a GitHub release is published, or when it is run
  manually with a tag and `publish` set. It refuses any file whose version
  does not match the tag.
- **Release order.** The `v1.0.1` GitHub release is created from `main` after
  this change merges. Zenodo archives it under the existing concept DOI, and
  the wheel workflow publishes it to PyPI.

## Qualified

- The `Python wheels` workflow ran on the pull request that introduced it,
  and all five platform wheels and the sdist passed. Each wheel was installed
  in isolation, then imported, queried for capabilities, and run against the
  17 binding tests. The sdist was installed from source and passed the same
  tests.
- The Linux x86_64 wheel was also reproduced locally in the official
  manylinux_2_28 container. The repaired wheel bundles `libgomp` and ships
  `LICENSE` and `NOTICE`.
- The three MSVC fixes change no behavior. All CTest suites and the Python
  binding tests pass on every existing lane.

## Registered

- `plan/manifest.json` records `product_version` 1.0.1. CMake, the C ABI
  version query, and the Python package metadata read it from there.
- `CITATION.cff` and the README citation record version 1.0.1.

## Not decided

- An MSVC build in the qualifying Windows lanes of the plan workflow. Until
  one exists, the Windows wheel is the only MSVC build.
- Free-threaded Python wheels, musllinux wheels, and wheels with MPI, HIP, or
  HDF5 enabled.

## Unchanged

- No C ABI, C++ wrapper API, Python API, solver, integrator, output, `TST-*`,
  or `CHK-*` contract changes.
