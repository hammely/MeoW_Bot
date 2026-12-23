# cogs/Audit/voice.py
import disnake
from disnake.ext import commands

from .base import AuditBase, now, set_actor


class VoiceAudit(AuditBase):
    """Логирование голосовой активности: вход / выход / переход (включая ботов)"""

    def __init__(self, bot):
        super().__init__(bot, channel_type='voice')

    @commands.Cog.listener()
    async def on_voice_state_update(self, member: disnake.Member, before: disnake.VoiceState,
                                    after: disnake.VoiceState):
        if before.channel == after.channel:     # мут/деафен/стрим — не наш случай
            return

        if before.channel is None:
            await self._send(member, "🔊 Вход в голосовой канал", 0x00FF00,
                             [("📢 Канал", after.channel.mention, True)])
        elif after.channel is None:
            await self._send(member, "🔇 Выход из голосового канала", 0xFF0000,
                             [("📢 Канал", before.channel.mention, True)])
        else:
            await self._send(member, "🔄 Переход между каналами", 0xFFA500,
                             [("⬅️ Из канала", before.channel.mention, True),
                              ("➡️ В канал", after.channel.mention, True)])

    async def _send(self, member: disnake.Member, title: str, color: int, fields: list):
        embed = disnake.Embed(color=color, title=title, timestamp=now())
        set_actor(embed, member)
        embed.add_field(name="👤 Пользователь", value=member.mention + (" 🤖" if member.bot else ""), inline=True)
        for name, value, inline in fields:
            embed.add_field(name=name, value=value, inline=inline)
        embed.add_field(name="🆔 ID", value=f"`{member.id}`", inline=True)
        await self.send_to_channel(member.guild, self.channel_type, embed)



def setup(bot):
    bot.add_cog(VoiceAudit(bot))
