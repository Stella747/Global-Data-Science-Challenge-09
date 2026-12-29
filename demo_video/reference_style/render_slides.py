"""Render reference-style HTML slides to Full HD PNG files with Chrome."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
HTML = ROOT / "slides.html"
OUTPUT = ROOT / "slides"
CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
SCENES = ["title", "problem", "target", "data", "country", "fiji", "caveat", "agents", "outcomes", "close"]


def main() -> None:
    OUTPUT.mkdir(exist_ok=True)
    profile = Path(tempfile.gettempdir()) / "kiro-reference-slides-profile"
    base_url = HTML.as_uri()
    for scene in SCENES:
        output = OUTPUT / f"{scene}.png"
        url = f"{base_url}?scene={quote(scene)}"
        command = [
            str(CHROME),
            "--headless=new",
            "--disable-gpu",
            "--disable-extensions",
            "--hide-scrollbars",
            "--allow-file-access-from-files",
            "--force-device-scale-factor=1",
            "--run-all-compositor-stages-before-draw",
            "--virtual-time-budget=1200",
            "--window-size=1920,1080",
            f"--user-data-dir={profile}",
            f"--screenshot={output}",
            url,
        ]
        subprocess.run(command, check=True, capture_output=True)
        print(f"Rendered {scene}: {output}")


if __name__ == "__main__":
    main()
