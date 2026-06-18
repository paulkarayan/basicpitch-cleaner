#!/usr/bin/env python3
"""Clean a MIDI file: remove spurious out-of-range notes and fix dangling events.

What this fixes:
  1. Spurious HIGH notes (auto-detected upper gap, or --max-pitch N).
  2. Spurious LOW notes  (auto-detected lower gap, or --min-pitch N).
  3. Unbalanced note_on/note_off pairs that can crash players.

A note is kept only if  min_pitch <= pitch <= max_pitch.
When a note_on is dropped, its matching note_off is dropped too (tracked
per note number via a stack). Pre-existing orphan note_off events are also
removed. Removed events have their delta-time rolled into the next surviving
event, so timing/length is preserved.

Cutoffs auto-detect by finding the widest empty gap in the upper and lower
parts of the used pitch range and trimming the sparse cluster beyond it.
Override either side explicitly with --max-pitch / --min-pitch.

Usage:
    python clean_midi.py input.mid [output.mid] [--max-pitch N] [--min-pitch N]
"""
import argparse
import collections
import mido


def collect_pitches(mid):
    return [msg.note for t in mid.tracks for msg in t
            if msg.type == "note_on" and msg.velocity > 0]


def auto_high_cutoff(pitches, min_gap=6):
    """Largest gap in the UPPER half -> keep up to the note below the gap."""
    used = sorted(set(pitches))
    if len(used) < 2:
        return max(pitches) if pitches else 127
    median = used[len(used) // 2]
    best_gap, cutoff = 0, used[-1]
    for lo, hi in zip(used, used[1:]):
        if lo >= median and (hi - lo) > best_gap:
            best_gap, cutoff = hi - lo, lo
    return cutoff if best_gap >= min_gap else used[-1]


def auto_low_cutoff(pitches, min_gap=4):
    """Largest gap in the LOWER half -> keep from the note above the gap."""
    used = sorted(set(pitches))
    if len(used) < 2:
        return min(pitches) if pitches else 0
    median = used[len(used) // 2]
    best_gap, cutoff = 0, used[0]
    for lo, hi in zip(used, used[1:]):
        if hi <= median and (hi - lo) > best_gap:
            best_gap, cutoff = hi - lo, hi
    return cutoff if best_gap >= min_gap else used[0]


def is_note_on(msg):
    return msg.type == "note_on" and msg.velocity > 0


def is_note_off(msg):
    return msg.type == "note_off" or (msg.type == "note_on" and msg.velocity == 0)


def clean_track(track, lo, hi):
    """Keep notes with lo <= pitch <= hi. Drop out-of-range notes with their
    matched offs, strip orphan offs, preserve timing via carry."""
    new_msgs = []
    carry = 0
    removed_on = 0
    open_stack = collections.defaultdict(list)

    for msg in track:
        drop = False
        if is_note_on(msg):
            dropping = not (lo <= msg.note <= hi)
            open_stack[msg.note].append(dropping)
            if dropping:
                drop = True
                removed_on += 1
        elif is_note_off(msg):
            stack = open_stack.get(msg.note)
            if stack:
                drop = stack.pop()
            else:
                drop = True  # orphan note_off

        if drop:
            carry += msg.time
            continue
        if carry:
            msg = msg.copy(time=msg.time + carry)
            carry = 0
        new_msgs.append(msg)

    return mido.MidiTrack(new_msgs), removed_on


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("output", nargs="?")
    ap.add_argument("--max-pitch", type=int, default=None,
                    help="Drop notes strictly above this pitch.")
    ap.add_argument("--min-pitch", type=int, default=None,
                    help="Drop notes strictly below this pitch.")
    args = ap.parse_args()
    out = args.output or args.input.rsplit(".", 1)[0] + "_cleaned.mid"

    mid = mido.MidiFile(args.input)
    pitches = collect_pitches(mid)
    hi = args.max_pitch if args.max_pitch is not None else auto_high_cutoff(pitches)
    lo = args.min_pitch if args.min_pitch is not None else auto_low_cutoff(pitches)

    hist = collections.Counter(pitches)
    print(f"Pitch range: {min(pitches)}-{max(pitches)} ({len(pitches)} notes)")
    print(f"Keeping {lo} <= pitch <= {hi}")
    drop_lo = sorted(p for p in hist if p < lo)
    drop_hi = sorted(p for p in hist if p > hi)
    if drop_lo:
        print(f"  dropping low pitches:  {drop_lo} "
              f"({sum(hist[p] for p in drop_lo)} notes)")
    if drop_hi:
        print(f"  dropping high pitches: {drop_hi} "
              f"({sum(hist[p] for p in drop_hi)} notes)")

    total = 0
    for i, track in enumerate(mid.tracks):
        nt, removed = clean_track(track, lo, hi)
        mid.tracks[i] = nt
        total += removed
    mid.save(out)
    print(f"Removed {total} out-of-range notes + any orphan note-offs. Saved -> {out}")

    check = mido.MidiFile(out)
    bad = {}
    for ti, t in enumerate(check.tracks):
        bal = collections.Counter()
        for msg in t:
            if is_note_on(msg):
                bal[msg.note] += 1
            elif is_note_off(msg):
                bal[msg.note] -= 1
        leftover = {k: v for k, v in bal.items() if v != 0}
        if leftover:
            bad[ti] = leftover
    print("Note balance OK" if not bad else f"WARNING unbalanced: {bad}")


if __name__ == "__main__":
    main()
