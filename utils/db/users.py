# utils/db/users.py
from datetime import datetime
import disnake
from .base import DatabaseBase

class UsersDB(DatabaseBase):
    """Работа с пользователями"""
    
    async def create_users_table(self):
        """Создает таблицу пользователей"""
        await self.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                money INTEGER DEFAULT 0,
                reputation INTEGER DEFAULT 0,
                voice_minutes INTEGER DEFAULT 0,
                messages_count INTEGER DEFAULT 0,
                last_message_time TEXT,
                total_score INTEGER DEFAULT 0,
                joined_date TEXT,
                partner_id INTEGER DEFAULT NULL,
                status TEXT DEFAULT NULL,
                daily_games INTEGER DEFAULT 0,
                last_game_date TEXT,
                last_wealth_tax TEXT
            )
        ''')
        print("✅ Таблица users создана/проверена")
    
    async def get_user(self, user: disnake.Member):
        """Получает данные пользователя по объекту Member"""
        return await self.fetchone(
            'SELECT * FROM users WHERE id = ?',
            (user.id,)
        )
    
    async def get_user_by_id(self, user_id: int):
        """Получает данные пользователя по ID"""
        return await self.fetchone(
            'SELECT * FROM users WHERE id = ?',
            (user_id,)
        )
    
    async def add_user(self, user: disnake.Member):
        """Добавляет нового пользователя"""
        if not await self.get_user(user):
            joined_date = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            await self.execute('''
                INSERT INTO users 
                (id, money, reputation, voice_minutes, messages_count, total_score, joined_date) 
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (user.id, 0, 0, 0, 0, 0, joined_date))
    
    async def update_money(self, user: disnake.Member, amount: int):
        """Обновляет деньги пользователя"""
        await self.execute(
            'UPDATE users SET money = money + ? WHERE id = ?',
            (amount, user.id)
        )
    
    async def update_reputation(self, user: disnake.Member, amount: int):
        """Обновляет репутацию пользователя"""
        await self.execute(
            'UPDATE users SET reputation = reputation + ? WHERE id = ?',
            (amount, user.id)
        )
    
    async def update_activity(self, user_id: int, voice: int = 0, messages: int = 0):
        """Обновляет активность пользователя"""
        if voice:
            await self.execute(
                'UPDATE users SET voice_minutes = voice_minutes + ? WHERE id = ?',
                (voice, user_id)
            )
        
        if messages:
            await self.execute(
                'UPDATE users SET messages_count = messages_count + ? WHERE id = ?',
                (messages, user_id)
            )
        
        # Пересчитываем total_score
        await self.execute('''
            UPDATE users 
            SET total_score = voice_minutes + messages_count 
            WHERE id = ?
        ''', (user_id,))
    
    async def update_last_message(self, user_id: int):
        """Обновляет время последнего сообщения"""
        current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S.%f')
        await self.execute(
            'UPDATE users SET last_message_time = ? WHERE id = ?',
            (current_time, user_id)
        )
    
    async def get_top(self, sort_by='money'):
        """Получает топ пользователей"""
        column_map = {
            'money': 'money',
            'reputation': 'reputation',
            'voice': 'voice_minutes',
            'messages': 'messages_count',
            'score': 'total_score',
            'total_score': 'total_score'
        }
        column = column_map.get(sort_by, 'money')
        
        return await self.fetchall(
            f'SELECT id, {column} FROM users ORDER BY {column} DESC'
        )
    
    async def get_user_position(self, user_id: int, sort_by='total_score'):
        """Получает позицию пользователя в топе"""
        top = await self.get_top(sort_by)
        for i, (uid, _) in enumerate(top, 1):
            if uid == user_id:
                return i
        return None