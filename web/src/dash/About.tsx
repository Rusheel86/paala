const REPO = (import.meta.env.VITE_REPO_URL as string | undefined)?.replace(/\/+$/, '')
const ref = (path: string, label: string) => (REPO ? <a href={`${REPO}/blob/main/${path}`}>{label}</a> : <code>{label}</code>)

export default function About() {
  return (
    <div className="about">
      <p><b>What &ldquo;frost risk&rdquo; means.</b> A night from 18:00 to 08:00 with ERA5 minimum 2 m temperature at or below 4 &deg;C, cloud cover at or below 30% and wind at or below 10 km/h. The 4 &deg;C limit is an assumption.</p>
      <p><b>Backtest, 9 winters.</b> Paala caught 41.7% of frost-risk nights with 0.68 false calls per farmer per season. The simple forecast baseline (minimum at or below 3 &deg;C) caught 41.7% with 0.77. The two are not distinguishable. Paala&rsquo;s probabilities score better: Brier 0.0109 against 0.0211 for the baseline.</p>
      <p><b>Feedback test, backtest against 8 stations.</b> A per-station shift from farmer answers lowered the Brier score from 0.0522 to 0.0401, and did better than one district-wide shift (0.0435).</p>
      <p className="warn"><b>Limitation.</b> The label comes from reanalysis, not observed frost, and real-time skill is likely lower than the backtest.</p>
      <p className="links">Read more: {ref('docs/results.md', 'docs/results.md')}, {ref('docs/feedback-results.md', 'docs/feedback-results.md')}, {ref('README.md', 'README.md')}</p>
    </div>
  )
}
