# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
import re, sys
for f in sys.argv[1:]:
    rows = []
    for l in open(f):
        m = re.search(r"it (\d+) shift ([\d.]+) us i0 ([\d.]+) phi0 (-?[\d.]+) uWb r \[\s*([-\d.e+]+)\s+([-\d.e+]+)\s+([-\d.e+]+)\s*\] full ([\d.e-]+)", l)
        if m:
            it = int(m[1]); r = [float(m[5]), float(m[6]), float(m[7])]
            rows.append((it, float(m[2]), r, float(m[8])))
    res = [l.strip() for l in open(f) if l.startswith("RESULT")]
    print(f.split("/")[-1], res[0][7:] if res else "(running)")
    for it, sh, r, fr in rows:
        print(f"   it {it:2d} shift {sh:.5f} r {r[0]:+.4f} {r[1]:+.4f} {r[2]:+.4f} full {fr:.3g}")
