import os
import uuid
from fastapi import APIRouter, UploadFile, File, HTTPException
from backend.services.audit_parser import parse_audit_questions
from backend.models.database import (
    create_audit_session,
    insert_questions,
    get_audit_session,
    get_questions,
)
from backend.config import settings

router = APIRouter()


@router.post("/audit/upload")
async def upload_audit(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted")

    audit_id = str(uuid.uuid4())
    os.makedirs(settings.upload_dir, exist_ok=True)
    upload_path = os.path.join(settings.upload_dir, f"{audit_id}.pdf")

    content = await file.read()
    with open(upload_path, "wb") as f:
        f.write(content)

    try:
        questions = parse_audit_questions(upload_path)
    except Exception as e:
        os.remove(upload_path)
        raise HTTPException(status_code=422, detail=f"Failed to parse PDF: {e}")

    if not questions:
        os.remove(upload_path)
        raise HTTPException(status_code=422, detail="No audit questions found in PDF")

    await create_audit_session(audit_id, file.filename, upload_path)
    await insert_questions(audit_id, questions)

    return {
        "audit_id": audit_id,
        "filename": file.filename,
        "question_count": len(questions),
        "questions": questions,
    }


@router.get("/audit/{audit_id}")
async def get_audit(audit_id: str):
    session = await get_audit_session(audit_id)
    if not session:
        raise HTTPException(status_code=404, detail="Audit session not found")
    questions = await get_questions(audit_id)
    completed = sum(1 for q in questions if q["status"] == "completed")
    return {
        **session,
        "question_count": len(questions),
        "completed_count": completed,
    }


@router.get("/audit/{audit_id}/questions")
async def get_audit_questions(audit_id: str, status: str | None = None):
    session = await get_audit_session(audit_id)
    if not session:
        raise HTTPException(status_code=404, detail="Audit session not found")
    questions = await get_questions(audit_id, status=status)
    return {"questions": questions}
