# Healthcare Audit

A web application for healthcare compliance auditing. Upload audit questionnaire PDFs, extract questions, and automatically evaluate whether organizational policies meet regulatory requirements using AI-powered analysis with RAG (Retrieval-Augmented Generation).

## Features

- **PDF Upload & Extraction** -- Upload audit questionnaire PDFs and automatically extract structured questions
- **AI-Powered Compliance Analysis** -- Uses LLM + RAG to determine whether policy documents satisfy each requirement
- **Policy Indexing** -- Indexes policy PDFs into a vector store for semantic retrieval
- **Evidence Linking** -- Surfaces relevant policy excerpts as evidence for each compliance determination
- **Interactive Review Workflow** -- Review, override, and annotate AI-generated audit results

## Tech Stack

**Backend**
- Python / FastAPI
- Sentence Transformers (all-MiniLM-L6-v2) for embeddings
- ChromaDB for vector storage
- LiteLLM (Gemini) for LLM integration
- PyMuPDF for PDF extraction
- SQLite (aiosqlite) for persistence

**Frontend**
- React 19 / TypeScript
- Vite
- Tailwind CSS
- React Router

## Setup

### Prerequisites

- Python 3.11+
- Node.js 18+

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Frontend

```bash
cd frontend
npm install
```

### Environment Variables

Create a `.env` file in the project root:

```
GEMINI_API_KEY=your_api_key_here
```

### Running

```bash
# Backend (from project root)
source backend/venv/bin/activate
uvicorn backend.main:app --host 0.0.0.0 --port 8030

# Frontend (from frontend/)
npm run dev -- --host 0.0.0.0 --port 3030
```

Or use the start script:

```bash
./scripts/start.sh
```

The app will be available at:
- Frontend: http://localhost:3030
- Backend API: http://localhost:8030
- API Docs: http://localhost:8030/docs

## Author

**MounikaDadi01**
