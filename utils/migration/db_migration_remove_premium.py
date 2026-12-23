# utils/db_migration_remove_premium.py
import aiosqlite
import asyncio

async def remove_premium_column():
    """Удаляет колонку premium из таблицы users"""
    db_path = 'database/users.db'
    
    async with aiosqlite.connect(db_path) as db:
        # SQLite не поддерживает простое удаление колонки
        # Нужно создать новую таблицу и скопировать данные
        
        # 1. Создаем новую таблицу без колонки premium
        await db.execute('''
            CREATE TABLE users_new (
                id INTEGER PRIMARY KEY,
                money INTEGER DEFAULT 0,
                reputation INTEGER DEFAULT 0,
                voice_minutes INTEGER DEFAULT 0,
                messages_count INTEGER DEFAULT 0,
                last_message_time TEXT,
                total_score INTEGER DEFAULT 0,
                joined_date TEXT,
                partner_id INTEGER DEFAULT NULL
            )
        ''')
        
        # 2. Копируем данные из старой таблицы
        await db.execute('''
            INSERT INTO users_new 
            (id, money, reputation, voice_minutes, messages_count, 
             last_message_time, total_score, joined_date, partner_id)
            SELECT 
                id, money, reputation, voice_minutes, messages_count,
                last_message_time, total_score, joined_date, partner_id
            FROM users
        ''')
        
        # 3. Удаляем старую таблицу
        await db.execute('DROP TABLE users')
        
        # 4. Переименовываем новую
        await db.execute('ALTER TABLE users_new RENAME TO users')
        
        await db.commit()
        print("✅ Колонка premium удалена из таблицы users")

async def main():
    print("🔄 Обновление базы данных...")
    await remove_premium_column()
    print("✅ Готово!")

if __name__ == "__main__":
    asyncio.run(main())