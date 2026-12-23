# utils/db/migrate_add_games_limit.py
import aiosqlite
import asyncio

async def add_games_limit_columns():
    db_path = 'database/users.db'
    
    async with aiosqlite.connect(db_path) as conn:
        # Добавляем колонку daily_games
        try:
            await conn.execute("ALTER TABLE users ADD COLUMN daily_games INTEGER DEFAULT 0")
            print("✅ Добавлена колонка daily_games")
        except:
            print("ℹ️ Колонка daily_games уже существует")
        
        # Добавляем колонку last_game_date
        try:
            await conn.execute("ALTER TABLE users ADD COLUMN last_game_date TEXT")
            print("✅ Добавлена колонка last_game_date")
        except:
            print("ℹ️ Колонка last_game_date уже существует")
        
        await conn.commit()

if __name__ == "__main__":
    asyncio.run(add_games_limit_columns())
    input("\nНажмите Enter для выхода...")