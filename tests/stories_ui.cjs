// The payout card, its story templates and clippers' stories in a browser:
// node tests/stories_ui.cjs <site> <shots> <cookie name> <clipper cookie> <admin cookie>
const { chromium } = require("playwright");
const fs = require("fs");
const [SITE, OUT, CNAME, CLIP, BOSS] = process.argv.slice(2);
let fails = 0;
const check = (n, ok, got) => { console.log((ok ? "PASS " : "FAIL ") + n + (ok ? "" : "   got " + JSON.stringify(got))); if (!ok) fails++; };
(async () => {
  const b = await chromium.launch(); const errs = [];
  const ctx = async v => { const c = await b.newContext({ viewport: { width: 1360, height: 900 }, acceptDownloads: true }); if (v) await c.addCookies([{ name: CNAME, value: v, url: SITE }]); return c; };
  try {
    const cc = await ctx(CLIP), p = await cc.newPage(); p.on("pageerror", e => errs.push(e.message));
    // a newly earned badge greets them first: close those
    const closeUnlock = async () => { for (let i = 0; i < 8 && await p.$("#unlock"); i++) { await p.click('#unlock [data-ul="close"]').catch(() => {}); await p.waitForTimeout(200); } };
    await p.goto(SITE + "/earn", { waitUntil: "networkidle" });
    await p.waitForSelector("#dash .pc", { timeout: 15000 });
    await p.waitForTimeout(600); await closeUnlock();
    const card = await p.innerText("#dash .pc");
    check("after a payout the clipper sees You earned, with the amount, clips and campaign", /You earned/.test(card) && /₹2,450/.test(card) && /2 clips/.test(card) && /Mizo Plays/.test(card), card.slice(0, 300));
    await p.waitForFunction(() => document.querySelectorAll("#dash .tpls img").length === 3, null, { timeout: 20000 });
    check("three looks to pick from, each drawn as a preview", (await p.$$eval("#dash .tpls button", xs => xs.map(x => x.innerText.trim()))).join(",") === "Payslip,Cover,Pass · no amount");
    check("...Payslip picked first, with a big preview beside it", (await p.getAttribute("#dash .tpls button.on", "data-t")) === "payslip" && !!(await p.$("#dash .pc-big img")));
    await p.locator("#dash .pc").scrollIntoViewIfNeeded(); await p.waitForTimeout(300);
    { const r = await p.locator("#dash .pc").boundingBox(); await p.screenshot({ path: OUT + "/card-receipt.png", clip: { x: r.x - 10, y: r.y - 10, width: r.width + 20, height: r.height + 110 } }); }
    // each look downloads as a 1080x1920 story image
    for (const t of ["payslip", "cover", "pass"]) {
      await p.click(`#dash .tpls [data-t="${t}"]`); await p.waitForTimeout(250);
      const [dl] = await Promise.all([p.waitForEvent("download"), p.click('#dash [data-act="pc-dl"]')]);
      const f = OUT + `/story-${t}.png`; await dl.saveAs(f);
      const buf = fs.readFileSync(f), w = buf.readUInt32BE(16), h = buf.readUInt32BE(20);
      check(`"${t}" downloads as a story image, 1080x1920 PNG`, buf.slice(1, 4).toString() === "PNG" && w === 1080 && h === 1920 && buf.length > 30000, [w, h, buf.length]);
    }
    check("the look picked is remembered", (await p.evaluate(() => localStorage.getItem("ck-pc-tpl"))) === "pass");
    // the story: optional
    check("an optional ask to share a story, saying it's optional", /Got paid\? Tell other clippers/.test(await p.innerText("#dash .sask")) && /optional/i.test(await p.innerText("#dash .sask")));
    await p.click('#dash [data-act="story-open"]'); await p.waitForSelector("#storyForm");
    check("the form says the payout is already sent", /already sent/.test(await p.innerText("#storyForm")));
    await p.fill("#storyForm [name=video_url]", "https://evil.example.com/v"); await p.click("#storyForm .btn.primary"); await p.waitForTimeout(500);
    check("a link that isn't Drive, YouTube or Instagram is refused, plainly", /Google Drive, YouTube or Instagram/.test((await p.locator(".toast").allInnerTexts()).join(" ")));
    await p.fill("#storyForm [name=video_url]", "https://youtube.com/shorts/abcdefghijk");
    await p.fill("#storyForm [name=line]", "My first paid clip took 10 minutes");
    await p.check("#storyForm [name=consent]");
    await p.screenshot({ path: OUT + "/story-form.png" });
    await p.click("#storyForm .btn.primary"); await p.waitForSelector("#storyForm", { state: "detached", timeout: 8000 });
    await p.waitForTimeout(400);
    check("sent: the card shows their story, waiting for a look, with a way to take it down", /We'll watch it soon/.test(await p.innerText("#dash .sask")) && !!(await p.$('#dash [data-act="story-remove"]')));
    // the admin features it
    const bc = await ctx(BOSS), q = await bc.newPage(); q.on("pageerror", e => errs.push(e.message));
    await q.goto(SITE + "/admin/earn/stories", { waitUntil: "networkidle" }); await q.waitForTimeout(600);
    const row = await q.innerText("#view");
    check("the admin sees the story with the clipper, earnings, line and consent", /Asha/.test(row) && /₹2,450/.test(row) && /My first paid clip/.test(row) && /Yes/.test(row), row.slice(0, 300));
    await q.screenshot({ path: OUT + "/admin-stories.png" });
    await q.click('[data-act="sset"][data-s="featured"]'); await q.waitForTimeout(700);
    // the reel editor's card: under the greeting, the money still on the first screen, and closed once is closed for good
    const rc = await ctx(CLIP), n = await rc.newPage(); n.on("pageerror", e => errs.push(e.message));
    await n.goto(SITE + "/", { waitUntil: "networkidle" }); await n.waitForTimeout(1200);
    for (let i = 0; i < 8 && await n.$("#unlock"); i++) { await n.click('#unlock [data-ul="close"]').catch(() => {}); await n.waitForTimeout(200); }
    const at = await n.evaluate(() => { const b = q => document.querySelector(q)?.getBoundingClientRect(); return { news: b("#reelNews")?.top, hi: b(".mh-top")?.bottom, money: b(".mh-c.money")?.bottom, h: innerHeight, plays: [...document.querySelectorAll("#reelNews video")].filter(v => !v.paused).length, tabs: (t => t.offsetWidth - t.clientWidth)(document.querySelector("#dash .tabs")) }; });
    check("a signed-in clipper sees the reel editor under the greeting, with reels playing", at.news >= at.hi && at.plays >= 3, at);
    check("...and their money is still on the first screen", at.money > 0 && at.money <= at.h, at);
    check("the tabs have no scrollbar of their own", at.tabs === 0, at);
    check("the top bar links to it", !!(await n.$('#nav nav .nv-reels[href="/clip-maker"]')));
    await n.click('#reelNews [data-act="reelsx"]'); await n.reload({ waitUntil: "networkidle" }); await n.waitForTimeout(600);
    check("closed once, it stays closed, and the link in the top bar stays", !(await n.$("#reelNews")) && !!(await n.$("#nav nav .nv-reels")));
    await rc.close();
    // the public page shows it
    const vc = await ctx(null), v = await vc.newPage(); v.on("pageerror", e => errs.push(e.message));
    await v.goto(SITE + "/earn", { waitUntil: "networkidle" }); await v.waitForTimeout(800);
    const wall = await v.innerText("#stories").catch(() => "");
    check("featured: everyone sees it on the Earn page, with name, handle and what they earned", (await v.isVisible("#stories")) && /My first paid clip/.test(wall) && /Asha/.test(wall) && /@asha\.clips/.test(wall) && /Earned ₹2,450/.test(wall), wall.slice(0, 300));
    check("...the card opens their video in a new tab", (await v.getAttribute("#stories .rvc", "href")) === "https://youtube.com/shorts/abcdefghijk" && (await v.getAttribute("#stories .rvc", "target")) === "_blank");
    await v.locator("#stories").screenshot({ path: OUT + "/wall.png" });
    // taking it down
    p.on("dialog", d => d.accept());
    await p.reload({ waitUntil: "networkidle" }); await p.waitForSelector('#dash [data-act="story-remove"]'); await p.waitForTimeout(600); await closeUnlock();
    check("the clipper sees it's on the Earn page", /On the Earn page/.test(await p.innerText("#dash .sask")));
    await p.click('#dash [data-act="story-remove"]'); await p.waitForTimeout(900);
    await v.reload({ waitUntil: "networkidle" }); await v.waitForTimeout(800);
    check("taken down by the clipper: gone from the Earn page", !(await v.isVisible("#stories")));
    // hiding the card
    await p.click('#dash [data-act="pc-hide"]'); await p.waitForTimeout(300);
    check("the card can be closed, and stays closed", !(await p.$("#dash .pc")));
    check("no errors on the pages", errs.length === 0, errs);
  } catch (e) { console.log("FAIL the test itself stopped: " + e.message); fails++; }
  finally { await b.close(); }
  process.exit(fails ? 1 : 0);
})();
