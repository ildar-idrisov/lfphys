# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX3 lenses design (2026-11-29): the expected numbers of the S36 lens bench, from the prototype tracer
`lenstrace.py` (exact rays) and the engine's paraxial matrices and SCHOTT data. Output: s36_design_numbers.txt.

Run (Docker, repository read-only):
  docker run --rm --name lf-ex3-dl-num --memory=4g -e LFPHYS_NO_GPU=1 \
    -e PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys:/lf/lfphys/sources/explore_EX3_lenses_2026-11-29 \
    -v $PWD:/lf:ro -v <out>:/out lfphys-viz python /lf/lfphys/sources/explore_EX3_lenses_2026-11-29/s36_design_numbers.py \
    /out/s36_design_numbers.txt
"""

from __future__ import annotations

import math
import sys

import numpy as np

from lfphys.core.optics import interfaces as IF
from lfphys.core.optics import materials as MAT
import lenstrace as LT

LF, LD, LC = 486.1327, 587.5618, 656.2725
BK7 = LT.Medium("engine", "schott_n_bk7")
SF11 = LT.Medium("engine", "schott_n_sf11")
F2 = LT.Medium("engine", "schott_n_f2")
out = []


def say(*a):
    s = " ".join(str(x) for x in a)
    out.append(s)
    print(s)


def abbe(m):
    return (m.n(LD) - 1) / (m.n(LF) - m.n(LC))


def thick_lens_f(n, R1, R2, t):
    """Gullstrand's thick-lens formula (lensmaker's equation with the thickness term), lens in air."""
    P = (n - 1) * (1 / R1 - 1 / R2 + (n - 1) * t / (n * R1 * R2))
    return 1 / P


def thin_lens_f(n, R1, R2):
    return 1 / ((n - 1) * (1 / R1 - 1 / R2))


SYSTEMS = {
    "biconvex N-BK7 R +-100, t 8, D 50": (LT.lens(0.0, 100.0, -100.0, 8.0, 25.0, BK7), (100.0, -100.0, 8.0), BK7),
    "plano-convex N-BK7 R 51.68 / flat, t 6, D 40 (curved side first)":
        (LT.lens(0.0, 51.68, math.inf, 6.0, 20.0, BK7), (51.68, math.inf, 6.0), BK7),
    "plano-convex N-BK7 flat / R -51.68, t 6, D 40 (flat side first)":
        (LT.lens(0.0, math.inf, -51.68, 6.0, 20.0, BK7), (math.inf, -51.68, 6.0), BK7),
    "biconcave N-BK7 R -100 / +100, t 3, D 40": (LT.lens(0.0, -100.0, 100.0, 3.0, 20.0, BK7), (-100.0, 100.0, 3.0), BK7),
    "biconvex N-SF11 R +-100, t 8, D 50": (LT.lens(0.0, 100.0, -100.0, 8.0, 25.0, SF11), (100.0, -100.0, 8.0), SF11),
    "biconvex N-F2 R +-100, t 8, D 50": (LT.lens(0.0, 100.0, -100.0, 8.0, 25.0, F2), (100.0, -100.0, 8.0), F2),
}


def section_paraxial():
    say("== 1. Paraxial: engine ABCD against Gullstrand's thick-lens formula and the thin-lens formula (lambda_d)")
    for name, (S, (R1, R2, t), g) in SYSTEMS.items():
        p = LT.paraxial(S, LD)
        n = g.n(LD)
        ft, fn = thick_lens_f(n, R1, R2, t), thin_lens_f(n, R1, R2)
        say(f"{name}: n_d {n:.6f}, V_d {abbe(g):.2f}; EFL(ABCD) {p['efl']:.6f} mm, thick formula {ft:.6f} "
            f"(rel diff {abs(p['efl'] - ft) / abs(ft):.1e}), thin {fn:.4f} ({(fn - p['efl']) / p['efl'] * 100:+.3f} %); "
            f"BFL {p['bfl']:.4f}, FFL {p['ffl']:.4f}; rear principal plane at z {p['H2']:.4f} mm "
            f"(lens from 0 to {t}), front principal plane at z {S[0].z - p['ffl'] + p['efl']:.4f}")


def section_exact_sa():
    say("\n== 2. Exact rays: longitudinal spherical aberration LSA(h) = z_paraxial - z(h), object at infinity, lambda_d;"
        " third order from Seidel's S_I")
    for name, (S, _, g) in SYSTEMS.items():
        p = LT.paraxial(S, LD)
        if p["efl"] < 0:
            continue
        zpar = S[-1].z + p["bfl"]
        semi = S[0].semi
        hs = np.array([0.01, 0.02, 0.05, 0.1, 0.25, 0.5, 0.75, 1.0]) * semi
        z, w = LT.marginal_intercept(S, LD, hs)
        lsa = zpar - z
        SI, n_k, u_k = LT.seidel_SI(S, LD, 1.0)
        # third order: delta l' = S_I h^2 / (2 n' u'^2) for unit height (Welford's sign: S_I > 0 undercorrected)
        c3 = SI / (2 * n_k * u_k ** 2)
        say(f"{name}: paraxial focus z {zpar:.5f} mm")
        for h, L, ww in zip(hs, lsa, w):
            say(f"   h {h:7.3f} mm: LSA {L:+.6e} mm, third-order {c3 * h * h:+.6e}, ratio {L / (c3 * h * h):.6f}, "
                f"Fresnel x bulk transmittance {ww:.5f}")


def section_chromatic():
    say("\n== 3. Chromatic: paraxial EFL at F, d, C (SCHOTT Sellmeier via core.optics.materials); thin-lens f/V")
    for name, (S, _, g) in SYSTEMS.items():
        e = {lab: LT.paraxial(S, lam)["efl"] for lab, lam in (("F", LF), ("d", LD), ("C", LC))}
        b = {lab: LT.paraxial(S, lam)["bfl"] for lab, lam in (("F", LF), ("d", LD), ("C", LC))}
        say(f"{name}: EFL F {e['F']:.4f}, d {e['d']:.4f}, C {e['C']:.4f}; f_C - f_F {e['C'] - e['F']:+.4f} mm "
            f"(thin-lens f_d/V_d {e['d'] / abbe(g):+.4f}); BFL_C - BFL_F {b['C'] - b['F']:+.4f} mm; "
            f"400 nm EFL {LT.paraxial(S, 400.0)['efl']:.4f}, 700 nm {LT.paraxial(S, 700.0)['efl']:.4f}")


def section_fresnel():
    say("\n== 4. Fresnel losses and ghosts (N-BK7 biconvex, uncoated), lambda_d")
    n = BK7.n(LD)
    R0 = ((n - 1) / (n + 1)) ** 2
    rs = IF.fresnel(1.0, n, 0.0, "s")[2]
    say(f"normal incidence R per surface {R0:.6f} (engine interfaces.fresnel {rs:.6f}); two surfaces T {(1 - R0) ** 2:.5f};"
        f" a two-reflection ghost carries R^2 = {R0 * R0:.3e} of the light (x the number of surface pairs: 1 in a "
        f"singlet) ")
    # angle check of the vectorised formula against the engine at 40 deg
    th = math.radians(40)
    ct = math.sqrt(1 - (math.sin(th) / n) ** 2)
    Tv, _ = LT._fresnel_T(1.0, n, math.cos(th), ct)
    Te = 1 - 0.5 * (IF.fresnel(1.0, n, th, "s")[2] + IF.fresnel(1.0, n, th, "p")[2])
    say(f"unpolarised T at 40 deg: prototype {Tv:.12f}, engine {Te:.12f}")
    say(f"N-BK7 internal transmittance over 8 mm at 400/550/700 nm: "
        f"{MAT.internal_transmittance('schott_n_bk7', 400.0, 8.0):.5f} {MAT.internal_transmittance('schott_n_bk7', 550.0, 8.0):.5f} "
        f"{MAT.internal_transmittance('schott_n_bk7', 700.0, 8.0):.5f}")


def spot(S, lam, z_obj, y_obj, zscreen, nr=24, na=48):
    """Rays from an object point through the full clear aperture of the first surface (polar grid, equal areas), to
    a screen at zscreen; returns hit points (alive) and weights."""
    rho = np.sqrt((np.arange(nr) + 0.5) / nr)
    ang = 2 * np.pi * (np.arange(na) + 0.5) / na
    rr, aa = np.meshgrid(rho, ang)
    x = (S[0].semi * rr * np.cos(aa)).ravel()
    y = (S[0].semi * rr * np.sin(aa)).ravel()
    P = np.tile([0.0, y_obj, z_obj], (len(x), 1))
    D = np.stack([x, y - y_obj, np.full_like(x, S[0].z - z_obj)], 1)
    D /= np.linalg.norm(D, axis=1)[:, None]
    Pe, De, w, alive, _ = LT.trace(S, lam, P, D)
    H = LT.to_plane(Pe[alive], De[alive], zscreen)
    return H, w[alive], D[alive]


def paraxial_m(S, zo, lam=LD):
    """Paraxial transverse magnification object plane -> paraxial image plane (the matrix element A there)."""
    zi, Mx = LT.image_plane(S, lam, zo)
    return Mx[0, 0] + (zi - S[-1].z) * Mx[1, 0]


def section_lab():
    S, _, g = SYSTEMS["biconvex N-BK7 R +-100, t 8, D 50"]
    p = LT.paraxial(S, LD)
    centre = 4.0  # the lens's middle: where a school ruler measures from (the holder)
    f = p["efl"]
    say("\n== 5. Lab work numbers, N-BK7 biconvex (EFL %.4f mm, rear principal plane %.4f mm from the middle)"
        % (f, p["H2"] - centre))
    say("5a. Focal length from a distant object: paraxial image distance from the lens's middle")
    for d_m in (1.0, 2.0, 3.0, 5.0, 10.0, 30.0, math.inf):
        zo = -d_m * 1000.0 + centre if math.isfinite(d_m) else -math.inf
        zi = LT.image_plane(S, LD, zo)[0] if math.isfinite(d_m) else S[-1].z + p["bfl"]
        say(f"   object at {d_m} m: image {zi - centre:.3f} mm from the middle; minus f {zi - centre - f:+.3f} mm")
    say("5b. Thin-lens formula from the middle: object d, image d' (paraxial), 1/d + 1/d' against 1/f")
    for d in (150.0, 200.0, 250.0, 300.0, 400.0, 500.0):
        zi, _ = LT.image_plane(S, LD, centre - d)
        di = zi - centre
        say(f"   d {d:.0f} mm: d' {di:.3f} mm; 1/d + 1/d' = {1 / d + 1 / di:.7f} /mm, 1/f = {1 / f:.7f}; "
            f"magnification -d'/d {-di / d:.4f}, paraxial m {paraxial_m(S, centre - d):.4f}")
    say("5c. Best focus against the paraxial image, on axis, lambda_d, with an iris diaphragm (clear semi-diameter a)"
        " in contact before the lens: the smallest RMS spot, and the largest geometric MTF at 1 and 3 lines/mm")
    for d in (300.0, 3000.0):
        zo = centre - d
        zi, _ = LT.image_plane(S, LD, zo)
        for a in (5.0, 10.0, 15.0, 20.0, 25.0):
            Sd = [LT.Surface(S[0].z - 0.5, math.inf, a, LT.AIR, stop=True)] + S
            zs = zi + np.linspace(-14.0, 2.0, 321)
            rms, mtf1, mtf3, e90 = [], [], [], []
            for zsc in zs:
                H, w, _ = spot(Sd, LD, zo, 0.0, zsc, nr=40, na=64)
                cy, cx = np.average(H[:, 1], weights=w), np.average(H[:, 0], weights=w)
                rms.append(math.sqrt(np.average((H[:, 0] - cx) ** 2 + (H[:, 1] - cy) ** 2, weights=w)))
                mtf1.append(abs(np.sum(w * np.exp(2j * np.pi * 1.0 * H[:, 1]))) / np.sum(w))
                mtf3.append(abs(np.sum(w * np.exp(2j * np.pi * 3.0 * H[:, 1]))) / np.sum(w))
            rms, mtf1, mtf3 = map(np.array, (rms, mtf1, mtf3))
            i, j, k = int(np.argmin(rms)), int(np.argmax(mtf1)), int(np.argmax(mtf3))
            ip = int(np.argmin(abs(zs - zi)))
            say(f"   object {d:.0f} mm, a {a:4.1f} mm: paraxial image {zi - centre:.3f} mm from the middle; smallest RMS "
                f"{rms[i] * 1000:.0f} um at {zs[i] - zi:+.2f} mm; best MTF(1/mm) {mtf1[j]:.3f} at {zs[j] - zi:+.2f}; "
                f"best MTF(3/mm) {mtf3[k]:.3f} at {zs[k] - zi:+.2f}; at the paraxial image RMS {rms[ip] * 1000:.0f} um, "
                f"MTF(1/mm) {mtf1[ip]:.3f}")
    zo = centre - 300.0
    zi, _ = LT.image_plane(S, LD, zo)
    for a in (10.0, 25.0):
        Sd = [LT.Surface(S[0].z - 0.5, math.inf, a, LT.AIR, stop=True)] + S
        for dz in (-4.0, -2.0, -1.0, 0.0, 1.0, 2.0, 4.0):
            H, w, _ = spot(Sd, LD, zo, 0.0, zi + dz, nr=40, na=64)
            r = np.hypot(H[:, 0], H[:, 1])
            say(f"   a {a:.0f} mm, screen {dz:+.1f} mm from the paraxial image: blur diameter (95 % of the light) "
                f"{2 * np.quantile(r, 0.95):.3f} mm")
    lam = LD * 1e-6
    na_img = S[0].semi / (zi - centre)
    for a in (5.0, 25.0):
        sinU = math.sin(math.atan(a / (zi - centre)))
        say(f"   a {a:.0f} mm: Airy radius 0.61 lambda / sin U' = {0.61 * lam / sinU * 1000:.2f} um")
    say("5d. Image irradiance against the paraxial closed form, d = 300 mm: object a Lambertian plane of radiance L")
    # computed: power through the lens from a small on-axis patch / image patch area  vs  pi L sin^2(U') T
    for yo in (0.0, 10.0, 20.0, 30.0):
        H, w, D = spot(S, LD, zo, yo, zi, nr=60, na=120)
        nr = 60 * 120
        # each ray carries radiance x its solid-angle share: equal areas on the first vertex plane
        A = math.pi * S[0].semi ** 2
        zlen = S[0].z - zo
        # solid angle element of a ray: dA cos(theta) / r^2 with the vertex-plane area dA = A / nr
        x = D[:, 0] / D[:, 2] * zlen
        cos_t = D[:, 2]
        dOm = (A / nr) * cos_t ** 3 / zlen ** 2
        flux = np.sum(w * cos_t * dOm)  # per unit object area per unit L
        m = paraxial_m(S, zo)
        E = flux / m ** 2
        say(f"   object height {yo:4.1f} mm: E'/L = {E:.6f} sr (rays: Fresnel, bulk, the clear aperture, obliquity);"
            f" live rays {len(w)}/{nr}")
    sag = S[0].R - math.sqrt(S[0].R ** 2 - S[0].semi ** 2)
    sinU = S[0].semi / math.hypot(S[0].semi, S[0].z + sag - zo)
    mpar = paraxial_m(S, zo)
    T0 = (1 - ((BK7.n(LD) - 1) / (BK7.n(LD) + 1)) ** 2) ** 2
    say(f"   on-axis second method (radiance conserved, the entrance pupil the first surface's rim): E'/L = "
        f"pi sin^2 U T0 / m^2 = {math.pi * sinU ** 2 * T0 / mpar ** 2:.6f} sr (sin U {sinU:.6f}, T0 {T0:.5f}, m {mpar:.5f})")
    U = math.atan(S[0].semi / (zi - centre))
    say(f"   the school's thin-lens estimate pi sin^2 U' T0 with sin U' from the image distance: "
        f"{math.pi * math.sin(U) ** 2 * T0:.6f} sr")


def section_eye():
    say("\n== 6. The Arizona eye (Schwiegerling 2004 as in the author's course notes Class02_08.pdf): accommodation and LCA")
    def eye(A, rmode="arizona"):
        cornea = LT.Medium("cauchy", nd=1.377, vd=57.1)
        aq = LT.Medium("cauchy", nd=1.337, vd=61.3)
        lensm = LT.Medium("cauchy", nd=1.42 + 0.00256 * A - 0.00022 * A * A, vd=51.9)
        vit = LT.Medium("cauchy", nd=1.336, vd=61.1)
        Rant, Kant = 12.0 - 0.4 * A, -7.518749 + 1.285720 * A
        Rpost, Kpost = -5.224557 + 0.2 * A, -1.353971 - 0.431762 * A
        taq, tl = 2.97 - 0.04 * A, 3.767 + 0.04 * A
        z = 0.0
        S = [LT.Surface(z, 7.8, 6.0, cornea, K=-0.25), LT.Surface(z + 0.55, 6.5, 6.0, aq, K=-0.25)]
        z += 0.55 + taq
        S += [LT.Surface(z, Rant, 5.0, lensm, K=Kant), LT.Surface(z + tl, Rpost, 5.0, vit, K=Kpost)]
        retina = z + tl + 16.713
        return S, retina
    for A, lam_eye in [(a, l) for l in (LD, 555.0) for a in (0.0, 1.0, 2.0, 4.0, 6.0, 8.0, 10.0)]:
        S, ret = eye(A)
        p = LT.paraxial(S, 555.0)
        pd_ = LT.paraxial(S, LD)
        # object vergence that focuses on the retina: solve by bisection on the object distance
        def err(V):  # V in dioptres (object at -1000/V mm), 0 = infinity
            zo = -1000.0 / V if V > 0 else -1e12
            return LT.image_plane(S, lam_eye, zo)[0] - ret
        lo, hi = 1e-9, 40.0
        e0 = err(lo)
        if e0 > 0:
            far = "beyond infinity (hyperopic)"
            Vfocus = float("nan")
        else:
            for _ in range(80):
                mid = 0.5 * (lo + hi)
                if err(mid) < 0:
                    lo = mid
                else:
                    hi = mid
            Vfocus = 0.5 * (lo + hi)
            far = f"{1000 / Vfocus:.1f} mm"
        p = LT.paraxial(S, lam_eye)
        say(f"   [{lam_eye:.1f} nm] A {A:4.1f} D: power {1000 * p['n_img'] / p['efl']:.3f} D (n'/f'), paraxial focus for infinity "
            f"{S[-1].z + p['bfl'] - ret:+.4f} mm from the retina; the retina sees sharply at {Vfocus:.3f} D ({far})")
    S, ret = eye(0.0)
    for lam in (450.0, 486.1327, 555.0, 587.5618, 656.2725, 700.0):
        p = LT.paraxial(S, lam)
        say(f"   A 0, {lam:.1f} nm: focus {S[-1].z + p['bfl'] - ret:+.4f} mm from the retina; power {1000 * p['n_img'] / p['efl']:.3f} D")
    pF, pC = LT.paraxial(S, LF), LT.paraxial(S, LC)
    say(f"   LCA (power F - C) {1000 * (pF['n_img'] / pF['efl'] - pC['n_img'] / pC['efl']):.3f} D")
    # Navarro 1999 at A = 0 with the four tabulated indices (ZOSPy example of Escudero-Sanz & Navarro 1999, Table 1)
    idx = {458: (1.3828, 1.3445, 1.4292, 1.3428), 543: (1.3777, 1.3391, 1.4222, 1.3377),
           589.3: (1.376, 1.3374, 1.42, 1.336), 632.8: (1.3747, 1.336, 1.4183, 1.3347)}

    class Fixed(LT.Medium):
        def __init__(self, k):
            self.k, self.kind, self.ident = k, "fixed", f"navarro{k}"
        def n(self, lam):
            return idx[lam][self.k]
    m = [Fixed(k) for k in range(4)]
    S = [LT.Surface(0.0, 7.72, 6.0, m[0], K=-0.26), LT.Surface(0.55, 6.50, 6.0, m[1]),
         LT.Surface(3.60, 10.20, 5.0, m[2], K=-3.1316), LT.Surface(7.60, -6.00, 5.0, m[3], K=-1.0)]
    ret = 7.60 + 16.3203
    for lam in idx:
        p = LT.paraxial(S, lam)
        say(f"   Navarro 1999, {lam} nm: power {1000 * p['n_img'] / p['efl']:.3f} D, focus {S[-1].z + p['bfl'] - ret:+.6f} mm from the retina")
    p1, p2 = LT.paraxial(S, 458), LT.paraxial(S, 632.8)
    say(f"   Navarro LCA 458 - 632.8 nm: {1000 * (p1['n_img'] / p1['efl'] - p2['n_img'] / p2['efl']):.3f} D")
    S, ret = eye(0.0)
    pF, pC = LT.paraxial(S, 458.0), LT.paraxial(S, 632.8)
    say(f"   Arizona (Cauchy from n_d, V_d) LCA 458 - 632.8 nm: {1000 * (pF['n_img'] / pF['efl'] - pC['n_img'] / pC['efl']):.3f} D")
    # retinal scale and diffraction
    p = LT.paraxial(S, 555.0)
    fobj = p['efl'] / p['n_img']
    say(f"   retinal scale: f' {p['efl']:.3f} mm in vitreous (n' {p['n_img']:.4f}), object-side f {fobj:.3f} mm; 1 deg of "
        f"field ~ f tan(1 deg) = {fobj * math.tan(math.radians(1)):.4f} mm on the retina (paraxial, small field)")
    for D in (2.0, 3.0, 4.0, 6.0):
        say(f"   pupil {D} mm, 555 nm: Airy radius 1.22 lambda / D = {math.degrees(1.22 * 555e-6 / D) * 60:.3f} arcmin")


def section_offaxis():
    S0, _, g = SYSTEMS["biconvex N-BK7 R +-100, t 8, D 50"]
    centre = 4.0
    S = [LT.Surface(S0[0].z - 0.5, math.inf, 10.0, LT.AIR, stop=True)] + S0
    zo = centre - 300.0
    zi, _ = LT.image_plane(S, LD, zo)
    m = paraxial_m(S, zo)
    say("\n== 7. Off-axis, N-BK7 biconvex with an iris a = 10 mm, object at 300 mm: field curvature, distortion, coma, "
        "lateral colour (exact rays; best focus = smallest RMS spot)")
    for yo in (0.0, 10.0, 20.0, 30.0):
        zs = zi + np.linspace(-8.0, 2.0, 201)
        best = None
        for zsc in zs:
            H, w, _ = spot(S, LD, zo, yo, zsc, nr=24, na=48)
            cy, cx = np.average(H[:, 1], weights=w), np.average(H[:, 0], weights=w)
            r = math.sqrt(np.average((H[:, 0] - cx) ** 2 + (H[:, 1] - cy) ** 2, weights=w))
            if best is None or r < best[0]:
                best = (r, zsc, cy, H, w)
        r, zb, cy, H, w = best
        Hf, wf, _ = spot(S, LF, zo, yo, zb, nr=24, na=48)
        Hc, wc, _ = spot(S, LC, zo, yo, zb, nr=24, na=48)
        lat = np.average(Hf[:, 1], weights=wf) - np.average(Hc[:, 1], weights=wc)
        dist = (cy - m * yo) / (m * yo) * 100 if yo else 0.0
        say(f"   object height {yo:4.1f} mm (field {math.degrees(math.atan(yo / 300)):.2f} deg): best focus "
            f"{zb - zi:+.2f} mm from the paraxial image plane, RMS {r * 1000:.0f} um, centroid {cy:+.3f} mm against "
            f"paraxial m y {m * yo:+.3f} (distortion {dist:+.3f} %), lateral colour F - C {lat * 1000:+.1f} um")


def section_eye_cases():
    say("\n== 8. The eye behind a lens (Arizona eye, 587.6 nm paraxial): the accommodation needed and the image size")
    def eye(A, z0):
        cornea = LT.Medium("cauchy", nd=1.377, vd=57.1)
        aq = LT.Medium("cauchy", nd=1.337, vd=61.3)
        lensm = LT.Medium("cauchy", nd=1.42 + 0.00256 * A - 0.00022 * A * A, vd=51.9)
        vit = LT.Medium("cauchy", nd=1.336, vd=61.1)
        taq, tl = 2.97 - 0.04 * A, 3.767 + 0.04 * A
        z = z0
        S = [LT.Surface(z, 7.8, 6.0, cornea, K=-0.25), LT.Surface(z + 0.55, 6.5, 6.0, aq, K=-0.25)]
        z += 0.55 + taq
        S += [LT.Surface(z, 12.0 - 0.4 * A, 5.0, lensm, K=-7.518749 + 1.285720 * A),
              LT.Surface(z + tl, -5.224557 + 0.2 * A, 5.0, vit, K=-1.353971 - 0.431762 * A)]
        return S, z + tl + 16.713
    S0, _, _ = SYSTEMS["biconvex N-BK7 R +-100, t 8, D 50"]
    for label, zo, zeye in (("magnifier: object 80 mm before the lens's middle, eye 20 mm behind it", 4.0 - 80.0, 4.0 + 20.0),
                            ("magnifier: object 90 mm, eye 20 mm", 4.0 - 90.0, 4.0 + 20.0),
                            ("aerial image: object 300 mm, eye 400 mm behind the lens (real image at 147 mm)", 4.0 - 300.0, 4.0 + 400.0),
                            ("aerial image: object 300 mm, eye 200 mm behind the lens (inside the converging beam's focus distance)", 4.0 - 300.0, 4.0 + 200.0),
                            ("no lens: the picture at 250 mm", None, None)):
        res = None
        for A in np.linspace(-2.0, 12.0, 1401):
            if zo is None:
                Se, ret = eye(max(A, 0.0), 0.0)
                Ssys, zob = Se, -250.0
            else:
                Se, ret = eye(max(A, 0.0), zeye)
                Ssys, zob = S0 + Se, zo
            if A < 0:
                continue
            zi, Mx = LT.image_plane(Ssys, LD, zob)
            e = zi - ret
            if res is None or abs(e) < abs(res[1]):
                res = (A, e, Mx, zi, Ssys, zob)
        A, e, Mx, zi, Ssys, zob = res
        mm = paraxial_m(Ssys, zob)
        say(f"   {label}: accommodation {A:.2f} D (focus residual {e * 1000:+.1f} um); retinal magnification {mm:+.5f} "
            f"(a 40 mm picture -> {abs(mm) * 40:.3f} mm on the retina, {'upright' if mm > 0 else 'inverted'} on the retina)")
    rho = 199000.0  # cones per mm^2 (Curcio et al. 1990, peak foveal mean; abstract)
    s = math.sqrt(2.0 / (math.sqrt(3.0) * rho))
    Se, _ = eye(0.0, 0.0)
    p = LT.paraxial(Se, LD)
    fobj = p["efl"] / p["n_img"]
    mm_deg = fobj * math.tan(math.radians(1.0))
    nyq = 1.0 / (math.sqrt(3.0) * s)
    say(f"   foveal cones at 199,000 /mm^2 on a hexagonal lattice: spacing {s * 1000:.3f} um; Nyquist 1/(sqrt3 s) = "
        f"{nyq:.0f} cycles/mm = {nyq * mm_deg:.1f} cycles/deg ({mm_deg:.4f} mm per degree); range 100,000-324,000 /mm^2: "
        f"{1 / (math.sqrt(3) * math.sqrt(2 / (math.sqrt(3) * 1e5))) * mm_deg:.1f}-{1 / (math.sqrt(3) * math.sqrt(2 / (math.sqrt(3) * 3.24e5))) * mm_deg:.1f} cycles/deg")


def section_extras():
    say("\n== 9. Extras for the screens and the lab")
    for lam in (450.0, 550.0, 650.0):
        n = float(np.real(MAT.index("schott_n_bk7", lam)))
        dn = float(np.real(MAT.dindex("schott_n_bk7", lam)))
        ng = n - lam * dn
        say(f"   N-BK7 at {lam:.0f} nm: n {n:.6f}, dn/dlambda {dn:.4e} /nm, group index n_g {ng:.6f}; extra delay of 8 mm of"
            f" glass over air {(ng - 1) * 8e-3 / 299792458.0 * 1e12:.2f} ps; per mm {(ng - 1) * 1e-3 / 299792458.0 * 1e12:.3f} ps")
    S0, _, _ = SYSTEMS["biconvex N-BK7 R +-100, t 8, D 50"]
    centre = 4.0
    # the picture inside f: the smallest blur behind the lens (on-axis point, full aperture and a = 10 mm)
    for a in (25.0, 10.0):
        S = [LT.Surface(S0[0].z - 0.5, math.inf, a, LT.AIR, stop=True)] + S0
        zo = centre - 60.0
        best = None
        for zsc in np.linspace(10.0, 1000.0, 199):
            H, w, _ = spot(S, LD, zo, 0.0, zsc, nr=24, na=48)
            r = np.hypot(H[:, 0], H[:, 1])
            dia = 2 * np.quantile(r, 0.95)
            if best is None or dia < best[0]:
                best = (dia, zsc)
        say(f"   picture at 60 mm (inside f), a = {a:.0f} mm: the narrowest blur behind the lens is {best[0]:.2f} mm wide (95 %"
            f" of the light) at {best[1] - centre:.0f} mm from the middle; the virtual image (paraxial) at "
            f"{LT.image_plane(S, LD, zo)[0] - centre:.1f} mm")
    # light through the iris: on-axis power ratio a = 10 vs 25 (rays, Fresnel, bulk)
    zo = centre - 3000.0
    fl = {}
    for a in (25.0, 10.0, 5.0):
        S = [LT.Surface(S0[0].z - 0.5, math.inf, a, LT.AIR, stop=True)] + S0
        H, w, D = spot(S, LD, zo, 0.0, 150.0, nr=60, na=120)
        cos_t = D[:, 2]
        fl[a] = np.sum(w * cos_t ** 4) * a * a
    say(f"   power through the iris (object at 3 m, on axis): a 10 / a 25 = {fl[10.0] / fl[25.0]:.4f}, a 5 / a 25 = {fl[5.0] / fl[25.0]:.4f}")
    # f = d d'/(d + d') with the far object
    p = LT.paraxial(S0, LD)
    for d in (1000.0, 3000.0, 5000.0):
        di = LT.image_plane(S0, LD, centre - d)[0] - centre
        say(f"   far object at {d:.0f} mm: f from d d'/(d + d') = {d * di / (d + di):.3f} mm (f {p['efl']:.3f}; "
            f"{d * di / (d + di) - p['efl']:+.3f} mm)")


def section_myopia():
    say("\n== 10. Part 4: axially longer Arizona eyes (A = 0, 587.6 nm): far point and the correcting thin lens")
    cornea = LT.Medium("cauchy", nd=1.377, vd=57.1)
    aq = LT.Medium("cauchy", nd=1.337, vd=61.3)
    lensm = LT.Medium("cauchy", nd=1.42, vd=51.9)
    vit = LT.Medium("cauchy", nd=1.336, vd=61.1)
    S = [LT.Surface(0.0, 7.8, 6.0, cornea, K=-0.25), LT.Surface(0.55, 6.5, 6.0, aq, K=-0.25),
         LT.Surface(3.52, 12.0, 5.0, lensm, K=-7.518749), LT.Surface(7.287, -5.224557, 5.0, vit, K=-1.353971)]
    ret0 = 7.287 + 16.713
    for dl in (0.0, 0.5, 1.0, 1.5):
        ret = ret0 + dl

        def err(V):
            """V: the vergence (D) at the cornea of light from a real object point 1000/|V| mm before it (V < 0)."""
            return LT.image_plane(S, LD, 1000.0 / V)[0] - ret

        Vgrid = np.linspace(-10.0, -1e-3, 4000)
        errs = np.array([err(V) for V in Vgrid])
        i = int(np.argmin(abs(errs)))
        far = Vgrid[i]
        fp_mm = 1000.0 / far
        # the thin spectacle lens 12 mm before the cornea that images infinity at the far point
        Psp = 1000.0 / (fp_mm - 12.0) if far < -0.01 else 0.0
        say(f"   eye +{dl:.1f} mm: far point {abs(fp_mm):.0f} mm before the cornea (vergence {far:+.3f} D, focus residual "
            f"{errs[i] * 1000:+.1f} um); the thin spectacle lens 12 mm before the cornea that corrects it: {Psp:+.2f} D")

if __name__ == "__main__":
    section_paraxial()
    section_exact_sa()
    section_chromatic()
    section_fresnel()
    section_lab()
    section_eye()
    section_offaxis()
    section_eye_cases()
    section_extras()
    section_myopia()
    if len(sys.argv) > 1:
        open(sys.argv[1], "w").write("\n".join(out) + "\n")
