# cogs/Audit/server.py
import disnake
from disnake.ext import commands

from .base import (AuditBase, cut, fmt_value, format_changes, now,
                   set_actor, user_text)

A = disnake.AuditLogAction

GREEN, RED, ORANGE = 0x00FF00, 0xFF0000, 0xFFA500

SERVER_ACTIONS = {
    A.channel_create: ("➕ Создание канала", GREEN),
    A.channel_delete: ("➖ Удаление канала", RED),
    A.channel_update: ("✏️ Изменение канала", ORANGE),
    A.overwrite_create: ("➕ Права канала: создано", GREEN),
    A.overwrite_update: ("✏️ Права канала: изменено", ORANGE),
    A.overwrite_delete: ("➖ Права канала: удалено", RED),
    A.role_create: ("➕ Создание роли", GREEN),
    A.role_delete: ("➖ Удаление роли", RED),
    A.role_update: ("✏️ Изменение роли", ORANGE),
    A.guild_update: ("⚙️ Изменение сервера", ORANGE),
    A.emoji_create: ("➕ Создание эмодзи", GREEN),
    A.emoji_delete: ("➖ Удаление эмодзи", RED),
    A.emoji_update: ("✏️ Изменение эмодзи", ORANGE),
    A.sticker_create: ("➕ Создание стикера", GREEN),
    A.sticker_delete: ("➖ Удаление стикера", RED),
    A.sticker_update: ("✏️ Изменение стикера", ORANGE),
    A.webhook_create: ("➕ Создание вебхука", GREEN),
    A.webhook_delete: ("➖ Удаление вебхука", RED),
    A.webhook_update: ("✏️ Изменение вебхука", ORANGE),
    A.bot_add: ("🤖 Добавление бота", GREEN),
}

CHANNEL_ACTIONS = (A.channel_create, A.channel_update, A.channel_delete,
                   A.overwrite_create, A.overwrite_update, A.overwrite_delete)
OVERWRITE_ACTIONS = (A.overwrite_create, A.overwrite_update, A.overwrite_delete)
ROLE_ACTIONS = (A.role_create, A.role_update, A.role_delete)
DELETE_ACTIONS = (A.channel_delete, A.role_delete, A.emoji_delete,
                  A.sticker_delete, A.webhook_delete)


def describe_target(entry: disnake.AuditLogEntry, name):
    """Целью чаще всего является Object — поэтому работаем только с .id и именем из diff."""
    target, action = entry.target, entry.action
    if target is None or isinstance(target, disnake.Guild):
        return None
    if action is A.bot_add:
        return user_text(target)

    deleted = action in DELETE_ACTIONS
    if action in CHANNEL_ACTIONS:
        label = f"**#{name or '?'}**" if deleted else f"<#{target.id}>"
    elif action in ROLE_ACTIONS:
        label = f"**@{name or '?'}**" if deleted else f"<@&{target.id}>"
    else:
        label = f"**{name or getattr(target, 'name', None) or '?'}**"
    return f"{label}\n`{target.id}`"


class ServerAudit(AuditBase):
    """Каналы, роли, эмодзи, стикеры, вебхуки и настройки сервера"""

    def __init__(self, bot):
        super().__init__(bot, channel_type='server')

    @commands.Cog.listener()
    async def on_audit_log_entry_create(self, entry: disnake.AuditLogEntry):
        if entry.action not in SERVER_ACTIONS:
            return
        if self.already_seen(entry.id):
            return

        title, color = SERVER_ACTIONS[entry.action]
        before = dict(iter(entry.before))
        after = dict(iter(entry.after))
        name = after.get("name") or before.get("name")

        embed = disnake.Embed(color=color, title=f"⚙️ {title}", timestamp=entry.created_at)
        set_actor(embed, entry.user)

        target_text = describe_target(entry, name)
        if target_text:
            embed.add_field(name="🎯 Цель", value=target_text, inline=True)

        if entry.action in OVERWRITE_ACTIONS and entry.extra is not None:
            embed.add_field(name="🎭 Для кого", value=fmt_value(entry.extra), inline=True)

        embed.add_field(name="👮 Исполнитель", value=user_text(entry.user), inline=True)

        skip = ("id", "type") if entry.action in OVERWRITE_ACTIONS else ()
        changes = format_changes(entry, skip=skip)
        if changes:
            embed.add_field(name="📊 Изменения", value=changes, inline=False)

        if entry.reason:
            embed.add_field(name="📝 Причина", value=cut(entry.reason), inline=False)

        embed.set_footer(text=f"ID записи: {entry.id}")
        await self.send_to_channel(entry.guild, self.channel_type, embed)



def setup(bot):
    bot.add_cog(ServerAudit(bot))
