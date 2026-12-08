# Tested on

One row per test run. Add a row whenever the plugin is tested on a new system, with a new caller, a new checker or a new kind of song. Leave out personal paths.

| Date | System | Python | Caller | What ran | Result |
|---|---|---|---|---|---|
| 2026-10-25 | Windows 11 Pro | 3.11.9 (torch 2.14.1+cpu, demucs 4.1.0, librosa 0.11.0) | Claude Code | 0.1.0 first pass on a J-pop song (LOVE 2000, Hikaru Tono cover of hitomi) | Done: D-flat major, 170 BPM, 187 bars, 54 option cards; found five bugs (see Fixes) |
| 2026-10-25 | Windows 11 Pro | 3.11.9 | Claude Code (fork) | 0.2.0 `/localize-music-digest` | System Python reused, nothing installed; Chord Follower connected as the checker; config written and logged (the run ended with the session before its report) |
| 2026-10-25 | Windows 11 Pro | 3.11.9 | Claude Code (fork) | 0.2.0 first pass of the same song, stems reused, checker Chord Follower | Done to Checkpoint A: D-flat major, 170 BPM, 187 bars, 14 sections, 23 option cards; `check_format.py` OK; 16 unclear or missing places in the guide reported |
| 2026-10-25 | Windows 11 Pro | 3.11.9 | Claude Code | `tests/selftest.py` | All 19 pass in about 20 s, after the beat_grid fix below |
| 2026-10-25 | Windows 11 Pro | 3.11.9 | Claude Code | 0.2.1: `tests/selftest.py` (now with romans, make_track, cards, env); `cards.py` on LOVE 2000's first-pass track with stems rebuilt from its MP4s | All 25 pass; LOVE 2000 gets 22 cards in about 5 s (the hand-made 0.2.0 pass had 23, after a first count of 67) |
| 2026-10-30 | Windows 11 Pro | 3.11.9 | Claude Code (fork) | 0.2.1 first pass and Phase 2 on a J-rock anime song with key changes (This game, Konomi Suzuki), checker Chord Follower | Done to Phase 2: C-sharp minor, E minor, F minor, 147 BPM, 174 bars, 52 option cards (one pick changed a chord); found: rows cut across section starts, `chordtones.js` reads a power chord (`C#5`) as a major triad (written `C#(no3)` instead), `cards.py` prints a card's bar one too low when a chord starts on a bar line (label only); all three fixed in 0.2.2 |
| 2026-10-30 | Windows 11 Pro | 3.11.9 | Claude Code | 0.2.2: `tests/selftest.py` (now checks rows, power chords and chord-book numerals); the new `cards.py` bar labels and `romans.py` numerals on This game's track | All 26 pass; 0 of 205 labels off (83 before); 32 numerals rewritten (e.g. F#/A# = II/♯IV(V/V)) |
| 2026-11-06 | Windows 11 Pro | 3.11.9 | Claude Code (fork) | 0.2.2 first pass on a J-pop anime song in a sharp minor key with pushed riffs (残響散歌, Aimer) | Done to Checkpoint A: G-sharp minor (written in B), 171 BPM, 128 bars, 64 cards after hand-removing repeats (94 proposed); found: `cards.py` saw V2's pushed riff as different from V1's (whole-beat rounding), `romans.py` gave chart spellings (D#/G = ♭VI, Fdim = ♭v); both fixed in 0.2.3 |
| 2026-11-06 | Windows 11 Pro | 3.11.9 | Claude Code | 0.2.3: `tests/selftest.py` (new numeral cases); the new section comparison and numerals on 残響散歌's track | All 26 pass; V2 against V1: 3 differences (bars 67–68), 10 before; numerals match the hand-written ones except D#aug and Fm, kept as hand labels |
| 2026-11-06 | Windows 11 Pro | 3.11.9 | Claude Code | 0.2.4: `tests/selftest.py` (leading-tone functions, chord over a held bass); `cards.py`'s chord selection dry-run on 残響散歌's track; `check_format.py` on its finished track | All 26 pass; 36 chords in riff and phrase repeats left without a card (bars 4–28, 43–47, 84–91, 122–126); format OK |
| 2026-12-08 | GitHub Actions: Windows Server 2025, Ubuntu 26.04, macOS 26 (arm64) | 3.11 and 3.12 on each (3.11.9 to 3.12.16), librosa 1.0.1 | the workflow | 0.2.4: `tests/selftest.py` through `.github/workflows/selftest.yml`, on the first push to GitHub | All 26 pass in all six jobs |

## Test scripts

- `selftest.py`: every tool on a fake song with a known answer (tempo, downbeat, key, bass line, a borrowed chord, voicings), with Japanese file names. No real audio, no demucs, no network; about 20 seconds. Run it first on any new system.
- `check_format.py <db> <slug> [--assets <folder>]`: a digest's files against `format.md`. Run it before each checkpoint.
- `../.github/workflows/selftest.yml`: runs `selftest.py` on Windows, Linux and macOS with Python 3.11 and 3.12 when the plugin is pushed to GitHub.

## Not tested yet

- `cards.py`'s repeats inside a section: not in the self-test's fake song (its repeat is a whole half); checked only on 残響散歌's track.
- A real digest on macOS or Linux (the self-test passes there since 2026-12-08; demucs, ffmpeg and a checker there are untested).
- Separation through demucs inside a digest on 0.2.0 (both 0.2.0 runs reused stems from an earlier demucs run).
- A checker built by `/localize-music-digest` (only Chord Follower has been connected).
- Agents other than Claude Code as the caller.
- Phases 2 and 3 (picks by ear, second rounds, the finished analysis) on 0.2.0.

## Fixes that came out of testing

- The tools crashed printing a Japanese file name on Windows; they now write UTF-8 output, and runs set `PYTHONUTF8=1`.
- `beat_grid.py` found half tempo (85 instead of 170 BPM). The self-test showed why: the best fit favours the grid on the loudest drum, and the drums alone cannot tell 85 from 170 (an off-beat/on-beat check gave 0.28 on the real song, too close to a slow song with eighth-note hi-hats). Fix: the tempo range comes from the sources' BPM +-15% (guide 6.3); guesses are now folded into a narrow range, which used to crash when no guess fell inside it.
- U-FRET's chord data is in `ufret_chord_datas` (older pages: `chord_datas`).
- `chord_options.py`, `score_candidates.py` and `measure_voicings.py` removed overtones using the bass and erased real chord tones; they now remove them using the harmonic stems themselves (an E-flat chord then scored 0.774 as its own best; it had read as B).
- Distorted guitar made every major chord read as maj7; extensions need > +0.10 for a card. Still 67 cards on LOVE 2000; `cards.py` (0.2.1) also requires beating the song's own median gain for that variant + 0.05 and counts sus and the other 7th as variants: 22 cards.
- Candidates such as Amaj7/Db and Ebm7b5/A got through "+ parallel minor"; `cards.py` allows one note outside the key, usual roots only, and half-diminished only on vii and #iv.
- The 0.2.0 run needed throwaway scripts to build the track, apply the card rule and compute `env`; these are now `make_track.py`, `cards.py` and `bar_report.py`'s `env`.
- `check_format.py` first flagged picks and option voicings left over from cards already applied; the checker ignores those, so they are allowed.
- `make_track.py` cut display rows every 4 bars from bar 1, so rows started mid-line after any section that did not start on that grid (This game); rows now restart at every section (0.2.2).
- `chordtones.js` gave a power chord (`C#5`) a major third; `5` right after the root now means root and fifth only (0.2.2).
- `cards.py` floored chord times rounded to the millisecond, so a chord on a bar line could be labelled with the bar before; it now allows 10 ms (0.2.2).
- The self-test's first fake drums were digitally silent between hits, which made a quiet hi-hat as strong as the snare in librosa's onset measure; the fake drum stem now has a noise floor like real separated stems.
- `cards.py` rounded chord offsets to whole beats when comparing section instances; a pushed chord near x.5 beats went to different beats in two instances, so equal riffs got extra cards (残響散歌 V2). It now uses the eighth-note grid (0.2.3).
- `romans.py` counted degrees from the chart's letters, which are spelled for easy reading (D#/G, Fdim in B major gave `♭VI` and `♭v°`); bass notes are now spelled by their interval above the root and dim chords as leading tones (0.2.3).
- After the 残響散歌 run (0.2.4): the first pass had to remove 30 cards on repeats inside a section by hand, now done by `cards.py`; picks keys rounded in Python (`round()`, half to even) missed two of the checker's keys (`Math.round`, half up); `romans.py`'s 11-chord reading of a chord over a held bass (`VI11`) was replaced by chord/bass (`V/VI`) at the user's choice.
