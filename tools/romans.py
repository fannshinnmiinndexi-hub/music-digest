"""Music Digest: Roman numerals and key facts for chord symbols. Imported by make_track.py and cards.py.

roman(sym, key) writes a chord's Roman numeral in the house style (guide section 3, the user's chord book):
  uppercase major, lowercase minor, ° dim, ø half-dim, + aug; degrees are counted by letter from the tonic of
  the major or natural minor scale, with ♭/♯ for notes outside it (♭III, ♯IV); inversions as chord/bass degree
  (D/F# in D = I/III, Db/C in Db = I/VII); a secondary dominant is its own degree with the function in
  parentheses (II(V/V), III7(V7/vi), II/♯IV(V/V)), and so is a secondary leading-tone chord, a dim or half-dim
  a half step below its target (♯iv°(vii°/V), ♯ivø7(viiø7/V)); a chord over a held bass that is not its own note
  stays chord/bass degree, a pedal point (G/A in D = IV/V, not V11). Spelling follows function, not the chart's letters: a slash bass
  by its interval above the root (D#/G in B = III/♯V), a dim or half-dim on a flat degree as the raised
  degree below (Fdim in B = ♯iv°).
key_scale(key) gives the key's pitch classes, borrowed roots and tonic for the card filter.
Pure Python, no packages.
"""
import re

LET = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
MAJOR = [0, 2, 4, 5, 7, 9, 11]
MINOR = [0, 2, 3, 5, 7, 8, 10]
# targets of secondary dominants: root of the dominant -> the degree it points at (major keys)
SEC_MAJOR = {2: 'V', 4: 'vi', 9: 'ii', 11: 'iii', 0: 'IV'}
SEC_MINOR = {0: 'iv', 2: 'V'}
# targets of secondary leading-tone chords: root of the dim chord -> the degree a half step up (not the key's own vii°)
LT_MAJOR = {1: 'ii', 3: 'iii', 4: 'IV', 6: 'V', 8: 'vi'}
LT_MINOR = {4: 'iv', 6: 'V', 7: 'VI'}


def pc(name):
    name = name.replace('♭', 'b').replace('♯', '#')
    p = LET[name[0]]
    for a in name[1:]:
        p += 1 if a == '#' else -1 if a == 'b' else 0
    return p % 12


def key_of(key):
    """'Db major' / 'E♭ major' / 'A minor' -> (tonic pc, is_minor)."""
    m = re.match(r'\s*([A-G][#b♭♯]?)\s*(major|minor|maj|min|m)?', key or 'C major')
    return pc(m.group(1)), (m.group(2) or 'major').startswith('min') or m.group(2) == 'm'


def key_scale(key):
    """-> (tonic, set of scale pcs, set of allowed chord roots as pcs) for the card filter."""
    t, minor = key_of(key)
    if minor:
        scale = {(t + i) % 12 for i in MINOR} | {(t + 11) % 12}       # natural minor + leading tone
        roots = scale | {(t + i) % 12 for i in (1, 5, 7)}               # bII, IV (dorian), V
    else:
        scale = {(t + i) % 12 for i in MAJOR}
        roots = scale | {(t + i) % 12 for i in (1, 3, 8, 10)}          # bII, bIII, bVI, bVII
    return t, scale, roots


def split(sym):
    m = re.match(r'^([A-G][#b]?)(.*?)(?:/([A-G][#b]?))?$', sym.replace('?', '').strip())
    return (m.group(1), m.group(2), m.group(3)) if m else None


def shape(q):
    """Quality text -> (minor, third, fifth, seventh or None, suffix in the numeral)."""
    minor = bool(re.match(r'^(m(?!aj)|min|-)', q))
    rest = re.sub(r'^(min|m(?!aj)|-)', '', q) if minor else q
    third = 3 if minor else 2 if 'sus2' in rest else 5 if re.search(r'sus4?', rest) else 4
    fifth = 7
    if re.match(r'^(dim|°|o)', rest) or (minor and '7b5' in rest) or 'ø' in rest:
        third, fifth = 3, 6
    elif re.match(r'^(aug|\+)', rest) or '#5' in rest:
        fifth = 8
    elif 'b5' in rest:
        fifth = 6
    if re.match(r'^(dim|°|o)7', rest):
        sev = 9
    elif re.match(r'^(maj|M|Δ)(7|9|11|13)', rest) or (minor and re.match(r'^(maj|M)7', rest)):
        sev = 11
    elif re.search(r'(^|[^b#\d])(7|9|11|13)', rest) and not re.match(r'^add', rest):
        sev = 10
    else:
        sev = None
    # the suffix written after the numeral
    if fifth == 6 and third == 3:
        suf = '°' + ('7' if sev == 9 else '') if sev in (None, 9) else 'ø7'
    elif fifth == 8 and not re.search(r'\d', rest.replace('#5', '')):
        suf = '+'
    else:
        suf = re.sub(r'^(aug|\+)', '+', rest)
    return minor or (third == 3), third, fifth, sev, suf


LETTERS = 'CDEFGAB'
ROMAN = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII']


def degree(note, key):
    """Note name + key name -> scale degree counted by letter, with ♭/♯ against the major or natural minor scale."""
    note = note.replace('♭', 'b').replace('♯', '#')
    m = re.match(r'\s*([A-G])', key or 'C major')
    tonic, minor_key = key_of(key)
    i = (LETTERS.index(note[0]) - LETTERS.index(m.group(1))) % 7
    d = (pc(note) - (tonic + (MINOR if minor_key else MAJOR)[i]) + 6) % 12 - 6
    return ('♯' * d if d > 0 else '♭' * -d) + ROMAN[i]


def spell(note, semis, steps):
    """The note `semis` semitones above `note`, written with the letter `steps` letters above it (D# +4, 2 -> F##)."""
    letter = LETTERS[(LETTERS.index(note[0]) + steps) % 7]
    d = (pc(note) + semis - LET[letter] + 6) % 12 - 6
    return letter + ('#' * d if d > 0 else 'b' * -d)


def bass_steps(b, fifth):
    """Semitones from the root to the bass -> letters above the root, as the interval is usually spelled."""
    if b == 6:
        return 4 if fifth == 6 else 3        # the b5 of a dim chord; else #11 (C/F#)
    if b == 8:
        return 4 if fifth == 8 else 5        # the #5 of an aug chord; else b6 (C/Ab)
    return {1: 1, 2: 1, 3: 2, 4: 2, 5: 3, 7: 4, 9: 5, 10: 6, 11: 6}[b]


def roman(sym, key):
    """Chord symbol + key name -> Roman numeral in the house style ('?' when it can't be read).
    Charts spell for easy reading (D#/G, Fdim in B major); the numeral is spelled by function:
    a slash bass by its interval above the root (D#/G -> D# over F##, III/#V), and a dim or half-dim chord
    on a flat degree as the raised degree below, the leading tone it is (F in B -> E#, #iv°)."""
    if sym.strip().upper() in ('N.C.', 'NC'):
        return 'N.C.'
    s = split(sym)
    if not s:
        return '?'
    root, q, bass = s
    tonic, minor_key = key_of(key)
    r = (pc(root) - tonic) % 12
    is_min, third, fifth, sev, suf = shape(q)
    if third == 3 and fifth == 6 and degree(root, key)[0] == '♭':
        root = spell(root, 0, 6)              # F -> E#: the same note, one letter lower
    num = degree(root, key)
    if is_min or (third == 3):
        num = num.lower()
    b = (pc(bass) - pc(root)) % 12 if bass else 0
    if b:
        bass = spell(root, b, bass_steps(b, fifth))
    # secondary dominant: a major triad or dominant 7th on a root that points at another degree
    sec = (SEC_MINOR if minor_key else SEC_MAJOR).get(r)
    alt = re.fullmatch(r'(7|9|13)?(add[29]|6)?(\(?[b#♭♯](5|9|11|13)\)?)?', suf or '')   # F#add9, B7(b9), B7b9 keep their major 3rd
    dominant = third == 4 and fifth == 7 and sev in (None, 10) and alt
    func = f'(V{alt.group(1) or ""}/{sec})' if sec and dominant and not (r == 0 and sev is None) else ''
    lt = (LT_MINOR if minor_key else LT_MAJOR).get(r)
    if third == 3 and fifth == 6 and lt:
        func = f'(vii{suf}/{lt})'
    return num + suf + ('/' + degree(bass, key) if bass and b else '') + func
