// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// S38's view (AB4 design lfphys/sources/explore_AB4_2026-12-19_design.md §3.4, step W38): one canvas, the bench above
// and its plot below (or beside it on a wide screen). Five benches, each drawn from the run's own messages:
//  - slits: the diaphragm's slits to scale with the beam's computed width across them; the screen as the run computed
//    it (the profile across the slits times the free beam's profile along them, in the laser's colour, the brightest
//    point at full brightness); the plot of the intensity across the screen (% of the open beam's centre) with the
//    fringes an eye counts marked;
//  - grating: the bench seen from above, each order's ray at its computed angle with its computed brightness, the
//    screen 1.20 m wide; the screen's strip (each order a spot of its computed width and power, or the lamp's spectra in
//    their computed colours); the plot of the orders' powers (s and p) with the thin-grating theory's values marked;
//  - film: the film in its frame, coloured by the run's colour of each thickness, the thickness shown marked; the plot
//    of the reflected spectrum at that thickness;
//  - polar and turning: the light, the sheets with their axes at the computed angles (or the glass plate at its computed
//    angle of incidence, the light reflected by it to the analyser), the meter; the plot of the meter's reading against
//    the analyser's angle (the positions computed up to the one shown) or against the time (scaled to the trace's
//    computed maximum).
// The view scales, draws and formats; it computes no physics. `canvas.__layout` says what each frame drew where (for
// tests/s38_screens.mjs).
import { t } from "/static/js/i18n.js";
import { css, el, fmt, fresh2d } from "/static/js/ui.js";

// what the view accepts quantised (registry.view_declarations reads this literal)
export const QUANT_SAFE = { "pattern.I": "u16", "pattern.Iy": "u16", "film.R": "u16", "trace.s": "u16:col" };
export const OVERLAYS = [
  { id: "plot", label: "the plot", default: true },
];
// i18n-msgids: "the plot"

const PAD = 10;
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
  document.head.append(el("style", {}, `
.s38-c { flex: 1; min-height: 0; display: flex; flex-direction: column; }
@media (max-width: 999px) {
  .dm-stage:has(> .s38-c) { aspect-ratio: auto; max-height: none; }
  .dm-stage > div.s38-c { flex: none; height: 380px; min-height: 0; }
  .dm-watch .dm-stage:has(> .s38-c) > :first-child { aspect-ratio: auto; }
  .dm-stage:has(> .s38-c) > .dm-readouts { position: static; border: 0; border-top: 1px solid var(--line);
    border-radius: 0; margin: 0; opacity: 1; font-size: 12.5px; line-height: 1.25; padding: 3px 10px; gap: 1px 8px;
    max-height: 15vh; overflow-y: auto; }
}`));
}

export function createView(ctx) {
  addStyle();
  const on = Object.fromEntries(OVERLAYS.map((o) => [o.id, o.default]));
  const cv = el("canvas", { role: "img", "aria-label": t("The bench and its plot") });
  const wrap = el("div", { class: "canvas-wrap" }, cv);
  const center = el("div", { class: "s38-c" }, wrap);
  new ResizeObserver(() => { if (ctx.requestRender) ctx.requestRender(); }).observe(cv);

  let header = null, B = {}, kind = "slits", shown = null, tNow = 0, axis = null;
  let pats = new Map(), strips = new Map(), films = new Map(), tr = { t: [], I: [] };
  let pat = null, strip = null;
  const reset = () => { header = null; B = {}; pats = new Map(); strips = new Map(); pat = null; strip = null; films = new Map(); tr = { t: [], I: [] }; };
  // the pattern (slits) or the strip (the lamp's spectra) of the screen's position shown
  const atL = (map, frame) => { const L = frame && frame.L != null ? frame.L : null; return (L != null && map.get(L)) || map.values().next().value || null; };

  const ink = () => css("--ink") || css("--fg") || "#222", muted = () => css("--muted") || "#888";
  const line = (g, a, b) => { g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]); g.stroke(); };
  function text(g, s, x, y, { color = null, align = "left", base = "alphabetic", bold = false, size = 12 } = {}) {
    g.save(); g.font = `${bold ? "600 " : ""}${size}px system-ui, sans-serif`; g.fillStyle = color || ink();
    g.textAlign = align; g.textBaseline = base; g.fillText(s, x, y); g.restore();
  }
  function tw(g, s, size = 12) { g.save(); g.font = `${size}px system-ui, sans-serif`; const w = g.measureText(s).width; g.restore(); return w; }
  const rgbs = (c, a = 1) => `rgba(${c[0]}, ${c[1]}, ${c[2]}, ${a})`;

  function axes(g, R, [x0, x1], [y0, y1], xlab, ylab, { xfmt = null, yfmt = null } = {}) {
    const left = R.x0 + 44, right = R.x1 - 8, top = R.y0 + 16, bot = R.y1 - 26;
    const px = (x) => left + (x - x0) / (x1 - x0 || 1) * (right - left);
    const py = (y) => bot - (y - y0) / (y1 - y0 || 1) * (bot - top);
    g.save(); g.strokeStyle = muted(); g.lineWidth = 1; g.strokeRect(left, top, right - left, bot - top);
    const sx = niceStep(x1 - x0, Math.max(2, Math.floor((right - left) / 70))), sy = niceStep(y1 - y0, Math.max(2, Math.floor((bot - top) / 30)));
    const dx = decimals(sx), dy = decimals(sy);
    for (let k = Math.ceil(x0 / sx - 1e-9); k * sx <= x1 + 1e-9 * sx; k++) {
      const x = k * sx, X = px(x);
      line(g, [X, bot], [X, bot + 4]);
      text(g, xfmt ? xfmt(x) : fmt(Math.abs(x) < 1e-12 * sx ? 0 : x, `.${dx}f`), X, bot + 6, { color: muted(), align: "center", base: "top", size: 11 });
    }
    for (let k = Math.ceil(y0 / sy - 1e-9); k * sy <= y1 + 1e-9 * sy; k++) {
      const y = k * sy, Y = py(y);
      line(g, [left - 4, Y], [left, Y]);
      text(g, yfmt ? yfmt(y) : fmt(Math.abs(y) < 1e-12 * sy ? 0 : y, `.${dy}f`), left - 6, Y, { color: muted(), align: "right", base: "middle", size: 11 });
    }
    g.restore();
    text(g, xlab, right, R.y1 - 2, { color: muted(), align: "right", size: 11 });
    text(g, ylab, left, R.y0 + 11, { color: muted(), size: 11 });
    return { px, py, left, right, top, bot };
  }
  function poly(g, xs, ys, M, color, { width = 1.5, upto = Infinity } = {}) {
    if (!xs.length) return;
    g.save(); g.strokeStyle = color; g.lineWidth = width; g.beginPath();
    let n = 0;
    for (let j = 0; j < xs.length; j++) {
      if (xs[j] > upto + 1e-9) break;
      const X = M.px(xs[j]), Y = M.py(ys[j]);
      if (n++) g.lineTo(X, Y); else g.moveTo(X, Y);
    }
    g.stroke(); g.restore();
  }
  // a brightness on the screen: the screen's gamma (a computed intensity is linear; the display is not)
  const gam = (v) => Math.pow(Math.max(0, Math.min(1, v)), 1 / 2.2);

  // --- slits -----------------------------------------------------------------------------------------------------------
  function drawSlits(g, A, P, frame, lay) {
    const c = B.rgb || [255, 0, 0];
    pat = atL(pats, frame);
    // the diaphragm: its slits to scale, the beam's 1/e² half-width at it
    const D = { x0: A.x0 + PAD, x1: A.x1 - PAD, y0: A.y0 + 18, y1: A.y0 + 18 + Math.min(54, (A.y1 - A.y0) * 0.2) };
    const ext = Math.max(...(B.edges_mm || [[0, 1]]).map((e) => Math.max(Math.abs(e[0]), Math.abs(e[1]))), 2.2 * (B.w_diaphragm_mm || 1));
    const kx = (D.x1 - D.x0) / (2 * ext), cx = (D.x0 + D.x1) / 2;
    g.save(); g.fillStyle = "#333"; g.fillRect(D.x0, D.y0, D.x1 - D.x0, D.y1 - D.y0);
    g.fillStyle = "#e9ecef";
    for (const [a, b] of B.edges_mm || []) g.fillRect(cx + a * kx, D.y0, Math.max(1, (b - a) * kx), D.y1 - D.y0);
    // the beam's Gaussian amplitude profile across (its computed 1/e² half-width) as a curve over the film
    g.strokeStyle = rgbs(c, 0.95); g.lineWidth = 1.5; g.beginPath();
    const wd = B.w_diaphragm_mm || 1;
    for (let i = 0; i <= 200; i++) {
      const x = -ext + 2 * ext * i / 200, v = Math.exp(-2 * x * x / (wd * wd));
      const X = cx + x * kx, Y = D.y1 - v * (D.y1 - D.y0) * 0.92;
      if (i) g.lineTo(X, Y); else g.moveTo(X, Y);
    }
    g.stroke(); g.restore();
    text(g, t("{m}: the slits to scale and the beam across them", { m: B.maker || "" }), D.x0, D.y0 - 5, { color: muted(), size: 11 });
    const bar = niceStep(ext, 2);
    g.save(); g.strokeStyle = muted(); line(g, [D.x1 - bar * kx, D.y1 + 6], [D.x1, D.y1 + 6]); g.restore();
    text(g, `${fmt(bar, ".2g")} ${t("mm")}`, D.x1 - bar * kx, D.y1 + 17, { color: muted(), size: 10 });
    lay.diaphragm = [D.x0, D.y0, D.x1, D.y1];
    // the screen: the computed profile across times the free beam's along the slits
    // the screen to scale: its width the shown span across the slits, its height ±3 beam widths along them
    const half = pat ? pat.half : 10, yh = (pat ? pat.w : 1) * 3;
    const room = { y0: D.y1 + 30, y1: A.y1 - 22 };
    const W = Math.max(2, Math.round(A.x1 - A.x0 - 2 * PAD));
    const H = Math.max(2, Math.min(Math.round(room.y1 - room.y0), Math.round(W * yh / half)));
    const S = { x0: A.x0 + PAD, x1: A.x0 + PAD + W, y0: room.y0 + Math.max(0, (room.y1 - room.y0 - H) / 2), y1: 0 };
    S.y1 = S.y0 + H;
    lay.screen = [S.x0, S.y0, S.x1, S.y1];
    lay.scale = { W, H, half, yh, clipped: H < Math.round(W * yh / half) };
    if (!pat) return;
    const peak = pat.peak || 1;
    const col = new Float32Array(W);
    for (let i = 0; i < W; i++) {
      const x = -half + 2 * half * (i + 0.5) / W;
      col[i] = interp(pat.x, pat.I, x) / peak;
    }
    const row = new Float32Array(H);
    for (let j = 0; j < H; j++) { const y = -yh + 2 * yh * (j + 0.5) / H; row[j] = interp(pat.y, pat.Iy, y); }
    const img = g.createImageData(W, H);
    for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) {
      const v = gam(col[i] * row[j]), k = 4 * (j * W + i);
      img.data[k] = c[0] * v; img.data[k + 1] = c[1] * v; img.data[k + 2] = c[2] * v; img.data[k + 3] = 255;
    }
    const dpr = cv.width / (cv.clientWidth || 1);
    const off = document.createElement("canvas"); off.width = W; off.height = H; off.getContext("2d").putImageData(img, 0, 0);
    g.drawImage(off, S.x0, S.y0, W, H);
    g.save(); g.strokeStyle = muted(); g.strokeRect(S.x0, S.y0, W, H); g.restore();
    const kxs = W / (2 * half), sbar = niceStep(half, 3);
    for (let k = -Math.floor(half / sbar); k <= Math.floor(half / sbar); k++) {
      const X = S.x0 + (k * sbar + half) * kxs;
      g.save(); g.strokeStyle = muted(); line(g, [X, S.y1], [X, S.y1 + 4]); g.restore();
      text(g, fmt(k * sbar, ".0f"), X, S.y1 + 5, { color: muted(), align: "center", base: "top", size: 10 });
    }
    text(g, t("the screen at {L} m, mm", { L: fmt(pat.L, ".3g") }), S.x0, S.y0 - 5, { color: muted(), size: 11 });
    void dpr;
  }
  function interp(xs, ys, x) {
    const n = xs.length;
    if (!n) return 0;
    if (x <= xs[0]) return ys[0];
    if (x >= xs[n - 1]) return ys[n - 1];
    let lo = 0, hi = n - 1;
    while (hi - lo > 1) { const m = (lo + hi) >> 1; if (xs[m] <= x) lo = m; else hi = m; }
    const f = (x - xs[lo]) / (xs[hi] - xs[lo] || 1);
    return ys[lo] + f * (ys[hi] - ys[lo]);
  }
  function plotSlits(g, P, frame, lay) {
    if (!pat) return;
    const half = pat.half, ymax = Math.max(1e-6, ...pat.I) * 100 * 1.08;
    const M = axes(g, P, [-half, half], [0, ymax], t("x on the screen, mm"), t("intensity, % of the open beam's centre"));
    poly(g, pat.x, Array.from(pat.I, (v) => 100 * v), M, ink(), { width: 1.2 });
    g.save(); g.fillStyle = "#e8590c";
    for (const x of pat.seen || []) { g.beginPath(); g.arc(M.px(x), M.top + 5, 2.5, 0, 2 * Math.PI); g.fill(); }
    g.restore();
    lay.plot = [M.left, M.top, M.right, M.bot];
  }

  // --- grating ----------------------------------------------------------------------------------------------------------
  function drawGrating(g, A, frame, lay) {
    const sp = (frame && frame.spots) || {};
    const O = (B.orders || []).filter((o) => !o.trapped && sp[String(o.m)]).map((o) => ({ ...o, x: sp[String(o.m)][0], on: sp[String(o.m)][1], w: sp[String(o.m)][2] }));
    strip = atL(strips, frame);
    const c = B.rgb || [255, 0, 0], lamp = B.light === "lamp";
    const pmax = Math.max(1e-9, ...O.map((o) => o.P));
    // seen from above: the light from the left, the grating, the screen at L
    const T0 = { x0: A.x0 + PAD, x1: A.x1 - PAD, y0: A.y0 + 16, y1: Math.max(A.y0 + 120, A.y1 - 120) };
    const sh = (B.screen_half_mm || 600) / 1000, L = frame && frame.L != null ? frame.L : (B.Ls || [1])[0];
    const k = Math.min((T0.x1 - T0.x0) * 0.75 / L, (T0.y1 - T0.y0) / (2 * sh * 1.15));
    const gx = T0.x0 + (T0.x1 - T0.x0) * 0.2, gy = (T0.y0 + T0.y1) / 2, sx = gx + L * k;
    g.save(); g.strokeStyle = rgbs(c, 0.9); g.lineWidth = 2; line(g, [T0.x0, gy], [gx, gy]); g.restore();
    for (const o of O) {
      const th = o.th * Math.PI / 180, a = gam(o.P / pmax);
      const reach = Math.abs(Math.tan(th)) * L <= sh ? L / Math.cos(th) : (sh * 1.12) / Math.abs(Math.sin(th));
      g.save(); g.strokeStyle = rgbs(c, Math.max(0.08, a)); g.lineWidth = 1.2;
      line(g, [gx, gy], [gx + reach * Math.cos(th) * k, gy - reach * Math.sin(th) * k]); g.restore();
    }
    g.save(); g.strokeStyle = ink(); g.lineWidth = 3; line(g, [gx, gy - 14], [gx, gy + 14]); g.restore();
    g.save(); g.strokeStyle = muted(); g.lineWidth = 4; line(g, [sx, gy - sh * k], [sx, gy + sh * k]); g.restore();
    text(g, t("seen from above: the grating and the screen {w} m wide at {L} m", { w: fmt(2 * sh, ".2f"), L: fmt(L, ".2g") }), T0.x0, T0.y0 - 3, { color: muted(), size: 11 });
    lay.top = [T0.x0, T0.y0, T0.x1, T0.y1];
    // the screen's strip: the spots of the orders on the screen, or the lamp's spectra
    const S = { x0: A.x0 + PAD, x1: A.x1 - PAD, y0: T0.y1 + 22, y1: Math.min(A.y1 - 20, T0.y1 + 22 + 70) };
    const W = Math.max(2, Math.round(S.x1 - S.x0)), H = Math.max(2, Math.round(S.y1 - S.y0));
    const half = lamp ? (strip ? strip.half : 600) : stripHalf(O);
    const img = g.createImageData(W, H);
    if (lamp && strip) {
      const rgb = strip.rgb, n = rgb.length / 3;
      for (let i = 0; i < W; i++) {
        const x = -half + 2 * half * (i + 0.5) / W, j = Math.min(n - 1, Math.max(0, Math.round((x + half) / (2 * half) * (n - 1))));
        for (let r = 0; r < H; r++) { const q = 4 * (r * W + i); img.data[q] = rgb[3 * j]; img.data[q + 1] = rgb[3 * j + 1]; img.data[q + 2] = rgb[3 * j + 2]; img.data[q + 3] = 255; }
      }
    } else {
      // each order a round spot of its computed 1/e² half-width (drawn at least 2.5 px), its brightness its power
      const kpx = W / (2 * half);
      for (let q = 0; q < W * H; q++) img.data[4 * q + 3] = 255;
      for (const o of O) {
        if (!o.on) continue;
        const wpx = Math.max((o.w || 1) * kpx, 2.5), cxp = (o.x + half) * kpx, cyp = H / 2, a = o.P / pmax;
        for (let r = Math.max(0, Math.floor(cyp - 2 * wpx)); r < Math.min(H, Math.ceil(cyp + 2 * wpx)); r++) {
          for (let i = Math.max(0, Math.floor(cxp - 2 * wpx)); i < Math.min(W, Math.ceil(cxp + 2 * wpx)); i++) {
            const d2 = ((i + 0.5 - cxp) ** 2 + (r + 0.5 - cyp) ** 2) / (wpx * wpx), v = gam(a * Math.exp(-2 * d2)), q = 4 * (r * W + i);
            img.data[q] = Math.max(img.data[q], c[0] * v); img.data[q + 1] = Math.max(img.data[q + 1], c[1] * v); img.data[q + 2] = Math.max(img.data[q + 2], c[2] * v);
          }
        }
      }
    }
    const off = document.createElement("canvas"); off.width = W; off.height = H; off.getContext("2d").putImageData(img, 0, 0);
    g.drawImage(off, S.x0, S.y0, W, H);
    g.save(); g.strokeStyle = muted(); g.strokeRect(S.x0, S.y0, W, H); g.restore();
    const kxs = W / (2 * half), sbar = niceStep(half, 3);
    for (let kk = -Math.floor(half / sbar); kk <= Math.floor(half / sbar); kk++) {
      const X = S.x0 + (kk * sbar + half) * kxs;
      g.save(); g.strokeStyle = muted(); line(g, [X, S.y1], [X, S.y1 + 4]); g.restore();
      text(g, fmt(kk * sbar, ".0f"), X, S.y1 + 5, { color: muted(), align: "center", base: "top", size: 10 });
    }
    text(g, t("the screen, mm from its centre"), S.x0, S.y0 - 5, { color: muted(), size: 11 });
    lay.screen = [S.x0, S.y0, S.x1, S.y1];
  }
  function stripHalf(O) {
    const xs = O.filter((o) => o.on).map((o) => Math.abs(o.x) + 2 * (o.w || 1));
    return Math.min(B.screen_half_mm || 600, Math.max(10, ...xs));
  }
  function plotGrating(g, P, frame, lay) {
    const O = (B.orders || []).filter((o) => !o.trapped && Math.abs(o.m) <= 6);
    if (!O.length) return;
    const ms = O.map((o) => o.m), m0 = Math.min(...ms), m1 = Math.max(...ms);
    const ymax = Math.max(1e-6, ...O.map((o) => 100 * Math.max(o.Ps, o.Pp, o.scalar))) * 1.12;
    const M = axes(g, P, [m0 - 0.6, m1 + 0.6], [0, ymax], t("order m"), B.light === "lamp" ? t("light in the order at 550 nm, %") : t("light in the order, %"), { xfmt: (x) => (Number.isInteger(Math.round(x * 1e6) / 1e6) ? fmt(x, ".0f") : "") });
    const bw = Math.min(14, (M.right - M.left) / (m1 - m0 + 1.2) / 3);
    for (const o of O) {
      const X = M.px(o.m);
      g.save(); g.fillStyle = "#1971c2"; g.fillRect(X - bw, M.py(100 * o.Ps), bw, M.bot - M.py(100 * o.Ps));
      g.fillStyle = "#e8590c"; g.fillRect(X, M.py(100 * o.Pp), bw, M.bot - M.py(100 * o.Pp)); g.restore();
      g.save(); g.strokeStyle = ink(); g.lineWidth = 2; line(g, [X - bw - 3, M.py(100 * o.scalar)], [X + bw + 3, M.py(100 * o.scalar)]); g.restore();
    }
    const lg = [[t("s light"), "#1971c2"], [t("p light"), "#e8590c"]];
    let x = M.left + 6;
    for (const [s, col] of lg) { g.save(); g.fillStyle = col; g.fillRect(x, M.top + 4, 9, 9); g.restore(); text(g, s, x + 12, M.top + 12, { size: 11 }); x += 20 + tw(g, s, 11); }
    g.save(); g.strokeStyle = ink(); g.lineWidth = 2; line(g, [x, M.top + 8], [x + 12, M.top + 8]); g.restore();
    text(g, t("thin-grating theory"), x + 15, M.top + 12, { size: 11 });
    lay.plot = [M.left, M.top, M.right, M.bot];
  }

  // --- film -------------------------------------------------------------------------------------------------------------
  function drawFilm(g, A, frame, lay) {
    const ds = B.d || [], rgb = B.rgb || [];
    const F = { x0: A.x0 + PAD + 30, x1: Math.min(A.x1 - PAD, A.x0 + PAD + 30 + 110), y0: A.y0 + 22, y1: A.y1 - 30 };
    const n = ds.length;
    if (!n) return;
    const dmax = ds[n - 1];
    for (let j = 0; j < n; j++) {
      const y0 = F.y0 + (F.y1 - F.y0) * j / n, y1 = F.y0 + (F.y1 - F.y0) * (j + 1) / n;
      g.save(); g.fillStyle = rgbs(rgb[j] || [0, 0, 0]); g.fillRect(F.x0, y0, F.x1 - F.x0, y1 - y0 + 0.6); g.restore();
    }
    g.save(); g.strokeStyle = "#868e96"; g.lineWidth = 4; g.strokeRect(F.x0 - 2, F.y0 - 2, F.x1 - F.x0 + 4, F.y1 - F.y0 + 4); g.restore();
    for (const d of [0, 500, 1000, 1500]) {
      const Y = F.y0 + (F.y1 - F.y0) * d / dmax;
      text(g, fmt(d, ".0f"), F.x0 - 6, Y, { color: muted(), align: "right", base: "middle", size: 10 });
    }
    const d = frame && frame.d != null ? frame.d : null;
    if (d != null) {
      const Y = F.y0 + (F.y1 - F.y0) * d / dmax;
      g.save(); g.strokeStyle = "#e03131"; g.lineWidth = 2; line(g, [F.x0 - 4, Y], [F.x1 + 12, Y]); g.restore();
      const sw = [F.x1 + 16, Math.min(Math.max(F.y0, Y - 14), F.y1 - 28)];
      if (frame.rgb) { g.save(); g.fillStyle = rgbs(frame.rgb); g.fillRect(sw[0], sw[1], 28, 28); g.strokeStyle = muted(); g.strokeRect(sw[0], sw[1], 28, 28); g.restore(); }
      text(g, `${fmt(d, ".0f")} ${t("nm")}`, sw[0], sw[1] + 42, { size: 11 });
      lay.mark = Y;
    }
    text(g, t("the film's colour at each thickness, nm"), A.x0 + PAD, A.y0 + 12, { color: muted(), size: 11 });
    lay.film = [F.x0, F.y0, F.x1, F.y1];
  }
  function plotFilm(g, P, frame, lay) {
    const d = frame && frame.d != null ? frame.d : null, f = d != null ? films.get(d) : null;
    const lam = B.lam || [];
    const M = axes(g, P, [lam[0] || 380, lam[lam.length - 1] || 780], [0, 100 * (B.R_max || 0.25) * 1.08], t("wavelength, nm"), t("reflectance R, %"));
    // the visible spectrum's colours along the axis (display only)
    if (f) poly(g, lam, Array.from(f, (v) => 100 * v), M, ink(), { width: 1.6 });
    lay.plot = [M.left, M.top, M.right, M.bot];
  }

  // --- polarisers -------------------------------------------------------------------------------------------------------
  function drawPolar(g, A, frame, lay) {
    const lamp = B.light !== "laser", c = lamp ? [255, 236, 200] : (B.rgb || [255, 0, 0]);
    const turning = kind === "turning", a = frame && frame.alpha != null ? frame.alpha : (frame && frame.meas ? frame.meas.alpha : 0);
    const glass = !turning && (B.setup === "brewster" || B.setup === "fifty");
    // a glass plate reflects the light: the bench's line runs higher, so the light can come in from below on the left
    const y = glass ? A.y0 + (A.y1 - A.y0) * 0.36 : (A.y0 + A.y1) / 2 + 6, x0 = A.x0 + PAD, x1 = A.x1 - PAD;
    const els = [];
    if (glass) els.push({ kind: "glass" });
    else if (turning || B.setup !== "analyser") els.push({ kind: "sheet", ang: 0, label: t("polariser") });
    if (turning ? frame && frame.beta != null : B.setup === "three") els.push({ kind: "sheet", ang: turning ? frame.beta : (B.middle || 45), label: t("middle") });
    els.push({ kind: "sheet", ang: a || 0, label: t("analyser") });
    const n = els.length, span = x1 - x0, r = Math.max(14, Math.min(34, span / (2 * (n + 2)), (A.y1 - A.y0) * 0.22));
    const xs = els.map((_, j) => x0 + span * (j + 1.2) / (n + 1.6));
    const after = frame && frame.rgb ? frame.rgb : c;
    const I = frame && frame.meas ? frame.meas.I : null;
    // the light: full before the first element; after the last its computed colour (the lamp) or the laser's colour
    g.save(); g.lineWidth = 5; g.strokeStyle = rgbs(c, 0.9);
    let src = [x0, y];
    if (glass) {
      // the plate at its computed angle of incidence θ: the light reflected along the bench to the analyser, so the
      // incoming light turns by 180° − 2θ; it comes in from below on the left as far as the box allows
      const th = (B.glass_deg || 0) * Math.PI / 180, dev = Math.PI - 2 * th;
      const len = Math.max(20, Math.min((xs[0] - x0) / Math.max(Math.cos(dev), 0.05), (A.y1 - 8 - y) / Math.max(Math.sin(dev), 0.05)));
      src = [xs[0] - len * Math.cos(dev), y + len * Math.sin(dev)];
      line(g, src, [xs[0], y]);
      // the drawn angle of incidence: between the incoming ray reversed and the plate's normal (the bisector)
      const di = [Math.cos(dev), -Math.sin(dev)], nn = [1 - di[0], -di[1]], nl = Math.hypot(nn[0], nn[1]);
      lay.glass = { deg: B.glass_deg, inc: Math.acos((-di[0] * nn[0] - di[1] * nn[1]) / nl) * 180 / Math.PI, normal: Math.atan2(nn[1], nn[0]) * 180 / Math.PI };
    } else line(g, [x0, y], [xs[0], y]);
    g.strokeStyle = rgbs(after, I == null ? 0.3 : Math.max(0.12, gam((I || 0) / 50))); line(g, [xs[n - 1], y], [x1 - 22, y]); g.restore();
    for (let j = 1; j < n; j++) { g.save(); g.lineWidth = 3; g.strokeStyle = rgbs(c, 0.45); line(g, [xs[j - 1], y], [xs[j], y]); g.restore(); }
    lay.sheets = [];
    for (const [j, e] of els.entries()) {
      const X = xs[j];
      if (e.kind === "glass") {
        g.save(); g.fillStyle = "rgba(77, 171, 247, 0.35)"; g.strokeStyle = muted();
        g.translate(X, y); g.rotate(lay.glass.normal * Math.PI / 180); g.fillRect(-4, -r, 8, 2 * r); g.strokeRect(-4, -r, 8, 2 * r); g.restore();
        text(g, t("glass at {a}°", { a: fmt(B.glass_deg || 0, ".1f") }), X, y - r - 6, { align: "center", size: 11, color: muted() });
      } else {
        g.save(); g.fillStyle = "rgba(73, 80, 87, 0.25)"; g.strokeStyle = ink(); g.beginPath(); g.arc(X, y, r, 0, 2 * Math.PI); g.fill(); g.stroke();
        const an = (e.ang || 0) * Math.PI / 180;
        g.strokeStyle = "#e8590c"; g.lineWidth = 2.5; line(g, [X - r * Math.sin(an), y - r * Math.cos(an)], [X + r * Math.sin(an), y + r * Math.cos(an)]);
        g.restore();
        text(g, `${e.label} ${fmt(((e.ang || 0) % 360 + 360) % 360, ".0f")}°`, X, y + r + 16, { align: "center", size: 11, color: muted() });
      }
      lay.sheets.push([X - r, y - r, X + r, y + r]);
    }
    // the meter
    g.save(); g.fillStyle = ink(); g.fillRect(x1 - 22, y - 12, 18, 24); g.restore();
    if (I != null) text(g, `${fmt(I, I < 0.1 ? ".4f" : ".2f")} %`, x1 - 2, y - 18, { align: "right", size: 12, bold: true });
    text(g, lamp ? t("the lamp's light") : t("the laser's light"), glass ? src[0] : x0, glass ? Math.min(src[1] + 14, A.y1 - 2) : y - 14, { color: muted(), size: 11 });
    lay.bench = [Math.min(x0, src[0]), y - r, x1, Math.max(y + r, src[1])];
  }
  function plotPolar(g, P, frame, lay) {
    const F = axis ? axis.frames : [], i = axis ? axis.i : -1;
    const pts = F.map((fr) => (fr.meta || fr).meas || {}).filter((m) => m.alpha != null && m.I != null);
    const ymax = Math.max(1e-6, (B.I_max || 0) * 100) * 1.1;
    const M = axes(g, P, [0, 360], [0, ymax], t("analyser α, °"), t("light meter, %"));
    const seen = pts.slice(0, Math.max(i, 0) + 1);
    g.save();
    seen.forEach((p, j) => { g.beginPath(); g.arc(M.px(p.alpha), M.py(p.I), j === i ? 4 : 2.4, 0, 2 * Math.PI); g.fillStyle = j === i ? "#e8590c" : "#1971c2"; g.fill(); });
    g.restore();
    lay.plot = [M.left, M.top, M.right, M.bot];
    cv.__curve = { n: seen.length, i };
  }
  function plotTurning(g, P, frame, lay) {
    const M = axes(g, P, [0, B.t_end || 24], [0, Math.max(1e-6, B.I_max || 30) * 1.08], t("t, s"), t("light meter, %"));
    poly(g, tr.t, tr.I, M, "#1971c2", { upto: tNow });
    g.save(); g.strokeStyle = muted(); g.setLineDash([3, 3]); line(g, [M.px(tNow), M.top], [M.px(tNow), M.bot]); g.restore();
    lay.plot = [M.left, M.top, M.right, M.bot];
  }

  // Watch lays its caption over the stage's bottom on a wide screen: the drawing keeps a band above it
  function captionRoom() {
    if (ctx.screen !== "watch") return 0;
    const cap = cv.closest(".dm-stage") && cv.closest(".dm-stage").querySelector(".dm-caption");
    if (!cap || getComputedStyle(cap).position !== "absolute") return 0;
    const cs = getComputedStyle(cap), fs = parseFloat(cs.fontSize) || 16, lh = parseFloat(cs.lineHeight) || 1.35 * fs;
    return (parseFloat(cs.bottom) || 0) + (parseFloat(cs.paddingTop) || 0) + (parseFloat(cs.paddingBottom) || 0) + (cv.clientWidth > 900 ? 3 : 4) * lh + 12;
  }
  function readoutsBottom() {
    const st = cv.closest(".dm-stage"), ro = st && st.querySelector(":scope > .dm-readouts");
    if (!ro || getComputedStyle(ro).position !== "absolute") return 0;
    const a = ro.getBoundingClientRect(), c = cv.getBoundingClientRect();
    return a.height > 0 ? Math.max(0, a.bottom - c.top + 6) : 0;
  }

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
    // wide: the bench on the left, the plot on the right; narrow: the bench above, the plot below
    const wide = W >= 700;
    let A, P;
    if (!on.plot) { A = { x0: 0, y0: 0, x1: W, y1: Hd }; P = null; }
    else if (wide) {
      const aw = Math.round(W * 0.56);
      A = { x0: 0, y0: 0, x1: aw, y1: Hd }; P = { x0: aw, y0: Math.min(readoutsBottom(), Hd * 0.45), x1: W, y1: Hd };
    } else {
      const ah = Math.round(Hd * 0.58);
      A = { x0: 0, y0: 0, x1: W, y1: ah }; P = { x0: 0, y0: ah, x1: W, y1: Hd };
    }
    lay.A = [A.x0, A.y0, A.x1, A.y1]; if (P) lay.P = [P.x0, P.y0, P.x1, P.y1];
    if (kind === "slits") { drawSlits(g, A, P, frame, lay); if (P) plotSlits(g, P, frame, lay); }
    else if (kind === "grating") { drawGrating(g, A, frame, lay); if (P) plotGrating(g, P, frame, lay); }
    else if (kind === "film") { drawFilm(g, A, frame, lay); if (P) plotFilm(g, P, frame, lay); }
    else if (kind === "polar") { drawPolar(g, A, frame, lay); if (P) plotPolar(g, P, frame, lay); }
    else if (kind === "turning") { drawPolar(g, A, frame, lay); if (P) plotTurning(g, P, frame, lay); }
  }

  return {
    center,
    quantSafe: QUANT_SAFE,
    overlays: OVERLAYS.map((o) => ({ ...o, label: t(o.label) })),
    setOverlay(id, v) { on[id] = !!v; if (ctx.requestRender) ctx.requestRender(); },
    setTraces() {},
    setAxis(a) { axis = a; if (ctx.requestRender) ctx.requestRender(); },
    reset,
    snapshot() { return { tr: tr.t.length }; },
    restore(k) { tr.t.length = tr.I.length = k.tr || 0; },
    onHeader(h) { reset(); header = h; B = h.bench || {}; kind = B.kind || "slits"; },
    onMessage(meta, blobs) {
      if (meta.type === "pattern" && blobs) pats.set(meta.L, { L: meta.L, half: meta.half_mm, w: meta.w_screen_mm, peak: meta.peak, seen: meta.seen_mm || [], x: Float64Array.from(blobs.x), I: Float64Array.from(blobs.I), y: Float64Array.from(blobs.y), Iy: Float64Array.from(blobs.Iy) });
      else if (meta.type === "strip" && blobs && blobs.rgb) strips.set(meta.L, { half: meta.half_mm, rgb: Uint8Array.from(blobs.rgb) });
      else if (meta.type === "film" && blobs && blobs.R) films.set(meta.d, Float64Array.from(blobs.R));
      else if (meta.type === "trace" && blobs && blobs.s) {
        const b = blobs.s;
        for (let j = 0; j + 1 < b.length; j += 2) { tr.t.push(b[j]); tr.I.push(b[j + 1]); }
      }
    },
    help() {
      return el("div", {}, el("p", {}, t("A grating's spot narrower than 2.5 pixels is drawn 2.5 pixels wide, so that it can be seen.")), el("p", {}, t("Everything drawn is the run's: the screen's light from the computed profiles (the brightest point at full brightness, on the screen's gamma), the orders at their computed angles and powers, the film's colours computed for each thickness, the sheets at their angles with the meter's computed reading.")),
        el("p", {}, t("On the axis screens each position of the slider is a computed thickness or angle; the plot shows the values computed up to the one shown, nothing between them.")));
    },
    render(frame, tt) { shown = frame; render(frame, tt); },
    get shown() { return shown; },
  };
}
