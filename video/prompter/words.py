"""Word timings for the narration: whisper timestamps anchored to the exact script, gaps interpolated."""
import json, re, difflib, subprocess, numpy as np
from faster_whisper import WhisperModel
tl = json.load(open('cache/timeline.json', encoding='utf8')); D = json.load(open('cache/nar/durations.json', encoding='utf8'))
m = WhisperModel('base.en', compute_type='int8'); norm = lambda w: re.sub(r'[^a-z0-9]', '', w.lower()); out = []
for a in sorted((a for a in tl['audio'] if '/nar/' in a['file']), key=lambda a: a['s']):
    key = re.search(r'nar/(\w+)\.mp3', a['file'])[1]; words = D[key]['text'].split(); dur = D[key]['dur']
    pcm = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', a['file'], '-ac', '1', '-ar', '16000', '-f', 's16le', '-'])
    x = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
    hw = [w for s in m.transcribe(x, language='en', word_timestamps=True, initial_prompt='Paala.')[0] for w in s.words]
    voiced = np.flatnonzero(np.abs(x) > .01) / 16000; t0, t1 = voiced[0], voiced[-1]
    st = [None] * len(words)
    for b in difflib.SequenceMatcher(None, [norm(w) for w in words], [norm(w.word) for w in hw], autojunk=False).get_matching_blocks():
        for k in range(b.size): st[b.a + k] = float(hw[b.b + k].start)
    hit = sum(s is not None for s in st)
    wt = [len(norm(w)) + 1.5 + (5 if w[-1] in '.?:' else 2.5 if w[-1] == ',' else 0) for w in words]
    if st[0] is None or st[0] < t0: st[0] = float(t0)
    st.append(float(t1)); i = 0
    while i < len(words):                       # fill unmatched runs in proportion to word length
        j = next(k for k in range(i + 1, len(st)) if st[k] is not None); tot = sum(wt[i:j])
        for k in range(i + 1, j): st[k] = st[i] + (st[j] - st[i]) * sum(wt[i:k]) / tot
        i = j
    st = np.maximum.accumulate(st)
    print(key, f'{hit}/{len(words)} anchored', round(a['s'], 2), 'dur', round(dur, 2), 'wpm', round(len(words) / (t1 - t0) * 60))
    out.append({'key': key, 's': a['s'] + float(t0), 'e': a['s'] + float(t1), 'words': [{'w': w, 's': a['s'] + float(s)} for w, s in zip(words, st)]})
json.dump(out, open('cache/prompter/words.json', 'w', encoding='utf8'), indent=1)
