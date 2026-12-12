// The India and Global versions in a browser: node tests/global_ui.cjs <site> <shots> <cookie name> <asha> <sam> <admin>
const { chromium } = require("playwright");
const [SITE, OUT, CNAME, ASHA, SAM, BOSS] = process.argv.slice(2);
let fails = 0;
const check = (n, ok, got) => { console.log((ok ? "PASS " : "FAIL ") + n + (ok ? "" : "   got " + String(JSON.stringify(got)).slice(0, 400))); if (!ok) fails++; };
(async () => {
  const b = await chromium.launch();
  const errs = [];
  const page = async (tz, cookie, opts = {}) => {
    const c = await b.newContext({ viewport: opts.phone ? { width: 390, height: 844 } : { width: 1360, height: 900 }, timezoneId: tz, deviceScaleFactor: opts.scale || 1 });
    if (cookie) await c.addCookies([{ name: CNAME, value: cookie, url: SITE }]);
    const p = await c.newPage(); p.on("pageerror", e => errs.push(e.message)); return p;
  };
  const text = (p, sel) => p.$eval(sel, e => e.innerText);

  // ---- a visitor in the US: the global version
  const us = await page("America/New_York", null, { scale: 2 });
  await us.goto(SITE + "/earn", { waitUntil: "networkidle" }); await us.waitForTimeout(2200);
  const hero = await text(us, ".hero");
  check("a US visitor sees the global version: no UPI, US dollars, the waitlist", !/UPI/.test(hero) && /US dollars/.test(hero) && /Join the waitlist/.test(hero) && /GLOBAL/.test(hero), hero);
  check("...the switch says Global", /Global/.test(await text(us, "#rg")));
  check("...numbers in K and M, past spend in dollars, no lakh or crore", !/ Cr\b| L\b|₹/.test(await text(us, ".ticker")) && /\$/.test(await text(us, ".ticker")) && /M/.test(await text(us, ".ticker")), await text(us, ".ticker"));
  const camps = await text(us, "#camps");
  check("...the campaigns section is the waitlist, with no rupee rates to join and no India campaigns listed", /global campaigns open|Be first in/i.test(camps) && !/Already running in India/i.test(camps) && !/₹/.test(camps) && !/per 1,000 views/.test(camps), camps);
  check("...the calculator works with an example rate in dollars", /\$/.test(await text(us, "#calc")) && !/₹/.test(await text(us, "#calc")));
  check("...the FAQ and footer don't promise UPI", !/UPI/.test(await text(us, "#faq")) && !/UPI/.test(await text(us, "footer")));
  await us.screenshot({ path: OUT + "/global-hero.png" });
  await us.$eval("#campaigns", e => e.scrollIntoView()); await us.waitForTimeout(900);
  await us.screenshot({ path: OUT + "/global-campaigns.png" });
  // a finished campaign, opened from its link, shows its budget in dollars (the campaigns tab no longer lists it)
  const endedSlug = await us.evaluate(() => (S.data.campaigns.find(c => c.state === "ended") || {}).slug);
  await us.evaluate(slug => { location.hash = "#c=" + slug; }, endedSlug); await us.waitForSelector(".show-sheet"); await us.waitForTimeout(500);
  const sheet = await text(us, ".show-sheet");
  check("a finished campaign shows its budget in dollars on the global version", /\$4,545/.test(sheet) && !/₹/.test(sheet), sheet);
  await us.click('.show-sheet [data-act="close"]');

  // ---- a visitor in India: the rupee version
  const ind = await page("Asia/Kolkata");
  await ind.goto(SITE + "/earn", { waitUntil: "networkidle" }); await ind.waitForTimeout(1500);
  check("a visitor in India sees the rupee campaigns and UPI", /UPI/.test(await text(ind, ".hero")) && /₹30/.test(await text(ind, "#camps")), await text(ind, "#camps"));
  check("...and the switch says India", /India/.test(await text(ind, "#rg")));
  // the switch: India → Global, kept on the next visit
  await ind.click("#rg > button"); await ind.waitForSelector(".rg-menu");
  await ind.screenshot({ path: OUT + "/switch-menu.png", clip: { x: 760, y: 0, width: 600, height: 260 } });
  await Promise.all([ind.waitForNavigation(), ind.click('.rg-menu [data-r="global"]')]); await ind.waitForTimeout(1500);
  check("picking Global switches the page", /GLOBAL/.test(await text(ind, ".hero")) && !/UPI/.test(await text(ind, ".hero")));
  await ind.goto(SITE + "/earn", { waitUntil: "networkidle" }); await ind.waitForTimeout(1200);
  check("...and the choice is kept on the next visit", /GLOBAL/.test(await text(ind, ".hero")));
  await ind.goto(SITE + "/earn?region=in", { waitUntil: "networkidle" }); await ind.waitForTimeout(1200);
  check("?region=in opens the India version", /UPI/.test(await text(ind, ".hero")));

  // ---- Sam, new, in the US: on the global waitlist, no UPI setup
  const sam = await page("America/Los_Angeles", SAM, { scale: 2 });
  await sam.goto(SITE + "/earn", { waitUntil: "networkidle" }); await sam.waitForTimeout(1800);
  const mh = await text(sam, "#meHero");
  check("a new clipper in the US is welcomed onto the global list, with no rupee campaign to join", /global list/i.test(mh) && /US dollars/.test(mh) && !/₹/.test(mh) && !/GTA 6 Launch/.test(mh), mh);
  check("...and isn't asked for a UPI ID", !(await sam.$("#setup:not([hidden]) [name=upi]")) && !/UPI/.test(await text(sam, "#dash")), await text(sam, "#dash"));
  await sam.screenshot({ path: OUT + "/global-waitlist.png" });
  await sam.click('#dash [data-act="tab"][data-t="profile"]'); await sam.waitForTimeout(300);
  check("...their accounts form asks for no UPI", !(await sam.$('#profForm input[name=upi]:not([type=hidden])')) && /Your accounts/.test(await text(sam, "#dash")));

  // ---- Asha, in a rupee campaign, travelling in the US: stays on the India version
  const asha = await page("America/New_York", ASHA);
  await asha.goto(SITE + "/earn", { waitUntil: "networkidle" }); await asha.waitForTimeout(1500);
  check("a clipper already in a rupee campaign stays on the India version", /India/.test(await text(asha, "#rg")) && /GTA 6 Launch/.test(await text(asha, "#meHero")), await text(asha, "#meHero"));

  // ---- a phone in the US
  const ph = await page("America/Chicago", null, { phone: true, scale: 2 });
  await ph.goto(SITE + "/earn", { waitUntil: "networkidle" }); await ph.waitForTimeout(1500);
  const over = await ph.evaluate(() => document.documentElement.scrollWidth > innerWidth + 1);
  check("the global version fits a phone", !over);
  await ph.screenshot({ path: OUT + "/global-phone.png" });

  // ---- a brand on the global /launch page
  const lp = await page("Europe/London", null, { scale: 2 });
  await lp.goto(SITE + "/launch", { waitUntil: "networkidle" }); await lp.waitForTimeout(1500);
  await lp.click("#openForm"); await lp.waitForTimeout(400);           // the form opens from its button
  const start = await text(lp, "#start");
  check("the global launch page takes budgets in dollars", /\$1,000/.test(start) && /\$2\.5K/.test(start) && !/₹|lakh/.test(start), start.slice(0, 500));
  check("...and doesn't mention UPI or India-only clippers", !/UPI/.test(await text(lp, "body")) && !/across India/.test(await text(lp, "body")));
  await lp.$eval("#start", e => e.scrollIntoView()); await lp.waitForTimeout(600);
  await lp.screenshot({ path: OUT + "/global-launch.png" });
  await lp.click('#budgets button[data-v="2500"]');
  await lp.fill("#lf [name=name]", "Taylor"); await lp.fill("#lf [name=email]", "taylor@example.com"); await lp.fill("#lf [name=org]", "Taylor Games");
  await lp.click("#go"); await lp.waitForSelector("#done.on", { timeout: 10000 });
  check("a brand on the global page can send a request in dollars", true);

  // ---- the admin sees the global waitlist and the dollar request
  const ad = await page("Asia/Kolkata", BOSS);
  await ad.goto(SITE + "/admin/earn/requests", { waitUntil: "networkidle" }); await ad.waitForTimeout(800);
  const rq = await text(ad, "#view");
  check("the admin sees the request in dollars, marked global", /\$2,500/.test(rq) && /Global · USD/.test(rq), rq.slice(0, 400));
  await ad.goto(SITE + "/admin/earn/clippers", { waitUntil: "networkidle" }); await ad.waitForTimeout(800);
  check("...and the global waitlist on the clippers list", /Global waitlist/.test(await text(ad, "#view")));

  check("no errors on any page", !errs.length, errs);
  await b.close();
  process.exit(fails ? 1 : 0);
})();
