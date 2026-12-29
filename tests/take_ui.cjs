// Add your take in a browser with a pretend camera, for test_take_ui.py: node take_ui.cjs <app url> <screenshots folder> <video id>
const { chromium } = require("playwright");
const [, , BASE, OUT, JID] = process.argv;
let fails = 0;
const check = (n, ok, got) => { console.log((ok ? "PASS " : "FAIL ") + n + (ok ? "" : "   got " + JSON.stringify(got))); if (!ok) fails++; };
(async () => {
  const b = await chromium.launch({ args: ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"] });
  const errs = [], page = async (o = {}) => { const c = await b.newContext({ viewport: { width: 1440, height: 900 }, ...o }), p = await c.newPage(); p.on("pageerror", e => errs.push(e.message)); p.on("console", m => { if (m.type() === "error" && /Content Security|Permissions/.test(m.text())) errs.push(m.text()); }); return p; };
  const p = await page();
  await p.goto(BASE + "/app"); await p.evaluate(() => fetch("/api/settings", { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ tour_done: true }) }));
  const open = async p => { await p.goto(BASE + "/app"); await p.waitForFunction(() => window.S && S.jobs?.length || typeof S !== "undefined" && S.jobs.length); await p.waitForTimeout(900); await p.evaluate(() => { document.querySelectorAll("dialog[open]").forEach(d => d.close()); go("studio"); }); await p.click("#stGrid .tkadd"); await p.waitForSelector(".tkq button, .chk li:nth-child(2)"); };
  const take = p => p.evaluate(() => S.jobs[0].clips[0].take), done = p => p.waitForFunction(() => document.querySelector(".chk") && S.jobs[0].clips[0].take?.state === "done", null, { timeout: 60000 });
  await open(p);
  check("the window opens on You on top, before the clip, with three questions", await p.$eval('[data-act=tkhow][aria-pressed=true]', x => x.dataset.v) === "top" && await p.$eval('[data-act=tkwhen][aria-pressed=true]', x => x.dataset.v) === "before" && (await p.$$(".tkq button")).length === 3);
  await p.click("[data-act=tkhow][data-v=voice]");
  check("choosing another way changes the picture beside it", !!(await p.$(".tkp .tkpic.voice .tkbars")) && await p.$eval('[data-act=tkhow][data-v=voice]', x => x === document.activeElement));
  await p.click("[data-act=tkhow][data-v=top]"); await p.screenshot({ path: OUT + "/take-pick.png" });

  // recording
  await p.click("[data-act=tkrec]"); await p.waitForSelector("[data-act=tkstop]", { timeout: 15000 }); await p.waitForTimeout(700);
  check("the camera is shown where the viewer will see it", await p.$eval(".tkpic.top .tkme video", v => v.videoWidth > 0 && !v.paused));
  await p.click('[data-act=tkrec]'); await p.waitForSelector(".cnt"); await p.waitForSelector("[data-act=tkstop]", { timeout: 15000 }); await p.waitForTimeout(2200);
  check("starting over starts the clock again", /^0:0[12]$/.test(await p.textContent("#tkt")), await p.textContent("#tkt"));
  await p.keyboard.press("Escape"); check("Escape doesn't throw a recording away", await p.$eval("#takedlg", d => d.open));
  await p.evaluate(() => { window.st = TK.stream; }); await p.click("[data-act=tkstop]"); await p.waitForSelector("[data-act=tkuse]");
  check("the camera is off as soon as it stops", await p.evaluate(() => window.st.getTracks().every(t => t.readyState === "ended")));
  await p.click("[data-act=tkuse]"); await done(p); await p.waitForSelector(".chk li:nth-child(3)");
  let t = await take(p);
  check("the recording is on the clip", t.open.video && t.open.secs >= 1 && /clip01-take/.test(await p.$eval(".tkp video", v => v.src)), t);
  check("nobody credited is said, with who to add", /RedKart/.test(await p.textContent(".chk")) && !!(await p.$("[data-act=tktag]")));
  check("Download gives the new version", /clip01-take/.test(await p.$eval(".tkf a", a => a.getAttribute("href"))));
  await p.screenshot({ path: OUT + "/take-ready.png" });

  // changed, from the phone, taken off
  await p.click("[data-act=tkchange]"); check("Save waits for a change", await p.$eval("[data-act=tksave]", x => x.disabled));
  await p.click("[data-act=tkwhen][data-v=over]"); await p.click("[data-act=tksave]"); await p.waitForTimeout(400); await done(p); t = await take(p);
  check("another moment, without recording again", t.when === "over" && Math.abs(t.total - 5) < .2, t);
  await p.click("[data-act=tklast]"); const [fc] = await Promise.all([p.waitForEvent("filechooser"), p.click("[data-act=tkfile]")]);
  await fc.setFiles(process.env.CK_PHONE); await p.waitForSelector("[data-act=tkuse]"); await p.click("[data-act=tkuse]"); await p.waitForTimeout(400); await done(p); t = await take(p);
  check("a video from the phone is the last word", t.last?.video && t.total > 6, t);
  await p.click("[data-act=tkpost]"); await p.waitForTimeout(300);
  check("Post opens the clip where it is posted", await p.$eval("#clipdlg", d => d.open) && !(await p.$eval("#takedlg", d => d.open)) && /Your take is on it/.test(await p.textContent("#clipdlg")));
  await p.click('#clipdlg [data-act=take]'); await p.waitForSelector(".chk"); await p.click("[data-act=tkremove]"); await p.click("#formdlg[open] button:has-text('Take it off')"); await p.waitForSelector("[data-act=tkhow]");
  check("taken off: the clip is as it was", await p.evaluate(() => { const c = S.jobs[0].clips[0]; return c.file === "clip01.mp4" && !c.take && !c.plain; }));
  await p.click("[data-act=tkclose]"); check("the button on the clip says Add your take again", /Add your take/.test(await p.textContent("#stGrid .tkadd")));

  // no camera, a phone, dark
  const q = await page({ viewport: { width: 390, height: 844 }, colorScheme: "dark" });
  await q.addInitScript(() => { localStorage.setItem("ck_look", "dark"); navigator.mediaDevices.getUserMedia = () => Promise.reject(new DOMException("no", "NotAllowedError")); });
  await open(q); await q.evaluate(() => document.documentElement.classList.add("dark")); await q.waitForTimeout(700); await q.screenshot({ path: OUT + "/take-phone.png" });
  check("on a phone nothing sticks out sideways", await q.evaluate(() => { const g = document.querySelector(".tkg"); return g.scrollWidth <= g.clientWidth + 1; }));
  await q.click("[data-act=tkrec]"); await q.waitForFunction(() => /is blocked/.test(document.body.innerText));
  check("a blocked camera says where to allow it, and goes back to the choices", !!(await q.$("[data-act=tkhow]")));
  check("no errors on the page", !errs.length, errs);
  await b.close(); process.exit(fails ? 1 : 0);
})().catch(e => { console.log("FAIL " + e.message); process.exit(1); });
