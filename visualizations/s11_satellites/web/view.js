// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// S11 view: the plane of a flight about the Earth's (or Jupiter's) centre (AB4 design lfphys/sources/
// explore_AB4_2026-12-19_design.md §2.4). Everything drawn is data of the run: the path is the run's samples (`traj`,
// where the path bends: t, X, Y in km, and for an equatorial cannon also the same samples seen from the turning ground)
// revealed as the time reaches them; the ball, its velocity, the mountain's angle and the ground's angle come with each
// frame; the start, the nearest and the farthest point, the landing, a full turn, the moment over the mountain and the
// far distance are the run's events. The drawing's plane: Y up through the start, X along the line of fire, so the ball
// leaves the top toward the right (an equatorial shot east is seen from the south: the Earth turns clockwise; west,
// from the north: it turns counterclockwise); the view rotates the ground's marks by the angle the run sends and computes
// no physics. The box framed is the header's (the run's: a short shot frames its piece of the ground, an orbit the whole
// body); in Watch each world is framed on its own and the recording's earlier throws are drawn faded on its scale
// (setStory); in Explore the earlier points (setTraces) widen the box. `canvas.__layout` says what each frame drew where
// (the body, the mountain, the labels, the scale bar), for tests/s11_screens.mjs.
import { t } from "/static/js/i18n.js";
import { css, el, fmt, fresh2d, num } from "/static/js/ui.js";

// what the view accepts quantised (registry.view_declarations reads this literal): the samples, a range per column
export const QUANT_SAFE = { "traj.s": "u16:col" };
// the overlays it can toggle (registry.view_declarations reads the ids)
export const OVERLAYS = [
  { id: "path", label: "path", default: true },
  { id: "start", label: "the start's direction among the stars", default: true },
  { id: "ground", label: "the path seen from the turning ground", default: false },
  { id: "velocity", label: "velocity", default: false },
];
// i18n-msgids: "path" "the start's direction among the stars" "the path seen from the turning ground" "velocity"

const COLORS = { path: "#e8590c", ground: "#1c7ed6", start: "#868e96", v: "#2f9e44", near: "#0c8599", far: "#7048e8",
  earth: "#a5d8ff", earthEdge: "#1971c2", jupiter: "#ffd8a8", jupiterEdge: "#d9480f", mountain: "#5c940d" };
const PAD = 26;

function nice(x) {  // 1, 2 or 5 × 10^k at or below x
  if (!(x > 0)) return 1;
  const p = 10 ** Math.floor(Math.log10(x)), r = x / p;
  return (r >= 5 ? 5 : r >= 2 ? 2 : 1) * p;
}

export function createView(ctx) {
  const embedded = ctx.screen === "explore" || ctx.screen === "lab";
  const on = Object.fromEntries(OVERLAYS.map((o) => [o.id, o.default]));
  let header = null, S = cols(), ev = {}, traces = [], story = null, map = null, user = null, drag = null, placed = [];

  function cols() { return { t: [], x: [], y: [], gx: [], gy: [] }; }
  function push(c, s, ground) {  // s: n × 3 (t, X, Y) or n × 5 (… ground X, ground Y), flat
    const w = ground ? 5 : 3;
    for (let j = 0; j + w - 1 < s.length; j += w) {
      c.t.push(s[j]); c.x.push(s[j + 1]); c.y.push(s[j + 2]);
      if (ground) { c.gx.push(s[j + 3]); c.gy.push(s[j + 4]); }
    }
  }
  function cut(c, n) { for (const k of Object.keys(c)) c[k].length = Math.min(c[k].length, n); }

  // --- DOM ---------------------------------------------------------------------------------------------------------
  const cv = el("canvas");
  cv.style.touchAction = "none";
  const wrap = el("div", { class: "canvas-wrap" }, cv);
  const boxes = OVERLAYS.map((o) => {
    const cb = el("input", { type: "checkbox", checked: o.default, "data-overlay": o.id,
      onchange: () => { on[o.id] = cb.checked; redraw(); } });
    return { id: o.id, cb, label: el("label", { class: "check" }, cb, " ", t(o.label)) };
  });
  const narrow = ctx.screen === "watch" && typeof window !== "undefined" && window.innerWidth < 600;
  const toolbar = embedded ? null : narrow
    ? el("details", { class: "toolbar" }, el("summary", { class: "muted" }, t("Show")), boxes.map((b) => b.label))
    : el("div", { class: "toolbar" }, el("span", { class: "muted" }, t("Show")), boxes.map((b) => b.label));
  const center = el("div", { style: { display: "flex", flexDirection: "column", flex: 1, minHeight: 0 } }, toolbar, wrap);
  new ResizeObserver(() => redraw()).observe(cv);
  function redraw() { if (ctx.requestRender) ctx.requestRender(); }

  // pan (drag) and zoom (wheel) once the experimenter moves the scene; a double click fits it again
  cv.addEventListener("wheel", (e) => {
    if (!map) return;
    e.preventDefault();
    const r = cv.getBoundingClientRect(), [wx, wy] = map.toWorld([e.clientX - r.left, e.clientY - r.top]);
    const k = map.k * Math.exp(-e.deltaY * 0.0015);
    user = { k, ox: e.clientX - r.left - wx * k, oy: e.clientY - r.top + wy * k };
    redraw();
  }, { passive: false });
  cv.addEventListener("pointerdown", (e) => { if (map) { drag = { x: e.clientX, y: e.clientY, m: { k: map.k, ox: map.ox, oy: map.oy } }; cv.setPointerCapture(e.pointerId); } });
  cv.addEventListener("pointermove", (e) => {
    if (!drag) return;
    const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
    if (!user && Math.hypot(dx, dy) < 4) return;
    user = { k: drag.m.k, ox: drag.m.ox + dx, oy: drag.m.oy + dy };
    redraw();
  });
  cv.addEventListener("pointerup", () => { drag = null; });
  cv.addEventListener("dblclick", () => { user = null; redraw(); });

  // --- the box and the mapping --------------------------------------------------------------------------------------
  function sceneBox() {
    const all = [];
    const add = (h) => { const b = h && h.scene && h.scene.box; if (b) all.push(b); };
    add(header);
    for (const tr of traces) add(tr.W && tr.W.header);
    if (!all.length) return { x0: -1, x1: 1, y0: -1, y1: 1 };
    let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
    for (const [[a, b], [c, d]] of all) { x0 = Math.min(x0, a); y0 = Math.min(y0, b); x1 = Math.max(x1, c); y1 = Math.max(y1, d); }
    return { x0, x1, y0, y1 };
  }
  function makeMap(W, H) {
    if (user) {
      const { k, ox, oy } = user;
      return { k, ox, oy, toPx: ([x, y]) => [ox + x * k, oy - y * k], toWorld: ([px, py]) => [(px - ox) / k, (oy - py) / k] };
    }
    const b = sceneBox(), Hs = H - captionRoom(), top = readoutsRoom();
    const k = Math.max(1e-12, Math.min((W - 2 * PAD) / (b.x1 - b.x0), (Hs - 2 * PAD - top) / (b.y1 - b.y0)));
    const ox = PAD + ((W - 2 * PAD) - (b.x1 - b.x0) * k) / 2 - b.x0 * k;
    const oy = PAD + top + ((Hs - 2 * PAD - top) - (b.y1 - b.y0) * k) / 2 + b.y1 * k;
    return { k, ox, oy, toPx: ([x, y]) => [ox + x * k, oy - y * k], toWorld: ([px, py]) => [(px - ox) / k, (oy - py) / k] };
  }
  // on a phone Explore lays its readouts over the top of the view: the scene starts under the lowest they have reached
  let roBottom = 0, roBox = null;
  function readoutsRoom() {
    if (ctx.screen !== "explore" || cv.clientWidth >= 600) return 0;
    const st = cv.closest(".dm-stage"), ro = st && st.querySelector(":scope > .dm-readouts");
    if (!ro) return 0;
    const a = ro.getBoundingClientRect(), c = cv.getBoundingClientRect();
    if (a.width > 0 && a.height > 0) {
      roBottom = Math.max(roBottom, a.bottom - c.top);
      roBox = { x0: a.left - c.left, y0: a.top - c.top, x1: a.right - c.left, y1: roBottom };
    }
    return Math.max(0, roBottom - PAD + 6);
  }
  // Watch lays its caption over the bottom of the stage on a wide screen: the scene keeps clear of two lines of it
  // (at least two lines of it, three on a narrower stage; more when the caption shown is longer, e.g. in Russian: each
  // world has one caption, so its scale stays put while it plays)
  function captionRoom() {
    if (ctx.screen !== "watch") return 0;
    const cap = cv.closest(".dm-stage") && cv.closest(".dm-stage").querySelector(".dm-caption");
    if (!cap) return 0;
    const cs = getComputedStyle(cap);
    if (cs.position !== "absolute") return 0;
    const fs = parseFloat(cs.fontSize) || 16, lh = parseFloat(cs.lineHeight) || 1.35 * fs;
    const lines = (parseFloat(cs.bottom) || 0) + (parseFloat(cs.paddingTop) || 0) + (parseFloat(cs.paddingBottom) || 0)
      + (cv.clientWidth > 900 ? 2 : 3) * lh + 12;
    const a = cap.getBoundingClientRect(), c = cv.getBoundingClientRect();
    const shown = !cap.hidden && a.height > 0 ? c.bottom - a.top + 12 : 0;
    return Math.max(lines, shown);
  }

  // --- labels kept free of each other ----------------------------------------------------------------------------------
  const ink = () => css("--ink") || "#222", muted = () => css("--muted") || "#888";
  function textWidth(g, text, bold) { g.save(); g.font = `${bold ? "600 " : ""}13px system-ui, sans-serif`; const w = g.measureText(text).width; g.restore(); return w; }
  function label(g, text, x, y, { color = null, align = "left", base = "alphabetic", bold = false } = {}) {
    g.save(); g.font = `${bold ? "600 " : ""}13px system-ui, sans-serif`; g.fillStyle = color || ink();
    g.textAlign = align; g.textBaseline = base; g.fillText(text, x, y); g.restore();
  }
  function placeLabel(g, text, x, y, { color = null, bold = false, dir = -1, bg = true, kind = "label", altX = null } = {}) {
    const W = cv.clientWidth, H = cv.clientHeight, w = textWidth(g, text, bold), h = 15;
    const y0 = Math.min(Math.max(y, 14), H - 4), clampX = (u) => Math.max(4, Math.min(u, W - 4 - w));
    // the first free line from the wanted one outward: 0, then ±16 px, ±32 px, … (the side «dir» first), in the canvas;
    // at the wanted x, then at the other side's (altX)
    let x0 = clampX(x), y1 = y0, found = false;
    for (const xx of altX === null ? [x] : [x, altX]) {
      const xc = clampX(xx);
      for (let k = 0; k < 40 && !found; k++) {
        const step = Math.ceil(k / 2) * 16 * (k % 2 ? dir : -dir), yy = y0 + step;
        if (yy < 14 || yy > H - 4) continue;
        const r = { x0: xc, x1: xc + w, y0: yy - h + 3, y1: yy + 3 };
        if (!placed.some((q) => r.x0 < q.x1 && q.x0 < r.x1 && r.y0 < q.y1 && q.y0 < r.y1)) { x0 = xc; y1 = yy; found = true; }
      }
      if (found) break;
    }
    const r = { x0, x1: x0 + w, y0: y1 - h + 3, y1: y1 + 3 };
    placed.push(r);
    g.save();
    if (bg) { g.fillStyle = css("--canvas") || "#fff"; g.globalAlpha = 0.85; g.fillRect(r.x0 - 2, r.y0, w + 4, h + 1); g.globalAlpha = 1; }
    label(g, text, x0, y1, { color, bold }); g.restore();
    if (cv.__layout) cv.__layout.labels.push({ kind, text, box: [r.x0, r.y0, r.x1, r.y1] });
    return r;
  }
  function line(g, a, b) { g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]); g.stroke(); }
  function arrow(g, p, dx, dy, color, width = 2) {
    const len = Math.hypot(dx, dy);
    if (!(len > 1)) return;
    g.save(); g.strokeStyle = color; g.fillStyle = color; g.lineWidth = width;
    const q = [p[0] + dx, p[1] + dy], ux = dx / len, uy = dy / len, hw = Math.min(7, 0.4 * len);
    line(g, p, [q[0] - ux * hw * 0.8, q[1] - uy * hw * 0.8]);
    g.beginPath(); g.moveTo(q[0], q[1]); g.lineTo(q[0] - ux * hw * 1.6 - uy * hw * 0.7, q[1] - uy * hw * 1.6 + ux * hw * 0.7);
    g.lineTo(q[0] - ux * hw * 1.6 + uy * hw * 0.7, q[1] - uy * hw * 1.6 - ux * hw * 0.7); g.closePath(); g.fill();
    g.restore();
  }
  const km = (x) => fmt(x, x >= 100 ? ".0f" : x >= 10 ? ".1f" : ".2f");

  // --- the parts ------------------------------------------------------------------------------------------------------
  function drawBody(g, f) {
    const b = header.body, R = b.R, [cx, cy] = map.toPx([0, 0]), Rp = Math.max(3, R * map.k);
    const jup = b.key === "jupiter";
    g.save();
    g.fillStyle = jup ? COLORS.jupiter : COLORS.earth; g.strokeStyle = jup ? COLORS.jupiterEdge : COLORS.earthEdge; g.lineWidth = 1.5;
    g.beginPath(); g.arc(cx, cy, Rp, 0, 2 * Math.PI); g.fill(); g.stroke();
    // the ground's marks, turned by the run's angle (the site's on an equatorial cannon, the body's for a satellite); at
    // the pole the axis lies in the drawing and nothing turns in it: the marks stay, the axis is drawn
    const spin = f && f.spin !== undefined ? f.spin : null;
    const arcPx = R * map.k;  // pixels per radian along the surface
    const steps = [1, 2, 5, 10, 15, 30, 45, 90].map((d) => (d * Math.PI) / 180);
    const step = steps.find((s) => s * arcPx >= 28) || Math.PI / 2;
    if (Rp > 12) {
      g.strokeStyle = jup ? COLORS.jupiterEdge : COLORS.earthEdge; g.lineWidth = 1;
      const base = spin === null ? 0 : spin, n = Math.round((2 * Math.PI) / step);
      const len = Math.min(8, 0.15 * Rp);
      for (let k = 0; k < n; k++) {
        const a = base + k * step, s = Math.sin(a), c = Math.cos(a);
        const p = [cx + Rp * s, cy - Rp * c];
        if (p[0] < -20 || p[0] > cv.clientWidth + 20 || p[1] < -20 || p[1] > cv.clientHeight + 20) continue;
        line(g, p, [cx + (Rp - len) * s, cy - (Rp - len) * c]);
      }
    }
    if (header.cannon && header.cannon.site === "pole" && Rp > 12) {  // the axis, and the poles' letters
      g.setLineDash([4, 4]); g.strokeStyle = muted(); line(g, [cx, cy - Rp - 18], [cx, cy + Rp + 18]); g.setLineDash([]);
    }
    g.restore();
    cv.__layout.body = [cx - Rp, cy - Rp, cx + Rp, cy + Rp];
  }
  function drawMountain(g, f) {
    const c = header.cannon;
    if (!c) return null;
    const a = f && f.site !== undefined ? f.site : 0, R = header.body.R, h = c.h;
    const s = Math.sin(a), co = Math.cos(a);
    const foot = map.toPx([R * s, R * co]), top = map.toPx([(R + h) * s, (R + h) * co]);
    const tall = Math.hypot(top[0] - foot[0], top[1] - foot[1]);
    const ux = s, uy = -co;  // up on the screen at the site
    let peak = top, enlarged = false;
    g.save();
    if (h > 50) {  // a tower: a line from the ground to its top
      g.strokeStyle = COLORS.mountain; g.lineWidth = 3; line(g, foot, top);
    } else {  // a mountain: a triangle, at least 7 px high (enlarged then, and said so)
      const hp = Math.max(7, tall), wp = Math.max(10, 3 * tall);
      enlarged = tall < 7;
      peak = [foot[0] + ux * hp, foot[1] + uy * hp];
      g.fillStyle = COLORS.mountain; g.beginPath();
      g.moveTo(foot[0] - uy * wp / 2, foot[1] + ux * wp / 2); g.lineTo(peak[0], peak[1]); g.lineTo(foot[0] + uy * wp / 2, foot[1] - ux * wp / 2);
      g.closePath(); g.fill();
    }
    g.restore();
    cv.__layout.mountain = [Math.min(foot[0], peak[0]) - 6, Math.min(foot[1], peak[1]) - 6, Math.max(foot[0], peak[0]) + 6, Math.max(foot[1], peak[1]) + 6];
    cv.__layout.top = top;  // the mountain's (or tower's) real top, where the cannon stands, to scale
    // the labels keep clear of the mountain, or of a tower's top (a tower's line may cross the whole view: only its top
    // is kept free, so that its own label finds a place beside it)
    const keep = h > 50 ? [peak[0] - 6, peak[1] - 6, peak[0] + 6, peak[1] + 6] : cv.__layout.mountain;
    placed.push({ x0: keep[0], y0: keep[1], x1: keep[2], y1: keep[3] });
    return { peak, enlarged, h };
  }
  // ``turn``: the angle (rad, from +Y toward +X) the ground has turned by at the time shown (the run's `site`): the
  // path seen from the turning ground is drawn turned with it, so that it rides with the mountain and the ground's marks
  // (its start at the mountain's top, its newest point at the ball; review R-a S11-4: it was drawn in the ground's t = 0
  // orientation while the mountain had turned)
  function drawPath(g, c, upto, color, { alpha = 1, width = 2, dash = null, ground = false, now = null, turn = 0 } = {}) {
    const xs = ground ? c.gx : c.x, ys = ground ? c.gy : c.y;
    if (!xs.length) return;
    const ct = Math.cos(turn), st = Math.sin(turn);
    g.save(); g.globalAlpha = alpha; g.strokeStyle = color; g.lineWidth = width; if (dash) g.setLineDash(dash);
    g.beginPath();
    let n = 0, first = null, last = null;
    for (let j = 0; j < c.t.length; j++) {
      if (c.t[j] > upto * (1 + 1e-9) + 1e-9) break;
      const x = xs[j], y = ys[j];
      const [px, py] = map.toPx(turn ? [x * ct + y * st, y * ct - x * st] : [x, y]);
      if (n++) g.lineTo(px, py); else { g.moveTo(px, py); first = [px, py]; }
      last = [px, py];
    }
    if (ground && cv.__layout) cv.__layout.ground = first ? { start: first, end: last, turn } : null;
    // the newest piece joins the last sample to the ball's computed place, only while the samples still run ahead of
    // the time shown (after one full turn the ball goes on round the drawn ellipse: no chord across it)
    if (now && n && upto < c.t[c.t.length - 1]) { const [px, py] = map.toPx(now); g.lineTo(px, py); }
    g.stroke(); g.restore();
  }
  function mark(g, x, y, color, text, kind) {
    const [px, py] = map.toPx([x, y]);
    g.save(); g.fillStyle = color; g.strokeStyle = css("--canvas") || "#fff"; g.lineWidth = 1.5;
    g.beginPath(); g.arc(px, py, 4.5, 0, 2 * Math.PI); g.fill(); g.stroke(); g.restore();
    cv.__layout.marks.push({ kind: `${kind} mark`, box: [px - 5, py - 5, px + 5, py + 5] });
    if (text) placeLabel(g, text, px + 7, py - 6, { color, bold: true, kind });
  }
  // the event's point in the drawing: the run's own samples hold it (the nearest and farthest points are apses at known
  // times: the sample at that time, or the frame's state)
  function pointAt(c, tt) {
    let j = c.t.length - 1;
    while (j > 0 && c.t[j] > tt * (1 + 1e-9) + 1e-9) j--;
    return j >= 0 ? [c.x[j], c.y[j]] : null;
  }
  function scaleBar(g, W, H) {
    const target = Math.min(140, W * 0.3), kmLen = nice(target / map.k), px = kmLen * map.k;
    const x = 12, y = H - 12 - captionRoom();
    g.save(); g.strokeStyle = ink(); g.lineWidth = 2;
    line(g, [x, y], [x + px, y]); line(g, [x, y - 4], [x, y + 4]); line(g, [x + px, y - 4], [x + px, y + 4]);
    g.restore();
    const text = t("{d} km", { d: fmt(kmLen, kmLen >= 1000 ? ",.0f" : "") });
    label(g, text, x + px + 6, y + 4, { color: ink() });
    const w = textWidth(g, text, false);
    cv.__layout.scale = [x, y - 12, x + px + 6 + w, y + 6];
    placed.push({ x0: x, y0: y - 14, x1: x + px + 8 + w, y1: y + 8 });
  }

  // Watch: the recording's earlier throws, read from their own messages (the samples): nothing computed
  function storyOf(W) {
    const c = cols();
    const g = !!(W.header && W.header.ground_cols);
    for (const m of W.viewMsgs || []) if (m.meta.type === "traj" && m.blobs && m.blobs.s) push(c, m.blobs.s, g);
    return c;
  }

  // --- the view's API -----------------------------------------------------------------------------------------------
  const api = {
    center,
    quantSafe: QUANT_SAFE,
    overlays: OVERLAYS.map((o) => ({ ...o, label: t(o.label) })),
    setOverlay(id, v) { on[id] = !!v; const b = boxes.find((x) => x.id === id); if (b) b.cb.checked = !!v; redraw(); },
    setTraces(list) { traces = list || []; redraw(); },
    setStory(s) {
      if (!s || !s.worlds || !s.worlds.length) { story = null; redraw(); return; }
      const w = Math.max(0, Math.min(s.w | 0, s.worlds.length - 1));
      if (!story || story.worlds !== s.worlds) story = { worlds: s.worlds, all: s.worlds.map(storyOf) };
      story.w = w; story.earlier = story.all.slice(0, w);
      user = null; redraw();
    },
    worldToPx(p) { return map ? map.toPx(p) : [NaN, NaN]; },
    pxToWorld(q) { return map ? map.toWorld(q) : [NaN, NaN]; },
    anchors() { return { launch: header && header.start ? header.start : [0, 0], floor: 0, angle: 0, landing: null }; },
    samples() { return S; },
    reset() { header = null; S = cols(); ev = {}; },
    snapshot() { return { n: S.t.length, ev: { ...ev } }; },
    restore(k) { cut(S, k.n); ev = { ...k.ev }; },
    onHeader(h) { header = h; S = cols(); ev = {}; },
    onMessage(meta, blobs) {
      if (meta.type === "traj" && blobs && blobs.s) push(S, blobs.s, !!(header && header.ground_cols));
      else if (meta.type === "event" && meta.kind !== "launch") ev[meta.kind] = { ...(meta.data || {}), t: meta.t };
    },
    help() {
      return el("div", {}, el("p", {}, t("Drag the scene to move it, turn the wheel to zoom, double-click to fit it again.")),
        el("p", {}, t("The drawing is the plane of the flight through the Earth's centre, to scale; the ball always leaves the top toward the right. The marks on the ground turn with the Earth.")));
    },
    render(frame) {
      const dpr = Math.min(window.devicePixelRatio || 1, 2), W = cv.clientWidth, H = cv.clientHeight;
      if (!W || !H) return;
      if (cv.width !== Math.round(W * dpr) || cv.height !== Math.round(H * dpr)) { cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); }
      const g = fresh2d(cv.getContext("2d"), dpr);
      g.fillStyle = css("--canvas") || "#fff"; g.fillRect(0, 0, W, H);
      if (!header) return;
      map = makeMap(W, H);
      placed = roBox ? [{ ...roBox }] : [];  // (a phone's readouts over the view's top: no label goes under them)
      cv.__layout = { W, H, screen: ctx.screen, body: null, mountain: null, top: null, ground: null, labels: [], marks: [], scale: null, ball: null };
      const tNow = frame && frame.t !== undefined ? frame.t : Infinity;
      // the title line: what flies and where
      const what = header.cannon ? t("{what} {where}", { what: t("Newton's cannon"), where: t(header.cannon.label) }) : t(header.satellite.label);
      const ro = readoutsRoom();
      if (textWidth(g, what, false) <= W - 24) placeLabel(g, what, 12, 18 + (ro > 0 ? ro + PAD - 6 : 0), { color: muted(), bg: false, kind: "title" });
      scaleBar(g, W, H);
      drawBody(g, frame);
      const mt = drawMountain(g, frame);
      // the start's direction among the stars: from the centre through the start, fixed in the drawing
      if (on.start && header.start) {
        const [sx, sy] = header.start, r = Math.hypot(sx, sy), far = 1e3 * r;
        g.save(); g.strokeStyle = COLORS.start; g.setLineDash([2, 5]); g.lineWidth = 1;
        line(g, map.toPx([0, 0]), map.toPx([(sx / r) * far, (sy / r) * far])); g.restore();
      }
      if (story) for (const c of story.earlier) drawPath(g, c, Infinity, COLORS.path, { alpha: 0.3, width: 1.5 });
      for (const tr of traces) {
        const v = tr.W && tr.W.view;
        if (v && v.samples) drawPath(g, v.samples(), tr.t, ink(), { alpha: tr.alpha ?? 0.35, width: 1.5 });
      }
      const now = frame ? [frame.x, frame.y] : null;
      if (on.ground && header.ground_cols) drawPath(g, S, tNow, COLORS.ground, { dash: [5, 4], width: 1.5, ground: true, turn: frame && frame.site !== undefined ? frame.site : 0 });
      if (on.path) drawPath(g, S, tNow, COLORS.path, { width: 2, now: frame && !frame.landed ? now : null });
      // the events reached by now, with their values
      const reached = (k) => ev[k] && ev[k].t <= tNow * (1 + 1e-9) + 1e-9;
      if (reached("landing")) {
        const p = pointAt(S, ev.landing.t);
        if (p) mark(g, p[0], p[1], COLORS.path, t("lands: {s} km along the ground", { s: km(ev.landing.range / 1e3) }), "landing");
      }
      for (const [k, col] of [["nearest", COLORS.near], ["farthest", COLORS.far]]) {
        if (!reached(k) || ev[k].circle) continue;
        const p = pointAt(S, ev[k].t);
        if (p && ev[k].t > 0) mark(g, p[0], p[1], col, k === "nearest" ? t("lowest: {h} km", { h: km(ev[k].h / 1e3) }) : t("highest: {h} km", { h: km(ev[k].h / 1e3) }), k);
      }
      if (reached("far")) placeLabel(g, t("escapes: {v} km/s left far away", { v: fmt(ev.far.v_inf / 1e3, ".2f") }), 12, H - 34 - captionRoom(), { color: COLORS.path, bold: true, kind: "far", dir: -1 });
      if (mt) {
        const text = mt.h > 50 ? t("tower {h} km", { h: km(mt.h) }) : mt.enlarged ? t("mountain {h} km (enlarged)", { h: fmt(mt.h, ".3f") }) : t("mountain {h} km", { h: fmt(mt.h, ".3f") });
        placeLabel(g, text, mt.peak[0] - textWidth(g, text, false) - 8, mt.peak[1] - 4, { color: COLORS.mountain, kind: "mountain", altX: mt.peak[0] + 8 });
      }
      if (!frame) return;
      const [bx, by] = map.toPx([frame.x, frame.y]);
      if (on.velocity && !frame.landed && frame.vx !== undefined) {
        const s = 12;  // pixels per km/s
        arrow(g, [bx, by], frame.vx * s, -frame.vy * s, COLORS.v, 2.5);
        placeLabel(g, t("velocity: 12 px = 1 km/s"), 12, H - 34 - captionRoom(), { color: COLORS.v, kind: "legend" });
      }
      g.save(); g.fillStyle = COLORS.path; g.strokeStyle = ink(); g.lineWidth = 1;
      g.beginPath(); g.arc(bx, by, 5, 0, 2 * Math.PI); g.fill(); g.stroke(); g.restore();
      cv.__layout.ball = [bx - 5, by - 5, bx + 5, by + 5];
      if (on.ground && header.ground_cols) placeLabel(g, t("dashed: the path seen from the turning ground"), 12, H - 52 - captionRoom(), { color: COLORS.ground, kind: "legend" });
    },
  };
  return api;
}
