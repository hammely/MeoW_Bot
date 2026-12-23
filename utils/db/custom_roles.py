# utils/db/custom_roles.py
from datetime import datetime
from .base import DatabaseBase

class CustomRolesDB(DatabaseBase):
    """Работа с кастомными ролями пользователей"""
    
    async def create_custom_roles_table(self):
        """Создает таблицу кастомных ролей"""
        await self.execute('''
            CREATE TABLE IF NOT EXISTS custom_roles (
                role_id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                color INTEGER NOT NULL,
                price INTEGER NOT NULL,
                owner_id INTEGER NOT NULL,
                created_at REAL NOT NULL,
                for_sale INTEGER DEFAULT 0,
                sales_count INTEGER DEFAULT 0,
                last_paid REAL
            )
        ''')
        print("✅ Таблица custom_roles создана/проверена")
    
    async def add_role(self, role_id: int, name: str, color: int, price: int, owner_id: int):
        """Добавляет новую кастомную роль"""
        created_at = datetime.now().timestamp()
        await self.execute('''
            INSERT INTO custom_roles 
            (role_id, name, color, price, owner_id, created_at, for_sale, sales_count, last_paid) 
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (role_id, name, color, price, owner_id, created_at, 0, 0, created_at))
    
    async def get_user_roles(self, owner_id: int):
        """Получает все роли пользователя"""
        return await self.fetchall(
            "SELECT * FROM custom_roles WHERE owner_id = ? ORDER BY created_at DESC",
            (owner_id,)
        )
    
    async def get_role(self, role_id: int):
        """Получает данные роли по ID"""
        return await self.fetchone(
            "SELECT * FROM custom_roles WHERE role_id = ?",
            (role_id,)
        )
    
    async def get_all_roles(self):
        """Получает все кастомные роли"""
        return await self.fetchall("SELECT * FROM custom_roles ORDER BY created_at DESC")
    
    async def update_role(self, role_id: int, **kwargs):
        """Обновляет данные роли"""
        allowed_fields = ['name', 'color', 'price', 'for_sale', 'last_paid', 'sales_count']
        updates = []
        values = []
        
        for key, value in kwargs.items():
            if key in allowed_fields:
                updates.append(f"{key} = ?")
                values.append(value)
        
        if updates:
            values.append(role_id)
            await self.execute(
                f"UPDATE custom_roles SET {', '.join(updates)} WHERE role_id = ?",
                tuple(values)
            )
    
    async def delete_role(self, role_id: int):
        """Удаляет кастомную роль"""
        await self.execute(
            "DELETE FROM custom_roles WHERE role_id = ?",
            (role_id,)
        )
    
    async def get_roles_for_sale(self):
        """Получает все роли, выставленные на продажу"""
        return await self.fetchall(
            "SELECT * FROM custom_roles WHERE for_sale = 1 ORDER BY price"
        )
    
    async def increment_sales_count(self, role_id: int):
        """Увеличивает счетчик продаж роли"""
        await self.execute(
            "UPDATE custom_roles SET sales_count = sales_count + 1 WHERE role_id = ?",
            (role_id,)
        )
    
    async def update_last_paid(self, role_id: int):
        """Обновляет время последней оплаты"""
        last_paid = datetime.now().timestamp()
        await self.execute(
            "UPDATE custom_roles SET last_paid = ? WHERE role_id = ?",
            (last_paid, role_id)
        )
    
    async def set_for_sale(self, role_id: int, price: int):
        """Выставляет роль на продажу"""
        await self.execute(
            "UPDATE custom_roles SET for_sale = 1, price = ? WHERE role_id = ?",
            (price, role_id)
        )
    
    async def remove_from_sale(self, role_id: int):
        """Снимает роль с продажи"""
        await self.execute(
            "UPDATE custom_roles SET for_sale = 0 WHERE role_id = ?",
            (role_id,)
        )
    
    async def create_role_history_table(self):
        """Создает таблицу истории ролей"""
        await self.execute('''
            CREATE TABLE IF NOT EXISTS role_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                action TEXT NOT NULL,
                price INTEGER DEFAULT 0,
                time INTEGER NOT NULL
            )
        ''')
        print("✅ Таблица role_history создана/проверена")