function dashBands(root, cd) {
  const hdr = capView(root, cd, { x: 0, y: 0, w: W, h: 78 });
  const kpi = capView(root, cd, { x: 0, y: 80, w: W, h: 180 });
  const win = capView(root, cd, { x: 0, y: 262, w: W, h: CH - 262 });
  kpi.win.style.borderTop = `2px solid ${C.line}`; win.win.style.borderTop = `2px solid ${C.line}`;
  return { hdr, kpi, win, set(src, cam, hl, shift = 0) {
    hdr.set(src, { x: 0, y: 0, w: W }, false); kpi.set(src, { x: 0, y: 160, w: W }, false); win.set(src, cam);
    for (let i = 0; i < 6; i++) kpi.hl(i, 28 + i * 311.5 + 4, 162 + shift, 304, 98, hl && hl[i] ? hl[i] : 0);
  } };
}
function sceneDash() {
  const sc = { id: 'dash', audio: [], caps: [] };
  const root = sc.root = h('div', `background:${C.bg}`); root.className = 'scene';
  const cd = DS();
  nar(sc, 'n6a', .3); const tb = .3 + D.nar.n6a.dur + .4; let e = nar(sc, 'n6b', tb);
  const cut = e + .2, td = cut + .1; e = nar(sc, 'n6d', td); const tc = e + .2; e = nar(sc, 'n6c', tc);
  const sw = cut + 1.1; // switch to "with farmer answers" while "lowered" is said
  const map = [[0, tb - .2, 2.0, 9.4], [tb - .2, cut, 9.4, 14.5], [cut, sw, 32.3, 33.4], [sw, sw + 1.6, 33.4, 35.0], [sw + 1.6, sw + 4.9, 35.0, 38.3], [sw + 4.9, 40, 38.3, 38.3]];
  sc.dur = e + .6;
  const v = dashBands(root, cd);
  // split lower area for the 13 Jan view: map on the left, zoomed "what the answers changed" on the right
  const L = capView(root, cd, { x: 0, y: 262, w: 960, h: CH - 262 }), R = capView(root, cd, { x: 960, y: 262, w: 960, h: CH - 262 });
  L.win.style.borderTop = R.win.style.borderTop = `2px solid ${C.line}`; R.win.style.borderLeft = `2px solid ${C.line}`;
  const Y = (y) => ({ x: 0, y, w: W });
  const camKeys = [[0, Y(700)], [tb - .6, Y(700)], [tb, Y(1290)], [tb + 2.6, Y(1290)], [tb + 3.2, Y(430)]];
  tagEl(root, 'Real forecasts. Simulated farmers and answers.', `right:24px;bottom:16px;z-index:5;background:${C.amberbg}`);
  const lab = tagEl(root, '', `left:24px;bottom:16px;z-index:5;background:${C.deep};color:#fff;border-color:${C.deep};opacity:0`);
  sc.update = (t) => {
    const sr = mp(map, t); const split = t >= cut;
    const hl = [0, 0, 0, 0, 0, 0];
    if (t >= tb + 1.1 && t < cut) { hl[1] = 1; hl[5] = 1; }
    if (t >= tc) { hl[1] = 1; hl[3] = 1; hl[4] = 1; }
    v.hdr.set(sr, { x: 0, y: 0, w: W }, false); v.kpi.set(sr, { x: 0, y: 160, w: W }, false);
    for (let i = 0; i < 6; i++) v.kpi.hl(i, 28 + i * 311.5 + 4, 162 + (sr >= 10.55 ? 87 : 0), 304, 98, hl[i]);
    v.win.win.style.display = split ? 'none' : 'block'; L.win.style.display = R.win.style.display = split ? 'block' : 'none';
    if (!split) v.win.set(sr, camAt(camKeys, t));
    else { L.set(sr, { x: 40, y: 430, w: 1090 }, true); R.set(sr, { x: 1140, y: 572, w: 780 }, false); }
    lab.textContent = t < sw ? 'Forecast model only' : 'With farmer answers'; lab.style.opacity = split ? 1 : 0;
  };
  return sc;
}
function sceneQuiet() {
  const sc = { id: 'quiet', audio: [], caps: [] };
  const root = sc.root = h('div', `background:${C.bg}`); root.className = 'scene';
  const cd = DS();
  const e = nar(sc, 'n7', .4); sc.dur = e + .6;
  const v = dashBands(root, cd);
  tagEl(root, 'Live from AWS: the night of 19 December', `left:24px;bottom:16px;z-index:5;background:${C.deep};color:#fff;border-color:${C.deep}`);
  sc.update = (t) => { v.set(mp([[0, 6.4, 38.0, 43.8]], t), { x: 0, y: 340, w: W }, [0, t > .6 ? 1 : 0, 0, 0, 0, 0]); };
  return sc;
}
