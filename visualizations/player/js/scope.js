// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// The circuit worlds' oscilloscope (EX3 step F-S; design lfphys/sources/explore_EX3_electricity_2026-11-29_design.md
// §6): two to four channels of the computed probe voltages (or currents), drawn on a screen of 10 × 8 divisions with
// the world's own time/div and V/div (no autoscale: a scale never jumps between points), the probe's ratio named; the
// samples arrive with the run (the world's `scope` messages) and are drawn up to the moment shown, the time bar's
// moment marked by the cursor line with each channel's computed sample at it (the last sample at or before it: never
// interpolated), two cursors A and B (a tap or a click places the nearer one; «Clear cursors») with Δt, 1/Δt and each
// channel's ΔV between the samples at them. A screen that holds more samples than pixels draws each pixel column's
// least and greatest sample (a peak detector: a 100 ns spike on a 20 ms screen is never lost); a value beyond the
// screen is drawn at its edge, the channel's label marked ▲ or ▼, its reading exact.
//
// Drawing only: the scope's input impedance is part of the circuit the world computed; every number is the run's.
//
//   createScope({channels: [{id, label? (a designator: «CH1», drawn as written), unit?: "V", perDiv, offsetDiv?: 0, probe?: "10:1", color?}, …],
//                timeDiv (s), t0?: 0, mode?: "sweep" | "fixed", title?, dt?})
//     .push(rows, ncols?)  rows: t, then one value per channel in the channels' order (a flat typed array); with dt (the
//                          world's sample step, s) each t is put back on its grid, round(t/dt)·dt: a time column
//                          quantised for size (u16) is no longer on it, and «the sample at or before a moment» must be
//                          the frame's own (EX3 step I; S32's view did it itself, W32 docs §2 (b))
//     .render(tNow)  .reset()  .setCursors([ta, tb] | null)  .info()
import { t } from "./i18n.js";
import { el, fill, fmt, fresh2d, time } from "./ui.js";
import { designator, siText } from "./schematic.js";

export const DIV_X = 10, DIV_Y = 8;
export const COLORS = ["#f5d90a", "#3bc9db", "#f06595", "#69db7c"];  // CH1 … CH4, on the scope's dark screen in both themes

// whether a scale is on the 1–2–5 sequence of a scope's knobs (the world may choose another; this is for its tests)
export function step125(x) {
  if (!(x > 0)) return false;
  const e = Math.floor(Math.log10(x) + 1e-9), m = x / 10 ** e;
  return [1, 2, 5, 10].some((s) => Math.abs(m - s) < 1e-9 * s);
}

// «2 V/div», «500 ms/div» in the viewer's language
export function divText(perDiv, unit) {
  const v = unit === "s" ? time(perDiv, 3) : siText(perDiv, unit || "V");
  return t("{value}/div", { value: v });
}

// the time window shown: «fixed» [t0, t0 + span]; «sweep» the screen (t0 + k·span …) that holds tNow (a moment on a
// screen's end stays on that screen)
export function sweepWindow(tNow, t0, span, mode = "sweep") {
  if (mode === "fixed" || !(tNow > t0)) return [t0, t0 + span];
  const k = Math.max(0, Math.ceil((tNow - t0) / span - 1e-9) - 1);
  return [t0 + k * span, t0 + (k + 1) * span];
}

// the index of the last sample at or before tt (−1: none); ts increasing
export function sampleIndexAt(ts, tt, n = ts.length) {
  if (!n || !(tt >= ts[0] - 1e-12 * Math.abs(ts[0] || 1))) return -1;
  let lo = 0, hi = n - 1;
  const lim = tt + 1e-12 * Math.max(1, Math.abs(tt));
  if (ts[hi] <= lim) return hi;
  while (hi - lo > 1) { const m = (lo + hi) >> 1; if (ts[m] <= lim) lo = m; else hi = m; }
  return lo;
}

// one column per pixel over [a, b], samples up to tMax: each column's first, least, greatest and last value (a peak
// detector that is exact for samples sparser than the pixels)
export function columns(ts, ys, a, b, npx, tMax = Infinity, n = ts.length) {
  const first = new Float64Array(npx).fill(NaN), last = new Float64Array(npx).fill(NaN);
  const lo = new Float64Array(npx).fill(Infinity), hi = new Float64Array(npx).fill(-Infinity), count = new Uint32Array(npx);
  const end = Math.min(b, tMax), span = b - a;
  let i = Math.max(0, sampleIndexAt(ts, a, n));
  if (i < n && ts[i] < a) i++;
  for (; i < n && ts[i] <= end + 1e-12 * Math.max(1, Math.abs(end)); i++) {
    const c = Math.min(npx - 1, Math.max(0, Math.floor(((ts[i] - a) / span) * npx))), y = ys[i];
    if (!Number.isFinite(y)) continue;
    if (!count[c]) first[c] = y;
    last[c] = y; count[c]++;
    if (y < lo[c]) lo[c] = y;
    if (y > hi[c]) hi[c] = y;
  }
  return { first, last, lo, hi, count };
}

// a time put back on its sample grid of step dt (a quantised time column; the step's own float rounding kept: k·dt)
export const onGrid = (tt, dt) => Math.round(tt / dt) * dt;

// a value's height on the screen (px from the top) for a channel's V/div and offset (divisions), H the screen's height
export function yOf(v, perDiv, offsetDiv, H) { return H / 2 - (v / perDiv + (offsetDiv || 0)) * (H / DIV_Y); }

export function createScope({ channels = [], timeDiv = 1e-3, t0 = 0, mode = "sweep", title = null, dt = 0 } = {}) {
  const chs = channels.map((c, k) => ({ unit: "V", offsetDiv: 0, color: COLORS[k % 4], ...c }));
  const cv = el("canvas", { class: "scope-canvas", role: "img", "aria-label": t(title || "Oscilloscope") });  // i18n-msgids: "Oscilloscope"
  const reads = el("div", { class: "scope-readout mono", "aria-live": "polite", style: { fontSize: "12px", lineHeight: "1.35" } });
  const clear = el("button", { class: "scope-clear", type: "button", hidden: true, style: { fontSize: "12px" } }, t("Clear cursors"));
  const root = el("div", { class: "scope", style: { display: "flex", flexDirection: "column", minHeight: "0", flex: "1 1 auto" } },
    el("div", { class: "canvas-wrap", style: { flex: "1 1 auto", minHeight: "110px" } }, cv),
    el("div", { style: { display: "flex", gap: "8px", alignItems: "flex-start", flexWrap: "wrap" } }, reads, clear));
  let T = new Float64Array(1024), Y = chs.map(() => new Float64Array(1024)), n = 0, tNow = 0, cur = null, info = null, geo = null;
  // samples that came as float32 (a Float32Array: u45's traces): their times are known to float32 only, so the moment is
  // compared with them at that precision (0.0005 is 0.00050000002 in float32: the frame's own sample was read as after
  // the moment, and the cursor showed the one before; EX3 step I)
  let f32 = false;
  const atPrec = (tt) => (f32 && typeof tt === "number" ? Math.fround(tt) : tt);
  const ro = new ResizeObserver(() => render(tNow));   // released by destroy() (review EX3-circuits S9)
  ro.observe(cv);

  function push(rows, ncols = chs.length + 1) {
    if (rows instanceof Float32Array) f32 = true;
    const m = Math.floor(rows.length / ncols);
    if (n + m > T.length) {
      const size = Math.max(2 * T.length, n + m), grow = (a) => { const b = new Float64Array(size); b.set(a.subarray(0, n)); return b; };
      T = grow(T); Y = Y.map(grow);
    }
    for (let r = 0; r < m; r++) {
      const tt = dt > 0 ? onGrid(rows[r * ncols], dt) : rows[r * ncols];
      if (n && tt < T[n - 1]) continue;  // a sample before the last one (a repeat of a chunk): kept once
      if (n && tt === T[n - 1]) n--;     // the same moment again: the later value wins
      T[n] = tt;
      for (let c = 0; c < chs.length; c++) Y[c][n] = rows[r * ncols + 1 + c];
      n++;
    }
  }
  function reset() { n = 0; cur = null; clear.hidden = true; f32 = false; }

  function readingAt(tt) {
    const i = sampleIndexAt(T, atPrec(tt), n);
    return i < 0 ? null : { t: T[i], v: chs.map((c, k) => Y[k][i]) };
  }

  function render(tt) {
    tNow = tt ?? tNow;
    const dpr = Math.min(globalThis.devicePixelRatio || 1, 2), Wc = cv.clientWidth, Hc = cv.clientHeight;
    if (!Wc || !Hc) return;
    if (cv.width !== Math.round(Wc * dpr) || cv.height !== Math.round(Hc * dpr)) { cv.width = Math.round(Wc * dpr); cv.height = Math.round(Hc * dpr); }
    const g = fresh2d(cv.getContext("2d"), dpr), fs = Wc < 420 ? 10 : 11;
    g.fillStyle = "#0b0e14"; g.fillRect(0, 0, Wc, Hc);
    const top = 4 + fs + 4, bot = fs + 8, left = 4, right = 4;
    const W = Wc - left - right, H = Math.max(40, Hc - top - bot);
    geo = { left, top, W, H };
    const span = DIV_X * timeDiv, [a, b] = sweepWindow(tNow, t0, span, mode);
    // the graticule
    g.strokeStyle = "rgba(255,255,255,0.13)"; g.lineWidth = 1; g.beginPath();
    for (let k = 0; k <= DIV_X; k++) { const x = left + (k * W) / DIV_X; g.moveTo(x, top); g.lineTo(x, top + H); }
    for (let k = 0; k <= DIV_Y; k++) { const y = top + (k * H) / DIV_Y; g.moveTo(left, y); g.lineTo(left + W, y); }
    g.stroke();
    g.strokeStyle = "rgba(255,255,255,0.3)"; g.beginPath(); g.moveTo(left, top + H / 2); g.lineTo(left + W, top + H / 2); g.moveTo(left + W / 2, top); g.lineTo(left + W / 2, top + H); g.stroke();
    // the traces
    const npx = Math.max(2, Math.round(W)), off = [];
    chs.forEach((c, k) => {
      const col = columns(T, Y[k], a, b, npx, atPrec(tNow), n);
      const Yp = (v) => top + yOf(v, c.perDiv, c.offsetDiv, H), clip = (y) => Math.min(top + H, Math.max(top, y));
      let above = false, below = false, prev = null;
      g.strokeStyle = c.color; g.lineWidth = 1.5; g.lineCap = "round"; g.beginPath();  // round: a lone sample is a dot
      for (let x = 0; x < npx; x++) {
        if (!col.count[x]) continue;
        const px = left + ((x + 0.5) * W) / npx, y0 = Yp(col.first[x]), ylo = Yp(col.hi[x]), yhi = Yp(col.lo[x]), y1 = Yp(col.last[x]);
        if (ylo < top || yhi < top) above = true;
        if (ylo > top + H || yhi > top + H) below = true;
        if (prev) { g.moveTo(prev[0], clip(prev[1])); g.lineTo(px, clip(y0)); } else g.moveTo(px, clip(y0));
        g.moveTo(px, clip(ylo)); g.lineTo(px, clip(yhi));
        prev = [px, y1];
      }
      g.stroke();
      off.push(above ? "▲" : below ? "▼" : "");
      // the channel's ground level (its offset) marked at the left edge
      const y0 = top + yOf(0, c.perDiv, c.offsetDiv, H);
      if (y0 >= top && y0 <= top + H) { g.fillStyle = c.color; g.beginPath(); g.moveTo(left, y0 - 4); g.lineTo(left + 6, y0); g.lineTo(left, y0 + 4); g.fill(); }
    });
    // the moment shown and the cursors
    const xOf = (tt2) => left + ((tt2 - a) / (b - a)) * W;
    const line = (x, color, dash) => { g.strokeStyle = color; g.setLineDash(dash); g.beginPath(); g.moveTo(x, top); g.lineTo(x, top + H); g.stroke(); g.setLineDash([]); };
    if (tNow >= a && tNow <= b) line(xOf(tNow), "rgba(255,255,255,0.7)", []);
    if (cur) cur.forEach((tc, k) => { if (tc >= a && tc <= b) line(xOf(tc), "#ffa94d", [4, 3]); g.fillStyle = "#ffa94d"; g.font = `${fs}px system-ui, sans-serif`; if (tc >= a && tc <= b) g.fillText(k ? "B" : "A", xOf(tc) + 3, top + H - 4); });
    // the labels: each channel's name, probe and scale above; the time scale and window below
    g.font = `${fs}px system-ui, sans-serif`; g.textBaseline = "alphabetic";
    let x = left;
    chs.forEach((c, k) => {
      const txt = `${off[k]}${designator(c.label || c.id)}${c.probe ? " " + c.probe : ""} ${divText(c.perDiv, c.unit)}`;
      g.fillStyle = c.color; g.fillText(txt, x, top - 4); x += g.measureText(txt).width + 12;
    });
    g.fillStyle = "#c9d1d9";
    const tdiv = divText(timeDiv, "s");
    g.fillText(time(a, 4), left, top + H + fs + 4);
    g.textAlign = "center"; g.fillText(tdiv, left + W / 2, top + H + fs + 4);
    g.textAlign = "right"; g.fillText(time(b, 4), left + W, top + H + fs + 4); g.textAlign = "start";
    // the readings (text: a screen reader reads them too)
    const at = readingAt(tNow), lines = [];
    const val = (c, v) => siText(v, c.unit);
    lines.push(at ? `${t("at {time}", { time: time(at.t, 6) })}: ${chs.map((c, k) => `${designator(c.label || c.id)} ${val(c, at.v[k])}`).join(" · ")}` : t("no samples yet"));
    let delta = null;
    if (cur && cur.length === 2) {
      const ra = readingAt(cur[0]), rb = readingAt(cur[1]);
      if (ra && rb) {
        const dt = rb.t - ra.t;
        delta = { dt, dv: chs.map((c, k) => rb.v[k] - ra.v[k]), ta: ra.t, tb: rb.t };
        lines.push(`A ${time(ra.t, 6)}, B ${time(rb.t, 6)}: Δt ${time(dt, 4)}${dt ? ` · 1/Δt ${siText(1 / Math.abs(dt), "Hz")}` : ""} · ${chs.map((c, k) => `${designator(c.label || c.id)} ΔV ${val(c, delta.dv[k])}`).join(" · ")}`);
      }
    }
    fill(reads, lines.map((s) => el("div", {}, s)));
    info = { window: [a, b], n, tNow, at, cursors: cur ? [...cur] : null, delta, offscreen: off, labels: chs.map((c) => ({ id: c.id, div: divText(c.perDiv, c.unit) })), timeDiv: tdiv };
    cv.__scope = info;
  }

  // a tap or a click places the cursor nearer to it (A first, then B)
  cv.addEventListener("pointerdown", (e) => {
    if (!geo) return;
    const r = cv.getBoundingClientRect(), px = e.clientX - r.left;
    if (px < geo.left || px > geo.left + geo.W) return;
    const [a, b] = sweepWindow(tNow, t0, DIV_X * timeDiv, mode), tc = a + ((px - geo.left) / geo.W) * (b - a);
    if (!cur) cur = [tc];
    else if (cur.length === 1) cur = [cur[0], tc];
    else { const k = Math.abs(cur[0] - tc) <= Math.abs(cur[1] - tc) ? 0 : 1; cur[k] = tc; }
    clear.hidden = false;
    render(tNow);
  });
  clear.addEventListener("click", () => { cur = null; clear.hidden = true; render(tNow); });

  return {
    el: root, canvas: cv, push, reset, render, readingAt,
    setCursors(c) { cur = c ? [...c] : null; clear.hidden = !cur; render(tNow); },
    samples: () => ({ t: T.subarray(0, n), y: Y.map((y) => y.subarray(0, n)) }),
    info: () => info,
    destroy() { ro.disconnect(); },
  };
}
