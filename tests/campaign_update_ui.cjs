// A campaign update on the website and in the app: node tests/campaign_update_ui.cjs <site> <app> <shots> <cookie name> <clipper cookie>
const { chromium } = require("playwright");
const [SITE, APP, OUT, CNAME, CLIP] = process.argv.slice(2);
let fails = 0;
const check = (n, ok, got) => { console.log((ok ? "PASS " : "FAIL ") + n + (ok ? "" : "   got " + String(JSON.stringify(got)).slice(0, 400))); if (!ok) fails++; };
const UPD = /Extended by 5 days because of the very high number of clips/;
(async () => {
  const b = await chromium.launch();
  const errs = [];
  const page = async (cookie, url) => {
    const c = await b.newContext({ viewport: { width: 1360, height: 900 }, timezoneId: "Asia/Kolkata", deviceScaleFactor: 2 });
    if (cookie) await c.addCookies([{ name: CNAME, value: cookie, url }]);
    const p = await c.newPage(); p.on("pageerror", e => errs.push(e.message)); return p;
  };
  // ---- a visitor: the update on the campaign card and in the campaign
  const v = await page();
  await v.goto(SITE + "/earn", { waitUntil: "networkidle" }); await v.waitForTimeout(1500);
  check("the campaign card shows the update", UPD.test(await v.$eval("#camps", e => e.innerText)));
  await v.$eval("#campaigns", e => e.scrollIntoView()); await v.waitForTimeout(800);
  await v.screenshot({ path: OUT + "/upd-card.png" });
  await v.click("#camps .camp"); await v.waitForSelector(".sheet"); await v.waitForTimeout(500);
  check("...and so does the campaign itself", UPD.test(await v.$eval(".sheet", e => e.innerText)));
  // ---- a clipper in it: on their dashboard, with the payout date
  const a = await page(CLIP, SITE);
  await a.goto(SITE + "/earn", { waitUntil: "networkidle" }); await a.waitForTimeout(1800);
  const mh = await a.$eval("#meHero", e => e.innerText);
  check("a clipper in the campaign sees the update on their dashboard", UPD.test(mh) && /GTA 6 Launch × Mizo Plays · update/i.test(mh), mh);
  await a.screenshot({ path: OUT + "/upd-dashboard.png" });
  await a.click('#dash [data-act="tab"][data-t="clips"]'); await a.waitForTimeout(400);
  check("...and how they get paid says from 10 Dec", /From 10 Dec/.test(await a.$eval("#dash", e => e.innerText)), await a.$eval("#dash", e => e.innerText));
  // ---- the app: the update on the campaign, a notification the first time only
  const p = await page();
  await p.goto(APP + "/app", { waitUntil: "networkidle" }); await p.waitForTimeout(2500);
  const toast = await p.$eval("#toasts", e => e.innerText).catch(() => "");
  check("the app tells the update once, as a notification", UPD.test(toast) && /campaign update/i.test(toast), toast);
  await p.screenshot({ path: OUT + "/upd-app-toast.png" });
  await p.$$eval("#toasts .ntoast", ts => ts.forEach(t => t.remove()));
  // the welcome tour, done, so it doesn't cover the page
  await p.evaluate(() => fetch("/api/settings", {method: "PUT", headers: {"Content-Type": "application/json"}, body: JSON.stringify({tour_done: true})}));
  await p.reload({ waitUntil: "networkidle" }); await p.waitForTimeout(1500);
  await p.click('.nav-item[data-v="campaigns"]'); await p.waitForSelector("#camps-page .pc-camp", { timeout: 10000 }); await p.waitForTimeout(600);
  const pg = await p.$eval("#camps-page", e => e.innerText);
  check("the app's Paid campaigns page shows the update and when payouts start", UPD.test(pg) && /10 Dec/.test(pg) && /payouts start/i.test(pg), pg.slice(0, 500));
  check("...without telling it again", !UPD.test(await p.$eval("#toasts", e => e.innerText).catch(() => "")));
  await p.screenshot({ path: OUT + "/upd-app.png" });
  check("no errors", !errs.length, errs);
  await b.close();
  process.exit(fails ? 1 : 0);
})();
