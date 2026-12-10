# Contributing to BLITZAR

Thanks for your interest. BLITZAR has a strict process because its value lies
in being deterministic and contract-backed. Not every change goes through that
process, though. This page tells you which lane your change belongs to, and
what to run before you open a pull request.

## 1. Two lanes

### Light lane: no plan change

You can open a normal pull request for:

- documentation (`README.md`, this file, code comments)
- new or improved programs under `examples/`
- bug fixes that make the code match its **existing** contract
- stronger assertions inside an **existing** test id
- tooling improvements under `tools/` that do not change a gate's policy

These need the checks in section 3 and nothing else.

### Plan lane: anything that touches `PLAN.md` or `plan/`

Use this lane for a new feature, a new solver option, a new test id, a changed
tolerance, a new source directory, or an ABI change. Each of these edits the
frozen plan, and CI rejects a plan edit unless all of the following hold:

1. The commit message starts with `plan-change:`.
2. A new decision record `plan/decisions/NNN-short-title.md` states what was
   decided and why. Recent records show the format.
3. The record has an entry in `plan/decision-index.json` with
   `"lifecycle": "active"`.
4. `plan_version` is bumped everywhere it appears: `plan/manifest.json`, every
   versioned `plan/*.json` contract, `PLAN.md`, and
   `tools/evidence/bvh_contract.py`. To find every occurrence, run
   `grep -rn '"1.0.NN"\|1\.0\.NN' --exclude-dir=.git .`.
5. `plan/repository_tree.json` is updated if a directory was added or moved.

Commit `ec68f24f` (SPH density summation) is a complete worked example. It
contains the code, the test, the four test registrations, the decision record,
and the version bump.

**If you are unsure which lane applies, open an issue first.** The maintainer
can do the plan bookkeeping for you. A good test and a clear description of
the expected behavior are the parts that matter.

## 2. Setup

- CMake ≥ 3.25, Ninja, and a C++20 compiler
- Python ≥ 3.11 for the gates
- clang-format **exactly 22.1.8**: `python -m pip install clang-format==22.1.8`
- optional: MPI, HIP (`HIP_PLATFORM=amd|nvidia`), HDF5. Each is
  auto-detected and skipped when absent.

Build out of tree, never inside the repository:

```sh
cmake -S . -B ../.blitzar-build -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DBLITZAR_BUILD_TESTS=ON -DBLITZAR_BUILD_CLI=ON -DBLITZAR_BUILD_EXAMPLES=ON
cmake --build ../.blitzar-build --parallel
```

## 3. Before you open a pull request

```sh
clang-format -i <changed C/C++ files>                     # pinned 22.1.8
python -m tools.format.format_blocks --write <changed files>
python -m tools.gates.quality_gate --root . --group static  # ~1 min, no build needed
ctest --test-dir ../.blitzar-build --output-on-failure
```

`format_blocks` enforces blank-line statement grouping, and `--write` fixes it
for you. Run clang-format again afterwards, because the two tools interact.

**Stage new files (`git add`) before running the static gate.** The final
audit only sees tracked files. A new file that is not staged can pass locally
and then fail in CI. This happens, for example, when the new file has no owner
in `plan/final_audit.json`. Every new root-level file needs a `root_files`
entry there.

## 4. Adding a test

Every C/C++ test has an id such as `TST-P10-002`. The id has to appear in four
files: `plan/quality.json`, `plan/test_map.json`,
`cmake/test_targets.cmake`, and `cmake/test_registration.cmake`. Do not edit
them by hand. Write the test file, then run:

```sh
python -m tools.gates.test_scaffold --phase P10 \
  --entrypoint tests/physics/sph/SphPressureTest.cpp \
  --name sph-pressure \
  --contract "pressure matches the analytic equation of state within 1e-12" \
  --include-tests        # only if the test includes helpers from tests/
```

The scaffold works as follows:

- It picks the next free id in the phase, or the one you pass with `--id`.
- It derives the CMake target (`blitzar_sph_pressure_test`); `--target`
  overrides it.
- It writes all four files and runs the test-suite gate. If the gate fails, it
  rolls everything back.
- `--dry-run` validates without writing anything.

A new test id edits `plan/`, so it still follows the plan lane above.

Test rules:

- Entrypoints end in `Test.cpp`, and `assert` is forbidden. Use the helpers in
  `tests/fixtures/FixtureCheck.hpp` so that release builds still check.
- Tests must be deterministic. Seed every random source explicitly.
- Compare against a reference, such as the Direct solver oracle or an analytic
  solution, with a stated tolerance. "It runs" is not a test.

## 5. Code rules (short version)

The full list is in [`AGENTS.md`](AGENTS.md). The ones people hit most often:

- **Public boundary**: only `include/blitzar/c/blitzar.h` and
  `include/blitzar/cpp/blitzar.hpp` are public. They may include only
  registered standard headers, and never MPI, HIP, CUDA, or `src/` headers.
- **Ownership**: use RAII and `std::unique_ptr`. Owning raw pointers are
  forbidden. Use constructor dependency injection rather than globals.
- **No allocation after warmup** in simulation paths. See
  [`plan/AllocationLifecycle.md`](plan/AllocationLifecycle.md).
- **No recursion or unbounded loops** in production simulation paths.
- **Naming**: C++ files use PascalCase, match their primary type, and are
  unique by filename across the tree. Python files use `snake_case`, and tests
  end in `_test.py`. There are no `utils`, `common`, `misc`, `details`, or
  `private` catch-alls.
- **Namespaces**: one level only, and never `using namespace`.
- **Files**: UTF-8 without a BOM, LF line endings, and a final newline.

## 6. Clean-room rule

BLITZAR is a clean-room implementation. Do not copy, translate, or consult
code from the earlier BLITZAR repository or from other N-body codes whose
license is incompatible. Re-derive behavior from the contracts in `plan/` and
from the published physics.

## 7. License of contributions

BLITZAR is licensed under [Apache-2.0](LICENSE). Under section 5 of that
license, any contribution you intentionally submit is provided under the same
terms, with no extra conditions. Your authorship is kept in the git history.
Do not edit the [`NOTICE`](NOTICE) file in a pull request; the maintainer
manages it.

## 8. Reporting bugs

A useful bug report includes:

- the BLITZAR version (`blitzar_version()`) and plan version
  (`blitzar_plan_version()`)
- your compiler, operating system, and CMake options
- a minimal configuration file or program that reproduces the problem
- the expected and actual output, including the `--format json` output from
  the CLI when it is relevant

## 9. Releases (maintainer)

The product version lives in `plan/manifest.json` (`product_version`). CMake,
the C ABI, and the Python package all read it from there, so changing it is a
plan change.

1. Make sure the CI on `main` is green and `CITATION.cff` is up to date.
2. Publish a GitHub release whose tag is `v` followed by the product version,
   for example `v1.0.0`.
3. Zenodo archives the release and mints its DOI.
4. The `Python wheels` workflow builds the wheels and the sdist from the tag,
   tests them, and publishes them to PyPI through Trusted Publishing. No token
   is stored in the repository.

To publish an existing tag again, for example after a failed upload, run the
`Python wheels` workflow manually with that tag and `publish` checked.
