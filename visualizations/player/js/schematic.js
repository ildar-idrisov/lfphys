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
//     parts: [{id, kind, from, to | pins: {pin: point}, at (ground, earth), label?, value?, arrow?, side?, closed?,
//             ends? (two end texts), core?, windings?, internal?, pos? (the new kinds of EX4 step F-S4: see KINDS)}, …]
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
  // EX4 step F-S4 (design lfphys/sources/explore_EX4_2026-12-07_design.md §3–§5), each an IEC 60617 symbol (the
  // database's ids; our own drawing):
  //  inductor_core     a coil on a magnetic core: S00583's winding with the core's line parallel to it (S00585; the
  //                    application note A00127: the line interrupted is a gap in the core). core: "closed" (the U-core
  //                    with its yoke), "open" (the yoke removed: the line with a gap), "none" (the air coil, S00583)
  //  transformer_core  two windings with a magnetic core (S00842, form 2; the dots at a1 and a2 the windings' starts as
  //                    S00843's polarity marks); core: "closed" | "open" (the yoke removed) | "none"; windings: two
  //                    texts drawn beside the windings (the coils' numbers or turns), as written
  //  cell              a primary cell (S00898: the longer line the positive pole, at `from`); internal: true draws the
  //                    cell's internal resistance as a resistor in series inside the cell's dashed case (`r`: its
  //                    designator, «r» by default) — the drawing of a school's «real source», one element computed
  //  resistance_wire   a resistance wire stretched on its board: the resistor's rectangle drawn long and narrow
  //                    between the board's two terminal posts, the board's outline muted
  //  rheostat          a slide rheostat: the resistor with a movable contact (S00559/S00561), the winding's ends a, b and
  //                    the slider w, its contact at `pos` (0 at a … 1 at b) along the winding
  //  switch2           a two-way switch: the change-over contact (S00230), common c, contacts a and b; pos "a" | "b" |
  //                    null (between), or the frame's switches[id]
  //  earth             protective earthing (S00202: the earth symbol S00200 in a circle) at a point: an instrument's
  //                    return tied to the mains earth (the generator's output return, the scope's reference lead), on
  //                    the computed node `node` ("0" by default); arrow: true draws the current into the earth there
  inductor_core: ["from", "to"], cell: ["from", "to"], resistance_wire: ["from", "to"],
  rheostat: ["a", "b", "w"], switch2: ["c", "a", "b"], transformer_core: ["a1", "b1", "a2", "b2"], earth: ["at"],
};
const METER_LETTER = { ammeter: "A", voltmeter: "V", ohmmeter: "Ω" };
// the parts that tie their point to an earth (a ground symbol or an instrument's protective earth) and the node they
// name: «0» for a ground, an earth's own `node` or «0»
export const isEarthing = (p) => p.kind === "ground" || p.kind === "earth";
export const earthNode = (p) => (p.kind === "earth" && p.node !== undefined && p.node !== null ? String(p.node) : "0");
const CORES = ["none", "closed", "open"];

// the pins of a part: [[pin, point], …]
export function pinsOf(part) {
  const names = KINDS[part.kind];
  if (!names) throw new Error(`schematic: unknown kind ${part.kind} (${part.id})`);
  if (isEarthing(part)) return [["at", part.at]];
  if (names.length === 2) return [["from", part.from], ["to", part.to]];
  return names.map((p) => [p, (part.pins || {})[p]]);
}

// a new kind's own settings, refused when they cannot be drawn (EX4 step F-S4)
function checkSettings(p) {
  if ((p.kind === "inductor_core" || p.kind === "transformer_core") && p.core !== undefined && !CORES.includes(p.core))
    throw new Error(`schematic: ${p.id}'s core is ${p.core}, not one of ${CORES.join(", ")}`);
  if (p.kind === "rheostat" && !(typeof p.pos === "number" && p.pos >= 0 && p.pos <= 1))
    throw new Error(`schematic: ${p.id}'s slider at ${p.pos}, not a number from 0 (at a) to 1 (at b)`);
  if (p.kind === "switch2" && p.pos !== undefined && p.pos !== null && p.pos !== "a" && p.pos !== "b")
    throw new Error(`schematic: ${p.id}'s position is ${p.pos}, not a, b or null`);
  if (p.kind === "transformer_core" && p.windings !== undefined && !(Array.isArray(p.windings) && p.windings.length === 2))
    throw new Error(`schematic: ${p.id}'s windings must be two texts`);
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
    checkSettings(p);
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
    if (isEarthing(p)) { give(p.at, earthNode(p), p.id); continue; }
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
    // two drawn nodes that are one computed node, without a wire between them: allowed only for the ground and for a
    // node an earth symbol names (the instruments' returns joined through the mains earth)
    const seen = new Map(), earthed = new Set(["0", ...L.parts.filter((p) => p.kind === "earth").map(earthNode)]);
    for (const [k, v] of name) {
      if (seen.has(v.node) && !earthed.has(v.node)) problems.push({ kind: "split", text: `${v.node} is drawn in two places not joined by a wire (${seen.get(v.node)}, ${v.who})` });
      seen.set(v.node, v.who);
    }
  }
  const nodeOf = {};
  for (const p of Object.keys(L.points)) nodeOf[p] = name.has(g[p]) ? name.get(g[p]).node : null;
  return { nodeOf, group: g, problems };
}

// the current into a part at each of its pins (A): a two-terminal part's i[id] enters at `from` and leaves at `to`
function pinCurrents(p, I) {
  if (isEarthing(p)) return [];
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
// do not add to zero (beyond tol of the largest) is listed. `earth` (EX4 step F-S4): each earthing point's current into
// the earth (A; the rest its node gives the earth: null where two earthing symbols share one node, whose split no
// part's current determines). A part of several pins whose computed currents cannot be its drawing is listed too
// (`partProblems`): a rheostat's or a two-way switch's pins not adding up to zero, a winding's two ends unequal, a
// switch's open contact carrying a current; switches: the frame's {id: position} (a two-way switch's "a" or "b").
export function wireCurrents(L, I, { tol = 1e-6, switches = null } = {}) {
  const inj = new Map(), problems = [], cur = new Map(), missing = [], earth = new Map();
  const add = (pt, x) => inj.set(pt, (inj.get(pt) || 0) + x);
  const grounds = new Set(L.parts.filter(isEarthing).map((p) => p.at));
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
  for (const p of L.parts) problems.push(...partProblems(p, I, { tol, scale, switches }));
  // the trees: repeatedly a leaf's surplus flows along its only edge
  const adj = new Map();
  for (const e of edges) for (const v of [e.a, e.b]) { if (!adj.has(v)) adj.set(v, []); adj.get(v).push(e); }
  const comp = groups({ points: Object.fromEntries([...adj.keys()].map((v) => [v, 0])), wires: edges.map((e) => ({ path: [e.a, e.b] })) });
  const byComp = new Map();
  for (const v of adj.keys()) { const c = comp[v]; if (!byComp.has(c)) byComp.set(c, []); byComp.get(c).push(v); }
  for (const verts of byComp.values()) {
    const es = new Set(verts.flatMap((v) => adj.get(v)));
    const gpts = verts.filter((v) => grounds.has(v));  // the earthing points of this node: the rest goes there
    const into = verts.reduce((s, v) => s + (inj.get(v) || 0), 0);
    gpts.forEach((v) => earth.set(v, gpts.length === 1 ? into : null));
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
  for (const pt of grounds) if (!adj.has(pt)) {  // an earthing symbol at a point no wire reaches: the pins there
    const n = L.parts.filter((p) => isEarthing(p) && p.at === pt).length;
    earth.set(pt, n === 1 ? inj.get(pt) || 0 : null);
  }
  return { current: cur, problems, missing, earth };
}

// What a part of several pins cannot be, by its drawing (EX4 step F-S4): the currents into a rheostat's three pins or a
// two-way switch's three add up to zero, a winding's current enters at one end and leaves at the other, and a two-way
// switch's open contact carries none (beyond tol of the largest current `scale`). The existing kinds keep their checks.
export function partProblems(p, I, { tol = 1e-6, scale = 0, switches = null } = {}) {
  const out = [], lim = tol * Math.max(scale, 1e-300), at = (pin) => I[`${p.id}.${pin}`];
  const sum = (pins, what) => {
    const xs = pins.map(at);
    if (xs.some((x) => typeof x !== "number")) return;
    const s = xs.reduce((a, b) => a + b, 0);
    if (Math.abs(s) > lim) out.push({ kind: "part", text: `the currents into ${p.id}'s ${what} add up to ${s} A, not zero` });
  };
  if (p.kind === "rheostat") sum(["a", "b", "w"], "a, b and slider");
  if (p.kind === "switch2") {
    sum(["c", "a", "b"], "c, a and b");
    const pos = switchPos(p, switches);
    for (const pin of ["a", "b"]) if (pin !== pos && typeof at(pin) === "number" && Math.abs(at(pin)) > lim)
      out.push({ kind: "part", text: `${p.id}'s contact ${pin} is drawn open but carries ${at(pin)} A` });
  }
  if (p.kind === "transformer_core") { sum(["a1", "b1"], "winding a1–b1"); sum(["a2", "b2"], "winding a2–b2"); }
  return out;
}
// a two-way switch's position: the frame's (switches[id]) over the layout's (pos); null: between the contacts
export function switchPos(p, switches = null) {
  const s = switches && p.id in switches ? switches[p.id] : p.pos;
  return s === "a" || s === "b" ? s : null;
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
    if (isEarthing(p)) { if (same(p.at)) gnd = true; continue; }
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

// --- the new kinds' geometry (EX4 step F-S4): pure, px in and px out, checked by the Node tests -------------------------
// a part's frame: M the middle of A → B, u along it, n across it (to the part's side), at(x, y) = M + x·u + y·n and
// local(P) its inverse
export function frameOf(A, B, side = 1) {
  const len = Math.hypot(B[0] - A[0], B[1] - A[1]) || 1, u = [(B[0] - A[0]) / len, (B[1] - A[1]) / len];
  const n = [-u[1] * side, u[0] * side], M = [(A[0] + B[0]) / 2, (A[1] + B[1]) / 2];
  return { A, B, M, u, n, len, side,
           at: (x, y) => [M[0] + u[0] * x + n[0] * y, M[1] + u[1] * x + n[1] * y],
           local: (P) => [(P[0] - M[0]) * u[0] + (P[1] - M[1]) * u[1], (P[0] - M[0]) * n[0] + (P[1] - M[1]) * n[1]] };
}

// the magnetic core's line along a winding (IEC 60617 A00127: a line parallel to the winding; interrupted, a gap):
// [[x0, x1], …] along the winding from −half to half; "none": no line
export function coreSegments(core, half, gap) {
  if (core === "none") return [];
  if (core === "open") return [[-half, -gap / 2], [gap / 2, half]];
  return [[-half, half]];
}

// a slide rheostat between its ends A, B, its slider's pin W (px) and the slider at pos (0 at A … 1 at B): the winding's
// half-length hb and half-height ht, the slider's contact on the winding (tip, on W's side), the top of its arrow and
// the slider's lead from there to W (along the winding, then to W)
export function rheostatGeometry(A, B, W, pos, hh) {
  const f = frameOf(A, B), hb = Math.max(4, Math.min(f.len / 2 - 2, Math.max(hh, 0.3 * f.len))), ht = 0.32 * hh;
  const [xW, yW] = f.local(W), s = yW < 0 ? -1 : 1, x = -hb + 2 * hb * Math.max(0, Math.min(1, pos));
  const yTop = Math.abs(yW) >= ht + 0.5 * hh ? yW : s * (ht + 0.8 * hh);
  return { frame: f, hb, ht, side: s, x, tip: f.at(x, s * ht), top: f.at(x, yTop), lead: [f.at(x, yTop), f.at(xW, yTop), W] };
}

// a two-way switch with its common pin C and its contacts' pins A, B (px), at pos "a" | "b" | null: the blade's pivot,
// the two fixed contacts (a on A's side of the axis C → the middle of A and B, as far from the axis as the nearer pin
// within 0.6…1.2 hh), the blade's end (on the contact chosen; between them, touching neither, when null) and the leads
// from the contacts to their pins (along the axis, then across)
export function switch2Geometry(C, A, B, pos, hh) {
  const mid = [(A[0] + B[0]) / 2, (A[1] + B[1]) / 2], d = Math.hypot(mid[0] - C[0], mid[1] - C[1]) || 1;
  const u = [(mid[0] - C[0]) / d, (mid[1] - C[1]) / d], n = [-u[1], u[0]];
  const at = (x, y) => [C[0] + u[0] * x + n[0] * y, C[1] + u[1] * x + n[1] * y];
  const loc = (P) => [(P[0] - C[0]) * u[0] + (P[1] - C[1]) * u[1], (P[0] - C[0]) * n[0] + (P[1] - C[1]) * n[1]];
  const [xa, ya] = loc(A), [xb, yb] = loc(B), sa = ya <= yb ? -1 : 1;
  const yk = Math.min(Math.max(0.6 * hh, Math.min(Math.abs(ya), Math.abs(yb))), 1.2 * hh), blade = Math.max(1.4 * hh, 1.6 * yk);
  const xK = Math.max(Math.min(xa, xb) - 0.3 * hh, blade), xP = xK - Math.sqrt(blade * blade - yk * yk);
  const ka = at(xK, sa * yk), kb = at(xK, -sa * yk), pivot = at(xP, 0);
  const end = pos === "a" ? ka : pos === "b" ? kb : at(xP + 0.85 * blade, 0);
  return { u, n, at, pivot, ka, kb, end, xP, xK, yk, blade, sideA: sa,
           leadA: [ka, at(xa, sa * yk), A], leadB: [kb, at(xb, -sa * yk), B] };
}

// a transformer's two windings a1 → b1 and a2 → b2 (px): each winding's frame, its humps' side (bulge: +1 along its
// frame's n, toward the other winding), the core's middle, direction and half-length (between the windings, along the
// first), the windings' half-length hh (shortened to fit the shorter winding)
export function transformerGeometry(A1, B1, A2, B2, h) {
  const w1 = frameOf(A1, B1), w2 = frameOf(A2, B2), hh = Math.max(4, Math.min(h, w1.len / 2 - 2, w2.len / 2 - 2));
  const d = [w2.M[0] - w1.M[0], w2.M[1] - w1.M[1]];
  const bulge1 = d[0] * w1.n[0] + d[1] * w1.n[1] < 0 ? -1 : 1, bulge2 = d[0] * w2.n[0] + d[1] * w2.n[1] > 0 ? -1 : 1;
  return { w1, w2, hh, bulge1, bulge2, coreC: [(w1.M[0] + w2.M[0]) / 2, (w1.M[1] + w2.M[1]) / 2], coreU: w1.u, coreHalf: 1.15 * hh };
}

// The current paths of a part for the accessible list (EX4 step F-S4): {sub, a, b, i} from the point a to the point b
// with the current i (A) along it; an end that is the rheostat's slider is "slider", the earth's "earth". A two-terminal
// part: its one path; a rheostat: its winding from a to the slider (the current into a) and from the slider to b (the
// current out of b); a transformer's windings; a two-way switch: from c to the contact it is on; an earth: its point to
// the earth (`earthI`, wireCurrents' earth current there).
export function partPaths(p, I, { switches = null, earthI = null } = {}) {
  const at = (pin) => I[`${p.id}.${pin}`], num = (x) => (typeof x === "number" ? x : null);
  if (p.kind === "rheostat") return [{ sub: "a", a: p.pins.a, b: "slider", i: num(at("a")) },
                                     { sub: "b", a: "slider", b: p.pins.b, i: typeof at("b") === "number" ? -at("b") : null }];
  if (p.kind === "transformer_core") return [{ sub: "1", a: p.pins.a1, b: p.pins.b1, i: num(at("a1")) },
                                             { sub: "2", a: p.pins.a2, b: p.pins.b2, i: num(at("a2")) }];
  if (p.kind === "switch2") { const s = switchPos(p, switches); return s ? [{ sub: "", a: p.pins.c, b: p.pins[s], i: num(at("c")) }] : []; }
  if (p.kind === "earth") return [{ sub: "", a: p.at, b: "earth", i: num(earthI) }];
  if (isEarthing(p) || KINDS[p.kind].length !== 2) return [];
  return [{ sub: "", a: p.from, b: p.to, i: num(I[p.id]) }];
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
    const wc = wireCurrents(L, I, { switches: state.switches || null });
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
    for (const p of L.parts) drawPart(g, p, I, { X, pt, S, h, ink, muted, accent, bad, scaleI, fs, wc });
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
    // (a new kind's end that is no point — a rheostat's slider, the earth — carries its own name: aName, bName)
    const side = (q, pt) => (pt === q.a && q.aName ? q.aName : pt === q.b && q.bName ? q.bName : sideOf(pt, q.id));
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
    if (NEW_KINDS[p.kind]) return NEW_KINDS[p.kind](g, p, I, o);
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
          if (lamp.level > 1) {  // brighter than the display's full scale (an over-driven lamp, S46): a glow beyond the
            // glass, its radius growing with log₁₀ of the level (×10: 1.45 r, ×100: 1.9 r, capped at ×1000)
            const R = r * (1 + 0.45 * Math.min(Math.log10(lamp.level), 3));
            const gr = g.createRadialGradient(0, 0, r, 0, 0, R);
            gr.addColorStop(0, `rgba(${cr},${cg},${cb},0.75)`); gr.addColorStop(1, `rgba(${cr},${cg},${cb},0)`);
            g.fillStyle = gr; g.beginPath(); g.arc(0, 0, R, 0, 2 * Math.PI); g.arc(0, 0, r, 0, 2 * Math.PI, true); g.fill();
          }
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
    if (p.ends && KINDS[p.kind].length === 2) endsText(g, p, frameOf(A, B, side), off - 6, fs);  // EX4 F-S4: an input's name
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

  // --- EX4 step F-S4: the new kinds ---------------------------------------------------------------------------------------
  // `ends`: two texts at a two-terminal part's two ends, drawn as written (a meter's sockets «mA», «A», «COM»; «+», «−»),
  // just past the body (half-length r) on the name's side
  function endsText(g, p, f, r, fs) {
    g.font = `${Math.max(9, fs - 2)}px system-ui, sans-serif`;
    p.ends.forEach((txt, k) => {
      if (!txt) return;
      const x = (k ? 1 : -1) * (r + 4), q = f.at(x, -(0.5 * fs + 3)), w = g.measureText(designator(txt)).width;
      const along = f.at(x + (k ? 1 : -1) * (w / 2 + 2), -(0.5 * fs + 3));
      labelText(g, designator(txt), Math.abs(f.u[0]) > 0.7 ? along : q, [-f.n[0], -f.n[1]]);
    });
    g.font = `${fs}px system-ui, sans-serif`;
  }
  const leadsOf = (g, segs, I, o) => {  // [[[px…], i], …]: each lead as wide as its current
    g.lineCap = "round"; g.lineJoin = "round";
    for (const [pts, i] of segs) {
      const wd = widthOf(i, o.scaleI);
      g.lineWidth = wd.w; g.strokeStyle = wd.over ? o.bad : o.ink;
      g.beginPath(); pts.forEach((q, m) => (m ? g.lineTo(...q) : g.moveTo(...q))); g.stroke();
    }
  };
  // a current's arrow at `at` along u and its value beyond it along the normal nv; the record of an accessible entry
  function currentMark(g, rec, i, at, u, nv) {
    if (typeof i !== "number") return;
    const s = arrowSign(i);
    arrowGlyph(g, at, u, s);
    rec.dir = s; rec.I = i; rec.text = siText(i === 0 ? 0 : Math.abs(i), "A"); rec.arrowXY = at;
    labelText(g, rec.text, [at[0] + nv[0] * 12, at[1] + nv[1] * 12], nv);
  }
  const nameOf = (p) => [p.label ? designator(p.label) : "", p.value ? displayText(p.value) : ""].filter(Boolean).join(" ");
  const nameWithReading = (p) => {
    const reading = (state.readings || {})[p.id];
    return [nameOf(p), reading !== undefined ? `[${displayText(reading)}]` : ""].filter(Boolean).join(" ");
  };
  const inFrame = (g, f, body) => {  // draw in a part's frame: x along u, y along n
    g.save(); g.translate(...f.M); g.rotate(Math.atan2(f.u[1], f.u[0])); if (f.side === -1) g.scale(1, -1);
    body(); g.restore();
  };
  const humps = (g, x0, hh, bulge) => {  // a winding of four half-turns from x0 to x0 + 2hh, bulging to bulge·y
    g.beginPath();
    for (let m = 0; m < 4; m++) { const cx = x0 + (m + 0.5) * hh / 2; if (bulge > 0) g.arc(cx, 0, hh / 4, Math.PI, 0, true); else g.arc(cx, 0, hh / 4, Math.PI, 0); }
    g.stroke();
  };

  // the two-terminal new kinds: a coil on its core, a cell, a resistance wire on its board
  function drawTwoNew(g, p, I, o) {
    const { pt, h, ink, muted, fs } = o, canvasC = css("--canvas") || "#fff";
    const f = frameOf(pt(p.from), pt(p.to), p.side === -1 ? -1 : 1), { len, u, n, M } = f, hh = Math.max(4, Math.min(h, len / 2 - 2));
    const hb = p.kind === "resistance_wire" ? Math.max(4, Math.min(len / 2 - 2, Math.max(hh, 0.4 * len)))
      : p.kind === "cell" && p.internal ? Math.max(4, Math.min(len / 2 - 2, 2.2 * hh)) : hh;
    const i = I[p.id], wd = widthOf(i, o.scaleI);
    const sign = (txt, x, y) => { const q = f.at(x, y); g.save(); g.font = `bold ${fs}px system-ui, sans-serif`; g.fillStyle = ink; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(txt, ...q); g.restore(); };
    let off = 0.6 * hh + 6;
    if (p.kind === "resistance_wire") {  // the board under the wire, muted: it is not part of the circuit
      inFrame(g, f, () => {
        g.fillStyle = css("--grid") || "#e9ecef"; g.strokeStyle = muted; g.lineWidth = 1;
        g.fillRect(-hb - 0.3 * hh, -0.5 * hh, 2 * hb + 0.6 * hh, hh); g.strokeRect(-hb - 0.3 * hh, -0.5 * hh, 2 * hb + 0.6 * hh, hh);
      });
      off = 0.5 * hh + 6;
    }
    leadsOf(g, [[[f.A, f.at(-hb, 0)], i], [[f.at(hb, 0), f.B], i]], I, o);
    inFrame(g, f, () => {
      g.lineWidth = 2; g.strokeStyle = ink; g.fillStyle = canvasC; g.lineCap = "round";
      if (p.kind === "inductor_core") {  // S00585: the winding, the core's line beside it (a gap: the yoke removed)
        humps(g, -hh, hh, -1);
        g.lineWidth = 2.5;
        for (const [x0, x1] of coreSegments(p.core || "closed", hh, 0.36 * hh)) { g.beginPath(); g.moveTo(x0, -0.47 * hh); g.lineTo(x1, -0.47 * hh); g.stroke(); }
      } else if (p.kind === "cell") {  // S00898: the long thin line the positive pole (from), the short thick one negative
        const xc = p.internal ? -0.5 * hb : 0, rx0 = p.internal ? 0.1 * hb : 0, rx1 = p.internal ? 0.85 * hb : 0;
        g.beginPath(); g.moveTo(-hb, 0); g.lineTo(xc - 0.15 * hh, 0); g.moveTo(xc + 0.15 * hh, 0); g.lineTo(p.internal ? rx0 : hb, 0);
        if (p.internal) { g.moveTo(rx1, 0); g.lineTo(hb, 0); }
        g.stroke();
        g.beginPath(); g.moveTo(xc - 0.15 * hh, -0.6 * hh); g.lineTo(xc - 0.15 * hh, 0.6 * hh); g.stroke();
        g.lineWidth = 4; g.beginPath(); g.moveTo(xc + 0.15 * hh, -0.3 * hh); g.lineTo(xc + 0.15 * hh, 0.3 * hh); g.stroke(); g.lineWidth = 2;
        if (p.internal) {  // the internal resistance in series, inside the cell's dashed case
          g.fillRect(rx0, -0.2 * hh, rx1 - rx0, 0.4 * hh); g.strokeRect(rx0, -0.2 * hh, rx1 - rx0, 0.4 * hh);
          g.strokeStyle = muted; g.lineWidth = 1.2; g.setLineDash([4, 3]);
          g.strokeRect(-hb, -hh, 2 * hb, 2 * hh); g.setLineDash([]);
        }
      } else {  // the wire on its board: a long narrow resistor between the board's two terminal posts
        g.fillRect(-hb, -0.14 * hh, 2 * hb, 0.28 * hh); g.strokeRect(-hb, -0.14 * hh, 2 * hb, 0.28 * hh);
        g.fillStyle = ink; for (const x of [-hb, hb]) { g.beginPath(); g.arc(x, 0, 3.2, 0, 2 * Math.PI); g.fill(); }
      }
    });
    if (p.kind === "cell") {
      const xc = p.internal ? -0.5 * hb : 0;
      sign("+", xc - 0.5 * hh, 0.62 * hh);
      if (p.internal) {
        g.save(); g.font = `italic ${fs}px system-ui, sans-serif`; g.fillStyle = ink; g.textAlign = "center"; g.textBaseline = "middle";
        g.fillText(designator(p.r || "r"), ...f.at(0.475 * hb, 0.6 * hh)); g.restore();
        off = hh + 6;
      }
    }
    g.fillStyle = ink; g.font = `${fs}px system-ui, sans-serif`;
    const txt = nameWithReading(p);
    if (txt) labelText(g, txt, f.at(0, -off), [-n[0], -n[1]]);
    if (p.ends) endsText(g, p, f, hb, fs);
    const rec = { id: p.id, label: nameOf(p) || p.id, kind: p.kind, I: typeof i === "number" ? i : null, dir: 0, text: "", a: p.from, b: p.to, xy: M, width: wd.w, over: wd.over };
    if (p.arrow !== false) currentMark(g, rec, i, f.at(0, off + 6), u, n);
    info.parts.push(rec);
  }

  // a slide rheostat: the winding, the slider's arrow on it at pos, each piece's current
  function drawRheostat(g, p, I, o) {
    const { pt, h, ink, fs } = o, pin = (q) => I[`${p.id}.${q}`];
    const G = rheostatGeometry(pt(p.pins.a), pt(p.pins.b), pt(p.pins.w), p.pos, Math.min(h, 0.5 * Math.hypot(...[0, 1].map((k) => pt(p.pins.b)[k] - pt(p.pins.a)[k])) - 2));
    const f = G.frame, s = G.side, ia = pin("a"), ib = pin("b"), iw = pin("w");
    leadsOf(g, [[[f.A, f.at(-G.hb, 0)], ia], [[f.at(G.hb, 0), f.B], ib], [G.lead, iw]], I, o);
    inFrame(g, f, () => { g.lineWidth = 2; g.strokeStyle = ink; g.fillStyle = css("--canvas") || "#fff";
      g.fillRect(-G.hb, -G.ht, 2 * G.hb, 2 * G.ht); g.strokeRect(-G.hb, -G.ht, 2 * G.hb, 2 * G.ht); });
    // the slider: a line from the top of its lead onto the winding, its arrowhead touching the winding (S00559)
    const d = [G.tip[0] - G.top[0], G.tip[1] - G.top[1]], dl = Math.hypot(...d) || 1, e = [d[0] / dl, d[1] / dl], a = 7;
    g.lineWidth = 2; g.strokeStyle = ink; g.fillStyle = ink;
    g.beginPath(); g.moveTo(...G.top); g.lineTo(G.tip[0] - e[0] * a, G.tip[1] - e[1] * a); g.stroke();
    g.beginPath(); g.moveTo(...G.tip); g.lineTo(G.tip[0] - e[0] * a - e[1] * 4, G.tip[1] - e[1] * a + e[0] * 4);
    g.lineTo(G.tip[0] - e[0] * a + e[1] * 4, G.tip[1] - e[1] * a - e[0] * 4); g.closePath(); g.fill();
    g.font = `${fs}px system-ui, sans-serif`;
    // the name on the slider's side, beside the part of the winding the slider's lead does not cross (the longer one)
    // (a part drawn across the screen: the text starts at that piece's edge and runs away from the slider)
    const txt = nameWithReading(p), xW = f.local(G.lead[2])[0], lo = Math.min(G.x, xW), hi = Math.max(G.x, xW);
    const towardA = lo + G.hb >= G.hb - hi, across = Math.abs(f.u[0]) > 0.7, tw = txt ? g.measureText(txt).width : 0;
    const xName = across ? (towardA ? lo - 6 - tw / 2 : hi + 6 + tw / 2)
      : towardA ? (-G.hb + Math.max(-G.hb, lo)) / 2 : (Math.min(G.hb, hi) + G.hb) / 2;
    if (txt) labelText(g, txt, f.at(xName, s * (G.ht + 6)), [s * f.n[0], s * f.n[1]]);
    const out = [-s * f.n[0], -s * f.n[1]], slider = t("{part}'s slider", { part: p.label ? designator(p.label) : p.id });
    // the two pieces' values: the second a line further out when the two would overlap along the winding
    const xs = [(-G.hb + G.x) / 2, (G.x + G.hb) / 2], ws = partPaths(p, I).map((q) => (typeof q.i === "number" ? g.measureText(siText(Math.abs(q.i), "A")).width : 0));
    const clash = across ? Math.abs(xs[1] - xs[0]) < (ws[0] + ws[1]) / 2 + 6 : Math.abs(xs[1] - xs[0]) < fs + 4;
    partPaths(p, I).forEach((path, k) => {
      const rec = { id: p.id, sub: path.sub, label: nameOf(p) || p.id, kind: p.kind, I: null, dir: 0, text: "", a: path.a, b: path.b,
                    aName: path.a === "slider" ? slider : null, bName: path.b === "slider" ? slider : null, xy: f.at(xs[k], 0) };
      const extra = clash && k === 1 ? (across ? fs + 4 : Math.max(ws[0], 30) + 22) : 0;
      if (p.arrow !== false) currentMark(g, rec, path.i, f.at(xs[k], -s * (G.ht + 8 + extra)), f.u, out);
      info.parts.push(rec);
    });
  }

  // a two-way switch: the blade from its pivot onto the contact chosen
  function drawSwitch2(g, p, I, o) {
    const { pt, h, ink, fs } = o, pin = (q) => I[`${p.id}.${q}`];
    const pos = switchPos(p, state.switches || null), G = switch2Geometry(pt(p.pins.c), pt(p.pins.a), pt(p.pins.b), pos, h);
    leadsOf(g, [[[pt(p.pins.c), G.pivot], pin("c")], [G.leadA, pin("a")], [G.leadB, pin("b")]], I, o);
    g.lineWidth = 2; g.strokeStyle = ink; g.lineCap = "round"; g.beginPath(); g.moveTo(...G.pivot); g.lineTo(...G.end); g.stroke();
    g.fillStyle = ink; for (const q of [G.pivot, G.ka, G.kb]) { g.beginPath(); g.arc(...q, 2.5, 0, 2 * Math.PI); g.fill(); }
    g.font = `${fs}px system-ui, sans-serif`;
    // the name between the two contacts, past them; the current beside the blade, on its outer side
    const txt = nameWithReading(p);
    if (txt) labelText(g, txt, G.at(G.xK + 6, 0), G.u);
    for (const path of partPaths(p, I, { switches: state.switches || null })) {
      const rec = { id: p.id, label: nameOf(p) || p.id, kind: p.kind, I: null, dir: 0, text: "", a: path.a, b: path.b, xy: G.pivot };
      const bl = Math.hypot(G.end[0] - G.pivot[0], G.end[1] - G.pivot[1]) || 1, ub = [(G.end[0] - G.pivot[0]) / bl, (G.end[1] - G.pivot[1]) / bl];
      const sd = pos === "b" ? -G.sideA : G.sideA, nb = [-ub[1], ub[0]], out = (nb[0] * G.n[0] + nb[1] * G.n[1]) * sd > 0 ? nb : [-nb[0], -nb[1]];
      const mid = [(G.pivot[0] + G.end[0]) / 2 + out[0] * 10, (G.pivot[1] + G.end[1]) / 2 + out[1] * 10];
      if (p.arrow !== false) currentMark(g, rec, path.i, mid, ub, out);
      info.parts.push(rec);
    }
  }

  // a transformer on its core: the windings bulging toward the core, the core's line between them (a gap: the yoke
  // removed), the dots at the windings' starts, each winding's current
  function drawTransformerCore(g, p, I, o) {
    const { pt, h, ink, fs } = o, pin = (q) => I[`${p.id}.${q}`];
    const G = transformerGeometry(pt(p.pins.a1), pt(p.pins.b1), pt(p.pins.a2), pt(p.pins.b2), h), hh = G.hh;
    const ws = [[G.w1, G.bulge1, "a1", "b1"], [G.w2, G.bulge2, "a2", "b2"]];
    for (const [f, b, ka, kb] of ws) {
      leadsOf(g, [[[f.A, f.at(-hh, 0)], pin(ka)], [[f.at(hh, 0), f.B], pin(kb)]], I, o);
      inFrame(g, f, () => { g.lineWidth = 2; g.strokeStyle = ink; humps(g, -hh, hh, b); });
      const dot = f.at(-hh, -b * 0.45 * hh); g.fillStyle = ink; g.beginPath(); g.arc(...dot, 2.5, 0, 2 * Math.PI); g.fill();
    }
    g.lineWidth = 2.5; g.strokeStyle = ink;
    for (const [x0, x1] of coreSegments(p.core || "closed", G.coreHalf, 0.36 * hh)) {
      g.beginPath(); g.moveTo(G.coreC[0] + G.coreU[0] * x0, G.coreC[1] + G.coreU[1] * x0);
      g.lineTo(G.coreC[0] + G.coreU[0] * x1, G.coreC[1] + G.coreU[1] * x1); g.stroke();
    }
    g.font = `${fs}px system-ui, sans-serif`;
    const txt = nameWithReading(p), up = [-G.coreU[0], -G.coreU[1]];
    if (txt) labelText(g, txt, [G.coreC[0] + up[0] * (G.coreHalf + 6), G.coreC[1] + up[1] * (G.coreHalf + 6)], up);
    const paths = partPaths(p, I);
    ws.forEach(([f, b], k) => {
      const outN = [-b * f.n[0], -b * f.n[1]];
      if (p.windings && p.windings[k] !== undefined && p.windings[k] !== null && p.windings[k] !== "")
        labelText(g, designator(p.windings[k]), f.at(hh + 0.4 * fs, -b * (0.2 * hh + 4)), outN);
      const rec = { id: p.id, sub: String(k + 1), label: `${nameOf(p) || p.id} (${k + 1})`, kind: p.kind, I: null, dir: 0, text: "",
                    a: paths[k].a, b: paths[k].b, xy: f.M };
      if (p.arrow !== false) currentMark(g, rec, paths[k].i, f.at(0, -b * (0.35 * hh + 10)), f.u, outN);
      info.parts.push(rec);
    });
  }

  // protective earthing (S00202): the earth symbol in a circle, below its point; arrow: the current into the earth there
  function drawEarth(g, p, I, o) {
    const { pt, h, ink, fs } = o, [x, y] = pt(p.at), r = 0.5 * h;
    g.strokeStyle = ink; g.lineWidth = 2; g.beginPath(); g.moveTo(x, y); g.lineTo(x, y + 1.05 * h);
    for (const [w, dy] of [[0.36, 1.05], [0.24, 1.25], [0.1, 1.45]]) { g.moveTo(x - w * h, y + dy * h); g.lineTo(x + w * h, y + dy * h); }
    g.stroke(); g.lineWidth = 1.5; g.beginPath(); g.arc(x, y + 1.25 * h, r, 0, 2 * Math.PI); g.stroke();
    const at = (o.wc && o.wc.earth) ? o.wc.earth.get(p.at) : null;
    const rec = { id: p.id, label: p.label ? designator(p.label) : t("ground"), kind: p.kind, I: null, dir: 0, text: "", a: p.at, b: "earth",
                  bName: t("ground"), xy: [x, y] };
    g.font = `${fs}px system-ui, sans-serif`;
    if (p.label) labelText(g, designator(p.label), [x, y + 1.25 * h + r + 3], [0, 1]);
    if (p.arrow === true) currentMark(g, rec, at === undefined ? null : at, [x + r + 8, y + 0.55 * h], [0, 1], [1, 0]);
    info.parts.push(rec);
  }

  const NEW_KINDS = { inductor_core: drawTwoNew, cell: drawTwoNew, resistance_wire: drawTwoNew, rheostat: drawRheostat,
                      switch2: drawSwitch2, transformer_core: drawTransformerCore, earth: drawEarth };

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
