import type React from 'react'
import type { HistoryRow } from './types'
import { pct } from './scale'

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

interface Sel { selected: string | null; viewable: Set<string>; onSelect: (n: string) => void }

function Strip({ title, rows, value, stacked, fmt, sel, focusable }: { title: string; rows: HistoryRow[]; value: (r: HistoryRow) => number; stacked?: boolean; fmt?: (n: number) => string; sel: Sel; focusable?: boolean }) {
  const W = 300, H = 56, gap = 6
  const max = Math.max(1e-9, ...rows.map(value))
  const bw = (W - gap * (rows.length - 1)) / rows.length
  const f = fmt ?? ((n: number) => String(n))
  const last = rows[rows.length - 1]
  return (
    <div className="strip">
      <div className="strip-h"><span>{title}</span><b>{last ? f(value(last)) : ''}</b></div>
      <svg viewBox={`0 0 ${W} ${H + 28}`} className="chart" role="img" aria-label={`${title} for the last ${rows.length} nights`}>
        {rows.map((r, i) => {
          const h = (value(r) / max) * H, x = i * (bw + gap)
          const yesH = stacked && r.answered ? (r.yes / r.answered) * h : 0
          return (
            <g key={r.night} className={`col ${sel.viewable.has(r.night) ? 'can' : ''} ${sel.selected === r.night ? 'sel' : ''}`}
              {...(sel.viewable.has(r.night) ? {
                onClick: () => sel.onSelect(r.night),
                ...(focusable ? { tabIndex: 0, role: 'button', 'aria-label': `View night ${r.night}`, 'aria-pressed': sel.selected === r.night,
                  onKeyDown: (e: React.KeyboardEvent) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); sel.onSelect(r.night) } } } : {}),
              } : {})}>
              <rect x={x - 3} y={0} width={bw + 6} height={H + 16} rx={4} className="hit" />
              <title>{`${r.night}: ${f(value(r))}${stacked ? ` (${r.yes} frost, ${r.no} none)` : ''}`}</title>
              <rect x={x} y={H - h} width={bw} height={Math.max(h, 1)} rx={3} className={`${stacked ? 'b-no' : 'b-main'} ${r.source === 'replay' ? 'replay' : ''}`} />
              {stacked && yesH > 0 && <rect x={x} y={H - h} width={bw} height={Math.max(yesH - 1, 0)} rx={3} className={`b-yes ${r.source === 'replay' ? 'replay' : ''}`} />}
              <text x={x + bw / 2} y={H + 12} textAnchor="middle" className="ax">{+r.night.slice(8)}</text>
              {(i === 0 || r.night.slice(5, 7) !== rows[i - 1].night.slice(5, 7)) && <text x={x + bw / 2} y={H + 25} textAnchor="middle" className="ax">{MONTHS[+r.night.slice(5, 7) - 1]}</text>}
            </g>
          )
        })}
      </svg>
    </div>
  )
}

export default function History({ rows, selected, onSelect, tonight }: { rows: HistoryRow[]; selected: string | null; onSelect: (n: string | null) => void; tonight: string }) {
  const viewable = new Set(rows.filter((r) => r.night !== tonight && r.pins && r.pins.length).map((r) => r.night))
  const sel: Sel = { selected, viewable, onSelect: (n) => onSelect(n) }
  return (
    <>
      {viewable.size > 0 && (
        <label className="nightsel">View night on the map
          <select value={selected ?? ''} onChange={(e) => onSelect(e.target.value || null)}>
            <option value="">Tonight ({tonight})</option>
            {rows.filter((r) => viewable.has(r.night)).map((r) => <option key={r.night} value={r.night}>{r.night}{r.source === 'replay' ? ' (replay)' : ''}</option>)}
          </select>
        </label>
      )}
      <Strip title="Average frost risk across PINs" rows={rows} value={(r) => r.p_final_mean} fmt={(n) => pct(n, 0)} sel={sel} focusable />
      <Strip title="Farmers called" rows={rows} value={(r) => r.called} sel={sel} />
      <Strip title="Morning answers" rows={rows} value={(r) => r.answered} stacked sel={sel} />
      {viewable.size > 0 && <p className="replay-note">Click a bar, or use the night menu, to see that night on the map.</p>}
      <p className="key"><span><i className="sq b-yes" /> saw frost</span> <span><i className="sq b-no" /> no frost</span> <span>Last bar is the latest night.</span></p>
      {rows.some((r) => r.source === 'replay') && <p className="replay-note"><i className="sq pale" /> Pale bars: replay of real archived forecasts, farmers and answers simulated. Solid bars: live.</p>}
    </>
  )
}
