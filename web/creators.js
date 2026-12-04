/* "Creators we've scaled": the creators and campaigns ClipKontrast has grown, on the main page and on /launch.
   A page puts <section id="creators" class="ckc" data-cta="/launch"></section> where it should go and loads this file.
   Everything here is fixed text written by us, so the cards are built straight from it.
   On a wide screen the cards sit five to a row; on smaller screens they are one row you slide through. */
(function () {
  const root = document.getElementById("creators");

  // photo, filter, niche, name, Instagram handle ("" = a campaign on Earn), number, what it counts, a line about them
  const CREATORS = [
    ["mizo", "gaming", "Gaming · GTA 6", "Mizo Plays", "", "20M+", "views from 3,000+ clips", "GTA 6 launch streams, clipped into Shorts and Reels by our clippers on Earn."],
    ["iman", "business", "Edtech", "Iman Gadzhi", "imangadzhi", "25M", "monthly reach", "Founder of Educate.io and IAG Media, building online education and agency systems."],
    ["sabri", "business", "Agency founder", "Sabri Suby", "sabrisuby", "7M", "views in one month", "Founder of the King Kong marketing agency and a best-selling author."],
    ["jonathan", "gaming", "Gaming · Football", "Jonathan Gaming", "", "10M+", "views from 1,000+ clips", "Football mobile game Diwali campaign with Sunil Chhetri, clipped by our clippers on Earn."],
    ["umar", "finance", "Trader", "Umar Punjabi", "umarpnj", "0 → 450K+", "followers", "Full-time crypto and forex trader living in Dubai."],
    ["alex", "finance", "Forex", "Alex Gonzalez", "fxalexg", "5M", "views in 15 days", "Forex trader and founder of Swing Trading Lab."],
    ["daniel", "lifestyle", "E-commerce", "Daniel Bitton", "danielbitton", "5M+", "impressions", "E-commerce founder and DTC entrepreneur."],
    ["ben", "lifestyle", "Luxury", "Ben Azoulay", "king_azoulay", "1.5M", "views in 3 days · trial", "Exotic car fleet and private aviation entrepreneur."],
    ["niv", "business", "SMMA agency", "Niv Kochavi", "niv0ne", "2K → 100K+", "followers", "16-year-old SMMA agency founder who grew his own audience with short-form."],
    ["jack", "podcast", "Podcaster", "Jack Neel", "jackhneel", "300K+", "first reel views · trial", "Podcast host turning long-form episodes into short-form clips."],
  ];
  // The views and impressions on these cards, added up for the page's hero: "25M monthly reach" and follower counts
  // aren't views, so they're left out. The campaigns on Earn ("" handle) are kept apart, so the page can use the views
  // it counted itself for them when that's the bigger number.
  const asNum = t => { const m = /^([\d.]+)\s*([KM])\+?$/.exec(t); return m ? parseFloat(m[1]) * (m[2] === "M" ? 1e6 : 1e3) : 0; };
  const sum = list => list.filter(c => /\b(views|impressions)\b/.test(c[6]) && !/reach|followers/.test(c[6])).reduce((t, c) => t + asNum(c[5]), 0);
  window.CK_DELIVERED = {other: sum(CREATORS.filter(c => c[4])), campaigns: sum(CREATORS.filter(c => !c[4]))};
  if (!root) return;
  const seen = window.CK_DELIVERED.other + window.CK_DELIVERED.campaigns;
  const TOTALS = [[Math.floor(seen / 1e6) + "M", "+", "views & impressions"], ["500K", "+", "followers grown"], [String(CREATORS.length), "", "creators & brands"]];
  const TABS = [["all", "All"], ["business", "Business"], ["finance", "Finance"], ["lifestyle", "Lifestyle"], ["gaming", "Gaming"], ["podcast", "Podcasts"]];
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
.ckc-foot{display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap;margin-top:6px}
#creators.ckc .ckc-foot p{margin:0;color:var(--ckfaint);font-size:14px}
.ckc-btn{display:inline-flex;align-items:center;gap:8px;height:50px;padding:0 24px;border-radius:14px;background:var(--ckl);color:var(--ckink);font:600 16px "Geist",system-ui,sans-serif;text-decoration:none;box-shadow:0 10px 40px -8px rgba(198,244,50,.55);transition:transform .2s var(--ckease)}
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

  const count = (k) => String(k === "all" ? CREATORS.length : CREATORS.filter((c) => c[1] === k).length).padStart(2, "0");
  root.innerHTML = `
<div class="ckc-wrap">
  <div class="ckc-top">
    <div><div class="ckc-kick"><i></i>Track record</div>
      <h2>Creators we've <span class="ckc-serif">scaled</span></h2>
      <p class="ckc-lead">Founders, traders, podcasters and streamers. Short-form clips that moved their numbers, not just their feeds.</p></div>
    <div class="ckc-totals">${TOTALS.map(([n, plus, what]) => `<div><b>${n}<em>${plus}</em></b><span>${what}</span></div>`).join("")}</div>
  </div>
  <div class="ckc-tabs" role="group" aria-label="Show creators by type">${TABS.map(([k, t], i) => `<button type="button" data-k="${k}" aria-pressed="${i ? "false" : "true"}">${t}<small>${count(k)}</small></button>`).join("")}</div>
  <div class="ckc-grid">${CREATORS.map(([img, cat, niche, name, handle, num, what, bio]) => `
  <article class="ckc-c" data-cat="${cat}">
    <div class="ckc-ph"><img src="/brand/creator-${img}.jpg" alt="${name}" loading="lazy" decoding="async" width="560" height="700"><span class="ckc-chip">${niche}</span></div>
    <div class="ckc-in">
      <h3>${name}</h3><div class="ckc-h">${handle ? "@" + handle : "Campaign on Earn"}</div>
      <p class="ckc-bio">${bio}</p>
      <div class="ckc-stat"><div><b class="ckc-n${num.length > 7 ? " sm" : ""}">${num}</b><span class="ckc-l">${what}</span></div></div>
      ${handle
        ? `<a class="ckc-go" href="https://www.instagram.com/${handle}/" target="_blank" rel="noopener noreferrer">Visit Instagram ${ARROW}</a>`
        : `<a class="ckc-go" href="/earn#campaigns">See campaigns ${ARROW}</a>`}
    </div>
  </article>`).join("")}
  </div>
</div>
<div class="ckc-wrap ckc-foot"><p>Results from ClipKontrast campaigns and our creator-growth work. And many more.</p>
  <a class="ckc-btn" href="${cta}">Launch your campaign ${ARROW}</a></div>`;

  root.querySelector(".ckc-tabs").addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    root.querySelectorAll(".ckc-tabs button").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    root.querySelectorAll(".ckc-c").forEach((c) => { c.hidden = b.dataset.k !== "all" && c.dataset.cat !== b.dataset.k; });
    root.querySelector(".ckc-grid").scrollLeft = 0;   // on a phone the row slides; start it at the first card again
  });
})();
