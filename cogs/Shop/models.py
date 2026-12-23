# cogs/Shop/models.py
import json
import os
from datetime import datetime
from typing import Dict, List, Optional, Any
import aiosqlite
import disnake

# Ваши кастомные эмодзи
BOX_EMOJI = "<:gift_meow:1483243622735544350>"
IMAGE_EMOJI = "<:picture_meow:1483484966233964585>"
VIP_EMOJI = "<:crown_meow:1483235905937346620>"
COIN_EMOJI = "<:coin_meow:1483235621781635094>"
BACK_EMOJI = "<:left_meow:1483246493811998944>"
STAR_EMOJI = "<:star1_meow:1483237646938542163>"

class UserRole:
    """Класс для хранения информации о роли пользователя"""
    def __init__(self, role_id: int, name: str, color: int, price: int, 
                 owner_id: int, created_at: float, for_sale: bool = False, sales_count: int = 0):
        self.role_id = role_id
        self.name = name
        self.color = color
        self.price = price
        self.owner_id = owner_id
        self.created_at = created_at
        self.for_sale = for_sale
        self.last_paid = created_at
        self.sales_count = sales_count  # Количество продаж
    
    def to_dict(self) -> dict:
        return {
            'role_id': self.role_id,
            'name': self.name,
            'color': self.color,
            'price': self.price,
            'owner_id': self.owner_id,
            'created_at': self.created_at,
            'for_sale': self.for_sale,
            'last_paid': self.last_paid,
            'sales_count': self.sales_count
        }
    
    @classmethod
    def from_dict(cls, data: dict):
        role = cls(
            data['role_id'],
            data['name'],
            data['color'],
            data['price'],
            data['owner_id'],
            data['created_at'],
            data.get('for_sale', False),
            data.get('sales_count', 0)
        )
        role.last_paid = data.get('last_paid', data['created_at'])
        return role
    
    @classmethod
    def from_db_row(cls, row):
        """Создает объект из строки БД (с учетом sales_count)"""
        return cls(
            row[0],  # role_id
            row[1],  # name
            row[2],  # color
            row[3],  # price
            row[4],  # owner_id
            row[5],  # created_at
            bool(row[6]),  # for_sale
            row[7] if len(row) > 7 else 0  # sales_count
        )

class ShopData:
    """Класс для хранения данных магазина"""
    def __init__(self, db):
        self.db = db
        self.user_roles: Dict[int, List[UserRole]] = {}
        self.roles_for_sale: Dict[int, UserRole] = {}

    # cogs/Shop/models.py - исправленный метод load_data
    async def load_data(self):
        """Загружает данные из БД"""
        async with aiosqlite.connect(self.db.db_name) as conn:
            # Проверяем, существует ли таблица
            cursor = await conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='custom_roles'")
            table_exists = await cursor.fetchone()
            
            if not table_exists:
                print("ℹ️ Таблица custom_roles еще не создана")
                self.user_roles.clear()
                self.roles_for_sale.clear()
                return
            
            # Получаем список колонок
            cursor = await conn.execute("PRAGMA table_info(custom_roles)")
            columns = await cursor.fetchall()
            column_names = [col[1] for col in columns]
            
            # Проверяем наличие всех нужных колонок
            has_sales_count = 'sales_count' in column_names
            has_last_paid = 'last_paid' in column_names
            
            if not has_sales_count or not has_last_paid:
                print("⚠️ В таблице custom_roles отсутствуют некоторые колонки")
                print("   Запустите скрипт миграции для обновления таблицы")
            
            # Формируем запрос в зависимости от наличия колонок
            if has_sales_count:
                query = '''
                    SELECT role_id, name, color, price, owner_id, created_at, for_sale, sales_count, last_paid
                    FROM custom_roles
                '''
            else:
                query = '''
                    SELECT role_id, name, color, price, owner_id, created_at, for_sale
                    FROM custom_roles
                '''
            
            cursor = await conn.execute(query)
            rows = await cursor.fetchall()
            
            self.user_roles.clear()
            self.roles_for_sale.clear()
            
            for row in rows:
                if has_sales_count and len(row) >= 8:
                    # Преобразуем в формат для from_db_row
                    role_data = list(row[:7]) + [row[7] if len(row) > 7 else 0]
                    role = UserRole.from_db_row(role_data)
                    if has_last_paid and len(row) > 8:
                        role.last_paid = row[8]
                else:
                    # Старый формат без sales_count
                    role = UserRole.from_db_row(list(row) + [0])
                
                # Добавляем в список ролей пользователя
                if role.owner_id not in self.user_roles:
                    self.user_roles[role.owner_id] = []
                self.user_roles[role.owner_id].append(role)
                
                # Если на продаже, добавляем в отдельный словарь
                if role.for_sale:
                    self.roles_for_sale[role.role_id] = role
            
            print(f"✅ Загружено {len(rows)} кастомных ролей")

    async def get_role_by_id(self, role_id: int):
        """Получает данные роли по ID из таблицы custom_roles"""
        async with aiosqlite.connect(self.db.db_name) as conn:
            cursor = await conn.execute('''
                SELECT role_id, name, color, price, owner_id, created_at, for_sale, sales_count, last_paid
                FROM custom_roles WHERE role_id = ?
            ''', (role_id,))
            row = await cursor.fetchone()
            if row:
                # Преобразуем в UserRole
                return UserRole.from_db_row(row)
        return None

    async def add_user_role(self, role: UserRole):
        """Добавляет роль пользователю"""
        async with aiosqlite.connect(self.db.db_name) as conn:
            await conn.execute('''
                INSERT OR REPLACE INTO custom_roles 
                (role_id, name, color, price, owner_id, created_at, for_sale, last_paid, sales_count)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                role.role_id, role.name, role.color, role.price,
                role.owner_id, role.created_at, 1 if role.for_sale else 0,
                role.last_paid, role.sales_count
            ))
            await conn.commit()
        
        # Обновляем кэш
        await self.load_data()
    
    async def update_role(self, role: UserRole):
        """Обновляет данные роли (цену, статус продажи)"""
        async with aiosqlite.connect(self.db.db_name) as conn:
            await conn.execute('''
                UPDATE custom_roles 
                SET price = ?, for_sale = ?, last_paid = ?, sales_count = ?
                WHERE role_id = ?
            ''', (role.price, 1 if role.for_sale else 0, role.last_paid, role.sales_count, role.role_id))
            await conn.commit()
        
        # Обновляем кэш
        await self.load_data()
    
    async def increment_sales_count(self, role_id: int):
        """Увеличивает счетчик продаж роли"""
        async with aiosqlite.connect(self.db.db_name) as conn:
            await conn.execute('''
                UPDATE custom_roles 
                SET sales_count = sales_count + 1
                WHERE role_id = ?
            ''', (role_id,))
            await conn.commit()
        
        # Обновляем кэш
        await self.load_data()
    
    async def remove_user_role(self, role_id: int, owner_id: int):
        """Удаляет роль у пользователя"""
        async with aiosqlite.connect(self.db.db_name) as conn:
            await conn.execute('DELETE FROM custom_roles WHERE role_id = ?', (role_id,))
            await conn.commit()
        
        # Обновляем кэш
        await self.load_data()
    
    async def get_user_roles(self, owner_id: int) -> List[UserRole]:
        """Получает все роли пользователя"""
        return self.user_roles.get(owner_id, [])
    
    async def put_role_for_sale(self, role: UserRole):
        """Выставляет роль на продажу"""
        role.for_sale = True
        await self.update_role(role)
        self.roles_for_sale[role.role_id] = role
    
    async def remove_from_sale(self, role_id: int):
        """Снимает роль с продажи"""
        # 1. Сначала обновляем БД
        async with aiosqlite.connect(self.db.db_name) as conn:
            await conn.execute(
                "UPDATE custom_roles SET for_sale = 0 WHERE role_id = ?",
                (role_id,)
            )
            await conn.commit()
            print(f"✅ БД: роль {role_id} снята с продажи")
        
        # 2. ПЕРЕЗАГРУЖАЕМ ВЕСЬ КЭШ (самый надёжный способ)
        await self.load_data()
        
        # 3. Проверяем результат
        if role_id not in self.roles_for_sale:
            print(f"✅ Кэш синхронизирован: роль {role_id} больше не в продаже")
        else:
            print(f"⚠️ Ошибка синхронизации: роль {role_id} всё ещё в кэше!")
    
    async def get_roles_for_sale(self) -> List[UserRole]:
        """Получает все роли на продаже"""
        return list(self.roles_for_sale.values())
    
    async def add_to_history(self, role_id: int, user_id: int, action: str, price: int = 0):
        """Добавляет запись в историю роли"""
        async with aiosqlite.connect(self.db.db_name) as conn:
            await conn.execute('''
                INSERT INTO role_history (role_id, user_id, action, price, time)
                VALUES (?, ?, ?, ?, ?)
            ''', (role_id, user_id, action, price, int(datetime.now().timestamp())))
            await conn.commit()

def setup(bot):
    pass