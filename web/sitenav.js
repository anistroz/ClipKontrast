// The website's top bar, the same on every page that has one (/earn, /launch, the clip maker): its look, and making it
// fit. Load it in <head> without defer, before the page's own <style>, so the bar is styled before it is drawn.
//
// Order, left to right: logo · who you are (For Clippers | For Brands) · this side's sections · region · sign in · main button.
// The bar never breaks: after every change of size or content it checks whether everything fits and, if not, folds things
// away one step at a time, least important first, until it does:
//   t1 tighter links, region shows only its globe · t2 section links move into the menu · t3 sign in and region move into
//   the menu · t4 the switch drops "For" · t5 the main button (and anything else on the right) moves into the menu ·
//   t6 everything a little smaller (small phones) · t7 the switch moves into the menu.
(function () {
  const CSS = `
header.nav{position:sticky;top:0;z-index:40;padding-top:14px;pointer-events:none}
header.nav .wrap{pointer-events:auto;display:flex;align-items:center;gap:12px;height:62px;width:calc(100% - 48px);max-width:1240px;margin:0 auto;padding:0 9px 0 20px;
  border-radius:999px;border:1px solid rgba(255,255,255,.12);background:rgba(21,16,13,.88);backdrop-filter:blur(16px) saturate(1.3);-webkit-backdrop-filter:blur(16px) saturate(1.3);
  box-shadow:0 12px 40px -14px rgba(0,0,0,.45);transition:box-shadow .2s ease;box-sizing:border-box}
header.nav .wrap>*{flex:none}
header.nav.stuck .wrap{box-shadow:0 16px 44px -12px rgba(0,0,0,.55)}
header.nav .logo,header.nav .wrap>a:first-child{display:block;margin-right:4px}
header.nav img{height:30px;display:block}
header.nav nav{display:flex;gap:2px;font-size:14.5px;font-weight:500}
header.nav nav a{white-space:nowrap;text-decoration:none;color:#B9ABA2;padding:8px 12px;border-radius:999px;transition:color .15s ease,background-color .15s ease}
header.nav nav a:hover{color:#fff;background:rgba(255,255,255,.07)}
header.nav nav a.on{color:#C6F432;background:rgba(198,244,50,.1)}
header.nav .sp{flex:1 1 0;min-width:0}
header.nav .who{display:flex;padding:4px;border-radius:999px;border:1px solid rgba(255,255,255,.12);background:rgba(0,0,0,.28)}
header.nav .who a{text-decoration:none;font-size:13.5px;font-weight:600;padding:7px 14px;border-radius:999px;color:#B9ABA2;display:flex;align-items:center;gap:7px;white-space:nowrap}
header.nav .who a:hover{color:#fff}
header.nav .who a i{width:6px;height:6px;border-radius:50%;background:currentColor;opacity:.6}
header.nav .who a.on{background:rgba(198,244,50,.14);color:#C6F432;box-shadow:inset 0 0 0 1px rgba(198,244,50,.35)}
header.nav .who a.on i{opacity:1;box-shadow:0 0 10px #C6F432}
header.nav .right{display:flex;align-items:center;gap:6px;white-space:nowrap}
header.nav .signin{text-decoration:none;font-weight:500;font-size:14.5px;color:#F4EEEA;padding:8px 12px;border-radius:999px;white-space:nowrap;transition:background-color .15s ease}
header.nav .signin:hover{background:rgba(255,255,255,.07)}
header.nav .btn.primary{height:44px;padding:0 20px;border-radius:999px;font-size:15px;white-space:nowrap;box-shadow:0 10px 30px -8px rgba(198,244,50,.55)}
header.nav .rg{position:relative}
header.nav .rg>button{display:flex;align-items:center;gap:6px;height:36px;padding:0 12px;border-radius:999px;border:1px solid rgba(255,255,255,.12);background:rgba(0,0,0,.28);color:#E9E0DA;font:600 13px/1 inherit;font-family:inherit;cursor:pointer;white-space:nowrap}
header.nav .rg>button:hover{color:#fff;border-color:rgba(255,255,255,.24)}
header.nav .rg>button svg{width:16px;height:16px;fill:currentColor;opacity:.85}
header.nav .rg-menu{position:absolute;right:0;top:44px;min-width:230px;background:#1E1612;border:1px solid rgba(255,255,255,.12);border-radius:14px;padding:6px;box-shadow:0 20px 50px rgba(0,0,0,.45);z-index:60}
header.nav .rg-menu button{display:flex;flex-direction:column;align-items:flex-start;gap:2px;width:100%;text-align:left;padding:10px 12px;border-radius:10px;border:0;background:none;color:#F4EEEA;font-family:inherit;cursor:pointer}
header.nav .rg-menu button:hover{background:rgba(255,255,255,.06)}
header.nav .rg-menu button b{font-size:14px}header.nav .rg-menu button span{font-size:12px;color:#A99A91}
header.nav .rg-menu button.on b:after{content:" \\2713";color:#C6F432}
header.nav .menu-btn{display:none;width:44px;height:44px;border:1px solid rgba(255,255,255,.14);border-radius:50%;background:transparent;flex-direction:column;justify-content:center;align-items:center;gap:5px;cursor:pointer;padding:0}
header.nav .menu-btn span{display:block;width:16px;height:2px;border-radius:2px;background:#fff;transition:transform .2s ease}
header.nav .menu-btn[aria-expanded="true"] span:first-child{transform:translateY(3.5px) rotate(45deg)}header.nav .menu-btn[aria-expanded="true"] span:last-child{transform:translateY(-3.5px) rotate(-45deg)}
header.nav .mnav{pointer-events:auto;position:absolute;left:16px;right:16px;top:84px;max-width:1240px;margin:0 auto;max-height:calc(100vh - 100px);overflow:auto;border-radius:22px;border:1px solid rgba(255,255,255,.12);background:#15100D;padding:6px 20px 18px;display:grid;box-shadow:0 20px 50px -12px rgba(0,0,0,.5);box-sizing:border-box}
header.nav .mnav[hidden]{display:none}
header.nav .mnav>a{padding:14px 2px;border-bottom:1px solid rgba(255,255,255,.08);text-decoration:none;color:#F4EEEA;font-weight:550;font-size:17px}
header.nav .mnav-rg{display:flex;gap:8px;padding:12px 0 4px}
header.nav .mnav-rg button{flex:1;height:40px;border-radius:10px;border:1px solid rgba(255,255,255,.14);background:none;color:#F4EEEA;font:600 14px/1 inherit;font-family:inherit;cursor:pointer}
header.nav .mnav-rg button.on{background:rgba(198,244,50,.14);color:#C6F432;border-color:rgba(198,244,50,.4)}
header.nav .mnav-auth{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:16px}
header.nav .mnav-auth .btn{height:48px;border-radius:999px;justify-content:center}
header.nav .mnav-auth .btn:only-child{grid-column:1/-1}
header.nav.t1 nav a{padding:8px 9px}header.nav.t1 .rg>button{padding:0 9px}header.nav.t1 .rg .rgl{display:none}
header.nav.t2 nav{display:none}header.nav.t2 .menu-btn{display:inline-flex}
header.nav.t3 .signin,header.nav.t3 .rg{display:none}
header.nav.t4 .wrap{gap:8px;padding-left:14px}header.nav.t4 .who .long{display:none}header.nav.t4 .who a{padding:7px 10px;font-size:13px}
header.nav.t5 .right,header.nav.t5 .wrap>.btn.primary{display:none}
header.nav.t6 .wrap{gap:6px;padding-left:12px;padding-right:7px}header.nav.t6 img{height:22px}header.nav.t6 .who{padding:3px}header.nav.t6 .who a{padding:6px 8px;font-size:12.5px;gap:5px}header.nav.t6 .menu-btn{width:40px;height:40px}
header.nav.t7 .who{display:none}
@media (max-width:760px){header.nav .wrap{width:calc(100% - 32px)}header.nav img{height:26px}}
`;
  const style = document.createElement("style");
  style.id = "sitenav-css";
  style.textContent = CSS;
  const me = document.currentScript;
  if (me && me.parentNode) me.parentNode.insertBefore(style, me.nextSibling); else document.head.appendChild(style);

  const STEPS = ["t1", "t2", "t3", "t4", "t5", "t6", "t7"];
  let queued = false;

  function fit() {
    queued = false;
    const h = document.querySelector("header.nav"), w = h && h.querySelector(".wrap");
    if (!w) return;
    h.classList.remove(...STEPS);
    for (const s of STEPS) {
      if (w.scrollWidth <= w.clientWidth + 1) break;
      h.classList.add(s);
    }
    // the menu only exists while the menu button shows: a wider window closes it
    const btn = h.querySelector(".menu-btn"), menu = h.querySelector(".mnav");
    if (btn && menu && getComputedStyle(btn).display === "none" && !menu.hidden) { menu.hidden = true; btn.setAttribute("aria-expanded", "false"); }
  }
  function later() { if (!queued) { queued = true; requestAnimationFrame(fit); } }
  window.ckNavFit = fit;

  // a menu filled from the bar itself (data-auto): what the bar is showing at that moment, so it is never out of date
  function fillMenu(h, menu) {
    const w = h.querySelector(".wrap"), parts = [];
    const link = a => `<a href="${a.getAttribute("href")}"${a.target ? ` target="${a.target}" rel="noopener"` : ""}>${a.innerHTML.trim()}</a>`;   // the bar's own markup (keeps a NEW badge)
    w.querySelectorAll("nav a").forEach(a => parts.push(link(a)));
    w.querySelectorAll(".who a:not(.on)").forEach(a => parts.push(`<a href="${a.getAttribute("href")}">${a.getAttribute("data-menu") || a.textContent.trim()}</a>`));
    if (menu.dataset.region !== undefined && w.querySelector(".rg")) parts.push(`<div class="mnav-rg" data-mnav-rg></div>`);
    const btns = [...w.querySelectorAll(".signin, .right .btn, .wrap>.btn")].filter(a => a.tagName === "A");
    if (btns.length) parts.push(`<div class="mnav-auth">${btns.map(a => `<a class="btn${a.classList.contains("primary") ? " primary" : ""}" href="${a.getAttribute("href")}"${a.target ? ` target="${a.target}" rel="noopener"` : ""}>${a.textContent.trim()}</a>`).join("")}</div>`);
    menu.innerHTML = parts.join("");
    document.dispatchEvent(new CustomEvent("sitenav:menu", { detail: menu }));
  }

  document.addEventListener("click", e => {
    const btn = e.target.closest("header.nav .menu-btn[data-navmenu]");
    if (btn) {
      const h = btn.closest("header.nav"), menu = h.querySelector(".mnav");
      const open = btn.getAttribute("aria-expanded") !== "true";
      if (open && menu.hasAttribute("data-auto")) fillMenu(h, menu);
      btn.setAttribute("aria-expanded", open); menu.hidden = !open;
      return;
    }
    const inMenu = e.target.closest("header.nav .mnav a");
    const h = document.querySelector("header.nav");
    const b = h && h.querySelector(".menu-btn[data-navmenu]"), m = h && h.querySelector(".mnav");
    if (b && m && !m.hidden && (inMenu || !e.target.closest("header.nav"))) { m.hidden = true; b.setAttribute("aria-expanded", "false"); }
  });

  function start() {
    const h = document.querySelector("header.nav"), w = h && h.querySelector(".wrap");
    if (!w) return;
    fit();
    addEventListener("resize", later, { passive: true });
    if (window.ResizeObserver) new ResizeObserver(later).observe(w);
    new MutationObserver(later).observe(w, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ["hidden", "class", "style"] });
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(later);
    addEventListener("load", later);
    addEventListener("scroll", () => h.classList.toggle("stuck", scrollY > 4), { passive: true });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();
