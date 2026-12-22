import os
import shutil
import uuid
import re
import base64
from typing import List, Optional, Any, Dict
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.parser import (
    parse_cv_file,
    parse_cv_file_multi,
    parse_cv_text,
    split_multi_cv_pages,
    IMAGE_EXTENSIONS
)
from backend.exporter import (
    export_candidates_to_excel,
    export_single_candidate_docx,
    export_single_candidate_pdf
)
from backend.sample_generator import generate_sample_files
import backend.database as db

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# On Vercel, use /tmp directory for writable uploads and exports
if os.getenv("VERCEL"):
    UPLOAD_DIR = "/tmp/uploads"
    EXPORT_DIR = "/tmp/exports"
    SAMPLE_DIR = "/tmp/sample_cvs"
    PREVIEW_DIR = "/tmp/page_previews"
else:
    UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
    EXPORT_DIR = os.path.join(BASE_DIR, "exports")
    SAMPLE_DIR = os.path.join(BASE_DIR, "sample_cvs")
    PREVIEW_DIR = os.path.join(BASE_DIR, "uploads", "page_previews")

STATIC_DIR = os.path.join(BASE_DIR, "static")

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(EXPORT_DIR, exist_ok=True)
os.makedirs(SAMPLE_DIR, exist_ok=True)
os.makedirs(PREVIEW_DIR, exist_ok=True)
os.makedirs(STATIC_DIR, exist_ok=True)

app = FastAPI(title="HR CV Intelligence & Rearrangement Dashboard", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    """Ensure SQL database tables and columns are initialized on boot."""
    try:
        db.init_db()
        print("SQL Database successfully initialized.")
    except Exception as e:
        print(f"Warning: Database init failed: {e}")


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


@app.post("/api/restore-bundled")
def restore_bundled_database():
    """Restore the bundled scanned CVs database (hr_dashboard.sqlite3) into the active DB."""
    restored = db.restore_bundled_db()
    candidates = db.get_all_candidates()
    return {
        "status": "success",
        "message": f"Restored {len(candidates)} candidate profile(s) from saved database",
        "restored_count": restored,
        "candidates": candidates
    }


class PagePreviewItem(BaseModel):
    pageNum: int
    dataUrl: str


class SavePagesPayload(BaseModel):
    pages: List[PagePreviewItem]


def _save_preview_pages(candidate_id: str, pages: List[PagePreviewItem]) -> int:
    cand_dir = os.path.join(PREVIEW_DIR, re.sub(r'[^a-zA-Z0-9_-]', '', candidate_id))
    os.makedirs(cand_dir, exist_ok=True)
    saved = 0
    for pg in pages:
        if not pg.dataUrl or "," not in pg.dataUrl:
            continue
        try:
            b64_data = pg.dataUrl.split(",", 1)[1]
            raw = base64.b64decode(b64_data)
            out_path = os.path.join(cand_dir, f"page_{int(pg.pageNum)}.jpg")
            with open(out_path, "wb") as f:
                f.write(raw)
            saved += 1
        except Exception as e:
            print(f"Preview save error for {candidate_id} p{pg.pageNum}: {e}")
    return saved


@app.post("/api/candidates/{candidate_id}/pages")
def upload_candidate_pages(candidate_id: str, payload: SavePagesPayload):
    """Store scanned original page preview images for a candidate so they can be opened live."""
    saved = _save_preview_pages(candidate_id, payload.pages)
    return {"status": "success", "saved": saved}


@app.get("/api/candidates/{candidate_id}/pages")
def list_candidate_pages(candidate_id: str):
    """List available live original scanned page URLs for a candidate."""
    safe_id = re.sub(r'[^a-zA-Z0-9_-]', '', candidate_id)
    cand_dir = os.path.join(PREVIEW_DIR, safe_id)
    if not os.path.isdir(cand_dir):
        return {"status": "success", "pages": []}
    pages = []
    for fname in sorted(os.listdir(cand_dir)):
        m = re.match(r'^page_(\d+)\.jpg$', fname)
        if m:
            pnum = int(m.group(1))
            pages.append({
                "pageNum": pnum,
                "url": f"/api/candidates/{safe_id}/page/{pnum}"
            })
    pages.sort(key=lambda x: x["pageNum"])
    return {"status": "success", "pages": pages}


@app.get("/api/candidates/{candidate_id}/page/{page_num}")
def get_candidate_page_image(candidate_id: str, page_num: int):
    """Serve the live original scanned CV page image directly in browser."""
    safe_id = re.sub(r'[^a-zA-Z0-9_-]', '', candidate_id)
    img_path = os.path.join(PREVIEW_DIR, safe_id, f"page_{int(page_num)}.jpg")
    if not os.path.isfile(img_path):
        raise HTTPException(status_code=404, detail="Scanned page image not found")
    return FileResponse(img_path, media_type="image/jpeg")


class ParseTextItem(BaseModel):
    filename: str
    text: Optional[str] = ""
    pages: Optional[List[str]] = None
    page_offset: Optional[int] = 0
    split_mode: Optional[str] = "auto"
    links: Optional[Dict[str, str]] = None


class ParseTextBatchModel(BaseModel):
    items: List[ParseTextItem]


@app.post("/api/parse-text")
def parse_extracted_text(payload: ParseTextBatchModel):
    """
    Accept client-side OCR / PDF.js extracted text (from images or multi-image PDFs),
    smartly split/parse candidate profiles, and store them in SQL database.
    """
    if not payload.items:
        raise HTTPException(status_code=400, detail="No text items provided")

    processed_candidates = []
    for item in payload.items:
        try:
            if item.pages and len(item.pages) > 0:
                grouped = split_multi_cv_pages(
                    item.pages,
                    item.filename or "scanned.pdf",
                    split_mode=item.split_mode or "auto",
                    page_offset=item.page_offset or 0
                )
                for g in grouped:
                    profile = parse_cv_text(
                        g["text"],
                        filename=g["filename"],
                        embedded_links=item.links if len(grouped) == 1 else None
                    )
                    created = db.add_candidate(profile)
                    if created:
                        processed_candidates.append(created)
            elif item.text and item.text.strip():
                profile = parse_cv_text(
                    item.text,
                    filename=item.filename or "scanned_cv.jpg",
                    embedded_links=item.links
                )
                created = db.add_candidate(profile)
                if created:
                    processed_candidates.append(created)
        except Exception as e:
            print(f"Error parsing extracted text for {item.filename}: {e}")

    return {
        "status": "success",
        "processed_count": len(processed_candidates),
        "candidates": processed_candidates
    }


@app.post("/api/upload")
async def upload_cvs(
    files: List[UploadFile] = File(...),
    split_mode: str = Form("auto")
):
    """
    Handle single or multiple CV uploads (PDF, DOCX, TXT, and scanned Images),
    scrape & extract all candidate profile information, and store in SQL database.
    """
    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded")

    allowed_exts = {".pdf", ".docx", ".doc", ".txt"} | IMAGE_EXTENSIONS
    processed_candidates = []

    for file in files:
        original_name = file.filename or f"cv_{uuid.uuid4().hex[:6]}.pdf"
        file_ext = os.path.splitext(original_name)[1].lower()

        if file_ext not in allowed_exts:
            continue

        unique_filename = f"{uuid.uuid4().hex[:6]}_{original_name}"
        saved_path = os.path.join(UPLOAD_DIR, unique_filename)

        with open(saved_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        try:
            profiles = parse_cv_file_multi(saved_path, original_name=original_name, split_mode=split_mode)
            for profile in profiles:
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


@app.post("/api/load-samples")
def load_sample_cvs():
    """
    Generate realistic sample CVs (PDF & DOCX), scrape all data from them,
    and persist into the SQL database.
    """
    sample_files = generate_sample_files(SAMPLE_DIR)
    loaded_candidates = []

    for file_path in sample_files:
        try:
            profile = parse_cv_file(file_path)
            created = db.add_candidate(profile)
            if created:
                loaded_candidates.append(created)
        except Exception as e:
            print(f"Error loading sample {file_path}: {e}")

    return {
        "status": "success",
        "message": f"Successfully loaded and scraped {len(loaded_candidates)} sample CV profiles into SQL database",
        "candidates": loaded_candidates
    }


class SyncCandidatesModel(BaseModel):
    candidates: List[Dict[str, Any]]


@app.post("/api/candidates/sync")
def sync_candidates(payload: SyncCandidatesModel):
    """Restore/sync candidates into the SQL database if serverless /tmp was recycled."""
    existing_ids = {c["id"] for c in db.get_all_candidates()}
    restored = 0
    for cand in payload.candidates:
        cid = cand.get("id")
        if cid and cid in existing_ids:
            continue
        try:
            db.add_candidate(cand)
            restored += 1
        except Exception as e:
            print(f"Sync skip error: {e}")
    return {"status": "success", "restored": restored}


@app.post("/api/export/excel")
def export_excel_from_payload(payload: SyncCandidatesModel):
    """
    Stateless Excel export accepting candidate records directly from the client.
    Guarantees 100% reliable export on Vercel serverless even after cold starts.
    """
    candidates = payload.candidates or db.get_all_candidates()
    if not candidates:
        raise HTTPException(status_code=400, detail="No candidate records to export.")

    export_filename = f"HR_Candidates_Master_{uuid.uuid4().hex[:6]}.xlsx"
    export_path = os.path.join(EXPORT_DIR, export_filename)
    export_candidates_to_excel(candidates, export_path)

    return FileResponse(
        export_path,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=export_filename
    )


@app.post("/api/export/word")
def export_word_from_payload(candidate: Dict[str, Any]):
    """Stateless Word (.docx) export accepting candidate data directly."""
    cand_name = re.sub(r'[^a-zA-Z0-9_-]', '_', str(candidate.get("name", "Candidate")))
    export_filename = f"CV_{cand_name}_Standardized.docx"
    export_path = os.path.join(EXPORT_DIR, export_filename)
    export_single_candidate_docx(candidate, export_path)
    return FileResponse(
        export_path,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=export_filename
    )


@app.post("/api/export/pdf")
def export_pdf_from_payload(candidate: Dict[str, Any]):
    """Stateless PDF (.pdf) export accepting candidate data directly."""
    cand_name = re.sub(r'[^a-zA-Z0-9_-]', '_', str(candidate.get("name", "Candidate")))
    export_filename = f"CV_{cand_name}_Standardized.pdf"
    export_path = os.path.join(EXPORT_DIR, export_filename)
    export_single_candidate_pdf(candidate, export_path)
    return FileResponse(
        export_path,
        media_type="application/pdf",
        filename=export_filename
    )


@app.get("/api/export/excel")
def export_excel(status: Optional[str] = None):
    """
    Export all candidates (or filtered by status) to a comprehensive multi-sheet Excel file.
    - Sheet 1: Candidates Overview
    - Sheet 2: Complete Scraped Details
    """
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
