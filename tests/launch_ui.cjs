// The Pro prices on the Earn home page and the launch popup, in a browser: the real spots left, monthly/yearly,
// the popup once (scrolling halfway brings it at once), gone for 7 days once closed, never shown to someone on Pro.
// Usage: node launch_ui.cjs <site> <shots> <cookie name> <free clipper cookie> <pro member cookie>
const { chromium } = require('playwright');
const [SITE, SHOTS, CN, FREE, PRO] = process.argv.slice(2);
let bad = 0;
const ok = (n, c, g) => { if (!c) bad++; console.log((c ? 'PASS ' : 'FAIL ') + n + (c ? '' : '   got ' + JSON.stringify(g))); };
(async () => {
  const b = await chromium.launch(); const host = new URL(SITE).hostname;
  const page = async cookie => { const cx = await b.newContext({ viewport: { width: 1440, height: 1000 }, timezoneId: 'Asia/Kolkata' });
    if (cookie) await cx.addCookies([{ name: CN, value: cookie, domain: host, path: '/' }]); const p = await cx.newPage(); p.errs = []; p.on('pageerror', e => p.errs.push(e.message)); return p; };
  const close = p => p.evaluate(() => document.querySelectorAll('#unlock').forEach(e => e.remove()));
  // a visitor
  const v = await page(null);
  await v.goto(SITE + '/', { waitUntil: 'networkidle' }); await v.waitForTimeout(800);
  const strip = await v.textContent('#pzLaunch');
  ok('the home page shows the launch offer with the real spots left', strip.includes('first 100 Pro clippers') && strip.includes('100 of 100 left') && strip.includes('₹299/month'), strip);
  const pro = await v.textContent('.pz-pro');
  ok('Pro yearly first: ₹1,499 a year, next to the price after the launch', pro.includes('₹1,499') && pro.includes('₹2,499') && pro.includes('₹125/month'), pro);
  await v.click('[data-act="pzper"][data-p="monthly"]');
  const pm = await v.textContent('.pz-pro');
  ok('monthly: ₹199, next to ₹299 after', pm.includes('₹199') && pm.includes('₹299') && (await v.getAttribute('.pz-pro .go', 'href')).includes('plan=monthly'), pm);
  ok('...and the free plan beside it', (await v.textContent('.pz-free')).includes('₹0'));
  await (await v.$('#pricing')).screenshot({ path: SHOTS + '/pricing.png' });
  ok('no popup before 10 seconds or halfway down', !(await v.$('#lpop')));
  await v.evaluate(() => window.scrollTo(0, document.body.scrollHeight)); await v.waitForTimeout(800);
  const pop = await v.textContent('#lpop');
  ok('halfway down, the launch popup: price, the real spots, the price after', pop.includes('₹199/month') && pop.includes('100 of 100') && pop.includes('₹299'), pop);
  await v.screenshot({ path: SHOTS + '/popup.png' });
  await v.click('#lpop .later');
  ok('Not now closes it', !(await v.$('#lpop')));
  await v.reload({ waitUntil: 'networkidle' }); await v.evaluate(() => window.scrollTo(0, document.body.scrollHeight)); await v.waitForTimeout(800);
  ok('it does not come back after being closed', !(await v.$('#lpop')));
  // the Pro page follows the link's plan and tells the launch offer
  await v.goto(SITE + '/pro?plan=monthly', { waitUntil: 'networkidle' }); await v.waitForTimeout(600);
  ok('the Pro page opens on the plan from the link', (await v.getAttribute('#pick .opt[data-v="monthly"]', 'aria-checked')) === 'true');
  ok('...and tells the launch offer with the spots left', (await v.textContent('#where')).includes('100 of 100 left'));
  ok('no page errors (visitor)', !v.errs.length, v.errs);
  // a free clipper, signed in: the popup comes; someone on Pro: never
  const f = await page(FREE); await f.goto(SITE + '/', { waitUntil: 'networkidle' }); await close(f);
  await f.evaluate(() => window.scrollTo(0, document.body.scrollHeight)); await f.waitForTimeout(1200);
  if (!(await f.$('#lpop'))) { await f.waitForTimeout(9000); }      // asked again 8 s later when another window was open
  ok('a signed-in free clipper sees it', !!(await f.$('#lpop')));
  const m = await page(PRO); await m.goto(SITE + '/', { waitUntil: 'networkidle' }); await close(m);
  await m.evaluate(() => window.scrollTo(0, document.body.scrollHeight)); await m.waitForTimeout(1500);
  ok('someone on Pro never sees it', !(await m.$('#lpop')));
  await b.close(); process.exit(bad ? 1 : 0);
})();
