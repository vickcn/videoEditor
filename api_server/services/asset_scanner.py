from __future__ import annotations

import hashlib
from pathlib import Path

from fastapi import HTTPException

from api_server.config import SUPPORTED_MEDIA_EXTS, SUPPORTED_VIDEO_EXTS
from api_server.models import Asset, AssetList, AssetUpdate, MediaType, SourceDir
from api_server.services.ffprobe import first_video_stream, media_duration_seconds, parse_fps, probe_media
from api_server.services.project_store import get_project, project_dir, read_json, write_json


def make_asset_id(path: Path) -> str:
    # Include full resolved path so same filename/size in different folders stays unique.
    stat = path.stat()
    base = f"{path.resolve()}:{stat.st_size}:{int(stat.st_mtime)}".encode("utf-8", errors="ignore")
    return hashlib.sha1(base).hexdigest()[:12]


def _iter_media_files(root: Path, recursive: bool):
    if not root.exists():
        return
    pattern_iter = root.rglob("*") if recursive else root.glob("*")
    for path in sorted(pattern_iter):
        if path.is_file() and path.suffix.lower() in SUPPORTED_MEDIA_EXTS:
            yield path


def _asset_from_path(project_root: Path, path: Path, source: SourceDir | None = None) -> Asset:
    ext = path.suffix.lower()
    mtype = MediaType.video if ext in SUPPORTED_VIDEO_EXTS else MediaType.photo
    probe = probe_media(path)
    stream = first_video_stream(probe) or {}
    if source is None:
        rel = path.relative_to(project_root).as_posix()
        source_alias = "project_input"
        source_root = str((project_root / "input").resolve())
        external = False
    else:
        try:
            rel = path.relative_to(Path(source.path)).as_posix()
        except ValueError:
            rel = path.name
        source_alias = source.alias
        source_root = source.path
        external = True
    return Asset(
        asset_id=make_asset_id(path),
        type=mtype,
        filename=path.name,
        relative_path=rel,
        absolute_path=str(path.resolve()),
        size_bytes=path.stat().st_size,
        duration=media_duration_seconds(probe) if mtype == MediaType.video else None,
        width=stream.get("width"),
        height=stream.get("height"),
        fps=parse_fps(stream.get("r_frame_rate")),
        tags=[],
        notes=[],
        source_alias=source_alias,
        source_root=source_root,
        external=external,
    )


def scan_assets(project_id: str) -> AssetList:
    info = get_project(project_id)
    p = project_dir(project_id)
    assets: list[Asset] = []
    seen_paths: set[str] = set()

    # 1) Always scan the project-local input folder.
    input_dir = p / "input"
    for path in _iter_media_files(input_dir, recursive=True) or []:
        resolved = str(path.resolve())
        if resolved in seen_paths:
            continue
        seen_paths.add(resolved)
        assets.append(_asset_from_path(p, path, source=None))

    # 2) Also scan external source folders registered in project.json.
    for source in info.source_dirs:
        if not source.enabled:
            continue
        root = Path(source.path).expanduser()
        for path in _iter_media_files(root, recursive=source.recursive) or []:
            resolved = str(path.resolve())
            if resolved in seen_paths:
                continue
            seen_paths.add(resolved)
            assets.append(_asset_from_path(p, path, source=source))

    result = AssetList(project_id=project_id, assets=assets)
    write_json(p / "assets.json", result.model_dump(mode="json"))
    return result


def load_assets(project_id: str) -> AssetList:
    p = project_dir(project_id)
    data = read_json(p / "assets.json", default={"project_id": project_id, "assets": []})
    return AssetList(**data)


def patch_asset(project_id: str, asset_id: str, update: AssetUpdate) -> Asset:
    result = load_assets(project_id)
    for asset in result.assets:
        if asset.asset_id == asset_id:
            if update.tags is not None:
                asset.tags = update.tags
            if update.notes is not None:
                asset.notes = update.notes
            write_json(project_dir(project_id) / "assets.json", result.model_dump(mode="json"))
            return asset
    raise HTTPException(status_code=404, detail=f"Asset '{asset_id}' not found")
