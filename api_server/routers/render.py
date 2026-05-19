from __future__ import annotations

import threading

from fastapi import APIRouter

from api_server.models import Job, RenderRequest, RenderResponse
from api_server.services.job_store import create_job, get_job, set_done, set_error, set_running
from api_server.services.renderer import render_project

router = APIRouter(prefix="/projects/{project_id}", tags=["render"])


@router.post("/render", response_model=RenderResponse)
def render(project_id: str, payload: RenderRequest) -> RenderResponse:
    return render_project(
        project_id=project_id,
        output_name=payload.output_name,
        start=payload.start,
        end=payload.end,
        dry_run=payload.dry_run,
    )


@router.post("/render/async", response_model=Job)
def render_async(project_id: str, payload: RenderRequest) -> Job:
    """Kick off a non-blocking render job. Poll GET /render/jobs/{job_id} for status."""
    job = create_job()

    def _run() -> None:
        set_running(job.job_id)
        try:
            result = render_project(
                project_id=project_id,
                output_name=payload.output_name,
                start=payload.start,
                end=payload.end,
                dry_run=payload.dry_run,
            )
            set_done(job.job_id, result.model_dump(mode="json"))
        except Exception as exc:
            set_error(job.job_id, str(exc))

    threading.Thread(target=_run, daemon=True).start()
    return job


@router.get("/render/jobs/{job_id}", response_model=Job)
def render_job_status(project_id: str, job_id: str) -> Job:
    return get_job(job_id)


@router.post("/preview-range", response_model=RenderResponse)
def preview_range(project_id: str, payload: RenderRequest) -> RenderResponse:
    name = payload.output_name
    if name == "rough_cut.mp4":
        s = "start" if payload.start is None else str(payload.start).replace(".", "_")
        e = "end" if payload.end is None else str(payload.end).replace(".", "_")
        name = f"preview_{s}_{e}.mp4"
    return render_project(project_id, output_name=name, start=payload.start, end=payload.end, dry_run=payload.dry_run)
