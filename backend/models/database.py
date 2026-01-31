import aiosqlite
import json
from backend.config import settings

_db_path = settings.sqlite_db_path

SCHEMA = """
CREATE TABLE IF NOT EXISTS audit_sessions (
    id TEXT PRIMARY KEY,
    filename TEXT NOT NULL,
    upload_path TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status TEXT DEFAULT 'uploaded'
);

CREATE TABLE IF NOT EXISTS audit_questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    audit_id TEXT NOT NULL REFERENCES audit_sessions(id),
    question_number INTEGER NOT NULL,
    question_text TEXT NOT NULL,
    reference TEXT,
    status TEXT DEFAULT 'pending',
    compliance TEXT,
    confidence REAL,
    citation TEXT,
    evidence_snippets TEXT,
    source_policies TEXT,
    reasoning TEXT,
    analyzed_at TIMESTAMP,
    user_override TEXT,
    override_note TEXT,
    UNIQUE(audit_id, question_number)
);

CREATE TABLE IF NOT EXISTS policy_index_status (
    id INTEGER PRIMARY KEY DEFAULT 1,
    total_files INTEGER DEFAULT 0,
    indexed_files INTEGER DEFAULT 0,
    total_chunks INTEGER DEFAULT 0,
    status TEXT DEFAULT 'not_started',
    started_at TIMESTAMP,
    completed_at TIMESTAMP
);
"""


async def get_db() -> aiosqlite.Connection:
    db = await aiosqlite.connect(_db_path)
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA journal_mode=WAL")
    return db


async def init_db():
    db = await get_db()
    try:
        await db.executescript(SCHEMA)
        # Migration: add followup_context column if it doesn't exist
        try:
            await db.execute("ALTER TABLE audit_questions ADD COLUMN followup_context TEXT")
            await db.commit()
        except Exception:
            pass  # Column already exists
        await db.commit()
    finally:
        await db.close()


async def create_audit_session(session_id: str, filename: str, upload_path: str):
    db = await get_db()
    try:
        await db.execute(
            "INSERT INTO audit_sessions (id, filename, upload_path) VALUES (?, ?, ?)",
            (session_id, filename, upload_path),
        )
        await db.commit()
    finally:
        await db.close()


async def insert_questions(audit_id: str, questions: list[dict]):
    db = await get_db()
    try:
        await db.executemany(
            "INSERT INTO audit_questions (audit_id, question_number, question_text, reference) VALUES (?, ?, ?, ?)",
            [(audit_id, q["question_number"], q["question_text"], q["reference"]) for q in questions],
        )
        await db.commit()
    finally:
        await db.close()


async def get_audit_session(audit_id: str) -> dict | None:
    db = await get_db()
    try:
        cursor = await db.execute("SELECT * FROM audit_sessions WHERE id = ?", (audit_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None
    finally:
        await db.close()


async def get_questions(audit_id: str, status: str | None = None) -> list[dict]:
    db = await get_db()
    try:
        if status:
            cursor = await db.execute(
                "SELECT * FROM audit_questions WHERE audit_id = ? AND status = ? ORDER BY question_number",
                (audit_id, status),
            )
        else:
            cursor = await db.execute(
                "SELECT * FROM audit_questions WHERE audit_id = ? ORDER BY question_number",
                (audit_id,),
            )
        rows = await cursor.fetchall()
        results = []
        for row in rows:
            d = dict(row)
            if d.get("evidence_snippets"):
                d["evidence_snippets"] = json.loads(d["evidence_snippets"])
            if d.get("source_policies"):
                d["source_policies"] = json.loads(d["source_policies"])
            if d.get("followup_context"):
                d["followup_context"] = json.loads(d["followup_context"])
            results.append(d)
        return results
    finally:
        await db.close()


async def update_question_result(
    audit_id: str,
    question_number: int,
    compliance: str,
    confidence: float,
    citation: str,
    evidence_snippets: list[dict],
    source_policies: list[str],
    reasoning: str,
):
    db = await get_db()
    try:
        await db.execute(
            """UPDATE audit_questions
            SET status = 'completed', compliance = ?, confidence = ?, citation = ?,
                evidence_snippets = ?, source_policies = ?, reasoning = ?,
                analyzed_at = CURRENT_TIMESTAMP
            WHERE audit_id = ? AND question_number = ?""",
            (
                compliance,
                confidence,
                citation,
                json.dumps(evidence_snippets),
                json.dumps(source_policies),
                reasoning,
                audit_id,
                question_number,
            ),
        )
        await db.commit()
    finally:
        await db.close()


async def update_question_status(audit_id: str, question_number: int, status: str):
    db = await get_db()
    try:
        await db.execute(
            "UPDATE audit_questions SET status = ? WHERE audit_id = ? AND question_number = ?",
            (status, audit_id, question_number),
        )
        await db.commit()
    finally:
        await db.close()


async def update_audit_status(audit_id: str, status: str):
    db = await get_db()
    try:
        await db.execute(
            "UPDATE audit_sessions SET status = ? WHERE id = ?",
            (status, audit_id),
        )
        await db.commit()
    finally:
        await db.close()


async def update_index_status(total_files: int, indexed_files: int, total_chunks: int, status: str):
    db = await get_db()
    try:
        await db.execute(
            """INSERT INTO policy_index_status (id, total_files, indexed_files, total_chunks, status, started_at, completed_at)
            VALUES (1, ?, ?, ?, ?, CURRENT_TIMESTAMP, CASE WHEN ? IN ('ready', 'error') THEN CURRENT_TIMESTAMP ELSE NULL END)
            ON CONFLICT(id) DO UPDATE SET
                total_files = excluded.total_files,
                indexed_files = excluded.indexed_files,
                total_chunks = excluded.total_chunks,
                status = excluded.status,
                started_at = CASE WHEN excluded.status = 'indexing' THEN CURRENT_TIMESTAMP ELSE policy_index_status.started_at END,
                completed_at = CASE WHEN excluded.status IN ('ready', 'error') THEN CURRENT_TIMESTAMP ELSE NULL END
            """,
            (total_files, indexed_files, total_chunks, status, status),
        )
        await db.commit()
    finally:
        await db.close()


async def get_index_status() -> dict:
    db = await get_db()
    try:
        cursor = await db.execute("SELECT * FROM policy_index_status WHERE id = 1")
        row = await cursor.fetchone()
        if row:
            return dict(row)
        return {"status": "not_started", "total_files": 0, "indexed_files": 0, "total_chunks": 0}
    finally:
        await db.close()


async def update_question_override(audit_id: str, question_number: int, user_override: str, override_note: str = ""):
    """Update a question with user's manual compliance override."""
    db = await get_db()
    try:
        await db.execute(
            """UPDATE audit_questions
            SET user_override = ?, override_note = ?
            WHERE audit_id = ? AND question_number = ?""",
            (user_override, override_note, audit_id, question_number),
        )
        await db.commit()
    finally:
        await db.close()


async def update_question_followup_context(audit_id: str, question_number: int, followup_context: list[dict]):
    """Store accumulated follow-up Q&A pairs as JSON."""
    db = await get_db()
    try:
        await db.execute(
            """UPDATE audit_questions
            SET followup_context = ?
            WHERE audit_id = ? AND question_number = ?""",
            (json.dumps(followup_context), audit_id, question_number),
        )
        await db.commit()
    finally:
        await db.close()


async def get_question_followup_context(audit_id: str, question_number: int) -> list[dict]:
    """Retrieve follow-up Q&A history for a question."""
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT followup_context FROM audit_questions WHERE audit_id = ? AND question_number = ?",
            (audit_id, question_number),
        )
        row = await cursor.fetchone()
        if row and row[0]:
            return json.loads(row[0])
        return []
    finally:
        await db.close()


async def bulk_override_partial(audit_id: str, override_value: str):
    """Bulk update all partial questions to a specific override value."""
    db = await get_db()
    try:
        await db.execute(
            """UPDATE audit_questions
            SET user_override = ?, override_note = 'Auto-assigned from partial review'
            WHERE audit_id = ? AND compliance = 'partial' AND user_override IS NULL""",
            (override_value, audit_id),
        )
        await db.commit()
    finally:
        await db.close()
