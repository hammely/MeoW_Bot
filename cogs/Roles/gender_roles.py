# cogs/Roles/gender_roles.py
import disnake
from disnake.ext import commands
import logging

from utils.message_store import get_message_id, set_message_id, get_entry, clear_message_id

log = logging.getLogger(__name__)

BOY_ROLE_ID = 1279173659998683312
GIRL_ROLE_ID = 1279173659998683313
VERIFIED_ROLE_ID = 1483532909020188832

BOY_EMOJI = "<:boy_meow:1483444275172872304>"
GIRL_EMOJI = "<:girl_meow:1483444239349055670>"
VERIFIED_EMOJI = "<:check_meow:1483250735058780251>"

DECORATIVE_LINE = "assets/images/row.png"


class GenderSelect(disnake.ui.Select):
    def __init__(self, cog):
        self.cog = cog

        options = [
            disnake.SelectOption(
                label="Мальчик",
                value="boy",
                description="Выбрать роль Мальчик",
                emoji="<:boy_meow:1483444275172872304>"
            ),
            disnake.SelectOption(
                label="Девочка",
                value="girl",
                description="Выбрать роль Девочка",
                emoji="<:girl_meow:1483444239349055670>"
            )
        ]

        super().__init__(
            placeholder="Выберите ваш гендер",
            options=options,
            custom_id="gender_select",
            min_values=1,
            max_values=1
        )

    async def callback(self, interaction: disnake.MessageInteraction):
        if interaction.guild is None:
            await interaction.response.defer()
            return

        member = interaction.guild.get_member(interaction.author.id)
        if not member:
            await interaction.response.defer()
            return

        selected_gender = self.values[0]
        gender_text = "Мальчик" if selected_gender == "boy" else "Девочка"

        boy_role = interaction.guild.get_role(BOY_ROLE_ID)
        girl_role = interaction.guild.get_role(GIRL_ROLE_ID)
        verified_role = interaction.guild.get_role(VERIFIED_ROLE_ID)

        if not boy_role or not girl_role:
            await interaction.response.defer()
            return

        has_boy = boy_role in member.roles
        has_girl = girl_role in member.roles

        if (selected_gender == "boy" and has_boy) or (selected_gender == "girl" and has_girl):
            await interaction.response.defer()
            return

        roles_to_remove = []
        old_gender_role = None

        if selected_gender == "boy" and has_girl:
            roles_to_remove.append(girl_role)
            old_gender_role = girl_role
        elif selected_gender == "girl" and has_boy:
            roles_to_remove.append(boy_role)
            old_gender_role = boy_role

        verified_removed = False
        if verified_role and verified_role in member.roles:
            roles_to_remove.append(verified_role)
            verified_removed = True

        selected_role = boy_role if selected_gender == "boy" else girl_role
        roles_to_add = [selected_role]

        try:
            if roles_to_remove:
                await member.remove_roles(*roles_to_remove, reason="Смена гендера")
            await member.add_roles(*roles_to_add, reason="Выбор гендера")

            role_audit = self.cog.bot.get_cog('ModerationAudit')
            if role_audit:
                if old_gender_role:
                    await role_audit.log_role_remove(
                        member=member,
                        role=old_gender_role,
                        moderator=self.cog.bot.user,
                        reason=f"Смена гендера на {gender_text}"
                    )
                await role_audit.log_role_add(
                    member=member,
                    role=selected_role,
                    moderator=self.cog.bot.user,
                    reason=f"Выбор гендера: {gender_text}"
                )
                if verified_removed:
                    await role_audit.log_role_remove(
                        member=member,
                        role=verified_role,
                        moderator=self.cog.bot.user,
                        reason="Автоматическое снятие при выборе гендера"
                    )

        except Exception as e:
            log.error(f"Ошибка смены гендера: {e}")

        await interaction.response.defer()


class GenderRoles(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    def _make_view(self) -> disnake.ui.View:
        view = disnake.ui.View(timeout=None)
        view.add_item(GenderSelect(self))
        return view

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def gender(self, ctx: commands.Context):
        """Создает меню выбора гендера"""
        view = self._make_view()

        embed = disnake.Embed(
            title="<:star1_meow:1483237646938542163> Выбор гендера",
            description=(
                f"{BOY_EMOJI} **Мальчик** — роль для парней\n"
                f"{GIRL_EMOJI} **Девочка** — роль для девушек\n\n"
                f"Выберите ваш гендер в меню ниже ↓"
            ),
            color=0xFF0084
        )
        embed.set_image(url="attachment://row.png")
        embed.set_footer(text="Вы можете изменить свой выбор в любое время")

        file = disnake.File(DECORATIVE_LINE, filename="row.png")
        message = await ctx.send(embed=embed, view=view, file=file)

        await set_message_id(
            "gender_roles",
            message_id=message.id,
            channel_id=message.channel.id,
            guild_id=message.guild.id
        )
        log.info(f"Gender roles panel saved: message_id={message.id}")

    async def cog_load(self):
        entry = await get_entry("gender_roles")
        if not entry or not entry.get("message_id"):
            log.warning("ID сообщения выбора гендера не найден в data/messages.json")
            return

        guild = self.bot.get_guild(entry.get("guild_id")) if entry.get("guild_id") else None
        channel = guild.get_channel(entry.get("channel_id")) if guild and entry.get("channel_id") else None

        if channel:
            try:
                await channel.fetch_message(entry["message_id"])
            except disnake.NotFound:
                log.warning("Сообщение выбора гендера не найдено — сбрасываю ID")
                await clear_message_id("gender_roles")
                return
            except disnake.Forbidden:
                log.warning("Нет доступа к каналу выбора гендера — пропускаю проверку")

        self.bot.add_view(self._make_view(), message_id=entry["message_id"])
        log.info(f"Persistent view выбора гендера восстановлен для message_id={entry['message_id']}")


def setup(bot: commands.Bot):
    bot.add_cog(GenderRoles(bot))