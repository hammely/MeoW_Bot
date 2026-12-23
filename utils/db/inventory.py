# utils/db/inventory.py
import json
from datetime import datetime
from .base import DatabaseBase


class InventoryDB(DatabaseBase):
    """Работа с инвентарём пользователей"""

    async def create_inventory_table(self):
        """Создаёт таблицу инвентаря"""
        await self.execute('''
            CREATE TABLE IF NOT EXISTS inventory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                item_id TEXT NOT NULL,
                item_type TEXT NOT NULL,
                owner_id INTEGER,
                item_data TEXT,
                acquired_at TEXT NOT NULL,
                is_active BOOLEAN DEFAULT TRUE,
                is_used BOOLEAN DEFAULT FALSE,
                source TEXT NOT NULL,
                UNIQUE(user_id, item_id)
            )
        ''')
        await self.execute('''
            CREATE INDEX IF NOT EXISTS idx_inventory_user 
            ON inventory(user_id)
        ''')
        await self.execute('''
            CREATE INDEX IF NOT EXISTS idx_inventory_type 
            ON inventory(item_type)
        ''')
        print("✅ Таблица inventory создана/проверена")

    async def add_item(self, user_id: int, item_id: str, item_type: str,
                       source: str, owner_id: int = None, item_data: dict = None):
        """Добавляет предмет в инвентарь"""
        now = datetime.now().isoformat()
        data_json = json.dumps(item_data) if item_data else None
        await self.execute('''
            INSERT OR REPLACE INTO inventory 
            (user_id, item_id, item_type, owner_id, item_data, acquired_at, is_active, is_used, source)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (user_id, item_id, item_type, owner_id, data_json, now, True, False, source))

    async def remove_item(self, user_id: int, item_id: str):
        """Удаляет предмет из инвентаря"""
        await self.execute(
            'DELETE FROM inventory WHERE user_id = ? AND item_id = ?',
            (user_id, item_id)
        )

    async def get_user_inventory(self, user_id: int):
        """Получает все предметы пользователя"""
        return await self.fetchall(
            'SELECT * FROM inventory WHERE user_id = ? ORDER BY acquired_at DESC',
            (user_id,)
        )

    async def get_items_by_type(self, user_id: int, item_type: str):
        """Получает предметы определённого типа"""
        return await self.fetchall(
            'SELECT * FROM inventory WHERE user_id = ? AND item_type = ? ORDER BY acquired_at DESC',
            (user_id, item_type)
        )

    async def use_item(self, user_id: int, item_id: str):
        """Помечает предмет как использованный (для одноразовых)"""
        await self.execute(
            'UPDATE inventory SET is_used = TRUE WHERE user_id = ? AND item_id = ?',
            (user_id, item_id)
        )

    async def toggle_role_visibility(self, user_id: int, role_id: int, is_active: bool):
        """Переключает видимость роли"""
        item_id = f"role_{role_id}"
        await self.execute(
            'UPDATE inventory SET is_active = ? WHERE user_id = ? AND item_id = ?',
            (is_active, user_id, item_id)
        )

    async def can_owner_take_back(self, owner_id: int, role_id: int, current_user_id: int) -> bool:
        """Может ли создатель забрать роль у текущего владельца"""
        item_id = f"role_{role_id}"
        result = await self.fetchone(
            'SELECT source FROM inventory WHERE user_id = ? AND item_id = ?',
            (current_user_id, item_id)
        )
        if not result:
            return False
        return result[0] == 'gift'