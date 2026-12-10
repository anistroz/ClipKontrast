// Rising now on Home and Careful mode for live (streamer Setup, recording card), in a browser.
// Usage: node rising_careful_ui.cjs <app url> <screenshots folder>
const { chromium } = require('playwright');
const APP = process.argv[2], SHOTS = process.argv[3];
let bad = 0;
const ok = (n, c, g) => { if (!c) bad++; console.log((c ? 'PASS ' : 'FAIL ') + n + (c ? '' : '   got ' + JSON.stringify(g))); };
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1440, height: 1100 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  const now = Date.now() / 1000; let jobPost = null;
  await p.route('**/api/rising', r => r.fulfill({ json: { channels: 1, failed: [], without: [], videos: [
    { id: 'aaaaaaaaaaa', url: 'https://www.youtube.com/watch?v=aaaaaaaaaaa', title: 'GTA 6 Online: 1 HP clutch vs 5 cops', published: now - 6 * 3600, views: 128000, per_hour: 21000, creator: 'rohit-plays', name: 'Rohit Plays', pace: 3.8, rising: true, clipped: false, started: false },
    { id: 'bbbbbbbbbbb', url: 'https://www.youtube.com/watch?v=bbbbbbbbbbb', title: 'Chill Minecraft build', published: now - 30 * 3600, views: 19000, per_hour: 600, creator: 'rohit-plays', name: 'Rohit Plays', pace: 1, rising: false, clipped: true, started: false }] } }));
  await p.route('**/api/link-thumb**', r => r.fulfill({ status: 404, body: '' }));
  await p.route('**/api/jobs', r => { if (r.request().method() === 'POST') { jobPost = r.request().postDataJSON(); return r.fulfill({ json: { id: 'j1', status: 'queued', clips: [], source: { url: jobPost.url, name: 'x' }, created: now, title: '', stage: 'Waiting', creator: 'rohit-plays' } }); } return r.continue(); });
  await p.goto(APP + '/app', { waitUntil: 'networkidle' });
  await p.evaluate(() => fetch('/api/settings', { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ tour_done: true }) }));
  await p.reload({ waitUntil: 'networkidle' }); await p.waitForTimeout(1500);
  await p.evaluate(() => document.querySelectorAll('dialog').forEach(d => { try { d.close(); } catch {} }));
  ok('Rising now shows on Home', await p.isVisible('#homeRise h3:has-text("Rising now")'));
  ok('two cards, the rising one marked', (await p.$$('#homeRise .rn-c')).length === 2 && (await p.$$('#homeRise .rn-c.hot')).length === 1);
  ok('the pace badge', (await p.textContent('#homeRise .rn-up')).includes('3.8× usual'));
  ok('a clipped video says so', (await p.textContent('#homeRise')).includes('Clipped · see clips'));
  await p.locator('#homeRise').scrollIntoViewIfNeeded();
  await p.screenshot({ path: SHOTS + '/rising.png' });
  await p.evaluate(() => document.querySelectorAll('dialog[open]').forEach(d => d.close()));
  await p.click('[data-act="riseclip"]'); await p.waitForTimeout(800);
  ok('Clip this starts that video with that streamer', jobPost && jobPost.url.endsWith('aaaaaaaaaaa') && jobPost.creator === 'rohit-plays', jobPost);
  ok('...and the card says it is clipping', (await p.textContent('#homeRise')).includes('Clipping · see progress'));
  // Setup: Fast / Careful
  await p.evaluate(() => go('c:rohit-plays', 'setup')); await p.waitForTimeout(1200);
  await p.evaluate(() => document.querySelectorAll('dialog').forEach(d => { try { d.close(); } catch {} }));
  ok('Fast is the default', await p.isChecked('input[data-k="live_review"][value=""]'));
  ok('no Careful settings while Fast', !(await p.$('[data-k="live_review_min"]')));
  await p.evaluate(() => document.querySelectorAll('dialog[open]').forEach(d => d.close()));
  await p.click('label.cm-mode:has-text("Careful")'); await p.waitForTimeout(1500);
  const saved = await p.evaluate(async () => (await (await fetch('/api/creators')).json()));
  const cr = (saved.creators || saved).find(c => c.id === 'rohit-plays');
  ok('choosing Careful is saved', cr && cr.live_review === true, cr && cr.live_review);
  ok('Careful shows its settings', await p.isVisible('[data-k="live_review_min"]') && await p.isVisible('[data-k="live_review_focus"]'));
  ok('the clip words are one field, active in Careful mode', (await p.$$('[data-k="trigger_words"]')).length === 1 && !(await p.$('.cm-off [data-k="trigger_words"]')));
  ok('Fast-only settings are dimmed', !!(await p.$('.cm-off [data-k="ai_every_min"]')));
  await p.selectOption('[data-k="live_review_min"]', '10'); await p.fill('[data-k="live_review_focus"]', 'boss fights');
  await p.evaluate(() => document.querySelectorAll('dialog[open]').forEach(d => d.close()));
  await p.click('[data-act="csave"]'); await p.waitForTimeout(1200);
  const cr2 = (await p.evaluate(async () => (await (await fetch('/api/creators')).json()))); const c2 = (cr2.creators || cr2).find(c => c.id === 'rohit-plays');
  ok('batch length and focus are saved', c2.live_review_min === 10 && c2.live_review_focus === 'boss fights', [c2.live_review_min, c2.live_review_focus]);
  const card = await p.$('.card:has(h2:has-text("How the AI decides"))'); await card.scrollIntoViewIfNeeded(); await card.screenshot({ path: SHOTS + '/careful.png' });
  // the recording card
  const html = await p.evaluate(() => { const d = document.createElement('div'); d.id = 'lvtest'; d.innerHTML = liveHtml({ id: 'x', title: 'Live', source: { name: 'x' }, uploader: 'Rohit', stage: 'Recording', clips: [], creator: 'rohit-plays',
    live: { elapsed: 4500, lines: [], level: [], chat: null, checks: 6, buffer_sec: 1800, pending_clips: 0, verdicts: [], every_min: 3,
      review: { min: 15, looked: 4, clips: 2, looking: false, now: 4440, from: 3600, next_in: 360, batches: [{ a: 0, b: 900, clip: false, why: 'x' }, { a: 900, b: 1800, clip: true, why: 'y' }, { a: 1800, b: 2700, clip: false, why: 'z' }, { a: 2700, b: 3600, clip: true, why: 'w' }] } } });
    document.querySelector('#view').prepend(d); return d.textContent; });
  ok('the recording card shows the batches', html.includes('15–30 min · 1 clip') && html.includes('60–75 min · watching') && html.includes('2 clips made') && html.includes('Next look in'), html.slice(0, 300));
  await (await p.$('#lvtest .cm-live')).screenshot({ path: SHOTS + '/live.png' });
  // back to Fast
  await p.evaluate(() => document.querySelectorAll('dialog[open]').forEach(d => d.close()));
  await p.click('label.cm-mode:has-text("Fast")'); await p.waitForTimeout(1500);
  const cr3 = (await p.evaluate(async () => (await (await fetch('/api/creators')).json()))); const c3 = (cr3.creators || cr3).find(c => c.id === 'rohit-plays');
  ok('choosing Fast turns Careful off', c3.live_review === false && !(await p.$('[data-k="live_review_min"]')), c3.live_review);
  ok('no page errors', !errs.length, errs);
  await b.close();
  process.exit(bad ? 1 : 0);
})();
