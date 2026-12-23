# utils/db/migrate_to_inventory.py
import aiosqlite
import asyncio
from datetime import datetime

async def migrate_to_inventory():
    """Переносит все существующие роли в таблицу inventory"""
    db_path = 'database/users.db'
    
    print("🔍 Начинаем миграцию ролей в инвентарь...")
    print("=" * 50)
    
    async with aiosqlite.connect(db_path) as conn:
        # Получаем все кастомные роли из custom_roles
        cursor = await conn.execute('''
            SELECT role_id, owner_id, created_at, for_sale 
            FROM custom_roles
        ''')
        custom_roles = await cursor.fetchall()
        
        print(f"\n📊 Найдено кастомных ролей: {len(custom_roles)}")
        
        # Для каждой роли определяем, у кого она сейчас
        roles_migrated = 0
        for role in custom_roles:
            role_id, owner_id, created_at, for_sale = role
            
            # Создатель всегда имеет свою роль
            created_time = datetime.fromtimestamp(created_at).isoformat()
            
            # Добавляем в инвентарь создателя
            await conn.execute('''
                INSERT OR IGNORE INTO inventory 
                (user_id, item_id, item_type, owner_id, acquired_at, is_active, source)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                owner_id,
                f"role_{role_id}",
                "role",
                owner_id,
                created_time,
                True,
                'self_create'
            ))
            roles_migrated += 1
            
            # Если роль продана, нужно найти покупателей
            # Это сложнее, так как в custom_roles нет истории продаж
            # Придется искать в transactions
            cursor = await conn.execute('''
                SELECT user_id FROM transactions 
                WHERE description LIKE ? AND amount < 0
                ORDER BY time DESC LIMIT 1
            ''', (f'%роли {role_id}%',))
            buyer = await cursor.fetchone()
            
            if buyer and buyer[0] != owner_id:
                # Роль была продана, добавляем покупателю
                await conn.execute('''
                    INSERT OR IGNORE INTO inventory 
                    (user_id, item_id, item_type, owner_id, acquired_at, is_active, source)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (
                    buyer[0],
                    f"role_{role_id}",
                    "role",
                    owner_id,
                    datetime.now().isoformat(),
                    True,
                    'purchase'
                ))
                roles_migrated += 1
                print(f"  ✅ Роль {role_id} у создателя {owner_id} и покупателя {buyer[0]}")
            else:
                print(f"  ✅ Роль {role_id} только у создателя {owner_id}")
        
        # Переносим роли из брака
        cursor = await conn.execute('''
            SELECT user1_id, user2_id, created_at FROM marriages
        ''')
        marriages = await cursor.fetchall()
        
        print(f"\n💍 Найдено браков: {len(marriages)}")
        
        for marriage in marriages:
            user1, user2, created_at = marriage
            
            # Ищем ID ролей брака (если они есть)
            # Обычно это отдельные роли, которые выдаются при браке
            # Если у тебя есть такие, добавим их
            
            # Пример: если есть роль брака с фиксированным ID
            # marriage_role_id = 123456789
            # for user in [user1, user2]:
            #     await conn.execute(...)
        
        # Переносим гендерные роли
        # Здесь нужно будет добавить логику для твоих конкретных ролей
        
        await conn.commit()
        
        # Проверяем результат
        cursor = await conn.execute("SELECT COUNT(*) FROM inventory")
        total = await cursor.fetchone()
        print(f"\n📦 Всего предметов в инвентаре после миграции: {total[0]}")
        
        # Показываем статистику по типам
        cursor = await conn.execute('''
            SELECT item_type, COUNT(*) FROM inventory GROUP BY item_type
        ''')
        stats = await cursor.fetchall()
        print("\n📊 Статистика по типам:")
        for stat in stats:
            print(f"  {stat[0]}: {stat[1]} шт.")
    
    print("\n✅ Миграция завершена!")

if __name__ == "__main__":
    asyncio.run(migrate_to_inventory())
    input("\nНажмите Enter для выхода...")