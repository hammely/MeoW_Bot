# cogs/Marriage/marriage_core.py
import disnake
from disnake.ext import commands, tasks
from datetime import datetime
import asyncio

from .room_manager import RoomManager


class Marriage(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db

        self.PROPOSAL_COST = 1000
        self.MONTHLY_FEE = 1000
        self.LOVE_ROOM_CATEGORY_ID = 1483530831497531554

        self.active_room_users = {}

        self._tasks_started = False

    async def cog_load(self):
        if not self._tasks_started:
            self._tasks_started = True
            asyncio.create_task(self._start_tasks())

    async def _start_tasks(self):
        await self.bot.wait_until_ready()
        if not self.monthly_fee_check.is_running():
            self.monthly_fee_check.start()

    def cog_unload(self):
        if self.monthly_fee_check.is_running():
            self.monthly_fee_check.cancel()

    @tasks.loop(hours=24)
    async def monthly_fee_check(self):
        try:
            marriages = await self.db.fetchall("SELECT id, user1_id, user2_id FROM marriages")
            for marriage in marriages:
                marriage_id, user1_id, user2_id = marriage
                success = await self.db.check_monthly_fee(marriage_id, self.MONTHLY_FEE)
                if not success:
                    await self.perform_divorce(
                        user1_id, user2_id,
                        reason="Недостаточно средств для ежемесячной платы"
                    )
        except Exception as e:
            print(f"Ошибка в monthly_fee_check: {e}")

    @monthly_fee_check.before_loop
    async def before_monthly_fee_check(self):
        await self.bot.wait_until_ready()

    async def perform_divorce(self, user1_id, user2_id, reason="Неизвестно"):
        try:
            user1 = None
            user2 = None
            try:
                user1 = await self.bot.fetch_user(user1_id)
            except disnake.NotFound:
                pass
            try:
                user2 = await self.bot.fetch_user(user2_id)
            except disnake.NotFound:
                pass

            await self.remove_marriage_role(user1_id)
            await self.remove_marriage_role(user2_id)
            await self.db.divorce(user1_id)

            embed = disnake.Embed(
                color=0xFF0084,
                title="<:broken_meow:1483236931683745944>  Развод",
                description=f"Ваш брак был расторгнут.\nПричина: {reason}"
            )

            if user1:
                try:
                    await user1.send(embed=embed)
                except:
                    pass
            if user2:
                try:
                    await user2.send(embed=embed)
                except:
                    pass

        except Exception as e:
            print(f"Ошибка при разводе: {e}")

    async def get_marriage_role(self, guild):
        role = disnake.utils.get(guild.roles, name="💞")
        if not role:
            role = await guild.create_role(
                name="💞",
                color=0xFF69B4,
                hoist=True,
                mentionable=True
            )
        return role

    async def add_marriage_role(self, member):
        role = await self.get_marriage_role(member.guild)
        if role not in member.roles:
            await member.add_roles(role)

    async def remove_marriage_role(self, user_id):
        for guild in self.bot.guilds:
            member = guild.get_member(user_id)
            if member:
                role = disnake.utils.get(guild.roles, name="💞")
                if role and role in member.roles:
                    await member.remove_roles(role)

    @commands.Cog.listener()
    async def on_voice_state_update(self, member, before, after):
        if member.bot:
            return

        marriage = await self.db.get_marriage(member.id)
        if not marriage:
            return

        marriage_id = marriage[0]
        room_id = marriage[3]

        if after.channel and after.channel.id == room_id:
            self.active_room_users[member.id] = {
                'room_id': room_id,
                'join_time': datetime.now(),
                'marriage_id': marriage_id
            }

        elif member.id in self.active_room_users and (before.channel and before.channel.id == room_id):
            data = self.active_room_users.pop(member.id)
            join_time = data['join_time']
            total_seconds = (datetime.now() - join_time).total_seconds()
            total_minutes = int(total_seconds // 60)

            if total_minutes > 0:
                await self.db.update_marriage_time(marriage_id, total_minutes)

    @commands.slash_command(name='предложение', description='💍 Сделать предложение пользователю')
    async def propose(self, interaction, user: disnake.Member):
        if user.id == interaction.author.id:
            return await interaction.response.send_message(
                "<:warn_meow:1483029877262258268> Нельзя сделать предложение самому себе!",
                ephemeral=True
            )

        if user.bot:
            return await interaction.response.send_message(
                "<:warn_meow:1483029877262258268> Нельзя сделать предложение боту!",
                ephemeral=True
            )

        author_marriage = await self.db.get_marriage(interaction.author.id)
        if author_marriage:
            return await interaction.response.send_message(
                "<:warn_meow:1483029877262258268> Вы уже состоите в браке!",
                ephemeral=True
            )

        target_marriage = await self.db.get_marriage(user.id)
        if target_marriage:
            return await interaction.response.send_message(
                "<:warn_meow:1483029877262258268> Этот пользователь уже состоит в браке!",
                ephemeral=True
            )

        user_data = await self.db.get_user(interaction.author)
        if not user_data or user_data[1] < self.PROPOSAL_COST:
            return await interaction.response.send_message(
                f"<:warn_meow:1483029877262258268> У вас недостаточно средств! Нужно: {self.PROPOSAL_COST} :coin:",
                ephemeral=True
            )

        await self.db.create_proposal(interaction.author.id, user.id, self.PROPOSAL_COST)

        embed = disnake.Embed(
            color=0xFF0084,
            title="<:ring_meow:1483236839769899199> Предложение руки и сердца!",
            description=f"{interaction.author.mention} сделал(а) предложение {user.mention}!\n\n"
                        f"*Деньги будут списаны только в случае согласия*\n"
                        f"У вас есть **1 минута** на раздумья!"
        )

        from .marriage_views import ProposalView
        view = ProposalView(self.db, interaction.author.id, user.id, self.PROPOSAL_COST, self)

        await interaction.response.send_message(content=user.mention, embed=embed, view=view)
        view.message = await interaction.original_response()

    @commands.slash_command(name='пополнить_брак', description='💰 Пополнить баланс брака')
    async def add_marriage_balance(self, interaction, amount: int):
        if amount <= 0:
            return await interaction.response.send_message(
                "<:warn_meow:1483029877262258268> Сумма должна быть положительной!",
                ephemeral=True
            )

        marriage = await self.db.get_marriage(interaction.author.id)
        if not marriage:
            return await interaction.response.send_message(
                "<:warn_meow:1483029877262258268> Вы не состоите в браке!",
                ephemeral=True
            )

        user_data = await self.db.get_user(interaction.author)
        if not user_data or user_data[1] < amount:
            return await interaction.response.send_message(
                "<:warn_meow:1483029877262258268> Недостаточно средств!",
                ephemeral=True
            )

        await self.db.update_money(interaction.author, -amount)
        await self.db.update_marriage_balance(marriage[0], amount)

        embed = disnake.Embed(
            color=0xFF0084,
            title="<:star1_meow:1483237646938542163> Баланс брака пополнен",
            description=f"Добавлено: {amount} <:coin_meow:1483235621781635094>"
        )

        await interaction.response.send_message(embed=embed)

    @commands.slash_command(name='развод', description='💔 Подать на развод')
    async def divorce(self, interaction):
        marriage = await self.db.get_marriage(interaction.author.id)
        if not marriage:
            return await interaction.response.send_message(
                "<:warn_meow:1483029877262258268> Вы не состоите в браке!",
                ephemeral=True
            )

        from .marriage_views import DivorceConfirmView
        view = DivorceConfirmView(self.db, self.bot, marriage, self)

        embed = disnake.Embed(
            color=0xFF0084,
            title="<:warn_meow:1483029877262258268> Подтверждение развода",
            description="Вы уверены, что хотите развестись? Это действие необратимо!"
        )

        await interaction.response.send_message(embed=embed, view=view)


def setup(bot):
    bot.add_cog(Marriage(bot))