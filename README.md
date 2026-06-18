# basicpitch-cleaner

Cleans up MIDI files produced by ML audio-to-MIDI tools like
[Basic Pitch](https://basicpitch.spotify.com/). These tools often emit
spurious high/low notes and unbalanced note-on/off pairs that confuse
DAWs and MIDI players.

Example:
<img width="1097" height="493" alt="image" src="https://github.com/user-attachments/assets/8c418570-4857-4f65-b3f3-accdf534d915" />

<img width="1254" height="525" alt="image" src="https://github.com/user-attachments/assets/24e8463b-3267-42c0-9b77-1be8263e9be2" />


## What it fixes

- **Spurious high/low notes** — auto-detected by finding the widest gap in the
  pitch distribution, or overridden manually.
- **Unbalanced note_on/note_off pairs** — dangling events that can crash players.
- **Timing** — delta-times from removed events are carried forward so the
  rhythm is preserved.

## Install

```bash
pip install basicpitch-cleaner
```

Or from source:

```bash
pip install .
```

Requires Python 3.9+ and [`mido`](https://mido.readthedocs.io/).

## Usage

```bash
# auto-detect pitch cutoffs
clean-midi input.mid

# write to a specific file
clean-midi input.mid output.mid

# manual overrides
clean-midi input.mid --max-pitch 84 --min-pitch 36
```

Output is written to `input_cleaned.mid` by default.

## License

GPL-3.0-or-later — see [LICENSE](LICENSE).
