# cogs/Moderation/punishment_history.py
import disnake
from disnake.ext import commands
from datetime import datetime
from typing import List

from utils.paginator import PaginatorView


class PunishmentHistory(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db

    async def add_punishment(self, user_id: int, moderator_id: int, pun_type: str,
                             reason: str = "", duration: int = 0, auto: bool = False):
        """Добавляет запись о наказании в БД"""
        current_time = int(datetime.now().timestamp())
        expires = current_time + (duration * 3600) if duration > 0 else 0

        await self.db.execute('''
            INSERT INTO punishments 
            (user_id, moderator_id, type, reason, duration, time, expires, auto) 
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (user_id, moderator_id, pun_type, reason, duration, current_time, expires, auto))

    async def get_user_punishments(self, user_id: int, limit: int = 50) -> List[tuple]:
        """Получает историю наказаний пользователя"""
        return await self.db.fetchall('''
            SELECT * FROM punishments 
            WHERE user_id = ? 
            ORDER BY time DESC LIMIT ?
        ''', (user_id, limit))

    @commands.slash_command(
        name='история',
        description='[МОДЕРАЦИЯ] Показать историю наказаний пользователя',
        default_member_permissions=disnake.Permissions(manage_messages=True)
    )
    async def punishment_history(self, interaction: disnake.AppCmdInter, user: disnake.User):
        """Показывает полную историю наказаний пользователя"""
        if not isinstance(interaction.author, disnake.Member):
            embed = disnake.Embed(
                color=0xFCFDEB,
                title="❌ Ошибка",
                description="Эта команда доступна только на сервере!"
            )
            return await interaction.response.send_message(embed=embed, ephemeral=True)

        mod_role_id = 1280108879082029149
        if not any(role.id == mod_role_id for role in interaction.author.roles):
            embed = disnake.Embed(
                color=0xFCFDEB,
                title="❌ Ошибка доступа",
                description="У вас нет прав модератора!"
            )
            return await interaction.response.send_message(embed=embed, ephemeral=True)

        await interaction.response.defer(ephemeral=True)

        punishments = await self.get_user_punishments(user.id, limit=50)

        if not punishments:
            embed = disnake.Embed(
                color=0xFF0084,
                title=f"📜 История наказаний - {user.display_name}",
                description="У пользователя нет наказаний"
            )
            embed.set_thumbnail(url=user.display_avatar.url)
            await interaction.followup.send(embed=embed)
            return

        embeds = []
        text = ""
        count = 0

        for p in punishments:
            count += 1
            pun_time = datetime.fromtimestamp(p[6])
            time_str = pun_time.strftime("%d.%m.%Y %H:%M")

            mod = self.bot.get_user(p[2])
            mod_name = mod.display_name if mod else f"ID:{p[2]}"

            type_emoji = {
                'warn': '⚠️',
                'mute': '🔇',
                'ban': '🔨'
            }.get(p[3], '📌')

            duration_str = f" на {p[5]}ч" if p[5] > 0 else ""
            auto_str = " (авто)" if p[8] else ""

            text += f"**{count}.** {type_emoji} **{p[3].upper()}**{auto_str}{duration_str}\n"
            text += f"└ 📅 {time_str} | Мод: {mod_name}\n"
            text += f"└ 📝 {p[4] or 'Причина не указана'}\n\n"

            if count % 5 == 0 or count == len(punishments):
                embed = disnake.Embed(
                    color=0xFF0084,
                    title=f"📜 История наказаний - {user.display_name}",
                    description=text
                )
                embed.set_thumbnail(url=user.display_avatar.url)
                embed.set_footer(text=f"Всего записей: {len(punishments)}")
                embeds.append(embed)
                text = ""

        if len(embeds) == 1:
            await interaction.followup.send(embed=embeds[0])
        else:
            view = PaginatorView(embeds, interaction.author, True)
            await interaction.followup.send(embed=embeds[0], view=view)


def setup(bot):
    bot.add_cog(PunishmentHistory(bot))