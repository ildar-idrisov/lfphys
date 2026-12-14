# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""D-R02 (RB1 design, 2026-12-14): the real experiments' numbers for a delayed one-slit spin mark.

For the neutron, He* and electron double slits of the literature (geometry from the prior-art file priorart.md, B1-B4)
and CODATA 2022 constants (scipy.constants): the de Broglie speed, the single-slit diffraction angle, where the two
beams begin to overlap (the first zero of each slit's envelope reaches the axis: z_ov = (d - a)/2 / tan(lambda/a))
and where they overlap fully (z_full = d a / lambda), the delay window (time from the slits to z_ov), the field a pi
rotation needs over a region of length l at the particle's speed, the current sheet that confines it to one beam,
the gradient alternative (relative rotation of the two beams) and its Stern-Gerlach kick, the electron's Lorentz
deflection, the spin-1 visibility law. Closed forms only; every input printed with its source.

Usage: python -I r02_numbers.py [--out FILE]
"""
import argparse
import math
import sys

from scipy import constants as sc


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="-")
    a = ap.parse_args()
    out = sys.stdout if a.out == "-" else open(a.out, "w")

    def pr(*s):
        print(*s, file=out)

    h, hbar, mu0 = sc.h, sc.hbar, sc.mu_0
    g_n = sc.physical_constants["neutron gyromag. ratio"][0]          # s^-1 T^-1
    g_e = sc.physical_constants["electron gyromag. ratio"][0]
    muB = sc.physical_constants["Bohr magneton"][0]
    m_n, m_e = sc.m_n, sc.m_e
    m_he = sc.physical_constants["helion mass"][0] * 0 + 4.002602 * sc.atomic_mass  # 4He atom (He* = 2^3S1, J = 1)
    gJ_he = 2.0023  # He* 2^3S1 g_J ~ g_s (search snippet only, priorart.md E5): an estimate
    g_he = gJ_he * muB / hbar
    pr("# CODATA 2022 (scipy.constants): gamma_n = %.6e s^-1 T^-1 (gamma_n/2pi = %.6f MHz/T), gamma_e = %.6e, "
       "mu_B = %.6e J/T" % (g_n, g_n / 2 / math.pi / 1e6, g_e, muB))
    pr("# He* 2^3S1: g_J = %.4f (an estimate: snippet only), gamma = g_J mu_B / hbar = %.4e s^-1 T^-1 "
       "(%.3f GHz/T)" % (gJ_he, g_he, g_he / 2 / math.pi / 1e9))
    pr("")
    cases = [
        # name, mass, lambda, slit width a, centre distance d, screen distance, source
        ("neutron, Zeilinger et al. 1988", m_n, 1.845e-9, 22.2e-6, 126.3e-6, 5.0,
         "RMP 60, 1067 via Sanz et al. 2005 (priorart B3): slits 21.9 / 22.5 um, bar 104.1 um, 5 m + 5 m"),
        ("He*, Carnal & Mlynek 1991", m_he, 100e-12, 1.0e-6, 8.0e-6, 0.64,
         "PRL 66, 2689 (abstract) and the Cronin review (priorart B1): lambda = 100 pm; screen distance ~0.64 m is an "
         "estimate (snippet)"),
        ("electron, Bach et al. 2013", m_e, 50e-12, 62e-9, 272e-9, 0.24,
         "NJP 15, 033018 (published values, priorart B4); 600 eV; screen distance: an estimate"),
    ]
    for name, m, lam, aa, d, Lscr, src in cases:
        p = h / lam
        v = p / m
        if name.startswith("electron"):  # 600 eV: relativistic speed from the momentum
            E = math.sqrt((p * sc.c) ** 2 + (m * sc.c ** 2) ** 2)
            v = p * sc.c ** 2 / E
        th = lam / aa
        z_ov = 0.5 * (d - aa) / math.tan(th)
        z_full = d * aa / lam
        pr(f"## {name}  ({src})")
        pr(f"  v = {v:.4g} m/s, lambda/a = {th:.3g} rad, fringe period at the screen lambda L/d = {lam * Lscr / d * 1e6:.3g} um")
        pr(f"  beams begin to overlap at z_ov = {z_ov:.3g} m (t = {z_ov / v:.3g} s), overlap fully at z_full = d a/lambda "
           f"= {z_full:.3g} m (t = {z_full / v:.3g} s); screen at {Lscr} m = {Lscr / z_full:.2f} z_full")
        pr(f"  the gap between the beams at the slits: d - a = {(d - aa) * 1e6:.3g} um")
        gamma = {"neutron": g_n, "He*": g_he, "electron": g_e}[name.split(",")[0]]
        for ell in (1e-3, 1e-2, 0.1):
            if ell > 0.5 * z_ov:
                continue
            tau = ell / v
            B = math.pi / (gamma * tau) if not name.startswith("He*") else math.pi / (gamma * tau)
            K = B / mu0
            pr(f"  pi rotation in a region l = {ell * 1e3:g} mm: transit {tau:.3g} s, |B| = {B:.3g} T; current sheet "
               f"(field step mu0 K across it) K = {K:.3g} A/m")
        # gradient alternative: both beams in one gradient, relative rotation pi over tau_g = z_ov/2 / v
        tau_g = 0.5 * z_ov / v
        G = math.pi / (gamma * d * tau_g)
        dk_rel = math.pi / d
        pr(f"  gradient alternative over half the delay window ({tau_g:.3g} s): G = pi/(gamma d tau) = {G:.3g} T/m; "
           f"relative Stern-Gerlach kick of the field-basis states hbar*pi/d: dk = {dk_rel:.3g} 1/m = half the fringes' "
           f"wavenumber 2pi/d (the kick that shifts the two spin states' fringes by half a period each way)")
        # a static mark (a field region crossed by the beam) splits the two eigenstates of b.sigma in speed: the
        # longitudinal Stern-Gerlach delay between them, dt = theta hbar / (m v^2) (from (k- - k+) l = theta,
        # dt = l (1/v- - 1/v+)); a pulse while the particle is inside a uniform region changes energy, not speed:
        # no delay (the nondispersive case). Against the flight time to the screen and a detector's timing:
        dt_sg = math.pi * hbar / (m * v * v)
        pr(f"  static pi mark: spin-dependent arrival-time difference theta hbar/(m v^2) = {dt_sg:.3g} s; flight to the "
           f"screen {Lscr / v:.3g} s (ratio {dt_sg * v / Lscr:.1e}); against a 3 us detector timing (Wagner 2023): "
           f"{dt_sg / 3e-6:.1e}")
        if name.startswith("electron"):
            ell = min(1e-3, 0.5 * z_ov)
            tau = ell / v
            B = math.pi / (g_e * tau)
            r_c = p / (sc.e * B)
            pr(f"  electron: a transverse B rotating the spin by pi within l = {ell * 1e6:.3g} um needs {B:.3g} T; its "
               f"cyclotron radius p/eB = {r_c * 1e6:.3g} um: the Lorentz force turns the beam itself (spin marking by a "
               f"transverse field is impossible; a longitudinal field or a Wien filter is needed, none fits a gap of "
               f"{(d - aa) * 1e9:.0f} nm)")
        pr("")
    pr("## visibility after a rotation theta of one beam's internal state (two-path model, |<m_A|m_B>|)")
    for th_deg in (0, 45, 90, 135, 180):
        t = math.radians(th_deg)
        pr(f"  theta = {th_deg:3d} deg: spin 1/2 |cos(theta/2)| = {abs(math.cos(t / 2)):.4f};  spin 1 from m = +1 "
           f"(He* 2^3S1) |d^1_11| = cos^2(theta/2) = {math.cos(t / 2) ** 2:.4f}")
    pr("")
    pr("## the simulated geometry (r02_delay.py) in the same terms: a = 4 lambda, d = 16 lambda, screen L = 40 lambda")
    lam, aa, d, L = 1.0, 4.0, 16.0, 40.0
    th = math.asin(lam / aa)
    pr(f"  the same arrival-time ratio there: theta lambda / (2 pi L) = {math.pi / (2 * math.pi * L):.1e} (a scale "
       f"artefact of the lambda-sized geometry: 1e-9..1e-11 in the real experiments above)")
    pr(f"  z_ov = {0.5 * (d - aa) / math.tan(th):.1f} lambda, z_full = d a / lambda = {d * aa / lam:.0f} lambda; "
       f"screen at {L / (d * aa / lam):.2f} z_full (real experiments: 0.6-3 z_full; the screen of the design's world must "
       f"reach ~1-2 z_full, see final.md)")


if __name__ == "__main__":
    main()
