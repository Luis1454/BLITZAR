"""Register a new C++ test id in every place the test-suite gate cross-checks.

A test id lives in four files that must agree:

* ``plan/quality.json``             -- id, name, CTest command, phase
* ``plan/test_map.json``            -- entrypoint, responsibility, mode, contract
* ``cmake/test_targets.cmake``      -- the test executable
* ``cmake/test_registration.cmake`` -- the ``add_test`` registration

This tool writes all four from one command, then runs the test-suite gate on
the result. Edits to ``plan/`` still follow the plan change protocol: the
scaffold only removes the copy-paste, not the decision record.

Example::

    python -m tools.gates.test_scaffold --phase P10 \\
        --entrypoint tests/physics/sph/SphPressureTest.cpp \\
        --name sph-pressure --contract "pressure matches the analytic reference"
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import pathlib
import re
import sys

from tools.gates.test_suite_gate import run as run_test_suite_gate


ID_PATTERN = re.compile(r"TST-(P[0-9]+)-([0-9]{3})")
PHASE_PATTERN = re.compile(r"P[0-9]+")
NAME_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
ENTRYPOINT_SUFFIXES = (".c", ".cpp")
SINGLE_LINE_ADD_TEST = re.compile(r"^add_test\(NAME TST-\S+ COMMAND [^)]*\)$")
TEST_TARGET_LIST = "set(BLITZAR_TEST_TARGETS"
TARGETS_FILE = pathlib.PurePosixPath("cmake/test_targets.cmake")
REGISTRATION_FILE = pathlib.PurePosixPath("cmake/test_registration.cmake")


@dataclasses.dataclass(frozen=True)
class TestSpec:
    test_id: str
    name: str
    phase: str
    entrypoint: str
    responsibility: str
    target: str
    mode: str
    ranks: int
    contract: str
    include_tests: bool


def snake_case(stem: str) -> str:
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", stem).lower()


def default_target(entrypoint: str) -> str:
    stem = pathlib.PurePosixPath(entrypoint).stem
    if stem.endswith("Test"):
        stem = stem[: -len("Test")]
    return f"blitzar_{snake_case(stem)}_test"


def read_json(path: pathlib.Path) -> dict[str, object]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a JSON object")
    return data


def write_json(path: pathlib.Path, data: dict[str, object]) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def next_test_id(root: pathlib.Path, phase: str) -> str:
    quality = read_json(root / "plan" / "quality.json")
    numbers = [
        int(match.group(2))
        for item in quality.get("tests", [])
        if isinstance(item, dict)
        and (match := ID_PATTERN.fullmatch(str(item.get("id", "")))) is not None
        and match.group(1) == phase
    ]
    return f"TST-{phase}-{max(numbers, default=0) + 1:03d}"


def validate_spec(root: pathlib.Path, spec: TestSpec) -> list[str]:
    errors: list[str] = []
    match = ID_PATTERN.fullmatch(spec.test_id)
    if match is None or match.group(1) != spec.phase:
        errors.append(f"test id {spec.test_id} must look like TST-{spec.phase}-NNN")
    if NAME_PATTERN.fullmatch(spec.name) is None:
        errors.append(f"name {spec.name!r} must be lowercase kebab-case")
    entry = pathlib.PurePosixPath(spec.entrypoint)
    if entry.parts[:1] != ("tests",) or entry.suffix not in ENTRYPOINT_SUFFIXES:
        errors.append(f"entrypoint {spec.entrypoint} must be a .c/.cpp file under tests/")
    if not entry.stem.endswith("Test"):
        errors.append(f"entrypoint {spec.entrypoint} must end in Test{entry.suffix}")
    for label, value in (("entrypoint", spec.entrypoint), ("responsibility", spec.responsibility)):
        if not (root / value).is_file():
            errors.append(f"{label} file does not exist: {value}")
    if not spec.contract.strip():
        errors.append("contract must describe the observable behavior under test")
    if spec.ranks < 1:
        errors.append("ranks must be positive")
    return errors + validate_uniqueness(root, spec)


def validate_uniqueness(root: pathlib.Path, spec: TestSpec) -> list[str]:
    errors: list[str] = []
    quality = read_json(root / "plan" / "quality.json")
    test_map = read_json(root / "plan" / "test_map.json")
    known_ids = {str(item.get("id")) for item in quality.get("tests", []) if isinstance(item, dict)}
    known_ids |= {str(item.get("id")) for item in test_map.get("cases", []) if isinstance(item, dict)}
    if spec.test_id in known_ids:
        errors.append(f"test id already exists: {spec.test_id}")
    cmake_text = "\n".join(
        (root / path).read_text(encoding="utf-8") for path in (TARGETS_FILE, REGISTRATION_FILE)
    )
    if re.search(rf"\b{re.escape(spec.test_id)}\b", cmake_text):
        errors.append(f"test id already registered in CMake: {spec.test_id}")
    if re.search(rf"\b{re.escape(spec.target)}\b", cmake_text):
        errors.append(f"CMake target already exists: {spec.target}")
    return errors


def target_block(spec: TestSpec) -> str:
    includes = " ${CMAKE_CURRENT_SOURCE_DIR}/src"
    if spec.include_tests:
        includes = (
            "\n    ${CMAKE_CURRENT_SOURCE_DIR}/src\n    ${CMAKE_CURRENT_SOURCE_DIR}/tests"
        )
    return (
        f"add_executable({spec.target}\n"
        f"    {spec.entrypoint}\n"
        ")\n"
        f"target_link_libraries({spec.target} PRIVATE blitzar)\n"
        f"target_compile_features({spec.target} PRIVATE cxx_std_20)\n"
        f"target_include_directories({spec.target} PRIVATE{includes})\n"
        f"blitzar_enable_warnings({spec.target})\n"
        "\n"
    )


def insert_target(text: str, spec: TestSpec) -> str:
    anchor = text.find(TEST_TARGET_LIST)
    if anchor < 0:
        raise ValueError(f"{TARGETS_FILE}: cannot find '{TEST_TARGET_LIST}' anchor")
    return text[:anchor] + target_block(spec) + text[anchor:]


def insert_registration(text: str, spec: TestSpec) -> str:
    lines = text.split("\n")
    anchors = [index for index, line in enumerate(lines) if SINGLE_LINE_ADD_TEST.match(line)]
    if not anchors:
        raise ValueError(f"{REGISTRATION_FILE}: cannot find a top-level add_test anchor")
    lines.insert(anchors[-1] + 1, f"add_test(NAME {spec.test_id} COMMAND {spec.target})")
    return "\n".join(lines)


def planned_files(root: pathlib.Path, spec: TestSpec) -> dict[pathlib.Path, str]:
    quality = read_json(root / "plan" / "quality.json")
    test_map = read_json(root / "plan" / "test_map.json")
    quality["tests"] = [
        *quality.get("tests", []),
        {"id": spec.test_id, "name": spec.name, "command": spec.target, "phase": spec.phase},
    ]
    test_map["cases"] = [
        *test_map.get("cases", []),
        {
            "id": spec.test_id,
            "entrypoint": spec.entrypoint,
            "responsibility": spec.responsibility,
            "mode": spec.mode,
            "ranks": spec.ranks,
            "phase": spec.phase,
            "contract": spec.contract,
        },
    ]
    targets = root / TARGETS_FILE
    registration = root / REGISTRATION_FILE
    return {
        root / "plan" / "quality.json": json.dumps(quality, indent=2, ensure_ascii=False) + "\n",
        root / "plan" / "test_map.json": json.dumps(test_map, indent=2, ensure_ascii=False) + "\n",
        targets: insert_target(targets.read_text(encoding="utf-8"), spec),
        registration: insert_registration(registration.read_text(encoding="utf-8"), spec),
    }


def scaffold(root: pathlib.Path, spec: TestSpec, dry_run: bool = False) -> list[str]:
    """Write all four registrations; return gate errors (empty on success)."""
    errors = validate_spec(root, spec)
    if errors:
        return errors
    files = planned_files(root, spec)
    if dry_run:
        return []
    originals = {path: path.read_text(encoding="utf-8") for path in files}
    for path, content in files.items():
        path.write_text(content, encoding="utf-8")
    gate_errors = run_test_suite_gate(root)
    if gate_errors:
        for path, content in originals.items():
            path.write_text(content, encoding="utf-8")
    return gate_errors


def parse_arguments(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--root", type=pathlib.Path, default=pathlib.Path(__file__).resolve().parents[2])
    parser.add_argument("--phase", required=True, help="plan phase, e.g. P10")
    parser.add_argument("--id", dest="test_id", help="explicit id; default: next free id in the phase")
    parser.add_argument("--entrypoint", required=True, help="tests/.../SomethingTest.cpp")
    parser.add_argument("--responsibility", help="responsibility file; default: the entrypoint")
    parser.add_argument("--name", required=True, help="kebab-case CTest name")
    parser.add_argument("--contract", required=True, help="observable behavior the test proves")
    parser.add_argument("--target", help="CMake target; default derived from the entrypoint")
    parser.add_argument("--mode", default="qualification")
    parser.add_argument("--ranks", type=int, default=1)
    parser.add_argument("--include-tests", action="store_true", help="also add tests/ to includes")
    parser.add_argument("--dry-run", action="store_true", help="validate without writing")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    arguments = parse_arguments(argv)
    root = arguments.root.resolve()
    try:
        phase = str(arguments.phase)
        if PHASE_PATTERN.fullmatch(phase) is None:
            raise ValueError(f"phase {phase!r} must look like P10")
        spec = TestSpec(
            test_id=arguments.test_id or next_test_id(root, phase),
            name=arguments.name,
            phase=phase,
            entrypoint=arguments.entrypoint,
            responsibility=arguments.responsibility or arguments.entrypoint,
            target=arguments.target or default_target(arguments.entrypoint),
            mode=arguments.mode,
            ranks=arguments.ranks,
            contract=arguments.contract,
            include_tests=arguments.include_tests,
        )
        errors = scaffold(root, spec, dry_run=arguments.dry_run)
    except (OSError, ValueError, json.JSONDecodeError, KeyError, TypeError) as error:
        print(f"test-scaffold: {error}", file=sys.stderr)
        return 1

    if errors:
        for error in errors:
            print(f"test-scaffold: {error}", file=sys.stderr)
        return 1

    verb = "would register" if arguments.dry_run else "registered"
    print(f"test-scaffold: {verb} {spec.test_id} ({spec.target}) in 4 files")
    print(f"test-scaffold: run with: ctest --test-dir ../.blitzar-build -R '^{spec.test_id}$'")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
