from __future__ import annotations

import os
from pathlib import Path


def env(name: str, default: str) -> str:
    return os.environ.get(name, default)


ROOT_DIR = Path(env("AAE_ROOT", "./projects")).resolve()
DEFAULT_RESOLUTION = env("AAE_DEFAULT_RESOLUTION", "1920x1080")
DEFAULT_FPS = int(env("AAE_DEFAULT_FPS", "30"))
SUPPORTED_VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".avi", ".mkv", ".webm"}
SUPPORTED_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".heic", ".webp"}
SUPPORTED_MEDIA_EXTS = SUPPORTED_VIDEO_EXTS | SUPPORTED_IMAGE_EXTS


def ensure_root() -> None:
    ROOT_DIR.mkdir(parents=True, exist_ok=True)
