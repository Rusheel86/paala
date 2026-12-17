import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useDashboard } from './useDashboard'
import type { RecentAnswer } from './types'
import MapPanel from './MapPanel'
import Stations from './Stations'
import Reliability from './Reliability'
import History from './History'
import About from './About'
import { selectNight } from './nightView'

const akey = (a: RecentAnswer) => `${a.time}|${a.pincode}|${a.answer}`
/** Keys with an occurrence suffix so identical answers in one snapshot stay distinct. */
const withKeys = (list: RecentAnswer[]) => { const c = new Map<string, number>(); return list.map((a) => { const k = akey(a), n = (c.get(k) ?? 0) + 1; c.set(k, n); return { a, k: `${k}#${n}` } }) }
const byTime = (a: RecentAnswer, b: RecentAnswer) => a.time.localeCompare(b.time)

const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
function fmtRange(a: string, b: string) {
  const [, am, ad] = a.split('-').map(Number), [, bm, bd] = b.split('-').map(Number), y = b.slice(0, 4)
  return am === bm ? `${ad}\u2013${bd} ${MON[bm - 1]} ${y}` : `${ad} ${MON[am - 1]} \u2013 ${bd} ${MON[bm - 1]} ${y}`
}

function fmtDay(iso: string) {
  const [y, m, d] = iso.split('-').map(Number)
  return `${d} ${MON[m - 1]} ${y}`
}

function fmtTime(iso: string) {
  const d = new Date(iso)
  return isNaN(+d) ? iso : d.toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit', hour12: false, timeZone: 'Asia/Kolkata' }) + ' IST'
}

export default function Dashboard() {
  const { data, error, fetchedAt, source } = useDashboard()
  const [sel, setSel] = useState<string | null>(null)
  const [hover, setHover] = useState<string | null>(null)
  const [shown, setShown] = useState<RecentAnswer[]>([])
  const [flash, setFlash] = useState<Record<string, number>>({})
  const seen = useRef<Set<string>>(new Set())
  const timers = useRef<number[]>([])

  const pulse = useCallback((pin: string) => {
    setFlash((f) => ({ ...f, [pin]: Date.now() }))
    timers.current.push(window.setTimeout(() => setFlash((f) => { const n = { ...f }; delete n[pin]; return n }), 2200))
  }, [])

  const reveal = useCallback((items: RecentAnswer[], gap: number) => {
    items.forEach((a, i) => timers.current.push(window.setTimeout(() => {
      setShown((s) => [...s, a])
      pulse(a.pincode)
    }, i * gap)))
  }, [pulse])

  const answers = useMemo(() => (data ? [...data.recent_answers].sort(byTime) : []), [data])

  useEffect(() => {
    if (!data) return
    const keyed = withKeys(answers)
    const first = seen.current.size === 0
    const fresh = keyed.filter((x) => !seen.current.has(x.k))
    keyed.forEach((x) => seen.current.add(x.k))
    if (fresh.length) reveal(fresh.map((x) => x.a), first ? 650 : 400) // first load: answers arrive one by one
  }, [data, answers, reveal])
  useEffect(() => () => timers.current.forEach(clearTimeout), [])

  const replay = () => {
    timers.current.forEach(clearTimeout); timers.current = []
    setShown([]); reveal(answers, 650)
  }

  if (!data) {
    return <main className="boot">{error ? <p>Could not load the dashboard ({error}). Retrying every 15 seconds.</p> : <p>Loading tonight's picture</p>}</main>
  }
  const view = selectNight(data, sel)
  const t = view.totals
  const quiet = view.isTonight && t.called === 0
  const maxP = Math.max(0, ...view.pins.map((p) => p.p_final))
  const viewLabel = `${fmtDay(view.night)}${view.source === 'replay' ? ' (replay)' : ''}`
  const kpis: [string, string, number | null, string?][] = [
    ['पंजीकृत किसान', 'Farmers registered', t.farmers],
    ['आज रात फ़ोन', view.isTonight ? 'Called tonight' : 'Called that night', t.called],
    ['सुबह पूछा', 'Feedback asked', t.asked],
    ['जवाब मिले', 'Answered', t.answered],
    ['पाला दिखा', 'Saw frost (1)', t.yes, 'yes'],
    ['पाला नहीं', 'No frost (2)', t.no, 'no'],
  ]
  return (
    <div className="app">
      <header className="top">
        <div className="brand">
          <span className="mark" aria-hidden="true">पा</span>
          <div>
            <h1>Paala <span lang="hi">पाला</span></h1>
            <p>Frost warnings by phone call, for {data.district}</p>
          </div>
        </div>
        <dl className="meta">
          <div><dt>Night</dt><dd>{data.night}</dd></div>
          <div><dt>Model</dt><dd>{data.model_version}</dd></div>
          <div><dt>Updated</dt><dd>{fmtTime(data.generated_at)}</dd></div>
          <div><dt>Source</dt><dd>{source}{error ? ' (offline, showing last copy)' : fetchedAt ? '' : ''}</dd></div>
        </dl>
        <div className="top-right">
          {data.simulated && <span className="badge" role="status"><i aria-hidden="true" />Simulated data — demo seed</span>}
          <a className="btn" href="/phone">Open phone simulator</a>
        </div>
      </header>

      {data.replay_of && <p className="replay-banner">History: replay of real forecasts, {fmtRange(data.replay_of.from, data.replay_of.to)}; farmers and answers simulated.</p>}

      {!view.isTonight && (
        <div className="viewing" role="status">
          <b>Viewing {viewLabel}</b>
          <span>Map, numbers and answer shifts are for that night. Farmers and answers are simulated.</span>
          <button className="btn solid" onClick={() => setSel(null)}>Back to tonight</button>
        </div>
      )}

      <section className="kpis" aria-label="Key numbers">
        {kpis.map(([hi, en, v, tone]) => (
          <div key={en} className={`kpi ${tone ?? ''}`}>
            <b>{v === null ? '\u2013' : v.toLocaleString('en-IN')}</b>
            <span lang="hi">{hi}</span><small>{en === 'Called tonight' && quiet ? 'Called tonight (none needed)' : en}</small>
          </div>
        ))}
      </section>

      <main className="grid">
        <section className="panel map-panel" aria-labelledby="h-map">
          <h2 id="h-map"><span lang="hi">पाला</span> / {view.isTonight ? 'Frost risk tonight' : `Frost risk on ${viewLabel}`}</h2>
          {quiet && (
            <div className="quiet" role="status">
              <b>No frost likely tonight, no calls.</b> <span lang="hi">आज रात पाला नहीं, कोई फ़ोन नहीं।</span>
              <span>That is the point: Paala only calls when it matters. Highest P(frost) in any PIN tonight is {(maxP * 100).toFixed(1)}%, below the 20% call level.</span>
            </div>
          )}
          <MapPanel pins={view.pins} hover={hover} setHover={setHover} flash={view.isTonight ? flash : {}} />
        </section>

        <section className="panel stations" aria-labelledby="h-st">
          <h2 id="h-st">Farmers are the weather stations</h2>
          <Stations pins={view.pins} answered={t.answered} live={view.isTonight} shown={shown} hover={hover} setHover={setHover} onReplay={replay} />
        </section>

        <section className="panel" aria-labelledby="h-rel">
          <h2 id="h-rel">Predicted vs reported</h2>
          <Reliability bins={data.reliability} simulated={data.simulated} />
        </section>
        <section className="panel" aria-labelledby="h-hist">
          <h2 id="h-hist">Last nights</h2>
          <History rows={data.history} selected={sel} onSelect={(n) => { setSel(n); window.scrollTo({ top: 0, behavior: 'smooth' }) }} tonight={data.night} />
        </section>
        <section className="panel" aria-labelledby="h-about">
          <h2 id="h-about">About the model</h2>
          <About />
        </section>
      </main>
      <footer className="foot">Paala is a pilot. Map tiles and data &copy; OpenStreetMap contributors. Phone numbers never appear on this page.</footer>
    </div>
  )
}
