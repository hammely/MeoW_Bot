# cogs/PrivateChannels/room_permissions.py
import disnake
import json
import os
from typing import Dict, Optional, Set


ROOMS_FILE = 'data/private_rooms.json'


class RoomPermissions:
    """Класс для управления permissions в приватных комнатах"""

    def __init__(self):
        self.room_settings: Dict[int, dict] = {}
        self.allowed_users: Dict[int, Set[int]] = {}
        self.muted_users: Dict[int, Set[int]] = {}
        self.active_rooms: Dict[int, dict] = {}
        self.load()

    def load(self):
        """Загружает данные из файла"""
        if not os.path.exists(ROOMS_FILE):
            return
        try:
            with open(ROOMS_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.room_settings = {int(k): v for k, v in data.get('room_settings', {}).items()}
            self.allowed_users = {int(k): set(v) for k, v in data.get('allowed_users', {}).items()}
            self.muted_users = {int(k): set(v) for k, v in data.get('muted_users', {}).items()}
            self.active_rooms = {int(k): v for k, v in data.get('active_rooms', {}).items()}
        except Exception as e:
            print(f"⚠️ Ошибка загрузки private_rooms.json: {e}")

    def save(self):
        """Сохраняет данные в файл"""
        os.makedirs('data', exist_ok=True)
        try:
            with open(ROOMS_FILE, 'w', encoding='utf-8') as f:
                json.dump({
                    'room_settings': {str(k): v for k, v in self.room_settings.items()},
                    'allowed_users': {str(k): list(v) for k, v in self.allowed_users.items()},
                    'muted_users': {str(k): list(v) for k, v in self.muted_users.items()},
                    'active_rooms': {str(k): v for k, v in self.active_rooms.items()},
                }, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"⚠️ Ошибка сохранения private_rooms.json: {e}")

    async def init_room(self, channel_id: int, owner_id: int):
        self.room_settings[channel_id] = {
            'owner_id': owner_id,
            'is_open': False,
            'name': None,
            'status': None
        }
        self.allowed_users[channel_id] = {owner_id}
        self.muted_users[channel_id] = set()
        self.save()

    async def remove_room(self, channel_id: int):
        self.room_settings.pop(channel_id, None)
        self.allowed_users.pop(channel_id, None)
        self.muted_users.pop(channel_id, None)
        self.active_rooms.pop(channel_id, None)
        self.save()

    async def is_owner(self, channel_id: int, user_id: int) -> bool:
        settings = self.room_settings.get(channel_id)
        return settings and settings['owner_id'] == user_id

    async def can_connect(self, channel_id: int, user_id: int) -> bool:
        settings = self.room_settings.get(channel_id)
        if not settings:
            return True  # если нет настроек — не приватная, пусть заходят

        if settings['is_open']:
            return True

        return user_id in self.allowed_users.get(channel_id, set())

    async def set_open(self, channel_id: int, open: bool):
        if channel_id in self.room_settings:
            self.room_settings[channel_id]['is_open'] = open
            self.save()

    async def add_user(self, channel_id: int, user_id: int):
        if channel_id not in self.allowed_users:
            self.allowed_users[channel_id] = set()
        self.allowed_users[channel_id].add(user_id)
        self.save()

    async def remove_user(self, channel_id: int, user_id: int):
        if channel_id in self.allowed_users:
            self.allowed_users[channel_id].discard(user_id)
            self.save()

    async def transfer_ownership(self, channel_id: int, new_owner_id: int):
        if channel_id in self.room_settings:
            self.room_settings[channel_id]['owner_id'] = new_owner_id
            await self.add_user(channel_id, new_owner_id)
            if channel_id in self.active_rooms:
                self.active_rooms[channel_id]['owner_id'] = new_owner_id
            self.save()

    async def is_muted(self, channel_id: int, user_id: int) -> bool:
        return user_id in self.muted_users.get(channel_id, set())

    async def mute_user(self, channel_id: int, user_id: int):
        if channel_id not in self.muted_users:
            self.muted_users[channel_id] = set()
        self.muted_users[channel_id].add(user_id)
        self.save()

    async def unmute_user(self, channel_id: int, user_id: int):
        if channel_id in self.muted_users:
            self.muted_users[channel_id].discard(user_id)
            self.save()

    async def get_allowed_users(self, channel_id: int) -> Set[int]:
        return self.allowed_users.get(channel_id, set()).copy()

    async def get_muted_users(self, channel_id: int) -> Set[int]:
        return self.muted_users.get(channel_id, set()).copy()


class VoicePermissionChecker:
    """Проверяет права при попытке подключения к голосовому каналу"""

    def __init__(self, perms: RoomPermissions):
        self.perms = perms

    async def check_voice_connect(self, member: disnake.Member, channel: disnake.VoiceChannel) -> bool:
        if not channel.name.startswith('🔒'):
            return True

        channel_id = channel.id

        if not await self.perms.can_connect(channel_id, member.id):
            if not member.guild_permissions.administrator:
                try:
                    embed = disnake.Embed(
                        color=0xFF0000,
                        title="❌ Доступ запрещен",
                        description="У вас нет прав для подключения к этой комнате."
                    )
                    await member.send(embed=embed)
                except:
                    pass
                return False

        return True

    async def on_voice_state_update(self, member: disnake.Member, before, after):
        if member.bot:
            return

        if after and after.channel and after.channel.name.startswith('🔒'):
            if not await self.check_voice_connect(member, after.channel):
                try:
                    await member.move_to(None)
                except:
                    pass

        if after and after.channel and after.channel.id in self.perms.muted_users:
            if member.id in self.perms.muted_users[after.channel.id]:
                try:
                    await member.edit(mute=True)
                except:
                    pass


def setup(bot):
    pass