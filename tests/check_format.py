#!/usr/bin/env python3
"""check_format.py: checks a digest's files against format.md.

    check_format.py <db folder> <slug> [--assets <folder>]

Reads {db}/tracks/<slug>.json, and if they exist {db}/tracks/<slug>/parts/piano.json and
{db}/picks/<slug>.json. With --assets, also checks that every stem's audio file is there.
Prints each problem; exit code 0 means none. ASCII only.
"""
import argparse, json, math, os, re, sys

for _s in (sys.stdout, sys.stderr): _s.reconfigure(encoding='utf-8', errors='replace')

ID = re.compile(r'^[A-Za-z0-9_-]+$')
KINDS = {'vocals', 'drums', 'bass', 'guitar', 'piano', 'other'}
NC = 'N.C.'


def num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def check(db, slug, assets=None):
    """Returns a list of problems (empty = valid)."""
    bad = []
    if not ID.match(slug):
        bad.append(f'slug {slug!r}: only ASCII letters, digits, _ and -')
    path = os.path.join(db, 'tracks', slug + '.json')
    try:
        T = json.load(open(path, encoding='utf-8-sig'))
    except Exception as e:
        return [f'track {path}: cannot read ({e})']

    # required fields
    for k, test, what in (('title', lambda v: isinstance(v, str) and v, 'text'),
                          ('created', lambda v: isinstance(v, str) and v, 'ISO 8601 text'),
                          ('duration', lambda v: num(v) and v > 0, 'a number > 0'),
                          ('bpm', lambda v: num(v) and v > 0, 'a number > 0'),
                          ('beatsPerBar', lambda v: isinstance(v, int) and v > 0, 'a whole number > 0'),
                          ('barStart', num, 'a number'),
                          ('key', lambda v: isinstance(v, str) and v, 'text'),
                          ('chords', lambda v: isinstance(v, list) and v, 'a non-empty list')):
        if k not in T:
            bad.append(f'track: missing {k}')
        elif not test(T[k]):
            bad.append(f'track: {k} must be {what}')
    if bad:
        return bad
    dur = T['duration']
    if not 0 <= T['barStart'] < dur:
        bad.append('track: barStart outside the song')

    # chords and option cards
    chords = T['chords']
    prev = None
    for i, c in enumerate(chords):
        w = f'chord {i}'
        if not isinstance(c, dict) or not num(c.get('t')) or not isinstance(c.get('chord'), str) or not c['chord']:
            bad.append(f'{w}: needs t (number) and chord (text)'); continue
        if not 0 <= c['t'] < dur:
            bad.append(f'{w}: t={c["t"]} outside 0..duration')
        if prev is not None and c['t'] <= prev:
            bad.append(f'{w}: t={c["t"]} not after the chord before ({prev})')
        prev = c['t']
        if 'roman' in c and not isinstance(c['roman'], str):
            bad.append(f'{w}: roman must be text')
        if c['chord'] != NC and not c.get('roman'):
            bad.append(f'{w}: {c["chord"]} has no roman numeral')
        if not c['chord'].isascii():
            bad.append(f'{w}: symbol {c["chord"]!r} must be ASCII (b, #)')
        if 'conf' in c and c['conf'] != 'low':
            bad.append(f'{w}: conf may only be "low"')
        if 'options' in c:
            o = c['options']
            if not isinstance(o, list) or not 2 <= len(o) <= 3:
                bad.append(f'{w}: options must be a list of 2-3'); continue
            for j, x in enumerate(o):
                if not isinstance(x, dict) or not isinstance(x.get('chord'), str) or not isinstance(x.get('roman'), str):
                    bad.append(f'{w} option {j}: needs chord and roman')
                elif x['chord'] == NC:
                    bad.append(f'{w} option {j}: no N.C. in the data (the checker adds it)')
            if isinstance(o[0], dict) and o[0].get('chord') != c['chord']:
                bad.append(f'{w}: the first option must be the current chord ({c["chord"]})')

    # keys, sections
    for i, k in enumerate(T.get('keys', [])):
        if not (isinstance(k, dict) and num(k.get('t')) and isinstance(k.get('key'), str)):
            bad.append(f'keys {i}: needs t and key')
    for i, s in enumerate(T.get('sections', [])):
        if not (isinstance(s, dict) and isinstance(s.get('name'), str) and num(s.get('start')) and num(s.get('end'))):
            bad.append(f'section {i}: needs name, start, end'); continue
        if not 0 <= s['start'] < s['end'] <= dur + 0.01:
            bad.append(f'section {i} ({s["name"]}): start/end outside the song or reversed')

    # stems
    for i, s in enumerate(T.get('stems', [])):
        if not isinstance(s, dict) or not isinstance(s.get('id'), str):
            bad.append(f'stem {i}: needs id'); continue
        if not ID.match(s['id']):
            bad.append(f'stem {i}: id {s["id"]!r} must be ASCII letters, digits, _ and -')
        if s.get('kind') not in KINDS:
            bad.append(f'stem {i}: kind {s.get("kind")!r} not one of {sorted(KINDS)}')
        if not isinstance(s.get('name'), str):
            bad.append(f'stem {i}: needs name')
        if not num(s.get('offset')):
            bad.append(f'stem {i}: offset must be a number')
        if assets and not os.path.exists(os.path.join(assets, slug, s['id'] + '.mp4')):
            bad.append(f'stem {i}: {slug}/{s["id"]}.mp4 missing in assets')

    # optional fields
    rb = T.get('rowBreaks')
    if rb is not None and not (isinstance(rb, list) and all(isinstance(x, int) and 0 <= x < len(chords) for x in rb)):
        bad.append('rowBreaks: must be chord indices')
    if 'env' in T:
        if not (isinstance(T['env'], list) and all(num(x) and 0 <= x <= 100 for x in T['env'])):
            bad.append('env: must be numbers 0-100')
        if not (num(T.get('envRate')) and T['envRate'] > 0):
            bad.append('env: needs envRate > 0')

    # piano part
    pp = os.path.join(db, 'tracks', slug, 'parts', 'piano.json')
    if os.path.exists(pp):
        try:
            V = json.load(open(pp, encoding='utf-8-sig')).get('voicings')
        except Exception as e:
            V = None; bad.append(f'piano part: cannot read ({e})')
        if not isinstance(V, list):
            bad.append('piano part: needs a voicings list')
        else:
            if len(V) != len(chords):
                bad.append(f'piano part: {len(V)} voicings for {len(chords)} chords')
            for i, (v, c) in enumerate(zip(V, chords)):
                w = f'voicing {i}'
                if not isinstance(v, dict) or not num(v.get('t')):
                    bad.append(f'{w}: needs t'); continue
                if abs(v['t'] - round(c['t'], 2)) > 0.006:
                    bad.append(f'{w}: t={v["t"]} does not match chord t={c["t"]}')
                if v.get('chord') != c.get('chord'):
                    bad.append(f'{w}: chord {v.get("chord")!r} differs from the track ({c.get("chord")!r})')
                notes = v.get('v')
                if c.get('chord') == NC:
                    if notes not in (None, []):
                        bad.append(f'{w}: N.C. must have v null')
                elif not (isinstance(notes, list) and notes and all(isinstance(m, int) and 0 <= m <= 127 for m in notes)):
                    bad.append(f'{w}: v must be MIDI notes')
                if 'opts' in v and c.get('options'):   # opts left from applied cards are harmless
                    names = {o.get('chord') for o in c.get('options', []) if isinstance(o, dict)}
                    for k in v['opts']:
                        if k not in names:
                            bad.append(f'{w}: opts has {k!r}, which is not an option of this chord')

    # picks
    pk = os.path.join(db, 'picks', slug + '.json')
    if os.path.exists(pk):
        try:
            P = json.load(open(pk, encoding='utf-8-sig')).get('picks')
        except Exception as e:
            P = None; bad.append(f'picks: cannot read ({e})')
        if not isinstance(P, dict):
            bad.append('picks: needs a picks object')
        else:
            # picks left over from cards already applied are harmless (the checker ignores them)
            carded = {str(math.floor(c['t'] * 100 + 0.5)):   # Math.round in the checker: .5 rounds up, not to even
                      len(c['options']) for c in chords
                      if isinstance(c, dict) and isinstance(c.get('options'), list) and num(c.get('t'))}
            for k, val in P.items():
                if k in carded and not (isinstance(val, int) and 0 <= val <= carded[k]):
                    bad.append(f'picks: {k} = {val!r}, must be 0..{carded[k]} (last = N.C.)')
    return bad


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('db'); ap.add_argument('slug'); ap.add_argument('--assets')
    a = ap.parse_args()
    problems = check(a.db, a.slug, a.assets)
    for p in problems:
        print('PROBLEM ' + p)
    print('OK' if not problems else f'{len(problems)} problem(s)')
    sys.exit(1 if problems else 0)
