# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""A test body's equatorial orbit around a spinning (Kerr) black hole, integrated chunk by chunk with located events
(EX2b design §4.3, E34K): the Kerr counterpart of ``orbit_stream.OrbitStream``.

Units G = c = M = 1 (lengths in M, times in GM/c^3), spin chi = a in [0, 1). The body starts on the equator at r0 with
the velocity (v_r, v_phi) measured in the ring frame (the zero-angular-momentum frame of Exploring Black Holes, ch. 19;
at a = 0 the static frame): ``kerr_orbits.equatorial_launch`` gives E, L, E^2 - 1 (without cancellation), dr/dlambda
and the kind of the orbit from the real roots of R(r). The motion is integrated in Mino time lambda (dtau = Sigma
dlambda, Sigma = r^2 on the equator), where the radial equation is a polynomial one:

    (dr/dlambda)^2 = R(r) = (E^2 - 1) r^4 + 2 r^3 + (a^2 (E^2 - 1) - L^2) r^2 + 2 (L - a E)^2 r,
    d^2 r/dlambda^2 = R'(r)/2   (the second-order form passes the turning points without a square root),
    dt/dlambda = (E A - 2 a r L)/Delta,   dphi/dlambda = r [(r - 2) L + 2 a E]/Delta,   dtau/dlambda = r^2

(Fujita & Hikida 2009, Eqs. 1-2 at cos theta = 0, as ``KerrOrbit.dt_dlam``, ``dphi_dlam``; A = r^4 + a^2 r (r + 2),
Delta = (r - r_+)(r - r_-)). The radial equation is integrated for y = r0/r in s = lambda sqrt(r0), where it is
Binet's equation of the Kerr equator,

    (dy/ds)^2 = G(y) = c4 + c3 y + c2 y^2 + c1 y^3,   d^2y/ds^2 = G'(y)/2 = (c3 + 2 c2 y + 3 c1 y^2)/2,
    c4 = (E^2 - 1) r0, c3 = 2, c2 = (a^2 (E^2 - 1) - L^2)/r0, c1 = 2 (L - a E)^2/r0^2

(G(y) = R(r)/(r0^3 rho^4), rho = r/r0; nearly harmonic in a weak field, every coefficient of order 1 for any r0: the
form d^2r/dlambda^2 = R'(r)/2 of the design drifts by 1e-10 per orbit of a wide orbit, where R's terms are large, this
one by ~1e-13 like orbit_stream's), with T = t/r0^{3/2}, T_tau = tau/r0^{3/2} and psi, the angle swept in the sense of
the launch. DOP853 (SciPy), relative tolerance 1e-12; (y, dy/ds) are carried from chunk to chunk exactly and t, tau,
psi as offsets.

Events on the dense output: periapsis and apoapsis (dr/dlambda = 0 upward and downward; none for a circular launch,
whose rounding-level wobble has no apsides; consecutive apsides of the same kind - a chunk ending exactly on one - are
reported once), each full turn (psi = 2 pi n, n = 1, 2, ...: counted by the stream's own counter, the next turn's angle
2 pi (n_lap + 1) compared once with the chunk's swept angle, so a chunk ending within a rounding of a turn neither loses
nor repeats it - the lesson of EX2's OrbitStream on CI's AVX-512 runner; a turn the previous chunk ended a rounding
short of lies at this chunk's start), the reversal of the azimuthal motion of a retrograde body (dphi/dt = 0 at
r = 2 + 2 a E/|L|, inside which the hole drags it round with its spin; turns are counted on the largest angle reached),
the stop above the outer horizon r_+ (1 + 1e-6) (or at a given r_stop), escape (r = r_far, by default 1000 r0) and a
requested coordinate time. Every event carries lambda, t, tau, r, phi, psi, the ring-frame velocity, the clock rate
dtau/dt = r^2 Delta/(E A - 2 a r L) and the drift of the first integral, ((dr/dlambda)^2 - R(r)) - (its value at the
start), divided by the sum of the magnitudes of G's terms (the integration's error measure), and E^2 - 1 from the
state, ((dy/ds)^2 - c3 y - c2 y^2 - c1 y^3)/r0, as orbit_stream's em1_state.

The stream stops above r_+ in both clocks: beyond the outer horizon lies the inner (Cauchy) horizon r_-, which this
engine does not model; unlike the Schwarzschild stream (``OrbitStream.interior``), the body's own clock is not continued
past the stop.
"""

from __future__ import annotations

import math

import numpy as np
from scipy import integrate, optimize

from lfphys.i18n import T

from . import kerr_orbits as KO

ABOUT = {
    "layer": "core", "kind": "numerical solution",
    "title": T("Kerr equatorial orbit streamed with events"),
    "statement": T("A timelike geodesic in the equatorial plane of a spinning black hole, launched with a velocity "
                   "measured in the ring frame (the zero-angular-momentum frame; at a = 0 the static observer's), "
                   "integrated piece by piece in Mino time (Binet's equation for y = r₀/r: d²y/ds² = G′(y)/2, with t, "
                   "φ and τ); periapsides, apoapsides, turns, the reversal of a retrograde body's azimuthal motion by "
                   "frame dragging, the stop above the outer horizon and escape as events on the dense output of "
                   "DOP853; the drift of the first integral (dr/dλ)² = R(r) reported."),
    "validity": T("a test body on a geodesic of the Kerr solution, 0 ≤ a < M, in the equatorial plane, outside the "
                  "outer horizon r₊: the stream stops at r₊(1 + 10⁻⁶) in the distant observer's time and in the body's "
                  "own (the inner, Cauchy horizon beyond is not modelled); no radiation; relative integration accuracy "
                  "1e-12"),
    "basis": ["Fujita & Hikida, Class. Quantum Grav. 26, 135002 (2009), Eqs. 1–2",
              T("Taylor, Wheeler & Bertschinger, Exploring Black Holes, 2nd ed., ch. 19: the ring frame"),
              "DOP853: Hairer, Nørsett, Wanner, Solving Ordinary Differential Equations I (scipy.integrate)"],
    "conflicts": [],
}

TURN_CAP_TAU = 8.0  # a chunk also ends after TURN_CAP_TAU * 2 pi max_turns (r/r0)^{3/2} of scaled proper time


class KerrOrbitStream:
    """One body's equatorial Kerr geodesic, advanced in chunks of coordinate time (M units). phi grows with the motion
    if v_phi >= 0 (sense = +1, with the spin) and decreases if v_phi < 0; ``psi`` is the angle swept in that sense."""

    def __init__(self, chi, r0, v_r, v_phi, *, phi0=0.0, r_stop=None, r_far=None, rtol=1e-12, n_turn=240):
        info = KO.equatorial_launch(chi, r0, v_r, v_phi, r_stop=r_stop)
        self.launch = info  # with the KerrOrbit of a bound launch
        self.info = {k: v for k, v in info.items() if k not in ("orbit", "frequencies")}
        a = self.chi = info["chi"]
        self.r0, self.phi0, self.rtol, self.n_turn = info["r0"], float(phi0), float(rtol), int(n_turn)
        self.E, self.L, self.em1, self.gamma = info["E"], info["L"], info["em1"], info["gamma"]
        self.W = self.L - a * self.E
        self.v_r0, self.v_phi0 = info["v_r"], info["v_phi"]
        self.sense = 1.0 if info["v_phi"] >= 0.0 else -1.0
        self.r_stop = info["r_stop"]
        self.at_horizon = r_stop is None  # the stop's name: "horizon", else "stop"
        self.r_far = float(r_far) if r_far else 1e3 * self.r0
        if info["r_apo"] is not None and math.isfinite(info["r_apo"]):
            self.r_far = max(self.r_far, 1.5 * info["r_apo"])  # a bound orbit is followed out to its apoapsis
        self.rh, self.rm = KO._horizons(a)
        r0 = self.r0
        self.sq, self.sc = math.sqrt(r0), r0 ** 1.5
        # G(y) = c4 + c3 y + c2 y^2 + c1 y^3 = (dy/ds)^2, y = r0/r, s = lambda sqrt(r0)
        self.c4, self.c3 = self.em1 * r0, 2.0
        self.c2, self.c1 = (a * a * self.em1 - self.L * self.L) / r0, 2.0 * self.W * self.W / (r0 * r0)
        # dphi/dlambda = 0 at r = 2 + 2 a E/|L| for a retrograde body (L < 0); for L >= 0 it is positive outside r_+
        self.r_rev = 2.0 - 2.0 * a * self.E / self.L if (self.L < 0.0 and a > 0.0) else None
        self.lam, self.t, self.tau, self.psi = 0.0, 0.0, 0.0, 0.0
        self.y, self.yp = 1.0, -info["rdot"] / self.sc
        self.drift0 = self.yp * self.yp - self._G(1.0)
        self.drift_max = 0.0
        self.chunks: list[dict] = []
        self.done: str | None = None  # "horizon" | "stop" | "escape"
        self.n_peri = self.n_apo = self.n_lap = 0
        self._last_apsis = None
        # the drawing grid: n_turn samples per turn of the start's angular rate in Mino time (dphi/dlambda is nearly
        # constant along an orbit: ~L in a weak field), at least as fine as 2 pi/n_turn in s
        w0 = abs(KO.equatorial_rates(a, self.E, self.L, r0)[1]) / self.sq
        self.h_s = 2.0 * math.pi / (self.n_turn * max(w0, 1.0))

    # --- the polynomial and the rates --------------------------------------------------------------------------
    def _G(self, y):
        return ((self.c1 * y + self.c2) * y + self.c3) * y + self.c4

    def _G_scale(self, y):
        return ((self.c1 * y + abs(self.c2)) * y + self.c3) * y + abs(self.c4)

    def drift(self, y, yp):
        """((dy/ds)^2 - G(y)) - (its value at the start), relative to the size of G's terms."""
        return (yp * yp - self._G(y) - self.drift0) / self._G_scale(y)

    def em1_state(self, y, yp):
        """E^2 - 1 from the state (y, dy/ds) through the first integral (exact value: self.em1)."""
        return (yp * yp - ((self.c1 * y + self.c2) * y + self.c3) * y) / self.r0

    def _rhs(self, s, Y):
        y = Y[0]
        r = self.r0 / y
        a, E, L = self.chi, self.E, self.L
        dl = (r - self.rh) * (r - self.rm)
        return [Y[1], 0.5 * (self.c3 + (2.0 * self.c2 + 3.0 * self.c1 * y) * y),
                (E * (r ** 4 + a * a * r * (r + 2.0)) - 2.0 * a * r * L) / (dl * self.r0 * self.r0),
                1.0 / (y * y),
                self.sense * r * ((r - 2.0) * L + 2.0 * a * E) / (dl * self.sq)]

    def clock_rate(self, r):
        """dtau/dt at r: r^2 Delta/(E A - 2 a r L) (array or scalar)."""
        a = self.chi
        r = np.asarray(r, float)
        return r * r * KO.delta(a, r) / (self.E * KO._big_a(a, r) - 2.0 * a * r * self.L)

    def clock_lag(self, r):
        """1 - dtau/dt = [(E - 1) A + 2 r (r^2 + a^2) - 2 a r L]/(E A - 2 a r L), E - 1 = (E^2 - 1)/(E + 1)."""
        a = self.chi
        r = np.asarray(r, float)
        A = KO._big_a(a, r)
        em = self.em1 / (self.E + 1.0)
        return (em * A + 2.0 * r * (r * r + a * a) - 2.0 * a * r * self.L) / (self.E * A - 2.0 * a * r * self.L)

    # --- integration -----------------------------------------------------------------------------------------------
    def advance(self, t_until: float, max_turns: float = 2.0) -> dict:
        """Integrate one chunk: until the coordinate time t_until (M units; if it is not ahead, no step: only the
        events at the present point, e.g. a start at a turning point), or ``max_turns`` turns, or a stop. Returns
        dict(t, tau, r, phi, lam, rate, lag, events) of the chunk's samples (absolute, M units) and its located events
        (each a dict: kind, lam, t, tau, r, phi, psi, v_r, v_phi in the ring frame, rate, drift, em1_state; a turn also
        n); updates the state."""
        if self.done:
            z = np.zeros(0)
            return {"t": z, "tau": z, "r": z, "phi": z, "lam": z, "rate": z, "lag": z, "events": []}
        r0, sc = self.r0, self.sc
        circular = self.info["kind"] == "circular"
        if t_until <= self.t:  # nothing to integrate: only what happens at the present point
            return self._here(circular)
        y_stop, y_far = r0 / self.r_stop, r0 / self.r_far
        T_until = max((t_until - self.t) / sc, 0.0)
        cap = 2.0 * math.pi * max_turns
        cap_tau = TURN_CAP_TAU * cap * max(1.0 / self.y, 1.0) ** 1.5

        def ev_peri(s, Y):  # dr/dlambda from - to +: dy/ds from + to -
            return Y[1]
        ev_peri.direction = -1.0

        def ev_apo(s, Y):
            return Y[1]
        ev_apo.direction = 1.0

        def ev_stop(s, Y):
            return Y[0] - y_stop
        ev_stop.terminal, ev_stop.direction = True, 1.0

        def ev_far(s, Y):
            return Y[0] - y_far
        ev_far.terminal, ev_far.direction = True, -1.0

        def ev_time(s, Y):
            return Y[2] - T_until
        ev_time.terminal, ev_time.direction = True, 1.0

        def ev_cap(s, Y):
            return abs(Y[4]) - cap
        ev_cap.terminal, ev_cap.direction = True, 1.0

        def ev_tau(s, Y):
            return Y[3] - cap_tau
        ev_tau.terminal, ev_tau.direction = True, 1.0

        evs = [ev_stop, ev_far, ev_time, ev_cap, ev_tau, ev_peri, ev_apo]
        if self.r_rev is not None:
            y_rev = r0 / self.r_rev

            def ev_rev(s, Y):
                return Y[0] - y_rev
            evs.append(ev_rev)
        Y0 = np.array([self.y, self.yp, 0.0, 0.0, 0.0])
        # absolute tolerances of y and y' scaled by the smallest y the orbit can reach (r0/r_far): an apoapsis far out
        # keeps the relative precision of its radius (as orbit_stream)
        y_lo = min(1.0, y_far)
        atol = np.array([y_lo, y_lo, 1.0, 1.0, 1.0]) * self.rtol * 1e-3
        sol = integrate.solve_ivp(self._rhs, (0.0, 1e12), Y0, method="DOP853", rtol=self.rtol, atol=atol,
                                  dense_output=True, events=evs)
        s_end = float(sol.t[-1])
        Y_end = sol.y[:, -1].copy()
        reason = None
        if sol.t_events[0].size:
            reason = "horizon" if self.at_horizon else "stop"
        elif sol.t_events[1].size:
            reason = "escape"

        def Y_at(s):
            if s <= 0.0:
                return Y0
            if s >= s_end:
                return Y_end
            return sol.sol(s)

        events = []
        if not circular:
            for kind, k in (("peri", 5), ("apo", 6)):
                for s_e, Y in zip(sol.t_events[k], sol.y_events[k]):
                    events.append(self._event(kind, float(s_e), Y))
        rev = []
        if self.r_rev is not None:
            rev = [float(s_e) for s_e in sol.t_events[7] if 0.0 < s_e < s_end]
            for s_e in rev:
                events.append(self._event("reverse", s_e, Y_at(s_e)))
        # full turns: the next turn's angle 2 pi (n_lap + 1) against the swept angle, on the pieces between reversals
        # where psi is monotonic; the chunk's ends are the exact states carried (psi = 0 at the start, Y_end at the end)
        n = self.n_lap + 1
        bps = [0.0] + sorted(rev) + [s_end]
        for sa, sb in zip(bps[:-1], bps[1:]):
            pa, pb = float(Y_at(sa)[4]), float(Y_at(sb)[4])
            if pb < pa:
                continue  # the body is dragged backwards: no new turn (turns count the largest angle reached)
            while True:
                q = 2.0 * math.pi * n - self.psi
                if q > pb:
                    break
                f = (lambda s: float(sol.sol(s)[4]) - q)
                if q <= pa or f(sa) >= 0.0:
                    s_q = sa
                elif f(sb) <= 0.0:  # the dense output at the end a rounding below the state carried
                    s_q = sb
                else:
                    s_q = optimize.brentq(f, sa, sb, xtol=1e-15 * max(1.0, sb), rtol=1e-15, maxiter=200)
                ev = self._event("lap", s_q, Y_at(s_q))
                ev["n"] = n
                events.append(ev)
                n += 1
        if reason:
            events.append(self._event(reason, s_end, Y_end))
        events.sort(key=lambda d: d["lam"])
        kept = []
        for ev in events:
            if ev["kind"] in ("peri", "apo"):
                if ev["kind"] == self._last_apsis:
                    continue  # the same apsis reported by two chunks (a chunk ended exactly on it)
                self._last_apsis = ev["kind"]
            kept.append(ev)
        events = kept
        # samples: a uniform grid in Mino time aligned to the global lambda, the chunk end, and (before a stop or an
        # escape) a geometric approach, along which the coordinate time grows by about equal steps near the horizon
        h = self.h_s
        s_off = self.lam * self.sq
        k0 = math.floor(s_off / h) + 1
        grid = np.arange(k0, math.floor((s_off + s_end) / h) + 1) * h - s_off
        grid = grid[(grid > 0.0) & (grid < s_end)]
        if reason:
            last = grid[-1] if grid.size else 0.0
            grid = np.concatenate([grid, s_end - (s_end - last) * 0.7 ** np.arange(1, 61)])
        grid = np.concatenate([grid, [s_end]])
        Yg = sol.sol(grid)
        Yg[:, -1] = Y_end
        r = r0 / Yg[0]
        out = {"t": self.t + sc * Yg[2], "tau": self.tau + sc * Yg[3], "r": r,
               "phi": self.phi0 + self.sense * (self.psi + Yg[4]), "lam": self.lam + grid / self.sq,
               "rate": self.clock_rate(r), "lag": self.clock_lag(r), "events": events}
        self.chunks.append({"sol": sol.sol, "lam": self.lam, "psi": self.psi, "t": self.t, "tau": self.tau,
                            "s_end": s_end, "t_end": self.t + sc * float(Y_end[2])})
        self.chunks = self.chunks[-8:]
        self.lam += s_end / self.sq
        self.t += sc * float(Y_end[2])
        self.tau += sc * float(Y_end[3])
        self.psi += float(Y_end[4])
        self.y, self.yp = float(Y_end[0]), float(Y_end[1])
        self.drift_max = max(self.drift_max, abs(self.drift(self.y, self.yp)))
        if reason:
            self.done = reason
        for ev in events:
            if ev["kind"] == "peri":
                self.n_peri += 1
            elif ev["kind"] == "apo":
                self.n_apo += 1
            elif ev["kind"] == "lap":
                self.n_lap += 1
        return out

    def _here(self, circular):
        """The events at the present state without a step: an apsis if the body is at a turning point (dy/ds = 0
        exactly, d^2y/ds^2 decides which; none on a circle) and not already reported, a turn the previous chunk ended a
        rounding short of."""
        z = np.zeros(0)
        events = []
        Y = np.array([self.y, self.yp, 0.0, 0.0, 0.0])
        if self.yp == 0.0 and not circular:
            acc = self.c3 + (2.0 * self.c2 + 3.0 * self.c1 * self.y) * self.y
            kind = "peri" if acc < 0.0 else ("apo" if acc > 0.0 else None)
            if kind is not None and kind != self._last_apsis:
                self._last_apsis = kind
                events.append(self._event(kind, 0.0, Y))
                if kind == "peri":
                    self.n_peri += 1
                else:
                    self.n_apo += 1
        while 2.0 * math.pi * (self.n_lap + 1) - self.psi <= 0.0:
            self.n_lap += 1
            ev = self._event("lap", 0.0, Y)
            ev["n"] = self.n_lap
            events.append(ev)
        return {"t": z, "tau": z, "r": z, "phi": z, "lam": z, "rate": z, "lag": z, "events": events}

    def _event(self, kind, s, Y):
        y, yp = float(Y[0]), float(Y[1])
        r = self.r0 / y
        psi = self.psi + float(Y[4])
        d = self.drift(y, yp)
        self.drift_max = max(self.drift_max, abs(d))
        return {"kind": kind, "lam": self.lam + s / self.sq, "t": self.t + self.sc * float(Y[2]),
                "tau": self.tau + self.sc * float(Y[3]), "r": r, "psi": psi, "phi": self.phi0 + self.sense * psi,
                "rate": float(self.clock_rate(r)), "drift": d, "em1_state": self.em1_state(y, yp),
                **self._velocity(r, yp)}

    def _velocity(self, r, yp):
        """The ring frame's velocity at r with dy/ds = yp (dr/dlambda = -yp r^2/sqrt(r0))."""
        v_r, v_phi = KO.ring_velocity(self.chi, r, self.E, self.L, -yp * r * r / self.sq)
        return {"v_r": v_r, "v_phi": v_phi}

    # --- the state at a given coordinate time (inside the chunks kept) -----------------------------------------
    def state_at(self, t: float) -> dict | None:
        """The state at coordinate time t (M units) from the dense output of a kept chunk: r, phi, psi, tau, lam, the
        ring-frame velocity and the clock rate. None if t is outside the chunks kept."""
        for ch in reversed(self.chunks):
            if ch["t"] <= t <= ch["t_end"]:
                break
        else:
            return None
        sc = self.sc

        def F(s):
            return ch["t"] + sc * float(ch["sol"](s)[2]) - t

        if t <= ch["t"]:
            s = 0.0
        elif t >= ch["t_end"]:
            s = ch["s_end"]
        else:
            s = optimize.brentq(F, 0.0, ch["s_end"], xtol=1e-14 * max(1.0, ch["s_end"]), rtol=1e-15, maxiter=200)
        Y = ch["sol"](s)
        r = self.r0 / float(Y[0])
        psi = ch["psi"] + float(Y[4])
        return {"r": r, "phi": self.phi0 + self.sense * psi, "psi": psi, "tau": ch["tau"] + sc * float(Y[3]),
                "lam": ch["lam"] + s / self.sq, "t": t, "rate": float(self.clock_rate(r)),
                **self._velocity(r, float(Y[1]))}
