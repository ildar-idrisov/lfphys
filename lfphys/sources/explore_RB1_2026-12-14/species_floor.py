# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""RB1 design, step D-R03: the real slit geometries of the matter-wave experiments (values quoted in the design's
prior-art file, each with its source), in units of the de Broglie wavelength; the thin-slit Fraunhofer estimate of
Sorkin's kappa (Sinha, Vijay & Sinha, Sci. Rep. 5, 10304 (2015), eq. 15: |kappa_max| ~ 0.03 lambda^{3/2} / (d^{1/2} a),
valid for k a >> 1 and d >> a); the Fresnel numbers of one slit and of the three-slit span at the detector; and the
cost of one kappa (eight runs) of the 2-D time-dependent Schroedinger equation on the engine's split operator at the
real size, from the cost per grid point and step measured for this design (``--rate``, seconds per point-step with
four runs in parallel on four hyperthreads) and the scaling of the scaled runs:

  grid step h = lambda / ``--ppw``; window (2 d + a + 2 m) x (w + 8 sigma_z + 2 m + 2 gaps), m the absorbing layers'
  width (6 lambda); steps until the wave has left: t = (2 d + w + 8 sigma_z + 2 m) / v, dt = 0.1 / E0;
  memory ~ 8 complex arrays of the grid per run (the state, the potential factors, the kinetic factor, temporaries).

Also the largest a/lambda (at each species' own ratios d/a, w/a) whose kappa fits a CPU budget (``--budget`` hours
for one kappa: the CI runner's 4 CPUs).
"""
from __future__ import annotations

import argparse
import math

# name, lambda (m), a (m), d centre-to-centre (m), w plate thickness (m), L slit-to-detector (m), source
CASES = [
    ("e- 600 eV, Bach 2013", 50e-12, 62e-9, 272e-9, 100e-9, 0.24,
     "Bach et al. NJP 15 033018 (2013) sec. 2; L from Sawant et al. PRL 113 120406 (2014)"),
    ("e- 60 kV, Tavabi 2019", 4.87e-12, 36e-9, 496e-9, 300e-9, float("inf"),
     "Tavabi et al. Sci. Rep. 9 10458 (2019), Methods (far field)"),
    ("e- 1.2 MV, Harada 2018", 0.76e-12, 0.12e-6, 0.8e-6, 1e-6, float("inf"),
     "Harada et al. Sci. Rep. 8 1008 (2018), Methods (far field)"),
    ("n 1.845 nm, Zeilinger 1988", 1.845e-9, 22.2e-6, 126.3e-6, 104e-6, 5.0,
     "Zeilinger et al. RMP 60 1067 (1988) via Sanz et al. quant-ph/0310095 (secondary); w = the wire's width as "
     "a stand-in (not a plate)"),
    ("He* 100 pm, Carnal 1991", 100e-12, 1e-6, 8e-6, float("nan"), 0.64,
     "Carnal & Mlynek PRL 66 2689 (1991) via Cronin et al. RMP 81 1051 (2009); thickness not found; L unverified"),
    ("C60 4.6 pm, Nairz 2003", 4.6e-12, 55e-9, 100e-9, 200e-9, 1.2, "Nairz, Arndt, Zeilinger AJP 71 319 (2003) p. 321"),
    ("PcH2 3.5 pm, Cotter 2017", 3.5e-12, 80e-9, 100e-9, 25e-9, 0.58,
     "Cotter et al. Sci. Adv. 3 e1602478 (2017), Methods"),
    ("photon 810 nm, Sinha 2010", 810e-9, 30e-6, 100e-6, float("nan"), 0.18,
     "Sinha et al. Science 329 418 (2010); thickness not stated"),
    ("39K BEC, lambda 3 um (hypothetical slits)", 3.0e-6, 2e-6, 6e-6, 2e-6, float("inf"),
     "lambda from Eid et al. arXiv:2405.14466 (2024); slits hypothetical (no optical triple slit found)"),
]


def kappa_sinha(lam, a, d):
    return 0.03 * lam ** 1.5 / (math.sqrt(d) * a)


def tdse_cost(a, d, w, ppw, rate, sigma_z=2.0, m=6.0):
    """a, d, w in lambda. Returns (points, steps, cpu seconds per kappa with 8 runs on 4 CPUs, GB per run)."""
    w = 0.0 if math.isnan(w) else w
    h = 1.0 / ppw
    nx = (2 * d + a + 2 * m) / h
    nz = (w + 8 * sigma_z + 2 * m + 4.0) / h
    N = nx * nz
    v = 2 * math.pi
    dt = 0.1 / (2 * math.pi ** 2)
    steps = (2 * d + w + 8 * sigma_z + 2 * m) / v / dt
    secs = N * steps * rate * 2.0      # eight runs, four at a time
    gb = 8 * 16 * N / 1e9
    return N, steps, secs, gb


def calibration(ppw, rate):
    """Measured cost of the design's run S1/h8 (a = 1, d = 4.4, w = 1.6 lambda; grid 405 x 336 = 136080 points,
    1800 steps) over the minimal-window estimate of the same geometry: the windows and run lengths actually used are
    wider and longer than the minimum (packet width, screen, slow components)."""
    N, steps, _, _ = tdse_cost(1.0, 4.4, 1.6, 8.0, rate)
    return (136080 * 1800) / (N * steps)


def max_scale(a, d, w, ppw, rate, budget_h, calib):
    """The largest factor s with the calibrated cost of (s a, s d, s w) (in lambda) within the budget."""
    lo, hi = 1e-9, 1e3
    for _ in range(200):
        mid = math.sqrt(lo * hi)
        if calib * tdse_cost(mid * a, mid * d, mid * (0 if math.isnan(w) else w), ppw, rate)[2] <= budget_h * 3600:
            lo = mid
        else:
            hi = mid
    return lo


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ppw", type=float, default=8.0, help="grid points per wavelength (default 8)")
    ap.add_argument("--rate", type=float, default=1.02e-7,
                    help="seconds per grid point and step, four runs in parallel (measured: 1.02e-7, run S1/h8)")
    ap.add_argument("--budget", type=float, default=2.0, help="CPU hours for one kappa (default 2)")
    a = ap.parse_args()
    calib = calibration(a.ppw, a.rate)
    print(f"calibration (measured S1/h8 cost over the minimal-window estimate): x{calib:.2f}; the real-size costs "
          f"below are the minimal-window estimate (a lower bound), the a/lam max column uses the calibrated cost")
    print(f"grid lambda/{a.ppw:g}; {a.rate:.3g} s per point-step (4 runs in parallel); budget {a.budget:g} h per "
          f"kappa (8 runs)\n")
    print(f"{'case':44s} {'a/lam':>9s} {'d/lam':>9s} {'w/lam':>9s} {'NF_a':>8s} {'NF_3':>8s} {'k_Sinha':>8s} "
          f"{'points':>8s} {'steps':>8s} {'CPU/kappa>=':>11s} {'GB/run':>8s} {'a/lam max':>9s} {'k_Sinha@max':>11s}")
    for name, lam, sa, sd, sw, L, src in CASES:
        al, dl, wl = sa / lam, sd / lam, sw / lam
        nfa = sa ** 2 / (lam * L) if math.isfinite(L) else 0.0
        nf3 = (2 * sd + sa) ** 2 / (lam * L) if math.isfinite(L) else 0.0
        ks = kappa_sinha(lam, sa, sd)
        N, steps, secs, gb = tdse_cost(al, dl, wl, a.ppw, a.rate)
        s = max_scale(al, dl, wl, a.ppw, a.rate, a.budget, calib)
        amax = s * al
        ksmax = 0.03 / (math.sqrt(s * dl) * amax)
        yrs = secs / 3.15e7
        cost = f"{yrs:9.2e} y" if yrs > 1 else f"{secs / 3600:9.2f} h"
        print(f"{name:44s} {al:9.3g} {dl:9.3g} {wl:9.3g} {nfa:8.2g} {nf3:8.2g} {ks:8.1e} {N:8.1e} {steps:8.1e} "
              f"{cost:>11s} {gb:8.1e} {amax:9.2f} {ksmax:11.1e}")
    print("\nNF_a = a^2/(lambda L), NF_3 = (2d + a)^2/(lambda L) (0: far field); k_Sinha: the thin-slit Fraunhofer "
          "estimate; a/lam max: the largest slit width in wavelengths (the species' own d/a, w/a) whose kappa fits "
          "the budget; k_Sinha@max: the same estimate at that size.")
    print("\nSources:")
    for name, *_, src in CASES:
        print(f"  {name}: {src}")


if __name__ == "__main__":
    main()
