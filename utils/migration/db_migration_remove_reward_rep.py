# utils/db_migration_remove_reward_rep.py
import aiosqlite
import asyncio

async def remove_reward_reputation():
    """Удаляет колонку reward_reputation из таблицы levels"""
    db_path = 'database/users.db'
    
    async with aiosqlite.connect(db_path) as db:
        # SQLite не поддерживает простое удаление колонки
        # Создаем новую таблицу без reward_reputation
        await db.execute('''
            CREATE TABLE levels_new (
                level INTEGER PRIMARY KEY,
                required_score INTEGER NOT NULL,
                reward_money INTEGER DEFAULT 0,
                role_name TEXT
            )
        ''')
        
        # Копируем данные из старой таблицы
        await db.execute('''
            INSERT INTO levels_new (level, required_score, reward_money, role_name)
            SELECT level, required_score, reward_money, role_name FROM levels
        ''')
        
        # Удаляем старую таблицу
        await db.execute('DROP TABLE levels')
        
        # Переименовываем новую
        await db.execute('ALTER TABLE levels_new RENAME TO levels')
        
        await db.commit()
        print("✅ Колонка reward_reputation удалена из таблицы levels")

async def main():
    print("🔄 Обновление базы данных...")
    await remove_reward_reputation()
    print("✅ Готово!")

if __name__ == "__main__":
    asyncio.run(main())