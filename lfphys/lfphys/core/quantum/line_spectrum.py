# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The stationary response of a time-dependent run on a line in free space, at many energies in one run, and its exact
continuation into the free half-space beyond the line (RB1 design §4 C3).

**The line's spectrum.** With psi(r, t) = int dE/(2 pi hbar) psi_E(r) e^{-iEt/hbar}, the time Fourier transform of a
run's wave on a grid line z = z_f,

    F_E(x) = int psi(x, z_f, t) e^{iEt/hbar} dt,

is the stationary solution at energy E on that line, weighted by the packet's amplitude at E: in free space it obeys
the Helmholtz equation (d_x^2 + d_z^2 + k^2) F_E = 0 with hbar k = sqrt(2 m E). ``LineRecorder`` accumulates F_E (and,
optionally, its normal derivative d_z F_E by the centred finite difference of ``order``, as the flux planes of
``schrodinger_nd``) at many energies while a run steps: the trapezoid rule over the run's own samples, which for a
signal that starts and ends at (near) zero is exact up to aliasing at E +- 2 pi hbar / dt (far outside a resolved
band). The run's time window is the transform's: what is still in transit at the end (the leftover, ``run_family``)
or already past the line at the start is missing from F_E.

**Beyond the line.** If the half-space beyond the line (z > z_f) is free (V = W = 0, no vector potential) and nothing
comes back from it (the radiation condition: the window's absorbing face is the model of open space), F_E fixes the
field there exactly by its angular spectrum,

    psi_E(x, z) = int dq/(2 pi) F^(q) exp(i q x + i k_z (z - z_f)),   k_z = sqrt(k^2 - q^2)  (Im k_z >= 0),

the evanescent part (|q| > k) kept, decaying (``angular_propagate``); its stationary flux j_E = (hbar/m) Im(psi_E^*
d_z psi_E) (``line_flux``); and its far field, the amplitude per angle theta from the line's normal,

    A_E(theta) = sqrt(hbar / (2 pi m)) k cos(theta) F^(k sin theta),   F^(q) = sum_j w_j F_E(x_j) e^{-i q x_j} dx,

normalised so that int |A_E|^2 dtheta is the stationary flux of F_E through any plane beyond the line (its propagating
part), and |A_E|^2 dE dtheta / (2 pi hbar) the probability a complete run sends into dtheta at energies dE
(``far_field``). w_j is a taper of the line's ends (``raised_cosine``): a hard cut leaks the slowly decaying grazing
waves along the line into every angle (RB1 design §3.2: 1.3×10⁻⁵ of κ_far(0)). Parseval in time ties the routes
together: the time-integrated flux through a plane z = L equals int dE/(2 pi hbar) j_E(x, L) (``parseval_flux``), the
second route that the tests compare with the run's own flux record (a free packet on a periodic window, where the
continuation with ``pad`` = 1 is exact: 1.3×10⁻⁷ of the peak).

**What is checked, what is the caller's.** ``LineRecorder.check_free`` refuses a line that is not in free space (code
``line.not_free``): V, W or A non-zero on the line, or between it and a target plane, or — for the far field — anywhere
beyond it up to the window's face other than a planar absorbing layer at that face (RB1 design §3.2: a line inside a
mask behind the plate gave a void far field), over the whole width of the window: outside the line's span only side
layers are allowed (W alone, not decreasing outwards). It reports the normal-incidence reflection of the window's two
faces along the line's normal at the recorded energies (``layer_reflection_sampled``: the face beyond the line and the
one behind the scatterer, which together were R03's far-field floor, below) and refuses a face above the caller's
``max_reflection`` (code ``line.face_reflects``). The recorder's derived quantities (``far_field``, ``flux_at`` and so
``parseval_flux``) are refused until the check has passed for the region they need (code ``line.unchecked``); the free
functions on arrays (``far_field``, ``line_flux``, ``angular_propagate``) cannot check and leave it to their caller. If
the line records its normal derivative, the field's outgoing part
(``outgoing``: a^+(q) = (F^ + dF^ / (i k_z)) / 2) separates a wave that comes back towards the plate (a reflection
beyond the line); in an open system it is the identity. It is a diagnostic for a line whose field vanishes at its
span's ends (a free packet inside the span: it took a Parseval check from 7.9e-8 to 7.7e-9 of the peak by removing
the faces' 2e-7 reflection); where the span cuts the field the split spreads the cut (the division by k_z is
non-local along the line), so it is not for near-field targets behind a plate (RB1 F3: 2.4e-5 to 2.9e-4 of a screen's
peak); components with |k_z| < ``kz_min`` k (default 0.2, beyond about 78 degrees) are left unsplit. Per far-field
angle (``far_field`` with ``dF``) it is well conditioned. That the run is complete (its leftover)
is ``run_family``'s check; that the line spans everything that leaves at the angles of interest (the window's width)
is the caller's convergence parameter. Scalar waves (no spin) in 2-D.

**At one energy the window's faces are seen (RB1 F3), and the time step (review R-E3, P-E3).** A run's absorbing faces
reflect: the engine's layer W0 (s/w)^2 reflects an amplitude W0 / (4 w^2 k^4) (hbar = m = 1, Born) from the jump of
W'' at its face — ``schrodinger_nd.layer_reflection`` gives probabilities, the amplitude is their square root —,
1.8×10⁻⁴ at k = 2 pi / lambda for 2 E0 over 6 lambda. A wave that returns from a face to a scatterer and is scattered
again reaches the line with a phase 2 k D (D the distance to the face): over a packet's band that averages out (the
time-integrated flux), at one energy it does not; and in a difference of runs (R03's eight closures) it does not
cancel, because the scatterer that sends it back differs between the runs. In R03's geometry S1 it was the far field's
floor: κ_far moved by up to 5×10⁻⁵ when a face moved by lambda/8 (7×10⁻⁵ by lambda/4). Faces whose profile is
smoother at the face, W0 (s/w)^4 over 8 lambda with W0 = 4 E0 (2.3×10⁻⁷ at k0; ``absorbing_layer``'s and
``scene.EdgeLayers``' ``power``), bring the faces' share to ≤ 1.8×10⁻⁷ (``check_free`` reports a face's reflection).
What is left is S1's far-field resolution at lambda/8 with these faces, the line 1.5 lambda behind the exit face over
the free width (±18 lambda, taper 4 lambda) and the packet started clear of the plate (a packet taken back by its exact
free evolution, ``Grid.free_gaussian``), the sum of the measured contributions over E 0.8–1.2 E0: at theta = 0
1.3×10⁻⁶ at E0 dt = 0.1 (the time step 5.3×10⁻⁷, the line's truncation 3.9×10⁻⁷, the grid 1.3×10⁻⁷, the faces
1.7×10⁻⁷, the rest 8×10⁻⁸ together); over |theta| <= 30 deg 5.7×10⁻⁶ (the time step 3.8×10⁻⁶, the line 1.2×10⁻⁶,
the grid 2.6×10⁻⁷, the faces 1.8×10⁻⁷, the run's length 1.3×10⁻⁷); over |theta| <= 60 deg 1.2×10⁻⁵ (the line
7.1×10⁻⁶). The
time step's error is second order (four halvings: p = 1.97–2.00); at E0 dt = 0.05 the |theta| <= 30 deg total is
2.8×10⁻⁶, below that the line's span dominates. At one energy the far field is far more sensitive to the time step
than the energy-integrated near field (κ_near(0) moves by 4×10⁻⁸ from E0 dt = 0.1 to the limit). [error in earlier:
F3's «≤ 5×10⁻⁷» left out the time step and covered 0.9–1.1 E0, |theta| <= 30 deg only.] The packet's waist relative
to the scatterer is physics, not a floor: it changes the illumination (``lfphys/sources/explore_RB1_2026-12-14/``
``r03_floor_*``, ``r03_pe3_resolution.txt``; numbers of S1, hypotheses for other geometries until measured there).
"""

from __future__ import annotations

import math

import numpy as np

from lfphys.codes import coded
from lfphys.i18n import T

from .. import backend
from . import run_family
from . import schrodinger_nd as S

ABOUT = {
    "layer": "core", "kind": "method",
    "title": T("A line's stationary spectrum and its exact continuation (angular spectrum)"),
    "statement": T("The time Fourier transform of a run's wave on a line in free space is the stationary solution at "
                   "each energy on that line; its angular spectrum continues it exactly into the free half-space "
                   "beyond (evanescent components kept): the field and flux at any distance and the far-field "
                   "amplitude per angle, at many energies from one run."),
    "validity": T("a scalar wave in 2-D; the half-space beyond the line free (V = W = 0, no vector potential) up to "
                  "the window's absorbing face, which models open space; complete only for a run that ends with its "
                  "wave gone (the leftover) and a line that spans everything leaving at the angles used"),
    "basis": [T("Goodman, Introduction to Fourier Optics, ch. 3.10"),
              T("RB1 design (2026-12-14), §3.2 and §4 C3: the line recorder of R03's far field")],
    "conflicts": [],
}


def raised_cosine(x, lo: float, hi: float, width: float) -> np.ndarray:
    """Weights on samples ``x``: 1 on [lo + width, hi - width], rising and falling as (1 - cos(pi s / width)) / 2 over
    ``width`` at each end (s the distance from lo or hi inwards), 0 outside [lo, hi]. ``width`` 0: a hard cut."""
    x = np.asarray(x, float)
    w = float(width)
    s = np.minimum(x - lo, hi - x)
    if w <= 0:
        return (s >= 0).astype(float)
    return np.where(s < 0, 0.0, np.where(s >= w, 1.0, 0.5 * (1.0 - np.cos(math.pi * np.clip(s, 0.0, w) / w))))


def wavenumber(E, m: float = 1.0, hbar: float = 1.0):
    """k = sqrt(2 m E) / hbar of a free particle at energy E > 0."""
    E = np.asarray(E, float)
    return np.sqrt(2.0 * m * E) / hbar


def fast_size(n: int) -> int:
    """The smallest m >= n whose prime factors are 2, 3, 5, 7 (a fast FFT length)."""
    m = max(1, int(n))
    while True:
        r = m
        for q in (2, 3, 5, 7):
            while r % q == 0:
                r //= q
        if r == 1:
            return m
        m += 1


def _kz(q, k):
    kz = np.sqrt((k * k - q * q).astype(complex))
    return np.where(kz.imag < 0, -kz, kz)


#: the default zero padding of the angular spectrum (RB1 review R-E3, E3-5): a line close behind a scatterer holds
#: strong near-grazing components that the padded (periodic) sum folds back; at R03's screen (5.75 wavelengths beyond
#: S1's line) pad 2 erred 3.6-8.6e-5 in kappa, pad 64 a few 1e-7 (``angular_propagate``)
PAD = 64.0


def _spectrum(F, pad: float):
    F = np.asarray(F, complex)
    n = F.shape[-1]
    if not pad >= 1:
        raise ValueError(T("the zero padding of an angular spectrum is at least 1 (1: the periodic window)"))
    mlen = n if pad == 1 else fast_size(int(math.ceil(pad * n)))
    buf = np.zeros(F.shape[:-1] + (mlen,), complex)
    buf[..., :n] = F
    return np.fft.fft(buf, axis=-1), n, mlen


def angular_propagate(F, dx: float, k: float, dz: float, pad: float = PAD, derivative: bool = False):
    """The field of the line's samples ``F`` (spacing ``dx``; the last axis) at distance ``dz`` >= 0 beyond the line,
    by the exact angular spectrum at wavenumber ``k`` (evanescent components kept): on the same samples. ``pad`` > 1
    zero-pads the line to a fast length m >= pad n; ``pad`` = 1 keeps the window periodic, and then propagation by dz1
    and then dz2 equals propagation by dz1 + dz2 to round-off. The padded sum is still periodic (period m dx): a
    component near grazing travels |q| dz / k_z sideways and comes round into the samples' span. A line close behind a
    scatterer holds strong near-grazing components (a source's spectrum grows as 1 / k_z there), so a near-field
    target converges slowly and not monotonically in ``pad`` (RB1 F3: 2.5e-5 of a screen pattern's peak 5.75 wavelengths
    beyond a line 1.5 wavelengths behind a plate at pad 4, 1.1e-5 at 8 and 16, 1.4e-5 at 32, 3.5e-6 at 64, 2.7e-7 at
    256; review R-E3 and P-E3, over E 0.8–1.2 E0: the eight closures' κ at that screen errs by up to 8.6e-5 at pad 2,
    4.4e-5 at pad 4, 4.0e-6 at pad 16 and 3.8e-7 at pad 64, the default ``PAD``). Dropping the components that travel
    more than half the padded period sideways (Matsushima & Shimobaba's band limit) does not help: at that screen it
    gives 9.1e-6 at pad 16 and 1.0e-6 at pad 64 — those components carry real near-field content
    (``lfphys/sources/explore_RB1_2026-12-14/r03_pe3_pad.txt``). The far field (``far_field``: direct sums per angle)
    has no such wrap. ``derivative``: also d psi / dz (exact: i k_z per component). The line's field is taken as purely
    outgoing (``outgoing`` first if it is not)."""
    if not dz >= 0:
        raise coded(ValueError(T("angular spectrum: z ≥ 0 (backward propagation would amplify the evanescent "
                                 "components)")), "angular_spectrum.backward")
    A, n, mlen = _spectrum(F, pad)
    kz = _kz(2 * math.pi * np.fft.fftfreq(mlen, dx), k)
    B = A * np.exp(1j * kz * dz)
    psi = np.fft.ifft(B, axis=-1)[..., :n]
    if not derivative:
        return psi
    return psi, np.fft.ifft(1j * kz * B, axis=-1)[..., :n]


def outgoing(F, dF, dx: float, k: float, pad: float = PAD, kz_min: float = 0.2):
    """The outgoing (+z) part of a line's field from its values ``F`` and normal derivative ``dF`` (spacing ``dx``):
    per angular component a^+ = (F^ + dF^ / (i k_z)) / 2, on the same samples. Components with |k_z| < ``kz_min`` k
    (grazing: the split is singular there, and on a truncated line it mixes neighbouring components) are left as F^.
    In an open system (nothing returning from beyond the line) this is F itself, up to the derivative's error."""
    A, n, mlen = _spectrum(F, pad)
    D, _, _ = _spectrum(dF, pad)
    kz = _kz(2 * math.pi * np.fft.fftfreq(mlen, dx), k)
    ok = np.abs(kz) >= kz_min * k
    Ap = np.where(ok, 0.5 * (A + D / np.where(ok, 1j * kz, 1.0)), A)
    return np.fft.ifft(Ap, axis=-1)[..., :n]


def line_flux(F, dx: float, k: float, dz: float = 0.0, pad: float = PAD, m: float = 1.0, hbar: float = 1.0):
    """The stationary flux (hbar/m) Im(psi^* d_z psi) at distance ``dz`` >= 0 beyond the line, of the outgoing field
    whose line values are ``F`` (``angular_propagate`` with its exact derivative)."""
    psi, d = angular_propagate(F, dx, k, dz, pad, derivative=True)
    return hbar / m * np.imag(np.conj(psi) * d)


def far_field(F, x, k: float, theta, weights=None, dF=None, m: float = 1.0, hbar: float = 1.0):
    """The far-field amplitude A(theta) = sqrt(hbar / (2 pi m)) k cos(theta) F^(k sin theta) of the line's samples
    ``F`` at positions ``x`` (uniform), theta from the line's normal (towards +x positive), by a direct sum over the
    samples (any angles): F^(q) = sum_j w_j F_j e^{-i q x_j} dx with the ``weights`` w (a taper, ``raised_cosine``;
    None: 1). ``dF`` (the normal derivative on the line): the outgoing part per angle, (F^ + dF^ / (i k cos theta)) / 2.
    |A|^2 is the stationary flux per unit angle; the phase is referred to x = 0 on the line. Positions that are not
    uniform are refused."""
    x = np.asarray(x, float)
    th = np.atleast_1d(np.asarray(theta, float))
    w = np.ones_like(x) if weights is None else np.asarray(weights, float)
    dx = float(x[1] - x[0]) if x.size >= 2 else 0.0
    if not (x.ndim == 1 and dx > 0 and np.all(np.abs(np.diff(x) - dx) <= 1e-9 * dx)):
        raise ValueError(T("a far field needs the line's positions increasing and uniform"))
    E = np.exp(-1j * np.outer(k * np.sin(th), x))
    Fh = E @ (w * np.asarray(F, complex)) * dx
    c = np.cos(th)
    if dF is not None:
        Dh = E @ (w * np.asarray(dF, complex)) * dx
        Fh = 0.5 * (Fh + Dh / (1j * k * np.where(c > 0, c, 1.0)))
    A = math.sqrt(hbar / (2 * math.pi * m)) * k * c * Fh
    return A if np.ndim(theta) else A[0]


def energy_weights(energies) -> np.ndarray:
    """Trapezoid weights of an increasing energy grid (any spacing)."""
    E = np.asarray(energies, float)
    if E.size < 2 or np.any(np.diff(E) <= 0):
        raise ValueError(T("an energy grid needs at least two increasing energies"))
    w = np.zeros_like(E)
    d = np.diff(E)
    w[:-1] += 0.5 * d
    w[1:] += 0.5 * d
    return w


def layer_reflection_sampled(W, h: float, k, m: float = 1.0, hbar: float = 1.0):
    """The normal-incidence amplitude reflection |r| and the one-way transmission |t| of an absorbing layer given by
    its samples: ``W`` (>= 0, from free space into the layer, spacing ``h``; any profile), for the free wavenumbers
    ``k`` (array). Bremmer's first order (the WKB reflection of a smooth profile), integrated by parts so that no
    derivative of the samples is taken: r = -i int kappa ln(kappa / k) e^{2 i Phi(z)} dz, hbar^2 kappa^2 / 2m =
    E + i W (Im kappa >= 0), Phi(z) = int_0^z kappa; to first order in W it is Born's -(m / hbar^2 k) int W e^{2ikz} dz,
    and the absorption kills what the deep layer would add. The integrals are sums over the samples (the phase by the
    trapezoid rule): the band-limited view of the profile that the grid's wave has, so a sampled face reflects what its
    samples imply (the engine's quadratic layer, 2 E0 over 6 wavelengths: 1.8e-4 at E0; W0 (s/w)^4, 4 E0 over 8:
    2.3e-7; against ``schrodinger_nd.layer_reflection``'s transfer matrices of the continuous profile in the tests:
    within 2.5 % at h = lambda/16, within 7 % at lambda/8 where the sampled face itself differs). |t| = |e^{i Phi}| at
    the last sample: what crosses the layer (the estimate leaves out what would come back from beyond it). A wave at
    angle theta to the normal reflects as one of wavenumber k cos(theta) (a smooth face's reflection grows as a power
    of 1/k_n). Returns (|r|, |t|), arrays over ``k``."""
    W = np.asarray(W, float)
    k = np.atleast_1d(np.asarray(k, float))
    if W.ndim != 1 or W.size < 2 or not np.all(np.isfinite(W)) or not h > 0 or np.any(k <= 0):
        raise ValueError(T("a sampled layer needs at least two finite samples, a positive step and positive "
                           "wavenumbers"))
    kap = np.sqrt((k[:, None] ** 2 + 2j * m * W[None, :] / hbar**2).astype(complex))
    kap = np.where(kap.imag < 0, -kap, kap)
    phi = np.concatenate([np.zeros((k.size, 1), complex), np.cumsum(0.5 * h * (kap[:, 1:] + kap[:, :-1]), axis=1)],
                         axis=1)
    r = -1j * h * np.sum(kap * np.log(kap / k[:, None]) * np.exp(2j * phi), axis=1)
    return np.abs(r), np.abs(np.exp(1j * phi[:, -1]))


class LineRecorder:
    """F_E(x) = int psi(x, z_f, t) e^{iEt/hbar} dt on the grid plane ``index`` of ``axis`` (the line's normal: its
    +axis direction is "beyond") of a 2-D ``schrodinger_nd.Grid``, at every energy of ``energies`` (> 0), on the
    samples whose coordinate along the line lies in ``span`` (lo, hi; None: the whole line). ``order`` > 0 records
    the normal derivative too (the centred finite difference of that order; 0: values only).

    ``sample(psi, t)`` adds the wave at time t (the first call starts the record; then the trapezoid rule with the
    previous sample: any increasing times); ``state``/``set_state`` carry everything for a resume bit for bit
    (``LineRun`` does it for a ``run_family`` member). Attributes: ``x`` (the samples' coordinates), ``z`` (the line's),
    ``energies``, ``k``, ``F`` and ``dF`` (energies × samples), ``t_first``, ``t_last``, ``samples``."""

    def __init__(self, grid: S.Grid, axis: int, index: int, energies, span=None, order: int = 16):
        if grid.ndim != 2:
            raise ValueError(T("a line recorder needs a 2-D grid"))
        self.grid, self.axis, self.index = grid, int(axis), int(index)
        if self.axis not in (0, 1) or not 0 <= self.index < grid.shape[self.axis]:
            raise ValueError(T("a line recorder's axis or plane index lies outside the grid"))
        self.along = 1 - self.axis
        E = np.atleast_1d(np.asarray(energies, float))
        if E.size == 0 or not np.all(np.isfinite(E)) or np.any(E <= 0):
            raise ValueError(T("a line recorder needs positive energies"))
        self.energies = E
        self.k = wavenumber(E, grid.m, grid.hbar)
        xs = grid.axes[self.along]
        lo, hi = (-np.inf, np.inf) if span is None else (float(span[0]), float(span[1]))
        self.sel = np.nonzero((xs >= lo) & (xs <= hi))[0]
        if self.sel.size < 2 or np.any(np.diff(self.sel) != 1):
            raise ValueError(T("a line recorder's span must hold at least two samples"))
        self.x = xs[self.sel].copy()
        self.dx = float(grid.d[self.along])
        self.z = float(grid.axes[self.axis][self.index])
        self.order = int(order)
        if self.order:
            S.fd_weights(self.order)  # an even order
        h = max(self.order, 2) // 2  # the plane's values are read with a stencil of at least order 2
        if self.index - h < 0 or self.index + h >= grid.shape[self.axis]:
            raise ValueError(T("the flux plane is too close to the edge of the grid"))
        n = (E.size, self.sel.size)
        self.F = np.zeros(n, complex)
        self.dF = np.zeros(n, complex) if self.order else None
        self.t_first = self.t_last = None
        self.samples = 0
        self._prev = None  # (phase-weighted values, derivative) of the last sample
        self.checked = None  # check_free's result once it passed (the derived quantities need it)
        self._checked_to = None

    def _values(self, psi, op=None):
        if op is not None:
            pc, d = op.plane(psi, self.axis, self.index, max(self.order, 2))
        else:
            p = np.asarray(backend.to_numpy(psi))
            if p.ndim != 2:
                raise ValueError(T("a line recorder records a scalar wave"))
            pc, d = S.plane_values(self.grid, p, self.axis, self.index, max(self.order, 2), np)
        if pc.shape[0] != 1:
            raise ValueError(T("a line recorder records a scalar wave"))
        return pc[0][self.sel], (d[0][self.sel] if self.order else None)

    def sample(self, psi, t: float, op=None):
        """Add the wave ``psi`` at time ``t`` (``op``: its ``SplitOperator``, which reads the plane on its device)."""
        t = float(t)
        v, d = self._values(psi, op)
        ph = np.exp(1j * self.energies * (t / self.grid.hbar))[:, None]
        cur = (ph * v[None, :], None if d is None else ph * d[None, :])
        if self._prev is not None:
            h = t - self.t_last
            if not h > 0:
                raise ValueError(T("a line recorder's samples must come at increasing times"))
            self.F += 0.5 * h * (self._prev[0] + cur[0])
            if self.dF is not None:
                self.dF += 0.5 * h * (self._prev[1] + cur[1])
        else:
            self.t_first = t
        self._prev, self.t_last = cur, t
        self.samples += 1

    def state(self) -> dict:
        """Everything a resume needs, the passed check included (it belongs to the run's Hamiltonian)."""
        return {"F": self.F.copy(), "dF": None if self.dF is None else self.dF.copy(),
                "prev": None if self._prev is None else tuple(None if a is None else a.copy() for a in self._prev),
                "t_first": self.t_first, "t_last": self.t_last, "samples": self.samples,
                "checked": None if self.checked is None else dict(self.checked), "checked_to": self._checked_to}

    def set_state(self, st: dict):
        self.F = np.array(st["F"])
        self.dF = None if st["dF"] is None else np.array(st["dF"])
        self._prev = None if st["prev"] is None else tuple(None if a is None else np.array(a) for a in st["prev"])
        self.t_first, self.t_last, self.samples = st["t_first"], st["t_last"], int(st["samples"])
        if st.get("checked") is not None:  # a state saved before the check existed keeps this recorder's own
            self.checked, self._checked_to = dict(st["checked"]), st.get("checked_to")

    # --- free space ---------------------------------------------------------------------------------------------
    def check_free(self, H, to: float | None = None, tol: float = 1e-10, max_reflection: float | None = None,
                   band=None) -> dict:
        """Refuse (code ``line.not_free``) a line that is not in free space: V, W or a vector potential (``H``: a
        ``Hamiltonian``, a ``DrivenHamiltonian`` — its base and every term — or a dict of arrays "V", "W") on the
        line, in the slab between the line and the plane ``to`` (a coordinate beyond it), or — with ``to`` None, for
        the far field — anywhere beyond the line up to the window's face, where only a planar absorbing layer at the
        face is allowed (W the same across the span on every plane, not decreasing towards the face). The whole width
        of the window is checked: V and A are zero everywhere in that region, and outside the line's span W may only
        be a side layer (not decreasing outwards from the span's ends) — a scatterer beside the span, beyond the line,
        would send back waves that leave the span's ends. "Zero" is below ``tol`` times the smallest recorded energy
        (|V|, |W|; |q A| against tol hbar k_min): the erf tails of smooth edges never vanish exactly, and a potential
        of 1e-10 E turns a wave's phase by ~1e-10 k dz.

        The window's faces along the line's normal reflect (RB1 F3: they were R03's far-field floor): the result holds
        the normal-incidence amplitude reflection, at every recorded energy, of the face layer beyond the line
        ("reflection") and of the layer at the other end of the axis, behind the scatterer ("reflection_behind"; None
        where that end has no absorbing layer), from their sampled profiles on the span (``layer_reflection_sampled``),
        and what crosses the layer beyond ("leak", one way). ``max_reflection``: refuse (code ``line.face_reflects``)
        a face that reflects more at any recorded energy within ``band`` (lo, hi; None: every energy).

        A target plane ``to`` takes the region beyond it as the caller's: the field at the target is the continuation
        of the line's field as outgoing, so a wave sent back from beyond the target (it crosses the line too) must be
        negligible there. Returns {"z", "to", "layer_from" (the face layer's first plane, None without one), "energies",
        "reflection", "reflection_behind", "leak"}, also kept as ``checked``: the recorder's ``far_field`` needs a check
        with ``to`` None, its ``flux_at`` one that reaches the target."""
        fields = self._fields(H, float(tol))
        ax = self.axis
        n = self.grid.shape[ax]
        zs = self.grid.axes[ax]
        if to is not None and not float(to) >= self.z:
            raise ValueError(T("the target plane must lie beyond the line"))
        last = n - 1 if to is None else int(np.searchsorted(zs, float(to), side="right")) - 1
        sel = self.sel
        n_along = self.grid.shape[self.along]
        outward = (np.arange(sel[0], -1, -1), np.arange(sel[-1], n_along))  # from each end of the span outwards

        def full(a, i):
            return np.abs(np.asarray(a[i, :] if ax == 0 else a[:, i]))

        def refuse(what, i):
            raise coded(ValueError(T("the line at {z:.4g} is not in free space: {what} is not zero at {at:.4g} (on "
                                     "the line, between it and the target plane, beside its span other than a side "
                                     "layer, or beyond it other than a planar absorbing layer at the window's face)",
                                     z=self.z, what=what, at=float(zs[i]))),
                        "line.not_free", z=self.z, at=float(zs[i]), what=what)

        Wf = dict(fields)["W"]
        others = [(nm, a) for nm, a in fields if nm != "W"]
        layer = None
        prev = 0.0
        for i in range(self.index, last + 1):
            for nm, a in others:  # V and A: zero across the whole width
                if np.max(full(a, i)) > 1.0:
                    refuse(nm, i)
            wr = full(Wf, i)
            for idx in outward:  # beside the span only side layers: W not decreasing outwards
                s = wr[idx]
                if np.any(np.diff(s) < -(1.0 + 1e-12 * s[:-1])):
                    refuse("W", i)
            w = wr[sel]
            if layer is None:
                if np.max(w) <= 1.0:
                    continue
                if to is not None or i == self.index:
                    refuse("W", i)
                layer = i
            # the face layer: uniform across the span, not decreasing towards the face
            if np.max(w) - np.min(w) > 1e-12 * max(np.max(w), 1e-300) or np.min(w) < prev * (1 - 1e-12):
                refuse("W", i)
            prev = float(np.min(w))
        unit = float(tol) * float(np.min(self.energies))
        col = (Wf[:, sel[0]] if ax == 0 else Wf[sel[0], :]) * unit  # W along the normal (uniform across the span)
        h = float(self.grid.d[ax])
        refl = leak = behind = None
        if to is None and layer is not None:
            refl, leak = layer_reflection_sampled(col[self.index:], h, self.k, self.grid.m, self.grid.hbar)
        free_from = int(np.argmax(col <= unit)) if np.any(col <= unit) else 0
        if free_from > 0:  # the layer at the axis' low end, seen from inside (a wave going -axis)
            behind, _ = layer_reflection_sampled(col[free_from::-1], h, self.k, self.grid.m, self.grid.hbar)
        res = {"z": self.z, "to": None if to is None else float(zs[last]),
               "layer_from": None if layer is None else float(zs[layer]), "energies": self.energies.copy(),
               "reflection": refl, "reflection_behind": behind, "leak": leak}
        if max_reflection is not None:
            E = self.energies
            m = np.ones(E.size, bool) if band is None else (E >= float(band[0])) & (E <= float(band[1]))
            for face, r in (("beyond", refl), ("behind", behind)):
                if r is not None and np.any(m) and float(np.max(r[m])) > float(max_reflection):
                    j = int(np.flatnonzero(m)[np.argmax(r[m])])
                    args = dict(r=float(r[j]), E=float(E[j]), lim=float(max_reflection))
                    text = (T("the window's face beyond the line reflects {r:.2g} (amplitude, normal incidence) at "
                              "E = {E:.4g}, above the limit {lim:.2g}: make it smoother (a higher power, a longer "
                              "ramp)", **args) if face == "beyond" else
                            T("the window's face behind the scatterer reflects {r:.2g} (amplitude, normal incidence) "
                              "at E = {E:.4g}, above the limit {lim:.2g}: make it smoother (a higher power, a longer "
                              "ramp)", **args))
                    raise coded(ValueError(text), "line.face_reflects", face=face, energy=float(E[j]),
                                reflection=float(r[j]), limit=float(max_reflection))
        self.checked, self._checked_to = res, (None if to is None else float(to))
        return res

    def _require(self, dz: float | None):
        """Refuse (code ``line.unchecked``) a derived quantity the passed check does not cover: the far field
        (``dz`` None) needs the whole half-space beyond the line, a flux at ``dz`` the slab up to there."""
        c = self.checked
        if c is None:
            raise coded(ValueError(T("the line at {z:.4g} has not been checked for free space: call check_free with "
                                     "the run's Hamiltonian first", z=self.z)), "line.unchecked", z=self.z)
        if self._checked_to is not None and (dz is None or self.z + float(dz) > self._checked_to + 1e-9):
            raise coded(ValueError(T("the line at {z:.4g} was checked only up to {to:.4g}: the far field, or a flux "
                                     "beyond that plane, needs a check that reaches it", z=self.z,
                                     to=self._checked_to)), "line.unchecked", z=self.z, to=self._checked_to)

    def _fields(self, H, tol: float):
        """(name, array in units of its "zero" level) of every potential the check covers."""
        e = tol * float(np.min(self.energies))
        p = tol * self.grid.hbar * float(np.min(self.k))
        out = []

        def add(nm, a, unit):
            out.append((nm, np.broadcast_to(np.asarray(a, float), self.grid.shape) / unit))
        if isinstance(H, dict):
            for nm in ("V", "W"):
                if H.get(nm) is not None:
                    add(nm, H[nm], e)
        else:
            drive = H if isinstance(H, S.DrivenHamiltonian) else None
            base = drive.base if drive is not None else H
            for nm in ("V", "W"):
                if getattr(base, nm, None) is not None:
                    add(nm, getattr(base, nm), e)
            q = abs(float(getattr(base, "q", 1.0))) or 1.0
            if getattr(base, "A", None) is not None:
                for a in base.A_arrays():
                    add("A", q * np.asarray(a, float), p)
            if drive is not None:
                for arrs in drive.term_arrays():
                    for a in arrs:
                        add("A", q * np.asarray(a, float), p)
                for Vk, _ in drive.V_terms:
                    add("V", Vk, e)
        if not any(nm == "W" for nm, _ in out):
            out.append(("W", np.zeros(self.grid.shape)))
        return out

    # --- derived quantities --------------------------------------------------------------------------------------
    def weights(self, taper: float) -> np.ndarray:
        """A raised-cosine taper of ``taper`` at both ends of the span (``raised_cosine``)."""
        return raised_cosine(self.x, float(self.x[0]), float(self.x[-1]), taper)

    def line(self, i: int, taper: float = 0.0, use_outgoing: bool = False, pad: float = PAD):
        """Energy ``i``'s line field, tapered; ``use_outgoing``: its outgoing part first (needs the derivative). The
        recorded data: no check of free space needed (``far_field``, ``flux_at`` need it)."""
        F = self.F[i]
        if use_outgoing:
            if self.dF is None:
                raise ValueError(T("the outgoing part needs the line's normal derivative (order > 0)"))
            F = outgoing(F, self.dF[i], self.dx, float(self.k[i]), pad)
        return F * self.weights(taper)

    def far_field(self, i: int, theta, taper: float = 0.0, use_outgoing: bool = False):
        """``far_field`` of energy ``i`` (the taper on the span's ends; the outgoing part per angle if asked). Needs
        ``check_free`` passed with ``to`` None (code ``line.unchecked``)."""
        self._require(None)
        w = self.weights(taper)
        dF = None
        if use_outgoing:
            if self.dF is None:
                raise ValueError(T("the outgoing part needs the line's normal derivative (order > 0)"))
            dF = self.dF[i]
        return far_field(self.F[i], self.x, float(self.k[i]), theta, w, dF, self.grid.m, self.grid.hbar)

    def flux_at(self, i: int, dz: float, taper: float = 0.0, pad: float = PAD, use_outgoing: bool = False):
        """The stationary flux of energy ``i``'s line field at distance ``dz`` beyond the line (``line_flux``). Needs
        ``check_free`` passed up to that plane or beyond (code ``line.unchecked``)."""
        self._require(dz)
        return line_flux(self.line(i, taper, use_outgoing, pad), self.dx, float(self.k[i]), dz, pad, self.grid.m,
                         self.grid.hbar)


def parseval_flux(rec: LineRecorder, dz: float, taper: float = 0.0, pad: float = PAD, use_outgoing: bool = False):
    """The time-integrated flux through the plane ``dz`` beyond the line by Parseval: sum over the recorder's energies
    (trapezoid weights) of dE / (2 pi hbar) times the stationary flux (``LineRecorder.flux_at``). Equals the run's
    own time-integrated flux there when the energies cover the band with a step below 2 pi hbar / (the record's
    duration), the run is complete (nothing in transit between the line and the plane at its start and end), the line
    spans what reaches the plane's points, and the padded sum does not fold grazing waves back (``angular_propagate``:
    ``pad``)."""
    w = energy_weights(rec.energies)
    out = np.zeros(rec.x.size)
    for i in range(rec.energies.size):
        out += w[i] / (2 * math.pi * rec.grid.hbar) * rec.flux_at(i, dz, taper, pad, use_outgoing)
    return out


class LineRun(run_family.WaveRun):
    """A ``run_family.WaveRun`` that also feeds line recorders (``lines``: ``LineRecorder``s on its grid) after every
    step; its checkpoint carries their state, so ``run_family.common_end``'s two passes give the uninterrupted run's
    spectra bit for bit."""

    def __init__(self, op: S.SplitOperator, psi, lines=(), planes=(), order: int = 8, name: str = ""):
        super().__init__(op, psi, planes, order, name)
        self.lines = list(lines)
        for rec in self.lines:
            rec.sample(self.psi, op.t, op)

    def advance(self, n: int = 1):
        """``WaveRun.advance`` with the lines sampled after every step (its body repeated here: ``run_family`` has no
        per-step hook; a test pins this run without lines to ``WaveRun`` bit for bit, so a change there shows)."""
        op = self.op
        for _ in range(max(0, int(n))):
            self.psi = op.step(self.psi, 1)
            if self.planes:  # as WaveRun.advance
                J = [op.flux(self.psi, a, i, self.order) for a, i in self.planes]
                for k in range(len(J)):
                    self.flux[k] += 0.5 * (self._J[k] + J[k]) * op.dt
                self._J = J
            for rec in self.lines:
                rec.sample(self.psi, op.t, op)
        self.history.append((op.t, op.norm(self.psi)))

    def checkpoint(self) -> dict:
        st = super().checkpoint()
        st["lines"] = [rec.state() for rec in self.lines]
        return st

    def restore(self, st: dict):
        if len(st.get("lines", ())) != len(self.lines):
            raise ValueError(T("a saved line run holds {n} line records, this run has {m}", n=len(st.get("lines", ())),
                               m=len(self.lines)))
        super().restore(st)
        for rec, s in zip(self.lines, st["lines"]):
            rec.set_state(s)
