# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""AB4 design (2026-12-19), school optics S34, S37, S38: the numbers of the proposed benches.

(R) S34 mirrors' coatings: the normal and 45-degree reflectance (s, p, unpolarised) of aluminium (Rakic), silver and
    gold (Johnson and Christy) from the engine's complex indices (core.optics.materials) by Fresnel's formulas
    (core.optics.interfaces.fresnel); a back-silvered glass mirror (N-BK7 as the glass, a stand-in: soda-lime glass is
    not in the engine) at 45 degrees: the front surface's reflection against the silver's through the glass, and the
    two images' offset for a 4 mm plate (the double image of a plane mirror).
(M) S34 a concave mirror of R = 200 mm, clear diameter 50.8 mm (a catalogue size): the exact rays (core.optics.rays,
    an ideal mirror) of a parallel beam on axis: the longitudinal spherical aberration against the closed form
    |R|/(2 cos u) - |R|/2 (sin u = h/|R|), the paraboloid's perfect focus (K = -1), the RMS spot at the paraxial and
    the best focus, the Airy radius; off axis (a field angle of 5 and 10 degrees, the stop at the mirror): the
    tangential and sagittal foci from thin fans against Coddington's f cos(a), f / cos(a).
(P) S37 a 60-degree prism of five of the engine's glasses: n at the Fraunhofer lines, the minimum deviation (closed
    form) against an exact vector-Snell trace through two tilted planes (a prototype: core.optics.rays is centred and
    has no tilted surfaces), the spectrum's angular and linear width at 1 m, the deviations of the other lines with
    the prism set at the d line's minimum deviation, the angular dispersion and what a 1 mm slit at 1 m resolves.
(B) S37 the rainbow: water (IAPWS R9-97, core.data.water_index) at 20 C, the primary and secondary bows' angles at
    400-700 nm by Descartes (theories.approx.rainbow), Alexander's band; a school flask (a water sphere of 40 mm
    radius in a 1.5 mm glass wall of n = 1.473, *estimate*: a borosilicate's typical n_d, constant): the bow's angle
    with the wall, the reflection at the glass-air or at the water-glass surface, by an exact concentric-shell trace
    (a prototype).
(T) S38 a soap (water) film in air: the reflectance at normal incidence (core.optics.thin_films.airy) and the colour
    of the reflected light of a 6504 K black body (a daylight stand-in, stated) and of illuminant A's 2856 K
    (tools.colour) against the film's thickness.
(G) S38 the double slit and gratings: Young's fringe spacing; a grating's orders and angles at 632.8 nm (He-Ne) and
    650 nm, the small-angle reading's error, the overlap of orders in white light; scalar efficiencies of an amplitude
    (Ronchi) grating and of a sinusoidal phase grating (closed forms), and lambda/d, which says where scalar theory
    fails.
(Z) S38 polarisers: two and three polarisers with principal transmittances k1, k2 (*estimate*, an H-sheet's typical
    values: the step reads a sheet) by the engine's Jones matrices against Malus's closed form; Brewster's angle and
    the reflected light's degree of polarisation for N-BK7.

Run (Docker, the repository read-only at /lf, this folder writable at /out):
  docker run --rm --name lf-ab4-d-opt --cpus 4 --cpuset-cpus 0-3 --memory 6g -e LFPHYS_NO_GPU=1 \
    -e PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys --user "$(id -u):$(id -g)" -e HOME=/tmp \
    -e PYTHONDONTWRITEBYTECODE=1 -v "$PWD:/lf:ro" -v "$PWD/lfphys/sources/explore_AB4_2026-12-19:/out" lfphys-viz \
    python3 /out/ab4_optics.py --out /out/ab4_optics.txt
"""
import argparse
import math
import sys

import numpy as np
from scipy import optimize, special

from lfphys.core import data
from lfphys.core.optics import interfaces, materials, polarization, rays, thin_films
from lfphys.theories.approx import rainbow
from lfphys.tools import colour

OUT = []


def say(*a):
    s = " ".join(str(x) for x in a)
    OUT.append(s)
    print(s, flush=True)


def nk(mat, lam):
    return complex(materials.index(mat, lam))


def part_R():
    say("=" * 100)
    say("(R) S34: mirror coatings (Fresnel with the engine's complex indices)")
    for mat, name in (("al_rakic", "aluminium (Rakic)"), ("ag_johnson_christy", "silver (Johnson & Christy)"),
                      ("au_johnson_christy", "gold (Johnson & Christy)")):
        row = []
        for lam in (450.0, 550.0, 650.0):
            n2 = nk(mat, lam)
            R0 = interfaces.fresnel(1.0, n2, 0.0, "s")[2]
            Rs = interfaces.fresnel(1.0, n2, math.radians(45), "s")[2]
            Rp = interfaces.fresnel(1.0, n2, math.radians(45), "p")[2]
            row.append(f"{lam:.0f} nm: R(0) {100 * R0:5.2f} %, 45 deg s {100 * Rs:5.2f} p {100 * Rp:5.2f} "
                       f"mean {50 * (Rs + Rp):5.2f} %")
        say(f"   {name}: " + "; ".join(row))
    # back-silvered N-BK7 plate, t = 4 mm, 45 deg, 550 nm
    lam = 550.0
    ng = materials.index("schott_n_bk7", lam).real
    nag = nk("ag_johnson_christy", lam)
    ti = math.radians(45)
    tt = math.asin(math.sin(ti) / ng)
    t_mm = 4.0
    res = {}
    for pol in ("s", "p"):
        Rf = interfaces.fresnel(1.0, ng, ti, pol)[2]
        Tin = 1 - Rf
        Rag = interfaces.fresnel(ng, nag, tt, pol)[2]
        Rback = interfaces.fresnel(ng, 1.0, tt, pol)[2]   # glass -> air from inside
        tau = materials.internal_transmittance("schott_n_bk7", lam, 2 * t_mm / math.cos(tt))
        main = Tin * Rag * tau * (1 - Rback)
        second = Tin * Rag * tau * Rback * Rag * tau * (1 - Rback)
        res[pol] = (Rf, main, second, Rag)
    Rf = 0.5 * (res["s"][0] + res["p"][0])
    main = 0.5 * (res["s"][1] + res["p"][1])
    sec = 0.5 * (res["s"][2] + res["p"][2])
    off = 2 * t_mm * math.tan(tt) * math.cos(ti)
    say(f"   a back-silvered N-BK7 plate (stand-in glass), 4 mm, 45 deg, 550 nm, unpolarised: front surface "
        f"{100 * Rf:.2f} %, through the glass from the silver {100 * main:.2f} %, the next ghost {100 * sec:.3f} %; "
        f"front/main {Rf / main:.4f}; the beams {off:.3f} mm apart (2 t tan(theta_t) cos(theta_i)); "
        f"silver behind glass R_s {100 * res['s'][3]:.2f} %, R_p {100 * res['p'][3]:.2f} %")
    for t in (2.0, 3.0, 6.0):
        say(f"      plate {t:.0f} mm: the images {2 * t * math.tan(tt) * math.cos(ti):.3f} mm apart at 45 deg; "
            f"at 10 deg {2 * t * math.tan(math.asin(math.sin(math.radians(10)) / ng)) * math.cos(math.radians(10)):.3f} mm")


def mirror_system(R, semi, K=0.0):
    return rays.System([rays.Surface(z=0.0, R=R, semi=semi, K=K, mirror=True)])


def axis_crossing(P, D):
    # z where the meridional ray (x = 0 plane) crosses y = 0
    t = -P[:, 1] / D[:, 1]
    return P[:, 2] + t * D[:, 2]


def part_M():
    say("=" * 100)
    say("(M) S34: a concave mirror R = -200 mm (the centre toward the light), clear diameter 50.8 mm, ideal reflector")
    R, semi = -200.0, 25.4
    f_par = abs(R) / 2
    for K, name in ((0.0, "sphere"), (-1.0, "paraboloid")):
        sysm = mirror_system(R, semi, K)
        hs = np.array([0.5, 5.0, 10.0, 15.0, 20.0, 25.0, 25.4])
        P = np.stack([np.zeros_like(hs), hs, np.full_like(hs, -50.0)], axis=1)
        D = np.tile([0.0, 0.0, 1.0], (len(hs), 1))
        out = rays.trace(sysm, 550.0, P, D)
        zc = axis_crossing(out.P, out.D)
        lsa = -zc - f_par     # crossing at z = -f(h); LSA = f_par - f(h) as a positive shortening
        lsa = f_par - (-zc)
        if K == 0.0:
            u = np.arcsin(hs / abs(R))
            closed = abs(R) / (2 * np.cos(u)) - abs(R) / 2
            say(f"   {name}: h (mm) | focus shift toward the mirror (mm), exact rays | closed form")
            for h, a, c in zip(hs, lsa, closed):
                say(f"      {h:5.1f} | {a:.9f} | {c:.9f}  (diff {abs(a - c):.1e})")
        else:
            say(f"   {name}: the focus shift at h = 25.4 mm {lsa[-1]:.2e} mm, at 10 mm {lsa[2]:.2e} mm (perfect on axis)")
        # spot: a uniform polar grid over the aperture
        nr, nphi = 60, 96
        rr = semi * np.sqrt((np.arange(nr) + 0.5) / nr)
        ph = 2 * np.pi * (np.arange(nphi) + 0.5) / nphi
        RR, PH = np.meshgrid(rr, ph)
        P = np.stack([(RR * np.cos(PH)).ravel(), (RR * np.sin(PH)).ravel(), np.full(RR.size, -50.0)], axis=1)
        D = np.tile([0.0, 0.0, 1.0], (len(P), 1))
        out = rays.trace(sysm, 550.0, P, D)

        def rms_at(z):
            q = out.to_plane(z)["P"]
            return float(np.sqrt(np.mean(q[:, 0] ** 2 + q[:, 1] ** 2)))
        zp = -f_par
        best = optimize.minimize_scalar(rms_at, bounds=(zp - 2, zp + 2), method="bounded",
                                        options={"xatol": 1e-9})
        airy = 1.22 * 550e-6 * f_par / (2 * semi)
        say(f"   {name}: RMS spot at the paraxial focus {1000 * rms_at(zp):.2f} um, at the best plane "
            f"{1000 * best.fun:.3f} um ({best.x - zp:+.4f} mm from the paraxial focus); Airy radius "
            f"{1000 * airy:.2f} um at 550 nm")
    # off axis: Coddington for a sphere with the stop at the mirror, object at infinity
    sysm = mirror_system(R, semi, 0.0)
    for adeg in (5.0, 10.0, 20.0):
        a = math.radians(adeg)
        d0 = np.array([0.0, math.sin(a), math.cos(a)])

        def focus(plane):
            eps = 0.05
            offs = np.array([-eps, eps])
            if plane == "t":
                P = np.stack([np.zeros(2), offs, np.full(2, -0.0)], axis=1)
            else:
                P = np.stack([offs, np.zeros(2), np.full(2, -0.0)], axis=1)
            # start the rays on a plane through the vertex, displaced, moving along d0; back them up by 50 mm
            P = P - 50.0 * d0
            D = np.tile(d0, (2, 1))
            o = rays.trace(sysm, 550.0, P, D)
            # nearest approach of the two rays: solve P1 + s D1 = P2 + t D2 (least squares)
            p1, q1 = o.P[0], o.D[0]
            p2, q2 = o.P[1], o.D[1]
            A = np.stack([q1, -q2], axis=1)
            st, *_ = np.linalg.lstsq(A, p2 - p1, rcond=None)
            X = 0.5 * (p1 + st[0] * q1 + p2 + st[1] * q2)
            return float(np.linalg.norm(X - np.array([0.0, 0.0, 0.0])))
        ft, fs = focus("t"), focus("s")
        say(f"   field {adeg:4.1f} deg: tangential focus {ft:.4f} mm (Coddington f cos a = {f_par * math.cos(a):.4f}),"
            f" sagittal {fs:.4f} mm (f / cos a = {f_par / math.cos(a):.4f}); astigmatic difference {fs - ft:.4f} mm")


def prism_trace(n, A, i1):
    """Exact 2-D vector-Snell trace through a prism of apex angle A: the first face's normal at -A/2 from the axis,
    the second at +A/2 (a symmetric prism, the apex up); the ray enters at incidence i1 (rad) on face 1. Returns the
    deviation (rad) or nan (total reflection)."""
    def refract(d, nrm, n1, n2):
        nrm = nrm / np.linalg.norm(nrm)
        if np.dot(d, nrm) > 0:
            nrm = -nrm
        ci = -np.dot(d, nrm)
        mu = n1 / n2
        k = 1 - mu * mu * (1 - ci * ci)
        if k < 0:
            return None
        return mu * d + (mu * ci - math.sqrt(k)) * nrm
    # face normals (outward): face 1 at angle (pi + A/2)... build in a frame where the incoming ray direction is set
    n1v = np.array([-math.cos(A / 2), math.sin(A / 2)])   # outward normal of the left face
    n2v = np.array([math.cos(A / 2), math.sin(A / 2)])    # outward normal of the right face
    # the incoming direction makes the angle i1 with -n1v (the inward normal)
    inward = -n1v
    rot = np.array([[math.cos(i1), -math.sin(i1)], [math.sin(i1), math.cos(i1)]])
    d = rot @ inward          # rotated counterclockwise: the ray comes from below the normal (the usual geometry)
    d0 = d.copy()
    d = refract(d, n1v, 1.0, n)
    if d is None:
        return float("nan")
    d = refract(d, n2v, n, 1.0)
    if d is None:
        return float("nan")
    ang = math.atan2(d0[0] * d[1] - d0[1] * d[0], d0[0] * d[0] + d0[1] * d[1])
    return abs(ang)


def part_P():
    say("=" * 100)
    say("(P) S37: a 60-degree prism (the engine's glasses, n relative to air)")
    lines = (("h", 404.66), ("g", 435.83), ("F", 486.13), ("e", 546.07), ("d", 587.56), ("C", 656.27), ("r", 706.52))
    A = math.radians(60.0)
    for mat in ("sio2_malitson", "schott_n_bk7", "schott_n_f2", "schott_n_sf11", "schott_n_sf66"):
        ns = {k: materials.index(mat, lam).real for k, lam in lines}
        dmin = {k: (2 * math.asin(n * math.sin(A / 2)) - A) if n * math.sin(A / 2) < 1 else float('nan')
                for k, n in ns.items()}
        if any(math.isnan(v) for v in dmin.values()):
            say(f"   {mat:15s}: no symmetric passage at " + ", ".join(k for k, v in dmin.items() if math.isnan(v)) +
                f" (n sin(A/2) >= 1: total reflection at the second face); n_h {ns['h']:.5f}")
            ns = {k: v for k, v in ns.items() if not math.isnan(dmin[k])}
            dmin = {k: v for k, v in dmin.items() if not math.isnan(v)}
        # the second method at each line's own minimum (symmetric passage)
        chk = max(abs(prism_trace(ns[k], A, math.asin(ns[k] * math.sin(A / 2))) - dmin[k]) for k in ns)
        # the prism set at d's minimum deviation: the incidence fixed, deviation per line (exact trace and closed form)
        i_d = math.asin(ns["d"] * math.sin(A / 2))
        dev = {}
        for k, n in ns.items():
            arg = n * math.sin(A - math.asin(math.sin(i_d) / n))
            closed = i_d + math.asin(arg) - A if arg < 1 else float('nan')
            tr = prism_trace(n, A, i_d)
            dev[k] = (closed, tr)
        lo = "h" if "h" in dev else "g"
        spread = math.degrees(dev[lo][0] - dev["r"][0])
        fc = math.degrees(dev["F"][0] - dev["C"][0])
        # angular dispersion at d: d(delta)/d(lambda) by central differences of the trace
        lam0 = 587.56
        hstep = 0.5
        dd = (prism_trace(materials.index(mat, lam0 + hstep).real, A, i_d)
              - prism_trace(materials.index(mat, lam0 - hstep).real, A, i_d)) / (2 * hstep)
        slit_ang = 1.0e-3 / 1.0
        dl = slit_ang / abs(dd)
        say(f"   {mat:15s}: n_d {ns['d']:.5f}; delta_min(d) {math.degrees(dmin['d']):.3f} deg (closed form = trace to "
            f"{chk:.1e} rad); at d's minimum: {lo}-r spread {spread:.3f} deg ({1000 * math.tan(math.radians(spread)):.1f} mm "
            f"at 1 m), F-C {fc:.3f} deg; max |closed - trace| {max(abs(a - b) for a, b in dev.values()):.1e} rad; "
            f"d(delta)/d(lambda) at d {math.degrees(abs(dd)) * 1000:.2f} mdeg/nm; a 1 mm slit at 1 m spans "
            f"{dl:.1f} nm")
        say("      deviations (deg) at d's minimum-deviation incidence: " +
            ", ".join(f"{k} {math.degrees(v[0]):.3f}" for k, v in dev.items()))


def shell_bow(nw, ng, Ro, Ri, reflect_at):
    """Concentric-sphere exact rays (impact parameter b): air -> glass (Ro) -> water (Ri) -> one internal reflection
    (at the water-glass surface Ri, 'inner', or at the glass-air surface Ro, 'outer') -> back out. The deviation is
    the sum of the interfaces' deviations (straight segments do not turn a ray). Returns the scattering angle of the
    minimum deviation (deg) and its b."""
    def th(n, r, b):
        return math.asin(b / (n * r))

    def dev(b):
        a_o, g_o, g_i, w_i = th(1.0, Ro, b), th(ng, Ro, b), th(ng, Ri, b), th(nw, Ri, b)
        D = (a_o - g_o) + (g_i - w_i)                 # in: air->glass at Ro, glass->water at Ri
        # signs: a refraction on the way in turns the ray by (theta_in - theta_out), on the way out by
        # (theta_out - theta_in); a reflection by pi - 2 theta (all in the same sense for the bow's rays)
        if reflect_at == "inner":
            D += math.pi - 2 * w_i                     # reflection in water at Ri
        else:
            D += (g_i - w_i) + (math.pi - 2 * g_o) + (g_i - w_i)   # water->glass (out), reflect at Ro, glass->water (in)
        D += (g_i - w_i) + (a_o - g_o)                 # out: water->glass at Ri, glass->air at Ro
        return D
    bmax = min(Ro, nw * Ri) * (1 - 1e-12)
    res = optimize.minimize_scalar(dev, bounds=(0.3 * bmax, bmax), method="bounded", options={"xatol": 1e-12})
    D = res.fun
    return math.degrees(math.acos(max(-1, min(1, math.cos(D))))), res.x


def part_B():
    say("=" * 100)
    say("(B) S37: the rainbow (water at 20 C by IAPWS R9-97; Descartes' rays of theories.approx.rainbow)")
    for lam in (400.0, 450.0, 500.0, 550.0, 600.0, 650.0, 700.0):
        m = float(data.water_index(lam, 20.0))
        p2 = rainbow.descartes(m, 2)
        p3 = rainbow.descartes(m, 3)
        say(f"   {lam:.0f} nm: n {m:.5f}; primary at {180 - math.degrees(p2['theta']):.3f} deg from the antisolar point "
            f"(scattering angle {math.degrees(p2['theta']):.3f}), secondary at {180 - math.degrees(p3['theta']):.3f} deg")
    m4, m7 = float(data.water_index(400.0, 20.0)), float(data.water_index(700.0, 20.0))
    w1 = math.degrees(rainbow.descartes(m4, 2)["theta"] - rainbow.descartes(m7, 2)["theta"])
    w2 = math.degrees(rainbow.descartes(m7, 3)["theta"] - rainbow.descartes(m4, 3)["theta"])
    a3, a2 = rainbow.alexander_band(float(data.water_index(550.0, 20.0)))
    say(f"   the primary bow 400-700 nm spans {abs(w1):.3f} deg, the secondary {abs(w2):.3f} deg (point rays; the Sun's "
        f"0.53 deg disc widens each colour); Alexander's band at 550 nm {math.degrees(a2 - a3):.3f} deg wide")
    say("-- a round flask: water sphere Ri = 40 mm inside a glass wall to Ro = 41.5 mm, glass n = 1.473 (constant, "
        "*estimate*); the primary bow's angle from the antisolar direction")
    for lam in (450.0, 550.0, 650.0):
        nw = float(data.water_index(lam, 20.0))
        pure = 180 - math.degrees(rainbow.descartes(nw, 2)["theta"])
        sc_in, _ = shell_bow(nw, 1.473, 41.5, 40.0, "inner")
        sc_out, _ = shell_bow(nw, 1.473, 41.5, 40.0, "outer")
        thin, _ = shell_bow(nw, 1.473, 40.0 + 1e-6, 40.0, "inner")
        # reflectances at the two candidate surfaces for the bow ray (normal-ish estimate at the ray's angle)
        b = optimize.minimize_scalar(lambda b: shell_bow_dev(nw, 1.473, 41.5, 40.0, b), bounds=(10, 39.9),
                                     method="bounded").x
        wi = math.asin(b / (nw * 40.0))
        gi = math.asin(b / (1.473 * 40.0))
        go = math.asin(b / (1.473 * 41.5))
        Rwg = 0.5 * sum(interfaces.fresnel(nw, 1.473, wi, p)[2] for p in "sp")
        Rga = 0.5 * sum(interfaces.fresnel(1.473, 1.0, go, p)[2] for p in "sp")
        say(f"   {lam:.0f} nm: drop {pure:.3f} deg; flask, reflected at water-glass {180 - sc_in:.3f} deg, at glass-air "
            f"{180 - sc_out:.3f} deg (wall -> 0: {180 - thin:.3f}); unpolarised R at the bow ray: water-glass "
            f"{100 * Rwg:.3f} %, glass-air {100 * Rga:.2f} %")


def shell_bow_dev(nw, ng, Ro, Ri, b):
    def th(n, r):
        return math.asin(b / (n * r))
    a_o, g_o, g_i, w_i = th(1.0, Ro), th(ng, Ro), th(ng, Ri), th(nw, Ri)
    return (a_o - g_o) + (g_i - w_i) + (math.pi - 2 * w_i) + (g_i - w_i) + (a_o - g_o)


def part_T():
    say("=" * 100)
    say("(T) S38: a water (soap) film in air, normal incidence: reflectance and the reflected colour")
    lam = np.arange(380.0, 781.0, 2.0)
    nw = np.asarray(data.water_index(lam, 20.0), float)

    def R_of(d):
        return np.array([1 - thin_films.airy(1.0, float(n), 1.0, d, float(l), 0.0, "s")["T"] for n, l in zip(nw, lam)])
    from lfphys.core.optics import radiation
    B65 = radiation.planck_lambda(lam * 1e-9, 6504.0)
    BA = radiation.planck_lambda(lam * 1e-9, 2856.0)
    white65 = colour.spectrum_xyz(lam, B65)
    whiteA = colour.spectrum_xyz(lam, BA)
    for d in (5, 10, 20, 50, 100, 150, 200, 250, 300, 350, 400, 450, 500, 600, 800, 1000, 1500, 3000):
        R = R_of(float(d))
        X65 = colour.spectrum_xyz(lam, B65 * R) / white65[1]
        XA = colour.spectrum_xyz(lam, BA * R) / whiteA[1]
        c65 = colour.to_display(X65, exposure=4.0)
        cA = colour.to_display(XA, exposure=4.0)
        say(f"   d = {d:5d} nm: R(550) {100 * R[np.argmin(abs(lam - 550))]:5.2f} %, luminous R (6504 K) {100 * X65[1]:5.2f} %;"
            f" colour 6504 K #{c65[0]:02x}{c65[1]:02x}{c65[2]:02x}, 2856 K #{cA[0]:02x}{cA[1]:02x}{cA[2]:02x}")


def part_G():
    say("=" * 100)
    say("(G) S38: Young's slits and gratings")
    for lam in (632.8, 650.0):
        for dmm in (0.25, 0.5):
            for L in (1.0, 2.0):
                say(f"   double slit lambda {lam} nm, d {dmm} mm, L {L} m: fringe spacing {lam * 1e-6 * L * 1e3 / dmm:.3f} mm")
    for lines in (100, 300, 600):
        d = 1e6 / lines   # nm
        for lam in (632.8,):
            kmax = int(d / lam)
            row = []
            for k in range(1, kmax + 1):
                s = k * lam / d
                th = math.asin(s)
                x = 1000 * math.tan(th)   # mm at L = 1 m
                lam_small = x / 1000 * d / k
                row.append(f"k={k}: {math.degrees(th):.3f} deg, x {x:.1f} mm at 1 m, lambda by x/L {lam_small:.1f} nm "
                           f"({100 * (lam_small / lam - 1):+.2f} %)")
            say(f"   {lines} lines/mm at {lam} nm (lambda/d {lam / d:.3f}): " + "; ".join(row))
    # white light: order overlap for 600 lines/mm
    for lines in (300, 600):
        d = 1e6 / lines
        s = lambda k, l: k * l / d
        say(f"   {lines} lines/mm, white light 400-700 nm: order 1 {math.degrees(math.asin(s(1, 400))):.2f}-"
            f"{math.degrees(math.asin(s(1, 700))):.2f} deg; order 2 {math.degrees(math.asin(min(1, s(2, 400)))):.2f}-"
            f"{math.degrees(math.asin(min(1, s(2, 700)))) if s(2, 700) <= 1 else float('nan'):.2f} deg; order 3 from "
            f"{math.degrees(math.asin(min(1, s(3, 400)))) if s(3, 400) <= 1 else float('nan'):.2f} deg "
            f"(orders 2 and 3 overlap: {s(3, 400) < s(2, 700)})")
    say("   scalar efficiencies (closed forms): an amplitude grating of open fraction q: eta_m = q^2 sinc^2(m q);"
        " a sinusoidal phase grating of phase amplitude phi: eta_m = J_m(phi)^2")
    for q in (0.5, 0.3):
        say(f"     q = {q}: " + ", ".join(f"eta_{m} {q * q * np.sinc(m * q) ** 2:.4f}" for m in range(0, 4)))
    for phi in (1.0, 1.435, 2.405):
        say(f"     phi = {phi}: " + ", ".join(f"eta_{m} {special.jv(m, phi) ** 2:.4f}" for m in range(0, 4)))


def part_Z():
    say("=" * 100)
    say("(Z) S38: polarisers (Jones matrices of core.optics.polarization) and Brewster's angle")
    for k1, k2, name in ((1.0, 0.0, "ideal"), (0.76, 0.0012, "an H-sheet's typical k1, k2 (*estimate*)")):
        rho0 = polarization.unpolarised(1.0)
        P1 = polarization.polariser(0.0, k1, k2)
        r1 = P1 @ rho0 @ P1.conj().T
        I1 = float(np.real(np.trace(r1)))
        rows = []
        for deg in (0, 30, 45, 60, 90):
            P2 = polarization.polariser(math.radians(deg), k1, k2)
            r2 = P2 @ r1 @ P2.conj().T
            I2 = float(np.real(np.trace(r2)))
            closed = 0.5 * ((k1 * k1 + k2 * k2) * math.cos(math.radians(deg)) ** 2
                            + 2 * k1 * k2 * math.sin(math.radians(deg)) ** 2)
            rows.append(f"{deg} deg {I2:.5f} (closed {closed:.5f})")
        P2 = polarization.polariser(math.radians(45), k1, k2)
        P3 = polarization.polariser(math.radians(90), k1, k2)
        r3 = P3 @ P2 @ r1 @ P2.conj().T @ P3.conj().T
        P3b = polarization.polariser(math.radians(90), k1, k2)
        r3b = P3b @ r1 @ P3b.conj().T
        say(f"   {name}: one polariser {I1:.4f}; two: " + "; ".join(rows) +
            f"; crossed then a third at 45 deg between them: {float(np.real(np.trace(r3))):.5f} (without it "
            f"{float(np.real(np.trace(r3b))):.6f})")
    for lam in (450.0, 550.0, 650.0):
        n = materials.index("schott_n_bk7", lam).real
        tb = interfaces.brewster(1.0, n)
        Rs = interfaces.fresnel(1.0, n, tb, "s")[2]
        Rp = interfaces.fresnel(1.0, n, tb, "p")[2]
        say(f"   N-BK7 at {lam:.0f} nm: Brewster {math.degrees(tb):.3f} deg, R_s {100 * Rs:.3f} %, R_p {Rp:.1e}; "
            f"at 50 deg the reflected light's degree of polarisation "
            f"{polarization.degree_from_powers(interfaces.fresnel(1.0, n, math.radians(50), 's')[2], interfaces.fresnel(1.0, n, math.radians(50), 'p')[2]):.4f}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=None, help="write the output here as well as to stdout")
    ap.add_argument("--parts", default="RMPBTGZ", help="which parts to run (letters of R M P B T G Z)")
    a = ap.parse_args()
    say("AB4 design 2026-12-19: ab4_optics.py (numpy", np.__version__, ")")
    for k in a.parts:
        {"R": part_R, "M": part_M, "P": part_P, "B": part_B, "T": part_T, "G": part_G, "Z": part_Z}[k]()
    if a.out:
        with open(a.out, "w") as f:
            f.write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    sys.exit(main())
