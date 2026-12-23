# utils/db/migrate_add_tax_column.py
import aiosqlite
import asyncio

async def add_tax_column():
    """Добавляет колонку last_wealth_tax в таблицу users"""
    db_path = 'database/users.db'
    
    print("🔍 Подключаюсь к базе данных...")
    
    async with aiosqlite.connect(db_path) as conn:
        # Проверяем, есть ли уже колонка
        cursor = await conn.execute("PRAGMA table_info(users)")
        columns = await cursor.fetchall()
        column_names = [col[1] for col in columns]
        
        if 'last_wealth_tax' not in column_names:
            print("📝 Добавляем колонку last_wealth_tax...")
            await conn.execute("ALTER TABLE users ADD COLUMN last_wealth_tax TEXT")
            await conn.commit()
            print("✅ Колонка last_wealth_tax добавлена!")
        else:
            print("ℹ️ Колонка last_wealth_tax уже существует")
        
        # Показываем структуру для проверки
        cursor = await conn.execute("PRAGMA table_info(users)")
        columns = await cursor.fetchall()
        print("\n📊 Текущая структура таблицы users:")
        for col in columns:
            print(f"  {col[1]} ({col[2]})")

if __name__ == "__main__":
    asyncio.run(add_tax_column())
    input("\nНажмите Enter для выхода...")