---
name: localize-music-digest
description: Set up the music-digest plugin on this computer - finds a Python that has (or can get) torch, demucs and librosa, checks ffmpeg and node, connects a checker app that reads the digest format (or builds the easiest one), asks where analyses go, writes config.json in the plugin's home folder and runs a short self-test. Use after installing music-digest, when its tools stop working, or when its folders move.
---

# Localize music-digest (/localize-music-digest)

Turns the plugin into a working setup on this computer. A digest needs four things; get each the easiest way: reuse what the computer already has, install only what is missing, build only what does not exist. Talk to the user twice: before changing anything, and at the end.

| A digest needs | Easiest way |
|---|---|
| A Python 3.11/3.12 (x64) with torch (CPU), demucs, librosa, soundfile, scipy | one that already has them; else install the missing packages |
| ffmpeg and node on PATH | already there; else install |
| A folder for the analysis files | the user's notes folder |
| A **checker**: an app that reads `format.md` and saves the user's picks (its Minimum list) | an app on the computer that already does it; else build the simplest one that meets the Minimum |

Separation needs nothing more: the digest runs demucs itself. Don't build anything the table doesn't ask for.

## Before you start
1. **Plugin folder:** two levels above this skill (the folder with `guide.md`, `format.md` and `tools/`). Follow links first. Read `format.md`.
2. **Home folder:** `MUSIC_DIGEST_HOME`, else `.music-digest` in the user's home folder. It holds only `config.json` and `plugin-changes.md`; songs, apps and Python environments never go there.
3. **Your limits:** if your own instructions forbid writing in that home folder, suggest one you may use and tell the user how to point `MUSIC_DIGEST_HOME` at it.
4. **Look, don't change yet:**
   - each Python on the computer (`py -0p` on Windows, `python3 --version` elsewhere): which already imports `torch`, `demucs`, `librosa`, `soundfile`, `scipy`;
   - `ffmpeg -version` and `node --version`;
   - a checker: an app whose data folder has `tracks/<slug>.json` files in this format (for example Chord Follower, with `data/db/` and `data/assets/`);
   - an existing `config.json`.
5. **Ask the user, in one message:**
   - which Python to use (recommend one that already has the packages);
   - where analysis files go (`analyses`);
   - the checker: connect the one you found, or build one, and where (never inside the plugin or the home folder);
   - extra instructions for this computer (`notes`): naming, language, where lessons go;
   - if anything is missing: may you install it, and where.
   Wait for the answer.

## Set up
1. **Missing packages only**, into the chosen Python, in the background: CPU torch first (`-m pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu`; if it stalls for minutes, a nearer PyPI mirror such as `-i https://pypi.tuna.tsinghua.edu.cn/simple` — the Windows wheels on PyPI are CPU builds), then `demucs librosa soundfile scipy`. Add `--no-cache-dir` when the user's cache folder is off limits.
2. **The checker.** Connect: find its `db` and `assets` folders and how to start and open it. Build only when there is none: the simplest app that meets `format.md`'s Minimum (for example one local web page plus a small server that reads and writes the JSON files and serves the audio), no accounts, no internet, in the folder the user chose. Test it with the sample in the Self-test.
3. **Write `{home}/config.json`:**
   ```json
   {
     "python": "<absolute path to python>",
     "analyses": "<folder>",
     "db": "<checker's data folder: tracks/, picks/>",
     "assets": "<checker's audio folder>",
     "checker": {"name": "<app name>", "start": "<command that starts it, or empty>", "url": "<address to open, or empty>"},
     "notes": "<text or empty>"
   }
   ```
   Create the `analyses` folder if missing. Add a dated line to `{home}/plugin-changes.md`.

## Self-test
1. `{python} -c "import torch, demucs, librosa, soundfile, scipy"`.
2. `node -e "require('<plugin>/tools/chordtones.js')"`.
3. `{python} <plugin>/tests/selftest.py`: every tool on a fake song; all must PASS (about 20 seconds; it uses its own temporary folder).
4. **Checker:** write a two-chord sample track `music-digest-selftest` (one chord with `options`) into `{db}`, start and open the checker, confirm it shows the song and the card, pick an option and confirm `{db}/picks/music-digest-selftest.json` appears and `tests/check_format.py {db} music-digest-selftest` prints OK. Then delete the sample's files.
5. Add a row to `<plugin>/tests/tested-on.md` only if this is a new system, caller or checker.

## Finish
Tell the user in a few lines: the home folder, what was reused, installed or built, the config values, the self-test result, and how to run a digest (`/music-digest` with a song file). If anything failed, say what and what they can do.
