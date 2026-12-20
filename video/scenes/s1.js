// Scenes 1 (hook) and 2 (title)
function sceneHook() {
  const sc = { id: 'hook', audio: [], caps: [] };
  const root = sc.root = h('div', `background:${C.deep}`); root.className = 'scene';
  const a = 0.4; let e = nar(sc, 'n1a', a); const b = e + .1; e = nar(sc, 'n1b', b); const c = e + .1; e = nar(sc, 'n1c', c);
  sc.dur = e + .4; sc.tb = b; sc.tc = c;
  const s = sv(root, `0 0 ${W} ${CH}`, `width:${W}px;height:${CH}px`);
  let r = 7;
  const rnd = () => (r = (r * 16807) % 2147483647) / 2147483647;
  se(s, 'rect', { width: W, height: CH, fill: C.deep });
  const stars = []; for (let i = 0; i < 90; i++) { const x = rnd() * W, y = rnd() * 460; stars.push(se(s, 'circle', { cx: x, cy: y, r: 1.4 + rnd() * 2, fill: '#DCE7EC', opacity: .35 + rnd() * .5 })); }
  se(s, 'circle', { cx: 300, cy: 170, r: 56, fill: '#E3EEF3' }); se(s, 'circle', { cx: 328, cy: 154, r: 52, fill: C.deep });
  se(s, 'path', { d: `M0 640 C380 600 760 628 1100 606 C1500 596 1700 600 1920 600 L1920 ${CH} L0 ${CH} Z`, fill: C.night });
  const vx = 665, vy = 600;
  for (let i = -5; i <= 5; i++) se(s, 'line', { x1: vx + i * 6, y1: vy, x2: vx + i * 250, y2: CH, stroke: '#16365E', 'stroke-width': 3 });
  const frost = []; const plants = [];
  for (const rowi of [-4, -3, -2, -1, 0, 1, 2, 3, 4]) for (let k = 1; k <= 6; k++) {
    const d = Math.pow(k / 6, 1.5); const px = vx + rowi * 5.5 * (1 + d * 40) * .9 + (rnd() - .5) * 8, py = vy + 6 + d * (CH - vy - 40); const sz = 8 + d * 46;
    if (px < 30 || px > 1300) continue;
    const g = se(s, 'g', { transform: `translate(${px} ${py})` });
    se(g, 'path', { d: `M0 0 L0 ${-sz}`, stroke: '#6E9A8C', 'stroke-width': Math.max(2, sz / 9) });
    se(g, 'ellipse', { cx: -sz * .34, cy: -sz * .8, rx: sz * .32, ry: sz * .16, fill: '#6E9A8C', transform: `rotate(-25 ${-sz * .34} ${-sz * .8})` });
    se(g, 'ellipse', { cx: sz * .34, cy: -sz * .8, rx: sz * .32, ry: sz * .16, fill: '#6E9A8C', transform: `rotate(25 ${sz * .34} ${-sz * .8})` });
    se(g, 'ellipse', { cx: 0, cy: -sz * 1.02, rx: sz * .15, ry: sz * .26, fill: '#6E9A8C' });
    const f = se(g, 'g', { opacity: 0, stroke: '#EAF4F8', 'stroke-width': Math.max(1.5, sz / 18), 'stroke-linecap': 'round' });
    for (const [x, y] of [[-sz * .62, -sz * .86], [sz * .62, -sz * .86], [0, -sz * 1.3]]) { se(f, 'path', { d: `M${x - sz * .1} ${y} L${x + sz * .1} ${y} M${x} ${y - sz * .1} L${x} ${y + sz * .1}` }); }
    frost.push({ f, d });
  }
  const dots = []; for (let i = 0; i < 160; i++) { const y = 620 + rnd() * 270; dots.push({ c: se(s, 'circle', { cx: rnd() * 1300, cy: y, r: 1.5 + rnd() * 1.8, fill: '#EAF4F8', opacity: 0 }), th: rnd() }); }
  // thermometer panel
  const tx = 1580;
  se(s, 'rect', { x: tx - 220, y: 60, width: 530, height: 780, rx: 10, fill: '#0B2342', stroke: C.blue, 'stroke-width': 2 });
  const zy = 430;
  se(s, 'rect', { x: tx + 140, y: 130, width: 14, height: 640, rx: 7, fill: '#16365E' });
  se(s, 'line', { x1: tx + 100, x2: tx + 194, y1: zy, y2: zy, stroke: '#fff', 'stroke-width': 3, 'stroke-dasharray': '8 6' });
  se(s, 'text', { x: tx + 205, y: zy + 10, fill: '#fff', 'font-size': 34, 'font-weight': 700, 'font-family': 'Mukta' }, '0 °C');
  se(s, 'text', { x: tx + 205, y: 190, fill: C.ice, 'font-size': 28, 'font-family': 'Mukta' }, 'above 0');
  se(s, 'text', { x: tx + 205, y: 720, fill: C.ice, 'font-size': 28, 'font-family': 'Mukta' }, 'below 0');
  const air = se(s, 'g', {}); se(air, 'circle', { cx: tx + 147, cy: 330, r: 17, fill: C.sand });
  se(air, 'text', { x: tx + 112, y: 322, 'text-anchor': 'end', fill: '#fff', 'font-size': 32, 'font-weight': 600, 'font-family': 'Mukta' }, 'Air, 2 m up');
  se(air, 'text', { x: tx + 112, y: 356, 'text-anchor': 'end', fill: C.sand, 'font-size': 28, 'font-family': 'Mukta' }, 'a little above 0');
  const grd = se(s, 'g', {}); se(grd, 'circle', { cx: tx + 147, cy: 400, r: 17, fill: C.ice });
  const gt1 = se(grd, 'text', { x: tx + 112, y: 400, 'text-anchor': 'end', fill: '#fff', 'font-size': 32, 'font-weight': 600, 'font-family': 'Mukta' }, 'Crop height');
  const gt2 = se(grd, 'text', { x: tx + 112, y: 434, 'text-anchor': 'end', fill: C.ice, 'font-size': 28, 'font-family': 'Mukta' }, 'frozen');
  // article card
  const card = h('div', `left:330px;top:90px;width:1260px;height:690px;background:${C.bg};border-radius:10px;padding:46px 64px;opacity:0`, root);
  h('div', `font-size:30px;font-weight:600;color:${C.mu};letter-spacing:.5px`, card, 'DOWN TO EARTH  ·  20 JANUARY 2023');
  h('div', `font-size:50px;font-weight:700;line-height:1.15;margin-top:14px;color:${C.deep}`, card, 'Frost causes heavy damage to potato, vegetable crops in north India');
  h('div', `font-size:150px;font-weight:700;line-height:1.05;margin-top:30px;color:${C.blue}`, card, '30–40 per cent');
  h('div', `font-size:40px;font-weight:500;margin-top:8px;color:${C.ink}`, card, 'damage in some fields in Punjab, reported by farmers');
  h('div', `position:absolute;left:64px;bottom:34px;font-size:30px;color:${C.mu}`, card, 'Source: downtoearth.org.in, 20 January 2023 (full link in the README)');
  // fix text
  const fix = h('div', `left:140px;top:150px;width:1400px;opacity:0`, root);
  h('div', `font-size:34px;font-weight:600;color:${C.ice};letter-spacing:1px`, fix, 'THEY ALREADY KNOW THE FIX');
  h('div', `font-size:88px;font-weight:700;color:#fff;line-height:1.1;margin-top:6px`, fix, 'Light irrigation, that evening.');
  const miss = h('div', `left:140px;top:500px;width:1100px;opacity:0`, root);
  h('div', `font-size:34px;font-weight:600;color:${C.sand};letter-spacing:1px`, miss, 'WHAT IS MISSING');
  h('div', `font-size:64px;font-weight:700;color:#fff;line-height:1.15;margin-top:6px`, miss, 'A warning, for their own village, on the phone they already have.');
  const ph = sv(root, '0 0 300 520', `left:1480px;top:230px;width:300px;height:520px;opacity:0`);
  se(ph, 'rect', { x: 40, y: 20, width: 220, height: 480, rx: 34, fill: '#3B4A58' }); se(ph, 'rect', { x: 62, y: 70, width: 176, height: 130, rx: 6, fill: '#B1C4A0' });
  for (let i = 0; i < 12; i++) se(ph, 'rect', { x: 66 + (i % 3) * 56, y: 235 + Math.floor(i / 3) * 62, width: 48, height: 46, rx: 8, fill: '#8A97A2' });
  se(ph, 'rect', { x: 110, y: 40, width: 80, height: 8, rx: 4, fill: '#222E38' });
  sc.update = (t) => {
    const fr = ease(ramp(t, 1.2, 6.8)), mv = ease(ramp(t, 2.6, 6.2));
    stars.forEach((x, i) => x.setAttribute('opacity', (.35 + (i % 5) * .1) * (1 - .0)));
    frost.forEach((o) => o.f.setAttribute('opacity', clamp(fr * 1.6 - o.d * .5)));
    dots.forEach((o) => o.c.setAttribute('opacity', fr > o.th ? clamp((fr - o.th) * 6) * .9 : 0));
    grd.setAttribute('transform', `translate(0 ${lerp(0, 140, mv)})`);
    gt2.setAttribute('opacity', ramp(mv, .75, 1));
    gt2.textContent = mv > .75 ? 'below 0: frost' : '';
    const dim = ease(ramp(t, sc.tb - .4, sc.tb)) * .62;
    root.querySelector('svg').style.opacity = t < sc.tc ? 1 - dim : 1 - lerp(dim, .88, ease(ramp(t, sc.tc - .4, sc.tc + .3)));
    card.style.opacity = ease(ramp(t, sc.tb - .2, sc.tb + .5)) * (1 - ease(ramp(t, sc.tc - .6, sc.tc - .1)));
    card.style.transform = `translateY(${(1 - ease(ramp(t, sc.tb - .2, sc.tb + .6))) * 24}px)`;
    fix.style.opacity = ease(ramp(t, sc.tc, sc.tc + .5)); miss.style.opacity = ease(ramp(t, sc.tc + said('n1c', 'What'), sc.tc + said('n1c', 'What') + .6)); ph.style.opacity = ease(ramp(t, sc.tc + said('n1c', 'What') + .6, sc.tc + said('n1c', 'What') + 1.2));
    ph.style.transform = `translateX(${(1 - ease(ramp(t, sc.tc + said('n1c', 'What') + .6, sc.tc + said('n1c', 'What') + 1.3))) * 30}px)`;
  };
  return sc;
}
function sceneTitle() {
  const sc = { id: 'title', audio: [], caps: [] };
  const root = sc.root = h('div', `background:${C.deep}`); root.className = 'scene';
  const e = nar(sc, 'n2', .4); sc.dur = e + .5;
  const rings = sv(root, `0 0 ${W} ${CH}`, `width:${W}px;height:${CH}px`);
  const rr = [0, 1, 2].map(() => se(rings, 'circle', { cx: 250, cy: 452, r: 10, fill: 'none', stroke: C.ice, 'stroke-width': 3 }));
  se(rings, 'circle', { cx: 250, cy: 452, r: 22, fill: C.ice });
  const mark = h('div', `left:520px;top:170px;width:150px;height:150px;border-radius:14px 48px 14px 48px;background:${C.ice};color:${C.deep};font-size:96px;font-weight:700;display:grid;place-items:center`, root, 'पा');
  const t1 = h('div', `left:520px;top:350px;font-size:190px;font-weight:700;color:#fff;line-height:1`, root, 'Paala');
  const t1h = h('div', `left:1040px;top:395px;font-size:96px;font-weight:600;color:${C.ice};line-height:1`, root, 'पाला'); t1h.className = 'abs hi';
  const t2 = h('div', `left:520px;top:590px;font-size:56px;font-weight:600;color:#fff`, root, 'A frost warning that arrives as a phone call.');
  const t3 = h('div', `left:520px;top:670px;font-size:46px;font-weight:500;color:${C.sand}`, root, 'No app. No internet.');
  sc.update = (t) => {
    rr.forEach((c, i) => { const k = ((t * .5) + i / 3) % 1; c.setAttribute('r', 30 + k * 190); c.setAttribute('opacity', (1 - k) * .55); });
    for (const [el, a, b] of [[mark, .3, .9], [t1, .5, 1.1], [t1h, .8, 1.4], [t2, .4 + said('n2', 'A'), 1.1 + said('n2', 'A')], [t3, .4 + said('n2', 'No'), 1.0 + said('n2', 'No')]]) { const k = ease(ramp(t, a, b)); el.style.opacity = k; el.style.transform = `translateY(${(1 - k) * 18}px)`; }
  };
  return sc;
}
