from typing import Optional

from fastapi import FastAPI, Query, HTTPException, UploadFile, File, Form, Request, Security
from fastapi.middleware.cors import CORSMiddleware
from google.cloud import storage

from auth import require_api_key
from tally_extractor import (
    run_brs, run_gst, run_provisions, run_ledger,
    run_tds, run_bills, run_stock,
    get_job, get_all_jobs,
    list_gcs_files, upload_from_request,
    BUCKET_NAME, list_gcs_folders, list_files_to_delete, delete_files_by_prefix,
)

ALLOWED_PREFIX = "uploads_xml/"

app = FastAPI(
    title="Tally XML Extractor API",
    description="Tally XML Extraction API",
    version="3.0.0",
    dependencies=[Security(require_api_key)],
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


def check_path(path: str):
    if not path.startswith(ALLOWED_PREFIX):
        raise HTTPException(400, f"Path must start with {ALLOWED_PREFIX}")


# ── Files ─────────────────────────────────────────────────────────────────────

@app.get("/files/to_delete", tags=["files"])
def list_files_to_delete_endpoint(prefix: str = Query(...)):
    """Preview files that would be deleted. Nothing is deleted."""
    check_path(prefix)
    files = list_files_to_delete(BUCKET_NAME, prefix)
    if not files:
        raise HTTPException(404, f"No files found under prefix {prefix!r}.")
    return {"files_to_delete": files, "count": len(files)}


@app.delete("/delete", tags=["files"])
def delete_files_endpoint(prefix: str = Query(...)):
    """Delete all files under a folder prefix."""
    check_path(prefix)
    deleted = delete_files_by_prefix(BUCKET_NAME, prefix)
    if not deleted:
        raise HTTPException(404, f"No files found under prefix {prefix!r}.")
    return {"deleted": deleted, "count": len(deleted)}


@app.get("/List_folders", tags=["files"])
def list_folders():
    return list_gcs_folders(BUCKET_NAME)


@app.get("/files", tags=["files"])
def list_files(prefix: Optional[str] = Query(None)):
    return list_gcs_files(BUCKET_NAME, prefix)


@app.post("/upload_url", tags=["files"])
def create_upload_url(request: Request, blob_name: str = Query(...)):
    """For large files: returns a URL to upload directly to Cloud Storage."""
    check_path(blob_name)
    blob = storage.Client().bucket(BUCKET_NAME).blob(blob_name)
    url = blob.create_resumable_upload_session(origin=request.headers.get("origin"))
    return {"upload_url": url, "gcs_uri": f"gs://{BUCKET_NAME}/{blob_name}"}


@app.post("/upload_gcs", tags=["files"])
async def upload_gcs_file(
    file: UploadFile = File(...),
    destination_blob_name: str = Form(...),
):
    """For small files only."""
    check_path(destination_blob_name)
    gcs_uri = await upload_from_request(file, destination_blob_name)
    return {"gcs_uri": gcs_uri}


# ── Jobs ──────────────────────────────────────────────────────────────────────

@app.get("/jobs/{job_id}", tags=["jobs"])
def job_status(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(404, f"Job {job_id!r} not found.")
    return job


@app.get("/jobs", tags=["jobs"])
def list_jobs(limit: int = Query(50, ge=1, le=500)):
    jobs = get_all_jobs()
    jobs.sort(key=lambda j: j["started_at"], reverse=True)
    return jobs[:limit]


# ── Extraction ────────────────────────────────────────────────────────────────

EXTRACTORS = {
    "brs": run_brs, "gst": run_gst, "provisions": run_provisions,
    "ledger": run_ledger, "tds": run_tds, "bills": run_bills, "stock": run_stock,
}


@app.get("/extract/{kind}", tags=["extraction"])
def extract_endpoint(kind: str, source: str = Query(...), file_name: str = Query(...)):
    """Start an extraction. Poll /jobs/{job_id} for the result."""
    if kind not in EXTRACTORS:
        raise HTTPException(404, f"Unknown extraction type {kind!r}.")
    job_id = EXTRACTORS[kind](source, file_name)
    return {"job_id": job_id, "status": "running"}


@app.get("/")
def home():
    return {"status": "success", "message": "india is my country"}
