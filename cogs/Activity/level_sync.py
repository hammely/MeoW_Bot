# cogs/Activity/level_sync.py
import disnake
from disnake.ext import commands


class LevelSync(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db

    @commands.slash_command(
        name='пересчет_уровней',
        description='🔄 Пересчитать опыт и выдать роли за уровни (админ)',
        default_member_permissions=disnake.Permissions(administrator=True)
    )
    async def level_sync(self, interaction: disnake.CommandInteraction):
        await interaction.response.defer(ephemeral=True)

        guild = interaction.guild
        if not guild:
            return await interaction.followup.send("Команда только на сервере.")

        all_level_roles = await self.db.get_levels_with_roles()

        updated = 0
        errors = 0

        for member in guild.members:
            if member.bot:
                continue

            try:
                user_data = await self.db.get_user(member)
                if not user_data:
                    continue

                voice = user_data[3] if len(user_data) > 3 else 0
                messages = user_data[4] if len(user_data) > 4 else 0
                real_score = voice + messages

                if user_data[6] != real_score:
                    await self.db.execute(
                        "UPDATE users SET total_score = ? WHERE id = ?",
                        (real_score, member.id)
                    )

                level_info = await self.db.get_user_level(real_score)
                current_level = level_info['current_level']
                target_role_id = level_info['role_id']

                current_role = None
                for level, role_id in all_level_roles:
                    if role_id and role_id != 0:
                        role = guild.get_role(role_id)
                        if role and role in member.roles:
                            current_role = (level, role)
                            break

                if current_role is None or current_role[0] != current_level:
                    for level, role_id in all_level_roles:
                        if role_id and role_id != 0:
                            role = guild.get_role(role_id)
                            if role and role in member.roles:
                                await member.remove_roles(role, reason="Синхронизация уровней")

                    if target_role_id and target_role_id != 0:
                        role = guild.get_role(target_role_id)
                        if role:
                            await member.add_roles(role, reason=f"Уровень {current_level}")

                    updated += 1

            except Exception as e:
                print(f"Ошибка при обработке {member}: {e}")
                errors += 1

        embed = disnake.Embed(
            title="🔄 Синхронизация уровней завершена",
            description=f"Обновлено пользователей: **{updated}**\nОшибок: **{errors}**",
            color=0x2ECC71
        )
        await interaction.followup.send(embed=embed, ephemeral=True)


def setup(bot):
    bot.add_cog(LevelSync(bot))