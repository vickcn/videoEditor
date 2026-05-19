from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import HTTPException

from api_server.config import ROOT_DIR, ensure_root
from api_server.models import ProjectInfo, SourceDir


def project_dir(project_id: str) -> Path:
    ensure_root()
    safe = project_id.replace("/", "_").replace("..", "_")
    return ROOT_DIR / safe


def _normalize_source_dir(src: SourceDir) -> SourceDir:
    expanded = Path(src.path).expanduser()
    try:
        resolved = expanded.resolve()
    except FileNotFoundError:
        resolved = expanded.absolute()
    return SourceDir(
        path=str(resolved),
        alias=src.alias or resolved.name or "source",
        recursive=src.recursive,
        enabled=src.enabled,
    )


def init_project(project_id: str, title: str | None = None, source_dirs: list[SourceDir] | None = None) -> ProjectInfo:
    p = project_dir(project_id)
    for child in ["input/photos", "input/videos", "selected", "work", "output"]:
        (p / child).mkdir(parents=True, exist_ok=True)
    normalized_sources = [_normalize_source_dir(src) for src in (source_dirs or [])]
    info = ProjectInfo(
        project_id=project_id,
        title=title,
        root=str(p),
        input_dir=str(p / "input"),
        output_dir=str(p / "output"),
        source_dirs=normalized_sources,
    )
    write_json(p / "project.json", info.model_dump(mode="json"))
    return info


def get_project(project_id: str) -> ProjectInfo:
    p = project_dir(project_id)
    json_path = p / "project.json"
    if not json_path.exists():
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found")
    data = read_json(json_path)
    return ProjectInfo(**data)


def get_all_projects() -> list[ProjectInfo]:
    ensure_root()
    projects: list[ProjectInfo] = []
    for p in sorted(ROOT_DIR.iterdir()):
        if p.is_dir() and (p / "project.json").exists():
            try:
                data = read_json(p / "project.json")
                projects.append(ProjectInfo(**data))
            except Exception:
                pass
    return projects


def save_project(info: ProjectInfo) -> ProjectInfo:
    write_json(project_dir(info.project_id) / "project.json", info.model_dump(mode="json"))
    return info


def add_source_dir(project_id: str, source: SourceDir) -> ProjectInfo:
    info = get_project(project_id)
    normalized = _normalize_source_dir(source)
    # Replace existing same path, otherwise append.
    kept = [src for src in info.source_dirs if Path(src.path).expanduser().resolve() != Path(normalized.path).expanduser().resolve()]
    info.source_dirs = kept + [normalized]
    return save_project(info)


def remove_source_dir(project_id: str, path: str) -> ProjectInfo:
    info = get_project(project_id)
    target = Path(path).expanduser().resolve()
    info.source_dirs = [src for src in info.source_dirs if Path(src.path).expanduser().resolve() != target]
    return save_project(info)


def read_json(path: Path, default: Any | None = None) -> Any:
    if not path.exists():
        if default is not None:
            return default
        raise FileNotFoundError(path)
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
