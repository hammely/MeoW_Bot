# cogs/Economy/top.py
import asyncio
import disnake
from disnake.ext import commands
from disnake.ui import Container, Section, TextDisplay, Button, Separator

from utils.emojis import (
    COIN_EMOJI, STAR_EMOJI, SPARKLES_EMOJI,
    POINT_EMOJI, CLOSE_EMOJI, WARN_EMOJI
)

TOP_EMOJI = "<:top_meow:1484675104804700250>"
CUP1_EMOJI = "<:cup1_meow:1484676381488189490>"
CUP2_EMOJI = "<:cup2_meow:1484676395262017626>"
CUP3_EMOJI = "<:cup3_meow:1484676404040958054>"
SPARKL_EMOJI = "<:sparkl_meow:1484681746938200295>"

CATEGORIES_MAP = {
    'money': {
        'db_field': 'money',
        'title': 'Деньги',
        'emoji': COIN_EMOJI,
        'display': '💰 Деньги',
        'formatter': lambda v: f"{v} {COIN_EMOJI}",
    },
    'exp': {
        'db_field': 'total_score',
        'title': 'Опыт',
        'emoji': STAR_EMOJI,
        'display': '📊 Опыт',
        'formatter': None,  # уровень вычисляется отдельно (async)
    },
    'voice': {
        'db_field': 'voice',
        'title': 'Голосовая активность',
        'emoji': SPARKL_EMOJI,
        'display': '🎤 Голосовая активность',
        'formatter': lambda v: f"{v // 60}ч {v % 60}м",
    },
    'messages': {
        'db_field': 'messages',
        'title': 'Сообщения',
        'emoji': POINT_EMOJI,
        'display': '💬 Сообщения',
        'formatter': lambda v: f"{v} сообщ.",
    },
    'rep': {
        'db_field': 'reputation',
        'title': 'Репутация',
        'emoji': STAR_EMOJI,
        'display': '⭐ Репутация',
        'formatter': lambda v: f"{v} реп.",
    },
}


class TopCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db
        self.message_tasks = {}

    @commands.slash_command(name='топ', description='🏆 Посмотреть топ пользователей')
    async def top(
        self,
        interaction: disnake.AppCmdInter,
        category: str = commands.Param(
            choices=[
                '💰 Деньги',
                '📊 Опыт',
                '🎤 Голосовая активность',
                '💬 Сообщения',
                '⭐ Репутация'
            ],
            default='💰 Деньги'
        )
    ):
        key = {
            '💰 Деньги': 'money',
            '📊 Опыт': 'exp',
            '🎤 Голосовая активность': 'voice',
            '💬 Сообщения': 'messages',
            '⭐ Репутация': 'rep'
        }[category]

        config = CATEGORIES_MAP[key]
        top_list = await self._get_filtered_top(interaction.guild, config)

        container = await self._create_top_container(
            interaction=interaction,
            top_list=top_list,
            category=category,
            config=config
        )

        await interaction.response.send_message(components=[container], ephemeral=False)

        msg = await interaction.original_response()
        await self._schedule_message_deletion(msg)

    async def _get_filtered_top(self, guild: disnake.Guild, config: dict) -> list:
        top_data = await self.db.get_top(config['db_field'])
        top_list = list(top_data) if top_data else []

        excluded_ids = set()
        excluded_ids.add(0)

        current_member_ids = {member.id for member in guild.members}
        for member in guild.members:
            if member.bot:
                excluded_ids.add(member.id)

        try:
            async for ban_entry in guild.bans():
                excluded_ids.add(ban_entry.user.id)
        except disnake.Forbidden:
            pass
        except Exception as e:
            print(f"⚠️ Не удалось получить список банов: {e}")

        filtered = []
        for user_id, value in top_list:
            if user_id in excluded_ids:
                continue
            if user_id not in current_member_ids:
                continue
            filtered.append((user_id, value))
        return filtered

    async def _format_value(self, config: dict, value: int) -> str:
        """Форматирует значение в зависимости от категории. Для опыта — уровень + очки."""
        if config['db_field'] == 'total_score':
            level_info = await self.db.get_user_level(value)
            level = level_info['current_level']
            return f"Ур. {level} • {value} очков"
        formatter = config.get('formatter')
        if callable(formatter):
            return formatter(value)
        return str(value)

    async def _create_top_container(
        self,
        interaction: disnake.AppCmdInter,
        top_list: list,
        category: str,
        config: dict,
        page: int = 0,
        message_id: int = 0
    ) -> Container:
        page_size = 5
        total_pages = max(1, (len(top_list) + page_size - 1) // page_size)
        page = max(0, min(page, total_pages - 1))

        start = page * page_size
        end = start + page_size
        page_top = top_list[start:end]

        components = [
            Section(
                TextDisplay(content=f"{TOP_EMOJI} **Топ пользователей**"),
                TextDisplay(content=f"Категория: **{category}**"),
                accessory=Button(
                    label="Закрыть",
                    custom_id=f"top_close_{message_id}" if message_id else "top_close",
                    emoji=CLOSE_EMOJI,
                    style=disnake.ButtonStyle.gray
                )
            ),
            Separator(divider=True, spacing=disnake.SeparatorSpacing.large)
        ]

        if not page_top:
            components.append(
                Section(
                    TextDisplay(content="Пока нет данных"),
                    TextDisplay(content="Будьте первым!"),
                    accessory=Button(
                        label="—",
                        custom_id="noop_empty",
                        style=disnake.ButtonStyle.gray,
                        disabled=True
                    )
                )
            )
        else:
            for idx, (user_id, value) in enumerate(page_top, start + 1):
                user_obj = self.bot.get_user(user_id)
                user_name = user_obj.display_name if user_obj else f"*ID: {user_id}*"

                if idx == 1:
                    place = CUP1_EMOJI
                elif idx == 2:
                    place = CUP2_EMOJI
                elif idx == 3:
                    place = CUP3_EMOJI
                else:
                    place = STAR_EMOJI

                value_text = await self._format_value(config, value)

                components.append(
                    Section(
                        TextDisplay(content=f"{place} **{user_name}**"),
                        TextDisplay(content=value_text),
                        accessory=Button(
                            label=f"#{idx}",
                            custom_id=f"noop_top_{idx}",
                            style=disnake.ButtonStyle.gray,
                            disabled=True
                        )
                    )
                )

                if idx < end and idx < len(page_top) + start:
                    components.append(
                        Separator(divider=False, spacing=disnake.SeparatorSpacing.small)
                    )

        if total_pages > 1:
            components.append(
                Separator(divider=True, spacing=disnake.SeparatorSpacing.large)
            )

            cat_key = {
                '💰 Деньги': 'money',
                '📊 Опыт': 'exp',
                '🎤 Голосовая активность': 'voice',
                '💬 Сообщения': 'messages',
                '⭐ Репутация': 'rep'
            }.get(category, 'money')

            pagination_row = disnake.ui.ActionRow()
            pagination_row.add_button(
                label="◀",
                custom_id=f"top_page_{page - 1}_{cat_key}",
                style=disnake.ButtonStyle.gray,
                disabled=(page == 0)
            )
            pagination_row.add_button(
                label=f"{page + 1}/{total_pages}",
                custom_id=f"noop_page_{page}",
                style=disnake.ButtonStyle.gray,
                disabled=True
            )
            pagination_row.add_button(
                label="▶",
                custom_id=f"top_page_{page + 1}_{cat_key}",
                style=disnake.ButtonStyle.gray,
                disabled=(page >= total_pages - 1)
            )
            components.append(pagination_row)

        return Container(*components, accent_colour=disnake.Colour(0xFF0084))

    @commands.Cog.listener()
    async def on_button_click(self, interaction: disnake.MessageInteraction):
        custom_id = interaction.component.custom_id
        if custom_id is None:
            return

        if not custom_id.startswith("top_"):
            return

        if interaction.message.id in self.message_tasks:
            self.message_tasks[interaction.message.id].cancel()
            del self.message_tasks[interaction.message.id]

        if interaction.message.interaction_metadata:
            if interaction.message.interaction_metadata.user.id != interaction.author.id:
                await interaction.response.send_message(
                    f"{WARN_EMOJI} Это не ваш топ! Используйте `/топ`.",
                    ephemeral=True
                )
                return

        if custom_id.startswith("top_close"):
            if interaction.message.id in self.message_tasks:
                self.message_tasks[interaction.message.id].cancel()
                del self.message_tasks[interaction.message.id]
            await interaction.message.delete()
            await interaction.response.send_message(
                f"{CLOSE_EMOJI} Топ закрыт.",
                ephemeral=True
            )
            return

        elif custom_id.startswith("top_page_"):
            parts = custom_id.replace("top_page_", "").split("_", 1)
            page = int(parts[0])
            category_key = parts[1] if len(parts) > 1 else "money"

            config = CATEGORIES_MAP.get(category_key, CATEGORIES_MAP['money'])
            category = config['display']

            top_list = await self._get_filtered_top(interaction.guild, config)

            container = await self._create_top_container(
                interaction=interaction,
                top_list=top_list,
                category=category,
                config=config,
                page=page,
                message_id=interaction.message.id
            )
            await interaction.response.edit_message(components=[container])

        await self._schedule_message_deletion(interaction.message)

    async def _schedule_message_deletion(self, message: disnake.Message, delay: int = 30):
        async def delete_later():
            await asyncio.sleep(delay)
            try:
                await message.delete()
            except:
                pass

        if message.id in self.message_tasks:
            self.message_tasks[message.id].cancel()

        task = asyncio.create_task(delete_later())
        self.message_tasks[message.id] = task

    def cog_unload(self):
        for task in self.message_tasks.values():
            task.cancel()
        self.message_tasks.clear()


def setup(bot):
    bot.add_cog(TopCog(bot))