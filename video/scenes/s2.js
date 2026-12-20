// Scenes 3-5 (phone, live), 6-7 (dashboard)
const PH = () => D.cd.phone, DS = () => D.cd.dash;
const CAMP = { x: 35, y: 80, w: 1840 };
function topTags(root, lt, list) { /* list: [text, css, from, to] */ }
function scenePhone() {
  const sc = { id: 'phone', audio: [], caps: [] };
  const root = sc.root = h('div', `background:${C.bg}`); root.className = 'scene';
  const cd = PH();
  let e = nar(sc, 'n3a', .4);
  const h0 = e - 6.4;
  hin(sc, 'welcome', h0 + 7.2, 0, 2.7, 'पाला चेतावनी सेवा में आपका स्वागत है।', 'Welcome to the Paala frost warning service.');
  const keysOut0 = h0 + 10.2; e = nar(sc, 'n3b', keysOut0 + .1);
  const keysSrc0 = 15.8, keysSrc1 = 23.4, keysOut1 = keysOut0 + 3.7;
  const map = [[0, h0, 1.0, 1.0], [h0, h0 + 7, 1.0, 8.0], [h0 + 7, keysOut0, 8.0, 11.2], [keysOut0, keysOut1, keysSrc0, keysSrc1], [keysOut1, keysOut1 + 1.4, 23.4, 24.8], [keysOut1 + 1.4, keysOut1 + 2.3, 32.2, 33.1]];
  const cropOut = outOf(map, 23.1);
  hin(sc, 'crop', cropOut + .1, 0, 1.32, 'अपनी फसल चुनें।', 'Choose your crop.');
  sc.dur = keysOut1 + 2.3 + .2;
  const vw = capView(root, cd, { x: 0, y: 70, w: W, h: CH - 70 });
  const t1 = tagEl(root, 'Live on AWS: Amplify, API Gateway, Lambda, DynamoDB', `left:24px;top:14px;background:${C.deep};color:#fff;border-color:${C.deep}`);
  const t2 = tagEl(root, 'Amazon Connect is blocked on this student account. The browser phone runs the same call flow.', `right:24px;top:14px;font-size:26px`);
  const t3 = tagEl(root, 'keys shown at 2× speed', `right:24px;top:14px;font-size:28px;opacity:0`);
  sc.update = (t) => {
    const st = mp(map, t);
    vw.set(st, camAt([[0, { x: 0, y: 0, w: 1920 }], [Math.max(1, h0), CAMP]], t));
    t2.style.opacity = ramp(t, .3, .8) * (1 - ramp(t, keysOut0 - .3, keysOut0));
    t3.style.opacity = ramp(t, keysOut0, keysOut0 + .3) * (1 - ramp(t, keysOut1 - .3, keysOut1));
  };
  return sc;
}
function sceneRun() {
  const sc = { id: 'run', audio: [], caps: [] };
  const root = sc.root = h('div', `background:${C.bg}`); root.className = 'scene';
  const cd = PH(); const sf = D.sf;
  nar(sc, 'n4a', .4);
  const ringSrc = 65.3;
  const map = [[0, 1.0, 45.8, 46.6], [1.0, 10.4, 55.0, 64.4], [10.4, 11.9, 64.7, 66.2], [11.9, 13.1, 70.0, 71.2], [13.1, 22.7, 71.2, 80.8]];
  const ringOut = outOf(map, ringSrc);
  sc.audio.push({ file: 'cache/ring.wav', s: ringOut, in: 0, out: 1.8, gain: -4 });
  hin(sc, 'alert', 13.15, 0, 9.55, '', '');
  sc.caps.pop();
  sc.caps.push({ s: 13.15, e: 13.15 + 2.7, hi: 'नमस्ते, यह पाला चेतावनी सेवा है।', en: 'Hello, this is the Paala frost warning service.', tr: true });
  sc.caps.push({ s: 13.15 + 2.7, e: 13.15 + 5.5, hi: 'आज रात पाला पड़ने की संभावना है।', en: 'Frost is likely tonight.', tr: true });
  sc.caps.push({ s: 13.15 + 5.5, e: 13.15 + 9.55, hi: 'शाम 6 से 8 बजे के बीच खेत में हल्की सिंचाई करें।', en: 'Lightly irrigate your field between 6 and 8 in the evening.', tr: true });
  sc.dur = 22.95;
  const left = capView(root, cd, { x: 0, y: 70, w: 560, h: CH - 70 });
  left.win.style.borderRight = `2px solid ${C.line}`;
  const card = h('div', `left:590px;top:80px;width:1306px;height:806px;background:${C.panel};border:1.5px solid ${C.line};border-radius:8px;padding:26px 34px`, root);
  h('div', `font-size:40px;font-weight:700;color:${C.deep}`, card, 'AWS Step Functions, real run');
  h('div', `font-size:28px;color:${C.mu};margin-top:2px`, card, `Nightly workflow, replay of 13 Jan 2026. Real run took ${sf.total.toFixed(1)} s, shown at 1.5×.`);
  const names = ['Recalibrate', 'Fetch', 'Score', 'Select', 'CallEach', 'Record'];
  const rows = names.map((n, i) => {
    const st = sf.states.find((x) => x.name === n); const y = 140 + i * 96;
    const lab = h('div', `left:34px;top:${y}px;font-size:34px;font-weight:600;color:${C.deep}`, card, n === 'CallEach' ? 'CallEach <span style="font-weight:500;color:' + C.mu + ';font-size:28px">106 calls</span>' : n);
    const track = h('div', `left:34px;top:${y + 46}px;width:1238px;height:26px;background:#E1E9EC;border-radius:4px`, card);
    const bar = h('div', `left:${st.s / sf.total * 100}%;top:0;width:0;height:26px;background:${C.blue};border-radius:4px`, track);
    const res = h('div', `right:0;top:${y}px;font-size:30px;font-weight:600;color:${C.blue};opacity:0;width:300px;text-align:right`, card);
    res.style.right = '34px';
    return { st, bar, res, n };
  });
  const status = h('div', `left:34px;top:${140 + 6 * 96 + 6}px;font-size:36px;font-weight:700;color:${C.blue};opacity:0`, card, 'Execution status: SUCCEEDED');
  const wt = tagEl(root, 'waiting trimmed: 8 s', `right:24px;top:14px;font-size:28px;opacity:0`);
  tagEl(root, 'Live on AWS', `left:24px;top:14px;background:${C.deep};color:#fff;border-color:${C.deep}`);
  sc.update = (t) => {
    left.set(mp(map, t), { x: 238, y: 80, w: 536 });
    const r = clamp((t - 1.2) * 1.5, 0, sf.total);
    rows.forEach((o) => {
      const dur = o.st.e - o.st.s, k = clamp((r - o.st.s) / dur);
      o.bar.style.width = (k * dur / sf.total * 100) + '%';
      o.res.style.opacity = k >= 1 ? 1 : 0; o.res.textContent = k >= 1 ? '✓ ' + dur.toFixed(2) + ' s' : '';
    });
    status.style.opacity = r >= sf.total ? 1 : 0;
    wt.style.opacity = ramp(t, 1.2, 1.6) * (1 - ramp(t, 10.0, 10.4));
  };
  return sc;
}
function sceneMorning() {
  const sc = { id: 'morning', audio: [], caps: [] };
  const root = sc.root = h('div', `background:${C.bg}`); root.className = 'scene';
  const cd = PH();
  nar(sc, 'n5', .3);
  const map = [[0, 5.3, 105.1, 110.4], [5.3, 6.7, 110.4, 111.8], [6.7, 7.4, 115.1, 115.8], [7.4, 8.05, 115.8, 117.1], [8.05, 16.15, 117.1, 125.2], [16.15, 16.9, 125.2, 126.7], [16.9, 18.4, 126.7, 128.2]];
  sc.audio.push({ file: 'cache/ring.wav', s: 5.3, in: 0, out: 1.4, gain: -4 });
  const fbOut = outOf(map, 117.2);
  hin(sc, 'feedback', fbOut, 0, 8.04, 'नमस्ते, यह पाला सेवा है। क्या आज सुबह आपके खेत में पाला दिखा? हाँ के लिए 1, नहीं के लिए 2 दबाएँ।', 'Did you see frost in your field this morning? Press 1 for yes, 2 for no.');
  const thOut = outOf(map, 126.8);
  hin(sc, 'feedback_thanks', thOut + .05, 0, .84, 'धन्यवाद।', 'Thank you.');
  sc.dur = 18.4;
  const vw = capView(root, cd, { x: 0, y: 70, w: W, h: CH - 70 });
  tagEl(root, 'Live on AWS: next-morning workflow', `left:24px;top:14px;background:${C.deep};color:#fff;border-color:${C.deep}`);
  sc.update = (t) => { vw.set(mp(map, t), CAMP); };
  return sc;
}
