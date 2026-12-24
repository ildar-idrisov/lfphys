# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-IND: the reviewer's own mutants of core.em.induction, theories.approx.induction_circuit and the data (none
of them is one of the author's 26). Each mutant is applied alone to a copy of the tree, lfphys/tests/test_induction.py
is run, the file restored.

usage: python3 mutants.py --tree /mut --only 0-9 --out FILE
"""
import argparse
import pathlib
import subprocess
import time

IND = "lfphys/lfphys/core/em/induction.py"
CIR = "lfphys/lfphys/theories/approx/induction_circuit.py"
DAT = "lfphys/lfphys/core/data_alloys.py"

MUTANTS = [
    ("loop_A (1+k')^3 -> ^2", IND, "D ** 1.5 * (1.0 + kp) ** 3)", "D ** 1.5 * (1.0 + kp) ** 2)"),
    ("B_r end loops at ±h instead of ±h/2", IND, "loop_A(R, r, z - self.h / 2) - loop_A(R, r, z + self.h / 2)",
     "loop_A(R, r, z - self.h) - loop_A(R, r, z + self.h)"),
    ("sheet B_r current 0.1 % high", IND, "out = out + K * (loop_A(", "out = out + 1.001 * K * (loop_A("),
    ("panels 10x longer (2 dmin -> 20 dmin)", IND, "math.ceil(self.h / (2.0 * dmin))", "math.ceil(self.h / (20.0 * dmin))"),
    ("corner arc 45-90 -> 30-90 deg", IND, "al = math.pi / 8 * 3 + math.pi / 8 * x ",
     "al = math.pi / 3 + math.pi / 6 * (x + 1) "),
    ("wound turn: straight sides at p + d moved to p + 2d", IND, "                p, c = self.inner, a\n",
     "                p, c = self.inner + a, a\n"),
    ("reciprocity: r Jacobian dropped", IND, "wr = 0.5 * (magnet.a - magnet.b) * wr * rr", "wr = 0.5 * (magnet.a - magnet.b) * wr * magnet.a"),
    ("vector_potential sense flipped", IND, "return (-y * s)[..., None] * e1 + (x * s)[..., None] * e2",
     "return (y * s)[..., None] * e1 - (x * s)[..., None] * e2"),
    ("_basis general branch left-handed", IND, "e2 = np.cross(e3, e1)", "e2 = np.cross(e1, e3)"),
    ("dlinkage_dz ignores sign", IND, "b = source.B_r(r, sign * (P[..., 2] - z_m))", "b = source.B_r(r, (P[..., 2] - z_m))"),
    ("Hermite der1 d0 coefficient", IND, "(3 * u ** 2 - 4 * u + 1) * d0", "(3 * u ** 2 - 4 * u) * d0"),
    ("theta table: Nyquist not halved", IND, "                self._c[-1] *= 0.5\n", "                pass\n"),
    ("theta derivative sign", IND, "(1j * self._k) ** der", "(-1j * self._k) ** der"),
    ("rotation_table midpoints = nodes", IND, "mid = th + math.pi / n", "mid = th + 2 * math.pi / n"),
    ("axial_table quadrature check not doubled", IND,
     "qp = max(abs(flux_linkage(source, winding, (0, 0, z[i]), ax, scale=2) - psi[i]) for i in idx)",
     "qp = max(abs(flux_linkage(source, winding, (0, 0, z[i]), ax, scale=1) - psi[i]) for i in idx)"),
    ("move: potential +mgs", IND, "pot = -m * g * s", "pot = m * g * s"),
    ("move: wall heat k|v|", IND, "k * v * v, fe * v, -d * v]", "k * abs(v), fe * v, -d * v]"),
    ("move: current di/dt EMF sign (L>0 only)", IND, "out.append((-d * v - R * i) / L)", "out.append((d * v - R * i) / L)"),
    ("move: L=0 current sign", IND, "            i = -d * v / R\n        k = K(s)", "            i = d * v / R\n        k = K(s)"),
    ("wall_drag: missing r in 2 pi r", IND, "lambda r: 2 * math.pi * r * inner(r)", "lambda r: 2 * math.pi * 0.007 * inner(r)"),
    ("thin-wall closed form a^4 -> a^3*0.007", IND, "(1024 * r_in ** 4)", "(1024 * r_in ** 3 * 0.007)"),
    ("ring L constant -2 -> -2.01", IND, "math.log(8 * a / g) - 2.0", "math.log(8 * a / g) - 2.01"),
    ("gmd_circle e^-1/4 -> e^-0.26", IND, "math.exp(-0.25)", "math.exp(-0.26)"),
    ("Loop.B_r near-axis lead factor 3 -> 2", IND, "lead = 3 * MU0", "lead = 2 * MU0"),
    ("Sphere.B_r 3 -> 2", IND, "return 3 * MU0 * self.moment * r * z", "return 2 * MU0 * self.moment * r * z"),
    ("element: dc start EMF dropped", CIR, "self.R * i + (d1 * v if dc else 0.0)", "self.R * i + (0.0 if dc else 0.0)"),
    ("element: stored potential +mgs", CIR, "e += 0.5 * self.m * x[4] ** 2 - self.m * self.g * x[3]",
     "e += 0.5 * self.m * x[4] ** 2 + self.m * self.g * x[3]"),
    ("element: dissipated drag dropped", CIR, "            p += self.drag(x[3]) * x[4] ** 2\n", "            p += 0.0\n"),
    ("element: gravity sign in body row", CIR, "f[4] = -(i * d1 - K * v + self.m * self.g + Fx)",
     "f[4] = -(i * d1 - K * v - self.m * self.g + Fx)"),
    ("element: beyond table returns end slope", CIR, "            return float(self.table(self.hi)) if der == 0 else 0.0",
     "            return float(self.table(self.hi, der))"),
    ("element: drag in body row dropped", CIR, "f[4] = -(i * d1 - K * v + self.m * self.g + Fx)",
     "f[4] = -(i * d1 + self.m * self.g + Fx)"),
    ("data: N42 density 7.5 -> 7.6", DAT, '"density": 7500.0, "Hcj_min"', '"density": 7600.0, "Hcj_min"'),
    ("data: Cu-DHP 15x1.5 bore 12.0 -> 12.5", DAT, '"15x1.5": (0.0060, 0.0075)', '"15x1.5": (0.00625, 0.0075)'),
    ("data: AL_6060 typical 31.25 -> 33", DAT, '"sigma_typical": 31.25e6', '"sigma_typical": 33e6'),
]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tree", required=True)
    ap.add_argument("--only", default=None, help="a range a-b of mutant indices")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    tree = pathlib.Path(a.tree)
    idx = range(len(MUTANTS))
    if a.only:
        lo, hi = (int(x) for x in a.only.split("-"))
        idx = range(lo, min(hi + 1, len(MUTANTS)))
    with open(a.out, "a") as fh:
        for k in idx:
            name, f, old, new = MUTANTS[k]
            path = tree / f
            orig = path.read_text()
            n = orig.count(old)
            if n != 1:
                fh.write(f"{k} {name}: PATTERN COUNT {n}\n")
                fh.flush()
                continue
            path.write_text(orig.replace(old, new))
            t0 = time.time()
            try:
                p = subprocess.run(["python3", "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider",
                                    "lfphys/tests/test_induction.py"], cwd=tree, capture_output=True, text=True,
                                   timeout=900)
                tail = [l for l in p.stdout.splitlines() if l.startswith("FAILED") or " passed" in l or " failed" in l]
                status = "killed" if p.returncode != 0 else "SURVIVED"
            except subprocess.TimeoutExpired:
                status, tail = "killed (timeout)", []
            finally:
                path.write_text(orig)
            fh.write(f"{k} {name}: {status} ({time.time()-t0:.0f} s) {tail[-2:]}\n")
            fh.flush()


if __name__ == "__main__":
    main()
