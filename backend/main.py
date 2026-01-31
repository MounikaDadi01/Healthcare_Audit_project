import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.models.database import init_db
from backend.services.vector_store import init_vector_store
from backend.services.embeddings import load_embedding_model
from backend.routers import audit, analysis, policies, settings, rag_debug

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    load_embedding_model()
    init_vector_store()
    yield


app = FastAPI(
    title="Healthcare Compliance Audit",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(audit.router, prefix="/api", tags=["audit"])
app.include_router(analysis.router, prefix="/api", tags=["analysis"])
app.include_router(policies.router, prefix="/api", tags=["policies"])
app.include_router(settings.router, prefix="/api", tags=["settings"])
app.include_router(rag_debug.router, prefix="/api", tags=["rag-debug"])
