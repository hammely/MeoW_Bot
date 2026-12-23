# cogs/Economy/give.py
import disnake
from disnake.ext import commands

from utils.emojis import COIN_EMOJI, SPARKLES_EMOJI, WARN_EMOJI


class GiveCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db

    @commands.slash_command(
        name='выдать',
        description='[АДМИН] Выдать деньги пользователю',
        default_member_permissions=disnake.Permissions(administrator=True)
    )
    async def give(self, interaction, member: disnake.Member, amount: int):
        if not interaction.author.guild_permissions.administrator:
            embed = disnake.Embed(
                color=0x555D62,
                title=f"{WARN_EMOJI} Ошибка доступа",
                description="Эта команда доступна только администраторам!"
            )
            return await interaction.response.send_message(embed=embed, ephemeral=True)

        await self.db.add_user(member)
        await self.db.add_user(interaction.author)
        await self.db.update_money(member, amount)

        await self.db.add_transaction(
            member.id,
            amount,
            f"Выдача денег от {interaction.author.name} (ID: {interaction.author.id})"
        )

        embed = disnake.Embed(color=0xFF0084, title=f'{SPARKLES_EMOJI} Выдача денег')
        embed.description = f'{interaction.author.mention} выдал {member.mention} **{amount}** {COIN_EMOJI}'
        embed.set_thumbnail(url=member.display_avatar.url)

        await interaction.response.send_message(embed=embed)


def setup(bot):
    bot.add_cog(GiveCog(bot))