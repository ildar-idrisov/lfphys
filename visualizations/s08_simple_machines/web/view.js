// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// S08's view (AB4 design lfphys/sources/explore_AB4_2026-12-19_design.md §4.3, step W08): the bench drawn to scale by the
// shared schematic's bodies (player/js/schematic.js, step F-S5: lever, masses, pulley, rope, incline, block,
// dynamometer, dimension) from the header's bench and the frame's state.bodies, and for the incline the dynamometer's
// pointer against the time from the run's own samples (`trace`, every 1/250 s) up to the moment shown. The layouts follow
// the engine's conventions as visualizations/RULES.md maps them (a pull's direction from the upward vertical → the
// dynamometer's axis 90° − direction; the frame's angles in radians; positions along the lever from its middle) and
// state every moving body's travel. Drawing only: every number is the run's. `canvas.__layout` says what was drawn where,
// for tests/s08_screens.mjs.
import { t } from "/static/js/i18n.js";
import { css, el, fmt, fresh2d } from "/static/js/ui.js";
import { createSchematic } from "/static/js/schematic.js";

// what the view accepts quantised (registry.view_declarations reads this literal)
export const QUANT_SAFE = { "trace.s": "u16:col" };
export const OVERLAYS = [
  { id: "plot", label: "the plot", default: true },
];
// i18n-msgids: "the plot"

const PHONE_SCH = 200, PHONE_PLOT = 120;
const WATCH_BAND = 150;   // px under the view in Watch on a wide screen: the caption's place
const C_PTR = "#1971c2", C_MEAN = "#e8590c";
const DYN = { school_5n: { length_m: 0.15, width_m: 0.036 }, school_4n: { length_m: 0.15, width_m: 0.03 } };
const R = 0.025;          // LD 340 911's radius (m): the header's bench.radius

// --- the layouts (grid units, y down; sizes in metres at scale.m) ----------------------------------------------------
function dynPart(id, B, extra) {
  const d = B.dyn || {}, g = DYN[d.key] || DYN.school_5n;
  return { id, kind: "dynamometer", range_N: d.range, division_N: d.division, length_m: g.length_m, width_m: g.width_m,
           scale_m: d.scale_length, rod_m: 0.03, label: "F", ...extra };
}

export function leverLayout(B) {
  const M = 10, xp = B.pivot_x, holes = B.holes, Lv = B.lever;
  const hole = (x) => holes.findIndex((h) => Math.abs(h - x) < 1e-9);
  const kLoad = hole(xp + B.arm), kDyn = hole(0.5), phis = B.phis || [0];
  const pmin = Math.min(...phis), pmax = Math.max(...phis);
  const tr = pmax > pmin ? { travel_rad: [Math.PI / 2 - (pmax * Math.PI) / 180, Math.PI / 2 - (pmin * Math.PI) / 180] } : {};
  return {
    points: { o: [xp * M, 0], s0: [xp * M, 2.6] },
    parts: [
      { id: "Lv", kind: "lever", at: "o", stand: "s0", length_m: Lv.draw_length, height_m: Lv.draw_height, pivot_m: xp,
        pin_r_m: Lv.pin_r, hole_d_m: Lv.hole_d, holes_m: holes, com: true, numbers: true, label: "3B" },
      { id: "W", kind: "masses", hang: { part: "Lv", anchor: `h${kLoad}` }, n: B.n_weights, mass_g: 50, hanger_g: 0,
        disc_d_m: 0.03, disc_t_m: 0.008, rod_m: 0.04, line_m: 0.03, side: -1 },
      // its name and range on its left side, over the arm: on the right it ran off the canvas (review R-W08 F-17)
      dynPart("D", B, { hook: { part: "Lv", anchor: `h${kDyn}` }, axis: 90 - pmin, side: -1, ...tr }),
      { id: "a", kind: "dimension", from: { part: "Lv", anchor: "pivot" }, to: { part: "Lv", anchor: `h${kLoad}` },
        along: "x", offset_m: -0.05, text: "a" },
      { id: "l", kind: "dimension", from: { part: "Lv", anchor: "pivot" }, to: { part: "Lv", anchor: `h${kDyn}` },
        along: "x", offset_m: -0.16, text: "l" },
    ],
    wires: [], scale: { m: M }, margin: 1.4,
  };
}

// the placement takes every combination of the bodies' travels (schematic.js bodyPoses): the load at its highest with the
// dynamometer at its full range and the hand not yet moved must still leave the rope clear of the sheaves, so the hand
// and the blocks stand far enough apart for that (a drawing's margin, no physics)
export function pulleyLayout(B) {
  const M = 20, r = (B.radius || R) * M, n = B.n || 1, top = -3.2, hs = B.hs || [0.05];
  const hmax = Math.max(...hs, 0.1), weights = { n: Math.max(1, Math.round(B.load_kg / 0.1)), mass_g: 100, hanger_g: 0,
    disc_d_m: 0.03, disc_t_m: 0.012, rod_m: 0.06, side: -1 };
  if (B.machine === "fixed") {
    return { points: { fx: [0, 0], ceil: [0, top], wl: [-r, 3.4], hand: [r, 7.0] },
      parts: [{ id: "F", kind: "pulley", at: "fx", radius_m: B.radius, mount: "ceil", label: "" },
              { id: "W", kind: "masses", at: "wl", ...weights, travel_m: [[0, 0], [0, hmax]] },
              dynPart("D", B, { handle: "hand", axis: -90, travel_m: [[0, 0], [0, -hmax]] }),
              { id: "R", kind: "rope", path: [{ part: "W", anchor: "top" }, { pulley: "F", turn: "cw" }, { part: "D", anchor: "hook" }] }],
      wires: [], scale: { m: M }, margin: 1.4 };
  }
  if (B.machine === "movable") {
    return { points: { mv: [0, 2.4], ceil: [-r, top], hand: [r, -6.6] },
      parts: [{ id: "Mv", kind: "pulley", at: "mv", radius_m: B.radius, label: "", side: -1, travel_m: [[0, 0], [0, hmax]] },
              { id: "W", kind: "masses", hang: { part: "Mv", anchor: "hook" }, ...weights },
              dynPart("D", B, { handle: "hand", axis: 90, travel_m: [[0, 0], [0, 2 * hmax]] }),
              { id: "R", kind: "rope", path: ["ceil", { pulley: "Mv", turn: "ccw" }, { part: "D", anchor: "hook" }] }],
      wires: [], scale: { m: M }, margin: 1.4 };
  }
  // the 2 + 2 tackle: two sheaves of the movable block at ±2R about its hook, the fixed block's two at ±2R about a point
  // 2R to the right of it, so that every segment of the rope is vertical (as the engine's Tackle has them): the dead end
  // over the movable block's first sheave's left side, the pull down from the fixed block's second sheave's right side
  const o = 2 * r;
  return { points: { mb: [0, 4.4], fb: [o, 0], ceil: [-o - r, top], mount: [o, top], hand: [2 * o + r, 7.6] },
    parts: [{ id: "Fb", kind: "pulley", at: "fb", radius_m: B.radius, sheaves_m: [-2 * B.radius, 2 * B.radius], mount: "mount", label: "" },
            { id: "Mv", kind: "pulley", at: "mb", radius_m: B.radius, sheaves_m: [-2 * B.radius, 2 * B.radius], label: "", side: -1,
              travel_m: [[0, 0], [0, hmax]] },
            { id: "W", kind: "masses", hang: { part: "Mv", anchor: "hook" }, ...weights },
            dynPart("D", B, { handle: "hand", axis: -90, travel_m: [[0, 0], [0, -n * hmax]] }),
            { id: "R", kind: "rope", path: ["ceil", { pulley: "Mv", sheave: 0, turn: "ccw" }, { pulley: "Fb", sheave: 0, turn: "cw" },
                                            { pulley: "Mv", sheave: 1, turn: "ccw" }, { pulley: "Fb", sheave: 1, turn: "cw" },
                                            { part: "D", anchor: "hook" }] }],
    wires: [], scale: { m: M }, margin: 1.4 };
}

export function inclineLayout(B, lab = false) {
  const M = 8, a = B.angle, al = (a * Math.PI) / 180, L = B.board.length, th = B.board.thick;
  const felt = B.surface === "felt" ? { surface: "felt", felt_m: 0.003 } : {};
  // the table under the board's upper end (its top surface's corner: L·cos α − t·sin α along the table)
  const xEnd = (L * Math.cos(al) - th * Math.sin(al)) * M;
  const parts = [
    { id: "I", kind: "incline", at: "o", angle_deg: a, length_m: L, thick_m: th, ...felt, label: "" },
    { id: "B", kind: "block", on: "I", length_m: B.block.length, height_m: B.block.height, label: "", travel_m: B.travel },
    dynPart("D", B, { hook: { part: "B", anchor: "front" }, axis: a }),
  ];
  if (B.n_loads > 0) parts.splice(2, 0, { id: "W", kind: "masses", on: { part: "B", anchor: "top" }, n: B.n_loads, mass_g: 100,
                                          hanger_g: 0, disc_d_m: 0.025, disc_t_m: 0.025, rod_m: 0.08 });
  if (lab) {
    parts.push({ id: "dl", kind: "dimension", from: { part: "I", anchor: "low" }, to: { part: "I", anchor: "high" }, offset_m: -0.06, text: "L" });
    parts.push({ id: "dh", kind: "dimension", from: "foot", to: { part: "I", anchor: "high" }, along: "y", offset_m: -0.05, text: "H" });
  }
  return { points: { o: [0, 0], foot: [xEnd, 0] }, parts, wires: [], scale: { m: M }, margin: 1.4 };
}

let STYLE = false;
function addStyle() {
  if (STYLE) return;
  STYLE = true;
  document.head.append(el("style", {}, `
.s08-c { flex: 1; min-height: 0; display: flex; flex-direction: column; }
.s08-plot { flex: 0 0 34%; min-height: 0; position: relative; }
.s08-plot canvas { width: 100%; height: 100%; display: block; }
@media (max-width: 999px) {
  .dm-stage:has(> .s08-c) { aspect-ratio: auto; max-height: none; }
  .dm-stage > div.s08-c { flex: none; min-height: 0; }
  .dm-stage:has(> .s08-c) > .dm-readouts { position: static; border: 0; border-top: 1px solid var(--line); border-radius: 0;
    margin: 0; opacity: 1; font-size: 12.5px; line-height: 1.25; padding: 3px 10px; gap: 1px 8px; max-height: 15vh;
    overflow-y: auto; }
}`));
}

function niceStep(span, n = 5) {
  const raw = span / Math.max(n, 1), p = 10 ** Math.floor(Math.log10(raw)), r = raw / p;
  return (r < 1.5 ? 1 : r < 3.5 ? 2 : r < 7.5 ? 5 : 10) * p;
}

export function createView(ctx) {
  addStyle();
  const sch = createSchematic({ title: t("The bench") });
  sch.el.style.minWidth = "240px"; sch.el.style.minHeight = "150px"; sch.el.style.flex = "1 1 auto";
  const pcv = el("canvas", { role: "img", "aria-label": t("The dynamometer's reading against the time") });
  const plot = el("div", { class: "s08-plot", hidden: true }, pcv);
  const center = el("div", { class: "s08-c" }, sch.el, plot);
  const on = Object.fromEntries(OVERLAYS.map((o) => [o.id, o.default]));
  let header = null, B = null, kind = null, shown = null, phone = false, tr = { t: [], f: [] }, tNow = 0;
  // the overlay «the plot» exists only on the incline: its «Show» box is taken off the lever's and the pulleys' screens
  // and Lab steps once their bench is known (the player lists a view's overlays on every screen and rebuilds a Lab step's
  // card with its box on every step; review R-W08 F-9)
  const showBox = () => {
    if (!kind || kind === "incline") return;
    const scr = center.closest(".dm-screen");
    const cb = scr && scr.querySelector('.dm-overlays input[data-overlay="plot"]');
    const box = cb && cb.closest(".dm-overlays");
    if (box) box.remove();
  };
  const apply = () => {
    const band = ctx.screen === "watch" && !phone ? WATCH_BAND : 0;
    center.style.paddingBottom = band ? `${band}px` : "";
    plot.hidden = !(kind === "incline" && on.plot);
    showBox();
    if (phone) {
      const h = PHONE_SCH + (plot.hidden ? 0 : PHONE_PLOT);
      center.style.height = `${h}px`; sch.el.style.height = `${PHONE_SCH}px`; plot.style.flex = `0 0 ${PHONE_PLOT}px`;
    } else { center.style.height = ""; sch.el.style.height = ""; plot.style.flex = ""; }
  };
  new ResizeObserver(() => {
    const ph = matchMedia("(max-width: 999px)").matches;
    if (ph !== phone) { phone = ph; apply(); }
    drawPlot();
  }).observe(center);
  phone = matchMedia("(max-width: 999px)").matches;

  function drawPlot() {
    if (plot.hidden || !B) return;
    const W = pcv.clientWidth, H = pcv.clientHeight;
    if (!W || !H) return;
    const dpr = Math.min(globalThis.devicePixelRatio || 1, 2);
    if (pcv.width !== Math.round(W * dpr) || pcv.height !== Math.round(H * dpr)) { pcv.width = Math.round(W * dpr); pcv.height = Math.round(H * dpr); }
    const g = fresh2d(pcv.getContext("2d", { willReadFrequently: true }), dpr);
    const ink = css("--ink") || "#222", muted = css("--muted") || "#777";
    g.fillStyle = css("--canvas") || "#fff"; g.fillRect(0, 0, W, H);
    const fmax = Math.max(0.1, (B.plot_max || 1) * 1.12), tEnd = B.t_end || 10;
    const x0 = 46, x1 = W - 10, y0 = 18, y1 = H - 22;
    const X = (tt) => x0 + ((x1 - x0) * tt) / tEnd, Y = (f) => y1 - ((y1 - y0) * f) / fmax;
    g.strokeStyle = muted; g.lineWidth = 1; g.font = "11px system-ui, sans-serif"; g.fillStyle = muted;
    g.beginPath(); g.moveTo(x0, y0); g.lineTo(x0, y1); g.lineTo(x1, y1); g.stroke();
    const sy = niceStep(fmax, 4);
    for (let f = 0; f <= fmax + 1e-9; f += sy) { g.fillText(fmt(f, sy < 0.1 ? ".2f" : ".1f"), 4, Y(f) + 4); g.beginPath(); g.moveTo(x0 - 3, Y(f)); g.lineTo(x0, Y(f)); g.stroke(); }
    const sx = niceStep(tEnd, 5);
    for (let s = 0; s <= tEnd + 1e-9; s += sx) { g.fillText(fmt(s, ".0f"), X(s) - 3, y1 + 13); }
    g.fillText(t("t, s"), x1 - 22, y1 + 13);
    g.fillText(t("F, N"), 4, 11);
    let n = 0;
    g.strokeStyle = C_PTR; g.lineWidth = 1.4; g.beginPath();
    for (let k = 0; k < tr.t.length && tr.t[k] <= tNow + 1e-9; k++) { const px = X(tr.t[k]), py = Y(tr.f[k]); if (k) g.lineTo(px, py); else g.moveTo(px, py); n = k + 1; }
    g.stroke();
    const mean = shown && shown.meas ? shown.meas.F_mean : null;
    if (mean !== null && mean !== undefined) {
      g.setLineDash([5, 4]); g.strokeStyle = C_MEAN; g.beginPath(); g.moveTo(x0, Y(mean)); g.lineTo(x1, Y(mean)); g.stroke(); g.setLineDash([]);
      // its label above the plot's frame, at the right, off the curve (review R-W08 F-11)
      g.fillStyle = C_MEAN; const lab = t("mean over whole cycles {F} N", { F: fmt(mean, ".3f") });
      g.fillText(lab, Math.max(x0 + 40, x1 - g.measureText(lab).width - 2), y0 - 6);
    }
    pcv.__layout = { plot: [x0, y0, x1, y1], n, tLast: n ? tr.t[n - 1] : null, fmax, tEnd, w: W, h: H };
  }

  function setBench() {
    if (!B) return;
    const lab = ctx.screen === "lab";
    const L = kind === "lever" ? leverLayout(B) : kind === "pulleys" ? pulleyLayout(B) : inclineLayout(B, lab);
    sch.setLayout(L, null);
  }

  return {
    center,
    quantSafe: QUANT_SAFE,
    overlays: OVERLAYS.map((o) => ({ ...o, label: t(o.label) })),
    setOverlay(id, v) { on[id] = !!v; apply(); drawPlot(); if (ctx.requestRender) ctx.requestRender(); },
    reset() { header = null; B = null; kind = null; shown = null; tr = { t: [], f: [] }; apply(); },
    onHeader(h) {
      header = h; B = { ...(h.bench || {}) }; kind = B.kind; tr = { t: [], f: [] };
      apply(); setBench();
    },
    onMessage(meta, blobs) {
      if (meta.type === "trace" && blobs && blobs.s) {
        const b = blobs.s;
        for (let j = 0; j + 1 < b.length; j += 2) { tr.t.push(b[j]); tr.f.push(b[j + 1]); }
      }
    },
    help() {
      return el("div", {}, el("p", {}, t("The bench is drawn to scale from the run's computed state: the lever's holes, the load's and the dynamometer's arms, the pulleys and the rope, the block on its board; the dynamometer's pointer stands on its computed reading (on its stop below zero).")),
        el("p", {}, t("On the incline the plot shows the pointer's reading against the time from the run's own samples up to the moment shown; the dashed line is the mean over the whole stick–slip cycles so far.")));
    },
    render(frame, tt) {
      showBox();
      if (!B || !frame) return;
      shown = frame; tNow = typeof tt === "number" ? tt : (frame.t || 0);
      sch.setState({ bodies: frame.bodies || {} });
      drawPlot();
      sch.canvas.__layout = { schematic: true, kind, w: sch.canvas.clientWidth, h: sch.canvas.clientHeight };
    },
    get shown() { return shown; },
  };
}
