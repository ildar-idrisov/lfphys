# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX4 step E-W: the 3B wires' steady states and time constants at the bench's currents (still air 20 °C, ends at the
terminals): the emittance band (0.56 / 0.03) with Churchill and Chu's correlation, and the correlation band (laminar
Churchill–Chu, Kuehn–Goldstein) at ε = 0.56. Usage: python ew_bench_numbers.py (PYTHONPATH with lfphys); output ew_bench_numbers.txt."""
import argparse

from lfphys.theories.models import resistance_wire as W

if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    for key in W.WIRES_3B:
        for I in (0.5, 1.0, 2.0, 3.0):
            hi = W.wire_3b(key, emissivity="high").steady(I=I)
            lo = W.wire_3b(key, emissivity="low").steady(I=I)
            w = W.wire_3b(key)
            tau = w.time_constant(hi["T"], I=I)
            cl = W.wire_3b(key, correlation="churchill_chu_laminar").steady(I=I)
            kg = W.wire_3b(key, correlation="kuehn_goldstein").steady(I=I)
            print(f"{key:16s} {I:3.1f} A: T {hi['T'] - 273.15:6.1f}…{lo['T'] - 273.15:6.1f} °C (ε 0.56…0.03), "
                  f"R/R20 − 1 {100 * (hi['R'] / w.R20 - 1):+.3f}…{100 * (lo['R'] / w.R20 - 1):+.3f} %, U {hi['U']:.4f} V, "
                  f"Ra {hi['Ra']:.3g}, ends {100 * hi['ends'] / hi['total']:.1f} %, rad {100 * hi['rad'] / hi['total']:.1f} %, "
                  f"τ(I) {tau:.2f} s | correlations (ε 0.56): CC-laminar {cl['T'] - 273.15:.1f}, Kuehn–Goldstein "
                  f"{kg['T'] - 273.15:.1f} °C{' | BEYOND DATA' if lo['beyond_data'] else ''}")
