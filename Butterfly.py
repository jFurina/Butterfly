"""This script simulates a butterfly with two pairs of short and wide, nearly
circular wings connected by a rod.

The butterfly has a forewing and hindwing pair, with each wing designed to be
short and wide to resemble real butterfly wings. The wings are connected by a
central rod that acts as the body of the butterfly.
"""

import numpy as np

import pterasoftware as ps


# Define the flapping motion parameters
frequency = 5  # Flapping frequency in Hz, moving para
amplitude = 30  # Flapping amplitude in degrees
period = 1 / frequency  # Flapping period in seconds

# Create the forewing (front wing pair) with short and wide shape
forewing = ps.geometry.Wing(
    name="Forewing",
    symmetric=True,
    chordwise_spacing="uniform",
    num_chordwise_panels=6,  # 涡格数量
    x_le=0.0,  # Position at the front
    y_le=0.0,
    wing_cross_sections=[
        ps.geometry.WingCrossSection(
            twist=0.0,
            chord=0.08,  # Increased chord for wider wing
            airfoil=ps.geometry.Airfoil(name="naca0012"),
            num_spanwise_panels=6,
            spanwise_spacing="cosine",
        ),
        ps.geometry.WingCrossSection(
            x_le=0.02,   # Reduced sweep for more realistic shape
            y_le=0.08,   # Shorter span for compact wing
            z_le=0.0,
            chord=0.07,  # Consistently wide chord
            twist=0.0,
            airfoil=ps.geometry.Airfoil(name="naca0012"),
            num_spanwise_panels=6,
            spanwise_spacing="cosine",
        ),
        ps.geometry.WingCrossSection(
            x_le=0.04,   # Reduced sweep
            y_le=0.15,   # Shorter span
            z_le=0.0,
            chord=0.05,  # Tapered but still wide
            twist=0.0,
            airfoil=ps.geometry.Airfoil(name="naca0012"),
        ),
    ],
)

# Create the hindwing (rear wing pair) with short and wide shape
hindwing = ps.geometry.Wing(
    name="Hindwing",
    symmetric=True,
    chordwise_spacing="uniform",
    num_chordwise_panels=6,
    x_le=0.1,  # Position further behind to avoid overlap with forewing
    y_le=0.0,
    wing_cross_sections=[
        ps.geometry.WingCrossSection(
            twist=0.0,
            chord=0.09,  # Even wider than forewing
            airfoil=ps.geometry.Airfoil(name="naca0012"),
            num_spanwise_panels=6,
            spanwise_spacing="cosine",
        ),
        ps.geometry.WingCrossSection(
            x_le=0.01,
            y_le=0.07,   # Shorter span than original
            z_le=0.0,
            chord=0.08,  # Wide chord
            twist=0.0,
            airfoil=ps.geometry.Airfoil(name="naca0012"),
            num_spanwise_panels=6,
            spanwise_spacing="cosine",
        ),
        ps.geometry.WingCrossSection(
            x_le=0.02,
            y_le=0.12,   # Shorter span
            z_le=0.0,
            chord=0.06,  # Tapered but wide
            twist=0.0,
            airfoil=ps.geometry.Airfoil(name="naca0012"),
        ),
    ],
)

# Function to check for spatial overlap between wings
def check_wing_overlap(wing1, wing2):
    """Check if two wings overlap in space"""
    # Get the bounding boxes of both wings
    # For simplicity, we'll check if their root cross sections are too close
    root1_x = wing1.x_le
    root2_x = wing2.x_le
    root1_y = wing1.y_le
    root2_y = wing2.y_le

    # Calculate distance between wing roots
    distance = np.sqrt((root1_x - root2_x)**2 + (root1_y - root2_y)**2)

    # If distance is less than a threshold, they overlap
    # This is a simplified check - in reality, you would need to check the full 3D geometry
    threshold = 0.05  # Minimum distance to avoid overlap

    if distance < threshold:
        print(f"Warning: {wing1.name} and {wing2.name} may overlap in space!")
        print(f"Distance between wing roots: {distance:.3f} meters")
        return True
    return False

# Create the butterfly airplane with both wing pairs
butterfly_airplane = ps.geometry.Airplane(
    name="Butterfly",
    x_ref=0.0,
    y_ref=0.0,
    z_ref=0.0,
    weight=0.001,  # Very small weight for insect scale
    wings=[forewing, hindwing],
)

# Check for overlap between forewing and hindwing
check_wing_overlap(forewing, hindwing)

# Define the wing movements for the forewing
forewing_movement = ps.movement.WingMovement(
    base_wing=butterfly_airplane.wings[0],
    wing_cross_sections_movements=[
        ps.movement.WingCrossSectionMovement(
            base_wing_cross_section=butterfly_airplane.wings[0].wing_cross_sections[0],
        ),
        ps.movement.WingCrossSectionMovement(
            base_wing_cross_section=butterfly_airplane.wings[0].wing_cross_sections[1],
            sweeping_amplitude=amplitude,
            sweeping_period=period,
            sweeping_spacing="sine",
            pitching_amplitude=amplitude/3,
            pitching_period=period,
            pitching_spacing="sine",
        ),
        ps.movement.WingCrossSectionMovement(
            base_wing_cross_section=butterfly_airplane.wings[0].wing_cross_sections[2],
            sweeping_amplitude=amplitude,
            sweeping_period=period,
            sweeping_spacing="sine",
            pitching_amplitude=amplitude/3,
            pitching_period=period,
            pitching_spacing="sine",
        ),
    ],
)

# Calculate phase difference based on wing distance, flight speed, and frequency
# Phase difference = (wing distance / flight speed) / period * 180 degrees
wing_distance = hindwing.x_le - forewing.x_le   # Distance between forewing and hindwing in meters
flight_speed = 0.5   # Flight velocity in m/s, moving para
phase_difference = (wing_distance / flight_speed) / period * 180
print(f"Phase difference between forewing and hindwing: {phase_difference:.1f} degrees")

# Define a custom function for phase-shifted motion
def phase_shifted_sine(phase_degrees):
    """Create a custom function with phase shift"""
    def func(x):
        return np.sin(x + np.radians(phase_degrees))
    return func

# Define the wing movements for the hindwing with a calculated phase difference to create coupled motion
hindwing_movement = ps.movement.WingMovement(
    base_wing=butterfly_airplane.wings[1],
    wing_cross_sections_movements=[
        ps.movement.WingCrossSectionMovement(
            base_wing_cross_section=butterfly_airplane.wings[1].wing_cross_sections[0],
        ),
        ps.movement.WingCrossSectionMovement(
            base_wing_cross_section=butterfly_airplane.wings[1].wing_cross_sections[1],
            sweeping_amplitude=amplitude,
            sweeping_period=period,
            sweeping_spacing="custom",
            custom_sweep_function=phase_shifted_sine(phase_difference),  # Calculated phase shift
            pitching_amplitude=amplitude/2,
            pitching_period=period,
            pitching_spacing="custom",
            custom_pitch_function=phase_shifted_sine(phase_difference),  # Calculated phase shift
        ),
        ps.movement.WingCrossSectionMovement(
            base_wing_cross_section=butterfly_airplane.wings[1].wing_cross_sections[2],
            sweeping_amplitude=amplitude,
            sweeping_period=period,
            sweeping_spacing="custom",
            custom_sweep_function=phase_shifted_sine(phase_difference),  # Calculated phase shift
            pitching_amplitude=amplitude/2,
            pitching_period=period,
            pitching_spacing="custom",
            custom_pitch_function=phase_shifted_sine(phase_difference),  # Calculated phase shift
        ),
    ],
)

# Create the airplane movement object
airplane_movement = ps.movement.AirplaneMovement(
    base_airplane=butterfly_airplane,
    wing_movements=[forewing_movement, hindwing_movement],
)

# Define the operating point for the butterfly flight
operating_point = ps.operating_point.OperatingPoint(
    density=1.225,  # Air density at sea level
    beta=0.0,       # Sideslip angle
    velocity=1.5,   # Flight velocity in m/s
    alpha=-5.0,      # Angle of attack in degrees
    nu=15.06e-6,    # Kinematic viscosity
)

# Define the operating point movement
operating_point_movement = ps.movement.OperatingPointMovement(
    base_operating_point=operating_point,
)

# Create the movement object
movement = ps.movement.Movement(
    airplane_movements=[airplane_movement],
    operating_point_movement=operating_point_movement,
    num_cycles=3,  # Number of flapping cycles for simulation, moving para
)

# Create the unsteady problem
problem = ps.problems.UnsteadyProblem(movement=movement)

# Create the unsteady ring vortex lattice method solver
solver = ps.unsteady_ring_vortex_lattice_method.UnsteadyRingVortexLatticeMethodSolver(
    unsteady_problem=problem,
)

# Run the simulation
solver.run(
    prescribed_wake=False,  # Use prescribed wake model for faster computation，这个很重要，关系到前后两对翅膀的尾涡是否合并
    calculate_streamlines=False,
)

# Print the results
ps.output.print_unsteady_results(unsteady_solver=solver)

# Plot the results versus time
ps.output.plot_results_versus_time(
    unsteady_solver=solver,
    save=True,
    show=False
)

# Draw the results
ps.output.draw(
    solver=solver,
    scalar_type="lift",
    show_wake_vortices=True,
    save=True
)

# ... existing code ...

# Animate the results
ps.output.animate(
    unsteady_solver=solver,
    scalar_type="lift",
    show_wake_vortices=True,
    save=True
)

# Export time-resolved results to separate CSV files for each wing
import csv
import os
import numpy as np

# Create data directory if it doesn't exist
if not os.path.exists('data'):
    os.makedirs('data')

# Get time step information
first_results_step = solver.first_results_step
num_steps = solver.num_steps
delta_time = solver.delta_time
num_airplanes = solver.num_airplanes

# Create time array
first_results_time_step_time = delta_time * first_results_step
final_time_step_time = delta_time * (num_steps - 1)
num_steps_to_average = num_steps - first_results_step
times = np.linspace(
    first_results_time_step_time,
    final_time_step_time,
    num_steps_to_average,
    endpoint=True,
)

# Initialize matrices to hold the forces, moments, and coefficients at each time step
total_near_field_force_wind_axes = np.zeros((num_airplanes, 3, num_steps_to_average))
total_near_field_force_coefficients_wind_axes = np.zeros((num_airplanes, 3, num_steps_to_average))
total_near_field_moment_wind_axes = np.zeros((num_airplanes, 3, num_steps_to_average))
total_near_field_moment_coefficients_wind_axes = np.zeros((num_airplanes, 3, num_steps_to_average))

# Fill the matrices with data from each time step
results_step = 0
for step in range(first_results_step, num_steps):
    airplanes = solver.steady_problems[step].airplanes
    for airplane_id, airplane in enumerate(airplanes):
        total_near_field_force_wind_axes[airplane_id, :, results_step] = airplane.total_near_field_force_wind_axes
        total_near_field_force_coefficients_wind_axes[
            airplane_id, :, results_step] = airplane.total_near_field_force_coefficients_wind_axes
        total_near_field_moment_wind_axes[airplane_id, :, results_step] = airplane.total_near_field_moment_wind_axes
        total_near_field_moment_coefficients_wind_axes[
            airplane_id, :, results_step] = airplane.total_near_field_moment_coefficients_wind_axes
    results_step += 1

# Define headers for the CSV files
time_headers = ["Time (s)"]
force_headers = ["Induced Drag (N)", "Side Force (N)", "Lift (N)"]
moment_headers = ["Rolling Moment (Nm)", "Pitching Moment (Nm)", "Yawing Moment (Nm)"]
force_coeff_headers = ["CDi", "CY", "CL"]
moment_coeff_headers = ["Cl", "Cm", "Cn"]

# Export time-resolved data for each wing (Forewing and Hindwing)
print("Exporting time-resolved data for each wing...")
for airplane_id, airplane in enumerate(solver.steady_problems[0].airplanes):
    # Prepare data for forces
    force_data = np.column_stack((
        times,
        total_near_field_force_wind_axes[airplane_id, 0, :],  # Induced Drag
        total_near_field_force_wind_axes[airplane_id, 1, :],  # Side Force
        total_near_field_force_wind_axes[airplane_id, 2, :]  # Lift
    ))

    # Save force data
    force_filename = f"data/{airplane.name.replace(' ', '_')}_forces.csv"
    try:
        with open(force_filename, 'w', newline='') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(time_headers + force_headers)
            writer.writerows(force_data)
        print(f"Force data for {airplane.name} exported to {force_filename}")
    except Exception as e:
        print(f"Error exporting force data for {airplane.name}: {e}")

    # Prepare data for moments
    moment_data = np.column_stack((
        times,
        total_near_field_moment_wind_axes[airplane_id, 0, :],  # Rolling Moment
        total_near_field_moment_wind_axes[airplane_id, 1, :],  # Pitching Moment
        total_near_field_moment_wind_axes[airplane_id, 2, :]  # Yawing Moment
    ))

    # Save moment data
    moment_filename = f"data/{airplane.name.replace(' ', '_')}_moments.csv"
    try:
        with open(moment_filename, 'w', newline='') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(time_headers + moment_headers)
            writer.writerows(moment_data)
        print(f"Moment data for {airplane.name} exported to {moment_filename}")
    except Exception as e:
        print(f"Error exporting moment data for {airplane.name}: {e}")

    # Prepare data for force coefficients
    force_coeff_data = np.column_stack((
        times,
        total_near_field_force_coefficients_wind_axes[airplane_id, 0, :],  # CDi
        total_near_field_force_coefficients_wind_axes[airplane_id, 1, :],  # CY
        total_near_field_force_coefficients_wind_axes[airplane_id, 2, :]  # CL
    ))

    # Save force coefficient data
    force_coeff_filename = f"data/{airplane.name.replace(' ', '_')}_force_coefficients.csv"
    try:
        with open(force_coeff_filename, 'w', newline='') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(time_headers + force_coeff_headers)
            writer.writerows(force_coeff_data)
        print(f"Force coefficient data for {airplane.name} exported to {force_coeff_filename}")
    except Exception as e:
        print(f"Error exporting force coefficient data for {airplane.name}: {e}")

    # Prepare data for moment coefficients
    moment_coeff_data = np.column_stack((
        times,
        total_near_field_moment_coefficients_wind_axes[airplane_id, 0, :],  # Cl
        total_near_field_moment_coefficients_wind_axes[airplane_id, 1, :],  # Cm
        total_near_field_moment_coefficients_wind_axes[airplane_id, 2, :]  # Cn
    ))

    # Save moment coefficient data
    moment_coeff_filename = f"data/{airplane.name.replace(' ', '_')}_moment_coefficients.csv"
    try:
        with open(moment_coeff_filename, 'w', newline='') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(time_headers + moment_coeff_headers)
            writer.writerows(moment_coeff_data)
        print(f"Moment coefficient data for {airplane.name} exported to {moment_coeff_filename}")
    except Exception as e:
        print(f"Error exporting moment coefficient data for {airplane.name}: {e}")

# ... existing code ...
# Also export final averaged results for each wing
print("Exporting final averaged results for each wing...")
final_headers = force_headers + moment_headers + force_coeff_headers + moment_coeff_headers

# Check if the problem is static or not
is_static = solver.unsteady_problem.max_period == 0

if is_static:
    forces = solver.unsteady_problem.final_near_field_forces_wind_axes
    moments = solver.unsteady_problem.final_near_field_moments_wind_axes
    force_coefficients = solver.unsteady_problem.final_near_field_force_coefficients_wind_axes
    moment_coefficients = solver.unsteady_problem.final_near_field_moment_coefficients_wind_axes
else:
    forces = solver.unsteady_problem.final_mean_near_field_forces_wind_axes
    moments = solver.unsteady_problem.final_mean_near_field_moments_wind_axes
    force_coefficients = solver.unsteady_problem.final_mean_near_field_force_coefficients_wind_axes
    moment_coefficients = solver.unsteady_problem.final_mean_near_field_moment_coefficients_wind_axes

for airplane_id, airplane in enumerate(solver.steady_problems[0].airplanes):
    # Get final averaged data for this airplane
    these_forces = forces[airplane_id]
    these_moments = moments[airplane_id]
    these_force_coefficients = force_coefficients[airplane_id]
    these_moment_coefficients = moment_coefficients[airplane_id]

    # Create data row
    final_data_row = [
        these_forces[0], these_forces[1], these_forces[2],  # Induced Drag, Side Force, Lift
        these_moments[0], these_moments[1], these_moments[2],  # Rolling, Pitching, Yawing Moments
        these_force_coefficients[0], these_force_coefficients[1], these_force_coefficients[2],  # CDi, CY, CL
        these_moment_coefficients[0], these_moment_coefficients[1], these_moment_coefficients[2]  # Cl, Cm, Cn
    ]

    # Write final results to CSV file
    final_filename = f"data/{airplane.name.replace(' ', '_')}_final_results.csv"
    try:
        with open(final_filename, 'w', newline='') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(final_headers)
            writer.writerow(final_data_row)
        print(f"Final results for {airplane.name} exported to {final_filename}")
    except Exception as e:
        print(f"Error exporting final results for {airplane.name}: {e}")

print("Realistic butterfly simulation with short and wide wings completed successfully!")
print("Results have been saved as:")
print("- Figure.png")
print("- Animation.gif")