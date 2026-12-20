import subprocess, os, glob
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
# contact sheet: one frame every 3 s
fs = sorted(glob.glob('cache/frames/*.jpg')); step = 90
sel = fs[::step]; cols = 6; tw, th = 480, 270; rows = (len(sel) + cols - 1) // cols
sheet = Image.new('RGB', (cols * tw, rows * th), '#0E2A4F')
for i, f in enumerate(sel): sheet.paste(Image.open(f).resize((tw, th)), ((i % cols) * tw, (i // cols) * th))
sheet.save('out/contact.png')
# thumbnail from the impact scene (late frame), with the product line
from PIL import ImageDraw, ImageFont
import json
tl = json.load(open('cache/timeline.json', encoding='utf8')); sc = next(s for s in tl['scenes'] if s['id'] == 'impact')
idx = int((sc['start'] + sc['dur'] - 1.6) * 30)
im = Image.open(f'cache/frames/{idx:05d}.jpg').crop((0, 0, 1920, 904)).resize((1280, 603))
bg = Image.new('RGB', (1280, 720), '#0E2A4F'); bg.paste(im, (0, 0))
d = ImageDraw.Draw(bg); f1 = ImageFont.truetype('fonts/Mukta-Bold.ttf', 50); f2 = ImageFont.truetype('fonts/Mukta-SemiBold.ttf', 34)
d.text((40, 600), 'Paala', font=f1, fill='#FFFFFF'); d.text((205, 618), 'A frost warning that arrives as a phone call', font=f2, fill='#B4D3E2')
bg.save('out/thumbnail.png')
