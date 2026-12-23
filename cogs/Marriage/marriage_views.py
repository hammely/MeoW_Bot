# cogs/Marriage/marriage_views.py
import disnake


class ProposalView(disnake.ui.View):
    def __init__(self, db, proposer_id, target_id, amount, cog):
        super().__init__(timeout=60)
        self.db = db
        self.proposer_id = proposer_id
        self.target_id = target_id
        self.amount = amount
        self.cog = cog
        self.message = None

    async def interaction_check(self, interaction: disnake.MessageInteraction) -> bool:
        if interaction.author.id != self.target_id:
            await interaction.response.send_message(
                "<:warn_meow:1483029877262258268> Это предложение не вам!",
                ephemeral=True
            )
            return False
        return True

    async def on_timeout(self):
        for item in self.children:
            item.disabled = True

        guild = self.message.guild if self.message else None
        proposer = guild.get_member(self.proposer_id) if guild else None
        target = guild.get_member(self.target_id) if guild else None

        proposer_name = proposer.display_name if proposer else f"Пользователь {self.proposer_id}"
        target_name = target.display_name if target else f"Пользователь {self.target_id}"

        embed = disnake.Embed(
            color=0x555D62,
            title="💔 Время вышло",
            description=f"{proposer_name}, вам не ответили взаимностью...\n\n"
                        f"*Деньги не были списаны*"
        )

        if self.message:
            try:
                await self.message.edit(embed=embed, view=self)
            except (disnake.NotFound, disnake.Forbidden):
                pass

    @disnake.ui.button(
        emoji="<:check_meow:1483250735058780251>",
        label="Принять",
        style=disnake.ButtonStyle.gray,
        custom_id="marriage_accept"
    )
    async def accept(self, button: disnake.ui.Button, interaction: disnake.Interaction):
        proposer = interaction.guild.get_member(self.proposer_id)
        target = interaction.guild.get_member(self.target_id)

        if not proposer or not target:
            return await interaction.response.send_message(
                "<:warn_meow:1483029877262258268> Один из пользователей не найден!",
                ephemeral=True
            )

        user_data = await self.db.get_user(proposer)
        if not user_data or user_data[1] < self.amount:
            await interaction.response.edit_message(
                content="❌ У отправителя больше нет денег для создания брака!",
                embed=None,
                view=None
            )
            return

        await self.db.update_money(proposer, -self.amount)
        await self.db.create_marriage(self.proposer_id, self.target_id, room_id=None)
        await self.cog.add_marriage_role(proposer)
        await self.cog.add_marriage_role(target)
        await self.db.delete_proposal(self.proposer_id, self.target_id)

        embed = disnake.Embed(
            color=0xFF0084,
            title="<:ring_meow:1483236839769899199> Поздравляем!",
            description=f"{proposer.mention} и {target.mention} теперь в браке!\n\n"
                        f"Зайдите в канал <#1483552695619948664>, чтобы создать вашу личную лавруму!"
        )

        await interaction.response.edit_message(embed=embed, view=None)

    @disnake.ui.button(
        emoji="<:closes_meow:1483250780625567925>",
        label="Отказать",
        style=disnake.ButtonStyle.gray,
        custom_id="marriage_decline"
    )
    async def decline(self, button: disnake.ui.Button, interaction: disnake.Interaction):
        await self.db.delete_proposal(self.proposer_id, self.target_id)

        embed = disnake.Embed(
            color=0x555D62,
            title="<:broken_meow:1483236931683745944> Предложение отклонено",
            description=f"{interaction.author.mention} отклонил(а) предложение\n\n"
                        f"*Деньги не были списаны*"
        )

        await interaction.response.edit_message(embed=embed, view=None)


class DivorceConfirmView(disnake.ui.View):
    def __init__(self, db, bot, marriage, cog):
        super().__init__(timeout=60)
        self.db = db
        self.bot = bot
        self.marriage = marriage
        self.cog = cog

    async def interaction_check(self, interaction: disnake.MessageInteraction) -> bool:
        if interaction.author.id not in (self.marriage[1], self.marriage[2]):
            await interaction.response.send_message(
                "<:warn_meow:1483029877262258268> Это не ваш брак!",
                ephemeral=True
            )
            return False
        return True

    @disnake.ui.button(
        emoji="<:check_meow:1483250735058780251>",
        label="Да, развестись",
        style=disnake.ButtonStyle.grey,
        custom_id="divorce_confirm"
    )
    async def confirm(self, button: disnake.ui.Button, interaction: disnake.Interaction):
        await interaction.response.defer()

        try:
            await self.cog.perform_divorce(
                self.marriage[1],
                self.marriage[2],
                reason="Развод по согласию"
            )
        except Exception as e:
            print(f"Ошибка при разводе: {e}")

        embed = disnake.Embed(
            color=0xFF0084,
            title="<:broken_meow:1483236931683745944> Брак расторгнут",
            description="<:check_meow:1483250735058780251> Вы успешно развелись."
        )

        try:
            await interaction.edit_original_response(embed=embed, view=None)
        except (disnake.NotFound, disnake.Forbidden):
            pass

    @disnake.ui.button(
        emoji="<:closes_meow:1483250780625567925>",
        label="Отмена",
        style=disnake.ButtonStyle.grey,
        custom_id="divorce_cancel"
    )
    async def cancel(self, button: disnake.ui.Button, interaction: disnake.Interaction):
        embed = disnake.Embed(
            color=0x555D62,
            title="<:closes_meow:1483250780625567925> Отменено",
            description="Развод отменен."
        )
        try:
            await interaction.response.edit_message(embed=embed, view=None)
        except (disnake.NotFound, disnake.Forbidden):
            pass


def setup(bot):
    pass