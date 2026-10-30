---
name: music-digest
description: Break down the chord patterns of a song for study - key, tempo, meter, sections, a chord map with Roman numerals, borrowed chords, secondary dominants, key changes - measured from the song's stems, then saved as an analysis file and a checker track with option cards the user confirms by ear. Use when the user says "digest this song", "break down the chords of X", or gives a song file to study, and again after the user has picked the cards. Chords only, no melody, lyrics, arrangement or composing.
context: fork
---

# Music digest (chords only)

You run in parallel with the main conversation. Do the whole round on your own, then return a short report. Never invent chords: unsure = `?` + (unverified).

## Before you start
1. **Plugin folder:** two levels above this skill (the folder with `guide.md`, `format.md` and `tools/`). If this skill's folder is a link, follow it first.
2. **Home folder:** `MUSIC_DIGEST_HOME`, else `.music-digest` in the user's home folder. Read its `config.json`. If it is missing or `{python}` cannot import demucs and librosa, stop and report: "run /localize-music-digest first".
3. **Read `guide.md` and `format.md`.** Follow the config's `notes`.
4. **Slug:** lowercase romaji `artist-title` with hyphens. **Scratch:** `{work}` = `music-digest-<slug>` in the system's temporary folder.
5. **Which round:** no `{db}/tracks/<slug>.json` yet → first pass (Parts 1 and 2 below). The track exists and `{db}/picks/<slug>.json` has picks → the next round: guide Phase 2, or Phase 3 once no cards are left (rebuild stems from `{assets}` if needed, guide Configuration).

## Part 1 - Separate
Six stems (vocals, drums, bass, guitar, piano, other) in `{work}/stems/`, as guide section 4 says:
- **The user gave stems:** copy them.
- **Otherwise:** demucs `htdemucs_6s`, as a background task.
- No audio and no stems: stop and report what is needed. Never change the user's original files.

## Part 2 - Analyze the chords
Do the source research (guide section 9) while Part 1 runs.
1. **Measure** - `beat_grid.py` (tempo range from the sources' BPM, guide 6.3), `bar_report.py`, then the chart per bar into `make_track.py`, `cards.py` for the option cards, and `measure_voicings.py` (guide sections 5 and 6). Evidence order: bass stem, source chart, chroma only for quality.
2. **Write** - `{analyses}/<slug>.md` from the template (guide section 10), every section ⏳; nothing is ✅ until the user confirms by ear.
3. **Publish** - stem MP4s into `{assets}`, then `parts/piano.json` and the track with its option cards into `{db}`, exactly as `format.md` says. Re-read what you wrote and check it against the format and the analysis (guide 6.6). Start the checker if it isn't running and confirm the song loads; you can't show it to the user, so report its URL.
4. **Clean up** - delete `{work}` after the report.

## Report back (short)
Song, key, tempo, meter; the chord map in one table (sections with Roman numerals); the 2-3 chord moves most worth studying; open `?` spots and how many option cards; how to open the checker (`{checker}`) and which song to select; file paths written; anything that failed or did not work as the guide says.
