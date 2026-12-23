# utils/db_add_sales_count.py
import aiosqlite
import asyncio
import os

async def add_sales_count_column():
    """Добавляет колонку sales_count в таблицу custom_roles"""
    db_path = 'database/users.db'
    
    # Проверяем, существует ли файл БД
    if not os.path.exists(db_path):
        print("❌ База данных не найдена!")
        return
    
    async with aiosqlite.connect(db_path) as db:
        # Проверяем, существует ли таблица custom_roles
        cursor = await db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='custom_roles'"
        )
        table_exists = await cursor.fetchone()
        
        if not table_exists:
            print("❌ Таблица custom_roles не существует! Сначала создайте её.")
            return
        
        # Проверяем, есть ли уже колонка sales_count
        cursor = await db.execute("PRAGMA table_info(custom_roles)")
        columns = await cursor.fetchall()
        column_names = [col[1] for col in columns]
        
        if 'sales_count' in column_names:
            print("✅ Колонка sales_count уже существует")
            return
        
        # Добавляем колонку
        try:
            await db.execute("ALTER TABLE custom_roles ADD COLUMN sales_count INTEGER DEFAULT 0")
            await db.commit()
            print("✅ Колонка sales_count успешно добавлена!")
        except Exception as e:
            print(f"❌ Ошибка при добавлении колонки: {e}")

async def main():
    print("🔄 Добавление колонки sales_count...")
    await add_sales_count_column()
    print("✅ Готово!")

if __name__ == "__main__":
    asyncio.run(main())