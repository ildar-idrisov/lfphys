// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// S04 view (AB4 design lfphys/sources/explore_AB4_2026-12-19_design.md §2.3; step W04): a ball on a thread circling
// under a stand, seen obliquely from the side and a little from above, with the paper circle on the table, the ball's
// shadow straight below it, the light gate at the start (its vertical beam where the run has it: from the paper up to
// its receiver, through the ball's start position; review R-AB4a S-1); beside it the bench seen from above and the
// radius against time. Everything drawn is data of the run: the path is the run's samples (`path`, every 1/60 s of world
// time) revealed as the time reaches them, the ball, its velocity, its acceleration and the thread's tension come with
// each frame, the turns, the gate's interruptions and misses, the cut and the landing are the run's events. The view projects, scales, draws and formats; it computes no
// physics (the radius in the graph and the view from above are the computed positions' horizontal distance from the
// pivot's vertical, a change of coordinates). `canvas.__layout` says what each frame drew where (the scene, the view from
// above, the graph, the labels), for tests/s04_screens.mjs.
//
// The screens' contract (RULES.md §10): `overlays` + `setOverlay`, `setTraces` (earlier points, each from its own
// decoded world, faded), Watch's `setStory({worlds, w})` (the recording's earlier worlds, faded: the cut at four marks),
// `quantSafe`. Lab work draws what Explore draws (nothing hidden); its instruments are readouts, drawn nowhere.
import { t } from "/static/js/i18n.js";
import { css, el, fresh2d, num } from "/static/js/ui.js";

// what the view accepts quantised (registry.view_declarations reads this literal): the path's table t, x, z, y
export const QUANT_SAFE = { "path.s": "u16" };
// the overlays it can toggle (registry.view_declarations reads the ids)
export const OVERLAYS = [
  { id: "path", label: "path", default: true },
  { id: "cone", label: "the cone: h and r", default: true },
  { id: "velocity", label: "velocity", default: false },
  { id: "forces", label: "forces", default: false },
  { id: "top", label: "view from above", default: true },
  { id: "graph", label: "the radius in time", default: true },
];
// i18n-msgids: "path" "the cone: h and r" "velocity" "forces" "view from above" "the radius in time"

const COLORS = { path: "#e8590c", flight: "#7048e8", v: "#2f9e44", g: "#c2255c", T: "#1971c2", ma: "#e8590c",
  gate: "#e03131", steel: "#5f6b7a", wood: "#a0612b", paper: "#fbf7ea", axis: "#868e96" };
const ELEV = 22 * Math.PI / 180;  // the eye's elevation above the horizontal (the projection's, no physics)
const CE = Math.cos(ELEV), SE = Math.sin(ELEV);
const PAD = 16;
// the canvases are rastered on the CPU (willReadFrequently): a layer drawn into a GPU-backed canvas keeps its strokes as
// a growing list that every frame replays, and a software GPU (the tests' SwiftShader) fell to a few frames a second
const CTX = { willReadFrequently: true };

function nice(x) {  // 1, 2 or 5 × 10^k at or below x
  if (!(x > 0)) return 1;
  const p = 10 ** Math.floor(Math.log10(x)), r = x / p;
  return (r >= 5 ? 5 : r >= 2 ? 2 : 1) * p;
}

export function createView(ctx) {
  const on = Object.fromEntries(OVERLAYS.map((o) => [o.id, o.default]));
  const touched = new Set();
  let header = null, swing = cols(), flight = cols(), laps = [], gates = [], cut = null, landing = null, timed = null;
  let traces = [], story = null;
  let clip = null;  // the scene's box while the scene is drawn: its labels stay inside it, clear of the insets

  function cols() { return { t: [], x: [], z: [], y: [] }; }
  function push(c, meta, s) {  // s: n × 4 (t, x, z, y)
    let k = meta.i0 ?? c.t.length;
    for (let j = 0; j + 3 < s.length; j += 4, k++) { c.t[k] = s[j]; c.x[k] = s[j + 1]; c.z[k] = s[j + 2]; c.y[k] = s[j + 3]; }
  }
  function cut2(c, n) { for (const k of Object.keys(c)) c[k].length = n; }

  // --- DOM ---------------------------------------------------------------------------------------------------------
  const cv = el("canvas");
  const wrap = el("div", { class: "canvas-wrap" }, cv);
  const embedded = ctx.screen === "explore" || ctx.screen === "lab";
  const boxes = OVERLAYS.map((o) => {
    const cb = el("input", { type: "checkbox", checked: o.default, "data-overlay": o.id,
      onchange: () => { touched.add(o.id); on[o.id] = cb.checked; redraw(); } });
    return { id: o.id, cb, label: el("label", { class: "check" }, cb, " ", t(o.label)) };
  });
  const narrowWatch = ctx.screen === "watch" && typeof window !== "undefined" && window.innerWidth < 600;
  const toolbar = embedded ? null : narrowWatch
    ? el("details", { class: "toolbar" }, el("summary", { class: "muted" }, t("Show")), boxes.map((b) => b.label))
    : el("div", { class: "toolbar" }, el("span", { class: "muted" }, t("Show")), boxes.map((b) => b.label));
  const center = el("div", { style: { display: "flex", flexDirection: "column", flex: 1, minHeight: 0 } }, toolbar, wrap);
  new ResizeObserver(() => redraw()).observe(cv);
  function redraw() { if (ctx.requestRender) ctx.requestRender(); }

  const ink = () => css("--ink") || "#222", muted = () => css("--muted") || "#888", gridc = () => css("--grid") || "#ddd";
  const panelc = () => css("--panel") || "#f1f3f5", canvasc = () => css("--canvas") || "#fff";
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
  function label(g, text, x, y, { color = null, align = "left", base = "alphabetic", bold = false, size = 13, bg = false } = {}) {
    g.save(); g.font = `${bold ? "600 " : ""}${size}px system-ui, sans-serif`;
    const w = g.measureText(text).width;
    let x0 = align === "right" ? x - w : align === "center" ? x - w / 2 : x;
    const lo = clip ? clip[0] + 2 : 2, hi = clip ? clip[2] - 2 : cv.clientWidth - 2;  // inside the scene (or the canvas)
    x0 = Math.max(lo, Math.min(x0, hi - w));
    if (bg) { g.fillStyle = canvasc(); g.globalAlpha = 0.85; g.fillRect(x0 - 2, y - size + 1, w + 4, size + 4); g.globalAlpha = 1; }
    g.fillStyle = color || ink(); g.textAlign = "left"; g.textBaseline = base; g.fillText(text, x0, y); g.restore();
    const box = [x0, y - size, x0 + w, y + 3];
    if (cv.__layout) cv.__layout.labels.push({ text, box });
    return box;
  }
  const m4 = (x) => num(x, 4);

  // --- the scene: an oblique projection (x right, the height up, z away from the eye drawn upwards by sin ELEV) ------
  function scene() { return (header && header.scene) || { l: 0.5, r0: 0.2, H: 0.52, rb: 0.0127, R: 0.2 }; }
  function extent() {
    // the horizontal extent of everything drawn: the paper circles of this world, the earlier ones and the landings
    let R = scene().R || scene().r0;
    const add = (h) => { if (h && h.scene) R = Math.max(R, h.scene.R || h.scene.r0); };
    if (story) for (const W of story.worlds) add(W.header);
    for (const tr of traces) add(tr.W && tr.W.header);
    const reach = (p) => { if (p) R = Math.max(R, Math.hypot(p.x, p.z) + 0.02); };
    reach(landing);
    if (story) for (const e of story.earlier) reach(e.landing);
    return R + 0.06;
  }
  function makeMap(box) {  // box: [x0, y0, x1, y1] in px
    const sc = scene(), X = extent(), H = sc.H;
    const left = -X - 0.08, right = X;                      // the stand's post on the left
    const top = 0.05, bottom = -H * CE - X * SE - 0.01;      // above the pivot … the paper's near edge
    const w = box[2] - box[0], h = box[3] - box[1];
    const k = Math.max(1e-9, Math.min(w / (right - left), h / (top - bottom)));
    const ox = box[0] + (w - (right - left) * k) / 2 - left * k, oy = box[1] + (h - (top - bottom) * k) / 2 + top * k;
    const P = (x, y, z) => [ox + x * k, oy - (y * CE + z * SE) * k];
    return { k, ox, oy, P, X, left, box };
  }

  // --- the view from above and the graph's boxes -------------------------------------------------------------------
  // a phone's Explore lays its readouts over the stage's top right corner (explore.js): their box in the canvas's px
  const watched = new WeakSet();  // the readouts' box: a change of its size redraws the view (its values grow)
  function readoutsBox() {
    const st = cv.closest(".dm-stage"), ro = st && st.querySelector(":scope > .dm-readouts");
    if (ro && !watched.has(ro)) { watched.add(ro); new ResizeObserver(() => redraw()).observe(ro); }
    if (!ro || !ro.offsetHeight || getComputedStyle(ro).position !== "absolute") return null;
    const a = ro.getBoundingClientRect(), c = cv.getBoundingClientRect();
    return [a.left - c.left, a.top - c.top, a.right - c.left, a.bottom - c.top];
  }
  // wide: the view from above and the graph in a column on the right, the scene beside them; a phone: the view from
  // above in the bottom right corner (under the readouts in Explore), the graph above it where the readouts leave room
  function layoutBoxes(W, H) {
    const phone = W < 600, bottom = H - captionRoom(), isCut = !!(header && header.cut);
    const ro = readoutsBox();
    let topBox = null, graphBox = null, sceneBox;
    if (!phone) {
      const cw = Math.round(Math.min(0.28 * W, 250, 0.5 * bottom));
      let y = 8;
      if (on.top) { topBox = [W - cw - 8, y, W - 8, y + cw]; y += cw + 8; }
      if (on.graph && !isCut) graphBox = [W - cw - 8, y, W - 8, y + Math.max(70, Math.min(130, bottom - y - 8))];
      sceneBox = [PAD, PAD + 18, topBox || graphBox ? W - cw - 24 : W - PAD, bottom - PAD];
    } else {
      const below = ro ? bottom - ro[3] - 8 : bottom;
      const s = Math.round(Math.min(0.32 * W, 130, ro ? below : 0.55 * bottom));
      if (on.top && s >= 64) topBox = [W - s - 4, bottom - s - 4, W - 4, bottom - 4];
      const gTop = ro ? ro[3] + 6 : 6, gBottom = topBox ? topBox[1] - 6 : bottom - 4;
      if (on.graph && !isCut && gBottom - gTop >= 56) graphBox = [W - Math.max(s, 120) - 4, gTop, W - 4, Math.min(gBottom, gTop + 80)];
      const right = ro ? Math.max(140, ro[0] - 4) : (topBox || graphBox ? W - Math.max(s, graphBox ? 120 : 0) - 10 : W - 6);
      sceneBox = [6, 30, right, bottom - 6];
    }
    return { topBox, graphBox, sceneBox, phone, bottom };
  }
  // Watch lays its caption over the bottom of the stage on wide screens: the drawing keeps above it a band of a fixed
  // height, so that the caption covers nothing the run drew (as S03's view)
  function captionRoom() {
    if (ctx.screen !== "watch") return 0;
    const cap = cv.closest(".dm-stage") && cv.closest(".dm-stage").querySelector(".dm-caption");
    if (!cap) return 0;
    const cs = getComputedStyle(cap);
    if (cs.position !== "absolute") return 0;
    const fs = parseFloat(cs.fontSize) || 16, lh = parseFloat(cs.lineHeight) || 1.35 * fs;
    const lines = cv.clientWidth > 900 ? 2 : 3;
    return (parseFloat(cs.bottom) || 0) + (parseFloat(cs.paddingTop) || 0) + (parseFloat(cs.paddingBottom) || 0) + lines * lh + 12;
  }

  // --- drawing parts --------------------------------------------------------------------------------------------------
  function paperAndCircles(g, map, tNow) {
    const sc = scene(), H = sc.H, X = map.X;
    const a = map.P(-X, -H, -X), b = map.P(X, -H, X);
    g.save();
    g.fillStyle = COLORS.paper; g.globalAlpha = 0.9; g.fillRect(a[0], b[1], b[0] - a[0], a[1] - b[1]); g.globalAlpha = 1;
    g.strokeStyle = gridc(); g.lineWidth = 1; g.strokeRect(a[0], b[1], b[0] - a[0], a[1] - b[1]);
    g.restore();
    const circle = (r0, color, alpha = 1, dash = null) => {
      const c = map.P(0, -H, 0);
      g.save(); g.globalAlpha = alpha; g.strokeStyle = color; g.lineWidth = 1.4; if (dash) g.setLineDash(dash);
      g.beginPath(); g.ellipse(c[0], c[1], r0 * map.k, r0 * SE * map.k, 0, 0, 2 * Math.PI); g.stroke(); g.restore();
    };
    if (story) for (const W of story.worlds) if (W !== story.worlds[story.w] && W.header.scene) circle(W.header.scene.r0, muted(), 0.4, [4, 4]);
    for (const tr of traces) if (tr.W && tr.W.header && tr.W.header.scene) circle(tr.W.header.scene.r0, muted(), 0.45, [4, 4]);
    circle(sc.r0, ink());
    // the light gate at the start's mark: its beam vertical through the ball's start position, from the emitter on the
    // paper up to the receiver, held by an arm from a post outside the circle (the run's geometry: header.scene.gate_y)
    const gx = (sc.gate || [1, 0])[0], gz = (sc.gate || [1, 0])[1];
    const gy = sc.gate_y || [-H, -0.5 * Math.sqrt(Math.max(0, sc.l * sc.l - sc.r0 * sc.r0))];
    const bx = gx * sc.r0, bz = gz * sc.r0, post = sc.r0 + Math.min(0.06, 0.5 * (X - sc.r0));
    const foot = map.P(bx, gy[0], bz), head = map.P(bx, gy[1], bz);
    g.save(); g.strokeStyle = muted(); g.lineWidth = 2;
    line(g, map.P(gx * post, gy[0], gz * post), map.P(gx * post, gy[1], gz * post));    // the post outside the circle
    line(g, head, map.P(gx * post, gy[1], gz * post));                                  // the receiver's arm
    g.fillStyle = muted(); g.fillRect(foot[0] - 4, foot[1] - 3, 8, 4); g.fillRect(head[0] - 4, head[1] - 1, 8, 5);
    g.restore();
    g.save(); g.strokeStyle = COLORS.gate; g.globalAlpha = 0.85; g.lineWidth = 1.5; line(g, foot, [head[0], head[1] + 4]); g.restore();
    // its name by the receiver where the scene has room (on a phone the gate's display at the top left names it)
    g.save(); g.font = "12px system-ui, sans-serif"; const gw = g.measureText(t("light gate")).width; g.restore();
    const room = (clip ? clip[2] : cv.clientWidth) - head[0] - 6, wide = (clip ? clip[2] - clip[0] : cv.clientWidth) >= 360;
    if (wide && room >= gw) label(g, t("light gate"), head[0] + 6, head[1] - 4, { color: COLORS.gate, size: 12, bg: true });
    else if (wide) label(g, t("light gate"), head[0] - 6, head[1] - 4, { color: COLORS.gate, size: 12, align: "right", bg: true });
    if (header && header.cut) {  // the four marks of the cut, the chosen one bold
      const sx = (sc.sense || [0, 1]);
      for (const m of [0, 90, 180, 270]) {
        const a1 = m * Math.PI / 180, ux = gx * Math.cos(a1) + sx[0] * Math.sin(a1), uz = gz * Math.cos(a1) + sx[1] * Math.sin(a1);
        const q0 = map.P(ux * (sc.r0 - 0.012), -H, uz * (sc.r0 - 0.012)), q1 = map.P(ux * (sc.r0 + 0.012), -H, uz * (sc.r0 + 0.012));
        const chosen = m === header.cut.mark;
        g.save(); g.strokeStyle = chosen ? ink() : muted(); g.lineWidth = chosen ? 2.5 : 1.2; line(g, q0, q1); g.restore();
        if (m !== 0) label(g, `${m}°`, q1[0] + (ux >= 0 ? 4 : -4), q1[1] + (uz > 0.5 ? -4 : 12), { color: chosen ? ink() : muted(), size: 12, align: ux >= 0 ? "left" : "right" });
      }
    }
  }
  function stand(g, map) {
    const sc = scene(), H = sc.H, xp = map.left + 0.03;
    const foot = map.P(xp, -H, 0), topP = map.P(xp, 0.03, 0), piv = map.P(0, 0, 0), arm = map.P(xp, 0, 0);
    g.save(); g.strokeStyle = muted(); g.lineWidth = 5; g.lineCap = "round"; line(g, foot, topP); g.lineWidth = 4; line(g, arm, piv);
    g.fillStyle = muted(); g.fillRect(foot[0] - 14, foot[1] - 3, 28, 6);
    g.fillStyle = ink(); g.beginPath(); g.arc(piv[0], piv[1], 3.5, 0, 2 * Math.PI); g.fill(); g.restore();
  }
  function ballAt(g, map, x, y, z, kind, alpha = 1) {
    const sc = scene(), p = map.P(x, y, z), rad = Math.max(4, sc.rb * map.k);
    const sh = map.P(x, -sc.H, z);  // its shadow straight below on the paper
    g.save(); g.globalAlpha = 0.35 * alpha; g.fillStyle = ink(); g.beginPath(); g.ellipse(sh[0], sh[1], rad, rad * SE, 0, 0, 2 * Math.PI); g.fill(); g.restore();
    g.save(); g.globalAlpha = alpha;
    const grd = g.createRadialGradient(p[0] - rad / 3, p[1] - rad / 3, rad / 5, p[0], p[1], rad);
    const base = kind === "wood" ? COLORS.wood : COLORS.steel;
    grd.addColorStop(0, "#ffffff"); grd.addColorStop(0.35, base); grd.addColorStop(1, "#222");
    g.fillStyle = grd; g.beginPath(); g.arc(p[0], p[1], rad, 0, 2 * Math.PI); g.fill(); g.restore();
    return p;
  }

  // --- the view from above (x right, z up): its geometry, its fixed part and its moving part ---------------------------
  function topGeom(box) {
    const X = extent(), w = box[2] - box[0], h = box[3] - box[1], k = Math.min(w, h - 16) / (2 * X);
    const cx = (box[0] + box[2]) / 2, cy = box[1] + 16 + (h - 16) / 2;
    return { box, w, h, k, cx, cy, P: (x, z) => [cx + x * k, cy - z * k] };
  }
  function topBack(g, G) {
    const sc = scene(), { box, w, h, k, cx, cy, P } = G;
    g.save();
    g.fillStyle = COLORS.paper; g.globalAlpha = 0.95; g.fillRect(box[0], box[1], w, h); g.globalAlpha = 1;
    g.strokeStyle = gridc(); g.lineWidth = 1; g.strokeRect(box[0] + 0.5, box[1] + 0.5, w - 1, h - 1);
    g.restore();
    label(g, t("from above"), box[0] + 6, box[1] + 13, { color: muted(), size: 12 });
    const circ = (r0, color, alpha = 1, dash = null) => {
      g.save(); g.globalAlpha = alpha; g.strokeStyle = color; g.lineWidth = 1.2; if (dash) g.setLineDash(dash);
      g.beginPath(); g.arc(cx, cy, r0 * k, 0, 2 * Math.PI); g.stroke(); g.restore();
    };
    for (const tr of traces) if (tr.W && tr.W.header && tr.W.header.scene) circ(tr.W.header.scene.r0, muted(), 0.4, [3, 3]);
    circ(sc.r0, ink());
    // the light gate's vertical beam is a point seen from above, its receiver's arm reaching it from outside the circle
    const gx = (sc.gate || [1, 0])[0], gz = (sc.gate || [1, 0])[1], bm = P(gx * sc.r0, gz * sc.r0);
    g.save(); g.strokeStyle = muted(); g.lineWidth = 1.5; line(g, bm, P(gx * (sc.r0 + 0.04), gz * (sc.r0 + 0.04))); g.restore();
    g.save(); g.fillStyle = COLORS.gate; g.beginPath(); g.arc(bm[0], bm[1], 2.5, 0, 2 * Math.PI); g.fill(); g.restore();
    g.save(); g.fillStyle = ink(); g.beginPath(); g.arc(cx, cy, 2, 0, 2 * Math.PI); g.fill(); g.restore();  // under the pivot
    cv.__layout.top = box;
  }
  function polyline(g, pts, color, width, alpha = 1, dash = null) {
    if (pts.length < 2) return;
    g.save(); g.strokeStyle = color; g.globalAlpha = alpha; g.lineWidth = width; g.lineJoin = "round"; if (dash) g.setLineDash(dash);
    g.beginPath(); g.moveTo(pts[0][0], pts[0][1]);
    for (let i = 1; i < pts.length; i++) g.lineTo(pts[i][0], pts[i][1]);
    g.stroke(); g.restore();
  }
  // the flight after a cut (a few samples: drawn in every frame), from the cut point to the frame's position
  function flightPts(proj, f, tNow) {
    if (!cut || !(tNow >= cut.t)) return [];
    const pts = [proj(cut.x, cut.y, cut.z)];
    for (let i = 0; i < flight.t.length && flight.t[i] !== undefined && flight.t[i] <= tNow + 1e-9; i++) pts.push(proj(flight.x[i], flight.y[i], flight.z[i]));
    if (f) pts.push(proj(f.x, f.y, f.z));
    return pts;
  }
  function topFront(g, G, f, tNow) {
    const sc = scene(), { box, w, k, P } = G;
    if (story) for (const e of story.earlier) {
      const pts = [];
      for (let i = 0; i < e.flight.t.length; i++) pts.push(P(e.flight.x[i], e.flight.z[i]));
      polyline(g, pts, COLORS.flight, 1.5, 0.45);
      if (e.landing) { const q = P(e.landing.x, e.landing.z); g.save(); g.globalAlpha = 0.6; g.fillStyle = COLORS.flight; g.beginPath(); g.arc(q[0], q[1], 3, 0, 2 * Math.PI); g.fill(); g.restore(); }
    }
    for (const tr of traces) {  // the earlier points' landings
      const ps = tr.W && tr.W.view && tr.W.view.paths ? tr.W.view.paths() : null;
      if (ps && ps.landing && ps.landing.t <= tr.t + 1e-9) { const q = P(ps.landing.x, ps.landing.z); g.save(); g.globalAlpha = 0.6; g.fillStyle = ink(); g.beginPath(); g.arc(q[0], q[1], 2.5, 0, 2 * Math.PI); g.fill(); g.restore(); }
    }
    const flying = f && f.cut;
    if (on.path) {
      const n = shownSamples(swing, cut ? Math.min(tNow, cut.t) : tNow);
      const end = f && !flying ? [f.x, f.z] : (cut && tNow >= cut.t ? [cut.x, cut.z] : null);
      if (n && end) polyline(g, [P(swing.x[n - 1], swing.z[n - 1]), P(end[0], end[1])], COLORS.path, 1.5, 0.9);
      polyline(g, flightPts((x, y, z) => P(x, z), f, tNow), COLORS.flight, 2);
    }
    if (cut && tNow >= cut.t && on.velocity) {  // the velocity at the cut, as computed, dashed along its line
      const p = P(cut.x, cut.z), sv = 0.18 * (w / 2) / Math.max(1e-9, Math.hypot(cut.vx, cut.vz));
      g.save(); g.setLineDash([4, 3]); g.strokeStyle = COLORS.v; g.globalAlpha = 0.7;
      line(g, p, [p[0] + cut.vx * sv * 3, p[1] - cut.vz * sv * 3]); g.restore();
    }
    if (landing && landing.t <= tNow + 1e-9) {
      const q = P(landing.x, landing.z);
      g.save(); g.strokeStyle = COLORS.flight; g.lineWidth = 2; line(g, [q[0] - 4, q[1] - 4], [q[0] + 4, q[1] + 4]); line(g, [q[0] - 4, q[1] + 4], [q[0] + 4, q[1] - 4]); g.restore();
    }
    if (f) {
      const p = P(f.x, f.z), kind = header && header.ball ? header.ball.id : "steel";
      g.save(); g.fillStyle = kind === "wood" ? COLORS.wood : COLORS.steel; g.beginPath(); g.arc(p[0], p[1], Math.max(3, sc.rb * k), 0, 2 * Math.PI); g.fill(); g.restore();
      if (on.velocity && !f.landed) {
        const vh = Math.hypot(f.vx, f.vz), sv = 0.22 * (w / 2) / Math.max(1e-9, vScale());
        arrow(g, p, f.vx * sv, -f.vz * sv, COLORS.v, 2);
        if (vh > 0) cv.__layout.topV = { px: vh * sv };
      }
    }
    // a scale bar: 1, 2 or 5 × 10ⁿ cm, about a quarter of the box
    const bar = nice((0.25 * w) / k), bx = box[2] - 8 - bar * k, by = box[3] - 8;
    g.save(); g.strokeStyle = ink(); g.lineWidth = 2; line(g, [bx, by], [bx + bar * k, by]); g.restore();
    label(g, bar >= 0.01 ? t("{d} cm", { d: num(100 * bar, 3) }) : t("{d} mm", { d: num(1000 * bar, 3) }), bx + bar * k, by - 7, { color: muted(), size: 11, align: "right", bg: true });
  }
  function vScale() {  // m/s: the largest speed of the world (the start's), for the arrows' scale
    const s = header && header.scene;
    return s && header.T_c ? 2 * Math.PI * s.r0 / header.T_c : 1;
  }

  // --- the radius against time: its scales change in steps (10 s; 1, 2, 5 × 10ⁿ mm), so its line is drawn once ---------
  function niceUp(x) {  // 1, 2 or 5 × 10^k at or above x
    const p = 10 ** Math.floor(Math.log10(x)), r = x / p;
    return (r <= 1 ? 1 : r <= 2 ? 2 : r <= 5 ? 5 : 10) * p;
  }
  function graphGeom(box) {
    const sc = scene(), n = swing.t.length;
    const tLast = n ? swing.t[n - 1] : 0;
    const tMax = Math.max(10, Math.ceil(tLast / 10 + 1e-9) * 10);
    let lo = 0;
    for (let i = 0; i < n; i++) lo = Math.min(lo, 1000 * (Math.hypot(swing.x[i], swing.z[i]) - sc.r0));
    const span = niceUp(Math.max(1, -lo * 1.1));  // mm below r₀
    const x0 = box[0] + 30, x1 = box[2] - 6, y0 = box[1] + 24, y1 = box[3] - 14;
    return { box, tMax, span, x0, x1, y0, y1, X: (tt) => x0 + (x1 - x0) * tt / tMax, Y: (d) => y0 + (y1 - y0) * (-d / span),
             R: (i) => 1000 * (Math.hypot(swing.x[i], swing.z[i]) - sc.r0) };
  }
  function graphBack(g, G) {
    const { box, tMax, span, x0, x1, y0, y1, Y } = G, w = box[2] - box[0], h = box[3] - box[1];
    g.save(); g.fillStyle = panelc(); g.globalAlpha = 0.92; g.fillRect(box[0], box[1], w, h); g.globalAlpha = 1;
    g.strokeStyle = gridc(); g.strokeRect(box[0] + 0.5, box[1] + 0.5, w - 1, h - 1); g.restore();
    label(g, t("r − r₀, mm"), box[0] + 6, box[1] + 12, { color: muted(), size: 11 });
    g.save(); g.strokeStyle = gridc(); line(g, [x0, Y(0)], [x1, Y(0)]); line(g, [x0, y0], [x0, y1]); g.restore();
    label(g, "0", x0 - 4, Y(0) + 4, { color: muted(), size: 10, align: "right" });
    label(g, `−${num(span, 2)}`, x0 - 4, y1 + 3, { color: muted(), size: 10, align: "right" });
    label(g, t("{t} s", { t: num(tMax, 3) }), x1, box[3] - 3, { color: muted(), size: 10, align: "right" });
    cv.__layout.graph = box;
  }

  // --- the paths, accumulated in layers of their own ---------------------------------------------------------------------
  // A turn holds 60 samples and a point up to 2 500: stroked anew in every frame (the scene, the view from above, the
  // graph, and the earlier points' traces) they slow a software renderer to a crawl as the run goes on. So the swing's
  // path is drawn once into a layer and only its new samples are added frame by frame; the layer is drawn over again
  // only when a scale, the layout, an overlay or the world changes or the time goes back. Every vertex is a computed
  // sample, as before; only the drawing is kept.
  const layers = { main: { cv: null, sig: "", n: {} }, trace: { cv: null, sig: "", n: {} } };
  let worldSeq = 0;
  function layerOf(L, W, H, dpr, sig) {
    if (!L.cv) L.cv = document.createElement("canvas");
    const pw = Math.round(W * dpr), ph = Math.round(H * dpr);
    if (L.cv.width !== pw || L.cv.height !== ph || L.sig !== sig) {
      L.cv.width = pw; L.cv.height = ph; L.sig = sig; L.n = {};
      L.g = fresh2d(L.cv.getContext("2d", CTX), dpr);
      L.g.clearRect(0, 0, W, H);
    }
    return L;
  }
  function shownSamples(c, tt) {
    let n = 0;
    while (n < c.t.length && c.t[n] !== undefined && c.t[n] <= tt + 1e-9) n++;
    return n;
  }
  // add samples [L.n[key] − 1, n) of c to the layer as one polyline (projected by proj), or redraw the layer when a
  // polyline would shrink (the time went back)
  function extend(L, key, c, n, proj, color, width) {
    const had = L.n[key] || 0;
    if (n < had) return false;
    if (n - had >= 1 && n >= 2) {
      const pts = [];
      for (let i = Math.max(0, had - 1); i < n; i++) pts.push(proj(c, i));
      polyline(L.g, pts, color, width);
    }
    L.n[key] = n;
    return true;
  }

  // Watch: the recording's earlier worlds (the cut at other marks), read from their own messages: nothing computed
  function worldOf(W) {
    const sw = cols(), fl = cols();
    let ld = null;
    for (const m of W.viewMsgs || []) {
      const meta = m.meta;
      if (meta.type === "path" && m.blobs && m.blobs.s) push(meta.body === "flight" ? fl : sw, meta, m.blobs.s);
      else if (meta.type === "event" && meta.kind === "landing") ld = { ...meta.data, t: meta.t };
    }
    return { swing: sw, flight: fl, landing: ld };
  }

  // --- the view's API -----------------------------------------------------------------------------------------------
  const api = {
    center,
    quantSafe: QUANT_SAFE,
    overlays: OVERLAYS.map((o) => ({ ...o, label: t(o.label) })),
    setOverlay(id, v) { touched.add(id); on[id] = !!v; const b = boxes.find((x) => x.id === id); if (b) b.cb.checked = !!v; redraw(); },
    setTraces(list) { traces = list || []; redraw(); },
    setStory(s) {
      if (!s || !s.worlds || !s.worlds.length) { story = null; redraw(); return; }
      const w = Math.max(0, Math.min(s.w | 0, s.worlds.length - 1));
      if (!story || story.worlds !== s.worlds) story = { worlds: s.worlds, w, all: s.worlds.map(worldOf) };
      story.w = w; story.earlier = story.all.slice(0, w).filter((e) => e.landing);
      redraw();
    },
    paths() { return { swing, flight, landing }; },
    reset() { header = null; swing = cols(); flight = cols(); laps = []; gates = []; cut = landing = timed = null; worldSeq++; },
    snapshot() { return { ns: swing.t.length, nf: flight.t.length, nl: laps.length, ng: gates.length, cut, landing, timed }; },
    restore(k) { cut2(swing, k.ns); cut2(flight, k.nf); laps.length = k.nl; gates.length = k.ng || 0; cut = k.cut; landing = k.landing; timed = k.timed; worldSeq++; },
    onHeader(h) {
      header = h; swing = cols(); flight = cols(); laps = []; gates = []; cut = landing = timed = null; worldSeq++;
      // the cut is told from above and without the graph unless the experimenter chose otherwise
      if (!touched.has("graph")) { on.graph = !h.cut; const b = boxes.find((x) => x.id === "graph"); if (b) b.cb.checked = on.graph; }
    },
    onMessage(meta, blobs) {
      if (meta.type === "path" && blobs && blobs.s) push(meta.body === "flight" ? flight : swing, meta, blobs.s);
      else if (meta.type === "event" && meta.kind === "lap") laps.push({ ...meta.data, t: meta.t });
      else if (meta.type === "event" && meta.kind === "gate") gates.push({ ...meta.data, t: meta.t });
      else if (meta.type === "event" && meta.kind === "cut") cut = { ...meta.data, t: meta.t };
      else if (meta.type === "event" && meta.kind === "landing") landing = { ...meta.data, t: meta.t };
      else if (meta.type === "event" && meta.kind === "timed") timed = { ...meta.data, t: meta.t };
    },
    help() {
      return el("div", {},
        el("p", {}, t("The bench is seen from the side and a little from above: the ball's shadow straight below it shows where it is over the paper. The small square shows the bench from above.")),
        el("p", {}, t("The arrows are the computed velocity, the weight, the thread's tension and the ball's mass times its acceleration, each to the scale written next to it.")),
        el("p", {}, t("The light gate's beam is the red vertical line at the start's mark, from the paper up to its receiver. Its timer's last period is written at the top left; once the shrinking circle carries the ball clear of the beam, nearer the axis, the timer keeps its last period.")));
    },
    render(frame) {
      const dpr = Math.min(window.devicePixelRatio || 1, 2), W = cv.clientWidth, H = cv.clientHeight;
      if (!W || !H) return;
      if (cv.width !== Math.round(W * dpr) || cv.height !== Math.round(H * dpr)) { cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); }
      const g = fresh2d(cv.getContext("2d", CTX), dpr);
      g.fillStyle = canvasc(); g.fillRect(0, 0, W, H);
      cv.__layout = { labels: [] };
      if (!header) return;
      const f = frame && frame.x !== undefined ? frame : null;
      const tNow = frame && frame.t !== undefined ? frame.t : Infinity;
      const L = layoutBoxes(W, H);
      // the scene's box leaves the insets' corners free: on a phone the scene shrinks to the width beside them
      const sb = L.sceneBox.slice();
      const map = makeMap(sb);
      cv.__layout.scene = sb;
      // the scene's labels may use the gap before the insets (a wide screen) but never reach them
      const ins = [L.topBox, L.graphBox].filter(Boolean).map((b) => b[0]);
      clip = [sb[0], sb[1], L.phone ? sb[2] + 4 : (ins.length ? Math.min(...ins) - 4 : W - 2), sb[3]];
      // the ball's name (top left)
      const bl = header.ball || {};
      label(g, bl.label ? t(bl.label) : "", 10, 16, { color: muted() });
      paperAndCircles(g, map, tNow);
      stand(g, map);
      const sc = scene();
      const TG = L.topBox ? topGeom(L.topBox) : null, GG = L.graphBox ? graphGeom(L.graphBox) : null;
      clip = null;
      if (GG) graphBack(g, GG);
      if (TG) topBack(g, TG);
      clip = [sb[0], sb[1], L.phone ? sb[2] + 4 : (ins.length ? Math.min(...ins) - 4 : W - 2), sb[3]];
      // the paths: the earlier points' (faded) and this world's swing, from their layers
      const geomSig = `${W}x${H}@${dpr}|${map.k.toFixed(5)},${map.ox.toFixed(2)},${map.oy.toFixed(2)}|${L.topBox}|${L.graphBox}`
        + `|${TG ? TG.k.toFixed(5) : ""}|${GG ? `${GG.tMax},${GG.span}` : ""}|${on.path}${on.top}${on.graph}`;
      const P3 = (c, i) => map.P(c.x[i], c.y[i], c.z[i]), PT = TG ? (c, i) => TG.P(c.x[i], c.z[i]) : null;
      const trs = traces.filter((tr) => tr.W && tr.W.view && tr.W.view.paths);
      if (on.path && trs.length) {
        const sigT = geomSig + "|" + trs.map((tr) => tr.key || tr.label || "").join(";");
        let Lt = layerOf(layers.trace, W, H, dpr, sigT), ok = true;
        const draw = () => trs.forEach((tr, j) => {
          const ps = tr.W.view.paths();
          ok = extend(Lt, `s${j}`, ps.swing, shownSamples(ps.swing, tr.t), P3, ink(), 1) && ok;
          if (PT) ok = extend(Lt, `t${j}`, ps.swing, shownSamples(ps.swing, tr.t), PT, ink(), 1) && ok;
        });
        draw();
        if (!ok) { layers.trace.sig = ""; Lt = layerOf(layers.trace, W, H, dpr, sigT); ok = true; draw(); }
        g.save(); g.globalAlpha = 0.4; g.setTransform(1, 0, 0, 1, 0, 0); g.drawImage(Lt.cv, 0, 0); g.restore();
        for (const tr of trs) {  // their flights after a cut: a few samples each
          const ps = tr.W.view.paths(), pts = [];
          for (let i = 0; i < ps.flight.t.length && ps.flight.t[i] <= tr.t + 1e-9; i++) pts.push(map.P(ps.flight.x[i], ps.flight.y[i], ps.flight.z[i]));
          polyline(g, pts, ink(), 1.5, tr.alpha ?? 0.35);
        }
      }
      for (const tr of trs) if (tr.label) label(g, tr.label, W - 10, 16 + 16 * (1 + trs.indexOf(tr)), { color: muted(), align: "right", size: 12 });
      if (story) for (const e of story.earlier) {
        const pts = [];
        for (let i = 0; i < e.flight.t.length; i++) pts.push(map.P(e.flight.x[i], e.flight.y[i], e.flight.z[i]));
        polyline(g, pts, COLORS.flight, 1.5, 0.4);
      }
      const nSw = shownSamples(swing, cut ? Math.min(tNow, cut.t) : tNow);
      if (on.path || GG) {
        let Lm = layerOf(layers.main, W, H, dpr, geomSig + "|" + worldSeq), ok = true;
        const draw = () => {
          if (on.path) ok = extend(Lm, "s", swing, nSw, P3, COLORS.path, 1.6) && ok;
          if (on.path && PT) ok = extend(Lm, "t", swing, nSw, PT, COLORS.path, 1.5) && ok;
          if (GG) ok = extend(Lm, "g", swing, nSw, (c, i) => [GG.X(c.t[i]), GG.Y(GG.R(i))], COLORS.path, 1.5) && ok;
        };
        draw();
        if (!ok) { layers.main.sig = ""; Lm = layerOf(layers.main, W, H, dpr, geomSig + "|" + worldSeq); ok = true; draw(); }
        g.save(); g.globalAlpha = 0.9; g.setTransform(1, 0, 0, 1, 0, 0); g.drawImage(Lm.cv, 0, 0); g.restore();
      }
      const piv = map.P(0, 0, 0);
      const flying = f && f.cut;
      // the cone: the axis, h and r at the ball's position now
      if (on.cone && f && !flying) {
        const yb = f.y, rnow = Math.hypot(f.x, f.z);
        const foot = map.P(0, -sc.H, 0), axb = map.P(0, yb, 0), bp = map.P(f.x, f.y, f.z);
        g.save(); g.strokeStyle = COLORS.axis; g.setLineDash([5, 4]); g.lineWidth = 1; line(g, piv, foot); g.restore();
        g.save(); g.strokeStyle = ink(); g.lineWidth = 1.2; g.setLineDash([2, 3]); line(g, axb, bp); g.restore();
        // h beside the axis on the side away from the thread (the ball's side of the axis on the screen)
        const left = bp[0] > axb[0];
        const hb = label(g, t("h = {h} m", { h: m4(-yb) }), axb[0] + (left ? -6 : 6), (piv[1] + axb[1]) / 2, { align: left ? "right" : "left", size: 12, bg: true });
        const rb = label(g, t("r = {r} m", { r: m4(rnow) }), (axb[0] + bp[0]) / 2, axb[1] - 6, { align: "center", size: 12, bg: true });
        cv.__layout.cone = { h: hb, r: rb };
      }
      if (on.path) {  // the path's newest piece, from its last sample to the frame's position; the flight after a cut
        const end = f && !flying ? [f.x, f.y, f.z] : (cut && tNow >= cut.t ? [cut.x, cut.y, cut.z] : null);
        if (nSw && end) polyline(g, [P3(swing, nSw - 1), map.P(end[0], end[1], end[2])], COLORS.path, 1.6, 0.9);
        polyline(g, flightPts((x, y, z) => map.P(x, y, z), f, tNow), COLORS.flight, 2);
      }
      if (landing && landing.t <= tNow + 1e-9) {
        const q = map.P(landing.x, -sc.H, landing.z);
        g.save(); g.strokeStyle = COLORS.flight; g.lineWidth = 2; line(g, [q[0] - 5, q[1] - 3], [q[0] + 5, q[1] + 3]); line(g, [q[0] - 5, q[1] + 3], [q[0] + 5, q[1] - 3]); g.restore();
        cv.__layout.landing = label(g, t("{d} cm from the cut", { d: num(100 * landing.flown, 3) }), q[0] + 8, q[1] + 14, { color: COLORS.flight, size: 12, bg: true });
      }
      if (f) {
        // the thread from the pivot to the ball's top (cut: a loose end hangs from the pivot)
        const rr = Math.hypot(f.x, f.y, f.z) || 1, top = 1 - sc.rb / rr;
        g.save(); g.strokeStyle = ink(); g.lineWidth = 1.2;
        if (!flying) line(g, piv, map.P(f.x * top, f.y * top, f.z * top));
        else line(g, piv, map.P(0, -0.05, 0));
        g.restore();
        const kind = bl.id || "steel";
        const bp = ballAt(g, map, f.x, f.y, f.z, kind);
        if (on.velocity && !f.landed) {  // the velocity projected as the scene is, 60 px for the start's speed
          const sv = 60 / Math.max(1e-9, vScale());
          arrow(g, bp, f.vx * sv, -(f.vy * CE + f.vz * SE) * sv, COLORS.v, 2.5);
          label(g, t("v = {v} m/s", { v: num(Math.hypot(f.vx, f.vy, f.vz), 3) }), bp[0] + 8, bp[1] - 10, { color: COLORS.v, size: 12, bg: true });
        }
        if (on.forces && !f.landed && header.weight) {
          const sf = 50 / header.weight;  // px per newton: the weight is 50 px
          const proj = (vx, vy, vz) => { const q = map.P(vx, vy, vz), o = map.P(0, 0, 0); return [(q[0] - o[0]) / map.k, (q[1] - o[1]) / map.k]; };
          const wv = proj(0, -header.weight, 0);
          arrow(g, bp, wv[0] * sf, wv[1] * sf, COLORS.g, 2.2);
          // a quantity's symbol is no word: drawn as it is, never through t() (the msgid "T" is the tesla, «Тл»)
          label(g, "mg", bp[0] + 6, bp[1] + header.weight * sf * CE, { color: COLORS.g, size: 12 });
          if (!flying && f.T) {
            const u = [-f.x / rr, -f.y / rr, -f.z / rr], tv = proj(u[0] * f.T, u[1] * f.T, u[2] * f.T);
            arrow(g, bp, tv[0] * sf, tv[1] * sf, COLORS.T, 2.2);
            label(g, "T", bp[0] + tv[0] * sf + 6, bp[1] + tv[1] * sf, { color: COLORS.T, size: 12 });
          }
          const mass = header.ball ? header.ball.m : 0, av = proj(mass * f.ax, mass * f.ay, mass * f.az);
          arrow(g, bp, av[0] * sf, av[1] * sf, COLORS.ma, 2.2);
          label(g, "ma", bp[0] + av[0] * sf + 6, bp[1] + av[1] * sf + 12, { color: COLORS.ma, size: 12 });
          label(g, t("forces: {n} N = 50 px", { n: num(header.weight, 3) }), 10, 34, { color: muted(), size: 12 });
        }
      }
      // the turns: the ball's centre back over its start's mark (the run's own)
      const k = f && f.meas ? f.meas.turns : laps.length;
      const yT = on.forces ? 52 : 34;
      if (k !== undefined && !(header.cut && cut && tNow >= cut.t)) {
        const last = laps.filter((x) => x.t <= tNow + 1e-9).slice(-1)[0];
        const text = last ? t("turn {k}: {T} s", { k: String(k), T: num(last.T, 5) }) : t("turns: {k}", { k: String(k || 0) });
        cv.__layout.turns = label(g, text, 10, yT, { color: muted(), size: 12 });
      }
      // the light gate's timer: its last period and the turn it ends, and whether the ball still reaches the beam
      // (a narrow scene: the reading alone, «kept» once the ball misses the beam; a wide one: the pass it ends, and why kept)
      if (!header.cut) {
        const seen = gates.filter((x) => x.t <= tNow + 1e-9), shown = seen.filter((x) => x.hit && x.T !== null && x.T !== undefined).slice(-1)[0];
        const lastG = seen.slice(-1)[0], away = !!(lastG && !lastG.hit), wideS = (clip ? clip[2] - clip[0] : W) >= 360;
        const T5 = shown ? num(shown.T, 5) : "";
        const text = !shown ? t("light gate: —") : wideS ? t("light gate: {T} s (pass {k})", { T: T5, k: String(shown.k) })
          : away ? t("light gate: {T} s (kept)", { T: T5 }) : t("light gate: {T} s", { T: T5 });
        cv.__layout.gate = label(g, text, 10, yT + 18, { color: COLORS.gate, size: 12, bg: true });
        if (away && wideS) label(g, t("kept: the ball passes between the beam and the axis"), 10, yT + 33, { color: COLORS.gate, size: 11, bg: true });
      }
      clip = null;
      if (TG) topFront(g, TG, f, tNow);
    },
  };
  return api;
}
