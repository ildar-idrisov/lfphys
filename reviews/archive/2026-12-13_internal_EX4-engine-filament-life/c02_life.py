# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""C02 (review R-E4c): `Filament.evaporation_rate`, `life_bound`, `life_at_rating`, `life_ratio` re-derived and probed.

(a) the life in the hot dimensions (d_T = λd₀, ρ_T = ρ₀/λ³, the rate per hot area): t = f·d_T·ρ_T/(2Γ) written
    independently, against `life_bound` (1e-12);
(b) the assumed operating temperature T_op (2300 / 2500 / 2700 K, the bench's stated sensitivity): the rated life, the
    exponent n of life ∝ V⁻ⁿ at 1.02–1.10 × V and its analytic value n ≈ (B·ln10/T − ½)·dlnT/dlnV, and the life at two
    over-driven DC lamp voltages (5.39 V and 4.92 V: LD's 1 : 4, 47 Ω, 8 V and 1 : 8, 47 Ω, 6 V, from review R-S4d);
(c) the operating point's drift as the filament thins uniformly: the time to lose 10 % of d₀ with the temperature
    re-solved at every diameter, for a voltage source, a source behind R_s = 0.2 and 1 × R_hot, and a current source,
    against `life_bound` at the initial temperature (the method's assumption);
(d) the ripple: the mean of Γ(T(t)) against Γ at the mean T, for ±230 K about 3450 K (R-S4d's 1 : 4, 0 Ω, 8 V);
(e) edge cases: empty, NaN, below the range, at and above melting, f at 0, 1, NaN, negative, a 2-D array, strings,
    a filament not made from a rating; determinism (bitwise repeat);
(f) mutations of the formula, each run against the two new tests (are they caught?).

Run: SNAP=… ./drun.sh c02 python /rv/c02_life.py
"""
import argparse
import math
import sys

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.parse_args()

import numpy as np  # noqa: E402
from scipy.constants import R as R_GAS  # noqa: E402

import lfphys.core.data as D  # noqa: E402
from lfphys.theories.models import circuit_devices as CD  # noqa: E402

RHO0 = D.TUNGSTEN["density"]


def hot_life(fil, T, f=0.10):
    """Independent: the hot cylinder's diameter λd₀ and density ρ₀/λ³ thinning at 2Γ/ρ_T, Γ per hot area."""
    lam = D.tungsten_length_ratio(T)
    p_pa = 10 ** (7.933 - 45087.0 / T) * 101325.0
    gam = p_pa * math.sqrt(0.18384 / (2 * math.pi * R_GAS * T))
    return f * (lam * fil.d) / (2 * gam / (RHO0 / lam ** 3))


print("== (a) the life in the hot dimensions against life_bound")
fil = CD.Filament.from_rating(2.5, 0.25, 2500.0)
worst = max(abs(hot_life(fil, T) / fil.life_bound([T]) - 1) for T in (1500.0, 2500.0, 3000.0, 3600.0))
print(f"d₀ = {fil.d * 1e6:.3f} µm, l₀ = {fil.l * 1e3:.3f} mm; worst relative gap at 1500–3600 K: {worst:.2e}")

print("\n== (b) the assumed T_op")
for Top in (2300.0, 2500.0, 2700.0):
    g = CD.Filament.from_rating(2.5, 0.25, Top)
    L0 = g.life_at_rating()
    ns = []
    for k in (1.02, 1.05, 1.10):
        ns.append(-math.log(g.life_bound([g.steady_temperature(2.5 * k)]) / L0) / math.log(k))
    h = 1e-4
    T1, T2 = g.steady_temperature(2.5 * (1 - h)), g.steady_temperature(2.5 * (1 + h))
    dlnT = (math.log(T2) - math.log(T1)) / (math.log(1 + h) - math.log(1 - h))
    n_an = (45087.0 * math.log(10) / Top - 0.5) * dlnT
    over = [g.life_bound([g.steady_temperature(U)]) for U in (5.39, 4.92)]
    print(f"T_op {Top:.0f} K: d {g.d * 1e6:.2f} µm; life at rating {L0 / 3600:9.1f} h; n at 1.02/1.05/1.10: "
          + "/".join(f"{n:.2f}" for n in ns) + f"; analytic (BlnT10/T − ½)·dlnT/dlnV = {n_an:.2f} (dlnT/dlnV {dlnT:.3f})")
    print(f"      DC 5.39 V: T {g.steady_temperature(5.39):.0f} K, life {over[0]:8.1f} s;   "
          f"DC 4.92 V: T {g.steady_temperature(4.92):.0f} K, life {over[1]:8.1f} s")


def steady_T(g, Vs, Rs, I=None):
    """The steady temperature of filament g behind (Vs, Rs), or at a current I."""
    lo, hi = g.Ta + 1e-6, D.TUNGSTEN["T_melt"]
    if I is None:
        bal = lambda T: Vs * Vs * g.resistance(T) / (Rs + g.resistance(T)) ** 2 - g.radiated_power(T)
    else:
        bal = lambda T: I * I * g.resistance(T) - g.radiated_power(T)
    if bal(hi) > 0:
        return hi
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if bal(mid) > 0 else (lo, mid)
    return 0.5 * (lo + hi)


print("\n== (c) uniform thinning with the operating point re-solved (f = 10 %)")
xg, wg = np.polynomial.legendre.leggauss(40)
for U0 in (2.5, 5.39):
    T0 = fil.steady_temperature(U0)
    R0 = fil.resistance(T0)
    fixed = fil.life_bound([T0])
    print(f"lamp at {U0} V initially: T0 {T0:.1f} K, R_hot {R0:.3f} Ω, life_bound {fixed:.4g} s")
    for label, Rs, cur in (("voltage source", 0.0, False), ("R_s = 0.2 R_hot", 0.2 * R0, False),
                           ("R_s = R_hot", R0, False), ("current source", None, True)):
        I0 = U0 / R0
        Vs = U0 * (Rs + R0) / R0 if not cur else None
        ds = fil.d * (0.95 + 0.05 * xg)                   # d from 0.9 d₀ to d₀
        t = 0.0
        Ts = []
        for d, w in zip(ds, wg):
            g = CD.Filament(d, fil.l)
            T = steady_T(g, Vs, Rs, I0 if cur else None)
            Ts.append(T)
            t += w * 0.05 * fil.d * RHO0 / (2.0 * g.evaporation_rate(T))
        print(f"   {label:16s}: T at 0.9 d₀ {Ts[0]:7.1f} K ({Ts[0] - T0:+6.1f}); time to lose 10 % {t:.4g} s "
              f"= {t / fixed:.3f} × life_bound")

print("\n== (d) the ripple: mean Γ(T(t)) against Γ(mean T)")
Tt = 3450.0 + 230.0 * np.sin(np.linspace(0, 2 * np.pi, 400, endpoint=False))
Tt = np.minimum(Tt, 3694.9)
ratio = np.mean(fil.evaporation_rate(Tt)) / fil.evaporation_rate(float(np.mean(Tt)))
print(f"±230 K about 3450 K: mean rate / rate at the mean T = {ratio:.3f}; "
      f"life_bound(samples)/life_bound([mean]) = {fil.life_bound(Tt) / fil.life_bound([np.mean(Tt)]):.3f}")

print("\n== (e) edge cases")
cases = [("[] ", lambda: fil.life_bound([])), ("[nan]", lambda: fil.life_bound([float('nan')])),
         ("[290 K]", lambda: fil.life_bound([290.0])), ("[293.15 K]", lambda: fil.life_bound([293.15])),
         ("[3695 K]", lambda: fil.life_bound([3695.0])), ("[3695.5 K]", lambda: fil.life_bound([3695.5])),
         ("f=0", lambda: fil.life_bound([3000.0], 0.0)), ("f=1", lambda: fil.life_bound([3000.0], 1.0)),
         ("f=nan", lambda: fil.life_bound([3000.0], float('nan'))), ("f=-0.1", lambda: fil.life_bound([3000.0], -0.1)),
         ("f=0.999", lambda: fil.life_bound([3000.0], 0.999)),
         ("2-D [[3000,3100]]", lambda: fil.life_bound([[3000.0, 3100.0]])),
         ("['3000']", lambda: fil.life_bound(["3000"])), ("['abc']", lambda: fil.life_bound(["abc"])),
         ("not from a rating", lambda: CD.Filament(fil.d, fil.l).life_at_rating()),
         ("life_ratio, not from a rating", lambda: CD.Filament(fil.d, fil.l).life_ratio([3000.0])),
         ("ambient 400 K, life_bound([400])", lambda: CD.Filament(fil.d, fil.l, 400.0).life_bound([400.0])),
         ("evaporation_rate(nan) scalar", lambda: fil.evaporation_rate(float('nan')))]
for name, fn in cases:
    try:
        r = fn()
        print(f"  {name:34s} → {r!r}")
    except Exception as e:  # noqa: BLE001
        from lfphys.codes import code_of
        print(f"  {name:34s} → {type(e).__name__} [{code_of(e)}] {str(e)[:110]}")
a1 = fil.life_bound(Tt)
a2 = fil.life_bound(Tt)
print(f"  determinism: bitwise equal on repeat: {a1 == a2}; life_at_rating twice equal: "
      f"{fil.life_at_rating() == fil.life_at_rating()}")
fsum = CD.Filament.from_rating(2.5, 0.25, 2500.0)
print(f"  a filament after `burnt`: life_bound still answers ({fsum.life_bound([3000.0]):.4g} s); "
      "no check of self.burnt (a caller's concern)")
print(f"  samples include the period's both ends (401 points, t=0 and t=P): rel. change of the life "
      f"{fil.life_bound(np.append(Tt, Tt[0])) / fil.life_bound(Tt) - 1:+.2e}")

print("\n== (f) mutations against the two new tests")
sys.path.insert(0, "/lf/lfphys/tests")
import test_circuit_devices as TC  # noqa: E402
import test_data_electric as TD  # noqa: E402

orig_vp, orig_er, orig_lr = D.tungsten_vapor_pressure, D.tungsten_evaporation_rate, CD.Filament.evaporation_rate


def vp_factory(scale=1.0, ln=False, no_atm=False):
    def vp(T_K):
        T = np.asarray(T_K, float)
        a, b = D.TUNGSTEN_EVAP["logp_atm"]
        x = (math.e if ln else 10.0) ** (a - b / T)
        r = scale * (1.0 if no_atm else 101325.0) * x
        return float(r) if r.ndim == 0 else r
    return vp


def er_factory(kind):
    def er(T_K):
        T = D._check("x", T_K, *D.TUNGSTEN_EVAP["range_K"], "K")
        M = D.TUNGSTEN["A_r"] * (1.0 if kind == "M in g/mol" else 1e-3)
        twopi = 1.0 if kind == "2π dropped" else 2.0 * np.pi
        r = D.tungsten_vapor_pressure(T) * np.sqrt(M / (twopi * R_GAS * T))
        if kind == "g/cm² instead of kg/m² (×0.1)":
            r = r * 0.1
        return float(r) if np.ndim(r) == 0 else r
    return er


def lr_no_lambda(self, T_K):
    r = D.tungsten_evaporation_rate(T_K)
    return float(r) if np.ndim(r) == 0 else r


mutations = [
    ("none (control)", {}),
    ("log base e instead of 10", {"vp": vp_factory(ln=True)}),
    ("atm not converted to Pa", {"vp": vp_factory(no_atm=True)}),
    ("rate ×10", {"vp": vp_factory(scale=10.0)}),
    ("rate ×3", {"vp": vp_factory(scale=3.0)}),
    ("rate ×0.5", {"vp": vp_factory(scale=0.5)}),
    ("M in g/mol", {"er": er_factory("M in g/mol")}),
    ("2π dropped", {"er": er_factory("2π dropped")}),
    ("g/cm² instead of kg/m² (×0.1)", {"er": er_factory("g/cm² instead of kg/m² (×0.1)")}),
    ("λ² dropped in Filament.evaporation_rate", {"lr": lr_no_lambda}),
]
for name, m in mutations:
    D.tungsten_vapor_pressure = m.get("vp", orig_vp)
    D.tungsten_evaporation_rate = m.get("er", orig_er)
    CD.Filament.evaporation_rate = m.get("lr", orig_lr)
    res = []
    for tname, fn in (("data", TD.test_tungsten_evaporation_against_its_tables),
                      ("life", TC.test_filament_life_bound_by_evaporation)):
        try:
            fn()
            res.append(f"{tname}: passes")
        except AssertionError as e:
            res.append(f"{tname}: CAUGHT ({str(e).splitlines()[0][:60] if str(e) else 'assert'})")
        except Exception as e:  # noqa: BLE001
            res.append(f"{tname}: CAUGHT ({type(e).__name__})")
    print(f"  {name:42s} " + "; ".join(res))
D.tungsten_vapor_pressure, D.tungsten_evaporation_rate, CD.Filament.evaporation_rate = orig_vp, orig_er, orig_lr
