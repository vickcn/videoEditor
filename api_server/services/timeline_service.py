from __future__ import annotations

from api_server.config import DEFAULT_FPS, DEFAULT_RESOLUTION
from api_server.models import ClipOperation, Timeline, TimelineClip, TimelinePatch
from api_server.services.asset_scanner import load_assets
from api_server.services.project_store import project_dir, read_json, write_json


def timeline_path(project_id: str):
    return project_dir(project_id) / "edit_plan.json"


def recalc_timeline(timeline: Timeline) -> Timeline:
    cursor = 0.0
    for clip in timeline.timeline:
        clip.timeline_in = round(cursor, 3)
        dur = clip.duration
        if clip.type.value == "video" and clip.source_in is not None and clip.source_out is not None:
            dur = max(0.0, clip.source_out - clip.source_in)
        if dur is None:
            dur = 3.0
        clip.duration = round(dur, 3)
        cursor += dur
        clip.timeline_out = round(cursor, 3)
    return timeline


def load_timeline(project_id: str) -> Timeline:
    data = read_json(
        timeline_path(project_id),
        default={"project_id": project_id, "resolution": DEFAULT_RESOLUTION, "fps": DEFAULT_FPS, "timeline": []},
    )
    return recalc_timeline(Timeline(**data))


def save_timeline(project_id: str, patch: TimelinePatch | Timeline) -> Timeline:
    if isinstance(patch, Timeline):
        timeline = patch
    else:
        timeline = Timeline(project_id=project_id, **patch.model_dump())
    timeline = recalc_timeline(timeline)
    write_json(timeline_path(project_id), timeline.model_dump(mode="json"))
    return timeline


def create_simple_timeline(project_id: str, max_items: int = 30, photo_duration: float = 3.0) -> Timeline:
    assets = load_assets(project_id).assets
    clips: list[TimelineClip] = []
    for asset in assets[:max_items]:
        if asset.type.value == "video":
            duration = min(6.0, asset.duration or 6.0)
            source_in = 0.0
            source_out = duration
        else:
            duration = photo_duration
            source_in = None
            source_out = None
        clips.append(
            TimelineClip(
                asset_id=asset.asset_id,
                type=asset.type,
                source_path=asset.absolute_path,
                source_in=source_in,
                source_out=source_out,
                duration=duration,
                role="auto_rough_cut",
                note="Auto generated placeholder. Agent or human should refine this.",
            )
        )
    return save_timeline(project_id, Timeline(project_id=project_id, timeline=clips))


def apply_operation(project_id: str, op: ClipOperation) -> Timeline:
    timeline = load_timeline(project_id)
    clips = timeline.timeline

    def find_index(clip_id: str) -> int:
        for i, clip in enumerate(clips):
            if clip.clip_id == clip_id:
                return i
        raise ValueError(f"clip not found: {clip_id}")

    if op.op == "insert":
        if not op.clip:
            raise ValueError("insert requires clip")
        clips.insert(op.index if op.index is not None else len(clips), op.clip)
    elif op.op == "remove":
        if not op.clip_id:
            raise ValueError("remove requires clip_id")
        idx = find_index(op.clip_id)
        if clips[idx].locked:
            raise ValueError("clip is locked")
        clips.pop(idx)
    elif op.op == "trim":
        if not op.clip_id:
            raise ValueError("trim requires clip_id")
        clip = clips[find_index(op.clip_id)]
        if clip.locked:
            raise ValueError("clip is locked")
        clip.source_in = op.source_in if op.source_in is not None else clip.source_in
        clip.source_out = op.source_out if op.source_out is not None else clip.source_out
    elif op.op == "move":
        if not op.clip_id or op.target_index is None:
            raise ValueError("move requires clip_id and target_index")
        idx = find_index(op.clip_id)
        clip = clips.pop(idx)
        clips.insert(op.target_index, clip)
    elif op.op == "replace":
        if not op.clip_id or not op.asset_id:
            raise ValueError("replace requires clip_id and asset_id")
        assets = {a.asset_id: a for a in load_assets(project_id).assets}
        asset = assets[op.asset_id]
        clip = clips[find_index(op.clip_id)]
        if clip.locked:
            raise ValueError("clip is locked")
        clip.asset_id = asset.asset_id
        clip.type = asset.type
        clip.source_path = asset.absolute_path
    elif op.op in {"lock", "unlock"}:
        if not op.clip_id:
            raise ValueError("lock/unlock requires clip_id")
        clips[find_index(op.clip_id)].locked = op.op == "lock"
    timeline.timeline = clips
    return save_timeline(project_id, timeline)
