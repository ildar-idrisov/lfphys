# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX3 step E-F: thin wires of a given radius and lumped elements in the FDTD solver (``core.em.fdtd_lumped``), against
closed forms and second methods: the one-cell wire's radius from the square lattice's Green's function (Cserti 2000);
a two-wire line's Z0 = (eta0/pi) acosh(D/2a) and its TEM speed (the grid's own axial dispersion), hence its inductance
and capacitance per length; the convergence in dx; lumped resistors, sources and nonlinear elements on a matched line
against the circuit they make with it; Ampère's loop and the elements' own currents; energy conservation and
stability next to a wire (Taniguchi et al.'s instability reproduced and refused); the state; a centre-fed dipole's
resonance and resistance against Hallén's equation with the exact kernel (scipy, tests only); the design's §5.4 world
(the research bench's first 50 ns) computed the old way and with the new parts, to round-off."""

import math

import numpy as np
import pytest

from lfphys.codes import code_of
from lfphys.core.em import fdtd as F
from lfphys.core.em import fdtd_lumped as L

ETA0 = 376.730313412


def ramp(rise=0.5):
    def f(t):
        return 0.0 if t <= 0 else (1.0 if t >= rise else 0.5 - 0.5 * math.cos(math.pi * t / rise))
    return f


# --- constants ------------------------------------------------------------------------------------------------------
def test_constants():
    # Cserti (2000), eq. (33): R(r) = (R/pi)(ln r + gamma + ln 8 / 2) -> the radius exp(-gamma) / 2^(3/2)
    assert L.LATTICE_RADIUS == pytest.approx(math.exp(-0.5772156649015329) / 2 ** 1.5, rel=1e-15)
    assert L.LATTICE_RADIUS == pytest.approx(0.198506, abs=1e-6)
    assert L.wire_factor(L.LATTICE_RADIUS * 0.05, 0.05) == pytest.approx(1.0, abs=1e-14)
    assert L.wire_factor(math.exp(-math.pi / 2) * 0.05, 0.05, "railton") == pytest.approx(1.0, abs=1e-14)
    # Railton et al. (2006), eq. (11) for a square cell: mu factor ln(dx/a) / (2 atan 1)
    a = 0.001
    assert 1 / L.wire_factor(a, 0.05, "railton") == pytest.approx(math.log(0.05 / a) / (2 * math.atan(1)), rel=1e-14)


# --- the two-wire line ----------------------------------------------------------------------------------------------
def line(dx, radius, D=1.0, M=1.5, length=3.0, constant="lattice", profile=None, x1=1.5, x2=2.5):
    """A two-wire line along x driven at its left end (a vertical wire with an ideal 1 V step in its middle edge), the
    wires running into the absorbing layer on the right. Returns (sim, voltage monitor, current monitors at x1, x2)."""
    sim = F.FDTD((length, 2 * M, 2 * M + D), dx, courant=0.5, boundary="pml", pml=F.PML(cells=16))
    y0, zb, zt, xr = M, M, M + D, 0.5
    far = length + 0.9 * 16 * dx
    for z in (zb, zt):
        sim.add_wire(F.ThinWire([(xr, y0, z), (far, y0, z)], radius=radius, constant=constant))
    sim.add_wire(F.ThinWire([(xr, y0, zb), (xr, y0, zt)], radius=radius, constant=constant))
    zg = zb + round(D / 2 / dx) * dx
    sim.add_lumped(F.VoltageSource((xr, y0, zg + dx / 2), "z", profile or ramp(), 1.0, R=0.0))
    v = sim.add_voltage([(x1, y0, zb), (x1, y0, zt)])
    i1 = sim.add_current((x1 + dx / 2, y0, zt), "x")
    i2 = sim.add_current((x2 + dx / 2, y0, zt), "x")
    return sim, v, i1, i2


def plateau_z0(sim, v, i1, t0, t1):
    V, I = sim.voltage(v), sim.current(i1)
    sv, si = (V["t"] > t0) & (V["t"] < t1), (I["t"] > t0) & (I["t"] < t1)
    return abs(V["V"][sv].mean() / I["I"][si].mean())


def z0_theory(radius, D=1.0):
    return math.acosh(D / (2 * radius)) / math.pi            # in units of eta0


@pytest.mark.parametrize("radius, constant", [(None, "lattice"), (0.001, "lattice"), (0.005, "lattice"),
                                              (0.03, "lattice"), (0.001, "railton")])
def test_two_wire_z0_with_the_given_radius(radius, constant):
    """D = 10 cells. The one-cell wire (radius None) has the lattice's radius 0.198506 dx; the lattice constant gives
    a line's Z0 to 0.05 % for radii from 0.01 to 0.3 of the cell (m < 1 and m > 1); Railton et al.'s constant 0.6 %
    and more above it (measured 2026-12-06, review EX3-lines E5: lattice −0.0063 % (1 mm), −0.0072 % (5 mm), −0.027 %
    (3 cm), the one-cell wire −0.019 %; Railton +0.66 % at a = 1 mm; the −0.040…−0.048 % quoted before were stale)."""
    dx = 0.1
    sim, v, i1, _ = line(dx, radius, constant=constant, length=2.5)
    sim.advance_to(6.5)
    a = radius if radius is not None else L.lattice_wire_radius(dx)
    err = plateau_z0(sim, v, i1, 4.0, 6.4) / z0_theory(a) - 1
    if constant == "lattice":
        assert abs(err) < 5e-4, err
    else:
        assert 4e-3 < err < 1e-2, err


def test_tem_speed_and_line_constants():
    """The TEM wave along a thin-wire line travels at the grid's own axial speed (sin(w dt/2)/dt = sin(k dx/2)/dx):
    the phase delay of a pulse between current monitors 2.5 and 4 m from the source, at 10 to 30 cells per wavelength,
    to 5e-3, its amplitude kept to 5e-3; V(f)/I(f) = Z0 to 1e-2, and with them the inductance and capacitance per length
    L' = Z0/v and C' = 1/(Z0 v) against (mu/pi) acosh(D/2a) and pi eps / acosh(D/2a). The residual (+3.3e-3 in k at
    f = 0.1, measured) is the open line's radiating, non-TEM currents launched by the source (the one-cell wire shows
    +4.7e-3 in the same set-up): in the lattice the TEM mode itself has exactly the 1-D Yee relation, since the wire's
    modified eps and mu keep eps mu at every pair of radial E and circulating H nodes."""
    dx, a = 0.1, 0.001
    sim, v, i1, i2 = line(dx, a, length=5.0, profile=F.GaussianPulse(0.3, t0=2.0), x1=2.5, x2=4.0)
    sim.advance_to(16.0)
    I1, I2, V = sim.current(i1), sim.current(i2), sim.voltage(v)
    acosh = math.acosh(1.0 / (2 * a))
    for f in (0.1, 0.2, 0.3):
        omega = 2 * np.pi * f
        r = (I2["I"] * np.exp(1j * omega * I2["t"])).sum() / (I1["I"] * np.exp(1j * omega * I1["t"])).sum()
        k_yee = 2 / dx * math.asin(dx / sim.dt * math.sin(omega * sim.dt / 2))
        ph = np.angle(r)
        k_meas = (ph + 2 * np.pi * round((k_yee * 1.5 - ph) / (2 * np.pi))) / 1.5
        assert k_meas == pytest.approx(k_yee, rel=5e-3)
        assert abs(r) == pytest.approx(1.0, abs=5e-3)       # no loss on a perfectly conducting line
        # V at t_n, I at t_{n+1/2}: the half step's phase
        z = (V["V"] * np.exp(1j * omega * V["t"])).sum() / (I1["I"] * np.exp(1j * omega * I1["t"])).sum()
        z0 = abs(z)
        vel = omega / k_yee
        assert z0 / vel == pytest.approx(acosh / math.pi, rel=1e-2)          # L' / mu0
        assert 1 / (z0 * vel) == pytest.approx(math.pi / acosh, rel=1e-2)    # C' / eps0


def test_z0_converges_in_dx():
    """1 mm wires 1 m apart at 10 and 20 cells per D: within the design's 1 % at 20 cells, and closer there
    (measured −0.0063 % at 10 cells and −0.0017 % at 20; review EX3-lines E5: «−0.040 %» was stale)."""
    errs = []
    for dx in (0.1, 0.05):
        sim, v, i1, _ = line(dx, 0.001, length=2.5)
        sim.advance_to(6.5)
        errs.append(plateau_z0(sim, v, i1, 4.0, 6.4) / z0_theory(0.001) - 1)
    assert abs(errs[1]) < 1e-2
    assert abs(errs[1]) < abs(errs[0])


# --- lumped elements on a matched line --------------------------------------------------------------------------
def shunted_line(load, dx=0.1, a=0.001, Rs=None, tend=24.0, rise=5.0):
    """A line driven at its left end through R_s = Z0 by a step of slow rise (5 m/c: the 1 m rods are lumped for it),
    a vertical rod with a lumped element across the line 1 m further, the line running on into the absorbing layer.
    After the transients the node voltage is the DC circuit's V (R || Z0) / (R_s + R || Z0)."""
    Z0 = z0_theory(a)
    M, D = 1.5, 1.0
    sim = F.FDTD((4.0, 2 * M, 2 * M + D), dx, courant=0.5, boundary="pml", pml=F.PML(cells=12))
    y0, zb, zt, x0, x1 = M, M, M + D, 0.5, 1.5
    far = 4.0 + 0.9 * 12 * dx
    for z in (zb, zt):
        sim.add_wire(F.ThinWire([(x0, y0, z), (far, y0, z)], radius=a))
    for x in (x0, x1):
        sim.add_wire(F.ThinWire([(x, y0, zb), (x, y0, zt)], radius=a))
    zg = zb + 0.5 + dx / 2
    s = sim.add_lumped(F.VoltageSource((x0, y0, zg), "z", ramp(rise), 1.0, R=Z0 if Rs is None else Rs))
    el = load((x1, y0, zg))
    lid = sim.add_lumped(el)
    vm = sim.add_voltage([(3.0, y0, zt), (3.0, y0, zb)])     # phi(top) - phi(bottom)
    sim.advance_to(tend)
    return sim, s, lid, vm, Z0


def late(rec, key, t0=20.0):
    sel = rec["t"] > t0
    return rec[key][sel].mean()


@pytest.mark.parametrize("ratio", [1.0, 3.0])
def test_resistor_and_source_on_a_line(ratio):
    """The node voltage after a shunt resistor R = ratio Z0 on a line fed through R_s = Z0: V (R||Z0)/(Z0 + R||Z0)
    (1/3 and 3/7), at the resistor and 1.5 m further along the line, to 0.3 %; the resistor's own V/I = R exactly."""
    sim, s, lid, vm, Z0 = shunted_line(lambda p: F.Resistor(p, "z", ratio * z0_theory(0.001)))
    R = ratio * Z0
    par = R * Z0 / (R + Z0)
    vth = par / (Z0 + par)
    rec = sim.lumped(lid)
    assert late(rec, "v") == pytest.approx(vth, rel=3e-3)
    assert late(sim.voltage(vm), "V") == pytest.approx(vth, rel=3e-3)
    assert np.allclose(rec["v"], rec["i"] * R, rtol=0, atol=1e-14)
    src = sim.lumped(s)                    # the source: v = V - R_s (-i) ... i = (v - V)/R_s, passive convention
    assert np.allclose(src["i"][src["t"] > 6], (src["v"][src["t"] > 6] - 1.0) / Z0, atol=1e-13)


def test_nonlinear_element():
    """(a) i = v/R given as a nonlinear element computes what the Resistor computes, to round-off; (b) a cubic element
    i = g1 v + g3 v^3 as the shunt: the node voltage solves (V - v)/Z0 = v/Z0 + i(v) (to 0.3 %); after_step sees every
    step."""
    Z0 = z0_theory(0.001)
    simR, _, lR, _, _ = shunted_line(lambda p: F.Resistor(p, "z", Z0), tend=8.0)
    simN, _, lN, _, _ = shunted_line(lambda p: F.NonlinearElement(p, "z", lambda v, t: v / Z0,
                                                                  lambda v, t: 1 / Z0), tend=8.0)
    a, b = simR.lumped(lR), simN.lumped(lN)
    assert np.allclose(a["v"], b["v"], rtol=0, atol=1e-13)
    seen = []
    g1, g3 = 0.5 / Z0, 4.0 / Z0
    sim, _, lid, vm, _ = shunted_line(lambda p: F.NonlinearElement(
        p, "z", lambda v, t: g1 * v + g3 * v ** 3, None, lambda t, v, i: seen.append(t)))
    vn = late(sim.lumped(lid), "v")
    f = lambda v: (1 - v) / Z0 - v / Z0 - g1 * v - g3 * v ** 3
    lo, hi = 0.0, 1.0
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if f(mid) > 0 else (lo, mid)
    assert vn == pytest.approx(lo, rel=3e-3)
    assert len(seen) == sim.steps


def test_ampere_loop_equals_the_element_current_plus_displacement():
    """On a lumped edge, Ampère's loop (the monitor) is the element's current plus the edge's displacement current:
    I_loop = -i + dx^2 (E^{n+1} - E^n)/cb, identically (to round-off)."""
    Z0 = z0_theory(0.001)
    dx, M = 0.1, 1.5
    sim2 = F.FDTD((4.0, 3.0, 4.0), dx, courant=0.5, boundary="pml", pml=F.PML(cells=12))
    for z in (M, M + 1):
        sim2.add_wire(F.ThinWire([(0.5, M, z), (4.0 + 1.08, M, z)], radius=0.001))
    for x in (0.5, 1.5):
        sim2.add_wire(F.ThinWire([(x, M, M), (x, M, M + 1)], radius=0.001))
    zg = M + 0.5 + dx / 2
    sim2.add_lumped(F.VoltageSource((0.5, M, zg), "z", ramp(5.0), 1.0, R=Z0))
    lid2 = sim2.add_lumped(F.Resistor((1.5, M, zg), "z", Z0))
    loop = sim2.add_current((1.5, M, zg), "z")
    sim2.advance_to(6.0)
    rec, Il = sim2.lumped(lid2), sim2.current(loop)
    cb = float(sim2.coef["ez"]["cb"][L.edge_of(sim2, (1.5, M, zg), "z")[1]])
    E = -rec["v"] / dx * 2                  # E^{n} + E^{n+1}
    # E^{n+1} from the record: v = -dx (E0 + E1)/2 with E0 the previous E1
    e1 = np.zeros(len(E))
    prev = 0.0
    for n in range(len(E)):
        e1[n] = E[n] - prev
        prev = e1[n]
    e0 = np.concatenate([[0.0], e1[:-1]])
    assert np.allclose(Il["I"], -rec["i"] + dx * dx * (e1 - e0) / cb, rtol=0, atol=1e-12)
    assert rec["t"] == pytest.approx(Il["t"])


def test_resistive_wire_is_a_chain_of_edge_resistors():
    """A wire with a resistance per length R' computes what the same perfectly conducting wire with a lumped resistor
    R' dx on each of its edges computes (the same semi-implicit update), to round-off; its DC resistance R' l."""
    def build(resistive):
        s = F.FDTD((1.6, 1.0, 1.0), 0.1, courant=0.5, boundary="pml", pml=6)
        pts = [(0.3, 0.5, 0.5), (1.3, 0.5, 0.5)]
        s.add_wire(F.ThinWire(pts, radius=0.002, resistance=0.4 if resistive else None))
        if not resistive:
            for i in range(10):
                s.add_lumped(F.Resistor((0.35 + 0.1 * i, 0.5, 0.5), "x", 0.4 * 0.1))
        s.add_source(F.CurrentSource("ez", F.GaussianPulse(0.3, t0=1.5), position=(0.8, 0.5, 0.7)))
        return s
    a, b = build(True), build(False)
    a.advance(150)
    b.advance(150)
    for c in a.comps:
        assert np.allclose(a.field(c), b.field(c), rtol=0, atol=1e-11 * max(1e-30, float(np.abs(b.field(c)).max())))


# --- energy, stability, state -----------------------------------------------------------------------------------
def closed_box(stabilise=True, a_cells=0.02, courant=0.5):
    dx = 0.1
    sim = F.FDTD((1.2, 1.0, 1.0), dx, courant=courant, boundary="pec")
    sim.add_wire(F.ThinWire([(0.2, 0.5, 0.5), (0.9, 0.5, 0.5), (0.9, 0.5, 0.8)], radius=a_cells * dx,
                            stabilise=stabilise))
    return sim


def test_energy_is_conserved_next_to_a_thin_wire():
    """A closed PEC box with a bent thin wire (m = 0.41) and a random initial field: the scheme's discrete energy
    (with the wire's modified eps and mu) is conserved to round-off over 600 steps."""
    sim = closed_box()
    rng = np.random.default_rng(3)
    for c in sim.comps:
        sim.set_field(c, rng.standard_normal(sim.shape[:3]))
    e0 = sim.energy()["total"]
    sim.advance(600)
    assert sim.energy()["total"] == pytest.approx(e0, rel=1e-11)


def test_thin_wire_stability_is_checked():
    """Without Taniguchi et al.'s axial nodes a wire of 0.02 cells is unstable at S = 0.5 (their finding at 0.99 of
    the limit, here already at 0.87): refused before a step; with the check bypassed the fields do grow. With them the
    largest eigenvalue stays the vacuum box's."""
    with pytest.raises(F.Unstable) as e:
        closed_box(stabilise=False)
    assert code_of(e.value) == "fdtd.unstable_wire"
    ok = closed_box(stabilise=True)
    assert ok.checks()["wires"]["max_eigenvalue_dt2"] < 3.0
    orig = F.FDTD._check_wires
    try:
        F.FDTD._check_wires = lambda self, wi, coef: None
        bad = closed_box(stabilise=False)
    finally:
        F.FDTD._check_wires = orig
    rng = np.random.default_rng(5)
    for c in bad.comps:
        bad.set_field(c, 1e-6 * rng.standard_normal(bad.shape[:3]))
    grew = False
    with np.errstate(all="ignore"):
        try:
            bad.advance(3000)
            grew = bad.energy()["total"] > 1e6
        except F.Unstable:
            grew = True
    assert grew


def test_state_round_trip_with_wires_and_lumped_elements():
    def build():
        s = F.FDTD((2.0, 1.2, 1.4), 0.1, courant=0.5, boundary="pml", pml=6)
        s.add_wire(F.ThinWire([(0.4, 0.6, 0.4), (1.6, 0.6, 0.4), (1.6, 0.6, 1.0), (0.4, 0.6, 1.0), (0.4, 0.6, 0.4)],
                              radius=0.004))
        s.add_lumped(F.VoltageSource((0.4, 0.6, 0.75), "z", F.GaussianPulse(0.5, t0=3.0), 1.0, R=0.2))
        s.add_lumped(F.Resistor((1.6, 0.6, 0.75), "z", 0.5))
        s.add_current((1.05, 0.6, 1.0), "x")
        s.add_voltage([(1.0, 0.6, 0.4), (1.0, 0.6, 1.0)])
        return s
    a = build()
    a.advance(60)
    st = a.state_dict()
    b = F.FDTD.from_state_dict(st)
    a.advance(80)
    b.advance(80)
    for c in a.comps:
        assert np.array_equal(a.field(c), b.field(c))
    assert np.array_equal(a.lumped(2)["v"], b.lumped(2)["v"])
    assert np.array_equal(a.current(1)["I"], b.current(1)["I"])
    assert np.array_equal(a.voltage(2)["V"], b.voltage(2)["V"])
    assert len(a.describe()["wires"]) == 1 and len(a.describe()["lumped"]) == 2


def test_poynting_theorem_on_a_box_round_a_lumped_resistor():
    """(review EX3-lines W1) Poynting's theorem of the grid on a closed box round a lumped resistor in a thin wire (r14's
    bench in small: two 1 mm wires 1 m apart, a hard source in the lower one, the resistor in the upper one; the box's
    x faces cross the wire, where the field varies within a cell): box_energy(t_{n+1}) − box_energy(t_n) = −dt (the
    exact flux out + the resistor's v·i) at every step, to the rounding (measured 6e-15 of the largest dt·flux). The
    face-centred monitor broke this by up to 64 % of the inflow on r14's lamp; it is now refused there."""
    dx = 0.1
    sim = F.FDTD((4.0, 3.0, 4.0), dx, courant=0.5, boundary="pml", pml=F.PML(cells=12))
    y0, zb, zt = 1.5, 1.5, 2.5
    for z in (zb, zt):
        sim.add_wire(F.ThinWire([(-1.0, y0, z), (5.0, y0, z)], radius=0.001))
    xg = 2.0 + dx / 2
    sim.add_lumped(F.VoltageSource((xg, y0, zb), "x", ramp(0.5), 1.0, R=0.0))
    lamp = sim.add_lumped(F.Resistor((xg, y0, zt), "x", 28.8 / ETA0))
    box = ((1.7, 1.2, 2.2), (2.4, 1.8, 2.8))
    fb = sim.add_flux(box, exact=True)
    with pytest.raises(ValueError) as e:
        sim.add_flux(box)
    assert code_of(e.value) == "fdtd.flux_near_wire"
    U = [sim.box_energy(box)]
    for _ in range(300):
        sim.advance(1)
        U.append(sim.box_energy(box))
    fl, lp = sim.flux(fb), sim.lumped(lamp)
    assert np.array_equal(fl["t"], lp["t"])                     # both at t_{n+1/2}
    dtF = sim.dt * np.asarray(fl["power"])
    res = np.diff(U) + dtF + sim.dt * np.asarray(lp["p"])
    assert np.max(np.abs(res)) < 1e-12 * np.max(np.abs(dtF))
    assert np.max(lp["p"]) > 1e-3 * np.max(np.abs(fl["power"]))  # the resistor takes a visible share


@pytest.mark.parametrize("radius", [0.001, 0.03])
def test_exact_flux_through_a_line_is_v_times_i(radius):
    """(review EX3-lines W1) The power through a plane across a two-wire line: the scheme's own Poynting sum equals V·I
    (V by the path of E, I by Ampère's loop), less the TEM power outside the plane's window, which the field of two
    line charges gives in closed form (by Green's identity on the window's edge: 0.29 % for D = 1 m, the window 6 × 7
    m; 0.56 % for 3 cm wires). Measured on the plateau: within 0.20 % (1 mm) and 0.45 % (3 cm) of that (the plateau's
    V and I are measured half a cell and half a step apart), while the face-centred monitor (refused there now)
    measured 23 % and 10 % less."""
    dx, M = 0.1, 3.0
    sim, v, i1, _ = line(dx, radius, length=2.5, M=M)
    reg = ((1.5, 0.0, 0.0), (1.5, 2 * M, 2 * M + 1.0))
    fe = sim.add_flux(reg, direction=+1, exact=True)
    sim.advance_to(6.5)
    V, I, P = sim.voltage(v), sim.current(i1), sim.flux(fe)
    sv, si, sp = [(x["t"] > 4.0) & (x["t"] < 6.4) for x in (V, I, P)]
    VI = abs(V["V"][sv].mean() * I["I"][si].mean())
    # the two line charges at ±d about the line's centre, d² = (D/2)² − a² (exact for round wires); ∫ over the outside
    # of the window of |∇φ|² = ∮ φ (−∂φ/∂n) along its edge (n out of the window), against the whole q V/ε
    a, D, yc, zc = radius, 1.0, M, M + 0.5
    d = math.sqrt((D / 2) ** 2 - a * a)
    out = 0.0
    for (y0_, z0_, y1_, z1_, ny, nz) in ((0, 0, 2 * M, 0, 0, -1), (2 * M, 0, 2 * M, 2 * M + D, 1, 0),
                                         (2 * M, 2 * M + D, 0, 2 * M + D, 0, 1), (0, 2 * M + D, 0, 0, -1, 0)):
        s = np.linspace(0.0, 1.0, 200001)
        y, z = y0_ + (y1_ - y0_) * s, z0_ + (z1_ - z0_) * s
        r1, r2 = (y - yc) ** 2 + (z - zc - d) ** 2, (y - yc) ** 2 + (z - zc + d) ** 2
        phi = 0.5 * np.log(r2 / r1)
        gn = ((y - yc) / r2 - (y - yc) / r1) * ny + ((z - zc + d) / r2 - (z - zc - d) / r1) * nz
        out += -np.trapezoid(phi * gn, s) * math.hypot(y1_ - y0_, z1_ - z0_)
    window = 1.0 - out / (2 * math.acosh(D / (2 * a)) * 2 * math.pi)
    assert abs(P["power"][sp].mean() / VI / window - 1) < 1e-2


def test_refusals():
    sim = F.FDTD((1.0, 1.0, 1.0), 0.1, boundary="pml", pml=4)
    with pytest.raises(ValueError) as e:
        sim.add_wire(F.ThinWire([(0.2, 0.5, 0.5), (0.8, 0.5, 0.5)], radius=0.06))
    assert code_of(e.value) == "fdtd.wire_radius"
    with pytest.raises(ValueError):
        sim.add_wire(F.ThinWire([(0.2, 0.5, 0.5), (0.8, 0.6, 0.5)], radius=0.01))      # not along an axis
    sim.add_wire(F.ThinWire([(0.2, 0.5, 0.5), (0.8, 0.5, 0.5)], radius=0.01))
    with pytest.raises(ValueError) as e:
        sim.add_wire(F.ThinWire([(0.2, 0.6, 0.5), (0.8, 0.6, 0.5)], radius=0.002))     # one cell apart
    assert code_of(e.value) == "fdtd.wire_overlap"
    assert len(sim.wires()) == 1                                                       # all or nothing
    sim.add_lumped(F.NonlinearElement((0.5, 0.5, 0.5), "x", lambda v, t: v))
    with pytest.raises(ValueError):
        sim.state_dict()
    with pytest.raises(ValueError):
        F.FDTD((1.0, 1.0), 0.1).add_lumped(F.Resistor((0.5, 0.5, 0.0), "x", 1.0))
    with pytest.raises(ValueError):
        F.Resistor((0.5, 0.5, 0.5), "x", -1.0)


# --- the research bench of the design (§5.4), old way and new --------------------------------------------------------
def test_new_parts_reproduce_the_old_world():
    """The design's gap circuit (two one-cell PEC wires, an ideal step in the bottom one, a conducting cell as the lamp,
    Ampère loops of H probes) on a small grid, and the same with ThinWire(radius=None), VoltageSource(R=0), Resistor
    and the current monitors: the same numbers to round-off (the conducting cell sigma = 1/(R dx) and the lumped
    resistor have the same update)."""
    dx, R = 0.1, 28.8 / ETA0
    size = (4.0, 2.0, 3.0)
    y0, zb, zt, xc = 1.0, 1.0, 2.0, 2.0
    h = 0.25 * dx
    old = F.FDTD(size, dx, courant=0.5, boundary="pml", pml=F.PML(cells=8))
    lo, hi = -0.8, 4.7                  # the grid's first and last nodes along x (8 cells of CPML)
    for z in (zb, zt):
        old.add_body(F.Box((lo - h, y0 - h, z - h), (xc + h, y0 + h, z + h)), F.Medium.pec(), averaging="staircase")
        old.add_body(F.Box((xc + dx - h, y0 - h, z - h), (hi + h, y0 + h, z + h)), F.Medium.pec(),
                     averaging="staircase")
    old.add_body(F.Box((xc - h, y0 - h, zt - h), (xc + dx + h, y0 + h, zt + h)), F.Medium(sigma=1 / (R * dx)),
                 averaging="staircase")
    xg = xc + dx / 2
    old.add_source(F.CurrentSource("ex", ramp(), position=(xg, y0, zb), amplitude=-1.0 / dx, hard=True))
    d = dx / 2
    pr = [old.add_probe((xg + 1.0, y0 + d, zt), ("hz",)), old.add_probe((xg + 1.0, y0 - d, zt), ("hz",)),
          old.add_probe((xg + 1.0, y0, zt + d), ("hy",)), old.add_probe((xg + 1.0, y0, zt - d), ("hy",))]
    pl = old.add_probe((xg, y0, zt), ("ex",))
    new = F.FDTD(size, dx, courant=0.5, boundary="pml", pml=F.PML(cells=8))
    for z in (zb, zt):
        new.add_wire(F.ThinWire([(lo, y0, z), (hi, y0, z)]))
    new.add_lumped(F.VoltageSource((xg, y0, zb), "x", ramp(), 1.0, R=0.0))
    lamp = new.add_lumped(F.Resistor((xg, y0, zt), "x", R))
    cm = new.add_current((xg + 1.0, y0, zt), "x")
    old.advance_to(8.0)
    new.advance_to(8.0)
    for c in old.comps:
        assert np.allclose(old.field(c), new.field(c), rtol=0, atol=1e-13)
    a, b, c_, e = (old.probe(i) for i in pr)
    i_old = dx * (a["hz"] - b["hz"] - c_["hy"] + e["hy"])
    assert np.allclose(i_old, new.current(cm)["I"], rtol=0, atol=1e-13)
    v_old = -old.probe(pl)["ex"] * dx
    v_new = new.lumped(lamp)["v"]
    assert np.allclose(0.5 * (v_old[1:] + v_old[:-1]), v_new[1:], rtol=0, atol=1e-13)


# --- a dipole ---------------------------------------------------------------------------------------------------------
def dipole_fdtd(n, a, tend=25.0):
    dx = 1.0 / (2 * n + 1)
    M = 0.6
    sim = F.FDTD((2 * M, 2 * M, 1.0 + 2 * M), dx, courant=0.5, boundary="pml", pml=F.PML(cells=12))
    xc = round(M / dx) * dx
    z0 = round(M / dx) * dx
    sim.add_wire(F.ThinWire([(xc, xc, z0), (xc, xc, z0 + (2 * n + 1) * dx)], radius=a))
    src = sim.add_lumped(F.VoltageSource((xc, xc, z0 + n * dx + dx / 2), "z", F.GaussianPulse(0.25, t0=1.6), 1.0,
                                         R=50 / ETA0))
    sim.advance_to(tend)
    r = sim.lumped(src)
    fs = np.linspace(0.40, 0.52, 121)
    Z = np.array([(r["v"] * np.exp(2j * np.pi * f * r["t"])).sum() / ((-r["i"]) * np.exp(2j * np.pi * f * r["t"])).sum()
                  for f in fs]) * ETA0
    k = int(np.flatnonzero(np.diff(np.sign(Z.imag)))[0])
    f0 = fs[k] - Z.imag[k] * (fs[k + 1] - fs[k]) / (Z.imag[k + 1] - Z.imag[k])
    return f0, float(np.interp(f0, fs, Z.real))


def hallen_exact(f, a, b, N=40, nt=6, L_=1.0):
    """The second method: Hallén's equation of a tubular dipole of length L_ with the exact kernel
    (1/2pi) int exp(-jkR)/(4 pi R) dphi, R = sqrt(u^2 + 4 a^2 sin^2(phi/2)) (static part K(m)/(2 pi^2 sqrt(u^2+4a^2))),
    a gap of width b with the uniform field V/b, triangle basis vanishing at the ends, the symmetric half, each segment's
    equation integrated plus one point test at the end; exp(+jwt) internally, returned as exp(-iwt) (the solver's)."""
    from scipy.integrate import quad
    from scipy.special import ellipkm1
    k = 2 * np.pi * f
    h = L_ / 2
    z = np.linspace(-h, h, N + 1)
    d = z[1] - z[0]
    px, pw = np.polynomial.legendre.leggauss(24)
    phi, phw = np.pi * (px + 1.0), pw / 2
    sx, sw = np.polynomial.legendre.leggauss(20)

    def g_static(u):
        s = u * u + 4 * a * a
        return ellipkm1(u * u / s) / (2 * np.pi ** 2 * np.sqrt(s))

    def g_dyn(u):
        R = np.sqrt(np.asarray(u)[..., None] ** 2 + 4 * a * a * np.sin(phi / 2) ** 2)
        return ((np.exp(-1j * k * R) - 1.0) / (4 * np.pi * R) * phw).sum(-1)

    tx, tw = np.polynomial.legendre.leggauss(nt)
    zt = np.concatenate([(0.5 * (z[:-1] + z[1:])[:, None] + 0.5 * d * tx[None, :]).ravel(), [h]])
    wt = np.concatenate([np.tile(tw * 0.5 * d, N), [1.0]])
    A = np.zeros((len(zt), N - 1), complex)
    for i in range(1, N):
        for za, zb, rising in ((z[i - 1], z[i], True), (z[i], z[i + 1], False)):
            beta = (1 / d) if rising else (-1 / d)
            alpha = (-za / d) if rising else (zb / d)
            zz = 0.5 * (za + zb) + 0.5 * (zb - za) * sx
            lam = alpha + beta * zz
            u = zt[:, None] - zz[None, :]
            A[:, i - 1] += (g_dyn(u) * lam * sw).sum(1) * 0.5 * (zb - za)
            far = (zt < za - 2 * d) | (zt > zb + 2 * d)
            A[far, i - 1] += (g_static(u[far]) * lam * sw).sum(1) * 0.5 * (zb - za)
            for t in np.flatnonzero(~far):
                A[t, i - 1] += quad(lambda s, z0=zt[t]: (alpha + beta * s) * g_static(z0 - s), za, zb,
                                    points=[zt[t]] if za < zt[t] < zb else None, limit=200)[0]
    zabs = np.abs(zt)
    gap = np.where(zabs >= b / 2, np.cos(k * (zabs - b / 2)) - np.cos(k * (zabs + b / 2)),
                   2 - np.cos(k * (b / 2 + zabs)) - np.cos(k * (b / 2 - zabs))) / (2 * b * k)
    Mp = np.concatenate([A, (1j * np.cos(k * zt))[:, None]], axis=1)
    half = N // 2
    cols = np.zeros((N, half + 1))
    for j, i in enumerate(range(half, N)):
        cols[i - 1, j] = 1.0
        cols[N - i - 1, j] = 1.0
    cols[N - 1, half] = 1.0
    seg = np.concatenate([np.repeat(np.arange(N), nt), [N]])
    keep = seg >= half
    M = np.zeros((half + 1, half + 1), complex)
    rhs = np.zeros(half + 1, complex)
    np.add.at(M, seg[keep] - half, (Mp @ cols)[keep] * wt[keep, None])
    np.add.at(rhs, seg[keep] - half, -1j * gap[keep] * wt[keep])
    return np.conj(1.0 / np.linalg.solve(M, rhs)[0]) * ETA0


def test_dipole_against_hallen():
    """A centre-fed dipole of length 1 and radius 0.004 at 25 cells (a = 0.1 dx), its gap one edge: the resistance at
    resonance within 2 % of Hallén's equation with the exact kernel (N = 40 here: its f0 is 0.2 % above its converged
    0.4704 and R0 0.7 % above 72.66 ohm, measured to N = 120). The resonance lies lower, because a wire's free end acts
    about half a cell beyond its last node (the charge of the end node's dual cell): measured −4.2 % at 25 cells and
    −1.6 % at 51 (first order in dx); with the length taken as L + dx it agrees to 1 %."""
    n = 12
    dx = 1.0 / (2 * n + 1)
    f0, r0 = dipole_fdtd(n, 0.004)
    fs = np.array([0.46, 0.47, 0.48])
    Z = np.array([hallen_exact(f, 0.004, dx) for f in fs])
    k = int(np.flatnonzero(np.diff(np.sign(Z.imag)))[0])
    f0m = fs[k] - Z.imag[k] * (fs[k + 1] - fs[k]) / (Z.imag[k + 1] - Z.imag[k])
    r0m = float(np.interp(f0m, fs, Z.real))
    assert r0 == pytest.approx(r0m, rel=2e-2)
    assert -0.05 < f0 / f0m - 1 < -0.03
    assert f0 * (1.0 + dx) == pytest.approx(f0m, rel=1e-2)
