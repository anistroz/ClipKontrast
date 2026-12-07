// The website's top bar in a browser, for test_site_nav.py: node site_nav.cjs <site>
const { chromium } = require("playwright");
const SITE = process.argv[2];
const check = (name, ok, got) => console.log((ok ? "PASS " : "FAIL ") + name + (ok ? "" : "   got " + JSON.stringify(got)));
const PAGES = ["/earn", "/launch", "/clip-maker"];
const WIDTHS = [1920, 1536, 1440, 1366, 1280, 1180, 1024, 900, 768, 600, 414, 390, 360];
(async () => {
  const b = await chromium.launch();
  const errs = [];
  try {
    const at = {};
    for (const page of PAGES) {
      const bad = [];
      for (const w of WIDTHS) {
        const p = await b.newPage({ viewport: { width: w, height: 800 } });
        p.on("pageerror", e => errs.push(page + " " + w + ": " + e.message));
        await p.goto(SITE + page, { waitUntil: "networkidle" });
        await p.waitForTimeout(250);
        const r = await p.evaluate(() => {
          const bar = document.querySelector("header.nav .wrap"), box = bar.getBoundingClientRect();
          const shown = [...bar.children].filter(e => getComputedStyle(e).display !== "none" && e.getBoundingClientRect().width > 0);
          const out = shown.filter(e => { const k = e.getBoundingClientRect(); return k.right > box.right + 1 || k.left < box.left - 1; }).map(e => e.className || e.tagName);
          const tall = [...bar.querySelectorAll("a,button")].filter(e => e.offsetParent && e.getBoundingClientRect().height > 50).map(e => e.textContent.trim());
          const menu = bar.querySelector(".menu-btn");
          const hidden = [...bar.querySelectorAll("nav, .signin, .btn.primary, .who")].filter(e => getComputedStyle(e).display === "none").length;
          return { left: Math.round(box.left), width: Math.round(box.width), over: bar.scrollWidth > bar.clientWidth + 1, out, tall,
                   menu: !!menu && getComputedStyle(menu).display !== "none", hidden, who: getComputedStyle(bar.querySelector(".who")).display !== "none" };
        });
        (at[w] = at[w] || []).push(r);
        if (r.over || r.out.length || r.tall.length || (r.hidden && !r.menu) || (w >= 360 && !r.who)) bad.push([w, r]);
        await p.close();
      }
      check(`${page}: the bar fits at every width from 360 to 1920 (nothing spills out or wraps; whatever is folded away is in the menu; the switch stays)`, !bad.length, bad);
    }
    const same = Object.entries(at).filter(([, rs]) => rs.some(r => r.left !== rs[0].left || r.width !== rs[0].width));
    check("the bar is the same size and in the same place on every page, at every width", !same.length, same);
    check("on a big screen everything is in the bar, no menu", at[1440].every(r => !r.menu && !r.hidden));

    // the order: logo, then who you are, then the sections
    const p = await b.newPage({ viewport: { width: 1440, height: 800 } });
    for (const page of PAGES) {
      await p.goto(SITE + page, { waitUntil: "networkidle" });
      const order = await p.evaluate(() => [...document.querySelector("header.nav .wrap").children].map(e => e.tagName === "A" ? "logo" : e.className.split(" ")[0] || e.tagName.toLowerCase()).slice(0, 3));
      check(`${page}: logo, then For Clippers | For Brands, then the sections`, order.join(",") === "logo,who,nav", order);
    }
    const labels = [];
    for (const page of ["/earn", "/launch"]) { await p.goto(SITE + page, { waitUntil: "networkidle" }); labels.push(await p.$$eval("header.nav .who a", xs => xs.map(x => x.textContent.trim()).join(" | ") + " on:" + xs.findIndex(x => x.classList.contains("on")))); }
    check("the switch says the same on Earn and Launch, and lights up the page you are on", labels[0] === "For Clippers | For Brands on:0" && labels[1] === "For Clippers | For Brands on:1", labels);
    await p.close();

    // the phone menu
    for (const page of PAGES) {
      const m = await b.newPage({ viewport: { width: 390, height: 760 } });
      await m.goto(SITE + page, { waitUntil: "networkidle" }); await m.waitForTimeout(250);
      await m.click("header.nav .menu-btn"); await m.waitForTimeout(200);
      const items = await m.$$eval("header.nav .mnav a", xs => xs.filter(x => x.offsetParent).map(x => x.textContent.trim()));
      const want = page === "/launch" ? ["Results", "What we handle", "FAQ", "Launch a campaign"] : page === "/earn" ? ["Campaigns", "FAQ", "Sign in"] : ["How it works", "FAQ", "Sign in"];
      check(`${page} on a phone: the menu opens with the sections and the buttons`, want.every(t => items.some(i => i.startsWith(t))), items);
      await m.click("header.nav .mnav > a"); await m.waitForTimeout(200);
      const closed = await m.evaluate(() => document.querySelector("header.nav .mnav").hidden);
      await m.click("header.nav .menu-btn"); await m.setViewportSize({ width: 1400, height: 800 }); await m.waitForTimeout(400);
      const closedWide = await m.evaluate(() => document.querySelector("header.nav .mnav").hidden);
      check(`${page}: a link in the menu closes it, and so does widening the window`, closed && closedWide, [closed, closedWide]);
      await m.close();
    }
    check("no errors on the pages", errs.length === 0, errs);
  } catch (e) {
    console.log("FAIL the test itself stopped: " + e.message);
  } finally {
    await b.close();
  }
})();
