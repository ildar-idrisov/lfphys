# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Apparatus logic of the Bell test with real detectors: a wrapper over lfphys (orchestration, not physics laws).

* ``Law``      - the world's law for one pair type: the outcome probabilities of the analysers' ports come from the
                 engine (the Born rule on the source's state, ``lfphys.core.quantum.qubits``, or a local model of
                 ``lfphys.theories.alternatives.local_hidden``), and so do the outcome probabilities of a time slot
                 (``lfphys.tools.bell_stats.slot_probabilities``; Gisin and Gisin's model by
                 ``bell_stats.gisin_slot_table``, STATUS V53 (f)). Nothing here computes a probability of the physics by
                 itself.
* ``Stream``   - the time stream of a run (EX2 design §4.7): Poisson emissions, locally defined slots with a random
                 setting bit per station and slot, the ports by the law, each detector by the engine's model
                 (``lfphys.theories.models.photodetector.detect``: efficiency, dark and background counts, the
                 non-paralysable dead time carried from one step of the run to the next, Gaussian jitter added to the
                 recorded times), coincidences within a window on the delay-compensated time tags, the trials (slots)
                 with their outcomes «+», «−», «0», «+−», the space-time relations of each coincidence
                 (``lfphys.core.causality``).
* ``Store``    - the counts per pair of analyser angles: coincidences N(++, +−, −+, −−), of them the accidental ones
                 (known only in a simulation), the singles and the time each angle was in force, the trials' outcome
                 tables.

Geometry: the source at x = 0, Alice's station at x = −L_A, Bob's at x = +L_B (one line, lab frame); a pair's
particles reach the stations at t_e + L_A/v and t_e + L_B/v. Each station's clock starts its slots when the first
particle could arrive (L/v): slot k of station X is [L_X/v + k·T_s, L_X/v + (k + 1)·T_s), so the two particles of a
pair fall into slots of the same index (Giustina et al. 2015: «locally defined time slots»). With the random choice,
each station draws its setting bit for slot k from its own generator and makes it τ before the slot starts.
"""

from __future__ import annotations

import functools
import hashlib
import json
import math

import numpy as np

from lfphys.core import causality as K
from lfphys.core.quantum import qubits as Q
from lfphys.i18n import T
from lfphys.theories.alternatives import local_hidden as LHV
from lfphys.theories.models import photodetector as PD
from lfphys.tools import bell_stats as BS

PAIR_LABEL = {"photon": T("photons (polarisation)"), "spin": T("spin ½, singlet")}
MODEL_LABEL = {"polarization_model": T("polarisation model of local hidden variables (photons)"),
               "sign_model": T("Bell's sign model (spin ½)"),
               "gisin_gisin": T("Gisin and Gisin's local model (the detection loophole)")}

# the outcomes of a station with two detectors in one trial (bell_stats.outcome_labels(2)): "+" only, "−" only, none,
# both; their click sets as bit masks (bit 0: the "+" detector, bit 1: the "−" detector)
OUTCOMES = Q.TWO_DETECTOR_OUTCOMES
CODE_OF = np.array([2, 0, 1, 3], np.int64)  # click set (mask) -> outcome index


def setup_key(params: dict) -> int:
    """The set-up's key: its parameters as sorted JSON, hashed to 64 bits (as u35's ``engine/bench.py rng_for``). Every
    generator of a run is seeded by the world's seed and this key together, so that every set-up of an atlas, all of
    which share one seed, draws its own independent sample (RULES §10). With the seed alone every point of a grid drew
    the same emission times, setting bits and outcome draws (common random numbers): E's residuals at β = 22.5° and 30°
    correlated with r = 0.36 over 400 seeds (0.07 with different seeds), and τ = 5 µs gave the same draws as
    τ = 100 ns (integrator I-P, 2026-11-19). The parameters of the pulsed trials (``pulsed_*``, EX2b) enter only a pulsed
    world's key, so that every set-up of the other countings keeps the key, and the sample, it had before them."""
    keep = {k: params[k] for k in sorted(params)
            if not k.startswith("pulsed_") or params.get("counting") == "pulsed"}
    text = json.dumps(keep, sort_keys=True, default=repr)
    return int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:8], "little")


def spin_direction(theta: float) -> np.ndarray:
    """Unit vector of a Stern-Gerlach direction at angle theta (rad) in the plane transverse to the flight (x, z of
    the spin's frame; theta from the z axis)."""
    return np.array([math.sin(theta), 0.0, math.cos(theta)])


_PZ = [np.diag([1.0, 0.0]).astype(complex), np.diag([0.0, 1.0]).astype(complex)]  # the computational basis's ports


class Law:
    """The law of a world: the pair ("photon" | "spin"), the law ("quantum" | "lhv" | "gg"), the source's state
    ("max": |Φ+⟩ for photons, the singlet for spins; "eberhard": (|VH⟩ + r|HV⟩)/√(1 + r²), photons) and its
    visibility V (ρ = V|ψ⟩⟨ψ| + (1 − V) I/4)."""

    def __init__(self, pair: str, law: str, state: str = "max", r: float = -2.9, V: float = 1.0):
        if pair not in PAIR_LABEL or law not in ("quantum", "lhv", "gg") or state not in ("max", "eberhard"):
            raise ValueError(f"unknown pair {pair!r}, law {law!r} or state {state!r}")
        self.pair, self.law, self.state, self.r, self.V = pair, law, state, float(r), float(V)
        if state == "eberhard":
            base = Q.eberhard_state(self.r)
        else:
            base = Q.PHI_PLUS if pair == "photon" else Q.SINGLET
        self.psi = base
        self.rho = Q.werner(base, self.V) if law == "quantum" else None
        self.model = {"quantum": None, "lhv": "polarization_model" if pair == "photon" else "sign_model",
                      "gg": "gisin_gisin"}[law]
        self.gg_state = "phi_plus" if pair == "photon" else "singlet"
        # the period of E in the angle difference: a polariser at α and α + 180° is the same element
        self.period = 180.0 if pair == "photon" else 360.0
        self._cache: dict = {}

    # --- analysers (engine objects) ---
    def projectors(self, deg: float):
        r = math.radians(deg)
        return Q.polarizer_projectors(r) if self.pair == "photon" else Q.projectors(spin_direction(r))

    def observable(self, deg: float):
        r = math.radians(deg)
        return Q.polarizer_observable(r) if self.pair == "photon" else Q.n_sigma(spin_direction(r))

    def direction(self, deg: float) -> np.ndarray:
        """The analyser's Bloch (Poincaré) vector, for Gisin and Gisin's model."""
        r = math.radians(deg)
        return LHV.poincare(r) if self.pair == "photon" else spin_direction(r)

    # --- exact expectations ---
    def E_quantum(self, a_deg: float, b_deg: float, rho=None) -> float:
        return Q.correlation(self.rho if rho is None else rho, self.observable(a_deg), self.observable(b_deg))

    def E_lhv(self, a_deg: float, b_deg: float) -> float:
        ra, rb = math.radians(a_deg), math.radians(b_deg)
        if self.pair == "photon":
            return LHV.polarization_model_E(ra, rb)
        return LHV.sign_model_E(ra - rb)

    def E_gg(self, a_deg: float, b_deg: float) -> float:
        """Gisin and Gisin's model: the correlation of the pairs detected at both sides (−a·b for the singlet)."""
        return LHV.gisin_gisin_E(self.direction(a_deg), self.direction(b_deg), self.gg_state)

    def E(self, a_deg: float, b_deg: float) -> float:
        """The correlation of the world's law at these analyser angles (of the detected pairs for Gisin and Gisin's
        model; cached)."""
        key = (round(a_deg, 9), round(b_deg, 9))
        if key not in self._cache:
            E = {"quantum": self.E_quantum, "lhv": self.E_lhv, "gg": self.E_gg}[self.law](a_deg, b_deg)
            self._cache[key] = min(1.0, max(-1.0, E))  # round-off of the trace must not leave [-1, 1]
        return self._cache[key]

    def E_closed_form(self, a_deg: float, b_deg: float) -> float:
        """The textbook closed form of the quantum correlation of the source (a reference for the engine's trace, not
        used to sample): V cos 2(α − β) for |Φ+⟩, −V cos(θ_A − θ_B) for the singlet, and for Eberhard's state
        V(−cos 2α cos 2β + 2r/(1 + r²) sin 2α sin 2β)."""
        if self.state == "eberhard":
            a, b = math.radians(2 * a_deg), math.radians(2 * b_deg)
            return self.V * (-math.cos(a) * math.cos(b) + 2 * self.r / (1 + self.r ** 2) * math.sin(a) * math.sin(b))
        d = math.radians(a_deg - b_deg)
        return self.V * (math.cos(2 * d) if self.pair == "photon" else -math.cos(d))

    def S(self, a, a2, b, b2) -> float:
        return Q.chsh(self.E, a, a2, b, b2)

    def fold(self, d):
        """Angle difference folded into [-period/2, period/2)."""
        P = self.period
        return (np.asarray(d, float) + P / 2) % P - P / 2

    # --- the ports of one pair ---
    def port_table(self, a_deg: float, b_deg: float) -> np.ndarray:
        """P[i, j]: the probability that a pair's particle leaves Alice's analyser by port i and Bob's by port j (0:
        "+", the transmitted or "up" port; 1: "−"; for Gisin and Gisin's model 2: no outcome, the particle is not
        detected). Quantum: the engine's joint Born probabilities; the polarisation and sign models: outcomes ±1 with
        the model's fair marginals (½) and its correlation E, P = (1 + A·B·E)/4; Gisin and Gisin's model: the engine's
        closed form ``gisin_gisin_table``."""
        key = ("pt", round(a_deg, 9), round(b_deg, 9))
        if key in self._cache:
            return self._cache[key]
        if self.law == "quantum":
            P = Q.joint_probabilities(self.rho, self.projectors(a_deg), self.projectors(b_deg))
        elif self.law == "lhv":
            E = self.E(a_deg, b_deg)
            P = np.array([[1 + E, 1 - E], [1 - E, 1 + E]]) / 4.0
        else:
            P = LHV.gisin_gisin_table(self.direction(a_deg), self.direction(b_deg), self.gg_state)
        self._cache[key] = P
        return P

    def marginal_A(self, a_deg: float) -> np.ndarray:
        """Alice's port probabilities, whatever Bob's setting (quantum: the Born rule on the reduced state)."""
        if self.law == "quantum":
            return Q.joint_probabilities(self.rho, self.projectors(a_deg), [np.eye(2)])[:, 0]
        return self.port_table(a_deg, 0.0).sum(axis=1)

    def marginal_B(self, b_deg: float) -> np.ndarray:
        if self.law == "quantum":
            return Q.joint_probabilities(self.rho, [np.eye(2)], self.projectors(b_deg))[0, :]
        return self.port_table(0.0, b_deg).sum(axis=0)

    def sample(self, a_deg: float, b_deg: float, n: int, rng) -> tuple[np.ndarray, np.ndarray]:
        """The ports (0, 1; −1: no outcome) of n pairs measured together at these angles: quantum by the joint Born
        probabilities (``qubits.sample_pairs``), the local models by the engine's own samplers."""
        if n == 0:
            return np.zeros(0, np.int8), np.zeros(0, np.int8)
        if self.law == "quantum":
            iA, iB = Q.sample_pairs(self.rho, self.projectors(a_deg), self.projectors(b_deg), n, rng)
            return iA.astype(np.int8), iB.astype(np.int8)
        ra, rb = math.radians(a_deg), math.radians(b_deg)
        if self.law == "lhv":
            A, B = (LHV.polarization_model(ra, rb, n, rng) if self.pair == "photon" else LHV.sign_model(ra, rb, n, rng))
        else:
            A, B = LHV.gisin_gisin(self.direction(a_deg), self.direction(b_deg), n, rng, state=self.gg_state)
        A, B = np.asarray(A), np.asarray(B)
        return (np.where(A > 0, 0, np.where(A < 0, 1, -1)).astype(np.int8),
                np.where(B > 0, 0, np.where(B < 0, 1, -1)).astype(np.int8))

    def sample_first(self, side: str, deg: float, n: int, rng) -> np.ndarray:
        """Quantum only: the ports of the particles that reach their station first (the Born rule on the reduced
        state); the partner's port follows from ``sample_second`` (Lüders)."""
        p = self.marginal_A(deg) if side == "A" else self.marginal_B(deg)
        p = np.asarray(p, float) / float(np.sum(p))
        return (rng.random(n) >= p[0]).astype(np.int8)

    def sample_second(self, side: str, deg_first: float, deg: float, first: np.ndarray, rng) -> np.ndarray:
        """Quantum only: the ports of the partners measured second, conditioned on the first port of each pair."""
        P = self.port_table(deg_first, deg) if side == "B" else self.port_table(deg, deg_first).T
        out = np.empty(len(first), np.int8)
        u = rng.random(len(first))
        for i in (0, 1):
            m = first == i
            row = P[i] / max(float(P[i].sum()), 1e-300)
            out[m] = (u[m] >= row[0]).astype(np.int8)
        return out

    # --- the outcome probabilities of one trial (slot) ---
    def slot_table(self, a_deg: float, b_deg: float, eta_a: float, eta_b: float, pd_a: float, pd_b: float,
                   mu: float) -> np.ndarray:
        """P[o_A, o_B] over ``OUTCOMES`` for one slot with a Poisson number of pairs (mean μ), two detectors per
        station of efficiencies η and dark-click probabilities p_d (``bell_stats.slot_probabilities``). The local
        models: a classical port table is a state diagonal in the computational basis measured in that basis (exact
        for the table); Gisin and Gisin's model by ``bell_stats.gisin_slot_table`` (its pairs split by Poisson splitting
        into three independent streams whose click patterns combine by their union; moved there from this file, STATUS
        V53 (f))."""
        key = ("st", round(a_deg, 9), round(b_deg, 9), eta_a, eta_b, pd_a, pd_b, mu)
        if key in self._cache:
            return self._cache[key]
        if self.law == "quantum":
            out = BS.slot_probabilities(self.rho, list(self.projectors(a_deg)), list(self.projectors(b_deg)), eta_a,
                                        eta_b, pd_a, pd_b, mu)
        elif self.law == "lhv":
            rho = np.diag(self.port_table(a_deg, b_deg).ravel()).astype(complex)
            out = BS.slot_probabilities(rho, _PZ, _PZ, eta_a, eta_b, pd_a, pd_b, mu)
        else:
            out = BS.gisin_slot_table(self.port_table(a_deg, b_deg), eta_a, eta_b, pd_a, pd_b, mu)
        self._cache[key] = out
        return out

    # --- curves for the view ---
    def curves(self, n: int = 361):
        """E(Δ) over one period of the quantum law of this world's source (or of the ideal source in a local world),
        of the matching polarisation or sign model, of Gisin and Gisin's detected pairs."""
        d = np.linspace(-self.period / 2, self.period / 2, n)
        rho = self.rho if self.law == "quantum" else Q.dm(self.psi)
        q = np.array([self.E_quantum(x, 0.0, rho) for x in d])
        h = np.array([self.E_lhv(x, 0.0) for x in d])
        return d, q, h

    def s_curves(self, n: int = 181):
        """S(Δ) in the CHSH geometry a = 0, b = Δ, a′ = 2Δ, b′ = 3Δ, Δ from 0 to 90° (photons) or 180° (spins): the
        quantum law of the source (ideal in a local world), the local model, and this world's own law."""
        top = 90.0 if self.pair == "photon" else 180.0
        d = np.linspace(0.0, top, n)
        rho = self.rho if self.law == "quantum" else Q.dm(self.psi)
        qE = lambda a, b: self.E_quantum(a, b, rho)  # noqa: E731
        q = np.array([Q.chsh(qE, 0.0, 2 * x, x, 3 * x) for x in d])
        h = np.array([Q.chsh(self.E_lhv, 0.0, 2 * x, x, 3 * x) for x in d])
        w = np.array([self.S(0.0, 2 * x, x, 3 * x) for x in d])
        return d, q, h, w

    def describe(self) -> T:
        if self.law == "quantum":
            return T("{pair}: quantum mechanics", pair=PAIR_LABEL[self.pair])
        return T("{pair}: {model}", pair=PAIR_LABEL[self.pair], model=MODEL_LABEL[self.model])


# --- the counts --------------------------------------------------------------------------------------------------
def _key(a: float, b: float):
    return (round(float(a), 9), round(float(b), 9))


class Store:
    """The counts per pair of analyser angles (deg) actually used: ``coinc`` (N++, N+−, N−+, N−−) of all coincidences
    and ``acc`` of the accidental ones (the two particles of different pairs, or a dark or background count: known only
    in a simulation); per station and angle the singles of each detector and the time the angle was in force (closed
    trials × T_s); per pair of angles the trials and their outcome table (4 x 4, ``OUTCOMES``)."""

    MAX_KEYS = 200

    def __init__(self):
        self.clear()

    key = staticmethod(_key)

    def clear(self):
        self.coinc: dict = {}
        self.acc: dict = {}
        self.slots: dict = {}
        # the counting by slots: the outcome tables of the slots simulated in time (``Slots``), and their expectation
        # from the engine's slot probabilities accumulated with them (so that a live change of the rate or the angles
        # keeps the comparison exact)
        self.timed: dict = {}
        self.timed_exp: dict = {}
        # Klyshko's heralding of the same trials simulated in time (STATUS V53 (aj): a statistic aimed at η): per side
        # X the two-fold coincidences C, the other side's singles S, the expectation Σ S·h of C given those singles
        # (h = P(both)/P(other side) of the engine's tables, per pair of angles) and its binomial variance Σ S·h(1 − h)
        self.herald = {s: np.zeros(4) for s in "AB"}
        self.singles = {"A": {}, "B": {}}
        self.time = {"A": {}, "B": {}}

    def _cell(self, d, k, shape):
        if k not in d:
            d[k] = np.zeros(shape, np.int64)
        return d[k]

    @staticmethod
    def _pairs(alA, alB):
        """The distinct angle pairs of two arrays (vectorised)."""
        if len(alA) == 0:
            return []
        u = np.unique(np.stack([np.asarray(alA, float), np.asarray(alB, float)], axis=1), axis=0)
        return [(float(a), float(b)) for a, b in u]

    def add_coinc(self, alA, alB, idx, true, protect=()):
        for a, b in self._pairs(alA, alB):
            m = (alA == a) & (alB == b)
            k = _key(a, b)
            self._cell(self.coinc, k, 4)[:] += np.bincount(idx[m], minlength=4)
            self._cell(self.acc, k, 4)[:] += np.bincount(idx[m & ~true], minlength=4)
        self._trim(protect)

    def add_trials(self, alA, alB, oA, oB):
        for a, b in self._pairs(alA, alB):
            m = (alA == a) & (alB == b)
            np.add.at(self._cell(self.slots, _key(a, b), (4, 4)), (oA[m], oB[m]), 1)

    def add_singles(self, side, angles, det, counts):
        """``counts[k]`` singles of detector ``det[k]`` at angle ``angles[k]``."""
        for a in np.unique(np.asarray(angles, float)).tolist():
            m = angles == a
            c = self.singles[side].setdefault(round(a, 9), np.zeros(2, np.int64))
            c += np.bincount(det[m], weights=counts[m], minlength=2).astype(np.int64)

    def add_time(self, side, angles, dt):
        """``dt`` of time for each entry of ``angles``."""
        u, n = np.unique(np.asarray(angles, float), return_counts=True)
        for a, k_ in zip(u.tolist(), n.tolist()):
            k = round(a, 9)
            self.time[side][k] = self.time[side].get(k, 0.0) + dt * int(k_)

    def _trim(self, protect):
        prot = {_key(*p) for p in protect}
        while len(self.coinc) > self.MAX_KEYS:  # drop the oldest angle pair that is not in use
            old = next((k for k in self.coinc if k not in prot), None)
            if old is None:
                break
            for d in (self.coinc, self.acc, self.slots):
                d.pop(old, None)

    def get(self, a: float, b: float) -> np.ndarray:
        return self.coinc.get(_key(a, b), np.zeros(4, np.int64))

    def get_acc(self, a: float, b: float) -> np.ndarray:
        return self.acc.get(_key(a, b), np.zeros(4, np.int64))

    def get_slots(self, a: float, b: float) -> np.ndarray:
        return self.slots.get(_key(a, b), np.zeros((4, 4), np.int64))

    def get_singles(self, side: str, a: float) -> np.ndarray:
        return self.singles[side].get(round(float(a), 9), np.zeros(2, np.int64))

    def get_time(self, side: str, a: float) -> float:
        return self.time[side].get(round(float(a), 9), 0.0)


# --- the time stream ---------------------------------------------------------------------------------------------
class Bits:
    """A station's random setting bits, one per slot index k ≥ 0, drawn from its own generator in blocks (the same
    bits whatever the steps of the run)."""

    BLOCK = 1 << 15

    def __init__(self, rng):
        self.rng = rng
        self.blocks: dict = {}
        self.drawn = 0  # blocks drawn so far

    def get(self, k) -> np.ndarray:
        k = np.asarray(k, np.int64)
        if k.size == 0:
            return np.zeros(0, np.int8)
        b = k // self.BLOCK
        hi = int(b.max())
        while self.drawn <= hi:
            self.blocks[self.drawn] = self.rng.integers(0, 2, self.BLOCK).astype(np.int8)
            self.drawn += 1
        lo = int(b.min())
        for old in [x for x in self.blocks if x < lo - 2]:
            del self.blocks[old]
        out = np.empty(k.shape, np.int8)
        for blk in np.unique(b):
            m = b == blk
            out[m] = self.blocks[int(blk)][k[m] - int(blk) * self.BLOCK]
        return out


class Emissions:
    """The source's Poisson stream: unit exponential gaps from its own generator in blocks; a block's emission times
    are computed at once (the same times whatever the steps of the run; a change of the rate starts a new block at the
    moment of the change: the stream is memoryless)."""

    BLOCK = 4096

    def __init__(self, rng, rate: float, t0: float = 0.0):
        self.rng, self.rate = rng, float(rate)
        self.times = np.zeros(0)
        self.i = 0
        self._block(t0)

    def _block(self, base: float):
        g = self.rng.standard_exponential(self.BLOCK) / self.rate
        self.times = base + np.cumsum(g)
        self.i = 0

    def until(self, t_hi: float) -> np.ndarray:
        """The emission times before t_hi not given before."""
        out = []
        while True:
            j = int(np.searchsorted(self.times, t_hi, side="left"))
            out.append(self.times[self.i:j])
            if j < len(self.times):
                self.i = j
                break
            self._block(float(self.times[-1]))
        return np.concatenate(out)

    def next_time(self) -> float:
        return float(self.times[self.i])

    def set_rate(self, rate: float, now: float):
        self.rate = float(rate)
        self._block(now)


F_LOC_A = 1   # Alice's setting choice is space-like to Bob's detection
F_LOC_B = 2   # Bob's setting choice is space-like to Alice's detection
F_FREE_A = 4  # Alice's setting choice is space-like to the pair's emission (true coincidences only)
F_FREE_B = 8
F_TRUE = 16   # both clicks come from the same pair (known only in a simulation)

TAIL_S = 2e-6  # tags kept from the previous steps for the coincidences that straddle a step (compensated time)


class Stream:
    """The time stream of the run; see the module's docstring. ``P``: the world's parameters (the devices in SI
    units: ``eta_A``, ``eta_B``, ``dark``, ``dead``, ``sigma``, ``w``, ``Ts``, ``tau``, ``L_A``, ``L_B``, ``rate``,
    ``switch``, the four angles), ``seed``: the world's seed and its set-up's key (``setup_key``; the emissions and the
    setting bits take their own generators from them)."""

    def __init__(self, law: Law, v: float, c: float, P: dict, rng, seed: tuple[int, int]):
        self.law, self.v, self.c, self.rng = law, float(v), float(c), rng
        self.P = dict(P)
        ss = np.random.SeedSequence([*(int(x) for x in seed), 37])
        g_em, g_a, g_b = (np.random.default_rng(s) for s in ss.spawn(3))
        self.em = Emissions(g_em, P["rate"])
        self.bits = {"A": Bits(g_a), "B": Bits(g_b)}
        self.t_lo = 0.0
        self.next_id = 0
        self.fl = {k: np.zeros(0) for k in ("te", "tA", "tB")}
        self.fl.update(id=np.zeros(0, np.int64), pA=np.zeros(0, np.int8), pB=np.zeros(0, np.int8),
                       aA=np.zeros(0), aB=np.zeros(0))
        self.dead_until = {(s, i): -math.inf for s in "AB" for i in (0, 1)}
        self.tail = {s: self._empty_tags() for s in "AB"}
        self.open = {s: self._empty_tags() for s in "AB"}  # tags of slots not yet closed (by trial)
        self.next_trial = 0
        self.angle_log = [(-math.inf, self.angles())]
        self.t_set = {"A": (0.0, -P["L_A"]), "B": (0.0, P["L_B"])}  # when (and where) the fixed settings were set
        self.counts = dict(emitted=0, arrived=0, lost=0, both=0)
        self.recent_slots = np.zeros((0, 6))  # the latest closed trials: k, sA, sB, oA, oB, flags (for the view)

    @staticmethod
    def _empty_tags():
        return {"t": np.zeros(0), "c": np.zeros(0), "det": np.zeros(0, np.int8), "id": np.zeros(0, np.int64),
                "k": np.zeros(0, np.int64), "s": np.zeros(0, np.int8), "al": np.zeros(0), "te": np.zeros(0),
                "tc": np.zeros(0), "xc": np.zeros(0)}

    # --- the set-up ---
    def angles(self) -> dict:
        P = self.P
        return {"a": P["a_deg"], "a2": P["a2_deg"], "b": P["b_deg"], "b2": P["b2_deg"]}

    def off(self, side: str) -> float:
        return (self.P["L_A"] if side == "A" else self.P["L_B"]) / self.v

    def slot_of(self, side: str, t) -> np.ndarray:
        return np.floor((np.asarray(t, float) - self.off(side)) / self.P["Ts"]).astype(np.int64)

    def setting(self, side: str, k) -> np.ndarray:
        """The setting bit (0: a or b; 1: a′ or b′) of slot k; fixed settings: always 0."""
        k = np.asarray(k, np.int64)
        if self.P["switch"] != "random":
            return np.zeros(k.shape, np.int8)
        return self.bits[side].get(np.maximum(k, 0))

    def angle_of(self, side: str, s, t) -> np.ndarray:
        """The analyser angle of setting s in force at time t (the angles change only by the experimenter's hand)."""
        s = np.asarray(s)
        t = np.asarray(t, float)
        ts = np.array([x[0] for x in self.angle_log])
        j = np.searchsorted(ts, t, side="right") - 1
        names = ("a", "a2") if side == "A" else ("b", "b2")
        tab = np.array([[x[1][names[0]], x[1][names[1]]] for x in self.angle_log])
        return tab[np.maximum(j, 0), s.astype(np.int64)]

    def choice_time(self, side: str, k) -> np.ndarray:
        """When the setting of slot k was chosen: τ before the slot starts (random), or when it was set (fixed)."""
        k = np.asarray(k, np.int64)
        if self.P["switch"] == "random":
            return self.off(side) + k * self.P["Ts"] - self.P["tau"]
        return np.full(k.shape, self.t_set[side][0], float)

    def detector(self, side: str) -> PD.Detector:
        P = self.P
        return PD.Detector(eta=P["eta_A"] if side == "A" else P["eta_B"], dark_rate=P["dark"], dead_time=P["dead"],
                           jitter_sigma=0.0)

    # --- live changes ---
    def change(self, new: dict, now: float):
        """A change of the set-up at ``now``: new angles from now on, the rate (a new block of the memoryless stream),
        the mode of the choice, τ, the window."""
        old = self.P
        self.P = dict(new)
        if any(old[k] != new[k] for k in ("a_deg", "a2_deg", "b_deg", "b2_deg")):
            self.angle_log.append((now, self.angles()))
        if old["rate"] != new["rate"]:
            self.em.set_rate(new["rate"], now)
        if old["switch"] != new["switch"]:
            self.t_set = {"A": (now, -new["L_A"]), "B": (now, new["L_B"])}
        if old["a_deg"] != new["a_deg"]:
            self.t_set["A"] = (now, -new["L_A"])
        if old["b_deg"] != new["b_deg"]:
            self.t_set["B"] = (now, new["L_B"])

    # --- one step ---
    def step(self, t_target: float, store: Store, protect) -> dict:
        """Advance to t_target: emissions, arrivals with their ports, detections, coincidences, closed trials.
        Returns what happened in this step (the new coincidences and the latest tags, for the run's messages)."""
        t_lo, t_hi = self.t_lo, float(np.nextafter(t_target, math.inf))
        P, law = self.P, self.law
        te = self.em.until(t_hi)
        n = len(te)
        if n:
            ids = np.arange(self.next_id, self.next_id + n, dtype=np.int64)
            self.next_id += n
            self.counts["emitted"] += n
            new = {"te": te, "tA": te + P["L_A"] / self.v, "tB": te + P["L_B"] / self.v, "id": ids,
                   "pA": np.full(n, -2, np.int8), "pB": np.full(n, -2, np.int8), "aA": np.full(n, np.nan),
                   "aB": np.full(n, np.nan)}
            for k in self.fl:
                self.fl[k] = np.concatenate([self.fl[k], new[k]])
        self._arrivals(t_hi)
        tags = {s: self._detect(s, t_lo, t_hi) for s in "AB"}
        f = self.fl
        done = (f["pA"] != -2) & (f["pB"] != -2) & (f["tA"] < t_hi) & (f["tB"] < t_hi)
        if np.any(done):  # pairs whose both particles have arrived leave the flight
            for k in f:
                f[k] = f[k][~done]
        out = self._coincidences(tags, t_hi, store, protect)
        for s in "AB":
            self.open[s] = {k: np.concatenate([self.open[s][k], tags[s][k]]) for k in tags[s]}
        self._close_trials(t_hi, store)
        self.t_lo = t_hi
        out["tags"] = tags
        return out

    def _arrivals(self, t_hi: float):
        """The ports of the particles that reach their stations before t_hi: the setting of the slot of the arrival,
        the law's outcome probabilities at those angles (quantum: the first particle by the reduced state, its partner
        conditioned on it; the local models need both at once, L_A = L_B)."""
        f, law = self.fl, self.law
        for side, other in (("A", "B"), ("B", "A")):
            due = (f["p" + side] == -2) & (f["t" + side] < t_hi)
            if not np.any(due):
                continue
            idx = np.flatnonzero(due)
            t = f["t" + side][idx]
            s = self.setting(side, self.slot_of(side, t))
            f["a" + side][idx] = self.angle_of(side, s, t)
            partner_done = f["p" + other][idx] != -2
            together = (~partner_done) & (f["t" + other][idx] < t_hi)
            if law.law != "quantum" or np.any(together):
                # both particles arrive in this step: their ports together, at both settings
                j = idx[together] if law.law == "quantum" else idx
                to = f["t" + other][j]
                so = self.setting(other, self.slot_of(other, to))
                f["a" + other][j] = self.angle_of(other, so, to)
                aS, aO = f["a" + side][j], f["a" + other][j]
                pS = np.empty(len(j), np.int8)
                pO = np.empty(len(j), np.int8)
                for x in np.unique(aS):
                    for y in np.unique(aO):
                        m = (aS == x) & (aO == y)
                        if np.any(m):
                            a, b = (x, y) if side == "A" else (y, x)
                            iA, iB = law.sample(float(a), float(b), int(m.sum()), self.rng)
                            pS[m], pO[m] = (iA, iB) if side == "A" else (iB, iA)
                f["p" + side][j], f["p" + other][j] = pS, pO
                if law.law != "quantum":
                    continue
            first = idx[~partner_done & ~together]
            if len(first):
                for x in np.unique(f["a" + side][first]):
                    m = f["a" + side][first] == x
                    f["p" + side][first[m]] = law.sample_first(side, float(x), int(m.sum()), self.rng)
            second = idx[partner_done]
            if len(second):
                for x in np.unique(f["a" + other][second]):
                    for y in np.unique(f["a" + side][second]):
                        m = (f["a" + other][second] == x) & (f["a" + side][second] == y)
                        if np.any(m):
                            jj = second[m]
                            f["p" + side][jj] = law.sample_second(side, float(x), float(y), f["p" + other][jj],
                                                                  self.rng)

    def _detect(self, side: str, t_lo: float, t_hi: float) -> dict:
        """The detectors of a station in [t_lo, t_hi): the particles that arrived at each port, the engine's detector
        (efficiency, dark and background counts, dead time) from the end of its last dead time, the recorded times
        jittered; each tag knows its pair (an arrival time is recorded unchanged) or −1 (a dark or background
        count)."""
        f, P = self.fl, self.P
        t_arr = f["t" + side]
        arrived = (t_arr >= t_lo) & (t_arr < t_hi) & (f["p" + side] != -2)
        self.counts["arrived"] += int(np.sum(arrived))
        self.counts["lost"] += int(np.sum(arrived & (f["p" + side] == -1)))
        det = self.detector(side)
        parts = []
        for i in (0, 1):
            m = arrived & (f["p" + side] == i)
            order = np.argsort(t_arr[m], kind="stable")
            at, aid, ate = t_arr[m][order], f["id"][m][order], f["te"][m][order]
            t0 = max(t_lo, self.dead_until[(side, i)])
            raw = PD.detect(at, det, t0, t_hi, self.rng) if t0 < t_hi else np.zeros(0)
            if len(raw):
                self.dead_until[(side, i)] = float(raw[-1]) + P["dead"]
            j = np.minimum(np.searchsorted(at, raw), max(len(at) - 1, 0))
            hit = (len(at) > 0) & (at[j] == raw) if len(at) else np.zeros(len(raw), bool)
            tid = np.where(hit, aid[j] if len(at) else -1, -1).astype(np.int64)
            tte = np.where(hit, ate[j] if len(at) else np.nan, np.nan)
            tag = raw + self.rng.normal(0.0, P["sigma"], len(raw)) if P["sigma"] > 0 else raw.copy()
            parts.append((tag, np.full(len(raw), i, np.int8), tid, tte))
        t = np.concatenate([p[0] for p in parts])
        o = np.argsort(t, kind="stable")
        tg = {"t": t[o], "det": np.concatenate([p[1] for p in parts])[o], "id": np.concatenate([p[2] for p in parts])[o],
              "te": np.concatenate([p[3] for p in parts])[o]}
        tg["c"] = tg["t"] - self.off(side)
        tg["k"] = np.floor(tg["c"] / P["Ts"]).astype(np.int64)
        keep = tg["k"] >= 0  # before the station's first slot its clock has not started
        tg = {k: v[keep] for k, v in tg.items()}
        tg["s"] = self.setting(side, tg["k"])
        tg["al"] = self.angle_of(side, tg["s"], tg["t"])
        tg["tc"] = self.choice_time(side, tg["k"])
        tg["xc"] = np.full(len(tg["t"]), -P["L_A"] if side == "A" else P["L_B"])
        return tg

    def _coincidences(self, tags: dict, t_hi: float, store: Store, protect) -> dict:
        """Every pair of tags (A, B) within the window, |c_B − c_A| ≤ w/2 on the delay-compensated times c, that
        involves a tag of this step (the tags of the previous steps' tail were matched there): the same rule as
        ``photodetector.coincidences`` (every pair counted), enumerated."""
        P = self.P
        w = P["w"]
        cat = {}
        for s in "AB":
            tl, nw = self.tail[s], tags[s]
            cat[s] = {k: np.concatenate([tl[k], nw[k]]) for k in nw}
            cat[s]["new"] = np.concatenate([np.zeros(len(tl["t"]), bool), np.ones(len(nw["t"]), bool)])
        A, B = cat["A"], cat["B"]
        lo = np.searchsorted(B["c"], A["c"] - 0.5 * w, side="left")
        hi = np.searchsorted(B["c"], A["c"] + 0.5 * w, side="right")
        cnt = hi - lo
        ia = np.repeat(np.arange(len(A["c"])), cnt)
        ib = (np.repeat(lo - np.cumsum(np.concatenate([[0], cnt[:-1]])), cnt) + np.arange(int(cnt.sum()))) \
            if len(ia) else np.zeros(0, np.int64)
        keep = A["new"][ia] | B["new"][ib]
        ia, ib = ia[keep], ib[keep]
        # the pairs whose both particles were detected (any time difference: the window's share of them)
        both = np.intersect1d(A["id"][(A["id"] >= 0)], B["id"][(B["id"] >= 0)])
        old_both = np.intersect1d(self.tail["A"]["id"][self.tail["A"]["id"] >= 0],
                                  self.tail["B"]["id"][self.tail["B"]["id"] >= 0])
        self.counts["both"] += len(both) - len(old_both)
        for s in "AB":  # the tail for the next step: the latest tags in compensated time
            m = cat[s]["c"] >= t_hi - self.off(s) - TAIL_S
            self.tail[s] = {k: v[m] for k, v in cat[s].items() if k != "new"}
        out = {"n": len(ia)}
        if not len(ia):
            return out
        true = (A["id"][ia] == B["id"][ib]) & (A["id"][ia] >= 0)
        idx = (2 * A["det"][ia] + B["det"][ib]).astype(np.int64)
        store.add_coinc(A["al"][ia], B["al"][ib], idx, true, protect)
        c = self.c
        chA = np.stack([A["tc"][ia], A["xc"][ia]], axis=1)
        chB = np.stack([B["tc"][ib], B["xc"][ib]], axis=1)
        detA = np.stack([A["t"][ia], np.full(len(ia), -P["L_A"])], axis=1)
        detB = np.stack([B["t"][ib], np.full(len(ia), P["L_B"])], axis=1)
        sp = K.SPACELIKE
        fl = np.where(true, F_TRUE, 0).astype(np.uint8)
        fl |= np.where(np.atleast_1d(K.relation(chA, detB, c)) == sp, F_LOC_A, 0).astype(np.uint8)
        fl |= np.where(np.atleast_1d(K.relation(chB, detA, c)) == sp, F_LOC_B, 0).astype(np.uint8)
        te = np.where(true, A["te"][ia], np.nan)
        em = np.stack([np.nan_to_num(te), np.zeros(len(ia))], axis=1)
        fA = np.atleast_1d(K.relation(chA, em, c)) == sp
        fB = np.atleast_1d(K.relation(chB, em, c)) == sp
        fl |= np.where(true & fA, F_FREE_A, 0).astype(np.uint8)
        fl |= np.where(true & fB, F_FREE_B, 0).astype(np.uint8)
        order = np.argsort(np.maximum(A["t"][ia], B["t"][ib]), kind="stable")
        out.update({"tA": A["t"][ia][order], "tB": B["t"][ib][order], "te": te[order], "id": A["id"][ia][order],
                    "sA": A["s"][ia][order], "sB": B["s"][ib][order], "oA": (1 - 2 * A["det"][ia][order]).astype(np.int8),
                    "oB": (1 - 2 * B["det"][ib][order]).astype(np.int8), "alA": A["al"][ia][order],
                    "alB": B["al"][ib][order], "tcA": A["tc"][ia][order], "tcB": B["tc"][ib][order],
                    "fl": fl[order], "true": true[order]})
        return out

    def _close_trials(self, t_hi: float, store: Store):
        """The trials (slot indices) whose slots have ended at both stations, with a margin for the jitter (10 σ):
        each station's outcome («+», «−», «0», «+−») from the tags in its slot, the singles of each detector, the time
        of each angle; tallied per pair of angles (by integer codes: the angle-log entry and the setting bit of each
        station)."""
        P = self.P
        margin = 10.0 * P["sigma"] + 1e-12
        k_end = int(math.floor((t_hi - margin - max(self.off("A"), self.off("B"))) / P["Ts"]))  # trials < k_end closed
        k0 = self.next_trial
        if k_end <= k0:
            return
        ks = np.arange(k0, k_end, dtype=np.int64)
        n = len(ks)
        log_t = np.array([x[0] for x in self.angle_log])
        names = {"A": ("a", "a2"), "B": ("b", "b2")}
        codes, outc = {}, {}
        for s in "AB":
            op = self.open[s]
            m = op["k"] < k_end
            ok = m & (op["k"] >= k0)  # (a tag of a closed trial would need a jitter beyond the margin)
            kk, dd = op["k"][ok] - k0, op["det"][ok].astype(np.int64)
            mask = np.zeros(n, np.int64)
            np.bitwise_or.at(mask, kk, 1 << dd)
            outc[s] = CODE_OF[mask]
            j = np.maximum(np.searchsorted(log_t, self.off(s) + ks * P["Ts"], side="right") - 1, 0)
            codes[s] = 2 * j + self.setting(s, ks).astype(np.int64)
            M = 2 * len(self.angle_log)
            angle = lambda c, s=s: float(self.angle_log[c // 2][1][names[s][c % 2]])  # noqa: E731
            for c, cnt in enumerate(np.bincount(codes[s], minlength=M)):
                if cnt:
                    store.add_time(s, np.array([angle(c)]), P["Ts"] * float(cnt))
            if len(kk):
                sg = np.bincount(codes[s][kk] * 2 + dd, minlength=2 * M).reshape(M, 2)
                for c in np.flatnonzero(sg.sum(axis=1)):
                    store.add_singles(s, np.array([angle(int(c)), angle(int(c))]), np.array([0, 1]), sg[c])
            self.open[s] = {k: v[~m] for k, v in op.items()}
        M = 2 * len(self.angle_log)
        pc = codes["A"] * M + codes["B"]
        tab = np.bincount(pc * 16 + outc["A"] * 4 + outc["B"], minlength=M * M * 16).reshape(M * M, 4, 4)
        for c in np.flatnonzero(tab.reshape(M * M, 16).sum(axis=1)):
            cA, cB = divmod(int(c), M)
            a = float(self.angle_log[cA // 2][1][names["A"][cA % 2]])
            b = float(self.angle_log[cB // 2][1][names["B"][cB % 2]])
            store._cell(store.slots, _key(a, b), (4, 4))[:] += tab[c]
        self.next_trial = k_end
        n_show = 48
        sl = slice(max(0, n - n_show), None)
        rec = np.stack([ks[sl].astype(float), (codes["A"][sl] % 2).astype(float), (codes["B"][sl] % 2).astype(float),
                        outc["A"][sl].astype(float), outc["B"][sl].astype(float), np.zeros(len(ks[sl]))], axis=1)
        self.recent_slots = np.concatenate([self.recent_slots, rec])[-n_show:]

    def in_flight(self, limit: int = 120) -> np.ndarray:
        """(k, 4): the latest pairs in flight: emission time, arrival at A, arrival at B, pair id."""
        f = self.fl
        k = min(limit, len(f["te"]))
        sl = slice(len(f["te"]) - k, None)
        return np.stack([f["te"][sl], f["tA"][sl], f["tB"][sl], f["id"][sl].astype(float)], axis=1) if k \
            else np.zeros((0, 4))

    @property
    def n_flight(self) -> int:
        return len(self.fl["te"])

    def next_time(self) -> float:
        c = [self.em.next_time()]
        f = self.fl
        for s in "AB":
            m = f["p" + s] == -2
            if np.any(m):
                c.append(float(f["t" + s][m].min()))
        return min(c)


def herald_add(acc: dict, both: int, s_a: int, s_b: int, p_ab: float, p_a: float, p_b: float):
    """Add one sample of trials of one pair of angles to Klyshko's heralding sums ``acc`` (``Store.herald``): side A's
    heralding C/S_B, side B's C/S_A, with the expectation of C given the singles and its binomial variance from the
    engine's probabilities of the trials (h_A = P(AB)/P(B), h_B = P(AB)/P(A))."""
    for side, s_other, p_other in (("A", s_b, p_b), ("B", s_a, p_a)):
        h = p_ab / p_other if p_other > 0 else 0.0
        acc[side] += np.array([both, s_other, s_other * h, s_other * h * (1.0 - h)])


# --- the counting by slots (part 4 of the lab) ----------------------------------------------------------------------
class Slots:
    """The counting of many slots at once (EX2 design §4.7, «Statistics of long runs»): the trials whose slots end in
    a step are split among the setting pairs (each station's fair bit per slot: a multinomial of ¼ each; fixed
    settings: all at (a, b)); for each setting pair the trials' outcome counts are drawn from the engine's exact
    multinomial (``bell_stats.sample_counts`` of ``Law.slot_table``: η, dark and background clicks, a Poisson number
    of pairs per slot), the coincidences and the singles from Poisson laws of the engine's rates over the time of that
    setting pair (``photodetector.coincidence_rates``: true and accidental separately, so the run knows its own
    accidentals). The slots are independent trials when (t_d + 5σ)/T_s ≪ 1 (the world refuses this mode otherwise).
    The two draws are each exact in distribution; that the same clicks make a slot's outcome and a coincidence is not
    modelled here (it is in the time stream). ``N_TIME`` slots before the end of each step are simulated in time
    (``photodetector.pair_slots``, its own generator: Poisson emissions, the ports by the law, each detector's
    efficiency, dark counts, dead time and jitter, the clicks binned into the slots): a separate sample of the same
    process, not added to the counts. Its outcome tables against the engine's slot probabilities are the run's
    independent check of the counting by slots (review R2-W F2: the counts themselves are drawn from those
    probabilities); its last ``N_SHOW`` slots are shown."""

    N_SHOW = 40
    N_TIME = 400_000  # EX2b §2.6: 4·10⁵ per step (10⁵ before), for the heralding statistic's power (STATUS V53 (aj))

    def __init__(self, law: Law, P: dict, rng, seed: tuple[int, int], v: float):
        self.law, self.rng, self.v = law, rng, float(v)
        self.P = dict(P)
        ss = np.random.SeedSequence([*(int(x) for x in seed), 38])
        self.g_show = np.random.default_rng(ss.spawn(1)[0])
        self.k_done = 0
        self.counts = dict(emitted=0, arrived=0, lost=0, both=0)
        self.t_set = {"A": (0.0, -P["L_A"]), "B": (0.0, P["L_B"])}
        self.recent_slots = np.zeros((0, 6))

    def angles(self) -> dict:
        P = self.P
        return {"a": P["a_deg"], "a2": P["a2_deg"], "b": P["b_deg"], "b2": P["b2_deg"]}

    def change(self, new: dict, now: float):
        old, self.P = self.P, dict(new)
        if old["switch"] != new["switch"]:
            self.t_set = {"A": (now, -new["L_A"]), "B": (now, new["L_B"])}

    def detectors(self, side: str, jitter: bool = True) -> PD.Detector:
        P = self.P
        return PD.Detector(eta=P["eta_A"] if side == "A" else P["eta_B"], dark_rate=P["dark"], dead_time=P["dead"],
                           jitter_sigma=P["sigma"] if jitter else 0.0)

    def step(self, t_target: float, store: Store) -> dict:
        P, law = self.P, self.law
        Ts = P["Ts"]
        k_end = int(math.floor((t_target - max(P["L_A"], P["L_B"]) / self.v) / Ts + 1e-9))
        n = k_end - self.k_done
        out = {"coinc": 0, "true": 0, "shown": None}
        if n <= 0:
            return out
        self.counts["emitted"] += int(self.rng.poisson(P["rate"] * n * Ts))
        if P["switch"] == "random":
            split = self.rng.multinomial(n, [0.25] * 4).reshape(2, 2)
        else:
            split = np.array([[n, 0], [0, 0]])
        names = (("a", "a2"), ("b", "b2"))
        ang = self.angles()
        pd = PD.dark_click_probability(P["dark"], Ts)
        mu = P["rate"] * Ts
        dA, dB = self.detectors("A"), self.detectors("B")
        for sA in (0, 1):
            for sB in (0, 1):
                ns = int(split[sA, sB])
                if ns == 0:
                    continue
                a, b = ang[names[0][sA]], ang[names[1][sB]]
                tab = BS.sample_counts(law.slot_table(a, b, P["eta_A"], P["eta_B"], pd, pd, mu), ns, self.rng)
                key = _key(a, b)
                cell = store._cell(store.slots, key, (4, 4))
                cell += tab
                T_ = ns * Ts
                r = PD.coincidence_rates(P["rate"], law.port_table(a, b), [dA, dA], [dB, dB], P["w"])
                true = self.rng.poisson(r["true"][:2, :2].ravel() * T_)
                acc = self.rng.poisson(r["accidental"].ravel() * T_)
                store._cell(store.coinc, key, 4)[:] += true + acc
                store._cell(store.acc, key, 4)[:] += acc
                out["coinc"] += int(np.sum(true + acc))
                out["true"] += int(np.sum(true))
                store.add_singles("A", np.array([a, a]), np.array([0, 1]), self.rng.poisson(r["singles_a"] * T_))
                store.add_singles("B", np.array([b, b]), np.array([0, 1]), self.rng.poisson(r["singles_b"] * T_))
                store.add_time("A", np.array([a]), T_)
                store.add_time("B", np.array([b]), T_)
        self.k_done = k_end
        out["shown"] = self._in_time(k_end, store)
        return out

    def _in_time(self, k_end: int, store: Store) -> np.ndarray:
        """``N_TIME`` trials ending at slot k_end simulated in time, their outcome tables added to ``store.timed`` and
        the engine's slot probabilities times their numbers to ``store.timed_exp`` (per pair of angles); the last
        ``N_SHOW`` returned for the view: (k, setting A, setting B, outcome A, outcome B, clicks of pairs)."""
        P, law = self.P, self.law
        m = self.N_TIME
        g = self.g_show
        if P["switch"] == "random":
            sa, sb = g.integers(0, 2, m), g.integers(0, 2, m)
        else:
            sa, sb = np.zeros(m, np.int64), np.zeros(m, np.int64)
        ang = self.angles()
        A, B = (ang["a"], ang["a2"]), (ang["b"], ang["b2"])
        ports = [[law.port_table(A[x], B[y]) for y in (0, 1)] for x in (0, 1)]
        dA, dB = self.detectors("A"), self.detectors("B")
        t0 = (k_end - m) * P["Ts"]
        (ca, cb), _tags = PD.pair_slots(m, P["Ts"], P["rate"], ports, sa, sb, [dA, dA], [dB, dB], g, t0=t0)
        oA = CODE_OF[ca[0].astype(np.int64) | (ca[1].astype(np.int64) << 1)]
        oB = CODE_OF[cb[0].astype(np.int64) | (cb[1].astype(np.int64) << 1)]
        pd = PD.dark_click_probability(P["dark"], P["Ts"])
        mu = P["rate"] * P["Ts"]
        for x in (0, 1):
            for y in (0, 1):
                sel = (sa == x) & (sb == y)
                n = int(sel.sum())
                if not n:
                    continue
                key = _key(A[x], B[y])
                np.add.at(store._cell(store.timed, key, (4, 4)), (oA[sel], oB[sel]), 1)
                if key not in store.timed_exp:
                    store.timed_exp[key] = np.zeros((4, 4))
                tab = law.slot_table(A[x], B[y], P["eta_A"], P["eta_B"], pd, pd, mu)
                store.timed_exp[key] += n * tab
                # a station "clicks" in a trial when any of its detectors does (outcomes +, −, ±: indices 0, 1, 3)
                any_a, any_b = oA[sel] != 2, oB[sel] != 2
                pa, pb = 1.0 - tab[2, :].sum(), 1.0 - tab[:, 2].sum()
                pab = 1.0 - tab[2, :].sum() - tab[:, 2].sum() + tab[2, 2]
                herald_add(store.herald, int(np.sum(any_a & any_b)), int(any_a.sum()), int(any_b.sum()), pab, pa, pb)
        k = self.N_SHOW
        rec = np.stack([np.arange(k_end - k, k_end, dtype=float), sa[-k:].astype(float), sb[-k:].astype(float),
                        oA[-k:].astype(float), oB[-k:].astype(float), np.zeros(k)], axis=1)
        self.recent_slots = rec
        return rec

    def in_flight(self, limit: int = 120) -> np.ndarray:
        return np.zeros((0, 4))

    @property
    def n_flight(self) -> int:
        return 0

    def next_time(self):
        return None


# --- the pulsed trials of the loophole-free tests (part 5 of the lab; EX2b design §2.6) ------------------------------
PULSED_SOURCE = {"vienna": "vienna_2015", "nist": "nist_2015"}
#: each party's excess predictability of the settings as the papers used it in their p-values: Giustina et al.,
#: supplement (S8)–(S17), ε = 2.4·10⁻⁴ (r = 8.000 001 382); Shalm et al., Table I's adjusted p-values, ε = 3·10⁻³
PULSED_EPS = {"vienna": 2.4e-4, "nist": 3e-3}
#: Giustina et al.'s failure probability of the settings' bound q_f and its streak rule s (supplement (S15)–(S17))
HOEFFDING_FAIL = {"vienna": (4e-9, 10 ** 6)}
#: where in its trial a pump pulse peaks: not in the texts read; Vienna's 12 ns pulse at the middle of its 1 µs trial
#: (a trigger then blinds the digitizer for the next two trials: 0.5 + 2.176 µs < 3 µs), Boulder's first pulse slot
#: 100 ns into its 10.09 µs trial
PULSE_OFFSET = {"vienna": 0.5e-6, "nist": 100e-9}
SPCM = PD.DEVICES["spcm_nir_800_13"]
TES = PD.DEVICES["tes_vienna_2015"]


def pulsed_stop(setup: str, n_pulses: int) -> int:
    """The number N_χ of contributing trials at which a set-up's analysis stops, as published: Shalm et al.'s Table I
    (chosen before the data were analysed), Giustina et al.'s evaluated block (the sum of its four counts, (S3)–(S6))."""
    src = PD.SOURCES[PULSED_SOURCE[setup]]
    if setup == "vienna":
        return int(sum(src["counts"]))
    return int(src["table_1"][int(n_pulses)][1])


def spcm_stations() -> tuple:
    """The Excelitas SPCM-NIR in place of Vienna's TES (way 26): each station's system efficiency η_TES·0.68/0.95 (the
    TES's ≥ 0.95 replaced by the SPCM's 0.68 at 800 nm, the rest of the chain kept), the SPCM's 250 dark counts per
    second, its dead time and jitter."""
    d = SPCM["detector"]
    swap = d.eta / TES["detector"].eta
    return tuple(PD.Detector(eta=s.eta * swap, dark_rate=d.dark_rate, dead_time=d.dead_time, jitter_sigma=d.jitter_sigma)
                 for s in (TES["stations"]["A"], TES["stations"]["B"]))


def _contrib(tables) -> tuple:
    """The four contributing probabilities of J's terms (++ a1b1, +0 a1b2, 0+ a2b1, ++ a2b2) of 2 × 2 tables."""
    return (float(tables[0][0][0, 0]), float(tables[0][1][0, 1]), float(tables[1][0][1, 0]), float(tables[1][1][0, 0]))


@functools.lru_cache(maxsize=None)
def pulsed_windows(setup: str, window: str):
    """The windows (w_A, w_B) in s of a choice of part 5, or None (the whole trial): "published" (Boulder 625 and 781
    ps; Vienna none), "x3" and "third" (three times and a third of the published ones; at Vienna only a third of the
    1 µs trial), "spacing" (Boulder's pulse spacing, 12.6 ns)."""
    src = PD.SOURCES[PULSED_SOURCE[setup]]
    if setup == "vienna":
        if window == "published":
            return None
        if window == "third":
            return (src["trial"] / 3.0,) * 2
        raise ValueError(T("Vienna's trial has no window {w}", w=window))
    w = src["windows"]
    return {"published": tuple(w), "x3": (3 * w[0], 3 * w[1]), "third": (w[0] / 3, w[1] / 3),
            "spacing": (src["pulse_period"],) * 2}[window]


def pulsed_setup(setup: str, detector: str, n_pulses: int, state: str, law: str, window: str) -> dict:
    """One set-up of part 5, all from the engine: ``setup`` "vienna" | "nist" (``photodetector.SOURCES``), ``detector``
    "published" (the measured stations of ``DEVICES``) | "spcm" (Vienna only, ``spcm_stations``), the aggregated pulses,
    ``state`` "published" | "max" (|Φ+⟩ of the source's visibility at the angles that maximise J for these devices,
    ``bell_stats.best_j``), ``law`` "quantum" | "gg" (Gisin and Gisin's local model at the published settings,
    ``bell_stats.gisin_slot_table`` with one detector per station), the window (``pulsed_windows``). The pair probability is the one derived from
    the published singles (``bell_stats.pairs_from_singles``). Returns the trial's outcome tables (2 × 2, "+", "0") in
    J's order, the stations, windows, efficiencies (with the window's share), backgrounds, μ, J, the contributing
    probability p_χ of a trial with fair setting bits and Shalm's success fraction f, the settings (degrees from H),
    the port tables of one pair for the time stream, the stop N_χ and the invalid fraction of Vienna's digitizers."""
    key = PULSED_SOURCE[setup]
    src = PD.SOURCES[key]
    stations = spcm_stations() if detector == "spcm" else (PD.DEVICES[src["device"]]["stations"]["A"],
                                                          PD.DEVICES[src["device"]]["stations"]["B"])
    windows = pulsed_windows(setup, window)
    base = BS.source_trial(key, n_pulses, windows=windows, stations=stations)
    rho, ang = base["rho"], base["settings"]
    if state == "max":
        rho = Q.werner(Q.PHI_PLUS, src["visibility"])
        ang = tuple(float(x) for x in BS.best_j(rho, *base["eta"], *base["p_bg"], base["mu"], starts=4,
                                                x0=(0.0, math.pi / 4, math.pi / 8, 3 * math.pi / 8))[1])
    deg = tuple(math.degrees(x) for x in ang)
    if law == "gg":
        lw = Law("photon", "gg")
        ports = [[lw.port_table(deg[i], deg[2 + j]) for j in (0, 1)] for i in (0, 1)]
        tables = [[BS.gisin_slot_table(ports[i][j], *base["eta"], *base["p_bg"], base["mu"], n_detectors=(1, 1))
                   for j in (0, 1)] for i in (0, 1)]
    else:
        r = BS.source_trial(key, n_pulses, windows=windows, stations=stations, state=rho, settings=ang)
        tables = r["tables"]
        ports = [[Q.joint_probabilities(rho, Q.polarizer_projectors(ang[i]), Q.polarizer_projectors(ang[2 + j]))
                  for j in (0, 1)] for i in (0, 1)]
    tables = [[np.asarray(t, float) for t in row] for row in tables]
    c = _contrib(tables)
    p_chi = sum(c) / 4.0
    f_inv = 0.0
    if setup == "vienna" and detector == "published":
        # the digitizers' triggers: the photons' (one detector per station, the trial table averaged over the fair
        # setting pairs; a pair seen at both stations invalidates the same trials) at the pulse's time in the trial
        # (PULSE_OFFSET, not in the texts), and the noise triggers the supplement mentions, their probability taken
        # from the published count of invalid trials with the published singles (a consistency value, not a
        # prediction; ``pulsed_noise_triggers``)
        avg = sum(t for row in tables for t in row) / 4.0
        q = pulsed_noise_triggers()
        f_inv = PD.invalid_trials(avg, TES["blind_time"], src["trial"], PULSE_OFFSET["vienna"], (q / 2, q / 2))
    return {"setup": setup, "key": key, "detector": detector, "n_pulses": int(n_pulses), "state": state, "law": law,
            "window": window, "stations": stations, "windows": windows, "rho": rho,
            "settings_rad": ang, "settings_deg": deg, "ports": ports, "tables": tables, "eta": base["eta"],
            "p_bg": base["p_bg"], "mu": base["mu"], "J": BS.j_value(tables), "p_chi": p_chi,
            "f": c[0] / (4.0 * p_chi) if p_chi > 0 else 0.0, "trial": float(src["trial"]),
            "rate": 1.0 / float(src["trial"]), "stop": pulsed_stop(setup, n_pulses), "f_invalid": f_inv,
            "eps": PULSED_EPS[setup]}


@functools.lru_cache(maxsize=None)
def pulsed_noise_triggers() -> float:
    """Vienna's noise triggers per trial (both digitizers together) that, with the photons' triggers of the published
    singles (S18) and counts (S3)–(S6) at ``PULSE_OFFSET``, give the published 7 848 298 invalid trials of
    3 510 632 448 (``photodetector.invalid_trials``; 3.67·10⁻⁴; E37P's consistency check)."""
    from scipy import optimize  # noqa: PLC0415
    V = PD.SOURCES["vienna_2015"]
    sA, sB, n, c = V["singles"]["A"], V["singles"]["B"], V["trials_per_pair"], V["counts"]
    pp = {(0, 0): c[0] / n[(0, 0)], (1, 1): c[3] / n[(1, 1)], (0, 1): sA[(0, 1)] - c[1] / n[(0, 1)],
          (1, 0): sB[(1, 0)] - c[2] / n[(1, 0)]}
    tab = sum(np.array([[pp[k], sA[k] - pp[k]], [sB[k] - pp[k], 1 - sA[k] - sB[k] + pp[k]]]) for k in pp) / 4
    f_pub = 1 - V["valid_trials"] / V["laser_pulses"]
    return float(optimize.brentq(lambda x: PD.invalid_trials(tab, TES["blind_time"], V["trial"],
                                                             PULSE_OFFSET["vienna"], (x / 2, x / 2)) - f_pub,
                                 0.0, 1e-2, xtol=1e-12))


#: the contributing cells of the 16 outcomes of a trial with fair settings, flattened [sa][sb][oA][oB] (o: 0 "+",
#: 1 "0"): ++ at a1b1, +0 at a1b2, 0+ at a2b1, ++ at a2b2
CONTRIB = np.zeros(16, bool)
for _i in ((0, 0, 0, 0), (0, 1, 0, 1), (1, 0, 1, 0), (1, 1, 0, 0)):
    CONTRIB[np.ravel_multi_index(_i, (2, 2, 2, 2))] = True
SUCCESS = int(np.ravel_multi_index((0, 0, 0, 0), (2, 2, 2, 2)))


class Pulsed:
    """The counting of pulsed trials (part 5; EX2b design §2.6): per step, the source's trials of the step (1 MHz at
    Vienna, 79.3 MHz/800 at Boulder), Vienna's invalid trials removed (each binomially with the stationary invalid
    fraction of ``photodetector.invalid_trials``, as the published analysis removed them), the valid ones split among
    the four setting pairs by each station's fair bit and their outcomes drawn from the engine's exact trial tables
    (one multinomial over the 16 outcomes of a setting pair and an outcome pair). The analysis stops at the N_χ-th
    contributing trial, fixed in advance (``pulsed_stop``): in the step where it falls, the trials up to it are taken
    exactly (the positions of the step's contributing trials a uniformly random subset of its trials, so the stop is
    the N_χ-th of them; the outcomes before it a multivariate hypergeometric draw of the step's), and the counts stay
    as they are from then on. ``N_TIME`` trials per step are simulated in time (``photodetector.pulse_trials``: the
    pump pulses, Poisson pairs in each, the polarisers, each detector's efficiency, background, dead time and jitter,
    the windows; Vienna's digitizers flag their invalid trials, ``flag_invalid``): a separate sample of the same
    process, not added to the counts, against the engine's tables (the independent check) and its latest trials with
    a click shown."""

    N_SHOW = 40
    N_TIME = 400_000

    def __init__(self, S: dict, rng, seed: tuple[int, int]):
        self.S, self.rng = S, rng
        ss = np.random.SeedSequence([*(int(x) for x in seed), 39])
        self.g_time = np.random.default_rng(ss.spawn(1)[0])
        self.P16 = np.array([0.25 * S["tables"][i][j] for i in (0, 1) for j in (0, 1)]).ravel()
        self.P16 = self.P16 / self.P16.sum()
        self.counts = np.zeros(16, np.int64)      # the analysed valid trials' outcomes, [sa][sb][oA][oB]
        self.pulses = 0                           # the source's trials (laser pulses) so far
        self.invalid = 0
        self.stopped = False
        self.t_stop = None
        self.timed = np.zeros(16, np.int64)
        self.timed_exp = np.zeros(16)
        self.timed_n = 0
        self.herald = {s: np.zeros(4) for s in "AB"}
        self.recent_slots = np.zeros((0, 6))
        self.k_done = 0

    @property
    def n_valid(self) -> int:
        return int(self.counts.sum())

    def tables(self) -> list:
        """The analysed counts as four 2 × 2 tables in J's order."""
        c = self.counts.reshape(2, 2, 2, 2)
        return [[c[i, j] for j in (0, 1)] for i in (0, 1)]

    def n_chi(self) -> int:
        return int(self.counts[CONTRIB].sum())

    def step(self, t_target: float) -> dict:
        S, rng = self.S, self.rng
        out = {"stop": None, "shown": None}
        if self.stopped:
            return out
        k_end = int(math.floor(t_target * S["rate"] + 1e-9))
        n = k_end - self.pulses
        if n <= 0:
            return out
        n_inv = int(rng.binomial(n, S["f_invalid"])) if S["f_invalid"] > 0 else 0
        n_val = n - n_inv
        c = rng.multinomial(n_val, self.P16)
        need = S["stop"] - self.n_chi()
        C = int(c[CONTRIB].sum())
        if C >= need:
            # the stop falls in this step: the trials up to the need-th contributing one (positions uniformly random)
            pos = np.sort(rng.choice(n_val, C, replace=False))
            T_ = int(pos[need - 1]) + 1
            take = np.zeros(16, np.int64)
            take[CONTRIB] = rng.multivariate_hypergeometric(c[CONTRIB], need)
            take[~CONTRIB] = rng.multivariate_hypergeometric(c[~CONTRIB], T_ - need)
            # the laser pulses up to the stop: the T-th valid one among the step's pulses (invalid ones interleaved)
            if n_inv:
                bad = np.sort(rng.choice(n, n_inv, replace=False))
                # the index of the T-th valid pulse: the smallest k with k + 1 − (invalid ≤ k) = T
                lo, hi = T_ - 1, n - 1
                while lo < hi:
                    mid = (lo + hi) // 2
                    if mid + 1 - int(np.searchsorted(bad, mid, side="right")) >= T_:
                        hi = mid
                    else:
                        lo = mid + 1
                p_stop = lo + 1
                inv_used = int(np.searchsorted(bad, lo, side="right"))
            else:
                p_stop, inv_used = T_, 0
            self.counts += take
            self.invalid += inv_used
            self.t_stop = (self.pulses + p_stop) / S["rate"]
            self.pulses += p_stop
            self.stopped = True
            out["stop"] = self.t_stop
        else:
            self.counts += c
            self.invalid += n_inv
            self.pulses = k_end
        self.k_done = self.pulses
        out["shown"] = self._in_time()
        return out

    def _in_time(self) -> np.ndarray:
        """``N_TIME`` trials simulated in time (the module's docstring) added to ``timed`` with the heralding sums; the
        latest ``N_SHOW`` trials with a click returned for the view: (k, setting A, setting B, outcome A, outcome B, 0),
        the outcomes as the slots' codes (0 "+", 2 "0")."""
        S, g = self.S, self.g_time
        m = self.N_TIME
        src = PD.SOURCES[S["key"]]
        sa, sb = g.integers(0, 2, m), g.integers(0, 2, m)
        pulses = tuple(range(src["slots"]))
        agg = src["aggregates"][S["n_pulses"]]
        sig_p = (src["pulse_fwhm"] or 0.0) * PD.FWHM_TO_SIGMA
        dA, dB = S["stations"]
        t0 = self.k_done * S["trial"]
        (ca, cb), (ta, tb) = PD.pulse_trials(m, S["trial"], src["pulse_period"], S["ports"], sa, sb, dA, dB, g,
                                             mu=S["mu"] / (S["n_pulses"] if src["pairs_per"] == "pulse" else 1),
                                             pulses=pulses, aggregate=agg, windows=S["windows"] or (None, None),
                                             pulse_sigma=sig_p, offset=PULSE_OFFSET[S["setup"]], t0=t0)
        valid = np.ones(m, bool)
        if S["f_invalid"] > 0:
            valid = ~PD.flag_invalid(ta, tb, TES["blind_time"], S["trial"], m, t0, t0)
        oA, oB = (~ca).astype(np.int64), (~cb).astype(np.int64)  # 0 "+", 1 "0"
        idx = ((sa * 2 + sb) * 2 + oA) * 2 + oB
        self.timed += np.bincount(idx[valid], minlength=16)  # (expected: per setting pair below, its trials × table)
        self.timed_n += int(valid.sum())
        for i in (0, 1):
            for j in (0, 1):
                sel = valid & (sa == i) & (sb == j)
                t = S["tables"][i][j]
                self.timed_exp[(i * 2 + j) * 4:(i * 2 + j + 1) * 4] += int(sel.sum()) * t.ravel()
                pa, pb, pab = float(t[0].sum()), float(t[:, 0].sum()), float(t[0, 0])
                herald_add(self.herald, int(np.sum(ca[sel] & cb[sel])), int(ca[sel].sum()), int(cb[sel].sum()), pab,
                           pa, pb)
        k = np.flatnonzero(valid & (ca | cb))[-self.N_SHOW:]
        rec = np.stack([(self.k_done - m + k).astype(float), sa[k].astype(float), sb[k].astype(float),
                        (2 * oA[k]).astype(float), (2 * oB[k]).astype(float), np.zeros(len(k))], axis=1)
        self.recent_slots = rec
        return rec

    # the Stream/Slots interface the world's frame uses
    def in_flight(self, limit: int = 120) -> np.ndarray:
        return np.zeros((0, 4))

    @property
    def n_flight(self) -> int:
        return 0

    def next_time(self):
        return None

    def change(self, new: dict, now: float):
        pass
