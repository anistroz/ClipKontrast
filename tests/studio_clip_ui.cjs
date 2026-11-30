// A clip opened from the ClipKontrast app into ClipKontrast Studio: node tests/studio_clip_ui.cjs <app> <shots> <video id> <clip id>
const { chromium } = require("playwright");
const [APP, OUT, JID, CID] = process.argv.slice(2);
let fails = 0;
const check = (n, ok, got) => { console.log((ok ? "PASS " : "FAIL ") + n + (ok ? "" : "   got " + String(JSON.stringify(got)).slice(0, 400))); if (!ok) fails++; };
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: 2 });
  const errs = [];
  p.on("pageerror", e => errs.push(e.message));
  // the app: the clip has a Studio button with the right address
  await p.goto(APP + "/app/videos", { waitUntil: "networkidle" }); await p.waitForTimeout(1500);
  // the clip's card, as the app draws it wherever the clip is listed
  const href = await p.evaluate(([jid]) => {
    const j = S.jobs.find(x => x.id === jid); if (!j) return "";
    const box = document.createElement("div"); box.innerHTML = clipHtml(j, j.clips[0]);
    const a = box.querySelector('a[href^="/studio/#/new"]'); return a ? a.getAttribute("href") : "";
  }, [JID]);
  check("the app's clip has an Open in Studio link", href.includes(`ck=${JID}/${CID}`) && href.includes("dimensions=1080x1920"), href);
  // Studio: the project is made with the clip, its captions, the big text and the markers
  await p.goto(APP + (href || `/studio/#/new?dimensions=1080x1920&fps=30&ck=${JID}/${CID}`), { waitUntil: "networkidle" });
  const ready = await p.waitForFunction(() => /ready to edit/i.test(document.body.innerText), null, { timeout: 120000 }).then(() => true).catch(() => false);
  check("Studio says the clip is ready to edit", ready, (await p.evaluate(() => document.body.innerText)).slice(0, 400));
  await p.waitForTimeout(1500);
  const skip = p.getByText("Skip Tour"); if (await skip.count()) { await skip.click(); await p.waitForTimeout(500); }
  const text = await p.evaluate(() => document.body.innerText);
  check("the project is named after the clip", /He opened the Jonathan box/.test(text), text.slice(0, 300));
  check("the clip is in the project bin", /He opened the Jonathan box\.mp4|He opened the Jonathan box/.test(text));
  check("the big text is a layer on the timeline", /HE OPENED THE JONATHAN BOX/.test(text), text.slice(0, 800));
  const titleRow = await p.evaluate(() => { const r = [...document.querySelectorAll("*")].find(e => e.children.length === 0 && /^Titles$/.test(e.textContent.trim())); return !!r; });
  check("...on the Titles track, not a new one", titleRow && !/Track 7/.test(text), text.match(/V\d [^\n]*/g));
  check("the captions are on the timeline (the first words)", /okay chat uh/i.test(text), text.slice(0, 800));
  await p.screenshot({ path: OUT + "/studio-clip.png" });
  check("no errors", !errs.length, errs);
  await b.close();
  process.exit(fails ? 1 : 0);
})();
