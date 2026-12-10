// Hello-world for BLITZAR: one circular two-body orbit through the C++ wrapper.
//
// Two bodies of mass 0.5 start one length unit apart with G = 1, so the exact
// relative orbit is a circle of period 2*pi. The example integrates one period
// with the Direct solver and KDK leapfrog, then prints the separation and the
// relative total-energy error. Both should stay close to their initial values;
// the program exits with status 2 if they drift past the stated tolerances.

#include <algorithm>
#include <array>
#include <blitzar/cpp/blitzar.hpp>
#include <cmath>
#include <cstddef>
#include <iomanip>
#include <iostream>
#include <numbers>

namespace {

constexpr std::size_t kBodies = 2;
constexpr int kSteps = 1000;
constexpr int kReportEvery = 100;
constexpr double kGravity = 1.0;
constexpr double kMass = 0.5;
constexpr double kEnergyTolerance = 1.0e-4;
constexpr double kOrbitTolerance = 1.0e-3;

struct OrbitState final {
    std::array<double, kBodies> position_x{};
    std::array<double, kBodies> position_y{};
    std::array<double, kBodies> position_z{};
    std::array<double, kBodies> velocity_x{};
    std::array<double, kBodies> velocity_y{};
    std::array<double, kBodies> velocity_z{};
    std::array<double, kBodies> mass{};
};

[[nodiscard]] double Separation(const OrbitState& state) noexcept
{
    const double dx = state.position_x[1] - state.position_x[0];
    const double dy = state.position_y[1] - state.position_y[0];
    const double dz = state.position_z[1] - state.position_z[0];

    return std::sqrt(dx * dx + dy * dy + dz * dz);
}

[[nodiscard]] double TotalEnergy(const OrbitState& state) noexcept
{
    double kinetic = 0.0;

    for (std::size_t index = 0; index < kBodies; ++index) {
        const double speed_squared = state.velocity_x[index] * state.velocity_x[index] +
                                     state.velocity_y[index] * state.velocity_y[index] +
                                     state.velocity_z[index] * state.velocity_z[index];

        kinetic += 0.5 * state.mass[index] * speed_squared;
    }

    return kinetic - kGravity * state.mass[0] * state.mass[1] / Separation(state);
}

[[nodiscard]] blitzar::Status ReadState(blitzar::Simulation& simulation, OrbitState& state)
{
    return simulation.get_state({state.position_x, state.position_y, state.position_z,
        state.velocity_x, state.velocity_y, state.velocity_z, state.mass});
}

// Each body circles the barycenter at radius 0.5 with speed 0.5; one orbit
// takes 2*pi time units, split into kSteps steps of the Direct solver.
[[nodiscard]] bool Configure(blitzar::Simulation& simulation, OrbitState& state)
{
    state.position_x = {-0.5, 0.5};
    state.velocity_y = {-0.5, 0.5};
    state.mass = {kMass, kMass};

    const double timestep = 2.0 * std::numbers::pi / kSteps;
    const blitzar::ParticleInput input{state.position_x, state.position_y, state.position_z,
        state.velocity_x, state.velocity_y, state.velocity_z, state.mass};

    return simulation.set_solver(blitzar::SolverKind::Direct) == blitzar::Status::Ok &&
           simulation.set_gravity(kGravity, 0.0) == blitzar::Status::Ok &&
           simulation.set_timestep(timestep) == blitzar::Status::Ok &&
           simulation.set_particles(input) == blitzar::Status::Ok;
}

// Steps one full period, printing a row every kReportEvery steps. Returns
// false on any SDK failure; worst_energy_error receives the largest |dE/E0|.
[[nodiscard]] bool Integrate(
    blitzar::Simulation& simulation, OrbitState& state, double& worst_energy_error)
{
    const double initial_energy = TotalEnergy(state);

    std::cout << std::setw(6) << "step" << std::setw(14) << "separation" << std::setw(18)
              << "energy error\n";

    for (int step = 1; step <= kSteps; ++step) {
        if (simulation.step() != blitzar::Status::Ok) {
            return false;
        }

        if (step % kReportEvery != 0) {
            continue;
        }

        if (ReadState(simulation, state) != blitzar::Status::Ok) {
            return false;
        }

        const double energy_error =
            (TotalEnergy(state) - initial_energy) / std::abs(initial_energy);

        std::cout << std::setw(6) << step << std::setw(14) << std::fixed << std::setprecision(6)
                  << Separation(state) << std::setw(17) << std::scientific << std::setprecision(2)
                  << energy_error << '\n';

        worst_energy_error = std::max(worst_energy_error, std::abs(energy_error));
    }

    return true;
}

} // namespace

int main()
{
    blitzar::Context context{};

    if (!context.valid()) {
        std::cerr << "orbit-example: context creation failed\n";

        return 1;
    }

    blitzar::Simulation simulation(context, kBodies);

    OrbitState state{};

    if (!simulation.valid() || !Configure(simulation, state)) {
        std::cerr << "orbit-example: simulation setup failed\n";

        return 1;
    }

    std::cout << "BLITZAR " << blitzar::version() << " - two-body circular orbit\n";

    double worst_energy_error = 0.0;

    if (!Integrate(simulation, state, worst_energy_error)) {
        std::cerr << "orbit-example: integration failed\n";

        return 1;
    }

    if (worst_energy_error > kEnergyTolerance ||
        std::abs(Separation(state) - 1.0) > kOrbitTolerance) {
        std::cerr << "orbit-example: orbit left the expected tolerance\n";

        return 2;
    }

    std::cout << "orbit closed after one period; worst energy error " << worst_energy_error << '\n';

    return 0;
}
