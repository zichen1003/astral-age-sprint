#!/usr/bin/env python3
"""Synthesise the original ambient score for the Astral Age pilot.

Pure numpy -> 16-bit PCM WAV. No samples, no borrowed audio: slow
detuned pad chords (Cmaj9 - Am9 - Fmaj9 - Gadd9) under a seeded,
pentatonic bell arpeggio, over a soft sub drone. Deterministic
(random.Random seeded), so the same file is produced every run.
"""
import math
import random
import struct
import wave

SR = 44100

# MIDI note -> frequency.
def freq(midi):
    return 440.0 * 2.0 ** ((midi - 69) / 12.0)


# Four chords, each ~14.25 s, covering the 57 s film.
CHORDS = [
    [48, 52, 55, 59, 62],   # Cmaj9  (C3 E3 G3 B3 D4)
    [45, 48, 52, 55, 59],   # Am9    (A2 C3 E3 G3 B3)
    [41, 45, 48, 52, 55],   # Fmaj9  (F2 A2 C3 E3 G3)
    [43, 47, 50, 54, 57],   # Gadd9  (G2 B2 D3 F#3 A3)
]
CHORD_LEN = 14.25
DURATION = 57.0

# Pentatonic bell notes (C major pentatonic, octaves 5-6).
BELLS = [72, 74, 76, 79, 81, 84, 86, 88, 91]


def pad_chord(chord, n):
    """Slow-attack pad for one chord: detuned sine stacks with a soft
    tremolo, fading in over 4 s and out over the last 4 s."""
    t = [i / SR for i in range(n)]
    out = [0.0] * n
    for midi in chord:
        f = freq(midi)
        for det in (-0.15, 0.0, 0.15):  # gentle chorus detune, cents
            ff = f * 2.0 ** (det / 1200.0)
            for i, tt in enumerate(t):
                # attack / release envelope
                env = min(1.0, tt / 4.0) * min(1.0, (n / SR - tt) / 4.0)
                env = env * env
                # slow shimmer
                lfo = 0.85 + 0.15 * math.sin(2 * math.pi * 0.07 * tt + midi)
                out[i] += 0.055 * env * lfo * math.sin(2 * math.pi * ff * tt)
                # a faint second harmonic for warmth
                out[i] += 0.012 * env * math.sin(2 * math.pi * 2 * ff * tt)
    return out


def bell(midi, start, dur, n):
    """One bell note: sine + 3rd harmonic, exponential decay."""
    out = [0.0] * n
    f = freq(midi)
    s0 = int(start * SR)
    for i in range(s0, min(n, s0 + int(dur * SR))):
        tt = (i - s0) / SR
        decay = math.exp(-2.2 * tt)
        out[i] += 0.16 * decay * math.sin(2 * math.pi * f * tt)
        out[i] += 0.05 * decay * math.sin(2 * math.pi * 3 * f * tt)
        out[i] += 0.02 * decay * math.sin(2 * math.pi * 5.02 * f * tt)
    return out


def main():
    n = int(DURATION * SR)
    mix = [0.0] * n

    # Pads + sub drone per chord.
    for ci, chord in enumerate(CHORDS):
        start = int(ci * CHORD_LEN * SR)
        seg_n = int(CHORD_LEN * SR) + int(4.0 * SR)  # let the tail ring
        seg = pad_chord(chord, min(seg_n, n - start))
        for i, v in enumerate(seg):
            if start + i < n:
                mix[start + i] += v
        # sub drone on the chord root, one octave down
        root = freq(chord[0] - 12)
        for i in range(start, min(n, start + len(seg))):
            tt = (i - start) / SR
            env = min(1.0, tt / 4.0) * min(1.0, (len(seg) / SR - tt) / 4.0)
            mix[i] += 0.05 * env * env * math.sin(2 * math.pi * root * tt)

    # Bell arpeggio: a note every 0.9 s, seeded order, whole film.
    rng = random.Random(1987)
    t = 1.5
    while t < DURATION - 2.0:
        note = rng.choice(BELLS)
        seg = bell(note, t, 3.5, n)
        for i, v in enumerate(seg):
            if v:
                mix[i] += v
        t += rng.choice([0.9, 0.9, 1.8])

    # Overall fade in / out.
    for i in range(n):
        tt = i / SR
        env = min(1.0, tt / 2.0) * min(1.0, (DURATION - tt) / 3.0)
        mix[i] *= env

    peak = max(abs(v) for v in mix) or 1.0
    gain = 0.89 / peak
    frames = b"".join(
        struct.pack("<h", max(-32767, min(32767, int(v * gain * 32767))))
        for v in mix
    )
    with wave.open("music.wav", "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(frames)
    print("wrote music.wav", DURATION, "s")


if __name__ == "__main__":
    main()
