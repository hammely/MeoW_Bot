# cogs/Marriage/room_manager.py
import disnake
from disnake.ext import commands, tasks
from datetime import datetime
import asyncio
from typing import Dict, Optional

LOVE_ROOM_CATEGORY_ID = 1483530831497531554
ENTER_ROOM_CHANNEL_ID = 1483552695619948664


class RoomManager(commands.Cog):
    """Управление динамическими комнатами для пар"""

    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db
        self.pending_moves = {}
        self.empty_rooms_check.start()

    def cog_unload(self):
        if self.empty_rooms_check.is_running():
            self.empty_rooms_check.cancel()

    @tasks.loop(minutes=5)
    async def empty_rooms_check(self):
        for guild in self.bot.guilds:
            category = guild.get_channel(LOVE_ROOM_CATEGORY_ID)
            if not category or not isinstance(category, disnake.CategoryChannel):
                continue

            for channel in category.voice_channels:
                if channel.id == ENTER_ROOM_CHANNEL_ID:
                    continue
                if len(channel.members) == 0:
                    try:
                        await channel.delete()
                        print(f"🗑️ Удалена пустая лаврума: {channel.name}")
                    except Exception as e:
                        print(f"❌ Ошибка при удалении {channel.name}: {e}")

    @empty_rooms_check.before_loop
    async def before_empty_check(self):
        await self.bot.wait_until_ready()

    async def get_or_create_room(self, guild: disnake.Guild, user1_id: int, user2_id: int) -> Optional[disnake.VoiceChannel]:
        category = guild.get_channel(LOVE_ROOM_CATEGORY_ID)
        if not category or not isinstance(category, disnake.CategoryChannel):
            print(f"❌ Категория лаврум не найдена: {LOVE_ROOM_CATEGORY_ID}")
            return None

        user1 = guild.get_member(user1_id)
        user2 = guild.get_member(user2_id)

        if not user1 or not user2:
            return None

        room_name = f"{user1.display_name} 💕 {user2.display_name}"

        for channel in category.voice_channels:
            if channel.name == room_name:
                await channel.set_permissions(
                    guild.default_role,
                    view_channel=True,
                    connect=False
                )
                await channel.set_permissions(
                    user1,
                    view_channel=True,
                    connect=True,
                    speak=True,
                    stream=True
                )
                await channel.set_permissions(
                    user2,
                    view_channel=True,
                    connect=True,
                    speak=True,
                    stream=True
                )
                return channel

        overwrites = {
            guild.default_role: disnake.PermissionOverwrite(
                view_channel=True,
                connect=False
            ),
            user1: disnake.PermissionOverwrite(
                view_channel=True,
                connect=True,
                speak=True,
                stream=True
            ),
            user2: disnake.PermissionOverwrite(
                view_channel=True,
                connect=True,
                speak=True,
                stream=True
            )
        }

        channel = await category.create_voice_channel(
            name=room_name,
            overwrites=overwrites,
            user_limit=2
        )

        print(f"✅ Создана новая комната: {room_name}")
        return channel

    async def move_user_to_room(self, member: disnake.Member, room: disnake.VoiceChannel):
        try:
            await member.move_to(room)
            return True
        except Exception as e:
            print(f"❌ Ошибка перемещения {member.display_name}: {e}")
            return False

    @commands.Cog.listener()
    async def on_voice_state_update(self, member, before, after):
        if member.bot:
            return

        if after.channel and after.channel.id == ENTER_ROOM_CHANNEL_ID:
            marriage_cog = self.bot.get_cog('Marriage')
            if not marriage_cog:
                return

            marriage = await marriage_cog.db.get_marriage(member.id)
            if not marriage:
                print(f"ℹ️ {member.display_name} зашел в канал входа без пары")
                return

            user1_id = marriage[1]
            user2_id = marriage[2]

            room = await self.get_or_create_room(member.guild, user1_id, user2_id)

            if room:
                await self.move_user_to_room(member, room)

                partner_id = user2_id if user1_id == member.id else user1_id
                partner = member.guild.get_member(partner_id)

                if partner and partner.voice and partner.voice.channel:
                    try:
                        embed = disnake.Embed(
                            color=0xFF0084,
                            title="<:ring_meow:1483236839769899199> Приглашение в лавруму",
                            description=f"{member.mention} ждет тебя в **{room.name}**!\n\n"
                                        f"Зайди в канал **зайти в лавруму**"
                        )
                        await partner.send(embed=embed)
                    except:
                        pass

        elif before.channel and before.channel.category and before.channel.category.id == LOVE_ROOM_CATEGORY_ID:
            if before.channel.id != ENTER_ROOM_CHANNEL_ID:
                if len(before.channel.members) == 0:
                    print(f"👋 Комната {before.channel.name} опустела")


def setup(bot):
    bot.add_cog(RoomManager(bot))