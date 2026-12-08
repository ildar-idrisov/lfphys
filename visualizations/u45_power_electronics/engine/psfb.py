# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The phase-shifted full bridge of Infineon AN201709 «800 W ZVS phase shift full bridge evaluation board» (rev. 1.1,
2025-11-28; sha256 ede1029d2cf3bfd9…), as its printed values and its parts' data sheets give it (EX3 electricity design
§4.1; this world's README has the bench in full).

The circuit (AN201709 §2.1.1, Fig. 2–4, Fig. 84): the 400 V bus («Nominal input voltage: 400 V DC»); four primary
MOSFETs A, B (the leading leg) and C, D (the lagging leg), IPA60R280CFD7 (or IPP60R180P7 for comparison: the engine's
``circuit_devices``), each driven through AN201709's gate network (a pulse transformer's secondary at +12 V for its own
on-time, −12 V for its partner's, 0 V in the dead time; R7 2.7 Ω, the turn-on path R14 22 Ω, the turn-off path
BAT165 + R13 2.2 Ω in parallel with it, R41 10 kΩ gate–source); the transformer module's primary (the engine's
``an201709_transformer``: L_m 2.1 mH, L_lk 4.3 µH, 22 : 1 : 1, DCR on the primary) from the leading leg's midpoint
(terminal 10) to the clamp node (terminal 2), the resonant inductor (21 µH, «Inductor inductance 1–2 21 μH») from
the clamp node to the lagging leg's midpoint, and the clamp diodes D2, D3 (STTH3R06U, ``parts.clamp_diode``) from the
clamp node to the bus and from ground to it, as Fig. 84 wires them [error in earlier: the bench of 7eaa6d6 had no
clamps and the resonant inductor merged into the primary's leakage, so the secondary's ringing rang undamped with
both inductances and the off rectifier's drain reached 127–179 V on an 80 V part; review 2026-12-06 U1]; the
centre-tapped secondary
with a synchronous rectifier on each half (``parts.sr_parts``: 4 × BSC026N08NS5); the output choke (``parts.choke``:
6 turns on the High Flux 58930A2 with its DC-bias curve) from the centre tap to the output; the output capacitors
(AN201709 Table 1: «C7, C8, C9, C10, C11, C12 … 2200 uF … 16 V … Electrolytic», 13.2 mF; their part is not named, so
their ESR is that of the engine's nearest catalogued part, Nichicon UPW 2200 µF 35 V, at most 0.018 Ω at 100 kHz each:
a stated substitute) and the load, a resistor 12 V / I_out.

The modulation (AN201709 §4.1 «Voltage mode control»; Fig. 4): both legs at 100 kHz and 50 % duty less the dead time;
the lagging leg's edges ``shift`` after the leading leg's («Phase shift applied at 100% of load is approximately
3.66 µs and it becomes 3.30 µs at no load»): A and D conduct together from A's turn-on to D's turn-off (the power
transfer, phase 1), then C turns on softly (the lagging leg's transition: phases 2–4, freewheeling through A and C),
then A turns off and B on (the leading leg's transition, phases 5–7) and B–C transfer the next half period. The
synchronous rectifiers in AN201709's «mode 2» (§4.4.3: «active during both the power transfer and the recirculation
time, only skipping the power transfer of the opposite branch»): each turns off when the leading switch that starts the
opposite transfer turns off, and on one lagging-leg dead time after the lagging switch that ends it turns off (AN201709
sets these delays adaptively in its GUI; their values are not printed).

The operating point: AN201709's controller holds the output at 12 V; the bench finds the shift for which the
converter's periodic steady state has 12.000 V at its output (``steady_state``: Newton's method on the period map of
the slow states — the shift, the choke's current and the core's flux — with the bench's own transient as the map),
then records one period of that state.
"""

from __future__ import annotations

import math

import numpy as np

from lfphys.i18n import T
from lfphys.theories.approx import circuits as K
from lfphys.theories.models import circuit_devices as CD

from . import parts as P

F_SW = 100e3                 # «fsw = 100 KHz»
PERIOD = 1.0 / F_SW
HALF = PERIOD / 2
V_IN = 400.0                 # «Nominal input voltage: 400 V DC»
V_OUT = 12.0                 # «Output voltage: 12 V±4%»
I_FULL = 67.0                # «Max. output current/power: 67 A/800 W»
L_R = CD.DEVICES["an201709_resonant_inductor"]["L"]
GATE = {"V": 12.0, "R7": 2.7, "R_on": 22.0, "R_off": 2.2, "R_gs": 10e3}   # AN201709 Fig. 84
C_OUT = 6 * 2200e-6          # AN201709 Table 1: C7–C12, 2200 µF each
UPW_2200 = CD.UPW_PARTS["UPW1V222MHD"]
ESR_OUT = UPW_2200[5] / 6    # the substitute's impedance at 100 kHz (its ESR's bound), six in parallel
R_BUS = 0.01                 # Ω: the bus source's resistance (a stated choice: 0.01 Ω × the bridge's 2–4 A is 0.01 % of 400 V)
C_BUS = 470e-9 + 100e-9      # AN201709 Table 1: C14 470 nF 630 V (film), C15 100 nF 630 V (ceramic)
CLAMPS = True                # AN201709's clamp diodes D2, D3 (Fig. 84; review 2026-12-06 U1); False: the bench of 7eaa6d6
T_J = 25.0                   # °C: the sheets' typical curves (no self-heating; AN201709 states no junction temperature)
MOSFETS = {"cfd7": "ipa60r280cfd7", "p7": "ipp60r180p7"}
#: the published measurements this bench is checked against (AN201709 §5.1, Fig. 66 and 67; §4.1 note)
AN_ZVS = {"lagging_A": 16.0, "lagging_frac": 0.24, "leading_A": 60.0, "leading_frac": 0.89,
          "shift_full": 3.66e-6, "shift_none": 3.30e-6}


class Setup:
    """One set-up of the bench: the load (a fraction of 67 A), the dead time of both legs (s), the primary MOSFET
    («cfd7» or «p7») and the resonant inductor (True: 21 µH; False: none, the transformer's own leakage alone)."""

    def __init__(self, load: float, dead: float, device: str = "cfd7", lr: bool = True):
        self.load, self.dead, self.device, self.lr = float(load), float(dead), str(device), bool(lr)
        self.I_out = self.load * I_FULL
        self.R_load = V_OUT / self.I_out

    def key(self):
        return (self.load, self.dead, self.device, self.lr)


def _drive(own_on, own_off, partner_on, partner_off):
    """A gate's drive: +12 V over its own on-time, 0 V otherwise. AN201709's pulse transformer also gives −12 V over
    the partner's on-time; with it the engine's transient does not start (Newton diverges at the first step when a
    switch is in a gate's path and that gate is at −12 V: an engine item for STATUS), so the bench
    holds an off gate at 0 V (stated: the negative bias matters only against a turn-on induced by dv/dt, in hard
    switching)."""
    return P.Ramps(PERIOD, [(own_on, GATE["V"]), (own_off, 0.0)])


class Bench:
    """The circuit of a set-up at a shift (s). Unknown names: node voltages (bus, a, c, p, s1, ct, s2, o and the gate
    nodes), the engine's internal states (``TX.phi``: the module's core flux; ``LO.phi``: the choke's; ``LR.i``)."""

    def __init__(self, setup: Setup, shift: float):
        self.s, self.shift = setup, float(shift)
        dt = setup.dead
        th, sh = HALF, self.shift % PERIOD
        # the switches' on-windows (A, B leading; C, D lagging; the period starts with B's turn-off)
        self.windows = {"A": (dt, th), "B": (th + dt, PERIOD), "C": (sh + dt, sh + th), "D": (sh + th + dt, sh + PERIOD)}
        mk = CD.DEVICES[MOSFETS[setup.device]]["make"]
        c = K.Circuit()
        # the 400 V bus: a source through R_BUS (stiff: AN201709's bulk capacitor C13 220 µF holds the bus; its
        # ESR is not printed) and the film capacitors C14 470 nF + C15 100 nF at the bridge (ideal: no ESR printed)
        els = [K.VSource("VB", "bus", "0", K.DC(V_IN), r_out=R_BUS), K.Capacitor("CB", "bus", "0", C_BUS)]
        legs = {"A": ("bus", "a"), "B": ("a", "0"), "C": ("bus", "c"), "D": ("c", "0")}
        partner = {"A": "B", "B": "A", "C": "D", "D": "C"}
        for q, (d, s_) in legs.items():
            on, off = self.windows[q]
            pon, poff = self.windows[partner[q]]
            g = f"g{q}"
            els += [CD.as_element(mk(T_J), f"Q{q}", d, g, s_),
                    K.VSource(f"G{q}", f"x{q}", s_, _drive(on, off, pon, poff), r_out=GATE["R7"]),
                    P.GatePath(f"RG{q}", f"x{q}", g, GATE["R_on"], GATE["R_off"]),
                    K.Resistor(f"Rgs{q}", g, s_, GATE["R_gs"])]
        # the module (the engine's an201709_transformer: its leakage and DCR on the primary) and the resonant inductor
        # as AN201709's Fig. 84 wires them: the primary from the leading leg's midpoint a (terminal 10) to the clamp
        # node r (terminal 2), the resonant inductor (terminals 2–1) from r to the lagging leg's midpoint c, and the
        # clamp diodes D2, D3 (STTH3R06U: ``parts.clamp_diode``) from r to the bus and from ground to r. The printed
        # DCR of 1–10 (280 mΩ max., both windings in series) stays on the primary (its split is not printed; the
        # inductor's own share would damp the clamp's current). Without the resonant inductor (terminals 1–2
        # shorted) r is c and the clamps sit across the lagging leg's switches.
        # (CLAMPS False: the bench of 7eaa6d6, no clamps, the resonant inductor added to the primary's leakage, as two
        # inductors in series with no node between them must be)
        m = CD.AN201709_MODULE
        split = CLAMPS and setup.lr
        self.tx = CD.Transformer((m["n"], 1.0, 1.0), (m["DCR_1_10"], m["DCR_11_15"] / 2, m["DCR_11_15"] / 2),
                                 (m["L_lk"] + (L_R if setup.lr and not split else 0.0), 0.0, 0.0),
                                 L_m=m["L_m"] - m["L_lk"], title=T("AN201709 transformer module (measured values)"))
        r = "r" if split else "c"
        els.append(CD.as_element(self.tx, "TX", "a", r, "s1", "ct", "ct", "s2"))
        if split:
            els.append(K.Inductor("LR", "r", "c", L_R))
        if CLAMPS:
            els += [CD.as_element(P.clamp_diode(), "D2", r, "bus"), CD.as_element(P.clamp_diode(), "D3", "0", r)]
        self.clamp_node = r
        # the synchronous rectifiers (mode 2): SR1 (on s1) conducts in B–C's transfer, off in A–D's: off from B's
        # turn-off (t = 0) to D's turn-off + the dead time; SR2 the same half a period later
        a_on = 0.0
        sr1 = P.Ramps(PERIOD, [(a_on, 0.0), (self.windows["D"][1] % PERIOD + dt, 1.0)])
        sr2 = P.Ramps(PERIOD, [(th, 0.0), (self.windows["C"][1] % PERIOD + dt, 1.0)])
        self.sr_gates = [sr1, sr2]
        els += P.sr_parts("SR1", "s1", "0", sr1) + P.sr_parts("SR2", "s2", "0", sr2)
        lo, self.choke = P.choke("LO", "ct", "o")
        els += [lo, K.Capacitor("CO", "o", "0", C_OUT, esr=ESR_OUT), K.Resistor("RL", "o", "0", setup.R_load)]
        c.add(*els)
        c.compile()
        self.drives = [e.w for e in els if isinstance(e, K.VSource) and isinstance(e.w, P.Ramps)] + self.sr_gates
        self.c = c
        self.idx = {k: c.node(k) for k in ("o", "TX.phi", "LO.phi")}

    def initial(self, i_out: float, phi_m: float, x=None):
        """A state at t = 0 (just before the leading leg's transition): the given one, or the circuit's operating point
        at t = 0⁻ (B and D on, nothing moving) with the output capacitor at 12 V, the choke's flux for i_out and the
        module's flux phi_m (the fast states settle within a period)."""
        c = self.c
        x0 = np.array(c.dc(0.0, left=True)["x"] if x is None else x, float)
        if x is None:
            x0[c.node("o")] = V_OUT
            x0[c.node("CO.m")] = V_OUT
        x0[self.idx["LO.phi"]] = self.choke.core.flux_of_current(i_out)
        x0[self.idx["TX.phi"]] = phi_m
        return x0

    def corners(self, t0: float, t1: float):
        """The gate drives' ramp corners in (t0, t1): the transient lands on them."""
        return sorted(set(c for w in self.drives for c in w.corners(t0, t1)))


# --- the operating point -------------------------------------------------------------------------------------------
RELTOL = 1e-3                # the transient's relative tolerance (a per-step tolerance: review 2026-12-06 E4)
SS_MAX = 9                   # periods tried at most for the slow states (the first one lets the fast states settle)
HMAX = None                  # s: the largest step of a period's run (None: the error control alone)
FAST_TOL = 1e-2              # every state's periodicity, the fast ones too (review 2026-12-06 U1)
FAST_MAX = 24                # periods at most in all, the fast states' settling included
FAST_PATIENCE = 10           # periods after the slow states first held in which the fast states must settle, or the
                             # run ends (the light-load ringing that never settles: CI's record of 1b8083c, 2026-12-08)


def full_residual(tr, ch, x0, x1) -> float:
    """Every state's periodicity over one period: max_k |x_k(T) − x_k(0)| / (the largest |x_k| over the period + its
    absolute tolerance / FAST_TOL), the engine's ``Circuit.periodic`` measure."""
    return full_residuals(tr, ch, x0, x1).max()


def full_residuals(tr, ch, x0, x1) -> np.ndarray:
    """``full_residual`` per state (the circuit's ``names`` order)."""
    X = np.asarray(ch["x"])
    amp = np.maximum(np.max(np.abs(X), axis=0) if X.size else 0.0, np.maximum(np.abs(x0), np.abs(x1)))
    return np.abs(x1 - x0) / (amp + tr.atol / FAST_TOL)


def guess(setup: Setup) -> tuple[float, float, float]:
    """A first guess of (shift, the choke's current at t = 0, the module's flux at t = 0) from the converter's
    averaged volt-seconds: the transfer time V_out·n/V_in·T/2, plus the time the primary current takes to reverse
    through the leakage and the resonant inductor (2·L·I_out/n/V_in), plus the resistive drops' share (only the first
    guess: the bench's own transient decides)."""
    m = CD.AN201709_MODULE
    n = m["n"]
    L = m["L_lk"] + (L_R if setup.lr else 0.0)
    t_rev = 2.0 * L * setup.I_out / n / V_IN
    shift = V_OUT * n / V_IN * HALF + t_rev + setup.dead
    core = P.PowderCore()
    Lc = core.inductance(setup.I_out)
    ripple = V_OUT * (HALF - (shift - t_rev - setup.dead)) / Lc
    phi = -V_IN * (shift - t_rev - setup.dead) / (2.0 * n)
    return shift, setup.I_out - ripple / 2.0, phi


def _period(setup, shift, x0, t_points=()):
    """One period from x0 at t = 0 with the given shift: (bench, transient, chunk)."""
    b = Bench(setup, shift)
    tp = P.merge_times(b.corners(0.0, PERIOD), [HALF], [float(t) for t in t_points if 0.0 < t < PERIOD], [PERIOD])
    kw = {"hmax": HMAX} if HMAX else {}
    tr = b.c.transient(PERIOD, start=x0, reltol=RELTOL, error_norm="states", t_points=tp, **kw)
    ch = tr.run()
    return b, tr, ch


def steady_state(setup: Setup, t_points=(), log=None) -> dict:
    """The periodic steady state with 12 V at the output: Broyden's method on u = (shift µs, the choke's current A, the
    module's flux µWb) at t = 0 with the residuals r = (i_choke(T) − i_choke(0), C_out·ΔV_out/T: the output
    capacitor's mean current, (Φ(T/2) + Φ(0)): the flux's half-wave symmetry), each period the bench's own transient
    (the first from the operating point at t = 0⁻ with the guessed slow states); once the slow states hold, periods
    run on from each end at that shift until every state is periodic (FAST_TOL) or FAST_MAX periods are spent
    (``_shown``: then the period at which the slow states held best). Returns the shown period's bench, transient and
    chunk (sampled at ``t_points`` too: a list, or a function of the shift giving one), the shift, the residuals, their scales, the iterations, and
    ``converged``."""
    s, i0, phi0 = guess(setup)
    b0 = Bench(setup, s)
    x = b0.initial(i0, phi0)
    m = CD.AN201709_MODULE
    n = m["n"]
    Lc = P.PowderCore().inductance(setup.I_out)
    g = 2.0 * V_IN / n / Lc * 1e-6                                    # A per µs of shift
    L = m["L_lk"] + (L_R if setup.lr else 0.0)
    J = np.array([[g, -4.0 * L / (n * n * Lc), 0.0],
                  [0.5 * g, 1.0, 0.0],
                  [V_IN / n, 0.0, 2.0]])
    # the residuals' scales by their effect: 1 % of the load current (+0.05 A) for the choke's change over a period
    # (0.6 A is 50 ps of shift at full load) and the output capacitor's mean current (0.6 A moves 12 V by 0.5 µV a
    # period), 5 % of the flux's swing for its half-wave symmetry (an offset of the magnetising current)
    scale = np.array([0.01 * setup.I_out + 0.05, 0.01 * setup.I_out + 0.05, 0.05 * abs(phi0) * 1e6])
    u = np.array([s * 1e6, i0, phi0 * 1e6])
    r_prev = u_prev = None
    out = best = held = None
    for it in range(FAST_MAX):
        b = Bench(setup, u[0] * 1e-6)
        x = x.copy()
        x[b.idx["LO.phi"]] = b.choke.core.flux_of_current(u[1])
        x[b.idx["TX.phi"]] = u[2] * 1e-6
        b, tr, ch = _period(setup, u[0] * 1e-6, x, t_points(u[0] * 1e-6) if callable(t_points) else t_points)
        k_half = int(np.argmin(np.abs(ch["t"] - HALF)))
        x_end = tr.x.copy()
        i_end = float(np.asarray(ch["i"]["LO"])[-1])
        vo0, vo1 = float(tr.x_start[b.c.node("CO.m")]), float(x_end[b.c.node("CO.m")])
        phi_half = float(ch["x"][k_half, b.idx["TX.phi"]])
        r = np.array([i_end - u[1], C_OUT * (vo1 - vo0) / PERIOD, (phi_half + u[2] * 1e-6) * 1e6])
        frs = full_residuals(tr, ch, tr.x_start, x_end)
        fr = float(frs.max())
        out = {"bench": b, "transient": tr, "chunk": ch, "shift": u[0] * 1e-6, "x0": x, "residual": r,
               "scale": scale, "iterations": it + 1, "fast_residual": fr,
               "fast_state": b.c.names[int(np.argmax(frs))]}
        if log:
            log(f"it {it} shift {u[0]:.5f} us i0 {u[1]:.4f} phi0 {u[2]:.4f} uWb r {r} full {fr:.3g} "
                f"steps {tr.stats['steps']}")
        ratio = float(np.max(np.abs(r) / scale))
        slow = it > 0 and ratio <= 1.0
        out["converged"], out["fast_converged"] = slow, fr <= FAST_TOL
        out["slow_ratio"] = ratio
        if slow and fr <= FAST_TOL:
            return _shown(out, best, it + 1)
        if slow:                                   # the slow states hold: run on from the period's end at the same
            if best is None or ratio < best["slow_ratio"]:     # shift until the fast states settle too, keeping the
                best = out                         # period at which the slow states held best
            held = it if held is None else held
            if it + 1 - held >= FAST_PATIENCE:     # the fast states did not settle in FAST_PATIENCE periods after the
                break                              # slow ones held: the ringing that never settles (stated, not refused)
            x = x_end
            continue
        if it + 1 >= SS_MAX:                       # the slow states' Broyden is spent
            break
        if r_prev is not None and it > 1:          # Broyden's update from the last two periods (both settled)
            du, dr = u - u_prev, r - r_prev
            if np.dot(du, du) > 0:
                J = J + np.outer(dr - J @ du, du) / np.dot(du, du)
        step = np.linalg.solve(J, -r)
        step[0] = float(np.clip(step[0], -0.2, 0.2))
        u_prev, r_prev = u.copy(), r.copy()
        if it == 0:                                # the first period let the fast states settle: start the next from
            r_prev = u_prev = None                 # its end, the slow states set again by u
        u = u + step
        x = x_end
    return _shown(best if best is not None else out, best, it + 1)


def _shown(out: dict, best, periods: int) -> dict:
    """The period the world shows. When the fast states settle, the last period (its slow states held too). When they do
    not (the secondary's ringing at light load: the P7 and the bridge without L_r at 10 %), the loop ends FAST_PATIENCE
    periods after the slow states first held (FAST_MAX at most; CI's record of 1b8083c on a slow runner ran out of its
    340 min with these points run to FAST_MAX: about 1.5 h each there, the settling points take 3–7 periods), or earlier when the slow states, having held, fall out of their scales again after SS_MAX periods (the
    unsettled ringing moves the choke's current, the output's charge and the flux from period to period, by up to 3 ×
    their scales at 10 %); the period shown is then the one at which the slow states held best, not the last one,
    whose flag decided «steady» before and flipped between computers (CI's record of 4f0a988, the P7 at 10 %: ✗; the
    same point rerun here on 2026-12-08 ended with its slow residual at 3.1 × its scale): the best one's margin is the
    smallest residual over every held period (review EX3-circuits U1 follow-up, 2026-12-08). ``iterations`` is the
    shown period's number, ``periods_run`` every period run."""
    out = dict(out)
    out["period_shown"] = out["iterations"]
    out["periods_run"] = periods
    return out


# --- one transition at another dead time ------------------------------------------------------------------------------
#: the transitions measured, both of each leg (review 2026-12-06 U1): the switch that turns off, the one that turns on.
#: The two of a leg are mirror images only in a half-wave symmetric steady state; the secondary's ringing at the end of
#: the power transfer (damped only by the windings' DC resistances) leaves its phase in the lagging leg's turn-off
#: current and, through the freewheeling interval, in the leading leg's
LEGS = {"leading": ("A", "B"), "leading2": ("B", "A"), "lagging": ("C", "D"), "lagging2": ("D", "C")}


def turn_off(leg: str, shift: float) -> float:
    """The time at which the transition's switch turns off: A at T/2, B at T, C at shift + T/2, D at shift (mod T)."""
    return {"leading": HALF, "leading2": PERIOD, "lagging": (shift + HALF) % PERIOD, "lagging2": shift % PERIOD}[leg]

WINDOW_BEFORE = 30e-9        # s before the turn-off that starts the transition: the window shown
WINDOW_STARTS = (30e-9, 120e-9, 330e-9, 700e-9)   # s before the turn-off: where a window's run may start (below)
WINDOW_AFTER = 350e-9        # s after the next turn-on
WINDOW_DT = 2e-9             # the window's samples shown (every SUBSAMPLE-th of the computed ones)
SUBSAMPLE = 8                # the computed samples: every WINDOW_DT/SUBSAMPLE = 0.25 ns, for the energies' quadrature
                             # (on 2 ns samples the switching MOSFET's ledger missed by up to 21 %: review 2026-12-06 U6)


def transition(setup: Setup, shift: float, x_starts: dict, leg: str, dead: float) -> dict:
    """One leg's transition from the steady state at another dead time: the bench with ``dead`` on both legs (the
    edges before this transition are the steady state's: the state at its start is taken from it), run to
    WINDOW_AFTER after the turn-on (the leading leg: A off at T/2, B on at T/2 + dead; the lagging: C off at
    shift + T/2, D on at that + dead; «leading2» and «lagging2», each leg's other: B off at T, A on at T + dead; D off at
    shift, C on at that + dead; LEGS)
    and reported every WINDOW_DT/SUBSAMPLE from WINDOW_BEFORE before the turn-off (the world shows every SUBSAMPLE-th).
    ``x_starts`` maps each offset of WINDOW_STARTS to the steady state at that time before the turn-off; the run starts
    at the latest one at which the engine's transient succeeds (its consistent re-initialisation fails at some moments
    of the secondary's ringing, its Newton at some hard turn-ons; an engine item for STATUS), the others tried in turn, then
    the same at the relative tolerances 10⁻⁴ and 10⁻⁵. Returns the bench, the chunk,
    the times and the start used."""
    st = Setup(setup.load, dead, setup.device, setup.lr)
    t_off = turn_off(leg, shift)
    t1 = t_off + dead + WINDOW_AFTER
    errors = []
    for back, rt in [(b_, r_) for r_ in (RELTOL, 1e-4, 1e-5) for b_ in WINDOW_STARTS]:
        b = Bench(st, shift)
        t0 = t_off - back
        show = t_off - WINDOW_BEFORE
        dt = WINDOW_DT / SUBSAMPLE
        grid = list(np.round(show + dt * np.arange(0, int(round((t1 - show) / dt)) + 1), 15))
        tp = [t for t in P.merge_times(b.corners(t0, t1), [t for t in grid if t > t0]) if t0 < t <= t1 + 1e-15]
        try:
            tr = b.c.transient(tp[-1], t0=t0, start=x_starts[back], reltol=rt, error_norm="states", t_points=tp)
            ch = tr.run()
        except (RuntimeError, IndexError, FloatingPointError) as e:
            errors.append(f"{back * 1e9:.0f} ns, reltol {rt:g}: {str(e)[:60]}")
            continue
        t = np.asarray(ch["t"])
        keep = t >= show - 1e-15
        ch = {**ch, "t": t[keep], "x": np.asarray(ch["x"])[keep],
              "v": {k: np.asarray(v)[keep] for k, v in ch["v"].items()},
              "i": {k: np.asarray(v)[keep] for k, v in ch["i"].items()}}
        return {"bench": b, "transient": tr, "chunk": ch, "t0": t0, "t_off": t_off, "t_on": t_off + dead,
                "start": back, "reltol": rt}
    raise RuntimeError("; ".join(errors))


def window_starts(leg: str, shift: float) -> list[float]:
    """The times within the period at which the steady state is sampled for a leg's windows (WINDOW_STARTS)."""
    t_off = turn_off(leg, shift)
    return [(t_off - b) % PERIOD for b in WINDOW_STARTS]
