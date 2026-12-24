# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S08's numbers by the built engine (AB4 step E-RIG): the design's §4.3 «Computed for this design» (ab4_mechanics.txt
(L)) reproduced with core.mechanics.rigid and each difference stated; then the same quantities with the kit's printed
data (LD Didactic, FIPI) and the read friction bands, the dynamometer's start jump and stick-slip, and the readings of a
dynamometer held otherwise than zeroed; after review R-RIG also the fitted pin's band, the slanted movable pulley and
the drag at an angle above the board. Assumptions are marked (no maker prints them).
Output: s08_numbers.txt beside this script (run in Docker: python lfphys/sources/rigid_2026-12-23/s08_numbers.py)."""

import argparse
import math
import os

import numpy as np

from lfphys.core import data_friction as DF
from lfphys.core.mechanics import rigid as R
from lfphys.theories.models import instruments_mechanical as IM

G = 9.81   # the design's (L) used 9.81


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "s08_numbers.txt"))
    a = ap.parse_args()
    L = []
    say = L.append

    say("(1) the design's (L), reproduced (g = 9.81 as there)")
    design = {(0.1, 0.02, 0): (0.5886, 83.3), (0.1, 0.02, 5): (0.6196, 79.2), (0.1, 0.05, 0): (0.7358, 66.7),
              (0.1, 0.05, 5): (0.7745, 63.3), (0.2, 0.02, 0): (1.0791, 90.9), (0.2, 0.05, 0): (1.2263, 80.0),
              (0.5, 0.02, 0): (2.5506, 96.2), (0.5, 0.05, 0): (2.6978, 90.9)}
    for (load, mp, loss), (Fd, etad) in design.items():
        if loss:
            # the design's «5 % axle loss» F = (W + m_p g) / (2 (1 - 0.05)) is not a physical model: the axle radius
            # over the sheave's that gives the same pull, for the line contact at mu 0.3
            F = Fd
            say(f"   movable {1000*load:.0f} g on a {1000*mp:.0f} g pulley, «5 % axle loss»: design {Fd:.4f} N, "
                f"{etad:.1f} %: a parametrisation, see (2)")
            continue
        p = R.Tackle(moving=[R.Sheave(0.025, mp)], g=G).pull(load)
        say(f"   movable {1000*load:.0f} g on a {1000*mp:.0f} g pulley: F = {p['F']:.4f} N (design {Fd:.4f}, "
            f"diff {p['F'] - Fd:+.1e} N), efficiency {100*p['efficiency']:.1f} % (design {etad:.1f} %)")
    for mu, ang, etad in ((0.25, 10, 41.4), (0.25, 20, 59.3), (0.25, 30, 69.8), (0.25, 45, 80.0), (0.35, 10, 33.5),
                          (0.35, 20, 51.0), (0.35, 30, 62.3), (0.35, 45, 74.1)):
        e = R.Incline(ang, G).steady_pull(R.Block(0.1, R.Friction(mu)))["efficiency"]
        say(f"   incline mu {mu}, {ang:2d} deg: efficiency {100*e:.2f} % (design {etad:.1f} %)")
    for W1, W2, dd in ((1.0, 1.0, 1.00), (2.0, 1.0, 1.40)):
        lev = R.Lever(R.Bar(0.5 / G, 0.5), R.Pivot(0.002, R.Friction(0.2)),
                      [R.Weight(-0.1, W1 / G), R.Weight(0.1 * W1 / W2, W2 / G)], g=G)
        b = lev.band(1)
        h = 500 * (b["hi"] - b["lo"])
        bw = R.Lever(lev.bar, R.Pivot(0.002, R.Friction(0.2), contact="worn"), lev.loads, g=G).band(1)
        hw = 500 * (bw["hi"] - bw["lo"])
        bf = R.Lever(lev.bar, R.Pivot(0.002, R.Friction(0.2), contact="fitted"), lev.loads, g=G).band(1)
        hf = 500 * (bf["hi"] - bf["lo"])
        say(f"   lever {W1} N and {W2} N, a 2 mm pin at mu 0.2 (+ the bar's 0.5 N): the band +-{h:.3f} mm of the "
            f"second arm with a line contact (design +-{dd:.2f} mm, {100*(h/dd-1):+.2f} %: mu r N against the friction "
            f"circle r mu/sqrt(1+mu^2)); a run-in pin +-{hw:.3f} mm (x 4/pi), a fitted pin +-{hf:.3f} mm (x pi/2): the "
            f"design's value lies inside the contacts' range")

    say("")
    say("(2) the kit: LD 340 911 (effective diameter 50 mm, «friction bearing», «Plug and socket diameter: 4 mm "
        "each»), its mass and mu not printed: ASSUMED 20-50 g and plastic on steel mu 0.2-0.4, the 4 mm plug pin "
        "taken as the journal (r 2 mm, ASSUMED), the line contact (and the run-in pin x 4/pi)")
    costs = {}
    for mp in (0.02, 0.05):
        F0 = R.Tackle(moving=[R.Sheave(0.025, mp)], g=G).pull(0.1)["F"]
        for mu in (0.0, 0.2, 0.4):
            for contact in ("line", "worn"):
                if mu == 0 and contact == "worn":
                    continue
                sh = R.Sheave(0.025, mp, R.Pivot(0.002, R.Friction(mu), contact=contact))
                p = R.Tackle(moving=[sh], g=G).pull(0.1)
                pf = R.Tackle(moving=[sh], fixed=[R.Sheave(0.025, mp, sh.pivot)], g=G).pull(0.1)
                if mu > 0:
                    costs.setdefault(mp, []).append(p["F"] / F0 - 1)
                say(f"   movable pulley {1000*mp:.0f} g, mu {mu} ({contact}), load 100 g: F {p['F']:.4f} N "
                    f"({100*(p['F']/F0-1):+.2f} % for the axle), efficiency {100*p['efficiency']:.1f} %; with a fixed "
                    f"one above it (the pull down) {pf['F']:.4f} N, {100*pf['efficiency']:.1f} %")
    say("   so the movable pulley's axle adds " + "; ".join(
        f"{100*min(c):.2f} to {100*max(c):.2f} % at {1000*mp:.0f} g" for mp, c in costs.items()) +
        f" to the pull (a 2 mm journal radius in a 25 mm sheave, ASSUMED), against the design's «5 % axle loss» "
        f"(the end of its estimate 0-5 %: +{100*(1/0.95-1):.2f} % of the pull); the pulley's own weight dominates "
        f"(66.7 % at 50 g)")
    for mp in (0.02, 0.05):
        sm = R.Sheave(0.025, mp, R.Pivot(0.002, R.Friction(0.3)))
        sl = R.Sheave(0.050, 2 * mp, R.Pivot(0.002, R.Friction(0.3)))
        tk = R.Tackle(moving=[sm, sl], fixed=[sm, sl], g=G, max_load=IM.PARTS["ld_34223"]["max_load"])
        for load in (0.1, 0.2, 0.4):
            p = tk.pull(load)
            b = tk.band(load)
            say(f"   block and tackle 2 + 2 (LD 342 23: 50 and 100 mm pulleys, ASSUMED {1000*mp:.0f}/{2000*mp:.0f} g, "
                f"mu 0.3), load {1000*load:.0f} g: F {p['F']:.4f} N (ideal {p['ideal']:.4f}), efficiency "
                f"{100*p['efficiency']:.1f} %; it holds between {b['lower']:.4f} and {b['upper']:.4f} N")
    say("")
    say("(3) the lever: LD 342 60 (1.04 m, ball bearing «reacts at a torque of approx. 0.2 N/cm», read 0.2 N cm); the "
        "aluminium lever 340 841 on the 4 mm axle 340 811 (its 23.8 g DERIVED from 2.70 g/cm3, an aluminium pin hole "
        "on steel mu ASSUMED 0.3-0.6)")
    for W2, x1 in ((0.5, 0.2), (1.0, 0.2), (2.0, 0.2)):
        lev = R.Lever(R.Bar(0.2, 1.04), R.Pivot(threshold=IM.PARTS["ld_34260"]["threshold_torque"]),
                      [R.Weight(-x1, 1.0 / G), R.Weight(x1 / W2, W2 / G)], g=G)
        b = lev.band(1)
        say(f"   LD 342 60, 1 N at {100*x1:.0f} cm and {W2} N: balance at {100*b['balance']:.2f} cm, the band "
            f"+-{500*(b['hi']-b['lo']):.2f} mm (the threshold alone: 0.002 / W2)")
    for mu in (0.3, 0.6):
        lev = R.Lever(R.Bar(0.0238, 0.40), R.Pivot(0.002, R.Friction(mu)),
                      [R.Weight(-0.1, 0.1), R.Weight(0.2, 0.05)], g=G)
        b = lev.band(1)
        say(f"   340 841 on 340 811, mu {mu}: 100 g at 10 cm and 50 g: balance {100*b['balance']:.2f} cm, band "
            f"+-{500*(b['hi']-b['lo']):.3f} mm (lines 1 cm apart: invisible; the scale's 1 cm is the student's limit)")
    lev = R.Lever(R.Bar(0.0238, 0.40, (0.05, 0.0)), R.Pivot(0.002, R.Friction(0.3)),
                  [R.Weight(-0.1, 0.1), R.Weight(0.2, 0.05)], g=G)
    b = lev.band(1)
    say(f"   the same lever hung 5 cm off its centre (its own weight's moment 0.0238 g 0.05): balance "
        f"{100*b['balance']:.2f} cm instead of 20.00 (the «lever's own weight» way)")
    for phi in (0.0, 20.0, 40.0):
        lev = R.Lever(R.Bar(0.0238, 0.40), R.Pivot(0.002, R.Friction(0.3)),
                      [R.Weight(-0.1, 0.1), R.Pull(-0.05, 1.0, direction=phi)], g=G)
        b = lev.band(1, "force")
        say(f"   a dynamometer pulling up at 5 cm on the load's side, {phi:.0f} deg from the vertical: "
            f"F {b['balance']:.4f} N (band "
            f"{b['lo']:.4f}-{b['hi']:.4f}); F cos phi {b['balance']*math.cos(math.radians(phi)):.4f} N")

    say("")
    say("(4) the incline with the read friction (DF: both nominal pairs from one class measurement, wood on wood "
        "0.28/0.17 with the band of read values mu_k 0.17-0.48; wood on felt 0.29/0.22, read once, its band "
        "IM.friction_band ASSUMED: mu_k 0.22-0.62): the efficiency with mu_k (the mean reading) and with mu_s (the "
        "start's reading)")
    for surf in ("wood_wood", "wood_felt"):
        ms, mk = DF.pair(surf)
        lo, hi = IM.friction_band(surf, "high")[1], IM.friction_band(surf, "low")[1]
        for ang in (10, 20, 30, 45):
            inc = R.Incline(ang, G)
            p = inc.steady_pull(R.Block(0.1, R.Friction(ms, mk)))
            e_lo = inc.steady_pull(R.Block(0.1, R.Friction(max(lo, mk), lo)))["efficiency"]
            e_hi = inc.steady_pull(R.Block(0.1, R.Friction(hi, hi)))["efficiency"]
            say(f"   {surf} {ang:2d} deg: efficiency {100*p['efficiency']:.1f} % (mu_k band {100*e_lo:.1f}-"
                f"{100*e_hi:.1f} %), read at the start {100*p['efficiency_start']:.1f} %; "
                f"holds by itself: {'yes' if p['hold'] == 0 else 'no'}")

    say("")
    say("(5) the dynamometer's start jump and stick-slip (§4.3 Watch): the PASCO block (110 g, wood and felt) and "
        "FIPI's "
        "block (50 g) + loads, dragged up the board at 5 cm/s through the school 4 N (k 40 N/m, ASSUMED scale 10 cm, "
        "moving 6 g + spring 2 g; zeroed hanging) and LD 314 161 (k 50 N/m; zeroed as used, its sheet), held along "
        "the board; the peak lies k (A - Delta) above the reading at the slip's start")
    for key in ("school_4n", "ld_314161"):
        d = IM.Dynamometer(key, g=G)
        for surf, m, ang in (("wood_wood", 0.110, 0), ("wood_felt", 0.110, 0), ("wood_wood", 0.250, 0),
                             ("wood_wood", 0.250, 20), ("wood_wood", 0.110, 30)):
            ms, mk = DF.pair(surf)
            inc = R.Incline(ang, G)
            blk = R.Block(m, R.Friction(ms, mk))
            sl = d.drag(inc, blk, 0.05, 4.0)
            slips = [t for k_, t in sl.events if k_ == "slip"]
            M = m + d.moving_mass + d.spring_mass / 3
            N = m * G * inc.cos
            Wt = (m + d.moving_mass + d.spring_mass / 2) * G * inc.sin
            c = R.stick_slip_cycle(M, d.k, 0.05, N, ms, mk, Wt)
            zero = sl.spring_force(0.0) - d.trace(sl, [0.0])[0]   # what the zero setting takes off
            ts = np.linspace(0, 4.0, 8001)
            tr = d.trace(sl, ts)
            per = np.diff(slips)
            say(f"   {key}, {surf}, {1000*m:.0f} g, {ang} deg: first slip at {slips[0]:.3f} s, reading then "
                f"{c['F_start'] - zero:.3f} N, its peak {tr.max():.3f} N (closed form {c['F_peak'] - zero:.3f}), "
                f"trough {tr[ts > slips[0]].min():.3f} N; period {per.mean() if len(per) else float('nan'):.4f} s "
                f"(closed form {c['period']:.4f}), the slide per cycle {1000*c['advance']:.2f} mm; mean "
                f"{sl.mean_force(slips[1], slips[-1]) - zero:.3f} N (W_t + mu_k N - w = {c['F_mean'] - zero:.3f}); "
                f"swing {tr[ts > slips[0]].max() - tr[ts > slips[0]].min():.3f} N = "
                f"{(tr[ts > slips[0]].max() - tr[ts > slips[0]].min()) / d.division:.1f} divisions; peak - start "
                f"{c['F_peak'] - c['F_start']:.3f} N = k (A - Delta) "
                f"({100 * (c['F_peak'] - c['F_start']) / (c['F_start'] - zero):+.0f} % of the start's reading); "
                f"thread {'taut' if c['taut'] else 'SLACK in the slip (closed form n/a)'}")

    say("")
    say("(6) a dynamometer held otherwise than zeroed (w = (m_h + m_s/2) g; ASSUMED masses with their bands)")
    for key in ("school_4n", "school_1n", "ld_314141", "ld_314161"):
        a_ = IM.ASSUMED[key]
        ws = []
        for i in (0, 1, 2):
            d = IM.Dynamometer(key, moving_mass=a_["moving_mass"][i], spring_mass=a_["spring_mass"][i], g=G)
            ws.append(d.w)
        how = ("its default (LD's sheet) is zeroed as used: no offset; zeroed hanging instead" if key.startswith("ld")
               else "zeroed hanging (the default)")
        say(f"   {key}: w {ws[0]:.4f} N (band {ws[1]:.4f}-{ws[2]:.4f}) = {ws[0]/d.division:.2f} divisions; {how} "
            f"and used horizontally it reads low by w, pulled upwards over a fixed pulley (hook up) by 2w = "
            f"{2*ws[0]:.4f} N")

    say("")
    say("(7) the slanted ways (review R-RIG S-8): a single movable pulley (LD 340 911, ASSUMED 50 g, mu 0.3, the 4 mm "
        "pin) with 100 g, its free end pulled at phi from the vertical; the 110 g block on wood (0.28/0.17) dragged "
        "at 5 cm/s through the school 4 N held at beta above the board")
    sh = R.Sheave(0.025, 0.05, R.Pivot(0.002, R.Friction(0.3)))
    for phi in (0.0, 15.0, 30.0, 45.0):
        p = R.Tackle(moving=[sh], pull_angle=phi, g=G).pull(0.1)
        say(f"   movable pulley, phi {phi:.0f} deg: F {p['F']:.4f} N, F cos phi "
            f"{p['F'] * math.cos(math.radians(phi)):.4f} N, the dead end at {p.get('dead_end_angle', 0.0):.2f} deg; "
            f"frictionless and massless W/(2 cos phi) {0.1 * G / (2 * math.cos(math.radians(phi))):.4f} N")
    d = IM.Dynamometer("school_4n", g=G)
    ms, mk = DF.pair("wood_wood")
    for ang in (0.0, 10.0):
        for beta in (0.0, 15.0, 30.0):
            inc = R.Incline(ang, G)
            sl = d.drag(inc, R.Block(0.110, R.Friction(ms, mk)), 0.05, 4.0, pull_angle=beta)
            slips = [t for k_, t in sl.events if k_ == "slip"]
            tr = d.trace(sl, slips[:1])
            st = inc.steady_pull(R.Block(0.110, R.Friction(ms, mk)), beta)
            zero = sl.spring_force(0.0) - d.trace(sl, [0.0])[0]
            psi = 90.0 - ang - beta
            say(f"   drag at {beta:.0f} deg above a {ang:.0f} deg board (zeroed hanging, held at {psi:.0f} deg from "
                f"the downward vertical): the thread's pull at the start {st['start']:.3f} N (its F cos beta "
                f"{st['start'] * math.cos(math.radians(beta)):.3f} N), the reading then {tr[0]:.3f} N (the static "
                f"reading of that pull {d.read(st['start'], psi).value:.3f} N); the mean reading "
                f"{sl.mean_force(slips[1], slips[-1]) - zero:.3f} N (the steady drag's pull {st['drag']:.3f} N); "
                f"efficiency by the steady drag {100 * st['efficiency']:.1f} % (0 on a level board)")

    with open(a.out, "w") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
