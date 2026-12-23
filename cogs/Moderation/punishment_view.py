# cogs/Moderation/punishment_view.py
import disnake
from datetime import datetime, timedelta
from typing import Optional, Union

ROLE_IDS = {
    'warn': 1483532075616174233,
    'mute': 1468311697038115049,
    'ban': 1483532200367493242,
}

from .modals import WarnReasonModal, PunishmentDurationModal


class PunishmentView(disnake.ui.View):
    def __init__(self, cog, user: disnake.User, member: Optional[disnake.Member], moderator: disnake.Member):
        super().__init__(timeout=300)
        self.cog = cog
        self.user = user
        self.member = member
        self.moderator = moderator

    async def interaction_check(self, interaction: disnake.MessageInteraction) -> bool:
        if interaction.author.id != self.moderator.id:
            embed = disnake.Embed(
                color=0xFF0000,
                title="❌ Ошибка доступа",
                description="Эта панель доступна только модератору, который её открыл!"
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return False
        return True

    async def get_member(self, guild: disnake.Guild) -> Optional[disnake.Member]:
        return guild.get_member(self.user.id)

    async def update_panel(self, interaction: Union[disnake.MessageInteraction, disnake.ModalInteraction]):
        current_member = await self.get_member(interaction.guild)
        embed = self.cog.create_user_info_embed(self.user, current_member)
        await interaction.response.edit_message(embed=embed, view=self)

    async def apply_punishment(self, interaction: Union[disnake.MessageInteraction, disnake.ModalInteraction],
                               pun_type: str, duration: int, reason: str = ""):
        role_id = ROLE_IDS.get(pun_type)
        if not role_id:
            await interaction.response.send_message("❌ Роль не найдена!", ephemeral=True)
            return

        role = interaction.guild.get_role(role_id)
        if not role:
            await interaction.response.send_message("❌ Роль не найдена!", ephemeral=True)
            return

        current_member = await self.get_member(interaction.guild)
        if not current_member:
            await interaction.response.send_message("❌ Пользователь не на сервере!", ephemeral=True)
            return

        await current_member.add_roles(role)

        role_audit = self.cog.bot.get_cog('ModerationAudit')
        if role_audit:
            await role_audit.log_role_add(
                member=current_member,
                role=role,
                moderator=self.moderator,
                reason=f"Наказание: {pun_type} на {duration}ч - {reason}"
            )

        self.cog.warn_data.set_punishment(self.user.id, pun_type, duration)

        audit_cog = self.cog.bot.get_cog('ModerationAudit')
        if audit_cog:
            await audit_cog.log_moderation(
                interaction.guild,
                f"Выдан {pun_type.upper()}",
                self.moderator,
                self.user,
                {
                    "duration": duration,
                    "reason": reason,
                    "until": datetime.now() + timedelta(hours=duration)
                },
                color=0xFF0000
            )

        history_cog = self.cog.bot.get_cog('PunishmentHistory')
        if history_cog:
            await history_cog.add_punishment(
                self.user.id,
                self.moderator.id,
                pun_type,
                reason,
                duration,
                auto=False
            )

        try:
            until = datetime.now() + timedelta(hours=duration)
            until_discord = disnake.utils.format_dt(until, style='R')

            embed = disnake.Embed(
                color=0xFF0000,
                title=f"🔨 Вы получили наказание",
                description=f"**Тип:** {pun_type.upper()}\n**Длительность:** {duration}ч\n**Причина:** {reason}\n\nСнимется: {until_discord}"
            )
            await current_member.send(embed=embed)
        except:
            pass

        await self.update_panel(interaction)

    async def remove_punishment(self, interaction: disnake.MessageInteraction, pun_type: str):
        role_id = ROLE_IDS.get(pun_type)
        if not role_id:
            await interaction.response.send_message("❌ Роль не найдена!", ephemeral=True)
            return

        role = interaction.guild.get_role(role_id)
        if not role:
            await interaction.response.send_message("❌ Роль не найдена!", ephemeral=True)
            return

        current_member = await self.get_member(interaction.guild)
        if current_member and role in current_member.roles:
            await current_member.remove_roles(role)

            role_audit = self.cog.bot.get_cog('ModerationAudit')
            if role_audit:
                await role_audit.log_role_remove(
                    member=current_member,
                    role=role,
                    moderator=self.moderator,
                    reason=f"Снятие наказания: {pun_type}"
                )

        audit_cog = self.cog.bot.get_cog('ModerationAudit')
        if audit_cog:
            await audit_cog.log_moderation(
                interaction.guild,
                f"Снят {pun_type.upper()}",
                self.moderator,
                self.user,
                {"reason": "Снято модератором"},
                color=0x00FF00
            )

        self.cog.warn_data.remove_punishment(self.user.id)

        history_cog = self.cog.bot.get_cog('PunishmentHistory')
        if history_cog:
            await history_cog.add_punishment(
                self.user.id,
                self.moderator.id,
                f"un{pun_type}",
                f"Снято модератором",
                0,
                auto=False
            )

        await self.update_panel(interaction)

    @disnake.ui.button(label="Предупреждение", style=disnake.ButtonStyle.gray, emoji="<:warn_meow:1483029877262258268>", row=0)
    async def warn_button(self, button: disnake.ui.Button, interaction: disnake.MessageInteraction):
        modal = WarnReasonModal(self, self.moderator)
        await interaction.response.send_modal(modal)

    @disnake.ui.button(label="Мут", style=disnake.ButtonStyle.gray, emoji="<:mute_meow:1483029936016199701>", row=0)
    async def mute_button(self, button: disnake.ui.Button, interaction: disnake.MessageInteraction):
        modal = PunishmentDurationModal(self, "mute", self.moderator)
        await interaction.response.send_modal(modal)

    @disnake.ui.button(label="Бан", style=disnake.ButtonStyle.gray, emoji="<:ban_meow:1483029996145475604>", row=0)
    async def ban_button(self, button: disnake.ui.Button, interaction: disnake.MessageInteraction):
        modal = PunishmentDurationModal(self, "ban", self.moderator)
        await interaction.response.send_modal(modal)

    @disnake.ui.button(label="Снять", style=disnake.ButtonStyle.gray, emoji="<:remove_meow:1483030128819699722>", row=1)
    async def remove_button(self, button: disnake.ui.Button, interaction: disnake.MessageInteraction):
        active_pun = self.cog.warn_data.check_punishment(self.user.id)
        if active_pun:
            await self.remove_punishment(interaction, active_pun["type"])
        else:
            await interaction.response.send_message("❌ Нет активных наказаний!", ephemeral=True)

    @disnake.ui.button(label="Обновить", style=disnake.ButtonStyle.gray, emoji="<:refresh_meow:1483030081294172294>", row=1)
    async def refresh_button(self, button: disnake.ui.Button, interaction: disnake.MessageInteraction):
        current_member = await self.get_member(interaction.guild)
        embed = self.cog.create_user_info_embed(self.user, current_member)
        await interaction.response.edit_message(embed=embed, view=self)

    @disnake.ui.button(label="Закрыть", style=disnake.ButtonStyle.gray, emoji="<:close_meow:1483030197237321768>", row=1)
    async def close_button(self, button: disnake.ui.Button, interaction: disnake.MessageInteraction):
        await interaction.response.defer()
        try:
            await interaction.message.delete()
        except (disnake.NotFound, disnake.Forbidden):
            pass


def setup(bot):
    pass