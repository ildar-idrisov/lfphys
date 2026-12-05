// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// u45's screens in a browser (EX3 electricity design lfphys/sources/explore_EX3_electricity_2026-11-29_design.md §4.1,
// §6), in the language of LFVIZ_LANG (en by default), at every viewport size given (1280x800 and 390x844 by default):
//  - every screen, at several points and positions: the schematic says nothing of a drawing that does not match the
//    circuit computed (its red line `.sch-warn` stays hidden: the nodes and Kirchhoff's law on the wires hold for the
//    frame's currents), its labels inside its canvas, the scopes inside the view;
//  - Watch: every caption shown, and not over the schematic or the scope it talks about;
//  - at 390 px: Explore's view, a control and the time bar; Lab work's view, the step's control, «Measure» and the time
//    bar on the screen together;
//  - no horizontal scroll and no page error anywhere; screenshots of every screen per language and size.
// Run against a PRIVATE server (never the shared one on 8479) with u45's recordings and atlases built by the code under
// test (site/record.py --world u45_power_electronics --out DIR, served with LFVIZ_RECORDINGS=DIR):
//   sh -c "cp /t/lfi18n.mjs /v/u45_power_electronics/tests/u45_screens.mjs /pw/ && node /pw/u45_screens.mjs 8760"
// Prints one JSON line per check and "all passed" or the number failed (exit code 1).
import { chromium } from "playwright";
import { mkdirSync } from "node:fs";
import { LANG, inLang, loadI18n } from "./lfi18n.mjs";

const port = process.argv[2] || "8760";
const SIZES = (process.argv[3] || "1280x800,390x844").split(",").map((s) => s.split("x").map(Number));
const base = `http://127.0.0.1:${port}`;
const SHOTS = process.env.SHOTS || "/pw/shots";
mkdirSync(SHOTS, { recursive: true });
const WORLD = "u45_power_electronics";
let failed = 0;
const check = (name, ok, info = {}) => { if (!ok) failed++; console.log(JSON.stringify({ check: `${LANG} ${name}`, ok: !!ok, ...info })); };
const settle = (page, ms = 150) => page.evaluate((m) => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(r, m)))), ms);
const { t: tr } = await loadI18n(base);
const viz = await (await fetch(`${base}/api/viz/${WORLD}`)).json();

// the view's state: the schematic's warning and labels, the boxes of the schematic, the scopes, the caption
const snap = (page) => page.evaluate(() => {
  const box = (e) => { if (!e) return null; const b = e.getBoundingClientRect(); return b.width && b.height ? { l: b.left, t: b.top, r: b.right, b: b.bottom } : null; };
  const S = document.querySelector(".dm-screen:not([hidden])");
  const warn = S.querySelector(".sch-warn");
  const cv = S.querySelector(".sch-canvas");
  const info = cv && cv.__schematic ? cv.__schematic : null;
  const W = cv ? cv.clientWidth : 0, H = cv ? cv.clientHeight : 0;
  const labelsOut = info && info.labels ? info.labels.filter((q) => q.x0 < -0.5 || q.y0 < -0.5 || q.x1 > W + 0.5 || q.y1 > H + 0.5).map((q) => q.text) : [];
  const stage = box(S.querySelector(".dm-stage"));
  const scopes = [...S.querySelectorAll(".scope")].filter((e) => e.offsetParent).map(box);
  const cap = S.querySelector(".dm-caption");
  return { warn: warn && !warn.hidden ? warn.textContent : "", labelsOut, stage, scopes, sch: box(cv),
    cap: cap && !cap.hidden && cap.textContent ? box(cap) : null, capText: cap ? cap.textContent : "",
    sw: document.scrollingElement.scrollWidth };
});
const meets = (a, b) => !!a && !!b && a.l < b.r - 0.5 && b.l < a.r - 0.5 && a.t < b.b - 0.5 && b.t < a.b - 0.5;
const inside = (a, b) => !a || !b || (a.l >= b.l - 1 && a.t >= b.t - 1 && a.r <= b.r + 1 && a.b <= b.b + 1);
function viewOk(s) {
  const out = s.scopes.filter((b) => !inside(b, s.stage));
  return { ok: !s.warn && !s.labelsOut.length && !out.length && inside(s.sch, s.stage), warn: s.warn.slice(0, 200), labelsOut: s.labelsOut.slice(0, 3), out: out.length };
}
async function together(page, ctlQ, bottomQ) {
  await page.locator(`.dm-screen:not([hidden]) ${ctlQ}`).first().scrollIntoViewIfNeeded();
  await settle(page);
  await page.evaluate(([c]) => {
    const S = document.querySelector(".dm-screen:not([hidden])");
    const ctl = S.querySelector(c).getBoundingClientRect(), st = S.querySelector(".dm-stage").getBoundingClientRect();
    window.scrollBy(0, ctl.top - st.bottom - 4);
  }, [ctlQ]);
  await settle(page);
  return page.evaluate(([c, b]) => {
    const r = (q) => { const e = document.querySelector(`.dm-screen:not([hidden]) ${q}`); if (!e) return null; const x = e.getBoundingClientRect(); return { top: x.top, bottom: x.bottom }; };
    const v = { H: innerHeight, stage: r(".dm-stage"), ctl: r(c), bottom: r(b), measure: r(".dm-measure"), bar: r(".dm-bar") };
    const inView = (x) => x && x.top >= -1 && x.bottom <= v.H + 1;
    v.ok = inView(v.stage) && inView(v.ctl) && inView(v.bar) && v.ctl.top >= v.stage.bottom - 1 && v.ctl.bottom <= v.bottom.top + 1;
    return v;
  }, [ctlQ, bottomQ]);
}

const br = await chromium.launch();
async function open(ctx, screen) {
  const page = await ctx.newPage();
  const errs = [];
  page.on("pageerror", (e) => errs.push(e.message.slice(0, 200)));
  page.on("console", (m) => { if (m.type() === "error") errs.push("console: " + m.text().slice(0, 200)); });
  await page.goto(inLang(`${base}/run?demo=${WORLD}&screen=${screen}`));
  await page.waitForFunction((s) => document.querySelector(`.dm-screen[data-screen="${s}"]`) && !document.querySelector(`.dm-screen[data-screen="${s}"]`).hidden, screen, { timeout: 30000 });
  return { page, errs };
}
const barTo = (page, frac) => page.evaluate((f) => {
  const s = document.querySelector(".dm-screen:not([hidden]) .dm-timeline");
  s.value = String(Math.round(Number(s.min || 0) + f * (Number(s.max) - Number(s.min || 0)))); s.dispatchEvent(new Event("input"));
}, frac);

for (const [W, H] of SIZES) {
  const tag = `${W}x${H}`, phone = W < 1000;
  // --- Watch ------------------------------------------------------------------------------------------------------------
  {
    const ctx = await br.newContext({ viewport: { width: W, height: H } });
    const { page, errs } = await open(ctx, "watch");
    await page.waitForFunction(() => window.__lfWatch && window.__lfWatch.state.story, null, { timeout: 60000 });
    const nCaps = await page.locator(".dm-screen:not([hidden]) .dm-tick").count();
    const bad = [], view = [];
    for (let k = 0; k < nCaps; k++) {
      await page.locator(".dm-screen:not([hidden]) .dm-tick").nth(k).click();
      await settle(page, 300);
      const s = await snap(page);
      if (!s.cap || meets(s.cap, s.sch) || s.scopes.some((b) => meets(s.cap, b))) bad.push({ k, cap: s.cap, sch: s.sch, text: s.capText.slice(0, 60) });
      const v = viewOk(s);
      if (!v.ok) view.push({ k, ...v });
      await page.screenshot({ path: `${SHOTS}/u45_watch_c${k}_${LANG}_${tag}.png` });
    }
    check(`${tag} watch: every caption (${nCaps}) is shown clear of the schematic and the scope`, nCaps === 4 && !bad.length, { bad: bad.slice(0, 3) });
    check(`${tag} watch: the drawing matches the circuit computed, its labels inside`, !view.length, { view: view.slice(0, 2) });
    const s = await snap(page);
    check(`${tag} watch: no horizontal scroll`, s.sw <= W, { sw: s.sw });
    check(`${tag} watch: no page error`, !errs.length, { errs });
    await ctx.close();
  }
  // --- the Explore screens ---------------------------------------------------------------------------------------------
  for (const sc of viz.screens.filter((x) => x.kind === "explore")) {
    const sid = sc.id;
    const ctx = await br.newContext({ viewport: { width: W, height: H } });
    const { page, errs } = await open(ctx, sid);
    const X = `(window.__lfExplore || {})[${JSON.stringify(sid)}]`;
    try {
      await page.waitForFunction(`${X} && ${X}.point()`, null, { timeout: 60000 });
    } catch (e) {  // a screen whose atlas this server does not have: said, not hidden
      check(`${tag} ${sid}: its atlas is built here`, false, { why: String(e).slice(0, 120) });
      await ctx.close();
      continue;
    }
    const mf = await page.evaluate(`${X}.atlas.manifest`);
    const refused = new Set((mf.points || []).map((p, i) => (p && p[0] ? null : i)).filter((i) => i !== null));
    const ctls = mf.controls;
    // the default point, then each control's first and last value in turn (a refused point is skipped)
    const sets = [{}];
    for (const c of ctls) { sets.push({ [c.param]: c.values[0] }); sets.push({ [c.param]: c.values[c.values.length - 1] }); }
    const bad = [];
    let shot = 0;
    for (const v of sets) {
      const ok = await page.evaluate(([vals, id]) => {
        const E = (window.__lfExplore || {})[id];
        for (const [p, x] of Object.entries(vals)) {
          if (E.values()[p] === x) continue;
          const row = document.querySelector(`.dm-screen:not([hidden]) .dm-ctl[data-param="${p}"]`);
          if (!row) return false;
          const btn = row.querySelector(`button[data-value='${JSON.stringify(x)}']`);
          if (btn) btn.click(); else { const d = [...row.querySelectorAll(".dm-detent")]; const m = E.atlas.manifest.controls.find((c) => c.param === p); d[m.values.indexOf(x)].click(); }
        }
        return true;
      }, [v, sid]);
      if (!ok) continue;
      try {
        await page.waitForFunction(([vals, id]) => { const p = (window.__lfExplore || {})[id].point(); return p && Object.entries(vals).every(([k, x]) => p.values[k] === x); }, [v, sid], { timeout: 60000 });
      } catch (e) { continue; }  // a refused point: its text is shown instead
      for (const f of [0, 0.5, 1]) {
        await barTo(page, f);
        await settle(page, 250);
        const s = await snap(page);
        const vk = viewOk(s);
        if (!vk.ok) bad.push({ v, f, ...vk });
      }
      if (shot++ < 3) await page.screenshot({ path: `${SHOTS}/u45_${sid}_p${shot}_${LANG}_${tag}.png` });
    }
    check(`${tag} ${sid}: at the default and the controls' ends, three positions each, the drawing matches the circuit computed and the panels lie inside the view`, !bad.length, { bad: bad.slice(0, 2) });
    if (phone) {
      const vis = await together(page, ".dm-ctl", ".dm-bar");
      check(`${tag} ${sid}: the view, a control and the time bar on the screen together`, vis.ok, vis);
    }
    const s2 = await snap(page);
    check(`${tag} ${sid}: no horizontal scroll`, s2.sw <= W, { sw: s2.sw });
    check(`${tag} ${sid}: no page error`, !errs.length, { errs });
    await ctx.close();
  }
  // --- Lab work ---------------------------------------------------------------------------------------------------------
  {
    const lab = viz.screens.find((x) => x.kind === "lab");
    const ctx = await br.newContext({ viewport: { width: W, height: H } });
    const { page, errs } = await open(ctx, lab.id);
    const LB = (body, timeout = 60000) => page.waitForFunction(`(() => { const s = window.__lfLab && window.__lfLab.step(); return ${body}; })()`, null, { timeout });
    await LB("s && s.cur");
    for (const [k, st] of lab.steps.entries()) {
      if (k > 0) {
        await page.evaluate((j) => document.querySelectorAll(".dm-screen:not([hidden]) .dm-steps button")[j].click(), k);
        try {
          await LB(`s && s.step.id === ${JSON.stringify(st.id)} && s.cur`);
        } catch (e) {
          check(`${tag} lab part ${k + 1}: its atlas is built here`, false, { why: String(e).slice(0, 120) });
          continue;
        }
      }
      const bad = [];
      for (const f of [0, 0.5, 1]) {
        await barTo(page, f);
        await settle(page, 300);
        const s = await snap(page);
        const v = viewOk(s);
        if (!v.ok) bad.push({ f, ...v });
      }
      check(`${tag} lab part ${k + 1}: the drawing matches the circuit computed at three positions`, !bad.length, { bad: bad.slice(0, 2) });
      if (phone) {
        const vis = await together(page, ".dm-card .dm-ctl", ".dm-dock");
        check(`${tag} lab part ${k + 1}: the view, the step's control, «${tr("Measure")}» and the time bar on the screen together`,
          vis.ok && vis.measure && vis.measure.top >= vis.ctl.bottom - 1 && vis.measure.bottom <= vis.H + 1, vis);
      }
      await page.evaluate(() => { window.scrollTo(0, 0); });
      await settle(page);
      await page.screenshot({ path: `${SHOTS}/u45_lab${k + 1}_${LANG}_${tag}.png` });
      const s = await snap(page);
      check(`${tag} lab part ${k + 1}: no horizontal scroll`, s.sw <= W, { sw: s.sw });
    }
    check(`${tag} lab: no page error`, !errs.length, { errs });
    await ctx.close();
  }
}
await br.close();
console.log(failed ? `${failed} failed` : "all passed");
process.exit(failed ? 1 : 0);
