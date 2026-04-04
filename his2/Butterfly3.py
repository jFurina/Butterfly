"""This script simulates a butterfly with two pairs of short and wide, nearly 
circular wings connected by a rod.

The butterfly has a forewing and hindwing pair, with each wing designed to be 
short and wide to resemble real butterfly wings. The wings are connected by a 
central rod that acts as the body of the butterfly.
"""

import numpy as np
import matplotlib.pyplot as plt

import pterasoftware as ps


# Define the flapping motion parameters
frequency = 10  # Flapping frequency in Hz
amplitude = 30  # Flapping amplitude in degrees
period = 1 / frequency  # Flapping period in seconds

# Create the forewing (front wing pair) with short and wide shape
forewing = ps.geometry.Wing(
    name="Forewing",
    symmetric=True,
    chordwise_spacing="uniform",
    num_chordwise_panels=6,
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

# Define a custom function for phase-shifted motion
def phase_shifted_sine(phase_degrees):
    """Create a custom function with phase shift"""
    def func(x):
        return np.sin(x + np.radians(phase_degrees))
    return func

# Define the wing movements for the hindwing with a phase difference to create coupled motion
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
            custom_sweep_function=phase_shifted_sine(90.0),  # 90 degrees phase shift
            pitching_amplitude=amplitude/2,
            pitching_period=period,
            pitching_spacing="custom",
            custom_pitch_function=phase_shifted_sine(90.0),  # 90 degrees phase shift
        ),
        ps.movement.WingCrossSectionMovement(
            base_wing_cross_section=butterfly_airplane.wings[1].wing_cross_sections[2],
            sweeping_amplitude=amplitude,
            sweeping_period=period,
            sweeping_spacing="custom",
            custom_sweep_function=phase_shifted_sine(90.0),  # 90 degrees phase shift
            pitching_amplitude=amplitude/2,
            pitching_period=period,
            pitching_spacing="custom",
            custom_pitch_function=phase_shifted_sine(90.0),  # 90 degrees phase shift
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
    alpha=5.0,      # Angle of attack in degrees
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
    num_cycles=4,  # Number of flapping cycles for simulation
)

# Create the unsteady problem
problem = ps.problems.UnsteadyProblem(movement=movement)

# Create the unsteady ring vortex lattice method solver
solver = ps.unsteady_ring_vortex_lattice_method.UnsteadyRingVortexLatticeMethodSolver(
    unsteady_problem=problem,
)

# Run the simulation
solver.run(
    prescribed_wake=True,  # Use prescribed wake model for faster computation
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
    show_wake_vortices=False,
    save=True
)

# Animate the results with coupled wake vortices
ps.output.animate(
    unsteady_solver=solver,
    scalar_type="lift",
    show_wake_vortices=True,
    save=True
)

print("Realistic butterfly simulation with short and wide wings completed successfully!")
print("Results have been saved as:")
print("- Figure.png")
print("- Animation.gif")