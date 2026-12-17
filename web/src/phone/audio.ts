import { promptText, type PromptId } from './flow'

const exists = new Map<PromptId, Promise<boolean>>()
function hasMp3(id: PromptId): Promise<boolean> {
  if (!exists.has(id)) {
    exists.set(id, fetch(`${import.meta.env.BASE_URL}audio/${id}.mp3`, { method: 'HEAD' })
      .then((r) => r.ok && (r.headers.get('content-type') ?? '').includes('audio')).catch(() => false))
  }
  return exists.get(id)!
}

export type Voice = 'polly' | 'browser'
let current: { stop: () => void } | null = null
export function stopSpeech() { current?.stop(); current = null }

/** Plays one prompt; resolves when done or stopped. Reports which voice was used. */
export async function playPrompt(id: PromptId, onVoice: (v: Voice) => void): Promise<void> {
  stopSpeech()
  const polly = await hasMp3(id)
  return new Promise<void>((resolve) => {
    let done = false
    const end = () => { if (!done) { done = true; current = null; resolve() } }
    if (polly) {
      onVoice('polly')
      const a = new Audio(`${import.meta.env.BASE_URL}audio/${id}.mp3`)
      current = { stop: () => { a.pause(); end() } }
      a.onended = end; a.onerror = end
      a.play().catch(end)
      return
    }
    onVoice('browser')
    const synth = window.speechSynthesis
    if (!synth) { setTimeout(end, 1500); return }
    synth.cancel()
    const u = new SpeechSynthesisUtterance(promptText(id).hi)
    u.lang = 'hi-IN'
    const hi = synth.getVoices().find((v) => v.lang.toLowerCase().startsWith('hi'))
    if (hi) u.voice = hi
    current = { stop: () => { synth.cancel(); end() } }
    u.onend = end; u.onerror = end
    synth.speak(u)
    setTimeout(end, 40000) // safety: some browsers never fire onend
  })
}

let ctx: AudioContext | null = null
/** Short two-tone ring burst. */
export function ringBurst() {
  try {
    ctx ??= new AudioContext()
    const t = ctx.currentTime
    for (const [off, f] of [[0, 880], [0.25, 660], [0.5, 880], [0.75, 660]] as const) {
      const o = ctx.createOscillator(), g = ctx.createGain()
      o.frequency.value = f; o.type = 'square'
      g.gain.setValueAtTime(0.0001, t + off); g.gain.exponentialRampToValueAtTime(0.06, t + off + 0.02); g.gain.exponentialRampToValueAtTime(0.0001, t + off + 0.22)
      o.connect(g).connect(ctx.destination); o.start(t + off); o.stop(t + off + 0.24)
    }
  } catch { /* audio not available */ }
}
