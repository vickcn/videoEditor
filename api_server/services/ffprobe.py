from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path


def has_ffprobe() -> bool:
    return shutil.which("ffprobe") is not None


def probe_media(path: Path) -> dict:
    if not has_ffprobe():
        return {}
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(path),
    ]
    try:
        completed = subprocess.run(cmd, check=True, capture_output=True, text=True)
        return json.loads(completed.stdout)
    except Exception:
        return {}


def media_duration_seconds(probe: dict) -> float | None:
    try:
        return float(probe.get("format", {}).get("duration"))
    except Exception:
        return None


def first_video_stream(probe: dict) -> dict | None:
    for stream in probe.get("streams", []):
        if stream.get("codec_type") == "video":
            return stream
    return None


def has_audio_stream(probe: dict) -> bool:
    return any(s.get("codec_type") == "audio" for s in probe.get("streams", []))


def parse_fps(value: str | None) -> float | None:
    if not value or value == "0/0":
        return None
    if "/" in value:
        a, b = value.split("/", 1)
        try:
            return float(a) / float(b)
        except Exception:
            return None
    try:
        return float(value)
    except Exception:
        return None
