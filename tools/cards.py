#!/usr/bin/env python3
"""Music Digest: put option cards on a first-pass track by the card rule (guide 5, Phase 1 step 6).

Usage: {python} cards.py <track.json> <stems dir> <stem offset> [--also 12,40] [--max 3] [--write]

Which chords are looked at:
  - every chord of the FIRST instance of each section (names without their number: C1, C2 -> C);
    when the second half of that instance repeats the first half's chart, only the first half;
    a riff or phrase repeat inside it (the same chord 1, 2, 4 or 8 bars after the same chord, at the same place
    in the bar) gets no card and takes the earlier chord's pick (printed as "repeats");
  - in later instances, only where the chart differs from the first instance at the same place;
  - every chord marked conf "low", the song's last chord, and the chord indices given with --also;
  - never an N.C. (a break the sources agree on gets no card; mark it "?" in the chart to card it).
A chord gets a card when it is conf "low", or when a measured candidate passes the filters and beats the
chart chord's score by more than +0.03; an extension or a different 7th of the chart chord (C -> Cmaj7,
Cadd9, C6, Csus4; C7 <-> Cmaj7; not a major/minor swap, which is a real change) needs more than
max(+0.10, this song's median gain for the same change + 0.05) AND each added note in the span's 3 strongest
pitch classes: distorted guitar adds a 7th to every major chord, so the song's own baseline is the yardstick.
Filters (a candidate must pass all): the same bass as the chart chord (its slash bass, else its root,
compared with the candidate's sounding bass from chord_options.py); not a diminished triad; at most one note
outside the key (minor keys: natural minor + leading tone); a root in the key or a common borrowed root
(major: bII, bIII, bVI, bVII; minor: bII, IV, V); a half-diminished 7th only on vii, #iv (minor: ii).
A card = the chart chord first + the best 1-2 candidates (--max 3 in all), each with its Roman numeral.
Without --write it only prints the proposal; with --write it saves the options into the track.
"""
import argparse, json, os, re, subprocess, sys
for _s in (sys.stdout, sys.stderr): _s.reconfigure(encoding='utf-8', errors='replace')  # Japanese names on Windows
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from romans import roman, key_scale, key_of, split, pc  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('track'); ap.add_argument('stems'); ap.add_argument('offset')
ap.add_argument('--also', default=''); ap.add_argument('--max', type=int, default=3); ap.add_argument('--write', action='store_true')
a = ap.parse_args()
T = json.load(open(a.track, encoding='utf-8-sig'))
ch = T['chords']
NC = lambda c: c['chord'].upper() in ('N.C.', 'NC')
bar_len = T['beatsPerBar'] * 60 / T['bpm']
bar_of = lambda t: int((t - T['barStart'] + 0.01) / bar_len) + 1  # chord times are rounded to ms: allow 10 ms before the bar line


def key_at(t):
    k = T['key']
    for x in T.get('keys', []):
        if x['t'] <= t + 0.01:
            k = x['key']
    return k


def chords_in(s):
    return [i for i, c in enumerate(ch) if s['start'] - 0.01 <= c['t'] < s['end'] - 0.01]


def beats(dt):
    """Seconds -> beats on the eighth-note grid. Whole beats split pushed chords: round() sends 2.49 and 2.51
    (the same 'and of 2' a few ms apart) to 2 and 3, so equal riffs looked different."""
    return round(dt * T['bpm'] / 60 * 2) / 2


def pattern(s, idx):
    """(beat offset from the section start, symbol) per chord, to compare instances."""
    return [(beats(ch[i]['t'] - s['start']), ch[i]['chord']) for i in idx]


def repeat_of(i, idx):
    """The earlier chord in the same section that chord i repeats (same symbol, 1/2/4/8 bars before), or None."""
    for j in idx:
        if j >= i or ch[j]['chord'] != ch[i]['chord']:
            continue
        k = (ch[i]['t'] - ch[j]['t']) / bar_len
        if round(k) in (1, 2, 4, 8) and abs(k - round(k)) < 0.02:
            return repeats.get(j, j)
    return None


# 1. which chords to look at
look, why, repeats = set(), {}, {}
first = {}
for s in sorted(T.get('sections', []), key=lambda s: s['start']):
    base = re.sub(r'[\s\d]+$', '', s['name']) or s['name']
    idx = chords_in(s)
    if base not in first:
        first[base] = (s, idx)
        half = (s['end'] - s['start']) / 2
        p = pattern(s, idx)
        a1 = [x for x in p if x[0] * 60 / T['bpm'] < half - 0.01]
        a2 = [(o - beats(half), c) for o, c in p if o * 60 / T['bpm'] >= half - 0.01]
        use = [i for i in idx if ch[i]['t'] < s['start'] + half - 0.01] if a1 and a1 == a2 else idx
        for i in use:
            src = repeat_of(i, idx)
            if src is None:
                look.add(i); why.setdefault(i, f'first {base}')
            else:
                repeats[i] = src
    else:
        s0, idx0 = first[base]
        p0 = set(pattern(s0, idx0))
        for i, x in zip(idx, pattern(s, idx)):
            if x not in p0:
                look.add(i); why.setdefault(i, f'{s["name"]} differs from the first {base}')
for i, c in enumerate(ch):
    if c.get('conf') == 'low':
        look.add(i); why[i] = 'marked low'
last = max((i for i, c in enumerate(ch) if not NC(c)), default=None)
if last is not None:
    look.add(last); why.setdefault(last, 'last chord')
for x in filter(None, a.also.split(',')):
    look.add(int(x)); why.setdefault(int(x), 'asked (--also)')
look = sorted(i for i in look if not NC(ch[i]) or ch[i].get('conf') == 'low')
repeats = {i: j for i, j in repeats.items() if i not in look}   # forced ones (low, last, --also) keep their card
if not look:
    sys.exit('cards: nothing to look at (no sections?)')

# 2. measure them all in one run
env = dict(os.environ, PYTHONUTF8='1')
out = subprocess.run([sys.executable, os.path.join(HERE, 'chord_options.py'), a.track, a.stems, a.offset]
                     + [str(i) for i in look] + ['--top', '60'], capture_output=True, text=True, env=env,
                     encoding='utf-8', errors='replace')
if out.returncode:
    sys.exit('cards: chord_options.py failed\n' + out.stderr[-2000:])
M = json.loads(out.stdout)


def triad_dim(c):
    r = c['root']
    return sorted((p - r) % 12 for p in c['pcs']) == [0, 3, 6]


def change(c, cur):
    """How a same-root candidate differs from the chart chord: (added, removed) intervals above the root,
    or None when it is not a variant (another root, or a major/minor swap such as F -> Fm, a real chord change)."""
    if c['root'] != cur['root']:
        return None
    r = cur['root']
    add = tuple(sorted((p - r) % 12 for p in set(c['pcs']) - set(cur['pcs'])))
    rem = tuple(sorted((p - r) % 12 for p in set(cur['pcs']) - set(c['pcs'])))
    if {3, 4} & set(add) and {3, 4} & set(rem):
        return None
    if not set(add) <= {2, 5, 9, 10, 11} or not set(rem) <= {3, 4, 10, 11}:
        return None
    return add, rem


def half_dim_ok(c, tonic, minor):
    """m7b5 only where it is usual: vii (major), ii (minor), #iv."""
    r = c['root']
    if sorted((p - r) % 12 for p in c['pcs']) != [0, 3, 6, 10]:
        return True
    return (r - tonic) % 12 in ((2, 6, 11) if minor else (11, 6))


# 3. this song's usual gain for each kind of variant (distorted guitar makes every major chord gain a maj7):
#    a variant must beat the chart chord by more than max(0.10, the song's median gain for that change + 0.05)
gains = {}
for i in look:
    m = M[str(i)]
    cur = next((x for x in m['candidates'] if x['is_current']), None)
    for x in m['candidates'] if cur else []:
        v = None if x['is_current'] else change(x, cur)
        if v:
            gains.setdefault(v, []).append(x['score'] - cur['score'])
need = {v: max(0.10, sorted(g)[len(g) // 2] + 0.05) for v, g in gains.items()}

# 4. the rule
cards, nlook = {}, 0
for i in look:
    m = M[str(i)]; c0 = ch[i]
    cur = next((x for x in m['candidates'] if x['is_current']), None)
    if cur is None:
        print(f'{i:4d} bar {bar_of(c0["t"]):3d} {c0["chord"]:9s} cannot read the chart chord; skipped'); continue
    nlook += 1
    sp = split(c0['chord'])
    chart_bass = pc(sp[2]) if sp and sp[2] else cur['root']
    tonic, scale, roots = key_scale(key_at(c0['t']))
    minor = key_of(key_at(c0['t']))[1]
    top3 = {pc(n) for n, _ in m['chroma'][:3]}
    ok = []
    for x in m['candidates']:
        if x['is_current'] or set(x['pcs']) == set(cur['pcs']) and x['bass'] == chart_bass:
            continue
        if x['bass'] != chart_bass or triad_dim(x) or x['root'] not in roots or not half_dim_ok(x, tonic, minor):
            continue
        if sum(1 for p in x['pcs'] if p not in scale) > 1:
            continue
        gain = x['score'] - cur['score']
        v = change(x, cur)
        if v:
            added = set(x['pcs']) - set(cur['pcs'])
            passes = gain > need[v] and added <= top3
        else:
            passes = gain > 0.03
        ok.append((x, passes))
    low = c0.get('conf') == 'low'
    chosen = [x for x, p in ok if p or (low and not change(x, cur))][:a.max - 1]   # unsure: real alternatives
    if chosen and (low or any(p for _, p in ok)):
        k = key_at(c0['t'])
        cards[i] = [{'chord': c0['chord'], 'roman': c0.get('roman') or roman(c0['chord'], k)}] + \
                   [{'chord': x['chord'], 'roman': roman(x['chord'], k)} for x in chosen]
        print(f'{i:4d} bar {bar_of(c0["t"]):3d} {c0["chord"]:9s} {cur["score"]:.3f}  CARD  '
              + ', '.join(f'{x["chord"]} {x["score"]:.3f}' for x in chosen) + f'   ({why[i]})')

print(f'looked at {nlook} chords; {len(cards)} cards')
if repeats:
    print(f'repeats inside a section, no card ({len(repeats)}); each takes the pick of the chord given: '
          + ', '.join(f'{i}<-{j}' for i, j in sorted(repeats.items())))
if a.write:
    for i, o in cards.items():
        ch[i]['options'] = o
    json.dump(T, open(a.track, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'written to {a.track}')
