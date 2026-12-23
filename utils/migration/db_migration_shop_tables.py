# utils/db_migration_shop_tables.py
import aiosqlite
import asyncio
import json
import os

async def create_shop_tables():
    """Создает таблицы для магазина ролей"""
    db_path = 'database/users.db'
    
    async with aiosqlite.connect(db_path) as db:
        # Таблица для кастомных ролей
        await db.execute('''
            CREATE TABLE IF NOT EXISTS custom_roles (
                role_id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                color INTEGER NOT NULL,
                price INTEGER NOT NULL,
                owner_id INTEGER NOT NULL,
                created_at INTEGER NOT NULL,
                for_sale BOOLEAN DEFAULT 0,
                last_paid INTEGER NOT NULL,
                FOREIGN KEY (owner_id) REFERENCES users(id) ON DELETE CASCADE
            )
        ''')
        
        # Таблица для истории владения
        await db.execute('''
            CREATE TABLE IF NOT EXISTS role_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                action TEXT NOT NULL,
                price INTEGER,
                time INTEGER NOT NULL,
                FOREIGN KEY (role_id) REFERENCES custom_roles(role_id) ON DELETE CASCADE,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        ''')
        
        await db.commit()
        print("✅ Таблицы для магазина созданы")

async def migrate_json_to_db():
    """Переносит данные из shop.json в БД"""
    db_path = 'database/users.db'
    json_path = 'data/shop.json'
    
    if not os.path.exists(json_path):
        print("ℹ️ Файл shop.json не найден, пропускаем миграцию")
        return
    
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    async with aiosqlite.connect(db_path) as db:
        # Переносим роли
        for owner_id_str, roles in data.get('user_roles', {}).items():
            owner_id = int(owner_id_str)
            for role in roles:
                await db.execute('''
                    INSERT OR REPLACE INTO custom_roles 
                    (role_id, name, color, price, owner_id, created_at, for_sale, last_paid)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    role['role_id'],
                    role['name'],
                    role['color'],
                    role['price'],
                    owner_id,
                    role['created_at'],
                    1 if role.get('for_sale', False) else 0,
                    role.get('last_paid', role['created_at'])
                ))
        
        await db.commit()
        print(f"✅ Перенесено {sum(len(v) for v in data.get('user_roles', {}).values())} ролей")

async def main():
    print("🔄 Создание таблиц для магазина...")
    await create_shop_tables()
    await migrate_json_to_db()
    print("✅ Готово!")

if __name__ == "__main__":
    asyncio.run(main())