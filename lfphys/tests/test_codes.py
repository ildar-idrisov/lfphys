# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The engine's machine codes of refusals are stable (review 2026-11-12 i18n-code F5): the worlds match ``exc.code``,
never the English wording, so a code is never renamed, removed or reused. The list below is frozen: a new code is
added here and in ``lfphys.codes.CODES`` together; a code a world matches is raised by its condition (one test each)."""

import ast
import math
import pickle
import re
from pathlib import Path

import pytest

from lfphys.codes import CODES, code_of, coded, data_of
from lfphys.i18n import T, is_t

PKG = Path(__file__).resolve().parents[1] / "lfphys"

FROZEN = {
    "airy.grazing", "airy.lossy_index", "airy.total_reflection", "angular_spectrum.backward",
    "angular_spectrum.plane_extent", "beam.not_tir", "beam.waist_small", "beams.memory", "beams.mode_index", "beams.z",
    "bell_stats.bad_modes", "circuit.bad_element", "circuit.floating_node", "circuit.loop_of_sources",
    "circuit.no_convergence", "circuit.no_dc", "circuit.step_too_small", "cornell.box", "data.out_of_range",
    "detector.bad_window", "detector.blind_exceeds_run", "device.bad_parameter", "electrons.flight_budget",
    "electrons.not_diffusive", "electrons.sample_budget", "eye.accommodation_range", "eye.pupil_input",
    "eye.pupil_size", "eye.wavelength", "fdtd.incident_memory", "fdtd.lumped_newton", "fdtd.monitor_region",
    "fdtd.non_finite", "fdtd.outside_grid", "fdtd.unstable_interface", "fdtd.unstable_medium", "fdtd.unstable_wire",
    "fdtd.wire_overlap", "fdtd.wire_radius", "film.below_critical",
    "film.too_many_nodes", "fit.no_convergence", "fit.singular", "geometry.zero_normal", "glass.model_parameters",
    "gr.inside_horizon",
    "gr.not_timelike", "hydrogen.level", "imaging.diffraction_limited", "imaging.entrance", "imaging.window",
    "induction.bad_input", "induction.inside_source", "induction.out_of_table", "inspiral.q_range",
    "gratings.singular_system", "gr.inside_horizon",
    "gr.not_timelike", "hydrogen.level", "imaging.diffraction_limited", "imaging.window", "inspiral.q_range",
    "inspiral.separatrix", "instrument.bad_setting", "jp.irregular", "jp.no_bound_orbit",
    "jp.no_isco", "jp.no_photon_orbit", "jp.no_stable_orbit", "jp.outside_bounds", "jp.photon_sphere", "kerr.axis_view",
    "kerr.image", "kerr.spin", "kinematics.superluminal", "kn.inside_capture", "kn.no_horizon", "kn.no_isco",
    "kn.no_photon_orbit", "kn.observer", "kn.on_axis", "kn.step_underflow", "kn.superluminal", "kn.zero_direction",
    "kn_change.refused", "lbm.adopt_unstable", "lbm.cell_reynolds", "lbm.cut_by_edge", "lbm.dye_has_sources",
    "lbm.interp_moving", "lbm.mach", "lbm.rebuild_unstable", "lbm.rest_density", "lbm.tau", "lbm.unstable",
    "material.out_of_range", "md.bond_broke", "md.bond_strain", "md.cutoff", "md.drift", "md.ewald", "md.hard_affine",
    "md.hard_box", "md.hard_overlap", "md.hard_unsupported", "md.insertion", "md.jammed", "md.lattice_cell",
    "md.no_free_site", "md.non_finite", "md.outside_walls", "md.overlap", "md.periodic_axis", "md.piston",
    "md.potential", "md.ramp", "md.refused", "md.region", "md.same_point", "md.samples", "md.thermal_wall",
    "md.thermostat", "md.value", "mechanics.bad_gravity", "mechanics.below_ground", "mechanics.medium_mismatch",
    "mechanics.no_flight", "mechanics.no_landing", "mechanics.nonfinite", "mie.index", "mie.mx_too_large",
    "mie.no_convergence", "mie.size", "mie.size_bound", "nbody.body", "nbody.collision", "nbody.refused",
    "newton.unbound", "optics.absorbing_incidence", "optics.z", "orbit.bad_radii", "orbit.horizon", "orbit.no_circular",
    "orbit.no_fall", "orbit.not_bound", "orbit.superluminal", "orbit.turns_back", "pn.above_circular", "pn.invalid",
    "pn.no_circular", "pn.plunge", "pn.plunge_integration", "pn.pn_breakdown", "pn.start_below_stop", "pn.unbound",
    "pn.unresolved", "psf.sampling", "qcd.landau_pole", "qcd.rg_failed", "qscene.alias", "qscene.device_memory",
    "qscene.field_with_charge", "qscene.gauge", "qscene.layers", "qscene.no_localisation_point", "qscene.no_wave",
    "qscene.packet_band", "qscene.refused", "qscene.regrid_dimension", "qscene.regrid_kind", "qscene.regrid_loss",
    "qscene.resolution", "qscene.wrap", "quantum.negative_probability", "rainbow.impact", "rainbow.order",
    "rays.edge_thickness", "rays.no_light", "rays.overlap", "rays.radius_small", "raytrace.camera_up", "slit.geometry",
    "slit.overlap", "tline.bad_line", "tline.fit_failed", "tline.no_ac", "tline.no_history",
    "tline.reflections", "water.out_of_range", "worldline.boost_order",
    "thin_wires.bad_geometry", "thin_wires.segment_short", "thin_wires.bad_time",
    "thin_wires.inversion_failed", "circuit.singular_restart", "circuit.stall", "circuit.event_location",
    "fdtd.exact_flux", "fdtd.flux_near_wire",
    "hysteresis.no_convergence",  # EX4 E-K (theories.models.iron_core)
    "magnetostatics.bad_input", "magnetostatics.grid_too_large", "magnetostatics.no_convergence",  # EX4 E-B
    "magnetostatics.outside_grid", "gapped_core.no_factor", "data.bad_magnet",  # AB3 E-MAG-B
    "instrument.overload", "instrument.lifted",  # AB3 E-MAG-B
    "circuit.event_cascade", "circuit.periodic_held_state",  # EX4 E-H (theories.approx.circuits)
    "rays.torus_radius", "guide.bad_input", "guide.index", "guide.bend_radius", "guide.few_modes",  # AB3 E-OPT
    "refraction.bad_input", "refraction.total_reflection",  # AB3 E-OPT (theories.approx.ray_optics)
    "quantum.bad_profile",  # RB1 E (core.quantum.schrodinger_nd: time profiles)
    "sorkin.bad_input", "sorkin.dark_centre",  # RB1 E3 (core.quantum.sorkin: R03-E1)
    "quantum.frozen_drive", "quantum.state_mismatch",  # RB1 P-E1 (review R-E1: E1-5, E1-8)
    "line.not_free",  # RB1 F3 (core.quantum.line_spectrum: C3)
    "line.unchecked", "line.face_reflects",  # RB1 P-E3 (review R-E3: E3-4)
    "newton.bad_input", "newton.below_surface", "newton.no_flight",  # AB4 E-SAT (theories.approx.newton: launches)
    "oscillator.bad_input", "oscillator.slack", "oscillator.max_load", "oscillator.coils_closed",  # AB4 E-OSC
    "oscillator.no_steady_state", "drag_cylinder.re_range",  # AB4 E-OSC
    "oscillator.spring_slack",  # AB4 PA3 (review R-S12, S-2: an open coil)
    "rigid.bad_input", "rigid.slack", "rigid.max_load",  # AB4 E-RIG
    "charge_orbit.bad_input", "charge_orbit.start_inside", "charge_orbit.field", "charge_orbit.max_steps",  # AB3 E-LOR
    "motor.bad_input", "motor.sheet_inconsistent", "motor.thread_jerk", "motor.max_events",  # AB3 E-LOR
    "clamped_wire.bad_input", "clamped_wire.large_bow", "clamped_wire.no_solution",  # AB3 E-LOR
    "magnetics.bad_input", "magnetics.on_current", "magnetics.inside_magnet", "magnetics.outside_map",  # AB3 E-MAG
    "magnetics.null_point", "magnetics.no_convergence", "geomagnetic.bad_input", "geomagnetic.changed_file",
    "geomagnetic.outside_epoch",
    "permanent_magnet.bad_input", "permanent_magnet.not_settled", "permanent_magnet.off_curve",  # AB3 E-MAG-C
    "permanent_magnet.no_convergence", "needle.bad_input", "needle.no_convergence", "filings.bad_input", "filings.no_room",
}


def test_the_codes_are_frozen():
    assert set(CODES) == FROZEN, (f"added: {sorted(set(CODES) - FROZEN)}; removed or renamed: "
                                  f"{sorted(FROZEN - set(CODES))} — a code is never renamed or removed")
    assert all(re.fullmatch(r"[a-z0-9_]+\.[a-z0-9_]+", c) for c in CODES)
    assert all(isinstance(v, str) and v for v in CODES.values())


def _codes_in_code() -> set:
    """Every code the engine's code raises: ``coded(..., "<code>")`` literals, class attributes ``code = "..."``,
    ``_WHAT_CODES`` of the quantum scene, NoOrbit's reasons ("pn." + reason)."""
    out = set()
    for path in PKG.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for n in ast.walk(tree):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "coded":
                if isinstance(n.args[1], ast.Constant):  # else a table's value (scene._WHAT_CODES)
                    out.add(n.args[1].value)
            elif isinstance(n, ast.For) and isinstance(n.target, ast.Tuple) and \
                    getattr(n.target.elts[0], "id", None) == "code":  # for code, reason in (("...", ...), ...)
                out |= {t.elts[0].value for t in ast.walk(n.iter) if isinstance(t, ast.Tuple) and t.elts
                        and isinstance(t.elts[0], ast.Constant)}
            elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "NoOrbit" and n.args \
                    and isinstance(n.args[0], ast.Constant):
                out.add("pn." + n.args[0].value)
            elif isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.value, ast.Constant):
                t = n.targets[0]
                if isinstance(t, ast.Name) and t.id == "code" and isinstance(n.value.value, str):
                    out.add(n.value.value)
            elif isinstance(n, ast.Assign) and any(isinstance(t, ast.Attribute) and t.attr == "code"
                                                   for t in getattr(n.targets[0], "elts", n.targets)):
                for c in ast.walk(n.value):
                    if isinstance(c, ast.Constant) and isinstance(c.value, str) and "." in c.value[:-1]:
                        out.add(c.value)
    from lfphys.core.quantum import scene
    out |= set(scene._WHAT_CODES.values()) | {"qscene.refused"}
    return out


def test_every_code_is_raised_somewhere_and_every_raised_code_is_known():
    used = _codes_in_code()
    assert not sorted(used - set(CODES)), "codes raised but not in CODES"
    assert not sorted(set(CODES) - used), "codes in CODES that nothing raises"


def test_coded_keeps_the_type_the_text_and_the_numbers_through_pickle():
    e = coded(ValueError(T("Mach number {ma:.3g} > {max}: x", ma=0.5, max=0.3)), "lbm.mach", extra=1)
    assert isinstance(e, ValueError) and is_t(e.args[0])
    assert code_of(e) == "lbm.mach" and data_of(e) == {"ma": 0.5, "max": 0.3, "extra": 1}
    e2 = pickle.loads(pickle.dumps(e))
    assert type(e2) is ValueError and code_of(e2) == "lbm.mach" and data_of(e2) == data_of(e)
    assert code_of(ValueError("plain")) is None and data_of(ValueError("plain")) == {}
    with pytest.raises(KeyError):
        coded(ValueError("x"), "no.such_code")


def _raises(code, fn, *a, exc=ValueError, **k):
    with pytest.raises(exc) as e:
        fn(*a, **k)
    assert code_of(e.value) == code, (code, code_of(e.value), str(e.value))
    assert is_t(e.value.args[0]), "a coded refusal is a translatable text"
    return e.value


# --- the codes the worlds match (one condition each) ---------------------------------------------------------------
def test_lbm_codes():
    from lfphys.core.fluids import lbm
    e = _raises("lbm.mach", lbm.Flow2D, (0.1, 0.1), 1e-3, nu=1e-4, u_max=1.0, mach=0.35)
    assert e.data["ma"] > e.data["max"] == lbm.MACH_MAX
    _raises("lbm.tau", lbm.Flow2D, (0.1, 0.1), 1e-3, nu=1e-9, dt=1e-3)
    e = _raises("lbm.cell_reynolds", lbm.Flow2D, (0.1, 0.1), 1e-3, nu=1e-6, u_max=0.02, mach=0.1,
                sides={"left": lbm.Inlet(0.02), "right": lbm.Outlet()})
    assert e.data["rec"] > e.data["lim"]


def test_thin_film_codes():
    from lfphys.core.optics import thin_films as TF
    _raises("airy.lossy_index", TF.airy, 1.0, 1.5 + 0.1j, 1.0, 1e-6, 5e-7, 0.0, "s")
    _raises("airy.total_reflection", TF.airy, 1.5, 1.0, 1.5, 1e-6, 5e-7, 1.2, "s")
    _raises("film.below_critical", TF.evanescent_length, 1.5, 1.0, 5e-7, 0.1)


def test_mie_codes():
    from lfphys.core.optics import mie
    e = _raises("mie.size_bound", mie.coefficient_bound, 2.0 * mie.MAX_X)
    assert e.data["xmax"] == mie.MAX_X
    _raises("mie.index", mie.coefficients, 1.33 - 0.1j, 10.0)
    _raises("mie.size", mie.coefficients, 1.33, 0.0)


def test_md_codes():
    from lfphys.core.md.system import MD
    md = MD(dim=2, box=(10.0, 10.0), boundary="walls")
    md.add_species("A")
    e = _raises("md.jammed", md.fill, "A", n=1000, arrangement="random")
    assert e.data["n"] == 1000 and e.data["k"] < 1000
    md2 = MD(dim=2, box=(10.0, 10.0), boundary="periodic")
    md2.add_species("A")
    md2.fill("A", n=4)
    e = _raises("md.periodic_axis", md2.deform, (12.0, 10.0), mode="wall")
    assert e.data["axis"]


def test_scene_codes():
    from lfphys.core.quantum import scene as Q
    s = Q.Scene((128, 128), 0.2, dt=0.01)
    el = Q.species("electron")
    e = _raises("qscene.packet_band", s.add_particle, Q.Packet(el, [0, 0], [14.0, 0], [1.0, 1.0]))
    assert e.data["K"] > e.data["kn"]
    assert code_of(s.particle_check(Q.Packet(el, [0, 0], [14.0, 0], [1.0, 1.0]))) == "qscene.packet_band"
    assert s.particle_check(Q.Packet(el, [0, 0], [1.0, 0], [1.0, 1.0])) is None
    # next to a potential the 2/3 band applies (the resolution rule): a packet the free grid holds is refused there
    s.add(Q.Box([0.0, 0.0], [2.0, 2.0], 5.0, 0.8))
    e = s.particle_check(Q.Packet(el, [0, 0], [11.0, 0], [1.0, 1.0]))
    assert code_of(e) == "qscene.resolution" and data_of(e)["K"] > data_of(e)["lim"], e


def test_gravity_and_qcd_codes():
    from lfphys.core.gravity import kerr_newman as KN
    from lfphys.core.gravity import pn_binary as P
    from lfphys.core.qcd import running
    from lfphys.theories.alternatives import kn_change_whatif as WI
    e = _raises("qcd.landau_pole", running._evolve, 4.0 / (4 * math.pi), math.log(4.0), math.log(1.0), 4, 4)
    assert e.data["mu"] == pytest.approx(2.0)
    e2 = pickle.loads(pickle.dumps(e))
    assert code_of(e2) == "qcd.landau_pole" and e2.mu == e.mu and str(e2) == str(e)
    e = _raises("pn.no_circular", P.circular_speed, -1.0, 0.25)
    e2 = pickle.loads(pickle.dumps(e))
    assert code_of(e2) == "pn.no_circular" and e2.reason == "no_circular" and str(e2) == str(e)
    g = KN.Geodesics(0.9, 0.0, capture_eps=1e-4)
    g.add_body(8.0, 1.0, 0.0, key="far")
    e = _raises("kn_change.refused", WI.carry, g, 0.9, 0.5)
    assert isinstance(e, WI.Refused)


def test_kinematics_and_optics_codes():
    from lfphys.core import relativity as R
    from lfphys.theories.approx import rainbow as RB
    _raises("kinematics.superluminal", R.gamma, 1.5)
    e = _raises("rainbow.order", RB.descartes, 0.9, 2)
    assert e.data == {"p": 2, "m": 0.9}
    from lfphys.core.optics import interfaces as IF
    _raises("optics.absorbing_incidence", IF.snell_cos, 1.5 + 1e-8j, 1.0, 0.9)


def test_mechanics_codes():
    from lfphys.core import mechanics as M
    from lfphys.theories.models import drag_quadratic as DQ
    ball = M.Body(0.058, 0.067)
    e = _raises("mechanics.below_ground", M.fly, ball, (0.0, -0.5), (5.0, 1.0))
    assert e.data["h"] == pytest.approx(0.5)
    _raises("mechanics.no_flight", M.fly, ball, (0.0, 0.0), (5.0, 0.0))
    _raises("mechanics.no_flight", M.fly, ball, (0.0, 0.0), (5.0, -1.0))
    _raises("mechanics.no_flight", DQ.hodograph, 10.0, 0.0, 0.0, 0.01)
    _raises("mechanics.nonfinite", M.fly, ball, (0.0, 1.0), (float("nan"), 1.0))
    e = _raises("mechanics.bad_gravity", M.fly, ball, (0.0, 1.0), (5.0, 1.0), g=0.0)
    assert e.data["g"] == 0.0
    e = _raises("mechanics.no_landing", M.fly, ball, (0.0, 1000.0), (5.0, 1.0), t_max=1.0)
    assert e.data["t"] == 1.0
    from lfphys.theories.models import magnus as MG
    e = _raises("mechanics.medium_mismatch", M.fly, ball, (0.0, 1.0), (5.0, 1.0),
                forces=[MG.Magnus(0.067, 30.0)], medium=M.Medium.air(0.0))  # Magnus in air at 20 °C, flight at 0 °C
    assert e.data["prop"] == "rho"


def test_fit_codes(monkeypatch):
    from lfphys.tools import stats as S
    _raises("fit.singular", S.linear_fit, [2.0, 2.0, 2.0, 2.0], [1.0, 1.1, 0.9, 1.05], 0.0, 0.05, "line")
    _raises("fit.singular", S.linear_fit, [30.0, 30.0, 30.0, 40.0], [1.0, 1.1, 0.9, 1.05], 0.5, 0.05, "quadratic")
    _raises("fit.singular", S.linear_fit, [0.0, 0.0, 0.0], [1.0, 1.1, 0.9], 0.1, 0.05, "line0")
    monkeypatch.setattr(S, "YORK_MAX_ITER", 2)  # Pearson-York needs more: the refusal of a slope that has not settled
    x = [0.0, 0.9, 1.8, 2.6, 3.3, 4.4, 5.2, 6.1, 6.5, 7.4]
    y = [5.9, 5.4, 4.4, 4.6, 3.5, 3.7, 2.8, 2.8, 2.4, 1.5]
    wx = [1000, 1000, 500, 800, 200, 80, 60, 20, 1.8, 1]
    wy = [1, 1.8, 4, 8, 20, 20, 70, 70, 100, 500]
    _raises("fit.no_convergence", S.linear_fit, x, y, [v ** -0.5 for v in wx], [v ** -0.5 for v in wy], "line")


def test_beam_and_detector_codes():
    from lfphys.core.optics import beam_reflection as BR
    from lfphys.theories.models import photodetector as PD
    from lfphys.tools import bell_stats as BS
    e = _raises("beam.not_tir", BR.artmann_shift, 1.5, 1.0, 0.5, "s")  # 0.5 rad is below θc = 0.7297 rad
    assert e.data["theta"] == 0.5
    e = _raises("beam.waist_small", BR.reflect, [1.5, 1.0], [], 633e-9, 0.8, 1e-6, (1.0, 0.0))
    assert e.data["kw0"] < e.data["lim"] == BR.MIN_KW0
    _raises("detector.bad_window", PD.pulse_trial_background, 100.0, 0.0)
    _raises("detector.bad_window", PD.background_rate, 1e-6, -1e-9)
    _raises("detector.bad_window", PD.arrival_window_share, float("inf"), 1e-10)
    _raises("detector.bad_window", PD.blind_trials, 2176e-9, 0.0)
    e = _raises("detector.blind_exceeds_run", PD.invalid_trials, 1e-3, 1e-3, 1e-6)  # 1 ms blind in 1 µs trials
    assert e.data["n"] > e.data["lim"] == PD.MAX_BLIND_TRIALS
    assert PD.invalid_trials(1e-3, 2176e-9, 1e-6) > 0  # Giustina's digitizers: 2 or 3 trials, well inside
    _raises("bell_stats.bad_modes", BS.pair_pgf, 0.5, 1e-3, "thermal", 0.0)
    _raises("bell_stats.bad_modes", BS.pair_pgf, 0.5, 1e-3, "poisson", 2.0)
    import numpy as np
    _raises("bell_stats.bad_modes", PD.thermal_numbers, 1e-3, -1.0, 4, np.random.default_rng(1))


def test_time_profile_codes():
    """RB1 E: a driven Hamiltonian's time profiles refuse what they cannot evaluate (core.quantum.schrodinger_nd)."""
    from lfphys.core.quantum import schrodinger_nd as S
    _raises("quantum.bad_profile", S.ramp, 0.0, -1.0)
    _raises("quantum.bad_profile", S.pulse, 0.0, 0.0)
    _raises("quantum.bad_profile", S.Pulse, 0.0, 1.0, 1.0, "square")
    _raises("quantum.bad_profile", S.switch, float("nan"))
    _raises("quantum.bad_profile", S.sinusoid, 1.0, float("inf"))
    assert S.ramp(0.0, 0.0)(0.0) == 1.0 and S.ramp(0.0, 0.0)(-1e-300) == 0.0  # zero duration: the switch


def test_frozen_drive_and_state_mismatch_codes():
    """RB1 P-E1 (review R-E1, E1-5 and E1-8): the guidance over an interval refuses a driven operator's ``H`` (the drive
    frozen at one time) while the drive changes, and a saved operator state refuses an operator of another frame."""
    import numpy as np

    from lfphys.core.quantum import schrodinger_nd as S
    from lfphys.theories.interpretations import bohm
    g = S.Grid((32, 32), 0.3)
    tube = S.flux_tube(2 * math.pi, (0.0, 0.0), 0.6)
    op = S.SplitOperator(S.DrivenHamiltonian(S.Hamiltonian(g), A_terms=[(tube, S.switch(0.05, 0.0, 0.5))]), 0.01,
                         force_cpu=True, why="test")
    a = op.put(g.gaussian((0.0, -3.0), (0.0, 2.0), (1.0, 1.0)))
    b = op.step(a, 1)
    c = op.step(b, 1)
    X = np.array([[1.0, -3.0], [-1.0, -2.5]])
    _raises("quantum.frozen_drive", bohm.advance_ensemble, g, (a, b, c), X, 0.02, op.H)
    _raises("quantum.frozen_drive", bohm.advance_ensemble, g, (a, b, c), X, 0.02, op.H, t0=0.0)
    other = S.SplitOperator(S.Hamiltonian(g), 0.02, force_cpu=True, why="test")
    e = _raises("quantum.state_mismatch", other.set_state, op.state())
    assert data_of(e)["keys"] == ["dt"]


def test_sorkin_codes():
    """RB1 E3: Sorkin's κ refuses malformed closures and a dark centre for Sawant et al.'s normalisation
    (core.quantum.sorkin)."""
    import numpy as np

    from lfphys.core.quantum import sorkin as S
    P = {s: np.ones(5) for s in S.CLOSURES}
    e = _raises("sorkin.bad_input", S.epsilon, {s: v for s, v in P.items() if s != "AB"})
    assert data_of(e)["missing"] == ["AB"]
    _raises("sorkin.bad_input", S.epsilon, {**P, "AB": np.ones(4)})
    P["ABC"] = np.array([1.0, 1.0, 0.0, 1.0, 1.0])
    e = _raises("sorkin.dark_centre", S.kappa_sawant, P, 2)
    assert data_of(e)["centre"] == 2 and data_of(e)["p"] == 0.0


def test_line_codes():
    """RB1 F3, P-E3: a line recorder refuses a line that is not in free space, a derived quantity before the check, and
    a window face that reflects more than the caller's limit (core.quantum.line_spectrum)."""
    import math

    import numpy as np

    from lfphys.core.quantum import line_spectrum as LS
    from lfphys.core.quantum import schrodinger_nd as S
    E0 = 2 * math.pi ** 2
    g = S.Grid((32, 96), 1 / 8)
    W = S.absorbing_layer(g, 1, "high", 2.0, 2 * E0) + S.absorbing_layer(g, 1, "low", 2.0, 2 * E0)
    V = np.zeros(g.shape)
    V[:, 60] = E0  # a ridge beyond the line
    rec = LS.LineRecorder(g, 1, 48, [E0])
    e = _raises("line.not_free", rec.check_free, S.Hamiltonian(g, V=V, W=W))
    assert data_of(e)["what"] == "V"
    _raises("line.unchecked", rec.far_field, 0, 0.0)
    e = _raises("line.face_reflects", rec.check_free, S.Hamiltonian(g, W=W), max_reflection=1e-6)
    assert data_of(e)["face"] == "beyond" and data_of(e)["reflection"] > 1e-6
def test_oscillator_codes():
    """AB4 E-OSC: the refusals of core.mechanics.oscillators and theories.models.drag_cylinder (one condition each)."""
    from lfphys.core.mechanics import oscillators as O
    from lfphys.theories.models import drag_cylinder as DC
    bob = O.Bob.sphere(0.0254, 7850.0)
    _raises("oscillator.bad_input", O.Pendulum, bob, 0.01)
    e = _raises("oscillator.slack", O.Pendulum(bob, 1.0).release, 100.0, 1.0)
    assert e.data["t"] == 0.0 and e.data["F"] < 0
    e = _raises("oscillator.max_load", O.SpringOscillator, O.Spring(3.0, max_load=2.0), 0.25)
    assert e.data["when"] == "static" and e.data["max"] == 2.0
    e = _raises("oscillator.coils_closed", O.SpringOscillator(O.Spring(10.0, initial_tension=2.0), 0.1).run, 1.0)
    assert e.data["F0"] == 2.0
    _raises("oscillator.no_steady_state", O.SpringOscillator(O.Spring(10.0), 0.1).harmonic_balance, 10.0, 1e-3)
    e = _raises("oscillator.spring_slack", O.SpringOscillator(O.Spring(10.0, wound="open"), 0.01).run, 1.0,
                displacement=-0.02)
    assert e.data["t"] > 0
    e = _raises("drag_cylinder.re_range", DC.cd_cross, 3e5)
    assert e.data["re"] == 3e5


def test_rigid_codes():
    """AB4 E-RIG: the refusals of core.mechanics.rigid (one condition each)."""
    from lfphys.core.mechanics import rigid as RB
    e = _raises("rigid.bad_input", RB.Friction, 0.2, 0.3)
    assert e.data == {"s": 0.2, "k": 0.3}
    e = _raises("rigid.slack", RB.Tackle(fixed=[RB.Sheave(0.025, 0.0, RB.Pivot(threshold=0.01))]).pull, 0.01, sense=-1)
    assert e.data["i"] == 1 and e.data["F"] < 0
    e = _raises("rigid.max_load", RB.Tackle(moving=[RB.Sheave(0.025)], max_load=5.0).pull, 0.6)
    assert e.data["max"] == 5.0


def test_orbit_motor_and_wire_codes():
    """AB3 E-LOR: one refusal of core.em.charge_orbit, theories.approx.dc_motor and theories.approx.clamped_wire each (every
    condition: test_charge_orbit, test_dc_motor, test_clamped_wire), with its numbers."""
    from lfphys.core.em import charge_orbit as CO
    from lfphys.theories.approx import clamped_wire as CW
    from lfphys.theories.approx import dc_motor as DM
    e = _raises("charge_orbit.bad_input", CO.kinetic_start, -1.6e-19, 9.1e-31, -300.0, (1, 0, 0))
    assert e.data == {"U": -300.0}
    e = _raises("motor.sheet_inconsistent", DM.MotorLine.from_sheet, 12.0, 5800.0, 0.08, 4750.0, 0.35, torque=4.0e-3)
    assert e.data["quantity"] == "torque" and e.data["sheet"] == 4.0e-3 and e.data["model"] > 5.0e-3
    e = _raises("clamped_wire.large_bow", CW.bow, 0.4e-3, 0.2, 1e-6, 0.05, E=1.1e11)
    assert e.data["L"] == 0.2 and e.data["w"] > 0.02


def test_magnetics_and_geomagnetic_codes():
    """AB3 E-MAG-A: the refusals of core.em.magnetic_field and core.em.geomagnetic (one condition each)."""
    import numpy as np

    from lfphys.core.em import geomagnetic as G
    from lfphys.core.em import magnetic_field as M
    wire = M.Filament([[0, 0, -1], [0, 0, 1]], 5.0)
    cube = M.Magnet(M.Cuboid((0.01, 0.01, 0.01), 1.2))
    _raises("magnetics.bad_input", M.Filament, [[0, 0, 0], [0, 0, 0]])
    e = _raises("magnetics.on_current", wire.B, (0, 0, 0.25))
    assert e.data["z"] == 0.25
    _raises("magnetics.on_current", cube.B, (0.005, 0, 0))
    _raises("magnetics.inside_magnet", M.force_on_current, wire, cube)
    ax = (0.0, 1.0)
    e = _raises("magnetics.outside_map", M.FieldMap((ax, ax, ax), np.zeros((2, 2, 2, 3))).B, (0, 0, 2.0))
    assert e.data["z"] == 2.0
    _raises("magnetics.null_point", M.field_line, M.Uniform((0, 0, 0)), [[0, 0, 0]], 1.0)

    class Noise:                                                 # a field without a limit under refinement
        B = staticmethod(lambda X, singular="refuse": np.sin(1e13 * np.asarray(X)))
    with pytest.raises(RuntimeError) as r:
        M.force_on_current(M.Filament([[0, 0, 0], [1.1, 0.7, 0.3]]), Noise(), rtol=1e-6)
    assert code_of(r.value) == "magnetics.no_convergence"
    _raises("geomagnetic.bad_input", G.earth_field, 91.0, 0.0)
    e = _raises("geomagnetic.outside_epoch", G.earth_field, 55.75, 37.62, 150.0, 2031.5)
    assert e.data["year"] == 2031.5


def test_permanent_magnet_needle_and_filings_codes():
    """AB3 E-MAG-C: the refusals of theories.models.permanent_magnet, magnetic_needle and iron_filings (one condition
    each; the two no_convergence that a set-up can reach)."""
    from lfphys.core.em import magnetic_field as M
    from lfphys.theories.models import iron_filings as F
    from lfphys.theories.models import magnetic_needle as N
    from lfphys.theories.models import permanent_magnet as P
    line = P.MagnetMaterial(0.4, 1.1, H_min=-1.0e5)
    bar = P.BarMagnet((0.01, 0.01, 0.02), line, cells=(2, 2, 4))
    _raises("permanent_magnet.bad_input", P.MagnetMaterial, 0.4, 0.9, H_min=-1e5)
    _raises("permanent_magnet.not_settled", bar.B, (0, 0, 0.05))
    e = _raises("permanent_magnet.off_curve", P.equilibrate, [bar], (0, 0, -2.0e5))
    assert e.data["H_min"] == -1.0e5 and e.data["H"] < -2.0e5
    with pytest.raises(RuntimeError) as r:
        P.equilibrate([bar], max_steps=1)
    assert code_of(r.value) == "permanent_magnet.no_convergence"
    needle = N.Needle(0.05)
    _raises("needle.bad_input", N.Pivot, -1.0)
    wire = M.Filament([[0.0251, 0, -1], [0.0251, 0, 1]], 5.0)
    with pytest.raises(RuntimeError) as r:
        N.torque(needle, wire)
    assert code_of(r.value) == "needle.no_convergence"
    _raises("filings.bad_input", F.Filing, 1e-3, 1.0)
    _raises("filings.no_room", F.settle, M.Magnet(M.Cuboid((0.1, 0.1, 0.1), 1.0)), 10, size=(0.05, 0.05))
