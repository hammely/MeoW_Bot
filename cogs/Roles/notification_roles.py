# cogs/Roles/notification_roles.py
import disnake
from disnake.ext import commands
import logging

from utils.message_store import get_message_id, set_message_id, get_entry, clear_message_id

log = logging.getLogger(__name__)

MOVIE_ROLE_ID = 1284183248036954252
EVENT_ROLE_ID = 1284182953475309578

DECORATIVE_LINE = "assets/images/row.png"


class NotificationSelect(disnake.ui.Select):
    def __init__(self):
        options = [
            disnake.SelectOption(
                label="Кинотеатр",
                value="movie",
                description="Уведомления о начале просмотра фильмов",
                emoji="<:ticket_meow:1483436638322294784>"
            ),
            disnake.SelectOption(
                label="Ивенты",
                value="event",
                description="Уведомления об игровых мероприятиях",
                emoji="<:game_meow:1483438034941776043>"
            )
        ]

        super().__init__(
            placeholder="Выберите уведомления",
            options=options,
            custom_id="notification_select",
            min_values=0,
            max_values=2
        )

    async def callback(self, interaction: disnake.MessageInteraction):
        if interaction.guild is None:
            await interaction.response.defer()
            return

        member = interaction.guild.get_member(interaction.author.id)
        if not member:
            await interaction.response.defer()
            return

        role_ids = {
            'movie': MOVIE_ROLE_ID,
            'event': EVENT_ROLE_ID
        }

        selected_values = interaction.values or []

        roles_to_remove = []
        roles_to_add = []

        for key, role_id in role_ids.items():
            role = interaction.guild.get_role(role_id)
            if not role:
                continue

            if key in selected_values:
                if role not in member.roles:
                    roles_to_add.append(role)
            else:
                if role in member.roles:
                    roles_to_remove.append(role)

        try:
            if roles_to_remove:
                await member.remove_roles(*roles_to_remove, reason="Изменение уведомлений")
            if roles_to_add:
                await member.add_roles(*roles_to_add, reason="Изменение уведомлений")

            # Логируем в ModerationAudit
            audit_cog = interaction.client.get_cog('ModerationAudit')
            if audit_cog:
                for role in roles_to_remove:
                    await audit_cog.log_role_remove(
                        member=member,
                        role=role,
                        moderator=interaction.client.user,
                        reason="Отписка от уведомлений"
                    )
                for role in roles_to_add:
                    await audit_cog.log_role_add(
                        member=member,
                        role=role,
                        moderator=interaction.client.user,
                        reason="Подписка на уведомления"
                    )

        except Exception as e:
            log.error(f"Ошибка обновления уведомлений: {e}")

        await interaction.response.defer()


class NotificationView(disnake.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(NotificationSelect())


class NotificationRoles(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def notif(self, ctx: commands.Context):
        view = NotificationView()

        embed = disnake.Embed(
            title="<:star1_meow:1483237646938542163> Уведомления о мероприятиях",
            description=(
                "Чтобы получать уведомления о начале просмотра фильма или игрового ивента,\n"
                "вы можете подписаться на интересующие вас события, выбрав их в меню ниже.\n\n"
                "**<:ticket_meow:1483436638322294784> Кинотеатр** — уведомления о начале просмотра фильмов\n"
                "**<:game_meow:1483438034941776043> Ивенты** — уведомления об игровых мероприятиях\n\n"
                "Вы можете выбрать одно или оба уведомления!"
            ),
            color=0xFF0084
        )
        embed.set_image(url="attachment://row.png")
        embed.set_footer(text="Нажмите на меню ниже, чтобы выбрать уведомления")

        file = disnake.File(DECORATIVE_LINE, filename="row.png")
        message = await ctx.send(embed=embed, view=view, file=file)

        await set_message_id(
            "notification_roles",
            message_id=message.id,
            channel_id=message.channel.id,
            guild_id=message.guild.id
        )
        log.info(f"Notification roles panel saved: message_id={message.id}")

    async def cog_load(self):
        entry = await get_entry("notification_roles")
        if not entry or not entry.get("message_id"):
            log.warning("ID сообщения уведомлений не найден в data/messages.json")
            return

        guild = self.bot.get_guild(entry.get("guild_id")) if entry.get("guild_id") else None
        channel = guild.get_channel(entry.get("channel_id")) if guild and entry.get("channel_id") else None

        if channel:
            try:
                await channel.fetch_message(entry["message_id"])
            except disnake.NotFound:
                log.warning("Сообщение уведомлений не найдено — сбрасываю ID")
                await clear_message_id("notification_roles")
                return
            except disnake.Forbidden:
                log.warning("Нет доступа к каналу уведомлений — пропускаю проверку")

        self.bot.add_view(NotificationView(), message_id=entry["message_id"])
        log.info(f"Persistent view уведомлений восстановлен для message_id={entry['message_id']}")


def setup(bot):
    bot.add_cog(NotificationRoles(bot))