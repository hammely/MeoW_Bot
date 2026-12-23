# cogs/PrivateChannels/room_control.py
import disnake
from typing import Optional

def create_control_embed(owner: disnake.Member, channel: disnake.VoiceChannel) -> disnake.Embed:
    """Создает эмбед для управления комнатой"""
    
    # Определяем статус комнаты
    status_text = "<:unlock_meow:1483235847917539349> Открыта (все могут зайти)" if channel.user_limit > 0 else "<:lock_meow:1483235830368567307> Закрыта (только по приглашению)"
    
    embed = disnake.Embed(
        title="<:star1_meow:1483237646938542163> Управление приватной комнатой",
        description=f"**Владелец:** {owner.mention}\n"
                   f"**Комната:** {channel.mention}\n"
                   f"**Статус:** {status_text}\n"
                   f"**Мест:** {channel.user_limit}\n\n"
                   "**Доступные действия:**\n"
                   "<:point_meow:1483238443206316113> <:unlock_meow:1483235847917539349> **Открыть** — открыть доступ для всех\n"
                   "<:point_meow:1483238443206316113> <:lock_meow:1483235830368567307> **Закрыть** — закрыть доступ для всех\n"
                   "<:point_meow:1483238443206316113> <:group_meow:1483235874878652577> **Лимит** — изменить количество мест\n"
                   "<:point_meow:1483238443206316113> <:pencil_meow:1483235890947162335> **Переименовать** — изменить название комнаты\n"
                   "<:point_meow:1483238443206316113> <:crown_meow:1483235905937346620> **Передать права** — передать владение другому\n"
                   "<:point_meow:1483238443206316113> <:userx_meow:1483235920449769502> **Кикнуть** — выгнать пользователя\n"
                   "<:point_meow:1483238443206316113> <:mute_meow:1483029936016199701> **Мут** — замутить в комнате\n"
                   "<:point_meow:1483238443206316113> <:unmute_meow:1483235684130226306> **Снять мут** — размутить\n"
                   "<:point_meow:1483238443206316113> <:delete_meow:1483235667784892437> **Удалить** — удалить комнату",
        color=0xFF0084,
        timestamp=disnake.utils.utcnow()
    )
    
    embed.set_footer(text=f"ID комнаты: {channel.id}")
    return embed


class RoomControlView(disnake.ui.View):
    def __init__(self, cog, owner_id: int, channel_id: int):
        super().__init__(timeout=None)
        self.cog = cog
        self.owner_id = owner_id
        self.channel_id = channel_id
    
    async def interaction_check(self, interaction: disnake.MessageInteraction) -> bool:
        """Проверяет, является ли пользователь владельцем"""
        if interaction.author.id != self.owner_id:
            embed = disnake.Embed(
                color=0x555D62,
                title="<:closes_meow:1483250780625567925> Ошибка",
                description="Только владелец комнаты может управлять ей!"
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return False
        return True
    
    async def get_channel(self, interaction: disnake.MessageInteraction) -> Optional[disnake.VoiceChannel]:
        """Получает объект канала"""
        return interaction.guild.get_channel(self.channel_id)
    
    # Ряд 0 - основные действия
    @disnake.ui.button(emoji="<:unlock_meow:1483235847917539349>", style=disnake.ButtonStyle.gray, row=0)
    async def open_button(self, button: disnake.ui.Button, interaction: disnake.MessageInteraction):
        channel = await self.get_channel(interaction)
        if not channel:
            await interaction.response.send_message("<:closes_meow:1483250780625567925> Канал не найден!", ephemeral=True)
            return
        
        await channel.edit(user_limit=10)
        await channel.set_permissions(
            interaction.guild.default_role,
            view_channel=True,
            connect=True
        )
        await self.cog.perms.set_open(self.channel_id, True)
        
        embed = disnake.Embed(
            color=0xFF0084,
            title="<:unlock_meow:1483235847917539349> Комната открыта",
            description=f"Теперь все могут зайти в {channel.mention}\nЛимит: {channel.user_limit} мест"
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @disnake.ui.button(emoji="<:lock_meow:1483235830368567307>", style=disnake.ButtonStyle.gray, row=0)
    async def close_button(self, button: disnake.ui.Button, interaction: disnake.MessageInteraction):
        channel = await self.get_channel(interaction)
        if not channel:
            await interaction.response.send_message("<:closes_meow:1483250780625567925> Канал не найден!", ephemeral=True)
            return
        
        await channel.edit(user_limit=0)
        await channel.set_permissions(
            interaction.guild.default_role,
            view_channel=True,
            connect=False
        )
        await self.cog.perms.set_open(self.channel_id, False)
        
        embed = disnake.Embed(
            color=0xFF0084,
            title="<:lock_meow:1483235830368567307> Комната закрыта",
            description=f"Все видят {channel.mention}, но зайти могут только вы и приглашенные"
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @disnake.ui.button(emoji="<:group_meow:1483235874878652577>", style=disnake.ButtonStyle.gray, row=0)
    async def limit_button(self, button: disnake.ui.Button, interaction: disnake.MessageInteraction):
        modal = SetUserLimitModal(self)
        await interaction.response.send_modal(modal)
    
    # Ряд 1 - управление
    @disnake.ui.button(emoji="<:pencil_meow:1483235890947162335>", style=disnake.ButtonStyle.gray, row=1)
    async def rename_button(self, button: disnake.ui.Button, interaction: disnake.MessageInteraction):
        modal = RenameRoomModal(self)
        await interaction.response.send_modal(modal)
    
    @disnake.ui.button(emoji="<:crown_meow:1483235905937346620>", style=disnake.ButtonStyle.gray, row=1)
    async def transfer_button(self, button: disnake.ui.Button, interaction: disnake.MessageInteraction):
        modal = TransferOwnershipModal(self)
        await interaction.response.send_modal(modal)
    
    @disnake.ui.button(emoji="<:userx_meow:1483235920449769502>", style=disnake.ButtonStyle.gray, row=1)
    async def kick_button(self, button: disnake.ui.Button, interaction: disnake.MessageInteraction):
        modal = KickUserModal(self)
        await interaction.response.send_modal(modal)
    
    # Ряд 2 - мут
    @disnake.ui.button(emoji="<:mute_meow:1483029936016199701>", style=disnake.ButtonStyle.gray, row=2)
    async def mute_button(self, button: disnake.ui.Button, interaction: disnake.MessageInteraction):
        modal = MuteUserModal(self)
        await interaction.response.send_modal(modal)
    
    @disnake.ui.button(emoji="<:unmute_meow:1483235684130226306>", style=disnake.ButtonStyle.gray, row=2)
    async def unmute_button(self, button: disnake.ui.Button, interaction: disnake.MessageInteraction):
        modal = UnmuteUserModal(self)
        await interaction.response.send_modal(modal)
    
    # Ряд 3 - удаление
    @disnake.ui.button(emoji="<:delete_meow:1483235667784892437>", style=disnake.ButtonStyle.gray, row=3)
    async def delete_button(self, button: disnake.ui.Button, interaction: disnake.MessageInteraction):
        await interaction.response.defer()
        
        channel = await self.get_channel(interaction)
        if channel:
            try:
                await channel.delete()
            except:
                pass
        
        await self.cog.delete_room(self.channel_id)
        
        embed = disnake.Embed(
            color=0xFF0084,
            title="<:delete_meow:1483235667784892437> Комната удалена",
            description="Комната успешно удалена"
        )
        await interaction.followup.send(embed=embed, ephemeral=True)


class SetUserLimitModal(disnake.ui.Modal):
    def __init__(self, view):
        self.view = view
        components = [
            disnake.ui.TextInput(
                label="Количество мест",
                placeholder="Введите число от 0 до 99 (0 = безлимит)",
                custom_id="limit",
                style=disnake.TextInputStyle.short,
                max_length=2,
                required=True
            )
        ]
        super().__init__(title="<:group_meow:1483235874878652577>", components=components)
    
    async def callback(self, interaction: disnake.ModalInteraction):
        try:
            limit = int(interaction.text_values["limit"])
            if limit < 0 or limit > 99:
                raise ValueError
            
            channel = await self.view.get_channel(interaction)
            if not channel:
                await interaction.response.send_message("<:closes_meow:1483250780625567925> Канал не найден!", ephemeral=True)
                return
            
            await channel.edit(user_limit=limit)
            
            embed = disnake.Embed(
                color=0xFF0084,
                title="<:check_meow:1483250735058780251> Лимит изменен",
                description=f"Теперь в комнате может быть {limit if limit > 0 else 'безлимит'} пользователей"
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except:
            embed = disnake.Embed(
                color=0x555D62,
                title="<:closes_meow:1483250780625567925> Ошибка",
                description="Введите корректное число от 0 до 99!"
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)


class RenameRoomModal(disnake.ui.Modal):
    def __init__(self, view):
        self.view = view
        components = [
            disnake.ui.TextInput(
                label="Новое название",
                placeholder="Введите название комнаты...",
                custom_id="name",
                style=disnake.TextInputStyle.short,
                max_length=32,
                required=True
            )
        ]
        super().__init__(title="<:pencil_meow:1483235890947162335>", components=components)
    
    async def callback(self, interaction: disnake.ModalInteraction):
        new_name = interaction.text_values["name"]
        
        channel = await self.view.get_channel(interaction)
        if not channel:
            await interaction.response.send_message("<:closes_meow:1483250780625567925> Канал не найден!", ephemeral=True)
            return
        
        await channel.edit(name=f"🔒 {new_name}")
        
        embed = disnake.Embed(
            color=0xFF0084,
            title="<:check_meow:1483250735058780251> Комната переименована",
            description=f"Новое название: {new_name}"
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)


class TransferOwnershipModal(disnake.ui.Modal):
    def __init__(self, view):
        self.view = view
        components = [
            disnake.ui.TextInput(
                label="ID нового владельца",
                placeholder="Введите ID пользователя...",
                custom_id="user_id",
                style=disnake.TextInputStyle.short,
                max_length=20,
                required=True
            )
        ]
        super().__init__(title="<:crown_meow:1483235905937346620>", components=components)
    
    async def callback(self, interaction: disnake.ModalInteraction):
        try:
            new_owner_id = int(interaction.text_values["user_id"])
            new_owner = interaction.guild.get_member(new_owner_id)
            
            if not new_owner:
                raise ValueError
            
            await self.view.cog.perms.transfer_ownership(self.view.channel_id, new_owner_id)
            self.view.owner_id = new_owner_id
            
            embed = disnake.Embed(
                color=0xFF0084,
                title="<:check_meow:1483250735058780251> Права переданы",
                description=f"Новый владелец: {new_owner.mention}"
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except:
            embed = disnake.Embed(
                color=0x555D62,
                title="<:closes_meow:1483250780625567925> Ошибка",
                description="Пользователь не найден!"
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)


class KickUserModal(disnake.ui.Modal):
    def __init__(self, view):
        self.view = view
        components = [
            disnake.ui.TextInput(
                label="ID пользователя",
                placeholder="Введите ID пользователя...",
                custom_id="user_id",
                style=disnake.TextInputStyle.short,
                max_length=20,
                required=True
            )
        ]
        super().__init__(title="<:userx_meow:1483235920449769502>", components=components)
    
    async def callback(self, interaction: disnake.ModalInteraction):
        try:
            user_id = int(interaction.text_values["user_id"])
            target = interaction.guild.get_member(user_id)
            
            if not target:
                raise ValueError
            
            channel = await self.view.get_channel(interaction)
            if not channel:
                await interaction.response.send_message("<:closes_meow:1483250780625567925> Канал не найден!", ephemeral=True)
                return
            
            if target.voice and target.voice.channel and target.voice.channel.id == channel.id:
                await target.move_to(None)
                
                embed = disnake.Embed(
                    color=0xFF0084,
                    title="<:check_meow:1483250735058780251> Пользователь кикнут",
                    description=f"{target.mention} удален из комнаты"
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
            else:
                embed = disnake.Embed(
                    color=0x555D62,
                    title="<:closes_meow:1483250780625567925> Ошибка",
                    description="Пользователь не в вашей комнате"
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                
        except:
            embed = disnake.Embed(
                color=0x555D62,
                title="<:closes_meow:1483250780625567925> Ошибка",
                description="Пользователь не найден!"
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)


class MuteUserModal(disnake.ui.Modal):
    def __init__(self, view):
        self.view = view
        components = [
            disnake.ui.TextInput(
                label="ID пользователя",
                placeholder="Введите ID пользователя...",
                custom_id="user_id",
                style=disnake.TextInputStyle.short,
                max_length=20,
                required=True
            )
        ]
        super().__init__(title="<:mute_meow:1483029936016199701>", components=components)
    
    async def callback(self, interaction: disnake.ModalInteraction):
        try:
            user_id = int(interaction.text_values["user_id"])
            target = interaction.guild.get_member(user_id)
            
            if not target:
                raise ValueError
            
            channel = await self.view.get_channel(interaction)
            if not channel:
                await interaction.response.send_message("<:closes_meow:1483250780625567925> Канал не найден!", ephemeral=True)
                return
            
            if target.voice and target.voice.channel and target.voice.channel.id == channel.id:
                await target.edit(mute=True)
                await self.view.cog.perms.mute_user(self.view.channel_id, user_id)
                
                embed = disnake.Embed(
                    color=0xFF0084,
                    title="<:check_meow:1483250735058780251> Пользователь заглушен",
                    description=f"{target.mention} заглушен в комнате"
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
            else:
                embed = disnake.Embed(
                    color=0x555D62,
                    title="<:closes_meow:1483250780625567925> Ошибка",
                    description="Пользователь не в вашей комнате"
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                
        except:
            embed = disnake.Embed(
                color=0x555D62,
                title="<:closes_meow:1483250780625567925> Ошибка",
                description="Пользователь не найден!"
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)


class UnmuteUserModal(disnake.ui.Modal):
    def __init__(self, view):
        self.view = view
        components = [
            disnake.ui.TextInput(
                label="ID пользователя",
                placeholder="Введите ID пользователя...",
                custom_id="user_id",
                style=disnake.TextInputStyle.short,
                max_length=20,
                required=True
            )
        ]
        super().__init__(title="<:unmute_meow:1483235684130226306>", components=components)
    
    async def callback(self, interaction: disnake.ModalInteraction):
        try:
            user_id = int(interaction.text_values["user_id"])
            target = interaction.guild.get_member(user_id)
            
            if not target:
                raise ValueError
            
            channel = await self.view.get_channel(interaction)
            if not channel:
                await interaction.response.send_message("<:closes_meow:1483250780625567925> Канал не найден!", ephemeral=True)
                return
            
            if target.voice and target.voice.channel and target.voice.channel.id == channel.id:
                await target.edit(mute=False)
                await self.view.cog.perms.unmute_user(self.view.channel_id, user_id)
                
                embed = disnake.Embed(
                    color=0xFF0084,
                    title="<:check_meow:1483250735058780251> Мут снят",
                    description=f"{target.mention} больше не заглушен"
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
            else:
                embed = disnake.Embed(
                    color=0x555D62,
                    title="<:closes_meow:1483250780625567925> Ошибка",
                    description="Пользователь не в вашей комнате"
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                
        except:
            embed = disnake.Embed(
                color=0x555D62,
                title="<:closes_meow:1483250780625567925> Ошибка",
                description="Пользователь не найден!"
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)

def setup(bot):
    pass