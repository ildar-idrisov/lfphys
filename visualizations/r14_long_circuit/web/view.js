// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// r14: the light-second circuit (EX3 electricity design lfphys/sources/explore_EX3_electricity_2026-11-29_design.md §5,
// §6). Drawing only: every number is the run's (the `sample` messages, the frames' maps and currents, the header).
//  - history (header.stage "history"): the circuit drawn as a sketch (the source below, the lamp above, the wires to the
//    left and right, not to scale: said on it) with the computed currents at the lamp, at the source and at the far end;
//    beside it the lamp's current against the time on log-log axes (the thin wires, the line theory, Kirchhoff's lumped
//    laws, the common and the differential currents, the far end's current) and under it the lamp's current ÷ the line
//    theory's; the time shown is a cursor (an axis screen: every computed time a position).
//  - field (header.stage "field"): the energy flux |S| in the plane of the wires as colour (log scale, the header's
//    fixed range), its direction as arrows, each wire as wide as its current at the points the run read it, the source
//    and the lamp; under it the lamp's current against the time (the grid, the thin wires lossless and copper, the line
//    theory) and the wires' currents 2 m from the gaps.
//  - lenz (header.stage "lenz"): the load's voltage against the time, the paper's recursion and its measured levels.
// Side by side when wide, one above the other below 700 px. canvas.__layout: the panels' boxes and every label's box.
import { t, fmt } from "/static/js/i18n.js";
import { css, el, fresh2d, time } from "/static/js/ui.js";

// what the view accepts quantised (registry.view_declarations reads this literal)
export const QUANT_SAFE = { "frame.map": "u8", "frame.ux": "u8", "frame.uz": "u8" };
// the overlays it can toggle (registry.view_declarations reads the ids)
export const OVERLAYS = [
  { id: "line", label: "line theory", default: true },
  { id: "lumped", label: "Kirchhoff's lumped laws", default: true },
  { id: "modes", label: "common and differential currents", default: true },
  { id: "far", label: "current at the far end", default: true },
  { id: "arrows", label: "direction of the energy flux", default: true },
  { id: "wires", label: "wires' currents 2 m from the gaps", default: true },
];

const SUP = { "-": "⁻", "−": "⁻", "0": "⁰", "1": "¹", "2": "²", "3": "³", "4": "⁴", "5": "⁵", "6": "⁶", "7": "⁷", "8": "⁸", "9": "⁹" };
const pow10 = (k) => "10" + String(k).split("").map((c) => SUP[c] || c).join("");
const CAPTION_BAND = 144;  // px under the panels for Watch's caption on a desktop
const C = { lamp: "#e8590c", line: "#1c6dd0", lumped: "#7a7a7a", comm: "#2b8a3e", diff: "#862e9c", far: "#a0522d",
  cu: "#b87333" };
// the energy flux's colours (our own scale: dark blue → violet → orange → pale yellow), for 0 … 1 of the log range
const STOPS = [[0, [12, 14, 40]], [0.3, [70, 30, 120]], [0.55, [170, 50, 110]], [0.78, [240, 120, 40]], [1, [252, 240, 160]]];
function colour(u) {
  u = Math.max(0, Math.min(1, u));
  for (let k = 1; k < STOPS.length; k++) {
    if (u <= STOPS[k][0]) {
      const [a, ca] = STOPS[k - 1], [b, cb] = STOPS[k], f = (u - a) / (b - a);
      return ca.map((x, i) => Math.round(x + f * (cb[i] - x)));
    }
  }
  return STOPS[STOPS.length - 1][1];
}

const PHONE_PX = 430;
let STYLE = false;
function addStyle() {
  if (STYLE) return;
  STYLE = true;
  document.head.append(el("style", {}, `
.r14-c { flex: 1; min-height: 0; }
@media (max-width: 999px) {
  .dm-stage:has(> .r14-c) { aspect-ratio: auto; max-height: none; }
  .dm-stage > .r14-c { flex: none; height: ${PHONE_PX}px; min-height: 0; }
  .dm-stage:has(> .r14-c) > .dm-readouts { position: static; margin: 0; padding: 4px 8px; border: 0;
    border-top: 1px solid var(--line); border-radius: 0; opacity: 1; font-size: 12px; line-height: 1.25;
    grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 2px 10px; }
  .dm-stage:has(> .r14-c) > .dm-readouts > .dm-readout { display: flex; flex-direction: column; min-width: 0; }
  .dm-stage:has(> .r14-c) > .dm-readouts > .dm-readout > span { overflow-wrap: anywhere; }
}`));
}

// a current in the viewer's language with its SI prefix (the value in mA)
function amps(mA) {
  if (mA === null || mA === undefined || !Number.isFinite(mA)) return "—";
  const a = Math.abs(mA);
  // i18n-msgids: "A" "mA" "µA" "nA" "pA"
  if (a >= 1000) return `${fmt(mA / 1000, ".3g")} ${t("A")}`;
  if (a >= 1) return `${fmt(mA, ".3g")} ${t("mA")}`;
  if (a >= 1e-3) return `${fmt(mA * 1e3, ".3g")} ${t("µA")}`;
  if (a >= 1e-6) return `${fmt(mA * 1e6, ".3g")} ${t("nA")}`;
  if (a >= 1e-9) return `${fmt(mA * 1e9, ".3g")} ${t("pA")}`;
  return t("less than 1 pA");
}

export function createView(ctx) {
  addStyle();
  const cv = el("canvas");
  const center = el("div", { class: "canvas-wrap r14-c" }, cv);
  new ResizeObserver(() => ctx.requestRender && ctx.requestRender()).observe(cv);
  const on = Object.fromEntries(OVERLAYS.map((o) => [o.id, o.default]));
  let header = null, samples = [], axis = null, last = null;
  const off = document.createElement("canvas");

  // a label drawn inside the canvas (moved in when it would run past an edge), its box kept for the browser checks
  function label(g, L, s, x, y, { align = "left", color = null, font = "11px system-ui, sans-serif", name = "", maxw = null } = {}) {
    let size = parseFloat(font) || 11;
    const fam = font.replace(/^[\d.]+px\s*/, "");
    const lim = Math.min(maxw || L.w - 4, L.w - 4);
    g.font = font;
    while (g.measureText(s).width > lim && size > 9) { size -= 0.5; g.font = `${size}px ${fam}`; }
    if (g.measureText(s).width > lim) { while (s.length > 2 && g.measureText(s + "…").width > lim) s = s.slice(0, -1); s += "…"; }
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
    const L = { w: W, h: H, labels: [], stage: header ? header.stage : null, screen: ctx.screen || "live" };
    if (header) {
      const Hp = ctx.screen === "watch" && W >= 700 ? H - CAPTION_BAND : H;
      if (header.stage === "history") drawHistory(g, L, W, Hp, frame);
      else if (header.stage === "field") drawField(g, L, W, Hp, frame, blobs || (ctx.frameBlobs ? ctx.frameBlobs() : null) || {});
      else drawLenz(g, L, W, Hp, frame);
    }
    cv.__layout = L;
    last = frame;
  }

  // the sample shown: an axis point's frame, else the latest sample fed
  function shownIndex(frame) {
    if (axis && axis.frames && axis.frames[axis.i] && axis.frames[axis.i].meta) return axis.frames[axis.i].meta.k;
    if (frame && Number.isInteger(frame.k)) return frame.k;
    return samples.length - 1;
  }
  const upTo = (k) => (axis ? samples.length : Math.min(samples.length, k + 1));

  // --- shared: axes ------------------------------------------------------------------------------------------------
  function frameBox(g, [x, y, w, h]) {
    g.strokeStyle = css("--line") || "#ccc"; g.lineWidth = 1; g.strokeRect(x + 0.5, y + 0.5, w - 1, h - 1);
  }
  function series(g, pts, xf, yf, color, { dash = [], width = 1.6 } = {}) {
    g.strokeStyle = color; g.lineWidth = width; g.setLineDash(dash); g.beginPath();
    let pen = false;
    for (const [a, b] of pts) {
      if (!Number.isFinite(a) || !Number.isFinite(b)) { pen = false; continue; }
      const X = xf(a), Y = yf(b);
      if (pen) g.lineTo(X, Y); else g.moveTo(X, Y);
      pen = true;
    }
    g.stroke(); g.setLineDash([]); g.lineWidth = 1;
  }

  // --- history -------------------------------------------------------------------------------------------------------
  function drawHistory(g, L, W, H, frame) {
    const wide = W >= 700;
    const sk = wide ? [6, 6, Math.round(W * 0.34) - 9, H - 12] : [6, 6, W - 12, Math.round(H * 0.34) - 6];
    const pl = wide ? [Math.round(W * 0.34) + 3, 6, W - Math.round(W * 0.34) - 9, H - 12] : [6, Math.round(H * 0.34) + 3, W - 12, H - Math.round(H * 0.34) - 9];
    L.panels = { sketch: sk, plot: pl };
    const k = shownIndex(frame), s = samples[k] || null;
    drawSketch(g, L, sk, s);
    drawHistoryPlot(g, L, pl, k);
  }

  function drawSketch(g, L, [x, y, w, h], s) {
    const ink = css("--ink") || "#222", muted = css("--muted") || "#777";
    frameBox(g, [x, y, w, h]);
    const B = header.bench;
    const tl = s ? time(s.t, 3) : "—";
    label(g, L, t("t = {time} after switching on", { time: tl }), x + 8, y + 18, { font: "bold 13px system-ui, sans-serif", name: "time", maxw: w - 12 });
    // the circuit (a sketch, not to scale): the source in the lower wire, the lamp in the upper wire, the far ends
    const cx = x + w / 2, top = y + 44 + (h - 60) * 0.18, bot = y + 44 + (h - 60) * 0.62, xl = x + 14, xr = x + w - 14;
    const v = s ? s.v : {};
    const width = (mA) => (Number.isFinite(mA) ? Math.max(1.2, Math.min(7, 1.2 + 1.6 * Math.max(0, Math.log10(Math.abs(mA) / 1e-4)))) : 1.2);
    g.strokeStyle = C.cu;
    g.lineWidth = width(v.i_lamp); g.beginPath(); g.moveTo(xl, top); g.lineTo(cx - 12, top); g.moveTo(cx + 12, top); g.lineTo(xr, top); g.stroke();
    const isrc = v.i_diff !== undefined && v.i_comm !== undefined ? v.i_diff + v.i_comm : null;
    g.lineWidth = width(isrc); g.beginPath(); g.moveTo(xl, bot); g.lineTo(cx - 10, bot); g.moveTo(cx + 10, bot); g.lineTo(xr, bot); g.stroke();
    // the far ends (dashed: half a light-second away) with their current
    const far = s && s.x ? (Number.isFinite(s.x.far_tw) ? s.x.far_tw : s.x.far_tl) : null;
    g.lineWidth = width(far); g.setLineDash([4, 4]);
    g.beginPath(); g.moveTo(xl, top); g.lineTo(xl, bot); g.moveTo(xr, top); g.lineTo(xr, bot); g.stroke(); g.setLineDash([]); g.lineWidth = 1;
    // the lamp: its glass dark unless the run's filament gives light
    const lm = v.lumens;
    const glow = Number.isFinite(lm) && lm > 1e-3 ? Math.min(1, Math.log10(lm / 1e-3) / 5) : 0;
    g.fillStyle = glow > 0 ? `rgba(255,${Math.round(200 + 40 * glow)},80,${0.25 + 0.7 * glow})` : (css("--canvas") || "#fff");
    g.strokeStyle = ink; g.beginPath(); g.arc(cx, top, 11, 0, 2 * Math.PI); g.fill(); g.stroke();
    g.beginPath(); g.moveTo(cx - 7, top - 7); g.lineTo(cx + 7, top + 7); g.moveTo(cx + 7, top - 7); g.lineTo(cx - 7, top + 7); g.stroke();
    // the source (a battery's symbol)
    g.strokeStyle = ink; g.lineWidth = 2; g.beginPath(); g.moveTo(cx - 4, bot - 12); g.lineTo(cx - 4, bot + 12); g.stroke();
    g.lineWidth = 4; g.beginPath(); g.moveTo(cx + 4, bot - 6); g.lineTo(cx + 4, bot + 6); g.stroke(); g.lineWidth = 1;
    // the lamp's current by the thin wires; where they are not computed (lossless wires after 1 s), the line theory's
    const lampText = Number.isFinite(v.i_lamp) ? t("lamp {i}", { i: amps(v.i_lamp) })
      : Number.isFinite(v.i_tl) ? t("lamp {i} (line theory)", { i: amps(v.i_tl) }) : t("lamp {i}", { i: "—" });
    label(g, L, lampText, cx, top - 16, { align: "center", name: "lamp", color: C.lamp });
    label(g, L, t("source {i}", { i: amps(isrc) }), cx, bot + 26, { align: "center", name: "source" });
    label(g, L, t("far end"), xr - 4, top + 26, { align: "right", name: "far", color: C.far });
    if (Number.isFinite(far)) label(g, L, amps(far), xr - 4, top + 40, { align: "right", name: "far_i", color: C.far });
    g.strokeStyle = muted; g.setLineDash([2, 3]); g.beginPath(); g.moveTo(cx, top + 12); g.lineTo(cx, bot - 13); g.stroke(); g.setLineDash([]);
    label(g, L, t("{d} m", { d: fmt(B.D, "g") }), cx + 5, (top + bot) / 2 + 4, { name: "gap", color: muted });
    label(g, L, t("← half a light-second · not to scale · half a light-second →"), x + w / 2, bot + 44, { align: "center", color: muted, name: "scale", maxw: w - 12 });
    // the run's key values
    let yy = bot + 64;   // the rows only where the panel has room under the circuit (none on a phone's short sketch)
    const rows = [];
    if (Number.isFinite(v.ratio)) rows.push(t("lamp ÷ line theory {r}", { r: fmt(v.ratio, ".3f") }));
    if (Number.isFinite(v.e_lamp)) rows.push(t("energy received {e} µJ", { e: fmt(v.e_lamp, ".3g") }));
    if (Number.isFinite(v.dT_lamp)) rows.push(t("filament warmed by at most {d} mK", { d: fmt(v.dT_lamp, ".3g") }));
    if (Number.isFinite(v.T_fil)) rows.push(t("filament {T} K by the line theory, {lm} lm", { T: fmt(v.T_fil, ".4g"), lm: fmt(v.lumens, ".3g") }));
    if (s && s.method) rows.push(s.method === "spectral" ? t("thin wires: infinite wires (spectral)") : s.method === "moments" ? t("thin wires: the finite loop (moments)") : t("thin wires: not computed after the first reflection"));
    for (const r of rows) { if (yy > y + h - 6) break; label(g, L, r, x + 8, yy, { name: "row", maxw: w - 12, color: muted }); yy += 15; }
  }

  function drawHistoryPlot(g, L, [x, y, w, h], k) {
    const ink = css("--ink") || "#222", muted = css("--muted") || "#777";
    const n = upTo(k), S = samples.slice(0, n).filter(Boolean);
    const all = samples.filter(Boolean);
    const h1 = Math.round(h * 0.64), p1 = [x, y, w, h1 - 4], p2 = [x, y + h1 + 2, w, h - h1 - 2];
    L.plots = { currents: p1, ratio: p2 };
    frameBox(g, p1); frameBox(g, p2);
    const padL = 44, padB = 18, padT = 18;
    const X0 = x + padL, X1 = x + w - 8;
    const lt0 = -9, lt1 = 4;
    const xf = (s) => X0 + ((Math.log10(s) - lt0) / (lt1 - lt0)) * (X1 - X0);
    // the current scale: from the run's values (all samples: the axis's whole point)
    const keys = ["i_lamp", "i_tl"].concat(on.lumped ? ["i_lumped"] : [], on.modes ? ["i_comm", "i_diff"] : [], on.far ? ["i_far_tl", "i_far_tw"] : []);
    let hi = -Infinity;
    for (const s of all) for (const kk of keys) { const v = s.v[kk]; if (Number.isFinite(v) && v > 0) hi = Math.max(hi, Math.log10(v)); }
    if (!Number.isFinite(hi)) hi = 1;
    const top = Math.ceil(hi + 0.2), bottom = top - 7;
    const Y0 = p1[1] + padT, Y1 = p1[1] + p1[3] - padB;
    const yf = (v) => Y1 - ((Math.log10(v) - bottom) / (top - bottom)) * (Y1 - Y0);
    // grid and ticks
    g.strokeStyle = css("--line") || "#ddd"; g.fillStyle = muted;
    for (let e = lt0; e <= lt1; e++) {
      const X = X0 + ((e - lt0) / (lt1 - lt0)) * (X1 - X0);
      g.beginPath(); g.moveTo(X, Y0); g.lineTo(X, p2[1] + p2[3] - padB); g.stroke();
      // the first tick's label starts at the axis (never under the y axis's labels)
      if ((e - lt0) % (w < 500 ? 3 : 1) === 0) label(g, L, pow10(e), e === lt0 ? X + 1 : X, p2[1] + p2[3] - 4, { align: e === lt0 ? "left" : "center", color: muted, name: "xtick" });
    }
    for (let e = bottom; e <= top; e++) {
      const Y = Y1 - ((e - bottom) / (top - bottom)) * (Y1 - Y0);
      g.beginPath(); g.moveTo(X0, Y); g.lineTo(X1, Y); g.stroke();
      if ((e - bottom) % (h1 < 220 ? 2 : 1) === 0) label(g, L, pow10(e), X0 - 4, Y + 4, { align: "right", color: muted, name: "ytick" });
    }
    label(g, L, t("current, mA (log scale) · time, s (log scale)"), X0 + 2, p1[1] + 13, { color: muted, name: "axes", maxw: w - padL - 10 });
    // the hand-over at 1 s
    const Xs = xf(header.bench.t_switch);
    g.strokeStyle = muted; g.setLineDash([2, 3]); g.beginPath(); g.moveTo(Xs, Y0); g.lineTo(Xs, Y1); g.stroke(); g.setLineDash([]);
    // a value below the scale's bottom (or not positive: a log scale) is not drawn, never pinned to the edge
    const pts = (kk, src = "v") => S.map((s) => [s.t, src === "v" ? s.v[kk] : s.x ? s.x[kk] : NaN]).map(([a, b]) => [a, Number.isFinite(b) && b >= 10 ** bottom ? b : NaN]);
    const yfc = (v) => Math.max(Y0, Math.min(Y1, yf(v)));
    g.save(); g.beginPath(); g.rect(X0, Y0, X1 - X0, Y1 - Y0); g.clip();
    if (on.far) { series(g, pts("i_far_tl"), xf, yfc, C.far, { dash: [5, 3], width: 1.2 }); series(g, pts("i_far_tw"), xf, yfc, C.far, { width: 2.2 }); }
    if (on.modes) { series(g, pts("i_diff"), xf, yfc, C.diff, { width: 1.2 }); series(g, pts("i_comm"), xf, yfc, C.comm, { width: 1.2 }); }
    if (on.lumped) series(g, pts("i_lumped"), xf, yfc, C.lumped, { dash: [2, 3], width: 1.6 });
    if (on.line) series(g, pts("i_tl"), xf, yfc, C.line, { dash: [7, 4], width: 1.8 });
    series(g, pts("i_lamp"), xf, yfc, C.lamp, { width: 2.6 });
    g.restore();
    // legend
    const leg = [[C.lamp, t("lamp: thin wires")]];
    if (on.line) leg.push([C.line, t("line theory")]);
    if (on.lumped) leg.push([C.lumped, t("Kirchhoff (lumped)")]);
    if (on.modes) leg.push([C.diff, t("differential")], [C.comm, t("common")]);
    if (on.far && header.wires === "copper") leg.push([C.far, t("far end")]);
    let lx = X0 + 4, ly = Y0 + 12;
    for (const [c, s] of leg) {
      g.font = "11px system-ui, sans-serif";
      const wd = g.measureText(s).width + 22;
      if (lx + wd > X1) { lx = X0 + 4; ly += 14; }
      g.fillStyle = c; g.fillRect(lx, ly - 7, 12, 3);
      label(g, L, s, lx + 15, ly, { name: "legend", color: ink });
      lx += wd + 6;
    }
    // the ratio lamp ÷ line theory
    const R0 = p2[1] + 14, R1 = p2[1] + p2[3] - padB, rmax = 1.2;
    const yr = (r) => R1 - (Math.max(0, Math.min(rmax, r)) / rmax) * (R1 - R0);
    g.strokeStyle = css("--line") || "#ddd";
    for (const r of [0, 0.5, 1]) { const Y = yr(r); g.beginPath(); g.moveTo(X0, Y); g.lineTo(X1, Y); g.stroke(); label(g, L, fmt(r, ".1f"), X0 - 4, Y + 4, { align: "right", color: muted, name: "rtick" }); }
    series(g, S.map((s) => [s.t, s.v.ratio]), xf, yr, C.lamp, { width: 2.2 });
    label(g, L, t("lamp's current ÷ the line theory's"), X0 + 4, p2[1] + 12, { color: muted, name: "ratio", maxw: w - padL - 10 });
    // the cursor
    const s = samples[k];
    if (s) {
      const X = xf(s.t);
      g.strokeStyle = ink; g.lineWidth = 1; g.beginPath(); g.moveTo(X, Y0); g.lineTo(X, R1); g.stroke();
      const dot = (v, c) => { if (Number.isFinite(v) && v > 0) { g.fillStyle = c; g.beginPath(); g.arc(X, yfc(v), 3.5, 0, 2 * Math.PI); g.fill(); } };
      if (on.line) dot(s.v.i_tl, C.line);
      dot(s.v.i_lamp, C.lamp);
      if (Number.isFinite(s.v.ratio)) { g.fillStyle = C.lamp; g.beginPath(); g.arc(X, yr(s.v.ratio), 3.5, 0, 2 * Math.PI); g.fill(); }
    }
    if (header.wires === "lossless") label(g, L, t("after 1 s: the line theory only (the thin wires end at the first reflection)"), X1 - 4, Y1 - 6, { align: "right", color: muted, name: "after", maxw: (X1 - X0) * 0.6 });
  }

  // --- field ---------------------------------------------------------------------------------------------------------
  function drawField(g, L, W, H, frame, b) {
    const wide = W >= 700;
    const mh = wide ? Math.round(H * 0.6) : Math.round(H * 0.55);
    const mp = [6, 6, W - 12, mh - 9], pp = [6, mh + 3, W - 12, H - mh - 9];
    L.panels = { map: mp, plot: pp };
    drawMap(g, L, mp, frame, b);
    drawFieldPlot(g, L, pp, frame);
  }

  function drawMap(g, L, [x, y, w, h], f, b) {
    const ink = css("--ink") || "#222", muted = css("--muted") || "#777";
    const B = header.bench, xs = B.xs, zs = B.zs;
    const x0 = xs[0] - (xs[1] - xs[0]) / 2, x1 = xs[xs.length - 1] + (xs[1] - xs[0]) / 2;
    const z0 = zs[0] - (zs[1] - zs[0]) / 2, z1 = zs[zs.length - 1] + (zs[1] - zs[0]) / 2;
    const sc = Math.min((w - 70) / (x1 - x0), (h - 34) / (z1 - z0));
    const mw = (x1 - x0) * sc, mhh = (z1 - z0) * sc, ox = x + (w - mw) / 2, oy = y + 20;
    const X = (v) => ox + (v - x0) * sc, Z = (v) => oy + (z1 - v) * sc;
    L.map = [ox, oy, mw, mhh];
    g.fillStyle = "#0c0e28"; g.fillRect(ox, oy, mw, mhh);
    const nx = f && f.nx, ny = f && f.ny, map = b && b.map;
    if (map && nx && ny && map.length === nx * ny) {
      const [lo, hi] = B.s_log;
      off.width = nx; off.height = ny;
      const img = new ImageData(nx, ny);
      for (let r = 0; r < ny; r++) {
        const src = (ny - 1 - r) * nx;
        for (let c = 0; c < nx; c++) {
          const v = map[src + c], u = (v - lo) / (hi - lo), d = (r * nx + c) * 4, col = colour(u);
          img.data[d] = col[0]; img.data[d + 1] = col[1]; img.data[d + 2] = col[2]; img.data[d + 3] = 255;
        }
      }
      off.getContext("2d").putImageData(img, 0, 0);
      g.imageSmoothingEnabled = false;
      g.drawImage(off, ox, oy, mw, mhh);
    }
    // the arrows of the flux's direction
    if (on.arrows && b && b.ux && b.uz && f && f.an) {
      const [ay, axn] = f.an, e = B.arrow_every, dxc = xs[1] - xs[0];
      g.strokeStyle = "rgba(255,255,255,0.75)"; g.lineWidth = 1;
      for (let r = 0; r < ay; r++) for (let c = 0; c < axn; c++) {
        const ux = b.ux[r * axn + c], uz = b.uz[r * axn + c];
        if (!ux && !uz) continue;
        const cxp = X(xs[Math.floor(e / 2) + c * e]), czp = Z(zs[Math.floor(e / 2) + r * e]), len = e * dxc * sc * 0.42;
        const ex = cxp + ux * len, ez = czp - uz * len;
        g.beginPath(); g.moveTo(cxp - ux * len, czp + uz * len); g.lineTo(ex, ez);
        const a = Math.atan2(-(uz), ux);
        g.lineTo(ex - 4 * Math.cos(a - 0.5), ez - 4 * Math.sin(a - 0.5)); g.moveTo(ex, ez); g.lineTo(ex - 4 * Math.cos(a + 0.5), ez - 4 * Math.sin(a + 0.5));
        g.stroke();
      }
    }
    // the wires, each segment as wide as its current (the header's unit scale: mA)
    const along = B.along, full = Math.max(1e-9, B.tem_mA * 2.5);
    const wire = (vals, z) => {
      for (let j = 0; j + 1 < along.length; j++) {
        const i = vals ? Math.abs(0.5 * ((vals[j] || 0) + (vals[j + 1] || 0))) : 0;
        g.strokeStyle = C.cu; g.lineWidth = 1.5 + 7 * Math.min(1, i / full);
        g.beginPath(); g.moveTo(X(B.xc + along[j]), Z(z)); g.lineTo(X(B.xc + along[j + 1]), Z(z)); g.stroke();
      }
      g.lineWidth = 1.5; g.strokeStyle = C.cu;
      g.beginPath(); g.moveTo(ox, Z(z)); g.lineTo(X(B.xc + along[0]), Z(z)); g.moveTo(X(B.xc + along[along.length - 1]), Z(z)); g.lineTo(ox + mw, Z(z)); g.stroke();
    };
    wire(f ? f.top : null, B.zt); wire(f ? f.bottom : null, B.zb); g.lineWidth = 1;
    // the source and the lamp
    g.fillStyle = "#fff"; g.strokeStyle = ink;
    g.beginPath(); g.arc(X(B.xc), Z(B.zt), 7, 0, 2 * Math.PI); g.fill(); g.stroke();
    g.fillRect(X(B.xc) - 4, Z(B.zb) - 7, 8, 14); g.strokeRect(X(B.xc) - 4, Z(B.zb) - 7, 8, 14);
    label(g, L, t("lamp"), X(B.xc) + 10, Z(B.zt) - 8, { color: "#fff", name: "lamp" });
    label(g, L, t("source"), X(B.xc) + 10, Z(B.zb) + 18, { color: "#fff", name: "source" });
    // the scale: 1 m
    const sx0 = ox + 8, sy0 = oy + mhh - 8;
    g.strokeStyle = "#fff"; g.lineWidth = 2; g.beginPath(); g.moveTo(sx0, sy0); g.lineTo(sx0 + sc, sy0); g.stroke(); g.lineWidth = 1;
    label(g, L, t("1 m"), sx0 + sc + 4, sy0 + 4, { color: "#fff", name: "scale" });
    // the title and the colour scale
    label(g, L, t("t = {time} · energy flux |S| in the plane of the wires", { time: time(f && Number.isFinite(f.t) ? f.t : ctxT(), 3) }), x + 2, y + 13, { name: "title", maxw: w - 4, font: "bold 12px system-ui, sans-serif" });
    const cbx = ox + mw + 10, cbw = 10, cby = oy, cbh = mhh;
    if (cbx + cbw + 40 <= x + w) {
      for (let r = 0; r < cbh; r++) { const col = colour(1 - r / cbh); g.fillStyle = `rgb(${col[0]},${col[1]},${col[2]})`; g.fillRect(cbx, cby + r, cbw, 1); }
      const [lo, hi] = B.s_log;
      label(g, L, pow10(hi), cbx + cbw + 3, cby + 9, { color: muted, name: "cb" });
      label(g, L, pow10(lo), cbx + cbw + 3, cby + cbh, { color: muted, name: "cb" });
      label(g, L, t("W/m²"), cbx + cbw + 3, cby + cbh / 2, { color: muted, name: "cb" });
    }
  }
  function ctxT() { return ctx.time ? ctx.time() : 0; }

  function drawFieldPlot(g, L, [x, y, w, h], f) {
    const ink = css("--ink") || "#222", muted = css("--muted") || "#777";
    frameBox(g, [x, y, w, h]);
    const k = f && Number.isInteger(f.k) ? f.k : samples.length - 1;
    const S = samples.slice(0, Math.max(0, k + 1)).filter(Boolean);
    const B = header.bench;
    const padL = 46, padB = 18, padT = 26;
    const X0 = x + padL, X1 = x + w - 10, Y0 = y + padT, Y1 = y + h - padB;
    const tEnd = B.t_end;
    const xf = (s) => X0 + (s / tEnd) * (X1 - X0);
    // one fixed scale for the whole run (no jumps while it plays): 2.1 × the line theory's current from the header
    const hi = B.tem_mA * 2.1;
    const yf = (v) => Y1 - (Math.max(-0.02 * hi, Math.min(hi, v)) / hi) * (Y1 - Y0);
    g.strokeStyle = css("--line") || "#ddd";
    const nsStep = w < 500 ? 20 : 10;
    for (let ns = 0; ns <= tEnd * 1e9 + 1e-6; ns += nsStep) {
      const X = xf(ns * 1e-9); g.beginPath(); g.moveTo(X, Y0); g.lineTo(X, Y1); g.stroke();
      label(g, L, t("{n} ns", { n: fmt(ns, "g") }), ns === 0 ? X + 1 : X, y + h - 4, { align: ns === 0 ? "left" : "center", color: muted, name: "xtick" });
    }
    const step = niceStep(hi / 4);
    for (let v = 0; v <= hi + 1e-12; v += step) { const Y = yf(v); g.beginPath(); g.moveTo(X0, Y); g.lineTo(X1, Y); g.stroke(); label(g, L, fmt(v, ".3g"), X0 - 4, Y + 4, { align: "right", color: muted, name: "ytick" }); }
    label(g, L, t("lamp's current, mA"), X0 + 2, y + 13, { color: muted, name: "axes" });
    // the line theory's level (the TEM plateau) and the curves
    if (on.line) { g.strokeStyle = C.line; g.setLineDash([7, 4]); g.beginPath(); g.moveTo(X0, yf(B.tem_mA)); g.lineTo(X1, yf(B.tem_mA)); g.stroke(); g.setLineDash([]); }
    if (on.wires) {
      series(g, S.map((s) => [s.t, s.v.i_bot2]), xf, yf, C.lumped, { width: 1.2, dash: [3, 3] });
      series(g, S.map((s) => [s.t, -s.v.i_top2]), xf, yf, C.far, { width: 1.2, dash: [3, 3] });
    }
    series(g, S.map((s) => [s.t, s.v.i_cu]), xf, yf, C.cu, { width: 1.4, dash: [2, 2] });
    series(g, S.map((s) => [s.t, s.v.i_tw]), xf, yf, C.line, { width: 1.4 });
    series(g, S.map((s) => [s.t, s.v.i_lamp]), xf, yf, C.lamp, { width: 2.4 });
    const leg = [[C.lamp, t("grid (Maxwell)")], [C.line, t("thin wires, lossless")], [C.cu, t("thin wires, copper")]];
    if (on.line) leg.push([C.line, t("line theory (dashed)")]);
    if (on.wires) leg.push([C.lumped, t("lower wire 2 m away")], [C.far, t("upper wire 2 m away (sign reversed)")]);
    let lx = X0 + 4, ly = Y0 + 10;
    for (const [c, s] of leg) {
      g.font = "11px system-ui, sans-serif";
      const wd = g.measureText(s).width + 22;
      if (lx + wd > X1) { lx = X0 + 4; ly += 14; }
      g.fillStyle = c; g.fillRect(lx, ly - 7, 12, 3);
      label(g, L, s, lx + 15, ly, { name: "legend", color: ink });
      lx += wd + 6;
    }
  }

  // --- lenz ----------------------------------------------------------------------------------------------------------
  function drawLenz(g, L, W, H, frame) {
    const ink = css("--ink") || "#222", muted = css("--muted") || "#777";
    const p = [6, 6, W - 12, H - 12];
    L.panels = { plot: p };
    frameBox(g, p);
    const B = header.bench, k = frame && Number.isInteger(frame.k) ? frame.k : samples.length - 1;
    const S = samples.slice(0, Math.max(0, k + 1)).filter(Boolean);
    const [x, y, w, h] = p, padL = 40, padB = 20, padT = 40;
    const X0 = x + padL, X1 = x + w - 10, Y0 = y + padT, Y1 = y + h - padB;
    const xf = (s) => X0 + (s / B.end) * (X1 - X0), vmax = 3.0, yf = (v) => Y1 - (v / vmax) * (Y1 - Y0);
    g.strokeStyle = css("--line") || "#ddd";
    for (let ns = 0; ns <= B.end * 1e9 + 1e-6; ns += 88) {
      const X = xf(ns * 1e-9); g.beginPath(); g.moveTo(X, Y0); g.lineTo(X, Y1); g.stroke();
      if (w >= 500 || (ns / 88) % 2 === 0) label(g, L, t("{n} ns", { n: fmt(ns, "g") }), ns === 0 ? X + 1 : X, y + h - 5, { align: ns === 0 ? "left" : "center", color: muted, name: "xtick" });
    }
    for (let v = 0; v <= vmax + 1e-9; v += 0.5) { const Y = yf(v); g.beginPath(); g.moveTo(X0, Y); g.lineTo(X1, Y); g.stroke(); label(g, L, fmt(v, ".1f"), X0 - 4, Y + 4, { align: "right", color: muted, name: "ytick" }); }
    label(g, L, t("load's voltage, V · every 88 ns a round trip of the two 10 m cables"), x + 8, y + 14, { name: "title", maxw: w - 16, font: "bold 12px system-ui, sans-serif" });
    if (B.measured) {
      for (const [v, s] of [[B.measured.first, t("measured: «1.5 V»")], [B.measured.final, t("measured: «approximately 2.5 V»")]]) {
        g.strokeStyle = C.comm; g.setLineDash([2, 4]); g.beginPath(); g.moveTo(X0, yf(v)); g.lineTo(X1, yf(v)); g.stroke(); g.setLineDash([]);
        label(g, L, s, X1 - 4, yf(v) - 4, { align: "right", color: C.comm, name: "measured" });
      }
    }
    if (on.line) series(g, S.map((s) => [s.t, s.v.v_rec]), xf, yf, C.line, { dash: [7, 4], width: 1.6 });
    series(g, S.map((s) => [s.t, s.v.v_load]), xf, yf, C.lamp, { width: 2.4 });
    let lx = X0 + 4;
    for (const [c, s] of [[C.lamp, t("circuit solver (line theory)")]].concat(on.line ? [[C.line, t("the paper's recursion")]] : [])) {
      g.fillStyle = c; g.fillRect(lx, y + 27, 12, 3); label(g, L, s, lx + 15, y + 31, { name: "legend", color: ink }); g.font = "11px system-ui, sans-serif"; lx += g.measureText(s).width + 30;
    }
  }

  return {
    center,
    quantSafe: QUANT_SAFE,
    // i18n-msgids: "line theory" "Kirchhoff's lumped laws" "common and differential currents" "current at the far end" "direction of the energy flux" "wires' currents 2 m from the gaps"
    overlays: OVERLAYS.map((o) => ({ ...o, label: t(o.label) })),
    setOverlay(id, v) { on[id] = !!v; ctx.requestRender && ctx.requestRender(); },
    setAxis(a) { axis = a; ctx.requestRender && ctx.requestRender(); },
    reset() { header = null; samples = []; axis = null; },
    onHeader(h) { header = h; samples = []; },
    onMessage(meta) { if (meta.type === "sample" && Number.isInteger(meta.k)) samples[meta.k] = meta; },
    snapshot() { return { n: samples.length }; },
    restore(k) { samples.length = k.n; },
    render,
    get shown() { return last; },
  };
}

function niceStep(x) {
  if (!(x > 0)) return 1;
  const e = Math.floor(Math.log10(x));
  for (const m of [1, 2, 5, 10]) { const v = m * 10 ** e; if (v >= x * (1 - 1e-12)) return v; }
  return 10 ** (e + 1);
}
