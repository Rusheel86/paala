import { chromium } from 'playwright-core';
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
const R = (f) => JSON.parse(fs.readFileSync(f, 'utf8'));
const exe = process.env.USERPROFILE + '/AppData/Local/ms-playwright/chromium-1223/chrome-win64/chrome.exe';
const root = path.resolve('.');
const DATA = { nar: R('cache/nar/durations.json'), phone: R('cache/cap/phone/meta.json'), dash: R('cache/cap/dash/meta.json'), sf: R('cache/sf_summary.json'),
  kpis: R('cache/cap/dash_kpis.json'), cw: { nightly: R('cache/cw_Nightly.json'), morning: R('cache/cw_Morning.json') }, base: pathToFileURL(root).href + '/' };
const [cmd, ...args] = process.argv.slice(2);
async function open(browser) {
  const ctx = await browser.newContext({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  page.on('pageerror', (e) => console.error('PAGEERR', e.message)); page.on('console', (m) => m.type() === 'error' && console.error('CONSOLE', m.text()));
  await page.addInitScript((d) => { window.DATA = d; }, DATA);
  await page.goto(pathToFileURL(path.join(root, 'scenes/index.html')).href);
  await page.evaluate(() => document.fonts.ready); await page.evaluate(() => window.ready);
  return page;
}
const b = await chromium.launch({ executablePath: exe, headless: true, args: ['--allow-file-access-from-files'] });
if (cmd === 'timeline') {
  const p = await open(b); const tl = await p.evaluate(() => window.timeline());
  fs.writeFileSync('cache/timeline.json', JSON.stringify(tl, null, 1)); console.log('total', tl.total.toFixed(2), tl.scenes.map((s) => `${s.id}@${s.start.toFixed(1)}+${s.dur.toFixed(1)}`).join(' '));
} else if (cmd === 'still') {
  const p = await open(b); fs.mkdirSync('cache/stills', { recursive: true });
  for (const t of args.map(Number)) { await p.evaluate((t) => window.seek(t), t); await p.screenshot({ path: `cache/stills/t${String(t).padStart(6, '0')}.png` }); }
} else if (cmd === 'frames') {
  const nw = Number(args[0] || 4); const fps = 30; const from = Math.floor(Number(args[1] || 0) * fps); // optional start (s): keep earlier frames
  const p0 = await open(b); const total = (await p0.evaluate(() => window.timeline())).total; await p0.context().close();
  const n = Math.floor(total * fps); if (!from) fs.rmSync('cache/frames', { recursive: true, force: true }); fs.mkdirSync('cache/frames', { recursive: true });
  let next = from; const t0 = Date.now();
  await Promise.all(Array.from({ length: nw }, async () => {
    const p = await open(b);
    for (;;) { const i = next++; if (i >= n) break; await p.evaluate((t) => window.seek(t), i / fps); await p.screenshot({ path: `cache/frames/${String(i + 1).padStart(5, '0')}.jpg`, type: 'jpeg', quality: 95 }); if (i % 300 === 0) console.log(i, '/', n, ((Date.now() - t0) / 1000).toFixed(0) + 's'); }
  }));
  console.log('frames', n);
}
await b.close();
