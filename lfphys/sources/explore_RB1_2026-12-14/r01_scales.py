# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""RB1 design, step D-R01 (2026-12-14): time scales of a time-dependent Aharonov-Bohm flux in real electron
interferometers, and what the published predictions say for them.

The line-integral phase (Rai Choudhury & Mahajan 2019, Eq. 22; to first order in the flux; along the unperturbed
paths) is phi = (q/hbar) int Phi(t) dDtheta/dt dt / 2 pi, Dtheta the difference of the two paths' azimuths about the
flux line. For paths along x = -+d/2 (the slits' centres) the weight is a Lorentzian in the time of passage,
w(t) = (1/pi) (d/2v) / (t^2 + (d/2v)^2): the AB phase is the flux convolved with it; a sinusoidal flux of angular
frequency omega is followed with the factor exp(-omega d / 2v) and no lag; a flux switched on at t_s (relative to the
passage at the flux line) gives the fraction F = 1/2 - atan(2 v t_s / d)/pi of the static shift. Numbers here:
speeds (relativistic), wavelengths, the Lorentzian's half-width d/2v, the corner frequency 2v/d / 2 pi, the fraction
left by a switch 1 ps / 1 ns / 10 ns before or after the passage, the impulse of the induced field of a sudden
switch of one flux quantum h/e, and the coherence time hbar/dE for an energy spread dE.

Set-ups (sources in the design's Appendix; *estimate* where marked):
 Bach et al. 2013 (600 eV, d = 280 nm, double slit 30.5 cm after the collimation slit, ~1 m system; no flux),
 a Moellenstedt-Bayh-type biprism with a 12 um coil (the coil's size from the 1962 discussion; energy and path
 separation estimates), Tonomura et al. 1986 (toroid ~6 um; energy an estimate), Becker et al. 2019 (60 and 300 keV,
 a Ni rod 450 nm wide; path separation an estimate), a 100 eV point-projection set-up (estimate), slow electrons.

Usage (Docker or any Python 3 with NumPy and SciPy): python -I r01_scales.py
"""
import argparse
import math

from scipy import constants as C

ME = C.m_e
E = C.e
H = C.h
HB = C.hbar
CL = C.c


def speed(T_eV):
    g = 1 + T_eV * E / (ME * CL ** 2)
    return CL * math.sqrt(1 - 1 / g ** 2), g


def wavelength(T_eV):
    p = math.sqrt((T_eV * E) ** 2 + 2 * T_eV * E * ME * CL ** 2) / CL
    return H / p


SETUPS = [
    # name, kinetic energy (eV), path separation at the flux d (m), source->flux (m), flux->detector (m), notes
    ("Bach 2013 double slit (no flux)", 600.0, 280e-9, 0.47, 0.5, "d, E from the paper; distances ~ (estimate)"),
    ("Moellenstedt-Bayh biprism, 12 um coil", 40e3, 30e-6, 0.3, 0.3, "coil 12 um (1962); E, d, distances estimate"),
    ("Tonomura 1986 toroid", 150e3, 10e-6, 0.3, 0.5, "toroid ~6 um; E, d estimate"),
    ("Becker 2019 Ni rod, 60 keV", 60e3, 2e-6, 0.3, 0.5, "E from the paper; d estimate"),
    ("Becker 2019 Ni rod, 300 keV", 300e3, 2e-6, 0.3, 0.5, "E from the paper; d estimate"),
    ("point projection 100 eV, 1 um ring", 100.0, 1e-6, 1e-4, 0.1, "all estimate"),
    ("slow electrons 1 eV, 1 um ring", 1.0, 1e-6, 1e-3, 0.1, "all estimate"),
]
SWITCHES = [("micro-coil (Pawliszak et al. 2014)", 10e-9), ("photoconductive switch (Wang et al. 2008)", 3e-12),
            ("laser demagnetisation (Beaurepaire 1996: within ~1 ps)", 1e-12)]
SPREADS = [0.3, 0.7, 1.5]  # eV, cold field emission / Schottky / thermionic (typical values: estimate)


def frac_switch(dt, d, v):
    """Fraction of the static shift for a flux switched on dt after the passage (dt < 0: before)."""
    return 0.5 - math.atan(2 * v * dt / d) / math.pi


def main():
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    print("Time scales of the line-integral AB phase in real electron set-ups (see --help)\n")
    print(f"{'set-up':40} {'E':>9} {'v (m/s)':>9} {'lambda':>9} {'d':>8} {'d/2v':>9} {'f_c=2v/(2pi d)':>14} "
          f"{'t src->flux':>11} {'t flux->det':>11}")
    for name, T, d, Ls, Ld, note in SETUPS:
        v, g = speed(T)
        lam = wavelength(T)
        print(f"{name:40} {T:9.3g} {v:9.3e} {lam:9.3e} {d:8.2e} {d / (2 * v):9.3e} {2 * v / d / (2 * math.pi):14.3e} "
              f"{Ls / v:11.3e} {Ld / v:11.3e}   [{note}]")
    print("\nFraction F of the static shift for a sudden switch-on at dt relative to the passage (line integral):")
    print(f"{'set-up':40} " + " ".join(f"{s:>11}" for s in ("-10 ns", "-1 ns", "-1 ps", "0", "+1 ps", "+1 ns",
                                                             "+10 ns")))
    for name, T, d, Ls, Ld, note in SETUPS:
        v, g = speed(T)
        row = [frac_switch(t, d, v) for t in (-10e-9, -1e-9, -1e-12, 0.0, 1e-12, 1e-9, 10e-9)]
        print(f"{name:40} " + " ".join(f"{x:11.3e}" for x in row))
    print("\nA sinusoidal flux at frequency f is followed with the factor exp(-omega d/2v) (line integral):")
    for name, T, d, Ls, Ld, note in SETUPS:
        v, g = speed(T)
        out = []
        for f in (1e9, 1e12, 1e13, 1e14):
            out.append(f"{f:.0e} Hz: {math.exp(-2 * math.pi * f * d / (2 * v)):.3g}")
        print(f"{name:40} " + "; ".join(out))
    print("\nSwitch times quoted in the sources, against d/2v:")
    for sname, ts in SWITCHES:
        r = []
        for name, T, d, Ls, Ld, note in SETUPS:
            v, g = speed(T)
            r.append(f"{ts / (d / (2 * v)):.2e}")
        print(f"  {sname:55} {ts:.0e} s; t_switch / (d/2v): " + ", ".join(r))
    print("\nImpulse of the induced field of a sudden switch of one flux quantum h/e at r = d/2 (each path's kinetic\n"
          "momentum changes by -q dA = q (h/e)/(2 pi r) along the azimuth; at the slits that is along the beam, of\n"
          "opposite sign on the two paths): dp/p and dE = v dp")
    for name, T, d, Ls, Ld, note in SETUPS:
        v, g = speed(T)
        p = g * ME * v
        dp = E * (H / E) / (2 * math.pi * 0.5 * d)
        print(f"  {name:40} dp/p = {dp / p:.3e}, dE = {v * dp / E:.3e} eV")
    print("\nCoherence time hbar/dE (energy spreads typical of the sources: estimate) against d/2v:")
    for dE in SPREADS:
        tc = HB / (dE * E)
        r = []
        for name, T, d, Ls, Ld, note in SETUPS:
            v, g = speed(T)
            r.append(f"{tc / (d / (2 * v)):.2e}")
        print(f"  dE = {dE} eV: tau_c = {tc:.3e} s; tau_c/(d/2v): " + ", ".join(r))
    print("\nPublished formulas read literally for a switch-on during the flight (emission t=0, passage t_p, detection"
          " t_d):\n  line integral: F = step at t_p (width d/2v);  Jing 2017: F = 1 for any switch before t_d;\n"
          "  Wakamatsu 2024 (uniform transit average, literal): F = (t_d - t_s)/t_d;  Gao 2025 / Wakamatsu 2026"
          " (flux when the paths begin): F = 0;\n  Singleton-Vagenas / Macdougall-Singleton (no time-dependent part):"
          " F = 0.\n  For the set-ups above t_p and t_d - t_p are (s):")
    for name, T, d, Ls, Ld, note in SETUPS:
        v, g = speed(T)
        print(f"  {name:40} t_p = {Ls / v:.3e}, t_d - t_p = {Ld / v:.3e}")


if __name__ == "__main__":
    main()
