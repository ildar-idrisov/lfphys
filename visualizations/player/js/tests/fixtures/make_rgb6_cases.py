# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Write rgb6_cases.json: images quantised by ``lfviz.headless.quantize_image`` (EX3 F-L3: ``rgb6`` and ``rgb6sqrt``, 6
bits per value, one byte each) with the float32 values ``lfviz.protocol.dequantize`` gives (their bit patterns), so that
axis.test.mjs checks that the player's decoder (api.js, unchanged) reads them bit for bit as Python does, and that they
are the 6-bit levels. Each case: {case, enc, shape, codes, q, bits}. Run from the repository root in Docker:
    docker run --rm --memory=2g -v "$PWD":/lf -w /lf \
        -e PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys lfphys-viz \
        python3 visualizations/player/js/tests/fixtures/make_rgb6_cases.py
"""

import json
from pathlib import Path

import numpy as np

from lfviz import headless, protocol

rng = np.random.default_rng(20261129)
y, x = np.mgrid[0:12, 0:10]
spot = np.exp(-((x - 4.5) ** 2 + (y - 6.0) ** 2) / 6.0)[:, :, None] * np.array([1.0, 0.3, 0.05])
IMAGES = {
    "uniform noise": rng.uniform(0.2, 7.5, (6, 5, 3)),
    "a spot (mW/mm²)": 39.7 * spot,
    "a dim spot": 1.3e-4 * spot,
    "negative and positive": rng.normal(0.0, 2.0, (4, 4, 3)),
    "constant": np.full((3, 3, 3), 2.5),
}
cases = []
for name, img in IMAGES.items():
    for enc in ("rgb6", "rgb6sqrt"):
        q = headless.quantize_image(img, enc)
        dec = protocol.dequantize(q.codes, "u1", q.q)
        cases.append({"case": f"{name} {enc}", "enc": enc, "shape": list(img.shape), "codes": q.codes.ravel().tolist(),
                      "q": protocol.clean(q.q), "span": q.span,
                      "bits": [f"{v:08x}" for v in dec.ravel().view(np.uint32).tolist()]})
out = Path(__file__).with_name("rgb6_cases.json")
out.write_text(json.dumps(cases, separators=(",", ":")) + "\n", encoding="utf-8")
print(f"{len(cases)} cases -> {out}")
