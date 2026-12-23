# cogs/Shop/role_management.py
import disnake
from disnake.ui import Container, Section, TextDisplay, Button, Separator
from .models import UserRole

from utils.emojis import (
    COIN_EMOJI, BACK_EMOJI, STAR_EMOJI, SPARKLES_EMOJI,
    ROLE_EMOJI, GIFT_EMOJI, POINT_EMOJI, CLOSE_EMOJI,
    WARN_EMOJI, CHECK_EMOJI, RING_EMOJI, CROWN_EMOJI,
    SELL_EMOJI, GIVE_EMOJI, TAKE_EMOJI,
    DELETE_EMOJI, RENAME_EMOJI, COLOR_EMOJI, MY_ROLES_EMOJI
)

# Цены
RENAME_PRICE = 500
RECOLOR_PRICE = 500

def create_management_container(
    cog,
    role: UserRole,
    guild_role: disnake.Role = None
) -> Container:
    """Создаёт контейнер управления ролью с выпадающим списком"""
    
    role_name = guild_role.name if guild_role else role.name
    role_color = guild_role.color.value if guild_role and guild_role.color.value != 0 else role.color
    member_count = len(guild_role.members) if guild_role else 0
    
    if role.for_sale:
        sale_status = f"{SELL_EMOJI} **В ПРОДАЖЕ**"
        sale_info = f"Цена: **{role.price}** {COIN_EMOJI}"
    else:
        sale_status = "**НЕ ПРОДАЁТСЯ**"
        sale_info = "Роль не доступна для покупки"
    
    # Создаём ActionRow и добавляем в него селект
    action_row = disnake.ui.ActionRow()
    action_row.append_item(RoleManagementSelect(cog, role))
    
    return Container(
        Section(
            TextDisplay(content=f"{RING_EMOJI} **Управление ролью**"),
            TextDisplay(content=f"**{role_name}**"),
            accessory=Button(
                label="Назад к ролям",
                custom_id="my_roles",
                emoji=BACK_EMOJI,
                style=disnake.ButtonStyle.gray
            )
        ),
        Separator(divider=True, spacing=disnake.SeparatorSpacing.large),
        Section(
            TextDisplay(content=f"{STAR_EMOJI} **Информация**"),
            TextDisplay(content=(
                f"{POINT_EMOJI} Владелец: <@{role.owner_id}>\n"
                f"{POINT_EMOJI} Создана: <t:{int(role.created_at)}:R>\n"
                f"{POINT_EMOJI} Участников: **{member_count}**\n"
                f"{POINT_EMOJI} Продаж: **{role.sales_count}**\n"
                f"{POINT_EMOJI} Статус: {sale_status}\n"
                f"{POINT_EMOJI} {sale_info}"
            )),
            accessory=Button(
                label="—",
                custom_id=f"noop_info_{role.role_id}",
                style=disnake.ButtonStyle.gray,
                disabled=True
            )
        ),
        Separator(divider=True, spacing=disnake.SeparatorSpacing.large),
        Section(
            TextDisplay(content=f"{SPARKLES_EMOJI} **Действия с ролью**"),
            TextDisplay(content=(
                f"{RENAME_EMOJI} **Переименовать** — {RENAME_PRICE} {COIN_EMOJI}\n"
                f"{COLOR_EMOJI} **Изменить цвет** — {RECOLOR_PRICE} {COIN_EMOJI}\n"
                f"{SELL_EMOJI} **Продажа** — {'Снять с продажи' if role.for_sale else 'Выставить на продажу'}\n"
                f"{GIVE_EMOJI} **Выдать роль** — другому участнику\n"
                f"{TAKE_EMOJI} **Забрать роль** — у участника\n"
                f"{DELETE_EMOJI} **Удалить роль** — безвозвратно"
            )),
            accessory=Button(
                label="—",
                custom_id=f"noop_actions_{role.role_id}",
                style=disnake.ButtonStyle.gray,
                disabled=True
            )
        ),
        # ActionRow с селектом внутри контейнера
        action_row,
        accent_colour=disnake.Colour(role_color)
    )

class RoleManagementSelect(disnake.ui.Select):
    """Выпадающий список для управления ролью"""
    
    def __init__(self, cog, role: UserRole):
        self.cog = cog
        self.role = role
        
        options = [
            disnake.SelectOption(
                label="Переименовать",
                value="rename",
                description=f"Сменить название • {RENAME_PRICE} монет",
                emoji=RENAME_EMOJI
            ),
            disnake.SelectOption(
                label="Изменить цвет",
                value="recolor",
                description=f"Сменить цвет • {RECOLOR_PRICE} монет",
                emoji=COLOR_EMOJI
            )
        ]
        
        if role.for_sale:
            options.append(
                disnake.SelectOption(
                    label="Снять с продажи",
                    value="unsell",
                    description="Убрать роль из магазина",
                    emoji=CLOSE_EMOJI
                )
            )
        else:
            options.append(
                disnake.SelectOption(
                    label="Выставить на продажу",
                    value="sell",
                    description="Продать роль в магазине",
                    emoji=SELL_EMOJI
                )
            )
        
        options.extend([
            disnake.SelectOption(
                label="Выдать роль",
                value="give",
                description="Выдать роль другому участнику",
                emoji=GIVE_EMOJI
            ),
            disnake.SelectOption(
                label="Забрать роль",
                value="take",
                description="Забрать роль у участника",
                emoji=TAKE_EMOJI
            ),
            disnake.SelectOption(
                label="Удалить роль",
                value="delete",
                description="Полностью удалить роль",
                emoji=DELETE_EMOJI
            )
        ])
        
        super().__init__(
            custom_id=f"manage_role_action_{role.role_id}", # 👇 Добавляем явный ID
            placeholder="Выберите действие...",
            options=options,
            min_values=1,
            max_values=1
        )
    
    # Весь метод async def callback(...) из этого класса НУЖНО УДАЛИТЬ!
# ==================== МОДАЛЬНЫЕ ОКНА ====================

class RenameRoleModal(disnake.ui.Modal):
    def __init__(self, cog, role: UserRole):
        self.cog = cog
        self.role = role
        super().__init__(
            title="✏️ Переименование роли",
            components=[
                disnake.ui.TextInput(
                    label="Новое название",
                    placeholder="Введите новое название...",
                    custom_id="name",
                    style=disnake.TextInputStyle.short,
                    max_length=32,
                    required=True
                )
            ]
        )
    
    async def callback(self, interaction: disnake.ModalInteraction):
        if not isinstance(interaction.author, disnake.Member):
            await interaction.response.send_message(
                f"{WARN_EMOJI} Эта команда доступна только на сервере!", ephemeral=True
            )
            return
                
        new_name = interaction.text_values["name"]
        
        # Проверяем баланс
        user_data = await self.cog.db.get_user(interaction.author)
        if not user_data or user_data[1] < RENAME_PRICE:
            await interaction.response.send_message(
                f"{WARN_EMOJI} Недостаточно средств! Нужно {RENAME_PRICE} {COIN_EMOJI}",
                ephemeral=True
            )
            return
        
        await self.cog.db.update_money(interaction.author, -RENAME_PRICE)
        await self.cog.db.add_transaction(
            interaction.author.id, -RENAME_PRICE,
            f"Переименование роли {self.role.name}"
        )
        
        if interaction.guild:
            guild_role = interaction.guild.get_role(self.role.role_id)
            if guild_role:
                old_name = self.role.name
                await guild_role.edit(name=new_name)
                self.role.name = new_name
                await self.cog.shop_data.update_role(self.role)
                
                await interaction.response.send_message(
                    f"{CHECK_EMOJI} Роль переименована: **{old_name}** → **{new_name}**\n"
                    f"Списано: {RENAME_PRICE} {COIN_EMOJI}",
                    ephemeral=True
                )
                return
        
        await interaction.response.send_message(
            f"{WARN_EMOJI} Не удалось переименовать роль!",
            ephemeral=True
        )


class ChangeColorModal(disnake.ui.Modal):
    def __init__(self, cog, role: UserRole):
        self.cog = cog
        self.role = role
        super().__init__(
            title="🎨 Изменение цвета",
            components=[
                disnake.ui.TextInput(
                    label="Новый цвет (HEX)",
                    placeholder="Например: FF0000 для красного",
                    custom_id="color",
                    style=disnake.TextInputStyle.short,
                    max_length=6,
                    required=True
                )
            ]
        )
    
    async def callback(self, interaction: disnake.ModalInteraction):
        if not isinstance(interaction.author, disnake.Member):
            await interaction.response.send_message(
                f"{WARN_EMOJI} Эта команда доступна только на сервере!", ephemeral=True
            )
            return
                
        color_hex = interaction.text_values["color"].strip("#")
        
        try:
            color = int(color_hex, 16)
        except ValueError:
            await interaction.response.send_message(
                f"{WARN_EMOJI} Неверный формат цвета! Используйте HEX.",
                ephemeral=True
            )
            return
        
        # Проверяем баланс
        user_data = await self.cog.db.get_user(interaction.author)
        if not user_data or user_data[1] < RECOLOR_PRICE:
            await interaction.response.send_message(
                f"{WARN_EMOJI} Недостаточно средств! Нужно {RECOLOR_PRICE} {COIN_EMOJI}",
                ephemeral=True
            )
            return
        
        await self.cog.db.update_money(interaction.author, -RECOLOR_PRICE)
        await self.cog.db.add_transaction(
            interaction.author.id, -RECOLOR_PRICE,
            f"Изменение цвета роли {self.role.name}"
        )
        
        if interaction.guild:
            guild_role = interaction.guild.get_role(self.role.role_id)
            if guild_role:
                await guild_role.edit(color=color)
                self.role.color = color
                await self.cog.shop_data.update_role(self.role)
                
                await interaction.response.send_message(
                    f"{CHECK_EMOJI} Цвет изменён на **#{color_hex}**\n"
                    f"Списано: {RECOLOR_PRICE} {COIN_EMOJI}",
                    ephemeral=True
                )
                return
        
        await interaction.response.send_message(
            f"{WARN_EMOJI} Не удалось изменить цвет!",
            ephemeral=True
        )


class SetPriceModal(disnake.ui.Modal):
    def __init__(self, cog, role: UserRole):
        self.cog = cog
        self.role = role
        super().__init__(
            title="💰 Выставить на продажу",
            components=[
                disnake.ui.TextInput(
                    label="Цена продажи",
                    placeholder="Введите цену в монетах...",
                    custom_id="price",
                    style=disnake.TextInputStyle.short,
                    max_length=6,
                    required=True
                )
            ]
        )
    
    async def callback(self, interaction: disnake.ModalInteraction):
        if not isinstance(interaction.author, disnake.Member):
            await interaction.response.send_message(
                f"{WARN_EMOJI} Эта команда доступна только на сервере!", ephemeral=True
            )
            return
        
        try:
            price = int(interaction.text_values["price"])
            if price < 0:
                raise ValueError
        except ValueError:
            await interaction.response.send_message(
                f"{WARN_EMOJI} Введите корректную цену!",
                ephemeral=True
            )
            return
        
        self.role.price = price
        self.role.for_sale = True
        await self.cog.shop_data.put_role_for_sale(self.role)
        
        await self.cog.db.add_transaction(
            interaction.author.id, 0,
            f"Выставление роли {self.role.name} на продажу за {price} {COIN_EMOJI}"
        )
        await self.cog.shop_data.add_to_history(
            self.role.role_id, interaction.author.id, "put_on_sale", price
        )
        
        await interaction.response.send_message(
            f"{CHECK_EMOJI} Роль **{self.role.name}** выставлена на продажу за {price} {COIN_EMOJI}!",
            ephemeral=True
        )


class GiveRoleModal(disnake.ui.Modal):
    def __init__(self, cog, role: UserRole):
        self.cog = cog
        self.role = role
        super().__init__(
            title="🎁 Выдать роль",
            components=[
                disnake.ui.TextInput(
                    label="ID пользователя",
                    placeholder="Введите ID пользователя...",
                    custom_id="user_id",
                    style=disnake.TextInputStyle.short,
                    max_length=20,
                    required=True
                )
            ]
        )
    
    async def callback(self, interaction: disnake.ModalInteraction):
        if not isinstance(interaction.author, disnake.Member):
            await interaction.response.send_message(
                f"{WARN_EMOJI} Эта команда доступна только на сервере!", ephemeral=True
            )
            return
        
        if interaction.guild is None:
            return
        
        try:
            user_id = int(interaction.text_values["user_id"])
            target = interaction.guild.get_member(user_id)
            if not target:
                raise ValueError
        except ValueError:
            await interaction.response.send_message(
                f"{WARN_EMOJI} Пользователь не найден! Проверьте ID.",
                ephemeral=True
            )
            return
        
        guild_role = interaction.guild.get_role(self.role.role_id)
        if guild_role:
            await target.add_roles(guild_role)
            
            await self.cog.db.add_item(
                user_id=target.id,
                item_id=f"role_{self.role.role_id}",
                item_type="role",
                owner_id=self.role.owner_id,
                source="gift",
                item_data={
                    "name": self.role.name,
                    "color": self.role.color,
                    "price": self.role.price
                }
            )
            
            await self.cog.db.add_transaction(
                interaction.author.id, 0,
                f"Выдача роли {self.role.name} пользователю {target.display_name}"
            )
            
            await interaction.response.send_message(
                f"{CHECK_EMOJI} Роль **{self.role.name}** выдана {target.mention}!",
                ephemeral=True
            )
            return
        
        await interaction.response.send_message(
            f"{WARN_EMOJI} Роль не найдена на сервере!",
            ephemeral=True
        )


class TakeRoleModal(disnake.ui.Modal):
    def __init__(self, cog, role: UserRole):
        self.cog = cog
        self.role = role
        super().__init__(
            title="↩️ Забрать роль",
            components=[
                disnake.ui.TextInput(
                    label="ID пользователя",
                    placeholder="Введите ID пользователя...",
                    custom_id="user_id",
                    style=disnake.TextInputStyle.short,
                    max_length=20,
                    required=True
                )
            ]
        )
    
    async def callback(self, interaction: disnake.ModalInteraction):
        if not isinstance(interaction.author, disnake.Member):
            await interaction.response.send_message(
                f"{WARN_EMOJI} Эта команда доступна только на сервере!", ephemeral=True
            )
            return
        
        if interaction.guild is None:
            return
        
        try:
            user_id = int(interaction.text_values["user_id"])
            target = interaction.guild.get_member(user_id)
            if not target:
                raise ValueError
        except ValueError:
            await interaction.response.send_message(
                f"{WARN_EMOJI} Пользователь не найден! Проверьте ID.",
                ephemeral=True
            )
            return
        
        guild_role = interaction.guild.get_role(self.role.role_id)
        if guild_role and guild_role in target.roles:
            await target.remove_roles(guild_role)
            await self.cog.db.remove_item(target.id, f"role_{self.role.role_id}")
            
            await self.cog.db.add_transaction(
                interaction.author.id, 0,
                f"Забор роли {self.role.name} у {target.display_name}"
            )
            
            await interaction.response.send_message(
                f"{CHECK_EMOJI} Роль **{self.role.name}** забрана у {target.mention}!",
                ephemeral=True
            )
            return
        
        await interaction.response.send_message(
            f"{WARN_EMOJI} У пользователя нет этой роли!",
            ephemeral=True
        )


def setup(bot):
    pass