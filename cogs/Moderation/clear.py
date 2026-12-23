# cogs/Moderation/clear.py
import disnake
from disnake.ext import commands
import asyncio

WARN_EMOJI = "<:warning_meow:1489237407646617660>"
CLOSE_EMOJI = "<:close_meow:1489236989923299348>"
CHECK_EMOJI = "<:checkbox_meow:1489236971111972925>"

MOD_ROLE_ID = 1280108879082029149


class Clear(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db

    def has_mod_role(self, member: disnake.Member) -> bool:
        return any(role.id == MOD_ROLE_ID for role in member.roles)

    @commands.slash_command(
        name='очистить',
        description='[МОДЕРАЦИЯ] Очистить сообщения в канале',
        default_member_permissions=disnake.Permissions(manage_messages=True)
    )
    async def clear(self, interaction: disnake.AppCmdInter, amount: int):
        if not isinstance(interaction.author, disnake.Member):
            embed = disnake.Embed(color=0x555D62, title=f"{CLOSE_EMOJI} Ошибка",
                                  description="Эта команда доступна только на сервере!")
            return await interaction.response.send_message(embed=embed, ephemeral=True)

        if not self.has_mod_role(interaction.author):
            embed = disnake.Embed(color=0x555D62, title=f"{CLOSE_EMOJI} Ошибка доступа",
                                  description="У вас нет прав модератора!")
            return await interaction.response.send_message(embed=embed, ephemeral=True)

        if amount <= 0:
            embed = disnake.Embed(color=0x555D62, title=f"{CLOSE_EMOJI} Ошибка",
                                  description="Количество сообщений должно быть положительным числом!")
            return await interaction.response.send_message(embed=embed, ephemeral=True)

        if amount > 100:
            embed = disnake.Embed(color=0x555D62, title=f"{WARN_EMOJI} Предупреждение",
                                  description="За один раз можно удалить не более 100 сообщений.\nУдаляю 100 сообщений...")
            await interaction.response.send_message(embed=embed, ephemeral=True)
            amount = 100
        else:
            embed = disnake.Embed(color=0xFF0084, title=f"{CHECK_EMOJI} Очистка",
                                  description=f"Удаляю {amount} сообщений...")
            embed.set_thumbnail(url=interaction.author.display_avatar.url)
            await interaction.response.send_message(embed=embed, ephemeral=True)

        try:
            deleted = await interaction.channel.purge(limit=amount)

            result_embed = disnake.Embed(color=0xFF0084, title=f"{CHECK_EMOJI} Очистка завершена",
                                         description=f"Удалено **{len(deleted)}** сообщений.")
            result_msg = await interaction.followup.send(embed=result_embed, ephemeral=True)
            await asyncio.sleep(5)
            await result_msg.delete()

        except Exception as e:
            error_embed = disnake.Embed(color=0x555D62, title=f"{CLOSE_EMOJI} Ошибка",
                                        description=f"Не удалось удалить сообщения: {e}")
            await interaction.followup.send(embed=error_embed, ephemeral=True)


def setup(bot):
    bot.add_cog(Clear(bot))