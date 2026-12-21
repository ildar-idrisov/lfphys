# r03_sorkin_plate_2d — Higher-order interference in real slits: Sorkin's κ for matter waves — a bench for the systematic floor

**English** | [Русский](README.ru.md)

Research world (audience: researchers, full player). The question (RB1 design
`lfphys/sources/explore_RB1_2026-12-14_design.md` §3, the owner's go of 2026-12-14 and the owner's acceptance of the design's
defaults on 2026-12-15): how large is the κ that a real plate's boundary conditions give matter waves under the Born
rule — the floor a Sorkin test must beat — and how do the way a slit is closed, the wall, a/λ and the distance move it?

A test of the Born rule with three slits compares the eight patterns of every combination of open slits (A, B, C, AB,
BC, AC, ABC and the closed plate): Sorkin's ε = P_ABC − P_AB − P_BC − P_AC + P_A + P_B + P_C − P_0 vanishes when what
passes each slit does not depend on the others. A real plate's slits do depend on each other: with the Born rule and
the exact linear wave equation ε ≠ 0, carried by the connected ("looped") amplitudes, what opening one slit changes in
what passes the others. This world computes that floor for plates of scaled size (a ≈ λ) with every numerical choice
shared by the eight runs and all eight ended at one time, and shows which connected amplitude carries it.

**Status: hypothesis.** Every number below comes from this world's own runs (Docker, CPU, this repository's engine);
no one else has reproduced them (`AGENTS.md` rule 11). The world claims no novelty: the exact-wave-equation κ of a
thick plate has been computed for light (De Raedt, Michielsen & Hess 2012), and a hard-wall matter-wave κ is the same
scalar problem; what it adds is a bench for the systematic floor — closure, wall, a/λ, distance — at scaled size. It
computes **no real species' κ**: a real plate is out of reach (one κ of Bach et al.'s electron plate needs ≥ 4
CPU-years), and κ is not a power law in a/λ over the computed range (design §3.3 A), so nothing extrapolates.

## Screens

| screen | what it shows | how it is computed |
|---|---|---|
| Watch | `eight`: «Eight runs for one number» — the eight closures side by side (plugs of the wall's material, S1), ε(x) building up on the screen, κ(x) with the companion runs' error at the end; More recordings: `looped`: «Where κ comes from» — the triple wave and the looped waves c_AB, c_AC, c_ABC (exact by linearity) for plugs, then for masks 1 λ before the plate, and the connected amplitudes at θ = 0 | the eight closures in time on r12's bench (its `Simulation`: the closure ABC is r12's main run with its companion and a Bohm ensemble), the seven others and the companion family stepped beside it, all ended at one time |
| Explore «Closing a slit» | 12 points: the wall (reflecting 2.5 E₀, reflecting 5 E₀, black 2 E₀) × the closure (a plug of the wall's own material, a plug of the other material, a mask 1 λ before the plate, a mask 1 λ behind it) | a family of the eight closures per point (S1's plate: Bach et al.'s ratios d = 4.4a, w = 1.6a at a = λ), with the companion family at the own plug and the masks (the masks' closures ring between mask and plate, and their time step's error is the largest) |
| Explore «Slit width» | 7 points: a ∈ {0.5, 0.75, 1, 1.25, 1.5, 1.75, 2} λ at Bach et al.'s ratios, a short packet (σz = 0.6 λ: 13 energies 0.7–1.3 E₀ from the same runs, a/λ_E = a√(E/E₀)), with the thin-slit estimate beside it | as above |
| Explore «Wall» | 12 points: V₀ ∈ {1.5, 2.5, 3.5, 5} E₀ × w ∈ {0.8, 1.6, 3.2} λ, plugs | as above |
| Explore «Window in a light sheet» | 21 points: slits A, C of 1 λ at ∓2 λ in a Gaussian light sheet (1/e² radius 0.5 λ, 6 E₀), B a window of width {0.5, 1, 2} λ lowered to V_B ∈ {0, 0.6, 1, 1.5, 2, 3, 4.5} E₀ (0: a hole) | as above, λ/10 |

The four Explore screens are axis screens over the energy (`visualizations/RULES.md` §10): the time bar is a slider over
the energies of the far field (0.85–1.15 E₀ for the long packet, 0.7–1.3 E₀ for the short one); the controls choose the
computed points only. Every point shows: κ on the screen κ(x) = ε(x)/I_max (I_max the triple pattern's central maximum,
below) with the companion runs' error as a band; κ in the far field κ(θ) at the energy shown, the far field's
resolution shaded; κ_far(0, E) and the largest |κ_far| against the energy; the connected amplitudes |c_T| / |A_ABC| at
θ = 0 with the closures' quality (the leak |c₀|/|c_A|, the scattering |c_AC|/|c_A|, |c_AB|/|c_A|, |c_ABC|/|c_A|) and
ε(0) with its four groups (the triple term |c_ABC|², the triple term with the rest, the looped pairs, pairs with pairs);
κ against the screen's distance L (from the far-field line's spectrum, no extra runs; the energy-integrated far field as
its limit); the stationary looped waves c_AB and c_ABC at E₀ (on a wide screen; a phone shows the looped waves in time in Watch
«Where κ comes from»); the leftover check
of the common end (in the drawer). A far-field value below the point's threshold is not a value anywhere: shaded on the
plots, «not resolved» or «below the far field's resolution» in the readouts and the amplitudes' panel, «< threshold»
in the tables below. There is no Lab work (a research world).

## The model

**The equation.** iħ ∂ψ/∂t = [−ħ²∇²/2m + V(x, z) − iW(x, z)] ψ on the plane (x, z) (the slits long along y: the exact
reduction of that 3-D set-up), solved by the engine's split operator (`core.quantum.schrodinger_nd`, fp64, CPU) on a grid
of λ/8 (the window: λ/10), E₀ dt = 0.1. Units: lengths in the de Broglie wavelength λ of the packet's mean momentum,
ħ = m = 1, k₀ = 2π, E₀ = 2π², times in mλ²/ħ. A scaled plate has no particle of its own: any species with the stated
ratios of a, d, w to its λ.

**The plate** (`engine/apparatus.py`, R03-E4 of the design). Apertures A, B, C of width a (B: a_B) at x = −d, 0, +d
in a wall across the beam: a slab of thickness w whose faces and apertures' edges are error-function steps of 10–90 %
width 0.5 λ (the window's sheet: 0.4 λ), or a Gaussian light sheet V₀ exp(−2z²/w²). Walls: **reflecting** (V₀, W = 0),
**black** (V = 0, W: a Kirchhoff screen) or the light sheet. An open aperture's hole is cut; for the window the middle
aperture is the wall lowered to V_B over its width. A closed aperture: a **plug of the wall's own material** (the hole
not cut: the plate built without that slit, bit for bit — tested), a **plug of the other material** (an absorbing plug,
W = 2 E₀, in a reflecting wall; a reflecting one, V = 2.5 E₀, in a black wall), a plug of a stated V and W, or a **mask**:
a strip of the wall's material 1 λ thick, 0.5 λ wider than the slit on each side, 1 λ before the entrance face or behind
the exit face. The eight configurations' potentials differ only inside the closed apertures and their masks (tested to
10⁻¹² E₀ six edge widths away, for every closure mode and wall).

**The window and the packet.** The window's faces normal to the beam are absorbing layers 4 E₀ (s/8λ)⁴ over 8 λ, its
sides 2 E₀ (s/6λ)² over 6 λ beyond the free half-width (18 λ for S1): RB1 F3 found that the engine's quadratic faces
reflect an amplitude 1.8×10⁻⁴ at E₀, which the closure-dependent plate scatters back into the far field at one energy —
D-R03's far-field floor of up to 7×10⁻⁵ of κ; the power-4 faces reflect 2.3×10⁻⁷. The packet is a Gaussian (|ψ|²'s widths
σx, σz) whose waist is where D-R03's prototype put it, z_w = −(4.5σz + w/2 + 1) λ (S1: −10.8 λ): the waist's distance is
part of the set-up (moving it 5 λ changes κ_far by ~2×10⁻⁶, F3). The packet is prepared clear of the plate by taking
it back from the waist by its exact free evolution (`Grid.free_gaussian`; S1: 6.12 λ) until, by its widths at the
waist, its amplitude on the plate (in every configuration, masks included) and at the low face is below 10⁻⁶ of its
peak. It spreads while taken back: at t = 0 the check (< 10⁻⁵, every configuration) measures 1.1–2.0×10⁻⁶ for the
short packet of «Slit width» (σz = 0.6 λ, 9 % wider at t = 0 than at its waist) and below 10⁻⁶ elsewhere; F3 found
the start's distance moving κ_far by ≤ 4×10⁻⁸ (5 against 7 λ back).

**The eight runs and one end.** The eight closures run on one grid with one time step from one packet; the same eight
run again on the companion grid (1.2 times coarser, 2 dt). All sixteen end at one time (`core.quantum.run_family`,
C4): pass 1 runs every closure until less than 10⁻⁹ of the probability is left in the window, the end is 1.1 × the
slowest one's time, pass 2 resumes each from its checkpoint (bit for bit). Every run's leftover is checked against κ²:
below 10⁻² κ² (κ the largest |κ| near or far), its amplitude a tenth of κ.

**What is measured.**
* *The screen* (the near field, energy-integrated): the time-integrated current through the plane z = L (a centred
  difference of order 16, the trapezoid rule in t) for each closure; ε(x) and κ(x) = ε(x)/I_max, Sawant et al.'s
  normalisation (2014, Eq. 3 of arXiv:1308.2022v2: «δ = I_max, where I_max is the intensity at the central maximum of
  the triple slit interference pattern»; later «δ = |K_ABC(0)|², where |K_ABC(0)|² is the value of |K_ABC|² at the
  central maximum»): the peak of the central fringe, which their symmetric thin-slit pattern has at the detector
  position 0 — not the pattern's largest value. Here (`core.quantum.sorkin.central_maximum`) I_max is P_ABC(0) where
  x = 0 is a maximum of the triple pattern, else the peak nearest it (the pair of peaks that flank a dark centre: the
  column «I_max at x» of the tables). [error in earlier] The first build divided by P_ABC(0) everywhere and called it
  Sawant et al.'s normalisation: on this screen at L = 8 λ (a Fresnel screen, d²/λL ≈ 2.4) x = 0 is dark at 5 of the
  52 points — the four 3.2 λ walls of «Wall», whose central maxima sit at x = ±0.75–0.875 λ, and the window
  V_B = 0.6 E₀, 2 λ, at ±1.4 λ, where P_ABC(0) was 3.3 % of the peak: a ×30 false peak (review R-W3, W3-2). The central
  maximum is not the screen's largest value either: at 29 points it is 0.32–0.96 of it, and κ over the largest value
  would be smaller by that factor.
* *The far field per energy*: each run records the time Fourier transform of its wave on a line 1.5 λ behind the plate's
  exit face (behind a back mask; 3.8 w + 0.5 λ behind a light sheet's middle, where its Gaussian is below 3×10⁻¹³ of its
  height) across the free width, F_E(x) = ∫ψ(x, z_f, t) e^{iEt} dt, at 0.01 E₀ steps over the
  packet's band (`core.quantum.line_spectrum`; the line is checked to lie in free space); the far-field amplitude
  A_E(θ) ∝ k cosθ F̂_E(k sinθ) with a 4 λ raised-cosine taper; κ_far(θ, E) = ε(θ, E)/I_max(E), the central maximum
  found from θ = 0, which is a maximum of the triple pattern at every energy of every built point (P_ABC(θ = 0) is
  0.36–1 of the largest value over |θ| ≤ 30°).
* *The connected amplitudes* c_T (the Möbius inversion over the closures, A_S = Σ_{T⊆S} c_T) at θ = 0 and the exact
  decomposition ε = Σ_{T∪U=ABC} c_T* c_U (every term holds a c_T of two or three apertures: ε = 0 for closures that only
  add their own wave, leaks included); the closures' quality: the leak |c₀|/|c_A|, the scattering |c_jk|/|c_j|,
  |c_ABC|/|c_j|.
* *The looped waves* c_AB = ψ_AB − ψ_A − ψ_B + ψ₀ (and c_AC, c_ABC): in time from the eight waves (Watch), and at E₀ as
  stationary waves recorded over the region of the plate and the screen (Explore).
* *The distance*: κ at screen distances from 1 λ behind the line to 64 λ (each over its own pattern's central
  maximum), by Parseval from the line's spectrum
  (Σ_E w_E j_E(x, L)/2πħ, the stationary fluxes propagated exactly by the angular spectrum, zero-padded 64× — F3: pad 4
  errs up to 4.4×10⁻⁵ at L = 8); at the screen's own L it is compared with the time-domain record; the energy-integrated
  far field Σ_E w_E |A_E(θ)|² is its L → ∞ limit.

**The far field's resolution** is shown: a far-field value below its point's threshold is not a value (above). Two
thresholds per screen — at θ = 0 (κ_far(0, E), ε(0) and its four groups, the connected amplitudes, the
energy-integrated κ_far(0)) and over |θ| ≤ 30° (the largest |κ_far|) — each ten times the measured resolution there.
For S1 at E₀dt = 0.1 the resolution is 1.3×10⁻⁶ at θ = 0 and 5.7×10⁻⁶ over |θ| ≤ 30° (`r03_pe3_resolution.txt`: the
time step's second-order error the largest part, then the line's truncation, the grid, the faces, the run's length),
so S1's thresholds are 1.3×10⁻⁵ and 5.7×10⁻⁵. [error in earlier] RB1 F3's «≤ 5×10⁻⁷» and its threshold 5×10⁻⁶ left
the time step out (review R-E3, E3-2). Each screen's own is measured at the points that bound it
(`lfphys/sources/explore_RB1_2026-12-14/r03_w_floor2.py`, kept output `r03_w_floor2.txt`): in every screen its points of
the largest far-field κ and of the longest ringing, in «Closing a slit» every closure on every wall, each run again with
the window's faces moved by λ/8, with half the time step and, where its far-field κ is large, on the next finer grid
(λ/8 → λ/10; the window's λ/10 → λ/12); the line's truncation from the same runs with a 6 λ taper instead of 4 λ.
Threshold = 10 × (4/3 × the time step's change + the faces' + the grid's + the taper's, the last two at least S1's grid
and line terms, + S1's run length, x layers and packet start), at least S1's, rounded up to two digits; at θ = 0 the
larger of κ_far(0)'s and the groups' (the groups move like κ_far(0), 0.9–1.3 times, but 1.7–2.1 times at the reflecting
walls' masks, where they set it); a screen's (in «Closing a slit» a closure's) the largest over its points. The connected
amplitudes are shown above the θ = 0 threshold too: at every measured point every amplitude so shown is at least 2.3
times ten times its own measured change (the largest change of them all is the big single-slit amplitudes' common one,
which cancels in κ and in the quality ratios). θ = 0 is the triple pattern's central maximum in every run (the
normaliser above).

| screen, point | t_end | max\|κ_far\| | dt halved: θ = 0 / \|θ\| ≤ 30° | faces λ/8 | finer grid | taper 6 λ | groups: dt | thresholds θ = 0 / \|θ\| ≤ 30° |
|---|---|---|---|---|---|---|---|---|
| Closing, own plug, reflecting 2.5 E₀ | 14.5 | 1.2×10⁻³ | 4.0×10⁻⁷ / 2.8×10⁻⁶ | 1.2×10⁻⁷ / 1.4×10⁻⁷ | — | 2.2×10⁻⁷ / 3.8×10⁻⁷ | 3.3×10⁻⁷ | 1.3×10⁻⁵ / 5.7×10⁻⁵ |
| Closing, own plug, reflecting 5 E₀ | 13.6 | 1.5×10⁻³ | 6.9×10⁻⁷ / 6.9×10⁻⁷ | 8.5×10⁻⁸ / 1.0×10⁻⁷ | — | 2.4×10⁻⁷ / 4.6×10⁻⁷ | 6.2×10⁻⁷ | 1.7×10⁻⁵ / 5.7×10⁻⁵ |
| Closing, own plug, black | 12.7 | 9.7×10⁻⁴ | 3.9×10⁻⁷ / 3.9×10⁻⁷ | 8.9×10⁻⁹ / 9.1×10⁻⁹ | — | 5.0×10⁻⁷ / 1.5×10⁻⁶ | 3.7×10⁻⁷ | 1.3×10⁻⁵ / 5.7×10⁻⁵ |
| Closing, other plug, reflecting 2.5 E₀ | 14.5 | 1.1×10⁻³ | 4.5×10⁻⁷ / 2.5×10⁻⁶ | 1.2×10⁻⁸ / 6.2×10⁻⁸ | — | 1.7×10⁻⁷ / 3.3×10⁻⁷ | 3.5×10⁻⁷ | 1.3×10⁻⁵ / 5.7×10⁻⁵ |
| Closing, other plug, reflecting 5 E₀ | 13.6 | 9.8×10⁻⁴ | 2.8×10⁻⁷ / 4.2×10⁻⁷ | 2.1×10⁻⁸ / 3.9×10⁻⁸ | — | 1.2×10⁻⁷ / 2.2×10⁻⁷ | 2.8×10⁻⁷ | 1.3×10⁻⁵ / 5.7×10⁻⁵ |
| Closing, other plug, black | 13.3 | 4.8×10⁻³ | 3.1×10⁻⁶ / 3.1×10⁻⁶ | 8.0×10⁻⁸ / 8.0×10⁻⁸ | 3.2×10⁻⁷ / 1.1×10⁻⁶ | 1.1×10⁻⁶ / 2.9×10⁻⁶ | 3.0×10⁻⁶ | 5.7×10⁻⁵ / 8.4×10⁻⁵ |
| Closing, mask before, reflecting 2.5 E₀ | 37.8 | 9.8×10⁻² | 4.0×10⁻⁴ / 4.0×10⁻⁴ | 1.4×10⁻⁷ / 3.7×10⁻⁷ | 2.7×10⁻⁶ / 6.0×10⁻⁶ | 2.7×10⁻⁶ / 9.1×10⁻⁶ | 3.1×10⁻⁴ | 5.5×10⁻³ / 5.6×10⁻³ |
| Closing, mask before, reflecting 5 E₀ | 26.7 | 0.16 | 2.5×10⁻⁴ / 2.5×10⁻⁴ | 1.4×10⁻⁷ / 3.9×10⁻⁷ | 5.3×10⁻⁶ / 6.6×10⁻⁶ | 9.2×10⁻⁷ / 1.2×10⁻⁵ | 4.4×10⁻⁴ | 5.9×10⁻³ / 3.5×10⁻³ |
| Closing, mask before, black | 13.4 | 7.6×10⁻³ | 2.3×10⁻⁶ / 2.3×10⁻⁶ | 2.6×10⁻⁹ / 1.4×10⁻⁸ | 3.9×10⁻⁷ / 6.8×10⁻⁷ | 9.8×10⁻⁷ / 1.9×10⁻⁶ | 2.8×10⁻⁶ | 5.2×10⁻⁵ / 5.9×10⁻⁵ |
| Closing, mask behind, reflecting 2.5 E₀ | 41.3 | 0.22 | 4.3×10⁻⁴ / 1.0×10⁻³ | 2.6×10⁻⁷ / 5.5×10⁻⁷ | 4.7×10⁻⁵ / 2.2×10⁻⁴ | 1.5×10⁻⁴ / 8.2×10⁻⁴ | 3.4×10⁻⁴ | 7.8×10⁻³ / 2.5×10⁻² |
| Closing, mask behind, reflecting 5 E₀ | 24.1 | 0.15 | 2.3×10⁻⁴ / 3.8×10⁻⁴ | 2.4×10⁻⁷ / 4.5×10⁻⁷ | 8.7×10⁻⁵ / 2.5×10⁻⁴ | 3.6×10⁻⁴ / 1.1×10⁻³ | 3.9×10⁻⁴ | 9.6×10⁻³ / 1.9×10⁻² |
| Closing, mask behind, black | 12.8 | 7.3×10⁻³ | 2.1×10⁻⁶ / 2.2×10⁻⁶ | 2.3×10⁻⁸ / 2.3×10⁻⁸ | 1.8×10⁻⁵ / 5.1×10⁻⁵ | 5.9×10⁻⁵ / 1.6×10⁻⁴ | 2.7×10⁻⁶ | 8.1×10⁻⁴ / 2.2×10⁻³ |
| Slit width, a = 0.5 λ | 15.4 | 6.8×10⁻³ | 2.4×10⁻⁶ / 2.4×10⁻⁶ | 2.4×10⁻⁷ / 2.4×10⁻⁷ | 5.2×10⁻⁷ / 8.1×10⁻⁷ | 5.4×10⁻⁶ / 5.7×10⁻⁶ | 2.2×10⁻⁶ | 9.5×10⁻⁵ / 1.1×10⁻⁴ |
| Slit width, a = 1.5 λ | 24.9 | 3.6×10⁻³ | 1.8×10⁻⁵ / 1.8×10⁻⁵ | 3.7×10⁻⁷ / 3.7×10⁻⁷ | — | 5.3×10⁻⁷ / 4.0×10⁻⁶ | 1.7×10⁻⁵ | 2.5×10⁻⁴ / 2.9×10⁻⁴ |
| Slit width, a = 2 λ | 44.1 | 2.5×10⁻³ | 6.6×10⁻⁶ / 6.6×10⁻⁶ | 2.8×10⁻⁷ / 3.1×10⁻⁷ | — | 1.6×10⁻⁶ / 5.5×10⁻⁶ | 4.5×10⁻⁶ | 1.2×10⁻⁴ / 1.6×10⁻⁴ |
| Wall, V₀ = 1.5 E₀, w = 3.2 λ | 35.2 | 1.0×10⁻³ | 4.0×10⁻⁷ / 4.2×10⁻⁶ | 1.1×10⁻⁷ / 1.5×10⁻⁷ | — | 1.9×10⁻⁷ / 3.7×10⁻⁷ | 2.7×10⁻⁷ | 1.3×10⁻⁵ / 7.5×10⁻⁵ |
| Wall, V₀ = 2.5 E₀, w = 3.2 λ | 35.6 | 1.2×10⁻³ | 4.5×10⁻⁷ / 6.5×10⁻⁶ | 8.4×10⁻⁸ / 1.6×10⁻⁷ | — | 2.3×10⁻⁷ / 4.9×10⁻⁷ | 3.7×10⁻⁷ | 1.3×10⁻⁵ / 1.1×10⁻⁴ |
| Wall, V₀ = 3.5 E₀, w = 3.2 λ | 26.2 | 1.3×10⁻³ | 5.2×10⁻⁷ / 9.0×10⁻⁷ | 8.9×10⁻⁸ / 1.3×10⁻⁷ | — | 2.4×10⁻⁷ / 5.1×10⁻⁷ | 4.9×10⁻⁷ | 1.4×10⁻⁵ / 5.7×10⁻⁵ |
| Wall, V₀ = 5 E₀, w = 3.2 λ | 14.7 | 1.5×10⁻³ | 1.0×10⁻⁶ / 1.0×10⁻⁶ | 7.9×10⁻⁸ / 1.2×10⁻⁷ | — | 2.5×10⁻⁷ / 5.0×10⁻⁷ | 6.4×10⁻⁷ | 2.1×10⁻⁵ / 5.7×10⁻⁵ |
| Window, V_B = 0.6 E₀, width 1 λ | 12.7 | 9.0×10⁻³ | 8.3×10⁻⁶ / 8.3×10⁻⁶ | 3.1×10⁻⁷ / 3.1×10⁻⁷ | 1.5×10⁻⁶ / 3.0×10⁻⁶ | 9.2×10⁻⁶ / 2.2×10⁻⁵ | 7.7×10⁻⁶ | 2.3×10⁻⁴ / 3.7×10⁻⁴ |
| Window, V_B = 1 E₀, width 1 λ | 12.6 | 7.8×10⁻³ | 3.9×10⁻⁶ / 9.0×10⁻⁶ | 3.0×10⁻⁷ / 4.1×10⁻⁷ | — | 5.2×10⁻⁶ / 1.4×10⁻⁵ | 3.5×10⁻⁶ | 1.1×10⁻⁴ / 2.7×10⁻⁴ |
| Window, V_B = 1 E₀, width 2 λ | 12.7 | 6.3×10⁻³ | 4.9×10⁻⁶ / 5.1×10⁻⁶ | 5.3×10⁻⁷ / 5.3×10⁻⁷ | 1.4×10⁻⁶ / 1.9×10⁻⁶ | 8.9×10⁻⁶ / 2.0×10⁻⁵ | 3.9×10⁻⁶ | 1.8×10⁻⁴ / 3.0×10⁻⁴ |

The screens use: «Closing a slit» per closure, the largest over the three walls — own plug 1.7×10⁻⁵ / 5.7×10⁻⁵, other
plug 5.7×10⁻⁵ / 8.4×10⁻⁵ (the black wall's reflecting plug), mask before 5.9×10⁻³ / 5.6×10⁻³, mask behind 9.6×10⁻³ /
2.5×10⁻²; «Slit width» 2.5×10⁻⁴ / 2.9×10⁻⁴ (a = 1.5 λ); «Wall» 2.1×10⁻⁵ / 1.1×10⁻⁴ (5 E₀ at θ = 0, the ringing 2.5 E₀,
3.2 λ wall over |θ| ≤ 30°); «Window in a light sheet» 2.3×10⁻⁴ / 3.7×10⁻⁴ (V_B = 0.6 E₀, 1 λ). [error in earlier] The
first build measured one point per screen (`r03_w_floor.py`, kept output `r03_w_floor.txt`), added S1's numbers for what
it did not vary and gave the other plug S1's thresholds × 2 by assumption (review R-W3, W3-6): its «Window» (7.7×10⁻⁵ /
9.1×10⁻⁵), «Slit width» (9.7×10⁻⁵ / 1.1×10⁻⁴), «Wall» over |θ| ≤ 30° (5.7×10⁻⁵) and masks behind (5.8×10⁻³ /
1.5×10⁻²) were too low — the largest-κ and the ringing points, the masks' grid and the line's truncation set them.

[weakens] **The masks' closures ring** between the mask and the plate (in «Closing a slit» their families end at
t = 24–41 against 12.7–14.5 for plugs), and every numerical term grows with the ringing: halving E₀dt moves a reflecting
mask's far field by up to 1.0×10⁻³ (κ_far up to 0.22 there) and its κ_near(0) by 0.7–1.2×10⁻⁴ (κ_near(0) of a mask
before the plate on the 2.5 E₀ wall: −7.7×10⁻⁴); behind the plate the finer grid moves it by up to 2.5×10⁻⁴ and the
line's taper by up to 1.1×10⁻³ (the line lies behind the back mask). The masks therefore carry the companion runs like
the own plug, and their far field is shown only above 5.6×10⁻³–2.5×10⁻². The faces' share stays ≤ 5.5×10⁻⁷ everywhere:
F3's cure holds. [error in earlier] An earlier run of `r03_w_floor.py` (before the line's placement behind a light sheet
was fixed) found the window's faces moving κ_far by 1.0×10⁻⁵: its line lay in the sheet's Gaussian tail, which
`check_free` now refuses (R-E3, E3-4); with the line 3.8 w + 0.5 λ behind the sheet's middle the faces move it by
5.3×10⁻⁷.

## Reproduced before any claim

D-R03's S1 numbers and F3's far field, on this world's own bench (`r03_w_repro.py`, `r03_w_repro.txt`; S1 at λ/8):

| set-up | κ_near(0) | κ_far(0, E₀) | source |
|---|---|---|---|
| D-R03's prototype (its grid, its quadratic faces, the packet at its waist, tol 10⁻⁷) | −3.18646306×10⁻⁴ (difference 5×10⁻¹⁶) | −2.9975989×10⁻⁵ (5×10⁻¹⁵) | `r03_floor_runs.txt` h8 (`r03_conv_S1.txt`: −3.1865×10⁻⁴, −2.9976×10⁻⁵) |
| F3's smooth faces, the packet at its waist (G0) | −3.18480266×10⁻⁴ (1.5×10⁻¹⁵) | −1.4513824×10⁻⁵ (5×10⁻¹⁵) | `r03_floor_runs.txt` G0 |
| F3's smooth faces, the packet 5 λ back (B5) | −3.18396449×10⁻⁴ (8×10⁻¹⁶) | −1.4518412×10⁻⁵ (10⁻¹⁴) | `r03_floor_runs.txt` B5 |
| this world (tol 10⁻⁹, its window and start rules, 73 energies, the companions) | −3.1839641×10⁻⁴ | −1.45079×10⁻⁵ | `r03_w_repro.txt` world; the build's «Closing a slit» point (reflecting 2.5 E₀, own plug) |

The world's plate against the prototype's potentials: 3.6×10⁻¹⁶ E₀ at most. [useful] The design's −3.1866×10⁻⁴ becomes
−3.1840×10⁻⁴ with smooth faces and the packet clear of the plate (F3: within the design's near-field budget).
`r03_w_repro.txt` also prints max|κ_far| at E₀ for the three source runs, 8–9 % above their sources' (1.64–1.76×10⁻⁵):
the world takes the far field's maximum on a 0.5° grid of angles, F3 on 1° (`r03_floor_bench.py`), so the sampled
maxima differ; the table leaves that column out (review R-W3, W3-10). S1's x = 0 and θ = 0 are its patterns' central
maxima: the normaliser's change of W3-2 leaves these numbers as they were.

## Results (the full build of 2026-12-21; each a hypothesis until reproduced)

Every number below is read from the built atlases and recordings (the world's own messages). The five tables are
`tests/r03_tables.py`'s output for that build, and the test `test_built_readme_tables_are_the_builds` (with
`LFVIZ_R03_ATLAS`) finds every row of them in this README and the Russian one. A far-field value below its point's
threshold reads «< x», x the threshold (for a ratio |c_T|/|c_A| the threshold over |c_A| / |A_ABC|, rounded up), or «—»
where no bound applies; κ_near is over the triple pattern's central maximum, at x = 0 unless «I_max at x» says
otherwise.

**«Closing a slit»** (S1's plate; the screen at L = 8 λ; κ_near(0) with the companion's error where computed; the far
field over 0.85–1.15 E₀; the closure's quality at θ = 0, E₀; t_end the family's common end, mλ²/ħ):

| wall | closure | κ_near(0) | max\|κ_near\| | max\|κ_far\| (all E) | max\|κ_far\| (E₀) | κ_far(0, E₀) | leak | \|c_AC\|/\|c_A\| | \|c_AB\|/\|c_A\| | \|c_ABC\|/\|c_A\| | t_end |
|---|---|---|---|---|---|---|---|---|---|---|---|
| reflecting 2.5 E₀ | own plug | −3.184×10⁻⁴ ± 1.2×10⁻⁷ | 4.65×10⁻⁴ | 0.00117 | 1.99×10⁻⁴ | < 1.7×10⁻⁵ | 2.5×10⁻⁴ | 7.5×10⁻⁴ | 0.0024 | < 5.5×10⁻⁵ | 14.49 |
| reflecting 2.5 E₀ | other plug | −2.764×10⁻⁴ | 4.35×10⁻⁴ | 9.73×10⁻⁴ | 3.90×10⁻⁴ | −3.90×10⁻⁴ | 7.8×10⁻⁴ | 7.6×10⁻⁴ | 0.0023 | < 1.9×10⁻⁴ | 14.49 |
| reflecting 2.5 E₀ | mask before | −7.717×10⁻⁴ ± 4.1×10⁻⁴ | 0.0214 | 0.0977 | 0.0357 | −0.0336 | 0.57 | 0.25 | 0.3 | 0.31 | 37.89 |
| reflecting 2.5 E₀ | mask behind | −0.01057 ± 2.9×10⁻⁴ | 0.0871 | 0.149 | 0.149 | −0.038 | 0.56 | 0.25 | 0.28 | 0.31 | 41.46 |
| reflecting 5 E₀ | own plug | −5.142×10⁻⁴ ± 1.6×10⁻⁶ | 7.76×10⁻⁴ | 0.00147 | 8.09×10⁻⁴ | −3.75×10⁻⁴ | < 5.5×10⁻⁵ | 0.001 | 0.0032 | < 5.5×10⁻⁵ | 13.6 |
| reflecting 5 E₀ | other plug | −2.471×10⁻⁴ | 4.81×10⁻⁴ | 8.24×10⁻⁴ | 6.37×10⁻⁴ | −5.42×10⁻⁴ | 4.1×10⁻⁴ | 6.7×10⁻⁴ | 0.0021 | < 1.9×10⁻⁴ | 13.6 |
| reflecting 5 E₀ | mask before | −0.0144 ± 4.8×10⁻⁴ | 0.0458 | 0.159 | 0.159 | −0.159 | 0.41 | 0.094 | 0.19 | 0.37 | 26.97 |
| reflecting 5 E₀ | mask behind | −0.04914 ± 4.3×10⁻⁴ | 0.137 | 0.152 | 0.152 | −0.152 | 0.38 | 0.097 | 0.18 | 0.36 | 24.07 |
| black 2 E₀ | own plug | −1.306×10⁻⁴ ± 2.7×10⁻⁷ | 3.52×10⁻⁴ | 7.03×10⁻⁴ | 4.92×10⁻⁴ | −3.74×10⁻⁴ | 0.019 | 3.5×10⁻⁴ | 0.0012 | < 5.5×10⁻⁵ | 12.71 |
| black 2 E₀ | other plug | 0.001385 | 0.00163 | 0.00468 | 0.00164 | −7.59×10⁻⁴ | 0.014 | 0.0019 | 0.0069 | 2.1×10⁻⁴ | 13.26 |
| black 2 E₀ | mask before | 0.005319 ± 4.6×10⁻⁶ | 0.0055 | 0.00763 | < 0.0056 | < 0.0059 | 0.35 | < 0.018 | < 0.018 | < 0.018 | 13.6 |
| black 2 E₀ | mask behind | 0.005258 ± 7.3×10⁻⁶ | 0.0062 | < 0.025 | < 0.025 | < 0.0096 | 0.35 | < 0.028 | < 0.028 | < 0.028 | 12.93 |

* [useful, hypothesis] **A mask a wavelength from the plate is not a closure.** On the reflecting walls the masks give
  max|κ_near| = 0.021–0.137 and max|κ_far| = 0.098–0.159 against 4.65–7.76×10⁻⁴ and 1.17–1.47×10⁻³ for those walls'
  own plugs — 46–187 times near and 84–128 times far, each wall's masks against its own plug; their looped amplitude
  |c_AB|/|c_A| at θ = 0, E₀ is 0.18–0.30 against 2.4–3.2×10⁻³, and the leak |c₀|/|c_A| 0.38–0.57: the wave passes round
  the mask. On the black wall the masks absorb: max|κ_near| 5.5–6.2×10⁻³, 16–18 times its plug's 3.5×10⁻⁴, the leak
  0.35. Real masks sit 10³–10⁶ λ from the plate (design §3.3): this result, at 1 λ, does not transfer to them.
* [useful, hypothesis] **The plug's material moves κ.** An absorbing plug in a reflecting wall: κ_near(0) −2.76×10⁻⁴
  against −3.18×10⁻⁴ (2.5 E₀) and −2.47×10⁻⁴ against −5.14×10⁻⁴ (5 E₀); a reflecting plug in the black wall turns
  κ_near(0) from −1.31×10⁻⁴ to +1.39×10⁻³ and max|κ_far| from 7.0×10⁻⁴ to 4.7×10⁻³.
* [neutral] The black wall (W = 2 E₀ over 1.6 λ) leaks |c₀|/|c_A| = 0.019 with its own plug; the reflecting walls
  2.5×10⁻⁴ (2.5 E₀) and below the threshold (5 E₀).
* [weakens] The masks' near field carries a large numerical error: the companion runs give ±4.1×10⁻⁴ on the mask
  before the 2.5 E₀ wall's κ_near(0) = −7.7×10⁻⁴ (the time step, see the resolution above; the check against 5 % of
  max|κ_near| passes). The black wall's masks' far field reads «< threshold» (κ_far(0) shown at 3 of the 7 energies before
  the plate, none behind it): the thresholds go with the closure, set by the reflecting walls' ringing masks, while the
  black wall's own measured thresholds are about 100 times lower before the plate (5.2×10⁻⁵ / 5.9×10⁻⁵) and 11 times
  behind it (8.1×10⁻⁴ / 2.2×10⁻³; `r03_w_floor2.txt`).
* [useful] S1's κ_far(0, E) swings from −1.17×10⁻³ (0.9 E₀) to +7.3×10⁻⁴ (1.15 E₀) at the screen's energies (the curve:
  −1.18×10⁻³ at 0.89 E₀, +7.6×10⁻⁴ at 1.13 E₀), with E₀ near a zero crossing (−1.45×10⁻⁵, below the plugs' threshold
  1.7×10⁻⁵ here; Watch «eight» shows it, S1's own threshold being 1.3×10⁻⁵): RB1 F3's finding, on the world's bench.

**κ against the screen's distance** (S1, from the line's spectrum by Parseval; at L = 8 λ the two routes agree to
2.9×10⁻⁸):

| L | 3.25 | 4 | 6 | 8 | 12 | 16 | 24 | 32 | 48 | 64 |
|---|---|---|---|---|---|---|---|---|---|---|
| κ(0) | 3.37×10⁻⁵ | −1.69×10⁻⁴ | 2.06×10⁻⁴ | −3.18×10⁻⁴ | 3.42×10⁻⁴ | 0.00147 | −3.98×10⁻⁴ | −4.54×10⁻⁴ | −3.13×10⁻⁴ | −2.50×10⁻⁴ |
| max\|κ\| | 2.73×10⁻⁴ | 3.63×10⁻⁴ | 2.91×10⁻⁴ | 4.65×10⁻⁴ | 3.42×10⁻⁴ | 0.00147 | 0.00104 | 4.95×10⁻⁴ | 3.13×10⁻⁴ | 2.50×10⁻⁴ |

[useful, hypothesis] The screen's κ at 8 λ is not the far field's: between the ten computed distances (3.25–64 λ) κ(0)
changes sign five times and its size by a factor 44, towards the energy-integrated far field's κ(0) = −9.7×10⁻⁵
(L → ∞). At L = 3.25 and 6 λ the pattern's centre is not its central maximum: the first build's κ(0) there, over
P_ABC(0), was 1.2 and 4.6 times these values.

**«Wall»** (plugs of the wall's material; V₀ in E₀ × w in λ):

| V₀ | w | κ_near(0) | I_max at x | max\|κ_near\| | max\|κ_far\| (all E) | max\|κ_far\| (E₀) | κ_far(0, E₀) | leak | \|c_AC\|/\|c_A\| | \|c_AB\|/\|c_A\| | \|c_ABC\|/\|c_A\| | t_end |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1.5 | 0.8 | 6.461×10⁻⁶ | 0 | 4.26×10⁻⁴ | 9.64×10⁻⁴ | 2.07×10⁻⁴ | 1.20×10⁻⁴ | 2.5 | 8.7×10⁻⁴ | 0.0028 | < 8.2×10⁻⁵ | 13.49 |
| 1.5 | 1.6 | −2.883×10⁻⁴ | 0 | 2.88×10⁻⁴ | 9.09×10⁻⁴ | 4.95×10⁻⁴ | 3.88×10⁻⁴ | 0.066 | 6.9×10⁻⁴ | 0.0021 | < 6.7×10⁻⁵ | 15.38 |
| 1.5 | 3.2 | −1.629×10⁻⁴ | ±0.75 | 2.80×10⁻⁴ | 9.07×10⁻⁴ | 3.79×10⁻⁴ | 3.13×10⁻⁴ | < 6.8×10⁻⁵ | 5.9×10⁻⁴ | 0.0019 | < 6.8×10⁻⁵ | 35.22 |
| 2.5 | 0.8 | −2.073×10⁻⁴ ± 9.3×10⁻⁷ | 0 | 4.37×10⁻⁴ | 0.00111 | 5.92×10⁻⁴ | −4.89×10⁻⁵ | 0.12 | 7.3×10⁻⁴ | 0.0023 | < 7.0×10⁻⁵ | 13.6 |
| 2.5 | 1.6 | −3.184×10⁻⁴ ± 1.2×10⁻⁷ | 0 | 4.65×10⁻⁴ | 0.00117 | 1.99×10⁻⁴ | < 2.1×10⁻⁵ | 2.5×10⁻⁴ | 7.5×10⁻⁴ | 0.0024 | < 6.8×10⁻⁵ | 14.49 |
| 2.5 | 3.2 | −1.689×10⁻⁴ ± 4.4×10⁻⁷ | ±0.75 | 3.84×10⁻⁴ | 0.00117 | 1.78×10⁻⁴ | < 2.1×10⁻⁵ | < 6.8×10⁻⁵ | 7.5×10⁻⁴ | 0.0024 | < 6.8×10⁻⁵ | 35.67 |
| 3.5 | 0.8 | −3.744×10⁻⁴ | 0 | 4.46×10⁻⁴ | 0.00131 | 5.85×10⁻⁴ | −1.95×10⁻⁴ | 0.012 | 8.8×10⁻⁴ | 0.0027 | < 6.8×10⁻⁵ | 13.49 |
| 3.5 | 1.6 | −3.641×10⁻⁴ | 0 | 6.34×10⁻⁴ | 0.00133 | 5.84×10⁻⁴ | −1.90×10⁻⁴ | < 6.8×10⁻⁵ | 8.8×10⁻⁴ | 0.0028 | < 6.8×10⁻⁵ | 13.37 |
| 3.5 | 3.2 | −1.206×10⁻⁴ | ±0.875 | 5.16×10⁻⁴ | 0.00134 | 5.70×10⁻⁴ | −1.83×10⁻⁴ | < 6.8×10⁻⁵ | 8.7×10⁻⁴ | 0.0028 | < 6.8×10⁻⁵ | 26.19 |
| 5 | 0.8 | −4.817×10⁻⁴ | 0 | 5.46×10⁻⁴ | 0.00147 | 7.69×10⁻⁴ | −3.72×10⁻⁴ | 7.5×10⁻⁴ | 0.001 | 0.0032 | < 6.8×10⁻⁵ | 13.37 |
| 5 | 1.6 | −5.142×10⁻⁴ | 0 | 7.76×10⁻⁴ | 0.00147 | 8.09×10⁻⁴ | −3.75×10⁻⁴ | < 6.8×10⁻⁵ | 0.001 | 0.0032 | < 6.8×10⁻⁵ | 13.6 |
| 5 | 3.2 | −1.151×10⁻⁴ | ±0.875 | 5.16×10⁻⁴ | 0.00147 | 8.05×10⁻⁴ | −3.67×10⁻⁴ | < 6.8×10⁻⁵ | 0.001 | 0.0032 | < 6.8×10⁻⁵ | 14.71 |

* [useful, hypothesis] max|κ_far| over the energies grows with the wall's height — 0.91–0.96, 1.11–1.17, 1.31–1.34,
  1.47×10⁻³ for 1.5, 2.5, 3.5, 5 E₀ — and hardly with its thickness (≤ 7 %); the hard-wall record continues the growth
  at E₀ (above). κ_near(0) does not follow a rule: from +6.5×10⁻⁶ to −5.1×10⁻⁴. Behind the 3.2 λ walls the screen's
  centre is dark: κ_near(0) = −1.2 … −1.7×10⁻⁴ over the peaks at x = ±0.75–0.875 λ (over P_ABC(0) it was 2.3–3.3 times
  that in the first build).
* [neutral] The thin low wall (1.5 E₀, 0.8 λ) lets more through the closed plate than slit A passes (|c₀|/|c_A| =
  2.5): it is hardly a wall. Thick low walls (3.2 λ, V₀ ≤ 2.5 E₀) ring: their families end at t = 35.

**«Slit width»** (Bach et al.'s ratios, σz = 0.6 λ: 13 energies 0.7–1.3 E₀, a/λ_E = a√(E/E₀) = 0.42–2.3):

| a | κ_near(0) | max\|κ_near\| | max\|κ_far\| over E (a/λ_E) | min | max\|κ_far\|/thin-slit (range over E) | t_end |
|---|---|---|---|---|---|---|
| 0.5 | 2.891×10⁻⁴ | 0.00152 | 0.00679 (0.447) | < 2.9×10⁻⁴ | 0.015–0.14 (12 of 13 E) | 15.38 |
| 0.75 | −1.316×10⁻⁴ | 4.62×10⁻⁴ | 0.00266 (0.65) | 3.32×10⁻⁴ | 0.017–0.097 (13 of 13 E) | 15.6 |
| 1 | −1.155×10⁻⁷ ± 1.0×10⁻⁷ | 8.77×10⁻⁵ | 0.00153 (0.866) | < 2.9×10⁻⁴ | 0.025–0.086 (12 of 13 E) | 17.16 |
| 1.25 | −7.578×10⁻⁵ | 1.80×10⁻⁴ | 0.00117 (1.05) | < 2.9×10⁻⁴ | 0.047–0.091 (12 of 13 E) | 19.28 |
| 1.5 | 2.701×10⁻⁴ | 2.70×10⁻⁴ | 0.00272 (1.61) | 4.54×10⁻⁴ | 0.055–0.39 (13 of 13 E) | 24.85 |
| 1.75 | 1.258×10⁻⁴ | 1.90×10⁻⁴ | 0.00288 (1.61) | < 2.9×10⁻⁴ | 0.059–0.41 (12 of 13 E) | 33.99 |
| 2 | 1.921×10⁻⁵ | 1.34×10⁻⁴ | 0.00174 (1.67) | < 2.9×10⁻⁴ | 0.062–0.26 (11 of 13 E) | 44.14 |

[neutral] Neither max|κ_near| nor max|κ_far| falls monotonically with a/λ over 0.42–2.3 (max|κ_far| 6.8×10⁻³ at
a = 0.5 λ, 1.2–2.9×10⁻³ for a = 0.75–2 λ): design §3.3 A's «κ is not a power law in a/λ» holds at this world's band.

**«Window in a light sheet»** (slits A, C of 1 λ at ∓2 λ in a Gaussian sheet of 6 E₀, B a window lowered to V_B):

| V_B | width | \|c_B\|/\|c_A\| (E₀) | max\|κ_far\| (all E) | max\|κ_far\| (E₀) | κ_near(0) | I_max at x | max\|κ_near\| | looped pairs ÷ ε (E₀) | leak | t_end |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 0.5 | 0.105 | 0.0058 | 0.00557 | 1.673×10⁻⁴ | 0 | 0.00478 | 0.975 | 0.0012 | 12.48 |
| 0 | 1 | 1.12 | 0.00543 | 0.0019 | 0.001904 | 0 | 0.00453 | 0.728 | 0.0012 | 12.48 |
| 0 | 2 | 1.69 | 0.00592 | 0.00369 | −0.006123 | 0 | 0.00612 | 1.37 | 0.0012 | 12.71 |
| 0.6 | 0.5 | 0.0326 | 0.00393 | 0.00356 | −6.552×10⁻⁴ | 0 | 0.00393 | 0.967 | 0.0012 | 12.48 |
| 0.6 | 1 | 0.882 | 0.00885 | 0.00614 | 0.009992 | 0 | 0.00999 | 0.966 | 0.0012 | 12.71 |
| 0.6 | 2 | 1.51 | 0.00228 | 0.00188 | −0.001595 | ±1.4 | 0.0016 | 1.32 | 0.0012 | 12.71 |
| 1 | 0.5 | 0.0167 | 0.00316 | 0.00272 | −9.003×10⁻⁴ ± 1.2×10⁻⁵ | 0 | 0.00334 | 0.96 | 0.0012 | 12.71 |
| 1 | 1 | 0.346 | 0.00619 | 0.00555 | 0.002286 ± 7.0×10⁻⁷ | 0 | 0.00299 | 0.937 | 0.0012 | 12.71 |
| 1 | 2 | 1.11 | 0.00609 | 0.00609 | −9.806×10⁻⁴ ± 2.0×10⁻⁵ | 0 | 0.00634 | 1.1 | 0.0012 | 12.93 |
| 1.5 | 0.5 | 0.00792 | 0.00249 | 0.00194 | −0.001022 | 0 | 0.00269 | 0.949 | 0.0012 | 12.48 |
| 1.5 | 1 | 0.0962 | 0.00273 | 0.00255 | 9.696×10⁻⁴ | 0 | 0.00226 | 0.891 | 0.0012 | 12.48 |
| 1.5 | 2 | 0.338 | 0.00322 | 0.00256 | −0.001228 | 0 | 0.00208 | 1.75 | 0.0012 | 12.59 |
| 2 | 0.5 | 0.00403 | 0.00206 | 0.00135 | −0.001025 | 0 | 0.00213 | 0.935 | 0.0012 | 12.48 |
| 2 | 1 | 0.0324 | 0.00179 | 0.00157 | 4.618×10⁻⁴ | 0 | 0.00165 | 0.834 | 0.0012 | 12.48 |
| 2 | 2 | 0.104 | 0.00156 | 0.00156 | −0.001144 | 0 | 0.00176 | — | 0.0012 | 12.48 |
| 3 | 0.5 | 0.00121 | 0.00167 | 6.20×10⁻⁴ | −8.561×10⁻⁴ | 0 | 0.0013 | 0.893 | 0.0012 | 12.48 |
| 3 | 1 | 0.00546 | 0.00108 | 8.61×10⁻⁴ | 1.217×10⁻⁴ | 0 | 0.00103 | — | 0.0012 | 12.48 |
| 3 | 2 | 0.0149 | 9.13×10⁻⁴ | 8.80×10⁻⁴ | −9.335×10⁻⁴ | 0 | 0.00133 | — | 0.0012 | 12.48 |
| 4.5 | 0.5 | < 4.7×10⁻⁴ | 8.55×10⁻⁴ | < 3.7×10⁻⁴ | −4.424×10⁻⁴ | 0 | 5.00×10⁻⁴ | — | 0.0012 | 12.48 |
| 4.5 | 1 | 5.92×10⁻⁴ | 4.55×10⁻⁴ | < 3.7×10⁻⁴ | 5.096×10⁻⁵ | 0 | 3.95×10⁻⁴ | — | 0.0012 | 12.48 |
| 4.5 | 2 | 0.00135 | 4.20×10⁻⁴ | < 3.7×10⁻⁴ | −6.078×10⁻⁴ | 0 | 6.50×10⁻⁴ | — | 0.0012 | 12.48 |

* [useful, hypothesis] **κ is not carried by the window's tunnelling wave** (D-R03's T1, now with smooth faces and
  three widths): at width 1 λ the window's own amplitude |c_B|/|c_A| falls from 1.12 (a hole) to 5.5×10⁻³ (3 E₀) and
  5.9×10⁻⁴ (4.5 E₀) — 200 and 1900 times — while max|κ_far| falls from 5.4×10⁻³ to 1.1×10⁻³ and 4.6×10⁻⁴ (5 and 12
  times); the largest κ is at V_B = 0.6 E₀ (8.9×10⁻³), near the particle's energy. The looped pairs carry 89–98 % of
  ε(0, E₀) at width 0.5 λ (V_B ≤ 3 E₀) and 73–97 % at 1 λ (V_B ≤ 2 E₀); at width 2 λ they exceed ε (1.1–1.75 for
  V_B ≤ 1.5 E₀: the groups partly cancel); at the higher windows ε(0, E₀) or its looped pairs are below the threshold
  («—»). At V_B = 0.6 E₀, 2 λ the screen's centre is dark: κ_near(0) = −1.6×10⁻³ over the peaks at ±1.4 λ (the first
  build's −4.8×10⁻² over P_ABC(0), 3.3 % of the peak, was a false peak: review R-W3, W3-2).
* [useful] D-R03's T1 table reproduced: |c_B|/|c_A| 1.12 / 0.88 / 0.35 / 0.096 / 0.032 / 0.0055, max|κ_near| 4.5 / 10.0
  / 3.0 / 2.3 / 1.6 / 1.0 ×10⁻³ and max|κ_far| at E₀ 1.9 / 6.1 / 5.5 / 2.5 / 1.6 / 0.86 ×10⁻³ for V_B = 0 … 3 E₀, as in
  design §3.3 to two digits (its old faces did not move these values).

**The light-sheet window converges** (T1, design §3.8 item 7; `r03_w_t1conv.txt`): its set-up for V_B = 0, 1, 3 E₀ at
the screen's grid λ/10, at λ/14 and at λ/10 with half the time step: λ/14 moves κ_near(0) by ≤ 3.4×10⁻⁵ of itself and
κ_far by ≤ 1.4×10⁻⁶; the halved time step κ_near(0) by ≤ 1.5×10⁻³ of itself and κ_far by ≤ 7.6×10⁻⁶. [useful] The
window stays a screen.

**The hard wall, an offline record** (design §3.8 item 4; `r03_w_hardwall.txt`, not in CI): S1's plate with plugs of
the wall's material and a reflecting wall of V₀ = 5, 10, 20 E₀ at λ/16 (E₀dt = 0.1):

| V₀ | κ_near(0) | max\|κ_near\| | κ_far(0, E₀) | max\|κ_far\| at E₀ |
|---|---|---|---|---|
| 2.5 E₀ (S1, λ/8) | −3.184×10⁻⁴ | 4.65×10⁻⁴ | −1.45×10⁻⁵ | 1.99×10⁻⁴ |
| 5 E₀ | −5.142×10⁻⁴ | 7.76×10⁻⁴ | −3.75×10⁻⁴ | 8.09×10⁻⁴ |
| 10 E₀ | −8.203×10⁻⁴ | 1.04×10⁻³ | −6.25×10⁻⁴ | 1.07×10⁻³ |
| 20 E₀ | −5.595×10⁻⁴ | 2.80×10⁻³ | −5.91×10⁻⁴ | 1.17×10⁻³ |

λ/12 against λ/16 (5 and 10 E₀): κ_near(0) within 7×10⁻¹¹, max|κ_near| within 7×10⁻⁶, κ_far within 7×10⁻⁸. The record
does not vary the time step; review R-W3 (W3-14) halved it at 20 E₀ (λ/16, to the record's end), and its script,
rerun here, gives the same numbers to every printed digit: κ_near(0) −5.5950×10⁻⁴ → −5.7187×10⁻⁴ (2.2 %), max|κ_near|
0.09 %, κ_far(0, E₀) 1.6 % (κ_far(0) at 0.85 E₀ 7.7 %, a value near zero), the far field over |θ| ≤ 30° by 1.3×10⁻⁵ —
the table's digits beyond the second are not resolved at 20 E₀. The record divides by P_ABC(0) (it was made before
review R-W3's W3-2 and was not rerun): on the screens' grid λ/8 the 5 E₀ wall's x = 0 and θ = 0 are its patterns'
central maxima; on λ/16 and at 10 and 20 E₀ that was not checked. [weakens] κ does not settle by 20 E₀: max|κ_near| grows 2.7 times from 10 to
20 E₀ and κ_near(0) turns back (both far beyond the time step's share); the hard-wall limit lies beyond this record
(the modal solver E6 was not built, design §3.8 item 4).

## Checks (the drawer «How we know this is right»)

Every point and run: norm + absorbed = 1 for all sixteen runs (≤ 10⁻⁹); the common end and every run's leftover
against 10⁻² κ²; the mirror symmetry of the closures (P_A(x) = P_C(−x), P_AB(x) = P_BC(−x); ABC, B, AC, 0 symmetric; near
and far, round-off); the 14 terms of the connected amplitudes sum to ε (round-off); the companion runs' error of κ on
the screen (target < 5 % of the largest |κ|) and in the far field (information); the screen by a second route
(Parseval from the line, information); the grid's resolution rule for the wall; the packet clear of the plate at t = 0
(< 10⁻⁵ of its peak); the far-field line in free space over the whole width, and the window's faces reflecting below
10⁻⁶ (amplitude, normal incidence) over the energies of the κ_far(0, E) curve — otherwise the point is refused
(`line.not_free`, `line.face_reflects`; every point of the four screens passes, the faces ≤ 8.3×10⁻⁷). The run in time
also has r12's checks for the closure ABC (its pattern against its companion, the flux through the screen against the
probability beyond it, the Bohm ensemble against the pattern, the symmetry, no Bohm trajectory crossing the axis).

## What stays an idealisation

* Two dimensions (slits infinitely long along y); one particle without interaction (a condensate with its scattering
  length tuned to zero; an interacting condensate has a third-order term of its own, a different effect).
* A static wall: no recoil, phonons or surface decoherence; a black wall re-emits nothing; no incoherent background is
  modelled (one that depends on the states of at most two apertures cancels in ε exactly, one set by all three would
  not; review R-E3, E3-6, corrects the design's §3.4 (3) here).
* **The size**: real plates have a/λ = 10³–10⁵ (Bach et al.'s electrons 1.24×10³); this world computes a/λ = 0.5–2
  at E₀, a/λ_E = 0.42–2.3 over the energies.
* Edges of a set width (they shift the slit channels' cut-off energies).
* **Finite walls**: V₀ ≤ 5 E₀ at λ/8 (the engine's resolution rule caps V₀ at 5.6 E₀ there): the hard-wall limit is not
  computed in the screens; the offline record below goes to 20 E₀ at λ/16.
* A finite packet: the far field per energy is the stationary response, the screen integrates the packet's band.
* Absorbing layers and a flux plane as detectors; the far field the exact continuation of the line's spectrum, its
  resolution measured.
* Non-relativistic.

## Real species (literature, not computed here)

Each experiment's plate in its own wavelengths and the thin-slit bound 0.03 λ^(3/2)/(√d a) (Sinha, Vijay & Sinha 2015,
Eq. (16) as numbered in arXiv:1412.2198, a closed form of the literature for thin slits in the Fraunhofer regime, derived
«in the regime kw ≫ 1, d ≫ w», w their slit width, our a) at its real size, from D-R03's table
(`lfphys/sources/explore_RB1_2026-12-14/species_floor.txt`; `engine/species.py`):

| experiment | a/λ | d/a | w/a | thin-slit bound | the literature |
|---|---|---|---|---|---|
| electrons 600 eV, Bach et al. 2013 | 1.24×10³ | 4.4 | 1.6 | 3.3×10⁻⁷ | Sawant et al. 2014: a thin-slit path-integral κ ~ 10⁻⁸; de Brito et al. 2021: ~10⁻⁹ |
| metastable helium, Barnea, Cheshnovsky & Even 2018 | — | — | — | — | measured \|κ\| ≤ 2.9×10⁻⁵ (abstract only) |
| neutrons 1.845 nm, Zeilinger et al. 1988 | 1.2×10⁴ | 5.7 | 4.7 (a wire) | 9.5×10⁻⁹ | — |
| C₆₀ 4.6 pm, Nairz, Arndt & Zeilinger 2003 | 1.2×10⁴ | 1.8 | 3.6 | 1.7×10⁻⁸ | — |
| phthalocyanine 3.5 pm, Cotter et al. 2017 | 2.29×10⁴ | 1.25 | 0.31 | 7.8×10⁻⁹ | — |
| photons 810 nm, Sinha et al. 2010 | 37 | 3.3 | — | 7.3×10⁻⁵ | De Raedt et al. 2012: κ(θ = 0) = 4×10⁻⁵ for an idealised device |

«Slit width» shows the computed far-field κ beside the thin-slit bound at the same scaled geometry (the readout «largest
far-field |κ| ÷ the thin-slit estimate»), at k a = 2π a/λ_E = 2.6–14, outside the bound's regime kw ≫ 1 at its low end
(review R-W3, W3-10): the computed far field lies below the thin-slit estimate at every energy where it is resolved
(11–13 of the 13 per width) — the ratio 0.015–0.41 (the table above; a/λ_E = 0.42–2.3). [useful, hypothesis] In this world's runs a thick plate
at a ≈ λ does not exceed the thin-slit estimate; nothing here extrapolates to real sizes (a/λ = 10³–10⁵).

## Prior art

From the RB1 design's re-check (§3.2; every quotation below was checked in a downloaded text by the design's steps,
`rb1_quotes_check.txt`). The exact-wave-equation κ of a thick plate exists for light: De Raedt, Michielsen & Hess 2012
(2-D FDTD), «κ (θ = 0) = 4 × 10−5» for an idealised Sinha device, and two plug geometries whose angular distributions
«differ on the one-percent level». For a hard (Dirichlet) wall the monochromatic Schrödinger problem is the scalar
Helmholtz problem, so a hard-wall matter-wave κ is new numbers, not new physics. A 2-D time-dependent triple slit with a
finite barrier appeared on 30 Nov 2026 (Rozenman & Bush, arXiv:2611.40334: «a rectangular barrier Vmax = 400 of
thickness 0.25 λF») without κ. Matter-wave experiments do not plug slits: Cotter et al. 2017 explain that a blocking
mask «would need to be in the vicinity of 100 nm of the diffraction mask, where the strong Casimir interaction between
the two masks would modify the transmission function»; Tavabi et al. 2019 found their closing wire «not completely
opaque to 300 kV electrons». The literature's matter-wave κ values come from thin-screen path integrals and 1-D
Gaussian-slit models and differ by a factor of ten; de Brito et al. 2021 call the multi-slit barrier an «overwhelmingly
difficult problem even if treated numerically». The tightest matter-wave bound is Barnea, Cheshnovsky & Even 2018
(metastable helium, |κ| ≤ 2.9×10⁻⁵; abstract only). Not found in print: κ for walls that are not mirrors, how the way a
slit is closed moves κ, κ against a/λ for thick plates, and the decomposition into connected amplitudes — what this
world computes, at scaled size. A hypothesis until reproduced; no claim of priority.

## Costs and sizes

Measured on 2026-12-21 by the processing of review R-W3 (a private build in CI's parts, `site/part.py` and
`site/merge.py`: the recordings in one process and the four atlases at once in 4 + 3 + 3 + 1 processes; Docker, CPU,
12 hardware threads of an 8-core host with two threads per core): **4.37 MB** —
recordings `eight` 0.71 MB (320 frames) and `looped` 1.83 MB (360 frames: the plugs' world now runs to its result
before the masks' world, review R-W3, W3-5); atlases «Closing a slit» 0.39 MB (12 points), «Slit width» 0.32 MB (7),
«Wall» 0.38 MB (12), «Window in a light sheet» 0.75 MB (21); the largest point 51.9 kB. **2.34 h of wall** (the parts:
recordings 2.06 h, «Closing a slit» 2.15 h, «Wall» 2.16 h, «Window» 2.24 h, «Slit width» 2.34 h, the last one point
at a time); **25.3 h summed over the processes** (recordings 1823 s and 5533 s, the atlases 29 069, 8376, 22 364,
23 873 s) — process time on threads shared two to a core (the first build: 15.2 h at 9 processes on ten threads).
Every point built, none refused, no check failed. The masks (t_end 24–41) and the thick
or wide set-ups (t_end 34–44) dominate; CI records the world in the same parts. The build's code (key 8bc681a04816)
differs from this folder's only in `web/view.js`'s canvas height on a phone (464 px, not 480: a drawing change made
after the build) and a comment of `viz.py`, so its files carry the earlier key; CI's records carry the final one.

## Tests

`tests/test_r03_sorkin_plate_2d.py` (Docker; the fast ones on a tiny geometry, ~19 min on one hardware thread of a busy host): the
registry; a plug of the wall's material equals the plate built without that slit, bit for bit (five walls and windows);
the eight configurations differ only inside the closed apertures (eight closure modes and walls, to 10⁻¹² E₀); the
closures' heights as stated here (a mask of the wall's material, the other plug's W = 2 E₀ and V = 2.5 E₀, the window's
V_B), to round-off; masks and the other plug refused on a light sheet; a far-field line inside a back mask or a light
sheet's tail refused (`line.not_free`); the resolution rule refuses a wall the grid does not resolve; the κ_far(0, E)
curve's band; the thin-slit bound of D-R03's table; **the null test** (the closures applied to the initial wave on one
potential: |κ| < 10⁻¹³ near and far, C4's common end); a family ends at one time, 1.1 × its slowest run's, with every
check ✓; the run in time and the family give the same κ. Independent routes to what a point shows (review R-W3, W3-7):
the screen's κ from the runs' raw fluxes over the central maximum found by hand; the far field's κ(θ), κ_far(0), its
largest |κ| over |θ| ≤ 30°, the connected amplitudes and the energy-integrated far field from the raw line spectra; the
stationary recorder's phase on a known wave; the companion's error at x = 0; the distance route at the screen's own L.
The checks that must be able to fail, on negative cases: a broken mirror (every closure, near and far), a family ended
too early for its leftover, a companion's error above 5 %. Nothing below a threshold is a value (every far-field quantity
of the message and the readouts). The tiny family's numbers pinned. With `LFVIZ_R03_ATLAS=<recordings folder>`: the files
of the keys the code expects, every built point with every check ✓, no far-field value below its point's threshold in any
message, readout or Watch result, the five result tables of both READMEs regenerated from the build (`tests/r03_tables.py`)
and found row by row, the Watch captions against the recordings' own results. In a browser: `tests/r03_screens.mjs` (every
Watch caption, every Explore point at three energies, at 1280 and 390 px, EN and RU: labels inside and apart, none cut
short with a number in it, nothing printed below its threshold) and the framework's `tests/browser/demo_screens.mjs`.
Review R-W3's 21 one-line mutants of the world (`reviews/archive/2026-12-20_internal_RB1-world-r03/`,
`response_checks/rw3_mutants_pw3.txt`): all 21 caught by the fast tests (the reviewed tests caught 3).

## Sources

* Sorkin, Mod. Phys. Lett. A 9, 3119 (1994).
* Sinha, Couteau, Jennewein, Laflamme & Weihs, Science 329, 418 (2010), Eqs. 4–6.
* De Raedt, Michielsen & Hess, Phys. Rev. A 85, 012101 (2012).
* Bach, Pope, Liou & Batelaan, New J. Phys. 15, 033018 (2013).
* Sawant, Samuel, Sinha, Sinha & Sinha, Phys. Rev. Lett. 113, 120406 (2014), Eq. 3 as numbered in arXiv:1308.2022v2
  (I_max, the central maximum).
* Sinha, Vijay & Sinha, Sci. Rep. 5, 10304 (2015), Eq. (16) as numbered in arXiv:1412.2198.
* Cotter et al., Sci. Adv. 3, e1602478 (2017).
* Barnea, Cheshnovsky & Even, Phys. Rev. A 97, 023601 (2018).
* Rozenman & Bush, arXiv:2611.40334 (2026).
* RB1 design `lfphys/sources/explore_RB1_2026-12-14_design.md` §3 and its run records in
  `lfphys/sources/explore_RB1_2026-12-14/` (D-R03's `kappa_tdse.py`, F3's `r03_floor_*`, this world's `r03_w_*`).
