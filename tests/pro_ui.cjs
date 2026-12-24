// Copyright (c) 2026 ClipKontrast. All rights reserved. Not covered by the MIT License: see LICENSE-PRO.
// ClipKontrast Pro in a browser, for test_pro_ui.py: node pro_ui.cjs <site> <app> <shots> <user cookie name> <value> <admin cookie name> <value>
const { chromium } = require("playwright");
const path = require("path");
const [SITE, APP, SHOTS, UN, UV, BN, BV] = process.argv.slice(2);
const check = (name, ok, got) => console.log((ok ? "PASS " : "FAIL ") + name + (ok ? "" : "   got " + JSON.stringify(got)));
(async () => {
  const b = await chromium.launch();
  const errs = [];
  try {
    // ---------------------------------------------------------------- the website: the Pro page, signed out then in
    const anon = await b.newPage({ viewport: { width: 1440, height: 1000 }, timezoneId: "Asia/Kolkata" });
    anon.on("pageerror", e => errs.push("site: " + e.message));
    await anon.goto(SITE + "/pro", { waitUntil: "networkidle" });
    check("the Pro page shows both plans, each with its own price: yearly in rupees to someone in India", (await anon.innerText("#yAmt")).includes("₹1,499") && (await anon.innerText("#mAmt")).includes("₹199"), await anon.innerText("#pick"));
    check("...yearly next to twelve months of monthly, and its monthly figure, billed yearly (no per-day pricing)", (await anon.innerText("#yAmt")).includes("₹2,388") && (await anon.innerText("#ySub")).includes("₹125/month") && !(await anon.innerText("main")).includes(" a day"));
    check("...yearly is picked first, and the button says which plan and its price", (await anon.getAttribute('#pick .opt[data-v="yearly"]', "aria-checked")) === "true" && (await anon.innerText("#buy")).includes("Pro Yearly · ₹1,499/year"), await anon.innerText("#buy"));
    check("...there's no India / Global switch: the price follows where the visitor is", (await anon.locator("#segCur").count()) === 0 && (await anon.innerText("#where")).includes("India"));
    await anon.click('#pick .opt[data-v="monthly"]');
    check("picking Monthly marks it and the button follows", (await anon.getAttribute('#pick .opt[data-v="monthly"]', "aria-checked")) === "true" && (await anon.innerText("#buy")).includes("Pro Monthly · ₹199/month"), await anon.innerText("#buy"));
    await anon.click('#pick .opt[data-v="yearly"]');
    await anon.screenshot({ path: path.join(SHOTS, "site-pro.png"), fullPage: true });
    await anon.click("#buy");
    await anon.waitForURL(/\/signup\?next=/);
    check("Get Pro, signed out, goes to sign-up and comes back to the checkout", decodeURIComponent(anon.url()).includes("/pro?buy=yearly&cur=INR"), anon.url());
    const ctx = await b.newContext({ viewport: { width: 1440, height: 1000 }, timezoneId: "Asia/Kolkata" });
    await ctx.addCookies([{ name: UN, value: UV, url: SITE }]);
    const site = await ctx.newPage();
    site.on("pageerror", e => errs.push("site: " + e.message));
    await site.goto(SITE + "/pro", { waitUntil: "networkidle" });
    check("signed in, the Pro page shows the plan and the computers", (await site.innerText("#mine")).includes("Free plan") && (await site.innerText("#devs")).includes("No computers yet"));
    await site.goto(SITE + "/earn#campaigns", { waitUntil: "networkidle" }); await site.waitForTimeout(1200);
    check("Earn marks the Pro-only campaign", (await site.locator(".prem.pro").count()) >= 1);

    // ---------------------------------------------------------------- the app: the free plan, marked and stopped
    const app = await b.newPage({ viewport: { width: 1440, height: 950 }, timezoneId: "Asia/Kolkata" });
    app.on("pageerror", e => errs.push("app: " + e.message));
    await app.goto(APP + "/app", { waitUntil: "networkidle" });
    await app.evaluate(() => fetch("/api/settings", { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ tour_done: true }) }));
    await app.goto(APP + "/app", { waitUntil: "networkidle" });
    // once, on the free plan: "ClipKontrast Pro is here"
    await app.waitForSelector("#formdlg[open] .pl-launch", { timeout: 10000 }).catch(() => {});
    const launch = await app.evaluate(() => document.querySelector("#formdlg[open] .pl-launch")?.innerText || "");
    check("the free plan opens \"ClipKontrast Pro is here\" once, with every Pro feature and the price", launch.includes("Pro is here") && launch.includes("Live clipping") && launch.includes("₹125/month, billed yearly") && launch.includes("See Pro plans"), launch.slice(0, 300));
    await app.waitForTimeout(500); await app.screenshot({ path: path.join(SHOTS, "app-launch.png") });
    await app.keyboard.press("Escape"); await app.waitForTimeout(300);
    await app.goto(APP + "/app", { waitUntil: "networkidle" }); await app.waitForTimeout(3500);
    check("...and only once", !(await app.evaluate(() => !!document.querySelector("#formdlg[open] .pl-launch"))));
    check("Home has the Pro banner, the sidebar the Go Pro card", (await app.innerText("#proHero")).includes("ClipKontrast Pro is here") && (await app.innerText("#foot")).includes("Go Pro"));
    check("on the free plan the app marks Pro things", await app.evaluate(() => document.body.classList.contains("pro-free")) && (await app.locator('#nav [data-pro="studio"]').count()) === 1);
    await app.click('[data-act="cmode"][data-m="link"]');                    // the link box, with its caption styles
    check("...a free caption style isn't marked, a Pro one is", (await app.locator('#quick [data-v="bounce"][data-pro]').count()) === 0
      && (await app.evaluate(() => [...document.querySelectorAll('[data-seg="o_style"][data-pro]')].length)) >= 5);
    check("...and no PRO badge by the logo", await app.evaluate(() => document.querySelector("#sidePro").hidden));
    check("the free plan is said where people look: a Free plan · Upgrade pill and a line under Make clips",
      (await app.locator("#actions .fp-pill").count()) === 1 && (await app.innerText("#fpnote")).includes("You're on the free plan"), await app.innerText("#actions"));
    check("...the sidebar shows the plan under the name, and the live tab says Clip live",
      (await app.innerText(".me .who")).includes("Free plan") && (await app.innerText("#createSeg")).includes("Clip a live stream"), await app.innerText(".me .who"));
    check("...facecam layouts are free now (not marked Pro)", (await app.evaluate(() => [...document.querySelectorAll('[data-seg="o_layout"][data-pro]')].length)) === 0);
    await app.screenshot({ path: path.join(SHOTS, "app-free.png") });
    await app.click('#nav [data-pro="studio"]');
    await app.waitForSelector("#formdlg[open] .pro-up", { timeout: 5000 });
    const card = await app.innerText("#formdlg");
    check("a click on Studio opens the upgrade card instead, about Studio, with the price", card.includes("Edit like a pro with ClipKontrast Studio") && card.includes("₹199"), card.slice(0, 200));
    check("...the yearly price next to twelve months of monthly (real prices), per month billed yearly", card.includes("₹2,388") && card.includes("₹1,499") && card.includes("₹125/month, billed yearly") && !card.includes(" a day"), card);
    check("...and Studio didn't open", new URL(app.url()).pathname.startsWith("/app"));
    await app.waitForTimeout(500);                       // the card fades in
    await app.screenshot({ path: path.join(SHOTS, "app-upgrade.png") });
    await app.keyboard.press("Escape"); await app.waitForTimeout(300);
    const r402 = await app.evaluate(async () => (await fetch("/api/live/quick", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" })).status);
    check("the engine refuses live clipping too (402), whatever the page does", r402 === 402, r402);

    // ---------------------------------------------------------------- signing the app in, approved on the website
    await app.click('[data-act="pro-signin"]');
    await app.waitForSelector("#formdlg[open] .pro-in .pi-code b", { timeout: 15000 });
    const code = (await app.innerText(".pro-in .pi-code b")).trim();
    check("Sign in shows a code to check on the website", /^[A-Z0-9]{4}-[A-Z0-9]{4}$/.test(code), code);
    await app.waitForTimeout(500);
    await app.screenshot({ path: path.join(SHOTS, "app-signin.png") });
    await site.goto(SITE + "/link?code=" + code, { waitUntil: "networkidle" });
    check("the website shows the code and which computer is asking", (await site.innerText("#box")).includes(code));
    await site.screenshot({ path: path.join(SHOTS, "site-link.png") });
    await site.click("#ok"); await site.waitForTimeout(800);
    check("approving it says the app is signed in", (await site.innerText("#box")).includes("The app is signed in"));
    await app.waitForFunction(() => !document.querySelector("#formdlg[open] .pro-in") && S.pro && S.pro.signed_in, null, { timeout: 15000 }).catch(() => {});
    const st = await app.evaluate(() => S.pro);
    check("the app finishes by itself: signed in, on the free plan", st.signed_in && !st.pro && st.email === "asha@example.com", st);

    // ---------------------------------------------------------------- Pro bought (an admin grants it here): Pro turns on in the app
    const grant = await (await b.newContext()).request.post(SITE + "/api/admin/billing/grant", {
      headers: { "Content-Type": "application/json", Origin: SITE, Cookie: `${BN}=${BV}` }, data: { uid: (await (await ctx.request.get(SITE + "/api/auth/me")).json()).user.id, days: 30 } });
    check("an admin gives the account Pro", grant.ok(), grant.status());
    await app.evaluate(async () => { await fetch("/api/pro/refresh", { method: "POST" }); await loadPro(); drawShell(); });
    await app.waitForTimeout(300);
    check("after a refresh the app is on Pro: nothing marked, no free card", !(await app.evaluate(() => document.body.classList.contains("pro-free"))) && !(await app.innerText("#foot")).includes("Go Pro"));
    await app.waitForSelector("#formdlg[open] .pl-welcome", { timeout: 5000 }).catch(() => {});
    const wel = await app.evaluate(() => document.querySelector("#formdlg[open] .pl-welcome")?.innerText || "");
    check("Pro starting opens \"Welcome to Pro\": everything it unlocked", wel.includes("Welcome to Pro") && wel.includes("UNLOCKED") && wel.includes("Live clipping"), wel.slice(0, 200));
    check("on Pro the sidebar says Pro under the name, and the free plan pill and line are gone",
      (await app.innerText(".me .who")).includes("Pro") && (await app.locator("#actions .fp-pill").count()) === 0 && !(await app.innerText("#fpnote").catch(() => "")).includes("free plan"), await app.innerText(".me .who"));
    check("...the PRO badge shows by the logo, and the Home banner is gone", !(await app.evaluate(() => document.querySelector("#sidePro").hidden)) && !(await app.$("#proHero")));
    await app.waitForTimeout(500); await app.screenshot({ path: path.join(SHOTS, "app-welcome.png") });
    await app.keyboard.press("Escape"); await app.waitForTimeout(300);
    check("...and live clipping isn't refused for being Pro any more", (await app.evaluate(async () => (await fetch("/api/live/quick", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" })).status)) !== 402);
    await app.screenshot({ path: path.join(SHOTS, "app-pro.png") });
    await site.goto(SITE + "/pro", { waitUntil: "networkidle" });
    check("the website lists the signed-in computer on the Pro page", (await site.locator("#devs .it").count()) === 1 && (await site.innerText("#mine")).includes("ClipKontrast Pro"));
    await site.screenshot({ path: path.join(SHOTS, "site-pro-mine.png"), fullPage: true });
    // the 3-day thank-you trial is over (3 Dec 2026): an account given it is on the free plan
    const uid = (await (await ctx.request.get(SITE + "/api/auth/me")).json()).user.id;
    await (await b.newContext()).request.post(SITE + "/api/admin/billing/grant", {
      headers: { "Content-Type": "application/json", Origin: SITE, Cookie: `${BN}=${BV}` }, data: { uid, days: 3, note: "3-day thank-you trial" } });
    await site.goto(SITE + "/pro", { waitUntil: "networkidle" });
    const mine = await site.innerText("#mine"), btn = await site.innerText("#buy");
    check("the thank-you trial has ended: an account given it is on the free plan, not Pro", mine.includes("Free plan") && !mine.includes("Pro trial"), mine);
    check("...and can buy Pro", !(await site.locator("#buy").isDisabled()) && btn.includes("Pro"), btn);
    await site.screenshot({ path: path.join(SHOTS, "site-pro-trial.png"), fullPage: true });
    check("no errors on any page", errs.length === 0, errs);
  } catch (e) {
    check("the browser checks ran to the end", false, String(e).slice(0, 600));
  } finally { await b.close(); }
})();
