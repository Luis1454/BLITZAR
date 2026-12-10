"""Tests for the four-file test registration scaffold."""

from __future__ import annotations

import dataclasses
import json
import tempfile
import unittest
from pathlib import Path

from tools.gates.test_scaffold import TestSpec, default_target, main, next_test_id, scaffold
from tools.gates.test_suite_gate import run as run_test_suite_gate


TARGETS = """add_executable(blitzar_existing_test
    tests/ExistingTest.cpp
)

set(BLITZAR_TEST_TARGETS
    blitzar_existing_test
)
"""

REGISTRATION = """enable_testing()

add_test(NAME TST-P1-001 COMMAND blitzar_existing_test)

if(BLITZAR_BUILD_EXAMPLES)
    add_test(NAME TST-P2-001 COMMAND blitzar_example)
endif()
"""


class TestScaffoldTests(unittest.TestCase):
    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory()
        self.root = Path(self.directory.name)
        for folder in ("plan", "tests", "cmake"):
            (self.root / folder).mkdir()
        for name in ("ExistingTest.cpp", "ExampleTest.cpp", "NewThingTest.cpp"):
            (self.root / "tests" / name).write_text("int main() { return 0; }\n", encoding="utf-8")
        quality = {
            "tests": [
                {"id": "TST-P1-001", "name": "existing", "command": "blitzar_existing_test", "phase": "P1"},
                {"id": "TST-P2-001", "name": "example", "command": "blitzar_example", "phase": "P2"},
            ],
            "architecture": {
                "thresholds": {
                    "max_parameters": 4,
                    "max_function_lines": 80,
                    "max_functions_per_file": 12,
                    "max_branch_points": 12,
                },
                "source_completeness": {
                    "cmake_files": ["cmake/test_targets.cmake", "cmake/test_registration.cmake"]
                },
            },
        }
        cases = [
            self.case("TST-P1-001", "tests/ExistingTest.cpp"),
            self.case("TST-P2-001", "tests/ExampleTest.cpp"),
        ]
        self.write_json("plan/quality.json", quality)
        self.write_json("plan/test_map.json", {"schema_version": 1, "cases": cases})
        self.write_json("plan/architecture_reviews.json", {"reviews": []})
        (self.root / "cmake" / "test_targets.cmake").write_text(TARGETS, encoding="utf-8")
        (self.root / "cmake" / "test_registration.cmake").write_text(REGISTRATION, encoding="utf-8")
        self.spec = TestSpec(
            test_id="TST-P1-002",
            name="new-thing",
            phase="P1",
            entrypoint="tests/NewThingTest.cpp",
            responsibility="tests/NewThingTest.cpp",
            target="blitzar_new_thing_test",
            mode="qualification",
            ranks=1,
            contract="new thing behaves",
            include_tests=False,
        )

    def tearDown(self) -> None:
        self.directory.cleanup()

    @staticmethod
    def case(test_id: str, entrypoint: str) -> dict[str, object]:
        return {
            "id": test_id,
            "entrypoint": entrypoint,
            "responsibility": entrypoint,
            "mode": "qualification",
            "ranks": 1,
            "contract": "existing contract",
        }

    def write_json(self, relative: str, data: dict[str, object]) -> None:
        text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
        (self.root / relative).write_text(text, encoding="utf-8")

    def read(self, relative: str) -> str:
        return (self.root / relative).read_text(encoding="utf-8")

    def snapshot(self) -> dict[str, str]:
        names = ("plan/quality.json", "plan/test_map.json")
        names += ("cmake/test_targets.cmake", "cmake/test_registration.cmake")
        return {name: self.read(name) for name in names}

    def test_fixture_passes_gate(self) -> None:
        self.assertEqual(run_test_suite_gate(self.root), [])

    def test_scaffold_writes_all_four_files_and_passes_gate(self) -> None:
        self.assertEqual(scaffold(self.root, self.spec), [])

        quality = json.loads(self.read("plan/quality.json"))
        test_map = json.loads(self.read("plan/test_map.json"))
        registration = self.read("cmake/test_registration.cmake")

        self.assertEqual(quality["tests"][-1]["command"], "blitzar_new_thing_test")
        self.assertEqual(test_map["cases"][-1]["contract"], "new thing behaves")
        self.assertIn("add_executable(blitzar_new_thing_test", self.read("cmake/test_targets.cmake"))
        self.assertIn(
            "add_test(NAME TST-P1-001 COMMAND blitzar_existing_test)\n"
            "add_test(NAME TST-P1-002 COMMAND blitzar_new_thing_test)\n",
            registration,
        )
        self.assertEqual(run_test_suite_gate(self.root), [])

    def test_include_tests_adds_tests_directory(self) -> None:
        spec = dataclasses.replace(self.spec, include_tests=True)

        self.assertEqual(scaffold(self.root, spec), [])
        self.assertIn("${CMAKE_CURRENT_SOURCE_DIR}/tests", self.read("cmake/test_targets.cmake"))

    def test_duplicate_id_is_rejected_without_writes(self) -> None:
        before = self.snapshot()
        spec = dataclasses.replace(self.spec, test_id="TST-P1-001")
        errors = scaffold(self.root, spec)

        self.assertTrue(any("already exists" in error for error in errors))
        self.assertEqual(self.snapshot(), before)

    def test_existing_target_is_rejected(self) -> None:
        spec = dataclasses.replace(self.spec, target="blitzar_existing_test")

        self.assertTrue(any("target already exists" in error for error in scaffold(self.root, spec)))

    def test_bad_entrypoint_is_rejected(self) -> None:
        spec = dataclasses.replace(self.spec, entrypoint="src/NewThing.cpp")
        errors = scaffold(self.root, spec)

        self.assertTrue(any("under tests/" in error for error in errors))
        self.assertTrue(any("must end in Test" in error for error in errors))

    def test_phase_mismatch_is_rejected(self) -> None:
        spec = dataclasses.replace(self.spec, test_id="TST-P2-009")

        self.assertTrue(any("TST-P1-NNN" in error for error in scaffold(self.root, spec)))

    def test_dry_run_writes_nothing(self) -> None:
        before = self.snapshot()

        self.assertEqual(scaffold(self.root, self.spec, dry_run=True), [])
        self.assertEqual(self.snapshot(), before)

    def test_next_id_and_default_target(self) -> None:
        self.assertEqual(next_test_id(self.root, "P1"), "TST-P1-002")
        self.assertEqual(next_test_id(self.root, "P7"), "TST-P7-001")
        self.assertEqual(default_target("tests/physics/SphDensityTest.cpp"), "blitzar_sph_density_test")

    def test_command_line_uses_next_free_id(self) -> None:
        arguments = ["--root", str(self.root), "--phase", "P1", "--entrypoint", "tests/NewThingTest.cpp"]
        arguments += ["--name", "new-thing", "--contract", "new thing behaves"]

        self.assertEqual(main(arguments), 0)
        self.assertIn("TST-P1-002", self.read("cmake/test_registration.cmake"))


if __name__ == "__main__":
    unittest.main()
