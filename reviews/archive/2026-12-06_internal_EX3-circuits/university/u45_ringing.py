"""Every built 'soft' point's steady-state period (header merged with the atlas's base, as the player does): the off
synchronous rectifier's peak drain voltage (BSC026N08NS5: V_DS rating 80 V), the primary current's ripple during the
power transfer and its frequency, the current at the two lagging and the two leading turn-offs of the period (both
halves), and the textbook PSFB value (i_choke,max/n + i_m,peak)."""
import contextlib, io, sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, "/lf/reviews/archive/2026-12-06_internal_EX3-circuits/university")
with contextlib.redirect_stdout(io.StringIO()):
    from u45_soft_table import atlas, ROOT
from lfviz import headless

man, pts = atlas("soft")
folder = ROOT / "atlas" / "soft"
base = [(m, b) for m, b in headless.read_stream((folder / man["base"]["file"]).read_bytes()) if m["type"] == "header"][0]
n = 22.0
print("bridge     load | shift_us | peak v_s1 v_s2 (V) | i_p ripple pp (A) f (MHz) | i_p at A-off(T/2) B-off(T, last sample) | at D-off(sh) C-off(sh+T/2) | textbook")
for br in ("cfd7_lr", "p7_lr", "cfd7_none"):
    for L in (10, 24, 40, 58, 75, 89, 100):
        msgs = pts[(L, br)]
        if msgs is None:
            continue
        h = [(m, b) for m, b in msgs if m["type"] == "header"][0]
        m, b = headless.merge_header(base, h) if h[0].get("$delta") else h
        arr = np.asarray(b["period"], float).reshape(-1, 7)
        t, va, vc, ip, ich, vs1, vs2 = arr.T
        T = m["psfb"]["period"]; sh = m["psfb"]["shift"]
        at = lambda x, tt: float(np.interp(tt % T, t, x))
        sel = (t > 0.3e-6) & (t < sh - 0.2e-6)
        x = ip[sel] - np.polyval(np.polyfit(t[sel], ip[sel], 1), t[sel])
        f = np.fft.rfftfreq(x.size, t[1] - t[0]); X = np.abs(np.fft.rfft(x * np.hanning(x.size)))
        im = 400 * sh / (2 * 2.1e-3)
        print(f"{br:9s} {L:4d} | {sh*1e6:.4f} | {vs1.max():6.1f} {vs2.max():6.1f} | {np.ptp(x):6.3f} {f[np.argmax(X[1:])+1]/1e6:6.2f} |"
              f" {at(ip, T/2):+6.3f} {at(ip, T - 1e-15) if False else float(ip[-1]):+6.3f} | {at(ip, sh):+6.3f} {at(ip, sh + T/2):+6.3f} | {ich.max()/n + im:6.3f}")
