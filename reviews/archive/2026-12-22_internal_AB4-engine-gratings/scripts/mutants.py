# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-GR (AB4-b, E-GR): mutants of ``core.optics.gratings`` and ``theories.approx.thin_gratings`` against
``tests/test_gratings.py``. Each mutant is one textual change applied to a COPY of the repository (``--root``; the
script refuses a root that holds ``reviews/``, so it never edits the reviewed snapshot), the test file run with
``pytest -x``, the file restored. Killed = the tests fail. Output: out/mutants.txt."""

import argparse
import os
import subprocess
import sys

G = "lfphys/lfphys/core/optics/gratings.py"
S = "lfphys/lfphys/theories/approx/thin_gratings.py"

MUTANTS = [
    ("M01 p light always by Laurent's rule", G,
     'P = a_mat if rule == "inverse" else np.linalg.inv(eps_mat)', "P = np.linalg.inv(eps_mat)"),
    ("M02 p transmission without 1/eps_out", G,
     "Tt = np.abs(t_amp) ** 2 * (b_out / eps_out).real / (b0 / eps_in.real)",
     "Tt = np.abs(t_amp) ** 2 * b_out.real / b0"),
    ("M03 reflection not normalised by beta_0", G, "R = np.abs(r) ** 2 * b_in.real / b0",
     "R = np.abs(r) ** 2 * b_in.real / nin"),
    ("M04 forward branch: no round-off guard", G, "flip = np.where(tiny, b.real < 0, b.imag < 0)",
     "flip = b.imag < 0"),
    ("M05 S-matrix: Rud without the layer's propagator", G, "Rud = Xn[:, None] * P2", "Rud = P2"),
    ("M06 S-matrix: rdu without Tdd", G, "rdu = rdu + Tdd @ q1", "rdu = rdu + q1"),
    ("M07 grating equation sign", G, "kx = nin * math.sin(theta) + m * (wavelength / period)",
     "kx = nin * math.sin(theta) - m * (wavelength / period)"),
    ("M08 Fourier coefficients of the mirrored profile", G,
     "c[nz] += df * (np.exp(-2j * math.pi * hh * e) - np.exp(-2j * math.pi * hh * a)) / (-2j * math.pi * hh)",
     "c[nz] += df * (np.exp(2j * math.pi * hh * e) - np.exp(2j * math.pi * hh * a)) / (2j * math.pi * hh)"),
    ("M09 Toeplitz transposed (eps_{n-m})", G, "h = np.subtract.outer(m, m)", "h = np.subtract.outer(m, m).T"),
    ("M10 p: t reported as the H ratio", G, "t_rep = t_amp * nin / nout", "t_rep = t_amp"),
    ("M11 p: second field without A", G, "return W, (P @ W) * beta, beta", "return W, W * beta, beta"),
    ("M12 no Rayleigh refusal", G, "if np.any(np.abs(b_in) < GRAZING * nin) or np.any(np.abs(b_out) < GRAZING * abs(nout)):",
     "if False:"),
    ("M13 estimate from a window of 1/2", G, "cut = max(1, int(round(span / 8)))", "cut = max(1, int(round(span / 4)))"),
    ("M14 reflected angles mirrored", G, "ang_r = np.where(prop_r, np.arcsin(np.clip(kx / nin, -1, 1)), np.nan)",
     "ang_r = np.where(prop_r, np.arcsin(np.clip(-kx / nin, -1, 1)), np.nan)"),
    ("M15 incident order index from the top of the window", G, "    i0 = -lo\n", "    i0 = hi\n"),
    ("M16 triangle's falling facet wrong", G, "((apex * f, apex + (1 - apex) * (1 - f), n_ridge),)",
     "((apex * f, apex + (1 - apex) * f, n_ridge),)"),
    ("M17 slices at their tops, not mid-levels", G, "depth * (1 - (k + 0.5) / s)", "depth * (1 - k / s)"),
    ("M18 homogeneous p: V without 1/eps", G, 'V = np.diag(beta if pol == "s" else beta / homog_eps)',
     "V = np.diag(beta)"),
    ("M19 a block's overlap not refused", G, "            if a1 < e0 - 1e-12:\n                raise",
     "            if False:\n                raise"),
    ("M20 p: the inverse-rule matrix of eps (A := E)", G,
     'A = L.coefficients(np.arange(-(N - 1), N), inverse=True)[h + N - 1] if pol == "p" else None',
     'A = L.coefficients(np.arange(-(N - 1), N))[h + N - 1] if pol == "p" else None'),
    ("M21 eps_out conjugated in p transmission", G, "(b_out / eps_out).real", "(b_out / eps_out.conjugate()).real"),
    ("M22 p eigenproblem with E^-1 Kx in the wrong order", G,
     "M = np.linalg.solve(P, np.eye(N) - K @ np.linalg.solve(eps_mat, K))",
     "M = np.linalg.solve(P, np.eye(N) - np.linalg.solve(eps_mat, K) @ K)"),
    ("M23 evanescent T kept only where propagating (absorbing exit)", G,
     "Tt = np.where(b_out.real > 0, Tt, 0.0)", "Tt = np.where(prop_t, Tt, 0.0)"),
    ("M24 thin: binary phase eta_0 sign", S, "1 - 2 * q * (1 - q) * (1 - math.cos(phi))",
     "1 - 2 * q * (1 - q) * (1 + math.cos(phi))"),
    ("M25 thin: sawtooth blaze to -m", S, "np.sinc(_m(m) - phi / (2 * math.pi)) ** 2",
     "np.sinc(_m(m) + phi / (2 * math.pi)) ** 2"),
    ("M26 thin: relief phase without 2", S, "return 2 * math.pi * (n_ridge - n_cover) * depth / wavelength",
     "return math.pi * (n_ridge - n_cover) * depth / wavelength"),
    ("M27 thin: binary amplitude q instead of q^2", S, "return q * q * np.sinc(_m(m) * q) ** 2",
     "return q * np.sinc(_m(m) * q) ** 2"),
    ("M28 thin: binary phase sin^2(phi/2) -> sin^2(phi)", S, "4 * q * q * math.sin(phi / 2) ** 2",
     "4 * q * q * math.sin(phi) ** 2"),
    ("M29 sinusoid: ridge where h is below the level", G, "out.append(Layer(h, n_groove, ((-a, a, n_ridge),)))",
     "out.append(Layer(h, n_ridge, ((-a, a, n_groove),)))"),
    ("M30 exit grazing threshold relative to |n|^2", G, "GRAZING * abs(nout)", "GRAZING * abs(nout) ** 2"),
]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", required=True, help="a COPY of the repository (no reviews/ folder)")
    ap.add_argument("--only", nargs="*", help="mutant ids to run (e.g. M01 M05)")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out",
                                                  "mutants.txt"))
    a = ap.parse_args()
    if os.path.exists(os.path.join(a.root, "reviews")):
        sys.exit("refused: the root holds reviews/ (use a copy)")
    lines = []
    for name, path, old, new in MUTANTS:
        if a.only and name.split()[0] not in a.only:
            continue
        fp = os.path.join(a.root, path)
        src = open(fp).read()
        n = src.count(old)
        if n != 1:
            lines.append(f"{name}: NOT APPLIED (pattern found {n} times)")
            print(lines[-1], flush=True)
            continue
        open(fp, "w").write(src.replace(old, new))
        try:
            pr = subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-x", "-q",
                                 "lfphys/tests/test_gratings.py"], cwd=a.root, capture_output=True, text=True,
                                timeout=900)
            tail = [l for l in pr.stdout.splitlines() if "passed" in l or "failed" in l or "error" in l.lower()]
            first = next((l for l in pr.stdout.splitlines() if l.startswith("FAILED")), "")
            verdict = "killed" if pr.returncode else "SURVIVED"
            lines.append(f"{name}: {verdict} ({tail[-1] if tail else pr.returncode}) {first[:140]}")
        finally:
            open(fp, "w").write(src)
        print(lines[-1], flush=True)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w") as fh:
        fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
