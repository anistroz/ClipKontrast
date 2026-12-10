// Pro from your payout in a browser: a clipper with money on its way sees the offer, opens it, starts Pro; the
// admin's Payouts shows what's left to send, and can tell everyone who can take it.
// Usage: node pro_payout_ui.cjs <site> <shots> <clipper cookie name> <clipper cookie value> <admin cookie value>
const { chromium } = require('playwright');
const [SITE, SHOTS, CN, CV, AV] = process.argv.slice(2);
let bad = 0;
const ok = (n, c, g) => { if (!c) bad++; console.log((c ? 'PASS ' : 'FAIL ') + n + (c ? '' : '   got ' + JSON.stringify(g))); };
(async () => {
  const b = await chromium.launch();
  const host = new URL(SITE).hostname;
  const cx = await b.newContext({ viewport: { width: 1440, height: 1000 } });
  await cx.addCookies([{ name: CN, value: CV, domain: host, path: '/' }]);
  const p = await cx.newPage(); const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto(SITE + '/earn', { waitUntil: 'networkidle' }); await p.waitForTimeout(1500);
  const close = () => p.evaluate(() => { document.querySelectorAll('#unlock').forEach(e => e.remove()); document.querySelectorAll('dialog[open]').forEach(d => d.close()); });
  await close();
  ok('the money card offers Pro from the payout', (await p.textContent('.mh-c.money')).includes('Get Pro from this payout'));
  await p.locator('[data-act="propay"]').scrollIntoViewIfNeeded(); await close();
  await p.click('[data-act="propay"]');
  const sum = await p.textContent('#ppd .sum');
  ok('the window shows the sum: owed, minus Pro, what is sent', sum.includes('₹1,408.75') && sum.includes('₹199') && sum.includes('₹1,209.75'), sum);
  ok('...and that it never renews', (await p.textContent('#ppd small')).includes("doesn't renew"));
  await p.screenshot({ path: SHOTS + '/confirm.png' });
  await p.keyboard.press('Escape');
  ok('Escape closes it', !(await p.$('#ppd')));
  await close(); await p.click('[data-act="propay"]'); await p.click('[data-act="propay-yes"]'); await p.waitForTimeout(1200);
  const card = await p.textContent('.mh-c.money');
  ok('after starting, the card says Pro is on and what came out', card.includes('Pro is on') && card.includes('₹199') && card.includes('₹1,209.75'), card);
  ok('the offer is gone', !(await p.$('[data-act="propay"]')));
  await (await p.$('.mh-c.money')).screenshot({ path: SHOTS + '/card.png' });
  ok('no page errors (clipper)', !errs.length, errs);
  // the admin
  const ax = await b.newContext({ viewport: { width: 1440, height: 1000 } });
  await ax.addCookies([{ name: CN, value: AV, domain: host, path: '/' }]);
  const a = await ax.newPage(); const aerrs = []; a.on('pageerror', e => aerrs.push(e.message));
  await a.goto(SITE + '/admin/earn', { waitUntil: 'networkidle' }); await a.waitForTimeout(800);
  await a.click('[data-tab="payouts"]'); await a.waitForTimeout(1200);
  const t = await a.textContent('main, body');
  ok("the admin's Payouts shows what's left and why", t.includes('₹1,210') || t.includes('₹1,209.75'), t.slice(0, 200));
  ok('...with the Pro taken shown', t.includes('Pro') && t.includes('₹199'));
  ok('the offer note counts who else can take it', (await a.textContent('[data-act="prooffer"]')).includes('Tell 1'));
  await a.click('[data-act="prooffer"]'); await a.waitForTimeout(800);
  ok('telling them says how many', (await a.textContent('.toast')).includes('Told 1'));
  await a.screenshot({ path: SHOTS + '/admin.png' });
  ok('no page errors (admin)', !aerrs.length, aerrs);
  await b.close(); process.exit(bad ? 1 : 0);
})();
