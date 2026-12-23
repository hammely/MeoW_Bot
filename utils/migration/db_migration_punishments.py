# utils/db_migration_punishments.py
import aiosqlite
import asyncio

async def update_punishments_table():
    """Обновляет таблицу punishments, добавляя колонку auto"""
    db_path = 'database/users.db'
    
    async with aiosqlite.connect(db_path) as db:
        # Проверяем, существует ли колонка auto
        cursor = await db.execute("PRAGMA table_info(punishments)")
        columns = await cursor.fetchall()
        column_names = [col[1] for col in columns]
        
        if 'auto' not in column_names:
            try:
                # Добавляем колонку auto
                await db.execute("ALTER TABLE punishments ADD COLUMN auto BOOLEAN DEFAULT 0")
                print("✅ Добавлена колонка 'auto' в таблицу punishments")
            except Exception as e:
                print(f"❌ Ошибка при добавлении колонки: {e}")
        else:
            print("ℹ️ Колонка 'auto' уже существует")
        
        await db.commit()

async def create_punishments_table_if_not_exists():
    """Создает таблицу punishments, если её нет"""
    db_path = 'database/users.db'
    
    async with aiosqlite.connect(db_path) as db:
        await db.execute('''
            CREATE TABLE IF NOT EXISTS punishments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                moderator_id INTEGER NOT NULL,
                type TEXT NOT NULL,
                reason TEXT,
                duration INTEGER,
                time INTEGER NOT NULL,
                expires INTEGER,
                auto BOOLEAN DEFAULT 0
            )
        ''')
        await db.commit()
        print("✅ Таблица punishments создана/проверена")

async def main():
    print("🔄 Обновление базы данных...")
    await create_punishments_table_if_not_exists()
    await update_punishments_table()
    print("✅ Готово!")

if __name__ == "__main__":
    asyncio.run(main())