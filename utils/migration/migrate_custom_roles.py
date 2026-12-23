# utils/db/migrate_custom_roles.py
import aiosqlite
import asyncio

async def migrate_custom_roles():
    """Добавляет недостающие колонки в таблицу custom_roles"""
    db_path = 'database/users.db'
    
    print(f"🔍 Подключаюсь к базе данных {db_path}...")
    
    async with aiosqlite.connect(db_path) as conn:
        # Проверяем, существует ли таблица
        cursor = await conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='custom_roles'")
        table_exists = await cursor.fetchone()
        
        if not table_exists:
            print("ℹ️ Таблица custom_roles еще не создана, создаем...")
            await conn.execute('''
                CREATE TABLE custom_roles (
                    role_id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    color INTEGER NOT NULL,
                    price INTEGER NOT NULL,
                    owner_id INTEGER NOT NULL,
                    created_at REAL NOT NULL,
                    for_sale INTEGER DEFAULT 0,
                    sales_count INTEGER DEFAULT 0,
                    last_paid REAL
                )
            ''')
            print("✅ Таблица custom_roles создана")
            await conn.commit()
            return
        
        # Получаем список колонок
        cursor = await conn.execute("PRAGMA table_info(custom_roles)")
        columns = await cursor.fetchall()
        column_names = [col[1] for col in columns]
        
        # Добавляем sales_count если нет
        if 'sales_count' not in column_names:
            await conn.execute("ALTER TABLE custom_roles ADD COLUMN sales_count INTEGER DEFAULT 0")
            print("✅ Добавлена колонка sales_count")
        
        # Добавляем last_paid если нет
        if 'last_paid' not in column_names:
            await conn.execute("ALTER TABLE custom_roles ADD COLUMN last_paid REAL")
            print("✅ Добавлена колонка last_paid")
        
        await conn.commit()
        
        # Проверяем результат
        cursor = await conn.execute("PRAGMA table_info(custom_roles)")
        columns = await cursor.fetchall()
        print("\n📊 Текущая структура таблицы custom_roles:")
        for col in columns:
            print(f"  {col[1]} ({col[2]})")

if __name__ == "__main__":
    asyncio.run(migrate_custom_roles())
    input("\nНажмите Enter для выхода...")