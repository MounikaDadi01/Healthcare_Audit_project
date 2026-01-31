import json
import asyncio
import logging
from fastapi import APIRouter, HTTPException, BackgroundTasks
from sse_starlette.sse import EventSourceResponse
from backend.models.schemas import AnalyzeRequest, QuestionOverrideRequest, BulkOverrideRequest, FollowupAnswerRequest
from backend.models.database import (
    get_audit_session,
    get_questions,
    update_question_result,
    update_question_status,
    update_audit_status,
    update_question_override,
    bulk_override_partial,
    update_question_followup_context,
    get_question_followup_context,
)
from backend.services.compliance_analyzer import analyze_question, generate_followup_question, analyze_with_followup_context

logger = logging.getLogger(__name__)
router = APIRouter()

# In-memory progress tracking and cancellation
_progress_queues: dict[str, asyncio.Queue] = {}
_cancel_flags: dict[str, asyncio.Event] = {}

BATCH_SIZE = 10
MAX_CONCURRENT = 20


async def _analyze_single_question(
    audit_id: str,
    question: dict,
    category_filter: list[str] | None,
    queue: asyncio.Queue | None,
    semaphore: asyncio.Semaphore,
    progress_counter: dict,
) -> tuple[str, int, int, int, int]:
    """Analyze a single question with concurrency control."""
    qnum = question["question_number"]

    async with semaphore:
        try:
            await update_question_status(audit_id, qnum, "analyzing")

            progress_counter["completed"] += 1
            if queue:
                await queue.put({
                    "type": "progress",
                    "current": progress_counter["completed"],
                    "total": progress_counter["total"],
                    "question_number": qnum,
                })

            result = await analyze_question(
                {
                    "question_number": qnum,
                    "question_text": question["question_text"],
                    "reference": question["reference"],
                },
                category_filter=category_filter,
            )

            await update_question_result(
                audit_id=audit_id,
                question_number=qnum,
                compliance=result["compliance"],
                confidence=result["confidence"],
                citation=result["citation"],
                evidence_snippets=result["evidence_snippets"],
                source_policies=result["source_policies"],
                reasoning=result.get("reasoning", ""),
            )

            if queue:
                await queue.put({
                    "type": "question_result",
                    "question_number": qnum,
                    "compliance": result["compliance"],
                    "confidence": result["confidence"],
                    "citation": result["citation"][:200] if result["citation"] else "",
                    "source_policy": result.get("source_policy", ""),
                    "reasoning": result.get("reasoning", ""),
                })

            if result["compliance"] == "yes":
                return ("yes", 1, 0, 0)
            elif result["compliance"] == "no":
                return ("no", 0, 1, 0)
            else:
                return ("partial", 0, 0, 1)

        except Exception as e:
            logger.error(f"Error analyzing Q{qnum}: {e}")
            await update_question_status(audit_id, qnum, "error")
            if queue:
                await queue.put({
                    "type": "error",
                    "question_number": qnum,
                    "error": str(e),
                })
            return ("error", 0, 0, 0)


async def _run_analysis(audit_id: str, category_filter: list[str] | None = None):
    """Background task that analyzes questions in parallel batches with cancellation support."""
    queue = _progress_queues.get(audit_id)
    cancel_event = _cancel_flags.get(audit_id)
    questions = await get_questions(audit_id, status="pending")
    total = len(questions)

    if total == 0:
        if queue:
            await queue.put({"type": "complete", "total": 0, "met": 0, "not_met": 0, "partial": 0})
        return

    await update_audit_status(audit_id, "analyzing")

    semaphore = asyncio.Semaphore(MAX_CONCURRENT)
    progress_counter = {"completed": 0, "total": total}

    met = 0
    not_met = 0
    partial = 0
    cancelled = False

    # Process in batches for responsive cancellation
    for batch_start in range(0, total, BATCH_SIZE):
        # Check cancellation before starting each batch
        if cancel_event and cancel_event.is_set():
            cancelled = True
            logger.info(f"Analysis stopped for audit {audit_id} at question {batch_start}/{total}")
            break

        batch = questions[batch_start:batch_start + BATCH_SIZE]
        tasks = [
            _analyze_single_question(audit_id, q, category_filter, queue, semaphore, progress_counter)
            for q in batch
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for r in results:
            if isinstance(r, tuple):
                met += r[1]
                not_met += r[2]
                partial += r[3]

    # Clean up cancel flag
    _cancel_flags.pop(audit_id, None)

    if cancelled:
        await update_audit_status(audit_id, "stopped")
        if queue:
            await queue.put({
                "type": "stopped",
                "total": total,
                "met": met,
                "not_met": not_met,
                "partial": partial,
                "analyzed": progress_counter["completed"],
            })
    else:
        await update_audit_status(audit_id, "completed")
        if queue:
            await queue.put({
                "type": "complete",
                "total": total,
                "met": met,
                "not_met": not_met,
                "partial": partial,
            })


@router.post("/audit/{audit_id}/analyze")
async def start_analysis(
    audit_id: str,
    body: AnalyzeRequest | None = None,
    background_tasks: BackgroundTasks = BackgroundTasks(),
):
    session = await get_audit_session(audit_id)
    if not session:
        raise HTTPException(status_code=404, detail="Audit session not found")

    _progress_queues[audit_id] = asyncio.Queue()
    _cancel_flags[audit_id] = asyncio.Event()
    category_filter = body.policy_categories if body else None
    background_tasks.add_task(_run_analysis, audit_id, category_filter)

    return {"status": "started", "audit_id": audit_id}


@router.post("/audit/{audit_id}/stop-analysis")
async def stop_analysis(audit_id: str):
    """Stop a running analysis. The current batch will finish, then analysis halts."""
    if audit_id not in _cancel_flags:
        raise HTTPException(status_code=404, detail="No active analysis for this audit")

    _cancel_flags[audit_id].set()
    return {"status": "stopping", "audit_id": audit_id}


@router.get("/audit/{audit_id}/stream")
async def stream_progress(audit_id: str):
    queue = _progress_queues.get(audit_id)
    if not queue:
        raise HTTPException(status_code=404, detail="No active analysis for this audit")

    async def event_generator():
        while True:
            try:
                event = await asyncio.wait_for(queue.get(), timeout=120)
                yield {"event": event["type"], "data": json.dumps(event)}
                if event["type"] in ("complete", "stopped"):
                    _progress_queues.pop(audit_id, None)
                    break
            except asyncio.TimeoutError:
                yield {"event": "ping", "data": "{}"}

    return EventSourceResponse(event_generator())


@router.post("/audit/{audit_id}/questions/{question_number}/reanalyze")
async def reanalyze_question(
    audit_id: str,
    question_number: int,
    body: AnalyzeRequest | None = None,
):
    session = await get_audit_session(audit_id)
    if not session:
        raise HTTPException(status_code=404, detail="Audit session not found")

    questions = await get_questions(audit_id)
    question = next((q for q in questions if q["question_number"] == question_number), None)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    await update_question_status(audit_id, question_number, "analyzing")

    category_filter = body.policy_categories if body else None
    result = await analyze_question(
        {
            "question_number": question_number,
            "question_text": question["question_text"],
            "reference": question["reference"],
        },
        category_filter=category_filter,
    )

    await update_question_result(
        audit_id=audit_id,
        question_number=question_number,
        compliance=result["compliance"],
        confidence=result["confidence"],
        citation=result["citation"],
        evidence_snippets=result["evidence_snippets"],
        source_policies=result["source_policies"],
        reasoning=result.get("reasoning", ""),
    )

    return result


@router.get("/audit/{audit_id}/partial-questions")
async def get_partial_questions(audit_id: str):
    """Get all questions with 'partial' compliance status for manual review."""
    session = await get_audit_session(audit_id)
    if not session:
        raise HTTPException(status_code=404, detail="Audit session not found")

    all_questions = await get_questions(audit_id)
    partial_questions = [q for q in all_questions if q.get("compliance") == "partial"]

    return {
        "audit_id": audit_id,
        "total_partial": len(partial_questions),
        "questions": partial_questions,
    }


@router.put("/audit/{audit_id}/questions/{question_number}/override")
async def override_question(
    audit_id: str,
    question_number: int,
    body: QuestionOverrideRequest,
):
    """Update a question with user's manual compliance override."""
    session = await get_audit_session(audit_id)
    if not session:
        raise HTTPException(status_code=404, detail="Audit session not found")

    questions = await get_questions(audit_id)
    question = next((q for q in questions if q["question_number"] == question_number), None)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    # Validate override value
    if body.user_override not in ["yes", "no"]:
        raise HTTPException(status_code=400, detail="Override must be 'yes' or 'no'")

    await update_question_override(
        audit_id=audit_id,
        question_number=question_number,
        user_override=body.user_override,
        override_note=body.override_note,
    )

    return {"status": "updated", "question_number": question_number}


@router.post("/audit/{audit_id}/bulk-override-partial")
async def bulk_override_partial_questions(
    audit_id: str,
    body: BulkOverrideRequest,
):
    """Auto-assign all unanswered partial questions to specified override value."""
    session = await get_audit_session(audit_id)
    if not session:
        raise HTTPException(status_code=404, detail="Audit session not found")

    # Validate override value
    if body.override_value not in ["yes", "no"]:
        raise HTTPException(status_code=400, detail="Override must be 'yes' or 'no'")

    await bulk_override_partial(audit_id, body.override_value)

    return {"status": "updated", "message": f"All partial questions auto-assigned to '{body.override_value}'"}


@router.post("/audit/{audit_id}/generate-followups")
async def generate_followups(audit_id: str):
    """Generate AI follow-up questions for all partial compliance questions."""
    session = await get_audit_session(audit_id)
    if not session:
        raise HTTPException(status_code=404, detail="Audit session not found")

    all_questions = await get_questions(audit_id)
    partial_questions = [q for q in all_questions if q.get("compliance") == "partial"]

    if not partial_questions:
        return {"audit_id": audit_id, "total_partial": 0, "questions": []}

    questions_with_followups = []
    for q in partial_questions:
        try:
            followup = await generate_followup_question(
                question={
                    "question_number": q["question_number"],
                    "question_text": q["question_text"],
                    "reference": q.get("reference", ""),
                },
                original_reasoning=q.get("reasoning", ""),
            )
            questions_with_followups.append({
                "question_number": q["question_number"],
                "question_text": q["question_text"],
                "reference": q.get("reference", ""),
                "reasoning": q.get("reasoning", ""),
                "citation": q.get("citation", ""),
                "confidence": q.get("confidence"),
                "source_policies": q.get("source_policies", []),
                "followup_question": followup,
            })
        except Exception as e:
            logger.error(f"Failed to generate followup for Q{q['question_number']}: {e}")

    return {
        "audit_id": audit_id,
        "total_partial": len(questions_with_followups),
        "questions": questions_with_followups,
    }


@router.post("/audit/{audit_id}/questions/{question_number}/followup")
async def submit_followup(
    audit_id: str,
    question_number: int,
    body: FollowupAnswerRequest,
):
    """Submit a follow-up answer and re-analyze the question with new context."""
    session = await get_audit_session(audit_id)
    if not session:
        raise HTTPException(status_code=404, detail="Audit session not found")

    questions = await get_questions(audit_id)
    question = next((q for q in questions if q["question_number"] == question_number), None)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    # Load existing follow-up context
    existing_context = await get_question_followup_context(audit_id, question_number)

    # Append the new Q&A pair
    existing_context.append({
        "followup_question": body.followup_question,
        "user_answer": body.answer,
    })

    # Save updated context
    await update_question_followup_context(audit_id, question_number, existing_context)

    # Re-analyze with follow-up context
    result = await analyze_with_followup_context(
        question={
            "question_number": question_number,
            "question_text": question["question_text"],
            "reference": question.get("reference", ""),
        },
        followup_context=existing_context,
    )

    # Save updated result
    await update_question_result(
        audit_id=audit_id,
        question_number=question_number,
        compliance=result["compliance"],
        confidence=result["confidence"],
        citation=result["citation"],
        evidence_snippets=result["evidence_snippets"],
        source_policies=result["source_policies"],
        reasoning=result.get("reasoning", ""),
    )

    # If still partial, generate a new follow-up question
    new_followup = None
    if result["compliance"] == "partial":
        new_followup = await generate_followup_question(
            question={
                "question_number": question_number,
                "question_text": question["question_text"],
                "reference": question.get("reference", ""),
            },
            original_reasoning=result.get("reasoning", ""),
        )

    return {
        "compliance": result["compliance"],
        "confidence": result["confidence"],
        "citation": result["citation"],
        "reasoning": result.get("reasoning", ""),
        "source_policies": result.get("source_policies", []),
        "followup_question": new_followup,
        "followup_round": len(existing_context),
    }
