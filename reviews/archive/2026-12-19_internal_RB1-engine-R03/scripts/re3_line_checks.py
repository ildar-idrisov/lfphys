"""Review R-E3 (2026-12-19): independent checks of ``lfphys.core.quantum.line_spectrum`` on what its unit tests leave out.

1. ``parseval_flux`` (no unit test calls it): a free packet on a window periodic in x (the line spans the whole
   periodic line, so ``angular_propagate`` with pad = 1 is the exact periodic continuation), the run's own
   time-integrated flux through a plane dz beyond the line (``LineRun`` planes, centred difference of order 16)
   against the energy route; and the same with the 2 pi hbar factor or the energy weights changed (what a test would
   catch).
2. ``far_field`` with ``dF`` (the outgoing part per angle) and with ``weights`` (no unit test passes either): an
   outgoing plus a returning Gaussian beam on a line, F and dF from their angular spectra by direct quadrature;
   the far field of the outgoing beam alone in closed form sqrt(hbar/(2 pi m)) k cos(theta) a+(k sin theta).
3. ``raised_cosine``: values at the ends, the plateau, symmetry.
4. ``check_free``: (a) an absorbing obstacle beyond the line but outside the span in x; (b) a non-uniform absorber
   (an absorbing strip) beyond the line inside the span; (c) a vector potential inside the face layer (the label);
   (d) the far-field line of W1's back mask (gap 4 behind the plate's exit face).
5. Sign conventions: a plane wave tilted towards +x gives a far field peaked at theta > 0; a packet's F_E carries
   e^{+iEt/hbar}.

Usage: python re3_line_checks.py
"""
from __future__ import annotations

import argparse
import math

import numpy as np

K0 = 2 * math.pi
E0 = 0.5 * K0 * K0


def check_parseval():
    from lfphys.core.quantum import line_spectrum as LS
    from lfphys.core.quantum import schrodinger_nd as S
    h = 1 / 8
    g = S.Grid((192, 384), h, center=(0.0, 0.0))  # x: 24 lambda, periodic; z: 48 lambda
    W = S.absorbing_layer(g, 1, "high", 8.0, 4 * E0, 4) + S.absorbing_layer(g, 1, "low", 8.0, 4 * E0, 4)
    H = S.Hamiltonian(g, W=W)
    op = S.SplitOperator(H, 0.1 / E0, force_cpu=True, why="review R-E3")
    psi = g.gaussian((0.0, -9.0), (1.3, K0), (2.0, 1.0))
    z = g.axes[1]
    iz = int(np.argmin(np.abs(z - 0.0)))
    dz_idx = 16  # 2 lambda
    Es = np.linspace(0.15, 2.6, 800) * E0
    rec = LS.LineRecorder(g, 1, iz, Es, order=16)
    rec.check_free(H)
    run = LS.LineRun(op, psi, lines=[rec], planes=[(1, iz + dz_idx)], order=16)
    nsteps = int(round(5.0 / op.dt))
    run.advance(nsteps)
    D = run.flux[0]
    dz = float(z[iz + dz_idx] - z[iz])
    T_rec = rec.t_last - rec.t_first
    P = LS.parseval_flux(rec, dz, pad=1)
    peak = float(np.max(np.abs(D)))
    out = [f"1. parseval_flux: free packet (sigma 2, 1; k = (1.3, 2 pi), start z = -9), line z = {rec.z:.3f}, plane dz = {dz:.3f}, "
           f"{Es.size} energies {Es[0]/E0:.2f}..{Es[-1]/E0:.2f} E0 (dE = {(Es[1]-Es[0])/E0:.4f} E0; 2 pi / T = "
           f"{2*math.pi/T_rec/E0:.4f} E0, T = {T_rec:.2f}); norm left {run.norm():.1e}",
           f"   max |P - D| / peak = {np.max(np.abs(P - D)) / peak:.2e};  total (sum P - sum D) / sum D = "
           f"{(P.sum() - D.sum()) / D.sum():.2e}"]
    # what a unit test of parseval_flux would catch: the 2 pi hbar factor, and plain (unweighted) energy sums
    w = LS.energy_weights(rec.energies)
    P_no2pi = sum(w[i] * rec.flux_at(i, dz, pad=1) for i in range(Es.size))
    P_now = sum(1.0 / (2 * math.pi) * rec.flux_at(i, dz, pad=1) for i in range(Es.size))
    out.append(f"   without 1/(2 pi hbar): max |P - D| / peak = {np.max(np.abs(P_no2pi - D)) / peak:.2e}; "
               f"without the trapezoid weights: {np.max(np.abs(P_now - D)) / peak:.2e}")
    # the same through the padded route (pad 4): the line spans the periodic window, padding breaks the periodicity
    P4 = LS.parseval_flux(rec, dz, pad=4)
    out.append(f"   pad 4 (the zero-padded route on a line that spans a periodic window): max |P - D| / peak = "
               f"{np.max(np.abs(P4 - D)) / peak:.2e}")
    return out


def check_far_field_outgoing():
    from lfphys.core.quantum import line_spectrum as LS
    k = K0
    x = np.arange(-40.0, 40.0, 1 / 16)
    q = np.linspace(-0.999 * k, 0.999 * k, 8001)
    dq = q[1] - q[0]
    kz = np.sqrt(k * k - q * q)

    def ap(qq):  # the outgoing beam's angular spectrum: centred at 20 deg, phase linear in q (a beam off the origin)
        return np.exp(-((qq - k * math.sin(math.radians(20))) * 3.0) ** 2) * np.exp(-1j * qq * 2.0)

    def am(qq):  # a returning beam at -35 deg
        return 0.3j * np.exp(-((qq + k * math.sin(math.radians(35))) * 2.5) ** 2) * np.exp(1j * qq * 4.0)

    E = np.exp(1j * np.outer(x, q)) * dq / (2 * math.pi)
    F = E @ (ap(q) + am(q))
    dF = E @ (1j * kz * (ap(q) - am(q)))
    th = np.radians(np.linspace(-70, 70, 141))
    ref = math.sqrt(1 / (2 * math.pi)) * k * np.cos(th) * ap(k * np.sin(th))
    ref_all = math.sqrt(1 / (2 * math.pi)) * k * np.cos(th) * (ap(k * np.sin(th)) + am(k * np.sin(th)))
    A_out = LS.far_field(F, x, k, th, dF=dF)
    A_all = LS.far_field(F, x, k, th)
    scale = float(np.max(np.abs(ref)))
    w = LS.raised_cosine(x, x[0], x[-1], 6.0)
    A_w = LS.far_field(F, x, k, th, weights=w, dF=dF)
    out = ["2. far_field: an outgoing beam (20 deg) plus a returning one (-35 deg) on a line, F and dF by quadrature",
           f"   with dF (outgoing part per angle) against a+ in closed form: max |A - ref| / max|ref| = "
           f"{np.max(np.abs(A_out - ref)) / scale:.2e}",
           f"   without dF against a+ + a-: {np.max(np.abs(A_all - ref_all)) / scale:.2e}",
           f"   with a 6-lambda raised-cosine taper (the beams far inside the span) and dF: "
           f"{np.max(np.abs(A_w - ref)) / scale:.2e}"]
    # a sign error in the dF branch would return the returning beam: how far off is it
    A_bad = math.sqrt(1 / (2 * math.pi)) * k * np.cos(th) * 0.5 * (
        (np.exp(-1j * np.outer(k * np.sin(th), x)) @ F) * (x[1] - x[0])
        - (np.exp(-1j * np.outer(k * np.sin(th), x)) @ dF) * (x[1] - x[0]) / (1j * k * np.cos(th)))
    out.append(f"   (the dF branch with its sign flipped would give a returning-beam far field: "
               f"{np.max(np.abs(A_bad - ref)) / scale:.2e} off)")
    # sign convention: the outgoing beam was built at +20 deg
    i_peak = int(np.argmax(np.abs(A_out)))
    out.append(f"5a. the outgoing beam built with q = +k sin 20 deg peaks at theta = {np.degrees(th[i_peak]):.0f} deg")
    return out


def check_raised_cosine():
    from lfphys.core.quantum import line_spectrum as LS
    x = np.linspace(-10, 10, 2001)
    w = LS.raised_cosine(x, -10.0, 10.0, 4.0)
    out = ["3. raised_cosine(x, -10, 10, width 4):"]
    out.append(f"   w(-10) = {w[0]:.3g}, w(-8) = {w[np.argmin(np.abs(x + 8))]:.6f}, w(-6) = "
               f"{w[np.argmin(np.abs(x + 6))]:.6f}, plateau min {w[np.abs(x) <= 6].min():.6f}, "
               f"symmetric {np.array_equal(w, w[::-1])}, outside [lo, hi]: "
               f"{LS.raised_cosine(np.array([-10.1, 10.1]), -10.0, 10.0, 4.0)}")
    out.append(f"   width 0: hard cut {LS.raised_cosine(np.array([-10.0, 0.0, 10.0, 10.01]), -10.0, 10.0, 0.0)}")
    return out


def check_free_cases():
    from lfphys.codes import code_of
    from lfphys.core.quantum import line_spectrum as LS
    from lfphys.core.quantum import schrodinger_nd as S
    from lfphys.core.quantum.scene import smooth_interval
    out = ["4. check_free:"]
    h = 1 / 8
    g = S.Grid((321, 241), h, center=(0.0, 0.0))  # x: +-20, z: +-15
    x, z = g.axes
    Wz = S.absorbing_layer(g, 1, "high", 6.0, 4 * E0, 4) + S.absorbing_layer(g, 1, "low", 6.0, 4 * E0, 4)
    Wx = S.absorbing_layer(g, 0, "high", 4.0, 2 * E0) + S.absorbing_layer(g, 0, "low", 4.0, 2 * E0)
    plate = 2.5 * E0 * smooth_interval(z, -0.5, 0.5, 0.2)[None, :] * (1 - smooth_interval(x, -0.6, 0.6, 0.2)[:, None])
    iz = int(np.argmin(np.abs(z - 2.0)))
    span = (-10.0, 10.0)

    def verdict(H, span=span, to=None, label=""):
        rec = LS.LineRecorder(g, 1, iz, [E0], span=span, order=16)
        try:
            r = rec.check_free(H, to=to)
            return f"   {label}: accepted {r}"
        except ValueError as e:
            return f"   {label}: refused [{code_of(e)}] {getattr(e, 'data', {})}"

    out.append(verdict(S.Hamiltonian(g, V=plate, W=Wz + Wx), label="(0) the plate, a planar face layer (control)"))
    # (a) an absorbing obstacle beyond the line, outside the span in x (x in 12..15, z in 4..6)
    obst = 3 * E0 * smooth_interval(x, 12.0, 15.0, 0.2)[:, None] * smooth_interval(z, 4.0, 6.0, 0.2)[None, :]
    out.append(verdict(S.Hamiltonian(g, V=plate + obst, W=Wz + Wx),
                       label="(a) a reflecting block beyond the line at x 12..15 (outside the span +-10), z 4..6"))
    out.append(verdict(S.Hamiltonian(g, V=plate + obst, W=Wz + Wx), span=(-15.5, 15.5),
                       label="(a') the same with the span +-15.5 (reaching the block's x)"))
    # (b) an absorbing strip beyond the line across part of the span (not planar, not at the face)
    strip = 2 * E0 * smooth_interval(x, -3.0, 3.0, 0.2)[:, None] * smooth_interval(z, 6.0, 7.0, 0.2)[None, :]
    out.append(verdict(S.Hamiltonian(g, V=plate, W=Wz + Wx + strip), label="(b) an absorbing strip x -3..3, z 6..7"))
    # (b') an absorbing strip spanning the whole span uniformly at z 6..7, then free, then the face: a second "face"
    slab = 2 * E0 * smooth_interval(z, 6.0, 7.0, 0.2)[None, :] * np.ones_like(x)[:, None]
    out.append(verdict(S.Hamiltonian(g, V=plate, W=Wz + Wx + slab),
                       label="(b') a uniform absorbing slab z 6..7 across the whole width, free again, then the face"))
    # (c) a vector potential inside the face layer only
    from lfphys.core.quantum.schrodinger_nd import VectorPotential  # noqa: F401  (only to show the class exists)
    Ad = {"V": plate, "W": Wz + Wx}
    out.append(verdict(Ad, label="(c0) the same scene as a dict of arrays"))
    return out


def check_back_mask_line():
    """W1's back1_zf4: the mask 1 lambda behind the exit face (w/2 + 1 .. w/2 + 2), the line w/2 + 4; S1's plate."""
    import os
    import sys
    sys.path.insert(0, "/lf/lfphys/sources/explore_RB1_2026-12-14")  # root path: the repository at /lf
    os.environ.setdefault("LFPHYS_NO_GPU", "1")
    import r03_floor_bench as B
    from lfphys.codes import code_of
    from lfphys.core.quantum import line_spectrum as LS
    from lfphys.core.quantum import schrodinger_nd as S
    out = ["4d. W1's back mask (1 lambda behind the exit face) with S1's smooth faces; lines at w/2 + gap:"]
    p = B.params(zwin=[-27.5, 18.5], abs_wh=8.0, faces=[-19.0, 10.0], abs_wz=8.0, abs_Wz=4.0, abs_pz=4,
                 closure="back", mask_gap=1.0, mask_t=1.0, mask_over=0.5, energies=[1.0])
    g, _ = B.build(p)
    z = g.axes[1]
    for config in ("ABC", "A", "0"):
        V, W = B.potentials(p, g, config)
        H = S.Hamiltonian(g, V=V, W=W)
        for gap in (1.5, 2.5, 3.0, 4.0):
            i_f = int(np.argmin(np.abs(z - (0.5 * p["w"] + gap))))
            rec = LS.LineRecorder(g, 1, i_f, [E0], span=(-18.0, 18.0), order=16)
            try:
                rec.check_free(H)
                v = "accepted"
            except ValueError as e:
                v = f"refused [{code_of(e)}] what {e.data['what']} at {e.data['at']:.3f}"
            out.append(f"   closure {config:3s} gap {gap}: line z = {rec.z:.3f}: {v}")
    return out


def check_vector_potential_label():
    from lfphys.codes import code_of
    from lfphys.core.quantum import line_spectrum as LS
    from lfphys.core.quantum import schrodinger_nd as S
    g = S.Grid((64, 241), 1 / 8, center=(0.0, 0.0))
    z = g.axes[1]
    Wz = S.absorbing_layer(g, 1, "high", 6.0, 4 * E0, 4)
    iz = int(np.argmin(np.abs(z - 2.0)))

    class FakeA:  # a uniform A_x inside the face layer only, as arrays the check reads (H.A_arrays())
        pass
    H = S.Hamiltonian(g, W=Wz)
    Ax = np.where(z[None, :] > 10.0, 0.5, 0.0) * np.ones((64, 1))
    H.A = FakeA()
    H._A = (Ax, np.zeros_like(Ax))
    rec = LS.LineRecorder(g, 1, iz, [E0], order=16)
    try:
        rec.check_free(H)
        return ["4c. a vector potential inside the face layer: accepted"]
    except ValueError as e:
        return [f"4c. a vector potential (A_x = 0.5) inside the face layer only: refused [{code_of(e)}] labelled "
                f"what = {e.data['what']!r} at {e.data['at']:.3f}"]


def check_time_sign():
    """5b. A 1-D-like packet moving +z: F_E at the line peaks at E ~ its energy only with e^{+iEt}."""
    from lfphys.core.quantum import line_spectrum as LS
    from lfphys.core.quantum import schrodinger_nd as S
    g = S.Grid((4, 96), (0.25, 1 / 16), center=(0.0, 3.0))
    iz = int(np.argmin(np.abs(g.axes[1] - 3.0)))
    Es = np.linspace(0.6, 1.4, 9) * E0
    rec = LS.LineRecorder(g, 1, iz, Es, order=0)
    gz = S.Grid((96,), 1 / 16, center=(3.0,))
    dt = 0.1 / E0
    for n in range(int(10 / dt) + 1):
        rec.sample(np.broadcast_to(gz.free_gaussian(n * dt, (-22.0,), (K0,), (2.0,))[None, :], g.shape), n * dt)
    a = np.abs(rec.F[:, 0])
    return [f"5b. |F_E| of a packet of mean energy ~E0 over E/E0 = 0.6..1.4: " + " ".join(f"{v:.2e}" for v in a)
            + f"  (largest at E/E0 = {Es[int(np.argmax(a))]/E0:.1f})"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.parse_args()
    for fn in (check_parseval, check_far_field_outgoing, check_raised_cosine, check_free_cases, check_back_mask_line,
               check_vector_potential_label, check_time_sign):
        for line in fn():
            print(line, flush=True)


if __name__ == "__main__":
    main()
