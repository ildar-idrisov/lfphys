// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// S34 view: the three mirror benches (design lfphys/sources/explore_AB4_2026-12-19_design.md §3.2). Drawing only:
// every number and every ray is the run's.
//  - the optical disc (header mode «disc», static; «flash», in time): the disc and its scale (1° ticks, 0° on the
//    normal, counted from the normal both ways), the mirror at the centre (a back-silvered or a glass plate in section),
//    the run's rays (the slit's middle and edges; each segment's brightness by its share of the light, on a logarithmic
//    scale so that a 0.1 % ghost is still seen, its colour the run's), where each reflected ray's middle meets the rim;
//    the flash draws each ray up to the light's front at c·t of group path (the run's group paths at the vertices);
//  - the mirror bench (mode «strip», an axis screen): the bench seen from the side in the plane of the tilt, at one
//    scale (a far picture drawn nearer, with a break mark and its distance written), the picture and its lightbox, the
//    mirror's section, the reflected axis and the screen at the position shown, the run's rays (overlay «rays») and the
//    near-axis rays' images (overlay «images»: a real image as a cross, a virtual one behind the mirror with the rays'
//    backward lines dashed); beside it the screen's image as seen from the mirror's side (mirrored left to right
//    against the engine's view from behind the screen), its pixel never smoothed; below, every position's image small,
//    the one shown framed, a tap choosing it. One exposure for every screen of the point (the 99.5th percentile of the
//    pixels is white), so the dimming along the strip is seen; sRGB's curve for display only;
//  - the glass plate and the second candle (mode «candle», an axis screen): the bench from above, the flame, the
//    second candle, the two eyes and the run's rays to each eye; dashed, the eyes' lines towards where each image and
//    the candle appear; beside it what each eye sees: the brighter and the fainter image of the flame and the second
//    candle at their angles (the run's), so that their parallax is seen as the difference between the two eyes.
import { fmt, t } from "/static/js/i18n.js";
import { css, el, fresh2d } from "/static/js/ui.js";

// what the view accepts quantised (registry.view_declarations reads this literal)
export const QUANT_SAFE = { "header.picture": "rgb6", "plane.img": "rgb6" };
// the overlays it can toggle (registry.view_declarations reads the ids)
export const OVERLAYS = [
  { id: "rays", label: "rays", default: true },
  { id: "images", label: "the images of near-axis rays", default: true },
];

const WATCH_BAND = 150;  // px under the view in Watch on a wide screen: the caption's place
const PHONE_H = 280;
let STYLE = false;
function addStyle() {
  if (STYLE) return;
  STYLE = true;
  document.head.append(el("style", {}, `
.s34-c { display: flex; flex-direction: column; flex: 1; min-height: 0; }
.s34-c .canvas-wrap { flex: 1; min-height: 0; }
@media (max-width: 999px) {
  .dm-stage:has(> .s34-c) { aspect-ratio: auto; max-height: none; }
  .dm-stage > div.s34-c { flex: none; min-height: 0; height: ${PHONE_H}px; }
  .dm-stage:has(> .s34-c) > .dm-readouts { position: static; border: 0; border-top: 1px solid var(--line); border-radius: 0;
    margin: 0; opacity: 1; font-size: 12.5px; line-height: 1.25; padding: 3px 10px; gap: 1px 8px; }
}`));
}

const srgb = (x) => (x <= 0.0031308 ? 12.92 * x : 1.055 * Math.pow(x, 1 / 2.4) - 0.055);
const SRGB_LUT = (() => { const o = new Uint8ClampedArray(4097); for (let i = 0; i <= 4096; i++) o[i] = Math.round(255 * srgb(i / 4096)); return o; })();
const rgbCss = (c, a = 1) => `rgba(${Math.round(255 * srgb(Math.max(0, Math.min(1, c[0]))))}, ${Math.round(255 * srgb(Math.max(0, Math.min(1, c[1]))))}, ${Math.round(255 * srgb(Math.max(0, Math.min(1, c[2]))))}, ${a})`;
// a ray's opacity by its share of the light (log scale: 1 → 1, 10⁻³ → 0.25)
const alphaOf = (w) => (w > 0 ? Math.max(0.12, Math.min(1, 1 + Math.log10(w) / 4)) : 0);

export function createView(ctx) {
  addStyle();
  const cv = el("canvas", { class: "s34-canvas" });
  const wrap = el("div", { class: "canvas-wrap" }, cv);
  const center = el("div", { class: "s34-c" }, wrap);
  new ResizeObserver(() => ctx.requestRender && ctx.requestRender()).observe(cv);
  const on = Object.fromEntries(OVERLAYS.map((o) => [o.id, o.default]));
  let H = null, blobs = {}, axis = null, planes = [], trees = [], expo = null, expoKey = "";
  const L = {};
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
    (L.labels = L.labels || []).push({ x, y: y - size, w, h: size + 3, text });
    return w;
  }
  // a label kept inside the box [x0, x1]
  function labelIn(g, text, x, y, x0, x1, size = 11, back = false) {
    g.font = `${size}px sans-serif`;
    const w = g.measureText(text).width;
    return label(g, text, Math.max(x0, Math.min(x1 - w, x)), y, size, back);
  }

  cv.addEventListener("click", (e) => {
    if (!axis || !L.thumbs) return;
    const r = cv.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
    const k = L.thumbs.findIndex(([a, b, w, h]) => x >= a && x <= a + w && y >= b && y <= b + h);
    if (k >= 0 && axis.pick) axis.pick(k);
  });

  // --- the disc ------------------------------------------------------------------------------------------------------
  // each segment's path group as the run names it (engine/disc.py segment_group, sent per segment: review AB4-S34 F-9)
  const GROUPS = ["in", "main", "front", "ghosts"];
  function drawDisc(g, box, front, kk) {
    const b = H.bench, [x0, y0, w, h] = box;
    const tr = trees[kk] || trees[0] || null;
    const groups = tr ? tr.groups : {};
    // the upper half of the disc (the light's side, z < 0) fills the box; the mirror and its holder below the centre
    const base = 26;
    const R = Math.max(40, Math.min(w / 2 - 26, h - base - 30)), cx = x0 + w / 2, cy = y0 + 24 + R;
    const k = R / b.rho;
    const X = (x) => cx + x * k, Y = (z) => cy + z * k;  // the light comes from z < 0: up on the screen
    const muted = css("--muted") || "#777";
    // the disc's face, dark as in a darkened room (the rays are seen on it), and its scale
    g.fillStyle = "#1d2129"; g.beginPath(); g.arc(cx, cy, R, Math.PI, 2 * Math.PI); g.closePath(); g.fill();
    g.strokeStyle = "#9aa3b2"; g.lineWidth = 1; g.beginPath(); g.arc(cx, cy, R, Math.PI, 2 * Math.PI); g.stroke();
    for (let d = -90; d <= 90; d++) {  // 0° up (the normal on the light's side), ± to the right and left
      const a = (d * Math.PI) / 180, len = d % 10 === 0 ? 10 : d % 5 === 0 ? 6 : 3;
      const ux = Math.sin(a), uz = -Math.cos(a);
      g.strokeStyle = "#9aa3b2";
      g.beginPath(); g.moveTo(cx + ux * R, cy + uz * R); g.lineTo(cx + ux * (R - len), cy + uz * (R - len)); g.stroke();
      if (d % 10 === 0) {
        g.fillStyle = muted; g.font = "10px sans-serif";
        const s = fmt(Math.abs(d), "d"), tw = g.measureText(s).width;
        label(g, s, cx + ux * (R + 11) - tw / 2, cy + uz * (R + 11) + 4, 10);
      }
    }
    // the normal
    g.setLineDash([4, 4]); g.strokeStyle = "#6c7586";
    g.beginPath(); g.moveTo(cx, cy); g.lineTo(cx, cy - R); g.stroke(); g.setLineDash([]);
    // the rays (drawn before the mirror: what passes into the glass is seen through it)
    const p0 = tr && tr.p0, p1 = tr && tr.p1, gp0 = tr && tr.gp0, ng = tr && tr.ng, w8 = tr && tr.w, gq = tr && tr.grp;
    const org = tr && tr.origin;
    if (on.rays && p0 && p1) {
      const n = p0.length / 2;
      g.lineCap = "round";
      for (let i = 0; i < n; i++) {
        const grp = GROUPS[gq[i]] || "ghosts";
        const col = grp === "in" ? [1, 1, 1] : (groups[grp] ? groups[grp].rgb : [1, 1, 1]);
        let ax = p0[2 * i], az = p0[2 * i + 1], bx = p1[2 * i], bz = p1[2 * i + 1];
        const len = Math.hypot(bx - ax, bz - az);
        let tip = false;
        if (front !== undefined) {  // the flash: the ray up to the light's front
          const run = (front - gp0[i]) / ng[i];
          if (run <= 0) continue;
          if (run < len) { bx = ax + ((bx - ax) * run) / len; bz = az + ((bz - az) * run) / len; tip = true; }
        }
        const middle = !org || org[i] === 1;  // the slit's middle ray: drawn as the beam, its width the slit's
        g.strokeStyle = rgbCss(col, middle ? 0.55 * alphaOf(w8[i]) : alphaOf(w8[i]));
        g.lineWidth = middle ? Math.max(2, b.slit * k) : 0.8;
        g.beginPath(); g.moveTo(X(ax), Y(az)); g.lineTo(X(bx), Y(bz)); g.stroke();
        if (tip) { g.fillStyle = rgbCss(col, Math.max(0.5, alphaOf(w8[i]))); g.beginPath(); g.arc(X(bx), Y(bz), 3, 0, 2 * Math.PI); g.fill(); }
      }
      g.lineCap = "butt";
    }
    g.lineWidth = 1;
    // the mirror (its section: a metal face, or the plate with its silver), on the disc's 90°–90° diameter
    const s = b.semi * k, tk = (b.plate ? b.t : 1.0) * k;
    if (b.plate) {
      g.fillStyle = "rgba(150, 200, 190, 0.30)"; g.fillRect(cx - s, cy, 2 * s, tk);
      g.strokeStyle = "#7aa"; g.strokeRect(cx - s, cy, 2 * s, tk);
      if (b.kind === "silvered") { g.fillStyle = "#c9ced6"; g.fillRect(cx - s, cy + tk, 2 * s, 2.5); }
    } else {
      g.fillStyle = b.kind === "gold" ? "#d4a017" : "#c9ced6"; g.fillRect(cx - s, cy, 2 * s, Math.max(2.5, tk));
    }
    g.fillStyle = "#555"; g.fillRect(cx - s, cy + Math.max(tk, 2.5) + 2.5, 2 * s, 4);  // the mirror's holder
    // where each reflected ray's middle meets the rim (static only)
    if (front === undefined) {
      for (const [grp, e] of Object.entries(groups || {})) {
        if (grp === "ghosts") continue;
        const a = (e.rim * Math.PI) / 180;
        g.fillStyle = grp === "main" ? "#ffd43b" : "#adb5bd";
        g.beginPath(); g.arc(cx + Math.sin(a) * R, cy - Math.cos(a) * R, 3.5, 0, 2 * Math.PI); g.fill();
      }
    }
    g.fillStyle = muted;
    labelIn(g, t("disc radius {r} mm, a ray {w} mm wide", { r: fmt(b.rho, "d"), w: fmt(b.slit, ".1f") }), x0 + 4, y0 + 13, x0, x0 + w, 10);
    L.disc = [cx - R, cy - R, 2 * R, R + base];
  }

  // --- the mirror bench ----------------------------------------------------------------------------------------------
  function images() { return planes.filter(Boolean); }
  function exposure(list) {
    const key = list.map((p) => `${p.z}:${p.n}`).join(",");
    if (key === expoKey && expo) return expo;
    const vals = [];
    for (const p of list) {
      if (!p.img) continue;
      const a = p.img, step = Math.max(1, Math.floor(a.length / 3 / 6000));
      for (let i = 0; i < a.length; i += 3 * step) vals.push(Math.max(a[i], a[i + 1], a[i + 2]));
    }
    vals.sort((x, y) => x - y);
    const top = vals.length ? vals[vals.length - 1] : 0;
    const lit = vals.filter((v) => v > 1e-3 * top);
    const q = lit.length ? lit[Math.min(lit.length - 1, Math.floor(0.995 * lit.length))] : 0;
    expo = q > 0 ? 1 / q : 1; expoKey = key;
    return expo;
  }
  function bytesOf(p, k) {  // the image mirrored left to right: as seen from the mirror's side
    const n = p.n, a = p.img;
    if (!a || a.length !== n * n * 3) return null;
    const out = new Uint8ClampedArray(n * n * 4);
    for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) {
      const i = r * n + (n - 1 - c), o = 4 * (r * n + c);
      for (let ch = 0; ch < 3; ch++) out[o + ch] = SRGB_LUT[Math.min(4096, Math.max(0, Math.round(4096 * a[3 * i + ch] * k)))];
      out[o + 3] = 255;
    }
    return out;
  }
  function drawImage(g, p, k, x, y, size) {
    g.fillStyle = "#000"; g.fillRect(x, y, size, size);
    const bts = p && bytesOf(p, k);
    if (!bts) return;
    off.width = p.n; off.height = p.n;
    off.getContext("2d").putImageData(new ImageData(bts, p.n, p.n), 0, 0);
    g.imageSmoothingEnabled = false;
    g.drawImage(off, x, y, size, size);
    g.imageSmoothingEnabled = true;
  }
  function drawBench(g, box, sShown) {
    const b = H.bench, [x0, y0, w, h] = box;
    const ink = css("--ink") || "#222", muted = css("--muted") || "#777";
    const rd = b.rd, sMax = b.positions[b.positions.length - 1] + 10;
    const far = b.d > 700;  // a far picture: drawn at 500 mm behind a break mark
    const zPic = far ? -500 : -b.d;
    // the box in (z, y): the picture, the mirror, the farthest screen
    const zs = [zPic - 20, 30, sMax * rd[2]], ys = [-b.lightbox, b.lightbox, sMax * rd[1] + 30, sMax * rd[1] - 30, -30, 30];
    if (on.images && b.near && b.near.X_t) { zs.push(b.near.X_t[2] + 10); ys.push(b.near.X_t[1] + 10, b.near.X_t[1] - 10); }
    const z0 = Math.min(...zs), z1 = Math.max(...zs), yLo = Math.min(...ys), yHi = Math.max(...ys);
    const k = Math.min((w - 16) / (z1 - z0), (h - 26) / (yHi - yLo));
    const X = (z) => x0 + 8 + (z - z0) * k, Y = (y) => y0 + 16 + (yHi - y) * k;
    g.save(); g.beginPath(); g.rect(x0, y0, w, h); g.clip();
    // the bench's axis
    g.strokeStyle = muted; g.setLineDash([2, 4]);
    g.beginPath(); g.moveTo(X(zPic), Y(0)); g.lineTo(X(20), Y(0)); g.stroke();
    // the reflected axis
    g.beginPath(); g.moveTo(X(0), Y(0)); g.lineTo(X(sMax * rd[2]), Y(sMax * rd[1])); g.stroke(); g.setLineDash([]);
    L.axisLine = [X(0), Y(0), X(sMax * rd[2]), Y(sMax * rd[1])];
    // the lightbox and the picture
    g.fillStyle = "#444"; g.fillRect(X(zPic) - 5, Y(b.lightbox), 5, 2 * b.lightbox * k);
    g.fillStyle = "#f4f1e8"; g.fillRect(X(zPic) - 1, Y(b.picture.size / 2), 3, b.picture.size * k);
    if (far) {  // the break mark and the true distance
      const xm = X(zPic + 60);
      g.strokeStyle = muted; g.beginPath(); g.moveTo(xm - 4, Y(0) + 6); g.lineTo(xm + 4, Y(0) - 6); g.moveTo(xm, Y(0) + 6); g.lineTo(xm + 8, Y(0) - 6); g.stroke();
      g.fillStyle = muted; labelIn(g, t("the picture {d} mm away", { d: fmt(b.d, ",d") }), X(zPic) + 6, Y(-b.lightbox) + 12, x0, x0 + w, 10, true);
    }
    // the rays (the run's, at 560 nm, in the plane of the tilt), each ended where the card at the position shown stops
    // it: its back in the light going to the mirror (its shadow), or its face where the reflected light lands (the
    // run's crossings, header blob «stop»)
    const pts = blobs.rays, stops = blobs.stop, nPos = b.positions.length;
    const kShown = sShown === null || sShown === undefined ? -1 : b.positions.indexOf(sShown);
    if (on.rays && pts) {
      const n = pts.length / 6;
      L.rays = [0, 0];  // drawn, stopped by the card's back (tests/s34_screens.mjs)
      for (let i = 0; i < n; i++) {
        const q = pts.subarray(6 * i, 6 * i + 6);
        if (!Number.isFinite(q[0]) || !Number.isFinite(q[2])) continue;
        L.rays[0] += 1;
        const ip = Math.floor(i / Math.max(1, n / 3));
        g.strokeStyle = ["rgba(224, 49, 49, 0.55)", "rgba(47, 158, 68, 0.55)", "rgba(47, 107, 255, 0.55)"][ip] || "rgba(0,0,0,0.4)";
        const fIn = stops && kShown >= 0 ? stops[2 * (i * nPos + kShown)] : NaN, fOut = stops && kShown >= 0 ? stops[2 * (i * nPos + kShown) + 1] : NaN;
        const zA = far ? Math.max(q[0], zPic) : q[0];
        const yA = far ? q[1] + ((q[3] - q[1]) * (zA - q[0])) / (q[2] - q[0]) : q[1];
        g.beginPath(); g.moveTo(X(zA), Y(yA));
        if (Number.isFinite(fIn)) {  // the card's back stops it on its way to the mirror
          L.rays[1] += 1;
          g.lineTo(X(q[0] + fIn * (q[2] - q[0])), Y(q[1] + fIn * (q[3] - q[1]))); g.stroke();
          continue;
        }
        g.lineTo(X(q[2]), Y(q[3]));
        const f2 = Number.isFinite(fOut) ? fOut : 1;  // the light lands on the card's face
        g.lineTo(X(q[2] + f2 * (q[4] - q[2])), Y(q[3] + f2 * (q[5] - q[3]))); g.stroke();
        if (on.images && !b.dark && b.near && b.near.s_t !== null && b.near.s_t < 0) {  // a virtual image: the backward lines
          g.setLineDash([3, 3]);
          const dz = q[4] - q[2], dy = q[5] - q[3], L0 = Math.hypot(dz, dy) || 1;
          const back = Math.abs(b.near.s_t) * 1.2;
          g.beginPath(); g.moveTo(X(q[2]), Y(q[3])); g.lineTo(X(q[2] - (dz / L0) * back), Y(q[3] - (dy / L0) * back)); g.stroke();
          g.setLineDash([]);
        }
      }
    }
    // the mirror's section
    const ol = b.outline || [];
    if (ol.length) {
      g.strokeStyle = b.kind === "gold" ? "#d4a017" : "#8a8f99"; g.lineWidth = 3;
      const nf = b.kind === "silvered" ? ol.length / 2 : ol.length;
      g.beginPath(); ol.slice(0, nf).forEach(([z, y], i) => (i ? g.lineTo(X(z), Y(y)) : g.moveTo(X(z), Y(y)))); g.stroke();
      if (b.kind === "silvered") {
        g.lineWidth = 1; g.fillStyle = "rgba(150, 200, 190, 0.35)";
        g.beginPath(); ol.forEach(([z, y], i) => (i ? g.lineTo(X(z), Y(y)) : g.moveTo(X(z), Y(y)))); g.closePath(); g.fill();
      }
      g.lineWidth = 1;
    }
    // the near-axis images
    if (on.images && b.near && b.near.X_t) {
      const [, yy, zz] = b.near.X_t;
      g.strokeStyle = ink; g.lineWidth = 1.5;
      g.beginPath(); g.moveTo(X(zz) - 5, Y(yy) - 5); g.lineTo(X(zz) + 5, Y(yy) + 5); g.moveTo(X(zz) - 5, Y(yy) + 5); g.lineTo(X(zz) + 5, Y(yy) - 5); g.stroke();
      g.lineWidth = 1; g.fillStyle = ink;
      labelIn(g, b.near.s_t < 0 ? t("image (behind the mirror)") : t("image of near-axis rays"), X(zz) + 7, Y(yy) + 16, x0, x0 + w, 10, true);
    }
    // the screen at the position shown: the card across the reflected axis (z, y) = s·(rd_z, rd_y), its section in
    // the plane of the tilt along the normal (−rd_y, rd_z) (W34 drew it along the axis: review AB4-S34's processing)
    if (sShown !== null && sShown !== undefined) {
      const c = [sShown * rd[2], sShown * rd[1]], half = b.window / 2;
      const n = [-rd[1], rd[2]];  // (z, y): normal to the reflected axis in the plane of the tilt
      const A = [X(c[0] - n[0] * half), Y(c[1] - n[1] * half)], B = [X(c[0] + n[0] * half), Y(c[1] + n[1] * half)];
      g.strokeStyle = "#e8590c"; g.lineWidth = 3;
      g.beginPath(); g.moveTo(A[0], A[1]); g.lineTo(B[0], B[1]); g.stroke();
      L.card = [A[0], A[1], B[0], B[1]];
      g.lineWidth = 1; g.fillStyle = "#e8590c";
      const top = Math.min(A[1], B[1]), bottom = Math.max(A[1], B[1]);
      const ly = top - 6 >= y0 + 26 ? top - 6 : bottom + 14;  // above the card, or below it near the box's title
      labelIn(g, t("screen {s} mm", { s: fmt(sShown, ".1f") }), X(c[0]) - 40, ly, x0, x0 + w, 10, true);
    }
    g.restore();
    g.fillStyle = muted;
    labelIn(g, b.tilt ? t("seen from the side; the mirror turned by {a}°", { a: fmt(b.tilt, ".0f") }) : t("seen from the side"), x0 + 4, y0 + 11, x0, x0 + w, 10);
  }
  function drawStrip(g, box, list, k, shown) {
    const [x0, y0, w, h] = box;
    L.thumbs = [];
    if (!list.length) return;
    const n = list.length;
    let cell = Math.floor(Math.min(h - 14, Math.max(18, w / n - 3)));
    let rows = 1;
    while (cell * Math.ceil(n / rows) + 3 * Math.ceil(n / rows) > w && rows < 4) { rows += 1; cell = Math.floor(Math.min((h - 14) / rows - 3, w / Math.ceil(n / rows) - 3)); }
    const per = Math.ceil(n / rows);
    list.forEach((p, i) => {
      const r = Math.floor(i / per), c = i % per;
      const x = x0 + c * (cell + 3), y = y0 + r * (cell + 3);
      drawImage(g, p, k, x, y, cell);
      if (i === shown) { g.strokeStyle = "#e8590c"; g.lineWidth = 2; g.strokeRect(x - 1, y - 1, cell + 2, cell + 2); g.lineWidth = 1; }
      L.thumbs.push([x, y, cell, cell]);
    });
  }
  function renderStrip(g, W, Hc, frame) {
    const list = images(), ex = exposure(list);
    let shown = -1;
    if (axis) shown = axis.i; else if (frame && Number.isInteger(frame.k)) shown = frame.k;
    const cur = list[shown] || null;
    const pad = 8, phone = W < 700;
    const stripH = Math.max(46, Math.min(phone ? 90 : 120, Hc * 0.24));
    const top = Hc - stripH - 3 * pad;
    const size = Math.max(80, Math.min(top - 18, W * (phone ? 0.42 : 0.36)));
    const bench = [pad, pad, W - size - 3 * pad, top], image = [W - size - pad, pad, size, size];
    L.bench = bench; L.image = image;
    drawBench(g, bench, cur ? cur.z : null);
    drawImage(g, cur, ex, image[0], image[1], size);
    if (cur) {
      const px = (H.bench.window / cur.n) * 1000;
      g.fillStyle = "#ddd";
      label(g, t("pixel {size} µm", { size: fmt(px, px < 100 ? ".0f" : ",d") }), image[0] + 4, image[1] + size - 6, 10);
      const bar = (H.bench.window >= 30 ? 10 : 2), bl = (bar / H.bench.window) * size;
      g.strokeStyle = "#ddd"; g.lineWidth = 2;
      g.beginPath(); g.moveTo(image[0] + size - 6 - bl, image[1] + size - 9); g.lineTo(image[0] + size - 6, image[1] + size - 9); g.stroke(); g.lineWidth = 1;
      const lab = t("{n} mm", { n: bar }), w = g.measureText(lab).width;
      label(g, lab, image[0] + size - 6 - bl / 2 - w / 2, image[1] + size - 13, 10);
    }
    if (!phone) {
      g.fillStyle = css("--muted") || "#777";
      label(g, t("the screen, {w} × {w} mm, seen from the mirror", { w: fmt(H.bench.window, "d") }), image[0], image[1] + size + 14, 10);
    }
    drawStrip(g, [pad, Hc - stripH - pad, W - 2 * pad, stripH], list, ex, shown);
  }

  // --- the glass plate and the second candle -------------------------------------------------------------------------
  function flame(g, x, y, s, a = 1) {
    g.fillStyle = `rgba(255, 170, 40, ${a})`;
    g.beginPath(); g.moveTo(x, y - 2.2 * s); g.quadraticCurveTo(x + s, y - 0.4 * s, x, y + 0.6 * s); g.quadraticCurveTo(x - s, y - 0.4 * s, x, y - 2.2 * s); g.fill();
  }
  function renderCandle(g, W, Hc, frame) {
    const b = H.bench, pad = 8, phone = W < 700;
    const ink = css("--ink") || "#222", muted = css("--muted") || "#777";
    const sideW = phone ? W - 2 * pad : Math.min(W * 0.42, 420);
    const box = phone ? [pad, pad, W - 2 * pad, Hc * 0.58] : [pad, pad, W - sideW - 3 * pad, Hc - 2 * pad];
    const side = phone ? [pad, box[1] + box[3] + pad, W - 2 * pad, Hc - box[3] - 3 * pad] : [W - sideW - pad, pad, sideW, Hc - 2 * pad];
    const wick = frame && frame.wick;
    const bPos = frame && frame.meas ? frame.meas.b : b.positions[0];
    // the top view: z up (the eyes below, the second candle above the plate), x to the right
    const eyes = b.eyes;
    const zs = [eyes[0][1], eyes[1][1], -b.a - 10, bPos + 20, b.positions[b.positions.length - 1] + 10];
    const xs = [eyes[0][0], eyes[1][0], -40, 40];
    const z0 = Math.min(...zs) - 10, z1 = Math.max(...zs) + 10, xa = Math.min(...xs) - 10, xb = Math.max(...xs) + 10;
    const k = Math.min((box[2] - 10) / (xb - xa), (box[3] - 20) / (z1 - z0));
    const xoff = Math.max(0, (box[2] - 10 - (xb - xa) * k) / 2);  // centred across the box
    const X = (x) => box[0] + 5 + xoff + (x - xa) * k, Y = (z) => box[1] + 14 + (z1 - z) * k;
    g.save(); g.beginPath(); g.rect(box[0], box[1], box[2], box[3]); g.clip();
    // the plate
    g.fillStyle = "rgba(150, 200, 190, 0.35)"; g.fillRect(X(-b.semi), Y(b.t), 2 * b.semi * k, Math.max(2, b.t * k));
    g.strokeStyle = "#7aa"; g.strokeRect(X(-b.semi), Y(b.t), 2 * b.semi * k, Math.max(2, b.t * k));
    // the rays to each eye
    const drawRays = (rays, col) => {
      for (const r of rays || []) { g.strokeStyle = col; g.beginPath(); r.forEach(([x, z], i) => (i ? g.lineTo(X(x), Y(z)) : g.moveTo(X(x), Y(z)))); g.stroke(); }
    };
    if (on.rays) {
      drawRays(b.images.front.rays, "rgba(240, 140, 0, 0.8)");
      drawRays(b.images.back.rays, "rgba(240, 140, 0, 0.35)");
      if (wick) drawRays(wick.rays, "rgba(90, 90, 90, 0.7)");
    }
    // where they appear: the eyes' lines, dashed
    if (on.images) {
      g.setLineDash([3, 4]);
      const pts = [[b.images.front.x, b.images.front.z, "rgba(240, 140, 0, 0.8)"], [b.images.back.x, b.images.back.z, "rgba(240, 140, 0, 0.4)"]];
      if (wick) pts.push([wick.x, wick.z, "rgba(90, 90, 90, 0.8)"]);
      for (const [x, z, col] of pts) {
        g.strokeStyle = col;
        for (const e of eyes) { g.beginPath(); g.moveTo(X(e[0]), Y(e[1])); g.lineTo(X(x), Y(z)); g.stroke(); }
      }
      g.setLineDash([]);
      flame(g, X(b.images.front.x), Y(b.images.front.z), 4, 0.8);
      flame(g, X(b.images.back.x), Y(b.images.back.z), 3, 0.4);
    }
    // the candle, the second candle, the eyes
    g.fillStyle = "#ddd"; g.fillRect(X(0) - 3, Y(-b.a) - 2, 6, 10); flame(g, X(0), Y(-b.a) - 2, 4);
    g.fillStyle = "#bbb"; g.fillRect(X(0) - 3, Y(bPos) - 2, 6, 10); g.fillStyle = "#333"; g.fillRect(X(0) - 0.5, Y(bPos) - 6, 1, 4);
    for (const e of eyes) { g.fillStyle = ink; g.beginPath(); g.ellipse(X(e[0]), Y(e[1]), 6, 3.5, 0, 0, 2 * Math.PI); g.fill(); }
    g.restore();
    g.fillStyle = muted;
    labelIn(g, t("seen from above; the plate {t} mm", { t: fmt(b.t, ".0f") }), box[0] + 4, box[1] + 11, box[0], box[0] + box[2], 10);
    labelIn(g, t("second candle {b} mm", { b: fmt(bPos, ".1f") }), X(0) + 8, Y(bPos) + 4, box[0], box[0] + box[2], 10, true);
    L.candle = box; L.side = side;
    // what each eye sees: the angles of the images and of the second candle, from the second candle
    if (wick) {
      const [sx, sy, sw, sh] = side;
      const arcOf = (v, i) => ((v - wick.az[i]) * 180 * 60) / Math.PI;
      const far = Math.max(...[0, 1].flatMap((i) => [Math.abs(arcOf(wick.az_front[i], i)), Math.abs(arcOf(wick.az_back[i], i))]));
      const span = [10, 20, 30, 60, 90, 180].find((v) => v >= 1.15 * far) || 180;  // ± arcmin shown: the images in view
      const rowH = Math.min(70, (sh - 30) / 2);
      const toX = (arcmin) => sx + sw / 2 + (arcmin / span) * (sw / 2 - 16);
      g.fillStyle = muted;
      labelIn(g, t("what each eye sees, ±{s}′ about the second candle", { s: span }), sx, sy + 11, sx, sx + sw, 10);
      [0, 1].forEach((i) => {
        const y = sy + 24 + i * (rowH + 8);
        g.fillStyle = css("--panel") || "#f3f3ef"; g.fillRect(sx, y, sw, rowH);
        g.fillStyle = muted; label(g, t(i ? "right eye" : "left eye"), sx + 4, y + 12, 10);
        const base = wick.az[i];
        const arc = (v) => ((v - base) * 180 * 60) / Math.PI;
        // the second candle (the reference, at 0)
        g.fillStyle = "#bbb"; g.fillRect(toX(0) - 3, y + rowH * 0.45, 6, rowH * 0.5);
        g.fillStyle = "#333"; g.fillRect(toX(0) - 0.5, y + rowH * 0.37, 1, rowH * 0.08);
        const fb = arc(wick.az_back[i]), ff = arc(wick.az_front[i]);
        if (Math.abs(fb) <= span) flame(g, toX(fb), y + rowH * 0.42, 5, 0.45);
        if (Math.abs(ff) <= span) flame(g, toX(ff), y + rowH * 0.42, 6, 0.95);
        g.fillStyle = ink;
        labelIn(g, t("bright {a}′ · faint {b}′", { a: fmt(ff, ".1f"), b: fmt(fb, ".1f") }), sx + 4, y + rowH - 4, sx, sx + sw, 10);
      });
    }
  }

  function render(frame) {
    const dpr = Math.min(window.devicePixelRatio || 1, 2), W = cv.clientWidth, Hc0 = cv.clientHeight;
    if (!W || !Hc0) return;
    if (cv.width !== Math.round(W * dpr) || cv.height !== Math.round(Hc0 * dpr)) { cv.width = Math.round(W * dpr); cv.height = Math.round(Hc0 * dpr); }
    const g = fresh2d(cv.getContext("2d"), dpr);
    g.fillStyle = css("--canvas") || "#fff"; g.fillRect(0, 0, W, Hc0);
    for (const k of Object.keys(L)) delete L[k];
    if (!H) { cv.__layout = {}; return; }
    const band = ctx.screen === "watch" && !matchMedia("(max-width: 999px)").matches ? WATCH_BAND : 0;
    const Hc = Hc0 - band;
    if (H.mode === "disc" || H.mode === "flash") {
      const front = H.mode === "flash" && frame ? frame.front : undefined;
      const kk = axis ? axis.i : (frame && Number.isInteger(frame.k) ? frame.k : 0);
      drawDisc(g, [6, 6, W - 12, Hc - 12], H.mode === "flash" ? (front ?? 0) : undefined, kk);
    } else if (H.mode === "strip") renderStrip(g, W, Hc, frame);
    else if (H.mode === "candle") renderCandle(g, W, Hc, frame);
    cv.__layout = { ...L, labels: L.labels || [], phone: W < 700, n: planes.length, band, w: W, h: Hc0 };
  }

  let last = null;
  return {
    center,
    quantSafe: QUANT_SAFE,
    overlays: OVERLAYS.map((o) => ({ ...o, label: t(o.label) })),  // i18n-msgids: "rays" "the images of near-axis rays"
    setOverlay(id, v) { on[id] = !!v; ctx.requestRender && ctx.requestRender(); },
    setAxis(a) { axis = a; ctx.requestRender && ctx.requestRender(); },
    reset() { H = null; blobs = {}; planes = []; trees = []; expo = null; expoKey = ""; last = null; },
    onHeader(h, b) { H = h; blobs = b || {}; planes = []; trees = []; expo = null; expoKey = ""; },
    onMessage(meta, b) {
      if (meta.type === "plane") { planes[meta.k] = { z: meta.z, n: meta.n, img: b.img }; expo = null; expoKey = ""; }
      else if (meta.type === "tree") trees[meta.k] = { groups: meta.groups || {}, alpha: meta.alpha, ...b };
    },
    snapshot() { return { n: planes.length, m: trees.length }; },
    restore(s) { planes.length = s.n; trees.length = s.m || 0; expo = null; expoKey = ""; },
    render(frame) { last = frame || last; render(last); },
  };
}
