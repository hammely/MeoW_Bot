# cogs/Economy/balance.py
import asyncio
import disnake
from disnake.ext import commands
from disnake.ui import Container, Section, TextDisplay, Thumbnail, Separator
from typing import Optional
from datetime import datetime

from utils.emojis import (
    COIN_EMOJI, STAR_EMOJI, SPARKLES_EMOJI,
    CLOSE_EMOJI, WARN_EMOJI, CHECK_EMOJI,
    GROUP_EMOJI, BOARD_EMOJI, WALLET_EMOJI
)


class BalanceCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db
        self.message_tasks = {}
        self.accent_color = disnake.Colour(0xFF0084)

    @commands.slash_command(name='баланс', description='💳 Посмотреть текущее состояние счета')
    async def balance(self, interaction: disnake.AppCmdInter, member: Optional[disnake.Member] = None):
        target_member: disnake.Member
        if member is not None:
            target_member = member
        else:
            if isinstance(interaction.author, disnake.Member):
                target_member = interaction.author
            else:
                return await interaction.response.send_message(
                    f"{WARN_EMOJI} Команда доступна только на сервере.",
                    ephemeral=True
                )

        if target_member.bot:
            treasury = await self.db.get_treasury_balance()
            avatar_file = await target_member.display_avatar.to_file(filename="avatar.png")

            container = Container(
                Section(
                    TextDisplay(content=f"{SPARKLES_EMOJI} **ЦЕНТРАЛЬНАЯ КАЗНА**\n# {COIN_EMOJI} {treasury:,}"),
                    accessory=Thumbnail(media="attachment://avatar.png", description="Treasury")
                ),
                Separator(divider=True, spacing=disnake.SeparatorSpacing.large),
                TextDisplay(content=f"*{target_member.display_name}* — Официальный кошелек системы"),
                accent_colour=self.accent_color
            )

            action_row = disnake.ui.ActionRow(
                disnake.ui.Button(
                    label="Закрыть",
                    custom_id="balance_close",
                    emoji=CLOSE_EMOJI,
                    style=disnake.ButtonStyle.gray
                )
            )

            await interaction.response.send_message(
                components=[container, action_row],
                files=[avatar_file]
            )
            msg = await interaction.original_response()
            await self._schedule_message_deletion(msg)
            return

        await self.db.add_user(target_member)
        user_data = await self.db.get_user(target_member)

        balance = user_data[1] if user_data else 0
        is_self = target_member.id == interaction.author.id

        avatar_file = await target_member.display_avatar.to_file(filename="avatar.png")

        transfer_id = f"transfer_{target_member.id}" if is_self else f"transfer_to_{target_member.id}"

        action_row = disnake.ui.ActionRow()
        action_row.add_button(
            label="Перевести",
            custom_id=transfer_id,
            emoji=GROUP_EMOJI,
            style=disnake.ButtonStyle.gray
        )
        action_row.add_button(
            label="История",
            custom_id=f"transactions_{target_member.id}",
            emoji=BOARD_EMOJI,
            style=disnake.ButtonStyle.gray
        )
        action_row.add_button(
            label="Закрыть",
            custom_id="balance_close",
            emoji=CLOSE_EMOJI,
            style=disnake.ButtonStyle.gray
        )

        status_text = f"Активен {CHECK_EMOJI}" if balance > 0 else f"Пуст {WARN_EMOJI}"

        container = Container(
            Section(
                TextDisplay(content=f"{WALLET_EMOJI} **ЛИЧНЫЙ СЧЕТ**\n## {balance:,} {COIN_EMOJI}"),
                accessory=Thumbnail(
                    media="attachment://avatar.png",
                    description=target_member.display_name
                )
            ),
            Separator(divider=True, spacing=disnake.SeparatorSpacing.large),
            TextDisplay(content=f"**Владелец:** {target_member.display_name}\n**Состояние счета:** {status_text}"),
            accent_colour=self.accent_color
        )

        await interaction.response.send_message(
            components=[container, action_row],
            files=[avatar_file]
        )

        msg = await interaction.original_response()
        await self._schedule_message_deletion(msg, delay=60)

    @commands.Cog.listener()
    async def on_button_click(self, interaction: disnake.MessageInteraction):
        custom_id = interaction.component.custom_id
        if not custom_id or not interaction.message:
            return

        valid_prefixes = ("balance_", "transfer", "transactions_")
        if not any(custom_id.startswith(p) for p in valid_prefixes):
            return

        if interaction.message.interaction_metadata:
            if interaction.message.interaction_metadata.user.id != interaction.author.id:
                await interaction.response.send_message(
                    f"{WARN_EMOJI} Это не ваш интерфейс баланса!",
                    ephemeral=True
                )
                return

        self._cancel_deletion(interaction.message.id)

        if custom_id == "balance_close":
            try:
                await interaction.message.delete()
            except disnake.NotFound:
                pass
            return

        elif custom_id.startswith("transfer_to_"):
            target_id_str = custom_id.replace("transfer_to_", "")
            modal = TransferModal(self.db, target_id=int(target_id_str))
            await interaction.response.send_modal(modal)

        elif custom_id.startswith("transfer_"):
            modal = TransferModal(self.db)
            await interaction.response.send_modal(modal)

        elif custom_id.startswith("transactions_"):
            target_id_str = custom_id.replace("transactions_", "")
            await self._show_transactions(interaction, int(target_id_str))

        await self._schedule_message_deletion(interaction.message, delay=60)

    async def _show_transactions(self, interaction: disnake.MessageInteraction, user_id: int):
        transactions = await self.db.get_transactions(user_id, limit=10)

        if not transactions:
            await interaction.response.send_message(
                f"{WARN_EMOJI} История транзакций пуста.",
                ephemeral=True
            )
            return

        tc_cog = self.bot.get_cog('TransactionCommands')
        if tc_cog and hasattr(tc_cog, '_create_transaction_container'):
            guild = interaction.guild
            member = guild.get_member(user_id) if guild else None
            member = member or interaction.author

            container = tc_cog._create_transaction_container(
                transactions=transactions,
                author=member,
                page=0,
                message_id=interaction.message.id if interaction.message else 0
            )
            await interaction.response.send_message(components=[container], ephemeral=True)
        else:
            text = ""
            for row in transactions:
                try:
                    time_obj = datetime.strptime(row[3].split('.')[0], '%Y-%m-%d %H:%M:%S')
                    time_fmt = disnake.utils.format_dt(time_obj, style='R')
                except:
                    time_fmt = row[3]

                emoji = CHECK_EMOJI if row[2] > 0 else "📉"
                sign = "+" if row[2] > 0 else ""
                text += f"{emoji} **{sign}{row[2]}** {COIN_EMOJI} | {time_fmt}\n└ *{row[4]}*\n\n"

            embed = disnake.Embed(
                title=f"{BOARD_EMOJI} Транзакции: {interaction.author.display_name}",
                description=text,
                color=self.accent_color
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)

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
                self.message_tasks.pop(message.id, None)

        task = asyncio.create_task(delete_later())
        self.message_tasks[message.id] = task

    def cog_unload(self):
        for task in self.message_tasks.values():
            task.cancel()
        self.message_tasks.clear()


class TransferModal(disnake.ui.Modal):
    def __init__(self, db, target_id: Optional[int] = None):
        self.db = db
        self.target_id = target_id
        self.accent_color = 0xFF0084

        components = []
        if not target_id:
            components.append(disnake.ui.TextInput(
                label="ID получателя",
                placeholder="Вставьте ID сюда...",
                custom_id="target_id",
                min_length=17,
                max_length=20,
                required=True
            ))

        components.append(disnake.ui.TextInput(
            label="Сумма",
            placeholder="Введите количество монет",
            custom_id="amount",
            min_length=1,
            max_length=10,
            required=True
        ))

        super().__init__(
            title="💸 Оформление перевода",
            components=components
        )

    async def callback(self, interaction: disnake.ModalInteraction):
        try:
            amount = int(interaction.text_values["amount"])
            if amount <= 0:
                raise ValueError
        except ValueError:
            return await interaction.response.send_message(
                f"{WARN_EMOJI} Сумма должна быть целым положительным числом!",
                ephemeral=True
            )

        target_id_val: int
        if self.target_id:
            target_id_val = self.target_id
        else:
            try:
                target_id_val = int(interaction.text_values.get("target_id", "0"))
            except ValueError:
                return await interaction.response.send_message(
                    f"{WARN_EMOJI} Некорректный формат ID!",
                    ephemeral=True
                )

        if target_id_val == interaction.author.id:
            return await interaction.response.send_message(
                f"{WARN_EMOJI} Нельзя отправлять монеты самому себе.",
                ephemeral=True
            )

        if not interaction.guild:
            return await interaction.response.send_message(
                f"{WARN_EMOJI} Ошибка гильдии.",
                ephemeral=True
            )

        target = interaction.guild.get_member(target_id_val)
        if not target or target.bot:
            return await interaction.response.send_message(
                f"{WARN_EMOJI} Получатель не найден или является ботом.",
                ephemeral=True
            )

        author_member = interaction.author
        if not isinstance(author_member, disnake.Member):
            return await interaction.response.send_message(
                f"{WARN_EMOJI} Ошибка авторизации.",
                ephemeral=True
            )

        sender_data = await self.db.get_user(author_member)
        current_balance = sender_data[1] if sender_data else 0

        if current_balance < amount:
            return await interaction.response.send_message(
                f"{WARN_EMOJI} Недостаточно монет! Баланс: **{current_balance}** {COIN_EMOJI}",
                ephemeral=True
            )

        await self.db.update_money(author_member, -amount)
        await self.db.update_money(target, amount)

        await self.db.add_transaction(author_member.id, -amount, f"Перевод пользователю {target.display_name}")
        await self.db.add_transaction(target.id, amount, f"Перевод от {author_member.display_name}")

        embed = disnake.Embed(
            title=f"{SPARKLES_EMOJI} Успешный перевод",
            description=f"Отправлено пользователю {target.display_name}: **{amount}** {COIN_EMOJI}",
            color=self.accent_color
        )
        embed.add_field(name="Остаток", value=f"**{current_balance - amount}** {COIN_EMOJI}")
        embed.set_footer(text=f"ID: {interaction.id}")

        await interaction.response.send_message(embed=embed)


def setup(bot):
    bot.add_cog(BalanceCog(bot))