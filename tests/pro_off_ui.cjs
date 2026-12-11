// Pro switched off, in a browser: no prices, no launch popup and no Pro links on the site, the Pro page says
// everything is free, and the app's page asks for Pro nowhere. node tests/pro_off_ui.cjs <site> [<app>]
const { chromium } = require("playwright");
const SITE = process.argv[2], APP = process.argv[3];
let bad = 0;
const check = (name, ok, got) => { console.log((ok ? "PASS " : "FAIL ") + name + (ok ? "" : "   got " + JSON.stringify(got))); if (!ok) bad++; };

(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1280, height: 860 } });
  const errs = []; p.on("pageerror", e => errs.push(e.message));

  await p.goto(SITE + "/", { waitUntil: "networkidle" });
  await p.waitForTimeout(800);
  const shown = await p.evaluate(() => {
    const vis = el => !!el && getComputedStyle(el).display !== "none" && !el.hidden && el.getBoundingClientRect().height > 0;
    return { pricing: vis(document.querySelector("#pricing")), proLinks: [...document.querySelectorAll('a[href="/pro"]')].filter(vis).length };
  });
  check("Earn home: no prices", !shown.pricing, shown);
  check("Earn home: no link to Pro", shown.proLinks === 0, shown);
  await p.evaluate(() => window.scrollTo(0, document.body.scrollHeight));      // halfway down is when the popup would come
  await p.waitForTimeout(1500);
  check("Earn home: no launch popup, even scrolled down", !(await p.$("#lpop")));
  await p.screenshot({ path: process.env.SHOTS ? process.env.SHOTS + "/earn.png" : "/dev/null" }).catch(() => {});

  await p.goto(SITE + "/pro", { waitUntil: "networkidle" });
  await p.waitForTimeout(600);
  const pro = await p.evaluate(() => ({
    off: document.body.classList.contains("off"), h1: document.querySelector(".hero h1").textContent,
    plans: getComputedStyle(document.querySelector(".plans")).display, free: !document.querySelector("#freeAll").hidden,
    items: document.querySelectorAll("#freeAllList li").length }));
  check("the Pro page says every feature is free, with nothing to buy", pro.off && /Free/.test(pro.h1) && pro.plans === "none" && pro.free && pro.items >= 8, pro);
  if (process.env.SHOTS) await p.screenshot({ path: process.env.SHOTS + "/pro.png", fullPage: true });

  await p.goto(SITE + "/download", { waitUntil: "networkidle" });
  check("Download page: no link to Pro", (await p.$$('a[href="/pro"]')).length === 0);

  if (APP) {
    const a = await b.newPage({ viewport: { width: 1360, height: 880 } });
    a.on("pageerror", e => errs.push("app: " + e.message));
    await a.request.put(APP + "/api/settings", { data: { tour_done: true } }).catch(() => {});
    await a.goto(APP + "/", { waitUntil: "networkidle" });
    await a.waitForTimeout(1500);
    const st = await a.evaluate(async () => (await fetch("/api/pro")).json());
    check("the app is told Pro is off", st.on === false, st.on);
    const txt = await a.evaluate(() => document.body.innerText);
    check("the app's page asks for Pro nowhere", !/Get Pro|Upgrade to Pro|Claim my 3 days/.test(txt), (txt.match(/.{0,40}(Get Pro|Upgrade to Pro|Claim my 3 days).{0,40}/) || [])[0]);
    if (process.env.SHOTS) await a.screenshot({ path: process.env.SHOTS + "/app.png" });
  }
  check("no script errors", errs.length === 0, errs);
  await b.close();
  process.exit(bad ? 1 : 0);
})().catch(e => { console.log("FAIL browser: " + e.message); process.exit(1); });
