// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// u46: electrons in a wire (EX3 electricity design lfphys/sources/explore_EX3_electricity_2026-11-29_design.md §4.2, §6).
// Drawing only: every number is the run's.
//  - drift (header.mode "drift"): the histogram of the tagged electrons' displacements along the wire (the frame's
//    `hist` blob, its window ±half from the frame), the law they were drawn from (`law`, overlay «the law sampled»),
//    the start, the drift v_d·t and the mean of all N with its spread; below it the same three magnified (the mean's own
//    scale, which the window's would hide); for N ≤ 100 each electron a tick. Beside it (overlay «drift and spread
//    against time») the run's curves on log-log axes (header blob `curves`: log₁₀ of t, |v_d|·t, √Var and √(Var/N)) and
//    the run's means so far (the `mean` messages, or the axis's frames), a filled dot for a mean against the current, a
//    hollow one for a mean along it.
//  - hall (header.mode "hall"): the foil in its field, the current, the edges' charges as the Hall voltage's sign, the
//    Hall voltmeter's reading; beside it U_H against B over the point's positions (an axis point: setAxis's frames).
// Side by side when the view is wide, one above the other below 700 px. canvas.__layout: the panels' boxes and every
// label's box (tests/u46_screens.mjs).
import { t, fmt } from "/static/js/i18n.js";
import { css, el, fresh2d, length, time } from "/static/js/ui.js";

// what the view accepts quantised (registry.view_declarations reads this literal)
export const QUANT_SAFE = { "frame.hist": "u16", "frame.law": "u16", "frame.ticks": "u16" };
// the overlays it can toggle (registry.view_declarations reads the ids)
export const OVERLAYS = [
  { id: "law", label: "the law sampled", default: true },
  { id: "plot", label: "drift and spread against time", default: true },
];

const SUP = { "-": "⁻", "0": "⁰", "1": "¹", "2": "²", "3": "³", "4": "⁴", "5": "⁵", "6": "⁶", "7": "⁷", "8": "⁸", "9": "⁹" };
const pow10 = (k) => "10" + String(k).split("").map((c) => SUP[c] || c).join("");
const CAPTION_BAND = 124;  // px under the panels for Watch's caption on a desktop
const ORANGE = "#e8590c", BLUE = "#1c6dd0", COPPER = "rgba(184,115,51,0.30)";

// below 1000 px (a phone): the view a fixed height, Explore's readouts set under it (two to a row), not over its corner
const PHONE_PX = 360;
let STYLE = false;
function addStyle() {
  if (STYLE) return;
  STYLE = true;
  document.head.append(el("style", {}, `
.u46-c { flex: 1; min-height: 0; }
@media (max-width: 999px) {
  .dm-stage:has(> .u46-c) { aspect-ratio: auto; max-height: none; }
  .dm-stage > .u46-c { flex: none; height: ${PHONE_PX}px; min-height: 0; }
  .dm-stage:has(> .u46-c) > .dm-readouts { position: static; margin: 0; padding: 4px 8px; border: 0;
    border-top: 1px solid var(--line); border-radius: 0; opacity: 1; font-size: 12px; line-height: 1.25;
    grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 2px 10px; }
  .dm-stage:has(> .u46-c) > .dm-readouts > .dm-readout { display: flex; flex-direction: column; min-width: 0; }
  .dm-stage:has(> .u46-c) > .dm-readouts > .dm-readout > span { overflow-wrap: anywhere; }
}`));
}

export function createView(ctx) {
  addStyle();
  const cv = el("canvas");
  const center = el("div", { class: "canvas-wrap u46-c" }, cv);
  new ResizeObserver(() => ctx.requestRender && ctx.requestRender()).observe(cv);
  const on = Object.fromEntries(OVERLAYS.map((o) => [o.id, o.default]));
  let header = null, curves = null, means = [], axis = null, last = null;

  // a label drawn inside the canvas (moved in when it would run past an edge), its box kept for the browser checks
  function label(g, L, s, x, y, { align = "left", color = null, font = "11px system-ui, sans-serif", name = "" } = {}) {
    let size = parseFloat(font) || 11;
    const fam = font.replace(/^[\d.]+px\s*/, "");
    g.font = font;
    while (g.measureText(s).width > L.w - 4 && size > 9) { size -= 0.5; g.font = `${size}px ${fam}`; }
    if (g.measureText(s).width > L.w - 4) { while (s.length > 2 && g.measureText(s + "…").width > L.w - 4) s = s.slice(0, -1); s += "…"; }
    const w = g.measureText(s).width, h = size;
    let x0 = align === "center" ? x - w / 2 : align === "right" ? x - w : x;
    x0 = Math.max(2, Math.min(L.w - w - 2, x0));
    const yb = Math.max(h + 1, Math.min(L.h - 3, y));
    g.fillStyle = color || css("--ink") || "#222"; g.textAlign = "left";
    g.fillText(s, x0, yb);
    L.labels.push({ text: s, name, x0, y0: yb - h, x1: x0 + w, y1: yb + 3 });
  }

  function render(frame, tt, blobs) {
    const dpr = Math.min(window.devicePixelRatio || 1, 2), W = cv.clientWidth, H = cv.clientHeight;
    if (!W || !H) return;
    if (cv.width !== Math.round(W * dpr) || cv.height !== Math.round(H * dpr)) { cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); }
    const g = fresh2d(cv.getContext("2d"), dpr);
    g.fillStyle = css("--canvas") || "#fff"; g.fillRect(0, 0, W, H);
    const L = { w: W, h: H, labels: [], mode: header ? header.mode : null, screen: ctx.screen || "live" };
    if (header && frame) {
      const b = blobs || (ctx.frameBlobs ? ctx.frameBlobs() : null) || {};
      const wide = W >= 700;
      const side = header.mode === "hall" || on.plot;
      const Hp = ctx.screen === "watch" && wide ? H - CAPTION_BAND : H;  // (Watch on a desktop: the caption's band)
      const p1 = side ? (wide ? [6, 6, Math.round(W * 0.57) - 9, Hp - 12] : [6, 6, W - 12, Math.round(Hp * 0.56) - 9])
        : [6, 6, W - 12, Hp - 12];
      const p2 = side ? (wide ? [Math.round(W * 0.57) + 3, 6, W - Math.round(W * 0.57) - 9, Hp - 12]
        : [6, Math.round(Hp * 0.56) + 3, W - 12, Hp - Math.round(Hp * 0.56) - 9]) : null;
      L.panels = { main: p1, side: p2 };
      if (header.mode === "hall") { drawFoil(g, L, p1, frame); drawHallPlot(g, L, p2, frame); }
      else { drawHist(g, L, p1, frame, b); if (p2) drawLogLog(g, L, p2, frame); }
    }
    cv.__layout = L;
    last = frame;
  }

  // --- drift: the histogram ----------------------------------------------------------------------------------------
  function drawHist(g, L, [x, y, w, h], f, b) {
    const ink = css("--ink") || "#222", muted = css("--muted") || "#777";
    const N = header.N, kept = header.kept;
    const title = kept < N ? t("Displacements along the wire: {k} of the {n} tagged electrons", { k: fmt(kept, ".3g"), n: fmt(N, ".3g") })
      : t("Displacements along the wire of the {count} tagged electrons", { count: fmt(N, ".3g"), n: N });
    label(g, L, title, x + 2, y + 12, { font: "12px system-ui, sans-serif", name: "title" });
    const compact = h < 230;
    if (!compact) label(g, L, t("current →   electrons drift ←   t = {time}", { time: time(f.ts ?? tt0(f), 4) }), x + 2, y + 27, { color: muted, name: "time" });
    const top = y + (compact ? 18 : 36), magH = compact ? 50 : Math.max(50, Math.min(64, h * 0.26)), base = y + h - magH - 18, bh = base - top;
    L.bars = [x, top, w, bh];
    // the copper's piece behind the bars
    g.fillStyle = COPPER; g.fillRect(x, top, w, bh);
    if (!f.half || !b.hist) {
      label(g, L, t("the electrons are tagged: all at the start"), x + w / 2, top + bh / 2, { align: "center", name: "start" });
      return;
    }
    const half = f.half, xs = (v) => x + ((v + half) / (2 * half)) * w;
    const hist = b.hist, law = b.law, n = hist.length;
    let peak = 0;
    for (let k = 0; k < n; k++) peak = Math.max(peak, hist[k], on.law && law ? law[k] : 0);
    peak = peak || 1;
    const bw = w / n;
    g.fillStyle = "rgba(28,109,208,0.55)";
    for (let k = 0; k < n; k++) { const hk = (hist[k] / peak) * (bh - 4); if (hk > 0) g.fillRect(x + k * bw + 0.5, base - hk, Math.max(1, bw - 1), hk); }
    if (on.law && law) {
      g.strokeStyle = ink; g.lineWidth = 1.5; g.setLineDash([4, 3]); g.beginPath();
      for (let k = 0; k < n; k++) { const yy = base - (law[k] / peak) * (bh - 4); if (k) g.lineTo(x + (k + 0.5) * bw, yy); else g.moveTo(x + 0.5 * bw, yy); }
      g.stroke(); g.setLineDash([]); g.lineWidth = 1;
    }
    // each electron a tick (N ≤ 100)
    if (b.ticks) {
      g.strokeStyle = ink;
      for (const v of b.ticks) if (Math.abs(v) <= half) { const px = xs(v); g.beginPath(); g.moveTo(px, base - 10); g.lineTo(px, base); g.stroke(); }
    }
    // the axis: ±half, ±half/2, 0
    g.strokeStyle = muted; g.beginPath(); g.moveTo(x, base); g.lineTo(x + w, base); g.stroke();
    for (const v of [-half, -half / 2, 0, half / 2, half]) {
      const px = xs(v); g.beginPath(); g.moveTo(px, base); g.lineTo(px, base + 4); g.stroke();
      if (w >= 300 || v === -half || v === 0 || v === half) label(g, L, length(v, {}, 3), px, base + 15, { align: v === -half ? "left" : v === half ? "right" : "center", color: muted, name: "tick" });
    }
    // the start, the drift and the mean (they lie together on this scale: magnified below)
    const mark = (v, color, dash) => { g.strokeStyle = color; g.setLineDash(dash); g.beginPath(); g.moveTo(xs(v), top); g.lineTo(xs(v), base); g.stroke(); g.setLineDash([]); };
    mark(0, muted, [2, 2]);
    const drift = header.wire.v_d * f.ts;
    mark(drift, ORANGE, [5, 3]);
    mark(f.mean, BLUE, []);
    if (f.outside) label(g, L, t("outside the window: {k}", { k: fmt(f.outside, "d") }), x + w - 4, top + 13, { align: "right", color: muted, name: "outside" });
    label(g, L, t("one electron's spread √Var = {s}", { s: length(f.sd1, {}, 3) }), x + 4, top + 13, { color: ink, name: "sd1" });
    drawMag(g, L, x, base + 22, w, magH, f, drift);
  }
  const tt0 = (f) => (f && f.meas ? f.meas.t_s : 0);

  // the start, the drift and the mean of all N on the mean's own scale
  function drawMag(g, L, x, y, w, h, f, drift) {
    const ink = css("--ink") || "#222", muted = css("--muted") || "#777";
    const need = Math.max(Math.abs(drift), Math.abs(f.mean) + 2 * f.mean_sd, 2 * f.mean_sd) * 1.15;
    const span = niceCeil(need);
    const xs = (v) => x + 8 + ((v + span) / (2 * span)) * (w - 16), cy = y + h - 16;
    L.mag = [x, y, w, h];
    label(g, L, t("magnified ×{k}: the start, the drift v_d·t and the mean ⟨x⟩ ± its spread", { k: fmt(f.half / span, ".2g") }), x + 2, y + 10, { color: muted, name: "mag" });
    g.strokeStyle = muted; g.beginPath(); g.moveTo(xs(-span), cy); g.lineTo(xs(span), cy); g.stroke();
    for (const v of [-span, 0, span]) {
      g.beginPath(); g.moveTo(xs(v), cy - 3); g.lineTo(xs(v), cy + 3); g.stroke();
      label(g, L, length(v, {}, 3), xs(v), cy + 15, { align: v < 0 ? "left" : v > 0 ? "right" : "center", color: muted, name: "magtick" });
    }
    // the drift: an orange triangle; the mean: a blue dot with its spread
    g.fillStyle = ORANGE; g.beginPath(); g.moveTo(xs(drift), cy - 2); g.lineTo(xs(drift) - 6, cy - 12); g.lineTo(xs(drift) + 6, cy - 12); g.closePath(); g.fill();
    g.strokeStyle = BLUE; g.lineWidth = 2; g.beginPath(); g.moveTo(xs(f.mean - f.mean_sd), cy + 6); g.lineTo(xs(f.mean + f.mean_sd), cy + 6); g.stroke(); g.lineWidth = 1;
    g.fillStyle = BLUE; g.beginPath(); g.arc(xs(f.mean), cy + 6, 4, 0, 2 * Math.PI); g.fill();
    L.markers = { drift: xs(drift), mean: xs(f.mean), span };
    void ink;
  }

  // --- drift: drift and spread against time (log-log) -------------------------------------------------------------
  function drawLogLog(g, L, [x, y, w, h], f) {
    const ink = css("--ink") || "#222", muted = css("--muted") || "#777";
    label(g, L, t("Drift and spread against time"), x + 2, y + 12, { font: "12px system-ui, sans-serif", name: "plot_title" });
    if (!curves) return;
    const rows = curves.length / 4, col = (k) => Array.from({ length: rows }, (_, i) => curves[4 * i + k]);
    const lt = col(0), ld = col(1), l1 = col(2), lN = col(3);
    const pts = meanPoints(f);
    const ys = [...ld, ...l1, ...lN, ...pts.filter((p) => p.x !== 0).map((p) => Math.log10(Math.abs(p.x)))].filter(Number.isFinite);
    const y0 = Math.floor(Math.min(...ys)), y1 = Math.ceil(Math.max(...ys));
    const x0 = lt[0], x1 = lt[rows - 1];
    const lgEnd = legend(g, L, x, y, w);
    const left = x + 44, right = x + w - 6, top = lgEnd + 12, bot = y + h - 20;
    L.plot = [left, top, right - left, bot - top];
    const px = (lx) => left + ((lx - x0) / (x1 - x0)) * (right - left), py = (ly) => bot - ((ly - y0) / (y1 - y0)) * (bot - top);
    g.strokeStyle = muted; g.strokeRect(left, top, right - left, bot - top);
    const stepX = (right - left) < 260 ? 3 : 2, stepY = Math.max(1, Math.ceil((y1 - y0) / Math.max(2, Math.floor((bot - top) / 26))));
    for (let k = Math.ceil(x0); k <= x1; k += 1) {
      g.beginPath(); g.moveTo(px(k), bot); g.lineTo(px(k), bot + 3); g.stroke();
      if ((k - Math.ceil(x0)) % stepX === 0) label(g, L, `${pow10(k)} ${t("s")}`, k === Math.ceil(x0) ? px(k) + 2 : px(k), bot + 14, { align: k === Math.ceil(x0) ? "left" : "center", color: muted, name: "xtick" });
    }
    for (let k = y0; k <= y1; k += stepY) {
      g.beginPath(); g.moveTo(left - 3, py(k)); g.lineTo(left, py(k)); g.stroke();
      label(g, L, `${pow10(k)} ${t("m")}`, left - 5, py(k) + 4, { align: "right", color: muted, name: "ytick" });
    }
    g.save(); g.beginPath(); g.rect(left, top, right - left, bot - top); g.clip();
    const line = (ly, color, dash, width) => { g.strokeStyle = color; g.setLineDash(dash); g.lineWidth = width; g.beginPath(); lt.forEach((lx, i) => { if (i) g.lineTo(px(lx), py(ly[i])); else g.moveTo(px(lx), py(ly[i])); }); g.stroke(); g.setLineDash([]); g.lineWidth = 1; };
    line(l1, muted, [], 1.5); line(ld, ORANGE, [], 2); line(lN, BLUE, [5, 3], 1.5);
    const tNow = f.ts;
    if (tNow > 0) { g.strokeStyle = ink; g.setLineDash([2, 3]); g.beginPath(); g.moveTo(px(Math.log10(tNow)), top); g.lineTo(px(Math.log10(tNow)), bot); g.stroke(); g.setLineDash([]); }
    for (const p of pts) {
      if (!(p.t > 0) || p.x === 0) continue;
      const cx = px(Math.log10(p.t)), cy = py(Math.log10(Math.abs(p.x))), now = Math.abs(p.t - tNow) <= 1e-12 * tNow;
      g.beginPath(); g.arc(cx, cy, now ? 4.5 : 3, 0, 2 * Math.PI);
      if (p.x < 0) { g.fillStyle = BLUE; g.fill(); } else { g.strokeStyle = BLUE; g.lineWidth = 1.5; g.stroke(); g.lineWidth = 1; }
    }
    g.restore();
  }
  // the legend: rows above the plot; returns the last row's baseline
  function legend(g, L, x, y, w) {
    const ink = css("--ink") || "#222", muted = css("--muted") || "#777";
    const lg = [[ORANGE, t("drift |v_d|·t")], [muted, t("one electron √Var")], [BLUE, t("mean of N: √(Var/N)")], [BLUE, t("● |⟨x⟩| against the current, ○ along it")]];
    let lx = x + 2, ly = y + 28;
    g.font = "11px system-ui, sans-serif";
    for (const [c, s] of lg) {
      const tw = g.measureText(s).width + 18;
      if (lx > x + 2 && lx + tw > x + w) { lx = x + 2; ly += 15; }
      g.fillStyle = c; g.fillRect(lx, ly - 7, 10, 3);
      label(g, L, s, lx + 13, ly, { color: ink, name: "legend" });
      lx += tw + 6;
    }
    return ly;
  }
  function meanPoints(f) {
    if (axis && axis.frames) return axis.frames.map((fr) => ({ t: fr.meta.ts, x: fr.meta.mean ?? 0 })).filter((p) => p.t <= f.ts * (1 + 1e-12));
    return means.filter((p) => p.t <= f.ts * (1 + 1e-12));
  }

  // --- hall: the foil ----------------------------------------------------------------------------------------------
  function drawFoil(g, L, [x, y, w, h], f) {
    const ink = css("--ink") || "#222", muted = css("--muted") || "#777", F = header.foil, m = f.meas || {};
    label(g, L, t("Copper foil {d} µm thick, the field out of the page", { d: fmt(F.d_um, ".3g") }), x + 2, y + 12, { font: "12px system-ui, sans-serif", name: "title" });
    const fx = x + 30, fy = y + 50, fw = w - 60, fh = Math.max(40, h - 120);
    L.foil = [fx, fy, fw, fh];
    g.fillStyle = COPPER; g.fillRect(fx, fy, fw, fh); g.strokeStyle = muted; g.strokeRect(fx, fy, fw, fh);
    // the field: ⊙ marks, their number by B (none at B = 0)
    const nb = Math.round((f.B / F.B_max) * 5);
    g.strokeStyle = muted;
    for (let i = 0; i < nb; i++) for (let j = 0; j < 2; j++) {
      const cx = fx + ((i + 0.5) / nb) * fw, cy = fy + ((j + 1) / 3) * fh;
      g.beginPath(); g.arc(cx, cy, 6, 0, 2 * Math.PI); g.stroke(); g.fillStyle = muted; g.beginPath(); g.arc(cx, cy, 1.5, 0, 2 * Math.PI); g.fill();
    }
    // the current along the foil, the electrons against it
    g.strokeStyle = ink; g.lineWidth = 2; g.beginPath(); g.moveTo(x + 4, fy + fh / 2); g.lineTo(fx - 4, fy + fh / 2); g.stroke();
    g.beginPath(); g.moveTo(fx - 4, fy + fh / 2); g.lineTo(fx - 11, fy + fh / 2 - 5); g.lineTo(fx - 11, fy + fh / 2 + 5); g.closePath(); g.fillStyle = ink; g.fill(); g.lineWidth = 1;
    label(g, L, t("I = {i} A →", { i: fmt(F.I, ".3g") }), x + 4, y + 27, { name: "current" });
    // the edges' charges: the sign of U_H (the −y edge minus the +y edge); their number by |U_H| at this current
    const vh = f.V_H || 0, k = Math.min(9, Math.round(Math.abs(vh) / Math.max(1e-30, Math.abs(F.R_H) * F.I * F.B_max / (F.d_um * 1e-6)) * 9));
    if (k > 0) {
      const lowNeg = vh < 0;  // V(−y) < V(+y): electrons on the −y edge (drawn at the bottom)
      for (let i = 0; i < k; i++) {
        const cx = fx + ((i + 0.5) / k) * fw;
        label(g, L, lowNeg ? "−" : "+", cx, fy + fh + 14, { align: "center", color: lowNeg ? BLUE : ORANGE, font: "14px system-ui, sans-serif", name: "edge" });
        label(g, L, lowNeg ? "+" : "−", cx, fy - 4, { align: "center", color: lowNeg ? ORANGE : BLUE, font: "14px system-ui, sans-serif", name: "edge" });
      }
    }
    const coef = F.free ? t("free-electron −1/(ne)") : t("copper's measured, PHYWE");
    label(g, L, t("B = {b} T   R_H = {r}·10⁻¹¹ m³/C ({c})", { b: fmt(f.B, ".3f"), r: fmt(F.R_H * 1e11, ".4g"), c: coef }), x + 2, fy + fh + 34, { color: muted, name: "coef" });
    label(g, L, t("Hall voltmeter: U_H = {u} µV", { u: m.u_h === undefined ? "—" : fmt(m.u_h, ".4g") }), x + 2, fy + fh + 52, { font: "13px system-ui, sans-serif", name: "reading" });
  }
  // U_H against B over the point's positions (an axis point), the one shown larger
  function drawHallPlot(g, L, [x, y, w, h], f) {
    const ink = css("--ink") || "#222", muted = css("--muted") || "#777";
    label(g, L, t("Hall voltage against the field"), x + 2, y + 12, { font: "12px system-ui, sans-serif", name: "plot_title" });
    const pts = (axis && axis.frames ? axis.frames.map((fr) => fr.meta) : [f]).map((m) => ({ b: m.B, u: m.meas ? m.meas.u_h : null })).filter((p) => p.u !== null && p.u !== undefined);
    const bmax = header.foil.B_max, umax = Math.max(1e-3, ...pts.map((p) => Math.abs(p.u)));
    const left = x + 64, right = x + w - 8, top = y + 26, bot = y + h - 22;
    L.plot = [left, top, right - left, bot - top];
    const neg = pts.some((p) => p.u < 0), lo = neg ? -umax * 1.1 : 0, hi = neg ? 0 : umax * 1.1;
    const px = (b) => left + (b / bmax) * (right - left), py = (u) => bot - ((u - lo) / (hi - lo)) * (bot - top);
    g.strokeStyle = muted; g.strokeRect(left, top, right - left, bot - top);
    for (const b of [0, bmax / 2, bmax]) label(g, L, `${fmt(b, ".3g")} ${t("T")}`, px(b), bot + 14, { align: b === 0 ? "left" : b === bmax ? "right" : "center", color: muted, name: "xtick" });
    for (const u of [lo, (lo + hi) / 2, hi]) label(g, L, `${fmt(u, ".3g")} ${t("µV")}`, left - 4, py(u) + 4, { align: "right", color: muted, name: "ytick" });
    for (const p of pts) {
      const now = Math.abs(p.b - f.B) < 1e-9;
      g.fillStyle = now ? ORANGE : BLUE; g.beginPath(); g.arc(px(p.b), py(p.u), now ? 5 : 3, 0, 2 * Math.PI); g.fill();
    }
    void ink;
  }

  return {
    center,
    quantSafe: QUANT_SAFE,
    overlays: OVERLAYS.map((o) => ({ ...o, label: t(o.label) })),  // i18n-msgids: "the law sampled" "drift and spread against time"
    setOverlay(id, v) { on[id] = !!v; ctx.requestRender && ctx.requestRender(); },
    setAxis(a) { axis = a; ctx.requestRender && ctx.requestRender(); },
    reset() { header = null; curves = null; means = []; axis = null; },
    onHeader(h, blobs) { header = h; curves = blobs && blobs.curves ? blobs.curves : null; means = []; },
    onMessage(meta) { if (meta.type === "mean") means.push({ t: meta.t, x: meta.x }); },
    snapshot() { return { n: means.length }; },
    restore(k) { means.length = k.n; },
    render,
    get shown() { return last; },
  };
}

function niceCeil(x) {
  if (!(x > 0)) return 1e-12;
  const e = Math.floor(Math.log10(x));
  for (const m of [1, 2, 5, 10]) { const v = m * 10 ** e; if (v >= x * (1 - 1e-12)) return v; }
  return 10 ** (e + 1);
}
