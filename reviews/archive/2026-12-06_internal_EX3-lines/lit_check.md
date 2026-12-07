# Literature check of r14's claims (part of the internal review EX3-lines, 2026-12-06)

Scope: the prior art, quotations and novelty wording of `visualizations/r14_long_circuit` (viz.py `VIZ`, README.md,
README.ru.md), of the design's notes after the implementation (`lfphys/sources/explore_EX3_electricity_2026-11-29_design.md`
§11, line 627 and lines 884–1032, the parts changed in 7eaa6d6) and of `STATUS.md` V55 (a), (e).

Method: every source below was fetched with a generic client name and no e-mail address or personal identifier, into a
fresh scratch folder outside the repository (not copied here: several sources forbid redistribution), converted with
`pdftotext` (HTML: tags stripped), and every quotation searched for in the text ("grep" below = found verbatim in the
downloaded text; "fetch" = read through a web fetch, not grepped). Metadata from Crossref, OpenAlex, the arXiv API and
the Zenodo API (search terms only).

## 1. Sources read

| source | identifier | how read | what it computes |
|---|---|---|---|
| Pejović, «Transmission Lines and Light Bulbs: a Case Study», slides, 2022-02-15 | doi 10.5281/zenodo.6087979 (file `transmission-lines-and-light-bulbs.pdf`, 65 MB) | full text, grep | lossless line by characteristics with a linear and a nonlinear 12 V 21 W lamp; then a **lossy line with a constant R′** (DC copper) by the frequency response and an FFT |
| Frei, «How Long Does It Take an Engineer to Turn on a Light Bulb?», COMSOL blog, 2022-01-05 | comsol.com/blogs/how-long-does-it-take-an-engineer-to-turn-on-a-light-bulb | HTML, grep | 3-D time domain, two 30 m wires as PEC boundaries, lumped port and lumped resistor |
| «bigcircuit» slides (Olsen; Abbott), linked from the 2021 video | ve42.co/bigcircuit → Google Slides export (PDF) | full text, grep | Olsen: common/differential split, the antenna mode by Landt & Miller's ~400 Ω; Abbott: the lossless line |
| Lenz, «The Cable to the Moon: Veritasium's Light Bulb Experiment in Low-Cost Miniature Form», 2025 | arXiv:2501.03896v1 | full text, grep | lossless coax miniature, measured |
| Veritasium video pages 2021-11-19 and 2022-05-05 | veritasium.com | HTML, grep | descriptions and credits only |
| Marin, «Transient properties of two parallel wires», SSN 173 (1973) | summa.unm.edu/notes/SSN/note173.pdf | full text (OCR quality poor), grep | **perfectly conducting** wires, step slice generators, the two modes |
| Latham & Lee, SSN 73 (1969), SSN 83 (1969), SSN 89 (1969); Marin, SSN 101 (1970) | summa.unm.edu/notes/SSN/note{73,83,89,101}.pdf | abstracts and searched passages, grep | the infinite cylindrical antenna in time; **SSN 83 and 101: with uniform resistive loading** |
| Silver, «Think Outside the Wire», ch. 4 of *Beyond Popular Science* (Open Book Publishers, 2026) | doi 10.11647/obp.0526.04 (CC BY-NC 4.0) | full text, grep | qualitative only |
| Lu & Litchfield, Microwave 1(1):3 (2025); IEEE JMMCT (2025); IEEE JMMCT (2026) | doi 10.3390/microwave1010003; 10.1109/jmmct.2025.3608139; 10.1109/jmmct.2026.3751247 | abstracts (OpenAlex) | wave propagation of DC on lines and coax; transmission-line theory and measurements |
| Fikani, TechRxiv preprints (2025-11-14, 2025-12-02, 2026-01-29) | doi 10.36227/techrxiv.176316063.39536116/v1, /v2; 10.36227/techrxiv.176784351.16682091/v2 | abstracts (Crossref) | the DC limit of TEM/quasi-TEM lines by the Laplace transform |
| MacIsaac, «The Big Misconception About Electricity (or how do circuits transport energy?)», Phys. Teach. 60(1), 80 (2022) | doi 10.1119/10.0009123 | metadata only (closed, one page) | a one-page column |
| Landt & Miller, IEEE TAP 24, 246–250 (1976); Wu & King, IEEE TAP 13, 369–373 (1965); Liu & Sengupta, IEEE TAP 22, 212–220 (1974); Richmond, IEEE TAP 27, 264–266 (1979); Chen, IEEE TAP 35, 562–573 (1987) | doi 10.1109/tap.1976.1141315; 10.1109/tap.1965.1138429; 10.1109/tap.1974.1140747; 10.1109/tap.1979.1142075; 10.1109/tap.1987.1144145 | metadata only (IEEE, closed) | titles below |

Not found: Liu & Chen, Springer LNEE (2024) (no hit in Crossref, OpenAlex or a web search under these terms); any
arXiv paper other than Lenz's (arXiv API, `all:Veritasium` and three abstract searches: one hit, Lenz). The HFSS
curves of the 2022 follow-up video exist only in the video (captions not fetched; no value taken).

## 2. Quotations

| where | quotation | result |
|---|---|---|
| design §5.1, l. 593 | «The misconception is that electrons carry potential energy around a complete conducting loop, transferring their energy to the load.» | grep: verbatim (video page) |
| design §5.1 | «Richard Abbott for running a real-life experiment to test the model» | grep: verbatim (the page has «Dr Richard Abbott …») |
| design §5.1 | Olsen: «the ratio of applied pulsed voltage to input current is approximately resistive and in the vicinity of 400 Ohms»; «The initial current would be approximately V divided by (2 Z0 +2R). Given that Z0 for open wire transmission lines is around 400 Ohms, the "transmission line" component of current would be smaller than the "antenna current."» | grep: verbatim (slides) |
| design §5.1 | Abbott: «the voltage across the bulb would instantly (practically speaking) go to half of the applied voltage»; «At t = 0, the bulb turns on to around 1/10th of the applied voltage»; «over ~20 years or so»; «the light comes on immediately at some intermediate value, and doesn't shut off» | grep: verbatim |
| viz.py l. 47, 540, 544; README | Lenz: «increases almost instantly from 0 to 1.5 V and remains at this value»; «increases from 1.5 V to approximately 2.5 V»; «at least 5 distinguishable voltage steps»; «the supply voltage collapses under load»; 2.27·10⁸ m/s; 88 ns; «Is it half a second, one second, two seconds, 1 m/c or none of the above» | grep: verbatim (line breaks only) |
| README.md l. 159 | Pejović: «not enough voltage to make the light» | grep: verbatim, a truncation of «not enough voltage to make the light bulb shine!» (slide «the start and the stop») |
| design l. 1012 | Pejović: «actually never! not 0.5 s, not 1 s, not 2 s, not 1cm . . . never!» | grep finds it, but **«1cm» is pdftotext's rendering of the stacked fraction 1m/c** (the slide's answer d), see L4 |
| design l. 1014, README l. 162 | Frei: «the bulb could turn on at 3.33 ns and then turn off some time later» | grep: verbatim; the preceding sentence: finite conductivity «would decrease the current at steady-state conditions, but would only have a quite small effect on the signal immediately after 3.33 ns» |
| thin_wires.py l. 34 | SSN 73: «the input admittance of an antenna with an excitation gap of zero width is infinite» | grep: verbatim |
| README l. 161, thin_wires.py l. 28 | Marin SSN 173: two parallel wires, the modes | confirmed: «Consider two perfectly conducting, parallel, thin wires with radii a and …»; both excitations (differential TEM and the common mode with «no TEM mode») |

## 3. What is published about the numbers r14 shows

- **Turn-on time.** Frei (PEC, COMSOL): «The answer of 3.33 nanoseconds (ns) is correct» for the first signal at the
  bulb; Pejović: the 1 m/c answer is «Some truth is there» but the lamp «never» shines with copper. r14: 3.67 ns at
  10⁻³ of the line theory with a 1.67 ns raised-cosine rise; consistent (r14 states the rise).
- **Finite conductivity in the first nanoseconds.** Frei: «only a quite small effect on the signal immediately after
  3.33 ns». r14: copper changes the first 53 ns by −0.34 %. Consistent [useful].
- **The line-theory start with copper.** Pejović's own set-up (d = 1.382 mm, D = 1 m, 12 V, lamp 0.5 Ω cold, R′ = 22.4
  mΩ/m for the pair, L′ = 2.91 µH/m, C′ = 3.82 pF/m) gives the lamp 3.44 mV at t = 0+, i.e. 6.88 mA; the same formula
  with r14's Z₀ 828.4 Ω and 1.8745 Ω gives 12/(2·828.4 + 1.87) = 7.235 mA, r14's line value. The two line-theory
  starts agree in form; Pejović's decay «in the order of 100 ms it would change from very small to very very small»
  is r14's line-theory curve (r14 adds Schelkunoff's frequency-dependent R, L; Pejović uses a constant R′).
  (Pejović's slides are internally inconsistent on the final value: 0.89 µV on one slide, 8.93 µV on another; r14
  takes no value from them.)
- **The antenna mode.** Olsen (slides): treats the two wires as one equivalent wire of the geometric mean radius √(aD)
  driven by V/2, V/I «approximately resistive and in the vicinity of 400 Ohms» (Landt & Miller 1976), and: «the
  current that propagates in both directions from the source decays slowly away from the source due to radiation …
  this component of current will not cause reflected waves from the ends because it will be too small at the ends due
  to this radiation "loss."» No time course, perfect conductors. r14 is the first time course found for the antenna
  mode on the actual two-wire geometry, with or without copper.
- **Antenna current on a lossy infinite wire (the mechanism of r14's hypothesis).** Not in any text about the thought
  experiment, but a classical topic of antenna theory that neither the world nor STATUS mentions: Latham & Lee, SSN 83
  (1969), «Radiation of an Infinite Cylindrical Antenna With Uniform Resistive Loading», abstract (grep): «the late time
  behavior of the radiation field is inversely proportional to the square of time, whereas, in the case of no loading,
  it varies in inverse proportion to the logarithm of time»; Marin, SSN 101 (1970), «Radiation From a Resistive Tubular
  Antenna Excited by a Step Voltage», the loading «uniform and independent of frequency»; Wu & King (1965), «The
  cylindrical antenna with nonreflecting resistive loading»; Liu & Sengupta (1974), «Transient radiation from a linear
  antenna with nonreflecting resistive loading»; Richmond (1979), «Admittance of infinitely long cylindrical wire and
  finite conductivity and magnetic-frill excitation». These are single wires, frequency-independent loading or the
  frequency domain, and they give radiated fields, not a lamp's current in a two-wire loop; they do not anticipate
  r14's numbers, but they are the prior art of the mechanism (see L1).
- **Lu & Litchfield, Fikani, MacIsaac, Silver**: transmission-line or DC-limit treatments, or qualitative columns;
  from their abstracts none treats the antenna mode or lossy wires in full wave [neutral]. A third Lu & Litchfield
  paper (IEEE JMMCT 2026, doi 10.1109/jmmct.2026.3751247, «Evidencing Electromagnetic Waves in Practical DC Circuits»)
  is missing from the integrator's «not read in full» list.

Verdict: the world's wording «claims no novelty» and `status: "hypothesis"` is honest. STATUS V55 (a)'s statement
«the antenna mode on lossy wires was not found in the texts read» is true of what was read, but the search did not
look at the antenna-theory literature on resistively loaded and finitely conducting infinite wires (1965–1987), which
is the nearest prior art of the mechanism; and the persistence of the antenna current on perfect wires is Olsen's own
remark (slides). What remains unpublished as far as found is the quantitative time course in the two-wire
light-second loop with copper's frequency-dependent impedance.

## 4. Findings (proposed for REVIEW.md)

**L1 (should-fix)** — prior art of the hypothesis incomplete. `STATUS.md:66` item (a) («the antenna mode on lossy wires
was not found in the texts read (the full-wave work read uses perfectly conducting wires)»), design `…_design.md:1014–1019`,
`visualizations/r14_long_circuit/viz.py:694–705` (`prior_art`), `README.md:152–167`, `README.ru.md:150–164`.
Evidence: §3, the resistively loaded infinite antenna (Latham & Lee SSN 83; Marin SSN 101; Wu & King 1965; Liu &
Sengupta 1974) and the finitely conducting infinite wire (Richmond 1979); Olsen's slides already state that the antenna
current persists and decays «slowly» by radiation. Fix: cite SSN 83 / SSN 101 (open, the same archive as SSN 73/89/173
already cited by `thin_wires`) and Richmond 1979 in `prior_art` and the READMEs; narrow STATUS (a) to «the time course of
the antenna mode in the two-wire light-second loop with copper's frequency-dependent impedance was not found»; read SSN 83
and 101 and compare the late-time behaviour of their loaded antenna with the common-mode admittance y_c of
`thin_wires` at a constant R′ (a second, independent check of the solver's common mode, which today has none in the lossy
case besides the FDTD's first 53 ns).

**L2 (should-fix)** — the closest full-wave prior art is not in the world's `prior_art`.
`visualizations/r14_long_circuit/viz.py:694–705`, `README.md:152`, `README.ru.md:150`. Veritasium's «How Electricity
Actually Works» (2022-05-05; «Thanks to Ansys for help with the simulations», «Richard Abbott from Caltech for all his
modeling»: grep on the video page) is in the design (§5.1) but not in the world's list, which names only the 2021 video.
Fix: add it with «numbers in the video only; none taken».

**L3 (nit)** — Pejović's set-up described as «the same loop». `README.md:158–159`, `README.ru.md:156–157` («та же
петля»). Pejović: d = 1.382 mm (1.5 mm²), a 12 V **21 W** lamp (0.5 Ω cold, 6.86 Ω hot), a constant R′ = 22.4 mΩ/m
(no skin-effect resistance; the slide «fine print: skin effect, complete here, "hollow conductor"» concerns L′ only),
the inversion by FFT. Fix: «the same geometry with 1.38 mm copper wires and a 21 W lamp, a constant DC resistance per
metre»; optionally a check in r14 against Pejović's 3.44 mV start with his parameters (the line module reproduces it
by construction, so it is a reproduction, not a second method).

**L4 (nit)** — misquotation through text extraction. `lfphys/sources/explore_EX3_electricity_2026-11-29_design.md:1012`:
«not 1cm . . .» — the slide has the stacked fraction 1m/c (the answer d of its own list; pdftotext renders it «1cm», as
on the slide «after 1cm ≈ 3.33 ns»). Fix: «not 1 m/c». (Also in the record of quotations if one exists for this check.)

**L5 (nit)** — Olsen's ~400 Ω compared with a different quantity. `…_design.md:627` (changed in this commit), `:994`,
`STATUS.md:66` item (e) («Olsen's ~400 Ω are the 9.9 mm grid wire's»). Olsen's number is Landt & Miller's approximate
V/I of the **common mode**, for one equivalent wire of radius √(aD) driven by V/2, for no particular wire radius; the
design compares it with the **source's** V/I at t = 0.5 m/c (384 Ω for the 9.9 mm grid wire, about 650 Ω for 1 mm),
which is the single fed wire's early antenna impedance before the other wire acts. The agreement 384 ≈ 400 is
coincidental, and «Olsen's ~400 Ω was the 9.9 mm wire» attributes to Olsen a radius he did not use. Fix: compare
Olsen's estimate with the computed common-mode V/2 ÷ I_c (from `thin_wires`' y_c, with √(aD) = 31.6 mm for 1 mm wires
1 m apart), or state that the two numbers are different quantities.

**L6 (nit)** — the «not read in full» list. `…_design.md:1016–1018`, `STATUS.md:66` (a): add Lu & Litchfield, IEEE JMMCT
2026 (doi 10.1109/jmmct.2026.3751247) and note that Liu & Chen (LNEE 2024) could not be identified (no bibliographic hit);
MacIsaac 2022 is a one-page column (Phys. Teach. 60(1), p. 80 only), so «not read in full» overstates what it might hold.

Status of the r14 literature claims per item: Lenz reproduction [useful] (quotes verbatim); Frei and Pejović citations
[useful] (verbatim; L3, L4 wording); «claims no novelty» [useful]; STATUS V55 (a) novelty wording [weakens] in scope
(L1); Olsen comparison [error in earlier] of attribution (L5).
