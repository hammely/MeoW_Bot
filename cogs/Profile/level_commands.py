# cogs/Profile/level_commands.py
import disnake
from disnake.ext import commands
from utils.paginator import PaginatorView

CLOSE_EMOJI = "<:close_meow:1489236989923299348>"
COIN_EMOJI = "<:coin_meow:1498652540567425074>"
SPARKLES_EMOJI = "<:sparkles_meow:1489237150947086456>"
POINT_EMOJI = "<:point_meow:1484681484072910930>"
STAR_EMOJI = "<:star2_meow:1489237230798241873>"


class LevelCommands(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db

    @commands.slash_command(name='уровни', description='📊 Показать все уровни')
    async def show_levels(self, interaction):
        levels = await self.db.get_all_levels()

        if not levels:
            return await interaction.response.send_message(f"{CLOSE_EMOJI} Уровни не найдены")

        embeds = []
        text = ""
        for i, level in enumerate(levels, 1):
            level_num, required, money, role = level[0], level[1], level[2], level[3]
            text += f"**Уровень {level_num}** {STAR_EMOJI}\n"
            text += f"{POINT_EMOJI} Требуется: {required} очков\n"

            if money > 0:
                text += f"{POINT_EMOJI} Награда: {money} {COIN_EMOJI}\n"
            if role:
                text += f"{POINT_EMOJI} Роль: {role}\n"
            text += "─────────────────────\n\n"

            if i % 5 == 0 or i == len(levels):
                embed = disnake.Embed(
                    color=0xFF0084,
                    title=f"{SPARKLES_EMOJI} Система уровней",
                    description=text
                )
                embeds.append(embed)
                text = ""

        if len(embeds) == 1:
            view = SimpleCloseView(interaction.author)
            await interaction.response.send_message(embed=embeds[0], view=view)
        else:
            view = PaginatorWithCloseView(embeds, interaction.author, True)
            await interaction.response.send_message(embed=embeds[0], view=view)


class SimpleCloseView(disnake.ui.View):
    def __init__(self, author):
        super().__init__(timeout=60)
        self.author = author

    async def interaction_check(self, interaction: disnake.MessageInteraction) -> bool:
        if interaction.author.id != self.author.id:
            embed = disnake.Embed(
                color=0x555D62,
                title=f"{CLOSE_EMOJI} Ошибка",
                description="Вы не можете использовать эту кнопку!"
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return False
        return True

    @disnake.ui.button(emoji=f"{CLOSE_EMOJI}", style=disnake.ButtonStyle.grey, row=0)
    async def close_button(self, button: disnake.ui.Button, interaction: disnake.MessageInteraction):
        await interaction.response.defer()
        await interaction.delete_original_response()


class PaginatorWithCloseView(PaginatorView):
    def __init__(self, embeds, author, footer: bool, timeout=30.0):
        super().__init__(embeds, author, footer, timeout)
        self.add_item(CloseButton(author))


class CloseButton(disnake.ui.Button):
    def __init__(self, author):
        super().__init__(
            style=disnake.ButtonStyle.grey,
            emoji=f"{CLOSE_EMOJI}",
            row=0
        )
        self.author = author

    async def callback(self, interaction: disnake.MessageInteraction):
        if interaction.author.id == self.author.id:
            await interaction.response.defer()
            await interaction.delete_original_response()
        else:
            embed = disnake.Embed(
                color=0x555D62,
                title=f"{CLOSE_EMOJI} Ошибка",
                description="Вы не можете использовать эту кнопку!"
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)


def setup(bot):
    bot.add_cog(LevelCommands(bot))