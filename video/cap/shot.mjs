import { chromium } from 'playwright-core';
const exe = process.env.USERPROFILE + '/AppData/Local/ms-playwright/chromium-1223/chrome-win64/chrome.exe';
const b = await chromium.launch({ executablePath: exe, headless: true });
const ctx = await b.newContext({ viewport: { width: 1440, height: 810 }, deviceScaleFactor: 4/3 });
const p = await ctx.newPage();
const S = 'https://main.d386j5dntxgc8c.amplifyapp.com';
for (const [n, u] of [['dash', '/'], ['phone', '/phone']]) { await p.goto(S + u); await p.waitForTimeout(6000); await p.screenshot({ path: `cache/${n}.png` }); }
await b.close();
