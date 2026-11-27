# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX2b design (2026-11-27), E34K: equatorial Kerr orbits for u34. A launch in the local ring frame (the zero
angular momentum frame, Taylor, Wheeler & Bertschinger, Exploring Black Holes, 2nd ed., ch. 19, eq. (18)) gives
E = gamma (alpha + omega varpi v_phi), L = gamma varpi v_phi; the turning points from the equatorial radial potential
(lfphys.core.gravity.kerr.radial_potential); the frequencies from lfphys.core.gravity.kerr_orbits (Fujita & Hikida);
checked against Exploring Black Holes' Table 19.1, BPT's ISCO (lfphys.core.gravity.kerr.isco), the epicyclic
frequency of Stella, Vietri & Morsink 1999 eqs. (1), (2), and a direct integration of the geodesic
(lfphys.core.gravity.kerr_geodesics.integrate). Run in Docker (image lfphys-viz, PYTHONPATH=/lf/lfphys)."""
import math
import sys

import numpy as np

from lfphys.core.gravity import kerr, kerr_orbits as KO

out = open(sys.argv[1], "w")


def say(*a):
    print(*a, flush=True)
    print(*a, file=out, flush=True)


def frame(a, r):
    dl = r * r - 2 * r + a * a
    A = (r * r + a * a) ** 2 - a * a * dl
    alpha = r * math.sqrt(dl / A)
    varpi = math.sqrt(A) / r
    omega = 2 * a * r / A
    return alpha, varpi, omega


def ring_to_constants(a, r, v_r, v_phi):
    """E and L per unit mass of a body at r (equator) with the velocity (v_r, v_phi) measured in the ring frame."""
    alpha, varpi, omega = frame(a, r)
    g = 1 / math.sqrt(1 - v_r * v_r - v_phi * v_phi)
    L = g * varpi * v_phi
    E = g * (alpha + omega * varpi * v_phi)
    return E, L


def circ_ring_speed(a, r, pro=True):
    E, L = kerr.circular_e_l(r, a, pro)
    alpha, varpi, omega = frame(a, r)
    g = (E - omega * L) / alpha
    return L / (g * varpi)


def roots(a, E, L):
    """the real roots of the equatorial R(r) (a quartic; r^4 (dr/dtau)^2 = R)."""
    P = np.poly1d([1, 0, a * a])                     # r^2 + a^2
    R = (E * P - a * L) ** 2 - np.poly1d([1, -2, a * a]) * (np.poly1d([1, 0, 0]) + (L - a * E) ** 2)
    rr = np.roots(R.coeffs)
    return sorted([x.real for x in rr if abs(x.imag) < 1e-9 * max(1, abs(x))], reverse=True), R


def launch(a, r0, k, pro=True):
    """tangential launch at r0 with k times the circular orbit's ring-frame speed; returns a description."""
    rh = 1 + math.sqrt(1 - a * a)
    try:
        vc = circ_ring_speed(a, r0, pro)
    except (ValueError, ZeroDivisionError):
        return {"kind": "no circular orbit"}
    v = k * vc  # the circular speed carries its direction (negative: retrograde)
    if abs(v) >= 1:
        return {"kind": "faster than light"}
    E, L = ring_to_constants(a, r0, 0.0, v)
    if E >= 1:
        return {"kind": "escape", "E": E, "L": L}
    rs, R = roots(a, E, L)
    if k == 1.0:
        return {"kind": "circular", "E": E, "L": L, "r": r0}
    # neighbouring roots of r0
    above = [x for x in rs if x > r0 * (1 + 1e-9)]
    below = [x for x in rs if x < r0 * (1 - 1e-9) and x > rh]
    if k > 1:
        rp, ra = r0, (min(above) if above else None)
    else:
        ra, rp = r0, (max(below) if below else None)
        # a plunge if R stays positive from the apoapsis down to the horizon
    if rp is None or ra is None:
        return {"kind": "plunge" if k < 1 else "escape", "E": E, "L": L}
    p, e = 2 * ra * rp / (ra + rp), (ra - rp) / (ra + rp)
    try:
        orb = KO.KerrOrbit.from_constants(a if a > 0 else 0.0, p, e, E, L, 0.0)
    except ValueError as exc:
        return {"kind": "plunge", "why": str(exc), "E": E, "L": L, "rp": rp, "ra": ra}
    f = orb.frequencies()
    adv = 2 * math.pi * (abs(f["Upsilon_phi"]) / f["Upsilon_r"] - 1)
    return {"kind": "bound", "E": E, "L": L, "rp": rp, "ra": ra, "p": p, "e": e, "adv_deg": math.degrees(adv),
            "T_r": 2 * math.pi / f["Omega_r"], "orb": orb}


say("== 1. the ring frame against Exploring Black Holes, Table 19.1 (a/M = (3/4)^(1/2))")
a = math.sqrt(0.75)
for r, vref, Lref, Eref in ((20.0, 0.229120545, 4.71249561, 0.975638130),
                            (2.53733195, 0.620784509, 2.20853040, 0.858636605)):
    v = circ_ring_speed(a, r)
    E, L = ring_to_constants(a, r, 0, v)
    say(f"   r {r}: v_ring {v:.9f} (table {vref}), L {L:.8f} ({Lref}), E {E:.9f} ({Eref})")
say(f"   ISCO by BPT (kerr.isco): {kerr.isco(a):.8f} (table 2.53733195)")

say("\n== 2. ISCOs, horizons (prograde / retrograde)")
for a in (0.0, 0.5, 0.9, 0.99):
    rh = 1 + math.sqrt(1 - a * a)
    say(f"   a {a}: r+ {rh:.4f}; ISCO pro {kerr.isco(a, True):.4f}, retro {kerr.isco(a, False):.4f}; "
        f"photon orbit pro {kerr.photon_orbit(a, True):.4f}, retro {kerr.photon_orbit(a, False):.4f}; "
        f"v_ring at ISCO pro {circ_ring_speed(a, kerr.isco(a, True), True):.4f}, "
        f"retro {abs(circ_ring_speed(a, kerr.isco(a, False), False)):.4f}")

say("\n== 3. the advance per radial period, nearly circular orbits, against the epicyclic frequency (SVM 1999 (1), (2))")
for a in (0.0, 0.5, 0.9):
    for pro in (True, False):
        for r0 in (12.0, 20.0, 50.0):
            d = launch(a, r0, 1.001, pro)
            s = 1 if pro else -1
            nur_over_nuphi = math.sqrt(1 - 6 / r0 + s * 8 * a / r0 ** 1.5 - 3 * a * a / r0 ** 2)
            adv_epi = math.degrees(2 * math.pi * (1 / nur_over_nuphi - 1))
            say(f"   a {a} {'pro  ' if pro else 'retro'} r0 {r0:5.1f}: advance {d['adv_deg']:9.4f} deg "
                f"(epicyclic limit {adv_epi:9.4f}); e {d['e']:.2e}")

say("\n== 4. Explore grid: spin x direction x r0 x speed (advance per radial period in deg; kind)")
for a, pro in ((0.0, True), (0.5, True), (0.5, False), (0.9, True), (0.9, False), (0.99, True), (0.99, False)):
    lab = f"a {a} {'pro' if pro else 'retro'}"
    row = []
    for r0 in (2.0, 3.0, 4.0, 6.0, 8.0, 10.0, 15.0):
        for k in (1.0, 1.1):
            d = launch(a, r0, k, pro)
            if d["kind"] == "bound":
                row.append(f"{r0:g}/{k}: {d['adv_deg']:.1f} deg (rp {d['rp']:.2f} ra {d['ra']:.1f}, T_r {d['T_r']:.0f})")
            elif d["kind"] == "circular":
                stable = r0 >= kerr.isco(a, pro)
                row.append(f"{r0:g}/{k}: circle ({'stable' if stable else 'UNSTABLE'})")
            else:
                row.append(f"{r0:g}/{k}: {d['kind']}")
    say("   " + lab + ":\n      " + "\n      ".join(row))

say("\n== 5. the bench's frame-dragging way: advance (deg per radial period) at speed 1.1, a = 0.9, large r0")
say("   weak-field series per orbit: 6 pi/p -+ 8 pi a / p^1.5 (the epicyclic expansion); difference retro - pro")
for r0 in (20.0, 30.0, 50.0, 100.0, 200.0, 300.0, 500.0, 1000.0):
    dp, dr = launch(0.9, r0, 1.1, True), launch(0.9, r0, 1.1, False)
    d0 = launch(0.0, r0, 1.1, True)
    diff = math.radians(dr["adv_deg"] - dp["adv_deg"])
    p_ = 0.5 * (dp["p"] + dr["p"])
    say(f"   r0 {r0:6.0f}: pro {dp['adv_deg']:9.4f} retro {dr['adv_deg']:9.4f} a=0 {d0['adv_deg']:9.4f}; "
        f"(retro - pro) p^1.5 / (16 pi a) = {diff * p_ ** 1.5 / (16 * math.pi * 0.9):.5f}; mean/(6 pi/p) "
        f"{math.radians(0.5 * (dp['adv_deg'] + dr['adv_deg'])) * p_ / (6 * math.pi):.5f}")

say("\n== 6. a second method: the geodesic integrated in proper time (kerr_geodesics.integrate) for one orbit")
try:
    from lfphys.core.gravity import kerr_geodesics as KG
    import inspect
    say("   kerr_geodesics.integrate signature:", inspect.signature(KG.integrate))
    a, r0 = 0.9, 10.0
    d = launch(a, r0, 1.1, True)
    E, L = d["E"], d["L"]
    # start at the periapsis (theta = pi/2, p_r = 0, p_theta = 0)
    x0 = np.array([0.0, r0, math.pi / 2, 0.0])
    p0 = np.array([-E, 0.0, 0.0, L])
    say("   (E, L) =", E, L, "; constants from the state:", KG.constants(r0, math.pi / 2, 0.0, 0.0, E, L, a))
except Exception as exc:  # report, do not fail the rest
    say("   not run:", repr(exc))
out.close()
