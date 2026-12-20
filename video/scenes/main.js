D.cd = { phone: mkCapData(D.phone, 'cache/cap/phone'), dash: mkCapData(D.dash, 'cache/cap/dash') };
const stage = document.getElementById('stage'), band = document.getElementById('band');
const scenes = [sceneHook(), sceneTitle(), scenePhone(), sceneRun(), sceneMorning(), sceneDash(), sceneImpact(), sceneQuiet(), sceneArch(), sceneResults(), sceneEnd()];
let T0 = 0; for (const s of scenes) { s.start = T0; T0 += s.dur; stage.appendChild(s.root); }
const TOTAL = T0;
const caps = scenes.flatMap((s) => s.caps.map((c) => ({ ...c, s: c.s + s.start, e: c.e + s.start })));
const hiEl = h('div', '', band), enEl = h('div', '', band); hiEl.className = 'hi'; enEl.className = 'en';
window.timeline = () => ({ total: TOTAL, scenes: scenes.map((s) => ({ id: s.id, start: s.start, dur: s.dur })), caps, audio: scenes.flatMap((s) => s.audio.map((a) => ({ ...a, s: a.s + s.start }))) });
window.ready = Promise.all([...D.cd.phone.imgs, ...D.cd.dash.imgs].map((i) => i.decode().catch(() => {})));
const XF = .35;
window.seek = async (t) => {
  let i = scenes.findIndex((s) => t >= s.start && t < s.start + s.dur); if (i < 0) i = scenes.length - 1;
  const sc = scenes[i]; const lt = t - sc.start;
  const prev = i > 0 && lt < XF ? scenes[i - 1] : null;
  for (const s of scenes) s.root.style.display = (s === sc || s === prev) ? 'block' : 'none';
  if (prev) { prev.update(prev.dur - .001); prev.root.style.opacity = 1; }
  sc.update(lt);
  sc.root.style.opacity = (prev || i === 0 ? ramp(lt, 0, XF) : 1) * (sc.id === 'end' ? 1 - ramp(lt, sc.dur - .5, sc.dur) : 1);
  const c = caps.find((x) => t >= x.s && t < x.e);
  if (c) { hiEl.textContent = c.hi || ''; hiEl.style.display = c.hi ? 'block' : 'none'; enEl.textContent = c.en || ''; enEl.className = 'en' + (c.hi ? ' small' : ''); const k = Math.min(ramp(t, c.s, c.s + .15), 1 - ramp(t, c.e - .1, c.e)); band.style.opacity = 1; hiEl.style.opacity = enEl.style.opacity = Math.max(k, 0); }
  else { hiEl.textContent = ''; enEl.textContent = ''; }
  await Promise.all(pending.splice(0));
};
