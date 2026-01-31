"""RAG debug endpoints to inspect and validate the vector store retrieval."""
import os
import logging
from pathlib import Path
from collections import Counter
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from backend.services.vector_store import query_chunks, _store
from backend.models.database import get_audit_session, get_questions
from backend.config import settings

logger = logging.getLogger(__name__)
router = APIRouter()


class RAGQueryRequest(BaseModel):
    query: str
    top_k: int = 10
    category_filter: list[str] | None = None


@router.post("/rag/query")
async def rag_query(body: RAGQueryRequest):
    """Query the RAG vector store directly and return chunks with similarity scores."""
    chunks = query_chunks(
        query_text=body.query,
        top_k=body.top_k,
        category_filter=body.category_filter,
    )

    results = []
    for chunk in chunks:
        similarity = round(1 - chunk["distance"], 4)
        results.append({
            "text": chunk["text"],
            "similarity": similarity,
            "source_file": chunk["metadata"]["source_file"],
            "page_number": chunk["metadata"]["page_number"],
            "category": chunk["metadata"]["category"],
        })

    return {
        "query": body.query,
        "total_chunks_in_store": len(_store["documents"]),
        "results_returned": len(results),
        "results": results,
    }


@router.post("/rag/test-audit/{audit_id}")
async def test_audit_rag(audit_id: str):
    """Test all questions from an audit against the RAG without calling the LLM.

    For each question, retrieves the top-K chunks and reports:
    - Whether evidence was found
    - Similarity scores
    - Source documents
    - A quality grade based on similarity thresholds
    """
    session = await get_audit_session(audit_id)
    if not session:
        raise HTTPException(status_code=404, detail="Audit session not found")

    questions = await get_questions(audit_id)
    if not questions:
        raise HTTPException(status_code=404, detail="No questions found")

    top_k = settings.retrieval_top_k
    question_results = []

    for q in questions:
        chunks = query_chunks(
            query_text=q["question_text"],
            top_k=top_k,
        )

        if not chunks:
            question_results.append({
                "question_number": q["question_number"],
                "question_text": q["question_text"],
                "reference": q["reference"],
                "evidence_found": False,
                "grade": "NO_EVIDENCE",
                "top_similarity": 0,
                "avg_similarity": 0,
                "chunk_count": 0,
                "source_files": [],
                "chunks": [],
            })
            continue

        similarities = [round(1 - c["distance"], 4) for c in chunks]
        top_sim = max(similarities)
        avg_sim = round(sum(similarities) / len(similarities), 4)

        # Grade the retrieval quality
        if top_sim >= 0.6:
            grade = "STRONG"
        elif top_sim >= 0.4:
            grade = "MODERATE"
        elif top_sim >= 0.25:
            grade = "WEAK"
        else:
            grade = "VERY_WEAK"

        source_files = list({c["metadata"]["source_file"] for c in chunks})

        chunk_details = [
            {
                "text": c["text"][:300],
                "similarity": round(1 - c["distance"], 4),
                "source_file": c["metadata"]["source_file"],
                "page_number": c["metadata"]["page_number"],
            }
            for c in chunks[:5]  # Only first 5 for readability
        ]

        question_results.append({
            "question_number": q["question_number"],
            "question_text": q["question_text"],
            "reference": q["reference"],
            "evidence_found": True,
            "grade": grade,
            "top_similarity": top_sim,
            "avg_similarity": avg_sim,
            "chunk_count": len(chunks),
            "source_files": source_files,
            "chunks": chunk_details,
        })

    # Summary stats
    grades = Counter(r["grade"] for r in question_results)
    avg_top_sim = round(
        sum(r["top_similarity"] for r in question_results) / len(question_results), 4
    ) if question_results else 0

    return {
        "audit_id": audit_id,
        "total_questions": len(question_results),
        "total_chunks_in_store": len(_store["documents"]),
        "retrieval_top_k": top_k,
        "summary": {
            "strong": grades.get("STRONG", 0),
            "moderate": grades.get("MODERATE", 0),
            "weak": grades.get("WEAK", 0),
            "very_weak": grades.get("VERY_WEAK", 0),
            "no_evidence": grades.get("NO_EVIDENCE", 0),
            "avg_top_similarity": avg_top_sim,
        },
        "questions": question_results,
    }


@router.get("/rag/stats")
async def rag_stats():
    """Return stats about the current vector store."""
    total = len(_store["documents"])
    if total == 0:
        return {
            "total_chunks": 0,
            "unique_sources": 0,
            "sources": [],
            "categories": {},
        }

    source_counts = Counter(m["source_file"] for m in _store["metadatas"])
    category_counts = Counter(m["category"] for m in _store["metadatas"])

    sources = [
        {"file": name, "chunks": count}
        for name, count in source_counts.most_common()
    ]

    return {
        "total_chunks": total,
        "unique_sources": len(source_counts),
        "sources": sources,
        "categories": dict(category_counts),
    }


@router.get("/rag/pdf/{filename:path}")
async def serve_policy_pdf(filename: str):
    """Serve a policy PDF file for viewing in the browser."""
    # Sanitize: prevent directory traversal
    clean_name = os.path.basename(filename)
    if not clean_name.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are served")

    # Search all category subdirectories for the file
    policy_dir = Path(settings.policy_pdf_dir)
    for category_dir in policy_dir.iterdir():
        if category_dir.is_dir():
            candidate = category_dir / clean_name
            if candidate.is_file():
                return FileResponse(
                    path=str(candidate),
                    media_type="application/pdf",
                    filename=clean_name,
                )

    raise HTTPException(status_code=404, detail=f"PDF not found: {clean_name}")
