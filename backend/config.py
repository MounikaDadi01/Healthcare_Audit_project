from pydantic_settings import BaseSettings
import os

class Settings(BaseSettings):
    # Server
    backend_port: int = 8030
    frontend_port: int = 3030

    # Paths
    policy_pdf_dir: str = "/home/opc/MounikaDadi/readily_takehome/Public Policies"
    upload_dir: str = "/home/opc/MounikaDadi/backend/data/uploads"
    chroma_persist_dir: str = "/home/opc/MounikaDadi/backend/data/chroma_db"
    sqlite_db_path: str = "/home/opc/MounikaDadi/backend/data/app.db"

    # LLM
    llm_provider: str = "gemini"
    llm_model: str = "gemini-3-flash-preview"
    openai_api_key: str = ""
    gemini_api_key: str = ""

    # RAG
    embedding_model: str = "all-MiniLM-L6-v2"
    chunk_size: int = 4000
    chunk_overlap: int = 400
    retrieval_top_k: int = 10

    # ChromaDB
    collection_name: str = "policy_chunks"

    model_config = {"env_file": "/home/opc/MounikaDadi/.env", "env_file_encoding": "utf-8"}

settings = Settings()
