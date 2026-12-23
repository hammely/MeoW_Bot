# cogs/Moderation/mod_panel.py
import disnake
from disnake.ext import commands, tasks
from datetime import datetime
from typing import Optional, Dict

from .warn_data import WarnData
from .punishment_view import PunishmentView

MOD_ROLE_ID = 1280108879082029149


class ModPanel(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.warn_data = WarnData()
        self.active_panels: Dict[int, int] = {}
        self.check_expired_punishments.start()

    def cog_unload(self):
        self.check_expired_punishments.cancel()

    @tasks.loop(minutes=5)
    async def check_expired_punishments(self):
        for guild in self.bot.guilds:
            for user_id, pun in list(self.warn_data.punishments.items()):
                if datetime.now().timestamp() >= pun["until"]:
                    member = guild.get_member(user_id)
                    if member:
                        role_id = self._get_role_id(pun["type"])
                        if role_id:
                            role = guild.get_role(role_id)
                            if role and role in member.roles:
                                await member.remove_roles(role)

                                audit_cog = self.bot.get_cog('ModerationAudit')
                                if audit_cog:
                                    await audit_cog.log_automod(
                                        guild,
                                        member,
                                        "Наказание снято автоматически",
                                        {"reason": f"Истек срок {pun['type']}"}
                                    )

                                try:
                                    embed = disnake.Embed(
                                        color=0x00FF00,
                                        title="✅ Наказание снято",
                                        description=f"Ваше наказание **{pun['type']}** истекло."
                                    )
                                    await member.send(embed=embed)
                                except:
                                    pass

                    self.warn_data.remove_punishment(user_id)

    @check_expired_punishments.before_loop
    async def before_check(self):
        await self.bot.wait_until_ready()

    def _get_role_id(self, pun_type: str) -> Optional[int]:
        from .punishment_view import ROLE_IDS
        return ROLE_IDS.get(pun_type)

    def has_mod_role(self, member: disnake.Member) -> bool:
        return any(role.id == MOD_ROLE_ID for role in member.roles)

    def _format_warns_history(self, user_id: int) -> str:
        if user_id not in self.warn_data.warns or not self.warn_data.warns[user_id]:
            return "```\nНет нарушений\n```"

        recent_warns = self.warn_data.warns[user_id][-5:]
        recent_warns.reverse()

        lines = []
        for i, warn in enumerate(recent_warns, 1):
            warn_time = datetime.fromtimestamp(warn["time"])
            days_ago = (datetime.now() - warn_time).days

            if days_ago == 0:
                time_str = "сегодня"
            elif days_ago == 1:
                time_str = "вчера"
            else:
                time_str = f"{days_ago} д назад"

            mod = self.bot.get_user(warn["mod"])
            mod_name = mod.display_name if mod else "Неизвестно"

            if warn.get("auto", False):
                action = "🤖 Мут (авто)"
            else:
                action = f"⚠️ Пред"

            lines.append(f"{i}. {action} {time_str}")
            lines.append(f"   └ {warn['reason'][:30]}")
            lines.append(f"   └ Мод: {mod_name}")

        return "```\n" + "\n".join(lines) + "\n```"

    def create_user_info_embed(self, user: disnake.User, member: Optional[disnake.Member] = None) -> disnake.Embed:
        display_member = member if member else user

        display_name = display_member.display_name
        joined_date = member.joined_at.strftime("%d.%m.%Y") if member and member.joined_at else "Неизвестно"
        created_date = user.created_at.strftime("%d.%m.%Y")

        warns_text = self._format_warns_history(user.id)

        embed = disnake.Embed(
            title="Модерация пользователя",
            color=0xFF0084,
            timestamp=datetime.now()
        )

        embed.add_field(name="Ник", value=f"`{display_name}`", inline=True)
        embed.add_field(name="ID", value=f"`{user.id}`", inline=True)
        embed.add_field(name="Последние нарушения", value=warns_text, inline=False)
        embed.add_field(name="Присоединился:", value=f"`{joined_date}`", inline=True)
        embed.add_field(name="Аккаунт создан:", value=f"`{created_date}`", inline=True)
        embed.set_thumbnail(url=display_member.display_avatar.url)
        embed.set_footer(text="Выберите действие с помощью кнопок ниже")

        return embed

    @commands.slash_command(
        name='наказать',
        description='[МОДЕРАЦИЯ] Открыть панель наказаний',
        default_member_permissions=disnake.Permissions(manage_messages=True)
    )
    async def punish_panel(self, interaction: disnake.AppCmdInter, user: disnake.User):
        if not isinstance(interaction.author, disnake.Member):
            embed = disnake.Embed(
                color=0xFCFDEB,
                title="❌ Ошибка",
                description="Эта команда доступна только на сервере!"
            )
            return await interaction.response.send_message(embed=embed, ephemeral=True)

        if not self.has_mod_role(interaction.author):
            embed = disnake.Embed(
                color=0xFCFDEB,
                title="❌ Ошибка доступа",
                description="У вас нет прав модератора!"
            )
            return await interaction.response.send_message(embed=embed, ephemeral=True)

        member = interaction.guild.get_member(user.id) if interaction.guild else None

        if member and self.has_mod_role(member):
            embed = disnake.Embed(
                color=0xFCFDEB,
                title="❌ Ошибка",
                description="Нельзя наказать модератора!"
            )
            return await interaction.response.send_message(embed=embed, ephemeral=True)

        if user.bot:
            embed = disnake.Embed(
                color=0xFF0000,
                title="❌ Ошибка",
                description="Нельзя наказать бота!"
            )
            return await interaction.response.send_message(embed=embed, ephemeral=True)

        embed = self.create_user_info_embed(user, member)
        view = PunishmentView(self, user, member, interaction.author)

        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)


def setup(bot):
    bot.add_cog(ModPanel(bot))