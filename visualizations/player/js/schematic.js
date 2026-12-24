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
//     scale: {I: <A at the full width>, m?: grid units per metre for the bodies drawn to scale (AB4-c step F-S5)},
//     margin?: grid units kept around the points for the labels (1.1) }
//   bodies (AB4-c step F-S5: magnets, tubes, Lenz's rings, levers, masses, pulleys, ropes, inclines, blocks,
//   dynamometers, dimensions; see BODY_KINDS) and the coil drawn to scale are parts too: their sizes in metres, drawn at
//   scale.m around their point, their pose and motion the frame's state.bodies[id] (bodyGeometry), the drawing placed
//   over their stated travels (bodyPoses), what each says decided in bodyView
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
  // AB4-c step F-S5 (design lfphys/sources/explore_AB4_2026-12-19_design.md §4.1–§4.3): a coil drawn to scale in its
  // section through the axis (two terminals), and the bodies of S31 and S08, which are no circuit's elements (no pins;
  // BODY_KINDS says what each draws)
  coil: ["from", "to"],
  magnet: [], tube: [], gate: [], ring_bar: [], lever: [], masses: [], pulley: [], rope: [], incline: [], block: [], dynamometer: [],
  dimension: [],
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
  bodyExtent(L);  // the bodies drawn to scale (F-S5): their sizes, references and fits, in every pose of their travels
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
    if (isBody(p)) continue;  // a body (F-S5) is no element of the circuit computed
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

// --- AB4-c step F-S5: bodies drawn to scale (design lfphys/sources/explore_AB4_2026-12-19_design.md §4.1–§4.3) --------
// The bodies of the induction and simple-machine benches, each drawn from the world's data: its sizes in metres (drawn
// at the layout's scale.m grid units per metre, so the bodies of one drawing are to scale with one another), its point,
// and its pose and motion from the frame (state.bodies[id]); nothing is drawn that the world did not give.
// Conventions (review AB4-FS5 F-12, F-17; visualizations/RULES.md «AB4-c's bodies» maps the engine's onto them):
//  - the layout's angles are degrees (angle, axis, angle_deg), the frame's (state.bodies) radians (theta, phi,
//    axis_rad), all counterclockwise as seen on the screen, 0 to the right (90° up);
//  - a displacement d is [x, y] in metres with y up; positions along a bar (holes_m, pivot_m, com_m) are measured from
//    the bar's middle;
//  - the benches of S08 are side views (gravity down the screen), the ring bar is seen from above;
//  - a body refers to another as {part, anchor} (its anchors below) or to a named point.
// A body that moves in the frames states its travel (travel_m, travel_rad: the placement takes the drawing over it, so
// the frame's motion neither leaves the canvas nor rescales the drawing; bodyPoses).
//  magnet       a cylinder magnet: length_m, diameter_m, north (+1: the N pole at the end toward its axis, −1: the other
//               end), at + axis (deg), or in: a tube's or a coil's id (their centre and axis, the magnet's diameter
//               checked against their bore); spin: true marks its spin axis (normal to the screen) at its centre; state
//               z (m along the axis from that centre), v (m/s along it: an arrow), phi (rad: the magnet turned about
//               its centre, its spin axis normal to the screen: S31's generator; not in a tube or a coil); travel_m
//               [z0, z1], travel_rad [phi0, phi1]. The halves are two greys with their letters: an NdFeB magnet is
//               plated metal with no pole colours, and the school colours differ (LD and UK kits paint N red, Russian
//               school magnets N blue). end_on: true: a cylinder magnetised across its axis, seen along that axis (S31's
//               generator): a disc of diameter_m, its two halves the poles, north toward axis turned by phi (P-31).
//               A magnet in a bore too small for its letters has them outside the wall beside it
//  tube         a tube in its section through the axis: length_m, bore_m (inner diameter), wall_m, material (copper,
//               aluminium, plastic), at (its centre) + axis (deg, −90 by default: downward); state d; travel_m [d0, d1]
//               (its walls are drawn at least 4 px wide in their material's colour beside the bore drawn to scale);
//               label_side: "left": its name and material to the left of its upper end, clear of a gate there
//  gate         a light gate (P-31, S31's tubes): at ({part, anchor}: a tube's end, whose axis the beam crosses; or a point
//               + axis), span_m (the beam's length between the two housings; drawn at least 24 px to each side), box_m ([along the axis, across it] of a
//               housing); the beam dashed
//  coil         a coil in its section through the axis (pins from, to: its terminals): at (its centre) + axis, length_m,
//               bore_m (inner width), outer_m (outer width); sense (+1: a positive current from → to circulates
//               right-handed about the axis, −1: left-handed) marks each side of the winding ⊗ (into the screen) or
//               ⊙ (out of it) for the current computed (none without sense or current); leads from the winding's
//               ends (from at the axis's tail, to at its head) to the terminals, on the side of the axis where the
//               terminals' middle lies (the from terminal's side when that middle is on the axis's line; side ±1 sets it);
//               ends: two texts at its terminals, from's and to's, between them (P-31: a coil's sockets «1», «2»);
//               name_side "leads": its name on the side of its leads (the other side is the default)
//  ring_bar     Lenz's rings on a bar pivoted at its middle, seen from above: at (the pivot), angle (deg, the bar at
//               rest), arm_m (pivot to a ring's centre), bar_w_m, ring_d_m (outer diameter), band_m (the band's width
//               along the ring's axis), wall_m (the bore's hidden edges dashed), rings: [{cut, gap_m}] (ring 0 at the
//               bar's end toward angle, ring 1 opposite; a cut ring's slit drawn at the ring's top, where a view from
//               above sees it); a ring's axis is the bar turned by +90°; state theta (rad), i: [A, A] (positive:
//               right-handed about the ring's axis: on the ring's top it flows along the bar toward ring 0's end, so
//               away from the pivot on ring 0 and toward it on ring 1); travel_rad [theta0, theta1]. strip: true (P-31):
//               one strip as wide as the rings (bar_w_m = band_m) whose two ends are curled into the rings under it, so
//               that the whole is 2 (arm_m + ring_d_m/2) long; a cut ring's slit_deg places its slit that angle from the
//               ring's top toward the outer end (0 by default)
//  lever        a bar with holes on a pivot pin (side view): at (the pivot), length_m, height_m, pivot_m (the pivot
//               from the bar's middle, along the bar), holes_m (the holes from the bar's middle), hole_d_m, pin_r_m,
//               com (true: the bar's centre of mass marked, at its middle or at com_m [along, across] from it),
//               numbers (true: each hole numbered outward from the pivot on each side, 0 at the pivot) or hole_labels
//               (a text per hole, as written); state theta (rad); travel_rad [theta0, theta1]; anchors h0, h1, …
//               (the holes), pivot, centre
//  masses       slotted masses on a hanger: n, mass_g (each), hanger_g, disc_d_m, disc_t_m, rod_m (the discs and the
//               base plate, half a disc thick, must fit on it), line_m (the string from the anchor to the hanger's
//               loop); hang: {part, anchor}, or at + state d (travel_m [d0, d1]): hanging; or on: {part, anchor}:
//               standing on it (a block's top: along its surface's normal); side −1: the total's text on the left;
//               anchors top, bottom, stack (the top disc's upper face)
//  pulley       a pulley, or a block of sheaves in one frame (sheaves_m: each sheave's axle from `at`, horizontally, m;
//               one sheave at `at` by default): radius_m, at + state d (a movable one moves, all its sheaves together;
//               travel_m [d0, d1]), mount (a point its bracket goes up to: a fixed pulley or block), frame_m (the
//               axles' line to the hook below, 1.6 radius by default); state phi (rad, or one per sheave: a spoke
//               shows its turning); side −1: its name on the left; anchors axle (the frame's middle), axle0, axle1, …,
//               hook
//  rope         a rope: path [point | {part, anchor} | {pulley, sheave?, turn: "cw" | "ccw"} (the rope going round that
//               sheave, 0 by default, that way as seen), …], its straight pieces tangent to the sheaves (ropeGeometry);
//               an end at a named point is drawn fixed there (a short hatch)
//  incline      a board as an inclined plane: at (the board's lower end on the table), angle_deg, length_m, thick_m,
//               rises ("right" by default, "left"), surface ("wood" by default, or "felt": a strip felt_m thick on the
//               board); anchors low, high (its top surface's ends)
//  block        a block or a cart on an incline: on (the incline's id), length_m, height_m, wheel_r_m (a cart: its
//               wheels); state s (m along the surface from its lower end to the block's back face), v (m/s up the
//               slope: an arrow); travel_m [s0, s1]; anchors front, back, top (masses stand on it along the surface's
//               normal)
//  dynamometer  a spring dynamometer: range_N, division_N, major_N (its numbered marks; by default the 1–2–5 step
//               of at most five over the range), length_m, width_m, scale_m (the scale's length: the spring's
//               extension at full range, centred on the body), rod_m (the hook's rod out of the body at zero: the
//               spring pulls it out by the reading's extension); axis (deg, from the hook toward the handle; the
//               frame's axis_rad overrides it, in radians: travel_rad [a0, a1]), placed by hook: {part, anchor} | point
//               (the handle follows from the reading) or handle: point (+ state d, travel_m [d0, d1]; the hook
//               follows); state F (N): the pointer, at the stop and red beyond the range (the placement takes it at 0
//               and at its full range); side −1: its name and range on its lower (left) side; anchors hook, handle
//  dimension    a measured length (S08's Lab: the arms, the incline's h and l): from, to (point | {part, anchor}), along
//               ("line" by default, "x": the horizontal distance, "y": the vertical one), offset_m (the dimension
//               line's offset, positive to the left of from → to as seen), text (the world's, as written; by default
//               the length drawn, from the world's sizes)
export const BODY_KINDS = { magnet: 1, tube: 1, gate: 1, ring_bar: 1, lever: 1, masses: 1, pulley: 1, rope: 1, incline: 1, block: 1, dynamometer: 1,
                            dimension: 1 };
export const isBody = (p) => !!BODY_KINDS[p.kind];
const SCALED = { ...BODY_KINDS, coil: 1 };
// the fills of the bodies' sections, and (MATERIAL_INK) the opaque colours their thin walls are stroked in
export const MATERIALS = { copper: "rgba(184,115,51,0.6)", aluminium: "rgba(170,178,189,0.65)", plastic: "rgba(120,170,215,0.3)" };
export const MATERIAL_INK = { copper: "#c06a2b", aluminium: "#9aa5b1", plastic: "#5b9bd5" };
export const dirOf = (deg) => { const a = (deg * Math.PI) / 180; return [Math.cos(a), -Math.sin(a)]; };
const fromRad = (a) => [Math.cos(a), -Math.sin(a)];
// u turned counterclockwise as seen by a (rad)
export const turn = (u, a) => [u[0] * Math.cos(a) + u[1] * Math.sin(a), -u[0] * Math.sin(a) + u[1] * Math.cos(a)];
const add = (P, v, s = 1) => [P[0] + v[0] * s, P[1] + v[1] * s];
// u turned by +90° as seen (counterclockwise): right → up
export const perp = (u) => [u[1], -u[0]];
// the corners of a rectangle x0…x1 along u and y0…y1 along n about C
export const quadOf = (C, u, n, x0, x1, y0, y1) => [add(add(C, u, x0), n, y0), add(add(C, u, x1), n, y0), add(add(C, u, x1), n, y1), add(add(C, u, x0), n, y1)];
const num = (...xs) => { for (const x of xs) if (typeof x === "number" && Number.isFinite(x)) return x; return undefined; };
const unit2 = (A, B) => { const d = Math.hypot(B[0] - A[0], B[1] - A[1]) || 1; return [(B[0] - A[0]) / d, (B[1] - A[1]) / d]; };
const dot = (a, b) => a[0] * b[0] + a[1] * b[1];

// The side of a winding's section at r̂ (a unit vector across the axis u, on the screen) that a positive circulation
// right-handed about u crosses: +1 into the screen (⊗), −1 out of it (⊙). The screen's x right, y down and z into it
// are a right-handed frame, so the sign is that of (u × r̂)·ẑ.
export const circulationMark = (u, r) => Math.sign(u[0] * r[1] - u[1] * r[0]);
// Where a ring's current flows on its top as seen from above, for a positive circulation right-handed about the ring's
// axis a (on the screen): a × (toward the viewer) = (−a_y, a_x) in the screen's x right, y down
export const topFlow = (a) => [-a[1], a[0]];
// a 1–2–5 step giving at most `most` steps over `span` (a dynamometer's numbered marks: 4 N by 1 N, 1 N by 0.2 N)
export function majorStep(span, most = 10) {
  if (!(span > 0)) return 1;
  let s = 10 ** Math.floor(Math.log10(span / most));
  for (const f of [1, 2, 5, 10]) if (span / (f * s) <= most) return f * s;
  return 10 * s;
}

// A rope's path (px, the screen's y down): its nodes {P, r, s} (a point: r 0; a sheave's centre, radius and the sense
// the rope goes round it, s +1 counterclockwise as seen, −1 clockwise), the straight pieces between consecutive nodes
// tangent to both (the node's centre on the rope's left at distance r when s is +1, on its right when −1: an outer
// tangent for equal senses, a crossed one for opposite senses), the arcs on the sheaves between the piece arriving and
// the piece leaving, and the rope's length (px). Refused: two nodes whose tangent does not exist (one sheave inside the
// other's reach). A rope that passes a sheave by, so that the sense given would wrap it a full turn round it (a sweep
// within 10⁻⁶ rad of 2π: review AB4-FS5 F-13), takes no arc there and says so (touch: false).
export function ropeGeometry(nodes) {
  const up = (P) => [P[0], -P[1]], segs = [], arcs = [];
  let length = 0;
  for (let k = 0; k + 1 < nodes.length; k++) {
    const A = nodes[k], B = nodes[k + 1], C1 = up(A.P), C2 = up(B.P), r1 = (A.r || 0) * (A.s || 1), r2 = (B.r || 0) * (B.s || 1);
    const D = [C2[0] - C1[0], C2[1] - C1[1]], d = Math.hypot(D[0], D[1]), q = (r2 - r1) / d;
    if (!(d > 0) || Math.abs(q) > 1) throw new Error(`schematic: a rope cannot run from node ${k} to node ${k + 1}: they overlap`);
    const g = Math.atan2(D[1], D[0]) + Math.acos(q), nL = [Math.cos(g), Math.sin(g)];
    const T1 = [C1[0] - r1 * nL[0], C1[1] - r1 * nL[1]], T2 = [C2[0] - r2 * nL[0], C2[1] - r2 * nL[1]];
    segs.push([up(T1), up(T2)]);
    length += Math.hypot(T2[0] - T1[0], T2[1] - T1[1]);
  }
  for (let k = 1; k + 1 < nodes.length; k++) {
    const N = nodes[k];
    if (!N.r) continue;
    const C = up(N.P), a0 = Math.atan2(-segs[k - 1][1][1] - C[1], segs[k - 1][1][0] - C[0]), a1 = Math.atan2(-segs[k][0][1] - C[1], segs[k][0][0] - C[0]);
    const tau = 2 * Math.PI;
    let sweep = N.s > 0 ? (((a1 - a0) % tau) + tau) % tau : (((a0 - a1) % tau) + tau) % tau, touch = true;
    if (sweep > tau - 1e-6) { sweep = 0; touch = false; }
    arcs.push({ C: N.P, r: N.r, a0, a1, ccw: N.s > 0, sweep, touch, node: k });
    length += N.r * sweep;
  }
  return { segs, arcs, length };
}

// Every scaled part's geometry (px; X: a grid point to px, pxPerM: px per metre) from the layout and the frame's
// state.bodies: a Map id → {kind, …, anchors, ext (the points that bound it)}, and G.problems (what the frame makes
// impossible but drawable: a block beyond its board, a rope passing a sheave by). Refused: a body without its sizes, a
// reference to no body or anchor, a loop of references, a magnet wider than the bore it is in or turned inside it, a
// lever's pivot or hole off the bar, slotted masses longer than their rod, a dynamometer's scale longer than its body,
// a frame's angle given in degrees where radians are asked.
export function bodyGeometry(L, bodies = {}, { X = (q) => [q[0], q[1]], pxPerM = (L.scale || {}).m, gateMin = GATE_MIN } = {}) {
  const parts = L.parts.filter((p) => SCALED[p.kind]), G = new Map();
  G.problems = [];
  if (!parts.length) return G;
  if (!(pxPerM > 0)) throw new Error("schematic: bodies drawn to scale need the layout's scale.m (grid units per metre)");
  const byId = new Map(parts.map((p) => [p.id, p])), busy = new Set();
  const S = (p) => (bodies && bodies[p.id]) || {}, m = (x) => x * pxPerM;
  const need = (p, ...keys) => { for (const k of keys) if (!(typeof p[k] === "number" && p[k] > 0)) throw new Error(`schematic: ${p.id}'s ${k} is ${p[k]}, not a positive number`); };
  const pt = (name, who) => { if (!(name in L.points)) throw new Error(`schematic: ${who} at an unknown point ${name}`); return X(L.points[name]); };
  const shift = (P, p) => { const d = S(p).d; return Array.isArray(d) ? [P[0] + m(d[0]), P[1] - m(d[1])] : P; };
  const quad = quadOf;
  const get = (id, who) => {
    const p = byId.get(id);
    if (!p) throw new Error(`schematic: ${who} refers to ${id}, not a body drawn to scale`);
    if (G.has(id)) return G.get(id);
    if (busy.has(id)) throw new Error(`schematic: ${id} refers back to itself (a loop of references)`);
    busy.add(id);
    const g = { kind: p.kind, ...GEO[p.kind](p) };
    busy.delete(id); G.set(id, g);
    return g;
  };
  const anchor = (ref, who) => {
    if (typeof ref === "string") return pt(ref, who);
    if (!ref || typeof ref !== "object") throw new Error(`schematic: ${who} hangs on nothing`);
    const g = get(ref.part, who), a = (g.anchors || {})[ref.anchor];
    if (!a) throw new Error(`schematic: ${who}: ${ref.part} has no anchor ${ref.anchor} (${Object.keys(g.anchors || {}).join(", ")})`);
    return a;
  };
  // the direction «up» at an anchor (a surface's normal: a block's top), the screen's up elsewhere
  const upAt = (ref) => (ref && typeof ref === "object" && G.has(ref.part) && (G.get(ref.part).ups || {})[ref.anchor]) || [0, -1];
  const GEO = {
    magnet(p) {
      need(p, "length_m", "diameter_m");
      const host = p.in !== undefined ? get(p.in, p.id) : null;
      if (host && !(host.kind === "tube" || host.kind === "coil")) throw new Error(`schematic: ${p.id} is in ${p.in}, not a tube or a coil`);
      if (host && p.diameter_m >= host.bore_m) throw new Error(`schematic: ${p.id} (diameter ${p.diameter_m} m) does not fit ${p.in}'s bore ${host.bore_m} m`);
      const phi = num(S(p).phi, 0);
      if (host && phi !== 0) throw new Error(`schematic: ${p.id} is in ${p.in}: it cannot turn (phi ${phi} rad)`);
      if (host && p.end_on) throw new Error(`schematic: ${p.id} is in ${p.in}: it is not seen end-on there`);
      const C0 = host ? host.C : pt(p.at, p.id), u0 = host ? host.u : dirOf(num(p.axis, 0)), u = turn(u0, phi), n = perp(u);
      const z = num(S(p).z, p.z, 0), C = add(C0, u0, m(z)), half = m(p.end_on ? p.diameter_m : p.length_m) / 2, rad = m(p.diameter_m) / 2, N = p.north === -1 ? -1 : 1;
      const north = add(C, u, N * half), south = add(C, u, -N * half);
      return { C, u, u0, n, half, rad, z, phi, spin: !!p.spin || S(p).phi !== undefined, v: num(S(p).v), hostR: host ? host.rout : 0, hostC: host ? host.C : null, hostHalf: host ? host.half : 0,
               hostWall: host ? (host.kind === "tube" ? host.rin + wallPx(host) : host.rout) : 0, endOn: !!p.end_on,
               // the side its velocity's value and its letters stand on: a coil's away from its leads
               valueSide: host && host.kind === "coil" ? [-host.side * host.n[0], -host.side * host.n[1]] : perp(u0), hostTube: !!host && host.kind === "tube", hostName: host && host.kind === "coil" && !host.nameLeads ? host.name : null,
               northSign: N, north, south, anchors: { north, south }, ext: p.end_on ? quad(C, [1, 0], [0, -1], -rad, rad, -rad, rad) : quad(C, u, n, -half, half, -rad, rad) };
    },
    gate(p) {
      need(p, "span_m");
      if (!(Array.isArray(p.box_m) && p.box_m.length === 2 && p.box_m.every((x) => typeof x === "number" && x > 0))) throw new Error(`schematic: ${p.id}'s box_m is not [along, across] in metres`);
      const C = anchor(p.at, p.id), host = typeof p.at === "object" ? get(p.at.part, p.id) : null;
      const u = p.axis === undefined && host && host.u ? host.u : dirOf(num(p.axis, -90)), n = perp(u), h2 = Math.max(m(p.span_m) / 2, gateMin), [bl, bw] = p.box_m.map(m);
      const boxes = [1, -1].map((s) => quad(C, u, n, -bl / 2, bl / 2, s * h2, s * (h2 + bw)));
      return { C, u, n, beam: [add(C, n, -h2), add(C, n, h2)], reach: h2 + bw, boxes, anchors: {}, ext: boxes.flat() };
    },
    tube(p) {
      need(p, "length_m", "bore_m", "wall_m");
      if (!(p.material in MATERIALS)) throw new Error(`schematic: ${p.id}'s material is ${p.material}, not one of ${Object.keys(MATERIALS).join(", ")}`);
      const C = shift(pt(p.at, p.id), p), u = dirOf(num(p.axis, -90)), n = perp(u), half = m(p.length_m) / 2;
      const rin = m(p.bore_m) / 2, rout = rin + m(p.wall_m), walls = [1, -1].map((s) => quad(C, u, n, -half, half, s * rin, s * rout));
      return { C, u, n, half, rin, rout, bore_m: p.bore_m, walls, anchors: { tail: add(C, u, -half), head: add(C, u, half) }, ext: walls.flat() };
    },
    coil(p) {
      need(p, "length_m", "bore_m", "outer_m");
      if (!(p.outer_m > p.bore_m)) throw new Error(`schematic: ${p.id}'s outer width ${p.outer_m} m is not above its bore ${p.bore_m} m`);
      if (p.sense !== undefined && p.sense !== 1 && p.sense !== -1) throw new Error(`schematic: ${p.id}'s sense is ${p.sense}, not 1 or −1`);
      if (p.side !== undefined && p.side !== 1 && p.side !== -1) throw new Error(`schematic: ${p.id}'s side is ${p.side}, not 1 or −1`);
      const C = pt(p.at, p.id), u = dirOf(num(p.axis, 0)), n = perp(u), half = m(p.length_m) / 2, rin = m(p.bore_m) / 2, rout = m(p.outer_m) / 2;
      const F = pt(p.from, p.id), T = pt(p.to, p.id), mid = [(F[0] + T[0]) / 2 - C[0], (F[1] + T[1]) / 2 - C[1]];
      // the leads' side: the terminals' middle's, or (that middle on the axis's line, review AB4-FS5 F-15) the from
      // terminal's; the layout's side ±1 over both
      const mn = dot(mid, n), ref = Math.abs(mn) > 1e-9 * Math.hypot(mid[0], mid[1]) ? mn : dot([F[0] - C[0], F[1] - C[1]], n);
      const side = p.side === 1 || p.side === -1 ? p.side : ref < 0 ? -1 : 1, sections = [1, -1].map((s) => quad(C, u, n, -half, half, s * rin, s * rout));
      const marks = [1, -1].map((s) => ({ at: add(C, n, (s * (rin + rout)) / 2), side: s, sign: circulationMark(u, [n[0] * s, n[1] * s]) * (p.sense || 0) }));
      return { C, u, n, half, rin, rout, bore_m: p.bore_m, name: partName(p), nameLeads: p.name_side === "leads", sections, marks, side, leadFrom: [add(add(C, u, -half), n, side * rout), F],
               leadTo: [add(add(C, u, half), n, side * rout), T], anchors: {}, ext: sections.flat() };
    },
    ring_bar(p) {
      need(p, "arm_m", "bar_w_m", "ring_d_m", "band_m", "wall_m");
      if (!Array.isArray(p.rings) || !p.rings.length || p.rings.length > 2) throw new Error(`schematic: ${p.id}'s rings must be one or two`);
      if (!(p.arm_m > p.ring_d_m / 2)) throw new Error(`schematic: ${p.id}'s rings overlap the pivot (arm ${p.arm_m} m, ring ${p.ring_d_m} m)`);
      if (!(p.wall_m < p.ring_d_m / 2)) throw new Error(`schematic: ${p.id}'s wall ${p.wall_m} m leaves no bore in a ring of ${p.ring_d_m} m`);
      p.rings.forEach((r, k) => { if (r.cut && !(r.gap_m > 0 && r.gap_m < p.ring_d_m)) throw new Error(`schematic: ${p.id}'s cut ring ${k} needs its slit gap_m`); });
      if (p.strip && !(p.rings.length === 2 && p.bar_w_m === p.band_m)) throw new Error(`schematic: ${p.id} is one strip: two rings, its width bar_w_m the rings' band_m`);
      p.rings.forEach((r, k) => { if (r.slit_deg !== undefined && !(r.slit_deg >= 0 && r.slit_deg < 90)) throw new Error(`schematic: ${p.id}'s cut ring ${k} has its slit at ${r.slit_deg}°, not 0 to 90`); });
      const P = pt(p.at, p.id), theta = num(S(p).theta, 0), b = fromRad((num(p.angle, 0) * Math.PI) / 180 + theta), a = perp(b);
      const arm = m(p.arm_m), D = m(p.ring_d_m) / 2, w = m(p.band_m) / 2, I = S(p).i || [];
      const rings = p.rings.map((r, k) => {
        const out = k ? [-b[0], -b[1]] : b, R = add(P, out, arm);
        return { C: R, a, out, cut: !!r.cut, gap: r.cut ? m(r.gap_m) : 0, box: quad(R, b, a, -D, D, -w, w), i: num(I[k]), flow: topFlow(a) };
      });
      const bw = m(p.bar_w_m) / 2, reach = p.strip ? arm + D : arm - D, bar = quad(P, b, a, -(p.rings.length > 1 ? reach : bw), reach, -bw, bw);
      // a strip's pieces between its slits (px along the bar from the pivot), each slit as seen from above
      let pieces = null;
      if (p.strip) {
        const cuts = p.rings.flatMap((r, k) => {
          if (!r.cut) return [];
          const al = (num(r.slit_deg, 0) * Math.PI) / 180, x = (k ? -1 : 1) * (arm + D * Math.sin(al)), g2 = (m(r.gap_m) * Math.cos(al)) / 2;
          return [[x - g2, x + g2]];
        }).sort((A, B) => A[0] - B[0]);
        const xs = [-reach, ...cuts.flat(), reach];
        pieces = Array.from({ length: xs.length / 2 }, (_, j) => quad(P, b, a, xs[2 * j], xs[2 * j + 1], -bw, bw));
      }
      return { P, b, a, theta, rings, bar, pieces, D, w, inner: D - m(p.wall_m), anchors: Object.fromEntries(rings.map((r, k) => [`ring${k}`, r.C])),
               ext: [...rings.flatMap((r) => r.box), ...bar] };
    },
    lever(p) {
      need(p, "length_m", "height_m", "pin_r_m", "hole_d_m");
      const L2 = p.length_m / 2, pv = num(p.pivot_m, 0), holes = p.holes_m || [];
      if (!(Math.abs(pv) < L2)) throw new Error(`schematic: ${p.id}'s pivot ${pv} m is off its bar (half-length ${L2} m)`);
      for (const h of holes) if (!(Math.abs(h) + p.hole_d_m / 2 <= L2)) throw new Error(`schematic: ${p.id}'s hole at ${h} m is off its bar`);
      const com = p.com_m;
      if (com !== undefined && !(Array.isArray(com) && com.length === 2 && com.every((x) => Number.isFinite(x)))) throw new Error(`schematic: ${p.id}'s com_m is not [along, across] in metres`);
      if (p.hole_labels !== undefined && !(Array.isArray(p.hole_labels) && p.hole_labels.length === holes.length)) throw new Error(`schematic: ${p.id}'s hole_labels must be one text per hole`);
      const P = pt(p.at, p.id), theta = num(S(p).theta, 0), b = fromRad((num(p.angle, 0) * Math.PI) / 180 + theta), nU = perp(b);
      const Cb = add(P, b, -m(pv)), hx = holes.map((h) => add(Cb, b, m(h))), hh = m(p.height_m) / 2;
      const Cm = com ? add(add(Cb, b, m(com[0])), nU, m(com[1])) : Cb;
      // the holes' numbers (numbers: true): outward from the pivot on each side, 0 at the pivot (review AB4-FS5 F-9)
      let labels = null;
      if (p.hole_labels !== undefined) labels = p.hole_labels.map((x) => (x === null || x === undefined ? "" : x));
      else if (p.numbers) {
        labels = holes.map(() => "0");
        for (const sgn of [1, -1]) holes.map((h, k) => [sgn * (h - pv), k]).filter(([x]) => x > 1e-9).sort((A, B) => A[0] - B[0])
          .forEach(([, k], j) => { labels[k] = String(j + 1); });
      }
      const anchors = { pivot: P, centre: Cb };
      hx.forEach((q, k) => { anchors[`h${k}`] = q; });
      return { P, b, n: nU, theta, Cb, Cm, holes: hx, standAt: p.stand !== undefined ? pt(p.stand, p.id) : null, holeLabels: labels, holeR: m(p.hole_d_m) / 2, pinR: m(p.pin_r_m), hh,
               box: quad(Cb, b, nU, -m(L2), m(L2), -hh, hh), anchors, ext: quad(Cb, b, nU, -m(L2), m(L2), -hh, hh) };
    },
    masses(p) {
      need(p, "mass_g", "disc_d_m", "disc_t_m", "rod_m");
      if (!(Number.isInteger(p.n) && p.n >= 0)) throw new Error(`schematic: ${p.id}'s n is ${p.n}, not a count`);
      if ([p.hang, p.on, p.at].filter((x) => x !== undefined).length !== 1) throw new Error(`schematic: ${p.id} hangs (hang), stands (on) or is placed (at): one of the three`);
      // the base plate (half a disc thick) and the n discs must fit on the rod (review AB4-FS5 F-14)
      if (!((p.n + 0.5) * p.disc_t_m <= p.rod_m * (1 + 1e-12))) throw new Error(`schematic: ${p.id}'s ${p.n} discs of ${p.disc_t_m} m on its base plate do not fit its rod ${p.rod_m} m`);
      const r = m(p.disc_d_m) / 2, th = m(p.disc_t_m), base = th / 2, rod = m(p.rod_m);
      let up, B, loop, top;
      if (p.on !== undefined) {
        B = anchor(p.on, p.id); up = upAt(p.on); loop = add(B, up, rod); top = loop;
        const host = typeof p.on === "object" ? G.get(p.on.part) : null;  // the host's labels go above the stack
        if (host) host.stacked = Math.max(host.stacked || 0, rod + 6);
      }
      else { top = p.hang !== undefined ? anchor(p.hang, p.id) : shift(pt(p.at, p.id), p); up = [0, -1]; loop = add(top, up, -m(num(p.line_m, 0))); B = add(loop, up, -rod); }
      const across = [-up[1], up[0]], stack = base + p.n * th;
      const discs = Array.from({ length: p.n }, (_, k) => quad(B, up, across, base + k * th, base + (k + 1) * th, -r, r));
      return { top, loop, B, up, across, r, base, th, discs, plate: quad(B, up, across, 0, base, -r, r), standing: p.on !== undefined,
               total_g: p.n * p.mass_g + num(p.hanger_g, 0), anchors: { top, bottom: B, stack: add(B, up, stack) }, ups: { stack: up },
               ext: [top, ...quad(B, up, across, 0, stack, -r, r)] };
    },
    pulley(p) {
      need(p, "radius_m");
      const offs = p.sheaves_m === undefined ? [0] : p.sheaves_m;
      if (!(Array.isArray(offs) && offs.length >= 1 && offs.every((x) => Number.isFinite(x)))) throw new Error(`schematic: ${p.id}'s sheaves_m must be the sheaves' axles in metres`);
      const so = [...offs].sort((A, B) => A - B);
      for (let k = 1; k < so.length; k++) if (!(so[k] - so[k - 1] >= 2 * p.radius_m)) throw new Error(`schematic: ${p.id}'s sheaves overlap (${so[k - 1]} and ${so[k]} m, radius ${p.radius_m} m)`);
      const C = shift(pt(p.at, p.id), p), r = m(p.radius_m), axles = offs.map((x) => add(C, [1, 0], m(x)));
      const mid = [C[0] + m((so[0] + so[so.length - 1]) / 2), C[1]];
      const hook = add(mid, [0, 1], m(num(p.frame_m, 1.6 * p.radius_m))), mount = p.mount !== undefined ? pt(p.mount, p.id) : null;
      const ph = S(p).phi, phis = axles.map((_, k) => num(Array.isArray(ph) ? ph[k] : ph));
      const anchors = { axle: mid, hook };
      axles.forEach((q, k) => { anchors[`axle${k}`] = q; });
      return { C: mid, r, sheaves: axles.map((q, k) => ({ C: q, phi: phis[k] })), hook, mount, phi: phis[0], anchors,
               ext: [...axles.flatMap((q) => [[q[0] - r, q[1] - r], [q[0] + r, q[1] + r]]), hook, ...(mount ? [mount] : [])] };
    },
    incline(p) {
      need(p, "length_m", "thick_m");
      if (!(typeof p.angle_deg === "number" && p.angle_deg >= 0 && p.angle_deg < 90)) throw new Error(`schematic: ${p.id}'s angle is ${p.angle_deg}, not 0 to 90 degrees`);
      if (p.rises !== undefined && p.rises !== "right" && p.rises !== "left") throw new Error(`schematic: ${p.id} rises ${p.rises}, not right or left`);
      if (p.surface !== undefined && p.surface !== "wood" && p.surface !== "felt") throw new Error(`schematic: ${p.id}'s surface is ${p.surface}, not wood or felt`);
      if (p.surface === "felt") need(p, "felt_m");
      const sd = p.rises === "left" ? -1 : 1, al = (p.angle_deg * Math.PI) / 180, A = pt(p.at, p.id), b = [sd * Math.cos(al), -Math.sin(al)];
      const nU = sd > 0 ? perp(b) : [-perp(b)[0], -perp(b)[1]], Lp = m(p.length_m), felt = p.surface === "felt" ? m(p.felt_m) : 0;
      const W0 = add(A, nU, m(p.thick_m)), end = add(A, b, Lp), W1 = add(W0, b, Lp), T0 = add(W0, nU, felt), T1 = add(T0, b, Lp);
      const foot = [end[0], A[1]];
      return { A, b, n: nU, sd, angle: p.angle_deg, T0, T1, end, foot, board: [A, end, W1, W0], felt: felt ? [W0, W1, T1, T0] : null, feltPx: felt,
               surface: p.surface || "wood", Lp, length_m: p.length_m, anchors: { low: T0, high: T1 }, ups: { low: nU, high: nU },
               ext: [A, end, T1, T0, foot] };
    },
    block(p) {
      need(p, "length_m", "height_m");
      const host = get(p.on, p.id);
      if (host.kind !== "incline") throw new Error(`schematic: ${p.id} is on ${p.on}, not an incline`);
      const s = num(S(p).s, p.s, 0), wr = num(p.wheel_r_m, 0) > 0 ? m(p.wheel_r_m) : 0, len = m(p.length_m), h = m(p.height_m);
      // a block off its board's ends is drawn where the frame puts it, and said (review AB4-FS5 F-14)
      if (s < -1e-9 || s + p.length_m > host.length_m * (1 + 1e-9)) G.problems.push(`${p.id} at ${s} m is off its board ${p.on} (0 … ${host.length_m - p.length_m} m)`);
      const Q = add(add(host.T0, host.b, m(s)), host.n, wr), box = quad(Q, host.b, host.n, 0, len, 0, h);
      const wheels = wr ? [0.2, 0.8].map((f) => add(add(host.T0, host.b, m(s) + f * len), host.n, wr)) : [];
      return { b: host.b, n: host.n, s, v: num(S(p).v), box, wheels, wr, Q, len, h,
               anchors: { back: add(Q, host.n, h / 2), front: add(add(Q, host.b, len), host.n, h / 2), top: add(add(Q, host.b, len / 2), host.n, h) },
               ups: { top: host.n }, ext: box };
    },
    dynamometer(p) {
      need(p, "range_N", "division_N", "length_m", "width_m", "scale_m", "rod_m");
      if (!(p.scale_m <= p.length_m)) throw new Error(`schematic: ${p.id}'s scale ${p.scale_m} m is longer than its body ${p.length_m} m`);
      const nd = p.range_N / p.division_N;
      if (!(Math.abs(nd - Math.round(nd)) < 1e-9 * nd && nd <= 200)) throw new Error(`schematic: ${p.id}'s range ${p.range_N} N is not a whole number (≤ 200) of divisions ${p.division_N} N`);
      if ((p.hook === undefined) === (p.handle === undefined)) throw new Error(`schematic: ${p.id} is placed by its hook or by its handle (one of the two)`);
      // the frame's angles are radians (review AB4-FS5 F-17): a state «axis» is refused, not read as degrees or radians
      if (S(p).axis !== undefined) throw new Error(`schematic: ${p.id}'s state gives axis: a frame's angle is axis_rad (radians)`);
      const ar = num(S(p).axis_rad), e = ar !== undefined ? fromRad(ar) : dirOf(num(p.axis, 90)), n = perp(e);
      const len = m(p.length_m), sc = m(p.scale_m), pad = (len - sc) / 2, z0 = pad + sc;
      const F = num(S(p).F), over = F !== undefined && F > p.range_N * (1 + 1e-12), under = F !== undefined && F < 0;
      const x = F === undefined ? 0 : (Math.max(0, Math.min(F, p.range_N)) / p.range_N) * sc;
      let H, Bh;
      if (p.hook !== undefined) { H = anchor(p.hook, p.id); Bh = add(H, e, m(p.rod_m) + x); }
      else { Bh = add(shift(pt(p.handle, p.id), p), e, -len); H = add(Bh, e, -(m(p.rod_m) + x)); }
      const P = add(Bh, e, z0 - x);  // the pointer: rod + z0 from the hook whatever the reading, on the reading's mark
      const major = num(p.major_N) || majorStep(p.range_N, 5), ticks = [];
      for (let k = 0; k <= Math.round(nd); k++) {
        const f = k * p.division_N, q = f / major;
        ticks.push({ F: f, at: add(Bh, e, z0 - (f / p.range_N) * sc), major: Math.abs(q - Math.round(q)) < 1e-6 });
      }
      const w = m(p.width_m) / 2;
      return { e, n, H, P, Bh, len, w, z0, x, F, over, under, ticks, box: quad(Bh, e, n, 0, len, -w, w), pointer: P,
               anchors: { hook: H, handle: add(Bh, e, len) }, ext: [H, ...quad(Bh, e, n, 0, len, -w, w)] };
    },
    dimension(p) {
      const along = p.along === undefined ? "line" : p.along;
      if (!["line", "x", "y"].includes(along)) throw new Error(`schematic: ${p.id} measures along ${p.along}, not line, x or y`);
      const A = anchor(p.from, p.id), B = anchor(p.to, p.id);
      const P0 = A, P1 = along === "x" ? [B[0], A[1]] : along === "y" ? [A[0], B[1]] : B, len = Math.hypot(P1[0] - P0[0], P1[1] - P0[1]);
      const u = len > 0 ? unit2(P0, P1) : along === "y" ? [0, -1] : [1, 0], n = perp(u), off = m(num(p.offset_m, 0));
      const Q0 = add(P0, n, off), Q1 = add(P1, n, off);
      return { A, B, Q0, Q1, u, n, off, along, length_m: len / pxPerM, anchors: {}, ext: [A, B, Q0, Q1] };
    },
  };
  for (const p of parts) if (p.kind !== "rope") get(p.id, p.id);
  for (const p of parts) if (p.kind === "rope") {
    if (!Array.isArray(p.path) || p.path.length < 2) throw new Error(`schematic: rope ${p.id} must join two ends`);
    const nodes = p.path.map((q, k) => {
      if (q && typeof q === "object" && q.pulley !== undefined) {
        if (k === 0 || k === p.path.length - 1) throw new Error(`schematic: rope ${p.id} must end at a point or an anchor, not on a pulley`);
        const g = get(q.pulley, p.id);
        if (g.kind !== "pulley") throw new Error(`schematic: rope ${p.id} goes round ${q.pulley}, not a pulley`);
        if (q.turn !== "cw" && q.turn !== "ccw") throw new Error(`schematic: rope ${p.id} goes round ${q.pulley} ${q.turn}, not cw or ccw`);
        const sh = g.sheaves[q.sheave === undefined ? 0 : q.sheave];
        if (!sh) throw new Error(`schematic: rope ${p.id} goes round ${q.pulley}'s sheave ${q.sheave}, which it has not (${g.sheaves.length})`);
        return { P: sh.C, r: g.r, s: q.turn === "ccw" ? 1 : -1, pulley: q.pulley };
      }
      return { P: anchor(q, p.id), r: 0, s: 1, fixed: typeof q === "string" };
    });
    const R = ropeGeometry(nodes);
    for (const a of R.arcs) if (!a.touch) G.problems.push(`rope ${p.id} passes ${nodes[a.node].pulley} by: the turn given would wrap it once round, drawn without it`);
    // a rope's end at a named point is fixed there: its point and the direction into the rope
    const fixings = [];
    if (nodes[0].fixed) fixings.push({ at: R.segs[0][0], u: unit2(R.segs[0][0], R.segs[0][1]) });
    const last = R.segs[R.segs.length - 1];
    if (nodes[nodes.length - 1].fixed) fixings.push({ at: last[1], u: unit2(last[1], last[0]) });
    G.set(p.id, { kind: "rope", ...R, fixings, length_m: R.length / pxPerM, anchors: {}, ext: R.segs.flat() });
  }
  return G;
}

// The bodies of one frame on a canvas of W × H px (draw): their geometry and what cannot be drawn as computed — a frame
// the bodies cannot take (review AB4-FS5 F-13: refused by bodyGeometry; the bodies left out, the circuit and the coil
// drawn at rest), what bodyGeometry finds impossible (G.problems), a body partly outside the canvas (F-1: a travel not
// stated). {G, problems}
export function frameBodies(L, bodies, { X, pxPerM, W, H }) {
  const problems = [];
  let G;
  try { G = bodyGeometry(L, bodies, { X, pxPerM }); problems.push(...G.problems); }
  catch (e) {
    G = new Map([...bodyGeometry(L, {}, { X, pxPerM })].filter(([id]) => !BODY_KINDS[(L.parts.find((q) => q.id === id) || {}).kind]));
    problems.push(String(e.message).replace(/^schematic: /, ""));
  }
  for (const [id, g] of G) if ((g.ext || []).some(([x, y]) => x < -0.5 || y < -0.5 || x > W + 0.5 || y > H + 0.5)) problems.push(`${id} lies partly outside the drawing (its travel_m or travel_rad not stated)`);
  return { G, problems };
}

// The poses the placement takes the bodies in (review AB4-FS5 F-1): at rest, and the combinations of every
// dynamometer at 0 and at its full range (whatever hangs from it follows) with every stated travel at its two ends
// (travel_m: a magnet's z, a block's s, a displacement d of a tube, a pulley, masses at a point or a dynamometer by its
// handle) and every turn (travel_rad: a lever's or a ring bar's theta, a magnet's phi, a dynamometer's axis_rad) at its
// ends and every 5° between them. Up to `cap` combinations; beyond, every body runs through its own values at once.
const D_KINDS = new Set(["tube", "masses", "pulley", "dynamometer"]);
const TURN_KEY = { lever: "theta", ring_bar: "theta", magnet: "phi", dynamometer: "axis_rad" };
export function bodyPoses(L, cap = 4096) {
  const axes = [];
  const pair = (p, tr, isVec) => {
    const ok = Array.isArray(tr) && tr.length === 2 && tr.every((x) => (isVec ? Array.isArray(x) && x.length === 2 && x.every(Number.isFinite) : Number.isFinite(x)));
    if (!ok) throw new Error(`schematic: ${p.id}'s travel must be two ${isVec ? "displacements [x, y]" : "numbers"}`);
    return tr;
  };
  for (const p of L.parts) {
    if (!SCALED[p.kind]) continue;
    if (p.kind === "dynamometer" && typeof p.range_N === "number") axes.push([p.id, "F", [0, p.range_N]]);
    if (p.travel_m !== undefined) {
      const key = p.kind === "magnet" ? "z" : p.kind === "block" ? "s" : D_KINDS.has(p.kind) ? "d" : null;
      if (!key) throw new Error(`schematic: ${p.id} (${p.kind}) has no travel in metres`);
      axes.push([p.id, key, pair(p, p.travel_m, key === "d")]);
    }
    if (p.travel_rad !== undefined) {
      if (!(p.kind in TURN_KEY) && p.kind !== "pulley") throw new Error(`schematic: ${p.id} (${p.kind}) has no turn`);
      const [a0, a1] = pair(p, p.travel_rad, false), n = Math.max(1, Math.ceil(Math.abs(a1 - a0) / (Math.PI / 36) - 1e-9));
      if (p.kind !== "pulley") axes.push([p.id, TURN_KEY[p.kind], Array.from({ length: n + 1 }, (_, k) => a0 + ((a1 - a0) * k) / n)]);
    }
  }
  const poses = [{}], put = (pose, [id, key], v) => ({ ...pose, [id]: { ...(pose[id] || {}), [key]: v } });
  if (!axes.length) return poses;
  if (axes.reduce((s, a) => s * a[2].length, 1) <= cap) {
    let level = [{}];
    for (const ax of axes) level = level.flatMap((pose) => ax[2].map((v) => put(pose, ax, v)));
    poses.push(...level);
  } else {
    const n = Math.max(...axes.map((a) => a[2].length));
    for (let j = 0; j < n; j++) poses.push(axes.reduce((pose, ax) => put(pose, ax, ax[2][Math.min(j, ax[2].length - 1)]), {}));
  }
  return poses;
}

// The box [x0, y0, x1, y1] (grid units) of the bodies over every pose of bodyPoses (null without bodies), each pose's
// geometry checked: compose refuses a layout one of whose poses cannot be drawn. Kept per composed layout.
const EXTENT = new WeakMap();
export function bodyExtent(L) {
  if (EXTENT.has(L)) return EXTENT.get(L);
  let box = null;
  if (L.parts.some((p) => SCALED[p.kind])) {
    for (const pose of bodyPoses(L)) {
      let G;
      try { G = bodyGeometry(L, pose, { gateMin: 0 }); }  // (in grid units: no least size in px)
      catch (e) { if (!Object.keys(pose).length) throw e; throw new Error(`${e.message} (in the pose ${JSON.stringify(pose)} of the bodies' travels)`); }
      for (const g of G.values()) for (const [x, y] of g.ext || []) {
        if (!box) box = [x, y, x, y];
        else box = [Math.min(box[0], x), Math.min(box[1], y), Math.max(box[2], x), Math.max(box[3], y)];
      }
    }
  }
  EXTENT.set(L, box);
  return box;
}

// --- AB4-c step F-S5: what each body's drawing says (pure: review AB4-FS5 F-2) ------------------------------------------
// bodyView(p, G, ctx) turns a scaled part's geometry (bodyGeometry, px) into its drawing as a list of items, each a
// shape, line, circle, arc, sector, arrow, mark (⊗/⊙), spin (an axle seen end-on) or text with colour roles (ink, muted,
// accent, bad, canvas, panel, the materials, the poles' greys), and its records for the accessible list and
// __schematic; the canvas code only paints the items (createSchematic's paint). So every sign, unit, glyph and colour a
// student reads is decided here and pinned by the Node tests. ctx: {I: the currents, readings, scaleI, fs: the font's
// px}.
const NB = "\u00a0";
// a number with its unit in the viewer's language, joined by a no-break space as siText's
export const qtyText = (x, unit, spec = ".3g") => `${fmt(x, spec)}${NB}${t(unit)}`;  // i18n-msgids: "cm" "m/s" "N" "g" "m" "mm"
// a length in metres as a school bench reads it: mm below 1 cm, cm below 1 m, m above
export const lengthText = (x) => { const a = Math.abs(x); return a < 0.01 ? qtyText(1000 * x, "mm") : a < 1 ? qtyText(100 * x, "cm") : qtyText(x, "m"); };
export const partName = (p) => [p.label ? designator(p.label) : "", p.value ? displayText(p.value) : ""].filter(Boolean).join(" ");
const degText = (rad) => `${fmt((rad * 180) / Math.PI, ".3g")}°`;
// the order of drawing: the supports and the containers first, the coil and the circuit's parts, the ropes, then what
// moves on them (a magnet inside its tube or coil, the masses on their rope), the dimensions over all
export const LAYER = { tube: 0, gate: 0, incline: 0, lever: 0, ring_bar: 0, pulley: 0, rope: 2, masses: 3, block: 3, dynamometer: 3, magnet: 3, dimension: 4 };
// a light gate's beam as drawn: at least 24 px to each side, so that a small magnet's letters pass between the housings
const GATE_MIN = 24;
// a tube's wall as drawn: at least 4 px (F-5)
const wallPx = (G) => Math.max(4, G.rout - G.rin);
export const layerOf = (p) => LAYER[p.kind] ?? 1;
export const drawOrder = (parts) => [...parts].sort((a, b) => layerOf(a) - layerOf(b));

export function bodyView(p, G, { I = {}, readings = {}, scaleI = undefined, fs = 12 } = {}) {
  const items = [], recs = [];
  const shape = (pts, fill, stroke, lw = 1.5, dash = null) => items.push({ k: "shape", pts, fill, stroke, lw, dash });
  const line = (A, B, c, lw = 1.5, dash = null) => items.push({ k: "line", A, B, c, lw, dash });
  const circle = (C, r, fill, stroke, lw = 1.5) => items.push({ k: "circle", C, r, fill, stroke, lw });
  const text = (txt, at, n, extra = {}) => { if (txt) items.push({ k: "text", text: txt, at, n, size: "fs", c: "ink", ...extra }); };
  const reading = readings[p.id], name = [partName(p), reading !== undefined ? `[${displayText(reading)}]` : ""].filter(Boolean).join(" ");
  const rec = (extra = {}) => ({ id: p.id, label: partName(p) || p.id, kind: p.kind, I: null, dir: 0, text: "", a: "", b: "", body: true, ...extra });
  switch (p.kind) {
    case "magnet": {
      if (G.endOn) {  // seen along its axis: a disc, the half toward the north pole dark
        for (const [end, tone] of [[G.north, "pole_dark"], [G.south, "pole_light"]]) {
          const a = Math.atan2(end[1] - G.C[1], end[0] - G.C[0]);
          items.push({ k: "sector", C: G.C, r: G.rad, a0: a - Math.PI / 2, a1: a + Math.PI / 2, fill: tone });
        }
        circle(G.C, G.rad, null, "ink", 1.5);
      } else {
        for (const [sgn, tone] of [[G.northSign, "pole_dark"], [-G.northSign, "pole_light"]]) shape(quadOf(G.C, G.u, G.n, Math.min(0, sgn * G.half), Math.max(0, sgn * G.half), -G.rad, G.rad), tone, null);
        shape(quadOf(G.C, G.u, G.n, -G.half, G.half, -G.rad, G.rad), null, "ink", 1.5);
      }
      const fz = Math.round(Math.max(9, Math.min(16, (G.endOn ? 0.6 : 1.2) * G.rad))), side = G.valueSide;
      const beside = !!G.hostC && !(2 * G.rad >= fz && G.half >= fz);  // in a bore, too small for its letters: they stand beside it, on the velocity's value's side
      for (const [letter, end, c] of [["N", G.north, "pole_on_dark"], ["S", G.south, "pole_on_light"]]) {
        if (2 * G.rad >= fz && G.half >= fz * (G.endOn ? 1.25 : 1)) text(letter, G.endOn ? add(G.C, [end[0] - G.C[0], end[1] - G.C[1]], 0.58) : [(G.C[0] + end[0]) / 2, (G.C[1] + end[1]) / 2], null, { size: fz, bold: true, c });
        else if (G.hostC) {  // too small, in a bore: beside its end outside the wall drawn (within the tube or coil), else beside it
          const q = add(end, unit2(G.C, end), 0.6 * fz), in_ = Math.abs(dot([q[0] - G.hostC[0], q[1] - G.hostC[1]], G.u0)) <= G.hostHalf + 0.5 * fz;
          text(letter, add(q, side, (in_ ? G.hostWall : G.rad) + 0.8 * fz), null, { size: fz, bold: true });
        } else if (G.endOn) text(letter, add(end, unit2(G.C, end), 0.8 * fz), null, { size: fz, bold: true });
        else text(letter, add(add(end, unit2(G.C, end), 0.6 * fz), G.n, G.rad + 0.7 * fz), null, { size: fz, bold: true });  // too small: beside its end
      }
      if (G.spin) items.push({ k: "spin", at: G.C, r: Math.max(3, Math.min(6, 0.5 * G.rad)) });  // the spin axis, normal to the screen
      const s = G.v === undefined ? 0 : arrowSign(G.v), back = s || 1, at = add(G.C, G.u0, -back * (G.half + 16));
      // the name: beside the magnet in a bore; a magnet in the open (Lenz's rings, the generator, turning) above or, its
      // velocity's arrow above it, below, clear of a ring around it
      if (G.hostC) text(name, add(G.C, G.n, -(G.rad + 6)), [-G.n[0], -G.n[1]]);
      else { const dn = s && at[1] < G.C[1] - 1 ? 1 : -1; text(name, add(G.C, [0, dn], Math.max(G.half, G.rad) + 6), [0, dn]); }
      const r = rec({ xy: G.C, z: G.z, v: G.v ?? null, phi: G.spin ? G.phi : null });
      if (G.v !== undefined) {  // the velocity on the motion's axis behind the magnet (F-5: its value beside the tube or
        // coil while the arrow is within it, beside the arrow outside it)
        if (s) {
          items.push({ k: "arrow", at, u: G.u0, s, style: "velocity" });
          const out = Math.max(beside ? 1.6 * fz : 0, G.hostTube ? GATE_MIN + 14 - G.hostR : 0), within = G.hostC && Math.abs(dot([at[0] - G.hostC[0], at[1] - G.hostC[1]], G.u0)) <= G.hostHalf + 30;
          const value = qtyText(Math.abs(G.v), "m/s");
          let row = at;
          if (within && G.hostName) {  // on the row of its coil's name: kept clear of the name along the axis
            const need = Math.abs(G.u0[0]) * 0.3 * fs * (G.hostName.length + value.length) + Math.abs(G.u0[1]) * fs + 6, d = dot([at[0] - G.hostC[0], at[1] - G.hostC[1]], G.u0);
            if (Math.abs(d) < need) row = add(G.hostC, G.u0, (Math.sign(d) || back) * need);
          }
          if (within) text(value, add(row, side, G.hostR + 6 + out), side, { c: "muted" });
          else if (G.hostC) text(value, add(at, side, 12 + out), side, { c: "muted" });
          else {  // in the open: beyond the magnet's end away from its point (Lenz's ring there), behind the arrow if that is there
            const far = Math.sign(G.z) || back;
            text(value, far === back ? add(G.C, G.u0, far * (G.half + 8)) : add(at, G.u0, far * 18), [far * G.u0[0], far * G.u0[1]], { c: "muted" });
          }
        }
        r.arrowXY = at; r.dirXY = s ? [G.u0[0] * s, G.u0[1] * s] : null;
      }
      r.text = t("z = {z}, v = {v}", { z: qtyText(100 * G.z, "cm"), v: G.v === undefined ? "—" : qtyText(G.v, "m/s") })
        + (G.spin ? "; " + t("turned by {angle}", { angle: degText(G.phi) }) : "");
      recs.push(r);
      break;
    }
    case "tube": {
      // the walls (F-5): each at least 4 px wide in its material's colour, outside the bore drawn to scale, its edges inked
      const wpx = wallPx(G);
      for (const s of [1, -1]) {
        const mid = s * (G.rin + wpx / 2);
        items.push({ k: "line", A: add(add(G.C, G.u, -G.half), G.n, mid), B: add(add(G.C, G.u, G.half), G.n, mid), c: p.material, lw: wpx, dash: null, cap: "butt" });
        for (const y of [G.rin, G.rin + wpx]) line(add(add(G.C, G.u, -G.half), G.n, s * y), add(add(G.C, G.u, G.half), G.n, s * y), "ink", 1);
      }
      // the name and the material at the tube's upper end, on two lines (F-5: side by side they ran together)
      const top = G.anchors.tail[1] <= G.anchors.head[1] ? G.anchors.tail : G.anchors.head, out = unit2(G.C, top);
      const mat = t(p.material);  // i18n-msgids: "copper" "aluminium" "plastic"
      if (p.label_side === "left") {  // beside its upper end, clear of a gate there and of a magnet released above the tube
        const lab = add(top, [-1, 0], GATE_MIN + 14);
        text(name, add(lab, [0, 1], 0.5 * fs), [-1, 0]); text(mat, add(lab, [0, 1], 1.5 * fs + 3), [-1, 0], { c: "muted" });
      } else { const lab = add(top, out, 6); text(mat, lab, out, { c: "muted" }); text(name, add(lab, [0, -1], fs + 3), out); }
      recs.push(rec({ xy: G.C, material: p.material, text: t("tube ({material}), {length} long, bore {bore}", { material: mat, length: lengthText(p.length_m), bore: qtyText(1000 * p.bore_m, "mm") }) }));
      break;
    }
    case "gate": {
      items.push({ k: "line", A: G.beam[0], B: G.beam[1], c: "bad", lw: 1, dash: [4, 3] });
      for (const q of G.boxes) shape(q, "ink", "ink", 1);
      text(name, add(G.C, G.n, G.reach + 5), G.n, { size: "small", c: "muted" });
      recs.push(rec({ xy: G.C, text: t("light gate") }));
      break;
    }
    case "coil": {
      const i = I[p.id], wd = widthOf(i, scaleI), lead = wd.over ? "bad" : "ink";
      line(G.leadFrom[1], G.leadFrom[0], lead, wd.w); line(G.leadTo[0], G.leadTo[1], lead, wd.w);
      for (const q of G.sections) shape(q, "copper_fill", "ink", 1.5);
      const r = { id: p.id, label: partName(p) || p.id, kind: p.kind, I: typeof i === "number" ? i : null, dir: 0, text: "", a: p.from, b: p.to, xy: G.C,
                  width: wd.w, over: wd.over, marks: [] };
      if (typeof i === "number" && i !== 0 && p.sense) {  // the current's direction in each side of the winding
        const mr = Math.max(3, Math.min(7, 0.35 * (G.rout - G.rin)));
        for (const mk of G.marks) {
          const into = mk.sign * Math.sign(i) > 0;
          items.push({ k: "mark", at: mk.at, r: mr, into });
          r.marks.push({ side: mk.side, into });
        }
      }
      { const s = p.name_side === "leads" ? G.side : -G.side; text(name, add(G.C, G.n, s * (G.rout + 6)), [s * G.n[0], s * G.n[1]]); }
      if (p.ends) [[G.leadFrom[1], G.leadTo[1]], [G.leadTo[1], G.leadFrom[1]]].forEach(([Q, other], k) => {  // the terminals' texts
        const d = unit2(Q, other);
        circle(Q, 3, "canvas", "ink", 1.5); text(designator(p.ends[k]), add(Q, d, 7), d, { size: "small" });
      });
      // the current entering at `from`: on its lead, from the terminal toward the winding, its value on the lead's side
      // away from the coil (F-18: it lay on the winding's corner)
      if (p.arrow !== false && typeof i === "number") {
        const [W, T] = G.leadFrom, ul = unit2(T, W), mid = [(W[0] + T[0]) / 2, (W[1] + T[1]) / 2];
        let nl = perp(ul);
        if (dot(nl, [mid[0] - G.C[0], mid[1] - G.C[1]]) < 0) nl = [-nl[0], -nl[1]];
        const at = add(mid, nl, 10), s = arrowSign(i);
        items.push({ k: "arrow", at, u: ul, s, style: "current" });
        r.dir = s; r.text = siText(i === 0 ? 0 : Math.abs(i), "A"); r.arrowXY = at;
        text(r.text, add(at, nl, 12), nl);
      }
      recs.push(r);
      break;
    }
    case "ring_bar": {
      if (G.pieces) for (const q of G.pieces) shape(q, "aluminium_fill", "ink", 1.5);
      else shape(G.bar, "aluminium_fill", "ink", 1.2);
      for (const r of G.rings) {
        if (G.pieces) line(add(add(r.C, r.out, -G.D), r.a, -G.w), add(add(r.C, r.out, -G.D), r.a, G.w), "muted", 1, [3, 3]);  // the ring's hidden side under the strip
        else if (!r.cut) shape(r.box, "aluminium_fill", "ink", 1.5);
        else for (const [x0, x1] of [[-G.D, -r.gap / 2], [r.gap / 2, G.D]]) shape(quadOf(r.C, G.b, r.a, x0, x1, -G.w, G.w), "aluminium_fill", "ink", 1.5);
        // the bore's hidden edges, dashed (F-11): a ring, not a solid bar
        for (const x of [-G.inner, G.inner]) line(add(add(r.C, G.b, x), r.a, -G.w), add(add(r.C, G.b, x), r.a, G.w), "muted", 1, [3, 3]);
      }
      circle(G.P, 3.5, "ink", null);
      const side = p.side === -1 ? -1 : 1;
      // (labelText centres a label while the normal is within 0.3 of the vertical: beside a bar turned by a little, half
      // its width reaches over the bar's edge by that share: so much farther)
      const corner = (s) => (Math.abs(G.a[0]) <= 0.3 ? Math.abs(G.a[0]) * 0.3 * fs * s.length : 0), seen = t("view from above");
      text(name, add(G.P, G.a, -side * (G.w + 6 + corner(name))), [-side * G.a[0], -side * G.a[1]]);
      text(seen, add(G.P, G.a, -side * (G.w + 2 * fs + 10 + corner(name) + corner(seen))), [-side * G.a[0], -side * G.a[1]], { size: "small", c: "muted" });
      recs.push(rec({ xy: G.P, theta: G.theta, text: t("turned by {angle}", { angle: degText(G.theta) }) }));
      G.rings.forEach((r, k) => {
        const rr = rec({ sub: String(k), label: `${partName(p) || p.id} (${k + 1})`, xy: r.C, cut: r.cut, I: r.i ?? null, flow: 0 });
        if (r.i !== undefined) {
          // the current on the ring's top (F-4): along the bar, away from the pivot or toward it; its arrow beyond the
          // ring's outer end, off the ring's axis where a magnet's arrow lies (F-10)
          const s = arrowSign(r.i), away = dot(r.flow, r.out) > 0 ? 1 : -1, at = add(r.C, r.out, G.D + 12);
          items.push({ k: "arrow", at, u: r.flow, s, style: "current" });
          const I0 = siText(r.i === 0 ? 0 : Math.abs(r.i), "A");
          rr.flow = s ? s * away : 0; rr.arrowXY = at; rr.dirXY = s ? [r.flow[0] * s, r.flow[1] * s] : null;
          rr.text = !s ? I0 : rr.flow > 0 ? t("{I}, on the ring's top away from the pivot", { I: I0 }) : t("{I}, on the ring's top toward the pivot", { I: I0 });
          text(I0, add(at, r.out, s ? 16 : 0), r.out);  // the value beyond its arrow along the bar: clear of the bar at every turn, of its name and of a magnet on the ring's axis
        }
        recs.push(rr);
      });
      break;
    }
    case "lever": {
      const half = Math.hypot(G.box[1][0] - G.box[0][0], G.box[1][1] - G.box[0][1]) / 2;
      line([G.P[0] - half, G.P[1]], [G.P[0] + half, G.P[1]], "muted", 1, [4, 4]);  // the horizontal
      if (p.stand !== undefined && G.standAt) line(G.P, G.standAt, "muted", 3);
      shape(G.box, "aluminium_fill", "ink", 1.5);
      for (const h of G.holes) circle(h, G.holeR, "canvas", "ink", 1);
      circle(G.P, Math.max(2, G.pinR), "ink", null);
      if (p.com) {  // the bar's centre of mass: a quartered circle turning with the bar
        const r = Math.max(4, 0.9 * G.hh), a0 = -G.theta;
        circle(G.Cm, r, "canvas", null);
        for (const q of [0, 2]) items.push({ k: "sector", C: G.Cm, r, a0: a0 + (q * Math.PI) / 2, a1: a0 + ((q + 1) * Math.PI) / 2, fill: "ink" });
        circle(G.Cm, r, null, "ink", 1);
      }
      if (G.holeLabels) G.holes.forEach((h, k) => text(designator(G.holeLabels[k]), add(h, G.n, G.hh + 3), G.n, { size: "small", c: "muted" }));
      text(name, add(G.P, [p.stand !== undefined ? 1 : 0, 1], G.pinR + 8), p.stand !== undefined ? [0.7, 0.7] : [0, 1]);
      recs.push(rec({ xy: G.P, theta: G.theta, text: t("tilted by {angle}", { angle: degText(G.theta) }) }));
      break;
    }
    case "masses": {
      if (!G.standing && Math.hypot(G.loop[0] - G.top[0], G.loop[1] - G.top[1]) > 0) line(G.top, G.loop, "ink", 1.2);  // the string
      line(G.loop, G.B, "ink", 2);
      circle(add(G.loop, G.up, -2.5), 2.5, null, "ink", 1.2);
      shape(G.plate, "ink", null);
      for (const d of G.discs) shape(d, "disc", "ink", 1);
      const sd = p.side === -1 ? -1 : 1, tot = qtyText(G.total_g, "g", "");  // the total's text beside the stack
      text([name, tot].filter(Boolean).join(" "), add(add(G.B, G.up, G.base + (G.discs.length * G.th) / 2), G.across, sd * (G.r + 6)), [sd * G.across[0], sd * G.across[1]]);
      recs.push(rec({ xy: G.B, total_g: G.total_g, text: t("{m} on its hanger", { m: tot }) }));
      break;
    }
    case "pulley": {
      const xs = G.sheaves.map((s) => s.C[0]), x0 = Math.min(...xs), x1 = Math.max(...xs);
      if (G.sheaves.length > 1) line([x0, G.C[1]], [x1, G.C[1]], "ink", 3);  // one frame across the axles
      if (G.mount) { line(G.C, G.mount, "ink", 2); line(add(G.mount, [-1, 0], 1.5 * G.r), add(G.mount, [1, 0], 1.5 * G.r), "ink", 2.5); }
      else { line(G.C, G.hook, "ink", 2); circle(add(G.hook, [0, 1], 3), 3, null, "ink", 1.5); }
      for (const s of G.sheaves) {
        circle(s.C, G.r, "canvas", "ink", 2); circle(s.C, 0.82 * G.r, null, "muted", 1);
        if (s.phi !== undefined) line(s.C, add(s.C, fromRad(s.phi), 0.82 * G.r), "muted", 1.5);  // a spoke: the sheave's turning
        circle(s.C, 2.5, "ink", null);
      }
      const sd = p.side === -1 ? -1 : 1;  // the name beside the outermost sheave, right or (side −1) left
      text(name, [(sd > 0 ? x1 : x0) + sd * (G.r + 8), G.C[1]], [sd, 0]);
      const fixed = !!G.mount, many = G.sheaves.length > 1, r = lengthText(p.radius_m);
      const what = many ? t(fixed ? "fixed block, pulleys: {n}, radius {r}" : "movable block, pulleys: {n}, radius {r}", { n: G.sheaves.length, r })
        : t(fixed ? "fixed pulley, radius {r}" : "movable pulley, radius {r}", { r });
      recs.push(rec({ xy: G.C, phi: G.phi ?? null, fixed, text: what }));
      break;
    }
    case "rope": {
      for (const [A, B] of G.segs) line(A, B, "ink", 1.5);
      for (const a of G.arcs) if (a.sweep > 0) items.push({ k: "arc", C: a.C, r: a.r, a0: -a.a0, a1: -a.a1, acw: a.ccw, c: "ink", lw: 1.5 });
      for (const f of G.fixings) {  // a rope's end fixed at a point: a short bar across it, hatched on its far side
        const nf = perp(f.u), h = 7;
        line(add(f.at, nf, -h), add(f.at, nf, h), "ink", 2);
        for (const x of [-h, 0, h]) line(add(f.at, nf, x), add(add(f.at, nf, x - 4), f.u, -4), "ink", 1);
      }
      recs.push(rec({ length_m: G.length_m, text: t("rope, {length} long", { length: lengthText(G.length_m) }) }));
      break;
    }
    case "incline": {
      const ext = 0.08 * G.Lp;
      line(add(G.A, [-G.sd, 0], ext), add(G.foot, [G.sd, 0], ext), "muted", 1.5);  // the table
      line(G.end, G.foot, "ink", 2);  // the support under the board's upper end
      shape(G.board, "wood", "ink", 1.5);
      if (G.felt) {  // the felt strip, at least 3 px thick under the surface the block slides on, named under the board
        const fp = Math.max(3, G.feltPx), mid = add(G.T0, G.n, -fp / 2);
        items.push({ k: "line", A: mid, B: add(mid, G.b, G.Lp), c: "felt", lw: fp, dash: null, cap: "butt" });
        line(G.T0, G.T1, "ink", 1);
        text(t("felt"), add(add(G.A, G.b, G.Lp / 2), G.n, -6), [-G.n[0], -G.n[1]], { size: "small", c: "muted" });
      }
      if (G.angle > 0) {  // the angle at the lower end, between the table and the board
        const R = Math.min(0.2 * G.Lp, 60), al = (G.angle * Math.PI) / 180;
        items.push({ k: "arc", C: G.A, r: R, a0: G.sd > 0 ? 0 : Math.PI, a1: G.sd > 0 ? -al : Math.PI + al, acw: G.sd > 0, c: "ink", lw: 1 });
        // the value just above the table inside the angle where the wedge is as high as the text; a shallow board's
        // (F-18: at 5° that was 217 px from a 60 px arc) just below the table, at the arc's end
        const dL = Math.max(R + 4, (fs + 6) / Math.tan(al));
        if (dL <= 2.2 * R) text(`${fmt(G.angle, ".3g")}°`, [G.A[0] + G.sd * dL, G.A[1] - 3], [0.7 * G.sd, -0.7]);
        else text(`${fmt(G.angle, ".3g")}°`, [G.A[0] + G.sd * (R + 4), G.A[1] + 4], [0.7 * G.sd, 0.7]);
      }
      text(name, add(G.foot, [0, 1], 6), [0, 1]);
      recs.push(rec({ xy: G.A, angle: G.angle, surface: G.surface,
                      text: t("board {length} at {angle} to the table, its surface {surface}", { length: lengthText(p.length_m), angle: `${fmt(G.angle, ".3g")}°`, surface: t(G.surface) }) }));  // i18n-msgids: "wood" "felt"
      break;
    }
    case "block": {
      for (const w of G.wheels) circle(w, G.wr, "ink", null);
      shape(G.box, G.wr ? "aluminium_fill" : "wood", "ink", 1.5);
      const above = (G.stacked || 0) + 6;  // the name above what stands on the block (slotted masses: their rod's top)
      text(name, add(G.anchors.top, G.n, above), G.n);
      const r = rec({ xy: G.anchors.top, s: G.s, v: G.v ?? null });
      if (G.v !== undefined) {
        // the velocity behind the block's back face, along the board (above it: the name, what stands on the block; in
        // front: the dynamometer and its label), its value further back
        const at = add(add(G.anchors.back, G.n, Math.max(0, 12 - G.h / 2)), G.b, -24), s = arrowSign(G.v);
        if (s) {  // at rest no arrow and no value on the drawing (F-18); the list says 0
          items.push({ k: "arrow", at, u: G.b, s, style: "velocity" });
          text(qtyText(Math.abs(G.v), "m/s"), add(at, G.b, -16), unit2([0, 0], [G.n[0] - G.b[0], G.n[1] - G.b[1]]), { c: "muted" });
        }
        r.arrowXY = at; r.dirXY = s ? [G.b[0] * s, G.b[1] * s] : null;
      }
      r.text = t("{s} along the board, moving at {v}", { s: qtyText(100 * G.s, "cm"), v: G.v === undefined ? "—" : qtyText(G.v, "m/s") });
      recs.push(r);
      break;
    }
    case "dynamometer": {
      line(G.H, G.P, "ink", 2);  // the rod from the hook to the pointer
      circle(add(G.H, G.e, -3), 3, null, "ink", 1.5);  // the hook
      shape(G.box, "panel", "ink", 1.5);
      const minorGap = G.ticks.length > 1 ? Math.hypot(G.ticks[1].at[0] - G.ticks[0].at[0], G.ticks[1].at[1] - G.ticks[0].at[1]) : 0;
      for (const tk of G.ticks) {
        if (!tk.major && minorGap < 2.5) continue;  // marks closer than 2.5 px: only the numbered ones
        line(add(tk.at, G.n, -G.w), add(tk.at, G.n, -G.w * (tk.major ? 0.1 : 0.5)), "ink", 1);
        if (tk.major && G.w >= 6) text(fmt(tk.F), add(tk.at, G.n, 0.5 * G.w), null, { size: "tick" });
      }
      const out = G.over || G.under;
      line(add(G.P, G.n, -G.w * 1.15), add(G.P, G.n, G.w * 1.15), out ? "bad" : "accent", 2.5);  // the pointer
      // the name and the scale's range on the body's upper side (its right side when it hangs or stands upright): the
      // range as a range, not «F 4 N» beside a reading of 0.92 N (F-6)
      const max = qtyText(p.range_N, "N", ""), lab = name ? t("{name}, scale 0 … {max}", { name, max }) : t("scale 0 … {max}", { max });
      const up = G.n[1] < -0.2 ? G.n : G.n[1] > 0.2 ? [-G.n[0], -G.n[1]] : G.n[0] > 0 ? G.n : [-G.n[0], -G.n[1]];
      const side = p.side === -1 ? [-up[0], -up[1]] : up;  // side −1: on the other side (a phone's narrow canvas)
      text(lab, add(add(G.Bh, G.e, G.len / 2), side, G.w + 6), side);
      const F = G.F;
      recs.push(rec({ xy: G.P, F: F ?? null, over: G.over, under: G.under, pointer: out ? "bad" : "accent",
                      text: F === undefined ? "" : out ? t("{F}: beyond its range 0 … {max}", { F: qtyText(F, "N"), max }) : t("reads {F}", { F: qtyText(F, "N") }) }));
      break;
    }
    case "dimension": {
      for (const [P, Q] of [[G.A, G.Q0], [G.B, G.Q1]]) {  // the extension lines, a little past the dimension line
        const d = Math.hypot(Q[0] - P[0], Q[1] - P[1]);
        if (d > 1) line(P, add(Q, unit2(P, Q), 4), "muted", 1);
      }
      line(G.Q0, G.Q1, "ink", 1);
      for (const Q of [G.Q0, G.Q1]) line(add(add(Q, G.u, -4), G.n, -4), add(add(Q, G.u, 4), G.n, 4), "ink", 1.5);  // the end ticks
      const nOut = G.off < 0 ? [-G.n[0], -G.n[1]] : G.n, val = p.text !== undefined ? displayText(p.text) : lengthText(G.length_m);
      text([name, val].filter(Boolean).join(" = "), add([(G.Q0[0] + G.Q1[0]) / 2, (G.Q0[1] + G.Q1[1]) / 2], nOut, 5), nOut);
      recs.push(rec({ xy: G.Q0, length_m: G.length_m, text: val }));
      break;
    }
    default: break;
  }
  return { items, recs };
}

// The painter of bodyView's items on a 2-D context: o {colours: {ink, muted, accent, bad, canvas, panel}, fs, label(g,
// text, at, n, colour) (a text beside a point on the side n, kept on the canvas), arrow(g, at, u, s) (a current's
// arrow)}. Everything it does is fixed by the item (pinned in Node with a recording context); a velocity's arrow is
// muted with an open head, unlike a current's (review AB4-FS5 F-10).
const FIXED_COLOURS = { pole_dark: "#5c636a", pole_light: "#ced4da", pole_on_dark: "#ffffff", pole_on_light: "#1d2127", disc: "#868e96",
                        wood: "rgba(196,150,90,0.55)", felt: "#6f7d5c", copper_fill: MATERIALS.copper, aluminium_fill: MATERIALS.aluminium, ...MATERIAL_INK };
export const roleColour = (r, C) => (r in C ? C[r] : FIXED_COLOURS[r] || C.ink);
export function arrowOpen(g, [x, y], u, s, colour) {
  if (!s) return;
  const d = [u[0] * s, u[1] * s], len = 9, tip = [x + d[0] * (len + 4), y + d[1] * (len + 4)];
  g.save(); g.strokeStyle = colour; g.lineWidth = 1.8; g.lineCap = "round"; g.lineJoin = "round";
  g.beginPath(); g.moveTo(x - d[0] * len, y - d[1] * len); g.lineTo(...tip); g.stroke();
  g.beginPath(); g.moveTo(x + d[0] * (len - 2) - d[1] * 5, y + d[1] * (len - 2) + d[0] * 5); g.lineTo(...tip);
  g.lineTo(x + d[0] * (len - 2) + d[1] * 5, y + d[1] * (len - 2) - d[0] * 5); g.stroke(); g.restore();
}
export function paintItems(g, items, o) {
  const col = (r) => (r ? roleColour(r, o.colours) : null);
  for (const it of items) {
    g.lineCap = it.cap || "round"; g.setLineDash(it.dash || []);
    if (it.k === "shape") {
      g.beginPath(); it.pts.forEach((q, k) => (k ? g.lineTo(...q) : g.moveTo(...q))); g.closePath();
      if (it.fill) { g.fillStyle = col(it.fill); g.fill(); }
      if (it.stroke) { g.strokeStyle = col(it.stroke); g.lineWidth = it.lw; g.stroke(); }
    } else if (it.k === "line") { g.strokeStyle = col(it.c); g.lineWidth = it.lw; g.beginPath(); g.moveTo(...it.A); g.lineTo(...it.B); g.stroke(); }
    else if (it.k === "circle") {
      g.beginPath(); g.arc(...it.C, it.r, 0, 2 * Math.PI);
      if (it.fill) { g.fillStyle = col(it.fill); g.fill(); }
      if (it.stroke) { g.strokeStyle = col(it.stroke); g.lineWidth = it.lw; g.stroke(); }
    } else if (it.k === "arc") { g.strokeStyle = col(it.c); g.lineWidth = it.lw; g.beginPath(); g.arc(...it.C, it.r, it.a0, it.a1, it.acw); g.stroke(); }
    else if (it.k === "sector") { g.fillStyle = col(it.fill); g.beginPath(); g.moveTo(...it.C); g.arc(...it.C, it.r, it.a0, it.a1); g.closePath(); g.fill(); }
    else if (it.k === "arrow") { if (it.style === "velocity") arrowOpen(g, it.at, it.u, it.s, o.colours.muted); else o.arrow(g, it.at, it.u, it.s); }
    else if (it.k === "mark") {  // ⊗ into the screen (a cross), ⊙ out of it (a dot)
      g.strokeStyle = g.fillStyle = o.colours.accent; g.lineWidth = 1.5; g.beginPath(); g.arc(...it.at, it.r, 0, 2 * Math.PI); g.stroke();
      if (it.into) {
        const c = it.r * Math.SQRT1_2;
        g.beginPath(); g.moveTo(it.at[0] - c, it.at[1] - c); g.lineTo(it.at[0] + c, it.at[1] + c); g.moveTo(it.at[0] - c, it.at[1] + c); g.lineTo(it.at[0] + c, it.at[1] - c); g.stroke();
      } else { g.beginPath(); g.arc(...it.at, 0.35 * it.r, 0, 2 * Math.PI); g.fill(); }
    } else if (it.k === "spin") {  // an axle seen end-on, muted: not a current's mark
      g.strokeStyle = g.fillStyle = o.colours.muted; g.lineWidth = 1.2; g.beginPath(); g.arc(...it.at, it.r, 0, 2 * Math.PI); g.stroke();
      g.beginPath(); g.arc(...it.at, 1.5, 0, 2 * Math.PI); g.fill();
    } else if (it.k === "text") {
      const px = it.size === "small" ? Math.max(9, o.fs - 2) : it.size === "tick" ? Math.max(8, o.fs - 3) : typeof it.size === "number" ? it.size : o.fs;
      g.font = `${it.bold ? "bold " : ""}${px}px system-ui, sans-serif`;
      if (it.n) o.label(g, it.text, it.at, it.n, col(it.c));
      else { g.save(); g.fillStyle = col(it.c); g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(it.text, ...it.at); g.restore(); }
    }
  }
  g.setLineDash([]); g.lineCap = "round"; g.font = `${o.fs}px system-ui, sans-serif`;
}

// --- the drawing -----------------------------------------------------------------------------------------------------------
function bboxOf(L) {
  const xs = [], ys = [];
  for (const [x, y] of Object.values(L.points)) { xs.push(x); ys.push(y); }
  for (const w of L.wires) for (const q of w.path) if (Array.isArray(q)) { xs.push(q[0]); ys.push(q[1]); }
  // the bodies drawn to scale (F-S5) over their travels (bodyPoses): the frame's motion neither leaves the canvas nor
  // moves the drawing's placement
  const B = bodyExtent(L);
  if (B) { xs.push(B[0], B[2]); ys.push(B[1], B[3]); }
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
    info = { k, parts: [], wires: [], probes: [], labels: [], problems: problems.map((p) => p.text), nodeOf: nodes.nodeOf, chosen: L.chosen, pxPerM: k * ((L.scale || {}).m || 0) };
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
    // parts (the bodies drawn to scale, F-S5: their geometry from the frame's state.bodies, in layers; the circuit's
    // parts alone keep their order)
    g.font = `${fs}px system-ui, sans-serif`;
    // a frame the bodies cannot take (review AB4-FS5 F-13) leaves them out, the circuit and the coil drawn, and is said;
    // a body outside the canvas (a travel not stated, F-1) and what bodyGeometry finds impossible are said too
    const { G: BG, problems: bodyProblems } = frameBodies(L, state.bodies || {}, { X, pxPerM: k * ((L.scale || {}).m || 0), W, H });
    for (const p of drawOrder(L.parts)) drawPart(g, p, I, { X, pt, S, h, ink, muted, accent, bad, scaleI, fs, wc, BG });
    if (BG.size) info.bodies = Object.fromEntries(BG);
    info.problems.push(...bodyProblems);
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
    const warnText = [problems.length ? t("The drawing does not match the circuit computed: {what}", { what: problems.map((p) => p.text).join("; ") }) : "",
                      bodyProblems.length ? t("The bodies cannot be drawn as computed: {what}", { what: bodyProblems.join("; ") }) : ""].filter(Boolean).join(" ");
    fill(warn, warnText);
    warn.hidden = !warnText;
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
  function labelText(g, txt, [x, y], n, colour = null) {
    // kept inside the canvas: a text that would run past an edge is moved in along it
    const w = g.measureText(txt).width, Wc = cv.clientWidth;
    const x0 = n[0] > 0.3 ? x : n[0] < -0.3 ? x - w : x - w / 2;
    x += Math.max(0, 2 - x0) - Math.max(0, x0 + w - (Wc - 2));
    g.textAlign = n[0] > 0.3 ? "left" : n[0] < -0.3 ? "right" : "center";
    g.textBaseline = n[1] > 0.3 ? "top" : n[1] < -0.3 ? "bottom" : "middle";
    g.fillStyle = colour || css("--ink") || "#222"; g.fillText(txt, x, y);
    g.textAlign = "start"; g.textBaseline = "alphabetic";
  }

  function drawPart(g, p, I, o) {
    const { X, pt, S, h, ink, scaleI, fs } = o;
    if (SCALED[p.kind]) return drawScaled(g, p, I, o);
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

  // --- AB4-c step F-S5: the bodies drawn to scale: bodyView's items painted (paintItems) -----------------------------
  function drawScaled(g, p, I, o) {
    const G = o.BG.get(p.id);
    if (!G) return;  // a body the frame could not place (draw: said in the problems)
    const V = bodyView(p, G, { I, readings: state.readings || {}, scaleI: o.scaleI, fs: o.fs });
    paintItems(g, V.items, { colours: { ink: o.ink, muted: o.muted, accent: o.accent, bad: o.bad, canvas: css("--canvas") || "#fff", panel: css("--panel") || "#fff" },
                             fs: o.fs, label: labelText, arrow: arrowGlyph });
    info.parts.push(...V.recs);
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
