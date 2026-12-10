# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""C03 (review R-S4a): S27's start from rest (``start="zero"``) against the solver's DC start, and the proposed change of
``circuits.Circuit._dc_balanced`` (W27's integration notes §2: a floor DC_BALANCE · max(S) · 10⁻⁶ added to every node's
tolerance), applied here by monkeypatching only.

(a) S27's bench with ``start="zero"`` (as built) against the same bench with ``start="dc"`` on a spread of set-ups
    (every source, a load, a short, both voltmeter places, both inputs, a cold cell): the largest difference of every
    node voltage and element current at every reported sample;
(b) the set-up the DC start refuses (the artificial cell, the voltmeter across the source and the ammeter): its refusal
    code; with the proposed rule its DC start against the zero start; which row of the circuit sets the floor (max S is
    taken over every row, the branch equations' volts and the devices' states included);
(c) EX3's floating bridge (``lfphys/tests/test_circuit_devices.py::test_dc_of_a_bridge_on_a_floating_supply``, both
    parametrisations) with the proposed rule: every state ``_dc_balanced`` is asked about (Newton's first, then the
    homotopy's), with the old and the new verdict, and the final operating point against the test's independent
    fsolve;
(d) a constructed state that is not a solution: a 1 GΩ : 1 GΩ divider beside a source whose branch row is large,
    its middle node moved off its solution, judged by the old and the new rule.

(e) S24's bench with the voltmeter in series and the ohmmeter on (a set-up its schema offers; not on an atlas's grid):
    the engine as it is, the proposed rule, the iabstol floor.

Run: ./drun.sh c03 python /lf/reviews/2026-12-10_internal_EX4-S24-S25-S27/c03_dc_start.py
"""
import argparse
import math

import numpy as np

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--part", default="abcde", help="which parts to run (default abcde)")
args = ap.parse_args()

from lfphys.codes import code_of  # noqa: E402
from lfphys.theories.approx import circuits as K  # noqa: E402
from s27_emf_internal_resistance.engine import bench as B  # noqa: E402

ORIG_TR = K.Circuit.transient
ORIG_BAL = K.Circuit._dc_balanced
MODE = {"start": "zero"}


def tr_patched(self, *a, **k):
    k["start"] = MODE["start"]
    return ORIG_TR(self, *a, **k)


def proposed(self, x, t, left):
    """W27's proposal: the same as the engine's, with floor = DC_BALANCE · max(S[:N]) · 1e-6 added."""
    R, S, test = _rows(self, x, t, left)
    if R is None:
        return False
    floor = self.DC_BALANCE * float(np.max(S[:self.N], initial=0.0)) * 1e-6
    return bool(np.all((np.abs(R[:self.N]) <= self.DC_BALANCE * S[:self.N] + floor + 1e-300) | ~test))


def alt_iabstol(self, x, t, left, iabstol=1e-15):
    """An alternative written here for comparison: the solver's own absolute current tolerance as each node's floor."""
    R, S, test = _rows(self, x, t, left)
    if R is None:
        return False
    return bool(np.all((np.abs(R[:self.N]) <= self.DC_BALANCE * S[:self.N] + iabstol) | ~test))


def _rows(self, x, t, left):
    xe = np.append(np.asarray(x, float), 0.0)
    if not np.all(np.isfinite(xe)):
        return None, None, None
    R = np.zeros(self.N + 1)
    S = np.zeros(self.N + 1)
    n = np.zeros(self.N + 1, int)
    for e in self.elements:
        _, f, _ = self._elem_qf(e, xe, t, left)
        if not np.all(np.isfinite(f)):
            return None, None, None
        np.add.at(R, e.idx, f)
        np.add.at(S, e.idx, np.abs(f))
        np.add.at(n, np.unique(e.idx), 1)
    test = np.asarray(self.node_row, bool) & (n[:self.N] >= 2)
    return R, S, test


def diagnose(self, x, t, left):
    R, S, test = _rows(self, x, t, left)
    if R is None:
        return "non-finite"
    k = int(np.argmax(S[:self.N]))
    floor = self.DC_BALANCE * float(S[k]) * 1e-6
    worst = None
    for j in np.flatnonzero(test):
        q = abs(R[j]) / max(S[j], 1e-300)
        if worst is None or q > worst[0]:
            worst = (q, j)
    return (f"max S at row {self.names[k]} ({self.kinds[k]}) = {S[k]:.3g} → floor {floor:.3g}; worst node "
            f"{self.names[worst[1]]}: |Σi| {abs(R[worst[1]]):.3g}, Σ|i| {S[worst[1]]:.3g} (ratio {worst[0]:.3g}); "
            f"largest |x| {np.max(np.abs(x)):.3g}")


def run_bench(s, start):
    MODE["start"] = start
    K.Circuit.transient = tr_patched
    try:
        b = B.Bench(s)
        b.run_all()
        return b
    finally:
        K.Circuit.transient = ORIG_TR


def compare(b1, b2):
    if b1.t.size != b2.t.size or np.max(np.abs(b1.t - b2.t)) > 0:
        return f"different sample times ({b1.t.size} vs {b2.t.size})"
    dv = max(float(np.max(np.abs(b1.v[k] - b2.v[k]))) for k in b1.v)
    di = max(float(np.max(np.abs(b1.i[k] - b2.i[k]))) for k in b1.i)
    return f"{b1.t.size} samples: max |Δv| {dv:.3g} V, max |Δi| {di:.3g} A"


if "a" in args.part:
    print("(a) S27: start «zero» (as built) against «dc»")
    for kw in (dict(source="fresh", load="r10"), dict(source="fresh", load="short", vm="cell_am"),
               dict(source="half", load="r1", input="mA", T_C=-20.0), dict(source="art", load="r2", vm="cell"),
               dict(source="art", load="short", input="mA"), dict(source="supply", load="short"),
               dict(source="supply", load="r05", vm="cell_am", input="mA"), dict(source="fresh", load="r1", t_open=20.0)):
        s = B.Setup(**kw)
        bz = run_bench(s, "zero")
        try:
            bd = run_bench(s, "dc")
            print(f"  {kw}: {compare(bz, bd)}")
        except Exception as e:  # noqa: BLE001
            print(f"  {kw}: dc start refused: {code_of(e)}: {str(e)[:120]}")

if "b" in args.part:
    print("\n(b) the artificial cell, the voltmeter across the source and the ammeter")
    s = B.Setup(source="art", load="r2", vm="cell_am")
    try:
        run_bench(s, "dc")
        print("  dc start: runs (no refusal)")
    except Exception as e:  # noqa: BLE001
        print(f"  dc start, engine as it is: refused, {code_of(e)}")
    seen = []

    def spy(self, x, t, left):
        seen.append(diagnose(self, x, t, left))
        return proposed(self, x, t, left)
    K.Circuit._dc_balanced = spy
    try:
        bz = run_bench(s, "zero")
        bd = run_bench(s, "dc")
        print(f"  with the proposal: {compare(bz, bd)}")
    except Exception as e:  # noqa: BLE001
        print(f"  with the proposal: still refused, {code_of(e)}")
    finally:
        K.Circuit._dc_balanced = ORIG_BAL
    for d in seen[:4]:
        print(f"    asked: {d}")
    K.Circuit._dc_balanced = alt_iabstol
    try:
        bz = run_bench(s, "zero")
        bd = run_bench(s, "dc")
        print(f"  with a floor of the solver's iabstol (1e-15 A) instead: {compare(bz, bd)}")
    except Exception as e:  # noqa: BLE001
        print(f"  with a floor of iabstol: refused, {code_of(e)}")
    finally:
        K.Circuit._dc_balanced = ORIG_BAL

if "c" in args.part:
    print("\n(c) EX3's floating bridge with the proposed rule")
    from scipy.optimize import fsolve
    from lfphys.theories.models import circuit_devices as CD
    from lfphys.theories.models import instruments_electric as M
    for part, R_load in (("UPW1J470MPD", 1000.0), ("UPW1V471MPD", 100.0)):
        d = CD.Diode(CD.D1N4007, 300.15)
        sup = M.LabSupply("agilent_e3610a", "15V")
        cap = CD.electrolytic(part, 100.0)
        scope, mm = M.Oscilloscope("tek_tds2002b", "tek_p2220"), M.Multimeter("fluke_87v")
        parts = sup.elements("PS", "a", "b", v_set=9.0, i_limit=2.0)
        parts += [CD.as_element(CD.Diode(CD.D1N4007, 300.15), n, an, ca)
                  for n, an, ca in (("D1", "a", "p"), ("D2", "b", "p"), ("D3", "0", "a"), ("D4", "0", "b"))]
        parts += [K.Capacitor("C1", "p", "0", cap["C"], esr=cap["esr"], r_leak=cap["r_leak"]),
                  K.Resistor("RL", "p", "0", R_load)]
        parts += scope.probe("P1", "a", "0", attenuation=10) + scope.probe("P2", "p", "0", attenuation=10)
        parts += mm.voltmeter("VM1", "a", "b") + mm.voltmeter("VM2", "p", "0")
        log = []

        def spy2(self, x, t, left):
            old, new = ORIG_BAL(self, x, t, left), proposed(self, x, t, left)
            log.append((old, new, alt_iabstol(self, x, t, left), diagnose(self, x, t, left)))
            return new
        ckt = K.Circuit()
        ckt.add(*parts)
        K.Circuit._dc_balanced = spy2
        try:
            op = ckt.dc()
        finally:
            K.Circuit._dc_balanced = ORIG_BAL
        r_out, rp, rv = sup.r_out(9.0), M.INSTRUMENTS["tek_p2220"]["data"][10]["R"], M.INSTRUMENTS["fluke_87v"]["data"]["R_in"]

        def kcl(u):
            va, vb, vp = u
            i_ps = (9.0 - (va - vb)) / r_out
            i_m = (va - vb) / rv
            return [-i_ps + d.current(va - vp) - d.current(-va) + va / rp + i_m,
                    i_ps + d.current(vb - vp) - d.current(-vb) - i_m,
                    -d.current(va - vp) - d.current(vb - vp) + vp / R_load + vp / cap["r_leak"] + vp / rp + vp / rv]
        ref = fsolve(kcl, [8.4, -0.6, 7.8], xtol=1e-14)
        err = max(abs(op["v"][n] - v) for n, v in zip(("a", "b", "p"), ref))
        print(f"  {part}, {R_load:g} Ω: {len(log)} states judged; method {op['method']}; |v − fsolve| {err:.3g} V")
        for old, new, alt, dg in log:
            print(f"    old {'accept' if old else 'refuse'}, proposed {'accept' if new else 'refuse'}, iabstol floor "
                  f"{'accept' if alt else 'refuse'}: {dg}")

if "d" in args.part:
    print("\n(d) a constructed non-solution judged by both rules")
    for V in (10.0, 1000.0):
        c = K.Circuit()
        c.add(K.VSource("V", "h", "0", V), K.Resistor("RL", "h", "0", 1e3), K.Resistor("Ra", "h", "m", 1e9),
              K.Resistor("Rb", "m", "0", 1e9))
        op = c.dc()
        x = np.array(op["x"], float)
        j = c._index["m"]
        for dv in (1e-6, 1e-3, 0.1):
            y = x.copy()
            y[j] += dv * V
            print(f"  source {V:g} V, the divider's node moved by {dv * V:.3g} V ({dv:.0e} of V): old "
                  f"{'accept' if ORIG_BAL(c, y, 0.0, False) else 'refuse'}, proposed "
                  f"{'accept' if proposed(c, y, 0.0, False) else 'refuse'}; {diagnose(c, y, 0.0, False)}")
    # a weakly held node (two 1 TΩ paths, as an open fuse's 1e12 Ω or S24's lifted ohmmeter lead) beside a load of 3 A
    c = K.Circuit()
    c.add(K.VSource("V", "h", "0", 10.0), K.Resistor("RL", "h", "0", 10.0 / 3.0), K.Resistor("Ra", "h", "m", 1e12),
          K.Resistor("Rb", "m", "0", 1e12))
    op = c.dc()
    x = np.array(op["x"], float)
    j = c._index["m"]
    for dvv in (0.01, 1.0, 2.5):
        y = x.copy()
        y[j] += dvv
        print(f"  10 V, 3 A load, a 1 TΩ : 1 TΩ divider, its node moved by {dvv:g} V: old "
              f"{'accept' if ORIG_BAL(c, y, 0.0, False) else 'refuse'}, proposed "
              f"{'accept' if proposed(c, y, 0.0, False) else 'refuse'}, iabstol floor "
              f"{'accept' if alt_iabstol(c, y, 0.0, False) else 'refuse'}; {diagnose(c, y, 0.0, False)}")

if "e" in args.part:
    print("\n(e) S24: the voltmeter in series with the ohmmeter on (DC start at −1 ms, the switch open)")
    from s24_ohms_law.engine import bench as B24
    for rule, fn in (("engine as it is", ORIG_BAL), ("proposed", proposed), ("iabstol floor", alt_iabstol)):
        K.Circuit._dc_balanced = fn
        try:
            b = B24.Bench(B24.Setup(element="c05", U=1.0, voltmeter="series", ohmmeter=True, span=0.5))
            print(f"  {rule}: runs; the ohmmeter reads {b.ohm_reading(0).text} Ω")
        except Exception as e:  # noqa: BLE001
            print(f"  {rule}: {type(e).__name__} {code_of(e)}")
        finally:
            K.Circuit._dc_balanced = ORIG_BAL
