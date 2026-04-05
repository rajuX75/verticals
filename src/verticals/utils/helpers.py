"""
General-purpose utility functions used across stages.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def ensure_dir(path: str | Path) -> Path:
    """Create directory if it doesn't exist, return Path."""
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def slugify(text: str, max_length: int = 60) -> str:
    """Convert text to a URL/filesystem-safe slug."""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[-\s]+", "-", text)
    return text[:max_length].strip("-")


def timestamp_id() -> str:
    """Generate a timestamp-based unique ID."""
    now = datetime.now(timezone.utc)
    return now.strftime("%Y%m%d_%H%M%S")


def content_hash(content: str) -> str:
    """Generate a short content hash."""
    return hashlib.md5(content.encode()).hexdigest()[:8]


def check_ffmpeg() -> bool:
    """Verify ffmpeg is installed and accessible."""
    return shutil.which("ffmpeg") is not None


def check_ffprobe() -> bool:
    """Verify ffprobe is installed and accessible."""
    return shutil.which("ffprobe") is not None


def get_audio_duration(audio_path: str | Path) -> float:
    """Get audio file duration in seconds using ffprobe."""
    cmd = [
        "ffprobe",
        "-v", "quiet",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(audio_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return float(result.stdout.strip())


def get_image_dimensions(image_path: str | Path) -> tuple[int, int]:
    """Get image dimensions using ffprobe."""
    cmd = [
        "ffprobe",
        "-v", "quiet",
        "-show_entries", "stream=width,height",
        "-of", "csv=p=0:s=x",
        str(image_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    parts = result.stdout.strip().split("x")
    return int(parts[0]), int(parts[1])


def save_json(data: Any, path: str | Path) -> None:
    """Save data as formatted JSON."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def load_json(path: str | Path) -> Any:
    """Load JSON data from file."""
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def word_count(text: str) -> int:
    """Count words in text."""
    return len(text.split())


def estimated_duration(text: str, wpm: int = 155) -> float:
    """Estimate speech duration in seconds from text."""
    return (word_count(text) / wpm) * 60


def hex_to_ass_color(hex_color: str) -> str:
    """Convert hex color (#RRGGBB) to ASS color format (&H00BBGGRR)."""
    hex_color = hex_color.lstrip("#")
    if len(hex_color) == 6:
        r, g, b = hex_color[0:2], hex_color[2:4], hex_color[4:6]
        return f"&H00{b}{g}{r}"
    return hex_color  # Already in ASS format
