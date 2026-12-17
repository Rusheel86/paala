import { useCallback, useEffect, useRef, useState } from 'react'
import { HAS_API } from '../api'
import { isValidPhone, normalisePhone, pressKey, promptText, startCall, type CallKind, type FlowResult, type FlowState, type PromptId } from './flow'
import { playPrompt, ringBurst, stopSpeech, type Voice } from './audio'
import { fetchInbox, postAnswer, postSignup, type RingKind } from './backend'

type Phase = 'idle' | 'ringing' | 'incall'
interface LogLine { id: number; who: 'paala' | 'you' | 'system'; hi?: string; text: string }

const KEYS: [string, string][] = [['1', ''], ['2', 'abc'], ['3', 'def'], ['4', 'ghi'], ['5', 'jkl'], ['6', 'mno'], ['7', 'pqrs'], ['8', 'tuv'], ['9', 'wxyz'], ['*', ''], ['0', '+'], ['#', '']]
const KIND_LABEL: Record<CallKind, string> = { signup: 'Sign-up line', alert: 'Frost alert', feedback: 'Morning check' }

export default function PhonePage() {
  const [phoneRaw, setPhoneRaw] = useState('')
  const phone = normalisePhone(phoneRaw)
  const valid = isValidPhone(phoneRaw)
  const [phase, setPhase] = useState<Phase>('idle')
  const [kind, setKind] = useState<CallKind>('signup')
  const [flow, setFlow] = useState<FlowState | null>(null)
  const [caption, setCaption] = useState<PromptId | null>(null)
  const [log, setLog] = useState<LogLine[]>([])
  const [voice, setVoice] = useState<Voice | null>(null)
  const [pollNote, setPollNote] = useState('')
  const [secs, setSecs] = useState(0)
  const [ringKind, setRingKind] = useState<RingKind>('alert')
  const flowRef = useRef<FlowState | null>(null)
  const token = useRef(0)
  const lines = useRef(0)
  const handled = useRef<Set<string>>(new Set())
  const ringId = useRef<string | null>(null)
  const phaseRef = useRef<Phase>('idle')
  phaseRef.current = phase

  const addLog = useCallback((who: LogLine['who'], text: string, hi?: string) => setLog((l) => [{ id: ++lines.current, who, text, hi }, ...l].slice(0, 40)), [])

  const hangUp = useCallback((why = 'Call ended') => {
    token.current++; stopSpeech()
    flowRef.current = null; setFlow(null); setCaption(null); setPhase('idle'); setSecs(0)
    addLog('system', why)
  }, [addLog])

  const say = useCallback(async (ids: PromptId[], endsCall: boolean) => {
    const my = ++token.current
    for (const id of ids) {
      if (token.current !== my) return
      setCaption(id)
      const p = promptText(id)
      addLog('paala', p.en, p.hi)
      await playPrompt(id, setVoice)
    }
    if (token.current === my && endsCall) setTimeout(() => token.current === my && hangUp(), 1200)
  }, [addLog, hangUp])

  const begin = useCallback((k: CallKind) => {
    const r: FlowResult = startCall(k)
    setKind(k); flowRef.current = r.state; setFlow(r.state); setPhase('incall'); setSecs(0)
    addLog('system', k === 'signup' ? 'Dialled the Paala number' : k === 'alert' ? 'Answered the frost alert call' : 'Answered the morning feedback call')
    void say(r.say, r.state.step === 'ended')
  }, [addLog, say])

  const ring = useCallback((k: RingKind, id: string) => {
    if (phaseRef.current !== 'idle') return
    ringId.current = id; setRingKind(k); setPhase('ringing'); addLog('system', k === 'alert' ? 'Incoming call from Paala' : 'Incoming call from Paala (morning check)')
  }, [addLog])

  const press = useCallback((key: string) => {
    if (phaseRef.current !== 'incall' || !flowRef.current) return
    addLog('you', `Pressed ${key}`)
    const r = pressKey(flowRef.current, key)
    flowRef.current = r.state; setFlow(r.state)
    if (r.effect) {
      const e = r.effect
      void (e.type === 'signup' ? postSignup(phone, e.pincode, e.crop_key) : postAnswer(phone, e.answer)).then((m) => addLog('system', m))
    }
    if (r.say.length) void say(r.say, r.state.step === 'ended')
  }, [addLog, phone, say])

  const green = () => {
    if (phase === 'ringing') { handled.current.add(ringId.current ?? ''); begin(ringKind) }
    else if (phase === 'idle') { if (valid) begin('signup'); else addLog('system', 'Enter a valid 10-digit mobile number first') }
  }
  const red = () => {
    if (phase === 'ringing') { handled.current.add(ringId.current ?? ''); setPhase('idle'); addLog('system', 'Call declined') }
    else if (phase === 'incall') hangUp('You hung up')
  }

  // ringing: tone every 2 s, give up after 40 s
  useEffect(() => {
    if (phase !== 'ringing') return
    ringBurst()
    const t = setInterval(ringBurst, 2000)
    const miss = setTimeout(() => { handled.current.add(ringId.current ?? ''); setPhase('idle'); addLog('system', 'Missed call') }, 40000)
    return () => { clearInterval(t); clearTimeout(miss) }
  }, [phase, addLog])
  // call timer
  useEffect(() => { if (phase !== 'incall') return; const t = setInterval(() => setSecs((s) => s + 1), 1000); return () => clearInterval(t) }, [phase])
  // inbox polling every 5 s (API mode only)
  useEffect(() => {
    if (!HAS_API || !valid) return
    let stop = false
    const tick = async () => {
      if (phaseRef.current !== 'idle') return
      try {
        const calls = await fetchInbox(phone)
        setPollNote(`Checked inbox ${new Date().toLocaleTimeString('en-IN', { hour12: false })}`)
        const c = calls.find((x) => !handled.current.has(`${x.night}#${x.kind}`))
        if (c && !stop) ring(c.kind, `${c.night}#${c.kind}`)
      } catch (e) { setPollNote(`Inbox unreachable: ${(e as Error).message}`) }
    }
    void tick()
    const t = setInterval(tick, 5000)
    return () => { stop = true; clearInterval(t) }
  }, [valid, phone, ring])
  // physical keyboard
  useEffect(() => {
    const h = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement)?.closest('input, textarea, button')) return
      if (/^[0-9*#]$/.test(e.key)) press(e.key)
    }
    window.addEventListener('keydown', h); return () => window.removeEventListener('keydown', h)
  }, [press])
  useEffect(() => () => { stopSpeech() }, [])

  const simulate = (k: RingKind) => {
    if (!valid) { addLog('system', 'Enter a valid 10-digit mobile number first'); return }
    if (phase !== 'idle') return
    ring(k, `sim#${k}#${Date.now()}`)
  }
  const cap = caption ? promptText(caption) : null
  const clock = `${String(Math.floor(secs / 60)).padStart(2, '0')}:${String(secs % 60).padStart(2, '0')}`
  const pinShown = flow && flow.step === 'pin' ? flow.digits.padEnd(6, '_').split('').join(' ') : null

  return (
    <div className="phone-page">
      <header className="top slim">
        <div className="brand"><span className="mark" aria-hidden="true">पा</span><div><h1>Paala phone simulator</h1><p>A basic keypad phone that runs the same flows as the real phone line</p></div></div>
        <div className="top-right"><a className="btn" href="/">Back to dashboard</a></div>
      </header>

      <main className="phone-grid">
        <section className="phone-col" aria-label="Phone">
          <div className="handset">
            <div className="speaker" aria-hidden="true" />
            <div className={`lcd ${phase === 'ringing' ? 'ringing' : ''}`} role="status" aria-live="polite">
              <div className="lcd-bar"><span>{phase === 'incall' ? KIND_LABEL[kind] : phase === 'ringing' ? 'Incoming' : 'Paala'}</span><span>{phase === 'incall' ? clock : ''}</span></div>
              <div className="lcd-body">
                {phase === 'idle' && <><p className="big">{valid ? `+91 ${phone}` : 'Enter your number'}</p><p>Press the green key to call the Paala sign-up line.</p></>}
                {phase === 'ringing' && <><p className="big blink">{ringKind === 'alert' ? 'पाला चेतावनी' : 'पाला सेवा'}</p><p>Paala is calling</p><p>Green: answer. Red: decline.</p></>}
                {phase === 'incall' && (
                  <>
                    {pinShown && <p className="big pin">{pinShown}</p>}
                    {flow?.step === 'crop' && <p className="big">PIN {flow.pincode}</p>}
                    {cap && <p className="cap" lang="hi">{cap.hi}</p>}
                  </>
                )}
              </div>
              <div className="lcd-soft"><span>{phase === 'incall' ? 'End' : phase === 'ringing' ? 'Answer' : 'Call'}</span><span>{phase === 'ringing' ? 'Decline' : ''}</span></div>
            </div>
            <div className="call-keys">
              <button className="ck green" onClick={green} disabled={phase === 'incall'} aria-label="Call or answer">&#9742;</button>
              <button className="ck red" onClick={red} disabled={phase === 'idle'} aria-label="End call or decline">&#9742;</button>
            </div>
            <div className="keypad" role="group" aria-label="Keypad">
              {KEYS.map(([k, sub]) => (
                <button key={k} onClick={() => press(k)} disabled={phase !== 'incall'} aria-label={`Key ${k}`}><b>{k}</b><small>{sub}</small></button>
              ))}
            </div>
          </div>
          <p className="voice-note" role="note">
            {voice === 'browser' ? 'Voice: browser voice (Polly audio not generated yet).' : voice === 'polly' ? 'Voice: Amazon Polly (Kajal, Hindi).' : 'Prompts play as audio, and show as captions on the screen.'}
          </p>
        </section>

        <section className="side">
          <div className="panel">
            <h2>Your phone number</h2>
            <label className="field">
              <span>Mobile number (10 digits, Indian)</span>
              <input inputMode="numeric" autoComplete="off" placeholder="98765 43210" value={phoneRaw} onChange={(e) => setPhoneRaw(e.target.value)} aria-invalid={phoneRaw !== '' && !valid} />
            </label>
            <p className={`hint ${phoneRaw && !valid ? 'bad' : ''}`}>{phoneRaw && !valid ? 'Enter 10 digits starting with 6, 7, 8 or 9.' : HAS_API ? 'Sent only to the Paala API, stored as a one-way ID.' : 'Not sent anywhere in offline mode.'}</p>
            <p className={`mode ${HAS_API ? 'on' : 'off'}`}>{HAS_API ? <>Connected to the Paala API. {pollNote || 'Checking the inbox every 5 seconds once a number is entered.'}</> : <>Offline mode: no API set, so sign-ups and answers stay in this browser tab&rsquo;s memory.</>}</p>
          </div>
          <div className="panel">
            <h2>Demo controls</h2>
            <div className="btn-row">
              <button className="btn solid" onClick={() => simulate('alert')} disabled={phase !== 'idle'}>Simulate tonight&rsquo;s alert</button>
              <button className="btn" onClick={() => simulate('feedback')} disabled={phase !== 'idle'}>Simulate tomorrow&rsquo;s morning call</button>
            </div>
            <p className="hint">Dial the Paala number (green key) to sign up. On a feedback call, press 1 if you saw frost, 2 if not. Keyboard digits work too.</p>
          </div>
          <div className="panel">
            <h2>Call log</h2>
            <ol className="log" aria-live="polite">
              {log.length === 0 && <li className="empty">Nothing yet. Enter a number, then press the green key.</li>}
              {log.map((l) => (
                <li key={l.id} className={l.who}>
                  {l.who === 'paala' && <span className="who">Paala</span>}
                  {l.who === 'you' && <span className="who">You</span>}
                  <span>{l.hi && <span lang="hi" className="hi">{l.hi}</span>}{l.text}</span>
                </li>
              ))}
            </ol>
          </div>
        </section>
      </main>
    </div>
  )
}
