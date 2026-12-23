// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// S37 view (design lfphys/sources/explore_AB4_2026-12-19_design.md §3.3): three benches, drawn from the run's messages.
//  - The prism (header bench_kind "prism"): above, the whole bench from above at its scale (the slit, the iris, the lens,
//    the prism at the angle shown, the screen fixed in the room, the computed chief rays of seven colours to the screen);
//    beside it the prism enlarged with the same rays and those through the iris's edges; below, the screen's image (the
//    run's colours across the screen at the slit image's middle, its height the slit image's) with the screen's scale in
//    mm (zero where the d line falls at its minimum deviation). The screen's window is fixed per point: the union of the
//    parts lit at any position (and 15 % beyond), so the spectrum moves and stretches on it as the table turns; on the
//    turning table a second strip below enlarges the part lit at the position shown (its own scale). One exposure per
//    point: the 99.5th percentile of the image's brightest channel over every position is white, so the image dims
//    where less light arrives.
//  - Watch («flash»): the light's front on every drawn ray at the group path c·t (the run's group paths at the
//    vertices), and every bin of the screen lit from the moment the run says its first light arrives.
//  - Colours (bench_kind "colours"): the paper in the light, the same paper seen through the filter and the white paper
//    through the filter, as the run's sRGB (no chromatic adaptation: stated by the run), and the spectra (the light, the
//    paper's reflectance, the filter's transmittance, what reaches the eye).
//  - Rainbow (bench_kind "rainbow"): the sky around the point opposite the Sun as the run's colours by angle (the light
//    reflected once inside; twice, the secondary bow, as an overlay; the rest), and the same along one radius with a
//    scale in degrees.
// Drawing only: every number and every colour is the run's.
import { fmt, t } from "/static/js/i18n.js";
import { css, el, fresh2d } from "/static/js/ui.js";

// what the view accepts quantised (registry.view_declarations reads this literal)
export const QUANT_SAFE = { "shot.img": "rgb6sqrt", "shot.arr": "u16" };
// the overlays it can toggle (registry.view_declarations reads the ids)
export const OVERLAYS = [
  { id: "rays", label: "rays", default: true },
  { id: "scale", label: "the screen's scale", default: true },
  { id: "spectra", label: "the spectra", default: true },
  { id: "orders", label: "the second bow", default: true },
];
const PHONE_H = 380;
const PHONE_H_SKY = 320;  // the rainbow on a phone: the sky's radius is set by the width; its controls stay on the screen
const WATCH_BAND = 175;  // px under the view in Watch on a wide screen: the caption's place
let STYLE = false;
function addStyle() {
  if (STYLE) return;
  STYLE = true;
  document.head.append(el("style", {}, `
.s37-c { display: flex; flex-direction: column; flex: 1; min-height: 0; }
.s37-c .canvas-wrap { flex: 1; min-height: 0; }
@media (max-width: 999px) {
  .dm-stage:has(> .s37-c) { aspect-ratio: auto; max-height: none; }
  .dm-stage > div.s37-c { flex: none; min-height: 0; height: ${PHONE_H}px; }
  .dm-stage > div.s37-c.s37-short { height: ${PHONE_H_SKY}px; }
  .dm-stage:has(> .s37-c) > .dm-readouts { position: static; border: 0; border-top: 1px solid var(--line); border-radius: 0;
    margin: 0; opacity: 1; font-size: 12.5px; line-height: 1.25; padding: 3px 10px; gap: 1px 8px; }
}`));
}

const srgb = (x) => (x <= 0.0031308 ? 12.92 * x : 1.055 * Math.pow(x, 1 / 2.4) - 0.055);
const enc = (x) => Math.round(255 * srgb(Math.min(1, Math.max(0, x))));
// a ray's colour by its wavelength (a display choice for the drawn rays only, not the screen's computed colours)
function lamColor(l) {
  const stops = [[400, [120, 0, 200]], [440, [60, 40, 255]], [490, [0, 170, 255]], [520, [0, 200, 60]],
    [570, [210, 220, 0]], [600, [255, 140, 0]], [650, [255, 30, 0]], [700, [200, 0, 0]]];
  if (l <= stops[0][0]) return `rgb(${stops[0][1].join(",")})`;
  for (let i = 1; i < stops.length; i++) {
    if (l <= stops[i][0]) {
      const [l0, c0] = stops[i - 1], [l1, c1] = stops[i], f = (l - l0) / (l1 - l0);
      return `rgb(${c0.map((c, j) => Math.round(c + f * (c1[j] - c))).join(",")})`;
    }
  }
  return `rgb(${stops[stops.length - 1][1].join(",")})`;
}

export function createView(ctx) {
  addStyle();
  const cv = el("canvas", { class: "s37-canvas" });
  const wrap = el("div", { class: "canvas-wrap" }, cv);
  const center = el("div", { class: "s37-c" }, wrap);
  new ResizeObserver(() => ctx.requestRender && ctx.requestRender()).observe(cv);
  const on = Object.fromEntries(OVERLAYS.map((o) => [o.id, o.default]));
  let H = null, shots = [], axis = null, expo = null, spec = null, sky = null, fixwin = null;
  let L = {};
  const off = document.createElement("canvas");

  function label(g, text, x, y, size = 11, back = false) {
    g.font = `${size}px sans-serif`;
    const w = g.measureText(text).width;
    if (back) {
      const fill = g.fillStyle;
      g.globalAlpha = 0.8; g.fillStyle = css("--canvas") || "#fff"; g.fillRect(x - 2, y - size, w + 4, size + 4); g.globalAlpha = 1;
      g.fillStyle = fill;
    }
    g.fillText(text, x, y);
    (L.labels = L.labels || []).push({ x, y: y - size, w, h: size + 3, text, box: [x, y - size, x + w, y + 3] });
    return w;
  }
  const box4 = (b) => [b[0], b[1], b[0] + b[2], b[1] + b[3]];

  // --- the prism bench ---------------------------------------------------------------------------------------------
  function exposure() {
    if (expo !== null) return expo;
    const vals = [];
    for (const s of shots) {
      if (!s || !s.img) continue;
      const a = s.img;
      for (let i = 0; i < a.length; i += 3) { const m = Math.max(a[i], a[i + 1], a[i + 2]); if (m > 0) vals.push(m); }
    }
    vals.sort((x, y) => x - y);
    const q = vals.length ? vals[Math.min(vals.length - 1, Math.floor(0.995 * vals.length))] : 0;
    expo = q > 0 ? 1 / q : 1;
    return expo;
  }
  function polyline(g, s, r, map, front) {
    const V = s.rays.length / 2 / s.lams.length;
    let started = false, head = null;
    g.beginPath();
    for (let v = 0; v < V; v++) {
      const z = s.rays[(r * V + v) * 2], y = s.rays[(r * V + v) * 2 + 1];
      if (!Number.isFinite(z) || !Number.isFinite(y)) break;
      if (front !== undefined && s.gp) {
        const gpv = s.gp[r * V + v];
        if (gpv > front) {
          if (v > 0) {
            const z0 = s.rays[(r * V + v - 1) * 2], y0 = s.rays[(r * V + v - 1) * 2 + 1], g0 = s.gp[r * V + v - 1];
            const f = (front - g0) / (gpv - g0);
            head = map(z0 + f * (z - z0), y0 + f * (y - y0));
            g.lineTo(head[0], head[1]);
          }
          break;
        }
      }
      const [x, yy] = map(z, y);
      if (!started) { g.moveTo(x, yy); started = true; } else g.lineTo(x, yy);
    }
    g.stroke();
    return head;
  }
  function drawBenchPart(g, box, s, view, front) {
    const B = H.bench, [bx, by, bw, bh] = box, ink = css("--ink") || "#222", muted = css("--muted") || "#777";
    // the region shown: the whole bench, or the prism (the beam's 60 mm around it)
    let z0, z1, y0, y1;
    if (view === "all") {
      const zs = [B.slit_z, ...B.screen.map((p) => p[0])], ys = [0, ...B.screen.map((p) => p[1])];
      z0 = Math.min(...zs) - 20; z1 = Math.max(...zs) + 20; y0 = Math.min(...ys) - 20; y1 = Math.max(...ys) + 40;
    } else {
      const pts = (s.prisms || B.prisms[0]).flat();
      z0 = Math.min(...pts.map((p) => p[0])) - 70; z1 = Math.max(...pts.map((p) => p[0])) + 70;
      y0 = Math.min(...pts.map((p) => p[1])) - 50; y1 = Math.max(...pts.map((p) => p[1])) + 20;
    }
    const k = Math.min(bw / (z1 - z0), bh / (y1 - y0));
    const ox = bx + (bw - k * (z1 - z0)) / 2, oy = by + (bh - k * (y1 - y0)) / 2;
    const map = (z, y) => [ox + (z - z0) * k, oy + (y1 - y) * k];
    g.save(); g.beginPath(); g.rect(bx, by, bw, bh); g.clip();
    g.strokeStyle = muted; g.lineWidth = 1; g.strokeRect(bx + 0.5, by + 0.5, bw - 1, bh - 1);
    // the slit, the iris, the lens
    g.strokeStyle = ink; g.lineWidth = 2;
    let [x, y] = map(B.slit_z, 0); g.beginPath(); g.moveTo(x, y - 6); g.lineTo(x, y - 1.5); g.moveTo(x, y + 1.5); g.lineTo(x, y + 6); g.stroke();
    const ir = B.iris;
    [x, y] = map(ir.z, ir.a); const [, yb] = map(ir.z, -ir.a);
    g.beginPath(); g.moveTo(x, y - 8); g.lineTo(x, y); g.moveTo(x, yb); g.lineTo(x, yb + 8); g.stroke();
    g.lineWidth = 1; g.fillStyle = "rgba(116,192,252,0.35)"; g.strokeStyle = "#1971c2";
    const [lx, ly0] = map(B.lens.z, B.lens.semi), [, ly1] = map(B.lens.z, -B.lens.semi);
    g.beginPath(); g.ellipse(lx, (ly0 + ly1) / 2, Math.max(2, 3 * k * B.lens.t), (ly1 - ly0) / 2, 0, 0, 2 * Math.PI); g.fill(); g.stroke();
    // the prism(s) at the angle shown
    g.fillStyle = "rgba(116,192,252,0.35)";
    g.strokeStyle = "#1971c2";
    for (const tri of s.prisms || []) {
      g.beginPath(); tri.forEach(([z, yy], i) => { const [a, b] = map(z, yy); if (!i) g.moveTo(a, b); else g.lineTo(a, b); });
      g.closePath(); g.fill(); g.stroke();
    }
    // the screen
    g.strokeStyle = ink; g.lineWidth = 3;
    const [s0, s1] = B.screen.map((p) => map(p[0], p[1]));
    g.beginPath(); g.moveTo(s0[0], s0[1]); g.lineTo(s1[0], s1[1]); g.stroke(); g.lineWidth = 1;
    // the rays
    if (on.rays && s.rays) {
      g.lineWidth = view === "all" ? 1.2 : 1.5; g.globalAlpha = 0.85;
      const nChief = 7;
      for (let r = 0; r < s.lams.length; r++) {
        if (view === "all" && r >= nChief) continue;
        g.strokeStyle = lamColor(s.lams[r]);
        polyline(g, s, r, map, front);
      }
      g.globalAlpha = 1; g.lineWidth = 1;
    }
    g.restore();
    g.fillStyle = muted;
    if (view === "all") {
      label(g, t("slit"), Math.max(bx + 2, map(B.slit_z, 0)[0] - 8), Math.max(by + 12, map(B.slit_z, 0)[1] - 10), 11, true);
      const sc = map(B.screen_c[0], B.screen_c[1]);
      label(g, t("screen"), Math.min(bx + bw - 50, Math.max(bx + 2, sc[0] + 8)), Math.min(by + bh - 4, Math.max(by + 12, sc[1])), 11, true);
    } else {
      label(g, t("{glass}, n_d = {n}", { glass: B.glass, n: fmt(B.n_d, ".5f") }), bx + 4, by + 14, 11, true);
      if (s.inc !== undefined && s.inc !== null) label(g, t("incidence {i}°", { i: fmt(s.inc, ".1f") }), bx + 4, by + 28, 11, true);
    }
    return map;
  }
  // the bins lit visibly (a channel above 0.2 % of white at the point's exposure): [first u, last u] in mm, or null
  function litRange(s, kk) {
    if (!s || !s.img || !s.n) return null;
    let a = Infinity, b = -Infinity;
    for (let i = 0; i < s.n; i++) { if (kk * Math.max(s.img[3 * i], s.img[3 * i + 1], s.img[3 * i + 2]) > 0.002) { a = Math.min(a, i); b = Math.max(b, i); } }
    return Number.isFinite(a) ? [s.u0 + a * s.bin, s.u0 + (b + 1) * s.bin] : null;
  }
  const around = (r) => { const mid = (r[0] + r[1]) / 2, span = Math.max(20, (r[1] - r[0]) * 1.15); return [mid - span / 2, mid + span / 2]; };
  // the screen's fixed window of the point: every position's lit part (the screen does not move with the prism)
  function fixedWindow() {
    if (fixwin) return fixwin;
    const kk = exposure();
    let a = Infinity, b = -Infinity;
    for (const s of shots) { const r = litRange(s, kk); if (r) { a = Math.min(a, r[0]); b = Math.max(b, r[1]); } }
    fixwin = Number.isFinite(a) ? around([a, b]) : null;
    return fixwin;
  }
  function drawScreen(g, box, s, front, win, title) {
    const [bx, by, bw, bh] = box, muted = css("--muted") || "#777";
    g.fillStyle = "#000"; g.fillRect(bx, by, bw, bh);
    const kk = exposure(), lit = litRange(s, kk);
    if (!s || !s.img || !s.n || !lit) { g.fillStyle = "#bbb"; label(g, t("no light on the screen"), bx + 8, by + bh / 2 + 4, 12); }
    if (!s || !s.img || !s.n) return null;
    const n = s.n, u0 = s.u0, du = s.bin;
    const [w0, w1] = win || (lit ? around(lit) : [u0, u0 + n * du]);
    const kx = bw / (w1 - w0);
    const W = Math.max(1, Math.round(bw)), data = new Uint8ClampedArray(W * 4);
    for (let p = 0; p < W; p++) {  // each pixel the mean of the bins it covers (no smoothing between bins)
      const ua = w0 + p / kx, ub = w0 + (p + 1) / kx;
      const ia = Math.max(0, Math.floor((ua - u0) / du)), ib = Math.min(n - 1, Math.floor((ub - u0) / du));
      let r = 0, gg = 0, bb = 0, c = 0;
      for (let i = ia; i <= ib; i++) {
        if (front !== undefined && s.arr && !(s.arr[i] <= front)) { c++; continue; }
        r += s.img[3 * i]; gg += s.img[3 * i + 1]; bb += s.img[3 * i + 2]; c++;
      }
      if (c) { r /= c; gg /= c; bb /= c; }
      data[4 * p] = enc(r * kk); data[4 * p + 1] = enc(gg * kk); data[4 * p + 2] = enc(bb * kk); data[4 * p + 3] = 255;
    }
    off.width = W; off.height = 1;
    off.getContext("2d").putImageData(new ImageData(data, W, 1), 0, 0);
    g.imageSmoothingEnabled = false;
    const top = by + 4, hh = bh - (on.scale ? 26 : 8);
    // the screen's u grows toward the larger deviation (violet): drawn left to right as it lies on the screen seen from
    // the prism, red on the left
    g.drawImage(off, bx, top, bw, hh);
    if (on.scale) {
      g.strokeStyle = "#ccc"; g.fillStyle = "#ccc"; g.lineWidth = 1;
      const step = [0.5, 1, 2, 5, 10, 20, 50, 100].find((x) => x * kx >= 60) || 200;
      for (let u = Math.ceil(w0 / step) * step; u <= w1; u += step) {
        const x = bx + (u - w0) * kx;
        g.beginPath(); g.moveTo(x, top + hh); g.lineTo(x, top + hh + 5); g.stroke();
        label(g, fmt(u, ".4g"), Math.min(bx + bw - 26, Math.max(bx + 1, x - 8)), top + hh + 17, 10);
      }
      g.fillStyle = muted;
      g.font = "10px sans-serif";
      label(g, title, bx + bw - g.measureText(title).width - 6, by + 14, 10, true);
    }
    return { win: [w0, w1], lit };
  }
  function renderPrism(frame, W, Hc, g) {
    const k = axis ? axis.i : frame && Number.isInteger(frame.k) ? frame.k : 0;
    const s = shots[k] || shots.find(Boolean);
    if (!s) return;
    const front = H.mode === "flash" && frame && frame.front !== undefined && frame.front !== null ? frame.front : undefined;
    const pad = 8, phone = W < 700, two = H.mode === "turn";
    // Watch on a wide screen: the caption's band under the screen's image (it covers nothing drawn)
    const band = ctx.screen === "watch" && !matchMedia("(max-width: 999px)").matches ? WATCH_BAND : 0;
    const scrH = two ? Math.max(92, Math.min(phone ? 110 : 150, Hc * 0.34)) : Math.max(46, Math.min(phone ? 70 : 110, Hc * 0.24));
    const top = Hc - band - scrH - pad;
    let all, close;
    if (phone) {
      all = [pad, pad, W - 2 * pad, (top - 3 * pad) * 0.5];
      close = [pad, all[1] + all[3] + pad, W - 2 * pad, (top - 3 * pad) * 0.5];
    } else {
      all = [pad, pad, (W - 3 * pad) * 0.58, top - 2 * pad];
      close = [all[0] + all[2] + pad, pad, (W - 3 * pad) * 0.42, top - 2 * pad];
    }
    drawBenchPart(g, all, s, "all", front);
    drawBenchPart(g, close, s, "close", front);
    const fw = fixedWindow();
    if (two) {
      const h1 = Math.floor((scrH - 4) / 2);
      const scr = [pad, top, W - 2 * pad, h1], zoom = [pad, top + h1 + 4, W - 2 * pad, scrH - h1 - 4];
      const a = drawScreen(g, scr, s, front, fw, t("the screen, mm"));
      const b = drawScreen(g, zoom, s, front, null, t("enlarged, mm"));
      L.screen = box4(scr); L.zoom = box4(zoom);
      L.window = a && a.win; L.lit = a && a.lit; L.zoomWindow = b && b.win;
    } else {
      const scr = [pad, top, W - 2 * pad, scrH];
      const a = drawScreen(g, scr, s, front, fw, t("the screen, mm"));
      L.screen = box4(scr); L.window = a && a.win; L.lit = a && a.lit;
    }
    L.bench = box4(all); L.close = box4(close);
    L.scene = L.bench;
  }

  // --- colours -----------------------------------------------------------------------------------------------------
  function swatch(g, x, y, w, h, rgb, text) {
    const c = rgb.map((v) => enc(v));
    g.fillStyle = `rgb(${c.join(",")})`; g.fillRect(x, y, w, h);
    g.strokeStyle = css("--muted") || "#777"; g.strokeRect(x + 0.5, y + 0.5, w - 1, h - 1);
    g.fillStyle = css("--ink") || "#222";
    g.font = "11px sans-serif";
    if (g.measureText(text).width <= w + 6) { label(g, text, x, y + h + 14, 11); return; }
    // too wide for its patch (a phone): two lines, broken at the space nearest the middle
    const sp = [...text].map((c, i) => (c === " " ? i : -1)).filter((i) => i > 0);
    const cut = sp.length ? sp.reduce((a, b) => (Math.abs(b - text.length / 2) < Math.abs(a - text.length / 2) ? b : a)) : text.length;
    label(g, text.slice(0, cut), x, y + h + 14, 11);
    label(g, text.slice(cut + 1), x, y + h + 27, 11);
  }
  function renderColours(W, Hc, g) {
    const C = H.colours, pad = 10, phone = W < 700;
    const sw = Math.min(phone ? (W - 4 * pad) / 3 : 150, (Hc - 60) * (on.spectra ? 0.45 : 0.8));
    const y = pad + 4;
    const names = [t("the paper in this light"), t("through the filter"), t("white paper through the filter")];
    const keys = ["direct", "seen", "white"];
    const xs = keys.map((_, i) => pad + i * (sw + pad));
    keys.forEach((kk, i) => swatch(g, xs[i], y, sw, sw, C.rgb[kk], names[i]));
    L.swatches = [pad, y, xs[2] + sw, y + sw + 29];
    L.scene = L.swatches;
    if (on.spectra && spec) {
      const n = spec.length / 4, top = y + sw + 36, box = [pad, top, W - 2 * pad, Hc - top - pad];
      if (box[3] > 40) {
        const [bx, by, bw, bh] = box, ink = css("--ink") || "#222";
        g.strokeStyle = css("--muted") || "#777"; g.strokeRect(bx + 0.5, by + 0.5, bw - 1, bh - 1);
        const cols = ["#e8590c", "#495057", "#1971c2", "#2b8a3e"];
        const lbl = [t("light"), t("paper"), t("filter"), t("to the eye")];
        for (let c = 0; c < 4; c++) {
          let m = 0; for (let i = 0; i < n; i++) m = Math.max(m, spec[c * n + i]);
          const kk = c === 3 ? 1 / (m || 1) : 1;
          g.strokeStyle = cols[c]; g.lineWidth = c === 3 ? 2 : 1.2; g.beginPath();
          for (let i = 0; i < n; i++) { const xx = bx + (i / (n - 1)) * bw, yy = by + bh - 4 - Math.min(1, spec[c * n + i] * kk) * (bh - 20); if (!i) g.moveTo(xx, yy); else g.lineTo(xx, yy); }
          g.stroke(); g.lineWidth = 1;
          g.fillStyle = cols[c]; label(g, lbl[c], bx + 6 + c * Math.min(110, (bw - 10) / 4), by + 13, 11, true);
        }
        g.fillStyle = ink;
        label(g, "400", bx + 2, by + bh - 6, 10); label(g, t("700 nm"), bx + bw - 44, by + bh - 6, 10);
        L.spectra = box4(box);
      }
    }
  }

  // --- the rainbow -------------------------------------------------------------------------------------------------
  function skyAt(i) {  // the sky's linear rgb at bin i (the families summed; the secondary as the overlay says)
    const nb = sky.length / 9, out = [0, 0, 0];
    for (let f = 0; f < 3; f++) {
      if (f === 1 && !on.orders) continue;
      for (let c = 0; c < 3; c++) out[c] += sky[(f * nb + i) * 3 + c];
    }
    return out;
  }
  function renderRainbow(W, Hc, g) {
    const R = H.rainbow, nb = sky.length / 9, pad = 10, amax = 60, da = R.dalpha;
    const stripH = Math.min(70, Hc * 0.18), top = Hc - stripH - pad;
    const rad = Math.min((W - 2 * pad) / 2, top - 2 * pad - 14);
    const cx = W / 2, cy = pad + 14 + rad;
    // the sky: a half disc around the antisolar point, the colour at each pixel the run's at its angle
    const n = Math.max(1, Math.round(2 * rad)), m = Math.max(1, Math.round(rad));
    const data = new Uint8ClampedArray(n * m * 4);
    for (let r = 0; r < m; r++) for (let c = 0; c < n; c++) {
      const dx = (c + 0.5 - rad) / rad, dy = (rad - r - 0.5) / rad, a = Math.hypot(dx, dy) * amax;
      const i = Math.floor(a / da), o = 4 * (r * n + c);
      if (a > amax || i >= nb) { data[o + 3] = 0; continue; }
      const v = skyAt(i);
      data[o] = enc(v[0]); data[o + 1] = enc(v[1]); data[o + 2] = enc(v[2]); data[o + 3] = 255;
    }
    off.width = n; off.height = m;
    off.getContext("2d").putImageData(new ImageData(data, n, m), 0, 0);
    g.fillStyle = "#000"; g.beginPath(); g.arc(cx, cy, rad, Math.PI, 2 * Math.PI); g.fill();
    g.imageSmoothingEnabled = true;
    g.drawImage(off, cx - rad, cy - rad, 2 * rad, rad);
    g.strokeStyle = "#888"; g.fillStyle = css("--muted") || "#777";
    for (const a of [20, 40, 60]) {
      const rr = (a / amax) * rad; g.beginPath(); g.arc(cx, cy, rr, Math.PI, 2 * Math.PI); g.stroke();
      label(g, `${a}°`, cx + rr - 14, cy + 12, 10);
    }
    g.fillStyle = css("--ink") || "#222";
    label(g, t("the point opposite the Sun"), cx - 70, cy + 26, 10, true);
    L.sky = [cx - rad, cy - rad, cx + rad, cy + 30];
    L.scene = L.sky;
    // one radius, 30–60°, enlarged, with a scale
    const sx0 = pad, sw = W - 2 * pad, a0 = 30, a1 = 58, sy = top;
    const data2 = new Uint8ClampedArray(Math.round(sw) * 4);
    for (let p = 0; p < Math.round(sw); p++) {
      const a = a0 + (p / sw) * (a1 - a0), i = Math.floor(a / da), v = i < nb ? skyAt(i) : [0, 0, 0];
      data2[4 * p] = enc(v[0]); data2[4 * p + 1] = enc(v[1]); data2[4 * p + 2] = enc(v[2]); data2[4 * p + 3] = 255;
    }
    off.width = Math.round(sw); off.height = 1;
    off.getContext("2d").putImageData(new ImageData(data2, Math.round(sw), 1), 0, 0);
    g.imageSmoothingEnabled = false;
    g.drawImage(off, sx0, sy, sw, stripH - 18);
    g.fillStyle = css("--muted") || "#777"; g.strokeStyle = css("--muted") || "#777";
    for (let a = a0; a <= a1; a += 2) {
      const x = sx0 + ((a - a0) / (a1 - a0)) * sw;
      g.beginPath(); g.moveTo(x, sy + stripH - 18); g.lineTo(x, sy + stripH - 14); g.stroke();
      if (a % 4 === 2 || W > 700) label(g, `${a}°`, Math.min(sx0 + sw - 22, x - 8), sy + stripH - 2, 10);
    }
    L.strip = [sx0, sy, sx0 + sw, sy + stripH];
  }

  function render(frame) {
    const W = cv.clientWidth, Hc = cv.clientHeight;
    if (!W || !Hc || !H) return;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    if (cv.width !== Math.round(W * dpr) || cv.height !== Math.round(Hc * dpr)) { cv.width = Math.round(W * dpr); cv.height = Math.round(Hc * dpr); }
    L = {};
    const g = fresh2d(cv.getContext("2d"), dpr);
    g.fillStyle = css("--canvas") || "#fff"; g.fillRect(0, 0, W, Hc);
    if (H.bench_kind === "colours") renderColours(W, Hc, g);
    else if (H.bench_kind === "rainbow") { if (sky) renderRainbow(W, Hc, g); }
    else renderPrism(frame, W, Hc, g);
    cv.__layout = { ...L, labels: L.labels || [], phone: W < 700, w: W, h: Hc };
  }

  return {
    center,
    quantSafe: QUANT_SAFE,
    overlays: OVERLAYS.map((o) => ({ ...o, label: t(o.label) })),  // i18n-msgids: "rays" "the screen's scale" "the spectra" "the second bow"
    setOverlay(id, v) { on[id] = !!v; ctx.requestRender && ctx.requestRender(); },
    setAxis(a) { axis = a; ctx.requestRender && ctx.requestRender(); },
    reset() { H = null; shots = []; expo = null; spec = null; sky = null; fixwin = null; },
    onHeader(h, blobs) {
      H = h; shots = []; expo = null; fixwin = null;
      center.classList.toggle("s37-short", !!h && h.bench_kind === "rainbow");
      spec = blobs && blobs.spec ? blobs.spec : null;
      sky = blobs && blobs.sky ? blobs.sky : null;
    },
    onMessage(meta, blobs) {
      if (meta.type === "shot") {
        shots[meta.k] = { k: meta.k, u0: meta.u0, bin: meta.bin, n: meta.n, lams: meta.lams, inc: meta.inc,
          img: blobs.img, rays: blobs.rays, gp: blobs.gp, arr: blobs.arr, prisms: (H && H.bench && H.bench.prisms[meta.k]) || null };
        expo = null; fixwin = null;
      }
    },
    snapshot() { return { n: shots.length }; },
    restore(s) { shots.length = s.n; expo = null; fixwin = null; },
    render,
  };
}
