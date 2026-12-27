# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The reviewer's 62 mutants (0-61; 23, 39, 41, 47, 48 follow the changed lines) and 47 of the code written in the processing, on a COPY of
the snapshot at /lf: K N = the K-th of N parts."""
import argparse, pathlib, subprocess, time, sys
a = argparse.ArgumentParser(description=__doc__); a.add_argument("k", type=int); a.add_argument("n", type=int); a.add_argument("--only", default=""); a = a.parse_args()
P = pathlib.Path("/lf/lfphys/lfphys/core/em"); TT = "/lf/lfphys/tests/"
MF, IN, GE = "magnetic_field.py", "induction.py", "geomagnetic.py"; m, i, g = "test_magnetic_field.py", "test_induction.py", "test_geomagnetic.py"
M = [
 (IN, "_L_OUT = 21 ", "_L_OUT = 6 ", m),
 (IN, "g = [np.ones_like(q), 3.0 * z0]", "g = [np.ones_like(q), 2.0 * z0]", m),
 (IN, "np.where(e == 0, 0.5, 0.0))\n        return self.Br", "np.where(e == 0, 0.0, 0.0))\n        return self.Br", m),
 (IN, "(s1 * s1 + s2 * s2 + rho2) / (nn[beside]", "(s1 * s1 + s2 * s2) / (nn[beside]", m),
 (IN, "beside = np.asarray(sm < 0.01 * nn)", "beside = np.asarray(sm < 1e-12 * nn)", m),
 (IN, "away = np.asarray(n1 + n2 > 100.0 * ell)", "away = np.asarray(n1 + n2 > 1e5 * ell)", m),
 (IN, "((zs * zs + (a - r) ** 2) / q2), g2, 1.0, g)", "((zs * zs + (a - r) ** 2) / q2), g2, 1.0, np.abs(g))", m),
 (MF, " / self._ell[s] ** 2, 0.0, 1.0)", " / self._ell[s] ** 2, -9.0, 9.0)", m),
 (MF, "        self._F = _frame(self.axis, self.side)\n        self.wire_radius", "        self._F = _frame(self.axis)\n        self.wire_radius", m),
 (MF, "            self._F = _frame(self.axis, self.side)\n        if isinstance(body, Cuboid)", "            self._F = _frame(self.axis)\n        if isinstance(body, Cuboid)", m),
 (MF, "kernel, out, regular=8)", "kernel, out, regular=3)", m),
 (MF, "todo = (reach >= 2.0 * width) & ~copper", "todo = (reach >= 0.2 * width) & ~copper", m),
 (MF, "_LEVELS = (2, 5, 9, 14)", "_LEVELS = (2, 5, 9, 9)", m),
 (MF, "e = np.hypot(*np.maximum(np.abs(p[:, :2]) - w.inner - w.thickness, 0.0).T)", "e = np.max(np.maximum(np.abs(p[:, :2]) - w.inner - w.thickness, 0.0), axis=1)", m),
 (MF, "bool(w.thickness) == bool(w.length):       #", "bool(w.thickness) and bool(w.length):       #", m),
 (MF, "return Dipole(k * self.moment, self.centre)", "return Dipole(self.moment, self.centre)", m),
 (MF, "return Uniform(k * self.vector)", "return Uniform(self.vector)", m),
 (MF, "self.centre, self.frame, k * self.scale)", "self.centre, self.frame, self.scale)", m),
 (MF, "\"frame\": _list(self.frame), \"scale\": self.scale}", "\"frame\": _list(self.frame), \"scale\": 1.0}", m),
 (MF, "cut = slice(1, m + 1) if first == 0.0 else slice(0, m)", "cut = slice(1, m + 1)", m),
 (MF, "                full[tuple(at)] *= s > 0\n", "                pass\n", m),
 (MF, "(c >= lo[k] - 1e-12) & (c <= hi[k] + 1e-12)", "(c >= lo[k] - 1e-12) & (c < hi[k] * 0.9)", m),
 (MF, "cut.append(slice(i[0], i[-1] + 1))", "cut.append(slice(i[0] + 1, i[-1] + 2))", m),
 (MF, "~(np.abs(a) <= rtol * np.max(np.abs(a)))", "~(np.abs(a) <= 1e-4 * np.max(np.abs(a)))", m),
 (MF, "    n_max = 90\n", "    n_max = 45\n", m),
 (MF, "math.ceil(length / (0.25 * close)) + 1)", "math.ceil(length / (8 * close)) + 1)", m),
 (MF, "            z0 += g * w.centre\n", "            z0 += w.centre\n", m),
 (MF, "boxes = [(a, 0.0, z0, body.h, g * K * body.h)", "boxes = [(a, 0.0, z0, body.h, K * body.h)", m),
 (MF, "[(w.inner, 0.0, z0 + g * z, 0.0, g * s.current)", "[(w.inner, 0.0, z0 + z, 0.0, g * s.current)", m),
 (MF, "        if not s2 <= 1.0 + 1e-12:\n", "        if not s2 <= 1.5:\n", m),
 (MF, "np.sum(p * p, -1) > 1.0 + 1e-12", "np.sum(p * p, -1) > 1.5", m),
 (MF, "lim = 0.05 * rtol *", "lim = 5e4 * rtol *", m),
 (MF, "return Load(done[:3], done[3:], float(np.linalg.norm(err[:3])))", "return Load(done[:3], done[3:], 0.0)", m),
 (MF, "_load(coil.patches(), field, _about(about, coil.centre), rtol, _clear(field))", "_load(coil.patches(), field, _about(about, np.zeros(3)), rtol, _clear(field))", m),
 (MF, "_load(path.patches(), field, _about(about, np.zeros(3)),", "_load(path.patches(), field, _about(about, path.points[0]),", m),
 (MF, "s = (np.arange(n) + 0.5) * path.length / n", "s = (np.arange(n) + 0.0) * path.length / n", m),
 (MF, "    if d <= diameter:", "    if d < diameter:", m),
 (MF, "v = self.d[0] * math.hypot(p[0], p[1]) + abs(p[2]) * self.d[1]", "v = self.d[0] * math.hypot(p[0], p[1])", m),
 (MF, "    b, k = m.body, 1 - 1e-6\n    if isinstance(b, Cuboid):\n        return", "    b, k = m.body, 1 + 1e-3\n    if isinstance(b, Cuboid):\n        return", m),
 (MF, "        keep = g - h * ell[i] < level", "        keep = g - 0.3 * h * ell[i] < level", m),
 (MF, "        X = _outline(s)\n        hit = m._inside(X)\n        return X[hit][0] if hit.any() else None", "        return None", m),
 (MF, "return q.centre if p._inside(q.centre[None])[0] else None", "return None", m),
 (MF, "if both and end != \"closed\"]", "if both]", m),
 (MF, "np.concatenate([Y[:0:-1], X]), np.concatenate([-u[:0:-1], s])", "np.concatenate([Y[:0:-1], X]), np.concatenate([u[:0:-1], s])", m),
 (MF, "hmax = length / 20 if", "hmax = length if", m),
 (MF, "ok = (e <= tol) & (turn <= max_turn)", "ok = (e <= tol)", m),
 (MF, "\"null\" if b[0] < seed else \"source\"", "\"source\" if b[0] < seed else \"null\"", m),
 (MF, "< min(1e-4 * h_ok[q] + 1e3 * tol, 1e-3 * s[i_]):", "< 1e3 * h_ok[q] + 1e3 * tol:", m),
 (MF, "bad = ~(np.abs(one + two - part[todo]) <= 1e-10 * np.sum(part))", "bad = ~(np.abs(one + two - part[todo]) <= 1e-1 * np.sum(part))", m),
 (MF, "np.linalg.norm(np.cross(off, rad)) > 1e-9 *", "np.linalg.norm(np.cross(off, rad)) > 1e9 *", m),
 (MF, "    step = total / (n - 1 if ends else n)\n    want = step", "    step = total / (n - 1 if ends else n)\n    step, want = total / n, step", m),
 (MF, "np.minimum(np.abs(r - b.a), np.abs(r - b.b) if b.b else np.inf)", "np.minimum(np.abs(r - b.a), np.inf)", m),
 (MF, "np.maximum(r - b.a, b.b - r) if b.b else r - b.a", "r - b.a", m),
 (MF, "/ math.log(5.0)), 1, 9))", "/ math.log(5.0)), 1, 1))", m),
 (MF, "                out = np.minimum(out, s.skin(Q))", "                out = s.skin(Q)", m),
 (MF, "ok = np.all(np.isfinite(c), axis=1) & (gap > best)", "ok = np.all(np.isfinite(c), axis=1)", m),
 (MF, "hs = np.where(hop, reach + near_ / rate, hs)", "hs = np.where(hop, reach, hs)", m),
 (GE, "\"H\": 133e-9", "\"H\": 313e-9", g),
 (GE, "_HEIGHTS = (-1e3, 850e3)", "_HEIGHTS = (-1e3, 600e3)", g),
 (GE, "height, *_HEIGHTS)", "height, -1e3, 899e3)", g),
 (GE, "Q[n - 1, n - 1] * (st if n > 1 else 1.0)", "Q[n - 1, n - 1] * st", g),
 (GE, "def lab_vector(field: dict, x_azimuth: float = 90.0)", "def lab_vector(field: dict, x_azimuth: float = 0.0)", g),
 # ---- 62 on: the processing's code
 # tracer
 (MF, "near_ = max(1e-8 * min(sizes + [length]), 3 * _TINY * max(sizes, default=0.0))", "near_ = 1e-8 * min(sizes + [length])", m),
 (MF, "for i_ in i[entered & hop]:", "for i_ in i[entered & hop & False]:", m),
 (MF, "elif any(np.any(q.inside(ahead)) for q in wires):", "elif False:", m),
 (MF, "if not through and solids and min(q.skin(x[i_]) for q in solids) < near_:", "if False:", m),
 (MF, "< min(1e-4 * h_ok[q] + 1e3 * tol, 1e-3 * s[i_]):", "< 1e-4 * h_ok[q] + 1e3 * tol:", m),
 (MF, "f[hop & ~good], h[i[hop & ~good]] = 0.0, 0.0 ", "pass ", m),
 # seeds
 (MF, "for _ in range(40):                                #", "for _ in range(9):                                #", m),
 (MF, "f = np.abs(_beside(field, X.reshape(-1, 3)).reshape(X.shape) @ nrm)", "f = np.abs(field.B(X) @ nrm)", m),
 (MF, "x_ = a + lo[todo[0]] * d", "x_ = a + 0 * d", m),
 (MF, "        part = np.concatenate([part, two[bad]])", "        part = np.concatenate([part, one[bad]])", m),
 (MF, "<= n <= 100_000 or", "<= n <= 1e18 or", m),
 # what overlaps
 (MF, "    _apart(path, _is_field(field))\n", "    _is_field(field)\n", m),
 (MF, "    _apart(coil, _is_field(field))\n", "    _is_field(field)\n", m),
 (MF, "    _apart(magnet, _is_field(field))\n", "    _is_field(field)\n", m),
 (MF, "    a, b = getattr(a, \"_shell\", a), getattr(b, \"_shell\", b)", "    a, b = a, b", m),
 (MF, "    level = radius - 1e-5 * size\n", "    level = -1e-5 * size\n", m),
 (MF, "    level = radius - 1e-5 * size\n", "    level = radius + 1e-5 * size\n", m),
 (MF, "            level = max(level, 4 * _TINY * size)\n", "            pass\n", m),
 (MF, "for k in range(0, len(p), m)]) - s.wire_radius", "for k in range(0, len(p), m)])", m),
 (MF, "return s._to_section(p, signed=True)", "return s._to_section(p)", m),
 (MF, "return np.where(s.inside(X), -1.0, 1.0) * s.skin(X)", "return s.skin(X)", m),
 (MF, "* (1 - 1e-6) or max(a._near, b._near)", "* (1 - 1e-6)", m),
 (MF, "reach = (a.radius + b.radius) * (1 - 1e-6)", "reach = a.radius * (1 - 1e-6)", m),
 (MF, "hit &= np.linalg.norm(x - c, axis=-1) > 4 * reach", "pass", m),
 (MF, "        t = np.where((t > 0) & (t < 1), t, 0.0)\n", "        t = np.zeros(t.shape)\n", m),
 (MF, "ends = [(t, (vr + t * uv) / m2), ", "ends = [", m),
 (MF, "    if not len(P) or not np.max(s._offset(P)) > eps:\n        return None\n", "    if not len(P):\n        return None\n", m),
 (MF, "r2 = m.body.R ** 2 - (z - c[2]) ** 2", "r2 = m.body.R ** 2", m),
 (MF, "full = _Convex(\"rod\", middle, s._F, np.array([w.inner + w.thickness, half]))", "full = _Convex(\"rod\", middle, s._F, np.array([w.inner, half]))", m),
 (MF, "p, rim = (w.inner + w.thickness, 0.0) if w.shape == \"square\" else (w.inner, w.thickness)", "p, rim = (w.inner + w.thickness, 0.0)", m),
 (MF, "    x = _common(_hull(m), full)\n    if x is None:\n        return None\n", "    x = _common(_hull(m), full)\n    if x is None:\n        x = m.centre\n", m),
 (MF, "    if _hollow(m):\n        L = ", "    if False:\n        L = ", m),
 (MF, "        if s._offset(x) >= 0:\n", "        if True:\n", m),
 (MF, "lo = np.where(flat, 0.0, np.maximum(np.min(cut, axis=1), 0.0))", "lo = np.zeros(len(d))", m),
 (MF, "hi = np.where(flat, np.where(np.abs(a[:, 2]) <= half, 1.0, -1.0), np.minimum(np.max(cut, axis=1), 1.0))", "hi = np.ones(len(d))", m),
 (MF, "        if k % 2 and k < 400 and det", "        if False and det", m),
 (MF, "v = np.abs(p) @ self.d + self.rim * math.hypot(p[0], p[1])", "v = np.abs(p) @ self.d", m),
 (MF, "q[:2] += e if n <= self.rim else e * (self.rim / n)", "pass", m),
 (MF, "        if x is None or not (_hollow(a) or _hollow(b)):\n", "        if True:\n", m),
 # the rest
 (MF, "    if diameter < 0:\n", "    if False:\n", m),
 (MF, "if not len(self.coefficients) or not np.all(np.isfinite(self.coefficients)):", "if not len(self.coefficients):", m),
 (MF, "if len(big) else [0.0], uniform)", ", uniform)", m),
 (MF, "c.Br = c.K = c.moment = 0.0", "c.Br = 0.0", m),
 (MF, "            c = _demagnetised(b)\n", "            c = b\n", m),
 (MF, "or max(a._near, b._near)\n    joints", "or 3 * max(a._near, b._near)\n    joints", m),
 (MF, "    n = max(1, _CHUNK // (d[0].size * 48 * (lev + 1)))", "    n = len(d)", m),
 (MF, "f0[k:k + n], h, lev)", "0 * f0[k:k + n], h, lev)", m),
]
sv = []
for j, (f, old, new, t) in enumerate(M):
    if a.only and str(j) not in a.only.split(",") or not a.only and j % a.n != a.k: continue
    p = P/f; src = p.read_text()
    if src.count(old) != 1 or old == new: print(j, "COUNT", src.count(old), old[:80], flush=True)
    if src.count(old) < 1: continue
    p.write_text(src.replace(old, new, 1)); t0 = time.time()
    try:
        r = subprocess.run(["python3", "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", TT+t], capture_output=True, text=True, timeout=240, cwd="/lf/lfphys")
        dead = r.returncode != 0; why = [q for q in r.stdout.splitlines() if q.startswith(("FAILED", "ERROR"))][:1]
    except subprocess.TimeoutExpired: dead, why = True, ["timeout"]
    finally: p.write_text(src)
    if not dead: sv.append(j)
    print(j, "killed  " if dead else "SURVIVED", f"{time.time()-t0:4.0f} s", new[:90].strip().replace("\n", " "), "|", (why or [""])[0][:100], flush=True)
print("done", len(M), "survived:", sv, flush=True)
