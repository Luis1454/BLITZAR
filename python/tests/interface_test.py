"""Interface, error-reporting and loader tests for the Python bindings."""

from __future__ import annotations

import math
import os
import threading
import unittest

import numpy as np
from particle_fixtures import ROOT, circular_pair, random_cluster, requires_library

import blitzar


@requires_library
class InterfaceTests(unittest.TestCase):
    def test_inputs_are_copied(self) -> None:
        positions, velocities, masses = circular_pair()

        with blitzar.Simulation(positions, velocities, masses, timestep=1.0e-3) as simulation:
            positions[:] = 99.0
            masses[:] = 99.0
            state = simulation.state()

        np.testing.assert_array_equal(state.positions, circular_pair()[0])
        np.testing.assert_array_equal(state.masses, circular_pair()[2])

    def test_set_particles_replaces_state(self) -> None:
        positions, velocities, masses = circular_pair()

        with blitzar.Simulation(positions, velocities, masses, timestep=1.0e-3) as simulation:
            simulation.step(10)
            simulation.set_particles(positions, velocities, masses)

            np.testing.assert_array_equal(simulation.positions, positions)
            np.testing.assert_array_equal(simulation.velocities, velocities)

    def test_shape_errors_are_value_errors(self) -> None:
        positions, velocities, masses = circular_pair()
        cases = {
            "flat positions": (positions.ravel(), velocities, masses),
            "short velocities": (positions, velocities[:1], masses),
            "column masses": (positions, velocities, masses[:, None]),
            "no particles": (np.empty((0, 3)), np.empty((0, 3)), np.empty(0)),
        }
        for label, arguments in cases.items():
            with self.subTest(label), self.assertRaises(ValueError):
                blitzar.Simulation(*arguments, timestep=1.0e-3)

    def test_unknown_solver_name_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "unknown solver"):
            blitzar.Simulation(*circular_pair(), timestep=1.0e-3, solver="magic")

    def test_library_rejections_carry_status(self) -> None:
        positions, velocities, _ = circular_pair()
        cases = {
            "zero timestep": ({"timestep": 0.0}, np.array([0.5, 0.5])),
            "negative softening": ({"timestep": 1.0e-3, "softening": -1.0}, np.array([0.5, 0.5])),
            "nan mass": ({"timestep": 1.0e-3}, np.array([0.5, math.nan])),
        }
        for label, (options, masses) in cases.items():
            with self.subTest(label), self.assertRaises(blitzar.BlitzarError) as caught:
                blitzar.Simulation(positions, velocities, masses, **options)
            self.assertEqual(caught.exception.status, blitzar.Status.INVALID_ARGUMENT)

    def test_coincident_particles_report_singularity(self) -> None:
        _, velocities, masses = circular_pair()

        with blitzar.Simulation(
            np.zeros((2, 3)), velocities, masses, timestep=1.0e-3
        ) as simulation:
            with self.assertRaises(blitzar.BlitzarError) as caught:
                simulation.step()

        self.assertEqual(caught.exception.status, blitzar.Status.SINGULARITY)

    def test_closed_simulation_rejects_use(self) -> None:
        simulation = blitzar.Simulation(*circular_pair(), timestep=1.0e-3)
        simulation.close()
        simulation.close()

        self.assertTrue(simulation.closed)
        with self.assertRaisesRegex(RuntimeError, "closed"):
            simulation.step()
        with self.assertRaisesRegex(RuntimeError, "closed"):
            simulation.state()

    def test_concurrent_steps_are_serialized(self) -> None:
        positions, velocities, masses = random_cluster(16, seed=9)
        with blitzar.Simulation(positions, velocities, masses, timestep=1.0e-3) as serial:
            serial.step(40)
            expected = serial.state()

        errors: list[BaseException] = []
        with blitzar.Simulation(positions, velocities, masses, timestep=1.0e-3) as shared:

            def advance() -> None:
                try:
                    shared.step(10)
                except BaseException as error:  # surfaced by the assertion below
                    errors.append(error)

            workers = [threading.Thread(target=advance) for _ in range(4)]
            for worker in workers:
                worker.start()
            for worker in workers:
                worker.join()
            actual = shared.state()

        self.assertEqual(errors, [])
        np.testing.assert_array_equal(actual.positions, expected.positions)


class LoaderTests(unittest.TestCase):
    def test_missing_library_raises_actionable_import_error(self) -> None:
        from blitzar import abi

        previous = os.environ.get(abi.LIBRARY_ENVIRONMENT_VARIABLE)
        os.environ[abi.LIBRARY_ENVIRONMENT_VARIABLE] = str(ROOT / "does-not-exist.so")
        try:
            candidates = [path for path in abi.library_candidates() if path.is_file()]
            if candidates:
                self.skipTest("a bundled library is present")
            with self.assertRaisesRegex(ImportError, "BLITZAR_BUILD_SHARED"):
                abi.load_library()
        finally:
            if previous is None:
                del os.environ[abi.LIBRARY_ENVIRONMENT_VARIABLE]
            else:
                os.environ[abi.LIBRARY_ENVIRONMENT_VARIABLE] = previous

    def test_structure_layouts_match_the_c_header(self) -> None:
        import ctypes

        from blitzar import abi

        if ctypes.sizeof(ctypes.c_void_p) != 8:
            self.skipTest("layout sizes below are for 64-bit platforms")
        self.assertEqual(ctypes.sizeof(abi.ParticleInputV2), 72)
        self.assertEqual(ctypes.sizeof(abi.ParticleOutputV2), 72)
        self.assertEqual(ctypes.sizeof(abi.BarnesHutConfigV2), 48)
        self.assertEqual(ctypes.sizeof(abi.CapabilitiesV2), 24)


if __name__ == "__main__":
    unittest.main()
