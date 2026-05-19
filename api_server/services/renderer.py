from __future__ import annotations

import shlex
import shutil
import subprocess
from pathlib import Path

from api_server.models import RenderResponse, Timeline, TimelineClip
from api_server.services.ffprobe import has_audio_stream, probe_media
from api_server.services.project_store import project_dir
from api_server.services.timeline_service import load_timeline


def _run(cmd: list[str], log: list[str], dry_run: bool = False) -> None:
    log.append("$ " + " ".join(shlex.quote(x) for x in cmd))
    if dry_run:
        return
    completed = subprocess.run(cmd, capture_output=True, text=True)
    if completed.stdout:
        log.append(completed.stdout[-4000:])
    if completed.stderr:
        log.append(completed.stderr[-4000:])
    completed.check_returncode()


def ffmpeg_exists() -> bool:
    return shutil.which("ffmpeg") is not None


def _clip_duration(clip: TimelineClip) -> float:
    if clip.type.value == "video" and clip.source_in is not None and clip.source_out is not None:
        return max(0.1, clip.source_out - clip.source_in)
    return max(0.1, clip.duration or 3.0)


_AUDIO_ENCODE = ["-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "128k"]
_NULL_AUDIO = ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]


def _normalize_video_clip(clip: TimelineClip, out_path: Path, resolution: str, fps: int, log: list[str], dry_run: bool) -> None:
    duration = _clip_duration(clip)
    vf = f"scale={resolution}:force_original_aspect_ratio=decrease,pad={resolution}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps}"
    if clip.type.value == "video":
        probe = probe_media(Path(clip.source_path)) if not dry_run else {}
        src_has_audio = has_audio_stream(probe)
        cmd = ["ffmpeg", "-y"]
        if clip.source_in is not None:
            cmd += ["-ss", str(clip.source_in)]
        cmd += ["-i", clip.source_path]
        if not src_has_audio:
            # Inject a silent audio stream as input 1.
            cmd += _NULL_AUDIO
        cmd += [
            "-map", "0:v:0",
            "-map", "0:a:0" if src_has_audio else "1:a:0",
            "-t", str(duration),
            "-vf", vf,
            "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
            *_AUDIO_ENCODE, str(out_path),
        ]
    else:
        # Photo: still image + silent audio, both cut to duration.
        cmd = [
            "ffmpeg", "-y",
            "-loop", "1", "-t", str(duration), "-i", clip.source_path,
            *_NULL_AUDIO,
            "-map", "0:v:0", "-map", "1:a:0",
            "-t", str(duration),
            "-vf", vf,
            "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
            *_AUDIO_ENCODE, str(out_path),
        ]
    _run(cmd, log, dry_run=dry_run)


def _filter_range(timeline: Timeline, start: float | None, end: float | None) -> list[TimelineClip]:
    if start is None and end is None:
        return timeline.timeline
    selected = []
    for clip in timeline.timeline:
        ci = clip.timeline_in or 0
        co = clip.timeline_out or ci + _clip_duration(clip)
        if end is not None and ci >= end:
            continue
        if start is not None and co <= start:
            continue
        selected.append(clip)
    return selected


def render_project(project_id: str, output_name: str = "rough_cut.mp4", start: float | None = None, end: float | None = None, dry_run: bool = False) -> RenderResponse:
    if not ffmpeg_exists() and not dry_run:
        raise RuntimeError("ffmpeg not found. Install ffmpeg first, e.g. brew install ffmpeg")
    p = project_dir(project_id)
    work_dir = p / "work" / "render"
    out_dir = p / "output"
    work_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    timeline = load_timeline(project_id)
    clips = _filter_range(timeline, start, end)
    log: list[str] = []
    normalized_paths: list[Path] = []
    for i, clip in enumerate(clips, start=1):
        out_path = work_dir / f"{i:04d}_{clip.clip_id}.mp4"
        normalized_paths.append(out_path)
        _normalize_video_clip(clip, out_path, timeline.resolution, timeline.fps, log, dry_run=dry_run)
    concat_file = work_dir / "concat_list.txt"
    concat_file.write_text("".join([f"file '{p.as_posix()}'\n" for p in normalized_paths]), encoding="utf-8")
    output_path = out_dir / output_name
    if normalized_paths:
        _run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file), "-c", "copy", str(output_path)], log, dry_run=dry_run)
    else:
        log.append("No clips selected; output not created.")
    return RenderResponse(project_id=project_id, output_path=str(output_path), command_count=len(log), dry_run=dry_run, log=log)
