import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useDashboard } from './useDashboard'
import type { RecentAnswer } from './types'
import MapPanel from './MapPanel'
import Stations from './Stations'
import Reliability from './Reliability'
import History from './History'
import About from './About'

const akey = (a: RecentAnswer) => `${a.time}|${a.pincode}|${a.answer}`
const byTime = (a: RecentAnswer, b: RecentAnswer) => a.time.localeCompare(b.time)

function fmtTime(iso: string) {
  const d = new Date(iso)
  return isNaN(+d) ? iso : d.toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit', hour12: false, timeZone: 'Asia/Kolkata' }) + ' IST'
}

export default function Dashboard() {
  const { data, error, fetchedAt, source } = useDashboard()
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
      seen.current.add(akey(a))
      setShown((s) => [...s, a])
      pulse(a.pincode)
    }, i * gap)))
  }, [pulse])

  const answers = useMemo(() => (data ? [...data.recent_answers].sort(byTime) : []), [data])

  useEffect(() => {
    if (!data) return
    if (seen.current.size === 0) { reveal(answers, 650); return } // first load: answers arrive one by one
    const fresh = answers.filter((a) => !seen.current.has(akey(a)))
    if (fresh.length) reveal(fresh, 400)
  }, [data, answers, reveal])
  useEffect(() => () => timers.current.forEach(clearTimeout), [])

  const replay = () => {
    timers.current.forEach(clearTimeout); timers.current = []
    seen.current = new Set(); setShown([]); reveal(answers, 650)
  }

  if (!data) {
    return <main className="boot">{error ? <p>Could not load the dashboard ({error}). Retrying every 15 seconds.</p> : <p>Loading tonight's picture</p>}</main>
  }
  const t = data.totals
  const kpis: [string, string, number, string?][] = [
    ['पंजीकृत किसान', 'Farmers registered', t.farmers],
    ['आज रात फ़ोन', 'Called tonight', t.called_tonight],
    ['सुबह पूछा', 'Feedback asked', t.feedback_asked],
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

      <section className="kpis" aria-label="Key numbers">
        {kpis.map(([hi, en, v, tone]) => (
          <div key={en} className={`kpi ${tone ?? ''}`}>
            <b>{v.toLocaleString('en-IN')}</b>
            <span lang="hi">{hi}</span><small>{en}</small>
          </div>
        ))}
      </section>

      <main className="grid">
        <section className="panel map-panel" aria-labelledby="h-map">
          <h2 id="h-map"><span lang="hi">पाला</span> / Frost risk tonight</h2>
          <MapPanel pins={data.pins} hover={hover} setHover={setHover} flash={flash} />
        </section>

        <section className="panel stations" aria-labelledby="h-st">
          <h2 id="h-st">Farmers are the weather stations</h2>
          <Stations data={data} shown={shown} hover={hover} setHover={setHover} onReplay={replay} />
        </section>

        <section className="panel" aria-labelledby="h-rel">
          <h2 id="h-rel">Predicted vs reported</h2>
          <Reliability bins={data.reliability} simulated={data.simulated} />
        </section>
        <section className="panel" aria-labelledby="h-hist">
          <h2 id="h-hist">Last nights</h2>
          <History rows={data.history} />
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
