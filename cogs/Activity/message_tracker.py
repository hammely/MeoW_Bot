# cogs/Activity/message_tracker.py
import disnake
from disnake.ext import commands
from datetime import datetime
from collections import defaultdict


class MessageTracker(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db

        self.message_cooldowns = {}
        self.message_counts = defaultdict(int)

        self.TEXT_COINS_PER_MESSAGE = 1
        self.TEXT_COOLDOWN_SECONDS = 5

    @commands.Cog.listener()
    async def on_message(self, message):
        """Отслеживает новые сообщения для начисления монет"""
        if message.author.bot or not message.guild:
            return

        user_id = message.author.id
        current_time = datetime.now()

        if user_id in self.message_cooldowns:
            last_time = self.message_cooldowns[user_id]
            if (current_time - last_time).total_seconds() < self.TEXT_COOLDOWN_SECONDS:
                return

        await self.db.add_user(message.author)
        await self.db.update_money(message.author, self.TEXT_COINS_PER_MESSAGE)

        user_data = await self.db.get_user(message.author)
        old_score = user_data[6] if user_data and len(user_data) > 6 else 0

        await self.db.update_activity(user_id, messages=1)
        await self.db.update_last_message(user_id)

        user_data_new = await self.db.get_user(message.author)
        new_score = user_data_new[6] if user_data_new else old_score + 1

        level_up = await self.db.check_level_up(user_id, old_score, new_score)
        if level_up:
            total_reward = sum(level[2] for level in level_up)
            if total_reward > 0:
                await self.db.update_money(message.author, total_reward)

            highest = level_up[-1]
            level_num = highest[0]
            role_id = highest[3] if len(highest) > 3 else 0

            all_level_roles = await self.db.get_levels_with_roles()
            for level, rid in all_level_roles:
                if rid and rid != 0:
                    role = message.guild.get_role(rid)
                    if role and role in message.author.roles:
                        await message.author.remove_roles(role, reason="Обновление уровней")

            if role_id and role_id != 0:
                role = message.guild.get_role(role_id)
                if role and role not in message.author.roles:
                    await message.author.add_roles(role, reason=f"Достигнут уровень {level_num}")
                    try:
                        embed = disnake.Embed(
                            color=0xFF0084,
                            title="🎉 Повышение уровня!",
                            description=f"Поздравляем! Вы достигли **{level_num} уровня**!\n"
                                        f"Вам выдана роль {role.mention} и **{total_reward}** монет!"
                        )
                        await message.author.send(embed=embed)
                    except:
                        pass

        self.message_counts[user_id] += 1
        self.message_cooldowns[user_id] = current_time

    @commands.Cog.listener()
    async def on_message_edit(self, before: disnake.Message, after: disnake.Message):
        pass

    @commands.Cog.listener()
    async def on_message_delete(self, message: disnake.Message):
        pass


def setup(bot):
    bot.add_cog(MessageTracker(bot))