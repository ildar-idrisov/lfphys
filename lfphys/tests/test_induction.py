# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""core.em.induction and theories.approx.induction_circuit (AB4 step E-IND): each against a closed form or a second
method, with tolerances far above round-off and far below the effect of a changed sign, factor 2 or unit."""

import math

import numpy as np
import pytest

from lfphys.codes import code_of
from lfphys.core.em import induction as ind
from lfphys.core.em.magnetostatics import maxwell_loops, square_loops_general, square_mutual

MU0 = ind.MU0


def approx(expected, rel=None, abs=0.0):
    """pytest.approx without its default absolute tolerance of 1e-12 (fluxes and inductances here are 1e-12 … 1e-6)."""
    return pytest.approx(expected, rel=1e-6 if rel is None and abs == 0.0 else rel, abs=abs)
MAG = ind.Cylinder(0.0075, 0.030, 1.30)                  # the design's magnet Ø15 × 30 mm
# LD 562 15 as theories.models.iron_core.ld_winding describes it (bore half-side and thickness from the printed R)
P15, T15 = 0.02290791299572914, 0.009162978572970229


def W15(shape="square", **kw):
    return ind.Winding(shape, P15, T15, 0.07, 1000, **kw)


# ---------------------------------------------------------------------------------------------- loops and circles

@pytest.mark.parametrize("a,b,d", [(0.02, 0.03, 0.01), (0.02, 0.0201, 0.0), (0.01, 0.5, 0.2), (0.3, 0.001, 0.0),
                                   (0.05, 0.05, 0.3)])
def test_loop_potential_is_maxwells_mutual_inductance(a, b, d):
    """2πb A_φ(b, d) of a unit loop of radius a = Maxwell's M of coaxial circles (both directions)."""
    M = maxwell_loops(a, b, d)
    assert 2 * math.pi * b * float(ind.loop_A(a, b, d)) == approx(M, rel=1e-9)
    assert 2 * math.pi * a * float(ind.loop_A(b, a, d)) == approx(M, rel=1e-9)


def test_loop_potential_near_axis_and_far_without_cancellation():
    """On the axis A_φ → µ₀IR²r/(4(R² + z²)^{3/2}) (the dipole-like limit) with no loss of digits; far away the
    dipole µ₀ m r/(4π ρ³)."""
    R = 0.02
    for r, z in ((1e-9, 0.0), (1e-6, 0.03), (1e-4, -0.01)):
        assert float(ind.loop_A(R, r, z)) == approx(MU0 * R * R * r / (4 * (R * R + z * z) ** 1.5), rel=1e-6)
    r, z = 30.0, 40.0
    assert float(ind.loop_A(R, r, z)) == approx(MU0 * math.pi * R * R * r / (4 * math.pi * 50.0 ** 3), rel=1e-6)


@pytest.mark.parametrize("a,b,d", [(0.02, 0.035, 0.01), (0.03, 0.01, -0.02)])
def test_circle_winding_flux_is_maxwell_and_whole_turn_equals_octant(a, b, d):
    """A loop's flux through a circular turn by ∮A·dl (octant × 8 and the whole turn) = Maxwell's M; the loop's
    exact B_r integrated over the turn = −dM/dd."""
    src = ind.Loop(a, 2.5)
    w = ind.Winding("circle", b, 0.0, 0.0, 3, centre=d)
    M = maxwell_loops(a, b, d)
    assert ind.flux_linkage(src, w) == approx(3 * 2.5 * M, rel=1e-10)
    assert ind.flux_linkage(src, w, octant=False) == approx(3 * 2.5 * M, rel=1e-10)
    # moving the source by +δ moves the turn by −δ relative to it
    h = 1e-6
    dM = (maxwell_loops(a, b, d - h) - maxwell_loops(a, b, d + h)) / (2 * h)
    assert ind.dlinkage_dz(src, w, 0.0) == approx(3 * 2.5 * dM, rel=1e-6)


# ---------------------------------------------------------------------------------------------- square turns

def _square_source_flux(s1, I, winding, general=True):
    """∮A·dl over ``winding``'s turns (the engine's turn paths) of a square loop of half-side s1 at z = 0: A of each
    straight segment in closed form, µ₀I/(4π) û ln((r₁ + r₂ + ℓ)/(r₁ + r₂ − ℓ))."""
    P, D, Wt = winding.path_points(octant=not general)
    c = [(s1, s1), (-s1, s1), (-s1, -s1), (s1, -s1)]
    A = np.zeros_like(P)
    for k in range(4):
        p1 = np.array([*c[k], 0.0])
        p2 = np.array([*c[(k + 1) % 4], 0.0])
        ell = np.linalg.norm(p2 - p1)
        r1 = np.linalg.norm(P - p1, axis=-1)
        r2 = np.linalg.norm(P - p2, axis=-1)
        A += MU0 * I / (4 * math.pi) * np.log((r1 + r2 + ell) / (r1 + r2 - ell))[..., None] * (p2 - p1) / ell
    return winding.turns * float(np.sum(Wt * np.einsum("tmk,tmk->t", A, D)))


@pytest.mark.parametrize("s2,u", [(0.03, 0.02), (0.02, 0.05), (0.012, 0.0)])
def test_square_turns_against_neumann(s2, u):
    """The engine's square turn paths (sides, orientation, the octant's mirror and turns) carry a square loop's flux
    = Neumann's mutual inductance of coaxial squares (``square_loops_general``)."""
    w = ind.Winding("square", s2, 0.0, 0.0, 7, centre=u, n_path=24)
    assert _square_source_flux(0.02, 1.5, w) == approx(7 * 1.5 * square_loops_general(0.02, s2, u), rel=1e-9)


def test_square_windings_against_square_mutual():
    """Two thick square windings: the engine's turns and weights (``Winding.turn_list``) against
    ``magnetostatics.square_mutual`` (Neumann over the sections), by the segments' Biot–Savart flux (``_segment_B``
    over each turn's area): the reciprocity's coil field is right in size and sense."""
    w1 = ind.Winding("square", 0.02, 0.005, 0.03, 200, centre=0.0)
    w2 = ind.Winding("square", 0.03, 0.004, 0.02, 300, centre=0.06)
    M = square_mutual(0.02, 0.005, (-0.015, 0.015), 200, 0.03, 0.004, (0.05, 0.07), 300)
    # flux of w1 (1 A) through w2: B_z of w1's segments over each turn of w2 (Gauss-Legendre over the square)
    x, wq = np.polynomial.legendre.leggauss(24)
    tot = 0.0
    for p2, _, z2, wt2 in w2.turn_list():
        X, Y = np.meshgrid(p2 * x, p2 * x, indexing="ij")
        WW = np.outer(wq, wq) * p2 * p2
        pts = np.stack([X, Y, np.full_like(X, z2)], -1)
        Bz = np.zeros_like(X)
        for p1, _, z1, wt1 in w1.turn_list():
            c = [(p1, p1), (-p1, p1), (-p1, -p1), (p1, -p1)]
            for k in range(4):
                a1, a2 = np.array([*c[k], z1]), np.array([*c[(k + 1) % 4], z1])
                Bz += wt1 * w1.turns * ind._segment_B(a1, a2, pts)[..., 2]
        tot += wt2 * w2.turns * float(np.sum(WW * Bz))
    assert tot == approx(M, rel=1e-7)


# ---------------------------------------------------------------------------------------------- magnet limits

def test_magnet_far_field_is_the_dipole_and_near_axis_the_solenoid():
    """A small coaxial circle: πr²B_axis − πr⁴B_axis''/8 (the next term in r²) of the finite solenoid's closed form;
    far away the dipole of m = (B_r/µ₀)V (5.4844 A m²); a sphere is the dipole exactly."""
    assert MAG.moment == approx(1.30 / MU0 * math.pi * 0.0075 ** 2 * 0.03, rel=1e-14)
    for r, z in ((0.5e-3, 0.02), (1e-3, 0.0), (0.3e-3, -0.05)):
        h = 1e-4
        B = lambda zz: float(ind.solenoid_axis_field(MAG.a, MAG.h, MAG.Br, zz))
        B2 = (B(z + h) - 2 * B(z) + B(z - h)) / (h * h)
        flux = ind.flux_linkage(MAG, ind.Winding("circle", r, 0, 0, 1, n_path=8), (0, 0, -z))
        assert flux == approx(math.pi * r * r * B(z) - math.pi * r ** 4 * B2 / 8, rel=2e-6)
    for r, z in ((0.02, 0.5), (0.05, -0.8)):
        assert 2 * math.pi * r * float(MAG.A_phi(r, z)) == approx(float(ind.dipole_flux(MAG.moment, r, z)),
                                                                          rel=3e-3)
        assert 2 * math.pi * r * float(MAG.A_phi(r, z)) != approx(float(ind.dipole_flux(MAG.moment, r, z)),
                                                                          rel=3e-4)
    sph = ind.Sphere(0.01, Br=1.2)
    assert sph.moment == approx(1.2 / MU0 * 4 / 3 * math.pi * 1e-6, rel=1e-14)
    assert 2 * math.pi * 0.012 * float(sph.A_phi(0.012, 0.0)) == approx(
        float(ind.dipole_flux(sph.moment, 0.012, 0.0)), rel=1e-14)


def test_sheet_radial_field_is_exact():
    """B_r of the magnet (two end loops) = −∂A_φ/∂z of the Gauss–Legendre sheet, also 0.2 mm off the surface; B_r is
    odd in z and points outward above a magnet magnetised along +z."""
    for r, z in ((0.0077, 0.0151), (0.02, 0.01), (0.0076, 0.0), (0.004, 0.02)):
        h = 1e-7
        num = -(float(MAG.A_phi(r, z + h)) - float(MAG.A_phi(r, z - h))) / (2 * h)
        assert float(MAG.B_r(r, z)) == approx(num, rel=1e-6, abs=1e-9)
    assert float(MAG.B_r(0.01, 0.02)) > 0 and float(MAG.B_r(0.01, -0.02)) == approx(-float(MAG.B_r(0.01, 0.02)))


def test_ring_magnet_is_the_difference_of_two_cylinders():
    ring = ind.Cylinder(0.01, 0.005, 1.2, inner_radius=0.004)
    full, core = ind.Cylinder(0.01, 0.005, 1.2), ind.Cylinder(0.004, 0.005, 1.2)
    for r, z in ((0.015, 0.003), (0.002, 0.01)):
        assert float(ring.A_phi(r, z)) == approx(float(full.A_phi(r, z) - core.A_phi(r, z)), rel=1e-12)
    assert ring.moment == approx(full.moment - core.moment, rel=1e-14)


# ---------------------------------------------------------------------------------------------- LD's coil

def test_ld_coil_linkage_two_methods_and_the_design():
    """562 15 (square turns): the A-path method against the reciprocity ∫M·B_coil dV (independent quadratures and
    formulas), on the axis and tilted; Ψ(0) = 72.620 mWb and the steepest dΨ/dz 1.3655 Wb/m at 36 mm of the design's
    prototype (the same physics, its own code); the wound turns' rounded corners +0.12 %."""
    w = W15()
    psi0 = ind.flux_linkage(MAG, w)
    assert psi0 == approx(ind.reciprocal_linkage(MAG, w), rel=1e-9)
    assert psi0 == approx(0.072620, abs=2e-6)
    for c, th in (((0, 0, 0.03), 0.7), ((0.004, -0.002, -0.06), 2.0)):
        ax = (math.sin(th), 0.0, math.cos(th))
        assert ind.flux_linkage(MAG, w, c, ax) == approx(ind.reciprocal_linkage(MAG, w, c, ax), rel=1e-8)
    assert ind.dlinkage_dz(MAG, w, 0.036) == approx(-1.3661, abs=5e-4)
    rel = ind.flux_linkage(MAG, W15("wound")) / psi0 - 1
    assert 0.0008 < rel < 0.0016


def test_magnet_flipped_and_on_the_far_side_changes_sign():
    w = W15()
    assert ind.flux_linkage(MAG, w, (0, 0, 0.05), (0, 0, -1)) == approx(-ind.flux_linkage(MAG, w, (0, 0, 0.05)),
                                                                                rel=1e-12)
    assert ind.dlinkage_dz(MAG, w, -0.04) == approx(-ind.dlinkage_dz(MAG, w, 0.04), rel=1e-12)
    assert ind.dlinkage_dz(MAG, w, -0.04) > 0        # approaching from below with +z up: the flux grows


def test_axial_table_errors_and_derivative():
    z = np.linspace(-0.2, 0.2, 81)
    tab = ind.axial_table(MAG, W15(), z, check_every=20)
    e = tab.error
    assert e["quadrature_psi"] < 1e-7 * e["psi_scale"] and e["quadrature_dpsi"] < 1e-7 * e["dpsi_scale"]
    assert e["interpolation_psi"] < 1e-4 * e["psi_scale"] and e["interpolation_dpsi"] < 5e-3 * e["dpsi_scale"]
    assert np.allclose(tab(z, 1), tab.dpsi, rtol=0, atol=1e-12)
    zz = 0.0123
    h = 1e-6
    assert float(tab(zz, 1)) == approx((float(tab(zz + h)) - float(tab(zz - h))) / (2 * h), rel=1e-6)
    with pytest.raises(ValueError) as ex:
        tab(0.3)
    assert code_of(ex.value) == "induction.out_of_table"


def test_rotation_table_sphere_is_cosine_and_cylinder_two_methods():
    """A dipole turned at the coil's axis: Ψ(θ) = Ψ(0) cos θ exactly; the cylinder's table against the reciprocity
    at angles between nodes, and Ψ(θ + π) = −Ψ(θ)."""
    w = W15()
    sph = ind.Sphere(0.008, Br=1.3)
    rt = ind.rotation_table(sph, w, -0.06, n=16)
    th = np.array([0.3, 1.1, 2.9])
    assert np.allclose(rt(th), rt.psi[0] * np.cos(th), rtol=0, atol=1e-10 * abs(rt.psi[0]))
    assert np.allclose(rt(th, 1), -rt.psi[0] * np.sin(th), rtol=0, atol=1e-9 * abs(rt.psi[0]))
    rc = ind.rotation_table(MAG, w, -0.0675, n=32)
    for t in (0.37, 1.9):
        ref = ind.reciprocal_linkage(MAG, w, (0, 0, -0.0675), (math.sin(t), 0, math.cos(t)))
        assert float(rc(t)) == approx(ref, abs=1e-6 * rc.error["psi_scale"])
        assert float(rc(t + math.pi)) == approx(-float(rc(t)), abs=1e-6 * rc.error["psi_scale"])
    assert rc.error["interpolation_psi"] < 1e-6 * rc.error["psi_scale"]


# ---------------------------------------------------------------------------------------------- motion and energy

@pytest.fixture(scope="module")
def tab15():
    return ind.axial_table(MAG, W15(), np.linspace(-0.25, 0.25, 101), check_every=50)


def test_emf_integral_is_minus_n_delta_phi(tab15):
    """A magnet dropped through the open coil: ∫ε dt = −(Ψ(end) − Ψ(start)) with Ψ computed directly (not from the
    table), the entering lobe negative (flux growing), the leaving one positive and larger (faster)."""
    m = MAG.mass(7500.0)
    res = ind.move(m, 0.10, 0.0, 1.0, table=tab15, g=-9.81, stop=lambda t, s, v: s + 0.2, max_step=2e-4)
    direct = ind.flux_linkage(MAG, W15(), (0, 0, res["s"][-1])) - ind.flux_linkage(MAG, W15(), (0, 0, 0.10))
    assert res["emf_integral"][-1] == approx(-direct, rel=1e-5)
    e, s = res["emf"], res["s"]
    assert e[s > 0].min() < 0 and e[s < 0].max() > 0
    assert e[s < 0].max() / -e[s > 0].min() == approx(1.447, abs=0.01)
    assert res["v"][-1] == approx(-math.sqrt(2 * 9.81 * 0.30), rel=1e-6)       # open coil: free fall


def test_energy_balance_with_a_shorted_coil_and_a_wall(tab15):
    """Ledger: ½mv² − mgs + ½Li² + ∫Ri² + ∫Kv² − ∫F v constant (DOP853 to 10⁻¹⁰); the coil's force opposes the
    motion (Lenz) and so does the wall's."""
    m = MAG.mass(7500.0)
    push = lambda t, s, v: 0.05 * math.sin(20 * t)
    res = ind.move(m, -0.2, 2.5, 0.5, table=tab15, R=9.5, L=0.036, g=-9.81, drag=0.2, force=push,
                   stop=lambda t, s, v: s - 0.2)
    assert abs(res["residual"]).max() < 1e-8 * res["scale"]
    assert res["heat_coil"][-1] > 0.03 * res["scale"] and res["heat_wall"][-1] > 0.5 * res["scale"]
    assert abs(res["work_ext"][-1]) > 0.005 * res["scale"]
    # Lenz with L = 0 (the current follows at once): the force always against the velocity
    r0 = ind.move(m, -0.2, 0.5, 0.6, table=tab15, R=1.0, g=0.0, stop=lambda t, s, v: s - 0.2)
    assert np.all(r0["F_coil"] * r0["v"] <= 1e-15)
    assert r0["heat_coil"][-1] == approx(0.5 * m * (0.5 ** 2 - r0["v"][-1] ** 2), rel=1e-8)


def test_circuit_element_against_the_direct_ode(tab15):
    """The same fall through 562 15 shorted (R 9.5 Ω, L 36 mH): the element in theories.approx.circuits (TR-BDF2)
    against core's DOP853; the circuit's ledger closes; the coil's force is iΨ' with the sign of a brake."""
    from lfphys.theories.approx import circuits as C
    from lfphys.theories.approx.circuits_elements import Resistor
    from lfphys.theories.approx.induction_circuit import MagnetCoil
    m = MAG.mass(7500.0)
    T_end = 0.25
    ref = ind.move(m, 0.12, 0.0, T_end, table=tab15, R=9.5 + 1e-3, L=0.036, g=-9.81,
                   t_eval=np.linspace(0, T_end, 51))
    ckt = C.Circuit()
    ckt.add(MagnetCoil("mc", "a", "0", tab15, L=0.036, R=9.5, mass=m, s0=0.12, g=-9.81),
            Resistor("load", "a", "0", 1e-3))
    tr = ckt.transient(T_end, start="dc", reltol=1e-9, iabstol=1e-13, t_points=np.linspace(0, T_end, 51))
    out = tr.run()
    v = out["x"][:, ckt.node("mc.v")]
    i = out["x"][:, ckt.node("mc.i")]
    assert np.max(np.abs(v - ref["v"])) < 1e-6 * np.max(np.abs(ref["v"]))
    assert np.max(np.abs(i - ref["i"])) < 1e-5 * np.max(np.abs(ref["i"]))
    assert np.max(np.abs(ref["i"])) > 0.01                                     # a real current, tens of mA
    assert tr.energy()["relative"] < 1e-6


def test_prescribed_motion_and_the_drive_force(tab15):
    """A magnet pushed at 0.3 m/s through 562 15 shorted: the element's current against L di/dt + Ri = −Ψ'v by
    DOP853; the driver's work = the coil's heat + ½Li² at the end (the ledger's «generated»)."""
    from scipy.integrate import solve_ivp
    from lfphys.theories.approx import circuits as C
    from lfphys.theories.approx.circuits_elements import Resistor
    from lfphys.theories.approx.induction_circuit import MagnetCoil
    v, R, L = 0.3, 9.5, 0.036
    T_end = 1.5
    ckt = C.Circuit()
    el = MagnetCoil("mc", "a", "0", tab15, L=L, R=R, motion=lambda t: (-0.2 + v * t, v))
    ckt.add(el, Resistor("short", "a", "0", 1e-9))
    tt = np.linspace(0, T_end, 301)
    tr = ckt.transient(T_end, start="dc", reltol=1e-9, iabstol=1e-13, t_points=tt)
    out = tr.run()
    i = out["x"][:, ckt.node("mc.i")]
    i_dc = -float(tab15(-0.2, 1)) * v / R          # the DC start: the steady current of the motion at t = 0
    sol = solve_ivp(lambda t, y: [(-float(tab15(-0.2 + v * t, 1)) * v - R * y[0]) / L], (0, T_end), [i_dc],
                    method="DOP853", rtol=1e-11, atol=1e-15, t_eval=tt)
    assert np.max(np.abs(i - sol.y[0])) < 1e-5 * np.max(np.abs(sol.y[0]))
    assert np.max(np.abs(i)) == approx(0.0431, rel=0.01)                 # the design's 43.05 mA
    led = tr.energy()
    e = led["elements"]["mc"]
    assert e["generated"] == approx(e["dissipated"] + e["stored_end"] - e["stored_start"], rel=1e-5)
    x_end = out["x"][-1]
    assert el.drive_force(np.r_[0, 0, x_end[ckt.node("mc.i")]], T_end) == approx(
        -el.coil_force(np.r_[0, 0, x_end[ckt.node("mc.i")]], T_end))


# ---------------------------------------------------------------------------------------------- eddy currents

def test_wall_drag_dipole_closed_forms():
    """A sphere (an exact dipole) in a wall: the quadrature against 45µ₀²m²σ(r_in⁻³ − r_out⁻³)/3072; the thin-wall
    45µ₀²m²σw/(1024a⁴) as its limit (relative difference of order (w/a)²)."""
    sph = ind.Sphere(0.005, moment=1.4)
    K = ind.wall_drag(sph, 0.0065, 0.0075, 5e7)
    assert K == approx(ind.dipole_wall_drag(1.4, 0.0065, 0.0075, 5e7), rel=1e-8)
    thin = ind.dipole_wall_drag(1.4, 0.007, sigma=5e7, w=0.001)
    assert abs(K / thin - 1) < 0.02 and abs(K / thin - 1) > 1e-4
    K2 = ind.wall_drag(sph, 0.00695, 0.00705, 5e7)
    assert K2 == approx(ind.dipole_wall_drag(1.4, 0.007, sigma=5e7, w=0.0001), rel=3e-4)
    assert ind.wall_drag(sph, 0.0065, 0.0075, 2.5e7) == approx(K / 2, rel=1e-12)


def test_wall_drag_finite_magnet_and_tube_ends():
    """A long magnet in a close tube brakes less than its dipole (the design's 4.0952e-8 and 2.0959e-8 per S/m, its
    prototype's finite differences); a short tube brakes less than an infinite one, symmetric about its middle."""
    m1 = ind.Cylinder(0.006, 0.012, 1.30)
    K1 = ind.wall_drag(m1, 0.0065, 0.0075, 1.0)
    assert K1 == approx(4.0952e-8, rel=5e-4)          # the prototype's own difference: +2.8e-4
    m2 = ind.Cylinder(0.005, 0.020, 1.30)
    assert ind.wall_drag(m2, 0.0065, 0.0075, 1.0) == approx(2.0959e-8, rel=5e-4)
    # a second method: (∂Φ/∂z)²/(2πr) with Φ = 2πrA_φ by the Gauss–Legendre sheet and central differences
    # (the design's 0.1 mm grid: −3.3e-4, its difference above), Richardson's extrapolation of 0.05 and 0.025 mm
    xr, wr = np.polynomial.legendre.leggauss(12)
    rr = 0.007 + 0.0005 * xr
    k2 = []
    for n in (3201, 6401):
        zz = np.linspace(-0.08, 0.08, n)
        k2.append(sum(w * np.trapezoid(np.gradient(2 * math.pi * r * m1.A_phi(r, zz), zz) ** 2, zz) / (2 * math.pi * r)
                      for r, w in zip(rr, 0.0005 * wr)))
    assert k2[1] + (k2[1] - k2[0]) / 3 == approx(K1, rel=2e-6)
    assert k2[1] != approx(K1, rel=5e-6)
    assert K1 < ind.dipole_wall_drag(m1.moment, 0.007, sigma=1.0, w=0.001)
    half = ind.wall_drag(m1, 0.0065, 0.0075, 1.0, z_lo=0.0)
    assert half == approx(K1 / 2, rel=1e-6)
    assert ind.wall_drag(m1, 0.0065, 0.0075, 1.0, z_lo=-0.05, z_hi=0.05) < K1
    with pytest.raises(ValueError) as ex:
        ind.wall_drag(m1, 0.0055, 0.0075, 1.0)
    assert code_of(ex.value) == "induction.inside_source"


def test_terminal_speed_by_the_ode():
    """A magnet released in a tube reaches m g/K within a few m/K (DOP853 with the wall's drag)."""
    m1 = ind.Cylinder(0.006, 0.012, 1.30)
    K = ind.wall_drag(m1, 0.0065, 0.0075, 46e6)
    mass = m1.mass(7500.0)
    res = ind.move(mass, 0.0, 0.0, 20 * mass / K, g=-9.81, drag=K)
    assert res["v"][-1] == approx(-mass * 9.81 / K, rel=1e-8)
    assert abs(res["residual"]).max() < 1e-9 * res["scale"]
    assert ind.magnetic_reynolds(46e6, res["v"][-1], 0.001) == approx(MU0 * 46e6 * 0.001 * mass * 9.81 / K)


# Levin, da Silveira & Rizzato, Am. J. Phys. 74, 815 (2006), arXiv:physics/0603270v2 (read 2026-12-23): «copper pipe
# (conductivity ρ = 1.75 × 10−8 Ωm) of length L = 1.7m, radius a = 7.85mm, and wall thickness w = 1.9mm; three neodymium
# cylindrical magnets of mass 6g each, radius r = 6.35mm, and height d = 6.35mm»; Table I «n magnets B(mT) vexp (10−2
# m/s)»: «1 393 7.4», «2 501 6.4», «3 516 7.2»; B measured «at the center of one of the flat surfaces», «the probe of
# teslameter is brought in direct contact with the surface». Their own model gives B = (µ₀σ_m/2) d/√(d² + r²) at the
# face, which is ours (the axial field of the sheet at z = h/2), so B_r = 2B√(h² + r²)/h. Nothing is fitted.
LEVIN = ((1, 0.393, 0.074), (2, 0.501, 0.064), (3, 0.516, 0.072))


def _levin_speed(n, B, sigma):
    h = n * 0.00635
    mag = ind.Cylinder(0.00635, h, 2 * B * math.hypot(h, 0.00635) / h)
    return n * 0.006 * 9.81 / ind.wall_drag(mag, 0.00785, 0.00785 + 0.0019, sigma)


# the conductivity each measurement implies (n m g = K v_exp), computed by the engine and by the review R-IND's
# Fourier–Bessel second method (46.4, 51.5, 57.6 MS/m to its printed digits)
LEVIN_SIGMA = (46.43e6, 51.51e6, 57.65e6)


@pytest.mark.parametrize("k", [0, 1, 2])
def test_published_fall_levin_2006_implied_conductivity(k):
    """The conductivity that makes the engine's terminal speed equal each measured one: 46.4, 51.5 and 57.6 MS/m for
    one, two and three magnets (1 %; a ±15 % error of the engine's K moves it by 15 %). One pipe would need three
    values spread over 24 %: the engine does not fit the three cases with one σ. Their pipe's alloy is not named; the
    handbook's 57.1 MS/m that they print and Cu-DHP's 43–49.3 MS/m bracket the three, which says little. The inputs'
    own band: B is a teslameter in contact with the face (K ∝ B², so 5 % in B is 10 % in σ) and v = L/T."""
    n, B, v_exp = LEVIN[k]
    h = n * 0.00635
    K1 = ind.wall_drag(ind.Cylinder(0.00635, h, 2 * B * math.hypot(h, 0.00635) / h), 0.00785, 0.00785 + 0.0019, 1.0)
    assert n * 0.006 * 9.81 / (K1 * v_exp) == approx(LEVIN_SIGMA[k], rel=0.01)
    assert _levin_speed(n, B, LEVIN_SIGMA[k]) == approx(v_exp, rel=0.01)


def test_published_fall_order_of_two_and_three_magnets():
    """Levin et al.'s observation, unfitted: two magnets fall slower than one or three (the dipole would have the
    speed fall as 1/n). At one σ two magnets fall 4.0 % slower than one in the engine (measured: 13.5 %) and three
    25.9 % faster than two (measured: 12.5 %): the order holds, its margins do not."""
    v = [_levin_speed(n, B, 1 / 1.75e-8) for n, B, _ in LEVIN]
    assert v[1] < v[0] and v[1] < v[2]
    assert v[1] / v[0] == approx(0.9596, abs=0.005)
    assert v[2] / v[1] == approx(1.2590, abs=0.005)


def test_published_fall_maclatchy_1993_second_hand():
    """MacLatchy, Backman & Bogan, Am. J. Phys. 61, 1096 (1993), as quoted by Partovi & Morris, Can. J. Phys. 84, 253
    (2006), arXiv:physics/0406085v2 (the original not read): «m = 0.67 A m2 , σ = 5.08 × 107 Ω−1 m−1 , R1 = 7.29 mm,
    R2 = 7.96 mm, L = 6.4 mm, and a = 6.3 mm», «weight of 0.060 N», «we find a magnet speed of 11.9 ± 0.5 cm s−1»
    (their finite magnet), «a measured terminal speed of 12.7 ± 0.4 cm s−1» and «the idealized model, 17.8 cm s−1»
    (their caveat: the magnetisation was not uniform). The engine agrees with their finite-magnet value and is 6.7 %
    below the measurement; the point dipole is 50 % above it."""
    mag = ind.Cylinder(0.0063, 0.0064, MU0 * 0.67 / (math.pi * 0.0063 ** 2 * 0.0064))
    v = 0.060 / ind.wall_drag(mag, 0.00729, 0.00796, 5.08e7)
    assert v == approx(0.119, abs=0.005)
    assert v == approx(0.127, rel=0.08)
    assert 0.060 / ind.dipole_wall_drag(0.67, 0.00729, 0.00796, 5.08e7) > 1.4 * 0.127


# Pal, Sarkar & Panchadhyayee, Phys. Educator 6, 2450008 (2024), arXiv:2605.03291v1 (read 2026-12-23): «Mass (g) 0.260
# 0.501 0.810 1.911», «Diameter (mm) 4.03 5.03 5.88 7.81», moments by torsion 0.0285 (Table 3; Table 2 «0.0284»),
# 0.0466, 0.0760, 0.1821 A m², «a copper pipe of inner and outer diameter 9.56 mm and 15.86 mm», terminal speeds
# (Table 3) about 0.347, 0.250, 0.152, 0.0625 m/s; the copper's conductivity is not printed there; their companion paper
# arXiv:2605.03293v1 assumes «5.6754?107 (?m)-1» at 25 °C (a handbook value, not measured).
PAL_BALLS = ((0.260e-3, 4.03e-3, 0.0285, 0.347), (0.501e-3, 5.03e-3, 0.0466, 0.250), (0.810e-3, 5.88e-3, 0.0760, 0.152),
             (1.911e-3, 7.81e-3, 0.1821, 0.0625))


def test_published_fall_ball_magnets():
    """A regression of the transcribed data only [neutral]: for a sphere the engine's drag is the dipole's closed
    form (tested to 10⁻⁸ above), and Pal et al. compute their «g» from that same formula (their eq. 6) and report it
    constant over the four balls, so a constant ratio restates their result, it does not test the engine. With the
    companion paper's assumed σ (a handbook value) the ratio is 0.964 (σ = 54.7 MS/m would give 1)."""
    ratios = []
    for mass, d, m, v_exp in PAL_BALLS:
        v = mass * 9.81 / ind.wall_drag(ind.Sphere(d / 2, moment=m), 0.00478, 0.00793, 5.6754e7)
        ratios.append(v / v_exp)
    assert max(ratios) - min(ratios) < 0.01
    assert np.mean(ratios) == approx(0.964, abs=0.02)


# ---------------------------------------------------------------------------------------------- a ring

def test_ring_resistance_and_gmd():
    assert ind.ring_resistance(0.025, 2e-5, 3.5e7) == approx(2 * math.pi * 0.025 / (2e-5 * 3.5e7), rel=1e-15)
    assert ind.gmd_rectangle(1.0, 1.0) == approx(0.44705, abs=2e-5)          # the square's 0.44705 a
    from scipy.integrate import dblquad
    for w, hh in ((0.004, 0.002), (0.003, 0.0005)):
        val = dblquad(lambda v, u: (w - u) * (hh - v) * 0.5 * math.log(u * u + v * v), 0, w, 0, hh,
                      epsabs=0, epsrel=1e-12)[0]
        assert math.log(ind.gmd_rectangle(w, hh)) == approx(4 * val / (w * w * hh * hh), abs=1e-8)
    assert ind.ring_inductance(0.025, ind.gmd_circle(0.001)) == approx(
        MU0 * 0.025 * (math.log(8 * 25.0) - 1.75), rel=1e-14)


def test_ring_inductance_against_filaments():
    """A ring of square section 2 × 2 mm, radius 25 mm: µ₀a(ln(8a/g) − 2) against the sum of Maxwell's M over n × n
    filaments (each one's self-term from its own cell's g), extrapolated in n: within (b/a)² ln(a/b)."""
    a, s = 0.025, 0.002

    def filaments(n):
        c = (np.arange(n) + 0.5) / n * s - s / 2
        R, Z = np.meshgrid(a + c, c, indexing="ij")
        R, Z = R.ravel(), Z.ravel()
        tot = 0.0
        for k in range(R.size):
            others = np.arange(R.size) != k
            from scipy.special import ellipe, ellipk
            rr, zz = R[others], Z[others]
            mm = 4 * R[k] * rr / ((R[k] + rr) ** 2 + (Z[k] - zz) ** 2)
            kk = np.sqrt(mm)
            M = MU0 * np.sqrt(R[k] * rr) * ((2 / kk - kk) * ellipk(mm) - (2 / kk) * ellipe(mm))
            tot += M.sum() + ind.ring_inductance(R[k], ind.gmd_rectangle(s / n, s / n))
        return tot / R.size ** 2
    L8, L16 = filaments(8), filaments(16)
    L_inf = L16 + (L16 - L8) / 3                       # the cells' error ∝ 1/n²
    L = ind.ring_inductance(a, ind.gmd_rectangle(s, s))
    assert abs(L / L_inf - 1) < (s / a) ** 2 * math.log(a / s)
    assert abs(L16 / L_inf - 1) < 1e-3


# ---------------------------------------------------------------------------------------------- refusals

def test_refusals_carry_codes():
    with pytest.raises(ValueError) as ex:
        ind.Cylinder(-0.01, 0.02, 1.3)
    assert code_of(ex.value) == "induction.bad_input"
    with pytest.raises(ValueError) as ex:
        ind.flux_linkage(MAG, ind.Winding("circle", 0.0075, 0, 0, 1))      # a turn on the magnet's surface current
    assert code_of(ex.value) == "induction.inside_source"
    with pytest.raises(ValueError) as ex:
        ind.Sphere(0.01, Br=1.0).A_phi(0.001, 0.0)
    assert code_of(ex.value) == "induction.inside_source"
    with pytest.raises(ValueError) as ex:
        ind.Winding("hexagon", 0.01, 0, 0, 1)
    assert code_of(ex.value) == "induction.bad_input"


# ---------------------------------------------------------------------------------------------- the data read

def test_magnet_and_conductor_data():
    """The sellers' printed masses are the nominal volumes × 7.50 g/cm³ (Eclipse's «Density 7.5»), to the printed
    digits; the bands as read (core.data_alloys' quotations)."""
    from lfphys import registry
    from lfphys.core.data_alloys import AL_6060, CU_DHP, NDFEB_N42, NDFEB_N42_CYLINDERS
    for c in NDFEB_N42_CYLINDERS.values():
        assert c["mass"] == approx(math.pi * (c["d"] / 2) ** 2 * c["l"] * NDFEB_N42["density"], abs=1.5e-6)
    assert NDFEB_N42["Br_band"] == (1.29, 1.32) and NDFEB_N42["Br_eclipse"] == (1.300, 1.330)
    assert CU_DHP["sigma_band"] == (43e6, 49.3e6) and CU_DHP["sigma_typical"] == 46e6
    assert 0.85 * 58e6 == approx(49.3e6, abs=0.05e6)                       # CDA's 85 % IACS
    assert 1 / 32e-9 == approx(AL_6060["sigma_typical"], rel=1e-12)       # Hydro's 32 nΩ m
    for key, (ri, ro) in CU_DHP["tubes"].items():                         # bore = OD − 2 × wall
        od, wall = (float(x) * 1e-3 for x in key.split("x"))
        assert (ri, ro) == (approx(od / 2 - wall, abs=1e-12), approx(od / 2, abs=1e-12))
    for key in ("ndfebn42", "cu_dhp", "al_6060"):
        assert registry.about(f"core.data_alloys:{key}")["title"]


# ---------------------------------------------------------------------------------------------- S-first, errors, limits
# (processing P-IND of review R-IND, S1, S6, N4–N8)

def test_s_pole_first_table_is_the_negative_and_its_slope_the_differences():
    """A magnet with its S pole up (``sign`` −1): Ψ and the exact Ψ' are the negatives of the N-up magnet's (the
    body is symmetric under z → −z about its centre), and Ψ' equals central differences of ``flux_linkage`` with the
    axis −z (W31's «pole: S first»)."""
    z = np.linspace(-0.08, 0.08, 9)
    up = ind.axial_table(MAG, W15(), z, check_every=8)
    dn = ind.axial_table(MAG, W15(), z, sign=-1.0, check_every=8)
    assert np.allclose(dn.psi, -up.psi, rtol=0, atol=1e-12 * up.error["psi_scale"])
    assert np.allclose(dn.dpsi, -up.dpsi, rtol=0, atol=1e-12 * up.error["dpsi_scale"])
    h = 1e-6
    for zz in (-0.036, 0.02, 0.05):
        fd = (ind.flux_linkage(MAG, W15(), (0, 0, zz + h), (0, 0, -1))
              - ind.flux_linkage(MAG, W15(), (0, 0, zz - h), (0, 0, -1))) / (2 * h)
        assert ind.dlinkage_dz(MAG, W15(), zz, sign=-1.0) == approx(fd, rel=1e-6)
    assert ind.dlinkage_dz(MAG, W15(), -0.036, sign=-1.0) < 0     # S first from below: the flux (along +z) falls


def test_axial_table_reported_errors_are_measured():
    """The reported errors are measurements, not bounds: a 10 mm grid's «interpolation_psi» equals an independent
    comparison at the midpoints and falls about 16 × on halving the grid (cubic Hermite: h⁴); «quadrature_psi» of a
    deliberately coarse winding rule equals |Ψ(doubled orders) − Ψ| at the checked nodes and is not zero."""
    w = W15()
    errs = []
    for step in (0.010, 0.005):
        z = np.arange(-0.06, 0.06 + step / 2, step)
        tab = ind.axial_table(MAG, w, z, check_every=1000)
        zm = 0.5 * (z[1:] + z[:-1])
        direct = np.array([ind.flux_linkage(MAG, w, (0, 0, x)) for x in zm])
        mine = float(np.max(np.abs(tab(zm) - direct)))
        assert tab.error["interpolation_psi"] == approx(mine, rel=1e-9) and mine > 0
        errs.append(mine)
    assert 10 < errs[0] / errs[1] < 24
    coarse = ind.Winding("square", P15, T15, 0.07, 1000, n_t=2, n_z=2, n_path=2)
    z = np.array([-0.02, 0.0, 0.05])
    tab = ind.axial_table(MAG, coarse, z, check_every=1)
    q = max(abs(ind.flux_linkage(MAG, coarse, (0, 0, x), scale=2) - ind.flux_linkage(MAG, coarse, (0, 0, x)))
            for x in z)
    assert tab.error["quadrature_psi"] == approx(q, rel=1e-9) and q > 1e-6 * tab.error["psi_scale"]


def test_rotation_table_reported_errors_and_the_nyquist_term():
    """A coarse θ table (n = 6) reports the interpolation error measured at the true midpoints (> 0, equal to an
    independent check); for n ≡ 2 (mod 4) the Nyquist harmonic n/2 is odd and not zero, and the interpolant still
    passes through every node (its split between ±n/2)."""
    w = ind.Winding("square", P15, T15, 0.07, 1000, n_t=3, n_z=4)
    rt = ind.rotation_table(MAG, w, -0.0668, n=6)
    mid = rt.s + math.pi / 6
    direct = np.array([ind.flux_linkage(MAG, w, (0, 0, -0.0668), (math.sin(t), 0, math.cos(t))) for t in mid])
    mine = float(np.max(np.abs(rt(mid) - direct)))
    assert rt.error["interpolation_psi"] == approx(mine, rel=1e-9) and mine > 1e-4 * rt.error["psi_scale"]
    for n in (6, 10):
        r = ind.rotation_table(MAG, w, -0.0668, n=n)
        assert abs(np.fft.rfft(r.psi)[-1]) > 1e-6 * np.abs(np.fft.rfft(r.psi)).max()
        assert np.allclose(r(r.s), r.psi, rtol=0, atol=1e-12 * r.error["psi_scale"])


def test_thin_wall_closed_form_at_two_radii():
    """45µ₀²m²σw/(1024a⁴) is the limit of the thick-wall form 45µ₀²m²σ(r_in⁻³ − r_out⁻³)/3072 for w ≪ a, at 5 and
    9 mm (the power of a); and a sphere's quadrature in a thin wall at 9 mm."""
    for a in (0.005, 0.009):
        w = 2e-5
        thin = ind.dipole_wall_drag(1.4, a, sigma=5e7, w=w)
        assert thin == approx(ind.dipole_wall_drag(1.4, a - w / 2, a + w / 2, 5e7), rel=3 * (w / a) ** 2)
    sph = ind.Sphere(0.004, moment=1.4)
    assert ind.wall_drag(sph, 0.00895, 0.00905, 5e7) == approx(ind.dipole_wall_drag(1.4, 0.009, sigma=5e7, w=1e-4),
                                                               rel=1e-3)


def test_loop_radial_field_near_the_axis():
    """``Loop.B_r`` where its leading term replaces the elliptic bracket (k² < 10⁻⁶) against −∂A_φ/∂z of the exact
    ``loop_A``, and on both sides of the switch."""
    lp = ind.Loop(0.02, 3.0)
    for r in (2e-10, 2e-9, 2e-6):
        for z in (0.01, -0.03):
            h = 1e-6
            num = -(float(ind.loop_A(0.02, r, z + h, 3.0)) - float(ind.loop_A(0.02, r, z - h, 3.0))) / (2 * h)
            assert float(lp.B_r(r, z)) == approx(num, rel=1e-6)


def test_doubled_orders_reach_the_magnets_quadrature():
    """``scale`` doubles the sheet's panels too (S6): the magnet's A_φ is asked at the doubled order by
    ``flux_linkage``; a point closer than h/800 to the sheet is refused (N4)."""
    asked = []

    class Spy(ind.Cylinder):
        def A_phi(self, r, z, scale=1):
            asked.append(scale)
            return super().A_phi(r, z, scale)
    spy = Spy(0.0075, 0.030, 1.30)
    ind.flux_linkage(spy, W15(), (0, 0, 0.01), scale=2)
    ind.flux_linkage(spy, W15(), (0.001, 0, 0.01), (0.1, 0, 1), scale=2)
    assert asked == [2, 2]
    r = np.array([0.0076])
    assert MAG._panels(r, np.array([0.0]), MAG.a, 2) == 2 * MAG._panels(r, np.array([0.0]), MAG.a)
    with pytest.raises(ValueError) as ex:
        MAG.A_phi(0.0075 + 0.030 / 1000, 0.0)
    assert code_of(ex.value) == "induction.inside_source"
    assert np.isfinite(MAG.A_phi(0.0075 + 0.030 / 700, 0.0))


def test_closed_forms_refuse_inadmissible_walls():
    for bad in (dict(r_in=0.007, r_out=0.006), dict(r_in=0.007, r_out=None), dict(r_in=-0.007, r_out=0.008)):
        with pytest.raises(ValueError) as ex:
            ind.dipole_wall_drag(1.0, bad["r_in"], bad["r_out"], 5e7)
        assert code_of(ex.value) == "induction.bad_input"
    with pytest.raises(ValueError) as ex:
        ind.dipole_wall_drag(1.0, 0.007, sigma=5e7, w=-1e-3)
    assert code_of(ex.value) == "induction.bad_input"
    with pytest.raises(ValueError) as ex:
        ind.magnetic_reynolds(-5e7, 0.1, 1e-3)
    assert code_of(ex.value) == "induction.bad_input"


# ---------------------------------------------------------------------------------------------- the diametric magnet
# (P-IND, E1: the design's (G) generator, a diametrically magnetised Ø15 × 30 spinning about its own axis)

DIAM = ind.DiametricCylinder(0.0075, 0.030, 1.30)
ZG = 0.07 / 2 + 0.010 + 0.0075            # the design's place: the coil's face + 10 mm + the magnet's radius


def _solid_angle_square(x0, y0, d, p):
    tot = 0.0
    for sx in (1.0, -1.0):
        for sy in (1.0, -1.0):
            X, Y = sx * p - x0, sy * p - y0
            tot = tot + sx * sy * np.arctan(X * Y / (d * np.sqrt(X * X + Y * Y + d * d)))
    return tot


def _charges_flux(a, h, Br, zc, body, winding, ns=24, nphi=64):
    """The second method, written here: magnetic surface charges σ_m = M·n̂ (M along +z, the side only: the faces
    are parallel to M), the flux of H through each square turn q·Ω/4π (Ω the square's signed solid angle), µ₀ × that
    (the magnet pierces no turn's plane, so B = µ₀H there)."""
    M = Br / MU0
    e3 = np.asarray(body, float) / np.linalg.norm(body)
    e1 = np.array([0.0, 0.0, 1.0])
    e2 = np.cross(e3, e1)
    xs, ws = np.polynomial.legendre.leggauss(ns)
    ph = 2 * math.pi * (np.arange(nphi) + 0.5) / nphi
    S, PH = np.meshgrid(0.5 * h * xs, ph, indexing="ij")
    n = np.cos(PH)[..., None] * e1 + np.sin(PH)[..., None] * e2
    pos = (np.array([0.0, 0.0, zc]) + S[..., None] * e3 + a * n).reshape(-1, 3)
    q = (M * np.cos(PH) * (0.5 * h * ws)[:, None] * a * 2 * math.pi / nphi).ravel()
    tot = 0.0
    for p, _, z, wt in winding.turn_list():
        tot += wt * MU0 * np.sum(q * _solid_angle_square(pos[:, 0], pos[:, 1], z - pos[:, 2], p)) / (4 * math.pi)
    return winding.turns * tot


def test_diametric_magnet_three_methods_and_the_design_place():
    """Before 562 15 at the design's place (52.5 mm), its axis along a side of the square: the current sheet K = M × n̂
    (the side's axial currents and the faces' currents) by ∮A·dl = the surface charges σ_m = M·n̂ (solid angles) = the
    reciprocity ∫M·B_coil dV, 21.1885 mWb (review R-IND's own charge model: 21.18848); the magnetisation normal to the
    coil's axis links nothing; 0.9150 of the axial magnet's flux at the same centre (the design's equivalence 9.3 %
    high). The side's currents alone (without the faces') would give half (49.6 % less): the faces matter."""
    w = W15()
    psi = ind.flux_linkage(DIAM, w, (0, 0, ZG), (0, 0, 1), body_axis=(0, 1, 0))
    assert psi == approx(_charges_flux(0.0075, 0.030, 1.30, ZG, (0, 1, 0), w), rel=1e-8)
    assert psi == approx(ind.reciprocal_linkage(DIAM, w, (0, 0, ZG), (0, 0, 1), body_axis=(0, 1, 0), n_r=12,
                                                n_phi=48), rel=1e-9)
    assert psi == approx(0.0211885, rel=2e-5)
    assert abs(ind.flux_linkage(DIAM, w, (0, 0, ZG), (1, 0, 0), body_axis=(0, 1, 0))) < 1e-12 * psi
    assert psi / ind.flux_linkage(MAG, w, (0, 0, ZG)) == approx(0.91504, abs=2e-5)
    diag = ind.flux_linkage(DIAM, w, (0, 0, ZG), (0, 0, 1), body_axis=(1, 1, 0))
    assert diag / psi - 1 == approx(8.86e-4, abs=2e-5)           # about a diagonal: +0.09 % (review R-IND: 21.2073)
    assert diag == approx(_charges_flux(0.0075, 0.030, 1.30, ZG, (1, 1, 0), w), rel=1e-8)
    # off the axis and tilted: the sheet against the charges' second method (the magnet's centre displaced)
    w1 = ind.Winding("square", P15, T15, 0.07, 1000, n_t=4, n_z=6)
    for c, mz in (((0.004, -0.002, 0.07), (0.3, 0.0, 1.0)), ((0.0, 0.01, -0.06), (0.0, 0.0, -1.0))):
        m = np.asarray(mz, float) / np.linalg.norm(mz)
        body = np.cross(m, (0.0, 1.0, 0.0)) if abs(m[1]) < 0.9 else np.cross(m, (1.0, 0.0, 0.0))
        e = ind.flux_linkage(DIAM, w1, c, m, body_axis=body)
        r = ind.reciprocal_linkage(DIAM, w1, c, m, body_axis=body, n_r=12, n_phi=48)
        assert e == approx(r, rel=1e-8)


def test_diametric_magnet_far_field_is_its_dipole():
    """Far away the diametric magnet's flux is the point dipole's of m = M V (within 3·10⁻⁴ at 1 m, not within
    3·10⁻³ at 0.1 m: the finite size is seen); its moment equals the axial magnet's."""
    w = W15()
    assert DIAM.moment == approx(MAG.moment, rel=1e-14)
    dip = ind.Sphere(0.005, moment=DIAM.moment)
    far = ind.flux_linkage(DIAM, w, (0, 0, 1.0), (0, 0, 1), body_axis=(0, 1, 0))
    assert far == approx(ind.flux_linkage(dip, w, (0, 0, 1.0)), rel=3e-4)
    near = ind.flux_linkage(DIAM, w, (0, 0, 0.1), (0, 0, 1), body_axis=(0, 1, 0))
    assert near != approx(ind.flux_linkage(dip, w, (0, 0, 0.1)), rel=3e-3)


def test_spinning_diametric_magnet_is_an_exact_cosine():
    """The generator's magnet spinning about its own axis (a side's direction or a diagonal's): Ψ(θ) = Ψ(0) cos θ to
    10⁻¹⁰ (the mirror symmetry of the square turns: the magnetisation's normal part links nothing); the tumbling
    axial magnet at the same place is not a cosine (a different bench)."""
    w = W15()
    for about in ((0.0, 1.0, 0.0), (1.0, 1.0, 0.0)):
        rt = ind.rotation_table(DIAM, w, ZG, n=8, about=about)
        th = np.array([0.4, 1.3, 2.2, 4.0])
        assert np.allclose(rt(th), rt.psi[0] * np.cos(th), rtol=0, atol=1e-10 * rt.psi[0])
        assert np.allclose(rt(th, 1), -rt.psi[0] * np.sin(th), rtol=0, atol=1e-10 * rt.psi[0])
        assert rt.error["interpolation_psi"] < 1e-10 * rt.psi[0]
    assert ind.rotation_table(DIAM, w, ZG, n=8).psi[0] == approx(
        ind.flux_linkage(DIAM, w, (0, 0, ZG), (0, 0, 1), body_axis=(0, 1, 0)), rel=1e-14)
    tumble = ind.rotation_table(MAG, ind.Winding("square", P15, T15, 0.07, 1000, n_t=3, n_z=4), 0.0668, n=16)
    c = np.fft.rfft(tumble.psi)
    assert abs(c[3] / c[1]) > 0.02


def test_diametric_magnet_panels_converge_near_its_surface():
    """The panel rule (none longer in arc than twice the nearest point's distance) holds its accuracy close to the
    magnet: 0.3 mm off the side, 0.3 mm above a face and 0.3 mm off the rim, A at the rule's order equals A at three
    times that order to 10⁻¹⁰ of its size."""
    for p in ((0.0078, 0.001, 0.004), (0.002, -0.003, 0.0153), (0.0075 + 0.0003 / math.sqrt(2), 0.0,
                                                                   0.015 + 0.0003 / math.sqrt(2))):
        a1 = DIAM.A_local(np.array([p]))
        a3 = DIAM.A_local(np.array([p]), scale=3)
        assert np.max(np.abs(a1 - a3)) < 1e-10 * np.max(np.abs(a3))


def test_diametric_magnet_refusals():
    w = W15()
    with pytest.raises(ValueError) as ex:
        ind.flux_linkage(DIAM, w, (0, 0, ZG), (0, 0, 1))                       # no geometric axis
    assert code_of(ex.value) == "induction.bad_input"
    with pytest.raises(ValueError) as ex:
        ind.flux_linkage(DIAM, w, (0, 0, ZG), (0, 0, 1), body_axis=(0, 0.2, 1))  # not normal to M
    assert code_of(ex.value) == "induction.bad_input"
    with pytest.raises(ValueError) as ex:
        ind.flux_linkage(MAG, w, (0, 0, ZG), (0, 0, 1), body_axis=(0, 1, 0))     # an axial magnet's axis is its M
    assert code_of(ex.value) == "induction.bad_input"
    for f in (lambda: ind.dlinkage_dz(DIAM, w, 0.05), lambda: ind.wall_drag(DIAM, 0.008, 0.009, 5e7)):
        with pytest.raises(ValueError) as ex:
            f()
        assert code_of(ex.value) == "induction.bad_input"
    with pytest.raises(ValueError) as ex:
        DIAM.A_local(np.array([[0.001, 0.0, 0.0]]))                           # inside the magnet
    assert code_of(ex.value) == "induction.inside_source"


# ---------------------------------------------------------------------------------------------- the circuit element
# (P-IND, S2: the wall's drag, a moving start, the table's end, the generator)

def _element_fall(table, T_end, drag=None, s0=0.12, v0=0.0, R=9.5, n=51):
    from lfphys.theories.approx import circuits as C
    from lfphys.theories.approx.circuits_elements import Resistor
    from lfphys.theories.approx.induction_circuit import MagnetCoil
    m = MAG.mass(7500.0)
    ckt = C.Circuit()
    ckt.add(MagnetCoil("mc", "a", "0", table, L=0.036, R=R, mass=m, s0=s0, v0=v0, g=-9.81, drag=drag),
            Resistor("load", "a", "0", 1e-3))
    tr = ckt.transient(T_end, start="dc", reltol=1e-9, iabstol=1e-13, t_points=np.linspace(0, T_end, n))
    out = tr.run()
    return ckt, tr, out, m


@pytest.mark.parametrize("drag", [0.35, lambda s: 0.2 + 2.0 * s * s])
def test_circuit_element_with_a_wall_drag_against_move(tab15, drag):
    """A fall through 562 15 shorted inside a wall's drag (K constant and K(s)): the element against ``move`` with the
    same drag (10⁻⁶ in v, 10⁻⁵ in i), the circuit's ledger closes (the wall's heat counted in «dissipated»), and the
    drag slows the fall."""
    T_end = 0.25
    ckt, tr, out, m = _element_fall(tab15, T_end, drag=drag)
    ref = ind.move(m, 0.12, 0.0, T_end, table=tab15, R=9.5 + 1e-3, L=0.036, g=-9.81, drag=drag,
                   t_eval=np.linspace(0, T_end, 51))
    v = out["x"][:, ckt.node("mc.v")]
    i = out["x"][:, ckt.node("mc.i")]
    assert np.max(np.abs(v - ref["v"])) < 1e-6 * np.max(np.abs(ref["v"]))
    assert np.max(np.abs(i - ref["i"])) < 1e-5 * np.max(np.abs(ref["i"]))
    assert ref["heat_wall"][-1] > 0.1 * ref["scale"]
    assert tr.energy()["relative"] < 1e-6
    free = ind.move(m, 0.12, 0.0, T_end, table=tab15, R=9.5 + 1e-3, L=0.036, g=-9.81)
    assert ref["v"][-1] > 1.05 * free["v"][-1]                              # slower (v < 0)


def test_circuit_element_moving_start(tab15):
    """A body started at v0 ≠ 0: the element's DC start carries the motion's current i(0) = −Ψ'(s0)v0/R, and the run
    follows ``move`` started with that current."""
    s0, v0, T_end = 0.05, -0.8, 0.1
    ckt, tr, out, m = _element_fall(tab15, T_end, s0=s0, v0=v0)
    i0 = -float(tab15(s0, 1)) * v0 / (9.5 + 1e-3)
    assert out["x"][0, ckt.node("mc.i")] == approx(i0, rel=1e-6) and abs(i0) > 0.05
    ref = ind.move(m, s0, v0, T_end, table=tab15, R=9.5 + 1e-3, L=0.036, i0=i0, g=-9.81,
                   t_eval=np.linspace(0, T_end, 51))
    assert np.max(np.abs(out["x"][:, ckt.node("mc.i")] - ref["i"])) < 1e-5 * np.max(np.abs(ref["i"]))
    assert np.max(np.abs(out["x"][:, ckt.node("mc.v")] - ref["v"])) < 1e-6 * np.max(np.abs(ref["v"]))


@pytest.fixture(scope="module")
def short_tab():
    return ind.axial_table(MAG, W15(), np.linspace(-0.06, 0.06, 25), check_every=100)


@pytest.mark.parametrize("end,v0", [("lower", -0.6), ("upper", 1.5)])
def test_circuit_element_leaves_its_table(short_tab, end, v0):
    """A short table (±60 mm, Ψ' far from zero at its ends): the event «left the table» fires where s crosses the end,
    and beyond it Ψ' = 0: the current decays as e^{−Rt/L} and the body moves under gravity alone."""
    tab = short_tab
    assert abs(float(tab(-0.06, 1))) > 0.5 and abs(float(tab(0.06, 1))) > 0.5
    T_end = 0.2
    ckt, tr, out, m = _element_fall(tab, T_end, s0=0.0, v0=v0, n=401)
    ev = [e for e in out["events"] if e.get("kind") == "left the table"]
    assert ev and ev[0]["end"] == end
    t_e = ev[0]["t"]
    t = out["t"]
    s = out["x"][:, ckt.node("mc.s")]
    assert np.interp(t_e, t, s) == approx(-0.06 if end == "lower" else 0.06, abs=1e-4)
    after = t > t_e + 0.01
    i = out["x"][:, ckt.node("mc.i")]
    k = np.argmax(after)
    tau = 0.036 / (9.5 + 1e-3)
    pred = i[k] * np.exp(-(t[after] - t[k]) / tau)
    assert np.max(np.abs(i[after] - pred)) < 1e-4 * abs(i[k]) + 1e-12
    v = out["x"][:, ckt.node("mc.v")]
    assert np.allclose(v[after], v[k] - 9.81 * (t[after] - t[k]), rtol=0, atol=1e-6)


def test_generator_spinning_diametric_magnet_into_a_short():
    """The design's generator (562 15, the diametric magnet at 52.5 mm, 20 rev/s, prescribed): the element's current
    against L di/dt + Ri = −Ψ'(ωt)ω by DOP853; in the steady state its amplitude is the sinusoid's Ψ(0)ω/|R + jωL|
    (253.05 mA); the driver's mean power ⟨drive torque · ω⟩ over whole periods equals ⟨R i²⟩ (2.42 mN m)."""
    from scipy.integrate import solve_ivp
    from lfphys.theories.approx import circuits as C
    from lfphys.theories.approx.circuits_elements import Resistor
    from lfphys.theories.approx.induction_circuit import MagnetCoil
    rt = ind.rotation_table(DIAM, W15(), ZG, n=8)
    om, R, L = 2 * math.pi * 20.0, 9.5, 0.036
    T_end = 8 / 20.0
    tt = np.linspace(0, T_end, 1601)
    ckt = C.Circuit()
    el = MagnetCoil("mc", "a", "0", rt, L=L, R=R, motion=lambda t: (om * t, om))
    ckt.add(el, Resistor("short", "a", "0", 1e-9))
    tr = ckt.transient(T_end, start="dc", reltol=1e-9, iabstol=1e-13, t_points=tt)
    out = tr.run()
    i = out["x"][:, ckt.node("mc.i")]
    sol = solve_ivp(lambda t, y: [(-float(rt(om * t, 1)) * om - R * y[0]) / L], (0, T_end), [0.0],
                    method="DOP853", rtol=1e-11, atol=1e-15, t_eval=tt)
    assert np.max(np.abs(i - sol.y[0])) < 1e-5 * np.max(np.abs(sol.y[0]))
    last = tt >= 4 / 20.0
    amp = rt.psi[0] * om / math.hypot(R, om * L)
    assert np.max(np.abs(i[last])) == approx(amp, rel=1e-3)
    assert amp == approx(0.25305, rel=1e-4)
    tq = np.array([el.drive_force(np.r_[0.0, 0.0, x], t) for x, t in zip(i, tt)])
    p_drive = np.trapezoid((tq * om)[last], tt[last]) / (tt[last][-1] - tt[last][0])
    p_heat = np.trapezoid((R * i * i)[last], tt[last]) / (tt[last][-1] - tt[last][0])
    assert p_drive == approx(p_heat, rel=1e-4)
    assert p_drive / om == approx(0.5 * amp * amp * R / om, rel=2e-3)


# ---------------------------------------------------------------------------------------------- Lenz's rings
# (P-IND, S5: a ring on a pivoted bar, the magnet moved by a hand)

ARM = 0.12
RING = ind.Winding("circle", 0.0265, 0.0, 0.0, 1)


@pytest.fixture(scope="module")
def bar_tab():
    return ind.bar_ring_table(MAG, RING, ARM, np.linspace(-0.12, 0.12, 17), np.linspace(-0.1, 0.1, 81))


def test_bar_ring_flux_coaxial_and_the_arm(bar_tab):
    """At α = 0 the ring is coaxial: its flux is the axial winding's (``flux_linkage``), and turning the bar moves the
    ring along its axis by ℓα while turning it only to second order, so ∂Φ/∂α = −ℓ ∂Φ/∂y exactly there (the table's
    derivatives within its measured errors); the magnet flipped (S first) negates the flux in any pose."""
    for y in (-0.05, 0.0, 0.03):
        assert ind.bar_ring_flux(MAG, RING, ARM, 0.0, y) == approx(ind.flux_linkage(MAG, RING, (0, 0, y)), rel=1e-13)
    e = bar_tab.error
    assert e["interpolation_phi"] < 2e-4 * e["phi_scale"]
    for y in (-0.06, -0.02, 0.01, 0.05):
        da = float(bar_tab(0.0, y, d_alpha=1))
        dy = float(bar_tab(0.0, y, d_y=1))
        assert da == approx(-ARM * dy, abs=3 * (e["interpolation_dalpha"] + ARM * e["interpolation_dy"]))
        assert abs(da) > 10 * (e["interpolation_dalpha"] + ARM * e["interpolation_dy"])
    assert ind.bar_ring_flux(MAG, RING, ARM, 0.1, 0.02, pole=-1) == approx(-ind.bar_ring_flux(MAG, RING, ARM, 0.1,
                                                                                              0.02), rel=1e-12)


def test_bar_ring_table_reported_errors_are_measured(bar_tab):
    """The ring table's «interpolation_phi» is the largest difference at the checked cells' midpoints (an independent
    comparison here, > 0); a coarse ring rule (2 points per octant; the circle's rule converges spectrally, so its
    error is ~10⁻¹⁰ of Φ, still 10⁶ × the round-off) reports its quadrature error equal to |Φ(doubled orders) − Φ| at
    the checked corners, and not zero."""
    al, yy = bar_tab.alpha, bar_tab.y
    mine = max(abs(float(bar_tab(0.5 * (al[i] + al[i + 1]), 0.5 * (yy[j] + yy[j + 1])))
                   - ind.bar_ring_flux(MAG, RING, ARM, 0.5 * (al[i] + al[i + 1]), 0.5 * (yy[j] + yy[j + 1])))
               for i in range(0, al.size - 1, 4) for j in range(0, yy.size - 1, 4))
    assert bar_tab.error["interpolation_phi"] == approx(mine, rel=1e-9) and mine > 0
    coarse = ind.Winding("circle", 0.0265, 0.0, 0.0, 1, n_path=2)
    a4, y4 = np.linspace(-0.1, 0.1, 4), np.linspace(-0.03, 0.03, 4)
    tab = ind.bar_ring_table(MAG, coarse, ARM, a4, y4, check_every=1)
    q = max(abs(ind.bar_ring_flux(MAG, coarse, ARM, a, y, scale=2) - ind.bar_ring_flux(MAG, coarse, ARM, a, y))
            for a in a4[:-1] for y in y4[:-1])
    assert tab.error["quadrature_phi"] == approx(q, rel=1e-6) and q > 1e-12 * tab.error["phi_scale"]   # ≫ round-off


def test_bar_ring_small_ring_is_the_dipole_field_through_it():
    """A small ring (b = 0.5 mm) tilted on the bar in a dipole's field: Φ → πb² B·n̂ with B the dipole's closed form
    at the ring's centre (within 10 (b/d)²), and the bar's derivatives likewise (the arm, the tilt and the sign)."""
    sph = ind.Sphere(0.005, moment=2.0)
    b = 0.0005
    small = ind.Winding("circle", b, 0.0, 0.0, 1)

    def closed(a, y):
        c, n = ind.bar_ring_pose(ARM, a)
        X = c - np.array([ARM, y, 0.0])
        r = np.linalg.norm(X)
        mv = np.array([0.0, 2.0, 0.0])
        B = MU0 / (4 * math.pi) * (3 * (mv @ X) * X / r ** 2 - mv) / r ** 3
        return math.pi * b * b * float(B @ n), r
    h = 1e-5
    for a, y in ((0.05, -0.04), (0.2, 0.03), (-0.15, -0.05)):
        ref, d = closed(a, y)
        tol = 10 * (b / d) ** 2
        assert ind.bar_ring_flux(sph, small, ARM, a, y) == approx(ref, rel=tol)
        for da, dy in ((h, 0.0), (0.0, h)):
            eng = (ind.bar_ring_flux(sph, small, ARM, a + da, y + dy)
                   - ind.bar_ring_flux(sph, small, ARM, a - da, y - dy)) / (2 * h)
            cf = (closed(a + da, y + dy)[0] - closed(a - da, y - dy)[0]) / (2 * h)
            assert eng == approx(cf, rel=tol)


def test_lenz_rings_impulse_closed_form_and_the_cut_ring(bar_tab):
    """A heavy bar (I = 10³ kg m², so α stays ~10⁻⁹) and a resistive ring (L = 0): the angular momentum given by the
    approaching magnet (0.5 m/s, N first) is (ℓ/R) ∫ Φ_y² dy with Φ the coaxial flux by an independent axial table
    (2·10⁻⁴, the table's interpolation); positive: the ring is pushed away. A cut ring carries no current and the
    bar stays."""
    from scipy.integrate import quad
    R = ind.ring_resistance(0.0265, 3e-5, 33e6)
    v = 0.5
    path = lambda t: (-0.09 + v * t, v)
    res = ind.move_ring_on_bar(bar_tab, 1e3, path, 0.16, R=R)
    ax = ind.axial_table(MAG, RING, np.linspace(-0.1, 0.1, 201), check_every=1000)
    J = quad(lambda y: float(ax(y, 1)) ** 2, -0.09, -0.09 + v * 0.16, limit=200, points=[0.0])[0]
    assert 1e3 * res["omega"][-1] == approx(ARM / R * J, rel=2e-4)
    assert res["omega"][-1] > 0 and not res["left_table"]
    cut = ind.move_ring_on_bar(bar_tab, 2e-4, path, 0.16)
    assert np.all(cut["i"] == 0) and np.all(cut["omega"] == 0) and cut["work_hand"][-1] == 0


@pytest.mark.parametrize("with_L", [True, False])
def test_lenz_rings_ledger_and_the_signs(bar_tab, with_L):
    """A light bar (2·10⁻⁴ kg m²), the ring with its R and L (or L = 0: the current follows at once, the bar's own
    motional EMF −Φ_α ω included), a damped pivot: the lab-frame ledger ½Iω² + ½Li² + ∫Ri² + ∫cω² = the hand's work
    closes to 10⁻⁹ of its largest term; the approaching magnet (either pole) pushes the ring away (ω > 0), the
    withdrawn one pulls it after (ω < 0); the hand's work is positive both ways."""
    R = ind.ring_resistance(0.0265, 3e-5, 33e6)
    L = ind.ring_inductance(0.0265, ind.gmd_rectangle(0.003, 0.010)) if with_L else 0.0
    for pole in (1.0, -1.0):
        tab = bar_tab if pole > 0 else ind.bar_ring_table(MAG, RING, ARM, bar_tab.alpha, bar_tab.y, pole=-1.0,
                                                          check_every=100)
        for y0, v in ((-0.09, 0.6), (-0.015, -0.6)):
            res = ind.move_ring_on_bar(tab, 2e-4, lambda t: (y0 + v * t, v), 0.12, R=R, L=L, damping=2e-5)
            assert abs(res["residual"]).max() < 1e-9 * res["scale"]
            assert res["work_hand"][-1] > 0 and res["heat_ring"][-1] > 0.5 * res["work_hand"][-1]
            assert (res["omega"][-1] > 0) == (v > 0)
            assert np.all(np.diff(res["work_hand"]) >= -1e-18)


# --------------------------------------------------------------- B in closed form, and what must not move (AB3 E-MAG-A)

FROZEN_2026_12_26 = {                              # printed by the engine before core.em.magnetic_field was built on it
    "loop_A": 2.609405214562714e-07,
    "Cylinder.A_phi": 0.00027608659115131446,
    "Cylinder.B_r": 0.01973155196541335,
    "ring": 0.0002304647309264885,
    "Loop.B_r": 1.599854599858546e-05,
    "Sphere.B_r": 0.011384199576606167,
    "diametric A": 0.00012014102352152525,
    "flux_linkage": 0.005891864425771079,
    "dlinkage_dz": -0.7318129628739838,
    "segment x": -1.3379849247894634e-06,
    "segment z": -1.2446371393390358e-06,
    "reciprocal": 0.011375035503725947,
}


def test_the_old_outputs_have_not_moved():
    """The worlds S31 and S46 and the coils' circuits stand on these numbers (on one machine the same to the bit)."""
    c, d = MAG, ind.DiametricCylinder(0.0075, 0.03, 1.3)
    w = ind.Winding("wound", 0.0229, 0.0092, 0.07, 1000)
    seg = ind._segment_B(np.array([0.02, -0.02, 0.01]), np.array([0.02, 0.02, 0.013]), np.array([0.05, 0.01, -0.02]))
    got = {"loop_A": ind.loop_A(0.05, 0.03, 0.02, 1.7), "Cylinder.A_phi": c.A_phi(0.02, 0.03),
           "Cylinder.B_r": c.B_r(0.02, 0.03), "ring": ind.Cylinder(0.0075, 0.03, 1.3, 0.003).A_phi(0.02, 0.03),
           "Loop.B_r": ind.Loop(0.02, 2.5).B_r(0.03, 0.01), "Sphere.B_r": ind.Sphere(0.01, Br=1.2).B_r(0.03, 0.01),
           "diametric A": d.A_local([0.02, 0.01, 0.03])[2],
           "flux_linkage": ind.flux_linkage(c, w, (0.003, 0.002, 0.07), (1, 0.4, 0.7)),
           "dlinkage_dz": ind.dlinkage_dz(c, w, 0.06), "segment x": seg[0], "segment z": seg[2],
           "reciprocal": ind.reciprocal_linkage(c, ind.Winding("square", 0.0229, 0.0092, 0.07, 1000),
                                                (0.002, 0.001, 0.06), (1, 0, 1))}
    for k, v in FROZEN_2026_12_26.items():
        assert float(got[k]) == approx(v, rel=1e-12), k


def test_closed_b_agrees_with_the_radial_field_and_the_potential():
    """B_r of the new closed forms = the old ones; B_z = (1/r) ∂(rA_φ)/∂r of the old potential, inside a magnet too."""
    ring = ind.Cylinder(0.01, 0.03, 1.2, 0.004)
    r, z = np.array([0.002, 0.007, 0.013, 0.05]), np.array([0.004, 0.011, 0.0, -0.03])
    for m in (MAG, ring, ind.Loop(0.02, 300.0)):
        br, bz = m.B_rz(r, z)
        assert np.allclose(br, [float(m.B_r(a, b)) for a, b in zip(r, z)], rtol=1e-9, atol=1e-13)
        e = 1e-5
        f = lambda s: (r + s) * np.array([float(m.A_phi(a, b)) for a, b in zip(r + s, z)])      # noqa: B023, E731
        assert np.allclose(bz, (8 * (f(e) - f(-e)) - (f(2 * e) - f(-2 * e))) / (12 * e) / r, rtol=1e-6)
    s = ind.Sphere(0.01, Br=1.2)
    assert np.allclose(np.stack(s.B_rz([0.003, 0.0], [0.004, 0.02])), [[0.0, 0.0], [0.8, 2 * 1.2 / 3 / 8]])


def test_bulirschs_cel_against_carlson():
    """cel(k_c, p, a, b) = a K-like + (b − a p)… by Carlson's R_F and R_J (scipy)."""
    from scipy.special import elliprf, elliprj
    for kc, p, a, b in ((0.3, 0.7, 1.0, 2.0), (0.9, 2.5, 1.0, -0.4), (1e-3, 0.1, 0.2, 1.0), (1.7, 0.02, 1.0, 0.14)):
        want = a * elliprf(0, kc * kc, 1) + (b - p * a) / 3 * elliprj(0, kc * kc, 1, p)
        assert float(ind.cel(kc, p, a, b)) == approx(want, rel=1e-12)
