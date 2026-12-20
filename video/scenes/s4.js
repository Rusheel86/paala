function sceneArch() {
  const sc = { id: 'arch', audio: [], caps: [] };
  const root = sc.root = h('div', `background:${C.bg}`); root.className = 'scene';
  const tA = .4; let e = nar(sc, 'n8a', tA); const tB = e + .3; e = nar(sc, 'n8b', tB); const tC = e + .3; e = nar(sc, 'n8c', tC);
  const tEv = tC + 1.6; sc.dur = tEv + 2.1;
  const g = h('div', 'left:0;top:0;width:1920px;height:904px', root);
  const s = sv(g, `0 0 ${W} ${CH}`, `width:${W}px;height:${CH}px`);
  const parts = []; // {els, t0}
  const mk = (x, y, w, hh, title, sub, o = {}) => {
    const gr = se(s, 'g', {});
    se(gr, 'rect', { x, y, width: w, height: hh, rx: 10, fill: o.fill || C.panel, stroke: o.stroke || C.blue, 'stroke-width': 3.5, 'stroke-dasharray': o.dash || '' });
    se(gr, 'text', { x: x + w / 2, y: y + (o.ty || 56), 'text-anchor': 'middle', 'font-size': 36, 'font-weight': 700, fill: C.deep, 'font-family': 'Mukta' }, title);
    (Array.isArray(sub) ? sub : [sub]).forEach((l, i) => se(gr, 'text', { x: x + w / 2, y: y + (o.ty || 56) + 40 + i * 36, 'text-anchor': 'middle', 'font-size': 28, fill: C.mu, 'font-family': 'Mukta' }, l));
    return gr;
  };
  const arrow = (x1, y1, x2, y2, dash) => { const col = dash ? C.sandd : C.blue; const gr = se(s, 'g', {}); const l = se(gr, 'path', { d: `M${x1} ${y1} L${x2} ${y2}`, stroke: col, 'stroke-width': 4.5, fill: 'none', 'stroke-dasharray': dash || '' }); const a = Math.atan2(y2 - y1, x2 - x1); const p = (da) => `${x2 - 20 * Math.cos(a + da)} ${y2 - 20 * Math.sin(a + da)}`; se(gr, 'path', { d: `M${p(.45)} L${x2} ${y2} L${p(-.45)}`, stroke: col, 'stroke-width': 4.5, fill: 'none' }); return gr; };
  const stack = se(s, 'rect', { x: 30, y: 24, width: 1860, height: 528, rx: 16, fill: 'none', stroke: C.blue, 'stroke-width': 3, 'stroke-dasharray': '14 10' });
  const stackL = se(s, 'text', { x: 56, y: 70, 'font-size': 30, 'font-weight': 600, fill: C.blue, 'font-family': 'Mukta' }, 'One CDK stack: PaalaStack');
  const eb = mk(60, 190, 300, 170, 'EventBridge', ['Scheduler,', '17:30 IST nightly']);
  const sfn = mk(420, 190, 300, 170, 'Step Functions', ['drives the run']);
  const lam = mk(780, 110, 380, 360, 'AWS Lambda', ['nine small functions']);
  const sq = []; for (let i = 0; i < 9; i++) sq.push(se(s, 'rect', { x: 850 + (i % 3) * 84, y: 250 + Math.floor(i / 3) * 62, width: 68, height: 46, rx: 5, fill: C.blue }));
  const ddb = mk(1240, 70, 300, 150, 'DynamoDB', ['one call per farmer', 'per night'], { ty: 50 });
  const pol = mk(1240, 250, 300, 150, 'Amazon Polly', ['fixed Hindi', 'prompts'], { ty: 50 });
  const s3 = mk(1240, 430, 300, 100, 'Amazon S3', ['forecasts, model'], { ty: 40 });
  const api = mk(1600, 70, 260, 150, 'API Gateway', ['+ Amplify'], { ty: 50 });
  const dash = mk(1600, 290, 260, 130, 'Dashboard', ['this website'], { ty: 50 });
  const con = mk(480, 640, 640, 190, 'Amazon Connect', ['production path,', 'blocked on this account'], { dash: '12 8', stroke: C.sandd, fill: '#F1EEE6' });
  const brw = mk(1190, 640, 640, 190, 'Browser keypad phone', ['what runs today'], { fill: '#DCE9F0' });
  const ar = { a1: arrow(360, 275, 420, 275), a2: arrow(720, 275, 780, 275), a3: arrow(1160, 150, 1240, 150), a4: arrow(1160, 325, 1240, 325), a5: arrow(1160, 470, 1240, 480), a6: arrow(1540, 145, 1600, 145), a7: arrow(1730, 220, 1730, 290), a8: arrow(930, 470, 800, 640, '10 8'), a9: arrow(1010, 470, 1450, 640) };
  const lit = (els, t0, dur = .5) => parts.push({ els, t0, dur });
  lit([eb], tA); lit([ar.a1, sfn], tA + said('n8a', 'Step')); lit([ar.a2, lam, ...sq], tA + said('n8a', 'nine')); lit([ar.a3, ddb], tB + .3); lit([ar.a4, pol], tB + said('n8b', 'Polly'));
  lit([ar.a5, s3], tB + said('n8b', 'fixed')); lit([ar.a6, api, ar.a7, dash], tB + said('n8b', 'prompts')); lit([con, ar.a8], tB + said('n8b', 'never')); lit([brw, ar.a9], tB + said('n8b', 'never') + .5); lit([stack, stackL], tC + .1);
  // evidence: terminal and CloudWatch, shown together
  const ev = h('div', 'left:0;top:0;width:1920px;height:904px;background:' + C.bg + ';opacity:0', root);
  const term = h('div', `left:50px;top:50px;width:1010px;height:804px;background:#0B1B30;border-radius:10px;padding:34px 38px`, ev);
  const termLines = [
    ['$ aws cloudformation describe-stacks', '#B4D3E2'], ['PaalaStack   UPDATE_COMPLETE', '#fff'], ['region       ap-southeast-2', '#fff'], ['', ''],
    ['$ aws cloudformation describe-stack-resources', '#B4D3E2'], ['   9  Lambda functions, python3.12', '#fff'], ['   4  DynamoDB tables', '#fff'], ['   2  Step Functions state machines', '#fff'],
    ['   2  EventBridge schedules', '#fff'], ['   1  API Gateway HTTP API', '#fff'], ['   1  Amplify app', '#fff'], ['   1  S3 bucket', '#fff'], ['   1  CloudWatch alarm, 1 dashboard', '#fff'],
  ];
  const tl = termLines.map(([t, c]) => h('div', `position:relative;font-family:'JetBrains Mono',monospace;font-size:29px;line-height:56px;color:${c || '#fff'};white-space:pre;height:56px`, term));
  const cwc = h('div', `left:1100px;top:50px;width:770px;height:804px;background:${C.panel};border:1.5px solid ${C.line};border-radius:10px;padding:26px 34px`, ev);
  h('div', `font-size:40px;font-weight:700;color:${C.deep}`, cwc, 'Amazon CloudWatch');
  h('div', `font-size:28px;color:${C.mu};line-height:1.25;margin-top:4px`, cwc, 'AWS/States, ExecutionsSucceeded, both workflows, per 5 minutes');
  const pts = {}; for (const k of ['nightly', 'morning']) for (const [ts, v] of D.cw[k]) pts[ts] = (pts[ts] || 0) + v;
  const keys = Object.keys(pts).sort(); const mx = Math.max(...keys.map((k) => pts[k]), 1);
  const cs = sv(cwc, '0 0 700 560', `left:34px;top:180px;width:700px;height:560px`);
  const bars = keys.map((k, i) => {
    const n = keys.length, bw = 580 / n, x = 110 + i * bw + bw * .15, hh = pts[k] / mx * 370;
    se(cs, 'text', { x: x + bw * .35, y: 500, 'text-anchor': 'middle', 'font-size': 28, fill: C.mu, 'font-family': 'Mukta' }, k.slice(11, 16));
    const tx = se(cs, 'text', { x: x + bw * .35, y: 450 - hh - 12, 'text-anchor': 'middle', 'font-size': 30, 'font-weight': 700, fill: C.deep, 'font-family': 'Mukta' }, String(pts[k]));
    const rc = se(cs, 'rect', { x, y: 450 - hh, width: bw * .7, height: hh, fill: C.blue, rx: 3 }); return { rc, tx, hh, y: 450 };
  });
  se(cs, 'line', { x1: 100, x2: 690, y1: 450, y2: 450, stroke: C.line, 'stroke-width': 3 });
  se(cs, 'text', { x: 88, y: 460, 'text-anchor': 'end', 'font-size': 28, fill: C.mu, 'font-family': 'Mukta' }, '0');
  se(cs, 'text', { x: 88, y: 450 - 370 + 10, 'text-anchor': 'end', 'font-size': 28, fill: C.mu, 'font-family': 'Mukta' }, String(mx));
  tagEl(cwc, 'real metric from this account', `left:34px;bottom:22px;font-size:26px`);
  sc.update = (t) => {
    for (const p of parts) { const k = eo(ramp(t, p.t0, p.t0 + p.dur)); for (const el of p.els) { el.setAttribute('opacity', .35 + .65 * k); } }
    const k0 = eo(ramp(t, 0, .01)); // all parts start faint, visible from the first frame
    const k = ease(ramp(t, tEv, tEv + .5)); ev.style.opacity = k;
    tl.forEach((l, i) => { const full = termLines[i][0]; const n = Math.floor(clamp((t - tEv - i * .06) / .25) * full.length); l.textContent = full.slice(0, n); });
    bars.forEach((b, i) => { const q = ease(ramp(t, tEv + .2 + i * .1, tEv + .7 + i * .1)); b.rc.setAttribute('y', b.y - b.hh * q); b.rc.setAttribute('height', b.hh * q); b.tx.setAttribute('opacity', q > .98 ? 1 : 0); });
  };
  return sc;
}
function sceneResults() {
  const sc = { id: 'results', audio: [], caps: [] };
  const root = sc.root = h('div', `background:${C.bg}`); root.className = 'scene';
  const tB = nar(sc, 'n9a', .4) + .35; sc.dur = nar(sc, 'n9b', tB) + .7;
  const card = (x, title, sub) => { const c = h('div', `left:${x}px;top:70px;width:850px;height:760px;background:${C.panel};border:1.5px solid ${C.line};border-radius:10px;padding:32px 40px;opacity:0`, root); h('div', `font-size:44px;font-weight:700;color:${C.deep}`, c, title); h('div', `font-size:30px;color:${C.mu};margin-top:2px;line-height:1.25`, c, sub); return c; };
  const A = card(70, 'Frost-risk nights caught', 'Nine winters, 92 grid points, leave-one-winter-out');
  const B = card(1000, 'Forecast error', 'Brier score, lower is better');
  const row = (c, y, label, color, val) => { h('div', `left:40px;top:${y}px;font-size:34px;font-weight:600;color:${C.ink}`, c, label); const tr = h('div', `left:40px;top:${y + 52}px;width:760px;height:44px;background:#E1E9EC;border-radius:4px`, c); const b = h('div', `left:0;top:0;height:44px;width:0;background:${color};border-radius:4px`, tr); const v = h('div', `left:40px;top:${y + 100}px;font-size:64px;font-weight:700;color:${color};line-height:1.1;opacity:0`, c, val); return { b, v }; };
  const a1 = row(A, 200, 'Simple temperature rule', C.sandd, '41.7%'), a2 = row(A, 450, 'Paala model alone', C.blue, '41.7%');
  h('div', `left:40px;bottom:30px;font-size:28px;color:${C.mu}`, A, 'Same share caught. Bars on a 0 to 50% scale.');
  const b1 = row(B, 200, 'Paala, forecast only', C.sandd, '0.0522'), b2 = row(B, 450, 'With local farmer answers', C.blue, '0.0448');
  const pct = h('div', `right:40px;top:28px;font-size:60px;font-weight:700;color:${C.blue};text-align:right;line-height:1.1;opacity:0`, B, '14% lower');
  h('div', `left:40px;bottom:30px;font-size:28px;color:${C.mu};line-height:1.25;width:770px`, B, 'Test on 8 real weather stations standing in for farmers, 43 station-winters.');
  sc.update = (t) => {
    const ka = ease(ramp(t, .3, .9)); A.style.opacity = ka; A.style.transform = `translateY(${(1 - ka) * 20}px)`;
    const kb = ease(ramp(t, tB - .2, tB + .4)); B.style.opacity = kb; B.style.transform = `translateY(${(1 - kb) * 20}px)`;
    const g1 = ease(ramp(t, 1.0, 2.6)), g2 = ease(ramp(t, 2.0, 3.6));
    a1.b.style.width = g1 * 41.7 / 50 * 100 + '%'; a2.b.style.width = g2 * 41.7 / 50 * 100 + '%';
    a1.v.style.opacity = ramp(t, 2.6, 3.0); a2.v.style.opacity = ramp(t, 3.6, 4.0);
    const h1 = ease(ramp(t, tB + .6, tB + 1.8)), h2 = ease(ramp(t, tB + 1.2, tB + 2.4)), sh = ease(ramp(t, tB + 3.4, tB + 4.6));
    b1.b.style.width = h1 * 0.0522 / 0.06 * 100 + '%';
    b2.b.style.width = (h2 * 0.0522 + (0.0448 - 0.0522) * sh) / 0.06 * 100 + '%';
    b1.v.style.opacity = ramp(t, tB + 1.8, tB + 2.2); b2.v.style.opacity = ramp(t, tB + 4.6, tB + 5.0);
    pct.style.opacity = ramp(t, tB + 4.9, tB + 5.4);
  };
  return sc;
}
function sceneEnd() {
  const sc = { id: 'end', audio: [], caps: [] };
  const root = sc.root = h('div', `background:${C.deep}`); root.className = 'scene';
  const e = nar(sc, 'n10', .5); sc.dur = e + 1.2;
  const mark = h('div', `left:140px;top:150px;width:130px;height:130px;border-radius:12px 42px 12px 42px;background:${C.ice};color:${C.deep};font-size:82px;font-weight:700;display:grid;place-items:center`, root, 'पा');
  const t1 = h('div', `left:310px;top:120px;font-size:150px;font-weight:700;color:#fff;line-height:1.1`, root, 'Paala');
  const t2 = h('div', `left:140px;top:360px;font-size:70px;font-weight:600;color:${C.ice}`, root, 'One call, only when it matters.');
  const t3 = h('div', `left:140px;top:520px;font-size:60px;font-weight:600;color:#fff`, root, 'github.com/Rusheel86/paala');
  const t4 = h('div', `left:140px;top:680px;font-size:34px;font-weight:500;color:${C.sand};line-height:1.5`, root, 'Hindi call voice: Amazon Polly. Weather: Open-Meteo. Map: OpenStreetMap contributors.<br>Built for WeMakeDevs Winter Hacks, with AWS.');
  sc.update = (t) => {
    for (const [el, a] of [[mark, .1], [t1, .2], [t2, 1.4], [t3, 2.2], [t4, 3.0]]) { const k = ease(ramp(t, a, a + .6)); el.style.opacity = k; el.style.transform = `translateY(${(1 - k) * 16}px)`; }
  };
  return sc;
}
