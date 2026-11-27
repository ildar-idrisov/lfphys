# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The reflection of a finite Gaussian beam at a planar structure: the spatial and angular Goos–Hänchen (GH) and
Imbert–Fedorov (IF) shifts of its centroid, computed by the vectorial angular spectrum, with the first-order closed
forms of Artmann and of Aiello & Woerdman as references (time factor e^{-i omega t}, as ``interfaces``).

**Frames** (the axes of ``interfaces``: z the normal into the structure, x along the surface in the plane of
incidence, y = z x x). The incident beam's frame, its waist on the surface at the origin:
x_i = (cos theta0, 0, -sin theta0), y_i = y, z_i = (sin theta0, 0, cos theta0); the reflected beam's frame (the
specular reflection of the central wave): x_r = (-cos theta0, 0, -sin theta0), y_r = y, z_r = (sin theta0, 0,
-cos theta0). Both are right-handed and are the frames of Aiello & Woerdman (Opt. Lett. 33, 1437 (2008), their Fig.
1); x_i and x_r are the incident and the reflected p vectors of ``interfaces``, so a Jones vector (E_p, E_s) of
``interfaces.field_jones`` is their (f_P, f_S) and the engine's r_p (Born & Wolf's sign) is their r_P. A forward
GH shift (along +x on the surface) is a negative x_r: ``reflect`` returns x_r, y_r in this frame and gh = -x_r
(the beam-perpendicular forward shift, Artmann's D), gh_surface = gh / cos theta0 (along the surface) and the IF
shift y_r. The helicity of a Jones vector is sigma = 2 Im(E_p^* E_s) / |E|^2 (Bliokh & Aiello's sigma-bar): J = (1,
i)/sqrt 2 has sigma = +1, which is S3 = -1, left-handed, in the Stokes convention of ``polarization`` (Shurcliff's).

**The beam** (``gaussian_spectrum``): the field at the waist plane is the superposition
E(r) = (2 pi)^-2 int E~(kappa) exp(i (kappa . r_t + kappa_z z_i)) d^2 kappa of plane waves with the transverse wave
vector kappa = (kappa_x, kappa_y) in the incident frame, kappa_z = sqrt(k^2 - kappa^2), k = 2 pi Re(n_in) / lam,
E~ = pi w0^2 exp(-kappa^2 w0^2 / 4) (f_P x_i + f_S y_i - z_i (f_P kappa_x + f_S kappa_y) / kappa_z): the transverse
part a Gaussian of waist w0 with the polarisation f, the longitudinal part what makes every component exactly
transverse (k . E~ = 0). To first order in kappa / k this is Aiello & Woerdman's eq. (70) at Z_i = 0.

**The reflection** (``reflect``): every plane-wave component meets the surface at its own angle theta = arccos(k^ . z)
in its own plane of incidence (s = z x k_t / |k_t|, p = s x k^, the reflected p' = s x k^' with k^' the mirrored
k^) and is reflected with that angle's r_s and r_p of the whole structure (``interfaces.stack``'s transfer matrices,
evaluated for all components at once by ``reflection_coefficients``: coatings, metals and an absorbing incidence
medium as for plane waves): E~' = r_s (E~ . s) s + r_p (E~ . p) p'. A reflected component's transverse wave vector in
the reflected frame is (u, v) = (-kappa_x, kappa_y) and its kappa_z the incident one's; the reflected beam at the plane
z_r (z_r = 0 through the reflection point) has the spectrum E~' exp(i kappa_z z_r). Its centroid is taken of the energy
flux through that plane, S . z_r = Re(E x H^*) . z_r / 2 with Z0 H~' = Re(n_in) k^' x E~' (Aiello & Woerdman's eq.
(100), the flux through a surface perpendicular to z_r), and also of the transverse field |E_x|^2 + |E_y|^2 (Bliokh &
Aiello's centroid, J. Opt. 15, 014001 (2013), eq. (3.16)); the two differ by (1/k) O((k w0)^-4) (measured: each
doubling of w0 divides the difference by 16; at k w0 = 300 it is 1.2e-7 / k at 45 degrees, 1.4e-5 / k at 42 degrees for
p light; tests). The reflected power fraction R is the ratio of the energy fluxes of the reflected and the incident
beams, int kappa_z |E~'|^2 / int kappa_z |E~|^2 (the flux of a superposition of propagating plane waves through any
plane the whole beam crosses).

**Numerics** (``reflect``). The centroid is an exact moment of the spectrum, x E(x) <-> i dE~/du:
<x_r> = -int Im(E~'^* . dE~'/du) / int |E~'|^2 over the transverse components (and the corresponding Poynting form),
with dE~'/du = sum_A [r_A'(theta) dtheta/du V_A + r_A dV_A/du] (V_s = (E~ . s) s, V_p = (E~ . p) p'): r' exact (the
characteristic matrices differentiated in theta, as ``dlog_r``), the smooth geometry by a 4th-order central difference
(step 2e-3 / w0, error ~1e-11); the propagation to z_r adds -i u z_r / kappa_z. The integral runs over |u|, |v| <=
span 2 / w0 (span = 6: the Gaussian amplitude 2e-16 at the edge): rows in v by the trapezoid rule (the integrands
decay as Gaussians), along u Gauss-Legendre panels of width 2 / w0. Where the exit medium's critical angle crosses the
band, r has a square-root kink along the curve |k^_t| = n_exit / n_in and r' an integrable 1/sqrt singularity: the
panels are split there and mapped by u = u_c +- W t^2, which makes both smooth in t, so the rule converges
exponentially (n_kappa = 64 rows and 24 nodes per panel give the centroid to ~1e-9 nm; ``quad_error`` is the change
from half of each). A grid sum of the field (``reflected_image``: FFT, n x n points, the window pi n w0 / (2 span)
wide, x_j = (j - n//2) d as ``angular_spectrum``) is the second method without derivatives: where r is smooth it
equals the quadrature to round-off; across the kink the reflected field has a tail decaying as |x|^-3/2 and the
periodic window's aliasing makes the grid's centroid converge only as about 1/n (at 65 536 points along u it reached
the quadrature to 1e-5; tests).

**The closed forms.** ``dlog_r``: d ln r / d theta of ``interfaces.stack`` exactly, by forward-mode differentiation of
the same characteristic matrices in theta at a fixed wavelength (k_x / k0 = Re(n_in) sin theta; as
``interfaces.group_delay`` does in the wavelength). A complex step is not used: r is complex-valued, and the
complex-step derivative needs a real-valued function. ``artmann_shift``: the beam-perpendicular GH shift at total
reflection at a single interface, k1 D_s = 2 sin theta / sqrt(sin^2 theta - n^2), k1 D_p = k1 D_s n^2 / ((1 + n^2)
sin^2 theta - n^2), n = n2 / n1 (D = -(1/k1) d phi / d theta of the engine's r; Artmann, Ann. Phys. 2, 87 (1948), not
read: derived here from the Fresnel phases and tested against ``dlog_r``). ``aiello_woerdman_shift``: eqs. (GH) and
(IF) of Aiello & Woerdman (2008), in units of 1/k: <X_r> = (phi_P R_P^2 a_P^2 + phi_S R_S^2 a_S^2) / Q^2 - (Z_r /
Lambda) (rho_P R_P^2 a_P^2 + rho_S R_S^2 a_S^2) / Q^2, <Y_r> = -(a_P a_S cot theta / Q^2) {[(R_P^2 + R_S^2) sin eta
+ 2 R_P R_S sin(eta - phi_P + phi_S)] - (Z_r / Lambda)(R_P^2 - R_S^2) cos eta}, Q^2 = R_P^2 a_P^2 + R_S^2 a_S^2, with
r_A = R_A exp(i phi_A), f_P = a_P, f_S = a_S exp(i eta) (up to a common phase), rho_A + i phi_A = d ln r_A / d theta,
Lambda = k L, L = k w0^2 / 2 the Rayleigh range; at total reflection they are Bliokh & Aiello's (3.19), (3.20) and in
partial reflection their (3.17), (3.18) (tests). First order in 1/(k w0): ``aiello_woerdman_shift`` returns the
expansion parameter eps = max_A (|r_A'| a_A / Q, |r_A''| / |r_A'|) / (k w0) over the polarisations present (r' =
dr/d theta; 1/(k w0) is the beam's angular spread): the first-order term of a component against the zeroth order of
the whole beam, and the second against the first. ``applies`` = eps < 0.05; the closed forms' relative error was
measured as about 1.5 eps^2 (tests). They diverge at the critical angle (r' ~ (theta - theta_c)^-1/2) and, for light
near p, at Brewster's angle (r_p -> 0), where the finite beam's shifts stay finite.

``curved_face_abcd``: the ray matrices of refraction at the D-shaped block's cylindrical face for a beam entering
along a radius, tangential (in the plane of incidence, the face's radius) and sagittal (along the cylinder's axis,
a flat face): the exact Jacobian of the ray map at the central ray; with a Gaussian beam's q parameter (q' = (A q +
B) / (C q + D), Kogelnik) it gives the paraxial focusing, astigmatic because the face is a cylinder.
"""

from __future__ import annotations

import math

import numpy as np

from lfphys.codes import coded
from lfphys.i18n import T
from . import interfaces as IF

ABOUT = {
    "layer": "core", "kind": "exact solution",
    "title": T("Reflection of a finite Gaussian beam: the Goos–Hänchen and Imbert–Fedorov shifts"),
    "statement": T("The reflection of a finite Gaussian beam: its spatial and angular Goos–Hänchen and "
                   "Imbert–Fedorov shifts by the vectorial angular spectrum (every plane-wave component reflected "
                   "with its own r_s and r_p in its own plane of incidence), with the closed forms of Artmann and of "
                   "Aiello and Woerdman as references; the reflected power, the reflected beam's intensity at a "
                   "plane; the ray matrices of a cylindrical face for the beam's focusing."),
    "validity": T("homogeneous isotropic linear media, flat interfaces, a monochromatic beam with a Gaussian "
                  "transverse profile at its waist on the surface (k w0 ≥ 30); the numerical error stated by each "
                  "result; the closed forms to first order in 1/(k w0), not near the critical angle or, for light "
                  "near p, near Brewster's angle; the ray matrices: paraxial"),
    "basis": ["Aiello & Woerdman, Opt. Lett. 33, 1437 (2008), arXiv:0804.1895, eqs. (70), (GH), (IF), (100)",
              "Bliokh & Aiello, J. Opt. 15, 014001 (2013), arXiv:1210.8236, eqs. (3.14)–(3.20)",
              T("Artmann, Ann. Phys. 2, 87 (1948): the closed form derived here from the Fresnel phases"),
              "Kogelnik & Li, Appl. Opt. 5, 1550 (1966)"],
    "conflicts": [T("near the critical angle the measured IF shifts reported in the literature are about 1.5 times "
                    "the Schilling formula (Bliokh & Aiello 2013): not resolved by theory"),
                  T("the beam's centroid depends on its definition: the energy flux through a plane perpendicular "
                    "to the beam (Aiello & Woerdman) or the transverse field (Bliokh & Aiello); both are computed, "
                    "and they differ by (1/k)·O((k w0)⁻⁴)")],
}

MIN_KW0 = 30.0  # below it the beam is not paraxial enough to be called a Gaussian of waist w0 (its corrections 1e-3)
_EPS = 2.220446049250313e-16


# --- frames ---------------------------------------------------------------------------------------------------------
def frames(theta0: float) -> dict:
    """The unit vectors (in the axes of ``interfaces``) of the incident beam's frame x_i, y_i, z_i and of the reflected
    beam's frame x_r, y_r, z_r (module docstring; Aiello & Woerdman's frames)."""
    c, s = math.cos(theta0), math.sin(theta0)
    return {"x_i": np.array([c, 0.0, -s]), "y_i": np.array([0.0, 1.0, 0.0]), "z_i": np.array([s, 0.0, c]),
            "x_r": np.array([-c, 0.0, -s]), "y_r": np.array([0.0, 1.0, 0.0]), "z_r": np.array([s, 0.0, -c])}


def _jones(jones):
    f = np.asarray(jones, complex).reshape(2)
    nrm = math.sqrt(float(np.sum(np.abs(f) ** 2)))
    if not (nrm > 0 and math.isfinite(nrm)):
        raise ValueError(T("the Jones vector (E_p, E_s) must be finite and not zero"))
    return f / nrm


def helicity(jones) -> float:
    """sigma = 2 Im(E_p^* E_s) / |E|^2 (Bliokh & Aiello's sigma-bar; +1 for (1, i)/sqrt 2, module docstring)."""
    f = _jones(jones)
    return float(2 * (np.conj(f[0]) * f[1]).imag)


# --- the beam -------------------------------------------------------------------------------------------------------
def gaussian_spectrum(w0: float, k: float, jones, kappa_x, kappa_y):
    """The vector angular spectrum E~(kappa) of a Gaussian beam with its waist (w0) in the plane z_i = 0, wave number k,
    Jones vector jones = (f_P, f_S) (normalised here), at the transverse wave vectors (kappa_x, kappa_y) (arrays,
    broadcast; |kappa| < k): components along (x_i, y_i, z_i), shape broadcast + (3,). E~ = pi w0^2 exp(-kappa^2
    w0^2 / 4) (f_P, f_S, -(f_P kappa_x + f_S kappa_y) / kappa_z), so that the transverse field at the waist is
    f exp(-r^2 / w0^2) and every component is transverse (module docstring)."""
    f = _jones(jones)
    kx, ky = np.broadcast_arrays(np.asarray(kappa_x, float), np.asarray(kappa_y, float))
    k2 = kx * kx + ky * ky
    if np.any(k2 >= k * k):
        raise ValueError(T("a component of the beam's spectrum is not a propagating wave (|κ| ≥ k)"))
    kz = np.sqrt(k * k - k2)
    g = math.pi * w0 * w0 * np.exp(-k2 * w0 * w0 / 4)
    out = np.empty(kx.shape + (3,), complex)
    out[..., 0] = f[0] * g
    out[..., 1] = f[1] * g
    out[..., 2] = -(f[0] * kx + f[1] * ky) / kz * g
    return out


# --- r for many angles at once, and d ln r / d theta -----------------------------------------------------------------
def _backward(q):
    """``interfaces._backward`` for arrays: the backward root of (n cos theta)^2 (to be negated)."""
    big = np.abs(q.imag) > 8 * _EPS * np.abs(q)
    return np.where(big, q.imag < 0, q.real < 0)


def _cosines(ns, theta):
    """``interfaces._cosines`` for an array of angles: k_x / k0 = Re(n_in) sin theta, every medium's cos theta on the
    forward branch, the incidence medium's own cosine without cancellation."""
    n0 = ns[0]
    s0 = n0.real * np.sin(theta)
    if n0.imag == 0:
        c0 = np.cos(theta).astype(complex)
    else:
        a, kk = n0.real, n0.imag
        q0 = np.sqrt(((a * np.cos(theta)) ** 2 - kk * kk) + 2j * a * kk)
        c0 = np.where(_backward(q0), -q0, q0) / n0
    cos = []
    for n in ns:
        if n == n0:
            cos.append(c0)
            continue
        c = np.sqrt(1 - (s0 / n) ** 2 + 0j)
        cos.append(np.where(_backward(n * c), -c, c))
    return cos


def _g_vec(delta, cd, sinc):
    """g = (cos delta - sinc delta) / delta^2 for arrays: ``interfaces._g_series`` where |delta| < 0.5."""
    small = np.abs(delta) < 0.5
    d2 = delta * delta
    ser = np.zeros_like(delta)
    term, fact = np.ones_like(delta), 6.0
    for kk in range(1, 12):
        ser = ser + (-1) ** kk * 2 * kk * term / fact
        term = term * d2
        fact *= (2 * kk + 2) * (2 * kk + 3)
    return np.where(small, ser, (cd - sinc) / np.where(small, 1.0, d2))


def _layer(n, c, d, lam, pol, du):
    """``interfaces._layer`` for arrays and its derivative in theta (as ``_layer_dtheta``): ((M00, M01, M10, M11),
    (dM00, dM01, dM10, dM11)) of the scaled characteristic matrix (the scale e^s of an evanescent or absorbing layer
    dropped: r and dr need only ratios of quantities linear in M)."""
    delta = 2 * math.pi * n * c * d / lam
    k0d = 2 * math.pi * d / lam
    s = np.where(np.abs(delta.imag) > 1.0, np.abs(delta.imag), 0.0)
    ep, em = np.exp(1j * delta - s), np.exp(-1j * delta - s)
    cd, sd = 0.5 * (ep + em), (ep - em) / 2j
    small = np.abs(delta) <= 1e-8
    sinc = np.where(small, 1 - delta * delta / 6, sd / np.where(small, 1.0, delta))
    u = (n * c) ** 2
    D = k0d * k0d * du
    g = _g_vec(delta, cd, sinc)
    dcd, dsinc = -0.5 * sinc * D, 0.5 * g * D
    if pol == "s":
        return ((cd, -1j * k0d * sinc, -1j * n * c * sd, cd),
                (dcd, -1j * k0d * dsinc, -1j * k0d * (du * sinc + u * dsinc), dcd))
    return ((cd, -1j * c * sd / n, -1j * k0d * n * n * sinc, cd),
            (dcd, -1j * k0d * (du * sinc + u * dsinc) / (n * n), -1j * k0d * n * n * dsinc, dcd))


def _rdr(ns, ds, lam, theta, pol):
    """(r, dr/d theta) of ``interfaces.stack`` for an array of angles: the characteristic matrices of ``stack`` (the
    same branches and Born & Wolf's sign for p) and their exact derivative in theta (forward mode, as ``dlog_r``)."""
    ns = [complex(n) for n in ns]
    if len(ds) != len(ns) - 2:
        raise ValueError("need one thickness per inner layer")
    if pol not in ("s", "p"):
        raise ValueError("pol must be 's' or 'p'")
    theta = np.asarray(theta, float)
    cos = _cosines(ns, theta)
    n0 = ns[0]
    s0, ds0 = n0.real * np.sin(theta), n0.real * np.cos(theta)
    du = -2 * s0 * ds0
    one, zero = np.ones(theta.shape, complex), np.zeros(theta.shape, complex)
    M = [one, zero, zero, one]
    dM = [zero, zero, zero, zero]
    for j in range(1, len(ns) - 1):
        L, dL = _layer(ns[j], cos[j], ds[j - 1], lam, pol, du)

        def mul(X, Y):
            return [X[0] * Y[0] + X[1] * Y[2], X[0] * Y[1] + X[1] * Y[3],
                    X[2] * Y[0] + X[3] * Y[2], X[2] * Y[1] + X[3] * Y[3]]
        dM = [a + b for a, b in zip(mul(dM, L), mul(M, dL))]
        M = mul(M, L)
        m = np.maximum.reduce([np.abs(x) for x in M + dM])
        m = np.where(m > 0, m, 1.0)
        M, dM = [x / m for x in M], [x / m for x in dM]
    c0, nsub, cs = cos[0], ns[-1], cos[-1]
    q0, qs = n0 * c0, nsub * cs
    with np.errstate(divide="ignore", invalid="ignore"):
        dq0, dqs = -s0 * ds0 / q0, -s0 * ds0 / qs
    if pol == "s":
        v, dv = (one, qs), (zero, dqs)
    else:
        v, dv = (cs, nsub * one), (dqs / nsub, zero)
    B = M[0] * v[0] + M[1] * v[1]
    C = M[2] * v[0] + M[3] * v[1]
    dB = dM[0] * v[0] + dM[1] * v[1] + M[0] * dv[0] + M[1] * dv[1]
    dC = dM[2] * v[0] + dM[3] * v[1] + M[2] * dv[0] + M[3] * dv[1]
    if pol == "s":
        N, Dn = q0 * B - C, q0 * B + C
        dN, dD = dq0 * B + q0 * dB - dC, dq0 * B + q0 * dB + dC
    else:
        dc0 = dq0 / n0
        N, Dn = -(n0 * B - c0 * C), n0 * B + c0 * C
        dN, dD = -(n0 * dB - dc0 * C - c0 * dC), n0 * dB + dc0 * C + c0 * dC
    return N / Dn, (dN * Dn - N * dD) / (Dn * Dn)


def reflection_coefficients(ns, ds, lam: float, theta, pol: str):
    """r of ``interfaces.stack`` (the same characteristic matrices, branches and Born & Wolf sign for p) for an array
    of incidence angles theta at once; ns, ds, lam as there. Tested against ``stack`` angle by angle."""
    return _rdr(ns, ds, lam, theta, pol)[0]


def _layer_dtheta(n, c, d, lam, pol, du):
    """``interfaces._layer`` (the same matrix and scale) and its derivative with respect to theta at a fixed
    wavelength, du = d(n cos theta)^2 / d theta = -2 s0 ds0; as ``interfaces._layer_d`` with dk0 = dn = 0:
    D = d(delta^2)/d theta = (k0 d)^2 du, d cos(delta) = -sinc(delta) D / 2, d sinc(delta) = g D / 2,
    g = (cos delta - sinc delta) / delta^2."""
    Mt, s = IF._layer(n, c, d, lam, pol)
    delta = 2 * math.pi * n * c * d / lam
    k0d = 2 * math.pi * d / lam
    u = (n * c) ** 2
    D = k0d * k0d * du
    if s:
        ep, em = np.exp(1j * delta - s), np.exp(-1j * delta - s)
        cd, sd = 0.5 * (ep + em), (ep - em) / 2j
        sinc = sd / delta
        g = (cd - sinc) / (delta * delta)
    else:
        cd = np.cos(delta)
        sinc = IF._sinc(delta)
        g = IF._g_series(delta) if abs(delta) < 0.5 else (cd - sinc) / (delta * delta)
    dcd = -0.5 * sinc * D
    dsinc = 0.5 * g * D
    if pol == "s":
        dM01 = -1j * k0d * dsinc
        dM10 = -1j * k0d * (du * sinc + u * dsinc)
    else:
        dM01 = -1j * k0d * (du * sinc + u * dsinc) / (n * n)
        dM10 = -1j * k0d * n * n * dsinc
    return Mt, np.array([[dcd, dM01], [dM10, dcd]]), s


def dlog_r(ns, ds, lam: float, theta: float, pol: str) -> tuple:
    """(r, d ln r / d theta) of ``interfaces.stack`` at the incidence angle theta (rad), exactly: the characteristic
    matrices differentiated in theta at a fixed wavelength (forward mode, the product rule through the stack; module
    docstring). rho = Re and phi = Im of the derivative are Aiello & Woerdman's rho_A and phi_A. A ValueError where
    the derivative is infinite (a grazing wave: the critical angle of the exit medium, grazing incidence) or r = 0."""
    ns = [complex(n) for n in ns]
    if len(ds) != len(ns) - 2:
        raise ValueError("need one thickness per inner layer")
    if pol not in ("s", "p"):
        raise ValueError("pol must be 's' or 'p'")
    cos = IF._cosines(ns, theta)
    s0 = IF._kx(ns, theta)
    ds0 = ns[0].real * math.cos(theta)
    du = -2 * s0 * ds0
    M = np.eye(2, dtype=complex)
    dM = np.zeros((2, 2), complex)
    for j in range(1, len(ns) - 1):
        Mj, dMj, _ = _layer_dtheta(ns[j], cos[j], ds[j - 1], lam, pol, du)
        dM = dM @ Mj + M @ dMj
        M = M @ Mj
        m = max(float(np.max(np.abs(M))), float(np.max(np.abs(dM))))
        if m > 1e100 or 0 < m < 1e-100:  # a real factor of both: d ln r does not change
            M, dM = M / m, dM / m
    n0, c0, nsub, cs = ns[0], cos[0], ns[-1], cos[-1]
    q0, qs = n0 * c0, nsub * cs
    if abs(q0) < 1e3 * _EPS or abs(qs) < 1e3 * _EPS * abs(nsub):
        raise ValueError(T("d ln r/dθ is infinite here: a wave grazes the surface (the critical angle or grazing "
                           "incidence)"))
    dq0, dqs = -s0 * ds0 / q0, -s0 * ds0 / qs
    if pol == "s":
        v, dv = np.array([1.0, qs]), np.array([0.0, dqs])
    else:
        v, dv = np.array([cs, nsub]), np.array([dqs / nsub, 0.0])
    B, Cc = M @ v
    dB, dC = dM @ v + M @ dv
    if pol == "s":
        N, Dn = q0 * B - Cc, q0 * B + Cc
        dN, dD = dq0 * B + q0 * dB - dC, dq0 * B + q0 * dB + dC
    else:
        dc0 = dq0 / n0
        N, Dn = -(n0 * B - c0 * Cc), n0 * B + c0 * Cc
        dN, dD = -(n0 * dB - dc0 * Cc - c0 * dC), n0 * dB + dc0 * Cc + c0 * dC
    if N == 0:
        raise ValueError(T("r = 0 here (Brewster's angle or a perfect anti-reflection): ln r has no derivative"))
    return complex(N / Dn), complex(dN / N - dD / Dn)


# --- the closed forms -----------------------------------------------------------------------------------------------
def artmann_shift(n1: float, n2: float, theta: float, pol: str, lam: float | None = None) -> float:
    """Artmann's beam-perpendicular GH shift at total reflection from medium n1 into n2 < n1 (real indices) at the
    angle theta (rad): k1 D_s = 2 sin theta / sqrt(sin^2 theta - n^2), k1 D_p = k1 D_s n^2 / ((1 + n^2) sin^2 theta -
    n^2), n = n2 / n1 (module docstring); positive forward. Returns k1 D (dimensionless) or, given lam, D in the unit
    of lam (k1 = 2 pi n1 / lam). Below or at the critical angle a ValueError (no total reflection)."""
    n1, n2 = float(n1), float(n2)
    if not (n1 > 0 and n2 > 0):
        raise ValueError(T("Artmann's formula needs real positive indices"))
    if pol not in ("s", "p"):
        raise ValueError("pol must be 's' or 'p'")
    n = n2 / n1
    s = math.sin(theta)
    if not (n < 1 and s > n and theta < math.pi / 2):
        raise coded(ValueError(T("no total reflection at {theta:.6g} rad: Artmann's formula does not apply",
                                 theta=theta)), "beam.not_tir")
    kd = 2 * s / math.sqrt(s * s - n * n)
    if pol == "p":
        kd *= n * n / ((1 + n * n) * s * s - n * n)
    return kd if lam is None else kd * lam / (2 * math.pi * n1)


def aiello_woerdman_shift(ns, ds, lam: float, theta: float, jones, z_r: float = 0.0, w0: float | None = None) -> dict:
    """Aiello & Woerdman's first-order centroid of the reflected beam, eqs. (GH) and (IF) (module docstring), with
    r_A and d ln r_A / d theta of the structure ``ns, ds`` (``dlog_r``) at the central angle theta. Lengths in the
    unit of lam; z_r the distance along the reflected beam from the reflection point (needs w0: Z_r / Lambda =
    z_r / L, L = k w0^2 / 2). Returns dict(x_r, y_r (at z_r), gh = -x_r, if = y_r, x_spatial, y_spatial (at the waist),
    angle_x, angle_y (the angular deflections dx_r/dz_r, dy_r/dz_r in rad; None without w0), expansion (eps, None
    without w0), applies (eps < 0.05; None without w0), k). eps measures the neglected orders (module docstring); the
    closed forms diverge at the critical angle and, for p light, at Brewster's angle."""
    ns = [complex(n) for n in ns]
    f = _jones(jones)
    k = 2 * math.pi * ns[0].real / lam
    aP, aS = abs(f[0]), abs(f[1])
    eta = float(np.angle(f[1]) - np.angle(f[0])) if aP > 0 and aS > 0 else 0.0
    parts = {}
    for pol, a in (("p", aP), ("s", aS)):
        if a > 0:
            parts[pol] = dlog_r(ns, ds, lam, theta, pol)
        else:
            parts[pol] = (IF.stack(ns, ds, lam, theta, pol)["r"], None)
    (rP, xP), (rS, xS) = parts["p"], parts["s"]
    RP, RS, phP, phS = abs(rP), abs(rS), float(np.angle(rP)), float(np.angle(rS))
    wP, wS = RP * RP * aP * aP, RS * RS * aS * aS
    Q2 = wP + wS
    if not Q2 > 0:
        raise ValueError(T("no reflected beam in the first-order theory (Q² = 0)"))
    xi_P = xP if xP is not None else 0j
    xi_S = xS if xS is not None else 0j
    x_sp = (xi_P.imag * wP + xi_S.imag * wS) / Q2
    x_rho = (xi_P.real * wP + xi_S.real * wS) / Q2
    cot = math.cos(theta) / math.sin(theta)
    y_sp = -(aP * aS * cot / Q2) * ((RP * RP + RS * RS) * math.sin(eta) + 2 * RP * RS * math.sin(eta - phP + phS))
    y_rho = (aP * aS * cot / Q2) * (RP * RP - RS * RS) * math.cos(eta)  # the angular term: -(-Z_r/Lambda)(...)
    if w0 is None:
        if z_r != 0:
            raise ValueError(T("a shift at a distance z_r ≠ 0 needs the waist w0"))
        L = None
    else:
        L = k * w0 * w0 / 2
    zl = 0.0 if L is None else z_r / L
    X = x_sp - zl * x_rho
    Y = y_sp + zl * y_rho
    out = {"k": k, "x_r": X / k, "y_r": Y / k, "gh": -X / k, "if": Y / k, "x_spatial": x_sp / k,
           "y_spatial": y_sp / k, "angle_x": None, "angle_y": None, "expansion": None, "applies": None}
    if L is not None:
        out["angle_x"] = -x_rho / (k * L)
        out["angle_y"] = y_rho / (k * L)
        eps = 0.0
        sig = 1.0 / (k * w0)  # the beam's angular spread
        for pol, (r, xi) in parts.items():
            if xi is None:
                continue
            a = aP if pol == "p" else aS
            r1 = r * xi  # dr/dtheta
            h = 1e-6
            try:
                rp_, xp_ = dlog_r(ns, ds, lam, theta + h, pol)
                rm_, xm_ = dlog_r(ns, ds, lam, theta - h, pol)
                r2 = (rp_ * xp_ - rm_ * xm_) / (2 * h)
            except ValueError:
                r2 = complex(math.inf)
            curv = abs(r2) / abs(r1) if abs(r1) > 0 else (0.0 if r2 == 0 else math.inf)
            eps = max(eps, sig * abs(r1) * a / math.sqrt(Q2), sig * curv)
        out["expansion"] = eps
        out["applies"] = bool(eps < 0.05)
    return out


# --- the vectorial angular spectrum -----------------------------------------------------------------------------------
def _check_beam(ns, ds, lam, theta0, w0):
    if len(ds) != len(ns) - 2:
        raise ValueError("need one thickness per inner layer")
    if not (lam > 0 and w0 > 0 and math.isfinite(w0) and 0 <= theta0 < math.pi / 2):
        raise ValueError(T("the beam needs λ > 0, w0 > 0 and 0 ≤ θ0 < 90°"))
    k = 2 * math.pi * ns[0].real / lam
    if k * w0 < MIN_KW0:
        raise coded(ValueError(T("k w0 = {kw0:.4g} is below {lim}: the beam is not a paraxial Gaussian beam of waist "
                                 "w0", kw0=k * w0, lim=MIN_KW0)), "beam.waist_small")
    return k


def _geometry(u, v, theta0, k, w0, f):
    """For reflected transverse wave vectors (u, v) (the reflected frame; the incident component is (-u, v)): the
    component's angle of incidence theta, the vectors V_s = (E~ . s) s and V_p = (E~ . p) p' in the reflected frame
    (E~' = r_s V_s + r_p V_p) and kappa_z."""
    fr = frames(theta0)
    xi, yi, zi = fr["x_i"], fr["y_i"], fr["z_i"]
    Eb = gaussian_spectrum(w0, k, f, -u, v)
    kz = np.sqrt(k * k - u * u - v * v)
    kv = ((-u)[..., None] * xi + v[..., None] * yi + kz[..., None] * zi) / k
    E = Eb[..., 0, None] * xi + Eb[..., 1, None] * yi + Eb[..., 2, None] * zi
    kt = np.hypot(kv[..., 0], kv[..., 1])
    at = kt > 0  # an exactly normal component: s = y (r_p = -r_s there, so E~' = r_s E~_t whatever s is)
    ktn = np.where(at, kt, 1.0)
    sv = np.stack([np.where(at, -kv[..., 1] / ktn, 0.0), np.where(at, kv[..., 0] / ktn, 1.0), np.zeros_like(kt)],
                  axis=-1)
    pv = np.cross(sv, kv)
    pr = np.cross(sv, kv * np.array([1.0, 1.0, -1.0]))
    th = np.arctan2(kt, kv[..., 2])
    R = np.stack([fr["x_r"], fr["y_r"], fr["z_r"]])  # rows: the reflected frame's axes
    Vs = (np.sum(E * sv, axis=-1)[..., None] * sv) @ R.T
    Vp = (np.sum(E * pv, axis=-1)[..., None] * pr) @ R.T
    return th, Vs, Vp, kz


_FD = ((-2, 1.0 / 12), (-1, -8.0 / 12), (1, 8.0 / 12), (2, -1.0 / 12))  # 4th-order central first derivative


def _kinks(v, k, theta0, sc, K):
    """The reflected-frame u of the components with |k^_t| = sc (the exit medium's critical angle) in the row v:
    (-u) c0 + kappa_z s0 = +-P, P^2 = (k sc)^2 - v^2, solved with -u = q sin(alpha), q = sqrt(k^2 - v^2)."""
    P2 = (k * sc) ** 2 - v * v
    if P2 <= 0:
        return []
    q, P = math.sqrt(k * k - v * v), math.sqrt(P2)
    out = []
    for sgn in (1.0, -1.0):
        a = math.asin(max(-1.0, min(1.0, sgn * P / q)))
        for alpha in (a - theta0, math.pi - a - theta0):
            if -math.pi / 2 <= alpha <= math.pi / 2:
                u = -q * math.sin(alpha)
                if -K < u < K and all(abs(u - w) > 1e-12 * k for w in out):
                    out.append(u)
    return sorted(out)


def _nodes(k, w0, theta0, sc, n_rows, n_gl, span):
    """Quadrature nodes and weights over the reflected frame's (u, v): rows v uniform on [-K, K) (trapezoid: the
    integrands decay as Gaussians), along u Gauss-Legendre panels of width <= 2/w0, split at the critical curve with
    u = u_c +- W t^2 on the panels next to it (the square-root kink and the integrable 1/sqrt singularity of dr/dtheta
    become smooth in t). Returns (u, v, weight) and whether a kink lies in the band."""
    K = span * 2.0 / w0
    W = 2.0 / w0
    t, wt = np.polynomial.legendre.leggauss(n_gl)
    t, wt = 0.5 * (t + 1), 0.5 * wt
    dv = 2 * K / n_rows
    U, V, Wg = [], [], []
    kinked = False
    for v in (np.arange(n_rows) - n_rows // 2) * dv:
        bps = _kinks(float(v), k, theta0, sc, K) if sc is not None else []
        kinked = kinked or bool(bps)
        edges = [-K] + bps + [K]
        for a, b in zip(edges[:-1], edges[1:]):
            sa, sb = a in bps, b in bps
            lo, hi = a, b
            if sa:
                w_ = min(W, (b - a) / (2 if sb else 1))
                U.append(a + w_ * t * t)
                Wg.append(wt * 2 * w_ * t)
                lo = a + w_
            if sb:
                w_ = min(W, hi - lo) if hi > lo else 0.0
                if w_ > 0:
                    U.append(b - w_ * t * t)
                    Wg.append(wt * 2 * w_ * t)
                hi = b - w_
            if hi > lo:
                npan = max(1, int(math.ceil((hi - lo) / W - 1e-9)))
                h = (hi - lo) / npan
                for i in range(npan):
                    U.append(lo + h * (i + t))
                    Wg.append(wt * h)
        nrow = sum(len(x) for x in U) - sum(len(x) for x in V)
        V.append(np.full(nrow, v))
    u = np.concatenate(U)
    v = np.concatenate(V)
    return u, v, np.concatenate(Wg) * dv, kinked


def _quadrature(ns, ds, lam, theta0, w0, f, z_r, n_rows, n_gl, span, sc):
    k = 2 * math.pi * ns[0].real / lam
    u, v, wq, kinked = _nodes(k, w0, theta0, sc, n_rows, n_gl, span)
    th, Vs, Vp, kz = _geometry(u, v, theta0, k, w0, f)
    rs, drs = _rdr(ns, ds, lam, th, "s")
    rp, drp = _rdr(ns, ds, lam, th, "p")
    E = rs[..., None] * Vs + rp[..., None] * Vp
    h = 2e-3 / w0
    grads = []
    for axis in (0, 1):
        dth = np.zeros_like(th)
        dVs, dVp = np.zeros_like(Vs), np.zeros_like(Vp)
        for j, c in _FD:
            th2, Vs2, Vp2, _ = _geometry(u + (j * h if axis == 0 else 0.0), v + (j * h if axis == 1 else 0.0),
                                         theta0, k, w0, f)
            dth += c * th2 / h
            dVs += c * Vs2 / h
            dVp += c * Vp2 / h
        grads.append((drs * dth)[..., None] * Vs + rs[..., None] * dVs + (drp * dth)[..., None] * Vp
                     + rp[..., None] * dVp)
    dEu, dEv = grads
    dEu = dEu - 1j * (u * z_r / kz)[..., None] * E  # the propagation to the plane z_r: E~ exp(i kappa_z z_r)
    dEv = dEv - 1j * (v * z_r / kz)[..., None] * E
    n0r = ns[0].real
    kl = np.stack([u, v, kz], axis=-1) / k
    H = n0r * np.cross(kl, E)
    Et = np.sum(np.abs(E[..., :2]) ** 2, axis=-1)
    Nt = float(np.sum(wq * Et))
    Np = float(np.sum(wq * 0.5 * (E[..., 0] * np.conj(H[..., 1]) - E[..., 1] * np.conj(H[..., 0])).real))
    out = {}
    for name, dE in (("x", dEu), ("y", dEv)):
        out[name + "_t"] = float(-np.sum(wq * np.imag(np.sum(np.conj(E[..., :2]) * dE[..., :2], axis=-1)))) / Nt
        sp = 0.5 * (1j * dE[..., 0] * np.conj(H[..., 1]) - 1j * dE[..., 1] * np.conj(H[..., 0])).real
        out[name + "_p"] = float(np.sum(wq * sp)) / Np
    flux = wq * kz / k
    Es = np.sum(Vs * np.conj(Vs), axis=-1).real
    Ep = np.sum(Vp * np.conj(Vp), axis=-1).real
    pin = float(np.sum(flux * (Es + Ep)))
    out["R_s"] = float(np.sum(flux * np.abs(rs) ** 2 * Es)) / pin
    out["R_p"] = float(np.sum(flux * np.abs(rp) ** 2 * Ep)) / pin
    out["kinked"] = kinked
    out["nodes"] = len(u)
    return out


def _critical_sin(ns):
    """sin theta_c = Re(n_exit) / Re(n_in) of the exit medium's branch point (None without one)."""
    ne, n0 = ns[-1], ns[0]
    if ne.real < n0.real and ne.real > 0:
        return ne.real / n0.real
    return None


def reflect(ns, ds, lam: float, theta0: float, w0: float, jones, z_r: float = 0.0, n_kappa: int = 64,
            n_gl: int = 24, span: float = 6.0) -> dict:
    """The reflection of a Gaussian beam (waist w0 on the surface, Jones vector jones = (f_P, f_S) in the incident
    frame) at the structure ``ns, ds`` (as ``interfaces.stack``; the incidence medium ns[0], a complex index as there)
    at the central angle theta0, by the vectorial angular spectrum (module docstring). Lengths in the unit of lam; z_r
    the plane of the reflected beam (its distance from the reflection point along z_r). The centroids are the exact
    moments of the reflected spectrum, <x> = int E~'^* (i d/du) E~' / int |E~'|^2 and its Poynting form (module
    docstring), by quadrature (n_kappa rows in v, Gauss-Legendre panels of n_gl nodes in u, split at the critical curve
    with the square-root singularity removed); the derivatives of r exact, those of the smooth geometry by a 4th-order
    difference. Returns dict(
    x_r, y_r: the centroid of the energy flux through the plane z_r, in the reflected frame;
    gh = -x_r (forward, beam-perpendicular), gh_surface = gh / cos theta0, if = y_r;
    x_r_transverse, y_r_transverse: the centroid of the transverse field |E_x|^2 + |E_y|^2;
    R: the reflected power fraction; R_s_part, R_p_part: its parts reflected as s and as p (each component's own s and
    p); quad_error: the largest change of the four centroid coordinates and of R (times w0) between (n_kappa, n_gl)
    and (n_kappa // 2, n_gl // 2) (the coarser rule's error, an upper estimate of this one's); kw0; critical_in_band:
    whether components on both sides of the critical angle are present; nodes).
    k w0 >= 30 (``MIN_KW0``); n_kappa even >= 16, n_gl >= 8. Near normal incidence (the band reaching it) use
    ``reflected_image``'s grid centroid."""
    ns = [complex(n) for n in ns]
    f = _jones(jones)
    k = _check_beam(ns, ds, lam, theta0, w0)
    if int(n_kappa) != n_kappa or n_kappa < 16 or n_kappa % 2 or int(n_gl) != n_gl or n_gl < 8:
        raise ValueError(T("n_kappa must be an even integer ≥ 16 and n_gl an integer ≥ 8"))
    if not (3.0 <= span <= 12.0):
        raise ValueError(T("span must lie between 3 and 12 (the spectrum's half-width in units of 2/w0)"))
    band = math.sqrt(2) * span * 2 / (k * w0)  # the largest angle of a component to the beam's axis (about)
    if theta0 - band <= 0.0 or theta0 + band >= math.pi / 2:
        raise ValueError(T("the beam's spectrum reaches normal or grazing incidence (θ0 = {theta:.4g} rad, half-width "
                           "{band:.3g} rad): use reflected_image", theta=theta0, band=band))
    sc = _critical_sin(ns)
    a = _quadrature(ns, ds, lam, theta0, w0, f, z_r, int(n_kappa), int(n_gl), span, sc)
    b = _quadrature(ns, ds, lam, theta0, w0, f, z_r, int(n_kappa) // 2, int(n_gl) // 2, span, sc)
    keys = ("x_p", "y_p", "x_t", "y_t")
    err = max(max(abs(a[q] - b[q]) for q in keys), abs(a["R_s"] + a["R_p"] - b["R_s"] - b["R_p"]) * w0)
    return {"x_r": a["x_p"], "y_r": a["y_p"], "gh": -a["x_p"], "gh_surface": -a["x_p"] / math.cos(theta0),
            "if": a["y_p"], "x_r_transverse": a["x_t"], "y_r_transverse": a["y_t"], "R": a["R_s"] + a["R_p"],
            "R_s_part": a["R_s"], "R_p_part": a["R_p"], "quad_error": err, "kw0": k * w0,
            "critical_in_band": a["kinked"], "nodes": a["nodes"]}


def _to_space(A):
    """sum_l A_l exp(i kappa_l x_j) on the grid convention x_j = (j - n//2) d, kappa_l = (l - n//2) dk (2-D, up to a
    constant factor)."""
    return np.fft.fftshift(np.fft.ifft2(np.fft.ifftshift(A, axes=(0, 1)), axes=(0, 1)), axes=(0, 1))


def reflected_image(ns, ds, lam: float, theta0: float, w0: float, jones, z_r: float = 0.0, n_kappa: int = 128,
                    span: float = 6.0) -> dict:
    """The reflected beam's energy flux S . z_r through the plane z_r on a grid (the photons' landing density there):
    the reflected spectrum of ``reflect`` sampled on n_kappa x n_kappa points over |u|, |v| <= span 2 / w0 and summed
    by FFT, x_j = (j - n//2) d with d = pi w0 / (2 span) (n_kappa d = the window, periodic). Returns dict(x (the grid
    coordinate along x_r and along y_r), intensity ([i, j] at x_r = x[i], y_r = x[j], arbitrary units),
    intensity_transverse (|E_x|^2 + |E_y|^2), centroid (x_r, y_r) of the intensity on the grid, R (the grid's
    reflected power fraction)). The grid's centroid converges exponentially in n_kappa where r is smooth across the
    beam; where the beam straddles the critical angle the reflected field has a slowly decaying tail and the periodic
    window's aliasing makes the centroid converge only as about 1/n_kappa (tests): ``reflect`` gives it exactly. Any
    theta0 in [0, 90°) whose components all reach the surface."""
    ns = [complex(n) for n in ns]
    f = _jones(jones)
    k = _check_beam(ns, ds, lam, theta0, w0)
    if int(n_kappa) != n_kappa or n_kappa < 16 or n_kappa % 2:
        raise ValueError(T("n_kappa must be an even integer ≥ 16"))
    m = int(n_kappa)
    K = span * 2.0 / w0
    dk = 2 * K / m
    kap = (np.arange(m) - m // 2) * dk
    U, V = np.meshgrid(kap, kap, indexing="ij")
    fr = frames(theta0)
    KZ = np.sqrt(k * k - U * U - V * V)
    kvz = (-U * fr["x_i"][2] + KZ * fr["z_i"][2]) / k
    if np.any(kvz <= 0):
        raise ValueError(T("a component of the beam does not reach the surface (θ0 too close to 90° for this "
                           "waist)"))
    th, Vs, Vp, kz = _geometry(U, V, theta0, k, w0, f)
    rs, _ = _rdr(ns, ds, lam, th, "s")
    rp, _ = _rdr(ns, ds, lam, th, "p")
    E = rs[..., None] * Vs + rp[..., None] * Vp
    H = ns[0].real * np.cross(np.stack([U, V, KZ], axis=-1) / k, E)
    ph = np.exp(1j * KZ * z_r)
    Ex, Ey = _to_space(E[..., 0] * ph), _to_space(E[..., 1] * ph)
    Hx, Hy = _to_space(H[..., 0] * ph), _to_space(H[..., 1] * ph)
    S = 0.5 * (Ex * np.conj(Hy) - Ey * np.conj(Hx)).real
    It = np.abs(Ex) ** 2 + np.abs(Ey) ** 2
    x = (np.arange(m) - m // 2) * (2 * math.pi / (m * dk))
    tot = float(np.sum(S))
    w = KZ / k
    Es = np.sum(np.abs(Vs) ** 2, axis=-1)
    Ep = np.sum(np.abs(Vp) ** 2, axis=-1)
    R = float(np.sum(w * (np.abs(rs) ** 2 * Es + np.abs(rp) ** 2 * Ep)) / np.sum(w * (Es + Ep)))
    return {"x": x, "intensity": S, "intensity_transverse": It,
            "centroid": (float(np.sum(x[:, None] * S)) / tot, float(np.sum(x[None, :] * S)) / tot), "R": R}


# --- the curved face --------------------------------------------------------------------------------------------------
def curved_face_abcd(radius: float, n_out: float, n_in: float) -> dict:
    """The ray matrices [[A, B], [C, D]] (a ray is (height, angle in its medium), as
    ``theories.approx.ray_optics``) of refraction from n_out into n_in at a cylindrical face of radius ``radius``
    (> 0: the centre of curvature on the side of n_in, a convex face such as the D-shaped block's, entered from
    outside), for a beam entering along a radius: tangential (in the plane perpendicular to the cylinder's axis)
    [[1, 0], [(n_out - n_in) / (n_in R), n_out / n_in]], sagittal (along the axis; the face is flat there)
    [[1, 0], [0, n_out / n_in]]. Each is the exact Jacobian of the ray map at the central ray (tests: an exact ray
    trace); a Gaussian beam's q (in a medium of index n: q = z - i pi w0^2 n / lambda_0 for a waist at z = 0)
    transforms as q' = (A q + B) / (C q + D) to paraxial order, in each plane separately (an astigmatic beam)."""
    if not (radius != 0 and math.isfinite(radius) and n_out > 0 and n_in > 0):
        raise ValueError(T("the face needs a finite radius ≠ 0 and positive indices"))
    return {"tangential": np.array([[1.0, 0.0], [(n_out - n_in) / (n_in * radius), n_out / n_in]]),
            "sagittal": np.array([[1.0, 0.0], [0.0, n_out / n_in]])}
