# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""``lfphys.theories.approx.thin_wires`` against closed forms and second methods (EX3 design §5, §8 item 5; step E-W).

- K₀ of complex argument against mpmath; the ramp's Laplace transform against quadrature.
- de Hoog's inversion and Abate & Whitt's Euler inversion against transforms with closed forms (a pole, a branch
  point, diffusion), and against each other on the circuit.
- The differential mode of the spectral solution against the line theory (``tline.Line``: y_d Z_c = 1 where the
  radiation and the gap do not act); the power balance at real frequencies: the source's power against the load's, the
  wires' and the radiated power from the far field (a formula independent of the kernel).
- The engine's FDTD (``core.em.fdtd`` with ``fdtd_lumped``: 1 mm thin wires, a hard source, a lumped lamp) on the
  same bench, run here at dx = 10 cm, and its dx = 5 cm table of step E-F: the lamp's voltage and the source's current.
- The method of moments: a dipole's input impedance against Hallén's equation with the exact kernel (step E-F's
  numbers), its radiated power against its input power; a long loop against the spectral solution of infinite wires.
- The light-second circuit (copper, 1 mm, 1 m apart, each side c/2 long): the spectral solution against the finite
  loop where the far ends cannot act (also 5 mm wires at 2L/c: causality, not the diffusion estimate, sets the
  hand-over); the finite loop's late time against the DC limit and the line theory.
- An underflowing transform (a far wire's current before a signal reaches it) inverted without NaN.
- The refusal codes.
"""

import math

import mpmath as mp
import numpy as np
import pytest

from lfphys.codes import code_of
from lfphys.core.data import COPPER_IACS
from lfphys.theories.approx import thin_wires as TW
from lfphys.theories.approx import tline as TL

RHO = COPPER_IACS["rho20"]
A, D = 1e-3, 1.0
C = TW.C0
ETA0 = TW.ETA0
HALF_LIGHT_SECOND = C * 0.5


# ------------------------------------------------------------------------------------------------ special functions
def test_k0_scaled_against_mpmath():
    zs = []
    for r in (0.01, 0.5, 1.9, 2.1, 3.0, 7.0, 15.0, 19.9, 20.1, 60.0):
        for ph in (0.0, 0.5, 1.0, 1.3, 1.5, 1.565, -1.2, -1.569):
            zs.append(r * np.exp(1j * ph))
    zs = np.array(zs)
    got = TW.k0_scaled(zs)
    for z, g in zip(zs, got):
        ref = complex(mp.besselk(0, mp.mpc(z)) * mp.exp(mp.mpc(z)))
        assert abs(g / ref - 1) < 1e-12, z


def test_ramp_laplace_against_quadrature():
    src = TW.RampStep(2.0, 3.0)
    for s in (0.3, 1.0 + 2.0j, 5.0 - 1.0j):
        f = lambda t: mp.mpf(float(src(float(t)))) * mp.exp(-mp.mpc(s) * t)
        ref = complex(mp.quad(f, [0, 3.0]) + 2.0 * mp.exp(-3.0 * mp.mpc(s)) / mp.mpc(s))
        assert abs(complex(src.laplace(s)) / ref - 1) < 1e-12
    assert complex(TW.RampStep(1.0, 0.0).laplace(2.0)) == 0.5


# ------------------------------------------------------------------------------------------------ inversion
@pytest.mark.parametrize("F, f", [
    (lambda s: 1 / (s + 1), lambda t: np.exp(-t)),
    (lambda s: 1 / np.sqrt(s), lambda t: 1 / np.sqrt(math.pi * t)),
    (lambda s: np.exp(-np.sqrt(s)) / s, lambda t: np.array([math.erfc(1 / (2 * math.sqrt(x))) for x in t])),
    (lambda s: 1 / (s * s + 1), lambda t: np.sin(t)),
])
def test_inversions_against_closed_forms(F, f):
    t = np.array([0.05, 0.2, 0.7, 1.0, 3.0])
    scale = max(1.0, float(np.max(np.abs(f(t)))))
    assert np.max(np.abs(TW.invert(F, t) - f(t))) < 2e-8 * scale
    assert np.max(np.abs(TW.euler(F, t, M=15) - f(t))) < 2e-6 * scale


def test_inversions_agree_on_the_circuit():
    """The light-second circuit's lamp current on infinite copper wires at 1 µs, 1 ms and 1 s: de Hoog (M = 20 and
    26) and Euler (M = 15) within 2e-6 (measured 4e-8 to 8e-7)."""
    b = TW.TwoWireBench(TW.ParallelWires(A, D, resistivity=RHO), TW.RampStep(1.0, 0.5 / C), 0.0, 1.8745)
    t = np.array([1e-6, 1e-3, 1.0])
    f20 = TW.invert(lambda s: b.laplace(s)[1], t)
    f26 = TW.invert(lambda s: b.laplace(s)[1], t, M=26)
    fe = TW.euler(lambda s: b.laplace(s)[1], t, M=15)
    assert np.max(np.abs(f26 / f20 - 1)) < 1e-7
    assert np.max(np.abs(fe / f20 - 1)) < 2e-6


def test_inversion_of_an_underflowing_transform():
    """[error in earlier] A transform below the smallest doubles at every abscissa, or from some k on (a far wire's
    current e^(−x√s)/s before a signal reaches it), broke de Hoog's quotient–difference table: NaN and numpy's
    RuntimeWarnings. Now 0, or the directly summed series (here erfc(x/2√t), 0 in double precision), without
    warnings; a transform whose table breaks down before it has decayed is refused."""
    import warnings
    t = np.array([0.4, 0.7, 1.0])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        for x in (1e4, 200.0):                       # all abscissae 0; zeros from some k on (e^(−480) at k = 0)
            f = TW.invert(lambda s: np.exp(-x * np.sqrt(s)) / s, t)
            assert np.all(np.isfinite(f)) and np.max(np.abs(f)) < 1e-200
        f = TW.invert(lambda s: np.array([np.exp(-200.0 * np.sqrt(s)) / s, 1 / (s + 1)]), t)   # a mixed column pair
        assert np.max(np.abs(f[:, 0])) < 1e-200 and np.max(np.abs(f[:, 1] - np.exp(-t))) < 2e-8
    p, T_, g = TW.dehoog_nodes(1.0)
    fp = 1 / (p + 1)
    fp[7] = 0.0                                      # a zero between non-zero values
    with pytest.raises(RuntimeError) as e:
        TW.dehoog(fp, t, T_, g, 20)
    assert code_of(e.value) == "thin_wires.inversion_failed"


# ------------------------------------------------------------------------------------------------ spectral solution
@pytest.mark.parametrize("rho", [None, RHO])
def test_differential_mode_is_the_line(rho):
    """y_d = 1/Z_c of the TEM line (the two half-lines in series seen at the gap) where |s| D/c ≪ 1: the radiation and
    the gap's capacitance are below 3e-6 there; ln(D/a) against acosh(D/2a) differs by (a/D)²/ln(D/a), 1.4e-7 (the
    difference found at s = 1e-3)."""
    w = TW.ParallelWires(A, D, resistivity=rho)
    line = TL.Line.two_wire(D, A, 1.0, resistivity=rho) if rho else TL.Line.two_wire(D, A, 1.0)
    for s in (1e-3, 1 + 1j, 1e3 * (1 + 3j)):
        yc, yd = w.modal_admittance(s)
        assert abs(yd * complex(line.zc(np.array([s]))[0]) - 1) < 3e-6
        assert abs(yc) < abs(yd)
    # above, the gap's capacitance: y_d − 1/Z_c = s C_gap with one C_gap (0.6 pF)
    cg = [(w.modal_admittance(s)[1] - 1 / complex(line.zc(np.array([s]))[0])) / s for s in (3e4, 3e5)]
    assert cg[0].real == pytest.approx(cg[1].real, rel=2e-2)
    assert 1e-13 < cg[0].real < 2e-12


def test_quadrature_converges():
    for rho in (None, RHO):
        w4 = TW.ParallelWires(A, D, resistivity=rho, per_decade=4)
        w8 = TW.ParallelWires(A, D, resistivity=rho, per_decade=8)
        for s in (1e-2, 3.0 + 40j, 1e6 * (0.2 + 1j), 3e8 * (0.1 + 1j)):
            for a, b in zip(w4.modal_admittance(s), w8.modal_admittance(s)):
                assert abs(a / b - 1) < 1e-9


@pytest.mark.parametrize("omega", [0.3 * C, 3.0 * C])
def test_power_balance(omega):
    """Resistive wires (resistivity 1e-5 Ω m: 3.2 Ω/m DC) so that the currents decay along x: the source's power
    equals the load's, the wires' and the radiated power (far field) to 1e-4."""
    w = TW.ParallelWires(A, D, resistivity=1e-5, gap=0.05)
    p = w.power_balance(omega, 1.0, 10.0, 50.0)
    total = p["load"] + p["wires"] + p["radiated"]
    assert p["radiated"] > 1e-3 * p["source"]
    assert total == pytest.approx(p["source"], rel=1e-4)


# ------------------------------------------------------------------------------------------------ against the FDTD
# step E-F's FDTD of the r14 bench (dx = 5 cm, 1 mm wires, lossless, ideal 1 V source with a raised-cosine rise of
# 0.5 m/c, lamp one edge): t (m/c) -> V_lamp for R = 28.8 Ω and R = 2 Z0 = 1656.8 Ω, I_src (V/η0) for 28.8 Ω
EF_DX005 = {4.0: (0.00512, 0.10410, 0.38516), 8.0: (0.00659, 0.14396, 0.36562), 15.0: (0.00763, 0.17309, 0.35168)}


def test_against_the_recorded_fdtd():
    """Step E-F's dx = 5 cm table: the lamp's voltage within 0.5 % (28.8 Ω from 4 m/c on, 2 Z0 from 8 m/c on: with
    the large load the gap's own capacitance, which the FDTD cell and the Gaussian profile give differently, matters
    for longer: 1.6 % at 4 m/c), the source's current within 0.6 %."""
    tt = np.array(sorted(EF_DX005))
    for col, R in ((0, 28.8), (1, 1656.8)):
        b = TW.TwoWireBench(TW.ParallelWires(A, D, gap=0.05), TW.RampStep(1.0, 0.5 / C), 0.0, R)
        r = b.response(tt / C)
        for k, x in enumerate(tt):
            if col == 1 and x < 8:
                continue        # R = 2 Z0 at 4 m/c: 0.1057 here, 0.1041 there (1.6 %: the gaps differ, see the docstring)
            assert r["V_load"][k] == pytest.approx(EF_DX005[x][col], rel=5e-3, abs=1.5e-5)
            if col == 0:
                assert r["I_source"][k] * ETA0 == pytest.approx(EF_DX005[x][2], rel=6e-3)


def test_currents_along_the_wires_against_the_recorded_fdtd():
    """The wires' currents 1 m from the gaps (step E-F's Ampère loops, dx = 5 cm, R = 28.8 Ω): at 8 and 15 m/c
    top −0.08611/−0.09977, bottom 0.36552/0.35174 (V/η₀); here within 0.5 % (the common and differential parts too)."""
    b = TW.TwoWireBench(TW.ParallelWires(A, D, gap=0.05), TW.RampStep(1.0, 0.5 / C), 0.0, 28.8)
    r = b.currents_at(1.0, np.array([8.0, 15.0]) / C)
    for k, (top, bot) in enumerate(((-0.08611, 0.36552), (-0.09977, 0.35174))):
        assert r["I2"][k] * ETA0 == pytest.approx(top, rel=5e-3)
        assert r["I1"][k] * ETA0 == pytest.approx(bot, rel=5e-3)
        assert r["I_common"][k] * ETA0 == pytest.approx((top + bot) / 2, rel=5e-3)


def test_against_the_fdtd_run_here():
    """The same bench in core.em.fdtd at dx = 10 cm (a 6 × 2 × 3 m box, CPML of 12 cells, 2 s of CPU): after the
    first 4 m/c the lamp's voltage within 0.5 %, the source's current within 0.7 %."""
    from lfphys.core.em import fdtd as F
    dx, margin, lx, R, rise = 0.1, 1.0, 6.0, 28.8, 0.5
    y0, zb, zt, xc = margin, margin, margin + 1.0, lx / 2
    sim = F.FDTD((lx, 2 * margin, 2 * margin + 1.0), dx, courant=0.5, boundary="pml", pml=F.PML(cells=12))
    for z in (zb, zt):
        sim.add_wire(F.ThinWire([(-12 * dx * 0.9, y0, z), (lx + 12 * dx * 0.9, y0, z)], radius=A))
    step = lambda t: 0.0 if t <= 0 else (1.0 if t >= rise else 0.5 - 0.5 * math.cos(math.pi * t / rise))
    xg = xc + dx / 2
    sim.add_lumped(F.VoltageSource((xg, y0, zb), "x", step, 1.0, R=0.0))
    lamp = sim.add_lumped(F.Resistor((xg, y0, zt), "x", R / ETA0))
    src = sim.add_current((xg, y0, zb), "x")
    sim.advance_to(8.5)
    lp, Is = sim.lumped(lamp), sim.current(src)
    tt = np.array([4.0, 6.0, 8.0])
    b = TW.TwoWireBench(TW.ParallelWires(A, D, gap=dx), TW.RampStep(1.0, rise / C), 0.0, R)
    r = b.response(tt / C)
    for k, x in enumerate(tt):
        assert lp["v"][int(np.argmin(abs(lp["t"] - x)))] == pytest.approx(r["V_load"][k], rel=5e-3)
        assert Is["I"][int(np.argmin(abs(Is["t"] - x)))] == pytest.approx(r["I_source"][k] * ETA0, rel=7e-3)


# ------------------------------------------------------------------------------------------------ method of moments
def _dipole(N, a):
    z = np.linspace(-0.5, 0.5, N + 1)
    return TW.WireMoM(np.stack([0 * z, 0 * z, z], 1), a, closed=False, mirror=N - np.arange(N + 1))


def test_dipole_against_hallen():
    """Length 1, radius 0.001, delta gap at the centre node, 100 segments (Δ/a = 10): Z at f = 0.48 c/L against
    Hallén's equation with the exact kernel and a gap of 0.01 (step E-F's code, N = 120: 73.103 + 3.378j Ω) within
    1 % (the kernels and the gaps differ); the resistance at resonance of the radius-0.004 dipole (30 segments,
    Δ/a = 8.3) within 1 % of Hallén's 72.662 Ω (gap 0.04, N = 120)."""
    w = _dipole(100, 0.001)
    I = w.solve(2j * math.pi * 0.48 * C, {50: 1.0}, {})
    z = 1 / I[50]
    assert abs(z - (73.103 + 3.378j)) < 0.01 * abs(73.103 + 3.378j)
    w = _dipole(30, 0.004)
    fs = np.linspace(0.46, 0.48, 5)
    Z = np.array([1 / w.solve(2j * math.pi * f * C, {15: 1.0}, {})[15] for f in fs])
    k = int(np.flatnonzero(np.diff(np.sign(Z.imag)))[0])
    f0 = fs[k] - Z.imag[k] * (fs[k + 1] - fs[k]) / (Z.imag[k + 1] - Z.imag[k])
    assert float(np.interp(f0, fs, Z.real)) == pytest.approx(72.662, rel=1e-2)
    assert f0 == pytest.approx(0.47037, rel=1e-2)


def test_dipole_radiates_its_input_power():
    """The MoM currents' far field (rooftops' exact Fourier transforms) carries ½ Re(V I*) to 2e-3 (lossless)."""
    N = 60
    w = _dipole(N, 0.001)
    f = 0.48
    k = 2 * math.pi * f
    I = w.solve(2j * math.pi * f * C, {N // 2: 1.0}, {})
    z = np.linspace(-0.5, 0.5, N + 1)
    cur = np.array([I.get(min(n, N - n), 0.0) if 0 < n < N else 0.0 for n in range(N + 1)])
    th = np.linspace(1e-6, math.pi - 1e-6, 4001)
    q = k * np.cos(th)
    dz = z[1] - z[0]
    tri = np.where(np.abs(q) < 1e-12, 1.0, (np.sin(q * dz / 2) / np.where(q == 0, 1, q * dz / 2)) ** 2) * dz
    Fq = (cur[None, :] * np.exp(1j * q[:, None] * z[None, :])).sum(1) * tri
    p_rad = ETA0 * k * k / (16 * math.pi) * np.trapezoid(np.sin(th) ** 3 * abs(Fq) ** 2, th)
    assert p_rad == pytest.approx(0.5 * I[N // 2].real, rel=2e-3)


def test_long_loop_against_infinite_wires():
    """A loop of copper wires 2 × 40 c/s long at s = 10⁶ s⁻¹ (its far ends e^(−40) away): the source's and the lamp's
    currents against the spectral solution within 5e-4 (the gaps differ: a delta gap between two 5 cm segments
    against the Gaussian profile)."""
    s = 1e6
    L = 40 * C / s
    fl = TW.FiniteLoop(L, D, A, resistivity=RHO, source=TW.RampStep(1.0, 0.0), r_load=28.8)
    I = fl.laplace_many([s])[0]
    b = TW.TwoWireBench(TW.ParallelWires(A, D, resistivity=RHO, gap=0.05), TW.RampStep(1.0, 0.0), 0.0, 28.8)
    ref = b.laplace(s)
    assert abs(I[0] / ref[0] - 1) < 5e-4
    assert abs(I[1] / ref[1] - 1) < 5e-4


# ------------------------------------------------------------------------------------------------ the light-second circuit
R_COLD = 1.8745     # the 12 V 5 W lamp's cold filament (step E-D, theories.models.circuit_devices)


def _light_second(**kw):
    return TW.LongCircuit(resistivity=RHO, source=TW.RampStep(1.0, 0.5 / C), r_load=R_COLD, **kw)


def test_light_second_hand_over_from_infinite_wires():
    """At 10 s the far ends (c/2 away, joined) have not yet acted at the gaps (the common mode's estimate e^(−15)):
    the spectral solution of infinite wires and the finite loop by moments give the same lamp current to 1e-4
    (measured 2e-5) and the same common current to 1e-3 (about 2 minutes of CPU)."""
    lc = _light_second()
    assert lc.common_far_end_exponent(10.0) > 14
    a = lc.bench.response([10.0])
    b = lc.loop.response([10.0])
    assert b["I_load"][0] == pytest.approx(a["I_load"][0], rel=1e-4)
    assert b["I_common"][0] == pytest.approx(a["I_common"][0], rel=1e-3)
    assert 0.55 < a["I_load"][0] / a["I_tem"][0] < 0.65          # the antenna mode: 59 % of the line theory's


def test_hand_over_is_causal_for_thick_wires():
    """[error in earlier] The far ends cannot act at the gaps before 2L/c (the kernel e^(−sR/c)/R is causal); the
    diffusion estimate e^(−L²R′C′_c/t) (6.1 at 1 s for 5 mm copper 0.5 m apart) is not a far-end effect before then.
    The default hand-over is 2L/c; at 1 s the infinite wires and the finite loop agree to 1e-4 (measured 1.2e-5, the
    loop's own error); a later hand-over is accepted only where the far ends' estimate is below e^(−25)."""
    lc = TW.LongCircuit(a=5e-3, D=0.5, resistivity=RHO, source=TW.RampStep(12.0, 0.0), r_load=28.8)
    assert lc.t_switch == 2 * lc.L / C == pytest.approx(1.0, rel=1e-15)
    assert lc.common_far_end_exponent(0.99) == math.inf and 5 < lc.common_far_end_exponent(1.0) < 7
    a = lc.bench.response([1.0])
    b = lc.loop.response([1.0])
    assert b["I_load"][0] == pytest.approx(a["I_load"][0], rel=1e-4)
    with pytest.raises(ValueError) as e:
        lc.t_switch = 1.5
    assert code_of(e.value) == "thin_wires.bad_geometry"
    thin = _light_second(t_switch=5.0)                                   # 1 mm: e^(−30) at 5 s
    assert thin.common_far_end_exponent(5.0) > 25
    with pytest.raises(ValueError):
        _light_second(t_switch=7.0)                                      # e^(−21)
    with pytest.raises(ValueError):
        TW.LongCircuit(resistivity=None, source=TW.RampStep(1.0), t_switch=1.01)   # perfect wires: the echo returns


def test_the_assembly_in_chunks_is_the_whole_to_the_bit():
    """(CI 2026-12-08: r14's «Gap and wire» point of 0.5 mm wires peaked at 10 GiB, the whole dynamic kernel of
    2 × 2 × N/2 × N complex at once) ``matrix_parts`` assembles ``ROW_CHUNK`` rows at a time, each element by the same
    operations in the same order: the matrices, and the solution of ``solve`` (whose loop–charge split now works in
    place), are the same to the bit for any chunk, here the whole and 7 rows (splitting rows and segments anywhere);
    the finite loop keeps one mesh."""
    loop = TW.FiniteLoop(HALF_LIGHT_SECOND, 1.0, 1e-3, resistivity=RHO, source=TW.RampStep(1.0, 0.5 / C),
                         r_load=R_COLD)
    s = 1e-3 + 2e-3j
    w, ib, it = loop.mesh(loop.cap_for(abs(s), abs(s)))
    zi = complex(loop.z_int(np.array([s]))[0])
    old = TW.WireMoM.ROW_CHUNK
    try:
        out = []
        for chunk in (len(w.rows), 7):
            TW.WireMoM.ROW_CHUNK = chunk
            za, zq = w.matrix_parts(s, zi)
            rid = {int(n): c for c, n in enumerate(w.rows)}
            za[rid[it], rid[it]] += R_COLD
            rhs = np.zeros(len(w.rows), complex)
            rhs[rid[ib]] = 1.0
            ref = w._solve_loop_charge(za, zq, rhs)                      # a copy: za and zq kept
            out.append((za.copy(), zq.copy(), ref, w.solve(s, {ib: 1.0}, {ib: 0.0, it: R_COLD}, zi)))
            assert np.array_equal(w._solve_loop_charge(za, zq, rhs, overwrite=True), ref)
        (a1, q1, r1, s1), (a2, q2, r2, s2) = out
        assert np.array_equal(a1, a2) and np.array_equal(q1, q2) and np.array_equal(r1, r2)
        assert all(s1[k] == s2[k] for k in s1)
    finally:
        TW.WireMoM.ROW_CHUNK = old
    loop.mesh(loop.cap_for(10 * abs(s), 10 * abs(s)))
    assert len(loop._cache) == 1


def test_the_loop_has_no_low_frequency_breakdown():
    """[error in earlier] (review EX3-lines E3) The method of moments' Z = s µ₀ A + P/(s ε₀) + Z_int G was solved whole:
    a constant loop current lies in the null space of P/(s ε₀), whose rounding (cond Z ≈ 1/s²) swamped the loop's
    own terms below |s| ~ 10⁻⁴ s⁻¹ (the lamp's current 0.62 off at s = 10⁻⁹, the sign of the difference from the line
    theory alternating from 10⁻⁶ down). Solved by the loop and the charges apart (``WireMoM._solve_loop_charge``), the
    finite light-second loop's lamp current approaches the line theory's (two shorted lossy lines) with a difference
    proportional to s (the common mode's charging: −1.62·10⁻⁴ at s = 10⁻⁶, −1.65·10⁻⁷ at 10⁻⁹), and at s = 10⁻¹² the
    DC loop V/(R + R′ × the path, the far ends' 2 × 1 m included) to 1e-9; a random 10⁻¹⁵ change of the matrices'
    entries moves the result by 2·10⁻⁹ at 10⁻⁶ and 3·10⁻¹⁵ at 10⁻¹² (it was 5·10⁻³ and 1)."""
    lc = _light_second()
    loop, src = lc.loop, lc.loop.source
    rng = np.random.default_rng(5)
    d = {}
    for s in (1e-6, 1e-9, 1e-12):
        w, ib, it = loop.mesh(loop.cap_for(s, s))
        zi = complex(loop.z_int(np.array([s]))[0])
        rid = {int(n): c for c, n in enumerate(w.rows)}
        za, zq = w.matrix_parts(s, zi)
        za[rid[it], rid[it]] += R_COLD
        rhs = np.zeros(len(w.rows), complex)
        rhs[rid[ib]] = complex(src.laplace(s))
        i_lamp = w._solve_loop_charge(za, zq, rhs)[rid[it]]
        assert i_lamp == pytest.approx(w.solve(s, {ib: rhs[rid[ib]]}, {ib: 0.0, it: R_COLD}, zi)[it], rel=1e-14)
        d[s] = (i_lamp / loop.tem_laplace(s) - 1).real
        pert = [w._solve_loop_charge(*(z * (1 + 1e-15 * rng.standard_normal(z.shape)) for z in (za, zq)), rhs)[rid[it]]
                for _ in range(2)]
        assert max(abs(p / i_lamp - 1) for p in pert) < 1e-5 * s ** 0.5 + 1e-12
        if s == 1e-12:
            path = 4 * HALF_LIGHT_SECOND + 2 * 1.0
            dc = 1.0 / (R_COLD + RHO / (math.pi * A * A) * path)
            assert (s * i_lamp).real == pytest.approx(dc, rel=1e-9)
    assert -2e-4 < d[1e-6] < -1.4e-4
    assert d[1e-9] / d[1e-6] == pytest.approx(1e-3, rel=0.05)


def test_light_second_late_time_is_the_line_and_the_dc_limit():
    """At 1000 s and 10⁴ s the common mode has gone (the far ends have charged the wires' dipole): the finite loop's lamp current
    equals the line theory's (``tline``: two shorted lossy lines) and the DC limit V/(R + 4R′L) to the rounding floor
    of the inversion there, 3e-4 (review EX3-lines E4: the Laplace samples at |s| ~ 10⁻³ carry 10⁻⁷–10⁻⁶ of rounding,
    which de Hoog's e^(γt) multiplies by up to 316 at a window's last time; measured 1e-5–6e-5 across meshes and up to
    1.8e-4 with the matrices' entries changed by a random 10⁻¹⁵, about ten times the rounding); at 100 s the antenna
    mode still takes a quarter (lamp/line 0.761). At 10⁶ s, where the old solve was 5e-3 off (E3), the DC limit to
    1e-5 (measured 9e-8; 7e-7 with the 10⁻¹⁵ change)."""
    lc = _light_second()
    t = np.array([100.0, 1000.0, 1e4, 1e6])
    r = lc.loop.response(t)
    tem = TW.invert(lc.loop.tem_laplace, t)
    dc = 1.0 / (R_COLD + 4 * RHO / (math.pi * A * A) * HALF_LIGHT_SECOND)
    assert r["I_load"][1] == pytest.approx(tem[1], rel=3e-4)
    assert r["I_load"][1] == pytest.approx(dc, rel=3e-4)
    assert abs(r["I_common"][1]) < 3e-4 * r["I_load"][1]
    assert r["I_load"][0] / tem[0] == pytest.approx(0.7607, abs=2e-3)
    # no marching, no late-time growth
    assert r["I_load"][2] == pytest.approx(dc, rel=3e-4)
    assert r["I_load"][3] == pytest.approx(dc, rel=1e-5)


# ------------------------------------------------------------------------------------------------ refusals
def test_refusals():
    with pytest.raises(ValueError) as e:
        TW.ParallelWires(1.0, 1.0)
    assert code_of(e.value) == "thin_wires.bad_geometry"
    with pytest.raises(ValueError) as e:
        _dipole(200, 0.001)
    assert code_of(e.value) == "thin_wires.segment_short"
    with pytest.raises(ValueError) as e:
        TW.invert(lambda s: 1 / s, [0.0, 1.0])
    assert code_of(e.value) == "thin_wires.bad_time"
    with pytest.raises(ValueError) as e:
        TW.RampStep(1.0, -1.0)
    assert code_of(e.value) == "thin_wires.bad_geometry"
