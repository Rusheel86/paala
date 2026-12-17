// Phone flows, mirroring the Amazon Connect contact flows. Pure functions: no I/O, no audio, no network.
// The UI feeds key presses in and plays whatever prompt ids come out; effects are sent to the API by the caller.
import prompts from '../../../flows/prompts_hi.json'
import { PILOT_PINS } from './pins'

export type PromptId = 'welcome' | 'invalid_pin' | 'crop' | 'signup_done' | 'alert' | 'feedback' | 'feedback_thanks' | 'invalid_key'
export type CallKind = 'signup' | 'alert' | 'feedback'
export type CropKey = 'mustard' | 'potato' | 'chickpea' | 'vegetables'

export const CROPS: Record<string, CropKey> = { '1': 'mustard', '2': 'potato', '3': 'chickpea', '4': 'vegetables' }
export const PIN_LENGTH = 6

export interface FlowState {
  kind: CallKind
  step: 'pin' | 'crop' | 'answer' | 'ended'
  digits: string // PIN digits typed so far
  pincode?: string // accepted PIN, kept until the crop is chosen
}
export type Effect =
  | { type: 'signup'; pincode: string; crop_key: CropKey }
  | { type: 'answer'; answer: 1 | 2 }
export interface FlowResult { state: FlowState; say: PromptId[]; effect?: Effect }

export function promptText(id: PromptId): { hi: string; en: string } {
  return prompts[id]
}

export function startCall(kind: CallKind): FlowResult {
  switch (kind) {
    case 'signup': return { state: { kind, step: 'pin', digits: '' }, say: ['welcome'] }
    case 'alert': return { state: { kind, step: 'ended', digits: '' }, say: ['alert'] } // message only, no keys
    case 'feedback': return { state: { kind, step: 'answer', digits: '' }, say: ['feedback'] }
  }
}

export function isValidPhone(raw: string): boolean {
  return /^[6-9]\d{9}$/.test(raw.replace(/[\s-]/g, '').replace(/^(\+91|0)/, ''))
}
export function normalisePhone(raw: string): string {
  return raw.replace(/[\s-]/g, '').replace(/^(\+91|0)/, '')
}

export function pressKey(s: FlowState, key: string, pilot: ReadonlySet<string> = PILOT_PINS): FlowResult {
  if (s.step === 'ended') return { state: s, say: [] }
  if (s.step === 'pin') {
    if (key === '*') return { state: { ...s, digits: '' }, say: [] }
    if (!/^\d$/.test(key)) return { state: s, say: [] } // '#' etc. are ignored while typing a PIN
    const digits = s.digits + key
    if (digits.length < PIN_LENGTH) return { state: { ...s, digits }, say: [] }
    if (pilot.has(digits)) return { state: { ...s, step: 'crop', digits, pincode: digits }, say: ['crop'] }
    return { state: { ...s, digits: '' }, say: ['invalid_pin'] } // stay on the PIN step: retry
  }
  if (s.step === 'crop') {
    const crop = CROPS[key]
    if (!crop) return { state: s, say: ['invalid_key', 'crop'] }
    return { state: { ...s, step: 'ended' }, say: ['signup_done'], effect: { type: 'signup', pincode: s.pincode!, crop_key: crop } }
  }
  // feedback answer
  if (key === '1' || key === '2') {
    return { state: { ...s, step: 'ended' }, say: ['feedback_thanks'], effect: { type: 'answer', answer: key === '1' ? 1 : 2 } }
  }
  return { state: s, say: ['invalid_key', 'feedback'] }
}
