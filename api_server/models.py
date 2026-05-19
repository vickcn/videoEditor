from __future__ import annotations

from enum import Enum
from pathlib import Path
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field


class MediaType(str, Enum):
    video = "video"
    photo = "photo"


class SourceDir(BaseModel):
    path: str
    alias: str | None = None
    recursive: bool = True
    enabled: bool = True


class ProjectCreate(BaseModel):
    project_id: str | None = None
    title: str | None = None
    source_dirs: list[SourceDir] = Field(default_factory=list)


class ProjectInfo(BaseModel):
    project_id: str
    title: str | None = None
    root: str
    input_dir: str
    output_dir: str
    source_dirs: list[SourceDir] = Field(default_factory=list)


class Asset(BaseModel):
    asset_id: str
    type: MediaType
    filename: str
    relative_path: str
    absolute_path: str
    size_bytes: int
    duration: float | None = None
    width: int | None = None
    height: int | None = None
    fps: float | None = None
    tags: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
    source_alias: str | None = None
    source_root: str | None = None
    external: bool = False


class AssetList(BaseModel):
    project_id: str
    assets: list[Asset]


class AssetUpdate(BaseModel):
    tags: list[str] | None = None
    notes: list[str] | None = None


class TimelineClip(BaseModel):
    clip_id: str = Field(default_factory=lambda: f"clip_{uuid4().hex[:8]}")
    asset_id: str
    type: MediaType
    source_path: str
    source_in: float | None = None
    source_out: float | None = None
    duration: float | None = None
    timeline_in: float | None = None
    timeline_out: float | None = None
    locked: bool = False
    role: str | None = None
    note: str | None = None


class Timeline(BaseModel):
    project_id: str
    resolution: str = "1920x1080"
    fps: int = 30
    timeline: list[TimelineClip] = Field(default_factory=list)
    meta: dict[str, Any] = Field(default_factory=dict)


class TimelinePatch(BaseModel):
    timeline: list[TimelineClip]
    resolution: str = "1920x1080"
    fps: int = 30
    meta: dict[str, Any] = Field(default_factory=dict)


class RenderRequest(BaseModel):
    output_name: str = "rough_cut.mp4"
    start: float | None = None
    end: float | None = None
    dry_run: bool = False


class RenderResponse(BaseModel):
    project_id: str
    output_path: str
    command_count: int
    dry_run: bool = False
    log: list[str] = Field(default_factory=list)


class JobStatus(str, Enum):
    queued = "queued"
    running = "running"
    done = "done"
    error = "error"


class Job(BaseModel):
    job_id: str = Field(default_factory=lambda: f"job_{uuid4().hex[:8]}")
    status: JobStatus = JobStatus.queued
    message: str | None = None
    result: dict[str, Any] | None = None


class ClipOperation(BaseModel):
    op: Literal["insert", "remove", "trim", "move", "replace", "lock", "unlock"]
    clip_id: str | None = None
    clip: TimelineClip | None = None
    index: int | None = None
    source_in: float | None = None
    source_out: float | None = None
    target_index: int | None = None
    asset_id: str | None = None
