import aiosqlite
import json
from datetime import datetime
from pathlib import Path

DB_PATH = Path("./project_helper.db")

async def init_db():
    async with aiosqlite.connect(str(DB_PATH)) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                repo_url TEXT UNIQUE NOT NULL,
                repo_name TEXT NOT NULL,
                status TEXT DEFAULT 'pending',
                overview TEXT,
                tech_stack TEXT,
                directory_structure TEXT,
                core_modules TEXT,
                data_flow TEXT,
                design_patterns TEXT,
                reading_guide TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS chat_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (project_id) REFERENCES projects(id)
            )
        """)
        await db.commit()

async def get_project_by_url(repo_url: str):
    async with aiosqlite.connect(str(DB_PATH)) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM projects WHERE repo_url = ?", (repo_url,)
        ) as cursor:
            row = await cursor.fetchone()
            if row:
                return dict(row)
            return None

async def create_project(repo_url: str, repo_name: str):
    async with aiosqlite.connect(str(DB_PATH)) as db:
        cursor = await db.execute(
            "INSERT INTO projects (repo_url, repo_name, status) VALUES (?, ?, ?)",
            (repo_url, repo_name, "analyzing")
        )
        await db.commit()
        return cursor.lastrowid

async def update_project_analysis(project_id: int, analysis: dict):
    async with aiosqlite.connect(str(DB_PATH)) as db:
        await db.execute(
            """
            UPDATE projects SET
                status = ?,
                overview = ?,
                tech_stack = ?,
                directory_structure = ?,
                core_modules = ?,
                data_flow = ?,
                design_patterns = ?,
                reading_guide = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                "completed",
                analysis.get("overview", ""),
                analysis.get("tech_stack", ""),
                analysis.get("directory_structure", ""),
                analysis.get("core_modules", ""),
                analysis.get("data_flow", ""),
                analysis.get("design_patterns", ""),
                analysis.get("reading_guide", ""),
                datetime.now().isoformat(),
                project_id
            )
        )
        await db.commit()

async def get_chat_history(project_id: int):
    async with aiosqlite.connect(str(DB_PATH)) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM chat_history WHERE project_id = ? ORDER BY created_at",
            (project_id,)
        ) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

async def add_chat_message(project_id: int, role: str, content: str):
    async with aiosqlite.connect(str(DB_PATH)) as db:
        await db.execute(
            "INSERT INTO chat_history (project_id, role, content) VALUES (?, ?, ?)",
            (project_id, role, content)
        )
        await db.commit()
