import asyncio
from pathlib import Path
from fastapi import APIRouter, BackgroundTasks
from backend.config import settings
from backend.services.indexing import scan_policy_files, index_all_policies
from backend.services.vector_store import get_collection_count
from backend.models.database import get_index_status, update_index_status

router = APIRouter()


@router.get("/policies")
async def list_policies():
    files = scan_policy_files(settings.policy_pdf_dir)
    categories = {}
    for f in files:
        cat = f["category"]
        if cat not in categories:
            categories[cat] = 0
        categories[cat] += 1

    return {
        "total": len(files),
        "categories": [{"name": k, "count": v} for k, v in sorted(categories.items())],
        "indexed_chunks": get_collection_count(),
    }


@router.get("/policies/status")
async def policy_status():
    idx_status = await get_index_status()
    chunk_count = get_collection_count()
    return {
        **idx_status,
        "chunk_count": chunk_count,
    }


@router.post("/policies/index")
async def trigger_index(background_tasks: BackgroundTasks):
    await update_index_status(0, 0, 0, "indexing")

    def _run():
        def progress_cb(current, total, filename):
            pass  # Could update DB here for granular progress

        result = index_all_policies(reset=True, progress_callback=progress_cb)

        import asyncio
        loop = asyncio.new_event_loop()
        loop.run_until_complete(
            update_index_status(
                result["total_files"],
                result["indexed_files"],
                result["total_chunks"],
                "ready" if result["errors"] == 0 else "ready_with_errors",
            )
        )
        loop.close()

    background_tasks.add_task(asyncio.to_thread, _run)
    return {"status": "indexing_started"}
