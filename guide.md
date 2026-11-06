# Music Digest — the guide

How a song **digest** runs: the chord patterns of a song, measured from its stems, written up for study and checked by the user's ear until every chord is confirmed. This guide is the method; `format.md` is the data format; `tools/` holds the measuring scripts.

## Configuration

**Home folder** `{home}`: the environment variable `MUSIC_DIGEST_HOME`, else `.music-digest` in the user's home folder. It holds only `config.json` (written by `/localize-music-digest`) and `plugin-changes.md`, never a song's files. Paths in braces mean the config's keys:

| Key | What |
|---|---|
| `{python}` | a Python 3.11/3.12 that has torch (CPU), demucs, librosa, soundfile, scipy (absolute path) |
| `{analyses}` | folder for the analysis files, one `<slug>.md` per song |
| `{db}` | the checker's data folder (`tracks/`, `picks/`; `format.md`) |
| `{assets}` | the checker's audio folder (stem MP4s) |
| `{checker}` | the checker app: `name`, `start` (command), `url` (address to open) |
| `{notes}` | optional extra instructions for this computer (where lessons go, naming, language) |

**Scratch** `{work}` = `music-digest-<slug>` in the system's temporary folder, deleted when the run ends. A later round (second option cards, voicings after picks) rebuilds WAV stems from the MP4s: `ffmpeg -i {assets}/<slug>/<id>.mp4 -ac 1 -ar 22050 {work}/stems/<kind>.wav`.

Read `config.json` and follow its `notes` first. Run the tools with `{python}` and `PYTHONUTF8=1` (non-English file names), from `{work}`, never from the plugin folder. Long runs go in the background; never pipe a tool into `tail` or `head` (that hides its exit code).

**Slug:** lowercase romaji `artist-title` with hyphens (e.g. `kenshi-yonezu-karasu`); the original title stays in the file's heading.

**Scope:** chord-pattern breakdowns for study. No melody, lyrics, arrangement or composing.

---

## 1. Purpose and scope

- Analyze the **composition** of songs the user listens to and apply it to their own writing. Answer in **English**.
- Focus: keys, progressions, chord functions, borrowed chords, secondary dominants, key changes.
- **Melody is paused**: no melody transcription, melody lane or melody write-up until the user restarts it.
- Skip lyrics, arrangement and production unless asked.
- The user is not a keyboard player: lead with chords.

## 2. Hard rules

- **Never make up chord charts or melodies.** Unsure = `?` + *(unverified)*. Link sources.
- **Only measured options.** Every option on an option card comes from `chord_options.py` or `score_candidates.py`. Never add an option you didn't measure. **N.C.** is always an option (the checker adds it).
- **Use the documented methods** (§6). Don't improvise a new pipeline. If a method fails on a song, say so and note the fix.
- **Nothing is ✅ on the agent's judgment alone.** Status: ⏳ first pass · ✅ verified by ear · `?` low confidence. The user's ear confirms every chord.
- **Keep everything in sync:** after any chord change, update the track, the voicings and the analysis file in the same turn.
- **Stable voicings, no jumping** (§8).
- Keep answers short. Tables for chords and sections.

## 3. Notation

- Chords: `Cmaj7`, `Am7`, `G7`, `F#m7b5`, `Csus4`, `C/E` (slash = bass). ASCII `b`/`#` in data.
- Roman numerals: uppercase major, lowercase minor, `°` diminished, `ø` half-diminished, `+` augmented. Borrowed `bVI`, `bVII`, `iv`. Secondary dominants as their own degree with the function in parentheses, as in the user's chord book: `II(V/V)`, `III7(V7/vi)`, `I7(V7/IV)`.
- Degrees are counted by letter from the tonic of the major or natural minor scale, with `♭`/`♯` for notes outside it (E/G# in C: G# is `♯V`, not `♭VI`). Inversions as chord/bass degree, like the chord book (the user's choice, 2026-10-30): D/F# in D = `I/III`, A/E = `V/II`, Db/C in Db = `I/VII`, E/G# in C = `III/♯V(V/vi)`. A `/` outside parentheses is the bass; inside parentheses it is the function, and the checker colours that as a secondary dominant. A chord over a held bass that is not its own note stays chord/bass degree, a pedal point (G/A in D = `IV/V`, F#/G# in B = `V/VI`; the user's choice, 2026-11-06, replacing the 11-chord reading). A secondary leading-tone chord, a dim or half-dim a half step below its target, carries its function like a secondary dominant (Fdim in B = `♯iv°(vii°/V)`). Charts spell for easy reading; numerals spell by function: a slash bass by its interval above the root (D#/G in B is D♯ over F𝄪, so `III/♯V(V/vi)`), and a dim or half-dim chord on a flat degree as the leading tone it is (Fdim in B = `♯iv°`). `tools/romans.py` writes all of this from the key; `make_track.py` and `cards.py` use it.
- Sections: Intro, V1, PC, C, Post-chorus, B, Outro, with bar counts: `V1 [16]`.
- Tempo `BPM`, meter `4/4`, key `A minor` / `E♭ major`.

---

## 4. Stems and the checker

| Need | How |
|---|---|
| Six stems | The user gave stems already: copy them to `{work}/stems/<kind>.wav`. Otherwise **demucs**: `ffmpeg -i <audio> -ac 2 -ar 44100 {work}/input.wav`, then `{python} -m demucs -n htdemucs_6s -o {work}/sep {work}/input.wav`, then move `sep/htdemucs_6s/input/*.wav` to `{work}/stems/`. Background task, about 1.5–4 min per song. |
| Stem audio for the checker | `ffmpeg -i <kind>.wav -c:a aac -b:a 160k -movflags +faststart {assets}/<slug>/<slug>-<kind>.mp4` (one folder per song). Only audio the user supplied. |
| Chord charts | U-FRET, Ultimate Guitar, Chordify, Hooktheory (§9). Two-source rule. |

**Show the checker:** start it with `{checker.start}` if it isn't running; when a browser pane is available, open `{checker.url}`; otherwise tell the user which song to select. A fork (the `/music-digest` skill) can't show the user anything: it starts the checker, confirms the track loads, and reports `{checker.url}` and the song's title; the main conversation opens it. Never claim something is in the checker unless the files were written and re-read.

**Resuming:** the analysis file's **Status** column is the bookmark. Read `{analyses}/<slug>.md`, `{db}/tracks/<slug>.json` and `{db}/picks/<slug>.json`, then continue.

---

## 5. The digest workflow

Shape: the agent sets up the **whole song and every option card in one go**; the user checks the frame and picks all cards in **one listening pass**; rounds repeat only for spots still open. No section-by-section rounds. The digest is finished when the song's track in the checker is complete: every chord confirmed by the user, no card and no `?` left.

| Phase | Who | Result | Ends with |
|---|---|---|---|
| 0. Kickoff | User | Song file (+ official instrumental if available), song named | "digest" |
| 1. First pass + all options | Agent | Stems, bar grid, sections, keys, first-pass chords, every option card, piano voicings, analysis skeleton | **Checkpoint A** |
| 2. Picks and write-up | User, then agent | Picks applied, sections written up; a second round of cards only where flagged | **Checkpoint B** |
| 3. Wrap-up | User, then agent | Every chord confirmed, no cards or `?` left; analysis file finished and equal to the track | **Done** |

### Phase 1 — First pass (no stops)
1. **Identify and search.** Artist, title, year, songwriter. Search ≥ 2 chord sources (§9). Read charts with the **verbatim prompt** (§6.2). Start stem separation in the background first.
2. **Stems.** Six stems (§4). `bar_report.py` prints each stem's share of the energy: a stem under ~5% is mostly bleed; say so in the track note.
3. **Timeline.** The user's song file is the timeline (offset 0). `beat_grid.py` → BPM + beat phase; check for half tempo (§6.3). `bar_report.py` → first downbeat (`barStart`), odd bars, duration. Loudness fingerprint (`env`) from the mix. An instrumental (if any) gets its offset by cross-correlation.
4. **Keys and sections.** Key(s) and change points from the `bar_report.py` header; boundaries on bar lines from stem levels + pattern restarts (§6.4).
5. **First-pass chords, whole song.** Evidence order: bass stem → source chart aligned to bars → chroma only as a quality check. Write `{work}/chart.json` (one string per bar; the format is in `make_track.py`'s header) and build the track with `make_track.py` (§6.1). Disagreement: keep the source chord, mark it `?` (`conf: "low"`) and note the measured alternative.
   - **Rows follow the phrases** (the user's rule, 2026-10-30: rows "according to the paragraphs"). Every section starts a display row, and each row is one line of the section. `make_track.py` does this by default: 4-bar lines from each section's start, with a 1–2 bar remainder joined to the line before. When the lines are not 4 bars (a 6-bar line, a 2-bar tail of its own), give `rows` (bar numbers) in the chart. Before reporting, check in the checker that no row starts mid-line and every section heading starts a row.
   - **Riffs:** a single-note riff (no chords played) gets the chord it implies per riff cycle, from the riff's notes and the bass, marked `?` when unsure; the track note says the section is a riff.
   - **Breaks:** an N.C. both sources agree on gets no card; mark it `?` to card it.
6. **All option cards.** `cards.py … --write` applies the rule (its header has the details):
   - **Where:** every chord of the first instance of each section (C1 for every C; only the first half when the second half repeats its chart); in repeats only where the chart differs from the first instance; every `?` chord; the last chord. "Differ" means the chart differs, not the measurement: the user flags what sounds different.
   - **When:** `?` chords always; otherwise a measured candidate that beats the chart chord by > +0.03. A variant of the chart chord (maj7, add9, 6, sus, the other 7th; not a major/minor swap) needs > max(+0.10, this song's median gain for that variant + 0.05), with its added notes in the top-3 chroma: distorted guitar makes every major triad read as maj7.
   - **Filters:** the same bass as the chart chord (its slash bass, else its root); no diminished triads; ≤ 1 note outside the key; a root in the key or a common borrowed one (♭II, ♭III, ♭VI, ♭VII); half-diminished only on vii and #iv.
   - Card = chart chord first + the best 1–2 candidates. First-instance picks are copied to every repeat unless the user flags a difference; say so in the track note. To add a card by hand, measure it first (`score_candidates.py`), then `cards.py --also <index>`.
7. **Piano voicings.** `measure_voicings.py` after the options are in → `{work}/piano.json` → `{db}/tracks/<slug>/parts/piano.json`.
8. **Publish.** Stem MP4s, then the track (`format.md`), all sections ⏳. Create `{analyses}/<slug>.md` (header, key/tempo table, chord map, all ⏳). Run the checks (§6.6).
9. **Report — Checkpoint A** (one short message): key(s), BPM, section table (name, bars, time); sources and whether chords are sourced or measured; stem notes; option cards (how many, where, the copy-to-repeats rule); what to check (bar numbers on the beat, section names and boundaries, key). Show the checker (§4) and name the song to select (from a fork: report the URL and the song).

**User's pass:** play the start of 2–3 sections, then each option card: hear each choice in the song, pick one (last = N.C.). Picks save in `{db}/picks/<slug>.json`. Reply once: `done` + "frame OK" or what's off.

### Phase 2 — Picks and write-up
1. Read all picks (key = `math.floor(t * 100 + 0.5)`, as `format.md` says), write the chosen chord into `chord`, remove `options` and `conf`; copy first-instance picks to repeats (except flagged), and each pick to the chords `cards.py` printed as its repeats inside a section.
2. Fix the frame if flagged.
3. Re-check flagged spots. The user's ear decides; if the stems clearly disagree, say so **once** with evidence. If no option sounded right, measure new ones → **a second round** of cards for those spots only.
4. Update the track's chords, re-run voicings, keep the user's row layout (`layouts/<slug>`) valid.
5. Write every section: chord table + 2–4 bullets (borrowed chords, secondary dominants, pivots, bass line, what the section does). Repeats list only differences.
6. Show the checker + a short summary of changes (**Checkpoint B**): the user checks the written-up song by ear and picks any second-round cards.

### Phase 3 — Wrap-up
1. Apply the last picks. Any spot still not right: one more round of measured cards there; repeat until the user confirms every chord.
2. Finish the analysis file: **chords outside the key** and **key changes** tables (pivot / direct / chromatic; where), **why it works** (2–4 bullets: tension/release, section contrast), **steal this** (2–3 moves in words, with where they happen).
3. **Final sync check:** analysis chord map = track, chord for chord; all ✅; sources listed.
4. **Done:** a short summary, and the checker showing the full song.

### Definition of done
- [ ] Stems, chords, sections, keys in the track; voicings measured and voice-led
- [ ] Every chord confirmed by the user's ear: no option cards, no `conf: "low"`, no `?`
- [ ] Analysis file complete: key/tempo, chord map, section notes, outside-the-key, key changes, why it works, steal this, sources; every section ✅
- [ ] Chord map in the file = chords in the track

---

## 6. Analysis methods

### 6.1 Pipeline
| Step | Tool | Output |
|---|---|---|
| Stems | the user's stems or demucs `htdemucs_6s` (§4) | 6 WAV |
| Source chart | web fetch, verbatim prompt | chord tokens in order, original key |
| Tempo + phase | `beat_grid.py` | exact BPM, beat phase, per-window phases |
| Key | `bar_report.py` header | key, runner-up, tuning |
| Downbeat, meter, sections | `bar_report.py` table | bars with stem levels, bass, chroma |
| First-pass track | `make_track.py` (chart per bar + frame) | the track with Roman numerals |
| Option cards | `cards.py` (runs `chord_options.py`); `score_candidates.py` for your own candidates | cards in the track |
| Voicings | `measure_voicings.py` | `parts/piano.json` |
| Loudness fingerprint | `bar_report.py` writes it into `bars.json`; `make_track.py --bars` copies it | `env`, `envRate: 10` |

```
{python} <plugin>/tools/beat_grid.py {work}/stems --bpm-min <0.85 x sources' BPM> --bpm-max <1.15 x sources' BPM>
{python} <plugin>/tools/bar_report.py {work}/stems <song file> <bpm> <first downbeat> --split 2 [--short <bar>:<beats>] --out {work}/bars.json
{python} <plugin>/tools/make_track.py {work}/chart.json {work}/track.json --bars {work}/bars.json
{python} <plugin>/tools/cards.py {work}/track.json {work}/stems <stem offset> [--also <index>,…] --write
{python} <plugin>/tools/chord_options.py {work}/track.json {work}/stems <stem offset> <chord index> … [--top 8]
{python} <plugin>/tools/score_candidates.py {work}/track.json {work}/stems <offset> '{"12":["A","A7sus4","Asus4"]}'
{python} <plugin>/tools/measure_voicings.py {work}/track.json {work}/stems <offset> {work}/piano.json
```

The tools work on `{work}/track.json`; publish it to `{db}` at step 8, and later rounds work on the published track. `chord_options.py`'s output fields are listed in its header.

### 6.2 Source chart — read it verbatim
- Summaries drop and reorder chords. Prompt: *"Copy verbatim, in order, every chord symbol token in the chord chart, preserving line breaks between lines. Do not summarize or deduplicate. Replace lyrics with _."*
- U-FRET renders by script: read the `ufret_chord_datas` array (older pages: `chord_datas`; "動画プラス" entries have no chord data) from the page in a browser. `原曲キー ±0` = original key (check against the measured key anyway).
- Chart line layout is lyric-driven: use it for the chord **sequence**; bar lengths and form come from the audio.

### 6.3 Tempo and beat grid
- Fixed-grid fit on drums + 0.5·bass onsets; studio tracks fit one exact BPM. **Don't** use `librosa.beat.beat_track` as the grid (drifts, slips in quiet parts).
- **Tempo range from the sources:** the drums alone cannot tell 85 from 170 BPM (the fit favours the grid on the loudest drum, usually the snare). Run `beat_grid.py` with `--bpm-min`/`--bpm-max` at the sources' BPM ±15%. No source BPM: use 60–200, then check the octave: chords usually change every 1–2 bars, so if they change every half bar, the tempo is double; ask the user when unsure.
- **Bar 1:** the grid gives the beats, not which one is beat 1; decide it with `change_counts`, `bar_report.py` and the chart (§6.4).
- A constant phase offset between stems is normal; take the drum/bass phase as the beat. Quiet windows are unreliable.
- `change_counts` shows where chords change (beats mod 4) but not which is beat 1.

### 6.4 Downbeat, meter, sections
- **Downbeat:** the phase where the source chart's pattern starts on beat 1 and sections start.
- **Odd bars:** if the pattern suddenly lands half a bar later, there's a 2/4 (or 6/4) bar just before — confirm with a drum fill or level jump, re-run with `--short`.
- The track has **one fixed grid**: set `barStart` so the longest stretch is on the grid; note in the track note where beat counts are off.
- **Sections** from stem levels (vocals/drums/bass in or out; < ~−60 dB = absent) + pattern restarts; boundaries on bar lines; name by function.
- **Key:** header line; take the runner-up (relative minor) seriously only if the chords centre on it.

### 6.5 Chord evidence order
1. **Bass stem** pitch per split (strongest). Bass silent → **lowest harmonic note** (`low`).
2. **Source chart**, aligned to bars.
3. **Chroma top-4**, only to check quality (m / 7 / maj7 / sus).

- **Never name chords from chroma alone** (drone trap: open strings ringing make every chord read as one pedal chord).
- Stems < ~5% energy are bleed — no evidence from them alone.
- Scores are evidence, not verdicts: the ear decides.

### 6.6 Checks before each checkpoint
- Re-read the stored track; compare section by section with the analysis chord map (count and order).
- Validate the files against `format.md`: `{python} <plugin>/tests/check_format.py {db} <slug> --assets {assets}` must print OK.
- `measure_voicings.py` top-note move: max ≤ 5 semitones.
- Spot-check 2–3 bars: `bar_report` rows next to the chart.

---

## 7. Track rules on top of the format

- **Option cards:** 2–3 options, first = current guess, all measured; no N.C. in the data.
- **Track note:** sources, how chords were found, the copy-to-repeats rule, where beat counts are off.
- Keep the user's row layout (`layouts/<slug>`) valid when the chord count changes.
- Don't edit `picks/<slug>.json` while the user is picking.
- After every write: re-read the file and confirm it matches the analysis.

## 8. Stable-voicing rule
Every piano voicing (chart and option cards) is voice-led: keep common tones, move other voices by the smallest step, right-hand top note in **C4–G5** moving **≤ 5 semitones** between chords, bass at the nearest octave in **E1–D3**. Measured register is a preference; smoothness wins.

## 9. Research
- Chords: U-FRET (JP), ChordWiki (JP; often the best: bar lines, key, BPM), Ultimate Guitar (check capo/version), Chordify (approximate), Hooktheory TheoryTab (best, numerals). Key/BPM sites confuse relative major/minor and half/double tempo.
- Query patterns: `"<title>" <artist> chords`, `"<title>" コード`, `hooktheory "<title>"`. Search in the original language for non-English songs; for a cover, search the original artist too.
- **U-FRET:** when its search finds nothing, open the artist page (`https://www.ufret.jp/artist.php?data=<artist>`) and find the song there.
- **Pages that block fetching** (ChordWiki answers a plain fetch with 403; U-FRET draws its chart by script): open them in a browser and take the chart text or the chord data by script.
- **Two-source rule** for key, BPM and chords; if they disagree, say so. Key sanity: does it resolve to the tonic, or the relative/modal centre? Mark *(unverified)* and link.

---

## 10. Analysis file template (`{analyses}/<slug>.md`)

```markdown
## Artist – Title (Year)
**Songwriter(s):**
**Sources:** chord sites, official scores, audio used (vocal version / instrumental)
**Status:** ⏳ first pass · ✅ verified by ear · `?` low confidence

### 1. Key & tempo
| Key(s) | Tempo | Meter | Confidence |
|---|---|---|---|

### 2. Chord map
| Section [bars] | Chords | Roman numerals | Key | Status |
|---|---|---|---|---|

### 3. Section notes
#### Section [bars] (time) ✅
| Bar | Chords | Roman numerals |
|---|---|---|
- Functions: T/PD/D movement; borrowed, secondary dominants, pivots
- Bass line: inversions, pedals, stepwise lines
- **What it does:** 1–3 bullets

### 4. Chords outside the key
| Chord | Where | Type | What it does |
|---|---|---|---|

### 5. Key changes
| From → To | Where | How |
|---|---|---|

### 6. Why the composition works
### 7. Steal this
### 8. Sources
```

---

## 11. Lessons learned (don't repeat)
| Symptom | Cause | Fix |
|---|---|---|
| Intro/verse read as a pedal cycle (e.g. "D pedal") | chords named from chroma; open-string drones | bass/lowest note first, then the source chart (§6.5) |
| Wrong verse chords | bass read without the source pattern | §6.5 |
| Wrong chart key | source read through a summary | verbatim prompt; `原曲キー ±0` (§6.2) |
| Extra 2 beats blamed on a long chord | pattern shift not checked against a drum fill | odd bar = shift + fill → `--short` (§6.4) |
| BPM half the sources' value | grid locked on the snare; the drums can't tell the tempo octave | tempo range from the sources' BPM ±15% (§6.3) |
| Real chord tones missing from the scores (key read as B instead of E♭) | overtones removed using the bass stem | tools remove overtones from the harmonic stems themselves (fixed 0.1.0) |
| Every major chord gets a maj7 card (67 cards on LOVE 2000) | distorted guitar adds a major 7th to the chroma | `cards.py`: a variant must beat this song's own median gain + 0.05 (§5 Phase 1.6); 22 cards |
| Nonsense candidates (Amaj7/Db, Ebm7b5/A in D♭) | "+ parallel minor" let foreign notes in | ≤ 1 note outside the key, usual roots only, half-diminished only on vii/#iv (`cards.py`) |
| An inversion coloured as a secondary dominant | `/bass` written in the numeral | the function goes in parentheses (`II/♯IV(V/V)`), the checker colours only that (0.2.2; 0.2.1 used figures) |
| Rows start mid-line in the checker ("a bit messy", This game) | `make_track.py` cut rows every 4 bars from bar 1, across section starts | rows restart at every section, 4-bar lines inside, short tails joined; `rows` for other phrase lengths (§5 step 5) |
| A power chord (`C#5`) sounds with a major third | `chordtones.js` had no rule for `5` | `5` after the root = root + fifth (0.2.2); write the chart's power chords as they are |
| A card's bar number one too low | chord times rounded to ms, floored to the bar before | `cards.py` allows 10 ms (0.2.2) |
| Tool crash on a Japanese file name | console not UTF-8 | `PYTHONUTF8=1`; tools reconfigure output to UTF-8 |

Frame methods (tempo, key, `barStart`) are reliable; chord naming is where these rules matter.
