#!/usr/bin/env python3
"""Music Digest: build the first-pass track (format.md) from a chart written per bar.

Usage: {python} make_track.py <chart.json> <out track.json> [--bars bars.json]

chart.json (write it in {work}; bar numbers start at 1):
  {"title": "LOVE 2000", "artist": "...", "slug": "artist-title",
   "bpm": 170, "beatsPerBar": 4, "barStart": 0.247, "duration": 263.5,   (duration may come from --bars)
   "key": "Db major", "keys": [{"bar": 1, "key": "Db major"}],           (keys optional: one key)
   "short": {"21": 2},                                                   (optional: bars with another beat count)
   "sections": [{"name": "Intro", "from": 1, "to": 16}, ...],
   "chart": ["Db", "Db Gb", "%", "-", "Bbm7 Eb7?", "G/A=V11", ...],     (one string per bar)
   "stems": ["vocals", "drums", "bass", "guitar", "piano", "other"],     (optional, default all six)
   "note": "sources, how chords were found, copy-to-repeats rule", "stemsFrom": "..."}
One chart string per bar: chords split the bar evenly ("Db Gb" = two beats each in 4/4); "-" holds the chord
before (a whole bar, or one slot: "Db - Gb -"); "%" repeats the bar before; "N.C." = no chord; a trailing "?"
marks the chord conf "low"; "=<numeral>" overrides the Roman numeral (otherwise romans.py writes it from the key).
Bars after the chart hold the last chord. Before barStart the track gets an N.C.; rows start every 4 bars.
--bars takes duration, env and envRate from bar_report.py's bars.json.
Prints a summary; the track still needs cards.py (option cards) and measure_voicings.py.
"""
import argparse, json, os, sys
from datetime import datetime, timezone
for _s in (sys.stdout, sys.stderr): _s.reconfigure(encoding='utf-8', errors='replace')  # Japanese names on Windows
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from romans import roman  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('chart'); ap.add_argument('out'); ap.add_argument('--bars')
a = ap.parse_args()
C = json.load(open(a.chart, encoding='utf-8-sig'))
B = json.load(open(a.bars, encoding='utf-8')) if a.bars else {}

bpm, bpb, start = float(C['bpm']), int(C.get('beatsPerBar', 4)), float(C['barStart'])
dur = float(C.get('duration') or B.get('duration') or 0)
if dur <= 0:
    sys.exit('make_track: no duration (give "duration" in the chart or --bars bars.json)')
beat = 60 / bpm
short = {int(k): int(v) for k, v in C.get('short', {}).items()}
key0 = C['key']
keys = sorted(C.get('keys') or [{'bar': 1, 'key': key0}], key=lambda k: k['bar'])

# bar start times
bar_t, t, n = {}, start, 1
while t < dur - 0.01:
    bar_t[n] = t
    t += short.get(n, bpb) * beat
    n += 1
last_bar = n - 1
bt = lambda bar: bar_t.get(bar, start + (bar - 1) * bpb * beat)
key_at = lambda bar: next((k['key'] for k in reversed(keys) if k['bar'] <= bar), key0)

chords, problems = [], []
if start > 0.05:
    chords.append({'t': 0, 'chord': 'N.C.', 'roman': 'N.C.'})
prev_bar = []
for i, text in enumerate(C['chart']):
    bar = i + 1
    if bar > last_bar:
        problems.append(f'chart has {len(C["chart"])} bars, the song only {last_bar}: bar {bar} on dropped'); break
    toks = prev_bar if text.strip() == '%' else text.split()
    prev_bar = toks
    nb = short.get(bar, bpb)
    for j, tok in enumerate(toks):
        if tok == '-':
            continue
        sym, _, rom = tok.partition('=')
        low = sym.endswith('?')
        sym = sym.rstrip('?')
        c = {'t': round(bt(bar) + j * nb * beat / len(toks), 3), 'chord': sym,
             'roman': rom or roman(sym, key_at(bar))}
        if c['roman'] == '?':
            problems.append(f'bar {bar}: cannot read {sym!r}')
        if low:
            c['conf'] = 'low'
        if c['t'] < dur:
            chords.append(c)

def bars_to_time(b0, b1):
    return round(bt(b0), 3), round(min(dur, bt(b1 + 1) if b1 + 1 in bar_t else dur), 3)

sections = []
for s in C.get('sections', []):
    s0, s1 = bars_to_time(int(s['from']), int(s['to']))
    sections.append({'name': s['name'], 'start': s0, 'end': s1})
rows, nxt = [0], 1
for idx, c in enumerate(chords):
    while nxt <= last_bar and c['t'] >= bt(nxt) - 0.01:
        if not rows or rows[-1] != idx:
            rows.append(idx)
        nxt += 4
kinds = C.get('stems') or ['vocals', 'drums', 'bass', 'guitar', 'piano', 'other']
slug = C['slug']
T = {'title': C['title'], 'artist': C.get('artist', ''),
     'created': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
     'duration': round(dur, 3), 'bpm': bpm, 'beatsPerBar': bpb, 'barStart': round(start, 3), 'key': key0,
     'keys': [{'t': round(bt(k['bar']), 3) if k['bar'] > 1 else 0, 'key': k['key']} for k in keys],
     'sections': sections, 'chords': chords,
     'stems': [{'id': f'{slug}-{k}', 'kind': k, 'name': k.title(), 'offset': 0} for k in kinds],
     'rowBreaks': rows, 'note': C.get('note', '')}
if C.get('stemsFrom'):
    T['stemsFrom'] = C['stemsFrom']
if B.get('env'):
    T['env'], T['envRate'] = B['env'], B.get('envRate', 10)
json.dump(T, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f'track: {len(chords)} chords, {last_bar} bars, {len(sections)} sections, '
      f'{sum(1 for c in chords if c.get("conf"))} marked low -> {a.out}')
for p in problems:
    print('PROBLEM ' + p)
sys.exit(1 if problems else 0)
