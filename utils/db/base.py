# utils/db/base.py
import aiosqlite
import os
from contextlib import asynccontextmanager


class DatabaseBase:
    def __init__(self, db_name='database/users.db'):
        self.db_name = db_name
        os.makedirs('database', exist_ok=True)

    @asynccontextmanager
    async def _connect(self):
        """Единообразное управление соединением: открытие -> использование -> закрытие"""
        conn = await aiosqlite.connect(self.db_name)
        await conn.execute("PRAGMA journal_mode=WAL")
        await conn.execute("PRAGMA busy_timeout=5000")
        await conn.execute("PRAGMA foreign_keys=ON")
        try:
            yield conn
        finally:
            await conn.close()

    async def execute(self, query: str, params: tuple = ()):
        async with self._connect() as db:
            async with db.cursor() as cursor:
                await cursor.execute(query, params)
                await db.commit()
                return await cursor.fetchall()

    async def fetchone(self, query: str, params: tuple = ()):
        async with self._connect() as db:
            async with db.cursor() as cursor:
                await cursor.execute(query, params)
                return await cursor.fetchone()

    async def fetchall(self, query: str, params: tuple = ()):
        async with self._connect() as db:
            async with db.cursor() as cursor:
                await cursor.execute(query, params)
                return await cursor.fetchall()

    async def execute_many(self, query: str, params_list: list):
        async with self._connect() as db:
            async with db.cursor() as cursor:
                await cursor.executemany(query, params_list)
                await db.commit()