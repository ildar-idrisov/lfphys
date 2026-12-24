// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// S31's view on its screens in a browser, in the language of LFVIZ_LANG (en by default), at every viewport size given
// (1280x800 and 390x844 by default). What the schematic drew comes from its canvas's `__schematic` (player/js/
// schematic.js: the parts, the bodies' geometry of the frame shown and the problems it found):
//  - Watch: every recording plays to its end without a page error, its captions in the language;
//  - Explore «Magnet and coil», «Lenz's rings», «Pipe», «Generator», at every computed point launched and scrubbed to its
//    start, its scope's largest sample and every eighth of the run: the drawing matches the circuit and the bodies are drawn
//    as computed: their sizes, places and poles in metres on the screen, the marks and arrows of the currents, the scope's
//    ground clip and the terminals, the light gates, the 87V's text, the scope's trace at the cursor (compareDrawing), and
//    no label over another or over a body (overlaps); no scope for the rings and the pipe;
//  - a refused point (the Ø12 magnet in the 12.0 mm bore) says why;
//  - Lab work: every part opens and draws its bench;
//  - on every screen no horizontal scroll and no page error.
// Run against a PRIVATE server with S31's recordings and atlases built by the code under test (site/record.py --world
// s31_induction), never the shared one on 8479, with this file next to the browser tests' lfi18n.mjs:
//   sh -c "cp /v/tests/browser/lfi18n.mjs /v/s31_induction/tests/s31_screens.mjs /pw/ && node /pw/s31_screens.mjs 18731"
// Prints one JSON line per check and "all passed" or the number failed (exit code 1).
import { chromium } from "playwright";
import { mkdirSync } from "node:fs";
import { LANG, inLang, loadI18n } from "./lfi18n.mjs";

const port = process.argv[2] || "18731";
const SIZES = (process.argv[3] || "1280x800,390x844").split(",").map((s) => s.split("x").map(Number));
const base = `http://127.0.0.1:${port}`;
const SHOTS = process.env.SHOTS || "/pw/shots";
mkdirSync(SHOTS, { recursive: true });
const WORLD = "s31_induction";
let failed = 0;
const check = (name, ok, info = {}) => { if (!ok) failed++; console.log(JSON.stringify({ check: `${LANG} ${name}`, ok: !!ok, ...info })); };
const settle = (page, ms = 60) => page.evaluate((m) => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(r, m)))), ms);
const { t: tr } = await loadI18n(base);
const br = await chromium.launch({ args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });

async function noOverflow(page, tag) {
  const r = await page.evaluate(() => ({ sw: document.documentElement.scrollWidth, W: innerWidth }));
  check(`${tag}: no horizontal scroll`, r.sw <= r.W, r);
}
async function openExplore(page, id) {
  await page.goto(inLang(`${base}/run?demo=${WORLD}&screen=${id}`));
  await page.waitForFunction((s) => window.__lfExplore && window.__lfExplore[s] && window.__lfExplore[s].point(), id, { timeout: 120000 });
  return page.evaluate((s) => window.__lfExplore[s].atlas.manifest, id);
}
async function pick(page, id, mf, vals) {
  const grid = Object.fromEntries(mf.controls.map((c) => [c.param, c.values]));
  await page.evaluate(([s, v, g]) => {
    const E = window.__lfExplore[s];
    for (const [p, x] of Object.entries(v)) {
      if (E.values()[p] === x) continue;
      const row = document.querySelector(`.dm-screen:not([hidden]) .dm-ctl[data-param="${p}"]`);
      const seg = row.querySelector(`.dm-ctl-seg button[data-value='${JSON.stringify(x)}']`);
      if (seg) seg.click(); else row.querySelectorAll(".dm-detent")[g[p].indexOf(x)].click();
    }
  }, [id, vals, grid]);
  await page.waitForFunction(([s, v]) => { const E = window.__lfExplore[s]; return Object.entries(v).every(([k, x]) => E.values()[k] === x) && !E.state.pending
    && (E.state.refused || (E.point() && E.point().W)); }, [id, vals], { timeout: 120000 }).catch(() => {});
  await settle(page, 120);
}
const combos = (mf) => mf.controls.reduce((acc, c) => acc.flatMap((a) => c.values.map((v) => ({ ...a, [c.param]: v }))), [{}]);
const flat = (mf, v) => mf.controls.reduce((i, c) => i * c.values.length + c.values.indexOf(v[c.param]), 0);
const shot = async (page, name) => {
  await page.screenshot({ path: `${SHOTS}/${name}`, timeout: 15000 }).catch((e) => console.log(JSON.stringify({ note: `screenshot ${name} skipped: ${String(e).slice(0, 80)}` })));
};
// what the schematic, the scope and the frame shown say (Explore, or the Lab's part): the bodies' geometry in px and the
// scale px/m, the parts drawn, every text with its box, the scope's reading at the cursor, the frame and the header
const state = (page, id) => page.evaluate((s) => {
  const shown = (q) => [...document.querySelectorAll(`.dm-screen:not([hidden]) ${q}`)].find((e) => !!e.offsetParent && e.getBoundingClientRect().width > 0);
  let W, f;
  // (Lab work and Watch: the header and the frame the view was given)
  if (s === "lab" || s === "watch") { const d = shown(".s31-c"), q = d && d.__shown; if (q) { W = { header: q.header }; f = { meta: q.frame }; } }
  else { const E = window.__lfExplore[s], p = E.point(); W = p.W; f = W.frames[E.frameIndex()]; }
  const cv = shown(".sch-canvas"), sc = shown(".scope-canvas"), I = cv && cv.__schematic, plain = (o) => JSON.parse(JSON.stringify(o ?? null));
  const texts = cv ? cv.__texts.map((x) => ({ ...x })) : [];
  return { problems: I ? I.problems : ["no schematic"], bodies: plain(I && I.bodies), parts: plain(I && I.parts), nodeOf: plain(I && I.nodeOf), px: I && I.pxPerM,
           texts, size: cv ? [cv.clientWidth, cv.clientHeight] : null, scope: sc ? plain({ at: sc.__scope.at, window: sc.__scope.window }) : null,
           f: f ? plain(f.meta) : null, h: W ? plain({ bench: W.header.bench, circuit: W.header.circuit, measurables: W.header.measurables, scope: W.header.scope }) : null };
}, id);
const scrub = (page, w) => page.evaluate((x) => { const s = document.querySelector(".dm-screen:not([hidden]) .dm-timeline"); s.value = String(Math.round(x * Number(s.max))); s.dispatchEvent(new Event("input")); }, w);

// Every text the schematic draws with its box (px): fillText of its canvas recorded from the canvas's clearing on.
const RECORD = () => {
  const P = CanvasRenderingContext2D.prototype, fillText = P.fillText, fillRect = P.fillRect, ours = (g) => g.canvas.classList && g.canvas.classList.contains("sch-canvas");
  P.fillRect = function (x, y, w, h) { if (ours(this) && x === 0 && y === 0 && w >= this.canvas.clientWidth) this.canvas.__texts = []; return fillRect.apply(this, arguments); };
  P.fillText = function (txt, x, y) {
    if (ours(this)) {
      const m = this.measureText(txt), T = this.getTransform(), d = Math.min(globalThis.devicePixelRatio || 1, 2), at = (u, v) => [(T.a * u + T.c * v + T.e) / d, (T.b * u + T.d * v + T.f) / d];
      const q = [at(x - m.actualBoundingBoxLeft, y - m.actualBoundingBoxAscent), at(x + m.actualBoundingBoxRight, y + m.actualBoundingBoxDescent)];
      (this.canvas.__texts = this.canvas.__texts || []).push({ text: String(txt), x0: Math.min(q[0][0], q[1][0]), y0: Math.min(q[0][1], q[1][1]), x1: Math.max(q[0][0], q[1][0]), y1: Math.max(q[0][1], q[1][1]) });
    }
    return fillText.apply(this, arguments);
  };
};
const inside = (poly, [x, y]) => { let c = false; for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) { const [xi, yi] = poly[i], [xj, yj] = poly[j]; if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) c = !c; } return c; };
// (review R-W31 F-5) no text over another, over a winding, a tube's wall or the rings' strip, or cut by the canvas's edge
const sgn = (x) => (Math.abs(x) < 1e-9 ? 0 : Math.sign(x));  // (a cosine of 90° is 6e-17)
function overlaps(S) {
  const out = [], T = S.texts, e = 0.8;
  // (a pole's letter lies on its magnet, which is drawn over a ring or a bar under it)
  const magnets = Object.values(S.bodies || {}).filter((g) => g.north && g.rad), dot = (p, q) => p[0] * q[0] + p[1] * q[1];
  const onMagnet = (a) => (a.text === "N" || a.text === "S") && magnets.some((g) => { const d = [(a.x0 + a.x1) / 2 - g.C[0], (a.y0 + a.y1) / 2 - g.C[1]]; return Math.abs(dot(d, g.u)) < g.half && Math.abs(dot(d, g.n)) < g.rad; });
  T.forEach((a, i) => {
    if (a.x0 < -0.5 || a.y0 < -0.5 || a.x1 > S.size[0] + 0.5 || a.y1 > S.size[1] + 0.5) out.push(`«${a.text}» past the canvas's edge`);
    for (const b of T.slice(i + 1)) if (Math.min(a.x1, b.x1) - Math.max(a.x0, b.x0) > e && Math.min(a.y1, b.y1) - Math.max(a.y0, b.y0) > e) out.push(`«${a.text}» over «${b.text}»`);
    if (onMagnet(a)) return;
    // a part of the circuit (the meter, the probe, the resistor): no text on its middle, except its own letter in it
    for (const q of S.parts || []) if (!q.body && q.xy && !(S.bodies || {})[q.id] && a.text.length > 1 && a.x0 - 4 < q.xy[0] && q.xy[0] < a.x1 + 4 && a.y0 - 2 < q.xy[1] && q.xy[1] < a.y1 + 2) out.push(`«${a.text}» on ${q.id}`);
    for (const [id, g] of Object.entries(S.bodies || {})) for (const q of [...(g.sections || []), ...(g.walls || []), ...(g.pieces || []), ...(g.boxes || [])])
      if ([0.02, 0.25, 0.5, 0.75, 0.98].some((u) => [0.1, 0.5, 0.9].some((v) => inside(q, [a.x0 + u * (a.x1 - a.x0), a.y0 + v * (a.y1 - a.y0)])))) { out.push(`«${a.text}» on ${id}`); break; }
  });
  return out;
}
// The drawing against the frame and the header (review R-W31 F-9): the bodies' sizes, places and poles in metres on the
// screen, the marks of the current by the right-hand rule, the leads, the scope's trace at the cursor, the 87V's text.
function compareDrawing(S) {
  const out = [], { f, h, px, bodies: G, texts: T } = S, B = h.bench, c = h.circuit, bad = (what, a, b) => out.push(`${what}: ${JSON.stringify(a)}, not ${JSON.stringify(b)}`);
  if (!G || !(px > 0)) return ["no bodies drawn"];
  const len = (what, pxs, metres) => { if (!(Math.abs(pxs / px - metres) <= 1e-6)) bad(what, pxs / px, metres); };
  const at = (what, p, q) => { if (!(Math.hypot(p[0] - q[0], p[1] - q[1]) <= 0.01)) bad(what, p, q); };
  const one = (txt) => { const q = T.filter((x) => x.text === txt); if (q.length !== 1) bad(`the text «${txt}» drawn`, q.length, 1); return q[0] || null; };
  const mid = (x) => [(x.x0 + x.x1) / 2, (x.y0 + x.y1) / 2];
  const part = (id) => S.parts.find((p) => p.id === id);
  const magnet = (id, m, want) => {
    const g = G[id];
    if (!g) return bad(id, null, "a magnet");
    len(`${id}'s diameter`, 2 * g.rad, m.d); if (!m.endOn) len(`${id}'s length`, 2 * g.half, m.l);
    at(`${id}'s centre`, g.C, want.C);
    const n = [g.north[0] - g.C[0], g.north[1] - g.C[1]], k = Math.hypot(...n); at(`${id}'s north pole's side`, n.map((x) => x / k), want.north);
    const N = T.filter((x) => x.text === "N").map(mid), s = T.filter((x) => x.text === "S").map(mid);
    if (!(N.length === 1 && s.length === 1)) bad(`${id}'s letters`, [N.length, s.length], [1, 1]);
    else if (!((N[0][0] - s[0][0]) * want.north[0] + (N[0][1] - s[0][1]) * want.north[1] > 0)) out.push(`${id}: its letters on the wrong poles`);
    if (want.v !== undefined) { const r = part(id), d = r.dirXY || [0, 0]; if (!(sgn(d[0]) === sgn(want.v[0]) && sgn(d[1]) === sgn(want.v[1]))) bad(`${id}'s velocity arrow`, d, want.v); }
  };
  if (B.kind === "coil" || B.kind === "generator") {
    const id = B.kind === "coil" ? "L" : "G", g = G[id], up = !!B.vertical, u = up ? [0, -1] : [1, 0], i = f.circuit.i[id];
    len("the winding's length", 2 * g.half, B.length); len("its bore", 2 * g.rin, B.bore); len("its outer width", 2 * g.rout, B.outer);
    one(`L ${B.coil.replace("_", " ")}`);
    // the current's marks: a positive current circulates right-handed about the coil's +z (the right-hand rule by hand)
    for (const mk of part(id).marks) {
      const q = g.marks.find((x) => x.side === mk.side).at, r = [q[0] - g.C[0], -(q[1] - g.C[1])], out_ = mk.into ? -1 : 1, moment = [r[1] * out_, -r[0] * out_];
      if (Math.sign(moment[0] * u[0] - moment[1] * u[1]) !== Math.sign(i)) out.push(`${id}: a current of ${i} A marked the wrong way`);
    }
    if ((part(id).marks.length > 0) !== (i !== 0)) bad(`${id}'s marks at ${i} A`, part(id).marks.length, i !== 0 ? 2 : 0);
    // terminal 1 at the coil's −z end, 2 at its +z end; every part between the nodes of the circuit computed, in its order
    const t1 = one("1"), t2 = one("2");
    if (t1 && t2 && !((mid(t2)[0] - mid(t1)[0]) * u[0] + (mid(t2)[1] - mid(t1)[1]) * u[1] > 5)) out.push("the terminals' texts exchanged");
    for (const [p, ends] of Object.entries(c.netlist)) { const r = part(p); if (!r) bad(`${p} drawn`, null, ends); else if (S.nodeOf[r.a] !== ends[0] || S.nodeOf[r.b] !== ends[1]) bad(`${p}'s ends`, [S.nodeOf[r.a], S.nodeOf[r.b]], ends); if (r && r.I !== f.circuit.i[p]) bad(`${p}'s current`, r.I, f.circuit.i[p]); }
    // the ground clip on the terminal the set-up says (the generator: on 1, its coil's node a)
    const tip = one(tr("tip")), clip = one(tr("ground")), on1 = (B.ground || "t1") === "t1";
    if (tip && clip && ((mid(tip)[0] - mid(clip)[0]) * u[0] + (mid(tip)[1] - mid(clip)[1]) * u[1] > 5) !== on1) out.push("the ground clip drawn on the other terminal");
    // the 87V's text: the frame's display with its unit
    const D = h.measurables.find((m) => m.id === "D"), disp = T.filter((x) => /^87V.*\[.*\]$/.test(x.text));
    const m = disp.length === 1 && /\[([-\u2212]?[\d.,]+)[\s\u00a0]*([^\s\u00a0\]]+)( ~)?\]/.exec(disp[0].text), val = m && Number(m[1].replace("\u2212", "-").replace(",", "."));
    if (!m) bad("the 87V's display drawn", disp.map((x) => x.text), "one reading"); else if (!(val === f.meas.D && m[2] === tr(D.unit) && !!m[3] === (B.kind === "generator"))) bad("the 87V's display", m[0], [f.meas.D, tr(D.unit)]);
    if (LANG === "ru" && m && m[1].includes(".")) out.push("the 87V's display with a decimal point in Russian");
    // the scope: ten divisions are the run; at the cursor the frame's sample, at its time
    const a = S.scope && S.scope.at, span = S.scope ? S.scope.window[1] - S.scope.window[0] : 0;
    if (!a) out.push("no scope reading"); else {
      if (!(Math.abs(span / B.t_end - 1) < 1e-6)) bad("the scope's screen, s", span, B.t_end);
      if (!(Math.abs(a.t - f.circuit.t) <= 1.01 * h.scope.dt)) bad("the scope's cursor, s", a.t, f.circuit.t);
      if (!(Math.abs(a.v[0] - f.meas.V1) <= 2e-4 * 8 * h.scope.channels[0].perDiv)) bad("the scope at the cursor, V", a.v[0], f.meas.V1);
    }
    if (B.kind === "coil") { const s = B.pole === "N" ? 1 : -1, z = f.bodies.M.z, v = f.bodies.M.v; magnet("M", B.magnet, { C: [g.C[0] + u[0] * z * px, g.C[1] + u[1] * z * px], north: up ? [0, s] : [s, 0], v: v ? [u[0] * v, u[1] * v] : [0, 0] }); }
    else { const p = f.bodies.M.phi; magnet("M", { ...B.magnet, endOn: true }, { C: [g.C[0] + B.centre * px, g.C[1]], north: [Math.cos(p), -Math.sin(p)] }); if (!G.M.endOn) out.push("the spinning magnet not seen along its axis"); }
  } else if (B.kind === "rings") {
    const g = G.Rb, th = f.bodies.Rb.theta, k = g.rings.findIndex((r) => r.cut === (B.ring === "cut")), o = g.rings[1 - k];
    at("the chosen ring's centre", g.rings[k].C, [g.P[0] + B.arm * px * Math.cos(th), g.P[1] - B.arm * px * Math.sin(th)]);
    at("the other ring's centre", o.C, [g.P[0] - B.arm * px * Math.cos(th), g.P[1] + B.arm * px * Math.sin(th)]);
    len("a ring's diameter", 2 * g.D, B.ring_d); len("the band", 2 * g.w, B.band); len("the strip over all", Math.hypot(g.bar[1][0] - g.bar[0][0], g.bar[1][1] - g.bar[0][1]), B.bar.overall);
    if (g.rings[k].cut === o.cut || g.pieces.length !== 2) out.push("not one closed and one cut ring");
    const r = part("Rb") && S.parts.find((p) => p.id === "Rb" && p.sub === String(k)), I = f.meas.i;
    if (!r || Math.abs(r.I - I) > 1e-5 * Math.max(1e-9, Math.abs(I))) bad("the ring's current", r && r.I, I);
    // a positive current on the ring's top runs outward from the needle at the engine's +x, turning with the bar
    else if (I !== 0 && !(Math.sign((r.dirXY || [0, 0])[0] * Math.cos(th) - (r.dirXY || [0, 0])[1] * Math.sin(th)) === Math.sign(I))) bad("the ring's current's arrow", r.dirXY, I);
    const z = f.bodies.M.z, v = f.bodies.M.v; magnet("M", B.magnet, { C: [g.P[0] + B.arm * px, g.P[1] - z * px], north: [0, -1], v: [0, -v] });
  } else if (B.kind === "pipe") B.tubes.forEach((tb, k) => {
    const g = G[`T${k}`], z = f.bodies[`M${k}`].z, v = f.bodies[`M${k}`].v;
    len("the tube's length", 2 * g.half, B.length); len("its bore", 2 * g.rin, tb.bore); len("its wall", g.rout - g.rin, tb.wall);
    if (part(`T${k}`).material !== tb.material) bad("the tube's material", part(`T${k}`).material, tb.material); one(tr(tb.material));
    one(LANG === "ru" ? tb.name.replaceAll(".", ",") : tb.name);
    if (B.tubes.length === 1) magnet(`M${k}`, { d: B.d, l: B.l }, { C: [g.C[0], g.C[1] + z * px], north: [0, 1], v: [0, v] });
    for (const [q, y] of [["top", -1], ["bottom", 1]]) { const b = G[`G${k}${q}`]; if (!b) bad(`the ${q} gate`, null, "drawn"); else { at(`the ${q} gate`, b.C, [g.C[0], g.C[1] + (y * B.length / 2) * px]); if (!(Math.abs(b.beam[0][1] - b.beam[1][1]) < 0.01 && Math.min(b.beam[0][0], b.beam[1][0]) < g.C[0] - g.rout && Math.max(b.beam[0][0], b.beam[1][0]) > g.C[0] + g.rout)) out.push(`the ${q} gate's beam does not cross the tube`); } }
  });
  return out;
}

const SCREENS = { coil: { scope: true, n: 60 }, rings: { scope: false, n: 8 }, pipe: { scope: false, n: 7 }, generator: { scope: true, n: 18 } };
for (const [W, H] of SIZES) {
  const tag = `${W}x${H}`;
  const ctx = await br.newContext({ viewport: { width: W, height: H } });
  await ctx.addInitScript(RECORD);
  const page = await ctx.newPage();
  const errs = [];
  page.on("pageerror", (e) => errs.push(e.message.slice(0, 200)));
  page.on("console", (m) => { if (m.type() === "error") errs.push("console: " + m.text().slice(0, 200)); });

  // --- Watch ----------------------------------------------------------------------------------------------------------
  for (const rec of ["", "slow_fall"]) {
    await page.goto(inLang(`${base}/run?demo=${WORLD}&screen=watch`));
    await page.waitForFunction(() => window.__lfWatch && window.__lfWatch.state.story, null, { timeout: 120000 });
    if (rec) {
      await page.locator(".dm-screen:not([hidden]) select.dm-more").selectOption(rec);
      await page.waitForFunction((r) => window.__lfWatch.rec() === r && window.__lfWatch.state.story, rec, { timeout: 30000 });
      await settle(page, 400);
    }
    const n = await page.evaluate(() => window.__lfWatch.state.story.steps.length);
    const caps = await page.evaluate(() => window.__lfWatch.state.story.captions.map((c) => c.step));
    const bad = [];
    for (const k of [...caps, n - 1]) {
      await page.evaluate((j) => { const s = document.querySelector(".dm-screen:not([hidden]) .dm-timeline"); s.value = String(j); s.dispatchEvent(new Event("input")); }, k);
      await settle(page, 80);
      const r = await page.evaluate(() => { const cv = [...document.querySelectorAll(".dm-screen:not([hidden]) .sch-canvas")].find((e) => !!e.offsetParent);
        const cap = document.querySelector(".dm-screen:not([hidden]) .dm-caption"); return { problems: cv && cv.__schematic ? cv.__schematic.problems : ["no schematic"], cap: cap ? cap.textContent : "" }; });
      if (r.problems.length) bad.push({ k, problems: r.problems });
      if (LANG === "ru" && r.cap && !/[\u0400-\u04ff]/.test(r.cap)) bad.push({ k, caption: r.cap.slice(0, 60) });
      const S = await state(page, "watch"), out = r.problems.length ? [] : [...compareDrawing(S), ...overlaps(S)];
      if (out.length) bad.push({ k, out: out.slice(0, 4) });
    }
    check(`${tag} watch${rec ? " " + rec : ""}: at every caption and the end the bench drawn as computed, the captions in the language`, !bad.length, { bad: bad.slice(0, 4) });
    await shot(page, `s31_watch${rec ? "_" + rec : ""}_${LANG}_${tag}.png`);
  }
  await noOverflow(page, `${tag} watch`);

  // --- Explore ----------------------------------------------------------------------------------------------------------
  for (const [id, want] of Object.entries(SCREENS)) {
    const mf = await openExplore(page, id);
    const bad = [], over = [];
    let n = 0, refusedSaid = 0, refused = 0;
    for (const v of combos(mf)) {
      if (mf.points[flat(mf, v)][2] !== 0) {
        refused++;
        await pick(page, id, mf, v);
        const txt = await page.evaluate(() => { const e = document.querySelector(".dm-screen:not([hidden]) .dm-refusal"); return e && !e.hidden ? e.textContent : ""; });
        if (txt.length > 20) refusedSaid++;
        continue;
      }
      await pick(page, id, mf, v);
      await page.locator(".dm-screen:not([hidden]) .dm-play").click({ timeout: 120000 });
      await page.waitForFunction((s) => { const E = window.__lfExplore[s].state; return E.cur && E.cur.launchedAt !== null; }, id, { timeout: 20000 });
      // the start, the scope's largest sample (or the rings' largest current, or a quarter), and every eighth of the run
      const peak = await page.evaluate((s) => { const F = window.__lfExplore[s].point().W.frames, v = F.map((f) => Math.abs(f.meta.meas.V1 ?? f.meta.meas.i ?? 0)); return v.indexOf(Math.max(...v)) / Math.max(1, F.length - 1); }, id);
      for (const w of [0, peak, 0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 0.875, 1]) {
        await scrub(page, w);
        await settle(page, 25);
        const S = await state(page, id), out = [...S.problems];
        if (!!S.scope !== want.scope) out.push(`scope ${!!S.scope}`);
        if (!out.length) out.push(...compareDrawing(S));
        if (out.length) bad.push({ ...v, w, out: out.slice(0, 3) });
        const o = overlaps(S);
        if (o.length) over.push({ ...v, w, o: o.slice(0, 3) });
      }
      n++;
    }
    check(`${tag} ${id}: at every computed point (ten moments) the bench drawn as computed: sizes, places, poles, currents, leads, the readings${want.scope ? ", the scope's trace" : ", no scope"}`,
      n === want.n && !bad.length, { n, bad: bad.slice(0, 5), nbad: bad.length });
    check(`${tag} ${id}: no label over another, over a body drawn or past the edge`, !over.length, { over: over.slice(0, 6), nover: over.length });
    if (want.scope) {  // two cursors: the readings grow by lines, and «Clear cursors» stays where it can be pressed (on a phone too)
      const cleared = [], sc = page.locator(".dm-screen:not([hidden]) .scope-canvas").filter({ visible: true }).first();
      for (const v of id === "coil" ? [{ mo: "p10" }, { mo: "d20" }] : [{}]) {
        await pick(page, id, mf, { ...(await page.evaluate((s) => window.__lfExplore[s].values(), id)), ...v });
        await page.locator(".dm-screen:not([hidden]) .dm-play").click(); await settle(page, 100); await scrub(page, 1); await settle(page, 100);
        const b = await sc.boundingBox();
        for (const x of [0.3, 0.6]) await page.mouse.click(b.x + b.width * x, b.y + b.height * 0.6);
        await settle(page, 50);
        const two = await sc.evaluate((e) => (e.__scope.cursors || []).length);
        await page.locator(".dm-screen:not([hidden]) .scope-clear").filter({ visible: true }).first().click({ timeout: 5000 }).catch(() => {});
        cleared.push({ ...v, two, after: await sc.evaluate((e) => e.__scope.cursors) });
      }
      check(`${tag} ${id}: two cursors set on the scope, «Clear cursors» clears them`, cleared.every((c) => c.two === 2 && c.after === null), { cleared });
    }
    if (refused) check(`${tag} ${id}: every refused set-up says why`, refusedSaid === refused, { refused, refusedSaid });
    await page.evaluate(() => window.scrollTo(0, 0));
    await shot(page, `s31_${id}_${LANG}_${tag}.png`);
    await noOverflow(page, `${tag} ${id}`);
  }

  // --- Lab work: every part draws its bench -----------------------------------------------------------------------------
  await page.goto(inLang(`${base}/run?demo=${WORLD}&screen=lab`));
  // (F-21: the parts' buttons appear when the Lab has loaded; counted before, there were none and the check failed)
  await page.locator(".dm-screen:not([hidden]) .dm-steps button").first().waitFor({ timeout: 120000 });
  const nSteps = await page.locator(".dm-screen:not([hidden]) .dm-steps button").count();
  const steps = [...Array(nSteps).keys()];
  const labBad = [];
  for (const s of steps) {
    await page.locator(".dm-screen:not([hidden]) .dm-steps button").nth(s).click();
    await page.waitForFunction(() => window.__lfLab && window.__lfLab.step() && window.__lfLab.step().cur, null, { timeout: 60000 }).catch(() => {});
    await settle(page, 800);
    const look = async (what) => { const S = await state(page, "lab"), r = [...S.problems, ...(S.problems.length ? [] : [...compareDrawing(S), ...overlaps(S)])]; if (r.length) labBad.push({ s, what, r: r.slice(0, 4) }); };
    await look("at the start");
    // part 1: the ground clip on either terminal, part 3 the upright coil: at the run's middle, launched
    const clip = page.locator(`.dm-screen:not([hidden]) .dm-ctl[data-param="gr"] .dm-ctl-seg button[data-value='"t2"']`);
    if (s === 0) { if (!(await clip.count())) labBad.push({ s, r: ["no choice of the ground clip"] }); else { await clip.click(); await page.waitForFunction(() => { const c = window.__lfLab.step().cur; return c && c.pt && c.pt.W && c.pt.W.header.bench.ground === "t2"; }, null, { timeout: 60000 }).catch(() => labBad.push({ s, r: ["the ground clip did not move"] })); await settle(page, 300); } }
    await page.locator(".dm-screen:not([hidden]) .dm-play").click(); await settle(page, 200); await scrub(page, 0.45); await settle(page, 200);
    await look("at 0.45 of the run");
  }
  check(`${tag} lab: every part (4) opens and draws its bench as computed, on either ground clip, no label over another`, nSteps === 4 && !labBad.length, { nSteps, labBad });
  await shot(page, `s31_lab_${LANG}_${tag}.png`);
  await noOverflow(page, `${tag} lab`);
  check(`${tag}: no page error`, !errs.length, { errs: errs.slice(0, 5) });
  await ctx.close();
}
await br.close();
console.log(failed ? `${failed} failed` : "all passed");
process.exit(failed ? 1 : 0);
