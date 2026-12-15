// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// r01: when is the Aharonov–Bohm phase acquired? (RB1 design lfphys/sources/explore_RB1_2026-12-14_design.md §1.7).
// Drawing only: every number and curve is the run's (its messages and header). By the header's mode:
//  - "run" in the full player: r12's view (the 3-D scene, the plane's window, the screen; /viz/r12_double_slit_2d/view.js)
//    and beside it the panel «Flux and fringes» (this file's canvas): the flux s(t) the run applied with the time shown,
//    the shift per arrival time F(t_arr) with the line integral and the literal readings, the patterns near the axis
//    (the run, without flux, static), and at the end F and V/V0 with their error;
//  - "run" on Watch: one canvas: the wave |ψ|² on the plane with the Bohm trajectories by slit, and the same three plots;
//  - "switch" and "ramp" (Explore, axis screens): F and V/V0 of every run of the family against the switch time (or the
//    ramp's duration) with the line integral and the readings, a cursor at the run shown; its pattern near the axis
//    against the run without flux and the static one; its F per arrival time;
//  - "real" (Explore, an axis screen over the 12 set-ups and switches): F against the delay of the switch for the
//    interferometer shown by the line integral (an approximation, so marked) and the readings, on an axis stretched
//    about the emission, the passage and the detection (the header's segments: a window about each event, compressed
//    stretches between them, shaded; review R-W, W-1); beside it the scaled computation's family.
// canvas.__layout: the panels' boxes and every label's box (r01_screens.mjs checks them).
import { t, fmt } from "/static/js/i18n.js";
import { css, el, fresh2d, panel, fill } from "/static/js/ui.js";
import { createView as createV12View } from "/viz/r12_double_slit_2d/view.js";

// what the view accepts quantised (registry.view_declarations reads this literal)
export const QUANT_SAFE = { "wave.amp": "u8", "target.img": "u8", "frame.pos": "u16", "frame.y": "u16", "tracks.xz": "u16", "tracks.y": "u16" };
// the overlays it can toggle (registry.view_declarations reads the ids)
export const OVERLAYS = [
  { id: "readings", label: "literal readings", default: true },
  { id: "bins", label: "by arrival time", default: true },
];

const C = { run: "#e8590c", li: "#1c6dd0", none: "#868e96", static: "#2b8a3e", V: "#0c8599", A: "#0ca678", B: "#e8590c",
  no_change: "#a0522d", detection: "#862e9c", emission: "#c2255c", flight_average: "#5c940d", flux: "#5ab0ff" };
const READINGS = ["no_change", "detection", "emission", "flight_average"];
const DASH = { no_change: [2, 3], detection: [6, 3], emission: [3, 3, 8, 3], flight_average: [8, 4] };
// i18n-msgids: "no time-dependent shift" "flux at detection" "flux at emission" "flight average"
const RLAB = { no_change: "no time-dependent shift", detection: "flux at detection", emission: "flux at emission", flight_average: "flight average" };
const CAPTION_BAND = 144;  // px under the panels for Watch's caption on a desktop
const PHONE_PX = 500;

let STYLE = false;
function addStyle() {
  if (STYLE) return;
  STYLE = true;
  document.head.append(el("style", {}, `
.r01-c { flex: 1; min-height: 0; }
.r01-center { display: flex; flex-direction: column; flex: 1; min-height: 0; }
.r01-center > .r01-c { position: relative; }
@media (max-width: 999px) {
  .dm-stage:has(.r01-c) { aspect-ratio: auto; max-height: none; }
  .dm-stage .r01-c { flex: none; height: ${PHONE_PX}px; min-height: 0; }
  .dm-stage:has(.r01-c) > .dm-readouts { position: static; margin: 0; padding: 4px 8px; border: 0;
    border-top: 1px solid var(--line); border-radius: 0; opacity: 1; font-size: 12px; line-height: 1.25;
    grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 2px 10px; }
  .dm-stage:has(.r01-c) > .dm-readouts > .dm-readout { display: flex; flex-direction: column; min-width: 0; }
  .dm-stage:has(.r01-c) > .dm-readouts > .dm-readout > span { overflow-wrap: anywhere; }
}`));
}

export function createView(ctx) {
  addStyle();
  const screen = ctx.screen || "live";
  const full = !["watch", "explore", "lab"].includes(screen);
  const base = full ? createV12View(ctx) : null;
  const cv = el("canvas");
  const wrap = el("div", { class: "canvas-wrap r01-c" }, cv);
  const center = base ? el("div", { class: "r01-center" }, base.center, wrap) : wrap;
  // the full player of a run: this world's plots in a panel beside r12's scene
  const pcv = el("canvas", { style: { width: "100%", height: "420px", display: "block", borderRadius: "4px" } });
  const resBox = el("div", {});
  const ownPanel = panel(t("Flux and fringes"), el("div", {}, pcv, resBox));
  const rightPanels = base ? [ownPanel, ...base.rightPanels] : [];
  new ResizeObserver(() => redraw()).observe(cv);
  if (base) new ResizeObserver(() => redraw()).observe(pcv);
  const on = Object.fromEntries(OVERLAYS.map((o) => [o.id, o.default]));
  let H = null, mode = null, axis = null, last = null, nowT = Infinity, frameMeta = null;
  let R = null;  // a run's own data
  let F = null;  // a family's message and blobs
  let RL = null; // the real interferometers' curves

  function resetOwn() {
    H = null; mode = null; axis = null; last = null; nowT = Infinity; frameMeta = null; F = null; RL = null;
    R = { screens: [], bins: [], result: null, waves: [], tracks: [], trackT: [], slits: null, shownWave: -1, img: null };
  }
  resetOwn();

  // a label drawn inside the canvas (moved in when it would run past an edge), its box kept for the browser checks
  function label(g, L, s, x, y, { align = "left", color = null, font = "11px system-ui, sans-serif", name = "", maxw = null } = {}) {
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
    g.fillStyle = color || css("--ink") || "#222"; g.textAlign = "left";
    g.fillText(s, x0, yb);
    L.labels.push({ text: s, name, x0, y0: yb - h, x1: x0 + w, y1: yb + 3 });
    return w;
  }
  function frameBox(g, [x, y, w, h]) { g.strokeStyle = css("--line") || "#ccc"; g.lineWidth = 1; g.strokeRect(x + 0.5, y + 0.5, w - 1, h - 1); }
  function niceStep(x) {
    if (!(x > 0)) return 1;
    const e = Math.floor(Math.log10(x));
    for (const m of [1, 2, 5, 10]) { const v = m * 10 ** e; if (v >= x * (1 - 1e-12)) return v; }
    return 10 ** (e + 1);
  }
  // a plot's frame with ticks; returns the maps; a value outside the y range is not drawn there (clip)
  function axes(g, L, box, { xr, yr, xlabel, ylabel, logx = false, name = "", xtickFmt = null, legend: items = null, head = [], noxticks = false }) {
    const [x, y, w, h] = box, muted = css("--muted") || "#777";
    frameBox(g, box);
    const padL = 38, padB = 30, padR = 8;
    // above the plot area: the title (ylabel), the head's lines, the legend's rows (never over the data)
    const rows = items ? legendRows(g, items, w - 16) : 0;
    const padT = 18 + 14 * head.length + (rows ? 13 * rows + 4 : 0);
    head.forEach(([text, bold], i) => label(g, L, text, x + 6, y + 28 + 14 * i, { name: name + "head", maxw: w - 12, color: bold ? null : muted, font: bold ? "bold 11px system-ui, sans-serif" : "10.5px system-ui, sans-serif" }));
    if (items) legend(g, L, items, x + 8, y + 28 + 14 * head.length, w - 16, name + "legend");
    const X0 = x + padL, X1 = x + w - padR, Y0 = y + padT, Y1 = y + h - padB;
    const lx = (v) => (logx ? Math.log10(v) : v);
    const X = (v) => X0 + (lx(v) - lx(xr[0])) / (lx(xr[1]) - lx(xr[0])) * (X1 - X0);
    const Y = (v) => Y1 - (v - yr[0]) / (yr[1] - yr[0]) * (Y1 - Y0);
    g.strokeStyle = css("--line") || "#ddd"; g.lineWidth = 1;
    const nx = Math.max(2, Math.floor((X1 - X0) / 70));
    const xs = [];
    if (logx) { for (let e = Math.ceil(Math.log10(xr[0]) - 1e-9); e <= Math.floor(Math.log10(xr[1]) + 1e-9); e++) for (const m of [1, 2, 5]) { const v = m * 10 ** e; if (v >= xr[0] * (1 - 1e-9) && v <= xr[1] * (1 + 1e-9)) xs.push(v); } }
    else { const st = niceStep((xr[1] - xr[0]) / nx); for (let k = Math.ceil(xr[0] / st - 1e-9); k * st <= xr[1] + 1e-9 * st; k++) xs.push(k === 0 ? 0 : k * st); }
    let lastR = -Infinity;
    for (const v of noxticks ? [] : xs) {
      const Xv = X(v); g.beginPath(); g.moveTo(Xv, Y0); g.lineTo(Xv, Y1); g.stroke();
      const s = xtickFmt ? xtickFmt(v) : fmt(v, "g");
      if (Xv < X0 + 6 && v !== 0 && yr[0] >= 0) continue;  // the corner holds the y axis's 0
      g.font = "10px system-ui, sans-serif";
      const tw = g.measureText(s).width;
      if (Xv - tw / 2 > lastR + 4 && Xv + tw / 2 < x + w - 2) { label(g, L, s, Xv, Y1 + 12, { align: "center", color: muted, name: name + "xtick", font: "10px system-ui, sans-serif" }); lastR = Xv + tw / 2; }
    }
    const ny = Math.max(2, Math.floor((Y1 - Y0) / 26));
    const st = niceStep((yr[1] - yr[0]) / ny);
    let lastY = Infinity;
    for (let k = Math.ceil(yr[0] / st - 1e-9); k * st <= yr[1] + 1e-9 * st; k++) {
      const v = k === 0 ? 0 : k * st, Yv = Y(v);
      g.beginPath(); g.moveTo(X0, Yv); g.lineTo(X1, Yv); g.stroke();
      if (lastY - Yv < 13) continue;  // a short plot: the labels never touch
      label(g, L, fmt(v, "g"), X0 - 3, Yv + 4, { align: "right", color: muted, name: name + "ytick", font: "10px system-ui, sans-serif" });
      lastY = Yv;
    }
    if (xlabel) label(g, L, xlabel, X1, y + h - 4, { align: "right", color: muted, name: name + "xlabel", maxw: w - 10, font: "10px system-ui, sans-serif" });
    if (ylabel) label(g, L, ylabel, X0 + 2, y + 13, { color: muted, name: name + "ylabel", maxw: w - padL - 10 });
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
  function dot(g, x, y, r, color, hollow = false) {
    g.beginPath(); g.arc(x, y, r, 0, 2 * Math.PI);
    if (hollow) { g.strokeStyle = color; g.lineWidth = 1.5; g.stroke(); g.lineWidth = 1; } else { g.fillStyle = color; g.fill(); }
  }
  // how many rows a legend takes in a width
  function legendRows(g, items, w) {
    let lx = 0, rows = 1;
    g.font = "10.5px system-ui, sans-serif";
    for (const [, s] of items) {
      const wd = g.measureText(s).width + 20;
      if (lx + wd > w && lx > 0) { lx = 0; rows += 1; }
      lx += wd + 6;
    }
    return rows;
  }
  // a legend in rows inside a box; returns its height
  function legend(g, L, items, x, y, w, name) {
    let lx = x, ly = y;
    g.font = "10.5px system-ui, sans-serif";
    for (const [c, s, kind] of items) {
      const wd = g.measureText(s).width + 20;
      if (lx + wd > x + w && lx > x) { lx = x; ly += 13; }
      if (kind === "dot") dot(g, lx + 5, ly - 4, 3.2, c); else if (kind === "hollow") dot(g, lx + 5, ly - 4, 3.2, c, true);
      else { g.fillStyle = c; g.fillRect(lx, ly - 5, 12, 3); }
      label(g, L, s, lx + 15, ly, { name, color: css("--ink") || "#222", font: "10.5px system-ui, sans-serif", maxw: w });
      lx += wd + 6;
    }
    return ly - y + 13;
  }
  const dvOf = (tau) => (H && H.r01 ? (tau - H.r01.t_pass) / H.r01.d_v : NaN);

  // --- the run: its data up to the time shown ------------------------------------------------------------------------
  const upTo = (list) => { let n = list.length; while (n > 0 && list[n - 1].t > nowT + 1e-30) n -= 1; return n; };
  function runPlots(g, L, boxes) {
    const r = H.r01, muted = css("--muted") || "#777";
    const tauNow = frameMeta ? frameMeta.tau : 0;
    const bins = R.bins.slice(0, upTo(R.bins));
    const sc = R.screens.slice(0, upTo(R.screens)).pop();
    const res = R.result && R.result.t <= nowT + 1e-30 ? R.result : null;
    // the time axis shared by the flux and the arrivals (after the passage, in d/v), fixed by the set-up: from the
    // preparation to the packet's tail at the screen (L + 3σz after the plate at the mean speed)
    const G = H.geometry;
    const xr = [Math.min(-4, (r.ts_dv ?? 0) - 1, dvOf(0)), Math.max(4.5, (G.L + 3 * G.sigma_z) / G.d + 1)];
    // 1. the flux the run applied
    {
      const A = axes(g, L, boxes.flux, { xr, yr: [-0.15, 1.25], xlabel: t("time after the passage, d/v"), ylabel: t("flux Φ/Φ₁ the run applies"), name: "flux" });
      A.clip();
      const S = r.s_curve;
      const s1 = r.s1 || 1;
      line(g, S.t.map((tt, i) => [A.X(dvOf(tt)), A.Y(S.s[i] / s1)]), C.flux, { width: 2.2 });
      g.strokeStyle = muted; g.setLineDash([2, 3]);
      g.beginPath(); g.moveTo(A.X(0), A.Y0); g.lineTo(A.X(0), A.Y1); g.stroke();
      g.strokeStyle = C.run; g.setLineDash([]); g.lineWidth = 1.5;
      g.beginPath(); g.moveTo(A.X(dvOf(tauNow)), A.Y0); g.lineTo(A.X(dvOf(tauNow)), A.Y1); g.stroke(); g.lineWidth = 1;
      A.unclip();
      label(g, L, t("passage"), A.X(0) + 3, A.Y0 + 22, { color: muted, name: "passage", font: "10px system-ui, sans-serif" });
    }
    // 2. the shift per arrival time
    {
      const s1 = r.s1;
      const items = [[C.run, t("the run"), "dot"], [C.li, t("line integral")]];
      if (on.readings) for (const k of READINGS) items.push([C[k], t(RLAB[k])]);
      const A = axes(g, L, boxes.fbins, { xr, yr: [-0.1, 1.15], xlabel: t("arrival time after the passage, d/v"), ylabel: t("F by arrival time (a fraction of the static shift)"), name: "fbins", legend: items });
      A.clip();
      const wmax = Math.max(...bins.map((b) => b.w), 1e-300);
      if (on.readings) for (const k of READINGS) line(g, bins.map((b) => [A.X(dvOf(b.t_arr)), A.Y(b[k])]), C[k], { dash: DASH[k], width: 1.3 });
      line(g, bins.map((b) => [A.X(dvOf(b.t_arr)), A.Y(b.F_li)]), C.li, { width: 1.8 });
      for (const b of bins) if (b.w > 0.02 * wmax && Number.isFinite(b.F)) dot(g, A.X(dvOf(b.t_arr)), A.Y(b.F), 1.6 + 2.4 * Math.sqrt(b.w / wmax), C.run);
      A.unclip();
      if (!s1) label(g, L, t("no flux after the change: no shift to compare"), A.X0 + 6, A.Y0 + 14, { color: muted, name: "nos1" });
    }
    // 3. the patterns near the axis so far
    {
      const xs = r.x_near;
      const norm = (P) => { let s = 0; for (const v of P) s += v; return s > 0 ? Array.from(P, (v) => v / s) : null; };
      const sets = sc ? [["none", norm(sc.none), C.none, [4, 3]], ["static", sc.static ? norm(sc.static) : null, C.static, [2, 2]], ["main", norm(sc.main), C.run, []]] : [];
      let ymax = 0; for (const [, P] of sets) if (P) for (const v of P) ymax = Math.max(ymax, v);
      const A = axes(g, L, boxes.pattern, { xr: [xs[0], xs[xs.length - 1]], yr: [0, (ymax || 1) * 1.15], xlabel: t("x, λ"), ylabel: t("pattern near the axis (each normalised)"), name: "pat",
        legend: [[C.run, t("the run")], [C.none, t("no flux")], ...(sc && sc.static ? [[C.static, t("flux static")]] : [])] });
      A.clip();
      for (const [, P, c, dash] of sets) if (P) line(g, xs.map((x, i) => [A.X(x), A.Y(P[i])]), c, { dash, width: dash.length ? 1.3 : 2 });
      A.unclip();
      if (!sc) label(g, L, t("the wave has not reached the screen yet"), A.X0 + 6, A.Y0 + 14, { color: muted, name: "empty" });
    }
    return res;
  }
  function resultText(res) {
    if (!res) return [t("F and V/V₀ appear when every run has left the window (one common end).")];
    if (!Number.isFinite(res.F)) return [t("no flux after the change: no shift to compare")];
    return [
      t("F = {F} ± {e} (line integral {li}) · V/V₀ = {V} ± {ev} (line integral {vli})", { F: fmt(res.F, ".4f"), e: fmt(res.F_err, ".1e"), li: fmt(res.F_li, ".4f"), V: fmt(res.V_rel, ".4f"), ev: fmt(res.V_err, ".1e"), vli: fmt(res.V_li, ".4f") }),
      ...(Number.isFinite(res.F_static) ? [t("static flux: F = {Fs}", { Fs: fmt(res.F_static, ".4f") })] : []),
      t("literal readings: no change {a}, detection {b}, emission {c}, flight average {d}", { a: fmt(res.readings.no_change.F, ".3f"), b: fmt(res.readings.detection.F, ".3f"), c: fmt(res.readings.emission.F, ".3f"), d: fmt(res.readings.flight_average.F, ".3f") }),
    ];
  }

  // the wave on the plane (Watch): the latest image at or before the time shown, decoded when shown
  function waveImage(g, L, box) {
    const [x, y, w, h] = box, G = H.geometry, muted = css("--muted") || "#777";
    frameBox(g, box);
    // the plane: z (the beam) to the right, x up; the same scale on both axes
    const zr = [G.z[0], G.z[1]], xr = [G.x[0], G.x[1]];
    const s = Math.min((w - 8) / (zr[1] - zr[0]), (h - 22) / (xr[1] - xr[0]));
    const pw = s * (zr[1] - zr[0]), ph = s * (xr[1] - xr[0]);
    const ox = x + (w - pw) / 2, oy = y + 18 + (h - 22 - ph) / 2;
    const Z = (z) => ox + (z - zr[0]) * s, X = (xx) => oy + ph - (xx - xr[0]) * s;
    L.map = [ox, oy, pw, ph];
    let k = -1; for (let i = 0; i < R.waves.length; i++) if (R.waves[i].t <= nowT + 1e-30) k = i;
    if (k >= 0) {
      if (k !== R.shownWave) {
        const wv = R.waves[k], nx = wv.nx, nz = wv.nz;
        const off = document.createElement("canvas"); off.width = nz; off.height = nx;
        const og = off.getContext("2d"), im = og.createImageData(nz, nx);
        for (let ix = 0; ix < nx; ix++) for (let iz = 0; iz < nz; iz++) {
          const a = Math.min(1, wv.amp[ix * nz + iz] / 65535);
          const o = 4 * ((nx - 1 - ix) * nz + iz);
          im.data[o] = 20 + 235 * a; im.data[o + 1] = 30 + 200 * a * a; im.data[o + 2] = 60 + 120 * a; im.data[o + 3] = 255;
        }
        og.putImageData(im, 0, 0); R.img = off; R.shownWave = k;
      }
      g.imageSmoothingEnabled = true;
      g.drawImage(R.img, ox, oy, pw, ph);
    } else { g.fillStyle = "#0b0e14"; g.fillRect(ox, oy, pw, ph); }
    // the plate (two slits), the tube, the screen
    const pl = H.geometry;
    g.fillStyle = "rgba(200,208,218,0.55)";
    const zl = Z(-pl.w / 2), zr2 = Z(pl.w / 2);
    const edges = [xr[0], pl.centers[0] - pl.a / 2, pl.centers[0] + pl.a / 2, pl.centers[1] - pl.a / 2, pl.centers[1] + pl.a / 2, xr[1]];
    for (let i = 0; i < edges.length; i += 2) g.fillRect(zl, X(edges[i + 1]), zr2 - zl, X(edges[i]) - X(edges[i + 1]));
    const sNow = frameMeta && Number.isFinite(frameMeta.s_now) ? frameMeta.s_now : 0;
    g.fillStyle = Math.abs(sNow) > 0 ? C.flux : "#3a4350";
    g.beginPath(); g.arc(Z(0), X(0), Math.max(2.5, 2 * H.r01.tube_radius * s), 0, 2 * Math.PI); g.fill();
    g.strokeStyle = "rgba(255,255,255,0.7)"; g.beginPath(); g.moveTo(Z(pl.zL), X(pl.screen_half)); g.lineTo(Z(pl.zL), X(-pl.screen_half)); g.stroke();
    // the Bohm trajectories up to the time shown, by slit
    let upto = R.trackT.length; while (upto > 0 && R.trackT[upto - 1] > nowT + 1e-30) upto -= 1;
    g.save(); g.beginPath(); g.rect(ox, oy, pw, ph); g.clip();
    g.lineWidth = 1; g.globalAlpha = 0.75;
    for (let p = 0; p < R.tracks.length; p++) {
      const T = R.tracks[p]; if (!T) continue;
      g.strokeStyle = R.slits && R.slits[p] === 1 ? C.A : R.slits && R.slits[p] === 2 ? C.B : "#c8d0da";
      g.beginPath(); let pen = false;
      for (let i = 0; i < Math.min(T.length, 2 * upto); i += 2) {
        if (!Number.isFinite(T[i])) { pen = false; continue; }
        const px = Z(T[i + 1]), py = X(T[i]);
        if (pen) g.lineTo(px, py); else { g.moveTo(px, py); pen = true; }
      }
      g.stroke();
    }
    g.globalAlpha = 1; g.restore();
    label(g, L, t("the wave |ψ|² and the Bohm trajectories: slit A (x < 0), slit B"), x + 6, y + 13, { color: muted, name: "maptitle", maxw: w - 12 });
    label(g, L, sNow ? t("flux Φ/Φ₀ = {s}", { s: fmt(sNow, ".3g") }) : t("no flux now"), Z(0) + 8, X(0) - 6, { color: Math.abs(sNow) > 0 ? C.flux : muted, name: "fluxnow" });
  }

  // --- a family: F and V/V0 of every run against the switch time or the ramp's duration -----------------------------
  function famIndex(frame) {
    if (axis && axis.frames && axis.frames[axis.i] && axis.frames[axis.i].meta) return axis.frames[axis.i].meta.k;
    if (frame && Number.isInteger(frame.k)) return frame.k;
    return -1;
  }
  function famMain(g, L, box, k) {
    const fm = H.family, ramp = H.mode === "ramp", muted = css("--muted") || "#777";
    const xs = fm.values;
    const xr = ramp ? [xs[0] / 1.6, xs[xs.length - 1] * 1.6] : [-5, 5];
    const items = [[C.run, t("F, the computation"), "dot"], [C.li, t("F, line integral")], [C.V, t("V/V₀, the computation"), "hollow"], [C.V, t("V/V₀, line integral")]];
    if (on.readings) for (const kk of READINGS) items.push([C[kk], t(RLAB[kk])]);
    const A = axes(g, L, box, { xr, yr: [-0.12, 1.18], logx: ramp, xlabel: ramp ? t("ramp duration τ, d/v (log scale)") : t("switch time after the passage, d/v"),
      ylabel: t("F (dots) and V/V₀ (rings) of every run"), name: "main", legend: items });
    A.clip();
    g.strokeStyle = C.static; g.setLineDash([5, 4]); g.beginPath(); g.moveTo(A.X0, A.Y(F.meta.F_static)); g.lineTo(A.X1, A.Y(F.meta.F_static)); g.stroke();
    g.strokeStyle = C.none; g.beginPath(); g.moveTo(A.X0, A.Y(0)); g.lineTo(A.X1, A.Y(0)); g.stroke(); g.setLineDash([]);
    if (F.curves) {
      const ts = F.curves.ts;
      if (on.readings) for (const kk of READINGS) line(g, Array.from(ts, (v, i) => [A.X(v), A.Y(F.curves["F_" + kk][i])]), C[kk], { dash: DASH[kk], width: 1.3 });
      line(g, Array.from(ts, (v, i) => [A.X(v), A.Y(F.curves.V_li[i])]), C.V, { dash: [4, 3], width: 1.3 });
      line(g, Array.from(ts, (v, i) => [A.X(v), A.Y(F.curves.F_li[i])]), C.li, { width: 2 });
    } else {
      if (on.readings) for (const kk of READINGS) line(g, xs.map((v, i) => [A.X(v), A.Y(F.meta.readings[kk][i])]), C[kk], { dash: DASH[kk], width: 1.3 });
      line(g, xs.map((v, i) => [A.X(v), A.Y(F.meta.V_li[i])]), C.V, { dash: [4, 3], width: 1.3 });
      line(g, xs.map((v, i) => [A.X(v), A.Y(F.meta.F_li[i])]), C.li, { width: 2 });
    }
    const e = F.meta.F_err || 0;
    for (let i = 0; i < xs.length; i++) {
      const X = A.X(xs[i]);
      dot(g, X, A.Y(F.meta.V[i]), 3.6, C.V, true);
      if (e > 0) { g.strokeStyle = C.run; g.beginPath(); g.moveTo(X, A.Y(F.meta.F[i] - e)); g.lineTo(X, A.Y(F.meta.F[i] + e)); g.stroke(); }
      dot(g, X, A.Y(F.meta.F[i]), i === k ? 5.2 : 3.6, C.run);
    }
    if (k >= 0) { g.strokeStyle = css("--ink") || "#222"; g.setLineDash([2, 2]); g.beginPath(); g.moveTo(A.X(xs[k]), A.Y0); g.lineTo(A.X(xs[k]), A.Y1); g.stroke(); g.setLineDash([]); }
    if (!ramp) prepared(g, A);
    A.unclip();
    label(g, L, t("static: F = {f}", { f: fmt(F.meta.F_static, ".3f") }), A.X1 - 4, A.Y(F.meta.F_static) + 13, { align: "right", color: C.static, name: "static", font: "10px system-ui, sans-serif" });
    if (!ramp) prepLabel(g, L, A);
  }
  // the packet's preparation on a switch-time axis (d/v after the passage): a switch before it is a static flux for the
  // whole flight, so the curves step there (the model's instant preparation; review R-W, W-9)
  const prepX = () => -H.family.t_pass / H.family.d_v;
  function prepared(g, A) {
    const x = prepX();
    g.strokeStyle = css("--muted") || "#777"; g.setLineDash([1, 3]); g.lineWidth = 1.5;
    g.beginPath(); g.moveTo(A.X(x), A.Y0); g.lineTo(A.X(x), A.Y1); g.stroke(); g.setLineDash([]); g.lineWidth = 1;
  }
  function prepLabel(g, L, A) {
    const x = prepX();
    if (A.X(x) < A.X0 - 1) return;
    label(g, L, t("packet prepared"), A.X(x) + 3, A.Y1 - 6, { color: css("--muted") || "#777", name: "prepared", font: "10px system-ui, sans-serif" });
  }
  function famPattern(g, L, box, k) {
    const xs = F.x, nx = xs.length;
    const P = k >= 0 ? F.P.subarray(k * nx, (k + 1) * nx) : null;
    const norm = (Q) => { let s = 0; for (const v of Q) s += v; return s > 0 ? Array.from(Q, (v) => v / s) : null; };
    const sets = [[norm(F.P_none), C.none, [4, 3]], [norm(F.P_static), C.static, [2, 2]], [P ? norm(P) : null, C.run, []]];
    let ymax = 0; for (const [Q] of sets) if (Q) for (const v of Q) ymax = Math.max(ymax, v);
    const A = axes(g, L, box, { xr: [xs[0], xs[nx - 1]], yr: [0, (ymax || 1) * 1.15], xlabel: t("x, λ"), ylabel: t("pattern near the axis (each normalised)"), name: "pat",
      legend: [[C.run, t("this run")], [C.none, t("no flux")], [C.static, t("flux static")]] });
    A.clip();
    for (const [Q, c, dash] of sets) if (Q) line(g, Array.from(xs, (x, i) => [A.X(x), A.Y(Q[i])]), c, { dash, width: dash.length ? 1.3 : 2 });
    A.unclip();
  }
  function famBins(g, L, box, k) {
    const nb = F.meta.nb, tb = F.t_bins, w = F.w, fm = H.family;
    const Fb = k >= 0 ? F.F_bins.subarray(k * nb, (k + 1) * nb) : null, Lb = k >= 0 ? F.F_li_bins.subarray(k * nb, (k + 1) * nb) : null;
    const Vb = k >= 0 ? F.V_bins.subarray(k * nb, (k + 1) * nb) : null;
    const xv = Array.from(tb, (v) => (v - fm.t_pass) / fm.d_v);
    const A = axes(g, L, box, { xr: [xv[0] - 0.1, xv[nb - 1] + 0.1], yr: [-0.12, 1.18], xlabel: t("arrival time after the passage, d/v"), ylabel: t("this run by arrival time: F (dots), V/V₀ (rings)"), name: "bins",
      legend: [[C.run, t("F, the computation"), "dot"], [C.li, t("F, line integral")], [C.V, t("V/V₀"), "hollow"]] });
    A.clip();
    if (Lb) line(g, xv.map((x, i) => [A.X(x), A.Y(Lb[i])]), C.li, { width: 1.8 });
    let wmax = 0; for (const v of w) wmax = Math.max(wmax, v);
    if (Fb) for (let i = 0; i < nb; i++) {
      const r = 1.4 + 2.4 * Math.sqrt(w[i] / wmax);
      if (Number.isFinite(Vb[i])) dot(g, A.X(xv[i]), A.Y(Vb[i]), r, C.V, true);
      if (Number.isFinite(Fb[i])) dot(g, A.X(xv[i]), A.Y(Fb[i]), r, C.run);
    }
    A.unclip();
  }

  // --- real interferometers --------------------------------------------------------------------------------------------
  function realMain(g, L, box, k) {
    const muted = css("--muted") || "#777", kk = k < 0 ? 0 : k, c = H.real.combos[kk];
    const o0 = RL.meta.off[kk], o1 = RL.meta.off[kk + 1];
    const D = RL.delays.subarray(o0, o1), Li = RL.li.subarray(o0, o1);
    const segs = c.segments, nWin = segs.filter((sg) => sg[2] === "window").length, nStr = segs.length - nWin;
    const head = [[t(c.label), true], [t(c.switch_label), false],
      [t("d/2v = {h} fs; passage {p} ns, detection {d} ns after the emission", { h: fmt(c.half * 1e15, ".3g"), p: fmt(c.t_p * 1e9, ".4g"), d: fmt(c.t_d * 1e9, ".4g") }), false]];
    if (nStr) head.push([L.w >= 700 ? t("the axis is stretched about the emission, the passage and the detection; shaded: compressed") : t("shaded: compressed"), false]);
    const A = axes(g, L, box, { xr: [0, 1], yr: [-0.12, 1.18], xlabel: t("delay of the switch's start after the emission"),
      ylabel: t("F at this interferometer's scale"), name: "real", head, noxticks: true,
      legend: [[C.li, t("line integral (an approximation: first order)")], ...(on.readings ? READINGS.map((r) => [C[r], t(RLAB[r])]) : [])] });
    // the axis: every window an equal share of the width, every compressed stretch SW of it
    const SW = nStr ? Math.min(0.08, 0.3 / nStr) : 0, WW = (1 - SW * nStr) / nWin;
    const fr = []; let acc = 0;
    for (const sg of segs) { const w = sg[2] === "window" ? WW : SW; fr.push([acc, acc + w]); acc += w; }
    const U = (tt) => {
      let i = 0; while (i < segs.length - 1 && tt > segs[i][1]) i += 1;
      const [a, b] = segs[i], f = fr[i];
      return f[0] + (f[1] - f[0]) * Math.max(0, Math.min(1, (tt - a) / (b - a)));
    };
    const XT = (tt) => A.X(U(tt));
    A.clip();
    segs.forEach((sg, i) => { if (sg[2] !== "window") { g.fillStyle = "rgba(134,142,150,0.14)"; g.fillRect(A.X(fr[i][0]), A.Y0, A.X(fr[i][1]) - A.X(fr[i][0]), A.Y1 - A.Y0); } });
    const events = [[0, "emission"], [c.t_p, "passage"], [c.t_d, "detection"]];
    for (const [v] of events) { g.strokeStyle = muted; g.setLineDash([2, 3]); g.beginPath(); g.moveTo(XT(v), A.Y0); g.lineTo(XT(v), A.Y1); g.stroke(); g.setLineDash([]); }
    if (on.readings) for (const r of READINGS) line(g, Array.from(D, (x, i) => [XT(x), A.Y(RL["r_" + r][o0 + i])]), C[r], { dash: DASH[r], width: 1.5 });
    line(g, Array.from(D, (x, i) => [XT(x), A.Y(Li[i])]), C.li, { width: 2.4 });
    A.unclip();
    // the ticks: in every window its own unit (ps where the window is narrower than 1 ns, else ns) and nice step, the
    // unit on the window's last tick; none in the compressed stretches
    let lastR = -Infinity;
    segs.forEach((sg, i) => {
      if (sg[2] !== "window") return;
      const [a, b] = sg, ps = b - a < 1e-9, sc = ps ? 1e12 : 1e9, unit = ps ? t("ps") : t("ns");
      const px = A.X(fr[i][1]) - A.X(fr[i][0]), n = Math.max(2, Math.floor(px / 50));
      const st = niceStep((b - a) * sc / n), dec = Math.max(0, -Math.floor(Math.log10(st) + 1e-9));
      const ticks = [];
      for (let m = Math.ceil(a * sc / st - 1e-9); m * st <= b * sc + 1e-9 * st; m++) ticks.push(m === 0 ? 0 : m * st);
      g.font = "10px system-ui, sans-serif";
      const shown = [];
      ticks.forEach((v, j) => {
        const Xv = XT(v / sc), s = fmt(v, `.${dec}f`) + (j === ticks.length - 1 ? ` ${unit}` : "");
        g.strokeStyle = css("--line") || "#ddd"; g.beginPath(); g.moveTo(Xv, A.Y1); g.lineTo(Xv, A.Y1 + 3); g.stroke();
        const tw = g.measureText(s).width;
        if (Xv - tw / 2 > lastR + 5 && Xv + tw / 2 < box[0] + box[2] - 2) { shown.push([Xv, s]); lastR = Xv + tw / 2; }
      });
      for (const [Xv, s] of shown) label(g, L, s, Xv, A.Y1 + 12, { align: "center", color: muted, name: "realxtick", font: "10px system-ui, sans-serif" });
    });
    // the events' names (review R-W, W-11), on rows of their own where they would touch
    // i18n-msgids: "emission" "passage" "detection"
    const rows = [];
    g.font = "10px system-ui, sans-serif";
    for (const [v, name] of events) {
      const s = t(name), w = g.measureText(s).width, x0 = Math.max(2, Math.min(L.w - w - 2, XT(v) + 3));
      let r = 0; while (r < rows.length && rows[r] > x0 - 4) r += 1;
      rows[r] = x0 + w;
      label(g, L, s, x0, A.Y0 + 12 + 14 * r, { color: muted, name: "realevent", font: "10px system-ui, sans-serif" });
    }
  }
  function realScaled(g, L, box) {
    const fm = H.family, xs = fm.values, muted = css("--muted") || "#777";
    const A = axes(g, L, box, { xr: [-5, 5], yr: [-0.12, 1.18], xlabel: t("switch time after the passage, d/v"),
      ylabel: t("beside it, the scaled computation (d = {d} λ): F", { d: fmt(fm.geometry.d, "g") }), name: "scaled",
      legend: [[C.run, t("the Schrödinger equation"), "dot"], [C.li, t("line integral, same paths")]] });
    A.clip();
    if (F.curves) line(g, Array.from(F.curves.ts, (v, i) => [A.X(v), A.Y(F.curves.F_li[i])]), C.li, { width: 1.8 });
    for (let i = 0; i < xs.length; i++) dot(g, A.X(xs[i]), A.Y(F.meta.F[i]), 3.4, C.run);
    prepared(g, A);
    A.unclip();
    prepLabel(g, L, A);
    label(g, L, t("largest difference {d}", { d: fmt(Math.max(...F.meta.F.map((v, i) => Math.abs(v - F.meta.F_li[i]))), ".2g") }), A.X1 - 4, A.Y1 - 6, { align: "right", color: muted, name: "dmax", font: "10px system-ui, sans-serif" });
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
  function drawMain() {
    const s = sizeCanvas(cv);
    if (!s) return;
    const { g, W } = s;
    const L = { w: W, h: s.H, labels: [], mode, screen };
    let Hp = s.H;
    if (screen === "watch" && W >= 700) Hp = s.H - CAPTION_BAND;
    const wide = W >= 700;
    if (H && mode === "run" && !full) {
      const b = wide ? { map: [4, 4, Math.round(W * 0.56) - 6, Hp - 8] } : { map: [4, 4, W - 8, Math.round(Hp * 0.36)] };
      const rx = wide ? Math.round(W * 0.56) + 2 : 4, rw = wide ? W - rx - 4 : W - 8;
      const ry = wide ? 4 : b.map[1] + b.map[3] + 4, rh = wide ? Hp - 8 : Hp - ry - 4;
      const h1 = Math.round(rh * (wide ? 0.24 : 0.23)), h2 = Math.round(rh * (wide ? 0.4 : 0.42));
      b.flux = [rx, ry, rw, h1 - 2]; b.fbins = [rx, ry + h1, rw, h2 - 2]; b.pattern = [rx, ry + h1 + h2, rw, rh - h1 - h2];
      L.panels = b;
      waveImage(g, L, b.map);
      runPlots(g, L, b);
    } else if (H && (mode === "switch" || mode === "ramp") && F) {
      const k = famIndex(last);
      const b = wide ? { main: [4, 4, Math.round(W * 0.55) - 6, Hp - 8] } : { main: [4, 4, W - 8, Math.round(Hp * 0.46)] };
      const rx = wide ? Math.round(W * 0.55) + 2 : 4, rw = wide ? W - rx - 4 : W - 8;
      const ry = wide ? 4 : b.main[1] + b.main[3] + 4, rh = wide ? Hp - 8 : Hp - ry - 4;
      const h1 = Math.round(rh * 0.5);
      b.pattern = [rx, ry, rw, h1 - 2];
      b.bins = [rx, ry + h1, rw, rh - h1];
      L.panels = b;
      famMain(g, L, b.main, k);
      famPattern(g, L, b.pattern, k);
      if (on.bins) famBins(g, L, b.bins, k);
      else label(g, L, t("«by arrival time» is off"), b.bins[0] + 8, b.bins[1] + 20, { color: css("--muted") || "#777", name: "off" });
    } else if (H && mode === "real" && RL && F) {
      const k = famIndex(last);
      const b = wide ? { real: [4, 4, Math.round(W * 0.58) - 6, Hp - 8] } : { real: [4, 4, W - 8, Math.round(Hp * 0.63)] };
      b.scaled = wide ? [Math.round(W * 0.58) + 2, 4, W - Math.round(W * 0.58) - 6, Hp - 8] : [4, b.real[3] + 8, W - 8, Hp - b.real[3] - 12];
      L.panels = b;
      realMain(g, L, b.real, k);
      realScaled(g, L, b.scaled);
    } else if (H && mode === "run" && full) {
      L.panels = {};
    } else {
      label(g, L, t("computing…"), 10, 24, { color: css("--muted") || "#777", name: "wait" });
    }
    cv.__layout = L;
  }
  function drawPanel() {
    if (!base || !H || mode !== "run") return;
    const s = sizeCanvas(pcv);
    if (!s) return;
    const { g, W } = s;
    const L = { w: W, h: s.H, labels: [], mode, screen };
    const h1 = Math.round(s.H * 0.24), h2 = Math.round(s.H * 0.4);
    const b = { flux: [2, 2, W - 4, h1 - 2], fbins: [2, h1 + 2, W - 4, h2 - 2], pattern: [2, h1 + h2 + 2, W - 4, s.H - h1 - h2 - 4] };
    L.panels = b;
    const res = runPlots(g, L, b);
    pcv.__layout = L;
    fill(resBox, ...resultText(res).map((x) => el("div", { class: "help" }, x)));
  }
  function redraw() { drawMain(); drawPanel(); }
  const pending = new Set();
  function later(name, fn) {
    if (pending.has(name)) return;
    pending.add(name);
    requestAnimationFrame(() => { pending.delete(name); fn(); });
  }

  function showOwn(isRun) {
    if (!base) return;
    base.center.style.display = isRun ? "" : "none";
    wrap.style.display = isRun ? "none" : "";
    for (const p of base.rightPanels) p.style.display = isRun ? "" : "none";
    ownPanel.style.display = isRun ? "" : "none";
  }

  return {
    center,
    rightPanels,
    quantSafe: QUANT_SAFE,
    // i18n-msgids: "literal readings" "by arrival time"
    overlays: OVERLAYS.map((o) => ({ ...o, label: t(o.label) })),
    setOverlay(id, v) { on[id] = !!v; later("draw", redraw); },
    setAxis(a) { axis = a; later("draw", redraw); },
    help: () => el("div", {}, el("h4", {}, t("When is the Aharonov–Bohm phase acquired?")),
      el("p", {}, t("A thin tube of magnetic flux sits inside the plate between two slits. Its flux is switched on, switched off or ramped at a set time while an electron's packet flies through: the run solves the Schrödinger equation with the tube's vector potential A(r, t), whose induced field pushes the two paths along the beam in opposite directions.")),
      el("p", {}, t("F is the fringe shift near the axis as a fraction of the shift a static flux gives (1: the full static shift, 0: none); V/V₀ is the fringes' visibility relative to the run without flux. Both come from the runs; beside them, the line integral of A along the two paths, each point taken at the time the particle passes it (first order), and four literal readings of published formulas (no time-dependent shift, the flux at detection, at emission, averaged over the flight).")),
      el("p", {}, t("Every comparison is for this geometry and is a hypothesis until it is reproduced."))),
    reset() { if (base) base.reset(); resetOwn(); later("draw", redraw); },
    snapshot() {
      return { base: base ? base.snapshot() : null, screens: R.screens.length, bins: R.bins.length, result: R.result,
               waves: R.waves.length, trackT: R.trackT.length, tracks: R.tracks.map((T) => (T ? T.length : -1)), slits: R.slits };
    },
    restore(k) {
      if (base && k.base) base.restore(k.base);
      R.screens.length = k.screens; R.bins.length = k.bins; R.result = k.result; R.waves.length = k.waves; R.shownWave = -1;
      R.trackT.length = k.trackT; R.tracks.length = k.tracks.length; R.slits = k.slits;
      k.tracks.forEach((n, i) => { if (n < 0) delete R.tracks[i]; else R.tracks[i].length = n; });
      later("draw", redraw);
    },
    onHeader(h, blobs) {
      resetOwn(); H = h; mode = h.mode || "run";
      showOwn(mode === "run");
      if (base && mode === "run") base.onHeader(h, blobs);
      later("draw", redraw);
    },
    onMessage(meta, blobs) {
      if (base && mode === "run") base.onMessage(meta, blobs);
      switch (meta.type) {
        case "wave":
          if (!full) R.waves.push({ t: meta.t, nx: meta.shape[0], nz: meta.shape[1], amp: blobs.amp });
          break;
        case "tracks":
          if (!full) {
            R.slits = blobs.slit; R.trackT.push(meta.t);
            for (let p = 0; p < meta.n; p++) (R.tracks[p] || (R.tracks[p] = [])).push(blobs.xz[2 * p], blobs.xz[2 * p + 1]);
          }
          break;
        case "r01_screen": R.screens.push({ t: meta.t, main: blobs.main, none: blobs.none, static: blobs.static }); later("draw", redraw); break;
        case "r01_bins": {
          const nc = meta.cols.length;
          for (let i = 0; i < meta.n; i++) {
            const row = { t: meta.t };
            meta.cols.forEach((c, j) => { row[c] = blobs.rows[i * nc + j]; });
            R.bins.push(row);
          }
          later("draw", redraw);
          break;
        }
        case "r01_result": R.result = meta; later("draw", redraw); break;
        case "family": {
          const cur = {};
          if (blobs.curve_ts) { cur.ts = blobs.curve_ts; for (const k of meta.curve_keys) cur[k] = blobs["c_" + k]; }
          F = { meta, x: blobs.x, t_bins: blobs.t_bins, w: blobs.w, P: blobs.P, P_none: blobs.P_none, P_static: blobs.P_static,
                F_bins: blobs.F_bins, V_bins: blobs.V_bins, F_li_bins: blobs.F_li_bins, curves: blobs.curve_ts ? cur : null };
          later("draw", redraw);
          break;
        }
        case "real": RL = { meta, delays: blobs.delays, li: blobs.li }; for (const k of meta.keys) RL["r_" + k] = blobs["r_" + k]; later("draw", redraw); break;
        default: break;
      }
    },
    render(meta, tShown, blobs) {
      if (base && mode === "run") base.render(meta, tShown, blobs);
      nowT = tShown; frameMeta = meta; last = meta;
      drawMain(); drawPanel();
    },
    get shown() { return last; },
  };
}
