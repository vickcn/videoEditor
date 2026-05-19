from __future__ import annotations

import threading

from fastapi import HTTPException

from api_server.models import Job, JobStatus


_jobs: dict[str, Job] = {}
_lock = threading.Lock()


def create_job() -> Job:
    job = Job()
    with _lock:
        _jobs[job.job_id] = job
    return job


def get_job(job_id: str) -> Job:
    with _lock:
        if job_id not in _jobs:
            raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found")
        return _jobs[job_id].model_copy()


def set_running(job_id: str) -> None:
    with _lock:
        _jobs[job_id].status = JobStatus.running


def set_done(job_id: str, result: dict) -> None:
    with _lock:
        _jobs[job_id].status = JobStatus.done
        _jobs[job_id].result = result


def set_error(job_id: str, message: str) -> None:
    with _lock:
        _jobs[job_id].status = JobStatus.error
        _jobs[job_id].message = message
