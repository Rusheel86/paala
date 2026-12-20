// "One farm, one night": numbers: PIN 335711 (grid point P043), 13 Jan 2026: forecast min 2.7 C at 07:00, model-only P(frost) 0.3889.
function sceneImpact() {
  const sc = { id: 'impact', audio: [], caps: [] };
  const root = sc.root = h('div', `background:${C.deep}`); root.className = 'scene';
  const e = nar(sc, 'nImp', .4); sc.dur = e + .5;
  const at = (w) => .4 + said('nImp', w);
  let r = 11; const rnd = () => (r = (r * 16807) % 2147483647) / 2147483647;
  const half = (x0, right) => {
    const s = sv(root, '0 0 960 904', `left:${x0}px;width:960px;height:904px`);
    se(s, 'rect', { width: 960, height: 904, fill: C.deep });
    for (let i = 0; i < 40; i++) se(s, 'circle', { cx: rnd() * 960, cy: rnd() * 470, r: 1.3 + rnd() * 1.8, fill: '#DCE7EC', opacity: .3 + rnd() * .5 });
    se(s, 'circle', { cx: right ? 880 : 70, cy: 110, r: 38, fill: '#E3EEF3' }); se(s, 'circle', { cx: (right ? 880 : 70) + 18, cy: 98, r: 35, fill: C.deep });
    se(s, 'path', { d: 'M0 560 C240 540 700 566 960 548 L960 904 L0 904 Z', fill: C.night });
    const vx = 480, vy = 556; const furrows = [];
    for (let i = -4; i <= 4; i++) { se(s, 'line', { x1: vx + i * 4, y1: vy, x2: vx + i * 190, y2: 904, stroke: '#16365E', 'stroke-width': 3 }); furrows.push([vx + i * 4, vy, vx + i * 190, 904]); }
    const frost = [];
    for (const row of [-4, -3, -2, -1, 0, 1, 2, 3, 4]) for (let k = 1; k <= 6; k++) {
      const d = Math.pow(k / 6, 1.5); const px = vx + row * (4 + d * 186) + (rnd() - .5) * 6, py = vy + 6 + d * (904 - vy - 40), sz = 7 + d * 44;
      if (px < 15 || px > 945) continue;
      const g = se(s, 'g', { transform: `translate(${px} ${py})` });
      se(g, 'path', { d: `M0 0 L0 ${-sz}`, stroke: '#6E9A8C', 'stroke-width': Math.max(2, sz / 9) });
      for (const sd of [-1, 1]) se(g, 'ellipse', { cx: sd * sz * .34, cy: -sz * .8, rx: sz * .32, ry: sz * .16, fill: '#6E9A8C', transform: `rotate(${sd * 25} ${sd * sz * .34} ${-sz * .8})` });
      se(g, 'ellipse', { cx: 0, cy: -sz * 1.02, rx: sz * .15, ry: sz * .26, fill: '#6E9A8C' });
      if (!right) { const f = se(g, 'g', { opacity: 0, stroke: '#EAF4F8', 'stroke-width': Math.max(1.5, sz / 18), 'stroke-linecap': 'round' });
        for (const [x, y] of [[-sz * .62, -sz * .86], [sz * .62, -sz * .86], [0, -sz * 1.3]]) se(f, 'path', { d: `M${x - sz * .1} ${y} L${x + sz * .1} ${y} M${x} ${y - sz * .1} L${x} ${y + sz * .1}` }); frost.push({ f, d }); }
    }
    const water = right ? furrows.map(([x1, y1, x2, y2]) => se(s, 'line', { x1, y1, x2, y2, stroke: '#7FC2E3', 'stroke-width': 7, 'stroke-linecap': 'round', 'stroke-dasharray': '26 40', opacity: 0 })) : [];
    return { s, frost, water };
  };
  const Lh = half(0, false), Rh = half(960, true);
  h('div', `left:959px;top:0;width:3px;height:904px;background:${C.blue}`, root);
  h('div', `left:0;top:36px;width:960px;text-align:center;font-size:50px;font-weight:700;color:#fff`, root, 'Without a call');
  h('div', `left:960px;top:36px;width:960px;text-align:center;font-size:50px;font-weight:700;color:#fff`, root, 'With Paala');
  const cardCss = `top:128px;width:620px;background:${C.bg};border-radius:10px;padding:18px 26px;opacity:0`;
  const fc = h('div', `left:170px;${cardCss}`, root);
  h('div', `font-size:30px;font-weight:600;color:${C.mu}`, fc, 'Forecast minimum, air at 2 m');
  h('div', `font-size:104px;font-weight:700;line-height:1.05;color:${C.deep}`, fc, '2.7 °C');
  h('div', `font-size:36px;font-weight:600;color:${C.blue}`, fc, 'above freezing');
  const noW = h('div', `left:0;top:420px;width:960px;text-align:center;font-size:56px;font-weight:700;color:${C.sand};opacity:0`, root, 'No warning');
  const pc = h('div', `left:1130px;${cardCss}`, root);
  h('div', `font-size:30px;font-weight:600;color:${C.mu}`, pc, 'Paala, from that forecast');
  h('div', `font-size:104px;font-weight:700;line-height:1.05;color:${C.blue}`, pc, '39%');
  h('div', `font-size:36px;font-weight:600;color:${C.deep}`, pc, 'frost risk. The phone rings.');
  h('div', `font-size:28px;color:${C.mu};margin-top:2px`, pc, 'call threshold: 20% potato, 30% mustard');
  const ready = h('div', `left:960px;top:420px;width:960px;text-align:center;font-size:56px;font-weight:700;color:${C.ice};opacity:0`, root, 'Irrigated before night');
  const ph = sv(root, '0 0 120 160', 'left:1020px;top:190px;width:90px;height:120px;opacity:0');
  se(ph, 'rect', { x: 20, y: 10, width: 80, height: 140, rx: 14, fill: '#3B4A58' }); se(ph, 'rect', { x: 30, y: 28, width: 60, height: 44, rx: 4, fill: '#B1C4A0' });
  const chip = h('div', `left:360px;top:760px;width:1200px;text-align:center;font-size:34px;font-weight:600;color:${C.deep};background:${C.ice};border-radius:999px;padding:8px 24px;opacity:0`, root, 'The weather record (ERA5) marks that night as frost-risk');
  h('div', `left:0;top:846px;width:1920px;text-align:center;font-size:28px;color:${C.sand}`, root, 'Illustration. Real forecast and weather record, simulated farmer. PIN 335711, grid point P043, night of 13 Jan 2026.');
  const fade = (el, a, b, dy = 12) => { const k = ease(ramp(sc._t, a, b)); el.style.opacity = k; el.style.transform = `translateY(${(1 - k) * dy}px)`; };
  sc.update = (t) => {
    sc._t = t;
    fade(fc, at('air'), at('air') + .6); fade(pc, at('Paala'), at('Paala') + .6);
    const fr = ease(ramp(t, at('freezing'), at('freezing') + 4)); Lh.frost.forEach((o) => o.f.setAttribute('opacity', clamp(fr * 1.6 - o.d * .5)));
    fade(noW, at('thirty-nine'), at('thirty-nine') + .6, 0); fade(chip, at('weather'), at('weather') + .6, 0);
    const pk = ramp(t, at('Paala') + .3, at('Paala') + .7); ph.style.opacity = pk * (Math.sin(t * 18) > 0 ? 1 : .6); ph.style.transform = `rotate(${pk * Math.sin(t * 30) * 5}deg)`;
    const wk = ramp(t, at('rang'), at('rang') + .5); Rh.water.forEach((w) => { w.setAttribute('opacity', wk * .9); w.setAttribute('stroke-dashoffset', -(t - at('rang')) * 120); });
    fade(ready, at('evening'), at('evening') + .6, 0);
    ph.style.opacity = t > at('rang') ? Math.max(0, 1 - ramp(t, at('rang'), at('rang') + .5)) : ph.style.opacity;
  };
  return sc;
}
