"""Build the silent reference-style visual story from slides and live demo cuts."""

from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SLIDES = ROOT / "slides"
CLIPS = ROOT / "clips"
SOURCE_VIDEO = ROOT.parent / "ocean_protection_gap_demo.mp4"
OUTPUT = ROOT.parent / "ocean_protection_gap_reference_style_silent.mp4"
FFMPEG = Path(r"C:\Users\RMEENA\AppData\Local\Temp\kiro-ffmpeg\ffmpeg-9.1-essentials_build\bin\ffmpeg.exe")

SLIDE_SCENES = {
    "title": 8,
    "problem": 12,
    "target": 11,
    "data": 12,
    "country": 10,
    "fiji": 12,
    "caveat": 10,
    "agents": 13,
    "outcomes": 12,
    "close": 10,
}

# Final timeline: 159 seconds.
TIMELINE = [
    ("slide", "title"),
    ("slide", "problem"),
    ("slide", "target"),
    ("slide", "data"),
    ("slide", "country"),
    ("app", "country_demo"),
    ("app", "ask_demo"),
    ("app", "gap_demo"),
    ("slide", "fiji"),
    ("slide", "caveat"),
    ("slide", "agents"),
    ("slide", "outcomes"),
    ("slide", "close"),
]

APP_CUTS = {
    "country_demo": (6, 16),
    "ask_demo": (22, 18),
    "gap_demo": (40, 15),
}


def run(command: list[str]) -> None:
    subprocess.run(command, check=True)


def render_slide(name: str, duration: int) -> Path:
    output = CLIPS / f"slide_{name}.mp4"
    filter_graph = (
        "zoompan=z='min(zoom+0.000055,1.028)':"
        "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1920x1080:fps=30,"
        "format=yuv420p"
    )
    run([
        str(FFMPEG), "-y", "-loop", "1", "-framerate", "30", "-i", str(SLIDES / f"{name}.png"),
        "-t", str(duration), "-vf", filter_graph, "-r", "30", "-an", "-c:v", "libx264",
        "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output),
    ])
    return output


def render_app_cut(name: str, start: int, duration: int) -> Path:
    output = CLIPS / f"app_{name}.mp4"
    run([
        str(FFMPEG), "-y", "-ss", str(start), "-i", str(SOURCE_VIDEO), "-t", str(duration),
        "-vf", "scale=1920:1080:flags=lanczos,format=yuv420p", "-r", "30", "-an", "-c:v", "libx264",
        "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output),
    ])
    return output


def main() -> None:
    CLIPS.mkdir(exist_ok=True)
    rendered: dict[tuple[str, str], Path] = {}

    for name, duration in SLIDE_SCENES.items():
        rendered[("slide", name)] = render_slide(name, duration)
    for name, (start, duration) in APP_CUTS.items():
        rendered[("app", name)] = render_app_cut(name, start, duration)

    concat_file = CLIPS / "timeline.txt"
    concat_file.write_text(
        "\n".join(f"file '{rendered[item].as_posix()}'" for item in TIMELINE) + "\n",
        encoding="utf-8",
    )
    run([
        str(FFMPEG), "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file),
        "-c", "copy", "-movflags", "+faststart", str(OUTPUT),
    ])
    print(f"Created {OUTPUT}")


if __name__ == "__main__":
    main()
