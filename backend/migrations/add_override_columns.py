"""
Migration: Add user_override and override_note columns to audit_questions table
"""
import aiosqlite
import asyncio
from backend.config import settings


async def migrate():
    db = await aiosqlite.connect(settings.sqlite_db_path)
    try:
        # Check if columns already exist
        cursor = await db.execute("PRAGMA table_info(audit_questions)")
        columns = await cursor.fetchall()
        column_names = [col[1] for col in columns]

        if "user_override" not in column_names:
            print("Adding user_override column...")
            await db.execute("ALTER TABLE audit_questions ADD COLUMN user_override TEXT")
            await db.commit()
            print("Added user_override column")
        else:
            print("user_override column already exists")

        if "override_note" not in column_names:
            print("Adding override_note column...")
            await db.execute("ALTER TABLE audit_questions ADD COLUMN override_note TEXT")
            await db.commit()
            print("Added override_note column")
        else:
            print("override_note column already exists")

        print("Migration complete!")
    finally:
        await db.close()


if __name__ == "__main__":
    asyncio.run(migrate())
