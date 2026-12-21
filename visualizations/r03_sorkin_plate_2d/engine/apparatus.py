# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""r03 apparatus (RB1 design ``lfphys/sources/explore_RB1_2026-12-14_design.md`` §3.5, R03-E4): three apertures in a
wall, each open or closed in a stated way, the window and the packet; the family of the eight closures run to one end,
and its analysis. No physics of its own: the waves are evolved by ``lfphys.core.quantum.schrodinger_nd`` (the split
operator, V − iW), the runs that are compared end at one time (``lfphys.core.quantum.run_family``), the far field and
the field at any distance come from a line's stationary spectrum (``lfphys.core.quantum.line_spectrum``), Sorkin's ε,
κ, the connected amplitudes and the closures' quality from ``lfphys.core.quantum.sorkin``.

Units of the computation (r12's): lengths in the de Broglie wavelength λ of the packet's mean momentum, ħ = m = 1, so
k₀ = 2π, v₀ = 2π, E₀ = 2π², a time unit is mλ²/ħ.

**The plate** (``Plate``). Apertures A, B, C of width a (B: a_B) centred at x = −d, 0, +d in a wall across the beam:
a **slab** of thickness w about z = 0 whose faces and whose apertures' edges are the engine's error-function steps of
10–90 % width ``edge`` (``scene.smooth_interval``), or a **light sheet** V(z) ∝ exp(−2z²/w²) (w its 1/e² radius) with
the same edges along x. The wall's material: **reflecting** (V = V₀ E₀, W = 0), **black** (V = 0, W = W_w E₀: the
Kirchhoff screen, absorbing what enters it), or the sheet (V₀ E₀). The wall is V_wall·p(z)·(1 − Σ_cut H_j(x)) − i
W_wall·p(z)·(1 − Σ_cut H_j(x)), the sum over the apertures cut through it, in the order A, B, C.

**An aperture's states.** Open: its hole is cut (or, for B with ``window_V``, the wall is lowered to V_B over B's width:
a tunnelling window, V_B = 0 the hole itself). Closed, by the plate's ``closure``:

* ``plug`` — a plug of the wall's own material: the hole is not cut, so the plate is the plate built without that
  aperture, bit for bit (``Plate(apertures=...)``; tested);
* ``other`` — a plug of the other standard material (an absorbing plug, W = W_other E₀, in a reflecting wall; a
  reflecting one, V = V_other E₀, in a black wall): the hole is cut and filled with the plug's profile;
* ``plugvw`` — a plug of its own V and W;
* ``front``, ``back`` — a separate strip of the wall's material, ``mask_t`` thick and ``mask_over`` wider than the hole
  on each side, ``mask_gap`` before the plate's entrance face or behind its exit face (Sinha et al. 2010 blocked their
  slits before the plate, Bach et al. 2013 behind it); the hole stays cut.

The eight configurations' potentials therefore differ only inside the closed apertures (with their masks), down to
the error-function tails of their edges (``Plate.region``; tested).

**The window and the packet** (``Geometry``). x: the free half-width ``x_free`` (where the screen and the far-field
line are recorded) and 6λ side layers W = 2E₀ (s/6)² beyond it (the prototype's: their reflection moves κ by ≤ 5×10⁻⁷,
RB1 F3). z: the faces normal to the beam are layers 4E₀ (s/8)⁴ over 8λ (RB1 F3: the prototype's quadratic 6λ, 2E₀
faces reflected an amplitude 1.8×10⁻⁴ at E₀, which a closure-dependent plate scattered back into the far field at one
energy: the far field's floor of up to 7×10⁻⁵ of κ). The packet's waist is where D-R03's prototype put it, z_w =
−(4.5σz + w/2 + 1) λ (the waist relative to the plate is physics: it sets the illumination); the packet is prepared
clear of the plate, its amplitude there and at the low face below ``START_TOL`` of its peak, by taking it back from the
waist by its exact free evolution (``Grid.free_gaussian``). The screen is the plane z = L (a grid sample), the far-field
line a grid line ``LINE_GAP`` behind the plate's exit face (or a back mask's), across the free width.

**The family** (``Family``): the eight closures on one grid, and the same eight on the companion grid (r12's rule:
1.2 times coarser with 2 dt, or 1.2 times finer when a coarser one would not resolve the edges), every run a
``line_spectrum.LineRun`` that records the time-integrated current through the screen (a centred difference of order
``FLUX_ORDER``, the trapezoid rule in t), the line's spectrum at the record energies and, on the main grid, the
stationary wave at E₀ on the region of the plate and the screen (``FieldRecorder``); all sixteen end at one time
(``run_family.common_end``: 1.1 × the slowest run's time to a norm below ``END_TOL``), and every run's leftover is
checked against κ² (``LEFTOVER_SHARE``).
"""

from __future__ import annotations

import math

import numpy as np

from lfphys.core import backend
from lfphys.core.quantum import line_spectrum as LS
from lfphys.core.quantum import run_family as RF
from lfphys.core.quantum import schrodinger_nd as S
from lfphys.core.quantum import sorkin as SK
from lfphys.core.quantum.scene import EDGE_STEPS, smooth_interval
from lfphys.i18n import T
from lfviz.errors import Refusal

K0 = 2 * math.pi             # the packet's mean wavenumber (λ = 1)
V0_SPEED = K0                # its speed ħk₀/m
E0 = 0.5 * K0 * K0           # its energy
APERTURES = "ABC"
CLOSURES = SK.CLOSURES       # ("0", "A", "B", "C", "AB", "AC", "BC", "ABC")
WALLS = ("reflecting", "black", "sheet")
CLOSURE_MODES = ("plug", "other", "plugvw", "front", "back")
OTHER_V, OTHER_W = 2.5, 2.0  # the other standard material (units of E₀): a reflecting plug, an absorbing one
EDGE_REACH = 2.5             # a slab's potential is below 10⁻⁸ of its height this many edge widths beyond its face
SHEET_REACH = 3.1            # a light sheet's below 10⁻⁸ beyond this many 1/e² radii
DT_E0 = 0.1                  # E₀ dt = 0.1 rad per step (r12's, the prototype's)
FLUX_ORDER = 16              # the screen's current by a centred difference of this order (the prototype's)
SIDE = (6.0, 2.0, 2)         # the window's sides: width λ, height E₀, power (the prototype's layers)
FACES = (8.0, 4.0, 4)        # the faces normal to the beam (RB1 F3)
FACE_MARGIN = 0.5            # free samples beyond a face's full height (F3's windows)
SCREEN_GAP = 2.0             # free space between the screen z = L and the high face (the flux stencil's room)
LINE_GAP = 1.5               # the far-field line this far behind the plate's exit face (F3: ≥ ~1.45λ from 0.5λ edges)
TAPER = 4.0                  # the line's raised-cosine taper at both ends (λ)
START_TOL = 1e-6             # the packet's amplitude at the plate and at the low face at t = 0, relative to its peak
END_TOL = 1e-9               # a run's end (pass 1 of the common end): less than this probability in the window
END_FACTOR = 1.1             # the family's end: this times the slowest run's time to END_TOL
LEFTOVER_SHARE = 1e-2        # every run's leftover at the end below this times κ² (the design's rule)
T_MAX_EXTRA = 120.0          # pass 1's cap: 4 × the flight's estimate plus this (mλ²/ħ)
E_STEP = 0.01                # the record energies' step (units of E₀): ≪ 2πħ / (the run's duration)
# the far field's thresholds for S1 at E₀dt = 0.1: ten times its resolution at θ = 0 and over |θ| ≤ 30° (1.3×10⁻⁶,
# 5.7×10⁻⁶: lfphys/sources/explore_RB1_2026-12-14/r03_pe3_resolution.txt; the time step's second-order error the
# largest part, which RB1 F3's «≤ 5×10⁻⁷» left out [error in earlier]); each screen's own: RES_FAR_SCREEN in viz.py
RES_FAR0, RES_FAR = 1.3e-5, 5.7e-5
MAX_REFLECTION = 1e-6        # a window face may reflect at most this amplitude over the screens' energies
THETA_DEG = np.round(np.arange(-60.0, 60.0 + 1e-9, 0.5), 6)  # far-field angles from the line's normal
THETA_MAX = 30.0             # the far field's largest |κ| is taken over |θ| ≤ this
PAD = 64.0                   # the angular spectrum's zero padding for the field at a distance: the padded sum folds the
                             # plate's near-grazing waves back, which reaches κ (RB1 F3: at L = 8 from S1's line pad 4
                             # errs up to 4.4×10⁻⁵, pad 64 ≤ 4×10⁻⁷)


def smooth_size(n: int, odd: bool = False) -> int:
    """The smallest m ≥ n whose prime factors are 2, 3, 5, 7 (odd: no factor 2): fast FFT lengths (the prototype's)."""
    m = max(1, int(n))
    while True:
        r = m
        for q in (2, 3, 5, 7):
            while r % q == 0:
                r //= q
        if r == 1 and (not odd or m % 2 == 1):
            return m
        m += 1


# ======================================================================================================================
# the plate
# ======================================================================================================================
class Plate:
    """Three apertures in a wall, each open or closed (the module's docstring). Lengths in λ, potentials in E₀.
    ``apertures``: the apertures this plate has (a plate built without one of them: the reference of a plug)."""

    def __init__(self, a=1.0, d=4.4, w=1.6, edge=0.5, wall="reflecting", V0=2.5, Ww=2.0, aB=None, closure="plug",
                 plug_V=0.0, plug_W=2.0, mask_gap=1.0, mask_t=1.0, mask_over=0.5, window_V=None,
                 other_V=OTHER_V, other_W=OTHER_W, apertures=APERTURES):
        self.a, self.d, self.w, self.edge = float(a), float(d), float(w), float(edge)
        self.wall, self.closure = str(wall), str(closure)
        self.V0, self.Ww = float(V0), float(Ww)
        self.aB = float(aB) if aB else self.a
        self.plug_V, self.plug_W = float(plug_V), float(plug_W)
        self.other_V, self.other_W = float(other_V), float(other_W)
        self.mask_gap, self.mask_t, self.mask_over = float(mask_gap), float(mask_t), float(mask_over)
        self.window_V = None if window_V is None else float(window_V)
        self.apertures = str(apertures)
        self.centres = {"A": -self.d, "B": 0.0, "C": self.d}
        self.widths = {"A": self.a, "B": self.aB, "C": self.a}
        self.check()

    # --- what the plate is -------------------------------------------------------------------------------------------
    def check(self):
        if self.wall not in WALLS:
            raise Refusal(T("unknown wall: {w}", w=self.wall), T("choose a reflecting wall, a black wall or a light "
                                                                 "sheet"))
        if self.closure not in CLOSURE_MODES:
            raise Refusal(T("unknown way of closing a slit: {c}", c=self.closure))
        if not (self.a > 0 and self.aB > 0 and self.w > 0 and self.edge > 0):
            raise Refusal(T("the slit widths, the wall's thickness and the edges must be positive"))
        gap = self.d - 0.5 * (self.a + self.aB)
        if gap <= 0:
            raise Refusal(T("the apertures overlap: the distance between their centres d = {d:.4g} λ must exceed "
                            "half the "
                            "sum of the widths ({s:.4g} λ)", d=self.d, s=0.5 * (self.a + self.aB)),
                          T("make d larger or the apertures narrower"))
        if self.wall == "sheet" and self.closure in ("front", "back", "other"):
            raise Refusal(T("a light sheet is closed only by plugs of its own light or of a stated V and W"),
                          T("close the slits with a plug of the wall's material or a plug of its own V and W"))
        if self.closure in ("front", "back") and not (self.mask_gap > 0 and self.mask_t > 0 and self.mask_over >= 0):
            raise Refusal(T("a mask needs a positive gap and thickness"))
        if self.window_V is not None and self.window_V < 0:
            raise Refusal(T("the window's height must not be negative"))
        if any(s not in APERTURES for s in self.apertures):
            raise ValueError(T("apertures: letters of ABC"))

    def wall_values(self) -> tuple[float, float]:
        """(V, W) of the wall's material, units of E₀."""
        if self.wall == "black":
            return 0.0, self.Ww
        return self.V0, 0.0

    def plug_values(self) -> tuple[float, float] | None:
        """(V, W) of a plug that is not the wall's own material (``other``, ``plugvw``), else None."""
        if self.closure == "plugvw":
            return self.plug_V, self.plug_W
        if self.closure == "other":
            return (self.other_V, 0.0) if self.wall == "black" else (0.0, self.other_W)
        return None

    def profile_z(self, z) -> np.ndarray:
        """The wall across z, 0..1: a slab of thickness w with edges, or the light sheet exp(−2z²/w²)."""
        z = np.asarray(z, float)
        if self.wall == "sheet":
            return np.exp(-2.0 * z * z / (self.w * self.w))
        return smooth_interval(z, -0.5 * self.w, 0.5 * self.w, self.edge)

    def hole(self, x, s: str) -> np.ndarray:
        c, wd = self.centres[s], self.widths[s]
        return smooth_interval(np.asarray(x, float), c - 0.5 * wd, c + 0.5 * wd, self.edge)

    def faces(self) -> tuple[float, float]:
        """The wall's extent along z (entrance, exit) beyond which its potential is below 10⁻⁸ of the wall's height:
        the slab's faces ± 2.5 edge widths (the error function's tail: erfc(2.5 erfinv(0.8)·2)/2 ≈ 10⁻¹⁰), the
        sheet's ±3.1 w (exp(−2·3.1²) ≈ 5×10⁻⁹)."""
        if self.wall == "sheet":
            return -SHEET_REACH * self.w, SHEET_REACH * self.w
        return -0.5 * self.w - EDGE_REACH * self.edge, 0.5 * self.w + EDGE_REACH * self.edge

    def front(self) -> float:
        """The first z of the apparatus where its potential is not negligible (a front mask's or the wall's)."""
        z0 = self.faces()[0]
        if self.closure == "front":
            z0 = min(z0, -0.5 * self.w - self.mask_gap - self.mask_t - EDGE_REACH * self.edge)
        return z0

    def exit(self) -> float:
        """The last z of the apparatus where its potential is not negligible (a back mask's or the wall's)."""
        z1 = self.faces()[1]
        if self.closure == "back":
            z1 = max(z1, 0.5 * self.w + self.mask_gap + self.mask_t + EDGE_REACH * self.edge)
        return z1

    def mask_box(self, s: str) -> tuple[float, float, float, float]:
        """A mask strip's box (x0, x1, z0, z1) for aperture s (front or back)."""
        c, half = self.centres[s], 0.5 * self.widths[s] + self.mask_over
        if self.closure == "front":
            z1 = -0.5 * self.w - self.mask_gap
            return c - half, c + half, z1 - self.mask_t, z1
        z0 = 0.5 * self.w + self.mask_gap
        return c - half, c + half, z0, z0 + self.mask_t

    def region(self, s: str, n_edges: float = 6.0) -> tuple[float, float, float, float]:
        """The box (x0, x1, z0, z1) of aperture s and of whatever closes it, ``n_edges`` edge widths around it: outside
        it a closure changes the potentials by less than the error-function tail there (6 edges: ~10⁻⁴⁸)."""
        c, half = self.centres[s], 0.5 * self.widths[s]
        m = n_edges * self.edge
        z0, z1 = self.faces()
        box = [c - half - m, c + half + m, z0 - m, z1 + m]
        if self.closure in ("front", "back"):
            mx0, mx1, mz0, mz1 = self.mask_box(s)
            box = [min(box[0], mx0 - m), max(box[1], mx1 + m), min(box[2], mz0 - m), max(box[3], mz1 + m)]
        return tuple(box)

    # --- the potentials ---------------------------------------------------------------------------------------------
    def potentials(self, grid: S.Grid, config: str) -> tuple[np.ndarray, np.ndarray]:
        """(V, W) of the plate with the apertures of ``config`` open (a closure name, "0" none), the others closed by
        the plate's ``closure``; arrays of the grid's shape (absolute: E₀ included; no window absorbers)."""
        opened = set(str(config)) - {"0"}
        if not opened <= set(APERTURES):
            raise ValueError(T("unknown closure: {c}", c=str(config)))
        if not opened <= set(self.apertures):
            raise ValueError(T("this plate has no aperture {s}", s="".join(sorted(opened - set(self.apertures)))))
        x, z = grid.axes
        pz = self.profile_z(z)[None, :]
        Vw, Ww = self.wall_values()
        plug = self.plug_values()
        cut = [s for s in APERTURES if s in self.apertures and
               (s in opened or self.closure in ("other", "plugvw", "front", "back"))]
        holes = {s: self.hole(x, s)[:, None] for s in cut}
        solid = 1.0
        if cut:
            tot = holes[cut[0]]
            for s in cut[1:]:
                tot = tot + holes[s]
            solid = 1.0 - tot
        prof = pz * solid
        V = np.broadcast_to(Vw * E0 * prof, grid.shape).copy()
        W = np.broadcast_to(Ww * E0 * prof, grid.shape).copy()
        if self.window_V is not None and "B" in opened:  # B's open form: the wall lowered to V_B over B's width
            V = V + self.window_V * E0 * holes["B"] * pz
        for s in self.apertures:
            if s in opened:
                continue
            if plug is not None:
                V = V + plug[0] * E0 * holes[s] * pz
                W = W + plug[1] * E0 * holes[s] * pz
            elif self.closure in ("front", "back"):
                x0, x1, z0, z1 = self.mask_box(s)
                strip = smooth_interval(x, x0, x1, self.edge)[:, None] * smooth_interval(z, z0, z1, self.edge)[None, :]
                V = V + Vw * E0 * strip
                W = W + Ww * E0 * strip
        return np.ascontiguousarray(V), np.ascontiguousarray(W)

    def params(self) -> dict:
        return {"a": self.a, "aB": self.aB, "d": self.d, "w": self.w, "edge": self.edge, "wall": self.wall,
                "V0": self.V0, "Ww": self.Ww, "closure": self.closure, "plug": self.plug_values(),
                "mask_gap": self.mask_gap, "mask_t": self.mask_t, "mask_over": self.mask_over,
                "window_V": self.window_V, "centres": [self.centres[s] for s in APERTURES],
                "widths": [self.widths[s] for s in APERTURES]}


# ======================================================================================================================
# the window, the packet, the records
# ======================================================================================================================
class Geometry:
    """The window, the packet, the screen and the far-field line for a ``Plate`` (the module's docstring), with the
    attribute names r12's ``Simulation`` reads (``a``, ``d``, ``w``, ``L``, ``sx``, ``sz``, ``h``, ``edge``,
    ``centers``, ``n_slits``, ``screen_half``, ``z_src``, ``z_min``, ``z_max``, ``x_half``; ``grid``, ``absorbers``,
    ``regions``).

    ``zgrid`` = (z of the first sample, number of samples) and ``faces`` = (low, high) override the rules (the
    reproduction of the design's runs); ``back`` the distance the packet is taken back from its waist (None: the rule).
    """

    def __init__(self, plate: Plate, L=8.0, sx=5.0, sz=2.0, x_free=18.0, h=1 / 8, screen_gap=SCREEN_GAP, side=SIDE,
                 faces_layer=FACES, start_tol=START_TOL, zgrid=None, faces=None, back=None, line_gap=LINE_GAP):
        self.plate = plate
        self.L, self.sx, self.sz, self.h = float(L), float(sx), float(sz), float(h)
        self.x_free = float(x_free)
        self.side, self.faces_layer = tuple(side), tuple(faces_layer)
        self.screen_gap = float(screen_gap)
        self.start_tol = float(start_tol)
        self.zgrid = zgrid
        # r12's names
        self.a, self.d, self.w, self.edge = plate.a, plate.d, plate.w, plate.edge
        self.centers = [plate.centres[s] for s in APERTURES]
        self.n_slits = 3
        self.screen_half = self.x_free
        self.screen_w, self.screen_W = self.faces_layer[0], self.faces_layer[1]
        self.X = self.x_free + self.side[0]
        self.x_half = self.X
        # the far-field line: LINE_GAP behind the slab's exit face (the prototype's w/2 + 1.5; at least 2.8 edge widths,
        # where the error-function tail is below 10⁻¹² of the wall), behind a back mask likewise, or 3.8 w + 0.5 behind
        # the light sheet's middle (its Gaussian below 3×10⁻¹³ of its height): line_spectrum's check needs the
        # potential below 10⁻¹⁰ of the smallest recorded energy there
        gap = max(float(line_gap), 2.8 * plate.edge)
        if plate.closure == "back":
            self.z_line = 0.5 * plate.w + plate.mask_gap + plate.mask_t + gap
        elif plate.wall == "sheet":
            self.z_line = 3.8 * plate.w + 0.5
        else:
            self.z_line = 0.5 * plate.w + gap
        if self.L < self.z_line + 1.0:
            raise Refusal(T("the screen must stand behind the far-field line (z = {z:.3g} λ) by at least 1 λ",
                            z=self.z_line), T("take L ≥ {m:.3g} λ", m=self.z_line + 1.0))
        # the packet: its waist where the prototype put it; started clear of the plate by its free evolution
        self.z_waist = -(4.5 * self.sz + 0.5 * plate.w + 1.0)
        D = 2.0 * self.sz * math.sqrt(math.log(1.0 / self.start_tol))
        if back is None:
            z_start = min(self.z_waist, plate.front() - D)
            self.back = self.z_waist - z_start
        else:
            self.back = float(back)
        self.tau_back = self.back / V0_SPEED
        self.z_src = self.z_waist - self.back           # the packet's centre at t = 0
        st = self.sigma_t(self.tau_back)
        if faces is None:
            self.face_lo = self.z_src - 2.0 * st[1] * math.sqrt(math.log(1.0 / self.start_tol))
            self.face_hi = self.L + self.screen_gap
        else:
            self.face_lo, self.face_hi = float(faces[0]), float(faces[1])
        if self.face_hi < self.L + 1.0:
            raise Refusal(T("the window's high face must be at least 1 λ behind the screen"))
        self.z_min = self.face_lo - 6.0                 # r12's: z_min + its 6 λ layer = the low face
        g = self.grid()
        self.z_max = float(g.axes[1][-1])
        self.z_lo = float(g.axes[1][0])

    def sigma_t(self, tau: float) -> tuple[float, float]:
        """The packet's widths (|ψ|²'s standard deviations in x and z) a time tau from its waist (ħ = m = 1)."""
        return (self.sx * math.sqrt(1.0 + (tau / (2.0 * self.sx ** 2)) ** 2),
                self.sz * math.sqrt(1.0 + (tau / (2.0 * self.sz ** 2)) ** 2))

    # --- the grid ----------------------------------------------------------------------------------------------------
    def grid(self, h: float | None = None) -> S.Grid:
        """The grid of step h: x symmetric about 0 with x = 0 a sample (an odd fast count over ±(x_free + side)); z
        samples at L + n h (the screen a sample on every grid), from at most a face layer and FACE_MARGIN beyond the low
        face to at least as far beyond the high face, extended downwards to a fast count."""
        h = float(h or self.h)
        nx = smooth_size(int(math.ceil(2 * self.X / h)) | 1, odd=True)
        if self.zgrid is not None and abs(h - self.h) < 1e-15:
            z0, nz = float(self.zgrid[0]), int(self.zgrid[1])
            zc = z0 + (nz // 2) * h
            return S.Grid((nx, nz), h, m=1.0, hbar=1.0, center=(0.0, zc))
        span = self.faces_layer[0] + FACE_MARGIN
        zlo, zhi = self.face_lo - span, self.face_hi + span
        na = int(math.ceil((zhi - self.L) / h - 1e-9))
        nb = int(math.ceil((self.L - zlo) / h - 1e-9))
        nz = smooth_size(nb + na + 1)
        nb = nz - na - 1
        zc = self.L - (nb - nz // 2) * h
        return S.Grid((nx, nz), h, m=1.0, hbar=1.0, center=(0.0, zc))

    def absorbers(self, g: S.Grid) -> np.ndarray:
        """W of the window (absolute): the side layers from the grid's x ends, the faces' layers from the faces."""
        sw, sW, sp = self.side
        W = S.absorbing_layer(g, 0, "low", sw, sW * E0, int(sp)) + S.absorbing_layer(g, 0, "high", sw, sW * E0, int(sp))
        fw, fW, fp = self.faces_layer
        z = g.axes[1]
        wz = fW * E0 * (np.clip((self.face_lo - z) / fw, 0.0, 1.0) ** int(fp)
                        + np.clip((z - self.face_hi) / fw, 0.0, 1.0) ** int(fp))
        return np.ascontiguousarray(W + wz[None, :])

    def regions(self, g: S.Grid, zL: float) -> dict:
        """r12's detectors' masks: beyond the screen's face, the source side (before the low face), the sides, and
        everything before the plate's middle."""
        X, Z = g.mesh()
        X = np.broadcast_to(X, g.shape)
        Z = np.broadcast_to(Z, g.shape)
        beyond = Z > zL
        back = Z < self.face_lo
        side = (np.abs(X) > self.screen_half) & ~back & ~beyond
        return {"beyond": beyond, "back": back, "side": side, "before": Z < 0}

    def packet(self, g: S.Grid) -> np.ndarray:
        """The Gaussian packet (|ψ|²'s widths sx, sz at its waist z_w, mean wavenumber k₀ along z) at t = 0, a time
        back/v₀ before its waist, by its exact free evolution; normalised on the grid."""
        psi = g.free_gaussian(-self.tau_back, (0.0, self.z_waist), (0.0, K0), (self.sx, self.sz)) if self.back > 0 \
            else g.gaussian((0.0, self.z_waist), (0.0, K0), (self.sx, self.sz))
        return psi / math.sqrt(g.norm(psi))

    def t_end_estimate(self) -> float:
        """An upper estimate of the time until the wave has left the window (r12's, from the geometry)."""
        return (abs(self.z_src) + self.L + 4 * self.sz + 2 * self.screen_half) / V0_SPEED

    def companion_step(self) -> float:
        """r12's companion: 1.2 times coarser, or 1.2 times finer when the coarser one would not resolve the edges
        (the engine's edge rule: an edge of at least EDGE_STEPS grid steps)."""
        hc = 1.2 * self.h
        return hc if self.edge >= EDGE_STEPS * hc * (1 - 1e-9) else self.h / 1.2

    def energies(self, step: float = E_STEP) -> np.ndarray:
        """The record energies (units of E₀): the packet's band k₀ ± 4.5 σ_k (σ_k = 1/(2σz), the standard deviation of
        |ψ̃(k)|² for |ψ|²'s σz), on a grid of ``step`` that holds 1."""
        sk = 1.0 / (2.0 * self.sz)
        lo = max(0.1, ((K0 - 4.5 * sk) / K0) ** 2)
        hi = ((K0 + 4.5 * sk) / K0) ** 2
        n0, n1 = int(math.floor(lo / step + 1e-9)), int(math.ceil(hi / step - 1e-9))
        return np.round(np.arange(n0, n1 + 1) * step, 10)

    def params(self) -> dict:
        return {"L": self.L, "sx": self.sx, "sz": self.sz, "x_free": self.x_free, "h": self.h, "X": self.X,
                "z_waist": self.z_waist, "back": self.back, "z_src": self.z_src, "face_lo": self.face_lo,
                "face_hi": self.face_hi, "z_line": self.z_line, "side": list(self.side),
                "faces": list(self.faces_layer),
                "plate": self.plate.params()}


def resolution(plate: Plate, geo: Geometry, h: float) -> dict:
    """The engine's resolution rule for the wave next to the wall (``scene``: the largest wavenumber
    K = k₀ + 6σ_k raised by the potential energy it can convert, K_loc = √(K² + 2m V), within 2/3 of the grid's band
    π/h): the ratio K_loc / (2π/3h), which must stay below 1; and the largest wall height that passes."""
    K = K0 + 6.0 / (2.0 * geo.sz)
    Vmax = max(plate.wall_values()[0], (plate.plug_values() or (0.0, 0.0))[0])
    band = 2.0 / 3.0 * math.pi / h
    K_loc = math.sqrt(K * K + 2.0 * Vmax * E0)
    return {"ratio": K_loc / band, "K_loc": K_loc, "band": band, "V_cap": (band * band - K * K) / (2.0 * E0)}


# --- the stationary wave at one energy over a region ---------------------------------------------------------------
class FieldRecorder:
    """ψ_E(x, z) = ∫ ψ(x, z, t) e^{iEt/ħ} dt on a region of the grid (``sel``: a pair of index slices) at one energy,
    by the trapezoid rule over the run's samples (``line_spectrum.LineRecorder``'s rule on a whole region): the
    stationary wave at E weighted by the packet's amplitude at E. A recorder of ``LineRun`` (``sample``, ``state``,
    ``set_state``)."""

    def __init__(self, grid: S.Grid, energy: float, sel):
        self.grid, self.E, self.sel = grid, float(energy), tuple(sel)
        shp = tuple(len(range(*s.indices(n))) for s, n in zip(self.sel, grid.shape))
        self.F = np.zeros(shp, complex)
        self._prev = None
        self.t_last = None
        self.samples = 0

    def sample(self, psi, t: float, op=None):
        t = float(t)
        p = np.asarray(backend.to_numpy(psi))[self.sel]
        cur = p * np.exp(1j * self.E * t / self.grid.hbar)
        if self._prev is not None:
            hstep = t - self.t_last
            if not hstep > 0:
                raise ValueError(T("a line recorder's samples must come at increasing times"))
            self.F += 0.5 * hstep * (self._prev + cur)
        self._prev, self.t_last = cur, t
        self.samples += 1

    def state(self) -> dict:
        return {"F": self.F.copy(), "prev": None if self._prev is None else self._prev.copy(), "t_last": self.t_last,
                "samples": self.samples}

    def set_state(self, st: dict):
        self.F = np.array(st["F"])
        self._prev = None if st["prev"] is None else np.array(st["prev"])
        self.t_last, self.samples = st["t_last"], int(st["samples"])


class Bench:
    """One grid of a family: the plate's eight configurations as Hamiltonians, the screen, the line, the region of the
    stationary images. ``grid``/``W_window`` override the geometry's (the reproduction of the design's runs)."""

    def __init__(self, geo: Geometry, h: float, dt: float, energies, image_E: float | None = 1.0, grid=None,
                 W_window=None, flux_order: int = FLUX_ORDER):
        self.geo, self.dt = geo, float(dt)
        self.g = g = geo.grid(h) if grid is None else grid
        self.h = float(g.d[0])
        self.W_win = geo.absorbers(g) if W_window is None else W_window
        self.flux_order = int(flux_order)
        x, z = g.axes
        self.iL = int(np.argmin(np.abs(z - geo.L)))
        self.zL = float(z[self.iL])
        self.iF = int(np.argmin(np.abs(z - geo.z_line)))
        self.zF = float(z[self.iF])
        self.span = (-geo.x_free - 1e-9, geo.x_free + 1e-9)
        self.free = np.abs(x) <= geo.x_free + 1e-9
        self.xs = x[self.free]
        self.i0 = int(np.argmin(np.abs(self.xs)))
        self.energies = np.asarray(energies, float)
        self.image_E = image_E
        # the stationary images' region: the free width, from 4λ before the apparatus to the screen
        iz0 = int(np.searchsorted(z, geo.plate.front() - 4.0))
        self.img_sel = (slice(int(np.argmax(self.free)), int(len(x) - np.argmax(self.free[::-1]))),
                        slice(iz0, self.iL + 1))

    def hamiltonian(self, config: str) -> S.Hamiltonian:
        V, Wp = self.geo.plate.potentials(self.g, config)
        return S.Hamiltonian(self.g, V=V, W=Wp + self.W_win)

    def member(self, config: str, psi0=None, op=None) -> LS.LineRun:
        """One configuration's run: a ``LineRun`` with the screen's current, the line's spectrum (values only) and, if
        the bench has an image energy, the stationary wave over the image region. ``op``: an operator built already
        (r12's main run)."""
        H = None
        if op is None:
            H = self.hamiltonian(config)
            op = S.SplitOperator(H, self.dt, track_absorbed=True, force_cpu=True, why=T("a family of runs compared"))
        rec = LS.LineRecorder(self.g, 1, self.iF, self.energies * E0, span=self.span, order=0)
        # the line in free space over the whole width, and the window's faces reflecting below MAX_REFLECTION over the
        # energies the screens show (a bad face is a refusal, not a silent floor: RB1 F3, review R-E3, E3-4)
        ce = curve_energies(self.geo.sz, self.energies)
        band = (float(ce[0]) * E0, float(ce[-1]) * E0) if ce.size else None
        rec.check_free(H if H is not None else op.H, max_reflection=MAX_REFLECTION, band=band)
        lines = [rec]
        if self.image_E is not None:
            lines.append(FieldRecorder(self.g, self.image_E * E0, self.img_sel))
        psi = self.geo.packet(self.g) if psi0 is None else psi0
        return LS.LineRun(op, psi, lines=lines, planes=[(1, self.iL)], order=self.flux_order, name=config)


# ======================================================================================================================
# the family of the eight closures and its analysis
# ======================================================================================================================
def curve_energies(sz: float, record) -> np.ndarray:
    """The energies of the far field's κ(0, E) curve (units of E₀): the record's within 0.8–1.2 for a long packet
    (σz ≥ 1.5 λ; RB1 F3: κ_far(0, E) swings ±10⁻³ there and E₀ sits on a zero crossing), 0.65–1.35 for a short one."""
    lo, hi = (0.8, 1.2) if sz >= 1.5 else (0.65, 1.35)
    E = np.asarray(record, float)
    return E[(E >= lo - 1e-9) & (E <= hi + 1e-9)]


def axis_energies(sz: float) -> np.ndarray:
    """The energies the screens show (units of E₀): 0.85–1.15 for a long packet (σz ≥ 1.5 λ), 0.7–1.3 for a short one
    (the design's 13 energies of «Slit width»), every 0.05."""
    if sz >= 1.5:
        return np.round(np.arange(17, 24) * 0.05, 10)
    return np.round(np.arange(14, 27) * 0.05, 10)


class Family:
    """The eight closures on the main grid and, with ``companion``, on the companion grid, run to one end
    (``run_family.common_end``) and analysed (``analyse``)."""

    def __init__(self, geo: Geometry, companion: bool = True, image_E: float | None = 1.0, tol: float = END_TOL,
                 t_max: float | None = None, energies=None, grid=None, W_window=None, log=None, dt_E0: float = DT_E0):
        self.geo, self.log = geo, log
        self.dt = dt_E0 / E0
        self.energies = geo.energies() if energies is None else np.asarray(energies, float)
        self.axis_E = axis_energies(geo.sz)
        self.main = Bench(geo, geo.h, self.dt, self.energies, image_E, grid=grid, W_window=W_window)
        self.comp = Bench(geo, geo.companion_step(), 2 * self.dt, self.energies, None) if companion else None
        self.tol = float(tol)
        # wide slits ring in their channels' near-cutoff modes (design §3.3 A: an e-fold time 2.2 at a = 2λ, an end at
        # 113 for a = 3λ): a generous cap, which costs nothing when the norm falls below tol before it
        self.t_max = float(t_max) if t_max else 4.0 * geo.t_end_estimate() + T_MAX_EXTRA
        self.runs, self.end, self.result = {}, None, None

    def build(self):
        main = [self.main.member(c) for c in CLOSURES]
        comp = [self.comp.member(c) for c in CLOSURES] if self.comp is not None else []
        for r in comp:
            r.name = r.name + "_c"
        return main + comp

    def run(self):
        runs = self.build()
        self.end = RF.common_end(runs, self.tol, self.t_max, factor=END_FACTOR)
        self.runs = {r.name: r for r in runs}
        return self.end

    def analyse(self) -> dict:
        self.result = analyse(self.main, {c: self.runs[c] for c in CLOSURES},
                              {c: self.runs[c + "_c"] for c in CLOSURES} if self.comp is not None else None,
                              self.comp, self.end, self.axis_E)
        return self.result


def _peak_core(x, k, core):
    m = np.abs(x) <= core + 1e-9
    v = np.abs(k[m])
    return float(np.max(v)) if v.size else float("nan")


def near_field(bench: Bench, runs: dict) -> dict:
    """The screen: the time-integrated current through z = L on the free width per closure (per unit length), and
    Sorkin's analysis of it (``sorkin.analyse(P=…, peak=True)``: κ normalised by the triple pattern's central maximum,
    Sawant et al.'s I_max — P_ABC at x = 0 where the centre is a maximum, else the peak nearest it); ``x_norm`` where
    that maximum is."""
    P = {c: np.asarray(runs[c].flux[0])[bench.free] for c in CLOSURES}
    an = SK.analyse(P=P, centre=bench.i0, peak=True)
    return {"x": bench.xs, "P": P, **an, "x_norm": float(bench.xs[int(an["norm_index"])])}


def far_field(bench: Bench, runs: dict, energies_E0, theta_deg=THETA_DEG) -> dict:
    """The far field per energy: A_S(θ, E) from each closure's line spectrum (``LineRecorder.far_field``, taper
    ``TAPER``) at the energies ``energies_E0`` (a subset of the record's), and Sorkin's analysis of the amplitudes
    (κ normalised per energy by the triple pattern's central maximum, found from θ = 0, the connected amplitudes, the
    decomposition, the closures' quality); ``A0`` the triple amplitude's modulus there per energy (the normaliser's
    square root)."""
    th = np.radians(np.asarray(theta_deg, float))
    j0 = int(np.argmin(np.abs(th)))
    recs = {c: runs[c].lines[0] for c in CLOSURES}
    idx = [int(np.argmin(np.abs(recs["ABC"].energies / E0 - e))) for e in energies_E0]
    A = {c: np.stack([recs[c].far_field(i, th, taper=TAPER) for i in idx]) for c in CLOSURES}
    an = SK.analyse(A=A, centre=j0, peak=True)
    A0 = np.abs(A["ABC"][np.arange(len(idx)), an["norm_index"]])
    return {"theta": np.asarray(theta_deg, float), "j0": j0, "E": np.asarray(energies_E0, float), "A": A, "A0": A0,
            **an}


def far_curve(bench: Bench, runs: dict, energies_E0) -> dict:
    """κ_far(0, E) and the largest |κ_far(θ, E)| over |θ| ≤ THETA_MAX at every energy of ``energies_E0`` (the record's):
    the far field against the energy (``far_field`` on the angles within THETA_MAX)."""
    th = THETA_DEG[np.abs(THETA_DEG) <= THETA_MAX + 1e-9]
    f = far_field(bench, runs, energies_E0, th)
    return {"E": np.asarray(energies_E0, float), "k0": f["kappa"][:, f["j0"]].astype(float),
            "kmax": np.max(np.abs(f["kappa"]), axis=1), "kappa": f["kappa"]}


def far_integrated(bench: Bench, runs: dict, theta_deg=THETA_DEG) -> dict:
    """The energy-integrated far field Σ_E w_E |A_S(θ, E)|² / 2πħ over the record energies (the far-field limit of
    the screen's time-integrated flux), and its κ."""
    th = np.radians(np.asarray(theta_deg, float))
    j0 = int(np.argmin(np.abs(th)))
    rec0 = runs["ABC"].lines[0]
    wE = LS.energy_weights(rec0.energies)
    P = {}
    for c in CLOSURES:
        rec = runs[c].lines[0]
        acc = np.zeros(th.size)
        for i in range(rec.energies.size):
            acc += wE[i] / (2 * math.pi) * np.abs(rec.far_field(i, th, taper=TAPER)) ** 2
        P[c] = acc
    an = SK.analyse(P=P, centre=j0, peak=True)
    return {"theta": np.asarray(theta_deg, float), "P": P, **an}


def distances(bench: Bench, geo: Geometry) -> np.ndarray:
    """The screen distances (λ from the plate's middle) at which κ is computed from the line (Parseval): from 1 λ
    behind the line to 64 λ, with the screen's own L among them."""
    base = [bench.zF + 1.0, 4.0, 6.0, 8.0, 12.0, 16.0, 24.0, 32.0, 48.0, 64.0]
    out = sorted({round(v, 6) for v in base if v >= bench.zF + 1.0 - 1e-9} | {round(bench.zL, 6)})
    return np.asarray(out, float)


def at_distance(bench: Bench, runs: dict, Ls) -> dict:
    """κ at screen distances ``Ls`` from the line's spectrum (``line_spectrum.parseval_flux``: Σ_E w_E j_E(x, L) / 2πħ,
    the time-integrated flux by the energy route, padded by PAD): κ(0), max |κ| over the screen's core (each over the
    pattern's own central maximum, ``x_norm``: its place) and the near field's κ(x) at the screen's own L (the second
    route beside the time-domain record)."""
    out = {"L": np.asarray(Ls, float), "k0": [], "kmax": [], "x_norm": []}
    rec0 = runs["ABC"].lines[0]
    xs = rec0.x
    i0 = int(np.argmin(np.abs(xs)))
    core = bench.geo.d + bench.geo.a
    for Lz in Ls:
        dz = float(Lz) - bench.zF
        P = {c: LS.parseval_flux(runs[c].lines[0], dz, taper=TAPER, pad=PAD) for c in CLOSURES}
        an = SK.analyse(P=P, centre=i0, peak=True)
        out["x_norm"].append(float(xs[int(an["norm_index"])]))
        out["k0"].append(float(an["kappa"][i0]))
        out["kmax"].append(_peak_core(xs, an["kappa"], core))
        if abs(float(Lz) - bench.zL) < 1e-6:
            out["at_L"] = {"x": xs, "kappa": an["kappa"], "P_ABC": P["ABC"]}
    out["k0"], out["kmax"], out["x_norm"] = np.asarray(out["k0"]), np.asarray(out["kmax"]), np.asarray(out["x_norm"])
    return out


def images(bench: Bench, runs: dict, max_px: int = 120) -> dict | None:
    """The stationary waves at the image energy over the image region: |ψ_ABC| and the looped (connected) waves c_AB,
    c_AC, c_ABC (``sorkin.connected``: exact by linearity), block-averaged to at most ``max_px`` along an axis, as
    log10 of the amplitude relative to the largest |ψ_ABC| there."""
    if bench.image_E is None:
        return None
    F = {c: runs[c].lines[1].F for c in CLOSURES}
    con = SK.connected(F)
    ref = float(np.max(np.abs(F["ABC"])))
    if not ref > 0:
        return None
    nx, nz = F["ABC"].shape
    ds = max(1, int(math.ceil(max(nx, nz) / max_px)))
    mx, mz = (nx // ds) * ds, (nz // ds) * ds

    def red(a):
        r = np.sqrt((np.abs(a[:mx, :mz]) ** 2).reshape(mx // ds, ds, mz // ds, ds).mean(axis=(1, 3)))
        return np.log10(np.maximum(r / ref, 1e-12))
    x = bench.g.axes[0][bench.img_sel[0]]
    z = bench.g.axes[1][bench.img_sel[1]]
    return {"shape": [mx // ds, mz // ds], "ds": ds, "x": [float(x[0]), float(x[mx - 1])],
            "z": [float(z[0]), float(z[mz - 1])], "E": float(bench.image_E),
            "ABC": red(F["ABC"]), "AB": red(con["AB"]), "AC": red(con["AC"]), "ABC_c": red(con["ABC"])}


def _mirror_dev(P: dict, flip) -> float:
    """The largest deviation from the mirror x → −x of the eight closures' intensities ``P`` (``flip`` reverses the
    last axis): P_A against P_C, P_AB against P_BC, and ABC, B, AC, 0 against themselves."""
    return max(float(np.max(np.abs(P["A"] - flip(P["C"])))), float(np.max(np.abs(P["AB"] - flip(P["BC"])))),
               *[float(np.max(np.abs(P[c] - flip(P[c])))) for c in ("ABC", "B", "AC", "0")])


def symmetry(near: dict, far: dict) -> float:
    """The mirror x → −x: P_A(x) = P_C(−x), P_AB(x) = P_BC(−x), and the symmetric closures (ABC, B, AC, 0) equal
    their mirror image, on the screen and in the far field (θ → −θ, every energy); the largest deviation relative to
    the triple pattern's peak there, whichever is larger."""
    P = near["P"]
    dev = _mirror_dev(P, lambda a: a[::-1]) / float(np.max(np.abs(P["ABC"])))
    I = {c: np.abs(far["A"][c]) ** 2 for c in CLOSURES}
    devf = _mirror_dev(I, lambda a: a[..., ::-1]) / float(np.max(I["ABC"]))
    return max(dev, devf)


def analyse(bench: Bench, runs: dict, comp_runs: dict | None, comp_bench: Bench | None, end: dict | None,
            axis_E) -> dict:
    """Everything a point shows (the module's docstring): the near field and its κ(x), the far field per axis energy
    and its κ(θ), the connected amplitudes and the closures' quality at θ = 0, the energy-integrated far field, κ at
    other distances from the line, the stationary looped waves, the companion's κ (the numerical error from above),
    the leftover check, the norms, the symmetry."""
    geo = bench.geo
    near = near_field(bench, runs)
    far = far_field(bench, runs, axis_E)
    several = bench.energies.size >= 2  # the energy integrals need a band (the reproduction runs record one energy)
    fint = far_integrated(bench, runs) if several else None
    dist = at_distance(bench, runs, distances(bench, geo)) if several else {}
    core = geo.d + geo.a
    kn = near["kappa"]
    th = far["theta"]
    in30 = np.abs(th) <= THETA_MAX + 1e-9
    kf = far["kappa"]
    curve = far_curve(bench, runs, curve_energies(geo.sz, bench.energies)) if several else None
    out = {"near": near, "far": far, "far_int": fint, "dist": dist, "images": images(bench, runs), "curve": curve,
           "kn0": float(kn[bench.i0]), "kn_max": _peak_core(near["x"], kn, core),
           "kf0": kf[:, far["j0"]].astype(float), "kf_max": np.max(np.abs(kf[:, in30]), axis=1)}
    scale = max(out["kn_max"], float(np.max(out["kf_max"])))
    out["kappa_scale"] = scale
    # the companion: the same analysis on its grid (its far field at the same energies)
    if comp_runs is not None:
        cn = near_field(comp_bench, comp_runs)
        cf = far_field(comp_bench, comp_runs, axis_E)
        from scipy.interpolate import CubicSpline  # the companion's x samples are not the run's (its step is 1.2 h)
        kc = CubicSpline(cn["x"], cn["kappa"])(near["x"])
        out["comp"] = {"kn0": float(cn["kappa"][comp_bench.i0]), "kn_max": _peak_core(cn["x"], cn["kappa"], core),
                       "kappa_near": kc, "kf0": cf["kappa"][:, cf["j0"]].astype(float),
                       "kf_max": np.max(np.abs(cf["kappa"][:, in30]), axis=1), "kappa_far": cf["kappa"]}
        out["err_near"] = np.abs(kn - kc)
        out["err_near0"] = abs(out["kn0"] - out["comp"]["kn0"])
        out["err_near_max"] = float(np.max(np.abs(kn - kc)[np.abs(near["x"]) <= core + 1e-9]))
        out["err_far"] = np.max(np.abs(kf[:, in30] - cf["kappa"][:, in30]), axis=1)
        if curve is not None:
            cc = far_curve(comp_bench, comp_runs, curve["E"])
            out["comp"]["curve_k0"] = cc["k0"]
            out["err_curve"] = np.max(np.abs(curve["kappa"] - cc["kappa"]), axis=1)
    # the leftover against κ², the norms, the symmetry, the decomposition's identity, Parseval at the screen
    lim = LEFTOVER_SHARE * scale * scale
    if end is not None:
        out["end"] = {"t_end": float(end["t_end"]), "t_start": float(end["t_start"]),
                      "runs": [{"name": i["name"], "t_tol": float(i["t_tol"]), "reached": bool(i["reached"]),
                                "leftover": float(i["leftover"]), "steps": i.get("steps")} for i in end["runs"]],
                      "check": RF.check_leftover(end, lim), "limit": lim}
    allruns = list(runs.values()) + (list(comp_runs.values()) if comp_runs else [])
    out["norm_dev"] = max(abs(r.norm() + r.absorbed() - 1.0) for r in allruns)
    out["symmetry"] = symmetry(near, far)
    dec = far["decomposition"]
    tot = dec["total"]
    eps = far["epsilon"]
    out["decomp_dev"] = float(np.max(np.abs(tot - eps)) / max(float(np.max(np.abs(far["intensities"]["ABC"]))),
                                                                1e-300))
    if "at_L" in dist:
        pk = float(np.max(np.abs(near["P"]["ABC"])))
        PL = np.interp(near["x"], dist["at_L"]["x"], dist["at_L"]["P_ABC"])
        kL = np.interp(near["x"], dist["at_L"]["x"], dist["at_L"]["kappa"])
        m = np.abs(near["x"]) <= core + 1e-9
        out["parseval"] = {"P_dev": float(np.max(np.abs(PL - near["P"]["ABC"])) / pk),
                           "k_dev": float(np.max(np.abs(kL[m] - kn[m])))}
    return out
