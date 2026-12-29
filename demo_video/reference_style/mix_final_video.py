"""Mix narration, music and optional subtitles into the final reference-style demo."""

from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEMO_ROOT = ROOT.parent
FFMPEG = Path(r"C:\Users\RMEENA\AppData\Local\Temp\kiro-ffmpeg\ffmpeg-9.1-essentials_build\bin\ffmpeg.exe")
VIDEO = DEMO_ROOT / "ocean_protection_gap_reference_style_silent.mp4"
MUSIC = ROOT / "background_music.wav"
SUBTITLES = ROOT / "narration.srt"
OUTPUT = DEMO_ROOT / "ocean_protection_gap_reference_style_demo.mp4"
STARTS_MS = [600, 8400, 20400, 31400, 43400, 53500, 69400, 87400, 102400, 114400, 124400, 137400, 149400]


def main() -> None:
    command = [str(FFMPEG), "-y", "-i", str(VIDEO), "-i", str(MUSIC)]
    for index in range(1, 14):
        command += ["-i", str(ROOT / f"voice_{index:02d}.wav")]
    command += ["-i", str(SUBTITLES)]

    filters = []
    voice_labels = []
    for input_index, delay in enumerate(STARTS_MS, 2):
        label = f"n{input_index - 1}"
        filters.append(
            f"[{input_index}:a]aresample=48000,"
            f"aformat=sample_fmts=fltp:channel_layouts=stereo,adelay={delay}|{delay}[{label}]"
        )
        voice_labels.append(f"[{label}]")
    filters.append(
        "".join(voice_labels)
        + "amix=inputs=13:duration=longest:normalize=0,highpass=f=75,lowpass=f=12500,"
          "acompressor=threshold=0.12:ratio=2.5:attack=15:release=180,volume=1.08,"
          "apad=whole_dur=159[voice]"
    )
    filters.append("[voice]asplit=2[side][voicemix]")
    filters.append("[1:a]volume=0.16[music]")
    filters.append("[music][side]sidechaincompress=threshold=0.02:ratio=10:attack=20:release=420[ducked]")
    filters.append(
        "[ducked][voicemix]amix=inputs=2:duration=longest:normalize=0,"
        "loudnorm=I=-16:TP=-1.5:LRA=9,atrim=duration=159[aout]"
    )

    command += [
        "-filter_complex", ";".join(filters),
        "-map", "0:v:0", "-map", "[aout]", "-map", "15:s:0",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-c:s", "mov_text", "-metadata:s:s:0", "language=eng", "-metadata:s:s:0", "title=English",
        "-movflags", "+faststart",
        "-metadata", "title=Ocean Protection Gap Intelligence — Reference Style Demo",
        "-metadata", "comment=British English narration, original music, and optional English subtitles",
        str(OUTPUT),
    ]
    subprocess.run(command, check=True)
    print(f"Created {OUTPUT}")


if __name__ == "__main__":
    main()
