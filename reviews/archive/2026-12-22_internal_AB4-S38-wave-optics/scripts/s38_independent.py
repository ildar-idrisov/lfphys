# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-S38: an independent reproduction of S38's README and caption numbers with this script's own formulas.

Own code throughout; from the engine only *data* are read (Knight Optical HN38's k1, k2; Rakic's aluminium index; the
CIE ybar fit for the eye's weighting), never its propagators, its Fresnel or its film code:

* slits: the Gaussian beam by its own q parameter; the field on the screen by the exact 2-D Rayleigh-Sommerfeld
  integral (kernel (i k z / 2R) H1(kR), scipy's Hankel function) with this script's own Gauss-Legendre panels, and by
  the paraxial Fresnel integral; maxima found on a dense grid and refined; «seen» = 1 % height and 1 % rise above the
  minima beside it (also 0.3 % and 3 %, the band the world does not state); the Lab ways' wavelengths;
* the power through the slits by erf (closed form);
* gratings: the grating equation, the plate's offset, the back face's Fresnel transmission written out, N-BK7 by
  SCHOTT's Sellmeier coefficients, the thin-grating values (Bessel / sinc), and an own TE (s) RCWA for the one-layer
  lamellar profiles (Moharam et al. 1995's formulation, one layer, direct solve);
* soap film: water by the IAPWS R9-97 formula written out here, Airy's closed form, chromaticity;
* polarisers: Mueller matrices of linear diattenuators (not Jones), the lamp a Planck black body written out here.

Usage: python3 s38_independent.py [--out FILE] [--quick]
"""

import argparse
import json
import math
import sys

import numpy as np
from scipy.special import erf, hankel1, jv

LAM_HENE = 632.81646e-9
LAM_DIODE = 635e-9
Z1 = 0.20
B_SLIT = 0.20e-3


# ---------------------------------------------------------------------------------------------------------- the beams
def q_at(w0, lam, z):
    zr = math.pi * w0 * w0 / lam
    return z - 1j * zr, zr


def gauss_field(x, w0, lam, z):
    """exp(i k x^2 / 2q) * sqrt(q0/q), q = z - i zR (field factor along one axis)."""
    q, zr = q_at(w0, lam, z)
    k = 2 * math.pi / lam
    return np.sqrt((-1j * zr) / q) * np.exp(1j * k * np.asarray(x) ** 2 / (2 * q))


def w_of_z(w0, lam, z):
    zr = math.pi * w0 * w0 / lam
    return w0 * math.sqrt(1 + (z / zr) ** 2)


def frac_through(w, edges):
    """The fraction of a Gaussian beam's power (intensity exp(-2x^2/w^2)) inside the slits."""
    return sum(0.5 * (erf(math.sqrt(2) * b / w) - erf(math.sqrt(2) * a / w)) for a, b in edges)


def edges_of(N, g):
    c = (np.arange(N) - (N - 1) / 2) * g
    return [(float(ci - B_SLIT / 2), float(ci + B_SLIT / 2)) for ci in c]


# ------------------------------------------------------------------------------------------- the slits: RS and Fresnel
GLn, GLw = np.polynomial.legendre.leggauss(40)


def field_on_screen(xs, edges, w0, lam, L, method="rs"):
    k = 2 * math.pi / lam
    xs = np.asarray(xs, float)
    U = np.zeros(xs.size, complex)
    for a, b in edges:
        # panels: at most ~8 rad of phase per panel (screen angle and beam curvature)
        xm = float(np.max(np.abs(xs))) + max(abs(a), abs(b))
        ph = k * (b - a) * (xm / L + max(abs(a), abs(b)) / Z1) + 1
        P = max(2, int(math.ceil(ph / 8.0)))
        e = np.linspace(a, b, P + 1)
        h, mid = 0.5 * np.diff(e), 0.5 * (e[1:] + e[:-1])
        xp = (mid[:, None] + h[:, None] * GLn[None, :]).ravel()
        wp = (h[:, None] * GLw[None, :]).ravel()
        f = gauss_field(xp, w0, lam, Z1) * wp
        for s in range(0, xs.size, 2000):
            xx = xs[s:s + 2000]
            if method == "rs":
                R = np.hypot(xx[:, None] - xp[None, :], L)
                K = 0.5j * k * L * hankel1(1, k * R) / R
            else:  # paraxial Fresnel, 2-D: sqrt(k/(2 pi i L))... normalised below by the same kernel's free beam
                K = np.sqrt(k / (2j * math.pi * L)) * np.exp(1j * k * (xx[:, None] - xp[None, :]) ** 2 / (2 * L))
            U[s:s + 2000] += K @ f
    return U


def free_centre(w0, lam, L, method="rs"):
    wd = w_of_z(w0, lam, Z1)
    return field_on_screen(np.array([0.0]), [(-12 * wd, 12 * wd)], w0, lam, L, method)[0]


def maxima(xs, I):
    """Local maxima of a sampled curve with their heights and the rise above the minima on both sides (the lower of
    the two rises: «rises as much above the dark beside it»), and scipy-style prominence for comparison."""
    out = []
    n = I.size
    pk = [i for i in range(1, n - 1) if I[i] > I[i - 1] and I[i] >= I[i + 1]]
    for j, i in enumerate(pk):
        lo = pk[j - 1] if j > 0 else 0
        hi = pk[j + 1] if j + 1 < len(pk) else n - 1
        ml, mr = I[lo:i + 1].min(), I[i:hi + 1].min()
        out.append((xs[i], I[i], I[i] - max(ml, mr), i))
    return out


def refine(fun, x0, dx):
    """Golden-section refinement of a maximum of fun around x0 (+-dx)."""
    a, b = x0 - dx, x0 + dx
    gr = (math.sqrt(5) - 1) / 2
    c, d = b - gr * (b - a), a + gr * (b - a)
    fc, fd = fun(c), fun(d)
    for _ in range(40):
        if fc > fd:
            b, d, fd = d, c, fc
            c = b - gr * (b - a)
            fc = fun(c)
        else:
            a, c, fc = c, d, fd
            d = a + gr * (b - a)
            fd = fun(d)
    xm = 0.5 * (a + b)
    return xm, fun(xm)


def slit_case(laser, N, g, L, method="rs", npts=8001, seens=(0.003, 0.01, 0.03)):
    lam, w0 = (LAM_HENE, 0.24e-3) if laser == "he_ne" else (LAM_DIODE, 1.0e-3)
    edges = edges_of(N, g)
    half = math.ceil(3e3 * lam * L / B_SLIT) / 1e3
    xs = np.linspace(-half, half, npts)
    I0 = abs(free_centre(w0, lam, L, method)) ** 2
    I = np.abs(field_on_screen(xs, edges, w0, lam, L, method)) ** 2 / I0
    fun = lambda x: float(abs(field_on_screen(np.array([x]), edges, w0, lam, L, method)[0]) ** 2 / I0)  # noqa: E731
    mx = maxima(xs, I)
    peak = max(m[1] for m in mx)
    dx = xs[1] - xs[0]
    # refine every maximum on the right half that reaches 0.1 % of the brightest
    ref = []
    for x, h, rise, i in mx:
        if x > 1e-7 and h >= 1e-3 * peak:
            xr, hr = refine(fun, x, dx)
            ref.append((xr, hr, rise))
    wref = lam * L / g
    near = [m for m in ref if 0.5 * wref <= m[0] <= 1.5 * wref]
    x1 = max(near, key=lambda m: m[1])[0] if near else None
    res = {"laser": laser, "N": N, "g_mm": g * 1e3, "L": L, "half_mm": half * 1e3, "peak_pct": 100 * peak,
           "w_ref_mm": wref * 1e3, "x1_mm": None if x1 is None else x1 * 1e3,
           "x1_inside_pct": None if x1 is None else 100 * (1 - x1 / wref),
           "w_diaphragm_mm": 1e3 * w_of_z(w0, lam, Z1), "frac_pct": 100 * frac_through(w_of_z(w0, lam, Z1), edges)}
    for s in seens:
        seen = [m for m in ref if m[1] >= s * peak and m[2] >= s * peak]
        if not seen:
            res[f"seen_{s}"] = None
            continue
        xf, xl, n = seen[0][0], seen[-1][0], len(seen)
        res[f"seen_{s}"] = {"n": n, "x_first_mm": 1e3 * xf, "x_last_mm": 1e3 * xl,
                            "orders": [round(m[0] / wref, 2) for m in seen],
                            "lam_first_pct": 100 * (xf * g / L / lam - 1),
                            "lam_last_pct": 100 * (xl / n * g / L / lam - 1)}
    res["all_maxima_right"] = [(round(1e3 * m[0], 4), round(100 * m[1] / peak, 4), round(100 * m[2] / peak, 4))
                               for m in ref]
    return res


# --------------------------------------------------------------------------------------------------------- materials
def n_bk7(lam_nm):
    l2 = (lam_nm / 1000.0) ** 2
    B = (1.03961212, 0.231792344, 1.01046945)
    C = (0.00600069867, 0.0200179144, 103.560653)
    return math.sqrt(1 + sum(b * l2 / (l2 - c) for b, c in zip(B, C)))


def n_water_iapws(lam_nm, t_c=20.0, rho=998.2067):
    """IAPWS R9-97 (written out here)."""
    a = (0.244257733, 9.74634476e-3, -3.73234996e-3, 2.68678472e-4, 1.58920570e-3, 2.45934259e-3, 0.900704920,
         -1.66626219e-2)
    luv, lir = 0.2292020, 5.432937
    Tb, rb, lb = (t_c + 273.15) / 273.15, rho / 1000.0, lam_nm / 589.0
    rhs = rb * (a[0] + a[1] * rb + a[2] * Tb + a[3] * lb * lb * Tb + a[4] / lb ** 2 + a[5] / (lb ** 2 - luv ** 2)
                + a[6] / (lb ** 2 - lir ** 2) + a[7] * rb ** 2)
    return math.sqrt((1 + 2 * rhs) / (1 - rhs))


def fresnel_RT(n1, n2, th1):
    s1 = math.sin(th1)
    s2 = n1 * s1 / n2
    if abs(s2) >= 1:
        return None
    c1, c2 = math.cos(th1), math.sqrt(1 - s2 * s2)
    rs = (n1 * c1 - n2 * c2) / (n1 * c1 + n2 * c2)
    rp = (n2 * c1 - n1 * c2) / (n2 * c1 + n1 * c2)
    return rs * rs, rp * rp


def planck(lam_nm, T):
    lam = lam_nm * 1e-9
    h, c, kB = 6.62607015e-34, 299792458.0, 1.380649e-23
    return 2 * h * c * c / lam ** 5 / (np.exp(h * c / (lam * kB * T)) - 1)


# ------------------------------------------------------------------------------------------------- gratings (own TE RCWA)
def rcwa_te_lamellar(d, lam, h, f, eps_ridge, eps_groove, n_in, n_out, M):
    """TE (E along the grooves) one-layer lamellar grating at normal incidence, orders -M..M; returns {m: (R, T)}.
    Moharam et al.'s exp(+j w t) convention: an absorbing permittivity has a negative imaginary part."""
    m = np.arange(-M, M + 1)
    nn = m.size
    kx = -m * lam / d + 0j
    hh = np.arange(-2 * M, 2 * M + 1)
    eh = np.where(hh == 0, eps_ridge * f + eps_groove * (1 - f),
                  (eps_ridge - eps_groove) * np.sin(np.pi * hh * f) / (np.pi * np.where(hh == 0, 1, hh)))
    E = np.array([[eh[(i - j) + 2 * M] for j in range(nn)] for i in range(nn)], complex)
    A = np.diag(kx * kx) - E
    ev, W = np.linalg.eig(A)
    q = np.sqrt(ev + 0j)
    q = np.where(q.real < 0, -q, q)
    V = W * q[None, :]
    k0 = 2 * np.pi / lam
    X = np.diag(np.exp(-k0 * q * h))
    kz1 = np.sqrt(n_in ** 2 - kx * kx + 0j)
    kz1 = np.where(kz1.imag > 0, -kz1, kz1)   # Moharam's branch: Im <= 0 (exp(-j...) convention)
    kz2 = np.sqrt(complex(n_out) ** 2 - kx * kx + 0j)
    kz2 = np.where(kz2.imag > 0, -kz2, kz2)
    Y1, Y2 = np.diag(kz1), np.diag(kz2)
    I = np.eye(nn)
    Z = np.zeros((nn, nn))
    d0 = (m == 0).astype(complex)
    # unknowns [R, c+, c-, T]
    top = np.block([[I, -W, -W @ X, Z], [-1j * Y1, -V, V @ X, Z]])
    bot = np.block([[Z, W @ X, W, -I], [Z, V @ X, -V, -1j * Y2]])
    Mx = np.vstack([top, bot])
    rhs = np.concatenate([-d0, -1j * n_in * d0, np.zeros(2 * nn)])
    sol = np.linalg.solve(Mx, rhs)
    R, T = sol[:nn], sol[3 * nn:]
    DR = np.abs(R) ** 2 * (kz1 / n_in).real
    DT = np.abs(T) ** 2 * (kz2 / n_in).real
    return {int(mm): (float(DR[i]), float(DT[i])) for i, mm in enumerate(m)}, float(DR.sum() + DT.sum())


# --------------------------------------------------------------------------------------------- polarisers (Mueller)
def mueller_diattenuator(k1, k2, theta):
    c, s = math.cos(2 * theta), math.sin(2 * theta)
    a, b, r = (k1 + k2) / 2, (k1 - k2) / 2, math.sqrt(k1 * k2)
    return np.array([[a, b * c, b * s, 0], [b * c, a * c * c + r * s * s, (a - r) * c * s, 0],
                     [b * s, (a - r) * c * s, a * s * s + r * c * c, 0], [0, 0, 0, r]])


def mueller_reflect(Rs, Rp):
    """Reflection; the frame's axis 0 is s (vertical: plane of incidence horizontal)."""
    a, b, r = (Rs + Rp) / 2, (Rs - Rp) / 2, math.sqrt(Rs * Rp)
    return np.array([[a, b, 0, 0], [b, a, 0, 0], [0, 0, r, 0], [0, 0, 0, r]])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="s38_independent.json", help="the JSON output")
    ap.add_argument("--quick", action="store_true", help="only the closed forms (no slit integrals, no RCWA)")
    a = ap.parse_args()
    out = {}

    # --- beams
    w_he = w_of_z(0.24e-3, LAM_HENE, Z1)
    out["beam"] = {"he_ne_w_diaphragm_mm": 1e3 * w_he,
                   "he_ne_div_tem00_mrad": 1e3 * 2 * LAM_HENE / (math.pi * 0.24e-3),
                   "diode_div_ratio": 0.5e-3 / (2 * LAM_DIODE / (math.pi * 1.0e-3)),
                   "diode_w_diaphragm_mm": 1e3 * w_of_z(1.0e-3, LAM_DIODE, Z1),
                   "frac_he_ne_g100_pct": 100 * frac_through(w_he, edges_of(2, 1.0e-3)),
                   "frac_diode_g100_pct": 100 * frac_through(w_of_z(1.0e-3, LAM_DIODE, Z1), edges_of(2, 1.0e-3))}

    # --- gratings: geometry, back face, thin values
    g = {}
    t = 1e-3
    for name, dum in (("g100", 10.0), ("g300", 10 / 3), ("g600", 10 / 6), ("ld_46998", 125.0)):
        lam_nm = LAM_HENE * 1e9
        s = lam_nm / 1000 / dum
        th = math.asin(s)
        ng = n_bk7(lam_nm)
        thg = math.asin(s / ng)
        x1 = t * math.tan(thg) + (1.0 - t) * math.tan(th)
        lam_xl = dum * 1000 * x1 / 1.0
        lam_sin = dum * 1000 * x1 / math.hypot(x1, 1.0)
        lam_rider = dum * 1000 * x1 / math.hypot(x1, 1.015)
        Rs, Rp = fresnel_RT(ng, 1.0, thg)
        g[name] = {"th1_deg": math.degrees(th), "x1_mm_at_1m": 1e3 * x1, "xl_pct": 100 * (lam_xl / lam_nm - 1),
                   "sin_pct": 100 * (lam_sin / lam_nm - 1), "rider_pct": 100 * (lam_rider / lam_nm - 1),
                   "inv_cos_minus_1_pct": 100 * (1 / math.cos(th) - 1), "Ts_back": 1 - Rs, "Tp_back": 1 - Rp,
                   "trapped_orders": [m for m in range(1, 9) if m * s >= 1 and m * s / ng < 1]}
    # the 640 nm diode on 600/mm: what the student finds, and 635 nm against it
    s = 0.640 / (10 / 6)
    th, thg = math.asin(s), math.asin(s / n_bk7(640.0))
    x1 = t * math.tan(thg) + (1.0 - t) * math.tan(th)
    lam_meas = 10 / 6 * 1000 * x1 / math.hypot(x1, 1.0)
    g["diode640_g600"] = {"lam_measured_nm": lam_meas, "nominal_off_pct": 100 * (635.0 / lam_meas - 1),
                          "true_off_pct": 100 * (635.0 / 640.0 - 1)}
    # the lamp's first order on 600/mm at 1 m, 400 to 700 nm
    def xpos(lam_nm, dum, m=1):
        s = m * lam_nm / 1000 / dum
        th, thg = math.asin(s), math.asin(s / n_bk7(lam_nm))
        return t * math.tan(thg) + (1.0 - t) * math.tan(th)
    g["g600_first_order_spread_mm"] = 1e3 * (xpos(700, 10 / 6) - xpos(400, 10 / 6))
    g["overlap_2_3"] = {nm: {"x2_700": xpos(700, d, 2), "x3_400": xpos(400, d, 3)} for nm, d in
                        (("g100", 10.0), ("g300", 10 / 3), ("g600", 10 / 6))}
    n0 = n_bk7(632.8)
    hs = 1.841 * 632.8 / (math.pi * (n0 - 1))
    hl = 632.8 / (2 * (n0 - 1))
    g["depths_nm"] = {"sine": hs, "steps": hl}
    g["thin"] = {"sine_T1": jv(1, 1.841) ** 2, "sine_T0": jv(0, 1.841) ** 2, "steps_T1": (2 / math.pi) ** 2,
                 "lines_T0": 0.25, "lines_T1": 1 / math.pi ** 2}
    out["gratings"] = g

    # --- the soap film
    film = {}
    for lam in (450.0, 550.0, 589.0, 650.0):
        film[f"n_water_{lam:g}"] = n_water_iapws(lam)
    for dnm in (5.0, 100.0, 200.0):
        n = n_water_iapws(550.0)
        r = (1 - n) / (1 + n)
        e = np.exp(2j * 2 * math.pi * n * dnm / 550.0)
        film[f"R550_{dnm:g}nm_pct"] = 100 * abs((r - r * e) / (1 - r * r * e)) ** 2
    out["film"] = film

    # --- polarisers (Mueller), data k1, k2 from the engine's table
    try:
        sys.path.insert(0, "/lf/lfphys")
        from lfphys.core import data_optics as DO
        from lfphys.tools import colour
        lam = np.arange(400.0, 760.0 + 0.5, 2.0)
        k1, k2 = (np.asarray(v, float) for v in DO.polariser_principal("knight_hn38r", lam))
        wy = planck(lam, 2856.0) * colour.cmf(lam, "y")
        wy = wy / wy.sum()
        unpol = np.array([1.0, 0, 0, 0])
        r = 100.0
        laser = np.array([1.0, (r - 1) / (r + 1), 0, 0])     # axis 0 vertical
        def meter(src, chain, which):
            if which == "laser":
                i = int(np.argmin(np.abs(lam - 635.0)))
                kk1, kk2 = DO.polariser_principal("knight_hn38r", np.array([635.0]))
                S = src
                for el in chain(float(kk1[0]), float(kk2[0]), 635.0):
                    S = el @ S
                return S[0]
            tot = 0.0
            for i, l in enumerate(lam):
                S = src
                for el in chain(k1[i], k2[i], l):
                    S = el @ S
                tot += wy[i] * S[0]
            return tot
        P = mueller_diattenuator
        two = lambda a: (lambda x1, x2, l: [P(x1, x2, 0.0), P(x1, x2, math.radians(a))])  # noqa: E731
        three = lambda a: (lambda x1, x2, l: [P(x1, x2, 0.0), P(x1, x2, math.radians(45)),  # noqa: E731
                                               P(x1, x2, math.radians(a))])
        pol = {"lamp_par_pct": 100 * meter(unpol, two(0), "lamp"), "lamp_crossed_pct": 100 * meter(unpol, two(90), "lamp"),
               "lamp_three_pct": 100 * meter(unpol, three(90), "lamp"),
               "laser_crossed_pct": 100 * meter(laser, two(90), "laser"),
               "laser_three_pct": 100 * meter(laser, three(90), "laser"),
               "laser_ideal_three_pct": 100 * (r / (r + 1)) * 0.25,
               "laser_analyser_only_min_pct": 100 * (1 / (r + 1)),
               "k1_635": float(DO.polariser_principal("knight_hn38r", np.array([635.0]))[0][0]),
               "k2_635": float(DO.polariser_principal("knight_hn38r", np.array([635.0]))[1][0])}
        # the plate at 50 deg, the lamp, an ideal analyser across s (horizontal)
        def plate(deg):
            def ch(x1, x2, l):
                n = n_bk7(l)
                th = math.atan(n) if deg is None else math.radians(deg)
                Rs, Rp = fresnel_RT(1.0, n, th)
                return [mueller_reflect(Rs, Rp), P(1.0, 0.0, math.radians(90))]
            return ch
        pol["fifty_ideal_across_pct"] = 100 * meter(unpol, plate(50.0), "lamp")
        pol["brewster_ideal_across_pct"] = 100 * meter(unpol, plate(None), "lamp")
        pol["brewster_deg_550"] = math.degrees(math.atan(n_bk7(550.0)))
        out["polar"] = pol
        out["al_index_632"] = None
        from lfphys.core.optics import materials as Mt
        nal = complex(Mt.index("al_rakic", 632.8))
        out["al_index_632"] = [nal.real, nal.imag]
    except Exception as e:  # pragma: no cover
        out["polar_error"] = repr(e)
        nal = None

    if not a.quick:
        # --- own TE RCWA of the one-layer lamellar profiles at 632.8 nm (s light, in the glass)
        rc = {}
        ng = n_bk7(632.8)
        for name, dum in (("g600", 10 / 6), ("g300", 10 / 3), ("g100", 10.0)):
            res, tot = rcwa_te_lamellar(dum, 0.6328, hl / 1000, 0.5, ng ** 2, 1.0, 1.0, ng, 60)
            rc[f"steps_{name}"] = {"T0": res[0][1], "T1": res[1][1], "T3": res[3][1], "sum": tot}
            if nal is not None:
                for M in (40, 80, 160):
                    res, tot = rcwa_te_lamellar(dum, 0.6328, 0.1, 0.5, np.conj(nal ** 2), 1.0, 1.0, ng, M)   # exp(+jwt): eps'' < 0
                    rc[f"lines_{name}_M{M}"] = {"T0": res[0][1], "T1": res[1][1], "T2": res[2][1], "sum": tot}
        out["rcwa_te"] = rc

        # --- slits: the diode and the He-Ne on 469 85 at 1 m (RS), one case by Fresnel too, 40 slits at 1 and 2 m
        sl = {}
        for laser in ("diode", "he_ne"):
            for gmm in (0.25, 0.50, 0.75, 1.00):
                sl[f"{laser}_g{gmm:.2f}_L1"] = slit_case(laser, 2, gmm * 1e-3, 1.0)
        sl["diode_g1.00_L1_fresnel"] = slit_case("diode", 2, 1.00e-3, 1.0, method="fresnel")
        for L in (1.0, 1.5, 2.0):
            for gmm in (0.25, 0.50, 0.75, 1.00):
                if L != 1.0:
                    sl[f"diode_g{gmm:.2f}_L{L:g}"] = slit_case("diode", 2, gmm * 1e-3, L, npts=6001)
        for L in (1.0, 2.0):
            r = slit_case("diode", 40, 0.25e-3, L, npts=20001, seens=(0.01,))
            th = math.asin(LAM_DIODE / 0.25e-3)
            r["x1_vs_grating_eq_pct"] = 100 * (r["x1_mm"] / (1e3 * L * math.tan(th)) - 1)
            r.pop("all_maxima_right")
            sl[f"diode_N40_L{L:g}"] = r
        out["slits"] = sl

    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, default=float)
    print(json.dumps(out, indent=1, default=float)[:20000])


if __name__ == "__main__":
    main()
