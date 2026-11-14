import os
import shutil
import uuid
import re
from typing import List, Optional, Any, Dict
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.parser import parse_cv_file
from backend.exporter import (
    export_candidates_to_excel,
    export_single_candidate_docx,
    export_single_candidate_pdf
)
import backend.database as db

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# On Vercel, use /tmp directory for writable uploads and exports
if os.getenv("VERCEL"):
    UPLOAD_DIR = "/tmp/uploads"
    EXPORT_DIR = "/tmp/exports"
else:
    UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
    EXPORT_DIR = os.path.join(BASE_DIR, "exports")

STATIC_DIR = os.path.join(BASE_DIR, "static")

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(EXPORT_DIR, exist_ok=True)
os.makedirs(STATIC_DIR, exist_ok=True)

app = FastAPI(title="HR CV Intelligence & Rearrangement Dashboard", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class CandidateUpdateModel(BaseModel):
    name: Optional[str] = None
    title: Optional[str] = None
    profession: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    experience_years: Optional[float] = None
    skills: Optional[List[str]] = None
    education: Optional[List[Dict[str, Any]]] = None
    experience_history: Optional[List[Dict[str, Any]]] = None
    certifications: Optional[List[str]] = None
    languages: Optional[List[str]] = None
    status: Optional[str] = None
    summary: Optional[str] = None


@app.get("/api/candidates")
def list_candidates():
    candidates = db.get_all_candidates()
    return {"status": "success", "count": len(candidates), "candidates": candidates}


@app.get("/api/candidates/{candidate_id}")
def get_candidate(candidate_id: str):
    candidate = db.get_candidate_by_id(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    return {"status": "success", "candidate": candidate}


@app.patch("/api/candidates/{candidate_id}")
def update_candidate(candidate_id: str, payload: CandidateUpdateModel):
    updates = {k: v for k, v in payload.dict().items() if v is not None}
    updated = db.update_candidate(candidate_id, updates)
    if not updated:
        raise HTTPException(status_code=404, detail="Candidate not found")
    return {"status": "success", "candidate": updated}


@app.delete("/api/candidates/{candidate_id}")
def delete_candidate(candidate_id: str):
    success = db.delete_candidate(candidate_id)
    if not success:
        raise HTTPException(status_code=404, detail="Candidate not found")
    return {"status": "success", "message": "Candidate deleted"}


@app.delete("/api/candidates")
def clear_all():
    db.clear_all_candidates()
    return {"status": "success", "message": "All candidates cleared from SQL database"}


@app.post("/api/upload")
async def upload_cvs(files: List[UploadFile] = File(...)):
    """
    Handle single or multiple CV uploads (PDF, DOCX, TXT),
    scrape & extract candidate profile information, and store in SQL database.
    """
    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded")

    processed_candidates = []

    for file in files:
        original_name = file.filename or f"cv_{uuid.uuid4().hex[:6]}.pdf"
        file_ext = os.path.splitext(original_name)[1].lower()

        if file_ext not in [".pdf", ".docx", ".doc", ".txt"]:
            continue

        unique_filename = f"{uuid.uuid4().hex[:6]}_{original_name}"
        saved_path = os.path.join(UPLOAD_DIR, unique_filename)

        with open(saved_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        try:
            profile = parse_cv_file(saved_path)
            profile["filename"] = original_name
            created = db.add_candidate(profile)
            if created:
                processed_candidates.append(created)
        except Exception as e:
            print(f"Error parsing {original_name}: {e}")

    return {
        "status": "success",
        "processed_count": len(processed_candidates),
        "candidates": processed_candidates
    }


@app.get("/api/export/excel")
def export_excel(status: Optional[str] = None):
    candidates = db.get_all_candidates()
    if status and status.lower() != "all":
        candidates = [c for c in candidates if c.get("status", "").lower() == status.lower()]

    if not candidates:
        raise HTTPException(status_code=400, detail="No candidate records found in SQL database to export.")

    export_filename = f"HR_Candidates_Master_{uuid.uuid4().hex[:6]}.xlsx"
    export_path = os.path.join(EXPORT_DIR, export_filename)

    export_candidates_to_excel(candidates, export_path)

    return FileResponse(
        export_path,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=export_filename
    )


@app.get("/api/export/word/{candidate_id}")
def export_word(candidate_id: str):
    candidate = db.get_candidate_by_id(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")

    cand_name = re.sub(r'[^a-zA-Z0-9_-]', '_', candidate.get("name", "Candidate"))
    export_filename = f"CV_{cand_name}_Standardized.docx"
    export_path = os.path.join(EXPORT_DIR, export_filename)

    export_single_candidate_docx(candidate, export_path)

    return FileResponse(
        export_path,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=export_filename
    )


@app.get("/api/export/pdf/{candidate_id}")
def export_pdf(candidate_id: str):
    candidate = db.get_candidate_by_id(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")

    cand_name = re.sub(r'[^a-zA-Z0-9_-]', '_', candidate.get("name", "Candidate"))
    export_filename = f"CV_{cand_name}_Standardized.pdf"
    export_path = os.path.join(EXPORT_DIR, export_filename)

    export_single_candidate_pdf(candidate, export_path)

    return FileResponse(
        export_path,
        media_type="application/pdf",
        filename=export_filename
    )


# Serve Vue Frontend
app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=True)
