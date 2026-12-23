# utils/db/levels.py
from datetime import datetime
from .base import DatabaseBase


class LevelsDB(DatabaseBase):
    """Работа с уровнями"""

    async def create_levels_table(self):
        """Создает таблицу уровней"""
        await self.execute('''
            CREATE TABLE IF NOT EXISTS levels (
                level INTEGER PRIMARY KEY,
                required_score INTEGER NOT NULL,
                reward_money INTEGER DEFAULT 0,
                role_name TEXT,
                role_id INTEGER
            )
        ''')
        print("✅ Таблица levels создана/проверена")

        result = await self.fetchone("SELECT COUNT(*) FROM levels")
        if result and result[0] == 0:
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
            for data in levels_data:
                await self.execute(
                    "INSERT INTO levels (level, required_score, reward_money, role_name, role_id) VALUES (?, ?, ?, ?, ?)",
                    data
                )
            print("✅ Таблица levels заполнена данными с ID ролей")
        else:
            print(f"ℹ️ В таблице levels уже есть {result[0]} записей")

    async def get_user_level(self, total_score: int):
        """Получает уровень пользователя на основе его очков"""
        current = await self.fetchone('''
            SELECT level, required_score, reward_money, role_name, role_id 
            FROM levels WHERE required_score <= ? ORDER BY level DESC LIMIT 1
        ''', (total_score,))

        if not current:
            first_level = await self.fetchone(
                "SELECT level, required_score, reward_money, role_name, role_id FROM levels WHERE level = 1"
            )
            if first_level:
                return {
                    'current_level': 0,
                    'current_score': total_score,
                    'required_for_next': first_level[1],
                    'role_name': first_level[3],
                    'reward_money': 0,
                    'role_id': first_level[4] if len(first_level) > 4 else 0
                }
            return {
                'current_level': 0,
                'current_score': total_score,
                'required_for_next': 100,
                'role_name': "Новичок",
                'reward_money': 0,
                'role_id': 0
            }

        current_level = current[0]
        current_required = current[1]

        next_level = await self.fetchone(
            "SELECT level, required_score FROM levels WHERE level = ?",
            (current_level + 1,)
        )

        if next_level:
            required_for_next = next_level[1]
        else:
            required_for_next = current_required

        return {
            'current_level': current_level,
            'current_score': total_score,
            'required_for_next': required_for_next,
            'role_name': current[3],
            'reward_money': current[2],
            'role_id': current[4] if len(current) > 4 else 0
        }

    async def get_level_info(self, level: int):
        """Получает информацию об уровне"""
        return await self.fetchone(
            "SELECT level, required_score, reward_money, role_name, role_id FROM levels WHERE level = ?",
            (level,)
        )

    async def get_all_levels(self):
        """Получает все уровни"""
        return await self.fetchall(
            "SELECT level, required_score, reward_money, role_name, role_id FROM levels ORDER BY level"
        )

    async def check_level_up(self, user_id: int, old_score: int, new_score: int):
        """Проверяет повышение уровня"""
        result = await self.fetchall('''
            SELECT level, required_score, reward_money, role_id
            FROM levels 
            WHERE required_score > ? AND required_score <= ? 
            ORDER BY level
        ''', (old_score, new_score))
        print(f"🔍 check_level_up: old={old_score}, new={new_score}, result={result}")
        return result

    async def get_levels_with_roles(self):
        """Получает все уровни, у которых есть роль"""
        return await self.fetchall(
            "SELECT level, role_id FROM levels WHERE role_id != 0 ORDER BY level"
        )

    async def update_role_id(self, level: int, role_id: int):
        """Обновляет ID роли для уровня"""
        await self.execute(
            "UPDATE levels SET role_id = ? WHERE level = ?",
            (role_id, level)
        )
        print(f"✅ ID роли для уровня {level} обновлен на {role_id}")