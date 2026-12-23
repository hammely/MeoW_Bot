# utils/db/economy.py
from datetime import datetime
from .base import DatabaseBase


class EconomyDB(DatabaseBase):
    """Работа с экономикой и транзакциями"""

    async def create_transactions_table(self):
        """Создает таблицу транзакций"""
        await self.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                amount INTEGER NOT NULL,
                time TEXT NOT NULL,
                description TEXT NOT NULL,
                type TEXT DEFAULT 'financial'
            )
        ''')
        print("✅ Таблица transactions создана/проверена")

    async def create_punishments_table(self):
        """Создает таблицу наказаний"""
        await self.execute('''
            CREATE TABLE IF NOT EXISTS punishments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                moderator_id INTEGER NOT NULL,
                type TEXT NOT NULL,
                reason TEXT,
                duration INTEGER,
                time INTEGER NOT NULL,
                expires INTEGER,
                auto BOOLEAN DEFAULT 0
            )
        ''')
        print("✅ Таблица punishments создана/проверена")

    async def add_transaction(self, user_id: int, amount: int, description: str):
        """Добавляет транзакцию"""
        time_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S.%f')
        await self.execute('''
            INSERT INTO transactions (user_id, amount, time, description, type) 
            VALUES (?, ?, ?, ?, ?)
        ''', (user_id, amount, time_str, description, 'financial'))

    async def get_transactions(self, user_id: int, limit: int = 10):
        """Получает транзакции пользователя"""
        return await self.fetchall('''
            SELECT * FROM transactions 
            WHERE user_id = ? AND type = 'financial' 
            ORDER BY time DESC LIMIT ?
        ''', (user_id, limit))

    async def update_treasury(self, amount: int):
        """Обновляет баланс казны (пользователь с ID = 0)"""
        await self.execute(
            "INSERT OR IGNORE INTO users (id, money, reputation) VALUES (0, 0, 0)"
        )
        await self.execute(
            "UPDATE users SET money = money + ? WHERE id = 0",
            (amount,)
        )

    async def get_treasury_balance(self) -> int:
        """Получает баланс казны"""
        result = await self.fetchone("SELECT money FROM users WHERE id = 0")
        return result[0] if result else 0