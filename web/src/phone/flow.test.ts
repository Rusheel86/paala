import { describe, expect, it } from 'vitest'
import { isValidPhone, normalisePhone, pressKey, startCall, type FlowResult } from './flow'

const typeKeys = (r: FlowResult, keys: string): FlowResult => [...keys].reduce((acc, k) => pressKey(acc.state, k), r)

describe('sign-up flow', () => {
  it('plays welcome first', () => {
    expect(startCall('signup').say).toEqual(['welcome'])
  })
  it('happy path: PIN then crop gives a signup effect and signup_done', () => {
    const r = typeKeys(startCall('signup'), '3350012')
    expect(r.say).toEqual(['signup_done'])
    expect(r.effect).toEqual({ type: 'signup', pincode: '335001', crop_key: 'potato' })
    expect(r.state.step).toBe('ended')
  })
  it('asks for the crop after a valid PIN', () => {
    const r = typeKeys(startCall('signup'), '335001')
    expect(r.say).toEqual(['crop'])
    expect(r.state.step).toBe('crop')
  })
  it('maps keys 1-4 to crops', () => {
    const crops = ['mustard', 'potato', 'chickpea', 'vegetables']
    crops.forEach((c, i) => {
      const r = typeKeys(startCall('signup'), `335901${i + 1}`)
      expect(r.effect).toMatchObject({ crop_key: c, pincode: '335901' })
    })
  })
  it('invalid PIN: says invalid_pin, clears digits, allows retry', () => {
    let r = typeKeys(startCall('signup'), '123456')
    expect(r.say).toEqual(['invalid_pin'])
    expect(r.state.step).toBe('pin')
    expect(r.state.digits).toBe('')
    r = typeKeys(r, '3350021')
    expect(r.effect).toEqual({ type: 'signup', pincode: '335002', crop_key: 'mustard' })
  })
  it('invalid key at crop prompt: invalid_key then crop again, no effect', () => {
    for (const k of ['0', '5', '9', '*', '#']) {
      const r = pressKey(typeKeys(startCall('signup'), '335001').state, k)
      expect(r.say).toEqual(['invalid_key', 'crop'])
      expect(r.effect).toBeUndefined()
      expect(r.state.step).toBe('crop')
    }
  })
  it('star clears typed digits; hash is ignored while typing a PIN', () => {
    let r = typeKeys(startCall('signup'), '3350#')
    expect(r.state.digits).toBe('3350')
    r = typeKeys(r, '*')
    expect(r.state.digits).toBe('')
  })
  it('does nothing after the call has ended', () => {
    const done = typeKeys(startCall('signup'), '3350011')
    expect(pressKey(done.state, '1')).toEqual({ state: done.state, say: [] })
  })
})

describe('alert call', () => {
  it('plays the alert and takes no key input', () => {
    const r = startCall('alert')
    expect(r.say).toEqual(['alert'])
    expect(pressKey(r.state, '1').say).toEqual([])
  })
})

describe('feedback call', () => {
  it('asks the question', () => {
    expect(startCall('feedback').say).toEqual(['feedback'])
  })
  it('1 = frost seen, 2 = no frost', () => {
    expect(pressKey(startCall('feedback').state, '1')).toMatchObject({ say: ['feedback_thanks'], effect: { type: 'answer', answer: 1 } })
    expect(pressKey(startCall('feedback').state, '2')).toMatchObject({ say: ['feedback_thanks'], effect: { type: 'answer', answer: 2 } })
  })
  it('invalid key repeats the question without an effect', () => {
    const r = pressKey(startCall('feedback').state, '7')
    expect(r.say).toEqual(['invalid_key', 'feedback'])
    expect(r.effect).toBeUndefined()
    expect(r.state.step).toBe('answer')
  })
})

describe('phone validation', () => {
  it('accepts Indian 10-digit mobiles with optional +91 or 0', () => {
    expect(isValidPhone('9876543210')).toBe(true)
    expect(isValidPhone('+91 98765 43210')).toBe(true)
    expect(isValidPhone('09876543210')).toBe(true)
    expect(normalisePhone('+91 98765-43210')).toBe('9876543210')
  })
  it('rejects bad numbers', () => {
    for (const p of ['', '12345', '5876543210', '98765432101', 'abcdefghij']) expect(isValidPhone(p)).toBe(false)
  })
})
