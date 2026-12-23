# utils/message_store.py
import json
import asyncio
from pathlib import Path
from typing import Optional, Dict, Any

STORE_PATH = Path("data/messages.json")
_lock = asyncio.Lock()


def _ensure_file():
    STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not STORE_PATH.exists():
        STORE_PATH.write_text("{}", encoding="utf-8")


def _load() -> Dict[str, Any]:
    _ensure_file()
    try:
        return json.loads(STORE_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def _save(data: Dict[str, Any]):
    STORE_PATH.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )


async def get_message_id(key: str) -> Optional[int]:
    """Возвращает message_id по логическому ключу или None."""
    async with _lock:
        data = _load()
        entry = data.get(key)
        if not entry:
            return None
        return entry.get("message_id")


async def get_entry(key: str) -> Optional[Dict[str, Any]]:
    """Возвращает всю запись (message_id, channel_id, guild_id)."""
    async with _lock:
        return _load().get(key)


async def set_message_id(key: str, message_id: int,
                         channel_id: Optional[int] = None,
                         guild_id: Optional[int] = None):
    """Сохраняет message_id (и опционально channel_id/guild_id)."""
    async with _lock:
        data = _load()
        entry = data.get(key, {})
        entry["message_id"] = message_id
        if channel_id is not None:
            entry["channel_id"] = channel_id
        if guild_id is not None:
            entry["guild_id"] = guild_id
        data[key] = entry
        _save(data)


async def clear_message_id(key: str):
    """Сбрасывает message_id (например, сообщение удалено)."""
    async with _lock:
        data = _load()
        if key in data:
            data[key]["message_id"] = None
            _save(data)


async def all_entries() -> Dict[str, Any]:
    """Возвращает всё содержимое (для отладки/логов)."""
    async with _lock:
        return _load()