// Talks to the simulator routes in docs/contracts.md. Without VITE_API_URL everything stays in memory (offline mode).
import { API_URL, HAS_API } from '../api'
import type { CropKey } from './flow'

export type RingKind = 'alert' | 'feedback'
export interface RingingCall { kind: RingKind; night: string }

export const offlineStore = { signups: [] as { phone: string; pincode: string; crop_key: CropKey }[], answers: [] as { phone: string; answer: 1 | 2 }[] }

async function post(path: string, body: unknown): Promise<void> {
  const r = await fetch(`${API_URL}${path}`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) })
  if (!r.ok) throw new Error(`HTTP ${r.status}`)
}

export async function postSignup(phone: string, pincode: string, crop_key: CropKey): Promise<string> {
  if (!HAS_API) { offlineStore.signups.push({ phone, pincode, crop_key }); return 'Kept in memory only (offline mode)' }
  try { await post('/sim/signup', { phone, pincode, crop_key }); return 'Sign-up saved to the Paala API' } catch (e) { return `Could not save sign-up: ${(e as Error).message}` }
}
export async function postAnswer(phone: string, answer: 1 | 2): Promise<string> {
  if (!HAS_API) { offlineStore.answers.push({ phone, answer }); return 'Kept in memory only (offline mode)' }
  try { await post('/sim/answer', { phone, answer }); return 'Answer saved: it will adjust this PIN on the dashboard' } catch (e) { return `Could not save answer: ${(e as Error).message}` }
}

/** Tolerant parser: accepts an array or {calls|inbox|items:[...]}; ringing = status "ringing". */
export function parseInbox(j: unknown): RingingCall[] {
  const list: unknown[] = Array.isArray(j) ? j : Array.isArray((j as any)?.calls) ? (j as any).calls : Array.isArray((j as any)?.inbox) ? (j as any).inbox : Array.isArray((j as any)?.items) ? (j as any).items : []
  const out: RingingCall[] = []
  for (const c of list as any[]) {
    if (!c || (c.status && c.status !== 'ringing')) continue
    const raw = String(c.message_id ?? c.kind ?? c.type ?? c.sk ?? '')
    const kind: RingKind | null = raw.includes('feedback') ? 'feedback' : raw.includes('alert') ? 'alert' : null
    if (kind) out.push({ kind, night: String(c.night ?? String(c.sk ?? '').split('#')[0] ?? '') })
  }
  return out
}
export async function fetchInbox(phone: string): Promise<RingingCall[]> {
  if (!HAS_API) return []
  const r = await fetch(`${API_URL}/sim/inbox?phone=${encodeURIComponent(phone)}`)
  if (!r.ok) throw new Error(`HTTP ${r.status}`)
  return parseInbox(await r.json())
}
