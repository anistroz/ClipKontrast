/* Reels: a raw talking video in one of our styles. The pages: Create's first way in, the swipe where someone sees themselves in every
   style, the reel editor, My reels, and Styles. Uses the page's own helpers ($, put, esc, ic, api, send, toast, go, S). */
const RSTY = [["spiral", "Spiral", "Purple light, soft serif", "#1E1038"], ["redline", "Redline", "White studio, loud red", "#E4E1E8", 1], ["billboard", "Billboard", "Dark room, neon words", "#10140A"],
  ["collage", "Collage", "Torn paper and clouds", "#D2C6B2", 1], ["cobalt", "Cobalt", "Clean, bright, blue", "#D3E6DF", 1], ["wine", "Wine", "Deep red, bold white", "#4A0A20"],
  ["retro", "Retro", "Old poster, big rings", "#7A1410"], ["explainer", "Explainer", "Paper page with charts", "#EDE4D8", 1], ["layercut", "Layercut", "Chrome words, thin lines", "#33202E"],
  ["lamplight", "Lamplight", "Warm, dim and quiet", "#2A180A"], ["aurora", "Aurora", "Black and gold, like a film", "#1A150C"], ["eclipse", "Eclipse", "Blue glow, moving words", "#14182A"]];
const RFONTS = [["heavy", "Heavy"], ["tall", "Tall"], ["serif", "Serif"], ["italic", "Italic"], ["wide", "Wide"], ["slanted", "Slanted"], ["script", "Script"], ["hand", "Hand"], ["typewriter", "Typewriter"]];
const RCOL = ["#C6F432", "#FF3B30", "#2F6BFF", "#FFE9B8", "#FFFFFF", "#8E5BFF", "#FF8A00"];
const rst = id => RSTY.find(s => s[0] === id), rlook = id => (S.looks || []).find(l => l.id === id);
const rname = id => rst(id)?.[1] || rlook(id)?.name || "Style";
const rcover = id => rst(id) ? `/brand/reel-${id}.jpg` : `/api/looks/${encodeURIComponent(id)}/cover`;
const rfile = (r, n, v = 0) => `/api/reels/${r.id}/file/${n}?v=${v}`;
const RIC = {
  l: '<path d="M165 40 77 128l88 88"/>', r: '<path d="m91 40 88 88-88 88"/>', undo: '<path d="M80 144 24 96l56-48M24 96h120a56 56 0 0 1 0 112H96"/>', redo: '<path d="m176 144 56-48-56-48m56 48H112a56 56 0 0 0 0 112h48"/>',
  play: '<path d="M80 48v160l128-80Z" fill="currentColor"/>', copy: '<rect x="88" y="88" width="128" height="128" rx="24"/><path d="M168 88V64a24 24 0 0 0-24-24H64a24 24 0 0 0-24 24v80a24 24 0 0 0 24 24h24"/>',
  up: '<path d="M128 176V48m0 0L76 100m52-52 52 52M44 212h168"/>', spark: '<path d="m128 28 20 60a21 21 0 0 0 14 14l66 26-66 22a21 21 0 0 0-14 14l-20 64-20-64a21 21 0 0 0-14-14l-66-22 66-26a21 21 0 0 0 14-14z"/>',
  styles: '<rect x="32" y="44" width="84" height="168" rx="20"/><rect x="144" y="66" width="80" height="124" rx="20"/>', reel: '<rect x="64" y="28" width="128" height="200" rx="28"/><path d="M112 98v60l46-30Z"/>'
};
const RI = n => `<svg viewBox="0 0 256 256" class="rl" aria-hidden="true">${RIC[n]}</svg>`;
S.reels = S.reels || []; S.looks = S.looks || [];
const reelId = () => S.view.startsWith("r:") ? S.view.slice(2) : "";
const reelOf = id => S.reels.find(r => r.id === id);

/* ---------------------------------------------------------------- sending a video in, in pieces */
async function sendRaw(file, kind, onPct, extra = {}) {
  const s = await send("/api/upload/start", {name: file.name, size: file.size, for: kind, ...extra}), sent = new Array(s.parts).fill(0);
  const show = () => onPct(Math.min(99, Math.round(sent.reduce((a, b) => a + b, 0) / file.size * 100)));
  const one = i => new Promise((ok, no) => {
    const x = new XMLHttpRequest(); x.open("PUT", `/api/upload/${s.id}/${i}`); x.setRequestHeader("Content-Type", "application/octet-stream");
    x.upload.onprogress = e => { sent[i] = e.loaded; show(); };
    x.onload = () => { if (x.status < 300) return ok(); let d = ""; try { d = JSON.parse(x.responseText).detail; } catch {} const e = new Error(typeof d === "string" && d || "Upload failed"); e.final = x.status >= 400 && x.status < 500; no(e); };
    x.onerror = () => no(new Error("Upload failed. Check your connection.")); x.send(file.slice(i * s.part, Math.min(file.size, (i + 1) * s.part)));
  });
  try {
    for (let i = 0; i < s.parts; i++) for (let t = 0; ; t++) { try { await one(i); break; } catch (e) { if (e.final || t > 2) throw e; await new Promise(r => setTimeout(r, 1200 * (t + 1))); } }
    return await send(`/api/upload/${s.id}/finish`, {});
  } catch (e) { api(`/api/upload/${s.id}`, {method: "DELETE"}).catch(() => {}); throw e; }
}
function pickFiles(accept, fn) { const i = document.createElement("input"); i.type = "file"; i.accept = accept; i.onchange = () => i.files[0] && fn(i.files[0]); i.click(); }
async function newReel(file) {
  if (!file || S.rawUp) return;
  if (!/^video\//.test(file.type) && !/\.(mp4|mov|mkv|webm|m4v)$/i.test(file.name)) return toast("Choose a video file (mp4, mov, mkv or webm).", "bad");
  const secs = await new Promise(ok => { const v = document.createElement("video"), u = URL.createObjectURL(file); v.preload = "metadata"; v.onloadedmetadata = () => { ok(v.duration || 0); URL.revokeObjectURL(u); }; v.onerror = () => { ok(0); URL.revokeObjectURL(u); }; setTimeout(() => ok(0), 4000); v.src = u; });
  if (secs > 181) return toast("A reel starts from up to 3 minutes of talking. For a longer video use Clips from a long video, then style a clip.", "bad");
  S.rawUp = {name: file.name, pct: 0}; drawRaw();
  try { const g = await sendRaw(file, "reel", p => { S.rawUp.pct = p; drawRaw(); }, {lang: lsGet("ck_rlang") || "auto"}); S.rawUp = null; S.reels = [g.reel, ...S.reels]; localVid[g.reel.id] = URL.createObjectURL(file); go("r:" + g.reel.id); }
  catch (e) { S.rawUp = null; drawRaw(); toast(e.message, "bad"); }
}

/* ---------------------------------------------------------------- Create */
const RLANG = [["auto", "Language: auto"], ["hi", "Hindi / Hinglish"], ["en", "English"], ["ur", "Urdu"], ["bn", "Bengali"], ["mr", "Marathi"], ["gu", "Gujarati"], ["pa", "Punjabi"], ["ta", "Tamil"], ["te", "Telugu"], ["kn", "Kannada"], ["ml", "Malayalam"]];
const langPick = (id, now, first) => `<select id="${id}" class="rlang" aria-label="Language spoken">${first ? `<option value="">${first}</option>` : ""}${RLANG.filter(l => !first || l[0] !== "auto").map(l => `<option value="${l[0]}"${l[0] === now ? " selected" : ""}>${l[1]}</option>`).join("")}</select>`;
const createMode = () => S.cmode || (S.cmode = ["raw", "link", "live"].includes(lsGet("ck_cmode")) ? lsGet("ck_cmode") : "raw");     // someone who only makes clips finds the link box open next time
function setCreate(m) { S.cmode = m; lsSet("ck_cmode", m); if (m !== "raw") { const want = m === "live" ? "live" : addMode() === "live" ? "video" : addMode(); S.addMode = want; } if (S.view !== "overview") return go("overview"); drawCreate(); }
function drawCreate() {
  const box = $("#createBox"); if (!box) return; const m = createMode();
  put($("#createSeg"), [["raw", "Style a raw video", RI("spark")], ["link", "Clips from a long video", ic("scissors")], ["live", "Clip a live stream", ic("radio")]].map(x => `<button role="tab" aria-selected="${m === x[0]}" data-act="cmode" data-m="${x[0]}">${x[2]}${x[1]}</button>`).join(""));
  $("#rawBox").hidden = m !== "raw"; $("#add").hidden = m === "raw"; $("#fpnote").hidden = m === "raw";
  if (m === "raw") drawRaw(); else drawAdd("hero");
}
function drawRaw() {
  const b = $("#rawBox"); if (!b) return; const u = S.rawUp;
  put(b, `<button class="rawdrop" id="rawDrop" data-act="rawpick" ${u ? "disabled" : ""}><span class="ru">${RI("up")}</span><span class="rt"><b>${u ? `Sending ${esc(u.name)}` : "Drop a raw video"}</b>
    <span>${u ? `${u.pct}%` : "One person talking to the camera, up to 3 minutes. You see yourself in all 12 styles before you pick."}</span>${u ? `<i class="rbar"><i style="width:${u.pct}%"></i></i>` : ""}</span>${u ? "" : `<span class="btn dark">Choose a video</span>`}</button>${u ? "" : `<div class="rawopts">${langPick("rawLang", lsGet("ck_rlang") || "auto")}</div>`}`);
}
function drawCarry() {
  const b = $("#carry"); if (!b) return; const L = S.reels.slice(0, 6);
  b.hidden = !L.length;
  if (L.length) put(b, `<div class="rhead"><h3>Your reels</h3><button class="btn sm" data-act="go" data-v="reels">All reels</button></div><div class="rgrid">${L.map(reelTile).join("")}</div>`);
  const st = $("#stylesRow"); if (st) put(st, `<div class="rhead"><h3>Styles</h3><button class="btn sm" data-act="go" data-v="styles">All styles</button></div><div class="rgrid">${RSTY.slice(0, 6).map(s => styleTile(s[0])).join("")}</div>`);
}

/* ---------------------------------------------------------------- tiles */
function reelTile(r) {
  const busy = ["preparing", "making"].includes(r.status), bad = r.status === "failed", pic = r.style && r.looks.includes(r.style) ? rfile(r, `look_${r.style}.jpg`) : r.looks.length ? rfile(r, `look_${r.looks[0]}.jpg`) : "";
  return `<div class="rtile"><button class="rp" data-act="go" data-v="r:${r.id}" aria-label="Open ${esc(r.title)}">${pic ? `<img src="${pic}" alt="" loading="lazy"${busy ? ' class="dimmed"' : ""}>` : `<span class="rph">${RI("reel")}</span>`}
    ${busy ? `<span class="rst">${esc(r.stage || "Working")}</span><span class="rbar"><i style="width:${r.progress || 0}%"></i></span>` : bad ? `<span class="rst bad">Needs a look</span>` : r.status === "looks" ? `<span class="rst">Pick a style</span>` : ""}</button>
    <div class="rmeta"><div><b>${esc(r.title)}</b><small>${r.status === "ready" ? `${esc(rname(r.style))}, ${fmt(r.seconds)}` : bad ? "Stopped" : r.seconds ? fmt(r.seconds) : ""}</small></div>
    <button class="icon-btn" data-act="rmenu" data-id="${r.id}" aria-label="Delete ${esc(r.title)}" title="Delete">${ic("trash")}</button></div></div>`;
}
function styleTile(id) { const s = rst(id); return `<div class="rtile"><button class="rp" data-act="rstyle" data-s="${id}" aria-label="${esc(s[1])} style"><img src="${rcover(id)}" alt="${esc(s[1])} style" loading="lazy"></button><div class="rmeta"><div><b>${s[1]}</b><small>${s[2]}</small></div></div></div>`; }
function lookTile(l) {
  if (l.status !== "ready") return `<div class="rtile"><div class="rp still"><span class="rph">${RI("copy")}</span><span class="rst ${l.status === "failed" ? "bad" : ""}">${esc(l.status === "failed" ? "Couldn't read it" : l.note || "Reading the look")}</span></div><div class="rmeta"><div><b>${l.status === "failed" ? "Not copied" : "New look"}</b><small>${esc(l.error || "Reading its style")}</small></div><button class="icon-btn" data-act="lookdel" data-id="${l.id}" aria-label="Remove" title="Remove">${ic("trash")}</button></div></div>`;
  return `<div class="rtile"><button class="rp" data-act="rstyle" data-s="${l.id}" aria-label="${esc(l.name)}"><img src="${rcover(l.id)}" alt="${esc(l.name)}" loading="lazy"></button><div class="rmeta"><div><b>${esc(l.name)}</b><small>${esc(l.about || "From a reel you liked")}</small></div><button class="icon-btn" data-act="lookdel" data-id="${l.id}" aria-label="Delete ${esc(l.name)}" title="Delete">${ic("trash")}</button></div></div>`;
}

/* ---------------------------------------------------------------- My reels, Styles */
function drawReelsPage() {
  const b = $("#reelspage"); if (!b) return;
  put(b, S.reels.length ? `<div class="rgrid big">${S.reels.map(reelTile).join("")}</div>` : `<div class="rempty">${RI("reel")}<div><b>No reels yet</b>Drop a raw video on Create, pick a style, and it shows up here.</div><button class="btn primary" data-act="cmode" data-m="raw">Make a reel</button></div>`);
}
function drawStylesPage() {
  const b = $("#stylespage"); if (!b) return; const L = S.looks;
  put(b, `<button class="rcopy" data-act="lookadd">${RI("copy")}<span><strong>Copy the look of any reel</strong>Show it a reel you like. Its colours, type and cuts are saved here as your own style.</span><span class="btn dark">Add a reel</span></button>
    ${L.length ? `<h3 class="rh">My looks</h3><div class="rgrid big">${L.map(lookTile).join("")}</div>` : ""}<h3 class="rh">Made by us</h3><div class="rgrid big">${RSTY.map(s => styleTile(s[0])).join("")}</div>`);
}
async function addLook(file, then) {
  toast("Reading the look. This takes about a minute.", "");
  try { await sendRaw(file, "look", () => {}); if (then) then(); else if (S.view !== "styles") go("styles"); tick(); } catch (e) { toast(e.message, "bad"); }
}
function askLook() {
  if (!S.status.ai?.ready) return needKey("Copying a look needs Google's AI to see the reel.", askLook, false);
  const d = $("#formdlg"); d.onclose = null;
  d.innerHTML = `<form method="dialog" class="dlg"><h2>Copy the look of a reel</h2><p class="help">Choose a finished reel as a video file, up to 3 minutes. Its colours, type, layout and cuts become a style of yours. Its words, people and footage are never used, and the file isn't kept.</p>
    <p class="help">A few small frames of it go to ${esc(S.status.ai.provider || "your AI")}.</p><div class="dlg-foot"><button class="btn" value="no">Cancel</button><button type="button" class="btn primary" id="lookPick">Choose the reel</button></div></form>`;
  d.showModal(); $("#lookPick").onclick = () => pickFiles("video/*", f => { d.close(); addLook(f); });
}

/* ---------------------------------------------------------------- the key, asked for once, when it matters */
function needKey(why, then, canSkip = true) {
  const d = $("#formdlg"); d.onclose = null;
  d.innerHTML = `<form class="dlg" id="keyf"><h2>One thing, only once</h2><p class="help">${esc(why)} It runs on Google's free key. The key is yours, and it takes about two minutes.</p>
    <ol class="ksteps"><li>Open <a href="https://aistudio.google.com/apikey" target="_blank" rel="noopener">aistudio.google.com/apikey</a> and sign in with Google</li><li>Press <b>Create API key</b></li><li>Copy the key and paste it here</li></ol>
    <label class="f">Your key<input id="keyi" autocomplete="off" spellcheck="false" placeholder="Paste your key" required></label><p class="help" id="keym"></p>
    <div class="dlg-foot">${canSkip ? `<button type="button" class="btn" id="keys">Skip, use simple picks</button>` : `<button type="button" class="btn" id="keys">Not now</button>`}<button class="btn primary" id="keyg">Turn on</button></div></form>`;
  d.showModal(); $("#keys").onclick = () => { d.close(); if (canSkip) { S.keySkipped = true; then(); } };
  $("#keyf").onsubmit = async e => {
    e.preventDefault(); const g = $("#keyg"); g.disabled = true; $("#keym").textContent = "Checking the key…";
    try { await send("/api/ai", {provider: "gemini", models: "gemini-flash-latest, gemini-flash-lite-latest", base_url: "", key: $("#keyi").value.trim()}, "PUT"); await send("/api/ai/test"); S.status = await api("/api/status"); drawShell(); d.close(); toast("Google AI is on.", "ok"); then(); }
    catch (err) { $("#keym").textContent = err.message; g.disabled = false; }
  };
}

/* ---------------------------------------------------------------- one reel: getting ready, the swipe, being made, the editor */
const RV = {id: "", mode: "", at: 0, items: [], full: null};
function paintMain(bg, light) { const m = $("#main"); m.style.background = bg || ""; m.classList.toggle("dkpaint", !!bg && !light); m.classList.toggle("painted", !!bg); }
async function openReel(id) {
  RV.id = id; RV.mode = ""; RV.full = null; ED = null; const r = reelOf(id);
  if (!r) { try { const g = await api("/api/reels/" + id); S.reels = [g, ...S.reels.filter(x => x.id !== id)]; } catch { toast("That reel isn't here any more.", "bad"); return go("reels"); } }
  drawReel();
}
function drawReel() {
  const box = $("#reel"), r = reelOf(RV.id); if (!box) return;
  if (!r) { if (RV.mode) go("reels"); return; }
  const want = r.status === "failed" ? "failed" : r.status === "preparing" ? "wait" : r.status === "making" ? "make" : RV.swipe || r.status === "looks" ? "swipe" : "edit";
  if (want !== RV.mode) { RV.mode = want; box.className = "reelview " + want; if (want !== "swipe") paintMain(); ({failed: reelFailed, wait: reelWait, make: reelWait, swipe: openSwipe, edit: openEditor})[want](box, r); }
  if (want === "swipe") $$("#wheel [data-soon]").forEach(im => { const s = im.dataset.soon; if (!r.looks.includes(s)) return; delete im.dataset.soon; const i = new Image(); i.onload = () => { im.src = i.src; im.classList.remove("dimmed"); }; i.src = rfile(r, `look_${s}.jpg`); });
}
function reelFailed(box, r) {
  box.innerHTML = `<div class="rmsg"><h2>This reel stopped</h2><p>${esc(r.error || "Something went wrong.")}</p><div class="row"><button class="btn primary" data-act="rretry" data-id="${r.id}">Try again</button><button class="btn" data-act="rdel" data-id="${r.id}">Delete it</button></div></div>`;
}
/* ---- watching it work: everything shown here is what is really happening, asked for a little more than once a second */
const LV = {id: "", at: 0, t: 0, w: 0, d: null, sig: ""};
const LVS = {
  get: ["Getting ready", "Ready"], face: ["Finding you in the video", "Found you"], hear: ["Listening to what you say", "Heard every word"], think: ["Picking the words that matter", "Picked the big words"],
  cut: ["Cutting you out of the background", "You're cut out"], try: ["Trying the styles on you", "Styles are on"], draw: ["Drawing every frame", "Every frame drawn"], sound: ["Voice, music and effects", "Sound is on"]
};
const localVid = {};                                   // a video just added plays straight from this computer
function reelWait(box, r) {
  const making = r.status === "making";
  box.innerHTML = `<div class="lv${making ? " mk" : ""}"><div class="lvl"><div class="lvc" id="lvc"><span class="rph">${RI("reel")}</span><video id="lvv" muted loop playsinline preload="auto" hidden></video><img id="lvi" alt="" hidden><div class="lvcap" id="lvcap"></div><span class="lvt" id="lvt" hidden></span></div></div>
    <div class="lvr"><h2 id="rwh"></h2><p class="lvsub" id="rwp" aria-live="polite"></p><span class="rbar big"><i id="rwb"></i></span>
      <ol class="lvs" id="lvs"></ol>
      <div class="lvw" id="lvw" hidden><div class="lvwave" id="lvwave" aria-hidden="true"></div><p class="lvtext" id="lvtext"></p></div>
      <div class="lvx" id="lvx" hidden></div>
      <button class="btn" data-act="go" data-v="reels">Leave it running</button><small class="lvn">You can leave this page. It carries on, and the bell tells you when it's ready.</small></div></div>`;
  Object.assign(LV, {id: r.id, w: 0, d: null, sig: ""}); clearTimeout(LV.t); lvVideo(r); lvTick();
}
function lvVideo(r, take) {
  const v = $("#lvv"); if (!v || r.status === "making") return; const u = localVid[r.id] || (take ? rfile(r, "take.mp4", 1) : ""); if (!u || v.dataset.u === u) return;
  v.dataset.u = u; v.src = u; v.onloadeddata = () => { v.hidden = false; v.play().catch(() => {}); }; v.onerror = () => { v.hidden = true; if (localVid[r.id]) { delete localVid[r.id]; delete v.dataset.u; } };
}
async function lvTick() {
  const id = LV.id, r = reelOf(id); if (!$("#lvs") || !r || RV.id !== id || !["wait", "make"].includes(RV.mode)) return;
  try { const d = await api(`/api/reels/${id}/live`); if (LV.id !== id || !$("#lvs")) return; LV.d = d; lvDraw(r, d); if (d.status !== r.status) { Object.assign(r, {status: d.status, looks: d.looks, looking: d.looking, progress: d.progress, stage: d.stage, error: d.error}); if (d.status !== "ready") return drawReel(); await tick(); return; } } catch {}
  LV.t = setTimeout(lvTick, document.hidden ? 4000 : 700);
}
function lvDraw(r, d) {
  const making = d.status === "making", st = d.steps, order = making ? ["cut", "draw", "sound"] : [...(d.get && !st.face ? ["get"] : []), "face", "hear", "think", "cut", "try"];
  const now = order.filter(k => st[k] && !st[k].done), say = {
    face: st.face && !st.face.done && d.facing ? `${d.facing}%` : st.face?.done && d.shots ? (d.shots > 1 ? `${d.shots} camera shots` : "One steady shot") : "", hear: d.words.length ? `${d.words.length} words` : "",
    think: st.think?.done && d.big ? [`${d.big.length} big`, d.skip?.length ? `${d.skip.length} slip${d.skip.length > 1 ? "s" : ""} cut` : ""].filter(Boolean).join(", ") : "", cut: st.cut && !st.cut.done ? `${d.cutting || 0}%` : "", try: st.try ? `${d.looks.length} of 12` : "",
    draw: d.draw ? (() => { const v = Object.values(d.draw); return `${v.reduce((a, x) => a + x.n, 0)} of ${v.reduce((a, x) => a + x.of, 0)} frames`; })() : "", sound: "", get: ""
  };
  $("#rwh").textContent = making ? "Making your reel" : "Working on your video";
  const g = d.get, lead = g ? `${g.what}${g.mb ? `: ${g.mb}${g.of ? ` of about ${g.of}` : ""} MB` : ""}. Only this first time.` : making ? (d.left ? (d.left > 75 ? `About ${Math.round(d.left / 60)} minutes left` : `About ${Math.max(5, Math.ceil(d.left / 5) * 5)} seconds left`) : st.cut && !st.cut.done ? `Cutting you out of the background, ${d.cutting || 0}% done` : "Setting up the shots") : d.secs && d.frames && st.think?.done ? `${(d.frames / 30).toFixed(0)} seconds of video, ${d.secs.toFixed(0)} seconds of reel` : now.length ? LVS[now[now.length - 1]][0] : d.stage || "Starting";
  put($("#rwp"), esc(lead)); $("#rwb").style.width = Math.max(2, d.progress || 0) + "%";
  put($("#lvs"), order.map(k => { const x = st[k], done = x?.done || (making && k === "cut" && !x && d.draw), on = x && !x.done; return `<li class="${done ? "ok" : on ? "on" : ""}"><i>${done ? `<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3.5 8.6l3 3 6-7" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>` : ""}</i><b>${LVS[k][done ? 1 : 0]}</b><span>${say[k] || (on ? `${Math.round(x.secs)}s` : "")}</span></li>`; }).join(""));
  if (making) return lvMaking(r, d);
  lvVideo(r, d.take); lvWave(d); lvWords(d);
  const im = $("#lvi"); if (d.first && !im.src && !d.cut) { im.src = rfile(r, "first.jpg", 1); im.hidden = false; }
  if (d.cut && !im.dataset.on) { im.dataset.on = 1; const i = new Image(); i.onload = () => { im.src = i.src; im.hidden = false; $("#lvc").classList.add("cutout"); setTimeout(() => $("#lvv")?.pause(), 700); }; i.src = rfile(r, "cut.webp", d.words.length); }
  const x = $("#lvx"); if (st.try) { x.hidden = false; put(x, `<div class="lvlooks">${RSTY.map(q => `<span class="${d.looks.includes(q[0]) ? "in" : ""}"><img src="${d.looks.includes(q[0]) ? rfile(r, `look_${q[0]}.jpg`) : rcover(q[0])}" alt=""></span>`).join("")}</div>`); }
}
function lvWave(d) {
  const b = $("#lvwave"); if (!d.wave) return; $("#lvw").hidden = false;
  if (!b.firstChild) { const n = d.wave.length, bars = d.wave.map((v, i) => { const h = Math.max(6, v) * .44; return `M${i * 4 + 2} ${(22 - h / 2).toFixed(1)}v${h.toFixed(1)}`; }).join(""), one = k => `<svg class="${k}" viewBox="0 0 ${n * 4} 44" preserveAspectRatio="none"><path d="${bars}"/></svg>`; b.innerHTML = one("a") + one("b"); lvPlay(); }
}
function lvPlay() {                                    // the wave and the captions follow the video that is playing
  const v = $("#lvv"), b = $("#lvwave"), c = $("#lvcap"); if (!v || !b) return; const d = LV.d, total = d?.frames ? d.frames / 30 : v.duration || 0;
  if (total && !v.hidden) {
    const t = v.currentTime % total, n = Math.floor(t / total * 140); if (b.dataset.n !== String(n)) { b.dataset.n = n; b.lastChild.style.clipPath = `inset(0 ${(100 - n / 1.4).toFixed(1)}% 0 0)`; }
    const k = d.words.findIndex(w => t >= w[1] - .05 && t < w[2] + .12), gone = new Set((d.skip || []).flatMap(([x, y]) => Array.from({length: y - x + 1}, (_, i) => x + i))); const text = k < 0 || $("#lvc").classList.contains("cutout") ? "" : d.words[k][0]; if (c.textContent !== text) { c.textContent = text; c.classList.toggle("gone", gone.has(k)); }
  }
  setTimeout(() => requestAnimationFrame(lvPlay), v.paused ? 500 : 90);
}
function lvWords(d) {                                  // words come in one after another, then what the AI did to them is marked on them
  const p = $("#lvtext"), W = d.words; if (!W.length) { if (!p.firstChild && d.steps.hear) p.innerHTML = `<em>Your words will show here as they are heard</em>`; return; }
  if (LV.w > W.length || p.querySelector("em")) { p.textContent = ""; LV.w = 0; }
  for (let i = LV.w; i < W.length; i++) { const e = document.createElement("span"); e.textContent = W[i][0]; e.style.animationDelay = Math.min(2200, (i - LV.w) * 38) + "ms"; p.append(e, " "); }
  const fresh = W.length > LV.w; LV.w = W.length; if (fresh) p.scrollTop = p.scrollHeight;
  if (!d.big || LV.sig === JSON.stringify([d.big, d.skip])) return; LV.sig = JSON.stringify([d.big, d.skip]);
  const el = [...p.querySelectorAll("span")]; W.forEach((x, i) => { if (el[i] && el[i].textContent !== (d.fix[i] || x[0])) el[i].textContent = d.fix[i] || x[0]; });
  (d.skip || []).forEach(([a, b]) => { for (let i = a; i <= b; i++) el[i]?.classList.add("cut"); }); d.big.forEach(([a, b], n) => { for (let i = a; i <= b; i++) if (el[i] && !el[i].classList.contains("cut")) { el[i].style.transitionDelay = n * 90 + "ms"; el[i].classList.add("big"); } }); p.scrollTop = 0;
}
function lvMaking(r, d) {
  const im = $("#lvi"), t = $("#lvt"), x = $("#lvx"); if (!im.dataset.on) { im.dataset.on = 1; const i = new Image(); i.onload = () => { if (!im.dataset.live) { im.src = i.src; im.hidden = false; } }; i.src = r.looks.includes(r.style) ? rfile(r, `look_${r.style}.jpg`) : rfile(r, "raw.jpg", 3); }
  const cutting = d.steps.cut && !d.steps.cut.done && d.cut, box = $("#lvc"); let q = $("#lvq");      // the cut-out, wiped on as far as it has got
  if (cutting && !q) { box.insertAdjacentHTML("beforeend", `<span class="lvq" id="lvq"><img src="${rfile(r, "cut.webp", 1)}" alt=""></span><i class="lvql" id="lvql"></i>`); im.removeAttribute("data-on"); im.dataset.on = 1; im.src = rfile(r, "raw.jpg", 3); im.hidden = false; q = $("#lvq"); im.dataset.live = "raw"; }
  if (q) { if (cutting) { q.style.clipPath = `inset(0 ${100 - (d.cutting || 0)}% 0 0)`; $("#lvql").style.left = (d.cutting || 0) + "%"; } else if (d.pic) { q.remove(); $("#lvql").remove(); } }
  if (d.pic) { const key = d.pic.join(); if (im.dataset.live !== key) { im.dataset.live = key; const i = new Image(); i.onload = () => { if (im.dataset.live === key) { im.src = i.src; im.hidden = false; } }; i.src = rfile(r, `now-${d.pic[0]}.jpg`, d.pic[1]); } t.hidden = false; const say = `Drawing shot ${d.pic[0] + 1} now`; if (t.textContent !== say) t.textContent = say; }
  if (d.steps.draw?.done) { t.hidden = true; }
  if (d.draw) { x.hidden = false; put(x, `<div class="lvshots">${Object.entries(d.draw).map(([k, v]) => `<span class="${v.n >= v.of ? "ok" : v.n ? "on" : ""}" style="flex:${v.secs}">${v.n >= v.of && d.steps.draw?.done ? `<img src="${rfile(r, v.key + ".jpg")}" alt="">` : v.pic != null ? `<img src="${rfile(r, `now-${k}.jpg`, v.pic)}" alt="">` : ""}<i style="width:${Math.round(v.n / v.of * 100)}%"></i></span>`).join("")}</div><small>Your shots, filling in as they are drawn</small>`); }
}

/* ---- the swipe */
function openSwipe(box, r) {
  RV.items = ["copy", ...S.looks.filter(l => l.status === "ready").map(l => l.id), ...RSTY.map(s => s[0]).filter(s => r.looking || r.looks.includes(s))];
  const want = RV.want || r.style; RV.want = ""; const first = Math.max(RV.items.indexOf(want), RV.items.findIndex(x => rst(x)));
  box.innerHTML = `<div class="rsay"><h2>That’s you. Swipe.</h2>${r.two ? `<p>Two people were seen. The styles follow the bigger face.</p>` : ""}</div><div class="wheel" id="wheel">${RV.items.map((x, i) => x === "copy" ? `<button class="rcard slab" data-i="${i}">${RI("copy")}<strong>Copy the look of any reel</strong></button>`
    : `<button class="rcard" data-i="${i}" aria-label="${esc(rname(x))}">${rst(x) ? (r.looks.includes(x) ? `<img src="${rfile(r, `look_${x}.jpg`)}" alt="" draggable="false">` : `<img src="${rcover(x)}" alt="" draggable="false" data-soon="${x}" class="dimmed">`) : `<img src="${rcover(x)}" alt="" draggable="false" data-look="${x}" class="dimmed">`}</button>`).join("")}</div>
    <div class="rfoot"><div class="rname"><button class="rarrow" id="rprev" aria-label="Previous style">${RI("l")}</button><b id="rnm" aria-live="polite"></b><button class="rarrow" id="rnext" aria-label="Next style">${RI("r")}</button></div>
    <div class="row"><button class="btn primary big" id="rmake"></button>${r.v ? `<button class="btn big" id="rback">Back to my reel</button>` : ""}</div><div class="rheard">${langPick("rhear", "", "Words wrong? Hear it again as…")}</div></div>`;
  $("#rhear").onchange = async e => { const l = e.target.value; if (!l) return; if (r.v && !await ask("Hear it again?", "The words and your changes to this reel start over.", "Hear it again")) { e.target.value = ""; return; } try { Object.assign(r, await send(`/api/reels/${r.id}/hear`, {lang: l})); RV.swipe = false; RV.mode = ""; drawReel(); } catch (x) { toast(x.message, "bad"); } };
  $("#rprev").onclick = () => turn(RV.at - 1); $("#rnext").onclick = () => turn(RV.at + 1); $("#rmake").onclick = useStyle; if ($("#rback")) $("#rback").onclick = () => { RV.swipe = false; RV.mode = ""; drawReel(); };
  const w = $("#wheel"); let x0 = 0, on = false, moved = false, wt = 0;
  w.onpointerdown = e => { x0 = e.clientX; on = true; moved = false; }; w.onpointermove = e => { if (on && Math.abs(e.clientX - x0) > 46) { turn(RV.at + (e.clientX < x0 ? 1 : -1)); x0 = e.clientX; moved = true; } }; w.onpointerup = w.onpointerleave = () => { on = false; };
  w.addEventListener("wheel", e => { const d = Math.abs(e.deltaX) > Math.abs(e.deltaY) ? e.deltaX : 0; if (Math.abs(d) < 8 || Date.now() - wt < 180) return; wt = Date.now(); turn(RV.at + Math.sign(d)); }, {passive: true});
  w.onclick = e => { const c = e.target.closest(".rcard"); if (!c || moved) return; +c.dataset.i === RV.at ? useStyle() : turn(+c.dataset.i); };
  turn(first < 0 ? 0 : first);
}
function turn(i) {
  const w = $("#wheel"); if (!w) return; RV.at = Math.max(0, Math.min(RV.items.length - 1, i)); const id = RV.items[RV.at], s = rst(id), cw = w.firstElementChild.offsetWidth;
  [...w.children].forEach((c, k) => { const o = k - RV.at, a = Math.abs(o); c.style.transform = `translateX(calc(-50% + ${a ? Math.sign(o) * (cw * .95 + (a - 1) * cw * .66) : 0}px)) scale(${[1, .8, .66][a] || .54})`; c.style.opacity = a > 3 ? 0 : [1, .9, .6, .3][a]; c.style.zIndex = 20 - a; c.style.pointerEvents = a > 3 ? "none" : ""; c.tabIndex = a ? -1 : 0; c.classList.toggle("on", !a); });
  $("#rnm").textContent = id === "copy" ? "Any reel" : rname(id); $("#rmake").textContent = id === "copy" ? "Add a reel" : "Make this reel"; paintMain(s ? s[3] : id === "copy" ? "" : rlook(id)?.colors?.[1] || "", s ? s[4] : false);
  const img = w.children[RV.at].querySelector("[data-look]"); if (img) wearLook(img);
}
async function wearLook(img) {                       // this person in one of their copied looks, drawn when it's looked at
  const id = img.dataset.look; delete img.dataset.look;
  try { const b = await previewPic(RV.id, {style: id, hero: true}); img.src = b; } catch (e) { toast(e.message, "bad"); }
  img.classList.remove("dimmed");
}
async function previewPic(id, body, signal) {
  const x = await fetch(`/api/reels/${id}/preview`, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body), signal});
  if (!x.ok) { let d = ""; try { d = (await x.json()).detail; } catch {} throw new Error(typeof d === "string" && d || "That preview couldn't be drawn."); } const b = await x.blob(); return new Promise((ok, no) => { const f = new FileReader(); f.onload = () => ok(f.result); f.onerror = no; f.readAsDataURL(b); });
}
async function useStyle() {
  const id = RV.items[RV.at], r = reelOf(RV.id); if (id === "copy") return askLook();
  const run = async () => { try { const g = await send(`/api/reels/${r.id}/make`, {style: id}); RV.swipe = false; Object.assign(r, g); RV.mode = ""; drawReel(); } catch (e) { toast(e.message, "bad"); } };
  if (!S.status.ai?.ready && !S.keySkipped && !r.v) return needKey("The AI picks the words worth showing big.", run); run();
}

/* ---------------------------------------------------------------- the editor */
let ED = null;
const clone = o => JSON.parse(JSON.stringify(o));
async function openEditor(box, r) {
  box.innerHTML = `<div class="rmsg"><p>Opening your reel…</p></div>`; let f;
  try { f = await api("/api/reels/" + r.id); } catch (e) { return box.innerHTML = `<div class="rmsg"><p>${esc(e.message)}</p></div>`, undefined; }
  if (RV.id !== r.id || RV.mode !== "edit") return;
  if (!S.lib) loadLib();
  ED = {id: r.id, f, e: clone(f.edit), base: JSON.stringify(f.edit), style: f.style, hist: [], fut: [], tab: "words", shot: 0, spell: false, dirty: !!f.edited, video: !f.edited, seq: 0, was: (f.shots.length ? f.edit.shots : []).map(x => x.from)};
  box.innerHTML = `<div class="reh"><button class="icon-btn" data-act="go" data-v="reels" aria-label="Back to My reels">${RI("l")}</button><div class="ret"><input id="reTitle" aria-label="Title" maxlength="100" value="${esc(f.title)}"><small id="reSub"></small></div>
      <button class="icon-btn" id="reUndo" aria-label="Undo" title="Undo (Ctrl+Z)">${RI("undo")}</button><button class="icon-btn" id="reRedo" aria-label="Redo" title="Redo (Ctrl+Shift+Z)">${RI("redo")}</button><span id="reActs" class="row"></span></div>
    <div class="rem"><div class="repv"><div class="refr" id="refr"></div></div><div class="reins"><form class="reask" id="reask"><label>${ic("sparkle")}<input id="reaskin" maxlength="500" autocomplete="off" placeholder="Try “cut the last line”" aria-label="Say what to change"></label><button class="btn sm primary" id="reaskgo">Do it</button></form><p class="resay" id="resay" aria-live="polite" hidden></p><div class="retabs" id="retabs" role="tablist"></div><div class="rebd" id="rebd"></div></div></div><div class="retl" id="retl"></div>`;
  $("#reTitle").onchange = async e => { try { const g = await send("/api/reels/" + r.id, {title: e.target.value}); r.title = g.title; } catch (x) { toast(x.message, "bad"); } };
  $("#reask").onsubmit = e => { e.preventDefault(); askChange($("#reaskin").value); };
  $("#reUndo").onclick = () => stepBack(ED.hist, ED.fut); $("#reRedo").onclick = () => stepBack(ED.fut, ED.hist); drawEd(true);
}
async function askChange(text) {                       // a change said in plain words: done by the server, and one step to undo here
  text = text.trim(); const d = ED; if (!text || !d || d.asking) return;
  if (!S.status.ai?.ready) return needKey("Then you can just say what to change.", () => askChange(text));
  d.asking = true; const b = $("#reaskgo"), i = $("#reaskin"), p = $("#resay"); b.disabled = i.disabled = true; b.textContent = "Doing it";
  try {
    const g = await send(`/api/reels/${d.id}/ask`, {text, edit: d.e, style: d.style}); if (ED !== d) return;
    if (g.done) { d.hist.push(snap()); d.fut = []; d.e = g.edit; d.style = g.style; d.shot = Math.min(d.shot, d.e.shots.length - 1); changed(); i.value = ""; }
    p.hidden = false; p.textContent = (g.say || (g.done ? "Done." : "That can't be done here yet.")) + (g.done && g.left ? " Part of it couldn't be done." : "");
  } catch (e) { if (ED === d) toast(e.message, "bad"); }
  d.asking = false; if (ED === d) { b.disabled = i.disabled = false; b.textContent = "Do it"; i.focus(); }
}
const goneWords = () => new Set((ED.e.skip || []).flatMap(([a, b]) => Array.from({length: b - a + 1}, (_, k) => a + k)));
async function cutWords(from, to, back) { const d = ED; try { const g = await send(`/api/reels/${d.id}/words`, {edit: d.e, from, to, back}); if (ED === d) edit(e => { e.shots = g.edit.shots; g.edit.skip ? e.skip = g.edit.skip : delete e.skip; ED.shot = Math.min(ED.shot, e.shots.length - 1); }); } catch (x) { toast(x.message, "bad"); } }
const snap = () => JSON.stringify([ED.e, ED.style]);
function stepBack(from, to) { if (!from.length) return; to.push(snap()); [ED.e, ED.style] = JSON.parse(from.pop()); ED.shot = Math.min(ED.shot, ED.e.shots.length - 1); changed(); }
function edit(fn) { const was = snap(); fn(ED.e); if (snap() === was) return; ED.hist.push(was); if (ED.hist.length > 100) ED.hist.shift(); ED.fut = []; changed(); }
let saveT = 0;
function changed() { ED.dirty = true; ED.video = false; drawEd(true); clearTimeout(saveT); const d = ED; saveT = setTimeout(() => send("/api/reels/" + d.id, {edit: d.e, style: d.style}).catch(e => toast(e.message, "bad")), 700); }
const wordAt = i => ED.e.fix[i] ?? ED.f.words[i];
const bigOf = s => [...s.big, ...(s.chest ? [s.chest] : [])];
const lenOf = s => s.src.reduce((a, [x, y]) => a + y - x, 0) / 30;
function setBig(s, on) {                               // which words of a shot are big: neighbours become one line, the last line goes on the chest
  const runs = []; [...on].sort((a, b) => a - b).forEach(i => { const l = runs[runs.length - 1]; l && l[1] === i - 1 ? l[1] = i : runs.push([i, i]); });
  if (runs.some(r => r[1] - r[0] > 5)) { toast("Up to 6 words in one big line.", "bad"); return false; } if (runs.length > 5) { toast("Up to 5 big lines in a shot.", "bad"); return false; }
  s.chest = runs.length > 1 ? runs.pop() : null; s.big = runs; return true;
}
function drawEd(pic) {
  if (!ED) return; const r = reelOf(ED.id), s = ED.e.shots[ED.shot], secs = ED.e.shots.reduce((a, x) => a + lenOf(x), 0);
  $("#reSub").textContent = `${rname(ED.style)}, ${fmt(secs)}`; $("#reUndo").disabled = !ED.hist.length; $("#reRedo").disabled = !ED.fut.length;
  put($("#reActs"), ED.dirty ? `<button class="btn primary" data-act="rupdate">Update the reel</button>` : `<button class="btn" data-act="rswipe">Try another style</button><button class="btn" data-act="rpost">${ic("send")}Post</button><details class="redl"><summary class="btn primary">${ic("down")}Download</summary><div><a href="${rfile(r, "reel.mp4", r.v)}&download=1" download><b>The reel</b><small>MP4, ready to post</small></a><a href="/api/reels/${r.id}/project" download><b>For Premiere or DaVinci</b><small>Timeline, voice, music, captions and your cut-out, apart</small></a></div></details>`);
  put($("#retabs"), [["words", "Words"], ["look", "Look"], ["media", "Photos & clips"], ["sound", "Sound"], ["cuts", "Cuts"]].map(t => `<button role="tab" aria-selected="${ED.tab === t[0]}" data-act="retab" data-t="${t[0]}">${t[1]}</button>`).join(""));
  put($("#rebd"), ({words: tabWords, look: tabLook, media: tabMedia, sound: tabSound, cuts: tabCuts})[ED.tab](s)); drawTl(); if (pic) drawPic();
}
function drawPic() {
  const box = $("#refr"), r = reelOf(ED.id); if (!box) return;
  if (ED.video) return put(box, `<video src="${rfile(r, "reel.mp4", r.v)}" controls playsinline preload="metadata" id="revid"></video>`);
  if (!box.querySelector("img")) { const k = !ED.dirty && ED.f.shots[ED.shot]; box.innerHTML = `<img alt="Shot ${ED.shot + 1}" src="${k ? rfile(r, k + ".jpg") : r.looks.includes(ED.style) ? rfile(r, `look_${ED.style}.jpg`) : ""}"><span class="reload" hidden>Drawing</span>${r.v ? `<button class="replay" data-act="rplay" aria-label="Play the reel as it was made">${RI("play")}</button>` : ""}`; cache.delete(box); }
  clearTimeout(ED.pt); const me = ++ED.seq; box.querySelector(".reload").hidden = false;
  ED.pt = setTimeout(async () => {
    ED.ab?.abort(); const ab = ED.ab = new AbortController(), d = ED;
    try { const b = await previewPic(d.id, {edit: d.e, style: d.style, shot: d.shot}, ab.signal); if (ED !== d || d.seq !== me) return; const im = box.querySelector("img"); if (!im) return; im.src = b; box.querySelector(".reload").hidden = true; }
    catch (e) { if (e.name !== "AbortError" && ED === d && d.seq === me) { box.querySelector(".reload").hidden = true; toast(e.message, "bad"); } }
  }, 180);
}
const tgl = (t, on, k, hint = "") => `<button class="rtg" role="switch" aria-checked="${!!on}" data-act="rtgl" data-k="${k}"><span>${t}${hint ? `<small>${hint}</small>` : ""}</span><i></i></button>`;
const pickRow = (k, now, L) => `<div class="rpick">${L.map(x => `<button aria-pressed="${now === x[0]}" data-act="rset" data-k="${k}" data-x="${esc(x[0])}">${x[1]}</button>`).join("")}</div>`;
const slider = (k, v, a, b, label) => `<input type="range" min="${a}" max="${b}" value="${v}" data-k="${k}" aria-label="${label}">`;
function tabWords(s) {
  const gone = goneWords(), on = new Set(bigOf(s).flatMap(([a, b]) => Array.from({length: b - a + 1}, (_, i) => a + i))), W = []; for (let i = s.from; i <= s.to; i++) W.push(i);
  return `<div class="rfd"><h4>Shot ${ED.shot + 1}. ${ED.spell ? "Type the right spelling" : ED.cutting ? "Click a word to cut it, or to put it back" : "Click a word to make it big"}</h4><div class="rwords">${W.map(i => ED.spell ? `<input value="${esc(wordAt(i))}" data-w="${i}" maxlength="40" size="${Math.max(3, wordAt(i).length)}" aria-label="Word ${i + 1}">` : `<button aria-pressed="${!gone.has(i) && on.has(i)}"${gone.has(i) ? ` class="gone" title="Cut out. Click to put it back"` : ""} data-act="rword" data-w="${i}">${esc(wordAt(i))}</button>`).join("")}</div>
    <div class="row"><button class="btn sm" data-act="rspell">${ED.spell ? "Done" : "Fix a spelling"}</button><button class="btn sm" data-act="rcutw">${ED.cutting ? "Done" : "Cut words"}</button></div></div>
    ${on.size ? `<div class="rfd"><h4>When the big word lands</h4>${slider("dt", s.dt || 0, -15, 15, "Earlier or later")}<p>Left is earlier, right is later</p></div>` : ""}
    ${tgl("Big words on this shot", on.size, "bigon")}${tgl("Small words that lead into it", s.small !== false, "small")}${tgl("Full-screen word, without you", s.scene, "scene")}${tgl("Captions through the whole reel", ED.e.captions !== false, "captions")}`;
}
function tabLook() {
  const r = reelOf(ED.id), own = !rst(ED.style), fonts = (S.lib || []).filter(i => i.kind === "font");
  return `<div class="rfd"><h4>Style</h4><div class="rstrip">${[...S.looks.filter(l => l.status === "ready").map(l => l.id), ...RSTY.map(x => x[0])].map(id => `<button aria-pressed="${ED.style === id}" data-act="rsty" data-s="${id}"><span class="rp"><img src="${rst(id) && r.looks.includes(id) ? rfile(r, `look_${id}.jpg`) : rcover(id)}" alt="" loading="lazy"></span>${esc(rname(id))}</button>`).join("")}</div><p>Your words and cuts stay when you switch</p></div>
    <div class="rfd"><h4>Colour of the big words</h4><div class="rcols"><button class="own" aria-pressed="${!ED.e.color}" data-act="rset" data-k="color" data-x="">Style's own</button>${RCOL.map(c => `<button aria-pressed="${(ED.e.color || "").toUpperCase() === c}" style="background:${c}" data-act="rset" data-k="color" data-x="${c}" aria-label="${c}"></button>`).join("")}<label class="any" title="Any colour"><input type="color" value="${ED.e.color || "#C6F432"}" data-k="color" aria-label="Any colour">Any</label></div></div>
    <div class="rfd"><h4>Font of the big words</h4>${pickRow("font", ED.e.font || "", [["", "Style's own"], ...RFONTS, ...fonts.map(f => ["lib:" + f.id, esc(f.family || f.name)])])}<p>Fonts you add to the Library show up here</p></div>
    ${own ? `<div class="rfd"><h4>Behind you</h4>${pickRow("back", ED.e.back || "", [["", "The look's own"], ["room", "Your room"], ["white", "White studio"], ["color", "Colour"]])}</div>` : ""}`;
}
function tabMedia(s) {
  const L = (S.lib || []).filter(i => i.kind === "media"), m = s.media;
  return `<div class="rfd"><h4>Put a photo or clip in shot ${ED.shot + 1}</h4><div class="rmedia">${L.map(i => `<button aria-pressed="${m?.id === i.id}" data-act="rmed" data-id="${i.id}" title="${esc(i.name)}"><img src="${esc(i.thumb || i.url)}" alt="${esc(i.name)}" loading="lazy"></button>`).join("")}<button class="add" data-act="rmedadd">${ic("plus")}<span>${S.libBusy ? "Adding…" : "Add"}</span></button></div>${m ? `<div class="row"><button class="btn sm" data-act="rmed" data-id="">Take it out</button></div>` : ""}</div>
    ${m ? `<div class="rfd"><h4>Where it goes</h4>${pickRow("how", m.how, [["full", "Full screen"], ["card", "In a card"]])}</div>` : ""}
    <div class="rfd"><h4>Your @handle at the bottom</h4><input class="rin" data-k="handle" maxlength="40" value="${esc(ED.e.handle || "")}" placeholder="@yourname"></div>`;
}
function tabSound() {
  const q = ED.e.sound, L = (S.lib || []).filter(i => i.kind === "sound");
  return `<div class="rfd"><h4>Music</h4>${pickRow("bed", q.bed, [["auto", "Matches the style"], ["on", "Always on"], ["none", "No music"], ...L.map(i => ["lib:" + i.id, esc(i.name)])])}<p>If your video already has music, “Matches the style” leaves it alone. Sounds you add to the Library show up here.</p></div>
    <div class="rfd"><h4>Music volume</h4>${slider("music", q.music, 0, 120, "Music volume")}</div><div class="rfd"><h4>Sound effects</h4>${slider("fx", q.fx, 0, 120, "Sound effects volume")}</div>${tgl("Clean up my voice", q.clean !== false, "clean")}<p class="rnote">You hear sound changes after Update the reel.</p>`;
}
function tabCuts(s) {
  const n = ED.e.shots.length;
  return `<div class="rfd"><h4>Shot ${ED.shot + 1}, ${lenOf(s).toFixed(1)} seconds</h4><div class="row"><button class="btn sm" data-act="rsplit"${lenOf(s) < 1 || s.from === s.to ? " disabled" : ""}>Split in two</button><button class="btn sm" data-act="rjoin"${ED.shot >= n - 1 ? " disabled" : ""}>Join with the next</button><button class="btn sm danger" data-act="rcut"${n < 2 ? " disabled" : ""}>Remove shot</button></div></div>
    ${ED.shot ? `<div class="rfd"><h4>How this shot comes in</h4>${pickRow("cut", s.cut, [["whip", "Fast blur"], ["plain", "Plain cut"]])}</div>` : ""}<div class="rfd"><h4>Zoom on this shot</h4>${slider("zoom", s.zoom ?? (ED.shot % 2 ? 8 : 0), 0, 60, "Zoom")}</div>
    ${(ED.e.skip || []).length ? `<div class="rfd"><h4>Taken out of what you said</h4><div class="rgone">${ED.e.skip.map(([a, b]) => `<div><s>${esc(Array.from({length: b - a + 1}, (_, k) => wordAt(a + k)).join(" "))}</s><button class="btn sm" data-act="rputback" data-a="${a}" data-b="${b}">Put back</button></div>`).join("")}</div><p>Ums and lines you said twice are taken out for you</p></div>` : ""}
    <div class="rfd"><h4>Long pauses</h4><div class="row"><button class="btn sm" data-act="rtight">Take them out</button></div></div>${tgl("Less flashing", ED.e.calm, "calm", "No fast blurs between shots")}`;
}
function drawTl() {
  const r = reelOf(ED.id), T = ED.e.shots, gone = goneWords(), tx = g => Array.from({length: g[1] - g[0] + 1}, (_, i) => g[0] + i).filter(i => !gone.has(i)).map(wordAt).join(" ");
  put($("#retl"), `<div class="rlane shots"><span>Shots</span><div>${T.map((s, i) => { const j = ED.was.findIndex(w => w === s.from), k = j >= 0 && ED.f.shots[j]; return `<button style="flex:${lenOf(s)}" aria-pressed="${i === ED.shot}" data-act="rshot" data-i="${i}" aria-label="Shot ${i + 1}">${k ? `<img src="${rfile(r, k + ".jpg")}" alt="" loading="lazy">` : `<b>${i + 1}</b>`}</button>`; }).join("")}</div></div>
    <div class="rlane words"><span>Big words</span><div>${T.map(s => `<i style="flex:${lenOf(s)}"${bigOf(s).length ? "" : ' class="off"'}>${esc(bigOf(s).map(tx).join(" + "))}</i>`).join("")}</div></div>
    <div class="rlane caps"><span>What you say</span><div>${T.map(s => `<i style="flex:${lenOf(s)}">${esc(tx([s.from, s.to]))}</i>`).join("")}</div></div>`);
}
function splitShot(e) {
  const s = e.shots[ED.shot], t = ED.f.times; let best = null; const mid = s.src.reduce((a, [x, y]) => a + x + y, 0) / (2 * s.src.length);
  for (let i = s.from + 1; i <= s.to; i++) { const f = Math.round((t[i][0] - .06) * 30), d = Math.abs(f - mid); if (s.src.some(([x, y]) => f > x + 9 && f < y - 9) && (!best || d < best[2])) best = [i, f, d]; }
  if (!best) return toast("This shot is too short to split.", "bad"); const [i, f] = best, a = clone(s), b = clone(s);
  a.to = i - 1; b.from = i; a.src = s.src.filter(q => q[0] < f).map(([x, y]) => [x, Math.min(y, f)]); b.src = s.src.filter(q => q[1] > f).map(([x, y]) => [Math.max(x, f), y]);
  const G = bigOf(s); for (const [o, lo, hi] of [[a, s.from, i - 1], [b, i, s.to]]) { const on = G.flatMap(([p, q]) => Array.from({length: q - p + 1}, (_, k) => p + k)).filter(k => k >= lo && k <= hi); setBig(o, on.length ? on : []); delete o.dt; }
  b.cut = "plain"; delete b.media; e.shots.splice(ED.shot, 1, a, b);
}
function joinShot(e) { const a = e.shots[ED.shot], b = e.shots[ED.shot + 1], on = [...bigOf(a), ...bigOf(b)].flatMap(([p, q]) => Array.from({length: q - p + 1}, (_, k) => p + k)); a.to = b.to; a.src = [...a.src, ...b.src].reduce((o, q) => { const l = o[o.length - 1]; l && l[1] === q[0] ? l[1] = q[1] : o.push([...q]); return o; }, []); setBig(a, on); e.shots.splice(ED.shot + 1, 1); }
function postReel(r) {
  const d = $("#formdlg"), A = S.accounts || []; d.onclose = null;
  if (!A.length) {
    d.innerHTML = `<form method="dialog" class="dlg"><h2>Post this reel</h2><p class="help">Connect YouTube, Instagram or TikTok first, in Settings. You can also download the reel and post it yourself.</p><div class="dlg-foot"><button class="btn">Close</button><button type="button" class="btn primary" id="rpc">Connect an account</button></div></form>`;
    d.showModal(); $("#rpc").onclick = () => { d.close(); go("settings", "apps"); }; return;
  }
  d.innerHTML = `<form class="dlg" id="rpf"><h2>Post this reel</h2><label class="f">Title<input id="rpt" maxlength="100" value="${esc(r.post_title || r.title)}"></label><label class="f">Description<textarea id="rpd" rows="4" maxlength="2000">${esc(r.post_text || "")}</textarea></label>
    <div class="row" style="flex-wrap:wrap">${A.map(a => `<label class="ck"><input type="checkbox" value="${esc(a.id)}">${esc(a.label || a.name)}</label>`).join("")}</div><div class="dlg-foot"><button type="button" class="btn" id="rpx">Cancel</button><button class="btn" value="queue">Add to queue</button><button class="btn primary" value="now">Post now</button></div></form>`;
  d.showModal(); $("#rpx").onclick = () => d.close();
  $("#rpf").onsubmit = async e => {
    e.preventDefault(); const accounts = $$("#rpf input[type=checkbox]:checked").map(x => x.value), now = e.submitter?.value === "now", title = $("#rpt").value, text = $("#rpd").value;
    if (!accounts.length) return toast("Pick at least one account.", "bad");
    try { await send(`/api/reels/${r.id}/post`, {title, text, accounts, now}); Object.assign(r, {post_title: title, post_text: text}); d.close(); toast(now ? "Posting it now." : "Added to the queue.", "ok"); } catch (x) { toast(x.message, "bad"); }
  };
}
const RSET = {
  color: (e, v) => { v ? e.color = v : delete e.color; }, font: (e, v) => { v ? e.font = v : delete e.font; }, back: (e, v) => { v ? e.back = v : delete e.back; }, how: (e, v) => { e.shots[ED.shot].media.how = v; }, bed: (e, v) => { e.sound.bed = v; }, cut: (e, v) => { e.shots[ED.shot].cut = v; },
  dt: (e, v) => { const s = e.shots[ED.shot]; +v ? s.dt = +v : delete s.dt; }, music: (e, v) => { e.sound.music = +v; }, fx: (e, v) => { e.sound.fx = +v; }, zoom: (e, v) => { e.shots[ED.shot].zoom = +v; }, handle: (e, v) => { v.trim() ? e.handle = v.trim() : delete e.handle; }
};
const RTGL = {
  bigon: e => { const s = e.shots[ED.shot]; if (bigOf(s).length) { s.big = []; s.chest = null; } else { let b = s.from; for (let i = s.from; i <= s.to; i++) if (ED.f.words[i].length > ED.f.words[b].length) b = i; s.big = [[b, b]]; } },
  small: e => { const s = e.shots[ED.shot]; s.small === false ? delete s.small : s.small = false; }, scene: e => { const s = e.shots[ED.shot]; s.scene ? delete s.scene : s.scene = true; }, captions: e => { e.captions = e.captions === false; }, clean: e => { e.sound.clean = e.sound.clean === false; }, calm: e => { e.calm ? delete e.calm : e.calm = true; }
};
document.addEventListener("click", async e => {
  const b = e.target.closest("[data-act]"); if (!b || b.disabled) return; const a = b.dataset.act, d = b.dataset;
  if (a === "cmode") return setCreate(d.m); if (a === "rawpick") return pickFiles("video/*", newReel);
  if (a === "lookadd") return askLook(); if (a === "lookdel") { const l = rlook(d.id); if (l?.status === "ready" && !await ask("Delete this look?", "Reels already made with it stay as they are.", "Delete", true)) return; try { await api(`/api/looks/${d.id}`, {method: "DELETE"}); S.looks = S.looks.filter(x => x.id !== d.id); drawStylesPage(); } catch (x) { toast(x.message, "bad"); } return; }
  if (a === "rstyle") { S.wantStyle = d.s; const r = S.reels.find(x => ["looks", "ready"].includes(x.status)); if (r) { RV.swipe = true; RV.want = d.s; return go("r:" + r.id); } setCreate("raw"); return toast(`Drop a video, and see yourself in ${rname(d.s)}.`); }
  if (a === "rmenu" || a === "rdel") { const r = reelOf(d.id); if (!r || !await ask("Delete this reel?", `“${r.title}” and everything made for it will be gone.`, "Delete", true)) return; try { await api("/api/reels/" + r.id, {method: "DELETE"}); S.reels = S.reels.filter(x => x.id !== r.id); if (reelId() === r.id) { RV.mode = ""; go("reels"); } else render(); } catch (x) { toast(x.message, "bad"); } return; }
  if (a === "rretry") { try { Object.assign(reelOf(d.id), await send(`/api/reels/${d.id}/retry`)); drawReel(); } catch (x) { toast(x.message, "bad"); } return; }
  if (a === "clipstyle") { b.disabled = true; try { const r = await send("/api/reels", {job: d.j, clip: d.c}); S.reels = [r, ...S.reels]; $("#clipdlg").open && $("#clipdlg").close(); go("r:" + r.id); } catch (x) { toast(x.message, "bad"); b.disabled = false; } return; }
  if (!ED) return; const s = ED.e.shots[ED.shot];
  if (a === "retab") { ED.tab = d.t; ED.spell = ED.cutting = false; drawEd(false); }
  else if (a === "rshot") { ED.shot = +d.i; ED.spell = false; if (ED.video) { const v = $("#revid"); if (v) v.currentTime = ED.e.shots.slice(0, ED.shot).reduce((t, x) => t + lenOf(x), 0) + .1; drawEd(false); } else drawEd(true); }
  else if (a === "rword" && (ED.cutting || goneWords().has(+d.w))) cutWords(+d.w, +d.w, goneWords().has(+d.w));
  else if (a === "rputback") cutWords(+d.a, +d.b, true);
  else if (a === "rcutw") { ED.cutting = !ED.cutting; ED.spell = false; drawEd(false); }
  else if (a === "rword") { const w = +d.w, on = new Set(bigOf(s).flatMap(([p, q]) => Array.from({length: q - p + 1}, (_, k) => p + k))); on.has(w) ? on.delete(w) : on.add(w); edit(e => setBig(e.shots[ED.shot], on)); }
  else if (a === "rspell") { ED.spell = !ED.spell; ED.cutting = false; drawEd(false); }
  else if (a === "rset") { if ((ED.e[d.k] || "") !== d.x || ["how", "bed", "cut"].includes(d.k)) edit(e => RSET[d.k](e, d.x)); }
  else if (a === "rtgl") edit(e => RTGL[d.k](e));
  else if (a === "rsty") { if (ED.style !== d.s) { const was = snap(); ED.style = d.s; if (rst(d.s)) delete ED.e.back; ED.hist.push(was); ED.fut = []; changed(); } }
  else if (a === "rmed") edit(e => { const x = e.shots[ED.shot]; d.id ? x.media = {id: d.id, how: x.media?.how || "full"} : delete x.media; });
  else if (a === "rmedadd") pickFiles("image/*,video/*,.gif", async f => { S.libBusy = f.name; drawEd(false); const have = new Set((S.lib || []).map(i => i.id)); await libUpload([f]).catch(() => {}); S.libBusy = ""; const n = (S.lib || []).find(i => !have.has(i.id) && i.kind === "media"); n && ED ? edit(e => { e.shots[ED.shot].media = {id: n.id, how: "full"}; }) : drawEd(false); });
  else if (a === "rsplit") edit(splitShot); else if (a === "rjoin") edit(joinShot);
  else if (a === "rcut") edit(e => { e.shots.splice(ED.shot, 1); ED.shot = Math.min(ED.shot, e.shots.length - 1); });
  else if (a === "rtight") { try { const g = await send(`/api/reels/${ED.id}/tighten`, {edit: ED.e}); const n = ED.e.shots.reduce((t, x) => t + lenOf(x), 0) - g.edit.shots.reduce((t, x) => t + lenOf(x), 0); if (n < .1) return toast("No long pauses in this one."); edit(e => { e.shots = g.edit.shots; }); toast(`${n.toFixed(1)} seconds of pauses taken out.`, "ok"); } catch (x) { toast(x.message, "bad"); } }
  else if (a === "rplay") { ED.video = true; drawPic(); $("#revid")?.play().catch(() => {}); }
  else if (a === "rpost") postReel(reelOf(ED.id));
  else if (a === "rswipe") { RV.swipe = true; RV.want = ED.style; ED = null; RV.mode = ""; drawReel(); }
  else if (a === "rupdate") { b.disabled = true; clearTimeout(saveT); try { const g = await send(`/api/reels/${ED.id}/make`, {edit: ED.e, style: ED.style}); Object.assign(reelOf(ED.id), g); ED = null; RV.mode = ""; drawReel(); } catch (x) { toast(x.message, "bad"); b.disabled = false; } }
});
document.addEventListener("click", e => { const d = document.querySelector(".redl[open]"); if (d && (!d.contains(e.target) || e.target.closest("a"))) d.open = false; });
document.addEventListener("change", e => { if (e.target.id === "rawLang") lsSet("ck_rlang", e.target.value); const t = e.target; if (!ED || !t.closest("#rebd")) return; if (t.dataset.w) { const i = t.dataset.w, v = t.value.trim(); edit(x => { v && v !== ED.f.words[i] ? x.fix[i] = v : delete x.fix[i]; }); } else if (t.dataset.k && RSET[t.dataset.k]) edit(x => RSET[t.dataset.k](x, t.value)); });
document.addEventListener("keydown", e => {
  if (!reelId() || /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName) || document.querySelector("dialog[open]")) return;
  if (RV.mode === "swipe") { if (e.key === "ArrowRight") turn(RV.at + 1); else if (e.key === "ArrowLeft") turn(RV.at - 1); }
  else if (ED && (e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z") { e.preventDefault(); e.shiftKey ? stepBack(ED.fut, ED.hist) : stepBack(ED.hist, ED.fut); }
});
const overRaw = () => S.view === "overview" && createMode() === "raw";
document.addEventListener("dragover", e => { if (overRaw() && [...(e.dataTransfer?.types || [])].includes("Files")) { e.preventDefault(); $("#rawDrop")?.classList.add("over"); } });
document.addEventListener("dragleave", e => { if (!e.relatedTarget) $("#rawDrop")?.classList.remove("over"); });
document.addEventListener("drop", e => { if (!overRaw()) return; e.preventDefault(); e.stopImmediatePropagation(); $("#rawDrop")?.classList.remove("over"); const f = [...(e.dataTransfer?.files || [])][0]; if (f) newReel(f); }, true);
addEventListener("resize", () => { if (RV.mode === "swipe") turn(RV.at); });

/* what the page calls: a view opened, new facts from the server */
function reelView(v) {
  const view = $("#view"); if (!v.startsWith("r:")) { paintMain(); if (RV.mode !== "") { ED = null; RV.mode = ""; } }
  if (v === "reels") { view.innerHTML = `<div id="reelspage"></div>`; drawReelsPage(); return true; }
  if (v === "styles") { view.innerHTML = `<div id="stylespage"></div>`; drawStylesPage(); return true; }
  if (v.startsWith("r:")) { view.innerHTML = `<div id="reel" class="reelview"></div>`; openReel(v.slice(2)); return true; }
  RV.swipe = false; return false;
}
function renderReels() { drawReelsPage(); drawStylesPage(); drawCarry(); if (reelId()) drawReel(); }
