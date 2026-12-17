import { useState } from 'react'
import type { ReliabilityBin } from './types'
import { pct } from './scale'

// Wilson 95% interval for the share reporting frost in a bin.
function wilson(p: number, n: number): [number, number] {
  if (n === 0) return [0, 0]
  const z = 1.96, d = 1 + (z * z) / n, c = p + (z * z) / (2 * n), m = z * Math.sqrt((p * (1 - p)) / n + (z * z) / (4 * n * n))
  return [Math.max(0, (c - m) / d), Math.min(1, (c + m) / d)]
}

export default function Reliability({ bins, simulated }: { bins: ReliabilityBin[]; simulated: boolean }) {
  const [tip, setTip] = useState<ReliabilityBin | null>(null)
  const W = 360, H = 320, L = 48, R = 12, T = 12, B = 58
  const sx = (v: number) => L + v * (W - L - R), sy = (v: number) => T + (1 - v) * (H - T - B)
  const ticks = [0, 0.25, 0.5, 0.75, 1]
  const pts = bins.filter((b) => b.n > 0)
  return (
    <>
      <p className="lede">If the forecast says 30%, about 3 in 10 farmers should report frost. Points on the dashed line are well calibrated. Whiskers are 95% ranges; hollow points have fewer than 10 answers.</p>
      <svg viewBox={`0 0 ${W} ${H}`} className="chart" role="img" aria-label="Reliability chart: predicted probability against share of farmers reporting frost">
        {ticks.map((t) => (
          <g key={t}>
            <line x1={L} x2={W - R} y1={sy(t)} y2={sy(t)} className="gl" />
            <text x={L - 6} y={sy(t) + 4} textAnchor="end" className="ax">{pct(t)}</text>
            <text x={sx(t)} y={H - B + 16} textAnchor="middle" className="ax">{pct(t)}</text>
          </g>
        ))}
        <line x1={sx(0)} y1={sy(0)} x2={sx(1)} y2={sy(1)} className="diag" />
        <text x={sx(0.62)} y={sy(0.7)} className="ax diag-l" transform={`rotate(-38 ${sx(0.62)} ${sy(0.7)})`}>perfectly calibrated</text>
        <polyline fill="none" className="rel-line" points={pts.map((b) => `${sx(b.p_mean)},${sy(b.reported_yes_rate)}`).join(' ')} />
        {pts.map((b) => {
          const [lo, hi] = wilson(b.reported_yes_rate, b.n)
          const low = b.n < 10
          return (
            <g key={b.bin} onMouseEnter={() => setTip(b)} onMouseLeave={() => setTip(null)} tabIndex={0} onFocus={() => setTip(b)} onBlur={() => setTip(null)}>
              <line x1={sx(b.p_mean)} x2={sx(b.p_mean)} y1={sy(lo)} y2={sy(hi)} className="whisk" />
              <circle cx={sx(b.p_mean)} cy={sy(b.reported_yes_rate)} r={5} className={low ? 'pt low' : 'pt'} />
              <circle cx={sx(b.p_mean)} cy={sy(b.reported_yes_rate)} r={13} fill="transparent" />
              <text x={sx(b.p_mean)} y={H - B + 30} textAnchor="middle" className="ax n">{b.n}</text>
            </g>
          )
        })}
        <text x={L - 40} y={H - B + 30} className="ax n">n =</text>
        <text x={(L + W - R) / 2} y={H - 4} textAnchor="middle" className="axt">Predicted P(frost)</text>
        <text transform={`translate(11 ${(T + H - B) / 2}) rotate(-90)`} textAnchor="middle" className="axt">Farmers reporting frost</text>
        {tip && (
          <g className="svg-tip" transform={`translate(${Math.min(sx(tip.p_mean) + 8, W - 150)} ${Math.max(sy(tip.reported_yes_rate) - 52, 4)})`}>
            <rect width="142" height="44" rx="3" />
            <text x="8" y="17">Predicted {pct(tip.p_mean)}, reported {pct(tip.reported_yes_rate)}</text>
            <text x="8" y="34">{tip.n} answers in bin {tip.bin}</text>
          </g>
        )}
      </svg>
      <div className="lg-row"><span><i className="dot after" /> bins of farmer answers</span><span><i className="dash" /> perfect calibration</span>{simulated && <span className="mu">demo seed numbers</span>}</div>
      <details className="tbl"><summary>Show as table</summary>
        <table><thead><tr><th>Bin</th><th>Predicted</th><th>Reported</th><th>n</th></tr></thead>
          <tbody>{bins.map((b) => <tr key={b.bin}><td>{b.bin}</td><td>{pct(b.p_mean)}</td><td>{pct(b.reported_yes_rate)}</td><td>{b.n}</td></tr>)}</tbody></table>
      </details>
    </>
  )
}
