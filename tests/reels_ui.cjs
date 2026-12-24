// Reels in a browser, for test_reels_ui.py: node reels_ui.cjs <app url> <screenshots folder> <waiting reel> <finished reel>
const { chromium } = require("playwright");
const [, , BASE, OUT, WAIT, DONE] = process.argv;
let fails = 0;
const check = (n, ok, got) => { console.log((ok ? "PASS " : "FAIL ") + n + (ok ? "" : "   got " + JSON.stringify(got))); if (!ok) fails++; };
const PIC = Buffer.from("/9j/4AAQSkZJRgABAQEASABIAAD/2wBDAAMCAgICAgMCAgIDAwMDBAYEBAQEBAgGBgUGCQgKCgkICQkKDA8MCgsOCwkJDRENDg8QEBEQCgwSExIQEw8QEBD/yQALCAABAAEBAREA/8wABgAQEAX/2gAIAQEAAD8A0s8g/9k=", "base64");
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
  const errs = []; p.on("pageerror", e => errs.push(e.message)); p.on("console", m => { if (m.type() === "error" && /Content Security/.test(m.text())) errs.push(m.text()); });
  const asked = [], made = [];
  await p.route("**/preview", r => { asked.push(r.request().postDataJSON()); r.fulfill({ status: 200, contentType: "image/jpeg", body: PIC }); });
  await p.route("**/make", r => { made.push(r.request().postDataJSON()); r.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ id: DONE, status: "ready" }) }); });
  await p.goto(BASE + "/app"); await p.evaluate(() => fetch("/api/settings", { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ tour_done: true }) }));

  await p.goto(BASE + "/app"); await p.waitForSelector("#carry .rtile");
  check("Create shows the raw video box, your reels and the styles", !!(await p.$("#rawDrop")) && (await p.$$("#carry .rtile")).length === 2 && (await p.$$("#stylesRow .rtile")).length === 6);
  await p.goto(BASE + "/app/reels"); await p.waitForSelector("#reelspage .rtile");
  check("My videos has Reels, Clips and Full videos", JSON.stringify(await p.$$eval("#utabs .tabbtn", x => x.map(e => e.dataset.v))) === '["reels","studio","library"]');
  await p.goto(BASE + "/app/styles"); await p.waitForSelector("#stylespage .rtile");
  check("Styles shows all twelve, each with its own cover", await p.$$eval("#stylespage .rtile img", x => new Set(x.map(i => i.src)).size) === 12);
  check("...and every cover is there", await p.evaluate(() => Promise.all([...document.querySelectorAll("#stylespage img")].map(i => fetch(i.src).then(r => r.ok))).then(a => a.every(Boolean))));
  await p.click('[data-act="lookadd"]');
  check("copying a look asks for the AI key first, with where to get it", await p.$eval("#formdlg", d => d.open && /aistudio/.test(d.innerHTML)));
  await p.keyboard.press("Escape");

  // the swipe
  await p.goto(BASE + "/app/reels/" + WAIT); await p.waitForSelector("#rmake");
  check("a prepared video opens on the swipe, with the way to copy a look first", await p.$$eval("#wheel .rcard", x => x.length) === 13);
  const first = await p.textContent("#rnm"); await p.click("#rnext"); const second = await p.textContent("#rnm"); await p.keyboard.press("ArrowLeft");
  check("the arrows, on the page and the keyboard, turn it", first !== second && await p.textContent("#rnm") === first, [first, second]);
  await p.screenshot({ path: OUT + "/reels-swipe.png" });
  await p.click("#rmake"); await p.waitForSelector("#formdlg[open] #keys");
  check("without a key, Make this reel explains it once and lets you skip", true);
  await p.click("#keys"); await p.waitForTimeout(400);
  check("...skipping makes the reel in that style", made.length === 1 && made[0].style === "spiral", made);

  // the editor
  await p.goto(BASE + "/app/reels/" + DONE); await p.waitForSelector("#rebd .rwords");
  check("a finished reel opens in the editor, playing, with Download and Post", !!(await p.$("#revid")) && /Download/.test(await p.textContent("#reActs")) && /Post/.test(await p.textContent("#reActs")));
  await p.click(".redl summary"); check("Download offers the reel and its parts for Premiere or DaVinci", JSON.stringify(await p.$$eval(".redl a", x => x.map(a => a.getAttribute("href").split("/").pop().split("?")[0]))) === '["reel.mp4","project"]', await p.$$eval(".redl a", x => x.map(a => a.href)));
  await p.click("#reTitle");
  const before = await p.$$eval(".rwords [aria-pressed=true]", x => x.length);
  await p.click(".rwords [aria-pressed=false]"); await p.waitForFunction(() => document.querySelector("#refr img")?.src.startsWith("data:"), null, { timeout: 5000 }).catch(() => {});
  check("clicking a word makes it big and draws that shot", asked.length === 1 && asked[0].shot === 0 && await p.$$eval(".rwords [aria-pressed=true]", x => x.length) === before + 1, asked.length);
  check("...the picture shows (the page's own rules allow it)", await p.$eval("#refr img", i => i.src.startsWith("data:image/jpeg")));
  check("...and the button says Update the reel", /Update the reel/.test(await p.textContent("#reActs")));
  // words cut out of the reel, and put back
  const len = () => p.evaluate(() => ED.e.shots.reduce((a, s) => a + s.src.reduce((t, [x, y]) => t + y - x, 0), 0)), whole = await len();
  await p.click('[data-act="rcutw"]'); await p.click(".rwords button >> nth=1"); await p.waitForSelector(".rwords .gone");
  check("Cut words: a click takes a word out, with its picture and sound", await len() < whole && await p.$$eval(".rwords .gone", x => x.length) === 1, [whole, await len()]);
  await p.click('[data-t="cuts"]'); await p.click('[data-act="rputback"]'); await p.waitForFunction(() => !ED.e.skip); check("...and Cuts lists what is out, with Put back", await p.$$eval(".rgone", x => x.length) === 0);
  await p.click('[data-t="words"]');
  // said in plain words
  await p.fill("#reaskin", "make it red"); await p.click("#reaskgo"); await p.waitForSelector("#formdlg[open] #keys");
  check("saying what to change asks for the AI key first", true); await p.keyboard.press("Escape");
  await p.route("**/ask", r => { const d = r.request().postDataJSON(); r.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ edit: { ...d.edit, color: "#ff0000" }, style: d.style, say: "The big words are red.", done: 1, left: 0 }) }); });
  const steps0 = await p.evaluate(() => { S.status.ai = { ...(S.status.ai || {}), ready: true }; return ED.hist.length; });
  await p.click("#reaskgo"); await p.waitForFunction(() => ED.e.color === "#ff0000"); check("...with a key it is done, said in a line, and one step to undo", await p.textContent("#resay") === "The big words are red." && await p.evaluate(() => ED.hist.length) === steps0 + 1);
  await p.click("#reUndo"); await p.evaluate(() => { S.status.ai.ready = false; });
  await p.click('[data-act="rspell"]'); await p.fill(".rwords input >> nth=0", "Under"); await p.press(".rwords input >> nth=0", "Tab"); await p.click('[data-act="rspell"]');
  check("a spelling is fixed on the reel", await p.$eval(".rwords button", e => e.textContent) === "Under");
  await p.click('[data-t="look"]'); await p.click('[data-x="#FF3B30"]'); await p.click('[data-k="font"][data-x="tall"]'); await p.click('.rstrip [data-s="wine"]'); await p.waitForTimeout(500);
  const last = asked[asked.length - 1];
  check("colour, font and style are all in the next picture", last.style === "wine" && last.edit.color === "#FF3B30" && last.edit.font === "tall", last);
  await p.click('[data-t="cuts"]'); const n = await p.$$eval(".rlane.shots button", x => x.length);
  await p.click('[data-act="rsplit"]'); const n2 = await p.$$eval(".rlane.shots button", x => x.length); await p.click('[data-act="rjoin"]'); const n3 = await p.$$eval(".rlane.shots button", x => x.length); await p.click('[data-act="rcut"]');
  check("a shot can be split, joined and removed", n2 === n + 1 && n3 === n && await p.$$eval(".rlane.shots button", x => x.length) === n - 1, [n, n2, n3]);
  await p.click('[data-t="sound"]'); await p.click('[data-k="bed"][data-x="none"]'); await p.click('[data-act="rtgl"][data-k="clean"]');
  check("music and voice clean-up can be turned off", await p.evaluate(() => ED.e.sound.bed === "none" && ED.e.sound.clean === false));
  await p.screenshot({ path: OUT + "/reels-editor.png" });
  await p.waitForTimeout(1000);                                       // saved by itself
  const saved = await p.evaluate(id => fetch("/api/reels/" + id).then(r => r.json()), DONE);
  check("changes are kept by themselves, checked by the server", saved.style === "wine" && saved.edit.color === "#ff3b30" && saved.edit.fix["0"] === "Under" && saved.edited, [saved.style, saved.edit.color, saved.edit.fix]);
  const steps = await p.evaluate(() => ED.hist.length); for (let i = 0; i < steps; i++) await p.click("#reUndo");
  check("Undo goes all the way back", await p.evaluate(() => JSON.stringify(ED.e) === ED.base && ED.style === "billboard"));
  await p.keyboard.press("Control+Shift+Z"); check("...and Redo comes forward", await p.evaluate(() => JSON.stringify(ED.e) !== ED.base));
  const bad = await p.evaluate(id => fetch("/api/reels/" + id, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ edit: { shots: [{ from: 0, to: 99999, src: [[0, 5]] }] } }) }).then(r => r.status), DONE);
  check("an edit that isn't valid is refused by the server", bad === 400, bad);
  check("another site can't change a reel", await p.request.post(BASE + "/api/reels/" + DONE, { headers: { Origin: "https://evil.example" }, data: { title: "x" } }).then(r => r.status()) === 403);

  // watching it work
  let live = { status: "preparing", stage: "", progress: 30, looks: [], wave: Array.from({ length: 140 }, (_, i) => i % 100), frames: 300, steps: { face: { done: false, secs: 3 }, hear: { done: true, secs: 2 } }, facing: 40, words: [["so", 0, .2], ["today", .2, .5], ["so", 1, 1.2], ["today", 1.2, 1.5], ["money", 1.5, 2]], shots: 2 };
  await p.route("**/live", r => r.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(live) }));
  await p.goto(BASE + "/app/reels/" + DONE); await p.waitForSelector("#rebd .rwords");
  await p.evaluate(() => { const r = reelOf(RV.id); r.status = "preparing"; drawReel(); }); await p.waitForSelector("#lvtext span");
  check("while it works: the steps, the voice and the words as they are heard", await p.$$eval("#lvtext span", x => x.map(e => e.textContent).join(" ")) === "so today so today money" && await p.$eval("#lvwave path", x => x.getAttribute("d").split("M").length) === 141 && /40%/.test(await p.textContent("#lvs")) && await p.$$eval("#lvs .ok", x => x.length) === 1);
  live = { ...live, steps: { ...live.steps, face: { done: true, secs: 9 }, think: { done: true, secs: 4 } }, big: [[4, 4]], skip: [[0, 1]], fix: {}, secs: 5 };
  await p.waitForSelector("#lvtext .big"); check("...then what the AI chose, and the line said twice crossed out", await p.$$eval("#lvtext .cut", x => x.length) === 2 && await p.$eval("#lvtext .big", e => e.textContent) === "money" && /10 seconds of video, 5 seconds of reel/.test(await p.textContent("#rwp")), await p.textContent("#rwp"));
  live = { ...live, status: "making", cutting: 50, steps: { cut: { done: true, secs: 9 }, draw: { done: false, secs: 5 } }, left: 42, pic: null, draw: { 0: { secs: 1, of: 30, n: 30, key: "a" }, 1: { secs: 2, of: 60, n: 15, key: "b" } } };
  await p.waitForSelector(".lvshots"); check("...then the shots filling in, with the time left", await p.$$eval(".lvshots i", x => x.map(e => e.style.width).join()) === "100%,25%" && /About 45 seconds left/.test(await p.textContent("#rwp")) && /45 of 90 frames/.test(await p.textContent("#lvs")), await p.textContent("#rwp"));
  await p.unroute("**/live");

  // deleting asks first
  await p.goto(BASE + "/app/reels"); await p.click("#reelspage .rtile .icon-btn >> nth=0"); await p.waitForSelector("#formdlg[open]"); await p.click('#formdlg button[value="yes"]');
  await p.waitForFunction(() => document.querySelectorAll("#reelspage .rtile").length === 1, null, { timeout: 5000 }).catch(() => {});
  check("deleting asks first, then the reel is gone", (await p.$$("#reelspage .rtile")).length === 1);

  // phones
  const m = await b.newPage({ viewport: { width: 390, height: 844 } }); m.on("pageerror", e => errs.push(e.message));
  for (const [n, u] of [["Create", "/app"], ["My reels", "/app/reels"], ["Styles", "/app/styles"], ["the swipe", "/app/reels/" + WAIT]]) {
    await m.goto(BASE + u); await m.waitForTimeout(900); const o = await m.evaluate(() => [document.documentElement.scrollWidth - innerWidth, document.querySelector("#main").scrollWidth - document.querySelector("#main").clientWidth]);
    check(`${n} fits a phone`, o[0] <= 0 && o[1] <= 1, o);
  }
  check("no script errors on any page", !errs.length, errs);
  await b.close(); process.exit(fails ? 1 : 0);
})().catch(e => { console.log("FAIL the reels test stopped   " + e.message.split("\n")[0]); process.exit(1); });
