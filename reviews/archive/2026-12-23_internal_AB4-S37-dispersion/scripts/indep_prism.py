# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Independent check of S37's prism bench (review 2026-12-23, AB4-S37): a 2D ray tracer of my own in the table's
plane (numpy only, no lfphys import): Sellmeier indices evaluated here from the makers' printed coefficients (SCHOTT
catalogue; Malitson 1965), vector Snell and Fresnel per face, the prism as a triangle turned about its centroid (the
base absorbing), a thick biconvex N-BK7 lens and an iris, the screen normal to the d ray 1000 mm from its exit point.

It prints: the table at the d line's minimum (README §1 «Prism»), the h-r and F-C spreads, the green line's lit
range of table angles, Lab work part 1's lit ranges and ways 1-3, the quadratic fit's vertex over the lit range, the
two-prism spread, the slit's focus, the horizontal magnification and the Watch's group delay (chief ray and earliest
ray), and N-SF66's indices at the h and g lines.

Usage: python3 indep_prism.py [--out FILE]
"""

from __future__ import annotations

import argparse
import math
import sys

import numpy as np

# --- data: the makers' coefficients (SCHOTT catalogue Sellmeier B1..B3, C1..C3 in um^2; Malitson A_i, lambda_i in um)
SELL = {
    "fused silica": ("malitson", (0.6961663, 0.4079426, 0.8974794), (0.0684043, 0.1162414, 9.896161)),
    "N-BK7": ("schott", (1.03961212, 0.231792344, 1.01046945), (0.00600069867, 0.0200179144, 103.560653)),
    "N-F2": ("schott", (1.39757037, 0.159201403, 1.2686543), (0.00995906143, 0.0546931752, 119.248346)),
    "N-SF11": ("schott", (1.73759695, 0.313747346, 1.89878101), (0.013188707, 0.0623068142, 155.23629)),
    "N-SF66": ("schott", (2.0245976, 0.470187196, 2.59970433), (0.0147053225, 0.0692998276, 161.817601)),
}
LAM = {"h": 404.6563, "g": 435.8328, "F": 486.1327, "e": 546.0735, "y1": 576.9598, "y2": 579.0663,
       "d": 587.5618, "C": 656.2725, "r": 706.5188, "D2": 588.995, "D1": 589.592}
A = 60.0
FACE = 50.0
L_SCREEN = 1000.0
SCREEN_HALF = 300.0
LENS_R, LENS_T, Z_LENS, LENS_SEMI = 517.0, 4.0, -60.0, 20.0
IRIS_R = 6.0
Z_IRIS = Z_LENS - LENS_T / 2 - 2.0


def n_of(glass, lam_nm):
    form, a, c = SELL[glass]
    l2 = (np.asarray(lam_nm, float) * 1e-3) ** 2
    if form == "schott":
        s = sum(ai * l2 / (l2 - ci) for ai, ci in zip(a, c))
    else:
        s = sum(ai * l2 / (l2 - ci * ci) for ai, ci in zip(a, c))
    return np.sqrt(1.0 + s)


def ng_of(glass, lam_nm, h=0.01):
    dn = (n_of(glass, lam_nm + h) - n_of(glass, lam_nm - h)) / (2 * h)
    return n_of(glass, lam_nm) - lam_nm * dn


def rot(t):
    c, s = math.cos(t), math.sin(t)
    return np.array([[c, -s], [s, c]])


def dev_closed(n, i_deg):
    """δ(i) of a 60° prism, None under total reflection at the second face."""
    i = math.radians(i_deg)
    r1 = math.asin(math.sin(i) / n)
    r2 = math.radians(A) - r1
    s = n * math.sin(r2)
    if abs(s) >= 1:
        return None
    return math.degrees(i + math.asin(s)) - A


def imin(n):
    return math.degrees(math.asin(n * math.sin(math.radians(A / 2))))


# --- the prism in its own frame: base on the x axis, apex up ------------------------------------------------------------
W = 2 * FACE * math.sin(math.radians(A / 2))
H = FACE * math.cos(math.radians(A / 2))
VERT = np.array([[-W / 2, 0.0], [0.0, H], [W / 2, 0.0]])
CP = VERT.mean(axis=0)
M1 = 0.5 * (VERT[0] + VERT[1])


class Prism:
    """A triangle in the lab frame (x along the beam, y up): edges face1 (Bl-Ap), face2 (Ap-Br), base (Br-Bl)."""

    def __init__(self, c_lab, theta, n):
        R = rot(theta)
        self.v = np.array([c_lab + R @ (p - CP) for p in VERT])
        self.n = n
        self.edges = [(self.v[0], self.v[1], "face"), (self.v[1], self.v[2], "face"), (self.v[2], self.v[0], "base")]


def seg_hit(P, d, a, b):
    e = b - a
    M = np.array([[d[0], -e[0]], [d[1], -e[1]]])
    det = np.linalg.det(M)
    if abs(det) < 1e-14:
        return None
    t, s = np.linalg.solve(M, a - P)
    if t > 1e-9 and -1e-12 <= s <= 1 + 1e-12:
        return t, e
    return None


def snell(d, nrm, n1, n2):
    """nrm: unit normal; returns (new d, Rs, Rp, tir)."""
    if np.dot(d, nrm) > 0:
        nrm = -nrm
    ci = -float(np.dot(d, nrm))
    eta = n1 / n2
    k = 1 - eta * eta * (1 - ci * ci)
    if k < 0:
        return d + 2 * ci * nrm, 1.0, 1.0, True
    ct = math.sqrt(k)
    rs = (n1 * ci - n2 * ct) / (n1 * ci + n2 * ct)
    rp = (n2 * ci - n1 * ct) / (n2 * ci + n1 * ct)
    return eta * d + (eta * ci - ct) * nrm, rs * rs, rp * rp, False


def through_prisms(P, d, prisms, lam, glass, gp=0.0, Ts=1.0, Tp=1.0):
    """Forward path through the prisms (non-sequential among their edges). Returns P, d, fate, gp, Ts, Tp, polyline."""
    n = float(n_of(glass, lam))
    ng = float(ng_of(glass, lam))
    poly = [P.copy()]
    inside = None
    for _ in range(40):
        best = None
        for k, pr in enumerate(prisms):
            for j, (a, b, kind) in enumerate(pr.edges):
                h = seg_hit(P, d, a, b)
                if h and (best is None or h[0] < best[0]):
                    best = (h[0], h[1], k, kind)
        if best is None:
            return P, d, ("trapped" if inside is not None else "free"), gp, Ts, Tp, poly
        t, e, k, kind = best
        P = P + t * d
        poly.append(P.copy())
        gp += t * (ng if inside is not None else 1.0)
        if kind == "base":
            return P, d, "trapped", gp, Ts, Tp, poly
        nrm = np.array([-e[1], e[0]]) / np.linalg.norm(e)
        n1, n2 = (n, 1.0) if inside is not None else (1.0, n)
        d, Rs, Rp, tir = snell(d, nrm, n1, n2)
        if not tir:
            Ts *= 1 - Rs
            Tp *= 1 - Rp
            inside = None if inside is not None else k
    return P, d, "trapped", gp, Ts, Tp, poly


def sphere_hit(P, d, vertex, R):
    """The ray's hit on the sphere of vertex x = vertex and radius R (centre vertex + R): the root nearer the vertex."""
    c = np.array([vertex + R, 0.0])
    oc = P - c
    b = float(np.dot(oc, d))
    q = float(np.dot(oc, oc)) - R * R
    disc = b * b - q
    if disc < 0:
        return None
    s = math.sqrt(disc)
    cand = [t for t in (-b - s, -b + s) if t > 1e-9]
    t = min(cand, key=lambda t: abs((P + t * d)[0] - vertex))
    X = P + t * d
    return t, (X - c) / abs(R)


def through_lens(P, d, lam):
    nl = float(n_of("N-BK7", lam))
    ngl = float(ng_of("N-BK7", lam))
    gp = 0.0
    zf, zb = Z_LENS - LENS_T / 2, Z_LENS + LENS_T / 2
    # front surface: vertex zf, radius +R (centre zf + R)
    t, nrm = sphere_hit(P, d, zf, LENS_R)
    P = P + t * d
    gp += t
    d, Rs1, Rp1, _ = snell(d, nrm, 1.0, nl)
    t, nrm = sphere_hit(P, d, zb, -LENS_R)
    P = P + t * d
    gp += t * ngl
    d, Rs2, Rp2, _ = snell(d, nrm, nl, 1.0)
    return P, d, gp, (1 - Rs1) * (1 - Rs2), (1 - Rp1) * (1 - Rp2)


class Bench:
    def __init__(self, glass, inc=None, layout="one", gap2=100.0):
        self.glass = glass
        nd = float(n_of(glass, LAM["d"]))
        self.nd, self.i_min = nd, imin(nd)
        th0 = math.radians(30.0 - self.i_min)
        self.c1 = -rot(th0) @ (M1 - CP)
        inc = self.i_min if inc is None else inc
        self.inc = inc
        th = math.radians(30.0 - inc)
        # the prism turns about its centroid (fixed in the room)
        self.prisms = [Prism(self.c1, th, nd)]
        ref = [Prism(self.c1, th0, nd)]
        if layout == "two":
            P1, D1, fate, *_ = through_prisms(np.array([-55.0, 0.0]), np.array([1.0, 0.0]), ref, LAM["d"], glass)
            target = P1 + gap2 * D1
            c2 = target - rot(th0 + math.pi) @ (M1 - CP)
            ref.append(Prism(c2, th0 + math.pi, nd))
            c2t = self.c1 + rot(th - th0) @ (c2 - self.c1)
            self.prisms.append(Prism(c2t, th + math.pi, nd))
        Pd, Dd, fate, *_ = through_prisms(np.array([-55.0, 0.0]), np.array([1.0, 0.0]), ref, LAM["d"], glass)
        assert fate == "free", fate
        self.P_exit, self.D_exit = Pd, Dd
        self.S = Pd + L_SCREEN * Dd
        eu = np.array([-Dd[1], Dd[0]])
        # u grows with the deviation (toward the base, -y for one prism)
        self.eu = eu if np.dot(eu, [0.0, -1.0]) > 0 else -eu
        if layout == "two":
            self.eu = np.array([0.0, -1.0]) if abs(Dd[1]) < 1e-9 else self.eu

    def screen(self, P, d):
        den = float(np.dot(d, self.D_exit))
        if den <= 0:
            return None, None
        t = float(np.dot(self.S - P, self.D_exit)) / den
        if t <= 0:
            return None, None
        X = P + t * d
        u = float(np.dot(X - self.S, self.eu))
        return (u if abs(u) <= SCREEN_HALF else None), t

    def chief(self, lam):
        P, d, fate, gp, Ts, Tp, poly = through_prisms(np.array([-55.0, 0.0]), np.array([1.0, 0.0]), self.prisms, lam,
                                                      self.glass)
        if fate != "free":
            return {"fate": "trapped"}
        u, t = self.screen(P, d)
        if u is None:
            return {"fate": "missed"}
        dev = math.degrees(abs(math.atan2(d[1], d[0])))
        return {"fate": "screen", "u": u, "dev": dev, "T": 0.5 * (Ts + Tp)}

    def full_ray(self, lam, z_slit, y_slit, y_iris):
        """A ray in the table's plane from the slit's point to the iris's point, through lens, prisms, to the screen:
        u on the screen, group path from the slit (mm), unpolarised transmittance."""
        P = np.array([z_slit, y_slit])
        d = np.array([Z_IRIS - z_slit, y_iris - y_slit])
        d /= np.linalg.norm(d)
        gp = float(np.linalg.norm(np.array([Z_IRIS, y_iris]) - P))
        P = np.array([Z_IRIS, y_iris])
        P, d, g2, Ts, Tp = through_lens(P, d, lam)
        gp += g2
        P, d, fate, gp, Ts, Tp, poly = through_prisms(P, d, self.prisms, lam, self.glass, gp, Ts, Tp)
        if fate != "free":
            return None
        u, t = self.screen(P, d)
        if u is None:
            return None
        return u, gp + t, 0.5 * (Ts + Tp)

    def focus(self):
        def miss(zs):
            a = self.full_ray(LAM["d"], zs, 0.0, 0.5)
            b = self.full_ray(LAM["d"], zs, 0.0, -0.5)
            return a[0] - b[0]
        z0, z1 = Z_IRIS - 900.0, Z_IRIS - 1100.0
        f0, f1 = miss(z0), miss(z1)
        for _ in range(60):
            if f1 == f0:
                break
            z2 = z1 - f1 * (z1 - z0) / (f1 - f0)
            z0, f0, z1 = z1, f1, z2
            f1 = miss(z1)
            if abs(z1 - z0) < 1e-9:
                break
        return z1


def table_minimum(out):
    out.append("== README §1 «Prism»: at the d line's minimum (chief rays; the screen 1000 mm from the d exit point)")
    out.append("glass        n_d      i_min    δ(d)     δ405     δ546     δ656    spread405-656  T_chief(prism+lens)  "
               "h-r     F-C     |δd - closed|")
    for g in SELL:
        b = Bench(g)
        c = {k: b.chief(LAM[k]) for k in ("h", "e", "d", "C", "r", "F")}
        dclosed = dev_closed(b.nd, b.i_min)
        nl = float(n_of("N-BK7", LAM["d"]))
        Tl = (1 - ((nl - 1) / (nl + 1)) ** 2) ** 2

        def f(k, key="dev", fmt="{:.3f}"):
            return fmt.format(c[k][key]) if c[k]["fate"] == "screen" else "—"
        spread = (f"{abs(c['h']['u'] - c['C']['u']):.2f}" if c["h"]["fate"] == "screen" else "—")
        hr = (f"{c['h']['dev'] - c['r']['dev']:.3f}" if c["h"]["fate"] == "screen" else "h trapped")
        out.append(f"{g:12s} {b.nd:.5f}  {b.i_min:6.2f}  {c['d']['dev']:.3f}  {f('h'):>7s}  {f('e'):>7s}  {f('C'):>7s}  "
                   f"{spread:>10s} mm   {100 * c['d']['T'] * Tl:6.2f} %  {hr:>9s}  {c['F']['dev'] - c['C']['dev']:.3f}  "
                   f"{abs(c['d']['dev'] - dclosed):.1e}")
    for k in ("h", "g"):
        out.append(f"N-SF66 n at {LAM[k]} nm: {float(n_of('N-SF66', LAM[k])):.5f} (>= 2: no transmission at any "
                   f"incidence of a 60° prism)")


def sf66_blue(out):
    out.append("\n== N-SF66's g line (435.8 nm) at large table angles (chief ray, forward path)")
    for x in (75.0, 79.0, 80.0, 82.0, 85.0):
        b = Bench("N-SF66", x)
        P, d, fate, gp, Ts, Tp, poly = through_prisms(np.array([-55.0, 0.0]), np.array([1.0, 0.0]), b.prisms, LAM["g"],
                                                      "N-SF66")
        dev = math.degrees(abs(math.atan2(d[1], d[0])))
        c = b.chief(LAM["g"])
        out.append(f"incidence {x:g}°: {'leaves the prism' if fate == 'free' else fate}, turned {dev:.2f}°, "
                   f"transmitted {100 * 0.5 * (Ts + Tp):.0f} % (Fresnel), on the screen: {c['fate']}")


def lit_ranges(out):
    out.append("\n== the table's angles 25-85° by 1° (+ the d minimum): the green chief ray on the screen; Lab part 1 "
               "'lit' run (all of 405/436/546/577 that ever reach)")
    for g in SELL:
        b0 = Bench(g)
        pos = sorted(set(float(x) for x in range(25, 86)) | {round(b0.i_min, 4)})
        green = [x for x in pos if Bench(g, x).chief(LAM["e"])["fate"] == "screen"]
        keys = ("h", "g", "e", "y1")
        fates = [{k: Bench(g, x).chief(LAM[k])["fate"] == "screen" for k in keys} for x in pos]
        some = [k for k in keys if any(f[k] for f in fates)]
        ok = [all(f[k] for k in some) for f in fates]
        best, cur = (0, 0), None
        for i, o in enumerate(ok + [False]):
            if o and cur is None:
                cur = i
            elif not o and cur is not None:
                if i - cur > best[1] - best[0]:
                    best = (cur, i)
                cur = None
        run = pos[best[0]:best[1]]
        out.append(f"{g:12s} green on screen {min(green):.0f}-{max(green):.0f}°; lab run {run[0]:.0f}-{run[-1]:.0f}° "
                   f"({len(run)} positions); lines that ever reach: {some}")
        # the first angle of the table at which every glass's light leaves (TIR edge for the d line)
        first = next(x for x in pos if Bench(g, x).chief(LAM["d"])["fate"] != "trapped")
        out.append(f"{'':12s} d line first leaves the prism at {first:.0f}°")


def ways(out):
    out.append("\n== Lab part 1 ways (Hg lines; chief-ray deviations on the 25-85° grid + the d minimum; exact data)")
    for g in SELL:
        b0 = Bench(g)
        pos = sorted(set(float(x) for x in range(25, 86)) | {round(b0.i_min, 4)})
        devs = {k: {x: Bench(g, x).chief(LAM[k]) for x in pos} for k in ("h", "g", "e", "y1")}
        line = []
        for k in ("h", "g", "e", "y1"):
            dv = [(c["dev"], x) for x, c in devs[k].items() if c["fate"] == "screen"]
            if not dv:
                line.append(f"{k}: never")
                continue
            dm, xm = min(dv)
            nf = math.sin(math.radians((60 + dm) / 2)) / 0.5
            line.append(f"{k}: min at {xm:g}° n err {nf - float(n_of(g, LAM[k])):+.1e}")
        out.append(f"{g:12s} way1  " + "; ".join(line))
        # way 2: every line at the green's grid minimum
        dv = [(c["dev"], x) for x, c in devs["e"].items() if c["fate"] == "screen"]
        dm, xg = min(dv)
        ch = devs["h"][xg]
        if ch["fate"] == "screen":
            nf = math.sin(math.radians((60 + ch["dev"]) / 2)) / 0.5
            vmin = min((c["dev"], x) for x, c in devs["h"].items() if c["fate"] == "screen")
            out.append(f"{'':12s} way2  violet read at green's min ({xg:g}°): n err {nf - float(n_of(g, LAM['h'])):+.2e}; "
                       f"violet's own grid min at {vmin[1]:g}° (exact {imin(float(n_of(g, LAM['h']))):.2f}°)")
        x10 = min(pos, key=lambda x: abs(x - (xg + 10)))
        c10 = devs["e"][x10]
        if c10["fate"] == "screen":
            nf = math.sin(math.radians((60 + c10["dev"]) / 2)) / 0.5
            out.append(f"{'':12s} way3  at {x10:g}° (green min + 10°): δ larger by {c10['dev'] - dm:.2f}°, n err "
                       f"{nf - float(n_of(g, LAM['e'])):+.4f}")
        # the quadratic fit over the lit points of δ546(i) (what a student fits in the plot)
        xs = np.array([x for x, c in devs["e"].items() if c["fate"] == "screen"])
        ys = np.array([devs["e"][x]["dev"] for x in xs])
        p = np.polyfit(xs, ys, 2)
        vx = -p[1] / (2 * p[0])
        p5 = np.polyfit(xs[np.abs(xs - xg) <= 5], ys[np.abs(xs - xg) <= 5], 2)
        vx5 = -p5[1] / (2 * p5[0])
        ex = imin(float(n_of(g, LAM["e"])))
        out.append(f"{'':12s} parabola over all {len(xs)} lit points {xs.min():g}-{xs.max():g}°: vertex {vx:.2f}° "
                   f"(δ there by fit {np.polyval(p, vx):.3f}° vs true min {dev_closed(float(n_of(g, LAM['e'])), ex):.3f}°) "
                   f"against the exact minimum {ex:.2f}°; over ±5° around the grid min: vertex {vx5:.2f}°")


def goniometer(out):
    out.append("\n== the goniometer's 0.05° in n: dn/dδ = cos((A+δ)/2) / (2 sin(A/2))")
    for g in SELL:
        b = Bench(g)
        dm = dev_closed(b.nd, b.i_min)
        k = math.cos(math.radians((60 + dm) / 2)) / (2 * 0.5) * math.radians(0.05)
        out.append(f"{g:12s} 0.05° -> {k:.1e} in n (±0.025°: {k / 2:.1e})")


def two_prisms(out):
    out.append("\n== two prisms (N-F2, the second inverted, faces parallel; GAP2 placement as the bench's code)")
    b = Bench("N-F2", layout="two")
    c = {k: b.chief(LAM[k]) for k in ("h", "C", "d")}
    out.append(f"spread 404.7-656.3 on the screen: {abs(c['h']['u'] - c['C']['u']):.2f} mm; exit directions dev "
               f"{c['h']['dev']:.2e}/{c['C']['dev']:.2e}°")
    # the real air gap along the d ray between prism 1's exit and prism 2's entrance
    P, d, fate, gp, Ts, Tp, poly = through_prisms(np.array([-55.0, 0.0]), np.array([1.0, 0.0]), b.prisms, LAM["d"],
                                                  "N-F2")
    out.append(f"d ray's vertices: " + ", ".join(f"({p[0]:.1f},{p[1]:.1f})" for p in poly))
    out.append(f"air gap along the d ray between the prisms: {np.linalg.norm(poly[3] - poly[2]):.1f} mm")


def bench_full(out):
    out.append("\n== the full bench in the table's plane (lens, iris, prism): focus, horizontal magnification, group delay")
    for g in ("N-BK7", "N-F2", "N-SF11", "N-SF66"):
        b = Bench(g)
        zs = b.focus()
        dy = 0.01
        u0 = b.full_ray(LAM["d"], zs, 0.0, 0.0)[0]
        u1 = b.full_ray(LAM["d"], zs, dy, 0.0)[0]
        m_h = abs(u1 - u0) / dy
        out.append(f"{g:8s} slit at z = {zs:.2f} ({Z_LENS - zs:.2f} mm before the lens's middle); horizontal "
                   f"magnification {m_h:.4f}")
        b.zs, b.m_h = zs, m_h
        if g == "N-F2":
            res = {}
            for k in ("h", "C"):
                ys = np.linspace(-IRIS_R + 1e-6, IRIS_R - 1e-6, 2001)
                rr = [b.full_ray(LAM[k], zs, 0.0, y) for y in ys]
                ok = [(y, r) for y, r in zip(ys, rr) if r is not None]
                gch = b.full_ray(LAM[k], zs, 0.0, 0.0)
                gmin = min(r[1] for _, r in ok)
                ymin = min(ok, key=lambda t: t[1][1])[0]
                res[k] = (gch[1], gmin, ymin, np.mean([r[0] for _, r in ok]))
                out.append(f"   {k} ({LAM[k]} nm): n_g {float(ng_of('N-F2', LAM[k])):.5f}; group path chief {gch[1]:.4f} mm, "
                           f"earliest over the iris {gmin:.4f} mm (iris y {ymin:+.2f}); u chief {gch[0]:.3f}")
            c = 299792458e3
            out.append(f"   violet later than red: chief {(res['h'][0] - res['C'][0]) / c * 1e12:.2f} ps; earliest "
                       f"{(res['h'][1] - res['C'][1]) / c * 1e12:.2f} ps")
    return


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", help="write the report here as well")
    a = ap.parse_args(argv)
    out = []
    table_minimum(out)
    sf66_blue(out)
    lit_ranges(out)
    ways(out)
    goniometer(out)
    two_prisms(out)
    bench_full(out)
    text = "\n".join(out)
    print(text)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text + "\n")


if __name__ == "__main__":
    sys.exit(main())
