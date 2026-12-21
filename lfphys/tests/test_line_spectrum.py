# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""lfphys.core.quantum.line_spectrum (RB1 design §4 C3): a free packet's line spectrum F_E against its closed form
(exactly, and with one quadrature over the transverse wavenumber), the angular spectrum's composition and its far-field
normalisation, the outgoing part (with its grazing cut ``kz_min``), the far field with the normal derivative and with a
taper against a closed form, the taper's values, the trapezoid weights in energy, the refusal of a line that is not in
free space (over the whole width, the face layer's shape) and the faces' reflection against transfer matrices and a
run, the recorder's derived quantities refused until checked and equal to the free functions, a bit-identical resume
through run_family's two passes, ``LineRun`` without lines equal to ``WaveRun``, and Parseval: the time-integrated flux
through a plane (the run's own record) against the energy integral of the propagated stationary fluxes
(``parseval_flux``). Review R-E3 (E3-1): each of its one-line mutants of the module fails a test here."""

from __future__ import annotations

import math

import numpy as np
import pytest

from lfphys.codes import code_of
from lfphys.core.quantum import line_spectrum as LS
from lfphys.core.quantum import run_family as RF
from lfphys.core.quantum import schrodinger_nd as S
from lfphys.core.quantum.scene import smooth_interval

K0 = 2 * math.pi          # lengths in the wavelength, hbar = m = 1
E0 = 0.5 * K0 * K0


def _phi(k, sigma, k0, z0):
    """The Fourier transform int psi(z, 0) e^{-ikz} dz of the normalised Gaussian (Grid.gaussian's convention)."""
    return (8 * math.pi * sigma**2) ** 0.25 * np.exp(-sigma**2 * (k - k0) ** 2 + 1j * (k0 - k) * z0)


def _G(eps, z, sigma, k0, z0):
    """int psi_z(z, t) e^{i eps t} dt over all t for the free 1-D Gaussian: (m / hbar K) [phi(K) e^{iKz} +
    phi(-K) e^{-iKz}], K = sqrt(2 m eps) / hbar; 0 for eps <= 0; and its z-derivative."""
    eps = np.asarray(eps, float)
    K = np.sqrt(np.maximum(2 * eps, 0.0))
    Ks = np.where(K > 0, K, 1.0)
    g = (_phi(K, sigma, k0, z0) * np.exp(1j * K * z) + _phi(-K, sigma, k0, z0) * np.exp(-1j * K * z)) / Ks
    dg = 1j * (_phi(K, sigma, k0, z0) * np.exp(1j * K * z) - _phi(-K, sigma, k0, z0) * np.exp(-1j * K * z))
    return np.where(K > 0, g, 0.0), np.where(K > 0, dg / Ks * K, 0.0)


def test_a_free_packet_plane_in_x_against_its_closed_form():
    """psi = e^{i q x} psi_z(z, t), the exact free evolution sampled at the run's steps (dt = 0.1/E0) and fed to the
    recorder: F_E(x) = e^{iqx} G(E - q^2/2) and its normal derivative, at 41 energies across the band, to 1e-11 of the
    peak (round-off ~1e-15; the trapezoid rule is exact here up to aliases 2 pi / dt away)."""
    g = S.Grid((8, 48), (0.25, 1 / 16), center=(0.0, 3.0))
    q = 2 * math.pi / (8 * 0.25)          # one period across the window
    sigma, z0 = 2.0, -22.0
    iz = int(np.argmin(np.abs(g.axes[1] - 3.0)))
    zf = g.axes[1][iz]
    Es = np.linspace(0.6, 1.6, 41) * E0 + 0.5 * q * q
    rec = LS.LineRecorder(g, 1, iz, Es, order=16)
    gz = S.Grid((48,), 1 / 16, center=(3.0,))
    x = g.axes[0][:, None]
    dt = 0.1 / E0
    for n in range(int(math.ceil(10.0 / dt)) + 1):
        t = n * dt
        pz = gz.free_gaussian(t, (z0,), (K0,), (sigma,))
        psi = np.exp(1j * q * x - 0.5j * q * q * t) * pz[None, :]
        rec.sample(psi, t)
    G, dG = _G(Es - 0.5 * q * q, zf, sigma, K0, z0)
    ref = np.exp(1j * q * g.axes[0])[None, :] * G[:, None]
    dref = np.exp(1j * q * g.axes[0])[None, :] * dG[:, None]
    peak = np.max(np.abs(ref))
    assert np.max(np.abs(rec.F - ref)) < 1e-11 * peak
    assert np.max(np.abs(rec.dF - dref)) < 1e-9 * np.max(np.abs(dref))
    assert rec.t_first == 0.0 and rec.samples == int(math.ceil(10.0 / dt)) + 1


def test_a_free_gaussian_packet_against_the_closed_form_with_one_quadrature():
    """A 2-D Gaussian packet's exact free evolution (``Grid.free_gaussian``, unbounded space) sampled at the run's
    steps on a line z = 3 of a small grid: F_E(x) = int dkx/2pi phi_x(kx) e^{i kx x} G(E - kx^2/2) (one quadrature
    over kx), to 1e-11 of the peak at every energy; its normal derivative (finite difference of order 16 at h = 1/16)
    to 1e-9."""
    g = S.Grid((96, 24), (1 / 8, 1 / 16), center=(0.0, 3.0))
    sx, sz, z0 = 2.0, 2.0, -22.0
    iz = int(np.argmin(np.abs(g.axes[1] - 3.0)))
    zf = g.axes[1][iz]
    Es = np.array([0.7, 0.85, 1.0, 1.2, 1.4]) * E0
    rec = LS.LineRecorder(g, 1, iz, Es, span=(-5.0, 5.0), order=16)
    dt = 0.1 / E0
    for n in range(int(math.ceil(16.0 / dt)) + 1):
        rec.sample(g.free_gaussian(n * dt, (0.0, z0), (0.0, K0), (sx, sz)), n * dt)
    kx = np.linspace(-12 / sx, 12 / sx, 4001)
    wk = np.full(kx.size, kx[1] - kx[0])
    phx = _phi(kx, sx, 0.0, 0.0)
    for i, E in enumerate(Es):
        Gz, dGz = _G(E - 0.5 * kx * kx, zf, sz, K0, z0)
        ref = (np.exp(1j * np.outer(rec.x, kx)) @ (wk * phx * Gz)) / (2 * math.pi)
        dref = (np.exp(1j * np.outer(rec.x, kx)) @ (wk * phx * dGz)) / (2 * math.pi)
        assert np.max(np.abs(rec.F[i] - ref)) < 1e-11 * np.max(np.abs(ref))
        assert np.max(np.abs(rec.dF[i] - dref)) < 1e-9 * np.max(np.abs(dref))


def test_propagation_composes_and_keeps_the_evanescent_part():
    """Periodic window (pad 1): dz1 then dz2 equals dz1 + dz2 to round-off; an evanescent component decays as
    exp(-sqrt(q^2 - k^2) dz) exactly; a propagating one turns its phase by k_z dz."""
    rng = np.random.default_rng(1)
    n, dx, k = 256, 1 / 8, K0
    F = rng.normal(size=n) + 1j * rng.normal(size=n)
    a = LS.angular_propagate(LS.angular_propagate(F, dx, k, 0.7, pad=1), dx, k, 1.9, pad=1)
    b = LS.angular_propagate(F, dx, k, 2.6, pad=1)
    assert np.max(np.abs(a - b)) < 1e-13 * np.max(np.abs(b))
    x = np.arange(n) * dx
    for m_, dz in ((3, 0.4), (40, 0.4), (40, 1.3)):
        q = 2 * math.pi * m_ / (n * dx)
        f = np.exp(1j * q * x)
        kz = np.sqrt(complex(k * k - q * q))
        kz = kz if kz.imag >= 0 else -kz
        out, d = LS.angular_propagate(f, dx, k, dz, pad=1, derivative=True)
        assert np.max(np.abs(out - f * np.exp(1j * kz * dz))) < 1e-13
        assert np.max(np.abs(d - 1j * kz * f * np.exp(1j * kz * dz))) < 1e-12 * abs(kz)
    with pytest.raises(ValueError) as e:
        LS.angular_propagate(F, dx, k, -0.1)
    assert code_of(e.value) == "angular_spectrum.backward"


def test_far_field_carries_the_lines_flux_and_matches_the_optics_route():
    """int |A(theta)|^2 dtheta equals the stationary flux of the line's field through a plane beyond it (Parseval in
    x, evanescent part excluded) to 1e-10; the field propagated by this module equals core.optics.angular_spectrum's
    (an independent implementation of the same sum) to 1e-12."""
    from lfphys.core.optics import angular_spectrum as AS
    n, dx, k = 512, 1 / 8, K0
    x = (np.arange(n) - n // 2) * dx
    F = np.exp(-x**2 / 8 + 1j * 1.5 * x) + 0.4 * np.exp(-(x - 5) ** 2 / 2)
    th = np.linspace(-math.pi / 2, math.pi / 2, 20001)
    A = LS.far_field(F, x, k, th)
    P = float(np.sum(np.abs(A) ** 2) * (th[1] - th[0]))
    J = float(np.sum(LS.line_flux(F, dx, k, 3.0, pad=4)) * dx)
    assert P == pytest.approx(J, rel=1e-10)
    ours = LS.angular_propagate(F, dx, k, 2.5, pad=4)
    theirs = AS.propagate(F, dx, k, 2.5, pad=4)
    assert np.max(np.abs(ours - theirs)) < 1e-12 * np.max(np.abs(theirs))


def test_the_outgoing_part_removes_a_returning_wave():
    """A line field that is the sum of an outgoing and a returning set of plane waves: with the exact normal
    derivative, ``outgoing`` returns the outgoing set to round-off (the far field with the derivative per angle:
    ``test_the_far_field_with_the_derivative_and_a_taper_against_a_closed_form``)."""
    n, dx, k = 256, 1 / 8, K0
    x = (np.arange(n) - n // 2) * dx
    rng = np.random.default_rng(3)
    ms = [-30, -7, 0, 4, 19, 27]
    ap = rng.normal(size=len(ms)) + 1j * rng.normal(size=len(ms))
    am = rng.normal(size=len(ms)) + 1j * rng.normal(size=len(ms))
    Fp = np.zeros(n, complex)
    F = np.zeros(n, complex)
    dF = np.zeros(n, complex)
    for m_, a, b in zip(ms, ap, am):
        q = 2 * math.pi * m_ / (n * dx)
        kz = math.sqrt(k * k - q * q)
        e = np.exp(1j * q * x)
        Fp += a * e
        F += (a + b) * e
        dF += 1j * kz * (a - b) * e
    out = LS.outgoing(F, dF, dx, k, pad=1)
    assert np.max(np.abs(out - Fp)) < 1e-12 * np.max(np.abs(Fp))


def test_outgoing_leaves_the_grazing_components_unsplit():
    """Components with |k_z| < kz_min k (default 0.2: the split divides by k_z) are returned as the line's own
    (outgoing + returning), the others split: a pair at k_z = 0.176 k and one at 0.94 k on a periodic window."""
    n, dx, k = 512, 1 / 8, K0
    x = np.arange(n) * dx
    F = np.zeros(n, complex)
    dF = np.zeros(n, complex)
    parts = {}
    for m_, a, b in ((63, 1.0 + 0.5j, -0.7 + 0.2j), (10, 0.4 - 0.3j, 0.25j)):
        q = 2 * math.pi * m_ / (n * dx)
        kz = math.sqrt(k * k - q * q)
        e = np.exp(1j * q * x)
        F += (a + b) * e
        dF += 1j * kz * (a - b) * e
        parts[m_] = (a, b, kz / k)
    assert parts[63][2] < 0.2 < parts[10][2]
    spec = np.fft.fft(LS.outgoing(F, dF, dx, k, pad=1)) / n
    assert abs(spec[63] - (parts[63][0] + parts[63][1])) < 1e-12   # grazing: unsplit
    assert abs(spec[10] - parts[10][0]) < 1e-12                       # split: the outgoing part
    spec0 = np.fft.fft(LS.outgoing(F, dF, dx, k, pad=1, kz_min=0.1)) / n
    assert abs(spec0[63] - parts[63][0]) < 1e-12                      # a lower cut splits it too


def test_the_far_field_with_the_derivative_and_a_taper_against_a_closed_form():
    """An outgoing Gaussian beam (20°) and a returning one (−35°) on a line, F and its normal derivative from their
    angular spectra a±(q) by quadrature: ``far_field`` with dF gives the outgoing beam's closed form
    sqrt(hbar / 2 pi m) k cos(theta) a+(k sin theta), without dF that of both, and with a raised-cosine taper of 6
    wavelengths (the beams far inside the span) the same, to 1e-9 of the peak (measured 1.3e-14). The
    beam built at +20° peaks at theta = +20°."""
    k = K0
    x = np.arange(-40.0, 40.0, 1 / 8)
    q = np.linspace(-0.999 * k, 0.999 * k, 3001)
    kz = np.sqrt(k * k - q * q)

    def ap(u):
        return np.exp(-((u - k * math.sin(math.radians(20))) * 3.0) ** 2) * np.exp(-2j * u)

    def am(u):
        return 0.3j * np.exp(-((u + k * math.sin(math.radians(35))) * 2.5) ** 2) * np.exp(4j * u)

    E = np.exp(1j * np.outer(x, q)) * (q[1] - q[0]) / (2 * math.pi)
    F = E @ (ap(q) + am(q))
    dF = E @ (1j * kz * (ap(q) - am(q)))
    th = np.radians(np.linspace(-70, 70, 141))
    c = math.sqrt(1 / (2 * math.pi)) * k * np.cos(th)
    ref, ref_all = c * ap(k * np.sin(th)), c * (ap(k * np.sin(th)) + am(k * np.sin(th)))
    peak = np.max(np.abs(ref))
    assert np.max(np.abs(LS.far_field(F, x, k, th, dF=dF) - ref)) < 1e-9 * peak
    assert np.max(np.abs(LS.far_field(F, x, k, th) - ref_all)) < 1e-9 * peak
    w = LS.raised_cosine(x, x[0], x[-1], 6.0)
    assert np.max(np.abs(LS.far_field(F, x, k, th, weights=w, dF=dF) - ref)) < 1e-9 * peak
    assert np.degrees(th[int(np.argmax(np.abs(LS.far_field(F, x, k, th, dF=dF))))]) == pytest.approx(20.0)
    assert LS.far_field(F, x, k, 0.3) == LS.far_field(F, x, k, [0.3])[0]  # a scalar angle gives a scalar
    with pytest.raises(ValueError):
        LS.far_field(F, x ** 3, k, th)  # positions not uniform


def test_the_raised_cosine_taper():
    """0 at and outside the ends, 1/2 half a width in, 1 from a width in; symmetric; width 0 a hard cut."""
    x = np.linspace(-10.0, 10.0, 2001)
    w = LS.raised_cosine(x, -10.0, 10.0, 4.0)
    at = {v: float(w[int(np.argmin(np.abs(x - v)))]) for v in (-10.0, -9.0, -8.0, -6.0, 0.0, 8.0, 10.0)}
    assert at[-10.0] == 0.0 and at[10.0] == 0.0
    assert at[-9.0] == pytest.approx(0.5 * (1 - math.cos(math.pi / 4)), abs=1e-12)
    assert at[-8.0] == pytest.approx(0.5, abs=1e-12) and at[8.0] == pytest.approx(0.5, abs=1e-12)
    assert np.all(w[np.abs(x) <= 5.99] == 1.0) and np.allclose(w, w[::-1], rtol=0, atol=1e-12)
    assert np.all(np.diff(w[x <= -6.0]) >= 0.0)
    assert np.all(LS.raised_cosine(np.array([-10.1, 10.1]), -10.0, 10.0, 4.0) == 0.0)
    assert list(LS.raised_cosine(np.array([-10.0, 0.0, 10.0, 10.01]), -10.0, 10.0, 0.0)) == [1.0, 1.0, 1.0, 0.0]


def test_energy_weights_are_the_trapezoid_rule():
    """Trapezoid weights on any increasing grid: exact for a linear function; refused for fewer than two or
    non-increasing energies."""
    E = np.array([0.0, 1.0, 3.0, 3.5])
    w = LS.energy_weights(E)
    assert list(w) == [0.5, 1.5, 1.25, 0.25]
    assert float(np.sum(w * (2.0 * E + 1.0))) == pytest.approx(3.5 ** 2 + 3.5, rel=1e-15)
    for bad in ([1.0], [1.0, 1.0], [2.0, 1.0]):
        with pytest.raises(ValueError):
            LS.energy_weights(bad)


def _slab_scene(h=1 / 8, mask=None):
    g = S.Grid((161, 161), h, center=(0.0, 0.0))
    x, z = g.axes
    V = 2.5 * E0 * smooth_interval(z, -0.5, 0.5, 0.2)[None, :] * (1 - smooth_interval(x, -0.6, 0.6, 0.2)[:, None])
    if mask is not None:
        z0, z1 = mask
        V = V + 2.5 * E0 * smooth_interval(x, -1.0, 1.0, 0.2)[:, None] * smooth_interval(z, z0, z1, 0.2)[None, :]
    W = S.absorbing_layer(g, 1, "high", 2.5, 2 * E0) + S.absorbing_layer(g, 1, "low", 2.5, 2 * E0)
    Wx = S.absorbing_layer(g, 0, "high", 2.5, 2 * E0) + S.absorbing_layer(g, 0, "low", 2.5, 2 * E0)
    return g, S.Hamiltonian(g, V=V, W=W + Wx)


def test_a_line_not_in_free_space_is_refused():
    """D-R03's first back-mask run put its line inside a mask: refused. So are a mask between the line and the target
    plane, a mask beyond the line before the window's face (far field), and a span reaching into the side absorbers; a
    line in free space with only the face's planar layer beyond it is accepted, and with a target plane before a mask
    too."""
    g, H = _slab_scene(mask=(2.0, 3.0))
    z = g.axes[1]
    i_in = int(np.argmin(np.abs(z - 2.5)))
    i_before = int(np.argmin(np.abs(z - 1.25)))
    span = (-5.0, 5.0)
    with pytest.raises(ValueError) as e:
        LS.LineRecorder(g, 1, i_in, [E0], span=span).check_free(H)
    assert code_of(e.value) == "line.not_free" and e.value.data["what"] == "V"
    rec = LS.LineRecorder(g, 1, i_before, [E0], span=span)
    for to in (None, 4.0):
        with pytest.raises(ValueError) as e:
            rec.check_free(H, to=to)
        assert code_of(e.value) == "line.not_free" and 1.4 < e.value.data["at"] < 2.1
    assert rec.check_free(H, to=1.4)["to"] <= 1.4
    g2, H2 = _slab_scene()
    ok = LS.LineRecorder(g2, 1, i_before, [E0], span=span).check_free(H2)
    assert ok["layer_from"] is not None and ok["layer_from"] > 7.0
    with pytest.raises(ValueError) as e:
        LS.LineRecorder(g2, 1, i_before, [E0], span=(-9.9, 9.9)).check_free(H2)
    assert code_of(e.value) == "line.not_free" and e.value.data["what"] == "W"
    near = int(np.argmin(np.abs(z - 0.9)))   # 0.4 from the plate's face: its erf tail is 3e-7 E0, not free
    with pytest.raises(ValueError) as e:
        LS.LineRecorder(g2, 1, near, [E0], span=span).check_free(H2)
    assert code_of(e.value) == "line.not_free" and e.value.data["at"] == pytest.approx(z[near])


def _wide_scene(extra_V=None, extra_W=None, A=None):
    """A plate in a window x ±20, z ±15 (h = 1/8) with smooth z faces (W0 (s/w)^4, 6 lambda, 4 E0) and quadratic side
    layers (4 lambda, 2 E0); a line at z = 2 spanning ±10 (review R-E3's check_free cases)."""
    g = S.Grid((321, 241), 1 / 8, center=(0.0, 0.0))
    x, z = g.axes
    W = (S.absorbing_layer(g, 1, "high", 6.0, 4 * E0, 4) + S.absorbing_layer(g, 1, "low", 6.0, 4 * E0, 4)
         + S.absorbing_layer(g, 0, "high", 4.0, 2 * E0) + S.absorbing_layer(g, 0, "low", 4.0, 2 * E0))
    V = 2.5 * E0 * smooth_interval(z, -0.5, 0.5, 0.2)[None, :] * (1 - smooth_interval(x, -0.6, 0.6, 0.2)[:, None])
    H = S.Hamiltonian(g, V=V if extra_V is None else V + extra_V, W=W if extra_W is None else W + extra_W, A=A)
    return g, H, int(np.argmin(np.abs(z - 2.0)))


def test_check_free_covers_the_whole_width_and_the_face_layers_shape():
    """Beyond the line, a reflecting block beside the span (x 12..15, outside ±10) is refused (waves leaving the span's
    ends would come back through it), and so are an absorbing strip across part of the span, a uniform absorbing slab
    followed by free space, and a vector potential inside the face layer (labelled "A"); the side layers beside the
    span, and the plate's scene itself, are accepted."""
    g, H, iz = _wide_scene()
    x, z = g.axes
    rec = LS.LineRecorder(g, 1, iz, [E0], span=(-10.0, 10.0))
    ok = rec.check_free(H)
    assert 9.0 < ok["layer_from"] < 9.2 and ok["reflection"] is not None and ok["reflection_behind"] is not None

    def refused(what, at, **kw):
        with pytest.raises(ValueError) as e:
            LS.LineRecorder(g, 1, iz, [E0], span=(-10.0, 10.0)).check_free(_wide_scene(**kw)[1])
        assert code_of(e.value) == "line.not_free" and e.value.data["what"] == what, e.value.data
        assert at[0] <= e.value.data["at"] <= at[1], e.value.data

    block = 3 * E0 * smooth_interval(x, 12.0, 15.0, 0.2)[:, None] * smooth_interval(z, 4.0, 6.0, 0.2)[None, :]
    refused("V", (3.0, 4.0), extra_V=block)
    refused("W", (3.0, 4.0), extra_W=block)                    # an absorbing block there too
    strip = 2 * E0 * smooth_interval(x, -3.0, 3.0, 0.2)[:, None] * smooth_interval(z, 6.0, 7.0, 0.2)[None, :]
    refused("W", (5.0, 6.0), extra_W=strip)                    # not uniform across the span
    slab = 2 * E0 * smooth_interval(z, 6.0, 7.0, 0.2)[None, :] * np.ones_like(x)[:, None]
    refused("W", (6.5, 7.5), extra_W=slab)                     # W falls again after it began
    A = S.VectorPotential(lambda i, xx, zz: (0.5 * (zz > 10.0) + 0.0 * xx) if i == 0 else 0.0 * xx * zz)
    refused("A", (10.0, 10.3), A=A)
    # the line's span may stop short of the side layers: what lies between is free, then the layers rise outwards
    assert LS.LineRecorder(g, 1, iz, [E0], span=(-5.0, 5.0)).check_free(H)["layer_from"] == ok["layer_from"]


def test_the_faces_reflection_is_reported_and_can_be_limited():
    """``check_free`` reports the normal-incidence reflection of the face beyond the line and of the one behind the
    scatterer from their samples (``layer_reflection_sampled``): equal to the transfer matrices of the continuous
    layers (``schrodinger_nd.layer_reflection``) within 8 % at h = 1/8 (the sampled face's own), and within 2.5 % at
    h = 1/16 over 0.4–1.6 E0 (0.3 % for the quadratic layer; 1.6 % for power 4 at 0.4 E0, where W0/E = 10);
    with ``max_reflection`` a face above the limit within ``band`` is refused (code ``line.face_reflects``)."""
    g, H = _slab_scene()  # quadratic faces, 2.5 lambda, 2 E0 at both ends of z
    Es = np.linspace(0.8, 1.2, 5) * E0
    rec = LS.LineRecorder(g, 1, int(np.argmin(np.abs(g.axes[1] - 1.25))), Es, span=(-5.0, 5.0))
    res = rec.check_free(H)
    R, _ = S.layer_reflection(LS.wavenumber(Es), 2.5, 2 * E0, 1.0, power=2)
    assert np.allclose(res["reflection"], np.sqrt(R), rtol=0.08)
    assert np.allclose(res["reflection_behind"], np.sqrt(R), rtol=0.08)
    assert np.all(res["leak"] < 0.05) and np.all(res["energies"] == Es)  # a thin layer: e^-3 and less crosses it
    lim = float(np.sqrt(R[2]))  # between the faces' reflection at 0.8 E0 and at 1.2 E0
    with pytest.raises(ValueError) as e:
        rec.check_free(H, max_reflection=lim)
    assert code_of(e.value) == "line.face_reflects" and e.value.data["energy"] == pytest.approx(Es[0])
    assert rec.check_free(H, max_reflection=lim, band=(1.05 * E0, 1.3 * E0))["reflection"] is not None
    # the sampled layer against the transfer matrices: quadratic and power 4 at h = 1/16, energies 0.4..1.6 E0
    k = LS.wavenumber(np.linspace(0.4, 1.6, 7) * E0)
    for w, W0, p in ((6.0, 2.0, 2), (8.0, 4.0, 4)):
        zz = np.arange(-1.0, w + 4.0, 1 / 16) + 0.37 / 16
        r, t = LS.layer_reflection_sampled(W0 * E0 * np.where(zz > 0, np.clip(zz / w, 0, 1) ** p, 0.0), 1 / 16, k)
        R, _ = S.layer_reflection(k, w, W0 * E0, 1.0, power=p, slices=20000)
        assert np.allclose(r, np.sqrt(R), rtol=0.025) and np.all(t < 1e-9), (p, r / np.sqrt(R), t)


def test_the_recorders_derived_quantities_need_the_check_and_equal_the_free_functions():
    """The far field and the flux at a distance are refused until ``check_free`` passed for the region they need (code
    ``line.unchecked``); then ``LineRecorder.far_field`` / ``flux_at`` / ``parseval_flux`` equal the free functions on
    the tapered line, and a taper changes a far field whose line is not zero at its ends."""
    g, H = _slab_scene()
    Es = np.linspace(0.9, 1.1, 3) * E0
    rec = LS.LineRecorder(g, 1, int(np.argmin(np.abs(g.axes[1] - 1.25))), Es, span=(-5.0, 5.0))
    rng = np.random.default_rng(8)
    rec.F = rng.normal(size=rec.F.shape) + 1j * rng.normal(size=rec.F.shape)  # not zero at the span's ends
    th = np.radians(np.linspace(-60, 60, 25))
    for call in (lambda: rec.far_field(1, th, taper=2.0), lambda: rec.flux_at(1, 0.5),
                 lambda: LS.parseval_flux(rec, 0.5)):
        with pytest.raises(ValueError) as e:
            call()
        assert code_of(e.value) == "line.unchecked"
    rec.check_free(H, to=rec.z + 1.0)
    rec.flux_at(1, 0.5)
    for call in (lambda: rec.far_field(1, th), lambda: rec.flux_at(1, 2.0)):
        with pytest.raises(ValueError) as e:
            call()
        assert code_of(e.value) == "line.unchecked"
    rec.check_free(H)
    w = LS.raised_cosine(rec.x, rec.x[0], rec.x[-1], 2.0)
    A = rec.far_field(1, th, taper=2.0)
    assert np.allclose(A, LS.far_field(rec.F[1] * w, rec.x, float(rec.k[1]), th), rtol=1e-13, atol=0)
    assert np.max(np.abs(A - rec.far_field(1, th))) > 1e-3 * np.max(np.abs(A))
    j = rec.flux_at(1, 1.5, taper=2.0, pad=8)
    assert np.allclose(j, LS.line_flux(rec.F[1] * w, rec.dx, float(rec.k[1]), 1.5, 8), rtol=1e-13, atol=0)
    wE = LS.energy_weights(Es)
    ref = sum(wE[i] / (2 * math.pi) * rec.flux_at(i, 1.5, taper=2.0, pad=8) for i in range(Es.size))
    assert np.allclose(LS.parseval_flux(rec, 1.5, taper=2.0, pad=8), ref, rtol=1e-13, atol=0)
    st = rec.state()  # the passed check travels with the state
    fresh = LS.LineRecorder(g, 1, rec.index, Es, span=(-5.0, 5.0))
    fresh.set_state(st)
    assert np.array_equal(fresh.far_field(1, th, taper=2.0), A)


def test_parseval_flux_equals_the_runs_own_time_integrated_flux():
    """A free packet (sigma 1, 1; k = (2 pi / 6, 2 pi)) on a window periodic in x, where the line spans the whole
    period and ``pad`` = 1 is the exact continuation: the time-integrated flux through a plane 2 wavelengths beyond the
    line by the run's own record (``LineRun``'s plane, order 16) and by the energy route (``parseval_flux``, 240
    energies 0.15..2.6 E0) agree to 1e-5 of the peak (measured 1.3e-7); without 1/(2 pi hbar) they would differ by a
    factor 2 pi."""
    g = S.Grid((96, 384), 1 / 8, center=(0.0, 0.0))
    W = S.absorbing_layer(g, 1, "high", 8.0, 4 * E0, 4) + S.absorbing_layer(g, 1, "low", 8.0, 4 * E0, 4)
    H = S.Hamiltonian(g, W=W)
    op = S.SplitOperator(H, 0.1 / E0, force_cpu=True, why="test")
    psi = g.gaussian((0.0, -9.0), (2 * math.pi / 6, K0), (1.0, 1.0))
    z = g.axes[1]
    iz = int(np.argmin(np.abs(z)))
    rec = LS.LineRecorder(g, 1, iz, np.linspace(0.15, 2.6, 240) * E0, order=16)
    rec.check_free(H)
    run = LS.LineRun(op, psi, lines=[rec], planes=[(1, iz + 16)], order=16)
    run.advance(int(round(5.0 / op.dt)))
    D = run.flux[0]
    P = LS.parseval_flux(rec, float(z[iz + 16] - z[iz]), pad=1)
    assert np.max(np.abs(P - D)) < 1e-5 * np.max(np.abs(D))


def test_a_line_run_without_lines_is_a_wave_run():
    """``LineRun.advance`` repeats ``WaveRun.advance`` (run_family has no per-step hook): without lines the two give
    the same wave, plane fluxes and history bit for bit, with a static Hamiltonian and with a flux switched on during
    the run (a driven operator: the current with A at each step's time); a saved state with another number of line
    records is refused on restore."""
    g, H = _slab_scene(h=1 / 6)
    iz = int(np.argmin(np.abs(g.axes[1] - 1.5)))
    tube = S.flux_tube(2 * math.pi, (-1.5, 0.0), 0.4)
    driven = S.DrivenHamiltonian(H, A_terms=[(tube, S.switch(0.0123, 0.0, 0.5))])
    for HH in (H, driven):
        runs = []
        for cls in (RF.WaveRun, LS.LineRun):
            op = S.SplitOperator(HH, 0.1 / E0, force_cpu=True, why="test")
            runs.append(cls(op, g.gaussian((0.0, -5.0), (0.0, K0), (2.0, 1.2)), planes=[(1, iz)], order=16))
            runs[-1].advance(37)
            runs[-1].advance(5)
        a, b = runs
        assert np.array_equal(a.psi, b.psi) and np.array_equal(a.flux[0], b.flux[0]) and a.history == b.history
    rec = LS.LineRecorder(g, 1, iz, [E0])
    c = LS.LineRun(S.SplitOperator(H, 0.1 / E0, force_cpu=True, why="test"), b.psi, lines=[rec])
    with pytest.raises(ValueError):
        c.restore(b.checkpoint() | {"lines": []})


def test_refusals_of_the_inputs():
    """A zero padding below 1, a line on the grid's first plane (its values need a neighbour), non-positive
    energies."""
    with pytest.raises(ValueError):
        LS.angular_propagate(np.ones(8), 0.1, K0, 1.0, pad=0.5)
    g = S.Grid((16, 16), 1 / 8)
    with pytest.raises(ValueError):
        LS.LineRecorder(g, 1, 0, [E0], order=0)
    with pytest.raises(ValueError):
        LS.LineRecorder(g, 1, 8, [0.0])
    assert LS.PAD == 64.0  # the default zero padding (review R-E3, E3-5)


def test_fast_sizes_and_wavenumbers():
    """``fast_size``: the smallest length >= n with prime factors 2, 3, 5, 7 only; ``wavenumber``: sqrt(2 m E)/hbar."""
    assert [LS.fast_size(n) for n in (1, 11, 13, 17, 121, 1024, 1025)] == [1, 12, 14, 18, 125, 1024, 1029]
    assert LS.wavenumber(E0) == pytest.approx(K0, rel=1e-15)
    assert LS.wavenumber(2.0, m=3.0, hbar=0.5) == pytest.approx(math.sqrt(12.0) / 0.5, rel=1e-15)


def test_a_resume_through_run_familys_two_passes_is_bit_identical():
    """``LineRun`` members of ``run_family.common_end``: after the two passes every line spectrum (values and
    derivative) equals that of the same run made in one go, bit for bit."""
    g, H = _slab_scene(h=1 / 6)

    def member():
        psi = g.gaussian((0.0, -5.0), (0.0, K0), (2.0, 1.2))
        op = S.SplitOperator(H, 0.1 / E0, force_cpu=True, why="test")
        iz = int(np.argmin(np.abs(g.axes[1] - 1.5)))
        rec = LS.LineRecorder(g, 1, iz, np.linspace(0.6, 1.4, 9) * E0, span=(-6.0, 6.0))
        return LS.LineRun(op, psi, lines=[rec], planes=[(1, iz + 6)], order=16), rec

    a, ra = member()
    res = RF.common_end([a], tol=1e-3, t_max=20.0, chunk=13)
    b, rb = member()
    b.advance(a.op.n)
    assert res["runs"][0]["reached"]
    assert np.array_equal(ra.F, rb.F) and np.array_equal(ra.dF, rb.dF) and np.array_equal(a.flux[0], b.flux[0])
    assert ra.samples == rb.samples == a.op.n + 1


def test_the_split_of_a_recorded_line_measures_an_absorbing_layers_reflection():
    """A packet uniform along the line (a plane wave in x on a periodic window) runs through a line into the window's
    absorbing face (the engine's quadratic layer, W0 = 2 E0 over 6 lambda) and back. The recorded line's incoming and
    outgoing parts (from F and the order-16 derivative) give |a-/a+| = the layer's amplitude reflection
    sqrt(R) of ``schrodinger_nd.layer_reflection`` (R a probability) at every energy, to 2 %: 1.8e-4 at E0 — the
    reflection that limits R03's far field at one energy (RB1 F3). ``check_free``'s estimate from the sampled layer
    equals the run's to 2 % too."""
    h = 1 / 16
    g = S.Grid((4, 960), (0.25, h), center=(0.0, 0.0))
    W = S.absorbing_layer(g, 1, "high", 6.0, 2 * E0) + S.absorbing_layer(g, 1, "low", 6.0, 2 * E0)
    H = S.Hamiltonian(g, W=W)
    op = S.SplitOperator(H, 0.1 / E0, force_cpu=True, why="test")
    z = g.axes[1][None, :]
    psi = np.broadcast_to(np.exp(-(z + 10.0) ** 2 / 16 + 1j * K0 * z), g.shape).copy()   # sigma_z = 2
    iz = int(np.argmin(np.abs(g.axes[1] - 5.0)))
    Es = np.linspace(0.8, 1.2, 9) * E0
    rec = LS.LineRecorder(g, 1, iz, Es, order=16)
    run = LS.LineRun(op, psi, lines=[rec])
    run.advance(int(round(16.0 / op.dt)))
    assert run.norm() < 1e-9 * g.norm(psi)
    k = LS.wavenumber(Es)
    F, dF = rec.F[:, 0], rec.dF[:, 0]
    ap = 0.5 * (F + dF / (1j * k))
    am = 0.5 * (F - dF / (1j * k))
    R, _ = S.layer_reflection(k, 6.0, 2 * E0, 1.0)
    assert np.allclose(np.abs(am / ap), np.sqrt(R), rtol=0.02)
    assert abs(am[4] / ap[4]) == pytest.approx(1.76e-4, rel=0.02)
    assert np.allclose(rec.check_free(H)["reflection"], np.abs(am / ap), rtol=0.02)
