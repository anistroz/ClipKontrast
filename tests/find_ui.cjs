// Find Moments in a browser, for test_find_ui.py: node find_ui.cjs <app> <shots folder> <job id>
const { chromium } = require("playwright");
const path = require("path");
const [APP, SHOTS, JID] = process.argv.slice(2);
const check = (name, ok, got) => console.log((ok ? "PASS " : "FAIL ") + name + (ok ? "" : "   got " + JSON.stringify(got)));
(async () => {
  const b = await chromium.launch();
  const errs = [];
  try {
    const p = await b.newPage({ viewport: { width: 1440, height: 950 }, deviceScaleFactor: 2 });
    p.on("pageerror", e => errs.push(e.message));
    await p.goto(APP + "/app", { waitUntil: "networkidle" });
    await p.evaluate(() => fetch("/api/settings", { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ tour_done: true }) }));
    await p.addInitScript(() => { try { localStorage.setItem("ck_pro_launch_seen", "1"); localStorage.setItem("ck_mode", "video"); } catch {} });
    await p.goto(APP + "/app", { waitUntil: "networkidle" });
    await p.waitForTimeout(800);
    await p.keyboard.press("Escape").catch(() => {});

    // ---- the tab
    await p.click('[data-act="cmode"][data-m="link"]');
    const tabs = await p.$$eval(".modes [data-act=addmode]", bs => bs.map(x => x.textContent.trim()));
    check("three ways to clip: Best clips, Find a moment, Clip live", tabs.some(t => t.startsWith("Best clips")) && tabs.some(t => t.startsWith("Find a moment")) && tabs.some(t => t.startsWith("Clip live")), tabs);
    await p.click('.modes [data-m="find"]');
    await p.waitForSelector("#o_find");
    check("Find a moment: the ask box, its quick choices, tries and where it looks", (await p.locator(".fm-chip").count()) === 5 && (await p.locator(".fm-tries button").count()) === 3 && (await p.locator(".fm-how span").count()) === 4);
    check("...the button says Find it", (await p.innerText("#goBtn")).includes("Find it"), await p.innerText("#goBtn"));
    await p.click('.fm-chip[data-v="Clutch wins"]');
    check("a quick choice fills the box and lights up", (await p.inputValue("#o_find")) === "Clutch wins" && (await p.locator(".fm-chip.on").count()) === 1);
    await p.fill("#o_find", "");
    await p.type("#o_find", "mizo doing shark mission");
    check("typing keeps what was typed", (await p.inputValue("#o_find")) === "mizo doing shark mission");
    await p.click("#goBtn");
    await p.waitForTimeout(400);
    check("no video yet: it asks for one first, nothing is sent", (await p.locator(".toast").allInnerTexts()).join(" ").includes("Paste a YouTube"), await p.locator(".toast").allInnerTexts());
    await p.screenshot({ path: path.join(SHOTS, "find-ask.png") });
    // remembered across a redraw (switching tab and back)
    await p.click('.modes [data-m="video"]'); await p.click('.modes [data-m="find"]');
    check("the typed moment is kept when switching tabs", (await p.inputValue("#o_find")) === "mizo doing shark mission");

    // ---- the searched video
    await p.evaluate(() => go("library")); await p.waitForTimeout(900);
    const res = p.locator(".fm-res");
    check("the searched video shows its moments to pick from", (await res.count()) === 1);
    const head = await p.innerText(".fm-head");
    check("...how many match, for the request", head.includes("2 moments match “mizo doing shark mission”"), head);
    check("...what was searched", (await p.innerText(".fm-what")).includes("4,812 chat messages"), await p.innerText(".fm-what"));
    check("...a map of the stream with a pin per moment", (await p.locator(".fm-map i").count()) === 160 && (await p.locator(".fm-pin").count()) === 3 && (await p.locator(".fm-pin.on").count()) === 2);
    const rows = await p.$$eval(".fm-row", rs => rs.map(r => ({ t: r.querySelector(".fm-t").textContent, time: r.querySelector(".fm-time").textContent.trim(), ring: r.querySelector(".fm-ring b")?.textContent, ev: [...r.querySelectorAll(".fm-ev b")].map(x => x.textContent), weak: r.classList.contains("weak"), on: r.querySelector("input")?.checked })));
    check("...each with its times on the stream's clock, how sure, and what shows it", rows[0].time.startsWith("1:40:02 → 1:40:33") && rows[0].ring === "92" && rows[0].ev.join(",") === "SAID,CHAT,CHAPTER,SCREEN", rows[0]);
    check("...the sure ones ticked, the passing mention not ticked and faded", rows[0].on && rows[1].on && !rows[2].on && rows[2].weak, rows.map(r => [r.on, r.weak]));
    check("...a Watch link to that second on YouTube", (await p.getAttribute(".fm-row .fm-watch", "href")).includes("youtu.be/m83xnDJjWws?t=6000"));
    check("...and Make 2 clips", (await p.innerText('[data-act="fmmake"]')).includes("Make 2 clips"));
    await res.screenshot({ path: path.join(SHOTS, "find-results.png") });
    await p.click(".fm-row:nth-child(2) .fm-cb");
    check("unticking one says Make 1 clip", (await p.innerText('[data-act="fmmake"]')).includes("Make 1 clip"), await p.innerText('[data-act="fmmake"]'));
    await p.click(".fm-row:nth-child(1) .fm-cb");
    check("...none ticked: the button can't be pressed", await p.isDisabled('[data-act="fmmake"]'));
    await p.click(".fm-row:nth-child(1) .fm-cb");
    await p.click('[data-act="fmmake"]');
    await p.waitForTimeout(1200);
    const j = await p.evaluate(id => fetch("/api/jobs").then(r => r.json()).then(l => (Array.isArray(l) ? l : l.jobs || []).find(x => x.id === id)), JID);
    check("making it: the clip is queued from that moment", j && j.clips.length === 1 && j.clips[0].moment === "m01" && j.moments[0].clip === j.clips[0].id, j && j.clips);
    await p.waitForTimeout(800);
    check("...the moment now says it's being made, and can't be ticked again", (await p.locator(".fm-row:nth-child(1) .fm-made").count()) === 1 && (await p.locator(".fm-row:nth-child(1) input").count()) === 0);
    await p.fill(`#fmq-${JID}`, "ab"); await p.click('[data-act="fmrefine"]'); await p.waitForTimeout(300);
    check("looking again with too few words asks for more", (await p.locator(".toast").allInnerTexts()).join(" ").includes("a little more"));
    await res.screenshot({ path: path.join(SHOTS, "find-made.png") });
    check("no errors on the page", errs.length === 0, errs);
  } catch (e) {
    console.log("FAIL the test itself stopped: " + e.message);
  } finally {
    await b.close();
  }
})();
