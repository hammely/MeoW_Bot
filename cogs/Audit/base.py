# cogs/Audit/base.py
import logging
from collections import deque
from datetime import datetime
from typing import Any, List, Optional, Tuple

import disnake
from disnake.ext import commands


log = logging.getLogger(__name__)


AUDIT_CATEGORY_ID = 1279173660854190188
MOD_ROLE_ID = 1280108879082029149

# ID роли "верифицирован". Если задана — выдача этой роли логируется как верификация.
# (Снятие pending на экране правил Discord определяется автоматически.)
VERIFIED_ROLE_ID: Optional[int] = None


AUDIT_CHANNELS = {
    'messages': 1468367413354565936,
    'voice': 1468367491809153127,
    'moderation': 1468367307746181231,
    'users': 1483530118658920458,
    'server': 1585313171340787802,
}
AUDIT_CHANNEL_IDS = frozenset(AUDIT_CHANNELS.values())


FIELD_NAMES = {
    "name": "Название", "nick": "Ник", "timeout": "Тайм-аут до",
    "mute": "Серверный мут", "deaf": "Серверный деафен", "roles": "Роли",
    "permissions": "Права", "allow": "Разрешено", "deny": "Запрещено",
    "colour": "Цвет", "color": "Цвет", "hoist": "Отдельно в списке",
    "mentionable": "Упоминаемая", "topic": "Тема", "position": "Позиция",
    "bitrate": "Битрейт", "user_limit": "Лимит участников",
    "slowmode_delay": "Медленный режим (сек)", "nsfw": "NSFW", "type": "Тип",
    "overwrites": "Права доступа", "icon": "Иконка", "banner": "Баннер",
    "splash": "Заставка", "description": "Описание", "afk_channel": "AFK-канал",
    "afk_timeout": "AFK-тайм-аут", "system_channel": "Системный канал",
    "rules_channel": "Канал правил", "public_updates_channel": "Канал обновлений",
    "verification_level": "Уровень проверки", "vanity_url_code": "Ссылка-приглашение",
    "owner": "Владелец", "emoji": "Эмодзи", "available": "Доступен",
    "avatar": "Аватар", "channel": "Канал", "rtc_region": "Голосовой регион",
    "video_quality_mode": "Качество видео", "default_notifications": "Уведомления по умолчанию",
    "explicit_content_filter": "Фильтр контента", "preferred_locale": "Язык",
}


# ───────────────────────── Хелперы ─────────────────────────

def now() -> datetime:
    return disnake.utils.utcnow()


def cut(text: Any, limit: int = 1000) -> str:
    """Обрезка под лимиты Discord (поле эмбеда — 1024 символа)."""
    text = "" if text is None else str(text)
    return text if len(text) <= limit else text[:limit - 1] + "…"


def is_user(obj: Any) -> bool:
    return isinstance(obj, (disnake.Member, disnake.User))


def user_text(user: Any) -> str:
    """Безопасное описание пользователя: Member / User / Object / None."""
    if user is None:
        return "Неизвестно"
    name = getattr(user, "name", None)
    suffix = f" · {name}" if name else ""
    bot_mark = " 🤖" if getattr(user, "bot", False) else ""
    return f"<@{user.id}>{suffix}{bot_mark}\n`{user.id}`"


def role_text(role: Any) -> str:
    if isinstance(role, disnake.Role):
        return role.mention
    name = getattr(role, "name", None) or "роль"
    return f"**{name}** (`{role.id}`)"


def channel_text(channel: Any) -> str:
    if channel is None:
        return "—"
    if isinstance(channel, disnake.Object):
        return f"<#{channel.id}>"
    return getattr(channel, "mention", f"<#{channel.id}>")


def set_actor(embed: disnake.Embed, user: Any, fallback: str = "Неизвестно") -> None:
    if is_user(user):
        name = user.display_name + (" 🤖" if user.bot else "")
        embed.set_author(name=name, icon_url=user.display_avatar.url)
    elif user is not None:
        embed.set_author(name=f"ID {user.id}")
    else:
        embed.set_author(name=fallback)


def fmt_value(v: Any) -> str:
    """Превращает любое значение из AuditLogDiff в читаемый текст."""
    if v is None:
        return "—"
    if isinstance(v, bool):
        return "да" if v else "нет"
    if isinstance(v, datetime):
        return disnake.utils.format_dt(v, "f")
    if isinstance(v, disnake.Asset):
        return f"[ссылка]({v.url})"
    if isinstance(v, disnake.Role):
        return v.mention
    if isinstance(v, (disnake.Member, disnake.User)):
        return v.mention
    if isinstance(v, disnake.Object):
        name = getattr(v, "name", None)
        return f"{name} (`{v.id}`)" if name else f"`{v.id}`"
    if isinstance(v, disnake.abc.GuildChannel):
        return v.mention
    if isinstance(v, disnake.Colour):
        return f"`{v}`"
    if isinstance(v, tuple):          # (target, PermissionOverwrite)
        return fmt_value(v[0]) if v else "—"
    if isinstance(v, (list, set)):
        items = [fmt_value(x) for x in list(v)[:10]]
        return ", ".join(items) if items else "—"
    if isinstance(v, (int, float)):
        return f"`{v}`"
    if isinstance(v, str):
        return cut(v, 200) or "—"
    name = getattr(v, "name", None)   # enum-значения disnake
    return str(name if name is not None else v)


def perms_diff(old: Any, new: Any) -> Tuple[List[str], List[str]]:
    o = dict(old) if old is not None else {}
    n = dict(new) if new is not None else {}
    on = [k for k, v in n.items() if v and not o.get(k)]
    off = [k for k, v in o.items() if v and not n.get(k)]
    return on, off


def _perm_list(names: List[str], limit: int = 12) -> str:
    shown = ", ".join(f"`{x}`" for x in names[:limit])
    if len(names) > limit:
        shown += f" …и ещё {len(names) - limit}"
    return shown


def format_changes(entry: disnake.AuditLogEntry, skip: Tuple[str, ...] = ()) -> str:
    """Текст изменений из entry.before / entry.after (entry.changes НЕ итерируется!)."""
    before = dict(iter(entry.before))
    after = dict(iter(entry.after))
    category = entry.category
    lines: List[str] = []

    for key in dict.fromkeys([*before, *after]):
        if key in skip:
            continue
        old, new = before.get(key), after.get(key)
        label = FIELD_NAMES.get(key, key)

        if isinstance(old, disnake.Permissions) or isinstance(new, disnake.Permissions):
            on, off = perms_diff(old, new)
            parts = []
            if on:
                parts.append("➕ " + _perm_list(on))
            if off:
                parts.append("➖ " + _perm_list(off))
            if parts:
                lines.append(f"**{label}:** " + " | ".join(parts))
            continue

        if category == disnake.AuditLogActionCategory.create:
            lines.append(f"**{label}:** {fmt_value(new)}")
        elif category == disnake.AuditLogActionCategory.delete:
            lines.append(f"**{label}:** {fmt_value(old)}")
        else:
            lines.append(f"**{label}:** {fmt_value(old)} → {fmt_value(new)}")

    return cut("\n".join(lines), 1000)


# ───────────────────────── Базовый ког ─────────────────────────

class AuditBase(commands.Cog):
    """Базовый класс для всех когов аудита"""

    def __init__(self, bot, channel_type: Optional[str] = None):
        self.bot = bot
        self.db = getattr(bot, "db", None)
        self.channel_type = channel_type
        self._seen_entries: deque = deque(maxlen=2000)

    async def cog_load(self):
        if self.channel_type:
            log.info(f"✅ Загружен {self.channel_type} аудит")

    def already_seen(self, entry_id: int) -> bool:
        if entry_id in self._seen_entries:
            return True
        self._seen_entries.append(entry_id)
        return False

    @staticmethod
    def is_audit_channel(channel_id: Optional[int]) -> bool:
        """Не логируем то, что происходит в самих audit-каналах (защита от петли)."""
        return channel_id in AUDIT_CHANNEL_IDS

    async def get_audit_channel(self, guild: disnake.Guild, channel_type: str) -> Optional[disnake.TextChannel]:
        channel_id = AUDIT_CHANNELS.get(channel_type)
        if not channel_id:
            log.warning(f"⚠️ Нет ID для типа канала {channel_type} в AUDIT_CHANNELS")
            return None

        channel = self.bot.get_channel(channel_id)
        if channel is None:
            try:
                channel = await self.bot.fetch_channel(channel_id)
            except disnake.HTTPException as e:
                log.warning(f"⚠️ Канал {channel_type} ({channel_id}) недоступен: {e}")
                return None

        # Событие пришло с другого сервера — в ваши каналы не пишем
        if getattr(channel, "guild", None) is None or channel.guild.id != guild.id:
            return None

        if not isinstance(channel, disnake.TextChannel):
            log.warning(f"⚠️ Канал {channel_type} ({channel_id}) не является текстовым")
            return None
        return channel

    async def send_to_channel(self, guild: disnake.Guild, channel_type: str, embed: disnake.Embed):
        try:
            channel = await self.get_audit_channel(guild, channel_type)
            if channel:
                await channel.send(embed=embed, allowed_mentions=disnake.AllowedMentions.none())
        except disnake.Forbidden:
            log.error(f"❌ Нет прав писать в канал {channel_type} на сервере {guild.name}")
        except Exception:
            log.exception(f"❌ Ошибка отправки в {channel_type} на сервере {guild.name}")



def setup(bot):
    pass
