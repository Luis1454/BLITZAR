# Decision 088: Contributor Onboarding and Test Registration Scaffold

Status: active. Plan version: 1.0.72.

## Decided

BLITZAR is meant to be open source, and it has a single maintainer. Until
now, the only contributor-facing document was `AGENTS.md`, and registering a
test id meant editing four files by hand. This change lowers the cost of a
first contribution without changing any simulation contract.

- `README.md` and `CONTRIBUTING.md` are added at the repository root and
  registered in the `documentation` architecture profile of
  `plan/quality.json`. The README states the product boundary, a one-command
  quick start, build options, and layout. CONTRIBUTING separates a light lane
  (documentation, examples, fixes within an existing contract) from the plan
  lane (anything editing `PLAN.md` or `plan/`), and lists the pre-PR checks.
- `examples/cpp/CppOrbitExample.cpp` (CMake target `blitzar_orbit_example`)
  is a self-checking hello-world. It integrates one period of a circular
  two-body orbit with the Direct solver and KDK leapfrog through the public
  C++ wrapper. It prints separation and relative energy error, and exits
  non-zero when the energy error exceeds 1e-4 or the separation drifts by more
  than 1e-3. The example is not a qualification test and adds no `TST-*` id.
- `tools/gates/test_scaffold.py` writes one test id into `plan/quality.json`,
  `plan/test_map.json`, `cmake/test_targets.cmake`, and
  `cmake/test_registration.cmake` from a single command. It then runs the
  existing test-suite gate on the result, and restores all four files if the
  gate fails. The four-file layout and its gate are unchanged; only the manual
  copying is removed. New test ids still require a plan change.
- `CHK-P0-054` runs `tools/gates/test_scaffold_test.py` in the static group.

- The project is licensed under Apache-2.0. `LICENSE` is the unmodified
  Apache License 2.0 text. `NOTICE` names the copyright holder, Luis
  Fernandes. Section 4(d) of the license requires every redistribution of the
  work or a derivative to carry that notice, so attribution survives adoption
  in academic and commercial settings. Section 6 grants no right to the
  BLITZAR name beyond describing the origin of the work. `CITATION.cff`
  provides the citation metadata. `LICENSE`, `NOTICE`, and `CITATION.cff` are
  registered in the `documentation` profile.
- The five new root files (`README.md`, `CONTRIBUTING.md`, `LICENSE`,
  `NOTICE`, `CITATION.cff`) are listed in `plan/final_audit.json` under
  `root_files`. They are owned by `repository-governance`, and `CHK-P0-006`,
  which checks their documentation-profile coverage, is their review gate.

## Rationale for the license

The goal is broad adoption by research groups and industry, and a permissive
license removes the legal review that copyleft often triggers. Apache-2.0 is
chosen over MIT and BSD for two reasons. It grants patent rights explicitly.
Its NOTICE mechanism keeps the author's attribution in redistributed and
derivative products. Contributions are accepted under the same license by
section 5. While there is a single copyright holder, future versions can
still be relicensed if needed.

## Unchanged

- No public ABI, solver, integrator, output, or test-id contract changes.
- Every pre-existing `TST-*` id and every pre-existing `CHK-*` command is
  unchanged.
