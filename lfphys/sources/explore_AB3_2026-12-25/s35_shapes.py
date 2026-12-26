# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S35 design prototype: the two shapes missing in ``core.optics.rays`` for a half-cylinder, a bent bar and a bent
fibre, put under the engine's own non-sequential trace (``trace_scene``) without changing it:

* a cylinder's part: ``CylinderPart(radius, half_length, phi0, phi1)`` (a sector of local polar angles, degrees);
* a torus's part: ``TorusPart(major, radius, phi0, phi1)``: (sqrt(x^2 + y^2) - R)^2 + z^2 = a^2 about the local z axis.

Both are what the design asks the engine for (``Cylinder(..., sector=...)`` and ``Torus``). Run as a script it checks
them: (1) a half-cylinder against the 2-D closed form; (2) the torus's roots against bisection and, for a ray in the
torus's plane, against the two concentric circles; (3) the torus with R -> infinity against a straight cylinder; (4) the
conserved quantity r cos(beta) of an in-plane ray in a bend; (5) the ledger of energy."""
import argparse
import math
from dataclasses import dataclass

import numpy as np

from lfphys.core.optics import rays as R


@dataclass(frozen=True)
class CylinderPart(R.Cylinder):
    """A part of a cylinder's wall: local polar angles from phi0 to phi1 (degrees, phi1 - phi0 <= 360)."""
    phi0: float = 0.0
    phi1: float = 360.0


@dataclass(frozen=True)
class TorusPart(R.Cylinder):
    """A torus of tube radius ``radius`` whose tube's centre runs on a circle ``major`` about the local z axis, between
    the polar angles phi0 and phi1 (degrees). (``half_length`` is unused; the engine's version is a shape of its own.)"""
    half_length: float = 1.0
    major: float = 10.0
    phi0: float = 0.0
    phi1: float = 360.0


def _in_sector(x, y, phi0, phi1):
    if phi1 - phi0 >= 360.0:
        return np.ones(np.shape(x), bool)
    m = math.radians(0.5 * (phi0 + phi1))
    h = math.radians(0.5 * (phi1 - phi0))
    # the angle from the sector's middle, in (-pi, pi]
    d = np.arctan2(y * math.cos(m) - x * math.sin(m), x * math.cos(m) + y * math.sin(m))
    return np.abs(d) <= h + 1e-12


def torus_f(q, major, a):
    """The signed distance to the tube's wall (< 0 inside the tube)."""
    return np.hypot(np.hypot(q[..., 0], q[..., 1]) - major, q[..., 2]) - a


def torus_roots(q, d, major, a, on_surface):
    """The real roots of the ray-torus quartic (N, 4), NaN where none; for a ray starting on the wall (``on_surface``)
    the root t = 0 is divided out (a cubic); each root polished by Newton's steps on the signed distance."""
    b = np.einsum("ij,ij->i", q, d)
    G = np.einsum("ij,ij->i", q, q) + major ** 2 - a ** 2
    s2 = d[:, 0] ** 2 + d[:, 1] ** 2
    pd = q[:, 0] * d[:, 0] + q[:, 1] * d[:, 1]
    p2 = q[:, 0] ** 2 + q[:, 1] ** 2
    c3, c2 = 4 * b, 4 * b * b + 2 * G - 4 * major ** 2 * s2
    c1, c0 = 4 * b * G - 8 * major ** 2 * pd, G * G - 4 * major ** 2 * p2
    n = len(q)
    out = np.full((n, 4), np.nan)
    for sel, deg in ((np.flatnonzero(~on_surface), 4), (np.flatnonzero(on_surface), 3)):
        if not len(sel):
            continue
        C = np.zeros((len(sel), deg, deg))
        for k in range(deg - 1):
            C[:, k + 1, k] = 1.0
        co = [c0, c1, c2, c3] if deg == 4 else [c1, c2, c3]
        for k in range(deg):
            C[:, k, deg - 1] = -co[k][sel]
        w = np.linalg.eigvals(C)
        scale = 1e-6 * (major + a)
        real = np.abs(w.imag) < scale
        t = np.where(real, w.real, np.nan)
        for _ in range(4):
            P = q[sel][:, None, :] + t[:, :, None] * d[sel][:, None, :]
            rho = np.hypot(P[..., 0], P[..., 1])
            ax = np.hypot(rho - major, P[..., 2])
            f = ax - a
            with np.errstate(divide="ignore", invalid="ignore"):
                df = ((rho - major) * (P[..., 0] * d[sel][:, None, 0] + P[..., 1] * d[sel][:, None, 1]) / rho
                      + P[..., 2] * d[sel][:, None, 2]) / ax
                step = np.where(np.abs(df) > 1e-9, f / df, 0.0)
            t = np.where(np.abs(step) < 0.1 * a, t - step, t)
        P = q[sel][:, None, :] + t[:, :, None] * d[sel][:, None, :]
        t = np.where(np.abs(torus_f(P, major, a)) < 1e-9 * (major + a), t, np.nan)
        out[sel, :deg] = t
    return out


_hit0, _norm0 = R._hit_distance, R._oriented_normal


def _hit(srf, P, D, departing):
    sh = srf.shape
    if not isinstance(sh, (CylinderPart, TorusPart)):
        return _hit0(srf, P, D, departing)
    q, d = srf.pose.to_local(P, D)
    if isinstance(sh, TorusPart):
        t = torus_roots(q, d, sh.major, sh.radius, departing)
        with np.errstate(invalid="ignore"):
            X = q[:, None, :] + t[:, :, None] * d[:, None, :]
            good = np.isfinite(t) & (t > R._T_AHEAD) & _in_sector(X[..., 0], X[..., 1], sh.phi0, sh.phi1)
        return np.min(np.where(good, t, np.inf), axis=1)
    best = np.full(len(P), np.inf)
    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        roots, real = R._round_roots(q, d, d[:, 0] ** 2 + d[:, 1] ** 2, q[:, 0] * d[:, 0] + q[:, 1] * d[:, 1],
                                     q[:, 0] ** 2 + q[:, 1] ** 2 - sh.radius ** 2)
        first = np.abs(roots[0]) <= np.abs(np.where(np.isnan(roots[1]), np.inf, roots[1]))
        for tt, ex in zip(roots, (departing & first, departing & ~first)):
            good = real & np.isfinite(tt) & (tt > R._T_AHEAD) & ~ex
            x, y, z = (q[:, k] + tt * d[:, k] for k in range(3))
            good &= (np.abs(z) <= sh.half_length * (1 + 1e-12)) & _in_sector(x, y, sh.phi0, sh.phi1)
            best = np.where(good & (tt < best), tt, best)
    return best


def _norm(srf, Pa, Da):
    sh = srf.shape
    if not isinstance(sh, TorusPart):
        return _norm0(srf, Pa, Da)
    q, d = srf.pose.to_local(Pa, Da)
    rho = np.hypot(q[:, 0], q[:, 1])
    N = np.stack([q[:, 0] * (1 - sh.major / rho), q[:, 1] * (1 - sh.major / rho), q[:, 2]], axis=1)
    N /= np.linalg.norm(N, axis=1)[:, None]
    s = np.einsum("ij,ij->i", N, d)
    N = N * np.where(s < 0, -1.0, 1.0)[:, None]
    return srf.pose.vectors_to_global(N), s > 0


R._hit_distance, R._oriented_normal = _hit, _norm


# --- builders (what the engine would offer) -----------------------------------------------------------------------
def half_cylinder(radius, height, glass, *, ambient=R.AIR, flat_z=0.0, name="block"):
    """A half-cylinder of ``radius`` standing on the disc's plane x-z: the flat face in the plane z = flat_z (its
    centre at x = 0), the round one towards +z, the cylinder's axis along y. Its polished top and bottom are left as
    absorbing ends (rays in the disc's plane never meet them)."""
    h = height / 2
    flat = R.flat_face([(-radius, -h, flat_z), (radius, -h, flat_z), (radius, h, flat_z), (-radius, h, flat_z)],
                       (0, 0, 1), inside=glass, outside=ambient, name=name + ":flat")
    pose = R.Pose((0.0, 0.0, flat_z), (0.0, 1.0, 0.0), (1.0, 0.0, 0.0))  # local x = global z, local y = global x
    curved = R.PosedSurface(CylinderPart(radius, h, -90.0, 90.0), pose, None, "refract", glass, ambient,
                            name=name + ":round")
    return [flat, curved]


def main():
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    rng = np.random.default_rng(1)
    n = 1.49
    glass = R.Constant(n, name="acrylic")

    print("(1) half-cylinder R = 25 mm, n = 1.49, against the 2-D closed form")
    sc = R.Scene(half_cylinder(25.0, 20.0, glass))
    worst = 0.0
    for _ in range(300):
        al = math.radians(rng.uniform(-80, 80))
        x0 = rng.uniform(-12, 12)
        d = np.array([math.sin(al), 0, math.cos(al)])
        P = np.array([x0, 0, 0]) - 60 * d
        r = R.trace_scene(sc, 589.0, P[None], d[None], split=False)
        k = np.flatnonzero(r.escaping)
        # closed form: refraction at z = 0, then at the circle
        ga = math.asin(math.sin(al) / n)
        u = np.array([math.sin(ga), math.cos(ga)])
        b = x0 * u[0]
        s = -b + math.sqrt(b * b - x0 * x0 + 625.0)
        Q = np.array([x0, 0.0]) + s * u
        N = Q / 25.0
        si = u[0] * N[1] - u[1] * N[0]
        if abs(n * si) >= 1 or abs(Q[0]) >= 25:
            continue
        t = math.asin(n * si)
        phiN = math.atan2(N[0], N[1])
        out = phiN + t
        got = math.atan2(r.D[k[0], 0], r.D[k[0], 2])
        worst = max(worst, abs(out - got), np.hypot(*(r.P0[k[0], [0, 2]] - Q)))
    print(f"    300 random rays: largest difference of the exit angle (rad) and the exit point (mm): {worst:.1e}")

    print("(2) torus R = 25, a = 0.49 mm: roots against bisection; a ray in its plane against two circles")
    maj, a = 25.0, 0.49
    phi = rng.uniform(0, 2 * np.pi, 400)
    rr = maj + rng.uniform(-0.48, 0.48, 400)
    q = np.stack([rr * np.cos(phi), rr * np.sin(phi), np.zeros(400)], 1)
    v = rng.normal(size=(400, 3))
    v /= np.linalg.norm(v, axis=1)[:, None]
    t = torus_roots(q, v, maj, a, np.zeros(400, bool))
    tpos = np.nanmin(np.where(t > 1e-9, t, np.nan), axis=1)
    err = 0.0
    for i in range(400):
        ts = np.linspace(0, 60, 240001)
        f = torus_f(q[i] + ts[:, None] * v[i], maj, a)
        k = int(np.argmax(f > 0))
        lo, hi = ts[k - 1], ts[k]
        for _ in range(60):
            m = 0.5 * (lo + hi)
            lo, hi = (m, hi) if torus_f(q[i] + m * v[i], maj, a) < 0 else (lo, m)
        err = max(err, abs(tpos[i] - 0.5 * (lo + hi)))
    print(f"    400 random rays inside the tube: nearest wall, quartic against bisection: {err:.1e} mm")
    v2 = np.stack([-np.sin(phi + 0.1), np.cos(phi + 0.1), 0 * phi], 1)
    t = torus_roots(q, v2, maj, a, np.zeros(400, bool))
    tpos = np.nanmin(np.where(t > 1e-9, t, np.nan), axis=1)
    b = np.einsum("ij,ij->i", q, v2)
    co = -b + np.sqrt(b * b - rr ** 2 + (maj + a) ** 2)
    di = b * b - rr ** 2 + (maj - a) ** 2
    ci = np.where((di > 0) & (b < 0), -b - np.sqrt(np.maximum(di, 0)), np.inf)
    print(f"    400 rays in the plane against the circles R +- a: {np.max(np.abs(tpos - np.minimum(co, ci))):.1e} mm")

    print("(3) a torus of R = 1e5 mm against a straight cylinder of the same tube")
    maj = 1e5
    ang = rng.uniform(0, 2 * np.pi, 200)
    rad = a * np.sqrt(rng.uniform(0, 1, 200))
    x, z = rad * np.cos(ang), rad * np.sin(ang)
    v = np.stack([rng.normal(0, 0.2, 200), np.ones(200), rng.normal(0, 0.2, 200)], 1)
    v /= np.linalg.norm(v, axis=1)[:, None]
    t = torus_roots(np.stack([maj + x, 0 * x, z], 1), v, maj, a, np.zeros(200, bool))
    tpos = np.nanmin(np.where(t > 1e-9, t, np.nan), axis=1)
    A, B = v[:, 0] ** 2 + v[:, 2] ** 2, x * v[:, 0] + z * v[:, 2]
    tc = (-B + np.sqrt(B * B - A * (x * x + z * z - a * a))) / A
    print(f"    largest relative difference of the chord: {np.max(np.abs(tpos / tc - 1)):.1e} (the bend's own effect, of the "
          f"order L^2/(2 R a) = {np.max(tc ** 2 / (2 * maj * a)):.1e})")

    print("(4) a ray in the bend's plane: r cos(beta) is conserved from wall to wall (R = 25 mm, a = 0.49 mm, 360 deg)")
    core, clad = R.Constant(1.49, name="core"), R.Constant(math.sqrt(1.49 ** 2 - 0.25), name="cladding")
    wall = R.PosedSurface(TorusPart(radius=a, major=25.0, phi0=0, phi1=360), R.Pose(), None, "refract", core, clad)
    sc = R.Scene([wall], ambient=clad)
    th = 0.05
    P = np.array([[25.0 + 0.2, 0.0, 0.0]])
    D = np.array([[math.sin(th), math.cos(th), 0.0]])
    r = R.trace_scene(sc, 650.0, P, D, medium=core, split=False, max_events=150)
    J = r.P0[:, 0] * r.D[:, 1] - r.P0[:, 1] * r.D[:, 0]
    print(f"    {len(J)} segments: r cos(beta) = {J[0]:.9f} mm, largest change {np.max(np.abs(J - J[0])):.1e} mm; z stays "
          f"{np.max(np.abs(r.P0[:, 2])):.1e} mm")

    print("(5) the ledger: 400 rays split by Fresnel in a fibre's bend of 90 deg with cladding and air around it")
    b_ = 0.50
    from s35_guide_scene import bent_fibre  # noqa: PLC0415
    sc = bent_fibre(0.49, b_, 6.0, 90.0, 2.0, core, clad)
    rad = 0.49 * np.sqrt(rng.uniform(0, 1, 400))
    ang = rng.uniform(0, 2 * np.pi, 400)
    P = np.stack([6.0 + rad * np.cos(ang), np.full(400, -2.0 - 1e-3), rad * np.sin(ang)], 1)
    D = np.tile([0.0, 1.0, 0.0], (400, 1))
    r = R.trace_scene(sc, 650.0, P, D, floor=1e-4, max_events=400)
    led = r.ledger
    print("    " + ", ".join(f"{k} {led[k]:.4f}" for k in ("launched", "escaped", "bulk", "floor", "truncated", "mismatch",
                                                          "stopped", "balance")))


if __name__ == "__main__":
    main()
