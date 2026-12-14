# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""C01 (review R-E4c): the engine's tungsten-evaporation data against the reviewer's own reading of the sources.

The reviewer's transcription below was read from the scan of Szwarc, Plante and Diamond, J. Res. NBS 69A, 417 (1965)
(nvlpubs.nist.gov/nistpubs/jres/69A/jresv69An5p417_A1b.pdf, sha256 7c1dc8b1…a2a8), rendered at 300 and 600 dpi,
not from the PDF's OCR text layer: table 2 (p. 419), table 3 (Zwikker) and table 4 (Langmuir) (p. 420), every
column as printed. The constants of their footnote 5 (p. 418): R = 8.3143 J/(mol K), A_r(W) = 183.85,
1 atm = 1 013 250 dyn/cm²; their sample area at temperature a = a0[1 + 2β(T − 300)], β = 6e-6 /K, a0 = 1.332 cm².

(a) the code's three tables row by row against the transcription (missing rows, differing digits);
(b) each printed row's deviation from the code's line (pressures for table 2, rates for tables 3 and 4), every row;
(c) table 2's printed pressures recomputed from its own weight losses, durations and area by eq. (1) (the
    Hertz-Knudsen-Langmuir relation in their units), and the code's rate against the same measured mass flux;
(d) the unit of table 3's rate column (printed «×10⁹») from its own pressure column, against table 4's;
(e) the line against Szwarc's own second-law least-squares line 7.790 − 44680/T and against CRC's equation after
    Alcock et al. (as Wikipedia's «Vapor pressures of the elements» prints it) over 2000–3695 K.

Run: SNAP=… ./drun.sh c01 python /rv/c01_sources.py
"""
import argparse
import math

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.parse_args()

import lfphys.core.data as D  # noqa: E402

# table 2: (T K, duration min, weight loss µg, P atm×10⁹)
T2 = ((2786, 5.0, 25.4, 5.42), (2773, 5.0, 24.5, 5.21), (2679, 20.0, 24.1, 1.26), (2574, 28.0, 6.8, 0.250),
      (2925, 5.0, 141, 30.8), (3034, 4.9, 434, 98.3), (2614, 45.0, 23.2, 0.534), (3068, 5.0, 881, 197),
      (2934, 5.0, 183, 40.0), (3183, 4.0, 1910, 542))
# table 3 (Zwikker): (T reported, T 1948 IPTS, rate as printed, P atm×10⁹)
T3 = ((2389, 2383, 0.000115, 0.00934), (2510, 2503, 0.00099, 0.0824), (2614, 2606, 0.00525, 0.446),
      (2637, 2628, 0.00621, 0.530), (2657, 2648, 0.00969, 0.829), (2759, 2749, 0.0427, 3.72),
      (2887, 2876, 0.293, 26.1), (2889, 2878, 0.275, 24.5), (3017, 3004, 1.28, 117), (3108, 3094, 3.47, 321),
      (3124, 3110, 3.82, 354), (3129, 3115, 4.69, 435), (3132, 3118, 4.69, 436), (3137, 3123, 4.95, 460))
# table 4 (Langmuir): (T reported, T 1948 IPTS, rate g cm⁻² s⁻¹ ×10⁶, P atm×10⁹), in the printed order
T4 = ((2518, 2511, 0.0020, 0.167), (2610, 2602, 0.0059, 0.501), (2913, 2901, 0.39, 34.9), (3300, 3283, 30.0, 2860),
      (2852, 2841, 0.151, 13.4), (2950, 2938, 0.52, 46.9), (2950, 2938, 0.59, 53.2), (3000, 2987, 1.01, 91.8),
      (3000, 2987, 1.14, 104), (3060, 3047, 1.73, 159), (3060, 3047, 2.33, 214), (3066, 3053, 1.84, 169),
      (3066, 3053, 2.45, 225))
R_S, AW_S, ATM_CGS = 8.3143e7, 183.85, 1.01325e6        # erg/(mol K), g/mol, dyn/cm² (their footnote 5)

print("== (a) the code's tables against the transcription")
code2 = list(D.TUNGSTEN_EVAP_SZWARC)
mine2 = [(t, p) for t, _, _, p in T2]
print(f"table 2: code {len(code2)} rows, printed {len(mine2)}; identical: {code2 == mine2}")
for name, code, mine in (("table 3 (Zwikker)", D.TUNGSTEN_EVAP_ZWIKKER, T3), ("table 4 (Langmuir)", D.TUNGSTEN_EVAP_LANGMUIR, T4)):
    pr = [(t, r) for _, t, r, _ in mine]
    print(f"{name}: code {len(code)} rows, printed {len(pr)}")
    left = list(code)
    for row in pr:
        if row in left:
            left.remove(row)
            continue
        same_T = [c for c in left if c[0] == row[0]]
        if same_T:
            print(f"  DIFFERS: printed {row}, code {same_T[0]}")
            left.remove(same_T[0])
        else:
            print(f"  MISSING in the code: printed {row}")
    for c in left:
        print(f"  in the code, not printed: {c}")

print("\n== (b) every printed row against the code's line")
dev = {}
for T, _, _, p9 in T2:
    r = D.tungsten_vapor_pressure(T) / (p9 * 1e-9 * 101325.0)
    dev.setdefault("table 2 (P)", []).append((T, 1 / r - 1))
for name, tab in (("table 3 (rate)", T3), ("table 4 (rate)", T4)):
    for _, T, m6, _ in tab:
        meas = m6 * 1e-5                                   # 10⁻⁶ g cm⁻² s⁻¹ = 10⁻⁵ kg m⁻² s⁻¹ (see (d))
        dev.setdefault(name, []).append((T, meas / D.tungsten_evaporation_rate(T) - 1))
for name, rows in dev.items():
    print(f"{name}: measured/line − 1 from {min(d for _, d in rows):+.3f} to {max(d for _, d in rows):+.3f}")
    print("   " + ", ".join(f"{T}: {d:+.3f}" for T, d in rows))
lo = min(d for k in ("table 3 (rate)", "table 4 (rate)") for _, d in dev[k] if True)
hi = max(d for k in ("table 3 (rate)", "table 4 (rate)") for _, d in dev[k])
print(f"1927 rates, all printed rows: {lo:+.3f} … {hi:+.3f}  (the code's stated band: −0.44 … +0.14)")
hi12 = max(d for k in ("table 3 (rate)", "table 4 (rate)") for T, d in dev[k] if T != 3283)
print(f"1927 rates without the 3283 K row: … {hi12:+.3f}")
# the test computes line/measured − 1, the inverse ratio: report it in that convention too
inv = [D.tungsten_evaporation_rate(T) / (m6 * 1e-5) - 1 for tab in (T3, T4) for _, T, m6, _ in tab]
print(f"in the test's convention (line/measured − 1): {min(inv):+.3f} … {max(inv):+.3f}; "
      f"3283 K row: {D.tungsten_evaporation_rate(3283) / 30.0e-5 - 1:+.3f}")
print(f"table 2 in the test's convention (line/measured − 1): "
      f"{min(D.tungsten_vapor_pressure(T) / (p * 1e-9 * 101325) - 1 for T, _, _, p in T2):+.3f} … "
      f"{max(D.tungsten_vapor_pressure(T) / (p * 1e-9 * 101325) - 1 for T, _, _, p in T2):+.3f}")

print("\n== (c) table 2's pressures from its weight losses by eq. (1), P = m/(a t)·(2πRT/M)^½")
worst_p = worst_m = 0.0
for T, tmin, ug, p9 in T2:
    a = 1.332 * (1 + 2 * 6e-6 * (T - 300))
    flux = ug * 1e-6 / (a * tmin * 60.0)                   # g cm⁻² s⁻¹
    P = flux * math.sqrt(2 * math.pi * R_S * T / AW_S) / ATM_CGS * 1e9
    code_flux = D.tungsten_evaporation_rate(T) * 0.1       # kg m⁻² s⁻¹ → g cm⁻² s⁻¹
    line_P = D.tungsten_vapor_pressure(T) / 101325.0 * 1e9
    worst_p = max(worst_p, abs(P / p9 - 1))
    # the code's rate against the measured flux, compared as pressures (the code's P↔rate conversion checked):
    conv = code_flux * math.sqrt(2 * math.pi * R_S * T / AW_S) / ATM_CGS * 1e9 / line_P - 1
    worst_m = max(worst_m, abs(conv))
    print(f"  {T} K: P from the weight loss {P:8.4g} printed {p9:8.4g} ({P / p9 - 1:+.4f}); measured flux "
          f"{flux:.4g} g/cm²/s, the code's rate {code_flux:.4g} ({flux / code_flux - 1:+.3f})")
print(f"printed P reproduced from the weight losses to {worst_p:.2e} (rounding of the printed digits); the code's "
      f"rate turned back into a pressure with the source's constants: {worst_m:.1e} (only R, M, 183.84/183.85)")

print("\n== (d) table 3's rate unit: P/rate (atm×10⁹ per printed unit) / √T, against table 4's")
for name, tab in (("table 3", T3), ("table 4", T4)):
    k = [p / r / math.sqrt(T) for _, T, r, p in tab]
    print(f"  {name}: {min(k):.3f} … {max(k):.3f}")
k_cgs = math.sqrt(2 * math.pi * R_S / AW_S) / ATM_CGS * 1e9 * 1e-6
print(f"  eq. (1) with the rate in 10⁻⁶ g cm⁻² s⁻¹: {k_cgs:.3f}  → table 3's «×10⁹» header is a misprint for ×10⁶")
print("  (a 10⁻⁹ unit would put Zwikker's rates 1000 × below the line, against its own printed pressures)")

print("\n== (e) the line against Szwarc's second-law line and CRC/Alcock (Pa), extrapolations marked")
print("    T K   line Pa      2nd-law/line  CRC/line")
for T in (2000, 2200, 2350, 2574, 2800, 3000, 3183, 3283, 3400, 3500, 3600, 3695):
    p = D.tungsten_vapor_pressure(T)
    p2 = 101325 * 10 ** (7.790 - 44680 / T)
    crc = 10 ** (7.951 - 44094 / T + 1.3677 * math.log10(T))
    note = "" if 2574 <= T <= 3183 else ("  (Szwarc extrapolated)" if T > 2350 else "  (Szwarc extrapolated; CRC in range)")
    print(f"  {T:5d}  {p:11.4e}   {p2 / p:6.3f}       {crc / p:6.3f}{note}")
print("Note: the code's validity says CRC lies «30 % lower near the melting point»; the ratio above is CRC/line.")
