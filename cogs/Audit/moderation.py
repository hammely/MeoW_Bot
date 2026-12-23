# cogs/Audit/moderation.py
import asyncio
import time
from typing import Any, Dict, Optional, Union

import disnake
from disnake.ext import commands

from .base import (AuditBase, channel_text, cut, format_changes, now,
                   role_text, set_actor, user_text)

A = disnake.AuditLogAction

MOD_ACTIONS = {
    A.kick: ("👢 Кик", 0xFF0000),
    A.ban: ("🔨 Бан", 0xFF0000),
    A.unban: ("🔓 Разбан", 0x00FF00),
    A.member_update: ("👤 Изменение участника", 0xFFA500),
    A.member_role_update: ("👑 Изменение ролей", 0xFFA500),
    A.member_move: ("🔄 Перемещение в голосовой канал", 0xFFA500),
    A.member_disconnect: ("🔇 Отключение от голосового канала", 0xFF0000),
    A.member_prune: ("🧹 Очистка неактивных участников", 0xFF0000),
    A.automod_timeout: ("🤖 Тайм-аут от автомодерации", 0xFF0000),
}


class ModerationAudit(AuditBase):
    """Наказания, ники, роли, перемещения/кики из голосовых каналов"""

    MARK_TTL = 15  # сек: сколько действует метка "это уже залогировано вручную"

    def __init__(self, bot):
        super().__init__(bot, channel_type='moderation')
        self._marks: Dict[tuple, float] = {}

    # ───────── Метки против дублей ─────────

    def _mark(self, guild_id: int, target_id: int, kind: str):
        t = time.monotonic()
        self._marks = {k: v for k, v in self._marks.items() if v > t}
        self._marks[(guild_id, target_id, kind)] = t + self.MARK_TTL

    def _is_marked(self, guild_id: int, target_id: int, kind: str) -> bool:
        return self._marks.get((guild_id, target_id, kind), 0) > time.monotonic()

    # ───────── Главный обработчик аудит-лога ─────────

    @commands.Cog.listener()
    async def on_audit_log_entry_create(self, entry: disnake.AuditLogEntry):
        if entry.action not in MOD_ACTIONS:
            return
        if self.already_seen(entry.id):
            return

        guild = entry.guild
        actor, target = entry.user, entry.target
        target_id = getattr(target, "id", None)
        title, color = MOD_ACTIONS[entry.action]

        before = dict(iter(entry.before))
        after = dict(iter(entry.after))
        changed = set(before) | set(after)

        if entry.action is A.member_update:
            if changed <= {"nick"}:
                return  # ники обрабатывает on_member_update (там видно и самосмену)
            if "timeout" in changed:
                until = after.get("timeout")
                title = "⏳ Тайм-аут выдан" if until else "✅ Тайм-аут снят"
                color = 0xFF0000 if until else 0x00FF00
            elif "mute" in changed or "deaf" in changed:
                title = "🎙️ Серверный мут / деафен"

        # Бот сам выдал наказание/роль и уже записал это вручную -> не дублируем
        if actor is not None and actor.id == self.bot.user.id and target_id is not None:
            await asyncio.sleep(2)  # ручной лог может прийти чуть позже записи аудита
            kind = "role" if entry.action is A.member_role_update else "punish"
            if self._is_marked(guild.id, target_id, kind):
                return

        embed = disnake.Embed(color=color, title=f"🛡️ {title}", timestamp=entry.created_at)
        set_actor(embed, actor)

        no_target = (A.member_move, A.member_disconnect, A.member_prune)
        if target is not None and entry.action not in no_target:
            embed.add_field(name="👤 Цель", value=user_text(target), inline=True)
        embed.add_field(name="👮 Исполнитель", value=user_text(actor), inline=True)

        extra = entry.extra
        if entry.action is A.member_move and extra:
            embed.add_field(name="➡️ В канал", value=channel_text(getattr(extra, "channel", None)), inline=True)
            embed.add_field(name="📊 Перемещено", value=f"{getattr(extra, 'count', '?')} уч.", inline=True)
            embed.set_footer(text="Discord не сообщает, кого именно переместили — смотрите канал voice")
        elif entry.action is A.member_disconnect and extra:
            embed.add_field(name="📊 Отключено", value=f"{getattr(extra, 'count', '?')} уч.", inline=True)
            embed.set_footer(text="Discord не сообщает, кого именно отключили — смотрите канал voice")
        elif entry.action is A.member_prune and extra:
            embed.add_field(name="📊 Удалено", value=f"{getattr(extra, 'members_removed', '?')} уч.", inline=True)
            embed.add_field(name="📅 Неактивны дней", value=str(getattr(extra, 'delete_member_days', '?')), inline=True)
        elif entry.action is A.automod_timeout and extra:
            embed.add_field(name="📜 Правило", value=cut(getattr(extra, "rule_name", "?"), 200), inline=True)

        if entry.action is A.member_role_update:
            added, removed = after.get("roles") or [], before.get("roles") or []
            if added:
                embed.add_field(name="➕ Выданы", value=cut("\n".join(role_text(r) for r in added)), inline=False)
            if removed:
                embed.add_field(name="➖ Сняты", value=cut("\n".join(role_text(r) for r in removed)), inline=False)
        else:
            changes = format_changes(entry)
            if changes:
                embed.add_field(name="📊 Изменения", value=changes, inline=False)

        if entry.reason:
            embed.add_field(name="📝 Причина", value=cut(entry.reason), inline=False)

        if not embed.footer.text:
            embed.set_footer(text=f"ID записи: {entry.id}")
        await self.send_to_channel(guild, self.channel_type, embed)

    # ───────── Смена ника (вручную, ПКМ, ботом, самим пользователем) ─────────

    @commands.Cog.listener()
    async def on_member_update(self, before: disnake.Member, after: disnake.Member):
        if before.nick == after.nick:
            return

        await asyncio.sleep(2)  # запись аудита появляется с небольшой задержкой
        moderator: Optional[Any] = None
        reason = None
        try:
            async for e in after.guild.audit_logs(limit=15, action=A.member_update):
                if e.target is None or e.target.id != after.id:
                    continue
                if (now() - e.created_at).total_seconds() > 15:
                    break
                if "nick" in dict(iter(e.after)) or "nick" in dict(iter(e.before)):
                    moderator, reason = e.user, e.reason
                    break
        except disnake.HTTPException:
            pass

        embed = disnake.Embed(color=0xFFA500, title="🛡️ ✏️ Изменение ника", timestamp=now())
        set_actor(embed, moderator or after)
        embed.add_field(name="👤 Пользователь", value=user_text(after), inline=True)
        if moderator is None or moderator.id == after.id:
            who = "Сам пользователь"
        else:
            who = user_text(moderator)
        embed.add_field(name="👮 Изменил", value=who, inline=True)
        embed.add_field(name="📝 Было", value=cut(before.nick) or "*(без ника)*", inline=False)
        embed.add_field(name="📝 Стало", value=cut(after.nick) or "*(без ника)*", inline=False)
        if reason:
            embed.add_field(name="📋 Причина", value=cut(reason), inline=False)
        await self.send_to_channel(after.guild, self.channel_type, embed)

    # ───────── Публичные методы для других когов ─────────

    async def log_moderation(self, guild: disnake.Guild, action: str, moderator: disnake.Member,
                             target: disnake.User, details: Optional[Dict[str, Any]] = None,
                             color: int = 0x2F3136):
        details = details or {}
        self._mark(guild.id, target.id, "punish")

        embed = disnake.Embed(color=color, title=f"🛡️ {action}", timestamp=now())
        set_actor(embed, moderator)
        embed.add_field(name="👤 Нарушитель", value=user_text(target), inline=True)
        embed.add_field(name="👮 Модератор", value=user_text(moderator), inline=True)

        if 'duration' in details:
            embed.add_field(name="⏱ Длительность", value=f"{details['duration']} часов", inline=True)
        if 'reason' in details:
            embed.add_field(name="📝 Причина", value=cut(details['reason']), inline=False)
        until = details.get('until')
        if until:
            embed.add_field(name="⏰ Снимется", value=disnake.utils.format_dt(until, style='R'), inline=True)

        embed.set_footer(text="Действие выполнено")
        await self.send_to_channel(guild, self.channel_type, embed)

    async def log_automod(self, guild: disnake.Guild, target: disnake.User,
                          action: str, details: Dict[str, Any]):
        self._mark(guild.id, target.id, "punish")
        embed = disnake.Embed(color=0xFFA500, title=f"🤖 {action}", timestamp=now())
        embed.set_thumbnail(url=target.display_avatar.url)
        embed.add_field(name="👤 Пользователь", value=user_text(target), inline=True)
        if 'reason' in details:
            embed.add_field(name="📝 Причина", value=cut(details['reason']), inline=False)
        await self.send_to_channel(guild, self.channel_type, embed)

    async def _role_embed(self, member: disnake.Member, title: str, color: int,
                          moderator: Optional[Union[disnake.Member, disnake.User]],
                          reason: str = "Не указана") -> disnake.Embed:
        self._mark(member.guild.id, member.id, "role")
        embed = disnake.Embed(color=color, title=title, timestamp=now())
        if moderator:
            set_actor(embed, moderator)
        else:
            embed.set_author(name="Бот", icon_url=self.bot.user.display_avatar.url)
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.add_field(name="👤 Пользователь", value=user_text(member), inline=True)
        embed.add_field(name="👮 Исполнитель", value=user_text(moderator) if moderator else "🤖 Система", inline=True)
        return embed

    async def log_role_add(self, member: disnake.Member, role: disnake.Role,
                           moderator: Optional[Union[disnake.Member, disnake.User]] = None,
                           reason: str = "Не указана"):
        embed = await self._role_embed(member, "➕ Роль выдана", 0x00FF00, moderator)
        embed.add_field(name="🎭 Роль", value=f"{role.mention}\n`{role.id}`", inline=True)
        if reason != "Не указана":
            embed.add_field(name="📝 Причина", value=cut(reason), inline=False)
        await self.send_to_channel(member.guild, self.channel_type, embed)

    async def log_role_remove(self, member: disnake.Member, role: disnake.Role,
                              moderator: Optional[Union[disnake.Member, disnake.User]] = None,
                              reason: str = "Не указана"):
        embed = await self._role_embed(member, "➖ Роль снята", 0xFF0000, moderator)
        embed.add_field(name="🎭 Роль", value=f"{role.mention}\n`{role.id}`", inline=True)
        if reason != "Не указана":
            embed.add_field(name="📝 Причина", value=cut(reason), inline=False)
        await self.send_to_channel(member.guild, self.channel_type, embed)

    async def log_role_update(self, member: disnake.Member, old_roles: set, new_roles: set,
                              moderator: Optional[disnake.Member] = None):
        added, removed = new_roles - old_roles, old_roles - new_roles
        if not added and not removed:
            return
        embed = await self._role_embed(member, "🔄 Роли обновлены", 0xFFA500, moderator)
        if added:
            embed.add_field(name="✅ Добавлены", value=cut("\n".join(f"➕ {r.mention}" for r in added)), inline=False)
        if removed:
            embed.add_field(name="❌ Удалены", value=cut("\n".join(f"➖ {r.mention}" for r in removed)), inline=False)
        await self.send_to_channel(member.guild, self.channel_type, embed)



def setup(bot):
    bot.add_cog(ModerationAudit(bot))
