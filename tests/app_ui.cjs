// The app's pages in a real browser, on a server seeded by tests/editor_seed.py:
//   node tests/app_ui.cjs <base url> <screenshot folder> <folder with library files>
// Home (quick picks, More options, Ready to edit, the cards), the Editor page, the Library page (add, hear,
// delete) and Hype Edit all, which edits a clip without opening it and makes it again.
const { chromium } = require("playwright");
const BASE = process.argv[2] || "http://127.0.0.1:8823", OUT = (process.argv[3] || "/tmp") + "/", LIB = process.argv[4] || "";
let fails = 0;
const check = (n, ok, got) => { console.log((ok ? "PASS " : "FAIL ") + n + (ok ? "" : "   got " + JSON.stringify(got))); if (!ok) fails++; };
// the words on the screen that are hard to read on what is behind them (a picture behind them isn't counted)
const faint = ()=>{const cv=document.createElement('canvas').getContext('2d',{willReadFrequently:true});const px=c=>{cv.clearRect(0,0,1,1);cv.fillStyle=c;cv.fillRect(0,0,1,1);const d=cv.getImageData(0,0,1,1).data;return [d[0],d[1],d[2],d[3]/255]};const L=c=>{const f=c.slice(0,3).map(v=>{v/=255;return v<=.03928?v/12.92:((v+.055)/1.055)**2.4});return .2126*f[0]+.7152*f[1]+.0722*f[2]};const over=(a,b)=>[0,1,2].map(i=>a[i]*a[3]+b[i]*(1-a[3])).concat(1);const out={};const w=document.createTreeWalker(document.body,4);const top=[...document.querySelectorAll('dialog[open]')].pop();while(w.nextNode()){const t=w.currentNode.textContent.trim(),e=w.currentNode.parentElement;if(!t||!e||(top&&!top.contains(e)))continue;const r=e.getBoundingClientRect();if(!r.width||!r.height||r.bottom<0||r.top>innerHeight||e.closest('script,style,[hidden]'))continue;const cs=getComputedStyle(e);if(cs.visibility==='hidden'||+cs.opacity<.2)continue;let layers=[],img=false,n=e;while(n){const c=getComputedStyle(n);if(c.backgroundImage!=='none')img=true;const b=px(c.backgroundColor);if(b[3]>0)layers.push(b);if(b[3]>=.99)break;n=n.parentElement}if(img)continue;let bg=[255,255,255,1];for(const l of layers.reverse())bg=over(l,bg);const fg=over(px(cs.color),bg);const a=L(fg),b=L(bg),k=(Math.max(a,b)+.05)/(Math.min(a,b)+.05);if(k<4&&!e.closest('button:disabled,[aria-disabled=true]'))out[(e.className&&e.className.toString().slice(0,24)||e.tagName)+'<'+(e.parentElement.className||'').toString().slice(0,18)+'|'+t.slice(0,22)]=+k.toFixed(1)}return out};
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
  const errs = []; p.on("pageerror", e => errs.push(e.message));
  await p.goto(BASE + "/app", { waitUntil: "networkidle" });
  await p.evaluate(() => fetch("/api/settings", {method: "PUT", headers: {"Content-Type": "application/json"}, body: JSON.stringify({tour_done: true})}));
  await p.reload({ waitUntil: "networkidle" }); await p.waitForTimeout(800);

  // Create: a raw video first, then clips from a long video, then live
  check("Create opens on the raw video, with the link box put away", await p.$eval("#rawBox", e => !e.hidden) && await p.$eval("#add", e => e.hidden) && !!(await p.$("#rawDrop")));
  await p.click('[data-act="cmode"][data-m="link"]');
  check("Clips from a long video opens with the link box, its Make clips button and the quick picks", !!(await p.$("#url")) && !!(await p.$(".composer-input #goBtn")) && (await p.$$("#quick [data-act=quick]")).length >= 4);
  check("...More options is closed: the full style and layout pickers are tucked away", await p.$eval("#hmore", e => e.hidden));
  await p.click('#quick [data-k="o_style"][data-v="hype"]');
  check("a quick caption pick sets the caption style Make clips uses", await p.$eval("#o_style", e => e.value) === "hype");
  await p.click('#quick [data-k="o_layout"][data-v="split"]');
  check("a quick layout pick sets the layout", await p.$eval("#o_layout", e => e.value) === "split");
  await p.click('[data-act="moreopts"]');
  check("More options opens the full pickers", !(await p.$eval("#hmore", e => e.hidden)));
  await p.click('#hmore [data-seg="o_layout"][data-v="gameplay"]');
  check("...a pick there shows in the quick picks too", await p.$eval('#quick [data-k="o_layout"][aria-pressed="true"]', e => e.dataset.v) === "gameplay");
  await p.click('#hmore [data-seg="o_style"][data-v="bounce"]');
  check("...and the caption pick too", await p.$eval('#quick [data-k="o_style"][aria-pressed="true"]', e => e.dataset.v) === "bounce");
  check("...and the job options read them", await p.evaluate(() => { const o = jobOptions(); return o.style === "bounce" && o.layout === "gameplay"; }));
  await p.click('[data-act="moreopts"]');
  check("Ready to edit shows the made clips with an Edit button", (await p.$$("#readyRow .rc .go")).length >= 1);
  // the redesign: Hype Edit sits in the Recent clips header, the Library and Live clipping in the sidebar
  check("Hype Edit, your library and live clipping are one click from Home",
    !!(await p.$('#readyRow [data-act="hypeall"]')) && !!(await p.$('#nav [data-v="assets"]')) && !!(await p.$('[data-act="cmode"][data-m="live"]')));
  await p.click('[data-act="cmode"][data-m="live"]');
  check("the Live stream tab swaps in the channel box with Start live clipping", !!(await p.$("#liveurl")) && !!(await p.$(".composer-input #liveGo")));
  await p.click('[data-act="cmode"][data-m="link"]');
  await p.screenshot({ path: OUT + "app-home.png" });

  // the sidebar
  check("the sidebar has Create, My videos, Styles, Library, Studio and Earn", await p.evaluate(() => ["Create", "My videos", "Styles", "Library", "Studio", "Earn"].every(t => [...document.querySelectorAll("#nav .label")].some(l => l.textContent === t))));

  // the Library
  await p.click('#nav [data-v="assets"]'); await p.waitForTimeout(400);
  check("the Library page opens at /app/library", new URL(p.url()).pathname === "/app/library" && !!(await p.$("#libDrop")));
  if (LIB) {
    await p.setInputFiles("#libfile", ["font.ttf", "boing.wav", "meme.png", "reaction.mp4"].map(f => LIB + "/" + f));
    await p.waitForFunction(() => (S.lib || []).length >= 4, null, { timeout: 120000 });
    await p.waitForTimeout(600);
    check("files added on the Library page: a font, a sound, a picture and a video", (await p.$$("#libGrid .li")).length === 4, (await p.$$("#libGrid .li")).length);
    check("...the sidebar counts them", (await p.$eval('#nav [data-v="assets"] .count', e => e.textContent)) === "4");
    await p.click('[data-act="libf"][data-v="sound"]');
    check("the Sounds filter shows only the sound", (await p.$$("#libGrid .li")).length === 1);
    await p.click("#libGrid [data-act=libplay]"); await p.waitForTimeout(300);
    check("...which plays", await p.$eval("#libGrid [data-act=libplay]", e => e.textContent) !== "▶");
    await p.click("#libGrid [data-act=libplay]");
    await p.click('[data-act="libf"][data-v="all"]');
    await p.screenshot({ path: OUT + "app-library.png" });
    const pic = await p.evaluate(() => S.lib.find(i => i.kind === "media" && i.type === "image").id);
    await p.click(`#libGrid [data-act=libdel][data-id="${pic}"]`);
    await p.waitForSelector("#formdlg[open]");
    await p.click('#formdlg button[value="yes"]');
    await p.waitForFunction(() => document.querySelectorAll("#libGrid .li").length === 3, null, { timeout: 10000 }).catch(() => {});
    check("deleting a library item takes it out", (await p.$$("#libGrid .li")).length === 3,
      {n: (await p.$$("#libGrid .li")).length, lib: await p.evaluate(() => S.lib.length), toast: await p.$eval("#toasts", e => e.textContent)});
  }

  // the Editor page
  await p.click('#nav [title^="Your reels"]'); await p.waitForTimeout(300);
  await p.click('#utabs [data-v="studio"]'); await p.waitForTimeout(400);
  check("the Editor page opens at /app/editor with every clip", new URL(p.url()).pathname === "/app/editor" && (await p.$$("#stGrid .rc")).length >= 1);
  await p.fill("#stQ", "zzzz-nothing");
  check("...searching for nothing shows none", (await p.$$("#stGrid .rc")).length === 0);
  await p.fill("#stQ", "");
  await p.click('[data-act="stf"][data-v="edited"]');
  const editedBefore = (await p.$$("#stGrid .rc")).length;
  await p.click('[data-act="stf"][data-v="all"]');
  await p.screenshot({ path: OUT + "app-editor-page.png" });
  await p.click("#stGrid .rc-th");
  await p.waitForSelector("#clipdlg[open] .dlg-edit", { timeout: 10000 });
  check("clicking a clip opens its window (watch it, title, description), with Open in the editor", !(await p.$("#ed")) && !!(await p.$("#clipdlg[open] video")));
  check("...whose first choice is Edit in ClipKontrast Studio, with this clip",
    /^\/studio\/#\/new\?.*ck=[^&]+\/clip01/.test(await p.$eval("#clipdlg a.dlg-edit", e => e.getAttribute("href"))));
  await p.click('#clipdlg button.dlg-edit[data-act="editclip"]');
  await p.waitForFunction(() => window.CKEditor && CKEditor.state() && CKEditor.state().ready, null, { timeout: 90000 });
  check("...and Quick edit opens the full editor, as before", !!(await p.$("#ed")) && !(await p.$("#clipdlg[open]")));
  await p.keyboard.press("Escape"); await p.waitForTimeout(300);
  check("Edit on a clip card opens it in ClipKontrast Studio",
    /^\/studio\/#\/new\?/.test(await p.$eval("#stGrid .rc .go", e => e.getAttribute("href"))));

  // Hype Edit all
  const todo = await p.evaluate(() => notEdited().length);
  if (todo) {
    const v0 = await p.evaluate(() => notEdited().map(([j, c]) => c.version || 0));
    await p.click('#actions [data-act="hypeall"]');
    await p.click('#formdlg button[value="yes"]');
    // the clips are edited one after another, then made again
    await p.waitForFunction(n => !S.hypeRun && (S.hypeErr || readyClips().filter(([, c]) => c.edit).length >= n), todo, { timeout: 180000 }).catch(() => {});
    await p.waitForFunction(() => readyClips().every(([, c]) => c.status === "done" || c.status === "error"), null, { timeout: 300000 });
    const after = await p.evaluate(() => ({hypeErr: S.hypeErr, clips: readyClips().map(([, c]) => ({v: c.version || 0, edit: c.edit, st: c.status, err: c.error}))}));
    check("Hype Edit all puts a hype edit on the clips and makes them again", after.clips.filter(c => c.edit && c.edit.punch && c.edit.punch.length).length >= 1 && after.clips.some(c => c.v > Math.min(...v0)), after);
    await p.click('[data-act="stf"][data-v="edited"]');
    check("...and they show as edited", (await p.$$("#stGrid .rc")).length > editedBefore);
  }
  // Theme: light to begin with; the menu and Settings change it at once, it is remembered, and every word can be read in both
  const dark = () => p.evaluate(() => document.documentElement.classList.contains("dark"));
  check("the app starts in the light theme", !(await dark()));
  await p.click('[data-act="acctmenu"]'); await p.click('#acctpop [data-act="look"]');
  check("Dark theme in the menu turns it dark", await dark());
  await p.reload({ waitUntil: "networkidle" });
  check("...and it stays dark when the app is opened again", await dark());
  const hard = {};
  for (const th of ["dark", "light"]) for (const v of ["/app", "/app/videos", "/app/campaigns", "/app/usage", "/app/settings/theme", "/app/settings/apps", "/app/settings/storage"]) {
    await p.goto(BASE + v, { waitUntil: "networkidle" }); await p.evaluate(t => ckLook(t), th); await p.waitForTimeout(500);
    const got = await p.evaluate(faint); if (Object.keys(got).length) hard[th + " " + v] = got;
  }
  check("every word on every page can be read in both themes (contrast 4 or more)", !Object.keys(hard).length, hard);
  await p.goto(BASE + "/app/settings/theme", { waitUntil: "networkidle" }); await p.waitForSelector(".lookpick");
  await p.click('.lookpick [data-v="auto"]'); await p.emulateMedia({ colorScheme: "dark" }); await p.waitForTimeout(200); const d1 = await dark();
  await p.emulateMedia({ colorScheme: "light" }); await p.waitForTimeout(200);
  check("Like my computer follows the computer, also while the app is open", d1 && !(await dark()) && (await p.getAttribute('.lookpick [data-v="auto"]', "aria-checked")) === "true");
  await p.click('.lookpick [data-v="light"]'); check("...and Light turns it back", !(await dark()));
  // every page opens without an error
  for (const v of ["/app", "/app/videos", "/app/campaigns", "/app/settings", "/app/usage"]) { await p.goto(BASE + v, { waitUntil: "networkidle" }); await p.waitForTimeout(400); }
  check("no errors on the page", errs.length === 0, errs);
  await b.close();
  console.log(fails ? `  ${fails} failed` : "  ALL PASSED");
  process.exit(fails ? 1 : 0);
})();
