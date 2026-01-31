import os
import logging
from pathlib import Path
from backend.services.pdf_extractor import extract_pages
from backend.services.chunker import chunk_policy_document
from backend.services.vector_store import add_chunks, get_collection_count, reset_collection, persist_store
from backend.config import settings

logger = logging.getLogger(__name__)


def scan_policy_files(policy_dir: str) -> list[dict]:
    """Scan the policy directory and return a list of policy file info."""
    files = []
    base = Path(policy_dir)
    for category_dir in sorted(base.iterdir()):
        if not category_dir.is_dir():
            continue
        category = category_dir.name
        for pdf_file in sorted(category_dir.glob("*.pdf")):
            files.append({
                "path": str(pdf_file),
                "filename": pdf_file.name,
                "category": category,
            })
    return files


def index_single_policy(policy_info: dict) -> int:
    """Extract, chunk, and index a single policy PDF. Returns chunk count."""
    try:
        pages = extract_pages(policy_info["path"])
        chunks = chunk_policy_document(
            pages,
            source_file=policy_info["filename"],
            category=policy_info["category"],
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
        )
        if chunks:
            add_chunks(chunks)
        return len(chunks)
    except Exception as e:
        logger.error(f"Failed to index {policy_info['path']}: {e}")
        return 0


def index_all_policies(
    policy_dir: str | None = None,
    progress_callback=None,
    reset: bool = False,
) -> dict:
    """Index all policy PDFs from the given directory.

    Args:
        policy_dir: Path to the policy directory. Defaults to config value.
        progress_callback: Optional callback(current, total, filename) for progress.
        reset: If True, reset the collection before indexing.

    Returns:
        Summary dict with counts.
    """
    if policy_dir is None:
        policy_dir = settings.policy_pdf_dir

    if reset:
        reset_collection()

    files = scan_policy_files(policy_dir)
    total = len(files)
    total_chunks = 0
    indexed = 0
    errors = 0

    logger.info(f"Indexing {total} policy PDFs from {policy_dir}")

    for i, policy_info in enumerate(files):
        if progress_callback:
            progress_callback(i, total, policy_info["filename"])

        chunk_count = index_single_policy(policy_info)
        if chunk_count > 0:
            indexed += 1
            total_chunks += chunk_count
        else:
            errors += 1

    persist_store()
    logger.info(f"Indexing complete: {indexed}/{total} files, {total_chunks} chunks, {errors} errors")

    return {
        "total_files": total,
        "indexed_files": indexed,
        "total_chunks": total_chunks,
        "errors": errors,
    }
