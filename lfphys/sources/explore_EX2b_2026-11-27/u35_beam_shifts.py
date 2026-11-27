# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX2b design (2026-11-27), E35G: the Goos-Haenchen (GH) and Imbert-Fedorov (IF) shifts of a Gaussian beam totally
reflected inside N-BK7 at 632.8 nm. Three routes: (1) the closed forms (Artmann's for GH, Aiello & Woerdman 2008
eqs. (GH), (IF) at Z_r = 0), (2) the phase derivative of the engine's own Fresnel coefficients
(lfphys.core.optics.interfaces.fresnel) by finite differences, (3) a vectorial angular spectrum: every plane-wave
component of the beam reflected with its own r_s, r_p in its own plane of incidence, the reflected beam's centroid
from the transverse field in k-space (x = i d/dkappa). Run in Docker (image lfphys-viz, PYTHONPATH=/lf/lfphys);
writes its report to argv[1]."""
import math
import sys

import numpy as np

from lfphys.core.optics import interfaces as IF
from lfphys.core.optics import materials as MAT

out = open(sys.argv[1], "w")


def say(*a):
    print(*a, flush=True)
    print(*a, file=out, flush=True)


LAM = 632.8e-9
n1 = float(np.real(MAT.index("schott_n_bk7", 632.8)))
n = 1.0 / n1                      # relative index glass -> air
k1 = 2 * math.pi * n1 / LAM
thc = math.degrees(math.asin(n))
say(f"N-BK7 at 632.8 nm: n1 = {n1:.6f} (engine, real part); theta_c = {thc:.4f} deg; 1/k1 = {1e9 / k1:.2f} nm")


def rs_rp(theta):
    """the engine's Fresnel coefficients (Born & Wolf p convention), vectorised, glass -> air (n1 -> 1)."""
    ci = np.cos(theta).astype(complex)
    sin2 = np.sin(theta) ** 2
    ct = np.sqrt(1 - (n1 / 1.0) ** 2 * sin2 + 0j)
    ct = np.where(np.imag(ct) < 0, -ct, ct)
    rs = (n1 * ci - ct) / (n1 * ci + ct)
    rp = (ci - n1 * ct) / (ci + n1 * ct)
    return rs, rp


# the vectorised form against the engine at a few angles
for th in (0.3, 0.6, 0.75, 0.9, 1.2):
    rs, rp = rs_rp(np.array(th))
    es = IF.fresnel(n1, 1.0, th, "s")[0]
    ep = IF.fresnel(n1, 1.0, th, "p")[0]
    assert abs(rs - es) < 1e-14 and abs(rp - ep) < 1e-14, (th, rs, es, rp, ep)
say("vectorised r_s, r_p agree with interfaces.fresnel to 1e-14")


def artmann(th):
    """beam-perpendicular GH shifts at total reflection, (1/k1) |d phi/d theta|: s: 2 sin/sqrt(sin^2 - n^2);
    p: the s value times n^2 / ((1 + n^2) sin^2 - n^2)."""
    s, = np.sin([th])
    q = math.sqrt(s * s - n * n)
    Ds = 2 * s / q / k1
    Dp = Ds * n * n / ((1 + n * n) * s * s - n * n)
    return Ds, Dp


def phase_derivs(th, h=1e-7):
    rs1, rp1 = rs_rp(np.array(th - h))
    rs2, rp2 = rs_rp(np.array(th + h))
    dls = (np.log(rs2) - np.log(rs1)) / (2 * h)
    dlp = (np.log(rp2) - np.log(rp1)) / (2 * h)
    return complex(dls), complex(dlp)


def if_closed(th, fP, fS):
    """Aiello & Woerdman 2008, eq. (IF) at Z_r = 0, in metres: -(a_P a_S cot th / (R_P^2 a_P^2 + R_S^2 a_S^2))
    [(R_P^2 + R_S^2) sin eta + 2 R_P R_S sin(eta - phi_P + phi_S)] / k1."""
    rs, rp = rs_rp(np.array(th))
    aP, aS, eta = abs(fP), abs(fS), np.angle(fS) - np.angle(fP)
    RP, RS, pP, pS = abs(rp), abs(rs), np.angle(rp), np.angle(rs)
    num = (RP ** 2 + RS ** 2) * math.sin(eta) + 2 * RP * RS * math.sin(eta - pP + pS)
    return float(-aP * aS / math.tan(th) / (RP ** 2 * aP ** 2 + RS ** 2 * aS ** 2) * num / k1)


def beam(th0, w0, fP, fS, m=161, span=6.0):
    """vectorial angular spectrum of a Gaussian beam (waist w0 at the interface) incident at th0 inside the glass;
    returns the reflected beam's centroid (x_r, y_r) in metres (x_r positive forward along the interface's
    projection, y_r along s = y) and the reflected power fraction."""
    s0, c0 = math.sin(th0), math.cos(th0)
    xi = np.array([c0, 0.0, -s0])
    yi = np.array([0.0, 1.0, 0.0])
    zi = np.array([s0, 0.0, c0])
    kap = np.linspace(-span, span, m) * 2.0 / w0     # Gaussian spectrum exp(-kappa^2 w0^2 / 4)
    KX, KY = np.meshgrid(kap, kap, indexing="ij")
    G = np.exp(-(KX ** 2 + KY ** 2) * w0 ** 2 / 4)
    KZ = np.sqrt(k1 * k1 - KX ** 2 - KY ** 2)
    kv = (KX[..., None] * xi + KY[..., None] * yi + KZ[..., None] * zi) / k1          # unit wave vectors
    # incident field: f_P x_i + f_S y_i made transverse with a z_i component (Aiello & Woerdman's eq. (70))
    E = (fP * xi + fS * yi)[None, None, :] * np.ones(KX.shape + (1,)) + 0j
    E = E - ((fP * KX + fS * KY) / KZ)[..., None] * zi[None, None, :]
    E = E * G[..., None]
    zl = np.array([0.0, 0.0, 1.0])
    t = kv.copy()
    t[..., 2] = 0.0
    tn = np.linalg.norm(t, axis=-1, keepdims=True)
    t = t / tn
    sv = np.cross(np.broadcast_to(zl, t.shape), t)          # s = z x t (the engine's y for this wave)
    pv = np.cross(sv, kv)                                   # p = s x k
    kr = kv * np.array([1.0, 1.0, -1.0])
    pr = np.cross(sv, kr)
    th = np.arccos(np.clip(kv[..., 2], -1, 1))
    rs, rp = rs_rp(th)
    Es = np.sum(E * sv, axis=-1)
    Ep = np.sum(E * pv, axis=-1)
    Er = (rs * Es)[..., None] * sv + (rp * Ep)[..., None] * pr
    xr = np.array([-c0, 0.0, -s0])
    yr = yi
    Ex, Ey = np.sum(Er * xr, axis=-1), np.sum(Er * yr, axis=-1)
    dk = kap[1] - kap[0]
    norm = np.sum(np.abs(Ex) ** 2 + np.abs(Ey) ** 2)
    # kappa_xr = -KX, kappa_yr = KY; x = i d/dkappa  ->  <x_r> = +Im sum E* dE/dKX / norm, <y_r> = -Im sum E* dE/dKY
    dEx_x, dEy_x = np.gradient(Ex, dk, axis=0), np.gradient(Ey, dk, axis=0)
    dEx_y, dEy_y = np.gradient(Ex, dk, axis=1), np.gradient(Ey, dk, axis=1)
    xm = np.imag(np.sum(np.conj(Ex) * dEx_x + np.conj(Ey) * dEy_x)) / norm
    ym = -np.imag(np.sum(np.conj(Ex) * dEx_y + np.conj(Ey) * dEy_y)) / norm
    Rf = norm / np.sum(np.abs(E[..., 0]) ** 2 + np.abs(E[..., 1]) ** 2 + np.abs(E[..., 2]) ** 2)
    return -xm, ym, Rf     # forward GH shift positive


say("\n== GH at total reflection: Artmann's closed form against the engine's phase derivative (nm)")
say(" theta   D_s(Artmann) D_s(engine)  D_p(Artmann) D_p(engine)   D_p - D_s")
for thd in (41.5, 42.0, 43.0, 45.0, 50.0, 55.0, 60.0, 70.0, 80.0):
    th = math.radians(thd)
    Ds, Dp = artmann(th)
    ls, lp = phase_derivs(th)
    say(f" {thd:5.1f}  {Ds * 1e9:10.2f}  {-ls.imag / k1 * 1e9:10.2f}  {Dp * 1e9:10.2f}  {-lp.imag / k1 * 1e9:10.2f}"
        f"  {(Dp - Ds) * 1e9:9.2f}")

say("\n== IF (Aiello & Woerdman eq. (IF), Z_r = 0) for circular light at total reflection (nm); sign: + is +y")
for thd in (42.0, 45.0, 50.0, 60.0, 70.0):
    th = math.radians(thd)
    yp = if_closed(th, 1 / math.sqrt(2), 1j / math.sqrt(2))
    ym = if_closed(th, 1 / math.sqrt(2), -1j / math.sqrt(2))
    yl = if_closed(th, 1 / math.sqrt(2), 1 / math.sqrt(2))
    rs, rp = rs_rp(np.array(th))
    sch = 1 / math.tan(th) / k1 * (1 + math.cos(np.angle(rp) - np.angle(rs)))
    say(f" {thd:5.1f}  sigma+ {yp * 1e9:8.2f}  sigma- {ym * 1e9:8.2f}  linear 45 deg {yl * 1e9:8.2f}  "
        f"|(cot/k)(1 + cos(phi_p - phi_s))| {sch * 1e9:8.2f}")

say("\n== the vectorial angular spectrum (route 3) against the closed forms; x_r forward GH, y_r IF (nm)")
for w0 in (20e-6, 100e-6):
    say(f" waist w0 = {w0 * 1e6:g} um (k1 w0 = {k1 * w0:.0f})")
    for thd in (41.0, 41.3, 41.5, 42.0, 45.0, 50.0, 60.0):
        th = math.radians(thd)
        xs, _, Rs = beam(th, w0, 1.0, 0.0)
        xp, _, Rp = beam(th, w0, 0.0, 1.0)  # note: f_P = 0, f_S = 1 -> s; swap below
        xp_, _, Rp_ = beam(th, w0, 1.0, 0.0)
        # s light: f_S = 1
        xs_, _, Rs_ = beam(th, w0, 0.0, 1.0)
        _, yc, _ = beam(th, w0, 1 / math.sqrt(2), 1j / math.sqrt(2))
        if thd > thc:
            Ds, Dp = artmann(th)
            ref = f"Artmann s {Ds * 1e9:8.2f} p {Dp * 1e9:8.2f}; IF sigma+ {if_closed(th, 1 / math.sqrt(2), 1j / math.sqrt(2)) * 1e9:7.2f}"
        else:
            ref = "below or at theta_c: the closed forms do not apply"
        say(f"   {thd:5.1f}: s {xs_ * 1e9:8.2f}  p {xp_ * 1e9:8.2f}  IF sigma+ {yc * 1e9:7.2f}  R_s {Rs_:.5f} R_p {Rp_:.5f}"
            f" | {ref}")
out.close()
