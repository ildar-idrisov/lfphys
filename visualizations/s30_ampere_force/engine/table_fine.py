# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""What S30's benches take from their fields, solved once more on a finer grid: written by ``engine/tables.py --fine`` (do not
edit). The tests hold the stored tables against it; two grids of one solver show their difference, not a bound on the error."""
FINE = {
    "grid": {"h": 0.0008, "h_edge": 0.0004, "growth": 1.1, "box": 0.5},
    "yokes": {
        "2x40": {"B0": 63.3471, "wire": [2.78345, 2.62641, 2.15196], "loop20": [1.22754, 1.12234, 0.709335], "loop10": [0.628805, 0.551557, 0.326301]},
        "2x25": {"B0": 62.8479, "wire": [2.06815, 2.03205, 1.88166], "loop20": [1.15065, 1.09454, 0.752149], "loop10": [0.614986, 0.545288, 0.329581]},
        "1x40": {"B0": 28.2043, "wire": [1.30671, 1.24842, 1.06598], "loop20": [0.543907, 0.498438, 0.319029], "loop10": [0.279575, 0.245469, 0.145573], "coil": [0.38517, 0.151691]},
        "1x25": {"B0": 27.7529, "wire": [0.999539, 0.983276, 0.909797], "loop20": [0.512105, 0.482802, 0.332191], "loop10": [0.271935, 0.24084, 0.14545], "coil": [0.278465, 0.135251]},
    },
    "swing": {
        "50": [6.80879, 4.52593, 1.0132],
        "20": [3.55897, 3.52209, 3.08749],
    },
}
