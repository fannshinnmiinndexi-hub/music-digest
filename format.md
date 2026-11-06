# Music Digest — the data format

The one fixed format of a digest. The digest writes these files; the **checker** (any app that reads them, see the end) shows them to the user and saves the user's picks. A digest made on one computer opens in any checker that follows this file.

All files are UTF-8 JSON, numbers as JSON numbers, timestamps ISO 8601. All times are **seconds** on the **chord timeline** (the user's song file = the timeline). IDs and slugs use only ASCII letters, digits, `_` and `-`. Write each file to a `.tmp` beside it and rename it into place; write parts, picks and stems first and the track last.

## Where the files go

Two folders from `config.json`:

```text
{db}/
  tracks/<slug>.json                 the song: frame, sections, keys, chords, option cards
  tracks/<slug>/parts/piano.json     voice-led piano voicings
  picks/<slug>.json                  the user's choices on the option cards (written by the checker)
  layouts/<slug>.json                optional: the checker's row layout
{assets}/
  <slug>/<stem id>.mp4               stem audio, AAC in MP4, one folder per song
```

## `tracks/<slug>.json`

```json
{
  "title": "My song",
  "artist": "Artist name",
  "created": "2026-10-25T00:00:00Z",
  "duration": 8,
  "bpm": 120,
  "beatsPerBar": 4,
  "barStart": 0,
  "key": "C major",
  "keys": [{"t": 0, "key": "C major"}],
  "sections": [{"name": "V1", "start": 0, "end": 8}],
  "chords": [
    {"t": 0, "chord": "Cmaj7", "roman": "Imaj7"},
    {"t": 2, "chord": "Am7", "roman": "vi7"},
    {"t": 4, "chord": "F", "roman": "IV", "conf": "low", "options": [
      {"chord": "F", "roman": "IV"},
      {"chord": "Fm", "roman": "iv"}
    ]},
    {"t": 6, "chord": "G7", "roman": "V7"}
  ],
  "stems": [
    {"id": "my-song-vocals", "kind": "vocals", "name": "Vocals", "offset": 0},
    {"id": "my-song-bass", "kind": "bass", "name": "Bass", "offset": 0}
  ],
  "rowBreaks": [0, 2],
  "note": "Sources, how the chords were found, where beat counts are off.",
  "env": [12, 40, 55],
  "envRate": 10
}
```

- **Required:** `title`, `created`, `duration` (> 0), `bpm`, `beatsPerBar`, `barStart` (time of bar 1, one fixed grid), `key`, `chords`.
- **`chords`:** sorted by `t`, `0 <= t < duration`; each lasts until the next one or the end. `N.C.` = no chord. `conf: "low"` = unsure. Symbols in ASCII (`Bb`, `F#m7b5`, `C/E`).
- **`options`** = an **option card**: 2–3 measured choices, the first is the current guess. Don't add N.C.; the checker always offers it as the last choice. Keep the order once the user has picked.
- **`roman`** drives the function colours: I/iii/vi tonic, ii/IV pre-dominant, V/vii dominant, a secondary dominant is its own degree with the function in parentheses (`II(V/V)`, `III7(V7/vi)`), ♭/♯-prefixed or i/iv/v borrowed, `?` uncertain. Inversions are chord/bass degree (`I/III`, `V/VII`, `II/♯IV(V/V)`): a `/` outside parentheses is the bass. `tools/romans.py` writes them.
- **`keys`:** key changes, each `{t, key}`. **`sections`:** named spans `{name, start, end}` on bar lines.
- **`stems`:** `{id, kind, name, offset}`; `kind` is one of `vocals`, `drums`, `bass`, `guitar`, `piano`, `other`; the audio is `{assets}/<slug>/<id>.mp4` (a checker finds it by its ID, so it looks in `{assets}` and one folder down). `offset` = audio time − timeline time (stems cut from the user's file: 0).
- **Optional:** `artist`, `note`, `stemsFrom` (how the stems were made), `rowBreaks` (chord indices where display rows start), `env` + `envRate` (mix loudness, `(dB+45)/45*100` clipped 0–100, 10 per second), `removed` (a timestamp hides the song).

## `tracks/<slug>/parts/piano.json`

```json
{
  "method": "How the notes were chosen",
  "voicings": [
    {"t": 0, "chord": "Cmaj7", "v": [36, 59, 64, 67]},
    {"t": 4, "chord": "F", "v": [41, 57, 60, 65],
     "opts": {"F": [41, 57, 60, 65], "Fm": [41, 56, 60, 65]}}
  ]
}
```

- One entry per chord: `t` = the chord's `t` rounded to 0.01 s; `chord` must equal the chord's symbol; `v` = MIDI notes, bass first; `N.C.` has `v: null`.
- `opts` gives each option chord its own voicing, so a card can be heard voice-led.

## `picks/<slug>.json` (written by the checker)

```json
{"picks": {"400": 1}, "updated": "2026-10-25T00:00:00Z"}
```

- Key = `String(Math.round(chord.t * 100))` (.5 rounds up: in Python `math.floor(t * 100 + 0.5)`, not `round()`, which rounds 792.5 to 792); value = zero-based option index (the last index past the options = N.C.). Missing = option 0.

## The checker

Any app that reads this format. `/localize-music-digest` connects one that already exists, or builds the easiest one that does the minimum.

**Minimum:**
1. Lists the songs in `{db}/tracks/` and shows new or changed files without a restart (a reload is fine).
2. Plays a song's stems in sync, with mute and solo per stem.
3. Shows the chord per bar (symbol and Roman numeral) on the bar grid and follows playback; sections and keys are visible.
4. Sounds chords from `parts/piano.json` (or plain chord tones when a voicing is missing).
5. For a chord with `options`: a card with every option plus N.C.; the user can hear each one in the song and pick one; the pick is saved to `picks/<slug>.json` in the format above.

**Optional:** loops, tempo and transpose control, saved row layouts (`layouts/<slug>.json` = `{"breaks": [chord indices], "updated": …}`), auto-sync from `env`.

`tools/chordtones.js` turns a chord symbol into its notes; a checker may use it.
