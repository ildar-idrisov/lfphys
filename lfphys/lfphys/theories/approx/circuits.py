# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Lumped circuits: Kirchhoff's laws by modified nodal analysis in charge–flux form, integrated by TR-BDF2 with error
control (EX3 design ``sources/explore_EX3_electricity_2026-11-29_design.md`` §1.3, §2.1).

**The law.** Kirchhoff's current law at every node and the elements' own laws, written as one system

    d/dt q(x, t) + f(x, t) = 0,

x the unknowns: the node voltages (ground is node "0"), the branch currents of voltage sources and inductors, the
internal nodes and states of devices; q the charges (on node rows) and fluxes (on inductor rows); f the resistive
currents, the sources and the elements' algebraic equations. A nonlinear capacitance enters through its charge q(v),
so charge is conserved exactly by the integration formula (q_{n+1} = q_n + h Σ b_i q̇_i), which a C(v)·dv/dt form does
not do. The system is assembled from element stamps (modified nodal analysis, Ho, Ruehli & Brennan 1975: every
element adds its local q, f and their Jacobians to the rows of its terminals and its own unknowns).

Kirchhoff's laws are the quasi-static limit of Maxwell's equations (``lfphys.core.em.fdtd``): no propagation delay,
radiation or coupling between parts except through declared elements; valid while the circuit's size is far below c
times its fastest time (a 30 cm bench: 1 ns).

**DC operating point.** Newton's method on f(x, t) = 0 with the junction limiting of SPICE2 (Nagel 1975, §5.6, the
Colon–Kao method: a junction voltage above V_crit = V_t ln(V_t/(I_S √2)) (eq. (5.23)) is iterated on its current,
V̂ = V_k + V_t ln(1 + (V_{k+1} − V_k)/V_t) while the linearised current is positive, else V_crit: ``pnjlim``); if
Newton fails, gmin stepping (a conductance from every node to ground, 10⁻² S down to 0), then source stepping (all
independent sources scaled from 0 to 1, Nagel §5.9); otherwise a refusal ``circuit.no_dc``. A solution is accepted
only where Kirchhoff's current law holds at every node two elements meet, to 1e-6 of the sum of the magnitudes of their
currents (EX3 I: Newton's step test alone had accepted a bridge on a floating supply at ~1e11 V).

**Transient: TR-BDF2** (Bank et al. 1985), γ = 2 − √2 (the only L-stable member, Bonaventura & Della Rocca,
arXiv:1510.04303, §3), written as the DIRK pair of Hosea & Shampine (1996, §2), d = γ/2, w = √2/4:

    stage 1 (TR to t + γh):  q(x_γ) + d h f(x_γ) = q_n + d h q̇_n,                         q̇_γ = (q(x_γ) − q_n)/(d h) − q̇_n
    stage 2 (BDF2 to t + h): q(x_{n+1}) + d h f(x_{n+1}) = q_n + w h (q̇_n + q̇_γ),       q̇_{n+1} = (q(x_{n+1}) − q_n − w h (q̇_n + q̇_γ))/(d h)

(both stages with the same Newton matrix ∂q/∂x + d h ∂f/∂x; q̇_{n+1} is the next step's q̇_n, «first same as last»). The
charges enter as their differences from the step's start, each taken in its element before the nodes' sums, as SPICE's
elements integrate their own charges: the rounding of a large charge then cancels between the two nodes it joins
(``Transient._tr_bdf2``).
The embedded third-order weights b̂ = ((1 − w)/3, (3w + 1)/3, d/3) (Hosea & Shampine §2; the same table in the SUNDIALS
ARKODE documentation, ``ARKODE_TRBDF2_3_3_2``) give the local error estimate est = h Σ (b̂_i − b_i) q̇_i, filtered for
stiff components as Hosea & Shampine §6 do, (∂q/∂x + d h ∂f/∂x) Est = est, so that Est is in the units of x. A step is
accepted when max_k |Est_k| / (reltol·max(|x_n,k|, |x_{n+1},k|) + abstol_k) ≤ 1 (their mixed test in the maximum norm),
abstol_k = ``vabstol`` for voltages, ``iabstol`` for currents, a device's own for its states; the next step h·min(5,
max(0.2, 0.9 err^(−1/3))). Every stage is converged by Newton to the same abstol and to a relative tolerance of reltol,
at most 10⁻⁶ and 1 mV on a node (``Transient._tol``: a looser one ends on an exponential junction before the stage is
solved). A step that does not converge is halved down to ``hmin``, then refused (``circuit.step_too_small``).
``error_norm="states"`` leaves out of the test the unknowns no charge or flux depends on at either end of the step (the
algebraic ones: their values follow from the states at each step, as in IDA's suppressalg); in a rectifier with a
diode's diffusion charge it takes about ten times fewer steps at the same accuracy of the states (EX3 E-C2; 920 against
10 268 steps over 80 ms of a 1N4007 half-wave rectifier at reltol 10⁻⁶, v_out within 10⁻⁴ V of each other). With the
default test (``"all"``) an algebraic unknown refuses no step by an estimate within a bound of its own rounding
(``Transient._est_rounding``) [error in earlier] (review circuit-newton, the sixth round: the current of an ideal
source, C·dv/dt of its node, is rounding on a step of 10⁻²⁰ s; a half bridge on an ideal bus was refused as a stall).
The estimate of a charge's or flux's unknown is always tested.

**The sources' test.** The error test of the unknowns cannot see a source between a step's stages when every unknown
it drives there is algebraic: an ideal source's node feeding a diode that blocks at both ends of the step. So each
independent waveform (``Element.waveforms``: ``VSource``, ``ISource``) is also compared, on every step, with its
quadratic through the step's three times at four more times inside the step, against reltol·(its largest |value| in
the run) + abstol of its kind; the step's error is the larger of the two tests (``stats["rejected_source"]`` counts
the steps rejected by the sources alone; ``resolve_sources=False`` turns it off). Between corners a waveform is then
followed to third order, as the states are; piecewise-linear waveforms pass it exactly. [error in earlier] (review
EX3-circuits E1) without it a 1N4007 on 9 V rms, 50 Hz into 470 µF ∥ 1 kΩ, reported only every 20 ms, took 12 ms
steps across whole charging pulses with ``error_norm="states"`` (v_out 10.25 V after 80 ms instead of 11.645 V, while
Tellegen's residual and the ledger passed), and so did ``"all"`` for a diode without junction charges (it had kept the
sine resolved only through the junction capacitance's current).

**Accuracy.** reltol and abstol bound the local error of each step, not the global error of a run: errors accumulate,
the phase of a ringing mode most of all. Measured on an under-damped series RLC (1 mH, 1 µF, 2 Ω) over 20 periods
against its closed form: 1.8·10⁻² at reltol 10⁻³ (18 × reltol), 2.9·10⁻⁴ at 10⁻⁶ (290 ×), 3.9·10⁻⁶ at 10⁻⁹ (review
EX3-circuits E4; ``tests/test_circuits.py``). A stated accuracy of a run is therefore measured, by a second run at a
tighter tolerance or against a second method, not read from reltol.

**The time floor.** A target or a stop closer than 1e-13·|t| (and ``hmin``) is reached by moving the time without a step,
since q̇ = Δq/h of a shorter step is rounding noise [error in earlier: a 2.7e-15 s step at t = 3 s gave a capacitor's
current 0 and Tellegen's per-point residual 0.95]. Steps chosen by the error test or by Newton's failures may still be
shorter, down to ``hmin`` (they occur at a stall, below): their q̇ carries the rounding of the charges, about ε|q|/h,
which Tellegen's measure beyond rounding takes out (``Transient.tellegen_excess``) [error in earlier: «no step is
shorter than 1e-13·|t|» was said of every step; it held only for the stops].

**Linear algebra.** Below ``FACTORED_MIN_N`` unknowns every Newton step solves the full Jacobian (row-scaled dense
LU). From there on (a transmission line's pole states: hundreds of unknowns) the transient keeps an LU factorisation
of the linear part ∂q/∂x + d h ∂f/∂x plus the nonlinear elements' block E₀ at the time it was made, for as long as h
and the linear matrices hold (an accepted step that would grow h by less than ``H_HOLD`` keeps it); a changed
nonlinear block E enters by Woodbury's identity, (A + P(E − E₀)Pᵀ)⁻¹ = A⁻¹ − Z(I + (E − E₀)PᵀZ)⁻¹(E − E₀)PᵀA⁻¹ with
Z = A⁻¹P on the unknowns the nonlinear elements touch, refactored when the correction dominates or its solution does
not solve the present system (``Transient._corrected``); ``solver="dense"`` or ``"factored"`` force one or the other.

**Breakpoints.** Every corner of a source (a step, a PWM edge, a sine's start, a table's node), a switch's moment, a
user's event: no step crosses one. At a breakpoint the state is re-initialised consistently (the charges and fluxes
kept, the algebraic part solved again at the new source values: P₁ (q(x) − q(x⁻)) = 0 with P₁ the rows of dq/dx that
hold independent charges, P₂ f(x, t⁺) = 0 with P₂ the combinations of rows that hold none, a floating group's Kirchhoff
law with its exact weights: ``_Split``), and q̇ restarts from −f(x⁺, t⁺) projected on the range of dq/dx. An ideal
voltage source at a node where a device holds charge is taken out with that node, and its current follows from the
node's own row (``_supernodes``); a jump of such a source with charge on its nodes, an impulsive current, is refused
naming it, unless the source has a current limit that forbids it: such a supply restarts at its limit. A supply that
starts a step at its limit stays there to the step's end; the moment it arrives at its voltage, where its current falls
at once from the limit to what the circuit asks, is located like a device's event (without a record) and re-initialised
too. A charge (P₁ q: of a node, or of a group of nodes towards the rest) that relaxes faster than ``hmin`` (max|P₁
∂q/∂x| < hmin max|P₁ ∂f/∂x|: a charge-control diode's junction far in reverse) is not kept but goes through ``hmin`` in
two backward Euler steps (``_spans``; EX3 I): no step of the run would see it move. A re-initialisation with no equation
for some unknown (inductors in series without a node capacitance: index 2) is refused naming it
(``circuit.singular_restart``). Limits: floating groups tied to each other by less than 10⁻¹¹ of their capacitances are let go of one another, which is their
state after the tie has relaxed; a junction with neither series resistance nor CJO that a source's edge turns on takes
its diffusion charge from an ideal source beside it at once (not reported as an impulse), and beside a node held by a
charge it may have no solution in floating point (``circuit.no_convergence``): RS or CJO, which every part of
``circuit_devices`` has, removes both. In steps so short that a node's conductances are lost beside its capacitance in
the Newton matrix, the voltage that nodes joined by a large capacitance have in common is lost with them. **An isolated
circuit**, one that hangs on the ground by a large resistance only, meets this at a switch's edge or a diode's recovery:
a half bridge on 24 V with 1 µF whose rails go to the ground by 1 kΩ is refused as a stall (below), an isolated rectifier
with 1 µF and 10 MΩ at ``reltol`` 10⁻⁶ goes on in steps of 10⁻¹⁵ s (no end seen in 15000; at 10⁻⁴ it runs), a bank of
1 mF at 400 V tied by 10 MΩ is refused; with one of its nodes on the ground such a circuit runs (a tie of some ohms does
not always do: the half bridge runs with both rails tied by 1 to 10 Ω, and is refused with the lower one alone). 1 mF or more at a junction with neither RS nor CJO that begins to conduct meets it too, in steps of 10⁻²⁰ s (no end
seen in 30000).
When no step from the present state converges or passes the error test down to ``hmin`` (a charge-control diode's recovery ending within a step: its stored charge gone while the
step's q̇ still carries the current), the state is re-initialised at that time with the fast charges taken over 10 time
floors (10⁻¹³ t, at least ``hmin``: ``_t_floor``) at once, and the run goes on (``stats["stall_restarts"]``,
``stall_times``), its error test leaving out the algebraic unknowns (as ``"states"``) and those fast charges until a
step spans the time floor again (with ``"all"`` the jump of the recovery's currents had refused the run: review
EX3-circuits E5); the same stall again takes 100, 1000, then 10⁴ floors, a fifth is refused (``circuit.stall``), and so
is a run that has moved by no more than ``CREEP_GAIN`` = 100 floors a stall in its last ``CREEP_STALLS`` = 30 stalls (2 for
each nonlinear element, if that is more), which is taken for one without an end. A run of very many short steps that all pass
is not refused. Device events (a fuse melting, a filament reaching its melting point) are located by regula falsi on the step size to 10⁻⁹ of the step (``circuit.event_location`` when a
step inside does not converge); an event function that a re-initialisation's jump carries across zero (a cell's current
past its data when a switch closes a short circuit) fires at that time, and an event that changes the equations
re-initialises again (``circuit.event_cascade`` after ``MAX_JUMP_RESTARTS`` in a row; EX4). Elements whose state
advances once per accepted step (a hysteretic core, ``theories.models.iron_core``) are committed at the start and after
every accepted step (``commit(x, t)``, its dissipated energy into the ledger; rejected steps, event location and
re-initialisations leave the state alone).

**Checks every step: the solver's consistency, not the physics.** Tellegen's theorem: with the elements' terminal
currents i_e = f_e + q̇_e (each element's own share of the rows), Σ_e Σ_terminals v·i_e = Σ_nodes v_k · (Kirchhoff's
residual at k), which is 0 for any element laws; its residual is therefore Newton's residual of the stages (and the
rounding of q̇ on very short steps), a check of the solver's Kirchhoff consistency. It is reported per reported point
against that point's largest |p_e| and for the run against the run's largest |p_e| (``Transient.tellegen``; beyond
each step's rounding allowance ``tellegen_excess``). The energy ledger: per element ∫p_e dt, ∫(dissipated) dt and
∫(generated) dt by the method's own quadrature h(w p_n + w p_γ + d p_{n+1}) and the stored energy at both ends; the
run's balance generated = dissipated + Δstored and its residual: a check of the integration's energy (an ideal LC tank's
numerical damping is its residual) against the elements' own energy functions (the devices' ∫ v dq and dissipation:
``circuit_devices``). Neither can detect a wrong element law, nor an event no step samples (review EX3-circuits E2):
the physics is checked against second methods and closed forms (the tests; a world's checks). The step-size history.

**AC.** The complex MNA at the operating point: (jω ∂q/∂x + ∂f/∂x) X = −s_ac. **Periodic steady state**: the
transient over whole periods until the state repeats (the residual from an adaptive run, so never below the
integration error); by default shooting between adaptive periods: Newton on Φ_G(x) − x, Φ_G the period on the time
grid G of the last adaptive run (frozen, so that Φ_G is smooth: the adaptive map's step choices make it only piecewise
smooth at the level of the integration error), its Jacobian by finite differences. A circuit with an element whose
state advances per step (a hysteretic core) has its periodic state only by ``method="run"`` (each period continuing
the element's state); shooting is refused for it (``circuit.periodic_held_state``): the core's history is not among the
unknowns x, and Newton on x alone does not remove the flux's drift from period to period (EX4).

**Elements** (``lfphys.theories.approx.circuits_elements``, re-exported here; each with its own validity):
``Resistor``, ``Capacitor`` (with ESR, ESL and a leakage resistance), ``Inductor`` (with its winding resistance),
``Coupled`` (windings with an inductance matrix M_ij = K_ij √(L_i L_j), positive definite), ``VSource`` (an EMF with an
output resistance and an optional current limit: a supply's constant-voltage/constant-current crossover), ``ISource``,
``Switch`` (r_on, r_off by a schedule or a control waveform), ``Fuse`` (a resistance that opens when ∫i² dt reaches the
melting integral I²t), ``Wire`` (ρ(T) l/A), ``Ground``; waveforms ``DC``, ``Sine``, ``Step``, ``PWM`` (with dead time
and complement), ``Table``. Devices (the diode, the lamp, the MOSFETs, the cores) are
``lfphys.theories.models.circuit_devices``': they subclass ``Element`` with ``linear = False`` and implement
``evaluate`` (the interface: ``circuits_elements``' docstring); ``pnjlim`` and ``v_crit`` are there for them.
"""

from __future__ import annotations

import math
from types import SimpleNamespace

import numpy as np
from scipy.linalg import lu_factor, lu_solve
from scipy.sparse import coo_matrix, csr_matrix
from scipy.sparse.csgraph import connected_components

from lfphys.codes import code_of, coded
from lfphys.i18n import T

from .circuits_elements import (DC, PWM, Capacitor, Coupled, Ctx, Element, Fuse, Ground, Inductor, ISource, Resistor,
                                Sine, Step, Switch, Table, VSource, Waveform, Wire, _bad, _positive, as_waveform,
                                pnjlim, v_crit)

__all__ = ["Circuit", "Element", "Ctx", "Resistor", "Capacitor", "Inductor", "Coupled", "VSource", "ISource",
           "Switch", "Fuse", "Wire", "Ground", "Waveform", "DC", "Sine", "Step", "PWM", "Table", "as_waveform",
           "Transient", "pnjlim", "v_crit", "GAMMA", "D_TRBDF2", "W_TRBDF2", "B_TRBDF2", "B_HAT_TRBDF2"]

ABOUT = {
    "layer": "theories", "kind": "approximation",
    "title": T("Lumped circuits: modified nodal analysis, TR-BDF2, AC and periodic steady state"),
    "statement": T("Kirchhoff's laws for lumped elements in charge–flux form d/dt q(x) + f(x, t) = 0 assembled from "
                   "element stamps; the DC operating point by Newton's method with junction limiting, gmin and source "
                   "stepping; the transient by TR-BDF2 (L-stable, second order) with its embedded error estimate, "
                   "breakpoints at every corner of a source and consistent re-initialisation there; the AC response "
                   "at the operating point; the periodic steady state; Tellegen's power balance and the energy ledger "
                   "of every run."),
    "validity": T("lumped elements: the circuit's size far below c times its fastest time (30 cm: 1 ns); "
                  "the local error of each step controlled to reltol·|x| + abstol, the sources resolved to the same "
                  "tolerance; the global error of a run is larger (an under-damped RLC over 20 periods: 18 × reltol at "
                  "10⁻³, 290 × at 10⁻⁶) and is measured by a second run or method where it is stated; the elements' "
                  "validity is their own (ideal R, L, C, sources and switches here; real devices in "
                  "lfphys.theories.models.circuit_devices)"),
    "basis": ["Ho, Ruehli & Brennan, IEEE Trans. Circuits Syst. 22, 504 (1975) (modified nodal analysis)",
              "Bank, Coughran, Fichtner, Grosse, Rose & Smith, IEEE Trans. CAD 4, 436 (1985) (TR-BDF2; its tableau "
              "as given by Hosea & Shampine and by the SUNDIALS ARKODE documentation)",
              "Hosea & Shampine, Appl. Numer. Math. 20, 21 (1996), §2 (the DIRK 2(3) pair), §6 (the filtered "
              "estimate)",
              "Bonaventura & Della Rocca, arXiv:1510.04303, §3 (TR-BDF2's stages; γ = 2 − √2 the L-stable value)",
              "Nagel, SPICE2, ERL-M520, UC Berkeley (1975), §5.6 eq. (5.23) (junction limiting), §5.9 (source "
              "stepping)",
              "Tellegen, Philips Res. Rep. 7, 259 (1952) (Σ v i = 0 for any currents obeying Kirchhoff's current "
              "law and voltages from node potentials)"],
    "conflicts": [T("lfphys.core.em.fdtd: Maxwell's equations give the propagation delays, radiation and the near "
                    "field between conductors that lumped elements leave out; the long circuit (r14) puts the two "
                    "side by side"),
                  T("lfphys.theories.approx.tline: a line longer than about a tenth of the wavelength (or of c times "
                    "the rise time) is not a lumped element: its delay and reflections need the telegrapher's "
                    "equations")],
}

# ------------------------------------------------------------------------------------------------ TR-BDF2 constants
SQRT2 = math.sqrt(2.0)
GAMMA = 2.0 - SQRT2                 # TR stage length (Bank et al.; the L-stable value)
D_TRBDF2 = GAMMA / 2.0              # = (1 − γ)/(2 − γ): the diagonal of both implicit stages
W_TRBDF2 = SQRT2 / 4.0              # = 1/(2(2 − γ))
B_TRBDF2 = np.array([W_TRBDF2, W_TRBDF2, D_TRBDF2])
B_HAT_TRBDF2 = np.array([(1.0 - W_TRBDF2) / 3.0, (3.0 * W_TRBDF2 + 1.0) / 3.0, D_TRBDF2 / 3.0])
FACTORED_MIN_N = 150      # from this many unknowns the transient reuses a factorisation of its linear part
T_FLOOR_REL = 1e-13       # a stop closer than this (relative to t) is reached without a step (no sliver steps)
#: a stall's re-initialisation takes the fast charges over so many time floors (``Transient._t_floor``) at once, try
#: after try (``Transient._stalled``); fast: relaxing within STALL_RELAX of that time
STALL_STEPS = (10.0, 100.0, 1000.0, 10000.0)
STALL_RELAX = 1e5
#: a run whose last CREEP_STALLS stalls (or 2 for each nonlinear element, if that is more) moved it by no more than
#: CREEP_GAIN time floors each, on the average, is taken for one that creeps on without an end: the next stall is refused.
#: Such runs gained 2 to 52 floors a stall; but 40 diodes that recover one after the other at t = 1 s are 33 apart as
#: well, each with a stall of its own, hence the count by elements (54 slower ones are 1100 apart)
CREEP_STALLS, CREEP_GAIN = 30, 100.0
H_HOLD = 1.5              # factored solver: an accepted step proposing a growth below this keeps h (and the LU)
ROUNDING_K = 8.0          # a step's Tellegen allowance in units of ε·Σ|v|(|q|/h + |f|) (q̇ = Δq/(d h): 2/d ≈ 6.8)
_E = B_HAT_TRBDF2 - B_TRBDF2       # est = h Σ E_i q̇_i (Hosea & Shampine: Y*_{n+1} − Y_{n+1})
_D, _W = D_TRBDF2, W_TRBDF2
# the sources' test: a waveform against its quadratic through the step's three times (fractions 0, γ, 1) at these
# fractions of the step (Lagrange weights of the three samples at each)
_SRC_U = np.array([0.125, GAMMA / 2.0, (1.0 + GAMMA) / 2.0, 0.95])
_SRC_L = np.stack([(_SRC_U - GAMMA) * (_SRC_U - 1.0) / GAMMA, _SRC_U * (_SRC_U - 1.0) / (GAMMA * (GAMMA - 1.0)),
                   _SRC_U * (_SRC_U - GAMMA) / (1.0 - GAMMA)], axis=1)



# ------------------------------------------------------------------------------------------------ the circuit
def _crossing_fraction(hit) -> float:
    """Where in its step an event function (g0 < 0 ≤ g1) crosses, linearly: −g0/(g1 − g0)."""
    g0, g1 = hit[2], hit[3]
    return -g0 / (g1 - g0)


def _solve(J, r):
    """J x = r with rows scaled to unit maximum (the rows mix charges, currents and volts)."""
    s = np.max(np.abs(J), axis=1, initial=0.0)
    s[s == 0.0] = 1.0
    return np.linalg.solve(J / s[:, None], r / s)


def _at_roundoff(R, J, x, rhs, atol) -> bool:
    """The residual is at the rounding level of its own terms (Σ|J_kj| (|x_j| + atol_j) + |rhs_k|): Newton cannot
    improve x. [error in earlier] (found processing the seventh round of review circuit-newton) Without ``atol`` the
    row of an ideal source at 0 V, whose terms are 10⁻³³ V, was never at its rounding: with an idle supply in the
    circuit a stage at its rounding went on to the last iteration and was refused."""
    scale = np.abs(J) @ (np.abs(x) + atol)
    if rhs is not None:
        scale = scale + np.abs(rhs)
    return bool(np.all(np.abs(R) <= 1e-12 * scale))


class _Split:
    """The equations of a re-initialisation from ∂q/∂x (N × N, in its own units). ``P1`` holds the charges and fluxes
    that are kept, P1 (q(x) − q(x⁻)) = 0; ``P2`` the combinations of equations without charge or flux, P2 f = 0;
    ``project(k)`` makes P2 k = 0; ``solve(k)`` is a rate ẋ with ∂q/∂x ẋ = k (of a floating group: relative to one of
    its nodes, which stays at rest). A combination marked in ``gone`` has a charge too small to have a rate: there
    ``project`` makes P1 k = 0 too, and ``solve`` gives its node no rate of its own. ``S`` (N × n, 0 and 1) joins the nodes that move together (``_supernodes``: a
    group's rows and columns are added, a node without a column does not move): the split is that of Sᵀ ∂q/∂x S.

    Block by block (rows and unknowns joined by a nonzero entry). Capacitances between nodes (no positive entry off the
    diagonal, no negative row sum) are eliminated as a network, from the smallest capacitance to the largest: an
    eliminated node leaves capacitances between its neighbours and to ground, C_ij + C_ip C_pj/C_p, sums of positive
    terms only, so that nothing cancels whatever the ratio of the capacitances (the algorithm of Grassmann, Taksar and
    Heyman). A node left with no more than ``tol`` of the capacitance at it closes a floating group: its combination is
    Kirchhoff's law of the group, 1 for each of its nodes. So a group tied to the rest by less than ``tol`` of its own
    capacitances is let go: the rounding of their charges would hide its charge. Another symmetric block (coupled
    inductors) is eliminated on its diagonal in the same order, any other one (a one-way coupling) is split by its
    singular values.
    [error in earlier] (review circuit-newton, S-1 and its second reader's find) singular vectors of the row-scaled
    matrix gave the combinations of every block: a node's weight stood there as its capacitance over the largest one and
    came back divided by it, so that below 10⁻¹⁶ of the largest (a blocking diode's 10⁻²² F beside 4 mF) only rounding
    was left of it. (Its fourth round, M-1, M-2: an elimination with differences on the diagonal had the weights off by
    up to 10⁻⁵, and took the rounding of the capacitances inside a joined group for a charge.)"""

    def __init__(self, Q, S=None, tol=1e-11):
        N, eps = Q.shape[0], np.finfo(float).eps
        own = np.abs(np.diag(Q))
        g = Q.sum(axis=1)                               # to ground: what the couplings leave of the diagonal
        g[np.abs(g) <= 8 * N * eps * own] = 0.0
        A = Q.copy()
        if S is not None:
            A, own, g = S.T @ Q @ S, S.T @ own, S.T @ (g - Q @ (S.sum(axis=1) == 0.0))
        n = A.shape[0]
        off = A - np.diag(np.diag(A))
        net = np.all(off <= 0.0, axis=1) & (g >= 0.0)   # rows of capacitances: the diagonal is their sum
        A[np.arange(n), np.arange(n)] = np.where(net, g - off.sum(axis=1), np.diag(A))
        i, j = np.nonzero(A)
        self.empty, self.blocks = np.setdiff1d(np.arange(n), i), []
        P1, P2, back, at = [np.zeros((0, n))], [np.eye(n)[self.empty]], [np.zeros((n, 0))], [np.zeros(0, int)]
        lab = np.zeros(2 * n, int)
        if i.size:
            _, lab = connected_components(coo_matrix((np.ones(i.size), (i, n + j)), shape=(2 * n, 2 * n)),
                                          directed=False)
        for b in np.unique(lab[i]) if i.size else ():
            R, C = np.flatnonzero(lab[:n] == b), np.flatnonzero(lab[n:] == b)
            B = A[np.ix_(R, C)]
            if np.array_equal(R, C) and np.all(np.abs(B - B.T) <= 1e-12 * np.abs(B)) and np.all(np.diag(B) > 0.0):
                held, free, d, W = self._eliminate(B, g[R] if np.all(net[R]) else None, own[R], tol)
                full = np.zeros((R.size, n))
                full[:, R] = W
                P1.append(full[held])
                at.append(R[held])
                with np.errstate(over="ignore"):        # (10⁻³¹⁰ F: such a combination is ``gone``)
                    back.append(np.divide(full[held].T, d[None, :], out=np.zeros((n, held.size)),
                                          where=full[held].T != 0.0))
                P2.append(full[free])
                self.blocks.append((R[free], full[free]))           # the closing rows, their combinations
            else:
                rs = np.max(np.abs(B), axis=1)
                cs = np.max(np.abs(B / rs[:, None]), axis=0)
                u, sv, vt = np.linalg.svd(B / rs[:, None] / cs[None, :])
                r = int(np.sum(sv > tol * sv[0]))
                u[:, r:][np.abs(u[:, r:]) <= R.size * eps] = 0.0
                U, V = np.zeros((n, R.size)), np.zeros((n, r))
                U[R] = u / rs[:, None]
                V[C] = vt[:r].T / cs[:, None] / sv[None, :r]
                P1.append(U[:, :r].T)
                at.append(np.full(r, -1))
                back.append(V)
                P2.append(U[:, r:].T)
                self.blocks.append((None, (R, rs, u[:, :r])))       # the rows, their scales, the range
        self.P1, self.P2, self._back = np.vstack(P1), np.vstack(P2), np.hstack(back)
        self.at = np.hstack(at)                 # the row that closes each combination of P1 (−1: singular vectors)
        self.gone = np.zeros(self.at.size, bool)

    @staticmethod
    def _eliminate(A, g, own, tol):
        """(rows kept, rows that close a group, the pivots of the rows kept, the combination of rows each stands for) of
        a symmetric block with a positive diagonal; ``g`` the capacitances to ground (None: not a network), ``own`` the
        capacitances at each node before anything cancelled."""
        n = A.shape[0]
        D, W, todo = np.diag(A).copy(), np.eye(n), np.ones(n, bool)
        c = np.diag(D) - A
        g = None if g is None else g.copy()
        held, piv = [], []
        while True:
            d = D if g is None else g + c @ todo
            d = np.where(todo & (d > tol * own), d, np.inf)
            p = int(np.argmin(d))
            if not np.isfinite(d[p]):
                break
            todo[p] = False
            held.append(p)
            piv.append(d[p])
            k = np.flatnonzero(todo & (c[:, p] != 0.0))
            m = c[k, p] / d[p]
            if g is None:
                D[k] -= m * c[p, k]
            else:
                g[k] += m * g[p]
            c[np.ix_(k, k)] += np.outer(m, c[p, k])
            c[k, k] = 0.0
            W[k] += np.outer(m, W[p])
        return np.array(held, int), np.flatnonzero(todo), np.array(piv), W

    def project(self, k):
        """k with the part outside the range of ∂q/∂x taken out (off the rows that close a group)."""
        k = k.copy()
        k[self.empty] = 0.0
        for r in np.flatnonzero(self.gone):     # in the order of the elimination: a row stands in later ones only
            k[self.at[r]] -= self.P1[r] @ k
        for free, w in self.blocks:
            if free is None:
                R, rs, u = w
                k[R] = rs * (u @ (u.T @ (k[R] / rs)))
            elif free.size:
                k[free] -= w @ k
        return k

    def solve(self, k):
        """A rate ẋ with ∂q/∂x ẋ = k, k in the range of ∂q/∂x."""
        there = ~self.gone
        return self._back[:, there] @ (self.P1[there] @ k)


class _UF:
    def __init__(self, n):
        self.p = list(range(n))

    def find(self, a):
        while self.p[a] != a:
            self.p[a] = self.p[self.p[a]]
            a = self.p[a]
        return a

    def union(self, a, b) -> bool:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        self.p[ra] = rb
        return True


class _NoConvergence(Exception):
    pass


class Circuit:
    """A netlist: ``add`` elements (and ``Ground``), then ``dc``, ``transient``, ``ac``, ``periodic``."""

    def __init__(self):
        self.elements: list[Element] = []
        self.grounds = {"0"}
        self._names: set[str] = set()
        self._compiled = False
        self.last = None

    def add(self, *items):
        for it in items:
            if isinstance(it, Ground):
                self.grounds.add(it.node)
            elif isinstance(it, Element):
                if it.name in self._names:
                    raise coded(ValueError(T("two elements are named {name}", name=it.name)), "circuit.bad_element")
                self._names.add(it.name)
                self.elements.append(it)
            else:
                raise TypeError(f"not an element: {it!r}")
        self._compiled = False
        return items[0] if len(items) == 1 else items

    def __getitem__(self, name) -> Element:
        for e in self.elements:
            if e.name == name:
                return e
        raise KeyError(name)

    # ---------------------------------------------------------------------------------------------- structure
    def compile(self):
        if self._compiled:
            return
        nodes = []
        seen = set()
        for e in self.elements:
            for n in e.nodes:
                if n not in self.grounds and n not in seen:
                    seen.add(n)
                    nodes.append(n)
        self.node_names = nodes
        names, kinds, atol_x = list(nodes), ["v"] * len(nodes), [None] * len(nodes)
        node_row = [True] * len(nodes)
        index = {n: i for i, n in enumerate(nodes)}
        for e in self.elements:
            idx = []
            for suffix, kind, at in e.internal:
                idx.append(len(names))
                names.append(f"{e.name}.{suffix}")
                kinds.append(kind)
                atol_x.append(at)
                node_row.append(kind == "v")
            e._internal_idx = idx
        self.N = N = len(names)
        for e in self.elements:
            e.idx = np.array([N if n in self.grounds else index[n] for n in e.nodes] + e._internal_idx, int)
            e.node_mask = np.array([True] * e.n_term + [k == "v" for _, k, _ in e.internal])
            e.term_mask = np.array([n not in self.grounds for n in e.nodes] + [False] * len(e.internal))
            m = e.idx.size
            e._rr = np.repeat(e.idx, m)
            e._cc = np.tile(e.idx, m)
        self.names, self.kinds, self._atol_x = names, kinds, atol_x
        self.node_row = np.array(node_row)
        self._index = {n: i for i, n in enumerate(names)}
        self.nonlinear = [e for e in self.elements if not e.linear]
        self.linear_els = [e for e in self.elements if e.linear]
        self._compiled = True
        self._rebuild()

    def node(self, name) -> int:
        """The index of a node (or of an internal unknown "<element>.<suffix>") in x; ground: -1."""
        self.compile()
        if str(name) in self.grounds:
            return -1
        return self._index[str(name)]

    @property
    def unknowns(self) -> list[str]:
        self.compile()
        return list(self.names)

    def _rebuild(self):
        N = self.N
        Cl, Gl = np.zeros((N + 1, N + 1)), np.zeros((N + 1, N + 1))
        for e in self.linear_els:
            C, G = e.matrices()
            e._C, e._G = C, G
            np.add.at(Cl, (e._rr, e._cc), C.ravel())
            np.add.at(Gl, (e._rr, e._cc), G.ravel())
        old = getattr(self, "_Cl", None)
        if old is None or old.shape != Cl.shape or not (np.array_equal(old, Cl) and np.array_equal(self._Gl, Gl)):
            self._lin_version = getattr(self, "_lin_version", 0) + 1
        self._Cl, self._Gl = Cl, Gl
        # large circuits: the linear part's products by sparse matrices (a line's pole states are sparse)
        self._Cs, self._Gs = (csr_matrix(Cl), csr_matrix(Gl)) if N >= FACTORED_MIN_N else (Cl, Gl)
        self._sources = [e for e in self.linear_els if type(e).source is not Element.source]
        # the unknowns that nonlinear elements touch (the low-rank part of a factored solve)
        S = sorted({int(k) for e in self.nonlinear for k in e.idx if k < N})
        self._S = np.array(S, int)
        pos = {k: i for i, k in enumerate(S)}
        for e in self.nonlinear:
            e._spos = np.array([pos.get(int(k), -1) for k in e.idx], int)
        self._lin_state_cols = np.any(Cl[:N, :N] != 0.0, axis=0)
        # the independent waveforms the transient resolves between their corners (the sources' test)
        self._waves = [(e.name, w, kind) for e in self.elements for w, kind in e.waveforms()]

    def _atol(self, vabstol, iabstol):
        return np.array([vabstol if k == "v" else iabstol if k == "i" else (a if a is not None else iabstol)
                         for k, a in zip(self.kinds, self._atol_x)])

    def _check_topology(self, dc: bool):
        """Refusals before a solve: nodes without a path to ground; loops of ideal sources."""
        self.compile()
        N = self.N
        uf = _UF(N + 1)
        key = "dc" if dc else "any"
        for e in self.elements:
            for i, j in e.links()[key]:
                uf.union(int(e.idx[i]), int(e.idx[j]))
        root = uf.find(N)
        bad = [n for k, n in enumerate(self.node_names) if uf.find(k) != root]   # terminals' nodes only
        if bad:
            msg = (T("nodes without a DC path to ground: {nodes}", nodes=bad) if dc
                   else T("nodes connected to nothing that fixes their voltage: {nodes}", nodes=bad))
            raise coded(ValueError(msg), "circuit.floating_node", nodes=bad)
        # loops of ideal sources
        uf = _UF(N + 1)
        if dc:
            for e in self.elements:
                for i, j in e.links()["short"]:
                    if not uf.union(int(e.idx[i]), int(e.idx[j])):
                        raise coded(ValueError(T("a loop of ideal voltage sources and inductors without resistance "
                                                 "through {element} (a short circuit at DC)", element=e.name)),
                                    "circuit.loop_of_sources", element=e.name)
        else:
            for e in self.elements:
                for i, j in e.links()["cap"]:
                    uf.union(int(e.idx[i]), int(e.idx[j]))
            for e in self.elements:
                for i, j in e.links()["vsrc"]:
                    if not uf.union(int(e.idx[i]), int(e.idx[j])):
                        raise coded(ValueError(T("a loop of ideal voltage sources and capacitors through "
                                                 "{element} (an impulsive current)", element=e.name)),
                                    "circuit.loop_of_sources", element=e.name)

    # ---------------------------------------------------------------------------------------------- evaluation
    def _eval_parts(self, x, t, ctx, base=None):
        """Global q, f at x (length N + 1, ground last) and the nonlinear elements' local Jacobians [(e, Jq, Jf)]. With
        ``base`` = (x₀ with the ground, the nonlinear elements' q₀) the charges are the differences q(x) − q(x₀), taken
        in each element before they are added at the nodes (``Transient._tr_bdf2``)."""
        xe = np.append(x, 0.0)
        q = self._Cs @ (xe if base is None else xe - base[0])
        f = self._Gs @ xe
        for e in self._sources:
            s = e.source(t, ctx.left)
            np.add.at(f, e.idx, s * ctx.scale)
        stamps = []
        for j, e in enumerate(self.nonlinear):
            ql, fl, Jql, Jfl = e.evaluate(xe[e.idx], t, ctx)
            np.add.at(q, e.idx, ql if base is None else ql - base[1][j])
            np.add.at(f, e.idx, fl)
            stamps.append((e, np.asarray(Jql, float), np.asarray(Jfl, float)))
        return q, f, stamps

    def _eval_from_stamps(self, stamps):
        """(None, None, dq/dx, df/dx) of the whole circuit from the nonlinear stamps (length N)."""
        N = self.N
        if not stamps:
            return None, None, self._Cl[:N, :N], self._Gl[:N, :N]
        Jq, Jf = self._Cl.copy(), self._Gl.copy()
        for e, Jql, Jfl in stamps:
            np.add.at(Jq, (e._rr, e._cc), Jql.ravel())
            np.add.at(Jf, (e._rr, e._cc), Jfl.ravel())
        return None, None, Jq[:N, :N], Jf[:N, :N]

    def _eval(self, x, t, ctx, gmin=0.0):
        """Global q, f, dq/dx, df/dx at x (length N)."""
        N = self.N
        q, f, stamps = self._eval_parts(x, t, ctx)
        if stamps:
            Jq, Jf = self._Cl.copy(), self._Gl.copy()
            for e, Jql, Jfl in stamps:
                np.add.at(Jq, (e._rr, e._cc), Jql.ravel())
                np.add.at(Jf, (e._rr, e._cc), Jfl.ravel())
        else:
            Jq, Jf = self._Cl, self._Gl
        q, f, Jq, Jf = q[:N], f[:N], Jq[:N, :N], Jf[:N, :N]
        if gmin:
            nr = self.node_row
            f = f + gmin * np.where(nr, x, 0.0)
            Jf = Jf + np.diag(np.where(nr, gmin, 0.0))
        return q, f, Jq, Jf

    def _elem_qf(self, e, xe, t, left, scale=1.0):
        """An element's local q, f, dq/dx at the extended state xe (bookkeeping: no limiting)."""
        xl = xe[e.idx]
        if e.linear:
            f = e._G @ xl
            s = e.source(t, left)
            if s is not None:
                f = f + s * scale
            return e._C @ xl, f, e._C
        q, f, Jq, _ = e.evaluate(xl, t, Ctx(left=left, scale=scale, nolimit=True))
        return np.asarray(q, float), np.asarray(f, float), np.asarray(Jq, float)

    def _newton(self, x, t, left, a, rhs, tol_fn, maxit, *, scale=1.0, gmin=0.0, mode="tran"):
        """Solve q(x) + a f(x) = rhs (a = None: f(x) = 0, the DC problem). Returns (x, iterations)."""
        x = np.array(x, float)
        for it in range(maxit):
            ctx = Ctx(left=left, scale=scale, first=(it == 0), mode=mode)
            q, f, Jq, Jf = self._eval(x, t, ctx, gmin)
            if a is None:
                R, J = f, Jf
            else:
                R, J = q + a * f - rhs, Jq + a * Jf
            if not np.all(np.isfinite(R)) or not np.all(np.isfinite(J)):
                raise _NoConvergence
            try:
                dx = _solve(J, -R)
            except np.linalg.LinAlgError:
                raise _NoConvergence
            if not np.all(np.isfinite(dx)):
                raise _NoConvergence
            x_old, x = x, x + dx
            if not self.nonlinear:
                return x, it + 1
            if not ctx.limited and (np.all(np.abs(dx) <= tol_fn(x)) or _at_roundoff(R, J, x_old, rhs, tol_fn(0.0 * x))):
                return x, it + 1
        raise _NoConvergence

    # ---------------------------------------------------------------------------------------------- results
    def _element_report(self, x, t, left, kdot=None, scale=1.0):
        """Per element: terminal currents (reported), power p = Σ_node-rows v·(f + q̇)."""
        xe = np.append(x, 0.0)
        cur, pw = {}, {}
        for e in self.elements:
            q, f, _ = self._elem_qf(e, xe, t, left, scale)
            i = f + (kdot[e.name] if kdot is not None else 0.0)
            cur[e.name] = e.currents(i)
            pw[e.name] = float(np.sum(xe[e.idx][e.node_mask] * i[e.node_mask]))
        return cur, pw

    @staticmethod
    def _tellegen(pw: dict) -> float:
        vals = np.array(list(pw.values()), float)
        if not np.all(np.isfinite(vals)):
            return math.inf
        big = float(np.max(np.abs(vals))) if vals.size else 0.0
        return abs(float(vals.sum())) / big if big > 0 else 0.0

    def _views(self, x):
        x = np.asarray(x)
        v = {n: x[..., self._index[n]] for n in self.node_names}
        for g in self.grounds:
            v[g] = np.zeros(x.shape[:-1]) if x.ndim > 1 else 0.0
        return v

    # ---------------------------------------------------------------------------------------------- DC
    def dc(self, t: float = 0.0, *, left: bool = False, x0=None, reltol: float = 1e-9, vabstol: float = 1e-12,
           iabstol: float = 1e-15, maxit: int = 100) -> dict:
        """The DC operating point at time t (sources at t, or just before t with ``left``): dict(x, v (node →
        voltage), i (element → current), p (element → absorbed power), iterations, method ("newton", "gmin",
        "source"), tellegen (|Σp|/max|p|), names)."""
        self.compile()
        for e in self.elements:
            if e.piecewise and e.update(t, left):
                pass
        self._rebuild()
        self._check_topology(dc=True)
        atol = self._atol(vabstol, iabstol)
        tol_fn = lambda x: reltol * np.abs(x) + atol  # noqa: E731
        x = np.zeros(self.N) if x0 is None else np.array(x0, float)
        total = 0
        method = "newton"
        try:
            x, n = self._newton(x, t, left, None, None, tol_fn, maxit, mode="dc")
            total += n
            if not self._dc_balanced(x, t, left, iabstol):
                raise _NoConvergence
        except _NoConvergence:
            x, total, method = self._dc_homotopy(t, left, tol_fn, maxit)
            if not self._dc_balanced(x, t, left, iabstol):
                raise coded(RuntimeError(T("no DC operating point found at t = {t:.6g} s (Newton, gmin stepping and "
                                           "source stepping failed)", t=float(t))), "circuit.no_dc")
        cur, pw = self._element_report(x, t, left)
        return {"x": x, "v": self._views(x), "i": cur, "p": pw, "iterations": total, "method": method,
                "tellegen": self._tellegen(pw), "names": list(self.names), "t": float(t)}

    #: a DC solution's equations must balance to this fraction of the magnitudes of their own terms
    DC_BALANCE = 1e-6

    def _dc_balanced(self, x, t, left, iabstol: float = 0.0) -> bool:
        """Kirchhoff's current law at every node of the DC solution that two or more elements meet, against the sum of
        the magnitudes of their currents there and the solver's absolute current tolerance: |f_k| ≤ DC_BALANCE Σ_e
        |f_e,k| + ``iabstol`` (+ 1e-300; ``dc`` passes its own ``iabstol``, 10⁻¹⁵ A by default). (An element's own rows,
        a branch equation or a device's internal node, are one term each: their balance is Newton's step test.)
        [error in earlier] (EX3 s32) Newton's step test alone accepted a bridge on a floating supply at ~1e11 V, where
        the Jacobian's enormous entries made the steps small while the nodes were unbalanced at the order of their
        currents. [error in earlier] (review R-S4a D4) without the absolute floor a node where one element carries only
        its rounding current (|f| ~ 10⁻¹⁷ A) and no other element any (the test then reads |f| ≤ 10⁻⁶ |f|) refused every
        state: S27's artificial cell with the switch open and the voltmeter across the source and the ammeter, S24's
        voltmeter in series beside an ohmmeter. The floor is per node and in amperes, the unit of a node row (a floor
        scaled by the circuit's largest term of any row, the review found, would let a node held only by 1 TΩ paths
        beside a 3 A load sit volts off its solution)."""
        xe = np.append(np.asarray(x, float), 0.0)
        if not np.all(np.isfinite(xe)):
            return False
        R = np.zeros(self.N + 1)
        S = np.zeros(self.N + 1)
        n = np.zeros(self.N + 1, int)
        for e in self.elements:
            _, f, _ = self._elem_qf(e, xe, t, left)
            if not np.all(np.isfinite(f)):
                return False
            np.add.at(R, e.idx, f)
            np.add.at(S, e.idx, np.abs(f))
            np.add.at(n, np.unique(e.idx), 1)
        test = np.asarray(self.node_row, bool) & (n[:self.N] >= 2)
        return bool(np.all((np.abs(R[:self.N]) <= self.DC_BALANCE * S[:self.N] + float(iabstol) + 1e-300) | ~test))

    def _dc_homotopy(self, t, left, tol_fn, maxit):
        total = 0
        # gmin stepping: 1e-2 S down to 1e-12 S, then without
        x = np.zeros(self.N)
        try:
            for gmin in [10.0 ** -k for k in range(2, 13)] + [0.0]:
                x, n = self._newton(x, t, left, None, None, tol_fn, maxit, gmin=gmin, mode="dc")
                total += n
            return x, total, "gmin"
        except _NoConvergence:
            pass
        # source stepping
        x = np.zeros(self.N)
        lam, dlam = 0.0, 0.1
        try:
            x, n = self._newton(x, t, left, None, None, tol_fn, maxit, scale=0.0, mode="dc")
            total += n
        except _NoConvergence:
            raise coded(RuntimeError(T("no DC operating point found at t = {t:.6g} s (Newton, gmin stepping and "
                                       "source stepping failed)", t=float(t))), "circuit.no_dc")
        while lam < 1.0:
            nxt = min(1.0, lam + dlam)
            try:
                x1, n = self._newton(x, t, left, None, None, tol_fn, maxit, scale=nxt, mode="dc")
                total += n
                x, lam, dlam = x1, nxt, min(2.0 * dlam, 0.5)
            except _NoConvergence:
                dlam /= 4.0
                if dlam < 1e-6:
                    raise coded(RuntimeError(T("no DC operating point found at t = {t:.6g} s (Newton, gmin stepping "
                                               "and source stepping failed)", t=float(t))), "circuit.no_dc")
        return x, total, "source"

    # ---------------------------------------------------------------------------------------------- AC
    def ac(self, freqs, *, at=None) -> dict:
        """The small-signal response at the frequencies ``freqs`` (Hz), linearised at the operating point ``at`` (a
        ``dc`` result or an x; default ``dc()``), driven by the sources' ``ac`` amplitudes: dict(f, x (complex,
        n_f × N), v (node → complex array), i (element → complex terminal current), names)."""
        self.compile()
        if at is None:
            at = self.dc()
        x0 = np.asarray(at["x"] if isinstance(at, dict) else at, float)
        t0 = float(at.get("t", 0.0)) if isinstance(at, dict) else 0.0
        _, _, Jq, Jf = self._eval(x0, t0, Ctx(nolimit=True, mode="ac"))
        N = self.N
        s = np.zeros(N + 1, complex)
        for e in self.elements:
            a = e.ac_source()
            if a is not None:
                np.add.at(s, e.idx, a)
        s = s[:N]
        freqs = np.atleast_1d(np.asarray(freqs, float))
        X = np.zeros((freqs.size, N), complex)
        for k, fr in enumerate(freqs):
            X[k] = _solve(1j * 2.0 * math.pi * fr * Jq + Jf, -s)
        # element currents: the linearised local stamps
        xe0 = np.append(x0, 0.0)
        cur = {}
        for e in self.elements:
            if e.linear:
                Cl, Gl = e._C, e._G
            else:
                _, _, Cl, Gl = e.evaluate(xe0[e.idx], t0, Ctx(nolimit=True, mode="ac"))
            a = e.ac_source()
            Xe = np.concatenate([X, np.zeros((freqs.size, 1))], axis=1)[:, e.idx]
            w = 2.0j * math.pi * freqs[:, None]
            il = Xe @ np.asarray(Gl, float).T + w * (Xe @ np.asarray(Cl, float).T) + (0 if a is None else a)
            cur[e.name] = il[:, 0] if e.n_term == 2 else il[:, :e.n_term]
        return {"f": freqs, "x": X, "v": self._views(X), "i": cur, "names": list(self.names)}

    # ---------------------------------------------------------------------------------------------- transient
    def transient(self, t_end: float, **kw) -> "Transient":
        """A stream of states from ``t0`` (default 0) to ``t_end`` (see ``Transient``); ``.advance(t)`` steps it in
        chunks, ``.run()`` to the end."""
        tr = Transient(self, t_end, **kw)
        self.last = tr
        return tr

    def energy(self) -> dict:
        """The energy ledger of the last transient run (``Transient.energy``)."""
        if self.last is None:
            raise ValueError("no transient run yet")
        return self.last.energy()

    # ---------------------------------------------------------------------------------------------- periodic
    def periodic(self, period: float, *, tol: float = 1e-6, max_periods: int = 400, warmup: int = 1,
                 method: str = "shooting", t_points: int = 0, **kw) -> dict:
        """The periodic steady state of a circuit driven with period ``period``.

        ``warmup`` periods from the start, then periods from the state x at the period's start until
        max_k |x_k(T) − x_k(0)| / (max over the period of |x_k| + abstol_k/tol) ≤ tol (the residual, taken from an
        adaptive run with the transient's tolerances; it cannot fall below their integration error). ``method="run"``:
        each period starts where the last ended. ``method="shooting"`` (default): between adaptive periods, Newton's
        method on Φ_G(x) − x, Φ_G the transient over one period on the time grid G of the last adaptive period
        (fixed, so that Φ_G is smooth), its Jacobian by finite differences (N + 1 runs per iteration). Returns
        dict(x0, t0, residual, periods (transient periods run, all kinds), iterations, last (the final adaptive
        period, ``t_points`` samples if given, else every step), method). Elements with a per-step state (``snapshot``,
        ``restore``: a hysteretic core) continue it from period to period with ``method="run"``; shooting is refused
        for them (``circuit.periodic_held_state``, the module's docstring)."""
        self.compile()
        T_ = _positive("periodic", "period", period)
        # elements with a per-step state (a hysteretic core, EX4 E-K): every trial period starts from the state at the
        # start of the period being iterated, not from where the last trial left it
        held = [e for e in self.elements if hasattr(e, "snapshot")]
        if held and method == "shooting":
            # [neutral] (EX4 E-H) measured on a 500-turn coil on LD's core fed through 100 Ω at 50 Hz: with the state
            # renewed at each adaptive period's end, Newton on x converged in every unknown but the flux, whose
            # change over the period stayed at 3.9e-3 of its scale (the map's slope in the flux, 0.62 by finite
            # differences, does not hold for a finite step: the start's commit moves the cells, the drift follows the
            # history); E-K's shooting with the state fixed after the warm-up: 6.4e-5 (2.5 Ω coil alone) and 0.0097
            # (through 100 Ω) after 200 periods, while "run" converged in 13 periods
            raise coded(ValueError(T("the periodic steady state by shooting is not available with {names}: an element "
                                     "whose state advances per step (a hysteretic core) keeps a history that the "
                                     "shooting's unknowns do not hold; use method=\"run\"",
                                     names=", ".join(e.name for e in held))),
                        "circuit.periodic_held_state", elements=[e.name for e in held])
        start = kw.pop("start", "dc")
        kw.pop("t0", None)
        tr = Transient(self, warmup * T_, start=start, **kw)
        tr.run()
        t_w = warmup * T_
        state0 = {e.name: e.snapshot() for e in held}

        def restore():
            for e in held:
                e.restore(state0[e.name])
        x = tr.x.copy()
        atol = tr.atol
        runs = warmup
        tp = None if not t_points else np.linspace(t_w, t_w + T_, int(t_points))

        def adaptive(x0):
            restore()
            r = Transient(self, t_w + T_, t0=t_w, start=x0, t_points=tp, **kw)
            return r, r.run()

        def on_grid(x0, grid):
            kg = {k: v for k, v in kw.items() if k not in ("h0", "hmax", "hmin")}
            r = Transient(self, t_w + T_, t0=t_w, start=x0, grid=grid, record=False, **kg)
            r.run()
            return r

        it, res = 0, math.inf
        while runs < max_periods:
            r, out = adaptive(x)
            runs += 1
            x0 = r.x_start
            amp = np.maximum(np.max(np.abs(out["x"]), axis=0) if out["x"].size else 0.0,
                             np.maximum(np.abs(x0), np.abs(r.x)))
            wts = amp + atol / tol
            res = float(np.max(np.abs(r.x - x0) / wts))
            if res <= tol:
                return {"x0": x0, "t0": t_w, "residual": res, "periods": runs, "iterations": it, "last": out,
                        "method": method, "run": r}
            if method == "run":
                x = r.x.copy()
                state0 = {e.name: e.snapshot() for e in held}     # the next period starts where this one ended
                continue
            if method != "shooting":
                raise ValueError(f"unknown method {method!r}")
            grid = np.array(r.step_times)
            N = self.N
            for _ in range(20):
                rg = on_grid(x, grid)
                runs += 1
                x0, F0 = rg.x_start, rg.x - rg.x_start
                if np.max(np.abs(F0) / wts) <= 1e-3 * tol or runs >= max_periods:
                    break
                J = np.zeros((N, N))
                for k in range(N):
                    dk = 1e-6 * wts[k]
                    xp = x0.copy()
                    xp[k] += dk
                    rp = on_grid(xp, grid)
                    runs += 1
                    J[:, k] = ((rp.x - rp.x_start) - F0) / dk
                x = x0 + np.linalg.lstsq(J, -F0, rcond=None)[0]
            it += 1
        raise coded(RuntimeError(T("the periodic steady state did not converge in {n:d} periods (residual "
                                   "{res:.3g})", n=runs, res=res)), "circuit.no_convergence")
# ------------------------------------------------------------------------------------------------ transient stream
class Transient:
    """The transient of a ``Circuit`` from t0 to t_end by TR-BDF2 (see the module's docstring).

    Parameters: ``t0``; ``start`` "dc" (the operating point just before t0), "zero" (every charge and flux 0) or an x;
    ``t_points`` (the times to report: each is landed on exactly, no interpolation; default: every step);
    ``reltol`` 1e-6, ``vabstol`` 1e-9 V, ``iabstol`` 1e-12 A; ``error_norm`` "all" (every unknown in the local error
    test) or "states" (the algebraic unknowns left out); ``hmax``, ``hmin``, ``h0``; ``h_fixed`` (no error control:
    every step h_fixed, for order tests); ``grid`` (steps landing on these times, no error control: the periodic
    state's shooting); ``breakpoints`` (extra times); ``events`` [(t, fn(circuit)), ...] (actions at t, then a
    re-initialisation); ``record`` (False: keep only the state and the ledger); ``solver`` "auto" | "dense" |
    "factored" (the module's docstring); ``resolve_sources`` (default True: the sources' test). A requested time or
    stop within 1e-13·|t| of the present time is reached without a step (``stats["snapped"]``).

    ``advance(t_until)`` returns a chunk: dict(t, x (n × N), v (node → array), i (element → array of its
    current(s)), p (element → absorbed power), h (each reported step's size), tellegen (|Σp|/max|p| per reported
    point), tellegen_excess (the same beyond the step's rounding allowance), events [dict(t, element, kind, ...)]);
    ``run()`` the rest as one chunk. ``energy()`` the ledger; ``tellegen``, ``tellegen_excess``, ``tellegen_rounding``
    the run's balances; ``stats`` the counts of steps, rejections (by the error test, by the sources alone, by Newton),
    Newton iterations, stall re-initialisations and steps with a rounding allowance above 10⁻⁶; ``act(fn)`` applies an
    action now."""

    #: elements with a state that advances once per accepted step (a hysteretic core, EX4 E-K): their ``commit(x, t)``
    #: is called at the start and after every accepted step and returns the energy dissipated in the step (J), which
    #: enters the element's ledger as dissipated; ``snapshot()``/``restore(s)`` let the periodic state restart a period
    commits_states = True

    def __init__(self, circuit: Circuit, t_end: float, *, t0: float = 0.0, start="dc", t_points=None,
                 reltol: float = 1e-6, vabstol: float = 1e-9, iabstol: float = 1e-12, hmax: float | None = None,
                 hmin: float | None = None, h0: float | None = None, h_fixed: float | None = None, grid=None,
                 breakpoints=(), events=(), record: bool = True, maxit: int = 30, error_norm: str = "all",
                 solver: str = "auto", resolve_sources: bool = True):
        c = circuit
        c.compile()
        if error_norm not in ("all", "states"):
            raise ValueError(f"error_norm must be 'all' or 'states', not {error_norm!r}")
        if solver not in ("auto", "dense", "factored"):
            raise ValueError(f"solver must be 'auto', 'dense' or 'factored', not {solver!r}")
        self.error_norm = error_norm
        self.resolve_sources = bool(resolve_sources)
        self._wmax: dict = {}
        self._factored = solver == "factored" or (solver == "auto" and c.N >= FACTORED_MIN_N)
        self._fac: dict = {}
        self._rc = None
        c.compile()
        self.c = c
        self.t0, self.t_end = float(t0), float(t_end)
        if not self.t_end > self.t0:
            raise _bad("transient", "t_end − t0", self.t_end - self.t0, "> 0")
        self.reltol = _positive("transient", "reltol", reltol)
        self.atol = c._atol(vabstol, iabstol)
        self._src_atol = {"v": float(vabstol), "i": float(iabstol)}
        span = self.t_end - self.t0
        self.hmax = float(hmax) if hmax else span
        self.hmin = float(hmin) if hmin else max(1e-15 * max(abs(self.t_end), span), 1e-30)
        self.h_fixed = None if h_fixed is None else _positive("transient", "h_fixed", h_fixed)
        self.grid = None if grid is None else np.sort(np.asarray(grid, float))
        self._h_last = 0.0
        self._grid_i = 0
        self._grid_h = None
        self.step_times: list[float] = []
        self.maxit = int(maxit)
        self.record = bool(record)
        self.t_points = None if t_points is None else np.sort(np.asarray(t_points, float))
        self._tp_i = 0
        self.user_breaks = sorted(float(b) for b in breakpoints)
        self.user_events = sorted(((float(tk), fn) for tk, fn in events), key=lambda p: p[0])
        self.t = self.t0
        self.stats = {"steps": 0, "rejected_error": 0, "rejected_newton": 0, "newton": 0, "restarts": 0,
                      "events": 0, "factorisations": 0, "snapped": 0, "stall_restarts": 0, "rejected_source": 0}
        self.stall_times: list[float] = []
        self._stall_t, self._stall_k = None, 0
        self._limited = [e for e in c.nonlinear if isinstance(e, VSource) and e.r_out == 0.0]
        self._cols = []               # (state, the unknowns charges depend on there): ``_charged``
        self._recovering = False      # after a stall the time of its re-initialisation, until a step spans the floor
        self._excess_max = 0.0        # Tellegen's largest |Σp| beyond a step's rounding allowance
        self._round_max = 0.0         # the largest rounding allowance of a step
        self.stats["rounding_steps"] = 0
        # the start
        for e in c.elements:
            if e.piecewise:
                e.update(self.t0, left=True)
        c._rebuild()
        if isinstance(start, str) and start == "dc":
            x = c.dc(self.t0, left=True)["x"]
        elif isinstance(start, str) and start == "zero":
            x = np.zeros(c.N)
        else:
            x = np.array(start, float)
            if x.shape != (c.N,):
                raise ValueError(f"start must be 'dc', 'zero' or an array of {c.N} values")
        self.x = x
        self.h = float(h0) if h0 else (self.h_fixed or min(self.hmax, 1e-5 * span))
        self._pending_restart = True
        self._jump_events: list = []
        self._g_ev = self._rest_events()      # the start's left limit: an event already true at t0 fires there
        self._restart()
        self._commit_states(self.t0)          # a hysteretic state follows the start (EX4 E-K)
        self.x_start = self.x.copy()
        self.ledger = {e.name: {"absorbed": 0.0, "dissipated": 0.0, "generated": 0.0,
                                "stored_start": e.stored(self._xe()[e.idx]), "accounted": e.energy_accounted}
                       for e in c.elements}
        self._first_chunk = True
        self._sum_max, self._p_max = 0.0, 0.0

    # ------------------------------------------------------------------------------------------------- helpers
    def _commit_states(self, t) -> dict:
        """Commit the states of the elements that keep one per accepted step (``commits_states``); {name: energy
        dissipated in the step (J)}."""
        xe = self._xe()
        out = {}
        for e in self.c.nonlinear:
            commit = getattr(e, "commit", None)
            if commit is not None:
                out[e.name] = float(commit(xe[e.idx], t))
        return out

    def _xe(self, x=None):
        return np.append(self.x if x is None else x, 0.0)

    def _rest_events(self) -> dict:
        """The device events' functions at the de-energised state (every unknown 0: no charge, flux, current or
        temperature rise) at t0 — the left limit of the jump to the first consistent state, so that ``_restart`` fires
        at t0 every event whose function is negative at rest and ≥ 0 at the start (a cell shorted from t = 0 is beyond
        its data from the start; an event that is ≥ 0 at rest too, such as a «within the data» return, does not fire).
        [error in earlier] (review R-E4a S1(b)) the first re-initialisation had no left limit, so such events never
        fired. An element whose events are not defined at the de-energised state gets none at the start."""
        xe = np.zeros(self.c.N + 1)
        out = {}
        for e in self.c.nonlinear:
            try:
                with np.errstate(all="ignore"):
                    g = np.asarray(e.events(xe[e.idx], self.t0), float)
            except (ArithmeticError, ValueError):
                continue
            if g.size and np.all(np.isfinite(g)):
                out[e.name] = g
        return out

    # (defaults for a transient pickled by an earlier version)
    _cols, _stall_t, _stall_k, _limited, _located = (), None, 0, (), 0.0
    #: the time the state stands at while the run's own time has moved on without a step (``_move_to``)
    _moved_from = None

    #: Newton's relative tolerance at most, whatever ``reltol`` is (``_tol``)
    NEWTON_RELTOL = 1e-6
    #: and on a node 1 mV at most, far below a junction's N·V_t at any voltage (reached above 1 kV)
    NEWTON_VSTEP = 1e-3
    #: the last step of a stage accepted at the rounding of its residual: at most this on the nodes, V (``_newton``)
    NODE_ROUNDING = 1e-2

    def _tol(self, x):
        """Newton's tolerance of a stage: ``reltol``, at most ``NEWTON_RELTOL``, of |x|, plus abstol. [error in earlier]
        (STATUS V61 (cl)) it was ``reltol``·|x| at any ``reltol``: 0.4 V on a node at 400 V at 10⁻³, where a junction's
        current changes e-fold in N·V_t = 0.03 V. Newton comes down an exponential by N·V_t per iteration, so such a
        stage «converged» with its equations unsolved (5·10⁴ A of residual at a body diode), the error test saw nothing
        wrong with it, and u45's inverter lost up to 12 µs × 400 V at one commutation. At ``reltol`` ≤ 10⁻⁶ (the
        default) nothing changes below 1 kV. On a node it is ``NEWTON_VSTEP`` at most: 10⁻⁶·|v| alone comes near N·V_t
        again at tens of kV (at 30 kV and ``reltol`` 10⁻³ 9 random half bridges of 32 had a stage off by more than 1 %
        of the load's current: review circuit-newton, N-2; now none, in as many steps), and a state that an
        ill-conditioned step had thrown to 10⁹ V was accepted there with a tolerance of kilovolts (found 2026-12-28: a
        diode without RS and CJO behind a coupling capacitor of 4 mF; nonsense to the end of the run, seen only in
        ``tellegen_excess``)."""
        tol = min(self.reltol, self.NEWTON_RELTOL) * np.abs(x)
        return np.where(self.c.node_row, np.minimum(tol, self.NEWTON_VSTEP), tol) + self.atol

    #: re-initialisations in a row at one time that device events fired by the jumps may ask for (``_restart``)
    MAX_JUMP_RESTARTS = 20

    def _restart(self, stall: float = 0.0):
        """The consistent re-initialisation (``_reinit``) with the device events its jump fires: an event function
        that is negative before the re-initialisation (at the last accepted state, the left limit) and ≥ 0 after it
        fires at that time; an event that changes the equations asks for another re-initialisation at the same time,
        whose own jump is examined the same way (at most ``MAX_JUMP_RESTARTS``; then ``circuit.event_cascade``). The
        records wait in ``_jump_events`` for the chunk's ``events``. Every event function of an element that crosses
        in one jump fires (in the element's order), the crossings taken before any of them fires. [error in earlier]
        (EX4 E-Cell) a crossing was recorded only inside a step (``_crossing``): a jump across zero at a breakpoint —
        the cell's current from 0 to 10.9 A when a switch closes a short circuit, past its data's 2 A — was lost,
        because the re-initialisation recomputed the functions at the new state. Charges and fluxes are held by the
        re-initialisation, so an event of a state (a filament's temperature, a fuse's I²t, a core's flux) never
        crosses here; only events of algebraic quantities (currents, voltages) can."""
        g_left = getattr(self, "_g_ev", None)
        self._reinit(stall)
        if g_left is None:
            return
        for _ in range(self.MAX_JUMP_RESTARTS):
            hits = []
            for e in self.c.nonlinear:
                g0, g1 = g_left.get(e.name), self._g_ev.get(e.name)
                if g0 is not None and g1 is not None and g0.size == g1.size and g0.size:
                    hits += [(e, int(k)) for k in np.nonzero((g0 < 0.0) & (g1 >= 0.0))[0]]
            again = False
            for e, k in hits:
                rec = {"t": self.t, "element": e.name, **e.fire(k, self.t)}
                if not rec.pop("record", True):
                    continue            # a supply at its voltage again: the re-initialisation has seen to it
                again = rec.pop("restart", True) or again
                self.__dict__.setdefault("_jump_events", []).append(rec)   # (a transient pickled before EX4 lacks it)
                self.stats["events"] += 1
            if not again:
                return
            g_left = self._g_ev
            self._reinit(stall)
        raise coded(RuntimeError(T("device events at t = {t:.9g} s keep changing the circuit: {n:d} consistent "
                                   "re-initialisations in a row", t=self.t, n=self.MAX_JUMP_RESTARTS)),
                    "circuit.event_cascade", t=self.t)

    def _drain_jump_events(self, out):
        if getattr(self, "_jump_events", None):
            out["events"].extend(self._jump_events)
            self._jump_events.clear()

    def _reinit(self, stall: float = 0.0):
        """At a breakpoint or event: piecewise elements to their new state, consistent x⁺ and q̇⁺. The charges and
        fluxes are kept, but for the fast ones, which go through a time (``_spans``; at a stall, ``_stalled``, the time
        ``stall``) in two backward Euler steps of half of it, and those of the nodes of ideal sources
        (``_supernodes``). At the new state the charges without an ẋ are left out of q̇ (``_gone``); a supply found above
        its current limit is taken at the limit, and the state solved again.

        What is kept, fast or without charge is not a node but a combination of nodes (``_Split``): the charge of a
        group of nodes towards the rest, from the smallest capacitance to the largest. [error in earlier] (review
        circuit-newton, V-1 and its eighth and ninth rounds) Node by node a fast charge was first taken out of ∂q/∂x,
        and the combinations made of what was left. Its own share in its neighbours then stood there as a capacitance
        to the ground, or of another node, and Kirchhoff's law of a floating group was lost: the drain of a high-side
        switch behind 12 V stood thousands of volts off for a step, a snubber's node at 50 V for 33.3 V; and with
        the share given to the node it hung on, rectifier bridges were refused as if no equation fixed their nodes.

        [error in earlier] (the seventh round) The second step held the charges that relax slower than it, and a fast
        charge beside them settled towards nodes that stood still, without their C·dv/dt: a capacitor charged through a
        1N4007 beside a blocking MOSFET was refused as a stall. (EX3 u45 E3) A fast charge (a body diode reverse-biased by 385 V: dq/dv =
        TT·IS/nVt·e^(v/nVt) ≈ 1e-250 F) was held as a state; the row scaling of the split then multiplied the projected
        equations by 1e250 and the re-initialisation returned gate voltages of 1e212 V (the first step then failed at
        any h). Then such a charge was dropped, its row taken without q̇: a recovery whose rest was still above the
        floor changed nothing at its stall, and with a higher floor the charges of other elements were lost with it
        (review circuit-newton, the fifth round)."""
        c, t = self.c, self.t
        for e in c.elements:
            if e.piecewise:
                e.update(t, left=False)
        c._rebuild()
        c._check_topology(dc=False)
        ctx0 = Ctx(nolimit=True)
        q0, _, Jq, Jf = c._eval(self.x, t, ctx0)
        limits = [e for e in c.nonlinear if isinstance(e, VSource) and e.r_out == 0.0]
        # the supplies at their current limit: those that stand there now, then as the solutions tell, one changing over
        # at a time, the first in the circuit's order (what the others do depends on it; one may change back: Murty's
        # least-index rule for a linear complementarity problem); a set that comes back has no end
        xe = self._xe()
        at_limit = [e for e in limits if e.mode(xe[e.idx], t) == "cc"]
        tried = {frozenset(e.name for e in at_limit)}
        try:
            while True:
                sn = self._supernodes(Jq, at_limit)         # None but for ideal sources at nodes that hold charge
                charged = np.append(np.any(Jq != 0.0, axis=1), False)
                if sn is not None:
                    charged[sn.nodes] = True
                for e in limits:        # (one between nodes without charge changes over within Newton's iterations)
                    e.held_mode = ("cv" if sn is not None and e in sn.sources else
                                   "cc" if e in at_limit and np.any(charged[e.idx[:2]]) else None)
                x, sp, fast = self._consistent(sn, self.x, Jq, Jf, stall)
                if fast:                # what is left of a charge on its way out after one step has left after two
                    x, sp, _ = self._consistent(sn, x, Jq, Jf, stall)
                q, f, Jq1, Jf1 = c._eval(x, t, ctx0)
                over = [] if sn is None else self._impulses(sn, x, q0, q, Jq, Jq1, Jf1)
                if not over:
                    if not np.array_equal(Jq1, Jq):
                        sp = _Split(Jq1, None if sn is None else sn.S)
                    sp.gone = self._gone(sn, sp, x, f, Jq1, Jf1, max(stall, self.hmin))
                    if sn is None:      # q̇ has no component outside the range of dq/dx; ẋ: dq/dx ẋ = q̇
                        k = sp.project(-f)
                        xdot = sp.solve(k)
                    else:
                        f, k, xdot = self._source_currents(sn, x, f, Jq1, sp)
                        over = [e for e in sn.sources if e.i_limit is not None
                                and x[e.idx[2]] > e.i_limit * (1.0 + 1e-9) + self.atol[e.idx[2]]]
                xe = np.append(x, 0.0)
                over += [e for e in at_limit if e.held_mode == "cc" and xe[e.idx[0]] - xe[e.idx[1]]
                         > e.w.value(t) + 1e-6 * abs(e.w.value(t)) + self.atol[0]]      # (above its voltage)
                if not over:
                    break
                one = [e for e in limits if e in over][0]
                at_limit = [e for e in limits if (e in at_limit) != (e is one)]
                names = frozenset(e.name for e in at_limit)
                if names in tried:
                    raise coded(RuntimeError(T("no consistent state after the change at t = {t:.9g} s (Newton did not "
                                               "converge)", t=t)), "circuit.no_convergence")
                tried.add(names)
        finally:
            for e in limits:
                e.held_mode = None
        self.x, self.k, self._moved_from = x, k, None
        # per-element q, q̇ (q̇_e = dq_e/dx ẋ)
        xde = np.append(xdot, 0.0)
        xe = self._xe()
        self._eq, self._ek, self._ep, self._ed, self._eg = {}, {}, {}, {}, {}
        for e in c.elements:
            qe, fe, Jqe = c._elem_qf(e, xe, t, False)
            ke = Jqe @ xde[e.idx]
            self._eq[e.name], self._ek[e.name] = qe, ke
            self._ep[e.name] = float(np.sum(xe[e.idx][e.node_mask] * (fe + ke)[e.node_mask]))
            self._ed[e.name] = e.dissipated(xe[e.idx], t)
            self._eg[e.name] = e.generated(xe[e.idx], t)
        self._g_ev = {e.name: np.asarray(e.events(xe[e.idx], t), float) for e in c.nonlinear}
        self._pending_restart, self._located = False, 0.0
        self.stats["restarts"] += 1

    def _consistent(self, sn, x, Jq, Jf, stall):
        """(x⁺, the split of ∂q/∂x, whether a charge was fast) from the state x. ``Jq``, ``Jf``: ∂q/∂x and ∂f/∂x where
        the re-initialisation began, from which the combinations of equations are made: each charge or flux P1 q is
        kept, but for the fast ones (``_spans``), which go through a backward Euler step of half their time, P1 f +
        P1 (q − q(x))/span = 0; P2 f = 0 at the present time. With ``sn`` (``_supernodes``) the ideal sources stand at
        their present values, their currents left 0. The charges are differenced in each element (``_tr_bdf2``)."""
        c, t = self.c, self.t
        x, N, rc = x.copy(), c.N, self._rc
        held = () if sn is None else tuple(sn.currents)
        if rc is None or rc["held"] != held or rc["Jq"].shape != Jq.shape or not np.array_equal(rc["Jq"], Jq):
            # the split of dq/dx into its range and the rest (kept while dq/dx is unchanged: restarts are many)
            sp = _Split(Jq, None if sn is None else sn.S)
            P1, P2 = (sp.P1, sp.P2) if sn is None else (sp.P1 @ sn.S.T, sp.P2 @ sn.S.T)
            rc = self._rc = {"Jq": Jq.copy(), "split": sp, "P1": P1, "P2": P2, "lu": None, "J": None, "held": held}
        P1, P2 = rc["P1"], rc["P2"]
        span = 0.5 * self._spans(*self._sizes(sn, P1, Jq, Jf), stall)
        moves = span > 0.0
        fast = bool(np.any(moves))
        if sn is None and P1.shape[0] == N and not fast:
            return x, rc["split"], False
        rate = np.divide(1.0, span, out=np.ones(span.size), where=moves)
        x0, xe = x.copy(), np.append(x, 0.0)
        base = xe, [e.evaluate(xe[e.idx], t, Ctx(nolimit=True))[0] for e in c.nonlinear]
        own = np.zeros(N + 1)               # the nonlinear charges, whose rounding their differences carry
        for e, q in zip(c.nonlinear, base[1]):
            np.add.at(own, e.idx, 2.0 * np.abs(q))
        if sn is not None:
            x[sn.currents] = 0.0            # in none of the combinations: found from the nodes' own rows afterwards

        def fail():
            return coded(RuntimeError(T("no consistent state after the change at t = {t:.9g} s (Newton did not "
                                        "converge)", t=t)), "circuit.no_convergence")
        for it in range(4 * self.maxit):        # (a junction comes down its exponential by N·V_t per iteration)
            # the devices' limiting helps while the junctions settle; a trial state hundreds of volts away (a jump that
            # a supply's current limit then forbids) it would not reach in any number of iterations
            ctx = Ctx(first=(it == 0), nolimit=it >= 2 * self.maxit)
            q, f, stamps = c._eval_parts(x, t, ctx, base)
            q, f, (Jq_, Jf_) = q[:N], f[:N], c._eval_from_stamps(stamps)[2:]
            R = np.concatenate([rate * (P1 @ q) + moves * (P1 @ f), P2 @ f])
            J = np.vstack([rate[:, None] * (P1 @ Jq_) + moves[:, None] * (P1 @ Jf_), P2 @ Jf_])
            if not c.nonlinear:      # a linear circuit: the projected matrix is fixed with dq/dx, df/dx and the times
                if rc["lu"] is None or not np.array_equal(rc["J"], J):
                    sc = np.max(np.abs(J), axis=1)
                    sc[sc == 0.0] = 1.0
                    rc["lu"], rc["sc"], rc["J"] = lu_factor(J / sc[:, None], check_finite=False), sc, J
                    piv = np.abs(np.diag(rc["lu"][0]))
                    if not np.all(np.isfinite(piv)) or piv.min() <= 1e-14 * piv.max():
                        rc["lu"] = None
                        self._singular_restart(J, t)
                        raise fail()
                return x + lu_solve(rc["lu"], -R / rc["sc"], check_finite=False), rc["split"], fast
            shift = 0.0
            try:
                if sn is None:
                    dx = _solve(J, -R)
                else:
                    shift = sn.shift(x)
                    dx = shift + sn.S @ _solve(J @ sn.S, -R - J @ shift)
            except np.linalg.LinAlgError:
                if sn is None:
                    self._singular_restart(J, t)
                else:
                    self._singular_restart(J @ sn.S, t, sn.rest)
                raise fail()
            x_old, x = x, x + dx
            # the residual's rounding is that of the circuit's charges and currents before they are combined. A residual
            # at its rounding speaks for x only where the sources have their values, which it does not contain, and
            # where the step is a correction (thrown to 10³⁷ V, a state shrinks by half a step with a residual of 10⁻¹⁵)
            tol, amps = self._tol(x), np.abs(Jf_) @ np.abs(x_old)
            floor = np.concatenate([rate * (np.abs(P1) @ (np.abs(Jq_) @ np.abs(x_old - x0) + own[:N]))
                                    + moves * (np.abs(P1) @ amps), np.abs(P2) @ amps])
            if not ctx.limited and (np.all(np.abs(dx) <= tol) or np.all(np.abs(shift) <= tol)
                                    and np.all(np.abs(dx) <= 1e-3 * (1.0 + np.abs(x))) and np.all(np.abs(R) <=
                    np.maximum(1e-12 * (np.abs(J) @ np.abs(x_old)), 8 * np.finfo(float).eps * floor))):
                return x, rc["split"], fast
        raise fail()

    @staticmethod
    def _sizes(sn, P, Jq, Jf):
        """(the capacitance C, the conductance G) of each combination of equations in ``P``: the largest entries of
        P ∂q/∂x and P ∂f/∂x, the nodes that ideal sources join (``sn``) taken together."""
        return tuple(np.max(np.abs(P @ J if sn is None else P @ J @ sn.S), axis=1, initial=0.0) for J in (Jq, Jf))

    def _spans(self, C, G, stall):
        """For each combination of equations (``_sizes``) the time that a re-initialisation takes its charge over (in
        two backward Euler steps of half of it), 0 where the charge is held: ``hmin`` for one that relaxes faster than
        that, C < hmin G (no step of the run would see it move); at a stall the time ``stall`` for those that relax
        within ``STALL_RELAX`` of it."""
        return np.where(C < STALL_RELAX * stall * G, stall, np.where(C < self.hmin * G, self.hmin, 0.0))

    def _gone(self, sn, sp, x, f, Jq, Jf, span):
        """The combinations ``sp.P1`` without a charge at the new state x of a re-initialisation, whose fast charges
        went through the time ``span``: a charge gone there has no ẋ (q̇ over 10⁻³¹⁰ F). One that relaxes faster than
        ``span`` is a charge there only when it has begun to grow: a current of the size of its nodes' goes into it,
        f + q̇ = 0, and the steps moved it by no more than its capacitance holds."""
        P = sp.P1 if sn is None else sp.P1 @ sn.S.T
        C, G = self._sizes(sn, P, Jq, Jf)
        gone, i, nodes = (C < span * G) & (sp.at >= 0), np.abs(P @ f), np.abs(P) > 0.0
        ends = np.where(P @ Jq != 0.0, x, 0.0)          # the nodes its capacitances join, and the ground
        volts = np.max(ends, axis=1, initial=0.0) - np.min(ends, axis=1, initial=0.0)
        may = gone & (C >= 1e-12 * span * G) & (span * i <= C * (1.0 + volts))
        if np.any(may):
            xe, big = np.append(x, 0.0), np.zeros(x.size + 1)
            for e in self.c.elements:
                np.maximum.at(big, e.idx, np.abs(self.c._elem_qf(e, xe, self.t, False)[1]))
            gone &= ~(may & (i > 1e-3 * np.max(nodes * big[:-1], axis=1, initial=0.0)))
        return gone

    def _supernodes(self, Jq, at_limit=()):
        """For a re-initialisation: the ideal voltage sources that a node with charge hangs on (a rectifier or a bridge
        across a bus without resistance), taken out with their nodes; None when there is none. Such a source gives its
        node whatever charge the voltage asks for: the node's charge is not kept and the source's current, C·dv/dt,
        stands in no algebraic equation. The nodes such sources join move together (a supernode: one unknown and one
        equation, the sum of their Kirchhoff's laws, in which the sources' currents cancel; none with the ground among
        them), which leaves the rest without the sources' currents; these follow from the nodes' own rows
        (``_source_currents``). ``S``: Δx = S Δ(the unknowns kept, ``rest``); a supply in ``at_limit`` is a current
        source here. [error in earlier] (found 2026-12-28, processing STATUS V61 (cl); review circuit-newton, R-1, F-1,
        S-1) the node's charge was kept beside the source's voltage: one equation too many, and none for the current;
        its rounding decided between a refusal and any current: 5·10¹³ A where nothing jumps, −5·10²⁸ A at the edge
        12 → −5 V of the gates of a 400 V half bridge."""
        c, N = self.c, self.c.N
        charge = np.append(np.max(np.abs(Jq), axis=1, initial=0.0), 0.0)     # the ground's last
        if not c.nonlinear or not np.any(charge):
            return None
        joined: dict = {}
        for e in c.elements:
            if isinstance(e, VSource) and e.r_out == 0.0 and e not in at_limit:
                a, b = int(e.idx[0]), int(e.idx[1])
                joined.setdefault(a, []).append((b, e, -1.0))
                joined.setdefault(b, []).append((a, e, 1.0))
        S, kept, seen, tree, floating = np.eye(N), np.ones(N, bool), set(), [], []
        for start in joined:
            if start in seen:
                continue
            group, stack = {start}, [start]
            while stack:
                for m, _, _ in joined[stack.pop()]:
                    if m not in group:
                        group.add(m)
                        stack.append(m)
            seen |= group
            if not any(charge[n] for n in group):
                continue                        # no charge on it: an algebraic equation like any other
            root = N if N in group else max(group, key=lambda n: charge[n])
            done, order = {root}, [root]
            for n in order:                     # from the root outwards: (node, the one before it, source, sign)
                for m, e, sign in joined[n]:
                    if m not in done:
                        done.add(m)
                        order.append(m)
                        tree.append((m, n, e, sign))
            kept[[n for n in group if n != root]] = False
            if root != N:
                S[list(group), root] = 1.0
                floating.append((root, [n for n in group if n != root]))
        if not tree:
            return None
        currents = np.array([e.idx[2] for _, _, e, _ in tree])
        kept[currents] = False
        sign = np.array([s for *_, s in tree])
        # beyond[i]: the nodes that hang on the source i, seen from the root: its current is all theirs
        beyond, at = np.zeros((len(tree), N)), {m: i for i, (m, *_) in enumerate(tree)}
        for i in range(len(tree) - 1, -1, -1):
            m, n, _, _ = tree[i]
            beyond[i, m] = 1.0
            if n in at:
                beyond[at[n]] += beyond[i]

        def shift(x, v=None):
            """The change of the nodes that gives every source its voltage (or v), the rest at rest."""
            y = np.append(x, 0.0)
            v = [e.w.value(self.t) for _, _, e, _ in tree] if v is None else v
            for (m, n, _, s), u in zip(tree, v):
                y[m] = y[n] + s * u
            return y[:N] - x
        return SimpleNamespace(S=S[:, kept], rest=np.flatnonzero(kept), currents=currents, floating=floating,
                               nodes=np.array([m for m, *_ in tree]), sources=[e for _, _, e, _ in tree],
                               sign=sign, beyond=beyond, shift=shift)

    def _impulses(self, sn, x, q0, q, Jq0, Jq, Jf):
        """An ideal source that jumps with a charge on its nodes, an impulsive current, is refused naming it; the
        supplies whose current limit forbids the impulse are returned. The charge a source gives in the jump is the
        change of its nodes' charges; that which another node's jump sends through a capacitance too small to hold it
        (10⁻¹⁷ F) is let through: the source gives it, its own jump would not."""
        jump = sn.shift(np.where(np.isin(np.arange(x.size), sn.currents), 0.0, self.x))
        with np.errstate(all="ignore"):
            at_jump = self.c._eval(self.x + jump, self.t, Ctx(nolimit=True))[0]
        C, both = np.maximum(np.abs(Jq0), np.abs(Jq)), np.abs(self.x) + np.abs(x)
        small = (sn.beyond @ ((1e-9 * C + self.hmin * np.abs(Jf)) @ both)
                 + self.atol[sn.currents] * (self.t_end - self.t))
        # a stop within the time floor is reached without a step (``_move_to``): the nodes stand where the sources were
        # then. [error in earlier] (review circuit-newton, the tenth round) A bus that rose by 325 V in 1 µs at t = 1 s,
        # a reported point 5·10⁻¹⁴ s before a gate's edge: refused as a jump of the bus. What a source has moved by
        # meanwhile is let through up to about the run's tolerance of its voltage, or 10 mV (a real jump that small goes
        # through with it, its charge missing in the energy); more is a jump (a version of the fix let any change
        # within the floor through, 24 V in 5·10⁻¹⁴ s too: its eleventh round)
        if self._moved_from is not None:
            v0, v1 = (np.array([e.w.value(*a) for e in sn.sources]) for a in ((self._moved_from,), (self.t, True)))
            moved = np.fmin(np.abs(v1 - v0), np.fmax(self.reltol * np.fmax(np.abs(v0), np.abs(v1)), self.NODE_ROUNDING))
            small += moved.sum() * (sn.beyond @ C.sum(axis=1))
        # a supply that has just reached its voltage stands there to Newton's tolerance only, and above it by what it
        # gave at its limit in the time to which its arrival is located. [error in earlier] (found 2026-12-28) Without
        # the second a supply of 1.9 A on 24 pF was refused at t = 1 s, where 4 hmin are 4 fs: 0.15 mV
        limits = [e.i_limit for e in sn.sources if e.i_limit is not None]
        if limits:
            small += sn.beyond @ (C @ self._tol(both)) + sum(limits) * max(self._located, 4.0 * self.hmin)
        given = sn.sign * (sn.beyond @ (q - q0))
        put = (np.abs(given) > small) & ~(np.abs(sn.beyond @ (at_jump - q0)) <= small)
        limited = [e for i, e in enumerate(sn.sources) if put[i] and e.i_limit is not None and given[i] > 0.0]
        if np.any(put) and not limited:
            self._no_equation([sn.sources[i].name + ".i" for i in np.flatnonzero(put)], self.t)
        return limited

    def _source_currents(self, sn, x, f, Jq, split):
        """After a re-initialisation with ``_supernodes``: the ideal sources' currents, written into x, from the rows
        of the nodes behind them, i = ±Σ(f + q̇), q̇ = ∂q/∂x ẋ, ẋ from the charges' rows and the sources' own slopes;
        returns (f, q̇, ẋ) of the whole circuit."""
        N, t = self.c.N, self.t
        h = 1e-6 * max(self.t_end - t, self.hmin)
        xdot = sn.shift(np.zeros(N), [e.w.slope(t, h) for e in sn.sources])
        k = split.project(-(sn.S.T @ f))
        xdot += sn.S @ split.solve(k - sn.S.T @ (Jq @ xdot))
        x[sn.currents] = sn.sign * (sn.beyond @ (f + Jq @ xdot))
        f = self.c._eval(x, t, Ctx(nolimit=True))[1]
        full = np.zeros(N)
        full[sn.rest], full[sn.nodes] = k, -f[sn.nodes]
        for root, others in sn.floating:        # k is the sum over a floating group
            full[root] -= full[others].sum()
        return f, full, xdot

    def _singular_restart(self, J, t, unknowns=None):
        """The re-initialisation's matrix is singular: refuse naming the unknowns no equation fixes there
        (``circuit.singular_restart``). [error in earlier] (EX3 u45 E2) two inductors in series with no capacitance at
        their node were refused as «Newton did not converge»: the node's voltage enters only the inductors' flux
        equations (states) and its row only ties their currents (the index-2 structure of an inductor cut set); merge
        the inductances or give the node its capacitance."""
        sc = np.max(np.abs(J), axis=1)
        sc[sc == 0.0] = 1.0
        A = J / sc[:, None]
        cn = np.max(np.abs(A), axis=0)
        cn[cn == 0.0] = 1.0
        _, S, Vt = np.linalg.svd(A / cn[None, :])
        if S.size and S[-1] <= 1e-13 * S[0]:
            v = np.abs(Vt[-1] / cn)
            v = v / v.max()
            names = [self.c.unknowns[k if unknowns is None else unknowns[k]] for k in np.argsort(-v) if v[k] > 0.3]
            self._no_equation(names[:4], t)

    def _no_equation(self, names, t):
        raise coded(RuntimeError(T("no consistent state after the change at t = {t:.9g} s: no equation fixes "
                                   "{names} (an index-2 structure: inductors in series without a capacitance at "
                                   "their node, or an ideal voltage source across capacitances only)", t=t,
                                   names=", ".join(names))), "circuit.singular_restart", unknowns=names)

    def _next_stop(self):
        """(the next time a step must land on, whether it is a breakpoint needing a restart)."""
        t = self.t
        tb = min([e.next_break(t) for e in self.c.elements] + [self.t_end])
        for b in self.user_breaks:
            if b > t:
                tb = min(tb, b)
                break
        for tk, _ in self.user_events:
            if tk > t:
                tb = min(tb, tk)
                break
        restart = tb < self.t_end
        stop = tb
        if self.grid is not None:
            while self._grid_i < self.grid.size and self.grid[self._grid_i] <= t:
                self._grid_i += 1
            if self._grid_i < self.grid.size and self.grid[self._grid_i] < stop:
                stop, restart = float(self.grid[self._grid_i]), False
        if self.t_points is not None:
            while self._tp_i < self.t_points.size and self.t_points[self._tp_i] <= t:
                self._tp_i += 1
            if self._tp_i < self.t_points.size and self.t_points[self._tp_i] < stop:
                stop, restart = float(self.t_points[self._tp_i]), False
        if self._chunk_end < stop:
            stop, restart = self._chunk_end, False
        return stop, restart

    def _step(self, h, land_left, t1=None):
        """One TR-BDF2 step of size h from (t, x) to t1 (default t + h): returns (x_γ, x1, q̇_γ, q̇1, err,
        Newton iterations). An ideal supply that starts it at its current limit stays there to its end, above its
        voltage if need be: that it has reached the voltage is an event (``VSource.events``), at which the step is made
        to end. [error in earlier] (review circuit-newton, the seventh round) It changed over within the step: its
        current's jump there refused every step across it, down to steps of rounding noise, or Newton did not converge
        at the corner (a supply charging a capacitor with a series resistance through a diode)."""
        at_limit = [e for e in self._limited if self._g_ev[e.name][0] < 0.0]
        for e in at_limit:
            e.held_mode = "cc"
        try:
            return self._tr_bdf2(h, land_left, t1)
        finally:
            for e in at_limit:
                e.held_mode = None

    def _tr_bdf2(self, h, land_left, t1):
        """``_step``'s two stages, in the charges' differences from the step's start, each taken in its element.
        [error in earlier] (found processing the seventh round of review circuit-newton) The charges were added at the
        nodes first: the rounding of a large one, 10⁻²¹ C of 10 µF at 3 V, then differed between the two nodes it joins,
        and where these hang on the rest by little it stood there as a voltage ε q/(d h G), the larger the shorter the
        step: no step passed the error test or Newton's, and a shorter one still less. In an element's own difference
        it is the same at both nodes and cancels (as in SPICE, whose elements integrate their own charges)."""
        c, t, x, k1 = self.c, self.t, self.x, self.k
        dh = _D * h
        tg = t + GAMMA * h
        t1 = t + h if t1 is None else t1
        base = np.append(x, 0.0), [self._eq[e.name] for e in c.nonlinear]
        x_g, n1 = self._newton(x, tg, False, dh, dh * k1, base)
        k2 = c._eval_parts(x_g, tg, Ctx(nolimit=True), base)[0][:c.N] / dh - k1
        guess = x + (x_g - x) / GAMMA
        rhs = _W * h * (k1 + k2)
        x1, n2 = self._newton(guess, t1, land_left, dh, rhs, base)
        dq, _, stamps1 = c._eval_parts(x1, t1, Ctx(left=land_left, nolimit=True), base)
        k3 = (dq[:c.N] - rhs) / dh
        if self.h_fixed is not None:
            return x_g, x1, k2, k3, 0.0, n1 + n2
        est = h * (_E[0] * k1 + _E[1] * k2 + _E[2] * k3)
        Est = self._lsolve(dh, stamps1, est)
        self.last_est, self._last_x1 = Est, x1
        scale = self.reltol * np.maximum(np.abs(x), np.abs(x1)) + self.atol
        ratio = np.abs(Est) / scale
        states_only = self.error_norm == "states" or self._recovering
        err = float(np.max(ratio)) if ratio.size else 0.0
        if states_only or err > 1.0:        # the algebraic unknowns: those no charge or flux depends on
            algebraic = ~(self._charged(x, None) | self._charged(x1, stamps1))
            if self._recovering:        # and those that the stall's re-initialisation took to their rest
                C, G = (np.max(np.abs(J), axis=1, initial=0.0) for J in c._eval_from_stamps(stamps1)[2:])
                algebraic |= C < self._recovering * G
            if states_only:
                ratio[algebraic] = 0.0
            else:
                bad = np.flatnonzero(algebraic & (ratio > 1.0))
                if bad.size:
                    ratio[bad[np.abs(Est[bad]) <= self._est_rounding(dh, stamps1, x1, t1, h, bad)]] = 0.0
            err = float(np.max(ratio)) if ratio.size else 0.0
        self.last_source_err = self._source_err(t, t1, land_left) if self.resolve_sources else 0.0
        self.last_state_err = err
        return x_g, x1, k2, k3, max(err, self.last_source_err), n1 + n2

    def _est_rounding(self, dh, stamps, x1, t1, h, unknowns):
        """The rounding in the error estimates of the algebraic ``unknowns`` at a step's end (x1, t1): the estimate is
        made of differences of charges, which carry ``ROUNDING_K``·ε of their size whatever the step is, and a row w of
        J⁻¹ (J = ∂q/∂x + d h ∂f/∂x) gives them on, as a current of ε|q|/h. Summed element by element, so that what
        cancels in an element cancels here: Σ_e |w_eᵀ J_e||x_e| + Σ_nodes |w_k − c|(|q_e| + d h|f_e|) + d h Σ_sources
        |w||dV/dt||t| (the last: V is read at a time rounded to ε|t|), c the element's own best constant, as its node
        rows sum to 0.

        Never asked of a charge's or flux's unknown: its error is carried on by the run. [error in earlier] (review
        circuit-newton, the sixth round) The current of an ideal source, C·dv/dt of its node, was held to its tolerance
        on steps of 10⁻²⁰ s, where it is rounding (0.08 A against 10⁻³ asked): a 12 V half bridge of two IPP60R180P7 on
        an ideal bus stalled at its gates' edge and crept on by 10⁻²⁰ s a stall without end; the published engine
        refused it as a stall. (The seventh round) The first form of this bound, |J⁻¹|(|J||x| + |q|) for every unknown,
        excused real errors: 1 µF behind 5 mΩ discharged through 30 GΩ 1300·reltol off, a node of a 400 V group tied to
        the ground by 1 GΩ 16 % off. (The eighth) dV/dt is taken over the step: over 10⁻⁶ t it was the mean of a whole
        period of 1 MHz at 1 s, and an ideal source given by its values only was refused there as a stall."""
        J = self._jacobian(dh, stamps)
        unit = np.zeros((J.shape[0], unknowns.size))
        unit[unknowns, np.arange(unknowns.size)] = 1.0
        try:
            W = np.vstack([np.linalg.solve(J.T, unit), np.zeros(unknowns.size)])       # the ground's row last
        except np.linalg.LinAlgError:
            return np.zeros(unknowns.size)
        xe, size = np.append(x1, 0.0), np.zeros(unknowns.size)
        local = {e.name: (Jq, Jf) for e, Jq, Jf in stamps}
        for e in self.c.elements:
            Jq, Jf = local.get(e.name) or (e._C, e._G)
            w, xl, nodes = W[e.idx], np.abs(xe[e.idx]), np.asarray(e.node_mask, bool)
            q, f, _ = self.c._elem_qf(e, xe, t1, False)
            own = np.where(nodes, np.abs(q), np.abs(Jq) @ xl) + dh * np.abs(f)
            size += np.abs(w.T @ (Jq + dh * Jf)) @ xl + np.abs(w[~nodes]).T @ own[~nodes]
            wn = w[nodes]
            size += np.min(np.einsum("ick,i->ck", np.abs(wn[:, None, :] - wn[None, :, :]), own[nodes]), axis=0)
            for wave, kind in e.waveforms():
                late = dh * abs(wave.slope(t1, h)) * abs(t1)
                size += late * np.abs(w[-1] if kind == "v" else w[0] - w[1])
        return ROUNDING_K * np.finfo(float).eps * size

    def _events_at(self, e, x1, t1):
        """The event functions of e at a step's end (x1, t1). A supply's at the left limit of its voltage when the step
        ends at a corner of it (the state there belongs to the voltage before the corner). [error in earlier] (review
        circuit-newton, the seventh round) At the right limit a supply at its current limit seemed to arrive at a
        falling edge (and the user's action at that time was lost), and its arrival within a step that ends at a rising
        edge went unseen."""
        xl = np.append(x1, 0.0)[e.idx]
        if e in self._limited:
            return np.asarray(e.events(xl, t1, left=e.w.next_break(self.t) <= t1), float)
        return np.asarray(e.events(xl, t1), float)

    def _charged(self, x, stamps):
        """The unknowns some charge or flux depends on at the state x (``stamps`` its evaluation; None: the present
        state's, kept from the step that ended there). The error test takes them at both ends of a step. [error in
        earlier] (found 2026-12-28) It took them at the new state only, where a diode's e^(v/nVt) is 0 below some
        −700 N·V_t: a step across the end of a recovery was accepted unseen, and at its end the blocking diode carried
        +10.5 A (120 V behind 3.2 Ω, a circuit without another state, whose error would have shortened the step)."""
        kept = next((m for y, m in self._cols if y is x), None)
        if kept is None:
            if stamps is None:
                stamps = self.c._eval_parts(x, self.t, Ctx(nolimit=True))[2]
            kept = self.c._lin_state_cols.copy()
            for e, Jql, _ in stamps:
                cols = np.any(Jql != 0.0, axis=0)
                for k, flag in zip(e.idx, cols):
                    if flag and k < self.c.N:
                        kept[k] = True
        self._cols = [(y, m) for y, m in self._cols if y is self.x and y is not x] + [(x, kept)]
        return kept

    def _source_err(self, t, t1, land_left) -> float:
        """The sources' test: each independent waveform (``Element.waveforms``) against the quadratic through its
        values at the step's three times t, t + γh, t + h, at four more times inside the step, max |w − p| over
        reltol·(the largest |w| it has had in the run) + abstol of its kind. The error test of the unknowns cannot see
        a source between the stages when every unknown it drives there is algebraic (the node of an ideal source
        feeding a diode that blocks at the step's ends): [error in earlier] (review EX3-circuits E1) a 1N4007 on 9 V
        rms, 50 Hz, into 470 µF ∥ 1 kΩ took 12 ms steps across whole charging pulses, v_out 10.25 V after 80 ms
        instead of 11.645 V, with ``error_norm="states"``, and with ``"all"`` for a diode without junction charges.
        Between corners a waveform resolved this way is followed to third order, as the states are."""
        h = t1 - t
        if not self.c._waves or h <= 0.0:
            return 0.0
        worst = 0.0
        tu = t + _SRC_U * h
        for name, w, kind in self.c._waves:
            # the waveform's piece on [t, t1): its left limit at t1 when t1 is its corner (a stop at t_end is landed
            # with the right limit, a jump there is not the piece's)
            w0, wg, w1 = w.value(t), w.value(t + GAMMA * h), w.value(t1, land_left or w.next_break(t) <= t1)
            wu = np.array([w.value(float(tk)) for tk in tu])
            p = _SRC_L @ np.array([w0, wg, w1])
            big = max(self._wmax.get(name, 0.0), abs(w0), abs(wg), abs(w1), float(np.max(np.abs(wu))))
            self._wmax[name] = big
            atol = self._src_atol[kind]
            worst = max(worst, float(np.max(np.abs(wu - p))) / (self.reltol * big + atol))
        return worst

    # ------------------------------------------------------------------------------------------------- linear algebra
    def _block(self, a, stamps):
        """The nonlinear elements' share of ∂q/∂x + a ∂f/∂x on the unknowns they touch (m × m, m = |S|)."""
        m = self.c._S.size
        E = np.zeros((m, m))
        for e, Jql, Jfl in stamps:
            sp = e._spos
            ok = sp >= 0
            loc = (Jql + a * Jfl)[np.ix_(ok, ok)]
            spo = sp[ok]
            np.add.at(E, (np.repeat(spo, spo.size), np.tile(spo, spo.size)), loc.ravel())
        return E

    def _factor(self, a, E0):
        """The factorisation of the linear part plus the nonlinear block E0 (row-scaled LU), and Z = A⁻¹P."""
        c = self.c
        N, S = c.N, c._S
        lin = c._Cl[:N, :N] + a * c._Gl[:N, :N]
        A = lin
        if S.size:
            A = lin.copy()
            A[np.ix_(S, S)] += E0
        sc = np.max(np.abs(A), axis=1)
        sc[sc == 0.0] = 1.0
        lu = lu_factor(A / sc[:, None], check_finite=False)
        piv = np.abs(np.diag(lu[0]))
        if not piv.size or not np.all(np.isfinite(piv)) or piv.min() <= 1e-14 * piv.max():
            return None
        fac = {"version": c._lin_version, "lu": lu, "sc": sc, "E0": E0, "lin": lin}
        if S.size:
            P = np.zeros((N, S.size))
            P[S, np.arange(S.size)] = 1.0
            fac["Z"] = lu_solve(lu, P / sc[:, None], check_finite=False)
            fac["W"] = fac["Z"][S]
        self.stats["factorisations"] += 1
        return fac

    def _lsolve(self, a, stamps, b, J=None):
        """Solve (∂q/∂x + a ∂f/∂x) y = b. Dense (row-scaled) below ``FACTORED_MIN_N`` unknowns or with
        ``solver="dense"``; otherwise a reused factorisation of the linear part with the nonlinear block E0 it was made
        with, and Woodbury's identity for E − E0 (refactored when h or the linear matrices change, and when the
        solution found leaves more than 10⁻⁶ of a row's right-hand side beyond that row's rounding, 10⁻¹³ Σ|A_kj y_j|).
        [error in earlier] (review circuit-newton, N-1) only a correction above 10⁶ was refactored. From a factorisation
        made where a junction conducted, the correction loses its accuracy when the junction's conductance falls: it
        gave 10⁻⁶ V where the step is N·V_t = 0.03 V, and the stage passed unsolved."""
        c = self.c
        if not self._factored:
            if J is None:
                _, _, Jq, Jf = c._eval_from_stamps(stamps)
                J = Jq + a * Jf
            try:
                return _solve(J, b)
            except np.linalg.LinAlgError:
                raise _NoConvergence
        E = self._block(a, stamps) if c._S.size else None
        fac = self._fac.get(a)
        if fac is None or fac["version"] != c._lin_version:
            fac = self._factor(a, E)
            if fac is None:
                raise _NoConvergence
            self._fac[a] = fac
            while len(self._fac) > 3:
                self._fac.pop(next(iter(self._fac)))
        y = lu_solve(fac["lu"], b / fac["sc"], check_finite=False)
        if E is not None and np.any(E != fac["E0"]) and not self._corrected(fac, E, y, b):
            fac = self._factor(a, E)
            if fac is None:
                raise _NoConvergence
            self._fac[a] = fac
            y = lu_solve(fac["lu"], b / fac["sc"], check_finite=False)
        if not np.all(np.isfinite(y)):
            raise _NoConvergence
        return y

    def _corrected(self, fac, E, y, b) -> bool:
        """Woodbury's correction of y (in place) for the nonlinear block E in place of the factorisation's E0; False
        when the corrected y does not solve the present system (``_lsolve``: refactor)."""
        S = self.c._S
        dE = E - fac["E0"]
        dW = dE @ fac["W"]
        if np.max(np.abs(dW)) > 1e6:            # the correction dominates
            return False
        try:
            y -= fac["Z"] @ np.linalg.solve(np.eye(dW.shape[0]) + dW, dE @ y[S])
        except np.linalg.LinAlgError:
            return False
        if not np.all(np.isfinite(y)):
            return False
        res, size = fac["lin"] @ y - b, np.abs(fac["lin"]) @ np.abs(y)
        res[S] += E @ y[S]
        size[S] += np.abs(E) @ np.abs(y[S])
        return bool(np.all(np.abs(res) <= 1e-6 * np.abs(b) + 1e-13 * size))

    def _jacobian(self, a, stamps):
        """∂q/∂x + a ∂f/∂x with the present nonlinear block (dense; the factored solver's scale of rounding)."""
        c = self.c
        J = c._Cl[:c.N, :c.N] + a * c._Gl[:c.N, :c.N]
        if c._S.size:
            J[np.ix_(c._S, c._S)] += self._block(a, stamps)
        return J

    def _newton(self, x, t, left, a, rhs, base):
        """A stage: q(x) − q(x₀) + a f(x, t) = rhs by Newton's method through ``_lsolve`` (``base``: x₀ and its
        charges, ``Circuit._eval_parts``)."""
        c = self.c
        x = np.array(x, float)
        N, nodes = c.N, np.asarray(c.node_row, bool)
        for it in range(self.maxit):
            ctx = Ctx(left=left, first=(it == 0))
            q, f, stamps = c._eval_parts(x, t, ctx, base)
            R = q[:N] + a * f[:N] - rhs
            if not np.all(np.isfinite(R)):
                raise _NoConvergence
            if self._factored:
                dx = self._lsolve(a, stamps, -R)
            else:
                _, _, Jq, Jf = c._eval_from_stamps(stamps)
                J = Jq + a * Jf
                if not np.all(np.isfinite(J)):
                    raise _NoConvergence
                dx = self._lsolve(a, stamps, -R, J=J)
            x_old, x = x, x + dx
            if not c.nonlinear:
                return x, it + 1
            if not ctx.limited and np.all(np.abs(dx) <= self._tol(x)):
                return x, it + 1
            # [error in earlier] (review circuit-newton, N-1) the factored solver measured the rounding by the matrix of
            # its last factorisation: made where a junction overshot, it called a residual of 270 A «rounding»
            # [error in earlier] (found 2026-12-28) a state thrown to 10¹¹ V by an exponential has every residual within
            # the rounding of its terms: a stage was accepted there with a step of 4·10¹² V, and the run ended in
            # nonsense with its power balance off by 1. A residual at its rounding speaks for x only where the nodes move
            # by less than a junction's scale (NODE_ROUNDING; by less than 10⁻³ V in 171 random recoveries and in two
            # periods of u45's converter)
            if (not ctx.limited and np.all((np.abs(dx) <= self.NODE_ROUNDING) | ~nodes)
                    and _at_roundoff(R, self._jacobian(a, stamps) if self._factored else J, x_old, rhs, self.atol)):
                return x, it + 1
        raise _NoConvergence

    def _try(self, h, land_left, t1):
        """A step; a Newton failure halves h (returns None and the new h)."""
        while True:
            try:
                return self._step(h, land_left, t1), h
            except _NoConvergence:
                self.stats["rejected_newton"] += 1
                h *= 0.5
                if h < self.hmin:
                    raise coded(RuntimeError(T("the time step fell below {hmin:.3g} s at t = {t:.9g} s without "
                                               "convergence", hmin=self.hmin, t=self.t)), "circuit.step_too_small")
                return None, h

    def _accept(self, h, res, land_left, out, t1=None):
        """Bookkeeping of an accepted step: per-element q̇, powers, ledger, events' g, recording."""
        c = self.c
        x_g, x1, _, k3, err, nit = res
        t, tg = self.t, self.t + GAMMA * h
        t1 = t + h if t1 is None else t1
        dh = _D * h
        xg_e, x1_e = np.append(x_g, 0.0), np.append(x1, 0.0)
        cur, pw = {}, {}
        vq = vf = 0.0      # Σ|v|·|q| and Σ|v|·|f| over the elements' node rows: the step's rounding allowance
        for e in c.elements:
            nm = e.name
            qg, fg, _ = c._elem_qf(e, xg_e, tg, False)
            q1e, f1e, _ = c._elem_qf(e, x1_e, t1, land_left)
            k1e = self._ek[nm]
            k2e = (qg - self._eq[nm]) / dh - k1e
            k3e = (q1e - self._eq[nm] - _W * h * (k1e + k2e)) / dh
            mask = e.node_mask
            pg = float(np.sum(xg_e[e.idx][mask] * (fg + k2e)[mask]))
            p1 = float(np.sum(x1_e[e.idx][mask] * (f1e + k3e)[mask]))
            led = self.ledger[nm]
            led["absorbed"] += h * (_W * self._ep[nm] + _W * pg + _D * p1)
            dg, d1 = e.dissipated(xg_e[e.idx], tg), e.dissipated(x1_e[e.idx], t1, land_left)
            gg, g1 = e.generated(xg_e[e.idx], tg), e.generated(x1_e[e.idx], t1, land_left)
            led["dissipated"] += h * (_W * self._ed[nm] + _W * dg + _D * d1)
            led["generated"] += h * (_W * self._eg[nm] + _W * gg + _D * g1)
            self._eq[nm], self._ek[nm], self._ep[nm], self._ed[nm], self._eg[nm] = q1e, k3e, p1, d1, g1
            cur[nm] = e.currents(f1e + k3e)
            pw[nm] = p1
            av = np.abs(x1_e[e.idx][mask])
            vq += float(av @ np.abs(q1e[mask]))
            vf += float(av @ np.abs(f1e[mask]))
        self.t, self.x, self.k, self._moved_from = t1, x1, k3, None
        for nm, de in self._commit_states(t1).items():     # hysteresis: the step's energy into the ledger (EX4 E-K)
            self.ledger[nm]["dissipated"] += de
        for e in c.nonlinear:
            self._g_ev[e.name] = np.asarray(e.events(x1_e[e.idx], t1), float)
        self.step_times.append(t1)
        self._h_last = h
        self.stats["steps"] += 1
        self.stats["newton"] += nit
        tell = Circuit._tellegen(pw)
        allowance = ROUNDING_K * np.finfo(float).eps * (vq / h + vf)
        pv = np.array(list(pw.values()), float)
        pbig = float(np.max(np.abs(pv))) if pv.size else 0.0
        tell_ex = max(abs(float(pv.sum())) - allowance, 0.0) / pbig if pbig > 0 else 0.0
        if tell == math.inf:
            tell_ex = math.inf
        if self._recovering and h >= T_FLOOR_REL * max(abs(t), abs(t1)):
            self._recovering = False
        if self.record and (self.t_points is None or self._is_point(t1)):
            out["t"].append(t1)
            out["x"].append(x1.copy())
            out["h"].append(h)
            out["tellegen"].append(tell)
            out["tellegen_excess"].append(tell_ex)
            for nm in cur:
                out["i"].setdefault(nm, []).append(cur[nm])
                out["p"].setdefault(nm, []).append(pw[nm])
        self._tellegen_run(pw, allowance)

    def _record_now(self, out):
        """Report the present state at the present time (the start, or a reported time reached within the floor)."""
        c = self.c
        cur, pw = {}, {}
        xe = self._xe()
        for e in c.elements:
            q, f, _ = c._elem_qf(e, xe, self.t, False)
            cur[e.name] = e.currents(f + self._ek[e.name])
            pw[e.name] = self._ep[e.name]
        out["t"].append(self.t)
        out["x"].append(self.x.copy())
        out["h"].append(0.0)
        out["tellegen"].append(Circuit._tellegen(pw))
        out["tellegen_excess"].append(Circuit._tellegen(pw))
        self._tellegen_run(pw)
        for nm in cur:
            out["i"].setdefault(nm, []).append(cur[nm])
            out["p"].setdefault(nm, []).append(pw[nm])

    def _t_floor(self, t) -> float:
        """The shortest interval a step may span at time t: 1e-13 |t| (≈ 450 units in the last place), and hmin."""
        return max(T_FLOOR_REL * max(abs(t), abs(self.t)), self.hmin)

    def _tellegen_run(self, pw, allowance: float = 0.0):
        vals = np.array(list(pw.values()), float)
        if not np.all(np.isfinite(vals)):       # (a comparison with a NaN is false: it would pass for a residual of 0)
            self._sum_max = self._excess_max = math.inf
            self._p_max = self._p_max or 1.0
        elif vals.size:
            r = abs(float(vals.sum()))
            self._sum_max = max(self._sum_max, r)
            self._excess_max = max(self._excess_max, r - allowance)
            self._p_max = max(self._p_max, float(np.max(np.abs(vals))))
            if allowance > 1e-6 * self._p_max:
                self.stats["rounding_steps"] += 1
            self._round_max = max(self._round_max, allowance)

    @property
    def tellegen(self) -> float:
        """Tellegen's residual of the run: max over the steps of |Σ_e p_e| over the largest |p_e| of the run (the raw
        measure: it includes the rounding of a very short step's q̇, ``tellegen_excess``)."""
        return self._sum_max / self._p_max if self._p_max > 0 else 0.0

    @property
    def tellegen_excess(self) -> float:
        """Tellegen's residual beyond each step's rounding allowance, max over the steps of (|Σ_e p_e| − a)⁺ over the
        largest |p_e| of the run, a = ``ROUNDING_K``·ε·Σ_e Σ_node rows |v|·(|q_e|/h + |f_e|): a step's q̇_e = Δq_e/(d h)
        carries the rounding of its charges, about ε|q|/h, which on a step of 10⁻²¹ s is the whole of the power.
        [error in earlier] (review EX3-circuits E5) the run's measure read 0.50–0.91 on a CFD7 leg's body-diode
        recovery: the steps of 2·10⁻²¹–8·10⁻²⁰ s at t ≈ 1 µs around the stall's re-initialisation (the bus capacitor's
        9·10⁻⁴ C rounds to 2·10⁻¹⁹ C: 75 A over 3·10⁻²¹ s), each within 3.4 ε·Σ|v||q|/h, while every reported point
        balanced to 10⁻⁶. ``tellegen_rounding`` is the largest allowance (same scale), ``stats["rounding_steps"]`` the
        steps whose allowance exceeds 10⁻⁶ of the largest |p_e|."""
        return max(self._excess_max, 0.0) / self._p_max if self._p_max > 0 else 0.0

    @property
    def tellegen_rounding(self) -> float:
        """The largest rounding allowance of a step over the largest |p_e| of the run (``tellegen_excess``)."""
        return self._round_max / self._p_max if self._p_max > 0 else 0.0

    def _is_point(self, t):
        tp = self.t_points
        i = int(np.searchsorted(tp, t))
        return (i < tp.size and tp[i] == t) or (i > 0 and tp[i - 1] == t)

    def _crossings(self, x1, t1) -> list:
        """Every device event function that crosses from < 0 (at the step's start) to ≥ 0 at (x1, t1): [(element, k,
        g0, g1)], in the order of their crossing times estimated linearly within the step."""
        hits = []
        for e in self.c.nonlinear:
            g0 = self._g_ev.get(e.name)
            g1 = self._events_at(e, x1, t1)
            if g0 is not None and g0.size and g1.size and g0.size == g1.size:
                for k in np.nonzero((g0 < 0.0) & (g1 >= 0.0))[0]:
                    hits.append((e, int(k), float(g0[k]), float(g1[k])))
        return sorted(hits, key=_crossing_fraction)

    def _crossing(self, x1, t1):
        """The earliest crossing in the step (``_crossings``), or None."""
        hits = self._crossings(x1, t1)
        return hits[0] if hits else None

    def _locate_all(self, hits, h, res):
        """Locate the step's device events (review R-E4a S1(a)): the earliest by its linear estimate is located by
        regula falsi (``_locate``), which shortens the step to just after its crossing; at that end the crossings are
        taken again from the step's start, and any other event that has crossed by then is located the same way
        within the shortened step — until every event crossing in the step crosses within the last located bracket.
        Returns (res, h, the events to fire at the step's end, in the order of their crossings). [error in earlier]
        Only the first crossing in the element's order was located; another that crossed earlier in the same step
        was ≥ 0 at the located time, was taken as the new left value and never fired (a cell driven from discharge
        to 14 A of charge in one step: «charging» was lost)."""
        done = set()
        for _ in range(4 * len(hits) + 8):
            todo = [x for x in hits if (x[0].name, x[1]) not in done]
            if not todo:
                break
            hit = todo[0]
            res, h_new, _ = self._locate(hit, h, res)
            done.add((hit[0].name, hit[1]))
            if h_new < h:
                h = h_new
                hits = self._crossings(res[1], self.t + h)
                keys = {(x[0].name, x[1]) for x in hits}
                done &= keys
                done.add((hit[0].name, hit[1]))
        return res, h, hits

    def _g_of(self, e, k, x1, t1):
        return float(self._events_at(e, x1, t1)[k])

    # ------------------------------------------------------------------------------------------------- stepping
    def act(self, fn):
        """Apply an action to the circuit now (e.g. ``lambda c: c["S1"].set(True)``), then re-initialise (device events
        its jump fires appear in the next chunk's ``events``)."""
        fn(self.c)
        self._restart()
        if self.h_fixed is None and self._h_last:
            self.h = max(0.1 * self._h_last, 10 * self.hmin)   # as after a breakpoint

    def _move_to(self, t):
        """The run's time moves to t, within the time floor, without a step."""
        if self._moved_from is None:
            self._moved_from = self.t
        self.t = t
        self.stats["snapped"] += 1

    def advance(self, t_until: float | None = None) -> dict:
        c = self.c
        t_until = self.t_end if t_until is None else min(float(t_until), self.t_end)
        self._chunk_end = t_until
        out = {"t": [], "x": [], "h": [], "tellegen": [], "tellegen_excess": [], "i": {}, "p": {}, "events": []}
        if self._first_chunk and self.record and (self.t_points is None or self._is_point(self.t)):
            self._record_now(out)
        self._first_chunk = False
        self._drain_jump_events(out)
        while self.t < t_until:
            if self._pending_restart:
                self._restart()
            self._drain_jump_events(out)
            stop, restart = self._next_stop()
            gap = stop - self.t
            if gap <= self._t_floor(stop):
                # a stop within the floor (e.g. a frame time computed another way): the time moves to it without a step
                # (|Δt| ≤ 1e-13 |t|; a step that short has q̇ = Δq/h at the rounding level: [error in earlier] a 2.7e-15 s
                # step at t = 3 s gave the capacitor's current 0 and Tellegen's per-point residual 0.95); a breakpoint's
                # change is then applied as usual. [error in earlier] (review circuit-newton, the twelfth round) A target
                # that close was moved to at once: an action, a breakpoint or a point asked for in between was lost
                self._move_to(stop)
                if self.record and self.t_points is not None and self._is_point(stop):
                    self._record_now(out)
                if restart:
                    for tk, fn in self.user_events:
                        if tk == self.t:
                            fn(c)
                            out["events"].append({"t": self.t, "element": None, "kind": "action"})
                    self._pending_restart = True
                continue
            # on a grid: the gap, or a half of the last failed attempt within it ([error in earlier] (found while
            # processing review EX3-circuits) a step on a grid that did not converge was retried at the whole gap for
            # ever: the halving was lost)
            h_prop = (min(self.h_fixed or self.h, self.hmax) if self.grid is None
                      else (gap if self._grid_h is None else min(self._grid_h, gap)))
            h = h_prop
            if h >= gap * (1.0 - 1e-12):
                h, landing = gap, True
            elif self.h_fixed is None and 2.0 * h > gap:
                h, landing = 0.5 * gap, False
            else:
                landing = False
            land_left = landing and restart
            try:
                res, h_used = self._try(h, land_left, stop if landing else None)
            except RuntimeError as exc:
                self._stalled(exc)
                continue
            if res is None:
                self.h = h_used
                if self.grid is not None:
                    self._grid_h = h_used
                continue
            self._grid_h = None
            err = res[4]
            if self.h_fixed is None and self.grid is None and err > 1.0:
                if self.last_state_err <= 1.0:
                    self.stats["rejected_source"] += 1
                self._reject(h_used, err)
                continue
            landed = h_used == h and landing
            # device events inside the step: locate by regula falsi on the step size, the earliest first
            hits = self._crossings(res[1], self.t + h_used) if c.nonlinear else []
            if hits:
                h_whole = h_used
                res, h_used, hits = self._locate_all(hits, h_used, res)
                if h_used < h_whole:        # (an event at the step's very end leaves the step what it was)
                    landed = land_left = False
            fac = 5.0 if self.h_fixed is None else 1.0
            h_next = h_used * (min(fac, 0.9 * err ** (-1.0 / 3.0)) if err > 0 else fac)
            if self._factored and h_used <= h_next < H_HOLD * h_used:
                h_next = h_used          # keep h, and with it the factorisation
            self._accept(h_used, res, land_left if landed else False, out, stop if landed else None)
            self.h = min(max(h_next, self.hmin), self.hmax) if self.h_fixed is None else self.h_fixed
            if hits:
                needs_restart = False
                for e, k, _g0, _g1 in hits:       # every event that crossed in the step, in the order of crossing
                    rec = {"t": self.t, "element": e.name, **e.fire(k, self.t)}
                    needs_restart = rec.pop("restart", True) or needs_restart   # an event changing no equation: only
                    if rec.pop("record", True):                                   # recorded
                        out["events"].append(rec)
                        self.stats["events"] += 1
                if needs_restart:
                    self._pending_restart = True
                    self.h = max(0.1 * h_used, 10 * self.hmin) if self.h_fixed is None else self.h_fixed
            if landed and restart:
                for tk, fn in self.user_events:
                    if tk == self.t:
                        fn(c)
                        out["events"].append({"t": self.t, "element": None, "kind": "action"})
                self._pending_restart = True
                if self.h_fixed is None:
                    self.h = max(0.1 * h_used, 10 * self.hmin)
            if self.h_fixed is None and landed and not restart and not hits and err <= 1.0:
                self.h = max(self.h, h_prop)   # a step shortened only to land keeps the proposed size
        if self._pending_restart and self.t < self.t_end:
            self._restart()
        self._drain_jump_events(out)
        return self._pack(out)

    def _reject(self, h, err):
        """A step of size h whose error is ``err`` > 1 tolerances: a shorter one is tried; below ``hmin`` it is a
        stall."""
        self.stats["rejected_error"] += 1
        self.h = h * max(0.2, 0.9 * err ** (-1.0 / 3.0))
        if self.h < self.hmin:
            self._stalled(coded(RuntimeError(T("the time step fell below {hmin:.3g} s at t = {t:.9g} s without "
                                               "convergence", hmin=self.hmin, t=self.t)), "circuit.step_too_small"))

    def _no_way_on(self):
        return coded(RuntimeError(T("no step converges at t = {t:.9g} s even after the consistent re-initialisation "
                                    "there (a device's state changes faster than the shortest step, {hmin:.3g} s: "
                                    "e.g. the end of a charge-control diode's recovery; or the circuit hangs on the "
                                    "ground by a large resistance only: put one of its nodes on the ground)",
                                    t=self.t, hmin=self.hmin)),
                     "circuit.stall", t=self.t)

    def _stalled(self, exc):
        """No step from the present state converges or passes the error test down to ``hmin``. The state is
        re-initialised consistently, as at a breakpoint (charges and fluxes kept, the algebraic part and q̇ solved
        again), its fast charges taken over ``STALL_STEPS[0]`` = 10 time floors (``_t_floor``) at once (``_spans``: two
        backward Euler steps), and the run goes on; the same stall again takes 100, 1000, then 10⁴ of them, the fifth is
        refused (the error); so is a run that stalls on and on, with ``CREEP_STALLS`` stalls behind it that gained no
        more than ``CREEP_GAIN`` floors each ([error in earlier] (review circuit-newton, U-1) only stalls at one and the same time were
        counted, and a run that gained 10⁻²⁰ s with each went on; (its eighth round) then 300 steps in a row within 10³
        of the shortest were, which an ordinary switch-off at t = 1 s takes). Counted in ``stats["stall_restarts"]``,
        the times in ``stall_times``.

        The next step tried is at least as long as that time (or a tenth of the last step, if that is longer), and its
        error test leaves those charges out: they are at rest but for a displacement current. [error in earlier] (review
        circuit-newton, the ninth round) It began at a tenth of the last step, inside their relaxation, and a rectifier
        bridge at t = 10 s was refused for 1 µV at a blocking diode's own node.

        [error in earlier] (EX3 u45 E6b) The charge-control diode (a MOSFET's body diode: q = TT·i_j, its depletion charge in C_oss) ends its reverse recovery with dq/dv →
        e^(v/nVt)·TT·IS/nVt (1e-46 F at −2 V): within one accepted step its stored charge ran out while the step's q̇
        (the BDF difference, 7.7 A) still carried the recovery current, a q̇ no state has; every later step met it and
        the time step fell to 5.6e-21 s. The snap of the recovery (a jump of the junction node's algebraic current, the
        circuit's charges and fluxes continuous) is that re-initialisation.

        [error in earlier] (found 2026-12-28 at STATUS V61 (cl)) It dropped the charges relaxing faster than the
        shortest step and refused a second stall at once. But the steps may end while a rest of the charge still relaxes
        slower than that: at a current i the rest is gone after N·V_t/(i·RS) of its relaxation time, a small part where
        the current drops several N·V_t over RS. In u45's converter without the resonant inductor (2·10⁻¹⁸ F at 0.19 V,
        4.1 A) the relaxation time was 4.5 shortest steps and the rest gone in 0.7 of one: the re-initialisation changed
        nothing, and whether such a run passed hung on the length of its last steps. The backward Euler steps take the
        rest away whatever its relaxation time, and move a charge that does not relax by what it would move in that
        time."""
        if code_of(exc) != "circuit.step_too_small" or self.h_fixed is not None or self.grid is not None:
            raise exc
        k = self._stall_k + 1 if self._stall_t == self.t else 0
        if k == len(STALL_STEPS):
            raise self._no_way_on()
        n = max(CREEP_STALLS, 2 * len(self.c.nonlinear))
        if len(self.stall_times) >= n:
            moved = self.t - self.stall_times[-n]
            if moved <= CREEP_GAIN * n * self._t_floor(self.t):
                raise coded(RuntimeError(T("the run creeps on at t = {t:.9g} s: {n} stalls within {moved:.3g} s (if the "
                                           "circuit hangs on the ground by a large resistance only, put one of its "
                                           "nodes on the ground)", t=self.t, n=n, moved=moved)), "circuit.stall", t=self.t)
        self._stall_t, self._stall_k = self.t, k
        self._recovering = stall = STALL_STEPS[k] * self._t_floor(self.t)
        self.stats["stall_restarts"] += 1
        self.stall_times.append(self.t)
        self._restart(stall)
        self.h = max(0.1 * (self._h_last or 0.0), stall)

    def _locate(self, hit, h_hi, res_hi):
        e, k, g_lo, g_hi = hit
        lo, hi, res = 0.0, h_hi, res_hi
        side = 0
        for _ in range(100):
            if hi - lo <= max(1e-9 * h_hi, 4.0 * self.hmin):
                break
            frac = -g_lo / (g_hi - g_lo) if g_hi != g_lo else 0.5
            hm = lo + (hi - lo) * min(max(frac, 0.02), 0.98)
            try:
                r = self._step(hm, False)
            except _NoConvergence:
                hm = 0.5 * (lo + hi)
                try:
                    r = self._step(hm, False)
                except _NoConvergence:
                    # [error in earlier] (review EX3-circuits E11) this second failure left ``advance`` as the internal
                    # _NoConvergence, not a coded refusal
                    raise coded(RuntimeError(T("the event of {element} could not be located between t = {lo:.9g} s "
                                               "and {hi:.9g} s (a step inside did not converge)", element=e.name,
                                               lo=self.t + lo, hi=self.t + hi)),
                                "circuit.event_location", element=e.name) from None
            gm = self._g_of(e, k, r[1], self.t + hm)
            if gm >= 0.0:
                hi, g_hi, res = hm, gm, r
                if side == 1:
                    g_lo *= 0.5   # Illinois
                side = 1
            else:
                lo, g_lo = hm, gm
                if side == -1:
                    g_hi *= 0.5
                side = -1
        self._located = max(self._located, hi - lo)
        return res, hi, False

    def run(self) -> dict:
        return self.advance(self.t_end)

    @property
    def done(self) -> bool:
        return self.t >= self.t_end

    def _pack(self, out):
        c = self.c
        x = np.array(out["x"]) if out["x"] else np.zeros((0, c.N))
        res = {"t": np.array(out["t"]), "x": x, "v": c._views(x) if x.size else {n: np.zeros(0) for n in
                                                                                 c.node_names},
               "i": {k: np.array(v) for k, v in out["i"].items()},
               "p": {k: np.array(v) for k, v in out["p"].items()},
               "h": np.array(out["h"]), "tellegen": np.array(out["tellegen"]),
               "tellegen_excess": np.array(out["tellegen_excess"]), "events": out["events"],
               "names": list(c.names)}
        return res

    def energy(self) -> dict:
        """The ledger since t0: per element {absorbed, dissipated, generated, stored_start, stored_end, defect =
        absorbed − (dissipated + Δstored − generated), accounted} and the totals {generated, dissipated, delta_stored,
        stored_start, stored_end (the accounted elements' stored energies at both ends), unaccounted (the energy
        absorbed by elements that do not describe their energy, ``energy_accounted = False``), residual = generated −
        dissipated − Δstored − unaccounted, relative = |residual| / the largest of |generated|, |dissipated|, |Δstored|,
        |unaccounted| and the stored energy at either end}.

        What it checks: the method's quadrature of every element's power against the element's own energy functions
        (Tellegen's theorem makes Σ absorbed vanish to Newton's tolerance, so the residual is the integration's energy
        error: an ideal LC tank's numerical damping is its −Δstored). It cannot test an element law (each element's
        dissipated and stored come from its own law) nor see what the steps do not sample. [error in earlier] (review
        EX3-circuits E3) ``relative`` divided by the largest of |generated|, |dissipated|, |Δstored|, |unaccounted| only:
        a lossless circuit read 1.000 whatever its accuracy (an LC tank keeping its energy to 7.5·10⁻⁵ over 200
        periods); the stored energy is now in the scale."""
        xe = self._xe()
        per = {}
        G = Dd = S = U = S0 = S1 = 0.0
        for e in self.c.elements:
            led = dict(self.ledger[e.name])
            led["stored_end"] = e.stored(xe[e.idx])
            ds = led["stored_end"] - led["stored_start"]
            led["defect"] = led["absorbed"] - (led["dissipated"] + ds - led["generated"])
            per[e.name] = led
            if not led["accounted"]:
                U += led["absorbed"]
                continue
            G += led["generated"]
            Dd += led["dissipated"]
            S += ds
            S0 += led["stored_start"]
            S1 += led["stored_end"]
        resid = G - Dd - S - U
        big = max(abs(G), abs(Dd), abs(S), abs(U), abs(S0), abs(S1))
        return {"elements": per, "generated": G, "dissipated": Dd, "delta_stored": S, "unaccounted": U,
                "stored_start": S0, "stored_end": S1, "residual": resid,
                "relative": abs(resid) / big if big > 0 else 0.0, "t0": self.t0, "t": self.t}
