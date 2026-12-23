# utils/db/__init__.py
from .users import UsersDB
from .economy import EconomyDB
from .levels import LevelsDB
from .marriage import MarriageDB
from .custom_roles import CustomRolesDB
from .inventory import InventoryDB
from .base import DatabaseBase


class Database(UsersDB, EconomyDB, LevelsDB, MarriageDB, CustomRolesDB, InventoryDB):
    """Главный класс базы данных, объединяющий все модули"""

    def __init__(self, db_name: str = 'database/users.db'):
        super().__init__(db_name=db_name)

    async def create_all_tables(self):
        """Создает все таблицы"""
        await self.create_users_table()
        await self.create_transactions_table()
        await self.create_punishments_table()
        await self.create_levels_table()
        await self.create_marriage_tables()
        await self.create_custom_roles_table()
        await self.create_role_history_table()
        await self.create_inventory_table()
        await self.create_voice_sessions_table()
        print("✅ Все таблицы созданы/проверены")

    async def create_voice_sessions_table(self):
        """Создает таблицу голосовых сессий"""
        await self.execute('''
            CREATE TABLE IF NOT EXISTS voice_sessions (
                user_id INTEGER PRIMARY KEY,
                channel_id INTEGER NOT NULL,
                guild_id INTEGER NOT NULL,
                join_time TEXT NOT NULL,
                last_minute TEXT
            )
        ''')


# Для обратной совместимости
UsersDataBase = Database

__all__ = [
    'Database',
    'UsersDataBase',
    'DatabaseBase',
    'UsersDB',
    'EconomyDB',
    'LevelsDB',
    'MarriageDB',
    'CustomRolesDB',
    'InventoryDB'
]