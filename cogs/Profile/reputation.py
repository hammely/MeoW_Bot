# cogs/Profile/reputation.py
import disnake
from disnake.ext import commands
from datetime import datetime, timedelta
from typing import Dict

WARN_EMOJI = "<:warning_meow:1489237407646617660>"
CLOSE_EMOJI = "<:close_meow:1489236989923299348>"
SPARKLES_EMOJI = "<:sparkles_meow:1489237150947086456>"


class Reputation(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db
        self.user_likes: Dict[int, Dict[int, datetime]] = {}
        self.REPUTATION_COOLDOWN = 24

    @commands.slash_command(name='лайк', description='👍 Поставить лайк пользователю')
    async def like(self, interaction: disnake.AppCmdInter, user: disnake.Member):
        if user.id == interaction.author.id:
            embed = disnake.Embed(
                color=0x555D62,
                title=f"{CLOSE_EMOJI} Ошибка",
                description="Нельзя поставить лайк самому себе!"
            )
            return await interaction.response.send_message(embed=embed, ephemeral=True)

        if user.bot:
            embed = disnake.Embed(
                color=0x555D62,
                title=f"{CLOSE_EMOJI} Ошибка",
                description="Нельзя ставить лайки ботам!"
            )
            return await interaction.response.send_message(embed=embed, ephemeral=True)

        author_id = interaction.author.id
        target_id = user.id
        current_time = datetime.now()

        if author_id not in self.user_likes:
            self.user_likes[author_id] = {}

        if target_id in self.user_likes[author_id]:
            last_time = self.user_likes[author_id][target_id]
            hours_passed = (current_time - last_time).total_seconds() / 3600

            if hours_passed < self.REPUTATION_COOLDOWN:
                remaining = self.REPUTATION_COOLDOWN - hours_passed
                hours = int(remaining)
                minutes = int((remaining - hours) * 60)

                embed = disnake.Embed(
                    color=0x555D62,
                    title=f"{CLOSE_EMOJI} Уже лайкали",
                    description=f"Вы уже ставили лайк {user.mention}!\n"
                                f"Следующий лайк этому пользователю через **{hours}ч {minutes}м**"
                )
                embed.set_thumbnail(url=user.display_avatar.url)
                return await interaction.response.send_message(embed=embed, ephemeral=True)

        await self.db.add_user(user)

        try:
            await self.db.update_reputation(user, 1)
        except Exception as e:
            print(f"Ошибка при обновлении репутации: {e}")

        self.user_likes[author_id][target_id] = current_time
        self._cleanup_old_likes(author_id)

        embed = disnake.Embed(
            color=0xFF0084,
            title=f"{SPARKLES_EMOJI} Лайк поставлен!",
            description=f"Вы поставили лайк {user.mention}"
        )
        embed.set_thumbnail(url=user.display_avatar.url)

        await interaction.response.send_message(embed=embed)

    def _cleanup_old_likes(self, user_id: int):
        if user_id not in self.user_likes:
            return
        current_time = datetime.now()
        to_delete = []
        for target_id, like_time in self.user_likes[user_id].items():
            hours_passed = (current_time - like_time).total_seconds() / 3600
            if hours_passed >= self.REPUTATION_COOLDOWN:
                to_delete.append(target_id)
        for target_id in to_delete:
            del self.user_likes[user_id][target_id]


def setup(bot):
    bot.add_cog(Reputation(bot))