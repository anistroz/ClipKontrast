/* "Creators we've scaled": the creators and campaigns ClipKontrast has grown, on the main page and on /launch.
   A page puts <section id="creators" class="ckc" data-cta="/launch"></section> where it should go and loads this file.
   Everything here is fixed text written by us, so the cards are built straight from it. */
(function () {
  const root = document.getElementById("creators");
  if (!root) return;

  const TOTALS = [["48M", "+", "views & impressions"], ["500K", "+", "followers grown"], ["10", "", "creators & brands"]];
  // photo, filter, niche, name, Instagram handle ("" = a campaign on Earn), number, what it counts, one line about them
  const CREATORS = [
    ["mizo", "gaming", "Gaming · GTA 6", "Mizo Plays", "", "20M+", "views from 3,000+ clips", "GTA 6 launch streams, clipped by our clippers on Earn."],
    ["iman", "business", "Edtech", "Iman Gadzhi", "imangadzhi", "25M", "monthly reach", "Founder of Educate.io and IAG Media."],
    ["sabri", "business", "Agency founder", "Sabri Suby", "sabrisuby", "7M", "views in one month", "Founder of King Kong, best-selling author."],
    ["jonathan", "gaming", "Gaming · eFootball", "Jonathan Gaming", "", "10M+", "views from 1,000+ clips", "eFootball Diwali campaign, clipped by our clippers on Earn."],
    ["umar", "finance", "Trader", "Umar Punjabi", "umarpnj", "0 → 450K+", "followers", "Full-time crypto and forex trader in Dubai."],
    ["alex", "finance", "Forex", "Alex Gonzalez", "fxalexg", "5M", "views in 15 days", "Forex trader, founder of Swing Trading Lab."],
    ["daniel", "lifestyle", "E-commerce", "Daniel Bitton", "danielbitton", "5M+", "impressions", "E-commerce and DTC founder."],
    ["ben", "lifestyle", "Luxury", "Ben Azoulay", "king_azoulay", "1.5M", "views in 3 days · trial", "Exotic cars and private aviation brand."],
    ["niv", "business", "SMMA agency", "Niv Kochavi", "niv0ne", "2K → 100K+", "followers", "16-year-old SMMA agency founder."],
    ["jack", "podcast", "Podcaster", "Jack Neel", "jackhneel", "300K+", "views on the first reel · trial", "Podcast host turning long episodes into short-form."],
  ];
  const TABS = [["all", "All"], ["business", "Business"], ["finance", "Finance"], ["lifestyle", "Lifestyle"], ["gaming", "Gaming"], ["podcast", "Podcasts"]];
  const ARROW = '<svg viewBox="0 0 256 256" aria-hidden="true"><path d="M200,64V168a8,8,0,0,1-16,0V83.31L69.66,197.66a8,8,0,0,1-11.32-11.32L172.69,72H88a8,8,0,0,1,0-16H192A8,8,0,0,1,200,64Z"/></svg>';
  const cta = root.dataset.cta || "/launch";

  const css = `
#creators.ckc{padding:100px 0 108px;position:relative;overflow:hidden;background:#0D0A08;color:#F5EFEA;
  --ckl:#C6F432;--ckink:#1A2100;--ckcard:#1B1511;--ckline:rgba(255,255,255,.14);--ckdim:#B3A69D;--ckfaint:#7E7169;--ckease:cubic-bezier(.2,.7,.2,1)}
#creators.ckc:before{content:"";position:absolute;left:50%;top:30px;width:min(980px,100%);height:440px;transform:translateX(-50%);background:radial-gradient(closest-side,rgba(198,244,50,.10),transparent);pointer-events:none}
.ckc-wrap{max-width:1160px;margin:0 auto;padding:0 24px;position:relative}
.ckc-kick{display:flex;align-items:center;gap:8px;color:var(--ckl);font:500 12px "Geist Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase}
.ckc-kick i{width:6px;height:6px;border-radius:50%;background:var(--ckl);box-shadow:0 0 10px var(--ckl)}
.ckc-top{display:flex;align-items:flex-end;justify-content:space-between;gap:32px;flex-wrap:wrap}
#creators.ckc h2{font-size:clamp(36px,4.4vw,54px);line-height:1.04;letter-spacing:-.035em;margin:14px 0 0;font-weight:700;color:#F5EFEA;max-width:none}
#creators.ckc h2 .ckc-serif{font-family:"Instrument Serif",Georgia,serif;font-style:italic;font-weight:400;color:var(--ckl);font-size:1.06em;letter-spacing:-.01em}
.ckc-lead{color:var(--ckdim);font-size:17px;max-width:520px;margin:14px 0 0}
.ckc-totals{display:flex;border:1px solid var(--ckline);border-radius:18px;background:rgba(27,21,17,.7)}
.ckc-totals div{padding:16px 22px}.ckc-totals div+div{border-left:1px solid rgba(255,255,255,.08)}
.ckc-totals b{display:block;font-size:30px;letter-spacing:-.03em;line-height:1}.ckc-totals b em{font-style:normal;color:var(--ckl)}
.ckc-totals span{display:block;font-size:12.5px;line-height:1.3;margin-top:6px;color:var(--ckfaint)}
.ckc-bar{display:flex;align-items:center;justify-content:space-between;margin:38px 0 22px;gap:16px}
.ckc-tabs{display:flex;gap:8px;overflow-x:auto;scrollbar-width:none;margin:0 -24px;padding:2px 24px}.ckc-tabs::-webkit-scrollbar{display:none}
.ckc-tabs button{flex:none;border:1px solid var(--ckline);background:transparent;color:var(--ckdim);font:600 14px "Geist",system-ui,sans-serif;height:40px;padding:0 16px;border-radius:999px;cursor:pointer;transition:background .2s,color .2s,border-color .2s}
.ckc-tabs button small{font:500 11px "Geist Mono",ui-monospace,monospace;color:var(--ckfaint);margin-left:6px}
.ckc-tabs button:hover{color:#F5EFEA;border-color:rgba(255,255,255,.3)}
.ckc-tabs button[aria-pressed="true"]{background:var(--ckl);border-color:var(--ckl);color:var(--ckink)}.ckc-tabs button[aria-pressed="true"] small{color:#3A4A00}
.ckc-arrows{display:flex;gap:8px;flex:none}
.ckc-arrows button{width:42px;height:42px;border-radius:50%;border:1px solid var(--ckline);background:var(--ckcard);color:#F5EFEA;cursor:pointer;display:grid;place-items:center;transition:border-color .2s,color .2s,opacity .2s}
.ckc-arrows button:hover{border-color:var(--ckl);color:var(--ckl)}.ckc-arrows button:disabled{opacity:.35;cursor:default;border-color:var(--ckline);color:#F5EFEA}
.ckc-arrows svg{width:18px;height:18px;fill:currentColor}
.ckc-track{display:flex;gap:18px;overflow-x:auto;scroll-snap-type:x mandatory;scrollbar-width:none;position:relative;
  --pad:max(24px,calc((100% - 1112px)/2));scroll-padding:0 var(--pad);padding:8px var(--pad) 30px}
.ckc-track::-webkit-scrollbar{display:none}
.ckc-c{flex:none;width:272px;aspect-ratio:3/4.4;border-radius:24px;overflow:hidden;position:relative;scroll-snap-align:start;background:var(--ckcard);border:1px solid var(--ckline);
  transition:transform .45s var(--ckease),box-shadow .45s var(--ckease),border-color .3s;isolation:isolate}
.ckc-c[hidden]{display:none}
.ckc-c img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;transition:transform .8s var(--ckease)}
.ckc-c:after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(13,10,8,.35) 0%,rgba(13,10,8,0) 22%,rgba(13,10,8,0) 38%,rgba(13,10,8,.82) 66%,#0D0A08 100%);z-index:1}
.ckc-c:hover,.ckc-c:focus-within{transform:translateY(-6px);border-color:rgba(198,244,50,.6);box-shadow:0 30px 70px -25px rgba(198,244,50,.35)}
.ckc-c:hover img,.ckc-c:focus-within img{transform:scale(1.06)}
.ckc-chip{position:absolute;left:14px;top:14px;z-index:2;font-size:11.5px;font-weight:600;letter-spacing:.02em;padding:6px 11px;border-radius:999px;background:rgba(13,10,8,.6);border:1px solid rgba(255,255,255,.14);color:#F5EFEA}
.ckc-b{position:absolute;left:20px;right:20px;bottom:18px;z-index:2}
#creators.ckc .ckc-b h3{margin:0;font-size:21px;letter-spacing:-.02em;line-height:1.15;color:#F5EFEA;font-weight:650}
.ckc-h{font-size:13px;color:var(--ckl);opacity:.85}
.ckc-n{font-size:40px;font-weight:800;letter-spacing:-.04em;line-height:1;margin:12px 0 2px;color:var(--ckl);text-shadow:0 0 30px rgba(198,244,50,.25);white-space:nowrap}
.ckc-n.sm{font-size:34px}
.ckc-l{font-size:13px;color:var(--ckdim)}
.ckc-more{max-height:0;opacity:0;overflow:hidden;transition:max-height .5s var(--ckease),opacity .4s}
.ckc-c:hover .ckc-more,.ckc-c:focus-within .ckc-more{max-height:130px;opacity:1}
#creators.ckc .ckc-bio{font-size:13px;color:#D8CEC6;margin:12px 0 0;line-height:1.45}
.ckc-go{display:inline-flex;align-items:center;gap:6px;margin-top:12px;font-size:13px;font-weight:600;color:#F5EFEA;text-decoration:none;border-bottom:1px solid rgba(255,255,255,.3)}
.ckc-go svg{width:12px;height:12px;fill:currentColor}
.ckc-foot{display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap;margin-top:6px}
#creators.ckc .ckc-foot p{margin:0;color:var(--ckfaint);font-size:13px}
.ckc-btn{display:inline-flex;align-items:center;gap:8px;height:46px;padding:0 20px;border-radius:12px;background:var(--ckl);color:var(--ckink);font:600 15px "Geist",system-ui,sans-serif;text-decoration:none;box-shadow:0 10px 40px -8px rgba(198,244,50,.55);transition:transform .2s var(--ckease)}
.ckc-btn:hover{transform:translateY(-1px)}.ckc-btn svg{width:16px;height:16px;fill:currentColor}
@media (max-width:760px){#creators.ckc{padding:72px 0 80px}.ckc-totals{width:100%}.ckc-totals div{flex:1;padding:14px}.ckc-totals b{font-size:24px}.ckc-arrows{display:none}
  .ckc-c{width:76vw;max-width:300px}.ckc-more{max-height:none;opacity:1}.ckc-go{display:none}}
@media (hover:none){.ckc-more{max-height:none;opacity:1}}
@media (prefers-reduced-motion:reduce){.ckc-c,.ckc-c img{transition:none}.ckc-c:hover,.ckc-c:focus-within{transform:none}.ckc-c:hover img{transform:none}}`;
  const style = document.createElement("style");
  style.textContent = css;
  document.head.appendChild(style);

  const count = (k) => String(k === "all" ? CREATORS.length : CREATORS.filter((c) => c[1] === k).length).padStart(2, "0");
  root.innerHTML = `
<div class="ckc-wrap">
  <div class="ckc-top">
    <div><div class="ckc-kick"><i></i>Track record</div>
      <h2>Creators we've <span class="ckc-serif">scaled</span></h2>
      <p class="ckc-lead">Founders, traders, podcasters and streamers. Short-form clips that moved their numbers, not just their feeds.</p></div>
    <div class="ckc-totals">${TOTALS.map(([n, plus, what]) => `<div><b>${n}<em>${plus}</em></b><span>${what}</span></div>`).join("")}</div>
  </div>
  <div class="ckc-bar">
    <div class="ckc-tabs" role="group" aria-label="Show creators by type">${TABS.map(([k, t], i) => `<button type="button" data-k="${k}" aria-pressed="${i ? "false" : "true"}">${t}<small>${count(k)}</small></button>`).join("")}</div>
    <div class="ckc-arrows"><button type="button" data-dir="-1" aria-label="Previous creators"><svg viewBox="0 0 256 256"><path d="M165.66,202.34a8,8,0,0,1-11.32,11.32l-80-80a8,8,0,0,1,0-11.32l80-80a8,8,0,0,1,11.32,11.32L91.31,128Z"/></svg></button>
      <button type="button" data-dir="1" aria-label="More creators"><svg viewBox="0 0 256 256"><path d="M181.66,133.66l-80,80a8,8,0,0,1-11.32-11.32L164.69,128,90.34,53.66a8,8,0,0,1,11.32-11.32l80,80A8,8,0,0,1,181.66,133.66Z"/></svg></button></div>
  </div>
</div>
<div class="ckc-track">${CREATORS.map(([img, cat, niche, name, handle, num, what, bio]) => `
  <article class="ckc-c" data-cat="${cat}">
    <img src="/brand/creator-${img}.jpg" alt="${name}" loading="lazy" decoding="async" width="560" height="700">
    <span class="ckc-chip">${niche}</span>
    <div class="ckc-b"><h3>${name}</h3><div class="ckc-h">${handle ? "@" + handle : "Campaign on Earn"}</div>
      <div class="ckc-n${num.length > 7 ? " sm" : ""}">${num}</div><div class="ckc-l">${what}</div>
      <div class="ckc-more"><p class="ckc-bio">${bio}</p>${handle
        ? `<a class="ckc-go" href="https://www.instagram.com/${handle}/" target="_blank" rel="noopener noreferrer">Instagram ${ARROW}</a>`
        : `<a class="ckc-go" href="/earn#campaigns">See campaigns ${ARROW}</a>`}</div></div>
  </article>`).join("")}
</div>
<div class="ckc-wrap ckc-foot"><p>Results from ClipKontrast campaigns and our creator-growth work. And many more.</p>
  <a class="ckc-btn" href="${cta}">Launch your campaign ${ARROW}</a></div>`;

  const track = root.querySelector(".ckc-track");
  const [prev, next] = root.querySelectorAll(".ckc-arrows button");
  const sync = () => {
    const end = track.scrollWidth - track.clientWidth;
    prev.disabled = track.scrollLeft <= 4;
    next.disabled = track.scrollLeft >= end - 4;
  };
  root.querySelector(".ckc-arrows").addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (b) track.scrollBy({ left: Number(b.dataset.dir) * Math.max(290, track.clientWidth * 0.6), behavior: "smooth" });
  });
  root.querySelector(".ckc-tabs").addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    root.querySelectorAll(".ckc-tabs button").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    root.querySelectorAll(".ckc-c").forEach((c) => { c.hidden = b.dataset.k !== "all" && c.dataset.cat !== b.dataset.k; });
    track.scrollLeft = 0;
    sync();
  });
  track.addEventListener("scroll", sync, { passive: true });
  window.addEventListener("resize", sync);
  sync();
})();
