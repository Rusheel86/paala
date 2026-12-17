import type { DashboardData, HistoryRow, Pin, Totals } from './types'

export interface NightView {
  night: string
  isTonight: boolean
  source: 'live' | 'replay'
  pins: Pin[]
  totals: { farmers: number; called: number; asked: number | null; answered: number; yes: number; no: number }
}

const tonightView = (d: DashboardData): NightView => ({
  night: d.night, isTonight: true, source: 'live', pins: d.pins,
  totals: { farmers: d.totals.farmers, called: d.totals.called_tonight, asked: d.totals.feedback_asked, answered: d.totals.answered, yes: d.totals.yes, no: d.totals.no },
})

/** Past nights that carry per-PIN data and can be viewed. */
export const viewableNights = (d: DashboardData): HistoryRow[] =>
  d.history.filter((h) => h.night !== d.night && Array.isArray(h.pins) && h.pins.length > 0)

/** Pure: the data to show for `night` (null or unknown night = tonight). Lat/lon/farmers come from the top-level pins. */
export function selectNight(d: DashboardData, night: string | null): NightView {
  const h = night ? viewableNights(d).find((x) => x.night === night) : undefined
  if (!h) return tonightView(d)
  const base = new Map(d.pins.map((p) => [p.pincode, p]))
  const pins: Pin[] = []
  for (const p of h.pins!) {
    const b = base.get(p.pincode)
    if (b) pins.push({ ...b, p_model: p.p_model, p_final: p.p_final, shift: p.shift, called: p.called, answers_yes: p.answers_yes, answers_no: p.answers_no })
  }
  return {
    night: h.night, isTonight: false, source: h.source ?? 'replay', pins,
    totals: { farmers: d.totals.farmers, called: h.called, asked: null, answered: h.answered, yes: h.yes, no: h.no },
  }
}
export type { Totals }
