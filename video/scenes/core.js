// core helpers: DOM, easing, capture views, captions
const D = window.DATA;
const W = 1920, H = 1080, CH = 904;
const C = { deep: '#0E2A4F', blue: '#1F5784', ice: '#B4D3E2', bg: '#E7EDEF', sand: '#C7BBA3', sandd: '#7A6E56', amber: '#8A4B00', amberbg: '#FFE9BF', amberbd: '#E0A43A', ink: '#17262E', mu: '#566870', panel: '#F7F9F9', line: '#C5D1D6', night: '#0A1E3A' };
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const ease = (k) => (k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2);
const eo = (k) => 1 - Math.pow(1 - k, 3);
const ramp = (t, a, b) => clamp((t - a) / (b - a));
const lerp = (a, b, k) => a + (b - a) * k;
const NS = 'http://www.w3.org/2000/svg';
function h(tag, css, parent, html) { const e = document.createElement(tag); if (css) e.style.cssText = (/(^|;)\s*(left|right|top|bottom):/.test(css) && !/position:/.test(css) ? 'position:absolute;' : '') + css; if (html != null) e.innerHTML = html; if (parent) parent.appendChild(e); return e; }
function sv(parent, vb, css) { const s = document.createElementNS(NS, 'svg'); s.setAttribute('viewBox', vb); s.setAttribute('xmlns', NS); s.style.cssText = 'position:absolute;left:0;top:0;' + (css || ''); parent.appendChild(s); return s; }
function se(parent, tag, attrs, text) { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); if (text != null) e.textContent = text; parent.appendChild(e); return e; }
const pending = [];
const bis = (arr, v) => { let lo = 0, hi = arr.length - 1, r = -1; while (lo <= hi) { const m = (lo + hi) >> 1; if (arr[m] <= v) { r = m; lo = m + 1; } else hi = m - 1; } return r; };
function mkCapData(m, dir) {
  const imgs = m.frames.map((f) => { const i = new Image(); i.src = D.base + dir + '/' + f.f; return i; });
  return { m, imgs, ft: m.frames.map((f) => f.t - m.t0), cur: m.events.filter((e) => e.type === 'cur').map((e) => ({ t: e.t - m.t0, x: e.x, y: e.y })), get curT() { return this._ct || (this._ct = this.cur.map((c) => c.t)); },
    clicks: m.events.filter((e) => e.type === 'click').map((e) => e.t - m.t0), sc: m.w / m.vw, ev: (type) => m.events.filter((e) => e.type === type).map((e) => ({ ...e, t: e.t - m.t0 })) };
}
const CUR = `<svg viewBox="0 0 32 32" width="38" height="38"><path d="M5 3 L5 25 L11 20 L15 29 L19 27 L15 18 L23 18 Z" fill="#0E2A4F" stroke="#fff" stroke-width="2" stroke-linejoin="round"/></svg>`;
function capView(parent, cd, box) {
  const win = h('div', `left:${box.x}px;top:${box.y}px;width:${box.w}px;height:${box.h}px`, parent); win.className = 'cap-win';
  const world = h('div', `width:${cd.m.w}px;height:${cd.m.h}px`, win); world.className = 'world';
  const img = h('img', `width:${cd.m.w}px;height:${cd.m.h}px`, world);
  const rips = [0, 1].map(() => { const r = h('div', '', world); r.className = 'rip'; return r; });
  const cur = h('div', 'position:absolute;left:0;top:0;display:none', world, CUR);
  const hls = [];
  let last = -1;
  return {
    win, world, hl(i, x, y, w, hh, o) { if (!hls[i]) { hls[i] = h('div', '', world); hls[i].className = 'hl'; } const e = hls[i]; e.style.cssText = `left:${x}px;top:${y}px;width:${w}px;height:${hh}px;opacity:${o}`; },
    set(srcT, cam, showCur = true) {
      const s = box.w / cam.w;
      world.style.transform = `translate(${-cam.x * s}px,${-cam.y * s}px) scale(${s})`;
      const idx = Math.max(0, bis(cd.ft, srcT));
      if (idx !== last) { last = idx; img.src = cd.imgs[idx].src; pending.push(img.decode().catch(() => {})); }
      const ci = bis(cd.curT, srcT);
      if (showCur && ci >= 0) { const c = cd.cur[ci]; cur.style.display = 'block'; cur.style.transform = `translate(${c.x * cd.sc}px,${c.y * cd.sc}px)`; } else cur.style.display = 'none';
      rips.forEach((r, i) => {
        const cl = cd.clicks.filter((c) => srcT - c >= 0 && srcT - c < .7)[i];
        if (cl == null || !showCur) { r.style.opacity = 0; return; }
        const k = (srcT - cl) / .7, c = cd.cur[Math.max(0, bis(cd.curT, cl))];
        r.style.opacity = 1 - k; r.style.transform = `translate(${c.x * cd.sc}px,${c.y * cd.sc}px) scale(${1 + k * 4})`;
      });
    },
  };
}
// piecewise time map: segs [o0,o1,s0,s1]
function mp(segs, t) {
  let s = segs[0];
  for (const g of segs) { if (t >= g[0]) s = g; }
  const k = s[1] > s[0] ? clamp((t - s[0]) / (s[1] - s[0])) : 0;
  return s[2] + (s[3] - s[2]) * k;
}
// out time at which a source time is reached
function outOf(segs, src) { for (const g of segs) { if (g[3] > g[2] && src >= g[2] && src <= g[3]) return g[0] + (src - g[2]) / (g[3] - g[2]) * (g[1] - g[0]); } return null; }
function camAt(keys, t) {
  let a = keys[0], b = keys[0];
  for (let i = 0; i < keys.length; i++) { if (keys[i][0] <= t) { a = keys[i]; b = keys[Math.min(i + 1, keys.length - 1)]; } }
  const k = b[0] > a[0] ? ease(clamp((t - a[0]) / (b[0] - a[0]))) : 1;
  return { x: lerp(a[1].x, b[1].x, k), y: lerp(a[1].y, b[1].y, k), w: lerp(a[1].w, b[1].w, k) };
}
// captions from a narration key, sentence-split, time proportional to length
function narCaps(key, start) {
  const n = D.nar[key]; const parts = n.text.match(/[^.?!]+[.?!]+/g) || [n.text];
  const lines = []; let acc = '';
  for (const p of parts) { acc = acc ? acc + ' ' + p.trim() : p.trim(); if (acc.length > 50) { lines.push(acc); acc = ''; } }
  if (acc) lines.length && acc.length < 30 ? (lines[lines.length - 1] += ' ' + acc) : lines.push(acc);
  if (n.starts) { // timed from the recorded words
    let w = 0; const s = lines.map((l) => { const x = start + (w ? n.starts[w] : 0); w += l.split(/\s+/).length; return x; });
    return lines.map((l, i) => ({ s: s[i], e: i + 1 < lines.length ? s[i + 1] : start + n.dur, en: l }));
  }
  const tot = lines.reduce((s, l) => s + l.length, 0); let t = start; const out = [];
  for (const l of lines) { const d = n.dur * l.length / tot; out.push({ s: t, e: t + d, en: l }); t += d; }
  return out;
}
// when a word of a line is spoken, seconds from the start of that line
const said = (key, word) => { const i = D.nar[key].text.split(/\s+/).findIndex((w) => w.replace(/[^\w-]/g, '') === word); if (i < 0) throw new Error(key + ': ' + word); return D.nar[key].starts[i]; };
const nar = (sc, key, at) => { sc.audio.push({ file: `cache/nar/${key}.mp3`, s: at, in: 0, out: D.nar[key].dur, gain: 0 }); sc.caps.push(...narCaps(key, at)); return at + D.nar[key].dur; };
const hin = (sc, id, at, inn, out, hi, en) => { sc.audio.push({ file: `../web/public/audio/${id}.mp3`, s: at, in: inn, out, gain: 0, fade: .12 }); sc.caps.push({ s: at, e: at + (out - inn), hi, en, tr: true }); };
const tagEl = (parent, text, css) => { const e = h('div', css, parent, text); e.className = 'tag'; return e; };
