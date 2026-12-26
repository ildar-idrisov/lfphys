# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S35 design prototype of ``core.optics.light_guide``: a step-index guide of round section, straight or bent.

Straight part, closed form: the angle to the axis theta_z and the caustic's radius r_c are invariants, the chord between
two reflections is 2 sqrt(a^2 - r_c^2)/sin(theta_z), the incidence cos(phi) = sin(theta_z) sqrt(1 - (r_c/a)^2).
Bent part: a Monte-Carlo trace in the core and the cladding tori (the quartic of ``s35_shapes.torus_roots``), Fresnel's
R and T at every wall as probabilities. Three outer sides of the cladding: "jacket" (a black jacket: all the light that
enters the cladding is lost), "bare bend" (the bend in the air, jacketed after it: only what the core then guides is
kept), "bare" (in the air everywhere). One bend or a row of bends of either sense (Huang's S of two half-turns); every loss for
several launches, because the sources do not fix the launch. Lab 4's light meter: the end's projected area, both ends' Fresnel
loss and the fibre's loss with the acceptance. Compared with the maker's limit (Mitsubishi CK-40: at 25 mm, a quarter bend,
at most 0.5 dB) and with the measurements of Losada, Lopez & Mateo (Opt. Express 24, 15710 (2016)) and Huang et al.
(2024). Second methods: the engine's non-sequential trace of the same bent fibre with Fresnel's split
(``s35_guide_scene.bent_fibre``), closed forms for the straight part and for rays in the bend's plane."""
import argparse
import math
import time

import numpy as np

import s35_shapes as S
from lfphys.core.optics import rays as R
from s35_common import ACRYLIC, WATER
from s35_guide_scene import bent_fibre

A, B = 0.49, 0.50             # mm: CK-40's core and cladding radii
N1, NA = 1.49, 0.5            # the maker's core index and numerical aperture
N2 = math.sqrt(N1 ** 2 - NA ** 2)
C0 = 299.792458               # mm/ns
deg, rad = math.degrees, math.radians
OPL = 200.0                   # dB/km, the maker's upper limit at 650 nm


def launch(n, rng, *, ext_deg=None, na=None, a=A, sx=None, weight=None):
    """``n`` rays at a flat end inside the core (local: x, z across, y along the axis): the end filled evenly;
    ``ext_deg``: all at one angle outside, any azimuth; ``na``: every direction up to sin(theta) = na, the same
    radiance (Lambertian: density ~ sin theta cos theta); inside angles by Snell's law. Also weights of a Gaussian
    far field, exp(-2 (theta/weight)^2), if asked."""
    r = a * np.sqrt(rng.uniform(0, 1, n))
    f = rng.uniform(0, 2 * np.pi, n)
    s = np.full(n, math.sin(rad(ext_deg))) if ext_deg is not None else na * np.sqrt(rng.uniform(0, 1, n))
    g = rng.uniform(0, 2 * np.pi, n)
    si = s / N1
    P = np.stack([r * np.cos(f), np.zeros(n), r * np.sin(f)], 1)
    D = np.stack([si * np.cos(g), np.sqrt(1 - si * si), si * np.sin(g)], 1)
    w = np.ones(n) if weight is None else np.exp(-2 * (np.degrees(np.arcsin(s)) / weight) ** 2)
    return P, D, w


def fresnel_R(n1, n2, c1):
    s2 = (n1 / n2) ** 2 * (1 - c1 * c1)
    tir = s2 >= 1
    c2 = np.sqrt(np.maximum(1 - s2, 0))
    rs = (n1 * c1 - n2 * c2) / (n1 * c1 + n2 * c2)
    rp = (n2 * c1 - n1 * c2) / (n2 * c1 + n1 * c2)
    return np.where(tir, 1.0, 0.5 * (rs ** 2 + rp ** 2)), c2


def cos_wall(P, D, a=A):
    """cos of the incidence on the straight guide's wall, from the two invariants (local frame, y the axis)."""
    s = np.hypot(D[:, 0], D[:, 2])
    L = np.abs(P[:, 0] * D[:, 2] - P[:, 2] * D[:, 0])
    with np.errstate(divide="ignore", invalid="ignore"):
        rc = np.where(s > 0, L / s, 0.0)
    return s * np.sqrt(np.maximum(1 - (rc / a) ** 2, 0)), rc, s


def core_guided(P, D, a=A, n1=N1, n2=N2):
    return cos_wall(P, D, a)[0] <= math.sqrt(1 - (n2 / n1) ** 2)


def bend(P, D, radius, angle, rng, *, outer="air", a=A, b=B, n1=N1, n2=N2, n3=1.0, max_hits=4000, core0=None):
    """The rays (local frame of ``launch``) through a bend of ``radius`` (the axis's, mm) and ``angle`` (deg). ``outer``
    "jacket": the cladding's outer wall absorbs; "air": index n3 beyond it. Returns (alive, P, D in the local frame at
    the bend's end, in_core, path mm, hits)."""
    n = len(P)
    q = P + np.array([radius, 0.0, 0.0])
    d = D.copy()
    phi = np.zeros(n)
    end = rad(angle)
    core = np.ones(n, bool) if core0 is None else core0.copy()
    onw = np.zeros(n, np.int64)      # 0 none, 1 on the core's wall, 2 on the cladding's
    alive = np.ones(n, bool)
    done = np.zeros(n, bool)
    path, hits = np.zeros(n), np.zeros(n, np.int64)
    eps = 1e-9
    for _ in range(max_hits):
        k = np.flatnonzero(alive & ~done)
        if not len(k):
            break
        ti = S.torus_roots(q[k], d[k], radius, a, onw[k] == 1)
        ti = np.min(np.where(np.isfinite(ti) & (ti > eps), ti, np.inf), axis=1)
        to = np.full(len(k), np.inf)
        c = ~core[k]
        if c.any():
            x = S.torus_roots(q[k][c], d[k][c], radius, b, onw[k][c] == 2)
            to[c] = np.min(np.where(np.isfinite(x) & (x > eps), x, np.inf), axis=1)
        t = np.minimum(ti, to)
        bad = ~np.isfinite(t)
        if bad.any():
            alive[k[bad]] = False
            k, t, ti, to = k[~bad], t[~bad], ti[~bad], to[~bad]
        X = q[k] + t[:, None] * d[k]
        dphi = np.arctan2(q[k, 0] * X[:, 1] - q[k, 1] * X[:, 0], q[k, 0] * X[:, 0] + q[k, 1] * X[:, 1])
        fin = phi[k] + dphi >= end
        back = phi[k] + dphi < 0
        if fin.any():
            m = k[fin]
            u = np.array([-math.sin(end), math.cos(end), 0.0])
            te = -(q[m] @ u) / (d[m] @ u)
            q[m] = q[m] + te[:, None] * d[m]
            path[m] += te
            done[m] = True
        alive[k[back]] = False
        g = ~fin & ~back
        k, t, X = k[g], t[g], X[g]
        inner = ti[g] <= to[g]
        q[k], phi[k] = X, phi[k] + dphi[g]
        path[k] += t
        hits[k] += 1
        rho = np.hypot(X[:, 0], X[:, 1])
        N = np.stack([X[:, 0] * (1 - radius / rho), X[:, 1] * (1 - radius / rho), X[:, 2]], 1)
        N /= np.linalg.norm(N, axis=1)[:, None]
        cn = np.einsum("ij,ij->i", N, d[k])
        N = N * np.sign(cn)[:, None]
        cn = np.abs(cn)
        na_ = np.where(inner, np.where(core[k], n1, n2), n2)
        nb_ = np.where(inner, np.where(core[k], n2, n1), n3)
        Rr, c2 = fresnel_R(na_, nb_, cn)
        if outer == "jacket":
            Rr = np.where(inner, Rr, 0.0)
        ref = rng.uniform(0, 1, len(k)) < Rr
        d[k[ref]] -= 2 * cn[ref][:, None] * N[ref]
        tr = ~ref
        out = tr & ~inner
        alive[k[out]] = False
        m = tr & inner
        mu = (na_ / nb_)[m][:, None]
        d[k[m]] = mu * d[k[m]] + (c2[m][:, None] - mu * cn[m][:, None]) * N[m]
        core[k[m]] = ~core[k[m]]
        onw[k] = np.where(inner, 1, 2)
    alive &= done
    er = np.array([math.cos(end), math.sin(end), 0.0])
    ep = np.array([-math.sin(end), math.cos(end), 0.0])
    Q = np.stack([q @ er - radius, np.zeros(n), q[:, 2]], 1)
    V = np.stack([d @ er, d @ ep, d[:, 2]], 1)
    return alive, Q, V, core, path, hits


def bends(P, D, radius, turns, rng, model):
    """Bends of one radius one after another (``turns`` in degrees, the sign is the sense), the light in the cladding carried
    from one into the next. Returns (kept at the end by the model's rule, P, D, still alive in the core or the cladding)."""
    P, D = P.copy(), D.copy()
    live, core = np.ones(len(P), bool), np.ones(len(P), bool)
    for ang in turns:
        i = np.flatnonzero(live)
        m = np.array([math.copysign(1.0, ang), 1.0, 1.0])        # a bend of the other sense: the picture mirrored in x
        al, Q, V, c, _, _ = bend(P[i] * m, D[i] * m, radius, abs(ang), rng, outer="jacket" if model == "jacket" else "air", core0=core[i])
        P[i], D[i], core[i] = Q * m, V * m, c
        live[i[~al]] = False
    keep = live if model == "bare" else live & core & core_guided(P, D)
    return keep, P, D, core


def loss(P, D, w, radius, angle, rng, model):
    keep, _, V, _ = bends(P, D, radius, (angle,), rng, model)
    return float((w * keep).sum() / w.sum()), keep, V


LAUNCHES = (("the aperture filled evenly", lambda t: np.ones(len(t))),
            ("a Gaussian far field 30° wide at half height", lambda t: np.exp(-4 * math.log(2) * (t / 30.0) ** 2)),
            ("a Gaussian far field of half-width 18° at 1/e^2", lambda t: np.exp(-2 * (t / 18.0) ** 2)),
            ("nearly parallel, 5° at 1/e^2", lambda t: np.exp(-2 * (t / 5.0) ** 2)))


def losses(radius, turns, model, n, rng):
    """[(loss in dB, its standard error)] for the launches, all from one run of n rays (weights)."""
    P, D, _ = launch(n, rng, na=NA)
    keep = bends(P, D, radius, turns, rng, model)[0]
    t = np.degrees(np.arcsin(np.minimum(np.hypot(D[:, 0], D[:, 2]) * N1, 1)))
    out = []
    for _, f in LAUNCHES:
        w = f(t)
        y = float((w * keep).sum() / w.sum())
        e = float(np.sqrt(((w * (keep - y)) ** 2).sum()) / w.sum())
        out.append((abs(db(y)), 4.342945 * e / y if y > 0 else math.inf))
    return out


def kept(t):
    """The share of an evenly lit end's light, all at the external angle t (deg), that the straight core keeps."""
    x = NA / math.sin(rad(t)) if t > 0 else 2.0
    return 1.0 if x >= 1 else 1 - 2 / math.pi * (math.asin(math.sqrt(1 - x * x)) + math.sqrt(1 - x * x) * x)


def meter(t, L, spot=None):
    """Lab 4's light meter behind L m of the straight fibre, in the unit of the light falling on the end at 0°: a parallel
    beam wider than the fibre at the angle t to the end's normal (its projected area ~ cos t), or a spot of radius ``spot``
    mm in the end's middle (all of it enters); both ends' Fresnel loss (the angle to the axis is kept), the maker's loss
    along the longer path."""
    ti = math.asin(math.sin(rad(t)) / N1)
    T = 1 - float(fresnel_R(1.0, N1, np.array([math.cos(rad(t))]))[0][0])
    y = T * T * 10 ** (-OPL * L / 1000 / math.cos(ti) / 10)
    if spot is None:
        return y * kept(t) * math.cos(rad(t))
    # a ray of the spot is kept while sin t sqrt(1 - (r_c/a)^2) <= NA, r_c <= spot: the share of the spot by quadrature
    r = spot * np.sqrt((np.arange(200) + 0.5) / 200)[:, None]
    g = (np.arange(200) + 0.5) / 200 * math.pi
    return y * float((math.sin(rad(t)) * np.sqrt(1 - (r * np.sin(g) / A) ** 2) <= NA).mean())


def db(x):
    return -10 * math.log10(x) if x > 0 else math.inf


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rays", type=int, default=16000)
    n = ap.parse_args().rays
    rng = np.random.default_rng(35)
    print(f"(L) CK-40 (Mitsubishi, 3 Apr 2019): core {2 * A} mm, cladding {2 * B} mm, n1 {N1}, NA {NA} -> n2 = {N2:.4f}, "
          f"inside angle {deg(math.asin(NA / N1)):.2f}°, critical angle at the wall {deg(math.asin(N2 / N1)):.2f}°, "
          f"acceptance {deg(math.asin(NA)):.1f}° each side")
    ng = ACRYLIC.group_index(650.0)
    print("    per metre (650 nm), a meridional ray: the external angle, its reflections, its path, "
          "time, arrival after the axial ray")
    for t in (0, 5, 10, 20, 30):
        ti = math.asin(math.sin(rad(t)) / N1)
        print(f"      {t:2d}°: inside {deg(ti):5.2f}°, {1000 * math.tan(ti) / (2 * A):6.1f} reflections/m, path "
              f"{1000 / math.cos(ti):8.2f} mm, {ng / C0 * 1000 / math.cos(ti):.4f} ns, +{ng / C0 * 1000 * (1 / math.cos(ti) - 1):.4f} ns")
    print(f"      step-index formula n1/c (n1/n2 - 1) = {N1 / C0 * 1000 * (N1 / N2 - 1):.4f} ns/m with the maker's indices, "
          f"{ng / C0 * 1000 * (N1 / N2 - 1):.4f} with the group index {ng:.4f}")
    k0 = 2 * math.pi / 0.65e-3
    print(f"      ray optics holds: V = 2 pi a NA/lambda = {k0 * A * NA:.0f} (about V^2/2 = {(k0 * A * NA) ** 2 / 2:.1e} modes); light "
          f"tunnels through the {1000 * (B - A):.0f} um cladding only where sqrt(n1^2 sin^2 - n2^2) < 1/(k d) = {1 / (k0 * (B - A)):.4f}: "
          f"{100 * (1 / (k0 * (B - A)) / NA) ** 2:.2f} % of an evenly filled aperture")
    r0 = (N1 - 1) ** 2 / (N1 + 1) ** 2
    print("(L2) transmission: ends (Fresnel, normal incidence) and the maker's limit 200 dB/km:")
    for L in (0.25, 1, 2.5, 10, 30, 50, 100):
        x = 10 ** (-OPL * L / 1000 / 10)
        print(f"      {L:5g} m: fibre {100 * x:6.2f} %, with both ends {100 * x * (1 - r0) ** 2:6.2f} %")
    print("(L3) skew rays: the share of an evenly lit end's light that is totally reflected, at external angles beyond NA")
    for t in (28, 30, 31, 33, 36, 40, 50, 60, 80):
        P, D, _ = launch(200000, rng, ext_deg=t)
        got = core_guided(P, D).mean()
        x = NA / math.sin(rad(t))
        cf = 1.0 if x >= 1 else 1 - 2 / math.pi * (math.asin(math.sqrt(1 - x * x)) + math.sqrt(1 - x * x) * x)
        print(f"      {t:2d}°: invariants, 2e5 rays {100 * got:6.2f} %, closed form {100 * cf:6.2f} %")

    def half(f):
        lo, hi = 1.0, 60.0
        for _ in range(50):
            m = 0.5 * (lo + hi)
            lo, hi = (m, hi) if f(m) > 0.5 * f(0.0) else (lo, m)
        return lo

    def says(x):
        return f"half at {x:.2f}°, read as the acceptance NA = {math.sin(rad(x)):.3f} ({100 * (math.sin(rad(x)) / NA - 1):+.1f} %)"
    print("(L3b) Lab 4's light meter at the far end against the angle at the entrance:")
    print(f"      the share of the light inside the end that is kept (the reading divided by the light entering): {says(half(kept))}")
    for L in (1, 2, 10, 50):
        f = lambda t: meter(t, L)
        print(f"      {L:2d} m, the end lit evenly: {says(half(f))}; at 20° {f(20) / f(0):.3f}, at 30° {f(30) / f(0):.3f}, at 33.1° {f(33.13) / f(0):.3f} of the reading at 0°")
    for sp in (0.05, 0.10):
        f = lambda t: meter(t, 1, sp)
        k = lambda t: meter(t, 1, sp) / meter(t, 1, 1e-6) if meter(t, 1, 1e-6) else 0.0
        ts = np.arange(29.5, 32.0, 0.01)
        v = [f(t) / f(0) for t in ts]
        full = ts[max(i for i in range(len(ts)) if v[i] > 0.9)]
        none = ts[min([i for i in range(len(ts)) if v[i] < 0.5] or [len(ts) - 1])]
        print(f"      1 m, a spot of radius {sp:.2f} mm in the middle: {f(20) / f(0):.3f} at 20°, {f(30) / f(0):.3f} at 30°, {f(30.1) / f(0):.3f} at 30.1°, "
              f"{f(30.3) / f(0):.3f} at 30.3°, {f(31) / f(0):.3f} at 31° of the reading at 0°; above 0.9 up to {full:.2f}°, below a half from {none:.2f}°")
    print("(L4) the cut-back: the loss per km from the powers at two lengths, each coupling repeated within ±5 % (assumed):")
    for L1, L2 in ((1, 2), (1, 10), (1, 50)):
        print(f"      {L1} m and {L2} m: ±{4.342945 * 0.05 * math.sqrt(2) / (L2 - L1) * 1000:.0f} dB/km (the maker's limit is 200)")
    print("(M) rays in the bend's plane: r cos(beta) is conserved, so the core keeps all of them (start at any r0 in +-a) when")
    print("    (R - a) cos(theta) >= (R + a) n2/n1:")
    for t in (0.0, 5.0, 10.0, 20.0):
        ti = math.asin(math.sin(rad(t)) / N1)
        # worst ray: starts at the inner wall r0 = -a: J = (R - a) cos(ti) >= (R + a) n2/n1
        s = N2 / N1
        c = math.cos(ti)
        Rm = A * (c + s) / (c - s)
        Rb = B * (c * N1 + 1) / (c * N1 - 1)
        print(f"      external angle {t:4.0f}°: every ray of the plane stays in the core above R = {Rm:6.2f} mm; in a bare "
              f"fibre (cladding-air) above R = {Rb:5.2f} mm")

    print("(N0) the strain of the fibre's outer side, b/R: " + ", ".join(f"R {x:g} mm {100 * B / x:.1f} %" for x in (3, 6, 7.5, 13, 15, 25, 35))
          + " (the maker's minimum bend radius is 25 mm)")
    print(f"(N) bends, {n} rays, Monte Carlo, loss in dB ± its standard error, by the launch:")
    print("    " + " | ".join(x for x, _ in LAUNCHES))
    for turns, radii in (((90.0,), (3.0, 6.0, 13.0, 25.0, 35.0)), ((360.0,), (3.0, 6.0, 13.0, 25.0, 35.0)), ((180.0,), (7.5, 15.0, 25.0, 35.0)),
                         ((180.0, -180.0), (7.5, 15.0, 25.0, 35.0))):
        for RR in radii:
            t0 = time.process_time()
            nm = " then ".join(f"{x:+.0f}°" for x in turns)
            for model in ("jacket", "bare bend", "bare"):
                q = losses(RR, turns, model, n if model != "bare" else n // 4, rng)
                print(f"      {nm:18s} R {RR:4.1f} mm  {model:9s}: " + " | ".join(f"{x:5.2f} ± {e:.2f}" for x, e in q), flush=True)
            print(f"                                   [{time.process_time() - t0:.0f} s CPU]", flush=True)
    print("    measured, read off the plots: Losada 2016 Fig. 7 (360°, 660 nm LED): 3 mm 1.95, 6 mm 1.08, 13 mm 0.28, 25 mm")
    print("    0.06, 35 mm 0.03 dB; Huang 2024 Fig. 8 (an S of half-turns, 520 nm laser): 7.5 mm 4.0, 15 mm 1.0, 25 mm 0.35,")
    print("    35 mm 0.3 dB; Mitsubishi CK-40: 25 mm, a quarter bend: at most 0.5 dB")
    print("(N1) the loss against the turn's angle, the aperture filled evenly, dB at 30 / 90 / 180 / 360°:")
    for model in ("jacket", "bare bend"):
        for RR in (3.0, 6.0, 13.0, 25.0):
            print(f"      {model:9s} R {RR:4.1f} mm: " + " / ".join(f"{losses(RR, (x,), model, 8000, rng)[0][0]:.2f}" for x in (30.0, 90.0, 180.0, 360.0)), flush=True)

    print("(N2) the loss against the far field's angle (the ratio of the far fields without and with the bend, the NA evenly")
    print("     filled), 360°, dB at 2.5°, 7.5° … 27.5°; the measured cut-off angles (Losada Fig. 3): 3 mm 9°, 6 mm 11°, 13 mm")
    print("     16°, 25 mm 22°, 35 mm 24°")
    for model in ("jacket", "bare bend"):
        for RR in (3.0, 6.0, 13.0, 25.0, 35.0):
            P, D, w = launch(24000, rng, na=NA)
            _, keep, V = loss(P, D, w, RR, 360.0, rng, model)
            e0 = np.degrees(np.arcsin(np.minimum(np.hypot(D[:, 0], D[:, 2]) * N1, 1)))
            e1 = np.degrees(np.arcsin(np.minimum(np.hypot(V[:, 0], V[:, 2]) * N1, 1)))
            h0 = np.histogram(e0, np.arange(0, 31, 5))[0]
            h1 = np.histogram(e1[keep], np.arange(0, 31, 5))[0]
            print(f"      {model:9s} R {RR:4.1f} mm: " + " ".join(f"{db(x / y):6.2f}" if x else "   inf" for x, y in zip(h1, h0)))

    print("(O) the second method: the engine's trace with Fresnel's split of the same fibre (lead 2 mm, bend, tail 2 mm; the")
    print("    share of the light in the core at the end of the bend and then guided), 400 rays, against the Monte Carlo")
    core, clad = R.Constant(N1, name="core"), R.Constant(N2, name="cladding")
    for RR, ang in ((6.0, 90.0), (3.0, 90.0)):
        sc = bent_fibre(A, B, RR, ang, 2.0, core, clad)
        P, D, _ = launch(400, rng, na=NA)
        t0 = time.process_time()
        r = R.trace_scene(sc, 650.0, P + np.array([RR, -1.999, 0]), D, medium=core, floor=1e-3, max_events=3000)
        # the light that reaches the exit face's core part and is guided there by the invariants
        ix = [i for i, s in enumerate(sc.surfaces) if s.name == "out:core"][0]
        hit = np.flatnonzero(r.surface == ix)
        ph = rad(ang)
        er, ep = np.array([math.cos(ph), math.sin(ph), 0]), np.array([-math.sin(ph), math.cos(ph), 0])
        X = r.P1[hit] - RR * er
        Q = np.stack([X @ er, 0 * hit, r.P1[hit][:, 2]], 1)
        V = np.stack([r.D[hit] @ er, r.D[hit] @ ep, r.D[hit][:, 2]], 1)
        ok = core_guided(Q, V) & (V[:, 1] > 0)
        y1 = float(r.power1[hit][ok].sum() / r.ledger["launched"])
        t1 = time.process_time() - t0
        P, D, w = launch(4000, rng, na=NA)
        y2 = loss(P, D, w, RR, ang, rng, "bare bend")[0]
        # the same 400 rays in the Monte Carlo, 10 times
        print(f"      R {RR:.0f} mm, {ang:.0f}°: engine {100 * y1:.1f} % (statistics of 400 rays ±{100 * math.sqrt(y1 * (1 - y1) / 400):.1f}, "
              f"ledger balance {r.ledger['balance']:.1e}, truncated {r.ledger['truncated']:.1e}, {len(r.surface)} segments, "
              f"{t1:.1f} s CPU) against the Monte Carlo {100 * y2:.1f} ± {100 * math.sqrt(y2 * (1 - y2) / 4000):.1f} %")
    P, D, w = launch(3000, rng, na=NA)
    al, Q, V, cr, path, hits = bend(P, D, 1e4, 0.05, rng, outer="jacket")
    c0, c1 = cos_wall(P, D)[0], cos_wall(Q, V)[0]
    print(f"      a bend of R = 10 m over {1e4 * rad(0.05):.2f} mm changes the wall's incidence by at most "
          f"{np.max(np.abs(c1 - c0)):.1e} (cos), loses {100 * (1 - al.mean()):.2f} %")

    print("(Q) the jacketed tail after a bare bend (sections with an outside of their own): the share of the launched light that is in the core,")
    print("    not guided, at the end of one turn, and what is left of it after a straight jacketed part (R to the power of its reflections):")
    for RR in (6.0, 13.0):
        P, D, w = launch(8000, rng, na=NA)
        al, Q, V, cr, _, _ = bend(P, D, RR, 360.0, rng, outer="air")
        c, rc, sn = cos_wall(Q, V)
        u = al & cr & ~core_guided(Q, V)
        per_mm = (sn[u] / np.sqrt(1 - sn[u] ** 2)) / (2 * np.sqrt(A * A - rc[u] ** 2))
        RF = fresnel_R(N1, N2, c[u])[0]
        print(f"      R {RR:g} mm: in the core and guided {100 * (al & cr & core_guided(Q, V)).mean():.1f} %, in the core and not guided {100 * u.mean():.2f} %, "
              f"in the cladding {100 * (al & ~cr).mean():.2f} %; of the second after 10 / 100 / 1000 mm "
              + " / ".join(f"{100 * (RF ** (L * per_mm)).sum() / len(P):.3f}" for L in (10.0, 100.0, 1000.0)) + " % of the launched")
    print("(P) a bare rod of acrylic in the air: sqrt(n^2 - 1) = "
          f"{math.sqrt(ACRYLIC.n(635) ** 2 - 1):.3f} > 1 (every ray entering the end is kept); in water "
          f"{math.sqrt(ACRYLIC.n(635) ** 2 - WATER.n(635) ** 2):.3f} ({deg(math.asin(math.sqrt(ACRYLIC.n(635) ** 2 - WATER.n(635) ** 2))):.1f}° "
          "in the air); a water jet in the air: sqrt(n^2 - 1) = " f"{math.sqrt(WATER.n(635) ** 2 - 1):.3f} "
          f"({deg(math.asin(math.sqrt(WATER.n(635) ** 2 - 1))):.1f}° in the air)")
    nw = WATER.n(635)
    print(f"      a smooth jet: a ray along the axis stays above R/a = (n+1)/(n-1) = {(nw + 1) / (nw - 1):.1f}: a jet 5 mm thick "
          f"above R = {2.5 * (nw + 1) / (nw - 1):.0f} mm; a horizontal jet under a head h has R = 2 h at the hole")


if __name__ == "__main__":
    main()
