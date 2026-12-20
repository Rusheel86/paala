import { chromium } from 'playwright-core';
import fs from 'node:fs';
import path from 'node:path';
export const SITE = 'https://main.d386j5dntxgc8c.amplifyapp.com';
const exe = process.env.USERPROFILE + '/AppData/Local/ms-playwright/chromium-1223/chrome-win64/chrome.exe';
export const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
export const now = () => Date.now() / 1000;
export async function launch() {
  return chromium.launch({ executablePath: exe, headless: true, args: ['--autoplay-policy=no-user-gesture-required'] });
}
export async function newRec(browser, name, w, h) {
  const dir = path.resolve('cache/cap', name);
  fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir, { recursive: true });
  const ctx = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 1920 / w, serviceWorkers: 'block' });
  const page = await ctx.newPage();
  const cdp = await ctx.newCDPSession(page);
  const frames = []; const events = []; let n = 0; let cx = w / 2, cy = h / 2;
  cdp.on('Page.screencastFrame', async (f) => {
    const file = `${String(n++).padStart(5, '0')}.jpg`;
    fs.writeFileSync(path.join(dir, file), Buffer.from(f.data, 'base64'));
    frames.push({ t: f.metadata.timestamp, f: file });
    cdp.send('Page.screencastFrameAck', { sessionId: f.sessionId }).catch(() => {});
  });
  const rec = {
    page, ctx, dir, events, frames,
    ev(type, extra = {}) { events.push({ t: now(), type, ...extra }); },
    async start() { await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 90, maxWidth: 1920, maxHeight: Math.round(h * 1920 / w), everyNthFrame: 1 }); rec.t0 = now(); rec.ev('start'); },
    async move(x, y, ms = 650) {
      const steps = Math.max(8, Math.round(ms / 16)); const x0 = cx, y0 = cy;
      for (let i = 1; i <= steps; i++) {
        const k = i / steps, e = k < .5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;
        cx = x0 + (x - x0) * e; cy = y0 + (y - y0) * e;
        await page.mouse.move(cx, cy); events.push({ t: now(), type: 'cur', x: cx, y: cy }); await sleep(ms / steps);
      }
    },
    async click(sel, opts = {}) {
      const loc = typeof sel === 'string' ? page.locator(sel).first() : sel;
      await loc.scrollIntoViewIfNeeded();
      const b = await loc.boundingBox();
      await rec.move(b.x + b.width * (opts.fx ?? .5), b.y + b.height * (opts.fy ?? .5), opts.ms ?? 700);
      await sleep(180); events.push({ t: now(), type: 'click', x: cx, y: cy });
      await page.mouse.down(); await sleep(70); await page.mouse.up(); await sleep(150);
    },
    async stop() {
      await sleep(400); await cdp.send('Page.stopScreencast');
      fs.writeFileSync(path.join(dir, 'meta.json'), JSON.stringify({ w: 1920, h: Math.round(h * 1920 / w), vw: w, vh: h, t0: rec.t0, frames, events }));
      await ctx.close();
    },
  };
  return rec;
}
