"""Music Digest: Roman numerals and key facts for chord symbols. Imported by make_track.py and cards.py.

roman(sym, key) writes a chord's Roman numeral in the house style (guide section 3):
  uppercase major, lowercase minor, ° dim, ø half-dim, + aug; borrowed roots with ♭ (♭III, ♭VI, ♭VII);
  secondary dominants V/x and V7/x; inversions as figures (I⁶, V⁶₄, ii⁶₅, V⁴₃, I⁴₂), never "/bass";
  a major triad over the note a whole step above its root (G/A) is that note's 11 chord (V11 in D).
key_scale(key) gives the key's pitch classes, borrowed roots and tonic for the card filter.
Pure Python, no packages.
"""
import re

LET = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
SUP = {'6': '⁶', '4': '⁴'}
SUB = {'4': '₄', '5': '₅', '3': '₃', '2': '₂'}
FIG = {('3', False): SUP['6'], ('5', False): SUP['6'] + SUB['4'],
       ('3', True): SUP['6'] + SUB['5'], ('5', True): SUP['4'] + SUB['3'], ('7', True): SUP['4'] + SUB['2']}
FLAT = '♭'
MAJOR = [0, 2, 4, 5, 7, 9, 11]
MINOR = [0, 2, 3, 5, 7, 8, 10]
# numeral per semitone above the tonic (case is set from the chord's third)
NUM_MAJOR = {0: 'I', 1: FLAT + 'II', 2: 'II', 3: FLAT + 'III', 4: 'III', 5: 'IV', 6: '#IV', 7: 'V',
             8: FLAT + 'VI', 9: 'VI', 10: FLAT + 'VII', 11: 'VII'}
NUM_MINOR = {0: 'I', 1: FLAT + 'II', 2: 'II', 3: 'III', 4: '#III', 5: 'IV', 6: '#IV', 7: 'V',
             8: 'VI', 9: '#VI', 10: 'VII', 11: 'VII'}
# targets of secondary dominants: root of the dominant -> the degree it points at (major keys)
SEC_MAJOR = {2: 'V', 4: 'vi', 9: 'ii', 11: 'iii', 0: 'IV'}
SEC_MINOR = {0: 'iv', 2: 'V'}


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


def roman(sym, key):
    """Chord symbol + key name -> Roman numeral in the house style ('?' when it can't be read)."""
    if sym.strip().upper() in ('N.C.', 'NC'):
        return 'N.C.'
    s = split(sym)
    if not s:
        return '?'
    root, q, bass = s
    tonic, minor_key = key_of(key)
    r = (pc(root) - tonic) % 12
    is_min, third, fifth, sev, suf = shape(q)
    num = (NUM_MINOR if minor_key else NUM_MAJOR)[r]
    if is_min or (third == 3):
        num = num.lower()
    b = (pc(bass) - pc(root)) % 12 if bass else 0
    # G/A: a major triad over the note a whole step above its root -> that note's 11 chord
    if bass and b == 2 and not is_min and third == 4 and sev is None:
        r2 = (pc(bass) - tonic) % 12
        return (NUM_MINOR if minor_key else NUM_MAJOR)[(r2 + 12) % 12] + '11'
    # secondary dominant: a major triad or dominant 7th on a root that points at another degree
    sec = (SEC_MINOR if minor_key else SEC_MAJOR).get(r)
    dominant = third == 4 and fifth == 7 and sev in (None, 10) and re.fullmatch(r'(7|9|13)?', suf or '')
    if sec and dominant and not (r == 0 and sev is None):
        head = 'V' + (suf if not bass else '')
    else:
        head = num + (suf if not bass else '')
        sec = None
    # inversion figures
    fig = ''
    if bass and b:
        has7 = sev is not None or b in (10, 11)
        which = '3' if b == third else '5' if b == fifth else '7' if (b == sev or b in (10, 11, 9)) else None
        if which is None:
            name = (NUM_MINOR if minor_key else NUM_MAJOR)[(pc(bass) - tonic) % 12]
            return head + suf * (bool(bass)) + ' (' + name + ' bass)' + ('/' + sec if sec else '')
        fig = FIG.get((which, has7), '')
        keep = re.sub(r'^(maj7|7)$', '', suf)
        keep = {'ø7': 'ø', '°7': '°'}.get(keep, keep)
        head = head + keep
    return head + fig + ('/' + sec if sec else '')
