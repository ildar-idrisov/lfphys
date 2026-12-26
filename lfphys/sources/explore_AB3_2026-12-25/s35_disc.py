# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S35 design prototype: a ray of finite width on a half-cylinder standing on a graduated disc, by the engine's
non-sequential trace (with ``s35_shapes``' cylinder sector). Into the block through its flat face and out of it: where
the refracted and the reflected light cross the disc's scale, their widths, their shares of the power, what a ray that
misses the disc's centre does, how sharply the critical angle is seen (with a ray box's light that is not parallel, in
white light, by the power and by the brightness on the scale), the colours near it; the lab's n from the slope of
sin(alpha) against sin(gamma) and what each wrong way gives. Second methods: Snell's and Fresnel's closed forms, a plane
ray calculation of the block (``plane_out``)."""
import argparse
import math

import numpy as np

import s35_shapes as S
from lfphys.core.optics import rays as R
from s35_common import ACRYLIC, BLOCKS, CROWN, FLINT, LASER, WATER, fresnel_mean, lamp

deg, rad = math.degrees, math.radians
_SC = {}


def scene(block, radius):
    key = (block, radius)
    if key not in _SC:
        _SC[key] = R.Scene(S.half_cylinder(radius, 20.0, BLOCKS[block]))
    return _SC[key]


def water_cell(radius=30.0, wall=2.0):
    """LD's semicircular cell (60 mm across) with walls of ``wall`` mm of acrylic (an assumption), water inside."""
    h = 10.0
    r = radius - wall
    x1 = math.sqrt(radius ** 2)
    out = [R.flat_face([(-x1, -h, 0), (x1, -h, 0), (x1, h, 0), (-x1, h, 0)], (0, 0, 1), inside=ACRYLIC, outside=R.AIR,
                       name="cell:flat outside")]
    xi = math.sqrt(r * r - wall * wall)
    out.append(R.flat_face([(-xi, -h, wall), (xi, -h, wall), (xi, h, wall), (-xi, h, wall)], (0, 0, 1), inside=WATER,
                           outside=ACRYLIC, name="cell:flat inside"))
    pose = R.Pose((0, 0, 0), (0, 1, 0), (1, 0, 0))
    ph = deg(math.acos(wall / r))
    out.append(R.PosedSurface(S.CylinderPart(r, h, -ph, ph), pose, None, "refract", WATER, ACRYLIC, name="cell:round in"))
    out.append(R.PosedSurface(S.CylinderPart(radius, h, -90, 90), pose, None, "refract", ACRYLIC, R.AIR,
                              name="cell:round out"))
    return R.Scene(out)


def run(sc, alpha, lam=LASER, width=2.0, offset=0.0, side="in", rho=125.0, n=201, floor=1e-5, split=True):
    """The slit's rays (``n`` parallel rays over ``width`` mm; the middle one passes the flat face ``offset`` mm from the
    disc's centre, measured along the face) at the incidence ``alpha`` (deg): ``side`` "in": from the air on the flat
    face; "out": through the round face from the block's side. Returns the groups: refracted light and reflected light
    (their rim angles, power shares)."""
    a = rad(alpha)
    d = np.array([math.sin(a), 0.0, math.cos(a)]) if side == "in" else np.array([math.sin(a), 0.0, -math.cos(a)])
    perp = np.array([d[2], 0.0, -d[0]])
    off = ((np.arange(n) + 0.5) / n - 0.5) * width
    P0 = np.array([offset, 0.0, 0.0]) - (rho + 30.0) * d
    P = P0 + off[:, None] * perp
    r = R.trace_scene(sc, lam, P, np.repeat(d[None], n, 0), floor=floor, split=split, max_events=40)
    esc = np.flatnonzero(r.escaping)
    flats = {i for i, x in enumerate(sc.surfaces) if ":flat" in x.name}
    res = {"ledger": r.ledger, "r": r}
    for k, sgn in (("refr", 1.0), ("refl", -1.0)):
        s = sgn if side == "in" else -sgn
        # the light that ends on this side of the flat face's plane after one refraction or one reflection there
        sel = [i for i in esc if r.D[i, 2] * s > 0 and _kind(r, i, flats) == k]
        if not sel:
            res[k] = None
            continue
        sel = np.array(sel)
        Q, u, p = r.P0[sel], r.D[sel], r.power0[sel]
        b = Q[:, 0] * u[:, 0] + Q[:, 2] * u[:, 2]
        t = -b + np.sqrt(b * b - Q[:, 0] ** 2 - Q[:, 2] ** 2 + rho ** 2)
        X = Q + t[:, None] * u
        ang = np.degrees(np.arctan2(X[:, 0], s * X[:, 2]))  # from the normal, + towards the side the light goes on
        dr = np.degrees(np.arctan2(u[:, 0], s * u[:, 2]))
        w = p / p.sum()
        res[k] = {"share": float(p.sum() / n), "rim": float(w @ ang), "lo": float(ang.min()), "hi": float(ang.max()),
                  "dir": float(w @ dr), "dlo": float(dr.min()), "dhi": float(dr.max()),
                  "mid": float(ang[np.argmin(np.abs(r.origin[sel] - n // 2))]), "ang": ang, "p": p, "n": len(sel)}
    return res


def _kind(r, i, flats):
    """'refr': no partial or total reflection on the way; 'refl': one reflection, at a flat face, and out."""
    k = int(r.n_fresnel[i])
    if k == 0:
        return "refr"
    if k == 1:
        ch = r.path(int(i))                       # the surface where the one reflection happened: born reflect or tir
        where = [s for s, b in ch if b in ("reflect", "tir")]
        return "refl" if where and where[0] in flats else "other"
    return "other"


LAMS = np.arange(440.0, 681.0, 30.0)


def scale_reading(x0, u, rho):
    """The angle (deg, from the normal) at which the line through (x0, 0) along the unit vector u = (x, z) crosses the scale
    of radius rho on the side it comes from; asserts that the point lies on the scale."""
    q = np.array([x0, 0.0])
    b = float(q @ u)
    t = b + math.sqrt(b * b - q @ q + rho * rho)               # X = q - t u, |X| = rho, t > 0
    X = q - t * u
    assert abs(math.hypot(*X) - rho) < 1e-9 * rho, (x0, X)
    return deg(math.atan2(-X[0], -X[1]))


def beam(alpha, side, width, offset, div, slit_at, n, m):
    """A slit ``width`` mm wide standing ``slit_at`` mm before the disc's centre, its middle aimed at the flat face's point
    ``offset``; every point of it sends the directions within +-``div`` deg evenly (a lamp's filament of even brightness in
    the focal plane of the ray box's lens). Returns the points and the directions of n x m rays."""
    a = rad(alpha)
    sz = 1.0 if side == "in" else -1.0
    d0 = np.array([math.sin(a), 0.0, sz * math.cos(a)])
    perp = np.array([d0[2], 0.0, -d0[0]])
    y = ((np.arange(n) + 0.5) / n - 0.5) * width
    e = np.radians(((np.arange(m) + 0.5) / m - 0.5) * 2 * div)
    Y, E = (x.ravel() for x in np.meshgrid(y, e, indexing="ij"))
    D = np.cos(E)[:, None] * d0 + np.sin(E)[:, None] * perp
    C = np.array([offset, 0.0, 0.0]) - slit_at * d0 + Y[:, None] * perp
    return C - 60.0 * D, D                                     # started 60 mm before the slit: outside every block


def refracted(sc, alpha, lam=LASER, width=2.0, offset=0.0, div=0.0, slit_at=0.0, n=201, m=1, side="out", rho=125.0):
    """The refracted light of that beam (no reflection on its way): the share of the launched power, each ray's angle on
    the scale of radius rho, its share."""
    P, D = beam(alpha, side, width, offset, div, slit_at, n, m)
    r = R.trace_scene(sc, lam, P, D, floor=1e-6, max_events=12)
    s = 1.0 if side == "in" else -1.0
    k = np.flatnonzero(r.escaping & (r.n_fresnel == 0) & (r.D[:, 2] * s > 0))
    Q, u, p = r.P0[k], r.D[k], r.power0[k] / (n * m)
    b = Q[:, 0] * u[:, 0] + Q[:, 2] * u[:, 2]
    t = -b + np.sqrt(b * b - Q[:, 0] ** 2 - Q[:, 2] ** 2 + rho ** 2)
    X = Q + t[:, None] * u
    return float(p.sum()), np.degrees(np.arctan2(X[:, 0], s * X[:, 2])), p


def plane_out(alpha, n1, radius, width=2.0, offset=0.0, div=0.0, slit_at=0.0, n=201, m=1):
    """The second method: the same share by a plane ray calculation in closed form (circle, flat face, Fresnel's mean)."""
    P, D = beam(alpha, "out", width, offset, div, slit_at, n, m)
    P, D = P[:, [0, 2]], D[:, [0, 2]]

    def T(na, nb, c):
        c2 = np.sqrt(np.maximum(1 - (na / nb) ** 2 * (1 - c * c), 0))
        ts, tp = 4 * na * nb * c * c2 / (na * c + nb * c2) ** 2, 4 * na * nb * c * c2 / (nb * c + na * c2) ** 2
        return 0.5 * (ts + tp)
    b = np.einsum("ij,ij->i", P, D)
    q = b * b - np.einsum("ij,ij->i", P, P) + radius ** 2
    t = -b - np.sqrt(np.maximum(q, 0))
    X = P + t[:, None] * D
    N = -X / radius
    c = np.einsum("ij,ij->i", N, D)
    c2 = np.sqrt(1 - (1 - c * c) / n1 ** 2)
    U = D / n1 + (c2 - c / n1)[:, None] * N
    x = X[:, 0] - X[:, 1] / U[:, 1] * U[:, 0]
    ok = (q > 0) & (X[:, 1] > 0) & (np.abs(x) < radius)
    return float((np.where(ok, T(1.0, n1, c) * T(n1, 1.0, np.abs(U[:, 1])), 0.0)).sum() / (n * m))


def falls_below(f, thr, lo, hi, steps=26):
    """The angle (deg) at which the falling f(angle) passes thr."""
    for _ in range(steps):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if f(mid) > thr else (lo, mid)
    return 0.5 * (lo + hi)


def slope(x, y):
    """The slope of y = k x through the origin and of y = k x + c (least squares)."""
    x, y = np.asarray(x), np.asarray(y)
    k0 = float((x @ y) / (x @ x))
    k1 = float(((x - x.mean()) @ (y - y.mean())) / ((x - x.mean()) @ (x - x.mean())))
    return k0, k1


def laser_and_lamp():
    """(D2)-(D4): the light's width and spread, the criterion, and the points of Lab 3."""
    n = ACRYLIC.n(LASER)
    thc = deg(math.asin(1 / n))

    def nof(x, true=n):
        return f"{x:.3f}° n {1 / math.sin(rad(x)):.4f} ({100 * (1 / math.sin(rad(x)) / true - 1):+.2f} %)"
    sc45, sc25 = scene("acrylic", 45.0), scene("acrylic", 25.0)
    print("(D2) the laser's beam, whose width no page prints (R 45 mm, 635 nm, below 1 %): " + "; ".join(
        f"{w:g} mm: " + nof(falls_below(lambda x: refracted(sc45, x, width=w)[0], 0.01, thc - 1, thc + 3)) for w in (1.0, 2.0, 3.0)))
    print("(D3) a ray box's light is not parallel: a filament 2h wide in the focal plane of a lens f spreads it by ±h/f:")
    print("     f = 75 mm (Eisco's lens): " + ", ".join(f"2h = {w:g} mm: ±{deg(math.atan(w / 2 / 75)):.2f}°" for w in (1.0, 1.3, 3.0, 5.0)))
    print("     slit 2 mm, 635 nm, the refracted light below 1 % of the launched; the slit at the disc's centre line (an ideal) | at the scale's edge")
    err = 0.0
    for nm, sc, RR, far in (("R 25 mm, scale 60 mm", sc25, 25.0, 60.0), ("R 45 mm, scale 125 mm", sc45, 45.0, 125.0)):
        print(f"     {nm}: a slit {RR * n / (n - 1):.0f} mm away is in the round face's focus: there the spread of directions does not reach the flat face")
        for div in (0.0, 0.25, 0.5, 1.0, 2.0):
            row = []
            for s in (0.0, far):
                f = lambda x: refracted(sc, x, div=div, slit_at=s, n=61, m=1 if div == 0 else 41)[0]
                row.append(nof(falls_below(f, 0.01, thc - 1, thc + 5)))
            for s in (0.0, far):
                err = max(err, abs(refracted(sc, thc + 0.2, div=div, slit_at=s, n=61, m=41)[0]
                                   - plane_out(thc + 0.2, n, RR, div=div, slit_at=s, n=61, m=41)))
            print(f"       ±{div:g}°: " + " | ".join(row))
        print("       the slit farther away, at " + " / ".join(f"{x:.0f}" for x in (far, 1.5 * far, 2 * far, 3 * far)) + " mm: " + "; ".join(
            f"±{div:g}°: " + " / ".join(f"{100 * (1 / math.sin(rad(falls_below(lambda x: refracted(sc, x, div=div, slit_at=s, n=61, m=41)[0], 0.01, thc - 1, thc + 5, 18))) / n - 1):+.2f}"
                                       for s in (far, 1.5 * far, 2 * far, 3 * far)) + " %" for div in (0.5, 1.0)))
    print(f"     check: the shares at 0.2° beyond the limit against the plane closed form: {err:.1e}")

    def white(sc, x, width, offset, div, s, k=41, m=21):
        wl = lamp(LAMS)[1]
        return sum(w * refracted(sc, x, lam=float(l), width=width, offset=offset, div=div, slit_at=s, n=k, m=m)[0] for l, w in zip(LAMS, wl))
    print("(D4) the points of Lab 3: the lamp (white, 2 mm slit at the scale's edge, ±0.5°, weighted by the eye's sensitivity) and")
    print("     the laser (635 nm, 1 mm): the angle at which the refracted light falls below 10 / 3 / 1 / 0.3 % of the launched")
    for nm, sc, med, far in (("acrylic R 45 mm", sc45, ACRYLIC, 125.0), ("acrylic R 25 mm", sc25, ACRYLIC, 60.0),
                             ("water cell R 30 mm", water_cell(), WATER, 125.0)):
        nd, nl = med.n(587.6), med.n(LASER)
        t0 = deg(math.asin(1 / nl))
        for light in ("lamp", "laser"):
            f = {o: ((lambda x, o=o: white(sc, x, 2.0, o, 0.5, far)) if light == "lamp"
                     else (lambda x, o=o: refracted(sc, x, width=1.0, offset=o)[0])) for o in (0.0, 1.0, -1.0)}
            tr = nd if light == "lamp" else nl
            c = [falls_below(f[0.0], q, t0 - 2, t0 + 4, 16) for q in (0.1, 0.03, 0.01, 0.003)]
            p, q = (falls_below(f[o], 0.01, t0 - 4, t0 + 6, 16) for o in (1.0, -1.0))
            print(f"     {nm}, {light} (true n {tr:.4f}): " + " / ".join(f"{x:.2f}°" for x in c) + " -> n "
                  + " / ".join(f"{1 / math.sin(rad(x)):.4f}" for x in c) + f" ({100 * (1 / math.sin(rad(c[2])) / tr - 1):+.2f} % at 1 %)")
            print(f"        1 mm off the centre: {p:.2f}° (+) n {1 / math.sin(rad(p)):.4f}, {q:.2f}° (-) n {1 / math.sin(rad(q)):.4f}; "
                  f"half the angle between the two sides {0.5 * (p + q):.2f}° n {1 / math.sin(rad(0.5 * (p + q))):.4f}")
    print("(D5) judged by the brightness on the scale (power per mm, a window of 1 mm) against its value 10° before the limit, 635 nm:")
    for nm, sc, w, div, far in (("R 45 mm, laser 1 mm", sc45, 1.0, 0.0, 125.0), ("R 45 mm, slit 2 mm, ±0.5°", sc45, 2.0, 0.5, 125.0),
                                ("R 25 mm, slit 2 mm, ±0.5°", sc25, 2.0, 0.5, 60.0)):
        def peak(x):
            _, g, p = refracted(sc, x, width=w, div=div, slit_at=far if div else 0.0, n=201 if div else 2001, m=41 if div else 1, rho=far)
            if not len(g):
                return 0.0
            mm = np.sort(np.radians(g) * far)
            o = np.argsort(np.radians(g) * far)
            c = np.concatenate([[0.0], np.cumsum(p[o])])
            return float((c[np.searchsorted(mm, mm + 1.0, side="right")] - c[:-1]).max())
        p0 = peak(thc - 10)
        xs = np.arange(thc - 3, thc + 2.0, 0.02)
        ys = np.array([peak(x) for x in xs]) / p0
        print(f"     {nm}: at the limit {100 * np.interp(thc, xs, ys):.0f} %; below 1/10, 1/30, 1/100 from "
              + ", ".join(nof(float(xs[np.flatnonzero(ys > q).max()])) for q in (0.1, 1 / 30, 0.01)))


def main():
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    print("(B) into the block through its flat face, the ray's middle on the disc's centre; 635 nm, slit 2 mm, the scale")
    print("    at 125 mm (3B's disc, 250 mm across); blocks: acrylic R 45 mm (3B, 90 mm across), crown R 50 mm (Eisco, 100")
    print("    mm), water cell R 30 mm (LD 459 52, walls 2 mm assumed)")
    scs = {"acrylic": (scene("acrylic", 45.0), ACRYLIC), "crown": (scene("crown", 50.0), CROWN),
           "flint": (scene("flint", 45.0), FLINT), "water cell": (water_cell(), WATER)}
    err = 0.0
    for nm, (sc, m) in scs.items():
        print(f"    {nm}: alpha: gamma by Snell | the scale at the light's middle (edges) | reflected %, refracted out %")
        for a in (10, 20, 30, 45, 60, 75, 80):
            q = run(sc, a)
            g = deg(math.asin(math.sin(rad(a)) / m.n(LASER)))
            f, e = q["refr"], q["refl"]
            print(f"      {a:2d}°: {g:6.3f}° | {f['rim']:6.3f}° ({f['lo']:.2f} … {f['hi']:.2f}) | {100 * e['share']:5.2f}, "
                  f"{100 * f['share']:5.2f}")
            if nm != "water cell":
                rr = fresnel_mean(1.0, m.n(LASER), rad(a))[2]
                err = max(err, abs(e["share"] - rr))
                thin = run(sc, a, width=1e-4, n=3)["refr"]
                err2 = abs(thin["mid"] - g)
                err = max(err, abs(rad(err2)))
    print(f"    check: a thin ray's scale reading = Snell's angle and the reflected share = Fresnel's: {err:.1e}")

    print("(C) the exam kit's half-cylinder (FIPI set 4: 50 mm across, n about 1.5; acrylic here) on a printed scale of")
    print("    60 mm (assumed): the ray's middle misses the centre by delta along the flat face; reading at the light's middle")
    sc = scene("acrylic", 25.0)
    n = ACRYLIC.n(LASER)
    al = np.arange(10, 81, 10.0)
    rng = np.random.default_rng(3)
    print(f"    the acrylic's n at 635 nm: {n:.4f}")
    print("    + : the ray meets the flat face beyond the centre, on the side it travels towards; - : before the centre")
    both = {}
    for dl in (0.0, 1.0, 2.0, 5.0, -1.0, -2.0, -5.0):
        g = np.array([run(sc, a, offset=dl, rho=60.0, n=41)["refr"]["rim"] for a in al])
        both[dl] = g
        # the scale read for the incident ray too: where its middle crosses the scale before the block
        ar = np.array([scale_reading(dl, np.array([math.sin(rad(a)), math.cos(rad(a))]), 60.0) for a in al])
        k0, k1 = slope(np.sin(np.radians(g)), np.sin(np.radians(al)))
        q0, q1 = slope(np.sin(np.radians(g)), np.sin(np.radians(ar)))
        print(f"      delta {dl:+.0f} mm: gamma " + " ".join(f"{x:6.2f}" for x in g) + f" | alpha set exactly: n = {k0:.4f} (through 0), "
              f"{k1:.4f} (with an offset) | both read on the scale: {q0:.4f}, {q1:.4f}")
    for dl in (1.0, 2.0, 5.0):
        g = 0.5 * (both[dl] + both[-dl])                       # the disc turned to the other side of the normal: -delta
        print(f"      delta {dl:.0f} mm, alpha set to both sides of the normal and the two gammas averaged: n = "
              f"{slope(np.sin(np.radians(g)), np.sin(np.radians(al)))[0]:.4f} (through 0)")
    for div in (0.5, 2.0):                                     # a ray box's light spread by +-div, its slit at the scale
        g = []
        for a in al:
            y, x, p = refracted(sc, a, width=2.0, div=div, slit_at=60.0, n=21, m=21, side="in", rho=60.0)
            g.append(float(p @ x / p.sum()))
        print(f"      the light spread by ±{div}° (the slit at the scale's edge), read at its middle: n = "
              f"{slope(np.sin(np.radians(g)), np.sin(np.radians(al)))[0]:.4f} (through 0)")
    # other wrong ways
    g0 = np.array([run(sc, a, rho=60.0, n=41)["refr"]["rim"] for a in al])
    gl = np.array([run(sc, a, rho=60.0, n=41)["refr"]["lo"] for a in al])
    gh = np.array([run(sc, a, rho=60.0, n=41)["refr"]["hi"] for a in al])
    for nm, xx, yy in (("one edge of the light (nearer the normal)", gl, al), ("its other edge", gh, al),
                       ("angles counted from the face (90° - alpha, 90° - gamma)", 90 - g0, 90 - al)):
        k0, k1 = slope(np.sin(np.radians(xx)), np.sin(np.radians(yy)))
        print(f"      {nm}: n = {k0:.4f} (through 0), {k1:.4f} (with an offset)")
    print("      alpha / gamma instead of the sines: " + " ".join(f"{a:.0f}°: {a / g:.3f}" for a, g in zip(al, g0)))
    # the reading error of the scale: Monte Carlo
    for sg, label in ((0.5, "±0.5° (uniform, half a division)"), (1.0, "±1° (uniform)")):
        ks = []
        for _ in range(4000):
            aa = al + rng.uniform(-sg, sg, len(al))
            bb = g0 + rng.uniform(-sg, sg, len(al))
            ks.append(slope(np.sin(np.radians(bb)), np.sin(np.radians(aa)))[0])
        print(f"      reading errors {label} on both angles, 8 angles 10°…80°: n = {np.mean(ks):.4f} ± {np.std(ks):.4f}")
    for a in (20, 40, 60, 80):
        g = deg(math.asin(math.sin(rad(a)) / n))
        q = np.sin(np.radians(a + rng.uniform(-0.5, 0.5, 40000))) / np.sin(np.radians(g + rng.uniform(-0.5, 0.5, 40000)))
        lin = n * math.hypot(rad(0.5) / math.tan(rad(a)), rad(0.5) / math.tan(rad(g))) / math.sqrt(3)
        print(f"      one angle {a}°, the same ±0.5° (uniform) on both: n = {q.mean():.3f} ± {q.std():.3f} (one standard "
              f"deviation; linear {lin:.3f})")
    ks, k60 = [], []
    for _ in range(4000):
        bb = g0 + rng.normal(0, 1.5, len(al))
        ks.append(slope(np.sin(np.radians(bb)), np.sin(np.radians(al)))[0])
        k60.append(math.sin(rad(60)) / math.sin(rad(g0[5] + rng.normal(0, 1.5))))
    print(f"      errors of gamma of 1.5° RMS (PASCO's Trial 2 and Table 4.1 below): eight angles n = {np.mean(ks):.3f} ± "
          f"{np.std(ks):.3f}, one angle of 60° ± {np.std(k60):.3f}")

    print("(C2) a real class's table: PASCO OS-8515C, Teacher's Guide, Table 10.1 (its D-shaped lens, acrylic, read to 0.5°)")
    ai = np.arange(0, 81, 10.0)
    g1 = np.array([0, 7.0, 13.5, 20.0, 25.5, 31.0, 35.5, 39.5, 41.0])
    b2 = np.array([1.0, 7.5, 19.5, 30.0, 39.0, 49.0, 59.0, 70.0, 77.0])
    nd = ACRYLIC.n(589.0)
    e1 = g1 - np.degrees(np.arcsin(np.sin(np.radians(ai)) / nd))
    e2 = b2 - np.degrees(np.arcsin(np.minimum(1, nd * np.sin(np.radians(g1)))))
    print(f"      into (flat face): n = {slope(np.sin(np.radians(g1)), np.sin(np.radians(ai)))[0]:.4f} (through 0); the "
          f"angles' errors against n = {nd:.4f}: " + " ".join(f"{x:+.2f}" for x in e1) + f"; rms {np.sqrt(np.mean(e1 ** 2)):.2f}°")
    print(f"      out of (round face first): n = {slope(np.sin(np.radians(g1)), np.sin(np.radians(b2)))[0]:.4f}; errors "
          + " ".join(f"{x:+.2f}" for x in e2) + f"; rms {np.sqrt(np.mean(e2 ** 2)):.2f}°, mean {e2.mean():+.2f}°")
    a4, g4 = np.array([38.0, 51.2, 22.0]), np.array([26.0, 33.8, 14.4])
    e4 = g4 - np.degrees(np.arcsin(np.sin(np.radians(a4)) / nd))
    print("      Table 4.1 (the trapezoid's outline on paper and a protractor, Lab 2's kind of bench): n = "
          + " ".join(f"{x:.3f}" for x in np.sin(np.radians(a4)) / np.sin(np.radians(g4))) + "; errors of the angle of refraction "
          + " ".join(f"{x:+.2f}" for x in e4) + f"°; rms {np.sqrt(np.mean(e4 ** 2)):.2f}°  (uniform ±0.5° has rms {0.5 / math.sqrt(3):.2f}°)")
    print(f"      Experiment 5 (the trapezoid, the red just gone, half the drawn angle): 41.0°: n = {1 / math.sin(rad(41.0)):.4f} "
          f"({100 * (1 / math.sin(rad(41.0)) / nd - 1):+.1f} %); the limit for n = {nd:.4f} is {deg(math.asin(1 / nd)):.2f}°, an error of "
          f"{41.0 - deg(math.asin(1 / nd)):+.2f}°")

    print("(D) out of the block (through the round face): the light at the flat face near the critical angle, 635 nm")
    for nm, sc, m, RR, w in (("acrylic R 25 mm, slit 2 mm", scene("acrylic", 25.0), ACRYLIC, 25.0, 2.0),
                             ("acrylic R 45 mm, slit 2 mm", scene("acrylic", 45.0), ACRYLIC, 45.0, 2.0),
                             ("acrylic R 45 mm, laser 1 mm", scene("acrylic", 45.0), ACRYLIC, 45.0, 1.0),
                             ("crown R 50 mm, slit 2 mm", scene("crown", 50.0), CROWN, 50.0, 2.0)):
        n = m.n(LASER)
        thc = deg(math.asin(1 / n))
        spread = deg(w / 2 / RR * (1 - 1 / n))
        print(f"    {nm}: critical angle {thc:.3f}°; the round face turns the edges by ±(w/2)/R (1 - 1/n) = ±{spread:.3f}°")
        t0 = 1 - fresnel_mean(1.0, n, 0.0)[2]
        for d in (-10, -3, -1.5, -1.0, -0.6, -0.3, 0.0, 0.3, 0.6, 0.9):
            q = run(sc, thc + d, side="out", width=w, floor=1e-7)
            f, e = q["refr"], q["refl"]
            fs = "none" if f is None else (f"{100 * f['share']:6.2f} % from {f['dlo']:.2f}° to {f['dhi']:.2f}°")
            print(f"      alpha {thc + d:7.3f}° ({d:+.1f}°): refracted {fs}; reflected {100 * e['share']:6.2f} %")
        # where the refracted light falls below a share
        for thr in (0.03, 0.01, 0.003):
            lo, hi = thc - 2, thc + 3
            for _ in range(30):
                mid = 0.5 * (lo + hi)
                f = run(sc, mid, side="out", width=w, n=401, floor=1e-9)["refr"]
                lo, hi = (mid, hi) if (f is not None and f["share"] > thr) else (lo, mid)
            print(f"      the refracted light falls below {100 * thr:g} % at {lo:.3f}°: read as the critical angle n = "
                  f"{1 / math.sin(rad(lo)):.4f} (true {n:.4f}, {100 * (1 / math.sin(rad(lo)) / n - 1):+.2f} %)")
    laser_and_lamp()
    print("    a ray whose middle misses the centre by delta (acrylic R 25 mm, slit 2 mm): the angle on the scale at which")
    print("    the refracted light falls below 1 %")
    n = ACRYLIC.n(LASER)
    thc = deg(math.asin(1 / n))
    for dl in (-2.0, -1.0, 0.0, 1.0, 2.0):
        lo, hi = thc - 8, thc + 8
        for _ in range(30):
            mid = 0.5 * (lo + hi)
            f = run(scene("acrylic", 25.0), mid, side="out", offset=dl, n=201, floor=1e-9)["refr"]
            lo, hi = (mid, hi) if (f is not None and f["share"] > 0.01) else (lo, mid)
        print(f"      delta {dl:+.0f} mm: {lo:.3f}° -> n = {1 / math.sin(rad(lo)):.4f}")

    print("(E) the lamp's white slit light (2856 K, 1 mm slit) leaving crown R 50 mm near the critical angle: the shares of")
    print("    blue 450, green 550, red 650 nm that still leave, and the red's critical angle later than the blue's")
    for d in (-1.0, -0.5, -0.2, 0.0, 0.1, 0.2, 0.4):
        thd = deg(math.asin(1 / CROWN.n(550.0)))
        s = []
        for lam in (450.0, 550.0, 650.0):
            f = run(scene("crown", 50.0), thd + d, lam=lam, side="out", width=1.0, floor=1e-8)["refr"]
            s.append(0.0 if f is None else 100 * f["share"])
        print(f"      alpha = theta_c(550) {d:+.1f}°: blue {s[0]:5.1f} %, green {s[1]:5.1f} %, red {s[2]:5.1f} %")
    print("(E2) the same of Lab 3's point (acrylic R 45 mm, the lamp's 2 mm slit at the scale's edge, ±0.5°):")
    for d in (-1.0, -0.5, 0.0, 0.3, 0.6):
        thd = deg(math.asin(1 / ACRYLIC.n(550.0)))
        s = [100 * refracted(scene("acrylic", 45.0), thd + d, lam=lam, div=0.5, slit_at=125.0, n=61, m=41)[0] for lam in (450.0, 550.0, 650.0)]
        print(f"      alpha = theta_c(550) {d:+.1f}° = {thd + d:.2f}°: blue {s[0]:5.1f} %, green {s[1]:5.1f} %, red {s[2]:5.1f} %")
    print("(F) the refracted light's fan in the air at the scale 125 mm (crown R 50, 1 mm white slit), alpha = theta_c(550) - 1°:")
    for lam in (450.0, 550.0, 650.0):
        f = run(scene("crown", 50.0), deg(math.asin(1 / CROWN.n(550.0))) - 1.0, lam=lam, side="out", width=1.0)["refr"]
        print(f"      {lam:.0f} nm: {f['dlo']:.2f}° … {f['dhi']:.2f}° (middle {f['mid']:.2f}°)")
    print("(G) a laser polarised along the disc's normal (s) or in the disc's plane (p) instead of the mean: the reflected")
    print("    share on acrylic at 30, 45, 56, 60, 75°:")
    n = ACRYLIC.n(LASER)
    print("      " + "; ".join(f"{a}°: s {100 * fresnel_mean(1, n, rad(a))[0]:.2f}, p {100 * fresnel_mean(1, n, rad(a))[1]:.2f}, "
                               f"mean {100 * fresnel_mean(1, n, rad(a))[2]:.2f} %" for a in (30, 45, 56, 60, 75)))
    l, v = lamp(np.arange(440, 681, 30.0))
    print("    (the lamp's luminous weights at 440…680 nm: " + " ".join(f"{x:.3f}" for x in v) + ")")


if __name__ == "__main__":
    main()
