// Writes a realistic placeholder public/data/dashboard.json (simulated=true). Backend overwrites it with real data.
import fs from 'node:fs'
const csv = fs.readFileSync(new URL('../../data/fixtures/pincodes_sri_ganganagar.csv', import.meta.url), 'utf8').trim().split(/\r?\n/).slice(1)
let s = 20261218
const rnd = () => ((s = (s * 1664525 + 1013904223) >>> 0) / 2 ** 32)
const logit = (p) => Math.log(p / (1 - p)), sig = (x) => 1 / (1 + Math.exp(-x))
const r2 = (x) => Math.round(x * 100) / 100
const pins = csv.map((l, i) => {
  const [pincode, lat, lon] = l.split(',')
  const north = Math.max(0, (+lat - 29.1) / 1.0) // colder toward the north in this toy field
  const p_model = r2(Math.min(0.62, Math.max(0.02, 0.06 + 0.3 * north * rnd() + 0.2 * rnd() * (i % 5 === 0 ? 1.5 : 0.4))))
  const shift = r2((rnd() - 0.35) * 1.5)
  const p_final = r2(sig(logit(p_model) + shift))
  const farmers = 6 + Math.floor(rnd() * 15)
  const called = p_final >= 0.2 ? Math.max(1, Math.round(farmers * (0.3 + rnd() * 0.4))) : 0
  const asked = Math.round(farmers * 0.45)
  const answered = Math.min(asked, Math.round(asked * (0.5 + rnd() * 0.5)))
  const yes = Math.round(answered * Math.min(0.95, p_final * 1.3 + 0.1 * rnd()))
  return { pincode, lat: +lat, lon: +lon, p_model, p_final, shift, farmers, called, answers_yes: yes, answers_no: answered - yes }
})
const sum = (f) => pins.reduce((a, p) => a + f(p), 0)
const yes = sum((p) => p.answers_yes), no = sum((p) => p.answers_no)
const night = '2026-12-18'
const history = []
for (let d = 7; d >= 1; d--) {
  const c = Math.floor(rnd() * 40), a = Math.floor(c * (0.4 + rnd() * 0.4)), y = Math.round(a * rnd() * 0.5)
  history.push({ night: `2026-12-${String(18 - d).padStart(2, '0')}`, p_final_mean: r2(0.05 + rnd() * 0.18), called: c, answered: a, yes: y, no: a - y })
}
const centers = [0.05, 0.15, 0.25, 0.35, 0.45, 0.55, 0.65, 0.75, 0.85, 0.95]
const ns = [640, 210, 120, 74, 41, 26, 14, 8, 5, 3]
const reliability = centers.map((c, i) => {
  const n = ns[i], rate = Math.min(1, Math.max(0, c * (i > 4 ? 0.8 : 1.05) + (rnd() - 0.5) * (0.16 / Math.sqrt(n / 40 + 1))))
  return { bin: `${(i / 10).toFixed(1)}-${((i + 1) / 10).toFixed(1)}`, p_mean: r2(c - 0.01 + rnd() * 0.02), reported_yes_rate: r2(rate), n }
})
const byYes = [...pins].filter((p) => p.answers_yes + p.answers_no > 0).sort(() => rnd() - 0.5).slice(0, 14)
const recent_answers = byYes.map((p, i) => {
  const m = 8 * 60 + 14 - i * 3
  return { time: `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`, pincode: p.pincode, answer: rnd() < p.p_final * 1.4 ? 'yes' : 'no', was_called: rnd() < 0.7, simulated: true }
})
const out = {
  generated_at: '2026-12-18T17:42:10+05:30', night, district: 'Sri Ganganagar', simulated: true, model_version: 'lr-iso-2017-2025',
  totals: { farmers: sum((p) => p.farmers), called_tonight: sum((p) => p.called), feedback_asked: Math.round((yes + no) * 1.35), answered: yes + no, yes, no },
  pins, history, reliability, recent_answers,
}
fs.writeFileSync(new URL('../public/data/dashboard.json', import.meta.url), JSON.stringify(out, null, 2))
console.log('pins', pins.length, out.totals)
