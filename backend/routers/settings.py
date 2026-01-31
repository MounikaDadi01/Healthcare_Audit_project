from fastapi import APIRouter
from backend.config import settings
from backend.models.schemas import SettingsUpdate
from backend.services import llm_adapter
from backend.services.vector_store import get_collection_count

router = APIRouter()


@router.get("/settings")
async def get_settings():
    return {
        "llm_provider": settings.llm_provider,
        "llm_model": settings.llm_model,
        "has_openai_key": bool(settings.openai_api_key),
        "has_gemini_key": bool(settings.gemini_api_key),
    }


@router.put("/settings")
async def update_settings(body: SettingsUpdate):
    if body.llm_provider is not None:
        settings.llm_provider = body.llm_provider
    if body.llm_model is not None:
        settings.llm_model = body.llm_model
    if body.openai_api_key:
        settings.openai_api_key = body.openai_api_key
    if body.gemini_api_key:
        settings.gemini_api_key = body.gemini_api_key
    return {"status": "ok"}


@router.get("/health")
async def health():
    return {
        "status": "ok",
        "llm_provider": settings.llm_provider,
        "llm_model": settings.llm_model,
        "index_chunks": get_collection_count(),
    }


@router.post("/settings/test-llm")
async def test_llm():
    result = await llm_adapter.test_connection()
    return result
