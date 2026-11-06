#!/usr/bin/env python3
"""selftest.py: tests the measuring tools on a fake song with a known answer, with no real audio,
no demucs and no network.

    selftest.py [--python <path>] [--keep]

It synthesizes six stems and a mix for a 16-bar song (120 BPM, 4/4, C major, first downbeat at
0.25 s; C Am F G / C Am Fm G twice; bass on the roots; piano and guitar chords with overtones;
kick, snare and hi-hat), names the mix and the stems folder with Japanese characters, and runs
every tool through its command line as guide.md section 6.1 does. It works in its own temporary
folder (music-digest-selftest-*), deleted at the end. About a minute. Prints PASS or FAIL per test;
exit code 0 means all passed. Needs numpy, scipy, soundfile, librosa and node. ASCII only.
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile
import numpy as np
import soundfile as sf

for _s in (sys.stdout, sys.stderr): _s.reconfigure(encoding='utf-8', errors='replace')

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.dirname(HERE)
TOOLS = os.path.join(PLUGIN, 'tools')
sys.dont_write_bytecode = True   # no __pycache__ in the plugin folder
sys.path.insert(0, HERE)
from check_format import check  # noqa: E402

SR = 22050
BPM, START, BARS = 120.0, 0.25, 16
BEAT = 60 / BPM
BAR = 4 * BEAT
NAMES = 'C Db D Eb E F Gb G Ab A Bb B'.split()
# the known answer: chord per bar, its pitch classes and Roman numeral
CHORDS = {'C': ([0, 4, 7], 'I'), 'Am': ([9, 0, 4], 'vi'), 'F': ([5, 9, 0], 'IV'),
          'G': ([7, 11, 2], 'V'), 'Fm': ([5, 8, 0], 'iv')}
PROG = ['C', 'Am', 'F', 'G', 'C', 'Am', 'Fm', 'G'] * 2
BASS_MIDI = {'C': 36, 'Am': 33, 'F': 29, 'G': 31, 'Fm': 29}
FM_INDEX = 1 + 6            # chord index of the first Fm (index 0 is the N.C. before bar 1)
AM_INDEX = 1 + 1
JP = chr(0x507D) + chr(0x306E) + chr(0x6B4C)   # "fake song" in Japanese

failed = 0


def result(name, ok, detail=''):
    global failed
    if not ok:
        failed += 1
    d = re.sub(r'\s+', ' ', str(detail)).strip()
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f' - {d[:160]}' if d else ''))


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def tone(m, dur, partials=(1.0,), decay=1.5):
    t = np.arange(int(dur * SR)) / SR
    y = sum(a * np.sin(2 * np.pi * hz(m) * (k + 1) * t) for k, a in enumerate(partials))
    env = np.exp(-decay * t) * np.minimum(1, t / 0.005)
    return y * env


def place(buf, y, t0):
    i = int(t0 * SR)
    n = min(len(y), len(buf) - i)
    if n > 0:
        buf[i:i + n] += y[:n]


def voicing(pcs, low):
    """Chord tones from MIDI `low` upward, one per pitch class."""
    return sorted(low + (pc - low) % 12 for pc in pcs)


def make_song(folder):
    total = START + BARS * BAR + 1.0
    n = int(total * SR)
    st = {k: np.zeros(n) for k in ('vocals', 'drums', 'bass', 'guitar', 'piano', 'other')}
    rng = np.random.default_rng(7)
    for b, name in enumerate(PROG):
        t0 = START + b * BAR
        pcs = CHORDS[name][0]
        for k in range(4):                                   # bass: the root on every beat
            place(st['bass'], 0.6 * tone(BASS_MIDI[name], BEAT * 0.95, (1, .5, .25), 3), t0 + k * BEAT)
        for m in voicing(pcs, 60):                           # piano: whole-bar chord with overtones
            place(st['piano'], 0.25 * tone(m, BAR, (1, .5, .35, .2), 0.8), t0)
        for k in range(8):                                   # guitar: eighth-note chords, another voicing
            for m in voicing(pcs, 52):
                place(st['guitar'], 0.12 * tone(m, BEAT / 2, (1, .6, .4, .3, .2), 6), t0 + k * BEAT / 2)
        for k in range(4):                                   # drums: kick 1 and 3, snare 2 and 4, hats on eighths
            if k % 2 == 0:
                tt = np.arange(int(0.15 * SR)) / SR
                place(st['drums'], 0.9 * np.sin(2 * np.pi * (50 + 80 * np.exp(-30 * tt)) * tt) * np.exp(-20 * tt), t0 + k * BEAT)
            else:
                place(st['drums'], 0.5 * rng.standard_normal(int(0.12 * SR)) * np.exp(-30 * np.arange(int(0.12 * SR)) / SR), t0 + k * BEAT)
        for k in range(8):
            h = int(0.03 * SR)
            place(st['drums'], 0.05 * rng.standard_normal(h) * np.exp(-150 * np.arange(h) / SR), t0 + k * BEAT / 2)
    st['drums'] += 0.003 * rng.standard_normal(n)   # a noise floor, as separated stems always have (bleed)
    st['vocals'] = 0.01 * rng.standard_normal(n)
    st['other'] = 0.0005 * rng.standard_normal(n)
    stems = os.path.join(folder, 'stems-' + JP)
    os.makedirs(stems)
    for k, y in st.items():
        sf.write(os.path.join(stems, k + '.wav'), y.astype(np.float32), SR)
    mix = sum(st.values())
    mix = mix / (np.abs(mix).max() + 1e-9) * 0.9
    mixpath = os.path.join(folder, JP + ' - mix.wav')
    sf.write(mixpath, mix.astype(np.float32), SR)
    return stems, mixpath, total


def run(py, tool, args, cwd):
    env = dict(os.environ, PYTHONUTF8='1')
    p = subprocess.run([py, os.path.join(TOOLS, tool)] + args, cwd=cwd, env=env,
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    return p.returncode, p.stdout, p.stderr


def base(sym):
    return sym.split('/')[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--python', default=sys.executable)
    ap.add_argument('--keep', action='store_true')
    a = ap.parse_args()
    py = a.python
    work = tempfile.mkdtemp(prefix='music-digest-selftest-')
    try:
        print(f'Self-test: tools in {TOOLS}; python {sys.version.split()[0]}; temp {work}')
        stems, mix, total = make_song(work)

        # 1. chordtones.js parses symbols
        js = os.path.join(TOOLS, 'chordtones.js').replace('\\', '/')
        syms = ['Cmaj7', 'F#m7b5', 'C/E', 'Bb7sus4', 'N.C.', 'C#5']
        p = subprocess.run(['node', '-e', f"const CT=require({json.dumps(js)});console.log(JSON.stringify({json.dumps(syms)}.map(s=>CT.parse(s))))"],
                           capture_output=True, text=True)
        try:
            got = json.loads(p.stdout)
            want = [{0, 4, 7, 11}, {6, 9, 0, 4}, {0, 4, 7}, {10, 3, 5, 8}]
            ok = (all(set(g['pcs']) == w for g, w in zip(got[:4], want)) and got[2]['bass'] == 4 and got[4] is None
                  and set(got[5]['pcs']) == {1, 8})
            result('chordtones.js parses chord symbols (power chord without a third)', ok, '' if ok else p.stdout + p.stderr)
        except Exception as e:
            result('chordtones.js parses chord symbols', False, f'{e}: {p.stdout} {p.stderr}')

        # 2. beat_grid with the range from the sources' BPM +-15% (guide 6.3): tempo, beat phase, downbeat position
        grid = os.path.join(work, 'grid.json')
        code, out, err = run(py, 'beat_grid.py', [stems, '--bpm-min', str(BPM * 0.85), '--bpm-max', str(BPM * 1.15), '--out', grid], work)
        g = json.load(open(grid)) if code == 0 and os.path.exists(grid) else None
        result('beat_grid runs (Japanese folder name)', g is not None, err[-300:])
        if g:
            result('beat_grid tempo 120 BPM', abs(g['bpm'] - BPM) <= 1, f"measured {g['bpm']}")
            dphase = (g['beat_phase'] - START) % BEAT
            result('beat_grid beat phase on the beat', min(dphase, BEAT - dphase) <= 0.03, f"phase {g['beat_phase']}")
            k = int(round((START - g['beat_phase']) / g['period'])) % 4
            cc = g['change_counts']
            result('beat_grid: chord changes fall on the downbeat', int(np.argmax(cc)) == k, f'counts {cc}, downbeat index {k}')

        # 3. bar_report: key, bass per bar
        bars = os.path.join(work, 'bars.json')
        code, out, err = run(py, 'bar_report.py', [stems, mix, str(BPM), str(START), '--split', '2', '--out', bars], work)
        B = json.load(open(bars)) if code == 0 and os.path.exists(bars) else None
        result('bar_report runs (Japanese file name)', B is not None, err[-300:])
        if B:
            result('bar_report key C major', B['key'] == 'C major', f"key {B['key']}")
            want = [NAMES[CHORDS[c][0][0]] for c in PROG]
            hits = sum(all(p['bass'] == w for p in row['parts']) for row, w in zip(B['bars'], want))
            result('bar_report bass note per bar', len(B['bars']) >= BARS and hits >= BARS - 1, f'{hits}/{BARS} bars right')

        if B:
            sh = B.get('energy_share', {})
            result('bar_report energy share and env', 'other' in sh and sh['other'] < 5 and len(B.get('env', [])) > 10 * BARS * BAR * 0.9,
                   f"other {sh.get('other')}%, env {len(B.get('env', []))} values")

        # 4. romans.py: numerals in the house style
        sys.dont_write_bytecode = True
        sys.path.insert(0, TOOLS)
        from romans import roman
        FL, SH = chr(0x266D), chr(0x266F)
        cases = [('Db major', 'Eb7', 'II7(V7/V)'), ('Db major', 'Db/C', 'I/VII'), ('Db major', 'Bbm7', 'vi7'),
                 ('Db major', 'Gb/Ab', 'IV/V'), ('C major', 'Fm', 'iv'), ('C major', 'Bb', FL + 'VII'),
                 ('C major', 'C/G', 'I/V'), ('C major', 'G7/B', 'V7/VII'), ('C major', 'D/F#', 'II/' + SH + 'IV(V/V)'),
                 ('C major', 'E/G#', 'III/' + SH + 'V(V/vi)'), ('C major', 'Fm/Ab', 'iv/' + FL + 'VI'), ('C major', 'C7', 'I7(V7/IV)'),
                 ('E minor', 'F#/A#', 'II/' + SH + 'IV(V/V)'), ('E minor', 'A', 'IV'), ('G major', 'B7(b9)', 'III7(b9)(V7/vi)'),
                 ('A minor', 'E7', 'V7'), ('A minor', 'G', 'VII'), ('C major', 'N.C.', 'N.C.'),
                 # charts' easy spellings, numerals by function: D#/G is D# over F##, Fdim is E#dim
                 ('B major', 'D#/G', 'III/' + SH + 'V(V/vi)'), ('B major', 'D#7/G', 'III7/' + SH + 'V(V7/vi)'),
                 ('B major', 'Fdim', SH + 'iv°(vii°/V)'), ('B major', 'Fm7b5', SH + 'ivø7(viiø7/V)'), ('B major', 'C#add9/F', 'IIadd9/' + SH + 'IV(V/V)'),
                 ('C major', 'C/F#', 'I/' + SH + 'IV'), ('B major', 'D#7b9', 'III7b9(V7/vi)'), ('C major', 'Abdim', SH + 'v°(vii°/vi)'), ('C major', 'C#dim7', SH + 'i°7(vii°7/ii)'), ('C major', 'Bdim', 'vii°'), ('B major', 'F#/G#', 'V/VI')]
        wrong = [f'{s} in {k}: {roman(s, k)} (want {w})' for k, s, w in cases if roman(s, k) != w]
        result('romans: degrees, chord/bass-degree inversions, II(V/V) secondary dominants', not wrong, '; '.join(wrong))

        # 5. make_track: a first-pass track (format.md) from a chart per bar; the Fm bar written as "F?" (unsure)
        bars_txt = [c if c != 'Fm' else 'F?' for c in PROG]
        chart = {'title': 'Fake song', 'artist': 'selftest', 'slug': 'selftest', 'bpm': BPM, 'beatsPerBar': 4,
                 'barStart': START, 'key': 'C major', 'sections': [{'name': 'V1', 'from': 1, 'to': 8}, {'name': 'V2', 'from': 9, 'to': 16}],
                 'chart': bars_txt, 'note': 'selftest'}
        json.dump(chart, open(os.path.join(work, 'chart.json'), 'w'))
        db = os.path.join(work, 'db')
        os.makedirs(os.path.join(db, 'tracks', 'selftest', 'parts'))
        os.makedirs(os.path.join(db, 'picks'))
        track = os.path.join(db, 'tracks', 'selftest.json')
        code, out, err = run(py, 'make_track.py', [os.path.join(work, 'chart.json'), track, '--bars', bars], work)
        T = json.load(open(track, encoding='utf-8')) if code == 0 and os.path.exists(track) else None
        result('make_track builds the track', T is not None, (out + err)[-300:])
        if not T:
            raise SystemExit(f'{failed} test(s) failed (no track, the rest needs it).')
        chords = T['chords']
        want = ['N.C.'] + [c if c != 'Fm' else 'F' for c in PROG]
        times_ok = all(abs(c['t'] - (START + (k - 1) * BAR)) < 0.002 for k, c in enumerate(chords) if k)
        result('make_track: chords, times, numerals, conf, env',
               [c['chord'] for c in chords] == want and times_ok and chords[FM_INDEX].get('conf') == 'low'
               and [c['roman'] for c in chords[1:5]] == ['I', 'vi', 'IV', 'V'] and len(T.get('env', [])) > 0,
               ' '.join(f"{c['chord']}={c['roman']}" for c in chords[:9]))
        result('make_track: rows start at sections, then every 4 bars', T.get('rowBreaks') == [0, 1, 5, 9, 13],
               str(T.get('rowBreaks')))

        # 6. cards: the unsure F gets a card offering Fm; the plain chords get none (no maj7 flood)
        code, out, err = run(py, 'cards.py', [track, stems, '0', '--write'], work)
        T = json.load(open(track, encoding='utf-8'))
        chords = T['chords']
        carded = [i for i, c in enumerate(chords) if c.get('options')]
        fm = [o['chord'] for o in chords[FM_INDEX].get('options', [])]
        result('cards: the unsure F gets a card with Fm (iv)', fm[:1] == ['F'] and any(base(o) == 'Fm' for o in fm)
               and any(o['roman'] == 'iv' for o in chords[FM_INDEX]['options']), f'options {fm}; {err[-200:]}')
        result('cards: no cards on the plain chords', set(carded) <= {FM_INDEX, FM_INDEX + 8}, f'carded {carded}')

        # 7. chord_options ranks the true chord first
        code, out, err = run(py, 'chord_options.py', [track, stems, '0', str(FM_INDEX), str(AM_INDEX)], work)
        try:
            O = json.loads(out)
            top_fm = O[str(FM_INDEX)]['candidates'][0]['chord']
            top_am = O[str(AM_INDEX)]['candidates'][0]['chord']
            result('chord_options: borrowed Fm ranked first (chart guess F)', base(top_fm) == 'Fm', f'top {top_fm}')
            result('chord_options: Am ranked first', base(top_am) == 'Am', f'top {top_am}')
        except Exception as e:
            result('chord_options runs', False, f'{e}: {err[-300:]}')

        # 8. score_candidates prefers the true chord
        code, out, err = run(py, 'score_candidates.py', [track, stems, '0', json.dumps({str(FM_INDEX): ['F', 'Fm', 'Db']})], work)
        sc = dict((m.group(1), float(m.group(2))) for m in re.finditer(r'(\bF\b|\bFm\b|\bDb\b) (-?\d+\.\d+)', out.split('|')[1] if '|' in out else ''))
        ok = len(sc) == 3 and sc['Fm'] > sc['F'] and sc['Fm'] > sc['Db']
        result('score_candidates: Fm above F and Db', ok, str(sc) if sc else err[-300:])

        # 9. measure_voicings: one voice-led voicing per chord, inside the registers
        piano = os.path.join(db, 'tracks', 'selftest', 'parts', 'piano.json')
        code, out, err = run(py, 'measure_voicings.py', [track, stems, '0', piano], work)
        V = json.load(open(piano))['voicings'] if code == 0 and os.path.exists(piano) else None
        result('measure_voicings runs', V is not None, err[-300:])
        if V:
            ok = len(V) == len(chords) and all(abs(v['t'] - c['t']) < 0.006 and v['chord'] == c['chord'] for v, c in zip(V, chords))
            result('measure_voicings: one voicing per chord, t and chord match', ok)
            vs = [v['v'] for v in V if v['v']]
            tops = [x[-1] for x in vs]
            moves = [abs(b - a) for a, b in zip(tops, tops[1:])]
            result('measure_voicings: top note C4-G5, moves <= 5 semitones',
                   all(60 <= t <= 79 for t in tops) and max(moves) <= 5, f'tops {min(tops)}-{max(tops)}, max move {max(moves)}')
            result('measure_voicings: bass E1-D3', all(28 <= x[0] <= 50 for x in vs), f'bass {min(x[0] for x in vs)}-{max(x[0] for x in vs)}')
            result('measure_voicings: N.C. silent, true chord tones used',
                   V[0]['v'] is None and all({m % 12 for m in v['v']} <= set(CHORDS[v['chord']][0]) for v in V[1:] if v['chord'] in CHORDS and v['v']))
            opts = V[FM_INDEX].get('opts') or {}
            result('measure_voicings: the card has a voicing per option', set(opts) == set(fm) and all(opts.values()), str(opts))

        # 10. check_format: the track passes, a broken copy fails
        json.dump({'picks': {str(round(chords[FM_INDEX]['t'] * 100)): 1}, 'updated': '2026-10-25T00:00:00Z'},
                  open(os.path.join(db, 'picks', 'selftest.json'), 'w'))
        problems = check(db, 'selftest')
        result('check_format: the fake track passes format.md', not problems, '; '.join(problems[:3]))
        broken = dict(T, chords=[chords[2], chords[1]] + chords[3:])
        broken['chords'][3] = dict(broken['chords'][3], options=[{'chord': 'N.C.', 'roman': ''}])
        json.dump(broken, open(os.path.join(db, 'tracks', 'broken.json'), 'w'))
        problems = check(db, 'broken')
        result('check_format: catches unsorted chords and a bad card',
               any('not after' in p for p in problems) and any('options' in p for p in problems), f'{len(problems)} problems')
    finally:
        if a.keep:
            print(f'kept {work}')
        else:
            shutil.rmtree(work, ignore_errors=True)
    print('All tests passed.' if not failed else f'{failed} test(s) failed.')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
