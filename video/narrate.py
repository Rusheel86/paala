import json, subprocess, sys, os, re, boto3
os.chdir(os.path.dirname(os.path.abspath(__file__)))
nums = json.load(open('cache/nums.json')) if os.path.exists('cache/nums.json') else {}
rate = os.environ.get('RATE', '106%')
PH = '<phoneme alphabet="ipa" ph="ˈpɑːlɑː">Paala</phoneme>'
pol = boto3.Session(profile_name='paala', region_name='ap-southeast-2').client('polly')
os.makedirs('cache/nar', exist_ok=True)
out = {}
for k, t in json.load(open('narration.json')).items():
    for a, b in nums.items(): t = t.replace('{' + a + '}', str(b))
    if '{' in t: print('skip (numbers pending)', k); continue
    ssml = '<speak><prosody rate="%s">%s</prosody></speak>' % (rate, t.replace('<P/>', PH).replace('<p/>', PH.replace('>Paala<', '>paala<')))
    r = pol.synthesize_speech(Text=ssml, TextType='ssml', VoiceId='Kajal', Engine='neural', LanguageCode='en-IN', OutputFormat='mp3', SampleRate='24000')
    f = f'cache/nar/{k}.mp3'; open(f, 'wb').write(r['AudioStream'].read())
    d = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]))
    out[k] = {'text': t.replace('<P/>', 'Paala').replace('<p/>', 'paala'), 'dur': d}; print(k, round(d, 2))
json.dump(out, open('cache/nar/durations.json', 'w'), indent=1)
