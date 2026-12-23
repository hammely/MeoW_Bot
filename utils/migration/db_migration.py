# utils/db_migration.py
import aiosqlite
import asyncio

async def update_database():
    """Обновляет структуру базы данных"""
    db_path = 'database/users.db'
    
    async with aiosqlite.connect(db_path) as db:
        # Добавляем колонку reputation в users
        try:
            await db.execute("ALTER TABLE users ADD COLUMN reputation INTEGER DEFAULT 0")
            print("✅ Добавлена колонка reputation в users")
        except:
            print("ℹ️ Колонка reputation уже существует")
        
        # Добавляем колонку reward_reputation в levels
        try:
            await db.execute("ALTER TABLE levels ADD COLUMN reward_reputation INTEGER DEFAULT 0")
            print("✅ Добавлена колонка reward_reputation в levels")
        except:
            print("ℹ️ Колонка reward_reputation уже существует")
        
        # Создаем таблицу для наказаний
        await db.execute('''
            CREATE TABLE IF NOT EXISTS punishments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                moderator_id INTEGER NOT NULL,
                type TEXT NOT NULL,
                reason TEXT,
                duration INTEGER,
                time INTEGER NOT NULL,
                expires INTEGER
            )
        ''')
        print("✅ Таблица punishments создана/проверена")
        
        await db.commit()

if __name__ == "__main__":
    asyncio.run(update_database())