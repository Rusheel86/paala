// One sequential ramp (ice to deep blue) for P(frost). Stops are where officers look: the crop call thresholds sit at 0.2 and 0.3.
export const STOPS: [number, string][] = [
  [0, '#D3E6F0'], [0.1, '#A6CCE0'], [0.2, '#78AECB'], [0.3, '#3D84AF'], [0.5, '#1F5784'], [0.8, '#0E2A4F'],
]
const hex = (h: string) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16))
export function riskColor(p: number): string {
  const x = Math.max(0, Math.min(0.8, p))
  for (let i = 1; i < STOPS.length; i++) {
    if (x <= STOPS[i][0]) {
      const [a, ca] = STOPS[i - 1], [b, cb] = STOPS[i]
      const t = (x - a) / (b - a), A = hex(ca), B = hex(cb)
      return `rgb(${A.map((v, k) => Math.round(v + (B[k] - v) * t)).join(',')})`
    }
  }
  return STOPS[STOPS.length - 1][1]
}
export const pct = (p: number, d = 0) => `${(p * 100).toFixed(d)}%`
export const oddsMult = (shift: number) => Math.exp(shift)
