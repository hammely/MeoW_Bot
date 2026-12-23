# cogs/Profile/transaction_commands.py
import asyncio
import disnake
from disnake.ext import commands
from disnake.ui import Container, Section, TextDisplay, Button, Separator
from datetime import datetime
from typing import Dict, List, Any, Union

from utils.emojis import (
    COIN_EMOJI, SPARKLES_EMOJI,
    CLOSE_EMOJI, WARN_EMOJI, CHECK_EMOJI,
    POINT_EMOJI, BOARD_EMOJI
)

SORT_UP_EMOJI = "<:SORT_UP:1498706305731264604>"
SORT_DOWN_EMOJI = "<:SORT_DOWN:1498706520521703455>"
RESET_EMOJI = "<:RESET_meow:1498706092757094460>"


class TransactionCommands(commands.Cog):
    """Ког для управления историей транзакций"""

    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db
        self.message_tasks: Dict[int, asyncio.Task] = {}
        self._cached_transactions: Dict[int, List[Any]] = {}
        self._current_sort: Dict[int, str] = {}
        self.accent_color = disnake.Colour(0xFF0084)

    @commands.slash_command(name='транзакции', description="📜 История операций со счетом")
    async def transaction(self, interaction: disnake.CommandInteraction):
        transactions = await self.db.get_transactions(interaction.author.id, limit=50)

        if not transactions:
            container = Container(
                Section(
                    TextDisplay(content=f"{BOARD_EMOJI} **ИСТОРИЯ ОПЕРАЦИЙ**\nЗаписей пока нет."),
                    accessory=Button(
                        label="Закрыть",
                        custom_id="trans_close",
                        emoji=CLOSE_EMOJI,
                        style=disnake.ButtonStyle.gray
                    )
                ),
                accent_colour=self.accent_color
            )
            await interaction.response.send_message(components=[container], ephemeral=True)
            return

        container = self._create_transaction_container(transactions, interaction.author, 0, 0)
        await interaction.response.send_message(components=[container])

        msg = await interaction.original_response()
        self._cached_transactions[msg.id] = transactions
        self._current_sort[msg.id] = "default"
        await self._schedule_message_deletion(msg)

    def _create_transaction_container(
        self,
        transactions: list,
        author: Union[disnake.Member, disnake.User],
        page: int = 0,
        message_id: int = 0
    ) -> Container:
        page_size = 5
        total_pages = max(1, (len(transactions) + page_size - 1) // page_size)
        page = max(0, min(page, total_pages - 1))

        start = page * page_size
        end = start + page_size
        page_transactions = transactions[start:end]

        components = [
            Section(
                TextDisplay(content=f"{BOARD_EMOJI} **ИСТОРИЯ ОПЕРАЦИЙ**\nВсего: **{len(transactions)}** записей"),
                accessory=Button(
                    label="Закрыть",
                    custom_id=f"trans_close_{message_id}" if message_id else "trans_close",
                    emoji=CLOSE_EMOJI,
                    style=disnake.ButtonStyle.gray
                )
            ),
            Separator(divider=True, spacing=disnake.SeparatorSpacing.large)
        ]

        for row in page_transactions:
            try:
                time_obj = datetime.strptime(row[3].split('.')[0], '%Y-%m-%d %H:%M:%S')
                time_fmt = disnake.utils.format_dt(time_obj, style='f')
            except:
                time_fmt = row[3]

            is_positive = row[2] > 0
            sign = "+" if is_positive else ""

            components.append(
                Section(
                    TextDisplay(content=f"**{row[4]}**\n{POINT_EMOJI} {time_fmt}"),
                    accessory=Button(
                        label=f"{sign}{row[2]}",
                        custom_id=f"noop_t_{row[0]}",
                        style=disnake.ButtonStyle.green if is_positive else disnake.ButtonStyle.red,
                        disabled=True
                    )
                )
            )

        if total_pages > 1:
            components.append(Separator(divider=True, spacing=disnake.SeparatorSpacing.large))

            nav_row = disnake.ui.ActionRow()
            nav_row.add_button(
                label="◀",
                custom_id=f"trans_page_{page - 1}_{message_id}",
                style=disnake.ButtonStyle.gray,
                disabled=(page == 0)
            )
            nav_row.add_button(
                label=f"{page + 1}/{total_pages}",
                custom_id="page_counter",
                style=disnake.ButtonStyle.gray,
                disabled=True
            )
            nav_row.add_button(
                label="▶",
                custom_id=f"trans_page_{page + 1}_{message_id}",
                style=disnake.ButtonStyle.gray,
                disabled=(page >= total_pages - 1)
            )
            components.append(nav_row)

            filter_row = disnake.ui.ActionRow()
            filter_row.add_button(
                label="Крупные",
                custom_id=f"trans_sort_max_{message_id}",
                emoji=SORT_UP_EMOJI,
                style=disnake.ButtonStyle.gray
            )
            filter_row.add_button(
                label="Мелкие",
                custom_id=f"trans_sort_min_{message_id}",
                emoji=SORT_DOWN_EMOJI,
                style=disnake.ButtonStyle.gray
            )
            filter_row.add_button(
                label="Сброс",
                custom_id=f"trans_sort_res_{message_id}",
                emoji=RESET_EMOJI,
                style=disnake.ButtonStyle.gray
            )
            components.append(filter_row)

        return Container(*components, accent_colour=self.accent_color)

    @commands.Cog.listener()
    async def on_button_click(self, interaction: disnake.MessageInteraction):
        custom_id = interaction.component.custom_id
        if not custom_id or not custom_id.startswith("trans_"):
            return

        if interaction.message.interaction_metadata:
            if interaction.message.interaction_metadata.user.id != interaction.author.id:
                await interaction.response.send_message(
                    f"{WARN_EMOJI} Это не ваши транзакции!",
                    ephemeral=True
                )
                return

        self._cancel_deletion(interaction.message.id)
        parts = custom_id.split("_")

        if "close" in custom_id:
            msg_id = interaction.message.id
            self._cached_transactions.pop(msg_id, None)
            self._current_sort.pop(msg_id, None)
            try:
                await interaction.message.delete()
            except (disnake.NotFound, disnake.Forbidden):
                pass
            return

        msg_id = int(parts[-1]) if parts[-1].isdigit() else 0

        transactions = self._cached_transactions.get(msg_id)
        if not transactions:
            transactions = await self.db.get_transactions(interaction.author.id, limit=50)
            self._cached_transactions[msg_id] = transactions

        if "page" in custom_id:
            page = int(parts[2])
            container = self._create_transaction_container(
                transactions, interaction.author, page, msg_id
            )
            await interaction.response.edit_message(components=[container])

        elif "sort" in custom_id:
            sort_type = parts[2]

            if sort_type == "max":
                sorted_trans = sorted(transactions, key=lambda x: abs(x[2]), reverse=True)
            elif sort_type == "min":
                sorted_trans = sorted(transactions, key=lambda x: abs(x[2]))
            else:
                sorted_trans = await self.db.get_transactions(interaction.author.id, limit=50)

            self._cached_transactions[msg_id] = sorted_trans
            container = self._create_transaction_container(
                sorted_trans, interaction.author, 0, msg_id
            )
            await interaction.response.edit_message(components=[container])

        await self._schedule_message_deletion(interaction.message)

    def _cancel_deletion(self, msg_id: int):
        if msg_id in self.message_tasks:
            self.message_tasks[msg_id].cancel()
            self.message_tasks.pop(msg_id, None)

    async def _schedule_message_deletion(self, message: disnake.Message, delay: int = 60):
        self._cancel_deletion(message.id)

        async def delete_later():
            await asyncio.sleep(delay)
            try:
                await message.delete()
            except (disnake.NotFound, disnake.Forbidden):
                pass
            finally:
                self._cached_transactions.pop(message.id, None)
                self._current_sort.pop(message.id, None)
                self.message_tasks.pop(message.id, None)

        task = asyncio.create_task(delete_later())
        self.message_tasks[message.id] = task

    def cog_unload(self):
        for task in self.message_tasks.values():
            task.cancel()
        self.message_tasks.clear()


def setup(bot):
    bot.add_cog(TransactionCommands(bot))