from __future__ import annotations

from fastapi import APIRouter

from api_server.models import ClipOperation, Timeline, TimelinePatch
from api_server.services.timeline_service import apply_operation, create_simple_timeline, load_timeline, save_timeline

router = APIRouter(prefix="/projects/{project_id}/timeline", tags=["timeline"])


@router.get("", response_model=Timeline)
def get_timeline(project_id: str) -> Timeline:
    return load_timeline(project_id)


@router.post("", response_model=Timeline)
def put_timeline(project_id: str, payload: TimelinePatch) -> Timeline:
    return save_timeline(project_id, payload)


@router.post("/auto", response_model=Timeline)
def auto_timeline(project_id: str, max_items: int = 30, photo_duration: float = 3.0) -> Timeline:
    return create_simple_timeline(project_id, max_items=max_items, photo_duration=photo_duration)


@router.post("/operation", response_model=Timeline)
def timeline_operation(project_id: str, payload: ClipOperation) -> Timeline:
    return apply_operation(project_id, payload)
