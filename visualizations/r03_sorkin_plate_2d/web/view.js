// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// r03: Sorkin's κ of a plate with three slits (RB1 design lfphys/sources/explore_RB1_2026-12-14_design.md §3).
// Drawing only: every number, curve and image is the run's (its messages and header). By the header's mode:
//  - "run" (the full player and Watch): the eight closures' waves |ψ|² side by side on one scale (or, with show
//    "looped", the triple wave and the looped waves c_AB, c_AC, c_ABC on a log scale), the plate of each closure drawn
//    over it; the screen: the triple pattern and ε(x) as they build up; at the end κ(x) with the companion runs' error
//    and the connected amplitudes at θ = 0;
//  - "family" (Explore, axis screens over the energy): κ on the screen against x (the companion runs' error as a
//    band), κ in the far field against the angle at the energy shown (the far field's resolution shaded), the connected
//    amplitudes and the closures' quality at θ = 0, κ against the screen's distance (from the line's spectrum), and the
//    stationary looped waves at E₀.
// canvas.__layout: the panels' boxes and every label's box (r03_screens.mjs checks them).
import { t, fmt } from "/static/js/i18n.js";
import { css, el, fresh2d } from "/static/js/ui.js";

// what the view accepts quantised (registry.view_declarations reads this literal)
export const QUANT_SAFE = { "frame.pos": "u16", "frame.y": "u16", "tracks.xz": "u16", "tracks.y": "u16" };
// the overlays it can toggle (registry.view_declarations reads the ids)
export const OVERLAYS = [
  { id: "comp", label: "companion runs", default: true },
  { id: "looped", label: "looped waves", default: true },
];

const ORDER = ["ABC", "AB", "BC", "AC", "A", "B", "C", "0"];
// how the closed slits are closed (the header's plate.closure), for the looped waves' panels
// i18n-msgids: "plugs of the wall's material" "plugs of the other material" "plugs of a stated V and W" "masks 1 λ before the plate" "masks 1 λ behind the plate"
const CLOSED_BY = { plug: "plugs of the wall's material", other: "plugs of the other material", plugvw: "plugs of a stated V and W",
  front: "masks 1 λ before the plate", back: "masks 1 λ behind the plate" };
const SIGN = { ABC: "+", AB: "−", BC: "−", AC: "−", A: "+", B: "+", C: "+", 0: "−" };
const C = { k: "#c2255c", P: "#868e96", comp: "#f59f00", res: "#adb5bd", far: "#1c6dd0", int: "#2b8a3e", one: "#1c6dd0",
  pair: "#e8590c", triple: "#c2255c", leak: "#868e96", A: "#0ca678", B: "#e8590c", Cc: "#7048e8" };
const CAPTION_BAND = 144;  // px under the panels for Watch's caption on a desktop
// the canvas's height on a phone: the view, the readouts, a control of seven options in three rows and the time bar fit
// 844 px together (demo_screens D12); a readout below a threshold carries a note of two lines, so 464, not 480
const PHONE_PX = 464;
const SUP = { "-": "⁻", "−": "⁻", 0: "⁰", 1: "¹", 2: "²", 3: "³", 4: "⁴", 5: "⁵", 6: "⁶", 7: "⁷", 8: "⁸", 9: "⁹" };
const pow10 = (k) => "10" + String(k).split("").map((c) => SUP[c] || c).join("");

let STYLE = false;
function addStyle() {
  if (STYLE) return;
  STYLE = true;
  document.head.append(el("style", {}, `
.r03-c { flex: 1; min-height: 0; }
@media (max-width: 999px) {
  .dm-stage:has(> .r03-c) { aspect-ratio: auto; max-height: none; }
  .dm-stage > .r03-c { flex: none; height: ${PHONE_PX}px; min-height: 0; }
  .dm-stage:has(> .r03-c) > .dm-readouts { position: static; margin: 0; padding: 4px 8px; border: 0;
    border-top: 1px solid var(--line); border-radius: 0; opacity: 1; font-size: 12px; line-height: 1.25;
    grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 2px 10px; }
  .dm-stage:has(> .r03-c) > .dm-readouts > .dm-readout { display: flex; flex-direction: column; min-width: 0; }
  .dm-stage:has(> .r03-c) > .dm-readouts > .dm-readout > span { overflow-wrap: anywhere; }
}`));
}

// colour maps: the wave's amplitude (√|ψ|²: dark blue → orange → pale yellow) and the looped waves' log amplitude
function ampRGB(a) { return [12 + 243 * a, 18 + 200 * a * a, 50 + 130 * a * a * a]; }
const LOGSTOPS = [[0, [10, 12, 28]], [0.35, [60, 30, 110]], [0.6, [170, 50, 110]], [0.82, [240, 130, 40]], [1, [252, 245, 190]]];
function logRGB(u) {
  u = Math.max(0, Math.min(1, u));
  for (let k = 1; k < LOGSTOPS.length; k++) {
    if (u <= LOGSTOPS[k][0]) {
      const [a, ca] = LOGSTOPS[k - 1], [b, cb] = LOGSTOPS[k], f = (u - a) / (b - a);
      return ca.map((x, i) => x + f * (cb[i] - x));
    }
  }
  return LOGSTOPS[LOGSTOPS.length - 1][1];
}

export function createView(ctx) {
  addStyle();
  const screen = ctx.screen || "live";
  const cv = el("canvas");
  const wrap = el("div", { class: "canvas-wrap r03-c" }, cv);
  new ResizeObserver(() => later("draw", draw)).observe(cv);
  const on = Object.fromEntries(OVERLAYS.map((o) => [o.id, o.default]));
  let H = null, mode = null, axis = null, last = null, nowT = Infinity;
  let R = null;   // a run's own data
  let P = null;   // a family point: its message and blobs
  const cache = new Map();  // decoded images

  function resetOwn() {
    H = null; mode = null; axis = null; last = null; nowT = Infinity; P = null; cache.clear();
    R = { waves: [], screens: [], result: null, rblobs: null, tracks: [], trackT: [], slits: null, done: null };
  }
  resetOwn();
  const muted = () => css("--muted") || "#777";
  const ink = () => css("--ink") || "#222";

  // a label drawn inside the canvas (moved in when it would run past an edge), its box kept for the browser checks
  function label(g, L, s, x, y, { align = "left", color = null, font = "11px system-ui, sans-serif", name = "", maxw = null, bg = false } = {}) {
    let size = parseFloat(font) || 11;
    const fam = font.replace(/^(bold\s+)?[\d.]+px\s*/, "");
    const bold = /^bold/.test(font) ? "bold " : "";
    const lim = Math.min(maxw || L.w - 4, L.w - 4);
    g.font = font;
    while (g.measureText(s).width > lim && size > 9) { size -= 0.5; g.font = `${bold}${size}px ${fam}`; }
    if (g.measureText(s).width > lim) { while (s.length > 2 && g.measureText(s + "…").width > lim) s = s.slice(0, -1); s += "…"; }
    const w = g.measureText(s).width, h = size;
    let x0 = align === "center" ? x - w / 2 : align === "right" ? x - w : x;
    x0 = Math.max(2, Math.min(L.w - w - 2, x0));
    const yb = Math.max(h + 1, Math.min(L.h - 3, y));
    if (bg) { g.globalAlpha = 0.85; g.fillStyle = css("--canvas") || "#fff"; g.fillRect(x0 - 2, yb - h - 1, w + 4, h + 5); g.globalAlpha = 1; }  // a value over a curve stays legible
    g.fillStyle = color || ink(); g.textAlign = "left";
    g.fillText(s, x0, yb);
    L.labels.push({ text: s, name, x0, y0: yb - h, x1: x0 + w, y1: yb + 3 });
    return w;
  }
  // a text broken into lines that fit maxw at the font: first at « · », then at spaces (nothing is cut: review R-W3, W3-4)
  function wrapLines(g, s, maxw, font) {
    g.font = font;
    const fits = (q) => g.measureText(q).width <= maxw;
    if (fits(s)) return [s];
    const lines = [];
    let cur = "";
    const push = (piece, sep) => {
      const tryq = cur ? cur + sep + piece : piece;
      if (fits(tryq)) { cur = tryq; return; }
      if (cur) lines.push(cur);
      cur = piece;
      if (!fits(cur)) {  // a piece too wide by itself: by words
        const words = cur.split(" ");
        cur = "";
        for (const w of words) { const q = cur ? cur + " " + w : w; if (fits(q) || !cur) cur = q; else { lines.push(cur); cur = w; } }
      }
    };
    for (const piece of s.split(" · ")) push(piece, " · ");
    if (cur) lines.push(cur);
    return lines;
  }
  // a wrapped label: its lines one under another from the baseline y, every line a label (kept for the browser checks)
  function wrapLabel(g, L, s, x, y, { maxw, color = null, font = "10px system-ui, sans-serif", name = "", lh = 14 } = {}) {
    const lines = wrapLines(g, s, maxw, font);
    lines.forEach((q, i) => label(g, L, q, x, y + i * lh, { color, font, name, maxw }));
    return lines.length;
  }
  function frameBox(g, [x, y, w, h]) { g.strokeStyle = css("--line") || "#ccc"; g.lineWidth = 1; g.strokeRect(x + 0.5, y + 0.5, w - 1, h - 1); }
  function niceStep(x) {
    if (!(x > 0)) return 1;
    const e = Math.floor(Math.log10(x));
    for (const m of [1, 2, 5, 10]) { const v = m * 10 ** e; if (v >= x * (1 - 1e-12)) return v; }
    return 10 ** (e + 1);
  }
  // a tick's text: small numbers as m·10ⁿ on a shared exponent
  function tickText(v, st) {
    if (v === 0) return "0";
    const e = Math.floor(Math.log10(Math.abs(st)));
    if (e >= -2 && e <= 3) return fmt(v, "g");
    return fmt(v, ".2g");
  }
  // a plot's frame with ticks; the y axis may carry a scale factor (×10⁻⁴) in its title
  function axes(g, L, box, { xr, yr, xlabel, ylabel, logx = false, name = "", legend: items = null, xtickFmt = null }) {
    const [x, y, w, h] = box;
    frameBox(g, box);
    let ex = 0;  // the y axis's shared power of ten
    const amax = Math.max(Math.abs(yr[0]), Math.abs(yr[1]));
    if (amax > 0 && (amax < 1e-2 || amax >= 1e4)) ex = Math.floor(Math.log10(amax));
    const sc = 10 ** ex;
    const padL = 36, padB = 26, padR = 6;
    const rows = items ? legendRows(g, items, w - 12) : 0;
    const padT = 17 + (rows ? 13 * rows + 3 : 0);
    if (items) legend(g, L, items, x + 6, y + 27, w - 12, name + "legend");
    const X0 = x + padL, X1 = x + w - padR, Y0 = y + padT, Y1 = y + h - padB;
    const lx = (v) => (logx ? Math.log10(v) : v);
    const X = (v) => X0 + (lx(v) - lx(xr[0])) / (lx(xr[1]) - lx(xr[0])) * (X1 - X0);
    const Y = (v) => Y1 - (v - yr[0]) / (yr[1] - yr[0]) * (Y1 - Y0);
    g.strokeStyle = css("--line") || "#ddd"; g.lineWidth = 1;
    const xs = [];
    if (logx) { for (let e = Math.ceil(Math.log10(xr[0]) - 1e-9); e <= Math.floor(Math.log10(xr[1]) + 1e-9); e++) for (const m of [1, 2, 5]) { const v = m * 10 ** e; if (v >= xr[0] * (1 - 1e-9) && v <= xr[1] * (1 + 1e-9)) xs.push(v); } }
    else { const st = niceStep((xr[1] - xr[0]) / Math.max(2, Math.floor((X1 - X0) / 60))); for (let k = Math.ceil(xr[0] / st - 1e-9); k * st <= xr[1] + 1e-9 * st; k++) xs.push(k === 0 ? 0 : k * st); }
    // the x axis's label at the bottom right: the ticks keep clear of it and of the y axis's corner
    g.font = "10px system-ui, sans-serif";
    const xlw = xlabel ? Math.min(g.measureText(xlabel).width, w - 10) : 0;
    const xlL = X1 - xlw - 4;
    let lastR = -Infinity;
    for (const v of xs) {
      const Xv = X(v); g.beginPath(); g.moveTo(Xv, Y0); g.lineTo(Xv, Y1); g.stroke();
      const s = xtickFmt ? xtickFmt(v) : fmt(v, "g");
      g.font = "10px system-ui, sans-serif";
      const tw = g.measureText(s).width;
      const l = Xv - tw / 2, r = Xv + tw / 2;
      if (l > lastR + 4 && l > X0 - 10 && r < x + w - 2 && (!xlabel || r < xlL || l > X1 + 2)) { label(g, L, s, Xv, Y1 + 12, { align: "center", color: muted(), name: name + "xtick", font: "10px system-ui, sans-serif" }); lastR = r; }
    }
    const st = niceStep((yr[1] - yr[0]) / sc / Math.max(2, Math.floor((Y1 - Y0) / 24)));
    let lastY = Infinity;
    for (let k = Math.ceil(yr[0] / sc / st - 1e-9); k * st <= yr[1] / sc + 1e-9 * st; k++) {
      const v = k === 0 ? 0 : k * st, Yv = Y(v * sc);
      g.beginPath(); g.moveTo(X0, Yv); g.lineTo(X1, Yv); g.stroke();
      if (lastY - Yv < 12 || Yv - 6 < Y0 - 1 || Yv + 7 > Y1 + 2) continue;  // apart, clear of the legend and the x ticks
      label(g, L, fmt(Number(v.toPrecision(6)), "g"), X0 - 3, Yv + 4, { align: "right", color: muted(), name: name + "ytick", font: "10px system-ui, sans-serif" });
      lastY = Yv;
    }
    if (xlabel) label(g, L, xlabel, X1, y + h - 3, { align: "right", color: muted(), name: name + "xlabel", maxw: w - 10, font: "10px system-ui, sans-serif" });
    if (ylabel) label(g, L, ex ? `${ylabel} ×${pow10(ex)}` : ylabel, x + 5, y + 13, { color: muted(), name: name + "ylabel", maxw: w - 10 });
    return { X, Y, X0, X1, Y0, Y1, clip() { g.save(); g.beginPath(); g.rect(X0, Y0, X1 - X0, Y1 - Y0); g.clip(); }, unclip() { g.restore(); } };
  }
  function line(g, pts, color, { dash = [], width = 1.6 } = {}) {
    g.strokeStyle = color; g.lineWidth = width; g.setLineDash(dash); g.beginPath();
    let pen = false;
    for (const [a, b] of pts) {
      if (!Number.isFinite(a) || !Number.isFinite(b)) { pen = false; continue; }
      if (pen) g.lineTo(a, b); else g.moveTo(a, b);
      pen = true;
    }
    g.stroke(); g.setLineDash([]); g.lineWidth = 1;
  }
  function band(g, xsP, lo, hi, color, alpha = 0.25) {
    g.fillStyle = color; g.globalAlpha = alpha; g.beginPath();
    let started = false;
    for (let i = 0; i < xsP.length; i++) { if (!Number.isFinite(hi[i])) continue; if (started) g.lineTo(xsP[i], hi[i]); else { g.moveTo(xsP[i], hi[i]); started = true; } }
    for (let i = xsP.length - 1; i >= 0; i--) if (Number.isFinite(lo[i])) g.lineTo(xsP[i], lo[i]);
    g.closePath(); if (started) g.fill(); g.globalAlpha = 1;
  }
  function dot(g, x, y, r, color) { g.beginPath(); g.arc(x, y, r, 0, 2 * Math.PI); g.fillStyle = color; g.fill(); }
  function legendRows(g, items, w) {
    let lx = 0, rows = 1;
    g.font = "10px system-ui, sans-serif";
    for (const [, s] of items) {
      const wd = g.measureText(s).width + 18;
      if (lx + wd > w && lx > 0) { lx = 0; rows += 1; }
      lx += wd + 6;
    }
    return rows;
  }
  function legend(g, L, items, x, y, w, name) {
    let lx = x, ly = y;
    g.font = "10px system-ui, sans-serif";
    for (const [c, s, kind] of items) {
      const wd = g.measureText(s).width + 18;
      if (lx + wd > x + w && lx > x) { lx = x; ly += 13; }
      if (kind === "band") { g.fillStyle = c; g.globalAlpha = 0.35; g.fillRect(lx, ly - 7, 12, 7); g.globalAlpha = 1; }
      else if (kind === "dash") { g.strokeStyle = c; g.setLineDash([3, 2]); g.beginPath(); g.moveTo(lx, ly - 4); g.lineTo(lx + 12, ly - 4); g.stroke(); g.setLineDash([]); }
      else { g.fillStyle = c; g.fillRect(lx, ly - 5, 12, 3); }
      label(g, L, s, lx + 15, ly, { name, color: ink(), font: "10px system-ui, sans-serif", maxw: w });
      lx += wd + 6;
    }
  }
  const range = (arr, pad = 1.15) => {
    let m = 0;
    for (const v of arr) if (Number.isFinite(v)) m = Math.max(m, Math.abs(v));
    return m > 0 ? [-m * pad, m * pad] : [-1, 1];
  };

  // --- an image on the plane: z (the beam) to the right, x up; the plate of a closure drawn over it --------------------
  function imageOf(key, u8, shape, kind) {
    let im = cache.get(key);
    if (im) return im;
    const [nx, nz] = shape;
    const off = document.createElement("canvas"); off.width = nz; off.height = nx;
    const og = off.getContext("2d"), d = og.createImageData(nz, nx);
    for (let ix = 0; ix < nx; ix++) for (let iz = 0; iz < nz; iz++) {
      const u = u8[ix * nz + iz] / 255;
      const [r, gg, b] = kind === "log" ? logRGB(u) : ampRGB(u);
      const o = 4 * ((nx - 1 - ix) * nz + iz);
      d.data[o] = r; d.data[o + 1] = gg; d.data[o + 2] = b; d.data[o + 3] = 255;
    }
    og.putImageData(d, 0, 0);
    cache.set(key, off);
    if (cache.size > 160) cache.delete(cache.keys().next().value);
    return off;
  }
  function plane(g, L, box, { u8, shape, xr, zr, kind, key, closure, title, name, sub = null }) {
    const [x, y, w, h] = box;
    frameBox(g, box);
    const top = 15, bot = sub ? 13 : 3;
    const s = Math.min((w - 6) / (zr[1] - zr[0]), (h - top - bot - 2) / (xr[1] - xr[0]));
    const pw = s * (zr[1] - zr[0]), ph = s * (xr[1] - xr[0]);
    const ox = x + (w - pw) / 2, oy = y + top + (h - top - bot - ph) / 2;
    const Z = (z) => ox + (z - zr[0]) * s, X = (xx) => oy + ph - (xx - xr[0]) * s;
    if (u8) { g.imageSmoothingEnabled = true; g.drawImage(imageOf(key, u8, shape, kind), ox, oy, pw, ph); }
    else { g.fillStyle = "#0b0e14"; g.fillRect(ox, oy, pw, ph); }
    if (closure !== null && closure !== undefined) drawPlate(g, Z, X, xr, closure);
    label(g, L, title, x + 4, y + 12, { name, maxw: w - 8, font: "bold 11px system-ui, sans-serif" });
    if (sub) label(g, L, sub, x + 4, y + h - 3, { name: name + "sub", color: muted(), maxw: w - 8, font: "10px system-ui, sans-serif" });
    return { Z, X, ox, oy, pw, ph };
  }
  // the plate of a closure: the wall (grey), its open apertures cut (a window lighter), the closed ones by their closure
  function drawPlate(g, Z, X, xr, closure) {
    const pl = H.r03.plate, open = new Set(closure === "0" ? [] : closure.split(""));
    const sheet = pl.wall === "sheet", black = pl.wall === "black";
    const half = sheet ? 1.0 * pl.w : 0.5 * pl.w;
    const z0 = Z(-half), z1 = Z(half);
    const wallC = black ? "rgba(40,40,40,0.85)" : "rgba(200,208,218,0.7)";
    const ap = ["A", "B", "C"].map((s, i) => ({ s, c: pl.centres[i], wd: pl.widths[i] }));
    const cutAll = ["other", "plugvw", "front", "back"].includes(pl.closure);
    // the wall between the apertures that are cut
    const cuts = ap.filter((a) => open.has(a.s) || cutAll).map((a) => [a.c - a.wd / 2, a.c + a.wd / 2]).sort((a, b) => a[0] - b[0]);
    let lo = xr[0];
    g.fillStyle = wallC;
    for (const [a, b] of cuts) { if (a > lo) g.fillRect(z0, X(a), z1 - z0, X(lo) - X(a)); lo = Math.max(lo, b); }
    if (lo < xr[1]) g.fillRect(z0, X(xr[1]), z1 - z0, X(lo) - X(xr[1]));
    for (const a of ap) {
      const ya = X(a.c + a.wd / 2), yb = X(a.c - a.wd / 2);
      if (open.has(a.s)) {
        if (a.s === "B" && pl.window_V !== null && pl.window_V !== undefined && pl.window_V > 0) { g.fillStyle = "rgba(200,208,218,0.3)"; g.fillRect(z0, ya, z1 - z0, yb - ya); }
        continue;
      }
      if (pl.closure === "other" || pl.closure === "plugvw") { g.fillStyle = black ? "rgba(200,208,218,0.75)" : "rgba(40,40,40,0.85)"; g.fillRect(z0, ya, z1 - z0, yb - ya); }
      else if (pl.closure === "front" || pl.closure === "back") {
        const m = pl.mask_over, zz = pl.closure === "front" ? [-0.5 * pl.w - pl.mask_gap - pl.mask_t, -0.5 * pl.w - pl.mask_gap] : [0.5 * pl.w + pl.mask_gap, 0.5 * pl.w + pl.mask_gap + pl.mask_t];
        g.fillStyle = wallC; g.fillRect(Z(zz[0]), X(a.c + a.wd / 2 + m), Z(zz[1]) - Z(zz[0]), X(a.c - a.wd / 2 - m) - X(a.c + a.wd / 2 + m));
      }
    }
    const zs = H.r03.geometry.L;
    g.strokeStyle = "rgba(255,255,255,0.6)"; g.beginPath(); g.moveTo(Z(zs), X(xr[1])); g.lineTo(Z(zs), X(xr[0])); g.stroke();
  }
  // the log scale's colour bar in a band of 14 px from y: «text … 10⁻⁶ [bar] 1»
  function logLegend(g, L, [x, y, w], name, text = null) {
    const lf = (H.r03 && H.r03.log_floor) || 6;
    g.font = "10px system-ui, sans-serif";
    const lw = g.measureText("≤ " + pow10(-lf)).width;
    const bw = Math.max(40, Math.min(120, w * 0.35)), bx = x + w - bw - 22, by = y + 4;
    for (let i = 0; i < bw; i++) { const [r, gg, b] = logRGB(i / (bw - 1)); g.fillStyle = `rgb(${r},${gg},${b})`; g.fillRect(bx + i, by, 1, 6); }
    // the colours saturate at both ends: what is below 10⁻⁶ or above 1 of the reference takes the end's colour
    label(g, L, "≤ " + pow10(-lf), bx - 3, y + 11, { align: "right", color: muted(), name, font: "10px system-ui, sans-serif" });
    label(g, L, "≥ 1", bx + bw + 3, y + 11, { color: muted(), name, font: "10px system-ui, sans-serif" });
    if (text) label(g, L, text, x + 4, y + 11, { color: muted(), name: name + "t", maxw: Math.max(20, bx - lw - 12 - x), font: "10px system-ui, sans-serif" });
  }

  // --- the run: its data up to the time shown --------------------------------------------------------------------------
  const upTo = (list) => { let n = list.length; while (n > 0 && list[n - 1].t > nowT + 1e-30) n -= 1; return n; };
  function runImages(g, L, box, looped) {
    const k = upTo(R.waves) - 1;
    const wv = k >= 0 ? R.waves[k] : null;
    const xr = H.r03.img.x, zr = H.r03.img.z;
    const [x, y, w, h0] = box;
    const h = looped ? h0 - 16 : h0;
    const panels = looped ? [["ABC", "w_ABC", "amp"], ["AB", "c_AB", "log"], ["AC", "c_AC", "log"], ["ABC", "c_ABC", "log"]] : ORDER.map((c) => [c, "w_" + c, "amp"]);
    // the columns that draw the plane largest (its z span across, its x span up; a panel's title and note take 28 px)
    const zs = zr[1] - zr[0], xs_ = xr[1] - xr[0];
    let cols = 1, best = -1;
    for (const c of (looped ? [1, 2, 4] : [1, 2, 4, 8])) {
      const r = Math.ceil(panels.length / c), sc = Math.min((w / c - 8) / zs, (h / r - 30) / xs_);
      if (sc > best * 1.0001) { best = sc; cols = c; }
    }
    const rows = Math.ceil(panels.length / cols);
    const cw = Math.floor(w / cols), ch = Math.floor(h / rows);
    L.images = [];
    panels.forEach(([c, key, kind], i) => {
      const b = [x + (i % cols) * cw, y + Math.floor(i / cols) * ch, cw - 2, ch - 2];
      L.images.push(b);
      const title = key.startsWith("c_") ? t("looped wave {c}", { c: "c_" + key.slice(2) }) : (looped ? t("triple wave ψ_ABC") : `${SIGN[c]} ${c === "0" ? t("closed plate") : c}`);
      const sub = looped ? (i === 0 ? t("closed slits: {c}", { c: t(CLOSED_BY[H.r03.plate.closure] || "plugs of the wall's material") }) : null)
        : (!wv ? null : t("left in the window {n}", { n: fmt(wv.norms[c], ".2g") }));
      const m = plane(g, L, b, { u8: wv ? wv.blobs[key] : null, shape: wv ? wv.shape : [1, 1], xr, zr, kind, key: wv ? `${k}:${key}` : "none", closure: key.startsWith("c_") ? "ABC" : c, title, name: "img" + i, sub });
      if (c === "ABC" && !key.startsWith("c_")) bohmTracks(g, m);
    });
    if (looped) logLegend(g, L, [x, y + h0 - 15, w], "loglegend", t("log scale, ÷ the triple wave's peak"));
  }
  function bohmTracks(g, m) {
    let upto = R.trackT.length; while (upto > 0 && R.trackT[upto - 1] > nowT + 1e-30) upto -= 1;
    if (!upto) return;
    g.save(); g.beginPath(); g.rect(m.ox, m.oy, m.pw, m.ph); g.clip();
    g.lineWidth = 0.8; g.globalAlpha = 0.75;
    for (let p = 0; p < R.tracks.length; p++) {
      const T = R.tracks[p]; if (!T) continue;
      const s = R.slits ? R.slits[p] : 0;
      g.strokeStyle = s === 1 ? C.A : s === 2 ? C.B : s === 3 ? C.Cc : "#c8d0da";
      g.beginPath(); let pen = false;
      for (let i = 0; i < Math.min(T.length, 2 * upto); i += 2) {
        if (!Number.isFinite(T[i])) { pen = false; continue; }
        const px = m.Z(T[i + 1]), py = m.X(T[i]);
        if (pen) g.lineTo(px, py); else { g.moveTo(px, py); pen = true; }
      }
      g.stroke();
    }
    g.globalAlpha = 1; g.restore();
  }
  function runScreen(g, L, box) {
    const k = upTo(R.screens) - 1;
    const sc = k >= 0 ? R.screens[k] : null;
    const res = R.result && R.result.t <= nowT + 1e-30 ? R.result : null;
    if (res) return nearPlot(g, L, box, res, R.rblobs, t("κ(x) on the screen at the end (one common end)"));
    const n = sc ? sc.n : 3, x0 = sc ? sc.x0 : -1, dx = sc ? sc.dx : 1;
    const xs = Array.from({ length: n }, (_, i) => x0 + i * dx);
    const pk = sc ? Math.max(...sc.P) : 0;
    const yr = sc && pk > 0 ? range(sc.eps) : [-1, 1];
    const A = axes(g, L, box, { xr: [xs[0], xs[xs.length - 1]], yr, xlabel: t("x, λ"), ylabel: t("ε(x) so far, probability per λ"), name: "eps",
      legend: [[C.k, t("ε of the eight fluxes")], [C.P, t("P_ABC (shape)")]] });
    A.clip();
    if (sc && pk > 0) {
      line(g, xs.map((v, i) => [A.X(v), A.Y0 + (A.Y1 - A.Y0) * (1 - sc.P[i] / pk)]), C.P, { width: 1.2 });
      line(g, xs.map((v, i) => [A.X(v), A.Y(sc.eps[i])]), C.k, { width: 1.8 });
    }
    A.unclip();
    if (!sc || pk <= 0) label(g, L, t("the waves have not reached the screen yet"), A.X0 + 6, A.Y0 + 14, { color: muted(), name: "empty" });
  }

  // --- a family point (or a run's result): the panels ----------------------------------------------------------------
  function eIndex() {
    if (axis && axis.frames && axis.frames[axis.i] && axis.frames[axis.i].meta && Number.isInteger(axis.frames[axis.i].meta.k)) return axis.frames[axis.i].meta.k;
    if (last && Number.isInteger(last.k) && last.k >= 0) return last.k;
    const E = (P && P.meta.E) || [];
    let best = 0; E.forEach((e, i) => { if (Math.abs(e - 1) < Math.abs(E[best] - 1)) best = i; });
    return best;
  }
  function xsOf(meta) { const [x0, dx, n] = meta.x; return Array.from({ length: n }, (_, i) => x0 + i * dx); }
  function nearPlot(g, L, box, meta, blobs, title) {
    const xs = xsOf(meta);
    const kn = blobs.kn, err = blobs.kn_err;
    const core = meta.d + meta.a;
    const inCore = xs.map((v) => Math.abs(v) <= core + 1.5);
    const yr = range(Array.from(kn).filter((_, i) => inCore[i]));
    const showErr = on.comp && err;
    // Sawant et al.'s normaliser, the triple pattern's central maximum: at x = 0, or the pair of peaks next to a dark centre
    const xn = meta.norm ? Math.abs(meta.norm.x) : 0;
    const items = [[C.k, xn > 1e-9 ? t("κ(x) = ε(x) / P_ABC(±{x})", { x: fmt(xn, ".3g") }) : t("κ(x) = ε(x) / P_ABC(0)")], [C.P, t("P_ABC (shape)")]];
    if (showErr) items.push([C.comp, t("± companion runs"), "band"]);
    const xr = [Math.max(xs[0], -core - 2), Math.min(xs[xs.length - 1], core + 2)];
    const A = axes(g, L, box, { xr, yr, xlabel: t("x on the screen, λ"), ylabel: title, name: "near", legend: items });
    A.clip();
    const pk = Math.max(...blobs.P_ABC);
    line(g, xs.map((v, i) => [A.X(v), A.Y0 + (A.Y1 - A.Y0) * (1 - blobs.P_ABC[i] / pk)]), C.P, { width: 1.1 });
    if (showErr) band(g, xs.map((v) => A.X(v)), xs.map((_, i) => A.Y(kn[i] - err[i])), xs.map((_, i) => A.Y(kn[i] + err[i])), C.comp, 0.35);
    g.strokeStyle = css("--line") || "#ccc"; g.beginPath(); g.moveTo(A.X0, A.Y(0)); g.lineTo(A.X1, A.Y(0)); g.stroke();
    line(g, xs.map((v, i) => [A.X(v), A.Y(kn[i])]), C.k, { width: 2 });
    A.unclip();
    label(g, L, t("κ(0) = {k}", { k: fmt(meta.kn0, ".3g") }) + (meta.err_near0 !== undefined && meta.err_near0 !== null ? " ± " + fmt(meta.err_near0, ".1g") : ""),
      A.X1 - 4, A.Y1 - 6, { align: "right", color: ink(), name: "kn0", font: "10.5px system-ui, sans-serif", bg: true });
  }
  // κ_far(0, E) and the largest |κ_far| against the energy (RB1 F3: it swings ±10⁻³ and E₀ sits on a zero crossing)
  function curvePlot(g, L, box, k) {
    const m = P.meta, cv = m.curve;
    if (!cv) return;
    const E = cv.E, rf = m.res_far, rf0 = m.res_far0 ?? m.res_far;
    const yr = range([...cv.k0, ...cv.kmax, 2 * rf0, 1.2 * rf]);
    const items = [[C.far, t("κ_far(0)")], [C.k, t("largest |κ_far|")], [C.res, t("κ_far(0) not resolved (< {r})", { r: fmt(rf0, ".1e") }), "band"], [C.k, t("largest |κ_far| not resolved below {r}", { r: fmt(rf, ".1e") }), "dash"]];
    if (on.comp && cv.err) items.push([C.comp, t("± companion runs"), "band"]);
    const A = axes(g, L, box, { xr: [E[0], E[E.length - 1]], yr, xlabel: t("energy E/E₀"), ylabel: t("far field against the energy"), name: "curve", legend: items });
    A.clip();
    g.fillStyle = C.res; g.globalAlpha = 0.3; g.fillRect(A.X0, A.Y(rf0), A.X1 - A.X0, A.Y(-rf0) - A.Y(rf0)); g.globalAlpha = 1;
    line(g, [[A.X0, A.Y(rf)], [A.X1, A.Y(rf)]], C.k, { dash: [2, 3], width: 1 });
    if (on.comp && cv.err) band(g, E.map((v) => A.X(v)), E.map((_, i) => A.Y(cv.k0[i] - cv.err[i])), E.map((_, i) => A.Y(cv.k0[i] + cv.err[i])), C.comp, 0.35);
    g.strokeStyle = css("--line") || "#ccc"; g.beginPath(); g.moveTo(A.X0, A.Y(0)); g.lineTo(A.X1, A.Y(0)); g.stroke();
    line(g, E.map((v, i) => [A.X(v), A.Y(cv.kmax[i])]), C.k, { width: 1.3 });
    line(g, E.map((v, i) => [A.X(v), A.Y(cv.k0[i])]), C.far, { width: 1.8 });
    const e = m.E[k];
    g.strokeStyle = ink(); g.setLineDash([3, 2]); g.beginPath(); g.moveTo(A.X(e), A.Y0); g.lineTo(A.X(e), A.Y1); g.stroke(); g.setLineDash([]);
    A.unclip();
  }
  function farPlot(g, L, box, k, split = true) {
    const m = P.meta, b = P.blobs;
    if (m.curve && split) {
      const [x, y, w, h] = box, h1 = Math.round(h * 0.58);
      box = [x, y, w, h1 - 2];
      curvePlot(g, L, [x, y + h1, w, h - h1], k);
    }
    const [th0, dth, nth] = m.theta;
    const ths = Array.from({ length: nth }, (_, i) => th0 + i * dth);
    const row = (arr) => arr.subarray(k * nth, (k + 1) * nth);
    const kf = row(b.kf), err = b.kf_err ? row(b.kf_err) : null;
    const in30 = ths.map((v) => Math.abs(v) <= 30.0001);
    const yr = range(Array.from(kf).filter((_, i) => in30[i]).concat([2 * m.res_far]));
    const E = m.E[k];
    const items = [[C.far, t("κ(θ) at this energy")], [C.res, t("not resolved (|κ| < {r})", { r: fmt(m.res_far, ".1e") }), "band"]];
    if (on.comp && err) items.push([C.comp, t("± companion runs"), "band"]);
    if (b.kint) items.push([C.int, t("energy-integrated"), "dash"]);
    // a narrow panel (a phone) names only the energy: the whole title would be cut (review R-W3, W3-4's check)
    const ea = { e: fmt(E, ".3g"), r: fmt(m.a * Math.sqrt(E), ".3g") };
    const ylab = box[2] < 260 ? t("E = {e} E₀, a/λ_E = {r}", ea) : t("far field at E = {e} E₀ (a/λ_E = {r})", ea);
    const A = axes(g, L, box, { xr: [-30, 30], yr, xlabel: t("angle θ from the axis, °"), ylabel: ylab, name: "far", legend: items });
    A.clip();
    g.fillStyle = C.res; g.globalAlpha = 0.3; g.fillRect(A.X0, A.Y(m.res_far), A.X1 - A.X0, A.Y(-m.res_far) - A.Y(m.res_far)); g.globalAlpha = 1;
    if (on.comp && err) band(g, ths.map((v) => A.X(v)), ths.map((_, i) => A.Y(kf[i] - err[i])), ths.map((_, i) => A.Y(kf[i] + err[i])), C.comp, 0.35);
    if (b.kint) line(g, ths.map((v, i) => [A.X(v), A.Y(b.kint[i])]), C.int, { dash: [4, 3], width: 1.3 });
    line(g, ths.map((v, i) => [A.X(v), A.Y(kf[i])]), C.far, { width: 2 });
    A.unclip();
    const kf0 = m.kf0[k];  // null below the point's threshold (the run's message carries no value there)
    (L.shown || (L.shown = [])).push({ name: "kf0", v: kf0 ?? null, thr: m.res_far0 ?? m.res_far });
    label(g, L, kf0 === null || kf0 === undefined ? t("κ(0) below the resolution") : t("κ(0) = {k}", { k: fmt(kf0, ".3g") }), A.X1 - 4, A.Y1 - 6, { align: "right", name: "kf0", font: "10.5px system-ui, sans-serif", bg: true });
  }
  // the connected amplitudes |c_T| ÷ |A_ABC| at θ = 0 (bars, log scale), the closures' quality and ε(0) with its four
  // groups (the words of the interface's language, review R-W3, W3-12), every line whole (W3-4); a value below the
  // point's threshold is null in the run's message and shown as not resolved (W3-1). On a phone the panel is a row of
  // the canvas's width.
  function ampPlot(g, L, box, meta, k) {
    const [x, y, w, h] = box;
    frameBox(g, box);
    const rf0 = meta.res_far0 ?? meta.res_far;
    // a line's box is its font size + 3 px (``label``): lines 14 px apart stay apart
    const tw = w - 10, F = "10px system-ui, sans-serif", FQ = "10.5px system-ui, sans-serif", LH = 14;
    const v = (o) => (o && o[k] !== null && o[k] !== undefined ? fmt(o[k], ".2g") : t("not resolved"));
    const gv = (key) => { const a = meta.groups[key]; return a && a[k] !== null && a[k] !== undefined ? fmt(a[k], ".2g") : "< " + fmt(rf0, ".1e"); };
    const q = meta.quality, e0 = meta.eps0[k];
    // what the panel prints at θ = 0 against the point's threshold (r03_screens.mjs: nothing below it is a value)
    (L.shown || (L.shown = [])).push({ name: "eps0", v: e0 ?? null, thr: rf0 },
      ...Object.keys(meta.groups).map((g_) => ({ name: g_, v: meta.groups[g_][k] ?? null, thr: rf0 })));
    const texts = [
      [t("leak |c₀|/|c_A| {l} · scattering |c_AC|/|c_A| {s}", { l: v(q.leak.A), s: v(q.scattering.AC.A) }), "q1", FQ, null],
      [t("|c_AB|/|c_A| {p} · |c_ABC|/|c_A| {tr}", { p: v(q.scattering.AB.A), tr: v(q.triple.A) }), "q2", FQ, null],
      [e0 === null || e0 === undefined ? t("ε(0) ÷ |A_ABC|²: below the far field's resolution (< {r})", { r: fmt(rf0, ".1e") })
        : t("ε(0) ÷ |A_ABC|² = {e}, in four groups:", { e: fmt(e0, ".2g") }), "q3", F, muted()],
      [t("triple |c_ABC|² {a} · triple × the rest {b}", { a: gv("triple"), b: gv("triple_cross") }), "q4", F, muted()],
      [t("looped pairs {c} · pairs × pairs {d}", { c: gv("looped_pairs"), d: gv("pair_pairs") }), "q5", F, muted()],
    ];
    const title = t("connected amplitudes |c_T| ÷ |A_ABC| at θ = 0, E = {e} E₀", { e: fmt(meta.E[k], ".3g") });
    const nT = wrapLines(g, title, tw, "11px system-ui, sans-serif").length;
    const nQ = texts.reduce((n, [s, , f]) => n + wrapLines(g, s, tw, f).length, 0);
    wrapLabel(g, L, title, x + 5, y + 13, { maxw: tw, color: muted(), font: "11px system-ui, sans-serif", name: "ampt", lh: 14.5 });
    const keys = ["0", "A", "B", "C", "AB", "BC", "AC", "ABC"];
    const col = (s) => (s === "0" ? C.leak : s.length === 1 ? C.one : s.length === 2 ? C.pair : C.triple);
    const lo = -7, hi = 0.3;
    const txtH = nQ * LH + 4;
    const X0 = x + 30, X1 = x + w - 6, Y0 = y + 10 + 14.5 * nT, Y1 = y + h - 16 - txtH;
    const Yv = (val) => Y1 - (val - lo) / (hi - lo) * (Y1 - Y0);
    g.strokeStyle = css("--line") || "#ddd";
    // the decades' labels every `step` decades from 10⁰ down, at least 13 px apart (a short chart on a phone)
    const perDec = (Y1 - Y0) / (hi - lo);
    const step = [1, 2, 3, 6].find((n) => n * perDec >= 13) || 0;
    for (let e = lo; e <= 0; e += 1) {
      g.beginPath(); g.moveTo(X0, Yv(e)); g.lineTo(X1, Yv(e)); g.stroke();
      if (step ? e % step === 0 : e === 0) label(g, L, pow10(e), X0 - 3, Yv(e) + 4, { align: "right", color: muted(), name: "ampy", font: "10px system-ui, sans-serif" });
    }
    // the far field's threshold at θ = 0: amplitudes below it are not resolved (shaded, no bar)
    if (rf0 > 0) { const yr = Yv(Math.max(lo, Math.log10(rf0))); g.fillStyle = C.res; g.globalAlpha = 0.3; g.fillRect(X0, yr, X1 - X0, Y1 - yr); g.globalAlpha = 1; }
    const bw = (X1 - X0) / keys.length;
    let lastR = -Infinity;
    keys.forEach((s, i) => {
      const val = meta.connected[s] ? meta.connected[s][k] : null;
      const xb = X0 + i * bw + bw * 0.18, wb = bw * 0.64;
      if (val !== null && val !== undefined && val > 0) {
        const lv = Math.max(lo, Math.log10(val));
        g.fillStyle = col(s); g.fillRect(xb, Yv(lv), wb, Y1 - Yv(lv));
      }
      const txt = bw >= 34 ? (s === "0" ? "c₀" : "c_" + s) : (s === "0" ? "0" : s);
      g.font = "10px system-ui, sans-serif";
      const tww = g.measureText(txt).width, cx = xb + wb / 2;
      if (cx - tww / 2 > lastR + 2) { label(g, L, txt, cx, Y1 + 12, { align: "center", color: ink(), name: "ampx", font: "10px system-ui, sans-serif" }); lastR = cx + tww / 2; }
    });
    let ty = Y1 + 26;
    for (const [s, name, font, color] of texts) ty += LH * wrapLabel(g, L, s, x + 5, ty, { maxw: tw, color, font, name, lh: LH });
  }
  function distPlot(g, L, box, meta, blobs) {
    const d = meta.dist;
    if (!d) { frameBox(g, box); label(g, L, t("no distance curve: one energy recorded"), box[0] + 6, box[1] + 16, { color: muted(), name: "nodist" }); return; }
    const k0 = d.k0, km = d.kmax;
    let kint0 = null, kintm = null;
    if (blobs.kint) {
      const [th0, dth, nth] = meta.theta;
      kint0 = blobs.kint[Math.round(-th0 / dth)];
      kintm = 0; for (let i = 0; i < nth; i++) if (Math.abs(th0 + i * dth) <= 30.0001) kintm = Math.max(kintm, Math.abs(blobs.kint[i]));
    }
    const rf0 = meta.res_far0 ?? meta.res_far;
    const yr = range([...k0, ...km, kint0 ?? 0, kintm ?? 0, 2 * rf0]);
    const xr = [d.L[0] * 0.9, d.L[d.L.length - 1] * 1.1];
    const items = [[C.k, t("κ(0)")], [C.far, t("largest |κ|, |x| ≤ d + a")], [C.res, t("not resolved by the line (|κ| < {r})", { r: fmt(rf0, ".1e") }), "band"]];
    if (kint0 !== null) items.push([C.int, t("far field (energy-integrated)"), "dash"]);
    const A = axes(g, L, box, { xr, yr, logx: true, xlabel: t("screen distance L, λ (log scale)"), ylabel: t("κ against the screen's distance"), name: "dist", legend: items });
    A.clip();
    g.fillStyle = C.res; g.globalAlpha = 0.3; g.fillRect(A.X0, A.Y(rf0), A.X1 - A.X0, A.Y(-rf0) - A.Y(rf0)); g.globalAlpha = 1;
    g.strokeStyle = css("--line") || "#ccc"; g.beginPath(); g.moveTo(A.X0, A.Y(0)); g.lineTo(A.X1, A.Y(0)); g.stroke();
    g.strokeStyle = muted(); g.setLineDash([2, 3]); g.beginPath(); g.moveTo(A.X(d.zL), A.Y0); g.lineTo(A.X(d.zL), A.Y1); g.stroke(); g.setLineDash([]);
    if (kint0 !== null) {
      line(g, [[A.X0, A.Y(kint0)], [A.X1, A.Y(kint0)]], C.int, { dash: [4, 3], width: 1.2 });
      line(g, [[A.X0, A.Y(kintm)], [A.X1, A.Y(kintm)]], C.int, { dash: [1, 3], width: 1.2 });
    }
    line(g, d.L.map((v, i) => [A.X(v), A.Y(k0[i])]), C.k, { width: 1.8 });
    line(g, d.L.map((v, i) => [A.X(v), A.Y(km[i])]), C.far, { width: 1.8 });
    for (let i = 0; i < d.L.length; i++) { dot(g, A.X(d.L[i]), A.Y(k0[i]), 2.2, C.k); dot(g, A.X(d.L[i]), A.Y(km[i]), 2.2, C.far); }
    A.unclip();
    label(g, L, t("this screen"), A.X(d.zL) + 3, A.Y0 + 12, { color: muted(), name: "thisL", font: "10px system-ui, sans-serif" });
  }
  function loopedImages(g, L, box, meta, blobs) {
    const im = meta.images;
    const [x, y, w, h] = box;
    if (!im) { frameBox(g, box); return; }
    if (w < 300) {  // a phone: c_AB alone
      plane(g, L, [x, y, w, h - 16], { u8: blobs.img_AB, shape: im.shape, xr: im.x, zr: im.z, kind: "log", key: "pAB", closure: "ABC", title: t("looped wave c_AB at E₀"), name: "lab" });
      logLegend(g, L, [x, y + h - 15, w], "plog");
      return;
    }
    const half = Math.floor(w / 2);
    plane(g, L, [x, y, half - 2, h - 16], { u8: blobs.img_AB, shape: im.shape, xr: im.x, zr: im.z, kind: "log", key: "pAB", closure: "ABC", title: t("looped wave c_AB at E₀"), name: "lab" });
    plane(g, L, [x + half, y, w - half, h - 16], { u8: blobs.img_ABC_c, shape: im.shape, xr: im.x, zr: im.z, kind: "log", key: "pABC", closure: "ABC", title: t("looped wave c_ABC at E₀"), name: "labc" });
    logLegend(g, L, [x, y + h - 15, w], "plog", t("log scale, ÷ the triple wave's peak"));
  }

  // --- the canvas ------------------------------------------------------------------------------------------------------
  function sizeCanvas(c) {
    const dpr = Math.min(window.devicePixelRatio || 1, 2), W = c.clientWidth, Hh = c.clientHeight;
    if (!W || !Hh) return null;
    if (c.width !== Math.round(W * dpr) || c.height !== Math.round(Hh * dpr)) { c.width = Math.round(W * dpr); c.height = Math.round(Hh * dpr); }
    const g = fresh2d(c.getContext("2d"), dpr);
    g.fillStyle = css("--canvas") || "#fff"; g.fillRect(0, 0, W, Hh);
    return { g, W, H: Hh };
  }
  function draw() {
    const s = sizeCanvas(cv);
    if (!s) return;
    const { g, W } = s;
    const L = { w: W, h: s.H, labels: [], mode, screen };
    let Hp = s.H;
    if (screen === "watch" && W >= 700) Hp = s.H - CAPTION_BAND;
    const wide = W >= 700;
    if (H && mode === "run") {
      const looped = H.r03.show === "looped";
      const b = {};
      if (wide) { b.images = [4, 4, Math.round(W * 0.6) - 6, Hp - 8]; const rx = Math.round(W * 0.6) + 2; b.screen = [rx, 4, W - rx - 4, Math.round((Hp - 8) * 0.58)]; b.amps = [rx, 8 + b.screen[3], W - rx - 4, Hp - 12 - b.screen[3]]; }
      else { b.images = [4, 4, W - 8, Math.round(Hp * (looped ? 0.42 : 0.36))]; const ry = b.images[3] + 8; b.screen = [4, ry, W - 8, Math.round((Hp - ry) * 0.5)]; b.amps = [4, ry + b.screen[3] + 4, W - 8, Hp - ry - b.screen[3] - 8]; }
      L.panels = b;
      runImages(g, L, b.images, looped);
      runScreen(g, L, b.screen);
      const res = R.result && R.result.t <= nowT + 1e-30 ? R.result : null;
      if (res) { P = { meta: res, blobs: R.rblobs }; ampPlot(g, L, b.amps, res, eIndex()); }
      else { frameBox(g, b.amps); label(g, L, t("κ and the connected amplitudes appear when every run has left the window (one common end)."), b.amps[0] + 6, b.amps[1] + 16, { color: muted(), name: "wait", maxw: b.amps[2] - 12 }); }
    } else if (H && mode === "family" && P) {
      const k = eIndex();
      const b = {};
      if (wide) {
        const cw = Math.floor((W - 8) / 3), rh = Math.floor((Hp - 8) / 2);
        b.near = [4, 4, cw - 4, rh - 4]; b.far = [4 + cw, 4, cw - 4, rh - 4]; b.amps = [4 + 2 * cw, 4, W - 8 - 2 * cw, rh - 4];
        b.dist = [4, 4 + rh, cw - 4, Hp - 8 - rh]; b.looped = [4 + cw, 4 + rh, W - 8 - cw, Hp - 8 - rh];
      } else {
        // a phone: two rows of two plots, then the amplitudes across the canvas (the stationary looped waves need a
        // wide screen: at this size they would be a strip a few pixels wide; Watch «Where κ comes from» shows the
        // looped waves in time on a phone)
        const cw = Math.floor((W - 8) / 2), r3 = Math.max(150, Math.round((Hp - 8) * 0.34)), rh = Math.floor((Hp - 8 - r3) / 2);
        b.near = [4, 4, cw - 3, rh - 3]; b.far = [4 + cw, 4, W - 8 - cw, rh - 3];
        b.curve = [4, 4 + rh, cw - 3, rh - 3]; b.dist = [4 + cw, 4 + rh, W - 8 - cw, rh - 3];
        b.amps = [4, 4 + 2 * rh, W - 8, Hp - 8 - 2 * rh];
      }
      L.panels = b;
      nearPlot(g, L, b.near, P.meta, P.blobs, t("κ(x) on the screen (L = {L} λ)", { L: fmt(H.r03.geometry.L, "g") }));
      farPlot(g, L, b.far, k, !b.curve);
      if (b.curve) curvePlot(g, L, b.curve, k);
      ampPlot(g, L, b.amps, P.meta, k);
      distPlot(g, L, b.dist, P.meta, P.blobs);
      if (b.looped) {
        if (on.looped) loopedImages(g, L, b.looped, P.meta, P.blobs);
        else { frameBox(g, b.looped); label(g, L, t("«looped waves» is off"), b.looped[0] + 8, b.looped[1] + 20, { color: muted(), name: "off" }); }
      }
    } else {
      label(g, L, t("computing…"), 10, 24, { color: muted(), name: "wait" });
    }
    cv.__layout = L;
  }
  const pending = new Set();
  function later(name, fn) {
    if (pending.has(name)) return;
    pending.add(name);
    requestAnimationFrame(() => { pending.delete(name); fn(); });
  }

  return {
    center: wrap,
    rightPanels: [],
    quantSafe: QUANT_SAFE,
    // i18n-msgids: "companion runs" "looped waves"
    overlays: OVERLAYS.map((o) => ({ ...o, label: t(o.label) })),
    setOverlay(id, v) { on[id] = !!v; later("draw", draw); },
    setAxis(a) { axis = a; later("draw", draw); },
    help: () => el("div", {}, el("h4", {}, t("Sorkin's κ of a real plate")),
      el("p", {}, t("Three slits A, B, C in a plate of finite thickness and height. The eight closures — every combination of open slits, the others closed in a stated way, and the closed plate — run from one packet by the exact Schrödinger equation, every numerical choice shared and all ended at one time. Sorkin's ε = P_ABC − P_AB − P_BC − P_AC + P_A + P_B + P_C − P_0 vanishes when what passes each slit does not depend on the others; κ = ε / I_max, I_max the triple pattern's central maximum (Sawant et al.): P_ABC(0) where the centre is bright, the pair of peaks next to it where the centre is dark (the screen of a thick wall).")),
      el("p", {}, t("With the Born rule and a linear wave equation κ ≠ 0 comes only from the apparatus: the connected (looped) amplitudes c_T, what opening one slit changes in what passes the others (c_AB = ψ_AB − ψ_A − ψ_B + ψ₀). Every term of ε holds one. This κ is the floor a test of the Born rule must beat; the world computes it for scaled plates (a ≈ λ), not for a real species.")),
      el("p", {}, t("On the screen: κ(x) of the time-integrated flux (the packet's band of energies); in the far field: κ(θ) per energy. A far-field value below ten times the screen's measured resolution is not a value: shaded on the plots, «not resolved» in the readouts and the amplitudes' panel. The companion runs (a coarser grid, twice the time step) bound the numerical error; κ against the screen's distance comes from the far-field line's spectrum. Every result is a hypothesis until it is reproduced."))),
    reset() { resetOwn(); later("draw", draw); },
    snapshot() {
      return { waves: R.waves.length, screens: R.screens.length, result: R.result, rblobs: R.rblobs, trackT: R.trackT.length,
               tracks: R.tracks.map((T) => (T ? T.length : -1)), slits: R.slits };
    },
    restore(k) {
      R.waves.length = k.waves; R.screens.length = k.screens; R.result = k.result; R.rblobs = k.rblobs;
      R.trackT.length = k.trackT; R.tracks.length = k.tracks.length; R.slits = k.slits;
      k.tracks.forEach((n, i) => { if (n < 0) delete R.tracks[i]; else R.tracks[i].length = n; });
      later("draw", draw);
    },
    onHeader(h) {
      resetOwn(); H = h; mode = h.mode || "run";
      later("draw", draw);
    },
    onMessage(meta, blobs) {
      switch (meta.type) {
        case "waves8": R.waves.push({ t: meta.t, shape: meta.shape, norms: meta.norms, blobs }); break;
        case "tracks":
          R.slits = blobs.slit; R.trackT.push(meta.t);
          for (let p = 0; p < meta.n; p++) (R.tracks[p] || (R.tracks[p] = [])).push(blobs.xz[2 * p], blobs.xz[2 * p + 1]);
          break;
        case "r03_screen": R.screens.push({ t: meta.t, x0: meta.x0, dx: meta.dx, n: meta.n, P: blobs.P, eps: blobs.eps }); later("draw", draw); break;
        case "r03_result": R.result = meta; R.rblobs = blobs; later("draw", draw); break;
        case "r03_point": P = { meta, blobs }; later("draw", draw); break;
        default: break;
      }
    },
    render(meta, tShown) {
      nowT = tShown; last = meta;
      draw();
    },
    get shown() { return last; },
  };
}
