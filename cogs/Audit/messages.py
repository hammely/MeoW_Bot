# cogs/Audit/messages.py
import disnake
from disnake.ext import commands

from .base import AuditBase, channel_text, cut, now, set_actor, user_text

A = disnake.AuditLogAction


class MessageAudit(AuditBase):
    """Логирование сообщений: удаление / изменение (включая ботов)"""

    def __init__(self, bot):
        super().__init__(bot, channel_type='messages')

    # ───────── Сообщения из кэша ─────────

    @commands.Cog.listener()
    async def on_message_edit(self, before: disnake.Message, after: disnake.Message):
        if before.guild is None or before.content == after.content:
            return
        if self.is_audit_channel(before.channel.id):
            return

        embed = disnake.Embed(color=0xFFA500, title="✏️ Сообщение изменено", timestamp=now())
        set_actor(embed, before.author)
        embed.add_field(name="👤 Автор", value=user_text(before.author), inline=True)
        embed.add_field(name="📢 Канал", value=before.channel.mention, inline=True)
        embed.add_field(name="🔗 Ссылка", value=f"[Перейти]({before.jump_url})", inline=True)
        embed.add_field(name="📝 Было", value=cut(before.content) or "*(пусто)*", inline=False)
        embed.add_field(name="📝 Стало", value=cut(after.content) or "*(пусто)*", inline=False)
        embed.set_footer(text=f"ID сообщения: {before.id}")
        await self.send_to_channel(before.guild, self.channel_type, embed)

    @commands.Cog.listener()
    async def on_message_delete(self, message: disnake.Message):
        if message.guild is None or self.is_audit_channel(message.channel.id):
            return

        embed = disnake.Embed(color=0xFF0000, title="🗑️ Сообщение удалено", timestamp=now())
        set_actor(embed, message.author)
        embed.add_field(name="👤 Автор", value=user_text(message.author), inline=True)
        embed.add_field(name="📢 Канал", value=message.channel.mention, inline=True)
        embed.add_field(name="📝 Содержимое", value=cut(message.content) or "*(пусто)*", inline=False)

        if message.attachments:
            files = "\n".join(f"[{f.filename}]({f.url})" for f in message.attachments)
            embed.add_field(name="📎 Вложения", value=cut(files), inline=False)

        embed.set_footer(text=f"ID сообщения: {message.id}")
        await self.send_to_channel(message.guild, self.channel_type, embed)

    # ───────── Сообщения НЕ из кэша (raw-события) ─────────

    @commands.Cog.listener()
    async def on_raw_message_delete(self, payload: disnake.RawMessageDeleteEvent):
        if payload.cached_message is not None:      # уже обработано on_message_delete
            return
        guild = self.bot.get_guild(payload.guild_id) if payload.guild_id else None
        if guild is None or self.is_audit_channel(payload.channel_id):
            return

        embed = disnake.Embed(color=0xFF0000, title="🗑️ Сообщение удалено", timestamp=now())
        embed.description = "*Сообщения не было в кэше бота — автор и текст неизвестны.*"
        embed.add_field(name="📢 Канал", value=f"<#{payload.channel_id}>", inline=True)
        embed.set_footer(text=f"ID сообщения: {payload.message_id}")
        await self.send_to_channel(guild, self.channel_type, embed)

    @commands.Cog.listener()
    async def on_raw_message_edit(self, payload: disnake.RawMessageUpdateEvent):
        if payload.cached_message is not None:      # уже обработано on_message_edit
            return
        data = payload.data or {}
        if not data.get("edited_timestamp") or "content" not in data:
            return                                  # обновление эмбеда, не правка текста
        guild = self.bot.get_guild(payload.guild_id) if payload.guild_id else None
        if guild is None or self.is_audit_channel(payload.channel_id):
            return

        author = data.get("author") or {}
        author_id = author.get("id")
        embed = disnake.Embed(color=0xFFA500, title="✏️ Сообщение изменено", timestamp=now())
        embed.description = "*Сообщения не было в кэше бота — старый текст неизвестен.*"
        if author_id:
            mark = " 🤖" if author.get("bot") else ""
            embed.add_field(name="👤 Автор", value=f"<@{author_id}>{mark}\n`{author_id}`", inline=True)
        embed.add_field(name="📢 Канал", value=f"<#{payload.channel_id}>", inline=True)
        url = f"https://discord.com/channels/{guild.id}/{payload.channel_id}/{payload.message_id}"
        embed.add_field(name="🔗 Ссылка", value=f"[Перейти]({url})", inline=True)
        embed.add_field(name="📝 Стало", value=cut(data.get("content")) or "*(пусто)*", inline=False)
        embed.set_footer(text=f"ID сообщения: {payload.message_id}")
        await self.send_to_channel(guild, self.channel_type, embed)

    @commands.Cog.listener()
    async def on_raw_bulk_message_delete(self, payload: disnake.RawBulkMessageDeleteEvent):
        guild = self.bot.get_guild(payload.guild_id) if payload.guild_id else None
        if guild is None or self.is_audit_channel(payload.channel_id):
            return
        await self._send_bulk(guild, f"<#{payload.channel_id}>", len(payload.message_ids),
                              list(payload.cached_messages))

    # ───────── Кто удалил (запись аудита) ─────────

    @commands.Cog.listener()
    async def on_audit_log_entry_create(self, entry: disnake.AuditLogEntry):
        if entry.action not in (A.message_delete, A.message_bulk_delete):
            return
        if self.already_seen(entry.id):
            return

        extra = entry.extra
        count = getattr(extra, "count", "?")
        embed = disnake.Embed(color=0xFF0000, title="🧹 Сообщения удалены модератором", timestamp=entry.created_at)
        set_actor(embed, entry.user)
        embed.add_field(name="👮 Исполнитель", value=user_text(entry.user), inline=True)
        if entry.action is A.message_delete:
            embed.add_field(name="👤 Автор сообщений", value=user_text(entry.target), inline=True)
            channel = getattr(extra, "channel", None)
        else:
            channel = entry.target
        if channel is not None:
            if self.is_audit_channel(channel.id):
                return
            embed.add_field(name="📢 Канал", value=channel_text(channel), inline=True)
        embed.add_field(name="📊 Количество", value=str(count), inline=True)
        embed.set_footer(text=f"ID записи: {entry.id}")
        await self.send_to_channel(entry.guild, self.channel_type, embed)

    # ───────── Публичный метод (если его вызывают из команды purge) ─────────

    async def log_bulk_delete(self, channel: disnake.TextChannel, messages: list, moderator=None):
        """ВНИМАНИЕ: массовое удаление уже ловится on_raw_bulk_message_delete.
        Если вызываете это из своей purge-команды — получите дубль, уберите вызов."""
        if messages:
            await self._send_bulk(channel.guild, channel.mention, len(messages), messages, moderator)

    async def _send_bulk(self, guild, channel_mention: str, total: int, cached: list, moderator=None):
        authors = {}
        for msg in cached:
            authors[msg.author] = authors.get(msg.author, 0) + 1

        embed = disnake.Embed(color=0xFF0000, title="🗑️ Массовое удаление сообщений", timestamp=now())
        embed.add_field(name="📢 Канал", value=channel_mention, inline=True)
        embed.add_field(name="📊 Количество", value=f"{total} сообщений", inline=True)
        if moderator:
            embed.add_field(name="👮 Модератор", value=moderator.mention, inline=True)
        if authors:
            text = "\n".join(f"{a.mention}{' 🤖' if a.bot else ''}: {c}" for a, c in authors.items())
            embed.add_field(name=f"👤 Авторы (в кэше {len(cached)} из {total})", value=cut(text), inline=False)
        await self.send_to_channel(guild, self.channel_type, embed)



def setup(bot):
    bot.add_cog(MessageAudit(bot))
