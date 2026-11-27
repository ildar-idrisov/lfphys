# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""lfphys.core.gravity.kerr_orbit_stream (EX2b design §4.4, E34K) against closed forms and independent routes.

* a = 0: the same launch in ``orbit_stream.OrbitStream`` (Binet's equation in the swept angle: another variable,
  another equation): periapsis times and angles, turn times, the stop.
* Bound orbits: the periapsis advance per radial period and the radial period against ``KerrOrbit.frequencies``
  (Fujita & Hikida's closed form and the phase averages); r(lambda) against the Jacobi-function closed form and t, phi
  against its quadratures.
* Circular orbits: turn times against 2 pi/|Omega|, Omega = +-1/(r^{3/2} +- a); the clock rate against
  ``kerr_newman.circular_orbit``.
* Plunges and escapes: lambda, t and phi at the stop or at r_far against the Hamiltonian route
  (``kerr_geodesics.integrate``, Mino time, DOP853 at a tighter tolerance); the proper time at the stop against the
  quadrature tau = integral r^2 dr/sqrt(R(r)) (no differential equation) to 1e-8.
* Turns are counted once each when chunks end within a rounding of a turn (the frame clock of the screens, starts
  perturbed by ulps: the failure of EX2's OrbitStream on CI's AVX-512 runner).
"""

import math

import mpmath as mp
import numpy as np
import pytest
from scipy import integrate

from lfphys.core.gravity import kerr, kerr_geodesics as KG, kerr_newman as KN, kerr_orbits as KO
from lfphys.core.gravity import orbit_stream as OS
from lfphys.core.gravity.kerr_orbit_stream import KerrOrbitStream


def _launch(chi, r0, k, pro=True, angle_deg=0.0):
    v = k * KO.circular_ring_speed(chi, r0, pro)
    a = math.radians(angle_deg)
    return v * math.sin(a) * (1 if pro else -1), v * math.cos(a)


def _events(st, kind, n, chunk=None):
    out, t = [], 0.0
    while len(out) < n and not st.done:
        if chunk is None:
            ch = st.advance(1e300)
        else:
            t += chunk
            ch = st.advance(t)
        out += [e for e in ch["events"] if e["kind"] == kind]
    return out[:n]


def _run(st):
    evs = []
    while not st.done:
        evs += st.advance(1e300)["events"]
    return evs


@pytest.mark.parametrize("r0,k,angle", [(10.0, 1.1, 0.0), (20.0, 0.9, 20.0), (7.0, 1.08, -10.0), (50.0, 1.3, 35.0)])
def test_zero_spin_matches_the_schwarzschild_stream(r0, k, angle):
    """a = 0, the same static-frame launch: six periapsides and four turns of the Kerr stream (Mino time) and of
    OrbitStream (Binet's equation in the swept angle) agree to 1e-9 relative in t and in the swept angle."""
    vr, vp = _launch(0.0, r0, k, True, angle)
    ks, os_ = KerrOrbitStream(0.0, r0, vr, vp), OS.OrbitStream(r0, vr, vp)
    assert ks.info["kind"] == os_.info["kind"] == "bound"
    assert ks.info["r_peri"] == pytest.approx(os_.info["r_peri"], rel=1e-12)
    assert ks.info["r_apo"] == pytest.approx(os_.info["r_apo"], rel=1e-12)
    kp, op = _events(ks, "peri", 6), _events(os_, "peri", 6)
    for a_, b_ in zip(kp, op):
        assert a_["t"] == pytest.approx(b_["t"], rel=1e-9, abs=1e-9) and a_["psi"] == pytest.approx(b_["psi"], rel=1e-9,
                                                                                                    abs=1e-12)
        assert a_["r"] == pytest.approx(b_["r"], rel=1e-10) and a_["tau"] == pytest.approx(b_["tau"], rel=1e-9,
                                                                                           abs=1e-9)
        assert (a_["v_r"], a_["v_phi"]) == pytest.approx((b_["v_r"], b_["v_phi"]), abs=1e-10)
    ks2, os2 = KerrOrbitStream(0.0, r0, vr, vp), OS.OrbitStream(r0, vr, vp)
    kl, ol = _events(ks2, "lap", 4), _events(os2, "lap", 4)
    assert [e["n"] for e in kl] == [e["n"] for e in ol] == [1, 2, 3, 4]
    for a_, b_ in zip(kl, ol):
        assert a_["t"] == pytest.approx(b_["t"], rel=1e-9) and a_["r"] == pytest.approx(b_["r"], rel=1e-9)


@pytest.mark.parametrize("r0,vr,vp", [(7.0, -0.2, 0.3), (12.0, 0.1, 0.2), (30.0, -0.05, 0.0)])
def test_zero_spin_plunge_matches_the_schwarzschild_stream(r0, vr, vp):
    """A plunge at a = 0 stopped at OrbitStream's radius 2/(1 - 1e-6): t, tau and phi at the stop to 1e-9."""
    r_stop = 2.0 / (1.0 - OS.HORIZON_GAP)
    ks, os_ = KerrOrbitStream(0.0, r0, vr, vp, r_stop=r_stop), OS.OrbitStream(r0, vr, vp)
    ke, oe = _run(ks)[-1], _run(os_)[-1]
    assert ks.done == "stop" and os_.done == "horizon" and ke["kind"] == "stop"
    for key in ("t", "tau", "phi", "r"):
        assert ke[key] == pytest.approx(oe[key], rel=1e-9, abs=1e-12), key


@pytest.mark.parametrize("chi", [0.5, 0.9, 0.99])
@pytest.mark.parametrize("pro", [True, False])
@pytest.mark.parametrize("angle", [0.0, 20.0])
def test_bound_orbit_advance_and_period_against_the_frequencies(chi, pro, angle):
    """Five radial periods: the advance per radial period (the swept angle between periapsides less 2 pi) and the
    radial period against KerrOrbit's closed form and its phase averages to 1e-9."""
    r0 = 8.0 if pro else 16.0
    st = KerrOrbitStream(chi, r0, *_launch(chi, r0, 1.1, pro, angle))
    assert st.info["kind"] == "bound"
    P = _events(st, "peri", 6)
    adv = (P[-1]["psi"] - P[0]["psi"]) / 5 - 2 * math.pi
    per = (P[-1]["t"] - P[0]["t"]) / 5
    L = st.launch
    f = L["orbit"].frequencies("average")
    for ref_adv, ref_per in ((L["advance"], L["period_r"]),
                             (2 * math.pi * (abs(f["Upsilon_phi"]) / f["Upsilon_r"] - 1),
                              2 * math.pi * f["Gamma"] / f["Upsilon_r"])):
        assert adv == pytest.approx(ref_adv, rel=1e-9) and per == pytest.approx(ref_per, rel=1e-9)
    assert all(abs(e["r"] - L["r_peri"]) <= 1e-10 * L["r_peri"] for e in P)
    assert st.drift_max < 1e-10


@pytest.mark.parametrize("chi,pro,r0", [(0.9, True, 4.0), (0.9, False, 12.0), (0.5, True, 8.0), (0.99, False, 15.0)])
def test_positions_against_the_closed_form(chi, pro, r0):
    """A launch at the periapsis (v_r = 0, 1.15 of the circular speed): r(lambda) of the stream against KerrOrbit's
    Jacobi-function solution (q_r0 = 0: the periapsis at lambda = 0), t(lambda) and phi(lambda) against its
    Gauss-Legendre quadratures, on the stream's samples over two radial periods: 1e-10 relative."""
    st = KerrOrbitStream(chi, r0, 0.0, 1.15 * KO.circular_ring_speed(chi, r0, pro))
    o = st.launch["orbit"]
    assert st.info["r_peri"] == r0 and o.r2 == pytest.approx(r0, rel=1e-15)
    lam_end = 2 * 2 * math.pi / o.ups_r
    lams, rs, ts, phs = [], [], [], []
    while not st.done and st.lam < lam_end:
        out = st.advance(st.t + 50.0)
        lams += list(out["lam"])
        rs += list(out["r"])
        ts += list(out["t"])
        phs += list(out["phi"])
    idx = np.linspace(0, len(lams) - 1, 25).astype(int)
    lam = np.array(lams)[idx]
    t_ref, r_ref, _, ph_ref = KO.KerrOrbit.from_state(o.state()).trajectory(lam)
    assert np.all(np.abs(np.array(rs)[idx] - r_ref) <= 1e-10 * r_ref)
    assert np.all(np.abs(np.array(ts)[idx] - t_ref) <= 1e-10 * np.maximum(np.abs(t_ref), 1.0))
    assert np.all(np.abs(np.array(phs)[idx] - ph_ref) <= 1e-10 * np.maximum(np.abs(ph_ref), 1.0))


@pytest.mark.parametrize("chi", [0.0, 0.5, 0.9, 0.99])
@pytest.mark.parametrize("pro", [True, False])
def test_circular_orbit_turns_and_clock(chi, pro):
    """A circular launch: no apsides, turns at n 2 pi/|Omega| (Omega = +-1/(r^{3/2} +- a)) to 1e-11, r constant to
    1e-12 over ten turns (stable circles), the clock rate dtau/dt that of kerr_newman.circular_orbit to 1e-13."""
    r0 = kerr.isco(chi, pro) * 1.5
    st = KerrOrbitStream(chi, r0, 0.0, KO.circular_ring_speed(chi, r0, pro))
    assert st.info["kind"] == "circular"
    T = 2 * math.pi / abs(KO.circular_omega(chi, r0, pro))
    evs, rs = [], []
    while st.n_lap < 10:
        out = st.advance(st.t + T / 3)
        evs += out["events"]
        rs += list(out["r"])
    laps = [e for e in evs if e["kind"] == "lap"]
    assert all(e["kind"] == "lap" for e in evs) and [e["n"] for e in laps] == list(range(1, 11))
    for e in laps:
        assert e["t"] == pytest.approx(e["n"] * T, rel=1e-11)
        assert e["psi"] == pytest.approx(2 * math.pi * e["n"], abs=1e-11)
    assert max(abs(r - r0) for r in rs) <= 1e-12 * r0
    rate = float(KN.circular_orbit(r0, chi, 0.0, pro)["dtau_dt"])
    assert float(st.clock_rate(r0)) == pytest.approx(rate, rel=1e-13)
    assert laps[-1]["tau"] == pytest.approx(rate * laps[-1]["t"], rel=1e-11)


@pytest.mark.parametrize("chi,pro", [(0.9, True), (0.9, False), (0.0, True), (0.99, True)])
def test_every_turn_is_counted_once_when_chunks_end_within_a_rounding_of_it(chi, pro):
    """The screens' frame clock (a frame every T/32, each chunk computed T/8 ahead) on a circle ends chunks within a
    rounding of a turn; the starts perturbed by ulps (EX2 W34: on CI's AVX-512 runner OrbitStream lost a turn in 7 of
    150 such starts). Every turn comes once, in order, at its angle and its time."""
    for r_base in (kerr.isco(chi, pro) * 1.3, 20.0, 60.0):
        for j in range(10):
            r = r_base * (1 + j * 2.2e-16)
            T = 2 * math.pi / abs(KO.circular_omega(chi, r, pro))
            s = KerrOrbitStream(chi, r, 0.0, KO.circular_ring_speed(chi, r, pro))
            step = T / 32.0
            laps = [e for e in s.advance(T / 8)["events"] if e["kind"] == "lap"]
            for k in range(1, 4 * 32 + 3):
                t = k * step
                while s.t < t and not s.done:
                    laps += [e for e in s.advance(max(t, s.t) + T / 8)["events"] if e["kind"] == "lap"]
            assert [e["n"] for e in laps] == list(range(1, len(laps) + 1)) and len(laps) >= 4, \
                (r_base, j, [e["n"] for e in laps])
            for e in laps:
                assert e["psi"] == pytest.approx(2 * math.pi * e["n"], abs=1e-9)
                assert e["t"] == pytest.approx(e["n"] * T, rel=1e-10)


def test_chunking_is_seamless():
    """The same orbit in one piece per two turns and in chunks of 7.3 M of coordinate time: the same apsides and turns
    to 1e-11 (the state is carried exactly; only the step sequence differs)."""
    lau = _launch(0.9, 12.0, 1.2, False, 15.0)
    a, b = KerrOrbitStream(0.9, 12.0, *lau), KerrOrbitStream(0.9, 12.0, *lau)
    ea, eb = [], []
    while a.t < 4000:
        ea += a.advance(1e300)["events"]
    while b.t < a.t:
        eb += b.advance(b.t + 7.3)["events"]
    eb = [e for e in eb if e["t"] <= a.t]
    assert [e["kind"] for e in ea] == [e["kind"] for e in eb]
    for x, y in zip(ea, eb):
        assert x["t"] == pytest.approx(y["t"], rel=1e-11) and x["psi"] == pytest.approx(y["psi"], rel=1e-11)
        assert x.get("n") == y.get("n")


def _tau_quadrature(chi, E, L, r_a, r_b):
    """Proper time and Mino time of a monotonic radial leg r_a < r_b (either may be a turning point): integral of
    (r^2, 1) dr/sqrt(R(r)) with R = kerr.radial_potential, r = r_a + h (1 - cos theta), Gauss-Kronrod, 1e-12."""
    h = 0.5 * (r_b - r_a)

    def f(th, w):
        r = r_a + h * (1.0 - math.cos(th))
        R = kerr.radial_potential(r, E, L, chi)
        return (r * r if w else 1.0) * h * math.sin(th) / math.sqrt(R) if R > 0 else 0.0
    out = []
    for w in (True, False):
        tot = 0.0
        for lo, hi in ((0.0, 0.5 * math.pi), (0.5 * math.pi, math.pi)):
            tot += integrate.quad(f, lo, hi, args=(w,), epsabs=0.0, epsrel=1e-12, limit=400)[0]
        out.append(tot)
    return out


@pytest.mark.parametrize("case", [(0.9, 7.0, -0.1, -0.33), (0.9, 4.0, -0.2, 0.45), (0.99, 1.3, -0.2, 0.3),
                                  (0.5, 10.0, 0.0, 0.15), (0.9, 9.0, 0.2, -0.25)])
def test_plunge_against_the_hamiltonian_route_and_the_quadrature(case):
    """Plunges (inward, from rest in phi, inside the ergosphere, retrograde starting outward): lambda, t, phi at the
    stop r_+ (1 + 1e-6) against kerr_geodesics.integrate (1e-9; its own error estimated by a second run), the proper
    time at the stop against the quadrature to 1e-8."""
    chi, r0, vr, vp = case
    st = KerrOrbitStream(chi, r0, vr, vp)
    assert st.info["kind"] == "plunge"
    end = _run(st)[-1]
    assert st.done == "horizon" and end["kind"] == "horizon"
    assert end["r"] == pytest.approx(st.r_stop, rel=1e-13)
    E, L = st.E, st.L
    dl = KO.delta(chi, r0)

    def stop(s, y):
        return y[1] - st.r_stop
    stop.terminal, stop.direction = True, -1.0
    sols = [KG.integrate(chi, [0.0, r0, math.pi / 2, 0.0], [-E, st.launch["rdot"] / dl, 0.0, L], 10 * end["lam"],
                         rtol=rt, atol=rt * 1e-3, events=[stop]) for rt in (1e-12, 3e-14)]
    lam_k, y_k = sols[1].t_events[0][0], sols[1].y_events[0][0]
    err = [abs(sols[0].t_events[0][0] - lam_k), abs(sols[0].y_events[0][0][0] - y_k[0]),
           abs(sols[0].y_events[0][0][3] - y_k[3])]
    assert end["lam"] == pytest.approx(lam_k, rel=1e-9, abs=err[0])
    assert end["t"] == pytest.approx(y_k[0], rel=1e-9, abs=err[1])
    assert end["phi"] == pytest.approx(y_k[3], rel=1e-9, abs=1e-9 + err[2])
    # proper and Mino time by quadrature over the monotonic legs
    legs = [(st.r_stop, r0)] if vr <= 0 else [(r0, st.info["r_apo"]), (st.r_stop, st.info["r_apo"])]
    tau = sum(_tau_quadrature(chi, E, L, *lg)[0] for lg in legs)
    lam = sum(_tau_quadrature(chi, E, L, *lg)[1] for lg in legs)
    assert end["tau"] == pytest.approx(tau, rel=1e-8) and end["lam"] == pytest.approx(lam, rel=1e-8)
    assert st.drift_max < 1e-10


@pytest.mark.parametrize("case", [(0.9, 10.0, 0.3, 0.5), (0.9, 15.0, -0.2, -0.7), (0.5, 20.0, -0.2, 0.6)])
def test_escape_against_the_hamiltonian_route_and_the_quadrature(case):
    """Escapes (outward, retrograde, inward past a periapsis): lambda, t, phi at r_far = 1000 r0 against
    kerr_geodesics.integrate (1e-9), tau against the quadrature (1e-8)."""
    chi, r0, vr, vp = case
    st = KerrOrbitStream(chi, r0, vr, vp)
    assert st.info["kind"] == "escape"
    end = _run(st)[-1]
    assert st.done == "escape" and end["r"] == pytest.approx(1e3 * r0, rel=1e-12)
    E, L = st.E, st.L

    def far(s, y):
        return y[1] - st.r_far
    far.terminal, far.direction = True, 1.0
    sol = KG.integrate(chi, [0.0, r0, math.pi / 2, 0.0], [-E, st.launch["rdot"] / KO.delta(chi, r0), 0.0, L],
                       10 * end["lam"], rtol=3e-14, atol=3e-17, events=[far])
    assert end["lam"] == pytest.approx(sol.t_events[0][0], rel=1e-9)
    assert end["t"] == pytest.approx(sol.y_events[0][0][0], rel=1e-9)
    assert end["phi"] == pytest.approx(sol.y_events[0][0][3], rel=1e-9, abs=1e-12)
    legs = [(r0, st.r_far)] if vr >= 0 else [(st.info["r_peri"], r0), (st.info["r_peri"], st.r_far)]
    assert end["tau"] == pytest.approx(sum(_tau_quadrature(chi, E, L, *lg)[0] for lg in legs), rel=1e-8)


def test_a_retrograde_body_is_dragged_round():
    """A retrograde plunge: dphi/dlambda = r [(r - 2) L + 2 a E]/Delta vanishes at r = 2 + 2 a E/|L| (the event
    "reverse", where dphi/dt = 0); inside it the body moves with the spin, its swept angle decreases, and no turn is
    counted on the way back."""
    chi = 0.9
    st = KerrOrbitStream(chi, 7.0, -0.1, -0.33)
    evs = _run(st)
    rev = [e for e in evs if e["kind"] == "reverse"]
    assert len(rev) == 1
    r_rev = 2 + 2 * chi * st.E / abs(st.L)
    assert rev[0]["r"] == pytest.approx(r_rev, rel=1e-12)
    dt, dphi, _ = KO.equatorial_rates(chi, st.E, st.L, rev[0]["r"])
    assert abs(dphi / dt) <= 1e-10 * abs(KO.equatorial_rates(chi, st.E, st.L, 7.0)[1] / KO.equatorial_rates(
        chi, st.E, st.L, 7.0)[0])
    assert evs[-1]["psi"] < rev[0]["psi"] and evs[-1]["kind"] == "horizon"
    laps = [e for e in evs if e["kind"] == "lap"]
    assert [e["n"] for e in laps] == list(range(1, len(laps) + 1))
    assert all(e["lam"] < rev[0]["lam"] for e in laps)
    # at the horizon the body co-rotates: dphi/dt -> the horizon's angular velocity a/(2 r_+)
    rp = KO._horizons(chi)[0]
    dt, dphi, _ = KO.equatorial_rates(chi, st.E, st.L, st.r_stop)
    assert dphi / dt == pytest.approx(chi / (2 * rp), rel=1e-5)


def test_start_at_a_turning_point_and_zero_length_chunks():
    """A launch at the periapsis reports it at lambda = 0 (as OrbitStream); a chunk asked for the present time is
    empty of motion and repeats nothing; r_stop gives the stop its own name."""
    st = KerrOrbitStream(0.9, 8.0, 0.0, 1.2 * KO.circular_ring_speed(0.9, 8.0))
    first = st.advance(0.0)
    assert [e["kind"] for e in first["events"]] == ["peri"] and first["events"][0]["lam"] == 0.0
    assert st.t == 0.0 and st.y == 1.0
    again = st.advance(0.0)
    assert again["events"] == []
    evs = []
    while st.n_peri < 3:
        evs += st.advance(st.t + 30.0)["events"]
    kinds = [e["kind"] for e in evs if e["kind"] in ("peri", "apo")]
    assert kinds == ["apo", "peri", "apo", "peri"]
    s2 = KerrOrbitStream(0.9, 8.0, -0.3, 0.1, r_stop=3.0)
    _run(s2)
    assert s2.done == "stop"


def test_state_at_and_clock():
    """state_at(t) is on the orbit (R(r) = (dr/dlambda)^2 through the ring velocity, the closed-form r at its lambda);
    the clock rate and lag add to 1, and the lag has no cancellation far out (against 40 digits)."""
    st = KerrOrbitStream(0.9, 6.0, 0.0, 1.15 * KO.circular_ring_speed(0.9, 6.0, True))
    st.advance(300.0)
    o = st.launch["orbit"]
    for t in (17.3, 120.0, 299.0):
        s = st.state_at(t)
        assert s["t"] == t and s["r"] == pytest.approx(float(o.r(s["lam"])), rel=1e-11)
        E, L = KO.ring_to_constants(0.9, s["r"], s["v_r"], s["v_phi"])
        assert (E, L) == pytest.approx((st.E, st.L), rel=1e-10)
        assert s["rate"] + float(st.clock_lag(s["r"])) == pytest.approx(1.0, abs=1e-15)
    assert st.state_at(1e6) is None
    far = KerrOrbitStream(0.5, 1e6, 0.0, KO.circular_ring_speed(0.5, 1e6, True))
    with mp.workdps(40):
        E, L, a, r = mp.mpf(far.E), mp.mpf(far.L), mp.mpf(0.5), mp.mpf(1e6)
        A = (r * r + a * a) ** 2 - a * a * (r * r - 2 * r + a * a)
        lag = 1 - r * r * (r * r - 2 * r + a * a) / (E * A - 2 * a * r * L)
    assert float(far.clock_lag(1e6)) == pytest.approx(float(lag), rel=1e-9)
