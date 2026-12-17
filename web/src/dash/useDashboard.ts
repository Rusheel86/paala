import { useEffect, useRef, useState } from 'react'
import { API_URL, HAS_API } from '../api'
import type { DashboardData } from './types'

const URL_ = HAS_API ? `${API_URL}/dashboard` : `${import.meta.env.BASE_URL}data/dashboard.json`

export function useDashboard() {
  const [data, setData] = useState<DashboardData | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [fetchedAt, setFetchedAt] = useState<Date | null>(null)
  const alive = useRef(true)
  useEffect(() => {
    alive.current = true
    const load = async () => {
      try {
        const r = await fetch(URL_, { cache: 'no-store' })
        if (!r.ok) throw new Error(`HTTP ${r.status}`)
        const j = (await r.json()) as DashboardData
        if (alive.current) { setData(j); setError(null); setFetchedAt(new Date()) }
      } catch (e) {
        if (alive.current) setError(String((e as Error).message ?? e))
      }
    }
    load()
    const t = setInterval(load, 15000)
    return () => { alive.current = false; clearInterval(t) }
  }, [])
  return { data, error, fetchedAt, source: HAS_API ? 'API' : 'local file' }
}
