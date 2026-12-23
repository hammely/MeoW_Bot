# cogs/Shop/role_shop.py
import disnake
from typing import List, Optional
from datetime import datetime
from .models import UserRole

from utils.emojis import (
    COIN_EMOJI, BACK_EMOJI, STAR_EMOJI, SPARKLES_EMOJI,
    ROLE_EMOJI, GIFT_EMOJI, POINT_EMOJI, CLOSE_EMOJI,
    WARN_EMOJI, CHECK_EMOJI, RING_EMOJI,
    SELL_EMOJI, DELETE_EMOJI, LEFT_EMOJI, RIGHT_EMOJI, PIG_EMOJI, USER_EMOJI, CHART_EMOJI
)

CREATE_ROLE_PRICE = 10000
ROLES_PER_PAGE = 5


class RoleShopView:
    """Генерирует контейнеры для магазина ролей"""
    
    def __init__(self, cog):
        self.cog = cog
    
    def main_menu(self) -> disnake.ui.Container:
        """Главное меню магазина ролей"""
        return disnake.ui.Container(
            disnake.ui.Section(
                disnake.ui.TextDisplay(content=f"{ROLE_EMOJI} **Магазин ролей**"),
                disnake.ui.TextDisplay(content=(
                    f"**Возможности:**\n"
                    f"{POINT_EMOJI} Создайте свою уникальную роль\n"
                    f"{POINT_EMOJI} Выставляйте её на продажу\n"
                    f"{POINT_EMOJI} Покупайте роли других участников\n"
                    f"{POINT_EMOJI} Управляйте цветом и названием\n\n"
                    "*За каждую роль взимается ежемесячная плата 10% от стоимости*"
                )),
                accessory=disnake.ui.Button(
                    label="Назад",
                    custom_id="back_to_main",
                    emoji=BACK_EMOJI,
                    style=disnake.ButtonStyle.gray
                )
            ),
            disnake.ui.Separator(divider=True, spacing=disnake.SeparatorSpacing.large),
            disnake.ui.Section(
                disnake.ui.TextDisplay(content=f"{SPARKLES_EMOJI} **Создать новую роль**"),
                disnake.ui.TextDisplay(content=f"Стоимость: **{CREATE_ROLE_PRICE}** {COIN_EMOJI}"),
                accessory=disnake.ui.Button(
                    label="Создать",
                    custom_id="create_role",
                    style=disnake.ButtonStyle.gray
                )
            ),
            disnake.ui.Separator(divider=False, spacing=disnake.SeparatorSpacing.small),
            disnake.ui.Section(
                disnake.ui.TextDisplay(content=f"{RING_EMOJI} **Мои роли**"),
                disnake.ui.TextDisplay(content="Просмотр и управление вашими ролями"),
                accessory=disnake.ui.Button(
                    label="Мои роли",
                    custom_id="my_roles",
                    style=disnake.ButtonStyle.gray
                )
            ),
            disnake.ui.Separator(divider=False, spacing=disnake.SeparatorSpacing.small),
            disnake.ui.Section(
                disnake.ui.TextDisplay(content=f"{GIFT_EMOJI} **Купить роль**"),
                disnake.ui.TextDisplay(content="Покупка ролей других участников"),
                accessory=disnake.ui.Button(
                    label="Купить",
                    custom_id="buy_role_menu",
                    style=disnake.ButtonStyle.gray
                )
            ),
            accent_colour=disnake.Colour(0xFF0084)
        )
    
    async def for_sale_list(
        self, interaction: disnake.MessageInteraction, page: int = 0
    ) -> disnake.ui.Container:
        """Список ролей на продаже с пагинацией"""
        if interaction.guild is None:
            return self._error_container("Сервер не найден")
        
        roles = await self.cog.shop_data.get_roles_for_sale()
        total_pages = max(1, (len(roles) + ROLES_PER_PAGE - 1) // ROLES_PER_PAGE)
        page = max(0, min(page, total_pages - 1))
        
        start = page * ROLES_PER_PAGE
        end = start + ROLES_PER_PAGE
        page_roles = roles[start:end]
        
        components = [
            disnake.ui.Section(
                disnake.ui.TextDisplay(content=f"{GIFT_EMOJI} **Роли на продаже**"),
                disnake.ui.TextDisplay(
                    content=f"Всего: **{len(roles)}** | Страница **{page + 1}** из **{total_pages}**"
                ),
                accessory=disnake.ui.Button(
                    label="Назад",
                    custom_id="goto_roles",
                    emoji=BACK_EMOJI,
                    style=disnake.ButtonStyle.gray
                )
            ),
            disnake.ui.Separator(divider=True, spacing=disnake.SeparatorSpacing.large)
        ]
        
        if not page_roles:
            components.append(
                disnake.ui.Section(
                    disnake.ui.TextDisplay(content="Сейчас нет ролей для продажи"),
                    disnake.ui.TextDisplay(content="Загляните позже или создайте свою!"),
                    accessory=disnake.ui.Button(
                        label="Обновить",
                        custom_id="buy_role_menu",
                        emoji=SPARKLES_EMOJI,
                        style=disnake.ButtonStyle.gray
                    )
                )
            )
        else:
            for i, role in enumerate(page_roles, start + 1):
                guild_role = interaction.guild.get_role(role.role_id)
                role_name = guild_role.name if guild_role else role.name
                seller = interaction.guild.get_member(role.owner_id)
                seller_name = seller.display_name if seller else f"ID: {role.owner_id}"
                
                components.append(
                    disnake.ui.Section(
                        disnake.ui.TextDisplay(content=f"**{i}. {role_name}**"),
                        disnake.ui.TextDisplay(
                            content=(
                                f"{PIG_EMOJI} **{role.price}** | "
                                f"{USER_EMOJI} **{seller_name}** | "
                                f"{CHART_EMOJI} Продаж: **{role.sales_count}**"
                            )
                        ),
                        accessory=disnake.ui.Button(
                            label="Купить",
                            custom_id=f"buy_role_{role.role_id}",
                            style=disnake.ButtonStyle.gray
                        )
                    )
                )
                if i < end:
                    components.append(
                        disnake.ui.Separator(divider=False, spacing=disnake.SeparatorSpacing.small)
                    )
        
        # Пагинация
        if total_pages > 1:
            components.append(
                disnake.ui.Separator(divider=True, spacing=disnake.SeparatorSpacing.large)
            )
            components.append(
                disnake.ui.Section(
                    disnake.ui.TextDisplay(content=f"Страница **{page + 1}** из **{total_pages}**"),
                    accessory=disnake.ui.Button(
                        label=f"◀",
                        custom_id=f"forsale_page_{page - 1}",
                        style=disnake.ButtonStyle.gray,
                        disabled=(page == 0)
                    )
                )
            )
            components.append(
                disnake.ui.Section(
                    disnake.ui.TextDisplay(content="—"),
                    accessory=disnake.ui.Button(
                        label=f"▶",
                        custom_id=f"forsale_page_{page + 1}",
                        style=disnake.ButtonStyle.gray,
                        disabled=(page >= total_pages - 1)
                    )
                )
            )
        
        return disnake.ui.Container(*components, accent_colour=disnake.Colour(0xFF0084))
    
    async def my_roles_list(self, interaction: disnake.MessageInteraction) -> disnake.ui.Container:
        """Список ролей пользователя"""
        if interaction.guild is None:
            return self._error_container("Сервер не найден")
        
        user_items = await self.cog.db.get_user_inventory(interaction.author.id)
        
        owned_roles = []
        borrowed_roles = []
        
        for item in user_items:
            if item[3] == 'role':
                role_id = int(item[2].replace('role_', ''))
                guild_role = interaction.guild.get_role(role_id)
                if not guild_role:
                    continue
                if item[4] == interaction.author.id:
                    owned_roles.append((item, guild_role))
                else:
                    borrowed_roles.append((item, guild_role))
        
        components = [
            disnake.ui.Section(
                disnake.ui.TextDisplay(content=f"{RING_EMOJI} **Мои роли**"),
                disnake.ui.TextDisplay(
                    content=f"Управляемых: **{len(owned_roles)}** | Полученных: **{len(borrowed_roles)}**"
                ),
                accessory=disnake.ui.Button(
                    label="Назад",
                    custom_id="goto_roles",
                    emoji=BACK_EMOJI,
                    style=disnake.ButtonStyle.gray
                )
            ),
            disnake.ui.Separator(divider=True, spacing=disnake.SeparatorSpacing.large)
        ]
        
        if not owned_roles and not borrowed_roles:
            components.append(
                disnake.ui.Section(
                    disnake.ui.TextDisplay(content="У вас пока нет ролей"),
                    disnake.ui.TextDisplay(content=f"Создайте первую за {CREATE_ROLE_PRICE} {COIN_EMOJI}"),
                    accessory=disnake.ui.Button(
                        label="Создать роль",
                        custom_id="create_role",
                        emoji=ROLE_EMOJI,
                        style=disnake.ButtonStyle.gray
                    )
                )
            )
        else:
            btn_counter = 0
            
            if owned_roles:
                components.append(
                    disnake.ui.Section(
                        disnake.ui.TextDisplay(content=f"{STAR_EMOJI} **Ваши роли:**"),
                        accessory=disnake.ui.Button(
                            label="—",
                            custom_id=f"noop_owned_{interaction.message.id}_{btn_counter}",
                            style=disnake.ButtonStyle.gray,
                            disabled=True
                        )
                    )
                )
                btn_counter += 1
                
                for item, guild_role in owned_roles[:10]:
                    role_data = await self.cog.shop_data.get_role_by_id(guild_role.id)
                    status = f"{SELL_EMOJI} В продаже" if role_data and role_data.for_sale else "Не продаётся"
                    components.append(
                        disnake.ui.Section(
                            disnake.ui.TextDisplay(content=f"**{guild_role.name}** — {status}"),
                            accessory=disnake.ui.Button(
                                label="Управлять",
                                custom_id=f"manage_role_{guild_role.id}",
                                emoji=RING_EMOJI,
                                style=disnake.ButtonStyle.gray
                            )
                        )
                    )
            
            if borrowed_roles:
                components.append(
                    disnake.ui.Separator(divider=True, spacing=disnake.SeparatorSpacing.small)
                )
                components.append(
                    disnake.ui.Section(
                        disnake.ui.TextDisplay(content=f"{GIFT_EMOJI} **Полученные роли:**"),
                        accessory=disnake.ui.Button(
                            label="—",
                            custom_id=f"noop_borrowed_{interaction.message.id}_{btn_counter}",
                            style=disnake.ButtonStyle.gray,
                            disabled=True
                        )
                    )
                )
                btn_counter += 1
                
                for item, guild_role in borrowed_roles[:10]:
                    components.append(
                        disnake.ui.Section(
                            disnake.ui.TextDisplay(content=f"**{guild_role.name}**"),
                            accessory=disnake.ui.Button(
                                label="Удалить",
                                custom_id=f"remove_role_{guild_role.id}",
                                emoji=DELETE_EMOJI,
                                style=disnake.ButtonStyle.gray
                            )
                        )
                    )
        
        return disnake.ui.Container(*components, accent_colour=disnake.Colour(0xFF0084))
    
    def _error_container(self, message: str) -> disnake.ui.Container:
        """Контейнер с сообщением об ошибке"""
        return disnake.ui.Container(
            disnake.ui.Section(
                disnake.ui.TextDisplay(content=f"{WARN_EMOJI} **Ошибка**"),
                disnake.ui.TextDisplay(content=message),
                accessory=disnake.ui.Button(
                    label="Назад",
                    custom_id="back_to_main",
                    emoji=BACK_EMOJI,
                    style=disnake.ButtonStyle.gray
                )
            ),
            accent_colour=disnake.Colour(0x555D62)
        )


class CreateRoleModal(disnake.ui.Modal):
    """Модальное окно создания роли"""
    
    def __init__(self, cog):
        self.cog = cog
        super().__init__(
            title="✨ Создание роли",
            components=[
                disnake.ui.TextInput(
                    label="Название роли",
                    placeholder="Введите название...",
                    custom_id="name",
                    style=disnake.TextInputStyle.short,
                    max_length=32,
                    required=True
                ),
                disnake.ui.TextInput(
                    label="Цвет (HEX)",
                    placeholder="FF0000 для красного",
                    custom_id="color",
                    style=disnake.TextInputStyle.short,
                    max_length=7,
                    required=False
                )
            ]
        )
    
    async def callback(self, interaction: disnake.ModalInteraction):
        if interaction.guild is None:
            return
        
        name = interaction.text_values["name"]
        color_hex = interaction.text_values.get("color", "").strip("#")
        
        user_data = await self.cog.db.get_user(interaction.author)
        if not user_data or user_data[1] < CREATE_ROLE_PRICE:
            await interaction.response.send_message(
                f"{WARN_EMOJI} Недостаточно средств! Нужно **{CREATE_ROLE_PRICE}** {COIN_EMOJI}",
                ephemeral=True
            )
            return
        
        try:
            color = int(color_hex, 16) if color_hex else 0x2F3136
        except ValueError:
            color = 0xFF0084
        
        staff_role_id = 1468325342090493972
        gender_role_id = 1483520292302225439
        staff_role = interaction.guild.get_role(staff_role_id)
        gender_role = interaction.guild.get_role(gender_role_id)
        position = gender_role.position - 1 if staff_role and gender_role else 1
        
        role = await interaction.guild.create_role(
            name=name,
            color=color,
            hoist=True,
            mentionable=True,
            reason=f"Создана {interaction.author}"
        )
        await role.edit(position=position)
        
        await self.cog.db.update_money(interaction.author, -CREATE_ROLE_PRICE)
        
        user_role = UserRole(
            role_id=role.id,
            name=name,
            color=color,
            price=CREATE_ROLE_PRICE,
            owner_id=interaction.author.id,
            created_at=datetime.now().timestamp()
        )
        await self.cog.shop_data.add_user_role(user_role)
        await self.cog.shop_data.add_to_history(role.id, interaction.author.id, "create", CREATE_ROLE_PRICE)
        
        if isinstance(interaction.author, disnake.Member):
            await interaction.author.add_roles(role)
        
        await self.cog.db.add_item(
            user_id=interaction.author.id,
            item_id=f"role_{role.id}",
            item_type="role",
            owner_id=interaction.author.id,
            source="self_create",
            item_data={"name": name, "color": color, "price": CREATE_ROLE_PRICE}
        )
        
        await interaction.response.send_message(
            f"{CHECK_EMOJI} Роль {role.mention} создана!\nСписано: {CREATE_ROLE_PRICE} {COIN_EMOJI}",
            ephemeral=True
        )


def setup(bot):
    pass