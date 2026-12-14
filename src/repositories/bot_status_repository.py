from __future__ import annotations

from datetime import datetime

from database.connection import Database


class BotStatusRepository:
    def __init__(self, database: Database, monthly_limit: int):
        self.database = database
        self.monthly_limit = monthly_limit

    async def get_or_reset_month(self, now: datetime) -> dict:
        async with self.database.connect() as db:
            await db.execute(
                """
                INSERT INTO bot_status
                    (id, current_month, current_year, requests_used, monthly_limit, last_reset)
                VALUES (1, ?, ?, 0, ?, ?)
                ON CONFLICT(id) DO NOTHING
                """,
                (now.month, now.year, self.monthly_limit, now.isoformat()),
            )
            await db.execute(
                """
                UPDATE bot_status
                SET current_month = ?, current_year = ?, requests_used = 0,
                    monthly_limit = ?, last_reset = ?
                WHERE id = 1 AND (current_month != ? OR current_year != ?)
                """,
                (
                    now.month,
                    now.year,
                    self.monthly_limit,
                    now.isoformat(),
                    now.month,
                    now.year,
                ),
            )
            async with db.execute(
                "SELECT requests_used, monthly_limit FROM bot_status WHERE id = 1"
            ) as cursor:
                row = await cursor.fetchone()
            await db.commit()
        return {"requests_used": row[0], "monthly_limit": row[1]}

    async def consume_request(self, now: datetime) -> dict:
        async with self.database.connect() as db:
            await db.execute(
                """
                INSERT INTO bot_status
                    (id, current_month, current_year, requests_used, monthly_limit, last_reset)
                VALUES (1, ?, ?, 0, ?, ?)
                ON CONFLICT(id) DO NOTHING
                """,
                (now.month, now.year, self.monthly_limit, now.isoformat()),
            )
            await db.execute(
                """
                UPDATE bot_status
                SET current_month = ?, current_year = ?, requests_used = 0,
                    monthly_limit = ?, last_reset = ?
                WHERE id = 1 AND (current_month != ? OR current_year != ?)
                """,
                (
                    now.month,
                    now.year,
                    self.monthly_limit,
                    now.isoformat(),
                    now.month,
                    now.year,
                ),
            )
            await db.execute("UPDATE bot_status SET requests_used = requests_used + 1 WHERE id = 1")
            async with db.execute(
                "SELECT requests_used, monthly_limit FROM bot_status WHERE id = 1"
            ) as cursor:
                row = await cursor.fetchone()
            await db.commit()
        return {"requests_used": row[0], "monthly_limit": row[1]}
