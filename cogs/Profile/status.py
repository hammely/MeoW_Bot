# cogs/Profile/status.py
import disnake
from disnake.ext import commands

WARN_EMOJI = "<:warning_meow:1489237407646617660>"
COIN_EMOJI = "<:coin_meow:1498652540567425074>"
CLOSE_EMOJI = "<:close_meow:1489236989923299348>"
CHECK_EMOJI = "<:checkbox_meow:1489236971111972925>"


class Status(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db

    @commands.slash_command(name='статус', description='📝 Установить свой статус (до 40 символов)')
    async def set_status(self, interaction: disnake.AppCmdInter, текст: str):
        if len(текст) > 40:
            embed = disnake.Embed(
                color=0x555D62,
                title=f"{CLOSE_EMOJI} Ошибка",
                description=f"Статус слишком длинный! Максимум 40 символов.\nСейчас: {len(текст)}/40"
            )
            return await interaction.response.send_message(embed=embed, ephemeral=True)

        текст = текст.strip()
        if not текст:
            текст = None

        await self.db.add_user(interaction.author)
        await self.db.execute(
            "UPDATE users SET status = ? WHERE id = ?",
            (текст, interaction.author.id)
        )

        if текст:
            embed = disnake.Embed(
                color=0xFF0084,
                title=f"{CHECK_EMOJI} Статус установлен",
                description=f"Ваш статус: *{текст}*"
            )
        else:
            embed = disnake.Embed(
                color=0xFF0084,
                title=f"{CHECK_EMOJI} Статус удален",
                description="Ваш статус пуст"
            )

        embed.set_thumbnail(url=interaction.author.display_avatar.url)
        await interaction.response.send_message(embed=embed)


def setup(bot):
    bot.add_cog(Status(bot))