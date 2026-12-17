// A "coming soon" premium campaign takes applications: node tests/soon_apply_ui.cjs <site> <shots> <cookie name> <new> <waiting> <approved>
const { chromium } = require("playwright");
const [SITE, OUT, CNAME, NEW, WAIT, OK] = process.argv.slice(2);
let fails = 0;
const check = (n, ok, got) => { console.log((ok ? "PASS " : "FAIL ") + n + (ok ? "" : "   got " + JSON.stringify(got))); if (!ok) fails++; };
const SLUG = "codex-challenge", OTHER = "open-for-all";
(async () => {
  const b = await chromium.launch(), errs = [];
  const page = async (cookie, vp = { width: 1360, height: 900 }) => {
    const c = await b.newContext({ viewport: vp });
    if (cookie) await c.addCookies([{ name: CNAME, value: cookie, url: SITE }]);
    const p = await c.newPage(); p.on("pageerror", e => errs.push(e.message));
    await p.goto(SITE + "/earn?region=in", { waitUntil: "networkidle" }); await p.waitForTimeout(900);
    const skip = await p.$('#setup [data-su="skip"]'); if (skip) { await skip.click(); await p.waitForTimeout(400); }     // the payout set-up a new account sees first
    return p;
  };
  const cardOf = (p, slug) => p.$(`[data-open="${slug}"]`);
  const lineOf = async (p, slug) => { const c = await cardOf(p, slug); const a = c && await c.$(".apl"); return a ? (await a.innerText()).trim() : ""; };

  // ---- a visitor: the card asks them to apply; it leads to sign-up
  const v = await page(null);
  check("visitor: the coming-soon premium card has an Apply now button", /Apply now/.test(await lineOf(v, SLUG)), await lineOf(v, SLUG));
  check("visitor: a coming-soon campaign that isn't premium has no apply button", (await lineOf(v, OTHER)) === "", await lineOf(v, OTHER));
  await (await cardOf(v, SLUG)).scrollIntoViewIfNeeded(); await v.waitForTimeout(400);
  await (await cardOf(v, SLUG)).screenshot({ path: OUT + "/soon-card-visitor.png" });
  await (await cardOf(v, SLUG)).click({ position: { x: 30, y: 30 } }); await v.waitForSelector(".sheet");
  const vs = await v.$eval(".sheet", e => e.innerText);
  check("visitor: the campaign sheet offers sign up and apply", /Sign up and apply/.test(vs), vs.slice(0, 400));
  await v.context().close();

  // ---- a new clipper: the card's button opens the apply form directly
  const n = await page(NEW);
  const btn = await (await cardOf(n, SLUG)).$('.apl[data-act="apply-open"]');
  check("new clipper: Apply now is on the card", !!btn);
  await btn.click(); await n.waitForSelector("#applyForm", { timeout: 8000 }).catch(() => {});
  check("new clipper: Apply now opens the apply form, not the campaign sheet", !!(await n.$("#applyForm")) && !(await n.$(".sheet")));
  await n.waitForTimeout(500); await n.screenshot({ path: OUT + "/soon-apply-form.png" });
  await (await cardOf(n, SLUG)).click({ position: { x: 30, y: 30 } }); await n.waitForSelector(".sheet");
  check("new clipper: the sheet of a coming-soon premium campaign says Apply now, not a dead Coming soon",
    !!(await n.$('.sheet [data-act="apply-open"]')) && !(await n.$$eval(".sheet button[disabled]", bs => bs.some(b => /Coming soon/.test(b.innerText)))));
  await (await n.$('.sheet [data-act="apply-open"]')).scrollIntoViewIfNeeded();
  await n.waitForTimeout(500); await n.screenshot({ path: OUT + "/soon-sheet-new.png" });
  await n.context().close();

  // ---- waiting for review
  const w = await page(WAIT);
  check("waiting clipper: the card says the application is being reviewed", /being reviewed/.test(await lineOf(w, SLUG)), await lineOf(w, SLUG));
  await w.context().close();

  // ---- approved
  const o = await page(OK);
  check("approved clipper: the card says they're approved, at their level", /approved · Gold/.test(await lineOf(o, SLUG)), await lineOf(o, SLUG));
  await o.context().close();

  // ---- phone
  const m = await page(NEW, { width: 390, height: 844 });
  const mb = await (await cardOf(m, SLUG)).$(".apl"); await mb.scrollIntoViewIfNeeded(); await m.waitForTimeout(400);
  await (await cardOf(m, SLUG)).screenshot({ path: OUT + "/soon-card-phone.png" });
  const wide = await m.evaluate(() => document.documentElement.scrollWidth > innerWidth + 1);
  check("phone: nothing wider than the screen", !wide);
  await m.context().close();

  check("no page errors", !errs.length, errs);
  await b.close(); process.exit(fails ? 1 : 0);
})();
