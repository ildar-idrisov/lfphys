// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// S35 view: refraction, total internal reflection, the light guide (design lfphys/sources/
// explore_AB3_2026-12-25_design.md Part A). Drawing only: every ray, its light and its colour are the run's (the message
// «light»: the traced rays of every position of an axis; the frame's own on the turning disc), every number is a reading
// of the run.
//  - A beam is what lies between the drawn rays that went the same way (the run numbers the ways); its opacity is its
//    share of the light on a logarithmic scale (1 → full, 0.2 % → faint), less where the beam has spread (the same light
//    over n times the first beam's width counts as 1/n of it); its colour is the wavelength's: a lamp's three drawn
//    wavelengths add up to white, so the colours the prism of the round face makes at the critical angle are seen.
//  - The disc («disc», «turntable»): the graduated scale turns with the block under a fixed light (the demonstration
//    disc), or the light goes round a fixed sheet (the exam's kit); a light that misses the centre is drawn where it
//    runs; on the scale, coloured, the stretch the refracted and the reflected light cover, a tick at each middle.
//    Beyond the critical angle: «no refracted ray»; what the round face sent back is named where it leaves, into the
//    block and out of it; the acrylic's name says that its absorption is left out («at most»). In Explore,
//    on a wide screen, both shares against the angle.
//  - «faces» (the plate, the prism), «paper» (the sheet, the outline, the drawn ray), «water» (the images by the rays
//    that enter two pupils; from under the water the window), «bar» and «flash» (the S-shaped bar; the flash draws each
//    ray up to the light's front), «fibre» (its first millimetres, to scale), «bend» (the turn unrolled, not to scale, and
//    the loss of the two limits for three launches with the measured point).
import { fmt, t } from "/static/js/i18n.js";
import { css, el, fresh2d } from "/static/js/ui.js";

// the drawn rays come packed (engine/kit.py Drawn.pack): nothing here needs a further quantisation
export const QUANT_SAFE = {};
// the overlays it can toggle (registry.view_declarations reads the ids)
export const OVERLAYS = [
  { id: "shares", label: "the light in each ray, %", default: true },
  { id: "critical", label: "the critical angle", default: false },
  { id: "lines", label: "the auxiliary lines", default: true },
  { id: "other", label: "the other limit, dashed", default: true },
];

const WATCH_BAND = 130;  // px under the view in Watch on a wide screen: the caption's place
const PHONE_H = 310;
let STYLE = false;
function addStyle() {
  if (STYLE) return;
  STYLE = true;
  document.head.append(el("style", {}, `
.s35-c { display: flex; flex-direction: column; flex: 1; min-height: 0; }
.s35-c .canvas-wrap { flex: 1; min-height: 0; }
@media (max-width: 999px) {
  .dm-stage:has(> .s35-c) { aspect-ratio: auto; max-height: none; }
  .dm-stage > div.s35-c { flex: none; min-height: 0; height: ${PHONE_H}px; }
  .dm-stage:has(> .s35-c) > .dm-readouts { position: static; border: 0; border-top: 1px solid var(--line); border-radius: 0;
    margin: 0; opacity: 1; font-size: 12.5px; line-height: 1.25; padding: 3px 10px; gap: 1px 8px; }
}`));
}

const DEG = Math.PI / 180, SENT_BACK = 3;  // engine/disc.py: the kind of a way whose light the round face sent back
const FACE = "#1b1f27", RIM = "#9aa3b2", PALE = "#dfe5ee", GLASS = "rgba(150, 195, 235, 0.20)", GLASS_EDGE = "#8fb4d6", WATER = "rgba(70, 140, 210, 0.22)";
const srgb = (x) => (x <= 0.0031308 ? 12.92 * x : 1.055 * Math.pow(x, 1 / 2.4) - 0.055);
const rgbCss = (c, a = 1) => `rgba(${Math.round(255 * srgb(Math.max(0, Math.min(1, c[0]))))}, ${Math.round(255 * srgb(Math.max(0, Math.min(1, c[1]))))}, ${Math.round(255 * srgb(Math.max(0, Math.min(1, c[2]))))}, ${a})`;
// a beam's opacity: the run sends its share of the light as a byte on a logarithmic scale (0: 0.1 %, 255: all of it);
// spread: how many times wider the beam is than the light that came
const opacity = (code, spread = 1) => 0.05 + 0.95 * (Math.max(0, code - 85 * Math.log10(Math.max(1, spread))) / 255);
// the width of a beam across its middle ray, px
function width(segs) {
  const m = segs[segs.length >> 1], len = Math.hypot(m[2] - m[0], m[3] - m[1]) || 1, n = [(m[1] - m[3]) / len, (m[2] - m[0]) / len];
  const c = segs.map((s) => (0.5 * (s[0] + s[2]) - m[0]) * n[0] + (0.5 * (s[1] + s[3]) - m[1]) * n[1]);
  return Math.max(...c) - Math.min(...c);
}

function hull(p) {  // the convex hull of screen points (Andrew's monotone chain)
  const a = p.slice().sort((u, v) => u[0] - v[0] || u[1] - v[1]);
  const half = (q) => {
    const h = [];
    for (const v of q) {
      while (h.length > 1 && (h[h.length - 1][0] - h[h.length - 2][0]) * (v[1] - h[h.length - 2][1]) - (h[h.length - 1][1] - h[h.length - 2][1]) * (v[0] - h[h.length - 2][0]) <= 0) h.pop();
      h.push(v);
    }
    h.pop();
    return h;
  };
  return [...half(a), ...half(a.reverse())];
}

export function createView(ctx) {
  addStyle();
  const cv = el("canvas", { class: "s35-canvas" });
  const wrap = el("div", { class: "canvas-wrap" }, cv);
  const center = el("div", { class: "s35-c" }, wrap);
  new ResizeObserver(() => ctx.requestRender && ctx.requestRender()).observe(cv);
  const on = Object.fromEntries(OVERLAYS.map((o) => [o.id, o.default]));
  let H = null, axis = null, msgs = [], last = null;
  const L = {};
  const muted = () => css("--muted") || "#69707a", ink = () => css("--ink") || "#1d2127";
  const pct = (v) => t("{p} %", { p: fmt(v, v >= 0.95 || v === 0 ? ".1f" : ".2f") });

  // --- text ------------------------------------------------------------------------------------------------------------
  function label(g, text, x, y, size = 11, back = null) {
    g.font = `${size}px sans-serif`;
    const w = g.measureText(text).width;
    if (back) { const f = g.fillStyle; g.fillStyle = back; g.fillRect(x - 2, y - size, w + 4, size + 4); g.fillStyle = f; }
    g.fillText(text, x, y);
    (L.labels = L.labels || []).push({ x, y: y - size, w, h: size + 3, text });
    return w;
  }
  // a label kept inside the box [x0, y0, w, h]; ax: 0 from x to the right, 0.5 centred on x, 1 to the left of x
  function put(g, text, x, y, box, size = 11, back = null, ax = 0) {
    g.font = `${size}px sans-serif`;
    const w = g.measureText(text).width;
    const X = Math.max(box[0] + 2, Math.min(box[0] + box[2] - w - 2, x - ax * w)), Y = Math.max(box[1] + size + 1, Math.min(box[1] + box[3] - 4, y));
    return label(g, text, X, Y, size, back);
  }
  // the same at the first of the places [x, y] where it covers no label (a scale's numbers aside); false when at none
  function putFree(g, text, places, box, size, back, ax) {
    g.font = `${size}px sans-serif`;
    const w = g.measureText(text).width;
    for (const [x, y] of places) {
      const X = Math.max(box[0] + 2, Math.min(box[0] + box[2] - w - 2, x - ax * w)), Y = Math.max(box[1] + size + 1, Math.min(box[1] + box[3] - 4, y)) - size;
      if ((L.labels || []).some((l) => !/^\d+$/.test(l.text) && X < l.x + l.w + 3 && l.x < X + w + 3 && Y < l.y + l.h + 1 && l.y < Y + size + 4)) continue;
      put(g, text, x, y, box, size, back, ax);
      return true;
    }
    return false;
  }
  const DARK = "rgba(20, 24, 31, 0.78)";
  // the name of a piece of acrylic: its source gives no absorption, so every light that went through it is an upper bound
  const noted = (name, acrylic, phone) => (!acrylic ? name : phone ? t("{name}; the light: at most (absorption left out)", { name }) :
    t("{name}; its absorption is left out: the light that went through it is at most as written", { name }));
  function dark(g, box) {  // the darkened room
    g.fillStyle = FACE; g.fillRect(...box);
  }
  function path(g, pts, X, Y, close = false) {
    g.beginPath();
    pts.forEach((p, i) => (i ? g.lineTo(X(p[0], p[1]), Y(p[0], p[1])) : g.moveTo(X(p[0], p[1]), Y(p[0], p[1]))));
    if (close) g.closePath();
  }
  function line(g, a, b, dash = null) { g.setLineDash(dash || []); g.beginPath(); g.moveTo(...a); g.lineTo(...b); g.stroke(); g.setLineDash([]); }

  // --- what the position does not change ---------------------------------------------------------------------------------
  // drawn once on a canvas of its own (a chart's curves, the rays of a whole turn) and copied from there while the data D,
  // the place, the theme and the key stay: a software renderer needs most of a second for the bend's rays alone.
  // paint(g): draws it; what it returns, and its labels, are kept with it
  const stills = {};
  function still(g, name, box, D, key, paint) {
    const dpr = g.getTransform().a, x = Math.floor(box[0] * dpr), y = Math.floor(box[1] * dpr);
    const id = [...box, dpr, key, css("--canvas"), css("--muted"), css("--line"), css("--accent")].join();
    let s = stills[name];
    if (!s || s.D !== D || s.id !== id) {
      const c = document.createElement("canvas"), q = c.getContext("2d"), kept = L.labels;
      c.width = Math.ceil((box[0] + box[2]) * dpr) - x; c.height = Math.ceil((box[1] + box[3]) * dpr) - y;
      q.setTransform(dpr, 0, 0, dpr, -x, -y); L.labels = [];
      s = stills[name] = { D, id, c, out: paint(q), labels: L.labels }; L.labels = kept;
    }
    g.drawImage(s.c, x / dpr, y / dpr, s.c.width / dpr, s.c.height / dpr);
    (L.labels = L.labels || []).push(...s.labels);
    return s.out;
  }

  // --- the light -------------------------------------------------------------------------------------------------------
  // the rays of one position (the packed segments first … last): beams between the rays of one way, X(u, v), Y(u, v) to
  // the screen; with «front» (mm of group path) only as far as the light has come; «fill» false: the rays alone (in the
  // S-shaped bar neighbouring rays meet a curved wall at different places: the light between them has no straight edge)
  function light(g, D, a, b, unit, colours, X, Y, { front = null, index = null, fill = true } = {}) {
    const q = D.xz;
    let n = 0, i = a, w0 = 0;
    g.save(); g.globalCompositeOperation = "lighter"; g.lineJoin = "round";
    while (i < b) {
      let j = i;
      const pts = [], segs = [];
      let code = 0;
      while (j < b && D.lam[j] === D.lam[i] && D.way[j] === D.way[i]) {
        let u0 = q[4 * j] * unit, v0 = q[4 * j + 1] * unit, u1 = q[4 * j + 2] * unit, v1 = q[4 * j + 3] * unit;
        let on_ = true;
        if (front !== null) {
          const run = (front - D.gp[j]) / index[D.med[j]], len = Math.hypot(u1 - u0, v1 - v0);
          if (run <= 0) on_ = false;
          else if (run < len) { u1 = u0 + ((u1 - u0) * run) / len; v1 = v0 + ((v1 - v0) * run) / len; }
        }
        if (on_) { const s = [X(u0, v0), Y(u0, v0), X(u1, v1), Y(u1, v1)]; segs.push(s); pts.push([s[0], s[1]], [s[2], s[3]]); code += D.share[j]; }
        j++;
      }
      if (segs.length) {
        if (!n && segs.length > 1) w0 = Math.max(2, width(segs));
        const c = colours[D.lam[i]] || colours[0], o = opacity(code / segs.length, fill && w0 && segs.length > 1 ? width(segs) / w0 : 1);
        g.fillStyle = rgbCss(c, o); g.strokeStyle = rgbCss(c, 0.6 * o); g.lineWidth = 1;
        if (!fill) {
          const f = code / segs.length / 255;  // alone, a ray shows its light by its width too
          g.lineWidth = 0.5 + 1.7 * f * f; g.strokeStyle = rgbCss(c, 0.1 + 0.9 * f * f); g.beginPath();
          for (const s of segs) { g.moveTo(s[0], s[1]); g.lineTo(s[2], s[3]); }
          g.stroke();
        } else if (segs.length > 1) { const h = hull(pts); g.beginPath(); h.forEach((p, k) => (k ? g.lineTo(...p) : g.moveTo(...p))); g.closePath(); g.fill(); }
        const m = segs[segs.length >> 1];
        g.beginPath(); g.moveTo(m[0], m[1]); g.lineTo(m[2], m[3]); g.stroke();
        if (!n) L.first = m;  // the first beam's middle ray: the light as it comes
        n += segs.length;
      }
      i = j;
    }
    g.restore();
    L.rays = (L.rays || 0) + n;
  }

  // --- the disc --------------------------------------------------------------------------------------------------------
  // the brightest beam that the round face sent back to the flat one (the run says of every way what light it is; out of the
  // block only what leaves through the flat face): where its middle ray crosses the scale (x, z), or null
  function sentBack(D, a, b, unit, rho, into) {
    let best = null;
    for (let i = a; i < b;) {
      const e = [], sent = D.kinds[D.way[i]] === SENT_BACK;
      let j = i, code = 0;
      for (; j < b && D.lam[j] === D.lam[i] && D.way[j] === D.way[i]; j++) { e.push([D.xz[4 * j + 2] * unit, D.xz[4 * j + 3] * unit]); code += D.share[j]; }
      i = j; code /= e.length;
      const m = e[e.length >> 1];
      if (!sent || Math.hypot(...m) < 0.95 * rho || (!into && m[1] > -1)) continue;
      if (!best || code > best.code) best = { code, at: m };
    }
    return best && best.at;
  }
  // s: {alpha, way, flip, on, spots (2 × 7: the refracted and the reflected light's lo, mid, hi, share, r, g, b), D, a, b}
  function drawDisc(g, box, s) {
    const b = H.bench, [x0, y0, w, h] = box, phone = w < 600;
    const chart = b.chart && w - 0.95 * h > 250;
    const cw = chart ? w - Math.min(w - 250, 1.1 * h) : 0, dw = w - cw;
    const pad = 33, R = Math.max(40, Math.min(dw, h) / 2 - pad), cx = x0 + dw / 2, cy = y0 + h / 2, k = R / b.rho;
    const into = s.way === "into", phi = b.turns ? s.alpha * DEG : 0;
    // the normal's direction into the block (ez) on the screen, y up; while the block is turned round, in between
    let az = into ? phi : phi + Math.PI;
    if (s.flip > 0 && s.flip < 1) az = 60 * DEG + s.flip * 140 * DEG;
    const ez = [Math.cos(az), Math.sin(az)], ex = [Math.sin(phi), -Math.cos(phi)];
    const X = (x, z) => cx + k * (x * ex[0] + z * ez[0]), Y = (x, z) => cy - k * (x * ex[1] + z * ez[1]);
    const rim = (deg, side, r) => [Math.sin(deg * DEG) * r, side * Math.cos(deg * DEG) * r];  // (x, z) on the scale
    dark(g, [x0, y0, dw, h]);
    g.fillStyle = "#232833"; g.strokeStyle = RIM; g.beginPath(); g.arc(cx, cy, R, 0, 2 * Math.PI); g.fill(); g.stroke();
    const ticks = new Path2D();  // one path: 360 single strokes cost a software renderer a tenth of a second
    for (let d = 0; d < 360; d++) {
      const len = d % 10 === 0 ? 9 : d % 5 === 0 ? 6 : 3;
      if (R < 100 && d % 5) continue;
      const p = [Math.sin(d * DEG), Math.cos(d * DEG)], r0 = b.rho, r1 = b.rho - len / k;
      ticks.moveTo(X(p[0] * r0, p[1] * r0), Y(p[0] * r0, p[1] * r0)); ticks.lineTo(X(p[0] * r1, p[1] * r1), Y(p[0] * r1, p[1] * r1));
      if (d % (R < 130 ? 30 : 10) === 0) {
        const v = d <= 90 ? d : d <= 180 ? 180 - d : d <= 270 ? d - 180 : 360 - d, r2 = b.rho + 12 / k, tx = fmt(v, "d");
        g.fillStyle = PALE; g.font = "10px sans-serif";
        label(g, tx, X(p[0] * r2, p[1] * r2) - g.measureText(tx).width / 2, Y(p[0] * r2, p[1] * r2) + 3.5, 10);
      }
    }
    g.stroke(ticks);
    // the normal and the flat face's line
    g.strokeStyle = "#7b8597";
    line(g, [X(0, -b.rho), Y(0, -b.rho)], [X(0, b.rho), Y(0, b.rho)], [5, 5]);
    // the block
    const half = (r) => { const p = []; for (let a = -90; a <= 90; a += 3) p.push(rim(a, 1, r)); return p; };
    path(g, half(b.R + b.wall), X, Y, true); g.fillStyle = b.wall ? "rgba(190, 200, 215, 0.25)" : GLASS; g.fill();
    g.strokeStyle = GLASS_EDGE; g.stroke();
    if (b.wall) { const p = half(b.R).map(([x, z]) => [x, Math.max(z, b.wall)]); path(g, p, X, Y, true); g.fillStyle = WATER; g.fill(); }
    // the light
    if (s.on && s.D) light(g, s.D, s.a, s.b, b.unit, b.colours, X, Y);
    // the lamp: a box outside the scale, on the line the light is set along
    const d0 = into ? [Math.sin(s.alpha * DEG), Math.cos(s.alpha * DEG)] : [Math.sin(s.alpha * DEG), -Math.cos(s.alpha * DEG)];
    const src = [b.off - d0[0] * b.rho, -d0[1] * b.rho], sx = X(...src), sy = Y(...src), dir = Math.atan2(Y(src[0] + d0[0], src[1] + d0[1]) - sy, X(src[0] + d0[0], src[1] + d0[1]) - sx);
    g.save(); g.translate(sx, sy); g.rotate(dir);
    if (s.on) { g.strokeStyle = rgbCss(b.colours.reduce((p, q) => p.map((v, j) => v + q[j])), 0.55); g.lineWidth = 2; line(g, [-19, 0], [0, 0]); g.lineWidth = 1; }
    g.fillStyle = s.on ? "#c9a227" : "#5a6070"; g.fillRect(-32, -6, 13, 12); g.restore();
    L.lamp = [sx, sy];
    // what the refracted and the reflected light cover on the scale
    const side = { 0: into ? 1 : -1, 1: into ? -1 : 1 }, at = {};
    for (const q of [0, 1]) {
      const v = s.on && s.spots ? Array.from(s.spots.subarray(7 * q, 7 * q + 7)) : [NaN];
      if (!Number.isFinite(v[1])) continue;
      const lo = Math.min(v[0], v[2]), hi = Math.max(v[0], v[2]), n = Math.max(2, Math.ceil(hi - lo) + 1), arc = [];
      for (let i = 0; i <= n; i++) arc.push(rim(lo + ((hi - lo) * i) / n, side[q], b.rho));
      g.lineWidth = 5; g.strokeStyle = rgbCss([v[4], v[5], v[6]]); path(g, arc, X, Y); g.stroke();
      g.lineWidth = 2; g.strokeStyle = "#fff";
      const m0 = rim(v[1], side[q], b.rho - 7 / k), m1 = rim(v[1], side[q], b.rho + 7 / k);
      line(g, [X(...m0), Y(...m0)], [X(...m1), Y(...m1)]); g.lineWidth = 1;
      at[q] = { mid: v[1], share: v[3], half: 0.5 * (hi - lo) * DEG };
      (L.at = L.at || {})[q] = [X(...rim(v[1], side[q], b.rho)), Y(...rim(v[1], side[q], b.rho))];
    }
    L.spots = [at[0] ? at[0].mid : null, at[1] ? at[1].mid : null];
    const zone = [x0, y0, dw, h];
    // the critical angle's mark: on the block's side of the normal, both ways
    if (on.critical && b.critical && b.chart) {
      g.strokeStyle = "#ffd43b";
      for (const u of [-1, 1]) { const p = rim(u * b.critical, 1, b.rho); line(g, [X(0, 0), Y(0, 0)], [X(...p), Y(...p)], [2, 4]); }
      const p = rim(-b.critical, 1, 0.62 * b.rho);
      g.fillStyle = "#ffd43b"; put(g, t("critical angle {c}°", { c: fmt(b.critical, ".1f") }), X(...p), Y(...p), zone, 11, DARK, 0.5);
    }
    // the shares beside the rays
    if (s.on && on.shares) {
      for (const q of [0, 1]) {
        if (!at[q]) continue;
        // beside the ray, clear of the light it covers: the refracted share towards the normal, the reflected one away
        // from it (the light that comes is on the normal's other side)
        const u = at[q].mid, r = 0.74 * b.rho, p = rim(u, side[q], r), o = rim(u + (u >= 0 ? 9 : -9) * (q ? 1 : -1), side[q], r), tx = pct(100 * at[q].share);
        g.font = "12px sans-serif";
        const e = [X(...o) - X(...p), Y(...o) - Y(...p)], len = Math.hypot(...e), off = (Math.abs(e[0]) * g.measureText(tx).width * 0.5 + Math.abs(e[1]) * 8) / len + 6 + at[q].half * r * k;
        g.fillStyle = PALE; put(g, tx, X(...p) + (off * e[0]) / len, Y(...p) + (off * e[1]) / len + 4, zone, 12, DARK, 0.5);
      }
    }
    if (s.on && !at[0]) {
      const p = rim(s.alpha < 0 ? -50 : 50, side[0], 0.6 * b.rho);  // on the side where it would be
      g.fillStyle = "#ffd43b"; put(g, t("no refracted ray"), X(...p), Y(...p) + 4, zone, 12, DARK, 0.5); L.gone = true;
    }
    // what the round face sent back is no reflected and no refracted ray: said where it is drawn, faint and spread
    const back = s.on && s.D && (on.shares || !at[0]) ? sentBack(s.D, s.a, s.b, b.unit, b.rho, into) : null;
    if (back) {
      const p = (f) => [X(f * back[0], f * back[1]), Y(f * back[0], f * back[1])], [q, r] = [p(0.72), p(0.5)];
      g.fillStyle = PALE;
      if (putFree(g, t("sent back by the round face"), [[q[0], q[1] + 14], [q[0], q[1] - 8], [r[0], r[1] + 14], [r[0], r[1] - 8]], zone, 10, DARK, 0.5)) L.back = p(1);
    }
    g.fillStyle = PALE;
    put(g, noted(phone ? t(b.name) : t("{block}; the scale's radius {r} mm", { block: t(b.name), r: fmt(b.rho, "d") }), b.medium === "acrylic", phone), x0 + 4, y0 + h - 5, zone, 10, DARK);
    L.disc = [cx - R, cy - R, 2 * R, 2 * R]; L.map = { cx, cy, k, ex, ez };
    if (chart) sharesChart(g, [x0 + dw, y0, cw, h], s.alpha);
  }
  // Explore on a wide screen: the refracted and the reflected light against the angle of incidence
  function sharesChart(g, box, alpha) {
    const D = msgs[0];
    if (!D || !D.spots || !axis) return;
    const xs = axis.frames.map((f) => f.meta.meas.alpha), v = (q) => xs.map((_, i) => 100 * (Number.isFinite(D.spots[14 * i + 7 * q + 3]) ? D.spots[14 * i + 7 * q + 3] : 0));
    const P = still(g, "shares", box, D, xs.length, (q) => {
      const p = plot(q, box, { x: [0, 90], y: [0, 100], xt: [0, 30, 60, 90], yt: [0, 50, 100], xl: t("angle of incidence, °"), yl: t("light, % of the light sent") });
      p.curve(xs, v(0), css("--accent") || "#1c6dd0", 2); p.curve(xs, v(1), css("--warn") || "#e67700", 2);
      return p;
    });
    P.cursor(alpha, g);
    const right = H.bench.way === "out", x = right ? box[0] + box[2] - 14 : P.X(0) + 6, back = css("--canvas") || "#fff";  // clear of both curves
    g.fillStyle = css("--accent") || "#1c6dd0"; put(g, t("refracted light"), x, P.Y(62), box, 11, back, right ? 1 : 0);
    g.fillStyle = css("--warn") || "#e67700"; put(g, t("reflected light"), x, P.Y(62) + 17, box, 11, back, right ? 1 : 0);
    L.chart = box;
  }

  // --- a small chart ---------------------------------------------------------------------------------------------------
  function plot(g, box, o) {
    const [x0, y0, w, h] = box, l = x0 + 40, r = x0 + w - 12, top = y0 + (o.top || 24), bot = y0 + h - 34;
    const X = (v) => l + ((v - o.x[0]) / (o.x[1] - o.x[0])) * (r - l), Y = (v) => bot - ((v - o.y[0]) / (o.y[1] - o.y[0])) * (bot - top);
    g.lineWidth = 1; g.strokeStyle = css("--line") || "#ddd"; g.fillStyle = muted();
    for (const v of o.yt) { line(g, [l, Y(v)], [r, Y(v)]); const s = fmt(v, o.yf || "d"); g.font = "10px sans-serif"; label(g, s, l - 5 - g.measureText(s).width, Y(v) + 3.5, 10); }
    for (const v of o.xt) { line(g, [X(v), bot], [X(v), bot + 4]); const s = fmt(v, "d"); g.font = "10px sans-serif"; label(g, s, X(v) - g.measureText(s).width / 2, bot + 15, 10); }
    put(g, o.yl, x0 + 4, y0 + 13, box, 11);
    put(g, o.xl, r, bot + 29, box, 11, null, 1);
    return {
      X, Y, box: [l, top, r - l, bot - top],
      curve(xs, ys, colour, width = 1.5, dash = null) {
        g.save(); g.beginPath(); g.rect(l - 1, top - 1, r - l + 2, bot - top + 2); g.clip();
        g.strokeStyle = colour; g.lineWidth = width; g.setLineDash(dash || []); g.beginPath();
        let pen = false;
        xs.forEach((x, i) => { if (!Number.isFinite(ys[i])) { pen = false; return; } if (pen) g.lineTo(X(x), Y(ys[i])); else g.moveTo(X(x), Y(ys[i])); pen = true; });
        g.stroke(); g.restore();
      },
      cursor(x, q = g) { q.strokeStyle = muted(); line(q, [X(x), top], [X(x), bot], [3, 3]); },
    };
  }

  // --- the plate and the prism -------------------------------------------------------------------------------------------
  // where the drawn ray that ends at (u, v) leaves the box, and its direction there, px
  function edge(D, i, u, v, X, Y, box) {
    const U = H.bench.unit, q = D.xz;
    let p = [X(u, v), Y(u, v)], from = p, best = 1e9;
    for (let j = D.first[i]; j < D.first[i + 1]; j++) {
      const d = Math.hypot(q[4 * j + 2] * U - u, q[4 * j + 3] * U - v);
      if (d < best) { best = d; from = [X(q[4 * j] * U, q[4 * j + 1] * U), Y(q[4 * j] * U, q[4 * j + 1] * U)]; }
    }
    const d = [p[0] - from[0], p[1] - from[1]], len = Math.hypot(...d) || 1;
    let s = 1;
    for (const c of [0, 1]) {
      const lo = box[c], hi = box[c] + box[c + 2];
      if (p[c] < lo) s = Math.min(s, (lo - from[c]) / d[c]); else if (p[c] > hi) s = Math.min(s, (hi - from[c]) / d[c]);
    }
    return [from[0] + s * d[0], from[1] + s * d[1], d[0] / len, d[1] / len];
  }
  function drawFaces(g, box, D, i, m) {
    const b = H.bench;
    dark(g, box);
    if (!D) return;
    const plate = b.piece === "plate";
    // what must be seen: (u to the right, v): the plate's normal to the right, the prism's beam to the right
    const lim = plate ? [-58, b.t + 62, -66, 52] : b.piece === "turn" ? [-42, 78, -74, 62] : [-44, 66, -46, 52];
    const k = Math.min((box[2] - 8) / (lim[1] - lim[0]), (box[3] - 8) / (lim[3] - lim[2]));
    const ox = box[0] + box[2] / 2 - (k * (lim[0] + lim[1])) / 2, oy = box[1] + box[3] / 2 + (k * (lim[2] + lim[3])) / 2;
    const U = (u) => ox + k * u, V = (v) => oy - k * v;
    const X = plate ? (x, z) => U(z) : (u) => U(u), Y = plate ? (x) => V(-x) : (u, v) => V(v);
    g.save(); g.beginPath(); g.rect(...box); g.clip();
    let body;
    if (plate) body = [[-b.long / 2, 0], [b.long / 2, 0], [b.long / 2, b.t], [-b.long / 2, b.t]];
    else {
      const p = -b.phi[i] * DEG, c = Math.cos(p), s = Math.sin(p);
      body = b.corners.map(([z, y]) => [c * z - s * y, s * z + c * y]);
    }
    if (!plate && b.behind === "water") {
      // the water: all that lies beyond the long face («turn») or, the long face in the air, beyond its plane («back»)
      const [p, q, c] = [body[1], body[2], body[0]], len = Math.hypot(q[0] - p[0], q[1] - p[1]), d = [(q[0] - p[0]) / len, (q[1] - p[1]) / len];
      const s = Math.sign(d[1] * (c[0] - p[0]) - d[0] * (c[1] - p[1])) * (b.piece === "turn" ? -1 : 1), at = (u, v) => [p[0] + u * d[0] + s * v * d[1], p[1] + u * d[1] - s * v * d[0]];
      path(g, [at(-300, 0), at(300, 0), at(300, 300), at(-300, 300)], X, Y, true); g.fillStyle = WATER; g.fill();
      L.wet = [X(...at(len / 2, 20)), Y(...at(len / 2, 20))];
      path(g, body, X, Y, true); g.fillStyle = FACE; g.fill();
    }
    L.body = body.map((q) => [X(...q), Y(...q)]);
    path(g, body, X, Y, true); g.fillStyle = GLASS; g.fill(); g.strokeStyle = GLASS_EDGE; g.lineWidth = 1.2; g.stroke(); g.lineWidth = 1;
    if (plate) {  // the matt sides
      g.strokeStyle = "#6b7280"; g.lineWidth = 3;
      for (const x of [-b.long / 2, b.long / 2]) line(g, [X(x, 0), Y(x, 0)], [X(x, b.t), Y(x, b.t)]);
      g.lineWidth = 1; g.strokeStyle = "#7b8597"; line(g, [X(b.x0, -40), Y(b.x0, -40)], [X(b.x0, b.t), Y(b.x0, b.t)], [5, 5]);
    }
    light(g, D, D.first[i], D.first[i + 1], b.unit, b.colours, X, Y);
    if (plate && m && m.shift !== null) {  // the incident ray's line carried on, and the shift across
      const a = m.turn * DEG, d = [Math.sin(a), Math.cos(a)], C = [b.x0, 0];
      // across the two rays behind the plate, as far from it as the picture lets see it, never before the ray leaves it
      const out = b.t * (Math.tan(Math.asin(d[0] / b.n)) * d[0] + d[1]) + 4, room = ((box[1] + box[3] - 34 - oy) / k - b.x0) / Math.max(1e-9, d[0]);
      const far = Math.max(out, Math.min(b.t / Math.max(0.3, d[1]) + 34, room));
      const q = [C[0] + far * d[0], C[1] + far * d[1]], e = [C[0] + (far + 14) * d[0], C[1] + (far + 14) * d[1]], o = [q[0] - m.shift * d[1], q[1] + m.shift * d[0]];
      g.strokeStyle = "#ffd43b"; line(g, [X(...C), Y(...C)], [X(...e), Y(...e)], [4, 5]);
      if (m.shift > 0.4) { line(g, [X(...q), Y(...q)], [X(...o), Y(...o)]); g.fillStyle = "#ffd43b"; put(g, t("shift {d} mm", { d: fmt(m.shift, ".1f") }), X(...q) - 7, Y(...q) + 4, [box[0], box[1], box[2], box[3] - 16], 11, DARK, 1); }
      L.shift = [X(...q), Y(...q), X(...o), Y(...o)];
    }
    g.restore();
    const zone = [box[0], box[1], box[2], box[3] - 16];  // above the name's line
    if (on.shares && D.tags) {
      for (let j = 0; j < D.tags.length / 4; j++) {
        if (D.tags[4 * j] !== i) continue;
        const u = D.tags[4 * j + 1], v = D.tags[4 * j + 2], px = X(u, v), py = Y(u, v);
        (L.leaves = L.leaves || []).push([px, py, D.tags[4 * j + 3]]);
        if (D.tags[4 * j + 3] < 1) continue;
        // beside the ray where it leaves the drawing; an arrow on what goes back along the light that came
        const q = edge(D, i, u, v, X, Y, box), s = L.first, tx = pct(D.tags[4 * j + 3]);
        const back = s && Math.abs((q[0] - s[0]) * (s[3] - s[1]) - (q[1] - s[1]) * (s[2] - s[0])) / Math.hypot(s[2] - s[0], s[3] - s[1]) < 6 && (q[2] * (s[2] - s[0]) + q[3] * (s[3] - s[1])) < 0;
        const e = [q[3], -q[2]], up = e[1] > 0 ? -1 : 1, off = 7 + 7 * Math.abs(e[1]);  // to the ray's upper side
        g.font = "11px sans-serif";
        const text = back ? `← ${tx}` : tx, wide = g.measureText(text).width;
        // on the ray's other side, or nearer the glass, where a label already stands
        for (const [side, along] of [[up, 10], [-up, 10], [up, 60], [-up, 60]]) {
          const x = q[0] + side * e[0] * off - along * q[2], y = q[1] + side * e[1] * off + 4 - along * q[3], ax = side * e[0] > 0.3 ? 0 : side * e[0] < -0.3 ? 1 : 0.5;
          const X0 = Math.max(zone[0] + 2, Math.min(zone[0] + zone[2] - wide - 2, x - ax * wide)), Y0 = Math.max(zone[1] + 12, Math.min(zone[1] + zone[3] - 4, y)) - 11;
          if (along === 60 && side === -up || !L.labels || !L.labels.some((l) => X0 < l.x + l.w + 3 && l.x < X0 + wide + 3 && Y0 < l.y + l.h + 1 && l.y < Y0 + 15)) {
            g.fillStyle = PALE; put(g, text, x, y, zone, 11, DARK, ax); break;
          }
        }
      }
    }
    g.fillStyle = PALE;
    put(g, noted(plate ? t("{name}, {t} mm between the faces", { name: t(b.name), t: fmt(b.t, "d") }) : b.behind === "water" ? t("{name}; water behind it", { name: t(b.name) }) : t(b.name), b.material === "acrylic", box[2] < 600), box[0] + 4, box[1] + box[3] - 5, box, 10, DARK);
    L.bench = box; L.map = { ox, oy, k };
  }

  // --- the block on a sheet of paper --------------------------------------------------------------------------------------
  function drawPaper(g, box, D, i, m) {
    const b = H.bench, sheet = "#fbfaf4", pen = "#30343b";
    g.fillStyle = sheet; g.fillRect(...box);
    if (!D) return;
    const p = (j) => [D.lines[12 * i + 2 * j], D.lines[12 * i + 2 * j + 1]];
    const lim = [-52, 0.8 * b.t + 50, -48, b.t + 46];
    const k = Math.min((box[2] - 8) / (lim[1] - lim[0]), (box[3] - 8) / (lim[3] - lim[2]));
    const ox = box[0] + box[2] / 2 - (k * (lim[0] + lim[1])) / 2, oy = box[1] + box[3] / 2 - (k * (lim[2] + lim[3])) / 2;
    const X = (x) => ox + k * x, Y = (x, z) => oy + k * z, P = (q) => [X(...q), Y(...q)];
    g.save(); g.beginPath(); g.rect(...box); g.clip();
    const left = -24, right = b.long - 24, a = b.turn * DEG;
    const at = (x, z) => [x * Math.cos(a) + z * Math.sin(a), b.moved - x * Math.sin(a) + z * Math.cos(a)];
    // the block where it stood, faint, and its outline on the paper
    path(g, [at(left, 0), at(right, 0), at(right, b.t), at(left, b.t)], X, Y, true); g.fillStyle = "rgba(90, 150, 200, 0.18)"; g.fill();
    g.strokeStyle = "rgba(90, 150, 200, 0.6)"; g.stroke();
    path(g, [[left, -b.gap], [right, -b.gap], [right, b.t + b.gap], [left, b.t + b.gap]], X, Y, true); g.strokeStyle = pen; g.lineWidth = 1.4; g.stroke(); g.lineWidth = 1;
    const E = p(1), O = p(4), gam = Math.atan2(O[0] - E[0], O[1] - E[1]), al = m ? m.alpha * DEG : 0, c = b.circle;
    g.strokeStyle = "#8a8f98"; line(g, P([E[0], E[1] - c - 5]), P([E[0], E[1] + c + 5]), [5, 4]);  // the normal
    if (on.lines) { g.strokeStyle = "#a9a28d"; g.beginPath(); g.arc(...P(E), c * k, 0, 2 * Math.PI); g.stroke(); }  // the circle
    // the true ray in the block, the ray outside, the drawn ray
    g.strokeStyle = rgbCss(b.colour, 0.9); g.lineWidth = 3; line(g, P(p(0)), P(p(2))); line(g, P(p(3)), P(p(5)));
    g.lineWidth = 1.5; line(g, P(p(2)), P(p(3)), [2, 4]);
    g.strokeStyle = pen; g.lineWidth = 1.4; line(g, P(E), P(O));
    const Q = [E[0] + c * Math.sin(gam), E[1] + c * Math.cos(gam)], I = [E[0] - c * Math.sin(al), E[1] - c * Math.cos(al)];
    if (on.lines) {
      if (Math.hypot(O[0] - E[0], O[1] - E[1]) < c) { g.lineWidth = 0.8; line(g, P(O), P(Q), [3, 3]); }
      g.lineWidth = 1.6; g.strokeStyle = "#c2410c"; line(g, P(I), P([E[0], I[1]])); line(g, P(Q), P([E[0], Q[1]]));
    }
    g.lineWidth = 1;
    g.strokeStyle = pen;
    g.beginPath(); g.arc(...P(E), 20, -Math.PI / 2 - al, -Math.PI / 2); g.stroke();
    g.beginPath(); g.arc(...P(E), 24, Math.PI / 2 - gam, Math.PI / 2); g.stroke();
    g.restore();
    g.fillStyle = "#c2410c";
    if (m && on.lines) {
      put(g, t("{d} mm", { d: fmt(m.chord_in, ".1f") }), (P(I)[0] + P(E)[0]) / 2, P(I)[1] - 5, box, 11, null, 0.5);
      put(g, t("{d} mm", { d: fmt(m.chord_out, ".1f") }), (P(Q)[0] + P(E)[0]) / 2, P(Q)[1] + 14, box, 11, null, 0.5);
    }
    if (m) {
      g.fillStyle = pen; put(g, t("α {a}°", { a: fmt(m.alpha, ".0f") }), P(E)[0] - 5, P(E)[1] - 27, box, 11, sheet, al > 0.35 ? 0 : 1);
      put(g, t("γ {a}°", { a: fmt(m.gamma, ".1f") }), P(E)[0] - 6, P(E)[1] + 38, box, 11, null, 1);
    }
    L.paper = { E: P(E), O: P(O), Q: P(Q), I: P(I), In: P(p(2)), Out: P(p(3)) };
    g.fillStyle = "#5f6570"; put(g, t("black: drawn with the pencil; orange: the light; blue: the block"), box[0] + 4, box[1] + box[3] - 5, box, 10, sheet);
    L.bench = box; L.map = { ox, oy, k };
  }

  // --- looking into water and glass ------------------------------------------------------------------------------------------
  function eye(g, x, y, a) { g.save(); g.translate(x, y); g.rotate(a); g.fillStyle = "#fff"; g.strokeStyle = "#222"; g.beginPath(); g.ellipse(0, 0, 9, 5.5, 0, 0, 2 * Math.PI); g.fill(); g.stroke(); g.fillStyle = "#234"; g.beginPath(); g.arc(3, 0, 3, 0, 2 * Math.PI); g.fill(); g.restore(); }
  function drawWater(g, box, D, i, m) {
    const b = H.bench, below = b.place === "below", d = b.depth;
    g.fillStyle = "#dcebf5"; g.fillRect(...box);
    if (!D || !m) return;
    const lim = below ? [-1.9 * d, 2.9 * d, -1.9 * d, 1.1 * d] : [-0.5 * d, 1.75 * d, -1.16 * d, 0.78 * d];
    const k = Math.min(box[2] / (lim[1] - lim[0]), box[3] / (lim[3] - lim[2]));
    const ox = box[0] + box[2] / 2 - (k * (lim[0] + lim[1])) / 2, oy = box[1] + box[3] / 2 + (k * (lim[2] + lim[3])) / 2;
    const X = (x) => ox + k * x, Y = (x, z) => oy - k * z, P = (x, z) => [X(x), Y(x, z)], th = m.view * DEG;
    g.save(); g.beginPath(); g.rect(...box); g.clip();
    const s0 = Y(0, 0), W = [box[0], box[0] + box[2]];
    if (b.place === "glass") {
      g.fillStyle = "#c7dcea"; g.fillRect(X(-0.35 * d), s0, k * 1.9 * d, k * d); g.strokeStyle = "#6b8fb0"; g.strokeRect(X(-0.35 * d), s0, k * 1.9 * d, k * d);
      g.fillStyle = "#e9e4d4"; g.fillRect(W[0], Y(0, -d), box[2], box[1] + box[3] - Y(0, -d));
    } else {
      const gr = g.createLinearGradient(0, s0, 0, box[1] + box[3]); gr.addColorStop(0, "#8fc1e3"); gr.addColorStop(1, "#4d88b5"); g.fillStyle = gr; g.fillRect(W[0], s0, box[2], box[1] + box[3] - s0);
      g.strokeStyle = "#2f6b98"; line(g, [W[0], s0], [W[1], s0]);
    }
    const ray = "#b45309";
    if (below) {
      const w = b.window;
      if (on.lines) {
        path(g, [[0, -d], [-w, 0], [w, 0]], X, Y, true); g.fillStyle = "rgba(255, 250, 215, 0.45)"; g.fill();
        g.strokeStyle = "#fff"; g.lineWidth = 4; line(g, P(-w, 0), P(w, 0)); g.lineWidth = 1;
      }
      const ex = D.exit[i], sh = D.share[i], o = D.out[i] * DEG, far = 3 * d;
      g.strokeStyle = ray; g.lineWidth = 2; line(g, P(0, -d), P(ex, 0));
      if (Number.isFinite(o)) { g.globalAlpha = 0.25 + 0.75 * sh; line(g, P(ex, 0), P(ex + far * Math.sin(o), far * Math.cos(o))); g.globalAlpha = 1; }
      if (sh < 0.999) { g.globalAlpha = 0.15 + 0.85 * (1 - sh); line(g, P(ex, 0), P(ex + far * Math.sin(th), -far * Math.cos(th))); g.globalAlpha = 1; }
      g.lineWidth = 1; eye(g, ...P(0, -d), -Math.PI / 2 + th);
    } else {
      const u = (j) => [D.up[2 * i], -D.up[2 * i + 1]][j], far = 1.4 * d, x0 = D.exit[i];
      g.strokeStyle = ray; g.lineWidth = 1.6;
      for (const j of [0, 1]) { const x = D.exits[2 * i + j], s = D.slopes[2 * i + j]; line(g, P(0, -d), P(x, 0)); line(g, P(x, 0), P(x + s * far, far)); if (on.lines) { g.globalAlpha = 0.7; line(g, P(x, 0), P(u(0), u(1)), [4, 4]); g.globalAlpha = 1; } }
      if (on.lines) { g.strokeStyle = "#1d4ed8"; line(g, P(x0, 0), P(0, -D.side[i]), [2, 4]); }
      g.lineWidth = 1;
      g.fillStyle = "#111"; g.beginPath(); g.arc(...P(0, -d), 5, 0, 2 * Math.PI); g.fill();
      g.fillStyle = "#1d4ed8"; g.beginPath(); g.arc(...P(0, -D.side[i]), 5, 0, 2 * Math.PI); g.fill();
      g.fillStyle = ray; g.beginPath(); g.arc(...P(u(0), u(1)), 5, 0, 2 * Math.PI); g.fill();
      // the eye, much farther than drawn: near the picture's edge, never beyond it
      const reach = Math.min(0.6 * d / Math.max(Math.cos(th), 0.6), ((box[0] + box[2] - 14 - ox) / k - x0) / Math.max(1e-9, Math.sin(th))), e = [x0 + reach * Math.sin(th), reach * Math.cos(th)];
      eye(g, ...P(...e), Math.PI / 2 + th);
      L.images = { point: P(0, -d), side: P(0, -D.side[i]), up: P(u(0), u(1)), exit: P(x0, 0), eye: P(...e) };
    }
    g.restore();
    g.fillStyle = "#1f2937"; const pale = "rgba(255, 255, 255, 0.72)";
    if (below) {
      if (on.lines) put(g, t("the window: {c}° each side", { c: fmt(b.critical, ".1f") }), X(0), s0 - 10, box, 11, pale, 0.5);
      put(g, m.other === null ? t("the surface is a mirror here") : t("{p} of the light goes through", { p: pct(m.P_out) }), X(D.exit[i]) + 8, s0 - 28, box, 11, pale);
    } else {
      const u = [D.up[2 * i], -D.up[2 * i + 1]], same = Math.hypot(u[0], u[1] + D.side[i]) * k < 16;
      put(g, t("the point: {d} mm deep", { d: fmt(d, "d") }), X(0) + 10, Y(0, -d) + 4, box, 11, pale);
      g.fillStyle = "#1d4ed8"; put(g, t("eyes side by side"), X(0) - 10, Y(0, -D.side[i]) + (same ? 14 : 4), box, 11, pale, 1);
      g.fillStyle = "#92400e"; put(g, t("eyes one above the other"), X(u[0]) + 10, Y(0, u[1]) + (same ? -8 : 4), box, 11, pale);
      g.fillStyle = "#475569"; put(g, t("the eyes: 1 m from the surface, drawn nearer"), box[0] + 4, box[1] + 13, box, 10, pale);
    }
    L.bench = box; L.map = { ox, oy, k };
  }

  // --- the S-shaped bar ---------------------------------------------------------------------------------------------------
  function drawBar(g, box, D, i, m, front = null) {
    const b = H.bench, water = (front === null ? b.around : D && D.around) === "water";
    g.fillStyle = water ? "#12283b" : FACE; g.fillRect(...box);
    const lim = [-24, b.length + 48, -36, b.z2 + 34];
    const k = Math.min((box[2] - 8) / (lim[1] - lim[0]), (box[3] - 8) / (lim[3] - lim[2]));
    const ox = box[0] + box[2] / 2 - (k * (lim[0] + lim[1])) / 2, oy = box[1] + box[3] / 2 + (k * (lim[2] + lim[3])) / 2;
    const X = (x) => ox + k * x, Y = (x, z) => oy - k * z;
    g.save(); g.beginPath(); g.rect(...box); g.clip();
    if (water) { g.fillStyle = FACE; g.fillRect(box[0], box[1], X(0) - box[0], box[3]); g.fillRect(X(b.length), box[1], box[0] + box[2] - X(b.length), box[3]); }  // the dry ends
    path(g, b.outline, X, Y, true); g.fillStyle = GLASS; g.fill(); g.strokeStyle = GLASS_EDGE; g.stroke();
    if (D) light(g, D, D.first[i], D.first[i + 1], b.unit, b.colours, X, Y, { front, index: D.index, fill: false });
    g.restore();
    const zone = box;
    g.fillStyle = PALE;
    put(g, water ? t("water; the ends are dry") : t("air"), X(b.length * 0.34), Y(0, b.z2 + 10), zone, 11, DARK, 0.5);
    const end = front === null ? (m ? m.P_end : null) : (D && front >= D.arrives ? D.end : null);
    if (end !== null && (on.shares || front !== null)) put(g, t("out of the far end: {p}", { p: pct(end) }), X(b.length) - 6, Y(0, b.z2 - b.half) + 20, zone, 12, DARK, 0.5);
    L.out = end;
    // the flash's own clock runs from the near end (the recording's from 12 mm before it): said beside it
    if (front !== null) put(g, t("{s} ns from the near end", { s: fmt(Math.max(0, front - b.before) / 299.792458, ".2f") }), X(0) + 4, Y(0, -b.half) + 16, zone, 12, DARK);
    L.bench = box; L.map = { ox, oy, k };
  }

  // --- the straight fibre -------------------------------------------------------------------------------------------------
  function drawFibre(g, box, D, i, m) {
    const b = H.bench, [x0, y0, w, h] = box, chart = b.chart && h > 260;
    const top = chart ? Math.round(h * 0.55) : h, cut = [x0, y0, w, top];
    dark(g, cut);
    if (!D || !m) return;
    // the first millimetres of the fibre to scale (on a phone fewer of them): before the end and inside every angle is the
    // true one, so the light is seen to turn towards the axis as it enters
    const a0 = Math.min(150, w * 0.26), sx = x0 + a0, shown = w < 600 ? Math.min(5, b.shown) : b.shown, k = Math.min((w - a0 - 10) / shown, (top - 74) / 1.2), cy = y0 + 22 + (top - 44) / 2;
    const X = (s) => sx + k * s, Y = (x) => cy - k * x, rc = b.core / 2, rk = b.clad / 2;
    // the fibre: the jacket, the cladding (0.01 mm; at least a pixel of it), the core
    g.fillStyle = "#050608"; g.fillRect(X(0), Y(0.6), k * shown, 1.2 * k);
    const c0 = Math.max(rk * k, rc * k + 1);
    g.fillStyle = "rgba(200, 215, 230, 0.35)"; g.fillRect(X(0), cy - c0, k * shown, 2 * c0);
    g.fillStyle = "#26354a"; g.fillRect(X(0), Y(rc), k * shown, 2 * rc * k);
    const n = b.rays, th = m.theta;
    for (let j = 0; j < n; j++) {
      const r = n * i + j, a = D.first[r], e = D.first[r + 1], kept = D.kept[r] === 1;
      if (e - a < 1) continue;
      g.save(); g.beginPath(); g.rect(X(0), y0, k * shown, top); g.clip();
      g.strokeStyle = kept ? rgbCss(b.colour, 0.95) : "#ffb454"; g.lineWidth = kept ? 1.4 : 1.2; g.beginPath();
      for (let q = a; q < e; q++) (q === a ? g.moveTo(X(D.s[q]), Y(D.x[q])) : g.lineTo(X(D.s[q]), Y(D.x[q]))); g.stroke();
      if (!kept) { g.fillStyle = "#ffb454"; g.beginPath(); g.arc(X(D.s[e - 1]), Y(D.x[e - 1]), 3, 0, 2 * Math.PI); g.fill(); }
      g.restore();
      g.strokeStyle = rgbCss(b.colour, 0.6); const y1 = Y(D.x[a]);  // the light before the end
      line(g, [X(0) - 0.8 * a0 * Math.cos(th * DEG), y1 + 0.8 * a0 * Math.sin(th * DEG)], [X(0), y1]);
    }
    g.lineWidth = 1;
    // the cone the fibre accepts, before the end
    const c = b.angle * DEG, r = 0.72 * a0;
    if (on.lines) {
      g.fillStyle = "rgba(255, 212, 59, 0.12)"; g.beginPath(); g.moveTo(X(0), cy); g.arc(X(0), cy, r, Math.PI - c, Math.PI + c); g.closePath(); g.fill();
      g.strokeStyle = "rgba(255, 212, 59, 0.7)"; for (const u of [-1, 1]) line(g, [X(0), cy], [X(0) - r * Math.cos(c), cy + u * r * Math.sin(c)], [3, 3]);
    }
    g.fillStyle = PALE;
    if (b.chart && on.shares) put(g, t("out of the far end: {p}", { p: pct(m.P_end) }), x0 + w - 8, Y(0.6) - 7, cut, 12, null, 1);
    put(g, t("the first {s} mm of the fibre, to scale", { s: fmt(shown, "d") }), x0 + 4, y0 + 14, cut, 10);
    put(g, th <= b.angle + 1e-6 ? t("guided") : t("into the cladding and the black jacket"), x0 + w - 8, y0 + top - 8, cut, 11, null, 1);
    g.fillStyle = "#ffd43b"; if (b.chart) putFree(g, t("±{a}° is guided", { a: fmt(b.angle, ".1f") }), [[x0 + 4, y0 + top - 8], [x0 + 4, y0 + top - 23]], cut, 11, DARK, 0);
    L.bench = cut; L.kept = D.kept[n * i + (n >> 1)] === 1; L.map = { ox: X(0), oy: cy, k };
    if (chart && axis) {
      const B = [x0, y0 + top, w, h - top], xs = axis.frames.map((f) => f.meta.meas.theta);
      const P = still(g, "out", B, D, xs.length, (q) => {
        const p = plot(q, B, { x: [0, 60], y: [0, 100], xt: [0, 15, 30, 45, 60], yt: [0, 50, 100], xl: t("angle to the fibre's axis, °"), yl: t("light out of 1 m, %") });
        p.curve(xs, axis.frames.map((f) => f.meta.meas.P_end), css("--accent") || "#1c6dd0", 2);
        return p;
      });
      P.cursor(th, g); L.chart = B;
    }
  }

  // --- one turn of the fibre ----------------------------------------------------------------------------------------------
  // the rays of the whole turn, X(angle), Y(distance from the axis) to the screen: between two points of the trace a ray is
  // straight in the bend's plane, a curve on the unrolled turn. The first ray's way on the screen
  function turnRays(g, D, X, Y) {
    const b = H.bench, first = [];
    let way = 0;
    const to = (x, y) => { g.lineTo(x, y); if (way === 0) first.push([x, y]); };
    const straight = (a0, u0, a1, u1) => {
      const n = Math.max(1, Math.ceil((a1 - a0) / 4)), p = [(b.R + u0) * Math.cos(a0 * DEG), (b.R + u0) * Math.sin(a0 * DEG)], q = [(b.R + u1) * Math.cos(a1 * DEG), (b.R + u1) * Math.sin(a1 * DEG)];
      for (let e = 1; e < n; e++) {
        const v = [p[0] + ((q[0] - p[0]) * e) / n, p[1] + ((q[1] - p[1]) * e) / n], th = Math.atan2(v[1], v[0]) / DEG;
        to(X(th + 360 * Math.round(((a0 + a1) / 2 - th) / 360)), Y(Math.hypot(...v) - b.R));
      }
      to(X(a1), Y(u1));
    };
    for (let j = 0; j + 1 < D.first.length; j++) {
      way = j;
      const lost = D.lost[j] === 1; g.strokeStyle = lost ? "#ffb454" : rgbCss(b.colour, 0.9); g.beginPath();
      for (let q = D.first[j]; q < D.first[j + 1]; q++) (q === D.first[j] ? g.moveTo(X(D.a[q]), Y(D.x[q])) : straight(D.a[q - 1], D.x[q - 1], D.a[q], D.x[q])); g.stroke();
      if (lost) { const e = D.first[j + 1] - 1; g.fillStyle = "#ffb454"; g.beginPath(); g.arc(X(D.a[e]), Y(D.x[e]), 2.5, 0, 2 * Math.PI); g.fill(); }
    }
    return first;
  }
  function drawBend(g, box, D, i, m) {
    const b = H.bench, [x0, y0, w, h] = box, phone = w < 600;
    if (!D || !m) return;
    const coil = phone ? 92 : Math.min(200, 0.24 * w), top = phone ? 108 : Math.round(0.42 * h);
    // the turn to scale, and how much of it is bent
    const C = [x0, y0, coil, top], R = Math.min(coil, top - 30) / 2 - 8, k = R / (b.R + 0.5), cx = x0 + coil / 2, cy = y0 + 8 + R;
    const a = m.turn * DEG;
    dark(g, C);
    g.lineWidth = Math.max(1.5, b.clad * k); g.strokeStyle = "#39414f"; g.beginPath(); g.arc(cx, cy, b.R * k, 0, 2 * Math.PI); g.stroke();
    g.strokeStyle = rgbCss(b.colour); if (a > 0) { g.beginPath(); g.arc(cx, cy, b.R * k, Math.PI / 2, Math.PI / 2 - a, true); g.stroke(); }
    L.coil = [cx, cy, b.R * k];
    g.lineWidth = 1; g.fillStyle = PALE; put(g, t("R = {r} mm", { r: fmt(b.R, "d") }), cx, cy + 4, C, phone ? 10 : 11, DARK, 0.5);
    g.fillStyle = b.below ? "#ffb454" : PALE; put(g, b.below ? (phone ? t("tighter than allowed") : t("tighter than the maker allows")) : phone ? t("just allowed") : t("the maker's limit"), cx, y0 + top - 6, C, 10, null, 0.5);
    // the turn unrolled
    const U = [x0 + coil + 4, y0, w - coil - 4, top], l = U[0] + 8, r = U[0] + U[2] - 8, X = (v) => l + ((r - l) * v) / 360, my = U[1] + 17 + (top - 34) / 2, ky = (top - 40) / 1.24, Y = (x) => my - ky * x;
    dark(g, U);
    g.fillStyle = "#050608"; if (b.outside === "jacket") g.fillRect(l, Y(0.6), r - l, 1.2 * ky);
    g.fillStyle = "rgba(200, 215, 230, 0.35)"; g.fillRect(l, Y(b.clad / 2), r - l, b.clad * ky);
    g.fillStyle = "#26354a"; g.fillRect(l, Y(b.core / 2), r - l, b.core * ky);
    // the whole turn's rays, shown as far as the fibre is bent
    g.save(); g.beginPath(); g.rect(l, U[1], X(m.turn) - l, top); g.clip();
    L.turn = { l, k: (r - l) / 360, my, ky, R: b.R, way: still(g, "turn", U, D, "", (q) => turnRays(q, D, X, Y)) }; g.restore();
    g.strokeStyle = "#dfe5ee"; line(g, [X(m.turn), U[1] + 16], [X(m.turn), U[1] + top - 16], [3, 3]);
    g.fillStyle = PALE; put(g, phone ? t("the turn unrolled, not to scale") : t("the turn unrolled, not to scale; its outer side up; 12 rays, orange: lost from the core"), U[0] + 4, U[1] + 13, U, 10);
    put(g, b.outside === "jacket" ? t("outside: a black jacket") : t("outside: air"), r, U[1] + top - 5, U, 10, null, 1);
    // the loss of both limits, three launches; the measured point
    const B = [x0, y0 + top + 2, w, h - top - 2], n = D.n, xs = b.turns;  // known before a run computed live gets there
    let hi = b.measured ? b.measured * 1.15 : 0; for (const v of D.curves) if (v > hi) hi = v;
    const step = [0.05, 0.1, 0.2, 0.5, 1, 2, 5].find((s) => hi / s <= 5.2) || 5, yt = []; for (let v = 0; v < hi + step; v += step) yt.push(v);
    const cols = [css("--accent") || "#1c6dd0", css("--ok") || "#2b8a3e", css("--new") || "#7a3fc0"], y = (q, s) => Array.from(D.curves.subarray((3 * q + s) * n, (3 * q + s + 1) * n));
    const P = still(g, "loss", B, D, `${xs.length} ${on.other} ${b.outside}`, (q) => {
      const p = plot(q, B, { x: [0, 380], y: [0, yt[yt.length - 1]], xt: [0, 90, 180, 270, 360], yt, yf: step < 0.1 ? ".2f" : step < 1 ? ".1f" : "d", top: phone && on.other ? 38 : 24, xl: t("the fibre bent by, °"), yl: t("loss, dB") });
      for (const s of [0, 1, 2]) { if (on.other) { q.globalAlpha = 0.45; p.curve(xs, y(1, s), cols[s], 1, [4, 4]); q.globalAlpha = 1; } p.curve(xs, y(0, s), cols[s], 2); }
      const names = [t("even"), t("30° wide"), t("18° wide")], ly = B[1] + 13; let lx = x0 + (phone ? 66 : 90);
      names.forEach((s, j) => { q.fillStyle = cols[j]; lx += put(q, s, lx, ly, B, 11) + 10; });
      q.fillStyle = css("--bad") || "#c92a2a"; lx += put(q, t("measured"), lx, ly, B, 11) + 10;
      if (on.other) {  // on a phone in a line of its own
        q.fillStyle = muted();
        if (phone) put(q, t("dashed: the other limit"), x0 + 66, ly + 14, B, 11); else put(q, b.outside === "jacket" ? t("dashed: the other limit, bare in the bend") : t("dashed: the other limit, a black jacket"), lx, ly, B, 11);
      }
      return p;
    });
    P.cursor(m.turn, g); L.ends = [0, 1].map((q) => P.Y(y(q, 0)[n - 1]));
    if (b.measured !== null && b.measured !== undefined) {
      g.strokeStyle = g.fillStyle = css("--bad") || "#c92a2a"; g.lineWidth = 1.5;
      line(g, [P.X(360), P.Y(b.measured - b.measured_err)], [P.X(360), P.Y(b.measured + b.measured_err)]);
      g.beginPath(); g.arc(P.X(360), P.Y(b.measured), 4, 0, 2 * Math.PI); g.fill(); g.lineWidth = 1; L.measured = [P.X(360), P.Y(b.measured)];
    }
    L.bench = box; L.chart = B;
  }

  // --- a frame ----------------------------------------------------------------------------------------------------------
  function render(frame, blobs) {
    const dpr = Math.min(window.devicePixelRatio || 1, 2), W = cv.clientWidth, Hc0 = cv.clientHeight;
    if (!W || !Hc0) return;
    if (cv.width !== Math.round(W * dpr) || cv.height !== Math.round(Hc0 * dpr)) { cv.width = Math.round(W * dpr); cv.height = Math.round(Hc0 * dpr); }
    const g = fresh2d(cv.getContext("2d"), dpr);
    g.fillStyle = css("--canvas") || "#fff"; g.fillRect(0, 0, W, Hc0);
    for (const k of Object.keys(L)) delete L[k];
    if (!H || !frame) { cv.__layout = {}; return; }
    const band = ctx.screen === "watch" && !matchMedia("(max-width: 999px)").matches ? WATCH_BAND : 0;
    const box = [4, 4, W - 8, Hc0 - band - 8], m = frame.meas || null, i = axis ? axis.i : Number.isInteger(frame.k) ? frame.k : 0, D = msgs[0] || null;
    if (H.mode === "disc") {
      const D0 = D || {};
      drawDisc(g, box, { alpha: m ? m.alpha : 0, way: H.bench.way, flip: 0, on: true, spots: D ? D0.spots.subarray(14 * i, 14 * i + 14) : null, D, a: D ? D0.first[i] : 0, b: D ? D0.first[i + 1] : 0 });
    } else if (H.mode === "turntable") {
      const B = blobs && blobs.xz ? blobs : null;
      drawDisc(g, box, { alpha: frame.alpha, way: frame.way, flip: frame.flip, on: frame.on, spots: B && B.spots, D: B, a: 0, b: B ? B.lam.length : 0 });
    } else if (H.mode === "faces") drawFaces(g, box, D, i, m);
    else if (H.mode === "paper") drawPaper(g, box, D, i, m);
    else if (H.mode === "water") drawWater(g, box, D, i, m);
    else if (H.mode === "bar") drawBar(g, box, D, i, m);
    else if (H.mode === "flash") drawBar(g, box, msgs[i] || null, 0, null, frame.front);
    else if (H.mode === "fibre") drawFibre(g, box, D, i, m);
    else if (H.mode === "bend") drawBend(g, box, D, i, m);
    cv.__layout = { ...L, mode: H.mode, labels: L.labels || [], phone: W < 700, i, band, w: W, h: Hc0 };
  }

  return {
    center,
    quantSafe: QUANT_SAFE,
    overlays: OVERLAYS.map((o) => ({ ...o, label: t(o.label) })),  // i18n-msgids: "the light in each ray, %" "the critical angle" "the auxiliary lines" "the other limit, dashed"
    setOverlay(id, v) { on[id] = !!v; ctx.requestRender && ctx.requestRender(); },
    setAxis(a) { axis = a; },  // the player draws right after it: asking for another drawing would double the work
    reset() { H = null; msgs = []; axis = null; last = null; },
    onHeader(h) { H = h; msgs = []; axis = null; },
    onMessage(meta, b) { if (["light", "paper", "sight", "fibre", "turn"].includes(meta.type)) msgs.push({ ...meta, ...b }); },
    snapshot() { return { n: msgs.length }; },
    restore(s) { msgs.length = s.n; },
    render(frame, _t, blobs) { if (frame) last = [frame, blobs]; if (last) render(...last); },
  };
}
