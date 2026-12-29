"""Generate an original ambient instrumental bed for the demo video."""

from __future__ import annotations

import wave
from pathlib import Path

import numpy as np

SAMPLE_RATE = 48_000
DURATION = 60.5
OUTPUT = Path(__file__).with_name("background_music.wav")

# C major, A minor, F major, and G major. Repeating the progression keeps the
# bed calm and unobtrusive beneath narration.
CHORDS = [
    (130.81, 164.81, 196.00),
    (110.00, 130.81, 164.81),
    (87.31, 130.81, 174.61),
    (98.00, 123.47, 146.83),
] * 2


def main() -> None:
    total_samples = int(SAMPLE_RATE * DURATION)
    music = np.zeros((total_samples, 2), dtype=np.float32)
    segment_duration = DURATION / len(CHORDS)

    for chord_index, chord in enumerate(CHORDS):
        start = int(chord_index * segment_duration * SAMPLE_RATE)
        end = min(total_samples, int((chord_index + 1) * segment_duration * SAMPLE_RATE))
        count = end - start
        t = np.arange(count, dtype=np.float32) / SAMPLE_RATE
        envelope_phase = np.sin(np.pi * np.arange(count, dtype=np.float32) / max(1, count - 1))
        envelope = np.maximum(envelope_phase, 0.0) ** 0.55

        pad = np.zeros(count, dtype=np.float32)
        for note_index, frequency in enumerate(chord):
            phase = note_index * 0.7
            pad += 0.055 * np.sin(2 * np.pi * frequency * t + phase)
            pad += 0.022 * np.sin(2 * np.pi * frequency * 1.004 * t + phase + 0.25)
        pad += 0.045 * np.sin(2 * np.pi * (chord[0] / 2) * t)
        pad *= envelope
        music[start:end, 0] += pad * 0.96
        music[start:end, 1] += pad

        # Soft bell-like arpeggio notes add movement without competing with speech.
        beat_seconds = 1.5
        for beat in range(int(segment_duration / beat_seconds) + 1):
            note = chord[beat % len(chord)] * 2
            note_start = start + int(beat * beat_seconds * SAMPLE_RATE)
            note_end = min(end, note_start + int(1.35 * SAMPLE_RATE))
            if note_start >= note_end:
                continue
            note_t = np.arange(note_end - note_start, dtype=np.float32) / SAMPLE_RATE
            decay = np.exp(-3.3 * note_t)
            pluck = (
                0.11 * np.sin(2 * np.pi * note * note_t)
                + 0.035 * np.sin(2 * np.pi * note * 2 * note_t)
            ) * decay
            pan = 0.30 if beat % 2 == 0 else 0.70
            music[note_start:note_end, 0] += pluck * np.sqrt(1 - pan)
            music[note_start:note_end, 1] += pluck * np.sqrt(pan)

    # Gentle global fade prevents clicks and creates a finished opening and close.
    fade_samples = int(2.0 * SAMPLE_RATE)
    fade = np.linspace(0.0, 1.0, fade_samples, dtype=np.float32)
    music[:fade_samples] *= fade[:, None]
    music[-fade_samples:] *= fade[::-1, None]

    peak = float(np.max(np.abs(music)))
    if peak:
        music *= 0.72 / peak
    pcm = np.clip(music * 32767, -32768, 32767).astype("<i2")

    with wave.open(str(OUTPUT), "wb") as output:
        output.setnchannels(2)
        output.setsampwidth(2)
        output.setframerate(SAMPLE_RATE)
        output.writeframes(pcm.tobytes())

    print(f"Created {OUTPUT} ({DURATION:.1f}s, stereo, {SAMPLE_RATE} Hz)")


if __name__ == "__main__":
    main()
