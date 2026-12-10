"""Numerical-reference and metadata tests for the Python bindings."""

from __future__ import annotations

import json
import math
import unittest

import numpy as np
from particle_fixtures import ROOT, circular_pair, random_cluster, requires_library

import blitzar


def total_energy(positions: np.ndarray, velocities: np.ndarray, masses: np.ndarray) -> float:
    kinetic = 0.5 * float(np.sum(masses * np.sum(velocities**2, axis=1)))
    potential = 0.0
    for first in range(len(masses)):
        for second in range(first + 1, len(masses)):
            distance = float(np.linalg.norm(positions[first] - positions[second]))
            potential -= masses[first] * masses[second] / distance
    return kinetic + potential


def reference_kdk(
    particles: tuple[np.ndarray, np.ndarray, np.ndarray], timestep: float, steps: int
) -> tuple[np.ndarray, np.ndarray]:
    """Independent NumPy oracle: unsoftened direct summation with KDK leapfrog."""
    positions, velocities, masses = particles

    def acceleration(points: np.ndarray) -> np.ndarray:
        delta = points[None, :, :] - points[:, None, :]
        squared = np.sum(delta**2, axis=-1)
        np.fill_diagonal(squared, 1.0)
        inverse = squared**-1.5
        np.fill_diagonal(inverse, 0.0)
        return np.sum(delta * (masses[None, :, None] * inverse[:, :, None]), axis=1)

    x, v = positions.copy(), velocities.copy()
    for _ in range(steps):
        v += 0.5 * timestep * acceleration(x)
        x += timestep * v
        v += 0.5 * timestep * acceleration(x)
    return x, v


@requires_library
class MetadataTests(unittest.TestCase):
    def test_versions_match_the_frozen_manifest(self) -> None:
        manifest = json.loads((ROOT / "plan" / "manifest.json").read_text(encoding="utf-8"))

        self.assertEqual(blitzar.version(), manifest["product_version"])
        self.assertEqual(blitzar.plan_version(), manifest["plan_version"])

    def test_capabilities_report_cpu_direct(self) -> None:
        report = blitzar.capabilities()

        self.assertIn(blitzar.Solver.DIRECT, report.implemented_solvers)
        self.assertIn("cpu", report.compiled_backends)
        self.assertTrue(report.implemented_solvers.isdisjoint(report.unsupported_solvers))


@requires_library
class NumericalTests(unittest.TestCase):
    def test_circular_orbit_closes_after_one_period(self) -> None:
        positions, velocities, masses = circular_pair()
        initial = total_energy(positions, velocities, masses)

        with blitzar.Simulation(
            positions, velocities, masses, timestep=2.0 * math.pi / 1000
        ) as simulation:
            simulation.step(1000)
            state = simulation.state()

        separation = float(np.linalg.norm(state.positions[1] - state.positions[0]))
        energy_error = abs(total_energy(*state) - initial) / abs(initial)

        self.assertLess(abs(separation - 1.0), 1.0e-3)
        self.assertLess(energy_error, 1.0e-8)
        np.testing.assert_allclose(state.positions, positions, atol=1.0e-4)

    def test_direct_solver_matches_numpy_kdk_reference(self) -> None:
        positions, velocities, masses = random_cluster(8, seed=3)
        expected_x, expected_v = reference_kdk((positions, velocities, masses), 1.0e-3, 50)

        with blitzar.Simulation(positions, velocities, masses, timestep=1.0e-3) as simulation:
            simulation.step(50)
            state = simulation.state()

        np.testing.assert_allclose(state.positions, expected_x, rtol=0.0, atol=1.0e-12)
        np.testing.assert_allclose(state.velocities, expected_v, rtol=0.0, atol=1.0e-12)
        np.testing.assert_array_equal(state.masses, masses)

    def test_barnes_hut_approaches_direct_for_small_opening_angle(self) -> None:
        positions, velocities, masses = random_cluster(64, seed=11)
        settings = blitzar.BarnesHut(opening_angle=0.2)

        with blitzar.Simulation(positions, velocities, masses, timestep=1.0e-3) as direct:
            direct.step(20)
            expected = direct.positions
        with blitzar.Simulation(
            positions, velocities, masses, timestep=1.0e-3, solver="barnes_hut", barnes_hut=settings
        ) as tree:
            tree.step(20)
            actual = tree.positions

        np.testing.assert_allclose(actual, expected, rtol=0.0, atol=1.0e-6)

    def test_every_implemented_solver_steps_to_finite_state(self) -> None:
        positions, velocities, masses = random_cluster(32, seed=5)
        for solver in sorted(blitzar.capabilities().implemented_solvers):
            with self.subTest(solver=solver.name):
                with blitzar.Simulation(
                    positions, velocities, masses, timestep=1.0e-3, solver=solver
                ) as simulation:
                    simulation.step(3)
                    state = simulation.state()
                self.assertTrue(np.all(np.isfinite(state.positions)))
                self.assertTrue(np.all(np.isfinite(state.velocities)))

    def test_repeated_runs_are_bitwise_identical(self) -> None:
        positions, velocities, masses = random_cluster(48, seed=7)
        for solver in (blitzar.Solver.DIRECT, blitzar.Solver.BARNES_HUT):
            runs = []
            for _ in range(2):
                with blitzar.Simulation(
                    positions, velocities, masses, timestep=1.0e-3, solver=solver, seed=42
                ) as simulation:
                    simulation.step(25)
                    runs.append(simulation.state())
            with self.subTest(solver=solver.name):
                np.testing.assert_array_equal(runs[0].positions, runs[1].positions)
                np.testing.assert_array_equal(runs[0].velocities, runs[1].velocities)


if __name__ == "__main__":
    unittest.main()
