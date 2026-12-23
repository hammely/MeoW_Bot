# utils/db_reset_levels.py
import aiosqlite
import asyncio
import disnake
from disnake.ext import commands
import os

# ID вашего сервера
GUILD_ID = 1468175844395454558  # Замените на ID вашего сервера

async def reset_levels_table():
    """Полностью перезаписывает таблицу уровней с новыми ID ролей"""
    db_path = 'database/users.db'  # Укажите ваш путь к БД
    
    print(f"🔍 Подключаюсь к базе данных {db_path}...")
    
    async with aiosqlite.connect(db_path) as db:
        # Удаляем старую таблицу, если она существует
        await db.execute("DROP TABLE IF EXISTS levels")
        print("🗑️ Старая таблица levels удалена")
        
        # Создаем новую таблицу с нужной структурой
        await db.execute('''
            CREATE TABLE levels (
                level INTEGER PRIMARY KEY,
                required_score INTEGER NOT NULL,
                reward_money INTEGER DEFAULT 0,
                role_name TEXT,
                role_id INTEGER
            )
        ''')
        print("✅ Новая таблица levels создана")
        
        # Данные уровней с вашими ID ролей
        # role_name оставляем для справки, но на сервере названия могут быть другими
        levels_data = [
                (1, 100, 100, "Мурчащий котенок", 1468325562681655387),
                (2, 250, 200, "Крип-фармер", 1468325791288000552),
                (3, 500, 300, "Нуб-ноунейм", 1468325864843509824),
                (4, 1000, 500, "Игривый котик", 1468325918610293008),
                (5, 2000, 800, "Опытный лузер", 1468325950713233421),
                (6, 3500, 1200, "Прокаченный геймер", 1468325996297195613),
                (7, 5000, 2000, "Легенда сервера", 1468326027376857351),
                (8, 7500, 3000, "Кот-божество", 1468326053758894345),
                (9, 10000, 5000, "Бессметрный титан", 1468326090224304139),
                (10, 15000, 8000, "Элита", 1483525938187731038)
        ]
        
        # Вставляем все данные
        for data in levels_data:
            await db.execute(
                "INSERT INTO levels (level, required_score, reward_money, role_name, role_id) VALUES (?, ?, ?, ?, ?)",
                data
            )
        
        await db.commit()
        print("✅ Данные уровней загружены в БД")
        print("   (role_name в БД - это только для справки, на сервере названия могут быть другими)")
        
        # Проверяем результат
        cursor = await db.execute("SELECT level, required_score, reward_money, role_name, role_id FROM levels ORDER BY level")
        rows = await cursor.fetchall()
        
        print("\n📋 Данные в БД:")
        print("-" * 80)
        for row in rows:
            level, required, reward, name, role_id = row
            print(f"  Уровень {level:2d}: {name:<10} | Очков: {required:5d} | Награда: {reward:4d} | Роль ID: {role_id}")
        print("-" * 80)
        
        print("\n⚠️ ВАЖНО: Для выдачи ролей используется только role_id!")
        print("   Названия ролей на сервере могут быть любыми - система будет использовать ID\n")

if __name__ == "__main__":
    asyncio.run(reset_levels_table())
    input("\nНажмите Enter для выхода...")