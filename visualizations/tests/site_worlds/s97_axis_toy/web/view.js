// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// The tests' laser beam and screen (tests/site_worlds/s97_axis_toy; EX3 step F-L, design
// lfphys/sources/explore_EX3_lenses_2026-11-29_design.md §5.3): an axis screen's view. In 2-D: the bench from the side
// (the beam's envelope w(z) from the header's computed samples, the lens, the focus, the screen at the position shown),
// the screen's image at that position, large, in its fixed physical window (a coarser image drawn with larger pixels,
// never smoothed; its pixel's size in the corner), and the strip: every position's image small (one exposure for the
// whole strip, so that the dimming is seen), the one shown framed, a tap on one choosing it. In 3-D (the page's switch
// «2D | 3D», EX3 F-L2): the shared 3-D environment (env3d.js) with the envelope's edges, the lens's rim and the screen,
// the transverse scale × 25 (said on the axes). Drawing only: every number is the run's (the frames' images and
// measurables, the header's envelope); the view scales the strip's brightness for display and computes nothing else.
// The axis screens' contract (explore.js, lab.js): setAxis({frames, i, axis, pick}) with the point's frames, the one
// shown and pick(j) to show another; the view switch's: MODES and setMode(mode).
import { t } from "/static/js/i18n.js";
import { css, el, fresh2d } from "/static/js/ui.js";
import { createEnv3D } from "/static/js/env3d.js";

// what the view accepts quantised (registry.view_declarations reads this literal)
export const QUANT_SAFE = { "frame.img": "rgb6", "header.env": "u16" };
// the overlays it can toggle (registry.view_declarations reads the ids)
export const OVERLAYS = [
  { id: "envelope", label: "beam envelope", default: true },
  { id: "focus", label: "lens and focus", default: true },
];
// the views it offers (EX3 F-L2: the page's switch «2D | 3D»; registry.view_declarations reads this literal)
export const MODES = ["2d", "3d"];

const GAMMA = 1 / 2.2;  // the display's brightness curve (a display choice)

export function createView(ctx) {
  const cv = el("canvas", { class: "ax-canvas" });
  const wrap2d = el("div", { class: "canvas-wrap", style: { flex: 1, minHeight: "0" } }, cv);
  const box3 = el("div", { class: "ax-3d", style: { flex: 1, minHeight: "0", display: "none", flexDirection: "column" } });
  const center = el("div", { style: { flex: 1, minHeight: "0", display: "flex", flexDirection: "column" } }, wrap2d, box3);
  new ResizeObserver(() => ctx.requestRender && ctx.requestRender()).observe(cv);
  const on = Object.fromEntries(OVERLAYS.map((o) => [o.id, o.default]));
  let header = null, env = null, mode = "2d", axis = null, env3 = null, lastZ3 = null;
  const L = {};  // the layout's boxes (canvas.__layout: the browser checks)

  cv.addEventListener("click", (e) => {  // a tap on a thumbnail of the strip shows that position
    if (!axis || !L.thumbs) return;
    const r = cv.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
    const k = L.thumbs.findIndex(([a, b, w, h]) => x >= a && x <= a + w && y >= b && y <= b + h);
    if (k >= 0 && axis.pick) axis.pick(k);
  });

  // a frame's image as RGB bytes, brightness / peak to the display's curve; rows from the top (+y up)
  function bytesOf(f, peak) {
    const img = f && f.blobs && f.blobs.img, n = f && f.meta ? f.meta.n_px : 0;
    if (!img || !n || img.length !== n * n * 3) return null;
    const out = new Uint8ClampedArray(n * n * 4);
    for (let r = 0; r < n; r++) {
      const i = n - 1 - r;
      for (let j = 0; j < n; j++) {
        const s = (i * n + j) * 3, d = (r * n + j) * 4;
        for (let c = 0; c < 3; c++) out[d + c] = 255 * Math.pow(Math.max(0, img[s + c]) / peak, GAMMA);
        out[d + 3] = 255;
      }
    }
    return { n, data: out };
  }
  const peakOf = (frames) => {
    let m = 0;
    for (const f of frames || []) { const a = f.blobs && f.blobs.img; if (a) for (let k = 0; k < a.length; k++) if (a[k] > m) m = a[k]; }
    return m > 0 ? m : 1;
  };
  const off = document.createElement("canvas");
  function drawImage(g, f, peak, x, y, size) {
    const b = bytesOf(f, peak);
    g.fillStyle = "#000"; g.fillRect(x, y, size, size);
    if (!b) return;
    off.width = b.n; off.height = b.n;
    off.getContext("2d").putImageData(new ImageData(b.data, b.n, b.n), 0, 0);
    g.imageSmoothingEnabled = false;  // a coarse image's pixels drawn as they are, never smoothed
    g.drawImage(off, x, y, size, size);
  }

  // --- 3-D (the shared environment; made the first time 3-D is chosen) ---------------------------------------------------
  function make3d() {
    if (env) return;
    env = createEnv3D(ctx, { scale: "lin" });
    box3.append(env.center);
    if (header) { env.onHeader(header); beam3d(); }
  }
  function beam3d() {
    if (!env || !header || !env3) return;
    const B = header.bench, xs = B.xs, col = B.rgb, pts = [], rgb = [];
    const add = (p, c = col) => { pts.push(...p); rgb.push(...c); };
    const gap = () => { pts.push(NaN, NaN, NaN); rgb.push(0, 0, 0); };
    for (const [sx, sy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {  // the envelope's four edges
      for (let k = 0; k < env3.length / 2; k++) add([sx * env3[2 * k + 1] * xs, sy * env3[2 * k + 1] * xs, env3[2 * k]]);
      gap();
    }
    env.scene.setLines("beam", new Float32Array(pts), new Float32Array(rgb), { label: t("beam envelope") });
    const rim = [], rc = [], R = 1.2 * xs * B.window[1];
    for (let k = 0; k <= 64; k++) { const a = (2 * Math.PI * k) / 64; rim.push(R * Math.cos(a), R * Math.sin(a), B.z_lens); rc.push(0.4, 0.6, 0.9); }
    env.scene.setLines("lens", new Float32Array(rim), new Float32Array(rc), { label: t("lens") });
    lastZ3 = null;
  }
  function screen3d(z) {
    if (!env || !header || z === lastZ3) return;
    lastZ3 = z;
    const [x0, x1, y0, y1] = header.bench.window.map((v) => v * header.bench.xs);
    const p = [x0, y0, z, x1, y0, z, x1, y1, z, x0, y1, z, x0, y0, z];
    env.scene.setLines("screen", new Float32Array(p), new Float32Array(Array(15).fill(0.75)), { label: t("screen") });
  }

  // --- 2-D -------------------------------------------------------------------------------------------------------------
  function render2d(frame) {
    const dpr = Math.min(window.devicePixelRatio || 1, 2), W = cv.clientWidth, H = cv.clientHeight;
    if (!W || !H) return;
    if (cv.width !== Math.round(W * dpr) || cv.height !== Math.round(H * dpr)) { cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); }
    const g = fresh2d(cv.getContext("2d"), dpr), ink = css("--ink") || "#222", muted = css("--muted") || "#777";
    g.fillStyle = css("--canvas") || "#fff"; g.fillRect(0, 0, W, H);
    if (!header) return;
    const B = header.bench, frames = (axis && axis.frames) || (frame ? [{ meta: frame, blobs: ctx.frameBlobs ? ctx.frameBlobs() : null }] : []);
    const peak = peakOf(frames);
    const hs = Math.max(48, Math.min(96, H * 0.24)), pad = 8;
    const size = Math.max(60, Math.min(H - hs - 3 * pad, W * 0.4));
    const bench = [pad, pad, W - size - 3 * pad, H - hs - 3 * pad], image = [W - size - pad, pad, size, size];
    L.bench = bench; L.image = image;
    // the bench: z to the right, the beam's radius up (its own scale: the window's ±1 mm fills the height)
    const [bx, by, bw, bh] = bench, zx = (z) => bx + (z / B.z_end) * bw, yy = (r) => by + bh / 2 - (r / (1.2 * B.window[1])) * (bh / 2);
    g.strokeStyle = muted; g.beginPath(); g.moveTo(bx, yy(0)); g.lineTo(bx + bw, yy(0)); g.stroke();
    if (on.envelope && env3) {
      g.fillStyle = `rgba(${B.rgb.map((c) => Math.round(255 * c)).join(",")},0.35)`; g.beginPath();
      for (let k = 0; k < env3.length / 2; k++) g.lineTo(zx(env3[2 * k]), yy(env3[2 * k + 1]));
      for (let k = env3.length / 2 - 1; k >= 0; k--) g.lineTo(zx(env3[2 * k]), yy(-env3[2 * k + 1]));
      g.closePath(); g.fill();
    }
    if (on.focus) {
      g.strokeStyle = "#1c7ed6"; g.lineWidth = 2; g.beginPath(); g.moveTo(zx(B.z_lens), yy(1.15)); g.lineTo(zx(B.z_lens), yy(-1.15)); g.stroke();
      g.lineWidth = 1; g.setLineDash([3, 3]); g.strokeStyle = muted; g.beginPath(); g.moveTo(zx(B.z_focus), yy(1.1)); g.lineTo(zx(B.z_focus), yy(-1.1)); g.stroke(); g.setLineDash([]);
    }
    if (frame) {  // the screen at the position shown
      g.strokeStyle = ink; g.lineWidth = 3; g.beginPath(); g.moveTo(zx(frame.z), yy(B.window[3])); g.lineTo(zx(frame.z), yy(B.window[2])); g.stroke(); g.lineWidth = 1;
    }
    g.fillStyle = muted; g.font = "11px sans-serif"; g.fillText(t("transverse scale: the window's ±1 mm"), bx + 4, by + bh - 4);
    // the image at the position shown, in its fixed 2 × 2 mm window; its pixel's size in the corner
    const cur = axis ? axis.frames[axis.i] : frame ? { meta: frame, blobs: ctx.frameBlobs ? ctx.frameBlobs() : null } : null;
    drawImage(g, cur, peak, ...image.slice(0, 2), size);
    if (cur && cur.meta) {
      const w = cur.meta.window, px = ((w[1] - w[0]) / cur.meta.n_px) * 1000;
      g.fillStyle = "#ddd"; g.font = "11px sans-serif";
      g.fillText(t("pixel {size} µm", { size: Math.round(px) }), image[0] + 4, image[1] + size - 6);
    }
    // the strip: every position's image small, the one shown framed
    const n = frames.length, top = H - hs - pad + 4, ts = Math.max(6, Math.min(hs - 8, (W - 2 * pad) / Math.max(1, n) - 3));
    L.strip = [pad, top, W - 2 * pad, hs - 4]; L.thumbs = [];
    frames.forEach((f, k) => {
      const x = pad + k * (ts + 3);
      drawImage(g, f, peak, x, top, ts);
      L.thumbs.push([x, top, ts, ts]);
      if (axis && k === axis.i) { g.strokeStyle = "#e8590c"; g.lineWidth = 2; g.strokeRect(x - 1.5, top - 1.5, ts + 3, ts + 3); g.lineWidth = 1; }
    });
    cv.__layout = { ...L };
  }

  return {
    center,
    quantSafe: QUANT_SAFE,
    overlays: OVERLAYS.map((o) => ({ ...o, label: t(o.label) })),  // i18n-msgids: "beam envelope" "lens and focus"
    modes: MODES,
    setOverlay(id, v) { on[id] = !!v; ctx.requestRender && ctx.requestRender(); },
    // EX3 F-L2: the page's view; 3-D made the first time it is chosen, hidden (not drawn) in 2-D
    setMode(m) {
      mode = MODES.includes(m) ? m : "2d";
      if (mode === "3d") make3d();
      wrap2d.style.display = mode === "2d" ? "" : "none"; box3.style.display = mode === "3d" ? "flex" : "none";
      if (env) env.setShown(mode === "3d");
      ctx.requestRender && ctx.requestRender();
    },
    get mode() { return mode; },
    // EX3 F-L1: the point's frames (positions), the one shown and how to show another
    setAxis(a) { axis = a; ctx.requestRender && ctx.requestRender(); },
    reset() { header = null; env3 = null; if (env) env.reset(); },
    onHeader(h, blobs) {
      header = h; env3 = blobs && blobs.env ? blobs.env : null;
      if (env) { env.onHeader(h); beam3d(); }
    },
    onMessage(meta, blobs) { if (env) env.onMessage(meta, blobs); },
    render(frame) {
      if (mode === "3d") { if (frame) screen3d(frame.z); return; }
      render2d(frame);
    },
  };
}
