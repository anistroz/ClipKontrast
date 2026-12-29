/* "Creators we've scaled": the creators and campaigns ClipKontrast has grown, on the main page and on /launch.
   A page puts <section id="creators" class="ckc" data-cta="/launch"></section> where it should go and loads this file.
   Everything here is fixed text written by us, so the cards are built straight from it.
   On a wide screen the cards sit five to a row; on smaller screens they are one row you slide through. */
(function () {
  const root = document.getElementById("creators");

  // photo id, filter, niche, name, the line under the name, number, what it counts, a line about them, and where the
  // card's link goes: "@handle" = their Instagram, "earn" = a campaign on Earn (its views are counted by the page too),
  // "" = "Run a campaign like this" on /launch. The photo is /brand/creator-<id>.jpg (portrait, about 560x700); until
  // that file is there, the card shows a poster with their initials instead, so a new name can go up before its photo.
  const CREATORS = [
    ["speed", "gaming", "Streamer · GTA 6", "IShowSpeed", "GTA 6 clipping campaign", "100M", "monthly reach", "His GTA 6 streams, clipped into Shorts, Reels and TikToks every single day.", ""],
    ["kai", "gaming", "Streamer · GTA 6", "Kai Cenat", "GTA 6 clipping campaign", "80M", "monthly reach", "GTA 6 streams turned into a steady wall of clips across every platform.", ""],
    ["tjr", "finance", "Trader", "TJR", "$50K clipping campaign", "77.9M", "views on a $50K budget", "A $50,000 clipping campaign across TikTok, Instagram and YouTube.", ""],
    ["lacy", "gaming", "Streamer · GTA 6", "Lacy", "GTA 6 marathon stream", "50M", "views across platforms", "One GTA 6 marathon stream, clipped and pushed to every platform.", ""],
    ["biggboss", "entertainment", "TV · Watch parties", "Bigg Boss 20", "Watch parties by micro streamers", "50M", "views", "Micro streamers hosted watch parties, and their best moments were clipped every day.", ""],
    ["hormozi", "business", "Business · Author", "Alex Hormozi", "Book launch clipping", "30M", "views on launch reels", "Reels that pushed the launch of his best-selling book.", ""],
    ["nikhil", "podcast", "Podcast", "Nikhil Kamath", "Podcast clipping", "30M", "monthly reach", "Long podcast episodes cut into clips, every month.", ""],
    ["sapne", "entertainment", "Web series", "Sapne Vs Everyone", "Series clipping campaign", "30M", "views", "Scenes from the web series cut into Shorts and Reels.", ""],
    ["mizo", "gaming", "Gaming · GTA 6", "Mizo Plays", "Campaign on Earn", "4.5M", "views from 3,000+ clips", "GTA 6 launch streams, clipped into Shorts and Reels by our clippers on Earn.", "earn"],
    ["soty", "entertainment", "Series · Promos", "Student of the Year", "Promo clipping campaign", "15M", "views on a $10K budget", "Their promos, clipped and spread on a $10,000 budget.", ""],
    ["clavicular", "lifestyle", "Lifestyle", "Clavicular", "Daily Shorts & Reels", "20M", "views", "Daily Shorts and Reels, clipped and posted every day.", ""],
    ["togi", "lifestyle", "3D creator", "Togi", "3D video campaign", "20M", "views", "A campaign built on Togi's 3D videos.", ""],
    ["jonathan", "gaming", "Gaming · Football", "Jonathan Gaming", "Campaign on Earn", "6.6M", "views from 600 clips", "Football mobile game Diwali campaign with Sunil Chhetri, clipped by our clippers on Earn.", "earn"],
  ];
  // The campaigns ClipKontrast ran. Every other card is a creator who runs clipping campaigns with someone else: those
  // cards sit in their own section, are never called ours, and their numbers are never added to "views delivered".
  const OURS = new Set(["mizo", "jonathan", "soty", "biggboss", "sapne"]);
  // Photos used under a free licence (Wikimedia Commons): the licence asks for the photographer and the licence to be
  // named, so they're listed under the cards. id: [photographer, licence, licence link, the photo's page]
  const CREDITS = {
    speed: ["Chin Yu Chu", "CC BY-SA 2.0", "https://creativecommons.org/licenses/by-sa/2.0/", "https://commons.wikimedia.org/wiki/File:IShowSpeed_at_Chinatown_(Portrait)_01.jpg"],
    kai: ["Agent 00 Gaming", "CC BY 3.0", "https://creativecommons.org/licenses/by/3.0/", "https://commons.wikimedia.org/wiki/File:Kai_Cenat.png"],
    nikhil: ["Brian452", "CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0/", "https://commons.wikimedia.org/wiki/File:Picture_of_Nikhil_Kamath.jpg"],
  };
  // Only ClipKontrast's own campaigns count as views we delivered; the other creators' numbers are theirs.
  const MINE = CREATORS.filter(c => OURS.has(c[0])), THEIRS = CREATORS.filter(c => !OURS.has(c[0]));
  // The totals, and the views on our own cards, come from the site's one count (studio/earn.py, delivered()): the page calls
  // CK_COUNT with it, and how it writes a number. Until then the totals show a dash, never a number of their own.
  window.CK_COUNT = (o, fmt) => {
    if (!root || !o || !o.delivered) return;
    root.querySelector("#ckcViews").textContent = fmt(o.delivered) + "+";
    root.querySelector("#ckcRun").textContent = o.campaigns_run;
    const plain = n => (Math.floor(n / 1e5) / 10) + "M";
    for (const [id, v] of Object.entries(o.cards || {})) { const e = root.querySelector(`[data-id="${id}"] .ckc-n`); if (e && v >= 1e6) e.textContent = plain(v); }
    // where a card's number can be checked: that campaign's own results
    const go = o.proof && root.querySelector('[data-id="mizo"] .ckc-go');
    if (go) { go.href = (document.getElementById("sheet") ? "" : "/earn") + "#c=" + encodeURIComponent(o.proof); go.firstChild.textContent = "See the results "; }
  };
  if (!root) return;
  const TABS = [["all", "All"], ["gaming", "Gaming"], ["entertainment", "Entertainment"], ["business", "Business"], ["finance", "Finance"], ["podcast", "Podcasts"], ["lifestyle", "Lifestyle"]];
  // a poster's letters: one word gives its capitals (IShowSpeed: IS, TJR: TJR), more words the first and last that
  // start with a capital (Student of the Year: SY, Bigg Boss 20: BB)
  const initials = n => { const w = n.replace(/[^A-Za-z ]/g, "").split(/\s+/).filter(x => /^[A-Z]/.test(x));
    if (w.length > 1) return w[0][0] + w[w.length - 1][0];
    const one = w[0] || n;
    return one === one.toUpperCase() ? one.slice(0, 3) : (one.match(/[A-Z]/g) || [one[0]]).slice(0, 2).join(""); };
  const ARROW = '<svg viewBox="0 0 256 256" aria-hidden="true"><path d="M200,64V168a8,8,0,0,1-16,0V83.31L69.66,197.66a8,8,0,0,1-11.32-11.32L172.69,72H88a8,8,0,0,1,0-16H192A8,8,0,0,1,200,64Z"/></svg>';
  const cta = root.dataset.cta || "/launch";

  const css = `
#creators.ckc{padding:104px 0 112px;position:relative;width:100vw;margin-left:calc(50% - 50vw);box-sizing:border-box;overflow:hidden;background:#0D0A08;color:#F5EFEA;
  --ckl:#C6F432;--ckink:#1A2100;--ckcard:#17110E;--ckline:rgba(255,255,255,.12);--ckdim:#B3A69D;--ckfaint:#7E7169;--ckease:cubic-bezier(.2,.7,.2,1)}
#creators.ckc:before{content:"";position:absolute;left:50%;top:30px;width:min(1200px,100%);height:480px;transform:translateX(-50%);background:radial-gradient(closest-side,rgba(198,244,50,.10),transparent);pointer-events:none}
.ckc-wrap{max-width:1600px;margin:0 auto;padding:0 32px;position:relative}
.ckc-kick{display:flex;align-items:center;gap:8px;color:var(--ckl);font:500 12px "Geist Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase}
.ckc-kick i{width:6px;height:6px;border-radius:50%;background:var(--ckl);box-shadow:0 0 10px var(--ckl)}
.ckc-top{display:flex;align-items:flex-end;justify-content:space-between;gap:32px;flex-wrap:wrap}
#creators.ckc h2{font-size:clamp(38px,4.6vw,62px);line-height:1.02;letter-spacing:-.035em;margin:14px 0 0;font-weight:700;color:#F5EFEA;max-width:none}
#creators.ckc h2 .ckc-serif{font-family:"Instrument Serif",Georgia,serif;font-style:italic;font-weight:400;color:var(--ckl);font-size:1.06em;letter-spacing:-.01em}
#creators.ckc .ckc-lead{color:var(--ckdim);font-size:18px;max-width:560px;margin:16px 0 0}
.ckc-totals{display:flex;border:1px solid var(--ckline);border-radius:20px;background:rgba(27,21,17,.7)}
.ckc-totals div{padding:18px 26px}.ckc-totals div+div{border-left:1px solid rgba(255,255,255,.08)}
.ckc-totals b{display:block;font-size:34px;letter-spacing:-.03em;line-height:1}.ckc-totals b em{font-style:normal;color:var(--ckl)}
.ckc-totals span{display:block;font-size:13px;line-height:1.3;margin-top:7px;color:var(--ckfaint)}
.ckc-tabs{display:flex;gap:8px;overflow-x:auto;scrollbar-width:none;margin:40px -32px 26px;padding:2px 32px}.ckc-tabs::-webkit-scrollbar{display:none}
.ckc-tabs button{flex:none;border:1px solid var(--ckline);background:transparent;color:var(--ckdim);font:600 15px "Geist",system-ui,sans-serif;height:44px;padding:0 18px;border-radius:999px;cursor:pointer;transition:background .2s,color .2s,border-color .2s}
.ckc-tabs button small{font:500 11px "Geist Mono",ui-monospace,monospace;color:var(--ckfaint);margin-left:6px}
.ckc-tabs button:hover{color:#F5EFEA;border-color:rgba(255,255,255,.3)}
.ckc-tabs button[aria-pressed="true"]{background:var(--ckl);border-color:var(--ckl);color:var(--ckink)}.ckc-tabs button[aria-pressed="true"] small{color:#3A4A00}
.ckc-grid{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:22px;padding:4px 0 36px}
.ckc-c{display:flex;flex-direction:column;border-radius:26px;overflow:hidden;position:relative;background:var(--ckcard);border:1px solid var(--ckline);
  transition:transform .45s var(--ckease),box-shadow .45s var(--ckease),border-color .3s}
.ckc-c[hidden]{display:none}
.ckc-c:before{content:"";position:absolute;left:18%;right:18%;top:0;height:2px;background:linear-gradient(90deg,transparent,var(--ckl),transparent);opacity:.55;z-index:3}
.ckc-c:hover,.ckc-c:focus-within{transform:translateY(-6px);border-color:rgba(198,244,50,.55);box-shadow:0 34px 80px -30px rgba(198,244,50,.35)}
.ckc-ph{position:relative;aspect-ratio:1/1.08;overflow:hidden}
.ckc-art{position:absolute;inset:0;display:flex;flex-direction:column;justify-content:center;align-items:center;gap:10px;overflow:hidden;
  background:radial-gradient(120% 80% at 80% 0%,hsl(var(--ckh) 70% 45% / .35),transparent 60%),radial-gradient(90% 70% at 10% 100%,rgba(198,244,50,.28),transparent 65%),
  repeating-linear-gradient(135deg,rgba(255,255,255,.035) 0 1px,transparent 1px 14px),#120D0A}
.ckc-art b{font:800 clamp(72px,7vw,112px)/1 "Geist",system-ui,sans-serif;letter-spacing:-.06em;color:transparent;background:linear-gradient(180deg,#F5EFEA 20%,rgba(245,239,234,.12));-webkit-background-clip:text;background-clip:text;filter:drop-shadow(0 0 40px rgba(198,244,50,.18))}
.ckc-art span{font:italic 400 22px "Instrument Serif",Georgia,serif;color:var(--ckl);letter-spacing:.01em;padding:0 18px;text-align:center}
.ckc-ph img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:50% 20%;transition:transform .8s var(--ckease)}
.ckc-ph:after{content:"";position:absolute;inset:auto 0 0 0;height:45%;background:linear-gradient(rgba(23,17,14,0),var(--ckcard))}
.ckc-c:hover .ckc-ph img,.ckc-c:focus-within .ckc-ph img{transform:scale(1.05)}
.ckc-chip{position:absolute;left:14px;top:14px;z-index:2;font-size:12px;font-weight:700;letter-spacing:.04em;text-transform:uppercase;padding:7px 12px;border-radius:999px;background:rgba(13,10,8,.62);border:1px solid rgba(255,255,255,.16);color:#F5EFEA;display:flex;align-items:center;gap:7px}
.ckc-chip:before{content:"";width:6px;height:6px;border-radius:50%;background:var(--ckl)}
.ckc-in{display:flex;flex-direction:column;flex:1;padding:4px 22px 20px;margin-top:-26px;position:relative;z-index:2}
#creators.ckc .ckc-in h3{margin:0;font-size:24px;letter-spacing:-.025em;line-height:1.1;color:#F5EFEA;font-weight:750}
.ckc-h{font-size:14px;color:var(--ckl);margin-top:4px}
#creators.ckc .ckc-bio{font-size:14.5px;color:var(--ckdim);margin:12px 0 0;line-height:1.5}
.ckc-stat{margin-top:auto;padding-top:18px}
.ckc-stat div{border:1px solid var(--ckline);border-radius:16px;padding:14px 16px;background:rgba(255,255,255,.025)}
.ckc-n{display:block;font-size:36px;font-weight:800;letter-spacing:-.04em;line-height:1;color:var(--ckl);text-shadow:0 0 30px rgba(198,244,50,.22);white-space:nowrap}
.ckc-n.sm{font-size:29px}
.ckc-l{display:block;font:500 11.5px "Geist Mono",ui-monospace,monospace;letter-spacing:.06em;text-transform:uppercase;color:var(--ckfaint);margin-top:8px}
.ckc-go{display:flex;align-items:center;justify-content:space-between;margin-top:16px;padding-top:14px;border-top:1px solid rgba(255,255,255,.08);font-size:14px;font-weight:600;color:#E9E1DA;text-decoration:none;transition:color .2s}
.ckc-go:hover{color:var(--ckl)}.ckc-go svg{width:13px;height:13px;fill:currentColor}
.ckc-sub{margin:30px 0 20px;padding-top:34px;border-top:1px solid var(--ckline)}
#creators.ckc .ckc-sub h3{margin:0;font-size:clamp(26px,2.8vw,38px);letter-spacing:-.03em;line-height:1.1;color:#F5EFEA;font-weight:700}
#creators.ckc .ckc-sub h3 .ckc-serif{font-family:"Instrument Serif",Georgia,serif;font-style:italic;font-weight:400;color:var(--ckl)}
#creators.ckc .ckc-sub p{margin:10px 0 0;color:var(--ckdim);font-size:16px;max-width:640px}
.ckc-foot{display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap;margin-top:6px}
#creators.ckc .ckc-foot p{margin:0;color:var(--ckfaint);font-size:14px}
.ckc-btn{display:inline-flex;align-items:center;gap:8px;height:50px;padding:0 24px;border-radius:14px;background:var(--ckl);color:var(--ckink);font:600 16px "Geist",system-ui,sans-serif;text-decoration:none;box-shadow:0 10px 40px -8px rgba(198,244,50,.55);transition:transform .2s var(--ckease)}
#creators.ckc .ckc-cred{margin:18px 0 0;font-size:12px;line-height:1.6;color:var(--ckfaint)}#creators.ckc .ckc-cred a{color:var(--ckdim)}
.ckc-btn:hover{transform:translateY(-1px)}.ckc-btn svg{width:16px;height:16px;fill:currentColor}
@media (max-width:1180px){
  .ckc-grid{display:flex;gap:16px;overflow-x:auto;scroll-snap-type:x mandatory;scrollbar-width:none;margin:0 -32px;padding:6px 32px 34px;scroll-padding:0 32px}
  .ckc-grid::-webkit-scrollbar{display:none}
  .ckc-c{flex:none;width:min(80vw,320px);scroll-snap-align:start}
  .ckc-c:hover,.ckc-c:focus-within{transform:none}}
@media (max-width:760px){#creators.ckc{padding:72px 0 80px}.ckc-wrap{padding:0 20px}.ckc-tabs{margin:32px -20px 20px;padding:2px 20px}
  .ckc-grid{margin:0 -20px;padding:6px 20px 30px;scroll-padding:0 20px}
  .ckc-totals{width:100%}.ckc-totals div{flex:1;padding:14px}.ckc-totals b{font-size:24px}}
@media (prefers-reduced-motion:reduce){.ckc-c,.ckc-ph img{transition:none}.ckc-c:hover,.ckc-c:focus-within{transform:none}.ckc-c:hover .ckc-ph img{transform:none}}`;
  const style = document.createElement("style");
  style.textContent = css;
  document.head.appendChild(style);

  const nameOf = id => (CREATORS.find(c => c[0] === id) || [])[3] || id;
  const CREDITS_HTML = () => Object.entries(CREDITS).map(([id, [by, lic, licUrl, page]]) =>
    `${nameOf(id)} by <a href="${page}" target="_blank" rel="noopener noreferrer">${by}</a>, cropped, <a href="${licUrl}" target="_blank" rel="noopener noreferrer">${lic}</a>`).join(" · ");
  const count = (k) => String(k === "all" ? CREATORS.length : CREATORS.filter((c) => c[1] === k).length).padStart(2, "0");
  const card = ([img, cat, niche, name, sub, num, what, bio, link], i) => `
  <article class="ckc-c" data-cat="${cat}" data-id="${img}">
    <div class="ckc-ph" style="--ckh:${(i * 47) % 360}deg"><div class="ckc-art" aria-hidden="true"><b>${initials(name)}</b><span>${name}</span></div><img src="/brand/creator-${img}.jpg" alt="${name}" loading="lazy" decoding="async" width="560" height="700" onerror="this.remove()"><span class="ckc-chip">${niche}</span></div>
    <div class="ckc-in">
      <h3>${name}</h3><div class="ckc-h">${sub}</div>
      <p class="ckc-bio">${bio}</p>
      <div class="ckc-stat"><div><b class="ckc-n${num.length > 7 ? " sm" : ""}">${num}</b><span class="ckc-l">${what}</span></div></div>
      ${link.startsWith("@")
        ? `<a class="ckc-go" href="https://www.instagram.com/${link.slice(1)}/" target="_blank" rel="noopener noreferrer">Visit Instagram ${ARROW}</a>`
        : link === "earn" ? `<a class="ckc-go" href="/earn#campaigns">See campaigns ${ARROW}</a>`
        : `<a class="ckc-go" href="${cta}">Run a campaign like this ${ARROW}</a>`}
    </div>
  </article>`;
  root.innerHTML = `
<div class="ckc-wrap">
  <div class="ckc-top">
    <div><div class="ckc-kick"><i></i>Track record</div>
      <h2>Creators we've <span class="ckc-serif">scaled</span></h2>
      <p class="ckc-lead">Streamers and shows whose clipping campaigns ClipKontrast ran. Short-form clips that moved their numbers, not just their feeds.</p></div>
    <div class="ckc-totals"><div><b id="ckcViews">–</b><span>views delivered</span></div><div><b id="ckcRun">–</b><span>campaigns run</span></div></div>
  </div>
  <div class="ckc-tabs" role="group" aria-label="Show creators by type">${TABS.map(([k, t], i) => `<button type="button" data-k="${k}" aria-pressed="${i ? "false" : "true"}">${t}<small>${count(k)}</small></button>`).join("")}</div>
  <div class="ckc-grid">${MINE.map(card).join("")}</div>
  <div class="ckc-sub"><h3>Creators running <span class="ckc-serif">clipping campaigns</span></h3>
    <p>The biggest names already grow with clipping. These are their campaigns, run by them and other teams, not by ClipKontrast. Yours could be next.</p></div>
  <div class="ckc-grid">${THEIRS.map(card).join("")}
  </div>
</div>
<div class="ckc-wrap ckc-foot"><p>Views delivered counts every campaign ClipKontrast ran, including ones without a card here. The creators in the second row run their own campaigns, and their numbers are never added.</p>
  <a class="ckc-btn" href="${cta}">Launch your campaign ${ARROW}</a></div>
${Object.keys(CREDITS).length ? `<div class="ckc-wrap"><p class="ckc-cred">Photos: ${CREDITS_HTML()}.</p></div>` : ""}`;

  root.querySelector(".ckc-tabs").addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    root.querySelectorAll(".ckc-tabs button").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    root.querySelectorAll(".ckc-c").forEach((c) => { c.hidden = b.dataset.k !== "all" && c.dataset.cat !== b.dataset.k; });
    root.querySelectorAll(".ckc-grid").forEach((g) => { g.scrollLeft = 0; });   // on a phone the rows slide; start them at the first card again
  });
})();
