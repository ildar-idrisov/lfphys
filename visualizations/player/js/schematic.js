// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// The circuit worlds' schematic (EX3 step F-S; design lfphys/sources/explore_EX3_electricity_2026-11-29_design.md §1.4,
// §3.1, §6): a bench drawn by the world as standard symbols (IEC 60617 style, our own drawing) on a grid, its slots
// (an element, a meter's placement, a switch) chosen by the point shown, each branch's current with its value and
// direction, the wires' widths the current on the screen's one fixed scale, the nodes' voltages on request, the meters
// where the slot puts them (a wrong placement is a wrong drawing), the lamp's glass in the colour and brightness the
// world computed, and an «inside the wire» window of the electrons at the positions the world computed.
//
// Drawing only: every current, voltage, colour and position is the run's. What the schematic derives is bookkeeping
// that a drawing needs and that the tests check: which drawn points are one electrical node (the wires join them), the
// node's name from the circuit computed (the parts' terminals), the drawing against that circuit (a part drawn on other
// nodes than it was computed on, a computed element not drawn: listed, and said on the drawing), and the current of each
// drawn wire from the parts' currents by Kirchhoff's current law on the wire's tree (a node's currents that do not add
// up to zero: listed). A current is never drawn as particles moving at a display speed (design §3.1).
//
// A layout (a world's web/view.js declares it):
//   { points: {name: [x, y], …}           grid units, y down
//     parts: [{id, kind, from, to | pins: {pin: point}, at (ground), label?, value?, arrow?, side?, closed?}, …]
//            label: the part's designator («R1», «C», «QA»), drawn as written (a text {$t} rendered); value: «10 Ω»,
//            its numbers and units in the viewer's language (displayText)
//     wires: [{id?, path: [point | [x, y], …], element?, arrow?}, …]   a wire joins the named points of its path into
//            one node; with `element` it is that computed element (a resistive lead): its two ends stay two nodes
//     probes: [{id: "CH1", at: point, color?}],  netLabels: {net: point},  undrawn: [element ids not drawn]
//     slots: {slot: {default?, choices: {choice: {points?, parts?, wires?, probes?, netLabels?, undrawn?}}}}
//     scale: {I: <A at the full width>}, margin?: grid units kept around the points for the labels (1.1) }
// compose(layout, {slot: choice}) is the bench of one point; a part's current is the state's i[id] from its first
// terminal through it to its second (lfphys.theories.approx.circuits' convention), a multi-terminal part's i["id.pin"]
// the current into that pin.
import { lang, t } from "./i18n.js";
import { css, el, fill, fmt, fresh2d } from "./ui.js";

// the kinds drawn and their pins (two-terminal parts: from → to)
export const KINDS = {
  resistor: ["from", "to"], lamp: ["from", "to"], battery: ["from", "to"], dc_source: ["from", "to"],
  ac_source: ["from", "to"], switch: ["from", "to"], capacitor: ["from", "to"], capacitor_polar: ["from", "to"],
  inductor: ["from", "to"], diode: ["from", "to"], fuse: ["from", "to"], ammeter: ["from", "to"],
  voltmeter: ["from", "to"], ohmmeter: ["from", "to"], box: ["from", "to"],
  mosfet: ["d", "g", "s"], transformer: ["a1", "b1", "a2", "b2"], ground: ["at"],
};
const METER_LETTER = { ammeter: "A", voltmeter: "V", ohmmeter: "Ω" };

// the pins of a part: [[pin, point], …]
export function pinsOf(part) {
  const names = KINDS[part.kind];
  if (!names) throw new Error(`schematic: unknown kind ${part.kind} (${part.id})`);
  if (part.kind === "ground") return [["at", part.at]];
  if (names.length === 2) return [["from", part.from], ["to", part.to]];
  return names.map((p) => [p, (part.pins || {})[p]]);
}

// --- composing a point's bench from its slots ---------------------------------------------------------------------------
export function compose(layout, choices = {}) {
  const L = { points: { ...(layout.points || {}) }, parts: [...(layout.parts || [])], wires: [...(layout.wires || [])],
              probes: [...(layout.probes || [])], netLabels: { ...(layout.netLabels || {}) },
              undrawn: [...(layout.undrawn || [])], scale: { ...(layout.scale || {}) }, chosen: {},
              margin: layout.margin };
  for (const [slot, def] of Object.entries(layout.slots || {})) {
    const names = Object.keys(def.choices || {});
    const c = choices[slot] !== undefined ? String(choices[slot]) : def.default !== undefined ? def.default : names[0];
    const alt = (def.choices || {})[c];
    if (!alt) throw new Error(`schematic: the slot ${slot} has no choice ${c} (${names.join(", ")})`);
    L.chosen[slot] = c;
    Object.assign(L.points, alt.points || {});
    L.parts.push(...(alt.parts || [])); L.wires.push(...(alt.wires || [])); L.probes.push(...(alt.probes || []));
    Object.assign(L.netLabels, alt.netLabels || {}); L.undrawn.push(...(alt.undrawn || []));
  }
  const ids = new Set();
  for (const p of L.parts) {
    if (ids.has(p.id)) throw new Error(`schematic: two parts named ${p.id}`);
    ids.add(p.id);
    for (const [pin, pt] of pinsOf(p)) if (!(pt in L.points)) throw new Error(`schematic: ${p.id}.${pin} at an unknown point ${pt}`);
  }
  L.wires.forEach((w, k) => {
    if (!w.id) w = L.wires[k] = { ...w, id: `w${k}` };
    for (const q of w.path) if (!Array.isArray(q) && !(q in L.points)) throw new Error(`schematic: wire ${w.id} through an unknown point ${q}`);
    if (w.path.filter((q) => !Array.isArray(q)).length < 2) throw new Error(`schematic: wire ${w.id} must join two named points`);
  });
  return L;
}

// the named points of a wire's path, in order, with the geometry between consecutive ones
function wireSegments(w) {
  const segs = [];
  let start = null, geo = [];
  for (const q of w.path) {
    geo.push(q);
    if (!Array.isArray(q)) {
      if (start !== null) segs.push({ a: start, b: q, geo });
      start = q; geo = [q];
    }
  }
  return segs;
}

// --- nodes: the drawn points the wires join ------------------------------------------------------------------------------
export function groups(L) {
  const parent = new Map(Object.keys(L.points).map((p) => [p, p]));
  const find = (p) => { while (parent.get(p) !== p) { parent.set(p, parent.get(parent.get(p))); p = parent.get(p); } return p; };
  for (const w of L.wires) {
    if (w.element) continue;  // a computed lead: its ends are two nodes
    const named = w.path.filter((q) => !Array.isArray(q));
    for (let k = 1; k < named.length; k++) parent.set(find(named[k]), find(named[0]));
  }
  const of = {};
  for (const p of Object.keys(L.points)) of[p] = find(p);
  return of;
}

// the computed circuit's node of each drawn point, and what does not agree. netlist: {element: [node, …]} in the
// order of KINDS' pins (a two-terminal element: [first, second]); ground symbols name their node "0".
export function nodesOf(L, netlist) {
  const g = groups(L), name = new Map(), problems = [];
  const give = (pt, node, who) => {
    const k = g[pt];
    if (!name.has(k)) name.set(k, { node, who });
    else if (name.get(k).node !== node) problems.push({ kind: "joined", text: `${who} is on ${node}, but the wire joins it to ${name.get(k).who} on ${name.get(k).node}` });
  };
  const drawn = new Set();
  for (const p of L.parts) {
    if (p.kind === "ground") { give(p.at, "0", p.id); continue; }
    drawn.add(p.id);
    const nodes = netlist ? netlist[p.id] : null;
    if (!netlist) continue;
    if (!nodes) { problems.push({ kind: "not_computed", text: `${p.id} is drawn but not in the circuit computed` }); continue; }
    pinsOf(p).forEach(([pin, pt], k) => give(pt, String(nodes[k]), `${p.id}.${pin}`));
  }
  for (const w of L.wires) if (w.element) {
    drawn.add(w.element);
    const named = w.path.filter((q) => !Array.isArray(q)), nodes = netlist ? netlist[w.element] : null;
    if (!netlist) continue;
    if (!nodes) { problems.push({ kind: "not_computed", text: `the lead ${w.element} is drawn but not in the circuit computed` }); continue; }
    give(named[0], String(nodes[0]), `${w.element}.from`); give(named[named.length - 1], String(nodes[1]), `${w.element}.to`);
  }
  if (netlist) {
    for (const e of Object.keys(netlist)) if (!drawn.has(e) && !(L.undrawn || []).includes(e)) problems.push({ kind: "not_drawn", text: `${e} is computed but not drawn` });
    // two drawn nodes that are one computed node, without a wire between them: allowed only for the ground
    const seen = new Map();
    for (const [k, v] of name) {
      if (seen.has(v.node) && v.node !== "0") problems.push({ kind: "split", text: `${v.node} is drawn in two places not joined by a wire (${seen.get(v.node)}, ${v.who})` });
      seen.set(v.node, v.who);
    }
  }
  const nodeOf = {};
  for (const p of Object.keys(L.points)) nodeOf[p] = name.has(g[p]) ? name.get(g[p]).node : null;
  return { nodeOf, group: g, problems };
}

// the current into a part at each of its pins (A): a two-terminal part's i[id] enters at `from` and leaves at `to`
function pinCurrents(p, I) {
  if (p.kind === "ground") return [];
  const pins = pinsOf(p);
  if (pins.length === 2) {
    const i = I[p.id];
    return typeof i === "number" ? [[pins[0][1], i], [pins[1][1], -i]] : null;
  }
  const out = [];
  for (const [pin, pt] of pins) { const i = I[`${p.id}.${pin}`]; if (typeof i !== "number") return null; out.push([pt, i]); }
  return out;
}

// The current of every drawn wire segment (A, along its path's direction) from the parts' currents by Kirchhoff's
// current law on each node's tree of wires. A node whose wires make a loop has no unique split (refused for that
// node: its wires' currents are null); a node with a ground symbol takes the rest through it; a node whose currents
// do not add to zero (beyond tol of the largest) is listed.
export function wireCurrents(L, I, { tol = 1e-6 } = {}) {
  const inj = new Map(), problems = [], cur = new Map(), missing = [];
  const add = (pt, x) => inj.set(pt, (inj.get(pt) || 0) + x);
  const grounds = new Set(L.parts.filter((p) => p.kind === "ground").map((p) => p.at));
  let scale = 0;
  for (const p of L.parts) {
    const pc = pinCurrents(p, I);
    if (pc === null) { missing.push(p.id); continue; }
    for (const [pt, i] of pc) { add(pt, -i); scale = Math.max(scale, Math.abs(i)); }  // into the part: out of the wires
  }
  const edges = [];  // {wire, seg, a, b}
  for (const w of L.wires) {
    if (w.element) {
      const i = I[w.element];
      const named = w.path.filter((q) => !Array.isArray(q));
      if (typeof i !== "number") { missing.push(w.element); continue; }
      add(named[0], -i); add(named[named.length - 1], i); scale = Math.max(scale, Math.abs(i));
      wireSegments(w).forEach((s, k) => cur.set(`${w.id}:${k}`, i));
      continue;
    }
    wireSegments(w).forEach((s, k) => edges.push({ key: `${w.id}:${k}`, a: s.a, b: s.b }));
  }
  // the trees: repeatedly a leaf's surplus flows along its only edge
  const adj = new Map();
  for (const e of edges) for (const v of [e.a, e.b]) { if (!adj.has(v)) adj.set(v, []); adj.get(v).push(e); }
  const comp = groups({ points: Object.fromEntries([...adj.keys()].map((v) => [v, 0])), wires: edges.map((e) => ({ path: [e.a, e.b] })) });
  const byComp = new Map();
  for (const v of adj.keys()) { const c = comp[v]; if (!byComp.has(c)) byComp.set(c, []); byComp.get(c).push(v); }
  for (const verts of byComp.values()) {
    const es = new Set(verts.flatMap((v) => adj.get(v)));
    if (es.size >= verts.length) {  // a loop of wires
      problems.push({ kind: "loop", text: `the wires at ${verts.join(", ")} make a loop: their currents are not determined by the parts'` });
      for (const e of es) cur.set(e.key, null);
      continue;
    }
    const deg = new Map(verts.map((v) => [v, adj.get(v).length])), done = new Set(), left = new Map(verts.map((v) => [v, inj.get(v) || 0]));
    const gnd = verts.find((v) => grounds.has(v));
    const queue = verts.filter((v) => deg.get(v) === 1 && v !== gnd);
    while (queue.length) {
      const v = queue.shift();
      const e = adj.get(v).find((x) => !done.has(x));
      if (!e) continue;
      done.add(e);
      const u = e.a === v ? e.b : e.a, flow = left.get(v);  // from v to u
      cur.set(e.key, e.a === v ? flow : -flow);
      left.set(u, left.get(u) + flow); left.set(v, 0);
      deg.set(u, deg.get(u) - 1);
      if (deg.get(u) === 1 && u !== gnd) queue.push(u);
    }
    const root = verts.find((v) => left.get(v) !== 0 && v !== gnd);
    const rest = verts.reduce((s, v) => s + (v === gnd ? 0 : left.get(v)), 0) + (gnd ? left.get(gnd) : 0);
    if (!gnd && Math.abs(rest) > tol * Math.max(scale, 1e-300)) problems.push({ kind: "kcl", text: `the currents at ${root || verts[0]} add up to ${rest} A, not zero` });
  }
  for (const p of L.parts) for (const [, pt] of pinsOf(p)) if (!adj.has(pt) && !grounds.has(pt)) {
    // a pin no wire reaches: its node is the pins at that point alone
    const s = inj.get(pt) || 0;
    if (Math.abs(s) > tol * Math.max(scale, 1e-300)) problems.push({ kind: "kcl", text: `the currents at ${pt} add up to ${s} A, not zero` });
    inj.set(pt, 0);
  }
  return { current: cur, problems, missing };
}

// An end of a part for the accessible list of currents: what it meets there — «ground» and the other drawn parts on the
// same node (their designators, up to three), so a screen reader hears «from D1 to C1, RL», not the layout's internal
// point ids («from e1 to bBot»: review EX3-circuits S8). nodeOf: point → the circuit's node (``nodesOf``).
export function endName(L, nodeOf, pt, selfId) {
  if (!pt || !L) return "—";
  const node = nodeOf ? nodeOf[pt] : undefined;
  const same = (q) => (node !== undefined ? nodeOf[q] === node : q === pt);
  const names = [];
  let gnd = false;
  for (const p of L.parts) {
    if (p.id === selfId) continue;
    if (p.kind === "ground") { if (same(p.at)) gnd = true; continue; }
    if (pinsOf(p).some(([, q]) => same(q))) names.push(p.label ? designator(p.label) : p.id);
  }
  if (gnd) names.unshift(t("ground"));
  return names.length ? names.slice(0, 3).join(", ") : "—";
}

// --- names and numbers on the drawing ------------------------------------------------------------------------------------
// A part's or a probe's designator («R1», «C», «T1», «CH1») is drawn as the world wrote it, never looked up as a msgid:
// the catalogue that every world's locales join made u45's MOSFET «C» a coulomb («Кл»), «D» a dioptre («дптр») and the
// transformer's «T» a tesla («Тл») in Russian (EX3 step I). A world that wants a name translated passes a text
// ({$t: …}, lfphys.i18n.T) or translates it in its view.
export const designator = (x) => (typeof x === "string" ? x : t(x));

// the units a display or a part's value may carry after a number: A, V, W, Ω, Hz, F, H, s with an SI prefix
const UNIT_RX = /(^|[^\w.,])([-−]?\d+(?:\.\d+)?)([ \u00a0])([pnµmkMG]?(?:Hz|V|A|W|Ω|F|H|s))(?=$|[\s,;:)\]~])/g;
// A meter's display or a part's value written by the world as a plain string («13.94 V», «0.255 mA», «OL», «12 V 5 W»)
// in the viewer's language: each number followed by a unit keeps its digits as written (only the decimal separator is
// the language's) and its unit is the catalogue's («13,94 В»); everything else stays as written (OL, ~, H). A value the
// world's catalogue translates as a whole (its msgid) takes that translation. A text ({$t: …}) is rendered. (S32's view
// did this for its own displays; S26's were English in Russian: EX3 W32 docs §2 (f).)
export function displayText(s) {
  if (s === null || s === undefined) return "";
  if (typeof s !== "string") return t(s);
  const whole = t(s);
  if (whole !== s) return whole;
  const ru = lang() === "ru";
  return s.replace(UNIT_RX, (_m, pre, num, sp, unit) => `${pre}${ru ? num.replace(".", ",").replace("-", "−") : num}${sp}${t(unit)}`);  // i18n-msgids: "pF" "nF" "µF" "mF" "F" "pH" "nH" "µH" "mH" "H" "ps" "ns" "µs" "ms" "s"
}

// --- numbers on the drawing -----------------------------------------------------------------------------------------------
const PREFIX = { 9: "G", 6: "M", 3: "k", 0: "", [-3]: "m", [-6]: "µ", [-9]: "n", [-12]: "p" };
// a value with its SI prefix and unit (A, V, W, Ω, Hz), digits significant, in the viewer's language: «4.97 mA», «0 A»
export function siText(x, unit, digits = 3) {
  if (x === null || x === undefined || Number.isNaN(x)) return "—";
  const a = Math.abs(x);
  let e = 0;
  if (a > 0 && Number.isFinite(a)) {
    e = Math.max(-12, Math.min(9, 3 * Math.floor(Math.log10(a) / 3)));
    if (e < 9 && Number((a / 10 ** e).toPrecision(digits)) >= 1000) e += 3;
  }
  return `${fmt(x / 10 ** e, `.${digits}g`)}\u00a0${t(PREFIX[e] + unit)}`;  // i18n-msgids: "pA" "nA" "µA" "mA" "A" "kA" "MA" "GA" "pV" "nV" "µV" "mV" "V" "kV" "MV" "GV" "pW" "nW" "µW" "mW" "W" "kW" "MW" "GW" "pΩ" "nΩ" "µΩ" "mΩ" "Ω" "kΩ" "MΩ" "GΩ" "pHz" "nHz" "µHz" "mHz" "Hz" "kHz" "MHz" "GHz"
}

// a wire's width (px) for a current on the screen's one fixed scale: linear from wMin (no current) to wMax (the full
// scale I and beyond, `over` then)
export function widthOf(i, scale, wMin = 1.5, wMax = 9) {
  if (typeof i !== "number" || !Number.isFinite(i) || !(scale > 0)) return { w: wMin, over: false };
  const r = Math.abs(i) / scale;
  return { w: wMin + (wMax - wMin) * Math.min(1, r), over: r > 1 };
}

// a part's current arrow: along the part from its first terminal to its second when the current is positive,
// against it when negative, none when it is zero (or not computed)
export function arrowSign(i) { return typeof i === "number" && i !== 0 && Number.isFinite(i) ? Math.sign(i) : 0; }

// a scale bar's length: 1, 2 or 5 × 10ⁿ, the largest not above `max`
export function niceBar(max) {
  if (!(max > 0)) return 0;
  const e = Math.floor(Math.log10(max)), m = max / 10 ** e;
  return (m >= 5 ? 5 : m >= 2 ? 2 : 1) * 10 ** e;
}

// --- the drawing -----------------------------------------------------------------------------------------------------------
function bboxOf(L) {
  const xs = [], ys = [];
  for (const [x, y] of Object.values(L.points)) { xs.push(x); ys.push(y); }
  for (const w of L.wires) for (const q of w.path) if (Array.isArray(q)) { xs.push(q[0]); ys.push(q[1]); }
  return xs.length ? [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)] : [0, 0, 1, 1];
}

// the grid's placement in a box of W × H px: px per grid unit and the offset (margin for the labels)
export function placement(L, W, H, { margin = L.margin ?? 1.1, maxK = 80 } = {}) {
  const [x0, y0, x1, y1] = bboxOf(L), bw = x1 - x0 + 2 * margin, bh = y1 - y0 + 2 * margin;
  const k = Math.max(1, Math.min(maxK, W / bw, H / bh));
  return { k, ox: (W - (x1 - x0) * k) / 2 - x0 * k, oy: (H - (y1 - y0) * k) / 2 - y0 * k };
}

export function createSchematic({ layout = null, title = null } = {}) {
  const cv = el("canvas", { class: "sch-canvas", role: "img" });
  const warn = el("div", { class: "sch-warn", hidden: true, style: { color: "var(--bad)", fontSize: "12px" } });
  const list = el("ul", { class: "sch-currents", style: { position: "absolute", width: "1px", height: "1px", overflow: "hidden", clip: "rect(0 0 0 0)", margin: 0, padding: 0 } });
  const root = el("div", { class: "sch", style: { position: "relative", display: "flex", flexDirection: "column", minHeight: "0", flex: "1 1 auto" } },
    el("div", { class: "canvas-wrap", style: { flex: "1 1 auto", minHeight: "120px" } }, cv), warn, list);
  if (title) cv.setAttribute("aria-label", t(title));
  let L = layout && !layout.chosen ? compose(layout) : layout, netlist = null, state = {}, showV = false, info = null;
  let nodes = { nodeOf: {}, problems: [] };
  const ro = new ResizeObserver(() => draw());
  ro.observe(cv);

  function setLayout(next, nl = null) {
    L = next; netlist = nl;
    nodes = L ? nodesOf(L, netlist) : { nodeOf: {}, problems: [] };
    draw();
  }
  function setState(s) { state = s || {}; draw(); }

  function draw() {
    const dpr = Math.min(globalThis.devicePixelRatio || 1, 2), W = cv.clientWidth, H = cv.clientHeight;
    if (!W || !H) return;
    if (cv.width !== Math.round(W * dpr) || cv.height !== Math.round(H * dpr)) { cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); }
    const g = fresh2d(cv.getContext("2d"), dpr);
    const ink = css("--ink") || "#222", muted = css("--muted") || "#777", accent = css("--accent") || "#1c6dd0", bad = css("--bad") || "#c92a2a";
    g.fillStyle = css("--canvas") || "#fff"; g.fillRect(0, 0, W, H);
    if (!L) return;
    const I = state.i || {}, V = state.v || {}, P = placement(L, W, H), k = P.k;
    const X = ([x, y]) => [P.ox + x * k, P.oy + y * k], pt = (name) => X(L.points[name]);
    const S = Math.max(16, Math.min(46, 0.9 * k)), h = S / 2, fs = Math.round(Math.max(10, Math.min(13, 0.22 * k + 4)));
    const scaleI = (L.scale || {}).I;
    const wc = wireCurrents(L, I);
    const problems = [...nodes.problems, ...wc.problems];
    info = { k, parts: [], wires: [], probes: [], labels: [], problems: problems.map((p) => p.text), nodeOf: nodes.nodeOf, chosen: L.chosen };
    const stroke = (w, over) => { g.lineWidth = w; g.strokeStyle = over ? bad : ink; };
    // wires, each segment its own width
    g.lineCap = "round"; g.lineJoin = "round";
    for (const w of L.wires) {
      wireSegments(w).forEach((s, j) => {
        const i = wc.current.get(`${w.id}:${j}`), wd = widthOf(i, scaleI);
        stroke(wd.w, wd.over); g.beginPath();
        s.geo.forEach((q, m) => { const [px, py] = Array.isArray(q) ? X(q) : pt(q); if (m) g.lineTo(px, py); else g.moveTo(px, py); });
        g.stroke();
        info.wires.push({ id: w.id, seg: j, a: s.a, b: s.b, I: i ?? null, width: wd.w, over: wd.over });
        if (w.arrow && j === 0 && typeof i === "number") arrowAt(g, s.geo.map((q) => (Array.isArray(q) ? X(q) : pt(q))), i, `${w.element || w.id}`);
      });
    }
    // junction dots: a named point where three or more wire ends or pins meet
    const touch = new Map(), bump = (p) => touch.set(p, (touch.get(p) || 0) + 1);
    for (const w of L.wires) { const n = w.path.filter((q) => !Array.isArray(q)); n.forEach((q, m) => { bump(q); if (m > 0 && m < n.length - 1) bump(q); }); }
    for (const p of L.parts) for (const [, q] of pinsOf(p)) bump(q);
    g.fillStyle = ink;
    for (const [q, n] of touch) if (n >= 3) { const [px, py] = pt(q); g.beginPath(); g.arc(px, py, 3.2, 0, 2 * Math.PI); g.fill(); }
    // parts
    g.font = `${fs}px system-ui, sans-serif`;
    for (const p of L.parts) drawPart(g, p, I, { X, pt, S, h, ink, muted, accent, bad, scaleI, fs });
    // probes
    for (const pr of L.probes || []) {
      const [px, py] = pt(pr.at), col = pr.color || accent;
      g.fillStyle = col; g.beginPath(); g.arc(px, py, 4.5, 0, 2 * Math.PI); g.fill();
      g.font = `bold ${fs - 1}px system-ui, sans-serif`; g.textAlign = "center";
      g.fillText(designator(pr.label || pr.id), px, py - 8);
      info.probes.push({ id: pr.id, at: pr.at, node: nodes.nodeOf[pr.at], xy: [px, py] });
      g.textAlign = "start"; g.font = `${fs}px system-ui, sans-serif`;
    }
    // the nodes' voltages (an overlay)
    if (showV) {
      for (const [net, at] of Object.entries(L.netLabels || {})) {
        const v = V[net];
        if (typeof v !== "number") continue;
        const [px, py] = pt(at), txt = siText(v, "V");
        const tw = g.measureText(txt).width + 8;
        g.fillStyle = css("--panel") || "#fff"; g.strokeStyle = muted; g.lineWidth = 1;
        g.fillRect(px + 6, py + 6, tw, fs + 6); g.strokeRect(px + 6, py + 6, tw, fs + 6);
        g.fillStyle = ink; g.fillText(txt, px + 10, py + 6 + fs + 1);
        info.labels.push({ net, at, text: txt, v });
      }
    }
    // a legend of the width's scale
    if (scaleI > 0) {
      g.fillStyle = muted; g.font = `${fs - 1}px system-ui, sans-serif`;
      g.fillText(t("wire width: 0 … {I} (beyond: red)", { I: siText(scaleI, "A") }), 6, H - 6);
    }
    fill(warn, problems.length ? t("The drawing does not match the circuit computed: {what}", { what: problems.map((p) => p.text).join("; ") }) : "");
    warn.hidden = !problems.length;
    // the accessible list names each end of a part by what it meets there (the other parts on that node, or ground),
    // not by the layout's internal point ids ([error in earlier] (review EX3-circuits S8) it read «from e1 to bBot»)
    const side = (q, pt) => sideOf(pt, q.id);
    fill(list, info.parts.filter((q) => q.text).map((q) => el("li", {}, `${q.label}: ${q.text}${q.dir ? " " + (q.dir > 0 ? t("from {a} to {b}", { a: side(q, q.a), b: side(q, q.b) }) : t("from {a} to {b}", { a: side(q, q.b), b: side(q, q.a) })) : ""}`)));
    cv.__schematic = info;
  }

  const sideOf = (pt, selfId) => endName(L, nodes.nodeOf, pt, selfId);

  // the arrow and the value of a current along a polyline (px points): at the middle of its longest piece
  function arrowAt(g, pts, i, id, side = 1) {
    let best = 0, A = pts[0], B = pts[1] || pts[0];
    for (let m = 1; m < pts.length; m++) { const d = Math.hypot(pts[m][0] - pts[m - 1][0], pts[m][1] - pts[m - 1][1]); if (d > best) { best = d; A = pts[m - 1]; B = pts[m]; } }
    const L2 = Math.hypot(B[0] - A[0], B[1] - A[1]) || 1, u = [(B[0] - A[0]) / L2, (B[1] - A[1]) / L2], n = [-u[1] * side, u[0] * side];
    const mid = [(A[0] + B[0]) / 2 + n[0] * 12, (A[1] + B[1]) / 2 + n[1] * 12];
    arrowGlyph(g, mid, u, arrowSign(i));
    const txt = siText(i === 0 ? 0 : Math.abs(i), "A");
    labelText(g, txt, [mid[0] + n[0] * 12, mid[1] + n[1] * 12], n);
    info.parts.push({ id, label: id, I: i, dir: arrowSign(i), text: txt, a: "", b: "", xy: mid, wire: true });
  }
  function arrowGlyph(g, [x, y], u, s) {
    if (!s) return;
    const d = [u[0] * s, u[1] * s], len = 9;
    g.save(); g.strokeStyle = g.fillStyle = css("--accent") || "#1c6dd0"; g.lineWidth = 2;
    g.beginPath(); g.moveTo(x - d[0] * len, y - d[1] * len); g.lineTo(x + d[0] * len, y + d[1] * len); g.stroke();
    g.beginPath(); g.moveTo(x + d[0] * (len + 4), y + d[1] * (len + 4));
    g.lineTo(x + d[0] * len - d[1] * 5, y + d[1] * len + d[0] * 5); g.lineTo(x + d[0] * len + d[1] * 5, y + d[1] * len - d[0] * 5);
    g.closePath(); g.fill(); g.restore();
  }
  // a text placed beside a point on the side of the normal n (upright, aligned away from the part)
  function labelText(g, txt, [x, y], n) {
    // kept inside the canvas: a text that would run past an edge is moved in along it
    const w = g.measureText(txt).width, Wc = cv.clientWidth;
    const x0 = n[0] > 0.3 ? x : n[0] < -0.3 ? x - w : x - w / 2;
    x += Math.max(0, 2 - x0) - Math.max(0, x0 + w - (Wc - 2));
    g.textAlign = n[0] > 0.3 ? "left" : n[0] < -0.3 ? "right" : "center";
    g.textBaseline = n[1] > 0.3 ? "top" : n[1] < -0.3 ? "bottom" : "middle";
    g.fillStyle = css("--ink") || "#222"; g.fillText(txt, x, y);
    g.textAlign = "start"; g.textBaseline = "alphabetic";
  }

  function drawPart(g, p, I, o) {
    const { X, pt, S, h, ink, scaleI, fs } = o;
    if (p.kind === "ground") {
      const [x, y] = pt(p.at);
      g.strokeStyle = ink; g.lineWidth = 2; g.beginPath(); g.moveTo(x, y); g.lineTo(x, y + 0.5 * h);
      for (const [w, dy] of [[0.7, 0.5], [0.45, 0.72], [0.2, 0.94]]) { g.moveTo(x - w * h, y + dy * h); g.lineTo(x + w * h, y + dy * h); }
      g.stroke();
      return;
    }
    const pins = pinsOf(p);
    // the axis: from → to; a mosfet's d → s; a transformer's first winding a1 → b1
    const A = pt(pins[0][1]), B = pt(p.kind === "mosfet" ? p.pins.s : pins[1][1]);
    const len = Math.hypot(B[0] - A[0], B[1] - A[1]) || 1, u = [(B[0] - A[0]) / len, (B[1] - A[1]) / len];
    const side = p.side === -1 ? -1 : 1, n = [-u[1] * side, u[0] * side];
    const M = [(A[0] + B[0]) / 2, (A[1] + B[1]) / 2], hh = Math.min(h, len / 2 - 2);
    const i = p.kind === "mosfet" ? I[`${p.id}.d`] : p.kind === "transformer" ? I[`${p.id}.a1`] : I[p.id];
    const wd = widthOf(i, scaleI);
    // the leads, as wide as the current
    g.lineCap = "round"; g.lineWidth = wd.w; g.strokeStyle = wd.over ? o.bad : ink;
    if (p.kind !== "transformer") {
      g.beginPath(); g.moveTo(...A); g.lineTo(M[0] - u[0] * hh, M[1] - u[1] * hh);
      g.moveTo(M[0] + u[0] * hh, M[1] + u[1] * hh); g.lineTo(...B); g.stroke();
    }
    // the body in the part's own frame: x along from → to, y along the normal (side)
    g.save(); g.translate(...M); g.rotate(Math.atan2(u[1], u[0])); if (side === -1) g.scale(1, -1);
    g.lineWidth = 2; g.strokeStyle = ink; g.fillStyle = css("--canvas") || "#fff";
    const sw = state.switches && p.id in state.switches ? !!state.switches[p.id] : !!p.closed;
    const lamp = (state.lamps || {})[p.id], blown = !!(state.blown || {})[p.id];
    switch (p.kind) {
      case "resistor": g.fillRect(-hh, -0.32 * hh, 2 * hh, 0.64 * hh); g.strokeRect(-hh, -0.32 * hh, 2 * hh, 0.64 * hh); break;
      case "fuse":
        g.fillRect(-hh, -0.28 * hh, 2 * hh, 0.56 * hh); g.strokeRect(-hh, -0.28 * hh, 2 * hh, 0.56 * hh);
        g.beginPath(); g.moveTo(-hh, 0); g.lineTo(blown ? -0.2 * hh : hh, 0); if (blown) { g.moveTo(0.2 * hh, 0); g.lineTo(hh, 0); } g.stroke(); break;
      case "lamp": {
        const r = 0.8 * hh;
        g.beginPath(); g.arc(0, 0, r, 0, 2 * Math.PI); g.fill();
        if (lamp && lamp.level > 0) {  // the glass: the colour and the brightness the world computed (display scale)
          const [cr, cg, cb] = (lamp.rgb || [1, 0.8, 0.4]).map((c) => Math.round(255 * Math.max(0, Math.min(1, c))));
          g.fillStyle = `rgba(${cr},${cg},${cb},${Math.max(0, Math.min(1, lamp.level))})`; g.beginPath(); g.arc(0, 0, r, 0, 2 * Math.PI); g.fill();
        }
        g.beginPath(); g.arc(0, 0, r, 0, 2 * Math.PI); g.stroke();
        const c = r * Math.SQRT1_2; g.beginPath(); g.moveTo(-c, -c); g.lineTo(c, c); g.moveTo(-c, c); g.lineTo(c, -c); g.stroke();
        if (blown) { g.strokeStyle = o.bad; g.beginPath(); g.moveTo(-r, r); g.lineTo(r, -r); g.stroke(); }
        break;
      }
      case "battery":  // the long plate is + (the part's first terminal)
        g.fillRect(-hh, -0.6 * hh, 2 * hh, 1.2 * hh);
        g.beginPath(); g.moveTo(-hh, 0); g.lineTo(-0.15 * hh, 0); g.moveTo(0.15 * hh, 0); g.lineTo(hh, 0); g.stroke();
        g.beginPath(); g.moveTo(-0.15 * hh, -0.6 * hh); g.lineTo(-0.15 * hh, 0.6 * hh); g.stroke();
        g.lineWidth = 4; g.beginPath(); g.moveTo(0.15 * hh, -0.3 * hh); g.lineTo(0.15 * hh, 0.3 * hh); g.stroke(); break;
      case "dc_source": case "ac_source": {
        const r = 0.8 * hh;
        g.beginPath(); g.arc(0, 0, r, 0, 2 * Math.PI); g.fill(); g.stroke();
        if (p.kind === "ac_source") {
          g.beginPath(); for (let m = 0; m <= 24; m++) { const x = -0.55 * r + (1.1 * r * m) / 24; const y = -0.3 * r * Math.sin((2 * Math.PI * m) / 24); if (m) g.lineTo(x, y); else g.moveTo(x, y); } g.stroke();
        } else { g.beginPath(); g.moveTo(-r, 0); g.lineTo(r, 0); g.stroke(); }
        break;
      }
      case "switch":
        g.beginPath(); g.moveTo(-hh, 0); g.lineTo(-0.7 * hh, 0); g.moveTo(0.7 * hh, 0); g.lineTo(hh, 0); g.stroke();
        g.beginPath(); g.moveTo(-0.7 * hh, 0);
        if (sw) g.lineTo(0.7 * hh, 0); else g.lineTo(-0.7 * hh + 1.4 * hh * Math.cos(0.5), -1.4 * hh * Math.sin(0.5));
        g.stroke();
        for (const x of [-0.7 * hh, 0.7 * hh]) { g.beginPath(); g.arc(x, 0, 2.5, 0, 2 * Math.PI); g.fillStyle = ink; g.fill(); }
        break;
      case "capacitor": case "capacitor_polar":
        g.fillRect(-0.2 * hh, -0.6 * hh, 0.4 * hh, 1.2 * hh);
        g.beginPath(); g.moveTo(-hh, 0); g.lineTo(-0.15 * hh, 0); g.moveTo(0.15 * hh, 0); g.lineTo(hh, 0); g.stroke();
        g.beginPath(); g.moveTo(-0.15 * hh, -0.6 * hh); g.lineTo(-0.15 * hh, 0.6 * hh); g.stroke();
        if (p.kind === "capacitor") { g.beginPath(); g.moveTo(0.15 * hh, -0.6 * hh); g.lineTo(0.15 * hh, 0.6 * hh); g.stroke(); }
        else {
          g.fillStyle = ink; g.fillRect(0.15 * hh, -0.6 * hh, 0.14 * hh, 1.2 * hh);
          g.lineWidth = 1.5; g.beginPath(); g.moveTo(-0.55 * hh, -0.62 * hh); g.lineTo(-0.35 * hh, -0.62 * hh); g.moveTo(-0.45 * hh, -0.72 * hh); g.lineTo(-0.45 * hh, -0.52 * hh); g.stroke();
        }
        break;
      case "inductor":
        g.fillRect(-hh, -0.5 * hh, 2 * hh, 0.5 * hh);
        g.beginPath(); for (let m = 0; m < 4; m++) g.arc(-hh + (m + 0.5) * hh / 2, 0, hh / 4, Math.PI, 0); g.stroke(); break;
      case "diode": {
        const a = 0.45 * hh;
        g.beginPath(); g.moveTo(-hh, 0); g.lineTo(hh, 0); g.stroke();
        g.fillStyle = ink; g.beginPath(); g.moveTo(-a, -a); g.lineTo(a, 0); g.lineTo(-a, a); g.closePath(); g.fill();
        g.beginPath(); g.moveTo(a, -a); g.lineTo(a, a); g.stroke(); break;
      }
      case "ammeter": case "voltmeter": case "ohmmeter": case "box": {
        if (p.kind === "box") { g.fillRect(-hh, -0.5 * hh, 2 * hh, hh); g.strokeRect(-hh, -0.5 * hh, 2 * hh, hh); }
        else { const r = 0.8 * hh; g.beginPath(); g.arc(0, 0, r, 0, 2 * Math.PI); g.fill(); g.stroke(); }
        break;
      }
      case "mosfet": {  // n-channel enhancement: the channel's three pieces on the d–s axis, the gate's plate beside it
        g.beginPath(); g.moveTo(-hh, 0); g.lineTo(-0.6 * hh, 0); g.moveTo(0.6 * hh, 0); g.lineTo(hh, 0); g.stroke();
        g.lineWidth = 3; g.beginPath();
        for (const [a0, a1] of [[-0.6, -0.25], [-0.12, 0.12], [0.25, 0.6]]) { g.moveTo(a0 * hh, -0.25 * hh); g.lineTo(a1 * hh, -0.25 * hh); }
        g.stroke(); g.lineWidth = 2;
        g.beginPath(); g.moveTo(-0.6 * hh, 0); g.lineTo(-0.6 * hh, -0.25 * hh); g.moveTo(0.6 * hh, 0); g.lineTo(0.6 * hh, -0.25 * hh);
        g.moveTo(-0.5 * hh, -0.5 * hh); g.lineTo(0.5 * hh, -0.5 * hh); g.stroke();
        break;
      }
      case "transformer": {
        g.beginPath(); for (let m = 0; m < 4; m++) g.arc(-hh + (m + 0.5) * hh / 2, 0, hh / 4, 0, Math.PI); g.stroke();
        g.beginPath(); g.moveTo(-hh, 0); g.lineTo(-len / 2, 0); g.moveTo(hh, 0); g.lineTo(len / 2, 0); g.stroke();
        g.beginPath(); g.arc(-hh, 0.5 * hh, 2.5, 0, 2 * Math.PI); g.fillStyle = ink; g.fill();
        break;
      }
      default: break;
    }
    g.restore();
    if (p.kind === "mosfet") {  // the gate's lead from its pin to the plate
      const Gp = pt(p.pins.g), plate = [M[0] + n[0] * 0.5 * hh, M[1] + n[1] * 0.5 * hh];
      g.lineWidth = 2; g.strokeStyle = ink; g.beginPath(); g.moveTo(...Gp); g.lineTo(plate[0] + n[0] * 0.0, plate[1]); g.lineTo(...plate); g.stroke();
    }
    if (p.kind === "transformer") {  // the second winding on a2 → b2, the core between the two
      const A2 = pt(p.pins.a2), B2 = pt(p.pins.b2), M2 = [(A2[0] + B2[0]) / 2, (A2[1] + B2[1]) / 2];
      const l2 = Math.hypot(B2[0] - A2[0], B2[1] - A2[1]) || 1, u2 = [(B2[0] - A2[0]) / l2, (B2[1] - A2[1]) / l2];
      g.save(); g.translate(...M2); g.rotate(Math.atan2(u2[1], u2[0])); g.lineWidth = 2; g.strokeStyle = ink;
      g.beginPath(); for (let m = 0; m < 4; m++) g.arc(-hh + (m + 0.5) * hh / 2, 0, hh / 4, Math.PI, 0); g.stroke();
      g.beginPath(); g.moveTo(-hh, 0); g.lineTo(-l2 / 2, 0); g.moveTo(hh, 0); g.lineTo(l2 / 2, 0); g.stroke();
      g.beginPath(); g.arc(-hh, -0.5 * hh, 2.5, 0, 2 * Math.PI); g.fillStyle = ink; g.fill(); g.restore();
      g.lineWidth = 2; g.strokeStyle = ink;
      for (const f of [0.45, 0.55]) { const c = [M[0] + (M2[0] - M[0]) * f, M[1] + (M2[1] - M[1]) * f]; g.beginPath(); g.moveTo(c[0] - u[0] * hh, c[1] - u[1] * hh); g.lineTo(c[0] + u[0] * hh, c[1] + u[1] * hh); g.stroke(); }
    }
    // upright texts: a meter's letter, a box's label, the part's name and value, its current
    g.fillStyle = ink;
    if (METER_LETTER[p.kind]) { g.font = `bold ${Math.round(0.8 * hh)}px system-ui, sans-serif`; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(METER_LETTER[p.kind], M[0], M[1] + 1); }
    g.font = `${fs}px system-ui, sans-serif`; g.textAlign = "start"; g.textBaseline = "alphabetic";
    const name = [p.label ? designator(p.label) : "", p.value ? displayText(p.value) : ""].filter(Boolean).join(" ");
    const reading = (state.readings || {})[p.id];
    const off = (p.kind === "lamp" || METER_LETTER[p.kind] || p.kind.endsWith("source") ? 0.8 * hh : 0.6 * hh) + 6;
    if (name || reading !== undefined) labelText(g, [name, reading !== undefined ? `[${displayText(reading)}]` : ""].filter(Boolean).join(" "), [M[0] - n[0] * off, M[1] - n[1] * off], [-n[0], -n[1]]);
    const rec = { id: p.id, label: name || p.id, kind: p.kind, I: typeof i === "number" ? i : null, dir: 0, text: "", a: pins[0][1], b: pins[1][1], xy: M, width: wd.w, over: wd.over };
    if (p.kind === "mosfet") { rec.a = p.pins.d; rec.b = p.pins.s; }
    if (p.arrow !== false && typeof i === "number") {
      const at = [M[0] + n[0] * (off + 6), M[1] + n[1] * (off + 6)], s = arrowSign(i);
      arrowGlyph(g, at, u, s);
      rec.dir = s; rec.text = siText(i === 0 ? 0 : Math.abs(i), "A");
      labelText(g, rec.text, [at[0] + n[0] * 12, at[1] + n[1] * 12], n);
      rec.arrowXY = at;
    }
    info.parts.push(rec);
  }

  const api = {
    el: root, canvas: cv, setLayout, setState, redraw: draw,
    setVoltages(on) { showV = !!on; draw(); },
    info: () => info,
    problems: () => (info ? info.problems : nodes.problems.map((p) => p.text)),
    destroy() { ro.disconnect(); },   // releases the canvas's ResizeObserver (review EX3-circuits S9)
  };
  if (L) setLayout(L);
  return api;
}

// --- «inside the wire»: the electrons at the positions the world computed ------------------------------------------------------
// set({x_um: positions along the wire (µm, the window's own origin), y?: across (0…1 of the wire's width), span_um: the
// window's length, t_s: the time since the start (s), note?}) draws the wire's piece magnified, every electron a dot at
// its position, a scale bar in micrometres and the elapsed time.
export function createWireWindow({ title = "Inside the wire" } = {}) {
  const cv = el("canvas", { class: "sch-wire" });
  const head = el("div", { class: "sch-wire-head", style: { fontSize: "12px" } }, t(title));  // i18n-msgids: "Inside the wire"
  const root = el("div", { class: "sch-wirewin", style: { display: "flex", flexDirection: "column", minHeight: "0" } }, head,
    el("div", { class: "canvas-wrap", style: { height: "90px" } }, cv));
  let cur = null;
  const ro = new ResizeObserver(() => draw());
  ro.observe(cv);
  function draw() {
    const dpr = Math.min(globalThis.devicePixelRatio || 1, 2), W = cv.clientWidth, H = cv.clientHeight;
    if (!W || !H) return;
    if (cv.width !== Math.round(W * dpr) || cv.height !== Math.round(H * dpr)) { cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); }
    const g = fresh2d(cv.getContext("2d"), dpr), ink = css("--ink") || "#222", muted = css("--muted") || "#777";
    g.fillStyle = css("--canvas") || "#fff"; g.fillRect(0, 0, W, H);
    if (!cur) return;
    const pad = 8, top = 8, wh = H - 40, kx = (W - 2 * pad) / cur.span_um;
    g.fillStyle = "rgba(184,115,51,0.25)"; g.fillRect(pad, top, W - 2 * pad, wh);  // the copper's piece
    g.strokeStyle = muted; g.strokeRect(pad, top, W - 2 * pad, wh);
    const xs = cur.x_um || [], ys = cur.y || null;
    g.fillStyle = css("--accent") || "#1c6dd0";
    let shown = 0;
    for (let m = 0; m < xs.length; m++) {
      const x = xs[m];
      if (!(x >= 0 && x <= cur.span_um)) continue;
      const y = ys ? ys[m] : ((m * 0.618034) % 1);
      g.beginPath(); g.arc(pad + x * kx, top + 3 + y * (wh - 6), 2, 0, 2 * Math.PI); g.fill(); shown++;
    }
    const bar = niceBar(0.3 * cur.span_um), bx = pad, by = H - 22;
    g.strokeStyle = ink; g.lineWidth = 2; g.beginPath(); g.moveTo(bx, by); g.lineTo(bx + bar * kx, by); g.moveTo(bx, by - 4); g.lineTo(bx, by + 4); g.moveTo(bx + bar * kx, by - 4); g.lineTo(bx + bar * kx, by + 4); g.stroke();
    g.fillStyle = ink; g.font = "11px system-ui, sans-serif";
    const barTxt = bar >= 1000 ? `${fmt(bar / 1000)} ${t("mm")}` : `${fmt(bar)} ${t("µm")}`;
    g.fillText(barTxt, bx, by + 15);
    const tTxt = t("t = {time}", { time: fmt(cur.t_s, ".4g") + " " + t("s") });
    g.textAlign = "right"; g.fillText(tTxt, W - pad, by + 15); g.textAlign = "start";
    cv.__wire = { shown, bar_um: bar, barText: barTxt, timeText: tTxt };
  }
  // destroy(): releases the canvas's ResizeObserver (review EX3-circuits S9: never disconnected)
  return { el: root, set(s) { cur = s; draw(); }, redraw: draw, info: () => cv.__wire || null, destroy() { ro.disconnect(); } };
}
