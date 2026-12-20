// Phase 1: live phone flow on AWS, with real Step Functions runs. Needs a freshly reset system.
import { launch, newRec, sleep, now, SITE } from './lib.mjs';
import { spawn } from 'node:child_process';
import fs from 'node:fs';
const PHONE = '9000009999';
const b = await launch();
const r = await newRec(b, 'phone', 1440, 810);
const { page } = r;
page.on('request', (q) => { if (q.method() === 'GET' && /\/audio\/\w+\.mp3/.test(q.url())) r.ev('audio', { id: q.url().match(/audio\/(\w+)\.mp3/)[1] }); });
const runs = [];
function night(kind, date) {
  r.ev('sf_start', { kind, date });
  return new Promise((res) => {
    let out = ''; const p = spawn('bash', ['scripts/run_night.sh', kind, date], { cwd: '..', env: { ...process.env, AWS_PROFILE: 'paala', AWS_REGION: 'ap-southeast-2', AWS_PAGER: '', MSYS_NO_PATHCONV: '1' } });
    p.stdout.on('data', (d) => (out += d)); p.stderr.on('data', (d) => (out += d));
    p.on('close', (c) => { r.ev('sf_end', { kind, code: c }); const id = out.trim().split(/\s+/).pop(); runs.push({ kind, date, id, out }); res(c); });
  });
}
await page.goto(SITE + '/phone'); await sleep(2500);
await r.start(); await sleep(1500);
await r.click('input[inputmode=numeric]'); await page.keyboard.type(PHONE, { delay: 110 }); r.ev('typed'); await sleep(1400);
await r.click('button.ck.green'); r.ev('dial'); await sleep(6800);
for (const k of '335001') { await r.click(`button[aria-label="Key ${k}"]`, { ms: 380 }); r.ev('key', { k }); await sleep(120); }
await sleep(7600);
await r.click('button[aria-label="Key 2"]'); r.ev('key', { k: '2' }); await sleep(12600);
r.ev('signed_up'); await r.move(1100, 700, 600);
const p1 = night('nightly', '2026-01-13');
await page.waitForSelector('.lcd.ringing', { timeout: 240000 }); r.ev('ring');
await sleep(3800); await r.click('button.ck.green'); r.ev('answer_alert'); await sleep(19600);
await r.move(1100, 700, 500); await p1;
const p2 = night('morning', '2026-01-13');
await page.waitForSelector('.lcd.ringing', { timeout: 240000 }); r.ev('ring2');
await sleep(3800); await r.click('button.ck.green'); r.ev('answer_fb'); await sleep(8800);
await r.click('button[aria-label="Key 1"]'); r.ev('key', { k: '1' }); r.ev('pressed_1'); await sleep(7000);
await p2; await r.stop();
fs.writeFileSync('cache/cap/phone_runs.json', JSON.stringify(runs, null, 1));
console.log(runs.map((x) => x.kind + ' ' + x.id));
await b.close();
