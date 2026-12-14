# Internal review R-S4d: S46's «Power line» on LD Didactic's VP3.4.5.8 bench (snapshot of c573e31 + working tree, 2026-12-13)

**Status: awaiting processing.** The reviewer does not process this review (`reviews/README.md`, `AGENTS.md` §3 rule 6).

**Scope.** Incremental (after R-S4c, `reviews/2026-12-12_internal_EX4-S46-line/`): only the LD variant of the Explore
screen «Power line» and the fixes of R-S4c's findings in `visualizations/s46_oscillating_circuit/`:
- `engine/bench.py`: `PowerLine`, `LampBurnsOut`, `line_closed_form`, `ripple_closed_form`, `lamp_filament`, `ld_lead`,
  `coil`, `line_leakage`, the constants;
- `engine/ms_tables.py`, `engine/ms_table_data.py`: the 3-D leakage of 562 13's A–M half (8 offline solves);
- `viz.py`: the line screen (schema, header, drawer, checks, refusals, frames);
- `web/view.js`: `LAYOUT_LINE`;
- `locales/ru.json`: the 67 new msgids;
- `README.md`, `README.ru.md`: the line section and its table;
- `tests/test_s46_line.py`.

The rest of S46 (R-S4b, R-S4c) was read only where the new code depends on it: `circuit_devices.Filament` (its burn-out
event), `iron_core.IronCore`, the solver's event handling. Design: `lfphys/sources/explore_EX4_2026-12-07_design.md`
§3.2 and §10.

**What was reviewed.** A frozen snapshot, not the live tree: HEAD c573e31 plus the uncommitted changes as of
2026-12-13 ≈ 03:05 (EET). The implementers' build is the folder this review calls `/rec46`. Its world code hash
`02e7d19164ef` and recorder hash `aafb8a22ae628bcb` are the snapshot's, and the line atlas key `f1ed3f58e9a286c3` is
the snapshot's plan (c01 (a)). So the atlas is the outcome of exactly this code.

**Method.**
- Docker image `lfphys-viz`: `--memory 8g --cpus 4 --cpuset-cpus 0-3`, `LFPHYS_NO_GPU=1`, run as the user, the
  reviewed tree read-only at `/lf`, the build read-only at `/rec46`, a scratch folder outside the repository at `/out`.
  Containers are named `lf-ex4-rs4d-*`. `drun.sh` is the wrapper and `run.sh` reruns everything.
- Every `c0*.py` takes `--help`, and its output is the `.txt` of the same name. `c00_tests.sh` is a shell step.
- The runs heavier than a few CPU-minutes (c00, c02) ran under the project's heavy-work lock. c03 (2 CPU-min) and c05
  (4 CPU-min) ran beside them, within the four cores.
- I formed my view from the code, the design, my own computations and the sources below. The implementers' notes
  were not read.

**Sources fetched** (no personal data in the requests; kept outside the repository with their sha256):
- Wikipedia, «Incandescent light bulb», wikitext (`en.wikipedia.org/w/index.php?title=Incandescent_light_bulb&action=raw`,
  read 2026-12-13, sha256 `24c942f43663747cb49e95fb090fa8de6bb21222dc83a8db686616a63e29ab7f`). Grepped: «''Lifetime'' is
  approximately proportional to ''V''<sup> −16</sup>» (citing Fink and Beaty, *Standard Handbook for Electrical
  Engineers*, 11th ed., p. 22–8). The same section says «The relationships above are valid for only a few percent
  change of voltage around standard rated conditions».
- Wikipedia, «Vapor pressures of the elements», wikitext (`…title=Vapor_pressures_of_the_elements&action=raw`, read
  2026-12-13, sha256 `7c24643017c609f4aea9ef1328688aaecc79149e5460eaa6bb04480967a626bc`). Its tungsten row: «1Pa» 3477 K,
  «10Pa» 3773 K (refs. include Jones, Langmuir and Mackay, Phys. Rev. 30, 201 (1927)).
- **LD Didactic's pages could not be fetched on 2026-12-13.**
  - `www.leybold-shop.com` and `.de` serve a TLS certificate that expired on 2026-12-12 22:16:27 GMT (`openssl
    s_client`: `notAfter=Dec 12 22:16:27 2026 GMT`). curl and the web-fetch tool both refuse it, and fetching without
    verification was not done.
  - `labdocs.leylab.de` answers 403/404 without the token that the shop page gives.
  - The Internet Archive was offline.
  - So the VP3.4.5.8 shop page, the Lab Doc P3458en.html and the 577 28, 505 11 and 501 28 / 501 33 pages were **not
    re-read** here (D1).
  - A web search's index of the shop gives a partial corroboration only, not a download: 577 28 «Load capacity: 2 W»,
    «Tolerance: 5%»; 521 488's AC output «2/4/6/8/10/12 V». The 1.8 mΩ «contact resistance» is indexed on the page
    of the set 501 540, not shown for 501 28 itself.

Severity: **error** / **should-fix** / **nit**. Each finding also carries a status tag (`AGENTS.md` §3 rule 11):
[useful] / [neutral] / [weakens] / [error in earlier].

**The brief's questions, in short.**
1. **The burn-out criterion.**
   - Melting alone is not physically honest for a school audience. 15 of the 19 shown points over-drive the bulb 1.5–4
     ×, and a real 505 11 would burn out within seconds to minutes (P1, V1).
   - A defensible criterion: an evaporation-based life, cross-checked with life ∝ V⁻¹²…⁻¹⁶ (P1).
   - LD's note agrees with the model only qualitatively (P3).
2. **Reproducibility.**
   - The runs are bit-identical, fresh or after other points. The «cold filament» is the burnt filament cooling over
     86 periods before the flag is read (N1).
   - Shown points do sit near melting: 1 : 4, 0 Ω, 8 V peaks 11.4 K under it, and burns out at a cold switch-on at
     the zero crossing (P2).
   - The 1 % check guards only the rms voltage, loosely (T1, T2).
3. **Second methods.** They are independent in the solver and the integration. They share every input, the
   filament's laws and the transformer's topology (T4).
4. **LD's facts.** They could not be re-verified: LD's certificate expired. There is partial corroboration, and one
   possible misattribution, the 1.8 mΩ (D1).
5. **Rule 13.**
   - All new msgids are translated.
   - LD's English sentences sit inside Russian messages and the Russian README (I1).
   - The Russian word «заменить» sits in the English README (I2).

---

## Findings

### P: physics

**P1. The only burn-out criterion is the melting point, so the screen shows 3–4 × over-driven bulbs as working.**
Error. [weakens]

What the screen does:
- A point is refused only when the filament reaches 3695 K: by the closed form's mean (direct, 0 Ω, 8 V), or by the
  run's `burnt` event (the four 1 : 8 points at 8 V).
- The other 19 points are shown as steady states. 15 of them run the 2.5 V 0.25 W bulb at 1.5–4.0 × its rated power
  (c01 (c)): every point through the transformers, and directly 0 Ω at 6 V and 10 Ω at 6 and 8 V. For example:
  - direct, 0 Ω, 6 V: 5.99 V, 3.88 ×, mean 3430 K, 100 Hz peaks 3641 K, «light 1617 %»;
  - 1 : 4, 0 Ω, 8 V: 6.10 V, 3.98 ×, mean 3450 K, peaks 3679 K (16 K under melting), «1695 %»;
  - LD's own 1 : 4 at 8 V with 47 Ω: 5.39 V, 3.29 ×, peaks 3502 K, «1214 %».
- The only flag is the information check `lamp_rating` in the drawer's checks list.
- The lamp's glass on the schematic saturates at `level` 1 (`viz._lamp_look`: `min(1, visible/visible_rated)`). A bulb
  at 1.5 × and one at 4 × its power look the same (V1).

What a real bulb would do (c03):
- **Evaporation.** Tungsten in vacuum loses mass at the Hertz–Knudsen–Langmuir flux p(T)·√(M/2πRT). Here p(T) is the
  Clausius–Clapeyron line through Wikipedia's 1 Pa at 3477 K and 10 Pa at 3773 K: B = 44 320 K, ΔH ≈ 848 kJ/mol.
- On the model's own filament (d = 16.0 µm, sized at 2.5 V 0.25 W 2500 K), 10 % of the diameter evaporates in 346 h
  at the rating. That is a plausible upper bound of a miniature bulb's life (LD prints none).
- At the shown points, with the rate averaged over the run's own 100 Hz temperature samples, the same loss takes:
  - 9.7 s at 1 : 4, 0 Ω, 8 V and 11.9 s directly at 0 Ω, 6 V;
  - 12.9 s at 1 : 4, 10 Ω, 8 V;
  - **38 s at LD's 1 : 4, 47 Ω, 8 V** and **108 s at LD's 1 : 8, 47 Ω, 6 V**;
  - 1–3 min at the other 1 : 8 points at 6 V and at direct 10 Ω, 8 V;
  - 7–40 min at the 1 : 4 points at 6 V with 0–47 Ω;
  - 1.7 h directly at 10 Ω, 6 V, and 5 h at 1 : 4, 100 Ω, 6 V.

  A hot spot makes the real failure come earlier, so these are upper bounds.
- **The empirical life law** life ∝ V⁻ⁿ (n = 16 in Fink and Beaty, as Wikipedia quotes them; 12–13 in lamp
  catalogues) is stated for a few per cent around the rating. Extrapolated to 2.2 × V it still says the same: 10⁻⁴ to
  5·10⁻⁶ of the rated life at LD's 1 : 4, 8 V. The two estimates agree on the scale: the evaporation ratio at 2.4 × V
  corresponds to n ≈ 12.6.

For a school audience this is not honest. The screen teaches that a 2.5 V bulb works at 6 V, with «17 times its light»,
where the bench would destroy it in seconds to minutes. The project's rule for benches («never drop a law for
convenience») applies: the law dropped here is evaporation, and it is what ends a filament long before melting.

A defensible criterion. Pick one and state it with its sources:
- **(a) Life-based.** Estimate the life at each point from the evaporation rate averaged over the ripple (as c03),
  relative to the rating, with the assumed T_op. Refuse, or mark a separate state «burns out within about N s», when
  that life is under a stated demonstration time (for example 10 min). Cross-check with the V⁻ⁿ law, n = 12–16, as an
  order of magnitude.
- **(b) Rating-based (simpler).** Above a stated over-voltage (for example 1.5 × V_rated, where V⁻¹³ gives about 1 % of
  the rated life), the point is shown with a visible screen-level warning («a real bulb burns out within seconds to
  minutes»), not only an information check.

In both cases, the glass should not saturate at 1 × (V1), and the README's table should mark these cells.

**P2. Which points burn out is decided inside the stated sensitivity of an assumption.** Should-fix. [weakens]

c03 (c) uses the second method `ripple_closed_form` (the network's Thevenin equivalent, the filament's own ODE, SciPy's
Radau) at the assumed T_op of 2300, 2500 and 2700 K:
- **At 2300 K** none of the four refused 1 : 8 points at 8 V burns (100 Hz peaks 3404–3518 K).
- **At 2700 K** these points burn too:
  - LD's own 1 : 4, 47 Ω, 8 V;
  - direct 0 Ω 6 V and direct 10 Ω 8 V;
  - 1 : 4 at 0 and 10 Ω, 8 V.

  LD's 1 : 8, 47 Ω, 6 V is then 10 K under melting.
- **At the chosen 2500 K**, 1 : 4, 0 Ω, 8 V is shown with its peak **11.4 K** under melting. That is the run's own
  T_max over the period's 400 samples, 3683.61 K, in a fresh process (c02), against the ripple form's 3683.3 K. The
  implementers give 3682 K. Direct 0 Ω 6 V is 46 K under, and 1 : 4, 10 Ω, 8 V 50 K under.
- **Switched on cold, that point burns out** (c05). The world's own circuit was started from rest (cores demagnetised,
  filament at 293 K) and integrated for 15 periods:
  - switched on at the source's zero crossing, the filament reaches 3695 K after 8.9 ms and the burn-out event fires:
    the core's inrush plus the cold filament's low resistance;
  - switched on at the peak, the filament reaches 3683.8 K and survives.
  - The other points nearest melting survive either phase: 1 : 4, 10 Ω, 8 V reaches 3666.8 K (28 K under), direct
    0 Ω 6 V 3640.7 K, and LD's 1 : 4, 47 Ω, 8 V 3518.1 K.

  So the steady state the screen shows at 1 : 4, 0 Ω, 8 V is one that a real switch-on reaches only for some phases.
  The bench's start (the source's peak, the filament at the closed form's mean, «no inrush») hides that. This
  confirms the implementers' statement.

The supply is taken as ideal at its dial value, and the drawer itself says that the unloaded output may lie up to
1.25 × above it. A few per cent there also moves points across the line.

The drawer and README name only «with 2700 K the lamp through 1 : 4 at 8 V burns out».

Fix:
- List every point that changes class within 2300–2700 K and the supply's ± few per cent, in the drawer and both
  READMEs.
- Say that 1 : 4, 0 Ω, 8 V burns out when switched on at the voltage's zero crossing.
- A life-based criterion (P1) removes the knife edge at melting.

Nit in the same place: «its filament's temperature by 150–250 K» is 160–260 K (1 : 4, 47 Ω, 8 V: 3042 against
3302 K).

**P3. LD's note «At 8 V, the lamp may burn out»: consistent only qualitatively.** Should-fix. [weakens]

What agrees with LD:
- The README reads LD's note as belonging to the 1 : 8 step at 8 V, and the model refuses those points; the ripple
  form confirms that their steady peaks pass 3695 K (c03 (c)).
- LD's first observation agrees: directly at 47 Ω and 8 V, 1.34 V and 7.5 % of the rated flux, «glows dimly».

The problem. The model puts LD's two «bright» steps at the same over-drive:
- 1 : 4 at 8 V: 3.29 × the rated power, about 38 s of evaporation life;
- 1 : 8 at 6 V: 2.86 ×, about 108 s.

LD describes the first with no warning, and recommends the second as the safe way to get the same brightness. So either
LD's set-up does consume bulbs within minutes (then the screen should say so), or the model overestimates the lamp's
voltage through the transformers. Possible causes of the second:
- the supply's sag or rise;
- the leakage, a computed hypothesis;
- the lamp's real rating temperature and its heat to the leads.

This is not decidable from the code. It should be stated in both READMEs as an open question, next to «LD's three
observations, reproduced». One measurement of the lamp's voltage in LD's 1 : 4 set-up at 8 V would settle it. The
reading of the note's place in the Lab Doc should also be re-checked (D1).

**P4. The physics that was verified.** [useful]
- **The build reproduces itself**: every check ✓ (95 ok, 0 failed, 51 information). The gaps to the second methods:
  - direct points against the quasi-static closed form ≤ 1.61·10⁻³ (README: ≤ 1.6e-3);
  - transformed points against `ripple_closed_form` ≤ 1.73·10⁻³ (README: ≤ 0.17 %);
  - against the quasi-static «magnetising» form ≤ 1.89 % (README: 1.9 %).
- **R-S4c P2's fix**: c03 (d) recomputes the direct points below 2300 K with ε = 0.099 at 1000 K, joined linearly to
  Cezairliyan's law at 2300 K. The lamp's voltage rises by 8.6 % and 3.6 % (47 Ω at 6 and 8 V) and by 28.6 % and
  19.7 % (100 Ω). The drawer says «4–29 %, 3.6 % in LD's own direct set-up»: correct.
- **The sensitivity claim** «with 2300 or 2700 K the lamp's voltage changes by under 0.4 %» holds:
  - 1 : 4, 47 Ω, 8 V: 5.368 / 5.388 V;
  - 1 : 8, 47 Ω, 6 V: 4.905 / 4.910 / 4.917 V;
  - direct 47 Ω, 8 V: 1.339 / 1.341 / 1.343 V.
- **The A–M tap's leakage**: 4.037 mH (inner half) and 3.903 mH (outer half, 3.3 % less), against 3.92 mH from N²
  scaling of the full winding. It is plausible and inside its stated ±0.8 % numerical band. The table's «order» is
  None for three of the four new quantities, as for older pairs: the first-order line's extrapolation is then an
  assumption, covered by `u` = |step|.
- **Numbers checked by hand**:
  - the line's capacitance, 13.8 pF;
  - its current, 0.19 µA rms at 43 V, i.e. 7·10⁻⁶ of 26 mA (docstring and drawer);
  - a 50 cm lead, 5.25 mΩ («5 mΩ»);
  - «94 Ω against the lamp's 19 Ω»: R_lamp 18.94 Ω at direct 47 Ω, 8 V;
  - the 1000-turn leakage, 79.1 Ω at 50 Hz (1 : 4) and 79.8 Ω (1 : 8).

**P5. «The coils' own capacitance … at 50 Hz it would take below 10⁻⁴ of a winding's current».** Nit. [neutral]
- With the drawer's own upper value of 500 pF on the 1000-turn winding, at the 43 V of the 1 : 8 line, the coil's
  capacitance takes 6.8 µA against 25–27 mA: 2.6·10⁻⁴. At 1 : 4 it takes 1.0·10⁻⁴.
- Fix: «below 3·10⁻⁴».

### N: numerics and reproducibility

**N1. Reproducibility: the runs are bit-identical; a refusal costs 86 periods of a dead filament.** Should-fix.
[weakens]

During this review the implementers withdrew their «not reproducible» claim. They now say that the run burns the
filament in its first period, that the open filament then cools to about 338 K, and that the code checks the flag
only after all its periods. c02 verifies this, with a sha256 over every period's start and end state:

**Bit-identity.**
- 1 : 8, 47 Ω, 8 V run first in a fresh process (run A) and after two other points (run B): the same 86 periods, the
  same hash `99348b2d2521c5ef`, and the same burn-out event at t = 0.010715480087553795 s.
- 1 : 4, 0 Ω, 8 V run first (B) and after the burnt-out run (A): the same 5 periods, hash `116aedad4d5bee11`, U_lamp
  6.096366155571161 V in both.
- 1 : 8, 47 Ω, 6 V fresh and after 1 : 4, 0 Ω, 8 V: hash `eb7d094865d7734a`, U_lamp 4.91827482721087 V in both.
- The build agrees to the atlas's stored digits: 2.6·10⁻⁸ and 3.5·10⁻⁸.

So no process history, cache or solver branch shows in these points. The cores' hysteresis state is per bench,
`kit.iron_core` builds a fresh core, and `lamp_filament` a fresh filament.

**The refusal.**
- The filament reaches 3695 K in the **first** period, at 10.7 ms. The run starts it at the closed form's mean,
  3571.6 K, and the ripple's first peak passes the melting point. The `burnt` flag is set then.
- `PowerLine.__init__` looks at the flag only after `_steady` returns. `_steady` then runs on the dead, cooling filament: 86
  periods in all. Those are the 80 loose periods its limit allows (Anderson's mixing on a circuit whose lamp is an open
  10⁻¹² S; the loose phase cannot settle, since an open filament near 340 K radiates with a thermal time of seconds)
  and then tight ones. The temperatures:
  3571 → 2703 → 1977 → … → 342 → 338 K. That is the «cold filament (342 K)». It is the burnt filament's cooling (the
  flag is True from period 1 on), not another branch.
- The cost is 1226 CPU-s for one refused point, against 19–31 s for a shown one. That alone explains why the build's
  refusals are slow.

**The risk.**
- The outcome is decided by the first period's peak. That is right here, because the ripple form's steady peak also
  passes 3695 K (c03 (c)).
- But the peak comes from an artificial start: the filament at the closed form's mean, the electrical states from
  the source's peak. A point whose steady peak lies just under the melting point could be refused by a start
  transient, or shown although a real switch-on burns it (P2: 1 : 4, 0 Ω, 8 V).
- Fix:
  - raise `LampBurnsOut` from inside `_steady` at the event, which takes one period;
  - decide the class on the steady period's own T_max, with its margin, checked against the ripple form (T1);
  - state the switch-on separately (P2).

**Whether the 1 % check guards every shown point.** Every shown point carries a check with a tolerance:
`lamp_closed` (2·10⁻³) for the direct points, `lamp_ripple` (10⁻²) for the transformed ones. But both compare only the
rms voltage. The burn-out classification, T_max and the light readouts are guarded by nothing (T1, T2).

**N2. The decay ratio's fallback is not conservative.** Should-fix. [weakens]
- `PowerLine._steady.decay()` returns the measured q only when q < 0.999. Otherwise, and when the two starting
  temperatures coincide, it returns `q_min`, the *fastest* decay (the held-at-voltage bound, review R-S4c N1).
- A measured q ≥ 0.999 means a slow decay, or a period map too rough to give a slope. In both cases the distance
  |d|/(1 − q) is then underestimated by up to (1 − q_min)/(1 − 0.999). That is ≈ 200 × at 47 Ω direct (τ 47 ms), and
  «steady» passes.
- The comment says this branch serves only «without a usable pair». But the rough map at the tight tolerance (the
  cores' hysteresis, stated in the code) is exactly where a pair can be unusable.
- Fix: when q is not measurable, do not pass «steady» on q_min; run another period, or report the check as not
  established.

**N3. The second method has no defined answer when the filament melts or the periods do not converge.** Nit. [neutral]
- `ripple_closed_form` integrates up to 400 periods and returns the last without saying whether they converged.
- For a set-up whose steady peak passes 3695 K it raises a `ValueError` from `core.data`'s range check («tungsten's
  resistivity: 3695.95 K is outside the data's range 100–3695 K», c03 (c)) instead of reporting a burn-out.
- So the second method cannot be asked to confirm a refusal (T1).
- Fix: return a flag for «converged» and for «the peak reaches T_melt», and use them in T1.

### T: tests and second methods

**T1. A refusal has no second method, and the tests do not pin which points burn.** Should-fix. [weakens]
- The atlas carries no check for a refused point.
- `test_the_transformed_line_against_three_closed_forms` accepts a refused point when the quasi-static closed form's
  mean is above 3400 K. The shown 1 : 4, 0 Ω, 8 V has 3444.7 K, so the test would pass with that point refused as
  well as shown. Only direct 0 Ω 8 V and 1 : 8, 47 Ω, 8 V are asserted refused.
- Fix: assert the set of refused points exactly. For each point, assert the ripple form's verdict: peak ≥ T_melt
  (N3's flag) for a refused point, and peak below it, by a stated margin, for a shown one. Add the steady peak T_max
  of the run against the ripple form's T + ripple as a check, because the classification hangs on it (P2).

**T2. `LINE_MAG_TOL` = 1 % guards the rms voltage loosely, and nothing else.** Should-fix. [weakens]

The tolerance against the measured gaps:
- The largest measured gap is 0.173 % (1 : 8 at 6 V). The check's 1 % is 5.8 × that. The test asserts 0.3 %, but only
  with a built atlas or `LFVIZ_S46_SLOW=1`: in CI the 16 transformed points skip (c00 (1)).
- An error of 1 % in U is about 2 % in power and about 0.5 % (≈ 17 K) in the filament's temperature. That is more
  than the 11.4 K by which 1 : 4, 0 Ω, 8 V stays under melting (P2).

What the check compares: only U_lamp. The ripple form also returns T_mean and the ripple, and the note shows them as
text only. In the build:
- 1 : 4, 0 Ω, 8 V: the run's mean 3450.06 K against the form's 3448.89 K;
- the ripple: ±234 K by the form, and the run's frames show ±227 K at their coarser sampling.

Fix: tolerance 3·10⁻³ (as the test), and add T_mean (for example ±3 K) and the peak (T1) as checks.

**T3. The direct points are checked against a quasi-static form, with 0.19 of the tolerance left.** Nit. [neutral]
- `lamp_closed` at direct 10 Ω, 8 V: 1.612·10⁻³ against `LINE_CF_TOL` 2·10⁻³. The gap is the ripple, which the
  quasi-static form leaves out by design.
- `ripple_closed_form(…, "direct")` exists, and is used only in `test_the_coolest_filaments_are_steady`.
- Fix: check every direct point against it, with a tight tolerance. That removes the known bias from the check.

**T4. Q3: how independent are the second methods?** [useful]

What is independent:
- the solver: the engine's DAE integration and periodic-steady-state search, against hand-written phasor ladders and
  a nodal solve;
- SciPy's Radau on a two-state ODE;
- the core's treatment: the time-domain hysteretic `IronCore`, against a fundamental-frequency μ_a and loss from
  `core_branch`;
- the steady-state search: the run's mixing and secant, against plain repeated periods in the ripple form.

What they share, so that an error there would be common to both and hidden:
- the filament's laws and geometry: the same `Filament.from_rating` object, with `resistance`, `radiated_power`, the
  White–Minges c_p and the mass;
- every input: the leads' resistance, the line's capacitance, the coils' R, the 3-D leakage and its exchange for T2,
  the core material;
- the transformer's T-equivalent topology: each winding's own leakage, one magnetising branch;
- the ideal supply;
- the start: the run starts its filament at the closed form's temperature, and the ripple form starts there too.

The methods therefore verify the circuit solver and the steady-state method, not the model's inputs, and not the
light readouts (`Filament.light`, which nothing re-derives).

`line_closed_form` and the bench also share `LAMP_RATING`, `ld_lead` and `line_capacitance` by import. The README's
«How we know this is right» table should say what the second methods cannot see.

**T5. The suites.** [neutral]
- `tests/test_s46_line.py` without a build, as CI runs it: 18 passed, **17 skipped**. The skipped ones are every
  transformed point, and LD's second and third observations.
- On the built set (`test_s46_line.py` and the screen tests' line rows, the every-point test, the grid test): 44
  passed, none skipped.
- `tests/test_i18n.py`, the parts that read S46's texts (as in R-S4c): 57 passed.
- So in CI nothing about the transformers, the refusals of 1 : 8 or LD's main observations is asserted (T1, T2). The
  build's own checks assert `lamp_ripple` at 1 %.

### V: the view

**V1. The lamp's glass hides the over-drive.** Should-fix. [weakens]
- `_lamp_look` caps `level` at 1, the bulb's visible power at 2.5 V. Every point from 2.5 V up looks the same, though
  the visible power at 6 V is about 17 × the rated value.
- Fix: a level scale with headroom (a logarithmic scale above 1), or a distinct «over-driven» look tied to P1's
  criterion.

**V2. The refusal's «What to change:» is followed by an explanation, not a change.** Nit. [neutral]
- An example of the hint: «the closed form's steady state puts 7.99 V on the 2.5 V lamp, 6.4 times its rated 0.25 W;
  LD's note …».
- Fix: add what to change, e.g. «a resistor in the line, or 6 V, or 1 : 4».

**V3. Not checked.** No browser was run. R-S4c V2's label collisions are claimed fixed by moving the bench above the
scope (`view.js`: `stack = narrow || bench === "line"`; the layout is 25 units wide, and the current labels of CL and of
the lamp are removed). That is not verified here.

### D: documents and LD's facts

**D1. LD's quotations could not be re-verified, and two readings of the Lab Doc disagree in wording.** Should-fix.
[weakens]

Why nothing could be verified:
- LD's shop has an expired certificate since 2026-12-12 22:16 GMT, and the lab docs need its token (Sources).
- So none of the quotations was verified against a download here: those in `bench.py` (Lab Doc lines, «Note: At 8 V,
  the lamp may burn out.», «Centre taps», the STE pages' «Load capacity», 501 28's «Contact resistance: 1.8 mΩ»),
  in both READMEs («If the lamp is connected to a “long line” without “high-voltage transformation”, it only glows
  dimly», «Even at just 6 V, the lamp glows just as brightly as before at 8 V», …) and in the drawer.

What partial evidence there is:
- A search engine's index of the shop corroborates 577 28's 2 W and 5 %, and 521 488's AC steps 2–12 V.
- It shows the «Contact resistance: 1.8 mΩ» on the page of the set 501 540, whose data also give a 200 cm length, and
  not on 501 28's own page. The attribution to 501 28 / 501 33 should be re-read. The effect is negligible: 1.8 mΩ
  beside the 5 mΩ leads and the 37 Ω lamp.

The two readings:
- R-S4c read the same Lab Doc on 2026-12-12 as «Without transformers, the lamp glows dimly» / «With transformers, the
  lamp glows brightly» / «just as brightly as it did at 8 V». It called that a reading, not a verbatim quotation.
- The README now quotes different, longer sentences as verbatim.

Also: the placement of «Note: At 8 V, the lamp may burn out» (after the 1 : 8 step at 6 V, or after the 1 : 4 step at
8 V) decides which points the README says reproduce it (P3).

Fix:
- Once the shop's certificate is renewed, re-fetch the pages with their sha256 into the sources record and grep every
  quotation.
- Until then, mark in both READMEs and `bench.py` that the quotations were read once on 2026-12-12 and are not
  re-verified.
- Mark the note's attribution to 1 : 8 as the implementers' reading.

**D2. Leftover of R-S4c P5.** Nit. [neutral]
- `PowerLine.summary()`'s docstring still says «light (lm; the visible power's share …)», and its key `light` is the
  visible-power share.
- The screen uses the lumens (`light_pct`), as R-S4c P5 asked. Drop or rename the key.

**D3. R-S4c's findings: processed in the code as asked.** [useful]
- N1: τ from the periods' decay ratio, with the bound as a floor. But see N2.
- N4: frames from the end sample (`idx2`).
- N5: `n_max`, `ran_out`.
- P2: the low-temperature emittance is stated (verified in P4).
- P5: luminous flux.
- P6: the capacitance's share is stated.
- T1: `lamp_ripple` is a real check. Partly: CI still runs no transformed point, so `test_s46_ci.py` has no line point.
- I2: «Доля мощности источника, доставленная лампе».
- D1: the design's §3.2 and §10 rows are dated and marked superseded.

### I: languages (AGENTS.md §3 rule 13)

**I1. LD's English sentences in Russian texts the server sends.** Should-fix. [weakens]
- Three new Russian msgids keep «At 8 V, the lamp may burn out» in English, with a translation in parentheses: the
  check `lamp_rating`'s note and both refusal hints (c04 (a)).
- `README.ru.md`'s line section quotes four of LD's English sentences the same way (c04 (b)).
- Rule 13: «each text written in its own language throughout (no words of another language leaking in)».
- Fix: the Russian text gives the translation as the quotation («при 8 В лампа может перегореть», LD), with the
  original kept in the English text and the sources.
- The older «approx.» pattern (one new msgid repeats it) is the same case.

**I2. «заменить» in the English README.** Nit. [neutral]
- `README.md` (the line section: «the owner's choice of 2026-12-12, «заменить»») quotes the owner's Russian word in a
  user-facing English text. `bench.py`'s comment does the same in a developer text.
- Fix: «the owner's choice of 2026-12-12 (replace)». The Russian README may keep it.

**I3. Wording.** Nit. [neutral]
- In `README.ru.md`, «каждый из двух её проводов из двух проводов по 100 см» reads as a calque. Suggest «каждый из двух
  её проводов — два соединительных провода по 100 см».

**I4. Coverage.** [useful]
- All 67 new msgids have Russian entries.
- Apart from I1 and the names that stay as written (LD Didactic, PHYWE, Lab Doc), no other words of the other
  language were found (c04).
- The English and Russian line sections carry the same numbers: the only differences are the quotations' «8 V» /
  «6 V» repeated in their Russian glosses, and «3-D».

---

## Summary

| id | severity | tag | one line |
|---|---|---|---|
| P1 | error | [weakens] | burn-out only at 3695 K: 15 of 19 shown points run the 2.5 V bulb at 1.5–4 × its power; evaporation life 10 s – 5 h (LD's 1 : 4 at 8 V: ≈ 38 s), shown as steady and «working» |
| P2 | should-fix | [weakens] | shown/refused flips within the stated T_op 2300–2700 K (and the supply's tolerance); 1 : 4, 0 Ω, 8 V peaks 11.4 K under melting and burns out when switched on cold at the zero crossing (8.9 ms) |
| P3 | should-fix | [weakens] | LD's note agrees only qualitatively: both of LD's «bright» steps sit at 2.9–3.3 × rated power with 1–2 min lives |
| N1 | should-fix | [weakens] | runs bit-identical (fresh and after other points); a refusal burns in period 1 but runs 86 periods (1226 CPU-s) on the dead filament before raising |
| N2 | should-fix | [weakens] | `decay()` falls back to the fastest q when q is not measured: «steady» can pass on an underestimate |
| T1 | should-fix | [weakens] | refusals have no second method; the tests do not pin the refused set (3400 K test passes either way) |
| T2 | should-fix | [weakens] | `LINE_MAG_TOL` 1 % is 5.8 × the worst gap and compares U only; T_mean, T_max unchecked |
| V1 | should-fix | [weakens] | the glass's level saturates at 1 ×: the over-drive is invisible |
| D1 | should-fix | [weakens] | LD's pages not re-verifiable (certificate expired); two readings of the Lab Doc differ; 1.8 mΩ attributed to the wrong page? |
| I1 | should-fix | [weakens] | «At 8 V, the lamp may burn out» in English inside Russian messages and README |
| P5, N3, T3, V2, D2, I2, I3 | nit | [neutral] | coils' capacitance share 2.6·10⁻⁴; ripple form's undefined failure; direct check's quasi-static bias; refusal hint; `light` key; «заменить»; RU wording |
| P4, T4, D3, I4 | — | [useful] | the build reproduces its checks; R-S4c P2's numbers, the T_op sensitivity of U, the tap's leakage verified; R-S4c's fixes in place |

Counts: 1 error, 9 should-fix, 7 nits.

**Not checked.**
- No browser was run (V3).
- LD's pages were not re-read (D1).
- The 3-D field itself: only the tap's values against N² scaling.
- The evaporation estimate is illustrative: a straight, uniform filament with no hot spot, no lead cooling, and the
  10 % criterion. It gives an upper bound of the life and an order of magnitude, not a prediction.

CPU used by this review: about 1.6 CPU-h. Most of it is c02: three runs of a burnt-out point at about 20 CPU-min
each, and two such runs stopped early, when they were replaced by the traced ones.
