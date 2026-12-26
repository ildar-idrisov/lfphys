# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S30 design: the fine-beam tube (3B Scientific 1000904) in its Helmholtz coils (1000906): the coils' real field over the
orbit (finite section, elliptic integrals), the relativistic orbit in it with the Earth's field, the diameter read above
the gun, e/m by the student's formula; the makers' measured tables (3B UE3070700, PHYWE LEP 5.1.02, LD P6.1.3.1) against
it; the reading errors; the points of the lab (currents 0.02 A apart round each mark) and what a student gets from them. Checks: Biot-Savart on polygons, charge_motion (uniform field), the canonical angular momentum."""
from __future__ import annotations

import argparse
import math

import numpy as np
from scipy import constants as sc
from scipy.integrate import solve_ivp
from scipy.optimize import brentq
from scipy.special import ellipe, ellipk

from lfphys.core import spin_transport as ST

E, M, C, MU0 = sc.e, sc.m_e, sc.c, sc.mu_0
EM = E / M


def loop_B(R, rho, z, I=1.0):
    """(B_rho, B_z) of a circular loop (elliptic integrals)."""
    rho = np.abs(np.asarray(rho, float)); z = np.asarray(z, float)
    D = (R + rho) ** 2 + z * z
    d = (R - rho) ** 2 + z * z
    m = 4 * R * rho / D
    K, Ee = ellipk(m), ellipe(m)
    f = MU0 * I / (2 * math.pi * np.sqrt(D))
    Bz = f * (K + (R * R - rho * rho - z * z) / d * Ee)
    with np.errstate(divide="ignore", invalid="ignore"):
        Br = np.where(rho > 1e-9, f * z / np.where(rho > 1e-9, rho, 1) * (-K + (R * R + rho * rho + z * z) / d * Ee), 0.0)
    return Br, Bz


class Pair:
    """Two equal coils of N turns each, mean radius R, rectangular section (radial dr, axial dz), centres at +-s/2 on the
    axis z, in series."""

    def __init__(self, N, R, s, dr=0.0, dz=0.0, nq=4):
        x, w = np.polynomial.legendre.leggauss(nq)
        xs = [(R + 0.5 * dr * a, sg * s / 2 + 0.5 * dz * b, 0.25 * wa * wb * N)
              for a, wa in zip(x, w) for b, wb in zip(x, w) for sg in (1, -1)]
        self.R, self.z, self.w = (np.array(v) for v in zip(*xs))

    def Brz(self, rho, z):
        rho, z = np.asarray(rho, float), np.asarray(z, float)
        br, bz = loop_B(self.R, rho[..., None], z[..., None] - self.z)
        return (br * self.w).sum(-1), (bz * self.w).sum(-1)

    def A_phi(self, rho, z):
        from lfphys.core.em.induction import loop_A
        return (loop_A(self.R, np.asarray(rho, float)[..., None], np.asarray(z, float)[..., None] - self.z) * self.w).sum(-1)

    def B(self, p, I=1.0):
        rho = math.hypot(p[0], p[1])
        br, bz = self.Brz(np.array(rho), np.array(p[2]))
        c, s = (p[0] / rho, p[1] / rho) if rho > 0 else (1.0, 0.0)
        return I * np.array([br * c, br * s, bz])


COILS = {"3b": dict(N=124, R=0.1495, s=0.150, dr=0.012, dz=0.0233),   # 311/287 mm outer/inner diameter, 1.5 mm wire
         "phywe": dict(N=154, R=0.200, s=0.200), "ld": dict(N=130, R=0.150, s=0.150)}
GUN = -0.060                          # m: the anode's opening below the coils' centre (ASSUMED: bulb 160 mm, path to 120)


def orbit(U, I, pair, BE=np.zeros(3), gun=GUN, laps=0.5, tilt=0.0, rtol=1e-11, dense=False):
    """The beam from (0, gun, 0) along +x (turned by ``tilt`` rad about y towards +z), kinetic energy eU, curving
    upwards; returns the diameter read above the gun (the next crossing of x = 0) and the solution."""
    g = 1 + E * U / (M * C * C)
    u = C * math.sqrt(g * g - 1)                     # gamma v
    y0 = np.array([0, gun, 0, u * math.cos(tilt), 0, u * math.sin(tilt)], float)

    def rhs(t, y):
        gm = math.sqrt(1 + (y[3] ** 2 + y[4] ** 2 + y[5] ** 2) / C ** 2)
        v = y[3:] / gm
        # an electron turning upwards from +x: F = -e v x B, so B along +z gives F_y = -e (v_z B_x - v_x B_z) = + e v_x B_z
        a = -EM * np.cross(v, pair.B(y[:3], I) + BE)
        return np.concatenate([v, a])

    cross = lambda t, y: y[0]
    cross.direction = -1
    cross.terminal = laps == 0.5
    T = 2 * math.pi / (EM * abs(pair.B(np.zeros(3), I)[2])) * g
    s = solve_ivp(rhs, (0, T * (laps + 0.6)), y0, method="DOP853", rtol=rtol, atol=1e-13, events=cross,
                  dense_output=dense)
    top = s.y_events[0][0]
    return top[1] - gun, s


def current_for(U, r, pair, BE=np.zeros(3), gun=GUN):
    B = math.sqrt(2 * U / EM) / r
    I0 = B / pair.B(np.zeros(3))[2]
    return brentq(lambda I: orbit(U, I, pair, BE, gun, rtol=1e-9)[0] - 2 * r, 0.85 * I0, 1.2 * I0, xtol=1e-7)


def igrf(lat, lon, year, path):
    """(north, east, down) in T at the surface (geodetic latitude taken by the WGS 84 ellipsoid) from IGRF-14."""
    rows = [l.split() for l in open(path) if l[:2] in ("g ", "h ")]
    hdr = [l.split() for l in open(path) if l.startswith("g/h")][0]
    j = hdr.index("2025.0")
    dt = year - 2025.0
    a, f = 6378.137, 1 / 298.257223563
    phi = math.radians(lat); lam = math.radians(lon)
    e2 = f * (2 - f); Nn = a / math.sqrt(1 - e2 * math.sin(phi) ** 2)
    x, zc = Nn * math.cos(phi), Nn * (1 - e2) * math.sin(phi)
    r, th = math.hypot(x, zc), math.atan2(x, zc)
    ct, st = math.cos(th), math.sin(th)
    nmax = 13
    P = np.zeros((nmax + 1, nmax + 1)); dP = P.copy(); P[0, 0] = 1.0
    for n in range(1, nmax + 1):
        for m in range(0, n + 1):
            if n == m:
                k = 1.0 if n == 1 else math.sqrt((2 * n - 1) / (2 * n))
                P[n, m] = k * st * P[n - 1, m - 1]; dP[n, m] = k * (st * dP[n - 1, m - 1] + ct * P[n - 1, m - 1])
            else:
                q = math.sqrt(n * n - m * m); k = math.sqrt((n - 1) ** 2 - m * m) if n > 1 else 0.0
                p2, d2 = (P[n - 2, m], dP[n - 2, m]) if n > 1 else (0.0, 0.0)
                P[n, m] = ((2 * n - 1) * ct * P[n - 1, m] - k * p2) / q
                dP[n, m] = ((2 * n - 1) * (ct * dP[n - 1, m] - st * P[n - 1, m]) - k * d2) / q
    Br = Bt = Bp = 0.0
    for s in rows:
        n, m = int(s[1]), int(s[2])
        c = float(s[j]) + dt * float(s[j + 1])
        cs, sn = math.cos(m * lam), math.sin(m * lam)
        t = cs if s[0] == "g" else sn
        dt_ = -m * sn if s[0] == "g" else m * cs
        q = (6371.2 / r) ** (n + 2)
        Br += (n + 1) * q * c * t * P[n, m]; Bt -= q * c * t * dP[n, m]; Bp -= q * c * dt_ * P[n, m] / st
    psi = phi - (math.pi / 2 - th)
    N = -Bt * math.cos(psi) - Br * math.sin(psi)
    Z = -Br * math.cos(psi) + Bt * math.sin(psi)
    return np.array([N, Bp, Z]) * 1e-9


TAB_3B = {0.03: [2.66, 2.56, 2.47, 2.37, 2.29, 2.14], 0.04: [1.98, 1.91, 1.84, 1.77, 1.68, 1.61],
          0.05: [1.58, 1.53, 1.46, 1.42, 1.34, 1.25]}
U_3B = [300, 280, 260, 240, 220, 200]
TAB_PH = {0.03: [2.8, 2.7, 2.6, 2.5, 2.4, 2.3], 0.04: [2.1, 2.0, 1.9, 1.9, 1.8, 1.7], 0.05: [1.7, 1.6, 1.6, 1.5, 1.4, 1.4]}
TAB_LD = dict(zip([300, 290, 280, 270, 260, 250, 240, 230, 220, 210, 200],
                  [2.15, 2.10, 2.07, 2.03, 2.00, 1.97, 1.91, 1.88, 1.83, 1.79, 1.75]))

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--igrf", default="", help="IGRF-14 coefficient file (else the stated values)")
    a = ap.parse_args()
    P3 = Pair(**COILS["3b"])
    thin = Pair(124, 0.150, 0.150)
    k_form = 0.8 ** 1.5 * MU0 * 124
    print("(1) the coils' constant k (mT/A): the maker's formula with R 147.5 mm (tube's sheet)", round(k_form / 0.1475 * 1e3, 4),
          "; R 150 mm (coils' sheet)", round(k_form / 0.150 * 1e3, 4), "; the wound section (143.5-155.5 mm, 23.3 mm)",
          round(P3.B(np.zeros(3))[2] * 1e3, 4), "; the sheet's 3.7 mT at 5 A =", 0.74)
    # check: Biot-Savart on a 2000-gon for one loop off axis
    n = 4000; ph = 2 * math.pi * np.arange(n + 1) / n; Q = np.stack([0.15 * np.cos(ph), 0.15 * np.sin(ph), 0 * ph], 1)
    X = np.array([0.03, 0.05, 0.075]); mid = 0.5 * (Q[1:] + Q[:-1]); dl = np.diff(Q, axis=0); rv = X - mid
    bs = MU0 / (4 * math.pi) * np.sum(np.cross(dl, rv) / np.linalg.norm(rv, axis=1)[:, None] ** 3, 0)
    br, bz = loop_B(0.15, np.array(math.hypot(0.03, 0.05)), np.array(0.075))
    print("    check loop_B vs a 4000-gon: B_z", bz, bs[2], " B_rho", float(br), (bs[0] * .03 + bs[1] * .05) / math.hypot(.03, .05))
    print("(2) the field over the orbit's plane: B_z(rho, 0)/B0 - 1 (%):",
          {f"{r*100:.0f} cm": round(float(100 * (float(P3.Brz(np.array(r), np.array(0.0))[1]) / P3.B(np.zeros(3))[2] - 1)), 3)
           for r in (0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07, 0.08)})
    # check of the orbit in a uniform field against charge_motion and the closed form
    U = 300.0
    class Uni:
        def __init__(s, B): s.b = np.array([0, 0, B])
        def B(s, p, I=1.0): return I * s.b
    d, sol = orbit(U, 1.0, Uni(1.2e-3))
    g = 1 + E * U / (M * C * C); u = C * math.sqrt(g * g - 1)
    print("(3) uniform 1.2 mT, 300 V: 2r integrated", d, " closed form 2 gamma m v/(eB)", 2 * u / (EM * 1.2e-3),
          " non-relativistic", 2 * math.sqrt(2 * U / EM) / 1.2e-3)
    tau = math.pi / (EM * 1.2e-3)
    Us, xs = ST.charge_motion(-EM, [0, 0, 0], [0, 0, 1.2e-3], [g * C, u, 0, 0], [tau], c=C)
    print("    core.spin_transport.charge_motion after half a turn: y =", xs[0][2])
    I = current_for(300, 0.05, P3)
    d, sol = orbit(300, I, P3, laps=1.0, dense=True)
    t = np.linspace(0, sol.t[-1], 400); Y = sol.sol(t)
    Lz = M * (Y[0] * Y[4] - Y[1] * Y[3]) - E * np.hypot(Y[0], Y[1]) * I * P3.A_phi(np.hypot(Y[0], Y[1]), Y[2])
    p2 = np.sum(Y[3:] ** 2, 0)
    print("    in the coils' field (300 V, r 5 cm, I %.4f A): the canonical angular momentum's drift %.1e, |p| %.1e" % (
        I, np.ptp(Lz) / np.max(np.abs(Lz)), np.ptp(p2) / p2[0]))
    i1 = sol.t_events[0]
    xg = sol.sol(np.linspace(0, sol.t[-1], 20001)); 
    # where the beam comes back to the gun's height after a full turn: the miss
    j = np.argmin(np.hypot(xg[0], xg[1] - GUN) + 1e3 * (np.linspace(0, sol.t[-1], 20001) < 0.7 * sol.t[-1] / 1.6))
    print("    the full turn misses the gun by (x, y) mm:", np.round(1e3 * (xg[:2, j] - np.array([0, GUN])), 3))
    BEs = {}
    if a.igrf:
        for nm, la, lo in (("Moscow", 55.75, 37.62), ("Nicosia", 35.17, 33.36)):
            BEs[nm] = igrf(la, lo, 2026.98, a.igrf)
            b = BEs[nm]; print("(4) IGRF-14", nm, "N E D uT", np.round(b * 1e6, 2), "H", round(math.hypot(b[0], b[1]) * 1e6, 2), "F",
                               round(np.linalg.norm(b) * 1e6, 2), "I deg", round(math.degrees(math.atan2(b[2], math.hypot(b[0], b[1]))), 2))
    else:
        BEs = {"Moscow": np.array([17.0, 3.4, 49.8]) * 1e-6, "Nicosia": np.array([30.0, 2.6, 34.6]) * 1e-6}
    print("(5) the current for the mark, A, and e/m by e/m = 2U/(k I r)^2 (1e11 C/kg; reference %.4f)" % (EM / 1e11))
    k_man, k_150 = k_form / 0.1475, k_form / 0.150
    k0 = P3.B(np.zeros(3))[2]
    for r in (0.02, 0.03, 0.04, 0.05, 0.06):
        for U in (200, 250, 300):
            I0 = current_for(U, r, P3)
            row = [f"r {r*100:.0f} cm U {U} V: I {I0:.4f}", "e/m with k centre %.4f, k(150) %.4f, k(147.5) %.4f" % tuple(
                2 * U / (k * I0 * r) ** 2 / 1e11 for k in (k0, k_150, k_man))]
            for nm, b in BEs.items():
                H = math.hypot(b[0], b[1]); 
                Ip = current_for(U, r, P3, np.array([0, -b[2], +H])); Im = current_for(U, r, P3, np.array([0, -b[2], -H]))
                row.append(f"{nm} axis N/S: I {Ip:.4f}/{Im:.4f}, e/m {2*U/(k0*Ip*r)**2/1e11:.3f}/{2*U/(k0*Im*r)**2/1e11:.3f}")
            print("   ", "; ".join(row))
    print("(6) the makers' measured tables against the engine")
    def fits(tab, Ul, k, name, pair):
        for r, Is in tab.items():
            Is = np.array(Is, float); Ul_ = np.array(Ul, float)
            em = 2 * Ul_ / (k * Is * r) ** 2
            # through the origin U = alpha I^2; and the line I = s sqrt(U) - I_off (a constant field along the axis)
            alpha = np.sum(Ul_ * Is ** 2) / np.sum(Is ** 4)
            A = np.stack([np.sqrt(Ul_), np.ones(len(Ul_))], 1); (s, c), *_ = np.linalg.lstsq(A, Is, rcond=None)
            res = Is - A @ np.array([s, c]); sig = math.sqrt(res @ res / (len(Is) - 2)); cov = np.linalg.inv(A.T @ A) * sig ** 2
            print(f"    {name} r {r*100:.0f} cm: e/m through 0 {2*alpha/(k*r)**2/1e11:.3f}, spread {em.min()/1e11:.3f}-{em.max()/1e11:.3f};"
                  f" I = s sqrt(U) + c: c {c:+.3f} +- {math.sqrt(cov[1,1]):.3f} A, e/m from s {2/(k*r*s)**2/1e11:.2f} +- {2*math.sqrt(cov[0,0])/s*2/(k*r*s)**2/1e11:.2f};"
                  f" measured/engine current at 300 V {Is[0]/current_for(300, r, pair):.4f}")
    fits(TAB_3B, U_3B, k_man, "3B, k(147.5)", P3); fits(TAB_3B, U_3B, k0, "3B, k(section)", P3)
    PP = Pair(**COILS["phywe"]); fits(TAB_PH, U_3B, PP.B(np.zeros(3))[2], "PHYWE", PP)
    PL = Pair(**COILS["ld"]); kl = PL.B(np.zeros(3))[2]
    fits({0.04: list(TAB_LD.values())}, list(TAB_LD), kl, "LD, k 0.779", PL); fits({0.04: list(TAB_LD.values())}, list(TAB_LD), 0.67e-3, "LD, k 0.67 (LD's calibration)", PL)
    f = lambda s: Pair(130, 0.150, s).B(np.zeros(3))[2] - 0.67e-3
    print("    LD's calibration 0.67 mT/A would be a pair of its coils at a spacing of %.1f mm" % (1e3 * brentq(f, 0.15, 0.25)))
    print("(7) errors at U 300 V, r 5 cm: +1 mm in r -> e/m %.2f %%; +0.01 A -> %.2f %%; +1 V -> %.2f %%; relativity %.4f %% (at 10 kV %.2f %%)" % (
        100 * ((0.05 / 0.051) ** 2 - 1), 100 * ((I / (I + .01)) ** 2 - 1), 100 / 300, -100 * E * 300 / (2 * M * C * C), -100 * E * 1e4 / (2 * M * C * C)))
    for gun in (-0.05, -0.06, -0.07):
        print("    gun at %.0f mm below the centre: I(300 V, 5 cm) = %.4f A, I(300 V, 3 cm) = %.4f A" % (-gun * 1e3, current_for(300, 0.05, P3, gun=gun), current_for(300, 0.03, P3, gun=gun)))
    for tl in (2, 5, 10):
        d, s = orbit(300, I, P3, laps=1.0, tilt=math.radians(tl), dense=True)
        print("    the gun turned by %d deg out of the plane: the diameter reads %.2f mm (100.00), the helix's pitch %.1f mm" % (
            tl, d * 1e3, 1e3 * s.sol(2 * s.t_events[0][0])[2]))
    class Opp(Pair):
        """The pair with the second coil reversed (a wiring mistake)."""
        def __init__(self, **kw):
            super().__init__(**kw); self.w = self.w * np.sign(self.z)
    PO = Opp(**COILS["3b"]); ref = 2 * math.pi / (EM * k0 * I)
    rhs = lambda t, y: np.concatenate([y[3:], -EM * np.cross(y[3:], PO.B(y[:3], I))])
    wall = lambda t, y: math.sqrt(y[0] ** 2 + y[1] ** 2 + y[2] ** 2) - .080
    wall.terminal = True
    v0 = math.sqrt(2 * EM * 300)
    so = solve_ivp(rhs, (0, ref), [0, GUN, 0, v0, 0, 0], method="DOP853", rtol=1e-9, atol=1e-12, events=wall)
    print("(7b) one coil reversed (300 V, %.2f A): the beam reaches the bulb at x %.1f, y %.1f, z %.1f mm: not a circle, bent out of the plane by %.1f mm" % (I, *(1e3 * so.y[:3, -1]), 1e3 * so.y[2, -1]))
    so = solve_ivp(lambda t, y: np.concatenate([y[3:], -EM * np.cross(y[3:], P3.B(y[:3], -I))]), (0, ref), [0, GUN, 0, v0, 0, 0], method="DOP853", rtol=1e-9, atol=1e-12, events=wall)
    print("     the current reversed: the beam bends down and meets the bulb at x %.1f, y %.1f mm" % tuple(1e3 * so.y[:2, -1]))
    for cur in (0., .25, .5, .75, 1., 1.25):
        so = solve_ivp(lambda t, y: np.concatenate([y[3:], -EM * np.cross(y[3:], P3.B(y[:3], cur))]), (0, 2e-7), [0, GUN, 0, v0, 0, 0], method="DOP853", rtol=1e-9, atol=1e-12, events=wall)
        print("     300 V, %.2f A: %s" % (cur, "meets the bulb at x %.1f, y %.1f mm" % tuple(1e3 * so.y[:2, -1]) if len(so.t_events[0]) else "closes inside the bulb, 2r %.1f mm" % (1e3 * orbit(300, cur, P3)[0])))
    for Uv, vv in ((200, math.sqrt(2 * EM * 200)), (300, v0)):
        for cur in np.arange(.8, 1.4, .01):
            so = solve_ivp(lambda t, y: np.concatenate([y[3:], -EM * np.cross(y[3:], P3.B(y[:3], cur))]), (0, 1.2e-7), [0, GUN, 0, vv, 0, 0], method="DOP853", rtol=1e-9, atol=1e-12, events=[wall, lambda t, y: y[0]])
            if not len(so.t_events[0]):
                print("     %d V: the beam closes without touching the bulb from %.2f A (2r = %.0f mm)" % (Uv, cur, 1e3 * orbit(Uv, cur, P3)[0])); break
    print("(8) the electron: v(300 V) = %.3e m/s = %.4f c; B(5 cm) = %.3f mT; the turn %.1f ns" % (
        C * math.sqrt(1 - 1 / g ** 2), math.sqrt(1 - 1 / g ** 2), 1e3 * I * k0, 1e9 * 2 * math.pi * 0.05 / (C * math.sqrt(1 - 1 / g ** 2))))
    # the lab's own grid: 3 voltages, 3 marks, the axis north or south (Moscow), 5 currents 0.02 A apart round the mark
    be = BEs["Moscow"]; H = math.hypot(be[0], be[1]); vec = lambda sg: np.array([0, -be[2], sg * H])
    best, n = {1: [], -1: []}, 0
    print("(9) lab 4, Moscow, the grid of 0.02 A: per voltage, mark: the five currents; the diameters (mm) with the axis N | S")
    for U in (200, 250, 300):
        for r in (.03, .04, .05):
            Ic = round(current_for(U, r, P3) / .02) * .02; cs = [round(Ic + .02 * j, 2) for j in range(-2, 3)]
            row = []
            for sg in (1, -1):
                dd = np.array([orbit(U, i, P3, vec(sg), rtol=1e-9)[0] for i in cs]); n += len(cs)
                j = int(np.argmin(np.abs(dd - 2 * r))); best[sg].append((U, cs[j], r, dd[j] - 2 * r)); row.append(np.round(1e3 * dd, 1))
            print(f"    {U} V, {2e3*r:.0f} mm: {cs}: {row[0]} | {row[1]}", flush=True)
    for lab, k in (("k of the tube's sheet 0.756", k_man), ("k of the coils' sheet 0.743", k_150)):
        o = {sg: np.sum([2 * U * (k * i * r) ** 2 for U, i, r, _ in v]) / np.sum([(k * i * r) ** 4 for U, i, r, _ in v]) / 1e11 for sg, v in best.items()}
        m = [2 * U / (k * .5 * (i1 + i2) * r) ** 2 / 1e11 for (U, i1, r, _), (_, i2, _, _) in zip(best[1], best[-1])]
        al = {sg: [2 * U / (k * i * r) ** 2 / 1e11 for U, i, r, _ in v] for sg, v in best.items()}
        print(f"    {lab}: e/m from the slope of 2U against (B r)^2: N {o[1]:.3f}, S {o[-1]:.3f}, from the two directions' mean current {np.mean(m):.3f} (point by point {min(m):.3f}-{max(m):.3f}); single readings N {min(al[1]):.3f}-{max(al[1]):.3f}, S {min(al[-1]):.3f}-{max(al[-1]):.3f}")
    print("    the nearest current misses the mark by at most %.2f mm in the diameter; %d points" % (1e3 * max(abs(x[3]) for v in best.values() for x in v), n))
    d1 = [1e3 * orbit(300, i, P3, vec(1), rtol=1e-9)[0] for i in (1.5, 1.6)]
    print("    Explore's 0.1 A grid, 300 V, axis N: 2r %.1f mm at 1.5 A, %.1f at 1.6 A: between the marks" % tuple(d1))
    # the turn's time: it depends on the field, not on the speed (what a cyclotron uses)
    for U in (200, 250, 300):
        d, s_ = orbit(U, 1.8, P3, laps=1.0); print("(10) %d V, 1.80 A: 2r %.1f mm, speed %.3e m/s, the turn %.2f ns" % (U, d * 1e3, C * math.sqrt(1 - 1 / (1 + E * U / (M * C * C)) ** 2), 2e9 * s_.t_events[0][0]))
