# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""AB4 design (2026-12-19), school induction S31: the numbers of the proposed benches (a prototype of M5's parts).

A uniformly magnetised NdFeB cylinder (radius a, length h, remanence Br; *estimate*: Br = 1.30 T, the middle of
grade N42's band, the step reads a seller's sheet) is its equivalent surface current K = Br/mu0 on its side. Its
vector potential A_phi(r, z) is the sum of current loops (A_phi of a loop by the complete elliptic integrals K, E of
core.elliptic, Gauss-Legendre along the magnet), so the flux through any closed curve is the line integral of A.

(F) The flux through a coaxial circle (2 pi r A_phi) against two limits: the dipole far away and pi r^2 B_axis for a
    small circle (B_axis of a finite solenoid in closed form).
(C) The flux linkage of LD's coils 562 13/14/15 (core.em.magnetostatics.coil_section and
    theories.models.iron_core's LD_WINDING: a square bore of half-side 22.91 mm, 70 mm long; square turns, the
    corners' rounding ignored) against the magnet's position on the coil's axis; the EMF pulses of a magnet pushed at
    a constant speed and of a magnet dropped through the coil (free fall); the integral of the EMF = N dPhi (the
    speed does not matter); the reading of a multimeter with a one-pole display (80 % in 100 ms) against the pulse.
(L) Lenz's rule: the coil shorted (its printed R and L_air): the current, the braking force i dPsi/dz and the energy
    taken from the magnet, per coil.
(P) A magnet falling in a copper pipe: the eddy currents in the wall at a low magnetic Reynolds number; the drag
    coefficient K = F/v = sigma * integral (dPhi/dz)^2 / (2 pi r) dr dz for the finite magnet against the dipole's
    closed form 45 mu0^2 m^2 sigma w / (1024 a^4) (thin wall) and the dipole's own quadrature; the terminal speed
    (copper's conductivity *estimate*: Cu-DHP 41-52 MS/m, a plumbing tube's alloy; the step reads a sheet).
(G) A generator *estimate*: a magnet spinning about a diameter on a coil's axis, Psi(t) = Psi_axial cos(wt) (the
    diametric magnet taken as the axial one turned: an equivalence stated, not exact).

Run (Docker, the repository read-only at /lf, this folder writable at /out):
  docker run --rm --name lf-ab4-d-ind --cpus 4 --cpuset-cpus 0-3 --memory 6g -e LFPHYS_NO_GPU=1 \
    -e PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys --user "$(id -u):$(id -g)" -e HOME=/tmp \
    -e PYTHONDONTWRITEBYTECODE=1 -v "$PWD:/lf:ro" -v "$PWD/lfphys/sources/explore_AB4_2026-12-19:/out" lfphys-viz \
    python3 /out/ab4_induction.py --out /out/ab4_induction.txt
"""
import argparse
import math
import sys

import numpy as np
from scipy import integrate

from lfphys.core import elliptic
from lfphys.core.em.magnetostatics import coil_section
from lfphys.theories.models.iron_core import LD_COILS, LD_WINDING

MU0 = 4e-7 * math.pi * (1 + 5.5e-10)   # CODATA 2018's mu0 to 1e-10 (the difference is irrelevant here)
OUT = []


def say(*a):
    s = " ".join(str(x) for x in a)
    OUT.append(s)
    print(s, flush=True)


def a_loop(R, r, z, I=1.0):
    """A_phi of a circular loop of radius R, current I, at (r, z) relative to the loop's centre (SI)."""
    r = np.asarray(r, float)
    z = np.asarray(z, float)
    rr = np.maximum(r, 1e-15)
    k2 = 4 * R * rr / ((R + rr) ** 2 + z * z)
    k2 = np.minimum(k2, 1 - 1e-15)
    K = elliptic.ellipk(k2)
    E = elliptic.ellipe(k2)
    k = np.sqrt(k2)
    return MU0 * I / (math.pi * k) * np.sqrt(R / rr) * ((1 - k2 / 2) * K - E)


class Magnet:
    def __init__(self, a, h, Br, n_gl=24):
        self.a, self.h, self.Br = a, h, Br
        self.K = Br / MU0                       # A/m, the surface current density
        x, w = np.polynomial.legendre.leggauss(n_gl)
        self.zs = 0.5 * h * x                   # the loops' positions about the centre
        self.ws = 0.5 * h * w
        self.m = Br / MU0 * math.pi * a * a * h  # the dipole moment (A m^2)

    def A(self, r, z):
        """A_phi at (r, z) about the magnet's centre."""
        out = 0.0
        for zs, ws in zip(self.zs, self.ws):
            out = out + ws * self.K * a_loop(self.a, r, z - zs)
        return out

    def flux_circle(self, r, z):
        return 2 * math.pi * r * self.A(r, z)

    def flux_square(self, s, z, n=24):
        """The flux through a square of half-side s in the plane at axial offset z, centred on the axis:
        the line integral of A_phi phi_hat . dl = 4 * integral over a side of A_phi(r) s/r dy."""
        x, w = np.polynomial.legendre.leggauss(n)
        y = s * x
        r = np.sqrt(s * s + y * y)
        return 4 * float(np.sum(s * w * self.A(r, z) * s / r))

    def B_axis(self, z):
        h, a = self.h, self.a
        return self.Br / 2 * ((z + h / 2) / math.hypot(z + h / 2, a) - (z - h / 2) / math.hypot(z - h / 2, a))


def part_F(mag):
    say("=" * 100)
    say(f"(F) the magnet: radius {1000 * mag.a:.1f} mm, length {1000 * mag.h:.1f} mm, Br {mag.Br} T (*estimate*); "
        f"dipole moment {mag.m:.4f} A m2")
    for r, z in ((0.5e-3, 0.02), (0.5e-3, 0.05), (1e-3, 0.0), (0.05, 0.3), (0.02, 0.5), (0.03, 0.03)):
        fc = mag.flux_circle(r, z)
        small = math.pi * r * r * mag.B_axis(z)
        dip = MU0 * mag.m * r * r / (2 * (r * r + z * z) ** 1.5)
        say(f"   circle r {1000 * r:5.1f} mm at z {1000 * z:5.0f} mm: flux {fc:.6e} Wb | pi r^2 B_axis {small:.6e} "
            f"(ratio {fc / small:.6f}) | dipole {dip:.6e} (ratio {fc / dip:.6f})")
    # square against circle: a square of half-side s and the circle of the same area at a far distance
    s = 0.02
    fsq = mag.flux_square(s, 0.5)
    fci = mag.flux_circle(2 * s / math.sqrt(math.pi), 0.5)
    say(f"   far (z = 0.5 m): a square of half-side 20 mm {fsq:.6e} Wb against the circle of equal area {fci:.6e} "
        f"(ratio {fsq / fci:.6f}; uniform field: 1)")


def coil_geometry(name):
    c = LD_COILS[name]
    ref = LD_COILS[LD_WINDING["bore_from"]]
    p = coil_section(ref["turns"], ref["wire"], LD_WINDING["length"], LD_WINDING["fill"], shape="wound",
                     R=ref["R"])["p"]
    sec = coil_section(c["turns"], c["wire"], LD_WINDING["length"], LD_WINDING["fill"], shape="wound", bore=p)
    return p, sec["t"], LD_WINDING["length"], c["turns"]


def linkage_table(mag, name, zgrid, nz=12, ns=6):
    """Psi(z_m): the coil's flux linkage with the magnet's centre at z_m on the axis (the coil centred at 0): the
    turns spread uniformly over the axial length and the thickness (Gauss-Legendre in both)."""
    p, t, L, N = coil_geometry(name)
    xz, wz = np.polynomial.legendre.leggauss(nz)
    xs, ws = np.polynomial.legendre.leggauss(ns)
    zc = 0.5 * L * xz
    sc = p + 0.5 * t * (xs + 1)
    psi = []
    for zm in zgrid:
        tot = 0.0
        for zi, wzi in zip(zc, wz):
            for si, wsi in zip(sc, ws):
                tot += 0.25 * wzi * wsi * mag.flux_square(si, zi - zm, n=16)
        psi.append(N * tot)
    return np.array(psi), (p, t, L, N)


def part_C(mag):
    say("=" * 100)
    say("(C) the magnet on the axis of LD's coils (no core): flux linkage and EMF")
    zgrid = np.linspace(-0.25, 0.25, 501)
    tabs = {}
    for name in ("562_13", "562_14", "562_15"):
        psi, (p, t, L, N) = linkage_table(mag, name, zgrid)
        tabs[name] = psi
        dpsi = np.gradient(psi, zgrid)
        say(f"   {name}: N {N}, bore half-side {1000 * p:.2f} mm, winding thickness {1000 * t:.2f} mm, length "
            f"{1000 * L:.0f} mm; Psi at the centre {1000 * psi[250]:.3f} mWb-turns, at 0.25 m {1000 * psi[-1]:.4f}; "
            f"max |dPsi/dz| {np.abs(dpsi).max():.4f} Wb/m at z = {1000 * zgrid[np.argmax(np.abs(dpsi))]:.1f} mm")
    # pushed at a constant speed through 562_15, from -0.25 to +0.25 m
    name = "562_15"
    psi = tabs[name]
    dpsi = np.gradient(psi, zgrid)
    for v in (0.1, 0.3, 1.0):
        emf = -dpsi * v
        t = (zgrid - zgrid[0]) / v
        area = float(integrate.trapezoid(emf[:251], t[:251]))
        # a one-pole display: tau with 80 % in 100 ms
        tau = 0.1 / math.log(5.0)
        tt = np.linspace(t[0], t[-1], 20001)
        e = np.interp(tt, t, emf)
        y = np.zeros_like(e)
        dt = tt[1] - tt[0]
        a = math.exp(-dt / tau)
        for i in range(1, len(e)):
            y[i] = a * y[i - 1] + (1 - a) * e[i]
        say(f"   pushed at {v} m/s through {name}: EMF peaks {1000 * emf.max():+.2f} / {1000 * emf.min():+.2f} mV, the "
            f"pulse's half-width {1000 * 0.5 * np.ptp(t[np.abs(emf) > 0.5 * np.abs(emf).max()][[0, -1]]) / 1:.0f} ms (both "
            f"lobes); the integral to the centre {1000 * area:+.4f} mV s = -(Psi(0) - Psi(-0.25)) "
            f"{-1000 * (psi[250] - psi[0]):+.4f}; a one-pole display (80 % in 100 ms) shows at most "
            f"{1000 * np.abs(y).max():.2f} mV ({100 * np.abs(y).max() / np.abs(emf).max():.0f} % of the peak)")
    # dropped from rest with its centre 0.10 m above the coil's centre (vertical axis, z up), falls through
    g = 9.81
    for h0 in (0.10, 0.20):
        z0 = h0
        tt = np.linspace(0, math.sqrt(2 * (z0 + 0.20) / g), 20001)
        z = z0 - 0.5 * g * tt * tt
        v = -g * tt
        dps = np.interp(z, zgrid, dpsi)
        emf = -dps * v
        i1 = int(np.argmax(np.abs(np.where(z > 0, emf, 0.0))))     # the entering lobe (centre above the coil's)
        i2 = int(np.argmax(np.abs(np.where(z <= 0, emf, 0.0))))    # the leaving lobe
        a1 = float(integrate.trapezoid(np.where(z > 0, emf, 0.0), tt))
        a2 = float(integrate.trapezoid(np.where(z <= 0, emf, 0.0), tt))
        say(f"   dropped from rest {100 * h0:.0f} cm above the coil's centre: entering lobe {1000 * emf[i1]:+.2f} mV at "
            f"{1000 * tt[i1]:.1f} ms, leaving lobe {1000 * emf[i2]:+.2f} mV at {1000 * tt[i2]:.1f} ms (|leaving/entering| "
            f"{abs(emf[i2] / emf[i1]):.3f}); the lobes' areas {1000 * a1:+.3f} and {1000 * a2:+.3f} mV s "
            f"(Psi(0) - Psi(start) = {1000 * (np.interp(0.0, zgrid, psi) - np.interp(h0, zgrid, psi)):+.3f} mWb)")
    return zgrid, tabs


def part_L(mag, zgrid, tabs):
    say("=" * 100)
    say("(L) Lenz: the coil shorted (its printed R, L_air), the magnet pushed at 0.3 m/s")
    v = 0.3
    mass = 7500 * math.pi * mag.a ** 2 * mag.h
    for name in ("562_13", "562_14", "562_15"):
        psi = tabs[name]
        dpsi = np.gradient(psi, zgrid)
        R, L = LD_COILS[name]["R"], LD_COILS[name]["L_air"]
        t = (zgrid - zgrid[0]) / v
        emf = lambda tt: -np.interp(zgrid[0] + v * tt, zgrid, dpsi) * v
        sol = integrate.solve_ivp(lambda tt, i: [(emf(tt) - R * i[0]) / L], (0, t[-1]), [0.0], method="Radau",
                                  rtol=1e-9, atol=1e-12, t_eval=t)
        i = sol.y[0]
        F = i * dpsi
        W = float(integrate.trapezoid(i * i * R, t))
        say(f"   {name} (R {R} ohm, L {1000 * L:.1f} mH, L/R {1000 * L / R:.2f} ms): peak current {1000 * np.abs(i).max():.2f} mA, "
            f"peak force {1000 * np.abs(F).max():.3f} mN; heat {1e6 * W:.2f} uJ against the magnet's kinetic energy "
            f"{1e6 * 0.5 * mass * v * v:.0f} uJ (m {1000 * mass:.1f} g)")


def part_P():
    say("=" * 100)
    say("(P) a magnet falling in a copper pipe (eddy currents in the wall, quasi-static)")
    for (a_m, h_m), (r_in, r_out) in (((0.006, 0.012), (0.0065, 0.0075)), ((0.005, 0.020), (0.0065, 0.0075)),
                                      ((0.006, 0.012), (0.0065, 0.0085))):
        mag = Magnet(a_m, h_m, 1.30, n_gl=24)
        mass = 7500 * math.pi * a_m ** 2 * h_m
        # K = sigma * int int (dPhi/dz)^2 / (2 pi r) dr dz
        zz = np.linspace(-0.12, 0.12, 2401)
        xr, wr = np.polynomial.legendre.leggauss(6)
        rr = 0.5 * (r_in + r_out) + 0.5 * (r_out - r_in) * xr
        Kint = 0.0
        for r, w in zip(rr, wr):
            phi = mag.flux_circle(r, zz)
            dphi = np.gradient(phi, zz)
            Kint += 0.5 * (r_out - r_in) * w * float(integrate.trapezoid(dphi ** 2, zz)) / (2 * math.pi * r)
        # dipole: thin wall closed form and its quadrature
        am = 0.5 * (r_in + r_out)
        wwall = r_out - r_in
        K_dip_closed = 45 * MU0 ** 2 * mag.m ** 2 * wwall / (1024 * am ** 4)
        phid = MU0 * mag.m * am * am / (2 * (am * am + zz * zz) ** 1.5)
        K_dip_quad = wwall * float(integrate.trapezoid(np.gradient(phid, zz) ** 2, zz)) / (2 * math.pi * am)
        say(f"   magnet r {1000 * a_m:.0f} x {1000 * h_m:.0f} mm ({1000 * mass:.1f} g, m {mag.m:.3f} A m2) in a wall "
            f"{1000 * r_in:.1f}-{1000 * r_out:.1f} mm: K/sigma = {Kint:.4e} (finite magnet) | dipole thin-wall closed form "
            f"{K_dip_closed:.4e}, its quadrature {K_dip_quad:.4e} (closed/quad {K_dip_closed / K_dip_quad:.6f})")
        for sig_name, sig in (("41 MS/m", 41e6), ("47 MS/m", 47e6), ("52 MS/m", 52e6), ("58 MS/m (IACS)", 58.0e6)):
            vt = mass * 9.81 / (sig * Kint)
            Rm = MU0 * sig * vt * wwall
            say(f"      sigma {sig_name}: terminal speed {100 * vt:.2f} cm/s (dipole: {100 * mass * 9.81 / (sig * K_dip_closed):.2f}),"
                f" 1 m in {1 / vt:.1f} s; magnetic Reynolds number mu0 sigma v w = {Rm:.1e}; time constant to "
                f"terminal speed v/g = {1000 * vt / 9.81:.2f} ms")


def part_G(mag, zgrid, tabs):
    say("=" * 100)
    say("(G) a spinning magnet in front of a coil (*estimate*: the diametric magnet as the axial one turned)")
    for name in ("562_13", "562_15"):
        psi = tabs[name]
        p, t, L, N = coil_geometry(name)
        for gap in (0.01, 0.03):
            zc = -(L / 2 + gap + mag.a)        # the magnet's centre that far before the coil's face
            ps = float(np.interp(zc, zgrid, psi))
            for f in (5.0, 20.0):
                w = 2 * math.pi * f
                R = LD_COILS[name]["R"]
                Lc = LD_COILS[name]["L_air"]
                e = w * ps
                say(f"   {name}, gap {1000 * gap:.0f} mm, {f:.0f} rev/s: EMF amplitude {1000 * e:.2f} mV; into a short "
                    f"{1000 * e / math.hypot(R, w * Lc):.2f} mA")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=None, help="write the output here as well as to stdout")
    a = ap.parse_args()
    say("AB4 design 2026-12-19: ab4_induction.py (numpy", np.__version__, ")")
    mag = Magnet(0.0075, 0.030, 1.30, n_gl=24)
    part_F(mag)
    zgrid, tabs = part_C(mag)
    part_L(mag, zgrid, tabs)
    part_P()
    part_G(mag, zgrid, tabs)
    if a.out:
        with open(a.out, "w") as f:
            f.write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    sys.exit(main())
