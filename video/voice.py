"""Cut the author's recording (cache/voice/raw.wav, one take) into the narration clips in cache/nar.
Shortens pauses, evens the level, speeds up without changing pitch, and times the captions from whisper words.
  uv run --with faster-whisper python voice.py [tempo]"""
import difflib, json, re, subprocess, sys, wave, numpy as np
TEMPO = float(sys.argv[1]) if len(sys.argv) > 1 else 1.17
SR, PAUSE, LUFS = 48000, .24, -24          # longest pause kept (s); level of the Hindi prompts
# key: (start, end in the recording, the words as spoken)
CUT = {
 'n1a': (1.45, 11.35, 'On a clear winter night in north-west India, the ground can freeze while the air still reads a few degrees above zero. Farmers call it paala.'),
 'n1b': (11.88, 18.6, 'In January 2023, farmers in Punjab reported thirty to forty per cent damage in some potato fields.'),
 'n1c': (19.72, 29.05, 'They already know the fix: light irrigation that evening. What is missing is a warning, for their own village, on the phone that they already have.'),
 'n2': (30.02, 36.35, 'This is Paala. A frost warning that arrives as a phone call. No app. No internet.'),
 'n3a': (39.67, 50.3, 'This is the live system on AWS. Phone calling through Amazon Connect is blocked on our student account, so this keypad phone in the browser runs the same call flow.'),
 'n3b': (51.27, 55.0, 'The farmer calls, types a PIN code, and picks a crop.'),
 'n4a': (56.67, 69.2, 'To show a cold night, we replay the real forecast from the thirteenth of January 2026. Step Functions scores twenty-eight PIN codes, picks the farmers at risk, and the phone rings.'),
 'n5': (69.97, 75.7, 'Next morning, one question: did you see frost? Press one for yes, two for no.'),
 'n6a': (77.42, 86.95, 'The answer reaches the dashboard straight away. Every farmer is a weather station. The farmers here are simulated, but the weather used is real.'),
 'n6b': (89.32, 96.95, 'On the eleventh of January, the model called two hundred and seventy-three farmers, and most answered: no frost.'),
 'n6d': (97.8, 101.15, 'Those answers lowered the forecast in their villages.'),
 'n6c': (102.57, 109.17, 'Two nights later, it called one hundred and six, and eighty-two of the ninety-three answers said yes, frost.'),
 'nImp': (109.67, 130.8, 'Take PIN code three three five, seven one one, on that night. The air forecast stayed above freezing, at two point seven degrees Celsius. From that forecast, Paala put the frost risk at thirty-nine per cent, and rang. The weather record later marked it a frost-risk night. That is an evening to act.'),
 'n7': (131.32, 137.2, 'And tonight? It is mild, so Paala calls nobody. That is the point.'),
 'n8a': (139.35, 147.25, 'EventBridge starts the run at five thirty every evening. Step Functions drives nine small Lambda functions.'),
 'n8b': (148.27, 156.7, 'DynamoDB makes sure nobody is called twice for the same night. Polly speaks fixed Hindi prompts, never generated text.'),
 'n8c': (158.22, 162.05, 'One CDK deploy, and nothing sits running between calls.'),
 'n9a': (163.97, 172.25, 'Does it work? Over nine winters, the model alone only ties a simple temperature rule. What helps is the feedback.'),
 'n9b': (173.92, 181.05, 'Tested on eight real weather stations, learning from local answers cut the forecast error by fourteen per cent.'),
 'n10': (182.15, 189.15, 'About two calls per farmer, per season. Paala. One call, only when it matters.'),
}
def ff(args, x=None): return subprocess.run(['ffmpeg', '-y', '-v', 'error', *args], input=x, stdout=subprocess.PIPE, check=True).stdout
def save(p, x):
    with wave.open(p, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())
def squeeze(x):
    """Cut every pause longer than PAUSE down to PAUSE, with short fades at the joins."""
    n = SR // 100; r = np.sqrt((x[:len(x) // n * n].reshape(-1, n) ** 2).mean(1)); on = r > 10 ** (-37 / 20)
    run = np.convolve(on, np.ones(5), 'same') >= 3; idx = np.flatnonzero(run); out, keep, f = [], int(PAUSE * SR / 2), int(.012 * SR)
    a = max(0, idx[0] * n - int(.06 * SR)); cuts = []
    for p, q in zip(idx, idx[1:]):
        if (q - p) * n > PAUSE * SR: cuts.append((p * n + keep, q * n - keep))
    pieces = []
    for s, e in cuts: pieces.append((a, s)); a = e
    pieces.append((a, min(len(x), idx[-1] * n + int(.14 * SR))))
    for s, e in pieces:
        y = x[s:e].copy(); y[:f] *= np.linspace(0, 1, f); y[-f:] *= np.linspace(1, 0, f); out.append(y)
    return np.concatenate(out)
norm = lambda w: re.sub(r'[^a-z0-9]', '', w.lower())
from faster_whisper import WhisperModel
m = WhisperModel('small.en', compute_type='int8')
w = wave.open('cache/voice/raw.wav'); raw = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(float) / 32768
D = json.load(open('cache/nar/durations.json', encoding='utf8')); tot = 0
for key, (a, b, text) in CUT.items():
    save('cache/voice/t.wav', squeeze(raw[int(a * SR):int(b * SR)]))
    chain = f'highpass=f=75,adeclick,acompressor=threshold=-22dB:ratio=2.5:attack=8:release=140,deesser=i=0.2,rubberband=tempo={TEMPO}'
    log = subprocess.run(['ffmpeg', '-hide_banner', '-i', 'cache/voice/t.wav', '-af', chain + ',ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    gain = LUFS - float(re.findall(r'I:\s+(-[\d.]+) LUFS', log)[-1])
    ff(['-i', 'cache/voice/t.wav', '-af', f'{chain},volume={gain:.2f}dB,alimiter=limit=0.5:level=false', '-ar', str(SR), '-ac', '1', '-b:a', '160k', f'cache/nar/{key}.mp3'])
    x = np.frombuffer(ff(['-i', f'cache/nar/{key}.mp3', '-ac', '1', '-ar', '16000', '-f', 's16le', '-']), np.int16).astype(np.float32) / 32768
    dur = len(x) / 16000; hw = [q for s in m.transcribe(x, language='en', word_timestamps=True)[0] for q in s.words]
    words = text.split(); st = [None] * len(words) + [dur]
    for bl in difflib.SequenceMatcher(None, [norm(q) for q in words], [norm(q.word) for q in hw], autojunk=False).get_matching_blocks():
        for k in range(bl.size): st[bl.a + k] = float(hw[bl.b + k].start)
    hit = sum(s is not None for s in st) - 1; st[0] = 0.; i = 0
    while i < len(words):
        j = next(k for k in range(i + 1, len(st)) if st[k] is not None); c = [len(q) + 1 for q in words[i:j]]
        for k in range(i + 1, j): st[k] = st[i] + (st[j] - st[i]) * sum(c[:k - i]) / sum(c)
        i = j
    D[key] = {'text': text, 'dur': round(dur, 3), 'starts': [round(float(s), 2) for s in np.maximum.accumulate(st[:-1])]}
    tot += dur; print(key, f'{b - a:.1f}s -> {dur:.2f}s', f'{len(words) / dur * 60:.0f} wpm', f'gain {gain:+.1f}', f'{hit}/{len(words)}', '|', ' '.join(q.word.strip() for q in hw), flush=True)
json.dump(D, open('cache/nar/durations.json', 'w', encoding='utf8'), indent=1); print('voice total', round(tot, 1))
