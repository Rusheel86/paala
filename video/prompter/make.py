"""Teleprompter for a human voice-over: same script, natural pace, current word highlighted. Silent on purpose."""
import json, subprocess
from PIL import Image, ImageDraw, ImageFont
SLOW, GAP, LEAD, FPS, W, H = 1.18, 2.2, 6.0, 30, 1920, 1080
BG, INK, DONE, NOW, ICE, SAND = '#0B1E3A', '#FFFFFF', '#6E86A3', '#FFC24A', '#B4D3E2', '#C7BBA3'
F = lambda s, w='SemiBold': ImageFont.truetype(f'fonts/Mukta-{w}.ttf', s)
L = json.load(open('cache/prompter/words.json', encoding='utf8')); t = LEAD
for l in L:
    s0 = l['s']; l['t'] = t; l['w'] = [{'w': x['w'], 't': t + (x['s'] - s0) * SLOW} for x in l['words']]
    l['end'] = t + (l['e'] - s0) * SLOW; t = l['end'] + GAP
TOTAL = t + 1.5
def layout(l):
    size = 84
    while True:
        f = F(size, 'Bold'); sp = f.getlength(' '); x, y, lh, pos = 0, 0, int(size * 1.42), []
        for w in l['w']:
            wl = f.getlength(w['w'])
            if x + wl > 1640: x, y = 0, y + lh
            pos.append((x, y, wl)); x += wl + sp
        if y + lh <= 600: return f, size, lh, pos, y + lh
        size -= 4
for i, l in enumerate(L):
    l['lay'] = layout(l); p = f"cache/prompter/{l['key']}.jpg"
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str((l['s'] + l['e']) / 2), '-i', 'out/paala-demo.mp4', '-frames:v', '1', '-vf', 'scale=320:-1', p], check=True); l['im'] = Image.open(p).convert('RGB')
def page(i, now):
    """now = index of the current word, -1 before the line starts, len when finished"""
    l = L[i]; im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im); f, size, lh, pos, h = l['lay']
    d.text((140, 56), f'Line {i + 1} of {len(L)}', font=F(38), fill=ICE); d.text((140, 108), 'On screen while you say this:', font=F(30, 'Regular'), fill=DONE, anchor='la')
    im.paste(l['im'], (W - 140 - 320, 40)); y0 = 250 + (600 - h) // 2
    for k, (w, (x, y, wl)) in enumerate(zip(l['w'], pos)):
        x += 140; y += y0
        if k == now: d.rounded_rectangle((x - 14, y + size * .14, x + wl + 14, y + size * 1.42), 14, fill=NOW)
        d.text((x, y), w['w'], font=f, fill=BG if k == now else DONE if k < now else INK)
    if i + 1 < len(L):
        n = ' '.join(w['w'] for w in L[i + 1]['w']); nf = F(34, 'Regular')
        while nf.getlength('Next:  ' + n) > 1640: n = n.rsplit(' ', 1)[0].rstrip('.') + '…' if not n.endswith('…') else n[:-1].rsplit(' ', 1)[0] + '…'
        d.text((140, 930), 'Next:  ' + n, font=nf, fill=DONE)
    return im
def intro():
    im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im); d.text((140, 170), 'Paala voice-over', font=F(96, 'Bold'), fill=INK)
    for k, s in enumerate(['Start recording now. Say each word as it lights up.', 'Made a mistake? Pause, and say the whole line again. I will use the last take.', 'Say:  Paala = PAA-laa     CDK = C, D, K     PIN = pin']): d.text((140, 350 + k * 84), s, font=F(46, 'Medium'), fill=ICE if k < 2 else SAND)
    return im
def outro():
    im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im); d.text((140, 400), 'Done. Stop recording.', font=F(96, 'Bold'), fill=INK); d.text((140, 560), 'Send me the MP3.', font=F(50, 'Medium'), fill=ICE); return im
ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'fast', '-crf', '20', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', 'out/teleprompter.mp4'], stdin=subprocess.PIPE)
cache = (None, None)
for n in range(int(TOTAL * FPS)):
    t = n / FPS; i = next((k for k, l in enumerate(L) if t < l['end'] + .45), None)
    if i is None: key = 'outro'
    elif i == 0 and t < LEAD - 3: key = 'intro'
    else:
        l = L[i]; now = -1 if t < l['t'] - .12 else len(l['w']) if t >= l['end'] else max(k for k, w in enumerate(l['w']) if t >= w['t'] - .12); key = (i, now)
    if cache[0] != key: cache = (key, outro() if key == 'outro' else intro() if key == 'intro' else page(*key))
    im = cache[1]
    if isinstance(key, tuple) and key[1] == -1:             # get-ready bar, shrinks to zero as the line starts
        im = im.copy(); d = ImageDraw.Draw(im); left = L[key[0]]['t'] - t; span = 3 if key[0] == 0 else GAP - .45
        d.text((140, 190), 'Get ready', font=F(40), fill=NOW); d.rounded_rectangle((330, 208, 330 + max(8, 700 * min(1, left / span)), 224), 8, fill=NOW)
    d = ImageDraw.Draw(im if im is not cache[1] else (im := im.copy())); d.rectangle((0, H - 10, int(W * t / TOTAL), H), fill='#1F5784')
    ff.stdin.write(im.tobytes())
ff.stdin.close(); assert ff.wait() == 0
words = sum(len(l['w']) for l in L); sp = sum(l['end'] - l['t'] for l in L); print('total', round(TOTAL, 1), 's; words', words, 'avg wpm', round(words / sp * 60), 'fastest', max((round(len(l['w']) / (l['end'] - l['t']) * 60), l['key']) for l in L))
