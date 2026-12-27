// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// S12's view (AB4 design lfphys/sources/explore_AB4_2026-12-19_design.md §2.2, step W12): one canvas, the bench on the
// left and its plot on the right. Four benches, each drawn from the run's own messages:
//  - the pendulum: the pivot, the protractor, the light gate under the pivot, each bob on its thread at the frame's
//    computed angle, drawn to scale (the bob's size too); the plot of the angle against the time from the run's samples
//    (`swing`, every 1/50 s of world time) up to the frame shown, joined to the frame's own angle; the energy left and
//    lost to each drag (the run's ledger) as a bar;
//  - the spring: the support, LD's coil drawn through the eleven points of the coil the frame carries (its static
//    stretch and its modes: a heavy coil stretches more at the top), the slotted masses, a ruler in centimetres from the
//    support and the light gate at the rest position; the plot of the end's height (`trace`);
//  - the resonance (an axis over the drive's frequency): the bench at eight phases of the steady period (a
//    stroboscope: the coil's depths below its top as the world sends them, drawn below the support at its own height
//    at each phase), the support's and the mass's motion over two periods (`cycle`), and the resonance curve of the
//    amplitudes computed at the frequencies up to the one shown (setAxis's frames), nothing drawn between them; in
//    water the disc's rod is drawn broken and the water cut off above and below (the model's water is unbounded);
//  - the forced oscillation in time: the bench moving, the support's and the mass's heights so far.
// The view scales, draws and formats; it computes no physics. `canvas.__layout` says what each frame drew where (the
// bench's and the plot's boxes, the legend's and the labels' boxes), for tests/s12_screens.mjs.
import { t } from "/static/js/i18n.js";
import { css, el, fmt, fresh2d } from "/static/js/ui.js";

// what the view accepts quantised (registry.view_declarations reads this literal)
export const QUANT_SAFE = { "swing.s": "u16:col", "trace.s": "u16:col", "cycle.s": "u16:col", "cycle.prof": "u16",
  "cycle.ysup": "u16" };
export const OVERLAYS = [
  { id: "plot", label: "the plot", default: true },
  { id: "energy", label: "energy", default: true },
];
// i18n-msgids: "the plot" "energy"

const COL = ["#e8590c", "#1971c2", "#2f9e44"];   // the pendulums side by side; the mass; the support
const C_SUP = "#7048e8", C_MASS = "#e8590c", C_WATER = "rgba(77, 171, 247, 0.22)";
const PAD = 12;
// the canvas is rastered on the CPU (willReadFrequently): a GPU-backed canvas replays its strokes every frame, and a
// software GPU (the browser tests' SwiftShader) fell to a few frames a second on the plots' long polylines (as S04's view)
const CTX = { willReadFrequently: true };

function niceStep(span, n = 5) {
  const raw = span / Math.max(n, 1), p = 10 ** Math.floor(Math.log10(raw)), r = raw / p;
  return (r < 1.5 ? 1 : r < 3.5 ? 2 : r < 7.5 ? 5 : 10) * p;
}
function decimals(step) { return Math.max(0, -Math.floor(Math.log10(step) + 1e-9)); }

let STYLE = false;
function addStyle() {
  if (STYLE) return;
  STYLE = true;
  // on a phone the stage keeps a fixed height and the readouts stand under the drawing (not over its corner, where
  // the plot is): as S46's view (the browser check of the phone layout)
  document.head.append(el("style", {}, `
.s12-c { flex: 1; min-height: 0; display: flex; flex-direction: column; }
@media (max-width: 999px) {
  .dm-stage:has(> .s12-c) { aspect-ratio: auto; max-height: none; }
  .dm-stage > div.s12-c { flex: none; height: 300px; min-height: 0; }
  .dm-watch .dm-stage:has(> .s12-c) > :first-child { aspect-ratio: auto; }
  .dm-stage:has(> .s12-c) > .dm-readouts { position: static; border: 0; border-top: 1px solid var(--line);
    border-radius: 0; margin: 0; opacity: 1; font-size: 12.5px; line-height: 1.25; padding: 3px 10px; gap: 1px 8px;
    max-height: 15vh; overflow-y: auto; }
}`));
}

export function createView(ctx) {
  addStyle();
  const on = Object.fromEntries(OVERLAYS.map((o) => [o.id, o.default]));
  const cv = el("canvas", { role: "img", "aria-label": t("The bench and its plot") });
  const wrap = el("div", { class: "canvas-wrap" }, cv);
  const center = el("div", { class: "s12-c" }, wrap);
  new ResizeObserver(() => { if (ctx.requestRender) ctx.requestRender(); }).observe(cv);

  let header = null, B = {}, kind = "pendulum", shown = null, tNow = 0;
  let sw = [], tr = { t: [], y: [], z: [] }, cycles = new Map(), axis = null, traces = [];
  const reset = () => { header = null; B = {}; sw = []; tr = { t: [], y: [], z: [] }; cycles = new Map(); };

  // --- drawing parts ------------------------------------------------------------------------------------------------
  const ink = () => css("--ink") || css("--fg") || "#222", muted = () => css("--muted") || "#888";
  const line = (g, a, b) => { g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]); g.stroke(); };
  function text(g, s, x, y, { color = null, align = "left", base = "alphabetic", bold = false, size = 12 } = {}) {
    g.save(); g.font = `${bold ? "600 " : ""}${size}px system-ui, sans-serif`; g.fillStyle = color || ink();
    g.textAlign = align; g.textBaseline = base; g.fillText(s, x, y); g.restore();
  }
  function tw(g, s, size = 12, bold = false) { g.save(); g.font = `${bold ? "600 " : ""}${size}px system-ui, sans-serif`; const w = g.measureText(s).width; g.restore(); return w; }

  // a plot's axes: frame, ticks and labels; returns the mapping
  function axes(g, R, [x0, x1], [y0, y1], xlab, ylab, { xfmt = null } = {}) {
    const left = R.x0 + 40, right = R.x1 - 8, top = R.y0 + 16, bot = R.y1 - 26;
    const px = (x) => left + (x - x0) / (x1 - x0 || 1) * (right - left);
    const py = (y) => bot - (y - y0) / (y1 - y0 || 1) * (bot - top);
    g.save(); g.strokeStyle = muted(); g.lineWidth = 1; g.strokeRect(left, top, right - left, bot - top);
    const sx = niceStep(x1 - x0, Math.max(2, Math.floor((right - left) / 70))), sy = niceStep(y1 - y0, Math.max(2, Math.floor((bot - top) / 32)));
    const dx = decimals(sx), dy = decimals(sy);
    for (let k = Math.ceil(x0 / sx - 1e-9); k * sx <= x1 + 1e-9 * sx; k++) {
      const x = k * sx, X = px(x);
      line(g, [X, bot], [X, bot + 4]);
      text(g, xfmt ? xfmt(x) : fmt(Math.abs(x) < 1e-12 * sx ? 0 : x, `.${dx}f`), X, bot + 6, { color: muted(), align: "center", base: "top", size: 11 });
    }
    for (let k = Math.ceil(y0 / sy - 1e-9); k * sy <= y1 + 1e-9 * sy; k++) {
      const y = k * sy, Y = py(y);
      line(g, [left - 4, Y], [left, Y]);
      if (Math.abs(y) < 1e-12 * sy) { g.save(); g.setLineDash([2, 3]); line(g, [left, Y], [right, Y]); g.restore(); }
      text(g, fmt(Math.abs(y) < 1e-12 * sy ? 0 : y, `.${dy}f`), left - 6, Y, { color: muted(), align: "right", base: "middle", size: 11 });
    }
    g.restore();
    text(g, xlab, right, R.y1 - 2, { color: muted(), align: "right", size: 11 });
    text(g, ylab, left, R.y0 + 11, { color: muted(), size: 11 });
    return { px, py, left, right, top, bot };
  }
  function poly(g, xs, ys, M, color, { width = 1.6, alpha = 1, upto = Infinity, now = null } = {}) {
    if (!xs.length) return;
    g.save(); g.globalAlpha = alpha; g.strokeStyle = color; g.lineWidth = width; g.beginPath();
    let n = 0;
    for (let j = 0; j < xs.length; j++) {
      if (xs[j] > upto + 1e-9) break;
      const X = M.px(xs[j]), Y = M.py(ys[j]);
      if (n++) g.lineTo(X, Y); else g.moveTo(X, Y);
    }
    if (now && n) g.lineTo(M.px(now[0]), M.py(now[1]));
    g.stroke(); g.restore();
  }

  // Watch lays its caption over the stage's bottom on a wide screen: the drawing keeps above it a band of fixed height
  function captionRoom() {
    if (ctx.screen !== "watch") return 0;
    const cap = cv.closest(".dm-stage") && cv.closest(".dm-stage").querySelector(".dm-caption");
    if (!cap || getComputedStyle(cap).position !== "absolute") return 0;
    const cs = getComputedStyle(cap), fs = parseFloat(cs.fontSize) || 16, lh = parseFloat(cs.lineHeight) || 1.35 * fs;
    // three lines of the caption on a wide stage, four on a narrower one: the Russian captions take a line more than
    // the English (s12_screens.mjs: at 1280 px two lines' room let a Russian caption cover the legend and the plot)
    return (parseFloat(cs.bottom) || 0) + (parseFloat(cs.paddingTop) || 0) + (parseFloat(cs.paddingBottom) || 0) + (cv.clientWidth > 900 ? 3 : 4) * lh + 12;
  }
  // the readouts laid over the stage's top right corner (a wide Explore or Lab work): the plot starts below them
  function readoutsBottom() {
    const st = cv.closest(".dm-stage"), ro = st && st.querySelector(":scope > .dm-readouts");
    if (!ro || getComputedStyle(ro).position !== "absolute") return 0;
    const a = ro.getBoundingClientRect(), c = cv.getBoundingClientRect();
    return a.height > 0 ? Math.max(0, a.bottom - c.top + 6) : 0;
  }

  // --- the pendulum ------------------------------------------------------------------------------------------------
  function drawPendulum(g, A, P, frame, lay) {
    const pend = B.pendulums || [];
    if (!pend.length) return;
    const lmax = Math.max(...pend.map((p) => p.l)), rmax = Math.max(...pend.map((p) => p.d / 2));
    const thmax = Math.min(90, Math.max(...pend.map((p) => p.theta0))) * Math.PI / 180;
    const half = lmax * Math.sin(thmax) + rmax, legendH = pend.length > 1 ? (A.x1 - A.x0 < 300 ? 33 : 18) * pend.length + 4 : 0;
    const narrowA = A.x1 - A.x0 < 300;
    const energyH = on.energy && frame && frame.meas && pend.length === 1 ? (narrowA ? 62 : 46) : 0;
    const top = A.y0 + 22, avail = A.y1 - top - PAD - legendH - energyH - 16;   // 16: the gate below the lowest point
    const k = Math.max(1e-6, Math.min((A.x1 - A.x0 - 2 * PAD) / (2 * half), avail / (lmax + rmax + 0.02)));
    const piv = [(A.x0 + A.x1) / 2, top];
    // the stand's bar and the pivot
    g.save(); g.strokeStyle = ink(); g.lineWidth = 3; line(g, [piv[0] - 40, top - 6], [piv[0] + 40, top - 6]); g.restore();
    g.save(); g.fillStyle = ink(); g.beginPath(); g.arc(piv[0], piv[1], 3, 0, 2 * Math.PI); g.fill(); g.restore();
    // the protractor at the pivot, the release mark of the first pendulum
    const rp = Math.min(0.32 * lmax * k, 70);
    g.save(); g.strokeStyle = muted(); g.lineWidth = 1;
    g.beginPath(); g.arc(piv[0], piv[1], rp, Math.PI / 2 - thmax, Math.PI / 2 + thmax); g.stroke();
    for (let d = -90; d <= 90; d += 10) {
      if (Math.abs(d) * Math.PI / 180 > thmax + 1e-9) continue;
      const a = d * Math.PI / 180, c = [piv[0] + rp * Math.sin(a), piv[1] + rp * Math.cos(a)];
      line(g, c, [piv[0] + (rp - (d % 30 ? 4 : 8)) * Math.sin(a), piv[1] + (rp - (d % 30 ? 4 : 8)) * Math.cos(a)]);
    }
    for (const [j, p] of pend.entries()) {
      const a = p.mark * Math.PI / 180;
      g.setLineDash([3, 3]); g.strokeStyle = COL[j % COL.length]; g.globalAlpha = 0.7;
      line(g, piv, [piv[0] + 1.1 * rp * Math.sin(a), piv[1] + 1.1 * rp * Math.cos(a)]);
    }
    g.restore();
    lay.protractor = [piv[0] - rp, piv[1], piv[0] + rp, piv[1] + rp];
    // the light gate at the lowest point of the first bob
    const low = piv[1] + pend[0].l * k, gw = Math.max(10, pend[0].d * k + 8);
    g.save(); g.strokeStyle = muted(); g.lineWidth = 2;
    line(g, [piv[0] - gw / 2 - 6, low - 10], [piv[0] - gw / 2 - 6, low + 12]); line(g, [piv[0] + gw / 2 + 6, low - 10], [piv[0] + gw / 2 + 6, low + 12]);
    line(g, [piv[0] - gw / 2 - 6, low + 12], [piv[0] + gw / 2 + 6, low + 12]);
    g.setLineDash([2, 2]); g.strokeStyle = "#e03131"; g.lineWidth = 1; line(g, [piv[0] - gw / 2 - 6, low], [piv[0] + gw / 2 + 6, low]);
    g.restore();
    lay.gate = [piv[0] - gw / 2 - 8, low - 10, piv[0] + gw / 2 + 8, low + 12];
    // the bobs at the frame's angles
    const angs = frame && frame.ang ? frame.ang : pend.map((p) => p.theta0);
    lay.bobs = [];
    for (const [j, p] of pend.entries()) {
      const a = (angs[j] ?? p.theta0) * Math.PI / 180, r = p.d / 2;
      const u = [Math.sin(a), Math.cos(a)];
      const knot = [piv[0] + (p.l - r) * k * u[0], piv[1] + (p.l - r) * k * u[1]];
      const c = [piv[0] + p.l * k * u[0], piv[1] + p.l * k * u[1]];
      g.save(); g.strokeStyle = ink(); g.lineWidth = 1; line(g, piv, knot); g.restore();
      const R = Math.max(3, r * k);
      g.save(); g.fillStyle = COL[j % COL.length]; g.strokeStyle = ink(); g.lineWidth = 1;
      g.beginPath(); g.arc(c[0], c[1], R, 0, 2 * Math.PI); g.fill(); g.stroke(); g.restore();
      lay.bobs.push([c[0] - R, c[1] - R, c[0] + R, c[1] + R]);
    }
    // the scale of the drawing: a bar of a round length
    const bar = niceStep(lmax, 3), bx = A.x0 + PAD, by = top + 8;
    g.save(); g.strokeStyle = muted(); g.lineWidth = 2; line(g, [bx, by], [bx, by + bar * k]); g.restore();
    text(g, `${fmt(bar, bar < 1 ? ".2g" : ".0f")} ${t("m")}`, bx + 5, by + bar * k / 2, { color: muted(), base: "middle", size: 11 });
    // the legend: each pendulum's bob, its amplitude and the gate's last period now
    let y = A.y1 - PAD - legendH - energyH + 14;
    lay.legend = [];
    if (pend.length > 1) {
      const room = A.x1 - A.x0 - 2 * PAD - 15;
      for (const [j, p] of pend.entries()) {
        const s = frame && frame.pend ? frame.pend[j] : null;
        // the row's name: the bob and its release angle; on a narrow bench the bob's short name (two bobs) or the
        // release angle alone (one bob from three angles); the period on a line of its own when the row is still wide
        const same = pend.every((q) => q.bob === pend[0].bob);
        const full = `${t(p.label)}, ${fmt(p.theta0, ".0f")}°`, short = same ? `${fmt(p.theta0, ".0f")}°` : t(p.short);
        const amp = s ? ` · ${fmt(s.amp, ".1f")}°` : "", per = s && s.T ? `T ${fmt(s.T, ".4f")} ${t("s")}` : "";
        let rows = [`${full}${amp}${per ? " · " + per : ""}`];
        if (tw(g, rows[0]) > room) rows = [`${short}${amp}${per ? " · " + per : ""}`];
        if (tw(g, rows[0]) > room) rows = per ? [`${short}${amp}`, per] : [`${short}${amp}`];
        g.save(); g.fillStyle = COL[j % COL.length]; g.fillRect(A.x0 + PAD, y - 9, 10, 10); g.restore();
        for (const [r, str] of rows.entries()) {
          text(g, str, A.x0 + PAD + 15, y + 15 * r);
          lay.legend.push([A.x0 + PAD, y + 15 * r - 11, A.x0 + PAD + 15 + tw(g, str), y + 15 * r + 3]);
        }
        y += 18 + 15 * (rows.length - 1);
      }
    }
    if (energyH) energyBar(g, { x0: A.x0 + PAD, x1: A.x1 - PAD, y0: A.y1 - PAD - energyH, y1: A.y1 - PAD }, frame.meas, lay);
  }
  function energyBar(g, R, m, lay) {
    const left = m.E_left ?? 100, bob = m.lost_bob ?? 0, th = m.lost_thread ?? 0;
    const segs = [[left, "#2f9e44"], [bob, "#e8590c"], [th, "#7048e8"]];
    const w = R.x1 - R.x0, h = 12;
    const one = t("Energy: left {a} %, to the bob's drag {b} %, to the thread's {c} %", { a: fmt(left, ".3g"), b: fmt(bob, ".2g"), c: fmt(th, ".2g") });
    let y = R.y0 + 16;
    lay.energyText = [];
    if (tw(g, one, 11) <= w) { text(g, one, R.x0, R.y0 + 10, { color: muted(), size: 11 }); lay.energyText.push([R.x0, R.y0, R.x0 + tw(g, one, 11), R.y0 + 12]); } else {
      // a narrow bench: a row per part with its colour
      const rows = [t("energy left {a} %", { a: fmt(left, ".3g") }), t("lost to the bob {b} %", { b: fmt(bob, ".2g") }), t("lost to the thread {c} %", { c: fmt(th, ".2g") })];
      const size = rows.every((r) => 11 + tw(g, r, 11) <= w) ? 11 : 10;   // a smaller type where a row would not fit
      rows.forEach((s, j) => {
        g.save(); g.fillStyle = segs[j][1]; g.fillRect(R.x0, R.y0 + 2 + 13 * j, 8, 8); g.restore();
        text(g, s, R.x0 + 11, R.y0 + 10 + 13 * j, { color: muted(), size });
        lay.energyText.push([R.x0, R.y0 + 13 * j, R.x0 + 11 + tw(g, s, size), R.y0 + 12 + 13 * j]);
      });
      y = R.y0 + 2 + 13 * 3 + 4;
    }
    let x = R.x0;
    for (const [v, c] of segs) { const ww = Math.max(0, w * v / 100); g.save(); g.fillStyle = c; g.fillRect(x, y, ww, h); g.restore(); x += ww; }
    g.save(); g.strokeStyle = muted(); g.strokeRect(R.x0, y, w, h); g.restore();
    lay.energy = [R.x0, R.y0, R.x1, y + h];
  }
  function plotPendulum(g, P, frame, lay) {
    const pend = B.pendulums || [];
    const amax = Math.max(5, ...pend.map((p) => p.theta0)) * 1.08;
    const M = axes(g, P, [0, B.t_end || 60], [-amax, amax], t("t, s"), t("angle, °"));
    for (const trc of traces) {   // earlier points, faded (their own samples up to their own time)
      const v = trc.W && trc.W.view;
      const s = v && v.samplesOf ? v.samplesOf() : null;
      if (s && s[0]) poly(g, s[0].t, s[0].a, M, muted(), { alpha: trc.alpha ?? 0.4, upto: trc.t, width: 1.2 });
    }
    for (const [j, s] of sw.entries()) {
      if (!s) continue;
      const now = frame && frame.ang ? [tNow, frame.ang[j]] : null;
      poly(g, s.t, s.a, M, COL[j % COL.length], { upto: tNow, now, width: pend.length > 1 ? 1.3 : 1.6 });
    }
    g.save(); g.strokeStyle = muted(); g.setLineDash([3, 3]); line(g, [M.px(tNow), M.top], [M.px(tNow), M.bot]); g.restore();
    lay.plot = [M.left, M.top, M.right, M.bot];
  }

  // --- the spring --------------------------------------------------------------------------------------------------
  // depth (m) of the coil's points below the coil's top (its hook's straight wire, hooks/2, below the support), and the
  // support's height y (m); the eye's wire (hooks/2) below the coil's end, then the mass and the disc
  function drawSpring(g, A, coil, ysup, lay, ghosts = null) {
    if (!coil || !coil.length) return;
    const mass = B.m || 0.1, nslot = Math.max(1, Math.round(mass / 0.05)), slotH = 0.006, hanger = 0.02;
    const zr = (B.zmax || 0) / 1e3 + (B.Y || 0), hk = (B.hooks || 0) / 2;
    // the disc's rod as drawn: in water long enough that the drawn mass never meets the drawn water (the rod is broken)
    const massH = hanger + nslot * slotH, disc = B.damper ? (B.damper === "water" ? Math.max(0.05, 2 * zr + 0.03) : 0.05) : 0;
    const depth = 2 * hk + B.L0 + B.x_static + zr + massH + disc + 0.04 + (B.damper === "water" ? 0.03 : 0);
    const top = A.y0 + 26, avail = A.y1 - top - PAD;
    const k = Math.max(1e-6, Math.min(avail / depth, (A.x1 - A.x0 - 2 * PAD) / 0.20));
    const cx = (A.x0 + A.x1) / 2 + 10;
    const Y = (ysupM, d) => top - ysupM * k + d * k;   // a point d below a support at height ysupM
    // the ruler from the support's mean, in cm
    const rx = cx - Math.max(28, (B.D || 0.02) * k) - 14, rlen = depth - 0.03;
    g.save(); g.strokeStyle = muted(); g.lineWidth = 1; line(g, [rx, top], [rx, top + rlen * k]);
    const cm = k * 0.01 >= 3 ? 0.01 : 0.05;
    for (let d = 0, j = 0; d <= rlen + 1e-9; d += cm, j++) {
      const big = Math.abs((d / 0.05) - Math.round(d / 0.05)) < 1e-6;
      line(g, [rx - (big ? 7 : 4), top + d * k], [rx, top + d * k]);
      if (Math.abs((d / 0.1) - Math.round(d / 0.1)) < 1e-6 && d > 0) text(g, fmt(d * 100, ".0f"), rx - 9, top + d * k, { color: muted(), align: "right", base: "middle", size: 10 });
    }
    text(g, t("cm"), rx - 9, top - 4, { color: muted(), align: "right", size: 10 });  // i18n-unit: the ruler's centimetres
    g.restore();
    lay.ruler = [rx - 30, top, rx, top + rlen * k];
    // the support (and the eccentric above it)
    const ys = Y(ysup, 0);
    if (B.damper) {
      const wr = 12, wc = [cx, A.y0 + 12];
      g.save(); g.strokeStyle = muted(); g.lineWidth = 1.5; g.beginPath(); g.arc(wc[0], wc[1], wr * 0.7, 0, 2 * Math.PI); g.stroke();
      line(g, wc, [cx, ys]); g.restore();
    }
    g.save(); g.strokeStyle = C_SUP; g.lineWidth = 4; line(g, [cx - 30, ys], [cx + 30, ys]); g.restore();
    // the rest position's light gate (the mass's bottom at rest)
    const rest = top + (2 * hk + B.L0 + B.x_static + massH) * k;
    g.save(); g.strokeStyle = "#e03131"; g.setLineDash([2, 2]); line(g, [cx - 26, rest], [cx + 26, rest]); g.restore();
    lay.gate = [cx - 26, rest - 2, cx + 26, rest + 2];
    // the coil through its points: a zigzag of 26 turns spread along the coil's fraction s
    const R = Math.max(4, ((B.D || 0.02) / 2) * k), S = B.coil_s || coil.map((_, i) => i / (coil.length - 1));
    const depthAt = (s) => { let j = 1; while (j < S.length - 1 && S[j] < s) j++; const f = (s - S[j - 1]) / (S[j] - S[j - 1]); return coil[j - 1] + f * (coil[j] - coil[j - 1]); };
    g.save(); g.strokeStyle = ink(); g.lineWidth = 1.2; g.beginPath();
    const N = 26 * 2;
    g.moveTo(cx, ys);   // the hook's straight wire from the support to the coil's top
    for (let i = 0; i <= N; i++) {
      const s = i / N, yy = Y(ysup, hk + depthAt(s)), xx = i === 0 || i === N ? cx : cx + (i % 2 ? R : -R);
      g.lineTo(xx, yy);
    }
    g.lineTo(cx, Y(ysup, 2 * hk + coil[coil.length - 1]));   // the eye's wire below the coil's end
    g.stroke(); g.restore();
    lay.coilTop = Y(ysup, hk + coil[0]); lay.supportY = ys;
    // the strobe's ghosts (resonance): the mass at the other phases
    if (ghosts) {
      for (const gh of ghosts) {
        const yb = Y(gh.y, 2 * hk + gh.d);
        g.save(); g.globalAlpha = 0.18; g.fillStyle = C_MASS; g.fillRect(cx - 0.015 * k, yb + hanger * k, 0.03 * k, (massH - hanger) * k); g.restore();
      }
    }
    // the hanger and the slotted masses at the coil's end
    const ye = Y(ysup, 2 * hk + coil[coil.length - 1]), mw = Math.max(10, 0.03 * k);
    lay.coilEnd = Y(ysup, hk + coil[coil.length - 1]);
    g.save(); g.strokeStyle = ink(); g.lineWidth = 1.5; line(g, [cx, ye], [cx, ye + hanger * k + nslot * slotH * k]); g.restore();
    g.save(); g.fillStyle = C_MASS; g.strokeStyle = ink(); g.lineWidth = 0.8;
    for (let j = 0; j < nslot; j++) { const y0 = ye + hanger * k + j * slotH * k; g.fillRect(cx - mw / 2, y0, mw, Math.max(1, slotH * k - 0.5)); g.strokeRect(cx - mw / 2, y0, mw, Math.max(1, slotH * k - 0.5)); }
    g.restore();
    const yb = ye + massH * k;
    lay.mass = [cx - mw / 2, ye, cx + mw / 2, yb];
    text(g, `${fmt(mass * 1e3, ".0f")} ${t("g")}`, cx + mw / 2 + 6, (ye + yb) / 2 + hanger * k / 2, { color: muted(), base: "middle", size: 11 });
    if (B.damper) {   // the disc on its rod; in water the rod is long (the disc deep in a wide tank): drawn broken
      const yd = yb + disc * k, dw = (B.disc_d || 0.05) * k;
      g.save(); g.strokeStyle = ink(); g.lineWidth = 1; line(g, [cx, yb], [cx, yd]); g.lineWidth = 3; line(g, [cx - dw / 2, yd], [cx + dw / 2, yd]); g.restore();
      lay.disc = [cx - dw / 2, yd - 2, cx + dw / 2, yd + 2];
      if (B.damper === "water") {
        // the water as the model takes it, unbounded: no walls, cut off above and below (its surface and the tank's
        // bottom far away, review R-S12 S-5); the rod's break mark: its length above the water is not drawn
        const rest0 = top + (2 * hk + B.L0 + B.x_static + massH + disc) * k, zr2 = zr * k;
        const wTop = rest0 - zr2 - 0.012 * k, wBot = rest0 + zr2 + 0.02 * k, x0 = A.x0 + PAD, x1 = A.x1 - PAD;
        g.save(); g.fillStyle = C_WATER; g.fillRect(x0, wTop, x1 - x0, wBot - wTop); g.strokeStyle = muted(); g.lineWidth = 1;
        const zig = (y) => { g.beginPath(); for (let x = x0, j = 0; x <= x1 + 1e-9; x += 6, j++) { const yy = y + (j % 2 ? 3 : -3); if (j) g.lineTo(x, yy); else g.moveTo(x, yy); } g.stroke(); };
        zig(wTop); zig(wBot);
        const yr = Math.min(yb + 0.5 * (wTop - yb), yb + 8);   // the rod's break mark, between the mass and the water
        if (yr > yb + 2 && yr < wTop - 2) { g.strokeStyle = ink(); line(g, [cx - 5, yr + 2], [cx + 5, yr - 2]); line(g, [cx - 5, yr + 5], [cx + 5, yr + 1]); }
        g.restore();
        lay.water = [x0, wTop - 3, x1, wBot + 3];
      }
    }
    lay.k = k; lay.top = top;
  }
  function plotSeries(g, P, cols, xr, yr, xlab, ylab, lay, upto = Infinity, nowPts = null) {
    const M = axes(g, P, xr, yr, xlab, ylab);
    for (const [j, c] of cols.entries()) poly(g, c.x, c.y, M, c.color, { upto, now: nowPts ? nowPts[j] : null });
    if (Number.isFinite(upto)) { g.save(); g.strokeStyle = muted(); g.setLineDash([3, 3]); line(g, [M.px(upto), M.top], [M.px(upto), M.bot]); g.restore(); }
    lay.plot = [M.left, M.top, M.right, M.bot];
    return M;
  }
  function seriesLegend(g, P, items, lay) {
    let x = P.x0 + 46;
    lay.series = [];
    for (const [s, c] of items) {
      g.save(); g.strokeStyle = c; g.lineWidth = 2; line(g, [x, P.y0 + 6], [x + 14, P.y0 + 6]); g.restore();
      text(g, s, x + 18, P.y0 + 10, { color: muted(), size: 11 });
      const w = tw(g, s, 11);
      lay.series.push([x, P.y0, x + 18 + w, P.y0 + 12]);
      x += 18 + w + 14;
    }
  }

  // the resonance: the steady motion over two periods and the curve of the amplitudes computed so far
  function plotResonance(g, P, frame, lay) {
    const f = frame && frame.meas ? frame.meas.f : null, cy = f !== null ? cycles.get(f) : null;
    const h1 = Math.round((P.y1 - P.y0) * 0.42);
    const P1 = { x0: P.x0, x1: P.x1, y0: P.y0 + 14, y1: P.y0 + h1 }, P2 = { x0: P.x0, x1: P.x1, y0: P.y0 + h1 + 6, y1: P.y1 };
    if (cy) {
      const n = cy.s.length / 3, ts = [], ys = [], zs = [];
      for (let j = 0; j < n; j++) { ts.push(cy.s[3 * j]); ys.push(cy.s[3 * j + 1]); zs.push(cy.s[3 * j + 2]); }
      const m = Math.max(1e-6, ...zs.map(Math.abs), ...ys.map(Math.abs)) * 1.1;
      plotSeries(g, P1, [{ x: ts, y: ys, color: C_SUP }, { x: ts, y: zs, color: C_MASS }], [0, ts[ts.length - 1]], [-m, m], t("t, s"), t("height, mm"), lay);
      lay.cycle = lay.plot;
    }
    seriesLegend(g, { x0: P1.x0, y0: P.y0 }, [[t("support"), C_SUP], [t("the load"), C_MASS]], lay);
    // the curve: every computed frequency up to the one shown
    const F = axis ? axis.frames : [], i = axis ? axis.i : -1;
    const pts = F.map((fr) => (fr.meta || fr).meas || {}).map((mm) => ({ f: mm.f, X: mm.X })).filter((p) => p.f > 0 && p.X != null);
    const all = B.freqs || [];
    if (!all.length) return;
    const seen = pts.slice(0, Math.max(i, 0) + 1), xmax = Math.max(1e-6, ...seen.map((p) => p.X)) * 1.12;
    const M = axes(g, P2, [all[0], all[all.length - 1]], [0, xmax], t("f, Hz"), t("amplitude X, mm"), { xfmt: (x) => fmt(x, ".3f") });
    g.save();
    seen.forEach((p, j) => {
      g.beginPath(); g.arc(M.px(p.f), M.py(p.X), j === i ? 4.5 : 2.6, 0, 2 * Math.PI);
      g.fillStyle = j === i ? "#e8590c" : "#1971c2"; g.fill();
    });
    g.restore();
    lay.curve = [M.left, M.top, M.right, M.bot];
    cv.__curve = { n: seen.length, i, f: pts[i] ? pts[i].f : null };
  }

  // --- the frame ----------------------------------------------------------------------------------------------------
  function render(frame, tt) {
    const dpr = Math.min(window.devicePixelRatio || 1, 2), W = cv.clientWidth, H = cv.clientHeight;
    if (!W || !H) return;
    if (cv.width !== Math.round(W * dpr) || cv.height !== Math.round(H * dpr)) { cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); }
    const g = fresh2d(cv.getContext("2d", CTX), dpr);
    g.fillStyle = css("--canvas") || "#fff"; g.fillRect(0, 0, W, H);
    const lay = { W, H, screen: ctx.screen, kind };
    cv.__layout = lay;
    if (!header) return;
    if (tt !== undefined && tt !== null) tNow = tt;
    const Hd = H - captionRoom();
    const aw = on.plot ? Math.round(W * (kind === "pendulum" ? 0.42 : 0.36)) : W;   // without the plot: the bench alone
    const A = { x0: 0, y0: 0, x1: aw, y1: Hd }, P = { x0: aw, y0: Math.min(readoutsBottom(), Hd * 0.45), x1: W, y1: Hd };
    lay.A = [A.x0, A.y0, A.x1, A.y1]; lay.P = [P.x0, P.y0, P.x1, P.y1];
    if (on.plot) { g.save(); g.strokeStyle = css("--line") || "#ddd"; line(g, [aw, 6], [aw, Hd - 6]); g.restore(); }
    if (!on.plot) {   // the bench alone (the plot switched off)
      if (kind === "pendulum") drawPendulum(g, A, P, frame, lay);
      else if (kind === "resonance") {
        const f = frame && frame.meas ? frame.meas.f : null, cy = f !== null ? cycles.get(f) : null;
        if (cy) drawSpring(g, A, Array.from(cy.prof.slice(0, 11)), cy.ysup[0] / 1e3, lay);
      } else drawSpring(g, A, frame && frame.coil, frame && frame.y != null ? frame.y / 1e3 : 0, lay);
      return;
    }
    if (kind === "pendulum") {
      drawPendulum(g, A, P, frame, lay);
      plotPendulum(g, P, frame, lay);
    } else if (kind === "spring") {
      drawSpring(g, A, frame && frame.coil, 0, lay);
      const zm = Math.max(1, (B.zmax || 10)) * 1.1;
      plotSeries(g, P, [{ x: tr.t, y: tr.z, color: C_MASS }], [0, B.t_end || 20], [-zm, zm], t("t, s"), t("height above rest, mm"), lay, tNow,
        frame && frame.z != null ? [[tNow, frame.z]] : null);
    } else if (kind === "driven") {
      drawSpring(g, A, frame && frame.coil, frame && frame.y != null ? frame.y / 1e3 : 0, lay);
      const zm = Math.max(1, (B.zmax || 10)) * 1.1;
      plotSeries(g, { ...P, y0: P.y0 + 14 }, [{ x: tr.t, y: tr.y, color: C_SUP }, { x: tr.t, y: tr.z, color: C_MASS }], [0, B.t_end || 12], [-zm, zm], t("t, s"),
        t("height, mm"), lay, tNow, frame ? [[tNow, frame.y], [tNow, frame.z]] : null);
      seriesLegend(g, { x0: P.x0, y0: P.y0 }, [[t("support"), C_SUP], [t("the load"), C_MASS]], lay);
    } else if (kind === "resonance") {
      const f = frame && frame.meas ? frame.meas.f : null, cy = f !== null ? cycles.get(f) : null;
      if (cy) {
        const nP = cy.ysup.length, ghosts = [];
        for (let j = 1; j < nP; j++) ghosts.push({ y: cy.ysup[j] / 1e3, d: cy.prof[j * 11 + 10] });
        drawSpring(g, A, Array.from(cy.prof.slice(0, 11)), cy.ysup[0] / 1e3, lay, ghosts);
        // what the strobe drew at its first phase, with the run's own height of the mass there (the cycle's middle row:
        // the last period's start), for tests/s12_screens.mjs (review R-S12, E-1)
        const n = cy.s.length / 3, j0 = Math.floor(n / 2);
        lay.strobe = { coilTop: lay.coilTop, coilEnd: lay.coilEnd, support: lay.supportY, k: lay.k, top: lay.top,
          ysup: cy.ysup[0], ysupRow: cy.s[3 * j0 + 1], z: cy.s[3 * j0 + 2], L0: B.L0, hooks: B.hooks || 0, xs: B.x_static };
      } else drawSpring(g, A, (B.coil_s || []).map((s) => B.L0 * s), 0, lay);
      plotResonance(g, P, frame, lay);
    }
  }

  return {
    center,
    quantSafe: QUANT_SAFE,
    overlays: OVERLAYS.map((o) => ({ ...o, label: t(o.label) })),
    setOverlay(id, v) { on[id] = !!v; if (ctx.requestRender) ctx.requestRender(); },
    setTraces(list) { traces = list || []; if (ctx.requestRender) ctx.requestRender(); },
    setAxis(a) { axis = a; if (ctx.requestRender) ctx.requestRender(); },
    samplesOf() { return sw; },
    reset,
    snapshot() { return { sw: sw.map((s) => (s ? s.t.length : 0)), tr: tr.t.length }; },
    restore(k) {
      sw.forEach((s, j) => { if (s) { s.t.length = k.sw[j] || 0; s.a.length = k.sw[j] || 0; } });
      tr.t.length = tr.y.length = tr.z.length = k.tr;
    },
    onHeader(h) {
      reset();
      header = h; B = h.bench || {}; kind = B.kind || "pendulum";
      sw = (B.pendulums || []).map(() => ({ t: [], a: [] }));
    },
    onMessage(meta, blobs) {
      if (meta.type === "swing" && blobs && blobs.s) {
        const s = sw[meta.p] || (sw[meta.p] = { t: [], a: [] }), b = blobs.s;
        for (let j = 0; j + 1 < b.length; j += 2) { s.t.push(b[j]); s.a.push(b[j + 1]); }
      } else if (meta.type === "trace" && blobs && blobs.s) {
        const b = blobs.s, w = kind === "driven" ? 3 : 2;
        for (let j = 0; j + w - 1 < b.length; j += w) {
          tr.t.push(b[j]);
          if (w === 3) { tr.y.push(b[j + 1]); tr.z.push(b[j + 2]); } else { tr.z.push(b[j + 1]); }
        }
      } else if (meta.type === "cycle" && blobs && blobs.s) {
        cycles.set(meta.f, { s: Float64Array.from(blobs.s), prof: Float64Array.from(blobs.prof || []), ysup: Float64Array.from(blobs.ysup || []) });
      }
    },
    help() {
      return el("div", {}, el("p", {}, t("The bench is drawn to scale from the run's computed positions (the disc's rod and the water, which the model takes as unbounded, are cut off where marked); the plot shows the run's own samples up to the moment shown.")),
        el("p", {}, t("On the resonance screen each position of the slider is a frequency at which the steady state was computed; the curve shows the amplitudes computed up to the one shown, nothing between them.")));
    },
    render(frame, tt) { shown = frame; render(frame, tt); },
    get shown() { return shown; },
  };
}
