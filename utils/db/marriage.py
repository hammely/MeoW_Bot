# utils/db/marriage.py
from datetime import datetime
from .base import DatabaseBase

class MarriageDB(DatabaseBase):
    """Работа с системой брака"""
    
    async def create_marriage_tables(self):
        """Создает таблицы брака"""
        # Таблица браков
        await self.execute('''
            CREATE TABLE IF NOT EXISTS marriages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user1_id INTEGER NOT NULL,
                user2_id INTEGER NOT NULL,
                room_id INTEGER,
                balance INTEGER DEFAULT 0,
                total_minutes INTEGER DEFAULT 0,
                created_at TEXT NOT NULL,
                last_month_paid TEXT,
                UNIQUE(user1_id, user2_id)
            )
        ''')
        
        # Таблица предложений
        await self.execute('''
            CREATE TABLE IF NOT EXISTS marriage_proposals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                proposer_id INTEGER NOT NULL,
                target_id INTEGER NOT NULL,
                amount INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(proposer_id, target_id)
            )
        ''')
        print("✅ Таблицы брака созданы/проверены")
    
    async def create_proposal(self, proposer_id: int, target_id: int, amount: int):
        """Создает предложение"""
        # Удаляем старые предложения
        await self.execute(
            "DELETE FROM marriage_proposals WHERE proposer_id = ? OR target_id = ?",
            (proposer_id, proposer_id)
        )
        
        created_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S.%f')
        await self.execute('''
            INSERT INTO marriage_proposals (proposer_id, target_id, amount, created_at) 
            VALUES (?, ?, ?, ?)
        ''', (proposer_id, target_id, amount, created_at))
    
    async def get_proposal(self, target_id: int):
        """Получает предложение"""
        return await self.fetchone(
            "SELECT * FROM marriage_proposals WHERE target_id = ?",
            (target_id,)
        )
    
    async def delete_proposal(self, proposer_id: int, target_id: int):
        """Удаляет предложение"""
        await self.execute(
            "DELETE FROM marriage_proposals WHERE proposer_id = ? AND target_id = ?",
            (proposer_id, target_id)
        )
    
    async def create_marriage(self, user1_id: int, user2_id: int, room_id: int = None):
        """Создает брак"""
        created_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # Создаем брак
        await self.execute('''
            INSERT INTO marriages 
            (user1_id, user2_id, room_id, balance, total_minutes, created_at, last_month_paid) 
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (user1_id, user2_id, room_id, 0, 0, created_at, created_at))
        
        # Обновляем partner_id
        await self.execute(
            "UPDATE users SET partner_id = ? WHERE id = ?",
            (user2_id, user1_id)
        )
        await self.execute(
            "UPDATE users SET partner_id = ? WHERE id = ?",
            (user1_id, user2_id)
        )
    
    async def get_marriage(self, user_id: int):
        """Получает брак пользователя"""
        result = await self.fetchone(
            "SELECT partner_id FROM users WHERE id = ?",
            (user_id,)
        )
        
        if not result or not result[0]:
            return None
        
        partner_id = result[0]
        
        return await self.fetchone('''
            SELECT * FROM marriages 
            WHERE (user1_id = ? AND user2_id = ?) 
            OR (user1_id = ? AND user2_id = ?)
        ''', (user_id, partner_id, partner_id, user_id))
    
    async def update_marriage_balance(self, marriage_id: int, amount: int):
        """Обновляет баланс брака"""
        await self.execute(
            "UPDATE marriages SET balance = balance + ? WHERE id = ?",
            (amount, marriage_id)
        )
    
    async def update_marriage_time(self, marriage_id: int, minutes: int):
        """Обновляет время в комнате"""
        await self.execute(
            "UPDATE marriages SET total_minutes = total_minutes + ? WHERE id = ?",
            (minutes, marriage_id)
        )
    
    async def check_monthly_fee(self, marriage_id: int, fee_amount: int = 1000):
        """Проверяет ежемесячную плату"""
        result = await self.fetchone(
            "SELECT balance, last_month_paid FROM marriages WHERE id = ?",
            (marriage_id,)
        )
        
        if not result:
            return False
        
        balance, last_paid = result
        last_paid_date = datetime.strptime(last_paid, '%Y-%m-%d %H:%M:%S')
        now = datetime.now()
        
        if (now - last_paid_date).days >= 30:
            if balance >= fee_amount:
                await self.execute('''
                    UPDATE marriages 
                    SET balance = balance - ?, last_month_paid = ? 
                    WHERE id = ?
                ''', (fee_amount, now.strftime('%Y-%m-%d %H:%M:%S'), marriage_id))
                return True
            return False
        return True
    
    async def divorce(self, user_id: int):
        """Развод"""
        marriage = await self.get_marriage(user_id)
        if not marriage:
            return False
        
        marriage_id = marriage[0]
        user1_id = marriage[1]
        user2_id = marriage[2]
        
        # Убираем partner_id
        await self.execute(
            "UPDATE users SET partner_id = NULL WHERE id IN (?, ?)",
            (user1_id, user2_id)
        )
        
        # Удаляем брак
        await self.execute("DELETE FROM marriages WHERE id = ?", (marriage_id,))
        return True
    
    async def get_marriage_profile(self, user_id: int):
        """Получает данные для профиля брака"""
        result = await self.fetchone(
            "SELECT partner_id FROM users WHERE id = ?",
            (user_id,)
        )
        
        if not result or not result[0]:
            return None
        
        partner_id = result[0]
        
        marriage = await self.fetchone('''
            SELECT * FROM marriages 
            WHERE (user1_id = ? AND user2_id = ?) 
            OR (user1_id = ? AND user2_id = ?)
        ''', (user_id, partner_id, partner_id, user_id))
        
        if not marriage:
            return None
        
        user1_data = await self.fetchone(
            "SELECT money, reputation, voice_minutes, messages_count, total_score FROM users WHERE id = ?",
            (user_id,)
        )
        
        user2_data = await self.fetchone(
            "SELECT money, reputation, voice_minutes, messages_count, total_score FROM users WHERE id = ?",
            (partner_id,)
        )
        
        return {
            'marriage_id': marriage[0],
            'user1_id': marriage[1],
            'user2_id': marriage[2],
            'room_id': marriage[3],
            'balance': marriage[4],
            'total_minutes': marriage[5],
            'created_at': marriage[6],
            'last_month_paid': marriage[7],
            'user1_data': user1_data,
            'user2_data': user2_data
        }