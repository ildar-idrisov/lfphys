// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// S36 view: the lens bench (design lfphys/sources/explore_EX3_lenses_2026-11-29_design.md §5.1, the 2-D view). Left to
// right at the bench's scale: the picture (its middle column, as the rays see it, and the picture itself above it), the
// computed meridional rays (from the F's top bar and from the centre, at 470, 560 and 650 nm), the iris, the lenses in
// section (their true shapes from the header's outlines), the focal points and principal planes and the school's images
// (the paraxial and the thin-lens image: ghost marks), and the screen at the position shown; to the right the screen's
// image at that position, large, in its fixed 60 × 60 mm window (a coarser image drawn with larger pixels, never
// smoothed; its pixel's size in the corner); below, the strip: every position's image small, the one shown framed, a
// tap choosing it. The heights are drawn on a larger scale than the lengths when the bench is long (said on the bench),
// and a far picture's distance is drawn shortened with a break mark (labelled).
// Brightness: one exposure for every screen behind the lenses and one for the screens before them (the light there is
// hundreds of times stronger: the factor is written on the images), each scaled so that the 99.5th percentile of its
// pixels is white, so that the dimming along the strip is seen. sRGB's curve is applied for display only.
// Watch («flash»): the light's front on every drawn ray at the group path c·t (the run's group paths at the vertices,
// interpolated along the computed polylines), and every screen's pixels lit from the moment the run says their light
// arrives (the planes' arrival maps). Drawing only: every number is the run's.
import { fmt, t } from "/static/js/i18n.js";
import { css, el, fresh2d } from "/static/js/ui.js";
import { createEnv3D } from "/static/js/env3d.js";

// what the view accepts quantised (registry.view_declarations reads this literal)
export const QUANT_SAFE = { "header.picture": "rgb6", "plane.img": "rgb6", "plane.arr": "u16", "retina.img": "rgb6",
  "retina.field": "rgb6" };
// the overlays it can toggle (registry.view_declarations reads the ids)
export const OVERLAYS = [
  { id: "rays", label: "rays", default: true },
  { id: "school", label: "the school's images", default: true },
  { id: "cardinal", label: "focal points and principal planes", default: false },
];

// the views it offers (EX3 F-L2: the page's switch «2D | 3D»; registry.view_declarations reads this literal)
export const MODES = ["2d", "3d"];
// a ray's colour by its wavelength (a display choice: blue, green, red and the green filter's band between)
const lamColor = (l) => (l < 490 ? "#2f6bff" : l < 520 ? "#1aa179" : l < 550 ? "#2f9e44" : l < 600 ? "#94a800" : "#e03131");
const rayRank = (l) => (Math.abs(l - 560) < 30 ? 2 : l < 560 ? 1 : 0);  // the green rays drawn last
const PHONE_H = 330;  // px below 1000 px: the bench and the image side by side, the strip under them
const WATCH_BAND = 150;  // px under the view in Watch on a wide screen: the caption's place (it covers nothing drawn)
let STYLE = false;
function addStyle() {
  if (STYLE) return;
  STYLE = true;
  document.head.append(el("style", {}, `
.s36-c { display: flex; flex-direction: column; flex: 1; min-height: 0; }
.s36-c .canvas-wrap { flex: 1; min-height: 0; }
@media (max-width: 999px) {
  .dm-stage:has(> .s36-c) { aspect-ratio: auto; max-height: none; }
  .dm-stage > div.s36-c { flex: none; min-height: 0; height: ${PHONE_H}px; }
  .dm-stage:has(> .s36-c) > .dm-readouts { position: static; border: 0; border-top: 1px solid var(--line); border-radius: 0;
    margin: 0; opacity: 1; font-size: 12.5px; line-height: 1.25; padding: 3px 10px; gap: 1px 8px; }
}`));
}

const srgb = (x) => (x <= 0.0031308 ? 12.92 * x : 1.055 * Math.pow(x, 1 / 2.4) - 0.055);
const SRGB_LUT = (() => { const o = new Uint8ClampedArray(4097); for (let i = 0; i <= 4096; i++) o[i] = Math.round(255 * srgb(i / 4096)); return o; })();

export function createView(ctx) {
  addStyle();
  const cv = el("canvas", { class: "s36-canvas" });
  const wrap = el("div", { class: "canvas-wrap" }, cv);
  const center = el("div", { class: "s36-c" }, wrap);
  new ResizeObserver(() => ctx.requestRender && ctx.requestRender()).observe(cv);
  const on = Object.fromEntries(OVERLAYS.map((o) => [o.id, o.default]));
  let H = null, rays = null, gp = null, pic = null, axis = null, planes = [], expo = null, expoKey = "";
  const L = {};
  const off = document.createElement("canvas");
  // a text drawn and its box recorded (canvas.__layout.labels: the browser checks keep labels inside the canvas and
  // the Watch's caption off them)
  function label(g, text, x, y, size = 11, back = false) {
    g.font = `${size}px sans-serif`;
    const w = g.measureText(text).width;
    if (back) {  // a label over the rays: on the canvas's colour, a little transparent
      const fill = g.fillStyle;
      g.globalAlpha = 0.8; g.fillStyle = css("--canvas") || "#fff"; g.fillRect(x - 2, y - size, w + 4, size + 4); g.globalAlpha = 1;
      g.fillStyle = fill;
    }
    g.fillText(text, x, y);
    (L.labels = L.labels || []).push({ x, y: y - size, w, h: size + 3, text });
  }

  cv.addEventListener("click", (e) => {  // a tap on a thumbnail of the strip shows that position
    if (!axis || !L.thumbs) return;
    const r = cv.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
    const k = L.thumbs.findIndex(([a, b, w, h]) => x >= a && x <= a + w && y >= b && y <= b + h);
    if (k >= 0 && axis.pick) axis.pick(k);
  });

  // --- the images ----------------------------------------------------------------------------------------------------
  // every screen's image as {z, kind, n, img (n·n·3, lux), arr?}: the world's ``plane`` messages (a frame names its ``k``)
  function images() { return planes.filter(Boolean); }
  // one exposure per kind (before / behind the lenses): the 99.5th percentile of the pixels' largest channel is white
  function exposures(list) {
    const key = list.map((p) => `${p.z}:${p.n}:${p.img ? p.img.length : 0}`).join(",");
    if (key === expoKey && expo) return expo;
    const out = {};
    for (const kind of ["free", "lens"]) {
      const vals = [];
      for (const p of list) {
        if (p.kind !== kind || !p.img) continue;
        const a = p.img, step = Math.max(1, Math.floor(a.length / 3 / 6000));
        for (let i = 0; i < a.length; i += 3 * step) vals.push(Math.max(a[i], a[i + 1], a[i + 2]));
      }
      vals.sort((x, y) => x - y);
      const top = vals.length ? vals[vals.length - 1] : 0;
      const lit = vals.filter((v) => v > 1e-3 * top);
      const q = lit.length ? lit[Math.min(lit.length - 1, Math.floor(0.995 * lit.length))] : 0;
      out[kind] = q > 0 ? 1 / q : 1;
    }
    expo = out; expoKey = key;
    return out;
  }
  // an image as RGB bytes (rows from the top: row 0 is +y), its light scaled by the exposure; with ``front`` only the
  // pixels whose light has arrived (the flash)
  function bytesOf(p, k, front) {
    const n = p.n, a = p.img;
    if (!a || a.length !== n * n * 3) return null;
    const out = new Uint8ClampedArray(n * n * 4);
    for (let i = 0; i < n * n; i++) {
      const lit = front === undefined || (p.arr && p.arr[i] <= front);
      for (let c = 0; c < 3; c++) out[4 * i + c] = lit ? SRGB_LUT[Math.min(4096, Math.max(0, Math.round(4096 * a[3 * i + c] * k)))] : 0;
      out[4 * i + 3] = 255;
    }
    return out;
  }
  function drawImage(g, p, k, x, y, size, front) {
    g.fillStyle = "#000"; g.fillRect(x, y, size, size);
    const b = p && bytesOf(p, k, front);
    if (!b) return;
    off.width = p.n; off.height = p.n;
    off.getContext("2d").putImageData(new ImageData(b, p.n, p.n), 0, 0);
    g.imageSmoothingEnabled = false;  // a coarse image's pixels drawn as they are, never smoothed
    g.drawImage(off, x, y, size, size);
  }

  // --- the bench's scale: z to x (the picture's stretch shortened when far), y to pixels ------------------------------
  function benchScale(box, padL = 26) {
    const B = H.bench, [bx, by, bw, bh] = box;
    const zPic = B.picture.z, zIris = B.iris.z, zEnd = B.z_end;
    const right = zEnd - zIris, left = zIris - zPic;
    // the picture's stretch takes at most 40 % of the width; beyond that it is drawn shortened (a break mark)
    const total = left + right, fl = Math.min(0.4, left / total), broken = left / total > 0.4 + 1e-9;
    const pad = 26, w = bw - pad - padL;
    const xL = (z) => bx + padL + ((z - zPic) / left) * fl * w;
    const xR = (z) => bx + padL + fl * w + ((z - zIris) / right) * (1 - fl) * w;
    const zx = (z) => (z <= zIris ? xL(z) : xR(z));
    const kz = ((1 - fl) * w) / right;  // px per mm behind the iris
    let ymax = Math.max(B.picture.size / 2, B.iris.a, ...B.lenses.map((l) => l.semi)) * 1.12;
    const ky = (bh / 2 - 16) / ymax;  // px per mm across
    const yy = (y) => by + bh / 2 - y * ky;
    return { zx, yy, kz, ky, broken, xBreak: xL(zPic + 0.5 * left), cy: by + bh / 2 };
  }
  // a ray's polyline (z, y) up to the group path ``front`` (all of it without one): [[x, y], …] and the front's point
  function rayPath(S, r, V, front) {
    const pts = [];
    let head = null;
    for (let v = 0; v < V; v++) {
      const z = rays[(r * V + v) * 2], y = rays[(r * V + v) * 2 + 1];
      if (!Number.isFinite(z) || !Number.isFinite(y)) break;
      if (front !== undefined) {
        const g = gp[r * V + v];
        if (g > front) {
          if (v > 0) {
            const z0 = rays[(r * V + v - 1) * 2], y0 = rays[(r * V + v - 1) * 2 + 1], g0 = gp[r * V + v - 1];
            const f = (front - g0) / (g - g0);
            head = [S.zx(z0 + f * (z - z0)), S.yy(y0 + f * (y - y0))];
            pts.push(head);
          }
          return { pts, head };
        }
      }
      pts.push([S.zx(z), S.yy(y)]);
    }
    return { pts, head: null };
  }

  function drawBench(g, box, zShown, front) {
    const [bx, by, bw, bh] = box;
    // the picture itself in the bench's left margin (as the screens see it: the exposure before the lenses), where no
    // ray goes; on a narrow bench only its middle column
    const inset = pic && bw > 420 ? Math.min(72, bh * 0.3, bw * 0.12) : 0;
    const B = H.bench, S = benchScale(box, inset ? inset + 16 : 26), ink = css("--ink") || "#222", muted = css("--muted") || "#777";
    g.save(); g.beginPath(); g.rect(bx, by, bw, bh); g.clip();
    g.strokeStyle = muted; g.lineWidth = 1; g.setLineDash([6, 4]);
    g.beginPath(); g.moveTo(bx + 4, S.cy); g.lineTo(bx + bw - 4, S.cy); g.stroke(); g.setLineDash([]);
    // the picture: its middle column in its colours (the rays' points lie on it), the picture itself above
    const pz = S.zx(B.picture.z), half = B.picture.size / 2;
    if (pic) {
      const n = Math.round(Math.sqrt(pic.length / 3)), col = Math.floor(n / 2), k = expo ? expo.free * 0.9 : 1;
      const h = (S.yy(-half) - S.yy(half)) / n;
      for (let r = 0; r < n; r++) {
        const i = (r * n + col) * 3, c = [0, 1, 2].map((j) => SRGB_LUT[Math.min(4096, Math.round(4096 * pic[i + j] * k))]);
        g.fillStyle = `rgb(${c.join(",")})`; g.fillRect(pz - 3, S.yy(half) + r * h, 6, h + 0.5);
      }
      g.strokeStyle = muted; g.strokeRect(pz - 3, S.yy(half), 6, S.yy(-half) - S.yy(half));
    }
    L.picture = [pz - 3, S.yy(half), 6, S.yy(-half) - S.yy(half)];
    if (S.broken) {  // the shortened stretch: a break mark on the axis, labelled with the picture's distance
      g.strokeStyle = ink; g.lineWidth = 1.5;
      for (const dx of [-3, 3]) { g.beginPath(); g.moveTo(S.xBreak + dx - 4, S.cy + 7); g.lineTo(S.xBreak + dx + 4, S.cy - 7); g.stroke(); }
      g.lineWidth = 1;
    }
    // the iris
    const iz = S.zx(B.iris.z), ia = B.iris.a, top = Math.max(ia + 6, ...B.lenses.map((l) => l.semi + 4));
    g.strokeStyle = ink; g.lineWidth = 3;
    g.beginPath(); g.moveTo(iz, S.yy(ia)); g.lineTo(iz, S.yy(top)); g.moveTo(iz, S.yy(-ia)); g.lineTo(iz, S.yy(-top)); g.stroke();
    g.lineWidth = 1;
    // the lenses in section
    for (const ln of B.lenses) {
      g.beginPath();
      ln.outline.forEach(([z, y], i) => (i ? g.lineTo(S.zx(z), S.yy(y)) : g.moveTo(S.zx(z), S.yy(y))));
      g.closePath(); g.fillStyle = "rgba(116,192,252,0.35)"; g.fill(); g.strokeStyle = "#1971c2"; g.stroke();
    }
    // the rays (the run's meridional rays; in the flash up to the light's front)
    if (rays && on.rays) {
      const N = B.ray_lam.length, V = Math.round(rays.length / 2 / N);
      g.lineWidth = 1;
      const order = [...Array(N).keys()].sort((a, b) => rayRank(B.ray_lam[a]) - rayRank(B.ray_lam[b]));
      for (const r of order) {
        const col = lamColor(B.ray_lam[r]);
        const { pts, head } = rayPath(S, r, V, front);
        if (pts.length < 2) continue;
        g.strokeStyle = col; g.globalAlpha = 0.45; g.beginPath();
        pts.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.stroke(); g.globalAlpha = 1;
        if (head) { g.fillStyle = col; g.beginPath(); g.arc(head[0], head[1], 2.6, 0, 2 * Math.PI); g.fill(); }
      }
    }
    // the school's images: the paraxial image and the thin-lens image of the F's top bar (ghost arrows)
    const Lw = B.laws, yTop = B.fan_points[0];
    if (on.school) {
      const mark = (z, m, colr, dash) => {
        if (!Number.isFinite(z) || !Number.isFinite(m)) return null;
        const x = S.zx(z);
        if (x < bx || x > bx + bw) return null;
        g.strokeStyle = colr; g.setLineDash(dash); g.lineWidth = 1.5;
        g.beginPath(); g.moveTo(x, S.cy); g.lineTo(x, S.yy(m * yTop)); g.stroke(); g.setLineDash([]);
        g.fillStyle = colr; g.beginPath(); g.arc(x, S.yy(m * yTop), 3, 0, 2 * Math.PI); g.fill(); g.lineWidth = 1;
        return x;
      };
      L.paraxial = mark(Lw.z_par, Lw.m_par, "#ae3ec9", [4, 3]);
      L.thin = mark(Lw.z_thin, Lw.m_thin, "#f08c00", [2, 3]);
    }
    if (on.cardinal) {
      g.fillStyle = ink; g.font = "11px sans-serif";
      for (const [z, lab] of [[Lw.z_F, "F"], [Lw.z_Fp, "F′"]]) {
        if (!Number.isFinite(z)) continue;
        const x = S.zx(z); if (x < bx || x > bx + bw) continue;
        g.beginPath(); g.arc(x, S.cy, 3, 0, 2 * Math.PI); g.fill(); label(g, lab, x - 4, S.cy + 15);
      }
      g.strokeStyle = muted; g.setLineDash([2, 2]);
      for (const z of [Lw.z_H, Lw.z_Hp]) {
        if (!Number.isFinite(z)) continue;
        const x = S.zx(z); g.beginPath(); g.moveTo(x, S.yy(top * 0.9)); g.lineTo(x, S.yy(-top * 0.9)); g.stroke();
      }
      g.setLineDash([]);
    }
    // the screen at the position shown
    if (zShown !== undefined && zShown !== null) {
      const x = S.zx(zShown), w = B.window / 2;
      g.strokeStyle = "#e8590c"; g.lineWidth = 3;
      g.beginPath(); g.moveTo(x, S.yy(Math.min(w, top))); g.lineTo(x, S.yy(-Math.min(w, top))); g.stroke(); g.lineWidth = 1;
      L.screen = x;
    }
    g.restore();
    // the parts' names, and the picture itself in the bench's corner (as the screens see it: the exposure before the lenses)
    g.fillStyle = ink;
    if (inset) {
      const x0 = bx + 4, y0 = Math.max(by + 4, S.cy - inset / 2);
      drawImage(g, { n: Math.round(Math.sqrt(pic.length / 3)), img: pic, kind: "free" }, expo ? expo.free * 0.9 : 1, x0, y0, inset);
      L.inset = [x0, y0, inset, inset];
      g.fillStyle = ink;
      label(g, t("picture"), x0, y0 + inset + 13);
    }
    const l0 = B.lenses[0];
    label(g, t("lens"), S.zx(l0.z_mid) + 6, Math.max(by + 12, S.yy(top) - 4), 11, true);
    if (L.screen !== undefined) {
      const w = g.measureText(t("screen")).width;
      label(g, t("screen"), Math.min(bx + bw - w - 4, L.screen + 5), by + 12, 11, true);
    }
    if (on.school && bw > 420) {  // the legend of the school's marks, in the bench's lower right corner (a phone: «Show» names them)
      const items = [[t("paraxial image"), "#ae3ec9"], [t("thin-lens formula"), "#f08c00"]];
      let y = by + bh - 6 - 14 * (items.length - 1);
      g.font = "11px sans-serif";
      for (const [s, c] of items) {
        const w = g.measureText(s).width, x = bx + bw - w - 8;
        g.fillStyle = c; label(g, s, x, y, 11, true); g.fillRect(x - 12, y - 6, 8, 3); y += 14;
      }
    }
    // the bench's notes: the scale across, a shortened distance
    g.fillStyle = muted; g.font = "11px sans-serif";
    const notes = [];
    const ex = S.ky / S.kz;
    if (ex > 1.05) notes.push(t("heights ×{k} against lengths", { k: fmt(ex, ".2g") }));
    if (S.broken && bw > 420) notes.push(t("the picture {d} mm away, drawn shortened", { d: fmt(B.picture.d) }));
    g.fillStyle = muted;
    notes.forEach((s, i) => label(g, s, bx + 6, by + bh - 6 - 14 * (notes.length - 1 - i), bw > 420 ? 11 : 10, true));
    L.notes = notes.length;
  }

  // the strip: every image small, in rows, the one shown framed; the lens's place between the two kinds
  function drawStrip(g, box, list, ex, shown, front) {
    const [sx, sy, sw, sh] = box, n = list.length, gap = 3;
    let ts = Math.min(sh - 4, 64), rows = 1;
    while (ts > 14) {
      const per = Math.floor((sw + gap) / (ts + gap));
      rows = Math.ceil(n / per);
      if (rows * (ts + gap) <= sh) break;
      ts -= 1;
    }
    const per = Math.max(1, Math.floor((sw + gap) / (ts + gap)));
    L.thumbs = [];
    list.forEach((p, k) => {
      const x = sx + (k % per) * (ts + gap), y = sy + Math.floor(k / per) * (ts + gap);
      drawImage(g, p, ex[p.kind], x, y, ts, front);
      L.thumbs.push([x, y, ts, ts]);
      if (k === shown) { g.strokeStyle = "#e8590c"; g.lineWidth = 2; g.strokeRect(x - 1.5, y - 1.5, ts + 3, ts + 3); g.lineWidth = 1; }
      if (k > 0 && list[k - 1].kind === "free" && p.kind === "lens") {  // the lenses lie between these two
        g.fillStyle = "#1971c2"; g.fillRect(x - gap + 0.5, y, 2, ts);
      }
    });
    L.strip = [sx, sy, sw, Math.min(sh, Math.ceil(n / per) * (ts + gap))];  // the rows drawn
  }

  function render(frame) {
    const dpr = Math.min(window.devicePixelRatio || 1, 2), W = cv.clientWidth, Hc = cv.clientHeight;
    if (!W || !Hc) return;
    if (cv.width !== Math.round(W * dpr) || cv.height !== Math.round(Hc * dpr)) { cv.width = Math.round(W * dpr); cv.height = Math.round(Hc * dpr); }
    const g = fresh2d(cv.getContext("2d"), dpr), ink = css("--ink") || "#222", muted = css("--muted") || "#777";
    g.fillStyle = css("--canvas") || "#fff"; g.fillRect(0, 0, W, Hc);
    for (const k of Object.keys(L)) delete L[k];
    if (!H) { cv.__layout = {}; return; }
    const flash = H.mode === "flash", list = images(), ex = exposures(list);
    const front = flash && frame ? frame.front : undefined;
    let shown = -1, cur = null;
    if (flash) {
      const zb = H.bench.z_best;
      shown = list.length ? list.reduce((b, p, k) => (Math.abs(p.z - (zb ?? 1e9)) < Math.abs(list[b].z - (zb ?? 1e9)) ? k : b), list.length - 1) : -1;
      cur = list[shown] || null;
    } else if (axis) { shown = axis.i; cur = list[shown] || null; }
    else if (frame && Number.isInteger(frame.k)) { shown = frame.k; cur = list[shown] || null; }  // a live run in time
    // the layout: the bench and the image side by side, the strip under them
    const pad = 8, phone = W < 700;
    // Watch on a desktop: a band under everything for the caption (the player draws it over the stage's bottom)
    const band = ctx.screen === "watch" && !matchMedia("(max-width: 999px)").matches ? WATCH_BAND : 0;
    const Hu = Hc - band;
    const stripH = Math.max(56, Math.min(phone ? 110 : 150, Hu * 0.27));
    const top = Hu - stripH - 3 * pad;
    const size = Math.max(80, Math.min(top - (phone ? 0 : 18), W * (phone ? 0.42 : 0.36)));
    const bench = [pad, pad, W - size - 3 * pad, top], image = [W - size - pad, pad, size, size];
    L.bench = bench; L.image = image;
    drawBench(g, bench, cur ? cur.z : null, front);
    drawImage(g, cur, cur ? ex[cur.kind] : 1, image[0], image[1], size, front);
    g.font = "11px sans-serif";
    if (cur) {  // the image's notes: its pixel, its brightness factor against the screens before the lenses
      const px = (H.bench.window / cur.n) * 1000;
      g.fillStyle = "#ddd";
      label(g, t("pixel {size} µm", { size: Math.round(px) }), image[0] + 4, image[1] + size - 6);
      if (cur.kind === "lens" && ex.free && ex.lens) {
        label(g, t("brightness ×{k}", { k: fmt(ex.lens / ex.free, ".2g") }), image[0] + 4, image[1] + 14);
      }
      // a 10 mm scale bar
      const bar = (10 / H.bench.window) * size;
      g.strokeStyle = "#ddd"; g.lineWidth = 2;
      g.beginPath(); g.moveTo(image[0] + size - 6 - bar, image[1] + size - 9); g.lineTo(image[0] + size - 6, image[1] + size - 9); g.stroke(); g.lineWidth = 1;
      const lab = t("10 mm"), w = g.measureText(lab).width;
      label(g, lab, image[0] + size - 6 - bar / 2 - w / 2, image[1] + size - 13);
    }
    if (!phone) {
      g.fillStyle = muted;
      const s = flash ? t("the screen at the sharpest image") : t("the screen, 60 × 60 mm");
      label(g, s, image[0], image[1] + size + 14);
    }
    drawStrip(g, [pad, Hu - stripH - pad, W - 2 * pad, stripH], list, ex, shown, front);
    cv.__layout = { ...L, labels: L.labels || [], phone, n: list.length, band, w: W, h: Hc };
  }

  // --- the eye (mode «eye»): the eye in section with its rays, the retinal image and the visual field -------------
  let retinas = [], eyeExpo = null;
  function retinaBytes(r, which) {
    const a = r[which], n = r.n;
    if (!a || a.length !== n * n * 3) return null;
    if (!eyeExpo) {  // one exposure for every retinal image of the point (the dimming between lenses is seen)
      const vals = [];
      for (const q of retinas) if (q && q.img) for (let i = 0; i < q.img.length; i += 9) vals.push(Math.max(q.img[i], q.img[i + 1], q.img[i + 2]));
      vals.sort((x, y) => x - y);
      const lit = vals.filter((v) => v > 1e-3 * (vals[vals.length - 1] || 0));
      const qv = lit.length ? lit[Math.min(lit.length - 1, Math.floor(0.995 * lit.length))] : 0;
      eyeExpo = qv > 0 ? 1 / qv : 1;
    }
    const out = new Uint8ClampedArray(n * n * 4);
    for (let i = 0; i < n * n; i++) {
      for (let c = 0; c < 3; c++) out[4 * i + c] = SRGB_LUT[Math.min(4096, Math.max(0, Math.round(4096 * a[3 * i + c] * eyeExpo)))];
      out[4 * i + 3] = 255;
    }
    return out;
  }
  function drawRetina(g, r, which, x, y, size) {
    g.fillStyle = "#000"; g.fillRect(x, y, size, size);
    const b = r && retinaBytes(r, which);
    if (!b) return;
    off.width = r.n; off.height = r.n;
    off.getContext("2d").putImageData(new ImageData(b, r.n, r.n), 0, 0);
    g.imageSmoothingEnabled = false;
    g.drawImage(off, x, y, size, size);
  }
  function drawEyeSection(g, box) {
    const E = H.eye, [bx, by, bw, bh] = box, ink = css("--ink") || "#222", muted = css("--muted") || "#777";
    const z0 = E.z_eye - (E.fronts.length && E.scene === "far" ? 16 : 5), z1 = E.z_retina + 2;
    const k = Math.min(bw / (z1 - z0), bh / 26), cx = bx + (bw - k * (z1 - z0)) / 2, cy = by + bh / 2;
    const zx = (z) => cx + (z - z0) * k, yy = (y) => cy - y * k;
    g.save(); g.beginPath(); g.rect(bx, by, bw, bh); g.clip();
    g.strokeStyle = muted; g.setLineDash([6, 4]); g.beginPath(); g.moveTo(bx, cy); g.lineTo(bx + bw, cy); g.stroke(); g.setLineDash([]);
    for (const fr of E.fronts) {  // the front optics inside the window (a spectacle lens)
      g.beginPath(); fr.outline.forEach(([z, y], i) => (i ? g.lineTo(zx(z), yy(y)) : g.moveTo(zx(z), yy(y))));
      g.closePath(); g.fillStyle = "rgba(116,192,252,0.35)"; g.fill(); g.strokeStyle = "#1971c2"; g.stroke();
    }
    g.strokeStyle = ink; g.lineWidth = 1.5;
    E.outline.forEach((sfc) => { g.beginPath(); sfc.forEach(([z, y], i) => (i ? g.lineTo(zx(z), yy(y)) : g.moveTo(zx(z), yy(y)))); g.stroke(); });
    g.lineWidth = 1;
    if (rays && on.rays) {
      const N = E.ray_lam.length, V = Math.round(rays.length / 2 / N);
      for (const r of [...Array(N).keys()].sort((a, b) => rayRank(E.ray_lam[a]) - rayRank(E.ray_lam[b]))) {
        g.strokeStyle = lamColor(E.ray_lam[r]); g.globalAlpha = 0.5; g.beginPath();
        let started = false;
        for (let v = 0; v < V; v++) {
          const z = rays[(r * V + v) * 2], y = rays[(r * V + v) * 2 + 1];
          if (!Number.isFinite(z) || !Number.isFinite(y)) break;
          if (!started) { g.moveTo(zx(z), yy(y)); started = true; } else g.lineTo(zx(z), yy(y));
        }
        g.stroke(); g.globalAlpha = 1;
      }
    }
    g.restore();
    g.fillStyle = ink;
    label(g, t("retina"), Math.min(bx + bw - 40, zx(E.z_retina) - 30), by + 12, 11, true);
    label(g, t("cornea"), Math.max(bx + 2, zx(E.z_eye) - 20), by + 12, 11, true);
    g.fillStyle = muted;
    const d = E.z_eye - E.z_pic;
    label(g, E.scene === "screen" ? t("the screen {d} mm before the eye", { d: fmt(d, ".4g") })
      : t("the picture {d} mm before the eye", { d: fmt(d, ".4g") }), bx + 4, by + bh - 6, 11, true);
    L.eyeBox = box;
  }
  function renderEye(frame) {
    const dpr = Math.min(window.devicePixelRatio || 1, 2), W = cv.clientWidth, Hc = cv.clientHeight;
    const g = fresh2d(cv.getContext("2d"), dpr), muted = css("--muted") || "#777";
    const k = axis ? axis.i : frame && Number.isInteger(frame.k) ? frame.k : 0, r = retinas[k] || null;
    const pad = 8, phone = W < 700, many = H.eye.axis && retinas.length > 1;
    const stripH = many ? Math.max(48, Math.min(phone ? 70 : 96, Hc * 0.2)) : 0;
    const top = Hc - stripH - (many ? 2 * pad : pad);
    const size = Math.max(70, Math.min(phone ? (top - 2 * 14 - 2 * pad) / 2 : top - 2 * pad - 14, W * (phone ? 0.36 : 0.26)));
    const imgs = phone ? [[W - size - pad, pad + 14], [W - size - pad, pad + 2 * 14 + size + 4]] : [[W - 2 * size - 2 * pad, pad + 14], [W - size - pad, pad + 14]];
    const eyeBox = [pad, pad, (phone ? W - size : W - 2 * size - pad) - 3 * pad, top - pad];
    drawEyeSection(g, eyeBox);
    const titles = [t("On the retina"), t("What the eye takes in")];
    imgs.forEach(([x, y], i) => {
      drawRetina(g, r, i ? "field" : "img", x, y, size);
      g.fillStyle = muted;
      label(g, titles[i], x, y - 4, 11, false);
      L[i ? "field" : "retina"] = [x, y, size, size];
      if (r) {  // the scale: the retina's width in mm, the field's in degrees
        g.fillStyle = "#ddd";
        label(g, i ? t("{a}° across", { a: fmt(2 * r.half, ".3g") }) : t("{w} mm across", { w: fmt(2 * r.ext, ".3g") }), x + 4, y + size - 6);
      }
    });
    L.image = L.retina;
    if (many) {
      const ts = Math.min(stripH - 4, (W - 2 * pad) / retinas.length - 6);
      L.thumbs = [];
      retinas.forEach((q, j) => {
        const x = pad + j * (ts + 6), y = Hc - stripH - pad + 2;
        drawRetina(g, q, "img", x, y, ts);
        L.thumbs.push([x, y, ts, ts]);
        if (j === k) { g.strokeStyle = "#e8590c"; g.lineWidth = 2; g.strokeRect(x - 1.5, y - 1.5, ts + 3, ts + 3); g.lineWidth = 1; }
        g.fillStyle = muted;
        label(g, t("{p} D", { p: fmt(q.v, H.eye.axis === "spectacles" ? "+.0f" : ".3g") }), x + 2, y + ts - 3, 10, true);
      });
      L.strip = [pad, Hc - stripH - pad + 2, W - 2 * pad, stripH - 4];
    }
    cv.__layout = { ...L, labels: L.labels || [], phone, n: retinas.length, band: 0, w: W, h: Hc };
  }

  // --- 3-D (EX3 F-L2: the shared environment, made the first time 3-D is chosen) -------------------------------------
  let mode = "2d", env = null, last3d = "";
  const box3 = el("div", { class: "s36-3d", style: { flex: 1, minHeight: "0", display: "none", flexDirection: "column" } });
  center.append(box3);
  function make3d() {
    if (env) return;
    env = createEnv3D(ctx, { scale: "lin" });
    box3.append(env.center);
    if (H && H.scene3d) { env.onHeader(H); build3d(); }
  }
  const lathe = (outline, nAz = 32) => {  // a lens's section (z, y) revolved about the axis: vertices and triangles
    const prof = outline.filter(([, y]) => y >= 0), pos = [], idx = [];
    for (let a = 0; a <= nAz; a++) {
      const ph = (2 * Math.PI * a) / nAz, c = Math.cos(ph), s_ = Math.sin(ph);
      for (const [z, y] of prof) pos.push(y * c, y * s_, z);
    }
    const m = prof.length;
    for (let a = 0; a < nAz; a++) for (let i = 0; i < m - 1; i++) {
      const p0 = a * m + i, p1 = p0 + 1, q0 = p0 + m, q1 = q0 + 1;
      idx.push(p0, q0, p1, p1, q0, q1);
    }
    return { pos: new Float32Array(pos), idx: new Uint32Array(idx) };
  };
  function imageMesh(id, bytes, n, size, z, lbl) {  // an image as a mesh of pixels (each its own colour, never smoothed)
    const pos = new Float32Array(n * n * 12), rgb = new Uint8Array(n * n * 12), idx = new Uint32Array(n * n * 6), p = size / n;
    for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) {
      const i = r * n + c, x0 = -size / 2 + c * p, y1 = size / 2 - r * p;
      const v = [[x0, y1], [x0 + p, y1], [x0 + p, y1 - p], [x0, y1 - p]];
      v.forEach(([x, y], j) => { pos.set([x, y, z], 12 * i + 3 * j); rgb.set([bytes[4 * i], bytes[4 * i + 1], bytes[4 * i + 2]], 12 * i + 3 * j); });
      idx.set([4 * i, 4 * i + 1, 4 * i + 2, 4 * i, 4 * i + 2, 4 * i + 3], 6 * i);
    }
    env.scene.setMesh(id, pos, idx, rgb, { label: lbl });
  }
  function rays3d(list, lamsOf) {
    if (!rays) return;
    const N = lamsOf.length, V = Math.round(rays.length / 2 / N), pts = [], rgb = [];
    for (let r = 0; r < N; r++) {
      const col = lamColor(lamsOf[r]), c = [1, 3, 5].map((o) => parseInt(col.slice(o, o + 2), 16) / 255);
      for (let v = 0; v < V; v++) {
        const z = rays[(r * V + v) * 2], y = rays[(r * V + v) * 2 + 1];
        if (!Number.isFinite(z) || !Number.isFinite(y)) break;
        pts.push(0, y, z); rgb.push(...c);
      }
      pts.push(NaN, NaN, NaN); rgb.push(0, 0, 0);
    }
    env.scene.setLines("rays", new Float32Array(pts), new Float32Array(rgb), { label: t("rays") });
  }
  function build3d() {
    if (!env || !H || !H.scene3d) return;
    const blue = (m) => new Uint8Array(m.pos.length).fill(0).map((_, i) => [116, 192, 252][i % 3]);
    if (H.mode === "eye") {
      H.eye.fronts.forEach((fr, i) => { const m = lathe(fr.outline); env.scene.setMesh(`lens${i}`, m.pos, m.idx, blue(m), { label: t("lens"), opacity: 0.4 }); });
      const pts = [], rgb = [];
      for (const sfc of H.eye.outline) for (let a = 0; a < 8; a++) {  // the eye's surfaces, as profiles at eight azimuths
        const ph = (Math.PI * a) / 4;
        for (const [z, y] of sfc) { pts.push(y * Math.cos(ph), y * Math.sin(ph), z); rgb.push(0.4, 0.4, 0.45); }
        pts.push(NaN, NaN, NaN); rgb.push(0, 0, 0);
      }
      env.scene.setLines("eye", new Float32Array(pts), new Float32Array(rgb), { label: t("eye") });
      rays3d(rays, H.eye.ray_lam);
    } else {
      const B = H.bench;
      B.lenses.forEach((ln, i) => { const m = lathe(ln.outline); env.scene.setMesh(`lens${i}`, m.pos, m.idx, blue(m), { label: t("lens"), opacity: 0.4 }); });
      const ir = [], ic = [], a0 = B.iris.a, a1 = Math.max(a0 + 6, ...B.lenses.map((l) => l.semi + 4));
      for (const rad of [a0, a1]) { for (let k = 0; k <= 64; k++) { const ph = (2 * Math.PI * k) / 64; ir.push(rad * Math.cos(ph), rad * Math.sin(ph), B.iris.z); ic.push(0.2, 0.2, 0.2); } ir.push(NaN, NaN, NaN); ic.push(0, 0, 0); }
      env.scene.setLines("iris", new Float32Array(ir), new Float32Array(ic), { label: t("iris") });
      if (pic) {
        const n = Math.round(Math.sqrt(pic.length / 3)), ex = exposures(images());
        imageMesh("picture", bytesOf({ n, img: pic }, (ex.free || 1) * 0.9), n, B.picture.size, B.picture.z, t("picture"));
      }
      rays3d(rays, B.ray_lam);
    }
    last3d = "";
  }
  function screen3d(frame) {  // the screen at the position shown, with its image
    if (!env || !H || H.mode === "eye") return;
    const list = images(), k = axis ? axis.i : frame && Number.isInteger(frame.k) ? frame.k : -1, p = list[k];
    const key = `${k}:${list.length}`;
    if (!p || key === last3d) return;
    last3d = key;
    const ex = exposures(list), b = bytesOf(p, ex[p.kind]);
    if (b) imageMesh("screen", b, p.n, H.bench.window, p.z, t("screen"));
  }

  return {
    center,
    quantSafe: QUANT_SAFE,
    modes: MODES,
    // EX3 F-L2: the page's view; 3-D made the first time it is chosen, hidden (not drawn) in 2-D
    setMode(m) {
      mode = MODES.includes(m) ? m : "2d";
      if (mode === "3d") make3d();
      wrap.style.display = mode === "2d" ? "" : "none"; box3.style.display = mode === "3d" ? "flex" : "none";
      if (env) env.setShown(mode === "3d");
      ctx.requestRender && ctx.requestRender();
    },
    get mode() { return mode; },
    overlays: OVERLAYS.map((o) => ({ ...o, label: t(o.label) })),  // i18n-msgids: "rays" "the school's images" "focal points and principal planes"
    setOverlay(id, v) { on[id] = !!v; ctx.requestRender && ctx.requestRender(); },
    // EX3 F-L1: the point's frames (positions), the one shown and how to show another
    setAxis(a) { axis = a; ctx.requestRender && ctx.requestRender(); },
    reset() { H = null; rays = null; gp = null; pic = null; planes = []; retinas = []; expo = null; expoKey = ""; eyeExpo = null; if (env) env.reset(); },
    onHeader(h, blobs) {
      H = h; planes = []; retinas = []; expo = null; expoKey = ""; eyeExpo = null;
      rays = blobs && blobs.rays ? blobs.rays : null;
      gp = blobs && blobs.gp ? blobs.gp : null;
      pic = blobs && blobs.picture ? blobs.picture : null;
      if (env) { env.onHeader(h); build3d(); }
    },
    onMessage(meta, blobs) {
      if (meta.type === "plane") {
        planes[meta.k] = { z: meta.z, kind: meta.kind, n: meta.n, img: blobs.img, arr: blobs.arr };
        expo = null; expoKey = ""; last3d = "";
      } else if (meta.type === "retina") {
        retinas[meta.k] = { k: meta.k, v: meta.v, ext: meta.ext, half: meta.half, n: meta.n, img: blobs.img, field: blobs.field };
        eyeExpo = null;
      } else if (env) env.onMessage(meta, blobs);
    },
    snapshot() { return { n: planes.length, r: retinas.length }; },
    restore(s) { planes.length = s.n; retinas.length = s.r; expo = null; expoKey = ""; eyeExpo = null; },
    render(frame) {
      if (mode === "3d") { screen3d(frame); return; }
      if (H && H.mode === "eye") {
        const W = cv.clientWidth, Hc = cv.clientHeight;
        if (!W || !Hc) return;
        const dpr = Math.min(window.devicePixelRatio || 1, 2);
        if (cv.width !== Math.round(W * dpr) || cv.height !== Math.round(Hc * dpr)) { cv.width = Math.round(W * dpr); cv.height = Math.round(Hc * dpr); }
        for (const k of Object.keys(L)) delete L[k];
        const g = fresh2d(cv.getContext("2d"), dpr);
        g.fillStyle = css("--canvas") || "#fff"; g.fillRect(0, 0, W, Hc);
        renderEye(frame);
        return;
      }
      render(frame);
    },
  };
}
