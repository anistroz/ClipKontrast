/* Add your take: the person's own words on a clip (studio/take.py). One window with three steps: choose how you appear, record
   (or pick a video from your phone), and what is ready before it's posted. Uses the page's own helpers ($, esc, ic, api, send, toast, S). */
const TKHOW = {top: ["You on top", "Your video above the clip"], cut: ["You, cut out", "You stand in front of the clip"], voice: ["Voice only", "No face, just your voice"]};
const TKWHEN = {before: "Before the clip", over: "Over the clip", halfway: "Stop it halfway"};
const TKMAX = 60;
let TK = null;                                   // what the window is doing now
const tkClip = () => { const j = TK && jobOf(TK.jid), c = j?.clips.find(x => x.id === TK.cid); return c ? [j, c] : [null, null]; };
const tkMaking = c => c.take?.state === "making" || c.status === "queued" || c.status === "rendering";
const tkHas = c => !!c.take?.open;
const tkSecs = n => `${Math.max(1, Math.round(n))}s`, tkClock = s => `${Math.floor(s / 60)}:${String(Math.floor(s) % 60).padStart(2, "0")}`;
const tkMe = `<svg viewBox="0 0 100 100" preserveAspectRatio="xMidYMax meet" aria-hidden="true"><circle cx="50" cy="38" r="19"/><path d="M12 100c0-24 16-36 38-36s38 12 38 36z"/></svg>`;
const tkBars = `<span class="tkbars" aria-hidden="true">${[3, 5, 9, 6, 11, 8, 4, 7, 12, 9, 5, 8, 10, 6, 3].map(h => `<i style="height:${h * 8}%"></i>`).join("")}</span>`;
const tkPic = (how, src, live = "") => `<span class="tkpic ${how}${live ? " live" : ""}"><img src="${src}" alt="">${how === "voice" ? tkBars : `<span class="tkme">${live || tkMe}</span>`}</span>`;

async function openTake(jid, cid) {
  const c = jobOf(jid)?.clips.find(x => x.id === cid); if (!c) return;
  if (c.status !== "done") return toast("This clip isn't made yet. Add your take when it has finished.", "bad");
  if ($("#clipdlg").open) $("#clipdlg").close();
  TK = {jid, cid, slot: "open", step: "", how: c.take?.how || "top", when: c.take?.when || "before", q: 0, info: null, sig: ""};
  const d = $("#takedlg"); d.innerHTML = ""; d.showModal(); drawTake();
  await tkInfo();
}
async function tkInfo() {
  const t = TK; if (!t) return;
  try { const i = await api(`/api/jobs/${t.jid}/clips/${encodeURIComponent(t.cid)}/take`); if (TK === t) { t.info = i; drawTake(true); } } catch (e) { toast(e.message, "bad"); }
}
function tkOff() { if (!TK) return; clearInterval(TK.timer); try { TK.rec && TK.rec.state !== "inactive" && TK.rec.stop(); } catch {} TK.stream?.getTracks().forEach(t => t.stop()); TK.stream = TK.rec = null; }
function tkDrop() { if (TK?.url) URL.revokeObjectURL(TK.url); if (TK) TK.url = TK.file = null; }

function tkLine(c) {
  const t = c.take || {}, len = c.end - c.start - (c.tightened || 0), when = TK.when;
  const you = n => `<b style="flex:${Math.max(5, n || 8)}">You${n ? " · " + tkSecs(n) : ""}</b>`, clip = (f, n) => `<span style="flex:${Math.max(5, f)}">${n}</span>`;
  const o = TK.slot === "open" && TK.took || t.open?.secs, last = TK.slot === "last" ? you(TK.took) : t.last ? you(t.last.secs) : "";
  return `<div class="tkl" aria-hidden="true">${when === "halfway" ? clip(len / 2, "Clip") + you(o) + clip(len / 2, "Clip") + last
    : when === "over" ? `<span class="both" style="flex:${Math.max(8, len)}"><b>You${o ? " · " + tkSecs(o) : ""}</b>The clip · ${tkSecs(len)}</span>${last}` : you(o) + clip(len, "The clip · " + tkSecs(len)) + last}</div>`;
}
function drawTake(force) {
  const d = $("#takedlg"); if (!TK || !d.open) return;
  const [j, c] = tkClip(); if (!c) { d.close(); return; }
  if (["cam", "rec", "review", "send"].includes(TK.step) && !force) return;                       // nothing on the server changes these
  const making = tkMaking(c), step = ["cam", "rec", "review", "send"].includes(TK.step) ? TK.step : making ? "making" : TK.step === "pick" || !(tkHas(c) && c.plain) ? "pick" : "ready";
  const sig = [step, c.version, c.status, c.take?.state, c.take?.error, TK.how, TK.when, TK.q, TK.slot, !!TK.info, JSON.stringify(c.posts || {})].join("|");
  if (step === "making") { clearTimeout(TK.poll); TK.poll = setTimeout(() => TK && tick(), 1000); }
  if (TK.was === "making" && step !== "making") { TK.was = step; tkInfo(); if (c.take?.state === "done") toast("Your take is on the clip.", "ok"); }
  if (sig === TK.sig && !force) { if (step === "making") tkBar(c); return; }
  TK.sig = sig; TK.was = step;
  const m = `/media/${j.id}/`, plain = TK.info?.plain || c.plain || c, cover = `${m}${esc(plain.cover)}?v=${c.version}`, video = `<video src="${m}${esc(c.file)}?v=${c.version}" poster="${m}${esc(c.cover)}?v=${c.version}" controls playsinline></video>`;
  const close = `<button class="btn icon ghost tkx" data-act="tkclose" aria-label="Close">${ic("x")}</button>`;
  const page = (left, right, mid) => { d.innerHTML = `${close}<div class="tkg"><div class="tkp"><div class="ph">${left}</div>${tkLine(c)}</div><div class="tkr${mid ? " mid" : ""}">${right}</div></div>`; };
  const last = TK.slot === "last", Q = TK.info ? (last ? TK.info.last : TK.info.questions) : [];
  const phone = `<button class="btn" data-act="tkfile">${ic("up")}Use a video from my phone</button>`;

  if (step === "pick") {
    const had = tkHas(c), moved = had && (TK.how !== c.take.how || TK.when !== c.take.when || !c.plain);
    page(tkPic(TK.how, cover), `<h2 id="tkh">${last ? "Your last word" : "Add your take"}</h2>
      <p>${last ? "One line after the clip has played. You appear the same way as before." : "Say something of your own on this clip. YouTube and Instagram now show clips with nothing added to fewer people."}</p>
      ${c.take?.error ? `<div class="tkerr" role="alert">${ic("warn")}<span>${esc(c.take.error)}</span></div>` : ""}
      ${last ? "" : `<h3>How you appear</h3><div class="tka">${Object.entries(TKHOW).map(([k, v]) => `<button data-act="tkhow" data-v="${k}" aria-pressed="${k === TK.how}">${tkPic(k, cover)}${v[0]}<small>${v[1]}</small></button>`).join("")}</div>
      <h3>When</h3><div class="tkw">${Object.entries(TKWHEN).map(([k, v]) => `<button data-act="tkwhen" data-v="${k}" aria-pressed="${k === TK.when}">${v}</button>`).join("")}</div>`}
      <h3>Not sure what to say? Answer one of these</h3><div class="tkq">${Q.map((x, i) => `<button data-act="tkq" data-v="${i}" aria-pressed="${i === TK.q}">${esc(x)}</button>`).join("")}</div>
      <div class="tkf">${had && !last ? `<button class="btn primary" data-act="tksave"${moved ? "" : " disabled"}>${ic("check")}Save</button><button class="btn" data-act="tkrec"><i class="dot"></i>Record again</button>${phone}` : `<button class="btn tkrecb" data-act="tkrec"><i></i>Record</button>${phone}`}
        ${had ? `<button class="btn ghost" data-act="tkback">Back</button>` : ""}</div>`);
  } else if (step === "cam" || step === "rec") {
    page(tkPic(TK.voice ? "voice" : TK.how, cover, `<video id="tkcam" class="mir" autoplay muted playsinline></video>`), `<p>Answer in your own words</p><div class="say">${esc(Q[TK.q] || "What do you think of this clip?")}</div>
      <p>5 to 15 seconds is enough. You can record it again as many times as you like.</p>
      <div class="tkf">${step === "rec" ? `<button class="btn dark" data-act="tkstop">${ic("stop")}Stop</button><button class="btn ghost" data-act="tkrec">Start over</button>` : `<button class="btn" disabled>${TK.count ? "Get ready" : "Starting the " + (TK.voice ? "microphone" : "camera")}</button><button class="btn ghost" data-act="tkback">Cancel</button>`}</div>`, true);
    $(".tkp .ph", d).insertAdjacentHTML("beforeend", step === "rec" ? `<span class="st"><i></i><span id="tkt">0:00</span></span>` : TK.count ? `<span class="cnt" aria-live="assertive">${TK.count}</span>` : "");
    const v = $("#tkcam"); if (v && TK.stream) v.srcObject = TK.stream;
  } else if (step === "review" || step === "send") {
    const send_ = step === "send";
    page(TK.voice ? `<div class="tkmic">${tkBars}<audio src="${TK.url}" controls></audio></div>` : `<video src="${TK.url}" controls playsinline></video>`, `<h2 id="tkh">${send_ ? "Adding it to your clip" : "Happy with it?"}</h2>
      <p>${send_ ? "Keep this open while your recording is sent." : "The silence at both ends is cut for you, and what you say is written on screen."}</p>${send_ ? `<div class="tkbar"><i id="tkup" style="width:${TK.pct || 0}%"></i></div>` : ""}
      <div class="tkf"><button class="btn primary" data-act="tkuse"${send_ ? " disabled" : ""}>${ic("check")}Use this</button>${send_ ? "" : `<button class="btn" data-act="tkagain">${TK.picked ? "Choose another" : "Record again"}</button><button class="btn ghost" data-act="tkback">Cancel</button>`}</div>`, true);
  } else if (step === "making") {
    page(tkPic(TK.how, cover), `<h2 id="tkh">Making your version</h2><p id="tkst" aria-live="polite"></p><div class="tkbar"><i id="tkup"></i></div><p class="tkn">You can close this. It carries on, and your clip is ready in My videos.</p>`, true);
    tkBar(c);
  } else {
    const t = c.take, i = TK.info || {}, out = Object.values(c.posts || {}).filter(p => ["posted", "scheduled", "posting"].includes(p.status));
    const row = (ok, title, text, btn = "") => `<li class="${ok === true ? "" : ok === false ? "w" : "n"}"><i>${ok === true ? ic("check") : ok === false ? "!" : ic("plus")}</i><div><b>${title}</b><span>${text}</span></div><span class="bt">${btn}</span></li>`;
    page(video, `<h2 id="tkh">Ready to post</h2><p>What to look at before it goes out, checked on this clip.</p>
      ${t.error ? `<div class="tkerr" role="alert">${ic("warn")}<span>${esc(t.error)}</span></div>` : ""}<ul class="chk">
      ${row(true, "Something of your own", `${Math.round(t.open.secs)} seconds of your voice${t.open.video && t.how !== "voice" ? " and face" : ""}`, `<button class="btn sm" data-act="tkchange">Change</button>`)}
      ${t.open.words ? "" : row(false, "No words on screen", "What you said couldn't be made out, so it isn't written. Record it again closer to the microphone if you want captions.")}
      ${t.last ? row(true, "Your last word", `${Math.round(t.last.secs)} seconds after the clip`, `<button class="btn sm" data-act="tklast">Record again</button><button class="btn sm ghost" data-act="tknolast">Take off</button>`)
        : row(null, "Your last word", "One line after the clip, like a question for the viewer. Only if you want to.", `<button class="btn sm" data-act="tklast">Add</button>`)}
      ${!TK.info ? "" : i.credited ? row(true, "The creator is credited", `${esc(i.credited)} is ${i.on_video ? "on the video" : "in the text"}`)
        : row(false, "Nobody is credited", i.could ? `Put ${esc(i.could)} on the video, so people know whose clip it is.` : "Write the creator's @name in the description, so people know whose clip it is.", i.could ? `<button class="btn sm" data-act="tktag">Add it</button>` : `<button class="btn sm" data-act="tkpost">Open the text</button>`)}
      ${out.length ? row(false, "Already on " + (out.length === 1 ? "an account" : out.length + " accounts"), `${esc(out.map(p => p.account_name).join(", "))}. The same clip twice usually does worse the second time.`) : ""}
      ${c.music >= .35 ? row(false, "Music in the background", "YouTube or Instagram may mute it.") : ""}</ul>
      <p class="tkn">Nobody can promise views.</p>
      <div class="tkf"><button class="btn primary" data-act="tkpost">${ic("send")}Post</button><a class="btn" href="${m}${esc(c.file)}?download=1">${ic("down")}Download</a><button class="btn ghost" data-act="tkremove">Take it off the clip</button></div>`);
  }
}
function tkBar(c) {
  const s = $("#tkst"), b = $("#tkup"), t = c.take || {}, clip = c.status !== "done";
  if (s) s.textContent = clip ? "Making the clip again first" : (t.stage || "Waiting its turn"); if (b) b.style.width = (clip ? 3 : Math.max(3, t.progress || 0)) + "%";
}

/* ---------------------------------------------------------------- recording */
const tkMime = voice => (voice ? ["audio/webm;codecs=opus", "audio/mp4", "audio/webm"] : ["video/webm;codecs=vp8,opus", "video/webm;codecs=h264,opus", "video/webm", "video/mp4"]).find(m => window.MediaRecorder && MediaRecorder.isTypeSupported(m)) || "";
async function tkRecord() {
  const t = TK; tkOff(); tkDrop(); t.voice = t.how === "voice"; t.picked = false; t.took = 0; t.count = 0;
  if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) return toast("This window can't record. Film it on your phone, then press Use a video from my phone.", "bad");
  t.step = "cam"; drawTake(true);
  let st;
  try {
    st = await navigator.mediaDevices.getUserMedia({audio: {echoCancellation: true, noiseSuppression: true, autoGainControl: true}, video: t.voice ? false : {width: {ideal: 1920}, height: {ideal: 1080}, frameRate: {ideal: 30}, facingMode: "user"}});
  } catch (e) {
    if (TK !== t || t.step !== "cam") return; t.step = "pick"; drawTake(true); const what = t.voice ? "microphone" : "camera or microphone";
    return toast(e.name === "NotAllowedError" ? `The ${what} is blocked. Allow it for ClipKontrast, in the address bar or in Windows Settings, Privacy, then press Record again.`
      : e.name === "NotFoundError" || e.name === "OverconstrainedError" ? `No ${what} was found. Plug one in, or press Use a video from my phone.`
      : e.name === "NotReadableError" ? `Another app is using the ${what}. Close it, then press Record again.` : `The ${what} couldn't be started. Use a video from your phone instead.`, "bad");
  }
  const gone = () => TK !== t || t.stream !== st || !$("#takedlg").open;
  if (TK !== t || t.step !== "cam" || !$("#takedlg").open) return st.getTracks().forEach(x => x.stop());
  t.stream = st;
  for (t.count = 3; t.count; t.count--) { drawTake(true); await new Promise(r => setTimeout(r, 700)); if (gone()) return; }
  const mime = tkMime(t.voice), bits = [];
  let rec; try { rec = new MediaRecorder(st, {...(mime ? {mimeType: mime} : {}), videoBitsPerSecond: 8e6, audioBitsPerSecond: 160000}); rec.start(500); }
  catch { tkOff(); t.step = "pick"; drawTake(true); return toast("Recording couldn't be started. Use a video from your phone instead.", "bad"); }
  t.rec = rec; t.step = "rec"; const from = performance.now(); drawTake(true); $('[data-act="tkstop"]')?.focus();
  rec.ondataavailable = e => e.data.size && bits.push(e.data);
  rec.onstop = () => {
    if (TK !== t || t.rec !== rec) return;                                        // started over, or closed
    t.took = (performance.now() - from) / 1000; tkOff();
    const type = (rec.mimeType || mime || "video/webm").split(";")[0], ext = type.includes("mp4") ? (t.voice ? ".m4a" : ".mp4") : ".webm";
    t.file = new File(bits, "take" + ext, {type}); t.url = URL.createObjectURL(t.file); t.step = "review"; drawTake(true);
  };
  t.timer = setInterval(() => { const s = (performance.now() - from) / 1000, e = $("#tkt"); if (e) e.textContent = tkClock(s); if (s >= TKMAX) tkStop(); }, 250);
}
function tkStop() { clearInterval(TK.timer); if (TK.rec && TK.rec.state !== "inactive") TK.rec.stop(); }
function tkFile() {
  const t = TK;
  pickFiles("video/*,audio/*", async f => {
    if (TK !== t) return;
    const voice = /^audio\//.test(f.type), url = URL.createObjectURL(f);
    const secs = await new Promise(ok => { const v = document.createElement(voice ? "audio" : "video"); v.preload = "metadata"; v.onloadedmetadata = () => ok(isFinite(v.duration) ? v.duration : 0); v.onerror = () => ok(0); v.src = url; });
    if (TK !== t) return URL.revokeObjectURL(url);
    if (secs > TKMAX + 1) { URL.revokeObjectURL(url); return toast("A take can be up to a minute long. Trim it on your phone first.", "bad"); }
    tkOff(); tkDrop(); Object.assign(t, {file: f, url, voice, picked: true, took: secs, step: "review"}); drawTake(true);
  });
}
async function tkUse() {
  const t = TK; if (!t.file || t.step !== "review") return; t.step = "send"; t.pct = 0; drawTake(true);
  try {
    const got = await sendRaw(t.file, "take", p => { t.pct = p; const b = TK === t && $("#tkup"); if (b) b.style.width = p + "%"; }, {job: t.jid, clip: t.cid, slot: t.slot, how: t.how, when: t.when});
    const c = jobOf(t.jid)?.clips.find(x => x.id === t.cid); if (c) c.take = got.take;
    if (TK === t) { tkDrop(); t.step = ""; t.slot = "open"; t.took = 0; drawTake(true); } tick();
  } catch (e) { if (TK === t) { t.step = "review"; drawTake(true); } toast(e.message, "bad"); }
}
async function tkAsk(method, body) {
  const t = TK; try { const j = await api(`/api/jobs/${t.jid}/clips/${encodeURIComponent(t.cid)}/take`, {method, headers: {"Content-Type": "application/json"}, ...(body ? {body: JSON.stringify(body)} : {})}); tkGot(j); if (TK === t) { t.step = ""; drawTake(true); } }
  catch (e) { toast(e.message, "bad"); }
}
function tkGot(j) { const i = S.jobs.findIndex(x => x.id === j.id); if (i >= 0) S.jobs[i] = {...S.jobs[i], ...j}; render(); }

document.addEventListener("click", async e => {
  const b = e.target.closest("[data-act]"); if (!b || b.disabled) return; const a = b.dataset.act, v = b.dataset.v;
  if (a === "take") return openTake(b.dataset.j, b.dataset.c);
  if (!TK || !a.startsWith("tk")) return;
  const [, c] = tkClip(), again = sel => { drawTake(true); $(sel)?.focus(); };
  if (a === "tkclose") $("#takedlg").close();
  else if (a === "tkhow") { TK.how = v; again(`[data-act=tkhow][data-v=${v}]`); }
  else if (a === "tkwhen") { TK.when = v; again(`[data-act=tkwhen][data-v=${v}]`); }
  else if (a === "tkq") { TK.q = +v; again(`[data-act=tkq][data-v="${v}"]`); }
  else if (a === "tkrec") tkRecord();
  else if (a === "tkstop") tkStop();
  else if (a === "tkfile") tkFile();
  else if (a === "tkagain") TK.picked ? tkFile() : tkRecord();
  else if (a === "tkuse") tkUse();
  else if (a === "tkback") { const inside = TK.step !== "pick"; tkOff(); tkDrop(); TK.took = 0; if (inside && !(TK.slot === "last" && tkHas(c))) TK.step = "pick"; else Object.assign(TK, {step: "", slot: "open", how: c?.take?.how || TK.how, when: c?.take?.when || TK.when}); drawTake(true); }
  else if (a === "tkchange") { Object.assign(TK, {step: "pick", slot: "open", q: 0}); drawTake(true); }
  else if (a === "tklast") { Object.assign(TK, {step: "pick", slot: "last", q: 0}); drawTake(true); }
  else if (a === "tksave") tkAsk("POST", {how: TK.how, when: TK.when});
  else if (a === "tknolast") tkAsk("POST", {last: false});
  else if (a === "tkremove") { const t = TK; if (await ask("Take it off the clip?", "The clip goes back to how it was. Your recording is deleted.", "Take it off", true) && TK === t) { await tkAsk("DELETE"); } }
  else if (a === "tktag") { const t = TK; b.disabled = true; try { tkGot(await send(`/api/jobs/${t.jid}/clips/${encodeURIComponent(t.cid)}/render`, {tag: true})); drawTake(true); } catch (x) { toast(x.message, "bad"); b.disabled = false; } }
  else if (a === "tkpost") { const {jid, cid} = TK; $("#takedlg").close(); openClip(jid, cid); requestAnimationFrame(() => requestAnimationFrame(() => $("#dposts")?.scrollIntoView({block: "center"}))); }
});
$("#takedlg").addEventListener("close", () => { tkOff(); tkDrop(); clearTimeout(TK?.poll); TK = null; $("#takedlg").innerHTML = ""; });
$("#takedlg").addEventListener("cancel", e => { if (TK && ["rec", "review", "send"].includes(TK.step)) { e.preventDefault(); toast("Press Cancel or the cross to close this.", ""); } });
