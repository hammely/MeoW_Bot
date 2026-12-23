# cogs/Audit/users.py
import time

import disnake
from disnake.ext import commands

from .base import VERIFIED_ROLE_ID, AuditBase, cut, now, set_actor


class UserAudit(AuditBase):
    """Новые пользователи, выходы и верификация"""

    def __init__(self, bot):
        super().__init__(bot, channel_type='users')
        self._verified_at = {}

    @commands.Cog.listener()
    async def on_member_join(self, member: disnake.Member):
        age_days = (now() - member.created_at).days
        embed = disnake.Embed(color=0x00FF00, title="👋 Новый пользователь", timestamp=now())
        set_actor(embed, member)
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.add_field(name="Пользователь", value=member.mention + (" 🤖" if member.bot else ""), inline=True)
        embed.add_field(name="ID", value=f"`{member.id}`", inline=True)
        embed.add_field(
            name="Аккаунт создан",
            value=f"{disnake.utils.format_dt(member.created_at, 'D')} ({age_days} дн. назад)"
                  + ("\n⚠️ Очень новый аккаунт" if age_days < 7 else ""),
            inline=False,
        )
        await self.send_to_channel(member.guild, self.channel_type, embed)

    @commands.Cog.listener()
    async def on_member_remove(self, member: disnake.Member):
        embed = disnake.Embed(color=0xFF0000, title="👋 Пользователь вышел", timestamp=now())
        set_actor(embed, member)
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.add_field(name="Пользователь", value=member.mention + (" 🤖" if member.bot else ""), inline=True)
        embed.add_field(name="ID", value=f"`{member.id}`", inline=True)

        if member.joined_at:
            days = (now() - member.joined_at).days
            embed.add_field(name="Пробыл на сервере", value=f"{days} дн.", inline=True)

        roles = [r.mention for r in member.roles if r != member.guild.default_role]
        if roles:
            embed.add_field(name="Роли", value=cut(", ".join(roles)), inline=False)
        embed.set_footer(text="Если это кик или бан — подробности в канале модерации")
        await self.send_to_channel(member.guild, self.channel_type, embed)

    @commands.Cog.listener()
    async def on_member_update(self, before: disnake.Member, after: disnake.Member):
        """Автоопределение верификации."""
        passed_screening = before.pending and not after.pending
        got_role = (
            VERIFIED_ROLE_ID is not None
            and not any(r.id == VERIFIED_ROLE_ID for r in before.roles)
            and any(r.id == VERIFIED_ROLE_ID for r in after.roles)
        )
        if passed_screening or got_role:
            await self.log_verification(after)

    async def log_verification(self, member: disnake.Member):
        """Можно вызывать вручную из вашего кога верификации — дубль не появится."""
        last = self._verified_at.get(member.id, 0)
        if time.monotonic() - last < 30:
            return
        self._verified_at[member.id] = time.monotonic()

        embed = disnake.Embed(color=0xFF0084, title="✅ Пользователь верифицирован", timestamp=now())
        set_actor(embed, member)
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.add_field(name="Пользователь", value=member.mention, inline=True)
        embed.add_field(name="ID", value=f"`{member.id}`", inline=True)
        embed.add_field(name="Время верификации", value=disnake.utils.format_dt(now(), 'R'), inline=True)
        await self.send_to_channel(member.guild, self.channel_type, embed)



def setup(bot):
    bot.add_cog(UserAudit(bot))
