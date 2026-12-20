import json, math, struct, wave, subprocess, os, re, sys
os.chdir(os.path.dirname(os.path.abspath(__file__)))
tl = json.load(open('cache/timeline.json', encoding='utf8')); total = tl['total']
# ring tone, synthesised: two 4-note bursts (880/660 Hz), soft envelope
sr = 48000; n = int(1.8 * sr); buf = [0.0] * n
for burst in (0.0, 0.9):
    for k, f in enumerate((880, 660, 880, 660)):
        t0 = burst + k * 0.2; L = int(0.17 * sr)
        for i in range(L):
            idx = int(t0 * sr) + i
            if idx >= n: break
            env = math.sin(math.pi * i / L) ** 2
            buf[idx] += 0.5 * env * (math.sin(2 * math.pi * f * i / sr) + .25 * math.sin(2 * math.pi * 2 * f * i / sr))
with wave.open('cache/ring.wav', 'w') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(b''.join(struct.pack('<h', int(max(-1, min(1, x * .6)) * 32767)) for x in buf))
cues = sorted(tl['audio'], key=lambda a: a['s'])
prev = 0
for a in cues:  # voices never overlap
    dur = a['out'] - a['in']
    if 'ring' not in a['file'] and a['s'] < prev - 0.01: print('OVERLAP', a['file'], a['s'], prev)
    if 'ring' not in a['file']: prev = a['s'] + dur
inputs = []; parts = []
for i, a in enumerate(cues):
    inputs += ['-i', a['file']]; dur = a['out'] - a['in']; fade = a.get('fade', .03)
    d = int(a['s'] * 1000)
    parts.append(f"[{i}:a]atrim=start={a['in']}:end={a['out']},asetpts=PTS-STARTPTS,aresample={sr},aformat=channel_layouts=mono,volume={a.get('gain',0)}dB,afade=t=in:d={fade},afade=t=out:st={max(0,dur-fade):.3f}:d={fade},adelay={d}|{d}[a{i}]")
mix = ''.join(f'[a{i}]' for i in range(len(cues))) + f"amix=inputs={len(cues)}:normalize=0:duration=longest,apad=whole_dur={total:.3f},atrim=0:{total:.3f}"
fc = ';'.join(parts) + ';' + mix + '[m]'
def run(extra, out):
    cmd = ['ffmpeg', '-y', '-v', 'error', *inputs, '-filter_complex', fc.replace('[m]', '[m0];[m0]' + extra + '[m]') if extra else fc, '-map', '[m]', '-ac', '1', '-ar', str(sr), out]
    return subprocess.run(cmd, capture_output=True, text=True)
r = subprocess.run(['ffmpeg', '-y', '-v', 'info', *inputs, '-filter_complex', fc.replace('[m]', '[m0];[m0]loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json[m]'), '-map', '[m]', '-f', 'null', '-'], capture_output=True, text=True)
j = json.loads(re.search(r'\{[^{}]*"input_i"[^{}]*\}', r.stderr, re.S).group(0))
ln = f"loudnorm=I=-16:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true"
r = run(ln, 'cache/audio.wav'); print(r.stderr[-500:] or 'audio ok', j['input_i'])
# SRT
def ts(t): h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60; return f'{h:02d}:{m:02d}:{int(s):02d},{int(round((s - int(s)) * 1000)):03d}'
os.makedirs('out', exist_ok=True)
with open('out/paala-demo.srt', 'w', encoding='utf8') as f:
    for i, c in enumerate(sorted(tl['caps'], key=lambda c: c['s']), 1):
        txt = (c['hi'] + '\n' if c.get('hi') else '') + (c.get('en') or '')
        f.write(f"{i}\n{ts(c['s'])} --> {ts(c['e'])}\n{txt}\n\n")
