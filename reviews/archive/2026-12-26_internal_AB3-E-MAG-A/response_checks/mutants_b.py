# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Mutants of E-MAG-A's code: each changes one sign, factor or unit in the copy /lf (never the snapshot); its tests must fail.
Usage: run.sh emaga-mut<k> mut<k> -- python3 /w/scripts/mutants.py K N  (the K-th of N parts)."""
import argparse, pathlib, subprocess, time
a = argparse.ArgumentParser(description=__doc__); a.add_argument("k", type=int); a.add_argument("n", type=int); a.add_argument("--only", default="")
a = a.parse_args()
P = pathlib.Path("/lf/lfphys/lfphys/core/em"); TT = "/lf/lfphys/tests/"
MF, IN, GE = "magnetic_field.py", "induction.py", "geomagnetic.py"
m, i, g = "test_magnetic_field.py", "test_induction.py", "test_geomagnetic.py"
M = [
 # --- induction: loops, sheets, segments, bodies
 (IN, "return 4.0 * R * R * r * z * S /", "return 2.0 * R * R * r * z * S /", m),
 (IN, "((R - r) * (R + r) - z * z) / d * E", "((R - r) * (R + r) + z * z) / d * E", m),
 (IN, "np.polyval(_S_POLY, np.minimum(m, 0.25))", "np.polyval(_C_POLY, np.minimum(m, 0.25))", m),
 (IN, "m, m1 = np.minimum(4.0 * R * r / D, 1.0), d / D", "m, m1 = 4.0 * R * r / D, d / D", m),
 (IN, "/ (2.0 * (ell + 1)) for ell", "/ (2.0 * ell) for ell", m),
 (IN, "Bz = Bz + (ell + 1) * b[ell - 1] * p1 * tl", "Bz = Bz + ell * b[ell - 1] * p1 * tl", m),
 (IN, "Ar = Ar + b[ell - 1] / ell * d0 * tl", "Ar = Ar + b[ell - 1] * d0 * tl", m),
 (IN, "return Br * sn / unit, Bz / unit, Ar / s", "return Br * sn / unit, Bz / unit, Ar / unit", m),
 (IN, "return _loop_a(a, r, z2) - _loop_a(a, r, z1), a /", "return _loop_a(a, r, z1) - _loop_a(a, r, z2), a /", m),
 (IN, "cel(np.sqrt((zs * zs + (a - r) ** 2) / q2), g2, 1.0, g)", "cel(np.sqrt((zs * zs + (a - r) ** 2) / q2), g2, 1.0, -g)", m),
 (IN, "return (0.5 * math.pi) * (b + a * em)", "return (0.5 * math.pi) * (b - a * em)", i),
 (IN, "trapezoid = a * a * zs / 16.0", "trapezoid = a * a * zs / 8.0", m),
 (IN, "J = (cel(kc, 1.0, 0.0, 1.0) - g2 *", "J = (cel(kc, 1.0, 0.0, 1.0) + g2 *", m),
 (IN, "0.5 * h * x, 0.5 * h * w, unit), unit", "0.5 * h * x, h * w, unit), unit", m),
 (IN, "np.where(inside, 2 * self.Br / 3, q", "np.where(inside, self.Br / 3, q", m),
 (IN, "hr, hf = c * (ar - bz), s * ar", "hr, hf = c * (ar + bz), s * ar", m),
 (IN, "jump = np.where(e < 0, 1.0,", "jump = np.where(e < 0, 0.0,", m),
 (IN, "return MU0 / (4 * math.pi) * cr * ((n1 + n2) / (nn * sm))", "return MU0 / (2 * math.pi) * cr * ((n1 + n2) / (nn * sm))", m),
 (IN, "return MU0 / (4 * math.pi) * cr * ((n1 + n2) / (nn * sm))", "return -MU0 / (4 * math.pi) * cr * ((n1 + n2) / (nn * sm))", m),
 (IN, "    if away.any():\n", "    if False:\n", m),
 (IN, "        if beside.any():\n", "        if False:\n", m),
 # --- cuboid
 (MF, "np.arctan2(u * v * np.where(w < 0, -1.0, 1.0), np.abs(w) * R)", "np.arctan2(u * v, np.abs(w) * R)", m),
 (MF, "np.where(np.maximum(ex, ey) == 0, 0.5, 0.0))\n", "np.where(np.maximum(ex, ey) == 0, 1.0, 0.0))\n", m),
 (MF, "ang + 4 * math.pi * inner", "ang", m),
 (MF, "far = s2 > 144.0 *", "far = s2 > 4.0 *", m),
 (MF, "far = s2 > 144.0 *", "far = s2 > 1e30 *", m),
 (MF, "return np.stack([hx * np.sign(p[..., 0]) * sz,", "return np.stack([hx * np.sign(p[..., 0]),", m),
 # --- coils
 (MF, "_layered(rn[:, None], reach, copper,", "_layered(rn[:, None], reach, copper & False,", m),
 (MF, "_layered(brk, reach, copper,", "_layered(brk, reach, copper & False,", m),
 (MF, "_layered(offset[:, None], reach, copper,", "_layered(offset[:, None], reach, copper & False,", m),
 (MF, "out[far, 0], out[far, 1] = MU0 * Br, MU0 * Bz", "out[far, 0], out[far, 1] = Br, Bz", m),
 (MF, "return out / len(z), bad", "return out, bad", m),
 (MF, "* (MU0 / h if h else MU0)", "* MU0", m),
 (MF, "v[..., 0] += c * bx - s * by", "v[..., 0] += c * bx + s * by", m),
 (MF, "bx, bz = _K / h * bx, -_K / h * om", "bx, bz = _K / h * bx, _K / h * om", m),
 (MF, ", _K * np.sum((lx * ry - ly * rx) * G, -1)", ", -_K * np.sum((lx * ry - ly * rx) * G, -1)", m),
 (MF, "dl @ self._F\n", "-dl @ self._F\n", m),
 (MF, "ell = np.broadcast_to(2.0 * A * half, s.shape)", "ell = np.broadcast_to(A * half, s.shape)", m),
 (MF, "        A = A / len(zs)\n", "", m),
 (MF, "p[:, 2] -= w.centre\n        out", "p[:, 2] += w.centre\n        out", m),
 # --- magnets
 (MF, "return B / MU0 - np.where(self.inside(X)[..., None], M, 0.0)", "return B / MU0", m),
 (MF, "return _K * (3 * n * (n @ self.moment)[:, None] - self.moment) / s ** 3", "return _K * (3 * n * (n @ self.moment)[:, None] + self.moment) / s ** 3", m),
 (MF, "np.full(len(U), s * M * 4 * h[0] * h[1])", "np.full(len(U), M * 4 * h[0] * h[1])", m),
 (MF, "M * t * r * 0.5 * (math.pi * b.R) ** 2", "M * t * r * (math.pi * b.R) ** 2", m),
 (MF, "M * c * 0.5 * math.pi * b.a * b.h)", "M * sn * 0.5 * math.pi * b.a * b.h)", m),
 # --- maps, sums, series
 (MF, "s = np.full(3, 1.0 if kind == \"tangential\" else -1.0)", "s = np.full(3, -1.0 if kind == \"tangential\" else 1.0)", m),
 (MF, "return self.scale * ((v * sg) @ self.frame), bad", "return self.scale * ((v * sg) @ self.frame.T), bad", m),
 (MF, "            out = b if out is None else out + b", "            out = b if out is None else out - b", m),
 (MF, "c *= -(n - 2 * j) * (n - 2 * j - 1) / (4.0 * (j + 1) ** 2)", "c *= -(n - 2 * j) * (n - 2 * j - 1) / (2.0 * (j + 1) ** 2)", m),
 (MF, "br * qz + bz * ez + uz])", "br * qz + bz * ez])", m),
 (MF, "g, z0 = float(np.sign(e @ axis)), float(off @ axis)", "g, z0 = 1.0, float(off @ axis)", m),
 # --- forces
 (MF, "m = ind._cross(X - about, f)", "m = ind._cross(f, X - about)", m),
 (MF, "f = q[:, None] * b if q.ndim == 1 else ind._cross(q, b)", "f = q[:, None] * b if q.ndim == 1 else ind._cross(b, q)", m),
 (MF, "path.current * ind._cross(u, _beside(field, X))", "ind._cross(u, _beside(field, X))", m),
 (MF, "    return _K * I1 * I2 / d * L2 * s", "    return 2 * _K * I1 * I2 / d * L2 * s", m),
 (MF, "s += (L1 + 2 * t) /", "s += (L1 - 2 * t) /", m),
 (MF, "s += (L1 + 2 * t) /", "s += (L1 + t) /", m),
 (MF, "_load(magnet.patches(), field, _about(about, magnet.centre), rtol)", "_load(magnet.patches(), field, _about(about, np.zeros(3)), rtol)", m),
 (MF, "Y = X[bad] + 4 * _TINY * size * e", "Y = X[bad] - 0 * e", m),
 (MF, "                ok &= ~s.inside(Y)\n", "                ok &= s.inside(Y)\n", m),
 (MF, "        if x is not None:\n            solid", "        if False:\n            solid", m),
 (MF, "        if A.far(g) < -B.far(-g):\n            return None", "        if A.far(g) < -B.far(-g):\n            return x", m),
 # --- lines, seeds
 (MF, "k[good] = sign * b[good] / m[good][:, None]", "k[good] = b[good] / m[good][:, None]", m),
 (MF, "-2187 / 6784, 11 / 84))\n_DP_E", "-2187 / 6784, 12 / 84))\n_DP_E", m),
 (MF, "ok = (e <= tol) & (turn <= max_turn)", "ok = (turn <= max_turn)", m),
 (MF, "hs = np.where(toward, np.minimum(hs, 0.9 * reach), hs)", "pass", m),
 (MF, "            f = f * 2 * math.pi * np.linalg.norm(", "            f = f * 1.0 + 0 * np.linalg.norm(", m),
 (MF, "np.arange(n) if ends else np.arange(n) + 0.5", "np.arange(n) if ends else np.arange(n)", m),
 (MF, "f = np.abs(_beside(field, X.reshape(-1, 3)).reshape(X.shape) @ nrm)", "f = np.linalg.norm(_beside(field, X.reshape(-1, 3)).reshape(X.shape), axis=-1)", m),
 # --- the Earth
 (GE, "f = (_A_REF / r) ** (n + 2)", "f = (_A_REF / r) ** (n + 1)", g),
 (GE, "east = east + f * m * (G * sm - H * cm) * Q[n, m]", "east = east - f * m * (G * sm - H * cm) * Q[n, m]", g),
 (GE, "down = down - f * (n + 1) * v", "down = down - f * n * v", g),
 (GE, "X, Y, Z = 1e-9 * (north * cd - down * sd), 1e-9 * east, 1e-9 * (north * sd + down * cd)", "X, Y, Z = 1e-9 * (north * cd + down * sd), 1e-9 * east, 1e-9 * (down * cd - north * sd)", g),
 (GE, "X, Y, Z = 1e-9 * (north * cd - down * sd), 1e-9 * east, 1e-9 * (north * sd + down * cd)", "X, Y, Z = 1e-9 * north, 1e-9 * east, 1e-9 * down", g),
 (GE, "G, H = g[n, m] + dt * gd[n, m], h[n, m] + dt * hd[n, m]", "G, H = g[n, m], h[n, m]", g),
 (GE, "p, z = (N + height) * c, (N * (1 - e2) + height) * s", "p, z = (N + height) * c, (N + height) * s", g),
 (GE, "np.degrees(np.arctan2(Z, H))", "np.arctan2(Z, H)", g),
 (GE, "\"D\": np.degrees(np.arctan2(Y, X))", "\"D\": np.degrees(np.arctan2(X, Y))", g),
 (GE, "X * np.sin(a) - Y * np.cos(a)", "Y * np.cos(a) - X * np.sin(a)", g),
 (GE, "np.cos(a), -Z), -1)", "np.cos(a), Z), -1)", g),
 (GE, "    if not np.all((year >= EPOCH[0]) & (year <= EPOCH[1])):", "    if not np.all(year >= EPOCH[0]):", g),
 # --- second round (after the first one's survivors)
 (MF, "side = np.maximum(q[:, 0], q[:, 1])\n            bad = (np.abs(side) < tiny) & (q[:, 2] < tiny)", "side = np.maximum(q[:, 0], q[:, 1])\n            bad = np.zeros(len(p), bool)", m),
 (MF, "bad = self._gap(p) < tiny ", "bad = self._gap(p) < -1 ", m),
 (MF, "lim = max(self.wire_radius * (1 - _TINY), _TINY * w.inner)\n        n = max", "lim = _TINY * w.inner\n        n = max", m),
 (MF, "self._near = max(self.radius * (1 - _TINY), 1e-3 * _TINY * self.length)", "self._near = 1e-3 * _TINY * self.length", m),
 (MF, "        return self._to_section(p) < _TINY * self._size\n", "        return self._to_section(p) < 0\n", m),
 (MF, "return self._gap(self._own(Q), signed=True) < -_TINY * self._size", "return self._gap(self._own(Q)) < -_TINY * self._size", m),
 (MF, "x = np.where", "x = np.where", m),
 (MF, "c = ind.Cylinder(b.a, b.h, k * b.Br, b.b)", "c = ind.Cylinder(b.a, b.h, k * b.Br)", m),
 (MF, "return Coil(self.winding, k * self.current,", "return Coil(self.winding, self.current,", m),
 (MF, "return Near(self.centre, self.axis, self.radius, k * self.coefficients, k * self.uniform)", "return Near(self.centre, self.axis, self.radius, k * self.coefficients, self.uniform)", m),
 (MF, "\"wire_radius\": self.wire_radius}", "\"wire_radius\": 0.0}", m),
 (MF, "\"inner_radius\": b.b}", "\"inner_radius\": 0.0}", m),
 (MF, "if first < 0 or first > 0.51 *", "if first < 0 or first > 5.1 *", m),
 (MF, "bad |= (p[:, k] < a[0] - tol) | (p[:, k] > a[-1] + tol)", "bad |= (p[:, k] > a[-1] + tol)", m),
 (MF, "if not R <= 0.7 * close:", "if not R <= 2 * close:", m),
 (MF, "at = i[live[i] & (gap[i] < near_)]", "at = i[live[i] & (gap[i] < -1)]", m),
 (MF, "ends[i_], live[i_] = \"closed\", False", "pass", m),
 (MF, "s[i_] >= length * (1 - 1e-12)", "s[i_] >= 2 * length", m),
 (MF, "u = path._d[k] / path._ell[k][:, None]", "u = path._d[k]", m),
 (MF, "x = x + np.array([0.0, 0.0, w.centre])", "x = x - np.array([0.0, 0.0, w.centre])", m),
 (MF, "ox, oy = (0.0, 0.0) if w.shape == \"circle\" else np.array(((1, 1), (-1, 1), (-1, -1), (1, -1))[q]) * w.inner", "ox, oy = (0.0, 0.0)", m),
 (MF, "R = w.inner + t if w.shape == \"circle\" else t", "R = w.inner + t", m),
 (MF, "lost = ~np.all(np.isfinite(v), axis=1)\n    if lost.any():", "lost = ~np.all(np.isfinite(v), axis=1)\n    if False:", m),
 (MF, "            if hit.any():\n                x = X[hit][0]", "            if False:\n                x = X[hit][0]", m),
 (MF, "    for p, q in ((a, b), (b, a)):\n        X = _outline(p)", "    for p, q in ():\n        X = _outline(p)", m),
 (IN, "far = r * r + z * z > (_FAR * R) ** 2", "far = r * r + z * z > (1.5 * R) ** 2", m),
 (IN, "far = r * r + z * z > _FAR ** 2 *", "far = r * r + z * z > 1e30 *", m),
 (IN, "thin = np.minimum(a, r) < 0.1 * np.maximum(a, r)", "thin = np.minimum(a, r) < 0.7 * np.maximum(a, r)", m),
 (IN, "g2 = np.maximum(g * g, 1e-60)                      # on the sheet", "g2 = g * g                      # on the sheet", m),
 (GE, "_A_REF = 6371200.0", "_A_REF = 6371000.0", g),
 (GE, "1 / 298.257223563", "0.0", g),
 (IN, "far = r * r + z * z > (_FAR * R) ** 2", "far = r * r + z * z > 1e30", m),
 (MF, "2 * p0 * t * (1 - e[:, None]) * we", "2 * p0 * t * we", m),
 (MF, "0.5 * math.pi * t * t * (e * (1 - e) * we)", "0.5 * math.pi * t * t * (e * we)", m),
 (MF, "            far = np.sum(p * p, axis=1) > (12.0 * self._size) ** 2", "            far = np.sum(p * p, axis=1) > 1e30", m),
]
survived = []
for j, (f, old, new, t) in enumerate(M):
    if a.only and str(j) not in a.only.split(",") or not a.only and j % a.n != a.k:
        continue
    p = P / f
    src = p.read_text()
    if src.count(old) < 1:
        print(j, "NOT FOUND", old[:80], flush=True); survived.append(j); continue
    p.write_text(src.replace(old, new, 1))
    t0 = time.time()
    try:
        r = subprocess.run(["python3", "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", TT + t] + (["-k", "closed or frozen or bulirsch or old"] if t == i else []), capture_output=True, text=True, timeout=240, cwd="/lf/lfphys")
        dead = r.returncode != 0
        why = [q for q in r.stdout.splitlines() if q.startswith(("FAILED", "ERROR"))][:1]
    except subprocess.TimeoutExpired:
        dead, why = True, ["timeout"]
    finally:
        p.write_text(src)
    if not dead:
        survived.append(j)
    print(j, "killed  " if dead else "SURVIVED", f"{time.time() - t0:4.0f} s", old[:70].strip().replace("\n", " "), "|", (why or [""])[0][:110], flush=True)
print("done", len(M), "survived or not found:", survived, flush=True)
