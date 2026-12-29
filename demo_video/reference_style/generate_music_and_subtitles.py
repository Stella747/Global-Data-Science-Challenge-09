"""Generate the original music bed and timed subtitle track for the long demo."""

from __future__ import annotations

import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
SAMPLE_RATE = 48_000
DURATION = 159.0

NARRATION = [
    (0.6, 6.733, "Welcome to Ocean Protection Gap Intelligence, where marine evidence becomes grounded answers and clearer action."),
    (8.4, 10.168, "Protection records, biodiversity, habitat evidence and fishing pressure each tell part of the ocean story. But they often live in separate datasets."),
    (20.4, 8.708, "The global ambition is clear: protect thirty per cent of the ocean by 2030. Knowing where to begin is the harder question."),
    (31.4, 11.892, "The tool brings six evidence families together: protected areas, important areas, marine mammals, sharks and rays, fishing pressure, and country context, all in one interactive map."),
    (43.4, 8.293, "Start with a place. Search for a country to focus its land, exclusive economic zone, evidence and pressure indicators."),
    (53.5, 12.617, "Here we select Fiji. The map moves to its waters, outlines the exclusive economic zone, and opens a country evidence card with protection, biodiversity, pressure and source datasets."),
    (69.4, 16.266, "Next, ask Ocean Intelligence a natural-language question: how protected is Fiji? The answer stays grounded in the same country figures, explaining reported protection, important areas, unprotected area and fishing pressure without hiding the underlying map."),
    (87.4, 12.687, "A second question asks to show gaps for key biodiversity areas. The assistant switches on K B A gap mode, filters the map and highlights important areas where no protection was found in the source data."),
    (102.4, 10.783, "Fiji shows zero point nine per cent protected, one point seven per cent of important areas protected, and about three hundred forty-five thousand square kilometres unprotected."),
    (114.4, 7.218, "A gap is a signal to investigate. It is indicative, and it is not a recommendation to protect an area."),
    (124.4, 10.067, "Ocean Intelligence connects each question to country statistics, map actions, source evidence, methods and caveats, so the answer remains visible and reviewable."),
    (137.4, 9.013, "The result is a clearer path from evidence, to insight, to action: a common starting point for planners, analysts and conservation experts."),
    (149.4, 6.694, "Ocean Protection Gap Intelligence. Explore, ask, analyse, and act with evidence."),
]

CHORDS = [
    (130.81, 164.81, 196.00),
    (110.00, 130.81, 164.81),
    (87.31, 130.81, 174.61),
    (98.00, 123.47, 146.83),
]


def timestamp(seconds: float) -> str:
    milliseconds = round(seconds * 1000)
    hours, milliseconds = divmod(milliseconds, 3_600_000)
    minutes, milliseconds = divmod(milliseconds, 60_000)
    secs, milliseconds = divmod(milliseconds, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{milliseconds:03d}"


def write_subtitles() -> None:
    blocks = []
    for index, (start, duration, text) in enumerate(NARRATION, 1):
        blocks.append(f"{index}\n{timestamp(start)} --> {timestamp(start + duration)}\n{text}\n")
    (ROOT / "narration.srt").write_text("\n".join(blocks), encoding="utf-8")


def write_music() -> None:
    total_samples = int(SAMPLE_RATE * DURATION)
    music = np.zeros((total_samples, 2), dtype=np.float32)
    segment_duration = 7.5
    segment_count = int(np.ceil(DURATION / segment_duration))

    for chord_index in range(segment_count):
        chord = CHORDS[chord_index % len(CHORDS)]
        start = int(chord_index * segment_duration * SAMPLE_RATE)
        end = min(total_samples, int((chord_index + 1) * segment_duration * SAMPLE_RATE))
        count = end - start
        if count <= 0:
            continue
        t = np.arange(count, dtype=np.float32) / SAMPLE_RATE
        phase = np.sin(np.pi * np.arange(count, dtype=np.float32) / max(1, count - 1))
        envelope = np.maximum(phase, 0.0) ** 0.55
        pad = np.zeros(count, dtype=np.float32)
        for note_index, frequency in enumerate(chord):
            offset = note_index * 0.7
            pad += 0.05 * np.sin(2 * np.pi * frequency * t + offset)
            pad += 0.019 * np.sin(2 * np.pi * frequency * 1.004 * t + offset + 0.25)
        pad += 0.04 * np.sin(2 * np.pi * (chord[0] / 2) * t)
        pad *= envelope
        music[start:end, 0] += pad * 0.96
        music[start:end, 1] += pad

        for beat in range(int(segment_duration / 1.5) + 1):
            note = chord[beat % len(chord)] * 2
            note_start = start + int(beat * 1.5 * SAMPLE_RATE)
            note_end = min(end, note_start + int(1.35 * SAMPLE_RATE))
            if note_start >= note_end:
                continue
            note_t = np.arange(note_end - note_start, dtype=np.float32) / SAMPLE_RATE
            decay = np.exp(-3.3 * note_t)
            pluck = (0.105 * np.sin(2 * np.pi * note * note_t) + 0.032 * np.sin(4 * np.pi * note * note_t)) * decay
            pan = 0.3 if beat % 2 == 0 else 0.7
            music[note_start:note_end, 0] += pluck * np.sqrt(1 - pan)
            music[note_start:note_end, 1] += pluck * np.sqrt(pan)

    fade_samples = int(2.5 * SAMPLE_RATE)
    fade = np.linspace(0.0, 1.0, fade_samples, dtype=np.float32)
    music[:fade_samples] *= fade[:, None]
    music[-fade_samples:] *= fade[::-1, None]
    peak = float(np.max(np.abs(music)))
    if peak:
        music *= 0.72 / peak
    pcm = np.clip(music * 32767, -32768, 32767).astype("<i2")
    with wave.open(str(ROOT / "background_music.wav"), "wb") as output:
        output.setnchannels(2)
        output.setsampwidth(2)
        output.setframerate(SAMPLE_RATE)
        output.writeframes(pcm.tobytes())


if __name__ == "__main__":
    write_subtitles()
    write_music()
    print("Created 159-second music bed and narration.srt")
