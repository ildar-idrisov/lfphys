# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Response to review R-a (AB4-S11), finding S11-13: every value of the data dictionaries that
``lfphys/tests/test_newton_launch.py`` now asserts whole (EARTH_NASA, MOON_NASA, JPL_ASTRO, SATELLITE_GM_JPL,
PLANET_GM_JPL, MEAN_ELEMENTS_JPL, JUPITER_NASA, GALILEAN_NASA) against the text of the NASA and JPL pages as downloaded
on 2026-12-19 (the sha256 prefixes quoted in ``core/data.py``): the printed token is looked for in the lines following
the row's label (the pages' tables are split one cell per line), and the dictionary's value must equal the printed
number times the stated unit. The pages are not in the repository: pass their folder (text extractions named as the
URLs, ``<host>_<path>.txt``).

Usage (Docker, the repository at /lf):  python data_vs_pages.py --pages <folder of the page texts>"""
import argparse
import math
import re
from pathlib import Path

from lfphys.core import data as D

PAGES = {"earth": "nssdc.gsfc.nasa.gov_planetary_factsheet_earthfact.html.txt",
         "moon": "nssdc.gsfc.nasa.gov_planetary_factsheet_moonfact.html.txt",
         "jupiter": "nssdc.gsfc.nasa.gov_planetary_factsheet_jupiterfact.html.txt",
         "jsat": "nssdc.gsfc.nasa.gov_planetary_factsheet_joviansatfact.html.txt",
         "astro": "ssd.jpl.nasa.gov_astro_par.html.txt", "phys": "ssd.jpl.nasa.gov_sats_phys_par_.txt",
         "elem": "ssd.jpl.nasa.gov_sats_elem_.txt"}

# (dictionary, key or (key, index), page, the row's label (regex), the printed token, the unit factor)
E, M = "EARTH_NASA", "MOON_NASA"
ROWS = [
    (E, "mass", "earth", r"^Mass \(1024 kg\)", "5.9722", 1e24),
    (E, "radius_equatorial", "earth", r"^Equatorial radius \(km\)", "6378.137", 1e3),
    (E, "radius_polar", "earth", r"^Polar radius \(km\)", "6356.752", 1e3),
    (E, "radius_mean", "earth", r"^Volumetric mean radius \(km\)", "6371.000", 1e3),
    (E, "flattening", "earth", r"^Ellipticity \(Flattening\)", "0.003353", 1.0),
    (E, "g_mean", "earth", r"^Surface gravity \(mean\)", "9.820", 1.0),
    (E, "g_equator", "earth", r"^Surface acceleration \(eq\)", "9.780", 1.0),
    (E, "g_pole", "earth", r"^Surface acceleration \(pole\)", "9.832", 1.0),
    (E, "escape_speed", "earth", r"^Escape velocity \(km/s\)", "11.186", 1e3),
    (E, "gm", "earth", r"^GM \(x 106 km3/s2\)", "0.39860", 1e15),
    (E, "topographic_range", "earth", r"^Topographic range \(km\)", "20.4", 1e3),
    (E, "j2", "earth", r"^J2 \(x 10-6\)", "1082.63", 1e-6),
    (E, "sidereal_rotation_h", "earth", r"^Sidereal rotation period \(hrs\)", "23.9345", 1.0),
    (E, "day_h", "earth", r"^Length of day \(hrs\)", "24.0000", 1.0),
    (E, "sidereal_year_d", "earth", r"^Sidereal orbit period \(days\)", "365.256", 1.0),
    (E, "air_surface_pressure", "earth", r"Surface pressure:", "1014", 1e2),
    (E, "air_surface_density", "earth", r"Surface density:", "1.217", 1.0),
    (E, "air_scale_height", "earth", r"Scale height:", "8.5", 1e3),
    (M, "mass", "moon", r"^Mass \(1024 kg\)", "0.07346", 1e24),
    (M, "earth_mass_column", "moon", r"^Mass \(1024 kg\)", "5.9724", 1e24),
    (M, "radius_equatorial", "moon", r"^Equatorial radius \(km\)", "1738.1", 1e3),
    (M, "radius_polar", "moon", r"^Polar radius \(km\)", "1736.0", 1e3),
    (M, "radius_mean", "moon", r"^Volumetric mean radius \(km\)", "1737.4", 1e3),
    (M, "g_surface", "moon", r"^Surface gravity \(m/s2\)", "1.62", 1.0),
    (M, "escape_speed", "moon", r"^Escape velocity \(km/s\)", "2.38", 1e3),
    (M, "gm", "moon", r"^GM \(x 106 km3/s2\)", "0.00490", 1e15),
    (M, "semi_major_axis", "moon", r"^Semimajor axis \(106 km\)", "0.3844", 1e9),
    (M, "perigee", "moon", r"^Perigee \(106 km\)", "0.3633", 1e9),
    (M, "apogee", "moon", r"^Apogee \(106 km\)", "0.4055", 1e9),
    (M, "revolution_period_d", "moon", r"^Revolution period \(days\)", "27.3217", 1.0),
    (M, "synodic_period_d", "moon", r"^Synodic period \(days\)", "29.53", 1.0),
    (M, "mean_orbital_speed", "moon", r"^Mean orbital velocity \(km/s\)", "1.022", 1e3),
    (M, "inclination_ecliptic_deg", "moon", r"^Inclination to ecliptic \(deg\)", "5.145", 1.0),
    (M, "eccentricity", "moon", r"^Orbit eccentricity", "0.0549", 1.0),
    (M, ("distance_range", 0), "moon", r"roughly ranges from", "357,000", 1e3),
    (M, ("distance_range", 1), "moon", r"roughly ranges from", "407,000", 1e3),
    ("JPL_ASTRO", "mean_sidereal_day", "astro", r"mean sidereal day", "86164.09054", 1.0),
    ("JPL_ASTRO", "G", "astro", r"Newtonian constant of gravitation", "6.67430", 1e-11),
    ("JPL_ASTRO", "gm_earth", "astro", r"^ ?Earth \|", "398600.435507", 1e9),
    ("JPL_ASTRO", "gm_moon", "astro", r"^ ?Moon \|", "4902.800118", 1e9),
    ("JPL_ASTRO", "gm_jupiter_system", "astro", r"Jupiter system", "126712764.100000", 1e9),
    ("JUPITER_NASA", "mass", "jupiter", r"Mass \(1024 kg\)", "1,898.13", 1e24),
    ("JUPITER_NASA", "radius_equatorial", "jupiter", r"Equatorial radius \(1 bar level\)", "71,492", 1e3),
    ("JUPITER_NASA", "radius_polar", "jupiter", r"Polar radius \(km\)", "66,854", 1e3),
    ("JUPITER_NASA", "radius_mean", "jupiter", r"Volumetric mean radius \(km\)", "69,911", 1e3),
    ("JUPITER_NASA", "gm", "jupiter", r"GM \(x 106 km3/s2\)", "126.687", 1e15),
    ("JUPITER_NASA", "j2", "jupiter", r"J2 \(x 10-6\)", "14,736", 1e-6),
    ("JUPITER_NASA", "sidereal_rotation_h", "jupiter", r"Sidereal rotation period \(hrs\)", "9.9250*", 1.0),
]
for body, gm, sgm, rad, srad in (("Moon", "4902.800", "0.001", "1737.4", "0.1"),
                                 ("Io", "5959.91547", "0.00135", "1821.49", "0.50"),
                                 ("Europa", "3202.71210", "0.00181", "1560.80", "0.30"),
                                 ("Ganymede", "9887.83275", "0.00247", "2631.20", "1.70"),
                                 ("Callisto", "7179.28340", "0.00324", "2410.30", "1.50")):
    for i, (tok, f) in enumerate(((gm, 1e9), (sgm, 1e9), (rad, 1e3), (srad, 1e3))):
        ROWS.append(("SATELLITE_GM_JPL", (body, i), "phys", rf"^ ?{body} \|", tok, f))
for planet, gm, sgm in (("Earth", "398600.436", "0.001"), ("Jupiter", "126686531.9", "0.42")):
    for i, tok in enumerate((gm, sgm)):
        ROWS.append(("PLANET_GM_JPL", (planet, i), "phys", rf"^ ?{planet} \|", tok, 1e9))
EL = {"Io": ("421800.", "0.004", "49.1", "330.9", "0.0", "0.0", "1.762732", "1.333", "0.000"),
      "Europa": ("671100.", "0.009", "45.0", "345.4", "0.5", "184.0", "3.525463", "1.394", "30.202"),
      "Ganymede": ("1070400.", "0.001", "198.3", "324.8", "0.2", "58.5", "7.155588", "68.301", "137.812"),
      "Callisto": ("1882700.", "0.007", "43.8", "87.4", "0.3", "309.1", "16.690440", "277.921", "577.264"),
      "Moon": ("384400.", "0.0554", "318.15", "135.27", "5.16", "125.08", "27.322", "5.997", "18.600")}
KEYS = ("a", "e", "omega", "M", "i", "node", "P_d", "P_apsis_yr", "P_node_yr")
#: the cell's position in a table row, counted from the row's label (the label's own cells first): JPL's mean elements
#: «name | id | ephemeris | frame | epoch | a | e | ω | M | i | node | P | Papsis | Pnode», NASA's Galilean satellites
#: «name (numeral) | mass | radius | …» and «name (numeral) | a | a (Rj) | period | rotation | i | e»
POS = {}
for body, toks in EL.items():
    for j, (k, tok) in enumerate(zip(KEYS, toks)):
        ROWS.append(("MEAN_ELEMENTS_JPL", (body, k), "elem", rf"^ ?{body} \|", tok, 1e3 if k == "a" else 1.0))
        POS[("MEAN_ELEMENTS_JPL", (body, k))] = 5 + j
    eph, fr = ("DE405/LE405", "ecliptic") if body == "Moon" else ("JUP365", "Laplace")
    ROWS.append(("MEAN_ELEMENTS_JPL", (body, "ephemeris"), "elem", rf"^ ?{body} \|", eph, None))
    ROWS.append(("MEAN_ELEMENTS_JPL", (body, "frame"), "elem", rf"^ ?{body} \|", fr, None))
    POS[("MEAN_ELEMENTS_JPL", (body, "ephemeris"))], POS[("MEAN_ELEMENTS_JPL", (body, "frame"))] = 2, 3
GN = {"Io": ("893.2", "1821.5", "421.8", "1.769138", "0.04", "0.004"),
      "Europa": ("480.0", "1560.8", "671.1", "3.551181", "0.47", "0.009"),
      "Ganymede": ("1481.9", "2631.2", "1070.4", "7.154553", "0.18", "0.001"),
      "Callisto": ("1075.9", "2410.3", "1882.7", "16.689017", "0.19", "0.007")}
for body, toks in GN.items():
    for k, tok, f in zip(("mass", "radius", "a", "period_d", "i", "e"), toks, (1e20, 1e3, 1e6, 1.0, 1.0, 1.0)):
        ROWS.append(("GALILEAN_NASA", (body, k), "jsat", rf"^ *{body} \(", tok, f))
        POS[("GALILEAN_NASA", (body, k))] = {"mass": 2, "radius": 3, "a": 2, "period_d": 4, "i": 6, "e": 7}[k]


def value_of(dname, key):
    d = getattr(D, dname)
    if isinstance(key, tuple):
        a, b = key
        return d[a][b]
    return d[key]


def found(lines, label, tok, window=40, pos=None):
    """The token as a whole cell in the lines after any line matching the label (the label's own line included); with
    ``pos``, exactly at that cell of the row (the cells counted from the label's line)."""
    rx = re.compile(label.replace("^", r"^\s*") if label.startswith("^") else label)
    for i, ln in enumerate(lines):
        if rx.search(ln) and pos is not None:
            cells = [c.lstrip("±") for x in lines[i:i + window] for c in re.split(r"[\s|]+", x) if c]
            if len(cells) > pos and cells[pos] == tok:
                return True
        elif rx.search(ln):
            for ln2 in lines[i:i + window]:
                cells = [c.lstrip("±") for c in re.split(r"[\s|]+", ln2) if c]
                if tok in cells:
                    return True
    return False


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pages", required=True, help="the folder of the pages' text extractions")
    a = ap.parse_args()
    text = {k: Path(a.pages, v).read_text(encoding="utf-8", errors="replace").replace("\xa0", " ").splitlines()
            for k, v in PAGES.items()}
    bad, n = [], 0
    covered = {}
    for dname, key, page, label, tok, unit in ROWS:
        n += 1
        v = value_of(dname, key)
        ok_page = found(text[page], label, tok, pos=POS.get((dname, key)))
        if unit is None:
            ok_val = v == tok
        else:
            x = float(tok.replace(",", "").rstrip("*")) * unit
            ok_val = math.isclose(v, x, rel_tol=1e-14, abs_tol=0.0)
        covered.setdefault(dname, set()).add(key if not isinstance(key, tuple) else key)
        if not (ok_page and ok_val):
            bad.append((dname, key, tok, ok_page, ok_val, v))
    # every key of every dictionary covered (the whole dictionaries the test asserts)
    missing = []
    for dname, keys in covered.items():
        d = getattr(D, dname)
        for k, val in d.items():
            if isinstance(val, dict):
                missing += [(dname, (k, kk)) for kk in val if (k, kk) not in keys]
            elif isinstance(val, tuple) and dname != "MOON_NASA":
                missing += [(dname, (k, i)) for i in range(len(val)) if (k, i) not in keys]
            elif isinstance(val, tuple):
                missing += [(dname, (k, i)) for i in range(len(val)) if (k, i) not in keys]
            elif k not in keys:
                missing.append((dname, k))
    print(f"{n} values compared with the pages; {len(bad)} mismatches; {len(missing)} keys not covered")
    # negative controls: each printed token with its last digit changed must not be found after its label (else the
    # window is too wide to tell that value); the tokens without digits (ephemeris, frame) are not perturbed
    fp = []
    for dname, key, page, label, tok, unit in ROWS:
        i = max((j for j, c in enumerate(tok) if c.isdigit()), default=None)
        if i is None:
            continue
        alt = tok[:i] + str((int(tok[i]) + 1) % 10) + tok[i + 1:]
        if found(text[page], label, alt, pos=POS.get((dname, key))):
            fp.append((dname, key, alt))
    print(f"negative controls: {len(fp)} of the perturbed tokens found after their label (the check cannot tell those)")
    for x in fp:
        print("  CONTROL FOUND", x)
    for b in bad:
        print("  MISMATCH", b)
    for m in missing:
        print("  NOT COVERED", m)


if __name__ == "__main__":
    main()
