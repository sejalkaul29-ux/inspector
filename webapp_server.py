"""
PDF Inspector Web App — FastAPI Backend
Serves the frontend and provides API endpoints for PDF inspection.
"""
import io
import os
import time
import base64
import tempfile
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

import pdf_inspector

app = FastAPI(title="PDF Inspector Web App", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

FIXTURE_DIR = Path(__file__).parent / "tests" / "fixtures"


def result_to_dict(result, filename: str, file_size_kb: float, elapsed_ms: float) -> dict:
    """Convert a pdf_inspector result to a JSON-serializable dict."""
    return {
        "filename": filename,
        "file_size_kb": round(file_size_kb, 1),
        "pdf_type": result.pdf_type,
        "confidence": round(result.confidence, 3),
        "page_count": result.page_count,
        "processing_time_ms": round(elapsed_ms, 1),
        "has_encoding_issues": result.has_encoding_issues,
        "is_complex_layout": result.is_complex_layout,
        "pages_needing_ocr": result.pages_needing_ocr,
        "pages_with_tables": result.pages_with_tables,
        "pages_with_columns": result.pages_with_columns,
        "markdown": result.markdown or "",
        "markdown_chars": len(result.markdown) if result.markdown else 0,
        "title": result.title or "",
        "routing": (
            "LOCAL_EXTRACTION"
            if result.pdf_type == "text_based" and result.confidence > 0.8
            else "SEND_TO_OCR"
        ),
    }


@app.get("/", response_class=HTMLResponse)
async def serve_frontend():
    html_path = Path(__file__).parent / "webapp" / "index.html"
    return HTMLResponse(content=html_path.read_text(encoding="utf-8"))


@app.post("/api/inspect")
async def inspect_pdf(file: UploadFile = File(...)):
    """Upload and inspect a PDF file."""
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    content = await file.read()
    size_kb = len(content) / 1024

    # Write to a temp file (pdf_inspector needs a file path)
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp.write(content)
        tmp_path = tmp.name

    try:
        t0 = time.perf_counter()
        result = pdf_inspector.process_pdf(tmp_path)
        elapsed = (time.perf_counter() - t0) * 1000
        return JSONResponse(result_to_dict(result, file.filename, size_kb, elapsed))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        os.unlink(tmp_path)


@app.get("/api/fixtures")
async def list_fixtures():
    """Return list of built-in fixture PDFs."""
    fixtures = []
    if FIXTURE_DIR.exists():
        for f in sorted(FIXTURE_DIR.glob("*.pdf")):
            fixtures.append({
                "name": f.name,
                "size_kb": round(f.stat().st_size / 1024, 1),
            })
    return {"fixtures": fixtures}


@app.post("/api/inspect-fixture/{filename}")
async def inspect_fixture(filename: str):
    """Inspect one of the built-in fixture PDFs."""
    pdf_path = FIXTURE_DIR / filename
    if not pdf_path.exists() or not pdf_path.suffix == ".pdf":
        raise HTTPException(status_code=404, detail="Fixture not found.")

    size_kb = pdf_path.stat().st_size / 1024

    try:
        t0 = time.perf_counter()
        result = pdf_inspector.process_pdf(str(pdf_path))
        elapsed = (time.perf_counter() - t0) * 1000
        return JSONResponse(result_to_dict(result, filename, size_kb, elapsed))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/health")
async def health():
    return {"status": "ok", "version": "0.2.6"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("webapp_server:app", host="127.0.0.1", port=8765, reload=True)
