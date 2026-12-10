# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX4 step E-D4, review R-E4a P2: the MKS 4 network's dielectric absorption branches fitted to WIMA's datum.

WIMA prints for its polyester film «Dielectric absorption in % at +23°C: 0.20 to 0.25» and, in its knowledge base,
the method (MIL-C-19978): charged 15 min (initial surge ≤ 50 mA), discharged through 50 Ω for 10 s, open; the
regained voltage after 15 min (meter «Ri > 10000 MΩ») over the charging voltage (``circuit_parts.WIMA_PET``). The
network's slow branches (``DA_TAU``: 1 s … 10⁴ s, two per decade, each ΔC = DA_DELTA·C) carry it. DA_DELTA is found by
bisection so that the method, simulated in closed form (``MKS4Capacitor.absorption``) on the typical 1 µF individual
with a meter that does not load it (Ri → ∞: «Ri > 10000 MΩ» is a lower bound; the typical insulation resistance kept),
gives the middle of the printed band, 0.225 %. Printed: the fitted value, then the absorption of every part by the
method as printed (Ri = 10 GΩ), for both individuals, and the band's ends as DA_DELTA's range.

Run (the repository's lfphys on the path): ``python ed4_absorption_fit.py > ed4_absorption_fit.txt``.
"""
import argparse
import math

from scipy.optimize import brentq

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.parse_args()

from lfphys.theories.models import circuit_parts as P  # noqa: E402

saved = P.DA_DELTA


def da(delta, C=1e-6, losses="typical", **kw):
    P.DA_DELTA = delta
    try:
        return P.MKS4Capacitor(C, losses=losses).absorption(**kw)
    finally:
        P.DA_DELTA = saved


lo, hi = P.WIMA_PET["absorption"]
fits = {}
for name, target in (("low end", lo), ("middle", 0.5 * (lo + hi)), ("high end", hi)):
    fits[name] = brentq(lambda d: da(d, R_meter=math.inf) - target, 1e-5, 1e-2, xtol=1e-12, rtol=1e-12)
    print(f"DA_DELTA for {name} {target * 100:.3f} %: {fits[name]:.6e}")
mid = float("%.4g" % fits["middle"])
print(f"module's DA_DELTA {saved:.6e} (the middle, rounded to 4 digits: {mid:.4e})")
print(f"its low-frequency loss π·δ/ln 10 = {math.pi * saved / math.log(10):.3e}; ΣΔC/C over the 9 branches "
      f"{9 * saved * 100:.3f} %")
print("\nthe method as printed (Ri = 10 GΩ), the module's DA_DELTA, every part (%):")
print("C (µF)   typical  sheet's bounds")
for C in sorted(P.MKS4_PARTS):
    t = P.MKS4Capacitor(C, losses="typical").absorption()
    s = P.MKS4Capacitor(C, losses="sheet").absorption()
    print(f"{C * 1e6:6.3g}   {t * 100:.4f}   {s * 100:.4f}")
