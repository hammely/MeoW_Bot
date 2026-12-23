# utils/db/clear_custom_roles.py
import aiosqlite
import asyncio

async def clear_custom_roles():
    """Очищает таблицу custom_roles"""
    db_path = 'database/users.db'
    
    print(f"🔍 Подключаюсь к базе данных {db_path}...")
    
    async with aiosqlite.connect(db_path) as conn:
        # Проверяем, существует ли таблица
        cursor = await conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='custom_roles'")
        table_exists = await cursor.fetchone()
        
        if not table_exists:
            print("❌ Таблица custom_roles не существует!")
            return
        
        # Получаем количество записей до очистки
        cursor = await conn.execute("SELECT COUNT(*) FROM custom_roles")
        count_before = await cursor.fetchone()
        
        # Очищаем таблицу
        await conn.execute("DELETE FROM custom_roles")
        await conn.commit()
        
        # Проверяем после очистки
        cursor = await conn.execute("SELECT COUNT(*) FROM custom_roles")
        count_after = await cursor.fetchone()
        
        print(f"\n📊 Результат:")
        print(f"   Записей до очистки: {count_before[0]}")
        print(f"   Записей после: {count_after[0]}")
        print(f"✅ Таблица custom_roles успешно очищена!")

if __name__ == "__main__":
    asyncio.run(clear_custom_roles())
    input("\nНажмите Enter для выхода...")