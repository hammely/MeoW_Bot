# cogs/PrivateChannels/room_manager.py
import disnake
from disnake.ext import commands, tasks
from typing import Optional

from .room_permissions import RoomPermissions, VoicePermissionChecker

PRIVATE_CATEGORY_ID = 1483530579051024444
CREATE_VOICE_CHANNEL_ID = 1483530704460583053
CONTROL_TEXT_CHANNEL_ID = 1483530644633161778


class PrivateRoomManager(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.perms = RoomPermissions()
        self.checker = VoicePermissionChecker(self.perms)
        self.active_rooms = self.perms.active_rooms
        self.empty_rooms_check.start()

    def cog_unload(self):
        if self.empty_rooms_check.is_running():
            self.empty_rooms_check.cancel()

    @tasks.loop(minutes=2)
    async def empty_rooms_check(self):
        for guild in self.bot.guilds:
            category = guild.get_channel(PRIVATE_CATEGORY_ID)
            if not category or not isinstance(category, disnake.CategoryChannel):
                continue

            for channel in category.voice_channels:
                if channel.id == CREATE_VOICE_CHANNEL_ID:
                    continue

                if len(channel.members) == 0:
                    text_channel = guild.get_channel(CONTROL_TEXT_CHANNEL_ID)
                    if text_channel and channel.id in self.active_rooms:
                        try:
                            msg_id = self.active_rooms[channel.id]["control_message_id"]
                            msg = await text_channel.fetch_message(msg_id)
                            await msg.delete()
                        except:
                            pass

                        await self.perms.remove_room(channel.id)

                    try:
                        await channel.delete()
                        print(f"🗑️ Удалена пустая комната: {channel.name}")
                    except:
                        pass

    @empty_rooms_check.before_loop
    async def before_empty_check(self):
        await self.bot.wait_until_ready()

    async def create_room(self, member: disnake.Member, name: str = None) -> Optional[disnake.VoiceChannel]:
        category = member.guild.get_channel(PRIVATE_CATEGORY_ID)
        if not category or not isinstance(category, disnake.CategoryChannel):
            return None

        # Проверяем, есть ли уже комната у этого пользователя
        for ch_id, data in self.active_rooms.items():
            if data.get("owner_id") == member.id:
                ch = member.guild.get_channel(ch_id)
                if ch and isinstance(ch, disnake.VoiceChannel):
                    return ch

        if not name:
            name = f"Комната {member.display_name}"

        room_name = f"🔒 {name}"

        overwrites = {
            member.guild.default_role: disnake.PermissionOverwrite(
                view_channel=False,
                connect=False
            ),
            member: disnake.PermissionOverwrite(
                view_channel=True,
                connect=True,
                speak=True,
                stream=True,
                move_members=True,
                mute_members=True,
                deafen_members=True
            )
        }

        channel = await category.create_voice_channel(
            name=room_name,
            overwrites=overwrites,
            user_limit=0
        )

        await self.perms.init_room(channel.id, member.id)

        text_channel = member.guild.get_channel(CONTROL_TEXT_CHANNEL_ID)

        if text_channel:
            from .room_control import RoomControlView, create_control_embed
            embed = create_control_embed(member, channel)
            view = RoomControlView(self, member.id, channel.id)
            msg = await text_channel.send(embed=embed, view=view)

            self.active_rooms[channel.id] = {
                "owner_id": member.id,
                "control_message_id": msg.id
            }
            self.perms.save()

        print(f"✅ Создана приватная комната: {room_name} (владелец: {member.display_name})")
        return channel

    async def delete_room(self, channel_id: int):
        if channel_id not in self.active_rooms:
            return

        for guild in self.bot.guilds:
            channel = guild.get_channel(channel_id)
            if channel:
                try:
                    await channel.delete()
                except:
                    pass
                break

        for guild in self.bot.guilds:
            text_channel = guild.get_channel(CONTROL_TEXT_CHANNEL_ID)
            if text_channel:
                try:
                    msg_id = self.active_rooms[channel_id]["control_message_id"]
                    msg = await text_channel.fetch_message(msg_id)
                    await msg.delete()
                except:
                    pass
                break

        await self.perms.remove_room(channel_id)
        print("🗑️ Комната удалена по запросу")

    @commands.Cog.listener()
    async def on_voice_state_update(self, member, before, after):
        if member.bot:
            return

        await self.checker.on_voice_state_update(member, before, after)

        if after and after.channel and after.channel.id == CREATE_VOICE_CHANNEL_ID:
            room = await self.create_room(member)
            if room:
                try:
                    await member.move_to(room)
                except:
                    pass
            else:
                try:
                    await member.move_to(None)
                except:
                    pass


def setup(bot):
    bot.add_cog(PrivateRoomManager(bot))