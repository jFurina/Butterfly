"""Butterfly flapping-wing simulation using PteraSoftware v5.0.0.

Simulates a butterfly with forewing and hindwing pairs, using the unsteady
ring vortex lattice method (UVLM). Each wing pair is symmetric about the
body axis. The hindwing flaps with a calculated phase difference relative
to the forewing based on wing spacing, flight speed, and frequency.
"""

import csv
import os

import numpy as np

import pterasoftware as ps

# ---------------------------------------------------------------------------
# Flapping motion parameters
# ---------------------------------------------------------------------------
frequency = 5       # Hz
amplitude = 30      # degrees
period = 1 / frequency

# ---------------------------------------------------------------------------
# Geometry – Forewing
# Use a small y-offset so the symmetry plane is non-coincident with the wing
# axes' yz plane, producing type-5 symmetry. Type 5 splits each Wing into an
# original and a reflected copy, which is required for variable-geometry
# (flapping) simulations where the wing rotates about its root.
# ---------------------------------------------------------------------------
body_half_width = 0.005

forewing = ps.geometry.wing.Wing(
    wing_cross_sections=[
        ps.geometry.wing_cross_section.WingCrossSection(
            airfoil=ps.geometry.airfoil.Airfoil(name="naca0012"),
            num_spanwise_panels=6,
            chord=0.08,
            spanwise_spacing="cosine",
            control_surface_symmetry_type="asymmetric",
        ),
        ps.geometry.wing_cross_section.WingCrossSection(
            airfoil=ps.geometry.airfoil.Airfoil(name="naca0012"),
            num_spanwise_panels=6,
            chord=0.07,
            Lp_Wcsp_Lpp=(0.02, 0.08, 0.0),
            spanwise_spacing="cosine",
            control_surface_symmetry_type="asymmetric",
        ),
        ps.geometry.wing_cross_section.WingCrossSection(
            airfoil=ps.geometry.airfoil.Airfoil(name="naca0012"),
            num_spanwise_panels=None,
            chord=0.05,
            Lp_Wcsp_Lpp=(0.04, 0.15, 0.0),
            spanwise_spacing=None,
            control_surface_symmetry_type="asymmetric",
        ),
    ],
    name="Forewing",
    Ler_Gs_Cgs=(0.0, body_half_width, 0.0),
    symmetric=True,
    symmetryNormal_G=(0.0, 1.0, 0.0),
    symmetryPoint_G_Cg=(0.0, 0.0, 0.0),
    num_chordwise_panels=6,
    chordwise_spacing="uniform",
)

# ---------------------------------------------------------------------------
# Geometry – Hindwing
# ---------------------------------------------------------------------------
hindwing_x = 0.1

hindwing = ps.geometry.wing.Wing(
    wing_cross_sections=[
        ps.geometry.wing_cross_section.WingCrossSection(
            airfoil=ps.geometry.airfoil.Airfoil(name="naca0012"),
            num_spanwise_panels=6,
            chord=0.09,
            spanwise_spacing="cosine",
            control_surface_symmetry_type="asymmetric",
        ),
        ps.geometry.wing_cross_section.WingCrossSection(
            airfoil=ps.geometry.airfoil.Airfoil(name="naca0012"),
            num_spanwise_panels=6,
            chord=0.08,
            Lp_Wcsp_Lpp=(0.01, 0.07, 0.0),
            spanwise_spacing="cosine",
            control_surface_symmetry_type="asymmetric",
        ),
        ps.geometry.wing_cross_section.WingCrossSection(
            airfoil=ps.geometry.airfoil.Airfoil(name="naca0012"),
            num_spanwise_panels=None,
            chord=0.06,
            Lp_Wcsp_Lpp=(0.02, 0.12, 0.0),
            spanwise_spacing=None,
            control_surface_symmetry_type="asymmetric",
        ),
    ],
    name="Hindwing",
    Ler_Gs_Cgs=(hindwing_x, body_half_width, 0.0),
    symmetric=True,
    symmetryNormal_G=(0.0, 1.0, 0.0),
    symmetryPoint_G_Cg=(0.0, 0.0, 0.0),
    num_chordwise_panels=6,
    chordwise_spacing="uniform",
)

# ---------------------------------------------------------------------------
# Airplane
# ---------------------------------------------------------------------------
butterfly_airplane = ps.geometry.airplane.Airplane(
    wings=[forewing, hindwing],
    name="Butterfly",
    Cg_GP1_CgP1=(0.0, 0.0, 0.0),
    weight=0.001,
)

# ---------------------------------------------------------------------------
# Phase difference between forewing and hindwing
# ---------------------------------------------------------------------------
wing_distance = hindwing_x
flight_speed = 0.5
phase_difference = (wing_distance / flight_speed) / period * 180.0
print(f"Phase difference between forewing and hindwing: {phase_difference:.1f} degrees")

# ---------------------------------------------------------------------------
# Determine how many wings exist after symmetry processing.
# Type 4 symmetry keeps one Wing per definition; type 5 splits into two.
# ---------------------------------------------------------------------------
num_wings = len(butterfly_airplane.wings)
print(f"Number of wings after symmetry processing: {num_wings}")

# ---------------------------------------------------------------------------
# Build movements – we need one WingMovement per wing in the airplane.
# ---------------------------------------------------------------------------
wing_movements = []

for wing_idx, wing in enumerate(butterfly_airplane.wings):
    is_hindwing = "hindwing" in wing.name.lower()

    flap_phase = phase_difference if is_hindwing else 0.0
    pitch_phase = phase_difference if is_hindwing else 0.0
    pitch_amp = amplitude / 2 if is_hindwing else amplitude / 3

    wcs_movements = []
    for wcs in wing.wing_cross_sections:
        wcs_movements.append(
            ps.movements.wing_cross_section_movement.WingCrossSectionMovement(
                base_wing_cross_section=wcs,
            )
        )

    wing_movements.append(
        ps.movements.wing_movement.WingMovement(
            base_wing=wing,
            wing_cross_section_movements=wcs_movements,
            ampAngles_Gs_to_Wn_ixyz=(amplitude, pitch_amp, 0.0),
            periodAngles_Gs_to_Wn_ixyz=(period, period, 0.0),
            spacingAngles_Gs_to_Wn_ixyz=("sine", "sine", "sine"),
            phaseAngles_Gs_to_Wn_ixyz=(flap_phase, pitch_phase, 0.0),
        )
    )

# ---------------------------------------------------------------------------
# Airplane movement
# ---------------------------------------------------------------------------
airplane_movement = ps.movements.airplane_movement.AirplaneMovement(
    base_airplane=butterfly_airplane,
    wing_movements=wing_movements,
)

# ---------------------------------------------------------------------------
# Operating point
# ---------------------------------------------------------------------------
operating_point = ps.operating_point.OperatingPoint(
    rho=1.225,
    vCg__E=1.5,
    alpha=-5.0,
    beta=0.0,
    nu=15.06e-6,
)

operating_point_movement = ps.movements.operating_point_movement.OperatingPointMovement(
    base_operating_point=operating_point,
)

# ---------------------------------------------------------------------------
# Movement
# ---------------------------------------------------------------------------
movement = ps.movements.movement.Movement(
    airplane_movements=[airplane_movement],
    operating_point_movement=operating_point_movement,
    num_cycles=3,
)

# ---------------------------------------------------------------------------
# Problem & Solver
# ---------------------------------------------------------------------------
problem = ps.problems.UnsteadyProblem(movement=movement)

solver = ps.unsteady_ring_vortex_lattice_method.UnsteadyRingVortexLatticeMethodSolver(
    unsteady_problem=problem,
)

# ---------------------------------------------------------------------------
# Run
# ---------------------------------------------------------------------------
solver.run(
    prescribed_wake=False,
    calculate_streamlines=False,
)

# ---------------------------------------------------------------------------
# Output – logging, plots, visualisation, animation
# ---------------------------------------------------------------------------
ps.set_up_logging(level="Info")
ps.output.log_results(solver=solver)

ps.output.plot_results_versus_time(
    unsteady_solver=solver,
    save=True,
    show=False,
)

ps.output.draw(
    solver=solver,
    scalar_type="lift",
    show_wake_vortices=True,
    save=True,
)

ps.output.animate(
    unsteady_solver=solver,
    scalar_type="lift",
    show_wake_vortices=True,
    save=True,
)

# ---------------------------------------------------------------------------
# Export time-resolved results to CSV
# ---------------------------------------------------------------------------
os.makedirs("data", exist_ok=True)

first_results_step = solver.first_results_step
num_steps = solver.num_steps
delta_time = solver.delta_time
num_airplanes = solver.num_airplanes

first_results_time = delta_time * first_results_step
final_time = delta_time * (num_steps - 1)
num_steps_to_average = num_steps - first_results_step

times = np.linspace(first_results_time, final_time, num_steps_to_average, endpoint=True)

forces_W = np.zeros((num_airplanes, 3, num_steps_to_average), dtype=float)
forceCoefficients_W = np.zeros((num_airplanes, 3, num_steps_to_average), dtype=float)
moments_W_CgP1 = np.zeros((num_airplanes, 3, num_steps_to_average), dtype=float)
momentCoefficients_W_CgP1 = np.zeros((num_airplanes, 3, num_steps_to_average), dtype=float)

results_step = 0
for step in range(first_results_step, num_steps):
    airplanes = solver.steady_problems[step].airplanes
    for airplane_id, airplane in enumerate(airplanes):
        forces_W[airplane_id, :, results_step] = airplane.forces_W
        forceCoefficients_W[airplane_id, :, results_step] = airplane.forceCoefficients_W
        moments_W_CgP1[airplane_id, :, results_step] = airplane.moments_W_CgP1
        momentCoefficients_W_CgP1[airplane_id, :, results_step] = airplane.momentCoefficients_W_CgP1
    results_step += 1

time_headers = ["Time (s)"]
force_headers = ["Induced Drag (N)", "Side Force (N)", "Lift (N)"]
moment_headers = ["Rolling Moment (Nm)", "Pitching Moment (Nm)", "Yawing Moment (Nm)"]
force_coeff_headers = ["CDi", "CY", "CL"]
moment_coeff_headers = ["Cl", "Cm", "Cn"]

print("Exporting time-resolved data for each airplane...")
for airplane_id, airplane in enumerate(solver.steady_problems[0].airplanes):
    name_tag = airplane.name.replace(" ", "_")

    for label, headers, data_array in [
        ("forces", force_headers, forces_W),
        ("moments", moment_headers, moments_W_CgP1),
        ("force_coefficients", force_coeff_headers, forceCoefficients_W),
        ("moment_coefficients", moment_coeff_headers, momentCoefficients_W_CgP1),
    ]:
        rows = np.column_stack((times, data_array[airplane_id].T))
        filename = f"data/{name_tag}_{label}.csv"
        try:
            with open(filename, "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(time_headers + headers)
                writer.writerows(rows)
            print(f"  {airplane.name} → {filename}")
        except Exception as e:
            print(f"  Error writing {filename}: {e}")

# ---------------------------------------------------------------------------
# Export final averaged results
# ---------------------------------------------------------------------------
print("Exporting final averaged results...")

is_static = movement.static
all_headers = force_headers + moment_headers + force_coeff_headers + moment_coeff_headers

if is_static:
    final_forces = problem.finalForces_W
    final_moments = problem.finalMoments_W_CgP1
    final_force_coeffs = problem.finalForceCoefficients_W
    final_moment_coeffs = problem.finalMomentCoefficients_W_CgP1
else:
    final_forces = problem.finalMeanForces_W
    final_moments = problem.finalMeanMoments_W_CgP1
    final_force_coeffs = problem.finalMeanForceCoefficients_W
    final_moment_coeffs = problem.finalMeanMomentCoefficients_W_CgP1

for airplane_id, airplane in enumerate(solver.steady_problems[0].airplanes):
    name_tag = airplane.name.replace(" ", "_")
    row = list(final_forces[airplane_id]) + list(final_moments[airplane_id]) + \
          list(final_force_coeffs[airplane_id]) + list(final_moment_coeffs[airplane_id])

    filename = f"data/{name_tag}_final_results.csv"
    try:
        with open(filename, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(all_headers)
            writer.writerow(row)
        print(f"  {airplane.name} → {filename}")
    except Exception as e:
        print(f"  Error writing {filename}: {e}")

print("Butterfly simulation completed successfully!")
