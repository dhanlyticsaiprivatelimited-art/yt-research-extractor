"""FastAPI routes."""

from __future__ import annotations

import zipfile
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.config import settings
from app.schemas import ExtractionResult, ExtractRequest, JobStatusResponse
from app.services.youtube_service import extract_youtube, get_job_status
from app.utils import ExtractionFailedError, validate_job_id

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/extract", response_model=ExtractionResult)
def extract(request: ExtractRequest) -> ExtractionResult:
    try:
        return extract_youtube(request)
    except ExtractionFailedError as exc:
        detail = {"message": str(exc)}
        if exc.job_id:
            detail["job_id"] = exc.job_id
        if exc.report_path:
            detail["report_path"] = str(exc.report_path)
        raise HTTPException(status_code=400, detail=detail) from exc


@router.get("/jobs/{job_id}", response_model=JobStatusResponse)
def job_status(job_id: str) -> JobStatusResponse:
    try:
        return get_job_status(job_id)
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/download/{job_id}")
def download_job(job_id: str) -> FileResponse:
    try:
        safe_job_id = validate_job_id(job_id)
        job = get_job_status(safe_job_id)
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    zip_path = create_job_zip(job.output_dir, settings.output_dir / f"{safe_job_id}.zip")
    return FileResponse(
        path=zip_path,
        filename=f"{safe_job_id}.zip",
        media_type="application/zip",
    )


def create_job_zip(job_output_dir: Path, zip_path: Path) -> Path:
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(job_output_dir.iterdir()):
            if path.is_file():
                archive.write(path, arcname=path.name)
    return zip_path
