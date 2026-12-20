import json, datetime as dt, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
h = json.load(open('cache/sf_nightly_raw.json'))['events']
P = lambda s: dt.datetime.fromisoformat(s).timestamp(); t0 = P(h[0]['timestamp']); st = {}; order = []
for e in h:
    d = e.get('stateEnteredEventDetails') or e.get('stateExitedEventDetails')
    if e['type'].endswith('StateEntered') and d['name'] not in st: st[d['name']] = {'s': P(e['timestamp']) - t0}; order.append(d['name'])
    if e['type'].endswith('StateExited'): st[d['name']]['e'] = P(e['timestamp']) - t0
    if e['type'] == 'MapStateExited': st['CallEach']['e'] = P(e['timestamp']) - t0
    if e['type'] == 'ExecutionSucceeded': tot = P(e['timestamp']) - t0
json.dump({'states': [{'name': n, **st[n]} for n in order], 'total': tot, 'iterations': sum(1 for e in h if e['type'] == 'MapIterationStarted')}, open('cache/sf_summary.json', 'w'), indent=1)
