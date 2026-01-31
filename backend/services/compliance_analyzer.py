import json
import re
import asyncio
import logging
from backend.services.vector_store import query_chunks
from backend.services import llm_adapter
from backend.prompts.compliance import COMPLIANCE_PROMPT
from backend.prompts.followup import FOLLOWUP_QUESTION_PROMPT, FOLLOWUP_REANALYZE_PROMPT
from backend.config import settings

logger = logging.getLogger(__name__)


def _format_evidence(chunks: list[dict]) -> str:
    parts = []
    for i, chunk in enumerate(chunks, 1):
        meta = chunk["metadata"]
        parts.append(
            f"[Excerpt {i} - Source: {meta['source_file']}, Page {meta['page_number']}]\n{chunk['text']}"
        )
    return "\n\n---\n\n".join(parts)


def _parse_llm_response(response_text: str) -> dict:
    """Parse JSON from the LLM response, handling markdown code blocks."""
    text = response_text.strip()

    # Try multiple extraction strategies
    extraction_attempts = [
        # Strategy 1: Markdown code block
        lambda t: re.search(r'```(?:json)?\s*(\{.*?\})\s*```', t, re.DOTALL),
        # Strategy 2: Raw JSON object (greedy)
        lambda t: re.search(r'\{.*\}', t, re.DOTALL),
        # Strategy 3: JSON object after any text
        lambda t: re.search(r'(?:^|\n)\s*(\{[^{]*"compliance".*?\})\s*(?:\n|$)', t, re.DOTALL),
    ]

    json_text = text
    for strategy in extraction_attempts:
        match = strategy(text)
        if match:
            json_text = match.group(1) if match.lastindex else match.group(0)
            break

    try:
        result = json.loads(json_text)

        # Validate required fields
        compliance = result.get("compliance", "no")
        if compliance not in ["yes", "no", "partial"]:
            logger.warning(f"Invalid compliance value: {compliance}, defaulting to 'no'")
            compliance = "no"

        confidence = float(result.get("confidence", 0.5))
        # Clamp confidence to valid range
        confidence = max(0.3, min(1.0, confidence))

        return {
            "compliance": compliance,
            "confidence": confidence,
            "citation": result.get("citation", ""),
            "source_policy": result.get("source_policy", ""),
            "page_number": result.get("page_number"),
            "reasoning": result.get("reasoning", ""),
        }
    except (json.JSONDecodeError, ValueError) as e:
        logger.error(f"Failed to parse LLM response after all attempts: {e}")
        logger.error(f"Full response text: {response_text}")
        return {
            "compliance": "partial",
            "confidence": 0.3,
            "citation": "",
            "source_policy": "",
            "page_number": None,
            "reasoning": f"Could not parse LLM response: {str(e)}",
            "_parse_failed": True,
        }


async def analyze_question(
    question: dict,
    category_filter: list[str] | None = None,
    max_parse_retries: int = 3,
) -> dict:
    """Analyze a single audit question against the policy vector store.

    Retries the full LLM call if the response can't be parsed.
    """
    # Retrieve relevant policy chunks
    chunks = query_chunks(
        query_text=question["question_text"],
        top_k=settings.retrieval_top_k,
        category_filter=category_filter,
    )

    if not chunks:
        return {
            "compliance": "partial",
            "confidence": 0.3,
            "citation": "",
            "source_policy": "",
            "page_number": None,
            "reasoning": "No relevant policy documents found in the index.",
            "evidence_snippets": [],
            "source_policies": [],
        }

    evidence_text = _format_evidence(chunks)

    prompt = COMPLIANCE_PROMPT.format(
        number=question["question_number"],
        question_text=question["question_text"],
        reference=question["reference"],
        evidence_chunks=evidence_text,
    )

    evidence_snippets = [
        {
            "text": c["text"][:500],
            "source_file": c["metadata"]["source_file"],
            "page_number": c["metadata"]["page_number"],
            "category": c["metadata"]["category"],
        }
        for c in chunks
    ]
    source_policies = list({c["metadata"]["source_file"] for c in chunks})

    last_error = None
    for attempt in range(max_parse_retries):
        try:
            response_text = await llm_adapter.complete(prompt)
        except Exception as e:
            logger.error(f"Q{question['question_number']} - LLM call failed (attempt {attempt + 1}/{max_parse_retries}): {e}")
            last_error = e
            if attempt < max_parse_retries - 1:
                await asyncio.sleep(2)
                continue
            break

        logger.info(f"Q{question['question_number']} - LLM response length: {len(response_text)} chars (attempt {attempt + 1})")
        logger.debug(f"Q{question['question_number']} - Raw LLM response: {response_text[:500]}")
        result = _parse_llm_response(response_text)

        # If parse succeeded, accept the result
        if not result.get("_parse_failed"):
            result.pop("_parse_failed", None)
            result["evidence_snippets"] = evidence_snippets
            result["source_policies"] = source_policies
            return result

        # Parse failed — retry
        logger.warning(f"Q{question['question_number']} - LLM returned unparseable response (attempt {attempt + 1}/{max_parse_retries}), retrying...")
        if attempt < max_parse_retries - 1:
            await asyncio.sleep(1)

    # All retries exhausted — return partial as best guess
    logger.error(f"Q{question['question_number']} - All {max_parse_retries} parse retries exhausted")
    return {
        "compliance": "partial",
        "confidence": 0.3,
        "citation": "",
        "source_policy": "",
        "page_number": None,
        "reasoning": f"Could not determine compliance after {max_parse_retries} attempts: {str(last_error) if last_error else 'unparseable response'}",
        "evidence_snippets": evidence_snippets,
        "source_policies": source_policies,
    }


async def generate_followup_question(
    question: dict,
    original_reasoning: str,
) -> str:
    """Generate a targeted follow-up question for a partial compliance result."""
    chunks = query_chunks(
        query_text=question["question_text"],
        top_k=settings.retrieval_top_k,
    )

    # Build a concise evidence summary (top 3 chunks)
    evidence_parts = []
    for i, chunk in enumerate(chunks[:3], 1):
        meta = chunk["metadata"]
        evidence_parts.append(
            f"[{meta['source_file']}, Page {meta['page_number']}]: {chunk['text'][:300]}"
        )
    evidence_summary = "\n\n".join(evidence_parts) if evidence_parts else "No relevant evidence found."

    prompt = FOLLOWUP_QUESTION_PROMPT.format(
        number=question["question_number"],
        question_text=question["question_text"],
        reference=question.get("reference", ""),
        original_reasoning=original_reasoning,
        evidence_summary=evidence_summary,
    )

    try:
        response = await llm_adapter.complete(prompt, temperature=0.3)
        return response.strip()
    except Exception as e:
        logger.error(f"Failed to generate follow-up for Q{question['question_number']}: {e}")
        return f"Can you provide additional context about how your organization addresses this requirement: {question['question_text']}"


async def analyze_with_followup_context(
    question: dict,
    followup_context: list[dict],
    category_filter: list[str] | None = None,
    max_parse_retries: int = 3,
) -> dict:
    """Re-analyze a question with accumulated follow-up Q&A context.

    Retries the full LLM call if the response can't be parsed.
    """
    chunks = query_chunks(
        query_text=question["question_text"],
        top_k=settings.retrieval_top_k,
        category_filter=category_filter,
    )

    if not chunks:
        return {
            "compliance": "partial",
            "confidence": 0.3,
            "citation": "",
            "source_policy": "",
            "page_number": None,
            "reasoning": "No relevant policy documents found in the index.",
            "evidence_snippets": [],
            "source_policies": [],
        }

    evidence_text = _format_evidence(chunks)

    # Format the follow-up history
    history_parts = []
    for i, entry in enumerate(followup_context, 1):
        history_parts.append(
            f"Follow-up #{i}:\n"
            f"  Question asked: {entry['followup_question']}\n"
            f"  Officer's response: {entry['user_answer']}"
        )
    followup_history = "\n\n".join(history_parts)

    prompt = FOLLOWUP_REANALYZE_PROMPT.format(
        number=question["question_number"],
        question_text=question["question_text"],
        reference=question.get("reference", ""),
        evidence_chunks=evidence_text,
        followup_history=followup_history,
    )

    evidence_snippets = [
        {
            "text": c["text"][:500],
            "source_file": c["metadata"]["source_file"],
            "page_number": c["metadata"]["page_number"],
            "category": c["metadata"]["category"],
        }
        for c in chunks
    ]
    source_policies = list({c["metadata"]["source_file"] for c in chunks})

    last_error = None
    for attempt in range(max_parse_retries):
        try:
            response_text = await llm_adapter.complete(prompt)
        except Exception as e:
            logger.error(f"Q{question['question_number']} - Follow-up re-analysis failed (attempt {attempt + 1}/{max_parse_retries}): {e}")
            last_error = e
            if attempt < max_parse_retries - 1:
                await asyncio.sleep(2)
                continue
            break

        logger.info(f"Q{question['question_number']} - Follow-up re-analysis response: {len(response_text)} chars (attempt {attempt + 1})")
        result = _parse_llm_response(response_text)

        if not result.get("_parse_failed"):
            result.pop("_parse_failed", None)
            result["evidence_snippets"] = evidence_snippets
            result["source_policies"] = source_policies
            return result

        logger.warning(f"Q{question['question_number']} - Follow-up re-analysis unparseable (attempt {attempt + 1}/{max_parse_retries}), retrying...")
        if attempt < max_parse_retries - 1:
            await asyncio.sleep(1)

    # All retries exhausted — return partial as best guess
    return {
        "compliance": "partial",
        "confidence": 0.3,
        "citation": "",
        "source_policy": "",
        "page_number": None,
        "reasoning": f"Could not determine compliance after {max_parse_retries} attempts: {str(last_error) if last_error else 'unparseable response'}",
        "evidence_snippets": evidence_snippets,
        "source_policies": source_policies,
    }
