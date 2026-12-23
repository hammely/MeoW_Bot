# utils/db_add_status.py
import aiosqlite
import asyncio
import os

async def add_status_column():
    """Добавляет колонку status в таблицу users"""
    db_path = 'database/users.db'
    
    if not os.path.exists(db_path):
        print("❌ База данных не найдена!")
        return
    
    async with aiosqlite.connect(db_path) as db:
        # Проверяем, есть ли уже колонка status
        cursor = await db.execute("PRAGMA table_info(users)")
        columns = await cursor.fetchall()
        column_names = [col[1] for col in columns]
        
        if 'status' in column_names:
            print("✅ Колонка status уже существует")
            return
        
        # Добавляем колонку
        try:
            await db.execute("ALTER TABLE users ADD COLUMN status TEXT DEFAULT NULL")
            await db.commit()
            print("✅ Колонка status успешно добавлена!")
        except Exception as e:
            print(f"❌ Ошибка при добавлении колонки: {e}")

async def main():
    print("🔄 Добавление колонки status...")
    await add_status_column()
    print("✅ Готово!")

if __name__ == "__main__":
    asyncio.run(main())