import { describe, expect, it } from 'vitest'
import { selectNight, viewableNights } from './nightView'
import type { DashboardData } from './types'

const pin = (pincode: string, p: number) => ({ pincode, lat: 29, lon: 73, p_model: p, p_final: p, shift: 0, farmers: 10, called: 0, answers_yes: 0, answers_no: 0 })
const d = {
  night: '2026-12-17', district: 'X', simulated: true, generated_at: '', model_version: 'm', mode: 'live', replay_of: null,
  totals: { farmers: 20, called_tonight: 0, feedback_asked: 5, answered: 0, yes: 0, no: 0 },
  pins: [pin('335001', 0.001), pin('335002', 0.002)],
  history: [
    { night: '2026-01-11', source: 'replay', p_final_mean: 0.3, called: 273, answered: 207, yes: 25, no: 182,
      pins: [{ pincode: '335001', p_model: 0.4, p_final: 0.57, shift: 0.7, called: 12, answers_yes: 4, answers_no: 3 }, { pincode: '999999', p_model: 0.1, p_final: 0.1, shift: 0, called: 0, answers_yes: 0, answers_no: 0 }] },
    { night: '2026-01-12', source: 'replay', p_final_mean: 0.1, called: 0, answered: 0, yes: 0, no: 0 },
    { night: '2026-12-17', source: 'live', p_final_mean: 0.001, called: 0, answered: 0, yes: 0, no: 0, pins: [] },
  ],
  reliability: [], recent_answers: [],
} as unknown as DashboardData

describe('selectNight', () => {
  it('null gives tonight with the top-level pins and totals', () => {
    const v = selectNight(d, null)
    expect(v.isTonight).toBe(true)
    expect(v.pins).toBe(d.pins)
    expect(v.totals.called).toBe(0)
  })
  it('a replay night merges per-night values onto top-level pin geometry', () => {
    const v = selectNight(d, '2026-01-11')
    expect(v.isTonight).toBe(false)
    expect(v.source).toBe('replay')
    expect(v.totals).toMatchObject({ called: 273, answered: 207, yes: 25, no: 182, asked: null })
    expect(v.pins).toHaveLength(1) // unknown PIN dropped
    expect(v.pins[0]).toMatchObject({ pincode: '335001', lat: 29, farmers: 10, p_final: 0.57, p_model: 0.4, called: 12 })
  })
  it('falls back to tonight for unknown nights or nights without pin data', () => {
    expect(selectNight(d, '2025-01-01').isTonight).toBe(true)
    expect(selectNight(d, '2026-01-12').isTonight).toBe(true)
    expect(selectNight(d, '2026-12-17').isTonight).toBe(true)
  })
  it('lists only past nights with pin data', () => {
    expect(viewableNights(d).map((h) => h.night)).toEqual(['2026-01-11'])
  })
})
