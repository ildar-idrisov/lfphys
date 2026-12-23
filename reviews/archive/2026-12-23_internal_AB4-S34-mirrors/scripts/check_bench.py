# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review AB4-S34: the mirror bench's README numbers by my own 3-D ray tracer (numpy only, no engine import).

A conic mirror r² − 2 R z + (1 + K) z² = 0 (R = −200 mm concave, +200 convex; K = 0 sphere, −1 paraboloid) in its
local frame, posed at the origin and turned by ``tilt`` about x; rays from a picture point at z = −d to a dense
deterministic polar grid over the mirror's clear disc (radius 25.4 mm, or the iris's), weighted by cos θ at the
picture and the exact solid angle (D · N) dA / L² of the surface patch (and, for comparison, by the world's
|D · e_z| dA_proj / L²); reflection d' = d − 2 (d·N) N; an iris (Lab part 3) as an annular stop 3 mm before the rim,
checked on the way in and out; the screen normal to the reflected axis at s from the pole, x across (global x), y
along. The coating's angle dependence is left out (achromatic geometry; a few % of weight change across the mirror,
which moves no focus here by more than 0.005 mm: printed by ``--coating-test``). Prints the near-pole images
(Coddington, mirror formula) by rays at ±h and Richardson, the sharpest place of the centre's spot (RMS, across,
along) and the README's differences; and the back-silvered plate's two images (own Snell through a plate) for
d = 100 mm, tilt 10°, t = 2, 4, 6 mm.
"""
import argparse
import math

import numpy as np

SEMI = 25.4


def rot_x(deg):
    a = math.radians(deg)
    return np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])


class Mirror:
    def __init__(self, Rv, K=0.0, tilt=0.0, iris=0.0):
        self.Rv, self.K, self.M = Rv, K, rot_x(tilt)  # M: local -> global (columns: local axes)
        self.iris = iris
        self.n = self.M[:, 2]

    def sag(self, r):
        if not math.isfinite(self.Rv):
            return 0.0 * r
        c = 1 / self.Rv
        return c * r * r / (1 + np.sqrt(1 - (1 + self.K) * c * c * r * r))

    def to_local(self, P):
        return P @ self.M

    def intersect(self, O, D):
        """Local hit points and unit normals (towards the incoming light) of rays O + t D (global)."""
        o, d = self.to_local(O), self.to_local(D)
        if not math.isfinite(self.Rv):
            t = -o[:, 2] / d[:, 2]
            X = o + t[:, None] * d
            N = np.tile([0.0, 0.0, 1.0], (len(o), 1))
        else:
            A = d[:, 0] ** 2 + d[:, 1] ** 2 + (1 + self.K) * d[:, 2] ** 2
            B = 2 * (o[:, 0] * d[:, 0] + o[:, 1] * d[:, 1] + (1 + self.K) * o[:, 2] * d[:, 2]) - 2 * self.Rv * d[:, 2]
            C = o[:, 0] ** 2 + o[:, 1] ** 2 + (1 + self.K) * o[:, 2] ** 2 - 2 * self.Rv * o[:, 2]
            disc = np.sqrt(np.maximum(B * B - 4 * A * C, 0))
            t1, t2 = (-B - disc) / (2 * A), (-B + disc) / (2 * A)
            X1, X2 = o + t1[:, None] * d, o + t2[:, None] * d
            pick = np.abs(X1[:, 2]) < np.abs(X2[:, 2])  # the sheet through the vertex
            t = np.where(pick, t1, t2)
            X = o + t[:, None] * d
            N = np.stack([2 * X[:, 0], 2 * X[:, 1], -2 * self.Rv + 2 * (1 + self.K) * X[:, 2]], 1)
            N /= np.linalg.norm(N, axis=1)[:, None]
        N = np.where((np.sum(N * d, 1) > 0)[:, None], -N, N)
        return t, X, N

    def iris_ok(self, P, D):
        """True where the segment from P along D crosses the iris plane inside the opening (local frame)."""
        if self.iris <= 0:
            return np.ones(len(P), bool)
        zi = min(0.0, float(self.sag(np.array(SEMI)))) - 3.0
        p, d = self.to_local(P), self.to_local(D)
        t = (zi - p[:, 2]) / d[:, 2]
        X = p + t[:, None] * d
        r = np.hypot(X[:, 0], X[:, 1])
        return ~((t > 0) & (r > self.iris) & (r < 40.0))


def grid(a, nr=160, nphi=320):
    """A midpoint polar grid over the disc of radius a: local x, y and the projected areas."""
    r_edges = np.linspace(0, a, nr + 1)
    rm = 0.5 * (r_edges[1:] + r_edges[:-1])
    ph = (np.arange(nphi) + 0.5) * 2 * math.pi / nphi
    R_, P_ = np.meshgrid(rm, ph, indexing="ij")
    dA = (0.5 * (r_edges[1:] ** 2 - r_edges[:-1] ** 2) * 2 * math.pi / nphi)[:, None] * np.ones_like(P_)
    return (R_ * np.cos(P_)).ravel(), (R_ * np.sin(P_)).ravel(), dA.ravel()


def reflected_axis(m):
    d = np.array([0.0, 0.0, 1.0])
    return d - 2 * (d @ m.n) * m.n


def trace_point(m, d, pt=(0.0, 0.0), weight="exact"):
    a = min(SEMI, m.iris) if m.iris > 0 else SEMI
    ux, uy, dA = grid(a)
    Ql = np.stack([ux, uy, m.sag(np.hypot(ux, uy))], 1)
    Q = Ql @ m.M.T
    O = np.tile([pt[0], pt[1], -d], (len(Q), 1))
    v = Q - O
    L = np.linalg.norm(v, axis=1)
    D = v / L[:, None]
    _, X, N = m.intersect(O, D)
    dl = m.to_local(D)
    if weight == "exact":  # (D · N_s) dA_s = |D · (−f_x, −f_y, 1)| dA_proj in the local frame
        if math.isfinite(m.Rv):
            r = np.hypot(ux, uy)
            c = 1 / m.Rv
            fp = c * r / np.sqrt(1 - (1 + m.K) * c * c * r * r)
            fx, fy = fp * np.divide(ux, r, out=np.zeros_like(r), where=r > 0), fp * np.divide(uy, r, out=np.zeros_like(r), where=r > 0)
        else:
            fx = fy = 0 * ux
        g = np.abs(dl[:, 2] - dl[:, 0] * fx - dl[:, 1] * fy) / L ** 2
    else:
        g = np.abs(dl[:, 2]) / L ** 2
    w = np.maximum(D[:, 2], 0) * g * dA
    ok = m.iris_ok(O, D)
    Pg = X @ m.M.T
    Ng = N @ m.M.T
    Dr = D - 2 * np.sum(D * Ng, 1)[:, None] * Ng
    ok &= m.iris_ok(Pg, Dr)
    return Pg[ok], Dr[ok], w[ok]


def spot(P, Dr, w, ax, s):
    ex = np.array([1.0, 0.0, 0.0])
    ey = np.cross(ax, ex)
    t = (s - P @ ax) / (Dr @ ax)
    X = P + t[:, None] * Dr
    u, v = X @ ex, X @ ey
    W = w.sum()
    cu, cv = (w * u).sum() / W, (w * v).sum() / W
    rx = math.sqrt(max((w * u * u).sum() / W - cu * cu, 0))
    ry = math.sqrt(max((w * v * v).sum() / W - cv * cv, 0))
    return math.hypot(rx, ry), rx, ry


def argmin(fn, lo, hi, n=200):
    xs = np.linspace(lo, hi, n)
    k = int(np.argmin([fn(x) for x in xs]))
    a, b = xs[max(k - 1, 0)], xs[min(k + 1, n - 1)]
    for _ in range(80):  # golden section
        c, e = b - 0.618034 * (b - a), a + 0.618034 * (b - a)
        if fn(c) < fn(e):
            b = e
        else:
            a = c
    return 0.5 * (a + b)


def best(m, d, weight="exact"):
    P, Dr, w = trace_point(m, d, weight=weight)
    ax = reflected_axis(m)
    out = {}
    for k, name in ((0, "rms"), (1, "across"), (2, "along")):
        out[name] = argmin(lambda s: spot(P, Dr, w, ax, s)[k], 50.0, 400.0 if d < 1e4 else 150.0, 400)
    return out


def coddington(R, d, tilt):
    th = math.radians(tilt)
    inv_d = 0.0 if not math.isfinite(d) else 1 / d
    st = 1 / (2 / (R * math.cos(th)) - inv_d)
    ss = 1 / (2 * math.cos(th) / R - inv_d)
    return st, ss


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--quick", action="store_true", help="skip the far picture at 10 km")
    a = ap.parse_args()
    print("(A) concave sphere R 200, picture 300 mm, turned 10°")
    st, ss = coddington(200, 300, 10)
    m = Mirror(-200, 0, 10)
    b = best(m, 300)
    print(f"  Coddington s_t {st:.3f}, s_s {ss:.3f}; mirror formula {1 / (1 / 100 - 1 / 300):.3f}")
    print(f"  own rays: sharpest (RMS) {b['rms']:.3f}, narrowest along {b['along']:.3f}, across {b['across']:.3f}"
          "   [README: 149.80, 146.46, 153.38]")
    bw = best(m, 300, weight="world")
    print(f"  with the world's weight |D·e_z|: RMS {bw['rms']:.3f}, along {bw['along']:.3f}, across {bw['across']:.3f}")
    print("\n(B) Lab part 3: the picture 3 m away")
    sp = 1 / (1 / 100 - 1 / 3000)
    for iris, tilt in ((0.0, 0.0), (12.7, 0.0), (0.0, 10.0), (12.7, 10.0)):
        m = Mirror(-200, 0, tilt, iris)
        b = best(m, 3000.0)
        bw = best(m, 3000.0, weight="world")
        st, ss = coddington(200, 3000, tilt)
        print(f"  iris {iris:4.1f}, tilt {tilt:4.1f}: near-axis {st:.3f}/{ss:.3f} (diff {ss - st:.3f}); RMS best "
              f"{b['rms']:.3f} (near-axis − best {st - b['rms']:.3f}; world weight {st - bw['rms']:.3f}); along "
              f"{b['along']:.3f}, across {b['across']:.3f} (across − along {b['across'] - b['along']:.3f})")
    # third order: marginal LSA of the conjugates, best RMS (geometric) at 2/3 of it
    for iris in (25.4, 12.7):
        m = Mirror(-200, 0, 0.0)
        y = iris - 1e-6
        O = np.array([[0.0, 0.0, -3000.0]])
        Q = np.array([[0.0, y, float(m.sag(np.array(y)))]])
        D = (Q - O) / np.linalg.norm(Q - O)
        _, X, N = m.intersect(O, D)
        Dr = D - 2 * np.sum(D * N, 1)[:, None] * N
        z = X[0, 2] - X[0, 1] * Dr[0, 2] / Dr[0, 1]
        print(f"  marginal ray at h = {iris}: crosses the axis at {-z:.4f} (LSA {sp + z:.4f} mm; 2/3 of it "
              f"{2 / 3 * (sp + z):.4f})")
    if not a.quick:
        m = Mirror(-200, 0, 0.0)
        b = best(m, 1e7)
        print(f"\n(C) the picture 10 km away: sharpest (RMS) {b['rms']:.3f} mm   [README/drawer: 99.46]")
    print("\n(D) the back-silvered plate, picture 100 mm, turned 10°: images by near-pole rays (own Snell)")
    n = 1.5246425  # soda-lime (Rubin) at 560 nm (check_disc.py)
    for t in (2.0, 4.0, 6.0):
        imgs = {}
        for which in ("front", "silver"):
            pts = []
            for h in (0.254, 0.508):
                lines = []
                for (dx, dy) in ((0, h), (0, -h), (h, 0), (-h, 0)):
                    M = rot_x(10.0)
                    Q = M @ np.array([dx, dy, 0.0])
                    O = np.array([0.0, 0.0, -100.0])
                    D = (Q - O) / np.linalg.norm(Q - O)
                    nrm = -M[:, 2]  # towards the picture
                    if which == "front":
                        Dr = D - 2 * (D @ nrm) * nrm
                        lines.append((Q, Dr))
                        continue
                    ci = -(D @ nrm)
                    Dt = D / n + (ci / n - math.sqrt(1 - (1 - ci * ci) / n ** 2)) * nrm
                    # to the back face (local z = t), reflect, back to the front
                    tb = (t - (M.T @ Q)[2]) / (M.T @ Dt)[2]
                    B_ = Q + tb * Dt
                    Db = Dt - 2 * (Dt @ M[:, 2]) * M[:, 2]
                    tf = (0 - (M.T @ B_)[2]) / (M.T @ Db)[2]
                    F = B_ + tf * Db
                    ci2 = Db @ nrm
                    Do = n * Db + (math.sqrt(1 - n * n * (1 - ci2 * ci2)) - n * ci2) * nrm
                    lines.append((F, Do / np.linalg.norm(Do)))
                X = []
                for (P1, D1), (P2, D2) in (lines[0:2], lines[2:4]):
                    w0 = P1 - P2
                    aa, bb, cc, dd, ee = D1 @ D1, D1 @ D2, D2 @ D2, D1 @ w0, D2 @ w0
                    den = aa * cc - bb * bb
                    s_, t_ = (bb * ee - cc * dd) / den, (aa * ee - bb * dd) / den
                    X.append(0.5 * (P1 + s_ * D1 + P2 + t_ * D2))
                pts.append(X)
            Xt = (4 * pts[0][0] - pts[1][0]) / 3
            Xs = (4 * pts[0][1] - pts[1][1]) / 3
            imgs[which] = (Xt, Xs)
        rd = reflected_axis(Mirror(math.inf, 0, 10.0))
        dv = imgs["silver"][0] - imgs["front"][0]
        across = np.linalg.norm(dv - (dv @ rd) * rd)
        print(f"  t {t:g} mm: front image s_t {imgs['front'][0] @ rd:.4f}; silver s_t {imgs['silver'][0] @ rd:.4f}, "
              f"s_s {imgs['silver'][1] @ rd:.4f} (farther by {-(dv @ rd):.3f} mm tangential, "
              f"{-((imgs['silver'][1] - imgs['front'][1]) @ rd):.3f} sagittal; paraxial normal 2t/n "
              f"{2 * t / n:.3f}); across {across:.4f} mm")


if __name__ == "__main__":
    main()
