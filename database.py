import aiosqlite

DB = "reports.db"

async def init_db():
    async with aiosqlite.connect(DB) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS reports (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                comment_id    TEXT,
                author        TEXT,
                text          TEXT,
                score         REAL,
                reasons       TEXT,
                deleted       INTEGER DEFAULT 0,
                timestamp     TEXT,
                created_at    TEXT DEFAULT (datetime('now'))
            )
        """)
        await db.commit()

async def save_report(d: dict):
    async with aiosqlite.connect(DB) as db:
        await db.execute(
            "INSERT INTO reports (comment_id,author,text,score,reasons,deleted,timestamp) VALUES (?,?,?,?,?,?,?)",
            (d["comment_id"], d["author"], d["text"], d["toxicity_score"],
             d["reasons"], 1 if d["deleted"] else 0, d["timestamp"]),
        )
        await db.commit()

async def get_reports(limit=50):
    async with aiosqlite.connect(DB) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM reports ORDER BY created_at DESC LIMIT ?", (limit,)
        ) as c:
            return [dict(r) for r in await c.fetchall()]