# cogs/Verification/verify.py
import disnake
from disnake.ext import commands
import random
import logging

from utils.message_store import get_message_id, set_message_id, get_entry, clear_message_id

log = logging.getLogger(__name__)

VERIFIED_ROLE_ID = 1483532909020188832
BANNER_PATH = "assets/images/banner_verif.png"
ROW_PATH = "assets/images/row.png"


class VerifyModal(disnake.ui.Modal):
    def __init__(self):
        self.correct_code = str(random.randint(1000, 9999))
        components = [
            disnake.ui.TextInput(
                label=f"🔐 Код: {self.correct_code}",
                placeholder="Введите этот код выше",
                custom_id="code",
                style=disnake.TextInputStyle.short,
                max_length=4,
                min_length=4,
                required=True
            )
        ]
        super().__init__(
            title="Верификация",
            components=components,
            custom_id="verify_modal"
        )

    async def callback(self, interaction: disnake.ModalInteraction) -> None:
        user_code = interaction.text_values["code"]

        if user_code == self.correct_code:
            role = interaction.guild.get_role(VERIFIED_ROLE_ID)
            if role:
                await interaction.author.add_roles(role)

                # Логируем верификацию в аудит
                audit_cog = interaction.client.get_cog('UserAudit')
                if audit_cog:
                    await audit_cog.log_verification(interaction.author)

                embed = disnake.Embed(
                    color=0xFF0084,
                    title="Верификация пройдена!",
                    description="Добро пожаловать на сервер!"
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
            else:
                await interaction.response.send_message("Роль не найдена!", ephemeral=True)
        else:
            await interaction.response.send_message(
                f"Неверный код! Правильный код: {self.correct_code}",
                ephemeral=True
            )


class ButtonView(disnake.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @disnake.ui.button(
        label="🔐 Верификация",
        style=disnake.ButtonStyle.gray,
        custom_id="verify_button"
    )
    async def verify_button(self, button: disnake.ui.Button, interaction: disnake.Interaction):
        if interaction.guild is None:
            return

        member = interaction.guild.get_member(interaction.author.id)
        if not member:
            return

        verified_role = interaction.guild.get_role(VERIFIED_ROLE_ID)
        if verified_role and verified_role in member.roles:
            await interaction.response.send_message("✅ Вы уже верифицированы!", ephemeral=True)
            return

        await interaction.response.send_modal(VerifyModal())


class Verify(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def verify(self, ctx):
        """Создает сообщение с кнопкой для верификации"""

        # Эмбед с баннером
        embed_banner = disnake.Embed(color=0xFF0084)
        embed_banner.set_image(url="attachment://banner_verif.png")

        # Основной эмбед
        embed_main = disnake.Embed(
            title="<:ring_meow:1483236839769899199> Добро пожаловать в уютную норку!",
            description=(
                "```Прежде чем начать тыгыдыкать по чатам и шуршать новостями, "
                "нужно подтвердить, что ты не робот, а самый настоящий пушистик "
                "(или хотя бы добрый человек)!```\n"
                "**Чтобы получить доступ ко всем мяу-возможностям:**\n"
                "<:point_meow:1483238443206316113> Нажми на кнопку ниже.\n"
                "<:point_meow:1483238443206316113> Тебе покажется секретный кото-код.\n"
                "<:point_meow:1483238443206316113> Введи его и мур-мур, ты с нами!"
            ),
            color=0xFF0084
        )
        embed_main.set_footer(text="Ждем тебя в стае! Мяу!")

        files = [
            disnake.File(BANNER_PATH, filename="banner_verif.png"),
            disnake.File(ROW_PATH, filename="row.png")
        ]

        message = await ctx.send(
            embeds=[embed_banner, embed_main],
            view=ButtonView(),
            files=files
        )

        # Сохраняем ID сообщения в data/messages.json
        await set_message_id(
            "verification",
            message_id=message.id,
            channel_id=message.channel.id,
            guild_id=message.guild.id
        )
        log.info(f"Верификация сохранена: message_id={message.id}, channel_id={message.channel.id}")

        await ctx.send(f"✅ Сообщение создано! ID: `{message.id}`")

    async def cog_load(self):
        """Восстанавливаем persistent view по сохранённому ID."""
        entry = await get_entry("verification")
        if not entry or not entry.get("message_id"):
            log.warning("ID сообщения верификации не найден в data/messages.json")
            return

        guild = self.bot.get_guild(entry.get("guild_id")) if entry.get("guild_id") else None
        channel = guild.get_channel(entry.get("channel_id")) if guild and entry.get("channel_id") else None

        # Проверяем, существует ли ещё сообщение
        if channel:
            try:
                await channel.fetch_message(entry["message_id"])
            except disnake.NotFound:
                log.warning("Сообщение верификации не найдено — сбрасываю ID")
                await clear_message_id("verification")
                return
            except disnake.Forbidden:
                log.warning("Нет доступа к каналу верификации — пропускаю проверку")

        self.bot.add_view(ButtonView(), message_id=entry["message_id"])
        log.info(f"Persistent view верификации восстановлен для message_id={entry['message_id']}")


def setup(bot):
    bot.add_cog(Verify(bot))