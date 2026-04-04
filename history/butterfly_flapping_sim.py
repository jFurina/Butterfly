import sys
import os
from typing import Dict, Any, List

# Ensure we can import the local PteraSoftware package if not installed site-wide.
# Adjust this path if your local checkout is elsewhere.
LOCAL_PTERA_PATH = r"d:/pyj/PteraSoftware"
if LOCAL_PTERA_PATH not in sys.path:
    sys.path.append(LOCAL_PTERA_PATH)

import numpy as np  # noqa: E402
import pterasoftware as ps  # noqa: E402


def make_wing(name: str,
              x_le: float,
              y_root: float,
              y_tip: float,
              z_le: float,
              chord_root: float,
              chord_tip: float,
              airfoil_name: str,
              num_chordwise_panels: int,
              chordwise_spacing: str,
              num_spanwise_panels: int,
              spanwise_spacing: str) -> ps.geometry.Wing:
    """Construct a `ps.geometry.Wing` with two cross sections (root, tip)."""
    return ps.geometry.Wing(
        name=name,
        x_le=x_le,
        y_le=y_root,
        z_le=z_le,
        wing_cross_sections=[
            ps.geometry.WingCrossSection(
                x_le=0.0,
                y_le=0.0,
                z_le=0.0,
                chord=chord_root,
                twist=0.0,
                airfoil=ps.geometry.Airfoil(name=airfoil_name),
                num_spanwise_panels=num_spanwise_panels,
                spanwise_spacing=spanwise_spacing,
            ),
            ps.geometry.WingCrossSection(
                x_le=0.0,
                y_le=(y_tip - y_root),
                z_le=0.0,
                chord=chord_tip,
                twist=0.0,
                airfoil=ps.geometry.Airfoil(name=airfoil_name),
            ),
        ],
        symmetric=False,
        num_chordwise_panels=num_chordwise_panels,
        chordwise_spacing=chordwise_spacing,
    )


def make_wing_movement(base_wing: ps.geometry.Wing,
                       sweeping_amp: float,
                       sweeping_period: float,
                       pitching_amp: float,
                       pitching_period: float,
                       heaving_amp: float,
                       heaving_period: float,
                       x_le_amp: float = 0.0,
                       x_le_period: float = 0.0,
                       y_le_amp: float = 0.0,
                       y_le_period: float = 0.0,
                       z_le_amp: float = 0.0,
                       z_le_period: float = 0.0) -> ps.movement.WingMovement:
    """Build a `ps.movement.WingMovement` for a two-cross-section wing.

    Root cross section sweeping/heaving must be zero (enforced by library assertions)."""
    root_cs = base_wing.wing_cross_sections[0]
    tip_cs = base_wing.wing_cross_sections[1]

    root_move = ps.movement.WingCrossSectionMovement(
        base_wing_cross_section=root_cs,
        sweeping_amplitude=0.0,
        sweeping_period=0.0,
        pitching_amplitude=0.0,
        pitching_period=0.0,
        heaving_amplitude=0.0,
        heaving_period=0.0,
    )

    tip_move = ps.movement.WingCrossSectionMovement(
        base_wing_cross_section=tip_cs,
        sweeping_amplitude=sweeping_amp,
        sweeping_period=sweeping_period,
        pitching_amplitude=pitching_amp,
        pitching_period=pitching_period,
        heaving_amplitude=heaving_amp,
        heaving_period=heaving_period,
    )

    return ps.movement.WingMovement(
        base_wing=base_wing,
        wing_cross_sections_movements=[root_move, tip_move],
        x_le_amplitude=x_le_amp,
        x_le_period=x_le_period,
        y_le_amplitude=y_le_amp,
        y_le_period=y_le_period,
        z_le_amplitude=z_le_amp,
        z_le_period=z_le_period,
    )


def build_butterfly(config: Dict[str, Any]):
    """Build airplane, movement, solver for a butterfly with four independently moving wings.

    Config keys:
      geometry: dict with entries for each wing: fore_right, fore_left, hind_right, hind_left
        - x_le, y_root, y_tip, z_le, chord_root, chord_tip, airfoil_name,
          num_chordwise_panels, chordwise_spacing, num_spanwise_panels, spanwise_spacing
      kinematics: dict per wing with sweeping_amp/period, pitching_amp/period, heaving_amp/period,
                  optional x_le_amp/period, y_le_amp/period, z_le_amp/period
      operating_point: dict with density, velocity, alpha, beta, nu
      sim: dict with optional num_steps, num_cycles, num_chords, delta_time, logging_level,
           prescribed_wake, calculate_streamlines
    """
    geom_cfg = config["geometry"]
    kin_cfg = config["kinematics"]
    op_cfg = config["operating_point"]
    sim_cfg = config.get("sim", {})

    # Create four wings with independent placement and discretization.
    wing_objs: Dict[str, ps.geometry.Wing] = {}
    for wing_name, g in geom_cfg.items():
        wing_objs[wing_name] = make_wing(
            name=wing_name.replace("_", " ").title(),
            x_le=float(g.get("x_le", 0.0)),
            y_root=float(g.get("y_root", 0.0)),
            y_tip=float(g.get("y_tip", 0.5)),
            z_le=float(g.get("z_le", 0.0)),
            chord_root=float(g.get("chord_root", 0.03)),
            chord_tip=float(g.get("chord_tip", 0.02)),
            airfoil_name=str(g.get("airfoil_name", "naca2412")),
            num_chordwise_panels=int(g.get("num_chordwise_panels", 6)),
            chordwise_spacing=str(g.get("chordwise_spacing", "uniform")),
            num_spanwise_panels=int(g.get("num_spanwise_panels", 8)),
            spanwise_spacing=str(g.get("spanwise_spacing", "cosine")),
        )

    butterfly = ps.geometry.Airplane(
        name="Butterfly",
        x_ref=0.0,
        y_ref=0.0,
        z_ref=0.0,
        wings=list(wing_objs.values()),
    )

    # Build wing movements per wing
    wing_movements: List[ps.movement.WingMovement] = []
    for wing_name, base_wing in wing_objs.items():
        k = kin_cfg.get(wing_name, {})
        wing_movements.append(
            make_wing_movement(
                base_wing=base_wing,
                sweeping_amp=float(k.get("sweeping_amp", 45.0)),
                sweeping_period=float(k.get("sweeping_period", 0.2)),
                pitching_amp=float(k.get("pitching_amp", 10.0)),
                pitching_period=float(k.get("pitching_period", 0.2)),
                heaving_amp=float(k.get("heaving_amp", 5.0)),
                heaving_period=float(k.get("heaving_period", 0.2)),
                x_le_amp=float(k.get("x_le_amp", 0.0)),
                x_le_period=float(k.get("x_le_period", 0.0)),
                y_le_amp=float(k.get("y_le_amp", 0.0)),
                y_le_period=float(k.get("y_le_period", 0.0)),
                z_le_amp=float(k.get("z_le_amp", 0.0)),
                z_le_period=float(k.get("z_le_period", 0.0)),
            )
        )

    airplane_movement = ps.movement.AirplaneMovement(
        base_airplane=butterfly,
        wing_movements=wing_movements,
    )

    # Operating point
    op = ps.operating_point.OperatingPoint(
        density=float(op_cfg.get("density", 1.225)),
        velocity=float(op_cfg.get("velocity", 1.0)),
        alpha=float(op_cfg.get("alpha", 0.0)),
        beta=float(op_cfg.get("beta", 0.0)),
        nu=float(op_cfg.get("nu", 15.06e-6)),
    )

    op_move = ps.movement.OperatingPointMovement(
        base_operating_point=op,
        velocity_amplitude=float(op_cfg.get("velocity_amplitude", 0.0)),
        velocity_period=float(op_cfg.get("velocity_period", 0.0)),
        velocity_spacing=str(op_cfg.get("velocity_spacing", "sine")),
    )

    movement = ps.movement.Movement(
        airplane_movements=[airplane_movement],
        operating_point_movement=op_move,
        num_steps=sim_cfg.get("num_steps"),
        num_cycles=sim_cfg.get("num_cycles"),
        num_chords=sim_cfg.get("num_chords"),
        delta_time=sim_cfg.get("delta_time"),
    )

    problem = ps.problems.UnsteadyProblem(movement=movement)

    solver = ps.unsteady_ring_vortex_lattice_method.UnsteadyRingVortexLatticeMethodSolver(
        unsteady_problem=problem
    )

    return solver


def simulate_butterfly(config: Dict[str, Any]):
    solver = build_butterfly(config)
    sim_cfg = config.get("sim", {})

    solver.run(
        logging_level=str(sim_cfg.get("logging_level", "Warning")),
        prescribed_wake=bool(sim_cfg.get("prescribed_wake", True)),
        calculate_streamlines=bool(sim_cfg.get("calculate_streamlines", True)),
    )

    # Draw instantaneous geometry and optional streamlines
    ps.output.draw(
        solver=solver,
        scalar_type=str(sim_cfg.get("draw_scalar_type", "lift")),
        show_streamlines=bool(sim_cfg.get("draw_show_streamlines", True)),
        show_wake_vortices=bool(sim_cfg.get("draw_show_wake_vortices", False)),
        save=bool(sim_cfg.get("draw_save", False)),
    )

    # Animate wake shedding across the simulation
    ps.output.animate(
        unsteady_solver=solver,
        scalar_type=str(sim_cfg.get("animate_scalar_type", "lift")),
        show_wake_vortices=bool(sim_cfg.get("animate_show_wake_vortices", True)),
        save=bool(sim_cfg.get("animate_save", False)),
    )

    # Plot integrated results vs time
    ps.output.plot_results_versus_time(
        unsteady_solver=solver,
        show=bool(sim_cfg.get("plot_show", True)),
        save=bool(sim_cfg.get("plot_save", False)),
    )


def default_config() -> Dict[str, Any]:
    # Basic butterfly-like geometry (meters) and kinematics (degrees & seconds)
    # Coordinate convention from PteraSoftware: +x backward, +y right, +z up.
    # Place right wings at positive y, left wings from centerline to negative y.
    span_fore = 0.06
    span_hind = 0.05
    chord_root_fore = 0.03
    chord_tip_fore = 0.02
    chord_root_hind = 0.025
    chord_tip_hind = 0.018

    return {
        "geometry": {
            # Fore Right Wing
            "fore_right": {
                "x_le": 0.00,
                "y_root": 0.00,
                "y_tip": span_fore,
                "z_le": 0.00,
                "chord_root": chord_root_fore,
                "chord_tip": chord_tip_fore,
                "airfoil_name": "naca2412",
                "num_chordwise_panels": 6,
                "chordwise_spacing": "uniform",
                "num_spanwise_panels": 10,
                "spanwise_spacing": "cosine",
            },
            # Fore Left Wing
            "fore_left": {
                "x_le": 0.00,
                "y_root": -span_fore,
                "y_tip": 0.00,
                "z_le": 0.00,
                "chord_root": chord_root_fore,
                "chord_tip": chord_tip_fore,
                "airfoil_name": "naca2412",
                "num_chordwise_panels": 6,
                "chordwise_spacing": "uniform",
                "num_spanwise_panels": 10,
                "spanwise_spacing": "cosine",
            },
            # Hind Right Wing (aft and slightly lower)
            "hind_right": {
                "x_le": 0.02,
                "y_root": 0.00,
                "y_tip": span_hind,
                "z_le": -0.002,
                "chord_root": chord_root_hind,
                "chord_tip": chord_tip_hind,
                "airfoil_name": "naca2412",
                "num_chordwise_panels": 6,
                "chordwise_spacing": "uniform",
                "num_spanwise_panels": 8,
                "spanwise_spacing": "cosine",
            },
            # Hind Left Wing
            "hind_left": {
                "x_le": 0.02,
                "y_root": -span_hind,
                "y_tip": 0.00,
                "z_le": -0.002,
                "chord_root": chord_root_hind,
                "chord_tip": chord_tip_hind,
                "airfoil_name": "naca2412",
                "num_chordwise_panels": 6,
                "chordwise_spacing": "uniform",
                "num_spanwise_panels": 8,
                "spanwise_spacing": "cosine",
            },
        },
        "kinematics": {
            # Use faster flapping (5 Hz) with stroke (sweeping) dominance
            "fore_right": {"sweeping_amp": 55.0, "sweeping_period": 0.2, "pitching_amp": 12.0, "pitching_period": 0.2, "heaving_amp": 8.0, "heaving_period": 0.2},
            "fore_left":  {"sweeping_amp": 55.0, "sweeping_period": 0.2, "pitching_amp": 12.0, "pitching_period": 0.2, "heaving_amp": 8.0, "heaving_period": 0.2},
            # Hind wings can flap with slight phase difference for realism
            "hind_right": {"sweeping_amp": 45.0, "sweeping_period": 0.22, "pitching_amp": 10.0, "pitching_period": 0.22, "heaving_amp": 6.0, "heaving_period": 0.22},
            "hind_left":  {"sweeping_amp": 45.0, "sweeping_period": 0.22, "pitching_amp": 10.0, "pitching_period": 0.22, "heaving_amp": 6.0, "heaving_period": 0.22},
        },
        "operating_point": {
            "density": 1.225,
            "velocity": 0.3,  # near-hover flow
            "alpha": 0.0,
            "beta": 0.0,
            "nu": 15.06e-6,
        },
        "sim": {
            # Leave delta_time/num_steps None to auto-choose based on geometry and velocity
            "num_steps": None,
            "delta_time": None,
            "logging_level": "Warning",
            "prescribed_wake": True,
            "calculate_streamlines": True,
            "draw_scalar_type": "lift",
            "draw_show_streamlines": True,
            "draw_show_wake_vortices": False,
            "animate_scalar_type": "lift",
            "animate_show_wake_vortices": True,
            "animate_save": False,
            "plot_show": True,
            "plot_save": False,
        },
    }


if __name__ == "__main__":
    cfg = default_config()

    # Optional: simple environment overrides via env vars (avoid argparse dependency)
    # Example: set BUTTERFLY_STEPS=400 to override steps
    steps_env = os.getenv("BUTTERFLY_STEPS")
    if steps_env is not None:
        try:
            cfg["sim"]["num_steps"] = int(steps_env)
        except Exception:
            pass

    simulate_butterfly(cfg)
