# utils/db/clear_marriage_tables.py
import aiosqlite
import asyncio

async def clear_marriage_tables():
    """Очищает таблицы marriages и marriage_proposals"""
    db_path = 'database/users.db'
    
    print(f"🔍 Подключаюсь к базе данных {db_path}...")
    print("=" * 50)
    
    async with aiosqlite.connect(db_path) as conn:
        tables = ['marriages', 'marriage_proposals']
        
        for table in tables:
            # Проверяем, существует ли таблица
            cursor = await conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name=?", 
                (table,)
            )
            exists = await cursor.fetchone()
            
            if exists:
                # Получаем количество записей до очистки
                cursor = await conn.execute(f"SELECT COUNT(*) FROM {table}")
                count_before = await cursor.fetchone()
                
                # Очищаем таблицу
                await conn.execute(f"DELETE FROM {table}")
                await conn.commit()
                
                # Проверяем после очистки
                cursor = await conn.execute(f"SELECT COUNT(*) FROM {table}")
                count_after = await cursor.fetchone()
                
                print(f"\n📊 Таблица: {table}")
                print(f"   Записей до очистки: {count_before[0]}")
                print(f"   Записей после: {count_after[0]}")
                print(f"✅ Таблица {table} успешно очищена!")
            else:
                print(f"ℹ️ Таблица {table} не существует")
        
        # Также очищаем partner_id у пользователей (если нужно)
        print("\n🔄 Проверяем partner_id у пользователей...")
        cursor = await conn.execute("SELECT COUNT(*) FROM users WHERE partner_id IS NOT NULL")
        partners_before = await cursor.fetchone()
        
        await conn.execute("UPDATE users SET partner_id = NULL WHERE partner_id IS NOT NULL")
        await conn.commit()
        
        cursor = await conn.execute("SELECT COUNT(*) FROM users WHERE partner_id IS NOT NULL")
        partners_after = await cursor.fetchone()
        
        print(f"   Пользователей с partner_id до: {partners_before[0]}")
        print(f"   Пользователей с partner_id после: {partners_after[0]}")
        print("✅ partner_id у пользователей сброшены")
        
        print("\n🎉 Все таблицы брака очищены!")

if __name__ == "__main__":
    asyncio.run(clear_marriage_tables())
    input("\nНажмите Enter для выхода...")