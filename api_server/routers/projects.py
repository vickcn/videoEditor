from __future__ import annotations

from uuid import uuid4

from fastapi import APIRouter

from api_server.models import ProjectCreate, ProjectInfo, SourceDir
from api_server.services.project_store import add_source_dir, get_all_projects, get_project, init_project, remove_source_dir

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=list[ProjectInfo])
def list_projects() -> list[ProjectInfo]:
    return get_all_projects()


@router.post("", response_model=ProjectInfo)
def create_project(payload: ProjectCreate) -> ProjectInfo:
    project_id = payload.project_id or f"project_{uuid4().hex[:8]}"
    return init_project(project_id=project_id, title=payload.title, source_dirs=payload.source_dirs)


@router.get("/{project_id}", response_model=ProjectInfo)
def read_project(project_id: str) -> ProjectInfo:
    return get_project(project_id)


@router.post("/{project_id}/sources", response_model=ProjectInfo)
def add_project_source(project_id: str, payload: SourceDir) -> ProjectInfo:
    return add_source_dir(project_id, payload)


@router.delete("/{project_id}/sources", response_model=ProjectInfo)
def delete_project_source(project_id: str, path: str) -> ProjectInfo:
    return remove_source_dir(project_id, path)
