import { useMemo } from 'react'
import type { Pin, RecentAnswer } from './types'
import { oddsMult, pct } from './scale'

interface Props { pins: Pin[]; answered: number; live: boolean; shown: RecentAnswer[]; hover: string | null; setHover: (p: string | null) => void; onReplay: () => void }

export default function Stations({ pins, answered, live, shown, hover, setHover, onReplay }: Props) {
  const moved = pins.filter((p) => Math.abs(p.shift) >= 0.1)
  const rows = useMemo(() => [...pins].sort((a, b) => Math.abs(b.shift) - Math.abs(a.shift)).slice(0, 8), [pins])
  const max = Math.max(0, ...rows.flatMap((r) => [r.p_model, r.p_final]))
  const axisMax = max < 0.1 ? Math.max(0.01, Math.ceil(max * 200) / 200) : Math.max(0.5, Math.ceil(max * 10) / 10) // zoom in on quiet nights
  const x = (p: number) => `${(p / axisMax) * 100}%`
  const up = moved.filter((p) => p.shift > 0).length
  return (
    <>
      <p className="lede">
        Each morning, farmers press 1 (frost) or 2 (no frost). Those answers move their own PIN&rsquo;s forecast.
        <b> {answered} answers have shifted {moved.length} of {pins.length} PINs</b>, {up} up and {moved.length - up} down.
      </p>

      <h3>What the answers changed <small>forecast before, after</small></h3>
      <ul className="dumb" aria-label="Per-PIN forecast before and after farmer answers">
        {rows.map((r) => (
          <li key={r.pincode} className={hover === r.pincode ? 'on' : ''} onMouseEnter={() => setHover(r.pincode)} onMouseLeave={() => setHover(null)}
            title={`${r.pincode}: model ${pct(r.p_model)} to ${pct(r.p_final)}; ${r.answers_yes} frost, ${r.answers_no} none; odds x${oddsMult(r.shift).toFixed(1)}`}>
            <span className="pin">{r.pincode}</span>
            <span className="track">
              <i className="line" style={{ left: x(Math.min(r.p_model, r.p_final)), width: `calc(${x(Math.abs(r.p_final - r.p_model))})` }} />
              <i className="dot before" style={{ left: x(r.p_model) }} />
              <i className="dot after" style={{ left: x(r.p_final) }} />
            </span>
            <span className={`sh ${r.shift >= 0 ? 'pos' : 'neg'}`}>{r.shift >= 0 ? '+' : '−'}{Math.abs(r.shift).toFixed(2)}</span>
            <span className="cnt">{r.answers_yes}Y {r.answers_no}N</span>
          </li>
        ))}
      </ul>
      <p className="key"><span>Scale 0 to {pct(axisMax, axisMax < 0.1 ? 1 : 0)}.</span> <i className="dot before" /> forecast model <i className="dot after" /> after farmer answers. Shift in log-odds; +0.69 doubles the odds of frost.</p>

      {!live && <p className="hint feed-note">The live answer feed shows the latest morning only. Go back to tonight to watch answers arrive.</p>}
      {live && <><h3>Morning answers, as they arrive
        <button className="link" onClick={onReplay}>Replay</button>
      </h3>
      <ol className="feed" aria-live="polite" aria-label="Recent morning answers">
        {[...shown].reverse().map((a, i) => (
          <li key={`${shown.length - i}${a.time}${a.pincode}`} className={`${a.answer} ${hover === a.pincode ? 'on' : ''}`} onMouseEnter={() => setHover(a.pincode)} onMouseLeave={() => setHover(null)}>
            <time>{a.time}</time>
            <span className="pin">{a.pincode}</span>
            <b>{a.answer === 'yes' ? 'Saw frost' : 'No frost'}</b>
            <span className="tag">{a.was_called ? 'was called' : 'random check'}{a.simulated ? ', simulated' : ''}</span>
          </li>
        ))}
        {shown.length === 0 && <li className="empty">No answers yet this morning. They appear here after the 8:00 feedback calls.</li>}
      </ol></>}
    </>
  )
}
