# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""RB1 design, step D-R01 (2026-12-14): the difference between the split operator with a time-dependent flux and the
Chebyshev exponential-midpoint route (r01_verify.py (2)) on two grid steps, lambda/5 and lambda/10: whether it is a
spatial discretisation error (it would fall) or a difference of the two routes' operators that does not (it is the
same for a static flux, r01_verify.py (5)).

Usage (Docker): python -I r01_verify_h.py
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r01_verify as V  # noqa: E402


def main():
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    for h in (0.2, 0.1):
        g, A1, H, psi0 = V.setup(h=h)
        a, _ = V.split_run(H, psi0, 0.0125 / V.E0, 3.0)
        c = V.cheb_run(g, A1, H.V, psi0, 400, 3.0)
        print(f"h = {h}: grid {g.shape}; split (E0 dt = 0.0125) against Chebyshev midpoint (T/400): {V.diff(g, a, c):.3e}",
              flush=True)


if __name__ == "__main__":
    main()
