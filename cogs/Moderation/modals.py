# cogs/Moderation/modals.py
import disnake
from datetime import datetime
from .warn_data import AUTOMOD_SETTINGS


class WarnReasonModal(disnake.ui.Modal):
    def __init__(self, view, moderator: disnake.Member):
        self.view = view
        self.moderator = moderator
        components = [
            disnake.ui.TextInput(
                label="Причина предупреждения",
                placeholder="Введите причину...",
                custom_id="reason",
                style=disnake.TextInputStyle.paragraph,
                max_length=100,
                required=True
            )
        ]
        super().__init__(title="⚠️ Выдача предупреждения", components=components)

    async def callback(self, interaction: disnake.ModalInteraction):
        reason = interaction.text_values["reason"]

        warn_count = self.view.cog.warn_data.add_warn(
            self.view.user.id,
            self.moderator.id,
            reason,
            auto=False
        )

        history_cog = self.view.cog.bot.get_cog('PunishmentHistory')
        if history_cog:
            await history_cog.add_punishment(
                self.view.user.id,
                self.moderator.id,
                'warn',
                reason,
                0,
                auto=False
            )

        audit_cog = self.view.cog.bot.get_cog('ModerationAudit')
        if audit_cog:
            await audit_cog.log_moderation(
                interaction.guild,
                "Выдано предупреждение",
                self.moderator,
                self.view.user,
                {
                    "reason": reason,
                    "warn_count": warn_count
                },
                color=0xFFA500
            )

        if warn_count >= AUTOMOD_SETTINGS['max_warns']:
            await self.view.apply_punishment(
                interaction,
                "mute",
                AUTOMOD_SETTINGS['auto_mute_duration'],
                f"Автоматический мут после {warn_count} предупреждений"
            )

            self.view.cog.warn_data.warns[self.view.user.id] = []
            self.view.cog.warn_data.save_data()

            audit_cog = self.view.cog.bot.get_cog('ModerationAudit')
            if audit_cog:
                await audit_cog.log_automod(
                    interaction.guild,
                    self.view.user,
                    "Автоматический мут",
                    {
                        "reason": f"{warn_count} предупреждений",
                        "duration": AUTOMOD_SETTINGS['auto_mute_duration']
                    }
                )

            if history_cog:
                await history_cog.add_punishment(
                    self.view.user.id,
                    self.moderator.id,
                    'mute',
                    f"Автоматический мут после {warn_count} предупреждений",
                    AUTOMOD_SETTINGS['auto_mute_duration'],
                    auto=True
                )

            embed = disnake.Embed(
                color=0xFF0084,
                title="<:warn_meow:1483029877262258268> Автомод",
                description=f"Пользователь получил **{warn_count}** предупреждений. Автоматический мут на **{AUTOMOD_SETTINGS['auto_mute_duration']}ч**."
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
        else:
            current_member = await self.view.get_member(interaction.guild)
            embed = self.view.cog.create_user_info_embed(self.view.user, current_member)
            await interaction.response.edit_message(embed=embed, view=self.view)

            followup_embed = disnake.Embed(
                color=0xFF0084,
                title="<:check_meow:1483250735058780251> Предупреждение выдано",
                description=f"Предупреждение #{warn_count} выдано {self.view.user.mention}\nПричина: {reason}"
            )
            await interaction.followup.send(embed=followup_embed, ephemeral=True)


class PunishmentDurationModal(disnake.ui.Modal):
    def __init__(self, view, pun_type: str, moderator: disnake.Member):
        self.view = view
        self.pun_type = pun_type
        self.moderator = moderator

        components = [
            disnake.ui.TextInput(
                label="Длительность (часы)",
                placeholder="Введите количество часов...",
                custom_id="duration",
                style=disnake.TextInputStyle.short,
                max_length=3,
                required=True
            ),
            disnake.ui.TextInput(
                label="Причина",
                placeholder="Введите причину...",
                custom_id="reason",
                style=disnake.TextInputStyle.paragraph,
                max_length=100,
                required=False
            )
        ]

        title = "🔇 Мут" if pun_type == "mute" else "🔨 Бан"
        super().__init__(title=title, components=components)

    async def callback(self, interaction: disnake.ModalInteraction):
        try:
            duration = int(interaction.text_values["duration"])
            if duration <= 0:
                raise ValueError
        except:
            embed = disnake.Embed(
                color=0x555D62,
                title="<:closes_meow:1483250780625567925> Ошибка",
                description="Длительность должна быть положительным числом!"
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        reason = interaction.text_values.get("reason", "Не указана")

        await self.view.apply_punishment(interaction, self.pun_type, duration, reason)

        embed = disnake.Embed(
            color=0xFF0084,
            title="<:check_meow:1483250735058780251> Наказание применено",
            description=f"{'Мут' if self.pun_type == 'mute' else 'Бан'} выдан {self.view.user.mention}\n"
                        f"Длительность: {duration}ч\nПричина: {reason}"
        )
        await interaction.followup.send(embed=embed, ephemeral=True)


def setup(bot):
    pass