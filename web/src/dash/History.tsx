import type { HistoryRow } from './types'
import { pct } from './scale'

function Strip({ title, rows, value, stacked, fmt }: { title: string; rows: HistoryRow[]; value: (r: HistoryRow) => number; stacked?: boolean; fmt?: (n: number) => string }) {
  const W = 300, H = 56, gap = 6
  const max = Math.max(1e-9, ...rows.map(value))
  const bw = (W - gap * (rows.length - 1)) / rows.length
  const f = fmt ?? ((n: number) => String(n))
  const last = rows[rows.length - 1]
  return (
    <div className="strip">
      <div className="strip-h"><span>{title}</span><b>{last ? f(value(last)) : ''}</b></div>
      <svg viewBox={`0 0 ${W} ${H + 14}`} className="chart" role="img" aria-label={`${title} for the last ${rows.length} nights`}>
        {rows.map((r, i) => {
          const h = (value(r) / max) * H, x = i * (bw + gap)
          const yesH = stacked && r.answered ? (r.yes / r.answered) * h : 0
          return (
            <g key={r.night}>
              <title>{`${r.night}: ${f(value(r))}${stacked ? ` (${r.yes} frost, ${r.no} none)` : ''}`}</title>
              <rect x={x} y={H - h} width={bw} height={Math.max(h, 1)} rx={3} className={stacked ? 'b-no' : 'b-main'} />
              {stacked && yesH > 0 && <rect x={x} y={H - h} width={bw} height={Math.max(yesH - 1, 0)} rx={3} className="b-yes" />}
              <text x={x + bw / 2} y={H + 12} textAnchor="middle" className="ax">{r.night.slice(8)}</text>
            </g>
          )
        })}
      </svg>
    </div>
  )
}

export default function History({ rows }: { rows: HistoryRow[] }) {
  return (
    <>
      <Strip title="Average frost risk across PINs" rows={rows} value={(r) => r.p_final_mean} fmt={(n) => pct(n, 0)} />
      <Strip title="Farmers called" rows={rows} value={(r) => r.called} />
      <Strip title="Morning answers" rows={rows} value={(r) => r.answered} stacked />
      <p className="key"><span><i className="sq b-yes" /> saw frost</span> <span><i className="sq b-no" /> no frost</span> <span>Numbers are December dates; last bar is the latest night.</span></p>
    </>
  )
}
