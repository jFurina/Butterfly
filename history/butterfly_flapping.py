"""
Butterfly flapping simulation using PteraSoftware's unsteady ring vortex lattice method.

Features
- Two wing pairs (fore and hind), each mirrored across the body (symmetric wings).
- A rigid body "rod" along the symmetry axis is modeled by sharing the same root
  location for both wings; only the tip sections flap.
- Adjustable geometry and motion parameters via CLI flags.
- Optional phase difference between fore and hind wing flapping via custom functions.
- Aggregated outputs (forces, moments, coefficients) for the entire insect.

Usage (examples)
  python butterfly_flapping.py --velocity 2.0 --period 0.04 --sweep-amplitude 35 
  python butterfly_flapping.py --hind-lag-deg 20 --animate --save

Notes
- Axes follow PteraSoftware's convention: +x aft, +y starboard, +z up.
- Wing "sweeping" is rotation about body x; "pitching" about body y; "heaving" about body z.
- Typical flapping modeled here uses sweeping (stroke) and pitching (feathering).
"""

import argparse
import numpy as np

import pterasoftware as ps


def build_butterfly(
    
    # Geometry (all in meters and degrees)
    fore_root_chord: float,
    fore_tip_chord: float,
    fore_span_half: float,
    hind_root_chord: float,
    hind_tip_chord: float,
    hind_span_half: float,
    fore_x_le: float,
    fore_z_le: float,
    hind_x_le: float,
    hind_z_le: float,
    airfoil_fore: str,
    airfoil_hind: str,
    chordwise_panels: int,
    spanwise_panels: int,

    # Kinematics
    sweep_amplitude_deg: float,
    pitch_amplitude_deg: float,
    period_s: float,
    hind_lag_deg: float,
    stroke_plane_tilt_deg: float,

    # Operating point
    velocity: float,
    alpha: float,
    beta: float,
    density: float,
    nu: float,
):
    """Construct the insect (airplane), its movement, and operating point movement.

    Returns movement and a human-readable dict of parameters.
    """

    # Airfoils
    fore_airfoil = ps.geometry.Airfoil(name=airfoil_fore)
    hind_airfoil = ps.geometry.Airfoil(name=airfoil_hind)

    # Helper to make a symmetric wing with two sections: root at y=0 and tip at y=span.
    def make_wing(name: str, x_le: float, z_le: float, root_chord: float, tip_chord: float, span_half: float, airfoil: ps.geometry.Airfoil):
        return ps.geometry.Wing(
            name=name,
            x_le=x_le,
            y_le=0.0,
            z_le=z_le,
            symmetric=True,
            num_chordwise_panels=chordwise_panels,
            chordwise_spacing="uniform",
            wing_cross_sections=[
                ps.geometry.WingCrossSection(
                    x_le=0.0,
                    y_le=0.0,
                    z_le=0.0,
                    chord=root_chord,
                    twist=0.0,
                    airfoil=airfoil,
                    num_spanwise_panels=spanwise_panels,
                    spanwise_spacing="cosine",
                ),
                ps.geometry.WingCrossSection(
                    x_le=0.0,
                    y_le=span_half,
                    z_le=0.0,
                    chord=tip_chord,
                    twist=0.0,
                    airfoil=airfoil,
                ),
            ],
        )

    fore_wing = make_wing(
        name="Fore Wing",
        x_le=fore_x_le,
        z_le=fore_z_le,
        root_chord=fore_root_chord,
        tip_chord=fore_tip_chord,
        span_half=fore_span_half,
        airfoil=fore_airfoil,
    )

    hind_wing = make_wing(
        name="Hind Wing",
        x_le=hind_x_le,
        z_le=hind_z_le,
        root_chord=hind_root_chord,
        tip_chord=hind_tip_chord,
        span_half=hind_span_half,
        airfoil=hind_airfoil,
    )

    # Assemble the airplane (insect). s_ref/c_ref/b_ref will be set from first wing.
    insect = ps.geometry.Airplane(
        name="Butterfly",
        x_ref=0.0,
        y_ref=0.0,
        z_ref=0.0,
        wings=[fore_wing, hind_wing],
    )

    # Kinematics: Model stroke as sweeping, feathering as pitching.
    # Add an optional stroke-plane tilt by biasing heave base (couples sweep & heave).
    # Phase lag between fore and hind is implemented via custom functions.
    omega = 2.0 * np.pi / period_s
    lag_rad = np.deg2rad(hind_lag_deg)
    tilt_rad = np.deg2rad(stroke_plane_tilt_deg)

    # Base functions with phase.
    def sin_with_phase(phi):
        return lambda t: np.sin(t + phi)

    # Root sections do not move (required by movement API).
    fore_root_move = ps.movement.WingCrossSectionMovement(
        base_wing_cross_section=fore_wing.wing_cross_sections[0],
    )
    hind_root_move = ps.movement.WingCrossSectionMovement(
        base_wing_cross_section=hind_wing.wing_cross_sections[0],
    )

    # Tip movements: sweeping and pitching with optional heave coupling via tilt.
    fore_tip_move = ps.movement.WingCrossSectionMovement(
        base_wing_cross_section=fore_wing.wing_cross_sections[1],
        sweeping_amplitude=sweep_amplitude_deg,
        sweeping_period=period_s,
        sweeping_spacing="custom",
        custom_sweep_function=sin_with_phase(0.0),
        pitching_amplitude=pitch_amplitude_deg,
        pitching_period=period_s,
        pitching_spacing="custom",
        custom_pitch_function=sin_with_phase(0.0),
        heaving_amplitude=tilt_rad * 180.0 / np.pi,
        heaving_period=period_s,
        heaving_spacing="custom",
        custom_heave_function=sin_with_phase(0.0),
    )

    hind_tip_move = ps.movement.WingCrossSectionMovement(
        base_wing_cross_section=hind_wing.wing_cross_sections[1],
        sweeping_amplitude=sweep_amplitude_deg,
        sweeping_period=period_s,
        sweeping_spacing="custom",
        custom_sweep_function=sin_with_phase(lag_rad),
        pitching_amplitude=pitch_amplitude_deg,
        pitching_period=period_s,
        pitching_spacing="custom",
        custom_pitch_function=sin_with_phase(lag_rad),
        heaving_amplitude=tilt_rad * 180.0 / np.pi,
        heaving_period=period_s,
        heaving_spacing="custom",
        custom_heave_function=sin_with_phase(lag_rad),
    )

    fore_movement = ps.movement.WingMovement(
        base_wing=fore_wing,
        wing_cross_sections_movements=[fore_root_move, fore_tip_move],
    )
    hind_movement = ps.movement.WingMovement(
        base_wing=hind_wing,
        wing_cross_sections_movements=[hind_root_move, hind_tip_move],
    )

    airplane_movement = ps.movement.AirplaneMovement(
        base_airplane=insect,
        wing_movements=[fore_movement, hind_movement],
    )

    op_point = ps.operating_point.OperatingPoint(
        density=density,
        beta=beta,
        velocity=velocity,
        alpha=alpha,
        nu=nu,
    )

    op_movement = ps.movement.OperatingPointMovement(
        base_operating_point=op_point,
        velocity_amplitude=0.0,
        velocity_period=0.0,
    )

    movement = ps.movement.Movement(
        airplane_movements=[airplane_movement],
        operating_point_movement=op_movement,
        num_steps=None,
        delta_time=None,
    )

    params = {
        "omega": omega,
        "period": period_s,
        "hind_lag_deg": hind_lag_deg,
        "stroke_plane_tilt_deg": stroke_plane_tilt_deg,
        "velocity": velocity,
    }
    return movement, params


def main():
    parser = argparse.ArgumentParser(description="Butterfly flapping simulation")

    # Geometry
    parser.add_argument("--fore-root-chord", type=float, default=0.018)
    parser.add_argument("--fore-tip-chord", type=float, default=0.012)
    parser.add_argument("--fore-span-half", type=float, default=0.03)
    parser.add_argument("--hind-root-chord", type=float, default=0.016)
    parser.add_argument("--hind-tip-chord", type=float, default=0.010)
    parser.add_argument("--hind-span-half", type=float, default=0.028)
    parser.add_argument("--fore-x-le", type=float, default=0.0)
    parser.add_argument("--fore-z-le", type=float, default=0.0)
    parser.add_argument("--hind-x-le", type=float, default=-0.01)
    parser.add_argument("--hind-z-le", type=float, default=0.0)
    parser.add_argument("--airfoil-fore", type=str, default="naca2412")
    parser.add_argument("--airfoil-hind", type=str, default="naca2412")
    parser.add_argument("--chordwise-panels", type=int, default=6)
    parser.add_argument("--spanwise-panels", type=int, default=10)

    # Kinematics
    parser.add_argument("--sweep-amplitude", type=float, default=40.0, help="deg")
    parser.add_argument("--pitch-amplitude", type=float, default=15.0, help="deg")
    parser.add_argument("--period", type=float, default=0.04, help="s")
    parser.add_argument("--hind-lag-deg", type=float, default=20.0)
    parser.add_argument("--stroke-plane-tilt-deg", type=float, default=10.0)

    # Operating point
    parser.add_argument("--velocity", type=float, default=0.5, help="m/s")
    parser.add_argument("--alpha", type=float, default=0.0, help="deg")
    parser.add_argument("--beta", type=float, default=0.0, help="deg")
    parser.add_argument("--density", type=float, default=1.225)
    parser.add_argument("--nu", type=float, default=15.06e-6)

    # Run options
    parser.add_argument("--log", type=str, default="Warning", choices=["Debug","Info","Warning","Error","Critical"])
    parser.add_argument("--free-wake", action="store_true", help="Use free wake (slower)")
    parser.add_argument("--animate", action="store_true")
    parser.add_argument("--save", action="store_true", help="Save animation/plots to files")
    parser.add_argument("--no-streamlines", action="store_true")
    parser.add_argument("--min-clearance-mm", type=float, default=1.0, help="Warn if min fore/hind clearance below this (mm)")
    parser.add_argument("--no-clearance-check", action="store_true", help="Disable inter-wing clearance check")

    args = parser.parse_args()

    movement, params = build_butterfly(
        fore_root_chord=args.fore_root_chord,
        fore_tip_chord=args.fore_tip_chord,
        fore_span_half=args.fore_span_half,
        hind_root_chord=args.hind_root_chord,
        hind_tip_chord=args.hind_tip_chord,
        hind_span_half=args.hind_span_half,
        fore_x_le=args.fore_x_le,
        fore_z_le=args.fore_z_le,
        hind_x_le=args.hind_x_le,
        hind_z_le=args.hind_z_le,
        airfoil_fore=args.airfoil_fore,
        airfoil_hind=args.airfoil_hind,
        chordwise_panels=args.chordwise_panels,
        spanwise_panels=args.spanwise_panels,
        sweep_amplitude_deg=args.sweep_amplitude,
        pitch_amplitude_deg=args.pitch_amplitude,
        period_s=args.period,
        hind_lag_deg=args.hind_lag_deg,
        stroke_plane_tilt_deg=args.stroke_plane_tilt_deg,
        velocity=args.velocity,
        alpha=args.alpha,
        beta=args.beta,
        density=args.density,
        nu=args.nu,
    )

    # Problem and solver
    unsteady_problem = ps.problems.UnsteadyProblem(movement=movement)
    solver = ps.unsteady_ring_vortex_lattice_method.UnsteadyRingVortexLatticeMethodSolver(
        unsteady_problem=unsteady_problem
    )

    solver.run(
        logging_level=args.log,
        prescribed_wake=not args.free_wake,
        calculate_streamlines=not args.no_streamlines,
    )

    # Check inter-wing clearance across all time steps.
    def _stack_wing_panel_vertices(wing):
        panels = np.ravel(wing.panels)
        verts = []
        for p in panels:
            verts.append(p.front_left_vertex)
            verts.append(p.front_right_vertex)
            verts.append(p.back_right_vertex)
            verts.append(p.back_left_vertex)
        return np.array(verts)

    def check_min_interwing_clearance(unsteady_solver):
        min_d = np.inf
        min_step = -1
        for step in range(unsteady_solver.num_steps):
            airplane = unsteady_solver.steady_problems[step].airplanes[0]
            fore = airplane.wings[0]
            hind = airplane.wings[1]
            A = _stack_wing_panel_vertices(fore)
            B = _stack_wing_panel_vertices(hind)
            # Pairwise distances via broadcasting
            diffs = A[:, None, :] - B[None, :, :]
            dists = np.linalg.norm(diffs, axis=2)
            step_min = dists.min()
            if step_min < min_d:
                min_d = step_min
                min_step = step
        return float(min_d), int(min_step)

    if not args.no_clearance_check:
        min_clearance_m, step_idx = check_min_interwing_clearance(solver)
        min_clearance_mm = 1000.0 * min_clearance_m
        t = step_idx * solver.delta_time
        print("\n[Clearance] Min fore/hind distance: {:.3f} mm at t = {:.4f} s (step {})".format(min_clearance_mm, t, step_idx))
        if min_clearance_mm < args.min_clearance_mm:
            print("[Warning] Clearance {:.3f} mm < threshold {:.3f} mm. Consider: more hind-x offset, more z offset, smaller sweep, or greater stroke-plane-tilt.".format(min_clearance_mm, args.min_clearance_mm))

    # Aggregated final outputs for the single airplane (includes both wing pairs).
    # Be robust to versions where UnsteadyProblem may not expose final_* attributes.
    def compute_cycle_averages_from_history(unsteady_solver):
        first_avg = unsteady_solver.first_averaging_step
        forces = []
        moments = []
        coeff_forces = []
        coeff_moments = []
        for step in range(first_avg, unsteady_solver.num_steps):
            airplane = unsteady_solver.steady_problems[step].airplanes[0]
            forces.append(airplane.total_near_field_force_wind_axes)
            moments.append(airplane.total_near_field_moment_wind_axes)
            coeff_forces.append(airplane.total_near_field_force_coefficients_wind_axes)
            coeff_moments.append(airplane.total_near_field_moment_coefficients_wind_axes)
        Fm = np.mean(np.vstack([np.expand_dims(f, 0) for f in forces]), axis=0)
        Mm = np.mean(np.vstack([np.expand_dims(m, 0) for m in moments]), axis=0)
        CFm = np.mean(np.vstack([np.expand_dims(cf, 0) for cf in coeff_forces]), axis=0)
        CMm = np.mean(np.vstack([np.expand_dims(cm, 0) for cm in coeff_moments]), axis=0)
        return Fm, Mm, CFm, CMm

    try:
        F = solver.unsteady_problem.final_total_near_field_forces_wind_axes[0]
        M = solver.unsteady_problem.final_total_near_field_moments_wind_axes[0]
        CF = solver.unsteady_problem.final_total_near_field_force_coefficients_wind_axes[0]
        CM = solver.unsteady_problem.final_total_near_field_moment_coefficients_wind_axes[0]
    except Exception:
        F, M, CF, CM = compute_cycle_averages_from_history(solver)

    print("\n=== Butterfly Aggregate Results (cycle-averaged) ===")
    print(f"Velocity: {params['velocity']} m/s, Period: {params['period']} s, Hind Lag: {params['hind_lag_deg']} deg")
    print(f"Mean Forces (wind axes) [Drag, Side, Lift] [N]: {F}")
    print(f"Mean Moments (wind axes) [L, M, N] [N-m]: {M}")
    print(f"Mean Force Coeffs [CDi, CY, CL]: {CF}")
    print(f"Mean Moment Coeffs [Cl, Cm, Cn]: {CM}")

    # Optional visualization
    if args.animate:
        ps.output.animate(
            unsteady_solver=solver,
            scalar_type="lift",
            show_wake_vortices=True,
            save=args.save,
        )

    # Optional static draw and plots
    if not args.animate:
        ps.output.draw(
            solver=solver,
            scalar_type="lift",
            show_streamlines=not args.no_streamlines,
            show_wake_vortices=True,
            save=args.save,
        )
        ps.output.plot_results_versus_time(
            unsteady_solver=solver,
            show=not args.save,
            save=args.save,
        )


if __name__ == "__main__":
    main()


