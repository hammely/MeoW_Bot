# cogs/Roles/game_roles.py
import disnake
from disnake.ext import commands
import logging

from utils.message_store import get_message_id, set_message_id, get_entry, clear_message_id

log = logging.getLogger(__name__)

GAME_ROLE_IDS = {
    "dota": 1483533160443805788,
    "valorant": 1483533216190300292,
    "minecraft": 1483533245294575656,
    "cs": 1483533282913030194
}

GAME_EMOJIS = {
    "dota": "<:dota_meow:1483445156945465385>",
    "valorant": "<:valorant_meow:1483445227422482543>",
    "minecraft": "<:minecraft_meow:1483445196791353407>",
    "cs": "<:counterstrike_meow:1483445097067708416>"
}

DECORATIVE_LINE = "assets/images/row.png"


class GameSelect(disnake.ui.Select):
    def __init__(self, cog):
        self.cog = cog

        options = [
            disnake.SelectOption(
                label="Dota 2",
                value="dota",
                description="MOBA от Valve",
                emoji="<:dota_meow:1483445156945465385>"
            ),
            disnake.SelectOption(
                label="Valorant",
                value="valorant",
                description="Тактический шутер от Riot",
                emoji="<:valorant_meow:1483445227422482543>"
            ),
            disnake.SelectOption(
                label="Minecraft",
                value="minecraft",
                description="Песочница с кубиками",
                emoji="<:minecraft_meow:1483445196791353407>"
            ),
            disnake.SelectOption(
                label="Counter-Strike 2",
                value="cs",
                description="Культовый шутер",
                emoji="<:counterstrike_meow:1483445097067708416>"
            )
        ]

        super().__init__(
            placeholder="Выберите игры",
            options=options,
            custom_id="games_select",
            min_values=0,
            max_values=4
        )

    async def callback(self, interaction: disnake.MessageInteraction):
        if interaction.guild is None:
            await interaction.response.defer()
            return

        member = interaction.guild.get_member(interaction.author.id)
        if not member:
            await interaction.response.defer()
            return

        all_role_ids = set(GAME_ROLE_IDS.values())
        selected_values = interaction.values or []
        chosen_role_ids = {GAME_ROLE_IDS[game] for game in selected_values}

        roles_to_remove = []
        roles_to_add = []

        for role_id in all_role_ids:
            role = interaction.guild.get_role(role_id)
            if role is None:
                continue
            if role_id in chosen_role_ids:
                if role not in member.roles:
                    roles_to_add.append(role)
            else:
                if role in member.roles:
                    roles_to_remove.append(role)

        try:
            if roles_to_remove:
                await member.remove_roles(*roles_to_remove, reason="Удаление игровых ролей")
            if roles_to_add:
                await member.add_roles(*roles_to_add, reason="Добавление игровых ролей")

            role_audit = self.cog.bot.get_cog('ModerationAudit')
            if role_audit:
                for role in roles_to_remove:
                    game_name = next((name for name, rid in GAME_ROLE_IDS.items() if rid == role.id), "неизвестная игра")
                    await role_audit.log_role_remove(
                        member=member,
                        role=role,
                        moderator=self.cog.bot.user,
                        reason=f"Убрана игровая роль: {game_name}"
                    )
                for role in roles_to_add:
                    game_name = next((name for name, rid in GAME_ROLE_IDS.items() if rid == role.id), "неизвестная игра")
                    await role_audit.log_role_add(
                        member=member,
                        role=role,
                        moderator=self.cog.bot.user,
                        reason=f"Добавлена игровая роль: {game_name}"
                    )

        except Exception as e:
            log.error(f"Ошибка обновления игровых ролей: {e}")

        await interaction.response.defer()


class GameRoles(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    def _make_view(self) -> disnake.ui.View:
        view = disnake.ui.View(timeout=None)
        view.add_item(GameSelect(self))
        return view

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def games(self, ctx: commands.Context):
        """Создает меню выбора игровых ролей"""
        view = self._make_view()

        embed = disnake.Embed(
            title="<:star1_meow:1483237646938542163> Игровые роли",
            description=(
                "Выберите игры, в которые вы играете, чтобы другие участники\n"
                "могли найти вас для совместной игры. Вы можете выбрать несколько игр!\n\n"
                f"{GAME_EMOJIS['dota']} **Dota 2** — стратегия в реальном времени\n"
                f"{GAME_EMOJIS['valorant']} **Valorant** — тактический шутер\n"
                f"{GAME_EMOJIS['minecraft']} **Minecraft** — мир кубиков\n"
                f"{GAME_EMOJIS['cs']} **Counter-Strike 2** — классический шутер\n\n"
                "Выберите игры в меню ниже ↓"
            ),
            color=0xFF0084
        )
        embed.set_image(url="attachment://row.png")
        embed.set_footer(text="Вы можете изменить свой выбор в любое время")

        file = disnake.File(DECORATIVE_LINE, filename="row.png")
        message = await ctx.send(embed=embed, view=view, file=file)

        await set_message_id(
            "game_roles",
            message_id=message.id,
            channel_id=message.channel.id,
            guild_id=message.guild.id
        )
        log.info(f"Game roles panel saved: message_id={message.id}")

    async def cog_load(self):
        entry = await get_entry("game_roles")
        if not entry or not entry.get("message_id"):
            log.warning("ID сообщения игровых ролей не найден в data/messages.json")
            return

        guild = self.bot.get_guild(entry.get("guild_id")) if entry.get("guild_id") else None
        channel = guild.get_channel(entry.get("channel_id")) if guild and entry.get("channel_id") else None

        if channel:
            try:
                await channel.fetch_message(entry["message_id"])
            except disnake.NotFound:
                log.warning("Сообщение игровых ролей не найдено — сбрасываю ID")
                await clear_message_id("game_roles")
                return
            except disnake.Forbidden:
                log.warning("Нет доступа к каналу игровых ролей — пропускаю проверку")

        self.bot.add_view(self._make_view(), message_id=entry["message_id"])
        log.info(f"Persistent view игровых ролей восстановлен для message_id={entry['message_id']}")


def setup(bot: commands.Bot):
    bot.add_cog(GameRoles(bot))